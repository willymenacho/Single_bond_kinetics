# Backlog LSTM: ruta de deep learning para el reto 2.11

- Creado: 15 de diciembre de 2026.
- Responsable: Willy (ruta individual, en paralelo a la ruta HMM del compañero).
- Estado: Fase 0-2 ejecutadas (15/12/2026). Siguiente: decidir Fase 3 (domain shift) vs Fase 5 (sweep).
- Progreso (15/12/2026): LOOV sobre 3 movies de bonds: heurística 0.297, logística 0.330 (referencia), lstm head k 0.458 (mejor, +0.128 sobre la referencia), gru k 0.451, delta_k 0.074 (fracasa con cumsum abierto). Pendiente de Fase 2: matriz de confusión y desglose por condición.
- Métrica brújula: `score.py` oficial (bonds: fracción exacta + MAE por posición; params: error medio log10 con piso EPS por kon, koff, kdig, D_anchor).

## 1. Objetivo y alcance

Construir una ruta independiente basada en modelos de secuencia (LSTM y variantes) que infiera, a partir de las trayectorias (`x_um`, `y_um` por frame):

1. El número de enlaces k en cada posición de cada track (clasificación de secuencia, valores 1 a N).
2. Los parámetros del movie (kon, koff, kdig, D_anchor) a partir de los bonds predichos, no por regresión directa.

El código se desarrolla con POO: PyTorch para el core de ML, pydantic para configuración y estructuras de datos, polars para carga y análisis, numpy para features y matplotlib para figuras. Al final, la ruta se compara con la HMM del compañero sobre los mismos examples y se decide el envío (ruta individual o ensemble).

## 2. Datos verificados (restingan el diseño)

Verificado el 15/12/2026 sobre `data/Phage_tracking_kinetics_hackaton/public/`:

| Conjunto | Movies | Etiquetas | Condiciones |
|---|---|---|---|
| examples_bonds | 3: 8PXAOX/C09, BWPU3Z/C12, 9HV39E/C06 | `bonds` por posición: 1,109,999 posiciones | 9NA, N=6, dt=1.0, ruido standard |
| examples_kinetics | 3: SAUJ7P/C09, FZKVZK/C12, X6BIQ3/C06 | kon/koff/kdig/D_anchor por movie | 9NA, N=6, dt=1.0, ruido standard |
| data | 75 (5 por condición C01 a C15) | ninguna; `condition_id` sí | 15 condiciones: N=6/18, P22/9NA, dt 0.2/1.0/5.0, ruido standard/high |
| test | 75 | ninguna; sin `condition_id` | dt: 65 de 1.0, 5 de 5.0, 5 de 0.2 |

Hechos clave (verificados, no supuestos):

1. Los 6 movies de examples NO aparecen en data/ ni en test/: son solo validación. El envío cubre 150 movies (75 data + 75 test).
2. La verdad supervisada de bonds son solo 3 movies, todos de la misma familia de configuración (9NA, N=6, dt=1.0, ruido standard). Esta es la restricción central del backlog: el domain shift hacia las otras 12 condiciones es el riesgo principal.
3. La verdad cinética son otros 3 movies (distintos de los de bonds), sin columna `bonds`. Ningún movie tiene ambas etiquetas.
4. Ocupación de bonds en 8PXAOX: k=1 7.6%, k=2 19.0%, k=3 29.8%, k=4 26.9%, k=5 13.4%, k=6 3.3%. Desbalance hacia k=3 y k=4.
5. Tasa de eventos: ganancia observada ~0.046 por frame en 8PXAOX (kon 0.0169, N=6). Con dt=1.0, k cambia como mucho ±1 por frame en la mayoría de los frames: prior temporal fuerte que la red puede aprender.
6. Línea base heurística medida (`pipeline_211`): exactitud 0.20 a 0.24, MAE 1.3 a 1.5. Estimación cinética baseline: errores log10 de kon 0.14 a 0.67; D_anchor sesgado a la baja (0.31 a 0.35 estimado vs 0.40 a 0.67 verdadero).
7. Verdad de kinetics: kon 0.0065 a 0.0169, koff 0.0028 a 0.0093, kdig 0 a 0.0112 (un movie con kdig=0), D_anchor 0.401 a 0.668.
8. Hardware local: RTX 3050 Ti (4 GB, Ampere sm_86, driver 610.57.04), Ryzen 5 5600H (12 hilos), 42 GB RAM. Suficiente para LSTM pequeñas; el cuello de botella será la carga de datos (cache en `outputs/lstm/cache/`).
9. torch estable actual: 2.15.0 (Python 3.11 a 3.15; el repo usa 3.13+). El driver R610 soporta CUDA 13 y sm_86 es Ampere, compatible con wheels cu12x/cu13x.

