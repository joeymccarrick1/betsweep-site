"""freshness.py (12/3): the list /status/ reads to say how fresh each source was. Built from made-up tabs in a scratch folder, so it
checks the rules and not today's data: the sheet's Central-time stamps become the right UTC times, a FanDuel tab the newest pull
skipped is flagged, the Leg Board is compared with the newest pull price for price, the availability job's outcome is cut to fixed
words, the boards are timed against the build, the game log's week is read, and nothing but names, times and counts comes out.
Then the same on the real sheet copy and site, when they are in reach.
python3 tests/freshness.py"""
import datetime as dt, json, os, re, shutil, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import freshness as F

ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)

tmp = tempfile.mkdtemp(); IN = os.path.join(tmp, "in"); SITE = os.path.join(tmp, "site"); os.makedirs(IN)
def tab(name, rows): json.dump({"values": rows}, open(os.path.join(IN, name), "w"))
started = dt.datetime(2026, 12, 3, 14, 0, tzinfo=dt.timezone.utc)                 # 8:00 AM Central, Thursday
tab("links.json", [["Key", "Player", "Market", "Alt line (X+)", "FanDuel link", "Market ID", "Selection ID", "FanDuel odds", "Game", "Updated"]] +
    [[f"k{i}", f"Player {i}", "Receptions", "4", "", "", "", str(-110 - i), "A @ B", "2026-12-03 6:34"] for i in range(20)] +
    [["k99", "Old Row", "Receptions", "3", "", "", "", "-150", "C @ D", "2026-12-01 6:34"]])
tab("ftdodds.json", [["Player", "x", "Pulled at (CT)"], ["A", "1", "2026-12-03 6:35"]])
tab("unders.json", [["Key", "Player", "Pulled (CT)"], ["k", "A", "2026-12-02 6:34"], ["k2", "B", ""]])   # the newest pull skipped this tab
tab("bookodds.json", [["Book", "Key", "Updated"], ["dk", "k", "2026-12-03 6:29"]])
tab("gamelines.json", [["Game", "Pulled at (CT)"], ["A @ B", "2026-12-03 0:59"], ["C @ D", "2026-12-02 18:59"]])
tab("market.json", [["Player", "Updated"], ["A", "2026-12-03 5:54"]])
tab("legboard.json", [["Player", "Market", "Alt line (X+)", "FanDuel odds"]] +
    [[f"Player {i}", "Receptions", "4", str(-110 - i if i < 14 else -999)] for i in range(20)] + [["", "", "", ""]])
tab("gamelog.json", [["Week", "Player", "Team", "Pos"], ["11", "A", "X", "WR"], ["12", "B", "Y", "TE"], ["", "", "", ""], ["Week", "C", "", ""]])
json.dump({"ran": "2026-12-03T13:35:14Z", "status": "stopped: 9 changes in one run is more than 6", "held": ["Somebody Out -> OUT"]}, open(os.path.join(IN, "AVAIL_AUTO.json"), "w"))
for d, built, thru in (("epl", "2026-12-03T12:20:00Z", "2026-12-01"), ("nba", "2026-12-02T20:00:00Z", "2026-12-01"), ("cfb", None, None)):
    os.makedirs(os.path.join(SITE, d)); json.dump({"built": built, "data_through": thru, "games": []}, open(os.path.join(SITE, d, "board.json"), "w"))

rows, data = F.collect(IN, SITE, None, started)
R = {r["k"]: r for r in rows}
z = lambda s: dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
check(R["props"]["a"] == "2026-12-03T12:34:00Z" and R["props"]["g"] == [26 * 60, 50 * 60], f"the props pull's newest Central stamp (6:34 AM) is read as 12:34 UTC and graded as a daily pull ({R['props'].get('a')})")
check(F._ct("2026-07-01 6:34") == dt.datetime(2026, 7, 1, 11, 34, tzinfo=dt.timezone.utc) and F._ct("2026-11-30 18:37 CT") == dt.datetime(2026, 12, 1, 0, 37, tzinfo=dt.timezone.utc) and F._ct("soon") is None,
      "Central time follows daylight saving (5 hours in July, 6 in December) and a cell that is not a time is no time")
check(R["unders"].get("m") == "warn" and "stopped before this tab" in R["unders"].get("n", "") and "Thu 6:35 AM" in R["unders"]["n"],
      f"a FanDuel tab a day older than the newest pull is held at amber at least, and says which pull it missed ({R['unders'].get('n')})")
