#!/usr/bin/env python3
"""Génère la source LaTeX de l'édition du Livre-Journal d'Hippolyte Combes.

Entrées (edition/donnees/) :
  codicologie.yaml   modèle matériel : feuillets, faces, ordre de lecture des 186 clichés
  pages/NNN.yaml     une page par cliché : transcription balisée, apparat, commentaires
  chapitres.yaml     division éditoriale en chapitres
  index.yaml         entités (personnes, lieux) et leurs formes, pour les index et les loci
Textes rédigés (edition/textes/*.tex) : pages liminaires, introduction, introductions de chapitre, annexes.
Sortie : edition/livre_journal.tex (à compiler deux fois avec XeLaTeX).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
EDITION = ICI.parent
RACINE = EDITION.parent
sys.path.insert(0, str(ICI))

import gabarit  # noqa: E402
import loci_index  # noqa: E402

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def charger(p: Path):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def folio(feuillet: int | None, face: str | None) -> str:
    if feuillet is None:
        return "Couverture"
    return r"f.~%d~%s" % (feuillet, r"r\textsuperscript{o}" if face == "r" else r"v\textsuperscript{o}")


def mois_de(date: str) -> str:
    """« Mardi 25 juillet 1916 » -> « Juillet 1916 » (premier mois cité, année suivante ou précédente)."""
    d = (date or "").lower()
    trouves = [(d.find(m), m) for m in MOIS if m in d]
    if trouves:
        k, m = min(trouves)
        an = re.search(r"(19\d\d)", d[k:]) or re.search(r"(19\d\d)", d)
        return m.capitalize() + (" " + an.group(1) if an else "")
    return ""


def texte(nom: str) -> str:
    """Contenu d'un texte rédigé (edition/textes/), avec résolution des \\input{textes/...} hors commentaires."""
    p = EDITION / "textes" / nom
    if not p.exists():
        return "%% texte manquant : %s\n" % nom
    s = p.read_text(encoding="utf-8")
    return re.sub(r"(?m)^([^%\n]*?)\\input\{textes/([^}]+)\}", lambda m: m.group(1) + texte(m.group(2)), s)


def image_fac(cliche: int, dossier: str) -> str:
    return f"{dossier}/{cliche:03d}.jpg"


def table_concordance(codico: list[dict], pages: dict) -> str:
    """Table des feuillets : ordre de lecture, feuillet et face, date, page."""
    lignes = []
    for c in sorted(codico, key=lambda c: (c["ordre"] is None, c["ordre"] if c["ordre"] is not None else c["cliche"])):
        n = c["cliche"]
        if c["statut"] == "doublon":
            continue
        p = pages.get(n, {})
        rem = []
        if c.get("orientation") == "paysage":
            rem.append("trav.")
        if "Seule face" in (c.get("remarque") or ""):
            rem.append("seule face")
        if "verso de ce feuillet est resté blanc" in (c.get("remarque") or ""):
            rem.append("verso blanc")
        lignes.append(r"%s & %s & \pageref{cl%03d} & %s \\" % (
            folio(c["feuillet"], c["face"]), gabarit.date_ed(p.get("date", "")), n, ", ".join(rem)))
    return "\n".join([
        r"\LJtableconcordance{%",
        "\n".join(lignes),
        "}{}",
    ])


def ouverture(ch: dict) -> str:
    """Page de gauche d'un chapitre : titre, carte (une, ou deux côte à côte à la même hauteur), étapes numérotées."""
    cartes = ch.get("cartes") or [f"carte_{ch['numero']}"]
    if len(cartes) == 1:
        c = r"\includegraphics[width=\textwidth]{cartes/pdf/%s.pdf}" % cartes[0]
    else:
        c = r"\hfill ".join(r"\includegraphics[height=\LJhauteurcarte]{cartes/pdf/%s.pdf}" % x for x in cartes)
    etapes = "\n".join(r"\LJetape{%s}{%s}" % (e["n"], e["texte"]) for e in ch.get("parcours", []))
    return r"\LJouverture{%s}{%s}{%s}{%s}{%s}" % (ch["numero"], ch["titre"], ch["periode"], c, etapes)


def pleine_page(ch: dict) -> str:
    """Photographie en regard de la première page du chapitre (page de droite ou de gauche, selon la longueur du texte)."""
    p = ch.get("photographie")
    return r"\LJpleinepage[%s]{%s}{%s}" % (p.get("largeur", r"\textwidth"), p["fichier"], p["legende"]) if p else ""


_ORDINAL = re.compile(r"(?<![\w\\{])(\d+(?=(?:ers|er|res|re|es|e)\b)|I(?=(?:er|re)\b)|(?=[XVI])X{0,3}(?:IX|IV|V?I{0,3})(?=e\b))(ers|er|res|re|es|e)(?!\w)")


def lisible(t: str) -> str:
    """Typographie du français courant : lettres supérieures (1er, 152e, Mme) et espaces insécables."""
    t = _ORDINAL.sub(r"\1\\textsuperscript{\2}", t)
    t = re.sub(r"\bM(mes|me|lles|lle)\b", r"M\\textsuperscript{\1}", t)
    t = re.sub(r"\bMe(?= [A-ZÉ][a-zé])", r"M\\textsuperscript{e}", t)
    t = re.sub(r"\bn°\s*", r"n\\textsuperscript{o}~", t)
    t = re.sub(r"(?<=\d) (?=(?:h|c|F|m|km|kg|francs?|centimes?|heures?|mètres?|kilomètres?|jours?)\b)", "~", t)
    t = re.sub(r"(?<=\dh|~h) (?=\d)", "~", t)
    t = re.sub(r"(?<=\d) (?=(?:%s)\b)" % "|".join(MOIS), "~", t)
    t = re.sub(r"\b(le|Le|à|À|au|vers|Vers|de|du|et|p\.|f\.|M\.|MM\.) (?=\d)", r"\1~", t)
    t = re.sub(r"\b(MM?\.|M\\textsuperscript\{\w+\}) (?=et\b|[A-ZÉ])", r"\1~", t)
    return t


