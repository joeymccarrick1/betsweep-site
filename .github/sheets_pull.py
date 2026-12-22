"""Sheet mirror for the BetSweep rebuild (owner 11/3: "the rebuild is expensive for what changes").

Every Claude rebuild re-read ~40 ranges of the model sheet through the Sheets connector (three calls, tens of thousands of rows) before
building anything. This workflow does that read on GitHub's runner with a service account and pushes the same in/*.json files the
runbook's prep.py would write - plus the nflverse schedule - to the orphan branch `sheet-mirror`. The runbook's Step 2 then clones that
branch and skips the connector reads when the mirror is fresh (stamp under 25 minutes old).

Setup (owner, once): Google Cloud console -> create a service account (any project) -> keys -> JSON; share the sheet
"Fantasy Projection Model 2026" with the service account's email as Viewer; add the JSON as the repository secret SHEETS_SA_JSON.
Until the secret exists the workflow exits quietly and the runbook keeps reading through the connector.

Files written (same names and shapes as gen/prep.py): in/<name>.json = {"values": [[...], ...]} per range (formatted values),
in/games.csv, and in/MIRROR.json = {"pulled": ISO UTC, "ranges": N, "rows": {name: rows}}.
"""
import json, os, sys, time, base64, subprocess, urllib.request, urllib.parse

SHEET = "1Tmt5vp--RhvErt6ZGm6vIje7hcrf-aFXovpRrUjENI8"
# 12/4 (owner OK'd): growing tabs are pulled open-ended (no last row). 'AUTO - Game Day Status' had run to row 268 against a
# 200-row pull, so Week 12's afternoon and night inactives never reached the site; 'AUTO - Book Odds' ran to 15,252 against 15,000.
# The fixed-size tables (projections, Leg Board, boards, ranks, scripts, multipliers) keep their ranges. /status/ flags any tab that
# fills a fixed range to its last row (freshness.py cut_off).
RANGES = [("AUTO - QB Projections", "A1:AS300"), ("AUTO - RB Projections", "A1:BD300"), ("AUTO - WR Projections", "A1:AV300"), ("AUTO - TE Projections", "A1:AR250"),
          ("V2 - Leg Board", "A4:R1604"), ("AUTO - First TD Odds", "A1:L"), ("AUTO - FanDuel Links", "A1:J"), ("AUTO - FanDuel Game Lines", "A1:K"),
          ("2026 Matchup Boards", "A1:Q560"), ("AUTO - Defensive Stat Matchup Ranks", "A1:P68"), ("AUTO - Game Weather", "A3:P40"), ("AUTO - Weekly Availability", "A1:M"),
          ("V2 - Game Scripts", "A4:K20"), ("V2 - Best Legs", "A6:K60"), ("AUTO - Script Multipliers", "A1:H23"), ("AUTO - Boards Archive", "A1:F"),
          ("V2 - Boards Results Feed", "A1:AG"), ("V2 - Boards Results Feed", "AJ1:BK"), ("V2 - Weekly Scorecard", "A1:K"), ("V2 - FanDuel Leg Snapshots", "A1:AB"),
          ("AUTO - SGP Correlations", "A1:C80"), ("AUTO - Game Day Status", "A1:F"), ("AUTO - Player Game Log", "A1:X"), ("AUTO - Kicker Projections", "A1:P100"),
          ("AUTO - DST Projections", "A1:M50"), ("V1 - Eligible Fantasy Projections", "A1:I"), ("AUTO - Snap Trends", "A1:J"), ("V2 - First TD Board", "A3:P"),
          ("AUTO - Settings", "A1:B"), ("AUTO - Model Calls Archive", "A1:AQ"), ("PROMO - Promoted Bets", "A1:N"), ("AUTO - Book Odds", "A1:L"),
          ("AUTO - Market Values", "A1:J"), ("AUTO - WR CB Matchups", "A1:AT"), ("AUTO - FanDuel Unders", "A1:L"), ("V2 - Model Best Picks", "A1:O"),
          ("V2 - Closing Lines", "A1:J"), ("V2 - Unders Snapshots", "A1:L"), ("AUTO - Market Team Points", "A1:Z33"), ("AUTO - Confidence Archive", "A1:R"), ("AUTO - DK Salaries", "A1:L"),
          ("ASSIST - Hunches", "A1:E"), ("ASSIST - Slip Log", "A1:J")]   # 12/1: the chat slip log, so the Tuesday grade (grade_assist.py) reads it from the mirror; 11/21 (owner: "Yeah add own hunches"): his own hunches for /hunches/ (hunches.py)
