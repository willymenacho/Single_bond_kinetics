#!/bin/bash -l
#SBATCH -J p1_v4
#SBATCH -o log/v4_%j.o
#SBATCH -e log/v4_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=120G
#SBATCH -t 0-04:00:00
#############################################################
#  P1 v4: genera simulaciones para el NPE del reparto koff / kdig (cada una: simular + HMM v2 + resumen).
#  Uso (desde la carpeta P1/):   sbatch mogon/v4.sbatch            (20000 simulaciones)
#                                sbatch mogon/v4.sbatch 6000       (otro numero)
#  Reanudable: si SLURM lo corta, el mismo sbatch salta las simulaciones ya hechas (salidas/npe/sims/).
#  No necesita torch ni sbi (solo numpy, scipy, pandas, pyarrow). El entrenamiento se hace en el portatil.
#  Entradas: datos del reto en ./datos, v2/resultados/estimaciones_crudas_v2.csv y salidas/v1/clasificacion_test.csv.
#  Resultado a traer al portatil: salidas/npe/sims/ (zip de los .json).
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
N="${1:-20000}"
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK simulaciones $N"
python3 -I v4/correr.py sims --n "$N" --procs "$SLURM_CPUS_PER_TASK"
echo "TERMINADO"
