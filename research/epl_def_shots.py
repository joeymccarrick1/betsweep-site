"""12/5, after the defenders' goal pull: the shots legs the model liked against FanDuel also went 3 for 23, again mostly defenders (Van
Hecke, Gvardiol, O'Nien, Pau, Murillo). Same test on shots and shots on target: calibration by position and projected band, then the
pull x' = c * M * (x / M) ** a on defenders' projected shots, a and c picked on 2025-26 by Poisson log likelihood, judged on 2026-27.
Also the chance of 1+, 2+ and 3+ (the FanDuel ladders) by Brier."""
import sys, copy, warnings, numpy as np, pandas as pd
from math import lgamma
warnings.simplefilter("ignore")
sys.path.insert(0, '/home/claude/work/gp')
from sports.epl import data as ED, model as EM, backtest as BT
m = ED.load_matches(); tg = ED.team_games(m); pm = ED.load_player_matches(m)
P = copy.deepcopy(EM.PARAMS); P["def_pull_shots"] = P["def_pull_sot"] = None      # the model before this test
wf_g = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "goals"); wf_s = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "shots")
p = EM.player_projections(pm, wf_g, wf_s, P)
p = p[p["started"].astype(bool) & (p["position"] != "Goalkeeper") & p["env_shots"].notna() & p["proj_shots"].notna()].copy()
def pll(lam, k):
    lam = np.clip(lam, 1e-6, None); return float(np.mean(k * np.log(lam) - lam - np.array([lgamma(x + 1) for x in k])))
def ladder_brier(lam, k):
    out = []
    for t in (1, 2, 3):
        pr = 1 - sum(np.exp(-lam) * lam ** j / np.prod(range(1, j + 1)) if j else np.exp(-lam) for j in range(t))
        out.append(float(((pr - (k >= t)) ** 2).mean()))
    return out
for stat, col in (("shots", "proj_shots"), ("sot", "proj_sot")):
    print(f"\n==== {stat}")
    for s in (BT.TUNE, BT.HOLD):
        d = p[p.season == s]
        for pos, g in d.groupby("position"):
            print(f"  {s} {pos:11s} n={len(g):5d} said {g[col].mean():.3f} got {g[stat].mean():.3f}")
        g = d[d.position == "Defender"]
        for lo, hi in ((0, .4), (.4, .7), (.7, 1.0), (1.0, 9)):
            h = g[(g[col] >= lo) & (g[col] < hi)]
            if len(h): print(f"     DEF band {lo:.1f}-{hi:.1f} n={len(h):4d} said {h[col].mean():.3f} got {h[stat].mean():.3f}  1+ said {(1 - np.exp(-h[col])).mean():.3f} got {(h[stat] >= 1).mean():.3f}")
    T = p[p.season == BT.TUNE]; H = p[p.season == BT.HOLD]
    M = float(T.loc[T.position == "Defender", col].mean())
    def adj(D, a, c):
        x = D[col].values.copy(); k = (D.position == "Defender").values; x[k] = c * M * np.power(np.clip(x[k], 1e-9, None) / M, a); return x, k
    grid = [(a, c) for a in np.arange(0.3, 1.01, 0.05) for c in np.arange(0.7, 1.21, 0.025)]
    ba, bc = max(grid, key=lambda ac: pll(adj(T, *ac)[0][adj(T, *ac)[1]], T[stat].values[adj(T, *ac)[1]]))
    for name, D in (("TUNE", T), ("HOLD", H)):
        x0, k = adj(D, 1.0, 1.0); x1, _ = adj(D, ba, bc); y = D[stat].values
        print(f"  {name}: pick a={ba:.2f} c={bc:.3f} (M={M:.3f}) defenders' Poisson LL {pll(x0[k], y[k]):.5f} -> {pll(x1[k], y[k]):.5f}; all {pll(x0, y):.5f} -> {pll(x1, y):.5f}")
        b0, b1 = ladder_brier(x0[k], y[k]), ladder_brier(x1[k], y[k])
        print(f"        defenders' ladder Brier 1+ {b0[0]:.5f}->{b1[0]:.5f}  2+ {b0[1]:.5f}->{b1[1]:.5f}  3+ {b0[2]:.5f}->{b1[2]:.5f}")
