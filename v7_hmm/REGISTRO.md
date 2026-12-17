# Registro de experimentos de la v7

Cada fila cambia una sola cosa frente a su línea base (columna «cambio»). Validación: solo
`examples_bonds` (enlaces) y `examples_kinetics` (constantes), con el `score.py` oficial.
Constantes: error |log10| medio; `kon` y `S = koff + kdig` del modelo con agotamiento; `koff`/`kdig`
con el reparto de la v6. Generado por `experimento.py`; la decisión de cada experimento está en
`README.md`.

| exp. | cambio | enlaces exacto | enlaces MAE | kon | S | D_anchor | koff | kdig | min |
|---|---|---|---|---|---|---|---|---|---|
| E0a | línea base v6: ajuste de enlaces (rejilla D de 9, sin tasas por partícula) | 0.5573 | 0.4753 | 0.0198 | 0.0302 | 0.0082 | 0.0912 | 0.0332 | 0.0 |
| E0b | línea base v6: ajuste de constantes (rejilla D de 5 + tasas por partícula) | 0.5530 | 0.4795 | 0.0145 | 0.0142 | 0.0048 | 0.0923 | 0.0323 | 0.0 |
| E3 | E0a + rejilla de D de 15 puntos | 0.5578 | 0.4746 | 0.0198 | 0.0298 | 0.0074 | 0.0907 | 0.0335 | 1.9 |
| E4 | E0a + fricción c propia de cada partícula (3 nodos, sigma 0,3) | 0.5571 | 0.4756 | 0.0229 | 0.0313 | 0.0076 | 0.0910 | 0.0332 | 2.5 |
| E2 | E0a + tasas por partícula (kon y koff+kdig), rejilla D de 9 | 0.5648 | 0.4636 | 0.0162 | 0.0121 | 0.0054 | 0.0903 | 0.0326 | 4.4 |
| E5 | E2 + sigma de las tasas por partícula 0,3 | 0.5624 | 0.4668 | 0.0121 | 0.0107 | 0.0057 | 0.0889 | 0.0336 | 8.5 |
| E6 | E2 + sigma de las tasas por partícula 0,15 | 0.5644 | 0.4644 | 0.0173 | 0.0137 | 0.0050 | 0.0885 | 0.0342 | 8.5 |
| E7 | E2 + 5 nodos de Gauss-Hermite para las tasas | 0.5647 | 0.4638 | 0.0170 | 0.0119 | 0.0054 | 0.0901 | 0.0326 | 14.1 |
