"""The team receiving-touchdown budget on the PROJECTIONS (owner 12/1: "Let's follow the data"): a team's projected receiving TDs
(WR + TE + RB) scaled down to its quarterback's projected passing TDs when they add to more. Nothing is fitted. Frozen pre-kickoff
projections, Weeks 5-12, against what each player scored: error and bias by position and by week, before and after.
python3 research/td_budget_proj.py SNAPSHOTS.json GAMELOG.json"""
import json, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
def f(x):
    try: return float(x)
    except Exception: return 0.0
snap = json.load(open(sys.argv[1])); H = snap[0]; I = {h: i for i, h in enumerate(H)}
G = json.load(open(sys.argv[2]))["values"]; GH = {h: i for i, h in enumerate(G[0])}; ACT = {}
for r in G[1:]:
    r = r + [""] * (len(G[0]) - len(r))
    try: ACT[(int(float(r[GH["Week"]])), calib.pkey(r[GH["Player"]]))] = f(r[GH["Rec TD"]])
    except Exception: pass
rows = []; TW = collections.defaultdict(lambda: [0.0, 0.0])
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE": continue
    w = int(r[I["Week"]]); k = (w, r[I["Team"]])
    if r[I["Pos"]] == "QB": TW[k][0] += f(r[I["Proj Pass TD"]])
    elif r[I["Pos"]] in ("WR", "TE", "RB"):
        TW[k][1] += f(r[I["Proj Rec TD"]]); a = ACT.get((w, calib.pkey(r[I["Player"]])))
        if a is not None: rows.append({"w": w, "tm": r[I["Team"]], "pos": r[I["Pos"]], "p": f(r[I["Proj Rec TD"]]), "y": a})
FAC = {k: min(1.0, v[0] / v[1]) for k, v in TW.items() if v[0] > 0 and v[1] > 0}
rows = [dict(x, fac=FAC[(x["w"], x["tm"])]) for x in rows if (x["w"], x["tm"]) in FAC]; wk = sorted({x["w"] for x in rows})
n_bite = sum(1 for k, v in FAC.items() if v < 0.999)
print(f"{len(rows)} player-weeks who played, {len(FAC)} team-weeks; the budget bites in {n_bite} ({100*n_bite/len(FAC):.0f}%), average factor {sum(FAC.values())/len(FAC):.3f}")
def show(S, title):
    mae0 = sum(abs(x["p"] - x["y"]) for x in S) / len(S); mae1 = sum(abs(x["p"] * x["fac"] - x["y"]) for x in S) / len(S)
    sq0 = sum((x["p"] - x["y"]) ** 2 for x in S) / len(S); sq1 = sum((x["p"] * x["fac"] - x["y"]) ** 2 for x in S) / len(S)
    bw = [sum((x["p"] * x["fac"] - x["y"]) ** 2 for x in S if x["w"] == w) < sum((x["p"] - x["y"]) ** 2 for x in S if x["w"] == w) - 1e-12 for w in wk]
    print(f"  {title:9s} n={len(S):5d} | projected {sum(x['p'] for x in S):6.1f} -> {sum(x['p']*x['fac'] for x in S):6.1f} against {sum(x['y'] for x in S):5.0f} scored | abs error {mae0:.4f} -> {mae1:.4f} | squared error {sq0:.4f} -> {sq1:.4f} ({100*(sq1-sq0)/sq0:+.1f}%) | better in {sum(bw)} of {len(wk)} weeks")
show(rows, "all")
for pos in ("WR", "TE", "RB"): show([x for x in rows if x["pos"] == pos], pos)
# A team cap or simply a lower level? One multiplier on every receiving-TD projection, picked on the other weeks and scored on the week left out.
def sq(S, g): return sum((g(x) - x["y"]) ** 2 for x in S) / len(S)
grid = [1.0, 0.95, 0.9, 0.875, 0.85, 0.825, 0.8, 0.775, 0.75]; tot = 0.0; picks = []; better = 0
for w in wk:
    tr = [x for x in rows if x["w"] != w]; te = [x for x in rows if x["w"] == w]
    c = min(grid, key=lambda c: sq(tr, lambda x: x["p"] * c)); picks.append(c); tot += sq(te, lambda x: x["p"] * c) * len(te)
    better += sq(te, lambda x: x["p"] * c) < sq(te, lambda x: x["p"]) - 1e-12
print(f"\none multiplier, picked off-week: squared error {sq(rows, lambda x: x['p']):.4f} -> {tot/len(rows):.4f}, better in {better} of {len(wk)} weeks; picked {picks}")
for c in (0.85, 0.825, 0.8):
    print(f"  fixed x{c}: squared error {sq(rows, lambda x: x['p']*c):.4f}, abs error {sum(abs(x['p']*c-x['y']) for x in rows)/len(rows):.4f}, projected {sum(x['p']*c for x in rows):.1f} against {sum(x['y'] for x in rows):.0f}; better in {sum(1 for w in wk if sq([x for x in rows if x['w']==w], lambda x: x['p']*c) < sq([x for x in rows if x['w']==w], lambda x: x['p']) - 1e-12)} of {len(wk)} weeks | by position " + ", ".join(f"{pos} {sum(x['p']*c for x in rows if x['pos']==pos):.0f}/{sum(x['y'] for x in rows if x['pos']==pos):.0f}" for pos in ("WR","TE","RB")))
print(f"  team cap (nothing fitted): squared error {sq(rows, lambda x: x['p']*x['fac']):.4f}, abs error {sum(abs(x['p']*x['fac']-x['y']) for x in rows)/len(rows):.4f}")
# is the team part worth anything beyond the level? the cap against one multiplier with the same total
c0 = sum(x["p"] * x["fac"] for x in rows) / sum(x["p"] for x in rows)
print(f"  one multiplier with the cap's own total (x{c0:.3f}): squared error {sq(rows, lambda x: x['p']*c0):.4f} - the cap's team-by-team part is worth {sq(rows, lambda x: x['p']*c0) - sq(rows, lambda x: x['p']*x['fac']):+.4f}")
