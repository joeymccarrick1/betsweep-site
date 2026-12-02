"""FanDuel's prices for a sport's coming games, saved before they start (owner 12/1: "Yes, save them daily"; he added ODDS_API_KEY).

Run by its own job (.github/workflows/sport-prices.yml on the site repo), never by feeds-sports: this is the only sports step that reads
a secret. Without saved prices nothing on the NBA / soccer pages can be called an edge, and nothing can be graded against the book.

  ODDS_API_KEY=... python -m sports.snapshot_prices epl --out <folder of the sport-prices branch>      (--dry-run: list the games, free)

WHEN a match is priced (the job runs every half hour and whenever the line-up feed starts it; the events list is free, so most runs
spend nothing). Two pulls a match, as before 12/2; what moved is the second one (owner 12/2: "once lineups come out a lot of Fanduel
lines get updated too. That's when people mostly make bets on soccer"):
  - once when it is within --hours (30) of kickoff and has no snapshot yet                       ("early": the day before)
  - once after its elevens are in the line-up feed, --settle (1) minute on                        ("lineups")
    The elevens' time is read from the line-up feed's public file (the feeds-sports branch, <sport>/lineups.json: posted_at).
    No longer wait is needed because the feed is already late: on 12/2 the clubs named their teams at 1:00 PM Central for the 2:15
    kickoffs and ESPN had none until 1:16, so FanDuel has had a quarter of an hour by the time this job hears of them. The feed
    job starts this one in the same run that first carries the elevens (.github/feeds_sports.py on the site repo, lineups_step).
    When that file is out of reach, or the elevens never show there: one pull inside the last --late (0.75) hours instead ("late").
  - one more ("again") only when the pull after the elevens came back with fewer markets than an earlier one, a quarter of an hour on
    (FanDuel had them down). At most once a match.
Until 12/2 the second pull was taken three hours out, which is before the elevens and so before the prices people bet at.
WHAT is saved: FanDuel's markets as the API returns them (prices, points, selection ids; the long links are dropped), one small file a
snapshot under <sport>/<kickoff date>/<event id>_<stamp>.json, plus <sport>/index.json (which events have which snapshots) and
usage.json (credits this job has spent, by month).

THE BUDGET IS THE NFL'S FIRST. One credit per market that comes back, per match. The NFL pulls use about 17,400 of the plan's 20,000 a
month, so this job (a) never spends more than --cap credits in a calendar month (1,200), counted from the API's own x-requests-last
header, and (b) stops for the day whenever the account has fewer than --reserve (1,500) left. The NBA is not priced here: at about
6,300 credits a month it does not fit the plan (sports/README.md).

The key is read from the environment and goes only into the request. Nothing that could hold it is ever printed: errors are reported
by kind and status code, never by URL.
"""
import argparse, re, datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request

BASE = "https://api.the-odds-api.com/v4"
SPORT_KEYS = {"epl": "soccer_epl", "nba": "basketball_nba", "cfb": "americanfootball_ncaaf"}
# 12/1: the-odds-api.com/sports-odds-data/betting-markets.html lists no "to score or assist" key. 12/2: the service's own list of FanDuel's
# markets for a match (probe() below, Tottenham v Fulham) does: player_to_score_or_assist. It takes the place of "totals", which no page
# read and FanDuel returned for three matches in ten - so a pull costs what it did, or one credit more where totals was not coming back.
MARKETS = {"epl": ["h2h", "double_chance", "btts", "player_goal_scorer_anytime", "player_to_score_or_assist", "player_shots", "player_shots_on_target", "player_assists"]}


def get(path, params, timeout=30):
    """-> (json, headers) or raises RuntimeError with a message that cannot hold the key"""
    try:
        with urllib.request.urlopen(f"{BASE}/{path}?{urllib.parse.urlencode(params)}", timeout=timeout) as r:
            return json.load(r), r.headers
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"the odds service answered {e.code}") from None
    except Exception as e:
        raise RuntimeError(f"the odds service could not be reached ({type(e).__name__})") from None


