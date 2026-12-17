"""Reparte las 156 peliculas en grupos/ (n18_0..1, n6_0..7), carga equilibrada. N de test: config/n_test.csv."""
import bondkin
import pandas as pd
nt = pd.read_csv(bondkin.REPO_ROOT / "config" / "n_test.csv").set_index("movie_id").N
out = bondkin.REPO_ROOT / "grupos"
out.mkdir(exist_ok=True)
H, L = [], []
for s in bondkin.SETS:
    for r in bondkin.load_movies(s).itertuples():
        n = int(nt[r.movie_id] if s == "test" else r.max_multivalency)
        (H if n == 18 else L).append((min(r.n_frames, 3600) * r.n_tracks, r.movie_id))
tot = 0
for name, lst, k in (("n18", H, 2), ("n6", L, 8)):
    lst.sort(reverse=True)
    for i in range(k):
        g = [m for _, m in lst[i::k]]
        tot += len(g)
        (out / f"{name}_{i}.txt").write_text(" ".join(g) + "\n")
        print(name, i, len(g))
assert tot == 156
