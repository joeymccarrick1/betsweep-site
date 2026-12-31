"""ESPN (and Fantasy Premier League) mirrors for the sports beyond the NFL.

Owner 11/22 3:27 PM: "Let's start adding nba, college football, and epl." Asked the same hour whether the site's background jobs may
pull their data: "Yes add them".

Kept apart from .github/feeds.py on purpose - its own workflow (feeds-sports.yml) and its own orphan branch (`feeds-sports`) - so
nothing here can slow, break or overwrite the NFL feed that the alerts function and the live grader read.

Every ~15 minutes, to the branch `feeds-sports` (raw.githubusercontent.com):
  meta.json            {"mirrored": ISO, "files": {"nba/scoreboard.json": {"ok": true, "n": 7}, ...}} - what worked, readable without a log
  nba/scoreboard.json  games from yesterday to tomorrow (US Central days): state, score, teams, tip, and ESPN's posted line with its provider
  nba/injuries.json    the league injury report, one line a player: team, name, status, ESPN's fantasy tag (GTD / OUT / OFS), note, date
  nba/box-<id>.json    every player's line for a game in progress or finished in the last 36 hours (a final is kept, not fetched again)
  nba/board.json       tonight's model board - written by sports/nba/publish.py on the generators branch, in this job's second step
  epl/scoreboard.json  matches from 3 days back to 10 days ahead
  epl/lineups.json     starting elevens and benches for matches within 100 minutes of kickoff, in play, or finished in the last day
  epl/fpl.json         the official Fantasy Premier League list: each player's availability flag, chance of playing and news line
  cfb/scoreboard.json  FBS games from 2 days back to 16 days ahead: ranks, records, bowl / playoff names, ESPN's posted line
  cbb/scoreboard.json  men's college basketball, Division I, from yesterday to two days ahead: ranks, records, ESPN's posted line (12/9).
                       Owner 12/9 11:49 PM, asked for his OK to add it to this file: "Do all the college sports builds."
  bun/ lal/ sea/ mls/  the Bundesliga, La Liga, Serie A and MLS (11/23) and (12/16) fra/ Ligue 1, each with: scoreboard.json (fixtures 3 days back to 10 ahead, with
                       the home, draw and away prices ESPN posts), lineups.json (as the Premier League's), and season.json - every
                       finished match of the season with each side's shots and a line for every player who took the field. The season
                       is filled in a few match summaries a run, newest first, and carried forward from the last run.
  ucl/                 the Champions League (12/9), the same three files. Owner 12/9 8:14 AM, asked for his OK to edit this file for
                       it: "Yes on ... champions league". Last in the list, so its season fills with what the others leave of a run.
  uel/ uecl/ fac/ efl/ the Europa League, Conference League, FA Cup, Carabao Cup, Copa del Rey, DFB-Pokal and Coppa Italia (12/13),
  cdr/ dfb/ cit/       the same three files; a cup's results are read from its scoreboard a day at a time (CUPS). Owner 12/13: "Add cup
                       and European matches to the soccer data and boards" (he OK'd this edit with full FanDuel props for them).
  ch2/season.json      the Championship's season only (12/13), so the English cups' clubs are rated on their league matches too.
A file that cannot be fetched this run keeps its last copy (meta says "stale") rather than vanishing.
No keys, no secrets: every address here is public.

    python3 .github/feeds_sports.py            # writes ./out ; reads ./prev (last run's branch) when it is there
    python3 .github/feeds_sports.py --selftest # parsing checks on made-up ESPN answers, no network
"""
import glob, json, os, shutil, subprocess, sys, datetime as dt

E = "https://site.api.espn.com/apis/site/v2/sports"
FPL = "https://fantasy.premierleague.com/api/bootstrap-static/"
OUT, PREV = "out", "prev"
META = {}
HOW = {}


def get(u, agent=None):
    urls = [u] + ([u.replace("site.api.espn.com", "site.web.api.espn.com")] if "site.api.espn.com" in u else [])
    for x in urls:
        try:
            return json.loads(subprocess.check_output(["curl", "-fsS", "--max-time", "25"] + (["-A", agent] if agent else []) + [x]))
        except Exception as e:
            print("fail", x, str(e)[:140])
    return None


def central(now):
    try:
        from zoneinfo import ZoneInfo
        return now.astimezone(ZoneInfo("America/Chicago"))
    except Exception:
        return now.astimezone(dt.timezone(dt.timedelta(hours=-6)))


def when(v):
    try:
        d = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def first(*xs):
    return next((x for x in xs if x is not None), None)


def american(x):
    """an American price as a whole number: '+310', '-145', 'EVEN', 310 -> 310 / -145 / 100; anything else -> None"""
    if isinstance(x, bool): return None
    if isinstance(x, (int, float)): return int(x) if abs(x) >= 100 else None
    t = str(x or "").strip().upper().replace("\u2212", "-")
    if t in ("EVEN", "EV"): return 100
    try:
        v = int(float(t))
        return v if abs(v) >= 100 else None
    except Exception:
        return None


def price(side):
    """the price ESPN shows for one side of a market: the closing one when it is there, else the opening one. The shape is
    {"close": {"odds": "-145", ...}, "open": {"odds": "-150"}}; any key holding an American price is taken, so a renamed key still reads."""
    for part in ("close", "open"):
        d = (side or {}).get(part) if isinstance(side, dict) else None
        if isinstance(d, dict):
            for k in ("odds", "american", "moneyLine", "price"):
                if american(d.get(k)) is not None: return american(d.get(k))
            for v in d.values():
                if isinstance(v, str) and american(v) is not None and not v.strip().lower().startswith(("o", "u")): return american(v)
    return None


def team(c):
    t = c.get("team") or {}
    rec = None
    for r in c.get("records") or []:
        if r.get("type") in ("total", "ytd") or r.get("name") in ("overall", "All Splits", "YTD"):
            rec = r.get("summary"); break
    if rec is None and c.get("records"):
        rec = (c["records"][0] or {}).get("summary")
    rank = (c.get("curatedRank") or {}).get("current")
    return {"id": t.get("id"), "abbr": t.get("abbreviation"), "name": t.get("displayName"), "short": t.get("shortDisplayName"), "color": t.get("color"), "alt": t.get("alternateColor"),
            "ha": c.get("homeAway"), "score": c.get("score"), "winner": c.get("winner"), "rank": rank if isinstance(rank, int) and 0 < rank <= 25 else None, "record": rec,
            "form": c.get("form"), "lines": [x.get("value") for x in (c.get("linescores") or [])]}


def event(e):
    c = (e.get("competitions") or [{}])[0]
    st = e.get("status") or c.get("status") or {}
    ty = st.get("type") or {}
    od = next((o for o in (c.get("odds") or []) if o), None) or {}
    odds = None
    if od:
        ml, tot = od.get("moneyline") or {}, od.get("total") or {}
        odds = {"by": (od.get("provider") or {}).get("name"), "details": od.get("details"), "spread": od.get("spread"), "total": od.get("overUnder"),
                "home_ml": first((od.get("homeTeamOdds") or {}).get("moneyLine"), price(ml.get("home"))), "away_ml": first((od.get("awayTeamOdds") or {}).get("moneyLine"), price(ml.get("away")))}
        # soccer has a third price, and ESPN's newer shape keeps prices under moneyline / total: kept only when they are there, so the other sports' lines read as before
        for k, v in (("draw_ml", first((od.get("drawOdds") or {}).get("moneyLine"), price(ml.get("draw")))), ("over", price(tot.get("over"))), ("under", price(tot.get("under")))):
            if v is not None: odds[k] = v
    return {"id": str(e.get("id")), "date": e.get("date"), "name": e.get("name"), "short": e.get("shortName"), "week": (e.get("week") or {}).get("number"), "stype": (e.get("season") or {}).get("type"),
            "note": [n.get("headline") for n in (c.get("notes") or []) if n.get("headline")], "state": ty.get("state"), "done": bool(ty.get("completed")),
            "detail": ty.get("shortDetail") or ty.get("detail"), "period": st.get("period"), "clock": st.get("displayClock"), "venue": (c.get("venue") or {}).get("fullName"), "city": ((c.get("venue") or {}).get("address") or {}).get("city"), "country": ((c.get("venue") or {}).get("address") or {}).get("country"),   # 12/1: where the stadium is, for the soccer boards' weather (sports/weather.py)
           
            "neutral": c.get("neutralSite"), "tv": [b for x in (c.get("broadcasts") or []) for b in (x.get("names") or [])], "teams": [team(x) for x in (c.get("competitors") or [])], "odds": odds}


def put(path, obj, n=None):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, "w"), separators=(",", ":"))
    META[path] = {"ok": True, "n": n}


