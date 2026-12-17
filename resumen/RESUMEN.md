# Single bond kinetics from bacteriophage particle diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

Code: https://github.com/willymenacho/Single_bond_kinetics · Notebook: `resumen/resumen_2.11.ipynb`

---

## The problem

A phage lands on a supported lipid bilayer, binds LPS with its tailspikes and diffuses while
bound. It holds `k` bonds at a time, from 1 to `N`. The only observable is position: with `k`
bonds the challenge states it diffuses as `D_anchor / k` — a law we ended up measuring, and
correcting. For 150 movies we must report **the number of bonds at
every position of every track**, plus four constants per movie: `kon`, `koff`, `kdig`,
`D_anchor`.

The hard part is physical, not computational: **`koff` (the bond releases intact) and `kdig`
(the tailspike cleaves the LPS) remove a bond in exactly the same way.** A single trajectory
cannot tell them apart.

## What we did

**1. We measured the model before assuming it.** Using the three example movies with ground
truth, we counted up and down transitions at each bond number. Divided by `k`, the down-rate is
flat (0.0089–0.0092 across movies), as a birth–death process requires. Divided by `(N − k)`, the
up-rate is close to flat but drifts about 17 % from `k = 1` to `k = 5`, so the birth–death form
is well supported on the way down and only approximate on the way up. Its intercept still yields
`N` from where the up-rate reaches zero — two linear regressions, no fitting. We also found a
bias that matters:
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

**3. Four versions.** v0 is the HMM. v1 decides how to split `koff`/`kdig` and which test
movies have `N = 18`, using a random-forest condition classifier (98.7 % on the kdig-zero
group, leave-one-out). v2 adds the per-particle scale and an exact M-step that maximises the
`expm` likelihood; the previous version counted net jumps per frame, which lost cancelling
transitions and biased every rate low.

**4. We tested the diffusion law, and it failed.** Everything rests on `D = D_anchor / k`, so we
measured it: MSD over segments of constant *true* bond count, fitted against lag to separate
diffusion from any constant term. If the law held, `k·D(k)` would be constant. It rises **14–23 %
from `k = 1` to `k = 6`** in all three movies, and survives requiring segments of 5, 10 or 20
frames, so it is not a selection effect. A friction-in-series form, `1/D(k) = k/D_anchor + c`,
fits to within 0.4–3.0 %. v5 uses it. It costs **the same five parameters**, so the likelihoods
are directly comparable — and it wins on **6 of 6** example movies, by a median of 30.3.

The payoff is that `D_anchor` now comes out right **with no calibration at all**: 0.665, 0.630 and
0.401 against a truth of 0.668, 0.608 and 0.401. The calibration factor for `D_anchor` falls from
**1.22 to 0.99**. That factor was never estimator bias — it was this wrong law.

All 156 movies converge in v2 and 155 of 156 in v5; the whole run takes 14 to 29 minutes on 76 to
120 cores.

## Results

Scored with the organisers' `score.py` on the example movies:

| | v0 / v1 | v2 | **v5** |
|---|---|---|---|
| Bonds, exactly right | 0.481 | 0.550 | **0.558** |
| Bonds, mean absolute error | 0.596 | 0.487 | **0.475** |
| `kon`, mean \|log10\| error | 0.141 | 0.024 | **0.022** |
| `koff + kdig`, mean \|log10\| error | 0.095 | 0.029 | **0.028** |
| `D_anchor`, mean \|log10\| error | 0.046 | 0.018 | **0.006** |

**And the calibration goes away.** v2 corrected its estimates with three factors taken from the
example movies. Under the new law those factors come out at 1.05 / 1.07 / 0.99, and with three
movies **none is distinguishable from 1** (t = 1.3, 1.7 and −0.9): there is no detectable bias left
to correct, so applying a factor only adds the noise of estimating it. Dropping them improves every
one of the three (`kon` 0.034 → 0.022, the sum 0.031 → 0.028, `D_anchor` 0.011 → 0.006), and the
mean error over the four scored rates falls **15 %** below v2.

