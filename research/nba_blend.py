"""Would mixing the NBA projection with the player's season average beat either alone? (12/1: live, on the 15% of player-games where
the minutes projection missed by 8 or more, the model lost to the season average 6.12 v 5.59 on points; on the rest it won 4.30 v 4.43.)
Weight chosen on 2025-26, scored on 2026-27. Also: does the lead depend on how far tonight's projected minutes sit from his usual?
BS_SPORTS_DATA=... python3 -m research.nba_blend"""
import numpy as np
from sports.nba import data as ND, model as NM, backtest as BT
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
e = p[BT.eligible(p) & (p["n"] >= 5) & p["proj_pts"].notna()].copy()
print("columns with min:", [c for c in e.columns if "min" in c])
A, B = e[e["season"] == 2026], e[e["season"] == 2027]
print("rows", len(A), len(B))
for s in ("pts", "reb", "ast", "fg3"):
    out = []
    for w in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
        f = lambda g: np.abs(g[s] - (w * g["proj_" + s] + (1 - w) * g["avg_" + s])).mean()
        out.append((w, f(A), f(B)))
    best = min(out, key=lambda x: x[1])
    print(s, " ".join(f"w{w:.1f} {a:.4f}/{b:.4f}" for w, a, b in out), "| chosen on 2025-26:", best[0], f"-> 2026-27 {out[0][2]:.4f} to {best[2]:.4f}")
mcol = "season_min"
if mcol:
    e["gap"] = e["proj_min"] - e[mcol]
    for lo, hi in ((-99, -6), (-6, -3), (-3, 3), (3, 6), (6, 99)):
        g = e[(e["gap"] >= lo) & (e["gap"] < hi)]
        if len(g):
            a = np.abs(g["pts"] - g["proj_pts"]).mean(); b = np.abs(g["pts"] - g["avg_pts"]).mean()
            print(f"projected minutes v usual {lo:+4d} to {hi:+4d}: n={len(g):6d} model {a:.3f} season avg {b:.3f} lead {100*(1-a/b):+.1f}% | minutes miss {np.abs(g['min']-g['proj_min']).mean():.2f} | bias pts {np.mean(g['proj_pts']-g['pts']):+.2f}")
