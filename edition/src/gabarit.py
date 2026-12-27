"""Mise en page d'une double page : transcription et apparat (page paire), fac-similé (page impaire)."""
from __future__ import annotations

import re

from balisage import Rangee, _brut, analyser, rendre

HAUTEUR = {"texte": 1.0, "filet": 0.5}
LIGNE_DE_BASE = 0.76  # position de la ligne de base dans une rangée de texte (en interlignes)


def echapper(s: str) -> str:
    """Échappe un texte éditorial ordinaire (pas de balisage diplomatique)."""
    if s is None:
        return ""
    return (s.replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%")
             .replace("#", r"\#").replace("_", r"\_").replace("$", r"\$"))


_DIPLO = {"sll": r"\LJsll", "sl": r"\LJsl", "del": r"\LJdel", "addm": r"\LJaddm", "add": r"\LJadd",
          "inc": r"\LJinc", "fr": r"\LJfrac"}


def date_ed(s: str) -> str:
    """Date éditoriale (en-tête, concordance) : « 1er » avec l'exposant."""
    return re.sub(r"\b1er\b", r"1\\textsuperscript{er}", editorial(s))


def editorial(s: str) -> str:
    """Texte éditorial en LaTeX simple (en-tête, registres critique et historique).

    Convertit le balisage diplomatique qui y est cité (^{te}, \\sl{…}, \\inc{…}, \\ill…) et échappe
    les & % # laissés nus ; le reste (\\textit{}, « », etc.) passe tel quel."""
    if not s:
        return ""
    s = str(s).strip()
    s = re.sub(r"\\(sll|sl|del|addm|add|inc|fr)\{", lambda m: _DIPLO[m.group(1)] + "{", s)
    s = re.sub(r"\\sur\{(?:[^{}]|\{[^{}]*\})*\}\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1", s)
    s = re.sub(r"\\ill\[(\d+)\]", r"\\LJill{\1}", s)
    s = re.sub(r"\\ill(?![a-zA-Z{])", r"\\LJill{}", s)
    s = re.sub(r"(?<![\\\w{])(\d+)--(\d+)(?!\w)", r"\\mbox{\1--\2}", s)  # intervalle jamais coupé
    s = re.sub(r"\\lac(?![a-zA-Z])", r"\\LJlac{}", s)
    s = re.sub(r"\\trait(?![a-zA-Z])", "—", s)
    s = re.sub(r"\\hfill(?![a-zA-Z])\s*", " ", s)
    s = re.sub(r"«[ \t]+", "«~", s)
    s = re.sub(r"[ \t]+»", "~»", s)
    # Ne pas convertir ^ en \textsuperscript à l'intérieur d'un segment mathématique $...$
    parts = re.split(r"(\$[^$]*\$)", s)
    for idx in range(0, len(parts), 2):
        p = parts[idx]
        p = re.sub(r"\^\{([^{}]*)\}", r"\\textsuperscript{\1}", p)
        p = re.sub(r"\^([A-Za-z0-9])", r"\\textsuperscript{\1}", p)
        parts[idx] = p
    s = "".join(parts)
    s = re.sub(r"(?<!\\)([&%#])", r"\\\1", s)
    return s


def _hauteur(r: Rangee) -> float:
    if r.type == "blanc":
        return r.blanc
    return HAUTEUR[r.type]


def _signes_latex(rangees: list[Rangee], i: int) -> str:
    r = rangees[i]
    out = []
    for sg in r.signes:
        # hauteur couverte : de la rangée i jusqu'à la n-ième ligne de texte comprise
        h, vus, j = 0.0, 0, i
        while j < len(rangees):
            h += _hauteur(rangees[j])
            if rangees[j].type == "texte":
                vus += 1
                if vus == sg.n:
                    break
            j += 1
        emboites = [x.n for x in r.signes if x.nom == "crochet"]
        if sg.nom == "crochet" and len(emboites) > 1 and sg.n == max(emboites):
            out.append(r"\LJcrochet[1.6mm]{%.3f}" % h)  # deux crochets emboîtés : le grand à l'extérieur
        elif sg.nom == "accolade":
            out.append(r"\LJaccolade{%.3f}{%s}" % (h, rendre(sg.etiquette)))
        else:
            out.append(r"\LJ%s{%.3f}" % (sg.nom, h))
    return "".join(out)


