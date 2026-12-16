---
description: Audit a 2.11 analysis against the known pitfalls before trusting it
allowed-tools: Bash, Read, Glob, Grep
---

Audit the analysis named in `$ARGUMENTS` (a module, notebook, figure, score or the whole
pipeline). This is a critical review: look for reasons **not** to believe the result. Do not fix
anything yet; report.

Go through these one by one and say **OK / problem / not applicable** for each, with the evidence
(file and line, or command output) or "could not check this":

**Units and time**
1. Positions µm, time s, D µm²/s, rates 1/s, everywhere (names, tables, axes)?
2. Each movie's own `dt_s` used? Δt computed from `frame`, so gaps (up to 6 frames) give longer
   steps instead of being treated as one frame?

**Emission model**
3. Positional noise and wobble modelled (σ² fitted per movie), or is D of high-k states inflated?
4. D(k) form stated and checked against `examples_bonds` (D_anchor/(k + δ), δ ≈ 0.25, so
   D(1) ≈ 0.8·D_anchor)? Is δ allowed to differ by movie/particle type where the data ask for
   it? Is the per-particle mobility scale (sd ≈ 13 %) marginalised with a prior, not ignored
   and not fitted freely?
5. At dt = 5 s (C11), are several events within a frame handled (exact exp(QΔt), mixture)?

**HMM / bonds**
6. Transitions restricted to the birth–death structure with the README rates, discretised exactly?
7. Boundary conditions: landing start (k = 1, sometimes 2), detachment end (k = 1) vs censored
   end at the last frame?
8. Every position answered, values in 1…N, N inferred (not defaulted) for test movies?
9. Mode vs median decoding chosen deliberately for the score?

**Kinetics**
10. kon and kloss from event counts over the right exposures ((N − k)·c(t) and k)? Detachments
    counted as down-steps? Right-censored ends not counted as detachments?
11. koff/kdig split: is the c(t) model stated, does it use B_all = B_obs / label_fraction, how is
    L0 calibrated, and is the kdig = 0 call tested with a calibrated threshold?
12. D_anchor: is it the ladder parameter (not the k = 1 mobility, which is ≈ 0.8·D_anchor),
    and is it checked against `examples_kinetics` truth for bias?
13. Effect of the per-particle ±20 % rate spread and of the 5-position minimum assessed?

**Validation and claims**
14. Scores from the unmodified `score.py`? Which numbers are in-sample (tuned on the same
    example movies) and which are validated on held-out or simulated data?
15. Any tuning on `test/` or condition-level answers copied to movies?
16. Seeds fixed, one command regenerates the result?
17. Do the conclusions claim more than "model-based estimates from motion"? Is
    "dissociation vs cleavage" presented as a movie-level statistical split, not per event?

Close with:
- the **three most serious problems**, ordered by how much they would change the score or the
  conclusions;
- which results **hold** as the analysis stands;
- what it would take to support the rest.

Reply in the language of the question; write everything that lands in the repository in English
(see CLAUDE.md). Do not use subagents.

$ARGUMENTS
