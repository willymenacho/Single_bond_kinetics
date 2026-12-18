# Single-bond kinetics from bacteriophage diffusion

**Challenge 2.11 · ML for Microscopy Hackathon 3 · UMSS site, Cochabamba, Bolivia**

From the motion of phages on a membrane we infer how many bonds each particle holds at every moment, and
the constants that govern those bonds: `kon`, `koff`, `kdig` and `D_anchor`.

> **Start here:** [`summary/SUMMARY.md`](summary/SUMMARY.md), the two-page summary with figures.
> Then the notebooks in [`summary/`](summary/):
> [`01_development_v6.ipynb`](summary/01_development_v6.ipynb) builds and tests the main model step by step,
> [`02_inference_v6.ipynb`](summary/02_inference_v6.ipynb) takes one new movie from its tracks to its answer, and
> [`03_evaluation.ipynb`](summary/03_evaluation.ipynb) compares all the models and our two solutions.
> Task: [`CHALLENGE.md`](CHALLENGE.md).

## Five notebooks

| Notebook | What it is for |
|---|---|
| [`01_development_v6.ipynb`](summary/01_development_v6.ipynb) | **How the main solution is built**: the data, the physics we measured, and the model of v6 written in code piece by piece, fitted and tested |
| [`02_inference_v6.ipynb`](summary/02_inference_v6.ipynb) | **One test movie, step by step**: from its positions to the bonds and the constants we submit, checked against the saved answer |
| [`03_evaluation.ipynb`](summary/03_evaluation.ipynb) | **How good the answers are**: the submitted code on a movie with known bonds, every model we tried, the two solutions side by side, and the limits |
| [`04_new_movie.ipynb`](summary/04_new_movie.ipynb) | **Use it on your own file**: give it the tracks of a movie and get the bonds at every position, the constants and four plots, without touching the code |
| [`05_interactive.ipynb`](summary/05_interactive.ipynb) | **Explore by hand**: the viewer of v6, the track explorer of the second solution, and figures with menus and sliders. Open it in Jupyter or VS Code and trust it: the preview of GitHub does not draw its figures |

Notebooks 1 and 2 are written by hand and have a Spanish version in `summary/es/`.
[`01_development_v5.ipynb`](summary/01_development_v5.ipynb) is the same walk as notebook 1 through the earlier
model, v5. Notebooks 3 to 5 are written and run by the scripts of `summary/scripts/` (`build_evaluation.py`,
`build_new_movie.py` and `build_interactive.py`): edit the script, not the notebook.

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
| [`summary/`](summary/) | two-page summary, the five notebooks, figures and the scripts behind them |
| [`v6_hmm/`](v6_hmm/) | **main solution**, with an [interactive viewer](v6_hmm/visor/) |
| [`lps_depletion_hmm/`](lps_depletion_hmm/) | **second solution**; its answers are in [`v3c_submission/`](lps_depletion_hmm/v3c_submission/) |
| [`v5_hmm/`](v5_hmm/) | corrected diffusion law |
| [`v2_hmm/`](v2_hmm/) | diffusion scale for each particle, exact fit of the rates |
| [`v1_hmm/`](v1_hmm/) | split of `koff` and `kdig`, and `N` of the test movies |
| [`v0_hmm/`](v0_hmm/) | the first hidden Markov model |
| [`tested_models/`](tested_models/) | the other models we tried |
| [`results_data/`](results_data/) | the bonds at every position of v0, v1, v2 and v5, in the submission format (not needed to run anything) |
| [`challenge_material/`](challenge_material/) | material of the event: the agenda, a project checklist and the slides that present the challenge |

The versions build on each other: v6 starts from the results of v5 and v1, so the folders stay together.
The fit **never reads the true bonds**.

The numbers skip v3 and v4. Those two attempts were set aside and are in `tested_models/`:
v3 is [`hmm_pair_emission/`](tested_models/hmm_pair_emission/) and v4 is [`npe_sbi/`](tested_models/npe_sbi/).
Neither is v3c, the label of the second solution, which is another model.

## Download

```bash
git clone https://github.com/willymenacho/Single_bond_kinetics.git
```

That gets everything, about 750 MB. Most of it is [`results_data/`](results_data/): the bonds at every position of the
earlier versions (v0, v1, v2, v5), 440 MB that nothing needs to run. To leave that folder out:

```bash
git clone --filter=blob:none --no-checkout --single-branch https://github.com/willymenacho/Single_bond_kinetics.git
cd Single_bond_kinetics
git sparse-checkout set --no-cone '/*' '!/results_data/'
git checkout main
```

The answers we submit stay in: `v6_hmm/resultados/` and `lps_depletion_hmm/v3c_submission/resultados/`.
`git sparse-checkout disable` brings `results_data/` back when you need it.

## Run it

You need the dataset. Point `P1_DATOS` at its `public/` folder. Each solution rebuilds its whole answer on one
computer with one script:

```bash
pip install -r v6_hmm/requirements.txt
P1_DATOS=/path/to/Phage_tracking_kinetics_hackaton/public  bash v6_hmm/run_v6.sh                       # main
P1_DATOS=/path/to/Phage_tracking_kinetics_hackaton/public  bash lps_depletion_hmm/v3c_submission/run_v3c.sh  # second
```

The main solution takes about 14 CPU hours, roughly 2 h on 8 cores. The answers are written in the format the
organisers ask for: `params_data.csv`, `params_test.csv` and `bonds/<movie_id>.csv`.

**The notebooks.** `pip install -r requirements.txt` installs what they need, with `plotly` and `ipywidgets` for
the fifth one. Notebooks 1 and 2 are run in Jupyter or VS Code. Notebooks 3 to 5 are built and run from top to
bottom by their scripts, which also need `nbformat` and `nbclient` (in `requirements-dev.txt`). Each of the three
fits one example movie live (2 to 4 minutes on one core):

```bash
export P1_DATOS=/path/to/public
```

```bash
python3 summary/scripts/build_evaluation.py
```

```bash
python3 summary/scripts/build_new_movie.py
```

```bash
python3 summary/scripts/build_interactive.py
```

To use the model on your own movie, open `summary/04_new_movie.ipynb`, edit its first code cell and run it all.
The fifth notebook reads the zip files of the two submissions.

The two solutions, `summary/` and this README are in English; `summary/es/` holds a Spanish copy of notebooks 1
and 2. The longer notes of v0–v5 (`README_es.md`) and of the models in `tested_models/` are in Spanish, as are
the code comments of v0–v5.
