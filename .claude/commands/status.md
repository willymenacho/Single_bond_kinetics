---
description: Summarise where project 2.11 stands against the plan and what comes next
allowed-tools: Bash, Read, Glob, Grep
---

Give a short, honest diagnosis of the state of the project. Do not write files.

Gather the facts (do not assume):

1. Data: `bash scripts/download_data.sh --verify` and `du -sh data/* 2>/dev/null`.
2. Environment: `bash scripts/check_env.sh`. Report failures explicitly.
3. Code: what is in `src/bondkin/`, `scripts/`, `tests/` and `notebooks/` (files, and whether
   they hold real content). Run the tests if any exist: `scripts/py -m unittest discover -s tests -v`.
4. Results: what is in `results/` and `submission/` (count the files in `submission/bonds/`,
   check `params_data.csv` and `params_test.csv` exist). Read `results/tables/scores_log.md` if present.
5. Git, if a repository exists: `git status --short | head -20` and `git log --oneline -5`.

Then answer, in no more than 20 lines:

- **Current work package** per the status board in `docs/04-technical-plan.md` § 3.1 (WP1
  submission plumbing + baseline · WP2 emission law · WP3 engine and HMM bonds · WP4 digital
  twin · WP5 depletion and κ profiles · WP6 test movies: N and class · WP7 hierarchy and
  decisions · WP8 hard settings · WP9 validation · WP10 deliverables), which submission
  version is archived (v0–v3), and which decision gates (G1–G8) are open.
- **Done** / **half done** / **not started**, with the facts that back each.
- **Latest scores** on the examples (bonds share exact and MAE; parameter log errors), with the
  date and whether they are in-sample.
- **The next concrete step**, exactly one: whichever gets closest to a valid, better submission.
- **Open risks** from the plan that are still unmitigated (kdig split, N for test movies, dt = 5 s,
  high noise, run time, submission channel).
- Whether the schedule of the plan (§ 8) still holds, and if not, what the cut order (§ 11)
  says to drop.
- Calendar: submission closes **17 Dec 23:59 EST (18 Dec 00:59 Bolivia, 05:59 Central Europe)**;
  say how many hours remain from the current time.

If part of the plan no longer makes sense given the data or the results, say so plainly instead
of following the plan out of inertia.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
