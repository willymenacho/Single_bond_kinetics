# Counting phage–LPS bonds from motion alone

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

Code: https://github.com/willymenacho/Single_bond_kinetics · Notebooks in `summary/`: `01_development_v6.ipynb` (how the main solution is built), `02_inference_v6.ipynb` (one test movie, step by step), `03_evaluation.ipynb` (every model and the two solutions), `04_new_movie.ipynb` (use it on a new file), `05_interactive.ipynb` (explore by hand)

## The problem

A phage lands on a lipid bilayer, binds its LPS and diffuses while bound. The more bonds it holds, the slower
it moves, and motion is all we see. For 150 movies we must give the number of bonds at every position of
every track, plus four constants per movie: `kon`, `koff`, `kdig` and `D_anchor`.

The hard part is that releasing a bond (`koff`) and cutting the LPS (`kdig`) look the same in a track. Only
cutting uses up LPS.

## Our approach

We fit a **hidden Markov model to each movie**. The hidden state is the number of bonds; the observation is
the step of the particle between frames. The fit never reads the true bonds, which exist for only three
movies.

We built it in steps, measuring each one:

- **v0** is the basic model. It handles missing frames, and treats the end of a track as a lost last bond.
- **v1** finds which test movies have `N = 18` and which do not digest LPS, with a random forest trained on
  the movies with a known condition.
- **v2** gives each particle its own diffusion scale and fits the rates exactly. Bonds rise from 48 % to 55 %.
- **v5** corrects the diffusion law. The statement suggests `D = D_anchor / k`, but `k·D(k)` rises 14 to 23 %
  with the number of bonds. We use `1/D = k/D_anchor + c`, and `D_anchor` needs no calibration.
- **v6, our main solution,** also follows how LPS runs out during the movie and gives each particle its own
  rates.

We also tried an LSTM, a free HMM whose number of states is chosen by BIC, an HMM whose steps depend on
pairs of states, and a neural estimator of `koff` and `kdig`. None did better.

## Results

Scored with the organisers' `score.py` on the example movies. Constants show the mean |log10| error.

| | v0 | v2 | v5 | **v6 (main)** | v3c (second) |
|---|---|---|---|---|---|
| Bonds, exactly right | 48.1 % | 55.0 % | 55.8 % | **56.5 %** | 56.0 % |
| `kon` | 0.141 | 0.024 | 0.022 | 0.016 | **0.011** |
| `koff` | 0.290 | 0.102 | 0.087 | 0.090 | **0.081** |
| `kdig` | 0.707 | **0.027** | 0.030 | 0.033 | 0.038 |
| `D_anchor` | 0.046 | 0.018 | 0.006 | 0.005 | **0.004** |
| `kon` ratio C08/C09, expected 6 | 0.9 | 3.1 | 3.1 | 6.4 | **6.1** |

Chance is 17 %, since there are six possible answers, and a sliding-window rule gives 41 %. In v6, 97.2 % of the
positions are within one bond of the truth. Most errors are between neighbouring levels with similar
diffusion: between 5 and 6 bonds it changes by only 17 %.

## Why v6

The examples cannot separate our best models: they are nearly tied on three movies. So we used a test that
needs no answers. `kon` includes the LPS concentration, so condition C08, with six times the LPS of C09, should
give a `kon` six times larger. **v5 gives 3.1**, because it averages over a movie in which LPS runs out. Models
that follow the LPS come close to 6: v6 gives 6.4 and v3c gives 6.1.

![kon between conditions](figures/kon_between_conditions.png)

v6 corrects that failure, has the best bond accuracy of all our models and remains a single model that we can
explain step by step.

**Our second solution (v3c)** has its own code and also follows the LPS. In the examples it is slightly
better on `kon` and `D_anchor`, and slightly worse on bonds, so we submit both. They are not fully independent:
both start from the `koff`/`kdig` rule of v1, and v6 was written with the other estimator already known.

## Limitations

- **The split between `koff` and `kdig` is an estimate, not a measurement.** We measure their sum well. The
  split starts from the example movies, so the errors in the table are optimistic: in v5, without the movie
  being scored, they rise to 0.30 for `koff` and 0.54 for `kdig`. Measuring the split from the LPS loss, as v6
  does, did not beat the fixed 64 % in the examples.
- **"No digestion" in conditions C04 and C12** rests on a single example.
- **The diffusion law is empirical.** It fits within 0.4 to 3.0 %, but we did not derive it.
- **All the examples have `N = 6` and one frame per second.** We cannot measure our error in the other
  settings.

## What we submit

150 movies and 56,212,606 positions, in two solutions: `v6_hmm/` (main) and
`lps_depletion_hmm/v3c_submission/` (second). The repository also holds the earlier versions and
every model we tried.
