"""/moves/ - Market moves (owner 12/5 4:36 PM: "Maybe it'd be better as just a general notification rather than 100 notifications about
everything. We could have a section about the market moving on the site"). The page reads data/price-moves.json on every visit; here
that file is served from a fixture so the checks do not depend on the day's market. Checks, at phone size:
  - each move lands in one section by where the price went against the model's own number: toward it ("Moving our way"), a longer price
    the model still likes by 4+ points ("Better price now"), or away from it; the reader's own slip legs first ("On your slips");
    a game already kicked off drops out; the news rows show;
  - "+ Add" puts the leg in the one shared slip (bs_slipk_w<W>) and a second tap takes it out;
  - with no moves, the page says so; no script errors.
  SITE=<site dir> python3 tests/moves_page.py"""
import asyncio, json, os, sys, threading, time, http.server, functools
HERE = os.path.dirname(os.path.abspath(__file__)); GP = os.path.join(HERE, "..")
ROOT = os.environ.get("SITE") or os.path.join(GP, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
now = time.time() * 1000; later = now + 2 * 86400e3; gone = now - 3600e3
def mv(pl, m, ln, built, nw, p, value=False, ko=later):
    imp = lambda o: 100 / (o + 100) if o > 0 else -o / (-o + 100)
    d = round((imp(nw) - imp(built)) * 100, 1)
    return {"key": f"{pl}|{m}|{ln}", "pl": pl, "m": m, "ln": ln, "gid": "AAA-BBB", "ko": ko, "built": built, "now": nw, "pts": d, "p": p, "value": value,
            "dir": "SHORTENED" if d > 0 else "DRIFTED", "tier": "", "pulled": "2026-12-05 15:40", "detail": f"{pl}: moved"}
FIX = {"week": 13, "built": "Sat 12/5 3:54 PM", "checked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "legs_checked": 1500,
       "moves": [mv("Toward Guy", "Receiving Yards", 60, -114, -150, 0.66),            # rated above FanDuel, got shorter: toward
                 mv("Away Guy", "Rushing Yards", 50, -114, -150, 0.45),              # rated below FanDuel, got shorter: away
                 mv("Value Guy", "Receptions", 4, -110, 120, 0.56, value=True),       # longer, model still +4 at the new price
                 mv("Mine Guy", "Receiving Yards", 40, -120, -160, 0.70),            # toward, and on the reader's slip
                 mv("Played Guy", "Receiving Yards", 30, -114, -160, 0.70, ko=gone)],  # kicked off: not shown
       "news": [{"key": "News Guy|Receptions|3", "pl": "News Guy", "m": "Receptions", "ln": 3, "out": "Star Receiver", "st": "OUT", "built": 110, "now": 110, "pulled": "2026-12-05 15:30", "detail": "x"}]}
EMPTY = dict(FIX, moves=[], news=[])

async def main():
    from playwright.async_api import async_playwright
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8937), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    cur = {"j": FIX}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ctx.route("**/data/price-moves.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(cur["j"])))
        await ctx.route("**/*supabase*/**", lambda r: r.abort())
        await ctx.route("**/raw.githubusercontent.com/**", lambda r: r.abort())
        pg = await ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8937/moves/", wait_until="domcontentloaded")
        await pg.evaluate("() => localStorage.setItem('bs_slipk_w13', JSON.stringify(['Mine Guy|Receiving Yards|40']))")
        await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1200)
        S = await pg.evaluate("""() => { var o = {}; document.querySelectorAll('.mvp section[id]').forEach(function(s){ o[s.id] = Array.prototype.map.call(s.querySelectorAll('li a.pn'), function(a){ return a.textContent; }); }); return o; }""")
        check(S.get("mvmine") == ["Mine Guy"], f"the reader's own slip leg leads, under On your slips ({S.get('mvmine')})")
        check(sorted(S.get("mvours") or []) == ["Mine Guy", "Toward Guy"], f"a price that moved toward the model's number is under Moving our way ({S.get('mvours')})")
        check(S.get("mvcheap") == ["Value Guy"], f"a longer price the model still likes by 4+ is under Better price now ({S.get('mvcheap')})")
        check(S.get("mvaway") == ["Away Guy"], f"a shorter price on a leg the model rates below FanDuel is under Moving away from the model ({S.get('mvaway')})")
        check(not any("Played Guy" in v for v in S.values()), "a game that has kicked off drops out")
        check(S.get("mvnews") == ["News Guy"], f"the news row shows ({S.get('mvnews')})")
        lede = await pg.evaluate("() => document.getElementById('mvlede').textContent")
        check("1,500 legs" in lede and "3:54 PM" in lede, f"the lede names the build and the legs watched ({lede!r})")
        await pg.evaluate("() => { var b = document.querySelector('#mvours button.add:not(.in)'); if(b) b.click(); }"); await pg.wait_for_timeout(300)
        sl = await pg.evaluate("() => JSON.parse(localStorage.getItem('bs_slipk_w13') || '[]')")
        check("Toward Guy|Receiving Yards|60" in sl and "Mine Guy|Receiving Yards|40" in sl, f"+ Add puts the leg in the shared slip ({sl})")
        await pg.evaluate("() => { var b = document.querySelector('#mvours button.add[data-k=\"Toward Guy|Receiving Yards|60\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(300)
        sl = await pg.evaluate("() => JSON.parse(localStorage.getItem('bs_slipk_w13') || '[]')")
        check("Toward Guy|Receiving Yards|60" not in sl and "Mine Guy|Receiving Yards|40" in sl, f"a second tap takes it out ({sl})")
        cur["j"] = EMPTY
        await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1000)
        t = await pg.evaluate("() => document.getElementById('mvbody').textContent")
        check("No leg has moved" in t, f"with no moves the page says so ({t[:80]!r})")
        check(not errs, f"no script errors ({errs[:2]})")
        await b.close()
    srv.shutdown()

asyncio.run(main())
print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