That is worth more than the numbers. **v5 uses the example movies for nothing at all** — not for
the emission, not for a factor — so measuring our error on them is honest without leaving any out.
Three of 156 movies have answers; the less weight they carry, the better.

**What is "trained" here.** Three different things, and only one is training in the usual sense.
The HMM is **not** trained on examples: it is fitted to each movie on its own by maximum
likelihood (Baum–Welch), using only that movie's trajectories and never seeing a true bond
count — unsupervised, so it cannot overfit answers it never reads. The one conventionally
trained model is a random forest that identifies the experimental condition of a movie from 21
features, used only for two discrete decisions (`N` and which movies have `kdig = 0`). Finally,
v2 also needed three calibration factors taken from the three movies with known constants; **v5
needs none**. This matters because only 3 of 156 movies have answers: a generative model fitted per
movie works at that ratio, a supervised predictor would not.

**Is 56 % good?** Chance is 17 %, since there are six possible answers, and a sliding-window
diffusion rule gives 41 %. We also simulated a twin of each example movie **with its own fitted
parameters**, same track count and duration; on those twins the decoder reaches **58.9 %**. That
number is **not a ceiling for the problem**: the twins are generated by the same model we then
fit, so it measures the decoder's self-consistency — how much of the bond count is recoverable
when the model is exactly right. It bounds what *this* model can do, not what the data allow.

The twins did give one decisive result. On them the fit recovered its own parameters to within
**2 %** with no calibration, while the real movies needed an 18–22 % correction. That gap could not
be estimator bias; it had to be model error. Chasing it is what led to the diffusion law, and in v5
the correction needed for `D_anchor` is down to **1 %**.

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

**`1/D(k) = k/D_anchor + c` is empirical.** It fits the measured points to within 0.4–3.0 % and
removes the `D_anchor` calibration, but we have not derived it, and `c` has no independent
measurement: it comes out of the fit, between 0.13 and 1.61 across movies, with no clear dependence
on frame time. A constant drag in series with the anchors is a plausible reading, not a
demonstrated one. What is solid is the negative result — `D_anchor / k` is wrong, measured against
known bond counts — and that assuming it costs accuracy.

`c(t)` is not modelled. We attributed the `kon` calibration to LPS depletion; that attribution is
not established, and part of it may be the emission error above or per-particle heterogeneity in
the rates. The calibration factors come from three example movies. `kdig = 0` for conditions C04
and C12 rests on a single example.

**The `kon` we report is the effective binding frequency at the start of each movie**,
r_on = k_on · [LPS], so it includes the LPS concentration of its condition and is not divided by
`rel_lps_conc`. The authors of the dataset confirmed this reading, and our estimates scale with LPS
as 4.7× and 0.17× (median per condition) against the expected 6× and 0.167×.

**The cross-condition control fails at high LPS.** Since `kon` scales with LPS, the conditions
give a check that uses no answers: C08 has six times the LPS of C09, so their `kon` should differ
by 6×. We get 3.1. The five C08 replicas also scatter far more than any other condition — 0.34 in
log10 against a median of 0.07 — one of them by a factor of 5 against its own replicas. We read
this as the statement asking for `kon` at the movie's start (c = 1) while our estimate behaves more
like an average over the recording, and C08 is exactly where LPS depletes. An estimator that models
the depletion explicitly reaches 6.1 on this control; it is kept in this repository on branch
`entrega-v3c`. The effect is confined to the conditions where LPS varies: about 10 of the 150
movies, plus 5 in `test/` with the same signature. Without C08, the same control favours the
version submitted here.

## Deliverable

`v5_hmm/resultados/` — 150 movies, 56,212,606 positions, no missing values, bonds within
`[1, N]`. Reproducible with three commands; the notebook rebuilds every figure and number.
`v2_hmm/resultados/` keeps the previous submission for comparison.
