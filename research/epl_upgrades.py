"""Owner 12/1: recency/streaks, position-specific defence, head-to-head, playstyle similarity, rest. Each is a multiplier on the
player's expected goals (and shots); weight picked on 2025-26 (TUNE), judged on 2026-27 (HOLD). Kept only if HOLD improves."""
import sys, copy, warnings, numpy as np, pandas as pd
warnings.simplefilter("ignore")
sys.path.insert(0, '/home/claude/work/gp')
from sports.epl import data as ED, model as EM, backtest as BT
m = ED.load_matches(); tg = ED.team_games(m); pm = ED.load_player_matches(m)
P = copy.deepcopy(EM.PARAMS)
wf_g = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "goals"); wf_s = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "shots")
p = EM.player_projections(pm, wf_g, wf_s, P)
p = p.sort_values(["date", "match_id"]).reset_index(drop=True)
p["mix"] = 0.7 * p["xg"] + 0.3 * p["goals"]; p["r90_mix"] = 0.7 * p["r90_xg"] + 0.3 * p["r90_goals"]
base = p["started"].astype(bool) & (p["position"] != "Goalkeeper") & p["env_goals"].notna()
y = (p["goals"] > 0).astype(float)

def score(mult_g=None, mult_s=None, mask=None):
    out = {}
    for s in (BT.TUNE, BT.HOLD):
        k = (p["season"] == s) & base & (mask if mask is not None else True)
        x = p.loc[k, "proj_xg"] * (mult_g[k] if mult_g is not None else 1.0); q = 1 - np.exp(-x)
        sh = p.loc[k, "proj_shots"] * (mult_s[k] if mult_s is not None else 1.0)
        out[s] = (float(((q - y[k]) ** 2).mean()), float(-(y[k] * np.log(q.clip(1e-6)) + (1 - y[k]) * np.log((1 - q).clip(1e-6))).mean()), float((sh - p.loc[k, "shots"]).abs().mean()), int(k.sum()))
    return out
B0 = score()
print("BASE  tune brier %.5f ll %.5f shotsMAE %.4f n=%d | hold brier %.5f ll %.5f shotsMAE %.4f n=%d" % (B0[BT.TUNE] + B0[BT.HOLD]))

def report(name, cands):
    """cands: {label: (mult_g, mult_s)}; pick by tune logloss (goals) and tune MAE (shots) separately"""
    bg = min(cands, key=lambda c: score(cands[c][0], None)[BT.TUNE][1]); bs = min(cands, key=lambda c: score(None, cands[c][1])[BT.TUNE][2])
    g = score(cands[bg][0], None); s_ = score(None, cands[bs][1])
    print(f"{name:22s} goals: pick {bg:14s} tune ll {g[BT.TUNE][1] - B0[BT.TUNE][1]:+.5f}  HOLD brier {g[BT.HOLD][0] - B0[BT.HOLD][0]:+.5f} ll {g[BT.HOLD][1] - B0[BT.HOLD][1]:+.5f}"
          f" | shots: pick {bs:14s} tune mae {s_[BT.TUNE][2] - B0[BT.TUNE][2]:+.4f}  HOLD mae {s_[BT.HOLD][2] - B0[BT.HOLD][2]:+.4f}")
    return bg, bs
one = pd.Series(1.0, index=p.index)

# --- A. recency: last-N appearances' per-90 against his season rate
def lastn(col, n):
    g = p.groupby("player_code", sort=False)[col]
    return g.transform(lambda x: x.shift(1).rolling(n, min_periods=1).sum()).fillna(0.0)
C = {"off": (one, one)}
for n in (3, 5, 8):
    mn = lastn("min", n); mx = lastn("mix", n); sx = lastn("shots", n)
    for k in (180.0, 450.0):
        fg = (90 * (mx + k * p["r90_mix"] / 90) / (mn + k)) / p["r90_mix"].where(p["r90_mix"] > 0); fs = (90 * (sx + k * p["r90_shots"] / 90) / (mn + k)) / p["r90_shots"].where(p["r90_shots"] > 0)
        for w in (0.25, 0.5, 1.0):
            C[f"n{n} k{int(k)} w{w}"] = (np.power(fg.fillna(1).clip(0.3, 3), w), np.power(fs.fillna(1).clip(0.3, 3), w))
