# -*- coding: utf-8 -*-
"""Compara las dos entregas candidatas, v5 (rama main) y v3c (esta rama), sin usar respuestas.

    P1_DATOS=/ruta/a/public python3 -I v3c_pablo/comparar.py

Escribe v3c_pablo/resultados/comparacion_v5_v3c.csv y saca por pantalla tres cosas:

1. Cuanto se diferencian las dos entregas, por parametro y separando N = 6 de N = 18.
2. kon por condicion y su dispersion entre peliculas de la misma condicion.
3. El control entre condiciones: si C08 tiene 6 veces mas LPS que C09 (rel_lps_conc), su kon
   deberia salir 6 veces mayor. Lo mismo con las concentraciones de particula, que no deberian
   cambiar kon. Esto NO usa examples_kinetics: solo conditions.csv, que es dato del problema.

El punto 3 es una comprobacion de coherencia, no una medida del error. Dice el enunciado que
condiciones con los mismos ajustes conocidos pueden diferir en lo desconocido, asi que una
desviacion pequena no demuestra nada; una grande y sistematica, si.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parents[1]
DATOS = Path(os.environ.get("P1_DATOS", str(BASE / "datos")))
TASAS = ["kon", "koff", "kdig", "D_anchor"]

# cocientes esperados entre condiciones, de conditions.csv: (a, b, lo que deberia dar kon(a)/kon(b))
# kon se define a c = 1, asi que rel_lps_conc lo multiplica; rel_particle_conc no deberia tocarlo.
PARES = [("C08", "C09", 6.0), ("C15", "C09", 0.167), ("C13", "C09", 1.0), ("C11", "C09", 1.0),
         ("C10", "C09", 1.0), ("C07", "C09", 1.0), ("C05", "C09", 1.0), ("C02", "C06", 1.0),
         ("C14", "C06", 1.0)]


def leer(carpeta, conj):
    return pd.read_csv(Path(carpeta) / f"params_{conj}.csv").set_index("movie_id")


def dlog(a, b, k):
    """log10(a/b) de la columna k, solo donde las dos son > 0."""
    ok = (a[k] > 0) & (b[k] > 0)
    return np.log10(a[k][ok] / b[k][ok])


def main():
    v5d, v5t = leer(BASE / "v5_hmm/resultados", "data"), leer(BASE / "v5_hmm/resultados", "test")
    v3d, v3t = leer(AQUI / "resultados", "data"), leer(AQUI / "resultados", "test")
    cond = pd.read_csv(DATOS / "conditions.csv").set_index("condition_id")
    mov = pd.read_csv(DATOS / "data/movies.csv").set_index("movie_id").condition_id

    print("== 1. En que se diferencian  (media de |log10(v3c/v5)|, y sesgo con signo)\n")
    print(f"{'conjunto':9} {'N':>3} {'n':>4}  " + "  ".join(f"{k:>20}" for k in TASAS))
    for conj, v3, v5 in (("data", v3d, v5d), ("test", v3t, v5t)):
        v5 = v5.loc[v3.index]
        if not (v3.n_binders == v5.n_binders).all():
            print("   aviso: los N no coinciden entre las dos entregas")
        for N in (6, 18):
            m = v3.n_binders == N
            cel = [f"{dlog(v3[m], v5[m], k).abs().mean():7.3f} ({dlog(v3[m], v5[m], k).mean():+.3f})"
                   for k in TASAS]
            print(f"{conj:9} {N:3d} {int(m.sum()):4d}  " + "  ".join(f"{c:>20}" for c in cel))
    mismo_kdig0 = all(bool(((a.kdig == 0) == (b.loc[a.index].kdig == 0)).all())
                      for a, b in ((v3d, v5d), (v3t, v5t)))
    n0 = int((v3d.kdig == 0).sum()), int((v3t.kdig == 0).sum())
    print(f"\n   peliculas con kdig = 0 ({n0[0]} en data, {n0[1]} en test): las mismas en las dos"
          f" entregas: {mismo_kdig0}")

    print("\n== 2. kon por condicion  (media geometrica; sd = dispersion en log10 dentro"
          " de la condicion)\n")
    fil = []
    for cid, g in v5d.groupby(mov.reindex(v5d.index)):
        a, b = v3d.loc[g.index], v5d.loc[g.index]
        la, lb = np.log10(a.kon), np.log10(b.kon)
        fil.append(dict(condicion=cid, n=len(g), kon_v3c=10 ** la.mean(), kon_v5=10 ** lb.mean(),
                        sd_v3c=la.std(), sd_v5=lb.std(),
                        rel_lps=cond.rel_lps_conc[cid], rel_part=cond.rel_particle_conc[cid],
                        N=cond.max_multivalency[cid], particula=cond.particle[cid]))
    t = pd.DataFrame(fil).set_index("condicion").sort_index()
    print(t.round(4).to_string())
    print("\n   Las peliculas de una condicion son replicas: una sd mucho mayor que las demas"
          "\n   senala que el ajuste se descuadra en esa condicion.")

    print("\n== 3. Control entre condiciones  (cociente de kon frente al esperado)\n")
    print(f"{'par':12} {'esperado':>9} {'v3c':>8} {'v5':>8}   {'|log10| v3c':>12} {'|log10| v5':>11}")
    e3, e5 = [], []
    for a, b, esp in PARES:
        r3, r5 = t.kon_v3c[a] / t.kon_v3c[b], t.kon_v5[a] / t.kon_v5[b]
        d3, d5 = abs(np.log10(r3 / esp)), abs(np.log10(r5 / esp))
        e3.append(d3)
        e5.append(d5)
        print(f"{a + ' / ' + b:12} {esp:9.3f} {r3:8.3f} {r5:8.3f}   {d3:12.3f} {d5:11.3f}")
    e3, e5 = np.array(e3), np.array(e5)
    print(f"\n   error medio, los {len(PARES)} pares:      v3c {e3.mean():.3f}   v5 {e5.mean():.3f}")
    print(f"   error medio, sin el par de LPS:  v3c {e3[1:].mean():.3f}   v5 {e5[1:].mean():.3f}")
    print("\n   Quitar el primer par (C08, el de LPS x6) da la vuelta al resultado: toda la"
          "\n   ventaja de v3c en este control viene de esa condicion.")

    sal = AQUI / "resultados/comparacion_v5_v3c.csv"
    t.to_csv(sal)
    print(f"\nescrito {sal.relative_to(BASE)}")


if __name__ == "__main__":
    if not (DATOS / "conditions.csv").exists():
        sys.exit(f"no encuentro {DATOS}/conditions.csv; pon P1_DATOS a la carpeta public/")
    main()
