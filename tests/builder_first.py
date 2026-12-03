"""builder_first.py - the Parlay Builder's first screen, written into the page at build time (first_screen.py).

What it holds the page to, at phone and desktop width, with the data file held back two seconds (a slow line):
  - before the script is in: the games are on screen as folded cards, the best-legs strip has cards, the market row is there
  - when the script takes over: nothing moves (the strips and the games list sit where they sat), the first copy is gone, no id
    is on the page twice, and the cards are the script's own (a game opens, a leg adds)
  - a tap made on the first copy is not lost: a game header, a best-legs card's Add, a market button - each is pressed for real
    once the script is up; a tap older than ten seconds is dropped
  - a returning visitor's slip is drawn over the first copy as before
A page built without the step (no Chromium at build) has no first copy: the test says so and passes on what is left to check.

  SITE=<built site> python3 tests/builder_first.py
"""
import asyncio, functools, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)

POS = """()=>{var o={};['.top','#games','.grid','.slipwrap'].forEach(function(s){var e=document.querySelector(s);if(e){var r=e.getBoundingClientRect();o[s]=Math.round(r.top)}});
  var st=document.querySelectorAll('#bqhold > section, #bq, #mkf');o.strips=[].map.call(st,function(e){var r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.height)]});
  var c=document.querySelector('#games .gcard');o.card=c?[Math.round(c.getBoundingClientRect().top),Math.round(c.getBoundingClientRect().height)]:null;return o}"""

def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv, f"http://127.0.0.1:{port}"

async def page(b, base, w, hold=2.0, init=None):
    ctx = await b.new_context(viewport={"width": w, "height": 844}, service_workers="block")
    if init: await ctx.add_init_script(init)
    pg = await ctx.new_page(); pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)[:200]))
    async def rt(r):
        u = r.request.url
        if not u.startswith(base): await r.abort()
        elif "/build/data-" in u: await asyncio.sleep(hold); await r.continue_()
        else: await r.continue_()
    await pg.route("**/*", rt)
    await pg.goto(base + "/build/", wait_until="commit")
    return ctx, pg

async def up(pg):
    await pg.wait_for_function("window.__bsUp === 1 || (window.__BS && document.getElementById('bq'))", timeout=30000); await pg.wait_for_timeout(500)

