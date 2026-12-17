# Video script — Challenge 2.11, ~2 minutes

Narration in English, about 280 words (≈ 140 words per minute). Every number below is taken from
`docs/08-results.md`; do not change one without changing it there. Figures are the PNG files in
`results/figures/` (regenerate with `scripts/py scripts/make_figures.py`). Recording is done by a
person; this file only gives the words and the images.

| Time | On screen | Narration |
|---|---|---|
| 0–15 s | Title card: "Counting phage–LPS bonds from motion alone". Then F3 (one track: step length, true and inferred bond count). | A phage lands on a membrane and grabs the bacterial sugar LPS with up to six — or eighteen — tailspikes. Every bond slows it down. Can we count its bonds, at every moment, from its motion alone? |
| 15–40 s | F2 (the mobility ladder), then F1 (pipeline). | We did not train a black box on six example movies. We wrote down the physics and inverted it. In the data, each bond divides the mobility by a fixed law, D(k) = D_anchor over k plus 0.2 — not simply over k. Every particle also has its own mobility. A hidden Markov model with exactly these ingredients gives, for every position, the probability of each bond count, and fits the binding and loss rates of each movie. |
| 40–70 s | F3 again, zoomed on a stretch where the inferred count lags the truth; then F6a (calibration). | The answer is honest about what is visible. Neighbouring bond counts differ in mobility by less than a factor two, while a single step scatters by a hundred percent. So four in five individual bond changes cannot be seen one by one — on real data and on our simulator alike — and the model's probabilities are calibrated: when it says seventy percent, it is right seventy percent of the time. |
| 70–95 s | F4 (depletion clocks: c(t) per condition). | Release and cleavage look the same on a single particle. They differ on the surface: only cleavage uses up LPS, so binding slows down during the movie. We measure that clock in every movie. Pooling movies of the same condition, about half of the losses are cleavage wherever the enzyme works — and none at all in the condition where it does not. |
| 95–110 s | F5 (ceiling), then the score table from the summary. | Why trust it? On a digital twin with known truth, fitted parameters decode bonds as well as the true ones: we sit at the information limit. On the example movies, the rates come within one to thirty percent of the truth, and the number of binding sites is right in eighty-one of eighty-one movies. |
| 110–120 s | F7 (atlas), then a closing card with the repository URL and the dataset citation. | For the experiment: to tell cleavage from release in one movie, deplete the surface — more phages, more LPS or longer movies. To count bonds, film fast. Code and data are open. |

Closing card text:

- Code: github.com/willymenacho/Single_bond_kinetics
- Data: Conca, D. V., & Bally, M. (2026), Zenodo, doi:10.5281/zenodo.24957323 (CC BY 4.0)
- Challenge 2.11, Microscopy Hackathon 3

Checks on the numbers used:

- "over k plus 0.2": δ = 0.226 pooled over the bond examples with their true k (WP2); fitted
  per movie in the submission, median 0.24 over the 150 scored movies;
  `07-model-and-methods.md` § 1 item 3.
- "four in five ... cannot be seen one by one": event recall 0.199 on the bond examples, F1 0.27
  (real) against 0.275 (twins); `08-results.md` § 4.
- "within one to thirty percent": mean |log10 error| on the kinetics examples, kon 0.005 (1 %),
  D_anchor 0.004 (1 %), kdig 0.077 (19 %), koff 0.110 (29 %); `08-results.md` § 1. Partly
  in-sample (three movies).
- "81 of 81": `08-results.md` § 5 (leave-one-out condition prior).
- "about half of the losses are cleavage": f ≈ 0.5 in every cleaving condition; § 6.
