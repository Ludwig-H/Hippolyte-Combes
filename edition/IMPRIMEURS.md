# Où imprimer le livre

Le but : un même imprimeur pour un **brouillon** (1 à 5 exemplaires), puis pour le **tirage** (une quarantaine).

Prix relevés le 26 décembre 2026 sur les calculateurs des imprimeurs, pour ce livre : 170 × 240 mm, 480 pages en couleurs, papier couché 115 g, couverture mate. Totaux **TTC, livraison comprise**.

| Imprimeur | 1 ex. | 5 ex. | 40 ex. | Soit, à 40 |
|---|---:|---:|---:|---:|
| **[Pumbo](https://www.pumbo.fr/tarifs)** (Nice), broché | **46 €** | 205 € | **1 395 €** | 35 € l'un |
| [Pumbo](https://www.pumbo.fr/tarifs), couverture rigide | 53 € | 242 € | 1 685 € | 42 € l'un |
| [Sprint24](https://sprint24.fr/acheter/impression/livres/brochage-cousu/dos-cousu/) (Italie), broché, dos **cousu** | 221 € | 345 € | 1 420 € | 35 € l'un |
| [Sprint24](https://sprint24.fr/acheter/impression/livres/brochage-cousu/), broché, dos collé | 160 € | 277 € | 1 301 € | 33 € l'un |
| [CoolLibri](https://www.coollibri.com/imprimer-un-livre) (Toulouse), broché, en **160** × 240 | 49 € | 210 € | 1 242 € | 31 € l'un |

## Conseil

- **Pumbo**, le plus simple : un brouillon à 46 €, puis le tirage au même endroit. La couverture rigide n'ajoute que 7 € par livre. Le brouillon est collé ; à partir de 25 exemplaires, le livre peut être [cousu](https://www.pumbo.fr/imprimer-un-livre/livre-broche) (prix à demander).
- **Sprint24**, si l'on veut le **dos cousu** (plus solide, s'ouvre mieux) dès le brouillon : le tirage coûte presque le même prix, mais le brouillon revient à 221 €.
- **CoolLibri** : demander un [devis](https://www.coollibri.com/devis-sur-mesure) en 170 × 240, qui n'est pas dans leur catalogue. En 160 mm de large, la marge au pli serait trop étroite.

## Avant de commander

1. Demander l'épaisseur du dos pour le papier choisi (environ 25 mm chez Sprint24, et non 27), puis refaire la couverture : `python3 src/couverture.py --dos MM`.
2. Envoyer `edition/impression/livre_journal_impression.pdf` (haute définition, 245 Mo, absent de GitHub) et `edition/couverture.pdf`.
3. Prendre pour le brouillon exactement les réglages du tirage. Y vérifier les couleurs des fac-similés, la marge au pli et le dos.

## Réserves

- Ce sont des prix de calculateurs, pas des devis ; aucun échantillon n'a été vu. Les avis de clients sont partagés pour Pumbo comme pour Sprint24 : le brouillon servira à juger.
- Garder 170 × 240 mm : chez Pumbo, un format plus grand coûte environ 40 % de plus.
- Éviter le papier ordinaire de 80 ou 90 g : les photographies y sont ternes.

**Écartés** : Amazon KDP (34 € l'exemplaire hors taxes et port, sans remise à 40), Bookelis (49 €, puis 42 €), epubli (113 €), TheBookEdition (pas de 170 × 240), Copy-Média, Booksline et Imprimersonlivre (à partir de 10 exemplaires seulement).
