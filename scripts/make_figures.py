"""WP9 figures F1–F8 (04 § 13.2), Agg backend, saved under results/figures/.

    scripts/py scripts/make_figures.py [--only F2 F5 ...]

F1 pipeline; F2 mobility ladder (WP2 fits on the bond examples); F3 one bond-example track with
the inferred and true k; F4 is drawn by scripts/plot_depletion.py (wp5_depletion_clocks.png);
F5 Bayes ceiling (organisers' score.py outputs of the twins and the real examples); F6 bond
posterior calibration and interval coverage; F7 identifiability atlas (run_atlas.py); F8 the
submitted parameters per movie by class with 90 % intervals. Every panel states its counts.
Colours: categorical slots 1–3 of the reference palette (dataviz skill), validated for all
pairs; grey for references.
"""

from __future__ import annotations

import argparse
import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

import bondkin  # noqa: E402
from bondkin.scoring import parse_bonds_output  # noqa: E402

FIG = bondkin.REPO_ROOT / "results" / "figures"
TABLES = bondkin.REPO_ROOT / "results" / "tables"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GREY, GRID = "#191919", "#666666", "#9c9c9c", "#e6e6e6"
CITE = "Data: Conca & Bally 2026, doi:10.5281/zenodo.24957323 (CC BY 4.0)"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "legend.frameon": False,
    "lines.linewidth": 2.0, "savefig.dpi": 160, "savefig.bbox": "tight"})


def save(fig, name: str, note: str | None = None) -> None:
    """Write the figure with an optional note and the dataset citation right below its content."""
    r = fig.canvas.get_renderer()
    y = fig.get_tightbbox(r).y0 / fig.get_figheight() - 0.01
    if note:
        t = fig.text(0.0, y, note, fontsize=6.8, color=INK2, ha="left", va="top")
        y = t.get_window_extent(r).y0 / fig.dpi / fig.get_figheight() - 0.005
    fig.text(0.0, y, CITE, fontsize=6.5, color=INK2, ha="left", va="top")
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png")
    plt.close(fig)
    print(f"wrote results/figures/{name}.png")


# F1 -------------------------------------------------------------------------------------------
def f1() -> None:
    fig, ax = plt.subplots(figsize=(9.5, 3.6))
    ax.set_axis_off()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    boxes = [
        (0.1, 2.3, "Tracks\n150 movies, 56 M positions\n(x, y, frame; gaps, censoring)"),
        (2.6, 2.3, "Model M1 per movie\nbonds k: CTMC, ±1 steps\nD(k) = D_anchor/(k + δ)\n"
                   "particle scale s; noise σ²; gaps"),
        (5.1, 2.3, "Exact likelihood\nforward–backward over k,\nscale marginalised; L-BFGS-B"),
        (7.6, 2.3, "Posterior & decisions\nk per position (mode);\n"
                   "kon, kloss, D_anchor, N"),
        (5.1, 0.2, "LPS clock c(t)\ndepletion only by cleavage\n→ kdig / kloss per movie"),
        (7.6, 0.2, "Class hierarchy\nf = kdig/kloss pooled per class;\n"
                   "answers minimise the\nscorer's expected loss"),
        (0.1, 0.2, "Digital twin\nsimulate M1 with known truth;\n"
                   "ceiling, bias, coverage")]
    for x, y, t in boxes:
        ax.add_patch(FancyBboxPatch((x, y), 2.25, 1.45,
                                    boxstyle="round,pad=0.03,rounding_size=0.12",
                                    fc="#f4f8fd", ec=S1, lw=1.2))
        head, rest = t.split("\n", 1)
        ax.text(x + 1.125, y + 1.12, head, ha="center", va="center", fontsize=8.5,
                fontweight="bold")
        ax.text(x + 1.125, y + 0.5, rest, ha="center", va="center", fontsize=6.8, color=INK2,
                linespacing=1.25)

    def arrow(a, b, style="-|>", color=INK2, ls="-"):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=10, color=color,
                                     lw=1.2, linestyle=ls))
    arrow((2.38, 3.02), (2.6, 3.02))
    arrow((4.88, 3.02), (5.1, 3.02))
    arrow((7.38, 3.02), (7.6, 3.02))
    arrow((6.22, 2.28), (6.22, 1.68))
    arrow((7.38, 0.92), (7.6, 0.92))
    arrow((2.35, 0.92), (5.08, 0.92), color=S2, ls="--")
    arrow((1.22, 1.68), (1.22, 2.28), color=S2, ls="--")
    ax.text(3.7, 1.05, "validates every step", color=S2, fontsize=7, ha="center")
    ax.set_title("F1. Inverting the experiment: from tracks to bonds and rates", loc="left")
    save(fig, "F1_pipeline")


