"""A game in one place (owner 11/28 9:59 AM, "Please do 1-6. I like all of that"; the fourth: "A game in one place. Board, legs, trends
and preview are four pages with buttons between them ... Next step: Trends and Preview open inside the board itself, no page change.")

peek.py opens a board's Trends and Preview in a sheet over the board: the page itself, in a frame, with the site's furniture put away.
Held here on the built pages, as a phone with a real tap:
  the sheet     a tap on a board's Trends opens that game's streak legs over the board - the address does not change, the board
                underneath does not move; the sheet names the game, fills the screen's width and nearly its height.
  inside        the page in the sheet is that game's (its chip on, only its cards), without the menu, the bottom tabs, the page title
                or the closing doors, its tab row at the very top; a price tapped there goes to the one shared slip and the board's own
                slip bar counts it; a name tapped there opens the player's sheet there.
  closing       the x, the back gesture and Escape close it and leave the reader where he was: same address, same scroll, the board
                still open on the view he had; focus back on the button.
  the way out   Open page takes the whole window to the page, and Back from there returns to the board; a link inside the sheet to
                another page of the site takes the whole window too.
  Preview       the same for a board's Preview; and for the builder's two links and the Today card's.
  not framed    the page opened on its own address is the page as it always was (no furniture missing).

  python3 tests/game_peek.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8922; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
def read(*p):
    f = os.path.join(ROOT, *p); return open(f, encoding="utf-8").read() if os.path.exists(f) else ""
TR = read("trends", "index.html"); BD = read("boards", "index.html")
KO = {g: int(k) for g, k in re.findall(r'<section class="card[^"]*" id="([A-Z]{2,3}-[A-Z]{2,3})" data-ko="(\d+)"', BD)}
NTR = {}
for g in re.findall(r'<article class="(?:trw )?play trc"[^>]*data-gid="([A-Z]{2,3}-[A-Z]{2,3})"', TR): NTR[g] = NTR.get(g, 0) + 1
OV = """() => { var o = document.querySelector('.bspkov'), d = o ? o.querySelector('.bspk') : null; if(!d) return null; var r = d.getBoundingClientRect(), f = d.querySelector('iframe');
  return {title: d.querySelector('.bspkh b').textContent, src: f.getAttribute('src'), w: Math.round(r.width), h: Math.round(r.height), vw: innerWidth, vh: innerHeight, in: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight + 1, loaded: d.classList.contains('in'),
          full: d.querySelector('.bspkh a').getAttribute('href'), xh: Math.round(d.querySelector('.bspkx').getBoundingClientRect().height), fh: Math.round(f.getBoundingClientRect().height), lock: document.documentElement.classList.contains('bspkopen')}; }"""
INSIDE = """() => { var vis = function(e){ return !!e && e.getClientRects().length > 0; }, fg = document.getElementById('trg'), on = fg ? fg.querySelector('button.on') : null, host = document.getElementById('wktabs');
  var cards = Array.from(document.querySelectorAll('#trlist > .play')).filter(vis);
  return {embed: document.documentElement.classList.contains('bsembed'), nav: vis(document.querySelector('.sitenav')), tabs: vis(document.querySelector('.apptabs')), head: vis(document.querySelector('.wk > .wkh')), next: vis(document.querySelector('nav.nx')),
          on: on ? on.getAttribute('data-g') : null, gids: cards.map(function(c){ return c.getAttribute('data-gid'); }), tabsTop: host ? Math.round(host.getBoundingClientRect().top) : null, y: Math.round(scrollY), over: document.documentElement.scrollWidth - innerWidth,
          bar: vis(document.getElementById('hsbar')), pad: getComputedStyle(document.body).paddingBottom, vw: innerWidth,
          cw: cards[0] ? Math.round(cards[0].getBoundingClientRect().width * 10) / 10 : 0, ph: cards[0] && cards[0].querySelector('.ptop') ? Math.round(cards[0].querySelector('.ptop').getBoundingClientRect().height * 10) / 10 : 0}; }"""
HERE_ = """(id) => { var c = id ? document.getElementById(id) : null; return {path: location.pathname + location.search, y: Math.round(scrollY), open: !!document.querySelector('.bspkov'), lock: document.documentElement.classList.contains('bspkopen'),
  view: c ? (c.getAttribute('data-view') || '') : '', exp: c ? c.classList.contains('expanded') : null, focus: document.activeElement && document.activeElement.getAttribute ? (document.activeElement.getAttribute('href') || '') : ''}; }"""

async def main():
    if not TR or not BD or not NTR:
        check(True, "no boards, or no Trend check page with streak legs, in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    m = re.search(r'id="trends"[^>]*data-built="(\d+)"', TR); built = int(m.group(1)) if m else 0
    ahead = sorted(k for k in KO.values() if k > built + 3600e3)
    live = [g for g in KO if ahead and KO[g] > max(built + 1000, ahead[0] - 36 * 3600e3) + 3600e3 and NTR.get(g) and os.path.exists(os.path.join(ROOT, "dossier", g, "index.html"))]
    if not live:
        check(True, "no game still to be played has both streak legs and a preview: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = int(max(built + 1000, ahead[0] - 36 * 3600e3)); G = max(live, key=lambda g: NTR[g]); week = int((re.search(r'id="trends" data-week="(\d+)"', TR) or [0, 0])[1])
    print(f"   the game: {G} ({NTR[G]} streak legs), week {week}")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def ctx_(w=390, h=844, mobile=True, theme="light"):
            c = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}};(function(){{var R=Date.now,S=R();Date.now=function(){{return {T0}+(R()-S)}};}})();")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate); return c
        async def frame_of(pg, part, tries=60):
            for _ in range(tries):
                f = next((x for x in pg.frames if x != pg.main_frame and part in x.url), None)
                if f:
                    try:
                        if await f.evaluate("document.readyState") == "complete": return f
                    except Exception: pass
                await pg.wait_for_timeout(100)
            return None
        c = await ctx_(); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); s_in = None
        await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="load"); await pg.wait_for_timeout(1500)
        # the board open on Projections, as a reader would have it
        await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'start'})", G); await pg.wait_for_timeout(200)
        await pg.tap(f'#{G} > .vbtns .vbtn[data-view="proj"]'); await pg.wait_for_timeout(700)
        await pg.evaluate("(id) => { var v = document.querySelector('#' + id + ' > .vbtns'); window.scrollBy(0, v.getBoundingClientRect().top - 220); }", G); await pg.wait_for_timeout(500)
        before = await pg.evaluate(HERE_, G)
        # ---------------- Trends, over the board ----------------
        await pg.tap(f"#{G} > .vbtns a.vtr"); await pg.wait_for_timeout(300); o = await pg.evaluate(OV); now = await pg.evaluate(HERE_, G)
        check(bool(o) and now["path"] == "/boards/" and abs(now["y"] - before["y"]) <= 2 and o["src"] == f"/trends/?g={G}" and o["title"] == "Trends · " + G.replace("-", " · ") and o["in"] and o["w"] == o["vw"] and o["h"] >= 0.9 * o["vh"] and o["xh"] >= 40 and o["lock"] and not errs,
              f"a tap on {G}'s Trends opens a sheet over the board: the address stays /boards/, the board has not moved, the sheet names the game ({o and o['title']!r}, {o and o['w']}x{o and o['h']} of {o and o['vw']}x{o and o['vh']}; {errs[:1]})")
        fr = await frame_of(pg, "/trends/")
        if not fr:
            check(False, "the Trend check page never loaded inside the sheet")
        else:
            await pg.wait_for_timeout(1900); s = await fr.evaluate(INSIDE); s_in = s
            check(s["embed"] and not s["nav"] and not s["tabs"] and not s["head"] and not s["next"] and s["on"] == G and s["gids"] and set(s["gids"]) == {G} and s["over"] <= 0,
                  f"   inside it: {G}'s streak legs and nothing else ({len(s['gids'])} cards), without the menu, the bottom tabs, the page title or the closing doors")
            check(s["tabsTop"] is not None and -2 <= s["tabsTop"] <= 4 and s["pad"] in ("0px", ""), f"   its tab row sits at the very top of the sheet ({s['tabsTop']}px) and nothing is held back for a tab bar that is not there ({s['pad']})")
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, "game_peek_trends.png"))
            # a price tapped inside goes to the one shared slip; the board's own slip bar hears of it
            n0 = await pg.evaluate("() => { var n = document.querySelector('#bslipbar .n'); return n ? n.textContent.trim() : null; }")
            await fr.evaluate("(w) => localStorage.removeItem('bs_slipk_w' + w)", week)
            k = await fr.evaluate("() => { var a = Array.from(document.querySelectorAll('#trlist > .play')).filter(function(e){ return e.getClientRects().length; })[0], m = a.querySelector('.what a.more.px'); m.setAttribute('data-pk', '1'); return a.getAttribute('data-k'); }")
            await fr.tap(".what a.more.px[data-pk]"); await pg.wait_for_timeout(600)
            slip = await pg.evaluate("(w) => JSON.parse(localStorage.getItem('bs_slipk_w' + w) || '[]')", week); n1 = await pg.evaluate("() => { var n = document.querySelector('#bslipbar .n'); return n ? n.textContent.trim() : null; }")
            inbar = await fr.evaluate("() => { var b = document.getElementById('hsbar'); return b && b.classList.contains('on') ? b.querySelector('b').textContent : ''; }")
            check(slip == [k] and (n1 is None or n1 == "1") and inbar.startswith("1 leg") and (await pg.evaluate(HERE_, G))["path"] == "/boards/", f"   a price tapped in the sheet adds that leg to the one shared slip: the sheet's bar counts it and so does the board's own slip ({k}; board slip {n0!r} -> {n1!r}; sheet bar {inbar!r})")
            # a name tapped inside opens the player's sheet inside
            nm = await fr.evaluate("() => { var a = Array.from(document.querySelectorAll('#trlist > .play')).filter(function(e){ return e.getClientRects().length; })[0], n = a.querySelector('a[data-psh], .ptop a[href^=\"/player/\"]'); if(!n) return null; n.setAttribute('data-pk2', '1'); return n.textContent.trim(); }")
            if nm:
                await fr.tap("[data-pk2]"); await pg.wait_for_timeout(900)
                ps = await fr.evaluate("() => ({sheet: !!document.querySelector('.pshov'), path: location.pathname})"); top = await pg.evaluate(HERE_, G)
                check(ps["sheet"] and ps["path"] == "/trends/" and top["path"] == "/boards/" and top["open"], f"   a name tapped in the sheet opens that player's lines there, still over the board ({nm})")
                await fr.evaluate("() => { var x = document.querySelector('.pshx'); if(x) x.click(); }"); await pg.wait_for_timeout(300)
            await fr.evaluate("(w) => localStorage.removeItem('bs_slipk_w' + w)", week)
        # ---------------- closing ----------------
        await pg.tap(".bspkx"); await pg.wait_for_timeout(350); a1 = await pg.evaluate(HERE_, G)
        check(not a1["open"] and not a1["lock"] and a1["path"] == "/boards/" and abs(a1["y"] - before["y"]) <= 2 and a1["view"] == before["view"] == "proj" and a1["exp"] and a1["focus"] == f"/trends/?g={G}", f"the x closes it and the reader is where he was: same address, same place, the board still open on Projections, focus back on the button ({a1})")
        await pg.tap(f"#{G} > .vbtns a.vtr"); await pg.wait_for_timeout(400); await pg.go_back(); await pg.wait_for_timeout(350); a2 = await pg.evaluate(HERE_, G)
        await pg.tap(f"#{G} > .vbtns a.vtr"); await pg.wait_for_timeout(400); await pg.keyboard.press("Escape"); await pg.wait_for_timeout(350); a3 = await pg.evaluate(HERE_, G)
        check(not a2["open"] and a2["path"] == "/boards/" and abs(a2["y"] - before["y"]) <= 2 and not a3["open"] and a3["path"] == "/boards/" and abs(a3["y"] - before["y"]) <= 2, f"   so do the back gesture and Escape ({a2['path']} at {a2['y']}, {a3['path']} at {a3['y']}; was {before['y']})")
        # ---------------- Preview, and a link inside it ----------------
        await pg.tap(f"#{G} > .vbtns a.vpv"); await pg.wait_for_timeout(300); o = await pg.evaluate(OV); fr = await frame_of(pg, "/dossier/")
        if fr:
            await pg.wait_for_timeout(700); s = await fr.evaluate("() => ({embed: document.documentElement.classList.contains('bsembed'), nav: !!(document.querySelector('.sitenav') && document.querySelector('.sitenav').getClientRects().length), tabs: !!(document.querySelector('.apptabs') && document.querySelector('.apptabs').getClientRects().length), path: location.pathname, over: document.documentElement.scrollWidth - innerWidth, words: document.body.innerText.length})")
            check(bool(o) and o["src"] == f"/dossier/{G}/" and o["title"].startswith("Preview · ") and s["embed"] and not s["nav"] and not s["tabs"] and s["path"] == f"/dossier/{G}/" and s["over"] <= 0 and s["words"] > 400 and (await pg.evaluate(HERE_, G))["path"] == "/boards/",
                  f"a tap on {G}'s Preview opens that game's preview the same way ({o and o['title']!r}; {s['words']} characters of it, no menu, no tab bar)")
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, "game_peek_preview.png"))
            # a link in the sheet to the page it lies over (the preview's "Matchup board"): the sheet steps aside, nothing reloads
            await pg.evaluate("window.__same = 1"); own = await fr.evaluate("(g) => { var a = Array.from(document.querySelectorAll('a[href=\"/boards/#' + g + '\"]')).filter(function(x){ return x.getClientRects().length; })[0]; if(!a) return false; a.setAttribute('data-pk5', '1'); a.scrollIntoView({block: 'center'}); return true; }", G)
            if own:
                await pg.wait_for_timeout(200); await fr.tap("[data-pk5]"); await pg.wait_for_timeout(600); b1 = await pg.evaluate(HERE_, G)
                check(not b1["open"] and b1["path"] == "/boards/" and await pg.evaluate("window.__same === 1") and abs(b1["y"] - before["y"]) <= 2 and b1["view"] == "proj", f"   its Matchup board link, tapped over that very board, closes the sheet: the board has not reloaded or moved ({b1['path']} at {b1['y']}, was {before['y']})")
                await pg.tap(f"#{G} > .vbtns a.vpv"); await pg.wait_for_timeout(300); fr = await frame_of(pg, "/dossier/"); await pg.wait_for_timeout(600)
            href = await fr.evaluate("""() => { var top = window.top.location.pathname, a = Array.from(document.querySelectorAll('a[href^="/"]')).filter(function(x){ if(!x.getClientRects().length || x.closest('#hsbar, .bsdbar, .pshov, .bsdrov') || x.hasAttribute('data-psh') || x.target === '_blank') return false;
                var u = new URL(x.href); return u.pathname !== location.pathname && u.pathname !== top && u.pathname.indexOf('/player/') !== 0; })[0]; if(!a) return null; a.setAttribute('data-pk3', '1'); a.scrollIntoView({block: 'center'}); return a.getAttribute('href'); }""")
            if href:
                await pg.wait_for_timeout(200)
                async with pg.expect_navigation(wait_until="domcontentloaded"): await fr.tap("[data-pk3]")
                await pg.wait_for_timeout(500); there = await pg.evaluate("() => ({path: location.pathname + location.search, embed: document.documentElement.classList.contains('bsembed'), top: window.top === window.self})")
                check(there["path"].split("?")[0] == href.split("?")[0].split("#")[0] and not there["embed"] and there["top"], f"   a link inside the sheet to another page of the site takes the whole window there ({href})")
                await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="load"); await pg.wait_for_timeout(1200)
        else: check(False, "the preview never loaded inside the sheet")
        # ---------------- Open page, and Back ----------------
        await pg.evaluate("(id) => { document.getElementById(id).scrollIntoView({block: 'center'}); }", G); await pg.wait_for_timeout(300)
        if await pg.evaluate("!!document.querySelector('.bspkov')"): await pg.tap(".bspkx"); await pg.wait_for_timeout(200)
        await pg.tap(f"#{G} > .vbtns a.vtr"); await pg.wait_for_timeout(500)
        async with pg.expect_navigation(wait_until="domcontentloaded"): await pg.tap(".bspkh a")
        await pg.wait_for_timeout(1200); t1 = await pg.evaluate("() => ({path: location.pathname + location.search, embed: document.documentElement.classList.contains('bsembed'), nav: !!document.querySelector('.sitenav').getClientRects().length, tabs: !!document.querySelector('.apptabs').getClientRects().length, title: !!document.querySelector('.wk > .wkh').getClientRects().length})")
        check(t1["path"] == f"/trends/?g={G}" and not t1["embed"] and t1["nav"] and t1["tabs"] and t1["title"], f"Open page takes the whole window to the page itself, with all its furniture ({t1})")
        await pg.go_back(); await pg.wait_for_timeout(1200); t2 = await pg.evaluate(HERE_, G)
        check(t2["path"] == "/boards/" and not t2["open"], f"   and Back from there returns to the boards, the sheet shut ({t2['path']})")
        await c.close()
        # ---------------- the builder's links and the Today card's ----------------
        c = await ctx_(); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="load"); await pg.wait_for_timeout(2200)
        if await pg.evaluate("(id) => !!document.querySelector('#g-' + id + ' > .gsw a.glnk[href^=\"/trends/\"]')", G):
            await pg.evaluate("(id) => document.getElementById('g-' + id).scrollIntoView({block: 'center'})", G); await pg.wait_for_timeout(300)
            await pg.tap(f'#g-{G} > .gsw a.glnk[href^="/trends/"]'); await pg.wait_for_timeout(400); o = await pg.evaluate(OV); here = await pg.evaluate(HERE_, None)
            check(bool(o) and o["src"] == f"/trends/?g={G}" and here["path"] == "/build/" and not errs, f"the builder's Trends link opens the same sheet over the builder ({o and o['title']!r}; {errs[:1]})")
            await pg.tap(".bspkx"); await pg.wait_for_timeout(200)
            await pg.tap(f'#g-{G} > .gsw a.glnk[href^="/dossier/"]'); await pg.wait_for_timeout(400); o = await pg.evaluate(OV)
            check(bool(o) and o["src"] == f"/dossier/{G}/" and (await pg.evaluate(HERE_, None))["path"] == "/build/", f"   and its Preview link ({o and o['title']!r})")
        await pg.close(); pg = await c.new_page()
        await pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="load"); await pg.wait_for_timeout(2200)
        link = await pg.evaluate("() => { var a = Array.from(document.querySelectorAll('.tdlinks a[href^=\"/trends/?g=\"]')).filter(function(x){ return x.getClientRects().length; })[0]; if(!a) return null; a.setAttribute('data-pk4', '1'); a.scrollIntoView({block: 'center'}); return a.getAttribute('href'); }")
        if link:
            await pg.wait_for_timeout(300); await pg.tap("[data-pk4]"); await pg.wait_for_timeout(400); o = await pg.evaluate(OV)
            check(bool(o) and o["src"] == link and (await pg.evaluate(HERE_, None))["path"] == "/", f"a Today game card's Trend check link opens the sheet over Today ({o and o['title']!r})")
        await c.close()
        # ---------------- a desktop ----------------
        c = await ctx_(1280, 900, False); pg = await c.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="load"); await pg.wait_for_timeout(1300)
        await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", G); await pg.wait_for_timeout(300); await pg.click(f"#{G} > .vbtns a.vtr"); await pg.wait_for_timeout(400); o = await pg.evaluate(OV)
        check(bool(o) and o["in"] and o["w"] <= 820 and o["h"] <= 0.92 * o["vh"] and (await pg.evaluate(HERE_, G))["path"] == "/boards/", f"on a desktop the sheet is a panel in the middle of the window ({o and o['w']}x{o and o['h']})")
        await c.close()
        # ---------------- not framed: the page as it always was ----------------
        c = await ctx_(); pg = await c.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}/trends/?g={G}", wait_until="load"); await pg.wait_for_timeout(1500)
        s = await pg.evaluate(INSIDE)
        check(not s["embed"] and s["nav"] and s["tabs"] and s["head"] and s["on"] == G, "the page on its own address has all its furniture: nothing is put away unless it is inside the sheet")
        # the site zooms page content on a phone; a page in a frame inside a zoomed box would be zoomed twice. Same screen, same sizes:
        if s_in: check(s_in["vw"] == s["vw"] and abs(s_in["cw"] - s["cw"]) <= 1 and abs(s_in["ph"] - s["ph"]) <= 1, f"the page in the sheet is the size it is on its own address - not zoomed twice, not squeezed (its window {s_in['vw']}px against {s['vw']}px; a card {s_in['cw']}px wide against {s['cw']}px; a card's top {s_in['ph']}px high against {s['ph']}px)")
        await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
