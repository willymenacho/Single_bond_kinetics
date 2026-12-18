# Results of the earlier versions

The bonds at every position of every movie (75 in `data/`, 75 in `test/`), as each earlier version answered them,
in the format of the submission: each zip holds `bonds/<movie_id>.csv` with `track_id, frame, bonds`.

| Folder | Version | Bonds exactly right on the examples |
|---|---|---|
| `v0_hmm/` | the first hidden Markov model | 48.1 % |
| `v1_hmm/` | v0 with the split of `koff`/`kdig` and `N` of the test movies; only `bonds_test.zip`, because the bonds of `data/` are those of v0 | 48.1 % |
| `v2_hmm/` | own diffusion scale for each particle | 55.0 % |
| `v5_hmm/` | corrected diffusion law | 55.8 % |

They are the results as such, kept so that every number of the comparison can be checked. Nothing needs them to run:
the constants of each version (`params_data.csv`, `params_test.csv`) stay in its own `resultados/` folder, and v6
reads only those. The answers we submit are not here: they are in `v6_hmm/resultados/` and
`lps_depletion_hmm/v3c_submission/resultados/`.

The clone command in the main README leaves this folder out (440 MB). Rebuilding an earlier version writes its zips
back into its own `resultados/` folder.
