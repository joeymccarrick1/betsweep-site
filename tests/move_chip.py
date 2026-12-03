"""The price-move chip on the NFL boards ("market drifted", "better price now": risk.py). Owner 12/2, with a picture: "I can't read
that market down thing" - the chip sat inside the first tile's matchup pills, cut off, on a tile whose price had not moved.

Serves SITE (the build under test), stands in for /data/price-moves.json, and checks that each moved leg's chip sits in its own tile,
whole and readable, and that the matchup pills are left alone.

  SITE=<folder> python3 tests/move_chip.py            the site's own /risk.js
  SITE=<folder> python3 tests/move_chip.py --new      /risk.js as risk.py writes it now (before a publish)
"""
import asyncio, functools, http.server, json, os, socketserver, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__)); TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)
ROOT = os.environ.get("SITE") or os.path.join(TREE, "site")
NEW = "--new" in sys.argv

OK = BAD = 0
OPEN = """(i) => { var li = document.querySelectorAll('li.pl')[i], c = li.closest('.card'), shown = function(){ return c.querySelector('.cols').getClientRects().length > 0; }; if (!shown()) { var h = c.querySelector('.hd'); if (h) h.click(); } if (!shown()) { document.body.classList.remove('compact'); c.classList.add('expanded', 'open'); } var d = li.querySelector('.pdetail'); if (d && d.hidden) li.querySelector('.prow').click(); li.scrollIntoView({block: 'center'}); }"""
def check(cond, name, detail=""):
    global OK, BAD
    if cond: OK += 1
    else: BAD += 1; print("FAIL", name, detail)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


