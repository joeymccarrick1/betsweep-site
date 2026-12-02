"""Which in-season stand-in for 'pressure' is closest to the charted flag? The charted was_pressure flag (FTN Data via nflverse) comes
out only after a season; in season we have the play-by-play (sack, QB hit, scramble) and FTN's weekly charting (out of pocket, throwaway).
On 2025, where both exist, this compares each stand-in with the charted rate - offences and defences, by team-season and by team-game.
python3 -I research/pressure_proxy.py PBP_2025.csv.gz FTN_CHARTING_2025.csv PARTICIPATION_2025.csv"""
import csv, gzip, sys, collections, statistics as st
def f(x):
    try: return float(x)
    except Exception: return 0.0
def corr(a, b):
    ma, mb = st.mean(a), st.mean(b); va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return sum((a[i] - ma) * (b[i] - mb) for i in range(len(a))) / (va * vb) ** 0.5 if va and vb else 0.0
T = lambda v: str(v).strip().upper() in ("TRUE", "1", "1.0")
FTN = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8", errors="replace")):
    try: FTN[(r["nflverse_game_id"], int(float(r["nflverse_play_id"])))] = r
    except Exception: pass
PART = {}
for r in csv.DictReader(open(sys.argv[3], encoding="utf-8", errors="replace")):
    try: PART[(r["nflverse_game_id"], int(float(r["play_id"])))] = r["was_pressure"]
    except Exception: pass
DEFS = {"sack or hit": lambda r, c: f(r["sack"]) == 1 or f(r["qb_hit"]) == 1,
        "sack, hit or scramble": lambda r, c: f(r["sack"]) == 1 or f(r["qb_hit"]) == 1 or f(r["qb_scramble"]) == 1,
        "sack, hit, scramble or throwaway": lambda r, c: f(r["sack"]) == 1 or f(r["qb_hit"]) == 1 or f(r["qb_scramble"]) == 1 or T(c["is_throw_away"]),
        "sack, hit, scramble, throwaway or out of pocket": lambda r, c: f(r["sack"]) == 1 or f(r["qb_hit"]) == 1 or f(r["qb_scramble"]) == 1 or T(c["is_throw_away"]) or T(c["is_qb_out_of_pocket"]),
        "the same, out of pocket only when not play action": lambda r, c: f(r["sack"]) == 1 or f(r["qb_hit"]) == 1 or f(r["qb_scramble"]) == 1 or T(c["is_throw_away"]) or (T(c["is_qb_out_of_pocket"]) and not T(c["is_play_action"]))}
G = collections.defaultdict(lambda: collections.defaultdict(float)); play = collections.defaultdict(lambda: [0, 0, 0, 0])
with gzip.open(sys.argv[1], "rt", encoding="utf-8", errors="replace") as fh:
    for r in csv.DictReader(fh):
        if r.get("season_type") != "REG" or f(r["qb_dropback"]) != 1 or f(r.get("qb_spike")) == 1 or r.get("play_type") not in ("pass", "run"): continue
        k = (r["game_id"], int(float(r["play_id"]))); c = FTN.get(k); wp = PART.get(k)
        if c is None or wp not in ("TRUE", "FALSE"): continue
        truth = wp == "TRUE"
        for side, team in (("o", r["posteam"]), ("d", r["defteam"])):
            g = G[(side, team, r["game_id"])]; g["n"] += 1; g["truth"] += truth
            for nm, fn in DEFS.items(): g[nm] += fn(r, c)
        for nm, fn in DEFS.items():
            x = fn(r, c); p = play[nm]; p[0] += x and truth; p[1] += x and not truth; p[2] += (not x) and truth; p[3] += (not x) and (not truth)
n = sum(g["n"] for k, g in G.items() if k[0] == "o"); tr = sum(g["truth"] for k, g in G.items() if k[0] == "o")
print(f"{int(n)} dropbacks of 2025 with both the weekly charting and the charted pressure flag; charted pressure on {100*tr/n:.1f}%")
for nm in DEFS:
    p = play[nm]; out = [f"flags {100*(p[0]+p[1])/n:.1f}% of dropbacks; catches {100*p[0]/(p[0]+p[2]):.0f}% of charted pressures; {100*p[0]/(p[0]+p[1]):.0f}% of its flags are charted pressures"]
    for side, lab in (("o", "offences"), ("d", "defences")):
        teams = collections.defaultdict(lambda: collections.defaultdict(float)); ga, gb = [], []
        for (s, t, gid), g in G.items():
            if s != side: continue
            ga.append(g[nm] / g["n"]); gb.append(g["truth"] / g["n"])
            for k in ("n", "truth", nm): teams[t][k] += g[k]
        ta = [v[nm] / v["n"] for v in teams.values()]; tb = [v["truth"] / v["n"] for v in teams.values()]
        ra = sorted(range(len(ta)), key=lambda i: -ta[i]); rb = sorted(range(len(tb)), key=lambda i: -tb[i]); top = len(set(ra[:8]) & set(rb[:8]))
        out.append(f"{lab}: r = {corr(ta, tb):.2f} by team-season, {corr(ga, gb):.2f} by game, {top} of the charted top 8 in its top 8")
    print(f"  {nm}\n      " + "\n      ".join(out))
