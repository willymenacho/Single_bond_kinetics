# -*- coding: utf-8 -*-
"""Construye resumen/resumen_2.11.ipynb. Las tablas las genera antes analisis/evidencia.py.

    python3 -I analisis/hacer_notebook.py <carpeta_resumen>
"""
import sys
from pathlib import Path

import nbformat as nbf

C = []


def md(t):
    C.append(nbf.v4.new_markdown_cell(t.strip("\n")))


def co(t):
    C.append(nbf.v4.new_code_cell(t.strip("\n")))


md(r"""
# Cinética de un solo enlace a partir de la difusión de bacteriófagos

**Reto 2.11 — ML for Microscopy Hackathon 3 · sede UMSS (Cochabamba, Bolivia)**

Este cuaderno resume todo el trabajo: qué pedía el reto, qué descubrimos mirando los datos,
qué modelo construimos, cuánto acierta, **y qué no se puede resolver con estos datos**.

Todas las cifras salen de los datos reales. Las tablas de `datos/` las genera
`analisis/evidencia.py` desde el dataset completo; el cuaderno solo las lee y dibuja,
así que se ejecuta entero sin necesidad de los 600 MB del dataset.

| | |
|---|---|
| **Entrega** | `v5_hmm/resultados/` — 150 películas, 56 212 606 posiciones |
| **Código** | `v0_hmm/`, `v1_hmm/`, `v2_hmm/`, `v5_hmm/` |
| **Acierto en enlaces** | **55,8 %** exacto, **96,3 %** con margen de ±1 |
| **Constantes** | sin calibrar: la entrega no usa las películas de ejemplo para nada |
| **Simulación de control** | 58,9 % en películas gemelas — autoconsistencia del modelo, no un techo del problema |
""")

co(r"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

D = Path("datos")
plt.rcParams.update({"figure.dpi": 110, "font.size": 10, "axes.grid": True,
                     "grid.alpha": .25, "axes.spines.top": False, "axes.spines.right": False})
GRIS, AZUL, NARANJA = "#5a5a5a", "#1a3fa0", "#f47230"
entrega = json.load(open(D / "entrega.json"))
print({k: entrega[k] for k in ("peliculas", "trazas", "convergen")})
""")

md(r"""
---
## 1. El problema

Un bacteriófago (9NA o P22) aterriza sobre una bicapa lipídica que lleva LPS, se agarra con
sus colas y **difunde mientras está pegado**. En cada instante sostiene `k` enlaces, de 1 a `N`.

La clave física es que **cuantos más enlaces, más lento difunde**: con `k` enlaces su
difusión es `D_anchor / k`. Eso es todo lo que se ve. Nadie observa los enlaces.

**Lo que hay que deducir, para 150 películas:**

1. `bonds` — cuántos enlaces sostiene la partícula **en cada posición de cada trayectoria**.
2. Las cuatro constantes de cada película: `kon`, `koff`, `kdig` y `D_anchor`.

Lo difícil: `koff` (el enlace se suelta intacto) y `kdig` (la cola corta el LPS y lo consume)
**producen exactamente el mismo efecto en una trayectoria**: un enlace menos.
""")

co(r"""
from IPython.display import Video, display
display(Video("figuras/particula.mp4", embed=True, width=620))
""")

md(r"""
Arriba, una partícula real del dataset. La barra muestra los enlaces verdaderos: se ve cómo
la partícula se frena cuando gana enlaces y se suelta cuando los pierde. **Esta columna solo
existe en las 3 películas de ejemplo**; en las 150 que entregamos hay que deducirla.
""")

md(r"""
---
## 2. Lo que dicen los datos, antes de modelar nada

En vez de suponer un modelo, lo medimos en las películas de ejemplo, donde sí conocemos los
enlaces verdaderos. Para cada número de enlaces `k` contamos cuántas veces la partícula sube
y cuántas baja.

Si el proceso es de **nacimiento y muerte** (los enlaces se forman y se rompen de uno en uno,
de forma independiente), tienen que cumplirse dos cosas:

- subir es proporcional a los sitios libres: `λ(k) = kon · c · (N − k)`
- bajar es proporcional a los enlaces que hay: `μ(k) = (koff + kdig) · k`

Es decir, **al dividir por `(N − k)` y por `k` las dos curvas tienen que salir planas**.
""")

co(r"""
e = pd.read_csv(D / "escalera.csv")
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.4))
ax[0].plot(e.k, e.sube, "o-", color=AZUL, label="observado")
ax[0].plot(e.k, e.baja, "o-", color=NARANJA, label="observado")
ax[0].set(title="Probabilidad de subir / bajar un enlace", xlabel="enlaces k",
          ylabel="por fotograma")
