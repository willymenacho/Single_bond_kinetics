"""Parallel hyperparameter sweep for the LSTM bond model (CPU only, reto 2.11).

Trains many instances of the best model (cell=lstm, head=k) with different
hyperparameters, in parallel across CPU cores (no GPU on the cluster). Each
instance is checkpointed every --checkpoint-every epochs and evaluated on a
held-out movie (LOOV by default). After the sweep, the hyperparameters with the
best validation are kept: the summary ranks every config at every checkpoint
epoch, and the overall winner is saved to best.json.

Parallelism is across processes, not threads: a single LSTM run does not speed
up with many threads (measured ~25 s/epoch at 1 thread, ~12 s at 4, worse at 8),
so we run one process per (config, fold) with a single thread each.

Usage (from the repo root):
    uv run python -m scripts.lstm.sweep --configs 32 --epochs 40 --procs 64
    # quick single-fold check:
    uv run python -m scripts.lstm.sweep --configs 8 --epochs 10 --folds 1 --procs 8
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import polars as pl
import torch
from torch import nn

from .config import ModelConfig
from .data import TrackLoader
from .dataset import cached_features, make_windows
from .model import BondSeqModel

ROOT = Path(__file__).resolve().parents[2]
BOND_MOVIES = ["8PXAOX", "BWPU3Z", "9HV39E"]  # examples_bonds, all N=6
N_CLASSES = 6  # bonds 1..6 -> classes 0..5

# Hyperparameter search space. cell=lstm and head=k are fixed (best model).
SEARCH_SPACE = {
    "hidden": [32, 64, 128, 256],
    "layers": [1, 2],
    "window": [16, 32, 64],
    "dropout": [0.0, 0.1, 0.2],
    "bidirectional": [True, False],
    "lr": [3e-4, 1e-3, 3e-3],
}


def make_configs(n: int, seed: int) -> list[dict]:
    """Random search: sample n hyperparameter configs from the search space."""
    rng = np.random.default_rng(seed)
    configs = []
    for i in range(n):
        model = {
            "cell": "lstm",
            "head": "k",
            "hidden": int(rng.choice(SEARCH_SPACE["hidden"])),
            "layers": int(rng.choice(SEARCH_SPACE["layers"])),
            "window": int(rng.choice(SEARCH_SPACE["window"])),
            "dropout": float(rng.choice(SEARCH_SPACE["dropout"])),
            "bidirectional": bool(rng.choice(SEARCH_SPACE["bidirectional"])),
        }
        configs.append(
            {
                "id": f"c{i:03d}",
                "model": model,
                "lr": float(rng.choice(SEARCH_SPACE["lr"])),
                "batch_size": 256,
            }
        )
    return configs


def worker_init() -> None:
    """Each worker uses a single thread; parallelism is across processes."""
    torch.set_num_threads(1)


def evaluate(
    model: BondSeqModel, Xv: np.ndarray, bonds_v: np.ndarray
) -> tuple[float, float]:
    """Batched argmax prediction on the held-out movie; returns (exact, mae)."""
    preds = []
    model.eval()
    with torch.no_grad():
        for start in range(0, len(Xv), 8192):
            xb = torch.from_numpy(Xv[start : start + 8192])
            preds.append(model(xb).argmax(dim=1).numpy() + 1)
    d = np.abs(np.concatenate(preds) - bonds_v)
    return float((d == 0).mean()), float(d.mean())


def train_one(job: dict) -> dict:
    """Train one (config, fold) instance with checkpointing; returns its metrics."""
    model_cfg = ModelConfig(**job["model"])
    ckpt_dir = Path(job["outdir"]) / "checkpoints" / job["id"]
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    # CPU only (the cluster has no GPU).
    device = torch.device("cpu")

    # Cached features + windows for this config's window size.
    loader = TrackLoader()
    W = model_cfg.window
    feats = {m: cached_features(loader, m, "examples_bonds") for m in BOND_MOVIES}
    wins = {m: make_windows(feats[m], W, "k") for m in BOND_MOVIES}

    # LOOV split: hold out BOND_MOVIES[fold], train on the other two.
    held = BOND_MOVIES[job["fold"]]
    train_ids = [m for m in BOND_MOVIES if m != held]
    Xtr = np.concatenate([wins[m][0] for m in train_ids])
    ytr = np.concatenate([wins[m][1] for m in train_ids])
    Xv, _, _, _, bonds_v = wins[held]

    # Subsample the training set to control cost.
    if len(Xtr) > job["max_samples"]:
        idx = np.random.default_rng(job["seed"]).choice(
            len(Xtr), job["max_samples"], replace=False
        )
        Xtr, ytr = Xtr[idx], ytr[idx]

    torch.manual_seed(job["seed"])
    model = BondSeqModel(model_cfg, Xtr.shape[2], N_CLASSES).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=job["lr"])
    loss_fn = nn.CrossEntropyLoss()
    Xt = torch.from_numpy(Xtr)
    Yt = torch.from_numpy(ytr)

    results = []
    for epoch in range(1, job["epochs"] + 1):
        model.train()
        perm = torch.randperm(len(Xt))
        for start in range(0, len(Xt), job["batch_size"]):
            idx = perm[start : start + job["batch_size"]]
            opt.zero_grad()
            loss_fn(model(Xt[idx]), Yt[idx]).backward()
            opt.step()
        if epoch % job["checkpoint_every"] == 0:
            exact, mae = evaluate(model, Xv, bonds_v)
            torch.save(
                {
                    "model": model.state_dict(),
                    "config": job["model"],
                    "fold": job["fold"],
                    "epoch": epoch,
                    "exact": exact,
                    "mae": mae,
                },
                ckpt_dir / f"fold{job['fold']}_e{epoch:03d}.pt",
            )
            results.append({"epoch": epoch, "exact": exact, "mae": mae})
            print(
                f"[{job['id']} fold{job['fold']}] epoch {epoch}: "
                f"exact={exact:.3f} mae={mae:.3f}",
                flush=True,
            )

    (ckpt_dir / f"fold{job['fold']}.json").write_text(
        json.dumps(
            {"id": job["id"], "fold": job["fold"], "checkpoints": results}, indent=2
        )
    )
    return {"id": job["id"], "fold": job["fold"], "checkpoints": results}


def aggregate(results: list[dict], outdir: Path) -> dict:
    """Rank configs at every checkpoint epoch and save the overall winner."""
    rows = [
        {
            "id": r["id"],
            "fold": r["fold"],
            "epoch": c["epoch"],
            "exact": c["exact"],
            "mae": c["mae"],
        }
        for r in results
        for c in r["checkpoints"]
    ]
    if not rows:
        raise SystemExit("no checkpoints produced")
    df = pl.DataFrame(rows)
    df.write_csv(outdir / "summary_per_fold.csv")

    # Mean across folds per (config, checkpoint epoch), best exact first.
    by_epoch = (
        df.group_by("id", "epoch")
        .agg(
            pl.col("exact").mean().alias("mean_exact"),
            pl.col("mae").mean().alias("mean_mae"),
            pl.len().alias("n_folds"),
        )
        .sort(["mean_exact", "mean_mae"], descending=[True, False])
    )
    by_epoch.write_csv(outdir / "summary_by_epoch.csv")

    best = by_epoch.row(0, named=True)
    best_payload = {
        "id": best["id"],
        "epoch": int(best["epoch"]),
        "mean_exact": float(best["mean_exact"]),
        "mean_mae": float(best["mean_mae"]),
        "n_folds": int(best["n_folds"]),
    }
    (outdir / "best.json").write_text(json.dumps(best_payload, indent=2))
    return best_payload


def run_sweep(args: argparse.Namespace) -> None:
    outdir = Path(args.outdir)
    (outdir / "checkpoints").mkdir(parents=True, exist_ok=True)

    # Pre-build the feature cache once, before forking workers (outputs/ is
    # gitignored, so the cluster starts without it; this avoids every worker
    # racing to rebuild the same cache). Requires data/ to be present.
    loader = TrackLoader()
    for m in BOND_MOVIES:
        cached_features(loader, m, "examples_bonds")

    configs = make_configs(args.configs, args.seed)
    (outdir / "configs.json").write_text(json.dumps(configs, indent=2))

    folds = list(range(args.folds))  # 3 = LOOV over the 3 bond movies; 1 = quick check
    jobs = [
        {
            **cfg,
            "fold": fold,
            "epochs": args.epochs,
            "checkpoint_every": args.checkpoint_every,
            "max_samples": args.max_samples,
            "seed": args.seed,
            "outdir": str(outdir),
        }
        for cfg in configs
        for fold in folds
    ]
    print(
        f"sweep: {len(configs)} configs x {len(folds)} folds = {len(jobs)} jobs, "
        f"{args.epochs} epochs, checkpoint every {args.checkpoint_every}, procs={args.procs}"
    )

    t0 = time.time()
    results = []
    with ProcessPoolExecutor(max_workers=args.procs, initializer=worker_init) as ex:
        futures = [ex.submit(train_one, job) for job in jobs]
        for fut in as_completed(futures):
            results.append(fut.result())

    best = aggregate(results, outdir)
    print(f"\ndone in {time.time() - t0:.0f}s")
    print(
        f"best config: {best['id']} @ epoch {best['epoch']}  "
        f"mean_exact={best['mean_exact']:.3f} mean_mae={best['mean_mae']:.3f}"
    )
    print(f"summary: {outdir / 'summary_by_epoch.csv'}  best: {outdir / 'best.json'}")


def parse_args() -> argparse.Namespace:
    default_procs = int(os.environ.get("SLURM_CPUS_PER_TASK", "0")) or min(
        16, os.cpu_count() or 4
    )
    p = argparse.ArgumentParser(description="Parallel LSTM hyperparameter sweep (CPU).")
    p.add_argument(
        "--configs", type=int, default=32, help="number of configs to sample"
    )
    p.add_argument(
        "--epochs", type=int, default=40, help="training epochs per instance"
    )
    p.add_argument(
        "--checkpoint-every", type=int, default=10, help="checkpoint interval"
    )
    p.add_argument(
        "--folds", type=int, default=3, help="LOOV folds (3) or 1 for a quick check"
    )
    p.add_argument(
        "--procs", type=int, default=default_procs, help="parallel worker processes"
    )
    p.add_argument(
        "--max-samples", type=int, default=150_000, help="training subsample size"
    )
    p.add_argument("--seed", type=int, default=0, help="random seed")
    p.add_argument(
        "--outdir", type=str, default=str(ROOT / "outputs" / "lstm" / "sweep")
    )
    return p.parse_args()


def main() -> None:
    run_sweep(parse_args())


if __name__ == "__main__":
    main()