async def main():
    from playwright.async_api import async_playwright
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT)); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    js_new = __import__("risk").js() if NEW else None
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme, width in (("light", 390), ("dark", 390), ("light", 1280)):
            ctx = await b.new_context(viewport={"width": width, "height": 844 if width < 800 else 900}, device_scale_factor=2 if width < 800 else 1, is_mobile=width < 800, has_touch=width < 800, service_workers="block")
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            pg = await ctx.new_page(); errs = []; moves = {"j": {"moves": [], "news": []}}
            pg.on("pageerror", lambda e: errs.append(str(e)))
            async def on_moves(route): await route.fulfill(status=200, content_type="application/json", body=json.dumps(moves["j"]))
            await pg.route("**/data/price-moves.json*", on_moves)
            if js_new is not None:
                async def on_risk(route): await route.fulfill(status=200, content_type="application/javascript", body=js_new)
                await pg.route("**/risk.js*", on_risk)
            await pg.route("**/*espn.com/**", lambda r: r.abort())
            async def empty(route): await route.fulfill(status=200, content_type="application/json", body="[]")
            await pg.route("**/rest/v1/**", empty)                    # the risk rows: none, at once (the chips wait for that answer)
            await pg.route("**/raw.githubusercontent.com/**", lambda r: r.abort())
            await pg.goto(f"http://127.0.0.1:{port}/boards/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1200)
            tag = f"[{theme} {'phone' if width < 800 else 'desktop'}]"
            # a player whose row has three or more tiles with a FanDuel line and matchup pills in its first tile
            pick = await pg.evaluate("""() => { var rows = [].slice.call(document.querySelectorAll('li.pl'));
                for (var i = 0; i < rows.length; i++){ var t = [].slice.call(rows[i].querySelectorAll('.sc')), k = t.map(function(x){ var b = x.querySelector('button[data-k]'); return b ? b.getAttribute('data-k') : null; });
                  if (k.filter(Boolean).length >= 3 && t[0].querySelector('.mu') && k[0]) return {row: i, keys: k}; } return null; }""")
            check(pick is not None, f"{tag} the board has a player with three priced tiles to test on")
            if not pick: await ctx.close(); continue
            keys = [k for k in pick["keys"] if k]; k1, k2, k3 = keys[0], keys[1], keys[2]
            mk = lambda key, d, pts, now, value=False: {"key": key, "dir": d, "pts": pts, "now": now, "value": value, "detail": f"{key}: moved"}
            # the SECOND and THIRD tiles moved; the first did not
            moves["j"] = {"moves": [mk(k2, "DRIFTED", -6.2, 150), mk(k3, "SHORTENED", 4.1, -140), mk("Nobody Here|Receptions|3", "DRIFTED", -5, 200)], "news": []}
            await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1300)
            await pg.evaluate(OPEN, pick["row"]); await pg.wait_for_timeout(500)
            st = await pg.evaluate("""(i) => { var li = document.querySelectorAll('li.pl')[i], vis = function(e){ return !!e && e.getClientRects().length > 0; };
                var tiles = [].map.call(li.querySelectorAll('.sc'), function(t){ var b = t.querySelector('button[data-k]'), c = t.querySelector('.bsrmv'), tr = t.getBoundingClientRect(), mu = t.querySelector('.mu');
                  var cr = c ? c.getBoundingClientRect() : null, pills = mu ? [].slice.call(mu.querySelectorAll('i')) : [];
                  return {key: b ? b.getAttribute('data-k') : null, chip: c ? c.textContent.trim() : null, n: t.querySelectorAll('.bsrmv').length, direct: c ? c.parentNode === t : null,
                    inside: cr ? (cr.left >= tr.left - 0.5 && cr.right <= tr.right + 0.5 && cr.top >= tr.top - 0.5 && cr.bottom <= tr.bottom + 0.5 && cr.width > 20 && cr.height > 10) : null,
                    cut: c ? (c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1) : null, inPills: !!(mu && mu.querySelector('.bsrmv')),
                    pills: pills.length, pillsIn: pills.every(function(x){ var r = x.getBoundingClientRect(); return r.width > 4 && r.left >= tr.left - 0.5 && r.right <= tr.right + 0.5; }),
                    below: c && t.querySelector('.fd') ? cr.top >= t.querySelector('.fd').getBoundingClientRect().bottom - 1 : null, shown: vis(t)}; });
                return {tiles: tiles, rowChips: li.querySelectorAll('.bsrmv').length, over: document.documentElement.scrollWidth - innerWidth}; }""", pick["row"])
            T = {t["key"]: t for t in st["tiles"] if t["key"]}
            check(all(t["shown"] for t in st["tiles"]), f"{tag} the player's tiles are open and on screen")
            check(T[k1]["chip"] is None and T[k1]["n"] == 0, f"{tag} a tile whose price did not move has no chip", str(T[k1]))
            check(T[k2]["chip"] and "market drifted" in T[k2]["chip"] and "-6.2" in T[k2]["chip"] and T[k3]["chip"] and "moving our way" in T[k3]["chip"] and "+4.1" in T[k3]["chip"] and st["rowChips"] == 2,
                  f"{tag} each moved leg has its own chip, in words, in its own tile: {T[k2]['chip']!r}, {T[k3]['chip']!r}", str(st["rowChips"]))
            check(all(T[k]["direct"] and T[k]["inside"] and not T[k]["cut"] and T[k]["below"] for k in (k2, k3)), f"{tag} the chip sits under the tile's FanDuel line, whole - nothing cut off", str([T[k2], T[k3]]))
            check(all(not t["inPills"] and (t["pills"] == 0 or (t["pills"] == 2 and t["pillsIn"])) for t in st["tiles"]), f"{tag} the matchup pills are left alone: both pills of every tile are inside their tile",
                  str([(t["key"], t["pills"], t["pillsIn"], t["inPills"]) for t in st["tiles"]]))
            check(st["over"] <= 0, f"{tag} the page is no wider than the screen", str(st["over"]))
            # the same leg at a better price, then nothing: the chip changes and goes
            moves["j"] = {"moves": [mk(k2, "DRIFTED", -6.2, 150, value=True)], "news": [{"key": k1, "out": "Some Player", "detail": "x", "now": 100}]}
            await pg.evaluate("() => fetch('/data/price-moves.json').then(r => r.json()).then(function(){ })"); await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1300)
            await pg.evaluate(OPEN, pick["row"]); await pg.wait_for_timeout(400)
            st2 = await pg.evaluate("""(i) => { var li = document.querySelectorAll('li.pl')[i]; return [].map.call(li.querySelectorAll('.sc'), function(t){ var b = t.querySelector('button[data-k]'), c = t.querySelector('.bsrmv'), tr = t.getBoundingClientRect(), cr = c ? c.getBoundingClientRect() : null;
                return {key: b ? b.getAttribute('data-k') : null, chip: c ? c.textContent.trim() : null, n: t.querySelectorAll('.bsrmv').length, inside: cr ? (cr.left >= tr.left - 0.5 && cr.right <= tr.right + 0.5 && cr.bottom <= tr.bottom + 0.5) : null}; }); }""", pick["row"])
            T2 = {t["key"]: t for t in st2 if t["key"]}
            check(T2[k2]["chip"] and "better price now +150" in T2[k2]["chip"] and T2[k3]["chip"] is None and T2[k1]["chip"] and "price hasn't moved" in T2[k1]["chip"] and all(t["n"] <= 1 for t in st2) and T2[k1]["inside"] and T2[k2]["inside"],
                  f"{tag} a better price and a teammate-out note each show in their own tile, and a leg that stopped moving loses its chip", str([T2[k1], T2[k2], T2[k3]]))
            check(not errs, f"{tag} no script error", str(errs[:2]))
            await ctx.close()
        await b.close()
    srv.shutdown()
    print(f"move chip: {OK} passed, {BAD} failed")
    sys.exit(1 if BAD else 0)

asyncio.run(main())