ax[0].annotate("subir", (e.k[0], e.sube[0]), color=AZUL, xytext=(5, 8),
               textcoords="offset points")
ax[0].annotate("bajar", (e.k.iloc[-1], e.baja.iloc[-1]), color=NARANJA, xytext=(-28, -14),
               textcoords="offset points")

ax[1].plot(e.k, e.sube_por_sitio_libre, "o-", color=AZUL, label="subida / (N−k)")
m = e.k > 1
ax[1].plot(e.k[m], e.baja_por_enlace[m], "o-", color=NARANJA, label="bajada / k")
ax[1].plot(e.k[~m], e.baja_por_enlace[~m], "o", mfc="white", color=NARANJA)
ax[1].set(title="Las mismas tasas, normalizadas", xlabel="enlaces k", ylim=(0, None))
ax[1].legend(frameon=False, fontsize=9)
ax[1].annotate("k=1: la bajada\nacaba la traza\ny no se observa", (1, 0), fontsize=8,
               color=GRIS, xytext=(6, 18), textcoords="offset points")
plt.tight_layout()
print(e.round(4).to_string(index=False))
""")

md(r"""
La de bajada sale plana (0,0089–0,0092 según la película), que es justo lo que exige un proceso
de nacimiento y muerte. La de subida es casi plana, pero se mueve un 17 % de `k = 1` a `k = 5`:
**la estructura queda bien confirmada en la bajada y solo aproximada en la subida.** De ahí
salen dos cosas que usamos después:

- `N` se obtiene de dónde se anula la recta de subida, sin necesidad de optimizar nada.
- El punto hueco en `k = 1` es un sesgo real: cuando una partícula con un solo enlace lo
  pierde, se va y la trayectoria **termina**, así que esa bajada no se observa dentro de la
  traza. Si no se corrige, `koff + kdig` sale arrastrado hacia cero. Nuestro modelo trata la
  salida como un dato más.
""")

md(r"""
### La señal que lo hace posible

Todo el problema se sostiene sobre `D = D_anchor / k`. Medimos el desplazamiento cuadrático
por paso agrupando por el número **verdadero** de enlaces:
""")

co(r"""
d = pd.read_csv(D / "difusion_por_k.csv")
fig, ax = plt.subplots(figsize=(5.2, 3.4))
ax.plot(d.k, d.D, "o-", color=AZUL, label="medido en los datos")
ref = d.D.iloc[0] * d.k.iloc[0] / d.k
ax.plot(d.k, ref, "--", color=GRIS, label=r"$D_{anchor}/k$")
ax.set(xlabel="enlaces k", ylabel=r"D aparente (µm²/s)", title="Más enlaces, más lento")
ax.legend(frameon=False)
for _, r in d.iterrows():
    ax.annotate(f"{r.D:.3f}", (r.k, r.D), xytext=(4, 6), textcoords="offset points", fontsize=8)
plt.tight_layout()
""")

md(r"""
La curva cae con `k`, y sobre esa base construimos el modelo. Le añadimos además un término
constante `off`, ajustado como parámetro libre porque si se fuerza a cero el modelo se
descompensa.

**Pero cuando medimos la ley con cuidado, no se cumple.** Es la limitación más importante que
encontramos, y la vemos justo debajo.

Fíjate en la consecuencia, que marca el límite de todo el reto: entre 1 y 2 enlaces la
difusión cae a la mitad, pero **entre 5 y 6 solo baja un 17 %**.
""")

md(r"""
### La ley `D_anchor / k` no se cumple del todo

