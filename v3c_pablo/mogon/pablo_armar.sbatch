#!/bin/bash -l
#SBATCH -J pablo_armar
#SBATCH -o log/pablo_armar_%j.o
#SBATCH -e log/pablo_armar_%j.err
#SBATCH -A ki-komet
#SBATCH -p ki-parallel
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 8
#SBATCH --mem=40G
#SBATCH -t 0-01:00:00
# Constantes y entrega con los perfiles que haya:  sbatch mogon/pablo_armar.sbatch v3
VER=$1
source "$SLURM_SUBMIT_DIR/mogon/pablo_comun.sh"
echo "perfiles hechos: $(ls data/processed/profiles/v2c/*/*.json | wc -l) de 156"
$PY scripts/run_decode.py --version v2 --jobs $J      # params.csv de las 156 (pide todos los ajustes)
$PY scripts/kdig_from_profiles.py --profiles v2c --base v2 --out $VER --temper 1.0
$PY scripts/make_submission.py --version $VER
$PY scripts/score_examples.py --version $VER --in-sample partly --what "$VER: perfiles v2c, N de test de la v1"
echo TERMINADO
