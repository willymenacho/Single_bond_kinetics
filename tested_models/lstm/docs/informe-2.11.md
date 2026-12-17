# Informe completo del reto 2.11: datos, exploración y plan de equipo

Fecha del análisis: 14 de diciembre de 2026.
Reto: 2.11, "Cinética de un solo enlace desde difusión de partículas".
Organizador: Horacio Andrés Vargas Guzman, del Instituto de Ciencia de Materiales de Barcelona (ICMAB).
Datos: registro de Zenodo 24957323 (compartido con el reto 1.26), archivo Phage_tracking_kinetics_hackaton.zip, licencia CC-BY 4.0.

Este informe describe qué contiene el dataset, qué encontramos al explorarlo y experimentarlo, qué trampas contiene, qué se podría entregar para destacar, y cómo repartir el trabajo entre 5 personas. Las siglas se explican entre paréntesis la primera vez. Los valores exactos de cada medición están en las salidas guardadas en el folder de datos.

## 1. El reto en lenguaje llano

Bacteriófagos (virus que infectan bacterias) como P22 y 9NA se adhieren a una bicapa lipídica soportada que lleva LPS (lipopolisacárido, molécula de la membrana externa bacteriana). El fago se agarra con sus 6 tailspikes (proyecciones de la cola) triméricos; cada cola puede formar varios enlaces. La partícula sostiene k enlaces a la vez, de 0 hasta N, su multivalencia máxima (N = 6 cuenta un sitio por tailspike; N = 18 cuenta las 3 bolsas de unión por tailspike trimérico).

Mientras está adherida, la partícula difunde lateralmente arrastrando las moléculas de LPS a las que está unida. Cuantos más enlaces, más lenta difunde. Con el tiempo, la partícula puede ganar un enlace, perderlo, o "cortar" (diguir) el LPS que sostiene. Un fago que llega a k = 0 se desprende y su trayectoria termina. Fagos nuevos aterrizan durante toda la grabación.

El dataset es una simulación con parámetros conocidos por el organizador pero ocultos para el equipo. Hay 2 tareas por video:

1. Bonds: dar el número de enlaces que la partícula sostiene en cada posición de cada trayectoria (de 1 a N).
2. Kinetics: estimar los parámetros del video: kon (tasa de formación de enlace por sitio libre, 1/s), koff (tasa de pérdida sin corte, 1/s por enlace), kdig (tasa de corte del LPS unido, 1/s por enlace, puede ser 0) y D_anchor (difusión con un enlace, µm²/s).

Cada partícula dibuja sus propias tasas alrededor de los valores del video (±20%); la respuesta correcta es el valor del video.

## 2. Qué se descargó y verificó

Se bajó el archivo Phage_tracking_kinetics_hackaton.zip desde Zenodo (636623776 bytes, tamaño exacto verificado), se comprobó la integridad sin errores y se extrajo. El dataset trae una estructura de competencia con puntuación, distinta del reto 1.26:

- conditions.csv: las 15 condiciones experimentales conocidas (tipo de partícula, multivalencia máxima, concentraciones relativas, tiempo de frame, duración, tamaño de campo, nivel de ruido).
- data/: la mayor parte de los datos, 75 videos agrupados por condición (movies.csv da el condition_id de cada video).
- test/: videos de prueba mezclados, sin condition_id; movies.csv dice qué se conoce de cada video.
- examples_bonds/: trayectorias con el número de enlaces en cada posición (columna bonds), sin parámetros cinéticos. 3 videos.
- examples_kinetics/: trayectorias con los parámetros cinéticos de cada video (kinetics.csv), sin bonds. 3 videos.
- score.py: el script oficial de puntuación.
- submission_template_data.csv y submission_template_test.csv: plantillas de envío.

Los datos viven en la carpeta local "data" del repo, excluida de git por tamaño.

## 3. La puntuación (score.py), clave para estrategia

Hay 2 métricas oficiales:

- params: por video, error absoluto medio en log10 para kon, koff, kdig y D_anchor (con un piso EPS para poder puntuar valores verdaderos de 0), y para n_binders la fracción de videos exactos. Los videos ausentes del envío cuentan como no respondidos.
- bonds: por video, fracción de posiciones exactamente correctas y error absoluto medio. Las posiciones no respondidas cuentan como incorrectas.

Implicación estratégica: hay que responder todos los videos y todas las posiciones; un envío parcial se penaliza. Y la métrica en log10 premia no equivocarse de orden de magnitud.

Nota: score.py incluye n_binders como objetivo exacto, pero las plantillas de envío solo piden kon, koff, kdig y D_anchor. Si n_binders aparece en las respuestas del organizador, habría que añadirlo; es una pregunta para el organizador.

## 4. Glosario mínimo para leer el resto

- Bacteriófago: virus que infecta bacterias. Aquí P22 y 9NA.
- Tailspike: proyección de la cola del fago que se une y corta cadenas de LPS. El fago lleva 6, triméricas.
- LPS (lipopolisacárido): molécula de la membrana externa de bacterias gram negativas; el sustrato al que se une el fago.
- O-antígeno: cadena rica en glicanos del LPS que el fago atraviesa y corta.
- Bicapa lipídica soportada: lámina artificial de lípidos sobre una superficie plana, donde se reconstituye el LPS.
- Multivalencia (N): número máximo de enlaces que una partícula puede sostener a la vez.
- Enlace (bond): unión entre una cola del fago y una molécula de LPS. k = número de enlaces actuales.
- kon: tasa de formación de enlace por sitio libre al inicio (c = 1), en 1/s.
- koff: tasa de pérdida de enlace sin corte (disociación), en 1/s por enlace.
- kdig: tasa de corte enzimático del LPS unido, en 1/s por enlace; el enlace se pierde y ese LPS se consume.
- D_anchor: coeficiente de difusión (µm²/s) de la partícula con un solo enlace.
- MSD (desplazamiento cuadrático medio): promedio del cuadrado de la distancia recorrida en un intervalo; su pendiente da la difusión.
- Ruido de localización: error de posición de cada detección; mayor en condiciones marcadas noise = high.
- label_fraction: fracción de partículas etiquetadas; las trayectorias visibles son un subconjunto aleatorio.
- Condition_id: identificador de la condición experimental (C01 a C15).
- HMM (modelo oculto de Markov): modelo estadístico con estados no observables y transiciones entre ellos; útil para inferir k a lo largo del tiempo.
- Error log10: |log10(predicho/verdadero)|; métrica de la puntuación de params.

## 5. Estructura de los datos e inventario

Identificadores: cada trayectoria tiene movie_id, track_id, frame, t_s, x_um, y_um (y bonds en los ejemplos de bonds). Las posiciones en µm, tiempos en s.

Inventario verificado:

- 15 condiciones (C01 a C15). Varían partícula (9NA o P22), multivalencia máxima (6 o 18), concentraciones relativas de partícula y LPS, tiempo de frame (0.2, 1.0 o 5.0 s), y ruido (standard o high).
- 75 videos de data (5 por condición), 37532 trayectorias en total.
- 75 videos de test, sin condition_id; sus dt_s son 0.2, 1.0 y 5.0.
- label_fraction: mínimo 0.02, mediana ~0.42-0.45, máximo 1.0.
- Campo de 100 µm, videos de 3600 s.

Condiciones con la misma configuración conocida pueden diferir en lo desconocido (por ejemplo C04, C05, C07, C09, C10, C11, C12 comparten 9NA, N=6, dt=1.0, ruido standard salvo C05 que es high). Por eso no basta copiar parámetros de una condición a otra: hay que ajustar por video.

## 6. El modelo generador (lo que describe el README)

Para cada partícula con k enlaces, por segundo:

- ganancia: kon (N - k) c
- pérdida: koff k
- digestión: kdig k (el enlace se pierde y ese LPS se consume)