## 3. Factibilidad: qué es realista y qué no

- **Bonds con LSTM: factible.** La señal existe (D(k) monótona, medida ~A·k^-0.82) pero el clasificador por posición es ruidoso (baseline 0.20 a 0.24 de exactitud). La LSTM aporta lo que la línea base ignora: la estructura temporal (k cambia ±1, tasas limitadas, historia de difusión). Expectativa realista: superar la línea base con margen claro. No fijar un número objetivo antes del primer experimento LOOV (metodo predice → verifica).
- **Cinética end-to-end (LSTM predice kon/koff/kdig/D_anchor directamente): NO factible.** Solo 3 movies con etiquetas a nivel de movie; una regresión con 3 muestras no aprende ni generaliza.
- **Ruta cinética realista:** LSTM predice bonds por posición → conteo de ganancias/pérdidas en la serie k predicha → ajuste de las ecuaciones de tasas del README (kon·(N−k)·c y (koff+kdig)·k) → kon y koff+kdig. D_anchor desde el MSD de las posiciones predichas k=1 con corrección de ruido (extrapolación multi-lag).
- **Separación koff/kdig: cuello de botella de identificabilidad** (mismo problema que la ruta HMM). El movimiento solo muestra la pérdida total (koff+kdig)·k. Estrategia stretch: consumo de LPS vía ritmo de aterrizaje (track starts por frame ∝ c(t)) y ocupación. Si no cierra, documentarlo y usar el mejor split disponible.
- **Cómputo:** 4 GB de VRAM limitan batch y ventana; modelos de 1 a 3 capas con hidden ≤ 256 sobran. La carga de 1.1M posiciones etiquetadas + 75 movies se resuelve con cache de features.

## 4. Arquitectura POO propuesta

Árbol de módulos (paquete dentro de `scripts/`, siguiendo la convención del repo):

```
scripts/
  __init__.py
  lstm/
    __init__.py
    config.py       # modelos pydantic de configuración
    data.py         # TrackLoader, MovieDataset, FeatureExtractor
    augment.py      # remuestreo de dt, ruido, truncado
    model.py        # BondSeqModel (nn.Module) con variantes
    train.py        # Trainer (loop, early stopping, checkpoints, seeds)
    evaluate.py     # métricas y harness de score.py
    kinetics.py     # EventCounter, RateFitter, DAnchorEstimator, LpsBudget
    submit.py       # SubmissionWriter
    experiments.py  # ExperimentRunner y registro CSV
    main.py         # CLI con subcomandos
```

Ejecución desde la raíz del repo: `uv run python -m scripts.lstm.main <subcomando>`.

Responsabilidades por clase:

