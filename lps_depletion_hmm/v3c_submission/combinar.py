"""Combina una version de Pablo con el reparto koff/kdig de nuestra v1/v2.

    scripts/py scripts/combinar.py --base v3prov --out v3provc

De --base: bonds, D_anchor, kon, N y la suma koff + kdig. Solo cambia el reparto de la suma:
kdig = 0 en C04 y C12 (test: config/kdig0_test.csv, clasificador v1) y FRAC * suma en el resto.
FRAC = media de kdig/(koff+kdig) en los ejemplos con kdig > 0, igual que en v1/armar_v1.py.
"""
import argparse
import json
import os
import shutil

import pandas as pd

import bondkin
from bondkin.provenance import now_utc

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
assert a.base != a.out
PRED = bondkin.PROCESSED_DIR / "predictions"

ver = bondkin.load_kinetics_truth().set_index("movie_id")
fr = ver.kdig / (ver.koff + ver.kdig)
FRAC = float(fr[fr > 0].mean())

p = pd.read_csv(PRED / a.base / "params.csv")
cond = pd.concat([bondkin.load_movies(s)[["movie_id", "condition_id"]]
                  for s in bondkin.SETS if s != "test"]).set_index("movie_id").condition_id
cero = cond.isin(["C04", "C12"]).astype(int)
t = pd.read_csv(bondkin.REPO_ROOT / "config" / "kdig0_test.csv").set_index("movie_id").kdig0
cero = pd.concat([cero, t])
assert cero.index.is_unique and len(p) == 156 and set(p.movie_id) == set(cero.index)
k0 = p.movie_id.map(cero).astype(bool)

suma = p.koff + p.kdig
p["kdig"] = (FRAC * suma).where(~k0, 0.0)
p["koff"] = suma - p.kdig
assert p[["kon", "koff", "kdig", "D_anchor"]].notna().all().all()

out = PRED / a.out
if out.exists():
    shutil.rmtree(out)
shutil.copytree(PRED / a.base / "bonds", out / "bonds", copy_function=os.link)   # sin duplicar
p.to_csv(out / "params.csv", index=False, float_format="%.8g")
man = json.loads((PRED / a.base / "manifest.json").read_text())
man.update(version=a.out, created_utc=now_utc(), command=f"scripts/combinar.py --base {a.base} --out {a.out}")
man["method"] = f"{man.get('method', '')}; koff/kdig split replaced: kdig = 0 in C04/C12, {FRAC:.4f} of the sum elsewhere"
man.setdefault("flags", {})["kdig"] = "split rule and fraction taken from the 3 kinetics examples (in-sample)"
(out / "manifest.json").write_text(json.dumps(man, indent=2, default=str) + "\n")
print(f"{a.out}: fraccion {FRAC:.4f}; kdig = 0 en", k0.groupby(p["set"]).sum().to_dict())
