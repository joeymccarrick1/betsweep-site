"""Can personnel groupings be had IN SEASON without the charted file? Snap counts say how many snaps each player played, so
(snaps by a team's wide receivers) / (the team's offensive snaps) is the average number of receivers on the field, and the same
for tight ends, backs and defensive backs. This checks that against 2025's charted personnel (FTN Data via nflverse), team by team
and game by game. Note: nflverse's snap counts are sourced from Pro Football Reference - the open licensing question already flagged.
python3 research/personnel_from_snaps.py PBP_2025.csv.gz PARTICIPATION_2025.csv SNAP_COUNTS_2025.csv"""
import csv, gzip, re, sys, collections, statistics as st
def f(x):
    try: return float(x)
    except Exception: return 0.0
def count(s, pos): return sum(int(n) for n, p in re.findall(r"(\d+) ([A-Z]+)", s or "") if p in pos)
def corr(a, b):
    ma, mb = st.mean(a), st.mean(b); va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return sum((a[i] - ma) * (b[i] - mb) for i in range(len(a))) / (va * vb) ** 0.5 if va and vb else 0.0
PART = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8", errors="replace")):
    try: PART[(r["nflverse_game_id"], int(float(r["play_id"])))] = r
    except Exception: pass
CH = collections.defaultdict(lambda: collections.defaultdict(float))        # (team, game, side) -> charted sums
with gzip.open(sys.argv[1], "rt", encoding="utf-8", errors="replace") as fh:
    for r in csv.DictReader(fh):
        if r.get("season_type") != "REG" or not r.get("posteam") or not r.get("defteam"): continue
        try: pid = int(float(r["play_id"]))
        except Exception: continue
        p = PART.get((r["game_id"], pid))
        if p is None or not p["offense_personnel"]: continue
        if not (f(r["pass_attempt"]) == 1 or f(r["qb_dropback"]) == 1 or f(r["rush_attempt"]) == 1): continue
        wr = count(p["offense_personnel"], ("WR",)); te = count(p["offense_personnel"], ("TE",)); rb = count(p["offense_personnel"], ("RB", "FB")); dbs = count(p["defense_personnel"], ("CB", "FS", "SS", "S", "DB"))
        o = CH[(r["posteam"], r["game_id"], "o")]; o["n"] += 1; o["wr"] += wr; o["te"] += te; o["rb"] += rb; o["p11"] += (rb == 1 and te == 1 and wr == 3); o["p12"] += (rb == 1 and te == 2); o["wr3"] += wr >= 3; o["te2"] += te >= 2
        d = CH[(r["defteam"], r["game_id"], "d")]; d["n"] += 1; d["db"] += dbs; d["nickel"] += dbs == 5; d["dime"] += dbs >= 6; d["base"] += dbs <= 4; d["db5"] += dbs >= 5
SN = collections.defaultdict(lambda: collections.defaultdict(float))        # (team, game) -> snap sums
for r in csv.DictReader(open(sys.argv[3], encoding="utf-8", errors="replace")):
    if r.get("game_type") != "REG": continue
    k = (r["team"], r["game_id"]); s = SN[k]; pos = r["position"]; o, d = f(r["offense_snaps"]), f(r["defense_snaps"])
    s["ot"] += o / 11.0; s["dt"] += d / 11.0                                # eleven men a snap, so a team's snaps are its players' snaps over eleven
    if pos == "WR": s["wr"] += o
    if pos == "TE": s["te"] += o
    if pos in ("RB", "FB", "HB"): s["rb"] += o
    if pos in ("CB", "S", "FS", "SS", "DB"): s["db"] += d
G = []; T = collections.defaultdict(lambda: collections.defaultdict(float))
for (team, gid), s in SN.items():
    o, d = CH.get((team, gid, "o")), CH.get((team, gid, "d"))
    if not o or not d or not s["ot"] or not s["dt"]: continue
    row = {"swr": s["wr"] / s["ot"], "ste": s["te"] / s["ot"], "srb": s["rb"] / s["ot"], "sdb": s["db"] / s["dt"], "cwr": o["wr"] / o["n"], "cte": o["te"] / o["n"], "crb": o["rb"] / o["n"], "cdb": d["db"] / d["n"],
           "p11": o["p11"] / o["n"], "p12": o["p12"] / o["n"], "wr3": o["wr3"] / o["n"], "te2": o["te2"] / o["n"], "nickel": d["nickel"] / d["n"], "dime": d["dime"] / d["n"], "db5": d["db5"] / d["n"], "base": d["base"] / d["n"]}
    G.append(row)
    for k, v in row.items(): T[team][k] += v
    T[team]["g"] += 1
TS = [{k: v / t["g"] for k, v in t.items() if k != "g"} for t in T.values()]
print(f"{len(G)} team-games and {len(TS)} teams of 2025 with both charted personnel and snap counts")
for lab, a, b in (("receivers on the field per snap (snaps) vs charted average", "swr", "cwr"), ("tight ends per snap vs charted average", "ste", "cte"), ("backs per snap vs charted average", "srb", "crb"), ("defensive backs per snap vs charted average", "sdb", "cdb"),
                  ("receivers per snap vs charted 3+ receiver rate", "swr", "wr3"), ("receivers per snap vs charted 11-personnel rate", "swr", "p11"), ("tight ends per snap vs charted 2+ tight end rate", "ste", "te2"), ("tight ends per snap vs charted 12-personnel rate", "ste", "p12"),
                  ("defensive backs per snap vs charted 5+ DB rate (nickel or lighter)", "sdb", "db5"), ("defensive backs per snap vs charted dime rate", "sdb", "dime"), ("defensive backs per snap vs charted base rate", "sdb", "base")):
    ga, gb = [x[a] for x in G], [x[b] for x in G]; ta, tb = [x[a] for x in TS], [x[b] for x in TS]
    print(f"   {lab:70s} r = {corr(ga, gb):+.3f} by game, {corr(ta, tb):+.3f} by team-season   (means {st.mean(ga):.2f} vs {st.mean(gb):.2f})")
# how many teams would be ranked in the same third of the league either way
def thirds(vals):
    o = sorted(range(len(vals)), key=lambda i: vals[i]); t = [0] * len(vals)
    for rank, i in enumerate(o): t[i] = rank * 3 // len(vals)
    return t
for lab, a, b in (("3+ receiver sets", "swr", "wr3"), ("2+ tight end sets", "ste", "te2"), ("nickel or lighter", "sdb", "db5")):
    x, y = thirds([t[a] for t in TS]), thirds([t[b] for t in TS]); print(f"   {lab}: {sum(x[i] == y[i] for i in range(len(TS)))} of {len(TS)} teams land in the same third of the league by snaps as by charting; {sum(abs(x[i] - y[i]) == 2 for i in range(len(TS)))} flip from top third to bottom")
