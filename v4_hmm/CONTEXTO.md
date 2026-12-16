# v4: NPE para separar koff y kdig — contexto y cómo ejecutarlo en una máquina grande

Escrito el 16 dic 2026. El hackathon cierra el 17 dic. Este documento es para quien continúe el trabajo
con más núcleos. No hace falta haber visto la conversación anterior.

## 1. Qué problema se resuelve

El reto (reto 2.11, ver `README.md` de la raíz) pide por película cuatro constantes: `kon`, `koff`, `kdig`
(1/s) y `D_anchor` (µm²/s). La puntuación es el error medio |log10| con un suelo EPS (1e-4 en tasas).

Estado con el motor v2 (`v2_hmm/`):

| constante | error | |
|---|---|---|
| kon, D_anchor, suma koff + kdig | 0,024 / 0,018 / 0,029 | bien medidas |
| koff / kdig (evaluación estricta) | **0,29 / 0,55** | el problema |

**Por qué koff y kdig no se separan:** en una trayectoria los dos hacen lo mismo (soltar un enlace a ritmo
`·k`), así que el HMM solo mide la suma. La única diferencia es colectiva: cada digestión gasta un LPS, la
concentración relativa `c(t)` baja, y con ella baja la tasa de ganar enlaces `kon·c(t)`. En condiciones de
referencia `c` cae solo un 7–14 % en la hora, una señal pequeña.

El reparto actual (v1) es una regla fija: `kdig = 0` en las condiciones C04 y C12, y `kdig = 64 %` de la suma
en el resto. Sale de 2 películas con constantes conocidas.

## 2. Qué es la v4

**v4 = el HMM de v2 sin cambios + un NPE (SBI) que decide solo el reparto de la suma.** Los bonds, `kon`,
`D_anchor`, `n_binders` y la suma `koff + kdig` de la entrega v4 son los de v2. Solo cambia
`kdig = f · suma`, `koff = (1 − f) · suma`, con `f` salido del NPE.

Método (inferencia basada en simulación, SBI / NPE):

1. **Simular** miles de películas con verdad conocida (`simulador.py`): llegada de partículas, ganancia /
   pérdida / digestión de enlaces, agotamiento de LPS, variación de tasas por partícula, deriva de
   movilidad, huecos, ruido y `label_fraction`.
2. **Resumir** cada película, simulada o real, con el HMM de v2 (`resumen.py`): un EM corto (3 pasos) y un
   paso E que reparte los estadísticos en 6 ventanas de 10 min: subidas / (sitio libre·s)
   (= `kon·c`), bajadas / (enlace·s), movilidad relativa (control de deriva) y carga de enlaces.
3. **Entrenar** (`entrenar.py`): un clasificador de «kdig = 0» (gradient boosting calibrado) y un NPE de
   `sbi` (flujo NSF) de (log kon, log suma, logit f, log D) dado el resumen, solo con las que sí digieren.
4. **Aplicar** (`aplicar.py`): posterior de `f` en cada película real y decisión que minimiza la pérdida
   esperada de la métrica oficial (kdig = 0 si P(kdig = 0) > 0,5 o si compensa).

**Importante:** la rama `origin/pabloux/problem-2.11` **no** usa SBI. Separa koff / kdig con un perfil de
verosimilitud de `c(T)` + calibración de `L_ref` + jerarquía en rejillas (`docs/07-model-and-methods.md`,
§6–§9; `scripts/kdig_from_profiles.py`). Su tabla `results/tables/kdig_v3.csv`, si existe, es la **referencia a
batir**. Conviene comparar con ella (tarea T0) y, si es mejor, usar la suya o combinar.

## 3. Estado a las 14:25 del 16 dic

| pieza | estado |
|---|---|
| Entorno (`torch` 2.16 CPU, `sbi` 0.28 en `.venv` local) | hecho |
| `simulador.py` | hecho; coincide con SAUJ7P y FZKVZK en nº de trazas, duración, vivas al final y parámetros v2 |
| `resumen.py` + `correr.py reales` | hecho: las 156 películas reales en `salidas/npe/reales/` (~10 min en 5 procesos) |
| `correr.py sims` | **detenido a propósito con 321 simulaciones** (de las 6000 previstas) |
| `comprobar.py` | corrido con 265 simulaciones (ver §4) |
| `entrenar.py`, `aplicar.py` | **escritos pero nunca ejecutados**: es probable que fallen en el primer intento |
| resultados del NPE | **ninguno todavía** |

Pérdidas de tiempo conocidas: cada simulación tarda 20–80 s (domina el HMM de v2); en un portátil de 4 núcleos
salían ~570 por hora. Por eso se pasa a una máquina grande.

## 4. Lo que ya se sabe (control del simulador, `comprobar.py` con 265 simulaciones)

Fracción de películas reales (con condición conocida) fuera del rango 0,5 %–99,5 % de las simuladas de su
condición. Con una nube ideal saldría ~1 %.

