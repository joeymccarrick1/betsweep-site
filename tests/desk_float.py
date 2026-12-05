"""Game Desk: the row of views rides at the top on a long list (12/5, known problem since 12/2: "the Game Desk's four view buttons
scroll away on a long list of legs"). Phone size, headless Chrome. SITE=<built site> python3 tests/desk_float.py"""
import asyncio, os, sys, threading, http.server, functools
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
async def main():
    root = os.path.join(SITE, "lab", "merged"); gs = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d))) if os.path.isdir(root) else []
    if not gs: check(False, "a Game Desk page was built"); return
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8894), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ctx.route("**/site.api.espn.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"events":[]}'))
        await ctx.route("**/*supabase*/**", lambda r: r.abort())
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:8894/lab/merged/{gs[0]}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(2500)
        st = lambda: pg.evaluate("() => { var f = document.getElementById('gdskfloat'); return f ? {shown: !f.hidden, pressed: [].map.call(f.querySelectorAll('.vbtn[aria-pressed=true]'), x => x.dataset.dv)} : {shown: false, pressed: []}; }")
        s0 = await st(); check(not s0["shown"], "no floating row with no view open")
        await pg.click('.card.gdsk > .vbtns.gdskv .vbtn[data-dv="legs"]'); await pg.wait_for_timeout(1200)
        s1 = await st(); check(not s1["shown"], "Player legs open, the card's own row in sight: no copy")
        await pg.evaluate("window.scrollBy(0, 2500)"); await pg.wait_for_timeout(500)
        s2 = await st(); check(s2["shown"] and s2["pressed"] == ["legs"], f"far down the legs the row rides at the top, Player legs pressed ({s2})")
        below = await pg.evaluate("() => { var f = document.getElementById('gdskfloat').getBoundingClientRect(), n = document.querySelector('nav.nav').getBoundingClientRect(); return f.top >= n.bottom - 1; }")
        check(below, "it sits under the row of games, not over it")
        await pg.click('#gdskfloat .vbtn[data-dv="proj"]'); await pg.wait_for_timeout(1500)
        v = await pg.evaluate("document.querySelector('.card.gdsk').getAttribute('data-dv')"); s3 = await st()
        top = await pg.evaluate("() => document.querySelector('.card.gdsk').getBoundingClientRect().top < 260")
        check(v == "proj" and not s3["shown"] and top, f"a tap there switches the view ({v}), brings the card back up and the copy goes")
        check(not errs, f"no page errors ({errs[:2]})")
        await b.close()
    srv.shutdown()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
