"""Do the form and usage flags point the right way? (owner 12/1, on the saved slip rule "check whether his trend is going down":
"Let's follow the data".) flags.py puts a GOOD flag on a player whose last three games ran 25%+ over his season (Hot L3, <volume> up)
and a BAD one - three risk points - when they ran 25%+ under (Cold L3, <volume> down). This rebuilds those four flags for every
player-week from the game log, exactly as flags.py computes them (4+ games, season average of 15+ yards / 3+ looks), and grades every
frozen FanDuel leg, Weeks 6-12, against the price: hit rate, the fair rate the price implied (implied / 1.045), units a leg, by week.
python3 research/form_flags_grade.py LEGSNAPS.json GAMELOG.json"""
import json, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
MAIN = {"QB": "Pass Yds", "RB": "Rush Yds", "WR": "Rec Yds", "TE": "Rec Yds"}; VOL = {"QB": "Pass Att", "RB": "Rush Att", "WR": "Targets", "TE": "Targets"}
def num(x):
    try: return float(x)
    except Exception: return 0.0
G = json.load(open(sys.argv[2]))["values"]; GH = {h: i for i, h in enumerate(G[0])}; by = collections.defaultdict(list)
for r in G[1:]:
    r = r + [""] * (len(G[0]) - len(r))
    try: w = int(float(r[GH["Week"]]))
    except Exception: continue
    by[calib.pkey(r[GH["Player"]])].append((w, r[GH["Pos"]], {c: num(r[GH[c]]) for c in ("Pass Yds", "Rush Yds", "Rec Yds", "Pass Att", "Rush Att", "Targets")}))
def flags_for(key, week):
    gs = sorted([g for g in by.get(key, []) if g[0] < week]); out = set()
    if len(gs) < 4: return None
    pos = gs[-1][1]
    if pos not in MAIN: return None
    avg = lambda L, c: sum(g[2][c] for g in L) / len(L)
    sa, l3 = avg(gs, MAIN[pos]), avg(gs[-3:], MAIN[pos])
    if sa >= 15:
        d = (l3 - sa) / sa
        if d >= 0.25: out.add("Hot L3")
        elif d <= -0.25: out.add("Cold L3")
    va, v3 = avg(gs, VOL[pos]), avg(gs[-3:], VOL[pos])
    if va >= 3:
        d = (v3 - va) / va
        if d >= 0.25: out.add("Volume up")
        elif d <= -0.25: out.add("Volume down")
    return out or {"none of the four"}
V = json.load(open(sys.argv[1]))["values"]; H = V[0]; I = {h: i for i, h in enumerate(H)}; L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Result"]] not in ("HIT", "MISS") or str(r[I["Market"]]).startswith("Under") or r[I["Market"]] in ("First TD",): continue
    try:
        w = int(r[I["Week"]]); o = float(r[I["FanDuel odds"]]); bk = float(r[I["Book implied %"]]); raw = float(r[I["Raw model %"]] or r[I["Model % (hist-adj)"]])
        ln = float(r[I["Line (X+)"]]) if r[I["Line (X+)"]] else None; pj = float(r[I["Projection"]]) if r[I["Projection"]] else None
    except Exception: continue
    F = flags_for(calib.pkey(r[I["Player"]]), w)
    if F is None: continue
    L.append({"w": w, "pl": r[I["Player"]], "m": r[I["Market"]], "F": F, "y": 1 if r[I["Result"]] == "HIT" else 0, "o": o, "fair": bk / 1.045, "sh": calib.shown(raw, bk, r[I["Market"]], line=ln, proj=pj)})
wk = sorted({x["w"] for x in L}); pay = lambda x: (x["o"] / 100 if x["o"] > 0 else 100 / -x["o"]) if x["y"] else -1
print(f"{len(L)} graded over legs with 4+ earlier games, {len({(x['w'], x['pl']) for x in L})} player-weeks, Weeks {wk[0]}-{wk[-1]}")
def table(S, title):
    print(f"\n{title}: {len(S)} legs")
    for f in ("Hot L3", "Volume up", "none of the four", "Volume down", "Cold L3"):
        T = [x for x in S if f in x["F"]]
        if len(T) < 30: print(f"   {f:17s} n={len(T)} (too few)"); continue
        gap = [(sum(x["y"] for x in T if x["w"] == w) - sum(x["fair"] for x in T if x["w"] == w)) / max(1, sum(1 for x in T if x["w"] == w)) for w in wk if any(x["w"] == w for x in T)]
        print(f"   {f:17s} n={len(T):5d} pw={len({(x['w'], x['pl']) for x in T}):4d} | hit {100*sum(x['y'] for x in T)/len(T):5.1f} fair {100*sum(x['fair'] for x in T)/len(T):5.1f} shown {100*sum(x['sh'] for x in T)/len(T):5.1f} | "
              f"hit-fair {100*(sum(x['y'] for x in T)-sum(x['fair'] for x in T))/len(T):+5.1f} | units/leg {100*sum(pay(x) for x in T)/len(T):+6.1f} | weeks over fair {sum(1 for g in gap if g > 0)} of {len(gap)} | by week {' '.join(f'{100*g:+.0f}' for g in gap)}")
table(L, "ALL over legs")
table([x for x in L if x["m"] in ("Receiving Yards", "Receptions", "Longest Reception")], "Receiving legs (yards, catches, longest)")
table([x for x in L if x["m"] in ("Rushing Yards", "Rush + Rec Yards", "Rushing Attempts")], "Rushing legs")
table([x for x in L if x["m"] in ("Passing Yards", "Passing TDs", "Completions", "Pass Attempts")], "Passing legs")
table([x for x in L if x["m"] == "Anytime TD"], "Anytime TD")
table([x for x in L if x["o"] <= -180], "Floor legs (-180 or shorter)")
# the same by player-week (one vote per player a week, however many rungs FanDuel listed for him), with a standard error
import math
print("\nBy player-week (mean of each player-week's hit-minus-fair):")
for title, S in (("ALL over legs", L), ("Receiving legs", [x for x in L if x["m"] in ("Receiving Yards", "Receptions", "Longest Reception")]), ("Anytime TD", [x for x in L if x["m"] == "Anytime TD"])):
    print(f"  {title}")
    for f in ("Hot L3", "Volume up", "none of the four", "Volume down", "Cold L3"):
        pw = collections.defaultdict(list)
        for x in S:
            if f in x["F"]: pw[(x["w"], x["pl"])].append(x["y"] - x["fair"])
        v = [sum(a) / len(a) for a in pw.values()]
        if len(v) < 30: continue
        m = sum(v) / len(v); se = math.sqrt(sum((a - m) ** 2 for a in v) / (len(v) - 1) / len(v))
        wkm = [sum(sum(a) / len(a) for (w2, _), a in pw.items() if w2 == w) / max(1, sum(1 for (w2, _) in pw if w2 == w)) for w in wk]
        print(f"     {f:17s} player-weeks {len(v):4d} | hit-fair {100*m:+5.1f} (se {100*se:.1f}) | weeks under fair {sum(1 for g in wkm if g < 0)} of {len(wkm)}")
