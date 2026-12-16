# Single bond kinetics from bacteriophage particle diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

Code: https://github.com/willymenacho/Single_bond_kinetics · Notebook: `resumen/resumen_2.11.ipynb`

**Team:** Willy Menacho (lead) — UMSS site. *(co-authors to be added before submitting)*

---

## The problem

A phage lands on a supported lipid bilayer, binds LPS with its tailspikes and diffuses while
bound. It holds `k` bonds at a time, from 1 to `N`. The only observable is position: with `k`
bonds it diffuses as `D_anchor / k`. For 150 movies we must report **the number of bonds at
every position of every track**, plus four constants per movie: `kon`, `koff`, `kdig`,
`D_anchor`.

The hard part is physical, not computational: **`koff` (the bond releases intact) and `kdig`
(the tailspike cleaves the LPS) remove a bond in exactly the same way.** A single trajectory
cannot tell them apart.

## What we did

**1. We measured the model before assuming it.** Using the three example movies with ground
truth, we counted up and down transitions at each bond number. Dividing by `(N − k)` and by
`k` gives two flat curves, which confirms a birth–death process and yields `N` from where the
up-rate reaches zero — two linear regressions, no fitting. We also found a bias that matters:
when a particle with one bond loses it, the track **ends**, so that transition is never seen
inside a track. Ignoring it drags `koff + kdig` towards zero, so we model the exit as data.

**2. A hidden Markov model per movie.** The hidden state is the bond count, the observation is
the frame-to-frame step. Decisions that each changed the result measurably: `expm(Q·dt)`
instead of `I + Q·dt`, because ±2-bond jumps between frames do occur (0.04 %); gaps handled as
`exp(Q·s·dt)`, since 87 % of tracks miss frames and the particle keeps diffusing through them;
Baum–Welch rather than hard assignment, which collapses to 1.8 % accuracy; and a **per-particle
diffusion scale**, marginalised over a grid, because the challenge states each particle draws
its own rates (±20 %). We fitted `sigma_D` per movie and got a median of 0.167, matching that
statement. **The fit never reads the `bonds` column.**

**3. Three versions.** v0 is the HMM. v1 decides how to split `koff`/`kdig` and which test
movies have `N = 18`, using a random-forest condition classifier (98.7 % on the kdig-zero
group, leave-one-out). v2 adds the per-particle scale and an exact M-step that maximises the
`expm` likelihood; the previous version counted net jumps per frame, which lost cancelling
transitions and biased every rate low. All 156 movies converge; the whole run takes 14 minutes
on 76 cores.

## Results

Scored with the organisers' `score.py` on the example movies:

| | v0 / v1 | **v2** |
|---|---|---|
| Bonds, exactly right | 0.481 | **0.550** |
| Bonds, mean absolute error | 0.596 | **0.487** |
| `kon`, mean \|log10\| error | 0.141 | **0.024** |
| `koff + kdig`, mean \|log10\| error | 0.095 | **0.029** |
| `D_anchor`, mean \|log10\| error | 0.046 | **0.018** |

**What is "trained" here.** Three different things, and only one is training in the usual sense.
The HMM is **not** trained on examples: it is fitted to each movie on its own by maximum
likelihood (Baum–Welch), using only that movie's trajectories and never seeing a true bond
count — unsupervised, so it cannot overfit answers it never reads. The one conventionally
trained model is a random forest that identifies the experimental condition of a movie from 21
features, used only for two discrete decisions (`N` and which movies have `kdig = 0`). Finally,
three calibration factors come from the three movies with known constants, always evaluated
leave-one-out. This matters because only 3 of 156 movies have answers: a generative model fitted
per movie works at that ratio, a supervised predictor would not.

**Is 55 % good?** Three comparisons answer it. Chance is 17 %, since there are six possible
answers. A sliding-window diffusion rule gives 41 %. And the ceiling: for each example movie we
simulated a twin **with its own fitted parameters**, same track count and duration, where the
truth is known and the model is correct by construction — the best achievable is **58.9 %**. We
reach **93 % of that ceiling**.

That simulation gives a second, more interesting result. On the simulated twins the fit recovers
its own parameters to within **2 %**, with no calibration. On the real movies we need an 18 %
correction. That gap is not estimator bias — it is a direct measure of **what our model does not
capture about the real data**: LPS depletion, and per-particle variation in the rates, not only
in diffusion.

The errors fall exactly where physics forces them. Accuracy is 72 % at one bond and 22 % at
six, tracking the shrinking diffusion gap between neighbouring states: 50 % between 1 and 2
bonds, but only 17 % between 5 and 6. When we are wrong we are almost always off by one:
**96.3 % within ±1**.

## What we could not solve, and how we know

We looked for the signature of digestion three ways, because only `kdig` consumes LPS.

**It is there.** With six times more phage, landings at the end of a movie drop to 62 % of the
start; with few phage they stay flat. The trend is monotone and holds for both 9NA and P22.
Digestion is real and leaves a trace.

**But two routes to exploit it failed.** Comparing conditions we believe do not digest against
an otherwise identical one separates them strongly — in the *opposite* direction to depletion,
because it tracks how far the movie is from equilibrium, set by the total loss rate. And
correcting `kon` by extrapolating to the start of the movie made the error worse, 0.016 to
0.065; the worst case was the movie with `kdig = 0`, where there is nothing to extrapolate.

So the `koff`/`kdig` split in our submission is an **informed bet**, not a measurement, and we
label it as such. Closing it needs the `c(t)` equation from the simulator, which we have asked
the organisers for.

## Limitations

`c(t)` is not modelled, so `kon` is slightly low where depletion is strong. The calibration
factors come from three example movies. `kdig = 0` for conditions C04 and C12 rests on a single
example. One open question with the organisers: whether the scored `kon` includes the LPS
concentration — the statement defines `c` relative to each movie's start, which suggests it
does, and our estimates scale with LPS as 5.07× and 0.18× against the expected 6× and 0.167×.

## Deliverable

`v2_hmm/resultados/` — 150 movies, 56,212,606 positions, no missing values, bonds within
`[1, N]`. Reproducible with three commands; the notebook rebuilds every figure and number.
