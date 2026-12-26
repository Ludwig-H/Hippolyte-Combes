#!/usr/bin/env python3
"""Couverture : place l'écriture d'Hippolyte et écrit couverture.tex (quatrième, dos, première, à plat).

Le titre et les dates sont des tracés vectoriels (illustrations/autographe_*.svg, voir autographes.py) ; le portrait de la
quatrième est recadré et tiré dans l'encre du titre : la couverture ne compte que deux couleurs.
Le dos se règle sur le papier choisi : largeur (mm) = nombre de feuillets × épaisseur d'une feuille + épaisseur du carton.
Par défaut, papier d'environ 0,11 mm (90 g/m²). Usage : python3 src/couverture.py [--dos MM]
Le fond est uni de part et d'autre du dos : un écart d'un ou deux millimètres ne se voit pas.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image

EDITION = Path(__file__).resolve().parents[1]
L, H, FOND_PERDU = 170, 240, 3  # format rogné et débord (mm)
HAUT, TITRE, ECART, DATES = 182, 124, 7.5, 101  # première : haut du titre, largeur du titre, blanc, largeur des dates (mm)
OMBRE, LUMIERE = (27, 19, 62), (229, 225, 229)  # noirs et blancs du portrait ; un peu plus sombre que le fond, pour que le bord se voie


def portrait() -> None:
    im = Image.open(EDITION / "illustrations" / "hippolyte_interprete_2.jpg").convert("L")
    l, h = im.size
    v = np.asarray(im.crop((round(0.15 * l), round(0.055 * h), round(0.88 * l), round(0.62 * h)))) / 255
    v = np.clip((v - 0.05) / 0.86, 0, 1)
    v = (0.6 * v + 0.4 * v * v * (3 - 2 * v))[..., None]  # un peu de contraste
    teinte = np.array(OMBRE) + (np.array(LUMIERE) - np.array(OMBRE)) * v
    Image.fromarray(teinte.round().astype("uint8")).save(
        EDITION / "illustrations" / "couverture_portrait.jpg", quality=94, subsampling=0, dpi=(410, 410))


def trace(nom: str, largeur: float) -> tuple[str, float]:
    """Tracé d'un SVG à la largeur voulue (mm), centré sur l'origine, en points, l'axe vertical vers le haut ; et sa hauteur."""
    svg = (EDITION / "illustrations" / f"{nom}.svg").read_text(encoding="utf-8")
    l, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    k = largeur * 72.27 / 25.4 / l
    place = lambda m: f"{(float(m[1]) - l / 2) * k:.3f} {(h / 2 - float(m[2])) * k:.3f}"
    return re.sub(r"(-?[\d.]+) (-?[\d.]+)", place, re.search(r' d="([^"]+)"', svg)[1]), largeur * h / l


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dos", type=float, help="largeur du dos, en millimètres")
    a = ap.parse_args()
    with pymupdf.open(EDITION / "livre_journal.pdf") as d:
        pages = d.page_count
    dos = a.dos or round(pages / 2 * 0.11 + 0.5)
    pt = 72 / 25.4
    boite = [FOND_PERDU * pt, FOND_PERDU * pt, (FOND_PERDU + 2 * L + dos) * pt, (FOND_PERDU + H) * pt]
    portrait()
    (titre, h1), (dates, h2) = trace("autographe_titre", TITRE), trace("autographe_dates", DATES)
    champs = {
        "DOS": f"{dos:g}", "LARGEUR": f"{2 * L + dos + 2 * FOND_PERDU:g}", "HAUTEUR": f"{H + 2 * FOND_PERDU:g}",
        "ROGNE": " ".join(f"{v:.3f}" for v in boite),
        "TITRE": titre, "YTITRE": f"{HAUT - h1 / 2:.2f}", "DATES": dates, "YDATES": f"{HAUT - h1 - ECART - h2 / 2:.2f}",
        "TITREDOS": trace("autographe_titre", min(46, 2.8 * (dos - 9)))[0],
    }
    tex = (EDITION / "textes" / "couverture_modele.tex").read_text(encoding="utf-8")
    for nom, valeur in champs.items():
        tex = tex.replace(f"@{nom}@", valeur)
    (EDITION / "couverture.tex").write_text(tex, encoding="utf-8")
    print(f"couverture.tex : {pages} pages, dos de {dos:g} mm, à plat {2 * L + dos:g} × {H} mm et {FOND_PERDU} mm de fond perdu")


if __name__ == "__main__":
    main()
