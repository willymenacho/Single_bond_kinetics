# Backlog de la solución consolidada (`src/`) del reto 2.11

- Creado: 16 de diciembre de 2026. Revisado: 16 de diciembre de 2026, tras la revisión del issue #2 (comentario de willymenacho sobre la rama `willy-paz` @ `dabcf86`).
- Ruta elegida: HMM + simulador. El LSTM queda como fase opcional (corrector del HMM). El plan completo está en este documento y en el issue #2.
- Estado: Fase 0 en curso. Entrega v1 validada; esqueleto `src/` con contratos, harness y dummy (rojo: 1/7 chequeos); preprocesamiento v2 en `src/preprocess.py`. Lo primero: umbrales (§5.1) y port de v0.
- Juez: `data/Phage_tracking_kinetics_hackaton/public/score.py` (oficial, no se modifica).
- Ruta LSTM (Fases 0 a 5 ejecutadas, backlog y código): ramas `willy-paz` y `feat/lstm-route`. En esta rama solo quedan el plan y `src/`.

## 1. Qué pide el reto (texto oficial en inglés) y cómo se mide

La fuente de verdad es el enunciado en inglés del organizador (Horacio Andrés Vargas Guzman, ICMAB). `docs/reto-2.11.md` es solo una traducción.

| Lo que pide el reto | Métrica en `score.py` | Estado |
|---|---|---|
| "infer the number of simultaneous phage-LPS bonds" | `bonds`: share exact y MAE, agrupando todas las posiciones | v0 HMM 0,481 / 0,596; con escala por track 0,523 / 0,529 (sin reajustar EM). Validado solo en N = 6, dt = 1 |
| "estimation of single-molecule binding kinetics" (kon, koff, kdig, D_anchor) | `params`: error medio \|log10\| con piso EPS | v1, LOO estricto: kon 0,141, koff 0,342, kdig 0,510, D_anchor 0,046 |
| Multivalencia N (6 o 18) | `n_binders`: share exact (lo puntúa aunque la plantilla no lo pida) | v1: 97,3 % en data |
| "resolve individual binding and bond-loss events ... dissociation or enzymatic cleavage" | no se puntúa por evento | no existe como salida |

Los eventos son los cambios de k en la secuencia inferida. Disociación y corte enzimático no se distinguen en un evento aislado (ambos son k a k - 1). Se separan de forma estadística: el corte consume LPS, c(t) baja y con ella las ganancias de enlace y los aterrizajes. De ahí sale kdig, y cada pérdida recibe P(corte) = kdig / (koff + kdig).

## 2. Punto de partida medido

| Método | Etiquetas | exact | MAE | Nota |
|---|---|---|---|---|
| v0 HMM (decodificador mediana) | no | 0,481 | 0,596 | score.py sobre examples_bonds |
| v1 HMM | no | 0,481 | 0,596 | mismos bonds en N = 6; cambia cinética y N = 18 |
| v0 HMM + escala por track (σ = 0,15) | no | 0,523 | 0,529 | prueba rápida del issue #2, sin reajustar EM |
| GMM sobre z (sin tiempo) | no | 0,388 | 0,779 | techo por posición sin tiempo: 0,416 |
| Regla simple sobre z (preprocesamiento v2) | niveles | 0,356 | 0,882 | v1 de rasgos: 0,294 |
| LSTM, ganador del barrido c029 | sí | 0,473 | 0,590 | sesgado: elegido sobre los mismos folds; rasgos v1 |
| LSTM, selección honesta (anidada) | sí | 0,459 | 0,612 | no supera al HMM; rasgos v1 |
| dummy de `src/` (k = 1, params constantes) | no | 0,072 | 2,508 | punto de partida TDD |

