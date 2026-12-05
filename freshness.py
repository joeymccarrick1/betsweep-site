"""12/3 - how fresh each source the site is built from was, for /status/ (the brief's "data freshness in one place" and "stale-data
alarms in one place"). reprice.py calls collect() when it writes data/build-status.json, so the list always describes the build
being served. Names, times and counts only: no addresses, no row contents, nothing from the environment.

Two kinds of row:
  "g": [ok, warn]  minutes - the page grades these against the reader's clock (now - "a"). They are the sheet's FanDuel tabs and the
                   trade values: when one of them stalls, prices stop moving, the hourly build stops publishing, and only the reader's
                   clock can say how old the pull has become.
  "l" + "lv"       minutes the source was behind when this build started, graded here. They are the jobs that run beside the build
                   (ESPN mirror, availability check, the sports boards): a row says whether the job had kept up when the site was
                   built. The page's "Site rebuilt" line says how old that build is.
  "v" + "lv"       a count graded here (the Leg Board against FanDuel's newest pull).
"m" is a floor on the page's grade ("warn") and "n" the sentence that explains it.

The schedules behind the limits are the sheet's own (FanDuelOdds.gs setupTrigger: a full pull daily at 6 AM Central plus the
Sunday, Thursday and Monday windows; FanDuelGameLines.gs: every 6 hours; MarketValues.gs: daily at 5 AM), the feeds job (every
10 minutes), the sheet copy (every 30) and the sports job (every 15; the Premier League board is kept up to 100 minutes when no
kickoff is near, sports/epl/publish.py KEEP_MINUTES).

  python3 freshness.py [clone]     prints what it would write, from ./in and ./site (and the clone's copies)
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

CT = ZoneInfo("America/Chicago")
HOUR = 60
DAILY = [26 * HOUR, 50 * HOUR]          # a daily pull: amber once a morning's pull is missed (by 8 AM next day), red after two
SAME_RUN = 3 * HOUR                     # tabs one FanDuel refresh writes are stamped within minutes of each other
SPORTS = (("epl", "Premier League"), ("laliga", "La Liga"), ("seriea", "Serie A"), ("bundesliga", "Bundesliga"), ("mls", "MLS"),
          ("nba", "NBA"), ("cfb", "College football"))


def _ct(s):
    """'2026-12-02 6:34' (the sheet writes Central time; a trailing ' CT' is allowed) -> an aware UTC time, else None"""
    m = re.match(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?", str(s or ""))
    if not m:
        return None
    y, mo, d, hh, mi = m.groups()
    try:
        return dt.datetime(int(y), int(mo), int(d), int(hh or 0), int(mi or 0), tzinfo=CT).astimezone(dt.timezone.utc)
    except ValueError:
        return None


def _iso(s):
    """an ISO time from a feed or board ('...Z', '+00:00', or naive = UTC) -> aware UTC, else None"""
    try:
        t = dt.datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc)


def _z(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def _tab(in_dir, name):
    try:
        v = json.load(open(os.path.join(in_dir, name), encoding="utf-8"))["values"]
    except Exception:
        return None
    return v if v and isinstance(v[0], list) else None


def newest(v, col):
    """the newest Central-time stamp in one column of a mirrored sheet tab, and how many rows the tab has"""
    if not v or col not in v[0]:
        return None, 0
    i = v[0].index(col)
    ts = [t for t in (_ct(r[i]) for r in v[1:] if len(r) > i) if t]
    return (max(ts) if ts else None), len(v) - 1


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", str(s or "").lower()).strip()


def board_match(links, board):
    """How many of the Leg Board's priced rows carry the same price in FanDuel's newest pull (the links tab). Both come from one
    refresh: the odds tab the Leg Board scores and the links tab are written by the same run. On 12/2 the 6:34 AM run wrote the links
    and stopped before the odds tab, and the site ran on Tuesday's prices all day; on that board 32 receivers were priced against 93
    in the links. Healthy, the two agree on 98% of rows (12/3: 1,360 of 1,385)."""
    if not links or not board or "Player" not in links[0]:
        return None
    H = {c: i for i, c in enumerate(links[0])}
    need = ("Player", "Market", "Alt line (X+)", "FanDuel odds")
    if any(c not in H for c in need):
        return None
    L = {}
    for r in links[1:]:
        if len(r) > max(H[c] for c in need):
            L[(_norm(r[H["Player"]]), str(r[H["Market"]]).strip(), str(r[H["Alt line (X+)"]]).strip())] = str(r[H["FanDuel odds"]]).strip()
    rows = [r for r in board[1:] if len(r) > 3 and str(r[0]).strip() and str(r[3]).strip()]
    same = sum(1 for r in rows if L.get((_norm(r[0]), str(r[1]).strip(), str(r[2]).strip())) == str(r[3]).strip())
    return same, len(rows)


def _lag(t, started):
    return None if not (t and started) else max(0, round((started - t).total_seconds() / 60))


def _grade(minutes, ok, warn):
    return "" if minutes is None else "ok" if minutes <= ok else "warn" if minutes <= warn else "bad"


def _git_json(clone, ref, path):
    try:
        r = subprocess.run(["git", "-C", clone, "show", f"{ref}:{path}"], capture_output=True, text=True, timeout=20)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except Exception:
        return None


def _avail_status(s):
    """the availability job's own outcome (.github/avail_auto.py done()), cut to words fixed here: its error text is not repeated"""
    s = str(s or "")
    if s.startswith("nothing to write"):
        return ("ok", "nothing to change") if "needs Editor" not in s else ("bad", "it may not write to the sheet")
    if s == "wrote":
        return "ok", "wrote changes"
    if s.startswith("stopped: the ESPN feed is stale"):
        return "warn", "stopped: the ESPN feed was stale"
    if s.startswith("stopped: the ESPN injury feed is short"):
        return "warn", "stopped: the injury report looked short"
    if s.startswith("stopped:") and "changes in one run" in s:
        return "warn", "held: too many changes at once, left for a person"
    if s.startswith("stopped:"):
        return "warn", "stopped before writing"
    if s.startswith("needs Editor"):
        return "bad", "it may not write to the sheet"
    if s.startswith("no service account"):
        return "bad", "it has no sheet access"
    return "bad", "it failed"


