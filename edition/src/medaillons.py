"""Portraits ronds des arbres et des « Principales personnes nommées ».

Chaque médaillon est un carré pris dans une photographie de `illustrations/`, centré sur la tête entière
(du haut des cheveux ou de la coiffe au menton), avec un peu d'air autour. Rien n'est retouché dans l'image.
Quand la photographie s'arrête trop près de la tête, seul le fond est prolongé au-delà du bord.

    python3 src/medaillons.py            tous les médaillons
    python3 src/medaillons.py mere jean  quelques-uns
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ILL = Path(__file__).resolve().parent.parent / "illustrations"
COTE = 420  # pixels : 440 ppp pour le plus grand rond (24,5 mm)

# nom : (photographie, x du centre, y du centre, côté du carré) ; en pixels de la photographie
CADRES = {
    "francois": ("francois_combes", 150, 180, 318),
    "pere_avocat": ("pere_avocat", 184, 97, 150),
    "pere": ("parents_et_hippolyte", 98, 119, 112),
    "mere": ("anais_alric", 324, 302, 430),
    "francoise": ("francoise_combes", 118, 69, 156),
    "josephine": ("trois_soeurs", 127, 128, 68),
    "maria": ("maria_combes", 96, 75, 150),
    "hippolyte": ("hippolyte_interprete_2", 658, 296, 285),
    "marguerite": ("mariage_1917", 545, 336, 236),
    "valentine_fille": ("sept_enfants", 318, 584, 344),
    "francois_fils": ("sept_enfants", 885, 220, 306),
    "joseph": ("sept_enfants", 1283, 370, 290),
    "jean": ("sept_enfants", 522, 315, 286),
    "marie_therese": ("sept_enfants", 1424, 522, 284),
    "pierre": ("sept_enfants", 740, 470, 290),
    "michel": ("sept_enfants", 1054, 524, 290),
    "gabriel": ("gabriel_calmels", 122, 146, 172),
    "valentine": ("valentine_cartairade", 155, 77, 136),
    "madeleine": ("madeleine_calmels", 288, 312, 640),
    "mimi": ("mimi_calmels", 833, 614, 620),
    "jean_crouzet": ("lavalette_1931", 640, 322, 180),
}
# partie utile, quand la photographie a une marge blanche : x0, y0, x1, y1
UTILE = {"francois_combes": (17, 18, 256, 376)}
# fond uni du tableau : une bande à gauche de la tête, et l'endroit dont elle doit prendre le ton à droite
FOND = {"francois_combes": ((20, 40, 62, 250), (236, 40, 254, 84))}


def flouter(a, rayon):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(rayon))).astype("float32")


def prolonger(im, x0, y0, x1, y1, fond=None):
    """Le carré demandé. Hors de la photographie, on prolonge le fond : celui du bord, ou une bande choisie."""
    a = np.asarray(im).astype("float32")
    h, w = a.shape[:2]
    g, d, b, t = max(0, -x0), max(0, x1 - w), max(0, y1 - h), max(0, -y0)
    if not (g or d or b or t):
        return im.crop((x0, y0, x1, y1))
    bord = np.pad(a, ((t, b), (g, d), (0, 0)), "edge")
    ajout = flouter(bord, max(g, d, b, t) / 3)
    if fond:
        (bx0, by0, bx1, by1), (rx0, ry0, rx1, ry1) = fond
        bande = a[by0:by1, bx0:bx1]
        motif = np.pad(bande, ((0, max(0, bord.shape[0] - bande.shape[0])), (0, max(0, max(g, d) + 8 - bande.shape[1])), (0, 0)), "symmetric")
        motif = motif[:bord.shape[0]]
        ajout[:, g + w - 8:] = motif[:, :d + 8] - bande.mean((0, 1)) + a[ry0:ry1, rx0:rx1].mean((0, 1))
        ajout[:, :g + 8] = motif[:, :g + 8][:, ::-1]
    # 0 dans la photographie, 1 au-delà du bord, avec un passage de quelques pixels
    yy, xx = np.mgrid[0:bord.shape[0], 0:bord.shape[1]]
    dehors = np.maximum.reduce([g - xx, xx - (g + w - 1), t - yy, yy - (t + h - 1)])
    m = np.clip((dehors + 5) / 7, 0, 1)[..., None]
    v = bord * (1 - m) + ajout * m
    return Image.fromarray(np.clip(v, 0, 255).astype("uint8")).crop((x0 + g, y0 + t, x1 + g, y1 + t))


def medaillon(nom):
    photo, x, y, c = CADRES[nom]
    im, fond = Image.open(ILL / f"{photo}.jpg").convert("RGB"), None
    if photo in UTILE:
        u = UTILE[photo]
        im, x, y = im.crop(u), x - u[0], y - u[1]
        fond = [(r[0] - u[0], r[1] - u[1], r[2] - u[0], r[3] - u[1]) for r in FOND[photo]]
    x0, y0 = round(x - c / 2), round(y - c / 2)
    carre = prolonger(im, x0, y0, x0 + c, y0 + c, fond)
    return carre.resize((COTE, COTE), Image.LANCZOS)


if __name__ == "__main__":
    for nom in sys.argv[1:] or CADRES:
        medaillon(nom).save(ILL / "medaillons" / f"{nom}.jpg", quality=93, subsampling=0)
        print(nom)
