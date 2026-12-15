#!/bin/bash -l
# Crea (una sola vez) el entorno de Python del LSTM en Mogon. Correr en el nodo de login:
#   bash scripts/lstm/mogon/preparar_entorno.sh
# Instala torch de CPU (el cluster no tiene GPU) + polars/pydantic/numpy/pyarrow.
set -euo pipefail
BASE=$(cd "$(dirname "$0")/../../.." && pwd)          # raiz del repo
VENV=$BASE/venv_lstm
module purge 2>/dev/null || true
module load lang/Python 2>/dev/null || echo "AVISO: sin modulo lang/Python, uso el python3 del sistema"
python3 --version
python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install -q --upgrade pip
# torch de CPU (indice de wheels de CPU; evita bajar el wheel CUDA de ~2 GB)
pip install -q torch --index-url https://download.pytorch.org/whl/cpu
pip install -q numpy polars pydantic pyarrow
python3 -c "import torch, numpy, polars, pydantic; print('entorno OK torch', torch.__version__, 'cuda', torch.cuda.is_available())"
echo "module load lang/Python 2>/dev/null || true; source $VENV/bin/activate" > "$BASE/scripts/lstm/mogon/activar.sh"