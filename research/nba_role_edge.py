"""Where is the NBA model's lead over a player's season average? By how far tonight's projected minutes sit from his recent baseline
(the board's 'More minutes tonight' list uses the same gap). Both seasons, and each alone. BS_SPORTS_DATA=... python3 -m research.nba_role_edge"""
import numpy as np
from sports.nba import data as ND, model as NM, backtest as BT
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
e = p[BT.eligible(p) & (p["n"] >= 5) & p["proj_pts"].notna()].copy(); e["gap"] = e["proj_min"] - e["base_min"]
for ssn in (None, 2026, 2027):
    print("season", ssn or "both")
    for lo, hi in ((-99, -3), (-3, -1.5), (-1.5, 1.5), (1.5, 3), (3, 99)):
        g = e[(e["gap"] >= lo) & (e["gap"] < hi) & ((e["season"] == ssn) if ssn else True)]
        if len(g) < 30: continue
        out = []
        for s in ("pts", "reb", "ast"):
            a = np.abs(g[s] - g["proj_" + s]).mean(); b = np.abs(g[s] - g["avg_" + s]).mean(); out.append(f"{s} {100*(1-a/b):+.1f}%")
        print(f"  minutes v baseline {lo:+5.1f} to {hi:+5.1f}: n={len(g):6d} share {len(g)/len(e[(e['season']==ssn)] if ssn else e)*100:4.1f}% | lead " + " ".join(out) + f" | minutes miss {np.abs(g['min']-g['proj_min']).mean():.2f} bias {np.mean(g['proj_min']-g['min']):+.2f}")
