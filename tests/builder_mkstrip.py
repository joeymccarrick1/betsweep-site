"""builder_mkstrip.py - the best-legs strip follows the "Bet by market" row (owner 12/3 12:28 AM: "When I press a prop like TD or pass
yards or whatever. Can you make it so that the best legs also get filtered?").

  - no market: the strip is the week's list as before (heading "Best legs near -110")
  - each market in the row: every card on the strip is that market (TDs: the TD market chosen under it), one card a player, the model's
    most likely first; non-TD cards are the player's rung nearest -110 and clear 50% (or, when none does, the heading says so)
  - Over / Under and the position buttons still apply; TD + Under says touchdown legs have no unders
  - Clear puts the week's list back; an Add on a filtered card goes into the slip
  SITE=<built site> python3 tests/builder_mkstrip.py
"""
import asyncio, functools, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)
READ = """()=>{var D=window.__BS, L=D.legs; return {head:(document.querySelector('#bq .bqh b')||{}).textContent||'', small:(document.querySelector('#bq .bqh small')||{}).textContent||'',
  empty:(document.querySelector('#bq .bqe')||{}).textContent||'',
  cards:[].map.call(document.querySelectorAll('#bq .bqc button[data-i]'),function(b){var l=L[+b.getAttribute('data-i')];return {pl:l.pl,m:l.m,p:l.p,o:l.o,pos:l.pos,u:!!l.u,i:l.i}})}}"""
async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block"); pg = await ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())
        await pg.goto(base + "/build/"); await pg.wait_for_function("window.__BS && document.querySelector('#bq .bqc') && document.querySelector('#mkf')", timeout=30000); await pg.wait_for_timeout(800)
        r0 = await pg.evaluate(READ); week = [c["pl"] + c["m"] for c in r0["cards"]]
        ck(r0["head"] == "Best legs near -110" and len(r0["cards"]) >= 2, f"no market: the week's list ({r0['head']}, {len(r0['cards'])})")
        mks = await pg.evaluate("[].map.call(document.querySelectorAll('#mkf .mkr button[data-mk]'),function(b){return b.getAttribute('data-mk')})")
        ck(len(mks) >= 4, f"the market row has markets ({mks})")
        def imp(o): return -o / (-o + 100) if o < 0 else 100 / (o + 100)
        for mk in mks:
            await pg.evaluate("k => document.querySelector('#mkf button[data-mk=\"' + k + '\"]').click()", mk); await pg.wait_for_timeout(350)
            r = await pg.evaluate(READ); cs = r["cards"]
            want = (await pg.evaluate("(document.querySelector('#mkf .mktd button.on')||{}).getAttribute ? document.querySelector('#mkf .mktd button.on').getAttribute('data-td') : 'Anytime TD'")) if mk == "TD" else mk
            if not cs: ck(bool(r["empty"]), f"{mk}: an empty strip says why ({r['empty']})")
            ck(all(c["m"] == want for c in cs), f"{mk}: every card is {want} ({sorted(set(c['m'] for c in cs))})")
            ck(len({c["pl"] for c in cs}) == len(cs), f"{mk}: one card a player")
            ck(all(cs[i]["p"] >= cs[i + 1]["p"] - 1e-9 for i in range(len(cs) - 1)), f"{mk}: the model's most likely first")
            if mk != "TD" and cs:
                low = "clears 50%" in r["small"] and "none" in r["small"]
                ck(low or all(c["p"] >= 0.5 for c in cs), f"{mk}: every card clears 50%, or the heading says none does ({r['small']})")
                # each card is that player's rung nearest -110 among the rungs between -250 and +200
                near = await pg.evaluate("""(a)=>{var L=window.__BS.legs;return a.map(function(c){var rs=L.filter(function(l){return l.pl===c.pl&&l.m===c.m&&!l.gl&&l.o!=null&&l.o>=-250&&l.o<=200});
                  function imp(o){return o<0?-o/(-o+100):100/(o+100)} var t=imp(-110);return rs.every(function(l){return Math.abs(imp(l.o)-t)>=Math.abs(imp(c.o)-t)-1e-9})})}""", cs)
                ck(all(near), f"{mk}: each card is the player's rung nearest -110")
            ck(r["head"].startswith("Best ") and r["head"] != "Best legs near -110", f"{mk}: the heading names the market ({r['head']})")
        # TD: a TD choice changes the strip; Under says no unders
        await pg.evaluate("document.querySelector('#mkf button[data-mk=\"TD\"]').click()"); await pg.wait_for_timeout(300)
        tds = await pg.evaluate("[].map.call(document.querySelectorAll('#mkf .mktd button[data-td]'),function(b){return b.getAttribute('data-td')})")
        for t in tds:
            await pg.evaluate("t => document.querySelector('#mkf .mktd button[data-td=\"' + t + '\"]').click()", t); await pg.wait_for_timeout(300)
            cs = (await pg.evaluate(READ))["cards"]; ck(all(c["m"] == t for c in cs), f"TD choice {t}: the strip follows it ({len(cs)} cards)")
        await pg.click('#bq button[data-side="under"]'); await pg.wait_for_timeout(300); r = await pg.evaluate(READ)
        ck(not r["cards"] and "no unders" in r["empty"], f"TD + Under: says touchdown legs have no unders ({r['empty']})")
        await pg.click('#bq button[data-side="over"]'); await pg.wait_for_timeout(200)
        # a non-TD market with Under and a position
        mk2 = next((m for m in mks if m in ("Receiving Yards", "Receptions", "Passing Yards")), None)
        if mk2:
            await pg.evaluate("k => document.querySelector('#mkf button[data-mk=\"' + k + '\"]').click()", mk2); await pg.wait_for_timeout(300)
            await pg.click('#bq button[data-side="under"]'); await pg.wait_for_timeout(300); cs = (await pg.evaluate(READ))["cards"]
            ck(all(c["m"] == "Under " + mk2 and c["u"] for c in cs), f"{mk2} + Under: unders of that market only ({len(cs)})")
            await pg.click('#bq button[data-side="over"]'); await pg.wait_for_timeout(200)
            pos = "QB" if mk2 == "Passing Yards" else "WR"
            await pg.click(f'#bq button[data-pos="{pos}"]'); await pg.wait_for_timeout(300); cs = (await pg.evaluate(READ))["cards"]
            ck(all(c["pos"] == pos for c in cs) and len(cs) >= 1, f"{mk2} + {pos}: that position only ({len(cs)})")
            if cs:
                i = cs[0]["i"]; await pg.evaluate("i => document.querySelector('#bq .bqc button[data-i=\"' + i + '\"]').click()", i); await pg.wait_for_timeout(300)
                on = await pg.evaluate("i => !!document.querySelector('#slipLegs [data-i=\"' + i + '\"]')", i)
                ck(on, "an Add on a filtered card goes into the slip")
            await pg.click('#bq button[data-pos=""]'); await pg.wait_for_timeout(200)
        await pg.evaluate("document.querySelector('#mkf .mkx').click()"); await pg.wait_for_timeout(400); r = await pg.evaluate(READ)
        ck(r["head"] == "Best legs near -110" and [c["pl"] + c["m"] for c in r["cards"]][:len(week)] == week[:len(r["cards"])], f"Clear: the week's list is back ({r['head']}, {len(r['cards'])})")
        ck(not errs, f"no script error ({errs[:2]})")
        await b.close()
    srv.shutdown(); print(f"builder_mkstrip: {OK[0]} checks passed, {len(BAD)} failed"); sys.exit(1 if BAD else 0)
asyncio.run(main())
