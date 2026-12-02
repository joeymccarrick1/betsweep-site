"""The gate for calib.py's two player-level rules (12/1): every graded frozen leg re-scored exactly as the build will show it - the
player table as it stood going into that week - against the number without the rules and against FanDuel's price.
python3 research/shown_v2_gate.py LEGSNAPS.json GAMELOG.json"""
import json, math, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
V = json.load(open(sys.argv[1]))["values"]; H = V[0]; I = {h: i for i, h in enumerate(H)}; GL = json.load(open(sys.argv[2]))["values"]
CTX = {}; L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Result"]] not in ("HIT", "MISS"): continue
    try:
        w = int(r[I["Week"]]); raw = float(r[I["Raw model %"]] or r[I["Model % (hist-adj)"]]); bk = float(r[I["Book implied %"]]); m = r[I["Market"]]
        ln = float(r[I["Line (X+)"]]) if r[I["Line (X+)"]] else None; pj = float(r[I["Projection"]]) if r[I["Projection"]] else None
        if w not in CTX: CTX[w] = calib.table(GL, week=w)
        L.append({"w": w, "m": m, "y": 1 if r[I["Result"]] == "HIT" else 0, "bk": bk, "old": calib.shown(raw, bk, m, line=ln, proj=pj), "new": calib.shown(raw, bk, m, line=ln, proj=pj, player=r[I["Player"]], ctx=CTX[w]), "o": float(r[I["FanDuel odds"]])})
    except Exception: pass
def ll(S, k): return -sum(math.log(min(max(x[k], 1e-4), 1 - 1e-4)) if x["y"] else math.log(min(max(1 - x[k], 1e-4), 1 - 1e-4)) for x in S) / len(S)
wk = sorted({x["w"] for x in L})
for m in ("Receiving Yards", "Anytime TD", "ALL"):
    S = [x for x in L if m == "ALL" or x["m"] == m]; mv = [x for x in S if abs(x["new"] - x["old"]) > 1e-9]
    d = [ll([x for x in S if x["w"] == w], "new") - ll([x for x in S if x["w"] == w], "old") for w in wk]
    print(f"{m:16s} n={len(S):5d} moved {len(mv):4d} | log loss {ll(S,'old'):.4f} -> {ll(S,'new'):.4f} ({ll(S,'new')-ll(S,'old'):+.4f}); FanDuel {ll(S,'bk'):.4f} | better in {sum(1 for v in d if v < -1e-9)} of {len(wk)} weeks: {' '.join(f'{v:+.4f}' for v in d)}")
    print(f"                 shown {100*sum(x['old'] for x in S)/len(S):.1f} -> {100*sum(x['new'] for x in S)/len(S):.1f} against {100*sum(x['y'] for x in S)/len(S):.1f} hit; biggest move {100*max((abs(x['new']-x['old']) for x in S), default=0):.1f} points")
    # the legs the site would call an edge (shown 2+ points over the price): old against new
    for k in ("old", "new"):
        E = [x for x in S if x[k] - x["bk"] >= 0.02]
        if E: print(f"                 legs shown 2+ points over the price ({k}): {len(E)}, hit {100*sum(x['y'] for x in E)/len(E):.1f}% against {100*sum(x[k] for x in E)/len(E):.1f}% shown, {100*sum((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1 for x in E)/len(E):+.1f}% a leg at the price")
