"""WP5: LPS-depletion profiles of every movie (bondkin.depletion) -> data/processed/profiles/.

    scripts/py scripts/run_profiles.py --fit-version v2 --jobs 20
    scripts/py scripts/run_profiles.py --fit-version v2 --sets examples_kinetics

Per movie, from its κ = 0 fit (data/processed/fits/<fit-version>/) and decoding
(data/processed/posteriors/<fit-version>/): the bond load A(t) from the posterior mean k
(label-fraction corrected), then the binding-clock profile over c_end = c(T) (kon, kloss and the
per-track scales re-fitted at every value, each track's binding and loss multipliers integrated;
model in bondkin.depletion; dt = 0.2 s movies thinned to one position per second for this
clock, ``--thin-to-s``) and the landing-clock profile on the same grid. N, δ, σ², p_gap are those of
the fit (test movies: the provisional N of the fit run, flagged). Writes
<set>/<movie_id>.csv (the profile) and <movie_id>.json (summary: peak, 95 % interval and
drop at c_end = 1 of each clock). Resumable unless --force. Deterministic.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from threadpoolctl import threadpool_limits

import bondkin
from bondkin.constants import load_constants
from bondkin.depletion import C_END_GRID, STOP_DROP, profile_movie, read_profile
from bondkin.prep import prepare_movie, thin_steps
from bondkin.provenance import code_version, now_utc


class _FitView:
    """The attributes of fit.MovieFit that profile_movie needs, from a stored fit summary."""

    def __init__(self, d: dict):
        for k in ("n_sites", "delta", "sigma2_um2", "p_gap", "tau_D", "kon_per_s",
                  "kloss_per_s", "D_anchor_um2_s"):
            setattr(self, k, d[k])


def run_movie(fit_version: str, out_version: str, set_name: str, movie_id: str, consts: dict,
              force: bool, thin_to_s: float, nodes: dict) -> dict:
    out = bondkin.PROCESSED_DIR / "profiles" / out_version / set_name
    js = out / f"{movie_id}.json"
    if js.exists() and not force:
        return {"set": set_name, "movie_id": movie_id, "status": "skipped"}
    with threadpool_limits(1):
        t0 = time.perf_counter()
        st = prepare_movie(set_name, movie_id)
        fd = bondkin.PROCESSED_DIR / "fits" / fit_version / set_name
        f = json.loads((fd / f"{movie_id}.json").read_text())
        tr = pd.read_parquet(fd / f"{movie_id}_tracks.parquet").set_index("track_id"
                                                                           ).loc[st.track_ids]
        post = pd.read_parquet(bondkin.PROCESSED_DIR / "posteriors" / fit_version / set_name /
                               f"{movie_id}.parquet")
        km = pd.DataFrame({"track_id": st.track_id, "frame": st.frame}).merge(
            post[["track_id", "frame", "k_mean"]], on=["track_id", "frame"], how="left"
        ).k_mean.to_numpy()
        if np.isnan(km).any():
            raise ValueError(f"{movie_id}: posterior does not cover every position")
        factor = max(1, int(round(thin_to_s / st.dt_s))) if thin_to_s > 0 else 1
        kw = dict(nodes)
        lref = float(kw.pop("held_lref", 0.0))
        if lref > 0:   # 07 § 6.5 variant: L0 = L_ref·rel_lps_conc of the movie
            mv = bondkin.load_movies(set_name).set_index("movie_id")
            kw["held_L0"] = lref * float(mv.loc[movie_id, "rel_lps_conc"])
        # live progress, one line per alternation: results/logs/profiles/<version>/<movie>.log
        logdir = bondkin.REPO_ROOT / "results" / "logs" / "profiles" / out_version
        logdir.mkdir(parents=True, exist_ok=True)
        with open(logdir / f"{movie_id}.log", "w") as lf, contextlib.redirect_stdout(lf):
            print(f"{now_utc()} {set_name}/{movie_id}: {st.n_tracks} tracks, N = "
                  f"{f['n_sites']}, dt = {st.dt_s} s, thinned ×{factor}", flush=True)
            pr, load = profile_movie(st, _FitView(f), tr.x_hat.to_numpy(), tr.x_sd.to_numpy(),
                                     km, C_END_GRID, steps_fit=thin_steps(st, factor),
                                     tau_on=consts["rate_spread"]["tau_on"],
                                     tau_loss=consts["rate_spread"]["tau_loss"],
                                     stop_drop=STOP_DROP, verbose=True, **kw)
            print(f"{now_utc()} done in {time.perf_counter() - t0:.0f} s", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    pr.to_csv(out / f"{movie_id}.csv", index=False, float_format="%.12g")
    rb = read_profile(pr.c_end, pr.ll_bind)
    rl = read_profile(pr.c_end, pr.ll_land)
    rs = read_profile(pr.c_end, pr.ll_bind + pr.ll_land)
    summary = {"set": set_name, "movie_id": movie_id, "fit_version": fit_version,
               "n_sites": f["n_sites"], "n_sites_source": f.get("n_sites_source"),
               "A_total_bond_s": load.A_total, "B_all_end": float(load.B_all[-60:].mean()),
               "label_fraction": st.label_fraction,
               **{f"bind_{k}": v for k, v in rb.items()},
               "bind_drift_beta": float(pr.drift_beta.iloc[int(np.argmax(pr.ll_bind.to_numpy()))])
               if "drift_beta" in pr else 0.0,
               **{f"land_{k}": v for k, v in rl.items()},
               **{f"sum_{k}": v for k, v in rs.items()},
               "n_grid": int(len(pr)), "thin_factor": factor, **nodes, "code": code_version(), "created_utc": now_utc(),
               "seconds": time.perf_counter() - t0}
    js.write_text(json.dumps(summary, indent=1))
    with open(bondkin.REPO_ROOT / "results" / "logs" / "profiles" / out_version /
              "_finished.txt", "a") as fh:
        fh.write(f"{now_utc()} {set_name}/{movie_id} c(T) = {rb['c_hat']:.3f} "
                 f"[{rb['c_lo']:.3f}, {rb['c_hi']:.3f}] in {summary['seconds']:.0f} s\n")
    return {**summary, "status": "done"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fit-version", default="v2")
    ap.add_argument("--out-version", default=None, help="default: the fit version")
    ap.add_argument("--sets", nargs="+", default=list(bondkin.SETS), choices=bondkin.SETS)
    ap.add_argument("--movies", nargs="*", help="restrict to these movie ids")
    ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reverse", action="store_true", help="cheapest movies first")
    ap.add_argument("--thin-to-s", type=float, default=1.0,
                    help="binding clock on every round(this/dt)-th frame (0: no thinning)")
    ap.add_argument("--u-nodes", type=int, default=3)
    ap.add_argument("--v-nodes", type=int, default=3)
    ap.add_argument("--x-nodes", type=int, default=1)
    ap.add_argument("--held-lref", type=float, default=0.0,
                    help="07 § 6.5 variant: LPS held by bonds unavailable, with this L_ref (bonds)")
    ap.add_argument("--drift", action="store_true",
                    help="re-fit a mobility drift β with the rates at every c_end")
    args = ap.parse_args(argv)
    nodes = {"u_nodes": args.u_nodes, "v_nodes": args.v_nodes, "nodes": args.x_nodes,
             "drift": args.drift}
    if args.held_lref > 0:
        nodes["held_lref"] = args.held_lref
    consts = load_constants()
    out_version = args.out_version or args.fit_version
    jobs = []
    for s in args.sets:
        mv = bondkin.load_movies(s)
        for _, r in mv.iterrows():
            if not args.movies or r.movie_id in args.movies:
                # cost ∝ N² × thinned positions: N = 18 first, for load balance
                n = float(r.get("max_multivalency", 6) or 6)
                n = 6.0 if np.isnan(n) else n
                jobs.append((s, r.movie_id, n**2 * min(float(r.n_frames), 3600.0)
                             * float(r.n_tracks) / max(float(r.label_fraction), 1e-3) ** 0))
    jobs.sort(key=lambda j: -j[2])
    if args.reverse:   # a second process can work the queue from the cheap end
        jobs = jobs[::-1]
    print(f"{now_utc()} profiles {out_version} (fits {args.fit_version}): {len(jobs)} movies, "
          f"{args.jobs} workers, code {code_version()}", flush=True)
    t0 = time.perf_counter()
    rows = Parallel(n_jobs=args.jobs, verbose=5)(
        delayed(run_movie)(args.fit_version, out_version, s, m, consts, args.force,
                           args.thin_to_s, nodes)
        for s, m, _ in jobs)
    df = pd.DataFrame(rows)
    print(f"done in {time.perf_counter() - t0:.0f} s")
    print(df.groupby(["set", "status"]).size().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