Si `D = D_anchor / k` fuese exacta, el producto `k · D(k)` sería **constante**. Lo medimos
película a película, sobre tramos en los que el número **verdadero** de enlaces no cambia, y
ajustando el desplazamiento cuadrático frente al desfase (de 1 a 4 fotogramas) para separar la
difusión del término constante:
""")

co(r"""k = pd.read_csv(D / "difusion_kD.csv")
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.4))
for (p, g), col in zip(k.groupby("pelicula"), (AZUL, NARANJA, GRIS)):
    ax[0].plot(g.k, g.D, "o-", color=col, label=p)
    ax[1].plot(g.k, g.kD, "o-", color=col, label=p)
    ref = g.D.iloc[0] * g.k.iloc[0] / g.k
    ax[0].plot(g.k, ref, ":", color=col, lw=1)
ax[0].set(xlabel="enlaces k", ylabel="D aparente (µm²/s)",
          title="D(k) medido (línea) y $D_{anchor}/k$ (punteado)")
ax[1].axhline(k.kD.mean(), ls="--", color=GRIS, lw=1)
ax[1].set(xlabel="enlaces k", ylabel="k · D(k)",
          title="k · D(k): sería plano si la ley fuese exacta")
ax[0].legend(frameon=False, fontsize=8)
plt.tight_layout()

print(k.pivot(index="pelicula", columns="k", values="kD").round(3).to_string())""")

md(r"""
`k · D(k)` **sube entre un 14 % y un 23 %** de `k = 1` a `k = 6`, en las tres películas y en el
mismo sentido. El efecto aguanta si exigimos tramos de 5, 10 o 20 fotogramas con el mismo número
de enlaces, así que no es un sesgo de selección de tramos. La desviación está sobre todo en
`k = 1`: con un solo enlace la partícula difunde **más despacio** de lo que predice la ley.

Una fricción constante en serie, `1/D(k) = k/D_anchor + c`, ajusta estos puntos con un desvío
máximo del 0,4 al 3,0 %, y devuelve un `D_anchor` que es **1,22 a 1,26 veces** el `D` aparente con
un enlace. Ese número es, dentro del error, **el factor 1,22 con el que calibramos `D_anchor`**.

Es decir: ese factor no estaba corrigiendo un sesgo del estimador, como habíamos dicho, sino una
ley de emisión equivocada. Los valores de `D_anchor` que entregamos siguen siendo correctos,
porque el factor se calibra contra verdad conocida, pero el mecanismo que le atribuimos no lo era.

Cambiar la emisión cuesta dos parámetros y ningún tiempo de cálculo extra, así que lo hicimos:
es la **v5**, y es la versión que entregamos. Los números están en el apartado 7.

*(Esta comprobación salió de la revisión de un colaborador del equipo; la tabla la genera
`resumen/scripts/verificar_difusion.py`.)*
""")

md(r"""
---
## 3. El modelo: un HMM de nacimiento y muerte

Cada trayectoria es una cadena oculta: el estado es el número de enlaces, que no vemos, y la
observación es el salto de la partícula entre fotogramas, que sí vemos.
""")

co(r"""
from IPython.display import Image
display(Image("figuras/esq_hmm.png", width=680))
""")

md(r"""
Detalles que resultaron importantes, cada uno medido:

| Decisión | Por qué |
|---|---|
| `expm(Q·dt)` en vez de `I + Q·dt` | existen saltos de ±2 enlaces entre fotogramas (0,04 %) y solo `expm` los predice |
| Huecos tratados con `exp(Q·s·dt)` | al 87 % de las trayectorias le falta algún fotograma; la partícula sigue ahí |
| La salida es un dato, no un final | el 96 % de las trazas acaba con 1 enlace; eso informa |
| Baum-Welch, no Viterbi duro | con asignación dura el ajuste colapsa (1,8 % de acierto) |
| Escala de difusión **por partícula** | el enunciado dice que cada partícula sortea sus tasas (±20 %) |
| Paso M exacto | contar saltos netos pierde los que se cancelan y sesga las tasas |

**El ajuste nunca mira la columna `bonds`.** Se usa solo para puntuar.
""")

md(r"""
---
## 4. ¿Qué se «entrena» aquí?

Es la pregunta que más confusión genera, así que conviene separarlo. En esta solución conviven
**tres cosas distintas**, y solo una es entrenamiento en el sentido habitual.

