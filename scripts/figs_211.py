"""Figuras matplotlib del informe 2.11 -> figures/2.11/.

Migrado de notes/reto-hackathon3/scripts/2.11/figs_211.py (repo raiz) a este repo.
Lee el dataset de data/Phage_tracking_kinetics_hackaton/public y escribe en figures/2.11.

Cinco figuras se calculan de los datos (Dk_curve, bonds_ocupacion, bonds_pred_vs_true,
ruido_msd, track_bonds_ejemplo). Dos usan mediciones del baseline registradas en la
sesion del 2026-12-14 (kinetics_pred_vs_true, evento_tasas); estan hardcodeadas con
su fuente para reproducir exactamente las figuras del informe.

Ejecutar: uv run python scripts/figs_211.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = (
    Path(__file__).parent.parent
    / "data"
    / "Phage_tracking_kinetics_hackaton"
    / "public"
)
OUT = Path(__file__).parent.parent / "figures" / "2.11"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "figure.dpi": 130,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "font.size": 10,
        "axes.titlesize": 11,
    }
)
BCOLORS = {
    1: "#4c9be8",
    2: "#5fae5f",
    3: "#e1a95f",
    4: "#d98c5f",
    5: "#b05f8f",
    6: "#8046a5",
}


def local_D(df, lags=range(1, 8), win=9):
    """D por posicion (pendiente del MSD por el origen) + mediana movil por track."""
    out = []
    for tid, g in df.groupby("track_id", sort=False):
        g = g.sort_values("frame")
        xy = g[["x_um", "y_um"]].to_numpy()
        dt = (g.t_s.iloc[1] - g.t_s.iloc[0]) if len(g) > 1 else 1.0
        n = len(xy)
        num = np.zeros(n)
        den = 0.0
        for lag in lags:
            if n > lag:
                d2 = ((xy[lag:] - xy[:-lag]) ** 2).sum(axis=1)
                num[: n - lag] += lag * d2
                den += lag * lag
        D = num / (4 * dt * den) if den > 0 else np.full(n, np.nan)
        Dsm = pd.Series(D).rolling(win, center=True, min_periods=1).median().to_numpy()
        out.append(
            pd.DataFrame(
                {
                    "track_id": tid,
                    "frame": g.frame.to_numpy(),
                    "D_local": D,
                    "D_smooth": Dsm,
                    "bonds": g.bonds.to_numpy() if "bonds" in g else np.nan,
                    "x": g.x_um.to_numpy(),
                    "y": g.y_um.to_numpy(),
                }
            )
        )
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------- datos de examples_bonds
bdir = ROOT / "examples_bonds" / "tracks"
bmovies = pd.read_csv(ROOT / "examples_bonds" / "movies.csv")

Ds = []
med_by_k = []
for mid in bmovies.movie_id:
    df = pd.read_parquet(bdir / f"{mid}.parquet")
    d = local_D(df)
    Ds.append(d)
    med_by_k.append(d.groupby("bonds").D_local.median())

# ---- Figura 2: curva D(k) con ajuste global ----
glob = pd.concat(med_by_k, axis=1).mean(axis=1)
ks = glob.index.to_numpy(float)
b, a = np.polyfit(np.log(ks), np.log(glob.to_numpy(float)), 1)
alpha = -b
A = np.exp(a)

fig, ax = plt.subplots(figsize=(6, 4.2))
for mid, d in zip(bmovies.movie_id, Ds):
    med = d.groupby("bonds").D_local.median()
    ax.plot(med.index, med.to_numpy(), "o-", label=mid, alpha=0.7)
kk = np.linspace(1, 6, 100)
ax.plot(
    kk,
    A * kk ** (-alpha),
    "--",
    color="#d62728",
    label=f"ajuste D(k)={A:.2f}·k^-{alpha:.2f}",
)
ax.set_xlabel("numero de enlaces k")
ax.set_ylabel("difusion local D (um2/s)")
ax.set_title("La movilidad baja con el numero de enlaces (examples_bonds)")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "Dk_curve.png")
plt.close(fig)

# ---- Figura 6: ocupacion de bonds en los 3 movies ----
fig, ax = plt.subplots(figsize=(7, 4.2))
occ = []
for mid, d in zip(bmovies.movie_id, Ds):
    s = d.bonds.value_counts(normalize=True).sort_index()
    s.name = mid
    occ.append(s)
occ = pd.concat(occ, axis=1).fillna(0)
x = np.arange(len(occ.index))
w = 0.25
for i, mid in enumerate(bmovies.movie_id):
    ax.bar(x + (i - 1) * w, occ[mid].to_numpy(), w, label=mid, color=plt.cm.tab10(i))
ax.set_xticks(x)
ax.set_xticklabels([f"k={int(k)}" for k in occ.index])
ax.set_ylabel("fraccion de posiciones")
ax.set_title("Ocupacion de bonds en movies de ejemplo")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "bonds_ocupacion.png")
plt.close(fig)

# ---- Figura 7: clasificador baseline, bonds predicho vs verdadero ----
fig, ax = plt.subplots(figsize=(5.5, 5))
all_true, all_pred = [], []
for mid, d in zip(bmovies.movie_id, Ds):
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.exp((a - np.log(np.clip(d.D_smooth, 1e-4, None))) / alpha)
    pred = np.clip(np.round(k), 1, 6).astype(int)
    all_true.append(d.bonds.to_numpy())
    all_pred.append(pred)
all_true = np.concatenate(all_true)
all_pred = np.concatenate(all_pred)
ax.scatter(
    all_true + np.random.default_rng(0).uniform(-0.2, 0.2, len(all_true)),
    all_pred + np.random.default_rng(1).uniform(-0.2, 0.2, len(all_pred)),
    s=3,
    alpha=0.15,
    color="#4c9be8",
)
ax.plot([0.5, 6.5], [0.5, 6.5], "--", color="#d62728", label="prediccion perfecta")
exact = (all_true == all_pred).mean()
ax.set_xlabel("bonds verdadero")
ax.set_ylabel("bonds predicho (baseline)")
ax.set_title(f"Clasificador por movilidad: exactitud={exact:.2f}")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "bonds_pred_vs_true.png")
plt.close(fig)


# ---- Figura 5: ruido, MSD vs rezago (high vs standard) ----
def msd_by_lag(df, maxlag=10):
    acc = np.zeros(maxlag + 1)
    cnt = np.zeros(maxlag + 1)
    for tid, g in df.groupby("track_id", sort=False):
        g = g.sort_values("frame")
        xy = g[["x_um", "y_um"]].to_numpy()
        for lag in range(1, maxlag + 1):
            if len(xy) > lag:
                d2 = ((xy[lag:] - xy[:-lag]) ** 2).sum(axis=1)
                acc[lag] += d2.sum()
                cnt[lag] += len(d2)
    return acc[1:] / cnt[1:]


mv = pd.read_csv(ROOT / "data" / "movies.csv")
high_mid = mv.query("condition_id=='C05'").movie_id.iloc[0]
std_mid = mv.query("condition_id=='C04'").movie_id.iloc[0]
df_high = pd.read_parquet(ROOT / "data" / "tracks" / f"{high_mid}.parquet")
df_std = pd.read_parquet(ROOT / "data" / "tracks" / f"{std_mid}.parquet")
lags = np.arange(1, 11)
fig, ax = plt.subplots(figsize=(6, 4.2))
ax.plot(lags, msd_by_lag(df_std), "o-", label=f"{std_mid} (ruido standard)")
ax.plot(lags, msd_by_lag(df_high), "s-", label=f"{high_mid} (ruido high)")
ax.set_xlabel("rezago (frames)")
ax.set_ylabel("MSD (um2)")
ax.set_title("El ruido infla el MSD de rezago corto")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "ruido_msd.png")
plt.close(fig)

# ---- Figura 3: trayectoria de ejemplo coloreada por bonds ----
mid = bmovies.movie_id.iloc[0]
d = Ds[0]
# track con mas variedad de bonds y longitud suficiente
nb = d.groupby("track_id").bonds.agg(["nunique", "count"])
cand = nb[(nb["count"] > 60)]
tid = cand["nunique"].idxmax() if len(cand) else d.track_id.iloc[0]
g = d[d.track_id == tid].sort_values("frame")
fig, ax = plt.subplots(figsize=(5.5, 5))
for bval in sorted(g.bonds.dropna().unique()):
    sub = g[g.bonds == bval]
    ax.plot(sub.x, sub.y, ".", ms=3, color=BCOLORS[int(bval)], label=f"k={int(bval)}")
ax.set_xlabel("x (um)")
ax.set_ylabel("y (um)")
ax.set_title(f"Trayectoria {tid} coloreada por numero de enlaces")
ax.legend(fontsize=8, markerscale=2)
fig.tight_layout()
fig.savefig(OUT / "track_bonds_ejemplo.png")
plt.close(fig)

# ---- Figura 8: cinetica baseline predicha vs verdadera ----
# Mediciones registradas de la ejecucion de pipeline_211.py (sesion 2026-12-14)
# sobre examples_kinetics: (verdadero, predicho). Los verdaderos cuadran con
# examples_kinetics/kinetics.csv; los predichos salen del baseline de movilidad.
kin = {
    "SAUJ7P": {
        "kon": (0.0168859, 0.0234),
        "koff_kdig": (0.0205, 0.0272),
        "D_anchor": (0.6675645, 0.350),
    },
    "FZKVZK": {
        "kon": (0.0064832, 0.0308),
        "koff_kdig": (0.0038, 0.0240),
        "D_anchor": (0.6075312, 0.320),
    },
    "X6BIQ3": {
        "kon": (0.0082218, 0.0351),
        "koff_kdig": (0.0106, 0.0198),
        "D_anchor": (0.4012614, 0.315),
    },
}
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
for ax, param in zip(axes, ["kon", "koff_kdig", "D_anchor"]):
    xs, ys, lbls = [], [], []
    for mid, vals in kin.items():
        t, p = vals[param]
        xs.append(t)
        ys.append(p)
        lbls.append(mid)
    ax.scatter(xs, ys, s=60, color="#4c9be8")
    lim = [min(xs + ys) * 0.5, max(xs + ys) * 2]
    ax.plot(lim, lim, "--", color="#d62728", label="prediccion perfecta")
    for x, y, lbl in zip(xs, ys, lbls):
        ax.annotate(lbl, (x, y), fontsize=7, xytext=(4, 4), textcoords="offset points")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("verdadero")
    ax.set_ylabel("predicho (baseline)")
    ax.set_title(param.replace("_", "+"))
    ax.legend(fontsize=7)
fig.suptitle("Estimacion cinetica baseline vs verdad (errores log10 de 0.1 a 0.8)")
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(OUT / "kinetics_pred_vs_true.png")
plt.close(fig)

# ---- Figura 4: tasas de evento, observadas vs modelo kon(N-k)c ----
# Mediciones registradas de explore_211.py (sesion 2026-12-14) sobre los movies
# de examples_bonds; gain_model usa el kon verdadero de la condicion correspondiente.
ev = {
    "8PXAOX": {"gain_obs": 0.044, "gain_model": 0.046, "loss_obs": 0.040},
    "BWPU3Z": {"gain_obs": 0.013, "gain_model": 0.012, "loss_obs": 0.020},
    "9HV39E": {"gain_obs": 0.033, "gain_model": 0.040, "loss_obs": 0.043},
}
fig, ax = plt.subplots(figsize=(6, 4.2))
x = np.arange(len(ev))
ax.bar(
    x - 0.18,
    [v["gain_obs"] for v in ev.values()],
    0.35,
    label="ganancia observada",
    color="#4c9be8",
)
ax.bar(
    x + 0.18,
    [v["gain_model"] for v in ev.values()],
    0.35,
    label="ganancia modelo kon(N-k)c",
    color="#d62728",
)
ax.set_xticks(x)
ax.set_xticklabels(list(ev.keys()))
ax.set_ylabel("tasas por frame")
ax.set_title("Las tasas de cambio de enlace cuadran con el modelo")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "evento_tasas.png")
plt.close(fig)

print("figuras 2.11 generadas en", OUT)
for f in sorted(OUT.glob("*.png")):
    print(" -", f.name)
