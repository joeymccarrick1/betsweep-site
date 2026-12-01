"""FanDuel's prices for a sport's coming games, saved before they start (owner 12/1: "Yes, save them daily"; he added ODDS_API_KEY).

Run by its own job (.github/workflows/sport-prices.yml on the site repo), never by feeds-sports: this is the only sports step that reads
a secret. Without saved prices nothing on the NBA / soccer pages can be called an edge, and nothing can be graded against the book.

  ODDS_API_KEY=... python -m sports.snapshot_prices epl --out <folder of the sport-prices branch>      (--dry-run: list the games, free)

WHEN a match is priced (the job runs every half hour; the events list is free, so most runs spend nothing):
  - once when it is within --hours (30) of kickoff and has no snapshot yet            ("the day before")
  - once more inside the last --late (3) hours, when line-ups are near                ("the close")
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
# checked against the-odds-api.com/sports-odds-data/betting-markets.html on 12/1: no "to score or assist" key exists there
MARKETS = {"epl": ["h2h", "totals", "double_chance", "btts", "player_goal_scorer_anytime", "player_shots", "player_shots_on_target", "player_assists"]}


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


def due(ev, snaps, now, hours, late):
    """which pull, if any, this event is owed now: 'early', 'late' or None (pure: tested in tests/sport_prices.py)"""
    ko = when(ev["commence_time"]); left = (ko - now).total_seconds() / 3600.0
    if left <= 0.1 or left > hours: return None
    taken = [when(s) for s in snaps or []]
    if left <= late: return None if any((ko - t).total_seconds() / 3600.0 <= late for t in taken) else "late"
    return None if taken else "early"


_IDS = re.compile(r"[?&]marketId(?:%5B0%5D|\[0\])?=([0-9.]{1,24})(?:&|$).*?selectionId(?:%5B0%5D|\[0\])?=([0-9]{1,24})(?:&|$)")
def ids(link):
    """FanDuel's market and selection numbers out of a betslip link (digits and dots only; anything else is dropped). The link itself
    is not kept: the page builds its own from these two numbers (owner 12/1: FanDuel bet links on the sport pages)."""
    m = _IDS.search(str(link or ""))
    return (m.group(1), m.group(2)) if m else (None, None)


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
    ap.add_argument("--hours", type=float, default=30.0); ap.add_argument("--late", type=float, default=3.0)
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
    todo = [(e, d) for e in events for d in [due(e, (index.get(e["id"]) or {}).get("snaps"), now, a.hours, a.late)] if d]
    if a.again > 0:
        have = {e["id"] for e, _ in todo}
        soon = sorted((e for e in events if e["id"] not in have and 0.1 < (when(e["commence_time"]) - now).total_seconds() / 3600.0 <= a.hours), key=lambda e: e["commence_time"])[:a.again]
        todo += [(e, "late" if (when(e["commence_time"]) - now).total_seconds() / 3600.0 <= a.late else "early") for e in soon]
    print(f"{a.sport} prices: {len(events)} events listed, {len(todo)} owed a snapshot ({sum(1 for _, d in todo if d == 'late')} at the close); {spent} of {a.cap} credits spent in {month}")
    if a.dry_run or not todo: return 0
    wrote = 0; left = None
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
        ddir = os.path.join(sdir, e["commence_time"][:10]); os.makedirs(ddir, exist_ok=True)
        fn = f"{e['id']}_{now.strftime('%Y%m%dT%H%MZ')}.json"
        json.dump(rec, open(os.path.join(ddir, fn), "w"), separators=(",", ":"))
        x = index.setdefault(e["id"], {"home": e.get("home_team"), "away": e.get("away_team"), "ko": e["commence_time"], "snaps": [], "files": []})
        x["snaps"].append(stamp); x["files"].append(f"{e['commence_time'][:10]}/{fn}"); wrote += 1
        print(f"  {kind:5s} {e.get('home_team')} v {e.get('away_team')}: {len(rec['markets'])} markets, {sum(len(m['o']) for m in rec['markets'])} prices, {cost} credits")
    usage.setdefault(month, {})[a.sport] = spent; usage["updated"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if left is not None: usage["account_left"] = left
    json.dump(usage, open(up, "w"), indent=1); json.dump(index, open(ip, "w"), separators=(",", ":"))
    print(f"{a.sport} prices: {wrote} snapshots saved; {spent} of {a.cap} credits spent in {month}" + (f"; the account has {left} left" if left is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
