#!/usr/bin/env python3
"""Exports de la transcription dans l'ordre de lecture restitué.

  transcriptions/livre_journal_transcription.md    lecture courante (Markdown ; soulignés, lettres suscrites,
                                                   biffures et ajouts rendus par des balises HTML simples)
  transcriptions/livre_journal_lecture_suivie.md   le carnet en français courant (champ « lecture » des pages)
  transcriptions/livre_journal_donnees.json        données complètes de chaque page (transcription balisée,
                                                   lecture suivie, apparat, registres, feuillet, cliché)
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import yaml

import balisage

EDITION = Path(__file__).resolve().parents[1]
RACINE = EDITION.parent
SORTIE = RACINE / "transcriptions"


def charger(p: Path):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def folio(c: dict) -> str:
    if c.get("feuillet") is None:
        return "couverture"
    return "f. %d %s" % (c["feuillet"], "r°" if c["face"] == "r" else "v°")


def md_ligne(s: str) -> str:
    """Balisage diplomatique -> Markdown/HTML lisible."""
    def groupe(s, i):
        prof, j = 0, i
        while j < len(s):
            if s[j] == "{":
                prof += 1
            elif s[j] == "}":
                prof -= 1
                if prof == 0:
                    return s[i + 1:j], j + 1
            j += 1
        return s[i + 1:], len(s)
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([a-zA-Z]+)", s[i:])
            if not m:
                out.append(html.escape(c, quote=False))
                i += 1
                continue
            nom = m.group(1)
            i += len(m.group(0))
            if nom in ("sl", "sll", "del", "add", "addm", "inc"):
                a, i = groupe(s, i)
                a = md_ligne(a)
                out.append({"sl": "<ins>%s</ins>", "sll": "<ins><ins>%s</ins></ins>", "del": "<del>%s</del>", "add": "\\%s/",
                            "addm": "\\%s/ (en marge)", "inc": "%s [?]"}[nom] % a)
            elif nom == "sur":
                a, i = groupe(s, i)
                b, i = groupe(s, i)
                out.append("%s [sur %s]" % (md_ligne(b), md_ligne(a)))
            elif nom == "fr":
                a, i = groupe(s, i)
                b, i = groupe(s, i)
                out.append("%s/%s" % (md_ligne(a), md_ligne(b)))
            elif nom == "ill":
                m2 = re.match(r"\[(\d+)\]", s[i:])
                if m2:
                    i += len(m2.group(0))
                    out.append("[%s mots illis.]" % m2.group(1))
                else:
                    out.append("[illis.]")
            elif nom == "lac":
                out.append("[lacune]")
            elif nom == "hfill":
                out.append("    ")
            elif nom == "trait":
                out.append(" ——")
        elif c == "^":
            a, i = groupe(s, i + 1)
            out.append("<sup>%s</sup>" % md_ligne(a))
        else:
            j = i
            while j < len(s) and s[j] not in "\\^":
                j += 1
            out.append(html.escape(s[i:j], quote=False))
            i = j
    return "".join(out)


def lecture_suivie(lecture: list[dict]) -> str:
    """Le carnet en français courant, chapitre par chapitre, journée par journée."""
    chapitres = {c["premier_cliche"]: c for c in charger(EDITION / "donnees" / "chapitres.yaml")["chapitres"]}
    propre = lambda t: re.sub(r"\\textsuperscript\{([^{}]*)\}", r"\1", t).replace("~", " ").replace("--", "–")
    md = ["# Hippolyte Combes, *Livre-Journal* — lecture suivie", "",
          "Le carnet en français courant : orthographe rétablie, abréviations développées, mots anglais traduits (sauf ceux du métier). "
          "Les mots entre crochets sont ajoutés par l'éditeur ; (?) signale une lecture incertaine. Le texte exact, ligne à ligne, est dans "
          "`livre_journal_transcription.md` et dans l'édition imprimée.", ""]
    titre: list[str] = []
    for c in lecture:
        if c["cliche"] in chapitres:
            ch = chapitres[c["cliche"]]
            titre = [f"## Chapitre {ch['numero']} — {propre(ch['titre'])}", "", f"*{propre(ch['periode'])}*", ""]
        t = (charger(EDITION / "donnees" / "pages" / f"{c['cliche']:03d}.yaml").get("lecture") or "").strip()
        if not t:
            continue
        if titre:  # un chapitre commencé au milieu d'une journée prend son titre avant cette journée, comme dans le livre
            jours = [i for i, x in enumerate(md) if x.startswith("### ")]
            k = jours[-1] if jours and not t.startswith("=") else len(md)
            md[k:k], titre = titre, []
        premier = True
        for l in t.split("\n"):
            marque = f" <sub>({folio(c)})</sub>" if premier else ""
            premier = False
            if l.startswith("= "):
                md += [f"### {l[2:]}{marque}", ""]
            elif l.startswith("$ "):
                md += [f"*Dépenses. {l[2:]}*{marque}", ""]
            elif l.startswith("+ ") and len(md) > 1 and md[-1] == "" and md[-2][:1] not in ("#", "*"):
                md[-2] += marque + " " + l[2:]  # suite du paragraphe de la page précédente
            else:
                md += [(l[2:] if l.startswith("+ ") else l) + marque, ""]
    return "\n".join(md)


def main() -> None:
    codico = charger(EDITION / "donnees" / "codicologie.yaml")["cliches"]
    lecture = sorted((c for c in codico if c["statut"] in ("page", "couverture")), key=lambda c: c["ordre"])
    SORTIE.mkdir(exist_ok=True)
    md = ["# Hippolyte Combes, *Livre-Journal* (25 juillet 1916 – 30 avril 1917)", "",
          "Cette transcription conserve les lignes du carnet dans l'ordre de lecture des feuillets reliés en tête. "
          "Le [livre](../edition/livre_journal.pdf) donne les aides à la lecture et le commentaire historique. "
          "Le détail des notes se trouve dans le [fichier de données](livre_journal_donnees.json).", "",
          "Le texte reproduit les mots <ins>soulignés</ins>, les lettres <sup>en exposant</sup> et les mots <del>biffés</del>. "
          "Les signes `\\ajout/` encadrent une insertion. Dans `5 [sur 2]`, le 5 recouvre le 2. "
          "`[?]` signale une lecture incertaine, `[illis.]` un signe illisible et `[lacune]` une perte matérielle.", ""]
    donnees = []
    for c in lecture:
        n = c["cliche"]
        p = charger(EDITION / "donnees" / "pages" / f"{n:03d}.yaml")
        md += [f"## {folio(c)} — {p.get('date', '')}", ""]
        if p.get("lieux"):
            md += [f"*{p['lieux']}*", ""]
        lignes = []
        for r in balisage.analyser(p["transcription"]):
            if r.type == "texte":
                pre = "    " * int(r.retrait) if r.retrait else ""
                lignes.append(f"{r.numero:>3}  {pre}{md_ligne(r.corps)}")
            elif r.type == "filet":
                lignes.append("     " + "—" * 12)
            else:
                lignes.append("")
        md += ["<pre>"] + lignes + ["</pre>", ""]
        donnees.append({"cliche": n, "fichier": c["fichier"], "ordre": c["ordre"], "feuillet": c.get("feuillet"),
                        "face": c.get("face"), "folio": folio(c),
                        **{k: p.get(k) for k in ("date", "mois", "lieux", "titre", "transcription", "lecture", "apparat",
                                                  "critique", "historique", "sources") if p.get(k) is not None}})
    (SORTIE / "livre_journal_lecture_suivie.md").write_text(lecture_suivie(lecture), encoding="utf-8")
    (SORTIE / "livre_journal_transcription.md").write_text("\n".join(md), encoding="utf-8")
    (SORTIE / "livre_journal_donnees.json").write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(donnees)} pages exportées -> {SORTIE}")


if __name__ == "__main__":
    main()
