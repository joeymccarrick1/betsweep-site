"""Where does the NBA model's lead over a player's season average come from? (12/1: live it is +0.7% on points over 60 games against
6.9% in the holdout test.) MAE of model and of season average by month, both seasons, and by how many games the average rests on.
BS_SPORTS_DATA=... python3 -m research.nba_gain_by_month"""
import numpy as np
from sports.nba import data as ND, model as NM, backtest as BT
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
e = p[BT.eligible(p) & (p["n"] >= 1) & p["proj_pts"].notna()].copy(); e["mo"] = e["date"].dt.strftime("%Y-%m")
print("data through", d["date"].max().date())
for s in ("pts", "reb", "ast"):
    print(s)
    for mo, g in e[e["season"] >= 2026].groupby("mo"):
        a = np.abs(g[s] - g["proj_" + s]).mean(); b = np.abs(g[s] - g["avg_" + s]).mean(); l = np.abs(g[s] - g["l10_" + s]).mean()
        print(f"  {mo} n={len(g):5d} model {a:.3f} season avg {b:.3f} last10 {l:.3f} | lead over season avg {100*(1-a/b):+.1f}%")
    for lo, hi in ((1, 5), (5, 10), (10, 20), (20, 40), (40, 200)):
        g = e[(e["season"] >= 2026) & (e["n"] >= lo) & (e["n"] < hi)]
        if len(g): a = np.abs(g[s] - g["proj_" + s]).mean(); b = np.abs(g[s] - g["avg_" + s]).mean(); print(f"  games behind the average {lo:3d}-{hi:<3d} n={len(g):5d} lead {100*(1-a/b):+.1f}%")
