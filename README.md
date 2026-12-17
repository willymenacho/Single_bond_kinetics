# Single bond kinetics from bacteriophage particle diffusion

**Reto 2.11 — ML for Microscopy Hackathon 3, sede UMSS (Cochabamba, Bolivia).**

> ## ⚠ Rama `entrega-v3c`: segunda entrega candidata, para decidir entre las dos
>
> Esta rama **no es `main`**. Existe para que el equipo compare dos entregas completas y decida
> cuál se envía. No hay que descargar las dos ramas: esta las lleva las dos.
>
> | | entrega | de quién |
> |---|---|---|
> | **`main`** | [`v5_hmm/resultados/`](v5_hmm/resultados/) | nuestro HMM, v0 → v5 |
> | **esta rama** | [`v3c_pablo/resultados/`](v3c_pablo/resultados/) | el estimador de Pablo + nuestro reparto de koff/kdig |
>
> **Lee [`v3c_pablo/README.md`](v3c_pablo/README.md)**: qué es, qué gana, y la reserva que tiene.
> Para ver las diferencias con tus propios ojos:
> ```bash
> P1_DATOS=/ruta/a/public python3 -I v3c_pablo/comparar.py
> ```
>
> **En resumen.** Las dos dan casi lo mismo en los enlaces y en las tres películas de ejemplo
> (v3c algo mejor en `kon`, `koff` y `D_anchor`; v5 mejor en `kdig`). Lo que las separa es una
> condición: en C08, la de LPS ×6, la v5 parece subestimar `kon` en un factor 2, y sus cinco
> réplicas se le dispersan mucho más de lo normal. La v3c modela el agotamiento del LPS y ahí
> acierta. Pero si se quita C08, el mismo control favorece a la v5. Afecta a unas 10 películas
> de 150.
>
> A favor de **v5**: está documentada en el notebook y el resumen, y su código entero está en el
> repositorio. A favor de **v3c**: arregla un fallo concreto y localizado, y es un segundo
> estimador independiente que confirma el resto.
>
> **Antes de comparar puntuaciones**, lee
> [qué entra del `score.py` y de las respuestas](v3c_pablo/README.md#qué-entra-del-scorepy-y-de-las-respuestas):
> el ajuste nunca usa el `score.py` ni la columna `bonds`, pero las 6 películas con respuesta sí
> entran en tres decisiones, y por eso los errores de `koff` y `kdig` son optimistas en las dos
> entregas.
>
> El resto de este README describe el trabajo de `main`, que sigue valiendo entero: la v3c
> comparte con él el `N` de test y el reparto de `koff`/`kdig`.

> **Empieza aquí:** [`resumen/resumen_2.11.ipynb`](resumen/resumen_2.11.ipynb) — el trabajo
> completo con figuras y vídeo. El resumen de 2 páginas está en
> [`resumen/RESUMEN.md`](resumen/RESUMEN.md).

| | |
|---|---|
| **Entrega de `main`** | [`v5_hmm/resultados/`](v5_hmm/resultados/) — 150 películas, 56 212 606 posiciones |
| **Enlaces** | 55,8 % exacto (error absoluto medio 0,475) |
| **Constantes** | error \|log10\|: kon 0,022 · koff 0,087 · kdig 0,030 · D_anchor 0,006 — **sin calibrar** |
| **Método** | HMM de nacimiento y muerte por película, con escala de difusión por partícula |
| **Difusión** | `1/D(k) = k/D_anchor + c`, medida en los datos — no `D_anchor/k` |

| carpeta | qué es |
|---|---|
| [`resumen/`](resumen/) | notebook resumen y resumen de 2 páginas |
| [`v0_hmm/`](v0_hmm/) | el HMM: modelo, ajuste y entrega base |
| [`v1_hmm/`](v1_hmm/) | reparto de koff/kdig y N en test |
| [`v2_hmm/`](v2_hmm/) | escala por partícula y paso M exacto |
| [`v5_hmm/`](v5_hmm/) | la ley de difusión corregida — **la entrega de `main`** |
| [`v3c_pablo/`](v3c_pablo/) | el estimador de Pablo con nuestro reparto — **la candidata de esta rama** |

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