# F2 -------------------------------------------------------------------------------------------
def f2() -> None:
    em = json.loads((TABLES / "emission_fit.json").read_text())
    laws = pd.DataFrame(em["laws"])
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    k = np.arange(1, 7)
    for (mid, part), c, off in zip([("8PXAOX", "9NA"), ("BWPU3Z", "9NA"), ("9HV39E", "P22")],
                                   (S1, S2, S3), (-0.07, 0.07, 0.0)):
        fr = laws[(laws.movie == mid) & (laws.law == "free")].iloc[0]
        rho = [0.0] + [float(v) for v in re.findall(r"rho\d=(-?[\d.]+)", fr["shape"])]
        ratio = np.exp(-np.asarray(rho))          # D(1)/D(k)
        d = float(laws[(laws.movie == mid) & (laws.law == "k_plus_delta")].iloc[0]["shape"]
                  .split("=")[1])
        kk = np.linspace(1, 6, 50)
        ax.plot(kk, (kk + d) / (1 + d), color=c, lw=1.5, alpha=0.8)
        ax.plot(k + off, ratio, "o", color=c, ms=6, mec="white", mew=1.2,
                label=f"{mid} ({part}), δ = {d:.2f}")
    ax.plot(k, k, "--", color=GREY, lw=1.2, label="1/k law (δ = 0)")
    ax.set_xlabel("bonds k")
    ax.set_ylabel("D(1) / D(k)  (mobility drop, dimensionless)")
    ax.legend(loc="upper left", fontsize=7.5)
    ax.text(0.98, 0.04, "points: free level per k; lines: D(k) = D_anchor/(k + δ)\n"
            "3 bond examples, 1.11 M steps with true k (WP2, in-sample)", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=6.8, color=INK2)
    ax.set_title("F2. Each bond slows the phage: 1/D is linear in k, offset δ", loc="left")
    save(fig, "F2_ladder")


# F3 -------------------------------------------------------------------------------------------
def f3(movie: str = "9HV39E") -> None:
    tr = bondkin.load_tracks("examples_bonds", movie)
    po = pd.read_parquet(bondkin.PROCESSED_DIR / "posteriors" / "v4" / "examples_bonds" /
                         f"{movie}.parquet")
    m = tr.merge(po, on=["track_id", "frame"])
    # a long track with several true changes and k up to at least 4
    g = m.groupby("track_id").agg(n=("frame", "size"), kmax=("bonds", "max"),
                                  ch=("bonds", lambda b: int((np.diff(b.to_numpy()) != 0).sum())))
    cand = g[(g.n.between(250, 450)) & (g.kmax >= 4)].sort_values("ch", ascending=False)
    tid = int(cand.index[min(3, len(cand) - 1)])
    t = m[m.track_id == tid].sort_values("frame")
    dt = float(bondkin.load_movies("examples_bonds").set_index("movie_id").loc[movie, "dt_s"])
    ts = (t.frame - t.frame.iloc[0]).to_numpy() * dt
    step = np.r_[np.nan, np.hypot(np.diff(t.x_um), np.diff(t.y_um))]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.8), sharex=True,
                                 gridspec_kw={"height_ratios": [1, 1.5], "hspace": 0.32})
    a1.plot(ts, step, color=GREY, lw=0.8)
    a1.set_ylabel("step length (µm)")
    a1.set_title(f"F3. One real track ({movie}, track {tid}, {len(t)} positions, dt = {dt:g} s):"
                 " motion → bonds", loc="left")
    a2.step(ts, t.bonds, where="post", color=INK, lw=1.4, label="true k (example truth)")
    a2.plot(ts, t.k_mean, color=S1, lw=1.2, label="posterior mean k")
    a2.plot(ts, t.k_mode, ".", color=S2, ms=3, label="posterior mode (submitted)")
    a2.set_ylabel("bonds k")
    a2.set_xlabel("time since landing (s)")
    a2.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), fontsize=7, ncol=3)
    hit = float((t.k_mode == t.bonds).mean())
    save(fig, "F3_track", f"Bond example (truth known; v5 bonds, in-sample for δ and τ_D). "
         f"Share exact on this track {hit:.2f}; on the movie "
         f"{float((m.k_mode == m.bonds).mean()):.3f} ({len(m)} positions).")


