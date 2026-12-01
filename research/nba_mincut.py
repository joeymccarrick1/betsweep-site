"""When the NBA model projects a player well under his usual minutes, it under-projects his points (12/1: -0.90 when the cut is 6+,
-0.45 at 3 to 6). Is the minutes cut itself too deep? Test: keep only a share k of a downward cut. k chosen on 2025-26, scored on 2026-27.
BS_SPORTS_DATA=... python3 -m research.nba_mincut"""
import numpy as np
from sports.nba import data as ND, model as NM, backtest as BT
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
e = p[BT.eligible(p) & (p["n"] >= 5) & p["proj_pts"].notna()].copy(); e["gap"] = e["proj_min"] - e["season_min"]
for lo, hi in ((-99, -6), (-6, -3), (-3, 3), (3, 6), (6, 99)):
    for ssn in (2026, 2027):
        g = e[(e["gap"] >= lo) & (e["gap"] < hi) & (e["season"] == ssn)]
        print(f"gap {lo:+4d} to {hi:+4d} {ssn}: n={len(g):6d} minutes bias {np.mean(g['proj_min']-g['min']):+.2f} points bias {np.mean(g['proj_pts']-g['pts']):+.2f} | per-minute rate projected {(g['proj_pts']/g['proj_min']).mean():.3f} actual {(g['pts'].sum()/g['min'].sum()):.3f}")
A, B = e[e["season"] == 2026], e[e["season"] == 2027]
def score(g, k, thr):
    cut = g["gap"] < -thr
    m2 = np.where(cut, g["season_min"] + k * g["gap"], g["proj_min"]); f = m2 / g["proj_min"]
    return {s: np.abs(g[s] - g["proj_" + s] * f).mean() for s in ("pts", "reb", "ast", "fg3")} | {"min": np.abs(g["min"] - m2).mean()}
for thr in (3.0, 6.0):
    print("cuts deeper than", thr)
    for k in (1.0, 0.9, 0.8, 0.7, 0.6):
        a, b = score(A, k, thr), score(B, k, thr)
        print(f"  keep {k:.1f}: 2025-26 pts {a['pts']:.4f} min {a['min']:.4f} reb {a['reb']:.4f} ast {a['ast']:.4f} | 2026-27 pts {b['pts']:.4f} min {b['min']:.4f} reb {b['reb']:.4f} ast {b['ast']:.4f}")
print("== per-minute scoring when minutes are cut: projected v actual (sums), and a rate lift of c x (cut / usual minutes)")
for lo, hi in ((-99, -6), (-6, -3), (-3, 3), (3, 99)):
    g = e[(e["gap"] >= lo) & (e["gap"] < hi)]
    print(f"gap {lo:+4d} to {hi:+4d}: " + " ".join(f"{s} {g['proj_'+s].sum()/g['proj_min'].sum():.4f}/{g[s].sum()/g['min'].sum():.4f}" for s in ("pts", "reb", "ast", "fg3")))
def lift(g, c, thr=3.0):
    cut = np.clip(-g["gap"] - 0.0, 0, None) / g["season_min"].clip(lower=8); f = 1 + c * np.where(g["gap"] < -thr, cut, 0)
    return {s: np.abs(g[s] - g["proj_" + s] * f).mean() for s in ("pts", "reb", "ast", "fg3")}
for c in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
    a, b = lift(A, c), lift(B, c); h1, h2 = lift(A[A["date"] < A["date"].median()], c), lift(A[A["date"] >= A["date"].median()], c)
    print(f"  c {c:.1f}: 2025-26 pts {a['pts']:.4f} (halves {h1['pts']:.4f} {h2['pts']:.4f}) reb {a['reb']:.4f} ast {a['ast']:.4f} fg3 {a['fg3']:.4f} | 2026-27 pts {b['pts']:.4f} reb {b['reb']:.4f} ast {b['ast']:.4f} fg3 {b['fg3']:.4f}")
