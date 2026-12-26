#!/usr/bin/env python3
"""Le fichier d'impression doit être le même livre que livre_journal.pdf : même nombre de pages, même format, même texte
page à page ; seule la définition des fac-similés change. Échoue au premier écart."""
from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

EDITION = Path(__file__).resolve().parents[1]


def main() -> int:
    a, b = pymupdf.open(EDITION / "livre_journal.pdf"), pymupdf.open(EDITION / "livre_journal_impression.pdf")
    if len(a) != len(b):
        print(f"fichier d'impression : {len(b)} pages au lieu de {len(a)}")
        return 1
    ecarts = [i + 1 for i in range(len(a)) if a[i].rect != b[i].rect or a[i].get_text() != b[i].get_text()]
    if ecarts:
        print("fichier d'impression : pages différentes :", ecarts[:20])
        return 1
    ppp = []
    for p in b:
        for im in p.get_image_info():
            (w, h), (x0, y0, x1, y1) = (im["width"], im["height"]), im["bbox"]
            if max(w, h) > 1500:
                ppp.append(max(w, h) / (max(x1 - x0, y1 - y0) / 72))
    mo = (EDITION / "livre_journal_impression.pdf").stat().st_size / 1e6
    print(f"fichier d'impression : {len(b)} pages identiques, fac-similés à {min(ppp):.0f} points par pouce au moins, {mo:.0f} Mo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
