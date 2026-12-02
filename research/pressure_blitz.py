"""Pressure, blitz and formation tendencies as projection inputs (owner 12/2: "I really want [them]. Let's figure out how to get it").
Sources we may use: nflverse play-by-play (sacks, QB hits, scrambles, EPA, success) and FTN Data's charting via nflverse (blitzers,
pass rushers, box count, play action, out of pocket, throwaways; CC-BY-SA 4.0, credit "FTN Data via nflverse", charted within 48 hours).
For every team-week the rates are built from the games BEFORE that week (3+ games), so nothing here has seen the game it is tested on.
Each rate is then tried ONE AT A TIME as a correction to the frozen pre-kickoff projection, Weeks 5-12: residual = a + b x rate, fitted
on the other weeks, scored on the week left out, against the same fit with the constant alone (so a rate gets no credit for plain bias).
python3 research/pressure_blitz.py PBP.csv.gz FTN.csv SNAPSHOTS.json"""
import csv, gzip, json, sys, collections, statistics as st
def f(x):
    try: return float(x)
    except Exception: return 0.0
FTN = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8", errors="replace")):
    try: FTN[(r["nflverse_game_id"], int(float(r["nflverse_play_id"])))] = r
    except Exception: pass
T = lambda v: str(v).strip().upper() in ("TRUE", "1", "1.0")
OFF = collections.defaultdict(lambda: collections.defaultdict(float)); DEF = collections.defaultdict(lambda: collections.defaultdict(float)); matched = total = 0
with gzip.open(sys.argv[1], "rt", encoding="utf-8", errors="replace") as fh:
    for r in csv.DictReader(fh):
        if r.get("season_type") != "REG" or not r.get("posteam") or not r.get("defteam"): continue
        try: w = int(r["week"]); pid = int(float(r["play_id"]))
        except Exception: continue
        o, d = OFF[(r["posteam"], w)], DEF[(r["defteam"], w)]; ft = FTN.get((r["game_id"], pid))
        db = f(r["qb_dropback"]) == 1; ru = f(r["rush_attempt"]) == 1 and not db
        if not (db or ru): continue
        total += 1; matched += ft is not None
        for a in (o, d):
            if db:
                a["db"] += 1; a["sack"] += f(r["sack"]); a["epa_db"] += f(r["epa"]); a["succ_db"] += f(r["success"])
                pr = f(r["sack"]) == 1 or f(r["qb_hit"]) == 1 or f(r["qb_scramble"]) == 1 or (ft is not None and (T(ft["is_qb_out_of_pocket"]) or T(ft["is_throw_away"])))
                a["press"] += pr
                if ft is not None:
                    a["db_ftn"] += 1; a["blitz"] += f(ft["n_blitzers"]) >= 1; a["rush5"] += f(ft["n_pass_rushers"]) >= 5; a["pa"] += T(ft["is_play_action"]); a["screen"] += T(ft["is_screen_pass"])
            else:
                a["ru"] += 1; a["epa_ru"] += f(r["epa"]); a["succ_ru"] += f(r["success"])
                if ft is not None: a["ru_ftn"] += 1; a["box"] += f(ft["n_defense_box"]); a["box8"] += f(ft["n_defense_box"]) >= 8
            neutral = r.get("wp") not in ("", "NA", None) and 0.2 <= f(r["wp"]) <= 0.8 and f(r["qtr"]) <= 3 and f(r["down"]) in (1, 2)
            if neutral: a["neu"] += 1; a["neu_pass"] += db
print(f"plays (dropbacks and runs): {total}; matched to FTN charting: {matched} ({100*matched/total:.1f}%)")
def upto(D, team, w, min_games=3):
    ws = [k[1] for k in D if k[0] == team and k[1] < w]
    if len(ws) < min_games: return None
    s = collections.defaultdict(float)
    for x in ws:
        for k, v in D[(team, x)].items(): s[k] += v
    g = lambda a, b: (s[a] / s[b]) if s[b] else None
    return {"press": g("press", "db"), "sack": g("sack", "db"), "blitz": g("blitz", "db_ftn"), "rush5": g("rush5", "db_ftn"), "pa": g("pa", "db_ftn"), "screen": g("screen", "db_ftn"),
            "epa_db": g("epa_db", "db"), "succ_db": g("succ_db", "db"), "epa_ru": g("epa_ru", "ru"), "succ_ru": g("succ_ru", "ru"), "box": g("box", "ru_ftn"), "box8": g("box8", "ru_ftn"), "neu_pass": g("neu_pass", "neu")}
