# Guion del vídeo — reto 2.11 (unos 2 minutos)

**Formato:** grabación de pantalla del notebook `resumen_2.11.ipynb`, desplazándose por él
mientras hablas. No hacen falta diapositivas. Si prefieres aparecer, basta una esquina pequeña.

**Duración objetivo:** 2:00. El texto son ~310 palabras, a ritmo normal.
**Consejo:** graba el audio de un tirón; si te trabas, repite la frase entera y luego cortas.

---

### 0:00 – 0:20 · El problema
**En pantalla:** el vídeo de la partícula, al principio del notebook. Déjalo correr.

> Un bacteriófago se pega a una membrana con sus colas y difunde mientras está unido. Cuantos
> más enlaces sostiene, más despacio se mueve. Eso es todo lo que vemos: una posición por
> fotograma.
>
> El reto pide deducir cuántos enlaces sostiene la partícula en cada instante, y cuatro
> constantes cinéticas, para ciento cincuenta películas.

---

### 0:20 – 0:45 · Lo que dicen los datos
**En pantalla:** la figura de la escalera, las dos curvas normalizadas.

> No supusimos el modelo: lo medimos. Contando cuántas veces la partícula gana y pierde
> enlaces, y dividiendo por los sitios libres y por los enlaces que tiene, las dos curvas
> salen planas. Eso confirma un proceso de nacimiento y muerte, y da el número máximo de
> enlaces con una regresión, sin ajustar nada.

---

### 0:45 – 1:10 · El modelo
**En pantalla:** el esquema del HMM y la tabla de decisiones.

> Con eso construimos un modelo oculto de Markov por película. Tres detalles cambiaron el
> resultado de verdad: usar la exponencial de la matriz, porque sí hay saltos de dos enlaces
> entre fotogramas; tratar los huecos como lo que son, porque al ochenta y siete por ciento de
> las trayectorias le faltan fotogramas; y dar a cada partícula su propia escala de difusión,
> porque el enunciado dice que cada una sortea sus tasas.
>
> El ajuste nunca mira la respuesta.

---

### 1:10 – 1:40 · El resultado y el techo
**En pantalla:** la figura de barras con los métodos y la línea del techo.

> Acertamos el número exacto de enlaces el cincuenta y cinco por ciento de las veces. Suena
> bajo, así que medimos con qué compararlo. Al azar es diecisiete por ciento, porque hay seis
> respuestas posibles. Una regla sencilla por difusión llega al cuarenta y uno.
>
> Y lo importante: simulamos películas con nuestro propio modelo, donde la verdad se conoce y
> el modelo es exacto, y el máximo alcanzable fue cincuenta y siete y medio. Estamos a dos
> puntos y medio del techo. Lo que falta no está en los datos.

---

### 1:40 – 2:00 · Lo que no se puede, y cierre
**En pantalla:** la figura de los aterrizajes.

> Hay una pregunta que estos datos no responden: separar el enlace que se suelta del que la
> cola corta. Hacen lo mismo en una trayectoria. Buscamos la huella de la digestión y la
> encontramos: con seis veces más fagos, al final aterrizan un cuarenta por ciento menos de
> partículas, porque se gasta el LPS. Pero los dos intentos de convertir eso en una medida por
> película fallaron, y lo contamos en vez de disimularlo.
>
> El modelo llega al límite del problema, y sabemos exactamente dónde está ese límite.

---

## Cómo grabarlo

1. Abre el notebook ya ejecutado, con las figuras visibles, y pon el navegador a pantalla completa.
2. Graba con OBS, o en GNOME con `Ctrl + Alt + Shift + R` (se guarda en Vídeos).
3. Ve desplazándote despacio: cada figura debe quedar quieta mientras hablas de ella.
4. Súbelo a YouTube como «no listado», o a Google Drive con enlace de lectura para cualquiera.

## Lo que pide el formulario

Formulario: https://tally.so/r/rD64k2 · uno por equipo y por reto

- Enlace del vídeo
- Enlace del resumen (`RESUMEN.md` pasado a Google Docs)
- Enlace del código: https://github.com/willymenacho/Single_bond_kinetics
- Nombres del equipo
