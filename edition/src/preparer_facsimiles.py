#!/usr/bin/env python3
"""Prépare les fac-similés de l'édition à partir des photographies en haute définition.

Chaque cliché est redressé (inclinaison mesurée sur les bords du feuillet, là où la table est visible),
débarrassé des bandes de table le long des bords, réduit à 2 000 pixels sur son grand côté (environ 250 points par
pouce à la taille d'impression) et enregistré en JPEG progressif. Pour que les pages se suivent sans saut de ton,
l'éclairage est égalisé (division par le fond du papier très lissé : seules les variations à grande échelle,
reflets et dégradés de la prise de vue, sont corrigées ; l'encre et les taches ne le sont pas), puis un gain par
canal ramène le ton du papier (médiane des pixels clairs du centre de la page) à une valeur commune. L'écriture
n'est pas retouchée ; la couverture (cliché 1) est laissée telle quelle.
Sortie : edition/fac-similes/NNN.jpg (dossier régénérable, non versionné).

Pour le fichier d'impression en haute définition (construire.sh --impression), le grand côté, la qualité et le dossier de
sortie viennent des variables LJ_COTE, LJ_QUALITE et LJ_SORTIE : mêmes images, moins réduites et moins comprimées.
"""
from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageFilter

RACINE = Path(__file__).resolve().parents[2]
SRC = RACINE / "scans_haute_qualite"
DST = Path(os.environ.get("LJ_SORTIE") or RACINE / "edition" / "fac-similes")
CODICO = RACINE / "edition" / "donnees" / "codicologie.yaml"
COTE = int(os.environ.get("LJ_COTE", 2000))
QUALITE = int(os.environ.get("LJ_QUALITE", 60))
PAPIER = np.array([222.0, 218.0, 206.0])  # ton commun du papier (R, V, B)
MARQUE = b"fac-simile LJ : redresse, rogne sans toucher l'encre, eclairage et ton harmonises (v6)"
MARQUE_COUV = b"fac-simile LJ : couverture reduite sans retouche (v6)"


