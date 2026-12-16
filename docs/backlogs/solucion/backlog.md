# Backlog de la solución consolidada (`src/`) del reto 2.11

- Creado: 16 de diciembre de 2026.
- Ruta elegida: HMM + simulador. El LSTM queda como fase opcional (corrector del HMM).
- Estado: Fase 0 en curso. Entrega v1 validada; esqueleto `src/` con contratos, harness y dummy (rojo: 1/7 chequeos).
- Juez: `data/Phage_tracking_kinetics_hackaton/public/score.py` (oficial, no se modifica).
- Ruta LSTM (Fases 0 a 5 ejecutadas, backlog y código): ramas `willy-paz` y `feat/lstm-route`. En esta rama solo quedan el plan y `src/`.

## 1. Qué pide el reto (texto oficial en inglés) y cómo se mide

La fuente de verdad es el enunciado en inglés del organizador (Horacio Andrés Vargas Guzman, ICMAB). `docs/reto-2.11.md` es solo una traducción.

| Lo que pide el reto | Métrica en `score.py` | Estado |
|---|---|---|
| "infer the number of simultaneous phage-LPS bonds" | `bonds`: share exact y MAE, agrupando todas las posiciones | v0 HMM 0,481 / 0,596, validado solo en N = 6, dt = 1 |
| "estimation of single-molecule binding kinetics" (kon, koff, kdig, D_anchor) | `params`: error medio \|log10\| con piso EPS | v1, LOO estricto: kon 0,141, koff 0,342, kdig 0,510, D_anchor 0,046 |
| Multivalencia N (6 o 18) | `n_binders`: share exact (lo puntúa aunque la plantilla no lo pida) | v1: 97,3 % en data |
| "resolve individual binding and bond-loss events ... dissociation or enzymatic cleavage" | no se puntúa por evento | no existe como salida |

Los eventos son los cambios de k en la secuencia inferida. Disociación y corte enzimático no se distinguen en un evento aislado (ambos son k a k - 1). Se separan de forma estadística: el corte consume LPS, c(t) baja y con ella las ganancias de enlace y los aterrizajes. De ahí sale kdig, y cada pérdida recibe P(corte) = kdig / (koff + kdig).

## 2. Punto de partida medido

| Método | Etiquetas | exact | MAE | Nota |
|---|---|---|---|---|
| v0 HMM (decodificador mediana) | no | 0,481 | 0,596 | score.py sobre examples_bonds |
| v1 HMM | no | 0,481 | 0,596 | mismos bonds en N = 6; cambia cinética y N = 18 |
| GMM sobre z (sin tiempo) | no | 0,388 | 0,779 | techo por posición sin tiempo: 0,416 |
| Regla simple sobre z (preprocesamiento v2) | niveles | 0,356 | 0,882 | v1 de rasgos: 0,294 |
| LSTM, ganador del barrido c029 | sí | 0,473 | 0,590 | sesgado: elegido sobre los mismos folds |
| LSTM, selección honesta (anidada) | sí | 0,459 | 0,612 | no supera al HMM |
| dummy de `src/` (k = 1, params constantes) | no | 0,072 | 2,508 | punto de partida TDD |

Hallazgo del dummy: un koff constante de 0,01 da error log10 0,328, menor que el v1 estricto (0,342). kon constante da 0,165 contra 0,141 del v1. La cinética actual apenas supera a una constante: la Fase 3 tiene margen grande.

## 3. Datos y cobertura

| Conjunto | Películas | Posiciones | Etiqueta |
|---|---|---|---|
| examples_bonds | 3 (C06, C09, C12) | 1,11 M | bonds por posición |
| examples_kinetics | 3 (C06, C09, C12) | 1,09 M | kon, koff, kdig, D_anchor por película |
| data | 75 (5 por condición) | 28,0 M | ninguna; condición conocida |
| test | 75 | 28,2 M | ninguna; sin condición |

Todas las etiquetas son de N = 6, dt = 1, ruido estándar. Peso de cada régimen en las posiciones de test (el puntaje de bonds pondera por posición):

| Régimen | Posiciones de test | Validado |
|---|---|---|
| dt = 1, N = 6 (incluye ruido alto) | 58 % | sí (3 películas) |
| dt = 0,2 (C10) | 32 % | no |
| N = 18 (C01, C03) | 9 % | no |
| dt = 5 (C11) | 1 % | no |