c es la concentración de LPS relativa al inicio del video; cae a medida que las partículas digieren LPS. Una partícula que llega a k = 0 se va y su trayectoria termina. Fagos nuevos aterrizan durante todo el video, a razón proporcional a la concentración de partícula y a la de LPS. Cuantos más enlaces, más lenta la difusión: con un enlace la partícula se mueve con la movilidad de un ancla de LPS (D_anchor); varios enlaces la frenan más. Las posiciones llevan ruido de localización (mayor en noise = high) y la partícula oscila ("wobble") alrededor de sus anclas.

![Modelo del reto 2.11](../figures/2.11/modelo_2.11.svg)
*Figura 1. Esquema del modelo: el fago se une a la bicapa con LPS vía tailspikes; k enlaces, ganancia (kon), pérdida (koff) y corte (kdig).*

La dinámica del número de enlaces k (con N = 6 como ejemplo):

```mermaid
stateDiagram-v2
    state "k=1" as K1
    state "k=2" as K2
    state "k=3" as K3
    state "k=4" as K4
    state "k=5" as K5
    state "k=6" as K6
    [*] --> K1 : aterrizaje con 1 enlace
    K1 --> K2 : ganancia kon*(N-1)*c
    K2 --> K3 : ganancia kon*(N-2)*c
    K3 --> K4 : ganancia kon*(N-3)*c
    K4 --> K5 : ganancia kon*(N-4)*c
    K5 --> K6 : ganancia kon*(N-5)*c
    K2 --> K1 : perdida (koff+kdig)*k
    K3 --> K2 : perdida (koff+kdig)*k
    K4 --> K3 : perdida (koff+kdig)*k
    K5 --> K4 : perdida (koff+kdig)*k
    K6 --> K5 : perdida (koff+kdig)*k
    K1 --> [*] : k=0 se desprende
```

## 7. Qué encontramos explorando y experimentando

### 7.1 La movilidad depende del número de enlaces (la señal principal)

Calculamos la difusión local (MSD con rezagos 1 a 7 frames) en los 3 videos de examples_bonds y la agrupamos por número de enlaces. La difusión baja de forma monótona con k. En los 3 videos: k=1 da ~0.27-0.35 µm²/s y k=6 da ~0.06-0.08 µm²/s. Un ajuste de la forma D(k) = A · k^(-alpha) sobre las medianas globales da A = 0.312 µm²/s y alpha = 0.822. Es decir, la difusión cae aproximadamente como k elevado a -0.82, no como 1/k exacto.

Importante: el nivel de k=1 varía entre videos (0.267, 0.268, 0.354), y los D_anchor verdaderos de los videos de kinetics (0.668, 0.608, 0.401) son más altos. Esto confirma que D_anchor es específico de cada video y que un mapeo global único no basta.

![Curva D(k)](../figures/2.11/Dk_curve.png)
*Figura 2. La difusión local baja con el número de enlaces; la línea roja es el ajuste D(k) = 0.31·k^-0.82.*

### 7.2 Las trayectorias empiezan en k=1 y la mayoría termina en k=1

En los 3 videos de bonds, casi todas las trayectorias empiezan con 1 enlace (aterrizaje con un enlace) y la mayoría termina con 1 enlace (luego se desprende al llegar a 0). Algunas terminan con k más alto porque el video acaba antes de que se desprendan. Esto da una estructura clara para modelar: inicio en k=1, salida en k=0.

![Trayectoria con bonds](../figures/2.11/track_bonds_ejemplo.png)
*Figura 3. Trayectoria de ejemplo coloreada por número de enlaces: los tramos lentos son más enlaces, los rápidos menos.*

### 7.3 Las tasas de evento son consistentes con el modelo de tasas

Contamos ganancias y pérdidas de enlace entre posiciones consecutivas. Para 8PXAOX (condición C09, kon verdadero 0.0169): la ganancia observada es ~0.044 por frame; la predicción del modelo kon · promedio(N - k) · c da ~0.046. Para BWPU3Z (C12, kon 0.0065): observado ~0.013, predicho ~0.012. El modelo generador reproduce las tasas de cambio de enlaces, lo que valida usar las ecuaciones del README como prior estructural.

