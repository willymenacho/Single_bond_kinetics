# Second solution (v3c)

A complete answer for the 150 movies, made of two parts:

| Part | Source |
|---|---|
| Bonds, `D_anchor`, `kon`, `N` in `data/`, and the sum `koff + kdig` | the LPS-depletion HMM of this folder, at commit `0431caa` |
| `N` of the test movies, and the split of the sum into `koff` and `kdig` | the rules of [`v1_hmm/`](../../../v1_hmm/) |

The model's own split did not pass its internal check at that commit, so we used the v1 rule.

## Results on the example movies

| | v5 | **v3c** |
|---|---|---|
| Bonds, exact | 55.8 % | **56.0 %** |
| `kon`, mean \|log10\| error | 0.022 | **0.011** |
| `koff` | 0.087 | **0.081** |
| `kdig` | **0.030** | 0.038 |
| `D_anchor` | 0.006 | **0.004** |
| `kon` ratio C08/C09, expected 6 | 3.1 | **6.1** |

With three movies, differences this small are not conclusive, except for the last row, which uses no
answers. `koff` and `kdig` look better than they are, because the split comes from the same example movies.
Without C08, the comparison between conditions slightly favours v5.

## Files

| File | Content |
|---|---|
| `resultados/params_data.csv`, `params_test.csv` | the constants and `N` |
| `resultados/puntuacion_ejemplos.txt` | output of the official `score.py` |
| `comparar.py`, `combinar.py`, `control_n.py` | comparison with v5, combination of the two parts, check of `N` |
| `config/`, `grupos/`, `parches/`, `mogon/` | settings, patches and cluster jobs |

The bonds of every position (125 MB, 150 movies, 56,212,606 rows) are on the
[`entrega-v3c`](https://github.com/willymenacho/Single_bond_kinetics/tree/entrega-v3c/v3c_pablo/resultados) branch, to keep this one light.
