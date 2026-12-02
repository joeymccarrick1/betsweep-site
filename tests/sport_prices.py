"""The price job's timing (sports/snapshot_prices.py), with no network and no key: when a match is owed a FanDuel pull, how the odds
service's event is matched to the line-up feed's match, and what a run writes.

  python3 tests/sport_prices.py

Owner 12/2: "once lineups come out a lot of Fanduel lines get updated too. That's when people mostly make bets on soccer" - so the
second pull of a match follows its elevens (a minute on) instead of being taken three hours out.
"""
import datetime as dt, io, json, os, sys, tempfile, contextlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sports import snapshot_prices as SP

OK = BAD = 0
def check(name, cond, detail=""):
    global OK, BAD
    if cond: OK += 1
    else: BAD += 1; print(f"FAIL  {name}  {detail}")

KO = dt.datetime(2026, 12, 2, 20, 15, tzinfo=dt.timezone.utc)
EV = {"id": "ev1", "commence_time": "2026-12-02T20:15:00Z", "home_team": "Brentford", "away_team": "Arsenal"}
def at(minutes_before): return KO - dt.timedelta(minutes=minutes_before)
def z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def due(now_before, snaps=(), posted=None, sizes=None, **k):
    return SP.due(EV, [z(at(m)) for m in snaps], at(now_before), posted=(at(posted) if isinstance(posted, (int, float)) and not isinstance(posted, bool) else posted), sizes=sizes, **k)

# 1. the day before
check("a match a day out with nothing saved is owed its early pull", due(20 * 60) == "early")
check("... and nothing once it has one", due(20 * 60, [21 * 60]) is None)
check("nothing more than 30 hours out", due(31 * 60) is None)
check("nothing in the last six minutes", due(5) is None and due(5, [20 * 60], posted=70) is None)

# 2. the old three-hour pull is gone: it came before the elevens
check("three hours out, early pull saved, no elevens: nothing owed", due(170, [20 * 60], posted=False) is None and due(170, [20 * 60]) is None)
check("ninety minutes out, no elevens yet: still nothing", due(90, [20 * 60], posted=False) is None)

# 3. after the elevens, a minute on (the feed is already a quarter of an hour behind the clubs, so there is nothing to wait for)
check("elevens posted half a minute ago: wait", due(69.5, [20 * 60], posted=70) is None)
check("elevens posted two minutes ago: owed", due(68, [20 * 60], posted=70) == "lineups")
check("... and not twice", due(55, [20 * 60, 68], posted=70) is None)
check("a pull taken before the minute was up does not count", due(59, [20 * 60, 69.5], posted=70) == "lineups")
check("one taken right at the minute does", due(59, [20 * 60, 69], posted=70) is None)
check("no early pull at all, elevens just in: wait, then one pull", due(69.5, [], posted=70) is None and due(68, [], posted=70) == "lineups")
check("a longer wait can be asked for", due(59, [20 * 60], posted=70, settle=15.0) is None and due(54, [20 * 60], posted=70, settle=15.0) == "lineups")
check("elevens in but the feed kept no time: owed at once", due(66, [20 * 60], posted=True) == "lineups")
check("... once", due(60, [20 * 60, 66], posted=True) is None)

# 4. no line-up feed in reach: one pull in the last 45 minutes
check("no feed, 50 minutes out: not yet", due(50, [20 * 60]) is None)
check("no feed, 44 minutes out: owed at the close", due(44, [20 * 60]) == "late")
check("... once", due(30, [20 * 60, 44]) is None)
check("the feed lists the match and never shows elevens: the same fallback", due(44, [20 * 60], posted=False) == "late")
check("elevens show up after the fallback pull: it already counts (FanDuel moves on the club's team news, not on the feed)", due(25, [20 * 60, 44], posted=40) is None)
check("a hand pull 45 minutes out counts as the pull after the elevens", due(40, [20 * 60, 45], posted=70) is None)