def when(s): return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


FEED = "https://raw.githubusercontent.com/{repo}/feeds-sports/{folder}/lineups.json"
FOLDER = {"epl": "epl"}
LAST, WINDOW, RETRY = 0.9, 1.6, 15.0   # hours from kickoff inside which a snapshot is after the team news whatever the feed says; hours the
#                                        feed watches a match's elevens; minutes before a thin snapshot earns its one retry


def fold(s):
    """a club's name for matching the odds service's event to the line-up feed's match: lower case, '&' as 'and', no 'fc' / 'afc'"""
    w = re.sub(r"[^a-z ]", " ", str(s or "").lower().replace("&", " and ")).split()
    return " ".join(x for x in w if x not in ("fc", "afc", "cf"))


def same_club(a, b):
    """'Newcastle' ~ 'Newcastle United', 'AFC Bournemouth' ~ 'Bournemouth'; never 'Manchester City' ~ 'Manchester United'"""
    A, B = fold(a).split(), fold(b).split()
    return bool(A and B) and (A[:len(B)] == B or B[:len(A)] == A)


def posted_for(ev, feed):
    """this event's elevens, from the line-up feed's file: the time they were first seen | True (in, time not recorded) |
    False (the feed lists the match and has no elevens yet) | None (the feed does not list it, or there is no feed)"""
    try: ko = when(ev["commence_time"])
    except Exception: return None
    for m in (feed or {}).get("matches") or []:
        try: gap = abs((when(m.get("date")) - ko).total_seconds())
        except Exception: continue
        names = [t.get("name") for t in m.get("teams") or []]
        hit = sum(1 for side in (ev.get("home_team"), ev.get("away_team")) if any(same_club(side, n) for n in names))
        if not (hit == 2 and gap <= 12 * 3600 or hit == 1 and gap <= 300): continue
        if not m.get("posted"): return False
        try: return when(m["posted_at"])
        except Exception: return True
    return None


def due(ev, snaps, now, hours=30.0, late=0.75, posted=None, settle=1.0, sizes=None):
    """which pull, if any, this event is owed now: 'early', 'lineups', 'late', 'again' or None (pure: tested in tests/sport_prices.py)
    posted: posted_for()'s answer.  sizes: how many markets each snapshot held, beside snaps (None where it was not recorded)."""
    ko = when(ev["commence_time"]); left = (ko - now).total_seconds() / 3600.0
    if left <= 0.1 or left > hours: return None
    taken = [when(s) for s in snaps or []]; n = (list(sizes or []) + [None] * len(taken))[:len(taken)]
    near = lambda t, h: (ko - t).total_seconds() / 3600.0 <= h
    if posted:                                                        # the elevens are in
        if posted is True: after = [i for i, t in enumerate(taken) if near(t, WINDOW)]
        else:
            ready = posted + dt.timedelta(minutes=settle)
            after = [i for i, t in enumerate(taken) if t >= ready or near(t, LAST)]
            if not after and now < ready: return None                 # not yet: the feed job waits the same minute before it starts this job
        if not after: return "lineups"
        before = [n[i] for i in range(len(taken)) if i not in after and n[i] is not None]
        i = after[0]
        thin = len(after) == 1 and n[i] is not None and before and n[i] < max(before)
        return "again" if thin and (now - taken[i]).total_seconds() >= RETRY * 60 and left > 0.2 else None
    if left <= late: return None if any(near(t, WINDOW) for t in taken) else "late"
    return None if taken else "early"


