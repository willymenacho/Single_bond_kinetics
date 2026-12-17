#!/bin/bash -l
# Entorno de la version de Pablo. EN MOGON, una vez, en el nodo de login:  bash mogon/entorno_pablo.sh
set -euo pipefail
P1=$(cd "$(dirname "$0")/.." && pwd); V=$P1/venv_pablo
module purge 2>/dev/null || true
set +eu; module load lang/Python; set -eu
python3 -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3,12))' || { echo "Hace falta Python >= 3.12: mirar 'module avail lang/Python'"; exit 1; }
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q "numpy>=2" scipy pandas pyarrow numba joblib threadpoolctl tabulate
"$V/bin/python" -c "import numpy, numba, pyarrow, scipy, tabulate; numpy.trapezoid; print('entorno OK: numpy', numpy.__version__, 'numba', numba.__version__, 'pyarrow', pyarrow.__version__)"
