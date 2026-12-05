#!/usr/bin/env python3
"""reprice.py - the rebuild's script chain with no Claude session (owner 11/10: "Hourly auto-reprice with no Claude session, which
also ends blocked manual rebuilds").

Between rebuild sessions the site's prices stood still (Tuesday 3:56 PM to Thursday 3:40 PM) while the sheet mirror refreshed every
30 minutes.  This runs every generator the RUNBOOK lists, in the RUNBOOK's order, on the newest mirror, and stops short of the three
things only a session does: it never writes to the Google Sheet (no archive rows, no availability rows, no snap-trend refresh), it
never writes a Sweep says line (it re-uses the lines the last session published at /b/voice.json), and it never runs the Tuesday
grading.  Everything else - weather, the context desk's flags, boards, builder, every page - is rebuilt from the same code.

  python3 reprice.py --mirror <sheet-mirror clone>/in --clone <site clone on main> [--publish all|changed|none] [options]

  --publish none      build ./site and check it, touch nothing in the clone (default)
  --publish all       copy the whole build into the clone (what RUNBOOK Step 6c does by hand)
  --publish changed   the scheduled mode: the same copy, but only when at least --min-moves (default 3) player props or MAIN game
                      lines carry a new FanDuel price, appeared or left since the build the clone is serving (alternate spread /
                      total rungs do not count: one tick of a main line re-prices hundreds of them); otherwise the clone is left alone
  --max-age N         refuse a mirror older than N minutes (default 180: the mirror job itself is sometimes an hour late; 0 = any age)
  --allow-week-change build even when the mirror's week is not the week the clone is serving (a session rolls the week, not this)
  --keep-in           do not copy the mirror into in/ (use in/ as it is)
  --skip-desk         skip weather / owner notes / the context desk (flags come from whatever in/ctx_*.json already holds)

Exit codes: 0 built (and copied, if asked) - 2 mirror too old - 3 week differs - 4 a required step failed - 5 a check on the built
site failed - 6 a flag step failed, so the build is not copied.  The caller commits and pushes the clone; this script never runs git
except `git fetch origin feeds` inside the generators that need the feeds branch.  It prints one JSON summary line last.
"""
import argparse, datetime, glob, html, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out"); SITE = os.path.join(HERE, "site")