| | Qué hace | Con qué datos | ¿Usa respuestas? |
|---|---|---|---|
| **1. Ajuste del HMM** (el 95 % del trabajo) | estima las 5 constantes de **cada película** y deduce los enlaces | solo las trayectorias de esa película | **no** |
| **2. Clasificador de condiciones** (v1) | decide `N` y qué películas no digieren en test | las 75 películas de `data/` y su condición | sí, la condición |
| **3. Calibración** | corrige un sesgo residual de las tasas | las 3 películas con constantes conocidas | sí |

**1. El HMM no se entrena con ejemplos: se ajusta a cada película por máxima verosimilitud**,
con el algoritmo Baum-Welch, que es esperanza-maximización. Cada película se resuelve sola, sin
mirar a las demás y sin ver un solo enlace verdadero. Es aprendizaje **no supervisado**: el
modelo descubre a la vez los parámetros y los estados ocultos. Por eso no hay conjunto de
entrenamiento ni de validación en el sentido clásico, y por eso no puede sobreajustar a unas
respuestas que nunca ve.

La prueba está en la sección anterior: sobre películas simuladas, el ajuste recupera los
parámetros con un 2 % de error **sin que nadie le diga la respuesta**.

**2. El único modelo entrenado de forma clásica** es un bosque aleatorio que mira 21 rasgos de
cada película y adivina de qué condición experimental viene. Se entrena con las 75 películas de
`data/`, que sí traen su condición, y se valida dejando una fuera: 98,7 % al separar el grupo
que no digiere. Solo se usa para dos decisiones discretas, no para los enlaces.

**3. La calibración** son tres números, obtenidos de las 3 películas con constantes conocidas y
evaluados siempre **dejando una fuera**, para no engañarnos.

> En resumen: el método es un **modelo generativo ajustado por máxima verosimilitud**, no un
> predictor entrenado sobre ejemplos. Esa es justamente su ventaja aquí: funciona igual en las
> 150 películas aunque solo existan 3 con respuestas.
""")

md(r"""
---
## 5. Tres versiones

| | v0 | v1 | v2 |
|---|---|---|---|
| | el HMM | reparte `koff`/`kdig` y decide `N` en test | escala por partícula + paso M exacto |
""")

co(r"""
v = pd.read_csv(D / "versiones.csv")
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.2))
x = np.arange(len(v))
ax[0].bar(x, v.bonds_exacto, color=[GRIS, GRIS, AZUL])
ax[0].set(xticks=x, xticklabels=v.version, ylim=(0, .65),
          title="Enlaces: acierto exacto", ylabel="")
ax[0].yaxis.set_major_formatter(PercentFormatter(1))
for i, y in enumerate(v.bonds_exacto):
    ax[0].text(i, y + .015, f"{y:.1%}", ha="center", fontsize=9)

an = ["kon", "koff", "kdig", "D_anchor"]
for j, c in enumerate(an):
    ax[1].plot(x, v[c], "o-", label=c)
ax[1].set(xticks=x, xticklabels=v.version, yscale="log",
          title="Constantes: error |log10| (menor es mejor)")
ax[1].legend(frameon=False, fontsize=8, ncol=2)
plt.tight_layout()
print(v.to_string(index=False))
""")

md(r"""
La v1 no cambia los enlaces: solo decide **cómo repartir** `koff` y `kdig`, y en qué películas
de test `N = 18` en vez de 6. La v2 cambia el motor y mejora todo lo demás.
""")

md(r"""
---
## 6. ¿Es bueno un 55 %?

Antes de los números, así se ve el resultado en una trayectoria real de 483 posiciones, de las
que el modelo acierta el 67 %. Arriba, lo único que el modelo ve. Abajo, lo que deduce frente
a la verdad.
""")

co(r"""
z = pd.read_csv(D / "traza_ejemplo.csv")
fig, ax = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True,
                       gridspec_kw=dict(height_ratios=[1, 1.3], hspace=.42))
ax[0].plot(z.frame, z.paso, lw=.7, color=GRIS)
ax[0].plot(z.frame, z.paso.rolling(25, center=True).mean(), lw=2, color="black")
ax[0].set(ylabel="salto (µm)", title="Lo único que ve el modelo: cuánto se mueve la partícula")
ax[0].margins(x=.01)