BY_TITLE = {"ASSIST - Hunches": "owner_hunches.json", "ASSIST - Slip Log": "assist.json", "2026 Matchup Boards": "boards.json", "AUTO - Defensive Stat Matchup Ranks": "ranks.json", "AUTO - Game Weather": "weather.json",
            "AUTO - Weekly Availability": "avail.json", "V2 - Game Scripts": "scripts.json", "V2 - Leg Board": "legboard.json", "V2 - Best Legs": "bestlegs.json", "AUTO - Script Multipliers": "mult.json", "AUTO - Boards Archive": "archive.json", "V2 - Boards Results Feed": "results.json", "V2 - Weekly Scorecard": "scorecard.json", "V2 - FanDuel Leg Snapshots": "legsnaps.json", "AUTO - SGP Correlations": "corr.json", "AUTO - Game Day Status": "gameday.json", "AUTO - FanDuel Links": "links.json", "AUTO - FanDuel Game Lines": "gamelines.json", "AUTO - Model Calls Archive": "calls.json", "AUTO - Player Game Log": "gamelog.json", "AUTO - QB Projections": "proj_qb.json", "AUTO - RB Projections": "proj_rb.json", "AUTO - WR Projections": "proj_wr.json", "AUTO - TE Projections": "proj_te.json", "AUTO - Kicker Projections": "proj_k.json", "AUTO - DST Projections": "proj_dst.json", "V1 - Eligible Fantasy Projections": "eligible.json", "AUTO - Snap Trends": "snaps.json", "V2 - First TD Board": "firsttd.json", "AUTO - First TD Odds": "ftdodds.json", "AUTO - Settings": "settings.json", "PROMO - Promoted Bets": "promos.json", "AUTO - Market Values": "market.json", "AUTO - Book Odds": "bookodds.json", "AUTO - WR CB Matchups": "wrcb.json", "AUTO - DK Salaries": "dksal.json", "AUTO - Confidence Archive": "confarc.json", "AUTO - Market Team Points": "teammkt.json", "V2 - Closing Lines": "closing.json", "AUTO - FanDuel Unders": "unders.json", "V2 - Model Best Picks": "bestpicks.json", "V2 - Unders Snapshots": "undersnaps.json"}

def token(sa):
    """OAuth2 access token for the service account (RS256 JWT, no client library needed)."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time())
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
    hdr = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()); clm = b64(json.dumps({"iss": sa["client_email"], "scope": "https://www.googleapis.com/auth/spreadsheets.readonly", "aud": sa["token_uri"], "iat": now, "exp": now + 3600}).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = b64(key.sign(hdr + b"." + clm, padding.PKCS1v15(), hashes.SHA256()))
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": (hdr + b"." + clm + b"." + sig).decode()}).encode()
    # 12/22: the token call had no timeout and no second try; one slow answer from Google stopped the whole copy before it read a tab
    for n in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(sa["token_uri"], data=body), timeout=60))["access_token"]
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or n == 2: raise
        except OSError:
            if n == 2: raise
        time.sleep(8 * (n + 1))

GAMES = ("https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv",
         "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv")
def games_ok(path):
    """The schedule file is whole: nflverse's header and at least 5,000 games (7,548 on 12/22; a cut-off download must never pass)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f: head = f.readline(); n = sum(1 for _ in f)
        return head.startswith("game_id,season,game_type,week,gameday") and n >= 5000
    except Exception: return False
def fetch_games(dest, _run=subprocess.run, _ok=games_ok):
    """12/22: the NFL schedule file. Four of the six days to 12/19 lost a whole Sheet copy to one failed download of this file, after
    every tab had been read (curl exit 22 three times, 28 once, no second try). curl now tries each address four times, and when
    nflverse's release page will not answer the same file is taken from nflverse's own source repository (the two were the same
    7,548 rows, column for column, on 12/22). A download that is not the whole file counts as a miss. -> the address used, or None."""
    for url in GAMES:
        tmp = dest + ".part"
        r = _run(["curl", "-sSLf", "--retry", "4", "--retry-all-errors", "--retry-delay", "5", "--connect-timeout", "20", "--max-time", "90", "-o", tmp, url])
        if r.returncode == 0 and _ok(tmp): os.replace(tmp, dest); return url
        print(f"schedule file: {urllib.parse.urlparse(url).netloc} did not give a whole file (curl exit {r.returncode})")
        try: os.remove(tmp)
        except OSError: pass
    return None