![Tasas de evento](../figures/2.11/evento_tasas.png)
*Figura 4. Tasas de ganancia observadas contra la predicción del modelo kon·(N−k)·c por video.*

### 7.4 El ruido infla la difusión de rezago corto

Comparamos un video de ruido high (C05, 3TWR9A) con uno standard (C04, HD3IF3): el MSD de rezago 1 es 0.981 µm² contra 0.884 µm². El ruido de localización suma al desplazamiento aparente en rezagos cortos. Implicación: usar rezagos más largos o un término de ruido explícito, o las difusión estimadas se sesgan hacia arriba, sobre todo en condiciones ruidosas.

![Ruido y MSD](../figures/2.11/ruido_msd.png)
*Figura 5. El MSD de rezago corto es más alto en la condición ruidosa (high) que en la standard.*

### 7.5 El clasificador de bonds por movilidad es ruidoso (resultado negativo clave)

Como línea base, mapeamos la difusión suavizada de cada posición a k usando la forma D(k) aprendida, con un filtro mediano. Contra la verdad de examples_bonds, la fracción exacta es solo 0.20-0.24 y el error absoluto medio 1.3-1.5 enlaces. Es decir, la movilidad por posición es demasiado ruidosa para clasificar k de forma fiable con umbral simple. Esto es la lección central: el reto no se gana con clasificadores heurísticos, sino con un modelo que use la estructura temporal (tasas de ganancia/pérdida como prior, tipo HMM) y el ruido explícito.

![Ocupación de bonds](../figures/2.11/bonds_ocupacion.png)
*Figura 6. Ocupación de bonds en los movies de ejemplo: k=1 domina, k=6 es raro.*

![Bonds predicho vs verdadero](../figures/2.11/bonds_pred_vs_true.png)
*Figura 7. El clasificador por movilidad se desvía de la diagonal (exactitud 0.22): la movilidad por posición es demasiado ruidosa.*

### 7.6 La estimación cinética por momentos funciona parcialmente

Con el mismo pipeline, estimamos kon, koff+kdig y D_anchor en los 3 videos de examples_kinetics y comparamos con la verdad:

- kon: errores log10 de 0.14 (C09), 0.67 (C12), 0.63 (C06).
- koff+kdig: errores log10 de 0.12, 0.79, 0.27.
- D_anchor: subestimado sistemáticamente (estimado 0.31-0.35 contra verdadero 0.40-0.67), errores log10 0.11-0.28.

El sesgo de D_anchor viene de que el mapeo global A=0.312 no captura el D_anchor específico de cada video, y de que el clasificador ruidoso sesga los posiciones "k=1" hacia la baja. La lección: hay que estimar A y D_anchor por video, no heredarlos.

![Cinética predicha vs verdadera](../figures/2.11/kinetics_pred_vs_true.png)
*Figura 8. La estimación baseline contra la verdad en escala log: kon y D_anchor se desvían de la diagonal, con errores log10 de 0.1 a 0.8.*

### 7.7 koff y kdig no se separan solo con el movimiento

Tanto la disociación (koff) como el corte (kdig) pierden un enlace; desde la trayectoria solo se ve la pérdida total (koff + kdig) · k. Para separarlos hace falta una señal adicional: el consumo de LPS. La digestión reduce c, y c afecta a la tasa de aterrizaje (proporcional a concentración de partícula y de LPS) y a la dinámica de ocupación. Esta es la parte más difícil y más diferenciadora del reto.

## 8. Trampas conocidas

