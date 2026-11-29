"""The betslip bar on the home pages prices the slip, with the Parlay Builder's own numbers (owner 11/28 8:34 AM: "Yes all of them").

The bar under Today, Model's Best and Trend check said "3 legs in your slip". It now says what the slip pays at FanDuel and the model's
chance that every leg hits, repriced at each tap. Those two numbers are the builder's: the bar runs the builder's own slip maths
(slipdrawer.slipmath_js lifts the text between the SLIPMATH marks in build_builder.py) on the builder's own legs (/b/slip.json). This test
holds it to that the direct way - it builds the same slip on the Parlay Builder and reads the price and the chance off its slip:
  - one leg, two legs in different games, two legs in one game (a same-game estimate, marked with the "about" sign), three legs with a
    same-game pair: the bar's price and chance are the builder's, to the character;
  - a leg tapped on a card reprices the bar there and then;
  - a slip the bar cannot price - a leg this build does not know, a game that has kicked off - shows the count alone, as before;
  - nothing is fetched for a reader with no slip; the bar stays inside a phone's screen with its longest words.

Everything expected is read from the build, so the test runs in any week. Pages are opened at 390x844, the outside world cut off, a
day and a half before the first kickoff still to come.
  python3 tests/slip_bar.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, math, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8915; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
bh = open(os.path.join(ROOT, "build", "index.html"), encoding="utf-8").read(); _m = re.search(r'src="(/build/data-[0-9a-f]+\.js)"', bh)
js = open(os.path.join(ROOT, _m.group(1).lstrip("/")), encoding="utf-8").read(); BS = json.JSONDecoder().raw_decode(js[js.index("{", js.index("window.__BS = ")):])[0]
SLIPF = os.path.join(ROOT, "b", "slip.json"); SD = json.load(open(SLIPF, encoding="utf-8")) if os.path.exists(SLIPF) else None
key = lambda l: f'{l["pl"]}|{l["m"]}|{int(math.floor(float(l.get("ln") or 1) + 0.5))}'
am = lambda o: f"+{int(o)}" if o > 0 else str(int(o))
BAR = """() => { var b = document.getElementById('hsbar'); if(!b) return null; var r = b.getBoundingClientRect(), s = b.querySelector('small'), a = b.querySelector('a'), ar = a.getBoundingClientRect();
  return {on: b.classList.contains('on'), top: (b.querySelector('b') || {}).textContent || '', sub: s && !s.hidden ? s.textContent : '', left: Math.round(r.left), right: Math.round(r.right), h: Math.round(r.height), vw: innerWidth,
          go: a.getAttribute('href'), goH: Math.round(ar.height), goIn: ar.right <= r.right + 0.5 && ar.left >= r.left}; }"""
BUILDER = """() => { var p = document.getElementById('price'), d = p ? p.children : []; if(!d.length) return null;
  return {price: d[0].querySelector('b').textContent.trim(), fair: d[1] ? d[1].querySelector('b').textContent.trim() + ' to hit' : '', n: document.querySelectorAll('#slipLegs > li:not(.empty)').length}; }"""

async def main():
    if not SD:
        check(False, "/b/slip.json is not in this build: the bar has nothing to price a slip from"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1)
    legs = BS["legs"]; week = BS["week"]; kos = {g["gid"]: g.get("ko") or 0 for g in BS["games"]}
    fut = sorted(k for k in kos.values() if k)
    if not fut:
        check(True, "the builder's data has no kickoff times: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    # the clock: a day and a half before the first kickoff still ahead of the build (the page's own stamp)
    m = re.search(r'window\.__TD = (\{.*?\});</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S)
    try: built = __import__("datetime").datetime.fromisoformat(json.loads(m.group(1))["built"]).timestamp() * 1000
    except Exception: built = os.path.getmtime(os.path.join(ROOT, "index.html")) * 1000
    ahead = [k for k in fut if k > built + 3600e3]
    if not ahead:
        check(True, "every game has kicked off on this build: no slip can be priced"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = int(max(built + 1000, ahead[0] - 36 * 3600e3))
    # ---- the legs: first of its key (the one the builder's own index points at), an over on a player, priced, in a game still to come ----
    first = {}
    for l in legs: first.setdefault(key(l), l)
    pool = [l for l in first.values() if not l.get("gl") and not l.get("u") and l.get("c") and l.get("fd") and kos.get(l["g"], 0) > T0 + 3600e3 and l["m"] not in ("First TD",) and 0.2 < l["p"] < 0.8]
    corr = BS.get("corr") or {}
    def rel(x, y): return corr.get(("TM" if x["tm"] == y["tm"] else "OPP") + "|" + "|".join(sorted([x["c"], y["c"]])), 0)
    pair = next(((x, y) for x in pool for y in pool if x["g"] == y["g"] and x["pl"] != y["pl"] and abs(rel(x, y)) >= 0.1), None)
    if not pair:
        check(True, "no two priced legs in one game with a known pull between them: nothing to compare"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    A, C = pair; B = next((l for l in pool if l["g"] != A["g"]), None)
    slips = [("one leg", [A]), ("two legs in one game", [A, C])] + ([("two legs in different games", [A, B]), ("three legs, two of them in one game", [A, C, B])] if B else [])
    print(f"   legs: {key(A)} + {key(C)} (same game {A['g']}, pull {rel(A, C):+.2f})" + (f" + {key(B)} ({B['g']})" if B else ""))
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme="light")
        await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','light')}}catch(e){{}};(function(){{var R=Date.now,S=R();window.__T={T0};Date.now=function(){{return window.__T+(R()-S)}};window.__setT=function(t){{window.__T=t-(R()-S)}};}})();")
        asked = []
        async def gate(route, request):
            if "/b/slip.json" in request.url: asked.append(request.url)
            await (route.continue_() if "127.0.0.1" in request.url else route.abort())
        await ctx.route("**/*", gate)
        home = await ctx.new_page(); errs = []; home.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await home.goto(f"http://127.0.0.1:{PORT}/best/", wait_until="domcontentloaded"); await home.wait_for_timeout(2500)
        s0 = await home.evaluate(BAR)
        check(bool(s0) and not s0["on"] and not asked, f"with no slip there is no bar, and the legs file is not fetched ({len(asked)} requests)")
        bld = await ctx.new_page(); berrs = []; bld.on("pageerror", lambda e: berrs.append(str(e)[:200]))
        async def put(page, keys):
            await page.evaluate("(a) => { var k = 'bs_slipk_w' + a[0], v = JSON.stringify(a[1]); localStorage.setItem(k, v); window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: v})); }", [week, keys])
        async def bar_after(keys, want_sub=True):
            await put(home, keys)
            for _ in range(40):
                s = await home.evaluate(BAR)
                if s and s["on"] and (bool(s["sub"]) == want_sub) and s["top"].startswith(f"{len(keys)} leg"): return s
                await home.wait_for_timeout(100)
            return await home.evaluate(BAR)
        for label, ls in slips:
            keys = [key(l) for l in ls]; s = await bar_after(keys)
            # the same slip on the Parlay Builder (it reads the shared key as it loads)
            await bld.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await bld.wait_for_timeout(2200); q = await bld.evaluate(BUILDER)
            pct = (q or {}).get("fair", "").split(" to hit")[0]; n = len(ls)
            check(bool(q) and q["n"] == n and s["top"] == f"{n} leg{'' if n == 1 else 's'} · {q['price']}" and s["sub"] == f"{pct} to hit" and not errs and not berrs,
                  f"{label}: the bar reads {s['top']!r} / {s['sub']!r} - the builder's own slip says {q['price'] if q else None!r} and {pct!r} to hit ({errs[:1]} {berrs[:1]})")
            if n == 1: check(s["top"] == f"1 leg · {am(A['o'])}" and s["sub"] == f"{round(A['p'] * 100)}% to hit", f"   one leg is its own FanDuel price and its own chance ({am(A['o'])}, {round(A['p'] * 100)}%)")
            if label == "two legs in one game": check(s["top"].split(" · ")[1].startswith("≈ "), f"   legs in one game are a same-game estimate, marked as about ({s['top']!r})")
            if label == "two legs in different games": check("≈" not in s["top"], f"   legs in different games multiply: no about sign ({s['top']!r})")
            check(0 <= s["left"] and s["right"] <= s["vw"] and s["h"] <= 64 and s["go"] == "/build/" and s["goIn"] and s["goH"] >= 28, f"   and the bar is inside the screen with Open betslip still on it ({s['left']}..{s['right']} of {s['vw']}px, {s['h']}px tall)")
            if SHOTS and n >= 2 and label.startswith("three"): await home.screenshot(path=os.path.join(SHOTS, "slip_bar.png"))
        check(len(asked) == 1, f"the legs file was fetched once for all of that ({len(asked)} requests)")
        # ---- a tap on a card's price reprices the bar there and then ----
        await put(home, []); await home.wait_for_timeout(300)
        card = await home.evaluate("() => { var a = Array.from(document.querySelectorAll('article.play a.more.px')).filter(function(x){ return x.offsetParent !== null; })[0]; if(!a) return null; a.setAttribute('data-t', '1'); return {k: new URL(a.href).searchParams.get('add'), px: a.getAttribute('data-px')}; }")
        if card and card["k"] in SD["legs"]:
            await home.tap("article.play a.more.px[data-t]"); await home.wait_for_timeout(500); s = await home.evaluate(BAR); l1 = first.get(card["k"])
            check(s["on"] and s["top"] == f"1 leg · {am(l1['o'])}" and s["sub"] == f"{round(l1['p'] * 100)}% to hit", f"a tap on a card's price reprices the bar at once: {s['top']!r} / {s['sub']!r} for {card['k']}")
        # ---- a slip it cannot price shows the count alone ----
        s = await bar_after([key(A), "Nobody Atall|Receiving Yards|50"], want_sub=False)
        check(s["on"] and s["top"] == "2 legs in your slip" and s["sub"] == "", f"a leg this build does not know: the count alone, as before ({s['top']!r} / {s['sub']!r})")
        await home.evaluate("(t) => window.__setT(t)", kos[A["g"]] + 60e3); s = await bar_after([key(A)], want_sub=False)
        check(s["on"] and s["top"] == "1 leg in your slip" and s["sub"] == "", f"a minute after his game kicks off: the count alone ({s['top']!r} / {s['sub']!r})")
        check(not errs, f"no page errors on the home page ({errs[:1]})")
        await ctx.close(); await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
