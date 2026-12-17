# -*- coding: utf-8 -*-
"""Busca en los datos la huella de kdig, lo unico que el HMM no puede separar de koff.

Idea: koff suelta el LPS intacto, kdig lo consume. Solo kdig gasta el LPS de la
superficie, asi que solo kdig hace que c(t) baje durante la pelicula. Si c(t) baja:
  * la tasa de formacion de enlaces por sitio libre, kon*c(t), decae con el tiempo;
  * aterrizan menos particulas nuevas segun avanza la pelicula;
  * la tasa de PERDIDA por enlace, koff + kdig, NO depende de c: debe quedarse plana
    (control: si tambien decae, lo que vemos es un artefacto, no agotamiento).

Se mide por ventanas de tiempo, usando los enlaces de la v2 (nunca la columna `bonds`):
    kon_c(w)  = (subidas en w) / (suma de (N - k) dt en w)
    perdida(w)= (bajadas + salidas en w) / (suma de k dt en w)
    aterrizajes(w) = trazas que empiezan en w / label_fraction

La prueba decisiva es C04, C09 y C12: en conditions.csv son IDENTICAS (9NA, N = 6,
mismas concentraciones, dt y ruido). Si C04 y C12 no digieren y C09 si, la huella tiene
que separarlas. Si no las separa, en los datos no queda informacion sobre kdig y
tampoco la encontraria un metodo mas complejo (SBI).

    python3 -I analisis/huella_kdig.py [--procs 14] [--salida analisis/]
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
DATOS = Path(os.environ.get("P1_DATOS", str(BASE / "datos")))
NV = 6                      # ventanas de tiempo por pelicula
T_TRANSITORIO = 600.0       # s que se descartan al medir la caida (equilibrio inicial)


def una(arg):
    """Mide una pelicula. Devuelve una fila por ventana."""
    conj, mid, N, dt, nf, lab = arg
    tr = pd.read_parquet(DATOS / conj / "tracks" / f"{mid}.parquet",
                         columns=["track_id", "frame"])
    b = pd.read_parquet(BASE / "salidas" / "v2" / conj / "bonds" / f"{mid}.parquet")
    d = tr.join(b.set_index(["track_id", "frame"]), on=["track_id", "frame"])
    d = d.sort_values(["track_id", "frame"], kind="stable")
    k = d.mediana.to_numpy().astype(np.int16)
    fr = d.frame.to_numpy()
    tid = d.track_id.to_numpy()

    mismo = tid[1:] == tid[:-1]
    seguido = mismo & (fr[1:] - fr[:-1] == 1)          # solo pasos de 1 fotograma
    dk = np.where(seguido, k[1:].astype(np.int32) - k[:-1], 0)
    w_paso = np.minimum((fr[:-1] * dt / (nf * dt / NV)).astype(int), NV - 1)

    ultimo = np.r_[~mismo, True]                        # ultima fila de cada traza
    primero = np.r_[True, ~mismo]
    se_fue = ultimo & (fr < nf - 10)                    # acaba antes del final: salio
    w_fin = np.minimum((fr * dt / (nf * dt / NV)).astype(int), NV - 1)

    filas = []
    for w in range(NV):
        p = (w_paso == w) & seguido
        sitios = float(((N - k[:-1])[p]).sum() * dt)
        enlaces = float((k[:-1][p]).sum() * dt)
        subidas = float(np.maximum(dk[p], 0).sum())
        bajadas = float(np.maximum(-dk[p], 0).sum())
        salidas = float((se_fue & (w_fin == w)).sum())
        filas.append(dict(
            movie_id=mid, conjunto=conj, ventana=w, N=N, dt=dt,
            kon_c=subidas / sitios if sitios else np.nan,
            perdida=(bajadas + salidas) / enlaces if enlaces else np.nan,
            aterrizajes=float((primero & (w_fin == w)).sum()) / lab,
            k_medio=float(k[:-1][p].mean()) if p.any() else np.nan,
            vivas=float(p.sum()), pasos=int(p.sum())))
    return filas


def caida(g, col):
    """Pendiente de log(col) frente al tiempo, saltando el transitorio. Por decada/hora."""
    g = g[g.t_centro >= T_TRANSITORIO]
    y = np.log10(g[col].to_numpy())
    x = g.t_centro.to_numpy() / 3600.0
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return np.nan
    return float(np.polyfit(x[ok], y[ok], 1)[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=min(14, os.cpu_count()))
    ap.add_argument("--salida", type=Path, default=AQUI)
    a = ap.parse_args()

    cond = pd.read_csv(DATOS / "conditions.csv").set_index("condition_id")
    tareas = []
    for conj in ("data", "examples_kinetics", "examples_bonds"):
        mv = pd.read_csv(DATOS / conj / "movies.csv")
        for m in mv.itertuples():
            N = int(cond.loc[m.condition_id, "max_multivalency"])
            tareas.append((conj, m.movie_id, N, float(m.dt_s), int(m.n_frames),
                           float(m.label_fraction)))
    print(f"{len(tareas)} peliculas, {a.procs} procesos", flush=True)
    with ProcessPoolExecutor(a.procs) as ex:
        filas = [f for r in ex.map(una, tareas) for f in r]
    t = pd.DataFrame(filas)
    mv = pd.concat([pd.read_csv(DATOS / c / "movies.csv").assign(conjunto=c)
                    for c in ("data", "examples_kinetics", "examples_bonds")])
    t["condicion"] = t.movie_id.map(mv.set_index("movie_id").condition_id)
    t["t_centro"] = (t.ventana + 0.5) * t.dt * \
        t.movie_id.map(mv.set_index("movie_id").n_frames) / NV
    t.to_csv(a.salida / "huella_por_ventana.csv", index=False, float_format="%.6g")

    r = []
    for m, g in t.groupby("movie_id"):
        g = g.sort_values("ventana")
        r.append(dict(movie_id=m, conjunto=g.conjunto.iat[0], condicion=g.condicion.iat[0],
                      N=g.N.iat[0], dt=g.dt.iat[0],
                      pend_kon=caida(g, "kon_c"), pend_perdida=caida(g, "perdida"),
                      pend_aterrizajes=caida(g, "aterrizajes"),
                      kon_c_medio=float(g.kon_c.mean()), perdida_media=float(g.perdida.mean())))
    r = pd.DataFrame(r)
    r["lps"] = r.condicion.map(cond.rel_lps_conc)
    r["particulas"] = r.condicion.map(cond.rel_particle_conc)
    r.to_csv(a.salida / "huella_por_pelicula.csv", index=False, float_format="%.6g")

    print("\n== por condicion (pendientes en decadas por hora; negativo = decae)")
    cols = ["pend_kon", "pend_perdida", "pend_aterrizajes"]
    print(r[r.conjunto == "data"].groupby("condicion")[cols + ["kon_c_medio"]]
          .agg(["median", "std"]).round(3).to_string())

    print("\n== prueba decisiva: C04 y C12 (creemos kdig = 0) frente a C09 (identicas en todo lo demas)")
    sin = r[r.condicion.isin(["C04", "C12"]) & (r.conjunto == "data")]
    con = r[(r.condicion == "C09") & (r.conjunto == "data")]
    res = {}
    for c in cols:
        x, y = sin[c].dropna().to_numpy(), con[c].dropna().to_numpy()
        auc = float((x[:, None] > y[None, :]).mean() + 0.5 * (x[:, None] == y[None, :]).mean())
        sep = bool(x.min() > y.max() or x.max() < y.min())
        res[c] = dict(sin_dig_mediana=round(float(np.median(x)), 4),
                      con_dig_mediana=round(float(np.median(y)), 4),
                      sin_dig_rango=[round(float(x.min()), 4), round(float(x.max()), 4)],
                      con_dig_rango=[round(float(y.min()), 4), round(float(y.max()), 4)],
                      auc=round(auc, 3), separa_del_todo=sep, n=[len(x), len(y)])
        print(f"  {c}: sin dig {res[c]['sin_dig_mediana']} {res[c]['sin_dig_rango']} | "
              f"con dig {res[c]['con_dig_mediana']} {res[c]['con_dig_rango']} | "
              f"AUC {auc:.3f} | separa del todo: {sep}")

    print("\n== C15 (LPS x0,167) frente a C13 (LPS x1), las dos con 6x particulas")
    for c in ("C15", "C13"):
        q = r[(r.condicion == c) & (r.conjunto == "data")]
        print(f"  {c}: pend_kon {q.pend_kon.median():.3f}  pend_aterrizajes "
              f"{q.pend_aterrizajes.median():.3f}  kon_c medio {q.kon_c_medio.median():.5f}")

    print("\n== los 3 ejemplos con kdig verdadero")
    ver = pd.read_csv(DATOS / "examples_kinetics" / "kinetics.csv").set_index("movie_id")
    e = r[r.conjunto == "examples_kinetics"].set_index("movie_id")
    print(pd.concat([ver[["koff", "kdig"]], e[cols + ["condicion"]]], axis=1).round(4).to_string())

    json.dump(dict(prueba_C04_C12_vs_C09=res, ventanas=NV, transitorio_s=T_TRANSITORIO),
              open(a.salida / "huella_kdig.json", "w"), indent=1)
    print("\nescrito en", a.salida)


if __name__ == "__main__":
    main()