1. El test no trae condition_id: hay que inferir el tipo de partícula (9NA o P22), la multivalencia máxima N (6 o 18) y el ruido de cada video de test. El dt_s sí se da en test/movies.csv.
2. Condiciones con la misma configuración conocida pueden diferir en lo desconocido: ajustar por video, no copiar.
3. El ruido de localización infla la difusión de rezago corto; mayor en noise = high.
4. El wobble alrededor de las anclas hace que la difusión aparente dependa del rezago usado.
5. label_fraction < 1: las trayectorias visibles son un subconjunto aleatorio; las tasas por video deben interpretarse con cuidado.
6. Las trayectorias están censuradas por inicio y fin del video.
7. koff y kdig son identificables por separado solo con una señal de consumo de LPS.
8. La puntuación penaliza lo no respondido: enviar todo.
9. n_binders aparece en score.py pero no en las plantillas: confirmar con el organizador.

## 9. Qué entregar y qué puede destacar

Entrega esperada por el formato de la competencia: un folder submission/ con params_data.csv, params_test.csv y un archivo bonds/<movie_id>.csv por video (track_id, frame, bonds). El kit trae score.py para autoevaluar.

Método propuesto y flujo hacia la puntuación:

```mermaid
graph TD
    A[Datos data y test] --> B[D_local por posicion]
    B --> C[HMM con ecuaciones del README]
    C --> D[bonds por posicion]
    C --> E[kon koff kdig D_anchor por video]
    E --> F[Separar koff/kdig con consumo de LPS]
    D --> G[submission bonds]
    F --> H[submission params]
    G --> I[score.py]
    H --> I
```

Ideas concretas, ordenadas por relación esfuerzo impact:

1. Ajuste del modelo generador, no umbral heurístico. Nuestros experimentos muestran que clasificar k por movilidad da ~20% exacto. La mejora viene de un HMM (o verosimilitud completa) que use las ecuaciones del README como prior: transición de k a k+1 con kon(N-k)c, de k a k-1 con (koff+kdig)k, y emisión ligada a la difusión D(k) con ruido explícito. Esto impone la estructura temporal que el umbral ignora.
2. Estimar A y D_anchor por video. El nivel de k=1 y el D_anchor varían entre videos; heredar un A global sesga. Ajustar la amplitud por video corrige el sesgo que medimos (0.31 estimado contra 0.40-0.67 verdadero).
3. Separar koff de kdig con la dinámica de LPS. Usar la caída de c (inferida del ritmo de aterrizaje y de la ocupación de enlaces) para repartir la pérdida total entre disociación y corte. Es la contribución más diferenciadora y la que el organizador pide explícitamente ("resolver eventos individuales de unión y pérdida de enlace, incluyendo disociación o corte").
4. Inferir partícula y N para el test. Agrupar los videos de test por su forma D(k), ocupación de enlaces y estadísticas de trayectoria para asignar 9NA o P22 y N=6 o N=18; el dt ya se da. Un video con enlaces predichos hasta 18 delata N=18.
5. Manejo explícito del ruido. Estimar el ruido de localización por video (del MSD de rezago corto) y corregirlo, o usar rezagos largos; evita el sesgo que medimos en C05.
6. Autoevaluación con score.py. Usar examples_bonds y examples_kinetics como validación interna y reportar la métrica oficial en el documento; demuestra rigor y alinea el trabajo con la puntuación real.
7. Envío completo. Responder los 75 videos de data y los 75 de test, y todas las posiciones; lo no respondido cuenta como incorrecto.

Descartado: clasificar k por umbral de movilidad como método principal (medimos ~20% exacto, insuficiente), y heredar parámetros entre condiciones con la misma configuración (falla por lo desconocido).

## 10. Plan de trabajo para 5 personas

Contexto: este reto es una competencia puntuada con test oculto, más estructurada que 1.26. Con 5 personas de nivel similar, la división por módulos con puntos de síntesis funciona mejor que por habilidad. Las referencias de hackatones (equipos de 3 a 6, base de código común, ciclos cortos, validación local, presentación clara) se aplican igual, pero aquí la validación local es literal: score.py sobre los ejemplos.

Roles (cada uno dueño de un módulo):