# 5. one retry when the pull after the elevens came back thin
check("thin (8 markets before, 3 after), ten minutes on: wait", due(49, [20 * 60, 59], posted=70, sizes=[8, 3]) is None)
check("thin, a quarter of an hour on: one more", due(43, [20 * 60, 59], posted=70, sizes=[8, 3]) == "again")
check("... and only one", due(30, [20 * 60, 59, 43], posted=70, sizes=[8, 3, 8]) is None and due(20, [20 * 60, 59, 43], posted=70, sizes=[8, 3, 3]) is None)
check("as many markets as before: no retry", due(40, [20 * 60, 59], posted=70, sizes=[8, 8]) is None)
check("sizes not recorded (snapshots from before 12/2): no retry", due(40, [20 * 60, 59], posted=70) is None and due(40, [20 * 60, 59], posted=70, sizes=[None, 5]) is None)
check("no retry inside the last twelve minutes", due(11, [20 * 60, 27], posted=38, sizes=[8, 3]) is None)

# 6. matching the odds service's event to the feed's match
check("fold", SP.fold("Brighton & Hove Albion") == "brighton and hove albion" and SP.fold("AFC Bournemouth") == "bournemouth" and SP.fold("Nott'm Forest") == "nott m forest")
check("same club: short and long names", SP.same_club("Newcastle", "Newcastle United") and SP.same_club("Brighton and Hove Albion", "Brighton & Hove Albion") and SP.same_club("Bournemouth", "AFC Bournemouth") and SP.same_club("Tottenham Hotspur", "Tottenham"))
check("never City for United", not SP.same_club("Manchester City", "Manchester United") and not SP.same_club("", "Arsenal") and not SP.same_club(None, None))
FEED = {"mirrored": "2026-12-02T19:20:00Z", "matches": [
    {"id": "1", "date": "2026-12-02T19:30Z", "state": "pre", "posted": True, "teams": [{"name": "Manchester City"}, {"name": "Leeds United"}]},
    {"id": "2", "date": "2026-12-02T20:15Z", "state": "pre", "posted": True, "posted_at": "2026-12-02T19:06:00Z", "teams": [{"name": "Brentford"}, {"name": "Arsenal"}]},
    {"id": "3", "date": "2026-12-02T20:15Z", "state": "pre", "posted": False, "teams": [{"name": "Newcastle United"}, {"name": "Manchester United"}]},
    {"id": "4", "date": "2026-12-02T20:15Z", "state": "pre", "posted": True, "posted_at": "2026-12-02T19:08:00Z", "teams": [{"name": "AFC Bournemouth"}, {"name": "Brighton & Hove Albion"}]}]}
ev = lambda h, a, ko="2026-12-02T20:15:00Z": {"id": h, "commence_time": ko, "home_team": h, "away_team": a}
check("the elevens' time comes from the feed", SP.posted_for(EV, FEED) == dt.datetime(2026, 12, 2, 19, 6, tzinfo=dt.timezone.utc))
check("... by the odds service's own spellings", SP.posted_for(ev("Bournemouth", "Brighton and Hove Albion"), FEED) == dt.datetime(2026, 12, 2, 19, 8, tzinfo=dt.timezone.utc))
check("listed, no elevens yet: False", SP.posted_for(ev("Newcastle United", "Manchester United"), FEED) is False)
check("in with no time kept: True", SP.posted_for(ev("Manchester City", "Leeds United", "2026-12-02T19:30:00Z"), FEED) is True)
check("not listed: None", SP.posted_for(ev("Everton", "Aston Villa"), FEED) is None and SP.posted_for(EV, None) is None and SP.posted_for(EV, {}) is None)
check("one club of the two is not enough at another hour", SP.posted_for(ev("Arsenal", "Chelsea", "2026-12-03T20:15:00Z"), FEED) is None)
check("one club is enough at the same kickoff (a name the two sources spell apart)", SP.posted_for(ev("Brentford", "The Arsenal FC of London"), FEED) == dt.datetime(2026, 12, 2, 19, 6, tzinfo=dt.timezone.utc))
check("a broken row in the feed is passed over", SP.posted_for(EV, {"matches": [{"date": None, "teams": None}, FEED["matches"][1]]}) == dt.datetime(2026, 12, 2, 19, 6, tzinfo=dt.timezone.utc))
check("the feed's address takes a repository name only", SP.lineups("epl", repo="not a repo") is None and SP.lineups("nba", repo="a/b") is None)