report("A recency / form", C)

# --- B. position-specific defence: what this opponent has allowed to this position, beyond what it allows in general
st = p[p["started"].astype(bool)]
def allowed(keys):
    a = st.groupby(["season"] + keys + ["match_id", "date"], sort=False)[["mix", "shots", "min"]].sum().reset_index().sort_values("date")
    g = a.groupby(["season"] + keys, sort=False)
    for c in ("mix", "shots", "min"): a["c_" + c] = g[c].cumsum() - a[c]
    return a
ap = allowed(["opp", "position"]); lp = allowed(["position"]); ao = allowed(["opp"]); lo = st.groupby(["season", "match_id", "date"])[["mix", "shots", "min"]].sum().reset_index().sort_values("date")
for c in ("mix", "shots", "min"): lo["c_" + c] = lo.groupby("season")[c].cumsum() - lo[c]
q = p[["season", "opp", "position", "match_id"]].merge(ap[["season", "opp", "position", "match_id", "c_mix", "c_shots", "c_min"]], on=["season", "opp", "position", "match_id"], how="left")
ql = p[["season", "position", "match_id"]].merge(lp[["season", "position", "match_id", "c_mix", "c_shots", "c_min"]], on=["season", "position", "match_id"], how="left")
qo = p[["season", "opp", "match_id"]].merge(ao[["season", "opp", "match_id", "c_mix", "c_shots", "c_min"]], on=["season", "opp", "match_id"], how="left")
qa = p[["season", "match_id"]].merge(lo[["season", "match_id", "c_mix", "c_shots", "c_min"]], on=["season", "match_id"], how="left")
C = {"off": (one, one)}
for k in (900.0, 2700.0, 8000.0):
    def fac(c):
        lr = (ql["c_" + c] / ql["c_min"].where(ql["c_min"] > 0)); pr = (q["c_" + c].fillna(0) + k * lr) / (q["c_min"].fillna(0) + k) / lr          # opp vs league, this position
        ar = (qa["c_" + c] / qa["c_min"].where(qa["c_min"] > 0)); orr = (qo["c_" + c].fillna(0) + k * ar) / (qo["c_min"].fillna(0) + k) / ar       # opp vs league, everyone
        return (pr / orr).fillna(1.0).clip(0.5, 2.0)
    fg, fs = fac("mix"), fac("shots")
    for w in (0.5, 1.0): C[f"k{int(k)} w{w}"] = (pd.Series(np.power(fg.values, w), index=p.index), pd.Series(np.power(fs.values, w), index=p.index))
report("B position defence", C)

# --- C. head-to-head: his earlier game(s) against this club this season
g = p.groupby(["player_code", "season", "opp"], sort=False)
hm = g["min"].cumsum() - p["min"]; hx = g["mix"].cumsum() - p["mix"]; hs = g["shots"].cumsum() - p["shots"]
C = {"off": (one, one)}
for k in (180.0, 450.0, 900.0):
    fg = ((90 * (hx + k * p["r90_mix"] / 90) / (hm + k)) / p["r90_mix"].where(p["r90_mix"] > 0)).fillna(1).clip(0.5, 2); fs = ((90 * (hs + k * p["r90_shots"] / 90) / (hm + k)) / p["r90_shots"].where(p["r90_shots"] > 0)).fillna(1).clip(0.5, 2)
    C[f"k{int(k)}"] = (fg, fs)
bg, bs = report("C head-to-head", C)
had = hm > 0
print("   (only %d of the HOLD starts had an earlier meeting)" % int((had & base & (p["season"] == BT.HOLD)).sum()))

