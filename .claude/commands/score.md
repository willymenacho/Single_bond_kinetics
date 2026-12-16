---
description: Score predictions on the examples with the organisers' score.py and log the result
allowed-tools: Bash, Read, Edit, Write, Glob, Grep
---

Score the predictions named in `$ARGUMENTS` (a folder of bond files and/or a parameters CSV;
default `results/examples/bonds/` and `results/examples/params.csv`) with the organisers' scorer,
unmodified:

```bash
P=data/raw/Phage_tracking_kinetics_hackaton/public
scripts/py $P/score.py bonds  $P/examples_bonds/tracks            <bonds folder>
scripts/py $P/score.py params $P/examples_kinetics/kinetics.csv   <params.csv>
```

Before scoring, check the inputs: bond files named `<movie_id>.csv` with columns
`track_id, frame, bonds` covering every row of the three `examples_bonds` tracks files; a params
CSV with `movie_id, kon, koff, kdig, D_anchor` for the three `examples_kinetics` movies. Report
missing rows or movies instead of scoring a partial answer silently.

Then:

1. Show the scorer's output as printed.
2. Append one line to `results/tables/scores_log.md` (create it with a header if missing):
   date-time, git commit (or "uncommitted"), what was scored, bonds share exact / MAE per movie
   and overall, parameter log errors per parameter, and whether the method was tuned on these
   movies (in-sample) or not.
3. Compare with the previous best line in the log and say what changed.
4. Per parameter, point out the largest error and its movie; for kdig, say whether the
   zero/non-zero call was right for FZKVZK (truth 0) and the two others.

If the user asks to score simulated movies, use the same scorer with the simulator's truth files,
and label the log line "simulation" with the simulator settings and seed.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
