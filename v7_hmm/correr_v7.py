# -*- coding: utf-8 -*-
"""Corre la v7 (hmm_v7.py) sobre uno o varios conjuntos, una pelicula por proceso.

  P1_DATOS=/ruta/public python3 -I v6_hmm/correr_v6.py [conjuntos...] [--procs 16]
         [--salida salidas/v6] [--solo ID ...] [--sin-agotamiento]

N: data/ y ejemplos, de conditions.csv; test/, de v1_hmm/resultados/clasificacion_test.csv.
Arranca de las estimaciones de la v5 (v5_hmm/resultados/estimaciones_crudas_v5.csv).
Reanudable: salta las peliculas ya terminadas.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
sys.path.insert(0, str(AQUI))
import hmm_v7 as M  # noqa: E402

DATOS = Path(os.environ.get("P1_DATOS", str(BASE / "datos")))
TODOS = ["examples_bonds", "examples_kinetics", "data", "test"]
PREVIO = pd.read_csv(BASE / "v5_hmm" / "resultados" / "estimaciones_crudas_v5.csv").set_index("movie_id")
CLAS = pd.read_csv(BASE / "v1_hmm" / "resultados" / "clasificacion_test.csv").set_index("movie_id")


def tareas(conj, salida):
    cond = pd.read_csv(DATOS / "conditions.csv").set_index("condition_id").max_multivalency
    mv = pd.read_csv(DATOS / conj / "movies.csv")
    N = mv.movie_id.map(CLAS.N) if conj == "test" else mv.condition_id.map(cond)
    assert N.notna().all(), f"{conj}: peliculas sin N"
    out = []
    for m, n in zip(mv.itertuples(), N.astype(int)):
        prev = PREVIO.loc[m.movie_id].to_dict() if m.movie_id in PREVIO.index else None
        if prev is not None and int(prev["N"]) != n:
            prev = None
        ruta = DATOS / conj / "tracks" / f"{m.movie_id}.parquet"
        out.append((str(ruta), n, float(m.dt_s), int(m.n_frames), float(m.label_fraction),
                    str(salida / conj), prev))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("conjuntos", nargs="*", default=TODOS)
    ap.add_argument("--procs", type=int, default=os.cpu_count())
    ap.add_argument("--salida", default=str(BASE / "salidas" / "v7"))
    ap.add_argument("--solo", nargs="*", help="solo estos movie_id")
    ap.add_argument("--sin-agotamiento", action="store_true")
    ap.add_argument("--het", action="store_true", help="heterogeneidad de tasas por particula (v6)")
    ap.add_argument("--cfg", default='{"het_kon": true, "het_off": true}',
                    help="configuracion de la rejilla (JSON); por defecto la ganadora E2")
    a = ap.parse_args()
    ts = [t for c in a.conjuntos for t in tareas(c, Path(a.salida))]
    if a.solo:
        ts = [t for t in ts if Path(t[0]).stem in a.solo]
    ts.sort(key=lambda t: -os.path.getsize(t[0]))
    print(f"{len(ts)} peliculas, {a.procs} procesos -> {a.salida}", flush=True)
    t0, fallos = time.time(), 0
    with ProcessPoolExecutor(a.procs) as ex:
        fut = {ex.submit(M.procesar, *t, agotamiento=not a.sin_agotamiento, het=a.het, cfg=json.loads(a.cfg)): t[0] for t in ts}
        for k, f in enumerate(as_completed(fut), 1):
            try:
                r = f.result()
                print(f"[{k}/{len(ts)}] {r['movie_id']} N={r['N']} dt={r['dt']} {r['elegido']} "
                      f"{r['segundos']} s  D={r['D_anchor']:.3f} c={r['c']:.3f} off={r['off']:.4f} "
                      f"kon={r['kon']:.5f} (M0 {r['kon_M0']:.5f}) S={r['S']:.5f} c_fin={r['c_fin_M1']:.3f}",
                      flush=True)
            except Exception as e:                            # noqa: BLE001
                fallos += 1
                print(f"[{k}/{len(ts)}] FALLO {fut[f]}: {e!r}", flush=True)
    print(f"total {time.time() - t0:.0f} s, {fallos} fallos", flush=True)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
