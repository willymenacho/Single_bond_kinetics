# Problem 2.11 — Single-Bond Kinetics from Particle Diffusion

Work on challenge **2.11** of the *Machine Learning for Microscopy Hackathon 3*
(15–17 December 2026), track *Physics Discovery*.

> **The goal in one sentence:** from the trajectories of P22 and 9NA bacteriophages on an
> LPS-containing lipid bilayer, infer **how many phage–LPS bonds each particle holds at every
> moment**, and from that the **single-bond kinetics** — binding (kon), release (koff), enzymatic
> cleavage (kdig) — and the one-bond mobility (D_anchor), from particle motion alone.

- Official statement (Miro card and dataset README, verbatim) and our reading:
  [`docs/00-problem-statement.md`](docs/00-problem-statement.md)
- Challenge contact: Horacio Andrés Vargas Guzman (ICMAB) — hguzman@icmab.es
- Board: [Miro · Microscopy Hackathon 3](https://miro.com/app/board/uXjVH5mMH78=/?share_link_id=878404743989)
  · organisers' repository: [`KalininGroup/2026_ML_for_Microscopy`](https://github.com/KalininGroup/2026_ML_for_Microscopy)

## What is asked, concretely

For each of 150 movies (75 in `data/`, 75 blind in `test/`; 56 million positions in total):

1. the bond count k ∈ {1…N} at **every position** of every track (N = 6 or 18);
2. the movie's **kon, koff, kdig** (1/s) and **D_anchor** (µm²/s).

The organisers' `score.py` scores the share of positions with exactly the right bond count and
the mean absolute log10 error of each parameter. Ground truth is available only for six example
movies (three with bond counts, three with parameters).

## Current status

**Setup and planning done (15 December 2026):** dataset downloaded and verified (MD5 against
Zenodo v0), loaders, inventory, documentation of the verified data structure, and a planning
session whose probes measured the example movies (mobility ladder D(k) ≈ D_anchor/(k + 0.25),
particle-to-particle mobility spread, random gaps, weak LPS depletion at reference
concentrations). The work is laid out in the [master plan](docs/04-technical-plan.md) (work
packages, checks, schedule) and specified in [model and methods](docs/07-model-and-methods.md).

**WP1 done (15 December 2026):** step bookkeeping, nuisance estimators, submission writers and
validator, scoring harness around the organisers' `score.py`, and a baseline (v0: windowed D
snapped to the mobility ladder). `submission/` holds a valid v0; its example scores are in the
[plan's status board](docs/04-technical-plan.md#31-status-board-update-at-the-end-of-every-session).
**WP2 done (15 December 2026):** the mobility law fitted with the true bond counts —
D(k) = D_anchor/(k + δ) with δ 0.18–0.26 (whether δ follows the phage or the movie is open
after WP3), lognormal particle
mobility scale (sd 0.13), rate spread between particles, and a slow drift of the mobility within
a movie ([model](docs/07-model-and-methods.md), constants in `config/constants.toml`).
**WP3 done (15 December 2026):** an exact hidden Markov model of the bond count per track
(continuous-time chain with detachment, Van Loan bridge means, particle mobility scale
marginalised), fitted per movie by maximum likelihood; `submission/` holds **v1**: bonds
0.560 share exact on the examples (v0: 0.424), kon/D_anchor log10 errors 0.019/0.013.
**WP4 done (15 December 2026):** a digital twin of the model (`bondkin.simulate`) reproduces the
examples; the v1 bonds sit at the twin's information limit (gap ≤ 0.008), the rate biases are
measured (kloss −5 %, to be corrected), and δ is shown to vary by movie (fitted per movie from
now on). `submission/` holds **v2** (v1 with δ per movie; D_anchor log10 error 0.004 on the
kinetics examples).
**WP5 done (16 December 2026):** the LPS left on the surface, c(t), is measured per movie by a
binding clock inside the HMM (with per-particle rate spread and mobility drift, iterated to
convergence and calibrated on 24 simulated twins); it falls to ≈ 0.47–0.67 at 6× particles or
LPS and stays at 1 in C12 and C14, and across conditions it grows with the bond load as
cleavage predicts. The LPS inventory L_ref = 1.72·10⁵ bonds combines two weak calibration
movies with a physical bound (koff ≥ 0) that is a factor 1.6 tighter (gate G5 a narrow fail;
the answers integrate over the uncertainty). `submission/` holds **v3** (kon log10 error 0.011
on the kinetics examples; in weakly depleted movies the koff/kdig split still relies on an
interim prior). Figure: `results/figures/wp5_depletion_clocks.png`.
**WP6 done (17 December 2026, UTC):** the number of binding sites N of every test movie is
chosen by comparing the N = 6 and N = 18 fits (marginal likelihood, with prior odds from a
condition-class model): right in 81/81 movies with a known N (in-sample with respect to the
prior clip), 10 test movies are N = 18. Where particles rarely hold more than two bonds N cannot
be read from the motion and the class prior decides. `submission/` held **v4**.
**WP7 done (17 December 2026, UTC):** the koff/kdig split comes from a class hierarchy over
f = kdig/kloss (empirical Bayes with leave-one-out class priors) and answers chosen to minimise
the expected score loss: f ≈ 0.5 in the cleaving conditions, no cleavage in C12 (13 movies
answered kdig = 0). `submission/` holds **v5**: on the kinetics examples koff 0.238 → 0.100 and
kdig 0.569 → 0.067 (log10 errors; partly in-sample, three movies). Stated limits: one example's
true f (0.73) falls outside its 90 % interval, and a movie without cleavage hidden in a cleaving
class would be answered ≈ 0.5·kloss. Nine N = 18 test movies await their depletion profiles.
Next: WP8 (hard settings), WP9 (validation) and WP10 (deliverables).

Deadline: **17 December 2026, 23:59 EST** (18 December 00:59 in Bolivia, 05:59 in Central
Europe). Deliverables: a ~2-minute video, a 1–2-page summary and a code link, plus the
machine-scored `submission/` folder. See [submission](docs/06-submission.md).

## Quick start

Linux or WSL with conda; the project runs in the shared `hackathon-microscopia` environment
(see [environment](docs/05-environment.md)). On another machine, recreate it with the exact
versions from the lock file (Miniforge, linux-64):

```bash
conda env create -f environment.lock.yml
```

```bash
bash scripts/download_data.sh            # ~637 MB from Zenodo; checks MD5 and CRC; extracts read-only
bash scripts/check_env.sh                # interpreter, packages, bondkin, GPU, data
scripts/py scripts/inspect_dataset.py -o docs/_inventory.md   # dataset inventory (~7 s)
```

```bash
scripts/py -c "import bondkin as b; print(b.load_movies('data').head())"
```

`scripts/py` runs the environment's Python with `src/` on the path; no activation needed.

## Documentation

| Document | Contents |
|---|---|
| [`docs/00-problem-statement.md`](docs/00-problem-statement.md) | official texts verbatim, what is and is not asked, open questions |
| [`docs/01-hackathon.md`](docs/01-hackathon.md) | dates, deliverables, board, team repository, contacts |
| [`docs/02-dataset.md`](docs/02-dataset.md) | Zenodo record, integrity, layout, **verified structure**, handling rules |
| [`docs/03-background.md`](docs/03-background.md) | biology, generative model, koff vs kdig, HMM, pitfalls, glossary |
| [`docs/04-technical-plan.md`](docs/04-technical-plan.md) | master plan: strategy, work packages, gates, schedule, status board |
| [`docs/05-environment.md`](docs/05-environment.md) | execution environment |
| [`docs/06-submission.md`](docs/06-submission.md) | answer format, how it is scored, checklists |
| [`docs/07-model-and-methods.md`](docs/07-model-and-methods.md) | the generative model as measured, likelihood, algorithms, module interfaces, validation |
| [`docs/challenge/`](docs/challenge/README.md) | official material verbatim (Miro card, organisers' README, dataset README, `score.py`, Zenodo record) and every link |

## Layout

```
docs/          problem documentation; docs/challenge/ = official material, verbatim
scripts/       Python wrapper, environment check, data download/verification, inventory,
               probes/ (planning probes P1–P5)
src/bondkin/   the package: readers, step arrays, nuisance, ladder, baseline, submission,
               scoring (models next)
config/        constants.toml: global model constants with provenance
tests/         unittest checks
notebooks/     exploration and final demonstration
data/          raw (read-only) · interim · processed        [not versioned]
results/       figures/ and tables/ (generated)             [not versioned]
submission/    generated answer folder (README only versioned)
```

## Data

**Conca, D. V., & Bally, M. (2026). *Questions Hackaton December 2026*** [Data set]. Zenodo.
<https://doi.org/10.5281/zenodo.24957323> — licence **CC BY 4.0**. This challenge uses only
`Phage_tracking_kinetics_hackaton.zip` (636.6 MB, MD5 `16cca1c05ed7f1a813003d18117a3ddb`). Data
are not versioned: get them with `scripts/download_data.sh`.

## Working with Claude Code

The repository is configured for Claude Code. [`CLAUDE.md`](CLAUDE.md) sets the context and the
rules: replies in the language of the question but everything in the repository in English, no
subagents, read-only raw data, explicit units, no invented results, scoring with the organisers'
code. `.claude/settings.json` fixes the environment variables and permissions (installs, commits
and pushes need confirmation; `Agent` and writes under `data/raw/` are denied). Project commands:

| Command | Purpose |
|---|---|
| `/status` | where the project stands and the next step |
| `/data` | re-verify the dataset and refresh its documentation |
| `/estimator` | implement an estimator under the project rules, with a recovery test |
| `/score` | score predictions on the examples with `score.py` and log the result |
| `/review-science` | audit an analysis against the known pitfalls |
| `/submission` | check the answer folder and the hackathon deliverables |
