# v3c — la versión de Pablo con nuestro reparto de koff/kdig

**Esta es la entrega candidata de esta rama.** Los resultados están en
[`resultados/`](resultados/). En `main` la entrega es la v5; las dos están completas y se pueden
comparar sin salir de esta rama.

## De dónde sale

Dos trabajos independientes, con código distinto:

| parte | de dónde viene |
|---|---|
| enlaces, `D_anchor`, `kon`, `N` de `data/` y la **suma** `koff + kdig` | el estimador de Pablo, rama [`pabloux/problem-2.11`](../../../tree/pabloux/problem-2.11) |
| `N` de las películas de `test/` | nuestro clasificador de la v1 ([`v1_hmm/`](../v1_hmm/)) |
| el **reparto** de la suma en `koff` y `kdig` | nuestra regla de la v1 |

El estimador de Pablo modela el **agotamiento del LPS**: la concentración `c` baja a lo largo de
la película según se digiere, y de ahí saca `kdig` a partir del perfil de aterrizajes. Las
nuestras (v0 a v5) no lo modelan. Esa es la diferencia de fondo entre las dos entregas.

## Por qué el reparto es nuestro y no el suyo

La suma `koff + kdig` de Pablo es buena: error de unos 0,008 en log10 en los ejemplos. Separarla
en las dos constantes es lo difícil, y **su separación no pasa su propio control** (G5 = fail,
cociente 0,64, chi2/gl 7,75). La nuestra sí, así que se usa la nuestra: `kdig = 0` en las
condiciones C04 y C12, y el 64,0 % de la suma en el resto.

Hay que decirlo claro: esa fracción del 64 % y la regla de `kdig = 0` **salen de las tres
películas de `examples_kinetics`**, que son las mismas con las que luego se puntúa. El error de
`koff` y `kdig` que ves abajo es optimista en las dos entregas, no solo en esta.

## Puntuación en los ejemplos

| | v5 (`main`) | **v3c (esta rama)** |
|---|---|---|
| Enlaces, exacto | 0,5577 | **0,5600** |
| Enlaces, error absoluto medio | 0,4747 | **0,4720** |
| `kon`, \|log10\| | 0,0221 | **0,0106** |
| `koff`, \|log10\| | 0,0873 | **0,0811** |
| `kdig`, \|log10\| | **0,0297** | 0,0378 |
| `D_anchor`, \|log10\| | 0,0059 | **0,0041** |
| media de las cuatro tasas | 0,0363 | **0,0334** |

Son **tres películas**. Una diferencia de este tamaño en las tasas no es concluyente, y `koff` y
`kdig` son optimistas. La salida literal del `score.py` está en
[`resultados/puntuacion_ejemplos.txt`](resultados/puntuacion_ejemplos.txt).

## El argumento de verdad: el control entre condiciones

Esto no usa ninguna respuesta, solo `conditions.csv`. Las cinco películas de una condición son
réplicas del mismo experimento, y entre condiciones sabemos qué debería cambiar: `kon` se define a
`c = 1`, así que seis veces más LPS tienen que dar seis veces más `kon`, y la concentración de
partículas no debería tocarlo.

| par | esperado | v3c | v5 |
|---|---|---|---|
| **C08 / C09** (LPS ×6) | 6 | **6,11** | 3,07 |
| C13 / C09 | 1 | 1,10 | 0,89 |
| C11 / C09 | 1 | 1,17 | 1,00 |
| C15 / C09 | 0,167 | 0,131 | 0,157 |
| C02 / C06 | 1 | 0,85 | 0,72 |
| C14 / C06 | 1 | 0,76 | 0,81 |

Y dentro de C08, que son cinco réplicas de lo mismo, la v5 se descuadra: su dispersión de `kon`
es 0,337 en log10, frente a 0,069 de la v3c y 0,02–0,13 en todas las demás condiciones. Una
película, `OJQYV0`, le sale en 0,013 cuando sus réplicas están entre 0,063 y 0,086 — un factor 5
entre experimentos idénticos. La v3c las deja todas entre 0,098 y 0,14.

Lectura: el enunciado pide el `kon` **al inicio** de la película (`c = 1`), y la v5 estima algo
más parecido a un promedio del rodaje. Donde el LPS se agota de verdad, que es justo C08, ese
promedio se queda corto. En `test/` hay cinco películas con la misma firma: `MNDTDJ`, `TH628Y`,
`MDOC8S`, `3MPV1F` y `1S8KLB`.

**La reserva, que es importante:** si se quita C08 de esa tabla, gana la v5 — error medio 0,058
frente a 0,070. Toda la ventaja de la v3c en este control viene de esa condición. Y el enunciado
avisa de que dos condiciones con los mismos ajustes conocidos pueden diferir en lo desconocido,
así que estos cocientes son un indicio, no una medida del error.

Para reproducir la tabla entera:

```bash
P1_DATOS=/ruta/a/public python3 -I v3c_pablo/comparar.py
```

## En qué se diferencian las dos entregas

Mismos `N` y las mismas 18 películas con `kdig = 0`. Los enlaces son casi iguales: en una muestra
de 18 películas de `data/` coinciden en el 96 % de las posiciones (mediana; de 87 % a 99 %), y
donde más se separan es en C08, con un 76–90 %.

Las tasas de la v3c salen sistemáticamente más altas (media de `|log10(v3c/v5)|`):