- Bien (0–7 % fuera): `kon_c`, suma, `k_medio`, carga de enlaces, vivas al final, carga acumulada y
  **`l_agot` (el estadístico de agotamiento): 4 % fuera, z medio +0,27.**
- **Mal:** `sigma_D` (24 % fuera, z medio −1,0: las reales tienen más dispersión de D que el prior 0,13–0,21),
  `l_off` (21 %) y las tasas de la **primera ventana** (`baj0` 18 %, `sub0` 10 %).
- Misma señal vista en FZKVZK (kdig = 0): la primera ventana tiene un exceso de subidas (+0,085) que el
  simulador no produce. Probable causa: la película real no empieza con el campo vacío como supone el
  simulador (partículas ya presentes o régimen de arranque).
- Con c(T) ≈ 0,94 (SAUJ7P) la pendiente de `kon·c` por ventana es del tamaño de su ruido (±0,02).
  **Esperar poca mejora sobre la regla v1 en condiciones de referencia**; el NPE debería ayudar sobre todo en
  condiciones con agotamiento fuerte (C02, C08, C13, y C15) y en decidir kdig = 0 (C04, C12).

Con solo ~15 simulaciones por condición este diagnóstico es ruidoso: **repetir `comprobar.py` con ≥ 3000**.

## 5. Qué hacer, en orden

**A. Preparar** (5 min)
1. Entorno: `python3 -m venv`, instalar `numpy pandas scipy pyarrow scikit-learn` (suficiente para generar).
   Para entrenar: además `torch` (CPU basta) y `sbi`.
2. Datos del reto en `P1_DATOS` (carpeta `.../public` con `conditions.csv`, `data/`, `test/`, `examples_*`).
3. Entradas que lee `correr.py` además de los datos (ver `tabla_reales()`):
   - `v2_hmm/resultados/estimaciones_crudas_v2.csv` (en el repo);
   - `salidas/v1/clasificacion_test.csv` (ya está en la rama; si falta, copiar de `v1_hmm/resultados/`);
   - opcional: `salidas/v2/<conjunto>/params/<id>.json` (ajustes v2 con π, para arrancar mejor).
