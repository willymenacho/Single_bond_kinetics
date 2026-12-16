# AGENTS.md — guía del repo Single_bond_kinetics

Repo de trabajo del **reto 2.11** (Machine Learning for Microscopy Hackathon 3, 15-17 dic 2026, UMSS Cochabamba): cinética de un solo enlace fago-LPS a partir de la difusión de partículas. Organizador: Horacio Andrés Vargas Guzman (ICMAB). El enunciado completo está en `README.md` (oficial, inglés) y `docs/reto-2.11.md` (español).

## Propósito

Inferir, a partir de trayectorias de bacteriófagos (P22 / 9NA) sobre una bicapa lipídica soportada con LPS:

1. **Bonds:** el número de enlaces fago-LPS en cada posición de cada track (1 a N; N = 6 o 18 según la multivalencia).
2. **Kinetics:** los parámetros cinéticos del movie: `kon`, `koff`, `kdig`, `D_anchor`.

## Estructura

| Ruta | Contenido |
|---|---|
| `docs/` | markdown: `reto-2.11.md` (problema) e `informe-2.11.md` (datos, exploración, plan de equipo) |
| `src/` | código definitivo: contratos, harness con `score.py` y entrega (`uv run python -m src evaluate`); plan en `docs/backlogs/solucion/backlog.md` |
| `scripts/` | código de exploración y análisis (`explore_211.py`, `explore2_211.py`, `pipeline_211.py`) |
| `data/` | dataset descargado (gitignored; re-descargable de Zenodo 24957323) |
| `outputs/` | salidas regenerables de los scripts (gitignored) |
| `figures/2.11/` | figuras referenciadas por `docs/informe-2.11.md` |

## Entorno y ejecución

- Gestor: **uv**. `uv sync` crea `.venv` e instala dependencias (Python >= 3.13).
- Correr un script: `uv run python scripts/<script>.py`.
- Los scripts leen de `data/Phage_tracking_kinetics_hackaton/public/` y escriben figuras en `figures/2.11/` y CSV en `outputs/`.

## Calidad de código

- **ruff** (formato + lint): `uv run ruff format scripts/` y `uv run ruff check scripts/`. Config en `pyproject.toml` (py313, line-length 88, comillas dobles).
- **ty** (tipado): `uv run ty check`. Config en `pyproject.toml` (mismas reglas que el repo raíz).

## Datos

- El dataset NO se sube al git (`data/` está en `.gitignore`). Si falta, re-descargar del registro Zenodo 24957323 (`Phage_tracking_kinetics_hackaton.zip`, licencia CC-BY 4.0) y extraer en `data/`.
- Layout esperado: `data/Phage_tracking_kinetics_hackaton/public/` con `conditions.csv`, `data/`, `test/`, `examples_bonds/`, `examples_kinetics/`, `score.py` y las plantillas de submission.
- Los "movies" son trayectorias en parquet (`movie_id, track_id, frame, t_s, x_um, y_um`; la columna `bonds` solo existe en `examples_bonds`). No hay archivos de video.
- El dataset es compartido con el reto 1.26 (mismo registro Zenodo).

## Convenciones

- Comentarios y docs en español.
- Estilo de reporte: números como dígitos, sin guiones largos (em/en dashes).
- No commitear `data/` ni `outputs/` (son re-descargables / regenerables).
- El registro de aprendizaje y el glosario viven en el repo raíz (`notes/progreso/`, `notes/glosario.md`), no aquí.

## Interacción (agente tutor)

- Preguntas con opciones (opción múltiple / elección entre alternativas): usar la herramienta `question` de OpenCode.
- Preguntas abiertas socráticas (sin alternativas discretas): redactar en el mensaje normal.
- Este repo es donde se escribe código; el repo raíz (`microscopy-hackaton`) conserva las notas de estudio del tutor.