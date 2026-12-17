#!/bin/bash -l
#SBATCH -J p1_v3
#SBATCH -o log/v3_%j.o
#SBATCH -e log/v3_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=240G
#SBATCH -t 0-06:00:00
#############################################################
#  P1 v3: v2 + emision por par de estados. Las 156 peliculas (ejemplos, data y test) en un solo job.
#  Uso (desde la carpeta P1/):   sbatch mogon/v3.sbatch
#  Solo una parte:               sbatch mogon/v3.sbatch examples_bonds examples_kinetics
#  Arranca de los ajustes de la v2 si existen en salidas/v2 (menos vueltas); si no, de la v0.
#  Reanudable: si SLURM lo corta, el mismo sbatch salta las peliculas ya hechas.
#  Memoria: ~2 GB por proceso con N = 18 en las trazas mas largas; ajustar --mem si se suben los procesos.
#############################################################
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
source mogon/activar.sh
export P1_DATOS="${SLURM_SUBMIT_DIR}/datos"
echo "$(hostname -s) job $SLURM_JOB_ID cpus $SLURM_CPUS_PER_TASK"
PREVIO=()
[ -d salidas/v2 ] && PREVIO=(--previo salidas/v2)
python3 -I v3/correr_v3.py "$@" --procs "$SLURM_CPUS_PER_TASK" --salida salidas/v3 "${PREVIO[@]}"
echo "TERMINADO"
