#!/bin/bash -l
# Crea (una sola vez) el entorno de Python de P1 en Mogon. Correr en el nodo de login:
#   bash preparar_entorno.sh
set -euo pipefail
BASE=$(cd "$(dirname "$0")/.." && pwd)          # .../P1 (codigo)
VENV=$BASE/venv_p1
module purge 2>/dev/null || true
module load lang/Python 2>/dev/null || echo "AVISO: sin modulo lang/Python, uso el python3 del sistema"
python3 --version
python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install -q --upgrade pip
pip install -q numpy scipy pandas pyarrow
python3 -c "import numpy, scipy, pandas, pyarrow; print('entorno OK', numpy.__version__, scipy.__version__, pandas.__version__)"
echo "module load lang/Python 2>/dev/null || true; source $VENV/bin/activate" > "$BASE/mogon/activar.sh"
