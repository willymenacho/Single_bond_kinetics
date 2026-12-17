# -*- coding: utf-8 -*-
"""Compara el ajuste unico de la v6 (--het --escalas-d 9) con la v5 y la v6 de dos ajustes, en los ejemplos.

  P1_DATOS=/ruta/public python3 -I v6_hmm/evaluar_ejemplos.py salidas/v6u

Solo aqui se lee la verdad, para puntuar. El reparto koff / kdig se hace despues (armar_v6.py)."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sal, datos = Path(sys.argv[1]), Path(os.environ["P1_DATOS"])
REF = {"v5": 0.5577, "v6 (dos ajustes)": 0.5573}
ok = n = 0
mae = 0.0
for f in sorted((datos / "examples_bonds" / "tracks").glob("*.parquet")):
    v = pd.read_parquet(f, columns=["track_id", "frame", "bonds"])
    b = pd.read_parquet(sal / "examples_bonds" / "bonds" / f.name)
    q = v.merge(b, on=["track_id", "frame"], validate="one_to_one")
    assert len(q) == len(v), f.name
    e = (q.mediana.astype(int) - q.bonds.astype(int)).abs()
    print(f"  {f.stem}: exacto {(e == 0).mean():.4f}  error medio {e.mean():.4f}")
    ok += int((e == 0).sum()); mae += float(e.sum()); n += len(e)
print(f"ENLACES ajuste unico: exacto {ok / n:.4f}, error medio {mae / n:.4f}   referencias: {REF}")
ver = pd.read_csv(datos / "examples_kinetics" / "kinetics.csv").set_index("movie_id")
r = []
for m, t in ver.iterrows():
    p = json.loads((sal / "examples_kinetics" / "params" / f"{m}.json").read_text())
    assert p["het"] and p["escalas_D"] == 9, m
    r.append([abs(np.log10(a / b)) for a, b in ((p["kon_M1"], t.kon), (p["S_M1"], t.koff + t.kdig),
                                                (p["D_anchor"], t.D_anchor))])
r = np.mean(r, axis=0)
print(f"CONSTANTES ajuste unico: kon {r[0]:.4f}  koff+kdig {r[1]:.4f}  D_anchor {r[2]:.4f}")
print("                     v5: kon 0.0221  koff+kdig 0.0278  D_anchor 0.0059")
print("       v6 (dos ajustes): kon 0.0145  koff+kdig 0.0142  D_anchor 0.0048")
print("PASA" if ok / n >= 0.555 else "NO PASA", "la prueba de enlaces (minimo fijado antes de correr: 0.5550)")
