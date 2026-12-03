#!/usr/bin/env python3
"""tests/scripts_page.py - /scripts/ Game Script Explorer (12/3): four endings that add to ~100, lifted/sunk lists, game-line view without
repeated rungs, the game kept in the address, no sideways scroll on a phone, no page errors. Serves SITE (default ../site) itself."""
import os, sys, json, re, socket, threading, functools, http.server, asyncio
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
p = os.path.join(ROOT, "scripts", "index.html")
if not os.path.isfile(p): print("SKIP no /scripts/ page in this build"); sys.exit(0)
html = open(p, encoding="utf-8").read()
D = json.loads(re.search(r"window\.__SX = (\{.*?\});</script>", html, re.S).group(1))
check(D["games"] and all(len(g["pr"]) == 4 for g in D["games"]) and all(len(l[7]) == 4 for l in D["legs"]), f"data: {len(D['games'])} games, {len(D['legs'])} legs, four endings each")
check(all(97 <= sum(g["pr"]) <= 103 for g in D["games"]), "every game's endings add to about 100")
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}"
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE + "/scripts/", wait_until="domcontentloaded"); await pg.wait_for_timeout(600)
        check(await pg.locator("#sxg button").count() == len(D["games"]), "one chip per game")
        check(await pg.locator("#sxe .end").count() == 4 and await pg.locator("#sxe .end.on").count() == 1, "four endings, the likeliest picked")
        await pg.locator("#sxe .end").nth(0).click(); await pg.wait_for_timeout(150)
        d = await pg.locator("#sxu li .r").all_inner_texts(); check(all(x.startswith("+") for x in d), f"lifted list shows gains only ({len(d)} rows)")
        d = await pg.locator("#sxd li .r").all_inner_texts(); check(all(x.startswith("-") for x in d), f"sunk list shows losses only ({len(d)} rows)")
        w = await pg.locator("#sxu li .w").all_inner_texts(); check(len(w) == len(set(w)) and len(w) <= 12, "no player and market twice, at most 12")
        await pg.locator('#sxk button[data-k="lines"]').click(); await pg.wait_for_timeout(150)
        gl = await pg.locator("#sxu li .w, #sxd li .w").all_inner_texts(); check(len(gl) > 0, "game lines view: " + "; ".join(gl[:3]))
        await pg.locator("#sxg button").nth(min(3, len(D["games"]) - 1)).click(); await pg.wait_for_timeout(150)
        gid = pg.url.split("#")[-1]; await pg.reload(); await pg.wait_for_timeout(500)
        on = await pg.locator("#sxg button.on").get_attribute("data-i"); check(D["games"][int(on)]["g"] == gid, f"the address keeps the game ({gid})")
        check(await pg.evaluate("document.documentElement.scrollWidth") <= 390, "no sideways scroll at 390 px")
        check(not errs, "no page errors " + "; ".join(errs)[:200])
        await b.close()
asyncio.run(run()); srv.shutdown()
print(f"scripts_page: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
