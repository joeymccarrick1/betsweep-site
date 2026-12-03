"""Live's data in two files (12/3, owner: "As long as the live page still functions the same then go for it").
window.__LV carries what the first draw needs; window.__LV2 (named by window.__LVM) the untracked legs, which only saved slips, imports,
the week log and a game's drill-down read. This test holds:
  - with nothing saved for the week, the page draws before the second file arrives, and merges it when it does (every leg counted);
  - with a saved slip holding one of those legs, the page waits for the second file and then draws the slip with that leg named,
    exactly as a page with one data file does;
  - a slip imported after the merge finds a leg from the second file;
  - if the second file never comes, the page still starts (within 6 s), with no script error.
python3 tests/live_split.py     (SITE=<built site>; default ./site)"""
import asyncio, functools, http.server, json, os, re, socket, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lvdata
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
html = open(os.path.join(ROOT, "live", "index.html"), encoding="utf-8").read()
if "window.__LVM" not in html: print("SKIP this build's Live page is one file"); sys.exit(0)
main = re.search(r'<script src="/live/(data-[0-9a-f]+\.js)"', html).group(1); more = re.search(r'window\.__LVM = "/live/(data-[0-9a-f]+\.js)"', html).group(1)
src = open(os.path.join(ROOT, "live", main), encoding="utf-8").read(); D = json.loads(src[src.index("{"):].rstrip().rstrip(";")); X = lvdata.extra(ROOT)
check(main != more and "extra" not in D and len(X) == D.get("xn") and len(X) > 100, f"two files: the first has {len(D['legs'])} tracked legs and no others, the second the {len(X)} the first counts")
leg = next(l for l in X if not l.get("gl") and l.get("pl") and l.get("m") in ("Receiving Yards", "Rushing Yards", "Receptions"))
key = f'{leg["pl"]}|{leg["m"]}|{round(leg.get("ln") or 1)}'
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}"

async def page(b, delay_ms, slips=None, fail=False):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
    if slips is not None: await ctx.add_init_script(f"try{{localStorage.setItem('bs_slips_w{D['week']}', {json.dumps(json.dumps(slips))});}}catch(e){{}}")
    async def gate(route, req):
        u = req.url
        if not u.startswith(BASE): return await route.abort()
        if u.endswith("/live/" + more):
            if fail: return await route.fulfill(status=404, body="")
            await asyncio.sleep(delay_ms / 1000)
        await route.continue_()
    await ctx.route("**/*", gate); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    await pg.goto(BASE + "/live/", wait_until="domcontentloaded"); return ctx, pg, errs

READ = "() => ({cards: document.querySelectorAll('#lv section').length, merged: !!window.__LV.__more, extra: (window.__LV.extra || []).length, text: (document.getElementById('lv') || {}).innerText || ''})"
async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg, errs = await page(b, 3000); await pg.wait_for_timeout(1200); a = await pg.evaluate(READ)
        check(a["cards"] > 0 and not a["merged"], f"nothing saved: the page is drawn ({a['cards']} cards) while the second file is still on its way")
        await pg.wait_for_timeout(3500); a2 = await pg.evaluate(READ)
        check(a2["merged"] and a2["extra"] == len(X) and a2["cards"] >= a["cards"] and not errs, f"and merges it when it lands ({a2['extra']} legs), no script error {errs[:1]}")
        # an import after the merge finds a leg from the second file
        await pg.evaluate("() => document.getElementById('impopen').click()"); await pg.fill("#imptxt", f'{leg["pl"]} {round(leg.get("ln") or 1)}+ {leg["m"].lower()}'); await pg.wait_for_timeout(800)
        imp = await pg.evaluate("() => document.getElementById('implist').innerText")
        check(leg["pl"].split()[-1] in imp and "no match" not in imp.lower(), f"an import typed after the merge finds {leg['pl']} {leg['m']} ({imp.strip()[:90]!r})")
        await ctx.close()
        slip = [{"id": "t1", "name": "Split test", "keys": [key]}]
        ctx, pg, errs = await page(b, 2500, slips=slip); await pg.wait_for_timeout(1200); w = await pg.evaluate(READ)
        check(w["cards"] == 0 and not w["merged"], f"a saved slip holds a leg from the second file: the page waits for it before drawing ({w['cards']} cards after 1.2 s)")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => { var h = document.querySelector('#lv .hubb[data-hub=\"__slips\"]'); if(h && h.getAttribute('aria-pressed') !== 'true') h.click(); }"); await pg.wait_for_timeout(500)
        w2 = await pg.evaluate(READ)
        pc = f"pregame {round(leg['p'] * 100)}%"
        check(w2["merged"] and w2["cards"] > 0 and "1 leg · 0 hit · 1 open" in w2["text"] and pc in w2["text"] and not errs, f"then draws the slip with {leg['pl']}'s leg found ({pc}), as before the split {errs[:1]} ({w2['cards']} cards, {w2['text'][:160]!r})")
        await ctx.close()
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, service_workers="block")
        await ctx2.add_init_script(f"try{{localStorage.setItem('bs_slips_w{D['week']}', {json.dumps(json.dumps(slip))});}}catch(e){{}}")
        whole = "window.__LV = " + json.dumps(dict(D, extra=X), separators=(",", ":")) + ";"
        async def g2(route, req):
            if not req.url.startswith(BASE): return await route.abort()
            if req.url.endswith("/live/" + main): return await route.fulfill(status=200, content_type="application/javascript", body=whole)
            await route.continue_()
        await ctx2.route("**/*", g2); pg2 = await ctx2.new_page(); await pg2.goto(BASE + "/live/", wait_until="domcontentloaded"); await pg2.wait_for_timeout(2500)
        await pg2.evaluate("() => { var h = document.querySelector('#lv .hubb[data-hub=\"__slips\"]'); if(h && h.getAttribute('aria-pressed') !== 'true') h.click(); }"); await pg2.wait_for_timeout(500)
        t_whole = await pg2.evaluate("() => (Array.from(document.querySelectorAll('#lv .slipcard')).map(function(s){ return s.innerText; }).join('|'))")
        ctx, pg, errs = await page(b, 0, slips=slip); await pg.wait_for_timeout(2500)
        await pg.evaluate("() => { var h = document.querySelector('#lv .hubb[data-hub=\"__slips\"]'); if(h && h.getAttribute('aria-pressed') !== 'true') h.click(); }"); await pg.wait_for_timeout(500)
        t_split = await pg.evaluate("() => (Array.from(document.querySelectorAll('#lv .slipcard')).map(function(s){ return s.innerText; }).join('|'))")
        norm = lambda t: re.sub(r"\d+ (sec|min)s? ago|\s+", " ", t).strip()
        check(t_split and norm(t_split) == norm(t_whole), f"the slip card reads the same from two files as from one ({len(t_split)} characters)")
        await ctx.close(); await ctx2.close()
        ctx, pg, errs = await page(b, 0, slips=slip, fail=True); await pg.wait_for_timeout(7500); f = await pg.evaluate(READ)
        check(f["cards"] > 0 and not errs, f"if the second file never comes, the page still starts ({f['cards']} cards after 7.5 s), no script error {errs[:1]}")
        await ctx.close(); await b.close()
    print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(run())
