"""Price-only legs: the FanDuel legs the model has no projection for (owner 12/5 4:07 PM: "Yes we'll want them. These are situational
players who could get yards based off their opportunity. Restrepo probably playin a bit more with Dike on IR and Wandale out.").
Checks, from the build's files and on the built Parlay Builder at phone size:
  - builder_data.json keeps them out of "legs" (what every pick, grade and record reads) and carries them under "nm": FanDuel's price
    as the chance, edge 0, no projection, a "No model read" flag in the flags and in the warning, at least "Some risk" (sweep.py),
    numbered after the model's legs, no market the model also prices for the same player;
  - the betslip files and the Live page's legs carry every one of them;
  - on the page: the legs are there, a slip holding one says "no model read" on the leg with a risk tag and a slip note, the player's
    card shows a dash for the model's chance and the edge and its + Add puts the leg in the slip, and no quick slip (Daily Sweep,
    Anchor, Value, Moonshot) and no "Build me a +N" result ever uses one.
  IN=<in dir> OUT=<out dir> SITE=<site dir> python3 tests/nm_legs.py"""
import asyncio, json, os, re, sys, threading, http.server, functools
HERE = os.path.dirname(os.path.abspath(__file__)); GP = os.path.join(HERE, "..")
sys.path.insert(0, GP)
OUT = os.environ.get("OUT") or os.path.join(GP, "out")
ROOT = os.environ.get("SITE") or os.path.join(GP, "site")
IN = os.environ.get("IN") or os.path.join(GP, "in")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
key = lambda l: f'{l["pl"]}|{l["m"]}|{int(float(l.get("ln") or 1) + 0.5)}'

import sweep as SW
from nmlegs import fold
D = json.load(open(os.path.join(OUT, "builder_data.json")))
NM = D.get("nm")
check(isinstance(NM, list), f'builder_data.json carries the price-only legs under "nm" ({len(NM or [])} legs)')
NM = NM or []
check(not any(l.get("nm") for l in D["legs"]), 'no price-only leg in "legs" (the list every pick, grade and record reads)')
lb = json.load(open(os.path.join(IN, "legboard.json")))["values"] if os.path.exists(os.path.join(IN, "legboard.json")) else []
num = lambda x: (lambda s: float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else None)(str(x).replace("%", "").replace("+", "").replace(",", "").strip())
priced_no_model = [r for r in lb[1:] if len(r) >= 17 and r[0] and "defense" not in r[0].lower() and num(r[10]) is None and num(r[12]) is not None and num(r[3]) is not None and r[6] not in ("OUT", "BYE")]
check(not priced_no_model or len(NM) > 0, f"Leg Board rows with a price and no model % ({len(priced_no_model)}) show up as price-only legs ({len(NM)})")
bad = [key(l) for l in NM if not (l.get("nm") == 1 and abs(l["p"] - l["bk"]) < 1e-9 and l["e"] == 0 and l.get("proj") is None)]
check(not bad, f"every price-only leg is FanDuel's price, edge 0, no projection ({len(bad)} not: {bad[:3]})")
bad = [key(l) for l in NM if not (any(f[1] == "No model read" for f in l.get("fh") or []) and "No model read" in (l.get("w") or ""))]
check(not bad, f'every one carries the "No model read" flag and warning ({len(bad)} not: {bad[:3]})')
tags = [SW.risk_tag(SW.risk_score(l, D)) for l in NM]
check(all(t in ("Some risk", "High risk") for t in tags), f"every one is at least Some risk ({sum(1 for t in tags if not t)} untagged)")
n0 = len(D["legs"])
check(all(l["i"] >= n0 for l in NM) and len({l["i"] for l in NM}) == len(NM), "numbered after the model's legs, each its own number")
check(len({key(l) for l in NM}) == len(NM), "no leg twice")
mpm = {(fold(l["pl"]), l["m"]) for l in D["legs"] if not l.get("gl")}
both = [key(l) for l in NM if (fold(l["pl"]), l["m"]) in mpm]
check(not both, f"no market the model also prices for that player ({both[:3]})")
gids = {g["gid"] for g in D["games"]}
check(all(l["g"] in gids and l["tm"] in l["g"].split("-") and l["opp"] in l["g"].split("-") for l in NM), "each sits in a game this week, on one of its two teams")
SL = json.load(open(os.path.join(OUT, "slip_legs.json")))["legs"]
miss = [key(l) for l in NM if key(l) not in SL]
check(not miss, f"the betslip file prices every one ({len(miss)} missing: {miss[:3]})")
try:
    s = open(os.path.join(OUT, "live_more.js")).read(); LX = json.loads(s[s.index("{"):s.rindex("}") + 1])["extra"]
    lk = {key(x) for x in LX if x.get("nm")}
    miss = [key(l) for l in NM if key(l) not in lk]
    check(not miss, f"the Live page tracks every one ({len(miss)} missing: {miss[:3]})")
except FileNotFoundError:
    print("note: out/live_more.js not built here - Live check skipped")

# the player pages (build_players.py): each price-only player has a page whose props show his lines with a dash for Model and Edge
try:
    import plydata as _PD
    byp = {}
    for l in NM: byp.setdefault(l["pl"], []).append(l)
    miss = []
    for pl, ls in byp.items():
        f = os.path.join(ROOT, "player", _PD.slugify(pl), "index.html")
        if not os.path.exists(f): miss.append(f"{pl}: no page"); continue
        h = open(f, encoding="utf-8").read()
        n_ = h.count('class="mp nmr"')
        if n_ < len(ls): miss.append(f"{pl}: {n_} of {len(ls)} lines")
    check(not miss, f"each price-only player's page lists his lines with no model read ({len(byp)} players; {miss[:3]})")
