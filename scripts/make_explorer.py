"""Interactive explorer (plan item S2): one HTML page with real tracks and their bond posterior.

    scripts/py scripts/make_explorer.py [--offline] [--out docs/explorer.html]

For a few movies (the three bond examples, with truth, and movies of contrasting settings, with
none) and six tracks each, the page shows the path coloured by the decoded bond count, the full
posterior P(k | track) at every position, the step lengths, the movie's LPS clock c(t) and its
submitted parameters with their 90 % intervals. A slider and a play button move along the track.

Nothing is fitted here: the posterior is recomputed from the stored fits
(data/processed/fits/v4, the fits behind the submitted bonds) with bondkin.fit.posterior_movie
and checked against the stored decode (posteriors/v4); c(t) comes from the stored depletion
profiles (bondkin.viz.clock_curves) and the parameters from results/tables/kinetics_v5.csv.

Tracks: 80–450 positions, the six with the widest range of decoded k (ties: longer first). They
are illustrations, not a random sample; the page says so and gives the share exact per track and
per movie. The page loads plotly.js from its CDN (pinned to the version bundled with the
installed plotly package); ``--offline`` embeds the library instead (about 5 MB, for use without
a network). Deterministic (no random numbers).

Colours: the path uses the bond scale of the figures (``viz.bond_colors``, reversed viridis: light
green for k = 1, dark purple for the top of the scale; F3 and its animation use the same). The
scale runs from k = 1 to the largest k decoded anywhere in the movie (``viz.bond_scale_top``: at
least 6, so N for every N = 6 movie); in the N = 18 movies no position is decoded above k ≈ 10.
The same k keeps the same colour in every track of a movie; the legend says where the scale stops.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import bondkin
from bondkin import viz
from bondkin.fit import posterior_movie
from bondkin.prep import prepare_movie
from run_decode import load_fit

FIT_VERSION = "v4"
TEMPLATE = Path(__file__).with_name("explorer_template.html")
N_TRACKS, MIN_POS, MAX_POS = 6, 80, 450
UNITS = {"kon": "1/s", "koff": "1/s", "kdig": "1/s", "D_anchor": "µm²/s"}


def choose_movies(kin: pd.DataFrame) -> list[tuple[str, str]]:
    """The bond examples, then one movie per contrasting setting (first by movie id)."""
    data = bondkin.load_movies("data")
    first = lambda cid: sorted(data[data.condition_id == cid].movie_id)[0]  # noqa: E731
    test18 = sorted(kin[(kin.set == "test") & (kin.n_binders == 18)].movie_id)[0]
    return [("examples_bonds", "9HV39E"), ("examples_bonds", "8PXAOX"),
            ("examples_bonds", "BWPU3Z"), ("data", first("C13")), ("data", first("C01")),
            ("data", first("C10")), ("data", first("C11")), ("test", test18)]


def movie_payload(set_name: str, movie_id: str, kin: pd.DataFrame, cond: pd.DataFrame) -> dict:
    st = prepare_movie(set_name, movie_id)
    fit, _ = load_fit(FIT_VERSION, set_name, movie_id)
    gamma = posterior_movie(st, fit)
    n_sites = fit.n_sites
    k_mode = gamma.argmax(1) + 1
    p_mode = gamma.max(1)
    k_mean = gamma @ np.arange(1, n_sites + 1)
    stored = pd.read_parquet(bondkin.PROCESSED_DIR / "posteriors" / FIT_VERSION / set_name /
                             f"{movie_id}.parquet")
    same = float((stored.k_mode.to_numpy() == k_mode).mean())
    if same < 0.999:
        raise RuntimeError(f"{movie_id}: recomputed decode differs from the stored one ({same})")

    span = np.array([np.ptp(k_mode[st.track_slice(j)]) for j in range(st.n_tracks)])
    cand = np.flatnonzero((st.n_pos >= MIN_POS) & (st.n_pos <= MAX_POS))
    order = cand[np.lexsort((-st.n_pos[cand], -span[cand]))][:N_TRACKS]
    tracks = []
    for j in sorted(order, key=lambda j: st.track_ids[j]):
        sl = st.track_slice(j)
        t = (st.frame[sl] - st.frame[sl][0]) * st.dt_s
        x, y = st.x_um[sl], st.y_um[sl]
        step = np.r_[np.nan, np.hypot(np.diff(x), np.diff(y))]
        truth = None if st.bonds is None else st.bonds[sl]
        k_top = int(min(n_sites, max(k_mode[sl].max(), 0 if truth is None else truth.max()) + 1))
        tr = {"label": f"track {st.track_ids[j]} ({st.n_pos[j]} positions, "
                       f"decoded k {k_mode[sl].min()}–{k_mode[sl].max()})",
              "t0": round(float(st.frame[sl][0] * st.dt_s), 2),
              "t": np.round(t, 2).tolist(), "x": np.round(x, 3).tolist(),
              "y": np.round(y, 3).tolist(),
              "step": [None if np.isnan(v) else round(float(v), 3) for v in step],
              "k": k_mode[sl].tolist(), "p": np.round(p_mode[sl], 3).tolist(),
              "kmean": np.round(k_mean[sl], 3).tolist(),
              "P": np.round(gamma[sl, :k_top].T, 3).tolist(),
              "truth": None if truth is None else truth.tolist()}
        if truth is not None:
            tr["share_exact"] = round(float((k_mode[sl] == truth).mean()), 3)
        tracks.append(tr)

    row = kin[(kin.set == set_name) & (kin.movie_id == movie_id)].iloc[0]
    cls = str(row["class"])
    setting = viz.setting_label(cond.loc[cls])
    known_class = set_name != "test"
    class_label = (f"{cls}: {setting}" if known_class
                   else f"test movie, most probable class {cls}: {setting}")
    cv = viz.clock_curves(set_name, movie_id, n_points=61)
    b, lo, hi = cv["bind_c"]
    facts = (f"{st.n_tracks} tracks, {st.n_positions:,} positions, frame interval "
             f"{st.dt_s:g} s. N = {n_sites} "
             + ("(given by the condition)" if known_class else "(inferred from the motion)")
             + f". LPS left at the movie end: c(T) = {b:.2f} [{lo:.2f}, {hi:.2f}].")
    note = ("No truth exists for this movie: the bond counts are model-based estimates."
            if st.bonds is None else
            f"Bond example: share of positions decoded exactly on the whole movie "
            f"{float((k_mode == st.bonds).mean()):.3f} (partly in-sample: δ and the "
            f"particle-scale spread were measured on the bond examples).")
    if float(row["kdig"]) <= 0:
        note += " kdig is answered exactly 0: its class shows no cleavage."
    answers = [{"name": p, "unit": UNITS[p], "value": float(row[p]),
                "lo": None if pd.isna(row[f"{p}_lo90"]) else float(row[f"{p}_lo90"]),
                "hi": None if pd.isna(row[f"{p}_hi90"]) else float(row[f"{p}_hi90"])}
               for p in ("kon", "koff", "kdig", "D_anchor")]
    truth_tag = "truth known" if st.bonds is not None else "no truth"
    print(f"{set_name}/{movie_id}: {len(tracks)} tracks, N = {n_sites}, decode = stored in "
          f"{same:.4%} of positions")
    return {"id": movie_id, "label": f"{movie_id}: {setting} ({cls}, {truth_tag})",
            "class_label": class_label, "n_sites": n_sites, "facts": facts, "note": note,
            "colors": viz.bond_colors(viz.bond_scale_top(n_sites, k_mode.max())),
            "answers": answers,
            "clock": {"t": np.round(cv["t_s"], 1).tolist(), "c": np.round(cv["bind"], 4).tolist(),
                      "lo": np.round(cv["bind_lo"], 4).tolist(),
                      "hi": np.round(cv["bind_hi"], 4).tolist()},
            "tracks": tracks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="docs/explorer.html", help="path relative to the repository")
    ap.add_argument("--offline", action="store_true",
                    help="embed plotly.js instead of loading it from the CDN")
    args = ap.parse_args(argv)
    import plotly.offline as po

    kin = pd.read_csv(viz.TABLES / "kinetics_v5.csv")
    cond = bondkin.load_conditions()
    payload = {"movies": [movie_payload(s, m, kin, cond) for s, m in choose_movies(kin)]}
    lib = (f"<script>{po.get_plotlyjs()}</script>" if args.offline else
           f'<script src="https://cdn.plot.ly/plotly-{po.get_plotlyjs_version()}.min.js" '
           f'charset="utf-8"></script>')
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    html = TEMPLATE.read_text()
    for mark in ("<!--__PLOTLY__-->", "/*__DATA__*/null"):
        if html.count(mark) != 1:
            raise RuntimeError(f"template marker {mark!r} not found exactly once")
    html = html.replace("<!--__PLOTLY__-->", lib).replace("/*__DATA__*/null", data)
    out = bondkin.REPO_ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"wrote {args.out} ({out.stat().st_size / 1e6:.2f} MB, "
          f"{len(payload['movies'])} movies, "
          f"{sum(len(m['tracks']) for m in payload['movies'])} tracks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
