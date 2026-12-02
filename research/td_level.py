"""Are the touchdown model's two levels right? (owner 12/1: "Let's follow the data".) The sheet's TD Opportunity Model turns usage by
field zone into expected rushing TDs (Settings B185-B187, B191) and receiving TDs (B188-B190, B192), rates fitted on 2024-25. Frozen
pre-kickoff projections, Weeks 5-12, against what was scored, for players who played: totals by position, then ONE multiplier for each
side picked on the other weeks and scored on the week left out.
python3 research/td_level.py SNAPSHOTS.json GAMELOG.json"""
import json, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
def f(x):
    try: return float(x)
    except Exception: return 0.0
snap = json.load(open(sys.argv[1])); H = snap[0]; I = {h: i for i, h in enumerate(H)}
G = json.load(open(sys.argv[2]))["values"]; GH = {h: i for i, h in enumerate(G[0])}; ACT = {}
for r in G[1:]:
    r = r + [""] * (len(G[0]) - len(r))
    try: ACT[(int(float(r[GH["Week"]])), calib.pkey(r[GH["Player"]]))] = (f(r[GH["Rush TD"]]), f(r[GH["Rec TD"]]))
    except Exception: pass
R = []
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE" or r[I["Pos"]] not in ("RB", "WR", "TE", "QB"): continue
    w = int(r[I["Week"]]); a = ACT.get((w, calib.pkey(r[I["Player"]])))
    if a is None: continue
    R.append({"w": w, "pos": r[I["Pos"]], "pr": f(r[I["Proj Rush TD"]]) if "Proj Rush TD" in I else 0.0, "pc": f(r[I["Proj Rec TD"]]) if "Proj Rec TD" in I else 0.0, "ar": a[0], "ac": a[1]})
wk = sorted({x["w"] for x in R}); print(f"{len(R)} player-weeks who played, Weeks {wk[0]}-{wk[-1]}")
for pos in ("RB", "WR", "TE", "QB"):
    S = [x for x in R if x["pos"] == pos]
    print(f"  {pos}: rushing TDs projected {sum(x['pr'] for x in S):6.1f} scored {sum(x['ar'] for x in S):4.0f} | receiving TDs projected {sum(x['pc'] for x in S):6.1f} scored {sum(x['ac'] for x in S):4.0f} | by week rush (proj-scored) {' '.join(f'{sum(x['pr'] for x in S if x['w']==w)-sum(x['ar'] for x in S if x['w']==w):+.0f}' for w in wk)} | rec {' '.join(f'{sum(x['pc'] for x in S if x['w']==w)-sum(x['ac'] for x in S if x['w']==w):+.0f}' for w in wk)}")
def sq(S, g): return sum(g(x) ** 2 for x in S) / len(S)
def one(S, p, a, title, grid):
    tot = 0.0; picks = []; better = 0
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        c = min(grid, key=lambda c: sq(tr, lambda x: x[p] * c - x[a])); picks.append(c); tot += sq(te, lambda x: x[p] * c - x[a]) * len(te); better += sq(te, lambda x: x[p] * c - x[a]) < sq(te, lambda x: x[p] - x[a]) - 1e-12
    print(f"  {title}: squared error {sq(S, lambda x: x[p] - x[a]):.4f} -> {tot/len(S):.4f} off-week, better in {better} of {len(wk)} weeks; picked {picks}; projected x1 {sum(x[p] for x in S):.0f} against {sum(x[a] for x in S):.0f} scored")
one([x for x in R if x["pos"] in ("RB", "WR", "TE")], "pc", "ac", "receiving TDs, RB+WR+TE, one multiplier", [1.0, 0.95, 0.9, 0.875, 0.85, 0.825, 0.8, 0.775, 0.75])
one([x for x in R if x["pos"] == "RB"], "pr", "ar", "rushing TDs, RB, one multiplier", [0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3])
one([x for x in R if x["pos"] == "RB"], "pc", "ac", "receiving TDs, RB only", [1.0, 0.9, 0.8, 0.7, 0.6, 0.5])
one([x for x in R if x["pos"] in ("WR", "TE")], "pc", "ac", "receiving TDs, WR+TE only", [1.0, 0.95, 0.9, 0.875, 0.85, 0.825, 0.8, 0.775, 0.75])
