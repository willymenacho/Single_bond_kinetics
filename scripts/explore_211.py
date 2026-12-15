"""Exploracion del dataset 2.11 (cinetica de un solo enlace, fagos)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = (
    Path(__file__).parent.parent
    / "data"
    / "Phage_tracking_kinetics_hackaton"
    / "public"
)
sep = lambda t: print(f"\n{'=' * 70}\n{t}\n{'=' * 70}")

# ------------------------------------------------- A. inventario
sep("A. INVENTARIO")
cond = pd.read_csv(ROOT / "conditions.csv")
dm = pd.read_csv(ROOT / "data" / "movies.csv")
tm = pd.read_csv(ROOT / "test" / "movies.csv")
print(f"condiciones: {len(cond)}")
print(cond.to_string(index=False))
print(f"\nvideos data: {len(dm)}  videos test: {len(tm)}")
print(f"tracks data total: {dm.n_tracks.sum():,}")
print("dt_s en test:", sorted(tm.dt_s.unique()))
print(
    f"label_fraction data: min {dm.label_fraction.min():.2f} "
    f"med {dm.label_fraction.median():.2f} max {dm.label_fraction.max():.2f}"
)
print(
    f"label_fraction test: min {tm.label_fraction.min():.2f} "
    f"med {tm.label_fraction.median():.2f} max {tm.label_fraction.max():.2f}"
)
print("\nvideos por condicion (data):")
print(
    dm.groupby("condition_id")
    .agg(n_movies=("movie_id", "count"), n_tracks=("n_tracks", "sum"))
    .to_string()
)

# ------------------------------------------------- B. estructura de tracks (ejemplo bonds)
sep("B. ESTRUCTURA DE TRACKS (examples_bonds)")
bdir = ROOT / "examples_bonds" / "tracks"
bmovies = pd.read_csv(ROOT / "examples_bonds" / "movies.csv")
print(bmovies.to_string(index=False))
for mid in bmovies.movie_id:
    df = pd.read_parquet(bdir / f"{mid}.parquet")
    tl = df.groupby("track_id").agg(
        n=("frame", "count"),
        t0=("frame", "min"),
        t1=("frame", "max"),
        kmin=("bonds", "min"),
        kmax=("bonds", "max"),
    )
    print(f"\n{mid}: {len(df):,} puntos, {df.track_id.nunique()} tracks")
    print(
        f"  duracion tracks: med {tl.n.median():.0f} frames, q25 {tl.n.quantile(0.25):.0f}, q75 {tl.n.quantile(0.75):.0f}"
    )
    print(f"  distribucion de bonds: {df.bonds.value_counts().sort_index().to_dict()}")
    print(
        f"  tracks que terminan en k=1 (salen): {(tl.kmin == 1).mean():.2f}; empiezan en k>1: {(tl.kmin > 1).mean():.2f}"
    )

# ------------------------------------------------- C. D(k): movilidad local vs numero de enlaces
sep("C. DIFUSION LOCAL VS NUMERO DE ENLACES (D(k))")


def local_D(df, lags=range(1, 8)):
    """Estimador de D por posicion: pendiente de MSD por el origen sobre ventana de lags."""
    out = []
    for tid, g in df.groupby("track_id", sort=False):
        g = g.sort_values("frame")
        xy = g[["x_um", "y_um"]].to_numpy()
        dt = g.t_s.iloc[1] - g.t_s.iloc[0] if len(g) > 1 else 1.0
        n = len(xy)
        num = np.zeros(n)
        den = 0.0
        for lag in lags:
            if n > lag:
                d2 = ((xy[lag:] - xy[:-lag]) ** 2).sum(axis=1)
                num[: n - lag] += lag * d2
                den += lag * lag
        D = num / (4 * dt * den) if den > 0 else np.full(n, np.nan)
        out.append(
            pd.DataFrame(
                {
                    "track_id": tid,
                    "frame": g.frame.to_numpy(),
                    "D_local": D,
                    "bonds": g.bonds.to_numpy(),
                }
            )
        )
    return pd.concat(out, ignore_index=True)


allD = []
for mid in bmovies.movie_id:
    df = pd.read_parquet(bdir / f"{mid}.parquet")
    d = local_D(df)
    allD.append(d)
    med = d.groupby("bonds").D_local.median()
    print(f"\n{mid}: D_local mediana por bonds:")
    print(med.to_string())
    # relacion con 1/k
    for k in sorted(med.index):
        print(
            f"  k={k}: D={med[k]:.3f}, D*k={med[k] * k:.3f}, D*k^2={med[k] * k * k:.3f}"
        )

alld = pd.concat(allD, ignore_index=True)
print("\nGLOBAL: D_local mediana por bonds (todos los movies de bonds):")
g = alld.groupby("bonds").D_local.median()
print(g.to_string())
print("D*k:", (g * g.index).to_string())
print("D*k^2:", (g * g.index**2).to_string())

# ------------------------------------------------- D. cinetica: ocupacion de estados y eventos
sep("D. CINETICA: ocupacion de bonds y tasas de evento (movies de bonds)")
for mid in bmovies.movie_id:
    df = pd.read_parquet(bdir / f"{mid}.parquet")
    # eventos: cambios de bonds entre posiciones consecutivas de un track
    df = df.sort_values(["track_id", "frame"])
    df["prev_k"] = df.groupby("track_id").bonds.shift()
    ev = df[df.prev_k.notna()]
    gain = (ev.bonds > ev.prev_k).sum()
    loss = (ev.bonds < ev.prev_k).sum()
    total_points = len(df)
    total_time = df.groupby("track_id").frame.apply(lambda s: s.max() - s.min()).sum()
    print(
        f"{mid}: puntos={total_points:,}, tiempo_total={total_time:.0f} frames, "
        f"ganancias={gain} ({gain / total_time:.4f}/frame), perdidas={loss} ({loss / total_time:.4f}/frame)"
    )
    occ = df.bonds.value_counts(normalize=True).sort_index()
    print("  ocupacion:", {int(k): round(v, 3) for k, v in occ.items()})

# ------------------------------------------------- E. ruido: condicion high vs standard
sep("E. RUIDO: movies con noise=high vs standard (data)")
noise_map = cond.set_index("condition_id").noise
dm["noise"] = dm.condition_id.map(noise_map)
sample = dm[dm.noise == "high"].movie_id.tolist()
print("movies high-noise:", sample)
if sample:
    mid = sample[0]
    df = pd.read_parquet(ROOT / "data" / "tracks" / f"{mid}.parquet")
    print(f"{mid}: {len(df):,} puntos, {df.track_id.nunique()} tracks")
    print(df.head(4).to_string())
