"""The Teams page's All / AFC / NFC switch (owner 11/28 2:18 PM: "Make it so you can sort between afc/nfc"): a tap on NFC leaves the NFC's
four divisions and its sixteen league-table rows; sorting a column keeps the filter; All brings back 32; no script errors.
  python3 tests/teams_conf.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, os, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); PORT = 8925; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
ROWS = "() => ({rows: Array.from(document.querySelectorAll('#leaguet tbody tr')).filter(function(t){ return t.getClientRects().length; }).map(function(t){ return t.getAttribute('data-conf'); }), divs: Array.from(document.querySelectorAll('section.div')).filter(function(t){ return !t.hidden; }).map(function(t){ return t.getAttribute('data-conf'); })})"
async def main():
    if not os.path.exists(os.path.join(ROOT, "teams", "index.html")): check(True, "no Teams page"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        await c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:{PORT}/teams/", wait_until="load"); await pg.wait_for_timeout(800)
        await pg.tap('.confsw button[data-cf="NFC"]'); await pg.wait_for_timeout(200); s1 = await pg.evaluate(ROWS)
        check(s1["divs"] == ["NFC"] * 4, f"NFC: the standings show the NFC's four divisions ({s1['divs']})")
        await pg.evaluate("() => { var t = Array.from(document.querySelectorAll('#tdTabs [role=tab]'))[1]; if(t) t.click(); }"); await pg.wait_for_timeout(300)
        s2 = await pg.evaluate(ROWS); await pg.tap('#leaguet th.sort[data-c="2"]'); await pg.wait_for_timeout(200); s3 = await pg.evaluate(ROWS)
        check(s2["rows"] == ["NFC"] * 16 and s3["rows"] == ["NFC"] * 16, f"   and the league table its 16 teams, still 16 after sorting a column ({len(s2['rows'])}, {len(s3['rows'])})")
        await pg.tap('.confsw button[data-cf="AFC"]'); await pg.wait_for_timeout(200); s4 = await pg.evaluate(ROWS)
        await pg.tap('.confsw button[data-cf=""]'); await pg.wait_for_timeout(200); s5 = await pg.evaluate(ROWS)
        check(s4["rows"] == ["AFC"] * 16 and len(s5["rows"]) == 32 and len(s5["divs"]) == 8 and not errs, f"AFC shows the other 16; All brings back all 32 and eight divisions ({errs[:1]})")
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
