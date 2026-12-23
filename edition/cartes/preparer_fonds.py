#!/usr/bin/env python3
"""Prépare les fonds de carte de l'édition à partir des données ouvertes de l'IGN (Géoplateforme, service WFS).

Télécharge (ou relit dans --cache) les couches utiles, ne garde que la géométrie et une clé de classement, simplifie, et écrit
donnees/fonds/NOM.json.gz : liste de {"g": géométrie GeoJSON (WGS 84), "k": clé}. À relancer seulement pour changer d'emprise.
Sources : BD CARTO V5 et BD TOPO V3 (IGN, Licence Ouverte 2.0). Autoroutes, bretelles et lignes à grande vitesse, postérieures
à la guerre, sont écartées.
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape

SORTIE = Path(__file__).resolve().parent / "donnees" / "fonds"
URL = "https://data.geopf.fr/wfs/ows?"
SOMME, FLANDRE, NORD = "2.08,49.83,2.95,50.30", "2.25,50.58,3.02,50.86", "2.05,49.95,3.05,50.86"
MILLAU, TOULOUSE = "3.055,44.082,3.100,44.114", "1.40,43.572,1.495,43.628"
R14, R12 = "importance IN ('1','2','3','4')", "importance IN ('1','2')"
# nom : (couche, emprise, filtre CQL, tolérance de simplification en degrés)
COUCHES = {
    "somme_routes": ("BDCARTO_V5:troncon_de_route", SOMME, R14, 1.5e-4),
    "somme_villages": ("BDCARTO_V5:occupation_du_sol", SOMME, None, 2e-4),
    "flandre_routes": ("BDCARTO_V5:troncon_de_route", FLANDRE, R14, 1.5e-4),
    "flandre_villages": ("BDCARTO_V5:occupation_du_sol", FLANDRE, None, 2e-4),
    "nord_routes": ("BDCARTO_V5:troncon_de_route", NORD, R12, 3e-4),
    "millau_routes": ("BDTOPO_V3:troncon_de_route", MILLAU, None, 1e-5),
    "millau_bati": ("BDTOPO_V3:batiment", MILLAU, None, 1e-5),
    "millau_eau": ("BDTOPO_V3:surface_hydrographique", MILLAU, None, 2e-5),
    "millau_fer": ("BDTOPO_V3:troncon_de_voie_ferree", MILLAU, None, 2e-5),
    "millau_cimetiere": ("BDTOPO_V3:cimetiere", MILLAU, None, 1e-5),
    "toulouse_routes": ("BDTOPO_V3:troncon_de_route", TOULOUSE, None, 2e-5),
    "toulouse_eau": ("BDTOPO_V3:surface_hydrographique", TOULOUSE, None, 3e-5),
    "toulouse_fer": ("BDTOPO_V3:troncon_de_voie_ferree", TOULOUSE, None, 3e-5),
    "toulouse_cimetiere": ("BDTOPO_V3:cimetiere", TOULOUSE, None, 2e-5),
}


def requete(couche, emprise, filtre, debut, n=5000):
    q = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", OUTPUTFORMAT="application/json", SRSNAME="EPSG:4326",
             TYPENAMES=couche, COUNT=n, STARTINDEX=debut, SORTBY="cleabs")
    if filtre:
        q["CQL_FILTER"] = f"BBOX(geometrie,{emprise},'EPSG:4326') AND {filtre}"
    else:
        q["BBOX"] = emprise + ",EPSG:4326"
    for k in range(5):
        try:
            with urllib.request.urlopen(URL + urllib.parse.urlencode(q), timeout=90) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(1.5 * (k + 1))
    raise err


def couche(nom, cache):
    c = cache / f"{nom.replace('villages', 'ocs')}.json" if cache else None
    if c and c.exists():
        return json.loads(c.read_text(encoding="utf-8"))["features"]
    t, e, f, _ = COUCHES[nom]
    d = requete(t, e, f, 0)
    feats = d["features"]
    for s in range(5000, d.get("numberMatched") or 0, 5000):
        feats += requete(t, e, f, s)["features"]
    return feats


def cle(nom, p):
    """Clé de classement d'un objet, ou None s'il est écarté."""
    n = p.get("nature") or ""
    if nom.endswith("_routes"):
        if n in ("Type autoroutier", "Bretelle", "Escalier", "Sentier", "Chemin", "Piste cyclable", "Bac ou liaison maritime"):
            return None
        if str(p.get("position_par_rapport_au_sol") or "0").startswith("-"):
            return None
        return str(p.get("importance"))
    if nom.endswith("_villages"):
        return n if n in ("Bâti", "Forêt") else None
    if nom.endswith("_fer"):
        return "fer" if n not in ("LGV", "Voie de service", "Métro", "Tramway", "Funiculaire ou crémaillère") else None
    if nom.endswith("_bati"):
        return "b" if not p.get("construction_legere") and n != "Serre" else None
    return "s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path)
    a = ap.parse_args()
    SORTIE.mkdir(parents=True, exist_ok=True)

    def un(nom):
        tol, out = COUCHES[nom][3], []
        for f in couche(nom, a.cache):
            k = cle(nom, f["properties"])
            if k is None or not f.get("geometry"):
                continue
            g = shapely.force_2d(shape(f["geometry"])).simplify(tol)
            if not g.is_empty:
                out.append({"g": mapping(shapely.set_precision(g, 1e-6 if tol < 1e-4 else 1e-5)), "k": k})
        p = SORTIE / f"{nom}.json.gz"
        with gzip.GzipFile(p, "wb", mtime=0) as z:
            z.write(json.dumps(out, separators=(",", ":")).encode())
        return f"{nom:<20} {len(out):>6} objets  {p.stat().st_size / 1024:>7.0f} Ko"

    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(un, COUCHES):
            print(r)


if __name__ == "__main__":
    main()
