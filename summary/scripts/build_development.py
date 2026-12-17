# -*- coding: utf-8 -*-
"""Builds and runs summary/01_development.ipynb, the notebook that tells the whole project.

    P1_DATOS=/path/to/public python3 summary/scripts/build_development.py

The notebook has two kinds of cells:

- the parts written by hand (loading the data, pre-processing and features, training, testing). They live in
  summary/01_development_v6.ipynb: edit them there. This script copies them and never changes that file. Without
  it, the script takes 01_development_v5.ipynb, and without both, the hand-written cells already in
  01_development.ipynb;
- everything else is written here, in cells tagged `generated`: the title and the parts that follow the
  hand-written ones. They are numbered after them, so a new hand-written part needs no change here.

The script puts the two together, runs the notebook from top to bottom and saves it with its outputs. One movie is
fitted live with v6 (about 2 minutes on one core). The 150 movies are not fitted: their answers are read from
v6_hmm/resultados/ and lps_depletion_hmm/v3c_submission/resultados/, and the comparisons from the small tables of
summary/data/ (see evaluation_tables.py for the head-to-head tables)."""
import re
import json
import os
from pathlib import Path

import nbformat as nbf
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
NOTEBOOK = HERE / "01_development.ipynb"
# the parts written by hand, never changed here: the development notebook of v6, or else the one of v5
HAND_WRITTEN = next((f for f in (HERE / "01_development_v6.ipynb", HERE / "01_development_v5.ipynb") if f.exists()), None)
DATA = HERE / "data"
T = pd.read_csv(DATA / "model_comparison.csv").set_index("model")
SC = json.loads((DATA / "final_scores.json").read_text())
assert SC["model"] == "v6", "run final_model_tables.py for the final model"
K = pd.read_csv(DATA / "final_by_k.csv").set_index("k")
AG = pd.read_csv(DATA / "solutions_agreement.csv")
H2H = pd.read_csv(DATA / "examples_head_to_head.csv").set_index("movie_id").loc["all"]
AGREE = np.average(AG.agree, weights=AG.positions)
WITHIN = np.average(AG.within_1, weights=AG.positions)

C = []


def md(text):
    C.append(nbf.v4.new_markdown_cell(text.strip("\n"), metadata={"tags": ["generated"]}))


def co(text):
    C.append(nbf.v4.new_code_cell(text.strip("\n"), metadata={"tags": ["generated"]}))


HAND_PARTS = {       # what each hand-written part does, by its title
    "Loading the data": "the files, the experimental conditions, what a movie looks like, what is known",
    "Pre-processing and features": "tracks become steps; the physics we measure, including the diffusion law",
    "Training": "the hidden Markov model written in code and checked piece by piece, on a simulated movie and a real one",
    "Testing": "the fit on simulated movies with known answers, and on the example movies",
    "Testing, and the answers to the challenge": "when the model sees the LPS run out, the bonds of `8PXAOX` against the truth, and the scores on the examples",
}
GENERATED_PARTS = [  # the parts written here, in order; they are numbered after the hand-written ones
    ("v6 as submitted, and a real fit", "the model in short, and one movie fitted here with the code of the submission (about 2 minutes)"),
    ("Every model we tried", "all of them scored on the same three movies with known bonds"),
    ("Why v6, and the second solution", "a test that uses no answers, and the two solutions compared on all 150 movies"),
    ("How good are the answers?", f"what {T.bonds_exact['v6']:.1%} means, and why it is not higher"),
    ("`koff` versus `kdig`", "what the data do not settle"),
    ("Limitations, files, takeaways", ""),
]


def title_cell(hand_parts):
    # The title and the plan, with the parts numbered as they come in the notebook.
    n_hand = len(hand_parts)
    rows = [f"| **{n}. {name}** | {HAND_PARTS.get(name, '')} |" for n, name in enumerate(hand_parts, 1)]
    rows += [f"| **{n}. {name}** | {what} |" for n, (name, what) in enumerate(GENERATED_PARTS, n_hand + 1)]
    plan = "\n".join(rows)
    return nbf.v4.new_markdown_cell(f"""
# Single-bond kinetics from bacteriophage diffusion: how it was done

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

The whole project in one notebook, from the raw tracks to the answers: the data, the physics we measured, the
model, a real fit, every model we tried, why we chose v6, how it compares with our second solution, and what
these data cannot answer. The notebook runs from top to bottom, and every part ends with checks you can read.

| Part | What happens |
|---|---|
{plan}

| | |
|---|---|
| **Main solution** | `v6_hmm/`: 150 movies, 56,212,606 positions |
| **Second solution** | `lps_depletion_hmm/`: separate code, same physics; its answers are in `v3c_submission/` |
| **Earlier versions** | `v0_hmm/`, `v1_hmm/`, `v2_hmm/`, `v5_hmm/` |
| **Other models tried** | `tested_models/` |
| **Bonds, exactly right** | {T.bonds_exact["v6"]:.1%} (main) and {T.bonds_exact["v3c"]:.1%} (second) on the three example movies with known bonds |

**To run it** you need the dataset (doi:[10.5281/zenodo.24957323](https://doi.org/10.5281/zenodo.24957323)):
set `P1_DATOS` to its `public/` folder. Parts 1 to {n_hand + 1} read it. Parts {n_hand + 2} to {n_hand + len(GENERATED_PARTS)} read the submitted answers and
the small tables kept in the repository: the 150 movies are **not** fitted here (that takes 30 minutes on 120 cores).

Two companion notebooks: `02_inference.ipynb` fits a new movie from a file and writes its answers, and
`03_interactive.ipynb` explores tracks, bonds and models interactively.
""".strip("\n"), metadata={"tags": ["generated"]})


def bridge_cell(hand_parts, source):
    # Links the hand-written parts, which write the model in code, with the code that we submitted.
    n = hand_parts.index("Training") + 1
    if "v6" in source:
        text = f"""
Parts {n} and {n + 1} wrote the model of v6 in code, piece by piece, and tested it on `8PXAOX`. This part runs **the code
that produced the submission**, `v6_hmm/hmm_v6.py`, on another example movie, and then checks the 150 answers
that we submit. The table below is the model in short: each piece, why it is there, and the version that brought
it.
"""
    else:
        text = f"""
Part {n} wrote a hidden Markov model in code and checked it piece by piece: bonds that form and break one at a time,
the corrected diffusion law and a mobility scale for each particle. That is the model of v5. **The model we
submit, v6, is that model plus the two rows in bold of the table below.** From here on we use the code that
produced the submission, `v6_hmm/hmm_v6.py`, and we fit one movie with it.
"""
    return nbf.v4.new_markdown_cell(text.strip("\n"), metadata={"tags": ["generated"]})


def renumber(cell, shift):
    # The generated parts are written as Parts 3 to 8, for two hand-written parts. With more, they move down.
    if not shift:
        return cell
    move = lambda n: str(int(n) + shift) if int(n) >= 3 else n
    cell.source = re.sub(r"\bPart (\d+)", lambda m: "Part " + move(m.group(1)), cell.source)
    if cell.cell_type == "markdown":
        cell.source = re.sub(r"^(#{1,3} )(\d+)(\.\d+ )", lambda m: m.group(1) + move(m.group(2)) + m.group(3), cell.source, flags=re.M)
    return cell


INTRO = [
    nbf.v4.new_code_cell("""
from IPython.display import Image, Video, display

display(Image("figures/phage_schematic.png", width=620))
display(Video("figures/particle_track.mp4", embed=True, width=620))
""".strip("\n"), metadata={"tags": ["generated"]}),
    nbf.v4.new_markdown_cell("""
A real particle. The right panel shows its true bonds: it slows down when it gains bonds and speeds up when it
loses them. The true bonds exist **only in 3 example movies**; in the 150 movies we submit they have to be
inferred.
""".strip("\n"), metadata={"tags": ["generated"]}),
]

