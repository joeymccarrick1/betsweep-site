"""Do the rates on the 'In the trenches' block move a projection? Every rate the block shows (scheme.py), built for each week from the
games before it, tried ONE AT A TIME as a correction to the frozen pre-kickoff projection: residual = a + b x rate, fitted on the other
weeks and scored on the week left out, against the same fit with the constant alone. The note under the block quotes this result.
python3 research/scheme_legs.py IN_DIR SNAPSHOTS.json"""
import json, os, sys, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scheme
def f(x):
    try: return float(x)
    except Exception: return 0.0
Wk = scheme.weekly(sys.argv[1], download=False); snap = json.load(open(sys.argv[2])); H = snap[0]; I = {h: i for i, h in enumerate(H)}; ROLL = {}; S = []
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE" or r[I["Has Stat Row"]] != "TRUE": continue
    w = int(r[I["Week"]]); R = ROLL.get(w) or ROLL.setdefault(w, scheme.rollup(Wk, w)); T = R["teams"]; tm, op = scheme._t(r[I["Team"]]), scheme._t(r[I["Opp"]])
    if tm not in T or op not in T: continue
    S.append({"w": w, "pos": r[I["Pos"]], "p": {k: f(r[I[c]]) for k, c in (("py", "Proj Pass Yds"), ("ptd", "Proj Pass TD"), ("ry", "Proj Rush Yds"), ("rec", "Proj Rec"), ("recy", "Proj Rec Yds"))},
              "a": {k: f(r[I[c]]) for k, c in (("py", "Act Pass Yds"), ("ptd", "Act Pass TD"), ("ry", "Act Rush Yds"), ("rec", "Act Rec"), ("recy", "Act Rec Yds"))}, "oo": T[tm]["o"], "od": T[op]["d"]})
wk = sorted({x["w"] for x in S}); print(f"{len(S)} player-weeks with both sides' rates on file, Weeks {wk[0]}-{wk[-1]}")
def lowo(rows):
    base = new = 0.0; better = 0; bs = []
    for w in wk:
        tr = [r for r in rows if r[0] != w]; te = [r for r in rows if r[0] == w]
        if not tr or not te: continue
        xs = [r[2] for r in tr]; ys = [r[3] - r[1] for r in tr]; mx, my = sum(xs) / len(xs), sum(ys) / len(ys); vx = sum((v - mx) ** 2 for v in xs)
        b = sum((xs[i] - mx) * (ys[i] - my) for i in range(len(xs))) / vx if vx > 0 else 0.0; a = my - b * mx; bs.append(b)
        e1 = sum(abs(r[1] + a + b * r[2] - r[3]) for r in te); e00 = sum(abs(r[1] + my - r[3]) for r in te); base += e00; new += e1; better += e1 < e00 - 1e-9
    n = len(rows); return base / n, new / n, better, st.mean(bs) if bs else 0.0
OWN = [("home", "own: sacked, hit or flushed"), ("sack", "own: sacks taken"), ("blitz", "own: blitz faced"), ("dsucc", "own: successful dropbacks"), ("rsucc", "own: successful runs"), ("box8", "own: 8+ box faced"),
       ("wr", "own: receivers on the field"), ("te", "own: tight ends on the field"), ("rb", "own: backs on the field"), ("neu", "own: neutral pass rate"), ("pa", "own: play action"), ("gun", "own: shotgun"),
       ("motion", "own: motion"), ("nh", "own: no huddle"), ("screen", "own: screens"), ("rpo", "own: RPO")]
OPP = [("home", "opponent: gets home"), ("sack", "opponent: sacks made"), ("blitz", "opponent: blitz sent"), ("dsucc", "opponent: successful dropbacks allowed"), ("rsucc", "opponent: successful runs allowed"),
       ("box8", "opponent: 8+ box used"), ("dbk", "opponent: defensive backs on the field")]
FE = [(lab, (lambda k: lambda x: x["oo"].get(k))(k)) for k, lab in OWN] + [(lab, (lambda k: lambda x: x["od"].get(k))(k)) for k, lab in OPP] + \
     [("own allowed + opponent's got-home rate", lambda x: None if x["oo"].get("home") is None or x["od"].get("home") is None else x["oo"]["home"] + x["od"]["home"])]
worst = 0.0; allres = []
for stat, lab, poss, floor in (("py", "QB passing yards", ("QB",), 150), ("ptd", "QB passing TDs", ("QB",), 0.8), ("ry", "QB rushing yards", ("QB",), 5), ("recy", "WR/TE receiving yards", ("WR", "TE"), 15),
                               ("rec", "WR/TE receptions", ("WR", "TE"), 1.5), ("recy", "RB receiving yards", ("RB",), 8), ("ry", "RB rushing yards", ("RB",), 15)):
    X = [x for x in S if x["pos"] in poss and x["p"][stat] >= floor]; out = []
    for nm, fn in FE:
        rows = [(x["w"], x["p"][stat], fn(x), x["a"][stat]) for x in X if fn(x) is not None]
        if len(rows) < 60: continue
        b0, b1, better, slope = lowo(rows); out.append((100 * (b1 - b0) / b0, nm, better, slope, len(rows))); allres.append((100 * (b1 - b0) / b0, lab, nm, better))
    print(f"\n  {lab}: {len(X)} player-weeks; held-out abs error change, each rate alone (negative = better); the five best and the worst")
    for chg, nm, better, slope, n in sorted(out)[:5] + sorted(out)[-1:]:
        print(f"     {chg:+6.2f}%  {nm:44s} better in {better} of {len(wk)} weeks, slope {slope:+8.2f}")
allres.sort(); print(f"\n{len(allres)} rate-and-stat pairs tried; best {allres[0][0]:+.2f}% ({allres[0][2]} on {allres[0][1]}, better in {allres[0][3]} of {len(wk)} weeks); "
                     f"{sum(1 for a in allres if a[0] <= -2)} improved the error by 2% or more; {sum(1 for a in allres if a[0] <= -1 and a[3] >= 6)} improved it by 1%+ in at least 6 of {len(wk)} weeks")
