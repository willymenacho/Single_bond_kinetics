# Issue #1: Revisión de la rama willy-paz: ruta LSTM y scripts de Mogon

> Recuperado el 2026-12-16 de https://github.com/willymenacho/Single_bond_kinetics/issues/1
> poco antes de que el repositorio fuera eliminado. Se recuperó solo el cuerpo del issue:
> no hubo forma de obtener comentarios ni etiquetas (la API ya devolvía 404).

- **Autor:** willymenacho
- **Estado:** OPEN (abierta al momento de la eliminación)
- **Creada:** 2026-12-15 23:53 UTC
- **Actualizada:** 2026-12-15 23:53 UTC

---

Revisión de la rama `willy-paz`, hasta el commit `f91af63` (ruta LSTM y barrido de hiperparámetros en CPU).

Es una revisión **leyendo el código**: todavía no he corrido nada. Si algo de lo que digo no coincide con lo que mediste, corrígeme aquí mismo.

## Resumen

El código está ordenado y la validación dejando una película fuera está bien planteada. Pero:

- **El job de Mogon probablemente fallaría tal como está** (tiempo, memoria y carpeta `log/`).
- La ruta **todavía no puede generar una entrega**: solo funciona en las 3 películas de `examples_bonds`, porque necesita la columna `bonds`.
- Tu mejor resultado registrado es la regresión logística, con **33 % de acierto exacto**. El HMM de la v0 (en `main`, carpeta `v0_hmm/`) da **48,1 % de acierto y 0,596 de MAE**, medido con el `score.py` oficial en las mismas 3 películas. Los números de la LSTM no están en el repo: quedaron en `outputs/`, que está en `.gitignore`.

Nota: `v0_hmm/` en tu rama es idéntica a la de `main`; solo llegó al fusionar.

---

## 1. Scripts de Mogon (`scripts/lstm/mogon/`)

### 1.1 Muchos entrenamientos no caben en 3 horas (lo más grave)

En el docstring de `sweep.py` mediste ~25 s por época con un hilo, con la configuración pequeña (hidden 64, ventana 32). El costo crece más o menos con hidden² × capas × ventana, así que:

| configuración | factor respecto a hidden 64 / ventana 32 | por época | 40 épocas |
|---|---|---|---|
| hidden 128, 1 capa, ventana 64 | ×8 | ~200 s | ~2,2 h |
| hidden 256, 1 capa, ventana 64 | ×32 | ~800 s | ~9 h |
| hidden 256, 2 capas, ventana 64 | ×64 | ~1600 s | ~18 h |

Son estimaciones gruesas, pero el orden de magnitud basta. Encima, 32 configuraciones × 3 particiones = 96 tareas en 64 procesos dan **dos tandas**, y las de la segunda tanda empiezan tarde.

**Consecuencia:** `aggregate()` solo corre cuando terminan **todas** las tareas, y el `fold*.json` de cada una solo se escribe al final de `train_one()`. Si SLURM corta el job a las 3 h, **no queda ni `summary_by_epoch.csv` ni `best.json`**, solo los `.pt` sueltos (que sí llevan `exact`/`mae` dentro).

**Recomendación:**
- Antes del barrido grande, lanzar uno pequeño para medir: `sbatch scripts/lstm/mogon/lstm.sbatch 8 10`.
- Quitar del espacio de búsqueda hidden 256 con 2 capas, o subir `-t`.
- Escribir el resumen **a medida que termina cada tarea** (dentro del bucle `as_completed`) y el `fold*.json` en cada checkpoint, no solo al final.
- Opcional: ordenar las tareas de la más cara a la más barata, para que las largas no queden en la segunda tanda.

### 1.2 Memoria justa

Cada proceso construye sus propias ventanas de las 3 películas (~1,1 millones de posiciones, también la de validación). Con ventana 64: 1,1 M × 64 × 4 rasgos × 4 bytes ≈ **1,1 GB**, más la lista de arrays de `make_windows` y la copia de `np.array(Xs)` (el pico es al menos el doble). Con 64 procesos y `--mem=120G` puede quedarse sin memoria.

**Recomendación:** construir las ventanas una vez por tamaño (16, 32, 64) antes de lanzar los procesos y guardarlas en `.npy`, para que cada proceso las abra con `np.load(..., mmap_mode="r")`. O, más simple, construir las ventanas al vuelo por lote a partir de los rasgos por posición (índices en lugar de copias).

### 1.3 La carpeta `log/` tiene que existir antes de `sbatch`

`#SBATCH -o log/...` y `-e log/...` se abren **antes** de que se ejecute el script. El `mkdir -p log` de dentro llega tarde: si `log/` no existe en la carpeta desde la que se lanza, el job falla sin dejar rastro.

**Recomendación:** crear `log/` en `preparar_entorno.sh` y decirlo en el comentario de uso del `.sbatch`.

### 1.4 Los datos tienen que estar dentro del repo