## 4. Hallazgos que guían el diseño

1. Preprocesamiento v2 (`src/preprocess.py`). Tratar huecos y bordes (D_loc por tiempo real) sube la regla simple de 0,294 a 0,354. Normalizar por película con el inicio de cada track (z = ln(D_loc / D_ini)) baja la dispersión de niveles entre películas de 1,22 a 0,18 escalones, pero casi no cambia el exact de la regla simple (0,354 a 0,356). La escala sirve para que un modelo use un umbral común en todas las películas, no para la regla simple.
2. Heterogeneidad por partícula: unos 15 % de D entre tracks (el README dice ±20 % en las tasas). Ejemplo visible: track 34 de 9HV39E (D x0,89) sobreestima k. Falta una escala por track.
3. Por posición, los niveles de z se solapan (separación de 1,4 a 0,5 desviaciones). El tiempo aporta lo que falta: HMM 0,481 contra 0,416 de techo sin tiempo.
4. El HMM ya usa transiciones expm(Q dt s): cubre huecos, dt = 0,2, dt = 5 y saltos de 2 o 3 enlaces (1,7 % de los cambios a dt = 1). También condiciona la salida de la superficie al final del track.
5. Inicio en k = 1: 95 a 99,5 % de los tracks; final en k = 1 de los que se van: 87 a 95 %.
6. El ruido de localización es pequeño a dt = 1 (4σ² hasta 2,4 % de msd1); a dt = 0,2 y con ruido alto pesa más.

## 5. Arquitectura de `src/`

```
src/
  __init__.py
  __main__.py     # CLI: list | evaluate | submit
  data.py         # DataRepository, Movie, MovieMeta, Condition, KineticParams
  interfaces.py   # contratos abstractos + Pipeline + check_bonds
  dummy.py        # implementación constante (rojo en TDD)
  preprocess.py   # DiffusionPreprocessor: rasgos v2 (z = ln(D_loc / D_ini))
  viz_preprocess.py  # animación crudo vs preprocesado
  pipelines.py    # registro por nombre de fábricas de Pipeline
  harness.py      # LOOV con score.py oficial, Targets, Check, report
  submission.py   # escribe <out>/params_{data,test}.csv y bonds/<id>.csv
```

Contratos (`interfaces.py`):

| Clase abstracta | Método obligatorio | Uso |
|---|---|---|
| `MultivalencyEstimator` | `predict(movie) -> int` | N de la película |
| `BondsEstimator` | `predict(movie, n_binders) -> DataFrame` | track_id, frame, bonds |
| `KineticsEstimator` | `predict(movie, n_binders, bonds) -> KineticParams` | kon, koff, kdig, D_anchor |
| `Preprocessor` | `transform(movie) -> DataFrame` | rasgos por posición; implementado: `DiffusionPreprocessor` (v2) |
| `Simulator` | `simulate(meta, params, seed) -> Movie` | películas sintéticas con verdad |

`fit(movies)` es opcional en los 3 estimadores (no supervisado = no hace nada). `Pipeline.run` valida que bonds cubra todas las filas del track, sea entero y esté en 1..N.

Reglas del harness:

- Evalúa siempre a ciegas (`Movie.blind()` quita bonds, kinetics y condición, como en test).
- LOOV con un pipeline nuevo por fold (se registran fábricas, no instancias).
- Umbrales (`Targets`) = mejor resultado medido; un pipeline nuevo pasa si los iguala o mejora. Al superar un umbral, actualizarlo con la fuente.

Agregar una versión nueva (p. ej. v2_hmm):

```python
# src/v2_hmm/... implementa los contratos; en src/pipelines.py:
@register("v2_hmm")
def v2_hmm() -> Pipeline:
    return Pipeline("v2_hmm", MiMultivalency(), MiBonds(), MiKinetics())
```

## 6. Fases

Cada fase sigue solo si mejora la medición de la anterior. Antes de correr, escribir la predicción; al cerrar, comparar.

### Fase 0: red de seguridad y esqueleto

