# -*- coding: utf-8 -*-
"""Builds and runs summary/summary_2.11.ipynb. It only reads the small tables of summary/data/ and the
params_*.csv of each model, so it runs without the 600 MB dataset.

    python3 summary/scripts/build_notebook.py

The final model is the row `v6` of summary/data/model_comparison.csv. While that row is missing, the
notebook shows v5 in its place and marks every v6 number as PENDING-V6."""
import json
from pathlib import Path

import nbformat as nbf
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
T = pd.read_csv(HERE / "data" / "model_comparison.csv").set_index("model")
READY = "v6" in T.index
SC = json.loads((HERE / "data" / "final_scores.json").read_text())
assert SC["model"] == ("v6" if READY else "v5"), "run final_model_tables.py for the final model"
PEND = "**PENDING-V6**"


def v6(col, fmt="{:.3f}"):
    return fmt.format(T.loc["v6", col]) if READY else PEND


C = []
md = lambda t: C.append(nbf.v4.new_markdown_cell(t.strip("\n")))
co = lambda t: C.append(nbf.v4.new_code_cell(t.strip("\n")))

md(f"""
# Single-bond kinetics from bacteriophage diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

What the challenge asks, what the data say before any model, every model we tried, why we chose the
final one, and what these data cannot answer.

| | |
|---|---|
| **Main solution** | `v6_hmm/`: 150 movies, 56,212,606 positions |
| **Second solution** | `tested_models/lps_depletion_hmm/`: separate code, same physics |
| **Earlier versions** | `v0_hmm/`, `v1_hmm/`, `v2_hmm/`, `v5_hmm/` |
| **Other models tried** | `tested_models/` |
| **Bonds, exactly right** | {v6("bonds_exact", "{:.1%}")} on the three example movies with known bonds |

The notebook reads small tables from `data/` and runs without the 600 MB dataset.
""" + ("" if READY else """
> **Draft.** The final v6 run is in progress. Figures show v5 where v6 will go, and missing numbers are
> marked PENDING-V6.
"""))

co(r"""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from matplotlib.ticker import PercentFormatter
from IPython.display import Image, Video, display

D, ROOT = Path("data"), Path("..")
plt.rcParams.update({"figure.dpi": 110, "font.size": 10, "axes.grid": True, "grid.alpha": .25,
                     "axes.spines.top": False, "axes.spines.right": False})
GREY, BLUE, ORANGE = "#8a8a8a", "#1a3fa0", "#f47230"
models = pd.read_csv(D / "model_comparison.csv").set_index("model")
FINAL = "v6" if "v6" in models.index else "v5"
SECOND = "v3c"
def colour(m):
    return BLUE if m == FINAL else ORANGE if m == SECOND else GREY
print("final model shown:", FINAL)
""")

md(r"""
---
## 1. The problem

A phage (9NA or P22) lands on a lipid bilayer that carries LPS, binds it with its tailspikes and
**diffuses while bound**. At any moment it holds `k` bonds, from 1 to `N`. More bonds means slower
motion, and motion is all we see.

For each of 150 movies we must give:

1. the number of bonds **at every position of every track**;
2. four constants: `kon`, `koff`, `kdig` and `D_anchor`.

The hard part is that `koff` (the bond releases) and `kdig` (the tailspike cuts the LPS) **look the same
in a track**: one bond fewer. The only difference is that cutting uses up LPS.
""")
co('display(Image("figures/phage_schematic.png", width=620))')
co('display(Video("figures/particle_track.mp4", embed=True, width=620))')
md(r"""
A real particle. The right panel shows its true bonds: it slows down when it gains bonds and speeds up
when it loses them. The true bonds exist **only in 3 example movies**; in the 150 movies we submit, they
have to be inferred.
""")