# (label, script + args, level).  hard = the build stops.  flag = the build finishes but is not copied (the page flags would be wrong).
# soft = noted; that page keeps whatever the clone already serves.
DESK = [
    ("weather feed", "weather_feed.py {clone} {W}", "flag"),
    ("owner notes", "risk_notes.py {clone}/data/risk-notes.json {W}", "soft"),
    ("news desk", "news_desk.py {W}", "flag"),
    ("depth charts", "depth_check.py {W}", "flag"),
    ("defensive injuries", "def_inj.py {W}", "flag"),
    ("stakes", "stakes.py {W}", "soft"),
    ("role rising", "role_rising.py {W}", "flag"),
    ("consensus", "consensus.py {W}", "flag"),
    ("availability reach", "avail_check.py", "soft"),
    ("snap trends", "build_snaps.py", "soft"),
    ("strength of schedule", "build_sos.py", "soft"),
    ("defense ranks check", "rank_check.py", "soft"),   # 12/5: the sheet's rank tab recomputed from the game log it reads (it had stopped at row 3000)
]
BUILD = [
    # 12/3 (owner 1:44 AM: "Cool do that"): a frozen leg on a player who played and recorded nothing is graded at zero, in the build's own
    # copies of the graded tabs, before any step reads them (zerostat.py; needs the snap counts the desk's "snap trends" step fetched)
    ("zero-stat grades", "zerostat.py", "soft"),
    ("first TD", "build_firsttd.py", "hard"),
    ("VOICE", "", "hard"),
    ("boards", "build_boards.py", "hard"),
    ("calls", "build_calls.py", "soft"),
    ("red-zone TD model", "rztd.py {W}", "soft"),
    ("trenches and tendencies", "scheme.py {W}", "soft"),   # owner 12/2: pass rush, boxes, play-calling tendencies and who is on the field, for the game previews (out/scheme.json)
    ("builder", "build_builder.py", "hard"),
    ("sweeper101 picks", "bot_make.py", "soft"),   # 12/4: the AI account's own card (out/data/bot-picks.json; queued by bot_post.py)
    ("players (first pass: lets the team, dossier and home pages link them)", "build_players.py", "soft"),
    ("live", "build_live.py", "hard"),
    ("trend check", "build_trends.py", "soft"),   # owner 11/27 10:34 PM: /trends/ - before Today, which shows its one-line door
    ("today", "build_today.py {clone}", "hard"),
    ("teasers", "build_teasers.py", "soft"),
    ("survivor", "build_survivor.py", "soft"),
    ("sweep my slip", "build_slipcheck.py", "soft"),
    ("pairs", "build_pairs.py", "soft"),
    ("boost finder", "build_boost.py", "soft"),
    ("hunches", "hunches.py {clone} {W}", "soft"),
    ("line shop", "build_shop.py", "soft"),
    ("beat the model", "build_beat.py", "soft"),
    ("missed by one", "badbeats.py {Wprev}", "soft"),
    ("mismatch board", "build_mismatch.py", "soft"),   # owner 11/30 9:11 AM: /mismatches/ - the overs that beat the price, the hyped matchups, the fades
    ("fantasy", "build_team.py", "soft"),
    ("dfs", "build_dfs.py", "soft"),
    ("my data", "build_mydata.py {clone}", "soft"),
    ("trade", "build_trade.py", "soft"),
    ("dossier", "build_dossier.py", "soft"),
    ("teams", "build_teams.py", "soft"),
    ("targets", "build_targets.py", "soft"),
    ("today (with targets)", "build_today.py {clone}", "hard"),
    ("players", "build_players.py", "soft"),
    ("player sheets", "psheet.py", "soft"),   # owner 11/27 10:34 PM: a tap on a name on a leg card opens his lines in place (/player/<slug>/sheet.json)
    ("usage", "build_usage.py", "soft"),
    ("game scripts", "build_scripts.py", "soft"),
    ("playoff schedule", "build_playoffs.py", "soft"),   # 12/4: /playoffs/ - the strength-of-schedule factors over Weeks 14-18 (brief #11)
    ("watchlist", "build_watch.py", "soft"),   # 12/4: /watch/ - a static page; the browser reads the builder data and bs_favp   # 12/3: /scripts/ - after the builder (reads out/builder_data.json) and players (slugs)
    ("stock market", "build_stocks.py", "soft"),   # owner 11/22: /stocks/ - after the players step (it links the player pages)
    ("guide", "build_guide.py", "soft"),
    ("legal", "build_legal.py", "soft"),
    ("shadow slips", "shadow_slips.py", "soft"),
    ("promos", "build_promo.py {clone}/promo-slips", "hard"),
    ("today (with promos)", "build_today.py {clone}", "hard"),   # 11/12: the Sweep hero reads out/promos.json, which the step above writes - without this pass a new Sweep never reached the home page
    ("cfb boards (preview)", "build_cfb.py {clone}", "soft"),    # owner 11/23 1:10 AM: college football postseason game lines
    ("epl boards (preview)", "build_epl.py {clone}", "soft"),    # owner 11/22 9:32 PM; before the NBA steps, whose sport switch links to it
    ("soccer leagues (preview)", "build_soccer.py {clone}", "soft"),   # owner 11/23 1:10 AM: Bundesliga, La Liga, Serie A, MLS - one page a league
    ("nba stocks (preview)", "build_nba_stocks.py {clone}", "soft"),
    ("nba boards (preview)", "build_nba.py {clone}", "soft"),   # owner 11/22: /nba/, from the board the feeds-sports job writes; no board, no page
    ("sport pages (preview)", "build_sport_pages.py {clone}", "soft"),   # owner 12/1: every NFL page in each sport's version, from the boards the steps above left in out/
    # 12/2: the log of model versions (read back from the published site, a line added the day the model's numbers change), then the
    # season page, which lists it. The season page was built by hand on Tuesdays until now; built here it is the same page from the
    # same tabs (checked against the published copy 12/2: only the build stamp and a pending promo differed), and it no longer goes
    # stale between Tuesdays. Both soft: a failure leaves /season/ as the site has it.
    ("model version log", "model_version.py {clone}", "soft"),
    ("season page", "build_season.py", "soft"),
    ("site", "build_site.py betsweep.co {clone}/posts", "hard"),
    # 12/2 (page speed): the builder's first screen, drawn once here by the page's own script and written into the page as plain HTML,
    # so a slow phone shows the best legs and the games at 1.3 s instead of 4.7 s. Needs the build's Chromium; without it, or if the
    # page does not draw, the page is left as it was (first_screen.py says "skipped" and why).
    ("builder first screen", "first_screen.py", "soft"),
]

# What the clone keeps no matter what the build holds (RUNBOOK 6c): the owner's uploads and the workflows.
# 12/2: lab/ is no longer on this list. Its one page, the Game Desk concept, was a hand-made file the build never touched (and a
# script the copy then ran inside the clone). The build makes it now (desk.py, written by build_site.py), so it is copied like any
# other folder; a build that could not make it leaves no lab/ in ./site, and the clone's copy then stays as it is.
PROTECTED = {".git", ".github", ".gitignore", "posts", "promo-slips", "CNAME"}
# Folders that are added to, never emptied first: old short links keep working, the workflows' own files in data/ stay, older receipts
# stay, the app-store wrapper project in app/ stays. s/ (the shared, content-hashed stylesheets and script) is added to as well and
# then pruned of files no page links any more: on 11/10 a rebuild that did not rebuild /season/ or the Week 9 receipt emptied s/, the
# template stylesheet had a new name, and those two pages lost their layout for five hours.
MERGE = {"b", "data", "receipts", "app", "season", "s"}


def log(*a): print(*a, flush=True)


