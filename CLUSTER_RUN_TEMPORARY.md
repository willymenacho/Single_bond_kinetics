# TEMPORARY — running the WP5 depletion profiles (`v2c`) on a cluster

> **Delete this file when the run is finished and its results are back on the workstation**
> (`git rm CLUSTER_RUN_TEMPORARY.md && git commit -m "Remove temporary cluster instructions"`).
> It describes one computation, not the project; the permanent documentation is in `docs/`.

Written 16 December 2026 (UTC). Branch `pabloux/problem-2.11` of `Single_bond_kinetics`, which
holds a copy of the problem 2.11 project (code, docs, configuration; no data, no outputs). The
examples below target MOGON (SLURM, `module load lang/Python`, 64-core nodes, as in
`v0_hmm/mogon/` on `main`); `<cuenta>` and `<particion>` are placeholders.

---

## 1. What this job is

It is not a neural-network training. It is the **profile likelihood of LPS depletion** for each
of the 156 movies (75 `data/`, 75 `test/`, 3 `examples_bonds/`, 3 `examples_kinetics/`):

- for every movie, a grid of c(T) = 1.00, 0.95, 0.90, … (LPS left at the end of the movie);
- at each grid value the movie's hidden Markov model of bond counts is re-fitted (kon, kloss,
  mobility drift β; per-track mobility scales re-estimated; per-track rate multipliers
  integrated with 3 × 3 Gauss–Hermite nodes); the maximised log-likelihood is stored;
- the scan stops 6 log units below the profile's maximum.

Model and reasons: `docs/07-model-and-methods.md` § 6.6 and § 7.1. Code:
`src/bondkin/depletion.py` (`profile_binding`), driver `scripts/run_profiles.py`.

**Why it is being re-run (`v2c`).** The previous batch (`v2d`) did one fit alternation per grid
value; the first value (c = 1) came out up to 3.4 log units too low and later values up to 0.9
too low, a false preference for depletion. `v2c` iterates every grid value until the
log-likelihood changes by less than 0.1 (at most 8 alternations at c = 1, 6 elsewhere). This
costs about 3–4× more CPU.

**What a cluster buys.** One movie runs on **one core** (the driver pins BLAS to one thread);
movies run in parallel. So:

| Movie type | count | previous batch (`v2d`), one core | expected now (`v2c`), one core |
|---|---|---|---|
| N = 6, dt = 1 s | 126 | median 17 min, max 53 min | ≈ 1 h, max ≈ 3 h |
| N = 6, dt = 0.2 s (thinned to 1 s) | 10 | median 19 min, max 22 min | ≈ 1–1.3 h |
| N = 6, dt = 5 s | 10 | median 7 min, max 11 min | ≈ 25–40 min |
| N = 18, dt = 1 s (C01, C03) | 10 | median 57 min, max 2.5 h | ≈ 3–4 h, max ≈ 7–10 h |

Total ≈ 170–230 CPU-hours (57 for `v2d`). **The wall time can never be shorter than the
heaviest movie** (XT07RS or PXS1LE, ≈ 7–10 h on one core): more than ~60 cores does not help.
The workstation started those N = 18 movies first (16 Dec, 12:15 UTC), so the useful work for the
cluster is the many light and medium movies (see § 6 for how to split without duplicating).

Measured on the workstation (28 cores, fully loaded): the three kinetics examples took 41–48 min
each (5–17 min in `v2d`); cheap test movies ≈ 18 min. Memory: ≈ 0.4 GB per worker.

---

## 2. Get the code

On the cluster (login node), from GitHub:

```bash
git clone -b pabloux/problem-2.11 https://github.com/willymenacho/Single_bond_kinetics.git sbk_p211
cd sbk_p211
```

If the branch is not on GitHub, carry it as a bundle:

```bash
# workstation
git -C ~/Microscopia/Single_bond_kinetics bundle create sbk_p211.bundle pabloux/problem-2.11
scp sbk_p211.bundle <user>@<cluster>:~/
# cluster
git clone -b pabloux/problem-2.11 ~/sbk_p211.bundle sbk_p211 && cd sbk_p211
```