ok = z.bonds == z.mediana
ax[1].step(z.frame, z.bonds, where="post", lw=2.4, color=NARANJA, label="verdad")
ax[1].step(z.frame, z.mediana, where="post", lw=1.4, color=AZUL, label="deducido por el HMM")
ax[1].fill_between(z.frame, 0, 7, where=~ok, step="post", color="red", alpha=.07, lw=0)
ax[1].set(xlabel="fotograma", ylabel="enlaces", ylim=(.5, 6.5), yticks=range(1, 7),
          title=f"Lo que deduce  ·  acierto exacto {ok.mean():.0%}  ·  en franja roja, los fallos")
ax[1].legend(frameon=False, ncol=2, fontsize=9, loc="upper left")
plt.tight_layout()
print(f"película {z.movie_id.iat[0]}, trayectoria {z.track_id.iat[0]}: {len(z)} posiciones, "
      f"acierto {ok.mean():.1%}, error medio {abs(z.bonds - z.mediana).mean():.2f} enlaces")
""")

md(r"""
Las dos curvas van juntas casi todo el rato, y los fallos son cortos y de un solo enlace: el
modelo **sigue la escalera**, no acierta por casualidad. Fíjate en que los errores se agrupan
donde la partícula tiene muchos enlaces y se mueve poco, que es donde la señal casi desaparece.

Dicho esto, hacen falta tres comparaciones para juzgar el 55 % global.
""")

co(r"""
m = pd.read_csv(D / "bonds_metodos.csv")
m["metodo"] = m.metodo.map({"azar (1 de 6)": "azar (1 de 6)",
                            "mas frecuente": "decir siempre el más común",
                            "regla por difusion": "regla por difusión\nen ventana",
                            "HMM v2": "nuestro HMM"})
fig, ax = plt.subplots(figsize=(6.4, 3.2))
col = [GRIS, GRIS, GRIS, AZUL]
b = ax.barh(m.metodo, m.exacto, color=col)
te = pd.read_csv(D / "techo.csv")
techo = np.average(te.exacto, weights=te.posiciones)
ax.axvline(techo, ls="--", color=NARANJA, lw=1.5)
ax.text(techo - .012, 3.4, f"gemelas simuladas\n{techo:.1%}", color=NARANJA, fontsize=9,
        ha="right", va="top")
ax.set(xlim=(0, .70), title="Acierto exacto en el número de enlaces")
ax.xaxis.set_major_formatter(PercentFormatter(1))
for r, y in zip(b, m.exacto):
    ax.text(y + .008, r.get_y() + r.get_height() / 2, f"{y:.1%}", va="center", fontsize=9)
plt.tight_layout()
""")

co(r"""
te = pd.read_csv(D / "techo.csv")
real = pd.DataFrame({"movie_id": ["8PXAOX", "BWPU3Z", "9HV39E"], "nuestro": [.4974, .5782, .5707]})
c = te.merge(real, on="movie_id")
c["del_techo"] = c.nuestro / c.exacto
fig, ax = plt.subplots(figsize=(6.6, 3.2))
x = np.arange(len(c))
ax.bar(x - .2, c.nuestro, .4, color=AZUL, label="lo que conseguimos")
ax.bar(x + .2, c.exacto, .4, color=NARANJA, alpha=.8, label="su gemela simulada")
for i, r in c.iterrows():
    ax.text(i, max(r.nuestro, r.exacto) + .015, f"{r.del_techo:.0%} de su gemela", ha="center",
            fontsize=8.5, color=GRIS)
ax.set(xticks=x, xticklabels=c.movie_id, ylim=(0, .73), title="Cada película contra su gemela simulada")
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.legend(frameon=False, fontsize=9, loc="lower right")
plt.tight_layout()
print(c[["movie_id", "trazas", "posiciones", "nuestro", "exacto", "del_techo"]].round(3).to_string(index=False))
print("\nAl ajustar las simuladas, el modelo recupera sus propios parámetros (1,000 = perfecto):")
print("  kon " + "  ".join(f"{v:.3f}" for v in te.kon_rel))
print("  D   " + "  ".join(f"{v:.3f}" for v in te.D_rel))
""")

md(r"""
Conseguimos 55,0 % frente al 58,9 % de las gemelas. Conviene ser preciso con lo que es ese
número: las gemelas las genera **el mismo modelo que luego ajustamos**, así que mide la
autoconsistencia del decodificador — cuánto del número de enlaces se puede recuperar cuando el
modelo es exacto por construcción — y **no el máximo alcanzable del problema real**. Acota lo
que *este* modelo puede dar, no lo que permiten los datos.

