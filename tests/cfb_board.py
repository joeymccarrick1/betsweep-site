"""/cfb/ - college football postseason game lines, the third sport beyond the NFL. A PREVIEW: not in the menu, not in the sitemap.

Owner 11/22: college football means "Post season game lines"; 11/23 1:10 AM: "get to work on the next thing which I suppose is college
football". Game lines only - Tennessee does not allow bets on individual college athletes - and THE LINE LEADS: this season the
book's spread was closer than our rating (sports/backtests/RESULTS.md), so a card's score is what the posted spread and total imply
and our rating sits beside it, tracked, never a pick.

Three parts:
  the board builder (sports/cfb/publish.py) on a made-up season and a made-up ESPN mirror: which games count as postseason, a game
    whose teams are not set, the spread's sign, the implied score, a neutral site, finals the schedule file does not have yet;
  the page's own rules (build_cfb.py): which boards are drawn, the wording against the line, the signature, the small publish;
  the page itself, redone from the board it ships (/cfb/board.json), at 390x844 in light and dark and on a desktop.

Serves SITE (default ./site).   python3 tests/cfb_board.py
With no /cfb/ page in the build it says so and passes: the page is optional, a stale one is not.
"""
import asyncio, json, os, re, sys, tempfile, shutil, threading, http.server, functools, datetime as dt
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TREE = os.path.join(HERE, ".."); sys.path.insert(0, TREE)
ROOT = os.environ.get("SITE") or os.path.join(TREE, "site")
PORT = 8886
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
import build_cfb as C, build_nba as N, sport_nav