1. Persona 1, infraestructura y puntuación: cargador común de trayectorias (parquet por video), verificación de integridad, y un harness que ejecute score.py sobre examples_bonds y examples_kinetics para medir cualquier método. Es la base de todos y va primero.
2. Persona 2, inferencia de bonds: modelo HMM o verosimilitud completa con las ecuaciones del README como prior y emisión ligada a D(k) con ruido; produce el archivo bonds por video. Es el corazón del reto.
3. Persona 3, cinética y separación koff/kdig: estimación de kon, koff, kdig y D_anchor por video; ajuste de A y D_anchor por video; uso de la dinámica de LPS (caída de c) para separar disociación de corte.
4. Persona 4, test y robustez: inferir partícula y N para los videos de test; manejo del ruido; sensibilidad a rezagos, label_fraction y longitudes; asegurar que el método generaliza de data a test.
5. Persona 5, integración y entrega: formato del folder submission (params_data.csv, params_test.csv, bonds/), figuras finales, video de 2 a 3 minutos y documento de ~2 páginas, ensayo de presentación; puente con el organizador.

Cronograma de 3 días:

- Día 1, mañana: todos leen el README y score.py; la persona 1 deja el cargador y el harness de puntuación funcionando; el equipo escribe por escrito predicciones de qué descriptores separan k y qué parámetros son inferibles. La persona 2 empieza el HMM; la 3 prepara la estimación de tasas; la 4 explora la inferibilidad de partícula y N; la 5 arma el esqueleto del submission.
- Día 1, tarde: primera síntesis con las primeras métricas de score.py sobre los ejemplos; ajustar alcance.
- Día 2: cada persona ejecuta su módulo en paralelo; revisión por pares de cada figura antes de incluirla; segunda síntesis al mediodía. La persona 2 y la 3 iteran el HMM y la cinética hasta mejorar la métrica en los ejemplos; la persona 4 valida la generalización a test.
- Día 3, mañana: congelar el método; generar el submission completo (data y test); la persona 5 produce video y documento. Tarde: autoevaluación final con score.py, limpieza del repo, preguntas pendientes al organizador.

Reglas de coordinación: síntesis cortas mañana y tarde; una sola fuente de verdad para los datos (cargador de la persona 1); toda figura revisada por otra persona; predicción escrita antes de correr experimentos (método hands-on del equipo: predecir, correr, comparar); y métrica oficial score.py como brújula constante.

## 11. Preguntas para el organizador (Horacio Guzman, ICMAB)

1. ¿Se espera n_binders además de kon, koff, kdig y D_anchor? (score.py lo incluye, las plantillas no.)
2. ¿Hay alguna señal adicional para separar disociación de corte, o se espera inferirla del consumo de LPS?
3. ¿Cómo se asigna la puntuación entre params y bonds (pesos)?
4. ¿Los videos de test comparten condiciones con data o son todos nuevos?

## 12. Archivos del repo y regeneración de figuras

Estructura actual del repo. El dataset y las salidas de los scripts están excluidos de git (por tamaño o por regenerables); las figuras generadas también: quien clona el repo las regenera con los scripts.

- data/Phage_tracking_kinetics_hackaton.zip y data/Phage_tracking_kinetics_hackaton/public/: el dataset (conditions, data, test, examples_bonds, examples_kinetics, score.py y plantillas). Re-descargable del registro Zenodo 24957323.
- scripts/explore_211.py: primera exploración (inventario, D(k), ocupación de bonds, tasas de evento y ruido); solo imprime mediciones.
- scripts/pipeline_211.py: pipeline baseline (clasificación de bonds por movilidad y estimación cinética, validadas contra los examples); solo imprime mediciones.
- scripts/figs_211.py: figuras matplotlib de este informe (figuras 2 a 8), escritas en figures/2.11/.
- scripts/explore2_211.py: segunda exploración (reconstrucción visual de movies, dinámica temporal, estadísticas por condición y test); genera las figuras movie_* de la sección 13 y outputs/explore2_per_condition.csv.
- figures/2.11/: las figuras de este informe. Git ignora las generadas (PNG y GIF); la única excepción trackeada es modelo_2.11.svg (figura 1, dibujo a mano que ningún script genera).
- outputs/: registros y CSV de los scripts (explore_211_output.txt, pipeline_211_output.txt, explore2_211_output.txt, explore2_211_warnings.txt, explore2_per_condition.csv, download.log e integrity.log). Las mediciones citadas en este informe están completas en esos logs.

