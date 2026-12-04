"""builder_split.py - the Parlay Builder's data in two files (12/2 night; build_builder.py _page_split).

The files: the page's file has every leg and every flag's kind and label but no sentence, no defense tables and no link text the
script never reads; the second file is this page's (same build stamp, same number of legs), is named in the page and in
/b/ask.json, and is not the one the page loads before its script. Together they are what out/builder_data.json would give.
In a browser, with the second file held back three seconds:
  - the page is up and usable before it arrives: the strip, the games, a game opened, a leg added, the FanDuel link
  - nothing a reader acts on changes when it arrives: the same cards in the same order with the same risk tags, the same slip price
    and the same FanDuel link; only the flags' sentences fill in (empty before, there after) - also in a game opened before it came
  - if it never arrives (blocked), the page still works and throws nothing
A Game Desk page carries its slice whole and never asks for the file.
Phase 2 (12/4): the page's file also leaves out the other books' prices (bks, ba - they come in the second file, one slot per leg) and
the leg fields its script never reads, and writes each warning as numbers into one table (wt) that an inline script turns back into
the same strings - checked against the Game Desk pages, which carry their legs whole. In the browser the cards show FanDuel only and
the DraftKings / Hard Rock buttons stay hidden until the second file is in; then the books appear and nothing else moves.
  SITE=<built site> python3 tests/builder_split.py
"""
import asyncio, functools, glob, gzip, http.server, json, os, re, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)
bh = open(os.path.join(SITE, "build", "index.html"), encoding="utf-8").read()
ma = re.search(r'<script src="(/build/data-[0-9a-f]+\.js)"></script>', bh); mb = re.search(r'window\.__BSM = "(/build/data-[0-9a-f]+\.js)"', bh)
if not mb:
    print("builder_split: this page was built whole (no second data file) - nothing to check"); sys.exit(0)
fa = os.path.join(SITE, ma.group(1).lstrip("/")); fb = os.path.join(SITE, mb.group(1).lstrip("/"))
ck(os.path.isfile(fb) and fa != fb, "the second file is on the site beside the first")
sa = open(fa, encoding="utf-8").read(); sb = open(fb, encoding="utf-8").read()
A = json.JSONDecoder().raw_decode(sa[sa.index("{"):])[0]; M = json.JSONDecoder().raw_decode(sb[sb.index("{"):])[0]
ck(sa.startswith("window.__BS = ") and sb.startswith("window.__BS2 = ") and sb.rstrip().endswith("window.__bsMore(window.__BS2);"), "each file sets its own name; the second hands itself to the page")
ck(M["n"] == len(A["legs"]) and M["built"] == A["built"] and len(M["fh"]) == len(A["legs"]), f"the second file is this page's ({M['n']} legs, built {M['built']})")
fl = [f for l in A["legs"] for f in (l.get("fh") or [])] + [f for v in (A.get("pf") or {}).values() for f in v]
ck(fl and all(len(f) == 2 for f in fl), f"the page's file carries each flag's kind and label only ({len(fl)} flags)")
ck("def" not in A and len(M.get("def") or {}) >= 20, "the defense tables are in the second file only")
ck(not any("u" in (l.get("fd") or {}) for l in A["legs"]) and not any("u" in b for l in A["legs"] for b in (l.get("bks") or {}).values() if isinstance(b, dict)), "no link text the script never reads")
ck(all((not l.get("fh") and not t) or (t and len(t) == len(l["fh"])) for l, t in zip(A["legs"], M["fh"])), "every flag has its sentence in the second file, in place")
ck(sum(1 for l in A["legs"] if (l.get("fd") or {}).get("m") and (l.get("fd") or {}).get("s")) >= 0.3 * len(A["legs"]), "the FanDuel ids stay in the page's file")
UNUSED = ("raw_p", "bnd", "dv", "trl", "nzr", "p_model", "bko", "nz", "rzs", "flat")
ck(not any(k in l for l in A["legs"] for k in UNUSED + ("bks", "ba")), "phase 2: the page's file leaves out the other books' prices and the leg fields its script never reads")
NB = sum(1 for x in (M.get("bks") or []) if x)
ck(len(M.get("bks") or []) == len(A["legs"]) == len(M.get("ba") or []) and NB >= 50, f"phase 2: the other books' prices are in the second file, one slot per leg ({NB} legs priced at another book)")
WT = A.get("wt") or []
ck(bool(WT) and all(isinstance(l["w"], list) and l["w"] and all(isinstance(i, int) and 0 <= i < len(WT) for i in l["w"]) for l in A["legs"] if l.get("w")), f"phase 2: each warning is written as numbers into one table ({len(WT)} parts, {sum(1 for l in A['legs'] if l.get('w'))} warned legs)")
WDEC = {f'{l["pl"]}|{l["m"]}|{l.get("ln")}': "; ".join(WT[i] for i in l["w"]) if l.get("w") else "" for l in A["legs"]}
ga, gb = len(gzip.compress(sa.encode(), 6)), len(gzip.compress(sb.encode(), 6))
ck(ga <= 0.75 * (ga + gb), f"the page's file is at most three quarters of the two together ({ga // 1024} KB + {gb // 1024} KB compressed)")
ck(bh.index(ma.group(0)) < bh.index(mb.group(0)) and bh.count(os.path.basename(fb)) == 1, "the page loads the first file itself and only names the second")
try:
    aj = json.load(open(os.path.join(SITE, "b", "ask.json"))); ck(aj.get("src") == ma.group(1) and aj.get("more") == mb.group(1), f"/b/ask.json points at both ({aj})")
