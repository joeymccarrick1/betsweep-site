"""What would in-season man/zone and personnel data be worth? (owner 12/2: "I really want [it]. Let's figure out how to get it".)
The free copy - FTN Data's participation data via nflverse, CC-BY-SA 4.0 - is released after each season, so 2025 is the newest full year.
This tests it the way an in-season feed would be used: for every team-week of 2025 the rates come from the games BEFORE that week, and
each is tried ONE AT A TIME as a correction to a plain projection (the player's own average to date), fitted on the other weeks and
scored on the week left out, against the same fit with the constant alone.
python3 research/manzone_personnel_2025.py PBP_2025.csv.gz PARTICIPATION_2025.csv STATS_PLAYER_WEEK_2025.csv"""
import csv, gzip, re, sys, collections, statistics as st
def f(x):
    try: return float(x)
    except Exception: return 0.0
def count(s, pos): return sum(int(n) for n, p in re.findall(r"(\d+) ([A-Z]+)", s or "") if p in pos)
PART = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8", errors="replace")):
    try: PART[(r["nflverse_game_id"], int(float(r["play_id"])))] = r
    except Exception: pass
DEF = collections.defaultdict(lambda: collections.defaultdict(float)); OFF = collections.defaultdict(lambda: collections.defaultdict(float)); PL = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
TWO_HIGH = ("COVER_2", "COVER_4", "COVER_6", "2_MAN")
with gzip.open(sys.argv[1], "rt", encoding="utf-8", errors="replace") as fh:
    for r in csv.DictReader(fh):
        if r.get("season_type") != "REG" or not r.get("posteam") or not r.get("defteam"): continue
        try: w = int(r["week"]); pid = int(float(r["play_id"]))
        except Exception: continue
        p = PART.get((r["game_id"], pid))
        if p is None: continue
        d, o = DEF[(r["defteam"], w)], OFF[(r["posteam"], w)]; isp = f(r["pass_attempt"]) == 1 or f(r["qb_dropback"]) == 1; isr = f(r["rush_attempt"]) == 1 and not isp
        if not (isp or isr): continue
        dbs = count(p["defense_personnel"], ("CB", "FS", "SS", "S", "DB")); te = count(p["offense_personnel"], ("TE",)); wr = count(p["offense_personnel"], ("WR",)); rb = count(p["offense_personnel"], ("RB", "FB"))
        for a in (d, o):
            a["n"] += 1; a["p11"] += (rb == 1 and te == 1 and wr == 3); a["p12"] += (rb == 1 and te == 2); a["heavy"] += (te + rb >= 3); a["nickel"] += dbs == 5; a["dime"] += dbs >= 6; a["base"] += dbs <= 4
            if isp:
                a["db"] += 1; a["press"] += p["was_pressure"] == "TRUE"
                mz = p["defense_man_zone_type"]; cv = p["defense_coverage_type"]
                if mz: a["tag"] += 1; a["man"] += mz == "MAN_COVERAGE"; a["c1"] += cv == "COVER_1"; a["c3"] += cv == "COVER_3"; a["two"] += cv in TWO_HIGH; a["c0"] += cv == "COVER_0"
            else: a["ru"] += 1; a["box"] += f(p["defenders_in_box"]); a["box8"] += f(p["defenders_in_box"]) >= 8
        rid = r.get("receiver_player_id")
        if isp and rid and p["defense_man_zone_type"] and f(r["pass_attempt"]) == 1:
            k = "man" if p["defense_man_zone_type"] == "MAN_COVERAGE" else "zone"; x = PL[rid][w]; x[k + "_t"] += 1; x[k + "_y"] += f(r.get("receiving_yards") or 0)
def upto(D, team, w, min_games=3):
    ws = [k[1] for k in D if k[0] == team and k[1] < w]
    if len(ws) < min_games: return None
    s = collections.defaultdict(float)
    for x in ws:
        for k, v in D[(team, x)].items(): s[k] += v
    g = lambda a, b: (s[a] / s[b]) if s[b] else None
    return {"man": g("man", "tag"), "c1": g("c1", "tag"), "c3": g("c3", "tag"), "two": g("two", "tag"), "c0": g("c0", "tag"), "press": g("press", "db"), "nickel": g("nickel", "n"), "dime": g("dime", "n"), "base": g("base", "n"),
            "p11": g("p11", "n"), "p12": g("p12", "n"), "heavy": g("heavy", "n"), "box": g("box", "ru"), "box8": g("box8", "ru")}
def split(pid, w):
    s = collections.defaultdict(float)
    for x, v in PL.get(pid, {}).items():
        if x < w:
            for k, n in v.items(): s[k] += n
    if s["man_t"] < 12 or s["zone_t"] < 20: return None
    return s["man_y"] / s["man_t"] - s["zone_y"] / s["zone_t"]
G = collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[3], encoding="utf-8", errors="replace")):
    if r.get("season_type", "REG") != "REG": continue
    try: w = int(r["week"])
    except Exception: continue
    G[r["player_id"]].append({"w": w, "pos": r.get("position"), "tm": r.get("team") or r.get("recent_team"), "opp": r.get("opponent_team"), "recy": f(r.get("receiving_yards")), "rec": f(r.get("receptions")), "tgt": f(r.get("targets")), "ry": f(r.get("rushing_yards")), "car": f(r.get("carries"))})
league = collections.defaultdict(list)
S = []
for pid, gs in G.items():
    gs.sort(key=lambda g: g["w"])
    for i, g in enumerate(gs):
        prev = gs[:i]
        if len(prev) < 4 or g["w"] < 5: continue
        od, oo = upto(DEF, g["opp"], g["w"]), upto(OFF, g["tm"], g["w"])
        if not od or not oo or od["man"] is None: continue
        avg = lambda k: sum(x[k] for x in prev) / len(prev)
        S.append({"w": g["w"], "pos": g["pos"], "p": {k: avg(k) for k in ("recy", "rec", "ry")}, "a": {k: g[k] for k in ("recy", "rec", "ry")}, "tgt": avg("tgt"), "car": avg("car"), "od": od, "oo": oo, "sp": split(pid, g["w"])})
wk = sorted({x["w"] for x in S}); mman = st.mean(x["od"]["man"] for x in S)
print(f"{len(S)} player-weeks, Weeks {wk[0]}-{wk[-1]} of 2025; the average defence played man on {100*mman:.1f}% of tagged dropbacks (spread across defences {100*min(x['od']['man'] for x in S):.0f}% to {100*max(x['od']['man'] for x in S):.0f}%)")
def lowo(rows):
    base = new = 0.0; better = 0; bs = []
    for w in wk:
        tr = [r for r in rows if r[0] != w]; te = [r for r in rows if r[0] == w]
        if not tr or not te: continue
        xs = [r[2] for r in tr]; ys = [r[3] - r[1] for r in tr]; mx, my = sum(xs) / len(xs), sum(ys) / len(ys); vx = sum((v - mx) ** 2 for v in xs)
        b = sum((xs[i] - mx) * (ys[i] - my) for i in range(len(xs))) / vx if vx > 0 else 0.0; a = my - b * mx; bs.append(b)
        e1 = sum(abs(r[1] + a + b * r[2] - r[3]) for r in te); e00 = sum(abs(r[1] + my - r[3]) for r in te); base += e00; new += e1; better += e1 < e00 - 1e-9
    n = len(rows); return base / n, new / n, better, st.mean(bs) if bs else 0.0
FE = [("opponent's man-coverage rate", lambda x: x["od"]["man"]), ("opponent's Cover 1 rate", lambda x: x["od"]["c1"]), ("opponent's Cover 3 rate", lambda x: x["od"]["c3"]), ("opponent's two-high rate (Cover 2, 4, 6, 2-Man)", lambda x: x["od"]["two"]),
      ("opponent's Cover 0 rate", lambda x: x["od"]["c0"]), ("opponent's pressure rate (charted)", lambda x: x["od"]["press"]), ("opponent in nickel", lambda x: x["od"]["nickel"]), ("opponent in dime", lambda x: x["od"]["dime"]), ("opponent in base", lambda x: x["od"]["base"]),
      ("own team's 11-personnel rate", lambda x: x["oo"]["p11"]), ("own team's 12-personnel rate", lambda x: x["oo"]["p12"]), ("own team's heavy rate (3+ TE/RB)", lambda x: x["oo"]["heavy"]), ("opponent's average box", lambda x: x["od"]["box"]), ("opponent's 8-man box rate", lambda x: x["od"]["box8"]),
      ("his man-minus-zone yards per target x opponent's man rate above average", lambda x: None if x["sp"] is None else x["sp"] * (x["od"]["man"] - mman))]
for stat, lab, sel in (("recy", "WR receiving yards (4+ targets a game)", lambda x: x["pos"] == "WR" and x["tgt"] >= 4), ("recy", "TE receiving yards (3+ targets)", lambda x: x["pos"] == "TE" and x["tgt"] >= 3),
                       ("rec", "WR/TE receptions", lambda x: x["pos"] in ("WR", "TE") and x["tgt"] >= 3), ("recy", "RB receiving yards (2+ targets)", lambda x: x["pos"] == "RB" and x["tgt"] >= 2), ("ry", "RB rushing yards (8+ carries)", lambda x: x["pos"] == "RB" and x["car"] >= 8)):
    X = [x for x in S if sel(x)]; out = []
    for nm, fn in FE:
        rows = [(x["w"], x["p"][stat], fn(x), x["a"][stat]) for x in X if fn(x) is not None]
        if len(rows) < 150: continue
        b0, b1, better, slope = lowo(rows); out.append((100 * (b1 - b0) / b0, nm, better, slope, len(rows)))
    print(f"\n  {lab}: {len(X)} player-weeks; held-out abs error change against the plain projection, each rate alone (negative = better)")
    for chg, nm, better, slope, n in sorted(out):
        print(f"     {chg:+6.2f}%  {nm:72s} better in {better:2d} of {len(wk)} weeks, slope {slope:+8.2f}  (n={n})")