Para regenerar las figuras desde un clon nuevo:

1. uv sync (crea el entorno con matplotlib, numpy, pandas y pyarrow).
2. Descargar y extraer el dataset en data/ (Phage_tracking_kinetics_hackaton.zip del registro Zenodo 24957323).
3. uv run python scripts/figs_211.py, para las figuras 2 a 8.
4. uv run python scripts/explore2_211.py, para las figuras de movies de la sección 13.

## 13. Los "videos": no hay archivos de video, y como ver los movies

Hallazgo verificado de tres formas independientes (glob local de extensiones de video, log de integridad del zip y API de Zenodo del registro 24957323): el dataset NO contiene archivos de video (mp4, avi, mov, tif). Los "movies" del reto son grabaciones simuladas guardadas como trayectorias de particulas en parquet (movie_id, track_id, frame, t_s, x_um, y_um, y la columna bonds solo en los ejemplos de bonds). Para "ver" un movie hay que reconstruirlo desde las trayectorias; eso es lo que hace explore2_211.py.

Reconstruccion visual (figuras en figures/2.11/):

- movie_<id>.gif: animacion del movie (particulas apareciendo, moviendose y desapareciendo), coloreadas por bonds (k) en los ejemplos de bonds y por track_id en los de data. 4 GIFs: 8PXAOX, BWPU3Z, 9HV39E (bonds) y 3TWR9A (data, ruido alto).
- movie_snapshots_<id>.png: el movie como 7 imagenes del campo 100x100 um en 7 tiempos reales, coloreadas por bonds (k) o por track_id.
- movie_spaghetti_<id>.png: todas las trayectorias superpuestas en el campo.

Que se ve al reconstruir los movies:

- La poblacion no crece sin limite: el numero de particulas vivas sube desde ~1 hasta ~110-140 y se estabiliza (cuasi-estado estacionario). Aterrizajes y salidas ocurren durante todo el movie.
- Al final del movie hay un pico de "salidas" que es censuracion: las trayectorias que aun viven al acabar el video se cortan, asi que su ultimo frame se acumula al final. No son desprendimientos reales.
- La ocupacion de bonds alcanza una distribucion cuasi-estacionaria y se mantiene casi constante en el tiempo. Para 8PXAOX (N=6): k=3 y k=4 dominan ~55% de las posiciones, k=1 ~10-15%, k=6 ~5%.
- Las duraciones de track varian mucho entre movies (mediana 323 a 1759 frames), reflejo de koff+kdig y de las tasas de aterrizaje y salida.

Estadisticas por condicion (1 movie representativo por condicion, explore2_per_condition.csv):

- El MSD va de 0.10 a 0.34 um2/s y varia con la particula (P22 vs 9NA), la multivalencia (6 vs 18), el ruido y el dt.
- P22 tiende a mas tracks y vida media mas corta que 9NA en condiciones comparables (C02: 914 tracks, vida 216; C14: 222 tracks, vida 104).
- C15 (9NA, particula x6, LPS x0.167) da el MSD mas alto (0.34 um2/s) y la vida mas corta (64 frames): menos LPS por particula, mas movilidad y desprendimiento rapido.

Test: 75 movies sin condition_id, particle, N ni noise; solo movie_id, dt_s, n_frames, label_fraction y n_tracks. El dt_s del test es 1.0 en 65 movies, 5.0 en 5 y 0.2 en 5. Hay que inferir la particula, la multivalencia N y el ruido de cada movie de test (el dt si se da).