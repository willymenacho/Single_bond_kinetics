#!/bin/bash -l
# Crea (una sola vez) el entorno de Python del LSTM en Mogon. Correr en el nodo de login:
#   bash scripts/lstm/mogon/preparar_entorno.sh
# Instala torch de CPU (el cluster no tiene GPU) + polars/pydantic/numpy/pyarrow.
set -euo pipefail
BASE=$(cd "$(dirname "$0")/../../.." && pwd)          # raiz del repo
VENV=$BASE/venv_lstm
# log/ debe existir ANTES de sbatch: las salidas -o/-e del job se abren antes
# de que el script corra (el mkdir de dentro del .sbatch llega tarde).
mkdir -p "$BASE/log"
module purge 2>/dev/null || true
module load lang/Python 2>/dev/null || echo "AVISO: sin modulo lang/Python, uso el python3 del sistema"
python3 --version
# El codigo necesita Python >= 3.10 (sintaxis "X | None"). Sin uv: no se
# aplica el requires-python de pyproject.toml, asi que se comprueba aqui.
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "ERROR: hace falta Python >= 3.10 (module avail lang/Python)")'
# Python sin GIL (3.13t/3.14t) no sirve: algunas extensiones reactivan el GIL.
python3 -c 'import sysconfig, sys; sys.exit("ERROR: Python free-threaded; usar uno estandar" if sysconfig.get_config_var("Py_GIL_DISABLED") else 0)'
python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install -q --upgrade pip
# torch de CPU (indice de wheels de CPU; evita bajar el wheel CUDA de ~2 GB).
# Versiones minimas = las de pyproject.toml (las mismas que el entorno local).
pip install -q "torch>=2.15.0" --index-url https://download.pytorch.org/whl/cpu
pip install -q "numpy>=2.5" "polars>=2.2.0" "pydantic>=2.14.4" "pyarrow>=26.0"
python3 -c "import torch, numpy, polars, pydantic; print('entorno OK torch', torch.__version__, 'cuda', torch.cuda.is_available())"
echo "module load lang/Python 2>/dev/null || true; source $VENV/bin/activate" > "$BASE/scripts/lstm/mogon/activar.sh"