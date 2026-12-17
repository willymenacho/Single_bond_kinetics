# Lo cargan los jobs de Pablo. Con TESTS=1 corre antes los tests.
set -euo pipefail
P1=${SLURM_SUBMIT_DIR}
set +eu; module load lang/Python; set -eu
export PROJECT_PYTHON=$P1/venv_pablo/bin/python BONDKIN_DATA=$P1/datos
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MPLBACKEND=Agg PYTHONHASHSEED=0
export NUMBA_CACHE_DIR=${TMPDIR:-/tmp}/numba_$SLURM_JOB_ID
cd "$P1/v3_pablo"; mkdir -p results/tables results/logs
PY="bash scripts/py"; J=$SLURM_CPUS_PER_TASK
echo "$(hostname -s) job $SLURM_JOB_ID cpus $J"
# comprobar el entorno ANTES de calcular: con numpy < 2 cada pelicula falla al final
$PY -c "import numpy, pyarrow.csv as c; numpy.trapezoid; c.WriteOptions(quoting_header='none'); import tabulate"
if [ "${TESTS:-0}" = 1 ]; then $PY -m unittest discover -s tests; fi