md(r"""
---
## 2. What the data say before any model

### Bonds form and break one at a time

In the example movies we counted how often a particle gains or loses a bond at each `k`. In a
birth–death process the gain is proportional to the free sites, `N − k`, and the loss to the bonds held,
`k`. Divided by those numbers, both curves should be flat.
""")
co(r"""
e = pd.read_csv(D / "ladder.csv").rename(columns={"sube_por_sitio_libre": "gain_per_free_site",
                                                  "baja_por_enlace": "loss_per_bond"})
fig, ax = plt.subplots(figsize=(6, 3.4))
ax.plot(e.k, e.gain_per_free_site, "o-", color=BLUE, label="gain / (N − k)")
m = e.k > 1
ax.plot(e.k[m], e.loss_per_bond[m], "o-", color=ORANGE, label="loss / k")
ax.plot(e.k[~m], e.loss_per_bond[~m], "o", mfc="white", color=ORANGE)
ax.annotate("k = 1: losing the last bond\nends the track, so it is not seen", (1, e.loss_per_bond[0]),
            xytext=(12, 6), textcoords="offset points", fontsize=8)
ax.set(xlabel="bonds k", ylabel="probability per frame", ylim=(0, None),
       title="Rates per free site and per bond")
ax.legend(frameon=False)
plt.tight_layout()
""")
md(r"""
The loss is flat, as expected. The gain drifts by about 17 % between `k = 1` and `k = 5`. One reason is
that particles do not share the same rates: those that reach high `k` tend to be the ones that bind
faster. The final model includes this variation.

### The diffusion law in the statement does not quite hold

The statement suggests `D = D_anchor / k`. If that were exact, `k · D(k)` would be constant. We measured
it on stretches where the **true** number of bonds does not change.
""")
co(r"""
k = pd.read_csv(D / "diffusion_kD.csv")
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.4))
for (p, g), c in zip(k.groupby("pelicula"), (BLUE, ORANGE, GREY)):
    ax[0].plot(g.k, g.D, "o-", color=c, label=p)
    ax[0].plot(g.k, g.D.iloc[0] / g.k, ":", color=c, lw=1)
    ax[1].plot(g.k, g.kD, "o-", color=c, label=p)
ax[0].set(xlabel="bonds k", ylabel="D (µm²/s)", title="Measured D(k); dotted: D(1)/k")
ax[1].set(xlabel="bonds k", ylabel="k · D(k)", title="Flat if D = D_anchor/k were exact")
ax[0].legend(frameon=False, fontsize=8)
plt.tight_layout()
""")
md(r"""
`k · D(k)` rises **14 to 23 %** from `k = 1` to `k = 6` in all three movies. A constant drag added to the
anchors describes it well, within 0.4 to 3.0 %:

`1 / D(k) = k / D_anchor + c`

With this law `D_anchor` comes out right **without any calibration factor**. Three analyses in this
repository, written separately, arrived at the same form. It is an empirical law: we did not derive it.
""")

md(r"""
---
## 3. The final model

A **hidden Markov model** fitted to each movie on its own. The hidden state is the number of bonds; the
observation is the step of the particle between frames.
""")
co('display(Image("figures/hmm_schematic.png", width=680))')
md(r"""
| Piece of the model | Why it is there | Since |
|---|---|---|
| Exact transitions, `expm(Q·dt)` | a particle can change by two bonds between frames | v0 |
| Missing frames | most tracks skip some frames while the particle keeps moving | v0 |
| Leaving the surface counts as data | tracks end when the last bond is lost | v0 |
| Own diffusion scale for each particle | the statement says particles differ by about ±20 % | v2 |
| Corrected diffusion law | measured in section 2 | v5 |
| **LPS runs out during the movie, c(t)** | the challenge asks for `kon` at the start, when LPS is full | **v6** |
| **Own rates for each particle** | same ±20 % variation, now in the rates | **v6** |

**What is trained?** The HMM is not trained on examples. It is fitted to each movie by maximum likelihood
and **never reads the true bonds**. Known answers enter in three places:

- a random forest, trained on the 75 movies with a known condition, finds which test movies have `N = 18`
  and which do not digest LPS;
- the split between `koff` and `kdig` is scaled with the example movies (section 7);
- the diffusion law was chosen by looking at the three movies with known bonds.
""")

md(r"""
---
## 4. Every model we tried

All of them are scored on the same three real movies with known bonds.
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
later variant reached 54.5 %, but only on simulated movies.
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
print(models.loc[show, P].assign(mean=models.loc[show, P].mean(axis=1)).round(4).to_string())
""")
md(r"""
The errors come from **three movies**, and `koff` and `kdig` look better than they are because their split
uses those same movies.
""")

md(r"""
---
## 5. Why the final model: a test that uses no answers

`kon` includes the LPS concentration (confirmed by the authors of the dataset). Conditions that differ in
one known setting therefore tell us what ratio to expect. For example, C08 has **6 times** the LPS of C09,
so its `kon` should be 6 times larger.
""")
co(r"""
cond = pd.read_csv(D / "movie_conditions.csv").set_index("movie_id").condition_id
pairs = [("C08", "C09", 6, "C08/C09\n6× LPS"), ("C15", "C09", 1 / 6, "C15/C09\nLPS ÷ 6,\n6× phage"),
         ("C13", "C09", 1, "C13/C09\n6× phage"), ("C10", "C09", 1, "C10/C09\nfast frames"),
         ("C11", "C09", 1, "C11/C09\nslow frames")]
show = [m for m in ("v2", "v5", "v6", "v3c") if m in models.index]
kon = {m: pd.read_csv(ROOT / models.params_dir[m] / "params_data.csv").set_index("movie_id").kon for m in show}
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw=dict(width_ratios=[1.5, 1]))
shade = {"v2": "#c9c9c9", "v5": BLUE if FINAL == "v5" else GREY, "v6": BLUE, "v3c": ORANGE}
rows = {}
for j, m in enumerate(show):
    g = 10 ** np.log10(kon[m]).groupby(cond).mean()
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
plt.savefig("figures/kon_between_conditions.png", dpi=200, bbox_inches="tight")
print(pd.DataFrame(rows, index=[f"{a}/{b}" for a, b, _, _ in pairs]).assign(
    expected=[round(p[2], 3) for p in pairs]).round(3).to_string())
""")
md(f"""
**v5 fails where LPS runs out.** It treats LPS as constant, so it returns an average of the movie instead
of `kon` at the start. In C08 it gives a ratio of 3.1 instead of 6, and one replica falls far below the
other four.

**The models that follow the LPS, c(t), fix it.** {"v6 gives 6.4" if READY else PEND} and the second solution 6.1, and the outlying
replica of C08 joins the others.

**The test is not one-sided.** In the other four comparisons v5 is as close to the expected value as v6, or
slightly closer. But there v6 is never more than 17 % off, while v5 misses C08 by half. These ratios are evidence, not a measured error: the statement
warns that conditions can also differ in unknown ways.

**Why v6 is the main solution**

1. It has the best bond accuracy of all our models and corrects the one clear failure of v5.
2. It is a single model that grows step by step from v0, so each change can be explained and measured.
3. The second solution has its own code, also models c(t) and recovers the same factor of 6. The two are
   not fully independent: both start from the `koff`/`kdig` rule of v1, and v6 was written with the other
   estimator already known. **The second solution is slightly better on
   `kon` and `D_anchor` in the examples**, and slightly worse on bonds; we submit it alongside.
""")

