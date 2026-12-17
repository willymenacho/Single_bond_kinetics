# Single-bond kinetics from bacteriophage diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

From the motion of phages on a membrane we infer how many bonds each particle holds at every moment, and
the constants that govern those bonds: `kon`, `koff`, `kdig` and `D_anchor`.

> **Start here:** [`summary/01_development.ipynb`](summary/01_development.ipynb), the whole project in one notebook,
> from the raw tracks to the answers, with a live fit and the comparison of every model.
> Short version: [`summary/SUMMARY.md`](summary/SUMMARY.md). Task: [`CHALLENGE.md`](CHALLENGE.md).

## Three notebooks

| Notebook | What it is for |
|---|---|
| [`01_development.ipynb`](summary/01_development.ipynb) | **How it was done**: the data, the physics, the model written in code, a live fit, every model we tried, the two solutions side by side, and the limits |
| [`02_inference.ipynb`](summary/02_inference.ipynb) | **Use it on your own file**: give it the tracks of a movie and get the bonds at every position, the constants and four plots, without touching the code |
| [`03_interactive.ipynb`](summary/03_interactive.ipynb) | **Explore by hand**: the viewer of v6, the track explorer of the second solution, and figures with menus and sliders. Open it in Jupyter or VS Code and trust it: the preview of GitHub does not draw its figures |

The first notebook is put together by `summary/scripts/build_development.py`. Its first four parts are written by
hand in [`01_development_v6.ipynb`](summary/01_development_v6.ipynb), where the model of v6 is written in code
step by step: edit them there. The script copies them, adds the fit with the submitted code, the other models
and the second solution, and runs it all. [`01_development_v5.ipynb`](summary/01_development_v5.ipynb) is the
same walk through the earlier model, v5. Both have a Spanish version in `summary/es/`.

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
| [`summary/`](summary/) | the three notebooks, the two-page summary, figures and the scripts behind them |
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

You need the dataset and Python with `numpy`, `scipy`, `pandas`, `pyarrow`, `scikit-learn` and `numba`. Point
`P1_DATOS` at the `public/` folder of the dataset. Each version's README gives its commands.

`pip install -r requirements.txt` installs what the notebooks need, with `plotly` and `ipywidgets` for the third
one. The scripts that build them also need `nbformat` and `nbclient`, which are in `requirements-dev.txt`. Each
of the three notebooks is built and run from top to bottom by its script, with a live fit of one example movie
(2 to 4 minutes each on one core):

```bash
export P1_DATOS=/path/to/public
```

```bash
python3 summary/scripts/build_development.py
```

```bash
python3 summary/scripts/build_inference.py
```

```bash
python3 summary/scripts/build_interactive.py
```

To use the model on your own movie, open `summary/02_inference.ipynb`, edit its first code cell and run it all.
The third notebook reads the zip files of the two submissions.

Code comments and the longer notes of each version (`README_es.md`) are in Spanish.
