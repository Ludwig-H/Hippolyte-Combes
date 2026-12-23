#!/usr/bin/env python3
"""Double page modèle du mode d'emploi : extrait du PDF composé la première double page du carnet (f. 1 r°).

Écrit illustrations/modele_gauche.pdf (la transcription) et illustrations/modele_droite.pdf (la photographie), placées en
réduction dans textes/avant_lire.tex. À lancer après une composition complète ; la passe suivante de XeLaTeX les prend en compte.
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import pymupdf
from PIL import Image

EDITION = Path(__file__).resolve().parents[1]
MODELE = "cl002"
COTE = 1100  # pixels du grand côté de la photographie réduite


def main() -> None:
    aux = (EDITION / "livre_journal.aux").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\\newlabel\{%s\}\{\{[^{}]*\}\{([^{}]*)\}" % MODELE, aux)
    if not m:
        raise SystemExit(f"étiquette {MODELE} absente de livre_journal.aux : composer d'abord le livre")
    with pymupdf.open(EDITION / "livre_journal.pdf") as d:
        cible = [p.number for p in d if p.get_label() == m.group(1)]
        gauche = cible[0]
        for nom, n in (("gauche", gauche), ("droite", gauche + 1)):
            e = pymupdf.open()
            e.insert_pdf(d, from_page=n, to_page=n, links=False, annots=False)
            for im in e[0].get_images():
                brut = Image.open(io.BytesIO(e.extract_image(im[0])["image"])).convert("RGB")
                if max(brut.size) > COTE:
                    brut.thumbnail((COTE, COTE), Image.LANCZOS)
                    t = io.BytesIO()
                    brut.save(t, "JPEG", quality=80)
                    e[0].replace_image(im[0], stream=t.getvalue())
            sortie = EDITION / "illustrations" / f"modele_{nom}.pdf"
            e.save(sortie, garbage=4, deflate=True)
            print(sortie.name, sortie.stat().st_size // 1024, "Ko")


if __name__ == "__main__":
    main()