def colonne_transcription(rangees: list[Rangee]) -> tuple[str, dict[int, float]]:
    """Renvoie le LaTeX des rangées et la position (ligne de base, en interlignes) de chaque ligne."""
    lignes, positions, y = [], {}, 0.0
    for i, r in enumerate(rangees):
        if r.type == "texte":
            positions[r.numero] = y + LIGNE_DE_BASE
            num = str(r.numero) if r.numero % 5 == 0 else ""
            if num and sum(sg.nom == "crochet" for sg in r.signes) > 1:
                num += r"\hspace{1.6mm}"  # le grand crochet de deux crochets emboîtés est décalé d'autant
            # trait de l'auteur : au milieu de la ligne, longueur fixe ; en fin de ligne, jusqu'au bout de la colonne
            latex = re.sub(r"\\LJtrait\{\}(?=\s*[^\s}])", r"\\LJtraitc{}", r.latex)
            pleine = r"\hfill" in latex or (r"\LJtrait{}" in latex and r.alignement == "g")
            macro = r"\LJtp" if pleine else r"\LJt"
            lignes.append("%s{%s}{%g}{%s}{%s}{%s}" % (
                macro, num, 1.2 * r.retrait, r.alignement, _signes_latex(rangees, i), latex))
        elif r.type == "filet":
            lignes.append(r"\LJf{%s}{%g}" % (r.filet_pos, r.filet_frac))
        else:
            lignes.append(r"\LJb{%g}" % r.blanc)
        y += _hauteur(r)
    return "\n".join(lignes), positions


TYPES_IMPRIMES = frozenset({
    "abreviation", "emprunt", "autre", "correction", "compte", "signe", "disposition",
})


def _langue(note: str) -> str:
    """Langue d'un emprunt : latin si la note le marque comme tel, anglais sinon."""
    return "lat." if re.search(r"^(?:lat\.|latin)\b|\((?:lat\.|latin)\)", note) else "angl."


def _sans_langue(note: str, lemme: str) -> str:
    """Retire de la note d'un emprunt la mention de langue, que l'apparat imprime déjà (« angl. », « lat. »)."""
    n = re.sub(r"^\s*(angl\.|anglais|lat\.|latin)\s*:?\s*", "", note)
    n = re.sub(r"^\((?:latin|anglais|angl\.)\)\s*|\s*\((?:latin|anglais|angl\.)\)", "", n)
    l = re.escape(re.sub(r"\\[a-z]+\{([^{}]*)\}", r"\1", str(lemme)).strip())
    n = re.sub(r"\s*\((?:anglais|angl\.)\s+%s\)" % l, "", n, flags=re.I) if l else n
    n = re.sub(r"^(?:angl\.|anglais)\s+%s\s*:\s*" % l, "", n, flags=re.I) if l else n
    return n.strip()


def _note(e: dict) -> str:
    lemme = e.get("lemme", "")
    lemme = "" if lemme is None else str(lemme)
    note = e.get("note", "")
    note = "" if note is None else str(note)
    t = e.get("type", "")
    lemme = re.sub(r"\s*\\hfill\s*", " … ", lemme)  # un blanc de la ligne ne s'imprime pas dans le lemme
    if t == "ajout":
        lemme = re.sub(r"\\addm?\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1", lemme)  # le mot ajouté, sans ses signes
    lem = rendre(lemme) if lemme else ""
    if t == "emprunt":
        corps = r"\textit{%s} " % _langue(note) + _angl(editorial(_sans_langue(note, lemme))) if note else ""
    elif t == "abreviation":
        # le développement en italique ; un commentaire (après « ; », « : » ou parenthèse finale/avant ;/:) en romain
        m = re.search(r" ; | : | \((?=[^)]*\)(?:\s*$| ; | : |\. ))", note)
        dev, sep, reste = (note[:m.start()], m.group(0), note[m.end():]) if m else (note, "", "")
        doute = re.match(r"(?:sans doute|peut-être) ", dev)  # la réserve de l'éditeur reste en romain
        tete = doute.group(0) if doute else ""
        corps = tete + r"\textit{%s}" % editorial(dev[len(tete):]) + (sep + _angl(editorial(reste)) if sep else "")
    else:
        corps = _angl(editorial(note))
    # « illis. » en italique, comme dans la transcription (\LJill)
    lem, corps = (x.replace("[illis.]", r"[\textit{illis.}]") for x in (lem, corps))
    if lem:
        # lemme court : jamais coupé en fin de ligne
        if len(_brut(lemme)) <= 24:
            lem = r"\mbox{%s}" % lem
        return r"{\LJpolice %s}\,]\enspace %s" % (lem, corps)
    return corps


