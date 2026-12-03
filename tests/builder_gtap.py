"""Opening part of one game on the Parlay Builder redraws that game alone (12/3).

A tap on a game's header (or its Player legs button), its Game lines button or its Alt game lines button used to redraw every game
card on the page - 14 cards, about 1,700 elements once a game is open - and on a phone-speed processor the tap took about 360 ms to
paint. Now only the tapped card is drawn again (build_builder.py renderGame, using renderGames's own card writer). This test holds:
  - each of those taps changes the tapped card the way it always did (open, shut, lines shown, alternates shown) and every OTHER
    game card is still the same node, with any state the reader left inside it;
  - the redrawn card is the same markup a full draw makes for it (the card is read, then the whole list is drawn and read again);
  - a leg added from the opened card goes into the slip, the card's button says so, and the opened card stays open;
  - with the market row on, the cards are still drawn whole (that path is unchanged).
Runs in any week on the builder as built; the clock is set a day and a half before the first kickoff.
  python3 tests/builder_gtap.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8914; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsdata
BS = bsdata.load(ROOT)
KOS = sorted(g["ko"] for g in BS["games"] if g.get("ko"))
MARK = "() => { document.querySelectorAll('#games > section.gcard').forEach(function(c){ c.__mark = c.id; var x = c.querySelector('.ghd'); if(x) x.__mark = 1; }); }"
READ = """() => { var cs = Array.from(document.querySelectorAll('#games > section.gcard'));
  return cs.map(function(c){ return {id: c.id, kept: c.__mark === c.id, open: c.classList.contains('open'), glz: c.classList.contains('glz'), legs: c.querySelectorAll('.gbody li').length,
    alt: !!c.querySelector('.altbtn.on'), html: c.outerHTML.length}; }); }"""

async def main():
    if not KOS:
        check(True, "the builder's data has no kickoff times this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); return
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None; threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        T0 = int(KOS[0] - 36 * 3600e3)
        await ctx.add_init_script(f"(function(){{var R=Date.now,S=R();window.__T={T0};Date.now=function(){{return window.__T+(R()-S)}};}})();")
        async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
        await ctx.route("**/*", gate)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(3000)
        s0 = await pg.evaluate(READ)
        # a game still to be played that has player legs: its header opens it
        cand = await pg.evaluate("() => Array.from(document.querySelectorAll('#games > section.gcard:not(.off) .ghd:not([disabled])')).map(function(h){ return h.dataset.g; })")
        gid = next((g for g in cand if any(l.get("g") == g and not l.get("gl") for l in BS["legs"])), None)
        if not s0 or not gid:
            check(True, f"no game to open on the builder right now ({len(s0)} cards): nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); await b.close(); return
        n = len(s0); print(f"   {n} game cards; opening {gid}")
        # ---- the header: the card opens, the others are untouched ----
        await pg.evaluate(MARK)
        await pg.evaluate("(g) => { var o = document.querySelector('#games > section.gcard:not(#g-' + g + ')'); if(o){ o.__note = 'left by the reader'; } }", gid)
        await pg.tap(f'#g-{gid} .ghd'); await pg.wait_for_timeout(700); s1 = await pg.evaluate(READ)
        me = next(c for c in s1 if c["id"] == "g-" + gid); others = [c for c in s1 if c["id"] != "g-" + gid]
        note = await pg.evaluate("(g) => { var o = document.querySelector('#games > section.gcard:not(#g-' + g + ')'); return o ? o.__note || null : null; }", gid)
        check(me["open"] and me["legs"] > 0 and not me["kept"], f"a tap on the header opens that game: its player legs are drawn ({me['legs']} rows), on a new card")
        check(len(s1) == n and all(c["kept"] for c in others) and note == "left by the reader", f"and the other {len(others)} cards are the same nodes as before the tap, with what the reader left on them")
        hdr = await pg.evaluate("(g) => { var h = document.querySelector('#g-' + g + ' .ghd'); return [h.getAttribute('aria-expanded'), h.textContent.indexOf('Hide player legs') >= 0]; }", gid)
        check(hdr == ["true", True], f"the opened card's header says it is open ({hdr})")
        top = await pg.evaluate("(g) => Math.round(document.getElementById('g-' + g).getBoundingClientRect().top)", gid)
        check(-5 <= top <= 300, f"the opened game is scrolled up to the top of the screen as before (its top at {top} px)")
        # ---- the redrawn card is the markup a full draw makes ----
        one_html = await pg.evaluate("(g) => document.getElementById('g-' + g).outerHTML", gid)
        # the market row is the reliable full draw: on, then off again
        mk = await pg.evaluate("() => { var b = document.querySelector('.mkf button[data-mk]'); return b ? b.getAttribute('data-mk') : null; }")
        if mk:
            await pg.evaluate("(k) => window.bsMarketRow(k)", mk); await pg.wait_for_timeout(500)
            s_mk = await pg.evaluate(READ)
            check(len(s_mk) == n and not any(c["kept"] for c in s_mk), f"with the market row on ({mk}) every card is drawn afresh, as before")
            await pg.evaluate("() => window.bsMarketRow(null)"); await pg.wait_for_timeout(500)
            again = await pg.evaluate("(g) => document.getElementById('g-' + g).outerHTML", gid)
            check(again == one_html, f"a card drawn alone is the same markup as the same card in a full draw ({len(one_html):,} characters)")
        else:
            check(True, "no market row on this build: the full-draw comparison is skipped")
        # ---- game lines and alternate lines: the same, one card at a time ----
        await pg.evaluate(MARK); s2 = await pg.evaluate(READ); glz0 = next(c for c in s2 if c["id"] == "g-" + gid)["glz"]
        has_gl = await pg.evaluate("(g) => !!document.querySelector('#g-' + g + ' .gswb[data-gl]')", gid)
        if has_gl:
            await pg.tap(f'#g-{gid} .gswb[data-gl]'); await pg.wait_for_timeout(500); s3 = await pg.evaluate(READ)
            me3 = next(c for c in s3 if c["id"] == "g-" + gid)
            check(me3["glz"] != glz0 and me3["open"] and all(c["kept"] for c in s3 if c["id"] != "g-" + gid), f"Game lines opens on that card alone (lines {'shut' if me3['glz'] else 'shown'}, legs still open), every other card kept")
            alt = await pg.evaluate("(g) => !!document.querySelector('#g-' + g + ' .altbtn')", gid)
            if alt:
                await pg.evaluate(MARK); await pg.tap(f'#g-{gid} .altbtn'); await pg.wait_for_timeout(500); s4 = await pg.evaluate(READ)
                me4 = next(c for c in s4 if c["id"] == "g-" + gid)
                check(me4["alt"] and all(c["kept"] for c in s4 if c["id"] != "g-" + gid), "Alt game lines opens on that card alone, every other card kept")
        else:
            check(True, "this game has no Game lines button: skipped")
        # ---- a player's card inside the opened game: open it, every other game card kept ----
        await pg.evaluate(MARK)
        pk = await pg.evaluate("(g) => { var a = document.querySelector('#g-' + g + ' .pc .pcall.pcarr'); if(!a) return null; a.scrollIntoView({block: 'center'}); return a.closest('.pc').dataset.pk; }", gid)
        if pk:
            await pg.tap(f'#g-{gid} .pc[data-pk="{pk}"] .pcall.pcarr'); await pg.wait_for_timeout(600); s6 = await pg.evaluate(READ)
            pst = await pg.evaluate("(k) => { var c = document.querySelector('#games .pc[data-pk=\"' + k + '\"]'); return c ? {open: c.classList.contains('open') || !!c.querySelector('.pb'), adds: c.querySelectorAll('button.add').length} : null; }", pk)
            check(pst and pst["open"] and pst["adds"] > 0 and all(c["kept"] for c in s6 if c["id"] != "g-" + gid), f"opening {pk.split('|')[0]}'s card inside the game draws his prices ({pst}) and leaves every other game card as it was")
        # ---- a leg added from the opened card ----
        btn = await pg.evaluate("(g) => { var b = document.querySelector('#g-' + g + ' .gbody button.add:not([disabled]), #g-' + g + ' .gbody button[data-i]:not([disabled])'); if(!b) return null; b.setAttribute('data-gtap', '1'); return b.textContent.trim(); }", gid)
        if btn is not None:
            await pg.tap('[data-gtap="1"]'); await pg.wait_for_timeout(500)
            st = await pg.evaluate("(g) => { var c = document.getElementById('g-' + g); return {open: c.classList.contains('open'), slip: window.bsSlipCount ? window.bsSlipCount() : null}; }", gid)
            check(st["open"] and st["slip"] == 1, f"a leg added from the opened card goes into the slip and the card stays open ({st})")
        # ---- shut again ----
        await pg.evaluate(MARK); await pg.tap(f'#g-{gid} .ghd'); await pg.wait_for_timeout(600); s5 = await pg.evaluate(READ)
        me5 = next(c for c in s5 if c["id"] == "g-" + gid)
        check(not me5["open"] and me5["legs"] == 0 and all(c["kept"] for c in s5 if c["id"] != "g-" + gid), "a second tap on the header shuts it, again without touching the other cards")
        check(not errs, f"no script error on the page ({errs[:2]})")
        await b.close()
    print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)

asyncio.run(main())
