#!/bin/bash -l
#SBATCH -J p1_v5c
#SBATCH -o log/v5c_%j.o
#SBATCH -e log/v5c_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 120
#SBATCH --mem=240G
#SBATCH -t 0-04:00:00
#############################################################
#  P1 v5 completo: las 156 peliculas con la emision 1/D(k) = k/D_anchor + c.
#  Uso (desde la carpeta P1/):   sbatch mogon/v5_completo.sbatch
#  Reanudable. Escribe en salidas/v5_completo/: NO toca salidas/v2 ni la entrega.
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK"
python3 -I v5/correr_v5.py "$@" --procs "$SLURM_CPUS_PER_TASK" --salida salidas/v5_completo
echo "TERMINADO"
