#!/bin/bash -l
#SBATCH -J p1_hmm
#SBATCH -o log/p1_%x_%j.o
#SBATCH -e log/p1_%x_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=120G
#SBATCH -t 0-03:00:00
#############################################################
#  P1 (fagos): HMM de nacimiento-muerte sobre un conjunto de peliculas, en un nodo.
#  Uso (desde la carpeta P1/):
#     sbatch -J data mogon/p1.sbatch data
#     sbatch -J test mogon/p1.sbatch test           (v0: N=6 en test)
#     sbatch -J d18  mogon/p1.sbatch data 18 salidas/v1_N18   (v1: todas con N=18)
#     sbatch -J t18  mogon/p1.sbatch test 18 salidas/v1_N18
#  Reanudable: si SLURM lo corta, el mismo sbatch salta las peliculas ya hechas.
#  Ajustar -c / --mem al nodo de ki-parallel:   sinfo -p <particion> -o "%n %c %m" | head
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
mkdir -p log
echo "$(hostname -s) job $SLURM_JOB_ID conjunto $1 cpus $SLURM_CPUS_PER_TASK"
python3 -I correr.py "$1" --procs "$SLURM_CPUS_PER_TASK" ${2:+--N-forzado $2} --salida ${3:-salidas/v0}
echo "TERMINADO"
