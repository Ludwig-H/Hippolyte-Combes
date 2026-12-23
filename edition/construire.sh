#!/bin/bash
# Construction complète de l'édition : fac-similés, cartes, album, planche, crédits, source LaTeX, PDF, livret A4,
# exports du texte, vérifications. Les étapes indépendantes tournent en parallèle ; les passes de XeLaTeX se suivent.
#
# usage : edition/construire.sh [--dem DOSSIER] [--relief-france FICHIER.tif]
#   --dem            relief Copernicus GLO-30 (tuiles .tif) pour les cartes du carnet
#   --relief-france  relief Natural Earth (SR_HR.tif) pour les cartes de France
# Sans ces deux fonds, trop lourds pour le dépôt, les cartes de cartes/pdf/ sont conservées telles quelles.
set -euo pipefail
cd "$(dirname "$0")"
DEM=/workspaces/hc_work/carto/dem
RELIEF=/workspaces/hc_work/carto/SR_HR.tif
while (($#)); do
  case "$1" in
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

# 2. Source LaTeX et PDF : deux passes, la double page modèle du mode d'emploi, puis deux passes
python3 src/generer.py
xetex livre_journal.tex
xetex livre_journal.tex
python3 src/modele.py
xetex livre_journal.tex
xetex livre_journal.tex

# 3. Livret A4 et exports, en parallèle ; puis vérifications
pids=()
(python3 src/livret.py && xetex livret_A4.tex) & pids+=($!)
python3 src/exporter.py & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done
python3 src/verifier.py
