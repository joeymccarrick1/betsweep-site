#!/usr/bin/env python3
"""tests/slip_look.py - owner 11/28 9:12 PM: "I want the betslip to look consistent on all pages ... The betslip on the parlay builder had
way too much scrolling." The Parlay Builder's slip and a board's slip are drawn the betslip sheet's way (template.html SLIP2 CSS): two tiles
(FanDuel price, the model's chance), the legs, the book buttons in one row, one row of tools; the extras fold under one-line headers.

Checks, on a 390px phone, three legs in the shared slip, both themes: the Builder keeps every tool (Save, Sweep this slip, Post to Social,
Copy, Short link, Clear, the per-leg faders, the target-price fader); the two tiles; the three book buttons on one line; the extras folded
(More numbers, Build a slip for me, Saved slips, How the slip is priced); the whole sheet under 1,600px tall (it was ~3,100); a board's slip
shows the same tiles, rows, book line and tools; no script errors. Port 8927."""
import asyncio, functools, http.server, json, os, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8927
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + msg)
SD = json.load(open(os.path.join(ROOT, "b", "slip.json"))); W = SD.get("week")
KO = SD.get("ko") or {}
import time
NOW = time.time() * 1000
ladder = {}
for k in SD["legs"]:
    q = k.split("|"); ladder.setdefault(q[0] + "|" + q[1], []).append(k)
games = sorted({r[4] for r in SD["legs"].values() if KO.get(r[4], 0) > NOW + 3600e3})
K = []
for g in games:
    c = [k for k, r in SD["legs"].items() if r[4] == g and not r[9] and k.split("|")[1] in ("Receiving Yards", "Rushing Yards", "Passing Yards", "Receptions") and len(ladder[k.split("|")[0] + "|" + k.split("|")[1]]) > 2 and k.split("|")[0] not in {x.split("|")[0] for x in K}]
    if c: K.append(c[0])
    if len(K) == 3: break
READ = """(sel) => { var p = document.querySelector(sel), q = function(s){ return p ? p.querySelector(s) : null; }, tiles = q('.price') ? q('.price').children : [];
  var bk = p ? [].slice.call(p.querySelectorAll(':scope > .acts.books3 a.fd')).filter(function(a){ return a.offsetParent; }) : [], tops = bk.map(function(a){ return Math.round(a.getBoundingClientRect().top); });
  return {tiles: tiles.length, t0: tiles[0] ? tiles[0].querySelector('small').textContent : '', t1: tiles[1] ? tiles[1].querySelector('small').textContent : '',
    rows: p ? p.querySelectorAll('ul.legs2 > li.l2').length : 0, faders: p ? p.querySelectorAll('ul.legs2 > li.l2 .ln2').length : 0, books: bk.length, oneLine: tops.length > 0 && tops.every(function(t){ return t === tops[0]; }),
    tools: p ? [].slice.call(p.querySelectorAll(':scope > .acts.tools2 > *')).map(function(b){ return b.id; }) : [],
    folds: p ? [].slice.call(p.querySelectorAll(':scope > details.more2')).map(function(d){ return [d.querySelector('summary b').textContent.trim(), d.open]; }) : [],
    tgt: !!q('.tgt input[type=range]'), h: p ? (p.closest('.slipwrap') || p).scrollHeight : 0}; }"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    # 11/29: late on a game day fewer than three games may be left to play - two legs check the same things
    check(len(K) >= 1, f"{len(K)} legs with ladders from {len(K)} games still to play ({K})")   # Monday night: one game left
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("dark", "light"):
            c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme=theme)
            await c.add_init_script("try{localStorage.setItem('bs_theme','%s');localStorage.setItem('bs_slipk_w%s', %s)}catch(e){}" % (theme, W, json.dumps(json.dumps(K))))
            pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(f"http://127.0.0.1:{PORT}/build/#slip"); await pg.wait_for_timeout(2500)
            s = await pg.evaluate(READ, ".panel.slip")
            check(s["tiles"] == 2 and s["t0"] == "FanDuel price" and s["t1"] == "Model", f"[{theme}] builder: two tiles, the FanDuel price and the model's chance ({s['t0']!r}, {s['t1']!r})")
            check(s["rows"] == len(K) and s["faders"] == len(K) and s["tgt"], f"[{theme}] builder: {len(K)} leg rows, each with its line fader, and the target-price fader ({s['rows']}, {s['faders']}, {s['tgt']})")
            check(s["books"] >= 1 and s["oneLine"], f"[{theme}] builder: the book buttons sit on one line ({s['books']})")
            check(all(x in s["tools"] for x in ("savesl", "sweepbtn", "postsl", "copy", "shortl", "clear")), f"[{theme}] builder: every tool is kept - Save, Sweep this slip, Post to Social, Copy, Short link, Clear ({s['tools']})")
            check([f[0] for f in s["folds"]] == ["More numbers", "Build a slip for me", "Saved slips", "How the slip is priced"] and not any(f[1] for f in s["folds"]), f"[{theme}] builder: the extras fold away ({s['folds']})")
            check(0 < s["h"] < 1600, f"[{theme}] builder: the whole slip is under 1,600px on a phone ({s['h']}px; it was ~3,100)")
            await pg.goto(f"http://127.0.0.1:{PORT}/boards/"); await pg.wait_for_timeout(2500)
            try: await pg.tap("#bslipbar"); await pg.wait_for_timeout(500)
            except Exception: pass
            t = await pg.evaluate(READ, "#bslip")
            check(t["tiles"] == 2 and t["t0"] == s["t0"] and t["t1"] == s["t1"] and t["rows"] == len(K) and t["oneLine"] and "bslipSave" in t["tools"] and "postsl" in t["tools"] and not errs,
                  f"[{theme}] a board's slip looks the same: the tiles, the rows, the book line, Save and Post ({t['tiles']}, {t['rows']}, {t['tools']}; {errs[:1]})")
            await c.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
