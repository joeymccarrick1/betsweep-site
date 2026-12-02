"""The two Premier League pages that need a sportsbook's saved prices (roadmap item 9, 12/1): /epl/shop/ and /epl/boost/.
Line shop: on every row the price marked "best" really pays more, "Add at FanDuel" is not offered where DraftKings pays more, and each
book's cut is the three prices' own arithmetic. Boost finder: the slip it shows is one leg per match, its FanDuel link carries exactly
those legs, its chance and price are the page's own rule (the lower of the model's chance and 0.93 / price, multiplied), and the rules
on the form are obeyed. Both fit a phone and throw no script error.
SITE=<built site> python3 tests/epl_tools.py   (BASE=http://host:port to use a server that is already up)"""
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
def dec(o): return 1 + o / 100 if o > 0 else 1 + 100 / -o
def num(t):
    m = re.search(r"[+\-−]\d+", t or ""); return int(m.group(0).replace("−", "-")) if m else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844})
        # 12/2: the Boost finder drops a match at its kickoff, so on a match day this test failed for the hour between a board's build and its
        # next one (found with four matches under way). The page's clock is set to when its board was built, before every match on it.
        try:
            import datetime as _dt
            built = json.load(open(os.path.join(SITE, "epl", "board.json"), encoding="utf-8")).get("built")
            await ctx.add_init_script(f"Date.now = function(){{ return {int(_dt.datetime.fromisoformat(built.replace('Z', '+00:00')).timestamp() * 1000)}; }};")
        except Exception: pass
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
        # ---- line shop
        await pg.goto(B + "/epl/shop/"); await pg.wait_for_timeout(900)
        R = await pg.evaluate("""() => [].map.call(document.querySelectorAll('.shopm'), function(c){ return {rows: [].map.call(c.querySelectorAll('tbody tr'), function(r){ var t = r.querySelectorAll('td');
            return {lab: t[0].querySelector('b').textContent, fd: t[1].textContent, fdc: t[1].className, dk: t[2].textContent, dkc: t[2].className, add: !!t[0].querySelector('a.fdl'), href: (t[0].querySelector('a.fdl') || {href: ''}).href}; }), hold: c.querySelector('.hold').textContent}; })""")
        rows = [r for c in R for r in c["rows"]]
        if not rows: check(True, "line shop: no match is priced in this build - nothing to compare")
        else:
            bad = [r for r in rows if num(r["fd"]) is not None and num(r["dk"]) is not None and (("best" in r["fdc"]) != (dec(num(r["fd"])) > dec(num(r["dk"])) + 1e-9) or ("best" in r["dkc"]) != (dec(num(r["dk"])) > dec(num(r["fd"])) + 1e-9))]
            check(not bad, f"line shop: on all {len(rows)} rows of {len(R)} matches the price marked best is the one that pays more ({bad[:1]})")
            check(not [r for r in rows if r["add"] and "best" in r["dkc"]] and all("addToBetslip?marketId" in r["href"] for r in rows if r["add"]), "line shop: Add at FanDuel is not offered where DraftKings pays more, and where offered it is a betslip link")
            holds = 0; wrong = []
            for c in R:
                f = [num(r["fd"]) for r in c["rows"]]; m = re.search(r"FanDuel keeps ([\d.]+)%", c["hold"])
                if len(f) == 3 and all(x is not None for x in f) and m:
                    holds += 1; h = (sum(1 / dec(x) for x in f) - 1) * 100
                    if abs(h - float(m.group(1))) > 0.051: wrong.append((f, m.group(1), round(h, 2)))
            check(holds == 0 or not wrong, f"line shop: FanDuel's cut on each market is its three prices' own arithmetic ({holds} markets; {wrong[:1]})")
        check(await pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "line shop: fits a phone screen without sideways scroll")
        # ---- boost finder
        await pg.goto(B + "/epl/boost/"); await pg.wait_for_timeout(900)
        D = await pg.evaluate("window.__BZ"); legs = {(l["t"], D["games"][l["g"]]["at"]): l for l in (D or {}).get("legs", [])}      # "Both teams to score" is on every match: a leg is its words AND its match
        READ = """() => { var c = document.querySelector('#bzout .card.best'); if (!c) return {none: (document.querySelector('#bzout .none') || {}).textContent || ''};
            return {legs: [].map.call(c.querySelectorAll('.legs li'), function(li){ return {t: li.querySelector('b').childNodes[0].textContent, m: (li.querySelector('.bzm') || {}).textContent || '', s: li.querySelector('span').textContent}; }),
                    nums: [].map.call(c.querySelectorAll('.nums b'), function(x){ return x.textContent; }), href: c.querySelector('a.bsbtn').href, cards: document.querySelectorAll('#bzout .card').length}; }"""
        v = await pg.evaluate(READ)
        if not D or len((D or {}).get("games", {})) < 3: check("none" in v and "match" in v.get("none", ""), f"boost finder: fewer than three matches are priced, and the page says so ({v.get('none', '')[:60]!r})")
        else:
            L = [legs.get((x["t"], x["m"])) for x in v.get("legs", [])]
            check(len(L) == 3 and all(L) and len({l["g"] for l in L}) == 3, f"boost finder: three legs, one from each of three matches ({[x['t'] for x in v.get('legs', [])]})")
            ids = sorted(re.findall(r"marketId%5B\d%5D=([^&]+)&selectionId%5B\d%5D=([^&]+)|marketId\[\d\]=([^&]+)&selectionId\[\d\]=([^&]+)", v.get("href", "")))
            got = sorted((a or c, b_ or d) for a, b_, c, d in ids)
            check(all(L) and got == sorted((str(l["fm"]), str(l["fs"])) for l in L), "boost finder: the FanDuel link carries exactly the three legs shown")
            if all(L):
                P = 1.0; Dd = 1.0
                for l in L: P *= min(l["p"], 0.93 / dec(l["o"])); Dd *= dec(l["o"])
                m = re.search(r"about (\d+)%", " ".join(v["nums"]))
                check(bool(m) and abs(int(m.group(1)) - round(P * 100)) <= 1 and P * Dd - 1 < 0.0001, f"boost finder: its chance is the page's own rule ({m and m.group(1)}% against {P * 100:.1f}%) and no slip is in front before the boost ({(P * Dd - 1) * 100:+.1f}%)")
            await pg.select_option("#bzn", "2"); await pg.wait_for_timeout(200); v2 = await pg.evaluate(READ)
            check(len(v2.get("legs", [])) == 2, "boost finder: asking for two legs gives two")
            await pg.select_option("#bzleg", "100"); await pg.wait_for_timeout(200); v3 = await pg.evaluate(READ)
            check("none" in v3 or all((legs.get((x["t"], x["m"])) or {"o": -999})["o"] >= 100 for x in v3.get("legs", [])), "boost finder: 'each leg at least +100' leaves no shorter leg on the slip")
            await pg.select_option("#bzleg", ""); await pg.uncheck("#bzpl"); await pg.wait_for_timeout(200); v4 = await pg.evaluate(READ)
            check("none" in v4 or all((legs.get((x["t"], x["m"])) or {}).get("gl") == 1 for x in v4.get("legs", [])), "boost finder: with player legs off, only match lines are used")
            await pg.uncheck("#bzgl"); await pg.wait_for_timeout(200); v5 = await pg.evaluate(READ)
            check("Tick match lines" in v5.get("none", ""), "boost finder: with both kinds off it asks for one")
        check(await pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "boost finder: fits a phone screen without sideways scroll")
        check(not errs, f"no script errors {errs[:2]}")
        await b.close(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
