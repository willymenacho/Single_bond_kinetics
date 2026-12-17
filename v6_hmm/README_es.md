# v6 — agotamiento de LPS, tasas por partícula y BIC por película

> Notas de la primera v6, que usaba dos ajustes: uno para los enlaces y otro para las constantes. La entrega
> actual usa uno solo; ver [`README.md`](README.md).

La v6 parte del HMM de la v5 y del trabajo con el HMM libre + BIC (`hmm_libre_bic/`). Corrige los
fallos de la v5 que se pueden medir en los datos, sin leer nunca la columna `bonds`.

## 1. En qué falla la v5

La v5 se validó solo en las 6 películas de ejemplo: todas de 3 condiciones de referencia (C06, C09,
C12), con dt = 1 s, N = 6, ruido estándar y la misma cantidad de LPS. Medido en las 150 películas:

| fallo | evidencia | efecto en la v5 |
|---|---|---|
| **No modela el agotamiento de LPS, c(t)** | los aterrizajes del último tercio caen al 60–79 % de los del primero en C13, C08, C02 y C01 | `kon` sale como el promedio de la película, no el valor en c = 1. Control C08/C09 (LPS ×6): **4,7×** en vez de 6×. Réplica OJQYV0 de C08: `kon` 5 veces menor que sus hermanas; dispersión de `kon` en C08: 0,34 en log10 (mediana de las demás condiciones: 0,06) |
| **Tasas iguales para todas las partículas** | el enunciado dice ±20 % por partícula. En los enlaces verdaderos la subida por sitio libre **crece con k** (16 → 20·10⁻³ en 8PXAOX): las partículas que llegan a k alto son las de `kon` alto | `koff + kdig` sesgado (error 0,028 en los ejemplos) |
| **Sin término aditivo en la emisión** | la v5 reutilizó el `off` de la v2 como la fricción `c` | en estos datos importa poco: la correlación entre pasos consecutivos es ≈ 0 en todas las condiciones (−0,006 en C05, la de ruido alto). Se repone igual |
| **Reparto `koff`/`kdig` fijo (64 %)** | solo la digestión gasta LPS | la única medida posible del reparto, el agotamiento, no se usaba |

## 2. Qué hace la v6

`hmm_v6.py` es un HMM de nacimiento y muerte por película, como la v5 (escala de D por traza,
ley `1/D(k) = k/D_anchor + c`, huecos con `expm(Q·s·dt)` y salida al final de la traza), con cuatro
cambios:

1. **`kon(t) = kon · c(t)`** con `c(t) = 1 − (1 − c_fin) · A(t)/A(T)`. A(t) es la integral de los
   enlaces de todas las partículas (las marcadas divididas por `label_fraction`), sacada de la
   decodificación de la propia película. La película se corta en 12 bloques de tiempo, y cada paso
   usa la matriz de transición de su bloque.
2. **Reloj de aterrizajes.** Los aterrizajes son un proceso de Poisson de tasa ∝ c(t). Su
   verosimilitud se suma a la del HMM al ajustar `c_fin`.
3. **Heterogeneidad de tasas por partícula** (`--het`). La rejilla por traza pasa a ser
   (escala de D) × (multiplicador de `kon`) × (multiplicador de `koff + kdig`), con 3 nodos de
   Gauss–Hermite de una lognormal de σ = 0,2, lo que declara el enunciado. No agrega parámetros libres.
4. **Emisión `var = 2·dt·s·e/(k/D_anchor + c) + off`.**

**BIC por película, como en el HMM libre + BIC.** En cada película se ajusta el modelo sin agotamiento (M0)
y con agotamiento (M1), y BIC decide si el agotamiento se detecta. Aquí BIC no elige el número
de estados, que en `hmm_libre_bic` se vio que no sirve para saber N, sino **qué física hace falta**
en cada película.

**Dos modelos combinados** (`armar_v6.py`):

| sale de | qué | por qué |
|---|---|---|
| ajuste con la rejilla fina de D (9 escalas) | **enlaces** | con heterogeneidad la rejilla de D baja a 5 escalas y los enlaces pierden 0,4 puntos |
| ajuste con heterogeneidad de tasas (`--het`) | **constantes** | `koff + kdig` y `D_anchor` mejoran mucho (tabla de abajo) |
| modelo con agotamiento (M1) | `kon`, `koff + kdig` | se pide `kon` al inicio (c = 1); M0 da un promedio |
| bosque aleatorio de condiciones (`clasificar_v6.py`) | P(condición) en test | para llevar a test lo que se mide por condición |

