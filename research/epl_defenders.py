"""12/5: the Premier League model's goal legs that beat FanDuel's price went 0 for 28 (fd_record, 12/1-12/5), almost all defenders at
+1300 to +2500 (De Ligt, Thiaw, Van Hecke...). Question: does the model overrate defenders' (and low-volume players') chance to score?
Calibration by position and by predicted band, 2025-26 (TUNE) and 2026-27 (HOLD); then a per-position scale on projected xG, picked on
TUNE by log loss and judged on HOLD - kept only if HOLD improves for that group and overall."""
import sys, copy, warnings, numpy as np, pandas as pd
warnings.simplefilter("ignore")
sys.path.insert(0, '/home/claude/work/gp')
from sports.epl import data as ED, model as EM, backtest as BT
m = ED.load_matches(); tg = ED.team_games(m); pm = ED.load_player_matches(m)
P = copy.deepcopy(EM.PARAMS); P["def_pull_a"] = 1.0      # the model as it was before 12/5: this script measures the pull itself
wf_g = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "goals"); wf_s = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "shots")
p = EM.player_projections(pm, wf_g, wf_s, P)
base = p["started"].astype(bool) & (p["position"] != "Goalkeeper") & p["env_goals"].notna() & p["proj_xg"].notna()
p = p[base].copy()
p["q"] = 1 - np.exp(-p["proj_xg"]); p["y"] = (p["goals"] > 0).astype(float)
print("positions:", p["position"].value_counts().to_dict())
def cal(d):
    return f'n={len(d):5d} said {d.q.mean()*100:5.2f}% scored {d.y.mean()*100:5.2f}%  brier {((d.q-d.y)**2).mean():.5f}'
for s in (BT.TUNE, BT.HOLD):
    d = p[p.season == s]; print(f"\n== season {s}: all starts  {cal(d)}")
    for pos, g in d.groupby("position"): print(f"   {pos:12s} {cal(g)}")
    for lo, hi in ((0, .05), (.05, .1), (.1, .15), (.15, .25), (.25, 1)):
        g = d[(d.q >= lo) & (d.q < hi)]
        if len(g): print(f"   band {lo:.2f}-{hi:.2f} {cal(g)}  defenders in band {int((g.position=='Defender').sum())}")
    g = d[d.position == "Defender"]
    for lo, hi in ((0, .05), (.05, .08), (.08, .12), (.12, 1)):
        h = g[(g.q >= lo) & (g.q < hi)]
        if len(h): print(f"   DEF band {lo:.2f}-{hi:.2f} {cal(h)}")
def ll(q, y): q = q.clip(1e-6, 1 - 1e-6); return float(-(y * np.log(q) + (1 - y) * np.log(1 - q)).mean())
print("\n== a scale on projected xG for one position, picked on TUNE by log loss, judged on HOLD")
for pos in sorted(p.position.unique()):
    T = p[(p.season == BT.TUNE)]; H = p[(p.season == BT.HOLD)]
    best = min(np.arange(0.5, 1.31, 0.05), key=lambda c: ll(1 - np.exp(-T.proj_xg * np.where(T.position == pos, c, 1.0)), T.y))
    def run(D, c):
        qq = 1 - np.exp(-D.proj_xg * np.where(D.position == pos, c, 1.0)); k = D.position == pos
        return ll(qq, D.y), ll(qq[k], D.y[k]), float(qq[k].mean()), float(D.y[k].mean())
    t0, t1, h0, h1 = run(T, 1.0), run(T, best), run(H, 1.0), run(H, best)
    print(f"  {pos:12s} pick x{best:.2f}: TUNE ll all {t0[0]:.5f}->{t1[0]:.5f} group {t0[1]:.5f}->{t1[1]:.5f} | HOLD ll all {h0[0]:.5f}->{h1[0]:.5f} group {h0[1]:.5f}->{h1[1]:.5f} said {h0[2]*100:.2f}->{h1[2]*100:.2f}% scored {h0[3]*100:.2f}%")

print("\n== defenders only: pull the projection toward the defenders' average (x' = c * M * (x / M) ** a), a and c picked on TUNE")
T = p[p.season == BT.TUNE]; H = p[p.season == BT.HOLD]
M = float(T.loc[T.position == "Defender", "proj_xg"].mean())
def adj(D, a, c):
    x = D.proj_xg.values.copy(); k = (D.position == "Defender").values
    x[k] = c * M * np.power(x[k] / M, a); return 1 - np.exp(-x), k
grid = [(a, c) for a in np.arange(0.3, 1.01, 0.05) for c in np.arange(0.7, 1.11, 0.025)]
ba, bc = min(grid, key=lambda ac: ll(adj(T, *ac)[0], T.y.values))
for name, D in (("TUNE", T), ("HOLD", H)):
    q0, k = adj(D, 1.0, 1.0); q1, _ = adj(D, ba, bc); q2, _ = adj(D, 1.0, 0.85); y = D.y.values
    print(f"  {name}: pick a={ba:.2f} c={bc:.3f} (M={M:.4f}) | ll all {ll(q0, y):.5f} -> {ll(q1, y):.5f} (flat x0.85: {ll(q2, y):.5f}) | defenders {ll(q0[k], y[k]):.5f} -> {ll(q1[k], y[k]):.5f} (flat {ll(q2[k], y[k]):.5f})")
    q1s = pd.Series(q1[k]); ys = pd.Series(y[k]); q0s = pd.Series(q0[k])
    for lo, hi in ((0, .05), (.05, .08), (.08, .12), (.12, 1)):
        b = (q0s >= lo) & (q0s < hi)
        if b.sum(): print(f"     DEF band (old) {lo:.2f}-{hi:.2f} n={int(b.sum()):4d} said {q0s[b].mean()*100:5.2f}% -> {q1s[b].mean()*100:5.2f}%  scored {ys[b].mean()*100:5.2f}%")

print("\n== the model as shipped (def_pull in model.PARAMS), same starts")
Q = EM.player_projections(pm, wf_g, wf_s, None)
Q = Q[Q.index.isin(p.index)]
for s_ in (BT.TUNE, BT.HOLD):
    k = p.season == s_; q1 = Q.loc[p.index[k], "p_goal"].values; y = p.loc[k, "y"].values
    print(f"  {s_}: log loss {ll(q1, y):.5f}  brier {float(((q1 - y) ** 2).mean()):.5f}  (before: {ll(p.loc[k, 'q'].values, y):.5f} / {float(((p.loc[k, 'q'].values - y) ** 2).mean()):.5f})")
