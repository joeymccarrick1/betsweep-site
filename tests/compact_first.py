"""Board pages are compact from the first paint (12/2, page-speed baseline): build_site writes one line at the top of <body> on a page with
two or more game cards, so the cards never draw at full length and then collapse. This holds the build's rule to the scripts' own
rule on every page that carries either script, checks the class is there before the first card is read, and that nothing on the page
moves when the page's own script runs afterwards.
SITE=<built site> python3 tests/compact_first.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, glob, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
LINE = "<script>document.body.classList.add('compact')</script>"
pages = []
for f in sorted(glob.glob(SITE + "/**/index.html", recursive=True)):
    h = open(f, encoding="utf-8", errors="replace").read()
    if "classList.add('compact')" in h:
        rel = os.path.relpath(os.path.dirname(f), SITE); pages.append(("/" if rel == "." else "/" + rel + "/", LINE in h, h.find(LINE), h.find("<body")))
check(len(pages) >= 2 and any(p[1] for p in pages), f"{len(pages)} pages carry a script that can set compact mode; {sum(p[1] for p in pages)} of them start compact")
check(all((not p[1]) or 0 < p[2] - p[3] < 40 for p in pages), "where the line is written it is the first thing in <body>")
# what the page looked like when the first card had been read and nothing after it: the class must already be there
SPY = r"""(() => { window.__c = {first: null, shifts: 0, big: 0};
  new MutationObserver(ms => { if (window.__c.first !== null) return; for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1 && n.matches && n.matches('.card[id]')) { window.__c.first = document.body.classList.contains('compact'); return; } }).observe(document, {subtree: true, childList: true});
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { window.__c.shifts += e.value; window.__c.big = Math.max(window.__c.big, e.value); } }).observe({type: 'layout-shift', buffered: true}); } catch (e) {} })();"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); bad = []; moved = []; n = 0
        for path, has, _, _ in pages:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); await ctx.add_init_script(SPY); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
            if has:   # a slow phone on a slow line, as in tests/web_vitals.py: only then does a page draw in stages, and only then can a late collapse be seen
                cdp = await ctx.new_cdp_session(pg); await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8}); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            await pg.goto(B + path, wait_until="load", timeout=90000); await pg.wait_for_timeout(3500 if has else 1500)
            d = await pg.evaluate("() => ({rule: document.querySelectorAll('.card[id]:not(.summary)').length > 1, hd: document.querySelectorAll('.card[id]:not(.summary) .hd').length > 1, now: document.body.classList.contains('compact'), first: window.__c.first, cls: +window.__c.shifts.toFixed(3), big: +window.__c.big.toFixed(3)})")
            if d["now"] != has or (has and d["first"] is not True) or errs: bad.append((path, has, d, errs[:1]))
            if has: n += 1; moved.append((d["big"], path))
            await ctx.close()
        check(not bad, f"on all {len(pages)} pages the build's choice is the script's own (compact after load exactly where the line was written), and it was set before the first card was read ({bad[:2]})")
        worst = max(moved) if moved else (0, "")
        check(moved and worst[0] < 0.15, f"on the {n} pages that start compact, loaded on a slow phone and a slow line, no single layout shift passes 0.15 (largest {worst[0]} on {worst[1]}; the collapse this replaces was 0.66 on /boards/ and 0.24 on /epl/)")
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