# ======================================================================================= Part 3
md(r"""
---
# Part 3. v6 as submitted, and a real fit

## 3.1 The model

A **hidden Markov model** fitted to each movie on its own. The hidden state is the number of bonds; the
observation is the step of the particle between frames. Every piece answers something measured in Part 2.
""")
co(r"""
import json
import time
from IPython.display import Image, Video
from matplotlib.ticker import PercentFormatter

ROOT, TABLES = Path(".."), Path("data")              # repository root, and the small tables of summary/data
V6_DIR, SECOND_DIR = ROOT / "v6_hmm", ROOT / "lps_depletion_hmm"
V6_RESULTS, SECOND_RESULTS = V6_DIR / "resultados", SECOND_DIR / "v3c_submission" / "resultados"
SAVE_FIGURES = False                                 # True refreshes the two figures that SUMMARY.md shows

models = pd.read_csv(TABLES / "model_comparison.csv").set_index("model")
FINAL, SECOND = "v6", "v3c"
def colour(m):
    return BLUE if m == FINAL else ORANGE if m == SECOND else GREY

display(Image("figures/hmm_schematic.png", width=680))
""")
md(r"""
| Piece of the model | Why it is there | Since |
|---|---|---|
| Exact transitions, `expm(Q·dt)` | a particle can change by two bonds between frames (2.3.2) | v0 |
| Missing frames | a step that skips frames spreads in proportion to the frames it covers (2.1) | v0 |
| Leaving the surface counts as data | tracks end when the last bond is lost (2.2) | v0 |
| Own diffusion scale for each particle | particles differ by about 13 % in mobility (2.3.4) | v2 |
| Corrected diffusion law, `1/D(k) = k/D_anchor + c` | `k·D(k)` is not constant (2.3.1) | v5 |
| **LPS runs out during the movie, `c(t)`** | the challenge asks for `kon` at the start, when LPS is full | **v6** |
| **Own rates for each particle** | the statement says particles differ by about ±20 % in their rates | **v6** |

**What is fitted, for each movie:**

| Symbol | Meaning |
|---|---|
| `kon` | gain of a bond per free site, at the start of the movie (1/s); during the movie the rate is `kon · c(t)` |
| `S = koff + kdig` | loss of a bond, per bond (1/s). The motion fixes only this sum |
| `D_anchor`, `c` | the diffusion law: `1/D(k) = k/D_anchor + c` |
| `off` | additive noise of a step (localisation) |
| `sigma_D` | spread of the diffusion scale between particles |
| `c_fin` | share of LPS left at the end of the movie; `c(t) = 1 − (1 − c_fin) · A(t)/A(T)`, where `A(t)` counts the bonds all particles have held so far |
| `pi` | number of bonds at landing |

The variance of a step that covers `s` frames is `2·dt·s·e / (k/D_anchor + c) + off`, with `e` the scale of the
particle. The landings give a second clock for the same `c(t)`: fewer phages land when less LPS is left, and
their timing enters the likelihood. For each movie the model is fitted without and with LPS loss, and BIC says
whether the loss is detected. `kon` always comes from the model with `c(t)`.

**What is trained?** Nothing is trained on examples. The model is fitted to each movie by maximum likelihood and
**never reads the true bonds**. Known answers enter in three places:

- a random forest, trained on the 75 movies with a known condition, finds which test movies have `N = 18` and
  which do not digest LPS;
- the split between `koff` and `kdig` is scaled with the example movies (Part 7);
- the diffusion law was chosen by looking at the three movies with known bonds (2.3.1).

## 3.2 A real fit, live

We fit `BWPU3Z`, the smallest movie with known bonds, with the code of the main solution and **the options of the
submission**: `het=True` (own rates for each particle) and `n_d=9` (nine values of the diffusion scale). The
defaults of `procesar` are different, so both options have to be given. `previo=None` starts the fit from the data
alone. It takes about two minutes on one core.

The result is stored in a folder, and `procesar` returns a stored result without fitting again: delete the
folder, or use another one, to repeat the fit.
""")
co(r"""
sys.path.insert(0, str(V6_DIR.resolve()))
import hmm_v6 as M                                              # the model of the main solution

FIT_MOVIE = "BWPU3Z"
fit_row = movies_by_id.loc[FIT_MOVIE]
FIT_DIR = ROOT / "salidas" / "notebook_01" / f"{FIT_MOVIE}_het9"       # one folder per configuration
was_stored = (FIT_DIR / "params" / f"{FIT_MOVIE}.json").exists()

started = time.time()
fit = M.procesar(DATA_DIR / "examples_bonds" / "tracks" / f"{FIT_MOVIE}.parquet",   # it reads only positions
                 N=int(fit_row.N), dt=float(fit_row.dt_s), n_frames=int(fit_row.n_frames),
                 label_fraction=float(fit_row.label_fraction), salida=FIT_DIR,
                 previo=None, het=True, n_d=9)
print(f"{FIT_MOVIE} ({fit_row.condition_id}, N = {fit['N']}, dt = {fit['dt']:g} s): {fit['trazas']} tracks, {fit['filas']:,} positions")
print("read from the stored result" if was_stored else f"fitted here in {time.time() - started:.0f} s",
      f"| time of the fit itself: {fit['segundos']:.0f} s")

fitted = pd.DataFrame({"value": {
    "kon at the start (1/s)": fit["kon_M1"], "koff + kdig (1/s)": fit["S_M1"], "D_anchor (µm²/s)": fit["D_anchor"],
    "c of the diffusion law (s/µm²)": fit["c"], "additive noise, off (µm²)": fit["off"],
    "spread of the particle scale, sigma_D": fit["sigma_D"], "LPS left at the end, c_fin": fit["c_fin_M1"]}})
display(fitted.style.format("{:.4g}"))

# the test of this notebook: the values we obtained when we checked this configuration
expected = {"kon_M1": 0.0079, "S_M1": 0.0028, "D_anchor": 0.488}
for name, value in expected.items():
    assert np.isclose(fit[name], value, rtol=0.05), (name, fit[name], value)
assert fit["het"] and fit["escalas_D"] == 9
print("checks passed: het = True, 9 diffusion scales, and kon, koff + kdig and D_anchor within 5 % of", expected)
""")
md(r"""
The values that go into a submission are `kon_M1` and `S_M1`: the rates of the model with `c(t)`.

## 3.3 The bonds of that movie, against the truth

The fit wrote the bonds at every position. Now, and only now, we read the true bonds, to score.
""")
co(r"""
decoded = pd.read_parquet(FIT_DIR / "bonds" / f"{FIT_MOVIE}.parquet")          # track_id, frame, moda, mediana, kmed
truth_fit = load_true_bonds(FIT_MOVIE)
assert np.array_equal(decoded.track_id, truth_fit.track_id) and np.array_equal(decoded.frame, truth_fit.frame)
k_true, k_fit = truth_fit.bonds.to_numpy().astype(int), decoded.mediana.to_numpy().astype(int)
error = np.abs(k_fit - k_true)
print(f"{FIT_MOVIE}: {len(k_true):,} positions | exactly right {np.mean(error == 0):.1%} | within one bond "
      f"{np.mean(error <= 1):.1%} | mean absolute error {error.mean():.3f}")

confusion = pd.crosstab(pd.Series(k_true, name="true"), pd.Series(k_fit, name="decoded"), normalize="index")
levels = range(1, int(fit["N"]) + 1)
confusion = confusion.reindex(index=levels, columns=levels, fill_value=0.0)
by_k = pd.DataFrame({"exact": [np.mean(error[k_true == k] == 0) for k in levels],
                     "within_1": [np.mean(error[k_true == k] <= 1) for k in levels],
                     "share": [np.mean(k_true == k) for k in levels]}, index=levels)

fig, ax = plt.subplots(1, 2, figsize=(10.2, 3.9), gridspec_kw=dict(width_ratios=[1, 1.15]))
ax[0].imshow(confusion.to_numpy(), cmap="Blues", vmin=0, vmax=1, origin="lower", extent=(.5, 6.5, .5, 6.5))
for i in levels:
    for j in levels:
        v = confusion.loc[i, j]
        ax[0].text(j, i, f"{v:.0%}" if v >= .005 else "", ha="center", va="center", fontsize=8,
                   color="white" if v > .5 else "black")
ax[0].set(xlabel="decoded bonds", ylabel="true bonds", title="Where the bonds go (each row adds to 100 %)")
ax[0].grid(False)
ax[1].bar(by_k.index, by_k.exact, color=BLUE, label="exact")
ax[1].bar(by_k.index, by_k.within_1 - by_k.exact, bottom=by_k.exact, color=BLUE, alpha=.25, label="off by one")
ax[1].plot(by_k.index, by_k["share"], "o-", color=ORANGE, label="share of the positions")
ax[1].set(xlabel="true bonds", ylim=(0, 1.25), title="Accuracy by number of bonds")
ax[1].yaxis.set_major_formatter(PercentFormatter(1))
ax[1].legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
plt.tight_layout()
assert 0.55 < np.mean(error == 0) < 0.63, "bond accuracy far from the 59 % we measured for this movie"
""")
md(r"""
Almost every error is by one bond, between neighbouring levels. One track shows what the model sees and what it
infers: the step lengths are noisy, so it follows the level of the motion and misses changes that last a few
frames.
""")
co(r"""
positions_fit = load_positions("examples_bonds", FIT_MOVIE)
track_table = pd.DataFrame({"track_id": positions_fit.track_id, "frame": positions_fit.frame, "x_um": positions_fit.x_um,
                            "y_um": positions_fit.y_um, "truth": k_true, "decoded": k_fit})
per_track = track_table.groupby("track_id").agg(positions=("frame", "size"), span=("truth", lambda s: s.max() - s.min()))
candidates = per_track[per_track.positions.between(300, 700)].sort_values(["span", "positions"], ascending=False)
one = track_table[track_table.track_id == candidates.index[0]].copy()
one["step_um"] = np.hypot(one.x_um.diff(), one.y_um.diff())

fig, ax = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw=dict(height_ratios=[1, 1.3], hspace=.4))
ax[0].plot(one.frame, one.step_um, lw=.7, color=GREY)
ax[0].plot(one.frame, one.step_um.rolling(25, center=True).mean(), lw=2, color="black")
ax[0].set(ylabel="step (µm)", title="All the model sees: how far the particle moves")
ax[1].step(one.frame, one.truth, where="post", lw=2.4, color=ORANGE, label="truth")
ax[1].step(one.frame, one.decoded, where="post", lw=1.4, color=BLUE, label="decoded (v6, fitted above)")
ax[1].set(xlabel="frame", ylabel="bonds", ylim=(.5, 7.4), yticks=range(1, 7),
          title=f"What it infers: track {candidates.index[0]} of {FIT_MOVIE}, {np.mean(one.truth == one.decoded):.0%} exactly right")
ax[1].legend(frameon=False, ncol=2, fontsize=9, loc="upper left")
plt.show()
""")
md(r"""
## 3.4 The physics read back from the fit

The fit found `D_anchor` and `c` **without the true bonds**. If the model is right, its law has to pass through
the diffusion measured in Part 2 **with** the true bonds.
""")
co(r"""
measured = pd.read_csv(TABLES / "diffusion_kD.csv").query("pelicula == @FIT_MOVIE")
k_axis = np.linspace(1, 6, 100)
law = 1 / (k_axis / fit["D_anchor"] + fit["c"])

fig, ax = plt.subplots(1, 2, figsize=(9.6, 3.4))
ax[0].plot(measured.k, measured.D, "o", color=ORANGE, ms=7, label="measured with the true bonds (Part 2)")
ax[0].plot(k_axis, law, color=BLUE, label="law fitted without them: 1/D = k/D_anchor + c")
ax[0].plot(k_axis, fit["D_anchor"] / k_axis, ":", color=GREY, label="D_anchor / k")
ax[0].set(xlabel="bonds k", ylabel="D (µm²/s)", title=f"{FIT_MOVIE}: diffusion against bonds")
ax[0].legend(frameon=False, fontsize=8)
ax[1].plot(measured.k, measured.kD, "o", color=ORANGE, ms=7)
ax[1].plot(k_axis, k_axis * law, color=BLUE)
ax[1].axhline(fit["D_anchor"], ls=":", color=GREY)
ax[1].set(xlabel="bonds k", ylabel="k · D(k)", title="Flat only if D = D_anchor/k")
plt.tight_layout()
gap = np.abs(1 / (measured.k / fit["D_anchor"] + fit["c"]) / measured.D - 1)
print(f"fitted law against measured D(k): within {gap.max():.1%} for k = 1 to 6")
print(f"D with one bond = {1 / (1 / fit['D_anchor'] + fit['c']):.3f} µm²/s, that is {1 / (1 + fit['c'] * fit['D_anchor']):.2f} · D_anchor; "
      f"c · D_anchor = {fit['c'] * fit['D_anchor']:.2f}")
assert gap.max() < 0.06
""")
md(r"""
`D_anchor` is not the diffusion with one bond: with one bond the particle moves at about 0.8 · `D_anchor`. The
law can also be written `D(k) = D_anchor / (k + δ)` with `δ = c · D_anchor`, which is the form our second solution
uses. Part 5 compares the two per movie.

## 3.5 Does LPS run out in this movie?

The model with `c(t)` has one more parameter, `c_fin`. BIC decides whether the data support it.
""")
co(r"""
m0, m1 = fit["modelos"]["M0"], fit["modelos"]["M1"]
print(f"BIC without LPS loss: {m0['BIC']:,.1f} | with LPS loss: {m1['BIC']:,.1f} | chosen: "
      f"{'with' if fit['elegido'] == 'M1' else 'without'} LPS loss | LPS left at the end: {fit['c_fin_M1']:.1%}")

track_frames = M.preparar(M.H.cargar(DATA_DIR / "examples_bonds" / "tracks" / f"{FIT_MOVIE}.parquet"), fit["n_frames"], fit["dt"])
bond_load = M.carga_enlaces(track_frames, decoded.kmed.to_numpy(), fit["n_frames"], fit["dt"], fit["label_fraction"])
t_s = np.linspace(0, fit["n_frames"] * fit["dt"], 200)

raw = pd.read_csv(V6_RESULTS / "estimaciones_crudas_v6.csv").set_index("movie_id")
conditions_data = pd.read_csv(TABLES / "movie_conditions.csv").set_index("movie_id")
raw_data = raw[raw.conj == "data"].join(conditions_data[["rel_lps_conc", "rel_particle_conc"]])
order = raw_data.groupby("cond").c_fin_M1.median().sort_values().index

fig, ax = plt.subplots(1, 2, figsize=(10.4, 3.5), gridspec_kw=dict(width_ratios=[1, 1.5]))
ax[0].plot(t_s / 60, M.c_de_t(t_s, bond_load, fit["dt"], fit["c_fin_M1"]), color=BLUE)
ax[0].set(xlabel="time (min)", ylabel="LPS left, c(t)", ylim=(0, 1.05), title=f"{FIT_MOVIE}, fitted above")
for i, c in enumerate(order):
    g = raw_data[raw_data.cond == c]
    ax[1].plot(np.full(len(g), i) + np.linspace(-.18, .18, len(g)), g.c_fin_M1, "o",
               color=BLUE if (g.elegido == "M1").mean() > .5 else GREY, mec="black", mew=.4, ms=5)
ax[1].set(xticks=range(len(order)), ylabel="LPS left at the end, c_fin", ylim=(0, 1.05),
          title="The 75 movies of data/ (blue: loss detected by BIC in most replicas)")
ax[1].set_xticklabels(order, rotation=60, fontsize=8)
plt.tight_layout()
print(f"LPS loss detected by BIC in {(raw.elegido == 'M1').sum()} of the {len(raw)} movies fitted (150 plus the 6 examples)")
""")
md(r"""
`BWPU3Z` belongs to C12 and loses almost no LPS: BIC keeps the model without loss, which fits a condition that
does not digest. The right panel reads the stored fits of the 75 movies with a known condition: LPS runs out
where many bonds are held at once, above all with six times the LPS (C08) or six times the phage (C02, C13).

## 3.6 From the fit to the four constants

The fit gives `kon`, `D_anchor` and the sum `koff + kdig`. The sum is split with a share `f`:
`kdig = f · (koff + kdig)` and `koff = (1 − f) · (koff + kdig)`. The share of each condition is in
`v6_hmm/resultados/por_condicion_v6.csv`. **This split is an estimate, not a measurement** (Part 7).
""")
co(r"""
shares = pd.read_csv(V6_RESULTS / "por_condicion_v6.csv").set_index("cond")
f_kdig = float(shares.f_kdig_usada[fit_row.condition_id])
total = fit["S_M1"]
answer = pd.DataFrame({"value": {"kon (1/s)": fit["kon_M1"], "koff + kdig (1/s), measured": total,
                                 "share of kdig used for " + fit_row.condition_id: f_kdig,
                                 "koff (1/s), estimate": (1 - f_kdig) * total, "kdig (1/s), estimate": f_kdig * total,
                                 "D_anchor (µm²/s)": fit["D_anchor"]}})
display(answer.style.format("{:.4g}"))
""")
md(r"""
## 3.7 The 150 movies

Every movie goes through the same fit. We do not repeat it here: it takes 30 minutes on 120 cores. The answers
are in `v6_hmm/resultados/`, with the commands in `v6_hmm/README.md`.
""")
co(r"""
submitted = pd.concat([pd.read_csv(V6_RESULTS / f"params_{s}.csv").assign(set=s) for s in ("data", "test")], ignore_index=True)
summary_v6 = json.loads((V6_RESULTS / "resumen_v6.json").read_text())
table = submitted.groupby("set").agg(movies=("movie_id", "size"), N_18=("n_binders", lambda s: int((s == 18).sum())),
                                     kdig_zero=("kdig", lambda s: int((s == 0).sum())),
                                     kon_median=("kon", "median"), D_anchor_median=("D_anchor", "median"))
table["positions"] = [summary_v6["entrega"][s]["filas_bonds"] for s in table.index]
display(table)
assert len(submitted) == 150 and submitted[["kon", "koff", "kdig", "D_anchor"]].notna().all().all()
assert table.positions.sum() == 56_212_606
print("checks passed: 150 movies, no empty value, 56,212,606 positions")
""")
md(r"""
## What Part 3 leaves us with

- **One fit per movie gives the bonds and the constants together**, and it never reads the true bonds.
- **The live fit reproduces the checked values** of `kon`, `koff + kdig` and `D_anchor`, and about 59 % of the
  bonds of `BWPU3Z` exactly.
- **The diffusion law fitted without the truth passes through the diffusion measured with it.**
- **`koff` and `kdig` are separated afterwards**, with a share that is an estimate.
""")

