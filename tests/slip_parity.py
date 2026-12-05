"""One slip, four scripts (roadmap item 5): the boards' own slip (template.html), the Parlay Builder's (build_builder.py), the site-wide
sheet (slipdrawer.py) and a sport page's (sport_slip.py) must read the same slip the same way - the same legs, and a FanDuel link that
carries the same bets. Where a page cannot price one of the legs it must say so and send the reader to the page that can; it must
never send a partial slip without a word (12/1: the boards' slip did, with a leg added in the builder).
SITE=<built site> python3 tests/slip_parity.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, http.server, json, os, re, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
def pairs(href):
    m = re.findall(r"marketId(?:\[\d+\])?=([^&]+)&selectionId(?:\[\d+\])?=([^&]+)", href or ""); return sorted(m)   # one leg may come without the [0]: the same bet
READ = {
 "/build/": "() => ({n: document.querySelectorAll('#slipLegs li.l2').length, href: (document.querySelector('#sendfd') || {}).href || '', note: (document.querySelector('#fdnote') || {}).textContent || '', whole: null})",
 "/boards/": "() => { var a = document.querySelector('#bslipSend'); return {n: document.querySelectorAll('#bslipLegs li.l2').length, href: a.getAttribute('href') || '', note: document.querySelector('#bslipNote').textContent || '', whole: a.getAttribute('data-whole'), dk: (document.querySelector('#bslipDK') || {getAttribute: function(){ return 'true'; }}).getAttribute('aria-disabled')}; }",
 "/best/": "() => { var a = document.querySelector('.bsdr2 .books3 a.fd:not(.dk):not(.hr)'); return {n: document.querySelectorAll('.bsdr2 li.l2').length, href: a ? a.getAttribute('href') : '', note: (document.querySelector('.bsdr2 p.note') || {}).textContent || '', whole: null}; }",
 "/epl/": "() => { var a = document.querySelector('#bslipSend'); return {n: document.querySelectorAll('#bslipLegs li.l2').length, href: a.getAttribute('href') || '', note: document.querySelector('#bslipNote').textContent || '', whole: null}; }",
}
async def read(pg, path):
    await pg.goto(B + path); await pg.wait_for_timeout(2600)
    if path == "/best/": await pg.evaluate("window.bsDrawer.open()"); await pg.wait_for_timeout(2000)
    return await pg.evaluate(READ[path])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 1280, "height": 900}); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        # ---- the legs: an NFL leg the boards carry, one they do not (builder only), a Premier League leg with FanDuel's numbers, an NBA leg with none
        await pg.goto(B + "/boards/"); await pg.wait_for_timeout(2500)
        on_board = await pg.evaluate("() => { var b = [].slice.call(document.querySelectorAll('.addbs[data-k]')).filter(function(x){ return (x.dataset.k || '').indexOf('||') < 0 && !x.disabled; })[0]; return b ? b.dataset.k : null; }")
        await pg.goto(B + "/build/"); await pg.wait_for_timeout(2600)
        W = await pg.evaluate("window.bsSlip.week")
        both = await pg.evaluate("""(k) => window.bsSlip.load().then(function(){ var q = window.bsSlip.quote([k]); return q && q.legs.length ? 1 : 0; })""", on_board)
        off_board = await pg.evaluate("""() => { var b = [].slice.call(document.querySelectorAll('button[data-i]')).filter(function(x){ return x.offsetParent !== null; }); var out = null;
            for (var i = 0; i < b.length && !out; i++){ window.bsSlip.put([]); b[i].click(); var k = window.bsSlip.get()[0]; if (k && /Rush \\+ Rec Yards|^[^|]+\\|Under /.test(k)) out = k; }
            window.bsSlip.put([]); return out; }""")
        await pg.goto(B + "/epl/"); await pg.wait_for_timeout(1200)
        # 12/5: the first card's leg - but on a match day that match may be under way, and every slip rightly drops a leg whose game has
        # started (the test then failed on a Saturday morning). The first leg whose match is at least ten minutes off.
        epl = await pg.evaluate("""() => { localStorage.removeItem('bs_xslip');
            var b = [].slice.call(document.querySelectorAll('.grid .card[data-ko] .addbs[data-f]')).filter(function(x){ return +x.closest('.card').dataset.ko > Date.now() + 600000; })[0];
            if (!b) return null; b.click(); var x = JSON.parse(localStorage.getItem('bs_xslip') || '[]')[0]; localStorage.removeItem('bs_xslip'); return x; }""")
        check(bool(on_board and both and off_board and epl and epl.get("fd")), f"found the legs to test with: on the boards {on_board!r}, builder-only {off_board!r}, a linked Premier League leg {(epl or {}).get('id')!r}")
        if not (on_board and off_board and epl): print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1)
        nba = {"id": "4397002|pts|15", "n": "NBA Guy", "l": "15+ points", "p": 0.6, "g": "401910074", "gk": "MIN @ POR", "ko": 4102444800000, "sp": "nba"}
        async def put(keys, x):
            await pg.goto(B + "/build/"); await pg.wait_for_timeout(1500)
            await pg.evaluate("(a) => window.bsSlip.load().then(function(){ window.bsSlip.put(a[0]); if (a[1].length) localStorage.setItem('bs_xslip', JSON.stringify(a[1])); else localStorage.removeItem('bs_xslip'); try { localStorage.removeItem('bs_xnfl'); } catch(e){} })", [keys, x])
        # ---- 1. NFL only, every leg on the boards: all four agree
        await put([on_board], []); R = {u: await read(pg, u) for u in READ}
        want = pairs(R["/build/"]["href"])
        check(all(r["n"] == 1 for r in R.values()) and len(want) == 1 and all(pairs(r["href"]) == want for r in R.values()), f"one NFL leg the boards carry: every slip shows one leg and the same FanDuel bet ({[ (u, r['n'], len(pairs(r['href']))) for u, r in R.items()]})")
        # ---- 2. NFL only, with a builder-only leg: the boards send the reader to the builder, the other three agree
        await put([on_board, off_board], []); R = {u: await read(pg, u) for u in READ}; want = pairs(R["/build/"]["href"]); bd = R["/boards/"]
        check(len(want) == 2 and pairs(R["/best/"]["href"]) == want and pairs(R["/epl/"]["href"]) == want and R["/build/"]["n"] == R["/best/"]["n"] == R["/epl/"]["n"] == 2, f"with a builder-only leg added: builder, sheet and sport page carry both bets ({[(u, r['n'], len(pairs(r['href']))) for u, r in R.items()]})")
        check(bd["whole"] == "1" and bd["href"] == "/build/" and "Parlay Builder" in bd["note"] and "1 of your 2 legs" in bd["note"] and bd["dk"] == "true", f"the boards' slip cannot price that leg, so it sends no partial link: the button opens the whole slip in the builder and the note says so ({bd['note'][:90]!r})")
        # ---- 3. the mixed slip: two NFL legs (one builder-only), a Premier League leg, an NBA leg
        await put([on_board, off_board], [epl, nba]); R = {u: await read(pg, u) for u in READ}; want = pairs(R["/build/"]["href"]); bd = R["/boards/"]
        check(len(want) == 3 and pairs(R["/best/"]["href"]) == want and pairs(R["/epl/"]["href"]) == want, f"mixed slip: builder, sheet and sport page send the same three bets - two NFL and the Premier League leg ({[(u, len(pairs(r['href']))) for u, r in R.items()]})")
        check(all(r["n"] == 4 for u, r in R.items() if u != "/boards/") and bd["whole"] == "1" and bd["href"] == "/build/" and not pairs(bd["href"]), f"all four legs are listed on builder, sheet and sport page; the boards' slip still opens the whole slip instead of a partial link ({[(u, r['n']) for u, r in R.items()]})")
        # ---- 4. the mixed slip without the builder-only leg: now the boards agree too
        await put([on_board], [epl, nba]); R = {u: await read(pg, u) for u in READ}; want = pairs(R["/build/"]["href"])
        check(len(want) == 2 and all(pairs(r["href"]) == want for r in R.values()) and all(r["n"] == 3 for r in R.values()) and R["/boards/"]["whole"] is None, f"with every NFL leg on the boards, all four slips list three legs and send the same two bets ({[(u, r['n'], len(pairs(r['href']))) for u, r in R.items()]})")
        await put([], [])
        check(not errs, f"no script errors {errs[:2]}")
        await b.close(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
