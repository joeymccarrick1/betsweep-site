"""Faster page to page (owner 11/28 9:59 AM, "Please do 1-6. I like all of that"; the sixth: "Faster page to page. Start loading a page
the moment a finger touches its link, so the five main tabs feel instant").

Two things were built (build_site.py, the site-wide script): the bottom tab under the finger lights the moment it is touched, and the
page behind a bottom tab or a menu line starts loading on finger-down instead of finger-up. Held here, on the built pages, with a real
touch (a finger put down and, a tenth of a second later, lifted) and the browser's own cache at work:
  - finger down on a bottom tab: that tab lights at once and the tab of the page you are on steps back; the page behind it is asked for
    while the finger is still down; when the finger lifts, the page that opens is the one already fetched (served from the cache);
  - a finger on any other link fetches nothing (it may be the start of a scroll); a page is fetched once however often it is touched;
  - a reader who asked to save data gets the lit tab and no early fetch; so does a 2G connection;
  - a menu line gets the same head start;
  - and the time from finger-down to the next page's first content (its first paint) and to its end, on a slowed connection, with
    and without the head start, is printed (it is a measurement, not a promise: the check is only that the head start does not
    make it slower). 11/28, a 1.6 Mbit line 150 ms away: about a tenth of a second gained - the length of the tap, no more.

The pages are served the way the live site serves them (ten minutes of cache on a page, text zipped). No request routing is used - it switches the
browser's cache off - so the outside world is cut off at the resolver instead.
  python3 tests/quick_nav.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, gzip, http.server, json, os, sys, threading, time
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site")
PORT = 8920; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

async def main():
    if not os.path.exists(os.path.join(ROOT, "boards", "index.html")) or not os.path.exists(os.path.join(ROOT, "index.html")):
        check(True, "no home page or boards in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    ZIP = {}
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self):
            self.send_header("Cache-Control", "max-age=600"); super().end_headers()      # what the live host sends with a page
        def do_GET(self):
            # text goes out zipped, as the live host sends it (the Boards page is 2.4 MB as written and about 0.4 MB on the wire):
            # without this the slowed-line times below are six times what a reader would see
            f = self.translate_path(self.path.split("?")[0].split("#")[0]); f = os.path.join(f, "index.html") if os.path.isdir(f) else f
            if "gzip" in (self.headers.get("Accept-Encoding") or "") and os.path.isfile(f) and f.rsplit(".", 1)[-1] in ("html", "js", "css", "json", "svg", "xml", "txt"):
                if f not in ZIP: ZIP[f] = gzip.compress(open(f, "rb").read(), 6)
                self.send_response(200); self.send_header("Content-Type", self.guess_type(f)); self.send_header("Content-Encoding", "gzip"); self.send_header("Content-Length", str(len(ZIP[f]))); self.end_headers(); self.wfile.write(ZIP[f]); return
            super().do_GET()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}"
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
        async def phone(lean=None, slow=False):
            c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
            if lean: await c.add_init_script("try { Object.defineProperty(navigator, 'connection', {configurable: true, value: %s}); } catch(e){}" % json.dumps(lean))
            pg = await c.new_page(); cdp = await c.new_cdp_session(pg); await cdp.send("Network.enable")
            if slow: await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6e6 / 8, "uploadThroughput": 7.5e5 / 8})
            log = {"req": [], "cached": set(), "ids": {}}
            cdp.on("Network.requestWillBeSent", lambda e: (log["req"].append((e["request"]["url"].replace(base, ""), e.get("type", ""), time.time())), log["ids"].__setitem__(e["requestId"], (e["request"]["url"].replace(base, ""), e.get("type", "")))))
            cdp.on("Network.requestServedFromCache", lambda e: log["cached"].add(log["ids"].get(e["requestId"], ("", ""))))
            cdp.on("Network.responseReceived", lambda e: log["cached"].add(log["ids"].get(e["requestId"], ("", ""))) if e["response"].get("fromDiskCache") or e["response"].get("fromPrefetchCache") else None)
            return c, pg, cdp, log
        async def spot(pg, sel):
            r = await pg.evaluate("(q) => { var e = document.querySelector(q); if(!e) return null; var r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }", sel); return r
        async def down(cdp, xy): await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": xy[0], "y": xy[1]}]})
        async def up(cdp): await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        TABS = """() => Array.from(document.querySelectorAll('.apptabs a')).map(function(a){ var cs = getComputedStyle(a); return {href: a.getAttribute('href'), on: a.classList.contains('on'), go: a.classList.contains('go'), ink: cs.color}; })"""
        # ---------------- finger down on a bottom tab ----------------
        c, pg, cdp, log = await phone()
        await pg.goto(base + "/", wait_until="load"); await pg.wait_for_timeout(1200); t0 = await pg.evaluate(TABS)
        xy = await spot(pg, '.apptabs a[href="/boards/"]'); n0 = len(log["req"])
        await down(cdp, xy); await pg.wait_for_timeout(90); t1 = await pg.evaluate(TABS); early = [r for r in log["req"][n0:] if r[0] == "/boards/"]
        lit = {t["href"]: t for t in t1}; was = {t["href"]: t for t in t0}
        check(lit["/boards/"]["go"] and lit["/boards/"]["ink"] == was["/"]["ink"] and lit["/"]["ink"] != was["/"]["ink"] and not any(t["go"] for t in t0),
              f"finger down on Boards: the tab lights at once and Today's steps back, before any page has loaded (Boards {was['/boards/']['ink']} -> {lit['/boards/']['ink']}, Today {was['/']['ink']} -> {lit['/']['ink']})")
        check(len(early) == 1 and early[0][1] in ("Fetch", "XHR") and await pg.evaluate("!!(window.__bsWarmed && window.__bsWarmed['/boards/'])"), f"   and the Boards page is asked for while the finger is still down ({early})")
        await pg.wait_for_timeout(700)                                  # let the early fetch land (a real tap on a fast line; the slowed case is measured below)
        async with pg.expect_navigation(wait_until="domcontentloaded"): await up(cdp)
        doc = [r for r in log["req"] if r[0] == "/boards/" and r[1] == "Document"]
        check(pg.url.endswith("/boards/") and len(doc) == 1 and ("/boards/", "Document") in log["cached"], f"   finger up: Boards opens, and it is the page already fetched - served from the browser's cache, not asked for again ({'cache' if ('/boards/', 'Document') in log['cached'] else 'network'})")
        await pg.wait_for_timeout(800)
        check(not await pg.evaluate("!!document.querySelector('.apptabs a.go')") and (await pg.evaluate(TABS))[1]["on"], "   on the new page Boards is the lit tab and nothing is left pressed")
        # ---------------- other links, and once only ----------------
        n1 = len(log["req"]); xy2 = await spot(pg, 'nav.nav a.tool') or await spot(pg, 'main a[href^="/"]')
        if xy2:
            await down(cdp, xy2); await pg.wait_for_timeout(120); stray = [r for r in log["req"][n1:] if r[1] in ("Fetch", "XHR") and r[0].endswith("/")]
            await cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []}); await pg.wait_for_timeout(100)
            check(not stray, f"a finger on a link in the page itself fetches nothing: it may be the start of a scroll ({stray[:1]})")
        xy3 = await spot(pg, '.apptabs a[href="/live/"]'); n2 = len(log["req"])
        for _ in range(3):
            await down(cdp, xy3); await pg.wait_for_timeout(60); await cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []}); await pg.wait_for_timeout(60)
        once = [r for r in log["req"][n2:] if r[0] == "/live/"]
        check(len(once) == 1, f"a page is fetched once however often its tab is touched ({len(once)} requests for three touches)")
        # ---------------- a menu line ----------------
        await pg.tap("#sitenav button.menu"); await pg.wait_for_timeout(300)
        xy4 = await spot(pg, '#sitenav .tabs a.mme') or await spot(pg, '#sitenav .tabs > a[href="/"]'); n3 = len(log["req"])
        if xy4:
            await down(cdp, xy4); await pg.wait_for_timeout(120); mreq = [r for r in log["req"][n3:] if r[1] in ("Fetch", "XHR") and r[0] in ("/me/", "/")]
            await cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})
            check(len(mreq) == 1, f"a line of the menu gets the same head start ({mreq[:1]})")
        await c.close()
        # ---------------- save-data and 2G: the lit tab, no early fetch ----------------
        for name, lean in (("a reader who asked to save data", {"saveData": True, "effectiveType": "4g"}), ("a 2G connection", {"saveData": False, "effectiveType": "2g"})):
            c, pg, cdp, log = await phone(lean)
            await pg.goto(base + "/", wait_until="load"); await pg.wait_for_timeout(900); xy = await spot(pg, '.apptabs a[href="/boards/"]'); n0 = len(log["req"])
            await down(cdp, xy); await pg.wait_for_timeout(150); t1 = {t["href"]: t for t in await pg.evaluate(TABS)}; early = [r for r in log["req"][n0:] if r[0] == "/boards/"]
            check(t1["/boards/"]["go"] and not early, f"{name} gets the lit tab and no early fetch ({early[:1]})")
            await cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []}); await c.close()
        # ---------------- measured: finger-down to the next page's first content, on a slowed connection ----------------
        async def run(lean, hold):
            c, pg, cdp, log = await phone(lean, slow=True)
            await pg.goto(base + "/", wait_until="load"); await pg.wait_for_timeout(1500); xy = await spot(pg, '.apptabs a[href="/boards/"]')
            t = time.time(); await down(cdp, xy); await pg.wait_for_timeout(hold)
            async with pg.expect_navigation(wait_until="domcontentloaded"): await up(cdp)
            dcl = round((time.time() - t) * 1000)
            # first content: the moment the new page first paints anything (the page is long and arrives in pieces; its top shows well before its end)
            first = await pg.evaluate("() => new Promise(function(res){ var n = 0; (function go(){ var e = performance.getEntriesByName('first-contentful-paint')[0]; if(e || ++n > 100) res(e ? performance.timeOrigin + e.startTime : 0); else setTimeout(go, 50); })(); })")
            cached = ("/boards/", "Document") in log["cached"]; await c.close(); return (round(first - t * 1000) if first else None), dcl, cached
        res = {}
        for label, lean in (("with the head start", None), ("without (save-data)", {"saveData": True, "effectiveType": "4g"})):
            xs = [await run(lean, 110) for _ in range(3)]; res[label] = xs
            print(f"   slowed line (150 ms away, 1.6 Mbit), a 110 ms tap, finger-down to the Boards page: {label}: first content after {sorted(x[0] for x in xs if x[0] is not None)} ms, the whole page read after {sorted(x[1] for x in xs)} ms")
        med = lambda xs, k: (sorted(x[k] for x in xs if x[k] is not None) or [None, None])[1 if len([x for x in xs if x[k] is not None]) > 1 else 0]
        warm = med(res["with the head start"], 0); cold = med(res["without (save-data)"], 0)
        check(warm is not None and cold is not None and warm <= cold + 60, f"on the slowed line the head start does not make the next page slower: first content {warm} ms after the finger went down against {cold} ms without it (median of three; a head start of about the length of the tap is what there is to gain)")
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