# 7. FanDuel's numbers out of a link; the long link itself is dropped
L = "https://sportsbook.fanduel.com/addToBetslip?marketId[0]=42.123456&selectionId[0]=987654"
check("ids", SP.ids(L) == ("42.123456", "987654") and SP.ids("https://x.test/?marketId=1&selectionId=abc") == (None, None) and SP.ids(None) == (None, None))
S = SP.slim([{"key": "player_assists", "last_update": "t", "outcomes": [{"name": "Yes", "description": "Bukayo Saka", "price": 250, "link": L}]}])
check("slim", S == [{"key": "player_assists", "at": "t", "sid": None, "o": [{"n": "Yes", "d": "Bukayo Saka", "p": 250, "sid": "987654", "mid": "42.123456"}]}] and "link" not in json.dumps(S))

# 8. a whole run, with the odds service and the feed stood in for
class H(dict):
    def get(self, k, d=None): return dict.get(self, k, d)
def run(now, feed, markets, out, again=0, cap=1200):
    calls = []
    def get(path, params, timeout=30):
        calls.append(path)
        if path.endswith("/events"): return [dict(EV), {"id": "ev2", "commence_time": "2026-12-05T20:00:00Z", "home_team": "Everton", "away_team": "Aston Villa"}], H()
        if path.endswith("/markets"): return {"bookmakers": [{"key": "fanduel", "markets": [{"key": k} for k in ("h2h", "player_assists", "player_first_goal_scorer", "player_to_score_or_assist", "BAD KEY!")]}, {"key": "other", "markets": [{"key": "zzz"}]}]}, H({"x-requests-last": "1"})
        return {"bookmakers": [{"key": "fanduel", "link": LINK[0], "markets": [{"key": k, "last_update": "t", "outcomes": [{"name": "Yes", "price": 100, "link": L}]} for k in markets]}]}, H({"x-requests-last": str(len(markets)), "x-requests-remaining": "19000"})
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None): return now
    real = SP.get, SP.lineups, SP.dt.datetime, sys.argv, os.environ.get("ODDS_API_KEY")
    SP.get, SP.lineups = get, (lambda sport, repo=None, timeout=15: feed)
    SP.dt.datetime = Clock; sys.argv = ["x", "epl", "--out", out, "--again", str(again), "--cap", str(cap)]; os.environ["ODDS_API_KEY"] = "not-a-key"
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): rc = SP.main()
    finally:
        SP.get, SP.lineups, SP.dt.datetime, sys.argv = real[:4]
        if real[4] is None: os.environ.pop("ODDS_API_KEY", None)
        else: os.environ["ODDS_API_KEY"] = real[4]
    return rc, buf.getvalue(), calls

LINK = ["https://sportsbook.fanduel.com/soccer/english-premier-league/brentford-v-arsenal-35012345?tab=popular"]
check("FanDuel's page for a match is kept as a path, and only in the one shape", SP.ev_path(LINK[0]) == "soccer/english-premier-league/brentford-v-arsenal-35012345" and SP.ev_path("https://sportsbook.fanduel.com/soccer/x/y-12345/") == "soccer/x/y-12345"
      and all(SP.ev_path(x) is None for x in ("https://evil.test/soccer/x/y-12345", "https://sportsbook.fanduel.com/soccer/x/../y-12345", "https://sportsbook.fanduel.com/soccer/x/y", "http://sportsbook.fanduel.com/soccer/x/y-12345", "https://sportsbook.fanduel.com/navigation/nfl", None, "")))
check("a link in another shape is described for the log without its words", SP.shape("https://nj.sportsbook.fanduel.com/Soccer/EPL/a-v-b-123?x=secret") == "nj.sportsbook.fanduel.com/aaaaaa/aaa/a-a-a-999" and SP.shape(None) == "no link")