# F5 -------------------------------------------------------------------------------------------
def _per_twin(path) -> pd.Series:
    text = path.read_text().split("\n", 1)[1]
    per, _ = parse_bonds_output(text)
    return per.set_index("movie_id")["share_exact"]


def f5() -> None:
    rows = []
    for mid in ("8PXAOX", "9HV39E", "BWPU3Z"):
        for kind, lab in (("pred_true", "twin, true parameters (ceiling)"),
                          ("pred_fit", "twin, fitted")):
            s = _per_twin(TABLES / f"twin_examples_score_{kind}.txt")
            s = s[s.index.str.startswith(mid)]
            rows += [{"setting": f"{mid} example", "kind": lab, "v": v} for v in s]
    real = sorted((TABLES / "scores").glob("*_v5.txt"))[-1].read_text()
    block = real[real.index("score.py bonds"):].split("\n", 1)[1]
    per, _ = parse_bonds_output(block.lstrip("\n"))
    for mid, v in per.set_index("movie_id")["share_exact"].items():
        rows.append({"setting": f"{mid} example", "kind": "real movie (v5)", "v": float(v)})
    hard = pd.concat([pd.read_csv(TABLES / f"twin_{s}_settings.csv").assign(suite=s)
                      for s in ("hard",)])
    labels = {"C01": "N = 18 (C01)", "C03": "N = 18, P22 (C03)", "C05": "high noise (C05)",
              "C09": "reference (C09)", "C10": "dt = 0.2 s (C10)", "C11": "dt = 5 s (C11)",
              "C15": "6× particles, 1/6 LPS (C15)"}
    for suite in ("hard", "hard_more"):
        for kind, lab in (("pred_true", "twin, true parameters (ceiling)"),
                          ("pred_fit", "twin, fitted")):
            s = _per_twin(TABLES / f"twin_{suite}_score_{kind}.txt")
            for tid, v in s.items():
                rows.append({"setting": labels[tid[:3]], "kind": lab, "v": float(v)})
    df = pd.DataFrame(rows)
    order = (df[df.kind.str.startswith("twin, true")].groupby("setting").v.mean()
             .sort_values().index.tolist())
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    y = {s: i for i, s in enumerate(order)}
    style = {"twin, true parameters (ceiling)": (S1, "o", -0.14),
             "twin, fitted": (S3, "s", 0.0), "real movie (v5)": (S2, "D", 0.14)}
    for kind, (c, mk, off) in style.items():
        d = df[df.kind == kind]
        n = d.groupby("setting").size()
        mu = d.groupby("setting").v.mean()
        ax.scatter(d.v, [y[s] + off for s in d.setting], s=10, color=c, alpha=0.35, lw=0)
        ax.scatter(mu.values, [y[s] + off for s in mu.index], s=36, color=c, marker=mk,
                   edgecolor="white", lw=1, label=kind, zorder=3)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{s}  (n = {int((df.setting == s).sum())})" for s in order], fontsize=7.5)
    ax.set_xlabel("share of positions with the exact bond count (organisers' score.py)")
    ax.legend(loc="lower right", fontsize=7)
    ax.set_title("F5. Bond accuracy sits at the information limit in every setting", loc="left")
    save(fig, "F5_ceiling", "Small points: single twins or movies; large: means. Twins: WP4 (10 "
         "per example, 3 bond examples) and WP8 (3–8 per setting).")


