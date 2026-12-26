#!/bin/bash
# Construction complète de l'édition : fac-similés, cartes, album, planche, crédits, source LaTeX, PDF, livret A4,
# couverture, exports du texte, vérifications. Les étapes indépendantes tournent en parallèle ; les passes de XeLaTeX se suivent.
#
# usage : edition/construire.sh [--impression] [--dem DOSSIER] [--relief-france FICHIER.tif]
#   --impression     écrit en plus impression/livre_journal_impression.pdf : le même livre, fac-similés en haute définition
#                    (plus de 300 points par pouce ; fichier trop lourd pour GitHub, non versionné)
#   --dem            relief Copernicus GLO-30 (tuiles .tif) pour les cartes du carnet
#   --relief-france  relief Natural Earth (SR_HR.tif) pour les cartes de France
# Sans ces deux fonds, trop lourds pour le dépôt, les cartes de cartes/pdf/ sont conservées telles quelles.
set -euo pipefail
cd "$(dirname "$0")"
DEM=/workspaces/hc_work/carto/dem
RELIEF=/workspaces/hc_work/carto/SR_HR.tif
IMPRESSION=0
while (($#)); do
  case "$1" in
    --impression) IMPRESSION=1; shift ;;
    --dem) DEM="$2"; shift 2 ;;
    --relief-france) RELIEF="$2"; shift 2 ;;
    *) echo "option inconnue : $1" >&2; exit 2 ;;
  esac
done

xetex() { xelatex -interaction=nonstopmode -halt-on-error "$1" > /dev/null; }

# 1. Images : fac-similés, cartes, album de famille, planche d'écriture, crédits
pids=()
python3 src/preparer_facsimiles.py & pids+=($!)
if [[ -d "$DEM" && -f "$RELIEF" ]]; then
  python3 -c "import yaml; print('\n'.join(c['id'] for c in yaml.safe_load(open('cartes/cartes.yaml', encoding='utf-8'))['cartes']))" |
    xargs -P "$(($(nproc) / 2 + 1))" -I{} python3 cartes/generer_cartes.py --dem "$DEM" --relief-france "$RELIEF" --seule {} & pids+=($!)
else
  echo "note : fonds de relief absents ; cartes existantes conservées (cartes/pdf/)"
fi
(python3 src/album.py && python3 src/planche.py && python3 src/credits_illustrations.py) & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done

# 2. Source LaTeX et PDF : XeLaTeX repasse tant que les renvois (table des matières, pages, index) changent, cinq fois au plus
python3 src/generer.py
xetex livre_journal.tex
for passe in 2 3 4 5; do
  cp livre_journal.aux livre_journal.aux.avant
  xetex livre_journal.tex
  cmp -s livre_journal.aux livre_journal.aux.avant && break
  ((passe < 5)) || { echo "les renvois ne se stabilisent pas après cinq passes" >&2; exit 1; }
done
rm -f livre_journal.aux.avant
echo "XeLaTeX : renvois stables après $passe passes"

# 3. Livret A4, couverture et exports, en parallèle ; puis vérifications
pids=()
(python3 src/livret.py && xetex livret_A4.tex) & pids+=($!)
(python3 src/couverture.py && xetex couverture.tex && xetex couverture.tex) & pids+=($!)
python3 src/exporter.py & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done
python3 src/verifier.py

# 4. Fichier d'impression : même source, mêmes renvois ; seules les images des fac-similés changent
if ((IMPRESSION)); then
  mkdir -p impression
  LJ_SORTIE="$PWD/impression/fac-similes" LJ_COTE=2600 LJ_QUALITE=85 python3 src/preparer_facsimiles.py
  sed 's#fac-similes/#impression/fac-similes/#g' livre_journal.tex > livre_journal_impression.tex
  for e in aux toc out; do cp "livre_journal.$e" "livre_journal_impression.$e"; done
  xetex livre_journal_impression.tex
  python3 src/verifier_impression.py
  mv livre_journal_impression.pdf impression/ && rm -f livre_journal_impression.*
fi
