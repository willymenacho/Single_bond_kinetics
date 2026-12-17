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
#SBATCH -t 0-08:00:00
#############################################################
#  LSTM (fagos): barrido de hiperparametros en CPU (sin GPU), un nodo.
#  Successive halving: todas las configs arrancan con poco presupuesto de
#  epocas; se descarta la peor mitad y las supervivientes continuan desde su
#  checkpoint con el doble. Paralelismo entre procesos (una por nucleo),
#  checkpoint cada 10 epocas; conserva las hiperparametros mejores.
#  Uso (desde la raiz del repo, rellenar <cuenta> y <particion>):
#     bash scripts/lstm/mogon/preparar_entorno.sh           # una sola vez (crea log/ y venv_lstm)
#     sbatch scripts/lstm/mogon/lstm.sbatch 8 10            # barrido pequeno: medir tiempos primero
#     sbatch scripts/lstm/mogon/lstm.sbatch                 # 32 configs, 40 epocas
#     sbatch scripts/lstm/mogon/lstm.sbatch 48 60           # configs y epocas
#  Ajustar -c / --mem al nodo de ki-parallel:  sinfo -p <particion> -o "%n %c %m" | head
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source scripts/lstm/mogon/activar.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
# Ruta de los datos: por defecto <repo>/data/Phage_tracking_kinetics_hackaton/public;
# si existe ./datos (convencion v0_hmm), se usa esa. ./datos debe contener el
# contenido de public/ (conditions.csv, score.py, <split>/tracks/, movies.csv).
if [ -d "${SLURM_SUBMIT_DIR}/datos" ]; then
    export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
fi
CONFIGS="${1:-32}"
EPOCHS="${2:-40}"
mkdir -p log
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK configs $CONFIGS epocas $EPOCHS"
python3 -m scripts.lstm.sweep --procs "$SLURM_CPUS_PER_TASK" \
    --configs "$CONFIGS" --max-epochs "$EPOCHS" --checkpoint-every 10 --folds 3
echo "TERMINADO"