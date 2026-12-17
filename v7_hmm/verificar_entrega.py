# -*- coding: utf-8 -*-
"""Comprueba que una entrega esta completa (lo que falta cuenta como error) y la puntua con score.py.

  P1_DATOS=/ruta/public python3 -I v7_hmm/verificar_entrega.py submission_v7

Para data y test:
  * params_<conj>.csv tiene exactamente las peliculas de la plantilla, sin huecos, con valores
    finitos y >= 0 en kon, koff, kdig, D_anchor, y n_binders en {6, 18};
  * hay un bonds/<movie_id>.csv por pelicula con exactamente las (track_id, frame) del archivo de
    trazas, sin duplicados, y bonds entero en [1, n_binders].
Despues corre score.py (linea de comandos) sobre <entrega>_ejemplos: examples_bonds y examples_kinetics.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATOS = Path(os.environ["P1_DATOS"])


def revisar(sub, conj, plantilla):
    errores = []
    tpl = pd.read_csv(DATOS / plantilla)
    par = pd.read_csv(sub / f"params_{conj}.csv")
    if sorted(par.movie_id) != sorted(tpl.movie_id) or par.movie_id.duplicated().any():
        errores.append(f"{conj}: las peliculas de params no coinciden con la plantilla")
    cols = ["kon", "koff", "kdig", "D_anchor"]
    v = par[cols].to_numpy(float)
    if not np.isfinite(v).all() or (v < 0).any():
        errores.append(f"{conj}: params con huecos, no finitos o negativos")
    if not par.n_binders.isin([6, 18]).all():
        errores.append(f"{conj}: n_binders fuera de {{6, 18}}")
    N = par.set_index("movie_id").n_binders
    filas = 0
    for mid in tpl.movie_id:
        f = sub / "bonds" / f"{mid}.csv"
        if not f.exists():
            errores.append(f"{conj}/{mid}: falta el archivo de enlaces")
            continue
        b = pd.read_csv(f)
        t = pd.read_parquet(DATOS / conj / "tracks" / f"{mid}.parquet", columns=["track_id", "frame"])
        m = t.merge(b, on=["track_id", "frame"], how="left")
        if len(b) != len(t) or b[["track_id", "frame"]].duplicated().any() or m.bonds.isna().any():
            errores.append(f"{conj}/{mid}: posiciones sin respuesta, sobrantes o duplicadas")
        elif not ((m.bonds == m.bonds.round()) & m.bonds.between(1, N.get(mid, 18))).all():
            errores.append(f"{conj}/{mid}: bonds fuera de [1, N] o no entero")
        filas += len(t)
    print(f"{conj}: {len(tpl)} peliculas, {filas} posiciones revisadas, {len(errores)} problemas")
    return errores


def main():
    sub = Path(sys.argv[1]).resolve()
    errores = revisar(sub, "data", "submission_template_data.csv") + \
        revisar(sub, "test", "submission_template_test.csv")
    for e in errores[:30]:
        print("  ", e)
    ej = sub.parent / (sub.name + "_ejemplos")
    py = [sys.executable, "-I", str(DATOS / "score.py")]
    print("\n== score.py bonds (examples_bonds)")
    subprocess.run(py + ["bonds", str(DATOS / "examples_bonds" / "tracks"), str(ej / "bonds")], check=True)
    print("\n== score.py params (examples_kinetics)")
    subprocess.run(py + ["params", str(DATOS / "examples_kinetics" / "kinetics.csv"),
                         str(ej / "params_examples_kinetics.csv")], check=True)
    print("\nCOMPLETA" if not errores else f"\nINCOMPLETA: {len(errores)} problemas")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
