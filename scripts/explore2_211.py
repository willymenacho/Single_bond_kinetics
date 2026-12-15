"""Exploracion 2 del dataset 2.11: reconstruccion visual de los 'movies' + dinamica temporal.

Los 'videos' del reto NO son archivos de video: son movies simulados grabados como
trayectorias (parquet). Aqui los reconstruimos como imagenes (snapshots) y animaciones (GIF),
y exploramos la dinamica temporal, duraciones de tracks y estadisticas por condicion/test.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.animation import FuncAnimation, PillowWriter

ROOT = (
    Path(__file__).parent.parent
    / "data"
    / "Phage_tracking_kinetics_hackaton"
    / "public"
)
FIGS = Path(__file__).parent.parent / "figures" / "2.11"
OUT = Path(__file__).parent.parent / "outputs"
FIGS.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
sep = lambda t: print(f"\n{'=' * 70}\n{t}\n{'=' * 70}")

# Movies de ejemplo con verdad de bonds (los mas ricos para "ver")
BOND_MOVIES = ["8PXAOX", "BWPU3Z", "9HV39E"]
# Movie de data (sin bonds), ruido alto, para ver una grabacion "cruda"
DATA_MOVIE = "3TWR9A"


def load(mid: str, folder: str = "data") -> pd.DataFrame:
    return pd.read_parquet(ROOT / folder / "tracks" / f"{mid}.parquet")


def load_bond(mid: str) -> pd.DataFrame:
    return pd.read_parquet(ROOT / "examples_bonds" / "tracks" / f"{mid}.parquet")


# ------------------------------------------------- A. SNAPSHOTS (ver el movie como imagenes)
sep("A. SNAPSHOTS DE MOVIES (campo 100x100 um en varios tiempos)")


def snapshots(
    df: pd.DataFrame,
    mid: str,
    has_bonds: bool,
):
    df = df.sort_values(["track_id", "frame"])
    fmin, fmax = int(df.frame.min()), int(df.frame.max())
    vmax = int(df.bonds.max()) if has_bonds and "bonds" in df.columns else 18
    targets = [
        round(fmin + (fmax - fmin) * i / 6) for i in range(7)
    ]  # 7 tiempos reales del movie
    fig, axes = plt.subplots(2, 4, figsize=(16, 8))
    axes = axes.ravel()
    for ax, t in zip(axes, targets):
        snap = df[df.frame == t]
        if has_bonds and "bonds" in snap.columns and len(snap):
            sc = ax.scatter(
                snap.x_um,
                snap.y_um,
                c=snap.bonds,
                cmap="viridis",
                s=18,
                vmin=1,
                vmax=vmax,
            )
        elif len(snap):
            sc = ax.scatter(
                snap.x_um,
                snap.y_um,
                c=snap.track_id.astype(int) % 20,
                cmap="tab20",
                s=18,
            )
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_title(f"frame={t}  ({len(snap)} particulas)")
        ax.set_aspect("equal")
    axes[-1].axis("off")
    fig.colorbar(
        sc, ax=axes, label="bonds (k)" if has_bonds else "track_id", shrink=0.8
    )
    fig.suptitle(f"Movie {mid} — reconstruccion (campo 100x100 um)")
    fig.subplots_adjust(right=0.9)
    fig.savefig(FIGS / f"movie_snapshots_{mid}.png", dpi=110)
    plt.close(fig)
    print(
        f"{mid}: snapshots guardados ({len(df):,} puntos, {df.track_id.nunique()} tracks, frames {fmin}-{fmax})"
    )


for mid in BOND_MOVIES:
    snapshots(load_bond(mid), mid, has_bonds=True)
snapshots(load(DATA_MOVIE), DATA_MOVIE, has_bonds=False)


# ------------------------------------------------- B. GIF animado (el "video" reconstruido)
sep("B. GIF ANIMADO (particles apareciendo, moviendose y desapareciendo)")


def make_gif(
    df: pd.DataFrame, mid: str, has_bonds: bool, step=10, max_tracks=250, fps=12
):
    df = df.sort_values(["track_id", "frame"])
    tids = df.track_id.unique()
    if len(tids) > max_tracks:
        tids = np.random.default_rng(0).choice(tids, max_tracks, replace=False)
    df = df[df.track_id.isin(tids)]
    frames = np.arange(df.frame.min(), df.frame.max() + 1, step)
    kmax = int(df.bonds.max()) if has_bonds and "bonds" in df.columns else 18
    # indexar por frame para dibujo rapido
    by_frame = {f: g for f, g in df.groupby("frame")}

    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_aspect("equal")
    scat = ax.scatter([], [], s=16, cmap="viridis" if has_bonds else "tab20")
    title = ax.set_title("")

    def update(i):
        f = frames[i]
        g = by_frame.get(f, by_frame.get(min(by_frame, key=lambda x: abs(x - f))))
        if g is None or len(g) == 0:
            scat.set_offsets(np.empty((0, 2)))
            return (scat,)
        if has_bonds:
            scat.set_array(g.bonds.to_numpy())
            scat.set_clim(1, kmax)
        else:
            scat.set_array((g.track_id.astype(int) % 20).to_numpy())
            scat.set_clim(0, 20)
        scat.set_offsets(g[["x_um", "y_um"]].to_numpy())
        title.set_text(f"t={f}  ({len(g)} particulas)")
        return (scat, title)

    anim = FuncAnimation(fig, update, frames=len(frames), blit=False)
    out = FIGS / f"movie_{mid}.gif"
    anim.save(out, writer=PillowWriter(fps=fps))
    plt.close(fig)
    print(f"{mid}: GIF guardado -> {out} ({len(frames)} frames, fps={fps})")


for mid in BOND_MOVIES:
    make_gif(load_bond(mid), mid, has_bonds=True)
make_gif(load(DATA_MOVIE), DATA_MOVIE, has_bonds=False)


# ------------------------------------------------- C. SPAGHETTI de tracks (todas las trayectorias)
sep("C. SPAGHETTI DE TRAYECTORIAS (todas las rutas superpuestas)")


def spaghetti(mid: str, has_bonds: bool):
    df = load_bond(mid) if has_bonds else load(mid)
    df = df.sort_values(["track_id", "frame"])
    fig, ax = plt.subplots(figsize=(7, 7))
    for tid, g in df.groupby("track_id"):
        c = g.bonds.mean() if has_bonds else g.frame.mean()
        ax.plot(
            g.x_um,
            g.y_um,
            lw=0.4,
            color=plt.cm.viridis((c - 1) / 17)
            if has_bonds
            else plt.cm.plasma(g.frame.mean() / 3600),
        )
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_aspect("equal")
    ax.set_title(
        f"Movie {mid}: todas las trayectorias (color = bonds medios / tiempo medio)"
    )
    fig.savefig(FIGS / f"movie_spaghetti_{mid}.png", dpi=110)
    plt.close(fig)
    print(f"{mid}: spaghetti guardado")


for mid in BOND_MOVIES:
    spaghetti(mid, has_bonds=True)


# ------------------------------------------------- D. DINAMICA TEMPORAL (cuantas particulas hay en cada tiempo)
sep("D. DINAMICA TEMPORAL: aterrizajes, salidas y particulas vivas en el tiempo")


def temporal(df: pd.DataFrame, mid: str, has_bonds: bool, bins=24):
    df = df.sort_values(["track_id", "frame"])
    t0 = df.frame.min()
    t1 = df.frame.max()
    edges = np.linspace(t0, t1 + 1, bins + 1)
    # cada track: frame de inicio y fin
    tl = df.groupby("track_id").frame.agg(["min", "max"])
    landings = np.histogram(tl["min"], bins=edges)[0]
    departures = np.histogram(tl["max"], bins=edges)[0]
    centers = (edges[:-1] + edges[1:]) / 2
    alive = np.array([((tl["min"] <= c) & (tl["max"] >= c)).sum() for c in centers])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(
        centers,
        landings,
        width=(edges[1] - edges[0]) * 0.9,
        alpha=0.6,
        label="aterrizajes (tracks nuevos)",
    )
    ax.bar(
        centers,
        departures,
        width=(edges[1] - edges[0]) * 0.9,
        alpha=0.6,
        label="salidas (tracks terminan)",
    )
    ax.plot(centers, alive, "k-", lw=2, label="particulas vivas")
    ax.set_xlabel("frame (tiempo)")
    ax.set_ylabel("numero de tracks")
    ax.set_title(f"Movie {mid}: dinamica de poblacion")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGS / f"movie_temporal_{mid}.png", dpi=110)
    plt.close(fig)
    print(
        f"{mid}: temporal guardado. landings totales={landings.sum()}, departures={departures.sum()}, "
        f"vivas max={alive.max()}, vivas final={alive[-1]}"
    )
    return centers, landings, departures, alive


for mid in BOND_MOVIES:
    temporal(load_bond(mid), mid, has_bonds=True)
temporal(load(DATA_MOVIE), DATA_MOVIE, has_bonds=False)


# ------------------------------------------------- E. Duracion de tracks (cuanto vive una particula)
sep("E. DURACION DE TRACKS (frames vividos) por movie")


def track_life(df: pd.DataFrame, mid: str):
    tl = df.groupby("track_id").frame.agg(["min", "max", "count"])
    life = tl["max"] - tl["min"] + 1
    print(
        f"{mid}: n_tracks={len(tl)}, vida mediana={life.median():.0f} frames, "
        f"q25={life.quantile(0.25):.0f}, q75={life.quantile(0.75):.0f}, max={life.max()}"
    )
    return life


for mid in BOND_MOVIES:
    track_life(load_bond(mid), mid)
track_life(load(DATA_MOVIE), DATA_MOVIE)


# ------------------------------------------------- F. Ocupacion de bonds en el tiempo (examples_bonds)
sep(
    "F. EVOLUCION DE LA OCUPACION DE BONDS (fraccion de particulas en cada k, por tiempo)"
)


def bonds_over_time(mid: str, bins=12):
    df = load_bond(mid).sort_values(["track_id", "frame"])
    t0, t1 = df.frame.min(), df.frame.max()
    edges = np.linspace(t0, t1 + 1, bins + 1)
    centers = (edges[:-1] + edges[1:]) / 2
    kmax = int(df.bonds.max())
    occ = []
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        w = df[(df.frame >= lo) & (df.frame < hi)]
        if len(w) == 0:
            occ.append(np.zeros(kmax + 1))
            continue
        vc = w.bonds.value_counts(normalize=True)
        row = np.zeros(kmax + 1)
        for k, v in vc.items():
            row[int(k)] = v
        occ.append(row)
    occ = np.array(occ)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ks = np.arange(kmax + 1)
    bottom = np.zeros(bins)
    for k in ks[1:]:
        ax.bar(
            centers,
            occ[:, k],
            bottom=bottom,
            width=(edges[1] - edges[0]) * 0.9,
            label=f"k={k}",
        )
        bottom += occ[:, k]
    ax.set_xlabel("frame (tiempo)")
    ax.set_ylabel("fraccion de posiciones")
    ax.set_title(f"Movie {mid}: ocupacion de bonds en el tiempo")
    ax.legend(ncol=6, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGS / f"movie_bonds_over_time_{mid}.png", dpi=110)
    plt.close(fig)
    print(f"{mid}: ocupacion-vs-tiempo guardada")


for mid in BOND_MOVIES:
    bonds_over_time(mid)


# ------------------------------------------------- G. Estadisticas por condicion (1 movie por condicion)
sep("G. POR CONDICION: tracks, vida media y MSD de desplazamiento")

cond = pd.read_csv(ROOT / "conditions.csv").drop(
    columns=["dt_s"]
)  # dt_s ya viene de movies.csv
dm = pd.read_csv(ROOT / "data" / "movies.csv")
dm = dm.merge(cond, on="condition_id")


def msd(df: pd.DataFrame, lags=(1, 2, 4, 8)):
    """MSD global promedio sobre lags (um2/s)."""
    dt = df.t_s.iloc[1] - df.t_s.iloc[0] if len(df) > 1 else 1.0
    vals = []
    for tid, g in df.groupby("track_id"):
        g = g.sort_values("frame")
        xy = g[["x_um", "y_um"]].to_numpy()
        n = len(xy)
        for lag in lags:
            if n > lag:
                d2 = ((xy[lag:] - xy[:-lag]) ** 2).sum(axis=1)
                vals.append((lag, d2))
    if not vals:
        return np.nan
    num = sum(lag * d2.sum() for lag, d2 in vals)
    den = sum(lag * lag * len(d2) for lag, d2 in vals)
    return num / (4 * dt * den) if den else np.nan


rows = []
for cid, grp in dm.groupby("condition_id"):
    mid = grp.movie_id.iloc[0]  # 1 movie representativo por condicion
    df = load(mid)
    tl = df.groupby("track_id").frame.agg(["min", "max", "count"])
    life = tl["max"] - tl["min"] + 1
    rows.append(
        {
            "condition_id": cid,
            "particle": grp.particle.iloc[0],
            "N": grp.max_multivalency.iloc[0],
            "noise": grp.noise.iloc[0],
            "dt_s": grp.dt_s.iloc[0],
            "movie": mid,
            "n_tracks": len(tl),
            "life_med": life.median(),
            "MSD_um2s": msd(df),
        }
    )
percond = pd.DataFrame(rows)
print(percond.to_string(index=False))
percond.to_csv(OUT / "explore2_per_condition.csv", index=False)


# ------------------------------------------------- H. Caracterizacion del test
sep("H. TEST: que se conoce y que se puede inferir")

tm = pd.read_csv(ROOT / "test" / "movies.csv")
print(f"videos test: {len(tm)}")
print("dt_s en test:", tm.dt_s.value_counts().to_dict())
print(
    f"label_fraction: min {tm.label_fraction.min():.3f} "
    f"med {tm.label_fraction.median():.3f} max {tm.label_fraction.max():.3f}"
)
print(
    f"n_tracks: min {tm.n_tracks.min():d} med {tm.n_tracks.median():.0f} "
    f"max {tm.n_tracks.max():d}"
)
print("n_frames:", tm.n_frames.value_counts().to_dict())
# el test no trae condition_id ni particle ni N: hay que inferirlos
print("columnas test:", list(tm.columns))

print("\nListo. Figuras en:", FIGS)
