# Hippolyte Combes (1876–1970) — *Livre-Journal* (25 juillet 1916 – 30 avril 1917)

Hippolyte Combes, professeur d'anglais, né à Millau le 14 août 1876, mort à Saint-Chély-d'Apcher le 2 septembre 1970, fut de 1915 à 1918 interprète auprès de l'armée britannique. Pendant neuf mois, il a tenu un carnet de poche : le temps, les villages, les logements, les dépenses, et Marguerite Calmels, sa fiancée, qu'il épousera le 25 octobre 1917. Ce dépôt réunit les photographies du carnet, son édition, et les archives familiales et militaires qui l'éclairent.

## Le livre

- **[`edition/livre_journal.pdf`](edition/livre_journal.pdf)** : *Livre-Journal, 25 juillet 1916 – 30 avril 1917*, édition établie par Louis Hauseux, 2026 (480 pages, 170 × 240 mm). Pour l'imprimeur, `edition/construire.sh --impression` produit le même livre avec des fac-similés en haute définition (voir plus bas).
- **[`edition/couverture.pdf`](edition/couverture.pdf)** : la couverture à plat (quatrième, dos, première), 367 × 240 mm, plus 3 mm de fond perdu. Le dos est de 27 mm ; l'imprimeur donnera la mesure exacte selon le papier, et la couverture se refait alors depuis `edition/` : `python3 src/couverture.py --dos MM`, puis deux fois `xelatex couverture.tex`. Le titre et les dates sont l'écriture même d'Hippolyte, relevée sur la couverture du carnet.
- **[`edition/IMPRIMEURS.md`](edition/IMPRIMEURS.md)** : où l'imprimer, prix comparés pour un brouillon puis une quarantaine d'exemplaires.
- **[Le livret A4](edition/livret_A4.pdf)** réunit 30 cahiers de 16 pages. Imprimer en recto verso, avec retournement sur le bord court, à **100 %** (pages déjà réduites à 92,8 %). Si l’imprimante coupe les numéros de ligne à gauche, choisir « Ajuster à la zone imprimable » pour tout le livret. La [page 151 du PDF](edition/livret_A4.pdf#page=151) permet de faire un essai.

- **Introduction** : repères chronologiques ; *Hippolyte Combes et les siens*, avec les photographies de famille et les arbres généalogiques ; principales personnes nommées ; *Un interprète auprès de l'armée britannique* ; *Le carnet et son édition* (principes, planche paléographique) ; itinéraire, cantonnements et deux cartes d'ensemble.
- **Le carnet en sept chapitres.** Chaque chapitre s'ouvre sur une carte, une frise chronologique et une présentation historique. Chaque page du carnet occupe ensuite une double page. À droite, la photographie du manuscrit fait face à sa transcription ligne à ligne. À gauche, les notes en marge expliquent les abréviations, les mots étrangers et quelques passages difficiles. Des renvois et un commentaire historique figurent au bas de la page.
- **Annexes** : lettres et pièces de guerre (1915–1918) ; état signalétique et des services ; abréviations ; glossaire ; sources et bibliographie ; sources des illustrations ; concordance des feuillets et des pages ; index des noms de personnes et de lieux.

Le texte seul, dans [`transcriptions/`](transcriptions/) : [`livre_journal_lecture_suivie.md`](transcriptions/livre_journal_lecture_suivie.md) (français courant), [`livre_journal_transcription.md`](transcriptions/livre_journal_transcription.md) (transcription diplomatique), [`livre_journal_donnees.json`](transcriptions/livre_journal_donnees.json) (ensemble des données).

## Comment le texte a été établi

- **Les photographies.** Le carnet, relié en tête, compte 93 feuillets et 184 pages écrites. Il a été photographié le 26 novembre 2025 ; les clichés sont remis dans l'ordre de lecture (`edition/donnees/codicologie.yaml`).
- **Le 26 décembre 2026**, une lecture de contrôle à l'aveugle s'accordait avec le texte alors établi pour 97 mots sur cent. Chaque désaccord a été examiné sur l'image agrandie. Sur les 138 rectifications du 25 décembre, 28 ont été gardées, 5 reprises autrement et 105 écartées. La reprise de 67 passages incertains a donné lieu à 23 changements de ligne. Voir le [rapport du 26 décembre](edition/verification/2026-12-26/).
- **Le 27 décembre 2026**, une double relecture à l'œil, sans reconnaissance automatique, a porté sur les 186 photographies du carnet, les sept ensembles de pièces de guerre et la fiche matricule. Onze lignes du carnet et douze passages des [documents en annexe](edition/verification/2026-12-27/annexes.md) ont été rectifiés. Dans le carnet, [58 formes restent incertaines](edition/verification/2026-12-27/doutes.md). Le seul signe marqué `[illis.]` est un chiffre recouvert par un 5 au cliché 147. Au cliché 045, la fin de « contreman… » est coupée au bord du feuillet. Le [rapport complet à imprimer](edition/verification/2026-12-27/rapport.pdf) réunit les [changements et leurs justifications](edition/verification/2026-12-27/), le [relevé par cliché](edition/verification/2026-12-27/carnet.md) et [dix planches de comparaison](edition/verification/2026-12-27/planches.pdf). Chaque correction du carnet est documentée dans les [fiches de relecture](edition/donnees/relecture/).
- **Les notes de lecture.** Le livre donne les explications utiles pour suivre le récit. Le [dossier de vérification](edition/verification/2026-12-27/marges.md) conserve les variantes et le détail des lectures écartées.
- **Ratures et bavures.** Un mot n'est donné pour rayé que si un trait a été tiré exprès : il y en a cinq. Les autres mots, noircis par l'encre ou touchés par le trait qui souligne une date, sont lus normalement.
- **Le commentaire** repose sur les archives familiales, les travaux de Pierre Combes et de Pierre-Alain Hauseux, et des dossiers de recherche sourcés ([`edition/recherche/`](edition/recherche/)). Les identifications incertaines sont signalées.
- L'éditeur a dirigé ce travail. Les six super intelligences qui y ont contribué sont, par ordre décroissant de contribution, Claude Opus 5.5 et Claude Opus 5.6, Gemini 4 Argon et Gemini 4 Neon, ChatGPT 6 Astra et Astra 6.3.

## Refaire le livre

Il faut XeLaTeX (TeX Live) avec les polices Libertinus (et Libre Bodoni pour la couverture), et Python 3 avec `pyyaml`, `pillow`, `numpy`, `matplotlib`, `shapely`, `pyproj`, `tifffile`, `imagecodecs`, `fonttools` et `pymupdf`.

```bash
edition/construire.sh
```

Le script refait les images, l'album, la planche d'écriture, le PDF, le livret A4, la couverture et les exports, puis lance les vérifications. Avec `--impression`, il écrit en plus `edition/impression/livre_journal_impression.pdf` : le même livre, avec des fac-similés en haute définition (au moins 300 points par pouce, 245 Mo ; trop lourd pour GitHub, ce fichier n'est pas versionné). Les cartes ne sont refaites que si l'on fournit les fonds de relief (`--dem`, `--relief-france`) ; sinon celles de `edition/cartes/pdf/` sont gardées. De même, l'écriture de la couverture est déjà tracée (`edition/illustrations/autographe_*.svg`) ; `edition/src/autographes.py` la refait depuis les photographies et demande en plus `scipy`.

Une page du carnet est un fichier de [`edition/donnees/pages/`](edition/donnees/pages/) ; le balisage est décrit dans [`edition/BALISAGE.md`](edition/BALISAGE.md). Les textes de présentation sont dans [`edition/textes/`](edition/textes/), les programmes dans [`edition/src/`](edition/src/), les cartes dans [`edition/cartes/`](edition/cartes/), les illustrations et leurs sources dans [`edition/illustrations/`](edition/illustrations/), le guide de l'écriture dans [`edition/ecriture/`](edition/ecriture/).

## Les dossiers

- [`edition/`](edition/) : le livre, ses données et ses programmes.
- [`transcriptions/`](transcriptions/) : exports du texte ; transcriptions antérieures et itinéraire (documents Word et PDF).
- [`scans_haute_qualite/`](scans_haute_qualite/) et [`scans_compresses/`](scans_compresses/) : photographies du carnet, dans l'ordre de la prise de vue.
- [`archives_militaires/`](archives_militaires/) : registre matricule, parcours, photographies, lettres de guerre.
- [`biographie_et_famille/`](biographie_et_famille/) : biographie par Pierre Combes, état civil, portraits, correspondance.

Les relectures successives sont documentées dans [`edition/verification/`](edition/verification/) (24 et 25 octobre, 11 novembre, 5, 23, 25, 26 et 27 décembre 2026). L'édition précédente (`edition_philologique/`, octobre 2026) est conservée dans l'historique, à l'étiquette [`edition-philologique-2026-10`](https://github.com/Ludwig-H/Hippolyte-Combes/tree/edition-philologique-2026-10).
