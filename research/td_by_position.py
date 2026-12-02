"""Anytime-TD legs by position (12/1, roadmap Model work step 5). The frozen projections ran 19-20% over on WR and TE receiving
touchdowns in Weeks 5-12 and 4% under on running backs (research/nfl_chain_audit.py). Does that reach the shown chance, and would a
position-aware correction of the raw model chance help on held-out weeks?
  scale s: p' = 1 - (1 - p)^s  (the same as multiplying his projected touchdowns by s).
python3 research/td_by_position.py LEGSNAPS.json GAMELOG.json"""
import json, math, re, sys, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
def norm(n): return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(n).lower()))
G = json.load(open(sys.argv[2]))["values"]; gh = {h: i for i, h in enumerate(G[0])}; POS = {}
for r in G[1:]:
    if len(r) > gh["Pos"] and r[gh["Pos"]]: POS[norm(r[gh["Player"]])] = r[gh["Pos"]]
V = json.load(open(sys.argv[1]))["values"]; H = V[0]; I = {h: i for i, h in enumerate(H)}; L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Market"]] != "Anytime TD" or r[I["Result"]] not in ("HIT", "MISS"): continue
    try: L.append({"w": int(r[I["Week"]]), "pos": POS.get(norm(r[I["Player"]]), "?"), "raw": float(r[I["Raw model %"]] or r[I["Model % (hist-adj)"]]), "bk": float(r[I["Book implied %"]]), "y": 1 if r[I["Result"]] == "HIT" else 0, "o": float(r[I["FanDuel odds"]])})
    except Exception: pass
W = calib.W_MARKET["Anytime TD"]
def sh(x, s=1.0, w=W): p = 1 - (1 - x["raw"]) ** s; return max(0.01, min(0.99, w * p + (1 - w) * x["bk"]))
def ll(S, f): return -sum(math.log(f(x)) if x["y"] else math.log(1 - f(x)) for x in S) / len(S)
print(f"graded anytime-TD legs: {len(L)}, weeks {sorted({x['w'] for x in L})}, model weight {W}")
for pos in ("QB", "RB", "WR", "TE", "?"):
    S = [x for x in L if x["pos"] == pos]
    if len(S) < 20: continue
    m = lambda k: 100 * sum(x[k] for x in S) / len(S)
    print(f"  {pos:2s} n={len(S):4d} raw model {m('raw'):5.1f} price {m('bk'):5.1f} shown {100*sum(sh(x) for x in S)/len(S):5.1f} scored {m('y'):5.1f} | log loss shown {ll(S, sh):.4f} price {ll(S, lambda x: x['bk']):.4f} raw {ll(S, lambda x: min(max(x['raw'],.01),.99)):.4f} | units at the price {sum((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1 for x in S)/len(S)*100:+.1f}% a leg")
    print("       by week shown/scored: " + " ".join(f"W{w} {100*sum(sh(x) for x in S if x['w']==w)/max(1,sum(1 for x in S if x['w']==w)):.0f}/{100*sum(x['y'] for x in S if x['w']==w)/max(1,sum(1 for x in S if x['w']==w)):.0f}" for w in sorted({x['w'] for x in S})))
GRID = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]
print("\n== a scale on the raw model chance, fitted on the other weeks, scored on the held-out week (log loss of the shown chance)")
for grp, lab in ((("WR", "TE"), "WR + TE"), (("RB",), "RB"), (("WR",), "WR"), (("TE",), "TE")):
    S = [x for x in L if x["pos"] in grp]; wk = sorted({x["w"] for x in S}); a = b = 0.0; better = 0; picks = []
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        s = min(GRID, key=lambda g: ll(tr, lambda x: sh(x, g))); picks.append(s)
        l0, l1 = ll(te, sh) * len(te), ll(te, lambda x: sh(x, s)) * len(te); a += l0; b += l1; better += l1 < l0 - 1e-9
    print(f"  {lab:8s} n={len(S):4d} now {a/len(S):.4f} -> scaled {b/len(S):.4f} ({(b-a)/len(S):+.4f}), better in {better} of {len(wk)} weeks; scale picked each fold {picks}; price alone {ll(S, lambda x: x['bk']):.4f}")
print("\n== the model's weight by position (0 = the price alone), same test")
for grp, lab in ((("WR", "TE"), "WR + TE"), (("RB",), "RB")):
    S = [x for x in L if x["pos"] in grp]; wk = sorted({x["w"] for x in S}); a = b = 0.0; better = 0; picks = []; WG = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.7]
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        g = min(WG, key=lambda v: ll(tr, lambda x: sh(x, 1.0, v))); picks.append(g)
        l0, l1 = ll(te, sh) * len(te), ll(te, lambda x: sh(x, 1.0, g)) * len(te); a += l0; b += l1; better += l1 < l0 - 1e-9
    print(f"  {lab:8s} now {a/len(S):.4f} -> {b/len(S):.4f} ({(b-a)/len(S):+.4f}), better in {better} of {len(wk)} weeks; weight picked each fold {picks}")

print("\n== a shift on the shown chance itself (in log-odds), by position, fitted on the other weeks. FanDuel's one-sided touchdown price has its cut in it,")
print("   and the shown chance is 70% that price - so the shift mostly takes the cut back out. Held-out week log loss; W11 and W12 shown apart (the two-weeks-running rule)")
def lg(p): return math.log(p / (1 - p))
def shc(x, c): return 1 / (1 + math.exp(-(lg(sh(x)) + c)))
CG = [0.0, -0.05, -0.10, -0.15, -0.20, -0.25, -0.30]
for grp, lab in ((("WR", "TE"), "WR + TE"), (("WR",), "WR"), (("TE",), "TE"), (("RB",), "RB"), (("QB",), "QB")):
    S = [x for x in L if x["pos"] in grp]; wk = sorted({x["w"] for x in S}); a = b = 0.0; better = 0; picks = []; per = {}
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        c = min(CG, key=lambda g: ll(tr, lambda x: shc(x, g))); picks.append(c)
        l0, l1 = ll(te, sh) * len(te), ll(te, lambda x: shc(x, c)) * len(te); a += l0; b += l1; better += l1 < l0 - 1e-9; per[w] = (l1 - l0) / len(te)
    pooled = min(CG, key=lambda g: ll(S, lambda x: shc(x, g)))
    said = lambda c: 100 * sum(shc(x, c) for x in S) / len(S)
    print(f"  {lab:8s} n={len(S):4d} now {a/len(S):.4f} -> shifted {b/len(S):.4f} ({(b-a)/len(S):+.4f}), better in {better} of {len(wk)} weeks; picks {picks}; pooled best {pooled}; W11 {per.get(11,0):+.4f} W12 {per.get(12,0):+.4f}; shown {said(0):.1f} -> {said(pooled):.1f} against {100*sum(x['y'] for x in S)/len(S):.1f} scored; price alone {ll(S, lambda x: x['bk']):.4f}")
# a fixed half-size shift, as the module's other rules take half of what the fit asks for
for c in (-0.05, -0.10, -0.15):
    S = [x for x in L if x["pos"] in ("WR", "TE")]; wk = sorted({x["w"] for x in S})
    d = [(ll([x for x in S if x["w"] == w], lambda x: shc(x, c)) - ll([x for x in S if x["w"] == w], sh)) for w in wk]
    print(f"  WR + TE fixed shift {c:+.2f}: better in {sum(1 for v in d if v < -1e-9)} of {len(wk)} weeks; by week {' '.join(f'{v:+.4f}' for v in d)}; shown {100*sum(shc(x,c) for x in S)/len(S):.1f}")
