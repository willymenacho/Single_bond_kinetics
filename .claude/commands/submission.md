---
description: Check both 2.11 submissions (machine-scored folder and hackathon deliverables) and say what is missing
allowed-tools: Bash, Read, Glob, Grep
---

Review the state of the submission against `docs/06-submission.md`. Check every point against
facts in the repository, not from memory.

**A. `submission/` folder (machine-scored)**

- `params_data.csv` and `params_test.csv`: 75 rows each, movie order of the templates, columns
  `movie_id, kon, koff, kdig, D_anchor`, all finite and ≥ 0. Flag kdig exactly 0 (expensive if
  wrong; see the cost table) and any parameter far outside the range seen in the examples.
- `bonds/`: 150 files `<movie_id>.csv` with `track_id, frame, bonds`; for each, the (track_id,
  frame) set equals the tracks file's; bonds are integers in 1…N, with N = 18 only where it was
  inferred or known (C01, C03 and the test movies classified as N = 18).
- Run the validator if it exists (`bondkin.submission.validate`), otherwise check with a short
  script through `scripts/py`.
- Latest scores on the examples in `results/tables/scores_log.md`, and the commit that produced
  the submission.
- Hand-in channel for this folder confirmed with the organisers?

**B. Hackathon deliverables (jury)**

- ~2-minute video, 1–2-page summary, public code link: ready?
- `README.md` explains problem, installation, data download, reproduction and results?
- `environment.yml` matches what the code imports? Licence chosen and present?
- `data/` and `submission/*` outside git; `bash scripts/download_data.sh --verify` passes?
- Figures in `results/figures/` labelled with units and counts, and their published copies in
  `docs/figures/` regenerated (`scripts/py scripts/make_figures.py --publish`)? Notebooks
  (`notebooks/01_demo.ipynb`, `02_results_tour.ipynb`) and `docs/explorer.html` rebuilt after
  the last change of the answers?
- Limitations written (in-sample scores, kdig identifiability, N = 18, dt = 5 s, high noise)?
- Dataset cited (Conca & Bally 2026, doi:10.5281/zenodo.24957323, CC BY 4.0)?
- Team card in the Miro **Teams** frame with `Challenge: 2.11` and the repository URL? (Done by
  hand in Miro; flag it if there is no record.)

For each point: ✅ done (with the evidence), ⚠️ half done (what is missing), ❌ not done.

Finish with **what has to happen next**, ordered by impact, and an honest estimate of whether it
fits before **17 December 23:59 EST (18 December 00:59 Bolivia, 05:59 Central Europe)**. If
something does not fit, say what to cut, using the priorities in `docs/04-technical-plan.md`.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