- [x] Validar la entrega v1 contra el README: 75 + 75 archivos de bonds con todas las filas (28,0 M y 28,2 M), bonds en 1..n_binders, n_binders igual al N real en data, params completos.
- [x] Esqueleto `src/`: contratos, harness con score.py, dummy, registro y escritura de la entrega. ruff y ty pasan.
- [x] Dummy en rojo: `python -m src evaluate` sale con código 1 (1/7 chequeos).
- [ ] Portar v0 y v1 como pipelines `v0_hmm` y `v1_hmm` dentro de `src/`; el harness debe reproducir 0,481 / 0,596 y los errores de params (verde contra los umbrales actuales).
- [ ] Generar `outputs/submission/` con `python -m src submit --pipeline v1_hmm` y validar formato.

Criterio: el harness reproduce los números de v0 y v1 con score.py.

### Fase 1: simulador (`Simulator`)

- [ ] Uniones y pérdidas con Gillespie: kon (N - k) c(t), koff k, kdig k; c(t) baja por el corte.
- [ ] ±20 % de tasas por partícula; ley D(k) medida (k·D_k sube 15 a 20 % de k = 1 a 6) y ±15 % de D por partícula.
- [ ] Ruido de localización (estándar 25 a 40 nm; alto medido en C05), huecos (1 a 4 %), label_fraction, censura al final.
- [ ] Parámetros por condición desde los params v1 de data.
- [ ] Estimar la ley D(k) con N = 18 (10 películas de data) y el tamaño de la reserva de LPS (caída de aterrizajes).

Criterio: estadísticas simuladas compatibles con las reales por condición (D_loc por k, duración de tracks, huecos, tracks por película, aterrizajes en el tiempo).

### Fase 2: v2_hmm

- [ ] Escala por track (marginalizar un factor de D por partícula).
- [ ] c(t) variable si el HMM actual la omite (verificar).
- [ ] Emisión con ruido en dt = 0,2 y ruido alto.

Criterio: supera 0,481 en las 3 películas reales y no empeora en el sintético de ningún régimen.

### Fase 3: cinética y eventos

- [ ] kon, koff, kdig desde los cambios de k inferidos, c(t) y la tasa de aterrizaje.
- [ ] Lista de eventos por track con P(corte) por pérdida.

Criterio: error log10 menor que los umbrales en examples_kinetics y en sintéticos con cinética conocida.

### Fase 4 (opcional): LSTM corrector

- [ ] Entrada: posterior del HMM + rasgos v2; entrenamiento con sintéticos.

Criterio: supera al HMM con selección anidada; si no, se descarta.

### Fase 5: entrega y presentación

- [ ] Entrega final con un solo comando; animaciones (`src/viz_preprocess.py`), eventos por track, incertidumbre.

## 7. Protocolo de validación

1. LOOV por película; nunca dividir tracks o frames de una película entre ajuste y evaluación.
2. Elegir configuraciones con selección anidada (lección del barrido LSTM: 0,473 sesgado contra 0,459 honesto).
3. Regímenes sin etiquetas (dt = 0,2, N = 18, dt = 5): validar en sintético con verdad conocida.
4. `score.py` oficial decide; los umbrales se actualizan solo con números del harness.

## 8. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| dt = 0,2 sin validar (32 % del puntaje de bonds) | alto | simulador, Fase 1 |
| Ley D(k) con N = 18 desconocida | medio | estimarla de data antes de simular |
| koff y kdig no separables por evento | alto en params | separación estadística vía c(t) |
| Simulador no fiel a los datos | alto | criterio de aceptación de la Fase 1 antes de usarlo |

## 9. Preguntas abiertas

1. ¿Cuenta `n_binders` en la nota final? score.py lo puntúa; las plantillas no lo piden. Se entrega igual.
2. ¿Cómo se combinan bonds y params en la nota final?
3. Tamaño de la reserva de LPS (necesario para c(t)).

## 10. Cómo ejecutar

```bash
uv run python -m src list                          # pipelines registrados
uv run python -m src evaluate --pipeline dummy     # rojo hasta tener un algoritmo
uv run python -m src evaluate --checks bonds       # solo un chequeo
uv run python -m src submit --pipeline dummy --limit 2 --out outputs/src/submission_smoke
uv run python -m src submit --pipeline v1_hmm      # entrega completa (cuando exista)
```