| conjunto | N | películas | `kon` | `koff` | `kdig` | `D_anchor` |
|---|---|---|---|---|---|---|
| data | 6 | 65 | 0,077 | 0,040 | 0,045 | 0,008 |
| data | 18 | 10 | 0,062 | 0,036 | 0,036 | 0,018 |
| test | 6 | 65 | 0,084 | 0,043 | 0,047 | 0,008 |
| test | 18 | 10 | 0,054 | 0,034 | 0,034 | 0,016 |

## Qué entra del `score.py` y de las respuestas

Esto vale para las dos entregas, y conviene saberlo antes de leer ninguna tabla de arriba.

**El `score.py` no es parte de ningún modelo.** Es el evaluador de los organizadores. El ajuste
—`v5_hmm/hmm_v5.py` y `correr_v5.py` en la v5, el estimador de Pablo en la v3c— no lo importa, y
**nunca lee la columna `bonds`**. Es máxima verosimilitud sobre las posiciones `x`, `y`, y no hay
ningún bucle que optimice contra la puntuación. `score.py` solo aparece en los scripts que arman
la entrega, y casi siempre nada más que para imprimir el resultado.

Dicho eso, las **6 películas con respuesta** (`examples_bonds` y `examples_kinetics`, de 156) sí
entran en la cadena en tres sitios:

1. **Moda o mediana para los enlaces** (`v0_hmm/armar_v0.py`). Se puntuaron las dos con `score.py`
   sobre `examples_bonds` y se eligió la mejor. Aquí el score sí decide, aunque sea una elección
   entre dos opciones tomada con 3 películas.
2. **El reparto de `koff` y `kdig`**: la fracción del 64 % sale de `kinetics.csv`, que son las
   respuestas. **Es el punto importante.** Por eso los errores de `koff` y `kdig` de las tablas de
   arriba son optimistas, en las dos entregas: sin usar la película que se evalúa, el error de la
   v5 sube de 0,087 a 0,303 en `koff` y de 0,030 a 0,538 en `kdig`.
3. **La ley de difusión de la v5** se midió con los enlaces **verdaderos** de `examples_bonds`
   ([`resumen/scripts/verificar_difusion.py`](../resumen/scripts/verificar_difusion.py)). Es para
   lo que están los ejemplos, pero es una decisión de estructura del modelo tomada mirando 3
   películas. En la v3c, la calibración de `L_ref` usa el `kdig` real de `SAUJ7P` y `X6BIQ3`.

La v2 además corregía sus estimaciones con factores sacados de `kinetics.csv`. La v5 los quitó, y
mejoró: parte de la ganancia de la v5 es justo haber reducido esta dependencia.

**Cómo leer entonces los números.** `kon` y `D_anchor` no llevan calibración en la v5, así que sus
errores son razonablemente honestos; los de `koff` y `kdig` no lo son en ninguna de las dos. Y
nada de esto es la nota real: los organizadores puntúan las 150 películas contra una verdad que no
tenemos. El control entre condiciones de más arriba no tiene este problema, porque no usa ninguna
respuesta.

## Qué hay aquí

| archivo | qué es |
|---|---|
| `resultados/params_data.csv`, `params_test.csv` | las cuatro constantes y `n_binders` |
| `resultados/bonds_data.zip`, `bonds_test.zip` | enlaces en cada posición, 75 + 75 películas |
| `resultados/puntuacion_ejemplos.txt` | la salida del `score.py` oficial |
| `resultados/comparacion_v5_v3c.csv` | `kon` por condición en las dos entregas |
| `comparar.py` | compara las dos entregas; genera las tablas de arriba |
| `combinar.py` | une la base de Pablo con nuestro reparto de `koff`/`kdig` |
| `control_n.py` | control del clasificador de `N` sobre `data/`, donde `N` se conoce |
| `grupos.py`, `grupos/` | reparto de las películas en trabajos del clúster |
| `config/n_test.csv` | el `N` de cada película de `test/`, de nuestro clasificador v1 |
| `config/kdig0_test.csv` | las películas de `test/` a las que se les pone `kdig = 0` |
| `parches/` | los dos cambios sobre el código de Pablo, en formato `diff` |
| `mogon/` | los `sbatch` con los que se corrió |

La entrega se validó con el comprobador del propio repositorio de Pablo: 150 archivos de enlaces,
56 212 606 filas, 0 avisos, sin huecos.

## Reproducir

El cálculo pesado son los perfiles de agotamiento de las 156 películas, y pide un clúster: unas
16 h en 2 trabajos de 20 procesos para las de `N = 18`. Partiendo del repositorio de Pablo en el
commit `0431caa`:

```bash
# 1. aplicar los dos parches y copiar config/, grupos/ y los scripts de aqui
git apply v3c_pablo/parches/run_fit.py.patch v3c_pablo/parches/run_profiles.py.patch

# 2. ajustes y perfiles  (en el cluster)
sbatch mogon/pablo_grupo.sbatch n6_0 ... n6_7      # N = 6
sbatch mogon/pablo_n.sbatch n18_0                  # N = 18, los dos grupos
sbatch mogon/pablo_n.sbatch n18_1

# 3. constantes, combinacion y entrega
sbatch mogon/pablo_armar.sbatch v3                 # -> v3
sbatch mogon/pablo_combinar.sbatch v3              # -> v3c
```

## Crédito

El estimador que hay debajo de esta entrega — los enlaces, la emisión, el modelo de agotamiento
del LPS y la suma `koff + kdig` — es trabajo de **Pablo**, en su rama `pabloux/problem-2.11`. Lo
que se añade aquí es el `N` de `test/`, el reparto de la suma, el reparto en trabajos del clúster
y la comparación.