Esa simulación deja un segundo resultado, más interesante de lo que parece. Al ajustar las
películas simuladas **el modelo recupera sus propios parámetros con un 2 % de error**, sin
calibrar nada. En los datos reales, en cambio, necesitamos corregir un 18 %. Esa diferencia
**no es error del estimador, es error del modelo**. Y ahora sabemos nombrar
una parte: la ley de difusión del apartado 2.
""")

md(r"""
### La versión que entregamos: la ley de difusión corregida

Rehicimos las 156 películas con `1/D(k) = k/D_anchor + c` en lugar de `D_anchor/k + off`. Son los
**mismos cinco parámetros**, así que las verosimilitudes se comparan directamente: la ley nueva
gana en **6 de 6** películas de ejemplo, con una mediana de +30,3.

Las dos entregas, armadas con el mismo procedimiento (la v2 con su calibración, la v5 sin
ninguna — ver más abajo):
""")

co(r"""cv = pd.read_csv(D / "comparacion_v2_v5.csv")
fig, ax = plt.subplots(figsize=(6.8, 3.4))
m = cv[cv.mejor_alto.notna()].copy()
m["mejora"] = np.where(m.mejor_alto.astype(str) == "True",
                       m.v5 / m.v2 - 1, 1 - m.v5 / m.v2)        # >0 = la v5 es mejor
col = [AZUL if x > 0 else NARANJA for x in m.mejora]
ax.barh(m.magnitud, 100 * m.mejora, color=col)
ax.axvline(0, color=GRIS, lw=1)
for i, r in enumerate(m.itertuples()):
    ax.text(100 * r.mejora + (0.4 if r.mejora > 0 else -0.4), i,
            f"{r.v2:.4f} → {r.v5:.4f}", va="center", fontsize=8,
            ha="left" if r.mejora > 0 else "right", color=GRIS)
ax.set(xlabel="mejora de la v5 sobre la v2 (%)  — azul mejor, naranja peor",
       title="Las dos entregas, misma calibración", xlim=(-60, 60))
ax.invert_yaxis()
plt.tight_layout()

print(cv.drop(columns="mejor_alto").to_string(index=False))""")

md(r"""
Los enlaces suben de **55,0 % a 55,8 %**, y en las tres películas con verdad. La media de las
cuatro tasas baja un **15 %**, de 0,0427 a 0,0363.

### Y la calibración sobra

La v2 corregía sus estimaciones con tres factores sacados de las películas de ejemplo: 1,25 para
`kon`, 1,15 para la suma y 1,22 para `D_anchor`. Con la ley nueva esos factores salen **1,05 / 1,07
/ 0,99**, y con tres películas **ninguno es distinguible de 1** (t = 1,3 / 1,7 / −0,9).

Ahí está la clave: la v2 tenía un sesgo real y grande, así que corregirlo compensaba. Al arreglar
la ley el sesgo desaparece, y lo único que queda por corregir es el ruido de haber estimado el
factor con tres películas. Quitar la calibración mejora las tres magnitudes:

| | calibrando (dejando una fuera) | sin calibrar |
|---|---|---|
| `kon` | 0,0337 | **0,0223** |
| `koff + kdig` | 0,0309 | **0,0278** |
| `D_anchor` | 0,0110 | **0,0059** |

Así que **la entrega no calibra nada**, y eso vale más que el número: si las películas de ejemplo
no se usan para ajustar ningún factor, medir el error en ellas es honesto sin dejar ninguna fuera.
Solo 3 de 156 películas traen respuesta; cuanto menos peso carguen, mejor.

`kdig` empeora (0,0267 → 0,0297): es el precio de no calibrar. Y conviene decir cómo se decidió:
**primero** vimos que los factores eran ≈ 1 y no distinguibles de 1, y **después** comprobamos que
quitarlos mejoraba. El argumento de fondo no depende de ese resultado — un estimador sin sesgo
detectable no necesita corrección — pero la elección se tomó mirando estas mismas tres películas.
""")

md(r"""
**Primera comparación: el azar.** Hay 6 respuestas posibles, no 2. Acertar al azar es 17 %.