# F6 -------------------------------------------------------------------------------------------
def f6() -> None:
    rel = pd.read_csv(TABLES / "validation_reliability.csv")
    cov_path = TABLES / "validation_coverage.csv"
    ncol = 2 if cov_path.exists() else 1
    fig, axes = plt.subplots(1, ncol, figsize=(5.6 * ncol, 3.9),
                             gridspec_kw={"wspace": 0.6} if ncol == 2 else None)
    axes = np.atleast_1d(axes)
    a = axes[0]
    a.plot([0, 1], [0, 1], "--", color=GREY, lw=1.2, label="perfect calibration")
    a.plot(rel.mean_p_mode, rel.hit_rate, "-o", color=S1, ms=6, mec="white", mew=1,
           label="bond examples (v5)")
    for r in rel.itertuples():
        a.annotate(f"{r.positions / 1e3:.0f}k" if r.positions >= 1000 else f"{r.positions}",
                   (r.mean_p_mode, r.hit_rate),
                   textcoords="offset points", xytext=(4, -10), fontsize=6.5, color=INK2)
    a.set_xlim(0.3, 1.0)
    a.set_ylim(0.3, 1.0)
    a.set_xlabel("posterior probability of the decoded k")
    a.set_ylabel("observed share correct")
    a.legend(loc="upper left", fontsize=7)
    a.set_title("F6a. Bond posterior is calibrated", loc="left")
    a.text(0.98, 0.03, "1.11 M positions, 3 movies\nlabels: positions per bin",
           transform=a.transAxes, ha="right", fontsize=6.8, color=INK2)
    if ncol == 2:
        cov = pd.read_csv(cov_path)
        b = axes[1]
        yy = np.arange(len(cov))
        b.barh(yy, cov.coverage, height=0.55, color=S1)
        b.axvspan(0.85, 0.95, color=S3, alpha=0.15, lw=0)
        b.axvline(0.90, color=GREY, lw=1, ls="--")
        b.set_yticks(yy)
        lab = {"depletion twins": "class prior", "atlas twins": "atlas"}
        b.set_yticklabels([f"{r.parameter}, {lab.get(r.data, r.data)} (n = {r.n})"
                           + (" *" if r.parameter in ("kdig", "koff") and r.data == "atlas twins"
                              else "") for r in cov.itertuples()], fontsize=7)
        b.set_xlim(0, 1)
        b.set_xlabel("share of twins with the truth inside the 90 % interval\n"
                     "(shaded: target 85–95 %)")
        b.set_title("F6b. Interval coverage on twins", loc="left")
    save(fig, "F6_calibration", "F6b: atlas twins were not used to set the twin spread that "
         "widens the intervals; * movie alone with a flat prior on f (wide, over-covering); "
         "D_anchor: lower bound (fit standard error omitted); class prior: WP7 twin check.")


# F7 -------------------------------------------------------------------------------------------
def f7() -> None:
    r = pd.read_csv(TABLES / "atlas_rows.csv")
    ref = r[r.cell == "ref"]
    factors = [("particle concentration", "particle concentration (× reference)"),
               ("LPS concentration", "LPS concentration (× reference)"),
               ("frame interval (s)", "frame interval dt (s)"),
               ("movie length (h)", "movie length (h)")]
    fig, axes = plt.subplots(2, 4, figsize=(11, 5.2), sharey="row")
    for j, (fac, lab) in enumerate(factors):
        d = pd.concat([r[r.factor == fac], ref.assign(factor=fac)])
        g = d.groupby("level").agg(w=("f_width90", "mean"), e=("err_kdig", "mean"),
                                   s=("score", "mean"), n=("twin_id", "size")).sort_index()
        a, b = axes[0, j], axes[1, j]
        a.plot(g.index, g.w, "-o", color=S1, ms=6, mec="white", mew=1)
        a.scatter(d.level, d.f_width90, s=12, color=S1, alpha=0.45, lw=0)
        a.set_ylim(0, 1)
        b.plot(g.index, g.s, "-o", color=S3, ms=6, mec="white", mew=1)
        b.scatter(d.level, d.score, s=9, color=S3, alpha=0.4, lw=0)
        for ax in (a, b):
            ax.set_xscale("log")
            ax.set_xticks(g.index)
            ax.set_xticklabels([f"{v:g}" if v >= 1 else f"1/{1 / v:.0f}" if v < 0.19 else f"{v:g}"
                                for v in g.index])
            ax.minorticks_off()
        b.set_xlabel(lab)
        a.set_title(f"{fac} (n = {int(g.n.sum())})", fontsize=8.5)
    axes[0, 0].set_ylabel("90 % interval width of\nf = kdig/kloss (one movie)")
    axes[1, 0].set_ylabel("bond share exact\n(organisers' score.py)")
    fig.suptitle("F7. Identifiability atlas: what one movie can tell, one factor at a time "
                 "(twins of SAUJ7P, movie alone, flat prior on f)", x=0.0, ha="left",
                 fontweight="bold", fontsize=9.5)
    fig.tight_layout()
    save(fig, "F7_atlas", "Lower width = cleavage and release better separated by one movie "
         "(1 = no information: f anywhere in [0, 1]). Reference: true f = 0.55, 954 tracks, 1 h, "
         "dt = 1 s. Large points: means of 2 twins (small points), reference shared by all "
         "panels.")