All paths below are relative to this clone (`~/sbk_p211`).

Do not edit `src/` or `scripts/` on the cluster: the profiles must come from the same code on
both machines. The code version written into every output (`code` field) is this repository's
commit hash, which differs from the workstation's `problem_2.11` hashes; that is expected.

---

## 3. Python environment

Python ≥ 3.12 (the workstation uses 3.14.10). Packages this job imports: `numpy`, `scipy`,
`pandas`, `pyarrow`, `numba`, `joblib`, `threadpoolctl`; `matplotlib` only for the figure.

**MOGON (module + venv, once, on the login node):**

```bash
module purge; module load lang/Python
python3 --version                       # must be ≥ 3.12; otherwise pick a newer lang/Python module
python3 -m venv venv_p211
source venv_p211/bin/activate
pip install -q --upgrade pip
pip install -q numpy scipy pandas pyarrow numba joblib threadpoolctl matplotlib
deactivate
```

and in every shell or job script:

```bash
module load lang/Python
export PROJECT_PYTHON=$PWD/venv_p211/bin/python
```

**With conda instead:**

```bash
conda create -n hackathon-microscopia -c conda-forge python=3.14 \
    numpy scipy pandas pyarrow numba joblib threadpoolctl matplotlib
```

Always run Python through the wrapper, which uses `$PROJECT_PYTHON` (or finds the conda
environment) and puts `src/` on the path:

```bash
scripts/py -c "import bondkin, numba; print(bondkin.DATA_ROOT, numba.__version__)"
```

A conda environment with another name: `export CONDA_ENV_NAME=<name>`.

Keep every worker single-threaded:

```bash
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
       MPLBACKEND=Agg PYTHONHASHSEED=0
```

Smoke test (a few seconds; must print `OK`):

```bash
scripts/py -m unittest tests.test_depletion tests.test_hmm
```

---

## 4. Data

### 4.1 The dataset (636.6 MB download, ≈ 1.4 GB on disk with the extraction)

```bash
bash scripts/download_data.sh            # login node (compute nodes may have no internet)
bash scripts/download_data.sh --verify   # check only
```

Source: doi:10.5281/zenodo.24957323 (CC BY 4.0), archive `Phage_tracking_kinetics_hackaton.zip`,
MD5 `16cca1c05ed7f1a813003d18117a3ddb`. If the dataset already sits elsewhere on the cluster,
set `export BONDKIN_DATA=/path/to/Phage_tracking_kinetics_hackaton/public` instead: the folder
that contains `data/`, `test/`, `examples_bonds/`, `examples_kinetics/` and the `*.csv` tables
(a `datos/` folder with that layout, as used by `v0_hmm`, works too).
`data/raw/` is read-only: never modify it.

### 4.2 The inputs of this job: the v2 fits and posteriors (≈ 680 MB)

`run_profiles.py --fit-version v2` reads, for every movie,
`data/processed/fits/v2/<set>/<movie>.json`, `…/<movie>_tracks.parquet` and
`data/processed/posteriors/v2/<set>/<movie>.parquet`. Copy them from the workstation (preferred:
identical inputs):

```bash
# from the workstation, inside ~/problem_2.11
rsync -a --relative data/processed/fits/v2 data/processed/posteriors/v2 \
      <user>@<cluster>:~/sbk_p211/
```

Fallback, regenerate them on the cluster (deterministic; ≈ 30 min + a few min on 20 cores):

```bash
scripts/py scripts/run_fit.py --version v2 --free-delta --jobs 20
scripts/py scripts/run_decode.py --version v2 --jobs 20
```

### 4.3 Profiles already finished on the workstation

The driver skips every movie whose `data/processed/profiles/v2c/<set>/<movie>.json` exists, so
copy the finished ones first:

```bash
# from the workstation
rsync -a --relative data/processed/profiles/v2c <user>@<cluster>:~/sbk_p211/
```

---

## 5. Run on one node