# 12/2 (the brief's operations section: "one place to see whether the machine is healthy"): what this run did, as a small file the
# /status/ page reads - when it ran, how old the sheet copy was, each step's result and seconds, what the checks said, how far the
# football data reaches. Names, times and counts only: no log lines, no addresses, nothing from the environment. It is written into
# the built site's data/ folder, so it goes live with the pages it describes and the page always describes the build being served.
STEPS = []

def write_pulse(clone, S, why, publish, min_moves):
    """12/4 (roadmap #20, "a pulse for rebuilds that ran and left the site alone"): a scheduled rebuild publishes only when 3+ props or
    main lines moved, so on a quiet afternoon the newest build on /status/ can be hours old with nothing wrong - and nothing showed the
    hourly run had happened. Every run the job will publish (exit 0, not --publish none) leaves data/pulse.json in the clone: when it
    ran and what it did. The job commits it even when nothing else changed; the crawl and the gate step aside for a run whose only
    change is this file (tests/site_crawl.py, tests/gate.py only_pulse). /status/ shows it as "Rebuild checked ... ago"."""
    try:
        P = {"v": 1, "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "started": S.get("started"), "publish": publish,
             "week": S.get("week"), "result": why, "moved": S.get("main_moves"), "bar": min_moves, "copied": S.get("copied", 0),
             "previews": S.get("previews_changed") or [], "gen": None}
        g = subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10)
        if g.returncode == 0 and re.fullmatch(r"[0-9a-f]{6,12}", g.stdout.strip()): P["gen"] = g.stdout.strip()
        os.makedirs(os.path.join(clone, "data"), exist_ok=True)
        json.dump(P, open(os.path.join(clone, "data", "pulse.json"), "w"), separators=(",", ":")); log("[pulse] data/pulse.json: " + why[:120])
        return P
    except Exception as e: log("[pulse] not written: " + str(e)[:160])

def write_status(S, W, new, clone=None):
    try:
        st = {"v": 1, "started": S.get("started"), "finished": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "week": W, "built": (new or {}).get("built"),
              "mirror": S.get("mirror"), "mirror_age_min": S.get("mirror_age_min"), "legs": S.get("legs"), "games": len((new or {}).get("games") or []),
              "steps": STEPS, "failed": S.get("failed") or {}, "warnings": S.get("warnings", 0), "checks": "ok" if S.get("checks") == "ok" else "failed", "data": {}}
        try:
            sc = json.load(open(os.path.join(OUT, "scheme.json"))); th = [v for v in ((sc.get("charted") or {}).get("through") or {}).values() if v]
            st["data"] = {"charting_through": min(th) if th else None, "plays_through": sc.get("pbp_through"), "snaps_through": sc.get("snaps_through"), "teams": sc.get("n")}
        except Exception: pass
        # 12/3: how fresh each source was (freshness.py): the sheet's FanDuel tabs graded on the reader's clock, the jobs beside the
        # build graded on how far behind they were when it started, the Leg Board against FanDuel's newest pull, the game log's week
        try:
            import freshness
            st["fresh"], more = freshness.collect(IN, SITE, clone, S.get("started"), out_dir=OUT); st["data"].update(more)
        except Exception as e: log("[status] freshness not read: " + str(e)[:160])
        try:
            g = subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10)
            if g.returncode == 0 and re.fullmatch(r"[0-9a-f]{6,12}", g.stdout.strip()): st["gen"] = g.stdout.strip()
        except Exception: pass
        os.makedirs(os.path.join(SITE, "data"), exist_ok=True); json.dump(st, open(os.path.join(SITE, "data", "build-status.json"), "w"), separators=(",", ":"))
        log(f"[status] data/build-status.json: {len(STEPS)} steps, {sum(1 for x in STEPS if not x['ok'])} failed")
    except Exception as e:
        log("[status] not written: " + str(e)[:160])


def vals(name):
    d = json.load(open(os.path.join(IN, name))); return d.get("values", d) if isinstance(d, dict) else d


def week_of_inputs():
    return int(float(next(r[1] for r in vals("settings.json") if r and str(r[0]).strip().lower() == "projection week")))


def board_shrank(bd, live, W, now_ms=None):
    """The "did the board shrink?" publish check, comparing like with like (owner 11/16: "Can we start a rebuild to get everything going
    today"). Legs leave the board as games kick off, so by Sunday night a healthy board is a fraction of Sunday morning's (792 legs against
    3,912 live on 11/15) and the old whole-board comparison blocked every late-week publish since it was added on 11/10.
      same week  -> count only the legs of games that have NOT kicked off yet, in the new build and on the live site; under 60% = blocked.
                    A broken pull (a game still to be played losing its props) still fails; finished games no longer count.
      new week   -> the new board is not compared with last week's; it needs 200 legs (the same floor as a first publish).
    Returns the reason as text, or None when the board is fine."""
    import time as _t
    now = now_ms if now_ms is not None else _t.time() * 1000
    new_legs = bd.get("legs") or []; live_legs = (live or {}).get("legs") or []
    if not live_legs or int((live or {}).get("week") or 0) != int(W):
        return f"only {len(new_legs)} legs priced" if len(new_legs) < 200 else None
    ko = {g.get("gid"): g.get("ko") for g in ((live or {}).get("games") or [])}; ko.update({g.get("gid"): g.get("ko") for g in (bd.get("games") or []) if g.get("ko")})
    still = lambda l: float(ko.get(l.get("g")) or 0) > now
    n_new = sum(1 for l in new_legs if still(l)); n_live = sum(1 for l in live_legs if still(l))
    if n_live and n_new < 0.6 * n_live: return f"the board shrank: {n_new} legs against {n_live} live in games still to be played"
    return None

