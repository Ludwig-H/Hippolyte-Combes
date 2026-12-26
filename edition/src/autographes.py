#!/usr/bin/env python3
"""Écriture d'Hippolyte Combes en tracés vectoriels, pour la couverture.

Écrit dans illustrations/, d'après la couverture du carnet :
  autographe_titre.svg    « Livre-Journal »
  autographe_dates.svg    un trait, « Du 25 juillet 1916 / au 30 avril 1917 », un trait

Méthode : on rapporte chaque point à la teinte du papier alentour, ce qui ne laisse que l'encre ; on lisse le long des traits,
jamais en travers, ce qui efface le grain du papier sans changer le dessin des lettres ; on suit le bord de l'encre et on
l'ajuste en courbes de Bézier. Rien n'est redessiné à la main. À relancer seulement pour refaire ces tracés (demande scipy).
"""
from __future__ import annotations

from pathlib import Path

import contourpy
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

EDITION = Path(__file__).resolve().parents[1]
CLICHES = EDITION.parent / "scans_haute_qualite"
ENCRE = "#2e2263"
AGRANDI = 3  # les contours sont suivis sur une image agrandie trois fois


# --- l'encre seule
def rapport_au_papier(v: np.ndarray, flou: float, carreau: int = 64) -> np.ndarray:
    """1 sur le papier, moins de 0,7 dans l'encre, quel que soit l'éclairage."""
    h, l = v.shape
    papier = np.array([[np.percentile(v[max(0, y - carreau):y + 2 * carreau, max(0, x - carreau):x + 2 * carreau], 70)
                        for x in range(0, l, carreau)] for y in range(0, h, carreau)], "float32")
    papier = Image.fromarray(ndi.gaussian_filter(papier, 1.2)).resize((papier.shape[1] * carreau, papier.shape[0] * carreau), Image.BICUBIC)
    return ndi.gaussian_filter(v / np.asarray(papier)[:h, :l], flou).astype("float32")


def direction_des_traits(r: np.ndarray, fin: float, large: float) -> tuple[np.ndarray, np.ndarray]:
    gx, gy = ndi.gaussian_filter(r, fin, order=(0, 1)), ndi.gaussian_filter(r, fin, order=(1, 0))
    a, b, c = (ndi.gaussian_filter(z, large) for z in (gx * gx, gx * gy, gy * gy))
    angle = 0.5 * np.arctan2(2 * b, a - c) + np.pi / 2
    return np.cos(angle).astype("float32"), np.sin(angle).astype("float32")


def lisser_le_long(r: np.ndarray, portee: float, passes: int, fin: float, large: float, marge: int) -> np.ndarray:
    """Moyenne pondérée le long de la direction des traits, au voisinage de l'encre."""
    h, l = r.shape
    pres = ndi.binary_dilation(ndi.gaussian_filter(r, 2.5) < 0.86, iterations=marge)
    r = np.where(pres, r, np.maximum(ndi.gaussian_filter(r, 3), 0.95)).astype("float32")
    y0, x0 = (v.astype("float32") for v in np.nonzero(pres))
    pas = int(2.4 * portee)
    for _ in range(passes):
        tx, ty = direction_des_traits(r, fin, large)
        somme, poids = r[pres].copy(), 1.0
        for sens in (1, -1):
            y, x, dx, dy = y0.copy(), x0.copy(), tx[pres] * sens, ty[pres] * sens
            for i in range(1, pas + 1):
                x += dx
                y += dy
                p = np.exp(-0.5 * (i / portee) ** 2)
                somme += p * ndi.map_coordinates(r, (y, x), order=1, mode="nearest")
                poids += p
                yi, xi = np.clip(np.rint(y), 0, h - 1).astype("int32"), np.clip(np.rint(x), 0, l - 1).astype("int32")
                nx, ny = tx[yi, xi], ty[yi, xi]
                signe = np.where(nx * dx + ny * dy < 0, -1, 1).astype("float32")
                dx, dy = nx * signe, ny * signe
        r = r.copy()
        r[pres] = somme / poids
    return r


# --- les contours
def aire(p: np.ndarray) -> float:
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)))


def adoucir(p: np.ndarray, portee: float, pas: float = 2.0) -> np.ndarray:
    """Points à intervalles réguliers sur un contour fermé, adouci sur une courte portée."""
    q = p[:-1] if np.allclose(p[0], p[-1]) else p
    z = np.vstack([q, q[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(z, axis=0).T))]
    n = max(12, int(d[-1] / pas))
    t = np.linspace(0, d[-1], n, endpoint=False)
    k = np.exp(-2 * (np.pi * np.fft.fftfreq(n, d[-1] / n) * min(portee, d[-1] / 14)) ** 2)
    return np.c_[tuple(np.fft.ifft(np.fft.fft(np.interp(t, d, z[:, i])) * k).real for i in (0, 1))]