```bash
scripts/py scripts/run_profiles.py --fit-version v2 --out-version v2c --drift \
    --jobs <cores> > results/logs/run_profiles_v2c_cluster.log 2>&1
```

These are exactly the workstation's settings: `--thin-to-s 1.0`, `--u-nodes 3 --v-nodes 3
--x-nodes 1` and the convergence settings are the defaults; do not change them, or the profiles
of the two machines will not be comparable. Add `--reverse` to take the cheapest movies first
(the default order is heaviest first). The run is resumable: kill it and start it again, finished
movies are skipped (`--force` would recompute them; do not use it).

Outputs per movie: `data/processed/profiles/v2c/<set>/<movie>.csv` (the profile) and `.json`
(summary). Logs: `results/logs/profiles/v2c/<movie>.log` (live, one line per fit alternation)
and `results/logs/profiles/v2c/_finished.txt` (one line per finished movie with its c(T)).

---

## 6. Run on several nodes (SLURM) without duplicating work

With 64-core nodes, two nodes give one core per remaining movie (≈ 120 when this was
written); more nodes do not shorten the run. Split the movies that are not finished into
balanced chunks (cost proxy N² × frames × tracks, the
driver's own ordering; greedy assignment to the lightest chunk):

```bash
mkdir -p cluster_chunks
scripts/py - <<'EOF'
import numpy as np, bondkin
from pathlib import Path
N_CHUNKS = 2                                     # one chunk per node
done = {p.stem for p in (bondkin.PROCESSED_DIR / "profiles" / "v2c").glob("*/*.json")}
jobs = []
for s in bondkin.SETS:
    for _, r in bondkin.load_movies(s).iterrows():
        if r.movie_id in done:
            continue
        n = float(r.get("max_multivalency", 6) or 6)
        n = 6.0 if np.isnan(n) else n
        jobs.append((n**2 * min(float(r.n_frames), 3600.0) * float(r.n_tracks), r.movie_id))
jobs.sort(reverse=True)
load, chunks = np.zeros(N_CHUNKS), [[] for _ in range(N_CHUNKS)]
for cost, m in jobs:
    i = int(np.argmin(load)); load[i] += cost; chunks[i].append(m)
for i, c in enumerate(chunks):
    Path(f"cluster_chunks/chunk_{i:02d}.txt").write_text(" ".join(c) + "\n")
print(len(jobs), "movies in", N_CHUNKS, "chunks; relative load", np.round(load / load.max(), 2))
EOF
```

SLURM array, one chunk per node (save as `v2c.sbatch`; submit from `~/sbk_p211` with
`mkdir -p log && sbatch v2c.sbatch`; check the node size with
`sinfo -p <particion> -o "%n %c %m" | head`):

```bash
#!/bin/bash -l
#SBATCH -J wp5_v2c
#SBATCH -o log/v2c_%A_%a.o
#SBATCH -e log/v2c_%A_%a.err
#SBATCH -A <cuenta>
#SBATCH -p <particion>
#SBATCH --array=0-1
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --mem=100G
#SBATCH -t 0-12:00:00
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
module load lang/Python
export PROJECT_PYTHON=$PWD/venv_p211/bin/python
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
       MPLBACKEND=Agg PYTHONHASHSEED=0
CHUNK=$(printf "cluster_chunks/chunk_%02d.txt" "$SLURM_ARRAY_TASK_ID")
echo "$(hostname -s) job $SLURM_JOB_ID chunk $CHUNK cpus $SLURM_CPUS_PER_TASK"
scripts/py scripts/run_profiles.py --fit-version v2 --out-version v2c --drift \
    --jobs "$SLURM_CPUS_PER_TASK" --movies $(cat "$CHUNK")
echo "FINISHED"
```

Memory measured ≈ 0.4 GB per worker, so 100 GB is ample for 64 workers. If SLURM kills the
job at the time limit, submit it again: finished movies are skipped.

Chunks are disjoint, so nodes never compute the same movie. With a shared file system the
`_finished.txt` file is appended by every node; that is harmless.

**The workstation keeps running** (it was not stopped). It checks for a finished `.json` when it
starts each movie, so copying the cluster's results back regularly makes it skip them:

```bash
# from the workstation, every 30–60 min while both run
rsync -a --ignore-existing <user>@<cluster>:~/sbk_p211/data/processed/profiles/v2c/ \
      ~/problem_2.11/data/processed/profiles/v2c/
