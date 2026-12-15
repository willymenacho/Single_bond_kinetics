#!/bin/bash -l
#SBATCH -J p1_prueba
#SBATCH -o log/p1_prueba_%j.o
#SBATCH -e log/p1_prueba_%j.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH -N 1
#SBATCH -c 1
#SBATCH --mem=8G
#SBATCH -t 0-00:20:00
# Mide cuanto tarda UNA pelicula en un nucleo del nodo (9HV39E, 362 000 filas). En el portatil: ~25 s.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"; source mogon/activar.sh; mkdir -p log
export OMP_NUM_THREADS=1
/usr/bin/time -v python3 -I hmm_pelicula.py datos/examples_bonds/tracks/9HV39E.parquet 6 1.0 3600 salidas/prueba 2>&1 | grep -E "9HV39E|Elapsed|Maximum resident"
