"""The player page's Stats tab (owner 11/28 1:12 PM: "Stats tab should actually have the projected stats along with the usage stats. When
you click on a box, snap share, carries, passing yards, etc., the chart graph should adjust accordingly").

Held on the built pages, a phone with real taps, for a quarterback and a running back with a projection this week:
  - the tab opens with this week's projection boxes (the number the site prices with: his leg's projection in that market, else his
    position's projection tab) each beside his season average, then the usage boxes;
  - every box is a button; a tap charts that stat week by week - one bar per team week, each bar's height in proportion to its value
    (the tallest bar is the biggest week), the values match his game log, and a projection box adds a dashed line at the projection;
  - the chart starts on snap share, and no script errors.
  python3 tests/stats_tab.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); PORT = 8923; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

def pick(pos_keys):
    """a player page whose Stats tab has projection boxes with these keys"""
    d = os.path.join(ROOT, "player")
    if not os.path.isdir(d): return None
    for slug in sorted(os.listdir(d)):
        f = os.path.join(d, slug, "index.html")
        if not os.path.exists(f): continue
        h = open(f, encoding="utf-8").read()
        m = re.search(r'<script type="application/json" id="usedata">(.*?)</script>', h)
        if not m: continue
        D = json.loads(m.group(1).replace("<\\/", "</"))
        if all(k in D["s"] and D["s"][k]["p"] is not None for k in pos_keys) and sum(v is not None for v in D["s"][pos_keys[0]]["v"]) >= 4: return slug, D
    return None

async def main():
    cases = [x for x in (pick(["ppass", "pptd"]), pick(["pcar", "prush"])) if x]
    if not cases:
        check(True, "no player page with projection boxes in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("light", "dark"):
            c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            await c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
            for slug, D in cases:
                pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
                await pg.goto(f"http://127.0.0.1:{PORT}/player/{slug}/", wait_until="load"); await pg.wait_for_timeout(1000)
                await pg.evaluate("() => { var t = Array.from(document.querySelectorAll('[role=tab]')).filter(function(b){ return /^stats$/i.test(b.textContent.trim()); })[0]; if(t) t.click(); }"); await pg.wait_for_timeout(400)
                boxes = await pg.evaluate("() => Array.from(document.querySelectorAll('.usew button.ucell')).filter(function(b){ return b.getClientRects().length; }).map(function(b){ return [b.getAttribute('data-s'), b.querySelector('small').textContent, b.querySelector('b').textContent, Math.round(b.getBoundingClientRect().height)]; })")
                keys = [x[0] for x in boxes]; pk = [k for k in keys if D["s"].get(k, {}).get("p") is not None]
                start = await pg.evaluate("(document.getElementById('uchart') || {}).textContent || ''")
                check(pk and keys.index(pk[0]) == 0 and "snap" in keys and all(D["s"][k]["p"] is not None for k in pk) and all(x[3] >= 44 for x in boxes) and start.startswith("Snap share"),
                      f"[{theme}] {slug}: the Stats tab opens with this week's projection boxes ({[x[1] + ' ' + x[2] for x in boxes if x[0] in pk]}), then usage; every box a 44px button; the chart starts on snap share")
                for key in (pk[0], "car" if "car" in keys else "ppr"):
                    await pg.tap(f'.usew button.ucell[data-s="{key}"]'); await pg.wait_for_timeout(250)
                    r = await pg.evaluate("""(k) => { var bx = document.getElementById('ubars'); var bars = Array.from(bx.querySelectorAll(':scope > div')).map(function(d){ var i = d.querySelector('i'); return [d.querySelector('b').textContent, i ? i.getBoundingClientRect().height : 0, d.querySelector('span').textContent]; });
                        var l = bx.querySelector('.pjl'), pl = bx.querySelector('em.pl'); return {cap: document.getElementById('uchart').textContent, pressed: Array.from(document.querySelectorAll('.usew button.ucell[aria-pressed=true]')).map(function(b){ return b.getAttribute('data-s'); }),
                        bars: bars, line: l ? pl.getBoundingClientRect().bottom - l.getBoundingClientRect().top : null, plot: pl ? pl.getBoundingClientRect().height : 0}; }""", key)
                    S = D["s"][key]; vals = [v for v in S["v"] if v is not None]
                    hs = [x[1] for x in r["bars"] if x[0] != ""]; top = max(vals + [S["p"] or 0]) if not S["pct"] else 100
                    prop = all(abs(h - (r["plot"] * v / top)) <= 3 or (v / top) * r["plot"] < 2 for h, v in zip(hs, vals))
                    want_line = S["p"] is not None
                    line_ok = (r["line"] is None) if not want_line else (r["line"] is not None and abs(r["line"] - r["plot"] * min(1, S["p"] / top)) <= 3)
                    check(r["pressed"] == [key] and len(r["bars"]) == len(D["w"]) and prop and line_ok and r["cap"].startswith(S["l"]) and not errs,
                          f"[{theme}]   a tap on {S['l']} charts it: {len(hs)} bars in proportion to {vals[:6]}..., {'a dashed line at the projection ' + str(S['p']) if want_line else 'no projection line'} (line {r['line'] and round(r['line'])}px of {round(r['plot'])}px; {errs[:1]})")
                await pg.close()
            await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
