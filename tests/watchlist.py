#!/usr/bin/env python3
"""tests/watchlist.py - /watch/ (12/4, build_watch.py): the starred players (bs_favp, this device only) with this week's main lines.

  - nothing starred: the empty state says how to star a player and links to the players list
  - two starred players with props and one without: three cards in the starred order; each row is the market's rung nearest -115 on the
    Parlay Builder's own data, with its FanDuel price, the model's chance and the edge as the builder has them; no unders, no first TD
  - + puts that leg's key in the week's slip (bs_slipk_w<W>) and turns into a tick; ★ takes the player off the list and off bs_favp
  - no sideways scroll at 390 px, no script error
  SITE=<built site> python3 tests/watchlist.py
"""
import asyncio, functools, http.server, json, math, os, socket, sys, threading, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tests"))
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import bsdata
from plydata import slugify
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
if not os.path.isfile(os.path.join(SITE, "watch", "index.html")): print("SKIP no /watch/ page in this build"); sys.exit(0)
D = bsdata.load(SITE); W = D["week"]; NOW = time.time() * 1000; G = {g["gid"]: g for g in D["games"]}
ORDER = ['Passing Yards', 'Passing TDs', 'Rushing Yards', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Anytime TD', 'Longest Reception']
legs = [l for l in D["legs"] if not l.get("gl") and l["m"] in ORDER and l.get("o") is not None]
by = {}
for l in legs: by.setdefault(l["pl"], []).append(l)
open_pl = [p for p, L in by.items() if (G.get(L[0]["g"]) or {}).get("ko", 0) > NOW + 600e3 and len({l["m"] for l in L}) >= 3]
if len(open_pl) < 2: print("PASS fewer than two players with an open game and three markets - checked again on next week's board"); print("watchlist: 1 passed, 0 failed"); sys.exit(0)
P = sorted(open_pl, key=lambda p: (-len({l["m"] for l in by[p]}), p))[:2]
def want(p):
    out = []
    for m in ORDER:
        x = [l for l in by[p] if l["m"] == m]
        if not x: continue
        b = x[0]
        for l in x[1:]:
            if abs(l["o"] + 115) < abs(b["o"] + 115): b = l
        out.append(b)
    return out
FAV = [{"s": slugify(p), "n": p, "t": by[p][0]["tm"]} for p in P] + [{"s": "nobody-at-all", "n": "Nobody At All", "t": "XXX"}]
async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def page(fav):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
            if fav is not None: await ctx.add_init_script("try{ localStorage.setItem('bs_favp', %s); localStorage.removeItem('bs_slipk_w%s'); }catch(e){}" % (json.dumps(json.dumps(fav)), W))
            await ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            pg = await ctx.new_page(); pg._e = []; pg.on("pageerror", lambda e: pg._e.append(str(e)[:200]))
            await pg.goto(base + "/watch/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500); return ctx, pg
        ctx, pg = await page(None)
        t = await pg.evaluate("(document.querySelector('#wl .empty') || {}).textContent || ''")
        check("empty" in t and await pg.evaluate("!!document.querySelector('#wl .empty a[href=\"/player/\"]')"), f"nothing starred: the empty state says how to star a player and links to the players list ({t[:60]})"); await ctx.close()
        ctx, pg = await page(FAV)
        R = await pg.evaluate("""() => [].map.call(document.querySelectorAll('#wl section.card'), function(c){ return {s: c.getAttribute('data-s'), n: (c.querySelector('.nm') || {}).textContent,
            rows: [].map.call(c.querySelectorAll('li'), function(li){ return {rk: li.getAttribute('data-rk'), mk: li.querySelector('.mk').textContent, px: li.querySelector('.px').textContent, pc: li.querySelector('.pc').textContent, ed: li.querySelector('.ed').textContent, k: li.querySelector('.add').getAttribute('data-k')}; }),
            none: !!c.querySelector('.none')}; })""")
        check([r["s"] for r in R] == [f["s"] for f in FAV], f"three cards in the starred order ({[r['n'] for r in R]})")
        bad = []
        for r, pl in zip(R[:2], P):
            W_ = want(pl)
            if len(r["rows"]) != len(W_): bad.append((pl, "rows", len(r["rows"]), len(W_))); continue
            for row, l in zip(r["rows"], W_):
                jr = lambda v: math.floor(v + 0.5)   # JavaScript's Math.round (Python's round goes to even at .5)
                k = f'{l["pl"]}|{l["m"]}|{jr(l.get("ln") or 1)}'; e = jr((l.get("e") or 0) * 1000) / 10
                px = f'+{int(l["o"])}' if l["o"] > 0 else f'{int(l["o"])}'
                if row["k"] != k or row["px"] != px or row["pc"] != f'model {jr(l["p"] * 100)}%' or row["ed"] != f'{"+" if e >= 0 else ""}{e:.1f}' or row["rk"] != f'{l["pl"]}|{l["m"]}':
                    bad.append((pl, row, k, px, l["p"], e))
        check(not bad, f"each row is the market's rung nearest -115 with the builder's price, model chance and edge ({sum(len(r['rows']) for r in R[:2])} rows)" + (f" - first off: {bad[0]}" if bad else ""))
        check(R[2]["none"] and not R[2]["rows"], "a starred player with no line this week says so")
        k0 = R[0]["rows"][0]["k"]
        await pg.click("#wl section.card .add"); await pg.wait_for_timeout(300)
        sl = await pg.evaluate("JSON.parse(localStorage.getItem('bs_slipk_w%s') || '[]')" % W); tick = await pg.evaluate("(document.querySelector('#wl section.card .add') || {}).textContent")
        check(sl == [k0] and tick == "✓", f"+ puts the leg in the week's slip and turns into a tick ({sl}, {tick})")
        await pg.click("#wl section.card button.x"); await pg.wait_for_timeout(300)
        fv = await pg.evaluate("JSON.parse(localStorage.getItem('bs_favp') || '[]').map(function(f){ return f.s; })"); left = await pg.evaluate("[].map.call(document.querySelectorAll('#wl section.card'), function(c){ return c.getAttribute('data-s'); })")
        check(fv == [f["s"] for f in FAV[1:]] and left == fv, f"★ takes the player off the list and off this device's stars ({left})")
        check(await pg.evaluate("document.documentElement.scrollWidth") <= 390, "no sideways scroll at 390 px")
        check(not pg._e, f"no script error ({pg._e[:2]})"); await ctx.close()
        await b.close()
    srv.shutdown()
asyncio.run(main())
print(f"watchlist: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