def masque_table(a: np.ndarray) -> np.ndarray:
    """Pixels du bois de la table et de son ombre sombre en bordure (brun/chaud, plus sombre que le papier)."""
    r, g, b = (a[..., i].astype(np.int32) for i in range(3))
    lum = (r + g + b) / 3
    h, w = lum.shape
    pap = np.percentile(lum[h // 4:3 * h // 4, w // 4:3 * w // 4], 70)
    return (((r - b) > 30) & (lum < 0.80 * pap)) | (((r - b) > 10) & (lum < 0.42 * pap))


def bande(m: np.ndarray, bord: str) -> np.ndarray:
    """Largeur de la bande de table depuis un bord, ligne par ligne (ou colonne par colonne)."""
    x = {"gauche": m, "droite": m[:, ::-1], "haut": m.T, "bas": m.T[:, ::-1]}[bord]
    nt = ~x
    return np.where(nt.any(axis=1), nt.argmax(axis=1), x.shape[1])


def masque_bord_table(m: np.ndarray) -> np.ndarray:
    """Masque des seuls pixels de table contigus aux 4 bords (n'inclut jamais l'intérieur du feuillet)."""
    h, w = m.shape
    out = np.zeros_like(m, dtype=bool)
    cols = np.arange(w)[None, :]
    rows = np.arange(h)[:, None]
    out |= cols < bande(m, "gauche")[:, None]
    out |= cols >= (w - bande(m, "droite")[:, None])
    out |= rows < bande(m, "haut")[None, :]
    out |= rows >= (h - bande(m, "bas")[None, :])
    return out


def inclinaison(m: np.ndarray) -> float:
    """Angle (degrés) déduit des bords gauche et droit du feuillet, quand la table y est visible."""
    angs = []
    for bord, signe in (("gauche", 1), ("droite", -1)):
        b = bande(m, bord).astype(float)
        k = len(b)
        y = np.arange(k)[int(k * .08):int(k * .92)]
        b = b[int(k * .08):int(k * .92)]
        if np.median(b) < 5:
            continue
        ok = b < np.percentile(b, 97)
        a, _ = np.polyfit(y[ok], b[ok], 1)
        angs.append(signe * np.degrees(np.arctan(a)))
    return float(np.mean(angs)) if angs else 0.0


def encre_proche(a: np.ndarray, bord: str, pap: float, bord_table: np.ndarray | None = None) -> int:
    """Distance (pixels) du bord à la première ligne ou colonne qui porte de l'écriture sur le feuillet."""
    r, g, b = (a[..., i].astype(np.int32) for i in range(3))
    lum = (r + g + b) / 3
    sombre = (lum < 0.62 * pap) & ((r - b) < 30)  # encre violette, noire ou crayon ; pas le bois de la table
    if bord_table is not None:
        sombre &= ~bord_table
    x = {"gauche": sombre.T, "droite": sombre.T[::-1], "haut": sombre, "bas": sombre[::-1]}[bord]
    lignes = np.where(x.sum(axis=1) >= 4)[0]
    return int(lignes[0]) if len(lignes) else x.shape[0]


def redresser_rogner(im: Image.Image) -> Image.Image:
    """Redresse le feuillet et rogne les bandes de table, sans jamais toucher l'écriture : le rognage d'un bord
    s'arrête avant la première trace d'encre sur le feuillet et ne dépasse pas 3,5 % de la dimension (borné par
    la bande de table) ; les coins découverts par la rotation prennent le ton du papier."""
    a = np.asarray(im)
    h, w = a.shape[:2]
    lum = a.astype(np.float32).mean(axis=2)
    centre = lum[h // 4:3 * h // 4, w // 4:3 * w // 4]
    pap = float(np.percentile(centre, 70))
    m0 = masque_table(a)
    bt0 = masque_bord_table(m0)
    ang = inclinaison(m0)
    # pas de rotation si l'écriture s'approche d'un bord plus que le déplacement des coins
    depl = np.tan(np.radians(abs(ang))) * max(w, h) / 2 + 6
    if 0.12 < abs(ang) < 2.5 and min(encre_proche(a, bd, pap, bt0) for bd in ("gauche", "droite", "haut", "bas")) > depl:
        c = a[h // 4:3 * h // 4, w // 4:3 * w // 4].reshape(-1, 3)
        clair = c[c.mean(axis=1) > np.percentile(c.mean(axis=1), 60)]
        fond = tuple(int(v) for v in np.median(clair, axis=0))
        im = im.rotate(-ang, resample=Image.BICUBIC, expand=False, fillcolor=fond)
        a = np.asarray(im)
    m = masque_table(a)
    bt = masque_bord_table(m)
    rog = {}
    for bord, dim in (("gauche", w), ("droite", w), ("haut", h), ("bas", h)):
        b = bande(m, bord)
        k = len(b)
        v = int(np.percentile(b[int(k * .05):int(k * .95)], 75))
        v = v + 2 if v > 2 else 0
        v = min(v, int(0.035 * dim), max(0, encre_proche(a, bord, pap, bt) - 6))
        rog[bord] = v
    return im.crop((rog["gauche"], rog["haut"], w - rog["droite"], h - rog["bas"]))


def harmoniser(im: Image.Image) -> Image.Image:
    """Éclairage égalisé (fond du papier très lissé), puis gain par canal ramenant le ton du papier à PAPIER."""
    a = np.asarray(im, dtype=np.float32)
    petit = im.resize((max(8, im.width // 8), max(8, im.height // 8)), Image.BILINEAR)
    fond = petit.filter(ImageFilter.MaxFilter(9)).filter(
        ImageFilter.GaussianBlur(radius=max(petit.width, petit.height) / 6))
    fond = np.maximum(np.asarray(fond.resize(im.size, Image.BICUBIC)).astype(np.float32), 40)
    a = a * (np.median(fond.reshape(-1, 3), axis=0) / fond)
    h, w, _ = a.shape
    c = a[int(h * .12):int(h * .88), int(w * .12):int(w * .88)].reshape(-1, 3)
    lum = c.mean(axis=1)
    papier = np.median(c[(lum > np.percentile(lum, 55)) & (lum < np.percentile(lum, 97))], axis=0)
    gain = np.clip(PAPIER / papier, 0.83, 1.2)
    return Image.fromarray(np.clip(a * gain + 0.5, 0, 255).astype(np.uint8))


def traiter(args):
    n, nom, statut = args
    out = DST / f"{n:03d}.jpg"
    src = SRC / nom
    marque = MARQUE_COUV if statut == "couverture" else MARQUE
    script_mtime = Path(__file__).stat().st_mtime
    if out.exists() and out.stat().st_mtime >= max(src.stat().st_mtime, script_mtime):
        with Image.open(out) as deja:
            if max(deja.size) <= COTE and deja.info.get("comment") == marque:
                return n, False
    with Image.open(src) as raw:
        im = raw.convert("RGB")
    if statut != "couverture":
        im = redresser_rogner(im)
    im.thumbnail((COTE, COTE), Image.LANCZOS)
    if statut != "couverture":
        im = harmoniser(im)
    im.save(out, "JPEG", quality=QUALITE, optimize=True, progressive=True, subsampling=0 if QUALITE >= 80 else 2, comment=marque)
    return n, True


def main():
    DST.mkdir(parents=True, exist_ok=True)
    with open(CODICO, encoding="utf-8") as f:
        cliches = yaml.safe_load(f)["cliches"]
    actifs = [(c["cliche"], c["fichier"], c["statut"]) for c in cliches if c["statut"] in ("page", "couverture")]
    for c in cliches:
        if c["statut"] == "doublon":
            obs = DST / f"{c['cliche']:03d}.jpg"
            if obs.exists():
                obs.unlink()
    with ProcessPoolExecutor(max_workers=int(os.environ.get("LJ_PROCESSUS", os.cpu_count()))) as ex:
        faits = sum(1 for _, f in ex.map(traiter, actifs) if f)
    print(f"{faits} fac-similés préparés dans {DST} ({len(actifs)} actifs)")


if __name__ == "__main__":
    main()