| Módulo | Clase | Responsabilidad |
|---|---|---|
| data.py | `TrackLoader` | Lee parquet (`movie_id, track_id, frame, t_s, x_um, y_um`, y `bonds` en examples) con polars; cache en `outputs/lstm/cache/`; expone movies de examples, data y test. Interfaz compatible con los scripts pandas existentes para compartir loader con el compañero. |
| data.py | `FeatureExtractor` | dx/dy por frame; |v|; MSD rodante (lags 1 a 4) en ventana; estimación de ruido por movie (exceso de MSD de rezago corto). |
| data.py | `MovieDataset` | `torch.utils.data.Dataset`: ventana de W frames por muestra con etiqueta k (o Δk); respeta la censura (no dividir train/val por frames del mismo movie). |
| augment.py | `TrackAugmenter` | Remuestreo de dt (submuestrear frames para simular dt=5.0), inyección de ruido gaussiano calibrado desde C05, truncado de tracks. |
| model.py | `BondSeqModel` | `nn.Module` parametrizado por `ModelConfig`: celda (lstm/gru/tcn), bidireccional, head (k, delta_k, ordinal). Offline, así que bidireccional está permitido. |
| train.py | `Trainer` | Entrenamiento con seed fijo, early stopping sobre exactitud en validación, checkpoint del mejor modelo, device auto (cuda/cpu). |
| evaluate.py | `Metrics` | Fracción exacta, MAE, matriz de confusión, desglose por condición; wrapper que invoca `score.py` oficial. |
| kinetics.py | `EventCounter` | Transiciones ±1 en la serie k predicha por track, ponderadas por confianza del modelo. |
| kinetics.py | `RateFitter` | Ajuste de kon·(N−k)·c y (koff+kdig)·k por movie a partir de las tasas de evento (regresión sobre niveles de k). |
| kinetics.py | `DAnchorEstimator` | MSD de posiciones predichas k=1; extrapolación multi-lag para quitar el sesgo de ruido (en 2D, MSD(τ) = 4·D·τ + 4·σ²_loc; usar pendiente de rezagos largos o extrapolar τ→0). |
| kinetics.py | `LpsBudget` (stretch) | Ritmo de aterrizaje vs consumo estimado de LPS para separar koff de kdig. |
| submit.py | `SubmissionWriter` | `params_data.csv`, `params_test.csv` y `bonds/<movie_id>.csv` con todas las filas del archivo de tracks de cada movie. |
| experiments.py | `ExperimentRunner` | Sweep de `ExperimentConfig`; append a `outputs/lstm/experiments.csv` con `ExperimentRun` (pydantic): id, fecha, config, dataset, métricas LOOV, notas. |

Esqueleto de configuración (pydantic v2, solo firmas como guía de diseño):

```python
class ModelConfig(BaseModel):
    cell: Literal["lstm", "gru", "tcn"]
    hidden: int
    layers: int = 1
    bidirectional: bool = True
    window: int = 32
    head: Literal["k", "delta_k", "ordinal"] = "k"
    dropout: float = 0.1

class TrainConfig(BaseModel):
    lr: float = 1e-3
    batch_size: int = 256
    epochs: int = 30
    patience: int = 5
    seed: int = 0
    class_weights: bool = False

class AugConfig(BaseModel):
    dt_resample: float | None = None    # factor de submuestreo; 5.0 simula dt=5.0
    noise_sigma_um: float | None = None # sigma de ruido de localización inyectado
    truncate: bool = False

class ExperimentConfig(BaseModel):
    id: str
    model: ModelConfig
    train: TrainConfig
    aug: AugConfig = AugConfig()
    notes: str = ""
```

Flujo de datos:

```mermaid
graph LR
    A[parquet tracks] --> B[TrackLoader + cache]
    B --> C[FeatureExtractor]
    C --> D[MovieDataset ventanas]
    D --> E[BondSeqModel + Trainer]
    E --> F[k predicho por posición]
    F --> G[bonds movie_id.csv]
    F --> H[EventCounter]
    H --> I[RateFitter: kon y koff+kdig]
    F --> J[DAnchorEstimator]
    I --> K[params CSV]
    J --> K
```

## 5. Fases del backlog

