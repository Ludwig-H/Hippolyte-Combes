#!/usr/bin/env python3
"""Album de famille : compose des rangées de photographies justifiées (donnees/album.yaml) et écrit textes/album.tex.

Dans une rangée, toutes les images ont la même hauteur, calculée pour que leurs largeurs et les intervalles remplissent
la justification ; la hauteur est plafonnée (champ « plafond », en mm) et la résolution imprimée ne descend pas sous
RESOLUTION_MIN. Chaque légende est composée à la largeur de son image. Appel dans les textes : \\LJalbum{id}.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from PIL import Image

EDITION = Path(__file__).resolve().parents[1]
INTERVALLE = 4.0        # mm entre deux images
RESOLUTION_MIN = 150.0  # points par pouce à la taille d'impression


def justification() -> float:
    pre = (EDITION / "src" / "preambule.tex").read_text(encoding="utf-8")
    dim = {k: float(v) for k, v in re.findall(r"(paperwidth|inner|outer)=([\d.]+)mm", pre)}
    return dim["paperwidth"] - dim["inner"] - dim["outer"]


def typo(s: str) -> str:
    return re.sub(r"[ \t]+»", "~»", re.sub(r"«[ \t]+", "«~", s))


def main() -> None:
    spec = yaml.safe_load((EDITION / "donnees" / "album.yaml").read_text(encoding="utf-8"))["rangees"]
    large, out = justification(), ["% Rangées de photographies (généré par src/album.py d'après donnees/album.yaml)"]
    for r in spec:
        tailles = []
        for i in r["images"]:
            with Image.open(EDITION / "illustrations" / f"{i['image']}.jpg") as im:
                tailles.append(im.size)
        rapports = [w / h for w, h in tailles]
        h = min((large - INTERVALLE * (len(rapports) - 1)) / sum(rapports), float(r.get("plafond", 60)))
        h = min([h] + [t[1] / RESOLUTION_MIN * 25.4 for t in tailles])
        cases = [r"\LJvignette{%.2fmm}{%.2fmm}{illustrations/%s.jpg}{%s}" % (q * h, h, i["image"], typo(i["legende"]))
                 for q, i in zip(rapports, r["images"])]
        corps = (r"\hspace{%.1fmm}%%" % INTERVALLE + "\n").join(c + "%\n" for c in cases)
        out.append(r"\expandafter\newcommand\csname LJalbum@%s\endcsname{%%" % r["id"] + "\n" + corps + "}")
        mini = min(t[0] / (q * h / 25.4) for t, q in zip(tailles, rapports))
        print(f"{r['id']:<12} hauteur {h:4.1f} mm, largeur {sum(rapports) * h + INTERVALLE * (len(rapports) - 1):5.1f} mm, {mini:.0f} ppp au moins")
    (EDITION / "textes" / "album.tex").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
