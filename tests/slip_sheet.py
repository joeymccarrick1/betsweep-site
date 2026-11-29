"""The betslip opens where you are, and asks "Did you place it?" on the way back from the book (owner 11/28 9:59 AM, "Please do 1-6. I
like all of that". The first: "One betslip that opens anywhere ... A tap on the bar should open it right there: legs, remove, price,
chance, flags, the FanDuel button." The second: "When you come back from FanDuel, one tap saves the slip at the price you got and starts
tracking it on Live.")

slipdrawer.py puts one sheet on every page. Held here on the built pages, with the Parlay Builder as the yardstick - the same slip is
built there and read off its own slip:
  the sheet    a tap on the bar's Open betslip opens the slip over the page (the address does not change): every leg with its team, its
               FanDuel price and the model's chance, a risk tag where the builder gives one; the slip's price and chance are the
               builder's to the character; the FanDuel, DraftKings and Hard Rock buttons carry the builder's own links.
  editing      a tap on a leg's x takes it out - the sheet, the bar and the shared slip follow; Clear empties it.
  kickoff      a leg whose game has started is struck through and named; there is no price until it is out; one tap takes it out.
  closing      the x, Escape and the back gesture close it; the page underneath has not moved.
  anywhere     a page with no slip of its own shows a bar once the slip holds a leg, and that bar opens the same sheet.
  placed?      after a tap on a book button, coming back to the page asks once. Yes saves the slip under the week's saved slips with
               the price typed and the bet typed - the same fields the builder's own Save writes - and empties the open slip; the Live
               page and My BetSweep list it. Not yet leaves everything as it was and does not ask again.

Everything expected is read from the build, so the test runs in any week; the clock is set a day and a half before the first kickoff
still to come, the outside world is cut off.
  python3 tests/slip_sheet.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, math, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8921; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
bh = open(os.path.join(ROOT, "build", "index.html"), encoding="utf-8").read(); _m = re.search(r'src="(/build/data-[0-9a-f]+\.js)"', bh)
js = open(os.path.join(ROOT, _m.group(1).lstrip("/")), encoding="utf-8").read(); BS = json.JSONDecoder().raw_decode(js[js.index("{", js.index("window.__BS = ")):])[0]
def jl(*p):
    f = os.path.join(ROOT, *p); return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
SD = jl("b", "slip.json"); SB = jl("b", "slipbk.json")
key = lambda l: f'{l["pl"]}|{l["m"]}|{int(math.floor(float(l.get("ln") or 1) + 0.5))}'
am = lambda o: (f"+{int(o)}" if o > 0 else "−" + str(abs(int(o))))
SHEET = """() => { var o = document.querySelector('.bsdrov'), d = o ? o.querySelector('.bsdr') : null; if(!d) return null; var vis = function(e){ return !!e && e.getClientRects().length > 0; }, r = d.getBoundingClientRect(), q = d.querySelector('.bsdr2 > .price');
  var A = function(c){ var a = d.querySelector('.bsdr2 .books3 a.' + c); return a ? {href: a.getAttribute('href'), off: a.getAttribute('aria-disabled') === 'true', vis: vis(a), txt: a.textContent.trim(), h: Math.round(a.getBoundingClientRect().height), left: Math.round(a.getBoundingClientRect().left)} : null; };
  return {title: d.querySelector('h2').textContent, n: (d.querySelector('.bsdrn') || {}).textContent || '', path: location.pathname, y: Math.round(scrollY), in: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight + 1 && r.top >= 0, w: Math.round(r.width),
    price: q ? q.querySelectorAll('b')[0].textContent : '', chance: q ? q.querySelectorAll('b')[1].textContent : '', how: q ? q.querySelector('span').textContent : '',
    rows: Array.from(d.querySelectorAll('.bsdr2 ul.legs2 > li.l2')).map(function(li){ var hm = li.querySelector('i.hm'), rk = li.querySelector('.rk'), rm = li.querySelector('button.x'), b = li.querySelector('.t b').cloneNode(true); Array.from(b.querySelectorAll('.rk')).forEach(function(x){ x.remove(); });
      return {k: li.getAttribute('data-k'), off: li.classList.contains('off'), says: b.textContent.trim(), sub: (li.querySelector('.t small') || {}).textContent || '', px: (li.querySelector('em.o2') || {}).textContent || '', tm: hm ? hm.getAttribute('data-hm') : null, risk: rk ? rk.textContent : '', why: (li.querySelector('.t small .wy') || {}).textContent || '', rmH: rm ? Math.round(rm.getBoundingClientRect().height) : 0, in: li.getBoundingClientRect().right <= r.right + 0.5}; }),
    note: (d.querySelector('.bsdrno') || {}).textContent || '', empty: (d.querySelector('.bsdre') || {}).textContent || '', fd: A('fd'), dk: A('dk'), hr: A('hr'), sub: (d.querySelector('.bsdr2 > .note') || {}).textContent || '',
    foot: Array.from(d.querySelectorAll('.bsdrf a, .bsdrf button, .bsdr2 .tools2 > *')).map(function(x){ return [x.textContent.trim(), x.getAttribute('href')]; }), focusIn: d.contains(document.activeElement)}; }"""
BAR = """() => { var b = document.getElementById('hsbar') || document.getElementById('bsdbar'); if(!b) return null; var s = b.querySelector('small');
  return {id: b.id, on: b.classList.contains('on'), top: (b.querySelector('b') || {}).textContent || '', sub: s && !s.hidden ? s.textContent : ''}; }"""
BUILDER = """() => { var p = document.getElementById('price'), d = p ? p.children : []; var L = function(id){ var a = document.getElementById(id); return a && a.style.display !== 'none' && a.getAttribute('aria-disabled') !== 'true' ? a.getAttribute('href') : null; };
  return {price: d.length ? d[0].querySelector('b').textContent.trim() : '', fair: d.length > 1 ? d[1].querySelector('b').textContent.trim() : '', n: document.querySelectorAll('#slipLegs > li:not(.empty)').length, fd: L('sendfd'), dk: L('senddk'), hr: L('sendhr')}; }"""

async def main():
    if not SD or not SB:
        check(False, "/b/slip.json or /b/slipbk.json is not in this build: the betslip sheet has nothing to work from"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1)
    legs = BS["legs"]; week = BS["week"]; kos = {g["gid"]: g.get("ko") or 0 for g in BS["games"]}
    m = re.search(r'window\.__TD = (\{.*?\});</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S)
    try: built = __import__("datetime").datetime.fromisoformat(json.loads(m.group(1))["built"]).timestamp() * 1000
    except Exception: built = os.path.getmtime(os.path.join(ROOT, "index.html")) * 1000
    ahead = sorted(k for k in kos.values() if k > built + 3600e3)
    if not ahead:
        check(True, "every game has kicked off on this build: no slip can be priced"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = int(max(built + 1000, ahead[0] - 36 * 3600e3))
    first = {}
    for l in legs: first.setdefault(key(l), l)
    pool = [l for l in first.values() if not l.get("gl") and not l.get("u") and l.get("c") and l.get("fd") and kos.get(l["g"], 0) > T0 + 3600e3 and l["m"] not in ("First TD",) and 0.2 < l["p"] < 0.8]
    corr = BS.get("corr") or {}
    def rel(x, y): return corr.get(("TM" if x["tm"] == y["tm"] else "OPP") + "|" + "|".join(sorted([x["c"], y["c"]])), 0)
    # the pair: two players in the earliest game still to come (so the clock can pass its kickoff and leave the third leg alive)
    g_first = min({l["g"] for l in pool}, key=lambda g: kos[g])
    pair = next(((x, y) for x in pool for y in pool if x["g"] == y["g"] == g_first and x["pl"] != y["pl"] and abs(rel(x, y)) >= 0.05), None) or next(((x, y) for x in pool for y in pool if x["g"] == y["g"] and x["pl"] != y["pl"]), None)
    B = next((l for l in pool if pair and kos[l["g"]] > kos[pair[0]["g"]]), None)
    if not pair or not B:
        check(True, "not enough priced legs in two games to build the slips: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    A, C = pair; K3 = [key(A), key(C), key(B)]
    # the builder's tag as built (no live news in this test's world): the sum of the leg's flag weights, never under 2 with a tag that does
    # not wash out, never under 0; 2-3 Some risk, 4+ High risk; a game line has none
    def cls(k):
        r = SD["legs"][k]; sc = (r[10] if len(r) > 10 else 0) or 0; sc = max(sc, 2) if (len(r) > 12 and r[12]) else sc; sc = max(0, sc)
        return 0 if r[9] else 2 if sc >= 4 else 1 if sc >= 2 else 0
    tagof = lambda k: {0: "", 1: "Some risk", 2: "High risk"}[cls(k)]
    whyof = lambda k: ((SD.get("why") or [])[SD["legs"][k][11] - 1] if len(SD["legs"][k]) > 11 and SD["legs"][k][11] else "") if tagof(k) else ""
    # (one whose card names what is against it, when there is such a leg - most tagged legs do)
    _rk = [k for k, r in SD["legs"].items() if cls(k) and kos.get(r[4], 0) > T0 + 3600e3 and r[4] not in (A["g"], B["g"])]
    risky = next((k for k in _rk if len(SD["legs"][k]) > 11 and SD["legs"][k][11]), None) or (_rk[0] if _rk else None)
    clean = next((k for k, r in SD["legs"].items() if not cls(k) and not r[9] and (r[10] or 0) <= 0 and kos.get(r[4], 0) > T0 + 3600e3 and (not risky or r[4] != SD["legs"][risky][4])), None)
    print(f"   legs: {K3[0]} + {K3[1]} ({A['g']}) + {K3[2]} ({B['g']}); a leg with a risk tag: {risky}; one without: {clean}")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def ctx_(t=T0, theme="light", w=390, h=844, mobile=True):
            c = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}};(function(){{var R=Date.now,S=R();window.__T={int(t)};Date.now=function(){{return window.__T+(R()-S)}};window.__setT=function(x){{window.__T=x-(R()-S)}};}})();")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate); return c
        async def put(page, keys):
            await page.evaluate("(a) => { var k = 'bs_slipk_w' + a[0], v = JSON.stringify(a[1]); localStorage.setItem(k, v); window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: v})); }", [week, keys])
        async def sheet(page, want_links=True, tries=50):
            s = None
            for _ in range(tries):
                s = await page.evaluate(SHEET)
                if s and (not s["rows"] or s["price"] or s["note"]) and (not want_links or not s["rows"] or not s["price"] or (s["fd"] and "Getting" not in s["fd"]["txt"])): return s
                await page.wait_for_timeout(100)
            return s
        for theme in ("light", "dark"):
            c = await ctx_(theme=theme); home = await c.new_page(); errs = []; home.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await home.goto(f"http://127.0.0.1:{PORT}/best/", wait_until="load"); await home.wait_for_timeout(1200)
            await put(home, K3); await home.wait_for_timeout(900); bar = await home.evaluate(BAR)
            await home.evaluate("window.scrollTo(0, 600)"); y0 = await home.evaluate("Math.round(scrollY)")
            await home.tap('#hsbar a[href="/build/"]'); s = await sheet(home)
            # the same slip on the Parlay Builder
            bld = await c.new_page(); await bld.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await bld.wait_for_timeout(2300); q = await bld.evaluate(BUILDER)
            check(bool(s) and s["path"] == "/best/" and s["title"] == "Your slip" and s["n"] == "3 legs" and s["in"] and s["focusIn"] and not errs, f"[{theme}] a tap on the bar's Open betslip opens the slip over the page: no page change, the sheet inside the screen ({s and s['path']}, {s and s['w']}px wide; {errs[:1]})")
            if not s: await c.close(); continue
            check(q["n"] == 3 and s["price"] == q["price"] and s["chance"] == q["fair"] and bar["top"] == f"3 legs · {s['price']}" and bar["sub"] == f"{s['chance']} to hit", f"[{theme}] its price and chance are the Parlay Builder's, and the bar's: {s['price']!r}, {s['chance']!r} (builder {q['price']!r}, {q['fair']!r}; bar {bar['top']!r})")
            want = {key(l): l for l in (A, C, B)}; rows = {r["k"]: r for r in s["rows"]}
            badr = [(k, rows.get(k)) for k, l in want.items() if not rows.get(k) or rows[k]["px"] != am(l["o"]) or f"model {round(l['p'] * 100)}%" not in rows[k]["sub"] or l["pl"] not in rows[k]["says"] or rows[k]["tm"] != l["tm"] or rows[k]["rmH"] < 44 or not rows[k]["in"] or rows[k]["off"] or rows[k]["risk"] != tagof(k) or rows[k]["why"] != whyof(k)]
            check(len(s["rows"]) == 3 and not badr, f"[{theme}] each leg is there with its team, its FanDuel price, the model's chance, the builder's risk tag when it has one with what is against the leg named beside it, and a 44px x ({[(r['says'], r['px'], r['risk'], r['why']) for r in s['rows']]}; {badr[:1]})")
            same = lambda a, b_: (a is None and (b_ is None or b_["off"] or not b_["vis"])) or (a is not None and b_ is not None and b_["href"] == a and not b_["off"] and b_["vis"])
            check(same(q["fd"], s["fd"]) and same(q["dk"], s["dk"]) and same(q["hr"], s["hr"]) and s["fd"]["txt"] == "Bet on FanDuel" and s["fd"]["h"] >= 44, f"[{theme}] the book buttons carry the builder's own links for this slip (FanDuel {'same' if same(q['fd'], s['fd']) else 'DIFFERENT'}, DraftKings {'same' if same(q['dk'], s['dk']) else 'DIFFERENT'}, Hard Rock {'same' if same(q['hr'], s['hr']) else 'DIFFERENT'})")
            if SHOTS: await home.screenshot(path=os.path.join(SHOTS, f"slip_sheet_{theme}.png"))
            # ---- take a leg out ----
            await home.tap(f'.bsdr2 li.l2[data-k="{K3[1]}"] button.x'); await home.wait_for_timeout(350); s2 = await sheet(home); bar2 = await home.evaluate(BAR); left = await home.evaluate("(w) => JSON.parse(localStorage.getItem('bs_slipk_w' + w))", week)
            await put(bld, [K3[0], K3[2]]); await bld.reload(wait_until="domcontentloaded"); await bld.wait_for_timeout(2300); q2 = await bld.evaluate(BUILDER)
            check([r["k"] for r in s2["rows"]] and sorted(r["k"] for r in s2["rows"]) == sorted([K3[0], K3[2]]) and sorted(left) == sorted([K3[0], K3[2]]) and s2["n"] == "2 legs" and s2["price"] == q2["price"] and s2["chance"] == q2["fair"] and bar2["top"] == f"2 legs · {s2['price']}" and same(q2["fd"], s2["fd"]),
                  f"[{theme}] a tap on a leg's x takes it out: the sheet, the bar and the shared slip follow, and the price is the builder's for what is left ({s2['price']!r} against {q2['price']!r}; bar {bar2['top']!r})")
            await bld.close()
            # ---- closing: the x, the back gesture, Escape; the page has not moved ----
            await home.tap(".bsdrx"); await home.wait_for_timeout(300); shut1 = await home.evaluate("() => ({open: !!document.querySelector('.bsdrov'), y: Math.round(scrollY), lock: document.documentElement.classList.contains('bsdropen'), path: location.pathname, focus: (document.activeElement || {}).getAttribute ? document.activeElement.getAttribute('href') : null})")
            await home.tap('#hsbar a[href="/build/"]'); await home.wait_for_timeout(300); await home.go_back(); await home.wait_for_timeout(300); shut2 = await home.evaluate("() => ({open: !!document.querySelector('.bsdrov'), path: location.pathname})")
            await home.tap('#hsbar a[href="/build/"]'); await home.wait_for_timeout(300); await home.keyboard.press("Escape"); await home.wait_for_timeout(300); shut3 = await home.evaluate("() => ({open: !!document.querySelector('.bsdrov'), path: location.pathname, y: Math.round(scrollY)})")
            check(not shut1["open"] and not shut1["lock"] and shut1["path"] == "/best/" and abs(shut1["y"] - y0) <= 2 and shut1["focus"] == "/build/" and not shut2["open"] and shut2["path"] == "/best/" and not shut3["open"] and abs(shut3["y"] - y0) <= 2,
                  f"[{theme}] the x, the back gesture and Escape each close it, on the same page, at the same place ({shut1}, {shut2}, {shut3})")
            # ---- a leg with the builder's risk tag ----
            if risky and clean:
                await put(home, [clean, risky]); await home.wait_for_timeout(300); await home.tap('#hsbar a[href="/build/"]'); s3 = await sheet(home, want_links=False); r = next((x for x in s3["rows"] if x["k"] == risky), None); r0 = next((x for x in s3["rows"] if x["k"] == clean), None)
                check(bool(r) and bool(r0) and r["risk"] == tagof(risky) and r["risk"] and r["why"] == whyof(risky) and r0["risk"] == "" and r0["why"] == "" and r["in"] and r0["in"],
                      f"[{theme}] a leg the builder tags is tagged in the slip and says what is against it; a leg it does not tag says neither ({r and r['says']!r}: {r and r['risk']!r}, {r and r['why']!r}; {r0 and r0['says']!r}: {r0 and r0['risk']!r})")
                # the live list (risk.js) rules the untagged leg's player out while the sheet is open: its tag and its reason follow, as they do in the builder
                await home.evaluate("(pl) => { var o = window.BSRisk || {}; window.BSRisk = Object.assign({}, o, {verdict: function(p){ return p === pl ? {level: 'block', why: 'Ruled out'} : null; }}); document.dispatchEvent(new CustomEvent('bs-risk')); }", clean.split("|")[0])
                await home.wait_for_timeout(300); s3b = await home.evaluate(SHEET); r1 = next((x for x in s3b["rows"] if x["k"] == clean), None); r2 = next((x for x in s3b["rows"] if x["k"] == risky), None)
                check(bool(r1) and r1["risk"] == "High risk" and r1["why"] == "Ruled out" and bool(r2) and r2["risk"] == r["risk"] and r2["why"] == r["why"], f"[{theme}]    the live injury list reaches the open sheet: a player it rules out turns High risk, named Ruled out; the other leg is unchanged ({r1 and (r1['risk'], r1['why'])})")
                await home.evaluate("() => { var o = window.BSRisk || {}; window.BSRisk = Object.assign({}, o, {verdict: function(){ return null; }}); document.dispatchEvent(new CustomEvent('bs-risk')); }")
                await home.tap(".bsdrx"); await home.wait_for_timeout(200)
            # ---- Clear ----
            await put(home, K3); await home.wait_for_timeout(200); await home.tap('#hsbar a[href="/build/"]'); await sheet(home, want_links=False); await home.tap(".bsdrall"); await home.wait_for_timeout(300); s4 = await home.evaluate(SHEET); bar4 = await home.evaluate(BAR)
            check(not s4["rows"] and "Nothing in your slip yet" in s4["empty"] and not bar4["on"] and await home.evaluate("(w) => localStorage.getItem('bs_slipk_w' + w)", week) == "[]" and ["Parlay Builder", "/build/"] in s4["foot"], f"[{theme}] Clear empties the slip: the sheet says so and points to where legs are, the bar goes ({s4['empty'][:40]!r})")
            await c.close()
        # ---------------- kickoff ----------------
        c = await ctx_(t=kos[A["g"]] + 60e3); home = await c.new_page(); errs = []; home.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await home.goto(f"http://127.0.0.1:{PORT}/best/", wait_until="load"); await home.wait_for_timeout(1000); await put(home, [K3[0], K3[2], "Nobody Atall|Receiving Yards|50"]); await home.wait_for_timeout(700)
        await home.tap('#hsbar a[href="/build/"]'); s = await sheet(home, want_links=False); rows = {r["k"]: r for r in s["rows"]}
        check(not s["price"] and rows[K3[0]]["off"] and rows[K3[0]]["sub"] == "kicked off" and not rows[K3[2]]["off"] and rows["Nobody Atall|Receiving Yards|50"]["off"] and "kicked off" in s["note"] and "not on this week" in s["note"] and "No price until" in s["note"] and s["fd"]["off"] and not errs,
              f"a minute after {A['g']} kicks off: its leg is struck through and named, so is a leg this board does not have, and there is no price and no bet button until they are out ({s['note'][:90]!r}; {errs[:1]})")
        await home.tap(".bsdrclr"); await home.wait_for_timeout(400); s = await sheet(home)
        check([r["k"] for r in s["rows"]] == [K3[2]] and s["price"] == (f"+{int(B['o'])}" if B["o"] > 0 else str(int(B["o"]))) and s["chance"] == f"{round(B['p'] * 100)}%" and not s["note"] and s["fd"] and not s["fd"]["off"], f"   one tap takes them out, and the leg that is left has its price, its chance and its bet button again ({s['price']!r}, {s['chance']!r})")
        await c.close()
        # ---------------- anywhere: a page with no slip of its own ----------------
        other = next((p_ for p_ in ("/dossier/", "/teams/", "/firsttd/", "/stocks/", "/usage/") if os.path.exists(os.path.join(ROOT, p_.strip("/"), "index.html")) and 'id="hsbar"' not in open(os.path.join(ROOT, p_.strip("/"), "index.html"), encoding="utf-8").read()), None)
        if other:
            c = await ctx_(); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}{other}", wait_until="load"); await pg.wait_for_timeout(1000); b0 = await pg.evaluate(BAR)
            await put(pg, [K3[0], K3[2]]); await pg.wait_for_timeout(1200); b1 = await pg.evaluate(BAR)
            geo = await pg.evaluate("() => { var b = document.getElementById('bsdbar'); if(!b) return null; var r = b.getBoundingClientRect(), t = document.querySelector('.apptabs'), tr = t ? t.getBoundingClientRect() : null, bt = b.querySelector('button').getBoundingClientRect(); return {in: r.left >= 0 && r.right <= innerWidth, above: !tr || r.bottom <= tr.top, h: Math.round(r.height), btn: Math.round(bt.height)}; }")
            check((b0 is None or not b0["on"]) and b1 and b1["id"] == "bsdbar" and b1["on"] and b1["top"].startswith("2 legs · ") and b1["sub"].endswith("to hit") and geo["in"] and geo["above"] and geo["btn"] >= 28 and not errs, f"{other} has no slip of its own: once the slip holds a leg it shows the bar, above the tab bar ({b1}; {geo}; {errs[:1]})")
            await pg.tap("#bsdbar button"); s = await sheet(pg)
            check(bool(s) and s["path"] == other and len(s["rows"]) == 2 and f"2 legs · {s['price']}" == b1["top"] and s["fd"] and not s["fd"]["off"], f"   and that bar opens the same sheet, there ({s and s['price']!r} on {s and s['path']})")
            await c.close()
        # ---------------- Did you place it? ----------------
        c = await ctx_(); home = await c.new_page(); errs = []; home.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await home.goto(f"http://127.0.0.1:{PORT}/best/", wait_until="load"); await home.wait_for_timeout(1000); await put(home, [K3[0], K3[2]]); await home.wait_for_timeout(700)
        h0 = await home.evaluate("history.length"); await home.tap('#hsbar a[href="/build/"]'); s = await sheet(home); est = s["price"]
        async with c.expect_page() as pop: await home.tap(".bsdr2 .books3 a.fd")
        book = await pop.value; await book.close(); await home.wait_for_timeout(200)      # the slip's sheet is left open, as it is for a reader who went to the book from it
        w0 = await home.evaluate("() => JSON.parse(sessionStorage.getItem('bs_went') || 'null')")
        check(bool(w0) and sorted(w0["keys"]) == sorted([K3[0], K3[2]]) and w0["book"] == "fd" and (("+" if w0["odds"] > 0 else "−") + str(abs(w0["odds"]))).replace("−", "-") == est.replace("≈ ", "").replace("−", "-"), f"a tap on Bet on FanDuel opens the book and is remembered for this visit ({w0 and w0['odds']} for {est!r})")
        await home.evaluate("window.dispatchEvent(new Event('focus'))"); await home.wait_for_timeout(600); early = await home.evaluate("(document.querySelector('.bsdr h2') || {}).textContent") != "Your slip"
        await home.wait_for_timeout(2600); await home.evaluate("window.dispatchEvent(new Event('focus'))"); await home.wait_for_timeout(900); h1 = await home.evaluate("history.length")
        a = await home.evaluate("""() => { var d = document.querySelector('.bsdr'); if(!d) return null; var po = d.querySelector('.bsdrpo'), sg = d.querySelector('.bsdrsg'), pw = d.querySelector('.bsdrpw');
            return {title: d.querySelector('h2').textContent, sheets: document.querySelectorAll('.bsdrov').length, n: d.querySelector('.bsdrn').textContent, odds: po ? po.value : null, sign: sg ? sg.getAttribute('data-s') : null, says: (d.querySelector('.bsdre') || {}).textContent || '', btns: Array.from(d.querySelectorAll('.bsdrf button')).map(function(x){ return x.textContent.trim(); }), fs: po ? parseFloat(getComputedStyle(po).fontSize) : 0, h: po ? Math.round(po.getBoundingClientRect().height) : 0, bet: pw ? pw.value : null, level: po && pw ? Math.abs(po.getBoundingClientRect().top - pw.getBoundingClientRect().top) : 99}; }""")
        check(not early and bool(a) and a["title"] == "Did you place it?" and a["n"] == "2 legs" and a["odds"] == str(abs(w0["odds"])) and a["sign"] == ("-" if w0["odds"] < 0 else "+") and a["btns"] == ["Yes, track it", "Not yet"] and a["fs"] >= 16 and a["h"] >= 44 and "FanDuel" in a["says"]
              and a["sheets"] == 1 and h1 == h0 + 1 and a["level"] <= 1,
              f"back on the page, a moment later, the open slip gives way to one question: Did you place it? - our price in the box, ready to be corrected, the two boxes level; one sheet, one step of history ({a}; history {h0} -> {h1})")
        if SHOTS: await home.screenshot(path=os.path.join(SHOTS, "slip_sheet_placed.png"))
        # Not yet: nothing changes, and it does not ask again
        await home.tap(".bsdrnot"); await home.wait_for_timeout(300); await home.evaluate("window.dispatchEvent(new Event('focus'))"); await home.wait_for_timeout(900)
        st = await home.evaluate("(w) => ({open: !!document.querySelector('.bsdrov'), slip: JSON.parse(localStorage.getItem('bs_slipk_w' + w) || '[]').length, saved: JSON.parse(localStorage.getItem('bs_slips_w' + w) || '[]').length, path: location.pathname, hist: history.length, st: history.state})", week)
        check(not st["open"] and st["slip"] == 2 and st["saved"] == 0 and st["path"] == "/best/" and not (st["st"] or {}).get("bsDr"), f"Not yet closes it, leaves the slip as it was, saves nothing, and the question is not asked again ({st})")
        # Yes: go to the book again, come back, type the price and the bet
        await home.tap('#hsbar a[href="/build/"]'); await sheet(home)
        async with c.expect_page() as pop: await home.tap(".bsdr2 .books3 a.fd")
        book = await pop.value; await book.close(); await home.tap(".bsdrx"); await home.wait_for_timeout(2700); await home.evaluate("window.dispatchEvent(new Event('focus'))"); await home.wait_for_timeout(900)
        if await home.evaluate("document.querySelector('.bsdrsg').getAttribute('data-s')") == "-": await home.tap(".bsdrsg")
        await home.fill(".bsdrpo", "265"); await home.fill(".bsdrpw", "10"); await home.tap(".bsdryes"); await home.wait_for_timeout(500)
        done = await home.evaluate("""(w) => { var d = document.querySelector('.bsdr'), all = JSON.parse(localStorage.getItem('bs_slips_w' + w) || '[]'); return {title: d ? d.querySelector('h2').textContent : '', says: d ? (d.querySelector('.bsdrok') || {}).textContent || '' : '', links: d ? Array.from(d.querySelectorAll('.bsdrf a')).map(function(x){ return x.getAttribute('href'); }) : [],
            rec: all[all.length - 1] || null, n: all.length, slip: localStorage.getItem('bs_slipk_w' + w), went: sessionStorage.getItem('bs_went'), bar: (function(){ var b = document.getElementById('hsbar'); return b && b.classList.contains('on'); })()}; }""", week)
        rec = done["rec"] or {}
        check(done["n"] == 1 and sorted(rec.get("keys", [])) == sorted([K3[0], K3[2]]) and rec.get("odds") == 265 and rec.get("wager") == 10 and rec.get("stake") == 10 and "book" not in rec and rec.get("placed") and set(rec.get("px", {})) == {K3[0], K3[2]} and 0 < (rec.get("fair") or 0) < 1 and "+265" in rec.get("name", "")
              and done["slip"] == "[]" and done["went"] is None and not done["bar"] and done["title"] == "Tracking it" and done["links"] == ["/live/", "/me/"] and "$10.00" in done["says"] and not errs,
              f"Yes saves it under the week's slips at the price and the bet typed (which book it went to is not kept), empties the open slip, and says where it is followed ({rec.get('name')!r}, odds {rec.get('odds')}, bet {rec.get('wager')}; {errs[:1]})")
        # the same fields the builder's own Save writes
        # (a slip of other legs: the builder will not save the placed one a second time - it answers "Already saved")
        bld = await c.new_page(); await bld.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await bld.wait_for_timeout(1800); await put(bld, [K3[0]]); await bld.reload(wait_until="domcontentloaded"); await bld.wait_for_timeout(2300)
        await bld.evaluate("(function(){ var b = document.getElementById('savepin'); if(b) b.click(); })()"); await bld.wait_for_timeout(400); await bld.evaluate("(function(){ var b = document.querySelector('.svpop .pri'); if(b) b.click(); })()"); await bld.wait_for_timeout(500)
        both = await bld.evaluate("(w) => JSON.parse(localStorage.getItem('bs_slips_w' + w) || '[]')", week); own = next((x for x in both if str(x.get("id", "")).startswith("b")), None)
        if not own: check(False, f"the Parlay Builder's own Save could not be driven, so the record cannot be held against it ({[x.get('id') for x in both]})")
        else:
            missing = [k for k in own if k not in rec]; typ = [k for k in own if k in rec and own[k] is not None and rec[k] is not None and type(own[k]) != type(rec[k]) and not (isinstance(own[k], (int, float)) and isinstance(rec[k], (int, float)))]
            check(not missing and not typ and rec["px"][K3[0]].keys() == own["px"][K3[0]].keys(), f"   the record has every field the builder's own Save writes, of the same kind ({sorted(own.keys())}; missing {missing}, different {typ})")
        await bld.close()
        # the Live page and My BetSweep list it
        for path, probe, what in (("/live/", "(n) => Array.from(document.querySelectorAll('input.slipname')).some(function(i){ return i.value === n; }) && /\\$10\\.00 wins/i.test(document.body.innerText)", "the Live page (with what $10.00 wins)"), ("/me/", "(n) => Array.from(document.querySelectorAll('#slips li.sl > b')).some(function(b){ return b.textContent === n; })", "My BetSweep")):
            if not os.path.exists(os.path.join(ROOT, path.strip("/"), "index.html")): continue
            pg = await c.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="load"); await pg.wait_for_timeout(2600)
            if path == "/live/": await pg.evaluate("() => { var h = document.querySelector('.hubb[data-hub=\"__slips\"]'); if(h) h.click(); }"); await pg.wait_for_timeout(500)
            check(await pg.evaluate(probe, rec.get("name", "?")), f"   {what} lists it as {rec.get('name')!r}")
            await pg.close()
        await c.close()
        # ---------------- a book button on the Parlay Builder's own slip is remembered too ----------------
        c = await ctx_(); bld = await c.new_page(); await bld.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await bld.wait_for_timeout(1500); await put(bld, [K3[0], K3[2]]); await bld.reload(wait_until="domcontentloaded"); await bld.wait_for_timeout(2400)
        if await bld.evaluate("(function(){ var a = document.getElementById('sendfd'); return !!a && a.getAttribute('aria-disabled') !== 'true' && a.getAttribute('href') !== '#'; })()"):
            async with c.expect_page() as pop: await bld.evaluate("document.getElementById('sendfd').click()")
            book = await pop.value; await book.close(); await bld.wait_for_timeout(1200)
            w1 = await bld.evaluate("() => JSON.parse(sessionStorage.getItem('bs_went') || 'null')")
            await bld.wait_for_timeout(1800); await bld.evaluate("window.dispatchEvent(new Event('focus'))"); await bld.wait_for_timeout(900); t = await bld.evaluate("(document.querySelector('.bsdr h2') || {}).textContent || ''")
            check(bool(w1) and sorted(w1["keys"]) == sorted([K3[0], K3[2]]) and w1["book"] == "fd" and t == "Did you place it?", f"a tap on the Parlay Builder's own FanDuel button is remembered too, and the question is asked there on the way back ({t!r})")
        await c.close()
        # ---------------- a desktop: the sheet is a dialog in the middle ----------------
        c = await ctx_(w=1280, h=900, mobile=False); pg = await c.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}/best/", wait_until="load"); await pg.wait_for_timeout(900); await put(pg, K3); await pg.wait_for_timeout(600)
        await pg.click('#hsbar a[href="/build/"]'); s = await sheet(pg)
        check(bool(s) and s["in"] and s["w"] <= 600 and len(s["rows"]) == 3 and s["path"] == "/best/", f"on a desktop the slip opens as a dialog inside the window ({s and s['w']}px wide: 560 at the site's 1.06 desktop zoom)")
        await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
