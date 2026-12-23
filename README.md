# Hippolyte Combes (1876–1970) — *Livre-Journal* (25 juillet 1916 – 30 avril 1917)

Hippolyte Combes, professeur d'anglais, né à Millau le 14 août 1876, mort à Saint-Chély-d'Apcher le 2 septembre 1970, fut de 1915 à 1918 interprète auprès de l'armée britannique. Pendant neuf mois, il a tenu un carnet de poche : le temps, les villages, les logements, les dépenses, et Marguerite Calmels, sa fiancée, qu'il épousera le 25 octobre 1917. Ce dépôt réunit les photographies du carnet, son édition, et les archives familiales et militaires qui l'éclairent.

## Le livre

- **[`edition/livre_journal.pdf`](edition/livre_journal.pdf)** : *Livre-Journal, 25 juillet 1916 – 30 avril 1917*, édition établie par Louis Hauseux, 2026 (528 pages, 160 × 226 mm). C'est le fichier à donner à l'imprimeur.
- **[`edition/livret_A4.pdf`](edition/livret_A4.pdf)** : le même livre en 33 cahiers de 16 pages, pour l'imprimer soi-même sur des feuilles A4 (taille réelle, **100 %**, recto verso, retournement sur le bord court ; les pages sont déjà réduites à environ 92,8 %).

Il donne trois fois le carnet : en image, en transcription exacte, en français courant.

- **Pour commencer** : comment lire ce livre ; une vie en une page ; *Hippolyte Combes et les siens*, avec les photographies de famille ; les arbres ; qui est qui ; ce que fait un interprète ; le carnet et son écriture ; deux cartes d'ensemble.
- **Le carnet, en sept chapitres.** Chaque chapitre s'ouvre sur une carte aux étapes numérotées et sur deux pages de repères : à lire d'abord, le fil des jours, les siens, pour comprendre, qui croise-t-on, les mots du chapitre, une ligne de sa main. Puis chaque page du carnet occupe une double page : à droite la photographie, à gauche la transcription ligne à ligne, de courtes notes, les renvois et un commentaire.
- **Annexes** : tout le carnet en lecture suivie ; lettres et pièces de guerre (1915–1918) ; état des services ; abréviations ; glossaire ; bibliographie ; sources des illustrations ; concordance des feuillets et des pages ; index des personnes et des lieux.

Le texte seul, dans [`transcriptions/`](transcriptions/) : [`livre_journal_lecture_suivie.md`](transcriptions/livre_journal_lecture_suivie.md) (français courant), [`livre_journal_transcription.md`](transcriptions/livre_journal_transcription.md) (transcription exacte), [`livre_journal_donnees.json`](transcriptions/livre_journal_donnees.json) (toutes les données).

## Comment le texte a été établi

- **Les photographies.** Le carnet, relié en tête, compte 93 feuillets et 184 pages écrites. Il a été photographié le 26 novembre 2025 ; les clichés sont remis dans l'ordre de lecture (`edition/donnees/codicologie.yaml`).
- **La lecture.** Après les relectures d'octobre et de novembre 2026, tout le carnet a été déchiffré de nouveau en décembre 2026, sans voir la transcription existante : deux lectures indépendantes de chaque page, un arbitre qui compare les trois textes, anonymes, sur l'image agrandie, un contradicteur, un troisième juge pour chaque désaccord, puis un contrôle des noms propres d'une page à l'autre et un contrôle de toutes les sommes. Un sondage de vingt pages n'y a trouvé aucun mot faux ; les accents et la ponctuation ont ensuite été repris partout. 1 376 mots ont changé sur 21 733 ; il reste 65 mots incertains (350 auparavant), un seul illisible (24 auparavant). Le détail est dans [`edition/verification/2026-12-23/`](edition/verification/2026-12-23/) et, page par page, dans [`edition/donnees/relecture/`](edition/donnees/relecture/).
- **Ratures et bavures.** Un mot n'est donné pour rayé que si un trait a été tiré exprès : il y en a six. Les autres mots noircis par l'encre ou l'humidité sont lus et signalés comme tels.
- **Le commentaire** repose sur les archives familiales, les travaux de Pierre Combes et de Pierre-Alain Hauseux, et des dossiers de recherche sourcés ([`edition/recherche/`](edition/recherche/)). Les identifications incertaines sont signalées.
- Ce travail a été conduit sous la direction de l'éditeur, avec l'aide de cinq super intelligences, par ordre décroissant de contribution : Claude Opus 5.5 et Claude Opus 5.6, Gemini 4 Argon et Gemini 4 Neon, ChatGPT 6 Astra.

## Refaire le livre

Il faut XeLaTeX (TeX Live) avec les polices Libertinus, et Python 3 avec `pyyaml`, `pillow`, `numpy`, `matplotlib`, `shapely`, `pyproj`, `tifffile`, `imagecodecs`, `fonttools` et `pymupdf`.

```bash
edition/construire.sh
```

Le script refait les images, l'album, la planche d'écriture, le PDF, le livret A4 et les exports, puis lance les vérifications. Les cartes ne sont refaites que si l'on fournit les fonds de relief (`--dem`, `--relief-france`) ; sinon celles de `edition/cartes/pdf/` sont gardées.

Une page du carnet est un fichier de [`edition/donnees/pages/`](edition/donnees/pages/) ; le balisage est décrit dans [`edition/BALISAGE.md`](edition/BALISAGE.md). Les textes de présentation sont dans [`edition/textes/`](edition/textes/), les programmes dans [`edition/src/`](edition/src/), les cartes dans [`edition/cartes/`](edition/cartes/), les illustrations et leurs sources dans [`edition/illustrations/`](edition/illustrations/), le guide de l'écriture dans [`edition/ecriture/`](edition/ecriture/).

## Les dossiers

- [`edition/`](edition/) : le livre, ses données et ses programmes.
- [`transcriptions/`](transcriptions/) : exports du texte ; transcriptions antérieures et itinéraire (documents Word et PDF).
- [`scans_haute_qualite/`](scans_haute_qualite/) et [`scans_compresses/`](scans_compresses/) : photographies du carnet, dans l'ordre de la prise de vue.
- [`archives_militaires/`](archives_militaires/) : registre matricule, parcours, photographies, lettres de guerre.
- [`biographie_et_famille/`](biographie_et_famille/) : biographie par Pierre Combes, état civil, portraits, correspondance.

Les relectures successives sont documentées dans [`edition/verification/`](edition/verification/) (24 et 25 octobre, 11 novembre, 5 et 23 décembre 2026). L'édition précédente (`edition_philologique/`, octobre 2026) est conservée dans l'historique, à l'étiquette [`edition-philologique-2026-10`](https://github.com/Ludwig-H/Hippolyte-Combes/tree/edition-philologique-2026-10).
