# Resultados de la ejecución GPU del experimento 03

Evidencia de la ejecución `exp03_v6_synthetic_v1` en Colab (T4), copiada de `resultados_para_analizar.zip`
(SHA-256 `30f9d1cd42dabcb3e98fb32ee122ccaf08b9a51f2aaba0487f30ce91dec01fb2`).

Protocolo registrado antes de entrenar en el commit `8f3231f`. Ninguna red se entrenó, se detuvo ni se
normalizó con `bonds` reales: los objetivos son sintéticos. Las etiquetas reales se abrieron solo después de
congelar las predicciones. Los 15 hashes de `predictions_frozen.json` coinciden con los archivos del ZIP original.

## Resultado: A3 rechazado

Acierto exacto con la mediana posterior, medido con el `score.py` oficial en las tres películas con enlaces conocidos.

| Película | A0 = v5 | A1 | A2 | A3 |
|---|---:|---:|---:|---:|
| 8PXAOX | 50,50 % | 47,41 % | 49,08 % | 50,50 % |
| 9HV39E | 57,90 % | 54,57 % | 53,53 % | 57,99 % |
| BWPU3Z | 58,45 % | 49,67 % | 53,30 % | 58,70 % |
| Total | 55,77 % | 50,56 % | 52,05 % | 55,89 % |

- **A1**: BiGRU con los 13 rasgos de movimiento.
- **A2**: A1 más el paso normalizado con la física de cada película y la escala de la trayectoria.
- **A3**: A2 más la evidencia local y el posterior del v5. La salida es el posterior del v5 más una corrección aprendida.

A3 gana 0,12 puntos sobre el v5, con un intervalo bootstrap del 95 % de [+0,03, +0,20] (remuestreo por
trayectorias completas). Cumple C2, C3 y C4. No cumple C1, que pide al menos 1 punto, ni C5: el acierto con
6 enlaces baja en 9HV39E (1,06 % → 0,62 %) y en BWPU3Z (41,7 % → 40,6 %). La entrega sigue siendo la del HMM.

En la validación con simulaciones, A3 apenas mejora la época 0. En la partición de 8PXAOX ganó la época 0
con las tres semillas, así que allí A3 es idéntico al v5.

Para comparar: la solución principal `v6_hmm` obtiene 56,48 % (51,44 / 58,46 / 59,10 %), por encima de A3 en las tres películas.

## Otros datos medidos

- **Calibración del v5:** el ECE va de 0,005 a 0,025 según la película (`metrics.csv`), así que está bien calibrado.
- **Acierto con 6 enlaces del v5:** 0,9 %, 1,1 % y 41,7 % (`by_state.csv`). A1 y A2 no predicen nunca 6 enlaces.
- **Detección de cambios de estado:** F1 entre 0,13 y 0,23 con tolerancia de ±2 frames, igual en todas las variantes (`events.csv`).

## Archivos

| Archivo | Contenido |
|---|---|
| `evaluation/decision.json` | criterios C1–C5 y decisión |
| `evaluation/metrics.csv`, `scores.json` | métricas por película y variante, con matrices de confusión |
| `evaluation/by_state.csv`, `by_segment.csv`, `events.csv` | acierto por estado, por huecos y duración, y por eventos |
| `evaluation/bootstrap.csv` | intervalos emparejados de A3 frente a A0 |
| `evaluation/official_score.csv` | contraste con el `score.py` oficial |
| `evaluation/comparison.png` | figura de acierto por película |
| `experiment.json`, `training_results.json` | configuración, firmas y resultado de los 27 entrenamientos |
| `predictions_frozen.json` | hashes de las predicciones antes de abrir las etiquetas |
| `folds/<película>/<variante>/<semilla>/` | historial por época y resultado de cada entrenamiento |

No se incluyen los pesos (`.pt`), las probabilidades por posición (`.npy`) ni los parquet de `evaluation/official/`,
que contienen los `bonds` reales. Siguen en el ZIP original.