Cada fase empieza con una predicción escrita (en `experiments.csv` o en este doc) y termina comparando predicción vs observación.

### Fase 0: entorno y base de datos

Tareas:

- [x] Añadir dependencias: `uv add torch pydantic polars`. Verificar `torch.cuda.is_available()` (driver R610 + sm_86; si el wheel por defecto no arranca, usar índice cu128 de PyTorch). Hecho: torch 2.15.0+cu132, cuda True.
- [x] `TrackLoader` + cache; smoke test: leer los 6 movies de examples, 1 de data y 1 de test; verificar esquemas, dtypes y conteos (1,109,999 posiciones etiquetadas). Hecho: sin columnas faltantes, 1,109,999 posiciones.
- [x] Harness de `score.py`: generar envío dummy (p.ej. predictor constante k=3) y correr `score.py bonds` contra examples_bonds; correr `score.py params` con valores dummy contra kinetics.csv. Hecho: dummy k=3 da 0.298 en 8PXAOX (= ocupación de k=3); params dummy=verdad da error 0.0.
- [x] Esqueleto POO tipado: `config.py`, `data.py` con clases y firmas (sin implementación todavía). Hecho: + model.py, dataset.py, train.py, baselines.py, features.py, evaluate.py, experiments.py, harness.py, main.py.

Criterio de aceptación:

- `torch.cuda.is_available()` es True; el harness corre end-to-end.
- Sanity del dummy: un predictor constante k=3 debe dar exactitud ≈ 0.298 en 8PXAOX (la ocupación de k=3). Si el harness da otro número, hay un bug de merge o de conteo.

Predicción escrita antes de correr: ¿qué fracción exacta dará k=3 constante en cada movie de examples? (≈ ocupación de k=3 de cada movie).

### Fase 1: features y línea base clásica

Tareas:

- [x] `FeatureExtractor`: dx/dy, |v|, MSD rodante (lags 1 a 4), ventana W configurable; input crudo (dx/dy) vs input con features engineered, como variante. Hecho: D_s (difusión local suavizada), v, msd1, msd2 por posición (lags 1-2); la variante raw-vs-engineered queda pendiente.
- [x] Línea base 1: filtro mediano + mapeo D(k) (reproducir `pipeline_211`: exactitud 0.20 a 0.24, MAE 1.3 a 1.5). Hecho bajo LOOV: exact 0.297, mae 1.049 (más alto que pipeline_211 porque el mapeo D(k) se aprende por fold).
- [x] Línea base 2: regresión logística simple (torch) sobre features de ventana, evaluada con la misma validación LOOV que se usará con la LSTM. Hecho: exact 0.330, mae 0.882 (referencia fija).
- [x] Registrar todo en `outputs/lstm/experiments.csv`. Hecho: polars, append por corrida.

Criterio de aceptación: números de línea base registrados y reproducibles; referencia fija para todas las variantes de la Fase 2.

### Fase 2: primera LSTM (experimento núcleo)

Tareas:

- [x] `BondSeqModel` con head k (softmax sobre 1..N) y head delta_k ({-1, 0, +1} por frame con suma acumulada y clip a 1..N). Hecho: celda lstm/gru, bidireccional; delta recortado a +-1 (los +-2/+-3 son gaps de frame ~0.2%).
- [x] Validación LOOV (leave-one-movie-out) sobre los 3 movies de bonds: 3 folds, entrenar con 2 movies, validar con 1. Nunca dividir frames o tracks del mismo movie entre train y validación. Hecho: 3 folds por config.
- [x] Primer barrido pequeño (matriz de la sección 6): celda, head, bidireccional, ventana, hidden. Seeds fijos. Hecho: barrido cell×head (lstm/gru × k/delta_k), window=32, hidden=64, bidir, 10 épocas. La variación de bidir/ventana/hidden queda para Fase 5.
- [ ] Matriz de confusión y desglose por condición (C09, C12, C06).