# ======================================================================================= Part 4
md(r"""
---
# Part 4. Every model we tried

All of them are scored with the organisers' `score.py` on the same three real movies with known bonds.
""")
co(r"""
t = models.dropna(subset=["bonds_exact"]).sort_values("bonds_exact")
fig, ax = plt.subplots(figsize=(7.6, 4.8))
ax.barh(t.label, t.bonds_exact, color=[colour(m) for m in t.index])
ax.axvline(1 / 6, ls=":", color="black", lw=1)
ax.text(1 / 6 + .004, -0.1, "chance", fontsize=8, va="center", color="white")
for i, v in enumerate(t.bonds_exact):
    ax.text(v + .006, i, f"{v:.1%}", va="center", fontsize=9)
ax.set(xlim=(0, .66), title="Bonds: positions with exactly the right number")
ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.grid(axis="y", visible=False)
plt.tight_layout()
if SAVE_FIGURES:
    plt.savefig("figures/models.png", dpi=200, bbox_inches="tight")
print("blue: main solution · orange: second solution · grey: everything else")
""")
md(r"""
- **Physics beats generic models here.** The LSTM learns from true bonds and reaches 45.9 %; the simplest
  physical HMM, which never sees them, reaches 48.1 %.
- **The largest gain came with v2**: +7 points, from a diffusion scale for each particle and an exact fit of
  the rates.
- **The best models are tied on bonds**, at about 56 %. With three movies, differences of a few tenths of
  a point do not decide anything. The choice has to come from the constants.

Notes: the LSTM value uses nested selection. The free HMM value is its original version on real movies; a
later variant reached 54.5 %, but only on simulated movies, and the two numbers must not be compared.
""")
co(r"""
P = ["kon", "koff", "kdig", "D_anchor"]
show = [m for m in ("v0", "v1", "v2", "v5", "v6", "v3c") if m in models.index]
fig, ax = plt.subplots(1, 4, figsize=(11, 3.2))
for a, p in zip(ax, P):
    a.bar(show, models.loc[show, p], color=[colour(m) for m in show])
    for i, v in enumerate(models.loc[show, p]):
        a.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=7.5)
    a.set_title(p)
    a.grid(axis="x", visible=False)
ax[0].set_ylabel("mean |log10 error| (lower is better)")
plt.tight_layout()
display(models.loc[show, ["label", "bonds_exact", "bonds_mae", *P]].round(4))
""")
md(r"""
The errors come from **three movies**, and `koff` and `kdig` look better than they are because their split
uses those same movies.

## 4.1 What each route taught us

| Model | Folder | Bonds | What we learned |
|---|---|---|---|
| v0 | `v0_hmm/` | 48.1 % | the first physical HMM; without any training it already beats the LSTM |
| v1 | `v1_hmm/` | 48.1 % | splits `koff` and `kdig`, and decides `N` of the test movies |
| v2 | `v2_hmm/` | 55.0 % | a scale for each particle and an exact fit: the largest jump |
| v5 | `v5_hmm/` | 55.8 % | corrected diffusion law; `D_anchor` needs no calibration |
| **v6** | `v6_hmm/` | **56.5 %** | follows the LPS and gives each particle its own rates: **main solution** |
| **LPS-depletion HMM** | `lps_depletion_hmm/` | **56.0 %** | written separately, same physics: **second solution** (`v3c_submission/`) |
| HMM with pair emission | `tested_models/hmm_pair_emission/` | 55.1 % | each step depends on the bonds before and after it; the gain is minimal |
| BiGRU corrector on v5 | `tested_models/bigru_corrector/` | 55.9 % | a network trained only on simulated movies corrects the v5 probabilities; its gain over v5, 0.12 points, is below the 1 point set beforehand to adopt it |
| LSTM | `tested_models/lstm/` | 45.9 % | three movies with answers are too few to train on |
| Free HMM + BIC | `tested_models/free_hmm_bic/` | 42.5 % | BIC does not reveal `N`; it confirmed the corrected diffusion law and led to v6 |
| Neural estimator (NPE) | `tested_models/npe_sbi/` | not applicable | splits `koff` and `kdig` worse than the v1 rule; more simulations do not help |

The models of `tested_models/` were not run again after the folders were reorganised; their numbers are those of
their own notes.

## 4.2 The second solution has its own ladder

The second solution was built in its own steps, scored with the same `score.py`. Its version names are its own:
its "v5" is **not** the v5 of the main line. The figure is drawn by the code of that solution, from its log of
scores.
""")
co(r"""
os.environ.setdefault("BONDKIN_DATA", str(DATA_DIR.resolve()))      # the second solution reads the same dataset
sys.path.insert(0, str((SECOND_DIR / "src").resolve()))
import bondkin
from bondkin import viz as second_viz

second_log = second_viz.score_log()
display(second_log[["version", "bonds", "kon", "koff", "kdig", "D_anchor"]].set_index("version"))
second_viz.show(second_viz.scores())
""")
md(r"""
Its bonds jump with the exact HMM and the particle's own mobility scale, and then stay: the later steps change
the constants, not the bonds. **Both lines of work found the same thing separately**: the particle scale is the
largest single gain (v2 in the main line).

What we submit as second solution, `v3c`, takes the bonds, `D_anchor`, `kon` and the sum `koff + kdig` from this
model at an intermediate commit, and the split of the sum and `N` of the test movies from the rules of v1. The
last row of the table is the model's own later split, which we did not submit.
""")

