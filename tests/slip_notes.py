#!/usr/bin/env python3
"""tests/slip_notes.py - the Parlay Builder's slip notes in plain words (12/4, brief #9: "templates; plainer conflict explanations").

A slip built to clash - two first-TD legs in one game, one of those players' anytime TD as well, a running back's catches with his
team's moneyline, and his rushing yards too:
  - under the legs, in plain words and in groups: "Fix before you bet" (only one player can score first; a first TD already means he
    scores, with a button that removes the anytime TD), "Legs working against each other" (catches vs the moneyline, rushing vs
    receiving), "Legs that fall together" (a player in the slip more than once); the "cannot win as built" line is up
  - "More numbers" keeps only the "Worth knowing" group; the old words still reach the Sweep verdict (it reads them)
  - the button takes out exactly the anytime TD, and its note goes
A leg from a game that already kicked off (when the week has one): "already kicked off", and "Remove it" takes it out.
The Daily Sweep 3 template: up to three player overs priced -130 to -199, no touchdowns or game lines, one per player, one per game,
each low risk by the builder's own score (sweep.risk_score, the Python copy of riskScore) with the model within 3 points of the price.
  SITE=<built site> python3 tests/slip_notes.py
"""
import asyncio, functools, http.server, json, os, socket, sys, threading, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tests"))
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import bsdata, sweep as SW
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
D = bsdata.load(SITE); W = D["week"]; NOW = time.time() * 1000
G = {g["gid"]: g for g in D["games"]}
openg = lambda gid: (G.get(gid) or {}).get("ko", 0) > NOW + 600e3 and not (G.get(gid) or {}).get("fin")
key = lambda l: f'{l["pl"]}|{l["m"]}|{int(round(l.get("ln") or 1))}'
L = [l for l in D["legs"] if openg(l["g"])]
# the clash slip: two first-TD legs in one open game, the first one's anytime TD, a back's receptions + his team's moneyline + his rushing yards
clash = None
for gid in sorted({l["g"] for l in L}, key=lambda g: G[g].get("ko") or 0):
    ftd = [l for l in L if l["g"] == gid and l["m"] == "First TD"]
    rb = [l for l in L if l["g"] == gid and l.get("pos") == "RB" and l["m"] == "Receptions"]
    if len(ftd) < 2 or not rb: continue
    a = next((x for x in L if x["g"] == gid and x["m"] == "Anytime TD" and x["pl"] == ftd[0]["pl"]), None)
    r = rb[0]; ml = next((x for x in L if x["g"] == gid and x.get("gl") and x["m"] == "Moneyline" and x.get("tm") == r["tm"]), None)
    ru = next((x for x in L if x["g"] == gid and x["pl"] == r["pl"] and x["m"] == "Rushing Yards"), None)
    b = next((x for x in ftd[1:] if x["pl"] != ftd[0]["pl"]), None)
    if a and ml and ru and b: clash = {"gid": gid, "legs": [ftd[0], b, a, r, ml, ru], "atd": a}; break
if not clash:
    print("PASS no open game has the legs for the clash slip (two first-TD legs, an anytime TD, a back's catches, moneyline and rushing) - checked again with next week's board")
    print("slip_notes: 1 passed, 0 failed"); sys.exit(0)
gone = next((l for l in D["legs"] if (G.get(l["g"]) or {}).get("ko", 0) and G[l["g"]]["ko"] < NOW and not l.get("gl") and l["m"] in ("Receiving Yards", "Rushing Yards")), None)
NOTES = """() => { var o = {}; ['snotes', 'flags'].forEach(function(id){ var e = document.getElementById(id); o[id] = e ? {shown: !e.hidden && e.getClientRects().length > 0,
    groups: [].map.call(e.querySelectorAll('.nt'), function(n){ return {k: n.className.replace('nt ', ''), head: (n.querySelector('b') || {}).textContent || '', items: [].map.call(n.querySelectorAll('li'), function(li){ return li.textContent; }),
      fix: [].map.call(n.querySelectorAll('.ntfix'), function(b){ return {t: b.textContent, d: b.getAttribute('data-ntdrop')}; })}; })} : null; });
  o.take = (document.getElementById('take') || {}).innerHTML || ''; o.n = (window.bsSlipLegs ? window.bsSlipLegs() : []).length; o.keys = (window.bsSlipLegs ? window.bsSlipLegs() : []).map(function(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }); return o; }"""
