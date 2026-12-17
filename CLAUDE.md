# CLAUDE.md — Problem 2.11, Microscopy Hackathon 3

Instructions for Claude Code in this repository. Read them before touching anything.

## Language policy (mandatory)

- **Reply in the chat in the same language the question was asked in.** A question in Spanish
  gets an answer in Spanish; a question in English gets an answer in English. If the user
  switches language, switch with them. This applies only to the conversation.
- **Everything that goes into the repository is written in English**, whatever language the
  conversation is in: documentation, README, this file, code, identifiers, comments, docstrings,
  notebook cells (markdown and code), figure titles, axis labels and legends, log and print
  messages, file and folder names, commit messages, slash-command definitions and submission
  material. No exceptions, including scratch notes that end up committed.
- Verbatim quotes from external sources (the Miro card, the dataset README, `score.py`) stay
  exactly as published; they are already in English. Do not translate third-party code or data.

## No subagents (mandatory)

**Do not use subagents in this project.** No `Agent`/Task delegation, no forks, no parallel
workers, no workflows, no `.claude/agents/` definitions. Do all the work in the main session,
where the user can follow every step. If a job looks too large for one session, split it into
explicit steps and say so instead of spawning a helper. This is also enforced by a `deny` rule on
`Agent` in `.claude/settings.json`; do not work around it.

## What this project is

**Challenge 2.11 — *Single-Bond Kinetics from Particle Diffusion*** (Microscopy Hackathon 3,
track 2 *Physics Discovery*, 15–17 December 2026; contact: Horacio Andrés Vargas Guzman, ICMAB,
hguzman@icmab.es).

Phages (P22, 9NA) land on an LPS-containing supported lipid bilayer, bind LPS with up to N
tailspike sites (N = 6 or 18), diffuse more slowly the more bonds they hold, gain and lose bonds
one at a time (loss by release, koff, or by cleavage of the LPS, kdig) and leave when no bond is
left. From the tracks alone, for each of **150 movies** (75 `data/`, 75 blind `test/`):

1. **Bonds:** the number of bonds k ∈ {1…N} at **every position** of every track (56 M positions).
2. **Kinetics:** the movie's kon, koff, kdig (1/s) and D_anchor (µm²/s).

Scored by the organisers' `score.py`: share of positions with exactly the right (rounded) bond
count, and mean absolute **log10** error of each parameter (floor 1e-4 for rates, 1e-3 for
D_anchor). Full statement, verbatim: [`docs/00-problem-statement.md`](docs/00-problem-statement.md).

**What the real data show** (verified 15 December 2026, see [`docs/02-dataset.md`](docs/02-dataset.md)):

- 15 conditions × 5 movies in `data/`; `test/` has no condition_id, so **N is unknown for test
  movies** and must be inferred. C04, C09 and C12 share all known settings but not their hidden
  rates (C12 has kdig = 0 in its example).
- Tracks start at landing (no track at frame 0), are not cut at the field border, are often
  right-censored at the movie end, have ~2.5 % missing frames (gaps up to 6 frames), and are
  at least 5 positions long.
- Judging (Organizer Q&A): a panel with a non-disclosed rubric focused on **domain understanding,
  physical significance and solution robustness** — the physics must be visible, not only scores.
- Ground truth exists only in `examples_bonds/` (3 movies, k per position) and
  `examples_kinetics/` (3 movies, parameters). In the examples, k changes by ±1 almost always but
  ±2 happens within one 1-s frame; tracks start at k = 1 in 95–99.5 % of cases.
- **D(k) is not D_anchor/k, and D(1) is not D_anchor**: D(k) = D_anchor/(k + δ) fits the
  examples as well as a free level per k. δ differed by phage in the three bond examples
  (WP2: 9NA 0.262, P22 0.184; D(1) ≈ 0.8·D_anchor), but δ fitted freely per movie (WP3, 46
  movies) shows no phage separation and a between-movie spread of 0.06–0.25, while on the twin
  it is unbiased with sd 0.02: **δ is fitted per movie** (gate G1, WP4). Reporting D(1) as
  D_anchor costs ~0.1 log10 per movie. Constants with
  provenance: `config/constants.toml`.