def lineups(sport, repo=None, timeout=40):
    """the line-up feed's file for this sport, or None. A public file, and the key goes nowhere near either request.
    Read from the branch itself with git (a commit and one small file, under a second): the raw file address serves a copy up to five
    minutes old, and those five minutes are the point here. The raw address is the fallback when git is not at hand."""
    repo = repo or os.environ.get("GITHUB_REPOSITORY") or ""
    if sport not in FOLDER or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo): return None
    f = f"{FOLDER[sport]}/lineups.json"
    try:
        import subprocess, tempfile
        env = {k: v for k, v in os.environ.items() if k != "ODDS_API_KEY"}; env["GIT_TERMINAL_PROMPT"] = "0"
        with tempfile.TemporaryDirectory() as d:
            git = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, timeout=timeout, env=env)
            if git("init", "-q").returncode == 0 and git("fetch", "-q", "--depth", "1", "--filter=blob:none", f"https://github.com/{repo}.git", "feeds-sports").returncode == 0:
                r = git("show", f"FETCH_HEAD:{f}")
                if r.returncode == 0: return json.loads(r.stdout)
    except Exception: pass
    try:
        with urllib.request.urlopen(FEED.format(repo=repo, folder=FOLDER[sport]), timeout=15) as r: return json.load(r)
    except Exception: return None


_IDS = re.compile(r"[?&]marketId(?:%5B0%5D|\[0\])?=([0-9.]{1,24})(?:&|$).*?selectionId(?:%5B0%5D|\[0\])?=([0-9]{1,24})(?:&|$)")
def ids(link):
    """FanDuel's market and selection numbers out of a betslip link (digits and dots only; anything else is dropped). The link itself
    is not kept: the page builds its own from these two numbers (owner 12/1: FanDuel bet links on the sport pages)."""
    m = _IDS.search(str(link or ""))
    return (m.group(1), m.group(2)) if m else (None, None)


# 12/2 (owner: "'To score or assist' is a major leg we can bet on ... Let's figure it out"): the odds service carries no price for that
# FanDuel market, so the pages cannot link the leg. What they can do is open FanDuel's own page for the match, where the market is
# listed. The page's address is kept only when it is exactly sportsbook.fanduel.com/soccer/<league>/<match>-<number>; the page builds
# its link from that path and nothing else.
_EV = re.compile(r"^https://sportsbook\.fanduel\.com/(soccer/[a-z0-9-]{1,80}/[a-z0-9-]{1,160}-[0-9]{4,12})/?(?:[?#].*)?$")
def ev_path(link):
    m = _EV.match(str(link or ""))
    return m.group(1) if m else None


def shape(link):
    """a link's outline for the log when it is not one this keeps: the host and the path with every letter an a and every digit a 9"""
    m = re.match(r"^https?://([^/?#]{1,80})([^?#]{0,200})", str(link or ""))
    return (m.group(1) + re.sub(r"[0-9]", "9", re.sub(r"[A-Za-z]", "a", m.group(2)))) if m else "no link"