with tempfile.TemporaryDirectory() as out:
    EIGHT = SP.MARKETS["epl"]
    idx = lambda: json.load(open(os.path.join(out, "epl", "index.json")))
    use = lambda: json.load(open(os.path.join(out, "usage.json")))
    rc, log, calls = run(at(20 * 60), None, EIGHT, out)
    check("run 1: the early pull of the one match inside 30 hours", rc == 0 and [c.rsplit("/", 1)[-1] for c in calls] == ["events", "markets", "odds"] and idx()["ev1"]["mk"] == [8] and len(idx()["ev1"]["files"]) == 1 and "ev2" not in idx(), log)
    check("run 1: the log says so, and says the feed was not in reach", "1 owed a snapshot (1 early)" in log and "not in reach" in log, log)
    check("run 1: eight credits counted, and one for the one look at FanDuel's market list", use()["2026-12"]["epl"] == 9 and use()["account_left"] == 19000, str(use()))
    mkj = json.load(open(os.path.join(out, "epl", "markets.json")))
    check("the market list is saved once: FanDuel's keys only, the ones this job does not pull named, a score-or-assist key called out in the log",
          mkj["keys"] == ["h2h", "player_assists", "player_first_goal_scorer", "player_to_score_or_assist"] and mkj["unread"] == ["player_first_goal_scorer"] and mkj["event"] == "ev1" and "LOOKS LIKE SCORE OR ASSIST: player_to_score_or_assist" in log, log)
    check("to score or assist is one of the eight markets a pull asks for (found 12/2 in the service's own list of FanDuel's markets); totals, which no page read, is not",
          "player_to_score_or_assist" in SP.MARKETS["epl"] and "totals" not in SP.MARKETS["epl"] and len(SP.MARKETS["epl"]) == 8)
    r1 = json.load(open(os.path.join(out, "epl", idx()["ev1"]["files"][-1])))
    check("a snapshot keeps FanDuel's page for the match as a path", r1.get("ev") == "soccer/english-premier-league/brentford-v-arsenal-35012345" and "fanduel.com" not in json.dumps(r1))
    rc, log, calls = run(at(170), {"matches": []}, EIGHT, out)
    check("run 2, three hours out: nothing owed, nothing spent, the market list not asked for again", len(calls) == 1 and use()["2026-12"]["epl"] == 9 and "0 owed" in log, log)
    feed = {"matches": [dict(FEED["matches"][1], posted_at=z(at(70)))]}
    rc, log, calls = run(at(69.6), feed, EIGHT, out)
    check("run 3, elevens 24 seconds old: waits", len(calls) == 1 and "0 owed" in log and "1 with elevens" in log, log)
    LINK[0] = "https://sportsbook.fanduel.com/somewhere/else"
    rc, log, calls = run(at(59), feed, EIGHT[:3], out)
    r = json.load(open(os.path.join(out, "epl", idx()["ev1"]["files"][-1])))
    check("a link in a shape the job does not know is left out and its outline logged once", "ev" not in r and "is not the shape this job knows (sportsbook.fanduel.com/aaaaaaaaa/aaaa)" in log, log)
    check("run 4, eleven minutes after the elevens: the pull, marked as such", len(calls) == 2 and r["pull"] == "lineups" and idx()["ev1"]["mk"] == [8, 3] and "1 after the line-ups" in log, log)
    check("run 4: three markets came back, three credits", use()["2026-12"]["epl"] == 12, str(use()))
    rc, log, calls = run(at(50), feed, EIGHT, out)
    check("run 5, nine minutes after a thin pull: waits", len(calls) == 1, log)
    rc, log, calls = run(at(43), feed, EIGHT, out)
    check("run 6, sixteen minutes after it: the one retry", len(calls) == 2 and idx()["ev1"]["mk"] == [8, 3, 8] and "1 again" in log and use()["2026-12"]["epl"] == 20, log)
    rc, log, calls = run(at(30), feed, EIGHT, out)
    check("run 7: nothing more", len(calls) == 1 and len(idx()["ev1"]["snaps"]) == 3 == len(idx()["ev1"]["files"]), log)
    rc, log, calls = run(at(28), feed, EIGHT, out, again=1)
    check("a hand pull is still there and is marked", len(calls) == 2 and json.load(open(os.path.join(out, "epl", idx()["ev1"]["files"][-1])))["pull"] == "hand" and "1 by hand" in log, log)
    rc, log, calls = run(at(26), feed, EIGHT, out, again=1, cap=30)
    check("the month's cap still stops a pull", len(calls) == 1 and "cap of 30" in log and use()["2026-12"]["epl"] == 28, log)
    old = idx(); old["ev1"].pop("mk"); json.dump(old, open(os.path.join(out, "epl", "index.json"), "w"))
    rc, log, calls = run(at(24), feed, EIGHT, out, again=1)
    check("an index from before 12/2 (no market counts) is carried on", idx()["ev1"]["mk"] == [None, None, None, None, 8] and len(idx()["ev1"]["snaps"]) == 5, str(idx()["ev1"].get("mk")))
    check("the key is in no file and no log line", all("not-a-key" not in open(os.path.join(d, f)).read() for d, _, fs in os.walk(out) for f in fs) and "not-a-key" not in log)