except Exception as e:
    check(False, f"player pages readable ({e})")

READ = """() => { var ls = window.bsSlipLegs ? window.bsSlipLegs() : []; return {n: ls.length, nm: ls.filter(function(l){ return l.nm; }).map(function(l){ return l.pl + '|' + l.m; }),
  txt: Array.prototype.map.call(document.querySelectorAll('#slipLegs li.l2'), function(li){ return li.textContent; }),
  notes: ((document.querySelector('#snotes') || {}).textContent || '') + ((document.querySelector('#flags') || {}).textContent || '')}; }"""
async def main():
    from playwright.async_api import async_playwright
    if not NM: print("note: no price-only legs this week - page checks skipped"); return
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8933), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    ko = {g["gid"]: g.get("ko") or 0 for g in D["games"]}
    t0 = min(v for v in ko.values() if v) - 3 * 3600 * 1000            # before the week's first kickoff: every leg open
    # the price-only player with the longest ladder: his leg nearest -114 goes in the slip
    by = {}
    for l in NM: by.setdefault(l["pl"], []).append(l)
    pl = max(by, key=lambda p: len(by[p])); L = min((l for l in by[pl] if l["m"] != "Anytime TD"), key=lambda l: abs(l["o"] + 114))
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ctx.add_init_script(f"(function(){{ var T = {t0}; Date.now = function(){{ return T; }}; }})();")
        await ctx.route("**/site.api.espn.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"events":[]}'))
        await ctx.route("**/*supabase*/**", lambda r: r.abort())
        pg = await ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8933/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
        n_page = await pg.evaluate("() => (window.__BS.legs || []).filter(function(l){ return l.nm; }).length")
        check(n_page == len(NM), f"the page carries the price-only legs ({n_page} of {len(NM)})")
        # a slip holding one
        await pg.evaluate("(k) => { localStorage.setItem('bs_slipk_w' + window.__BS.week, JSON.stringify([k])); }", key(L))
        await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
        r = await pg.evaluate(READ)
        check(r["n"] == 1 and len(r["nm"]) == 1, f"a slip holding {key(L)} loads it ({r['n']} leg, {len(r['nm'])} price-only)")
        t = " ".join(r["txt"])
        check("no model read" in t and "model " + "0" not in t, f'the slip\'s leg says "no model read" ({t[:120]!r})')
        check("Some risk" in t or "High risk" in t, "the slip's leg carries a risk tag")
        check("no model read" in r["notes"].lower(), "the slip notes say its chance counts FanDuel's own price for that leg")
        # the player's card in the games view: a dash for the model's chance and the edge, + Add works
        await pg.evaluate("(k) => { localStorage.setItem('bs_slipk_w' + window.__BS.week, '[]'); }", key(L))
        await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
        g = L["g"]
        await pg.evaluate("(g) => { var b = document.querySelector('.ghd[data-g=\"' + g + '\"]'); if(b) b.click(); }", g); await pg.wait_for_timeout(500)
        pk = f'{L["pl"]}|{g}'
        has_card = await pg.evaluate("(pk) => !!document.querySelector('li.pc[data-pk=\"' + pk.replace(/\"/g, '\\\\\"') + '\"]')", pk)
        check(has_card, f"{L['pl']} has a card in his game ({g})")
        await pg.evaluate("(pk) => { var c = document.querySelector('li.pc[data-pk=\"' + pk + '\"]'); var a = c && c.querySelector('.pcarr, .pcall'); if(a) a.click(); }", pk); await pg.wait_for_timeout(400)
        box = await pg.evaluate("""(pk) => { var c = document.querySelector('li.pc[data-pk="' + pk + '"]'); if(!c) return null;
            var b = c.querySelector('.pb'); return b ? {txt: b.textContent, add: !!b.querySelector('button.add')} : {txt: c.textContent, add: false}; }""", pk)
        check(bool(box) and "no model read" in box["txt"] and "—" in box["txt"], f"the card shows a dash for the model's chance and the edge ({(box or {}).get('txt', '')[:110]!r})")
        await pg.evaluate("(pk) => { var c = document.querySelector('li.pc[data-pk=\"' + pk + '\"]'); var a = c && c.querySelector('.pb button.add'); if(a) a.click(); }", pk); await pg.wait_for_timeout(500)
        r = await pg.evaluate(READ)
        check(r["n"] == 1 and len(r["nm"]) == 1, f"its + Add puts the leg in the slip ({r['n']} leg, {r['nm']})")
        # never in a quick slip or a "Build me a +N" result
        for k in ("sweep", "anchor", "value", "moon"):
            await pg.evaluate("(k) => { var b = document.querySelector('.quick button[data-k=\"' + k + '\"]'); if(b) b.click(); }", k); await pg.wait_for_timeout(300)
            r = await pg.evaluate(READ)
            check(not r["nm"], f"quick slip '{k}' uses no price-only leg ({r['n']} legs, price-only: {r['nm']})")
        nm_names = sorted({l["pl"] for l in NM})
        for tgt in ("+300", "+800"):
            out = await pg.evaluate("""(t) => { var i = document.querySelector('#genT'); if(!i) return null; i.value = t; document.querySelector('#genGo').click();
                return (document.querySelector('#genOut') || {}).textContent || ''; }""", tgt)
            await pg.wait_for_timeout(300)
            out = await pg.evaluate("() => (document.querySelector('#genOut') || {}).textContent || ''")
            used = [n for n in nm_names if n in out]
            check(out is not None and not used, f'"Build me a {tgt}" names no price-only player ({used})')
        check(not errs, f"no script errors ({errs[:2]})")
        await b.close()
    srv.shutdown()

asyncio.run(main())
print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