check(not R["ftd"].get("m") and not R["books"].get("m") and not R["props"].get("m"), "tabs the newest pull wrote (minutes apart) are not flagged")
check(R["board"]["lv"] == "warn" and R["board"]["v"] == "14 of 20 match FanDuel's newest pull" and [r["k"] for r in rows][:2] == ["props", "board"],
      f"the Leg Board is compared with the newest pull price for price: 14 of 20 is amber, and it sits under the props ({R['board']['v']}, {R['board']['lv']})")
check(F.board_match(*[[["Player", "Market", "Alt line (X+)", "FanDuel odds"]] + [["P", "M", "1", "100"]] * 2] * 2) == (2, 2) and F.board_match(None, [[1]]) is None, "a board that matches is whole, and no tab is no answer")
check(R["lines"]["a"] == "2026-12-03T06:59:00Z" and R["lines"]["g"] == [7 * 60, 13 * 60], "the game lines carry the newest of their stamps and a 6-hour limit")
check(R["avail"]["v"] == "held: too many changes at once, left for a person" and R["avail"]["lv"] == "warn" and R["avail"]["l"] == 25,
      f"the availability job's outcome is cut to fixed words, amber when it held changes back, timed against the build ({R['avail']})")
check(all(F._avail_status(s)[0] == lv for s, lv in (("nothing to write", "ok"), ("wrote", "ok"), ("stopped: the ESPN feed is stale", "warn"), ("needs Editor: the service account", "bad"),
      ("nothing to write (and it could not: needs Editor)", "bad"), ("error: HTTPError https://x", "bad"), ("no service account secret", "bad"))) and "http" not in F._avail_status("error: https://x")[1],
      "every outcome the availability job writes has a grade, and an error's own text never comes through")
check(R["epl"]["l"] == 100 and R["epl"]["lv"] == "ok" and "Dec 1" in R["epl"]["d"] and "every 100" in R["epl"]["d"] and R["nba"]["l"] == 18 * 60 and R["nba"]["lv"] == "bad" and R["cfb"]["lv"] == "warn",
      f"each board is timed against the build: 100 minutes is fine, 18 hours is red, a board with no time is amber ({R['epl']['l']}, {R['nba']['lv']}, {R['cfb']['lv']})")
check(data == {"gamelog_through": 12}, f"the game log's newest week is read past blank and repeated header rows ({data})")
blob = json.dumps(rows)
check(not re.search(r"(?i)https?://|secret|token|password|api[_-]?key|/home/|/tmp/|Somebody|Player \d", blob) and len(blob) < 4000,
      f"the list holds names, times and counts only: no address, path, player or held change ({len(blob)} bytes)")
check(set().union(*[set(r) for r in rows]) <= {"k", "t", "d", "a", "g", "l", "lv", "v", "m", "n"} and all(r["t"] and r["d"] for r in rows), "every row has a name and a line saying what it is, and nothing else")
# ---- FanDuel players the site does not price (yards or catch props only, the site's own name match, the newest pull) ----
OUTD = os.path.join(tmp, "out"); os.makedirs(OUTD)
json.dump({"legs": [{"pl": "Player 1", "m": "Receptions"}, {"pl": "Travis Etienne", "m": "Rushing Yards"}, {"pl": "Some Team", "gl": 1}, {"pl": "Td Only", "m": "Anytime TD"},
                    {"pl": "Td Only", "m": "Rush + Rec Yards"}]}, open(os.path.join(OUTD, "builder_data.json"), "w"))
tab("links.json", [["Key", "Player", "Market", "Alt line (X+)", "FanDuel link", "Market ID", "Selection ID", "FanDuel odds", "Game", "Updated"],
    ["a", "Player 1", "Receptions", "4", "", "", "", "-110", "A @ B", "2026-12-03 6:34"], ["b", "New Starter", "Passing Yards", "200", "", "", "", "-110", "A @ B", "2026-12-03 6:34"],
    ["c", "Travis Etienne Jr.", "Rushing Yards", "60", "", "", "", "-110", "A @ B", "2026-12-03 6:34"], ["d", "Depth Guy", "Anytime TD", "1", "", "", "", "900", "A @ B", "2026-12-03 6:34"],
    ["e", "Old Row", "Receptions", "3", "", "", "", "-150", "C @ D", "2026-12-01 6:34"], ["f", "Buffalo Bills Defense", "Receptions", "1", "", "", "", "100", "A @ B", "2026-12-03 6:34"],
    ["g", "Td Only", "Rushing Yards", "15", "", "", "", "-114", "A @ B", "2026-12-03 6:34"], ["h", "Td Only", "Passing Yards", "200", "", "", "", "-114", "A @ B", "2026-12-03 6:34"],
    ["i", "Td Only", "Rush + Rec Yards", "20", "", "", "", "-114", "A @ B", "2026-12-03 6:34"], ["j", "Td Only", "Passing Yards", "225", "", "", "", "150", "A @ B", "2026-12-03 6:34"]])