- **Particles are individuals**: each has its own mobility scale (lognormal, sd 0.133) besides
  its own rates (sd ≈ 0.18 binding, ≈ 0.145 loss). The mobility also drifts slowly during a
  movie (+1 to +8 %/h at fixed true k in the bond examples; fitted per movie in the depletion
  clock: −14 % to +33 % over the hour, median +2.5 %; cause unknown). Gaps are random with a
  per-movie probability (0.05–4.9 %), independent of k.
  Positional noise is small (σ² ≲ 0.001 µm², up to 0.006 µm² in C05).
- **The fitted HMM (WP3, v1) reaches 0.51–0.59 share exact** on the bond examples (0.560
  overall; a prototype with truth-derived parameters gave 0.49–0.57): the bond score is
  limited by information, so the aim is to reach that limit and prove it with a simulator.
  Plain EM is too slow to fit the rates; direct likelihood with L-BFGS-B works. **Marginalise
  each particle's mobility scale when fitting rates**: plugging in its estimate biases kon and
  kloss up by ~10 % / ~6 % on simulations.
- **Depletion (WP5)**: measured per movie by a binding clock c(t) = 1 − κA(t) inside the HMM,
  which **must integrate the per-track rate multipliers and fit a mobility drift** (without
  either, sticky late particles or faster late particles read as false depletion or its
  absence), and **must iterate the x/θ alternation to convergence at every c(T)** (one
  alternation left c = 1 too low: a false preference for depletion). Converged, it is
  calibrated on twins without tempering (τ = 1). c(T) ≈ 0.47–0.67 at 6× particles or LPS,
  0.77 in C04, 0.85–0.94 at reference settings, 1.00 in C12 and C14; 1 − c(T) grows with
  kloss·A/rel. The landing clock fails the kdig = 0 control and is not used. L_ref = 1.72·10⁵
  bonds (`config/constants.toml`; calibration and bound differ by a factor 1.6, gate G5 a narrow
  fail). Check profiles for local optima (non-unimodal scans; `--rescan-from-peak`). In weakly
  depleted movies the koff/kdig split is decided by the prior on f = kdig/kloss: the class
  hierarchy (WP7) is where the remaining kdig score is.
- **N of test movies (WP6)**: fits at N = 6 and N = 18 compared by marginal likelihood, with
  prior odds from a class model on N-free features: 81/81 known movies right, **10 test movies
  N = 18** (`data/processed/test_classes.csv`). N is not identifiable from motion where
  particles rarely exceed two bonds (C14, C15): there the class prior decides (81/81 is
  in-sample with respect to the prior clip [0.02, 0.98]).
- **koff/kdig (WP7)**: a class hierarchy over f = kdig/kloss (empirical Bayes, leave-one-out
  priors) finds f ≈ 0.5 in every cleaving condition (τ = 0.35) and **no cleavage in C12**
  (P = 0.998, log BF +8.6, with the test movies assigned to C12; log BF +2.7 on data/ alone,
  audited on the first v5 fit). 13 movies
  answered kdig = 0 (12 of C12, two of them examples, and D3AN1V; 11 in the submission).
  Examples: kdig 0.569 → 0.077, koff 0.238 → 0.110; X6BIQ3 (true f 0.73) falls outside its
  90 % interval, so τ may be too narrow. Hyperparameters are soft (Δ log L < 1 over τ 0.2–0.5).
  Cost stated: a kdig = 0 movie hidden in a cleaving class would be answered ≈ 0.5·kloss.
- **Hard settings (WP8)**: the bond fit reaches its decoder's ceiling on twins of every hard
  setting (dt = 0.2 s 0.70, dt = 5 s 0.37, N = 18 0.42–0.54, C15 0.83); no engine refinement
  pays. The profile pipeline's rates are biased in C15 (kon −0.10 log10) and at dt = 5 s
  (kon +0.06), slightly at dt = 0.2 s (kloss +0.012) and N = 18 (C03 kloss +0.005; C01
  none): corrected per class from twins where G7 passes (`07` § 12.1).
