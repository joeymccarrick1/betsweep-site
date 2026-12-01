"""Follow-up to nba_dist.py: does the SHAPE of the spread matter? variance = c x mean^k (k = 1 is the board's curve), fitted on 2025-26,
scored on 2026-27. Negative binomial throughout.  BS_SPORTS_DATA=... python3 -m research.nba_dist2"""
import numpy as np
from scipy import stats
from scipy.optimize import minimize
from sports.nba import data as ND, model as NM, backtest as BT, slate as SL
from sports.core import dist as D
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
tr = p[(p["season"] == BT.TUNE) & BT.eligible(p) & p["proj_pts"].notna()]; ho = p[(p["season"] == BT.HOLD) & BT.eligible(p) & p["proj_pts"].notna()]
def ll(h, q): q = np.clip(q, 1e-4, 1 - 1e-4); return float(-(h * np.log(q) + (1 - h) * np.log(1 - q)).mean())
def sf(L, m, c, k):
    var = np.clip(c * m ** k, m * 1.0001, None); r = m * m / (var - m); return stats.nbinom.sf(np.ceil(L) - 1, r, r / (r + m))
for s in BT.MAIN:
    y, m = tr[s].values.astype(float), np.clip(tr["proj_" + s].values.astype(float), 1e-6, None)
    def nll(par):
        var = np.clip(np.exp(par[0]) * m ** par[1], m * 1.0001, None); r = m * m / (var - m); return -stats.nbinom.logpmf(y, r, r / (r + m)).sum()
    c, k = minimize(nll, [np.log(NM.PHI[s]), 1.0], method="Nelder-Mead").x; c = float(np.exp(c))
    mh = np.clip(ho["proj_" + s].values.astype(float), 1e-6, None); yh = ho[s].values.astype(float)
    H = np.concatenate([(yh >= L).astype(float) for L in SL.RUNGS[s]])
    out = {}
    for nm, (cc, kk) in (("board (k=1)", (D.fit_phi(y, m), 1.0)), ("fitted shape", (c, k))):
        q = np.concatenate([sf(L, mh, cc, kk) for L in SL.RUNGS[s]])
        cal = "  ".join(f"{q[w].mean()*100:4.1f}/{H[w].mean()*100:4.1f}" for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01)) for w in [(q >= lo) & (q < hi)] if w.sum())
        print(f"{s} {nm:13s} c {cc:.2f} k {kk:.2f} | log loss {ll(H, q):.5f} | said/hit: {cal}")
    # by month of the holdout: is the fitted shape better in each?
    mo = ho["date"].dt.strftime("%Y-%m").values; w = []
    for mm in sorted(set(mo)):
        i = mo == mm; Hm = np.concatenate([(yh[i] >= L).astype(float) for L in SL.RUNGS[s]])
        a = ll(Hm, np.concatenate([sf(L, mh[i], D.fit_phi(y, m), 1.0) for L in SL.RUNGS[s]])); b = ll(Hm, np.concatenate([sf(L, mh[i], c, k) for L in SL.RUNGS[s]])); w.append(f"{mm} {a:.4f}->{b:.4f}")
    print("   by month:", "; ".join(w))