def live_data(clone):
    """The builder data the clone is serving: {"week", "built", "legs": {key: (odds, status)}}, or None."""
    # 11/17: the file build/index.html LINKS. Since 11/15 the folder also keeps the previous build's data file (a page cached for a
    # few minutes still names it), and "the last one by name" was that older file as often as not. On the first morning after a week
    # roll it was last week's: this function said the site served Week 10, the mirror said 11, and every scheduled rebuild would have
    # stopped with "rolling the week is a session's job" until a session happened to publish again.
    bdir = os.path.join(clone, "build"); f = None
    try:
        ref = re.search(r"data-[0-9a-f]{8,}\.js", open(os.path.join(bdir, "index.html"), encoding="utf-8", errors="ignore").read())
        if ref and os.path.exists(os.path.join(bdir, ref.group(0))): f = os.path.join(bdir, ref.group(0))
    except Exception: pass
    if not f:
        fs = sorted(glob.glob(os.path.join(bdir, "data-*.js")), key=os.path.getmtime)
        if not fs: return None
        f = fs[-1]
    s = open(f, encoding="utf-8").read(); m = re.search(r"window\.__BS\s*=\s*", s)
    if not m: return None
    return json.JSONDecoder().raw_decode(s, m.end())[0]


def leg_prices(bd):
    out = {}
    for l in (bd or {}).get("legs") or []:
        out[f'{l.get("g")}|{l.get("pl")}|{l.get("m")}|{l.get("ln")}'] = (l.get("o"), bool(l.get("gl") and l.get("alt")))
    return out


def ensure_voice(clone, W):
    """out/voice.json for week W: keep a session's own file, else the copy the last build published, else the lines on the home page."""
    p = os.path.join(OUT, "voice.json")
    # 11/17: a session that rewrites lines between scheduled rebuilds (the WR-CB chart arriving on a Tuesday) commits them to the bundle
    # as voice/voice-w<W>.json. It wins over out/ and over the published copy only when its "built" stamp is the newest of the three,
    # so a later rebuild session's own lines still replace it.
    def _load(path):
        try:
            v = json.load(open(path))
            return v if int(v.get("week") or 0) == W and v.get("games") else None
        except Exception: return None
    mine, pub, bun = _load(p), _load(os.path.join(clone, "b", "voice.json")), _load(os.path.join(HERE, "voice", f"voice-w{W}.json"))
    stamp = lambda v: str((v or {}).get("built") or "")
    if bun and stamp(bun) > max(stamp(mine), stamp(pub)):
        json.dump(bun, open(p, "w"), ensure_ascii=False); return f"the bundle's voice/voice-w{W}.json ({len(bun['games'])} game lines, written {bun.get('built')})"
    if mine: return f"out/voice.json as it is ({len(mine['games'])} game lines)"
    if pub:
        json.dump(pub, open(p, "w"), ensure_ascii=False); return f"the published /b/voice.json ({len(pub['games'])} game lines, written {pub.get('built')})"
    # last resort: read the lines back off the home page the clone serves (same week only)
    try:
        bd = live_data(clone); page = open(os.path.join(clone, "index.html"), encoding="utf-8").read()
        if not bd or int(bd.get("week") or 0) != W: raise ValueError("the clone serves another week")
        games, picks = {}, {}
        for card in re.split(r'(?=<article class="tdgame")', page)[1:]:
            g = re.search(r'data-gid="([^"]+)"', card); s = re.search(r'<p class="sweepsays"><i>Sweep says</i>(.*?)</p>', card, re.S)
            if g and s: games[g.group(1)] = html.unescape(re.sub(r"<[^>]+>", "", s.group(1))).strip()
        if not games: raise ValueError("no Sweep says lines on the home page")
        json.dump({"week": W, "built": "read back from the home page", "games": games, "picks": picks}, open(p, "w"), ensure_ascii=False)
        return f"read back from the home page ({len(games)} game lines; picks and leans are not recoverable this way)"
    except Exception as e:
        if os.path.exists(p): os.remove(p)
        return f"NONE ({e}) - the cards carry no Sweep says line until a session writes one"


def run(label, cmd, level, env):
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable] + cmd.split(), cwd=HERE, capture_output=True, text=True, timeout=900, env=env)
        ok = r.returncode == 0; lines = [x for x in (r.stdout or "").strip().splitlines() if x.strip()]
        tail = lines[-1] if lines else ""; err = (r.stderr or "").strip().splitlines()[-3:]
    except subprocess.TimeoutExpired:
        ok, tail, err, lines = False, "timed out after 15 minutes", [], []
    log(f"[{'ok' if ok else 'FAILED'} {time.time() - t0:5.1f}s] {label}: {tail[:300]}")
    warn = [x for x in lines if x.lstrip().upper().startswith(("WARNING", "WARN:", "PICK REFUSED", "IGNORED BY THE SHEET"))]
    for x in warn[:6]: log("        " + x[:300])
    if not ok:
        for x in err: log("        ! " + x[:300])
    return ok, tail, warn