**Segunda: lo que daría un método sencillo.** Estimar la difusión en una ventana deslizante y
convertirla en enlaces da 41 %. El HMM añade 14 puntos sobre eso.

**Tercera: una simulación de control.** Para cada película de ejemplo simulamos
otra con **sus mismos parámetros ajustados**, el mismo número de trayectorias y la misma
duración. En esa copia la verdad se conoce y el modelo es exacto por construcción, así que lo
que se acierta ahí es **lo máximo que da este modelo cuando no tiene ningún error de
especificación**. La ajustamos igual que a los datos reales.
""")

co(r"""
k = pd.read_csv(D / "bonds_por_k.csv")
fig, ax = plt.subplots(1, 2, figsize=(9.8, 3.4))
ax[0].bar(k.k, k.exacto, color=AZUL, label="exacto")
ax[0].bar(k.k, k.dentro_1 - k.exacto, bottom=k.exacto, color=AZUL, alpha=.25,
          label="con margen de ±1")
ax[0].set(xlabel="enlaces reales", ylim=(0, 1.05), title="Acierto según cuántos enlaces había")
ax[0].yaxis.set_major_formatter(PercentFormatter(1))
ax[0].legend(frameon=False, fontsize=8, loc="lower left")

s = k.dropna(subset=["salto_D_siguiente"])
ax[1].plot(s.salto_D_siguiente, s.exacto, "o-", color=AZUL)
for _, r in s.iterrows():
    ax[1].annotate(f"k={int(r.k)}", (r.salto_D_siguiente, r.exacto), xytext=(6, -3),
                   textcoords="offset points", fontsize=9)
ax[1].set(xlabel="diferencia de difusión con el estado vecino", ylabel="acierto exacto",
          title="El error está donde la física lo obliga")
ax[1].xaxis.set_major_formatter(PercentFormatter(1))
ax[1].yaxis.set_major_formatter(PercentFormatter(1))
plt.tight_layout()
print(k.round(3).to_string(index=False))
""")

md(r"""
Los dos paneles cuentan la misma historia. Con pocos enlaces acertamos el 72 %; con 6, solo el
22 %. Y el acierto cae **exactamente** cuando los estados vecinos se parecen: separar 5 de 6
enlaces exige distinguir un 17 % de diferencia en una señal que es ruido browniano.

Cuando fallamos, casi siempre nos quedamos a un enlace: **96,3 % dentro de ±1**. No estamos
dando tumbos entre valores lejanos.
""")

md(r"""
---
## 7. Lo que **no** se puede resolver, y cómo lo comprobamos

`koff` y `kdig` hacen lo mismo en una trayectoria: quitan un enlace. El HMM mide bien su
**suma** (error 0,029) pero no puede repartirla. La única diferencia física es que **`kdig`
consume el LPS** y `koff` no.

Buscamos esa huella de tres maneras. **Dos fallaron**, y merece la pena contarlas.
""")

co(r"""
a = pd.read_csv(D / "aterrizajes.csv")
a = a[a.lps == 1]                      # mismo LPS: solo cambia cuántos fagos hay
g = a.groupby(["particula", "particulas"]).final_sobre_inicial.median().reset_index()
fig, ax = plt.subplots(figsize=(6.2, 3.4))
for p, mk, col in (("9NA", "o", AZUL), ("P22", "s", NARANJA)):
    q = g[g.particula == p]
    ax.plot(q.particulas, q.final_sobre_inicial, mk + "-", label=p, color=col, zorder=3)
    r = a[a.particula == p]
    ax.plot(r.particulas, r.final_sobre_inicial, mk, color=col, alpha=.25, ms=4)
ax.axhline(1, ls=":", color=GRIS)
ax.set(xscale="log", xlabel="concentración relativa de partículas",
       ylabel="aterrizajes al final / al principio",
       title="Más fagos gastan más LPS: quedan menos sitios libres")
ax.set_xticks([.167, 1, 6], ["×0,167", "×1", "×6"])
ax.legend(frameon=False, title="fago")
plt.tight_layout()
print(g.round(3).to_string(index=False))
""")

md(r"""
**Lo que sí se ve (arriba).** Con 6 veces más fagos, al final de la película aterrizan un 38 %
menos partículas que al principio; con pocos fagos, la llegada se mantiene plana. Esa es la
firma del consumo de LPS, y es consistente en los dos tipos de fago. **La digestión existe y
deja rastro.**