# ======================================================================================= Part 5
md(r"""
---
# Part 5. Why v6, and the second solution

## 5.1 A test that uses no answers

The examples cannot separate our best models. So we looked for a check that needs no answers. `kon` includes
the LPS concentration (confirmed by the authors of the dataset), so conditions that differ in one known setting
tell us what ratio to expect. C08 has **6 times** the LPS of C09: its `kon` should be 6 times larger.
""")
co(r"""
cond = conditions_data.condition_id
pairs = [("C08", "C09", 6, "C08/C09\n6× LPS"), ("C15", "C09", 1 / 6, "C15/C09\nLPS ÷ 6,\n6× phage"),
         ("C13", "C09", 1, "C13/C09\n6× phage"), ("C10", "C09", 1, "C10/C09\nfast frames"),
         ("C11", "C09", 1, "C11/C09\nslow frames")]
show = [m for m in ("v2", "v5", "v6", "v3c") if m in models.index]
kon = {m: pd.read_csv(ROOT / models.params_dir[m] / "params_data.csv").set_index("movie_id").kon for m in show}
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw=dict(width_ratios=[1.5, 1]))
shade = {"v2": "#c9c9c9", "v5": GREY, "v6": BLUE, "v3c": ORANGE}
rows = {}
for j, m in enumerate(show):
    g = 10 ** np.log10(kon[m]).groupby(cond).mean()                 # geometric mean of the five replicas
    rows[m] = [g[a] / g[b] for a, b, _, _ in pairs]
    rel = [r / x[2] for r, x in zip(rows[m], pairs)]
    ax[0].bar(np.arange(len(pairs)) + (j - (len(show) - 1) / 2) * .2, np.array(rel) - 1, .2, bottom=1,
              color=shade[m], label=m)
    v = kon[m][cond[cond == "C08"].index]
    ax[1].plot(np.full(len(v), j) + np.linspace(-.12, .12, len(v)), v, "o", color=shade[m], mec="black", mew=.5)
ax[0].axhline(1, color="black", lw=1)
ax[0].set(xticks=range(len(pairs)), xticklabels=[p[3] for p in pairs], yscale="log",
          ylabel="measured / expected ratio", title="kon between conditions (1 = as expected)")
ax[0].set_yticks([.5, .7, 1, 1.4], ["0.5", "0.7", "1", "1.4"])
ax[0].minorticks_off()
ax[0].legend(frameon=False, ncol=len(show), fontsize=8)
ax[1].set(xticks=range(len(show)), xticklabels=show, yscale="log", ylabel="kon (1/s)",
          title="The five replicas of C08")
plt.tight_layout()
if SAVE_FIGURES:
    plt.savefig("figures/kon_between_conditions.png", dpi=200, bbox_inches="tight")
ratios = pd.DataFrame(rows, index=[f"{a}/{b}" for a, b, _, _ in pairs]).assign(expected=[round(p[2], 3) for p in pairs])
display(ratios.round(3))
assert abs(ratios.loc["C08/C09", "v6"] - 6.4) < 0.1 and abs(ratios.loc["C08/C09", "v3c"] - 6.1) < 0.1
""")
md(r"""
**v5 fails where LPS runs out.** It treats LPS as constant, so it returns an average of the movie instead
of `kon` at the start. In C08 it gives a ratio of 3.1 instead of 6, and one replica falls far below the
other four.

**The models that follow the LPS, `c(t)`, fix it.** v6 gives 6.4 and the second solution 6.1, and the outlying
replica of C08 joins the others.

**The test is not one-sided.** In the other four comparisons v5 is as close to the expected value as v6, or
slightly closer. But there v6 is never more than 17 % off, while v5 misses C08 by half. These ratios are
evidence, not a measured error: the statement warns that conditions can also differ in unknown ways. The table
uses the geometric mean of the five replicas; with the median, C08/C09 gives 4.7 in v5 and 6.7 in v6.

**Why v6 is the main solution**

1. It has the best bond accuracy of all our models and corrects the one clear failure of v5.
2. It is a single model that grows step by step from v0, so each change can be explained and measured.
3. One fit gives the bonds and the constants together: no columns from different models are mixed.

**The second solution is not worse than v6.** In the examples it is slightly better on `kon`, `koff` and
`D_anchor`, and slightly worse on bonds and `kdig`; with three movies none of these differences is conclusive.
It has its own code, also models `c(t)` and recovers the same factor of 6. The two are not fully independent:
both start from the `koff`/`kdig` rule of v1, and v6 was written with the other estimator already known. We
submit it alongside.

## 5.2 Two solutions, compared on all 150 movies

The examples are six movies. The two solutions can be compared on **all 150**, with no answers at all: if two
programs written separately give the same numbers, those numbers do not depend on how each was written.
""")
co(r"""
def read_answers(folder):
    a = pd.concat([pd.read_csv(folder / f"params_{s}.csv").assign(set=s) for s in ("data", "test")], ignore_index=True)
    return a.assign(koff_kdig=a.koff + a.kdig).set_index("movie_id")

main_answers, second_answers = read_answers(V6_RESULTS), read_answers(SECOND_RESULTS)
second_answers = second_answers.loc[main_answers.index]
compared = [("kon", "kon (1/s)"), ("koff_kdig", "koff + kdig (1/s)"), ("D_anchor", "D_anchor (µm²/s)")]
fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
agreement_rows = {}
for a, (p, label) in zip(ax, compared):
    x, y = second_answers[p], main_answers[p]
    for s, c in (("data", BLUE), ("test", ORANGE)):
        sel = main_answers.set == s
        a.plot(x[sel], y[sel], "o", color=c, ms=3.5, alpha=.7, label=f"{s}/")
    lim = [min(x.min(), y.min()) * .9, max(x.max(), y.max()) * 1.1]
    a.plot(lim, lim, color="black", lw=.8)
    a.set(xscale="log", yscale="log", xlabel="second solution", ylabel="v6", title=label)
    gap = np.abs(np.log10(y / x))
    agreement_rows[label] = {"median |log10 ratio|": gap.median(), "90 % of the movies below": gap.quantile(.9),
                             "movies within 10 %": (gap < np.log10(1.1)).mean()}
ax[0].legend(frameon=False, fontsize=8)
plt.tight_layout()
display(pd.DataFrame(agreement_rows).T.style.format({"median |log10 ratio|": "{:.3f}", "90 % of the movies below": "{:.3f}",
                                                     "movies within 10 %": "{:.0%}"}))
print("same N in", int((main_answers.n_binders == second_answers.n_binders).sum()), "of 150 movies | kdig = 0 in",
      int((main_answers.kdig == 0).sum()), "movies of v6 and", int((second_answers.kdig == 0).sum()), "of the second solution")
""")
md(r"""
The points lie on the diagonal: the two programs agree on `kon`, on the sum `koff + kdig` and on `D_anchor`,
movie by movie, in `data/` and in the blind `test/`. `N` and the movies with `kdig = 0` are the same in both
**by construction**, because both take them from the rules of v1; that part is shared, not confirmed.

The same comparison for the bonds, position by position, in the 56 million positions we submit:
""")
co(r"""
agreement = pd.read_csv(TABLES / "solutions_agreement.csv")
joint = pd.read_csv(TABLES / "solutions_joint_bonds.csv")
weights = agreement.positions
print(f"{len(agreement)} movies, {weights.sum():,} positions | same bonds in {np.average(agreement.agree, weights=weights):.1%} "
      f"| within one bond in {np.average(agreement.within_1, weights=weights):.1%}")

fig, ax = plt.subplots(1, 2, figsize=(10.6, 3.8), gridspec_kw=dict(width_ratios=[1.35, 1]))
known = agreement[agreement.set == "data"]
order = known.groupby("condition").agree.median().sort_values().index
for i, c in enumerate(order):
    g = known[known.condition == c]
    ax[0].plot(np.full(len(g), i) + np.linspace(-.18, .18, len(g)), g.agree, "o", color=BLUE if g.N_v6.iloc[0] == 6 else ORANGE,
               mec="black", mew=.4, ms=5)
blind = agreement[agreement.set == "test"]
ax[0].plot(np.full(len(blind), len(order)) + np.linspace(-.3, .3, len(blind)), blind.agree, "o", color=GREY, ms=3.5)
ax[0].set(xticks=range(len(order) + 1), ylim=(0, 1), ylabel="positions with the same bonds",
          title="Agreement by condition (orange: N = 18; grey: test/)")
ax[0].set_xticklabels([*order, "test"], rotation=60, fontsize=8)
ax[0].yaxis.set_major_formatter(PercentFormatter(1))
six = joint[(joint.bonds_v6 <= 6) & (joint.bonds_second <= 6)].pivot(index="bonds_v6", columns="bonds_second", values="positions").fillna(0)
six = six / six.to_numpy().sum()
ax[1].imshow(six.to_numpy(), cmap="Blues", origin="lower", extent=(.5, 6.5, .5, 6.5))
for i in six.index:
    for j in six.columns:
        if six.loc[i, j] >= .005:
            ax[1].text(j, i, f"{six.loc[i, j]:.0%}", ha="center", va="center", fontsize=8,
                       color="white" if six.loc[i, j] > .12 else "black")
ax[1].set(xlabel="bonds, second solution", ylabel="bonds, v6", title="All positions with up to 6 bonds")
ax[1].grid(False)
plt.tight_layout()
display(agreement.groupby("N_v6").apply(lambda g: pd.Series({"movies": len(g), "positions": g.positions.sum(),
        "same bonds": np.average(g.agree, weights=g.positions), "within one bond": np.average(g.within_1, weights=g.positions)}),
        include_groups=False).rename_axis("N").style.format({"movies": "{:.0f}", "positions": "{:,.0f}", "same bonds": "{:.1%}", "within one bond": "{:.1%}"}))
""")
md(f"""
The two solutions give **the same number of bonds in {AGREE:.1%} of the {AG.positions.sum():,} positions**, and
differ by at most one bond in {WITHIN:.1%}. They agree less where levels are hardest to tell apart: with
`N = 18`, where many bonds are held and neighbouring levels diffuse almost alike.

This is not a score: both could be wrong in the same way. It says that the bonds, `kon`, `koff + kdig` and
`D_anchor` we submit are stable to the choices that differ between the two programs (how each treats the
particle scale, the noise, the LPS loss and the optimiser).

**They also measure the same diffusion law.** The second solution writes it as `D(k) = D_anchor / (k + δ)`; v6 as
`1/D(k) = k/D_anchor + c`. They are the same law with `δ = c · D_anchor`. Each program fits its own constant in
every movie, with no true bonds:
""")
co(r"""
delta_second = pd.read_csv(SECOND_DIR / "results" / "tables" / "delta_free.csv").set_index("movie_id")
both_laws = delta_second[["delta", "se_delta", "condition_id", "particle"]].join(raw[["c", "D_anchor"]], how="inner")
both_laws["delta_v6"] = both_laws.c * both_laws.D_anchor
fig, ax = plt.subplots(figsize=(4.6, 4.2))
for phage, mk, c in (("9NA", "o", BLUE), ("P22", "s", ORANGE)):
    g = both_laws[both_laws.particle == phage]
    ax.errorbar(g.delta, g.delta_v6, xerr=g.se_delta, fmt=mk, color=c, ms=5, lw=.6, label=phage)
lim = [0, max(both_laws.delta.max(), both_laws.delta_v6.max()) * 1.08]
ax.plot(lim, lim, color="black", lw=.8)
ax.set(xlabel="δ, second solution", ylabel="c · D_anchor, v6", xlim=lim, ylim=lim, title="The offset of the diffusion law, per movie")
ax.legend(frameon=False)
plt.tight_layout()
print(f"{len(both_laws)} movies of data/ fitted with a free δ by the second solution | correlation "
      f"{np.corrcoef(both_laws.delta, both_laws.delta_v6)[0, 1]:.3f} | median δ {both_laws.delta.median():.3f} (second) "
      f"and {both_laws.delta_v6.median():.3f} (v6)")
""")
md(r"""
The offset varies between movies, and both programs see the same variation. Neither explains where it comes
from: the law is empirical.

## 5.3 The three movies with known bonds, position by position

On the examples we can go further than a score for each solution: for every position we know whether each one
is right. The table comes from `scripts/evaluation_tables.py`, which fits v6 on the examples with the options of
the submission and reads the stored answers of the second solution.
""")
co(r"""
head = pd.read_csv(TABLES / "examples_head_to_head.csv").set_index("movie_id")
display(head[["positions", "exact_v6", "exact_second", "within_1_v6", "within_1_second", "mae_v6", "mae_second"]]
        .style.format({"positions": "{:,.0f}", "mae_v6": "{:.3f}", "mae_second": "{:.3f}", **{c: "{:.1%}" for c in
                       ("exact_v6", "exact_second", "within_1_v6", "within_1_second")}}))

parts = [("both_right", "both right", BLUE), ("only_v6_right", "only v6 right", "#7c9be0"),
         ("only_second_right", "only the second right", ORANGE), ("both_wrong", "both wrong", GREY)]
confusion_both = pd.read_csv(TABLES / "examples_confusion.csv")
fig, ax = plt.subplots(1, 3, figsize=(11.4, 3.7), gridspec_kw=dict(width_ratios=[1.25, 1, 1]))
left = np.zeros(len(head))
for column, label, c in parts:
    ax[0].barh(head.index, head[column], left=left, color=c, label=label)
    for i, v in enumerate(head[column]):
        if v > .06:
            ax[0].text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=8, color="white")
    left += head[column].to_numpy()
ax[0].set(xlim=(0, 1), title="Every position of the three examples")
ax[0].xaxis.set_major_formatter(PercentFormatter(1))
ax[0].legend(frameon=False, fontsize=7.5, ncol=2, loc="lower center", bbox_to_anchor=(.5, -.42))
ax[0].grid(axis="y", visible=False)
for a, (model, title) in zip(ax[1:], (("v6", "v6"), ("second", "second solution"))):
    m = confusion_both[confusion_both.model == model].pivot(index="truth", columns="decoded", values="positions").fillna(0)
    m = m.div(m.sum(axis=1), axis=0)
    a.imshow(m.to_numpy(), cmap="Blues", vmin=0, vmax=1, origin="lower", extent=(.5, 6.5, .5, 6.5))
    for i in m.index:
        for j in m.columns:
            if m.loc[i, j] >= .05:
                a.text(j, i, f"{m.loc[i, j]:.0%}", ha="center", va="center", fontsize=7.5, color="white" if m.loc[i, j] > .5 else "black")
    a.set(xlabel="decoded bonds", ylabel="true bonds", title=title)
    a.grid(False)
plt.tight_layout()
pooled = head.loc["all"]
print(f"same answer in {pooled.same_answer:.1%} of the positions | when both are wrong, they give the same wrong answer "
      f"in {pooled.both_wrong_same_answer / pooled.both_wrong:.0%} of the cases")
assert abs(pooled.exact_v6 - models.bonds_exact["v6"]) < 5e-4 and abs(pooled.exact_second - models.bonds_exact["v3c"]) < 5e-4
print("check passed: both scores equal those of the organisers' score.py in the comparison table")
""")
md(f"""
- **The two solutions give the same answer in {H2H.same_answer:.1%} of the positions**, and both are right in
  {H2H.both_right:.1%}.
- **Where they differ, each wins about as often as the other**: only v6 is right in {H2H.only_v6_right:.1%} of
  the positions and only the second solution in {H2H.only_second_right:.1%}. The half point between their scores
  is that small difference.
- **Their errors are the same errors.** Both are wrong in {H2H.both_wrong:.1%} of the positions, and in
  {H2H.both_wrong_same_answer / H2H.both_wrong:.0%} of those they give the same wrong number. Two programs written
  separately fail in the same places: this points to what the motion carries, not to a flaw of either.

""")
md(r"""
## 5.4 What v6 adds

v6 is the end of a line of models in which every step was measured before taking the next one (Part 4). This is
what it adds to v5, and why it is the main solution:

- **`kon` at the start of the movie, as the challenge asks.** v5 fits one `kon` for the whole movie, an average
  over a surface that is losing LPS. v6 follows `c(t)` and returns the value with all the LPS.
- **Two clocks for the LPS in one likelihood.** The loss of LPS follows the bonds all particles have held, and
  the timing of the landings measures the same `c(t)`.
- **Own rates for each particle**, with the spread given in the statement, at no cost in free parameters.
- **BIC per movie** says whether the loss of LPS is detected, so the model is not forced where the data do not
  ask for it.
- **One fit for everything.** The bonds and the constants come from the same fit of each movie. The first v6 took
  them from two fits; with nine values of the diffusion scale one is enough, and the bonds improve.
- **The best bond accuracy** of all our models, and the best `koff + kdig`.

The left panel shows the first point on the 150 movies we submit: where LPS runs out, `kon` at the start is well
above the `kon` of the whole movie, and where it does not, the two agree. The right panel uses the replicas: five
movies of one condition should give the same `kon`.
""")
co(r"""
fitted_all = raw[raw.conj.isin(["data", "test"])]
gain = fitted_all.kon / fitted_all.kon_M0                      # kon with c(t) over kon with constant LPS
detected_loss = fitted_all.elegido == "M1"
spread = pd.DataFrame({m: np.log10(kon[m]).groupby(cond).std() for m in ("v5", "v6", "v3c")})

fig, ax = plt.subplots(1, 2, figsize=(10.8, 3.8))
ax[0].plot(fitted_all.c_fin_M1[~detected_loss], gain[~detected_loss], "o", color=GREY, ms=4, label="LPS loss not detected")
ax[0].plot(fitted_all.c_fin_M1[detected_loss], gain[detected_loss], "o", color=BLUE, ms=4, label="LPS loss detected by BIC")
ax[0].axhline(1, color="black", lw=.8)
ax[0].set(xlabel="LPS left at the end of the movie, c_fin", ylabel="kon at the start / kon of the whole movie",
          title="What following the LPS changes (150 movies, v6)")
ax[0].legend(frameon=False, fontsize=8)
for m, mk, c, label in (("v5", "o", GREY, "v5"), ("v6", "o", BLUE, "v6"), ("v3c", "s", ORANGE, "second solution")):
    ax[1].plot(range(len(spread)), spread[m], mk, color=c, ms=6, mec="black", mew=.4, label=label)
ax[1].set(xticks=range(len(spread)), ylabel="spread of kon among the 5 replicas\n(sd of log10)", ylim=(0, None),
          title="Replicas of one condition should agree")
ax[1].set_xticklabels(spread.index, rotation=60, fontsize=8)
ax[1].legend(frameon=False, fontsize=8)
plt.tight_layout()
print(f"LPS loss detected in {int(detected_loss.sum())} of the {len(fitted_all)} submitted movies | kon at the start over kon of "
      f"the whole movie: median {gain[detected_loss].median():.2f} where it is detected, {gain[~detected_loss].median():.2f} where it is "
      f"not; largest {gain.max():.1f}, in {gain.idxmax()} ({fitted_all.cond[gain.idxmax()]}), which ends with {fitted_all.c_fin_M1[gain.idxmax()]:.0%} of its LPS")
print("spread of kon among replicas, C08:", spread.loc["C08"].round(3).to_dict(), "| median of the 15 conditions:",
      spread.median().round(3).to_dict())

kinetics_scores = pd.DataFrame(summary_v6["params_ejemplos"]).T[[f"{p}_mean_abs_log10_err" for p in P]]
kinetics_scores.columns = P
kinetics_scores.index = ["v6, as submitted", "v6, split without the movie being scored", "v6, fixed share of 64 %"]
display(kinetics_scores.astype(float).round(4))
print(f"v6 control between conditions, with the medians of the raw fits: kon C08/C09 = {summary_v6['control']['C08_C09']:.1f} (expected 6)")
print(f"LPS loss detected in most replicas of {len(summary_v6['detectado'])} of 15 conditions: {', '.join(summary_v6['detectado'])}")
""")
md(r"""
In C08, the replica that v5 placed far from the other four comes back with them once the LPS is followed, in v6
and in the second solution alike. In the table, the middle row is the honest one for `koff` and `kdig`: without
the movie being scored their errors grow. `kon` and `D_anchor` do not change, because they do not use the examples.

## 5.5 What the second solution adds: checks with simulated twins

The second solution brings something the main line does not have: a simulator of its own model, the *digital
twin*, with which each step was checked where the truth is known. The figures of this section are drawn by its
code from its stored tables, in `lps_depletion_hmm/results/tables/`. They are results of **simulated** movies
unless the caption says otherwise, and they describe its engine, the one that gives the bonds, `kon` and `D_anchor`
of our second solution.

**Why the bonds stop at 56 %.** A twin decoded with its **true** parameters gives the best score any method can
reach under the model. The real movies score what their twins score, and fitted parameters decode as well as
true ones.
""")
co(r"""
second_viz.show(second_viz.ceiling())
""")
md(r"""
**What each ingredient buys.** The same model refitted with one more part switched on each time, on the three
bond examples and on one twin of each. The scale of each particle is the largest single gain, for the bonds
and for the rates.
""")
co(r"""
ablation = pd.read_csv(SECOND_DIR / "results" / "tables" / "validation_ablation.csv")
display(ablation[["step", "examples: share exact (all)", "twins: share exact (all)"]].set_index("step").round(3))
second_viz.show(second_viz.ablation())
""")
md(r"""
**The probabilities can be trusted.** Each answer comes with a probability. On the three bond examples, real
movies, when the model gives its answer a probability `p` it is right about a share `p` of the time. On the
right, the 90 % ranges of the constants contain the truth in about 90 % of the twins where a movie carries
information.
""")
co(r"""
second_viz.show(second_viz.calibration())
calibration = pd.read_csv(TABLES / "examples_calibration.csv")
ece = np.average(np.abs(calibration.mean_probability - calibration.hit_rate), weights=calibration.positions)
print(f"bond examples, {calibration.positions.sum():,} positions: expected calibration error {ece:.3f}")
""")
md(r"""
**`N` of the test movies, chosen by evidence.** The second solution's own later version fits each movie with
`N = 6` and with `N = 18` and compares the likelihoods, with prior odds from features that do not depend on `N`.
""")
co(r"""
n_choice = pd.read_csv(SECOND_DIR / "results" / "tables" / "n_selection.csv")
with_known = n_choice[n_choice.n_known.notna()]
print(f"movies with a known N: {int((with_known.n_sites == with_known.n_known).sum())} of {len(with_known)} right "
      f"({int((with_known.n_equal_odds == with_known.n_known).sum())} of {len(with_known)} with equal prior odds)")
blind_n = n_choice[n_choice.n_known.isna()].set_index("movie_id").n_sites
v1_n = main_answers.loc[blind_n.index, "n_binders"]
print(f"test movies: {int((blind_n == 18).sum())} with N = 18 by evidence | the v1 classifier, used by both submissions, "
      f"gives the same N in {int((blind_n == v1_n).sum())} of {len(blind_n)}")
second_viz.show(second_viz.n_selection())
""")
md(r"""
Two different methods, a random forest on features (v1) and a comparison of likelihoods, arrive at the same
`N` for the test movies. That is the best support we have for `N = 18`, a setting with no example.

**What it tells the experimentalist.** Twins with one setting of the experiment changed at a time show what a
single movie can resolve. To tell cutting from release in one movie, use up the LPS: more phage, more LPS or a
longer movie. To count bonds, film fast.
""")
co(r"""
second_viz.show(second_viz.atlas())
""")
md(r"""
## What Part 5 leaves us with

| | v6 (main) | Second solution |
|---|---|---|
| Strongest point | best bonds; one fit gives bonds and constants; each step measured from v0 | written separately; every step checked on simulated twins |
| LPS loss | `c(t)` from the bonds and the landings, BIC per movie | `c(t)` from the binding rate inside the model |
| Diffusion law | `1/D = k/D_anchor + c` | `D = D_anchor/(k + δ)`, the same law |
| `kon` C08/C09, expected 6 | 6.4 | 6.1 |
| Shared with the other | the v1 rule for the split and for `N` | the v1 rule for the split and for `N` |

Two programs, written separately, give the same bonds in 88 % of 56 million positions, the same constants movie by
movie and the same diffusion law. The differences between their scores on three movies are too small to rank them.
""")

