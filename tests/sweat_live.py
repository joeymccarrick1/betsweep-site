#!/usr/bin/env python3
"""Live FanDuel-style tracking on posted slips (sweat.py; owner 11/30 8:18 PM). The page clock is set to an hour after the slip's
kickoff and ESPN's scoreboard + box score are faked: CAR leads TB 10-0 in the 2nd; Hubbard 68 rush yds and a TD, Irving 43 rush
yds, Waller 14 rec yds. A promo page and the home page must show the game line, a bar with each player's number, the line as a
tick, a check on a hit leg and the spread / total as text.
Usage: SITE=<built site> python3 tests/sweat_live.py"""
import os, sys, json, glob, threading, functools, http.server, datetime as dt
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get("SITE") or os.path.join(HERE, "..", "site"); PORT = 8941
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("ok   " if c else "FAIL ") + msg)

def pick():
    """a built promo page with a CAR-TB player leg, its legs, and a time an hour after its kickoff"""
    import re, collections
    best = (0, None, [])
    for f in sorted(glob.glob(os.path.join(SITE, "b", "w*", "index.html"))):
        ks = re.findall(r'data-sk="([^"]+)" data-g="([^"]+)" data-ko="(\d+)"', open(f).read())
        if not ks: continue
        g, n = collections.Counter(k[1] for k in ks).most_common(1)[0]   # the page with the most legs in one game
        if n > best[0]: best = (n, "/" + os.path.relpath(os.path.dirname(f), SITE) + "/", [k for k in ks if k[1] == g])
    return best[1], best[2]

def fakes(gid, ko):
    a, b = gid.split("-")
    sb = {"events": [{"id": "999", "competitions": [{"competitors": [{"team": {"abbreviation": a, "displayName": a}, "score": "10"}, {"team": {"abbreviation": b, "displayName": b}, "score": "0"}]}],
                      "status": {"type": {"state": "in", "completed": False, "shortDetail": "6:27 - 2nd"}, "period": 2, "displayClock": "6:27"}}]}
    def ath(n, keys, vals): return {"athlete": {"displayName": n}, "stats": vals}
    summ = {"boxscore": {"players": [{"statistics": [
        {"name": "rushing", "keys": ["rushingAttempts", "rushingYards", "rushingTouchdowns"], "athletes": [ath("Chuba Hubbard", 0, ["11", "68", "1"]), ath("Bucky Irving", 0, ["9", "43", "0"])]},
        {"name": "receiving", "keys": ["receptions", "receivingYards", "receivingTouchdowns", "longReception"], "athletes": [ath("Darren Waller", 0, ["2", "14", "0", "9"]), ath("Cade Otton", 0, ["3", "24", "0", "11"])]},
        {"name": "passing", "keys": ["completions/passingAttempts", "passingYards", "passingTouchdowns", "interceptions"], "athletes": [ath("Bryce Young", 0, ["9/14", "121", "1", "0"]), ath("Baker Mayfield", 0, ["6/12", "51", "0", "1"])]}]}]},
        "scoringPlays": [{"type": {"text": "Rushing Touchdown"}, "text": "Chuba Hubbard 7 Yd Run (kick good)"}]}
    return sb, summ

def main():
    path, ks = pick()
    if not path: print("skip: no built promo page with player legs"); print("0 passed, 0 failed"); return
    gid, ko = ks[0][1], int(ks[0][2])
    sb, summ = fakes(gid, ko)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for url in (path, "/"):
            c = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
            def route(r):
                u = r.request.url
                if "site.api.espn.com" in u and "/scoreboard" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps(sb), headers={"Access-Control-Allow-Origin": "*"})
                if "site.api.espn.com" in u and "/summary" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps(summ), headers={"Access-Control-Allow-Origin": "*"})
                return r.continue_() if "127.0.0.1" in u else r.abort()
            c.route("**/*", route)
            pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.clock.install(time=dt.datetime.fromtimestamp((ko + 3600e3) / 1000, dt.timezone.utc))
            pg.goto(f"http://127.0.0.1:{PORT}{url}", wait_until="load"); pg.wait_for_timeout(2500)
            if url == "/" and pg.locator("li[data-sk]").count() == 0: print("skip home: no live promo card this week"); c.close(); continue
            hd = pg.locator(".swg").first.inner_text() if pg.locator(".swg").count() else ""
            rows = pg.evaluate("""() => [].map.call(document.querySelectorAll('li[data-sk]'), li => ({k: li.dataset.sk, g: li.dataset.g, bb: (li.querySelector('.sw .bb') || {}).textContent || '', tk: (li.querySelector('.sw .tk') || {}).textContent || '',
                txt: (li.querySelector('.sw.txt') || {}).textContent || '', hit: li.classList.contains('swhit'), dead: li.classList.contains('swdead')}))""")
            rows = [r for r in rows if r["g"] == gid]   # only the faked game is in play; other games stay pregame
            by = {r["k"]: r for r in rows}
            hub = [r for k, r in by.items() if k.startswith("Chuba Hubbard|Rushing Yards")]
            irv = [r for k, r in by.items() if k.startswith("Bucky Irving|Rushing Yards")]
            td = [r for k, r in by.items() if "Anytime TD" in k or "Either TD" in k]
            gl = [r for k, r in by.items() if "|Spread|" in k or "|Total|" in k]
            check("LIVE" in hd and "10 - 0" in hd and not errs, f"{url}: a LIVE line with the score above the legs ({hd!r}; {errs[:1]})")
            check(all(r["bb"] or r["txt"] or "TD" in r["k"] for r in rows), f"{url}: every leg in a started game shows its number so far ({[(r['k'], r['bb'] or r['txt']) for r in rows][:6]})")
            if irv: check(irv[0]["bb"] == "43" and irv[0]["tk"] in ("60", "70") and not irv[0]["hit"] and not irv[0]["dead"], f"{url}: Irving's rushing leg reads 43 against its line, still open ({irv[0]})")
            if hub: check(hub[0]["bb"] == "68" and (hub[0]["hit"] == (int(hub[0]["tk"]) <= 68)), f"{url}: Hubbard's rushing leg reads 68 and is checked once it clears ({hub[0]})")
            if td: check(any(r["hit"] for r in td if "Hubbard" in r["k"]) or not any("Hubbard" in r["k"] for r in td), f"{url}: a Hubbard touchdown leg is checked after his TD")
            if gl: check(all(r["txt"] or r["bb"] for r in gl), f"{url}: game lines show where they stand ({[(r['k'], r['txt'] or r['bb']) for r in gl]})")
            c.close()
        b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)

main()
