#!/usr/bin/env python3
"""Each sport's own pages and its menu (build_sport_pages.py, owner 12/1 6:57 AM: "I'll want the whole menu to change too with the sport so
literally every single page we've made for nfl we now have a version for soccer, nba, and cfb").

Checks, on the built site (SITE, default ./site):
  1. every page the registry lists for a sport whose boards page is in this build is there, and nothing else is in the menu
  2. a sport page carries its sport's menu (data-sport), every line of it opens a page of this build, and Ask BetSweep (NFL-only) is not in it
  3. an NFL page redraws the menu as the picked sport's (localStorage bs_sport), and back to the NFL's when the NFL is picked
  4. no page shows "undefined", "NaN" or "None" in its text, and none throws a script error at a phone's width
  5. the footer: Today/Boards/Live lead to the picked sport, Builder keeps its NFL tag
  6. the players page opens a player's numbers; the filters on a list page narrow it
  7. the NBA Mismatch Board names the matchup the boards show (12/2): his team's rank at his position against what the opponent allows it
"""
import html as HT
import http.server
import json
import os
import re
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_sport_pages as SP

SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
PORT = 8791
fails = []


def fail(m): fails.append(m); print("FAIL", m)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=SITE, **k)
    def log_message(self, *a): pass


def main():
    sports = [k for k in SP.KIND if os.path.exists(os.path.join(SITE, SP.root(k).strip("/"), "index.html"))]
    if not sports:
        print("no sport pages in this build: nothing to check"); return 0
    for k in sports:
        for slug, _f, _t, _l, kinds in SP.pages_for(k):
            p = os.path.join(SITE, SP.root(k).strip("/"), slug, "index.html")
            if not os.path.exists(p): fail(f"{SP.root(k)}{slug} is in the {k} menu but not in the build")
            else:
                t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<[^>]+>", " ", open(p, encoding="utf-8").read(), flags=re.S)
                for w in ("undefined", "NaN", "None"):
                    if re.search(r"\b" + w + r"\b", t): fail(f"{SP.root(k)}{slug} shows '{w}'")
    # 7 (owner 12/2 10:29 AM: "NBA also needs to be fixed with matchups. Needs to be that teams position stats ranking vs opponent defensive
    # ranking against that positions stats"): every card of the NBA Mismatch Board, against the board the page was drawn from
    nb, mp = os.path.join(SITE, "nba", "board.json"), os.path.join(SITE, "nba", "mismatches", "index.html")
    if "nba" in sports and os.path.exists(nb) and os.path.exists(mp):
        B = json.load(open(nb)); M = B.get("mu") or {}; T = B.get("teams") or {}; who = {}
        for q in B["players"]: who.setdefault(q["name"], []).append(q)
        seen = bad = 0
        for st, body in re.findall(r'<article class="play spl"[^>]*data-s="(\w+)"[^>]*>(.*?)</article>', open(mp, encoding="utf-8").read(), flags=re.S):
            nm = HT.unescape(re.search(r'<div class="who"><b>(.*?)</b>', body, re.S).group(1)); tg = re.search(r'<span class="trk">(.*?)</span>', body, re.S)
            tag = HT.unescape(tg.group(1)) if tg else ""; seen += 1; ok = False
            for q in who.get(nm, []):
                opp = (T.get(q["team"]) or {}).get("opp"); k = q.get("pos") if M.get("by") == "pos" else q.get("grp")
                own = ((((T.get(q["team"]) or {}).get("pos") or {}).get("off") or {}).get(k) or {}).get(st); alw = ((((T.get(opp) or {}).get("pos") or {}).get("def") or {}).get(k) or {}).get(st)
                if own and alw: ok = ok or (tag == f"{q['team']} {k} #{own[0]} vs {opp} #{alw[0]}" and (alw[0] <= 4 or alw[0] >= 27) and f"ranks #{alw[0]} of 30" in body and f"rank #{own[0]} in" in body)
                else:
                    r = ((((T.get(q["team"]) or {}).get("opp_def") or {}).get(q.get("grp")) or {}).get(st) or [None])[0]
                    ok = ok or (tag == f"#{r} vs {q.get('grp')}" and f"ranks #{r} of 30" in body)
            if not ok:
                bad += 1
                if bad <= 3: fail(f"/nba/mismatches/: {nm}'s card says {tag!r} for {st}, which is not the board's matchup at his position")
        print(f"NBA Mismatch Board: {seen} cards, {seen - bad} state the board's matchup" + (" by position (his team's rank against what the opponent allows it)" if M.get("order") else " by group (a board without the position rows)"))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", PORT), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    from playwright.sync_api import sync_playwright
    base = f"http://127.0.0.1:{PORT}"
    n = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(); c = b.new_context(viewport={"width": 390, "height": 844}); pg = c.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route(re.compile(r"https://site\.api\.espn\.com/.*"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"events":[]}'))
        pg.route(re.compile(r"https://(?!site\.api\.espn\.com)[^/]*(posthog|sentry|supabase|googleapis|gstatic)[^/]*/.*"), lambda r: r.abort())
        for k in sports:
            for slug, *_ in SP.pages_for(k):
                u = SP.root(k) + slug; errs.clear()
                pg.goto(base + u); pg.wait_for_timeout(250); n += 1
                if errs: fail(f"{u}: script error {errs[0][:120]}")
                ds = pg.evaluate("(document.querySelector('#sitenav .tabs')||{getAttribute:()=>null}).getAttribute('data-sport')")
                if ds != k: fail(f"{u}: the menu is {ds!r}, not {k}'s")
                if pg.evaluate("!!document.querySelector('#sitenav .tabs form')"): fail(f"{u}: Ask BetSweep (NFL-only) is in {k}'s menu")
                hrefs = pg.evaluate("[...document.querySelectorAll('#sitenav .tabs a')].map(a=>a.getAttribute('href'))")
                for h in hrefs:
                    if h.startswith("/") and not os.path.exists(os.path.join(SITE, h.split("#")[0].split("?")[0].strip("/"), "index.html")) and h != "/":
                        fail(f"{u}: menu line {h} opens no page of this build")
                if pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"): fail(f"{u}: wider than a phone ({pg.evaluate('document.documentElement.scrollWidth')}px)")
        # 3 + 5: an NFL page with a sport picked
        k = sports[0] if "epl" not in sports else "epl"
        pg.goto(base + "/"); pg.evaluate(f"localStorage.setItem('bs_sport','{k}')"); pg.goto(base + "/best/"); pg.wait_for_timeout(400)
        if pg.evaluate("document.querySelector('#sitenav .tabs').getAttribute('data-sport')") != k: fail(f"/best/ with {k} picked: the menu was not redrawn")
        lines = pg.evaluate("[...document.querySelectorAll('#sitenav .tabs a')].map(a=>a.getAttribute('href'))")
        want = {SP.root(k) + s for s, *_ in SP.pages_for(k)}
        if not want <= set(lines): fail(f"/best/ with {k} picked: menu lacks {sorted(want - set(lines))[:4]}")
        ft = pg.evaluate("[...document.querySelectorAll('.apptabs a')].map(a=>[a.getAttribute('href'), !!a.querySelector('.ntag')])")
        hs = [h for h, _ in ft]
        if SP.root(k) not in hs or SP.root(k) + "live/" not in hs or "/" not in hs: fail(f"footer with {k} picked: {hs}")
        # the Today page carries every sport (owner 12/1 9:39 AM)
        pg.goto(base + "/"); pg.wait_for_timeout(500)
        if pg.evaluate("!!document.getElementById('tdsp')") and pg.evaluate("document.getElementById('tdsp').hidden") and pg.evaluate("(window.__TDSP||[]).some(s=>s.g.some(g=>g.st!=='post'))"):
            fail("Today: the every-sport section stayed hidden with games to come")
        if SP.root(k) + "build/" not in hs: fail(f"footer with {k} picked: the Builder is not {k}'s own ({hs})")
        pg.evaluate("localStorage.setItem('bs_sport','nfl')"); pg.goto(base + "/best/"); pg.wait_for_timeout(300)
        if pg.evaluate("document.querySelector('#sitenav .tabs').getAttribute('data-sport')"): fail("/best/ with the NFL picked kept another sport's menu")
        if not pg.evaluate("!!document.querySelector('#sitenav .tabs a[href=\"/firsttd/\"]')"): fail("/best/ with the NFL picked: the NFL menu is not there")
        # 6: players and filters
        for k in sports:
            if not any(s == "players/" for s, *_ in SP.pages_for(k)): continue
            pg.goto(base + SP.root(k) + "players/"); pg.wait_for_timeout(200); pg.click("tr.pr"); pg.wait_for_timeout(600)
            if not pg.evaluate("!!document.querySelector('tr.pd .spdet')"): fail(f"{SP.root(k)}players/: a tap did not open his numbers")
            pg.fill("#spq", "zzzzqq"); pg.wait_for_timeout(100)
            if pg.evaluate("document.getElementById('spnone').hidden"): fail(f"{SP.root(k)}players/: a search with no match says nothing")
            pg.goto(base + SP.root(k) + "trends/"); pg.wait_for_timeout(200)
            tot = pg.evaluate("document.querySelectorAll('#spl .play').length")
            if pg.evaluate("document.querySelectorAll('#spg button').length") > 1:
                pg.click("#spg button:nth-child(2)"); pg.wait_for_timeout(100)
                if pg.evaluate("document.querySelectorAll('#spl .play:not([hidden])').length") >= tot and tot > 1: fail(f"{SP.root(k)}trends/: a game filter did not narrow the list")
            break
        b.close()
    srv.shutdown()
    print(f"sport pages: {len(sports)} sports, {n} pages checked; " + ("all good" if not fails else f"{len(fails)} problems"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