def check_site(W, live):
    """Cheap, browser-free checks on ./site before anything is copied.  Returns a list of problems (empty = good)."""
    bad = []
    def need(path, min_kb):
        p = os.path.join(SITE, path)
        if not os.path.exists(p): bad.append(f"{path} is missing")
        elif os.path.getsize(p) < min_kb * 1024: bad.append(f"{path} is only {os.path.getsize(p) // 1024} KB")
    for path, kb in (("index.html", 60), ("boards/index.html", 300), ("build/index.html", 100), ("live/index.html", 100),
                     ("sw.js", 1), ("manifest.webmanifest", 0), ("404.html", 1), ("s", 0), ("b/index.html", 1)):
        need(path, kb)
    try: bd = json.load(open(os.path.join(OUT, "builder_data.json")))
    except Exception as e: return bad + [f"out/builder_data.json unreadable: {e}"]
    if int(bd.get("week") or 0) != W: bad.append(f"builder data is week {bd.get('week')}, inputs are week {W}")
    n_new, n_live = len(bd.get("legs") or []), len((live or {}).get("legs") or [])
    _sh = board_shrank(bd, live, W)
    if _sh: bad.append(_sh)
    g_new, g_live = len(bd.get("games") or []), len((live or {}).get("games") or [])
    if g_live and g_new < g_live - 1 and int((live or {}).get("week") or 0) == W: bad.append(f"games fell from {g_live} to {g_new}")
    try:
        b = open(os.path.join(SITE, "boards", "index.html"), encoding="utf-8").read()
        if f"Week {W}" not in b: bad.append(f"boards page does not say Week {W}")
        for path in ("index.html",):
            t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<[^>]+>", " ", open(os.path.join(SITE, path), encoding="utf-8").read(), flags=re.S)
            for w in ("undefined", "NaN%", "Traceback"):
                if re.search(r"\b" + re.escape(w), t): bad.append(f"{path} shows '{w}' in its text")
    except Exception as e: bad.append(f"could not read a built page: {e}")
    return bad


PREVIEWS = ("nba", "epl", "cfb", "bundesliga", "laliga", "seriea", "mls")     # the other sports' preview pages: each lives in its own folder with a sig.json beside it


def preview_changed(clone, name):
    """A preview page (the NBA's since 11/22, the Premier League's after it): True when this build's page is not the one the live
    site holds - out/<name>_sig.json against <clone>/<name>/sig.json. What is in a signature is each builder's business
    (build_nba.signature, build_epl.signature): what a visitor would notice changing. No such page in this build: False."""
    try: new = json.load(open(os.path.join(OUT, f"{name}_sig.json")))
    except Exception: return False
    if not os.path.exists(os.path.join(SITE, name, "index.html")): return False
    try: old = json.load(open(os.path.join(clone, name, "sig.json")))
    except Exception: old = {}
    return new.get("sig") != old.get("sig")


def nba_changed(clone): return preview_changed(clone, "nba")


def replace_folder(src, dst):
    """dst becomes a copy of src, except that the data-<hash>.js files the OUTGOING pages link stay, one generation back.
    11/15 (owner: Live page blank): a page cached for a few minutes (GitHub Pages, the phone) still names the previous build's hashed
    data file, and with the file gone the page draws nothing. 11/22: the file is looked for beside the page that links it as well as at
    the top of the folder, so a page one folder down (/nba/stocks/) is covered, and the small publish (copy_only) follows the same rule
    - on an NBA night that publish runs every hour. Only what the outgoing pages link is kept, so exactly one generation, never a pile."""
    keep = {}
    if os.path.isdir(dst):
        for hf in glob.glob(os.path.join(dst, "**", "*.html"), recursive=True):
            try: names = set(re.findall(r"data-[0-9a-f]{8,}\.js", open(hf, encoding="utf-8", errors="ignore").read()))
            except Exception: continue
            for f in names:
                for fp in (os.path.join(os.path.dirname(hf), f), os.path.join(dst, f)):
                    if os.path.isfile(fp): keep[os.path.relpath(fp, dst)] = open(fp, "rb").read()
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    back = []
    for rel, b in sorted(keep.items()):
        fp = os.path.join(dst, rel)
        if os.path.isdir(os.path.dirname(fp)) and not os.path.exists(fp):       # a page folder this build dropped gets nothing back
            open(fp, "wb").write(b); back.append(rel)
    return back