tab("proj_qb.json", [["Player", "Team"], ["New Starter", "NO"], ["Td Only", "JAX"]])
rows3, _ = F.collect(IN, SITE, None, started, out_dir=OUTD); R3 = {r["k"]: r for r in rows3}
check(F.unpriced(IN, OUTD) == [("New Starter", "NO", []), ("Td Only", "JAX", ["Rushing Yards", "Passing Yards"])] and R3["unpriced"]["lv"] == "warn"
      and R3["unpriced"]["v"] == "2 with yards or catch props: New Starter (NO), Td Only (JAX: Passing Yards, Rushing Yards)",
      f"a player FanDuel posts yards props for and the builder does not price is named with his team; one priced for touchdowns but not his passing or rushing yards "
      f"(12/4: five starting QBs) is named with the markets missing; touchdown-only props, a name the site matches with its suffix dropped, a row two days older than the pull and a defense are not ({R3['unpriced']['v']})")
# 12/5: the players the builder shows at FanDuel's price only (builder_data "nm", nmlegs.py) are still named, and the line says they can be bet
json.dump({"legs": [{"pl": "Player 1", "m": "Receptions"}, {"pl": "Travis Etienne", "m": "Rushing Yards"}, {"pl": "Some Team", "gl": 1}, {"pl": "Td Only", "m": "Anytime TD"},
                    {"pl": "Td Only", "m": "Rush + Rec Yards"}], "nm": [{"pl": "New Starter", "m": "Passing Yards", "nm": 1}]}, open(os.path.join(OUTD, "builder_data.json"), "w"))
rows5, _ = F.collect(IN, SITE, None, started, out_dir=OUTD); R5 = {r["k"]: r for r in rows5}
check(R5["unpriced"]["lv"] == "warn" and R5["unpriced"]["v"] == "2 with yards or catch props (1 of them on the builder at FanDuel's price, no model read): New Starter (NO), Td Only (JAX: Passing Yards, Rushing Yards)",
      f"a player shown at FanDuel's price only is still the model's gap: named, amber, with how many of them can be bet on the builder ({R5['unpriced']['v']})")
check(F._nkeys("Greg Desrosiers Jr.") & F._nkeys("Gregory Desrosiers") and not F._nkeys("Greg Olsen") & F._nkeys("Gregory Desrosiers"),
      "the price-only match takes a shortened first name with the same last name, and nobody else")
json.dump({"legs": [{"pl": "Player 1", "m": "Receptions"}, {"pl": "Travis Etienne", "m": "Rushing Yards"}, {"pl": "New Starter", "m": "Passing Yards"},
                    {"pl": "Td Only", "m": "Passing Yards"}, {"pl": "Td Only", "m": "Rushing Yards"}]}, open(os.path.join(OUTD, "builder_data.json"), "w"))
rows4, _ = F.collect(IN, SITE, None, started, out_dir=OUTD); R4 = {r["k"]: r for r in rows4}
check(R4["unpriced"]["lv"] == "ok" and R4["unpriced"]["v"].startswith("none") and "unpriced" not in {r["k"] for r in F.collect(IN, SITE, None, started)[0]},
      "with every such player priced the line is green, and a build that names no builder data gets no such line")