except Exception as e: ck(False, f"/b/ask.json read ({e})")
desk = sorted(glob.glob(os.path.join(SITE, "lab", "merged", "*", "index.html")))
if desk:
    dh = open(desk[0], encoding="utf-8").read(); ck("__BSM = " not in dh.replace("window.__BSM;", ""), "a Game Desk page does not name the second file")
    dd = sorted(glob.glob(os.path.join(os.path.dirname(desk[0]), "data-*.js"))); ds = open(dd[0], encoding="utf-8").read() if dd else dh
    m = re.search(r'window\.__BS = ', ds)
    if m:
        D = json.JSONDecoder().raw_decode(ds[ds.index("{", m.end() - 1):])[0]; dfl = [f for l in D["legs"] for f in (l.get("fh") or [])]
        ck(bool(dfl) and all(len(f) == 3 for f in dfl) and bool(D.get("def")), f"a Game Desk page carries its sentences and defense tables itself ({len(dfl)} flags)")
    # phase 2: the warnings read back from the table against the Game Desk pages' own strings - only desk pages built with this builder
    # page (a publish can keep a game's desk page from an earlier build, and its warnings are then that build's)
    same = []
    for dp in desk:
        dd = sorted(glob.glob(os.path.join(os.path.dirname(dp), "data-*.js"))); ds = open(dd[0], encoding="utf-8").read() if dd else open(dp, encoding="utf-8").read()
        m = re.search(r'window\.__BS = ', ds)
        if not m: continue
        D = json.JSONDecoder().raw_decode(ds[ds.index("{", m.end() - 1):])[0]
        if D.get("built") != A.get("built"): continue
        same += [(f'{l["pl"]}|{l["m"]}|{l.get("ln")}', l.get("w") or "") for l in D["legs"] if f'{l["pl"]}|{l["m"]}|{l.get("ln")}' in WDEC]
    off = [k for k, w in same if WDEC[k] != w]
    if not same: print("  (no Game Desk page from this build to read the warnings against - skipped)")
    else: ck(not off, f"phase 2: every warning read back from the table is the Game Desk's own string ({len(same)} legs on desk pages from this build" + (f"; first off: {off[0]})" if off else ")"))

SNAP = """()=>{var G=[].map.call(document.querySelectorAll('#games .gcard'),function(c){return c.id});
  var first=document.querySelector('#games .gcard');
  var cards=[].map.call(document.querySelectorAll('#games .gbody li.pc, #games .gbody li[data-i]'),function(li){var w=li.querySelector('.why');
    return [li.getAttribute('data-pk')||li.getAttribute('data-i'), (li.querySelector('.rk, .risk, .rtag')||{}).textContent||'', w?[].map.call(w.querySelectorAll('li'),function(x){var b=x.querySelector('b');return [b?b.textContent:'', x.textContent.replace(b?b.textContent:'','').trim().length]}):[]]});
  return {games:G, bq:[].map.call(document.querySelectorAll('#bq .bqc button[data-i]'),function(b){return b.getAttribute('data-i')}).slice(0,6),
    cards:cards, price:(document.getElementById('price')||{}).textContent||'', fd:(document.getElementById('sendfd')||{}).href||'', more:!!(window.__BS&&window.__BS.__more),
    books:[].filter.call(document.querySelectorAll('#games small'),function(e){return /^(DK|HR)$/.test(e.textContent.trim())}).length,
    bbtn:[].map.call(document.querySelectorAll('#senddk, #sendhr'),function(a){return getComputedStyle(a).display !== 'none'}),
    slipbk:(window.bsSlipLegs ? window.bsSlipLegs() : []).filter(function(l){return (l.bks && (l.bks.dk || l.bks.hr)) || (l.ba && (l.ba.dk || l.ba.hr))}).length,
    wstr:(window.__BS.legs||[]).every(function(l){return !Array.isArray(l.w)}) && (window.__BS.legs||[]).some(function(l){return typeof l.w === 'string' && l.w.length > 5}),
    tags:[].map.call(document.querySelectorAll('#games .gbody [class*=risk], #games .gbody .rk'),function(e){return e.textContent.trim()}).join('|').slice(0,4000)}}"""