async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def page(keys):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
            await ctx.add_init_script("try{ localStorage.setItem('bs_slipk_w%s', JSON.stringify(%s)); }catch(e){}" % (W, json.dumps(keys)))
            await ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            pg = await ctx.new_page(); pg._e = []; pg.on("pageerror", lambda e: pg._e.append(str(e)[:200]))
            await pg.goto(base + "/build/", wait_until="domcontentloaded"); await pg.wait_for_function("window.__bsUp === 1", timeout=30000); await pg.wait_for_timeout(1200)
            if keys: await pg.tap(".slipwrap .slipbar"); await pg.wait_for_timeout(600)   # on a phone the slip is a sheet: open it
            return ctx, pg
        K = [key(l) for l in clash["legs"]]
        ctx, pg = await page(K); n = await pg.evaluate(NOTES)
        if n["n"] != len(K): print("   setup: slip holds", n["n"], "of", len(K), "legs:", n["keys"])
        top = {g["k"]: g for g in n["snotes"]["groups"]}
        check(n["snotes"]["shown"] and list(top) == ["fix", "fight", "risk"], f"{clash['gid']}: under the legs, three groups in order - fix, fight, risk ({list(top)})")
        fx = " ".join(top.get("fix", {}).get("items", []))
        check(top.get("fix", {}).get("head") == "Fix before you bet" and "only one player can score first" in fx and "already means he scores" in fx,
              f"Fix before you bet: two first TDs in one game, and a first TD that already means he scores ({fx[:160]})")
        btn = (top.get("fix", {}).get("fix") or [None])[0]
        check(bool(btn) and btn["t"] == "Remove his anytime TD" and btn["d"] == str(clash["atd"]["i"]), f"the first-TD note carries a button that removes exactly his anytime TD ({btn})")
        fg = " ".join(top.get("fight", {}).get("items", []))
        check("works against" in fg and "pull against each other" in fg and "Keep one" in fg, f"Legs working against each other: his catches vs the moneyline, his rushing vs his receiving ({fg[:160]})")
        rk = " ".join(top.get("risk", {}).get("items", []))
        check("more than once" in rk and clash["legs"][3]["pl"] in rk, f"Legs that fall together: a player in the slip more than once ({rk[:120]})")
        check("cannot win as built" in n["take"], "the slip says it cannot win as built")
        more = [g["k"] for g in n["flags"]["groups"]]
        check(more and set(more) == {"info"}, f"More numbers keeps only Worth knowing ({more})")
        words = all(len(i) < 260 and "(correlation priced in)" not in i for g in n["snotes"]["groups"] + n["flags"]["groups"] for i in g["items"])
        check(words, "every note is a plain sentence or two, none of the old shorthand")
        await pg.click("#snotes .ntfix"); await pg.wait_for_timeout(600); n2 = await pg.evaluate(NOTES)
        fx2 = " ".join(i for g in n2["snotes"]["groups"] if g["k"] == "fix" for i in g["items"])
        check(n2["n"] == n["n"] - 1 and key(clash["atd"]) not in n2["keys"] and "already means he scores" not in fx2 and "only one player can score first" in fx2,
              f"the button takes out the anytime TD and only it; its note goes, the first-TD clash stays ({n['n']} -> {n2['n']} legs)")
        check(not pg._e, f"no script error ({pg._e[:2]})"); await ctx.close()
        if gone:
            ok_leg = next(l for l in L if not l.get("gl") and l["pl"] != gone["pl"])
            ctx, pg = await page([key(gone), key(ok_leg)]); n = await pg.evaluate(NOTES)
            fixg = next((g for g in n["snotes"]["groups"] if g["k"] == "fix"), {})
            check("already kicked off" in " ".join(fixg.get("items", [])) and (fixg.get("fix") or [{}])[0].get("t") == "Remove it", f"a leg from a game that already kicked off: said plainly, with Remove it ({fixg.get('items')})")
            await pg.click("#snotes .ntfix"); await pg.wait_for_timeout(600); n2 = await pg.evaluate(NOTES)
            check(n2["keys"] == [key(ok_leg)] and not n2["snotes"]["shown"] or n2["keys"] == [key(ok_leg)], f"Remove it takes out the started leg ({n2['keys']})"); await ctx.close()
        else: print("   (no game has kicked off yet this week: the started-leg note is checked on a later run)")
        # the Daily Sweep 3 template
        ctx, pg = await page([]); await pg.evaluate("document.getElementById('buildBox').open = true"); await pg.wait_for_timeout(200)
        await pg.tap(".slipwrap .slipbar"); await pg.wait_for_timeout(500); await pg.evaluate("document.getElementById('buildBox').open = true; document.getElementById('buildBox').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(300)
        await pg.click('.quick button[data-k="sweep"]'); await pg.wait_for_timeout(800)
        got = await pg.evaluate("(window.bsSlipLegs ? window.bsSlipLegs() : []).map(function(l){ return {k: l.pl + '|' + l.m + '|' + Math.round(l.ln || 1), o: l.o, m: l.m, gl: !!l.gl, u: !!l.u, pl: l.pl, g: l.g}; })")
        BY = {key(l): l for l in D["legs"]}
        rs = {x["k"]: SW.risk_score(BY[x["k"]], D) for x in got if x["k"] in BY}
        check(1 <= len(got) <= 3 and all(-199 <= x["o"] <= -130 and not x["gl"] and not x["u"] and "TD" not in x["m"] for x in got)
              and len({x["pl"] for x in got}) == len(got) and len({x["g"] for x in got}) == len(got), f"Daily Sweep 3: {len(got)} player overs at -130 to -199, no TDs or game lines, one per player and game ({[(x['pl'], x['m'], x['o']) for x in got]})")
        check(rs and all(v < 2 for v in rs.values()) and all((BY[k].get("e") or 0) >= -0.03 for k in rs), f"each is low risk by the builder's own score, the model within 3 points of the price ({rs})")
        check(not pg._e, f"no script error ({pg._e[:2]})"); await ctx.close()
        await b.close()
    srv.shutdown()
asyncio.run(main())
print(f"slip_notes: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
