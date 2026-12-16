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
| **Entrega** | `v2_hmm/resultados/` — 150 películas, 56 212 606 posiciones |
| **Código** | `v0_hmm/`, `v1_hmm/`, `v2_hmm/` |
| **Acierto en enlaces** | **55,0 %** exacto, **96,3 %** con margen de ±1 |
| **Techo medido del problema** | 57,5 % |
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
Las dos salen planas: **el modelo de nacimiento y muerte queda confirmado por los datos**, no
supuesto. De ahí salen dos cosas que usamos después:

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
La curva sigue `D_anchor / k`, pero **no baja hasta cero**: hay un suelo de ruido de
localización y de vibración alrededor de los anclajes. Ese suelo lo ajustamos como parámetro
libre, porque si se da por conocido el modelo se descompensa.

Fíjate en la consecuencia, que marca el límite de todo el reto: entre 1 y 2 enlaces la
difusión cae a la mitad, pero **entre 5 y 6 solo baja un 17 %**.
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
## 4. Tres versiones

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
## 5. ¿Es bueno un 55 %?

Es la pregunta correcta, y la respuesta necesita tres comparaciones.
""")

co(r"""
m = pd.read_csv(D / "bonds_metodos.csv")
fig, ax = plt.subplots(figsize=(6.4, 3.2))
col = [GRIS, GRIS, GRIS, AZUL]
b = ax.barh(m.metodo, m.exacto, color=col)
ax.axvline(.575, ls="--", color=NARANJA)
ax.text(.578, -.45, "techo medido\ndel problema", color=NARANJA, fontsize=8, va="bottom")
ax.set(xlim=(0, .68), title="Acierto exacto en el número de enlaces")
ax.xaxis.set_major_formatter(PercentFormatter(1))
for r, y in zip(b, m.exacto):
    ax.text(y + .008, r.get_y() + r.get_height() / 2, f"{y:.1%}", va="center", fontsize=9)
plt.tight_layout()
""")

md(r"""
**Primera comparación: el azar.** Hay 6 respuestas posibles, no 2. Acertar al azar es 17 %.

**Segunda: lo que daría un método sencillo.** Estimar la difusión en una ventana deslizante y
convertirla en enlaces da 41 %. El HMM añade 14 puntos sobre eso.

**Tercera, y la que de verdad contesta: el techo.** Simulamos películas **con nuestro propio
modelo**, donde la verdad se conoce y el modelo es exacto por construcción, y ajustamos igual
que en los datos reales. El máximo alcanzable fue **57,5 %**.

Estamos a 2,5 puntos de ese techo. **El 45 % restante no es un fallo del método: es
información que no está en los datos.**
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
## 6. Lo que **no** se puede resolver, y cómo lo comprobamos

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
## 7. La entrega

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
| `v2_hmm/resultados/params_data.csv`, `params_test.csv` | las cuatro constantes y `n_binders` |
| `v2_hmm/resultados/bonds_data.zip`, `bonds_test.zip` | enlaces en cada posición, 150 películas |
| `v2_hmm/resultados/estimaciones_crudas_v2.csv` | ajuste sin calibrar, para auditar |

**Para reproducirlo** (hace falta el dataset y fijar `P1_DATOS`):

```bash
python3 -I v2_hmm/correr_v2.py                 # 14 min en 76 núcleos
python3 -I v2_hmm/armar_v2.py --calibrar-fino  # puntúa y escribe la entrega
python3 -I v2_hmm/prueba_sintetica.py /tmp/p1  # el techo del 57,5 %
```

---
## 8. Qué nos llevamos

1. **El modelo salió de los datos**, no de un supuesto: la estructura de nacimiento y muerte
   y el valor de `N` se miden con dos regresiones.
2. **Sabemos dónde está el techo** y estamos a 2,5 puntos de él. Medir el límite del problema
   nos pareció tan importante como acercarnos a él.
3. **Hay una pregunta que estos datos no responden**: separar `koff` de `kdig`. Mostramos la
   huella que sí existe (el consumo de LPS en los aterrizajes) y los dos intentos que
   fracasaron.

**Si tuviéramos más tiempo:** meter `c(t)` dentro del HMM, que es lo único que convertiría esa
apuesta en una medida.
""")

if __name__ == "__main__":
    S = Path(sys.argv[1])
    nb = nbf.v4.new_notebook(cells=C)
    nb.metadata.kernelspec = dict(display_name="Python 3", language="python", name="python3")
    nbf.write(nb, S / "resumen_2.11.ipynb")
    print("escrito", S / "resumen_2.11.ipynb", len(C), "celdas")