md(r"""
---
## 6. How good is 56 %?

There are six possible answers, so chance is 17 %. One real track shows what the number means.
""")
co(r"""
z = pd.read_csv(D / "final_track.csv")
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
b, s = pd.read_csv(D / "final_by_k.csv"), json.load(open(D / "final_scores.json"))
fig, ax = plt.subplots(1, 2, figsize=(9.8, 3.4))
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
for a in (ax[0].yaxis, ax[1].xaxis, ax[1].yaxis):
    a.set_major_formatter(PercentFormatter(1))
plt.tight_layout()
print({k: round(v, 4) if k != "model" else v for k, v in s.items()})
""")
K = pd.read_csv(HERE / "data" / "final_by_k.csv").set_index("k")
md(f"""
With one bond {"" if READY else "v5 "}gets {K.exact[1]:.0%} of the positions exactly right; with six, only
{K.exact[6]:.0%}. Telling 5 from 6 bonds means seeing a {K.D_drop_to_next[5]:.0%} difference in a very
noisy signal. When it is wrong, it is almost always by one bond: **{SC["within_1"]:.1%} of the positions
are within ±1**.
""")

md(r"""
---
## 7. What the data do not settle: `koff` versus `kdig`

A single track only shows their **sum**. Only digestion uses up LPS, and that leaves a trace: later in the
movie fewer phages land.
""")
co(r"""
a = pd.read_csv(D / "landings.csv").rename(columns={"final_sobre_inicial": "ratio", "particulas": "phage",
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
splitting the sum on simulated movies, where the answer is known:
""")
co(r"""
s = pd.read_csv(D / "split_comparison.csv")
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
not beat the fixed share; we keep it because it is the only part of the split that comes from the data.

**The split is an informed estimate, not a measurement.** The 64 % comes from the example movies, and the
rule "no digestion in C04 and C12" rests on a single example. Without using the movie being scored, the
v5 error rises from 0.09 to 0.30 for `koff` and from 0.03 to 0.54 for `kdig`.
""")

md(r"""
---
## 8. Limitations

- **Few answers.** Only 6 of 156 movies come with answers, all with `N = 6` and one frame per second.
- **`koff` and `kdig`** are separated by an estimate (section 7).
- **The diffusion law is empirical.** It fits, but we do not know where its constant comes from.
- **High bond numbers** are hard to separate, above all `k = 5` and `k = 6`, and all of `N = 18`.

## 9. Files

| Folder | Content |
|---|---|
| `v6_hmm/` | main solution: code and answers |
| `tested_models/lps_depletion_hmm/` | second solution |
| `v0_hmm/`, `v1_hmm/`, `v2_hmm/`, `v5_hmm/` | earlier versions; v6 starts from their results |
| `tested_models/` | the other models, each with its own code and results |
| `summary/scripts/` | scripts behind the figures and tables |

## 10. Takeaways

1. **Measure before modelling.** Two assumptions, the diffusion law and constant LPS, turned out to be
   wrong, and correcting them fixed clear errors in `D_anchor` and `kon`.
2. **A physical model did better than trained ones** here, where only three movies show the true bonds.
3. **Checks without answers matter.** The examples could not tell our best models apart; comparing
   conditions showed which one failed.
""")

if __name__ == "__main__":
    from nbclient import NotebookClient
    nb = nbf.v4.new_notebook(cells=C)
    nb.metadata.kernelspec = dict(display_name="Python 3", language="python", name="python3")
    NotebookClient(nb, timeout=300, resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(nb, HERE / "summary_2.11.ipynb")
    print("written", len(C), "cells; v6", "ready" if READY else "PENDING")