# 9. what the pages read out of a snapshot: "to score or assist" with its price and its FanDuel numbers, and FanDuel's page for the match
import subprocess
import build_sport_pages as S
with tempfile.TemporaryDirectory() as T:
    g = lambda *a: subprocess.run(["git", "-C", T, "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True)
    g("init", "-q"); os.makedirs(os.path.join(T, "epl", "2026-12-02"))
    pm = lambda key, rows: {"key": key, "at": "t", "o": [dict(zip(("n", "d", "p", "pt", "sid", "mid"), r)) if r[3] is not None else {k: v for k, v in zip(("n", "d", "p", "pt", "sid", "mid"), r) if v is not None} for r in rows]}
    snap = {"id": "ev1", "home": "Brentford", "away": "Arsenal", "ko": "2026-12-02T20:15:00Z", "at": "2026-12-02T19:27:30Z", "ev": "soccer/english-premier-league/brentford-v-arsenal-35012345", "markets": [
        pm("player_goal_scorer_anytime", [("Yes", "Kevin Schade", 240, None, "87247538", "42.629837114")]), pm("player_assists", [("Over", "Kevin Schade", 400, 0.5, "87247538", "42.629915239")]),
        pm("player_to_score_or_assist", [("Yes", "Kevin Schade", 125, None, "87247538", "42.629915999"), ("Over", "Kevin Schade", 900, 1.5, "87247538", "42.629916000"), ("Yes", "Dango Ouattara", 150, None, "111", "not a number")])]}
    json.dump(snap, open(os.path.join(T, "epl", "2026-12-02", "ev1_x.json"), "w"))
    json.dump({"ev1": {"home": "Brentford", "away": "Arsenal", "ko": "2026-12-02T20:15:00Z", "snaps": ["2026-12-02T19:27:30Z"], "files": ["2026-12-02/ev1_x.json"]}}, open(os.path.join(T, "epl", "index.json"), "w"))
    g("add", "-A"); g("commit", "-qm", "prices"); g("update-ref", "refs/remotes/origin/sport-prices", "HEAD")
    keep = (S.CLONE, dict(S._FD)); S.CLONE = T; S._FD.clear()
    try:
        B = {"teams": {"BRE": {"name": "Brentford"}, "ARS": {"name": "Arsenal"}}, "matches": [{"id": "m1", "home": "BRE", "away": "ARS", "ko": "2026-12-02T20:15Z", "state": "pre"}]}
        P = {"name": "Schade", "full": "Kevin Schade", "match": "m1"}; O = {"name": "O.Dango", "full": "Dango Ouattara", "match": "m1"}
        leg = lambda p, s_, ln=1: {"p": p, "s": s_, "ln": ln}
        d = S.fd_prices("epl", B).get("m1") or {}
        check("the pages read FanDuel's own price for to score or assist, and its market and selection numbers for the link",
              S.fd_leg("epl", B, leg(P, "ga")) == 125 and S.fd_leg_ids("epl", B, leg(P, "ga")) == ["42.629915999", "87247538"] and S.fd_leg("epl", B, leg(P, "goal")) == 240 and S.fd_leg("epl", B, leg(P, "assist")) == 400, str(d)[:300])
        check("a price whose market number is not a number keeps its price and gets no link; a 1.5 line of the market is not this leg", S.fd_leg("epl", B, leg(O, "ga")) == 150 and S.fd_leg_ids("epl", B, leg(O, "ga")) is None and d["pl"]["kevin schade"]["ga"] == 125)
        check("FanDuel's page for the match becomes one address, from the kept path alone", S.fd_event("epl", B, "m1") == "https://sportsbook.fanduel.com/soccer/english-premier-league/brentford-v-arsenal-35012345" and S.fd_event("epl", B, "nope") is None)
        check("the newest prices' time is part of the league's signature", S.fd_sig("epl") == "|fd:m1@2026-12-02T19:27:30Z" and S.fd_sig("laliga") == "")
    finally:
        S.CLONE = keep[0]; S._FD.clear(); S._FD.update(keep[1])

print(f"sport prices: {OK} checks passed, {BAD} failed")
sys.exit(1 if BAD else 0)