- **Validation (WP9, `docs/08-results.md`)**: four in five bond changes are not visible one by
  one (event F1 0.27, real = twin); the bond posterior is calibrated; the particle mobility scale
  is the largest single model gain. One movie separates cleavage from release only when it
  depletes the surface (90 % width of f: 0.80 at reference, 0.34 at 6× particles); dt does not
  matter for f but matters for bonds (0.70 at 0.2 s, 0.42 at 5 s).
- Splitting the loss rate into koff and kdig is only possible at the movie level, through the
  LPS depletion c(t) that only cleavage causes. This is the hardest and most expensive part of
  the score: answering kdig = 0 when it is not costs ~2 log10 units for that movie.
- **Open points are decided by working assumptions**, written down in
  `docs/00-problem-statement.md` (open questions) and tested on the data or the twin where
  possible.

## Project documentation (read it before improvising)

| Document | Contents |
|---|---|
| [`docs/00-problem-statement.md`](docs/00-problem-statement.md) | Miro card and dataset README verbatim; our reading; what is NOT asked; open questions |
| [`docs/01-hackathon.md`](docs/01-hackathon.md) | dates (EST / Bolivia / Central Europe), deliverables, board, team repository, contacts |
| [`docs/02-dataset.md`](docs/02-dataset.md) | Zenodo record, integrity, layout, tables, **verified structure**, handling rules |
| [`docs/03-background.md`](docs/03-background.md) | biology, the generative model written out, koff vs kdig, HMM, pitfalls, glossary, references |
| [`docs/04-technical-plan.md`](docs/04-technical-plan.md) | **master plan**: strategy, work packages WP1–WP10 with "done when" checks, gates, schedule, session protocol, status board |
| [`docs/05-environment.md`](docs/05-environment.md) | the conda environment, packages present and missing, platform |
| [`docs/06-submission.md`](docs/06-submission.md) | `submission/` format, how `score.py` scores, cost of errors, both checklists |
| [`docs/07-model-and-methods.md`](docs/07-model-and-methods.md) | **technical specification**: the generative model as measured (M1), likelihood, algorithms, module interfaces, validation protocol |
| [`docs/08-results.md`](docs/08-results.md) | **results and validation** (WP9): every number with its command, commit and in-sample flag; figures F1–F15 |
| [`docs/challenge/`](docs/challenge/README.md) | **official material, verbatim**: Miro card transcription, organisers' README, dataset README, `score.py`, Zenodo record; all links and checksums |

Sources, local copies first: [`docs/challenge/`](docs/challenge/README.md) holds verbatim copies
of every official text (never edit them; the scorer to run is the one under `data/raw/`, identical
by MD5). Originals: the dataset's `public/README.md` and `public/score.py`; organisers' repository
[`KalininGroup/2026_ML_for_Microscopy`](https://github.com/KalininGroup/2026_ML_for_Microscopy)
(folder `2. Physics Discovery/2.11_…`, text identical to the Miro card); Miro board
<https://miro.com/app/board/uXjVH5mMH78=/> (canvas-rendered, needs a browser; no need to open it
for context). Team repository: `github.com/willymenacho/Single_bond_kinetics`.

## Environment: always `hackathon-microscopia`

Run Python through the wrapper, which resolves that environment's interpreter wherever conda is
installed, prepends `src/` to `PYTHONPATH` and never needs `conda activate`:

```bash
scripts/py scripts/inspect_dataset.py -o docs/_inventory.md
scripts/py -c "import bondkin; print(bondkin.DATA_ROOT)"
```

- **Never** use the system `python`/`python3` for project work, never create a new environment,
  never `pip install --user`.
- No machine-specific paths in the repository. `scripts/env_python.sh` resolves the interpreter
  (`$PROJECT_PYTHON` → active `$CONDA_PREFIX` → `conda info --base` → usual install roots).