# ======================================================================================= Part 6
md(r"""
---
# Part 6. How good are the answers?

There are six possible answers, so chance is 17 %. One real track of the submitted model shows what
56 % means.
""")
co(r"""
z = pd.read_csv(TABLES / "final_track.csv")
fig, ax = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw=dict(height_ratios=[1, 1.3], hspace=.4))
ax[0].plot(z.frame, z.step_um, lw=.7, color=GREY)
ax[0].plot(z.frame, z.step_um.rolling(25, center=True).mean(), lw=2, color="black")
ax[0].set(ylabel="step (µm)", title="All the model sees: how far the particle moves")
ok = z.true_bonds == z.decoded
ax[1].step(z.frame, z.true_bonds, where="post", lw=2.4, color=ORANGE, label="truth")
ax[1].step(z.frame, z.decoded, where="post", lw=1.4, color=BLUE, label=f"decoded ({FINAL})")
ax[1].set(xlabel="frame", ylabel="bonds", ylim=(.5, 7.4), yticks=range(1, 7),
          title=f"What it infers: {ok.mean():.0%} exactly right in this track")
ax[1].legend(frameon=False, ncol=2, fontsize=9, loc="upper left")
plt.show()
""")
co(r"""
b, s = pd.read_csv(TABLES / "final_by_k.csv"), json.load(open(TABLES / "final_scores.json"))
methods = pd.read_csv(TABLES / "bonds_by_method.csv")
fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.4))
ax[0].bar(b.k, b.exact, color=BLUE, label="exact")
ax[0].bar(b.k, b.within_1 - b.exact, bottom=b.exact, color=BLUE, alpha=.25, label="off by one")
ax[0].set(xlabel="true bonds", ylim=(0, 1.2), title="Accuracy by number of bonds")
ax[0].legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
q = b.dropna(subset=["D_drop_to_next"])
ax[1].plot(q.D_drop_to_next, q.exact, "o-", color=BLUE)
for r in q.itertuples():
    ax[1].annotate(f"k = {int(r.k)}", (r.D_drop_to_next, r.exact), xytext=(6, -11),
                   textcoords="offset points", fontsize=9)
ax[1].margins(.12)
ax[1].set(xlabel="drop in D to the next level", ylabel="exact", title="Errors grow where levels look alike")
reference = [("chance", 1 / 6), ("most frequent value", methods.exacto[1]), ("sliding-window rule", methods.exacto[2]),
             ("v6", s["exact"])]
ax[2].barh([r[0] for r in reference], [r[1] for r in reference], color=[GREY, GREY, GREY, BLUE])
for i, (_, v) in enumerate(reference):
    ax[2].text(v + .01, i, f"{v:.0%}", va="center", fontsize=9)
ax[2].set(xlim=(0, .7), title="Against simple rules")
ax[2].grid(axis="y", visible=False)
for a in (ax[0].yaxis, ax[1].xaxis, ax[1].yaxis, ax[2].xaxis):
    a.set_major_formatter(PercentFormatter(1))
plt.tight_layout()
print({k: round(v, 4) if k != "model" else v for k, v in s.items()})
""")
md(f"""
With one bond v6 gets {K.exact[1]:.0%} of the positions exactly right; with six, only {K.exact[6]:.0%}. Telling 5
from 6 bonds means seeing a {K.D_drop_to_next[5]:.0%} difference in a very noisy signal. When it is wrong, it is
almost always by one bond: **{SC["within_1"]:.1%} of the positions are within ±1**.

**Why not higher.** Part 5 gives three reasons to think that the limit is in the data, not in the method: twins
decoded with their true parameters score the same as the real movies; two programs written separately make the
same errors; and single changes of a bond are mostly invisible one by one, because one step scatters by about
100 % while neighbouring levels differ by 17 to 44 %.
""")
co(r"""
second_viz.show(second_viz.events())
events = second_viz.read_md_tables(SECOND_DIR / "results" / "tables" / "validation_events.md")[0]
display(events[events.events == "all"][["data", "decoder", "movies", "n_true", "precision", "recall", "f1"]].set_index("data"))
""")
md(r"""
A change of bond counts as seen when the decoded number changes in the same direction within three frames.
About four in five changes are not seen one by one, in the real movies and in their twins alike: the model
predicts its own resolution.
""")