Hallazgo del dummy, corregido por la revisión del issue #2 (§4.2): un koff constante de 0,01 da error log10 0,328, menor que el v1 estricto (0,342). Pero con una constante honesta (mediana de las otras dos películas, sin usar la película evaluada): kon 0,264 contra 0,141 del v1, koff 0,330 contra 0,342, D_anchor 0,126 contra 0,046. La cinética actual apenas supera a una constante en koff; en kon y D_anchor la pierde. Además, el baseline de mediana de `v1_hmm/README.md` usa los 3 ejemplos a la vez, así que es optimista.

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
7. La escala por partícula funciona (medido en la revisión del issue #2 sobre v0 con los params ya ajustados, sin reajustar EM): 13 escalas de D por track en exp(-0,45) a exp(0,45), prior gaussiano en ln(escala) centrado en 0, forward-backward por escala, marginales ponderadas por prior × verosimilitud del track, decodificación por mediana. Total exact 0,481 → 0,523, MAE 0,596 → 0,529 (σ = 0,15). Depende poco de σ: entre 0,1 y 0,3 el total va de 0,518 a 0,523. Con σ = 0 se recupera exactamente la v0. Por película: 8PXAOX 0,435 → 0,457 (MAE 0,675 → 0,638), BWPU3Z 0,468 → 0,544 (0,602 → 0,483), 9HV39E 0,538 → 0,565 (0,513 → 0,475). Límite: solo 3 películas, todas N = 6 y dt = 1; falta reajustar el EM con la escala dentro.
8. El HMM actual omite c(t): usa una tasa de unión constante en toda la película (confirmado en la revisión del issue #2).
9. kdig desde c(t) y aterrizajes es el punto más débil del plan (issue #2, §4.3): los aterrizajes por 600 s solo caen con claridad en C12 (BWPU3Z, 45/46/27/40/33/29), la condición que creemos con kdig = 0; lo contrario de lo esperado. En 8PXAOX: 86/96/86/74/87/100; en 9HV39E: 109/107/108/115/113/111. Son pocas cuentas: probar en el simulador antes de apoyar la fase de cinética en ello.
10. El barrido LSTM usó los rasgos v1 (D_s, v, msd1, msd2), no el preprocesamiento v2; la conclusión «el LSTM no supera al HMM» vale para esa versión (issue #2, §4.1). Los números se reproducen localmente: c029 época 20 da 0,4726 / 0,5903; la selección anidada honesta da 0,4588.

## 5. Pendientes de la revisión del issue #2

### 5.1 Umbrales de `Targets` (`src/harness.py`)

Están redondeados y la propia v1 fallaría 4 de los 7 chequeos:

| Chequeo | Valor real v1 | Umbral actual | Estado |
|---|---|---|---|
| bonds exact | 0,480687 | ≥ 0,481 | falla |
| kon | 0,140623 | ≤ 0,1406 | falla |
| kdig | 0,510124 | ≤ 0,5101 | falla |
| D_anchor | 0,046046 | ≤ 0,046 | falla |

Además, el umbral de koff (0,3423, de la v1) no es el mejor medido: la v0 da 0,2897, y por eso el dummy (0,328) pasa ese chequeo.

Corrección: poner los valores sin redondear, añadir una tolerancia pequeña (p. ej. 1e-4) y usar 0,2897 en koff.

### 5.2 La v1 no cabe en los contratos actuales

- El clasificador de condiciones se entrena con las 75 películas de `data/` y su `condition_id`, pero `fit` solo recibe los ejemplos, que son todos N = 6: de ahí no se puede aprender N = 18.
- La selección de N = 18 (las 10 más probables) y el reescalado a 5 películas por condición necesitan ver todo el test junto, y `predict` va película por película.

Corrección: que `fit` reciba también `data/` (dejando fuera la película evaluada en el chequeo `n_binders`), y añadir un paso opcional por conjunto completo.

### 5.3 Comunicación

- Subir al issue #2 `outputs/lstm/sweep_gpu_center/summary_per_fold.csv` y `outputs/lstm/experiments.csv`: la revisión no pudo verificar 0,473/0,459 porque `outputs/` está en `.gitignore`. Los números sí se reproducen localmente (§4, hallazgo 10).
- Responder en el issue las aclaraciones §4.1 a §4.3 (rasgos v1 del barrido, constante honesta en kon y D_anchor, kdig desde aterrizajes).

## 6. Arquitectura de `src/`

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
- Umbrales (`Targets`) = mejor resultado medido; un pipeline nuevo pasa si los iguala o mejora. Al superar un umbral, actualizarlo con la fuente. Con la corrección §5.1: valores sin redondear, tolerancia 1e-4 y koff 0,2897.

Agregar una versión nueva (p. ej. v2_hmm):

```python
# src/v2_hmm/... implementa los contratos; en src/pipelines.py:
@register("v2_hmm")
def v2_hmm() -> Pipeline:
    return Pipeline("v2_hmm", MiMultivalency(), MiBonds(), MiKinetics())
```

## 7. Fases

Cada fase sigue solo si mejora la medición de la anterior. Antes de correr, escribir la predicción; al cerrar, comparar. El orden sigue la propuesta de la revisión del issue #2: umbrales + v0, escala por partícula, simulador, contratos + v1, cinética.

### Fase 0: umbrales y port de v0

- [x] Validar la entrega v1 contra el README: 75 + 75 archivos de bonds con todas las filas (28,0 M y 28,2 M), bonds en 1..n_binders, n_binders igual al N real en data, params completos.
- [x] Esqueleto `src/`: contratos, harness con score.py, dummy, registro y escritura de la entrega. ruff y ty pasan.
- [x] Dummy en rojo: `python -m src evaluate` sale con código 1 (1/7 chequeos).
- [ ] Corregir los umbrales de `Targets` (§5.1): valores sin redondear, tolerancia 1e-4, koff 0,2897.
- [ ] Portar v0_hmm como pipeline dentro de `src/`; el harness debe reproducir 0,481 / 0,596 (verde contra los umbrales corregidos).
- [ ] Generar una entrega smoke con `python -m src submit --pipeline v0_hmm` y validar formato.

Criterio: el harness reproduce los números de v0 con score.py.

### Fase 1: escala por partícula

- [ ] Marginalizar un factor de D por track dentro del HMM (prior gaussiano en ln(escala), forward-backward por escala, marginales ponderadas por prior × verosimilitud del track).
- [ ] Reajustar el EM con la escala dentro (la prueba rápida del issue #2 no lo hizo).
- [ ] LOOV en las 3 películas con selección honesta.

Criterio: supera 0,481 (la prueba rápida sin reajustar EM da 0,523; σ = 0,1 a 0,3 da 0,518 a 0,523) y no empeora película por película sin justificación.

### Fase 2: simulador (`Simulator`)

- [ ] Uniones y pérdidas con Gillespie: kon (N - k) c(t), koff k, kdig k; c(t) baja por el corte.
- [ ] ±20 % de tasas por partícula; ley D(k) medida (k·D_k sube 15 a 20 % de k = 1 a 6) y ±15 % de D por partícula.
- [ ] Ruido de localización (estándar 25 a 40 nm; alto medido en C05), huecos (1 a 4 %), label_fraction, censura al final.
- [ ] Parámetros por condición desde los params v1 de data.
- [ ] Estimar la ley D(k) con N = 18 (10 películas de data) y el tamaño de la reserva de LPS (caída de aterrizajes).
- [ ] Comprobar si kdig se puede recuperar desde c(t) y aterrizajes (hallazgo 9): el dato real solo muestra caída en C12.

Criterio: estadísticas simuladas compatibles con las reales por condición (D_loc por k, duración de tracks, huecos, tracks por película, aterrizajes en el tiempo). Sirve para validar dt = 0,2 y N = 18 antes de usar la v2 en esas películas.

### Fase 3: v2_hmm

- [ ] c(t) variable (el HMM actual usa tasa de unión constante, confirmado en el hallazgo 8).
- [ ] Emisión con ruido en dt = 0,2 y ruido alto.
- [ ] Validar en las 3 películas reales y en el sintético de cada régimen (dt = 0,2, N = 18, dt = 5).

Criterio: supera el mejor resultado real de las fases anteriores y no empeora en el sintético de ningún régimen.

### Fase 4: contratos y port de v1

- [ ] Corregir los contratos (§5.2): `fit` recibe también `data/` (menos la película del chequeo `n_binders`) y un paso opcional por conjunto completo.
- [ ] Portar v1_hmm (clasificador de condiciones, N = 18 top 10, cinética); reproducir 97,3 % de n_binders en data y los errores de params de la v1 contra los umbrales corregidos.
- [ ] Generar `outputs/submission/` con `python -m src submit --pipeline v1_hmm` y validar formato.

Criterio: la v1 pasa el harness completo con los contratos corregidos.

### Fase 5: cinética y eventos

- [ ] kon, koff, kdig desde los cambios de k inferidos, c(t) y la tasa de aterrizaje; validar primero en el simulador si kdig se puede recuperar (hallazgo 9).
- [ ] Lista de eventos por track con P(corte) por pérdida.

Criterio: error log10 menor que los umbrales en examples_kinetics y en sintéticos con cinética conocida. Ojo (§4.2): una constante honesta solo gana en koff (0,330 contra 0,342); en kon (0,264 contra 0,141) y D_anchor (0,126 contra 0,046) la v1 ganará, así que la mejora debe venir del modelo, no de la constante.

### Fase 6 (opcional): LSTM corrector

- [ ] Entrada: posterior del HMM + rasgos v2; entrenamiento con sintéticos.
- [ ] El barrido anterior usó rasgos v1 y no superó al HMM (0,459 honesto contra 0,481, hallazgo 10); si se reintenta, es como corrector y con selección anidada.

Criterio: supera al HMM con selección anidada; si no, se descarta.

### Fase 7: entrega y presentación

- [ ] Entrega final con un solo comando; animaciones (`src/viz_preprocess.py`), eventos por track, incertidumbre.

## 8. Protocolo de validación

1. LOOV por película; nunca dividir tracks o frames de una película entre ajuste y evaluación.
2. Elegir configuraciones con selección anidada (lección del barrido LSTM: 0,473 sesgado contra 0,459 honesto).
3. Regímenes sin etiquetas (dt = 0,2, N = 18, dt = 5): validar en sintético con verdad conocida.
4. `score.py` oficial decide; los umbrales se actualizan solo con números del harness.

## 9. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Umbrales redondeados: la v1 falla 4 de 7 chequeos | medio | corrección §5.1 en la Fase 0 |
| dt = 0,2 sin validar (32 % del puntaje de bonds) | alto | simulador, Fase 2 |
| Ley D(k) con N = 18 desconocida | medio | estimarla de data antes de simular |
| koff y kdig no separables por evento | alto en params | separación estadística vía c(t) |
| kdig no recuperable desde c(t) y aterrizajes | alto en params | probar en el simulador antes (Fase 2, hallazgo 9) |
| Simulador no fiel a los datos | alto | criterio de aceptación de la Fase 2 antes de usarlo |

## 10. Preguntas abiertas

1. ¿Cuenta `n_binders` en la nota final? score.py lo puntúa; las plantillas no lo piden. Se entrega igual.
2. ¿Cómo se combinan bonds y params en la nota final?
3. Tamaño de la reserva de LPS (necesario para c(t)).

## 11. Cómo ejecutar

```bash
uv run python -m src list                          # pipelines registrados
uv run python -m src evaluate --pipeline dummy     # rojo hasta tener un algoritmo
uv run python -m src evaluate --checks bonds       # solo un chequeo
uv run python -m src submit --pipeline dummy --limit 2 --out outputs/src/submission_smoke
uv run python -m src submit --pipeline v1_hmm      # entrega completa (cuando exista)
```