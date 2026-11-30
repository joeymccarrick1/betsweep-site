#!/usr/bin/env python3
"""tests/mkt_row.py - owner 11/29 1:30 AM: "I want a button slider at the top of the parlay builder under the best legs near -110 that has
TDs (give me anytime, first, 2+, 3+ options), Pass Yards, Pass TD, Rushing Yards, Receiving yards, receptions, longest reception ... When
you press that button I want the scorecards to open up with all available filtered bets ... those buttons can gray out and not be used when
the button slider is in use."

Checks, on a 390px phone, both themes: the "Bet by market" row sits right under the best-legs strip and names only markets with a leg still
to bet; Receptions opens every game still to come with one Receptions box per player (slider on the line, no other markets, no game-line
grid) and grays out that card's Game lines / Player legs buttons; a tap on a header does not close it; the TD sub-row (Anytime / First /
2+ / 3+) shows only under TDs, and picking 2+ switches every touchdown box to 2+; a second tap on the market puts the cards back with the
buttons working; no script errors.
11/29 7:36 AM (owner: "don't allow a user to hit all props on a player ... sort when available by each teams QB RB WR TE respectively ... condense
the leg cards"): no All props button in the market view, each team's players run QB, RB, WR, TE, the cards are the short kind (.pc.mkc) and
Over / Under never sits on top of the line, slider, dots or name. 7:37 AM ("put the short link on the daily sweep"): the home page's Daily Sweep
card shows its betsweep.co/b/ short link. Port 8928."""
import asyncio, functools, http.server, os, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8928
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + msg)
STATE = """() => { var cs = [].slice.call(document.querySelectorAll('#games > .gcard:not(.off)'));
  return cs.map(function(c){ var pcs = [].slice.call(c.querySelectorAll('.pc'));
    return {id: c.id, pcs: pcs.length, boxes: pcs.map(function(p){ return [].slice.call(p.querySelectorAll('.pb')).map(function(b){ return b.dataset.m; }).join(','); }),
      rng: pcs.filter(function(p){ return p.querySelector('.pb .rng') || p.querySelector('.pb .pbline'); }).length,
      td: [].slice.call(c.querySelectorAll('.pb.td .seg button.on')).map(function(b){ return b.textContent.trim(); }),
      pos: [].slice.call(c.querySelectorAll('.mkb .gteamlist')).map(function(t){ return [].slice.call(t.querySelectorAll('.pc .pz')).map(function(z){ return z.textContent.trim(); }); }),
      band: pcs.filter(function(p){ var h = p.querySelector('.pch'); return h && h.classList.contains('tband') && /^#/.test(h.style.getPropertyValue('--tc1')) && getComputedStyle(h).backgroundImage.indexOf('gradient') >= 0; }).length,
      all: c.querySelectorAll('.pcall').length, mkc: c.querySelectorAll('.pc.mkc').length,
      hit: pcs.filter(function(p){ var h = p.querySelector('.pbh'); if(!h || !h.getClientRects().length) return false; var r = h.getBoundingClientRect();
        return [].some.call(p.querySelectorAll('.pbm *, .pch *, .pbline, .rng'), function(x){ var q = x.getBoundingClientRect(); return q.width && q.right > r.left + 1 && q.left < r.right - 1 && q.bottom > r.top + 1 && q.top < r.bottom - 1 && !h.contains(x); }); }).length,
      dis: [].slice.call(c.querySelectorAll('.gsw .gswb[data-gl], .gsw .gswb[data-gp]')).map(function(b){ return b.disabled; }), grid: !!c.querySelector('.glgrid'), note: !!c.querySelector('.mkb .mke')}; }); }"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("dark", "light"):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=theme)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(2200)
            row = await pg.evaluate("(function(){ var r = document.getElementById('mkf'); if(!r) return null; var bq = document.getElementById('bq'); return {after: bq ? r.previousElementSibling === bq : true, mk: [].slice.call(r.querySelectorAll('[data-mk]')).map(function(b){ return b.dataset.mk; }), td: !r.querySelector('.mktd').getClientRects().length}; })()")
            up = await pg.evaluate("document.querySelectorAll('#games > .gcard:not(.off):not(.done)').length")
            if not row:
                check(up == 0, f"builder, {theme}: no market row only when no game is left to bet ({up} to come)"); await ctx.close(); continue
            check(row["after"] and len(row["mk"]) >= 2 and row["td"], f"builder, {theme}: the market row sits under the best legs near -110 with {row['mk']}, the TD choices folded away")
            if "Receptions" in row["mk"]:
                await pg.tap('#mkf [data-mk="Receptions"]'); await pg.wait_for_timeout(700); s = await pg.evaluate(STATE); live = [c for c in s if c["pcs"]]
                check(live and all(set(c["boxes"]) == {"Receptions"} and c["rng"] == c["pcs"] and not c["grid"] and c["dis"] and all(c["dis"]) for c in live) and all(c["pcs"] or c["note"] or not c["dis"] for c in s),
                      f"builder, {theme}: Receptions opens {len(live)} games with {sum(c['pcs'] for c in live)} players, one Receptions box and line each, no other markets or price grid, the two buttons grayed out")
                PO = {"QB": 0, "RB": 1, "FB": 1, "WR": 2, "TE": 3}
                inorder = all(all(PO.get(a, 4) <= PO.get(b, 4) for a, b in zip(t, t[1:])) for c in live for t in c["pos"])
                check(all(c["all"] == 0 and c["mkc"] == c["pcs"] for c in live) and inorder and not any(c["hit"] for c in live),
                      f"builder, {theme}: short cards with no All props, each team QB-RB-WR-TE ({live[0]['pos']}), Over/Under clear of everything ({sum(c['hit'] for c in live)} overlaps)")
                check(all(c["band"] == c["pcs"] for c in live), f"builder, {theme}: every card's top line has its team-color banner ({sum(c['band'] for c in live)} of {sum(c['pcs'] for c in live)})")
                gid = live[0]["id"]; await pg.tap(f"#{gid} .ghd"); await pg.wait_for_timeout(400); s2 = {c["id"]: c for c in await pg.evaluate(STATE)}
                check(s2[gid]["pcs"] == live[0]["pcs"], f"builder, {theme}: a tap on a header leaves the market view open")
            if "TD" in row["mk"]:
                await pg.tap('#mkf [data-mk="TD"]'); await pg.wait_for_timeout(700)
                sub = await pg.evaluate("[].slice.call(document.querySelectorAll('#mkf .mktd button')).filter(function(b){ return b.getClientRects().length; }).map(function(b){ return [b.dataset.td, b.classList.contains('on')]; })")
                s = await pg.evaluate(STATE); tds = [t for c in s for t in c["td"]]
                check(len(sub) >= 2 and sub[0] == ["Anytime TD", True] and tds and set(tds) == {"Anytime"}, f"builder, {theme}: TDs shows the choices {[x[0] for x in sub]} with Anytime on, and {len(tds)} touchdown boxes on Anytime")
                if any(x[0] == "2+ TD" for x in sub):
                    await pg.tap('#mkf [data-td="2+ TD"]'); await pg.wait_for_timeout(700); s = await pg.evaluate(STATE); tds = [t for c in s for t in c["td"]]
                    check(tds and set(tds) == {"2+"}, f"builder, {theme}: 2+ switches all {len(tds)} touchdown boxes to 2+")
                cur = "TD"
            else: cur = "Receptions"
            if cur in row["mk"]:
                await pg.tap(f'#mkf [data-mk="{cur}"]'); await pg.wait_for_timeout(600); s = await pg.evaluate(STATE)
                hid = await pg.evaluate("!document.querySelector('#mkf .mktd').getClientRects().length && !document.querySelector('#mkf .mkx').getClientRects().length")
                check(all(not any(c["dis"]) for c in s) and sum(c["pcs"] for c in s) == 0 and hid, f"builder, {theme}: a second tap clears the market, the cards close and their buttons work again")
            # owner 11/29 10:29 PM: past the row, the same market buttons ride along under the header
            d0 = await pg.evaluate("(function(){ var d = document.getElementById('mkdock'); return !!(d && d.getClientRects().length); })()")
            await pg.evaluate("window.scrollTo(0, document.getElementById('mkf').getBoundingClientRect().bottom + scrollY + 400)"); await pg.wait_for_timeout(700)
            d1 = await pg.evaluate("(function(){ var d = document.getElementById('mkdock'), n = document.querySelector('nav.nav'), t = document.querySelector('.top'); if(!d || !d.getClientRects().length) return null; var tb = t.getBoundingClientRect().height ? t.getBoundingClientRect().bottom : n.getBoundingClientRect().bottom, r = d.getBoundingClientRect(); return {gap: Math.round(r.top - tb), mk: [].slice.call(d.querySelectorAll('[data-mk]')).map(function(b){ return b.dataset.mk; }), hit: document.elementFromPoint(r.left + 40, r.top + r.height / 2) && d.contains(document.elementFromPoint(r.left + 40, r.top + r.height / 2))}; })()")
            check(not d0 and d1 and abs(d1["gap"]) <= 2 and d1["mk"] == row["mk"] and d1["hit"], f"builder, {theme}: scrolled past the market row, its buttons sit right under the header ({d1 and d1['gap']}px gap, {d1 and len(d1['mk'])} markets) and hidden at the top")
            if d1:
                k = row["mk"][0]; await pg.tap(f'#mkdock [data-mk="{k}"]'); await pg.wait_for_timeout(700)
                r = await pg.evaluate("(function(){ var b = document.querySelector('#mkf [data-mk].on'), r = document.querySelector('#mkf .mkr').getBoundingClientRect(); return {on: b && b.dataset.mk, seen: r.top >= 0 && r.bottom <= innerHeight, mkon: document.body.classList.contains('mkon')}; })()")
                await pg.evaluate("window.bsMarketRow(null)"); await pg.wait_for_timeout(400)
                check(r["on"] == k and r["mkon"] and r["seen"], f"builder, {theme}: a tap on {k} in the docked row turns it on and brings the full row (TD choices, Clear) back into view")
            check(not errs, f"builder, {theme}: no script errors ({errs[:2]})")
            await pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
            sw = await pg.evaluate("(function(){ var a = [].slice.call(document.querySelectorAll('#sweep .promo.sweep')).filter(function(x){ return !x.hidden; })[0]; if(!a) return null; var s = a.querySelector('.slink'); return s && s.getClientRects().length ? s.querySelector('code').textContent : ''; })()")
            check(sw is None or (sw or "").startswith("betsweep.co/b/w"), f"home, {theme}: the Daily Sweep card shows its short link ({sw})")
            await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
