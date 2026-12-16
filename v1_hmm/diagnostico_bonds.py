# -*- coding: utf-8 -*-
"""Diagnostico de los bonds del HMM (v0/v1) en examples_bonds.

  python3 diagnostico_bonds.py [--salida ../v0_hmm/salidas/prueba]

1. Matriz de confusion (k verdadero frente a k predicho) y errores por k, por posicion
   en la traza y por distancia al cambio de k mas cercano.
2. Prueba "oraculo": el mismo HMM, pero con parametros estimados desde la VERDAD
   (tasas por conteo de transiciones, D y off por varianza por k, pi de la primera fila).
   Si el oraculo mejora poco, el limite esta en la informacion o en la emision; si mejora
   mucho, el problema esta en el ajuste de parametros.
Solo lectura: no modifica nada de v0_hmm ni de resultados/.
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "v0_hmm"))
import hmm_pelicula as H  # noqa: E402

DATOS = Path(os.environ.get("P1_DATOS", str(AQUI.parent / "data" / "Phage_tracking_kinetics_hackaton" / "public")))
N = 6


def parametros_oraculo(d, k, dt):
    """Tasas, D, off y pi estimados desde los bonds verdaderos (misma parametrizacion del HMM)."""
    ks = np.arange(1, N + 1, dtype=float)
    s, r2, ultimo = d["s"], d["r2"], d["ultimo"]
    sig = ~ultimo & (s == 1)
    k_sig = np.r_[k[1:], 0]                                  # k de la fila siguiente
    up = (sig & (k_sig == k + 1)).sum()
    dn = (sig & (k_sig == k - 1)).sum()
    Tk = np.array([(sig & (k == j)).sum() for j in range(1, N + 1)], float)
    salidas = 0
    for m, (i, j) in enumerate(d["tramos"]):
        if d["se_fue"][m]:
            Tk[k[j - 1] - 1] += 1
            salidas += 1 if k[j - 1] == 1 else 0
    kon = up / (dt * (Tk * (N - ks)).sum())
    koff = (dn + salidas) / (dt * (Tk * ks).sum())
    W = Tk * 0
    R = Tk * 0
    for j in range(1, N + 1):
        sel = sig & (k == j)
        W[j - 1], R[j - 1] = sel.sum(), r2[sel].sum()

    def f(z):
        v = 2 * np.exp(z[0]) * dt / ks + np.exp(z[1])
        return float((W * np.log(v) + R / (2 * v)).sum())

    z = minimize(f, np.log([0.4, 0.03]), method="Nelder-Mead", options=dict(xatol=1e-8, fatol=1e-10, maxiter=2000)).x
    pi = np.bincount(np.array([k[i] for i, _ in d["tramos"]]) - 1, minlength=N).astype(float) + 1e-6
    return dict(kon_c=kon, koff_kdig=koff, D_anchor=float(np.exp(z[0])), off=float(np.exp(z[1]))), pi / pi.sum(), W


def distancia_al_cambio(d, k):
    """Fotogramas hasta el cambio de k mas cercano dentro de la traza (inf si no cambia)."""
    out = np.full(len(k), np.inf)
    for i, j in d["tramos"]:
        kk = k[i:j]
        cambia = np.flatnonzero(np.diff(kk) != 0)
        if len(cambia):
            t = np.arange(j - i)
            dist = np.abs(t[:, None] - (cambia[None, :] + 0.5))
            out[i:j] = dist.min(axis=1)
    return out


def metricas(k, p):
    return float((k == p).mean()), float(np.abs(k - p).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=str(AQUI.parent / "v0_hmm" / "salidas" / "prueba"))
    a = ap.parse_args()
    sal = Path(a.salida) / "examples_bonds"
    mv = pd.read_csv(DATOS / "examples_bonds" / "movies.csv")
    todos = []
    print("=== 1. DIAGNOSTICO DE LOS BONDS ACTUALES (mediana) y 2. ORACULO ===")
    for r in mv.itertuples():
        t = pd.read_parquet(DATOS / "examples_bonds" / "tracks" / f"{r.movie_id}.parquet")
        t = t.sort_values(["track_id", "frame"], kind="stable").reset_index(drop=True)
        b = pd.read_parquet(sal / "bonds" / f"{r.movie_id}.parquet").reset_index(drop=True)
        assert (b.track_id.values == t.track_id.values).all() and (b.frame.values == t.frame.values).all()
        k = t.bonds.to_numpy().astype(int)
        p = b.mediana.to_numpy().astype(int)
        d = H.preparar(H.cargar(DATOS / "examples_bonds" / "tracks" / f"{r.movie_id}.parquet"), int(r.n_frames))
        pos = np.concatenate([np.arange(j - i) for i, j in d["tramos"]])
        dist = distancia_al_cambio(d, k)
        # --- oraculo
        th, pi, W = parametros_oraculo(d, k, float(r.dt_s))
        e = H.forward_backward(d, N, th, float(r.dt_s), pi, estadisticas=False)
        po = H.decodificar(e["gamma"])[1].astype(int)
        # --- emision sola (sin dinamica): moda de la verosimilitud por fila con el pi del oraculo
        logb = H.emision(d, N, th["D_anchor"], th["off"], float(r.dt_s))
        pe = (logb + np.log(pi)).argmax(axis=1) + 1
        a_v0, m_v0 = metricas(k, p)
        a_or, m_or = metricas(k, po)
        a_em, m_em = metricas(k, pe)
        print(f"\n{r.movie_id}: v0 exacto {a_v0:.4f} MAE {m_v0:.4f} | oraculo exacto {a_or:.4f} MAE {m_or:.4f} "
              f"| emision sola (sin dinamica) exacto {a_em:.4f} MAE {m_em:.4f}")
        print(f"   parametros oraculo: kon_c={th['kon_c']:.5f} koff+kdig={th['koff_kdig']:.5f} "
              f"D={th['D_anchor']:.3f} off={th['off']:.4f}  (HMM ajustado: ver params json)")
        import json
        j = json.loads((sal / "params" / f"{r.movie_id}.json").read_text())
        print(f"   parametros HMM ajustado: kon_c={j['kon_c']:.5f} koff+kdig={j['koff_kdig']:.5f} "
              f"D={j['D_anchor']:.3f} off={j['off']:.4f}")
        todos.append(pd.DataFrame(dict(movie=r.movie_id, k=k, p=p, po=po, pos=pos, dist=dist)))
    D = pd.concat(todos, ignore_index=True)
    k, p, po = D.k.values, D.p.values, D.po.values
    print("\n=== GLOBAL (3 peliculas) ===")
    print(f"v0 actual:  exacto {metricas(k, p)[0]:.4f}  MAE {metricas(k, p)[1]:.4f}")
    print(f"oraculo:    exacto {metricas(k, po)[0]:.4f}  MAE {metricas(k, po)[1]:.4f}")
    cm = pd.crosstab(D.k, D.p, normalize="index").round(3)
    cm.index.name, cm.columns.name = "k verdadero", "k predicho"
    print("\nMatriz de confusion (filas = verdad, suma 1):")
    print(cm.to_string())
    print("\nPor k verdadero:")
    g = D.assign(kv=D.k).groupby("kv").apply(lambda x: pd.Series(dict(
        filas=len(x), exacto=(x.p == x.k).mean(), exacto_oraculo=(x.po == x.k).mean(),
        sesgo=(x.p - x.k).mean(), menos1=(x.p == x.k - 1).mean(), mas1=(x.p == x.k + 1).mean(),
        lejos=((x.p - x.k).abs() >= 2).mean())), include_groups=False)
    print(g.round(3).to_string())
    err = (D.p - D.k)
    print(f"\nSigno del error: sub-estima {(err < 0).mean():.3f}, acierta {(err == 0).mean():.3f}, "
          f"sobre-estima {(err > 0).mean():.3f}; |error|>=2: {(err.abs() >= 2).mean():.3f}")
    print("\nPor posicion en la traza (fila numero):")
    b = pd.cut(D.pos, [-1, 9, 49, 199, 10**9], labels=["0-9", "10-49", "50-199", ">=200"])
    print(D.assign(ok=(D.p == D.k), oc=(D.po == D.k)).groupby(b, observed=True)[["ok", "oc"]].agg(["mean"]).round(3)
          .assign(filas=D.groupby(b, observed=True).size()).to_string())
    print("\nPor distancia al cambio de k mas cercano (fotogramas):")
    b = pd.cut(D.dist, [-1, 2, 5, 10, 20, 50, np.inf], labels=["<=2", "3-5", "6-10", "11-20", "21-50", ">50 / sin cambio"])
    print(D.assign(ok=(D.p == D.k), oc=(D.po == D.k)).groupby(b, observed=True)[["ok", "oc"]].mean().round(3)
          .assign(filas=D.groupby(b, observed=True).size()).to_string())


if __name__ == "__main__":
    main()
