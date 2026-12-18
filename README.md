# Single-bond kinetics from bacteriophage diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

From the motion of phages on a membrane we infer how many bonds each particle holds at every moment, and
the constants that govern those bonds: `kon`, `koff`, `kdig` and `D_anchor`.

> **Start here:** [`summary/SUMMARY.md`](summary/SUMMARY.md), the two-page summary with figures.
> Then the notebooks in [`summary/`](summary/):
> [`01_development_v6.ipynb`](summary/01_development_v6.ipynb) builds and tests the main model step by step,
> [`02_inference_v6.ipynb`](summary/02_inference_v6.ipynb) takes one new movie from its tracks to its answer, and
> [`summary_2.11.ipynb`](summary/summary_2.11.ipynb) tells the short story and compares all the models.
> Task: [`CHALLENGE.md`](CHALLENGE.md).

## Two solutions, one submission

| | Main: v6 | Second: LPS-depletion HMM (v3c) |
|---|---|---|
| Folder | [`v6_hmm/`](v6_hmm/) | [`lps_depletion_hmm/`](lps_depletion_hmm/) |
| Bonds, exactly right | **56.5 %** | 56.0 % |
| `kon`, mean \|log10\| error | 0.016 | **0.011** |
| `koff` / `kdig` | 0.090 / **0.033** | **0.081** / 0.038 |
| `D_anchor` | 0.005 | **0.004** |
| `kon` ratio C08/C09, expected 6 | 6.4 | **6.1** |

Scores come from the organisers' `score.py` on the example movies: three with known bonds and three with
known constants. Both solutions are hidden Markov models that follow how LPS runs out during the movie. They
have separate code, but both start from the v1 rule that splits `koff` and `kdig`.

The second solution takes its bonds, `D_anchor`, `kon` and the sum `koff + kdig` from its own model, and the split
and the `N` of the test movies from v1. Its folder also holds a later version of that model, with its own split.

## Folders

| Folder | What it is |
|---|---|
| [`summary/`](summary/) | two-page summary, the three notebooks, figures and the scripts behind them |
| [`v6_hmm/`](v6_hmm/) | **main solution**, with an [interactive viewer](v6_hmm/visor/) |
| [`lps_depletion_hmm/`](lps_depletion_hmm/) | **second solution**; its answers are in [`v3c_submission/`](lps_depletion_hmm/v3c_submission/) |
| [`v5_hmm/`](v5_hmm/) | corrected diffusion law |
| [`v2_hmm/`](v2_hmm/) | diffusion scale for each particle, exact fit of the rates |
| [`v1_hmm/`](v1_hmm/) | split of `koff` and `kdig`, and `N` of the test movies |
| [`v0_hmm/`](v0_hmm/) | the first hidden Markov model |
| [`tested_models/`](tested_models/) | the other models we tried |

The versions build on each other: v6 starts from the results of v5 and v1, so the folders stay together.
The fit **never reads the true bonds**.

## Download

```bash
git clone https://github.com/willymenacho/Single_bond_kinetics.git
```

Every version keeps its bonds at each position in zip files, 690 MB in total. To leave them out and get the
code, constants, summary and notebook (about 60 MB):

```bash
git clone --filter=blob:none --no-checkout --single-branch https://github.com/willymenacho/Single_bond_kinetics.git
cd Single_bond_kinetics
git sparse-checkout set --no-cone '/*' '!*.zip'
git checkout main
```

`git sparse-checkout disable` brings the zip files back when you need them.

## Run it

You need the dataset. Point `P1_DATOS` at its `public/` folder. Each solution rebuilds its whole answer on one
computer with one script:

```bash
pip install -r v6_hmm/requirements.txt
P1_DATOS=/path/to/Phage_tracking_kinetics_hackaton/public  bash v6_hmm/run_v6.sh                       # main
P1_DATOS=/path/to/Phage_tracking_kinetics_hackaton/public  bash lps_depletion_hmm/v3c_submission/run_v3c.sh  # second
```

The main solution takes about 14 CPU hours, roughly 2 h on 8 cores. The answers are written in the format the
organisers ask for: `params_data.csv`, `params_test.csv` and `bonds/<movie_id>.csv`. The notebook runs without
the dataset:

```bash
python3 summary/scripts/build_notebook.py
```

The two solutions, `summary/` and this README are in English; `summary/es/` holds a Spanish copy of the
development notebook. The longer notes of v0–v5 (`README_es.md`) and of the models in `tested_models/` are in
Spanish, as are the code comments of v0–v5.
