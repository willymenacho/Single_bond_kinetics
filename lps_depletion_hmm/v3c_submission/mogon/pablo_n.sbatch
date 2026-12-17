#!/bin/bash -l
#SBATCH -J pablo_n
#SBATCH -o log/pablo_n_%j.o
#SBATCH -e log/pablo_n_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 76
#SBATCH --mem=200G
#SBATCH -t 0-02:00:00
# Control de N: todas las peliculas de data/ y test con dt = 1 s, con N = 18 y con N = 6.
TESTS=1
source "$SLURM_SUBMIT_DIR/mogon/pablo_comun.sh"
M=$($PY -c "
import bondkin
print(*[m for s in ('data','test') for m in bondkin.load_movies(s).query('dt_s == 1').movie_id])")
for N in 18 6; do N_ALL=$N $PY scripts/run_fit.py --version ctl$N --free-delta --sets data test --movies $M --jobs $J; done
$PY scripts/control_n.py
echo TERMINADO