- Health check: `bash scripts/check_env.sh`. Data integrity: `bash scripts/download_data.sh --verify`.
- **Do not install packages without asking first.** Propose
  `conda install -n hackathon-microscopia -c conda-forge <package>` and wait. The environment is
  shared with other projects: never remove or downgrade anything. If something is installed,
  update `docs/05-environment.md` and `environment.yml`.
- GPU (RTX 3060, CUDA) is available but only useful for a learned segmenter. WSL2, ~15 GB RAM,
  no display: figures use the `Agg` backend.

## Hard rules

1. **`data/raw/` is read-only.** Only `scripts/download_data.sh` adds to it (verified archive and
   its extraction). Never modify, move or delete anything there. Derived data go to
   `data/interim/` (regenerable) or `data/processed/`.
2. **Explicit physical units.** Positions µm, time s, D µm²/s, rates 1/s. Put units in column
   names (`x_um`, `t_s`, `D_um2_s`, `kon_per_s`), docstrings and plot axes. Use **each movie's
   own `dt_s`** and compute Δt from `frame`: never assume 1 s, never assume consecutive rows are
   consecutive frames (gaps exist).
3. **No invented results.** Never write a number, score or conclusion that did not come out of
   code run in this repository. If something has not been run, say so. Say which numbers are
   in-sample (tuned on the same example movies) and which are validated on held-out or
   simulated data.
4. **Score with the organisers' `score.py`**, unmodified, on the examples or on simulations with
   known truth. Record the command, the commit and the output.
5. **Every position gets an answer.** The bond files must contain every row of the movie's
   tracks file. Fitting may use filtered subsets; if so, count and report what was filtered.
