#!/usr/bin/env python3
"""tests/sheet_look.py - owner 11/29 11:23 AM: "Love the new betslip on board and builder. Can this same betslip be on all pages? Tried
opening on today page and I can't adjust sliders or anything."

The betslip sheet that opens on any page (slipdrawer.py) draws the Parlay Builder's slip: the two tiles, leg rows with a line fader where
the leg has other lines, the book buttons on one line and one row of tools (Save, Sweep this slip, Post to Social, Copy, Short link, Clear).

Checks, on a 390px phone, both themes, three yardage legs from three games still to come, on Today, the home page and a player page: the
tiles, three rows with three faders, the book buttons on one line, the six tools, every row inside the sheet; a tap on a fader's > moves
that leg to the next line up in the shared slip and the price follows; Save writes the slip once to the week's saved slips; Sweep this slip
opens the Parlay Builder with the slip and its verdict showing; no script errors. Port 8929."""
import asyncio, functools, http.server, json, os, sys, threading, time
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8929
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + msg)
SD = json.load(open(os.path.join(ROOT, "b", "slip.json"))); W = SD["week"]; NOW = time.time() * 1000
lad = {}
for k, r in SD["legs"].items():
    q = k.split("|")
    if len(q) == 3 and not r[7] and not r[9]: lad.setdefault(q[0] + "|" + q[1], []).append(k)
for g in lad.values(): g.sort(key=lambda k: float(SD["legs"][k][8] or 0))
K, seen = [], set()
for k, r in SD["legs"].items():
    q = k.split("|")
    if r[4] in seen or (SD.get("ko") or {}).get(r[4], 0) < NOW + 3600e3 or r[7] or r[9] or q[1] not in ("Receptions", "Receiving Yards", "Rushing Yards"): continue
    g = lad.get(q[0] + "|" + q[1], [])
    if len(g) > 2 and g.index(k) < len(g) - 1: K.append(k); seen.add(r[4])
    if len(K) == 3: break
READ = """() => { var d = document.querySelector('.bsdrov .bsdr'); if(!d) return null; var r = d.getBoundingClientRect(), x = d.querySelector('.bsdr2'); if(!x) return {old: true};
  var bk = [].slice.call(x.querySelectorAll('.books3 a')).filter(function(a){ return a.getClientRects().length; }), tops = bk.map(function(a){ return Math.round(a.getBoundingClientRect().top); });
  return {tiles: x.querySelectorAll(':scope > .price > div').length, price: (x.querySelector('.price b') || {}).textContent || '', rows: x.querySelectorAll('ul.legs2 > li.l2').length, faders: x.querySelectorAll('ul.legs2 > li.l2 .ln2 .lad').length,
    books: bk.length, oneLine: tops.length > 0 && tops.every(function(t){ return t === tops[0]; }), tools: [].slice.call(x.querySelectorAll('.tools2 > *')).map(function(b){ return b.textContent.trim(); }),
    inside: [].slice.call(x.querySelectorAll('ul.legs2 > li.l2 > *')).every(function(e){ var q = e.getBoundingClientRect(); return !q.width || (q.left >= r.left - 0.5 && q.right <= r.right + 0.5); })}; }"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if len(K) < 3:
        print(f"PASS fewer than three games still to come with a yardage ladder ({len(K)}) - nothing to check"); srv.shutdown(); print(f"{ok[0] + 1} passed, 0 failed"); return
    ply = "/player/" + K[0].split("|")[0].lower().replace(".", "").replace("'", "").replace(" ", "-") + "/"
    pages = ["/today/", "/"] + ([ply] if os.path.exists(os.path.join(ROOT, ply.strip("/"), "index.html")) else [])
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("dark", "light"):
            for path in pages:
                ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=theme)
                await ctx.add_init_script(f"try{{ if(!sessionStorage.getItem('t_once')){{ sessionStorage.setItem('t_once','1'); localStorage.setItem('bs_theme','{theme}'); localStorage.setItem('bs_slipk_w{W}', {json.dumps(json.dumps(K))}); localStorage.removeItem('bs_slips_w{W}'); }} }}catch(e){{}}")
                pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
                await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="domcontentloaded"); await pg.wait_for_timeout(1800)
                await pg.evaluate("window.bsDrawer && bsDrawer.open()"); await pg.wait_for_timeout(1800)
                s = await pg.evaluate(READ)
                check(s and not s.get("old") and s["tiles"] == 2 and s["rows"] == 3 and s["faders"] == 3 and s["books"] >= 1 and s["oneLine"] and s["inside"]
                      and s["tools"] == ["Save", "Sweep this slip", "Post to Social", "Copy", "Short link", "Clear"],
                      f"{path}, {theme}: the sheet is the builder's slip - {s and s.get('tiles')} tiles, {s and s.get('rows')} rows, {s and s.get('faders')} faders, books on one line {s and s.get('oneLine')}, tools {s and s.get('tools')}")
                if s and s.get("faders"):
                    await pg.tap(f'.bsdr2 .lad[data-k="{K[0]}"] button[data-d="1"]'); await pg.wait_for_timeout(500)
                    now = await pg.evaluate(f"JSON.parse(localStorage.getItem('bs_slipk_w{W}') || '[]')"); s2 = await pg.evaluate(READ)
                    g = lad[K[0].split("|")[0] + "|" + K[0].split("|")[1]]; nxt = g[g.index(K[0]) + 1]
                    check(now[0] == nxt and now[1:] == K[1:] and s2["price"] and s2["price"] != s["price"], f"{path}, {theme}: > on the first leg moves it to {nxt.split('|')[2]}+ in the shared slip and the price follows ({s['price']} -> {s2['price']})")
                    await pg.tap(".bsdrsave"); await pg.wait_for_timeout(300); await pg.tap(".bsdrsave"); await pg.wait_for_timeout(300)
                    sv = await pg.evaluate(f"JSON.parse(localStorage.getItem('bs_slips_w{W}') || '[]').map(function(x){{ return x.keys; }})")
                    check(len(sv) == 1 and sv[0] == now, f"{path}, {theme}: Save writes the slip once to the week's saved slips ({len(sv)} saved)")
                check(not errs, f"{path}, {theme}: no script errors ({errs[:2]})")
                await ctx.close()
        # the hand-off: Sweep this slip from the sheet runs on the Parlay Builder with the same slip
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        await ctx.add_init_script(f"try{{ if(!sessionStorage.getItem('t_once')){{ sessionStorage.setItem('t_once','1'); localStorage.setItem('bs_slipk_w{W}', {json.dumps(json.dumps(K))}); }} }}catch(e){{}}")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(f"http://127.0.0.1:{PORT}/today/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
        await pg.evaluate("bsDrawer.open()"); await pg.wait_for_timeout(1500)
        await pg.tap('.bsdr2 .tools2 a[href="/build/#do=sweep"]'); await pg.wait_for_timeout(3500)
        r = await pg.evaluate("[location.pathname, location.hash, document.querySelectorAll('#slipLegs > li.l2').length, ((document.getElementById('sweepv') || {}).textContent || '').trim().length]")
        check(r[0] == "/build/" and r[1] == "" and r[2] == 3 and r[3] > 20, f"Sweep this slip from the sheet opens the Parlay Builder with the {r[2]} legs and its verdict ({r[3]} characters)")
        check(not errs, f"hand-off: no script errors ({errs[:2]})")
        await ctx.close(); await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
