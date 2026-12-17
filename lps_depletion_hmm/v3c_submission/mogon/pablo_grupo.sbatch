#!/bin/bash -l
#SBATCH -J pablo_g
#SBATCH -o log/pablo_g_%j.o
#SBATCH -e log/pablo_g_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 17
#SBATCH --mem=60G
#SBATCH -t 0-06:00:00
# Un grupo de peliculas de principio a fin (ajuste, bonds, perfiles). No depende de ningun otro job:
#   sbatch mogon/pablo_grupo.sbatch n6_0                      (n6_0 ... n6_7)
#   sbatch -c 10 -t 0-16:00:00 mogon/pablo_grupo.sbatch n18_0 (n18_0, n18_1)
# Reanudable: el mismo sbatch salta lo ya hecho.
GRUPO=$1
source "$SLURM_SUBMIT_DIR/mogon/pablo_comun.sh"
M=$(cat grupos/$GRUPO.txt); echo "grupo $GRUPO: $(echo $M | wc -w) peliculas"
$PY scripts/run_fit.py --version v2 --free-delta --jobs $J --movies $M
$PY scripts/run_decode.py --version v2 --jobs $J --movies $M
$PY scripts/run_profiles.py --fit-version v2 --out-version v2c --drift --jobs $J --movies $M
echo "TERMINADO $GRUPO"