Criterio de aceptación:

- Tabla LOOV completa (3 folds × variantes).
- Al menos una variante supera la línea base en más de 0.05 de exactitud absoluta.
- Conclusión escrita de head k vs head delta_k (delta_k impone la dinámica de eventos simples; k es más directo pero ignora que k solo cambia ±1).

Predicción escrita antes de correr: ¿qué head será mejor y por qué?

### Fase 3: augmentación y domain shift

Tareas:

- [ ] `dt_resample`: submuestrear tracks por factor 5 para simular dt=5.0. Limitación documentada: dt=0.2 no se puede sintetizar desde dt=1.0 (no hay información extra); los movies dt=0.2 de data (C10, 5 movies) sirven solo para sanity.
- [ ] Inyección de ruido: calibrar sigma desde el exceso de MSD de rezago corto en C05 (ruido high) vs C04 (standard): 0.981 vs 0.884 um² en rezago 1.
- [ ] Sanity sin etiquetas: predecir en los 15 movies de data de la misma familia (C06/C09/C12) y luego en las otras condiciones (C01/C03 con N=18, C02 P22, C05 ruido high, C10/C11 dt distinto). Verificar plausibilidad: k dentro de 1..N, ocupación razonable, sin picos espurios.
- [ ] Inferencia de N y partícula para movies sin `condition_id`: max k predicho, forma de D(k), estadísticas de track (P22 tiende a más tracks y vida media más corta).
- [ ] Stretch: self-training (pseudo-etiquetas con filtro de confianza) sobre movies de data.

Criterio de aceptación:

- Predicciones plausibles en las 15 condiciones, con documento de casos donde el modelo falla.
- Decisión escrita de qué augmentaciones entran al sweep final.

### Fase 4: cinética desde bonds predichos

Tareas:

- [ ] `EventCounter` sobre la serie k predicha (conteo de subidas/bajadas por track, ponderado por confianza; las posiciones mal clasificadas generan transiciones espurias, de ahí el ponderado).
- [ ] `RateFitter`: ajuste de kon·(N−k)·c y (koff+kdig)·k por movie (regresión sobre niveles de k, como `explore_211` hacía con bonds verdaderos).
- [ ] `DAnchorEstimator`: MSD de posiciones predichas k=1 con extrapolación multi-lag. Objetivo explícito: corregir el sesgo que midió el baseline (0.31 a 0.35 estimado vs 0.40 a 0.67 verdadero).
- [ ] Validación end-to-end: correr el pipeline completo sobre los 3 movies de examples_kinetics (entrada sin bonds) y puntuar con `score.py params` contra `kinetics.csv`.
- [ ] Stretch (separación koff/kdig): `LpsBudget`. El ritmo de aterrizaje (track starts por frame) es proporcional a c(t); el consumo por digestión es kdig·k·(partículas activas); el chequeo de consistencia entre ambos permite repartir la pérdida total. Riesgo explícito: identificabilidad no garantizada; si no cierra, documentarlo y usar el mejor split disponible.

Criterio de aceptación:

- Errores log10 por parámetro en los 3 movies de validación, comparados con el baseline (kon 0.14 a 0.67; D_anchor sesgado).
- Objetivo mínimo: D_anchor sin sesgo sistemático; kon y pérdida total dentro del rango del baseline.
- Nota escrita sobre la separación koff/kdig (qué cierra y qué no).

### Fase 5: búsqueda de hiperparámetros y registro de experimentos

Tareas:

- [ ] `ExperimentRunner`: sweep sobre el espacio de la sección 6, con early stopping y 1 seed por corrida (3 seeds solo para las finalistas).
- [ ] Registro: `outputs/lstm/experiments.csv` (polars), un `ExperimentRun` por corrida (id, fecha, config completa, dataset, métricas LOOV, notas).
- [ ] Figuras matplotlib: exactitud vs hidden, ventana, celda y head.

