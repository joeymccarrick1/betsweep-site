"""Game-day inactives -> the model sheet, with no Claude session (11/5, owner: "weed out inefficiencies").

The "NFL game-day inactives check" scheduled task read five big tabs through the Sheets connector, ran web searches and wrote
'AUTO - Weekly Availability' + 'AUTO - Game Day Status' three times every Sunday - and on 11/2 it died on a usage limit at 6:38 PM.
Everything it needs is already mirrored: .github/feeds.py writes the official inactive lists ESPN posts ~90 minutes before each
kickoff (branch feeds, inactives.json), and .github/sheets_pull.py mirrors the sheet (branch sheet-mirror). This script joins the two
and writes the same rows the task wrote, by the same rules:
  - CONFIRMED OUT only for a player on ESPN's inactive list for a game inside the feeds window (official, dated today) and known to
    the model (a row in the projection tabs, the leg snapshots or the availability tab). No web searches, no guesses.
  - 'AUTO - Weekly Availability': an existing week-W row gets E = OUT, J, K, L (never downgrades an OUT); a player with no row gets
    one appended (A..M, week as a number). Rows 2-300 only - past 300 it stops and says so.
  - 'AUTO - Game Day Status' (rows from 3): one row per player per run [W, player, team, "CONFIRMED OUT", note, time, source]; a
    player already listed CONFIRMED OUT for this week is not written again.
Needs the service account (secret SHEETS_SA_JSON) shared on the sheet as EDITOR (the mirror only needs Viewer). Until then the
Sheets API answers 403 and this prints the one-line fix and exits 0 - the old scheduled task keeps doing the job.
Runs from .github/workflows/gameday.yml at :08 and :38 during the Sunday windows plus Thursday and Monday nights.
"""
import json, os, re, sys, time, base64, subprocess, http.client, urllib.request, urllib.parse, urllib.error, datetime as dt, unicodedata

SHEET = "1Tmt5vp--RhvErt6ZGm6vIje7hcrf-aFXovpRrUjENI8"
REPO = "https://github.com/joeymccarrick1/betsweep-site.git"
NOW = dt.datetime.now(dt.timezone.utc)
CT = dt.timezone(dt.timedelta(hours=-6))   # November: CST

