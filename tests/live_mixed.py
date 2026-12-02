"""The NFL Live page lists a saved MIXED slip (NFL legs plus another sport's - roadmap item 3): its NFL legs are read by the page's own
tracker, the other sport's leg points to that sport's Live page, a slip from another week or one already graded is left out, and a slip
with no NFL leg is not this page's business.
SITE=<built site> python3 tests/live_mixed.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, http.server, json, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
READ = "() => { var s = document.querySelector('.mixgrp'); if (!s) return null; return {slips: [].map.call(s.querySelectorAll('.mxs'), function(x){ return {name: x.querySelector('.mxt b').textContent, tag: x.querySelector('.mxt span').textContent, rows: [].map.call(x.querySelectorAll('tr'), function(r){ return r.textContent; }), links: [].map.call(x.querySelectorAll('a'), function(a){ return a.getAttribute('href'); })}; }), head: s.querySelector('.mxh').textContent}; }"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
        await pg.goto(B + "/build/"); await pg.wait_for_timeout(2200)
        W = await pg.evaluate("window.bsSlip.week"); k = await pg.evaluate("window.bsSlip.load().then(function(){ var b = [].slice.call(document.querySelectorAll('button[data-i]')).filter(function(x){ return x.offsetParent !== null; })[0]; window.bsSlip.put([]); b.click(); var k = window.bsSlip.get()[0]; window.bsSlip.put([]); return k; })")
        check(bool(W and k), f"a leg from this week's builder to save (week {W}, {k!r})")
        nfl = lambda key: {"id": "nfl|" + key, "k": key, "sp": "nfl", "n": key.split("|")[0], "l": key.split("|")[1], "p": 0.6, "g": None, "gk": "", "ko": None}
        epl = {"id": "m1|Arsenal to win", "sp": "epl", "n": "Arsenal", "l": "to win", "p": 0.55, "g": "m1", "gk": "ARS v BRE", "ko": 4102444800000}
        slips = [{"id": "xa", "name": "This week", "saved": 1, "w": W, "legs": [nfl(k), epl]},
                 {"id": "xb", "name": "Last week", "saved": 2, "w": W - 1, "legs": [nfl(k), epl]},
                 {"id": "xc", "name": "No NFL", "saved": 3, "legs": [epl, dict(epl, id="m2|Draw", n="Draw", l="")]},
                 {"id": "xd", "name": "Graded", "saved": 4, "w": W, "legs": [dict(nfl(k), r="HIT"), dict(epl, r="MISS")]},
                 {"id": "xe", "name": "Gone leg", "saved": 5, "w": W, "legs": [nfl("Nobody Real|Receiving Yards|999"), epl]}]
        await pg.evaluate("(a) => localStorage.setItem('bs_xslips', JSON.stringify(a))", slips)
        await pg.goto(B + "/live/"); await pg.wait_for_timeout(2600); R = await pg.evaluate(READ)
        names = [x["name"] for x in (R or {}).get("slips", [])]
        check(R is not None and sorted(names) == ["Gone leg", "This week"], f"only this week's open slips with an NFL leg are listed ({names})")
        one = next((x for x in (R or {}).get("slips", []) if x["name"] == "This week"), None) or {"rows": [], "links": [], "tag": ""}
        check(len(one["rows"]) == 2 and "NFL" in one["rows"][0] and "/epl/live/" in one["links"] and "0 of 2 in" in one["tag"], f"its NFL leg is read here and the other sport's leg points to that sport's Live page ({one['rows']}, {one['links']}, {one['tag']!r})")
        gone = next((x for x in (R or {}).get("slips", []) if x["name"] == "Gone leg"), None) or {"rows": [""]}
        check("not on this week" in gone["rows"][0], f"a leg this week's page does not carry says so instead of guessing ({gone['rows'][:1]})")
        await pg.evaluate("localStorage.removeItem('bs_xslips')"); await pg.goto(B + "/live/"); await pg.wait_for_timeout(1800)
        check(await pg.evaluate(READ) is None, "with no mixed slip saved the section is not drawn")
        check(not errs, f"no script errors {errs[:2]}")
        await b.close(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