async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def page(mode):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block"); pg = await ctx.new_page(); pg._e = []; pg._asked = []
            pg.on("pageerror", lambda e: pg._e.append(str(e)[:200]))
            async def rt(r):
                u = r.request.url
                if not u.startswith(base): await r.abort()
                elif os.path.basename(fb) in u:
                    pg._asked.append(u)
                    if mode == "never": await r.abort()
                    else: await asyncio.sleep(3.0); await r.continue_()
                else: await r.continue_()
            await pg.route("**/*", rt); await pg.goto(base + "/build/", wait_until="commit")
            await pg.wait_for_function("window.__bsUp === 1", timeout=30000); return ctx, pg
        ctx, pg = await page("late"); await pg.wait_for_timeout(300)
        ck(not await pg.evaluate("!!window.__BS.__more"), "the page is up before the second file is in")
        await pg.click("#games .gcard .gswb[data-gp]"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('#bq .bqc button[data-i]').click()"); await pg.wait_for_timeout(300)
        s1 = await pg.evaluate(SNAP)
        ck(len(s1["games"]) >= 1 and len(s1["bq"]) >= 2 and len(s1["cards"]) >= 5, f"before: games, strip and an opened game's players are drawn ({len(s1['games'])} games, {len(s1['bq'])} strip cards, {len(s1['cards'])} player cards)")
        w1 = [x for c in s1["cards"] for x in c[2]]
        ck(bool(w1) and all(x[1] == 0 for x in w1) and all(x[0] for x in w1), f"before: each flag shows its label and no sentence yet ({len(w1)} flags)")
        ck("marketId=" in s1["fd"] or "addToBetslip" in s1["fd"] or "fanduel" in s1["fd"], f"before: the slip's FanDuel link is made without the second file ({s1['fd'][:80]})")
        ck(s1["wstr"], "before: every warning is a string again (the inline script ran before the page's script read them)")
        ck(s1["books"] == 0 and not any(s1["bbtn"]), f"before: the cards show FanDuel's price only and the DraftKings / Hard Rock buttons stay hidden ({s1['books']} book prices, buttons {s1['bbtn']})")
        await pg.wait_for_function("window.__BS.__more === 1", timeout=20000); await pg.wait_for_timeout(500)
        s2 = await pg.evaluate(SNAP); w2 = [x for c in s2["cards"] for x in c[2]]
        ck(s2["games"] == s1["games"] and s2["bq"] == s1["bq"] and [c[0] for c in s2["cards"]] == [c[0] for c in s1["cards"]], "after: the same games, strip cards and player cards in the same order")
        ck([c[1] for c in s2["cards"]] == [c[1] for c in s1["cards"]] and s2["tags"] == s1["tags"], "after: the same risk tags on every card")
        ck(s2["price"] == s1["price"] and s2["fd"] == s1["fd"], f"after: the same slip price and the same FanDuel link ({s2['price'][:40]})")
        ck(s2["slipbk"] > 0 and any(s2["bbtn"]), f"after: the slip's legs carry the other books' ids and the DraftKings / Hard Rock buttons show ({s2['slipbk']} legs, buttons {s2['bbtn']})")
        ck([x[0] for x in w2] == [x[0] for x in w1] and sum(1 for x in w2 if x[1] > 0) >= 0.9 * len(w2), f"after: the same flags, now with their sentences - in the game that was already open ({sum(1 for x in w2 if x[1] > 0)} of {len(w2)})")
        ck(len(pg._asked) == 1 and not pg._e, f"the second file is asked for once; no script error ({len(pg._asked)}, {pg._e[:2]})"); await ctx.close()
        ctx, pg = await page("never"); await pg.wait_for_timeout(400)
        await pg.click("#games .gcard .gswb[data-gp]"); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('#bq .bqc button[data-i]').click()"); await pg.wait_for_timeout(300)
        s3 = await pg.evaluate(SNAP)
        ck(len(s3["cards"]) >= 5 and s3["fd"] == s1["fd"] and s3["price"] == s1["price"] and not pg._e, f"without the second file: the page works the same, flags as labels, nothing thrown ({pg._e[:2]})"); await ctx.close()
        if desk:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block"); pg = await ctx.new_page(); asked = []
            pg.on("request", lambda r: asked.append(r.url) if os.path.basename(fb) in r.url else None)
            await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())
            await pg.goto(base + "/lab/merged/" + os.path.basename(os.path.dirname(desk[0])) + "/"); await pg.wait_for_timeout(2500)
            ck(not asked, "a Game Desk page never asks for the second file"); await ctx.close()
        await b.close()
    srv.shutdown()
asyncio.run(main())
print(f"builder_split: {OK[0]} checks passed, {len(BAD)} failed"); sys.exit(1 if BAD else 0)