6. **`test/` is blind.** No tuning on test movies and no statistics that peek at their answers;
   unsupervised use (fitting each movie's own model) is the task itself and is fine.
7. **Per-movie answers.** Hidden parameters differ between movies of a condition and between
   conditions with identical settings. Conditions are priors, never answers.
8. **State the model.** Every estimator documents its likelihood/assumptions (D(k) form, noise,
   boundary conditions, c(t) model) and where they were checked.
9. **Handle the known biases** or say explicitly that you have not: positional noise and wobble,
   gaps, several events within one frame (dt = 5 s especially), right censoring at the movie
   end, the 5-position minimum, unlabelled particles (`label_fraction`), per-particle rate
   spread, N unknown for test movies.
10. **Fixed random seeds**, written down, in anything stochastic.
11. **Figures**: drawn by `bondkin.viz` (`Agg` backend), saved under `results/figures/`, axes
    labelled with units, and the number of tracks/positions/movies visible. The figures the
    documents show are published copies under `docs/figures/`
    (`scripts/py scripts/make_figures.py --publish`): regenerate them, never edit them.
12. **No raw data, bond files or scratch figures in git** (`data/`, `submission/bonds/`,
    `results/figures/` are ignored). Versioned on purpose, so that a reader of the repository
    sees the evidence: `docs/figures/`, `docs/explorer.html`, `results/tables/` (small text
    tables), `submission/params_*.csv` and `manifest.json`, the executed notebooks. Never commit
    secrets; `.env` is ignored and unreadable to Claude.
13. **Cite the dataset** (CC BY 4.0, doi:10.5281/zenodo.24957323) on anything shared.
14. **The data win over the documents.** If the Miro card, the README or these docs contradict
    the files, follow the files, document the discrepancy in `docs/02-dataset.md` and add it to
    the open questions for the challenge contact.
15. Commits and pushes only when the user asks (`git commit`/`git push` require confirmation).

## Layout

```
.
├── CLAUDE.md               this file
├── README.md               human entry point
├── environment.yml         packages this problem relies on (shared env hackathon-microscopia)
├── pyproject.toml          package metadata for src/bondkin
├── .claude/                settings.json (permissions, env, no subagents) and commands/
├── docs/                   problem documentation (table above); docs/_inventory.md is generated
│   ├── challenge/           verbatim official material (read-only by convention) and all links
│   ├── figures/             published figures F1–F15 and F3_track.gif (generated, versioned)
│   └── explorer.html        interactive explorer of single tracks (generated, versioned)
├── scripts/
│   ├── py                   run Python in the project environment (use this)
│   ├── env_python.sh        resolves that environment's interpreter, machine-independently
│   ├── check_env.sh         environment, package and data check
│   ├── download_data.sh     Zenodo download + size/MD5/CRC check + read-only extraction
│   ├── inspect_dataset.py   dataset inventory → docs/_inventory.md
│   ├── make_figures.py      figures F1–F15 → results/figures/ (--publish: docs/figures/)
│   ├── make_explorer.py     docs/explorer.html from the stored fits (bondkin.explorer)
│   └── probes/              planning probes P1–P5 (evidence for the plan; not pipeline code)
├── config/                 constants.toml: global model constants with provenance (WP2 refits)
├── src/bondkin/            the package: io, prep, nuisance, ladder, baseline, constants,
│                            emission, spread, generator, hmm, fit, simulate, depletion,
│                            select, hierarchy, decide, events, submission, scoring, provenance,
│                            viz, explorer (07 § 13; explorer_template.html is its page)
├── tests/                  unittest checks and recovery tests on simulated movies (simtools.py)
├── notebooks/              01_demo (one movie end to end), 02_results_tour (all results), both
│                            executed, both with the track explorer embedded
│                            (bondkin.explorer); built by make_demo.py and make_tour.py
├── data/                   raw/ (READ-ONLY) · interim/ · processed/   [not versioned]
├── results/                tables/ (generated, versioned) · figures/ (scratch, not versioned)
└── submission/             generated answer folder (README, params_*.csv and manifest.json
                             versioned; bonds/ not)
```

## Code conventions

- Python ≥ 3.12 (env: 3.14), type hints where they help, docstrings with units on public
  functions. Line length 100.
- I/O in `bondkin.io`, maths in pure functions on NumPy arrays / DataFrames; no hard-coded
  absolute paths (use `bondkin.REPO_ROOT`, `bondkin.DATA_ROOT`; `BONDKIN_DATA` overrides the
  data location).
- Hot loops (forward–backward over millions of steps) in Numba; parallelise over movies with
  `joblib`. Cache transition matrices per (Δt, parameters).
- Intermediate tables in Parquet, not thousands of CSVs (WSL is slow with small files).
- Tests with the standard-library `unittest` (`scripts/py -m unittest discover -s tests -v`);
  every estimator gets a recovery test on simulated data with known parameters.

## Expected workflow

1. Verify inputs: `bash scripts/download_data.sh --verify`, `bash scripts/check_env.sh`.
2. Follow the master plan [`docs/04-technical-plan.md`](docs/04-technical-plan.md): read its
   § 0, take the first work package that is not done (WP1 valid submission and baseline, WP2
   emission law, WP3 engine, WP4 digital twin, WP5 depletion, WP6 test movies, WP7 decisions,
   WP8 hard settings, WP9 validation, WP10 deliverables), and build it to the specification in
   [`docs/07-model-and-methods.md`](docs/07-model-and-methods.md). One work package per session.
3. After each work package: score on the examples, update the plan's status board (§ 3.1) and
   the docs with what was learnt (facts in `02-dataset.md`, model and constants in
   `07-model-and-methods.md`).
4. Deadline: **17 December 23:59 EST** (18 December 00:59 Bolivia, 05:59 Central Europe).

## Project commands

| Command | Purpose |
|---|---|
| `/status` | where the project stands against the plan, and the next step |
| `/data` | re-verify the dataset and refresh the documented structure |
| `/estimator` | implement or change an estimator (emission model, HMM, kinetics) with the rules above |
| `/score` | score predictions on the examples with the organisers' `score.py` and log the result |
| `/review-science` | audit an analysis against the known pitfalls before trusting it |
| `/submission` | check both submissions (machine-scored folder and hackathon deliverables) |

## Scientific communication

- Say what you do not know. A declared uncertainty is worth more than a comfortable claim.
- Bond counts and rates inferred from motion are **model-based estimates**: state the model.
  "Dissociation vs cleavage" is resolved only statistically at the movie level, never per event.
- Distinguish what the data show from what the README asserts and from what we assume.
