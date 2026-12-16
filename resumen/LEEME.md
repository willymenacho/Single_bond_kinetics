# Para revisar — equipo del reto 2.11

Esta carpeta es el resumen completo del trabajo, pensado para que lo leáis antes de enviarlo.
Nada de aquí hace falta para que el código funcione: es la parte que ve el jurado.

| archivo | qué es |
|---|---|
| **`resumen_2.11.ipynb`** | el trabajo entero: 10 figuras, el vídeo de una partícula y el hilo de principio a fin. **Empezad por aquí.** |
| `RESUMEN.md` | las 2 páginas en inglés que pide la organización, listas para pasar a Google Docs |
| `GUION_VIDEO.md` | guion del vídeo de 2 minutos, con qué decir y qué mostrar en cada tramo |
| `datos/` | las tablas que dibuja el notebook, sacadas de los datos reales |
| `scripts/` | los scripts que generan esas tablas, por si queréis rehacer alguna cifra |

## Cómo abrirlo

El notebook **ya está ejecutado**: se puede leer en GitHub sin instalar nada, con las figuras
dentro. Si lo queréis correr, hace falta `numpy`, `pandas` y `matplotlib`, y nada más: lee las
tablas de `datos/`, así que **no necesitáis los 600 MB del dataset**.

```bash
cd resumen && jupyter lab resumen_2.11.ipynb
```

## En qué me gustaría que os fijéis

1. **¿Se entiende sin saber del tema?** La sección 1 y la figura de la trayectoria (sección 6)
   son las que tienen que convencer en los primeros 30 segundos.
2. **El 55 % de acierto.** Suena bajo hasta que se ve contra el techo del problema (58,9 %).
   ¿Queda claro el argumento o hay que explicarlo mejor?
3. **La sección 4, «¿qué se entrena aquí?»**. Es la duda que va a tener cualquiera que lo lea:
   el HMM se ajusta película a película sin ver las respuestas, y el único modelo entrenado de
   forma clásica es el clasificador de condiciones.
4. **La sección 7, lo que no pudimos resolver.** Contamos dos intentos fallidos a propósito.
   Si creéis que resta en vez de sumar, decidlo.
5. **Los nombres del equipo**: mandádmelos y los añado a `RESUMEN.md`.

## Lo que falta para entregar

- [ ] Nombres del equipo
- [ ] Grabar el vídeo (guion en `GUION_VIDEO.md`)
- [ ] Pasar `RESUMEN.md` a Google Docs, con enlace de lectura para cualquiera
- [ ] Enviar el formulario: https://tally.so/r/rD64k2 — **uno por equipo y por reto**

Plazo: **17 de diciembre, 23:59 EST** (00:59 del viernes 18 en Bolivia).
