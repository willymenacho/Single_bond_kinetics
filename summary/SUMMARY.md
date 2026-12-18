# Counting phage–LPS bonds from motion alone

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

Code: https://github.com/willymenacho/Single_bond_kinetics · Notebooks in `summary/`: `01_development_v6.ipynb`
(how the model was built and tested), `02_inference_v6.ipynb` (one test movie, from tracks to answer),
`03_evaluation.ipynb` (all the models and our two solutions), `04_new_movie.ipynb` (the model on your own file) and
`05_interactive.ipynb` (to explore by hand) · Clip of a particle and its bonds: `summary/figures/particle_track.mp4`

## The problem

A phage lands on a lipid bilayer, binds its LPS and diffuses while bound. The more bonds it holds, the slower
it moves, and motion is all we see. For 150 movies we must give the number of bonds at every position of
every track, plus four constants per movie: `kon`, `koff`, `kdig` and `D_anchor`.

The hard part is that releasing a bond (`koff`) and cutting the LPS (`kdig`) look the same in a track. Only
cutting uses up LPS.

![The problem and the model](figures/doc/fig1_problem_and_model.png)

*Figure 1. (a) A phage bound by four legs moves as one complex with its LPS. (b) Our model: the hidden state is
the number of bonds, which changes one at a time; what we observe is the step between frames, whose spread
falls as bonds are added.*

## Our approach

We fit a **hidden Markov model to each movie**. The hidden state is the number of bonds; the observation is
the step of the particle between frames. The fit never reads the true bonds, which exist for only three
movies. We built it in steps, measuring each one:

- **v0** is the basic model. It handles missing frames, and treats the end of a track as a lost last bond.
- **v1** finds which test movies have `N = 18` and which do not digest LPS, with a random forest trained on
  the movies with a known condition.
- **v2** gives each particle its own diffusion scale and fits the rates exactly. Bonds rise from 48 % to 55 %.
- **v5** corrects the diffusion law. The statement suggests `D = D_anchor / k`, but `k·D(k)` rises 14 to 23 %
  with the number of bonds. We use `1/D = k/D_anchor + c`, and `D_anchor` needs no calibration.
- **v6, our main solution,** follows how LPS runs out during the movie, `kon(t) = kon · c(t)`, using the bonds
  of all particles and the timing of the landings. Each particle also gets its own rates, and BIC decides per
  movie whether the loss of LPS is detected.

We also tried an LSTM, a free HMM whose number of states is chosen by BIC, an HMM whose steps depend on
pairs of states, a neural estimator of `koff` and `kdig`, and a neural network (BiGRU) that corrects the v5
bonds after training on simulated movies. None did better.

![From motion to bonds](figures/doc/fig2_track_to_bonds.png)

*Figure 2. One real track. Top: the step of the particle in each frame, all the model sees. Bottom: the bonds
v6 infers (blue) against the truth (orange); 66 % of the positions are exactly right in this track.*

## Results

Scored with the organisers' `score.py` on the example movies. Constants show the mean |log10| error.

| | v0 | v2 | v5 | **v6 (main)** | v3c (second) |
|---|---|---|---|---|---|
| Bonds, exactly right | 48.1 % | 55.0 % | 55.8 % | **56.5 %** | 56.0 % |
| `kon` | 0.141 | 0.024 | 0.022 | 0.016 | **0.011** |
| `koff` | 0.290 | 0.102 | 0.087 | 0.090 | **0.081** |
| `kdig` | 0.707 | **0.027** | 0.030 | 0.033 | 0.038 |
| `D_anchor` | 0.046 | 0.018 | 0.006 | 0.005 | **0.004** |
| `kon` C08/C09, expected 6 | 0.9 | 3.1 | 3.1 | 6.4 | **6.1** |

Chance is 17 %, since there are six possible answers, and a sliding-window rule gives 41 %. In v6, 97.2 % of the
positions are within one bond of the truth. Most errors are between neighbouring levels with similar
diffusion: between 5 and 6 bonds it changes by only 17 %.

![All the models](figures/doc/fig3_models.png)

*Figure 3. Share of positions with exactly the right number of bonds, for every model we built or tried, on the
three movies with known bonds.*

## Why v6

The examples cannot separate our best models: they are nearly tied on three movies. So we used tests that
need no answers. The more phages there are, the fewer land at the end of a movie compared with its start: at six
times the reference, about 60 % as many, because they use up the LPS (Figure 4a). And `kon` includes the LPS concentration, so condition C08, with six times the LPS of C09,
should give a `kon` six times larger. **v5 gives 3.1**, because it averages over a movie in which LPS runs out.
Models that follow the LPS come close to 6: v6 gives 6.4 and v3c gives 6.1 (Figure 4b).

![The LPS runs out](figures/doc/fig4_lps_runs_out.png)

*Figure 4. (a) Landings at the end of a movie relative to its start, against the phage concentration. (b) `kon`
between conditions, as measured / expected (1 is right), and `kon` of the five replicas of C08.*

v6 corrects that failure, has the best bond accuracy of all our models and remains a single model that we can
explain step by step. **Our second solution (v3c)** has its own code and also follows the LPS. In the examples it
is slightly better on `kon` and `D_anchor`, and slightly worse on bonds, so we submit both. They are not fully
independent: both start from the `koff`/`kdig` rule of v1, and v6 was written with the other estimator known.

## Limitations

- **The split between `koff` and `kdig` is an estimate, not a measurement.** We measure their sum well. The
  split starts from the example movies, so the errors in the table are optimistic: in v5, without the movie
  being scored, they rise to 0.30 for `koff` and 0.54 for `kdig`. Measuring the split from the LPS loss, as v6
  does, did not beat the fixed 64 % in the examples.
- **"No digestion" in conditions C04 and C12** rests on a single example.
- **The diffusion law is empirical.** It fits within 0.4 to 3.0 %, but we did not derive it.
- **All the examples have `N = 6` and one frame per second.** We cannot measure our error in the other
  settings.

## What we submit, and how to rebuild it

150 movies and 56,212,606 positions, in two solutions: `v6_hmm/` (main) and `lps_depletion_hmm/v3c_submission/`
(second), in the format the organisers ask for (`params_data.csv`, `params_test.csv`, `bonds/<movie_id>.csv`).
`bash v6_hmm/run_v6.sh` rebuilds the main answer on one computer, in about 14 CPU hours (roughly 2 h on 8
cores). The repository also holds the earlier versions and every model we tried.