`data.py`, `features.py` y `harness.py` buscan los datos en `<repo>/data/Phage_tracking_kinetics_hackaton/public/`. En Mogon esa carpeta no existe (está en `.gitignore`) y no hay script que la suba.

**Recomendación:** un `subir_a_mogon.sh` que copie al menos `examples_bonds/` (y `score.py`), o leer la ruta desde una variable de entorno, como hace `v0_hmm/correr.py` con `P1_DATOS`.

### 1.5 Detalles menores

- `preparar_entorno.sh` hay que correrlo antes, porque crea `activar.sh`, y el job hay que lanzarlo desde la raíz del repo (`cd "${SLURM_SUBMIT_DIR}"`). Está bien documentado.
- `pyproject.toml` pide `requires-python >=3.13`, pero el `lang/Python` de Mogon era 3.12 cuando preparé la v0. Con `pip` y `venv` no pasa nada; con `uv` fallaría.

---

## 2. Método

### 2.1 No funciona en `data/` ni en test

`FeatureExtractor.per_position()` lee `g["bonds"]`, que solo existe en `examples_bonds`. Para predecir en `data/` y test, los rasgos tienen que calcularse sin `bonds`. Las fases 4 (constantes) y 6 (entrega) del backlog están sin hacer, así que hoy esta ruta no produce `bonds/<movie_id>.csv` ni `params_*.csv`.

### 2.2 La ventana solo mira hacia atrás

`make_windows()` arma ventanas que **terminan** en la posición i, y el modelo usa la salida del último fotograma. Aunque la LSTM sea bidireccional, nunca ve lo que pasa **después** de i. Como las películas se analizan enteras, no hay razón para limitarse: el HMM usa la traza completa (forward-backward), y eso pesa mucho para decidir k justo antes de un cambio.

**Recomendación:** ventana **centrada** en i (W/2 antes y W/2 después), o mejor, pasar la **traza entera** por la LSTM bidireccional y predecir k en cada paso (secuencia a secuencia). Eso además evita duplicar cada fotograma W veces en memoria (ver 1.2).

### 2.3 N = 6 fijo

`N_CLASSES = 6`. En `data/` hay 10 películas con N = 18 (C01 y C03), y en test probablemente también 10, sin etiqueta de condición.

### 2.4 Pocas condiciones en el entrenamiento

Se entrena con 2 películas de 3 condiciones (C06, C09, C12), todas con dt = 1 s, N = 6 y ruido estándar. En test hay 15 condiciones: dt = 0,2 s y 5 s, ruido alto, P22, N = 18. Es el mayor riesgo de una ruta supervisada. Los rasgos además no están normalizados por dt (salvo `D_s`): `v`, `msd1` y `msd2` cambian de escala con dt.

### 2.5 El número final será optimista

`aggregate()` elige la mejor configuración **y** la mejor época con las mismas 3 particiones con las que reporta el acierto. Con 32 configuraciones × 4 checkpoints eso infla el resultado. Para comparar honestamente con el HMM, convendría fijar la configuración con 2 particiones y reportar en la tercera, o al menos decir en el informe que el número es optimista.

### 2.6 Pequeñeces

- `features.py`: `_roll_median` y `_roll_mean` son bucles de Python por posición (lento para 56 millones de filas de `data/` + test). `scipy.ndimage.median_filter` / `uniform_filter1d` o `polars.rolling_*` lo hacen en vectorial.
- `dt` se saca de los dos primeros `t_s` del parquet: mejor leerlo de `movies.csv` (`dt_s`).
- `make_windows` rellena el principio de la traza repitiendo la primera fila: con ventanas centradas habría que rellenar también el final.
- Los huecos de detección (~3,4 % de los pasos, fotogramas que faltan dentro de una traza) no se tratan: el desplazamiento entre dos filas consecutivas puede cubrir 2 o más fotogramas.

---

## 3. Lo que recomendaría, en orden

1. **Arreglar Mogon** (1.1, 1.3, 1.4) y lanzar primero un barrido pequeño para medir tiempos y memoria.
2. **Ventana centrada** o secuencia completa (2.2). Es probablemente la mejora más grande y la más barata.
3. **Rasgos sin `bonds`** (2.1), para poder predecir en `data/` y test y comparar con el HMM en las mismas condiciones.
4. **Combinar con el HMM.** Lo más prometedor con lo que ya tenemos: darle a la LSTM como entrada, además de tus rasgos, las probabilidades por posición del HMM (γ_t(k), que calcula `v0_hmm/hmm_pelicula.py`). Así la red parte del 48 % y solo tiene que aprender lo que el modelo no captura (wobble, ruido no gaussiano, huecos). Otra opción es promediar las probabilidades de los dos modelos.
5. **Medir con `score.py`** en las mismas 3 películas y con la misma validación dejando una fuera, para la tabla LSTM vs HMM de tu fase 6.

Cualquier duda o desacuerdo, lo comentamos aquí.