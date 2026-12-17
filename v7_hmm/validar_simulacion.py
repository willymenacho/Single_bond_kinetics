# -*- coding: utf-8 -*-
"""Valida una configuracion de la v7 frente a otra en peliculas SIMULADAS con verdad conocida.

  python3 -I v7_hmm/validar_simulacion.py --cfgs '{"E0a": {}, "E2": {"het_kon": true, "het_off": true}}'

Gemelos de las tres peliculas de examples_bonds: sus constantes del ajuste v6 (kon, koff + kdig,
D_anchor, c -> delta = c * D_anchor, LPS al final), su numero de trazas y +-20 % de tasas y D por
particula (lo que dice el enunciado). Simulador: hmm_libre_bic/evaluacion/simular_peliculas.py
(Gillespie exacto, huecos, ruido de localizacion). No usa nada de test ni de data/.
Resultado: v7_hmm/resultados/validacion_simulacion.csv
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
sys.path[:0] = [str(AQUI), str(BASE / "hmm_libre_bic" / "evaluacion")]
import hmm_v7 as M  # noqa: E402
import simular_peliculas as SIM  # noqa: E402

TMP = Path(os.environ.get("V7_SALIDAS", str(BASE / "salidas" / "v7"))) / "sim"
GEMELOS = {   # constantes del ajuste v6 (estimaciones_crudas_v6.csv) y trazas de cada pelicula
    "8PXAOX": dict(kon=0.0177, koff_kdig=0.0139, D_anchor=0.57, c=0.49, c_fin=0.77, n_trazas=529),
    "BWPU3Z": dict(kon=0.0078, koff_kdig=0.0028, D_anchor=0.49, c=0.48, c_fin=1.0, n_trazas=220),
    "9HV39E": dict(kon=0.0095, koff_kdig=0.0110, D_anchor=0.645, c=0.26, c_fin=0.94, n_trazas=663),
}


def simular(nombre, semilla):
    g = GEMELOS[nombre]
    f = TMP / "datos" / f"{nombre}_s{semilla}.parquet"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        df, _ = SIM.simular_pelicula(movie_id=nombre, N=6, dt=1.0, T=3600.0, kon=g["kon"], koff_kdig=g["koff_kdig"],
                                     D_anchor=g["D_anchor"], n_trazas=g["n_trazas"], sig_tasas=0.2, sig_D=0.2,
                                     sig_loc=0.03, sig_wob=0.03, c_fin=g["c_fin"], delta=g["c"] * g["D_anchor"],
                                     seed=semilla)
        df.to_parquet(f, index=False)
    return f


def uno(args):
    nombre, semilla, etiqueta, cfg = args
    f = simular(nombre, semilla)
    g = GEMELOS[nombre]
    prev = dict(kon_c=g["kon"], koff_kdig=g["koff_kdig"], D_anchor=g["D_anchor"], c=g["c"], sigma_D=0.2)
    sal = TMP / etiqueta
    r = M.procesar(f, 6, 1.0, 3600, 1.0, sal, prev, movie_id=f"{nombre}_s{semilla}", cfg=cfg)
    v = pd.read_parquet(f, columns=["track_id", "frame", "bonds"])
    b = pd.read_parquet(sal / "bonds" / f"{nombre}_s{semilla}.parquet", columns=["track_id", "frame", "mediana"])
    j = v.merge(b, on=["track_id", "frame"], how="left")
    assert j.mediana.notna().all()
    e = j.mediana.values - j.bonds.values
    return dict(gemelo=nombre, semilla=semilla, config=etiqueta, exacto=float((e == 0).mean()),
                mae=float(np.abs(e).mean()), kon=abs(np.log10(r["kon_M1"] / g["kon"])),
                S=abs(np.log10(r["S_M1"] / g["koff_kdig"])), D_anchor=abs(np.log10(r["D_anchor"] / g["D_anchor"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfgs", required=True)
    ap.add_argument("--semillas", type=int, default=2)
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args()
    cfgs = json.loads(a.cfgs)
    for n in GEMELOS:
        for s in range(a.semillas):
            simular(n, s)
    ts = [(n, s, e, c) for e, c in cfgs.items() for n in GEMELOS for s in range(a.semillas)]
    with ProcessPoolExecutor(a.procs) as ex:
        r = pd.DataFrame(list(ex.map(uno, ts)))
    out = AQUI / "resultados" / "validacion_simulacion.csv"
    out.parent.mkdir(exist_ok=True)
    old = pd.read_csv(out) if out.exists() else pd.DataFrame()
    if len(old):
        old = old[~old.config.isin(r.config.unique())]
    pd.concat([old, r]).to_csv(out, index=False, float_format="%.5g")
    print(r.groupby("config")[["exacto", "mae", "kon", "S", "D_anchor"]].mean().round(4).to_string())
    print(r.pivot_table(index=["gemelo", "semilla"], columns="config", values="exacto").round(4).to_string())


if __name__ == "__main__":
    main()
