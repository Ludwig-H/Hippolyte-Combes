#!/usr/bin/env python3
"""Cartes de l'édition du Livre-Journal (PDF : fond en image, tracés et textes vectoriels).

Trois familles de cartes, décrites dans cartes.yaml :
  region   le théâtre du carnet : relief ombré, bois, villages, routes, front, étapes numérotées ;
  france   la France, pour les voyages et les lieux d'une vie ;
  plan     plan de ville (Toulouse, Millau) : rues, bâtiments, eau, lieux repérés par une lettre.
Les étapes portent un numéro, repris dans la liste « Le parcours » imprimée sous la carte (donnees/chapitres.yaml).

Projection Lambert-93 (EPSG:2154). Fonds : donnees/fonds/*.json.gz (IGN BD CARTO et BD TOPO, carte de l'état-major
vectorisée ; extraits préparés par preparer_fonds.py), relief Copernicus GLO-30 (--dem) ou Natural Earth (--relief-france).
Lieux : donnees/lieux.json, lieux_complementaires.json, repertoire_communes.json ; fronts : donnees/fronts.yaml.

Usage : python3 edition/cartes/generer_cartes.py [--dem DOSSIER] [--relief-france FICHIER.tif] [--seule ID] [--png]
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from matplotlib import font_manager, patheffects
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, FancyArrowPatch, PathPatch, Rectangle
from matplotlib.path import Path as MPath
from matplotlib.textpath import TextPath
from pyproj import Transformer
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import linemerge, unary_union

ICI = Path(__file__).resolve().parent
DONNEES, SORTIE = ICI / "donnees", ICI / "pdf"
POLICES = Path("/usr/share/texlive/texmf-dist/fonts/opentype/public/libertinus-fonts")


def en_truetype(otf: Path) -> Path:
    """Copie TrueType d'une police OpenType/CFF, gardée dans le dossier temporaire. Matplotlib incorpore les CFF sous une
    déclaration TrueType : l'écran s'en accommode, un contrôle avant impression peut le refuser."""
    sortie = Path(tempfile.gettempdir()) / "livre_journal_polices" / (otf.stem + ".ttf")
    if sortie.exists() and sortie.stat().st_mtime > otf.stat().st_mtime:
        return sortie
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable
    f = TTFont(otf)
    ordre, formes, glyphes = f.getGlyphOrder(), f.getGlyphSet(), {}
    for nom in ordre:
        plume = TTGlyphPen(formes)
        formes[nom].draw(Cu2QuPen(plume, max_err=1.5, reverse_direction=True))
        glyphes[nom] = plume.glyph()
    f["loca"], f["glyf"] = newTable("loca"), newTable("glyf")
    f["glyf"].glyphOrder, f["glyf"].glyphs = ordre, glyphes
    for t in ("CFF ", "VORG"):
        if t in f:
            del f[t]
    m = f["maxp"] = newTable("maxp")
    m.tableVersion, m.numGlyphs, m.maxZones = 0x00010000, len(ordre), 1
    for champ in ("maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements",
                  "maxSizeOfInstructions", "maxComponentElements"):
        setattr(m, champ, 0)
    f["post"].formatType, f["post"].extraNames, f["post"].mapping, f["post"].glyphOrder = 2.0, [], {}, ordre
    f.sfntVersion = "\000\001\000\000"
    sortie.parent.mkdir(exist_ok=True)
    tmp = sortie.with_suffix(f".{os.getpid()}.tmp")
    f.save(tmp)
    os.replace(tmp, sortie)
    return sortie


for f in POLICES.glob("Libertinus*.otf"):
    font_manager.fontManager.addfont(str(en_truetype(f) if re.search(r"Sans-(Regular|Bold)|Serif-(Regular|Italic)", f.name) else f))
plt.rcParams.update({"font.family": "Libertinus Sans", "pdf.fonttype": 42, "axes.linewidth": 0.4})

L93 = Transformer.from_crs(4326, 2154, always_xy=True)
GEO = Transformer.from_crs(2154, 4326, always_xy=True)
MM = 1 / 25.4

PAPIER = np.array([246, 241, 229]) / 255
BOIS = np.array([205, 215, 184]) / 255
MER = np.array([221, 232, 238]) / 255
C_BATI, C_EAU, C_ENCRE = "#cdbb9f", "#7fa9c3", "#262626"
C_ROUTE = {"2": ("#b9a47e", 0.75), "3": ("#c8b898", 0.45), "4": ("#d6cab0", 0.28)}
C_ROUGE, C_BLEU, C_GRIS = "#a2321f", "#2f4b6e", "#7a7468"
HALO = [patheffects.withStroke(linewidth=2.0, foreground=(0.985, 0.97, 0.93, 0.92))]


def l93(lon, lat):
    return L93.transform(lon, lat)


def geom_l93(g):
    import shapely
    return shapely.transform(g, lambda c: np.column_stack(L93.transform(c[:, 0], c[:, 1])))


def fonds(nom):
    p = DONNEES / "fonds" / f"{nom}.json.gz"
    if not p.exists():
        return []
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [(shape(x["g"]), x["k"]) for x in json.load(f)]


def geojson(nom):
    p = DONNEES / nom
    return json.load(open(p, encoding="utf-8"))["features"] if p.exists() else []


def lisser(pts, n=3):
    """Lissage de Chaikin : arrondit une ligne brisée sans déplacer ses extrémités."""
    for _ in range(n):
        q = [pts[0]]
        for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
            q += [(0.75 * xa + 0.25 * xb, 0.75 * ya + 0.25 * yb), (0.25 * xa + 0.75 * xb, 0.25 * ya + 0.75 * yb)]
        pts = q + [pts[-1]]
    return pts


# --------------------------------------------------------------------------- relief
class MNT:
    """Mosaïque de dalles Copernicus GLO-30 lues à la demande."""

    def __init__(self, dossier: Path):
        import tifffile
        self.dalles = []
        for f in sorted(Path(dossier).glob("Copernicus_DSM_COG_10_*_DEM.tif")):
            with tifffile.TiffFile(f) as t:
                p = t.pages[0]
                sx, sy, _ = p.tags[33550].value
                tie = p.tags[33922].value
                self.dalles.append({"f": f, "lon0": tie[3], "lat0": tie[4], "sx": sx, "sy": sy,
                                    "h": p.shape[0], "w": p.shape[1], "a": None})
        if not self.dalles:
            raise FileNotFoundError(f"aucune dalle Copernicus GLO-30 dans {dossier}")

    def altitude(self, lon, lat):
        import tifffile
        z = np.full(lon.shape, np.nan, dtype=np.float32)
        for d in self.dalles:
            m = ((lon >= d["lon0"]) & (lon < d["lon0"] + d["w"] * d["sx"])
                 & (lat <= d["lat0"]) & (lat > d["lat0"] - d["h"] * d["sy"]))
            if not m.any():
                continue
            if d["a"] is None:
                d["a"] = tifffile.imread(d["f"]).astype(np.float32)
            c = np.clip(((lon[m] - d["lon0"]) / d["sx"]).astype(int), 0, d["w"] - 1)
            r = np.clip(((d["lat0"] - lat[m]) / d["sy"]).astype(int), 0, d["h"] - 1)
            z[m] = d["a"][r, c]
        return z


def flou(z, n):
    """Moyenne glissante séparable (répétée) : adoucit le bruit du MNT avant l'ombrage."""
    k = np.ones(2 * n + 1) / (2 * n + 1)
    for _ in range(2):
        for ax in (0, 1):
            p = np.pad(z, [(n, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
            z = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), ax, p)
    return z


def ombrage(z, pas, exag, az=315, alt=45):
    gy, gx = np.gradient(z * exag, pas)
    pente, aspect = np.arctan(np.hypot(gx, gy)), np.arctan2(-gx, gy)
    a, h = math.radians(az), math.radians(alt)
    return np.sin(h) * np.cos(pente) + np.cos(h) * np.sin(pente) * np.cos(a - aspect)


# --------------------------------------------------------------------------- dessin
class Carte:
    def __init__(self, spec, ctx):
        self.s, self.ctx = spec, ctx
        self.w, self.h = spec.get("taille_mm", [141, 100])
        lo0, la0, lo1, la1 = spec["emprise"]
        xs, ys = zip(*[l93(lo, la) for lo in (lo0, lo1) for la in (la0, la1)])
        cx, cy, W, H = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys)
        W, H = (W, W * self.h / self.w) if H / W < self.h / self.w else (H * self.w / self.h, H)
        self.e = (cx - W / 2, cy - H / 2, cx + W / 2, cy + H / 2)
        self.u = W / self.w  # unités de carte (m) par millimètre imprimé
        self.zone = box(*self.e)
        self.fig = plt.figure(figsize=(self.w * MM, self.h * MM))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(self.e[0], self.e[2]); self.ax.set_ylim(self.e[1], self.e[3])
        self.ax.set_xticks([]); self.ax.set_yticks([])
        for sp in self.ax.spines.values():
            sp.set_linewidth(0.6); sp.set_color("#6d675b")

    # --- primitives
    def poly(self, geoms, **kw):
        v, c = [], []
        for g in geoms:
            for p in getattr(g, "geoms", [g]):
                if p.geom_type != "Polygon" or p.is_empty:
                    continue
                for anneau in (p.exterior, *p.interiors):
                    q = np.asarray(anneau.coords)[:, :2]
                    v.append(q); c += [MPath.MOVETO] + [MPath.LINETO] * (len(q) - 2) + [MPath.CLOSEPOLY]
        if v:
            self.ax.add_patch(PathPatch(MPath(np.concatenate(v), c), **{"linewidth": 0, **kw}))

    def lignes(self, geoms, **kw):
        xs = []
        for g in geoms:
            for s in getattr(g, "geoms", [g]):
                if s.geom_type == "LineString" and not s.is_empty:
                    xs += [np.asarray(s.coords)[:, :2], [[np.nan, np.nan]]]
        if xs:
            a = np.concatenate(xs)
            self.ax.plot(a[:, 0], a[:, 1], solid_capstyle="round", solid_joinstyle="round", **kw)

    def texte(self, x, y, t, taille, z=9, halo=True, **kw):
        kw.setdefault("color", C_ENCRE)
        t = t.replace("'", "’")
        return self.ax.text(x, y, t, fontsize=taille, zorder=z, linespacing=0.98,
                            path_effects=HALO if halo else None, clip_on=True, **kw)

    def lieu(self, cle):
        if isinstance(cle, (list, tuple)):
            return l93(*cle)
        d = self.ctx["lieux"][cle]
        return l93(d["longitude"], d["latitude"])

    def dans(self, g):
        return g.intersection(self.zone.buffer(3 * self.u))

    # --- fond
    def fond_region(self):
        x0, y0, x1, y1 = self.e
        nx = 1700; res = (x1 - x0) / nx; ny = int((y1 - y0) / res)
        X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * res, y1 - (np.arange(ny) + .5) * res)
        lon, lat = GEO.transform(X, Y)
        z = self.ctx["mnt"].altitude(lon, lat)
        mer = ~np.isfinite(z)
        z = flou(np.where(mer, 0, z), max(1, int(round(self.u * 0.18 / res))))
        s = ombrage(z, res, self.s.get("exageration", 5))
        lum = np.clip(1 + 0.42 * (s - np.median(s)), 0.70, 1.06)
        img = np.broadcast_to(PAPIER, (ny, nx, 3)).copy()
        bois = [self.dans(geom_l93(g)) for n in self.s.get("bois", []) for g, k in fonds(n) if k == "Forêt"]
        if bois:
            from PIL import Image, ImageDraw
            m = Image.new("L", (nx, ny), 0); d = ImageDraw.Draw(m)
            for g in bois:
                for p in getattr(g, "geoms", [g]):
                    if p.geom_type == "Polygon" and not p.is_empty:
                        d.polygon([((a - x0) / res, (y1 - b) / res) for a, b in np.asarray(p.exterior.coords)[:, :2]], fill=255)
                        for t in p.interiors:
                            d.polygon([((a - x0) / res, (y1 - b) / res) for a, b in np.asarray(t.coords)[:, :2]], fill=0)
            k = (np.asarray(m) / 255.0)[..., None]
            img = img * (1 - k) + BOIS * k
        img = np.clip(img * lum[..., None], 0, 1)
        if mer.any():
            img[mer] = MER
        self.ax.imshow((img * 255).astype(np.uint8), extent=(x0, x1, y0, y1), interpolation="bilinear", zorder=0)
        for n in self.s.get("villages", []):
            self.poly([self.dans(geom_l93(g)) for g, k in fonds(n) if k == "Bâti"], facecolor=C_BATI, alpha=0.8, zorder=1.2)
        for n in self.s.get("routes", []):
            par = {}
            for g, k in fonds(n):
                if k in C_ROUTE:
                    par.setdefault(k, []).append(self.dans(geom_l93(g)))
            for k in ("4", "3", "2"):
                if k in par:
                    self.lignes(par[k], color=C_ROUTE[k][0], linewidth=C_ROUTE[k][1], zorder=1.5)

    def fond_france(self):
        import tifffile
        x0, y0, x1, y1 = self.e
        nx = 1500; res = (x1 - x0) / nx; ny = int((y1 - y0) / res)
        X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * res, y1 - (np.arange(ny) + .5) * res)
        lon, lat = GEO.transform(X, Y)
        g = self.ctx["relief_france"]
        H, W = g.shape[:2]
        v = g[np.clip(((90 - lat) / 180 * H).astype(int), 0, H - 1), np.clip(((lon + 180) / 360 * W).astype(int), 0, W - 1)]
        v = v.astype(np.float32) / 255
        lum = np.clip(1 + 0.55 * (v - np.median(v)), 0.72, 1.05)
        img = np.clip(PAPIER * lum[..., None], 0, 1)
        from PIL import Image, ImageDraw
        m = Image.new("L", (nx, ny), 0); d = ImageDraw.Draw(m); france = []
        for f in geojson("europe_countries.geojson"):
            q = geom_l93(shape(f["geometry"])).intersection(self.zone.buffer(20 * self.u))
            if q.is_empty:
                continue
            est_fr = "France" in json.dumps(f["properties"], ensure_ascii=False)
            for p in getattr(q, "geoms", [q]):
                if p.geom_type == "Polygon":
                    d.polygon([((a - x0) / res, (y1 - b) / res) for a, b in np.asarray(p.exterior.coords)[:, :2]],
                              fill=255 if est_fr else 160)
            self.lignes([q.boundary], color="#a89f8d", linewidth=0.5, zorder=2)
        a = np.asarray(m)
        img[a == 0] = MER
        img[a == 160] = img[a == 160] * 0.5 + 0.47
        self.ax.imshow((np.clip(img, 0, 1) * 255).astype(np.uint8), extent=(x0, x1, y0, y1), interpolation="bilinear", zorder=0)

    def fond_plan(self):
        x0, y0, x1, y1 = self.e
        self.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#efe9db", zorder=0))
        n = self.s["plan"]
        for couche, coul, z in (("parc", "#d3ddc0", 1), ("cimetiere", "#c9d4b8", 1.1), ("bati", "#d9ccb6", 1.6), ("eau", "#b9d2df", 1.4)):
            self.poly([self.dans(geom_l93(g)) for g, k in fonds(f"{n}_{couche}")], facecolor=coul, zorder=z)
        larg = {"1": 1.7, "2": 1.6, "3": 1.25, "4": 0.95, "5": 0.6}
        fact = self.s.get("facteur_rues", 1.0)
        par = {}
        for g, k in fonds(f"{n}_routes"):
            par.setdefault(k, []).append(self.dans(geom_l93(g)))
        for k in sorted(par, reverse=True):
            if k in larg:
                self.lignes(par[k], color="white", linewidth=larg[k] * fact, zorder=2 + (5 - int(k)) * 0.05)
        f = [self.dans(geom_l93(g)) for g, _ in fonds(f"{n}_fer")]
        self.lignes(f, color="#8b8375", linewidth=0.8, zorder=2.6)
        self.lignes(f, color="white", linewidth=0.35, linestyle=(0, (4, 4)), zorder=2.7)

    def eaux(self):
        noms = self.s.get("cours_deau")
        par = {}
        for c in self.s.get("couches_eau", ["hydro_nord.geojson", "hydro_nord_complement.geojson"]):
            for f in geojson(c):
                n = f["properties"].get("name") or ""
                if noms is None or n in noms:
                    par.setdefault(n, []).append(geom_l93(shape(f["geometry"])))
        for n, l in par.items():
            u = unary_union(l)
            u = linemerge(u) if u.geom_type == "MultiLineString" else u
            g = self.dans(u.simplify(self.u * 0.10))
            gros = n in ("Somme", "Lys", "Garonne", "Seine", "Loire", "Tarn", "Rhône", "Escaut")
            self.lignes([g], color=C_EAU, linewidth=1.1 if gros else 0.6, zorder=2.2)
        for n, (lo, la, ang) in (self.s.get("noms_eau") or {}).items():
            x, y = l93(lo, la)
            self.texte(x, y, n, 6.4, z=4, family="Libertinus Serif", style="italic", color="#4d7f9c", rotation=ang,
                       ha="center", va="center", rotation_mode="anchor")

    def frontiere(self):
        for f in geojson("frontiere_franco_belge_lys.geojson"):
            self.lignes([self.dans(geom_l93(shape(f["geometry"])))], color="#6d675b", linewidth=0.7, linestyle=(0, (4, 1.6, 0.8, 1.6)), zorder=2.4)

    # --- front
    def front(self):
        for fr in self.s.get("fronts", []):
            d = self.ctx["fronts"][fr["id"]]
            pts = lisser([l93(lo, la) for lo, la in d["points"]])
            L = LineString(pts)
            coul = fr.get("couleur", C_ROUGE)
            if fr.get("zone"):
                loin = 400000
                pol = Polygon(pts + [(pts[-1][0], pts[-1][1] - loin), (pts[-1][0] + loin, pts[-1][1] - loin),
                                     (pts[0][0] + loin, pts[0][1] + loin), (pts[0][0], pts[0][1] + loin)]).buffer(0)
                self.poly([pol.intersection(self.zone.buffer(self.u))], facecolor=(0.62, 0.36, 0.30, 0.17), zorder=2.8)
            vis = L.intersection(self.zone.buffer(2 * self.u))
            if fr.get("style") == "pointille":
                self.lignes([vis], color=coul, linewidth=1.0, linestyle=(0, (1.2, 1.8)), zorder=5)
            elif fr.get("style") == "tirets":
                self.lignes([vis], color=coul, linewidth=1.0, linestyle=(0, (5, 2.5)), zorder=5)
            else:
                self.lignes([vis], color=coul, linewidth=1.5, zorder=5)
                pas, t = 2.6 * self.u, 1.1 * self.u  # dents tournées vers la zone allemande
                dents = []
                for s in getattr(vis, "geoms", [vis]):
                    if s.geom_type != "LineString":
                        continue
                    k = pas / 2
                    while k < s.length:
                        a, b = s.interpolate(k - 1), s.interpolate(k + 1)
                        dx, dy = b.x - a.x, b.y - a.y
                        n = math.hypot(dx, dy) or 1
                        c = s.interpolate(k)
                        dents.append(LineString([(c.x, c.y), (c.x - dy / n * t, c.y + dx / n * t)]))
                        k += pas
                self.lignes(dents, color=coul, linewidth=0.8, zorder=5)
            if fr.get("etiquette"):
                x, y = l93(*fr["pos"])
                self.texte(x, y, fr["etiquette"], 6.6, z=8, family="Libertinus Serif", style="italic", color=coul,
                           rotation=fr.get("rotation", 0), ha=fr.get("ha", "center"), va="center")

    # --- parcours et lieux
    def parcours(self):
        for p in self.s.get("parcours", []):
            pts = [self.lieu(c) for c in p["points"]]
            coul = p.get("couleur", C_BLEU)
            cb = p.get("courbures", [p.get("courbure", 0.12)] * (len(pts) - 1))
            st = p.get("trait", "-")
            st = (0, (3.5, 2)) if st == "--" else st
            ret = p.get("retraits") or [[2.3, 2.6]] * (len(pts) - 1)
            for (a, b, r, (ra, rb)) in zip(pts[:-1], pts[1:], cb, ret):
                kw = dict(shrinkA=ra * 72 / 25.4, shrinkB=rb * 72 / 25.4, connectionstyle=f"arc3,rad={r}")
                self.ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-", color=(1, 1, 1, 0.85), linewidth=2.8, zorder=6, **kw))
                self.ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, color=coul, linewidth=1.35,
                                                  linestyle=st, zorder=6.2, **kw))

    def etiquette(self, x, y, e, taille, gras, dist):
        nom, date = e.get("nom", ""), e.get("date")
        ha = e.get("ha", "left")
        dx = e.get("dx", {"left": dist, "right": -dist, "center": 0}[ha])
        dy = e.get("dy", 0.0)
        x, y = x + dx * self.u, y + dy * self.u
        if not date:
            self.texte(x, y, nom, taille, ha=ha, va=e.get("va", "center"), fontweight="bold" if gras else "normal")
            return
        p, k = taille * 0.3528 * 1.06 * self.u, date.count("\n") + 1  # interligne (unités de carte), nombre de lignes de la date
        self.texte(x, y + p * k / 2, nom, taille, ha=ha, va="center", fontweight="bold" if gras else "normal")
        self.texte(x, y - p * 0.52, date, taille - 0.9, ha=ha, va="center", color="#4a453c")

    def lieux(self):
        for c in self.s.get("contexte", []):
            x, y = self.lieu(c["lieu"])
            if c.get("point", True):
                self.ax.plot([x], [y], "o", ms=1.7, mfc=C_GRIS, mec="none", zorder=6.4)
            ha = c.get("ha", "left")
            self.texte(x + c.get("dx", {"left": 1.1, "right": -1.1, "center": 0}[ha]) * self.u, y + c.get("dy", 0) * self.u,
                       c["nom"], c.get("taille", 6.3), z=7, family="Libertinus Serif", style="italic", color="#6b655a", ha=ha, va="center")
        for c in self.s.get("lieux", []):
            x, y = self.lieu(c["lieu"])
            self.ax.plot([x], [y], "o", ms=2.7, mfc="white", mec=C_ENCRE, mew=0.65, zorder=6.6)
            self.etiquette(x, y, c, c.get("taille", 6.9), False, 1.3)
        for e in self.s.get("etapes", []):
            x, y = self.lieu(e["lieu"])
            if e.get("decale"):  # pastille écartée du point (étapes voisines), reliée par un trait
                xd, yd = x + e["decale"][0] * self.u, y + e["decale"][1] * self.u
                self.ax.plot([x, xd], [y, yd], color=C_ENCRE, linewidth=0.5, zorder=6.5)
                self.ax.plot([x], [y], "o", ms=1.8, mfc=C_ENCRE, mec="none", zorder=6.6)
                x, y = xd, yd
            r = e.get("rayon", 2.05) * self.u
            self.ax.add_patch(Circle((x, y), r, facecolor=e.get("couleur", C_BLEU), edgecolor="white", linewidth=0.8, zorder=7.6))
            n = str(e["n"])
            if n.isalpha():  # lettre : centrée sur son dessin réel (la queue du g ne touche pas le bord de la pastille)
                bb = TextPath((0, 0), n, size=7.6, prop=FontProperties(weight="bold")).get_extents()
                self.ax.text(x, y - (bb.y0 + bb.y1) / 2 * 0.3528 * self.u, n, fontsize=7.6, color="white", ha="center", va="baseline",
                             fontweight="bold", zorder=7.8, clip_on=True)
            else:
                self.ax.text(x, y - 0.05 * self.u, n, fontsize=7.6, color="white", ha="center", va="center_baseline",
                             fontweight="bold", zorder=7.8, clip_on=True)
            self.etiquette(x, y, e, e.get("taille", 8.2), True, 2.7)
        for t in self.s.get("textes", []):
            x, y = l93(*t["pos"])
            self.texte(x, y, t["texte"], t.get("taille", 7), z=8, family="Libertinus Serif", style=t.get("style", "italic"),
                       color=t.get("couleur", "#6b655a"), ha=t.get("ha", "center"), va="center", rotation=t.get("rotation", 0),
                       fontweight=t.get("graisse", "normal"))

    # --- habillage
    def echelle(self):
        km = self.s["echelle_km"]
        fx, fy = self.s.get("echelle_pos", [0.045, 0.05])
        x = self.e[0] + fx * (self.e[2] - self.e[0]); y = self.e[1] + fy * (self.e[3] - self.e[1]); L = km * 1000
        self.ax.add_patch(Rectangle((x - 1.6 * self.u, y - 1.6 * self.u), L + 3.2 * self.u + 5 * self.u, 6.2 * self.u,
                                    facecolor=(0.985, 0.97, 0.93, 0.80), edgecolor="none", zorder=8.4))
        for i in range(2):
            self.ax.add_patch(Rectangle((x + i * L / 2, y), L / 2, 0.8 * self.u, facecolor=C_ENCRE if i == 0 else "white",
                                        edgecolor=C_ENCRE, linewidth=0.45, zorder=8.6))
        unite = "km" if km >= 1 else "m"
        val = f"{km:g}" if km >= 1 else f"{km * 1000:g}"
        self.ax.text(x, y + 1.5 * self.u, "0", fontsize=6, ha="center", va="bottom", zorder=8.7, color=C_ENCRE)
        self.ax.text(x + L, y + 1.5 * self.u, f"{val.replace('.', ',')}\u00a0{unite}", fontsize=6, ha="center", va="bottom", zorder=8.7, color=C_ENCRE)

    def nord(self):
        fx, fy = self.s.get("nord_pos", [0.215, 0.93] if self.s.get("situation") else [0.965, 0.93])
        x = self.e[0] + fx * (self.e[2] - self.e[0]); y = self.e[1] + fy * (self.e[3] - self.e[1])
        self.ax.add_patch(FancyArrowPatch((x, y - 5.5 * self.u), (x, y), arrowstyle="-|>", mutation_scale=8, color=C_ENCRE,
                                          linewidth=0.8, shrinkA=0, shrinkB=0, zorder=8.6))
        self.texte(x, y + 0.6 * self.u, "N", 7, ha="center", va="bottom", z=8.7)

    def situation(self):
        """Petite carte de situation : silhouette de la France et cadre de la carte."""
        s = self.s.get("situation")
        if not s:
            return
        x, y, h = s  # position (fractions) du coin bas gauche, hauteur en mm
        ax = self.fig.add_axes([x, y, h * 1.02 / self.w, h / self.h], zorder=12)
        ax.set_facecolor((0.985, 0.97, 0.93, 0.93)); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_linewidth(0.4); sp.set_color("#6d675b")
        for f in geojson("europe_countries.geojson"):
            if "France" not in json.dumps(f["properties"], ensure_ascii=False):
                continue
            g = geom_l93(shape(f["geometry"]).intersection(box(-5.6, 42.2, 8.4, 51.3)))
            for p in getattr(g, "geoms", [g]):
                if p.geom_type == "Polygon" and p.area > 3e9:
                    a = np.asarray(p.simplify(4000).exterior.coords)[:, :2]
                    ax.fill(a[:, 0], a[:, 1], facecolor="#d9d0bd", edgecolor="#8d8574", linewidth=0.4)
        x0, y0, x1, y1 = self.e
        c = ((x0 + x1) / 2, (y0 + y1) / 2); d = max(x1 - x0, 42000) / 2, max(y1 - y0, 32000) / 2
        ax.add_patch(Rectangle((c[0] - d[0], c[1] - d[1]), 2 * d[0], 2 * d[1], facecolor=(0.64, 0.2, 0.12, 0.35), edgecolor=C_ROUGE, linewidth=0.9))
        ax.set_xlim(80000, 1110000); ax.set_ylim(6090000, 7140000)

    def rendre(self, png):
        {"region": self.fond_region, "france": self.fond_france, "plan": self.fond_plan}[self.s["type"]]()
        if self.s["type"] != "plan":
            self.eaux()
        elif self.s.get("noms_eau"):
            for n, (lo, la, ang) in self.s["noms_eau"].items():
                x, y = l93(lo, la)
                self.texte(x, y, n, 7, z=4, family="Libertinus Serif", style="italic", color="#4d7f9c", rotation=ang, ha="center",
                           va="center", rotation_mode="anchor")
        if self.s.get("frontiere"):
            self.frontiere()
        self.front(); self.parcours(); self.lieux(); self.echelle()
        if self.s.get("nord", True):
            self.nord()
        self.situation()
        SORTIE.mkdir(parents=True, exist_ok=True)
        out = SORTIE / f"carte_{self.s['id']}.pdf"
        self.fig.savefig(out, dpi=330)
        alleger(out)
        if png:
            self.fig.savefig(png / f"carte_{self.s['id']}.png", dpi=200)
        plt.close(self.fig)
        print(out.name, f"{out.stat().st_size / 1024:.0f} Ko")


