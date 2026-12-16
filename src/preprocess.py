"""Preprocesamiento v2: rasgos por posición a partir de los tracks crudos (reto 2.11).

Corrige 3 problemas medidos en los rasgos anteriores y agrega la escala por película:

1. Huecos de frames. El paso de la fila j a la j+1 de un track abarca
   s = frame[j+1] - frame[j] frames (s > 1 en 1 a 4 % de los pasos de los ejemplos).
   Toda estimación usa el tiempo real, así un hueco ya no infla la difusión local
   (antes: +7 a 19 % en esas posiciones).
2. Bordes del track. La difusión local es el estimador de máxima verosimilitud
   sobre los pasos de una ventana alrededor de cada posición,
       D_loc = sum(d2) / (4 dt sum(s)),
   recortada en los extremos del track (menos pasos, sin sesgo).
3. Escala por película. D_loc se divide por el ancla D_ini: el mismo estimador
   sobre los pasos de los primeros `ini_s` segundos de cada track (recién aterrizado,
   k ~ 1). Como D ~ 1/k, z = ln(D_loc / D_ini) ~ -ln k en todas las películas
   (sin escala, los niveles se corren unos 1,3 escalones entre películas).

Funciona sin la columna `bonds` (data/ y test/), toma dt de movies.csv y da a cada
posición su contexto en el track (tiempo desde el inicio, hasta el final, censura
por el final de la película). La estandarización (media y desviación) le toca a
cada fold de entrenamiento, no se hace aquí. `fit_levels` y `to_k` llevan un rasgo
logarítmico a la escala de enlaces con las medianas por k de películas etiquetadas.

Uso (desde la raíz del repo):
    uv run python -m src.preprocess
    uv run python -m src.preprocess --split data --movies DV6T6B JRFP8K
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

import numpy as np
import polars as pl

from .data import DataRepository, Movie, Split
from .interfaces import Preprocessor

BOND_MOVIES = ["8PXAOX", "BWPU3Z", "9HV39E"]  # examples_bonds, todas N = 6
HALF = 5  # pasos a cada lado de una posición (ventana de 2 * HALF pasos)
INI_S = 4.0  # segundos tras el aterrizaje que definen el ancla D_ini (k ~ 1)
FLOOR = 0.02  # piso de D_step / D_ini antes del log (d2 es exponencial)
END_MARGIN_S = 10.0  # un track que acaba así de cerca del final está censurado
LOG_STEP = 0.285  # escalón log medio entre niveles de enlace (unidad de dispersión)


@dataclass(frozen=True)
class MovieStats:
    """Cantidades por película calculadas por el preprocesamiento."""

    movie_id: str
    dt: float
    rows: int
    tracks: int
    gap_share: float  # fracción de pasos que saltan frames
    D_ini: float  # µm²/s, ancla de los primeros INI_S segundos de cada track
    n_ini: int  # pasos detrás de D_ini
    sigma2: float  # µm² por coordenada: menos la covarianza de pasos con rezago 1


def preprocess(
    df: pl.DataFrame,
    dt: float,
    n_frames: int,
    half: int = HALF,
    ini_s: float = INI_S,
) -> tuple[pl.DataFrame, MovieStats]:
    """Rasgos por posición de una película (la columna bonds es opcional).

    Devuelve una fila por posición, ordenada por track y frame, y las estadísticas.
    """
    df = df.sort(["track_id", "frame"])
    tid = df["track_id"].to_numpy()
    fr = df["frame"].to_numpy().astype(np.int64)
    x = df["x_um"].to_numpy().astype(np.float64)
    y = df["y_um"].to_numpy().astype(np.float64)
    n = len(df)

    # Filas [a, b) del track de cada fila.
    starts = np.flatnonzero(np.r_[True, tid[1:] != tid[:-1]])
    lengths = np.diff(np.r_[starts, n])
    a = np.repeat(starts, lengths)
    b = a + np.repeat(lengths, lengths)

    # El paso j va de la fila j a la j+1 y solo existe dentro de un track.
    inside = np.arange(n - 1) < b[:-1] - 1
    dx = np.diff(x)
    dy = np.diff(y)
    s = np.where(inside, np.diff(fr), 0)
    d2 = np.where(inside, dx**2 + dy**2, 0.0)

    # Difusión local: máxima verosimilitud sobre los pasos [i - half, i + half)
    # recortados al track (sumas acumuladas en vez de un bucle por posición).
    i = np.arange(n)
    lo = np.maximum(i - half, a)
    hi = np.minimum(i + half, b - 1)
    cd2 = np.r_[0.0, np.cumsum(d2)]
    cs = np.r_[0, np.cumsum(s)]
    span = cs[hi] - cs[lo]
    D_loc = np.full(n, np.nan)
    ok = span > 0
    D_loc[ok] = (cd2[hi] - cd2[lo])[ok] / (4 * dt * span[ok])

    # Paso saliente de cada posición (no hay en la última fila de un track).
    s_out = np.r_[s, 0]
    D_step = np.full(n, np.nan)
    has = s_out > 0
    D_step[has] = np.r_[d2, 0.0][has] / (4 * dt * s_out[has])

    # Ancla: pasos que empiezan a menos de ini_s segundos del inicio del track,
    # solo en tracks que aterrizan durante la película (no presentes en el frame 0).
    t_since = (fr - fr[a]) * dt
    ini = inside & (t_since[:-1] < ini_s) & (fr[a[:-1]] > 0)
    if s[ini].sum() == 0:
        raise ValueError("no hay pasos de aterrizaje para anclar D_ini")
    D_ini = float(d2[ini].sum() / (4 * dt * s[ini].sum()))

    # Ruido de localización: covarianza con rezago 1 de pasos de un frame.
    one = inside & (s == 1)
    pair = one[:-1] & one[1:]
    cov = (dx[:-1] * dx[1:] + dy[:-1] * dy[1:])[pair].mean() / 2 if pair.any() else 0

    last = fr[b - 1]
    keep = ["track_id", "frame", "t_s", "x_um", "y_um", "bonds"]
    out = df.select([c for c in keep if c in df.columns]).with_columns(
        pl.Series("s", s_out),
        pl.Series("D_step", D_step),
        pl.Series("D_loc", D_loc),
        pl.Series("z", np.log(D_loc / D_ini)),
        pl.Series("z_step", np.log(D_step / D_ini + FLOOR)),
        pl.Series("k_phys", D_ini / D_loc),
        pl.Series("t_since_start", t_since),
        pl.Series("t_to_end", (last - fr) * dt),
        pl.Series("censored", (n_frames - 1 - last) * dt <= END_MARGIN_S),
    )
    stats = MovieStats(
        movie_id=str(df["movie_id"][0]) if "movie_id" in df.columns else "",
        dt=dt,
        rows=n,
        tracks=len(starts),
        gap_share=float((s > 1).sum() / max(int(inside.sum()), 1)),
        D_ini=D_ini,
        n_ini=int(ini.sum()),
        sigma2=float(-cov),
    )
    return out, stats


class DiffusionPreprocessor(Preprocessor):
    """Preprocesamiento v2 como implementación del contrato `Preprocessor`."""

    def __init__(self, half: int = HALF, ini_s: float = INI_S) -> None:
        self.half = half
        self.ini_s = ini_s

    def transform_with_stats(self, movie: Movie) -> tuple[pl.DataFrame, MovieStats]:
        m = movie.meta
        return preprocess(movie.tracks, m.dt_s, m.n_frames, self.half, self.ini_s)

    def transform(self, movie: Movie) -> pl.DataFrame:
        return self.transform_with_stats(movie)[0]


def fit_levels(values: np.ndarray, bonds: np.ndarray, n_classes: int = 6) -> np.ndarray:
    """Mediana de un rasgo logarítmico en cada k real (k = 1..n_classes).

    Forzada a no crecer con k: el rasgo baja al aumentar los enlaces.
    """
    lev = [np.nanmedian(values[bonds == k]) for k in range(1, n_classes + 1)]
    return np.minimum.accumulate(np.array(lev))


def to_k(values: np.ndarray, levels: np.ndarray) -> np.ndarray:
    """Escala continua de enlaces por interpolación lineal entre los niveles de k.

    Valores sobre el nivel de k = 1 van a 1 y bajo el nivel de k = n van a n.
    """
    ks = np.arange(1, len(levels) + 1, dtype=np.float64)
    return np.interp(values, levels[::-1], ks[::-1])


def bonds_report(repo: DataRepository, prep: DiffusionPreprocessor) -> None:
    """Sin escala (ln D_loc) contra v2 (z) en los ejemplos de bonds, sin entrenar.

    Dispersión de niveles: rango entre películas de la mediana del rasgo en cada k,
    en unidades de LOG_STEP. LOOV: niveles por k ajustados con 2 películas y la
    tercera predicha redondeando to_k (regla simple, en escala log).
    """
    feats = {m: prep.transform(repo.load(m, "examples_bonds")) for m in BOND_MOVIES}

    def get(m: str, name: str) -> np.ndarray:
        col = "D_loc" if name == "sin escala" else "z"
        v = feats[m][col].to_numpy()
        return np.log(v) if col == "D_loc" else v

    def bonds(m: str) -> np.ndarray:
        return feats[m]["bonds"].to_numpy()

    print("\nsin escala = ln D_loc, v2 = z = ln(D_loc / D_ini)")
    print("rasgo      | dispersión (escalones) | LOOV exact | LOOV MAE | por película")
    for name in ("sin escala", "v2"):
        lev = np.array([fit_levels(get(m, name), bonds(m)) for m in BOND_MOVIES])
        spread = (lev.max(axis=0) - lev.min(axis=0)).mean() / LOG_STEP
        exact, mae = [], []
        for held in BOND_MOVIES:
            train = [m for m in BOND_MOVIES if m != held]
            levels = fit_levels(
                np.concatenate([get(m, name) for m in train]),
                np.concatenate([bonds(m) for m in train]),
            )
            pred = np.rint(to_k(get(held, name), levels))
            d = np.abs(np.where(np.isnan(pred), 1, pred) - bonds(held))
            exact.append(float((d == 0).mean()))
            mae.append(float(d.mean()))
        per = " ".join(f"{m}={e:.3f}" for m, e in zip(BOND_MOVIES, exact))
        print(
            f"{name:10s} | {spread:22.2f} | {np.mean(exact):10.3f} | "
            f"{np.mean(mae):8.3f} | {per}"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description="Preprocesamiento v2 (reto 2.11)")
    ap.add_argument("--split", default="examples_bonds")
    ap.add_argument("--movies", nargs="*", default=None)
    args = ap.parse_args()
    split: Split = args.split
    repo = DataRepository()
    prep = DiffusionPreprocessor()
    movies = args.movies or (BOND_MOVIES if split == "examples_bonds" else [])
    if not movies:
        ap.error("--movies es obligatorio para este split")

    for m in movies:
        f, st = prep.transform_with_stats(repo.load(m, split))
        sigma_nm = np.sqrt(max(st.sigma2, 0.0)) * 1000
        print(
            f"{m}: dt={st.dt:g} s, {st.rows} filas, {st.tracks} tracks, "
            f"huecos {st.gap_share:.1%} de los pasos, D_ini={st.D_ini:.3f} µm²/s "
            f"({st.n_ini} pasos), sigma~{sigma_nm:.0f} nm"
        )
        if "bonds" in f.columns:
            med = f.group_by("bonds").agg(pl.col("k_phys").median()).sort("bonds")
            print(
                "  mediana D_ini/D_loc por k real:",
                dict(zip(med["bonds"].to_list(), med["k_phys"].round(2).to_list())),
            )
    if split == "examples_bonds":
        bonds_report(repo, prep)


if __name__ == "__main__":
    main()