Criterio de aceptación:

- Todas las corridas registradas con su config.
- Config seleccionada con justificación escrita.
- Figuras generadas y referenciadas.

Presupuesto de cómputo: 30 a 60 corridas LOOV en GPU. Cada corrida entrena con ~740K posiciones (2 de los 3 movies). Con ventanas de 32 a 128 frames y batches de 256, cada época corre rápido en la RTX 3050 Ti.

### Fase 6: submission e integración

Tareas:

- [ ] `SubmissionWriter`: `bonds/<movie_id>.csv` para los 150 movies (data + test) con todas las filas del archivo de tracks de cada movie; `params_data.csv` y `params_test.csv` completos (lo que falta cuenta como incorrecto en score.py).
- [ ] Verificación de formato: conteo de filas por movie == filas del parquet de tracks; ningún movie ausente; las 4 columnas de parámetros completas en ambos CSV.
- [ ] Comparación con la ruta HMM del compañero sobre los examples (misma validación LOOV y mismos metrics); decisión: cuál va al envío o ensemble (promediar probabilidades por posición, o usar la salida HMM como prior del LSTM).
- [ ] Autoevaluación final: re-correr la validación de examples como regresión y generar el submission completo.

Criterio de aceptación:

- Carpeta `submission/` completa y verificada (150 archivos de bonds + 2 CSV de params).
- Comparación escrita LSTM vs HMM con números sobre los examples.
- Submission generado con la config seleccionada.

## 6. Matriz de experimentos

Primer barrido (Fase 2, LOOV sobre los 3 movies de bonds):

| # | Celda | Head | Bidireccional | Ventana | Hidden | Dropout |
|---|---|---|---|---|---|---|
| 1 | lstm | k | sí | 32 | 64 | 0.1 |
| 2 | lstm | delta_k | sí | 32 | 64 | 0.1 |
| 3 | gru | k | sí | 32 | 64 | 0.1 |
| 4 | gru | delta_k | sí | 32 | 64 | 0.1 |
| 5 | lstm | k | no | 32 | 64 | 0.1 |
| 6 | lstm | k | sí | 64 | 64 | 0.1 |
| 7 | lstm | k | sí | 32 | 128 | 0.1 |
| 8 | tcn | k | n/a | 32 | 64 | 0.1 |

Espacio de búsqueda (Fase 5):

| Hiperparámetro | Valores |
|---|---|
| cell | lstm, gru, tcn |
| head | k, delta_k, ordinal |
| bidirectional | sí, no |
| window | 16, 32, 64, 128 |
| hidden | 32, 64, 128, 256 |
| layers | 1, 2 |
| dropout | 0.0, 0.1, 0.25 |
| lr | 3e-4, 1e-3 |
| batch_size | 64, 256 |
| class_weights | no, sí (inverso de frecuencia; k=1 y k=6 son minoría) |
| aug | ninguna, dt_resample=5, ruido, dt+ruido |

Estrategia de búsqueda: grid pequeño sobre los ejes más influyentes (head, ventana, celda) y random search sobre el resto; presupuesto 40 a 60 corridas.

## 7. Protocolo de validación

1. LOOV (leave-one-movie-out) es el estándar de oro para bonds: 3 folds. Nunca dividir frames o tracks del mismo movie entre train y validación (fuga: los frames consecutivos están correlacionados y comparten c(t) y condiciones).
2. Cinética: validar en los 3 movies de examples_kinetics, que son distintos de los movies de entrenamiento de bonds (mismas condiciones C09/C12/C06, movies diferentes). Sin fuga.
3. `score.py` es el juez final: toda corrida relevante reporta sus métricas oficiales (exactitud, MAE, log10).
4. Reproducibilidad: seeds fijos, `torch.use_deterministic_algorithms` si es compatible, versión de torch y hash de config registrados en `experiments.csv`.
5. Predicción antes de correr: cada fase abre con una predicción escrita; se compara predicción vs observación al cerrar la fase.

