#!/usr/bin/env python3
"""Couverture : place l'écriture d'Hippolyte et écrit couverture.tex (quatrième, dos, première, à plat).

Le titre et les deux lignes de la quatrième sont des tracés vectoriels (illustrations/autographe_*.svg, voir autographes.py).
Le dos se règle sur le papier choisi : largeur (mm) = nombre de feuillets × épaisseur d'une feuille + épaisseur du carton.
Par défaut, papier d'environ 0,11 mm (90 g/m²). Usage : python3 src/couverture.py [--dos MM]
Le fond est uni de part et d'autre du dos : un écart d'un ou deux millimètres ne se voit pas.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pymupdf

EDITION = Path(__file__).resolve().parents[1]
L, H, FOND_PERDU = 170, 240, 3  # format rogné et débord (mm)


def trace(nom: str, largeur: float) -> str:
    """Tracé d'un SVG à la largeur voulue (mm), centré sur l'origine, en points, l'axe vertical vers le haut."""
    svg = (EDITION / "illustrations" / f"{nom}.svg").read_text(encoding="utf-8")
    l, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    k = largeur * 72.27 / 25.4 / l
    place = lambda m: f"{(float(m[1]) - l / 2) * k:.3f} {(h / 2 - float(m[2])) * k:.3f}"
    return re.sub(r"(-?[\d.]+) (-?[\d.]+)", place, re.search(r' d="([^"]+)"', svg)[1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dos", type=float, help="largeur du dos, en millimètres")
    a = ap.parse_args()
    with pymupdf.open(EDITION / "livre_journal.pdf") as d:
        pages = d.page_count
    dos = a.dos or round(pages / 2 * 0.11 + 0.5)
    pt = 72 / 25.4
    boite = [FOND_PERDU * pt, FOND_PERDU * pt, (FOND_PERDU + 2 * L + dos) * pt, (FOND_PERDU + H) * pt]
    champs = {
        "DOS": f"{dos:g}", "LARGEUR": f"{2 * L + dos + 2 * FOND_PERDU:g}", "HAUTEUR": f"{H + 2 * FOND_PERDU:g}",
        "ROGNE": " ".join(f"{v:.3f}" for v in boite),
        "TITRE": trace("autographe_titre", 132), "TITREDOS": trace("autographe_titre", min(46, 2.8 * (dos - 9))),
        "LIGNES": trace("autographe_28_aout_1916", 118),
    }
    tex = (EDITION / "textes" / "couverture_modele.tex").read_text(encoding="utf-8")
    for nom, valeur in champs.items():
        tex = tex.replace(f"@{nom}@", valeur)
    (EDITION / "couverture.tex").write_text(tex, encoding="utf-8")
    print(f"couverture.tex : {pages} pages, dos de {dos:g} mm, à plat {2 * L + dos:g} × {H} mm et {FOND_PERDU} mm de fond perdu")


if __name__ == "__main__":
    main()