def probe(sport, ev, key, sdir, now):
    """ONE look, the first time this job runs after 12/2, at which FanDuel markets the odds service lists for a match (one credit):
    <sport>/markets.json = {"at", "event", "keys": [...], "unread": [keys this job does not pull]}. It is how the job will know if a
    key for 'to score or assist' exists that its documentation does not show. Not repeated: the file is the record. -> credits spent."""
    path = os.path.join(sdir, "markets.json")
    if os.path.exists(path): return 0
    try:
        js, h = get(f"sports/{SPORT_KEYS[sport]}/events/{ev['id']}/markets", {"apiKey": key, "regions": "us", "bookmakers": "fanduel"})
    except RuntimeError as e:
        print(f"{sport} market list: {e}; not saved"); return 0
    fd = next((b for b in (js or {}).get("bookmakers") or [] if b.get("key") == "fanduel"), None) or {}
    keys = sorted({str(m.get("key")) for m in fd.get("markets") or [] if re.fullmatch(r"[a-z0-9_]{1,60}", str(m.get("key") or ""))})
    try: cost = int(float(h.get("x-requests-last") or 1))
    except Exception: cost = 1
    if not keys:
        print(f"{sport} market list: the odds service listed no FanDuel market for {ev.get('home_team')} v {ev.get('away_team')}; not saved ({cost} credit)"); return cost
    unread = [k for k in keys if k not in MARKETS[sport]]
    json.dump({"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "event": ev["id"], "home": ev.get("home_team"), "away": ev.get("away_team"), "keys": keys, "unread": unread}, open(path, "w"), indent=1)
    both = [k for k in keys if "assist" in k and ("goal" in k or "scor" in k)]
    print(f"{sport} market list: {len(keys)} FanDuel markets listed for {ev.get('home_team')} v {ev.get('away_team')} ({cost} credit); not pulled by this job: {', '.join(unread) or 'none'}"
          + (f"; LOOKS LIKE SCORE OR ASSIST: {', '.join(both)}" if both else "; none of them is a score-or-assist market"))
    return cost


def slim(markets):
    out = []
    for m in markets or []:
        O = []
        for o in m.get("outcomes") or []:
            mid, sel = ids(o.get("link"))
            O.append({k: v for k, v in (("n", o.get("name")), ("d", o.get("description")), ("p", o.get("price")), ("pt", o.get("point")), ("sid", sel or o.get("sid")), ("mid", mid)) if v is not None})
        out.append({"key": m.get("key"), "at": m.get("last_update"), "sid": m.get("sid"), "o": O})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sport", choices=sorted(MARKETS)); ap.add_argument("--out", required=True)
    ap.add_argument("--hours", type=float, default=30.0); ap.add_argument("--late", type=float, default=0.75)
    ap.add_argument("--settle", type=float, default=1.0, help="minutes between the elevens showing in the line-up feed and the pull")
    ap.add_argument("--cap", type=int, default=1200); ap.add_argument("--reserve", type=int, default=1500)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--again", type=int, default=0, help="also re-pull the next N events not yet started, owed or not (a hand-run, e.g. after a new field is saved); the caps still hold")
    a = ap.parse_args()
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        print("ODDS_API_KEY is not set for this job: nothing priced"); return 0
    now = dt.datetime.now(dt.timezone.utc); month = now.strftime("%Y-%m")
    sdir = os.path.join(a.out, a.sport); os.makedirs(sdir, exist_ok=True)
    def load(p, d):
        try: return json.load(open(p))
        except Exception: return d
    up, ip = os.path.join(a.out, "usage.json"), os.path.join(sdir, "index.json")
    usage, index = load(up, {}), load(ip, {})
    spent = int((usage.get(month) or {}).get(a.sport, 0))
    try:
        events, _ = get(f"sports/{SPORT_KEYS[a.sport]}/events", {"apiKey": key})
    except RuntimeError as e:
        print(f"{a.sport} prices: {e}; nothing priced this run"); return 0
    feed = lineups(a.sport); seen = {e["id"]: posted_for(e, feed) for e in events}
    todo = [(e, d) for e in events for x in [index.get(e["id"]) or {}] for d in [due(e, x.get("snaps"), now, a.hours, a.late, seen[e["id"]], a.settle, x.get("mk"))] if d]
    if a.again > 0:
        have = {e["id"] for e, _ in todo}
        soon = sorted((e for e in events if e["id"] not in have and 0.1 < (when(e["commence_time"]) - now).total_seconds() / 3600.0 <= a.hours), key=lambda e: e["commence_time"])[:a.again]
        todo += [(e, "hand") for e in soon]
    kinds = ", ".join(f"{sum(1 for _, d in todo if d == k)} {w}" for k, w in (("early", "early"), ("lineups", "after the line-ups"), ("late", "at the close"), ("again", "again"), ("hand", "by hand")) if any(d == k for _, d in todo))
    ins = [v for v in seen.values() if v is not None]
    soonest = sorted((e for e in events if 0.1 < (when(e["commence_time"]) - now).total_seconds() / 3600.0 <= a.hours), key=lambda e: e["commence_time"])
    if soonest and not a.dry_run and spent + 1 <= a.cap:
        cost = probe(a.sport, soonest[0], key, sdir, now)
        if cost: spent += cost; usage.setdefault(month, {})[a.sport] = spent; json.dump(usage, open(up, "w"), indent=1)
    print(f"{a.sport} prices: {len(events)} events listed, {len(todo)} owed a snapshot{' (' + kinds + ')' if kinds else ''}; {spent} of {a.cap} credits spent in {month}")
    print(f"{a.sport} line-ups: " + (f"the feed lists {len(ins)} of these events, {sum(1 for v in ins if v)} with elevens" if feed is not None else "the feed's file is not in reach, so the second pull falls back to the last 45 minutes"))
    if a.dry_run or not todo: return 0
    wrote = 0; left = None; said_shape = False
    for e, kind in sorted(todo, key=lambda x: x[0]["commence_time"]):
        if spent + len(MARKETS[a.sport]) > a.cap:
            print(f"stopped: this month's cap of {a.cap} credits would be passed"); break
        if left is not None and left < a.reserve:
            print(f"stopped: the account has {left} credits left, under the {a.reserve} kept for the NFL pulls"); break
        try:
            js, h = get(f"sports/{SPORT_KEYS[a.sport]}/events/{e['id']}/odds", {"apiKey": key, "bookmakers": "fanduel", "markets": ",".join(MARKETS[a.sport]), "oddsFormat": "american", "includeSids": "true", "includeLinks": "true"})
        except RuntimeError as err:
            print(f"  {e.get('home_team')} v {e.get('away_team')}: {err}"); continue
        try: cost = int(float(h.get("x-requests-last") or 0)); left = int(float(h.get("x-requests-remaining"))) if h.get("x-requests-remaining") is not None else left
        except Exception: cost = len(MARKETS[a.sport])
        spent += cost
        fd = next((b for b in js.get("bookmakers") or [] if b.get("key") == "fanduel"), None)
        stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        rec = {"id": e["id"], "sport": a.sport, "home": e.get("home_team"), "away": e.get("away_team"), "ko": e["commence_time"], "at": stamp, "pull": kind, "book": "fanduel", "markets": slim((fd or {}).get("markets"))}
        ev = ev_path((fd or {}).get("link"))
        if ev: rec["ev"] = ev
        elif fd and not said_shape: said_shape = True; print(f"  FanDuel's page for the match is not kept: its link is not the shape this job knows ({shape(fd.get('link'))})")
        ddir = os.path.join(sdir, e["commence_time"][:10]); os.makedirs(ddir, exist_ok=True)
        fn = f"{e['id']}_{now.strftime('%Y%m%dT%H%MZ')}.json"
        json.dump(rec, open(os.path.join(ddir, fn), "w"), separators=(",", ":"))
        x = index.setdefault(e["id"], {"home": e.get("home_team"), "away": e.get("away_team"), "ko": e["commence_time"], "snaps": [], "files": []})
        x["mk"] = (list(x.get("mk") or []) + [None] * len(x["snaps"]))[:len(x["snaps"])] + [len(rec["markets"])]
        x["snaps"].append(stamp); x["files"].append(f"{e['commence_time'][:10]}/{fn}"); wrote += 1
        print(f"  {kind:7s} {e.get('home_team')} v {e.get('away_team')}: {len(rec['markets'])} markets, {sum(len(m['o']) for m in rec['markets'])} prices, {cost} credits")
    usage.setdefault(month, {})[a.sport] = spent; usage["updated"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if left is not None: usage["account_left"] = left
    json.dump(usage, open(up, "w"), indent=1); json.dump(index, open(ip, "w"), separators=(",", ":"))
    print(f"{a.sport} prices: {wrote} snapshots saved; {spent} of {a.cap} credits spent in {month}" + (f"; the account has {left} left" if left is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
