#!/usr/bin/env python3
"""Contrôle des citations du carnet dans les textes de présentation.

Chaque passage entre guillemets suivi d'un renvoi au feuillet (« … » (f. 12 r°)) est cherché dans la page citée : dans la lecture
suivie (abréviations développées) et dans la transcription. Les mots ajoutés entre crochets, les points de suspension, la casse,
les accents et la ponctuation ne comptent pas. Sans renvoi, le passage est cherché dans tout le carnet, puis dans les lettres.
usage : citations.py [--tout] [fichiers .tex]   (--tout : liste aussi les passages étrangers au carnet)
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
EDITION = ICI.parent
sys.path.insert(0, str(ICI))
import balisage  # noqa: E402

FICHIERS = ["intro_famille", "intro_interprete", "intro_carnet", "intro_cartes", "chronologie", "qui_est_qui", "avant_lire",
            "annexe_glossaire", "annexe_abreviations", "annexe_services", "arbres", *(f"chapitres/{c}" for c in ("I", "II", "III", "IV", "V", "VI", "VII"))]
RENVOI = re.compile(r"\bff?\.~?\s*((?:\d+~?\s*[rv]\\textsuperscript\{o\}(?:\s*(?:,|et|--|–|-)\s*)?|[rv]\\textsuperscript\{o\}(?:\s*(?:,|et|--|–|-)\s*)?)+)")


def norme(t: str) -> str:
    t = re.sub(r"\\textsuperscript\{([^{}]*)\}", r"\1", t)
    t = t.replace(r"\&", " et ").replace("&", " et ").replace("~", " ").replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae")
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def variantes(t: str) -> list[str]:
    """Le texte avec, puis sans les mots ajoutés entre crochets, les (?) et les suppressions […]."""
    t = t.replace("(?)", " ")
    avec = re.sub(r"[\[\]]", " ", t.replace("[…]", " "))
    sans = re.sub(r"\[[^\[\]]*\]", " ", t)
    return [norme(avec), norme(sans)]


def pages_citees(renvoi: str) -> list[tuple[int, str]]:
    out, f, plage = [], None, False
    for num, face, sep in re.findall(r"(\d+)?~?\s*([rv])\\textsuperscript\{o\}\s*(--|–|-|,|et)?", renvoi):
        f = int(num) if num else f
        if f is None:
            continue
        if plage and out:
            a, b = out[-1], (f, face)
            x = a
            while x != b and len(out) < 40:
                x = (x[0], "v") if x[1] == "r" else (x[0] + 1, "r")
                out.append(x)
        else:
            out.append((f, face))
        plage = sep in ("--", "–", "-")
    return out


ABREGES = [(r"\bMarg(?:te|\.)|\bMte\b", "Marguerite"), (r"(?<![\d,.])\b1\b(?![\d,.])", "un"), (r"\bs/", "sur "), (r"\bCoy\b", "Company"), (r"\b[Nn]s\b", "nous"),
           (r"\b[Dd]s\b", "dans"), (r"\bav\b", "avec"), (r"\btjs\b", "toujours"), (r"\b[Tt]t\b", "tout"), (r"\btte\b", "toute"), (r"\bcme\b", "comme")]


def developpe(t: str) -> str:
    """Les abréviations les plus courantes du carnet, développées mot à mot (l'ordre des mots reste celui de l'auteur)."""
    for a, b in ABREGES:
        t = re.sub(a, b, t)
    return t


def carnet() -> tuple[dict[tuple[int, str], list[str]], list[str]]:
    codico = yaml.safe_load((EDITION / "donnees" / "codicologie.yaml").read_text(encoding="utf-8"))["cliches"]
    P = {}
    for c in codico:
        if c["statut"] != "page":
            continue
        d = yaml.safe_load((EDITION / "donnees" / "pages" / f"{c['cliche']:03d}.yaml").read_text(encoding="utf-8"))
        lec = "\n".join(re.sub(r"^[=$+]\s*", "", l) for l in (d.get("lecture") or "").split("\n"))
        brut = " ".join(balisage._brut(r.corps) for r in balisage.analyser(d["transcription"]) if r.type == "texte")
        P[(c["feuillet"], c["face"])] = [*variantes(lec), *variantes(brut), *variantes(developpe(brut))]
    lettres = [norme(re.sub(r"\\footnote\{(?:[^{}]|\{[^{}]*\})*\}", " ", (EDITION / "textes" / "annexe_lettres.tex").read_text(encoding="utf-8")))]
    return P, lettres


def presente(q: str, textes: list[str]) -> bool:
    """Tous les segments de la citation (coupée aux […] et aux …) figurent-ils dans l'un des états du texte ?"""
    for v in (lambda s: re.sub(r"[\[\]]", " ", s), lambda s: re.sub(r"\[[^\[\]]*\]", "…", s)):
        seg = [norme(x) for x in re.split(r"\[…\]|\[\.\.\.\]|…|\.\.\.", v(q.replace("(?)", " "))) if norme(x)]
        if seg and any(all(f" {s} " in f" {t} " for s in seg) for t in textes):
            return True
    return False


def controler(fichiers: list[Path]) -> tuple[list[str], list[str], int]:
    P, lettres = carnet()
    tout = [t for v in P.values() for t in v]
    fautes, ailleurs, nb = [], [], 0
    for p in fichiers:
        t = re.sub(r"(?<!\\)%.*", "", p.read_text(encoding="utf-8"))
        for m in re.finditer(r"«\s*~?(.*?)~?\s*»", t, re.S):
            q = " ".join(m.group(1).split())
            if len(norme(q)) < 3:
                continue
            suite = t[m.end():m.end() + 420]
            fin = re.search(r"\n\s*\n|\\footnote|\\subsection", suite)
            suite = suite[:fin.start()] if fin else suite
            r = RENVOI.search(suite)
            suivante = re.search(r"«", suite)
            ligne = t.count("\n", 0, m.start()) + 1
            nb += 1
            if r:
                cites = pages_citees(r.group(1))
                T = [x for c in cites for x in P.get(c, [])]
                T += [" ".join(P[c][k] for c in cites if c in P) for k in range(4)]
                if presente(q, T):
                    continue
                ou = [f"{f} {c}" for (f, c), v in P.items() if presente(q, v)]
                if ou and suivante and suivante.start() < r.start():
                    continue  # renvoi de la citation suivante : le passage est ailleurs dans le carnet
                if presente(q, lettres):
                    continue
                fautes.append(f"{p.name}:{ligne} : « {q} » absent du f. {', '.join(f'{a} {b}' for a, b in cites)}" + (f" (trouvé au f. {', '.join(ou[:3])})" if ou else ""))
            elif not presente(q, tout) and not presente(q, lettres):
                ailleurs.append(f"{p.name}:{ligne} : « {q} »")
    return fautes, ailleurs, nb


def main() -> int:
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    F = [Path(x) for x in a] if a else [EDITION / "textes" / f"{x}.tex" for x in FICHIERS]
    fautes, ailleurs, nb = controler([f for f in F if f.exists()])
    for x in fautes:
        print("CITATION :", x)
    if "--tout" in sys.argv:
        for x in ailleurs:
            print("hors du carnet :", x)
    print(f"{nb} citations contrôlées ; {len(fautes)} à revoir ; {len(ailleurs)} passages sans renvoi et étrangers au carnet")
    return 1 if fautes else 0


if __name__ == "__main__":
    sys.exit(main())