# ======================================================================================= Part 7
md(r"""
---
# Part 7. What the data do not settle: `koff` versus `kdig`

A single track only shows their **sum**. Only digestion uses up LPS, and that leaves a trace: later in the
movie fewer phages land.
""")
co(r"""
a = pd.read_csv(TABLES / "landings.csv").rename(columns={"final_sobre_inicial": "ratio", "particulas": "phage",
                                                         "particula": "kind"})
a = a[a.lps == 1]
fig, ax = plt.subplots(figsize=(6.2, 3.4))
for kind, mk, c in (("9NA", "o", BLUE), ("P22", "s", ORANGE)):
    r = a[a.kind == kind]
    g = r.groupby("phage").ratio.median()
    ax.plot(g.index, g, mk + "-", color=c, label=kind)
    ax.plot(r.phage, r.ratio, mk, color=c, alpha=.25, ms=4)
ax.axhline(1, ls=":", color="black")
ax.set(xscale="log", xlabel="phage concentration", ylabel="landings, end / start",
       title="More phage, more LPS used up")
ax.set_xticks([.167, 1, 6], ["÷ 6", "reference", "× 6"])
ax.minorticks_off()
ax.legend(frameon=False)
plt.tight_layout()
""")
md(r"""
Turning that trace into a number for each movie is the weakest part of the work. We compared three ways of
splitting the sum on **simulated** movies, where the answer is known:
""")
co(r"""
s = pd.read_csv(TABLES / "split_comparison.csv")
x = np.arange(len(s))
fig, ax = plt.subplots(figsize=(6.8, 3.2))
for j, (p, c) in enumerate((("koff", GREY), ("kdig", BLUE))):
    ax.bar(x + (j - .5) * .36, s[p], .36, color=c, label=p)
    for i, v in enumerate(s[p]):
        ax.text(i + (j - .5) * .36, v + .01, f"{v:.2f}", ha="center", fontsize=8.5)
ax.set(xticks=x, xticklabels=s.method, ylabel="mean |log10 error|", title="Splitting koff + kdig, simulated movies")
ax.legend(frameon=False)
plt.tight_layout()
""")
md(r"""
Detecting the movies without digestion and using a fixed share of 64 % beat the neural estimator (NPE).
More simulations did not help the NPE: going from 14,000 to 30,000 changed only the third decimal. v6
starts from that 64 % and adjusts it where it detects LPS running out. In the examples this adjustment does
not beat the fixed share (Part 5.4); we keep it because it is the only part of the split that comes from the
data.

The share of each condition, by solution. v6 measures it where BIC detects the loss of LPS and pulls it halfway
towards 64 %. The second solution submits the rule of v1: 64 %, and zero in C04 and C12. Its own later version,
which we did not submit, measures the share from the loss of LPS and pools the movies of a condition.
""")
co(r"""
hierarchy = second_viz.read_md_tables(SECOND_DIR / "results" / "tables" / "hierarchy_v5.md")[0].set_index("class")
split = shares[["f_kdig_medida", "agotamiento_detectado", "f_kdig_usada"]].join(
    hierarchy[["p_zero", "prior_f_median"]].astype(float))
split.columns = ["v6: share measured", "v6: LPS loss detected", "v6: share submitted",
                 "second, later version: P(no digestion)", "second, later version: share"]
split.insert(3, "second: share submitted", np.where(split["v6: share submitted"] == 0, 0.0, 0.64))   # the v1 rule
x = np.arange(len(split))
fig, ax = plt.subplots(figsize=(10.4, 3.5))
detected = split["v6: LPS loss detected"].to_numpy(bool)
ax.plot(x[detected], split["v6: share measured"][detected], "o", color=BLUE, ms=7, label="v6, measured (loss detected)")
ax.plot(x[~detected], split["v6: share measured"][~detected], "o", mfc="white", color=BLUE, ms=7, label="v6, measured (loss not detected)")
ax.plot(x, split["v6: share submitted"], "_", color=BLUE, ms=18, mew=2.5, label="v6, submitted")
ax.plot(x, split["second: share submitted"], "_", color=ORANGE, ms=18, mew=2.5, label="second solution, submitted (rule of v1)")
ax.plot(x, split["second, later version: share"], "s", color=ORANGE, ms=6, mfc="white", label="second solution, later version (not submitted)")
ax.set(xticks=x, xticklabels=split.index, ylim=(-.05, 1.05), ylabel="share of kdig in koff + kdig",
       title="How much of the loss is digestion, by condition")
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(.5, -.14))
plt.show()
display(split.round(3))
""")
md(r"""
Three things to read in this figure:

- **Where LPS loss is detected, the two measurements say that about half of the loss is digestion**: between
  0.45 and 0.73 in v6, and between 0.45 and 0.59 in the later version of the second solution. The 64 % taken from
  the examples is at the upper end.
- **C12 does not digest.** The second solution's later analysis gives it a probability of 0.998, and the one
  example of that condition has a true `kdig = 0`.
- **C04 is a bet.** Both submissions answer `kdig = 0` for C04, from the rule of v1. Neither measurement confirms
  it: v6 does not detect the loss there, and the second solution's later analysis gives C04 a share of about a half.
  If C04 does digest, `kdig` of its ten movies is wrong in both submissions.

**The split is an informed estimate, not a measurement.** The 64 % comes from the example movies, and the rule
"no digestion in C04 and C12" rests on a single example, of C12. Without using the movie being scored, the v5
error rises from 0.09 to 0.30 for `koff` and from 0.03 to 0.54 for `kdig`.
""")

