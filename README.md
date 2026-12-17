# Single bond kinetics from bacteriophage particle diffusion

**Reto 2.11 — ML for Microscopy Hackathon 3, sede UMSS (Cochabamba, Bolivia).**

> **Empieza aquí:** [`resumen/resumen_2.11.ipynb`](resumen/resumen_2.11.ipynb) — el trabajo
> completo con figuras y vídeo. El resumen de 2 páginas está en
> [`resumen/RESUMEN.md`](resumen/RESUMEN.md).

| | |
|---|---|
| **Entrega** | [`v7_hmm/resultados/`](v7_hmm/resultados/) — 150 películas, 56 212 606 posiciones, todas respondidas |
| **Enlaces** | 56,5 % exacto (error absoluto medio 0,464); la v6 daba 55,7 % |
| **Constantes** | error \|log10\| en los ejemplos: kon 0,015 · koff+kdig 0,014 · koff 0,092 · kdig 0,032 · D_anchor 0,005 |
| **Control C08/C09** | `kon` 6,07× (esperado 6×; la v5 daba 4,71×) |
| **Método** | HMM de nacimiento y muerte por película con agotamiento de LPS, tasas y difusión por partícula, y BIC por película |
| **Difusión** | `1/D(k) = k/D_anchor + c`, medida en los datos — no `D_anchor/k` |

| carpeta | qué es |
|---|---|
| [`resumen/`](resumen/) | notebook resumen y resumen de 2 páginas |
| [`v0_hmm/`](v0_hmm/) | el HMM: modelo, ajuste y entrega base |
| [`v1_hmm/`](v1_hmm/) | reparto de koff/kdig y N en test |
| [`v2_hmm/`](v2_hmm/) | escala por partícula y paso M exacto |
| [`v5_hmm/`](v5_hmm/) | la ley de difusión corregida |
| [`hmm_libre_bic/`](hmm_libre_bic/) | HMM gaussiano libre + BIC: evaluación y casos difíciles |
| [`v6_hmm/`](v6_hmm/) | agotamiento de LPS, tasas por partícula y BIC por película (línea base de la v7) |
| [`v7_hmm/`](v7_hmm/) | tasas por partícula también en los enlaces; registro de experimentos — **la entrega** |

El ajuste **nunca lee la columna `bonds`**; solo se usa para puntuar con el `score.py` oficial.

---

Phage particles (9NA or P22) land on a supported lipid bilayer that carries LPS, bind it with
their tailspikes and diffuse while bound. Each particle holds k bonds, from 0 up to N, its
maximum multivalency (`max_multivalency` in conditions.csv). Two pictures of the particle are
used: N = 6 counts one binding site per tailspike (6 tailspikes per particle), N = 18 counts the
binding pockets, 3 per trimeric tailspike. While bound a particle can gain a bond, lose one, or
cut (digest) the LPS it holds:

- gain:   kon (N - k) c     per second
- loss:   koff k            per second
- digestion: kdig k        per second; the bond is lost and that LPS is used up

c is the LPS concentration relative to the start of the movie; it falls as the particles digest
LPS. A particle that reaches k = 0 leaves the surface and its track ends. New particles land
during the whole movie, at a rate proportional to the particle concentration and the LPS
concentration. The more bonds a particle holds, the slower it diffuses: one bond lets it move
with the mobility of one LPS anchor in the membrane (D_anchor, µm²/s), several bonds slow it
further. Positions carry localisation noise (higher in conditions marked `noise = high`) and the
particle wobbles around its anchors.

Only part of the particles are labelled (label_fraction in movies.csv), so the tracks you see
are a random subset of the particles on the surface.

## Tasks

For every movie in `data/` and `test/`:

1. **Bonds.** Give the number of bonds the particle holds at every position of every track
   (1 to N; a particle with 0 bonds has left and is no longer tracked).
2. **Kinetics.** Estimate the movie's parameters:

| parameter | meaning |
|---|---|
| kon | 1/s, rate of forming a bond per free binding site at the start of the movie (c = 1) |
| koff | 1/s per bond, release without cleavage |
| kdig | 1/s per bond, cleavage of the bound LPS (can be 0) |
| D_anchor | µm²/s, diffusion with one bond |

Each particle draws its own rates around the movie's values (about ±20%); the answer is the
movie's value.

## Files

| folder | content |
|---|---|
| `conditions.csv` | known experimental conditions: particle type, maximum multivalency, particle and LPS concentration relative to the reference condition, frame time, movie length, field size and noise level (standard or high) |
| `examples_bonds/` | tracks with the number of bonds at every position (column `bonds`), no kinetic parameters |
| `examples_kinetics/` | tracks with the kinetic parameters of each movie (`kinetics.csv`), no bonds |
| `data/` | most of the data: tracks grouped by condition (`movies.csv` gives each movie's `condition_id`) |
| `test/` | test movies, shuffled, without condition id; `movies.csv` gives what is known of each movie |

Conditions with the same known settings can still differ in what is unknown.

Each `tracks/<movie_id>.parquet` holds `movie_id, track_id, frame, t_s, x_um, y_um`
(and `bonds` in the bond examples). Read it in Python with `pd.read_parquet(path)`.

## Submitting

    submission/
      params_data.csv        from submission_template_data.csv, one row per movie
      params_test.csv        from submission_template_test.csv
      bonds/<movie_id>.csv   one file per data and test movie: track_id, frame, bonds
                             (every row of that movie's tracks file)

15 conditions, see `conditions.csv`.
