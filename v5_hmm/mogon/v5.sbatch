#!/bin/bash -l
#SBATCH -J p1_v5
#SBATCH -o log/v5_%j.o
#SBATCH -e log/v5_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 12
#SBATCH --mem=60G
#SBATCH -t 0-04:00:00
#############################################################
#  P1 v5: prueba de emision.  D_anchor/k + off   contra   1/D(k) = k/D_anchor + c
#  Ajusta las 6 peliculas de ejemplo con las dos leyes y las compara.
#  Uso (desde la carpeta P1/):   sbatch mogon/v5.sbatch
#  Reanudable: si SLURM lo corta, el mismo sbatch salta los ajustes ya hechos.
#  No toca la entrega: todo va a salidas/v5/.
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK"
python3 -I v5/probar_emision.py --procs "$SLURM_CPUS_PER_TASK" --salida salidas/v5
echo "TERMINADO"