# F8 -------------------------------------------------------------------------------------------
def f8() -> None:
    k = pd.read_csv(TABLES / "kinetics_v5.csv")
    classes = sorted(k["class"].dropna().unique())
    pars = [("kon", "kon (1/s)"), ("koff", "koff (1/s)"), ("kdig", "kdig (1/s)"),
            ("D_anchor", "D_anchor (µm²/s)")]
    fig, axes = plt.subplots(4, 1, figsize=(10, 10), sharex=True)
    x0 = {c: i for i, c in enumerate(classes)}
    sets = [("data", S1, "o", -0.2, "data/ (75)"), ("test", S2, "s", 0.05, "test/ (75, class "
             "inferred)"), ("examples_kinetics", S3, "D", 0.25, "examples (6)"),
            ("examples_bonds", S3, "D", 0.25, None)]
    for ax, (p, lab) in zip(axes, pars):
        for s, c, mk, off, leg in sets:
            d = k[k.set == s].copy()
            if d.empty:
                continue
            rng = np.random.default_rng(20261217)
            xs = d["class"].map(x0) + off + rng.uniform(-0.07, 0.07, len(d))
            v = d[p].to_numpy(float)
            lo = d[f"{p}_lo90"].to_numpy(float)
            hi = d[f"{p}_hi90"].to_numpy(float)
            floor = 1e-4 if p != "D_anchor" else 1e-3
            zero = v <= 0
            vv = np.where(zero, floor, v)
            ax.vlines(xs[~zero], np.maximum(lo[~zero], floor), hi[~zero], color=c, lw=0.8,
                      alpha=0.5)
            ax.scatter(xs[~zero], vv[~zero], s=14, color=c, marker=mk, lw=0, label=leg)
            if zero.any():
                ax.scatter(xs[zero], vv[zero], s=22, facecolor="white", edgecolor=c,
                           marker="v", lw=1.2, label=f"{leg.split(' ')[0]}: answered 0"
                           if leg else None)
        ax.set_yscale("log")
        ax.set_ylabel(lab)
    axes[-1].set_xticks(range(len(classes)))
    axes[-1].set_xticklabels(classes)
    axes[-1].set_xlabel("condition class (test movies: most probable class, WP6)")
    axes[0].legend(loc="upper left", fontsize=7, ncol=3)
    axes[2].set_title("open triangles: kdig answered exactly 0 (13 movies), drawn at the "
                      "scorer floor 1e-4", loc="right", fontsize=7, fontweight="normal",
                      color=INK2)
    axes[0].set_title(f"F8. Submitted parameters (v5) per movie with 90 % intervals "
                      f"({len(k)} movies)", loc="left")
    save(fig, "F8_parameters")


FIGS = {"F1": f1, "F2": f2, "F3": f3, "F5": f5, "F6": f6, "F7": f7, "F8": f8}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args(argv)
    for name, fn in FIGS.items():
        if args.only is None or name in args.only:
            fn()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