def main():
    sa_json = os.environ.get("SHEETS_SA_JSON", "").strip()
    if not sa_json: print("SHEETS_SA_JSON secret not set - nothing to mirror"); return 0
    sa = json.loads(sa_json); tok = token(sa); os.makedirs("out/in", exist_ok=True)
    rows = {}
    for i in range(0, len(RANGES), 8):   # batchGet, 8 ranges a call
        chunk = RANGES[i:i + 8]
        q = "&".join("ranges=" + urllib.parse.quote(f"'{t}'!{r}", safe="") for t, r in chunk) + "&valueRenderOption=FORMATTED_VALUE&majorDimension=ROWS"
        req = urllib.request.Request(f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET}/values:batchGet?{q}", headers={"Authorization": f"Bearer {tok}"})
        res = None
        for attempt in range(4):   # Google answers 5xx / hangs now and then (11/4: one 503 after 18 minutes): short timeout, retry, never fail the branch
            try: res = json.load(urllib.request.urlopen(req, timeout=60)); break
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")[:600]
                print(f"Sheets API HTTP {e.code} on ranges {[t for t, _ in chunk]} (attempt {attempt + 1}): {body[:200]}")
                if e.code == 403 and ("SERVICE_DISABLED" in body or "has not been used in project" in body): print("FIX: enable the Google Sheets API for the service account's project (console.cloud.google.com -> APIs & Services -> Enable APIs -> Google Sheets API)."); return 1
                if e.code == 403: print(f"FIX: share the sheet with the service account email ({sa.get('client_email')}) as Viewer."); return 1
                if e.code < 500 and e.code != 429: return 1
            except Exception as e: print(f"Sheets API error on ranges {[t for t, _ in chunk]} (attempt {attempt + 1}): {e}")
            time.sleep(15 * (attempt + 1))
        if res is None: print("WARN: a chunk never answered - keeping the previous mirror (no MIRROR.json written, nothing pushed)"); return 0
        for (t, r), vr in zip(chunk, res.get("valueRanges", [])):
            name = BY_TITLE[t]
            if t == "V2 - Boards Results Feed" and r.startswith("AJ"): name = "results_legs.json"
            vals = vr.get("values", [])
            json.dump({"values": vals}, open(f"out/in/{name}", "w")); rows[name] = len(vals)
    # owner 11/5: closing prices captured by price_moves.py (data/closing-w<W>.json on main) fill in/closing.json in the tab's own
    # columns, merged under any rows the sheet tab itself has (the Apps Script copy, if it is ever installed, wins on the same week + key).
    try:
        import glob
        have = json.load(open("out/in/closing.json"))["values"] if os.path.exists("out/in/closing.json") else []
        hdr = ["Week", "Key", "Player", "Market", "Line (X+)", "Close odds", "Close implied", "Pulled at (CT)", "Kickoff (CT)", "Captured (CT)"]
        if not have: have = [hdr]
        seen = {(str(r[0]), str(r[1]).lower()) for r in have[1:] if len(r) > 1}; add = 0
        for f in sorted(glob.glob("data/closing-w*.json")):
            d = json.load(open(f)); w = str(d.get("week"))
            for k, x in d.get("rows", {}).items():
                if (w, k) in seen: continue
                have.append([w, k, x["pl"], x["m"], x["ln"], x["o"], x["imp"], x["pulled"], x["ko"], x.get("cap", "")]); add += 1
        json.dump({"values": have}, open("out/in/closing.json", "w")); rows["closing.json"] = len(have); print("closing lines from data/:", add, "rows added")
    except Exception as e: print("closing merge skipped:", e)
    src = fetch_games("out/in/games.csv")
    if not src:
        # no mirror without the schedule: every kickoff, lock and live window on the site reads it. The reason goes to the top of the run's page.
        print("::error title=Sheet copy stopped::the NFL schedule file could not be downloaded from either nflverse address; every Sheet tab was read, nothing was pushed, the copy before stays")
        return 1
    if src != GAMES[0]: print("schedule file taken from nflverse's source repository (the release page did not answer)")
    json.dump({"pulled": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ranges": len(RANGES), "rows": rows}, open("out/in/MIRROR.json", "w"), indent=1)
    print("mirrored", len(rows), "ranges:", {k: v for k, v in rows.items()})
    return 0

def selftest():
    import tempfile
    d = tempfile.mkdtemp(); bad = 0; whole = "game_id,season,game_type,week,gameday,weekday\n" + "x\n" * 6000
    class R:
        def __init__(s, c): s.returncode = c
    def runner(plan):          # plan: per address, (curl's exit, the text it leaves)
        calls = []
        def run(cmd):
            code, text = plan[len(calls)]; calls.append(cmd)
            if text is not None: open(cmd[cmd.index("-o") + 1], "w").write(text)
            return R(code)
        return run, calls
    dest = os.path.join(d, "games.csv")
    run, calls = runner([(0, whole)]); a = fetch_games(dest, _run=run)
    c1 = a == GAMES[0] and len(calls) == 1 and games_ok(dest) and "--retry" in calls[0] and "--retry-all-errors" in calls[0] and "--max-time" in calls[0]
    os.remove(dest); run, calls = runner([(22, None), (0, whole)]); a = fetch_games(dest, _run=run)
    c2 = a == GAMES[1] and len(calls) == 2 and games_ok(dest)
    os.remove(dest); run, calls = runner([(0, "<html>rate limited</html>"), (0, whole[:2000])]); a = fetch_games(dest, _run=run)
    c3 = a is None and not os.path.exists(dest) and not os.path.exists(dest + ".part")
    for c, what in ((c1, "schedule: the release page answers - one download, with retries and a time limit on the call"),
                    (c2, "schedule: the release page fails - the same file is taken from nflverse's source repository"),
                    (c3, "schedule: a page that is not the file, or a cut-off file, is a miss and leaves nothing behind")):
        print(("ok   " if c else "FAIL ") + what); bad += 0 if c else 1
    print("sheet copy selftest:", "ok" if not bad else f"{bad} FAILED"); return bad
if __name__ == "__main__": sys.exit(selftest() if "--selftest" in sys.argv else main())