def _angl(s: str) -> str:
    """« angl. » en italique, comme dans les notes d'emprunt."""
    return re.sub(r"(?<![\\\w{])angl\.", r"\\textit{angl.}", s)


def note_marge(entree: dict) -> dict | None:
    """La version destinée au lecteur. L'entrée complète demeure dans les données."""
    marge = entree.get("marge", entree["type"] in TYPES_IMPRIMES)
    if marge is False:
        return None
    if marge is True:
        return entree
    if isinstance(marge, str) and marge.strip():
        return {**entree, "note": marge}
    raise ValueError(f"champ marge invalide à la ligne {entree['ligne']}")


def colonne_apparat(apparat: list[dict], positions: dict[int, float], textes: dict[int, str]) -> str:
    """Rassemble les aides à la lecture par ligne, dans l'ordre des mots du carnet.

    Les indications automatiques de rature, d'ajout ou de surcharge servent à la
    vérification. La transcription porte déjà les signes destinés au lecteur.
    """
    par_ligne: dict[int, list[tuple[int, int, str]]] = {}
    for entree in apparat:
        e = note_marge(entree)
        if e is None:
            continue
        n = int(e["ligne"])
        lig = textes.get(n, "")
        brut = _brut(str(e.get("lemme") or "")).strip()
        pos = -1
        if brut and lig:
            # Priorité aux mots entiers (évite par exemple 'a' dans 'au').
            m = re.search(r"(?<!\w)" + re.escape(brut) + r"(?!\w)", lig)
            pos = m.start() if m else lig.find(brut)
        liste = par_ligne.setdefault(n, [])
        liste.append((pos if pos >= 0 else 10 ** 6, len(liste), _note(e)))
    out = []
    for n in sorted(par_ligne):
        if n not in positions:
            raise ValueError(f"note d'apparat sur une ligne inexistante : {n}")
        txt = r"~\textbar\ ".join(x[2] for x in sorted(par_ligne[n]))
        out.append(r"\LJapp{%.3f}{\textbf{\LJchiffres %d}\enspace %s}" % (positions[n], n, txt))
    return "\n".join(out)


def double_page(page: dict, meta: dict) -> str:
    """LaTeX de la double page. ``meta`` : feuillet, cliché, mois, image, légende, label."""
    rangees = analyser(page["transcription"])
    trans, positions = colonne_transcription(rangees)
    textes = {r.numero: _brut(r.corps) for r in rangees if r.type == "texte"}
    app = colonne_apparat(page.get("apparat", []), positions, textes)
    blocs = []
    if page.get("critique"):
        blocs.append(r"\LJregcritique{%s}" % editorial(page["critique"]))
    if meta.get("loci"):
        blocs.append(r"\LJregloci{%s}" % meta["loci"])
    if page.get("historique"):
        blocs.append(r"\LJreghistoire{%s}" % editorial(page["historique"]))
    registres = [r"\LJdebutreg"] if blocs else []
    for k, b in enumerate(blocs):
        if k:
            registres.append(r"\LJsepreg{%s}" % ("22mm" if k == 1 else "38mm"))
        registres.append(b)
    entete = r"\LJentete{%s}{%s}{%s}{%s}{%s}" % (
        meta["feuillet"], meta["cliche"], date_ed(page.get("date", "")),
        editorial(page.get("lieux", "")), editorial(page.get("titre", "")))
    return "\n".join([
        "%% ---- %s (cliché %s) ----" % (meta["feuillet"], meta["cliche"]),
        r"\LJpagepaire",
        r"\renewcommand{\LJmois}{%s}" % meta["mois"],
        r"\phantomsection\label{%s}\renewcommand{\LJlabelcourant}{%s}" % (meta["label"], meta["label"]),
        r"\LJpagetranscription{%s}{%%" % entete,
        trans + "}{%",
        app + "}{%",
        "\n".join(registres) + "}",
        r"\renewcommand{\LJfolio}{%s}" % meta["legende"],
        r"\phantomsection\label{%s-fac}" % meta["label"],
        (r"\LJfacsimilepaysage{%s}" if meta.get("paysage") else r"\LJfacsimile{%s}") % meta["image"],
    ])
