"""Anytime-TD legs, WR and TE: the team touchdown budget on the raw model chance (a team's projected receiving TDs scaled down to its
quarterback's projected passing TDs when they add to more - research/nfl_chain_audit.py section D) against the flat shift in
calib.TD_SHIFT, and both. Held-out by week where something is fitted; the budget has nothing fitted.
python3 research/td_budget_legs.py LEGSNAPS.json GAMELOG.json SNAPSHOTS.json"""
import json, math, re, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
def f(x):
    try: return float(x)
    except Exception: return 0.0
snap = json.load(open(sys.argv[3])); H = snap[0]; I = {h: i for i, h in enumerate(H)}; TW = collections.defaultdict(lambda: [0.0, 0.0])
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE": continue
    k = (int(r[I["Week"]]), r[I["Team"]])
    if r[I["Pos"]] == "QB": TW[k][0] += f(r[I["Proj Pass TD"]])
    elif r[I["Pos"]] in ("WR", "TE", "RB"): TW[k][1] += f(r[I["Proj Rec TD"]])
FAC = {k: min(1.0, v[0] / v[1]) for k, v in TW.items() if v[0] > 0 and v[1] > 0}
GL = json.load(open(sys.argv[2]))["values"]; V = json.load(open(sys.argv[1]))["values"]; LH = V[0]; J = {h: i for i, h in enumerate(LH)}; CTX = {}; L = []
for r in V[1:]:
    r = r + [""] * (len(LH) - len(r))
    if r[J["Market"]] != "Anytime TD" or r[J["Result"]] not in ("HIT", "MISS"): continue
    try:
        w = int(r[J["Week"]]); raw = float(r[J["Raw model %"]] or r[J["Model % (hist-adj)"]]); bk = float(r[J["Book implied %"]])
        if w not in CTX: CTX[w] = calib.table(GL, week=w)
        pos = (CTX[w].get(calib.pkey(r[J["Player"]])) or (None,))[0]
        if pos not in ("WR", "TE"): continue
        L.append({"w": w, "raw": raw, "bk": bk, "y": 1 if r[J["Result"]] == "HIT" else 0, "fac": FAC.get((w, r[J["Team"]])), "pos": pos})
    except Exception: pass
have = [x for x in L if x["fac"] is not None]
print(f"WR and TE anytime-TD legs: {len(L)}; with a team budget on file: {len(have)}; the budget bites (factor under 1) on {sum(1 for x in have if x['fac'] < 0.999)}; average factor {sum(x['fac'] for x in have)/len(have):.3f}")
Wt = calib.W_MARKET["Anytime TD"]
def blend(p, bk): return max(0.01, min(0.99, Wt * p + (1 - Wt) * bk))
def lg(p): return math.log(p / (1 - p))
def sg(z): return 1 / (1 + math.exp(-z))
V4 = {"as it was (no rule)": lambda x: blend(x["raw"], x["bk"]),
      "flat shift -0.10 (calib.TD_SHIFT)": lambda x: sg(lg(blend(x["raw"], x["bk"])) - 0.10),
      "team budget on the raw chance": lambda x: blend(1 - (1 - x["raw"]) ** x["fac"], x["bk"]),
      "budget, then shift -0.05": lambda x: sg(lg(blend(1 - (1 - x["raw"]) ** x["fac"], x["bk"])) - 0.05),
      "budget, then shift -0.10": lambda x: sg(lg(blend(1 - (1 - x["raw"]) ** x["fac"], x["bk"])) - 0.10)}
def ll(S, g): return -sum(math.log(g(x)) if x["y"] else math.log(1 - g(x)) for x in S) / len(S)
wk = sorted({x["w"] for x in have}); base = V4["as it was (no rule)"]
for nm, g in V4.items():
    d = [ll([x for x in have if x["w"] == w], g) - ll([x for x in have if x["w"] == w], base) for w in wk]
    print(f"  {nm:36s} log loss {ll(have, g):.4f} | shown {100*sum(g(x) for x in have)/len(have):.1f} against {100*sum(x['y'] for x in have)/len(have):.1f} scored | better than no rule in {sum(1 for v in d if v < -1e-9)} of {len(wk)} weeks: {' '.join(f'{v:+.4f}' for v in d)}")
print(f"  FanDuel's price alone: {ll(have, lambda x: x['bk']):.4f}; the raw model alone {ll(have, lambda x: min(max(x['raw'], .01), .99)):.4f}; the raw model with the budget {ll(have, lambda x: min(max(1 - (1 - x['raw']) ** x['fac'], .01), .99)):.4f}")