for f in ("links.json", "unders.json"): os.remove(os.path.join(IN, f))
rows2, _ = F.collect(IN, SITE, None, started); R2 = {r["k"]: r for r in rows2}
check(R2["props"]["lv"] == "warn" and "no rows" in R2["props"]["v"] and "board" not in R2, "with no props tab in the copy the props row turns amber and says why, and the Leg Board is not compared with nothing")
# ---- 12/4: a Leg Board NOT FOUND for a player a projection tab has (a sheet lookup that misses him), and a copy that fills its range ----
tab("legboard.json", [["Player", "Market", "Alt line (X+)", "FanDuel odds", "Team", "Opp", "Status", "Model proj"],
    ["Td Only", "Passing Yards", "200", "-114", "", "", "ACTIVE", "NOT FOUND"], ["Td Only", "Rushing Yards", "15", "-114", "", "", "ACTIVE", "NOT FOUND"],
    ["Ghost Guy", "Receptions", "3", "-110", "", "", "ACTIVE", "NOT FOUND"], ["Buffalo Bills Defense", "Anytime TD", "1", "500", "", "", "ACTIVE", "NOT FOUND"],
    ["Td Only / Ghost Guy", "Anytime TD", "1", "200", "", "", "ACTIVE", "NOT FOUND"], ["New Starter", "Passing Yards", "200", "-110", "NO", "GB", "ACTIVE", "221.5"]])
check(F.lookup_misses(IN) == ["Td Only"], f"a NOT FOUND for a player the projection tabs have is named once; a name no tab has, a defense and an either-or pair are not ({F.lookup_misses(IN)})")
CL = os.path.join(tmp, "clone"); os.makedirs(os.path.join(CL, ".github"))
open(os.path.join(CL, ".github", "sheets_pull.py"), "w").write(
    'RANGES = [("AUTO - Book Odds", "A1:L200"), ("AUTO - QB Projections", "A1:B300"), ("V2 - Boards Results Feed", "A1:C200"),\n'
    '          ("V2 - Boards Results Feed", "AJ1:AK200"), ("AUTO - Script Multipliers", "A1:H5"), ("V2 - First TD Board", "A1:P200"), ("AUTO - Player Game Log", "A1:X")]\n'
    'BY_TITLE = {"AUTO - Book Odds": "bookodds.json", "AUTO - QB Projections": "proj_qb.json", "AUTO - Player Game Log": "gamelog.json",\n'
    '            "V2 - Boards Results Feed": "results.json", "AUTO - Script Multipliers": "mult.json", "V2 - First TD Board": "firsttd.json"}\n')
tab("bookodds.json", [["Book", "Key", "Updated"]] + [["dk", f"k{i}", "2026-12-03 6:29"] for i in range(199)])
tab("results_legs.json", [["Week", "Key"]] + [["13", f"x{i}"] for i in range(198)] + [["", ""]])
tab("mult.json", [["Role|stat", "a"]] + [[f"r{i}", "1"] for i in range(4)])
tab("firsttd.json", [["Player", "x"]] + [[f"p{i}", "1"] for i in range(150)])           # 151 rows after weekgate took next week's out of 200 pulled
json.dump({"pulled": "2026-12-03T13:50:00Z", "rows": {"firsttd.json": 200}}, open(os.path.join(IN, "MIRROR.json"), "w"))
check(F.pull_ranges(CL) == {"bookodds.json": 200, "proj_qb.json": 300, "results.json": 200, "results_legs.json": 200, "mult.json": 5, "firsttd.json": 200}
      and F.cut_off(IN, CL) == [("bookodds.json", 200), ("firsttd.json", 200)] and F.cut_off(IN, None) is None,
      f"a copy that fills its whole range with a name in the last row is flagged; one ending inside its range, one whose last row is blank, a small table sized to its range and an open-ended range are not; the mirror's own count is used, since weekgate trims ./in ({F.cut_off(IN, CL)})")
rows5, _ = F.collect(IN, SITE, CL, started, out_dir=OUTD); R5 = {r["k"]: r for r in rows5}
check(R5["lookup"]["lv"] == "warn" and R5["lookup"]["v"] == "1 NOT FOUND that the projection tabs have: Td Only" and R5["cut"]["lv"] == "warn" and R5["cut"]["v"] == "bookodds fills all 200 rows of its range; firsttd fills all 200 rows of its range",
      f"both show on /status/ as amber lines of their own ({R5['lookup']['v']} | {R5['cut']['v']})")