def lecture_suivie(lecture: list[dict], pages: dict, chapitres: list[dict]) -> str:
    """Le carnet en français courant, d'après le champ « lecture » de chaque page.

    Une ligne « = date » ouvre une journée ; « $ » introduit les comptes ; « + » continue le paragraphe de la page
    précédente ; toute autre ligne est un paragraphe. Le feuillet est rappelé en marge. Un chapitre qui commence au
    milieu d'une journée prend son titre avant cette journée : on ne coupe pas le récit."""
    debut = {ch["premier_cliche"]: ch for ch in chapitres}
    out, titre = [], ""
    for c in lecture:
        n = c["cliche"]
        if n in debut:
            ch = debut[n]
            titre = r"\LJlecturechapitre{%s}{%s}{%s}" % (ch["numero"], ch["titre"], ch["periode"])
        txt = (pages[n].get("lecture") or "").strip()
        if not txt:
            continue
        if titre:
            jours = [i for i, x in enumerate(out) if x.startswith(r"\LJlecturejour")]
            out.insert(jours[-1] if jours and txt[0] != "=" else len(out), titre)
            titre = ""
        marque = r"\LJmarquefolio{%s}{cl%03d}" % (folio(c["feuillet"], c["face"]), n)
        for ligne in txt.split("\n"):
            ligne = ligne.strip()
            if not ligne:
                continue
            t = lisible(gabarit.editorial(ligne[1:].strip() if ligne[0] in "=$+" else ligne))
            if ligne[0] == "=":
                out.append(r"\LJlecturejour{%s}{%s}" % (t, marque))
            elif ligne[0] == "$":
                out.append(r"\LJlecturecomptes{%s%s}" % (marque, t))
            elif ligne[0] == "+":
                out.append(r"\LJlecturesuite{%s%s}" % (marque, t))
            else:
                out.append(r"\LJlecturepar{%s%s}" % (marque, t))
            marque = ""
    return "\n".join(out)


def construire(dossier_pages: Path, dossier_images: str, sortie: Path) -> None:
    codico = charger(EDITION / "donnees" / "codicologie.yaml")["cliches"]
    chapitres = charger(EDITION / "donnees" / "chapitres.yaml")["chapitres"]
    pages = {}
    for c in codico:
        p = dossier_pages / f"{c['cliche']:03d}.yaml"
        if c["statut"] in ("page", "couverture"):
            pages[c["cliche"]] = charger(p)
    lecture = sorted((c for c in codico if c["statut"] in ("page", "couverture")), key=lambda c: c["ordre"])
    info = {c["cliche"]: c for c in codico}

    # renvois (loci paralleli) et index
    entites = charger(EDITION / "donnees" / "index.yaml") if (EDITION / "donnees" / "index.yaml").exists() else {}
    occ = loci_index.occurrences(lecture, pages, entites)
    loci = loci_index.loci_par_page(lecture, occ, info)

    debut_chapitre = {ch["premier_cliche"]: ch for ch in chapitres}
    corps = []
    for c in lecture:
        n = c["cliche"]
        if n in debut_chapitre:
            ch = debut_chapitre[n]
            corps.append(ouverture(ch))
            corps.append("\\begin{LJgrandcorps}\n" + texte(f"chapitres/{ch['numero']}.tex") + "\n\\end{LJgrandcorps}")
            corps.append(pleine_page(ch))
        p = pages[n]
        meta = {
            "feuillet": folio(c["feuillet"], c["face"]),
            "cliche": f"{n:03d}",
            "mois": p.get("mois") or mois_de(p.get("date", "")),
            "label": f"cl{n:03d}",
            "image": image_fac(n, dossier_images),
            "paysage": c.get("orientation") == "paysage",
            "legende": r"Fac-similé — %s" % folio(c["feuillet"], c["face"]),
            "loci": loci.get(n, ""),
        }
        corps.append(gabarit.double_page(p, meta))

    concordance = table_concordance(codico, pages)

    tex = [
        (ICI / "preambule.tex").read_text(encoding="utf-8"),
        r"\begin{document}",
        texte("album.tex"),
        texte("liminaires.tex"),
        r"\tableofcontents",
        texte("avant_lire.tex"),
        texte("introduction.tex"),
        texte("titre_journal.tex"),
        *corps,
        texte("annexes.tex").replace("%LECTURE-SUIVIE%", lecture_suivie(lecture, pages, chapitres)),
        concordance,
        loci_index.index_latex(occ, info, entites),
        texte("colophon.tex"),
        r"\end{document}",
    ]
    sortie.write_text("\n".join(tex), encoding="utf-8")
    print(f"{sortie} : {len(lecture)} pages éditées, {len(chapitres)} chapitres")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default=str(EDITION / "donnees" / "pages"))
    ap.add_argument("--images", default="fac-similes")
    ap.add_argument("--sortie", default=str(EDITION / "livre_journal.tex"))
    a = ap.parse_args()
    construire(Path(a.pages), a.images, Path(a.sortie))
