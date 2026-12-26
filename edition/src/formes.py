#!/usr/bin/env python3
"""Contrôle du glossaire et de la table des abréviations contre la transcription.

glossaire : chaque forme citée (\\Gf{forme}) avec un renvoi (f.~\\Gr{12}) doit se lire sur la page indiquée.
abréviations : chaque forme de la table doit se lire au moins une fois dans le carnet.
usage : formes.py [glossaire|abreviations]"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
EDITION = ICI.parent
sys.path.insert(0, str(ICI))
import balisage  # noqa: E402


def pages() -> dict[tuple[int, str], str]:
    codico = yaml.safe_load((EDITION / "donnees" / "codicologie.yaml").read_text(encoding="utf-8"))["cliches"]
    P = {}
    for c in codico:
        if c["statut"] == "page":
            d = yaml.safe_load((EDITION / "donnees" / "pages" / f"{c['cliche']:03d}.yaml").read_text(encoding="utf-8"))
            P[(c["feuillet"], c["face"])] = "\n".join(balisage._brut(r.corps) for r in balisage.analyser(d["transcription"]) if r.type == "texte")
    return P


def simple(t: str) -> str:
    """Texte réduit aux lettres et aux signes : exposants, espaces, casse et ponctuation ne comptent pas."""
    t = re.sub(r"\\(?:LJsup|textsuperscript)\{([^{}]*)\}", r"\1", t)
    t = t.replace("~", " ").replace(r"\&", "&").replace("½", "1/2").replace("¼", "1/4").replace("œ", "oe").replace("Œ", "OE")
    t = re.sub(r"\\[a-zA-Z]+", "", t)
    return re.sub(r"[\s.,;:{}’'\-–—]", "", t).lower()


def glossaire(P) -> int:
    t = (EDITION / "textes" / "annexe_glossaire.tex").read_text(encoding="utf-8")
    fautes = 0
    S = {k: simple(v) for k, v in P.items()}
    for m in re.finditer(r"\\Ge\{((?:[^{}]|\{[^{}]*\})*)\}\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}", t):
        titre, corps = m.group(1), m.group(2)
        formes = [f.replace("(s)", "") for f in re.findall(r"\\Gf\{((?:[^{}]|\{[^{}]*\})*)\}", corps)] or [titre]
        lieux = [(int(n), {"r": "r", "v": "v"}[f]) for f, n in re.findall(r"\\G([rv])\{(\d+)\}", corps)]
        for loc in lieux:
            if loc not in S:
                print(f"glossaire : {titre} : feuillet inexistant {loc}"); fautes += 1; continue
            if not any(simple(x) in S[loc] for f in formes for x in re.split(r" ; |, ", f) if simple(x)):
                ailleurs = [f"{a} {b}" for (a, b), v in S.items() if any(simple(f) in v for f in formes if simple(f))]
                print(f"glossaire : {titre} : {formes} absent du f. {loc[0]} {loc[1]}" + (f" ; se lit aux ff. {', '.join(ailleurs[:6])}" if ailleurs else " ; ne se lit nulle part")); fautes += 1
    return fautes


def groupe(t: str, i: int) -> tuple[str, int]:
    """Contenu du groupe {…} qui s'ouvre en t[i], accolades imbriquées comprises, et position qui le suit."""
    n, k = 0, i
    while True:
        n += {"{": 1, "}": -1}.get(t[k], 0)
        k += 1
        if n == 0:
            return t[i + 1:k - 1], k


def ligne(t: str) -> str:
    """Texte sur une ligne, lettres suscrites remises à la suite, espaces simples ; accents, casse et ponctuation gardés."""
    t = re.sub(r"\\(?:LJsup|textsuperscript)\{([^{}]*)\}", r"\1", t).replace("~", " ").replace(r"\&", "&")
    t = t.replace("½", "1/2").replace("¼", "1/4").replace("’", "'")
    return re.sub(r"\s+", " ", t).strip()


def abreviations(P) -> int:
    """Chaque forme de la table \\LJabr{formes}{sens} se lit telle quelle, en mot entier, au moins une fois dans le carnet."""
    t = (EDITION / "textes" / "annexe_abreviations.tex").read_text(encoding="utf-8")
    t = t[t.index(r"\LJabrtitre{Jours"):]
    tout, fautes, vues = ligne("\n".join(P.values())), 0, 0
    for m in re.finditer(r"\\LJabr(?=\{)", t):
        formes, _ = groupe(t, m.end())
        formes = re.sub(r"\\textnormal\{(?:[^{}]|\{[^{}]*\})*\}", "", formes)
        for f in re.split(r"~?;|,(?!\d)", formes):
            f = ligne(f)
            if not f:
                continue
            vues += 1
            avant = r"(?<![A-Za-zÀ-ÿ])" if f[0].isalpha() else ""
            apres = r"(?![A-Za-zÀ-ÿ])" if f[-1].isalpha() else ""
            if not re.search(avant + re.escape(f) + apres, tout, re.IGNORECASE):
                print(f"abréviations : « {f} » ne se lit pas dans le carnet"); fautes += 1
    if not vues:
        print("abréviations : aucune forme reconnue dans la table"); fautes += 1
    return fautes


def main() -> int:
    P = pages(); quoi = sys.argv[1:] or ["glossaire", "abreviations"]; n = 0
    if "glossaire" in quoi:
        n += glossaire(P)
    if "abreviations" in quoi:
        n += abreviations(P)
    print(n, "formes à revoir")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
