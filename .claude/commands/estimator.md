---
description: Implement or change an estimator (emission model, HMM bond decoder, kinetics, simulator) under the project rules
allowed-tools: Bash, Read, Edit, Write, Glob, Grep
---

Implement the component described in `$ARGUMENTS` inside `src/bondkin/` (for example "D(k)
emission model with positional noise", "tri-diagonal HMM with exact exp(QΔt) and gaps",
"pooled kon/kloss MLE from expected counts", "c(t) depletion fit and kdig test",
"Gillespie simulator of the README model").

Before writing code:

1. Read the work package in `docs/04-technical-plan.md` § 6 and the sections of
   `docs/07-model-and-methods.md` it names (equations, module names, acceptance checks). Read
   `docs/02-dataset.md` for the verified data facts and `docs/03-background.md` for the pitfalls.
2. Write down, in the module docstring, the model/likelihood being implemented and every
   assumption (D(k) form, noise model, boundary conditions, c(t) model, how gaps and censoring
   enter).

Requirements (not suggestions):

- **Units** in names and docstrings: µm, s, µm²/s, 1/s. Δt from `frame` and the movie's own
  `dt_s`; never assume 1 s or consecutive rows.
- **Bond answers cover every position**; values in 1…N; N passed explicitly (unknown for test
  movies: it must come from a model choice, not a default).
- **Censoring and boundaries**: landing start (k = 1 prior, k = 2 possible), detachment end vs
  end-of-movie censoring, gaps of several frames, several events per frame at large dt.
- **Explicit NaN or a raised error** when something is not estimable; never a silent 0.
  (A deliberate kdig ≈ floor is a documented decision, not a fallback.)
- **Counted filters**: any track or position excluded from fitting is counted and returned.
- **Speed**: Numba for per-step recursions; check the run time on the largest movie
  (dt = 0.2 s, ~1.8 M positions).
- **Recovery test** in `tests/`: simulate data with known parameters and check that the estimator
  recovers them within a stated tolerance. Fixed seed. Run it.
- **Score** on the examples with the organisers' `score.py` where it applies (use `/score`) and
  compare with the previous best.

Afterwards: show the real test and score output, and summarise in 5 lines what the component
does, which bias it handles, what is in-sample and what remains unvalidated. Update the plan's
status and the docs with anything learnt.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