snap = json.load(open(sys.argv[3])); H = snap[0]; I = {h: i for i, h in enumerate(H)}; S = []
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE" or r[I["Has Stat Row"]] != "TRUE": continue
    w = int(r[I["Week"]]); own_o, own_d, opp_o, opp_d = upto(OFF, r[I["Team"]], w), upto(DEF, r[I["Team"]], w), upto(OFF, r[I["Opp"]], w), upto(DEF, r[I["Opp"]], w)
    if not (own_o and opp_d): continue
    S.append({"w": w, "pos": r[I["Pos"]], "p": {k: f(r[I[c]]) for k, c in (("py", "Proj Pass Yds"), ("ptd", "Proj Pass TD"), ("ry", "Proj Rush Yds"), ("rec", "Proj Rec"), ("recy", "Proj Rec Yds"))},
              "a": {k: f(r[I[c]]) for k, c in (("py", "Act Pass Yds"), ("ptd", "Act Pass TD"), ("ry", "Act Rush Yds"), ("rec", "Act Rec"), ("recy", "Act Rec Yds"), ("int", "Act INT"))}, "oo": own_o, "od": opp_d})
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
FE = [("opponent's pressure rate", lambda x: x["od"]["press"]), ("opponent's sack rate", lambda x: x["od"]["sack"]), ("opponent's blitz rate", lambda x: x["od"]["blitz"]), ("opponent rushes 5+", lambda x: x["od"]["rush5"]),
      ("own line's pressure allowed", lambda x: x["oo"]["press"]), ("pressure expected (own allowed + opponent's)", lambda x: (x["oo"]["press"] or 0) + (x["od"]["press"] or 0)),
      ("opponent's EPA allowed per dropback", lambda x: x["od"]["epa_db"]), ("opponent's success rate allowed, passes", lambda x: x["od"]["succ_db"]), ("opponent's EPA allowed per run", lambda x: x["od"]["epa_ru"]),
      ("opponent's success rate allowed, runs", lambda x: x["od"]["succ_ru"]), ("opponent's average box", lambda x: x["od"]["box"]), ("opponent's 8-man box rate", lambda x: x["od"]["box8"]),
      ("own play-action rate", lambda x: x["oo"]["pa"]), ("own screen rate", lambda x: x["oo"]["screen"]), ("own neutral-script pass rate", lambda x: x["oo"]["neu_pass"]), ("opponent's neutral pass rate faced", lambda x: x["od"]["neu_pass"])]
for stat, lab, poss, floor in (("py", "QB passing yards", ("QB",), 150), ("ptd", "QB passing TDs", ("QB",), 0.8), ("ry", "QB rushing yards", ("QB",), 5), ("recy", "WR/TE receiving yards", ("WR", "TE"), 15),
                               ("rec", "WR/TE receptions", ("WR", "TE"), 1.5), ("recy", "RB receiving yards", ("RB",), 8), ("ry", "RB rushing yards", ("RB",), 15)):
    X = [x for x in S if x["pos"] in poss and x["p"][stat] >= floor]; out = []
    for nm, fn in FE:
        rows = [(x["w"], x["p"][stat], fn(x), x["a"][stat]) for x in X if fn(x) is not None]
        if len(rows) < 60: continue
        b0, b1, better, slope = lowo(rows); out.append((100 * (b1 - b0) / b0, nm, better, slope, len(rows)))
    print(f"\n  {lab}: {len(X)} player-weeks; held-out abs error change, each rate alone (negative = better)")
    for chg, nm, better, slope, n in sorted(out)[:16]:
        print(f"     {chg:+6.2f}%  {nm:46s} better in {better} of {len(wk)} weeks, slope {slope:+8.2f}")