```

A movie computed on both machines gives the same profile (same code, inputs and settings; at
most rounding differences); keep either copy (`--ignore-existing` keeps the workstation's).

---

## 7. Monitoring

```bash
wc -l results/logs/profiles/v2c/_finished.txt                 # finished movies (of 156)
ls data/processed/profiles/v2c/*/*.json | wc -l               # same count, from the outputs
tail -f results/logs/profiles/v2c/XT07RS.log                  # one movie, live
grep -h "done in" results/logs/profiles/v2c/*.log | wc -l     # finished, from the movie logs
```

A movie log prints one line per fit alternation (`c_end 0.95 alternation 2: ll …`) and a summary
line per grid value (`n_alternations` 2–4 is normal; 6–8 at every value would mean the 0.1
tolerance is not being met and should be reported).

---

## 8. Bring the results back and finish (on the workstation)

```bash
rsync -a --ignore-existing <user>@<cluster>:~/sbk_p211/data/processed/profiles/v2c/ \
      ~/problem_2.11/data/processed/profiles/v2c/
rsync -a <user>@<cluster>:~/sbk_p211/results/logs/profiles/v2c/ \
      ~/problem_2.11/results/logs/profiles/v2c_cluster/
ls ~/problem_2.11/data/processed/profiles/v2c/*/*.json | wc -l      # must be 156
```

Then, on the workstation (`~/problem_2.11`), the post-processing (minutes; it needs the
`predictions/v2` store, which only the workstation has):

1. Tempering τ: measured on the 24 converged twins (`results/tables/depletion_twin_conv_rows.csv`,
   16 Dec 2026): −2 · mean ℓ(truth) = 0.95, truth outside the 95 % interval in 1 of 24, no null
   twin excluding c = 1. So **τ = 1** (no tempering; the old τ = 2 compensated the convergence
   defect).
2. `scripts/py scripts/landing_profiles.py --profiles v2c --jobs 8`
3. `scripts/py scripts/kdig_from_profiles.py --profiles v2c --base v2 --out v3 --temper 1.0 --write-constants`
   (check gate G5 and the population bound in `results/tables/lref_calibration.md`)
4. `scripts/py scripts/make_submission.py --version v3`
5. `scripts/py scripts/score_examples.py --version v3 --in-sample partly --what "v3: converged depletion profiles (v2c)"`
6. `scripts/py scripts/plot_depletion.py --profiles v2c --temper 1.0`
7. Update the numbers in `docs/07-model-and-methods.md` § 6.6 and § 7.1, `docs/04-technical-plan.md`,
   `docs/02-dataset.md`, `README.md` and `CLAUDE.md` (they still quote the `v2d` values).

---

## 9. Checklist and rules

- [ ] Same branch and commit on both machines; no local edits on the cluster (the `venv_p211/`,
      `log/` and `cluster_chunks/` folders are local helpers: do not commit them).
- [ ] `scripts/py -m unittest tests.test_depletion tests.test_hmm` prints `OK` on the cluster.
- [ ] Inputs copied (`fits/v2`, `posteriors/v2`) and finished profiles copied before starting.
- [ ] 156 `.json` files in `data/processed/profiles/v2c/` at the end.
- [ ] No data, profiles, logs or submissions committed (`data/`, `results/`, `submission/*` are
      ignored; keep it that way). Never commit credentials or cluster account details.
- [ ] `test/` stays blind: the profiles are fitted per movie without any answer; nothing is tuned
      on test movies.
- [ ] Delete this file when done (top of the page).

Dataset: Conca, D. V., & Bally, M. (2026). *Questions Hackaton December 2026* [Data set].
Zenodo. https://doi.org/10.5281/zenodo.24957323 — CC BY 4.0.