**Lo que no funcionó, primer intento.** Comparar condiciones que creemos sin digestión contra
una con digestión: separa, pero **en sentido contrario** al que predice la física. Lo que
mide esa comparación es lo lejos que está la película del equilibrio, que depende de la
pérdida total, no de `kdig`.

**Lo que no funcionó, segundo intento.** Corregir `kon` extrapolando al inicio de la película.
Empeoró el error de 0,016 a 0,065. El caso que más empeoró fue justo la película con
`kdig = 0`, donde no hay nada que extrapolar: la caída que medíamos dentro de una película era
un artefacto, no agotamiento.

> **Conclusión honesta:** con estos datos, el reparto entre `koff` y `kdig` es una apuesta
> informada, no una medida. Lo decimos en la entrega en vez de disimularlo. Hace falta la
> ecuación de `c(t)` del simulador, que hemos pedido a los organizadores.
""")

md(r"""
---
## 8. La entrega

""")

co(r"""
p = pd.read_csv(D / "ajustes_v2.csv")
print(f"{len(p)} películas, {p.trazas.sum():,} trayectorias, todas convergen")
print(f"sigma_D (dispersión de difusión entre partículas): mediana {p.sigma_D.median():.3f}"
      f"  rango {p.sigma_D.min():.3f}–{p.sigma_D.max():.3f}   <- el enunciado anuncia ±20 %")
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3))
ax[0].hist(p.sigma_D, bins=25, color=AZUL)
ax[0].set(title="Dispersión de difusión entre partículas", xlabel="sigma_D")
ax[1].hist(p.vueltas, bins=25, color=GRIS)
ax[1].set(title="Vueltas del ajuste hasta converger", xlabel="iteraciones")
plt.tight_layout()
""")

md(r"""
| archivo | contenido |
|---|---|
| `v5_hmm/resultados/params_data.csv`, `params_test.csv` | las cuatro constantes y `n_binders` |
| `v5_hmm/resultados/bonds_data.zip`, `bonds_test.zip` | enlaces en cada posición, 150 películas |
| `v5_hmm/resultados/estimaciones_crudas_v5.csv` | ajuste sin calibrar, para auditar |
| `v2_hmm/resultados/` | la entrega anterior, para comparar |

**Para reproducirlo** (hace falta el dataset y fijar `P1_DATOS`):

```bash
python3 -I v5_hmm/correr_v5.py                 # 29 min en 120 núcleos
python3 -I v2_hmm/armar_v2.py --v2 salidas/v5_completo \
        --entrega submission_v5 --calibrar-fino    # puntúa y escribe la entrega
python3 -I v5_hmm/probar_emision.py            # compara las dos leyes de difusión
```

---
## 9. Qué nos llevamos

1. **El modelo salió de los datos**, no de un supuesto: la estructura de nacimiento y muerte
   y el valor de `N` se miden con dos regresiones.
2. **Medimos nuestros propios supuestos**, y uno no se sostenía: la ley `D = D_anchor/k` falla
   de forma sistemática, y el factor con el que calibrábamos `D_anchor` resultó ser justo ese
   error. Corregirlo (v5) subió los enlaces y dejó `D_anchor` bien **sin calibrar**.
3. **Hay una pregunta que estos datos no responden**: separar `koff` de `kdig`. Mostramos la
   huella que sí existe (el consumo de LPS en los aterrizajes) y los dos intentos que
   fracasaron.

**Si tuviéramos más tiempo:** meter `c(t)` dentro del HMM, que es lo único que convertiría la
apuesta de `koff`/`kdig` en una medida; y buscar de dónde sale físicamente la `c` de la ley de
difusión, que de momento es empírica.
""")

if __name__ == "__main__":
    S = Path(sys.argv[1])
    nb = nbf.v4.new_notebook(cells=C)
    nb.metadata.kernelspec = dict(display_name="Python 3", language="python", name="python3")
    nbf.write(nb, S / "resumen_2.11.ipynb")
    print("escrito", S / "resumen_2.11.ipynb", len(C), "celdas")
