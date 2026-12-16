#!/bin/bash -l
#SBATCH -J p1_v2
#SBATCH -o log/v2_%j.o
#SBATCH -e log/v2_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=120G
#SBATCH -t 0-03:00:00
#############################################################
#  P1 v2: HMM con escala por particula. Las 156 peliculas (ejemplos, data y test) en un solo job.
#  Uso (desde la carpeta P1/):   sbatch mogon/v2.sbatch
#  Solo una parte:               sbatch mogon/v2.sbatch examples_bonds examples_kinetics
#  Reanudable: si SLURM lo corta, el mismo sbatch salta las peliculas ya hechas.
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK"
python3 -I v2/correr_v2.py "$@" --procs "$SLURM_CPUS_PER_TASK" --salida salidas/v2
echo "TERMINADO"