# 12/5: the sheet's own row limits, read off the logs' row counts and rows a week
LIM = os.path.join(tmp, "lim"); os.makedirs(LIM)
def tabL(name, rows): json.dump({"values": rows}, open(os.path.join(LIM, name), "w"))
gl = [["Week", "Player"]] + [[str(w), f"p{w}-{i}"] for w in range(1, 18) for i in range(330 if w < 17 else 120)]   # 16 full weeks + a partial one
gl += [["16", f"x{i}"] for i in range(6200 - len(gl))]
tabL("gamelog.json", gl + [["15", f"z{i}", "PLAYED, NO STATS: nflverse snap counts"] for i in range(400)])   # the build's zerostat lines: not the sheet's rows
tabL("legsnaps.json", [["Week", "Frozen At"]] + [[str(w), "t"] for w in range(6, 13) for _ in range(1700)] + [["13", "t"]] * 193)
tabL("wrcb.json", [["Season", "Week"]] + [["2026", str(1 + i // 90)] for i in range(1999)])
tabL("avail.json", [["Projection Week", "Player"]] + [["13", f"a{i}"] for i in range(279)])
tabL("ftdodds.json", [["Key", "Player"]] + [[f"k{i}", "p"] for i in range(360)])
L = F.sheet_limits(LIM); LL = {(x["file"], x["limit"]): x for x in L}
g65, g75, ls = LL[("gamelog.json", 6500)], LL[("gamelog.json", 7500)], LL[("legsnaps.json", 30000)]
check(g65["rows"] == 6200 and g65["rate"] == 330 and g65["lv"] == "bad" and abs(g65["weeks"] - 300 / 330) < 1e-9,
      f"a log 300 rows short of a limit at 330 a week is red: under two weeks left, and the build's 400 'PLAYED, NO STATS' lines are not counted as the sheet's ({g65['rows']}, {g65['rate']} a week, {g65['weeks']:.2f} weeks)")
check(g75["lv"] == "warn" and 3.9 < g75["weeks"] < 4.0, f"the same log 1,300 short of the next limit is amber: under four weeks ({g75['weeks']:.2f})")
check(ls["rate"] == 1700 and ls["lv"] == "ok", f"the rate leaves out the newest week, which may still be filling (193 rows): {ls['rate']} a week, {ls['weeks']:.1f} weeks left")
check(LL[("wrcb.json", 2000)]["lv"] == "bad" and LL[("avail.json", 300)]["lv"] == "warn" and LL[("ftdodds.json", 1200)]["lv"] == "ok" and ("snaps.json", 700) not in LL,
      "a tab at its limit is red, a weekly table at 90% of the rows read is amber, one at 30% is fine, and a tab not in the copy is left out")
check([x["file"] for x in L[:2]] == ["wrcb.json", "gamelog.json"] and L[1]["limit"] == 6500, f"nearest first: the full tab, then the one under two weeks ({[(x['file'], x['limit']) for x in L[:3]]})")
rowsL, _ = F.collect(LIM, None, None, started); RL = {r["k"]: r for r in rowsL}
check(F.limits_ok_txt([x for x in L if x["lv"] == "ok"]) == f"nearest: V2 - FanDuel Leg Snapshots at 12,094 of 30,000 rows (about 11 weeks at 1,700 a week); fullest table: AUTO - First TD Odds at 361 of 1,200",
      f"all clear, the line names the nearest growing log and the fullest weekly table ({F.limits_ok_txt([x for x in L if x['lv'] == 'ok'])})")
check(RL["limits"]["lv"] == "bad" and RL["limits"]["v"].startswith("AUTO - WR CB Matchups at 2,000 of 2,000 rows - at the limit: the tab holds 2,000 rows")
      and "AUTO - Player Game Log at 6,200 of 6,500 rows (about 1 week at 330 a week): the Leg Board's" in RL["limits"]["v"] and RL["limits"]["v"].endswith("and 1 more"),
      f"/status/ gets a red line naming the three nearest with what sits at each limit ({RL['limits']['v'][:170]}...)")
# 12/5: the DK/HR game lines row
GLD = os.path.join(tmp, "gl"); os.makedirs(GLD)
hdr = ['Book', 'Key', 'Player', 'Market', 'Alt line (X+)', 'Odds', 'Link', 'Market SID', 'Outcome SID', 'Event ID', 'Game', 'Updated']
prop = ['draftkings', 'a|Receptions|4', 'A', 'Receptions', '4', '-120', '', '', '', 'e1', 'X @ Y', '2026-12-05 6:35']
json.dump({"values": [hdr, prop]}, open(os.path.join(GLD, "bookodds.json"), "w"))
now5 = dt.datetime(2026, 12, 5, 18, 0, tzinfo=dt.timezone.utc)
RG = {r["k"]: r for r in F.collect(GLD, None, None, now5)[0]}
check(RG["gamelines"]["lv"] == "bad" and RG["gamelines"]["v"].startswith("none"), f"props but no gl| rows: the game lines row is red ({RG['gamelines']['v']})")
gls = [['draftkings', f'gl|X @ Y|Spread|X|{p}', 'X', 'Spread', str(p), '-110', '', '', '', 'e1', 'X @ Y', '2026-12-05 11:04'] for p in (-3.5, -2.5)] + \
      [['hardrockbet', 'gl|Z @ W|Total|Over|44.5', 'Over', 'Total', '44.5', '-110', '', '', '', 'e2', 'Z @ W', '2026-12-05 11:04']]
json.dump({"values": [hdr] + gls + [prop]}, open(os.path.join(GLD, "bookodds.json"), "w"))
RG = {r["k"]: r for r in F.collect(GLD, None, None, now5)[0]}
check(RG["gamelines"]["lv"] == "ok" and RG["gamelines"]["v"] == "3 rows over 2 games, Sat 11:04 AM Central", f"fresh game lines read ok ({RG['gamelines']['v']})")
RG = {r["k"]: r for r in F.collect(GLD, None, None, now5 + dt.timedelta(hours=30))[0]}
check(RG["gamelines"]["lv"] == "warn", "game lines over 30 hours old are amber")
RG = {r["k"]: r for r in F.collect(GLD, None, None, now5)[0]}
check(RG["books"]["a"].startswith("2026-12-05T12:35") and "m" not in RG["books"], f"the book prices row takes its time from the prop rows, not the later game-line job ({RG['books'].get('a')})")
# 12/5: the off-season rule - no NFL game within 8 days and none in the last 36 hours: the odds rows say so instead of turning red
QD = os.path.join(tmp, "quiet"); os.makedirs(QD)
open(os.path.join(QD, "games.csv"), "w").write("game_id,season,game_type,week,gameday,weekday,gametime,away_team,home_team\n"
    "2026_22_SEA_KC,2026,SB,22,2027-02-14,Sunday,18:30,SEA,KC\n2027_01_DAL_PHI,2027,REG,1,2027-09-09,Thursday,20:20,DAL,PHI\n")
json.dump({"values": [hdr, prop]}, open(os.path.join(QD, "bookodds.json"), "w"))
off = dt.datetime(2027, 3, 1, 15, 0, tzinfo=dt.timezone.utc)
check(F.nfl_quiet(QD, off).astimezone(F.CT).strftime("%m/%d") == "09/09", "in March the next NFL game is the opener")
check(F.nfl_quiet(QD, dt.datetime(2027, 2, 15, 2, 0, tzinfo=dt.timezone.utc)) is None and F.nfl_quiet(QD, dt.datetime(2027, 2, 8, 2, 0, tzinfo=dt.timezone.utc)) is None,
      "the night of the Super Bowl and the week before it are not quiet")
RQ = {r["k"]: r for r in F.collect(QD, None, None, off)[0]}
check(RQ["gamelines"]["lv"] == "ok" and RQ["gamelines"]["v"] == "No NFL game until Thu 9/9" and "g" not in RQ.get("books", {"g": 1}),
      f"off season, the odds rows say why and are not aged ({RQ['gamelines']['v']}; books: {RQ.get('books', {}).get('v')})")
shutil.rmtree(tmp)

# the real thing, when it is in reach: the sheet copy and the site a session works with
sm, site = "/home/claude/work/sm/in", "/home/claude/betsweep-site"
if os.path.isdir(sm) and os.path.isdir(site):
    rows, data = F.collect(sm, site, site, dt.datetime.now(dt.timezone.utc)); R = {r["k"]: r for r in rows}
    lr = R.get("limits") or {}
    check(lr.get("lv") in ("ok", "warn", "bad") and ("AUTO - " in lr.get("v", "") or "V2 - " in lr.get("v", "")), f"on the real copy, the sheet row limits: {lr.get('lv')} - {lr.get('v')}")
    check({"props", "board", "ftd", "unders", "books", "lines"} <= set(R) and data.get("gamelog_through", 0) >= 1 and sum(1 for k in R if k in dict(F.SPORTS)) >= 5,
          f"on the real copy: {len(rows)} rows, the game log through Week {data.get('gamelog_through')}, " + ", ".join(f"{r['k']} {r.get('lv') or r.get('a')}" for r in rows[:6]))
else:
    print("SKIP the real sheet copy is not in reach")
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
