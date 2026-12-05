"""The betslip's target-price slider on a big slip (owner 12/5 10:13 AM, a 13-leg slip: "When I adjust the slider, the betslip freezes
and doesn't work"). The old search tried every mix of rungs (8^13 slips) and the page never came back. Checks, at phone size:
  - a 13-leg slip with a ladder on every leg answers within a second at three slider spots, keeps its 13 legs, and lands within 8% of
    the target (the search's band) or as near as the ladders allow;
  - the search agrees with a full enumeration on a small slip: within the band it finds the same best edge, outside it the same distance;
  - the slider's two ends are reachable (the old 8-rung cap left the longest rungs out).
  SITE=<site dir> python3 tests/target_slider.py"""
import asyncio, json, math, os, re, sys, threading, time, http.server, functools, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); GP = os.path.join(HERE, "..")
ROOT = os.environ.get("SITE") or os.path.join(GP, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
def dec(o): return 1 + o / 100 if o > 0 else 1 + 100 / (-o)
def dec_to_am(d): return f"+{round((d - 1) * 100)}" if d >= 2 else f"-{round(100 / (d - 1))}"
def am_to_dec(t):
    m = re.search(r"([+-]\d+)", (t or "").replace("−", "-")); return dec(float(m.group(1))) if m else None

idx = open(os.path.join(ROOT, "build", "index.html")).read(); f = re.search(r"data-[0-9a-f]{8,}\.js", idx).group(0)
src = open(os.path.join(ROOT, "build", f)).read(); D = json.loads(src[src.index("{"):src.rindex("}") + 1])
key = lambda l: f'{l["pl"]}|{l["m"]}|{round(l["ln"] or 1)}'
# one leg per player, each from a ladder of 4+ priced over rungs (yards / catches), the rung nearest -110 as the starting pick
lad = {}
for l in D["legs"]:
    if l.get("gl") or l.get("u") or l.get("o") is None or l["m"] in ("Anytime TD", "First TD") or "TD" in l["m"]: continue
    lad.setdefault((l["pl"], l["m"]), []).append(l)
cands, seen = [], set()
for (pl, m), v in sorted(lad.items(), key=lambda kv: -len(kv[1])):
    if len(v) < 4 or pl in seen: continue
    seen.add(pl); cands.append(min(v, key=lambda x: abs(x["o"] + 110)))
BIG = cands[:13]; SMALL = cands[13:16]
check(len(BIG) == 13, f"13 players with a 4+ rung ladder for the big slip ({len(BIG)})")

GROUPS_JS = "() => (window.__bsSlipGroups ? window.__bsSlipGroups() : []).map(function(g){ return g.map(function(l){ return {o: l.o, e: l.e || 0, k: l.pl + '|' + l.m + '|' + l.ln}; }); })"
def brute(groups, t):
    """every mix of rungs, the search's own rule: nearest in log price wins, within 8% the best edge"""
    lt, best = math.log(t), None
    def walk(i, ld, ev):
        nonlocal best
        if i == len(groups):
            dist = abs(ld - lt); sc = (0 if dist <= 0.08 else dist) * 10 - ev
            if best is None or sc < best[0]: best = (sc, ld, ev)
            return
        for r in groups[i]: walk(i + 1, ld + math.log(dec(r["o"])), ev + (r["e"] or 0))
    walk(0, 0.0, 0.0); return best

READ = """() => ({n: document.querySelectorAll('#slipLegs li.l2').length, val: (document.querySelector('#tgtVal') || {}).textContent || '',
  lo: (document.querySelector('#tgtMin') || {}).textContent || '', hi: (document.querySelector('#tgtMax') || {}).textContent || '',
  shown: !!document.querySelector('#tgt') && !document.querySelector('#tgt').hidden})"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8878), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        t0 = min((g.get("ko") or 0) for g in D["games"] if g.get("ko")) - 3 * 3600 * 1000   # before the week's first kickoff
        await ctx.add_init_script(f"(function(){{ var T = {t0}; Date.now = function(){{ return T; }}; }})();")
        await ctx.route("**/site.api.espn.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"events":[]}'))
        await ctx.route("**/*supabase*/**", lambda r: r.abort())
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        q = lambda ls: "?new=1&" + "&".join("add=" + urllib.parse.quote(key(l)) for l in ls)
        await pg.goto("http://127.0.0.1:8878/build/" + q(BIG), wait_until="domcontentloaded"); await pg.wait_for_timeout(2000)
        await pg.evaluate("document.querySelector('.slipwrap') && document.querySelector('.slipwrap').classList.add('open')")
        s = await pg.evaluate(READ)
        check(s["n"] == 13 and s["shown"], f"the 13-leg slip is open with the target slider showing ({s['n']} legs, slider {s['shown']})")
        lo, hi = am_to_dec(s["lo"]), am_to_dec(s["hi"])
        gs = await pg.evaluate(GROUPS_JS)
        rungs = sum(len(g) for g in gs)
        check(len(gs) == 13 and rungs >= 52, f"13 ladders to search, {rungs} rungs in all (the old search would try {math.prod(min(8, len(g)) for g in gs):,} mixes)")
        hung = False
        for v in (150, 500, 850):
            t = math.exp(math.log(lo) + v / 1000 * (math.log(hi) - math.log(lo))) if lo and hi else None
            t1 = time.monotonic()
            await pg.evaluate("(v) => { var r = document.getElementById('tgtRange'); r.value = String(v); r.dispatchEvent(new Event('input', {bubbles: true})); }", v)
            await pg.wait_for_timeout(200)   # the slider waits 120 ms after the last move
            try:
                await asyncio.wait_for(pg.evaluate("1"), timeout=8); took = time.monotonic() - t1 - 0.2; hung = False
            except asyncio.TimeoutError:
                took, hung = 8.0, True
            check(not hung and took < 1.5, f"slider at {v}/1000: the page answers in {took:.2f}s" + (" (still frozen after 8s)" if hung else ""))
            if hung: break
            await pg.wait_for_timeout(300); s2 = await pg.evaluate(READ); got = am_to_dec(s2["val"])
            near = got and t and abs(math.log(got) - math.log(t)) <= 0.081
            check(s2["n"] == 13, f"slider at {v}/1000: the slip still has 13 legs ({s2['n']})")
            check(bool(near), f"slider at {v}/1000: the slip lands within 8% of the target ({s2['val']} for a target of {dec_to_am(t) if t else None})")
        if hung:   # a frozen page answers nothing more; the browser is closed with it
            print("the page is frozen - the remaining checks are skipped"); ok[1] += 1
            await b.close(); srv.shutdown(); return
        ms = await pg.evaluate("() => { var t0 = performance.now(), r = window.__bsSlipSearch(50000); return {ms: performance.now() - t0, n: r ? r.chosen.length : 0, states: r ? r.states : 0}; }")
        check(ms["n"] == 13 and ms["ms"] < 1000, f"one search over the 13 ladders takes {ms['ms']:.0f} ms ({ms['states']:,} price steps at the end)")
        # the two ends: the safest and the longest slips are both reachable
        for v, want in ((0, lo), (1000, hi)):
            await pg.evaluate("(v) => { var r = document.getElementById('tgtRange'); r.value = String(v); r.dispatchEvent(new Event('input', {bubbles: true})); }", v)
            await pg.wait_for_timeout(600); s3 = await pg.evaluate(READ); got = am_to_dec(s3["val"])
            check(got and want and abs(math.log(got) - math.log(want)) <= 0.081, f"slider at the {'safest' if v == 0 else 'longest'} end reaches {s3['val']} (the end says {s3['lo'] if v == 0 else s3['hi']})")
        # the search against every mix, on a small slip
        if len(SMALL) == 3:
            await pg.goto("http://127.0.0.1:8878/build/" + q(SMALL), wait_until="domcontentloaded"); await pg.wait_for_timeout(1800)
            g3 = await pg.evaluate(GROUPS_JS); n3 = math.prod(len(g) for g in g3)
            agree = 0; tries = 0
            for t in (2.5, 5.0, 8.0, 15.0, 40.0, 120.0):
                r = await pg.evaluate("(t) => { var r = window.__bsSlipSearch(t); return r ? {ld: Math.log(r.dec), ev: r.chosen.reduce(function(a, l){ return a + (l.e || 0); }, 0)} : null; }", t)
                bb = brute(g3, t); tries += 1
                if not r or not bb: continue
                dr, db = abs(r["ld"] - math.log(t)), abs(bb[1] - math.log(t))
                same = (db <= 0.08 and dr <= 0.08 and r["ev"] >= bb[2] - 0.01) or (db > 0.08 and abs(dr - db) <= 0.02)
                agree += 1 if same else 0
                if not same: print(f"  target {t}: search {r} vs every mix ld={bb[1]:.4f} ev={bb[2]:.2f}")
            check(agree == tries, f"on a 3-leg slip ({n3} mixes) the search matches a full enumeration at {agree} of {tries} targets")
        check(not errs, f"no page errors ({errs[:2]})")
        await b.close()
    srv.shutdown()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
