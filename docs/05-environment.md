# Execution environment

## The environment is `hackathon-microscopia` (conda / Miniforge)

**Python 3.14.10**, channel `conda-forge`, shared with the team's other hackathon projects. No
other environment is created for this problem. On the machine it was set up on it lives under
`~/miniforge3/envs/hackathon-microscopia`, but nothing in the repository depends on that path:
the interpreter is resolved at run time.

Run Python through the wrapper; it never needs `conda activate`:

```bash
scripts/py scripts/inspect_dataset.py -o docs/_inventory.md
scripts/py -c "import bondkin; print(bondkin.DATA_ROOT)"
```

`scripts/py` sources `scripts/env_python.sh` and prepends the checkout's `src/` to `PYTHONPATH`,
so the local package `bondkin` imports without being installed. The interpreter is resolved in
this order:

1. `$PROJECT_PYTHON`, if it points at an executable (escape hatch);
2. the active environment, if `$CONDA_PREFIX` ends in the environment name;
3. `conda info --base`, then `~/miniforge3`, `~/mambaforge`, `~/miniconda3`, `~/anaconda3`,
   `/opt/conda`, `/usr/share/miniconda`.

The environment name comes from `$CONDA_ENV_NAME` (set in `.claude/settings.json`) and defaults
to `hackathon-microscopia`. `bash scripts/env_python.sh` prints the interpreter it picked.

Health check (interpreter, required imports, the `bondkin` package, GPU, data):

```bash
bash scripts/check_env.sh
```

On a new Linux machine with conda, `conda env create -f environment.yml` creates an environment
with the packages this problem relies on. The shared environment on the workstation has more.

## What is installed (relevant to 2.11)

Versions from `conda list -n hackathon-microscopia` on 15 December 2026.

| Area | Packages |
|---|---|
| Tables / numerics | `numpy` 2.4.5, `scipy` 1.17.1, `pandas` 3.0.3, `pyarrow` 24.0.0 (Parquet engine), `numba` 0.65.1 |
| Fitting / statistics | `lmfit` 1.3.4, `statsmodels` 0.14.6, `scikit-learn` 1.8.0, `optuna` 4.8.0, `sympy` 1.14.0 |
| Deep learning | `pytorch` 2.10.0 (GPU build, CUDA 13.2), `torchvision` 0.26.0, `timm` |
| Tracking utilities | `trackpy` 0.7 (MSD, drift) |
| Plotting | `matplotlib` 3.10.9, `seaborn` 0.13.2, `plotly` 6.6.0 |
| Notebooks | `jupyterlab` 4.5.7, `notebook` 7.5.6, `ipykernel` 7.2.0, `ipywidgets` |
| Performance | `numba`, `joblib` 1.5.3, `dask` 2026.3.0 |
| Other | `tqdm`, `tabulate` 0.10.0 (Markdown tables), `anthropic` SDK |

What matters for this problem:

- **`numba`** for the forward–backward recursions of the HMM over ~150 movies × ~500 tracks;
  plain NumPy loops in Python would be too slow.
- **`scipy.linalg.expm`** for the exact transition matrix exp(Q·dt) of the birth–death chain
  (needed at dt = 5 s), and `scipy.optimize` for per-movie likelihood fits.
- **`pytorch`** only if a learned segmenter is trained on simulated tracks (plan option B).
- **`pyarrow`** to read the Parquet track files.

## Not installed (absence is expected)

None is required; each has a replacement with what is installed.

| Package | What for | Replacement |
|---|---|---|
| `hmmlearn`, `pomegranate` | generic HMMs | our own constrained (tri-diagonal) HMM in NumPy/Numba: the ±1 structure and time-dependent rates do not fit generic libraries well anyway |
| `ruptures` | change-point detection | sliding-window likelihood ratio, or the HMM itself |
| `andi-datasets` | anomalous-diffusion simulators | our own simulator of the README model (`bondkin` will hold it) |
| `pymc`, `emcee` | Bayesian posteriors | Laplace approximation / profile likelihood with `scipy`, bootstrap over tracks |

> **Rule:** nothing gets installed into `hackathon-microscopia` without asking first. If something
> is needed, propose `conda install -n hackathon-microscopia -c conda-forge <package>` (or `pip`
> inside the environment as a fallback), wait for an answer, and record it here and in
> `environment.yml`. The environment is shared with other projects: never remove or downgrade
> packages.

## GPU

`pytorch-gpu` 2.10 with CUDA 13.2. An NVIDIA RTX 3060 is visible from WSL2 (as recorded for
the shared environment on 15 December 2026; re-check with `bash scripts/check_env.sh`). The GPU
is only useful for a learned segmenter; the HMM route is CPU-bound and should be parallelised
over movies with `joblib`.

```bash
scripts/py -c "import torch; print(torch.cuda.is_available(), torch.cuda.device_count())"
```

## Platform

Linux under **WSL2** (kernel 6.6, microsoft-standard). 28 logical cores (`nproc`, 15 December
2026) and about 15 GB of RAM are visible to WSL: run per-movie jobs with `joblib` on about 20
workers with `NUMBA_NUM_THREADS=1` each.
one movie's tracks fit easily (the largest Parquet files are a few MB), but do not load all
150 movies with every derived column at once without checking memory.

- No display: scripts use the matplotlib **`Agg`** backend (forced through `MPLBACKEND` in
  `.claude/settings.json`) and save figures to `results/figures/`.
- The WSL filesystem is slow with many small files. Keep intermediate tables in Parquet;
  the `submission/bonds/` folder will hold 150 CSV files, which is fine.
- `PYTHONHASHSEED=0` and `PYTHONNOUSERSITE=1` are set for Claude Code sessions to keep runs
  reproducible and isolated from `~/.local` packages.

## Reproducibility

- `environment.yml` lists the packages this problem uses, not a lock file. To record the resolved
  versions: `conda env export -n hackathon-microscopia | sed '/^prefix:/d' > environment.lock.yml`
  (review it before sharing: it contains platform-specific builds).
- Fixed random seeds, written down, in every simulation, bootstrap or training run.
- `data/` is not versioned. `bash scripts/download_data.sh` downloads the archive from Zenodo,
  checks size and MD5 and extracts it; `bash scripts/download_data.sh --verify` re-checks both.
