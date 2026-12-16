# -*- coding: utf-8 -*-
"""Comprueba la ley de difusion D = D_anchor / k con los enlaces VERDADEROS (examples_bonds).

Para cada lag L = 1..4 toma pares de filas de la misma traza separados exactamente L fotogramas
y con `bonds` constante en todo el tramo; promedia el desplazamiento cuadratico por k y ajusta
MSD(L) = 4 * D(k) * L * dt + intercepto.

Si la ley D_anchor/k fuese cierta, k * D(k) seria constante.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATOS = Path(os.environ.get("P1_DATOS", "")) / "examples_bonds"
LAGS = (1, 2, 3, 4)
KMAX = 6


def pares(tr, fr, bo, x, y, L):
    """Devuelve (k, dr2) de los pares validos a distancia L."""
    n = len(tr)
    if n <= L:
        return np.array([]), np.array([])
    ok = (tr[L:] == tr[:-L]) & (fr[L:] - fr[:-L] == L)
    for j in range(1, L + 1):                      # bonds constante en todo el tramo
        ok &= bo[j:n - L + j] == bo[:-L]
    i = np.flatnonzero(ok)
    dr2 = (x[i + L] - x[i]) ** 2 + (y[i + L] - y[i]) ** 2
    return bo[i], dr2


def main():
    mv = pd.read_csv(DATOS / "movies.csv")
    filas, resumen = [], []
    for _, m in mv.iterrows():
        d = pd.read_parquet(DATOS / "tracks" / f"{m.movie_id}.parquet")
        d = d.sort_values(["track_id", "frame"], kind="stable")
        tr = d.track_id.to_numpy(); fr = d.frame.to_numpy()
        bo = d.bonds.to_numpy(); x = d.x_um.to_numpy(np.float64); y = d.y_um.to_numpy(np.float64)
        msd = {k: {} for k in range(1, KMAX + 1)}
        for L in LAGS:
            kk, dr2 = pares(tr, fr, bo, x, y, L)
            for k in range(1, KMAX + 1):
                s = dr2[kk == k]
                if len(s) >= 200:
                    msd[k][L] = (s.mean(), len(s))
        fila = {"pelicula": m.movie_id, "cond": m.condition_id}
        for k in range(1, KMAX + 1):
            pts = msd[k]
            if len(pts) < 3:
                continue
            L = np.array(sorted(pts)); yv = np.array([pts[i][0] for i in L])
            A = np.c_[L * m.dt_s, np.ones(len(L))]
            (pend, inter), *_ = np.linalg.lstsq(A, yv, rcond=None)
            D = pend / 4
            fila[f"D{k}"] = D
            fila[f"kD{k}"] = k * D
            fila[f"int{k}"] = inter
            fila[f"n{k}"] = pts[1][1] if 1 in pts else 0
            filas.append(dict(pelicula=m.movie_id, k=k, D=D, kD=k * D, intercepto=inter,
                              n_pares_lag1=pts[1][1] if 1 in pts else 0))
        resumen.append(fila)

    df = pd.DataFrame(filas)
    print("k * D(k) con los enlaces verdaderos   (constante <=> la ley D_anchor/k se cumple)")
    print(df.pivot(index="pelicula", columns="k", values="kD").round(3).to_string())
    print("\nD(k)")
    print(df.pivot(index="pelicula", columns="k", values="D").round(4).to_string())
    print("\nintercepto del MSD (um^2): el 'suelo de ruido' que absorbe `off`")
    print(df.pivot(index="pelicula", columns="k", values="intercepto").round(5).to_string())

    print("\nsubida de k*D de k=1 a k=6 (veces):")
    for p, g in df.groupby("pelicula"):
        g = g.set_index("k")
        if 1 in g.index and 6 in g.index:
            print(f"  {p}: {g.kD[6] / g.kD[1]:.3f}")

    # ---- hipotesis de Willy Paz: 1/D(k) = k/D_anchor + c  ----
    print("\najuste 1/D(k) = k/D_anchor + c   (friccion constante en serie)")
    for p, g in df.groupby("pelicula"):
        g = g[g.k <= 5]
        A = np.c_[g.k.to_numpy(float), np.ones(len(g))]
        (a, c), *_ = np.linalg.lstsq(A, 1 / g.D.to_numpy(), rcond=None)
        pred = 1 / (a * g.k.to_numpy() + c)
        r = np.abs(pred / g.D.to_numpy() - 1).max()
        print(f"  {p}: D_anchor = 1/a = {1/a:.4f}   c = {c:.4f}   peor desvio {100*r:.1f} %")

    df.to_csv(Path(__file__).resolve().parent / "verificar_difusion.csv", index=False)


if __name__ == "__main__":
    if not DATOS.is_dir():
        sys.exit("define P1_DATOS con la carpeta public/ del reto")
    main()
