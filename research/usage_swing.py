"""The usage swing, from the sheet's own game log (what the build can read): a player's share of his team's targets (or carries) over
his last three games minus his share over the season to date. 12/1, roadmap Model work step 4; research/usage_trend_legs.py found the
receiving side with nflverse's target share, this is the same test on in/gamelog.json so the build needs no new source.
Every graded frozen leg, Weeks 6-12: shown against hit by swing, then a held-out test of shown' = sigmoid(logit(shown) + b x swing).
python3 research/usage_swing.py LEGSNAPS.json GAMELOG.json"""
import json, math, re, sys, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
V = json.load(open(sys.argv[1]))["values"]; H = V[0]; I = {h: i for i, h in enumerate(H)}
SW = calib.swings(json.load(open(sys.argv[2]))["values"], every_week=True)          # {(player key, week): (target swing, carry swing)}
L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Market"]] not in ("Receiving Yards", "Receptions", "Rushing Yards") or r[I["Result"]] not in ("HIT", "MISS"): continue
    try:
        raw = float(r[I["Raw model %"]] or r[I["Model % (hist-adj)"]]); bk = float(r[I["Book implied %"]]); ln = float(r[I["Line (X+)"]]) if r[I["Line (X+)"]] else None; pj = float(r[I["Projection"]]) if r[I["Projection"]] else None
        s = SW.get((calib.pkey(r[I["Player"]]), int(r[I["Week"]])))
        if s is None: continue
        sw = s[1] if r[I["Market"]] == "Rushing Yards" else s[0]
        if sw is None: continue
        L.append({"w": int(r[I["Week"]]), "m": r[I["Market"]], "pl": r[I["Player"]], "sw": sw, "bk": bk, "sh": calib.shown(raw, bk, r[I["Market"]], line=ln, proj=pj), "y": 1 if r[I["Result"]] == "HIT" else 0, "o": float(r[I["FanDuel odds"]])})
    except Exception: pass
def ll(S, g): return -sum(math.log(min(max(g(x), 1e-4), 1 - 1e-4)) if x["y"] else math.log(min(max(1 - g(x), 1e-4), 1 - 1e-4)) for x in S) / len(S)
def lg(p): return math.log(p / (1 - p))
def mv(x, b): return 1 / (1 + math.exp(-(lg(x["sh"]) + b * x["sw"])))
print(f"legs with a usage history: {len(L)} ({len({(x['w'], x['pl']) for x in L})} player-weeks)")
for mk in ("Receiving Yards", "Receptions", "Rushing Yards"):
    S = [x for x in L if x["m"] == mk]; q = sorted(x["sw"] for x in S); c1, c2 = q[len(q) // 3], q[2 * len(q) // 3]; wk = sorted({x["w"] for x in S})
    print(f"  {mk}: {len(S)} legs, {len({(x['w'], x['pl']) for x in S})} player-weeks; swing cuts {c1:+.3f} / {c2:+.3f}")
    for lab, T in (("share DOWN lately", [x for x in S if x["sw"] < c1]), ("steady", [x for x in S if c1 <= x["sw"] < c2]), ("share UP lately", [x for x in S if x["sw"] >= c2])):
        gaps = [100 * (sum(x["y"] for x in T if x["w"] == w) - sum(x["sh"] for x in T if x["w"] == w)) / max(1, sum(1 for x in T if x["w"] == w)) for w in wk]
        print(f"     {lab:18s} n={len(T):4d} shown {100*sum(x['sh'] for x in T)/len(T):5.1f} hit {100*sum(x['y'] for x in T)/len(T):5.1f} | price {100*sum(x['bk'] for x in T)/len(T):5.1f} | units {100*sum((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1 for x in T)/len(T):+5.1f}% a leg | hit minus shown by week {' '.join(f'{g:+.0f}' for g in gaps)}")
    G = [0, -1, -2, -3, -4, -6, -8] if mk != "Rushing Yards" else [0, 1, 2, 3, 4, -1, -2]
    a = b_ = 0.0; better = 0; picks = []
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        b = min(G, key=lambda g: ll(tr, lambda x: mv(x, g))); picks.append(b)
        l0, l1 = ll(te, lambda x: x["sh"]) * len(te), ll(te, lambda x: mv(x, b)) * len(te); a += l0; b_ += l1; better += l1 < l0 - 1e-9
    print(f"     fitted off-week: now {a/len(S):.4f} -> {b_/len(S):.4f} ({(b_-a)/len(S):+.4f}), better in {better} of {len(wk)} weeks; slope picked each fold {picks}")
    for b in ([-2, -3, -4] if mk != "Rushing Yards" else [1, 2]):
        d = [ll([x for x in S if x["w"] == w], lambda x: mv(x, b)) - ll([x for x in S if x["w"] == w], lambda x: x["sh"]) for w in wk]
        T = [x for x in S]; print(f"     fixed slope {b:+d}: better in {sum(1 for v in d if v < -1e-9)} of {len(wk)} weeks; by week {' '.join(f'{v:+.4f}' for v in d)}; pooled {ll(T, lambda x: mv(x, b)) - ll(T, lambda x: x['sh']):+.4f}")