def keep(path, why):
    """This run could not fetch it: carry last run's copy forward instead of deleting it from the branch."""
    src = os.path.join(PREV, path)
    if os.path.exists(src):
        p = os.path.join(OUT, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        shutil.copy(src, p)
        META[path] = {"ok": False, "stale": True, "why": why}
    else:
        META[path] = {"ok": False, "stale": False, "why": why}


GRADING = (("nba/locks/*.json", "nba/record.json", "nba/graded-*.json")
           # 11/22 night: the Premier League's (sports/epl/grade.py); 11/23: the same grader, a folder for each of the other leagues
           + tuple(f"{lg}/{pat}" for lg in ("epl", "bun", "lal", "sea", "mls", "fra", "ucl", "uel", "uecl", "fac", "efl", "cdr", "dfb", "cit") for pat in ("locks/*.json", "record.json", "graded-*.json"))     # 12/9: ucl; 12/13: the cups and European matches
           # 11/24: college football's (sports/cfb/grade.py): each postseason game locked at kickoff, and the record
           + ("cfb/locks/*.json", "cfb/record.json")
           # 12/9: college basketball's (sports/cbb/grade.py): a day's games locked at tip, the record, the last graded days
           + ("cbb/locks/*.json", "cbb/record.json", "cbb/graded-*.json"))


def carry():
    """The grading files (sports/nba/grade.py and sports/epl/grade.py in the generators - the second grades every soccer league, each in
    its own folder: each game's numbers locked at tip or kickoff, the running record, the last few nights, gameweeks or weeks player by
    player) live only on this branch, and the branch is rebuilt from
    nothing on every run. They are copied forward here, first, before a fetch or the model step can fail: one bad run must not cost
    the record. Returns how many files it carried."""
    n = 0
    for pat in GRADING:
        for src in sorted(glob.glob(os.path.join(PREV, pat))):
            dst = os.path.join(OUT, os.path.relpath(src, PREV))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(src, dst); n += 1
    return n


BRANCH = "feeds-sports"


def prev_ready(tries=3, pause=6, git=None, sleep=None):
    """Is the last run's branch where carry() will look - or is there truly none? -> (ok, what happened).

    12/9: the workflow fetches the branch into ./prev before this file runs, and its step treats a fetch that FAILED like a branch that
    does not exist ("no earlier feeds-sports branch"). On 2026-12-07 at 05:06Z one fetch failed: carry() found no ./prev, carried 0
    files, the run built every board and published - and every sport's locks, record and graded files were gone with the job green.
    So before anything is written: ./prev is there -> fine. It is not -> ask GitHub whether the branch exists. No such branch -> a
    first run, fine. It exists -> fetch it here (three tries, a few seconds apart); still missing -> NOT ok, and run() stops, so the
    steps after this one do not run, nothing is published and the branch stays as the last good run left it."""
    if os.path.isdir(PREV):
        return True, "in place"
    import subprocess, time
    if git is None:
        def git(*a):
            try:
                r = subprocess.run(["git", *a], capture_output=True, text=True, timeout=90)
                return r.returncode, r.stdout
            except Exception as e:
                return 1, type(e).__name__
    sleep = sleep or time.sleep
    code, heads = 1, ""
    for i in range(tries):
        code, heads = git("ls-remote", "--heads", "origin", BRANCH)
        if code == 0: break
        sleep(pause * (i + 1))
    if code != 0:
        return False, "GitHub could not be asked whether the feeds-sports branch exists"
    if not heads.strip():
        return True, "no earlier branch"
    for i in range(tries):
        if git("fetch", "-q", "--depth", "1", "origin", BRANCH)[0] == 0 and git("worktree", "add", "-q", PREV, "FETCH_HEAD")[0] == 0 and os.path.isdir(PREV):
            return True, "fetched here"
        sleep(pause * (i + 1))
    return False, "the feeds-sports branch exists and could not be fetched"


def prev(path):
    try:
        return json.load(open(os.path.join(PREV, path)))
    except Exception:
        return None


def scoreboard(sport, league, days_back, days_ahead, now, extra=""):
    """Events in a window of Central days, one request a day. ESPN answers 400 to a date range on these scoreboards (both range forms,
    every run of 11/22), so the range is only the fallback now, tried when not one day answers. meta.json says which way worked ("how")."""
    ct = central(now)
    days = [(ct + dt.timedelta(days=k)).strftime("%Y%m%d") for k in range(-days_back, days_ahead + 1)]
    out, seen, answered = [], set(), 0
    for d in days:
        j = get(f"{E}/{sport}/scoreboard?dates={d}{extra}") or get(f"{E}/{sport}/scoreboard?dates={d}&limit=200{extra}")
        if not j or "events" not in j:
            continue
        answered += 1
        for e in j.get("events") or []:
            if str(e.get("id")) not in seen:
                seen.add(str(e.get("id"))); out.append(event(e))
    if answered:
        HOW[league] = f"one request a day ({answered} of {len(days)} days answered)"
        return sorted(out, key=lambda e: str(e.get("date")))
    for how, q in (("range, limit 300", f"limit=300&dates={days[0]}-{days[-1]}"), ("range", f"dates={days[0]}-{days[-1]}")):
        j = get(f"{E}/{sport}/scoreboard?{q}{extra}")
        if j and "events" in j:
            HOW[league] = how
            return [event(e) for e in j.get("events") or []]
    return None


CBB_BACK, CBB_AHEAD = 1, 2     # Central days: yesterday (to grade its finals) to the day after tomorrow (books post a college line a day or so ahead)


def college_basketball(now, stamp):
    """Men's college basketball (12/9; owner: "Do all the college sports builds."). groups=50 is Division I - without it ESPN lists only
    the ranked teams' games - and a January Saturday has about 150 of them, so each day is asked for with room to spare (limit=400).
    Four requests a run. Game lines only on the site: Tennessee does not allow bets on individual college athletes. Returns how many
    games were mirrored, or None when no day answered (the last file is kept)."""
    ev = scoreboard("basketball/mens-college-basketball", "cbb", CBB_BACK, CBB_AHEAD, now, extra="&groups=50&limit=400")
    if ev is None:
        keep("cbb/scoreboard.json", "scoreboard did not answer"); return None
    put("cbb/scoreboard.json", {"mirrored": stamp, "events": ev}, len(ev)); META["cbb/scoreboard.json"]["how"] = HOW.get("cbb")
    return len(ev)


def nba_injuries(j, now):
    rows = []
    for t in j.get("injuries") or []:
        tn = t.get("displayName") or (t.get("team") or {}).get("displayName")
        for x in t.get("injuries") or []:
            d = x.get("details") or {}
            rows.append({"team": tn, "name": (x.get("athlete") or {}).get("displayName"), "status": x.get("status"), "fs": ((d.get("fantasyStatus") or {}).get("abbreviation")),
                         "type": d.get("type"), "note": x.get("shortComment"), "date": x.get("date"), "ret": d.get("returnDate")})
    return {"mirrored": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "injuries": [r for r in rows if r["name"]]}


def nba_box(j, ev):
    """One game's player lines from ESPN's summary: {id, state, done, teams, players: [{team, id, name, pos, starter, dnp, reason, s: {MIN, PTS, ...}}]}"""
    players = []
    for t in ((j.get("boxscore") or {}).get("players") or []):
        ab = (t.get("team") or {}).get("abbreviation")
        for blk in t.get("statistics") or []:
            keys = blk.get("labels") or blk.get("names") or blk.get("keys") or []
            for a in blk.get("athletes") or []:
                at = a.get("athlete") or {}
                players.append({"team": ab, "id": at.get("id"), "name": at.get("displayName"), "pos": (at.get("position") or {}).get("abbreviation"), "starter": bool(a.get("starter")),
                                "dnp": bool(a.get("didNotPlay")), "reason": a.get("reason"), "s": dict(zip(keys, a.get("stats") or []))})
    return {"id": ev["id"], "date": ev["date"], "state": ev["state"], "done": ev["done"], "detail": ev["detail"], "teams": [{"abbr": t["abbr"], "score": t["score"], "ha": t["ha"]} for t in ev["teams"]], "players": players}


def epl_lineup(j, ev):
    teams = []
    for r in j.get("rosters") or []:
        t = r.get("team") or {}
        xi, bench = [], []
        for p in r.get("roster") or []:
            at = p.get("athlete") or {}
            one = {"id": at.get("id"), "name": at.get("displayName"), "pos": (p.get("position") or {}).get("abbreviation"), "no": p.get("jersey"), "on": bool(p.get("subbedIn")), "off": bool(p.get("subbedOut"))}
            if p.get("formationPlace") not in (None, "", "0", 0): one["fp"] = str(p.get("formationPlace"))      # 12/2: his place in the formation (1-11), for the pages' pitch
            (xi if p.get("starter") else bench).append(one)
        teams.append({"abbr": t.get("abbreviation"), "name": t.get("displayName"), "ha": r.get("homeAway"), "formation": r.get("formation"), "xi": xi, "bench": bench})
    return {"id": ev["id"], "date": ev["date"], "state": ev["state"], "teams": teams, "posted": any(len(t["xi"]) >= 11 for t in teams)}


def lineup_seen(new, old, stamp):
    """`posted_at`: when this mirror FIRST saw the elevens (owner 12/2: "our soccer pages need to update immediately once lineups come
    out" and "once lineups come out a lot of Fanduel lines get updated too"). The price job pulls once after this time; the pages say it."""
    if new and new.get("posted"): new["posted_at"] = (old or {}).get("posted_at") or stamp
    return new


def fpl_trim(j, now):
    teams = {t.get("id"): t for t in j.get("teams") or []}
    el = [{"code": e.get("code"), "id": e.get("id"), "name": e.get("web_name"), "first": e.get("first_name"), "last": e.get("second_name"), "team": (teams.get(e.get("team")) or {}).get("short_name"),
           "pos": e.get("element_type"), "status": e.get("status"), "next": e.get("chance_of_playing_next_round"), "this": e.get("chance_of_playing_this_round"), "news": e.get("news") or None,
           "news_at": e.get("news_added"), "min": e.get("minutes"), "starts": e.get("starts")} for e in j.get("elements") or []]
    gw = [{"id": e.get("id"), "deadline": e.get("deadline_time"), "current": e.get("is_current"), "next": e.get("is_next"), "done": e.get("finished")} for e in j.get("events") or [] if e.get("is_current") or e.get("is_next")]
    return {"mirrored": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "teams": [{"id": t.get("id"), "code": t.get("code"), "name": t.get("name"), "short": t.get("short_name")} for t in teams.values()], "gameweeks": gw, "players": el}


SOCCER = (("ger.1", "bun", "Bundesliga"), ("esp.1", "lal", "La Liga"), ("ita.1", "sea", "Serie A"), ("usa.1", "mls", "MLS"), ("fra.1", "fra", "Ligue 1"),     # 12/16 Ligue 1 (owner OK, card 12/16 1:44 PM CT). ESPN's league, its folder on the branch, its name
          ("uefa.champions", "ucl", "Champions League"),                                                                          # 12/9 (owner: "Yes on ... champions league")
          # 12/13 cups and European matches (owner: "Add cup and European matches to the soccer data and boards"; he OK'd this edit by
          # picking full FanDuel props for them). After the leagues, so their seasons fill with what the leagues leave of a run.
          ("uefa.europa", "uel", "Europa League"), ("uefa.europa.conf", "uecl", "Conference League"), ("eng.fa", "fac", "FA Cup"),
          ("eng.league_cup", "efl", "Carabao Cup"), ("esp.copa_del_rey", "cdr", "Copa del Rey"), ("ger.dfb_pokal", "dfb", "DFB-Pokal"),
          ("ita.coppa_italia", "cit", "Coppa Italia"))
# A cup's club list is every club that entered (well over a hundred in the FA Cup and the Copa del Rey), so its results are not read
# from each club's schedule as a league's are. They are read from the competition's scoreboard a day at a time instead, from CUP_FROM
# to yesterday, CUP_DAYS days a run, newest first, and carried forward (season.json "scanned"); the club list is read for names only.
CUPS = ("uel", "uecl", "fac", "efl", "cdr", "dfb", "cit")
CUP_FROM, CUP_DAYS = dt.date(2026, 7, 1), 10
# Leagues read only so a cup's clubs can be rated on their league matches too (sports/soccer/publish.py JOINT): no page, no line-ups.
# The Championship: 24 of the FA Cup's and the Carabao Cup's clubs play there.
FIT_ONLY = (("eng.2", "ch2", "Championship"),)
SUMMARY_BUDGET = 110           # match summaries fetched in one run, over all leagues, while a season's past matches are being filled in
RESULTS_EVERY_H = 6            # how often each team's list of results is read again
T0 = dt.datetime.now(dt.timezone.utc)


def minute(txt):
    """a match clock as a whole minute of normal time: "61'" -> 61, "45'+2'" -> 45, "90'+4'" -> 90"""
    import re
    m = re.match(r"\s*(\d+)", str(txt or ""))
    return min(int(m.group(1)), 120) if m else None


def soccer_match(sm):
    """One finished match from ESPN's summary, small enough to keep a season of: the score, each side's shots, and a line for every
    player who took the field - [team id, player id, name, position, started (1/0), minutes, goals, assists, shots, on target, yellow, red].
    Minutes come from the substitution and red-card marks on each player (normal time only; a starter never taken off has 90)."""
    comp = (((sm.get("header") or {}).get("competitions") or [{}])[0])
    sides = {}
    for c in comp.get("competitors") or []:
        try: sides[c.get("homeAway")] = {"id": str((c.get("team") or {}).get("id") or c.get("id")), "score": int(float(c.get("score")))}
        except Exception: pass
    num = lambda v: (float(v) if str(v).replace(".", "", 1).lstrip("-").isdigit() else None) if v is not None else None
    stats = {}
    for t in (sm.get("boxscore") or {}).get("teams") or []:
        st = {x.get("name"): x.get("displayValue") for x in t.get("statistics") or []}
        stats[str((t.get("team") or {}).get("id"))] = {"sh": num(st.get("totalShots")), "sot": num(st.get("shotsOnTarget")), "pos": num(st.get("possessionPct")), "cor": num(st.get("wonCorners"))}
    players = []
    for r in sm.get("rosters") or []:
        tid = str((r.get("team") or {}).get("id"))
        for p in r.get("roster") or []:
            started, came = bool(p.get("starter")), bool(p.get("subbedIn"))
            if not started and not came: continue
            st = {x.get("name"): x.get("value") for x in p.get("stats") or []}
            on, off = (0 if started else None), 90
            for pl in p.get("plays") or []:
                m = minute((pl.get("clock") or {}).get("displayValue"))
                if m is None: continue
                if pl.get("substitution"):
                    if on is None: on = m                   # a substitute's first mark is his coming on
                    else: off = min(off, max(m, on))        # a starter's, or a substitute's second, is his going off
                elif pl.get("redCard") and on is not None: off = min(off, max(m, on))
            if on is None: on = 89                          # came on with no minute marked: a late change
            g = lambda k: int(st.get(k) or 0)
            at = p.get("athlete") or {}
            players.append([tid, str(at.get("id")), at.get("displayName"), (p.get("position") or {}).get("abbreviation"), int(started), max(1, off - on),
                            g("totalGoals"), g("goalAssists"), g("totalShots"), g("shotsOnTarget"), g("yellowCards"), g("redCards")])
    return {"d": comp.get("date"), "h": (sides.get("home") or {}).get("id"), "a": (sides.get("away") or {}).get("id"), "hs": (sides.get("home") or {}).get("score"),
            "as": (sides.get("away") or {}).get("score"), "st": stats, "p": players}


def soccer_results(sc):
    """a team's finished matches from its schedule: {event id: {d, h, a, hs, as}}"""
    out = {}
    for e in (sc or {}).get("events") or []:
        c = (e.get("competitions") or [{}])[0]
        ty = ((c.get("status") or e.get("status") or {}).get("type") or {})
        side = {}
        for x in c.get("competitors") or []:
            sv = x.get("score"); sv = sv.get("value") if isinstance(sv, dict) else sv
            try: side[x.get("homeAway")] = (str((x.get("team") or {}).get("id") or x.get("id")), int(float(sv)))
            except Exception: pass
        if len(side) == 2 and (ty.get("completed") or ty.get("state") == "post"):
            out[str(e.get("id"))] = {"d": e.get("date"), "h": side["home"][0], "a": side["away"][0], "hs": side["home"][1], "as": side["away"][1]}
    return out


def soccer_league(slug, lg, now, budget, fetch=None):
    """One league: its fixtures and lines (as the Premier League's), line-ups near kickoff, the club list, and season.json - every finished
    match of the season with its player lines, filled in a few summaries a run (newest first) and carried forward. Returns the summaries used."""
    fetch = fetch or get
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    ev = scoreboard(f"soccer/{slug}", lg, 3, 10, now)
    if ev is None: keep(f"{lg}/scoreboard.json", "scoreboard did not answer")
    else: put(f"{lg}/scoreboard.json", {"mirrored": stamp, "events": ev}, len(ev)); META[f"{lg}/scoreboard.json"]["how"] = HOW.get(lg)
    ups = {x["id"]: x for x in ((prev(f"{lg}/lineups.json") or {}).get("matches") or [])}
    got = {}
    for e in ev or []:
        t = when(e["date"])
        if t is None: continue
        mins = (t - now).total_seconds() / 60
        if not (-26 * 60 <= mins <= 100): continue
        old = ups.get(e["id"])
        if old and old.get("posted") and old.get("state") == "post": got[e["id"]] = old; continue
        s = fetch(f"{E}/soccer/{slug}/summary?event={e['id']}")
        if s and s.get("rosters"): got[e["id"]] = lineup_seen(epl_lineup(s, e), old, stamp)
        elif old: got[e["id"]] = old
    put(f"{lg}/lineups.json", {"mirrored": stamp, "matches": list(got.values())}, len(got))
    used, said = soccer_season(slug, lg, now, budget, ev, fetch)
    print(f"{lg}: {len(ev or [])} fixtures, {len(got)} line-ups, {said}")
    return used


def cup_results(slug, lg, A, now, last, fetch):
    """A cup's finished matches, from its scoreboard a day at a time (see CUPS): every day from CUP_FROM to yesterday is read once,
    CUP_DAYS a run, newest first, from four days back (the last three are in the league step's own fixture list, whose finals are
    added below as for every league). The club list every
    RESULTS_EVERY_H hours, for names and colours only; a club the list leaves out is taken from the scoreboard's own entry."""
    if last is None or (now - last).total_seconds() > RESULTS_EVERY_H * 3600 or not A.get("teams"):
        t = fetch(f"{E}/soccer/{slug}/teams")
        teams = [x.get("team") or {} for x in ((((t or {}).get("sports") or [{}])[0].get("leagues") or [{}])[0].get("teams") or [])]
        if teams:
            old = {x["id"]: x for x in A.get("teams") or []}
            old.update({str(x.get("id")): {"id": str(x.get("id")), "abbr": x.get("abbreviation"), "name": x.get("displayName"), "short": x.get("shortDisplayName"), "color": x.get("color"), "alt": x.get("alternateColor")} for x in teams})
            A["teams"] = list(old.values()); A["results_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    today = central(now).date(); scanned = set(A.get("scanned") or [])
    todo = [d for d in ((today - dt.timedelta(days=k)).strftime("%Y%m%d") for k in range(4, (today - CUP_FROM).days + 1)) if d not in scanned][:CUP_DAYS]
    have = {x["id"] for x in A.get("teams") or []}
    for d in todo:
        j = fetch(f"{E}/soccer/{slug}/scoreboard?dates={d}") or fetch(f"{E}/soccer/{slug}/scoreboard?dates={d}&limit=200")
        if not j or "events" not in j: continue
        scanned.add(d)
        for e in (event(x) for x in j.get("events") or []):
            t = {x.get("ha"): x for x in e.get("teams") or []}
            if e.get("state") != "post" or not e.get("done"): continue
            try: A["matches"].setdefault(e["id"], {}).update({"d": e["date"], "h": str(t["home"]["id"]), "a": str(t["away"]["id"]), "hs": int(float(t["home"]["score"])), "as": int(float(t["away"]["score"]))})
            except Exception: continue
            for x in t.values():
                if x.get("id") and str(x["id"]) not in have:
                    have.add(str(x["id"])); A.setdefault("teams", []).append({k: (str(x[k]) if k == "id" else x.get(k)) for k in ("id", "abbr", "name", "short", "color", "alt")})
    A["scanned"] = sorted(scanned)


def soccer_season(slug, lg, now, budget, ev, fetch=None):
    """<lg>/season.json: every finished match of the season with a line for every player who took the field - results from each club's
    schedule (now and then), details from each match's summary (a few a run, newest first), carried forward. `ev` is the league's mirrored
    fixture list, whose finals count too. Returns (summaries used, a line for the log)."""
    fetch = fetch or get
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    A = prev(f"{lg}/season.json") or {}
    if not isinstance(A.get("matches"), dict): A = {"matches": {}, "teams": [], "results_at": None}
    was = json.dumps(A, sort_keys=True)
    last = when(A.get("results_at"))
    if lg in CUPS:
        cup_results(slug, lg, A, now, last, fetch)
    elif last is None or (now - last).total_seconds() > RESULTS_EVERY_H * 3600 or not A.get("teams"):
        t = fetch(f"{E}/soccer/{slug}/teams")
        teams = [x.get("team") or {} for x in ((((t or {}).get("sports") or [{}])[0].get("leagues") or [{}])[0].get("teams") or [])]
        if teams:
            A["teams"] = [{"id": str(x.get("id")), "abbr": x.get("abbreviation"), "name": x.get("displayName"), "short": x.get("shortDisplayName"), "color": x.get("color"), "alt": x.get("alternateColor")} for x in teams]
            res, answered = {}, 0
            for x in A["teams"]:
                sc = fetch(f"{E}/soccer/{slug}/teams/{x['id']}/schedule")
                if sc is not None: answered += 1; res.update(soccer_results(sc))
            if answered >= max(1, len(A["teams"]) - 2):                     # nearly every club answered: the list of results is good
                for mid, r in res.items():
                    A["matches"].setdefault(mid, {}).update(r)
                A["results_at"] = stamp
    for e in ev or []:                                                      # finals on the scoreboard count too (cup-style rounds the schedules leave out)
        if e.get("state") == "post" and e.get("done"):
            t = {x.get("ha"): x for x in e.get("teams") or []}
            try: A["matches"].setdefault(e["id"], {}).update({"d": e["date"], "h": str(t["home"]["id"]), "a": str(t["away"]["id"]), "hs": int(t["home"]["score"]), "as": int(t["away"]["score"])})
            except Exception: pass
    used = 0
    todo = sorted((mid for mid, m in A["matches"].items() if "p" not in m and m.get("d")), key=lambda mid: str(A["matches"][mid].get("d")), reverse=True)
    for mid in todo:
        if used >= budget or (dt.datetime.now(dt.timezone.utc) - T0).total_seconds() > 330: break
        sm = fetch(f"{E}/soccer/{slug}/summary?event={mid}"); used += 1
        if sm and sm.get("rosters"):
            d = soccer_match(sm)
            if d["p"]: A["matches"][mid].update({k: v for k, v in d.items() if v is not None})
            else: A["matches"][mid]["p"] = []              # a summary with no player lines: not asked for again
    # stamped only when something in it changed: a run that learned nothing writes the same bytes as the last one, so the branch does not
    # gain a megabyte of new file every fifteen minutes (the MLS season alone is that big)
    if json.dumps(A, sort_keys=True) != was or not A.get("season_at"): A["season_at"] = stamp
    have = sum(1 for m in A["matches"].values() if "p" in m)
    put(f"{lg}/season.json", A, len(A["matches"])); META[f"{lg}/season.json"]["with_players"] = have
    return used, f"season {len(A['matches'])} finished matches ({have} with player lines, {len(todo) - min(used, len(todo))} to go), {len(A.get('teams') or [])} clubs"


# ---------------------------------------------------------------------------------------------------------------------------------
# The NBA's five positions (owner 11/23 7:37 AM: "For nba we can have all 5 standard positions SG, PG, PF, SF, C"). ESPN's box scores
# and rosters list only G / F / C this season; its depth charts name who plays PG, SG, SF, PF and C for each team, first choice first.
# nba/depth.json = {"mirrored", "teams": {"LAL": {"PG": [athlete ids, first choice first], "SG": [...], "SF": [...], "PF": [...], "C": [...]}}}
# Thirty requests, so it is read every DEPTH_EVERY_H hours and written again byte for byte in between.
DEPTH_EVERY_H = 6
NBA_TEAMS = range(1, 31)                       # ESPN's team ids


def nba_depth(now, fetch=None):
    fetch = fetch or get
    path = "nba/depth.json"
    old = prev(path) or {}
    last = when(old.get("mirrored"))
    if old.get("teams") and last is not None and 0 <= (now - last).total_seconds() < DEPTH_EVERY_H * 3600:
        keep(path, f"read every {DEPTH_EVERY_H} hours"); META[path]["ok"] = True
        return 0
    teams = {}
    for tid in NBA_TEAMS:
        j = fetch(f"{E}/basketball/nba/teams/{tid}/depthcharts")
        try:
            ab = ((j or {}).get("team") or {}).get("abbreviation")
            chart = {}
            for k, v in ((((j or {}).get("depthchart") or [{}])[0].get("positions")) or {}).items():
                ids = [str(a.get("id")) for a in (v.get("athletes") or []) if isinstance(a, dict) and a.get("id")]
                slot = str(((v.get("position") or {}).get("abbreviation")) or k).upper()
                if ids and slot in ("PG", "SG", "SF", "PF", "C"): chart[slot] = ids
            if ab and len(chart) == 5: teams[str(ab)] = chart
        except Exception:
            pass
    if len(teams) >= 25:                           # nearly every team answered: the list is good
        put(path, {"mirrored": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "teams": teams}, len(teams))
    else:
        keep(path, f"only {len(teams)} of {len(NBA_TEAMS)} depth charts answered")
    return len(NBA_TEAMS)


def run(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    ready, how = prev_ready()                    # 12/9: never publish without the last run's branch when there is one (see prev_ready)
    if not ready:
        print(f"::error::{how}. Stopping before anything is written: this run publishes nothing, and the grading records on the branch stay as the last run left them.")
        sys.exit(1)
    if how == "fetched here":
        print("::warning::the workflow's own fetch of the last run had failed (the 12/7 fault); it was fetched here instead and the run goes on with the records in place")
    os.makedirs(OUT, exist_ok=True)
    carried = carry()

    # ---- NBA
    ev = scoreboard("basketball/nba", "nba", 1, 1, now)
    if ev is None: keep("nba/scoreboard.json", "scoreboard did not answer")
    else: put("nba/scoreboard.json", {"mirrored": stamp, "events": ev}, len(ev)); META["nba/scoreboard.json"]["how"] = HOW.get("nba")
    j = get(f"{E}/basketball/nba/injuries")
    if not j or "injuries" not in j: keep("nba/injuries.json", "injuries did not answer")
    else:
        x = nba_injuries(j, now); put("nba/injuries.json", x, len(x["injuries"]))
    boxes = 0
    for e in ev or []:
        t = when(e["date"])
        if e["state"] not in ("in", "post") or t is None or (now - t).total_seconds() > 36 * 3600: continue
        path = f"nba/box-{e['id']}.json"
        old = prev(path)
        if old and old.get("done") and old.get("players"):
            keep(path, "final, kept from the last run"); META[path]["ok"] = True; boxes += 1; continue
        s = get(f"{E}/basketball/nba/summary?event={e['id']}")
        if not s or not (s.get("boxscore") or {}).get("players"): keep(path, "summary did not answer"); continue
        put(path, nba_box(s, e), None); boxes += 1
    try: nba_depth(now)
    except Exception as e:
        print(f"nba depth charts: FAILED - {str(e)[:200]}")
        if not os.path.exists(os.path.join(OUT, "nba/depth.json")): keep("nba/depth.json", "the depth-chart step failed")
    print(f"nba: {len(ev or [])} games, {boxes} box scores, injuries {'ok' if META.get('nba/injuries.json', {}).get('ok') else 'MISSING'}, "
          f"depth charts {len((prev('nba/depth.json') or {}).get('teams') or {}) if META.get('nba/depth.json', {}).get('stale') else META.get('nba/depth.json', {}).get('n')} teams"
          f"{' (kept)' if META.get('nba/depth.json', {}).get('stale') else ''}")

    # ---- Premier League
    ev = scoreboard("soccer/eng.1", "epl", 3, 10, now)
    if ev is None: keep("epl/scoreboard.json", "scoreboard did not answer")
    else: put("epl/scoreboard.json", {"mirrored": stamp, "events": ev}, len(ev)); META["epl/scoreboard.json"]["how"] = HOW.get("epl")
    ups = {x["id"]: x for x in ((prev("epl/lineups.json") or {}).get("matches") or [])}
    got = {}
    for e in ev or []:
        t = when(e["date"])
        if t is None: continue
        mins = (t - now).total_seconds() / 60
        if not (-26 * 60 <= mins <= 100): continue
        old = ups.get(e["id"])
        if old and old.get("posted") and old.get("state") == "post": got[e["id"]] = old; continue
        s = get(f"{E}/soccer/eng.1/summary?event={e['id']}")
        if s and s.get("rosters"): got[e["id"]] = lineup_seen(epl_lineup(s, e), old, stamp)
        elif old: got[e["id"]] = old
    put("epl/lineups.json", {"mirrored": stamp, "matches": list(got.values())}, len(got))
    j = get(FPL, agent="Mozilla/5.0 (X11; Linux x86_64) BetSweep-feeds")
    if not j or "elements" not in j: keep("epl/fpl.json", "the Fantasy Premier League list did not answer")
    else:
        x = fpl_trim(j, now); put("epl/fpl.json", x, len(x["players"]))
    print(f"epl: {len(ev or [])} matches, {len(got)} line-ups, fpl {'ok' if META.get('epl/fpl.json', {}).get('ok') else 'MISSING'}")
    epl_ev = ev

    # ---- college football (FBS)
    ev = scoreboard("football/college-football", "cfb", 2, 16, now, extra="&groups=80")
    if ev is None: keep("cfb/scoreboard.json", "scoreboard did not answer")
    else: put("cfb/scoreboard.json", {"mirrored": stamp, "events": ev}, len(ev)); META["cfb/scoreboard.json"]["how"] = HOW.get("cfb")
    print(f"cfb: {len(ev or [])} games")

    # ---- men's college basketball, Division I (12/9)
    try:
        print(f"cbb: {college_basketball(now, stamp) or 0} games")
    except Exception as e:                       # a new step must never cost the sports that were here before it
        print(f"::warning::the college basketball mirror failed ({type(e).__name__}: {e})"); keep("cbb/scoreboard.json", "the mirror step failed")

    # ---- the other soccer leagues (owner 11/23 1:10 AM: "get to building Bundesliga, La Liga, Serie A, and MLS"). Each on its own: one
    # league failing keeps its last files and does not stop the next.
    left = SUMMARY_BUDGET
    for slug, lg, name in SOCCER:
        try: left -= soccer_league(slug, lg, now, max(0, left))
        except Exception as e:
            print(f"{lg}: FAILED - {str(e)[:200]}")
            for f in ("scoreboard.json", "lineups.json", "season.json"):
                if not os.path.exists(os.path.join(OUT, lg, f)): keep(f"{lg}/{f}", "the league step failed")
    # The Premier League's season as ESPN has it, for ONE thing: where each player lines up (owner 11/23 7:37 AM: "more specific with
    # positions ... forward/striker, Right wing/Right mid, center mid/center attacking mid, right back"). The Premier League's numbers
    # stay on the public match data set; that set and the fantasy list know only goalkeeper, defender, midfielder, forward.
    try:
        used, said = soccer_season("eng.1", "epl", now, max(0, left), epl_ev)
        left -= used; print(f"epl (ESPN, for positions): {said}")
    except Exception as e:
        print(f"epl season: FAILED - {str(e)[:200]}")
        if not os.path.exists(os.path.join(OUT, "epl", "season.json")): keep("epl/season.json", "the season step failed")

    # 12/13: the leagues read only so the cups' clubs can be rated on their league matches too (FIT_ONLY): the season file alone
    for slug, lg, name in FIT_ONLY:
        try:
            used, said = soccer_season(slug, lg, now, max(0, left), None); left -= used; print(f"{lg} ({name}, for the cups' ratings): {said}")
        except Exception as e:
            print(f"{lg} season: FAILED - {str(e)[:200]}")
            if not os.path.exists(os.path.join(OUT, lg, "season.json")): keep(f"{lg}/season.json", "the season step failed")

    print(f"grading files carried forward: {carried}")
    json.dump({"mirrored": stamp, "carried": carried, "files": META}, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    return META


# ---------------------------------------------------------------------------------------------------------------------------------
# On an NBA night the site is rebuilt every hour (owner 11/22 9:32 PM: "On nba nights it should refresh hourly").
# The database timer starts the site's rebuild (reprice.yml) hourly on Sunday, Monday and Thursday but only every three hours on the
# other days, and the timer is the owner's to edit. This job already runs four times an hour, so its run in the second half of an hour
# asks for a rebuild when (a) it is between noon and midnight Central, (b) tonight's board has games, (c) no rebuild has started in the
# last 40 minutes or is waiting or running, and (d) the night is not already graded and rebuilt. On the timer's own hours (c) is false,
# so nothing is started twice; the rebuild itself still publishes only what changed.
REBUILD = "reprice.yml"


def rebuild_due(now, board, record, runs):
    """(True or False, why). runs: the latest runs of the rebuild job, [{"created_at", "status"}], newest first."""
    ct = central(now)
    if not 12 <= ct.hour <= 23: return False, "outside noon to midnight Central"
    if ct.minute < 30: return False, "only this job's run in the second half of the hour asks"
    day = (ct - dt.timedelta(hours=4)).date().isoformat()
    if not board or board.get("day") != day or not board.get("games"): return False, f"no NBA games on the board for {day}"
    ages = [(now - t).total_seconds() / 60 for t in (when(r.get("created_at")) for r in runs or []) if t]
    if any(r.get("status") in ("queued", "in_progress", "waiting", "requested", "pending") for r in runs or []): return False, "a rebuild is waiting or running"
    if any(0 <= a < 40 for a in ages): return False, f"a rebuild started {min(a for a in ages if a >= 0):.0f} minutes ago"
    done = all(g.get("state") == "post" for g in board["games"]) and isinstance(record, dict) and record.get("waiting") == 0
    upd = when((record or {}).get("updated")) if isinstance(record, dict) else None
    last = max((t for t in (when(r.get("created_at")) for r in runs or []) if t), default=None)
    if done and upd and last and last > upd: return False, "every game is final and graded, and the site has been rebuilt since"
    return True, f"NBA night ({len(board['games'])} games on {day}'s board) and no rebuild in the last 40 minutes"


# ---------------------------------------------------------------------------------------------------------------------------------
# Soccer line-ups are news (owner 12/2 12:41-12:45 PM: "our soccer pages need to update immediately once lineups come out" and "once
# lineups come out a lot of Fanduel lines get updated too. That's when people mostly make bets on soccer"). On 12/2 the elevens for
# four 1:30 PM matches reached this branch at 12:39 PM and nothing told the site: no rebuild was due on a Wednesday afternoon, and the
# price job's second pull had been taken three hours before kickoff. From 12/2 this last step acts on them.
#   - A league whose FanDuel prices are saved (PRICED): once a match's elevens have been on this branch for SETTLE minutes it starts
#     the price job (sport-prices.yml; that job reads this branch, sees the elevens and pulls FanDuel once more - its own caps hold),
#     waits for it (about twenty seconds) and then asks for the site's rebuild, so the elevens and the prices that follow them go out
#     in one publish.
#   - Any other league: it asks for the rebuild in the run that first carries the elevens (publish = changed: the league's folder
#     goes out because its elevens changed).
# Nothing is remembered between runs. What is owed is worked out from this run's files and the two jobs' own lists of runs, so a run
# that GitHub cancels half way (a newer run of this job does that) loses nothing: the next run finds the same thing owed.
# Seeing an eleven sooner. This job runs about four times an hour and unevenly: over 100 runs on 12/1-12/2 an eleven posted at a
# random moment waited 11 minutes on average for the run that saw it, and a tenth of the gaps between runs were over 25 minutes. So
# the step can also WAIT (lineups_watch): while a match is 30 to 78 minutes from kickoff with no eleven on this branch, it asks ESPN
# about each such match once a minute and starts this job again the moment one has its eleven (or when its own time is up and a
# match is still waiting), which brings the wait down to about a minute. That needs a second run to queue behind this one, and the
# workflow as it stands does the opposite - `cancel-in-progress: true` makes a new run CANCEL the one that asked for it, and
# GitHub tells the person who started a cancelled run. So the wait is OFF unless the workflow file says `cancel-in-progress: false`
# (WATCH_OK reads it); changing that word is the owner's, and it is the only thing needed to turn the wait on.
LINEUPS = dict([("epl", "eng.1")] + [(lg, slug) for slug, lg, _ in SOCCER])       # a league's folder on this branch: ESPN's name for it
PRICED = ("epl", "ucl") + CUPS     # the leagues the price job saves FanDuel for (12/13: the Champions League, the cups and European matches too)
PRICES, SELF = "sport-prices.yml", "feeds-sports.yml"
SETTLE = 1                         # minutes from the elevens showing here to the price pull (the price job's --settle is the same number)
WATCH_FROM, WATCH_TO, WATCH_EVERY, RUN_SECS = 78, 30, 60, 330      # the wait: minutes from kickoff, seconds between asks, and how long this job may run in all


def watch_ok(folder=None):
    """True only when this job's own workflow file says a new run does not cancel a running one."""
    import re
    try:
        y = open(os.path.join(folder or os.path.dirname(os.path.abspath(__file__)), "workflows", SELF), encoding="utf-8").read()
    except Exception: return False
    m = re.search(r"^concurrency:\s*\{[^}\n]*cancel-in-progress:\s*(true|false)", y, re.M) or re.search(r"^concurrency:\s*\n(?:[ \t]+.*\n)*?[ \t]+cancel-in-progress:\s*(true|false)", y, re.M)
    return bool(m) and m.group(1) == "false"


def runs_since(runs, t):
    """The runs created at or after t, cancelled ones left out (a waiting run that GitHub replaced with a newer one never ran)."""
    return [r for r in runs or [] if r.get("conclusion") != "cancelled" and when(r.get("created_at")) is not None and when(r.get("created_at")) >= t]


def lineup_plan(now, cur, prices, rebuilds):
    """What is owed for line-ups right now: {"prices": [...], "pending": [...], "rebuild": [...], "settle": seconds or None}, the lists
    holding (league, match id).  prices: start the price job.  pending: the price job that covers it has not finished.  rebuild: ask
    for the site's rebuild.  settle: how long until the first match still inside its SETTLE minutes is ready for the price job.
      cur ................ {league folder: its lineups.json from this run, parsed, or None}
      prices, rebuilds ... each job's latest runs, newest first: [{"created_at", "status", "conclusion", "updated_at"}]; prices None
                           when that list could not be read (every league is then treated as one without saved prices)."""
    plan = {"prices": [], "pending": [], "rebuild": [], "settle": None}
    for lg in LINEUPS:
        f = cur.get(lg) or {}
        for m in f.get("matches") or []:
            t, p = when(m.get("date")), when(m.get("posted_at"))
            if not m.get("posted") or m.get("state") != "pre" or t is None or p is None or (t - now).total_seconds() < 300: continue
            key = (lg, str(m.get("id")))
            if lg in PRICED and prices is not None:
                ready = p + dt.timedelta(minutes=SETTLE)
                if now < ready:
                    left = (ready - now).total_seconds(); plan["settle"] = left if plan["settle"] is None else min(plan["settle"], left); continue
                pr = runs_since(prices, ready)
                if not pr: plan["prices"].append(key); continue
                done = [u for u in (when(r.get("updated_at")) for r in pr if r.get("status") == "completed") if u]
                if not done: plan["pending"].append(key)
                elif not runs_since(rebuilds, min(done)): plan["rebuild"].append(key)
            elif p == when(f.get("mirrored")) or not runs_since(rebuilds, p): plan["rebuild"].append(key)
    return plan


def lineup_wait(now, boards, cur):
    """Matches to keep asking ESPN about: 30 to 78 minutes from kickoff, not started, no elevens in this run's file: [(league, match id)].
    boards: {league folder: its scoreboard.json, parsed, or None}."""
    out = []
    for lg in LINEUPS:
        have = {str(m.get("id")) for m in ((cur.get(lg) or {}).get("matches") or []) if m.get("posted")}
        for e in ((boards.get(lg) or {}).get("events") or []):
            t = when(e.get("date"))
            if t is None or e.get("state") != "pre" or str(e.get("id")) in have: continue
            if WATCH_TO <= (t - now).total_seconds() / 60 <= WATCH_FROM: out.append((lg, str(e.get("id"))))
    return out


def has_eleven(summary):
    return any(sum(1 for p in (r.get("roster") or []) if p.get("starter")) >= 11 for r in ((summary or {}).get("rosters") or []))


def github(method, path, body=None):
    import urllib.request
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{path}", method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "BetSweep-feeds"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    return json.loads(raw) if raw else None


def _file(folder, f):
    try: return json.load(open(os.path.join(folder, f)))
    except Exception: return None


def _runs(job, n=10):
    return [{k: r.get(k) for k in ("created_at", "status", "conclusion", "updated_at")} for r in (github("GET", f"/actions/workflows/{job}/runs?per_page={n}") or {}).get("workflow_runs") or []]


def lineups_step(now, dry=False, sleep=None, clock=None):
    """Start what lineup_plan() says is owed (above). -> True when it asked for the site's rebuild."""
    import time
    sleep = sleep or time.sleep; clock = clock or (lambda: dt.datetime.now(dt.timezone.utc))
    cur = {lg: _file(OUT, f"{lg}/lineups.json") for lg in LINEUPS}
    live = {lg for lg in LINEUPS for m in ((cur.get(lg) or {}).get("matches") or []) if m.get("posted") and m.get("state") == "pre"}
    if not live: print("line-ups: no elevens up for a match still to start"); return False
    rebuilds = _runs(REBUILD); prices = []
    def priced():
        try: return _runs(PRICES)
        except Exception as e: print(f"line-ups: the price job's runs could not be read ({type(e).__name__}); the elevens go out without waiting for prices"); return None
    if live & set(PRICED): prices = priced()
    plan = lineup_plan(now, cur, prices, rebuilds)
    said = lambda xs: ", ".join(f"{lg} {i}" for lg, i in xs) or "none"
    if dry:
        print(f"line-ups: would start the price job for {said(plan['prices'])}; would ask for a rebuild for {said(plan['rebuild'])}; waiting on the price job for {said(plan['pending'])}"
              + (f"; {plan['settle']:.0f} s until the next match is ready for the price job" if plan["settle"] is not None else ""))
        return False
    if plan["settle"] is not None and plan["settle"] <= 90:        # this run saw them a moment ago: wait out the minute here
        sleep(plan["settle"] + 1); now = max(now, clock()); plan = lineup_plan(now, cur, prices, rebuilds)
    if plan["prices"]:
        try:
            github("POST", f"/actions/workflows/{PRICES}/dispatches", {"ref": "main"})
            print(f"line-ups: elevens in for {said(plan['prices'])} - the price job started")
        except Exception as e:
            print(f"line-ups: the price job could not be started ({type(e).__name__}); the elevens go out without waiting for prices")
            plan = lineup_plan(now, cur, None, rebuilds)
    if plan["prices"] or plan["pending"]:
        for _ in range(15):                               # about a minute and a half; the price job takes about twenty seconds
            sleep(6)
            got = priced()
            if got is None: plan = lineup_plan(now, cur, None, rebuilds); break
            plan = lineup_plan(now, cur, got, rebuilds)
            if not plan["prices"] and not plan["pending"]: break
    if plan["prices"] or plan["pending"]: print(f"line-ups: the price job has not finished for {said(plan['prices'] + plan['pending'])}; the next run asks for the rebuild")
    if not plan["rebuild"]: print("line-ups: no rebuild owed for them"); return False
    github("POST", f"/actions/workflows/{REBUILD}/dispatches", {"ref": "main", "inputs": {"publish": "changed"}})
    print(f"line-ups: rebuild asked for - {said(plan['rebuild'])}")
    return True


def lineups_watch(now, dry=False, sleep=None, fetch=None, clock=None, ok=None):
    """No eleven yet for a match 30 to 78 minutes away: keep asking ESPN, and start this job again when one shows (above). Runs last,
    and only where the workflow lets a run queue behind this one. -> True when ESPN showed an eleven."""
    import time
    sleep = sleep or time.sleep; fetch = fetch or get; clock = clock or (lambda: dt.datetime.now(dt.timezone.utc))
    cur = {lg: _file(OUT, f"{lg}/lineups.json") for lg in LINEUPS}
    wait = lineup_wait(now, {lg: _file(OUT, f"{lg}/scoreboard.json") for lg in LINEUPS}, cur)
    if not wait: print("line-ups: no match is waiting for its eleven inside 78 minutes"); return False
    if not (watch_ok() if ok is None else ok):
        print(f"line-ups: {len(wait)} match(es) waiting for an eleven; the wait is off (this workflow cancels a running job when a new one starts), so the next run looks again"); return False
    if dry: print(f"line-ups: would keep asking ESPN about {len(wait)} match(es)"); return False
    began = min((t for t in (when((cur.get(lg) or {}).get("mirrored")) for lg in LINEUPS) if t), default=now)
    end = began + dt.timedelta(seconds=RUN_SECS); seen = None; asked = None
    while clock() < end and not seen:
        t = clock()
        if asked is None or (t - asked).total_seconds() >= WATCH_EVERY:
            asked = t
            seen = next(((lg, i) for lg, i in wait if has_eleven(fetch(f"{E}/soccer/{LINEUPS[lg]}/summary?event={i}"))), None)
            if seen: break
        sleep(15)
    # one run behind this one is enough: when one is already waiting (the clock's own), it will do what a new one would
    queued = [r for r in (github("GET", f"/actions/workflows/{SELF}/runs?per_page=6") or {}).get("workflow_runs") or [] if r.get("status") in ("queued", "pending", "waiting", "requested")]
    if queued: print(f"line-ups: {'ESPN has the eleven for ' + seen[0] + ' ' + seen[1] if seen else 'still none'} - a run of this job is already waiting, so none is started"); return bool(seen)
    github("POST", f"/actions/workflows/{SELF}/dispatches", {"ref": "main"})
    print(f"line-ups: {'ESPN has the eleven for ' + seen[0] + ' ' + seen[1] if seen else 'still none for ' + str(len(wait)) + ' match(es)'} - this job started again")
    return bool(seen)


# Merged code is a reason to rebuild (owner 12/30: "Change both files", on the card about publishing fixes sooner). A fix merged into the
# generators branch waited for the next build on the clock - 33 minutes on the usual day, 96 at worst, up to three hours on a quiet one.
# This job already checks that branch out several times an hour, so its last step compares the branch's stamp (codestamp.py there: a hash of
# the files that can change a page) with the one the site's newest build left in data/build-status.json, and asks for a build when they
# differ. Once per merge: a rebuild that started after the newest commit has had its try, whatever came of it, so a build that stops on
# the new code is not asked for again and again (the clock's own runs still try it).
def code_due(live, stamp, at, runs):
    """(True or False, why). live: the site's build record. stamp, at: the branch's stamp and its newest commit's time. runs: the rebuild job's."""
    if not stamp or not at: return False, "the generators branch has no stamp to compare"
    if not (live or {}).get("code"): return False, "the site's build record has no stamp yet"
    if live["code"] == stamp: return False, "the site is on the newest code"
    if runs_since(runs, at): return False, "a rebuild has started since the newest merge"
    return True, f"merged code is not on the site yet ({live['code']} -> {stamp})"


def branch_stamp(folder="gen"):
    """(stamp, time of the newest commit) of the generators branch as this job checked it out, or (None, None)"""
    import subprocess
    try:
        a, b = subprocess.run([sys.executable, os.path.join(folder, "codestamp.py")], capture_output=True, text=True, timeout=60).stdout.split()
        return a, dt.datetime.fromtimestamp(int(b), dt.timezone.utc)
    except Exception: return None, None


def code_step(dry=False, stamp=None):
    """Ask for the site's rebuild when code_due() says so. -> True when it asked."""
    code, at = stamp or branch_stamp(); live = _file("data", "build-status.json")
    due, why = code_due(live, code, at, [])
    if due: due, why = code_due(live, code, at, _runs(REBUILD))          # GitHub is asked only when the stamps differ
    if due and not dry: github("POST", f"/actions/workflows/{REBUILD}/dispatches", {"ref": "main", "inputs": {"publish": "changed"}})
    print(f"new code: {'rebuild asked for' if due and not dry else 'would ask for a rebuild' if due else 'nothing asked for'} - {why}")
    return due and not dry


def rebuild(now=None, dry=False, force=False):
    now = now or dt.datetime.now(dt.timezone.utc)
    load = lambda f: json.load(open(os.path.join(OUT, f))) if os.path.exists(os.path.join(OUT, f)) else None
    asked = False
    try: asked = lineups_step(now, dry=dry)
    except Exception as e: print(f"line-ups: the step failed ({type(e).__name__}: {str(e)[:120]}) - the NBA rule still runs")
    runs = [{"created_at": r.get("created_at"), "status": r.get("status")} for r in (github("GET", f"/actions/workflows/{REBUILD}/runs?per_page=5") or {}).get("workflow_runs") or []]
    due, why = rebuild_due(now, load("nba/board.json"), load("nba/record.json"), runs)
    if (due or force) and not dry and not asked:
        github("POST", f"/actions/workflows/{REBUILD}/dispatches", {"ref": "main", "inputs": {"publish": "changed"}})
    print(f"nba rebuild: {'asked for' if (due or force) and not dry else ('would ask for' if due or force else 'not asked for')} - {why}" + (" (forced)" if force and not due else "") + (" (the line-ups step had already asked)" if asked and due else ""))
    if not asked and not (due or force):          # a rebuild asked for above carries the new code with it
        try: code_step(dry=dry)
        except Exception as e: print(f"new code: the check failed ({type(e).__name__}: {str(e)[:120]})")
    try: lineups_watch(now, dry=dry)
    except Exception as e: print(f"line-ups: the wait failed ({type(e).__name__}: {str(e)[:120]})")
    return due


def selftest():
    ok = [0, 0]
    def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
    comp = lambda ab, name, ha, score, rank=None: {"team": {"id": "1", "abbreviation": ab, "displayName": name, "shortDisplayName": name.split()[-1], "color": "000000", "alternateColor": "ffffff"}, "homeAway": ha,
                                                   "score": score, "records": [{"type": "total", "summary": "10-5"}], "curatedRank": {"current": rank or 99}, "linescores": [{"value": 30}, {"value": 28}]}
    e = event({"id": 401, "date": "2026-11-23T00:00Z", "name": "Denver Nuggets at Chicago Bulls", "shortName": "DEN @ CHI", "status": {"period": 2, "displayClock": "4:10", "type": {"state": "in", "completed": False, "shortDetail": "4:10 - 2nd"}},
               "competitions": [{"venue": {"fullName": "United Center"}, "competitors": [comp("CHI", "Chicago Bulls", "home", "58"), comp("DEN", "Denver Nuggets", "away", "61", 4)], "notes": [{"headline": "NBA Cup"}],
                                 "odds": [{"provider": {"name": "DraftKings"}, "details": "DEN -6.5", "spread": -6.5, "overUnder": 231.5, "homeTeamOdds": {"moneyLine": 215}, "awayTeamOdds": {"moneyLine": -265}}], "broadcasts": [{"names": ["NBA TV"]}]}]})
    check(e["id"] == "401" and e["state"] == "in" and e["detail"] == "4:10 - 2nd" and e["venue"] == "United Center" and e["note"] == ["NBA Cup"] and e["tv"] == ["NBA TV"], "an event keeps its id (as text), state, clock, venue, note and TV")
    check([t["abbr"] for t in e["teams"]] == ["CHI", "DEN"] and e["teams"][0]["ha"] == "home" and e["teams"][1]["score"] == "61" and e["teams"][0]["record"] == "10-5" and e["teams"][0]["rank"] is None and e["teams"][1]["rank"] == 4, "teams keep side, score, record; a rank only inside the top 25")
    check(e["odds"] == {"by": "DraftKings", "details": "DEN -6.5", "spread": -6.5, "total": 231.5, "home_ml": 215, "away_ml": -265}, "ESPN's posted line is kept with the book that posted it")
    check(event({"id": 5, "competitions": [{}]})["odds"] is None and event({"id": 5})["teams"] == [], "an event with no line or no teams does not break")
    now = dt.datetime(2026, 11, 22, 22, 0, tzinfo=dt.timezone.utc)
    inj = nba_injuries({"injuries": [{"displayName": "Boston Celtics", "injuries": [{"athlete": {"displayName": "Jayson Tatum"}, "status": "Out", "shortComment": "Achilles", "date": "2026-11-20T10:00Z",
                        "details": {"type": "Achilles", "returnDate": "2027-01-01", "fantasyStatus": {"abbreviation": "OFS"}}}, {"athlete": {}, "status": "Out"}]}]}, now)
    check(inj["injuries"] == [{"team": "Boston Celtics", "name": "Jayson Tatum", "status": "Out", "fs": "OFS", "type": "Achilles", "note": "Achilles", "date": "2026-11-20T10:00Z", "ret": "2027-01-01"}] and inj["mirrored"] == "2026-11-22T22:00:00Z",
          "an injury line keeps team, name, status, fantasy tag, note and dates; a line with no name is dropped")
    box = nba_box({"boxscore": {"players": [{"team": {"abbreviation": "DEN"}, "statistics": [{"labels": ["MIN", "PTS", "REB", "AST", "3PT"], "athletes": [
        {"athlete": {"id": "9", "displayName": "Nikola Jokic", "position": {"abbreviation": "C"}}, "starter": True, "didNotPlay": False, "stats": ["36", "31", "14", "11", "2-5"]},
        {"athlete": {"id": "8", "displayName": "Bench Guy"}, "starter": False, "didNotPlay": True, "reason": "COACH'S DECISION", "stats": []}]}]}]}}, e)
    check(box["players"][0] == {"team": "DEN", "id": "9", "name": "Nikola Jokic", "pos": "C", "starter": True, "dnp": False, "reason": None, "s": {"MIN": "36", "PTS": "31", "REB": "14", "AST": "11", "3PT": "2-5"}}
          and box["players"][1]["dnp"] and box["players"][1]["s"] == {} and box["teams"][1] == {"abbr": "DEN", "score": "61", "ha": "away"}, "a box score keeps each player's line under its labels, and who did not play")
    lu = epl_lineup({"rosters": [{"homeAway": "home", "formation": "4-3-3", "team": {"abbreviation": "ARS", "displayName": "Arsenal"},
                                  "roster": [{"starter": True, "jersey": "7", "athlete": {"id": "1", "displayName": "Bukayo Saka"}, "position": {"abbreviation": "F"}}] * 11 + [{"starter": False, "athlete": {"id": "2", "displayName": "Sub"}, "subbedIn": True}]}]}, e)
    check(lu["posted"] and len(lu["teams"][0]["xi"]) == 11 and lu["teams"][0]["bench"][0]["on"] and lu["teams"][0]["formation"] == "4-3-3", "a line-up splits the eleven from the bench and says when it is posted")
    # 12/2: a starter's place in the formation, when a line-up was first seen, and what the last step does about a new one
    fp = epl_lineup({"rosters": [{"homeAway": "home", "formation": "4-2-3-1", "team": {"abbreviation": "CHE"}, "roster": [{"starter": True, "jersey": str(i), "formationPlace": str(i), "athlete": {"id": str(i), "displayName": f"P{i}"}, "position": {"abbreviation": "G" if i == 1 else "D"}} for i in range(1, 12)]
                      + [{"starter": False, "jersey": "30", "formationPlace": "0", "athlete": {"id": "30", "displayName": "Sub"}, "position": {"abbreviation": "SUB"}}]}]}, {"id": "9", "date": "2026-12-02T19:30Z", "state": "pre"})
    check([p.get("fp") for p in fp["teams"][0]["xi"]] == [str(i) for i in range(1, 12)] and "fp" not in fp["teams"][0]["bench"][0], "each starter keeps his place in the formation (1 to 11); a substitute has none")
    a1 = lineup_seen(dict(fp), None, "2026-12-02T18:39:00Z"); a2 = lineup_seen(dict(fp), a1, "2026-12-02T18:54:00Z"); a3 = lineup_seen({"posted": False}, None, "x")
    check(a1["posted_at"] == "2026-12-02T18:39:00Z" and a2["posted_at"] == "2026-12-02T18:39:00Z" and "posted_at" not in a3, "a line-up carries the time this mirror first saw it, kept from run to run; one not posted has none")
    n0 = dt.datetime(2026, 12, 2, 18, 40, tzinfo=dt.timezone.utc); Z = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ"); mins = lambda n: dt.timedelta(minutes=n)
    check(LINEUPS == {"epl": "eng.1", "bun": "ger.1", "lal": "esp.1", "sea": "ita.1", "mls": "usa.1", "fra": "fra.1", "ucl": "uefa.champions", "uel": "uefa.europa", "uecl": "uefa.europa.conf", "fac": "eng.fa",
                      "efl": "eng.league_cup", "cdr": "esp.copa_del_rey", "dfb": "ger.dfb_pokal", "cit": "ita.coppa_italia"}
          and [x[1] for x in SOCCER] == ["bun", "lal", "sea", "mls", "fra", "ucl"] + list(CUPS) and all(len(x) == 3 for x in SOCCER)
          and all(f"{lg}/{pat}" in GRADING for lg in ("ucl",) + CUPS for pat in ("locks/*.json", "record.json", "graded-*.json"))
          and "ch2" not in LINEUPS and set(PRICED) == {"epl", "ucl", *CUPS},
          "the line-up step knows each league's folder and ESPN name - the Champions League (12/9), then the cups and European matches (12/13) - and their grading files are carried forward like the others'; the Championship is read for ratings only")
    M = lambda i, date, state="pre", posted=True, at=None: dict({"id": i, "date": date, "state": state, "posted": posted}, **({"posted_at": at} if at else {}))
    R = lambda created, status="completed", done=None, conclusion="success": {"created_at": Z(created), "status": status, "conclusion": conclusion if status == "completed" else None, "updated_at": Z(done or created + dt.timedelta(seconds=20))}
    P = lambda **k: dict({"prices": [], "pending": [], "rebuild": [], "settle": None}, **k)
    seen = n0 - mins(3)                                                    # the elevens first showed three minutes ago
    cur = {"epl": {"mirrored": Z(n0), "matches": [M("1", "2026-12-02T19:30Z", at=Z(seen)), M("3", "2026-12-02T20:15Z", posted=False), M("4", "2026-12-01T20:00Z", "post", at=Z(seen)), M("5", "2026-12-02T18:30Z", "in", at=Z(seen)), M("6", "2026-12-02T18:43Z", at=Z(seen))]},
           "bun": {"mirrored": Z(n0), "matches": [M("7", "2026-12-02T19:30Z", at=Z(n0))]}, "lal": None}
    check(runs_since([R(n0), R(n0 - mins(5)), R(n0 + mins(1), conclusion="cancelled"), {"created_at": None}], n0 - mins(1)) == [R(n0)] and runs_since(None, n0) == [], "a job's runs since a time: cancelled runs and rows with no time are left out")
    check(lineup_plan(n0, cur, [], []) == P(prices=[("epl", "1")], rebuild=[("bun", "7")]),
          "elevens up for a minute in a league with saved prices: the price job is owed; in any other league the rebuild is owed in the run that first carries them; a match in play, finished, or five minutes from kickoff is nobody's business")
    check(lineup_plan(seen + dt.timedelta(seconds=20), cur, [], [])["prices"] == [] and lineup_plan(seen + dt.timedelta(seconds=20), cur, [], [])["settle"] == 40.0, "inside the first minute nothing is started for that match, and the plan says how long is left")
    check(lineup_plan(n0, cur, [R(seen + dt.timedelta(seconds=30))], [])["prices"] == [("epl", "1")], "a price run that started before the minute was up does not count")
    check(lineup_plan(n0, cur, [R(n0 - mins(1), "in_progress")], [])["pending"] == [("epl", "1")] and lineup_plan(n0, cur, [R(n0 - mins(1), "in_progress")], [])["rebuild"] == [("bun", "7")], "while the price job runs, that match waits for it")
    check(lineup_plan(n0, cur, [R(n0 - mins(1))], [R(n0 - mins(2))])["rebuild"] == [("epl", "1"), ("bun", "7")], "once the price job has finished, the rebuild is owed - one that started before it finished does not count")
    later = n0 + mins(10); cur2 = {"epl": dict(cur["epl"], mirrored=Z(later)), "bun": dict(cur["bun"], mirrored=Z(later))}
    check(lineup_plan(later, cur2, [R(n0 - mins(1))], [R(n0)]) == P(), "and once a rebuild has started after it, nothing more is owed - in a later run the other league's elevens are old news too")
    check(lineup_plan(later, cur2, [R(n0 - mins(1))], [R(n0, conclusion="cancelled")])["rebuild"] == [("epl", "1"), ("bun", "7")], "a rebuild GitHub cancelled is not a rebuild")
    check(lineup_plan(n0, cur, None, [])["rebuild"] == [("epl", "1"), ("bun", "7")] and lineup_plan(n0, {}, [], []) == P() and lineup_plan(n0, {"epl": {"matches": [M("1", "2026-12-02T19:30Z")]}}, [], []) == P(),
          "when the price job's runs cannot be read the elevens go out without waiting; a line-up with no time kept (a file from before 12/2) starts nothing")
    import tempfile
    calls = []; keepg = globals()["github"]; kd = (globals()["OUT"], globals()["PREV"]); td = tempfile.mkdtemp()
    try:
        o_ = os.path.join(td, "out"); globals()["OUT"], globals()["PREV"] = o_, os.path.join(td, "prev")
        def lay(c):
            shutil.rmtree(o_, ignore_errors=True)
            for lg in ("epl", "bun"):
                os.makedirs(os.path.join(o_, lg))
                if c.get(lg): json.dump(c[lg], open(os.path.join(o_, lg, "lineups.json"), "w"))
        state = {"prices": [], "rebuilds": []}
        def fake(method, path, body=None):
            job = path.split("/")[3]; calls.append((method, job, (body or {}).get("inputs")))
            if method == "GET": return {"workflow_runs": state["prices" if job == PRICES else "rebuilds"]}
            if job == PRICES: state["prices"] = [R(state.get("at") or n0 + dt.timedelta(seconds=5))]          # the run it started, finished twenty seconds on
        globals()["github"] = fake; naps = []
        lay({"epl": cur["epl"]})
        r1 = lineups_step(n0, sleep=naps.append, clock=lambda: n0)
        check(r1 is True and calls == [("GET", REBUILD, None), ("GET", PRICES, None), ("POST", PRICES, None), ("GET", PRICES, None), ("POST", REBUILD, {"publish": "changed"})] and naps == [6],
              "with elevens a minute old in a league whose prices are saved, the step starts the price job, waits for it to finish, then asks for the rebuild - in that order")
        calls.clear(); state["rebuilds"] = [R(n0 + mins(1))]
        check(lineups_step(n0 + mins(5), sleep=naps.append, clock=lambda: n0 + mins(5)) is False and calls == [("GET", REBUILD, None), ("GET", PRICES, None)], "the next run finds both done and starts nothing")
        calls.clear(); state.update(prices=[], rebuilds=[]); lay({"bun": cur["bun"]})
        check(lineups_step(n0, sleep=naps.append, clock=lambda: n0) is True and calls == [("GET", REBUILD, None), ("POST", REBUILD, {"publish": "changed"})], "in a league with no saved prices the rebuild is asked for at once, and the price job is left alone")
        calls.clear(); lay({"epl": {"mirrored": Z(n0), "matches": [M("3", "2026-12-02T20:15Z", posted=False)]}})
        check(lineups_step(n0, sleep=naps.append, clock=lambda: n0) is False and calls == [], "with no elevens up it asks GitHub nothing and starts nothing")
        calls.clear(); naps.clear(); state.update(prices=[], rebuilds=[]); fresh = n0 + dt.timedelta(seconds=62)        # a quick run reaches this step 20 seconds after its stamp
        lay({"epl": {"mirrored": Z(n0), "matches": [M("1", "2026-12-02T19:30Z", at=Z(n0))]}})
        state["at"] = fresh + dt.timedelta(seconds=3)
        r2 = lineups_step(n0 + dt.timedelta(seconds=20), sleep=naps.append, clock=lambda: fresh)
        check(r2 is True and naps[0] == 41 and calls == [("GET", REBUILD, None), ("GET", PRICES, None), ("POST", PRICES, None), ("GET", PRICES, None), ("POST", REBUILD, {"publish": "changed"})],
              "a run that reaches this step inside the first minute waits the minute out, then does the same")
        calls.clear(); state.update(prices=[], rebuilds=[], at=None); lay({"epl": cur["epl"]})
        def stuck(method, path, body=None):
            job = path.split("/")[3]; calls.append((method, job, None))
            if method == "GET": return {"workflow_runs": [R(n0 + dt.timedelta(seconds=5), "in_progress")] if job == PRICES and ("POST", PRICES, None) in calls else []}
        globals()["github"] = stuck
        r3 = lineups_step(n0, sleep=lambda s_: None, clock=lambda: n0)
        check(r3 is False and ("POST", REBUILD, None) not in calls and calls.count(("POST", PRICES, None)) == 1, "a price job that does not finish in time is started once and no rebuild is asked for yet (the next run asks)")
        calls.clear()
        def nolist(method, path, body=None):
            job = path.split("/")[3]; calls.append((method, job, (body or {}).get("inputs")))
            if method == "GET" and job == PRICES: raise OSError("no answer")
            if method == "GET": return {"workflow_runs": []}
        globals()["github"] = nolist
        check(lineups_step(n0, sleep=lambda s_: None, clock=lambda: n0) is True and calls == [("GET", REBUILD, None), ("GET", PRICES, None), ("POST", REBUILD, {"publish": "changed"})], "when the price job's runs cannot be read, the elevens still go out")
        # ---- the wait (off unless the workflow lets a run queue): which matches, what it asks, when it starts the job again
        sbd = {"epl": {"events": [{"id": "3", "date": "2026-12-02T19:45Z", "state": "pre"}, {"id": "1", "date": "2026-12-02T19:30Z", "state": "pre"}, {"id": "8", "date": "2026-12-02T22:00Z", "state": "pre"}, {"id": "9", "date": "2026-12-02T19:20Z", "state": "pre"}, {"id": "10", "date": "2026-12-02T19:00Z", "state": "pre"}]}}
        check(lineup_wait(n0, sbd, cur) == [("epl", "3"), ("epl", "9")] and lineup_wait(n0 + mins(40), sbd, cur) == [] and lineup_wait(n0, {}, {}) == [],
              "the wait is for matches 30 to 78 minutes from kickoff that have no elevens yet (not one with them, not one hours away, not one twenty minutes away)")
        check(has_eleven({"rosters": [{"roster": [{"starter": True}] * 11}]}) and not has_eleven({"rosters": [{"roster": [{"starter": True}] * 10 + [{"starter": False}] * 9}]}) and not has_eleven(None), "ESPN has a line-up when one side lists eleven starters")
        wf = os.path.join(td, "wf", "workflows"); os.makedirs(wf)
        yml = lambda text: open(os.path.join(wf, SELF), "w").write(text)
        yml("name: feeds-sports\nconcurrency: {group: feeds-sports, cancel-in-progress: true}\njobs: {}\n"); a1 = watch_ok(os.path.join(td, "wf"))
        yml("name: feeds-sports\nconcurrency: {group: feeds-sports, cancel-in-progress: false}\njobs: {}\n"); a2 = watch_ok(os.path.join(td, "wf"))
        yml("name: feeds-sports\nconcurrency:\n  group: feeds-sports\n  cancel-in-progress: false\njobs: {}\n"); a3 = watch_ok(os.path.join(td, "wf"))
        yml("name: feeds-sports\n# cancel-in-progress: false\njobs: {}\n"); a4 = watch_ok(os.path.join(td, "wf"))
        check((a1, a2, a3, a4) == (False, True, True, False) and watch_ok(os.path.join(td, "nowhere")) is False and isinstance(watch_ok(), bool),
              "the wait is on only when this job's workflow file says a new run does not cancel a running one (the file beside this script says the wait is " + ("ON" if watch_ok() else "OFF") + ")")
        globals()["github"] = fake; state.update(prices=[], rebuilds=[], at=None)
        def lay2(c, boards):
            lay(c)
            for lg, bd in boards.items(): json.dump(bd, open(os.path.join(o_, lg, "scoreboard.json"), "w"))
        tick = [n0 + dt.timedelta(seconds=70)]; nap = lambda s_: tick.__setitem__(0, tick[0] + dt.timedelta(seconds=s_)); clk = lambda: tick[0]
        waiting = {"epl": {"mirrored": Z(n0), "matches": [M("1", "2026-12-02T19:30Z", at=Z(seen)), M("3", "2026-12-02T19:45Z", posted=False)]}}
        calls.clear(); asks = []; lay2(waiting, sbd)
        w0 = lineups_watch(n0 + dt.timedelta(seconds=70), sleep=nap, clock=clk, fetch=lambda u: (asks.append(u), {})[1], ok=False)
        check(w0 is False and calls == [] and asks == [], "with the wait off it asks ESPN nothing and starts nothing, whatever is waiting")
        w1 = lineups_watch(n0 + dt.timedelta(seconds=70), sleep=nap, clock=clk, ok=True, fetch=lambda u: (asks.append(u), {"rosters": [{"roster": [{"starter": True}] * 11}]} if (u.endswith("event=9") and len(asks) >= 4) else {})[1])
        check(w1 is True and calls == [("GET", SELF, None), ("POST", SELF, None)] and asks[0].endswith("/soccer/eng.1/summary?event=3") and len(asks) == 4 and (tick[0] - n0).total_seconds() == 130,
              "with it on, the step asks ESPN about each waiting match once a minute and starts this job again as soon as one has its eleven")
        tick[0] = n0 + dt.timedelta(seconds=70); calls.clear(); asks.clear()
        w2 = lineups_watch(n0 + dt.timedelta(seconds=70), sleep=nap, clock=clk, ok=True, fetch=lambda u: (asks.append(u), {})[1])
        check(w2 is False and calls == [("GET", SELF, None), ("POST", SELF, None)] and len(asks) == 2 * 5 and RUN_SECS <= (tick[0] - n0).total_seconds() < RUN_SECS + 15,
              "when its time is up with none, it starts this job again to go on waiting (a run after the window has nothing to wait for, and the chain ends)")
        tick[0] = n0 + dt.timedelta(seconds=70); calls.clear(); asks.clear()
        def busy(method, path, body=None):
            job = path.split("/")[3]; calls.append((method, job, None))
            if method == "GET": return {"workflow_runs": [{"status": "in_progress"}, {"status": "queued"}]}
        globals()["github"] = busy
        w3 = lineups_watch(n0 + dt.timedelta(seconds=70), sleep=nap, clock=clk, ok=True, fetch=lambda u: (asks.append(u), {})[1])
        check(w3 is False and calls == [("GET", SELF, None)], "when a run of this job is already waiting behind it, it starts no other (a newer waiting run would push that one out)")
        globals()["github"] = fake; calls.clear(); tick[0] = n0 + mins(200)
        check(lineups_watch(n0 + mins(200), sleep=nap, clock=clk, ok=True, fetch=lambda u: {}) is False and calls == [], "with no match in the window it asks nobody and starts nothing")
        # ---- merged code (12/30)
        L = {"code": "aaaa"}; at = n0 - mins(4)
        check(code_due(L, "bbbb", at, [R(n0 - mins(9))])[0] is True and code_due(L, "aaaa", at, [])[0] is False, "code the site is not serving is a reason to rebuild; the same code is not, and a rebuild from before the merge does not count")
        check([code_due(L, "bbbb", at, [x])[0] for x in (R(n0 - mins(1)), R(n0 - mins(1), "in_progress"), R(n0 - mins(1), conclusion="failure"), R(n0 - mins(1), conclusion="cancelled"))] == [False, False, False, True],
              "a rebuild that started after the merge has had its try - done, running or failed; a cancelled one has not")
        check(not any(code_due(*x)[0] for x in ((None, "bbbb", at, []), ({}, "bbbb", at, []), (L, None, None, []))), "no stamp on either side: nothing is asked for")
        here_ = os.getcwd(); os.makedirs(os.path.join(td, "wk", "data")); os.chdir(os.path.join(td, "wk"))
        try:
            json.dump(L, open(os.path.join("data", "build-status.json"), "w")); state.update(rebuilds=[R(n0 - mins(9))]); calls.clear()
            check(code_step(stamp=("bbbb", at)) is True and calls == [("GET", REBUILD, None), ("POST", REBUILD, {"publish": "changed"})], "with new code it looks at the rebuild job's runs, then asks once")
            calls.clear(); check(code_step(stamp=("aaaa", at)) is False and calls == [], "on the newest code it asks GitHub nothing")
            calls.clear(); check(code_step(dry=True, stamp=("bbbb", at)) is False and ("POST", REBUILD, {"publish": "changed"}) not in calls, "a dry run asks for nothing")
        finally: os.chdir(here_)
    finally:
        globals()["github"] = keepg; globals()["OUT"], globals()["PREV"] = kd; shutil.rmtree(td, ignore_errors=True)
    f = fpl_trim({"teams": [{"id": 1, "code": 3, "name": "Arsenal", "short_name": "ARS"}], "events": [{"id": 12, "is_current": True, "deadline_time": "2026-11-21T11:00Z"}, {"id": 1}],
                  "elements": [{"code": 223340, "id": 17, "web_name": "Saka", "first_name": "Bukayo", "second_name": "Saka", "team": 1, "element_type": 3, "status": "d", "chance_of_playing_next_round": 75, "news": "Knock", "minutes": 900, "starts": 10}]}, now)
    check(f["players"][0]["team"] == "ARS" and f["players"][0]["status"] == "d" and f["players"][0]["next"] == 75 and f["players"][0]["code"] == 223340 and len(f["gameweeks"]) == 1, "the Fantasy Premier League list keeps the stable player code, club, flag, chance and news")
    check(when("2026-11-23T00:00Z") == dt.datetime(2026, 11, 23, tzinfo=dt.timezone.utc) and when("nope") is None and central(now).strftime("%Y%m%d %H") == "20261122 16", "times parse, and 22:00 UTC is 4 PM Central in November")
    T = lambda h, m, d=24: dt.datetime(2026, 11, d, h, m, tzinfo=dt.timezone.utc)                     # Tuesday 11/24 in Central = UTC - 6
    brd = lambda day="2026-11-24", states=("pre", "in"): {"day": day, "games": [{"state": x} for x in states]}
    run = lambda mins_ago, at, status="completed": {"created_at": (at - dt.timedelta(minutes=mins_ago)).strftime("%Y-%m-%dT%H:%M:%SZ"), "status": status}
    n = T(1, 38, 25)                                                                                   # 7:38 PM Central, Tuesday
    check(rebuild_due(n, brd(), {"waiting": 2}, [run(78, n)])[0] and rebuild_due(n, brd(), None, [])[0], "an NBA night at 7:38 PM with the last rebuild 78 minutes ago: this run asks for one")
    r = [rebuild_due(n, brd(), None, [run(18, n)]), rebuild_due(n, brd(), None, [run(3, n, "in_progress")]), rebuild_due(n, brd(), None, [run(55, n, "queued")])]
    check(not any(x[0] for x in r) and "18 minutes ago" in r[0][1], "not when a rebuild started in the last 40 minutes (the timer's own hours), or one is running or waiting")
    r = [rebuild_due(T(1, 12, 25), brd(), None, []), rebuild_due(T(16, 38), brd(), None, []), rebuild_due(T(6, 38, 25), brd(), None, []), rebuild_due(T(18, 38), brd(), None, [])]
    check([x[0] for x in r] == [False, False, False, True], "only the run in the second half of the hour asks, and only from noon to midnight Central (10:38 AM and 12:38 AM do not; 12:38 PM does)")
    r = [rebuild_due(n, brd(day="2026-11-25"), None, []), rebuild_due(n, None, None, []), rebuild_due(n, {"day": "2026-11-24", "games": []}, None, [])]
    check(not any(x[0] for x in r), "not on a day with no NBA games: a board for tomorrow, no board, or an empty one")
    late = T(5, 38, 25)                                                                                # 11:38 PM Central, same NBA day
    rec = {"waiting": 0, "updated": (late - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    check(rebuild_due(late, brd(states=("post", "post")), rec, [run(77, late)])[0] and not rebuild_due(late, brd(states=("post", "post")), dict(rec, updated=(late - dt.timedelta(minutes=90)).strftime("%Y-%m-%dT%H:%M:%SZ")), [run(77, late)])[0]
          and rebuild_due(late, brd(states=("post", "post")), dict(rec, waiting=1), [run(77, late)])[0],
          "with every game final: one more rebuild after the last grading, then none; a game still waiting for its grade keeps the hourly rebuild")
    import tempfile
    global OUT, PREV
    # 12/9: men's college basketball - Division I, room for a full Saturday, yesterday to two days ahead, each game once
    keep_dirs = (OUT, PREV); d = tempfile.mkdtemp(); asked = []
    try:
        OUT, PREV = os.path.join(d, "out"), os.path.join(d, "prev"); os.makedirs(OUT)
        cb = lambda i, date: {"id": i, "date": date, "name": "A at B", "competitions": [{"competitors": [{"homeAway": "home", "team": {"id": "1", "abbreviation": "BBB"}, "curatedRank": {"current": 7}}, {"homeAway": "away", "team": {"id": "2", "abbreviation": "AAA"}, "curatedRank": {"current": 99}}],
                                                                                      "odds": [{"provider": {"name": "DraftKings"}, "details": "BBB -6.5", "spread": -6.5, "overUnder": 141.5}]}], "status": {"type": {"state": "pre"}}}
        def fake_cbb(u):
            asked.append(u); day = u.split("dates=")[1][:8]
            return {"events": [cb("9001", "2026-12-10T00:00Z"), cb("9" + day[-3:], f"{day[:4]}-{day[4:6]}-{day[6:]}T23:00Z")]}       # one game ESPN lists on every day asked, and one of that day's own
        globals()["get"], real_get0 = fake_cbb, get
        now0 = dt.datetime(2026, 12, 10, 6, 5, tzinfo=dt.timezone.utc)          # 12:05 AM Central on 12/10
        n = college_basketball(now0, "2026-12-10T06:05:00Z"); J = json.load(open(os.path.join(OUT, "cbb", "scoreboard.json")))
        check(n == 5 and len(asked) == 4 and all("/basketball/mens-college-basketball/scoreboard?dates=" in u and u.endswith("&groups=50&limit=400") for u in asked)
              and [u.split("dates=")[1][:8] for u in asked] == ["20261209", "20261210", "20261211", "20261212"] and sorted(e["id"] for e in J["events"]).count("9001") == 1
              and J["events"][0]["odds"] == {"by": "DraftKings", "details": "BBB -6.5", "spread": -6.5, "total": 141.5, "home_ml": None, "away_ml": None}
              and [t["rank"] for t in J["events"][0]["teams"]] == [7, None] and META["cbb/scoreboard.json"]["n"] == 5 and "one request a day (4 of 4" in META["cbb/scoreboard.json"]["how"],
              "college basketball: Division I with room for a full Saturday, asked a day at a time from yesterday to two days ahead, each game kept once with its posted line and its rank")
        globals()["get"] = lambda u: None
        os.makedirs(os.path.join(PREV, "cbb")); open(os.path.join(PREV, "cbb", "scoreboard.json"), "w").write('{"events": [1]}'); os.remove(os.path.join(OUT, "cbb", "scoreboard.json"))
        check(college_basketball(now0, "x") is None and open(os.path.join(OUT, "cbb", "scoreboard.json")).read() == '{"events": [1]}' and META["cbb/scoreboard.json"]["ok"] is False,
              "when ESPN does not answer, the last college basketball file is kept and marked stale")
        check(all(f"cbb/{pat}" in GRADING for pat in ("locks/*.json", "record.json", "graded-*.json")), "college basketball's locks, record and graded days are carried forward like the other sports'")
    finally:
        globals()["get"] = real_get0; OUT, PREV = keep_dirs; shutil.rmtree(d, ignore_errors=True)
    keep_dirs = (OUT, PREV); d = tempfile.mkdtemp()
    try:
        OUT, PREV = os.path.join(d, "out"), os.path.join(d, "prev")
        for f, txt in (("nba/locks/2026-11-22.json", "L1"), ("nba/locks/2026-11-21.json", "L0"), ("nba/record.json", "R"), ("nba/graded-2026-11-21.json", "G"), ("nba/board.json", "B"), ("nba/box-1.json", "X"), ("epl/fpl.json", "F"),
                       ("epl/locks/2026-11-23.json", "EL"), ("epl/record.json", "ER"), ("epl/graded-gw11.json", "EG"), ("epl/board.json", "EB"), ("epl/scoreboard.json", "ES"),
                       ("mls/locks/2026-11-23.json", "ML"), ("mls/record.json", "MR"), ("mls/graded-gw20261117.json", "MG"), ("mls/board.json", "MB"), ("mls/season.json", "MS"),
                       ("bun/record.json", "BR"), ("lal/locks/2026-11-23.json", "LL"), ("sea/graded-gw20261124.json", "SG"), ("sea/lineups.json", "SU")):
            os.makedirs(os.path.dirname(os.path.join(PREV, f)), exist_ok=True); open(os.path.join(PREV, f), "w").write(txt)
        n = carry()
        got = sorted(os.path.relpath(os.path.join(r, f), OUT) for r, _, fs in os.walk(OUT) for f in fs)
        check(n == 13 and got == ["bun/record.json", "epl/graded-gw11.json", "epl/locks/2026-11-23.json", "epl/record.json", "lal/locks/2026-11-23.json", "mls/graded-gw20261117.json", "mls/locks/2026-11-23.json", "mls/record.json",
                                  "nba/graded-2026-11-21.json", "nba/locks/2026-11-21.json", "nba/locks/2026-11-22.json", "nba/record.json", "sea/graded-gw20261124.json"]
              and open(os.path.join(OUT, "nba/record.json")).read() == "R" and open(os.path.join(OUT, "epl/record.json")).read() == "ER" and open(os.path.join(OUT, "mls/record.json")).read() == "MR",
              "the grading files of every sport and league (locks, record, graded nights, gameweeks and weeks) are carried forward from the last run, and nothing else is - not a board, not a season file")
        shutil.rmtree(PREV); check(carry() == 0, "with no last run there is nothing to carry, and that is not an error")
        # 12/9: the guard. A made-up git: what it is asked, and what it answers.
        def fake(answers):
            asked = []
            def git(*a):
                asked.append(a[0])
                x = answers.get(a[0], (0, ""))
                x = x.pop(0) if isinstance(x, list) else x
                if a[0] == "worktree" and x[0] == 0: os.makedirs(PREV, exist_ok=True)
                return x
            return git, asked
        naps = []
        os.makedirs(PREV); g, asked = fake({}); check(prev_ready(git=g, sleep=naps.append) == (True, "in place") and asked == [], "the guard: with the last run's files in place nothing is asked of GitHub")
        shutil.rmtree(PREV); g, asked = fake({"ls-remote": (0, "")})
        check(prev_ready(git=g, sleep=naps.append) == (True, "no earlier branch") and asked == ["ls-remote"], "no files and no branch on GitHub: a first run, and the run goes on")
        g, asked = fake({"ls-remote": (0, "abc\trefs/heads/feeds-sports\n"), "fetch": [(1, ""), (0, "")], "worktree": (0, "")})
        check(prev_ready(git=g, sleep=naps.append) == (True, "fetched here") and asked == ["ls-remote", "fetch", "fetch", "worktree"] and os.path.isdir(PREV), "no files but the branch exists: it is fetched here (the second try worked) and the run goes on with them")
        shutil.rmtree(PREV); g, asked = fake({"ls-remote": (0, "abc\trefs/heads/feeds-sports\n"), "fetch": (1, "")})
        r1 = prev_ready(git=g, sleep=naps.append)
        g2, _ = fake({"ls-remote": (1, "")}); r2 = prev_ready(git=g2, sleep=naps.append)
        check(r1 == (False, "the feeds-sports branch exists and could not be fetched") and asked.count("fetch") == 3 and r2[0] is False and "could not be asked" in r2[1],
              "the branch exists and cannot be fetched in three tries, or GitHub cannot even be asked: NOT ready - the 12/7 case")
        real_ready = globals()["prev_ready"]
        files = lambda: sorted(os.path.join(r, f) for r, _, fs in os.walk(OUT) for f in fs)
        before = files()
        try:
            globals()["prev_ready"] = lambda: (False, "the feeds-sports branch exists and could not be fetched")
            try: globals()["run"](); stopped = None
            except SystemExit as e: stopped = e.code
        finally:
            globals()["prev_ready"] = real_ready
        check(stopped == 1 and files() == before, "and then run() stops with exit 1 before it writes a single file: the publish step never runs, so nothing is lost")
    finally:
        OUT, PREV = keep_dirs; shutil.rmtree(d, ignore_errors=True)
    # ---- the soccer leagues (11/23): prices, minutes, a match's lines, the season archive
    check([american(x) for x in ("+310", "-145", "EVEN", 250, "o3.5", None, "55", True)] == [310, -145, 100, 250, None, None, None, None], "an American price is read from a string or a number; a total's 'o3.5' and anything under 100 are not prices")
    check(price({"close": {"odds": "-145", "link": {}}, "open": {"odds": "-150"}}) == -145 and price({"open": {"odds": "+120"}}) == 120 and price({"close": {"line": "o3.5", "odds": "-110"}}) == -110
          and price({"close": {"value": "+300"}}) == 300 and price(None) is None and price({"close": {"line": "o2.5"}}) is None,
          "a side's price is its closing one when there is one, else its opening one - whatever the key is called - and a line is never mistaken for a price")
    so = event({"id": 9, "competitions": [{"competitors": [], "odds": [{"provider": {"name": "DraftKings"}, "details": "SVW -145", "overUnder": 3.5, "drawOdds": {"moneyLine": 310},
                 "moneyline": {"home": {"close": {"odds": "-145"}}, "away": {"close": {"odds": "+360"}}, "draw": {"close": {"odds": "+310"}}}, "total": {"over": {"close": {"line": "o3.5", "odds": "+105"}}, "under": {"close": {"line": "u3.5", "odds": "-130"}}}}]}]})["odds"]
    check(so == {"by": "DraftKings", "details": "SVW -145", "spread": None, "total": 3.5, "home_ml": -145, "away_ml": 360, "draw_ml": 310, "over": 105, "under": -130},
          "a soccer line keeps all three prices - home, draw, away - and the over and under on the total")
    check([minute(x) for x in ("61'", "45'+2'", "90'+4'", "", None, "7'")] == [61, 45, 90, None, None, 7], "a match clock reads as a minute of normal time")
    ath = lambda i, n: {"id": str(i), "displayName": n}
    stt = lambda **kw: [{"name": k, "value": float(v)} for k, v in kw.items()]
    sub = lambda m: {"clock": {"displayValue": f"{m}'"}, "substitution": True}
    sm = {"header": {"competitions": [{"date": "2026-11-21T14:30Z", "competitors": [{"homeAway": "home", "score": "1", "team": {"id": "598"}}, {"homeAway": "away", "score": "5", "team": {"id": "11420"}}]}]},
          "boxscore": {"teams": [{"team": {"id": "598"}, "statistics": [{"name": "totalShots", "displayValue": "9"}, {"name": "shotsOnTarget", "displayValue": "3"}, {"name": "possessionPct", "displayValue": "41.5"}]},
                                 {"team": {"id": "11420"}, "statistics": [{"name": "totalShots", "displayValue": "17"}, {"name": "shotsOnTarget", "displayValue": "8"}]}]},
          "rosters": [{"team": {"id": "598"}, "roster": [
              {"starter": True, "athlete": ath(1, "Full Ninety"), "position": {"abbreviation": "F"}, "stats": stt(totalGoals=1, totalShots=4, shotsOnTarget=2)},
              {"starter": True, "subbedOut": True, "athlete": ath(2, "Taken Off"), "position": {"abbreviation": "M"}, "stats": stt(goalAssists=1), "plays": [sub(61)]},
              {"starter": False, "subbedIn": True, "athlete": ath(3, "Came On"), "stats": stt(totalShots=1), "plays": [sub(61)]},
              {"starter": False, "subbedIn": True, "athlete": ath(4, "On And Off"), "stats": [], "plays": [sub(46), sub(80)]},
              {"starter": True, "athlete": ath(5, "Sent Off"), "stats": stt(redCards=1), "plays": [{"clock": {"displayValue": "30'"}, "redCard": True}]},
              {"starter": False, "subbedIn": False, "athlete": ath(6, "Unused"), "stats": []},
              {"starter": False, "subbedIn": True, "athlete": ath(7, "Late"), "stats": [], "plays": [sub("90'+3")]}]}]}
    mm = soccer_match(sm)
    check((mm["h"], mm["a"], mm["hs"], mm["as"], mm["d"]) == ("598", "11420", 1, 5, "2026-11-21T14:30Z") and mm["st"]["598"] == {"sh": 9.0, "sot": 3.0, "pos": 41.5, "cor": None} and mm["st"]["11420"]["sh"] == 17.0,
          "a finished match keeps its date, sides, score and each side's shots")
    check(mm["p"] == [["598", "1", "Full Ninety", "F", 1, 90, 1, 0, 4, 2, 0, 0], ["598", "2", "Taken Off", "M", 1, 61, 0, 1, 0, 0, 0, 0], ["598", "3", "Came On", None, 0, 29, 0, 0, 1, 0, 0, 0],
                      ["598", "4", "On And Off", None, 0, 34, 0, 0, 0, 0, 0, 0], ["598", "5", "Sent Off", None, 1, 30, 0, 0, 0, 0, 0, 1], ["598", "7", "Late", None, 0, 1, 0, 0, 0, 0, 0, 0]],
          "its players: a starter never taken off has 90 minutes, one taken off his minute, a substitute the rest, one sent off stops there, an unused substitute is left out, and nobody has less than a minute")
    sched = lambda rows: {"events": [{"id": i, "date": d, "competitions": [{"status": {"type": {"completed": done}}, "competitors": [{"homeAway": "home", "team": {"id": h}, "score": {"value": float(hs)}},
                                                                                                                              {"homeAway": "away", "team": {"id": a}, "score": {"value": float(as_)}}]}]} for i, d, h, a, hs, as_, done in rows]}
    check(soccer_results(sched([(11, "2026-11-01T14:30Z", "1", "2", 2, 0, True), (12, "2026-11-08T14:30Z", "2", "1", 1, 1, True), (13, "2026-11-28T14:30Z", "1", "3", 0, 0, False)]))
          == {"11": {"d": "2026-11-01T14:30Z", "h": "1", "a": "2", "hs": 2, "as": 0}, "12": {"d": "2026-11-08T14:30Z", "h": "2", "a": "1", "hs": 1, "as": 1}},
          "a club's schedule gives its finished matches only, with who was at home and the score")
    d = tempfile.mkdtemp(); keep_dirs = (OUT, PREV); calls = []
    try:
        OUT, PREV = os.path.join(d, "out"), os.path.join(d, "prev"); os.makedirs(OUT); os.makedirs(os.path.join(PREV, "bun"))
        rows = [(100 + k, f"2026-10-{k + 1:02d}T14:30Z", "1", "2", k, 0, True) for k in range(6)]
        def fake(u):
            calls.append(u)
            if u.endswith("/teams"): return {"sports": [{"leagues": [{"teams": [{"team": {"id": "1", "abbreviation": "AAA", "displayName": "A Club"}}, {"team": {"id": "2", "abbreviation": "BBB", "displayName": "B Club"}}]}]}]}
            if "/schedule" in u: return sched(rows)
            if "summary?event=" in u: return dict(sm, header={"competitions": [{"date": "x", "competitors": []}]})
            return {"events": []}
        globals()["get"], real_get = fake, get
        now = dt.datetime(2026, 11, 23, 8, 0, tzinfo=dt.timezone.utc)
        used = soccer_league("ger.1", "bun", now, 4, fetch=fake)
        A = json.load(open(os.path.join(OUT, "bun", "season.json")))
        withp = sorted(m for m, x in A["matches"].items() if "p" in x)
        check(used == 4 and len(A["matches"]) == 6 and withp == ["102", "103", "104", "105"] and A["matches"]["105"]["hs"] == 5 and len(A["matches"]["105"]["p"]) == 6 and [t["abbr"] for t in A["teams"]] == ["AAA", "BBB"]
              and A["results_at"] == "2026-11-23T08:00:00Z" and os.path.exists(os.path.join(OUT, "bun", "scoreboard.json")) and os.path.exists(os.path.join(OUT, "bun", "lineups.json")),
              "a league's first run: every finished match is listed from the clubs' schedules, and player lines are fetched for the newest ones first, up to the run's budget")
        shutil.rmtree(PREV); shutil.copytree(OUT, PREV); shutil.rmtree(OUT); os.makedirs(OUT); n0 = len(calls)
        used = soccer_league("ger.1", "bun", now + dt.timedelta(minutes=30), 10, fetch=fake)
        A = json.load(open(os.path.join(OUT, "bun", "season.json")))
        check(used == 2 and all("p" in x for x in A["matches"].values()) and not any("/schedule" in u or u.endswith("/teams") for u in calls[n0:]) and A["results_at"] == "2026-11-23T08:00:00Z",
              "the next run carries the season forward, fetches only the matches still missing, and does not read the clubs' schedules again inside six hours")
        full = open(os.path.join(OUT, "bun", "season.json"), "rb").read(); at1 = A["season_at"]
        shutil.rmtree(PREV); shutil.copytree(OUT, PREV); shutil.rmtree(OUT); os.makedirs(OUT)
        used = soccer_league("ger.1", "bun", now + dt.timedelta(minutes=45), 10, fetch=fake)
        check(used == 0 and open(os.path.join(OUT, "bun", "season.json"), "rb").read() == full and at1 == "2026-11-23T08:30:00Z",
              "a run that learns nothing writes the season file byte for byte as it was - same stamp - so the branch does not gain a new copy of it every run")
        shutil.rmtree(PREV); shutil.copytree(OUT, PREV); shutil.rmtree(OUT); os.makedirs(OUT); n0 = len(calls); rows.append((200, "2026-11-22T14:30Z", "2", "1", 3, 3, True))
        used = soccer_league("ger.1", "bun", now + dt.timedelta(hours=7), 10, fetch=fake)
        A = json.load(open(os.path.join(OUT, "bun", "season.json")))
        check(used == 1 and "200" in A["matches"] and "p" in A["matches"]["200"] and len(A["matches"]) == 7 and sum(1 for u in calls[n0:] if "/schedule" in u) == 2 and A["season_at"] == "2026-11-23T15:00:00Z",
              "after six hours the schedules are read again, and a newly finished match is added with its player lines")
        # ---- the Premier League's season from ESPN, for positions alone: the season file and nothing else in that folder
        used, said = soccer_season("eng.1", "epl", now, 3, [{"id": "900", "date": "2026-11-22T15:00Z", "state": "post", "done": True, "teams": [{"ha": "home", "id": "1", "score": "2"}, {"ha": "away", "id": "2", "score": "1"}]}], fetch=fake)
        A = json.load(open(os.path.join(OUT, "epl", "season.json")))
        check(used == 3 and sorted(os.listdir(os.path.join(OUT, "epl"))) == ["season.json"] and "900" in A["matches"] and "p" in A["matches"]["900"] and A["matches"]["900"]["hs"] == 2 and "player lines" in said
              and sum(1 for x in A["matches"].values() if "p" in x) == 3,
              "the Premier League's ESPN season is collected the same way into its own file - a final from the fixture list included - without touching that folder's other files")
        # ---- 12/13 a cup: results from its scoreboard a day at a time, never from each club's schedule
        def cupfake(u):
            calls.append(u)
            if u.endswith("/teams"): return {"sports": [{"leagues": [{"teams": [{"team": {"id": "1", "abbreviation": "AAA", "displayName": "A Club"}}]}]}]}
            if "scoreboard?dates=20261115" in u:
                return {"events": [{"id": 700, "date": "2026-11-15T15:00Z", "competitions": [{"status": {"type": {"state": "post", "completed": True}}, "competitors": [
                    {"homeAway": "home", "score": "3", "team": {"id": "1", "abbreviation": "AAA"}}, {"homeAway": "away", "score": "0", "team": {"id": "77", "abbreviation": "LOW", "displayName": "Lower Town"}}]}]}]}
            if "summary?event=" in u: return dict(sm, header={"competitions": [{"date": "x", "competitors": []}]})
            return {"events": []}
        n0 = len(calls); cnow = dt.datetime(2026, 11, 23, 8, 0, tzinfo=dt.timezone.utc)
        used, said = soccer_season("eng.fa", "fac", cnow, 0, [], fetch=cupfake)
        A = json.load(open(os.path.join(OUT, "fac", "season.json")))
        days = [u.split("dates=")[1][:8] for u in calls[n0:] if "scoreboard?dates=" in u]
        check(not any("/schedule" in u for u in calls[n0:]) and len(days) == CUP_DAYS and days[0] == "20261119" and days == sorted(days, reverse=True) and A["scanned"] == sorted(days)
              and A["matches"]["700"] == {"d": "2026-11-15T15:00Z", "h": "1", "a": "77", "hs": 3, "as": 0} and {t["id"]: t["abbr"] for t in A["teams"]} == {"1": "AAA", "77": "LOW"},
              "a cup's first run reads its scoreboard a day at a time from four days back, newest first, CUP_DAYS days, and a club the club list leaves out is taken from the scoreboard")
        shutil.rmtree(PREV); shutil.copytree(OUT, PREV); n0 = len(calls)
        soccer_season("eng.fa", "fac", cnow + dt.timedelta(minutes=15), 0, [], fetch=cupfake)
        A = json.load(open(os.path.join(OUT, "fac", "season.json")))
        days2 = [u.split("dates=")[1][:8] for u in calls[n0:] if "scoreboard?dates=" in u]
        check(len(days2) == CUP_DAYS and not set(days2) & set(days) and days2[0] == "20261109" and "700" in A["matches"] and not any(u.endswith("/teams") for u in calls[n0:]),
              "the next run carries the cup's season forward and reads only days it has not read")
        # ---- the NBA's five positions, from ESPN's depth charts
        dcalls = []
        def chart(u, short=False):
            dcalls.append(u); tid = int(u.rsplit("/", 2)[1])
            if short and tid > 10: return None
            slot = lambda ab, ids: {"position": {"abbreviation": ab}, "athletes": [{"id": i, "displayName": f"P{i}"} for i in ids]}
            return {"team": {"abbreviation": f"T{tid:02d}"}, "depthchart": [{"id": "1", "positions": {"pg": slot("PG", [tid * 100 + 1, tid * 100 + 2]), "sg": slot("SG", [tid * 100 + 2, tid * 100 + 3]),
                    "sf": slot("SF", [tid * 100 + 4]), "pf": slot("PF", [tid * 100 + 5, tid * 100 + 4]), "c": slot("C", [tid * 100 + 6])}}]}
        asked = nba_depth(now, fetch=chart); D = json.load(open(os.path.join(OUT, "nba", "depth.json"))); first = open(os.path.join(OUT, "nba", "depth.json"), "rb").read()
        check(asked == 30 and len(dcalls) == 30 and dcalls[0].endswith("/basketball/nba/teams/1/depthcharts") and len(D["teams"]) == 30 and D["teams"]["T13"] == {"PG": ["1301", "1302"], "SG": ["1302", "1303"], "SF": ["1304"], "PF": ["1305", "1304"], "C": ["1306"]}
              and D["mirrored"] == "2026-11-23T08:00:00Z" and META["nba/depth.json"]["ok"] and META["nba/depth.json"]["n"] == 30,
              "NBA depth charts: each team's five positions, PG SG SF PF C, with its players' ids first choice first")
        os.makedirs(os.path.join(PREV, "nba"), exist_ok=True); shutil.copy(os.path.join(OUT, "nba", "depth.json"), os.path.join(PREV, "nba", "depth.json")); os.remove(os.path.join(OUT, "nba", "depth.json")); n0 = len(dcalls)
        asked = nba_depth(now + dt.timedelta(hours=2), fetch=chart)
        check(asked == 0 and len(dcalls) == n0 and open(os.path.join(OUT, "nba", "depth.json"), "rb").read() == first and META["nba/depth.json"]["ok"],
              "inside six hours the depth charts are not asked for again: the file is written byte for byte as it was")
        os.remove(os.path.join(OUT, "nba", "depth.json"))
        asked = nba_depth(now + dt.timedelta(hours=7), fetch=lambda u: chart(u, short=True))
        check(asked == 30 and open(os.path.join(OUT, "nba", "depth.json"), "rb").read() == first and META["nba/depth.json"].get("stale") and "only 10 of 30" in META["nba/depth.json"]["why"],
              "when most teams' charts do not answer, the last good file is kept rather than replaced by a part of the league")
        os.remove(os.path.join(OUT, "nba", "depth.json"))
        asked = nba_depth(now + dt.timedelta(hours=7), fetch=chart)
        check(asked == 30 and json.load(open(os.path.join(OUT, "nba", "depth.json")))["mirrored"] == "2026-11-23T15:00:00Z", "after six hours they are read again")
    finally:
        globals()["get"] = real_get; OUT, PREV = keep_dirs; shutil.rmtree(d, ignore_errors=True)
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    elif "--rebuild" in sys.argv: rebuild(dry="--dry" in sys.argv, force="--force" in sys.argv)
    else: run()
