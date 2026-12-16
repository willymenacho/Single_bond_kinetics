# -*- coding: utf-8 -*-
"""Diagnostico de la v2 con la verdad de examples_bonds (pasos 0 a 2 del plan de la etapa 1).

  python3 -I v2_hmm/diagnostico_v2.py [--v2 salidas/v2] [--v0 salidas/v0] [--boot 1000]

Solo lee: no modifica hmm_v2.py ni las salidas. Imprime:
  A. metricas por pelicula y globales de v2 (y v0), con intervalo bootstrap por trazas
  B. matriz de confusion y acierto por k
  C. oraculo: el mismo HMM v2 con parametros ajustados con los bonds VERDADEROS
  D. ley D(k): varianza observada por k frente a la del modelo
  E. convencion de la emision en los pasos donde k cambia
  F. correlacion de pasos consecutivos (memoria del ruido / wobble)
  G. calibracion de las probabilidades posteriores
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
sys.path.insert(0, str(AQUI))
import hmm_v2 as M  # noqa: E402

H = M.H
DATOS = Path(os.environ.get("P1_DATOS", str(BASE / "data" / "Phage_tracking_kinetics_hackaton" / "public")))
N = 6


# ---------------------------------------------------------------- utilidades
def posterior(d, th, pi, dt):
    """Probabilidad posterior de k en cada fila (n, N), con la escala por traza integrada.
    Mismo calculo que hmm_v2.paso_e(final=True), pero devolviendo la posterior completa."""
    saltos = np.unique(d["s"])
    A_, salida = H.matrices(N, th["kon_c"], th["koff_kdig"], dt, saltos)
    A = [A_[int(s)] for s in saltos]
    AT = [a.T for a in A]
    V = M.varianza(N, th, dt, saltos)
    C0, I2 = -np.log(2 * np.pi * V), 1 / (2 * V)
    lpr = M.prior_escala(th["sigma_D"])
    si = np.searchsorted(saltos, d["s"])
    r2 = d["r2"]
    nQ = len(M.ESC)
    G = np.empty((d["n"], N))
    for m, (i, j) in enumerate(d["tramos"]):
        L = j - i
        ss = si[i:j]
        lb = C0[ss] - r2[i:j, None, None] * I2[ss]
        lb[-1] = 0.0
        mx = lb.max(axis=2, keepdims=True)
        b = np.exp(lb - mx)
        al = np.empty((L, nQ, N)); c = np.empty((L, nQ))
        a = pi * b[0]; c[0] = a.sum(1); a = a / c[0][:, None]; al[0] = a
        for t in range(1, L):
            a = (a @ A[ss[t - 1]]) * b[t]; z = a.sum(1); c[t] = z; a = a / z[:, None]; al[t] = a
        fin = salida if d["se_fue"][m] else np.ones(N)
        lq = mx[:, :, 0].sum(0) + np.log(c).sum(0) + np.log(al[-1] @ fin) + lpr
        w = np.exp(lq - lq.max()); w /= w.sum()
        be = np.empty((L, nQ, N)); v = np.broadcast_to(fin, (nQ, N)); be[-1] = v
        for t in range(L - 2, -1, -1):
            v = (b[t + 1] * v) @ AT[ss[t]]; v = v / v.sum(1)[:, None]; be[t] = v
        g = al * be
        g /= g.sum(2)[:, :, None]
        G[i:j] = (g * w[None, :, None]).sum(1)
    return G


def ajuste_oraculo(d, k, dt, th0, vueltas=25):
    """EM con k CONOCIDO: solo la escala por traza queda oculta. Devuelve los parametros MLE."""
    saltos = np.unique(d["s"])
    si = np.searchsorted(saltos, d["s"])
    nS, nQ = len(saltos), len(M.ESC)
    ult = d["ultimo"]
    starts = np.array([i for i, _ in d["tramos"]])
    tr = np.repeat(np.arange(len(starts)), np.diff(np.r_[starts, d["n"]]))
    X = np.zeros((nS, N, N)); E = np.zeros(N); P0 = np.zeros(N)
    ok = ~ult
    np.add.at(X, (si[ok], k[ok] - 1, np.r_[k[1:], 1][ok] - 1), 1.0)
    for m, (i, j) in enumerate(d["tramos"]):
        P0[k[i] - 1] += 1
        if d["se_fue"][m]:
            E[k[j - 1] - 1] += 1
    th = dict(th0)
    for _ in range(vueltas):
        V = M.varianza(N, th, dt, saltos)
        ll = -np.log(2 * np.pi * V[si, :, k - 1]) - d["r2"][:, None] / (2 * V[si, :, k - 1])   # (n, Q)
        ll[ult] = 0.0
        lq = np.add.reduceat(ll, starts, axis=0) + M.prior_escala(th["sigma_D"])
        w = np.exp(lq - lq.max(1, keepdims=True)); w /= w.sum(1, keepdims=True)
        wr = w[tr] * ok[:, None]                                                            # (n, Q)
        W = np.zeros((nS, nQ, N)); R = np.zeros((nS, nQ, N))
        idx = si * N + (k - 1)
        for q in range(nQ):
            W[:, q, :] = np.bincount(idx, wr[:, q], nS * N).reshape(nS, N)
            R[:, q, :] = np.bincount(idx, wr[:, q] * d["r2"], nS * N).reshape(nS, N)
        e = dict(X=X, E=E, P0=P0, W=W, R=R, We=w.sum(0))
        th_n, pi = M.paso_m(e, N, th, dt, saltos)
        cambio = max(abs(th_n[x] / th[x] - 1) for x in th)
        th = th_n
        if cambio < 1e-4:
            break
    return th, pi


def metr(k, p):
    return float((p == k).mean()), float(np.abs(p - k).mean())


def boot(df, cols, B, rng):
    """Intervalo 95 % por remuestreo de trazas dentro de cada pelicula (acierto y MAE)."""
    grupos = [g for _, g in df.groupby(["movie", "track_id"], sort=False)]
    por_peli = {}
    for g in grupos:
        por_peli.setdefault(g.movie.iat[0], []).append(g)
    res = {c: [] for c in cols}
    stats = {m: [(len(g), {c: ((g[c] == g.k).sum(), (g[c] - g.k).abs().sum()) for c in cols}) for g in gs]
             for m, gs in por_peli.items()}
    for _ in range(B):
        tot = {c: [0, 0, 0] for c in cols}
        for m, lst in stats.items():
            sel = rng.integers(0, len(lst), len(lst))
            for s in sel:
                n, dc = lst[s]
                for c in cols:
                    tot[c][0] += dc[c][0]; tot[c][1] += dc[c][1]; tot[c][2] += n
        for c in cols:
            res[c].append((tot[c][0] / tot[c][2], tot[c][1] / tot[c][2]))
    return {c: np.array(v) for c, v in res.items()}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v2", type=Path, default=BASE / "salidas" / "v2")
    ap.add_argument("--v0", type=Path, default=BASE / "salidas" / "v0")
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    mv = pd.read_csv(DATOS / "examples_bonds" / "movies.csv")
    filas, extra = [], {}
    for r in mv.itertuples():
        mid, dt = r.movie_id, float(r.dt_s)
        ruta = DATOS / "examples_bonds" / "tracks" / f"{mid}.parquet"
        t = pd.read_parquet(ruta).sort_values(["track_id", "frame"], kind="stable").reset_index(drop=True)
        d = H.preparar(H.cargar(ruta), int(r.n_frames))
        k = t.bonds.to_numpy().astype(int)
        b2 = pd.read_parquet(a.v2 / "examples_bonds" / "bonds" / f"{mid}.parquet")
        b0 = pd.read_parquet(a.v0 / "examples_bonds" / "bonds" / f"{mid}.parquet")
        assert (b2.frame.values == t.frame.values).all() and (b0.frame.values == t.frame.values).all()
        p2 = json.loads((a.v2 / "examples_bonds" / "params" / f"{mid}.json").read_text())
        th2 = {x: p2[x] for x in M.CLAVES}
        pi2 = np.array(p2["pi"])
        G2 = posterior(d, th2, pi2, dt)
        assert ((np.cumsum(G2, 1) >= 0.5).argmax(1) + 1 == b2.mediana.values).mean() > 0.999
        tho, pio = ajuste_oraculo(d, k, dt, th2)
        Go = posterior(d, tho, pio, dt)
        po = (np.cumsum(Go, 1) >= 0.5).argmax(1) + 1
        filas.append(pd.DataFrame(dict(movie=mid, track_id=t.track_id.values, k=k, v0=b0.mediana.values,
                                       v2=b2.mediana.values, orac=po, conf=G2.max(1), moda=G2.argmax(1) + 1)))
        extra[mid] = dict(d=d, t=t, k=k, dt=dt, th2=th2, tho=tho)
        print(f"{mid}: params v2  " + "  ".join(f"{x}={th2[x]:.4g}" for x in M.CLAVES))
        print(f"{mid}: oraculo    " + "  ".join(f"{x}={tho[x]:.4g}" for x in M.CLAVES))
    D = pd.concat(filas, ignore_index=True)

    print("\n=== A. METRICAS DE BONDS (mediana de la posterior) ===")
    rows = []
    for mid, g in list(D.groupby("movie", sort=False)) + [("GLOBAL", D)]:
        rows.append(dict(pelicula=mid, **{f"{c}_exacto": metr(g.k, g[c])[0] for c in ("v0", "v2", "orac")},
                         **{f"{c}_MAE": metr(g.k, g[c])[1] for c in ("v0", "v2", "orac")}))
    print(pd.DataFrame(rows).round(4).to_string(index=False))
    rng = np.random.default_rng(0)
    bs = boot(D, ["v0", "v2", "orac"], a.boot, rng)
    for c in ("v0", "v2", "orac"):
        lo, hi = np.percentile(bs[c], [2.5, 97.5], axis=0)
        print(f"  {c:5s} IC95 exacto [{lo[0]:.4f}, {hi[0]:.4f}]  MAE [{lo[1]:.4f}, {hi[1]:.4f}]")
    dlt = bs["v2"][:, 0] - bs["v0"][:, 0]
    print(f"  mejora v2 - v0 en exacto (pareada): {dlt.mean():.4f}  IC95 [{np.percentile(dlt, 2.5):.4f}, "
          f"{np.percentile(dlt, 97.5):.4f}]")
    dlt = bs["orac"][:, 0] - bs["v2"][:, 0]
    print(f"  margen oraculo - v2 en exacto (pareado): {dlt.mean():.4f}  IC95 [{np.percentile(dlt, 2.5):.4f}, "
          f"{np.percentile(dlt, 97.5):.4f}]")

    print("\n=== B. MATRIZ DE CONFUSION v2 (filas = verdad, suma 1) ===")
    cm = pd.crosstab(D.k, D.v2, normalize="index").round(3)
    cm.index.name, cm.columns.name = "k verdadero", "k predicho"
    print(cm.to_string())
    g = D.assign(kv=D.k).groupby("kv")
    print(pd.DataFrame(dict(filas=g.size(), v0=g.apply(lambda x: (x.v0 == x.k).mean(), include_groups=False),
                            v2=g.apply(lambda x: (x.v2 == x.k).mean(), include_groups=False),
                            oraculo=g.apply(lambda x: (x.orac == x.k).mean(), include_groups=False),
                            sesgo_v2=g.apply(lambda x: (x.v2 - x.k).mean(), include_groups=False))).round(3).to_string())

    print("\n=== D. LEY D(k): varianza por coordenada en pasos de 1 fotograma sin cambio de k ===")
    print("    obs = media(r2)/2 ; modelo = 2 D E[e] dt / k + off, con los parametros del ORACULO")
    tab = []
    for mid, x in extra.items():
        d, k, dt, th = x["d"], x["k"], x["dt"], x["tho"]
        k1 = np.r_[k[1:], 0]
        est = ~d["ultimo"] & (d["s"] == 1) & (k1 == k)
        Ee = float(np.exp(0.5 * th["sigma_D"] ** 2))
        for j in range(1, N + 1):
            s = est & (k == j)
            obs = d["r2"][s].mean() / 2
            mod = 2 * th["D_anchor"] * Ee * dt / j + th["off"]
            tab.append(dict(pelicula=mid, k=j, pasos=int(s.sum()), obs=obs, modelo=mod, cociente=obs / mod))
    T = pd.DataFrame(tab)
    print(T.pivot(index="k", columns="pelicula", values="cociente").round(3).to_string())
    print("    (cociente obs/modelo; 1 = el modelo describe bien la varianza de ese k)")
    # ajuste libre v = a / k^alpha + off con todas las peliculas juntas (normalizando por D de cada una)
    from scipy.optimize import least_squares
    def res(z):
        out = []
        for mid, x in extra.items():
            tt = T[T.pelicula == mid]
            Ee = np.exp(0.5 * x["tho"]["sigma_D"] ** 2)
            pred = 2 * x["tho"]["D_anchor"] * Ee * z[0] / tt.k.values ** z[1] + z[2] * x["tho"]["off"]
            out.append((tt.obs.values - pred) / tt.obs.values)
        return np.concatenate(out)
    z = least_squares(res, [1.0, 1.0, 1.0]).x
    print(f"    ajuste libre: v = {z[0]:.3f} * 2 D E[e] / k^{z[1]:.3f} + {z[2]:.3f} * off  "
          f"(el modelo actual es 1, 1, 1)")

    print("\n=== E. CONVENCION DE LA EMISION en pasos donde k cambia (1 fotograma) ===")
    for mid, x in extra.items():
        d, k, dt, th = x["d"], x["k"], x["dt"], x["tho"]
        k1 = np.r_[k[1:], 0]
        ch = ~d["ultimo"] & (d["s"] == 1) & (k1 != k) & (k1 > 0)
        Ee = float(np.exp(0.5 * th["sigma_D"] ** 2))
        v = lambda kk: 2 * th["D_anchor"] * Ee * dt / kk + th["off"]                 # noqa: E731
        r2 = d["r2"][ch]
        ll = {}
        for nombre, var in (("k de la fila t", v(k[ch])), ("k de la fila t+1", v(k1[ch])),
                            ("mezcla 50/50", 0.5 * (v(k[ch]) + v(k1[ch])))):
            ll[nombre] = float((-np.log(2 * np.pi * var) - r2 / (2 * var)).mean())
        obs = r2.mean() / 2
        print(f"{mid}: {ch.sum()} pasos con cambio; varianza obs {obs:.4f} | modelo k_t {v(k[ch]).mean():.4f}, "
              f"k_t+1 {v(k1[ch]).mean():.4f} | loglik medio: " + ", ".join(f"{n} {l:.4f}" for n, l in ll.items()))

    print("\n=== F. CORRELACION DE PASOS CONSECUTIVOS (k constante en 3 filas seguidas) ===")
    print("    ruido de localizacion puro predice corr = -(off/2) / v_k")
    for mid, x in extra.items():
        d, k, dt, th, t = x["d"], x["k"], x["dt"], x["tho"], x["t"]
        xx, yy = t.x_um.to_numpy(float), t.y_um.to_numpy(float)
        dx, dy = np.r_[np.diff(xx), 0], np.r_[np.diff(yy), 0]
        ok1 = ~d["ultimo"] & (d["s"] == 1)
        tres = ok1[:-1] & ok1[1:] & (k[:-1] == k[1:]) & (k[1:] == np.r_[k[2:], 0])
        idx = np.flatnonzero(tres)
        out = []
        for j in range(1, N + 1):
            s = idx[k[idx] == j]
            a1 = np.r_[dx[s], dy[s]]; a2 = np.r_[dx[s + 1], dy[s + 1]]
            obs = np.corrcoef(a1, a2)[0, 1]
            Ee = np.exp(0.5 * th["sigma_D"] ** 2)
            pred = -(th["off"] / 2) / (2 * th["D_anchor"] * Ee * dt / j + th["off"])
            out.append(f"k={j}: {obs:+.3f} (pred {pred:+.3f})")
        # lag 2
        ok2 = tres[:-1] & tres[1:]
        s2 = np.flatnonzero(ok2)
        lag2 = np.corrcoef(np.r_[dx[s2], dy[s2]], np.r_[dx[s2 + 2], dy[s2 + 2]])[0, 1]
        print(f"{mid}: " + "  ".join(out) + f" | lag 2 (todos los k): {lag2:+.3f}")

    print("\n=== G. CALIBRACION DE LA POSTERIOR v2 (confianza de la moda frente a acierto real) ===")
    D["ok_moda"] = D.moda == D.k
    b = pd.cut(D.conf, [0, .3, .4, .5, .6, .7, .8, .9, 1.0])
    cal = D.groupby(b, observed=True).agg(filas=("k", "size"), confianza=("conf", "mean"), acierto=("ok_moda", "mean"))
    print(cal.round(3).to_string())
    ece = float((cal.filas * (cal.confianza - cal.acierto).abs()).sum() / cal.filas.sum())
    print(f"    error de calibracion esperado (ECE): {ece:.4f}   acierto moda {D.ok_moda.mean():.4f}")


if __name__ == "__main__":
    main()
