# Issue #2: Hallazgos de v0/v1 HMM y LSTM; nuevo plan: HMM + simulador en src/

> Recuperado el 2026-12-16 de https://github.com/willymenacho/Single_bond_kinetics/issues/2
> poco antes de que el repositorio fuera eliminado. Se recuperó solo el cuerpo del issue:
> no hubo forma de obtener comentarios ni etiquetas (la API ya devolvía 404).

- **Autor:** willypaz243
- **Estado:** OPEN (abierta al momento de la eliminación)
- **Creada:** 2026-12-16 05:02 UTC
- **Actualizada:** 2026-12-16 12:15 UTC

---

# Hallazgos de v0/v1 HMM y LSTM; nuevo plan: HMM + simulador en src/

## Resumen

Comparamos el HMM (v0 y v1) contra la ruta LSTM con el `score.py` oficial, dejando una película fuera cada vez, en las 3 películas de `examples_bonds`. El LSTM no supera al HMM, y el 42 % de las posiciones de test está en regímenes sin ninguna etiqueta. Decidimos cambiar de plan: el HMM queda como modelo principal, sumamos un simulador para validar los regímenes sin etiquetas y consolidamos el código definitivo en `src/`. El plan completo está en `docs/backlogs/solucion/backlog.md`.

## Resultados (bonds, examples_bonds)

| Método | Usa etiquetas | exact | MAE |
|---|---|---|---|
| v0 HMM (decodificador mediana) | no | **0,481** | **0,596** |
| v1 HMM | no | 0,481 | 0,596 |
| LSTM, ganador del barrido (c029, época 20) | sí | 0,473 | 0,590 |
| LSTM, selección honesta | sí | 0,459 | 0,612 |
| GMM sobre z (sin tiempo) | no | 0,388 | 0,779 |
| Regla simple sobre z (preprocesamiento v2) | niveles | 0,356 | 0,882 |

v1 da los mismos bonds que v0 en N = 6; sus cambios están en la cinética y en N = 18.

El 0,473 del LSTM está sesgado: c029 se eligió entre 44 combinaciones con las mismas películas con las que se mide. Con selección honesta (elegir con 2 películas y evaluar en la tercera) baja a 0,459. Por película gana en 8PXAOX y pierde en BWPU3Z y 9HV39E. La configuración típica del barrido llega a 0,469; en la época 40 sobreajusta (mediana 0,426).

## Hallazgos

1. **El HMM es la mejor base, y sin etiquetas.** Sus transiciones expm(Q dt s) ya cubren huecos, dt = 0,2, dt = 5 y saltos de 2 o 3 enlaces por frame.
2. **El tiempo es lo que suma, no el modelo de cada posición.** Clasificando cada posición por separado, el techo es 0,416 aunque se conozcan las distribuciones reales. El HMM llega a 0,481 porque usa la secuencia.
3. **Pocas etiquetas, de un solo régimen.** Solo 3 películas con bonds (1,11 M posiciones, unos 1400 tracks), todas N = 6, dt = 1, ruido estándar. En test, el 42 % de las posiciones son dt = 0,2 (32 %), N = 18 (9 %) o dt = 5 (1 %), sin ninguna etiqueta.
4. **El preprocesamiento v2 ayuda.** Normalizar D por película con el inicio de cada track baja la dispersión entre películas de 1,28 a 0,18 escalones, y la regla simple sube de 0,294 a 0,356 sin entrenar.
5. **Falta una escala por partícula.** D varía unos 15 % entre tracks (el README dice ±20 % en las tasas). En 9HV39E, el track 34 (D x0,89) sobreestima k durante tramos largos.
6. **La cinética apenas supera a una constante.** Un koff constante de 0,01 da error log10 0,328, menor que el v1 estricto (0,342); kon constante da 0,165 contra 0,141.
7. **La entrega v1 es válida.** Tiene 75 + 75 archivos de bonds con todas las filas, bonds en 1..n_binders, n_binders igual al N real en data y params completos.

## Decisión: nuevo plan

Ruta: **HMM + simulador**. El LSTM queda opcional, solo como corrector del HMM.

| Fase | Qué | Criterio para avanzar |
|---|---|---|
| 0 | Red de seguridad: esqueleto `src/` con contratos, harness con score.py y dummy (hecho, en rojo); portar v0/v1 como pipelines | El harness reproduce 0,481 / 0,596 |
| 1 | Simulador con el modelo del README (Gillespie, c(t), ±20 % por partícula, ley D(k), ruido, huecos) | Estadísticas simuladas compatibles con las reales por condición |
| 2 | v2_hmm: escala por track, c(t) variable, emisión con ruido a dt = 0,2 | Supera 0,481 y no empeora en el sintético de ningún régimen |
| 3 | Cinética y eventos: kon, koff, kdig desde cambios de k y c(t); P(corte) por pérdida | Menor error log10 que los umbrales |
| 4 | (Opcional) LSTM corrector entrenado con sintéticos | Supera al HMM con selección honesta |
| 5 | Entrega y presentación | Entrega con un solo comando |

## Cómo verificarlo

```bash
uv run python -m src evaluate --pipeline dummy   # sale con código 1: 1/7 chequeos
```

Fuentes: `v0_hmm/resultados/evaluacion_ejemplos.json`, `v1_hmm/resultados/resumen_v1.json`, `outputs/lstm/sweep_gpu_center/summary_per_fold.csv`, `outputs/lstm/experiments.csv`.

## Tareas

- [x] Validar la entrega v1
- [x] Esqueleto `src/` con harness y dummy
- [ ] Portar v0_hmm y v1_hmm a `src/`
- [ ] Simulador (Fase 1)
- [ ] v2_hmm (Fase 2)
- [ ] Cinética y eventos (Fase 3)