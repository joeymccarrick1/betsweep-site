"""With the sheet's receiving-TD rates lowered 15% (research/td_level.py), what should calib.TD_SHIFT be? Every frozen Anytime TD leg,
Weeks 6-12: the raw model chance re-made at the new level (expected TDs S = -ln(1 - raw); WR/TE S' = (S - 0.0203) x 0.85 + 0.0203, the
per-game constant is not scaled; RB S' = S x (1 - 0.15 x 0.28), receiving TDs being 28% of a back's projected total), then the usual
blend with FanDuel's price, with a WR/TE shift of 0, -0.05 or -0.10 on the logit. Log loss by week against today's rule.
python3 research/td_level_legs.py LEGSNAPS.json GAMELOG.json"""
import json, math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
GL = json.load(open(sys.argv[2]))["values"]; V = json.load(open(sys.argv[1]))["values"]; H = V[0]; J = {h: i for i, h in enumerate(H)}; CTX = {}; L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[J["Market"]] != "Anytime TD" or r[J["Result"]] not in ("HIT", "MISS"): continue
    try:
        w = int(r[J["Week"]]); raw = float(r[J["Raw model %"]] or r[J["Model % (hist-adj)"]]); bk = float(r[J["Book implied %"]])
        if w not in CTX: CTX[w] = calib.table(GL, week=w)
        pos = (CTX[w].get(calib.pkey(r[J["Player"]])) or (None,))[0]
        L.append({"w": w, "raw": min(max(raw, 0.005), 0.995), "bk": bk, "y": 1 if r[J["Result"]] == "HIT" else 0, "pos": pos})
    except Exception: pass
Wt = calib.W_MARKET["Anytime TD"]; wk = sorted({x["w"] for x in L})
def blend(p, bk): return max(0.01, min(0.99, Wt * p + (1 - Wt) * bk))
def lg(p): return math.log(p / (1 - p))
def sg(z): return 1 / (1 + math.exp(-z))
def lvl(x):
    S = -math.log(1 - x["raw"])
    if x["pos"] in ("WR", "TE"): S = max(0.0, (S - 0.0203) * 0.85 + 0.0203)
    elif x["pos"] == "RB": S = S * (1 - 0.15 * 0.28)
    return 1 - math.exp(-S)
def rule(level, shift):
    def g(x):
        p = blend(lvl(x) if level else x["raw"], x["bk"])
        return sg(lg(p) + shift) if (shift and x["pos"] in ("WR", "TE")) else p
    return g
def ll(S, g): return -sum(math.log(g(x)) if x["y"] else math.log(1 - g(x)) for x in S) / len(S)
now = rule(False, -0.10); print(f"{len(L)} Anytime TD legs, Weeks {wk[0]}-{wk[-1]}; WR/TE {sum(1 for x in L if x['pos'] in ('WR','TE'))}, RB {sum(1 for x in L if x['pos']=='RB')}")
for nm, g in (("today: old level, WR/TE shift -0.10", now), ("old level, no shift", rule(False, 0)), ("new level, no shift", rule(True, 0)), ("new level, shift -0.05", rule(True, -0.05)), ("new level, shift -0.10", rule(True, -0.10))):
    d = [ll([x for x in L if x["w"] == w], g) - ll([x for x in L if x["w"] == w], now) for w in wk]
    P = lambda S: f"{100*sum(g(x) for x in S)/len(S):.1f}/{100*sum(x['y'] for x in S)/len(S):.1f}"
    print(f"  {nm:38s} log loss {ll(L, g):.4f} | shown/scored: all {P(L)}, WR {P([x for x in L if x['pos']=='WR'])}, TE {P([x for x in L if x['pos']=='TE'])}, RB {P([x for x in L if x['pos']=='RB'])} | better than today in {sum(1 for v in d if v < -1e-9)} of {len(wk)} weeks ({' '.join(f'{v:+.4f}' for v in d)})")