async def main():
    html = open(os.path.join(SITE, "build", "index.html"), encoding="utf-8").read()
    first = "<!--bs:first-->" in html
    if not first: print("builder_first: this page was built without the first screen (first_screen.py skipped); checking the page still draws")
    srv, base = serve(SITE)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (390, 1280):
            ctx, pg = await page(b, base, w)
            if first:
                await pg.wait_for_selector("#games .gcard", timeout=8000)
                pre = await pg.evaluate(POS)
                n = await pg.evaluate("[document.querySelectorAll('#games .gcard').length, document.querySelectorAll('#bqhold .bqc').length, document.querySelectorAll('#bqhold button[data-mk],#bqhold button[data-td]').length, !!window.__BS, document.querySelectorAll('#games .ghd[aria-expanded=\"true\"]').length]")
                ck(n[0] >= 1 and not n[3], f"{w}: games are on screen before the data file is in ({n})")
                ck(n[1] >= 2, f"{w}: the best-legs strip has cards before the data file is in ({n[1]})")
                ck(n[2] >= 3, f"{w}: the market row is there before the data file is in ({n[2]})")
                ck(n[4] == 0, f"{w}: every game is folded in the first copy")
            await up(pg)
            post = await pg.evaluate(POS)
            if first:
                for k in ("#games", ".grid", "strips", "card", ".top"):
                    ck(pre.get(k) == post.get(k), f"{w}: {k} did not move when the script took over ({pre.get(k)} -> {post.get(k)})")
                ck(n[0] == await pg.evaluate("document.querySelectorAll('#games .gcard').length"), f"{w}: the same number of game cards after")
            st = await pg.evaluate("""()=>{var ids={},dup=[];[].forEach.call(document.querySelectorAll('[id]'),function(e){if(ids[e.id])dup.push(e.id);ids[e.id]=1});
              return {hold:!!document.getElementById('bqhold'), dup:dup.slice(0,5), mark:document.getElementById('games').innerHTML.indexOf('bs:first')>=0, bqc:document.querySelectorAll('#bq .bqc').length}}""")
            ck(not st["hold"], f"{w}: the first copy of the strips is gone"); ck(not st["dup"], f"{w}: no id twice on the page ({st['dup']})")
            ck(not st["mark"], f"{w}: the games list is the script's own"); ck(st["bqc"] >= 2, f"{w}: the script's strip has its cards ({st['bqc']})")
            await pg.click("#games .ghd"); await pg.wait_for_timeout(300)
            ck(await pg.evaluate("document.querySelector('#games .ghd').getAttribute('aria-expanded')") == "true", f"{w}: a game opens after")
            ck(not pg._errs, f"{w}: no script error ({pg._errs[:2]})")
            await ctx.close()
        if first:
            # taps on the first copy
            async def tap(sel, after, what, hold=2.0, age=None):
                ctx, pg = await page(b, base, 390, hold=hold)
                await pg.wait_for_selector(sel, timeout=8000)
                await pg.evaluate("s => document.querySelector(s).scrollIntoView({block:'center'})", sel); await pg.click(sel)
                noted = await pg.evaluate("window.__bsTap ? window.__bsTap.q : ''")
                ck(bool(noted) and not await pg.evaluate("!!window.__BS"), f"tap: {what} - noted before the script was in ({noted})")
                if age: await pg.evaluate("a => { window.__bsTap.at -= a }", age)
                await up(pg); await pg.wait_for_timeout(400)
                r = await pg.evaluate(after); await ctx.close(); return r
            g = await tap("#games .ghd", "document.querySelector('#games .ghd').getAttribute('aria-expanded')", "a game header")
            ck(g == "true", f"tap: the game tapped on the first copy is open once the script is up ({g})")
            a = await tap("#bqhold .bqc button[data-i]", "[document.querySelectorAll('#slipLegs li[data-i], #slipLegs .sl, #slipLegs li').length, (document.querySelector('#bq .bqc.on')||{}).className||'', JSON.stringify(localStorage.getItem('bs_slip')||localStorage.getItem('bsSlip')||'')]", "Add on a best-legs card")
            ck("on" in a[1].split(), f"tap: the leg added on the first copy is in the slip once the script is up ({a})")
            m = await tap("#bqhold button[data-mk]", "(function(){var x=document.querySelector('#mkf button[aria-pressed=\"true\"], #mkdock button[aria-pressed=\"true\"]');return x?x.textContent:''})()", "a market button")
            ck(bool(m), f"tap: the market tapped on the first copy is pressed once the script is up ({m!r})")
            o = await tap("#games .ghd", "document.querySelector('#games .ghd').getAttribute('aria-expanded')", "an old tap", age=11000)
            ck(o == "false", f"tap: a tap older than ten seconds is dropped ({o})")
            # a second game, not the first: the right one opens
            g2 = await tap("#games .gcard:nth-of-type(3) .ghd", "[].map.call(document.querySelectorAll('#games .ghd'),function(x){return x.getAttribute('aria-expanded')}).join(',')", "the third game's header")
            ck(g2.split(",")[2] == "true" and g2.count("true") == 1, f"tap: the third game, and only it, opens ({g2[:60]})")
        # a returning visitor with a leg in the slip
        ctx, pg = await page(b, base, 390, hold=0.5); await up(pg)
        await pg.evaluate("document.querySelector('#bq .bqc button[data-i]').click()"); await pg.wait_for_timeout(300)
        keys = await pg.evaluate("Object.keys(localStorage).filter(function(k){return /slip/i.test(k)}).map(function(k){return [k, localStorage.getItem(k)]})")
        await ctx.close()
        init = "try{" + "".join(f"localStorage.setItem({k!r},{v!r});" for k, v in keys) + "}catch(e){}"
        ctx, pg = await page(b, base, 390, hold=1.5, init=init); await up(pg)
        r = await pg.evaluate("[document.querySelectorAll('#bq .bqc.on').length, document.querySelectorAll('#slipLegs > li[data-i], #slipLegs > li.leg, #slipLegs > li').length, document.getElementById('slipLegs').textContent.slice(0, 60)]")
        ck(r[0] == 1 and r[1] == 1, f"returning: the stored slip is drawn over the first copy ({r}, {len(keys)} stored keys)")
        ck(not pg._errs, f"returning: no script error ({pg._errs[:2]})"); await ctx.close()
        await b.close()
    srv.shutdown()
    print(f"builder_first: {OK[0]} checks passed, {len(BAD)} failed" + ("" if first else " (no first screen in this build)"))
    sys.exit(1 if BAD else 0)

asyncio.run(main())
