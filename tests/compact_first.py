"""Board pages are compact from the first paint (12/2, page-speed baseline): build_site writes one line at the top of <body> on a page with
two or more game cards, so the cards never draw at full length and then collapse. This holds the build's rule to the scripts' own
rule on every page that carries either script, checks the class is there before the first card is read, and that nothing on the page
moves when the page's own script runs afterwards.
SITE=<built site> python3 tests/compact_first.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, glob, http.server, os, re, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
LINE = "<script>document.body.classList.add('compact')"      # the line build_site writes: this alone, or this and the phone's pre-tidy class
pages = []; frozen = []
for f in sorted(glob.glob(SITE + "/**/index.html", recursive=True)):
    h = open(f, encoding="utf-8", errors="replace").read()
    if "classList.add('compact')" in h:
        rel = os.path.relpath(os.path.dirname(f), SITE); path = "/" if rel == "." else "/" + rel + "/"
        if path.startswith("/receipts/week"): frozen.append(path); continue      # a graded week's page is frozen as it was built: it is not re-written by today's build
        i = h.find(LINE); pages.append((path, i >= 0, i, h.find("<body"), "classList.add('bspre')" in h[i:i + 400] if i >= 0 else False))
check(len(pages) >= 2 and any(p[1] for p in pages), f"{len(pages)} pages carry a script that can set compact mode; {sum(p[1] for p in pages)} of them start compact, {sum(p[4] for p in pages)} pre-tidied on a phone" + (f" ({len(frozen)} frozen weekly receipts are left as built)" if frozen else ""))
check(all((not p[1]) or 0 < p[2] - p[3] < 40 for p in pages), "where the line is written it is the first thing in <body>")
# what the page looked like when the first card had been read and nothing after it: the class must already be there
SPY = r"""(() => { window.__c = {first: null, pre: null, shifts: 0, big: 0};
  new MutationObserver(ms => { if (window.__c.first !== null) return; for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1 && n.matches && n.matches('.card[id]')) { window.__c.first = document.body.classList.contains('compact'); window.__c.pre = document.body.classList.contains('bspre'); return; } }).observe(document, {subtree: true, childList: true});
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { window.__c.shifts += e.value; window.__c.big = Math.max(window.__c.big, e.value); } }).observe({type: 'layout-shift', buffered: true}); } catch (e) {} })();"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); bad = []; moved = []; n = 0; tbad = []
        for path, has, _, _, pre in pages:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); await ctx.add_init_script(SPY); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
            if has:   # a slow phone on a slow line, as in tests/web_vitals.py: only then does a page draw in stages, and only then can a late collapse be seen
                cdp = await ctx.new_cdp_session(pg); await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8}); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            await pg.goto(B + path, wait_until="load", timeout=90000); await pg.wait_for_timeout(3500 if has else 1500)
            d = await pg.evaluate("() => ({rule: document.querySelectorAll('.card[id]:not(.summary)').length > 1, hd: document.querySelectorAll('.card[id]:not(.summary) .hd').length > 1, now: document.body.classList.contains('compact'), first: window.__c.first, pre: window.__c.pre, tidied: document.querySelectorAll('section.card.bstidy').length, left: document.body.classList.contains('bspre'), cls: +window.__c.shifts.toFixed(3), big: +window.__c.big.toFixed(3)})")
            if d["now"] != has or (has and d["first"] is not True) or errs: bad.append((path, has, d, errs[:1]))
            if (d["tidied"] > 0) != pre or (pre and d["pre"] is not True) or d["left"]: tbad.append((path, pre, d["tidied"], d["pre"], d["left"]))
            if has: n += 1; moved.append((d["big"], path, pre))
            await ctx.close()
        check(not bad, f"on all {len(pages)} pages the build's choice is the script's own (compact after load exactly where the line was written), and it was set before the first card was read ({bad[:2]})")
        check(not tbad, f"the phone's tidy pass runs exactly on the pages the build marked for it, the pre-tidy class was on before the first card was read, and it is off again once the pass is done ({tbad[:2]})")
        worst = max(moved) if moved else (0, "", False); wpre = max([m for m in moved if m[2]] or [(0, "", True)])
        check(moved and worst[0] < 0.15, f"on the {n} pages that start compact, loaded on a slow phone and a slow line, no single layout shift passes 0.15 (largest {worst[0]} on {worst[1]}; the collapse this replaces was 0.66 on /boards/ and 0.24 on /epl/)")
        check(wpre[0] < 0.05, f"on the pre-tidied pages the tidy pass moves nothing a reader would see (largest shift {wpre[0]} on {wpre[1] or 'none this build'}; it was 0.10 to 0.20 on /boards/)")
        pre_pages = [p for p in pages if p[4]]
        # the pre-tidy rules against the pass itself: hold the app script back and every card must already stand where the pass will put it
        GEO = """() => { const out = {}; document.querySelectorAll('section.card[id]').forEach(c => { c.style.contentVisibility = 'visible'; }); document.querySelectorAll('section.card[id]').forEach(c => { const r = c.getBoundingClientRect();
          out[c.id] = [Math.round(r.top + scrollY), Math.round(r.height)].concat([...c.children].filter(e => e.getClientRects().length).map(e => { const q = e.getBoundingClientRect(); return e.className.split(' ')[0] + ':' + Math.round(q.top - r.top) + ':' + Math.round(q.height); })); });
          return {geo: out, pre: document.body.classList.contains('bspre'), tidied: document.querySelectorAll('section.card.bstidy').length, work: document.querySelectorAll('section.card[id] > .bestslip > .bpwork').length}; }"""
        for path in [p[0] for p in pre_pages][:2]:
            for wv in (360, 390, 430):
                G = {}
                for name in ("held", "done"):
                    ctx = await b.new_context(viewport={"width": wv, "height": 844}, is_mobile=True, has_touch=True); pg = await ctx.new_page()
                    def mk(hold):      # one parameter only: a second would be handed the request
                        async def route(r):
                            u = r.request.url
                            if not u.startswith(B) or (hold and re.search(r"/s/app-[0-9a-f]+[.]js", u)): return await r.abort()
                            await r.continue_()
                        return route
                    await pg.route("**/*", mk(name == "held")); await pg.goto(B + path, wait_until="domcontentloaded"); await pg.wait_for_timeout(1500); G[name] = await pg.evaluate(GEO); await ctx.close()
                diff = [k for k in G["done"]["geo"] if G["held"]["geo"].get(k) != G["done"]["geo"][k]]
                check(G["held"]["pre"] and G["held"]["tidied"] == 0 and G["done"]["tidied"] >= 4 and not diff, f"{path} at {wv}px: before the pass every one of {len(G['done']['geo'])} cards ({G['done']['work']} with a work fold) already stands where the pass puts it ({diff[:3]}; held pre {G['held']['pre']} tidied {G['held']['tidied']}, done tidied {G['done']['tidied']})")
        if pre_pages:
            ctx = await b.new_context(viewport={"width": 1280, "height": 900}); await ctx.add_init_script(SPY); pg = await ctx.new_page(); await pg.route(lambda u: not u.startswith(B), lambda r: r.abort()); await pg.goto(B + pre_pages[0][0], wait_until="load"); await pg.wait_for_timeout(800)
            w = await pg.evaluate("() => ({pre: window.__c.pre, left: document.body.classList.contains('bspre'), tidied: document.querySelectorAll('section.card.bstidy').length, compact: document.body.classList.contains('compact')})")
            check(w["pre"] is False and not w["left"] and w["tidied"] == 0 and w["compact"], f"on a wide screen {pre_pages[0][0]} is compact and never pre-tidied: the tidy is a phone's ({w})"); await ctx.close()
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