# ======================================================================================= Part 8
md(r"""
---
# Part 8. Limitations, files, takeaways

## Limitations

- **Few answers.** Only 6 of 156 movies come with answers, all with `N = 6` and one frame per second. We cannot
  measure our error for `N = 18`, high noise or other frame times. Small differences measured on three movies are
  not conclusive.
- **`koff` and `kdig` separately are an estimate.** Their sum is measured well. Their errors in the tables are
  optimistic, because the split uses the same example movies.
- **"C04 and C12 do not digest"** rests on a single example, of C12. For C04 it is a bet (Part 7).
- **Measuring the split from the loss of LPS did not beat the fixed 64 %** in the examples.
- **The diffusion law is empirical.** It fits, and two programs measure the same offset per movie, but we do not
  know where the offset comes from.
- **High bond numbers** are hard to separate, above all `k = 5` and `k = 6`, and all of `N = 18`.
- **Outside C08, the comparisons between conditions** come out alike in v5 and v6, or slightly better in v5.
- **The two solutions are not fully independent.** They share the v1 rule for the split and for `N` of the test
  movies. Their agreement supports the bonds, `kon`, the sum and `D_anchor`; it says nothing about the split.

## Files

| Path | Content |
|---|---|
| `v6_hmm/resultados/params_data.csv`, `params_test.csv` | constants and `N` of the main solution |
| `v6_hmm/resultados/bonds_data.zip`, `bonds_test.zip` | its bonds: one CSV per movie with `track_id, frame, bonds` |
| `v6_hmm/visor/visor_v6.html` | interactive viewer of the v6 fit; download it and open it in a browser |
| `lps_depletion_hmm/v3c_submission/resultados/` | the same files for the second solution |
| `lps_depletion_hmm/docs/08-results.md`, `results/tables/` | the checks of the second solution, with the tables behind them |
| `v0_hmm/`, `v1_hmm/`, `v2_hmm/`, `v5_hmm/` | earlier versions; v6 starts from their results |
| `tested_models/` | the other models, each with its own code and results |
| `summary/data/`, `summary/scripts/` | the small tables of this notebook and the scripts that write them |

## Takeaways

1. **Measure before modelling.** Two assumptions, the diffusion law and constant LPS, turned out to be
   wrong, and correcting them fixed clear errors in `D_anchor` and `kon`.
2. **A physical model did better than trained ones** here, where only three movies show the true bonds.
3. **Checks without answers matter.** The examples could not tell our best models apart; comparing
   conditions showed which one failed.
4. **Two programs are better than one.** Written separately, they agree on the bonds, the constants and the
   diffusion law, and they fail in the same places: the limit is in what the motion carries.
""")