def copy_only(clone, names):
    """A small publish: only these folders go out, plus any shared stylesheet or script they link that the clone does not hold yet.
    For the run where too few NFL prices moved to earn a publish but the NBA board changed: the NBA is a daily sport, and a full copy
    every few hours would add megabytes of NFL pages that differ only in their build stamp. Nothing is pruned and nothing else is touched.
    Each folder is replaced as the full publish replaces one (replace_folder): the data file a cached page still names stays one more run."""
    done = []
    for name in names:
        src, dst = os.path.join(SITE, name), os.path.join(clone, name)
        if not os.path.isdir(src) or name in PROTECTED: continue
        replace_folder(src, dst); done.append(name)
        linked = set()
        for hf in glob.glob(os.path.join(src, "**", "*.html"), recursive=True):
            linked.update(re.findall(r"/s/((?:site|app|tpl)-[0-9a-f]{6,}\.(?:css|js))", open(hf, encoding="utf-8", errors="ignore").read()))
        for f in sorted(linked):
            if not os.path.exists(os.path.join(clone, "s", f)) and os.path.exists(os.path.join(SITE, "s", f)):
                os.makedirs(os.path.join(clone, "s"), exist_ok=True); shutil.copy2(os.path.join(SITE, "s", f), os.path.join(clone, "s", f))
    try:   # 12/4: the copied pages name the clone's shared scripts with the clone's stamps (assetver.py)
        import assetver as _AV
        n_av, seen_av = _AV.stamp(clone, done); log(f"asset stamps: {n_av} of {seen_av} pages updated in {', '.join(done) or 'nothing'}")
    except Exception as e: log(f"asset stamps: FAILED ({e})")
    return done


def copy_into_clone(clone):
    """RUNBOOK Step 6c as code.  Every top-level thing the build made replaces the clone's copy, except the MERGE folders (added to)
    and the PROTECTED names (never touched).  A folder the build did not make this run (season/, an older receipt) stays as it is."""
    done = []
    for name in sorted(os.listdir(SITE)):
        if name in PROTECTED: continue
        src, dst = os.path.join(SITE, name), os.path.join(clone, name)
        if os.path.isdir(src):
            if name == "app":
                os.makedirs(dst, exist_ok=True)
                for f in glob.glob(os.path.join(src, "*.png")): shutil.copy2(f, dst)
            elif name in MERGE: shutil.copytree(src, dst, dirs_exist_ok=True)
            else: replace_folder(src, dst)
        else: shutil.copy2(src, dst)
        done.append(name)
    if "promo" not in done and os.path.isdir(os.path.join(clone, "promo")): shutil.rmtree(os.path.join(clone, "promo"))   # last week's posters
    # prune s/: a hashed stylesheet or script stays only while some page in the clone still links it
    sdir = os.path.join(clone, "s")
    if os.path.isdir(sdir):
        hashed = {f for f in os.listdir(sdir) if re.fullmatch(r"(site|app|tpl)-[0-9a-f]{6,}\.(css|js)", f)}; used = set()
        for d, dirs, fs in os.walk(clone):
            dirs[:] = [x for x in dirs if x not in (".git", "node_modules")]
            for f in fs:
                if f.endswith(".html"):
                    try: used.update(re.findall(r"/s/((?:site|app|tpl)-[0-9a-f]{6,}\.(?:css|js))", open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()))
                    except Exception: pass
        gone = sorted(hashed - used)
        for f in gone: os.remove(os.path.join(sdir, f))
        log(f"s/: {len(hashed) - len(gone)} hashed files in use" + (f", pruned {', '.join(gone)}" if gone else ""))
        # 11/14: the Saturday boards session replaced s/ wholesale and dropped the stylesheet /receipts/week9/ and /season/ still link; the
        # gate then held every publish. A linked file that is missing is put back from the clone's own git history when it was ever there.
        for f in sorted(used - set(os.listdir(sdir))):
            try:
                h = subprocess.run(["git", "-C", clone, "log", "-1", "--format=%H", "--diff-filter=D", "--", f"s/{f}"], capture_output=True, text=True).stdout.strip()
                if not h: continue
                b = subprocess.run(["git", "-C", clone, "show", f"{h}^:s/{f}"], capture_output=True).stdout
                if b: open(os.path.join(sdir, f), "wb").write(b); log(f"s/: restored {f} from history (still linked)")
            except Exception as e: log(f"s/: could not restore {f}: {e}")
    # 12/4 (caching audit): /account.js, /risk.js, the player page's script and stylesheet, /teams/teams.js and /import.js have no hash in
    # their names; every page in the clone - this build's and the older receipts - gets each one's content hash on the reference
    # (assetver.py), so a changed file is never served from a browser's or the service worker's cache under a new page.
    try:
        import assetver as _AV
        n_av, seen_av = _AV.stamp(clone); log(f"asset stamps: {n_av} of {seen_av} pages updated")
    except Exception as e: log(f"asset stamps: FAILED ({e}) - pages keep their old references")
    return done