def alleger(pdf):
    """Recode en JPEG le fond de relief, que matplotlib incorpore sans perte : le fichier est cinq fois plus léger."""
    try:
        import io
        import pymupdf
        from PIL import Image
    except ImportError:
        return
    d = pymupdf.open(pdf)
    for im in d[0].get_images(full=True):
        if im[8] != "FlateDecode" or im[1] or im[2] * im[3] < 250000:
            continue
        pm = pymupdf.Pixmap(d, im[0]); b = io.BytesIO()
        Image.frombytes("RGB", (pm.width, pm.height), pm.samples).save(b, "JPEG", quality=88, subsampling=0, optimize=True)
        d.update_stream(im[0], b.getvalue(), new=True, compress=False)
        d.xref_set_key(im[0], "Filter", "/DCTDecode"); d.xref_set_key(im[0], "DecodeParms", "null")
    t = d.tobytes(garbage=3, deflate=True); d.close(); pdf.write_bytes(t)


class Lieux(dict):
    """Accès par code de commune, ou par nom exact (catalogue, puis répertoire des communes)."""

    def __init__(self):
        super().__init__(json.load(open(DONNEES / "lieux.json", encoding="utf-8")))
        self.update(json.load(open(DONNEES / "lieux_complementaires.json", encoding="utf-8")))
        self.noms = {}
        for v in list(self.values()) + list(json.load(open(DONNEES / "repertoire_communes.json", encoding="utf-8")).values()):
            self.noms.setdefault(v.get("name") or v.get("label"), v)

    def __missing__(self, cle):
        if cle in self.noms:
            return self.noms[cle]
        raise KeyError(f"lieu inconnu : {cle}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem", default="/workspaces/hc_work/carto/dem")
    ap.add_argument("--relief-france", default="/workspaces/hc_work/carto/SR_HR.tif")
    ap.add_argument("--seule", action="append")
    ap.add_argument("--png", type=Path, help="dossier où écrire aussi des aperçus PNG")
    a = ap.parse_args()
    specs = [s for s in yaml.safe_load(open(ICI / "cartes.yaml", encoding="utf-8"))["cartes"] if not a.seule or s["id"] in a.seule]
    fy = yaml.safe_load(open(DONNEES / "fronts.yaml", encoding="utf-8"))
    fr = dict(fy["fronts"])
    for nom, parts in (fy.get("composes") or {}).items():
        pts = []
        for q in parts:
            pts += [p for p in fr[q]["points"] if not pts or pts[-1] != p]
        fr[nom] = {"points": pts}
    ctx = {"lieux": Lieux(), "fronts": fr}
    if any(s["type"] == "region" for s in specs):
        ctx["mnt"] = MNT(Path(a.dem))
    if any(s["type"] == "france" for s in specs):
        import tifffile
        ctx["relief_france"] = tifffile.imread(a.relief_france)
    for s in specs:
        Carte(s, ctx).rendre(a.png)


if __name__ == "__main__":
    main()
