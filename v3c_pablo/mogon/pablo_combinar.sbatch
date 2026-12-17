#!/bin/bash -l
#SBATCH -J pablo_comb
#SBATCH -o log/pablo_comb_%j.o
#SBATCH -e log/pablo_comb_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 2
#SBATCH --mem=40G
#SBATCH -t 0-00:30:00
# Entrega combinada (Pablo + nuestro reparto koff/kdig):  sbatch mogon/pablo_combinar.sbatch v3prov  -> v3provc
BASE=$1; VER=${BASE}c
source "$SLURM_SUBMIT_DIR/mogon/pablo_comun.sh"
$PY scripts/combinar.py --base $BASE --out $VER
$PY scripts/make_submission.py --version $VER
$PY scripts/score_examples.py --version $VER --in-sample partly --what "$VER: $BASE con el reparto koff/kdig de la v1"
echo TERMINADO
