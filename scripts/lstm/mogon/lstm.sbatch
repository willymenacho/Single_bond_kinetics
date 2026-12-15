#!/bin/bash -l
#SBATCH -J lstm_sweep
#SBATCH -o log/lstm_%x_%j.o
#SBATCH -e log/lstm_%x_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=120G
#SBATCH -t 0-03:00:00
#############################################################
#  LSTM (fagos): barrido de hiperparametros en CPU (sin GPU), un nodo.
#  Lanza varias instancias del modelo (lstm, head k) en paralelo, una por
#  nucleo, con checkpoint cada 10 epocas; conserva las hiperparametros mejores.
#  Uso (desde la raiz del repo, rellenar <cuenta> y <particion>):
#     sbatch scripts/lstm/mogon/lstm.sbatch                 # 32 configs, 40 epocas
#     sbatch scripts/lstm/mogon/lstm.sbatch 48 60           # configs y epocas
#  Ajustar -c / --mem al nodo de ki-parallel:  sinfo -p <particion> -o "%n %c %m" | head
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source scripts/lstm/mogon/activar.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
CONFIGS="${1:-32}"
EPOCHS="${2:-40}"
mkdir -p log
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK configs $CONFIGS epocas $EPOCHS"
python3 -m scripts.lstm.sweep --procs "$SLURM_CPUS_PER_TASK" \
    --configs "$CONFIGS" --epochs "$EPOCHS" --checkpoint-every 10 --folds 3
echo "TERMINADO"