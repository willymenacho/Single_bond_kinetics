# -*- coding: utf-8 -*-
"""Un experimento de la v7: ajusta las 6 peliculas de ejemplo con una configuracion, puntua con el
score.py oficial y anota el resultado en registro_experimentos.csv / REGISTRO.md.

  P1_DATOS=/ruta/public python3 -I v7_hmm/experimento.py E2 "rejilla con tasas por particula" \
        --cfg '{"het_kon": true, "het_off": true}' [--existente DIR] [--procs 6]

Solo usa examples_bonds y examples_kinetics (nunca test ni data/).
Componentes que se registran:
  bonds_exacto, bonds_mae      examples_bonds, decodificacion por la mediana (como la entrega)
  kon, S, D_anchor             |log10| medio en examples_kinetics; kon y S del modelo con agotamiento
  koff, kdig                   con el reparto de la v6 en esas condiciones (C12 -> 0; C06/C09 -> f de la v6)
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import argparse
import contextlib
import datetime as dtm
import importlib.util
import io
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
sys.path.insert(0, str(AQUI))
import hmm_v7 as M  # noqa: E402

DATOS = Path(os.environ.get("P1_DATOS", str(BASE / "datos")))
SALIDAS = Path(os.environ.get("V7_SALIDAS", str(BASE / "salidas" / "v7")))
EJ = {"examples_bonds": ["8PXAOX", "BWPU3Z", "9HV39E"], "examples_kinetics": ["SAUJ7P", "FZKVZK", "X6BIQ3"]}
PREVIO = pd.read_csv(BASE / "v5_hmm" / "resultados" / "estimaciones_crudas_v5.csv").set_index("movie_id")
F_V6 = json.loads((BASE / "v6_hmm" / "resultados" / "resumen_v6.json").read_text())["f_cond"]
REG_CSV, REG_MD = AQUI / "registro_experimentos.csv", AQUI / "REGISTRO.md"

_spec = importlib.util.spec_from_file_location("score", DATOS / "score.py")
score = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(score)


def _uno(args):
    conj, m, sal, cfg = args
    mv = pd.read_csv(DATOS / conj / "movies.csv").set_index("movie_id").loc[m]
    prev = PREVIO.loc[m].to_dict()
    return M.procesar(DATOS / conj / "tracks" / f"{m}.parquet", 6, float(mv.dt_s), int(mv.n_frames),
                      float(mv.label_fraction), sal / conj, prev, cfg=cfg)


def puntuar(sal):
    tmp = sal / "_eval"
    tmp.mkdir(parents=True, exist_ok=True)
    for m in EJ["examples_bonds"]:
        b = pd.read_parquet(sal / "examples_bonds" / "bonds" / f"{m}.parquet")
        b[["track_id", "frame"]].assign(bonds=b.mediana).to_parquet(tmp / f"{m}.parquet", index=False)
    with contextlib.redirect_stdout(io.StringIO()):
        per = score.score_bonds(DATOS / "examples_bonds" / "tracks", tmp)
    r = dict(bonds_exacto=float((per.share_exact * per.answered).sum() / per.positions.sum()),
             bonds_mae=float(np.average(per.mean_abs_err, weights=per.answered)))
    for _, f in per.iterrows():
        r[f"exacto_{f.movie_id}"] = round(float(f.share_exact), 4)
    ver = pd.read_csv(DATOS / "examples_kinetics" / "kinetics.csv").set_index("movie_id")
    cond = pd.read_csv(DATOS / "examples_kinetics" / "movies.csv").set_index("movie_id").condition_id
    filas, S_err = [], []
    for m in ver.index:
        p = json.loads((sal / "examples_kinetics" / "params" / f"{m}.json").read_text())
        S = p["S_M1"]
        f = F_V6.get(cond[m], 0.64)
        filas.append(dict(movie_id=m, kon=p["kon_M1"], koff=(1 - f) * S, kdig=f * S, D_anchor=p["D_anchor"]))
        S_err.append(abs(np.log10(S / (ver.loc[m, "koff"] + ver.loc[m, "kdig"]))))
    s = score.score_params(ver.reset_index(), pd.DataFrame(filas)).iloc[0]
    r.update(kon=float(s.kon_mean_abs_log10_err), S=float(np.mean(S_err)), D_anchor=float(s.D_anchor_mean_abs_log10_err),
             koff=float(s.koff_mean_abs_log10_err), kdig=float(s.kdig_mean_abs_log10_err))
    return r


def anotar(nombre, desc, cfg, r, seg, base_bonds, base_cte):
    fila = dict(fecha=dtm.datetime.now().strftime("%Y-%m-%d %H:%M"), experimento=nombre, cambio=desc,
                cfg=json.dumps(cfg, sort_keys=True), **{k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()},
                minutos=round(seg / 60, 1))
    df = pd.read_csv(REG_CSV) if REG_CSV.exists() else pd.DataFrame()
    df = pd.concat([df[df.experimento != nombre] if len(df) else df, pd.DataFrame([fila])], ignore_index=True)
    df.to_csv(REG_CSV, index=False)
    lin = [f"| {f.experimento} | {f.cambio} | {f.bonds_exacto:.4f} | {f.bonds_mae:.4f} | {f.kon:.4f} | {f.S:.4f} | "
           f"{f.D_anchor:.4f} | {f.koff:.4f} | {f.kdig:.4f} | {f.minutos} |" for f in df.itertuples()]
    REG_MD.write_text(
        "# Registro de experimentos de la v7\n\n"
        "Cada fila cambia una sola cosa frente a su línea base (columna «cambio»). Validación: solo\n"
        "`examples_bonds` (enlaces) y `examples_kinetics` (constantes), con el `score.py` oficial.\n"
        "Constantes: error |log10| medio; `kon` y `S = koff + kdig` del modelo con agotamiento; `koff`/`kdig`\n"
        "con el reparto de la v6. Generado por `experimento.py`; la decisión de cada experimento está en\n"
        "`README.md`.\n\n"
        "| exp. | cambio | enlaces exacto | enlaces MAE | kon | S | D_anchor | koff | kdig | min |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(lin) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nombre")
    ap.add_argument("desc")
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--existente", type=Path, default=None, help="puntuar un ajuste ya hecho (no reajusta)")
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    cfg = json.loads(a.cfg)
    t0 = time.time()
    if a.existente:
        sal = a.existente
    else:
        sal = SALIDAS / a.nombre
        ts = [(c, m, sal, cfg) for c, ms in EJ.items() for m in ms]
        with ProcessPoolExecutor(a.procs) as ex:
            list(ex.map(_uno, ts))
    r = puntuar(sal)
    anotar(a.nombre, a.desc, cfg, r, time.time() - t0, None, None)
    print(a.nombre, {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})


if __name__ == "__main__":
    main()
