#!/usr/bin/env python3
"""Annexe « Sources des illustrations » : relève les images d'époque citées par l'édition et écrit
textes/annexe_illustrations.tex à partir de illustrations/epoque/catalogue.yaml (auteur, source, licence).
Les photographies de famille sont créditées ensemble ; leur provenance est dans illustrations/famille.yaml.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

EDITION = Path(__file__).resolve().parents[1]


def _tex(s: str) -> str:
    s = str(s or "").strip()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\\textit{\1}", s)
    s = s.replace("&", r"\&").replace("%", r"\%").replace("#", r"\#").replace("_", r"\_")

    def lien(m):
        brut = m.group(0)
        url = brut.rstrip(".,;")
        # Une parenthèse de la phrase reste hors du lien ; une parenthèse
        # équilibrée appartenant à l'URL reste dans celui-ci.
        while url.endswith(")") and url.count(")") > url.count("("):
            url = url[:-1]
        ponctuation = brut[len(url):]
        url = url.replace(r"\_", "_").replace(r"\%", "%").replace(r"\&", "&").replace(r"\#", "#")
        return r"\url{%s}" % url + ponctuation
    s = re.sub(r"https?://\S+", lien, s)
    return s


MOIS = ("janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|"
        "January|February|March|April|May|June|July|August|September|October|November|December")


def _typo(s: str) -> str:
    """Typographie de l'éditeur, hors des adresses (\\url{…}) : demi-cadratin dans les intervalles de
    nombres, n\\textsuperscript{o}, 1\\textsuperscript{er}, espaces insécables (jour et mois, sigle ou
    abréviation et numéro, nombre et unité)."""
    morceaux = re.split(r"(\\url\{[^}]*\})", s)
    for i in range(0, len(morceaux), 2):
        t = morceaux[i]
        # intervalles : 1890-1900, 1862-1914 (pas les cotes du type 224-8 ou 1/2-013396-G)
        t = re.sub(r"(?<![\w/.\-])(\d{2,4})-(\d{2,4})(?![\w/\-])", r"\1--\2", t)
        t = re.sub(r"\b1er\b", r"1\\textsuperscript{er}", t)
        t = re.sub(r"n°\s*", r"n\\textsuperscript{o}~", t)
        t = re.sub(r"\b(\d{1,2}|1\\textsuperscript\{er\}) (%s)\b" % MOIS, r"\1~\2", t)
        t = re.sub(r"\b(%s) (\d{4})\b" % MOIS, r"\1~\2", t)  # mois et année : insécable
        t = re.sub(r"\b(Q|A|C|inv\.|f\.|p\.|réf\.|Nr\.|vol\.|t\.) (\d)", r"\1~\2", t)
        t = re.sub(r"(\d) (km|ans)\b", r"\1~\2", t)
        t = t.replace("CC0", r"CC{\LJchiffres 0}")
        t = re.sub(r"\bca\. (\d)", r"ca.~\1", t)  # zéro aligné : « CC0 » n'est pas « CCo »
        morceaux[i] = t
    return "".join(morceaux)


def _majuscule(s: str) -> str:
    """Majuscule initiale (première lettre hors commande LaTeX)."""
    m = re.match(r"((?:\\[A-Za-z]+\{)*)([^\W\d_])", s)
    return s if not m else s[:m.end(1)] + m.group(2).upper() + s[m.end(2):]


def images_citees() -> list[str]:
    """Images d'époque citées par l'édition, dans l'ordre du livre : introduction, photographies des chapitres, annexes."""
    T = EDITION / "textes"
    chap = yaml.safe_load((EDITION / "donnees" / "chapitres.yaml").read_text(encoding="utf-8"))["chapitres"]

    def entrees(fichier: str) -> list[Path]:
        txt = (T / fichier).read_text(encoding="utf-8")
        return [T / m.group(1).split("/", 1)[1] for m in re.finditer(r"\\input\{(textes/[^}]+)\}", txt)]

    sources = [p.read_text(encoding="utf-8") for p in entrees("introduction.tex") if p.exists()]
    for c in chap:
        f = T / "chapitres" / f"{c['numero']}.tex"
        sources += [f.read_text(encoding="utf-8")] if f.exists() else []
        sources += [(c.get("photographie") or {}).get("fichier", "")]
    sources += [p.read_text(encoding="utf-8") for p in entrees("annexes.tex") if p.exists() and p.name != "annexe_illustrations.tex"]
    vus: list[str] = []
    for s in sources:
        for m in re.finditer(r"illustrations/epoque/([A-Za-z0-9_\-]+\.(?:jpe?g|png))", s):
            if m.group(1) not in vus:
                vus.append(m.group(1))
    return vus


def main() -> None:
    epoque = yaml.safe_load((EDITION / "illustrations" / "epoque" / "catalogue.yaml").read_text(encoding="utf-8")) or {}
    lignes = []
    for nom in images_citees():
        e = epoque[nom]
        credit = e.get("credit") or "%s, %s. %s. Source : %s" % (e.get("lieu", ""), e.get("date", ""), e.get("auteur", ""), e.get("source", ""))
        lignes.append(r"\item " + _majuscule(_typo(_tex(credit))))
    autres = ""
    if lignes:
        autres = (
            "\n\\textbf{Les autres images :}\n"
            "\\begin{itemize}[nosep,leftmargin=1.2em]\n"
            f"{chr(10).join(lignes)}\n"
            "\\end{itemize}\n"
        )
    tex = r"""\section{Sources des illustrations}\label{annexe-illustrations}

{\small \textbf{Le carnet et les lettres.} Les fac-similés du carnet reproduisent les photographies prises le 26~novembre 2025, redressées et recadrées au bord du feuillet ; l'éclairage et le ton du papier sont égalisés d'une page à l'autre, l'écriture n'est pas retouchée. Ceux des lettres, des \textit{Feuillets de Route} et du manuel de Plumon reproduisent les images communiquées par la famille, les dernières en octobre 2026.

\textbf{La famille.} Les photographies de famille viennent des albums et des études de Pierre Combes ; les portraits militaires, conservés à Toulouse chez François Combes, ont été transmis comme le carnet par Maurice Combes. Pierre-Alain Hauseux les a rassemblées. Elles ont été redressées, recadrées et ramenées à un même ton. Pour trois portraits ronds, trop serrés dans l'original (François et Françoise Combes, Madeleine Vincens), le fond a été un peu prolongé autour de la tête. Les personnes ont été identifiées d'après les légendes de Pierre Combes.

\textbf{Les cartes} ont été dessinées pour cette édition : relief d'après Copernicus DEM GLO-30 (© DLR e.V. 2010--2014 et © Airbus Defence and Space GmbH 2014--2018, programme Copernicus) et Natural Earth (domaine public) ; routes, villages, bois, rues, cours d'eau : IGN, BD~CARTO et BD~TOPO (Licence Ouverte~2.0). Le fond est actuel, sans les autoroutes.
""" + autres + "\\par}\n"
    tex = re.sub(r"«[ \t]+", "«~", re.sub(r"[ \t]+»", "~»", tex))  # guillemets insécables
    (EDITION / "textes" / "annexe_illustrations.tex").write_text(tex, encoding="utf-8")
    print(f"{len(lignes)} images d'époque -> textes/annexe_illustrations.tex")


if __name__ == "__main__":
    main()