4. **Las entradas ya vienen en la rama `jhonatan`** (commit `9e03cfd`, en `origin/jhonatan`): no hay que enviar
   nada aparte. Con `git fetch && git checkout jhonatan` quedan en el repo:
   - `salidas/npe/reales/*.json`: las 156 películas reales ya resumidas (~10 min de cálculo);
   - `salidas/npe/sims/*.json`: 321 simulaciones (semillas desde 0, casi contiguas);
   - `salidas/v1/clasificacion_test.csv`, `salidas/v1/clasificacion_ejemplos.csv` y el enlace `salidas/v0`
     (ajustes v0 de los 6 ejemplos): lo que `correr.py` lee además de los datos;
   - `salidas/v2/` y `salidas/v3/` solo traen los 6 ejemplos, **no las 150 películas de data/ y test/**: el
     arranque de `correr.py reales` para esas usa `v2_hmm/resultados/estimaciones_crudas_v2.csv`.

   Las `reales` valen siempre (no dependen del simulador). Las 321 `sims` valen solo si no se cambia el simulador
   (paso B); si se cambia, **borrar `salidas/npe/sims/`** antes de generar. Las semillas son por índice, así que
   las nuevas no se duplican (`correr.py` salta las ya hechas). Si falta algo, regenerar las reales con
   `python3 -I v4_hmm/correr.py reales` (~10 min con 5 procesos).

   **Sobre git y `salidas/`:** `salidas/` está en el `.gitignore` (añadido después del commit `9e03cfd`). Lo que ya
   estaba subido sigue versionado, pero los archivos NUEVOS de `salidas/` (p. ej. miles de simulaciones) no se
   subirán con `git add -A`. Para devolver lo generado en la máquina grande, enviar un zip de `salidas/npe/sims/`
   (unos 4 KB por simulación: 20 000 pesan ~80 MB) o, si se prefiere git, `git add -f` de ese zip.

**B. Corregir el simulador ANTES de las simulaciones masivas** (es lo más valioso; 1–2 h)
Mirar la primera ventana y `sigma_D` / `off` en `simulador.py` y `correr.py::muestrear`:
- ensanchar `sigma_D` (prior hasta ~0,26) y `off` / ruido (`sig2`);
- el arranque: probar que parte de las partículas ya estén en el campo al inicio (con k distribuido), o que
  la tasa de aterrizaje sea mayor al comienzo;
- repetir `comprobar.py` hasta que `l_agot`, `pend_sub`, `sub0`, `baj0` y `sigma_D` queden con < 10 % fuera.
  Si una componente no se puede arreglar, añadirla a `entrenar.QUITAR` (se excluye de la entrada).

**C. Simulaciones masivas** (en la máquina grande)
```bash
export P1_DATOS=/ruta/a/Phage_tracking_kinetics_hackaton/public
python3 -I v4_hmm/correr.py sims --n 20000 --procs <núcleos>      # reanudable
```
Estimación: ~35 s por simulación y núcleo → con 64 núcleos, 3000 en ~30 min, 20 000 en ~3 h. Memoria ~0,3 GB
por proceso. Job de SLURM: `v4_hmm/mogon/v4.sbatch` (ajustar `<cuenta>`, `<particion>` y las rutas `v4/`, `mogon/`
al layout del clúster; es copia del de v2). Si se cambia el simulador (paso B), **borrar `salidas/npe/sims/`**
antes: las simulaciones viejas ya no valen.

**D. Entrenar y validar** (minutos)
```bash
python3 -I v4_hmm/comprobar.py     # reales dentro de la nube simulada
python3 -I v4_hmm/entrenar.py      # entrena y valida con el 12 % apartado
```
`entrenar.py` imprime: acierto de «kdig = 0», cobertura del intervalo 90 % de `f`, y el error |log10| de
koff y kdig del NPE frente a `f = 0,64` fijo y frente a la regla v1 con el cero siempre acertado; por grupo de
agotamiento y por condición. Guarda `v4_hmm/modelo/` y `validacion.json`.

**E. Aplicar y decidir**
```bash
python3 -I v4_hmm/aplicar.py --sin-entrega   # 3 ejemplos con verdad + tabla por condición
python3 -I v4_hmm/aplicar.py                 # escribe v4_hmm/resultados/{params_data,params_test}.csv
```
Los bonds de la entrega son los de `v2_hmm/resultados/bonds_*.zip`.

## 6. Regla para aceptar el reparto NPE

Usar el NPE solo si se cumplen las tres:
1. En simulaciones apartadas gana a la regla v1 en koff **y** kdig (y la cobertura del 90 % es ≈ 0,9).
2. En los 3 ejemplos con constantes no empeora el error actual (koff 0,29 / kdig 0,55 estricto) y da
   `kdig = 0` en FZKVZK.
3. Las 5 réplicas de cada condición de `data/` dan `f` coherentes; C04 y C12 salen con `kdig ≈ 0`.

Si no, **entregar v2 con el reparto de v1** (ya hecho en `v2_hmm/resultados/`). Es una salida válida.

## 7. Riesgos y puntos abiertos

1. **Fidelidad del simulador.** El NPE solo vale si las simulaciones se parecen a lo real (§4). No se sabe
   cómo simuló el organizador `c(t)` (global o local) ni `L_ref`; el prior usa 1·10⁵–5·10⁵ enlaces (la rama
   pabloux calibró 1,7–3,3·10⁵ con 2 películas).
2. **Validación optimista.** Solo hay 3 ejemplos reales con verdad, y 2 de ellos ayudaron a calibrar `L_ref`.
3. **`rel_lps_conc` en test es desconocido** (multiplica `kdig` por 6 o 1/6). `aplicar.py::rel_lps_test` usa
   una regla simple (6 si `kon_c` > 0,04; 1/6 si todo está marcado y hay > 600 trazas; si no, 1) que se
   comprueba contra `data/` al ejecutarse; revisar su acierto.
4. **kdig = 0:** en data/ lo tienen C04 y C12 según v1 (10 películas), en test 8. Es una apuesta.
5. Las preguntas pendientes para el organizador están en `notas/contexto_etapa1.md`, §7.

## 8. Archivos de esta carpeta

| archivo | qué hace |
|---|---|
| `simulador.py` | simula una película con agotamiento de LPS |
| `resumen.py` | resumen por película con el HMM de v2 (EM corto + paso E por ventanas) y vector de entrada |
| `correr.py` | `reales` / `sims`: calcula los resúmenes en paralelo; reanudable; `muestrear()` es el prior |
| `comprobar.py` | control: ¿las reales caen dentro de la nube simulada? |
| `entrenar.py` | clasificador de «kdig = 0» + NPE de `sbi`; valida en simulaciones apartadas |
| `aplicar.py` | aplica a las 156 películas, valida con los 3 ejemplos y escribe la entrega |
| `mogon/v4.sbatch` | job de SLURM para la generación |
| `CONTEXTO.md` | este documento |

Contexto de las etapas anteriores: `notas/contexto_etapa1.md` (v0–v2), `v3_hmm/README.md` (v3: emisión por
par; mejora de solo +0,1 puntos en bonds, no se usó), `notas/tareas_etapa2_npe.md` (lista de tareas).
Nada de `v0_hmm/`, `v1_hmm/` ni `v2_hmm/` se modificó (solo se añadieron `v1_hmm/diagnostico_bonds.py`,
`v2_hmm/diagnostico_v2.py` y `v2_hmm/prueba_submuestreo.py`). Todo lo descrito está en la rama `jhonatan`
(`origin/jhonatan`, commit `9e03cfd`), no en `main`. Este documento se corrigió después de ese commit: si
tu copia no tiene el paso A.4 nuevo, hacer `git pull` de la rama.
