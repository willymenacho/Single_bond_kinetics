---
description: Re-verify the 2.11 dataset and refresh its documented structure in docs/02-dataset.md
allowed-tools: Bash, Read, Edit, Write, Glob, Grep
---

Verify the dataset and keep its documentation true to the files (no assumptions).

1. Integrity: `bash scripts/download_data.sh --verify` (expected archive MD5
   `16cca1c05ed7f1a813003d18117a3ddb`, 176 extracted entries). If the data are missing, say how to
   get them (`bash scripts/download_data.sh`, ~637 MB from Zenodo) and stop.
2. Inventory: `scripts/py scripts/inspect_dataset.py -o docs/_inventory.md` (generated, git-ignored).
3. Compare `docs/_inventory.md` and any extra check asked for in `$ARGUMENTS` with
   `docs/02-dataset.md`: counts per set, condition table, columns and units, `t_s = frame·dt_s`,
   frame 0 absent, gaps, minimum track length, right censoring, positions outside the field,
   the examples' bond statistics and D(k) table.
4. Update only facts that are stale or new, with the date and the command that produced them.
   Keep "descriptive hints" separate from verified facts. Keep the open questions until the
   challenge contact answers them.

Never modify, move or delete anything under `data/raw/`. Treat `test/` as blind: describe its
structure, never tune on it.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