# --- D. rest: days since the club's last league match
tm = p[["team", "date", "match_id"]].drop_duplicates().sort_values("date"); tm["rest"] = tm.groupby("team")["date"].diff().dt.total_seconds() / 86400
p = p.merge(tm[["team", "match_id", "rest"]], on=["team", "match_id"], how="left")
tr = p[(p["season"] == BT.TUNE) & base]
C = {"off": (one, one)}
for cut in (3.5, 4.5):
    short = p["rest"] <= cut; k = (p["season"] == BT.TUNE) & base & short
    rg = float(p.loc[k, "mix"].sum() / p.loc[k, "proj_xg"].sum()) / float(tr["mix"].sum() / tr["proj_xg"].sum()); rs = float(p.loc[k, "shots"].sum() / p.loc[k, "proj_shots"].sum()) / float(tr["shots"].sum() / tr["proj_shots"].sum())
    C[f"<= {cut}d x{rg:.2f}/{rs:.2f}"] = (pd.Series(np.where(short, rg, 1.0), index=p.index), pd.Series(np.where(short, rs, 1.0), index=p.index))
report("D short rest", C)
print("   (%d HOLD starts on 4 days' rest or less; league matches only - cup and European games are not in this file)" % int(((p["rest"] <= 4.5) & base & (p["season"] == BT.HOLD)).sum()))

# --- E. playstyle / similar defences: his past games weighted by how like today's defence the opponent was
ld = np.log(p["env_goals"].clip(0.2, 5)).fillna(0).values; mixv = p["mix"].values; shv = p["shots"].values; mnv = p["min"].values
C = {"off": (one, one)}
for sg in (0.15, 0.3):
    fgs = np.ones(len(p)); fss = np.ones(len(p))
    for pc, ix in p.groupby("player_code", sort=False).indices.items():
        ix = np.sort(ix)
        for j in range(3, len(ix)):
            i = ix[j]; prev = ix[max(0, j - 30):j]; w = np.exp(-((ld[prev] - ld[i]) ** 2) / (2 * sg * sg)); wm = (w * mnv[prev]).sum(); am = mnv[prev].sum()
            if wm < 90 or am < 270: continue
            k = 450.0
            a_all = mixv[prev].sum() / am; a_sim = ((w * mixv[prev]).sum() + k * a_all * 1) / (wm + k) if a_all > 0 else 0
            if a_all > 0: fgs[i] = a_sim / a_all
            s_all = shv[prev].sum() / am
            if s_all > 0: fss[i] = ((w * shv[prev]).sum() + k * s_all) / (wm + k) / s_all
    for w_ in (0.5, 1.0): C[f"sig{sg} w{w_}"] = (pd.Series(np.power(np.clip(fgs, 0.5, 2), w_), index=p.index), pd.Series(np.power(np.clip(fss, 0.5, 2), w_), index=p.index))
report("E similar defences", C)

# --- F. score or assist; double chance
for s in (BT.TUNE, BT.HOLD):
    k = (p["season"] == s) & base; ga = ((p["goals"] + p["assists"]) > 0).astype(float)[k]
    ind = 1 - (1 - p.loc[k, "p_goal"]) * (1 - p.loc[k, "p_assist"])
    print(f"F score-or-assist {s}: said {ind.mean():.4f} happened {ga.mean():.4f} brier {((ind - ga) ** 2).mean():.5f} (always-the-rate brier {((ga.mean() - ga) ** 2).mean():.5f})")
    for lo_, hi_ in ((0, .1), (.1, .2), (.2, .3), (.3, .45), (.45, 1)):
        b = (ind >= lo_) & (ind < hi_)
        if b.sum(): print(f"      said {lo_:.2f}-{hi_:.2f}: n={int(b.sum()):5d} said {ind[b].mean():.3f} happened {ga[b].mean():.3f}")
wf = BT.team_eval(m, tg, P, [BT.TUNE, BT.HOLD])
for s in (BT.TUNE, BT.HOLD):
    x = wf[wf["season"] == s]
    for nm, pr, hit in (("home or draw", x["home"] + x["draw"], x["res"] != "A"), ("away or draw", x["away"] + x["draw"], x["res"] != "H"), ("home or away", x["home"] + x["away"], x["res"] != "D")):
        hit = hit.astype(float); print(f"F double chance {s} {nm:13s}: said {pr.mean():.3f} happened {hit.mean():.3f} brier {((pr - hit) ** 2).mean():.4f} (rate {((hit.mean() - hit) ** 2).mean():.4f}) n={len(x)}")