def token(sa, scope):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time()); b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
    hdr = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    clm = b64(json.dumps({"iss": sa["client_email"], "scope": scope, "aud": sa["token_uri"], "iat": now, "exp": now + 3600}).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = b64(key.sign(hdr + b"." + clm, padding.PKCS1v15(), hashes.SHA256()))
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": (hdr + b"." + clm + b"." + sig).decode()}).encode()
    return _open(urllib.request.Request(sa["token_uri"], data=body))["access_token"]

# 12/22 (owner: "Please work on ALL items" - handoff item 13, "safe retries on Sheet reads"). On Sunday 12/20 at 11:39 AM CT this job
# wrote its rows, then died on the read-back ("TimeoutError: The read operation timed out") and showed as failed with the inactives
# already in the Sheet. Nothing here had a second try. Now:
#   - every read, the token call and the two writes that set FIXED cells (the availability update and the new availability rows, both
#     at row numbers this run worked out) are tried three times on a time-out, a dropped connection or a busy answer (429 / 5xx).
#     Sending either of those writes twice leaves the same cells with the same values.
#   - the Game Day Status rows are ADDED to the end of the tab, so that one is never sent twice blind: when the call fails the tab is
#     read back, rows that did land are dropped, and only the missing ones are sent again. If the tab cannot be read either, the job
#     stops; the next run (30 minutes) skips whatever landed, as it always has.
#   - the read-back at the end only counts rows for the log. When it will not answer, the run says so and still ends green.
BUSY = (429, 500, 502, 503, 504)
class Unsure(Exception): pass          # a call that may or may not have reached the Sheet
def _open(req, tries=3, wait=8, _sleep=time.sleep, _urlopen=None):
    """One request, retried on a time-out, a dropped connection or a busy server. The error names the host, never the URL."""
    host = urllib.parse.urlparse(req.full_url if hasattr(req, "full_url") else req).netloc
    for n in range(tries):
        try: return json.load((_urlopen or urllib.request.urlopen)(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code not in BUSY: raise                              # 403 and the like: the caller has its own words for those
            if n == tries - 1: raise Unsure(f"HTTP {e.code} ({host}, {tries} tries)") from None
        except (OSError, http.client.HTTPException) as e:
            if n == tries - 1: raise Unsure(f"{type(e).__name__} ({host}, {tries} tries)") from None
        _sleep(wait * (n + 1))

def api(tok, method, path, body=None, tries=3, **kw):
    req = urllib.request.Request(f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET}/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    return _open(req, tries=tries, **kw)

def _wk(v):
    try: return int(float(v))
    except Exception: return None
def add_status(tok, rows, W, _api=None, _sleep=time.sleep):
    """Add rows to the end of 'AUTO - Game Day Status' without ever adding one twice. -> how many calls it took."""
    _api = _api or api; rng = urllib.parse.quote("'AUTO - Game Day Status'!A3:G3"); left = list(rows)
    for n in range(3):
        try: _api(tok, "POST", "values/" + rng + ":append?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS", {"values": left}, tries=1); return n + 1
        except Unsure as e:
            if n == 2: raise
            print(f"status rows: no answer ({e}); reading the tab back before sending anything again"); _sleep(8 * (n + 1))
            cur = _api(tok, "GET", "values/" + urllib.parse.quote("'AUTO - Game Day Status'!A1:G2000")).get("values", [])    # raises Unsure when the tab cannot be read: stop
            have = {norm(r[1]) for r in cur[2:] if len(r) > 3 and _wk(r[0]) == W and str(r[3]).strip().upper() == "CONFIRMED OUT"}
            landed = [r for r in left if norm(r[1]) in have]; left = [r for r in left if norm(r[1]) not in have]
            print(f"status rows: {len(landed)} had landed, {len(left)} to send again")
            if not left: return n + 1

def branch_file(branch, path):
    d = f"/tmp/{branch}"
    if not os.path.isdir(d):
        # 11/24 (engine going private): the sheet mirror may live in a private repository (ENGINE_REPO, read with the job secret ENGINE_TOKEN)
        eng, tok = os.environ.get("ENGINE_REPO") or "", os.environ.get("ENGINE_TOKEN") or ""
        src = f"https://x-access-token:{tok}@github.com/{eng}.git" if (eng and tok and branch == "sheet-mirror") else f"https://github.com/{eng}.git" if (eng and branch == "sheet-mirror") else REPO
        if subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", branch, src, d], stderr=subprocess.DEVNULL).returncode:
            raise SystemExit(f"could not clone the {branch} branch")   # never let the command line (it can hold the token) into the log
    with open(os.path.join(d, path)) as f: return json.load(f)

def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[.'’]", "", s).lower(); s = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", s.strip()); return re.sub(r"\s+", " ", s)
ALIAS = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
def team(t): t = str(t or "").upper(); return ALIAS.get(t, t)

def main():
    sa_json = os.environ.get("SHEETS_SA_JSON", "").strip()
    if not sa_json: print("SHEETS_SA_JSON secret not set - nothing to do"); return 0
    sa = json.loads(sa_json)
    ina = branch_file("feeds", "inactives.json")
    games = ina.get("games") or {}
    outs = [(g["ko"], g["teams"], o) for g in games.values() for o in g.get("out") or []]
    if not outs: print("no inactives posted for any game in the window (", ina.get("mirrored"), ")"); return 0
    # who the model knows: projection tabs + availability + leg snapshots (name -> team, pos)
    known = {}
    for f, pos in (("proj_qb.json", "QB"), ("proj_rb.json", "RB"), ("proj_wr.json", "WR"), ("proj_te.json", "TE")):
        try:
            v = branch_file("sheet-mirror", "in/" + f)["values"]; h = {c: i for i, c in enumerate(v[0])}
            for r in v[1:]:
                if r and r[0]: known[norm(r[0])] = {"name": r[0], "team": team(r[1] if len(r) > 1 else ""), "pos": pos}
        except Exception as e: print("mirror read failed", f, e)
    settings = branch_file("sheet-mirror", "in/settings.json")["values"]
    try: W = int(float(settings[1][1]))   # 'AUTO - Settings'!B2 ("Projection Week")
    except Exception: print("could not read the week from the settings mirror"); return 1
    avail = branch_file("sheet-mirror", "in/avail.json")["values"]
    hdr = avail[0]; rows = avail[1:]
    have = {}   # norm name -> (sheet row number, row)
    for i, r in enumerate(rows, start=2):
        if r and str(r[0]).strip() and int(float(r[0])) == W and len(r) > 1: have[norm(r[1])] = (i, r)
    try: gds = branch_file("sheet-mirror", "in/gameday.json")["values"]
    except Exception: gds = []
    already = {norm(r[1]) for r in gds[2:] if len(r) > 3 and str(r[0]).strip() and int(float(r[0])) == W and str(r[3]).strip().upper() == "CONFIRMED OUT"}
    stamp = NOW.astimezone(CT).strftime("%Y-%m-%d %H:%M"); today = NOW.astimezone(CT).strftime("%Y-%m-%d")
    updates, appends, status_rows, skipped = [], [], [], []
    seen = set()
    for ko, teams, o in outs:
        n = norm(o.get("name")); k = known.get(n)
        if not k or n in seen:
            if not k: skipped.append(o.get("name"))
            continue
        # owner 12/13 11:40 AM ("Stop that"): a Browns LB named Justin Jefferson was inactive and the Vikings WR was written OUT and pushed,
        # the same as 12/6. Names are not unique: an Out line whose team is not the model player's team is someone else.
        if team(o.get("team")) and k["team"] and team(o.get("team")) != k["team"]:
            skipped.append(f'{o.get("name")} ({o.get("team")}, not the {k["team"]} player)'); continue
        seen.add(n)
        tm = team(o.get("team")) or k["team"]
        note = f"Inactive - game-day scratch (ESPN inactives, {stamp} CT)"; src = "ESPN game summary (official inactives)"
        if n in have:
            rown, r = have[n]
            if str(r[4] if len(r) > 4 else "").strip().upper() != "OUT":
                updates.append({"range": f"'AUTO - Weekly Availability'!E{rown}", "values": [["OUT"]]})
                updates.append({"range": f"'AUTO - Weekly Availability'!J{rown}:L{rown}", "values": [[note, src, today]]})
        else:
            appends.append([W, k["name"], tm, k["pos"], "OUT", "", "", "", "", note, src, today, ""])
        if n not in already: status_rows.append([W, k["name"], tm, "CONFIRMED OUT", note, stamp, src])
    print(f"week {W}: {len(outs)} official outs in the window, {len(seen)} model players; updates {len(updates) // 2}, new rows {len(appends)}, status rows {len(status_rows)}; not model players: {len(skipped)}")
    if not (updates or appends or status_rows): return 0
    try: tok = token(sa, "https://www.googleapis.com/auth/spreadsheets")
    except Exception as e: print(f"::error title=Game-day inactives stopped::Google did not give a sign-in token ({type(e).__name__}: {str(e)[:120]}). Nothing was written; the next run tries again."); return 1
    try:
        if updates: api(tok, "POST", "values:batchUpdate", {"valueInputOption": "USER_ENTERED", "data": updates})
        if appends:
            first = 2 + len(rows)
            if first + len(appends) - 1 > 300: print(f"STOP: Weekly Availability would pass row 300 (next row {first}); nothing appended"); appends = []
            else:
                rng = urllib.parse.quote("'AUTO - Weekly Availability'!A%d:M%d" % (first, first + len(appends) - 1))
                api(tok, "PUT", "values/" + rng + "?valueInputOption=USER_ENTERED", {"values": appends})
        if status_rows: add_status(tok, status_rows, W)
    except Unsure as e:
        print(f"::error title=Game-day inactives stopped::the Sheet did not answer while writing ({e}). Some rows may be in; the next run, in 30 minutes, skips what landed and writes the rest."); return 1
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        if e.code == 403: print(f"FIX: share the sheet with {sa.get('client_email')} as EDITOR (the mirror only has Viewer). Nothing written; the scheduled inactives check still covers this. {body[:120]}"); return 0
        print("Sheets API", e.code, body); return 1
    # read back: a count for this log only. 12/20: this read timed out after every row was in and failed the whole run.
    try:
        chk = api(tok, "GET", "values/" + urllib.parse.quote("'AUTO - Game Day Status'!A1:G2000"))
        n = sum(1 for r in chk.get("values", [])[2:] if len(r) > 3 and _wk(r[0]) == W and str(r[3]).strip().upper() == "CONFIRMED OUT")
        tail = f"Game Day Status now lists {n} confirmed outs for week {W}"
    except Exception as e: tail = f"the read-back did not answer ({type(e).__name__}); the writes above were accepted, so this run is not a failure"
    print(f"wrote: {len(updates) // 2} availability updates, {len(appends)} new availability rows, {len(status_rows)} status rows; {tail}")
    for r in status_rows: print("  OUT", r[1], r[2])
    return 0

def selftest():
    import io
    bad = 0; quiet = lambda s: None
    def flaky(plan):          # plan: per call, 200, an HTTP code, or "slow" (a read that times out)
        calls = []
        def u(req, timeout=60):
            c = plan[len(calls)]; calls.append(req)
            if c == "slow": raise TimeoutError("The read operation timed out")
            if c != 200: raise urllib.error.HTTPError("https://sheets.googleapis.com/x", c, "x", {}, None)
            return io.BytesIO(b'{"ok": 1}')
        return u, calls
    u, calls = flaky(["slow", 503, 200]); r1 = _open("https://sheets.googleapis.com/x", _sleep=quiet, _urlopen=u)
    u2, calls2 = flaky(["slow"] * 3); m2 = ""
    try: _open("https://sheets.googleapis.com/x?key=SECRET", _sleep=quiet, _urlopen=u2)
    except Unsure as e: m2 = str(e)
    u3, calls3 = flaky([403, 200]); c3 = 0
    try: _open("https://sheets.googleapis.com/x", _sleep=quiet, _urlopen=u3)
    except urllib.error.HTTPError as e: c3 = e.code
    row = lambda name: [16, name, "KC", "CONFIRMED OUT", "note", "2026-12-20 11:38", "src"]
    def sheet(plan, tab):      # a pretend Sheet: plan says what each append does ("ok", "lost" = never arrived, "late" = arrived, no answer)
        log = []
        def a(tok, method, path, body=None, tries=3, **kw):
            if method == "GET":
                log.append("read")
                if tab is None: raise Unsure("TimeoutError (sheets.googleapis.com, 3 tries)")
                return {"values": [["t"], ["h"]] + tab}
            step = plan[sum(1 for x in log if x != "read")]; log.append(step)
            if step in ("ok", "late") and tab is not None: tab.extend(body["values"])
            if step != "ok": raise Unsure("TimeoutError (sheets.googleapis.com, 1 tries)")
            return {}
        return a, log
    t1 = []; a, l1 = sheet(["ok"], t1); add_status("t", [row("A"), row("B")], 16, _api=a, _sleep=quiet)
    t2 = []; a, l2 = sheet(["late"], t2); add_status("t", [row("A"), row("B")], 16, _api=a, _sleep=quiet)
    t3 = []; a, l3 = sheet(["lost", "ok"], t3); add_status("t", [row("A"), row("B")], 16, _api=a, _sleep=quiet)
    t4 = [row("A")]; a, l4 = sheet(["lost", "ok"], t4); add_status("t", [row("A"), row("B")], 16, _api=a, _sleep=quiet)
    a, l5 = sheet(["lost"], None); m5 = ""
    try: add_status("t", [row("A")], 16, _api=a, _sleep=quiet)
    except Unsure as e: m5 = str(e)
    names = lambda t: sorted(r[1] for r in t)
    for c, what in ((r1 == {"ok": 1} and len(calls) == 3, "retry: a timed-out read and a 503, then an answer, is an answer"),
                    (len(calls2) == 3 and "sheets.googleapis.com" in m2 and "SECRET" not in m2, "retry: three timed-out reads give up and name the host, never the URL"),
                    (c3 == 403 and len(calls3) == 1, "retry: a 403 is not retried (the caller prints the share-as-Editor fix)"),
                    (names(t1) == ["A", "B"] and l1 == ["ok"], "status rows: an answered call is one call"),
                    (names(t2) == ["A", "B"] and l2 == ["late", "read"], "status rows: rows that landed with no answer are NOT sent again"),
                    (names(t3) == ["A", "B"] and l3 == ["lost", "read", "ok"], "status rows: rows that never arrived are sent once more, after reading the tab"),
                    (names(t4) == ["A", "B"] and l4 == ["lost", "read", "ok"], "status rows: only the missing row is sent again"),
                    (bool(m5) and l5 == ["lost", "read"], "status rows: when the tab cannot be read back nothing is re-sent blind")):
        print(("ok   " if c else "FAIL ") + what); bad += 0 if c else 1
    print("game-day selftest:", "ok" if not bad else f"{bad} FAILED"); return bad
if __name__ == "__main__": sys.exit(selftest() if "--selftest" in sys.argv else main())