def _board(site, clone, d):
    for root in (site, clone):
        if not root:
            continue
        try:
            return json.load(open(os.path.join(root, d, "board.json"), encoding="utf-8"))
        except Exception:
            pass
    return None


def _day(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", str(s or "").strip())
    return dt.date(int(m[1]), int(m[2]), int(m[3])).strftime("%b %-d") if m else ""


YARD = {"Receiving Yards", "Receptions", "Rushing Yards", "Passing Yards", "Passing TDs", "Rush + Rec Yards", "Longest Reception", "Completions", "Rush Attempts"}


CORE = ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions")   # the Leg Board's yardage markets: a miss in any one is a gap
def unpriced(in_dir, out_dir):
    """Players FanDuel posts yardage or catch props for (the newest pull, within a day of it) that the builder prices no leg for: no
    projection for a new role, or a name the model does not know. 12/3: Xavier Smith (LA, projected 0 with Puka Nacua on IR), Spencer
    Rattler (NO) and Max Klare (LA) - the kind of gap behind the owner's 11/30 "Why can't I bet on Colby Parkinson or Tyler Higbee?".
    Touchdown-only props are left out: FanDuel posts those for most of a roster.
    12/4: the four CORE markets are checked one by one too. A player priced for anything at all (an anytime TD) used to count as priced,
    which hid five starting QBs for weeks - Lawrence, Darnold, DeVito, Sanders, Rattler had no passing or rushing yards because the Leg
    Board's QB lookups stopped at row 60 of the QB tab. Returns [(name, team or "", [CORE markets missing] or [] when nothing is priced)]
    or None."""
    links = _tab(in_dir, "links.json")
    try:
        legs = json.load(open(os.path.join(out_dir, "builder_data.json"), encoding="utf-8"))["legs"]
    except Exception:
        return None
    if not links or "Player" not in links[0] or "Market" not in links[0]:
        return None
    H = {c: i for i, c in enumerate(links[0])}
    top, _ = newest(links, "Updated")
    try:
        import plydata
        nm_ = plydata.norm            # the site's own name match (suffixes, punctuation): "Travis Etienne Jr." is "Travis Etienne"
    except Exception:
        nm_ = _norm
    have = {nm_(l.get("pl")) for l in legs if not l.get("gl")}
    have_m = {(nm_(l.get("pl")), l.get("m")) for l in legs if not l.get("gl")}
    team = {}
    for f in ("proj_qb.json", "proj_rb.json", "proj_wr.json", "proj_te.json"):
        v = _tab(in_dir, f)
        if v and "Player" in v[0] and "Team" in v[0]:
            for r in v[1:]:
                if len(r) > v[0].index("Team"): team.setdefault(nm_(r[v[0].index("Player")]), str(r[v[0].index("Team")]).strip())
    out, seen = [], {}
    for r in links[1:]:
        if len(r) <= max(H["Player"], H["Market"]): continue
        mk = str(r[H["Market"]]).strip()
        if mk not in YARD: continue
        t = _ct(r[H["Updated"]]) if "Updated" in H and len(r) > H["Updated"] else None
        if top and t and (top - t).total_seconds() > 26 * 3600: continue      # a row a newer pull no longer carries
        n = nm_(r[H["Player"]])
        if not n or "defense" in str(r[H["Player"]]).lower(): continue
        if n not in have:                                                      # nothing of his is priced
            if n not in seen: seen[n] = len(out); out.append((str(r[H["Player"]]).strip(), team.get(n, ""), []))
        elif mk in CORE and (n, mk) not in have_m:                             # priced, but not in this yardage market
            if n not in seen: seen[n] = len(out); out.append((str(r[H["Player"]]).strip(), team.get(n, ""), []))
            if mk not in out[seen[n]][2]: out[seen[n]][2].append(mk)
    return out


def _nkeys(n):
    """the keys a name matches on: the folded name, and last name + first three letters ("Greg Desrosiers Jr." = "Gregory Desrosiers")"""
    try:
        from nmlegs import fold
    except Exception:
        fold = _norm
    f = fold(n); q = f.split(" ")
    return {f} | ({q[-1] + "|" + q[0][:3]} if len(q) >= 2 else set())


def price_only(out_dir):
    """12/5: the players the builder shows at FanDuel's price only - builder_data.json's "nm" legs (nmlegs.py: no model read), as
    match keys. They are still the model's gap, so /status/ keeps naming them, and says they can be bet on the site."""
    try:
        nm = json.load(open(os.path.join(out_dir, "builder_data.json"), encoding="utf-8")).get("nm") or []
    except Exception:
        return set()
    return set().union(*[_nkeys(l.get("pl")) for l in nm if l.get("pl")]) if nm else set()


def _po_txt(up, out_dir):
    """' (8 of them on the builder at FanDuel's price, no model read)' - or '' when none of them is"""
    po = price_only(out_dir)
    k = sum(1 for x in up if _nkeys(x[0]) & po) if po else 0
    if not k: return ""
    return f" ({'all' if k == len(up) and k > 1 else k} of them on the builder at FanDuel's price, no model read)" if k > 1 else " (1 of them on the builder at FanDuel's price, no model read)"


def unpriced_txt(up):
    """'Spencer Rattler (NO)' when nothing of his is priced, 'Trevor Lawrence (JAX: Passing Yards, Rushing Yards)' when some markets are"""
    def one(x):
        nm, tm, mk = (tuple(x) + ("", []))[:3]
        tail = ", ".join(sorted(mk, key=CORE.index)) if mk else ""
        return nm + (f" ({tm}: {tail})" if tm and tail else f" ({tm})" if tm else f" ({tail})" if tail else "")
    return ", ".join(one(x) for x in up[:6]) + (f" and {len(up) - 6} more" if len(up) > 6 else "")


# 12/4: two checks for gaps nothing else would show. (1) The mirror copies each tab through a fixed range (the site's
# .github/sheets_pull.py RANGES); a copy that fills its range to the last row, with a name in that row's first cell, is probably cut
# off: 'AUTO - Book Odds' ran to 15,252 rows against a 15,000-row pull, so about 250 Hard Rock prices (mostly WAS-TEN) never reached
# the site. (2) A Leg Board row whose 'Model proj' says NOT FOUND for a player the projection tabs DO have is a sheet lookup that
# misses him, not a missing projection: the Leg Board's QB lookups stopped at row 60 and five starting QBs had no yards prices.
def pull_ranges(clone):
    """{file: rows its pull range holds} from the clone's .github/sheets_pull.py, or {} when it cannot be read"""
    try: src = open(os.path.join(clone, ".github", "sheets_pull.py"), encoding="utf-8").read()
    except Exception: return {}
    m = re.search(r"BY_TITLE\s*=\s*(\{.*?\})\s*\n", src, re.S)
    try: by = json.loads(m.group(1)) if m else {}
    except Exception: by = dict(re.findall(r'"([^"]+)":\s*"([A-Za-z0-9_]+\.json)"', m.group(1))) if m else {}
    out = {}
    for tab, c1, r1, c2, r2 in re.findall(r'\("([^"]+)",\s*"([A-Z]+)(\d+):([A-Z]+)(\d+)"\)', src):
        f = "results_legs.json" if tab == "V2 - Boards Results Feed" and c1.startswith("AJ") else by.get(tab)
        if f: out[f] = int(r2) - int(r1) + 1
    return out


CUT_MIN = 150      # tables sized to their range on purpose (32 teams, the script multipliers) are smaller than this; growing logs are not
def cut_off(in_dir, clone):
    """[(file, rows)] for copies that fill their whole pull range with data in the last row, or None when the ranges are unknown.
    12/4 on the real copy: 'AUTO - Book Odds' (15,000 of 15,252 rows) and 'AUTO - Game Day Status' (200 of 268: Week 12's afternoon
    and night inactives - Drake Maye, Brock Purdy - never reached the site, and every Week 13 row would land past the range)."""
    rng = pull_ranges(clone) if clone else {}
    if not rng: return None
    try: pulled = json.load(open(os.path.join(in_dir, "MIRROR.json"), encoding="utf-8")).get("rows") or {}   # counts before weekgate trims ./in
    except Exception: pulled = {}
    out = []
    for f, n in sorted(rng.items()):
        if n < CUT_MIN: continue
        v = _tab(in_dir, f)
        got = max(len(v or []), int(pulled.get(f) or 0))
        if v and got >= n and v[-1] and str(v[-1][0]).strip(): out.append((f, got))
    return out


# 12/5 (range audit): limits INSIDE the sheet that a growing log walks into - the rows a tab holds (its grid) or the rows another tab's
# formulas read. The mirror copies these logs whole, so their row count and their rows a week show the limit coming weeks ahead. The
# audit found 'V2 - FanDuel Leg Snapshots' at 12,138 of its 20,000 rows (about 1,800 a week: full in Week 17) and 'AUTO - Player Game
# Log' at 4,006 of 4,500 (about 330 a week: the Week 14 load would run past it); owner 12/5 ("Yes, all of it") had both grown (+10,000,
# +3,000) and the snapshot reads opened up. When a limit here moves in the sheet, move it here too.
# (mirror file, tab, limit, the column holding the week or None for a table rebuilt each week, what sits at that limit)
SHEET_LIMITS = [
    ("gamelog.json", "AUTO - Player Game Log", 6500, "Week", "the Leg Board's and Alt Line Checker's hit-rate history reads to row 6,500"),
    ("gamelog.json", "AUTO - Player Game Log", 7500, "Week", "the tab holds 7,500 rows; the Tuesday stats load writes into them"),
    ("legsnaps.json", "V2 - FanDuel Leg Snapshots", 30000, "Week", "the tab holds 30,000 rows; the Thu/Sat/Sun freezes write into them"),
    ("wrcb.json", "AUTO - WR CB Matchups", 2000, "Week", "the tab holds 2,000 rows and the Matchup Boards read to row 2,000"),
    ("avail.json", "AUTO - Weekly Availability", 300, None, "the projection tabs look players up in rows 2-300"),
    ("ftdodds.json", "AUTO - First TD Odds", 1200, None, "the tab holds 1,200 rows and the First TD Board reads to row 1,200"),
    ("snaps.json", "AUTO - Snap Trends", 700, None, "the tab holds 700 rows and the RB, WR and TE projections read to row 700"),
]
LIMIT_WARN_WEEKS, LIMIT_BAD_WEEKS, LIMIT_FULL = 4, 2, 0.9
def sheet_limits(in_dir):
    """[{tab, file, rows, limit, rate, weeks, lv, what}] for every limit whose tab is in the copy, nearest first; rows = the sheet's last
    row (header included: each of these tabs is copied from A1), rate = rows a week (the median of the four weeks before the newest,
    which may still be filling) or None for a table rebuilt each week"""
    try: pulled = json.load(open(os.path.join(in_dir, "MIRROR.json"), encoding="utf-8")).get("rows") or {}
    except Exception: pulled = {}
    out = []
    for f, tab, limit, wcol, what in SHEET_LIMITS:
        v = _tab(in_dir, f)
        if not v: continue
        # the build's own copy of the game log carries zerostat.py's "PLAYED, NO STATS" lines (a player on the field with nothing to
        # record); the sheet never holds them, so they are not its rows (12/5: 4,469 counted against the sheet's 4,006)
        v = [v[0]] + [r for r in v[1:] if not any(str(c).startswith("PLAYED, NO STATS") for c in r)]
        rows = max(len(v), int(pulled.get(f) or 0))
        rate = weeks = None
        if wcol and wcol in v[0]:
            j = v[0].index(wcol); n = {}
            for r in v[1:]:
                if len(r) > j and re.fullmatch(r"\d+(\.0)?", str(r[j]).strip()): w = int(float(r[j])); n[w] = n.get(w, 0) + 1
            past = [n[w] for w in sorted(n)[:-1][-4:]]
            if past:
                past.sort(); rate = past[len(past) // 2] if len(past) % 2 else (past[len(past) // 2 - 1] + past[len(past) // 2]) / 2
        if rows >= limit: lv = "bad"
        elif rate: weeks = (limit - rows) / rate; lv = "bad" if weeks < LIMIT_BAD_WEEKS else "warn" if weeks < LIMIT_WARN_WEEKS else "ok"
        else: lv = "warn" if rows >= LIMIT_FULL * limit else "ok"
        out.append({"tab": tab, "file": f, "rows": rows, "limit": limit, "rate": rate, "weeks": weeks, "lv": lv, "what": what})
    rank = {"bad": 0, "warn": 1, "ok": 2}
    out.sort(key=lambda x: (rank[x["lv"]], x["weeks"] if x["weeks"] is not None else (1 - x["rows"] / x["limit"]) * 20))
    return out
def limit_txt(x, why=False):
    s = f"{x['tab']} at {x['rows']:,} of {x['limit']:,} rows"
    if x["rows"] >= x["limit"]: return s + " - at the limit: " + x["what"]
    if x["weeks"] is not None: s += f" (about {x['weeks']:.0f} week{'' if round(x['weeks']) == 1 else 's'} at {round(x['rate']):,} a week)"
    return s + (": " + x["what"] if why else "")


def limits_ok_txt(lim):
    """all clear: the nearest of the growing logs, and the fullest of the tables rebuilt each week"""
    g = [x for x in lim if x["weeks"] is not None]; t = sorted((x for x in lim if x["weeks"] is None), key=lambda x: -x["rows"] / x["limit"])
    bits = (["nearest: " + limit_txt(g[0])] if g else []) + ([f"fullest table: {t[0]['tab']} at {t[0]['rows']:,} of {t[0]['limit']:,}"] if t else [])
    return "; ".join(bits)


def lookup_misses(in_dir):
    """names the Leg Board marks NOT FOUND although a projection tab has them, or None without a Leg Board"""
    lb = _tab(in_dir, "legboard.json")
    if not lb or "Model proj" not in lb[0]: return None
    try:
        import plydata
        nm_ = plydata.norm
    except Exception:
        nm_ = _norm
    known = set()
    for f in ("proj_qb.json", "proj_rb.json", "proj_wr.json", "proj_te.json"):
        v = _tab(in_dir, f)
        if v and "Player" in v[0]:
            i = v[0].index("Player"); known |= {nm_(r[i]) for r in v[1:] if len(r) > i and str(r[i]).strip()}
    j = lb[0].index("Model proj"); out = []
    for r in lb[1:]:
        if len(r) <= j or str(r[j]).strip().upper() != "NOT FOUND" or "/" in str(r[0]) or "defense" in str(r[0]).lower(): continue
        if nm_(r[0]) in known and r[0].strip() not in out: out.append(r[0].strip())
    return out


# 12/4 (brief #20 gap: "errors and credits"): the odds service's credits. The soccer price job (sports/snapshot_prices.py) saves the
# account's remaining count from every answer's x-requests-remaining header in usage.json on the sport-prices branch; the NFL pulls in
# the sheet spend from the same 20,000-a-month account (about 600 a day at full tilt: FanDuelOdds.gs CORE_PER_DAY x 1.15).
NFL_PER_DAY, SOCCER_CAP = 600, 1200
def credits(clone, now=None):
    """{"left", "at", "soccer", "need", "lv"} from the sport-prices branch, or None when it is out of reach"""
    import subprocess, calendar
    if not clone: return None
    try:
        subprocess.run(["git", "-C", clone, "fetch", "-q", "--depth", "1", "origin", "+sport-prices:refs/remotes/origin/sport-prices"], capture_output=True, timeout=60)
        u = json.loads(subprocess.run(["git", "-C", clone, "show", "origin/sport-prices:usage.json"], capture_output=True, timeout=30).stdout)
    except Exception: return None
    left = u.get("account_left")
    if left is None: return None
    now = now or dt.datetime.now(dt.timezone.utc); mon = now.strftime("%Y-%m")
    days = calendar.monthrange(now.year, now.month)[1] - now.day + 1
    need = days * NFL_PER_DAY; spent = sum(v for v in (u.get(mon) or {}).values() if isinstance(v, (int, float)))
    lv = "ok" if left >= need else "warn" if left >= 0.6 * need else "bad"
    return {"left": int(left), "at": u.get("updated"), "soccer": int(spent), "need": need, "days": days, "lv": lv}
def _props_only(v):
    """'AUTO - Book Odds' without its gl| game-line rows: those come from their own job (the "gamelines" row), so their stamp is not the
    props pull's. 12/5: the owner's 11:04 AM game-line refresh made the 6:35 AM props, first-TD and unders tabs read 'older than the
    newest pull ... that run stopped before this tab' - it had not."""
    if not v or "Key" not in v[0]: return v
    k = v[0].index("Key")
    return [v[0]] + [r for r in v[1:] if not (len(r) > k and str(r[k]).startswith("gl|"))]


def collect(in_dir, site=None, clone=None, started=None, feeds_ref="origin/feeds", out_dir=None):
    """(rows, data) - rows for /status/'s freshness list; data adds 'gamelog_through' to the record's 'how far the data reaches'"""
    started = _iso(started) if isinstance(started, str) else started
    rows, data = [], {}
    links = _tab(in_dir, "links.json")
    # the FanDuel refresh's tabs: one run writes them all, so each should carry the newest of their stamps
    fd = [("props", "FanDuel player props", links, "Updated", "the full pull runs daily at 6 AM Central and again around kickoffs"),
          ("ftd", "First touchdown prices", _tab(in_dir, "ftdodds.json"), "Pulled at (CT)", "written by the same pull as the props"),
          ("unders", "FanDuel unders", _tab(in_dir, "unders.json"), "Pulled (CT)", "written by the same pull as the props"),
          ("books", "DraftKings and Hard Rock prices", _props_only(_tab(in_dir, "bookodds.json")), "Updated", "written by the same pull as the props")]
    got = [(k, t, newest(v, c), d) for k, t, v, c, d in fd]
    top = max((x[2][0] for x in got if x[2][0]), default=None)
    for k, t, (at, n), d in got:
        r = {"k": k, "t": t, "d": d, "a": _z(at), "g": DAILY}
        if not at:
            r.update(lv="warn", v="no rows in the newest sheet copy" if not n else "no time on its rows")
            r.pop("g")
        elif top and (top - at).total_seconds() / 60 > SAME_RUN:
            r.update(m="warn", n="older than the newest pull (" + top.astimezone(CT).strftime("%a %-I:%M %p") + " Central): that run stopped before this tab")
        rows.append(r)
    # 12/5: the DK/HR game lines are their own job's rows in the same tab (Key gl|...). On 12/5 the 6 AM runs left the tab with none and
    # only the build log said so ("WARNING: DK/HR game lines stale"); spread, total and moneyline legs then show FanDuel's price alone.
    bo = _tab(in_dir, "bookodds.json")
    if bo:
        gl = [bo[0]] + [r for r in bo[1:] if len(r) > 1 and str(r[1]).startswith("gl|")]
        at, n = newest(gl, "Updated")
        games = len({r[10] for r in gl[1:] if len(r) > 10})
        r = {"k": "gamelines", "t": "DraftKings and Hard Rock game lines",
             "d": "their own job (the 6 AM window and the Sunday and night-game windows); without them spread, total and moneyline legs show FanDuel's price alone. Sheet: FanDuel odds > Refresh game lines (DK/HR) now"}
        if len(gl) == 1 or not at:
            r.update(v="none in the newest sheet copy", lv="bad")
        else:
            age = ((started or dt.datetime.now(dt.timezone.utc)) - at).total_seconds() / 3600
            r.update(v=f"{len(gl) - 1:,} rows over {games} games, " + at.astimezone(CT).strftime("%a %-I:%M %p") + " Central", a=_z(at),
                     lv="ok" if age <= 30 else "warn")
        rows.append(r)
    bm = board_match(links, _tab(in_dir, "legboard.json"))
    if bm:
        same, n = bm
        share = same / n if n else 0
        rows.insert(1, {"k": "board", "t": "The Leg Board's prices", "v": f"{same:,} of {n:,} match FanDuel's newest pull",
                        "d": "the Leg Board scores the sheet's odds tab; when the two part, that tab missed a pull",
                        "lv": "ok" if n and share >= 0.85 else "warn" if share >= 0.5 else "bad"})
    up = unpriced(in_dir, out_dir) if out_dir else None
    if up is not None:
        rows.insert(2, {"k": "unpriced", "t": "FanDuel players the site does not price",
                        "v": (f"{len(up)} with yards or catch props" + _po_txt(up, out_dir) + ": " + unpriced_txt(up)) if up else "none: every player with yards or catch props is priced",
                        "d": "FanDuel posts props for them that the site does not price: no projection (a new role), a name the model does not know, or a sheet lookup that misses him; markets after the team are the only ones missing; touchdown-only props left out",
                        "lv": "warn" if up else "ok"})
    lk = lookup_misses(in_dir)
    if lk is not None:
        rows.insert(3, {"k": "lookup", "t": "Leg Board lookups",
                        "v": (f"{len(lk)} NOT FOUND that the projection tabs have: " + ", ".join(lk[:6]) + (f" and {len(lk) - 6} more" if len(lk) > 6 else "")) if lk else "none: it finds every player the projection tabs have",
                        "d": "NOT FOUND for a player with a projection is a sheet formula that misses him (12/4: the QB lookups stopped at row 60)",
                        "lv": "warn" if lk else "ok"})
    co = cut_off(in_dir, clone)
    if co is not None:
        rows.insert(4, {"k": "cut", "t": "Sheet copy ranges",
                        "v": ("; ".join(f"{f.replace('.json', '')} fills all {n:,} rows of its range" for f, n in co[:4]) + (f" and {len(co) - 4} more" if len(co) > 4 else "")) if co else "none: every tab ends inside its range",
                        "d": "the mirror copies each tab through a fixed range; rows past its end never reach the site",
                        "lv": "warn" if co else "ok"})
    lim = sheet_limits(in_dir)
    if lim:
        near = [x for x in lim if x["lv"] != "ok"]
        rows.insert(5, {"k": "limits", "t": "Sheet row limits",
                        "v": ("; ".join(limit_txt(x, True) for x in near[:3]) + (f" and {len(near) - 3} more" if len(near) > 3 else "")) if near else limits_ok_txt(lim),
                        "d": "logs that grow every week, against the rows the sheet holds or reads; before one runs out, add rows to the tab or open up the formula that reads it",
                        "lv": max((x["lv"] for x in lim), key=("ok", "warn", "bad").index)})
    cr = credits(clone)
    if cr:
        rows.insert(3, {"k": "credits", "t": "Odds API credits", "a": cr["at"], "lv": cr["lv"],
                        "v": f"{cr['left']:,} left on the account · the NFL pulls need about {cr['need']:,} for the {cr['days']} days to the month's end · soccer has used {cr['soccer']:,} of its {SOCCER_CAP:,}",
                        "d": "the odds service the sheet's FanDuel pulls and the soccer price job share (20,000 a month); the count is read from the soccer job's last answer"})
    at, n = newest(_tab(in_dir, "gamelines.json"), "Pulled at (CT)")
    rows.append({"k": "lines", "t": "FanDuel game lines", "d": "pulled every 6 hours", "a": _z(at), "g": [7 * HOUR, 13 * HOUR]} if at else
                {"k": "lines", "t": "FanDuel game lines", "d": "pulled every 6 hours", "v": "no time on its rows", "lv": "warn"})
    at, n = newest(_tab(in_dir, "market.json"), "Updated")
    if at:
        rows.append({"k": "trade", "t": "Trade values (FantasyCalc)", "d": "for the trade calculator, daily at 5 AM Central", "a": _z(at), "g": DAILY})
    try:
        av = json.load(open(os.path.join(in_dir, "AVAIL_AUTO.json"), encoding="utf-8"))
        ran = _iso(av.get("ran")); lv, what = _avail_status(av.get("status")); lag = _lag(ran, started)
        g = _grade(lag, 90, 6 * HOUR)
        rows.append({"k": "avail", "t": "Who is in and out", "v": what, "a": _z(ran), "l": lag,
                     "d": "the availability tab checked against ESPN's injury report with every sheet copy",
                     "lv": max((lv, g or "ok"), key=("ok", "warn", "bad").index)})
    except Exception:
        pass
    news = _git_json(clone, feeds_ref, "news.json") if clone else None
    t = _iso((news or {}).get("mirrored"))
    if t:
        lag = _lag(t, started)
        rows.append({"k": "espn", "t": "Injuries, news, depth charts and weather", "d": "ESPN and the forecast, copied every 10 minutes",
                     "a": _z(t), "l": lag, "lv": _grade(lag, HOUR, 4 * HOUR) or "ok"})
    for d, name in SPORTS:
        b = _board(site, clone, d)
        if not b:
            continue
        t = _iso(b.get("built")); lag = _lag(t, started); thru = _day(b.get("data_through"))
        rows.append({"k": d, "t": name + " board", "a": _z(t), "l": lag, "lv": _grade(lag, 3 * HOUR, 12 * HOUR) or "warn",
                     "d": ("results through " + thru + " · " if thru else "") + "the sports job rebuilds it every 15 minutes" +
                          (" (every 100 when no kickoff is near)" if d == "epl" else "")})
    gl = _tab(in_dir, "gamelog.json")
    if gl and gl[0][:1] == ["Week"]:
        wk = [int(float(r[0])) for r in gl[1:] if r and re.fullmatch(r"\d+(\.0)?", str(r[0]).strip())]
        if wk:
            data["gamelog_through"] = max(wk)
    q = nfl_quiet(in_dir, started)
    if q is not None:
        quiet(rows, q)
    return rows, data


# 12/5 (brief #19, "an out-of-season rule for the NFL pulls"): from the Super Bowl to the opener the sheet's FanDuel pulls have no game to
# price, so their tabs stop moving and every NFL odds row on /status/ would turn red for seven months. With no NFL game kicking off in
# the next 8 days and none played in the last 36 hours, those rows say why instead ("No NFL game until Thu 9/9"), without an age check.
NFL_ODDS_ROWS = ("props", "ftd", "unders", "books", "gamelines", "lines", "board", "unpriced")
def nfl_quiet(in_dir, now, ahead_days=8, back_hours=36):
    """None while the NFL is on; otherwise the next kickoff (an aware datetime) or False when the schedule has none"""
    import csv
    now = now or dt.datetime.now(dt.timezone.utc)
    if isinstance(now, str): now = _iso(now)
    try: rows = list(csv.DictReader(open(os.path.join(in_dir, "games.csv"), encoding="utf-8")))
    except Exception: return None
    et = ZoneInfo("America/New_York"); ko = []
    for r in rows:
        try:
            d = dt.datetime.strptime((r.get("gameday") or "") + " " + ((r.get("gametime") or "").strip() or "13:00"), "%Y-%m-%d %H:%M").replace(tzinfo=et)
        except ValueError:
            continue
        ko.append(d.astimezone(dt.timezone.utc))
    if not ko: return None
    if any(now - dt.timedelta(hours=back_hours) <= k <= now + dt.timedelta(days=ahead_days) for k in ko): return None
    nxt = [k for k in ko if k > now]
    return min(nxt) if nxt else False


def quiet(rows, nxt):
    for r in rows:
        if r.get("k") not in NFL_ODDS_ROWS: continue
        for k in ("g", "m", "n", "a", "l"): r.pop(k, None)
        r["lv"] = "ok"
        r["v"] = ("No NFL game until " + nxt.astimezone(CT).strftime("%a %-m/%-d")) if nxt else "No NFL game on the schedule yet"
        r["d"] = "off season: the sheet's FanDuel pulls have nothing to price until then"


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    clone = sys.argv[1] if len(sys.argv) > 1 else None
    rows, data = collect(os.path.join(here, "in"), os.path.join(here, "site"), clone, dt.datetime.now(dt.timezone.utc))
    for r in rows:
        print(json.dumps(r))
    print(json.dumps(data))