## 8. Riesgos y limitaciones

| # | Riesgo | Impacto | Mitigación |
|---|---|---|---|
| 1 | Domain shift: solo 3 movies etiquetados de una familia de configuración | Alto (test incluye N=18, P22, dt 0.2/5.0, ruido high) | Fase 3: augmentación, sanity en 15 condiciones, self-training stretch |
| 2 | N=18 (C01/C03 en data; movies de test sin condition_id) | Alto: head entrenado con 6 clases | Inferir N por movie (max k predicho); salida 1..N según N del movie o clases hasta 18 con máscara |
| 3 | dt=0.2 no sintetizable desde dt=1.0 | Medio (5 movies de test) | Sanity con C10; head delta_k más robusto a dt fino (menos eventos por frame) |
| 4 | koff/kdig no separables solo con movimiento | Alto (parámetro oficial) | LpsBudget stretch; si no cierra, documentar y usar el mejor split disponible |
| 5 | Ruido de localización infla MSD de rezago corto | Medio (D_anchor sesgado) | Features multi-lag + extrapolación en DAnchorEstimator |
| 6 | Censura al final del movie (pico espurio de salidas) | Medio-bajo | Enmascarar los últimos frames de tracks cortadas en train y eval |
| 7 | VRAM 4 GB | Bajo | Batches ≤ 256, ventanas ≤ 128, hidden ≤ 256; gradient accumulation si hiciera falta |
| 8 | label_fraction < 1 | Bajo (las tasas por partícula son robustas al submuestreo aleatorio) | Contar eventos por track y normalizar; cuidado solo con la estimación de ritmos de aterrizaje |

## 9. Preguntas abiertas

1. ¿Se espera `n_binders` además de kon/koff/kdig/D_anchor? (`score.py` lo puntúa como exacto; las plantillas de envío no lo piden). Confirmar con Horacio.
2. ¿Los movies de test comparten condiciones con data o son todos nuevos? (afecta la inferencia de N y partícula).
3. ¿Cuánto pesa params vs bonds en la nota final? (decide el reparto de esfuerzo entre Fase 2 y Fase 4).
4. ¿Ensemble con la HMM del compañero o rutas separadas? Decidir tras la primera comparación en examples (Fase 6).

## 10. Definition of done

- [ ] Pipeline POO en `scripts/lstm/` pasando `ruff format`, `ruff check` y `ty check`.
- [ ] `outputs/lstm/experiments.csv` con todas las corridas (config + métricas + notas).
- [ ] Tabla LOOV de bonds con la config seleccionada y su justificación.
- [ ] Validación de examples con números registrados: bonds (exactitud/MAE vs baseline 0.20 a 0.24) y params (log10 vs baseline).
- [ ] `submission/` completo: 150 archivos de bonds + `params_data.csv` + `params_test.csv`, formato verificado.
- [ ] Comparación escrita LSTM vs HMM del compañero sobre los mismos examples.
- [ ] Figuras matplotlib de los resultados (en `outputs/lstm/figs/` o `figures/2.11/`).

## 11. Cómo ejecutar (cuando exista el código)

```bash
uv sync                                    # instala torch, pydantic, polars
uv run python -m scripts.lstm.main fase0   # loader + harness de score.py
uv run python -m scripts.lstm.main fase1   # features + línea base
uv run python -m scripts.lstm.main loov    # barrido Fase 2
uv run python -m scripts.lstm.main sweep   # búsqueda Fase 5
uv run python -m scripts.lstm.main kinetics # validación de params
uv run python -m scripts.lstm.main submit  # submission completo
```

Nota de compatibilidad: `TrackLoader` debe exponer una interfaz utilizable desde los scripts pandas existentes (o un puente a pandas) para que el compañero pueda reutilizar el mismo loader y cache en su ruta HMM.