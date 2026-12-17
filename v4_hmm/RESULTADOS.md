# v4: resultados del entrenamiento (30 000 simulaciones)

Ejecutado el 16 dic 2026 con el código de esta rama (commit `da7ed44`, simulador ya corregido).
Las simulaciones se generaron en el clúster: 30 000 en 2 h 02 min con 120 núcleos, **0 fallos**.

## Qué hay en esta carpeta

| fichero | qué es |
|---|---|
| `modelo/npe.pkl` | la posterior del NPE entrenada (sbi, flujo NSF, 41 componentes) |
| `modelo/clasificador.pkl` | el detector de `kdig = 0` (gradient boosting calibrado) |
| `modelo/norma.json` | normalización de las entradas |
| `modelo/validacion.json` | métricas en las 3 600 simulaciones apartadas |
| `modelo/validacion_filas.csv` | una fila por simulación de validación |
| `modelo/comparacion_v1_v4.json` | la tabla de abajo, en bruto |
| `sims/sims_v4_30000.npz` | las 30 000 simulaciones ya resumidas: `X` (30 000 × 41), `T` (verdad), condición, `c_final`, `N`, `dt` |

El `.npz` evita tener que volver a simular: son 4,9 MB frente a 3,7 GB de los json crudos, y permite
reentrenar en unos 4 minutos en un portátil.

## Validación (error medio |log10|, métrica oficial)

Primero se entrenó con 13 992 simulaciones y después con las 30 000 completas. **Las cifras no se
mueven**, así que el límite no es el tamaño del conjunto de entrenamiento:

| | 13 992 | 30 000 |
|---|---|---|
| acierto de `kdig = 0` | 0,730 | 0,732 |
| `koff` | 0,225 | 0,222 |
| `kdig` | 0,560 | 0,554 |
| cobertura del intervalo 90 % de `f` | 0,888 | 0,883 |

Comparado con el reparto de la v1, sobre las mismas simulaciones apartadas:

| reparto `koff` / `kdig` | `koff` | `kdig` | acierta `kdig = 0` |
|---|---|---|---|
| `f = 0,64` fijo a secas | 0,343 | 0,765 | — |
| v1 (detector de cero + `f = 0,64`) | **0,208** | **0,181** | 0,987 |
| v4 NPE | 0,222 | 0,554 | 0,732 |

En `koff` empatan. En `kdig` el NPE va unas tres veces peor, y la causa está en la última columna:
el detector de la v1 acierta el cero el 98,7 % de las veces y el de la v4 el 73,2 %.

(Las tres primeras columnas salen de `validacion.json`, sobre las 3 600 simulaciones apartadas. Un
cálculo independiente sobre las 30 000 da 0,343 / 0,750 y 0,216 / 0,185: lo mismo dentro del ruido
de muestreo.)

Por grupos, el reparto fijo gana al NPE en todos los grupos con `kdig > 0`. Donde el NPE sí aporta
es en `koff` cuando `kdig = 0` de verdad (0,105 frente a 0,435), pero ahí su `kdig` se va a 1,009
precisamente por los ceros que no detecta.

Con esto **no se cumple la regla de aceptación de la §6 del `CONTEXTO.md`**, así que la entrega del
reto se queda con la v2 (HMM) más el reparto de la v1.

## Una pega metodológica

El simulador está bien: `comprobar.py` pasa con las 30 000 (ninguna componente con más del 10 % de
las películas reales fuera, ningún |z| medio > 1).

Pero el resumen de las simulaciones y el de las películas reales no se calculan desde el mismo sitio.
En `correr.py` (línea 135) el EM de cada simulación **arranca en los parámetros verdaderos** divididos
por los factores de calibración, y da 3 pasos. Medido sobre las 30 000:

- **0 de 30 000 convergieron**;
- el EM se aleja del arranque **0,014–0,017 dex**, mientras que la distancia a la verdad es
  **0,047–0,084 dex**: es decir, se queda prácticamente donde lo ponen.

En películas reales, en cambio, el arranque es el ajuste de la v2 ya convergido, que lleva su propio
error y su dispersión. El resultado es que el vector de entrada que la red ve en entrenamiento es
sistemáticamente **más limpio** que el que vería al aplicarse. Eso juega a favor del NPE en su propia
validación, y aun así pierde contra una regla fija de un solo número.

Si se retoma, el camino no es generar más simulaciones, sino que el arranque del EM en las
simulaciones tenga la misma dispersión que en los datos reales, o dejarlo converger.

## Reproducir

```bash
python3 -I v4_hmm/comprobar.py     # contrasta las simulaciones con las películas reales
python3 -I v4_hmm/entrenar.py      # reentrena y vuelve a validar (~4 min)
```

Hace falta `torch` y `sbi` (unos 1,1 GB con `python3 -m venv --system-site-packages`).

## Cómo leer las simulaciones

```python
import numpy as np
z = np.load("v4_hmm/sims/sims_v4_30000.npz", allow_pickle=False)

X = z["X"]              # (30000, 41)  el vector de entrada del NPE, en el orden de resumen.NOMBRES
T = z["T"]              # (30000, 4)   la verdad: log kon, log(koff+kdig), f = kdig/(koff+kdig), log D_anchor
nombres = z["nombres"]  # los 41 nombres de las columnas de X
cond = z["cond"]        # condicion de la plantilla (C01..C15)
c_final = z["c_final"]  # concentracion de LPS al final (1 - c_final es el agotamiento)
semilla = z["semilla"]; N = z["N"]; dt = z["dt"]

koff = np.exp(T[:, 1]) * (1 - T[:, 2])
kdig = np.exp(T[:, 1]) * T[:, 2]
print(X.shape, (kdig == 0).mean())      # (30000, 41)  0.2997
```

`X` es exactamente lo que devuelve `resumen.vector(...)`, así que se puede entrenar directamente sin
pasar por `cargar_sims` ni por los json. Para reentrenar con otra arquitectura basta sustituir la
llamada a `cargar_sims` de `entrenar.py` por esta carga.

Y para leer la validación del modelo que ya está entrenado:

```python
import json
v = json.load(open("v4_hmm/modelo/validacion.json"))
print(v["acierto_cero"], v["error"])     # metricas globales
print(v["por_grupo"])                    # desglose por agotamiento y por kdig = 0
```

`modelo/validacion_filas.csv` tiene una fila por simulación de validación, con la `f` verdadera, la
`P(kdig = 0)` que dio el clasificador, la mediana y el intervalo del NPE, y los errores de cada
variante del reparto. Es el fichero para mirar dónde falla caso a caso.
