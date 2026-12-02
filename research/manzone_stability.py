"""How steady is a defence's man-coverage rate? Two questions the owner's decision turns on:
(1) does last season's rate (free, released after the season) stand in for this season's? -> team rate 2024 against 2025;
(2) once in-season data is flowing, how many games until a team's rate can be trusted? -> first N games against the rest of the season.
Charted coverage: FTN Data via nflverse (CC-BY-SA 4.0). python3 -I research/manzone_stability.py PARTICIPATION_2024.csv PARTICIPATION_2025.csv"""
import csv, sys, collections, statistics as st
def corr(a, b):
    ma, mb = st.mean(a), st.mean(b); va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return sum((a[i] - ma) * (b[i] - mb) for i in range(len(a))) / (va * vb) ** 0.5 if va and vb else 0.0
def load(path):
    D = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0, 0]))     # team -> week -> [tagged, man, cover1, cover3, two-high]
    for r in csv.DictReader(open(path, encoding="utf-8", errors="replace")):
        mz = r["defense_man_zone_type"]; g = r["nflverse_game_id"].split("_")
        if not mz or len(g) != 4 or not r["possession_team"]: continue
        try: wk = int(g[1])
        except Exception: continue
        if wk > 18: continue
        d = g[2] if r["possession_team"] == g[3] else g[3] if r["possession_team"] == g[2] else None
        if not d: continue
        x = D[d][wk]; cv = r["defense_coverage_type"]; x[0] += 1; x[1] += mz == "MAN_COVERAGE"; x[2] += cv == "COVER_1"; x[3] += cv == "COVER_3"; x[4] += cv in ("COVER_2", "COVER_4", "COVER_6", "2_MAN")
    return D
def rate(D, team, weeks, i):
    n = sum(D[team][w][0] for w in weeks if w in D[team]); return sum(D[team][w][i] for w in weeks if w in D[team]) / n if n else None
A, B = load(sys.argv[1]), load(sys.argv[2]); teams = sorted(set(A) & set(B)); allw = range(1, 19)
print(f"{len(teams)} defences with charted coverage in both seasons")
for lab, i in (("man-coverage rate", 1), ("Cover 1 rate", 2), ("Cover 3 rate", 3), ("two-high rate", 4)):
    a = [rate(A, t, allw, i) for t in teams]; b = [rate(B, t, allw, i) for t in teams]
    ma, mb = st.mean(a), st.mean(b); gap = [abs((a[k] - ma) - (b[k] - mb)) for k in range(len(teams))]      # each season against its own league average: the charting's level moved between the two files
    top = sorted(range(len(teams)), key=lambda k: -a[k])[:8]; top_b = set(sorted(range(len(teams)), key=lambda k: -b[k])[:8])
    print(f"   {lab:18s} league average {100*ma:.1f}% in 2024, {100*mb:.1f}% in 2025; team by team r = {corr(a, b):+.2f}; against its season's average a team moved {100*st.mean(gap):.1f} points (largest {100*max(gap):.0f}); {sum(k in top_b for k in top)} of 2024's top 8 were top 8 again; 2025 spread {100*min(b):.0f}% to {100*max(b):.0f}%")
print("  within 2025: a defence's rate over its first N games against its rate over the rest of the season")
for n in (2, 3, 4, 6, 8):
    out = []
    for lab, i in (("man", 1), ("Cover 1", 2), ("Cover 3", 3), ("two-high", 4)):
        xs, ys = [], []
        for t in sorted(B):
            ws = sorted(B[t]); 
            if len(ws) < n + 4: continue
            x, y = rate(B, t, ws[:n], i), rate(B, t, ws[n:], i)
            if x is not None and y is not None: xs.append(x); ys.append(y)
        out.append(f"{lab} r = {corr(xs, ys):+.2f}")
    print(f"     first {n} games: " + ", ".join(out))