def fresh_base(clone, env=None):
    """12/2: a run that waited behind another starts from the commit main had when it was ASKED for (actions/checkout takes the
    event's commit), not from what main is when it runs. When the run before it published the same folders, the two collide at the
    push and nothing goes out: run 46966040221 was asked for at 20:40:59Z behind a run that published at 20:42:54Z, built and passed
    its checks, and then could not apply its commit over nba/ and seriea/. With soccer line-ups now asking for rebuilds beside the NBA
    night's hourly ones, two runs in a row are ordinary. So, on the job's runner only, a clean checkout is brought to origin/main
    before anything is read from it. -> a line for the log. Never raises; never touches a checkout that has changes in it, and never
    one outside the job (a session's clone can hold work that is not committed)."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") != "true": return "not on the job's runner: the clone is used as it is"
    try:
        run = lambda *a: subprocess.run(["git", "-C", clone, *a], capture_output=True, text=True, timeout=120)
        if run("rev-parse", "--is-inside-work-tree").stdout.strip() != "true": return "the clone is not a checkout: used as it is"
        if run("status", "--porcelain").stdout.strip(): return "the clone has changes in it: used as it is"
        before = run("rev-parse", "HEAD").stdout.strip()
        if run("fetch", "-q", "--depth", "1", "origin", "main").returncode != 0: return "main could not be fetched: the clone is used as it is"
        after = run("rev-parse", "FETCH_HEAD").stdout.strip()
        if not after or after == before: return "the clone is main as it stands"
        if run("reset", "-q", "--hard", "FETCH_HEAD").returncode != 0: return "the clone could not be moved to main: used as it is"
        return f"main moved while this run waited ({before[:9]} -> {after[:9]}): the clone was brought up to it"
    except Exception as e:
        return f"main not checked ({type(e).__name__}): the clone is used as it is"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--mirror"); ap.add_argument("--clone", required=True); ap.add_argument("--publish", choices=("none", "all", "changed"), default="none")
    ap.add_argument("--max-age", type=int, default=180); ap.add_argument("--allow-week-change", action="store_true")
    ap.add_argument("--keep-in", action="store_true"); ap.add_argument("--skip-desk", action="store_true"); ap.add_argument("--min-moves", type=int, default=3)
    a = ap.parse_args(); clone = os.path.abspath(a.clone); S = {"started": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "publish": a.publish}
    def finish(code, why):
        S["exit"] = code; S["result"] = why; log("REPRICE " + json.dumps(S, separators=(",", ":")))
        if code == 0 and a.publish != "none": write_pulse(clone, S, why, a.publish, a.min_moves)
        sys.exit(code)
    os.makedirs(IN, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    S["base"] = fresh_base(clone); log("[base] " + S["base"])
    if not a.keep_in:
        if not a.mirror: raise SystemExit("--mirror <sheet-mirror clone>/in is required unless --keep-in")
        stamp = json.load(open(os.path.join(a.mirror, "MIRROR.json"))).get("pulled", "")
        age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)).total_seconds() / 60
        S["mirror"] = stamp; S["mirror_age_min"] = round(age)
        if a.max_age and age > a.max_age: finish(2, f"mirror is {age:.0f} minutes old (limit {a.max_age})")
        n = 0
        for f in glob.glob(os.path.join(a.mirror, "*.json")) + glob.glob(os.path.join(a.mirror, "games.csv")):
            shutil.copy2(f, IN); n += 1
        log(f"inputs from sheet-mirror {stamp} ({age:.0f} min old, {n} files)")
    W = week_of_inputs(); S["week"] = W
    live = live_data(clone); S["live_week"] = (live or {}).get("week"); S["live_built"] = (live or {}).get("built")
    if live and int(live.get("week") or 0) != W and not a.allow_week_change:
        finish(3, f"the mirror is week {W}, the site serves week {live.get('week')}: rolling the week is a session's job")
    env = dict(os.environ); env.setdefault("BS_SITE", clone); env["PYTHONUNBUFFERED"] = "1"
    sub = lambda c: c.format(clone=clone, W=W, Wprev=W - 1)
    failed = {"hard": [], "flag": [], "soft": []}; warns = []
    # 11/16: FanDuel posts Thursday's game early, and on a Monday the price tabs hold next week's game beside this week's projections
    # (weekgate.py). Those rows never reach a page: they are taken out of ./in before any step reads it.
    try:
        import weekgate as _WG
        _wg = _WG.clean(IN, W); S["next_week_rows"] = sum(n for v in _wg.values() for n in v.values())
        log("[weekgate] " + _WG.report(_wg).split(": ", 1)[-1])
    except Exception as e:
        warns.append(f"weekgate did not run ({e}): next week's prices may be on the board"); log("[weekgate] FAILED: " + str(e))
    # 11/17: the team's official injury report outranks the news desk's own "Questionable" (availfix.py). Week 10 ended with five desk
    # rows the final reports had contradicted (Justin Herbert was never on the Chargers' report and wore a Questionable flag on Monday
    # night). in/avail.json is corrected here, before any step reads it; the sheet row itself is a session's to fix (RUNBOOK Step 2a-ii).
    try:
        import availfix as _AF
        _af = _AF.clean(IN, W, log=log); S["avail_fixed"] = sum(1 for c in _af if c.get("to")); S["avail_held"] = sum(1 for c in _af if not c.get("to"))
    except Exception as e:
        warns.append(f"availfix did not run ({e})"); log("[availfix] FAILED: " + str(e))
    # 11/22: a kickoff the schedule file has wrong is taken from FanDuel (kickfix.py). nflverse still had Jaguars @ Giants early and
    # Steelers @ Eagles late on Sunday morning after the two had traded windows; every kickoff, lock, live window and alert time on the
    # site comes from in/games.csv, so the row is corrected here, before any step reads it. The mirror and the sheet are not touched.
    try:
        import kickfix as _KF
        _kf = _KF.clean(IN, W, log=log); S["kick_fixed"] = sum(1 for c in _kf if c.get("now")); S["kick_held"] = sum(1 for c in _kf if not c.get("now"))
        warns += [f"kickoff taken from FanDuel: {c['game']} {c['was']} ET -> {c['now']} ET" for c in _kf if c.get("now")]
        warns += [f"kickoff differs from FanDuel and was NOT changed: {c['game']} ({c.get('why')})" for c in _kf if not c.get("now")]
    except Exception as e:
        warns.append(f"kickfix did not run ({e})"); log("[kickfix] FAILED: " + str(e))
    steps = ([] if a.skip_desk else DESK) + BUILD
    if not a.skip_desk:      # the desk reads the public feeds branch; raw.githubusercontent.com first, this fetch is the fall-back they use
        r = subprocess.run(["git", "-C", clone, "fetch", "-q", "--depth", "1", "origin", "+feeds:refs/remotes/origin/feeds"], capture_output=True, text=True)
        log("[feeds] " + ("fetched origin/feeds" if r.returncode == 0 else "fetch failed: " + (r.stderr or "").strip()[:160]))
    for label, cmd, level in steps:
        if label == "VOICE":
            S["voice"] = ensure_voice(clone, W); log("[voice] " + S["voice"]); continue
        if not os.path.exists(os.path.join(HERE, cmd.split()[0])):
            log(f"[skip] {label}: {cmd.split()[0]} is not in this bundle"); continue
        if label == "site":      # the builder's preview image is rendered by a session (Step 4); keep the one the clone serves
            img = os.path.join(OUT, "img-build")
            if not os.path.exists(os.path.join(img, "preview.png")) and os.path.isdir(os.path.join(clone, "build", "img")):
                shutil.copytree(os.path.join(clone, "build", "img"), img, dirs_exist_ok=True)
        _t0 = time.time(); ok, tail, w = run(label, sub(cmd), level, env); warns += [f"{label}: {x}" for x in w]
        STEPS.append({"l": label.split(" (")[0], "lv": level, "ok": bool(ok), "s": round(time.time() - _t0, 1)})
        if not ok:
            failed[level].append(label)
            if level == "hard": S["failed"] = failed; finish(4, f"required step failed: {label}")
    S["failed"] = {k: v for k, v in failed.items() if v}; S["warnings"] = len(warns)
    bad = check_site(W, live); S["checks"] = bad or "ok"
    for b in bad: log("CHECK FAILED: " + b)
    if bad: finish(5, "the built site failed its checks; nothing copied")
    try: new = json.load(open(os.path.join(OUT, "builder_data.json")))
    except Exception: new = {}
    pn, pl = leg_prices(new), leg_prices(live)
    moved = sum(1 for k, v in pn.items() if k in pl and v[0] != pl[k][0]); added = len(set(pn) - set(pl)); gone = len(set(pl) - set(pn))
    # what matters to a visitor: a player prop or a MAIN game line (moneyline, the posted spread and total). One tick of a main line
    # re-prices its whole alternate ladder - hundreds of legs "move" - and alternates come and go all day; they do not count here.
    main = sum(1 for k, v in pn.items() if not v[1] and (k not in pl or v[0] != pl[k][0])) + sum(1 for k, v in pl.items() if not v[1] and k not in pn)
    S["legs"] = len(pn); S["prices_moved"] = moved; S["legs_added"] = added; S["legs_gone"] = gone; S["main_moves"] = main
    log(f"against the live site: {moved} legs with a new price, {added} new legs, {gone} legs gone ({len(pn)} legs now); {main} of those are player props or main game lines")
    write_status(S, W, new, clone)
    if a.publish == "none": finish(0, "built and checked; nothing copied (--publish none)")
    if failed["flag"]: finish(6, "a flag step failed (" + ", ".join(failed["flag"]) + "); not copied, the live flags stay")
    S["previews_changed"] = [n for n in PREVIEWS if preview_changed(clone, n)]
    S["nba_changed"] = "nba" in S["previews_changed"]
    if a.publish == "changed" and main < a.min_moves:
        if S["previews_changed"]:
            S["copied"] = len(copy_only(clone, S["previews_changed"]))
            finish(0, f"{main} props or main lines moved (the bar is {a.min_moves}); " + " and ".join("/" + n + "/" for n in S["previews_changed"]) + " changed, so only that was copied")
        finish(0, f"{main} props or main lines moved (the bar is {a.min_moves}); the clone is left alone")
    S["copied"] = len(copy_into_clone(clone)); finish(0, "built, checked and copied into the clone")


if __name__ == "__main__":
    main()
