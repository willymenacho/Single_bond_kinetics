# Single-bond kinetics from bacteriophage diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

From the motion of phages on a membrane we infer how many bonds each particle holds at every moment, and
the constants that govern those bonds: `kon`, `koff`, `kdig` and `D_anchor`.

> **Start here:** [`summary/summary_2.11.ipynb`](summary/summary_2.11.ipynb), the full story with figures.
> Short version: [`summary/SUMMARY.md`](summary/SUMMARY.md). Task: [`CHALLENGE.md`](CHALLENGE.md).

## Two solutions, one submission

| | Main: v6 | Second: LPS-depletion HMM (v3c) |
|---|---|---|
| Folder | `v6_hmm/` (PENDING-V6) | [`tested_models/lps_depletion_hmm/`](tested_models/lps_depletion_hmm/) |
| Bonds, exactly right | PENDING-V6 | 56.0 % |
| `kon`, mean \|log10\| error | PENDING-V6 | 0.011 |
| `koff` / `kdig` | PENDING-V6 | 0.081 / 0.038 |
| `D_anchor` | PENDING-V6 | 0.004 |
| `kon` ratio C08/C09, expected 6 | PENDING-V6 | 6.1 |

Scores come from the organisers' `score.py` on the example movies: three with known bonds and three with
known constants. Both solutions are hidden Markov models that follow how LPS runs out during the movie. They
have separate code but share the v1 rule that splits `koff` and `kdig`.

## Folders

| Folder | What it is |
|---|---|
| [`summary/`](summary/) | notebook, two-page summary, figures and the scripts behind them |
| `v6_hmm/` | **main solution** (PENDING-V6) |
| [`v5_hmm/`](v5_hmm/) | corrected diffusion law |
| [`v2_hmm/`](v2_hmm/) | diffusion scale for each particle, exact fit of the rates |
| [`v1_hmm/`](v1_hmm/) | split of `koff` and `kdig`, and `N` of the test movies |
| [`v0_hmm/`](v0_hmm/) | the first hidden Markov model |
| [`tested_models/`](tested_models/) | the other models we tried, and the second solution |

The versions build on each other: v6 starts from the results of v5 and v1, so the folders stay together.
The fit **never reads the true bonds**.

## Run it

You need the dataset and Python with `numpy`, `scipy`, `pandas`, `pyarrow`, `scikit-learn` and `numba`. Point
`P1_DATOS` at the `public/` folder of the dataset. Each version's README gives its commands. The notebook
runs without the dataset:

```bash
python3 summary/scripts/build_notebook.py
```

Code comments and the longer notes of each version (`README_es.md`) are in Spanish.
