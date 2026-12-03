"""Player pages, Last 10 charts: the movable line (12/3, brief: "adjustable-threshold chart"). On a phone, for every chart on the
page with the most charts: + and - move the line by its step, every bar is green exactly when its value is at or over the line, the
ticks and the "Cleared N+ in H of M" count agree with the bars, the line's label moves, and Reset brings back the chart as drawn
(FanDuel's line, or the average). No script error.   python3 tests/player_l10adj.py   (SITE=<built site>)"""
import asyncio, functools, glob, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
pages = glob.glob(os.path.join(ROOT, "player", "*", "index.html"))
best = max(pages, key=lambda f: open(f, encoding="utf-8").read().count('class="l10c" data-top'))
slug = best.split(os.sep)[-2]
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
READ = """(i) => { var f = document.querySelectorAll('figure.l10c[data-line]')[i], lis = [].slice.call(f.querySelectorAll('li[data-v]'));
  return {ct: f.querySelector('.ct').innerText.replace(/\\s+/g, ' '), lab: f.querySelector('.ln i').textContent, reset: !f.querySelector('.l10x').hidden,
    bars: lis.map(function(l){ return [parseFloat(l.dataset.v), l.className, l.querySelector('.k').textContent]; }), html: f.querySelector('.ct').innerHTML}; }"""
async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
        await pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{PORT}") else r.abort())
        await pg.goto(f"http://127.0.0.1:{PORT}/player/{slug}/", wait_until="load"); await pg.wait_for_timeout(800)
        t = pg.locator("text=Last 10").first
        if await t.count(): await t.click(); await pg.wait_for_timeout(300)
        n = await pg.evaluate("() => document.querySelectorAll('figure.l10c[data-line]').length"); good = 0; bad = []
        for i in range(n):
            f = pg.locator('figure.l10c[data-line]').nth(i); d0 = await pg.evaluate(READ, i)
            step = float(await f.get_attribute("data-step")); line = float(await f.get_attribute("data-line"))
            await f.locator('.l10b[data-d="1"]').tap(); await f.locator('.l10b[data-d="1"]').tap(); await pg.wait_for_timeout(120)
            d = await pg.evaluate(READ, i); ln = float(d["lab"].rstrip("+"))
            hits = sum(1 for v, c, k in d["bars"] if v >= ln)
            ok1 = ln > line and abs((ln / step) - round(ln / step)) < 1e-6 and all((c == "ov") == (v >= ln) and k == ("✓" if v >= ln else "–") for v, c, k in d["bars"]) \
                  and f"Cleared {d['lab']} in {hits} of {len(d['bars'])} your line" in d["ct"] and d["reset"]
            for _ in range(60): await f.locator('.l10b[data-d="-1"]').tap()
            dl = await pg.evaluate(READ, i); ok2 = float(dl["lab"].rstrip("+")) == step
            await f.locator('.l10x').tap(); await pg.wait_for_timeout(120); dr = await pg.evaluate(READ, i)
            ok3 = dr["html"] == d0["html"] and not dr["reset"] and dr["lab"] == d0["lab"] and [x[1] for x in dr["bars"]] == [x[1] for x in d0["bars"]]
            if ok1 and ok2 and ok3: good += 1
            else: bad.append((i, d0["ct"][:40], ok1, ok2, ok3))
        check(n >= 3 and good == n and not errs, f"/player/{slug}/: on all {n} charts the line moves by its step, bars, ticks and count follow it, it stops at one step, and Reset restores the chart ({good} of {n}; {bad[:2]}; {errs[:1]})")
        await b.close()
    print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(run())