def hand_written_cells():
    # The cells written by hand, without their own title cell.
    if HAND_WRITTEN is not None:
        cells = nbf.read(HAND_WRITTEN, as_version=4).cells
        if cells and cells[0].cell_type == "markdown" and cells[0].source.lstrip().startswith("# Single-bond kinetics"):
            cells = cells[1:]
        return cells, HAND_WRITTEN.name
    return [c for c in nbf.read(NOTEBOOK, as_version=4).cells if "generated" not in c.metadata.get("tags", [])], NOTEBOOK.name


if __name__ == "__main__":
    from nbclient import NotebookClient

    assert os.environ.get("P1_DATOS"), "set P1_DATOS to the public/ folder of the dataset"
    hand_written, source = hand_written_cells()
    headings = [re.match(r"# Part (\d+)\. (.+)", line) for c in hand_written if c.cell_type == "markdown"
                for line in c.source.splitlines()]
    hand_parts = [m.group(2).strip() for m in headings if m]
    assert [int(m.group(1)) for m in headings if m] == list(range(1, len(hand_parts) + 1)) and len(hand_parts) >= 2, hand_parts
    shift = len(hand_parts) - 2
    generated = [renumber(c, shift) for c in C]
    if "Training" in hand_parts:
        generated.insert(1, bridge_cell(hand_parts, source))
    # the last hand-written cell announces its own next part: point it at the part that follows here
    last = next(c for c in reversed(hand_written) if c.cell_type == "markdown")
    last.source = re.sub(r"\*\*Next, Part \d+:\*\*.*\Z", f"**Next, Part {len(hand_parts) + 1}:** the model we submit, v6. It adds LPS that "
                         "runs out and own rates for each particle. We fit it to a real movie and compare its bonds with the truth.",
                         last.source, flags=re.S)

    nb = nbf.v4.new_notebook(cells=[title_cell(hand_parts), *INTRO, *hand_written, *generated])
    nb.metadata.kernelspec = dict(display_name="Python 3", language="python", name="python3")
    NotebookClient(nb, timeout=1800, resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(nb, NOTEBOOK)
    print(f"written {NOTEBOOK.name}: {len(hand_written)} hand-written cells from {source} (Parts 1 to {len(hand_parts)}: "
          f"{', '.join(hand_parts)}) and {len(generated) + 1 + len(INTRO)} generated cells (Parts {len(hand_parts) + 1} to {len(hand_parts) + len(GENERATED_PARTS)})")
