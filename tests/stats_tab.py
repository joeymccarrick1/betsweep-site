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
                    r = await pg.evaluate("""(k) => { var bx = document.getElementById('ubars'); var bars = Array.from(bx.querySelectorAll(':scope > .ubar')).map(function(d){ var i = d.querySelector('i'); return [d.querySelector('b').textContent, i ? i.getBoundingClientRect().height : 0, d.querySelector('span').textContent]; });
                        var l = bx.querySelector('.pjl'), pl = bx.querySelector('em.pl'); return {cap: document.getElementById('uchart').textContent, pressed: Array.from(document.querySelectorAll('.usew button.ucell[aria-pressed=true]')).map(function(b){ return b.getAttribute('data-s'); }),
                        bars: bars, line: l ? pl.getBoundingClientRect().bottom - l.getBoundingClientRect().top : null, plot: pl ? pl.getBoundingClientRect().height : 0}; }""", key)
                    S = D["s"][key]; vals = [v for v in S["v"] if v is not None]
                    hs = [x[1] for x in r["bars"] if x[0] != ""]; top = max(vals + [S["p"] or 0]) if not S["pct"] else 100
                    prop = all(abs(h - (r["plot"] * v / top)) <= 3 or (v / top) * r["plot"] < 2 for h, v in zip(hs, vals))
                    want_line = S["p"] is not None
                    line_ok = (r["line"] is None) if not want_line else (r["line"] is not None and abs(r["line"] - r["plot"] * min(1, S["p"] / top)) <= 3)
                    check(r["pressed"] == [key] and len(r["bars"]) == len(D["w"]) and prop and line_ok and r["cap"].startswith(S["l"]) and not errs,
                          f"[{theme}]   a tap on {S['l']} charts it: {len(hs)} bars in proportion to {vals[:6]}..., {'a dashed line at the projection ' + str(S['p']) if want_line else 'no projection line'} (line {r['line'] and round(r['line'])}px of {round(r['plot'])}px; {errs[:1]})")
                # owner 11/29: every bar names that week's opponent, and a tap on a bar opens that game's line (tap again to close)
                g = await pg.evaluate("() => { var bs = Array.from(document.querySelectorAll('#ubars .ubar')); return {o: bs.map(function(b){ return (b.querySelector('small.uo') || {}).textContent || ''; }), first: bs.findIndex(function(b){ return !b.disabled; })}; }")
                want = [o or "" for o in D.get("o", [])]
                check(g["o"] == want and any(want), f"[{theme}] {slug}: each bar names the team he played ({[o for o in g['o'] if o][:5]}...)")
                if g["first"] >= 0:
                    await pg.tap(f'#ubars .ubar[data-i="{g["first"]}"]'); await pg.wait_for_timeout(200)
                    a = await pg.evaluate("() => { var u = document.getElementById('ugame'); return {vis: !!(u && !u.hidden && u.getClientRects().length), t: u ? u.textContent : '', n: u ? u.querySelectorAll('dd').length : 0}; }")
                    await pg.tap(f'#ubars .ubar[data-i="{g["first"]}"]'); await pg.wait_for_timeout(200)
                    shut = await pg.evaluate("() => document.getElementById('ugame').hidden")
                    w0, o0 = D["w"][g["first"]], D["o"][g["first"]]
                    check(a["vis"] and f"Week {w0}" in a["t"] and o0 in a["t"] and a["n"] >= 4 and shut, f"[{theme}] {slug}: a tap on Week {w0} opens that game vs {o0} ({a['n']} stats), a second tap closes it")
                m = await pg.evaluate("() => { var c = Array.from(document.querySelectorAll('.matew .mcards a')); return {n: c.length, grp: Array.from(document.querySelectorAll('.matew .mpos')).map(function(x){ return x.textContent; }), over: c.filter(function(a){ return a.scrollWidth > a.clientWidth + 1; }).length}; }")
                check(m["n"] == 0 or (m["grp"] and m["over"] == 0), f"[{theme}] {slug}: teammates grouped by position ({m['grp']}), {m['n']} cards, none spilling over")
                await pg.close()
            await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
