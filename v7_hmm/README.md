# v7 — tasas por partícula también en los enlaces

La v7 parte de la v6 (línea base, sin tocar) y cambia **una cosa**, elegida por experimentos
de un solo cambio. Se validó solo con `examples_bonds`, `examples_kinetics` y simulaciones; nada
se ajustó mirando test.

## 1. Resultado

| | v6 | **v7** |
|---|---|---|
| enlaces, exacto (examples_bonds, `score.py`) | 0,5573 | **0,5648** (+0,75 puntos) |
| enlaces, error absoluto medio | 0,4753 | **0,4636** |
| 8PXAOX / 9HV39E / BWPU3Z exacto | 0,5045 / 0,5783 / 0,5845 | **0,5144 / 0,5846 / 0,5910** |
| enlaces exacto en 6 simulaciones (verdad conocida) | 0,5539 | **0,5603** (mejora en las 6) |
| constantes (kon · koff · kdig · D_anchor, error \|log10\|) | 0,0145 · 0,0923 · 0,0323 · 0,0048 | iguales (mismo ajuste) |

**Qué cambia.** Los enlaces salen ahora de un ajuste con **heterogeneidad de tasas por partícula**
(multiplicadores de `kon` y de `koff + kdig`, 3 nodos de Gauss–Hermite, σ = 0,2) **y** la rejilla
fina de D (9 escalas por traza). En la v6 la heterogeneidad solo se usaba para las constantes y con
5 escalas de D, porque así los enlaces perdían; con las 9 escalas los enlaces ganan en las tres
películas.

**Qué no cambia.** Las constantes (`kon`, `koff`, `kdig`, `D_anchor`), el reparto `koff`/`kdig`,
N en test y el clasificador de condiciones son los de la v6. Ningún experimento los mejoró:
E2 da un error medio de las cuatro constantes de 0,0361, frente a 0,0360 en la v6.

## 2. Experimentos

Uno por fila, cada uno con un solo cambio frente a su base. Detalle en
[`REGISTRO.md`](REGISTRO.md) y [`registro_experimentos.csv`](registro_experimentos.csv).
Regla: si no mejora la validación, se descarta.

| exp. | cambio | enlaces exacto | decisión |
|---|---|---|---|
| E0a | línea base v6 (ajuste de enlaces) | 0,5573 | base |
| E0b | línea base v6 (ajuste de constantes) | 0,5530 | base de las constantes |
| — | decodificación por moda o por redondeo de la media en vez de la mediana | 0,5567 / 0,5570 | descartado |
| E3 | E0a + rejilla de D de 15 puntos | 0,5578 | descartado (+0,05 puntos: ruido, el doble de tiempo) |
| E4 | E0a + fricción `c` propia de cada partícula | 0,5571 | descartado |
| **E2** | **E0a + tasas por partícula (kon y koff+kdig)** | **0,5648** | **aceptado para los enlaces** |
| E5 | E2 + σ de las tasas 0,3 | 0,5624 | descartado |
| E6 | E2 + σ de las tasas 0,15 | 0,5644 | descartado |
| E7 | E2 + 5 nodos de Gauss–Hermite | 0,5647 | descartado (igual, 3 veces más lento) |

El σ = 0,2 que declara el enunciado resulta ser el mejor. Las tres películas de ejemplo son
pocas, así que E2 se confirmó en **simulaciones** (`validar_simulacion.py`): gemelos de las tres
películas, con sus constantes v6, su número de trazas y ±20 % de tasas y D por partícula, generados con
el simulador de `hmm_libre_bic/evaluacion/`, con 2 semillas cada uno. Resultado en
[`resultados/validacion_simulacion.csv`](resultados/validacion_simulacion.csv):

| | exacto | MAE | kon | koff+kdig | D_anchor |
|---|---|---|---|---|---|
| E0a (v6) | 0,5539 | 0,4790 | 0,033 | 0,023 | 0,010 |
| E2 (v7) | **0,5603** | **0,4691** | **0,025** | **0,013** | **0,007** |

## 3. Entrega y comprobaciones

- 75 películas de data y 75 de test. 28 022 954 + 28 189 652 posiciones, todas con respuesta.
- `verificar_entrega.py` comprueba, sin pasar por el código que arma la entrega:
  - las películas de los params coinciden con las de cada plantilla;
  - no hay huecos y los valores son finitos y ≥ 0;
  - `n_binders` está en {6, 18};
  - hay un archivo de enlaces por película, con exactamente las (track_id, frame) del archivo de trazas;
  - los enlaces son enteros en [1, N].
  
  Resultado: **0 problemas**. Después corre `score.py` por línea de comandos sobre los ejemplos:
  examples_bonds 0,565 exacto, con 1 109 999 de 1 109 999 posiciones respondidas.
- Controles (como en la v6): C08/C09 = 6,07 (se esperan 6), y 66 películas con agotamiento detectado.

`resultados/`:
- `params_data.csv`, `params_test.csv`, `bonds_data.zip`, `bonds_test.zip`: la entrega.
- `estimaciones_crudas_v7.csv`, `por_condicion_v7.csv`: las constantes, que vienen del ajuste de la v6.
- `resumen_v7.json`.

## 4. Cómo se reproduce

```bash
export P1_DATOS=/ruta/public
python3 -I v7_hmm/correr_v7.py --procs 16 --salida salidas/v7_E2          # 156 películas, ~85 min
python3 -I v7_hmm/armar_v7.py --v6 salidas/v7_E2 --v6het salidas/v6_het \
        --entrega salidas/submission_v7 --resultados v7_hmm/resultados    # salidas/v6_het: v6_hmm/correr_v6.py --het
python3 -I v7_hmm/verificar_entrega.py salidas/submission_v7
# experimentos (6 películas de ejemplo) y simulaciones:
V7_SALIDAS=salidas/v7 python3 -I v7_hmm/experimento.py E2 "descripción" --cfg '{"het_kon": true, "het_off": true}'
python3 -I v7_hmm/validar_simulacion.py --cfgs '{"E0a": {}, "E2": {"het_kon": true, "het_off": true}}'
```

`hmm_v7.py` es `hmm_v6.py` con la rejilla configurable (`cfg`). Con `cfg` vacío da exactamente la v6
(diferencia de log-verosimilitud 0,0). Además guarda las posteriores completas p1..pN de cada posición.
