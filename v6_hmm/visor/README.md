# Visor interactivo de la v6

`visor_v6.html` es un único archivo, sin dependencias ni conexión: ábrelo con doble clic en el
navegador. Trae incrustada una demo (8PXAOX, 160 de sus 529 trazas, con enlaces verdaderos).

Muestra, con el mejor ajuste del equipo (enlaces del ajuste v6 con rejilla fina de D; constantes del
ajuste v6 `--het`):

- **Campo de visión animado**: cada partícula coloreada por su número de enlaces (v6 o verdad) o por
  el error v6 − verdad, con estela. Reproducir/pausar, velocidad, línea de tiempo, zoom (rueda),
  mover (arrastrar), clic para seleccionar una traza.
- **Ajuste de la película**: kon, koff + kdig, koff, kdig, D_anchor, LPS restante al final, modelo
  que elige BIC y acierto frente a la verdad cuando existe.
- **Traza seleccionada**: enlaces en el tiempo (v6 frente a verdad) y la difusión aparente medida
  frente a la que predice el ajuste con esos enlaces.
- **Partículas por número de enlaces**, **LPS que queda c(t)** y **ley de difusión D(k)**: medida frente
  al ajuste `1/D = k/D_anchor + c` y a la ley del enunciado `D_anchor/k`.

Todas las gráficas siguen la animación (línea del tiempo actual); con un clic saltan a ese momento.
Cada una tiene su tabla en «Ver tabla». Hay tema claro y oscuro.

## Cargar datos

Botón «Elegir archivos» o arrastrar y soltar:

| archivo | qué hace |
|---|---|
| `.json` de `exportar_visor.py` | película completa con el ajuste v6 |
| `.csv` con `track_id, frame, x_um, y_um` (opcional `bonds`, `bonds_true`, `t_s`, `movie_id`) | película nueva |
| `.csv` con `track_id, frame, bonds` (un archivo de `bonds/` de una entrega) | lo compara con la película activa: «Verdad» pasa a mostrar la referencia anterior y «Error» la diferencia |
| `.csv` con `movie_id, kon, koff, kdig, D_anchor` (`params_*.csv`) | añade las constantes a las películas cargadas |

Los archivos se leen en el navegador; no se envían a ningún sitio.

## Generar más películas

```bash
export P1_DATOS=/ruta/public
python3 -I v6_hmm/visor/exportar_visor.py --v6 salidas/v6 --v6het salidas/v6_het \
    --peliculas 8PXAOX OJQYV0 I7XNRZ --max-trazas 400 \
    --html v6_hmm/visor/visor_v6.html --demo 8PXAOX       # reescribe también el visor con la demo
```

Los JSON quedan en `datos/` (6–20 MB cada uno con 400 trazas; no se suben a git).