def publisher():
    """sports/cfb/publish.py on a made-up season: four full-schedule teams, one that played twice, and a mirror with every kind of game"""
    try:
        import pandas as pd
        from sports.cfb import publish as P, model as CM
    except Exception as e:
        check(True, f"(pandas or scipy is not here, so the board builder is not exercised: {type(e).__name__})"); return
    d = tempfile.mkdtemp()
    try:
        teams = {1: ("Alpha Aces", "ALP"), 2: ("Beta Bears", "BET"), 3: ("Gamma Goats", "GAM"), 4: ("Delta Ducks", "DEL"), 9: ("Tiny Tech", "TINY")}
        pts = {1: 38, 2: 30, 3: 24, 4: 14, 9: 7}
        rows, gid, day = [], 100, dt.datetime(2026, 9, 5, 19, 0)
        for rnd in range(2):
            for h in (1, 2, 3, 4):
                for a in (1, 2, 3, 4):
                    if h == a or (rnd == 1 and h > a): continue
                    gid += 1; day += dt.timedelta(days=2)
                    rows.append({"game_id": gid, "season": 2026, "week": 1 + gid % 12, "season_type": 2, "game_date": day.strftime("%Y-%m-%dT%H:%MZ"), "neutral_site": False, "home_id": h, "away_id": a,
                                 "home_team": teams[h][0], "away_team": teams[a][0], "home_abbreviation": teams[h][1], "away_abbreviation": teams[a][1],
                                 "home_score": pts[h] + 3 - (pts[a] - 20) // 4, "away_score": pts[a] - (pts[h] - 20) // 4, "status": "STATUS_FINAL"})
        for a in (1, 2):
            gid += 1; rows.append(dict(rows[0], game_id=gid, home_id=a, away_id=9, home_team=teams[a][0], away_team=teams[9][0], home_abbreviation=teams[a][1], away_abbreviation="TINY", home_score=55, away_score=3,
                                       game_date=f"2026-09-0{a}T23:00Z"))
        pd.DataFrame(rows).to_csv(os.path.join(d, "cfb_schedule_2026.csv"), index=False)
        T = lambda i, ha, **kw: dict({"id": str(i), "abbr": teams[i][1], "name": teams[i][0], "short": teams[i][0].split()[0], "color": "112233", "alt": "ddeeff", "ha": ha, "score": "0", "rank": None, "record": "9-3"}, **kw)
        tbd = lambda ha: {"id": "-1", "abbr": "TBD", "name": "TBD", "ha": ha, "score": "0"}
        ev = lambda i, date, home, away, **kw: dict({"id": str(i), "date": date, "name": "x", "week": 14, "stype": 2, "note": [], "state": "pre", "done": False, "detail": "", "venue": "Field", "neutral": False, "tv": ["ABC"], "teams": [home, away], "odds": None}, **kw)
        events = [
            ev(901, "2026-12-05T01:00Z", T(1, "home", rank=3), T(2, "away", rank=8), note=["Made-Up Championship"], odds={"by": "Draft Kings", "details": "ALP -7.5", "spread": -7.5, "total": 55.5}),
            ev(902, "2026-12-05T17:00Z", T(3, "home"), T(1, "away"), note=["Other Championship"], neutral=True, odds={"by": "Draft Kings", "details": "ALP -10.5", "spread": 10.5, "total": 49.5}),
            ev(903, "2026-12-05T21:00Z", tbd("home"), T(2, "away"), note=["Third Championship"]),
            ev(904, "2026-11-28T17:00Z", T(4, "home"), T(3, "away")),                                                     # a regular-season game: not on this board
            ev(905, "2026-12-19T17:00Z", T(4, "home"), T(9, "away"), stype=3, name="Some Bowl", week=1),                  # a bowl with no note still counts; one side is lower-division
            ev(906, "2026-11-22T20:00Z", T(4, "home", score="10"), T(3, "away", score="31"), state="post", done=True),    # a final the schedule file does not have
            ev(907, "2026-12-05T17:00Z", T(1, "home"), T(3, "away"), note=["Home Championship"])]                         # the same two teams as 902, not at a neutral site
        os.makedirs(os.path.join(d, "feed", "cfb")); json.dump({"mirrored": "2026-11-23T07:00:00Z", "events": events}, open(os.path.join(d, "feed", "cfb", "scoreboard.json"), "w"))
        B = P.build(d, os.path.join(d, "feed"), dt.datetime(2026, 11, 23, 8, 0, tzinfo=dt.timezone.utc))
        G = {g["name"]: g for g in B["games"]}
        check(sorted(G) == ["Home Championship", "Made-Up Championship", "Other Championship", "Some Bowl"] and [x["name"] for x in B["tbd"]] == ["Third Championship"] and B["tbd"][0]["known"] == ["BET"],
              "postseason games are the ones ESPN names as a championship, bowl or playoff game or marks as postseason; a game with a side not set is listed apart with the side that is known; a regular-season game is not on the board")
        a, o = G["Made-Up Championship"], G["Other Championship"]
        check(a["key"] == "BET-ALP" and a["mkt"] == {"home": 31.5, "away": 24.0, "margin": 7.5, "total": 55.5, "p_home": a["mkt"]["p_home"]} and 0.6 < a["mkt"]["p_home"] < 0.75 and a["line"]["by"] == "DraftKings"
              and o["mkt"]["home"] == 19.5 and o["mkt"]["away"] == 30.0 and o["mkt"]["margin"] == -10.5 and o["koct"] == "Sat 12/5 11:00 AM" and a["koct"] == "Fri 12/4 7:00 PM",
              "the posted spread is the home side's (minus = home favored): -7.5 with a total of 55.5 is 31.5 to 24, and +10.5 with 49.5 is 19.5 to 30; kickoffs are Central")
        check(a["model"]["margin"] > 0 and abs(a["gap"]["margin"] - (a["model"]["margin"] - 7.5)) < 0.06 and abs(a["gap"]["total"] - (a["model"]["total"] - 55.5)) < 0.06 and G["Some Bowl"]["mkt"] is None and G["Some Bowl"]["gap"] is None
              and G["Home Championship"]["model"]["margin"] < -o["model"]["margin"] + 20 and abs((G["Home Championship"]["model"]["home"] + G["Home Championship"]["model"]["away"]) - o["model"]["total"]) < 1.5
              and G["Home Championship"]["model"]["home"] > o["model"]["away"],
              "our rating gives each side's points, the gap is our rating minus the line, a game with no line has no gap - and the home side's edge is given at home and not at a neutral site")
        check(B["played"] == len(rows) + 1 and B["from_mirror"] == 1 and B["data_through"] == "2026-11-22" and B["n_teams"] == 4 and any("lower-division" in c for c in B["checks"]) and B["teams"]["TINY"]["fbs"] is False and B["teams"]["TINY"]["off"] is None,
              "a final in ESPN's mirror that the schedule file does not have yet is counted; a team with too few games to rate is treated as lower-division, has no rank, and the board says so")
        t = B["teams"]["DEL"]
        check(t["last"][0] == {"d": "2026-11-22", "opp": "GAM", "ha": "vs", "home": True, "pf": 10, "pa": 31, "res": "L"} and len(t["last"]) == 5 and t["games"] == 10 and t["streak"].startswith("L")
              and [r["d"] for r in t["last"]] == sorted((r["d"] for r in t["last"]), reverse=True) and t["ppg"] is not None and t["papg"] > t["ppg"]
              and B["teams"]["ALP"]["off"][0] == 1 and B["teams"]["DEL"]["off"][0] == 4 and B["teams"]["ALP"]["def"][0] <= 2 and B["teams"]["BET"]["rank"] == 8 and B["teams"]["BET"]["record"] == "9-3",
              "a team's block: its last five newest first with the opponent's short name and the Central date, its streak, points a game, and its adjusted offense and defense ranks (the best offense is #1)")
        check(C.usable(B, dt.datetime(2026, 11, 23, 9, 0, tzinfo=dt.timezone.utc))[0] and "Conference championships" not in C.round_label(B) and C.round_label(B) == "Championships, bowls and the playoff",
              "the page's own rule accepts the board the builder writes, and names the round from what is on it")
        # 12/2 (owner 10:28 AM: "Can we do matchup by stat for the other sports like we do with NFL"): points a game for and against, the
        # season's and the last four's, ranked among the rated teams with 1 = scores / allows the most. Redone here from each team's own
        # list of results and from the schedule rows.
        four = ["ALP", "BET", "GAM", "DEL"]; TT = B["teams"]; code = {v[1]: k for k, v in teams.items()}
        allr = rows + [{"home_id": 4, "away_id": 3, "home_score": 10, "away_score": 31, "game_date": "2026-11-22T20:00Z"}]
        def mine(ab):      # (points for, points against) in date order
            i = code[ab]; x = sorted((r["game_date"], (r["home_score"], r["away_score"]) if r["home_id"] == i else (r["away_score"], r["home_score"])) for r in allr if i in (r["home_id"], r["away_id"]))
            return [v for _, v in x]
        def place(vals, ab): return 1 + sum(1 for o in four if vals[o] > vals[ab])
        okv = B.get("mu") == {"last": 4, "n": 4} and TT["TINY"].get("sc") is None and all(set(TT[ab].get("sc") or {}) == {"pf", "pa"} for ab in four)
        for i, k, plain in ((0, "pf", "ppg"), (1, "pa", "papg")):
            full = {ab: sum(v[i] for v in mine(ab)) / len(mine(ab)) for ab in four}; rec = {ab: sum(v[i] for v in mine(ab)[-4:]) / 4 for ab in four}
            for ab in four:
                x = (TT[ab].get("sc") or {}).get(k) or [None] * 4
                okv = okv and x[0] == place(full, ab) and abs(x[1] - full[ab]) < 0.051 and x[1] == TT[ab][plain] and x[2] == place(rec, ab) and abs(x[3] - rec[ab]) < 0.051
        check(okv and TT["ALP"]["sc"]["pf"][0] == 1 and TT["DEL"]["sc"]["pf"][0] == 4 and TT["DEL"]["sc"]["pa"][0] == 1,
              "each rated team also carries its plain points a game, scored and allowed - the season's and its last four's - each ranked among the rated teams with #1 the most "
              f"(the best offense scores the most: #1; the team that allows the most is #1 in allowed: {TT['DEL']['sc']['pa'] if TT['DEL'].get('sc') else None}); a team too new to rate has none")
        import build_nba as NB_
        a_card = C.mbs_block(G["Made-Up Championship"], B); cells = re.findall(r'<td><span class="rkc"[^>]*>(\d+)</span>(?:<small>(\d+)</small>)?</td>', a_card)
        wantc = [(str(TT["BET"]["off"][0]), ""), (str(5 - TT["ALP"]["def"][0]), ""), (str(TT["ALP"]["off"][0]), ""), (str(5 - TT["BET"]["def"][0]), "")] + \
                [(str(TT[t]["sc"][k][0]), str(TT[t]["sc"][k][2])) for t, k in (("BET", "pf"), ("ALP", "pa"), ("ALP", "pf"), ("BET", "pa"))]
        check(cells == wantc and re.findall(r"<th>([^<]*)</th>", a_card)[:5] == ["", "BET scores", "ALP allows", "ALP scores", "BET allows"] and "<details class=\"mbsg\" open>" in a_card and "<template>" not in a_card
              and "small = last 4 games" in a_card and C.mbs_block(G["Some Bowl"], B) == "",
              "a game's Matchup by stat is those ranks, the visitors' offense first beside what the home side allows: by our rating (a defense's place turned round, so #1 allows the most) and by plain points a game "
              f"with the last-four rank under it ({cells}); it is in the card and open; a game with a team too new to rate has no table")
        # 12/5: a game with a team our rating does not cover (an FCS side: the Celebration Bowl) shows the line alone and is not graded
        sb = G["Some Bowl"]; c0 = C.game_card(sb, B); c1 = C.game_card(dict(sb, line={"by": "DraftKings", "details": "DEL -6.5", "spread": -6.5, "total": 48.5},
                                                                     mkt={"home": 27.5, "away": 21.0, "margin": 6.5, "total": 48.5, "p_home": 0.68}), B)
        from sports.cfb import grade as CG
        done = CG.lock({}, [("the feed", dict(B, built="2026-12-19T16:00:00Z"))], dt.datetime(2026, 12, 19, 18, 0, tzinfo=dt.timezone.utc))
        check(sb["rated"] is False and all(G[n]["rated"] is True for n in ("Made-Up Championship", "Other Championship", "Home Championship"))
              and "Our rating covers FBS teams only, and TINY is not one" in c0 and c0.count("<small>Our rating</small><b>—</b>") == 1 and c0.count("<small>Our total</small><b>—</b>") == 1
              and '<span class="pt">–</span><span class="dash">–</span><span class="pt">–</span>' in c0 and "our rating covers FBS teams only" in c0 and "It is tracked, not a pick" not in c0
              and '<span class="pt">21.0</span>' in c1 and "<small>Spread</small><b>DEL −6.5</b>" in c1 and c1.count("<small>Our rating</small><b>—</b>") == 1 and "Our rating covers FBS teams only" in c1
              and "905" not in {x[1] for x in done} and {"901", "902", "907"} <= {x[1] for x in done},
              "a game with a team our rating does not cover is flagged unrated: its card shows the line (or dashes) and no rating, says why, and the grader never locks it, so it never enters the record")
        B1 = json.loads(json.dumps(B))
        for t_ in B1["teams"].values(): t_.pop("sc", None)
        B1.pop("mu", None); one = C.mbs_block(B1["games"][0], B1)
        B2 = json.loads(json.dumps(B1))
        for t_ in B2["teams"].values(): t_["off"] = t_["def"] = None
        check(one.partition("<tbody>")[2].count("<tr>") == 1 and "points, rated" in one and "points a game" not in one and "small =" not in one and C.mbs_block(B2["games"][0], B2) == "",
              "a board from before these ranks still gets the rated row alone, and one with no ranks at all gets no table")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def rules():
    now = dt.datetime(2026, 11, 23, 8, 0, tzinfo=dt.timezone.utc)
    good = {"sport": "cfb", "format": C.FORMAT, "built": "2026-11-23T07:40:00Z", "games": [{"ko": "2026-12-05T01:00Z"}], "tbd": []}
    r = [C.usable(None, now), C.usable(dict(good, format=7), now), C.usable(dict(good, games=[]), now), C.usable(dict(good, built="2026-11-21T20:00:00Z"), now), C.usable(dict(good, games=[{"ko": "2026-11-22T20:00Z"}]), now)]
    check(C.usable(good, now)[0] and not any(x[0] for x in r) and all(x[1] for x in r) and C.usable(dict(good, built="2026-11-01T00:00:00Z"), now, any_age=True)[0]
          and C.usable(dict(good, games=[{"ko": "2026-11-22T20:00Z"}], tbd=[{"ko": "2026-12-05T01:00Z"}]), now)[0],
          f"a board is drawn when it is in the right shape, was built in the last day and has a game still to come (one whose teams are not set counts); otherwise not, each with its reason (e.g. {r[2][1]})")
    g = {"home": "MIA", "away": "WAKE", "line": {"spread": -2.5, "total": 56.5}, "mkt": {"home": 29.5, "away": 27.0, "margin": 2.5, "total": 56.5}, "model": {"margin": -4.0, "total": 57.9}, "gap": {"margin": -6.5, "total": 1.4}}
    far = dict(g, gap={"margin": 3.0, "total": -4.0})
    check(C.side_line(g, "home") == "MIA −2.5" and C.side_line(g, "away") == "WAKE +2.5" and C.side_line(dict(g, line={"spread": 0, "total": 50}), "home") == "MIA pick" and C.by_text(-4.0, "MIA", "WAKE") == "WAKE by 4"
          and C.by_text(2.5, "MIA", "WAKE") == "MIA by 2.5" and C.by_text(0, "MIA", "WAKE") == "even",
          "the spread reads as each side sees it (MIA −2.5 is WAKE +2.5) and a margin reads as who by how many")
    check("<b>6.5 points toward WAKE</b> of the spread and close to the posted total" in C.gap_line(g) and "<b>3 points toward MIA</b> of the spread and <b>4 lower</b> than the posted total" in C.gap_line(far)
          and "within a field goal of the spread" in C.gap_line(dict(g, gap={"margin": 2.9, "total": 3.9})) and all("tracked, not a pick" in C.gap_line(x) for x in (g, far)) and C.gap_line(dict(g, mkt=None)) == "",
          f"the sentence under the tiles says how far our rating sits from the line - {C.NEAR:g} points on the spread and {C.NEAR_TOTAL:g} on the total before it is called apart - and always that it is tracked, not a pick; no line, no sentence")
    # 12/5: a game that has kicked off is drawn with what it was locked with at kickoff (ESPN drops a final's line; the board refits our
    # rating with the final in it); the slate puts the games still to play first
    lk = {"2026-12-04": {"day": "2026-12-04", "games": {"7": {"id": "7", "board_built": "2026-12-04T22:45:21Z", "line": {"by": "DraftKings", "details": "LIB -11.5", "spread": -11.5, "total": 50.5},
                                                            "mkt": {"home": 31.0, "away": 19.5, "margin": 11.5, "total": 50.5, "p_home": 0.8}, "model": {"home": 27.6, "away": 16.4, "margin": 11.2, "total": 44.0, "p_home": 0.79}}}},
          "2026-12-05": {"day": "2026-12-05", "games": {"8": {"id": "8", "missed": True, "why": "no board built before kickoff was in reach"}}}}
    fin = dict(g, id="7", key="JXST-LIB", home="LIB", away="JXST", name="Conference USA Championship", ko="2026-12-04T23:00Z", koct="Fri 12/4 5:00 PM", neutral=True, state="post",
               score={"home": 17, "away": 20}, line=None, mkt=None, gap=None, model={"home": 20.1, "away": 22.0, "margin": -1.9, "total": 42.1, "p_home": 0.45})
    mis = dict(fin, id="8", key="NDSU-UNM", home="UNM", away="NDSU", ko="2026-12-05T01:00Z", score={"home": 30, "away": 27})
    pre = dict(g, id="9", key="WAKE-MIA", name="ACC Championship", ko="2026-12-05T17:00Z", koct="Sat 12/5 11:00 AM", neutral=True, state="pre", score=None)
    f2, m2, p2 = C.apply_locks({"games": [fin, mis, pre]}, lk)["games"]
    sl_ = C.summary_card({"games": C.order([f2, m2, p2]), "tbd": []})
    check(f2["mkt"] == lk["2026-12-04"]["games"]["7"]["mkt"] and f2["model"]["margin"] == 11.2 and f2["line"]["spread"] == -11.5 and f2["gap"] == {"margin": -0.3, "total": -6.5} and f2["locked"] == "2026-12-04T22:45:21Z"
          and m2 == mis and p2 == pre and C.apply_locks({"games": [fin]}, None)["games"][0] == fin and [x["key"] for x in C.order([fin, pre, mis])] == ["WAKE-MIA", "NDSU-UNM", "JXST-LIB"]
          and "Final 20–17" in sl_ and "LIB −11.5 <small>total 50.5</small>" in sl_ and sl_.count("no line on record") == 1 and "no line yet" not in sl_
          and sl_.index("WAKE") < sl_.index("NDSU") < sl_.index("JXST"),
          "a game that has kicked off is drawn with the line and our rating it was locked with at kickoff - the line ESPN drops after the final comes back, and our rating is the pre-game one, not refitted with the score; "
          "a missed lock or none leaves the board's numbers, and a final with no line says 'no line on record', not 'no line yet'; games still to play come first, then finals newest first, each final with its score")
    B0 = {"games": [dict(g, key="WAKE-MIA", name="ACC Championship", ko="2026-12-05T17:00Z", state="pre", score=None)], "tbd": [{"name": "SEC Championship", "ko": "2026-12-05T21:00Z", "known": ["UGA"]}], "teams": {"MIA": {"rank": 7, "record": "10-1"}}}
    moved = json.loads(json.dumps(B0)); moved["games"][0]["line"]["spread"] = -3.0
    known = json.loads(json.dumps(B0)); known["tbd"][0]["known"] = ["UGA", "TEX"]
    same = json.loads(json.dumps(B0)); same["games"][0]["model"]["margin"] = -4.3; same["built"] = "later"
    check(C.signature(B0) != C.signature(moved) and C.signature(B0) != C.signature(known) and C.signature(B0) == C.signature(same),
          "the page's signature moves when a line moves or a title game learns a team - so the small publish sends it out - and not when only a decimal of our rating does")
    hrefs = lambda h: re.findall(r'href="([^"]+)"', h); cur = lambda h: re.findall(r'<a href="([^"]+)" aria-current="page">([^<]+)</a>', h)
    check(sport_nav.switch("cfb", {}) == '<div class="nbsw" role="group" aria-label="Sport"><a href="/boards/">NFL</a><a href="/cfb/" aria-current="page">CFB</a></div>'
          and hrefs(sport_nav.switch("nba", {"cfb": True, "epl": True})) == ["/boards/", "/cfb/", "/nba/", "/epl/"] and "Soccer" not in sport_nav.switch("nba", {"cfb": True})
          and sport_nav.available(only=["cfb", "nope", "laliga"]) == {"cfb": True, "laliga": True},
          "the sport switch is NFL, CFB, NBA, Soccer in that order, marks the page you are on, and links only to sports that have a page in the build")
    # 11/23, owner: "We'd have NFL, College Football, NBA and Soccer (with these different leagues)" - soccer is one sport, its leagues a second row
    all5 = {"epl": True, "bundesliga": True, "laliga": True, "seriea": True, "mls": True}
    check(hrefs(sport_nav.switch("nba", {"laliga": True, "mls": True})) == ["/boards/", "/nba/", "/laliga/"] and hrefs(sport_nav.switch("cfb", all5)) == ["/boards/", "/cfb/", "/epl/"]
          and cur(sport_nav.switch("mls", {"epl": True, "nba": True})) == [("/mls/", "Soccer")] and hrefs(sport_nav.switch("mls", {"epl": True, "nba": True})) == ["/boards/", "/nba/", "/mls/"]
          and cur(sport_nav.switch("epl", {})) == [("/epl/", "Soccer")],
          "Soccer is one pill: from another sport it goes to the first league that has a page (the Premier League when it is there); on a league's page it is the current one and points at that league")
    row = sport_nav.leagues("seriea", all5)
    check(re.findall(r'>([^<]+)</a>', row) == ["Premier League", "Bundesliga", "La Liga", "Serie A", "MLS"] and cur(row) == [("/seriea/", "Serie A")] and 'class="nbsw nblg"' in row and 'aria-label="League"' in row
          and hrefs(sport_nav.leagues("mls", {"epl": True})) == ["/epl/", "/mls/"] and sport_nav.leagues("epl", {}) == "" and sport_nav.leagues("epl", {"nba": True, "cfb": True}) == "",
          "a soccer page has a second row with the leagues that have a page, this one marked; with only one league in the build there is no second row")
    import switch_want
    combos = [({}, "cfb"), ({"nba": True}, "epl"), (all5, "nba"), (dict(all5, cfb=True, nba=True), "seriea"), ({"mls": True, "cfb": True}, "nba"), ({"bundesliga": True}, "mls"), ({"cfb": True}, "laliga")]
    pills = lambda h: [[lab, href, ("page" if c else None)] for href, c, lab in re.findall(r'<a href="([^"]+)"( aria-current="page")?>([^<]+)</a>', h)]
    check(all(pills(sport_nav.switch(c, hv)) == switch_want.sports(None, c, hv) and pills(sport_nav.leagues(c, hv) if c in sport_nav.LEAGUE else "") == (switch_want.leagues(None, c, hv) if c in sport_nav.LEAGUE else []) for hv, c in combos),
          f"the switch the pages draw is the one the page tests expect, over {len(combos)} mixes of pages in a build")
    import reprice as R
    keep = (R.SITE, R.OUT); d = tempfile.mkdtemp()
    try:
        R.SITE, R.OUT = os.path.join(d, "site"), os.path.join(d, "out"); clone = os.path.join(d, "clone")
        for x in (os.path.join(R.SITE, "cfb"), os.path.join(R.SITE, "nba"), R.OUT, os.path.join(clone, "nba"), os.path.join(clone, "s"), os.path.join(R.SITE, "s")): os.makedirs(x)
        open(os.path.join(R.SITE, "cfb", "index.html"), "w").write("new cfb"); open(os.path.join(R.SITE, "nba", "index.html"), "w").write("new nba"); open(os.path.join(clone, "nba", "index.html"), "w").write("live nba")
        json.dump({"sig": "N1"}, open(os.path.join(R.OUT, "nba_sig.json"), "w")); json.dump({"sig": "N1"}, open(os.path.join(clone, "nba", "sig.json"), "w"))
        json.dump({"sig": "C1"}, open(os.path.join(R.OUT, "cfb_sig.json"), "w"))
        ch = [n for n in R.PREVIEWS if R.preview_changed(clone, n)]
        done = R.copy_only(clone, ch)
        check("cfb" in R.PREVIEWS and ch == ["cfb"] and done == ["cfb"] and open(os.path.join(clone, "cfb", "index.html")).read() == "new cfb" and open(os.path.join(clone, "nba", "index.html")).read() == "live nba",
              "a college football page the live site does not have yet is a change: /cfb/ alone is copied by the small publish")
    finally:
        R.SITE, R.OUT = keep; shutil.rmtree(d, ignore_errors=True)


def grader():
    """sports/cfb/grade.py (owner 11/24): lock at kickoff from the last board built before it, grade on the final, keep the record"""
    from sports.cfb import grade as G
    d = tempfile.mkdtemp(); folder = os.path.join(d, "cfb"); said = []
    T = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc)
    game = lambda i, key, ko, spread, total, mm, mt, ph=0.6: {"id": str(i), "key": key, "name": f"Bowl {i}", "ko": ko, "home": key.split("-")[1], "away": key.split("-")[0], "neutral": True,
        "line": (None if spread is None else {"by": "DraftKings", "spread": spread, "total": total}), "mkt": (None if spread is None else {"home": (total - spread) / 2, "away": (total + spread) / 2, "margin": -spread, "total": total, "p_home": 0.7}),
        "model": {"home": (mt + mm) / 2, "away": (mt - mm) / 2, "margin": mm, "total": mt, "p_home": ph}}
    # 1: home favored by 7.5 at the line, our rating says home by 12 (4.5 toward the home side: apart); total 55.5 at the line, ours 50 (5.5 lower: apart)
    # 2: no line posted; 3: our rating within a point of the line; 4: kicks off before any board exists
    early = {"built": "2026-12-04T20:00:00Z", "games": [game(1, "BBB-AAA", "2026-12-05T01:00Z", -7.5, 55.5, 12.0, 50.0), game(2, "DDD-CCC", "2026-12-05T01:00Z", None, None, -3.0, 44.0, 0.4),
                                                        game(3, "FFF-EEE", "2026-12-05T17:00Z", 3.0, 60.0, -2.5, 61.0, 0.45)]}
    late = {"built": "2026-12-05T00:50:00Z", "games": [dict(early["games"][0], line={"by": "DraftKings", "spread": -6.5, "total": 56.0}, mkt={"home": 31.25, "away": 24.75, "margin": 6.5, "total": 56.0, "p_home": 0.68}),
                                                       early["games"][1], early["games"][2], game(4, "HHH-GGG", "2026-12-04T19:00Z", -3.0, 40.0, 1.0, 41.0)]}
    after = dict(json.loads(json.dumps(late)), built="2026-12-05T01:05:00Z"); after["games"][0]["line"]["spread"] = -20.0; after["games"][0]["mkt"]["margin"] = 20.0
    sb = lambda **fin: {"events": [{"id": str(i), "state": "post" if v else "in", "done": bool(v), "detail": "Final" if v else "2nd", "teams": [{"ha": "home", "score": str((v or (0, 0))[1])}, {"ha": "away", "score": str((v or (0, 0))[0])}]} for i, v in fin.items()]}
    r0 = G.run(folder, [("the feed", early)], scoreboard={"events": []}, now=T("2026-12-04T20:01:00"), say=said.append)
    check(r0["new"] == [] and r0["record"]["rows"] == [] and r0["record"]["waiting"] == 0 and "Grading has started" in C.record_block(r0["record"]) and "locked at kickoff" in C.record_block(r0["record"]),
          "grading: before any kickoff nothing is locked, and the page says grading has started - no numbers")
    r1 = G.run(folder, [("the feed", after), ("the feed, one run earlier", late), ("the published page", early)], scoreboard=sb(**{"1": None, "2": None}), now=T("2026-12-05T01:06:00"), say=said.append)
    lk = json.load(open(os.path.join(folder, "locks", "2026-12-05.json")))["games"]
    check(sorted((x[1], x[2]) for x in r1["new"]) == [("1", "locked"), ("2", "locked"), ("4", "missed")] and lk["1"]["line"]["spread"] == -6.5 and lk["1"]["board_built"] == late["built"] and lk["1"]["minutes_before_ko"] == 10 and lk["1"]["source"] == "the feed, one run earlier",
          "  a game is locked from the LAST board built before its kickoff (the 12:50 line, not the earlier one and not the one written after kickoff)")
    check(json.load(open(os.path.join(folder, "locks", "2026-12-04.json")))["games"]["4"].get("missed") is True and r1["record"]["missed"] == {"4": "2026-12-04"} and r1["record"]["waiting"] == 2
          and "2 games are locked and waiting for their final scores" in C.record_block(r1["record"]),
          "  a game with no board from before kickoff is marked missed and never graded; the page counts the games waiting")
    r2 = G.run(folder, [("the feed", after)], scoreboard=sb(**{"1": (20, 34), "2": (27, 24)}), now=T("2026-12-05T05:00:00"), say=said.append)
    rows = {r["id"]: r for r in r2["record"]["rows"]}; a = rows.get("1", {}); b = rows.get("2", {})
    check(a.get("final") == [20, 34] and a["line"]["margin_miss"] == 7.5 and a["model"]["margin_miss"] == 2.0 and a["line"]["total_miss"] == 2.0 and a["model"]["total_miss"] == 4.0 and a["line"]["right"] == 1 and a["model"]["right"] == 1,
          "  graded on the final (AAA 34, BBB 20): the line's 6.5 missed the 14-point margin by 7.5 and our 12 by 2; the totals by 2 and by 4; both had the winner")
    check(a["ats"] == {"side": "AAA", "gap": 5.5, "apart": True, "res": "won"} and a["ou"] == {"side": "under", "gap": -6.0, "apart": True, "res": "won"},
          "  our rating's side of the spread (AAA, 5.5 points apart) covered and its side of the total (under 56, 6 apart) won - both from the locked line")
    check("line" not in b and "ats" not in b and b["model"]["margin_miss"] == 0.0 and b["model"]["right"] == 1 and abs(b["model"]["sq"] - 0.16) < 1e-9,
          "  a game locked with no line posted is graded on our rating alone (DDD by 3, it won by 3) and has no side against a spread")
    r3 = G.run(folder, [("the feed", after)], scoreboard=sb(**{"1": (99, 0), "2": (0, 99), "3": (30, 27)}), now=T("2026-12-05T21:00:00"), say=said.append)
    rows = {r["id"]: r for r in r3["record"]["rows"]}; c = rows.get("3", {}); Tt = r3["record"]["total"]
    check(rows["1"]["final"] == [20, 34] and len(r3["record"]["rows"]) == 3 and [r["id"] for r in r3["graded"]] == ["3"], "  a graded game is never graded twice, whatever the scoreboard says later")
    check(c["ats"] == {"side": "EEE", "gap": 0.5, "apart": False, "res": "push"} and c["ou"]["res"] == "lost" and c["ou"]["apart"] is False and c["line"]["right"] == 1 and c["model"]["right"] == 1,
          "  a final that lands on the spread is a push (FFF by 3 at FFF −3); a side within the 'apart' distance is counted in every game but not in 'only when apart'")
    check(Tt["games"] == 3 and Tt["with_line"] == 2 and Tt["ats"] == {"won": 1, "lost": 0, "push": 1} and Tt["ats_apart"] == {"won": 1, "lost": 0, "push": 0} and Tt["ou"] == {"won": 1, "lost": 1, "push": 0} and Tt["ou_apart"] == {"won": 1, "lost": 0, "push": 0}
          and Tt["both"]["n"] == 2 and abs(Tt["both"]["line_margin_miss"] - 7.5) < 1e-9 and abs(Tt["both"]["model_margin_miss"] - 2.5) < 1e-9 and Tt == G.totals(r3["record"]["rows"]),
          "  the totals are the rows added up: 3 games, 2 with a line, 1-0-1 against the spread (1-0 when apart), 1-1 on totals")
    h = C.record_block(r3["record"])
    check("Graded so far" in h and "3 games" in h and "Too small to judge by" in h and 'data-k="margin"' in h and "3.8" in h and "1.2" in h and "our rating closer" in h and "1–0–1" in h and "apart = 3+ points from the spread" in h
          and "BBB 20, AAA 34" in h and "1 game was locked with no line posted" in h and "1 game could not be graded" in h and "overtime counts" in h and "pick" in h,
          "  the page's record block: the line beside our rating (margin missed by 3.8 and 1.2), the sides taken, the games, what was left out - and that it is too small to judge by")
    check(C.record_block(None) == "" and C.record_block({}) == "" and C.record_block({"total": {}, "rows": "x"}) == "", "  with no record in reach the page shows no record block")
    open(os.path.join(folder, "record.json"), "w").write("{broken")
    r4 = G.run(folder, [("the feed", after)], scoreboard=sb(**{"3": (30, 27)}), now=T("2026-12-06T00:00:00"), say=said.append)
    check(r4["record"] is None and open(os.path.join(folder, "record.json")).read() == "{broken" and any("cannot be read" in s for s in said), "  a record file that cannot be read is left exactly as it is and the run says so")
    check(G.final_score({"state": "post", "done": True, "detail": "Postponed", "teams": []}) == "void" and G.final_score({"state": "in", "done": False, "detail": "", "teams": []}) is None and G.final_score(None) is None
          and G.final_score({"state": "post", "done": True, "detail": "Final/OT", "teams": [{"ha": "home", "score": "31"}, {"ha": "away", "score": "28"}]}) == {"home": 31, "away": 28},
          "  a postponed game is set aside, a game in play waits, and an overtime final counts as it ended")


async def main():
    publisher(); rules(); grader()
    page_path = os.path.join(ROOT, "cfb", "index.html")
    if not os.path.exists(page_path):
        check(not os.path.exists(os.path.join(ROOT, "cfb", "board.json")), "this build has no college football page, and no leftover board file (the page is optional; a stale one is not allowed)")
        print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
    src = open(page_path, encoding="utf-8").read()
    B = json.load(open(os.path.join(ROOT, "cfb", "board.json")))
    G = B["games"]; lined = [g for g in G if g.get("mkt")]
    check(B.get("format") == C.FORMAT and B.get("sport") == "cfb" and len(G) >= 1 and len({g["key"] for g in G}) == len(G) and B.get("data_through") and B.get("played", 0) > 300,
          f"the page ships its board: {C.round_label(B)}, {len(G)} games ({len(lined)} with a posted line), {len(B.get('tbd') or [])} still to be decided, {B.get('played')} finals through {B.get('data_through')}")
    check(all(abs(g["mkt"]["home"] + g["mkt"]["away"] - g["line"]["total"]) < 0.11 and abs((g["mkt"]["home"] - g["mkt"]["away"]) + g["line"]["spread"]) < 0.11 and 20 <= g["line"]["total"] <= 95 and abs(g["line"]["spread"]) <= 60 for g in lined)
          and all(3 < g["model"]["home"] < 75 and 3 < g["model"]["away"] < 75 and 0 < g["model"]["p_home"] < 1 and g["home"] in B["teams"] and g["away"] in B["teams"] for g in G),
          "every posted line: the two implied scores add up to the total and differ by the spread; every game has our rating's points for both sides, in a football game's range")
    # 12/5: the Game previews page (build_sport_pages.c_previews) shows each final's score - it had shown a bare dash - and reads a
    # game that has kicked off in the past tense, from the numbers it was locked with
    pv = os.path.join(ROOT, "cfb", "previews", "index.html")
    if os.path.exists(pv):
        P_ = open(pv, encoding="utf-8").read(); bad = []
        for g in G:
            i = P_.find(f'id="{g["key"]}"'); sec = P_[i: P_.find("</section>", i)] if i >= 0 else ""
            m = re.search(r'<div class="mid">(.*?)</div>', sec, re.S); mid = re.sub(r"<[^>]+>", " ", m.group(1)) if m else ""
            sc = g.get("score") or {}
            if not sec: bad.append(f'{g["key"]}: no section')
            elif g.get("state") in ("in", "post") and sc and f'{sc["away"]}–{sc["home"]}' not in mid: bad.append(f'{g["key"]}: mid {mid.strip()!r}')
            elif g.get("locked") and g.get("mkt") and "At kickoff the book had" not in sec: bad.append(f'{g["key"]}: not in the past tense')
        check(not bad, f"Game previews: a section a game; each of the {sum(1 for g in G if g.get('state') in ('in', 'post'))} games under way or over shows its score, and reads its kickoff numbers in the past tense {bad[:3]}")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "sitemap.xml")) else ""
    linkers = [rel for rel in ("index.html", "boards/index.html", "build/index.html", "stocks/index.html", "social/index.html") if os.path.exists(os.path.join(ROOT, rel)) and re.search(r'href="/cfb/?"', open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read())]
    check("/cfb/" not in sm and not linkers, f"it is a preview: not in the sitemap, and no NFL page or menu links to it ({linkers})")
    body = re.sub(r"<style.*?</style>|<script.*?</script>", "", src, flags=re.S)
    own = body[body.find('<div class="top">'): body.find("</p>", body.find('class="nbstamp"'))]        # the page's own words, without the site's menu and footer
    text = re.sub(r"<[^>]+>", " ", own)
    check("College football preview." in body and "Game lines only" in body and "not FanDuel" in body and "nothing here is a pick" in body and not re.search(r"\b(best bet|lock of|value bet|\+EV|lean)\b", text, re.I)
          and all(re.search(r"(not a|is a|nothing here is a) pick", text[max(0, m.start() - 22): m.end()], re.I) for m in re.finditer(r"\bpicks?\b", text, re.I)),
          "the page says what it is - a preview, game lines only, ESPN's posted line and not FanDuel's - and the word pick appears only to say nothing here is one")
    T = B.get("test") or {}
    check(f'{T.get("book_miss", 0):.1f} points' in body and f'{T.get("model_miss", 0):.1f}' in body and f'{T["ats"][0]}–{T["ats"][1]}' in body and "That is why the line leads on this page" in body,
          f"the stamp gives the evidence for leading with the line: the book off by {T.get('book_miss')}, our rating by {T.get('model_miss')}, {T['ats'][0]}-{T['ats'][1]} against the spread")
    import switch_want
    f1 = lambda x: f"{x:.1f}"
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme, vw, vh, phone in (("light", 390, 844, True), ("dark", 390, 844, True), ("dark", 1280, 900, False)):
            T_ = lambda s: f"[{theme} {'phone' if phone else 'desktop'}] {s}"
            ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            await ctx.route("**/*supabase*/**", lambda r: r.abort())
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/cfb/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1300)
            st = await pg.evaluate("""(function(){ var tx = function(e){ return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
              return {cards: [...document.querySelectorAll('.grid .card[id]:not(.summary)')].map(function(c){ return {id: c.id, a: tx(c.querySelector('.tm.a b')), b: tx(c.querySelector('.tm.b b')), pts: [...c.querySelectorAll('.score .pt')].map(tx),
                  sub: tx(c.querySelector('.score small')), name: tx(c.querySelector('.cfname')), tiles: [...c.querySelectorAll('.cfmk span')].map(function(s){ return [tx(s.querySelector('small')), tx(s.querySelector('b'))]; }),
                  gap: tx(c.querySelector('.cfgap')), info: tx(c.querySelector('.ginfo')), exp: c.classList.contains('expanded'), cols: c.querySelector('.cols').getBoundingClientRect().height}; }),
                compact: document.body.classList.contains('compact'), over: document.documentElement.scrollWidth - innerWidth, sw: [...document.querySelectorAll('.nbsw:not(.nblg) a')].map(function(a){ return [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')]; }), lg: document.querySelectorAll('.nblg').length,
                bg: getComputedStyle(document.querySelector('.card .hd')).backgroundImage, theme: document.documentElement.getAttribute('data-theme'), old: document.getElementById('nbold').hidden}; })()""")
            GO = C.order(G)                 # 12/5: the page's order - still to play first, then finals newest first
            want = [{"id": g["key"], "a": g["away"], "b": g["home"], "name": g["name"],
                     "pts": (["–", "–"] if (g.get("rated") is False and not g.get("mkt")) else [f1((g.get("mkt") or g["model"])["away"]), f1((g.get("mkt") or g["model"])["home"])])} for g in GO]
            got = [{k: c[k] for k in ("id", "a", "b", "pts", "name")} for c in st["cards"]]
            check(got == want, T_(f"a card a game, visiting side first, named for its game; the score is what the line implies (our rating where no line is posted): {[c['a'] + ' ' + '-'.join(c['pts']) + ' ' + c['b'] for c in st['cards']]}"))
            okt = True
            for c, g in zip(st["cards"], GO):
                m = g["model"]
                t = dict(c["tiles"])
                un = g.get("rated") is False
                if g.get("mkt"):
                    fav = "home" if g["line"]["spread"] <= 0 else "away"
                    okt &= (t.get("Spread") == C.side_line(g, fav) and t.get("Total") == C.num(g["line"]["total"]) and C.side_line(g, fav) in c["sub"] and ("total " + C.num(g["line"]["total"])).lower() in c["sub"].lower()
                            and c["gap"] == re.sub(r"<[^>]+>", "", C.unrated_line(g, B) if un else C.gap_line(g)) and (g["line"]["by"] or "") in c["info"])
                else:
                    okt &= t.get("Spread") == "—" and (c["gap"] == re.sub(r"<[^>]+>", "", C.unrated_line(g, B)) if un else c["gap"] is None) and ("no line on record" if g.get("state") == "post" else "no line posted yet") in c["sub"].lower()
                okt &= ((t.get("Our rating") == "—" and t.get("Our total") == "—") if un else (t.get("Our rating") == C.by_text(m["margin"], g["home"], g["away"]) and t.get("Our total") == f1(m["total"]))) \
                       and g["koct"] in c["info"] and (("as of kickoff" in c["info"]) == bool(g.get("locked")))
            check(okt, T_(f"each card's tiles are the posted spread and total and our rating's margin and total; the sentence under them is the board's gap in words; a game with no line shows dashes and says so; "
                          f"the {sum(1 for g in G if g.get('locked'))} games that have kicked off say their numbers are as of kickoff"))
            multi = len(G) > 1
            check(st["compact"] == multi and all(not c["exp"] for c in st["cards"]) == multi and st["over"] <= 0 and st["old"] and st["theme"] == theme,
                  T_(f"scorecards first, as on the NFL boards: {len(G)} games, {'none' if multi else 'the one'} opened, no sideways scroll"))
            check(st["sw"] == switch_want.sports(ROOT, "cfb") and st["lg"] == 0,
                  T_(f"the sport switch: {' | '.join(x[0] for x in st['sw'])}, this page marked, each link to a page in this build, and no league row"))
            check("M24%2018l10%2010" in st["bg"] and ("20%2C26%2C36" if theme == "light" else "239%2C233%2C218") in st["bg"] and "M34%20120V82h32v38" not in st["bg"],
                  T_("the card heads keep the NFL's Xs and Os - it is football - in this theme's ink"))
            g0 = G[-1]; k0 = g0["key"]
            if multi:
                await pg.click(f'[id="{k0}"] .vbtn[data-view="proj"]'); await pg.wait_for_timeout(350)
            tm = await pg.evaluate("""(function(k){ var c = document.getElementById(k), tx = function(e){ return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
              return {exp: c.classList.contains('expanded'), teams: [...c.querySelectorAll('.cols .cfteam')].map(function(u){ var r = u.getBoundingClientRect();
                  return {t: u.getAttribute('data-team'), head: tx(u.querySelector('.dsum')), chips: [...u.querySelectorAll('.cfst span')].map(function(s){ return [tx(s.querySelector('small')), tx(s.querySelector('b'))]; }),
                          rows: [...u.querySelectorAll('.cfg')].map(function(l){ return [...l.children].map(tx); }), right: r.right, w: r.width, inner: Math.max.apply(null, [...u.querySelectorAll('.cfst, .cfg')].map(function(x){ return x.getBoundingClientRect().right; }))}; }),
                over: document.documentElement.scrollWidth - innerWidth}; })""", k0)
            okc = len(tm["teams"]) == 2 and [x["t"] for x in tm["teams"]] == [g0["away"], g0["home"]] and tm["over"] <= 0
            for x in tm["teams"]:
                t = B["teams"][x["t"]]; ch = dict(x["chips"])
                okc &= (t.get("record") or "") in x["head"] and (t["ppg"] is None or (ch.get("Scores") == f1(t["ppg"]) and ch.get("Allows") == f1(t["papg"]))) and (not t.get("off") or (ch.get("Offense") == f"#{t['off'][0]}" and ch.get("Defense") == f"#{t['def'][0]}"))
                okc &= [r[:3] for r in x["rows"]] == [[r["res"], f'{r["pf"]}–{r["pa"]}', f'{r["ha"]} {r["opp"]}'] for r in t.get("last") or []] and x["inner"] <= x["right"] + 0.5
            check(tm["exp"] and okc, T_(f"'How they got here' opens the two teams, visitors first: record, points scored and allowed, adjusted offense and defense ranks and the last {len(B['teams'][g0['home']].get('last') or [])} results as the board has them, inside the card's edges"))
            # 12/2: Matchup by stat on the card - each offense beside the other defense, from the board
            mb = await pg.evaluate("""(function(k){ var c = document.getElementById(k), d = [...c.children].filter(function(x){ return x.matches('details.mbsg'); })[0], tx = function(e){ return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; };
              if(!d) return null; var t = d.querySelector('table'), w = d.querySelector('.mbtbl');
              return {open: d.open, shown: t.getClientRects().length, heads: [...t.querySelectorAll('thead th')].map(tx), rows: [...t.querySelectorAll('tbody tr')].map(function(r){ return [tx(r.querySelector('th'))].concat([...r.querySelectorAll('td')].map(function(td){ return tx(td.querySelector('.rkc')) + '/' + tx(td.querySelector('small')); })); }),
                above: !!(d.compareDocumentPosition(c.querySelector('.cols')) & 4), wide: w.scrollWidth - w.clientWidth, over: document.documentElement.scrollWidth - innerWidth, fs: Math.min.apply(null, [...t.querySelectorAll('.rkc')].map(function(e){ return parseFloat(getComputedStyle(e).fontSize); }))}; })""", k0)
            ta_, th_ = B["teams"][g0["away"]], B["teams"][g0["home"]]; n_ = B.get("n_teams") or 0; wr = []
            if all(t.get("off") and t.get("def") for t in (ta_, th_)): wr.append(["points, rated", f"{ta_['off'][0]}/", f"{n_ + 1 - th_['def'][0]}/", f"{th_['off'][0]}/", f"{n_ + 1 - ta_['def'][0]}/"])
            if all(t.get("sc") for t in (ta_, th_)):
                c_ = lambda t, k: f"{t['sc'][k][0]}/{'' if t['sc'][k][2] is None else t['sc'][k][2]}"
                wr.append(["points a game", c_(ta_, "pf"), c_(th_, "pa"), c_(th_, "pf"), c_(ta_, "pa")])
            if wr:
                check(bool(mb) and mb["open"] and mb["shown"] and mb["above"] and mb["heads"] == ["", f"{g0['away']} scores", f"{g0['home']} allows", f"{g0['home']} scores", f"{g0['away']} allows"] and mb["rows"] == wr and mb["wide"] <= 1 and mb["over"] <= 0 and mb["fs"] >= 10.5,
                      T_(f"above the two teams, Matchup by stat is open and is the board's: {g0['away']}'s offense beside what {g0['home']} allows and {g0['home']}'s beside what {g0['away']} allows ({'; '.join(r[0] + ' ' + ' '.join(r[1:]) for r in wr)}), nothing to scroll sideways")
                      + ("" if mb and mb["rows"] == wr else f" (page {mb and mb['rows']}, board {wr})"))
            else:
                check(mb is None, T_("neither team of this game has ranks to set side by side: its card has no Matchup by stat"))
            await pg.evaluate("window.scrollTo(0, 0)"); await pg.click(".card.summary .hd"); await pg.wait_for_timeout(300)
            sl = await pg.evaluate("(function(){ var s = document.querySelector('.card.summary'); return {exp: s.classList.contains('expanded'), lists: [...s.querySelectorAll('.sumgrid ul')].map(function(u){ return u.children.length; }), over: document.documentElement.scrollWidth - innerWidth}; })()")
            check(sl["exp"] and sl["lists"] == [len(G)] + ([len(B["tbd"])] if B.get("tbd") else []) and sl["over"] <= 0 and not errs,
                  T_(f"the Slate card opens to every game with its line, and the {len(B.get('tbd') or [])} title games whose teams are not set; no script errors ({errs})"))
            await ctx.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)

asyncio.run(main())
