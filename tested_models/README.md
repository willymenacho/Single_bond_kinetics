# Other models we tried

Each folder keeps its own code, notes and results, and its git history. Bonds are the share of positions
with exactly the right number, on the same three real movies with known bonds. For reference, v5 gets
55.8 % and v6, our main solution, 56.5 %.

| Folder | Idea | Bonds | Outcome |
|---|---|---|---|
| [`lps_depletion_hmm/`](lps_depletion_hmm/) | physical HMM that follows how LPS runs out | **56.0 %** | **second solution** |
| [`hmm_pair_emission/`](hmm_pair_emission/) | v2, but each step depends on the bonds before and after it | 55.1 % | gain too small |
| [`lstm/`](lstm/) | neural network trained on the true bonds | 45.9 % | below the first HMM |
| [`free_hmm_bic/`](free_hmm_bic/) | HMM without physics; the data choose the number of states | 42.5 % | useful as a check |
| [`npe_sbi/`](npe_sbi/) | neural estimator of `koff` and `kdig`, trained on simulations | not applicable | worse than the v1 rule |

## What each one taught us

**`lps_depletion_hmm/`.** Written separately from v0–v5. It recovers the expected factor of 6 in `kon` when
LPS is 6 times higher (it gives 6.1), where v5 fails. Our second solution takes its bonds, `D_anchor`,
`kon` and the sum `koff + kdig`, and uses the v1 rules for the split and for `N` in test: see
[`v3c_submission/`](lps_depletion_hmm/v3c_submission/). The folder also holds the model's own later
version, with its own split.

**`hmm_pair_emission/`** (called v3 in its notes). The bonds improve by 0.1 points over v2. The gain is
consistent but about ten times smaller than expected. It was run only on the example movies.

**`lstm/`.** It learns from two of the three movies and is tested on the third. Its best configuration
gives 47.3 %, or 45.9 % when the configuration is chosen without looking at the test movie. Three movies
with answers are too few for this route.

**`free_hmm_bic/`.** It assumes neither rates nor a diffusion law. The number of states chosen by BIC does
**not** reveal `N`: with simulated movies of `N = 6` it picks 4. It did confirm the corrected diffusion law.
An improved variant reaches 54.5 %, but **only on simulated movies**; on real movies, at 5 s per frame, it
gets 40.3 %. This work led to v6.

**`npe_sbi/`** (called v4 in its notes). On simulated movies its `kdig` error is 0.55, against 0.18 for the v1
rule. More than doubling the simulations, from 14,000 to 30,000, changed only the third decimal: the limit
is the information in the tracks, not the amount of training.

## Notes

- Paths were adapted to this layout. The models were **not re-run** after the move.
- The notes inside `lstm/`, `hmm_pair_emission/`, `npe_sbi/` and `free_hmm_bic/` are in Spanish.
- Commands in those notes use the original folder names: `v3_hmm/` is now `hmm_pair_emission/`, `v4_hmm/` is
  `npe_sbi/` and `hmm_libre_bic/` is `free_hmm_bic/`.
