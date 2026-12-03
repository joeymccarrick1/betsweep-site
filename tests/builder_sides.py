"""builder_sides.py - on the Parlay Builder every game's prices sit under the right logo (owner 12/2 8:46 PM: "Game lines need to be
on opposite side so they're under the correct logo").

For every game still to be played, at phone width: the header's left team is the team of the left moneyline and spread, the right
team of the right ones; with the alternates open, the left column of alternate spreads is the left team's; with the players open,
the first team list is the left team's. At least one game must have its home team first in the game id (the case that was wrong).
  SITE=<built site> python3 tests/builder_sides.py
"""
import asyncio, functools, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)
READ = """()=>[].map.call(document.querySelectorAll('#games .gcard'),function(c){
  var hd=c.querySelector('.ghd'); if(!hd||hd.disabled) return null; var t=c.querySelectorAll('.ghd .gteam'); if(t.length<2) return null;
  function tm(e){return [e.querySelector('b').textContent.trim(), e.querySelector('small').textContent.trim()]}
  function sd(q){var s=c.querySelector('.glgrid > .glside.'+q); return s?[].map.call(s.querySelectorAll('button.glb'),function(b){return b.getAttribute('title')||''}):null}
  return {g:hd.getAttribute('data-g'), l:tm(t[0]), r:tm(t[1]), gl:sd('l'), gr:sd('r'),
    alt:[].map.call(c.querySelectorAll('.altpanel .altcol:not(.mid) h4'),function(h){return h.textContent.trim()}),
    lists:[].map.call(c.querySelectorAll('.gbody .gteamlist h3 [data-wm]'),function(h){return h.getAttribute('data-wm')})}}).filter(Boolean)"""
async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block"); pg = await ctx.new_page()
        await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())
        await pg.goto(base + "/build/"); await pg.wait_for_function("window.__BS && document.querySelector('#games .gcard .ghd')", timeout=30000); await pg.wait_for_timeout(600)
        G = await pg.evaluate(READ); ck(len(G) >= 1, f"games to check ({len(G)})")
        home = await pg.evaluate("window.__BS.games.filter(function(g){return g.home && g.away && !g.nt && g.home === g.a}).map(function(g){return g.gid})")
        ck(any(g["g"] in home for g in G) or not home, f"a game with its home team first in the id is among them ({home[:4]})")
        for g in G[:14]:
            gid = g["g"]
            await pg.evaluate("gid => { var c = document.getElementById('g-' + gid); var b = c.querySelector('.gswb[data-gl]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click(); }", gid); await pg.wait_for_timeout(120)
            await pg.evaluate("gid => { var b = document.querySelector('#g-' + gid + ' .altbtn'); if(b && !b.classList.contains('on')) b.click(); }", gid); await pg.wait_for_timeout(120)
            await pg.evaluate("gid => { var b = document.querySelector('#g-' + gid + ' .gswb[data-gp]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click(); }", gid); await pg.wait_for_timeout(200)
            x = next((y for y in await pg.evaluate(READ) if y["g"] == gid), None)
            if not x or not x["gl"]: ck(False, f"{gid}: the game-lines grid is on the page"); continue
            for q, tm in (("gl", x["l"]), ("gr", x["r"])):
                ml = next((t for t in x[q] if " ML" in t.split("·")[0]), ""); sp = next((t for t in x[q] if t and " ML" not in t.split("·")[0]), "")
                if ml: ck(ml.startswith(tm[1] + " ML") or ml.startswith(tm[0] + " ML"), f"{gid} {'left' if q == 'gl' else 'right'}: the moneyline under {tm[0]} is {tm[0]}'s ({ml[:40]})")
                if sp: ck(sp.startswith(tm[0] + " "), f"{gid} {'left' if q == 'gl' else 'right'}: the spread under {tm[0]} is {tm[0]}'s ({sp[:40]})")
                ck(bool(ml or sp), f"{gid}: a price to read on the {'left' if q == 'gl' else 'right'}")
            if len(x["alt"]) == 2: ck(x["alt"][0].startswith(x["l"][0] + " ") and x["alt"][1].startswith(x["r"][0] + " "), f"{gid}: alternate spreads left and right follow the header ({x['alt']})")
            if len(x["lists"]) == 2: ck(x["lists"] == [x["l"][0], x["r"][0]], f"{gid}: the player lists follow the header ({x['lists']} under {x['l'][0]}, {x['r'][0]})")
        # the market dock under the chip row: pushed 8px low (as an iPhone leaves it for a moment while its bars slide), the strip
        # between the two is the dock's own background, not the page showing through (owner's 12/2 8:45 PM screenshot)
        await pg.evaluate("window.scrollTo(0, 1500)"); await pg.wait_for_timeout(900)
        if await pg.evaluate("!!document.querySelector('.top.mkdk #mkdock')"):
            await pg.evaluate("document.getElementById('mkdock').style.setProperty('margin-top','8px')"); await pg.wait_for_timeout(200)
            r = await pg.evaluate("(function(){var d=document.getElementById('mkdock').getBoundingClientRect(),n=document.querySelector('nav.nav').getBoundingClientRect();return [n.bottom,d.top]})()")
            import io
            from PIL import Image
            im = Image.open(io.BytesIO(await pg.screenshot(clip={"x": 0, "y": 0, "width": 390, "height": 300}))).convert("RGB")
            gap = [im.getpixel((x, int(r[0]) + 4)) for x in range(20, 370, 10)]; own = im.getpixel((3, int(r[1]) + 3))
            ck(r[1] - r[0] >= 6 and all(max(abs(a - c) for a, c in zip(px, own)) <= 6 for px in gap), f"a gap between the chip row and the market dock shows the dock's background, not the page ({r}, {sorted(set(gap))[:3]} vs {own})")
        else: ck(False, "the market dock is showing after a scroll")
        await b.close()
    srv.shutdown(); print(f"builder_sides: {OK[0]} checks passed, {len(BAD)} failed"); sys.exit(1 if BAD else 0)
asyncio.run(main())