def contours(r: np.ndarray, seuil: float, plein: float, creux: float, portee: float) -> list[np.ndarray]:
    grand = np.asarray(Image.fromarray(r).resize((r.shape[1] * AGRANDI, r.shape[0] * AGRANDI), Image.BICUBIC))
    lignes = [p - 2 for p in contourpy.contour_generator(z=np.pad(grand, 2, constant_values=1.2)).lines(seuil) if len(p) > 8]
    sens = np.sign(aire(max(lignes, key=lambda p: abs(aire(p)))))
    return [adoucir(p, portee) for p in lignes if aire(p) * sens > plein or -aire(p) * sens > creux]


# --- les courbes de Bézier (méthode de Schneider, angles gardés)
def unite(v: np.ndarray) -> np.ndarray:
    n = np.hypot(*v)
    return v / n if n else v


def point(b: np.ndarray, u: np.ndarray) -> np.ndarray:
    u = u[:, None]
    return (1 - u) ** 3 * b[0] + 3 * (1 - u) ** 2 * u * b[1] + 3 * (1 - u) * u ** 2 * b[2] + u ** 3 * b[3]


def courbe(p: np.ndarray, u: np.ndarray, t1: np.ndarray, t2: np.ndarray) -> np.ndarray:
    a1, a2 = (3 * (1 - u) ** 2 * u)[:, None] * t1, (3 * (1 - u) * u ** 2)[:, None] * t2
    reste = p - ((1 - u) ** 3 + 3 * (1 - u) ** 2 * u)[:, None] * p[0] - (3 * (1 - u) * u ** 2 + u ** 3)[:, None] * p[-1]
    c00, c01, c11, x0, x1 = (a1 * a1).sum(), (a1 * a2).sum(), (a2 * a2).sum(), (a1 * reste).sum(), (a2 * reste).sum()
    det, corde = c00 * c11 - c01 * c01, np.hypot(*(p[-1] - p[0]))
    k1, k2 = ((x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det) if abs(det) > 1e-9 else (0, 0)
    if min(k1, k2) < 1e-3 * corde or max(k1, k2) > 4 * corde + 1:
        k1 = k2 = corde / 3
    return np.array([p[0], p[0] + t1 * k1, p[-1] + t2 * k2, p[-1]])


def recaler(b: np.ndarray, p: np.ndarray, u: np.ndarray) -> np.ndarray:
    d, b1, t = point(b, u) - p, 3 * np.diff(b, axis=0), u[:, None]
    b2 = 2 * np.diff(b1, axis=0)
    q1, q2 = (1 - t) ** 2 * b1[0] + 2 * (1 - t) * t * b1[1] + t * t * b1[2], (1 - t) * b2[0] + t * b2[1]
    n, m = (d * q1).sum(1), (q1 * q1).sum(1) + (d * q2).sum(1)
    sur = np.abs(m) > 1e-9
    return np.maximum.accumulate(np.clip(np.where(sur, u - n / np.where(sur, m, 1), u), 0, 1))


def ajuster(p: np.ndarray, t1: np.ndarray, t2: np.ndarray, ecart: float, sortie: list[np.ndarray]) -> None:
    if len(p) < 4:
        k = np.hypot(*(p[-1] - p[0])) / 3
        sortie.append(np.array([p[0], p[0] + t1 * k, p[-1] + t2 * k, p[-1]]))
        return
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = u / u[-1]
    for _ in range(12):
        b = courbe(p, u, t1, t2)
        erreur = ((point(b, u) - p) ** 2).sum(1)
        if erreur.max() < ecart ** 2:
            sortie.append(b)
            return
        if erreur.max() > (16 * ecart) ** 2:
            break
        u = recaler(b, p, u)
    k = int(np.clip(erreur.argmax(), 3, len(p) - 4)) if len(p) >= 8 else len(p) // 2
    t = unite(p[max(0, k - 4)] - p[min(len(p) - 1, k + 4)])
    ajuster(p[:k + 1], t1, t, ecart, sortie)
    ajuster(p[k:], -t, t2, ecart, sortie)


def bezier(q: np.ndarray, ecart: float, angle: float = 50, bras: int = 7) -> list[np.ndarray]:
    n, a, b = len(q), q - np.roll(q, bras, 0), np.roll(q, -bras, 0) - q
    tourne = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    coins: list[int] = []
    for i in range(n):
        if tourne[i] > angle and tourne[i] == max(tourne[(i + j) % n] for j in range(-bras, bras + 1)) and (not coins or i - coins[-1] > bras):
            coins.append(i)
    debut, fin = (lambda z: unite((z[1:6] - z[0]).mean(0))), (lambda z: unite((z[-6:-1] - z[-1]).mean(0)))
    sortie: list[np.ndarray] = []
    if len(coins) < 2:
        i = coins[0] if coins else int(tourne.argmin())
        z, t = np.vstack([np.roll(q, -i, 0), q[i]]), unite(q[(i + 3) % n] - q[(i - 3) % n])
        ajuster(z, *((debut(z), fin(z)) if coins else (t, -t)), ecart, sortie)
    else:
        for c, d in zip(coins, coins[1:] + [coins[0] + n]):
            z = np.take(q, range(c, d + 1), 0, mode="wrap")
            ajuster(z, debut(z), fin(z), ecart, sortie)
    return sortie


def ecrire(nom: str, titre: str, traces: list[np.ndarray], ecart: float) -> None:
    coin, bout = np.min([p.min(0) for p in traces], 0), np.max([p.max(0) for p in traces], 0)
    f = lambda v: "%.1f %.1f" % tuple(v - coin)
    d = " ".join("M" + f(c[0][0]) + "".join("C" + " ".join(map(f, b[1:])) for b in c) + "Z" for c in (bezier(p, ecart) for p in traces))
    l, h = bout - coin
    (EDITION / "illustrations" / f"{nom}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l:.1f} {h:.1f}"><title>{titre}</title>'
        f'<path fill="{ENCRE}" fill-rule="evenodd" d="{d}"/></svg>\n', encoding="utf-8")
    print(f"{nom}.svg : {len(traces)} contours, {d.count('C')} courbes")


def couverture_du_carnet() -> np.ndarray:
    """L'encre de l'étiquette : la photographie rapportée au papier bleu, sans la reliure rouge du haut."""
    im = np.asarray(Image.open(CLICHES / "20251126_092853.jpg").convert("RGB").crop((60, 600, 1870, 2250))).astype("float32")
    v = im @ np.array((0, 0.35, 0.65), "float32")  # dans le bleu, le papier est clair et l'encre sombre
    reliure = ndi.binary_dilation(im[..., 0] > im[..., 2] * 0.9, iterations=5)
    reliure[80:], reliure[:30] = False, True
    v[reliure] = np.median(v[60:140])
    r = rapport_au_papier(v, 1.0)
    r[reliure] = 1.05
    return r


def titre(r: np.ndarray) -> None:
    p = contours(lisser_le_long(r, 10, 6, 1.4, 5, 16), 0.73, 2400, 500, 7)
    ecrire("autographe_titre", "Livre-Journal (couverture du carnet)", p, 1.0)


def dates(r: np.ndarray) -> None:
    """Écriture plus petite et plus chargée d'encre : lissage plus léger, et l'on rouvre les boucles visibles sur la photographie."""
    p = contours(lisser_le_long(r, 9, 5, 1.2, 3.4, 14), 0.66, 1500, 130, 4)
    sens = np.sign(aire(max(p, key=lambda q: abs(aire(q)))))
    creux = [q.mean(0) for q in p if aire(q) * sens < 0]
    boucles = [q for q in contours(lisser_le_long(r, 4, 2, 1.0, 2.0, 14), 0.62, 1500, 900, 3)
               if aire(q) * sens < 0 and abs(aire(q)) < 5000 and all(np.hypot(*(q.mean(0) - c)) > 40 for c in creux)]
    plat = lambda q: np.ptp(q[:, 1]) < 0.3 * np.ptp(q[:, 0]) and np.ptp(q[:, 0]) > 400
    traits = [adoucir(q, 45) for q in contours(lisser_le_long(r, 14, 6, 1.8, 7, 16), 0.78, 6000, 1e9, 10) if plat(q)]  # la plume y sèche
    ecrire("autographe_dates", "Du 25 juillet 1916 au 30 avril 1917 (couverture du carnet)", [q for q in p if not plat(q)] + boucles + traits, 0.9)


if __name__ == "__main__":
    encre = couverture_du_carnet()
    titre(encre[:660])
    dates(encre[620:])
