"""Which curve turns an NBA projection into the chance of a line? (12/1, Phase 2 brief sections 6 and 32-33.)
The live record showed points lines said to be under 20% hitting 7.7% (said 11.0%) and lines said 60-80% hitting 75.9% (said 69.5%).
Candidates, each fitted on 2025-26 errors only and scored on 2026-27 to date over the board's own rungs:
  qp      negative binomial, variance = phi x mean (what the board uses)
  norm1   normal, variance = phi x mean
  norm2   normal, sd = a + b x mean
  nbsize  negative binomial, variance = mean + mean^2 / r
BS_SPORTS_DATA=<folder with nba_player_box_<season>.csv> python3 -m research.nba_dist"""
import sys, numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import minimize, minimize_scalar
from sports.nba import data as ND, model as NM, backtest as BT, slate as SL
from sports.core import dist as D

d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
tr = p[(p["season"] == BT.TUNE) & BT.eligible(p) & p["proj_pts"].notna()]; ho = p[(p["season"] == BT.HOLD) & BT.eligible(p) & p["proj_pts"].notna()]
print("tune rows", len(tr), "holdout rows", len(ho))
def ll(h, q): q = np.clip(q, 1e-4, 1 - 1e-4); return float(-(h * np.log(q) + (1 - h) * np.log(1 - q)).mean())
for s in BT.MAIN:
    y, m = tr[s].values.astype(float), np.clip(tr["proj_" + s].values.astype(float), 1e-6, None)
    phi = D.fit_phi(y, m)
    f1 = minimize_scalar(lambda v: -np.log(np.clip(stats.norm.cdf((y + .5 - m) / np.sqrt(v * m)) - stats.norm.cdf((y - .5 - m) / np.sqrt(v * m)), 1e-12, None)).sum(), bounds=(0.3, 12), method="bounded").x
    def n2(par):
        sd = np.clip(par[0] + par[1] * m, 0.2, None); return -np.log(np.clip(stats.norm.cdf((y + .5 - m) / sd) - stats.norm.cdf((y - .5 - m) / sd), 1e-12, None)).sum()
    a, b = minimize(n2, [1.0, 0.3], method="Nelder-Mead").x
    r = minimize_scalar(lambda lr: -stats.nbinom.logpmf(y, np.exp(lr), np.exp(lr) / (np.exp(lr) + m)).sum(), bounds=(-2, 6), method="bounded").x; r = float(np.exp(r))
    H, Q = [], {k: [] for k in ("qp", "norm1", "norm2", "nbsize")}
    mh = np.clip(ho["proj_" + s].values.astype(float), 1e-6, None); yh = ho[s].values.astype(float)
    for L in SL.RUNGS[s]:
        H.append((yh >= L).astype(float))
        Q["qp"].append(D.p_at_least(L, mh, "qp", phi=phi)); Q["norm1"].append(stats.norm.sf((L - .5 - mh) / np.sqrt(f1 * mh)))
        Q["norm2"].append(stats.norm.sf((L - .5 - mh) / np.clip(a + b * mh, 0.2, None))); Q["nbsize"].append(D.p_at_least(L, mh, "nb", size=r))
    H = np.concatenate(H)
    print(f"\n{s}: phi {phi:.2f} | norm1 v {f1:.2f} | norm2 sd = {a:.2f} + {b:.3f} x mean | nb size {r:.1f} | rungs {SL.RUNGS[s]} | legs {len(H)}")
    for k in Q:
        q = np.concatenate(Q[k]); cal = []
        for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01)):
            w = (q >= lo) & (q < hi); cal.append(f"{q[w].mean()*100:4.1f}/{H[w].mean()*100:4.1f}" if w.sum() else "  -  ")
        print(f"  {k:7s} log loss {ll(H, q):.5f} brier {float(((q - H) ** 2).mean()):.5f} | said/hit by bucket: " + "  ".join(cal))