**Reparto `koff`/`kdig`.** Como dc/dt = −kdig·B(t)/L0 con L0 = L_ref·rel_lps, cada película mide
kdig = κ·L_ref·rel_lps con κ = (1 − c_fin)/A(T). L_ref es una constante física global, lo único que
sale de las respuestas: L_ref ≈ 1,3·10⁵ (con el ajuste sin `--het`, 1,9·10⁵; el estimador de la rama `pabloux` daba 1,7·10⁵).
La fracción medida solo se usa donde BIC detecta agotamiento en la mayoría de las réplicas de la
condición (con el ajuste `--het`: C01, C02, C05, C08, C09, C10, C11, C13), y se contrae a la mitad hacia
la fracción de referencia (0,64) en escala logit. Las fracciones usadas quedan entre 0,54 y 0,69
(`resultados/por_condicion_v6.csv`). En el resto se queda en 0,64: allí κ es ruido (sale distinto de 0 incluso en C04 y C12,
que no digieren). C04 y C12 llevan `kdig = 0`, como desde la v1.

## 3. Resultados

Ejemplos, con el `score.py` oficial (error |log10| medio de las constantes):

| | v5 | **v6** |
|---|---|---|
| Enlaces, exacto | 0,5577 | **0,5573** |
| Enlaces, error absoluto medio | 0,4747 | 0,4753 |
| `kon` | 0,0223 | **0,0145** |
| `koff + kdig` (la suma que mide el HMM) | 0,0278 | **0,0142** |
| `koff` | 0,0873 | 0,0923 |
| `kdig` | 0,0297 | 0,0323 |
| `D_anchor` | 0,0059 | **0,0048** |

Los enlaces no cambian: en las películas de ejemplo casi no hay agotamiento. `kon` mejora un 35 %,
la suma `koff + kdig` un 49 % y `D_anchor` un 19 %. `koff` y `kdig` quedan prácticamente igual
(0,092/0,032 frente a 0,087/0,030), porque su error lo domina el reparto, y en los ejemplos (C06 y C09)
el reparto sigue cerca de 0,64. La media de las cuatro tasas puntuadas en los ejemplos queda igual
(0,0360 frente a 0,0363). **La ganancia está en las condiciones con agotamiento**, que los ejemplos
no cubren, y la muestran los controles de abajo.

**Controles entre condiciones, sin respuestas** (data/, mediana de las 5 réplicas):

| | esperado | v5 | **v6** |
|---|---|---|---|
| `kon` C08 / C09 (LPS ×6) | 6 | 4,71 | **6,07** |
| dispersión de `kon` en C08 (log10) | ~0,06 | 0,337 | **0,078** |
| `kon` de OJQYV0 (réplica de C08) | ≈ sus réplicas (0,09–0,15) | 0,013 | **0,087** |

El efecto sobre la puntuación oculta está en las condiciones con agotamiento: C01, C02, C08, C13 y
sus equivalentes de test, unas 40 de las 150 películas.

## 4. Limitaciones

- Los ejemplos con verdad son de condiciones con poco agotamiento, así que la mejora en `kon` de
  C08/C13/C02/C01 se apoya en el control entre condiciones, no en respuestas.
- El reparto `koff`/`kdig` en C06/C09/C05/C10/C11 y en las de pocos fagos (C03, C07, C14, C15) sigue
  siendo la fracción de referencia: con poca carga de enlaces el agotamiento no se mide.
- Usar M1 para `kon` en todas las películas, y no solo donde BIC lo elige, se decidió por el
  argumento físico y se comprobó en los 3 ejemplos (0,0226 → 0,0146 con `--het`).
- C15 (fagos ×6, LPS ×0,167) no muestra agotamiento y queda en 0,64. Si allí hubiera digestión,
  con tan poco LPS debería verse; puede que C15 no digiera.

## 5. Archivos y cómo reproducir

| archivo | qué es |
|---|---|
| `hmm_v6.py` | el modelo: agotamiento, reloj de aterrizajes, heterogeneidad de tasas, BIC M0/M1 |
| `fb_numba.py` | el paso E compilado con numba (mismo resultado que `paso_e_py`, de 3 a 19 veces más rápido) |
| `correr_v6.py` | lanza las 156 películas, una por proceso (`--het` para la variante de constantes) |
| `clasificar_v6.py` | P(condición) para test con el bosque aleatorio de la v1 |
| `armar_v6.py` | reparto `koff`/`kdig`, puntuación de ejemplos, controles y entrega |
| `resultados/` | `params_*.csv`, `bonds_*.zip`, estimaciones crudas, tabla por condición, resumen |

```bash
export P1_DATOS=/ruta/public
python3 -I v6_hmm/correr_v6.py --salida salidas/v6                 # enlaces   (~45 min, 16 núcleos)
python3 -I v6_hmm/correr_v6.py --het --salida salidas/v6_het       # constantes (~40 min)
python3 -I v6_hmm/clasificar_v6.py
python3 -I v6_hmm/armar_v6.py --v6 salidas/v6 --v6het salidas/v6_het --entrega submission_v6
```

Arranca de las estimaciones de la v5 (`v5_hmm/resultados/estimaciones_crudas_v5.csv`) y toma N de
test de la v1. Necesita numpy, scipy, pandas, pyarrow, scikit-learn y numba.
