"""The player sheet from the search, on every kind of page (owner 11/28 8:34 AM: "Yes all of them").

The sheet (psheet.py) used to live on the home pages only. Its script and styles are site-wide now, and the search in the header
opens it over whatever page the reader is on:
  - a player with lines this week: a tap on his name in the search opens his sheet in place - the page's address does not change,
    the search shuts, the sheet is his; a player with no lines keeps a plain link to his page;
  - the sheet looks the same on every page: its parts are compared, style for style, with the sheet on Model's Best;
  - a tap on a rung's price puts that leg in the one slip every page shares - through the Parlay Builder's own hooks on the builder,
    through the page's own slip on a home page, and by the sheet itself elsewhere, with the page's slip told about it - and a second
    tap takes it out;
  - closing the sheet, or the phone's back gesture, leaves the reader on the page they were on.

Everything expected is read from the build (the search index, the sheets, the builder's data), so the test runs in any week. Pages are
opened at 390x844, the outside world cut off, a day and a half before the first kickoff still to come.
  python3 tests/sheet_search.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8914; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
IDX = json.load(open(os.path.join(ROOT, "b", "players.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "b", "players.json")) else []
def sheet_of(p):
    f = os.path.join(ROOT, "player", p["s"], "sheet.json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
# what the sheet's parts look like: enough of each to tell a page that restyles them (the family is the first one named - the fallbacks differ by page)
PARTS = {"sheet": ".psh", "close": ".pshx", "name": ".pshwho h2", "box": ".pshsel", "title": ".pshmk b", "count": ".psh .h5 p b", "whytag": ".psh .legwhy li b", "fd": ".pshbks:not([hidden]) a.fdb", "dk": ".pshbks:not([hidden]) a.dkb",
         "hr": ".pshbks:not([hidden]) a.hrb", "th": ".pshlad thead th", "line": ".pshr.on .pshln", "model": ".pshr.on td.pshm", "price": ".pshr.on a.more.px", "priceplus": ".pshr.on a.more.px i", "full": ".pshfull"}
LOOK = """(P) => { var K = ['display', 'fontSize', 'fontWeight', 'lineHeight', 'letterSpacing', 'textTransform', 'color', 'backgroundColor', 'borderTopWidth', 'borderTopColor', 'borderRadius', 'paddingTop', 'paddingLeft', 'marginTop', 'textDecorationLine', 'textAlign'], o = {};
  Object.keys(P).forEach(function(k){ var e = document.querySelector(P[k]); if(!e){ o[k] = null; return; } var cs = getComputedStyle(e), r = e.getBoundingClientRect(), d = {w: Math.round(r.width), h: Math.round(r.height), family: cs.fontFamily.split(',')[0].replace(/"/g, '').trim()};
    K.forEach(function(p){ d[p] = cs[p]; }); o[k] = d; }); return o; }"""
READ = """() => { var vis = function(e){ return !!(e && (e.offsetWidth || e.offsetHeight)); }, ov = document.querySelector('.pshov'), root = document.querySelector('.pshroot'), sb = document.querySelector('.bssrch');
  var r = ov ? ov.querySelector('.psh').getBoundingClientRect() : null, top = r ? document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.bottom - 6)) : null;
  return {open: !!ov, loaded: !!root, name: root ? (root.querySelector('.pshwho h2') || {}).textContent : '', search: !!(sb && sb.classList.contains('open')), path: location.pathname + location.hash, lock: document.documentElement.classList.contains('pshopen'),
    onTop: !!(top && ov && ov.contains(top)), fits: r ? (r.left >= -0.5 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5) : null, focus: document.activeElement ? (document.activeElement.id || document.activeElement.className || document.activeElement.tagName) : '',
    rows: root ? Array.from(root.querySelectorAll('.pshp:not([hidden]) .pshr')).map(function(x){ var a = x.querySelector('a.more.px'); return {k: x.getAttribute('data-k'), btn: a ? {shown: vis(a), in: a.classList.contains('inslip'), pressed: a.getAttribute('aria-pressed'), txt: a.textContent} : null}; }) : [],
    no: root ? ((root.querySelector('.pshno:not([hidden])') || {}).textContent || '') : '',
    line: (function(){ var p = root && root.querySelector('.pshslip'); if(!p || p.hidden) return null; var a = p.querySelector('a'), r = p.getBoundingClientRect(), sr = ov.querySelector('.psh').getBoundingClientRect(); return {txt: p.querySelector('span').textContent, go: a ? a.getAttribute('href') : null, h: Math.round(r.height), fits: r.left >= sr.left && r.right <= sr.right + 0.5}; })(), over: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }"""

async def main():
    have = [(p, sheet_of(p)) for p in IDX if p.get("l")]; have = [(p, s) for p, s in have if s and s.get("ko")]
    if not have:
        check(True, "no player in the search index has a sheet in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    built = max(os.path.getmtime(os.path.join(ROOT, "index.html")) * 1000, 0); m = re.search(r'window\.__TD = (\{.*?\});</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S)
    try: built = __import__("datetime").datetime.fromisoformat(json.loads(m.group(1))["built"]).timestamp() * 1000
    except Exception: pass
    fut = sorted([(p, s) for p, s in have if s["ko"] > built + 3600e3], key=lambda t: (t[1]["ko"], t[0]["n"]))
    if not fut:
        check(True, "every player with a sheet has kicked off: nothing to add to a slip"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = int(max(built + 1000, fut[0][1]["ko"] - 36 * 3600e3)); P, S = fut[-1]; week = S["week"]   # the last game to kick off: its player can be added on any page
    idle = next((p for p in IDX if not p.get("l")), None)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def open_(path):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme="light")
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','light')}}catch(e){{}};(function(){{var R=Date.now,S=R();Date.now=function(){{return {T0}+(R()-S)}};}})();")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await ctx.route("**/*", gate)
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="domcontentloaded"); await pg.wait_for_timeout(2500)
            return pg, ctx, errs
        async def find(pg, name):
            """open the search, type his name; the result that is him"""
            await pg.tap("#bssrchbtn"); await pg.wait_for_timeout(250); await pg.fill(".bssrch input", name); await pg.wait_for_timeout(900)
            return await pg.evaluate("(n) => { var a = Array.from(document.querySelectorAll('.bssrch ul li a.pl')).filter(function(x){ return x.firstChild && x.firstChild.nodeValue === n; })[0]; if(!a) return null; a.setAttribute('data-t', '1'); return {href: a.getAttribute('href'), psh: a.getAttribute('data-psh')}; }", name)
        slip = lambda: f"JSON.parse(localStorage.getItem('bs_slipk_w{week}') || '[]')"
        ref = None
        pages = [("/best/", "Model's Best (a home page: its own slip)"), ("/boards/", "Matchup Boards (the page slip)"), ("/live/", "Live"), ("/build/", "Parlay Builder (its own hooks)"), ("/news/", "News desk"), ("/me/", "My BetSweep")]
        for path, label in pages:
            if not os.path.exists(os.path.join(ROOT, path.strip("/"), "index.html")): print(f"   {label}: no page in this build"); continue
            pg, ctx, errs = await open_(path); hit = await find(pg, P["n"])
            check(bool(hit) and hit["psh"] == P["s"] and hit["href"] == f"/player/{P['s']}/", f"{label}: the search lists {P['n']} as a player with lines this week, still a link to his page ({hit})")
            if not hit: await ctx.close(); continue
            await pg.tap(".bssrch a.pl[data-t]")
            try: await pg.wait_for_selector(".pshroot", timeout=8000)
            except Exception: pass
            await pg.wait_for_timeout(500); s = await pg.evaluate(READ)
            check(s["open"] and s["loaded"] and s["name"] == P["n"] and not s["search"] and s["path"] == path and s["lock"] and s["onTop"] and s["fits"] and s["over"] <= 0 and not errs,
                  f"{label}: a tap on his name opens his sheet over the page - the search shuts, the address stays {path}, the sheet is on top of everything and inside the screen ({s['name']!r}, on top {s['onTop']}; {errs[:1]})")
            look = await pg.evaluate(LOOK, PARTS)
            if ref is None: ref = look; check(all(look[k] for k in PARTS if k not in ("dk", "hr", "whytag")), f"{label}: the sheet's parts are all there to compare other pages against ({[k for k in PARTS if not look[k]]} absent)")
            else:
                diff = [(k, q, ref[k][q], (look[k] or {}).get(q)) for k in PARTS if ref[k] for q in ref[k] if (look[k] or {}).get(q) != ref[k][q]] + [(k, "absent") for k in PARTS if look[k] and not ref[k]]
                check(not diff, f"{label}: the sheet looks the same here as on Model's Best, part for part ({len(diff)} differences; first: {diff[:2]})")
            if SHOTS and path in ("/boards/", "/build/"): await pg.screenshot(path=os.path.join(SHOTS, f"sheet_search_{path.strip('/')}.png"))
            # ---- a price puts the leg in the one slip every page shares, and a second tap takes it out ----
            row = next((r for r in s["rows"] if r["btn"] and r["btn"]["shown"]), None)
            if row is None: check(True, f"{label}: no price button on screen for him (kicked off): nothing to add")
            else:
                sel = f'.pshr[data-k="{row["k"]}"] a.more.px'.replace("'", "\\'")
                before = await pg.evaluate(slip()); await pg.evaluate("(k) => { var r = Array.from(document.querySelectorAll('.pshr')).filter(function(x){ return x.getAttribute('data-k') === k; })[0]; r.querySelector('a.more.px').setAttribute('data-t2', '1'); }", row["k"])
                await pg.tap(".pshr a.more.px[data-t2]"); await pg.wait_for_timeout(450); s1 = await pg.evaluate(READ); after = await pg.evaluate(slip()); r1 = next(r for r in s1["rows"] if r["k"] == row["k"])
                # the page's own slip: the builder's hook, the boards' slip bar, a home page's bar, or on Live the Your slips tab its open betslip makes
                own = await pg.evaluate("(k) => ({builder: window.bsSlipHas ? window.bsSlipHas(k) : null, bar: (function(){ var n = document.querySelector('#bslipbar .n'); return n ? n.textContent : null; })(), home: (function(){ var h = document.querySelector('#hsbar b'); return h ? h.textContent : null; })(), live: !!document.querySelector('.hubb[data-hub=\"__slips\"]')})", row["k"])
                told = own["live"] if path == "/live/" else ((own["builder"] is True) or (own["bar"] is not None and own["bar"].strip() not in ("", "0")) or (own["home"] is not None and own["home"].startswith("1 leg")) or (own["builder"] is None and own["bar"] is None and own["home"] is None))
                check(s1["open"] and s1["path"] == path and row["k"] in after and row["k"] not in before and r1["btn"]["in"] and r1["btn"]["pressed"] == "true" and "✓" in r1["btn"]["txt"] and told and not s1["no"] and not errs,
                      f"{label}: a tap on a rung's price adds that leg to the shared slip without leaving the sheet, the button shows it, and the page's own slip knows ({row['k']}; page slip {own}; {errs[:1]})")
                ln = s1["line"]; n1 = len(after)
                check(bool(ln) and ln["txt"] == f"{n1} leg{'' if n1 == 1 else 's'} in your slip" and ln["go"] == (None if path == "/build/" else "/build/") and ln["h"] >= 44 and ln["fits"] and s["line"] is None,
                      f"{label}:   and a line in the sheet says how many legs the slip holds now, with the way to the betslip{' (none needed: this is the builder)' if path == '/build/' else ''} ({ln})")
                await pg.tap(".pshr a.more.px[data-t2]"); await pg.wait_for_timeout(450); s2 = await pg.evaluate(READ); after2 = await pg.evaluate(slip()); r2 = next(r for r in s2["rows"] if r["k"] == row["k"])
                check(row["k"] not in after2 and not r2["btn"]["in"] and r2["btn"]["pressed"] == "false" and s2["open"] and (s2["line"] is None) == (len(after2) == 0), f"{label}:   a second tap takes it out again, and the line goes with the last leg")
            # ---- shutting it: the close button, then the phone's back gesture ----
            await pg.tap(".pshx"); await pg.wait_for_timeout(450); s3 = await pg.evaluate(READ)
            check(not s3["open"] and not s3["lock"] and s3["path"] == path and "bssrchbtn" in s3["focus"], f"{label}: the close button shuts it, the page is where it was and the search button has the focus ({s3['path']}, focus {s3['focus']!r})")
            hit = await find(pg, P["n"]); await pg.tap(".bssrch a.pl[data-t]")
            try: await pg.wait_for_selector(".pshroot", timeout=8000)
            except Exception: pass
            await pg.go_back(); await pg.wait_for_timeout(500); s4 = await pg.evaluate(READ)
            check(not s4["open"] and s4["path"] == path and not errs, f"{label}: the phone's back gesture shuts the sheet and stays on the page ({s4['path']}; {errs[:1]})")
            if idle and path == "/boards/":
                h2 = await find(pg, idle["n"])
                check(bool(h2) and h2["psh"] is None and h2["href"] == f"/player/{idle['s']}/", f"{label}: a player with no lines this week ({idle['n']}) keeps a plain link to his page ({h2})")
            await ctx.close()
        # ---- a keyboard: Enter on the first result opens the sheet too ----
        ctx = await b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block", color_scheme="light")
        await ctx.add_init_script(f"(function(){{var R=Date.now,S=R();Date.now=function(){{return {T0}+(R()-S)}};}})();")
        async def gate2(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
        await ctx.route("**/*", gate2); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="domcontentloaded"); await pg.wait_for_timeout(2000)
        await pg.keyboard.press("/"); await pg.wait_for_timeout(250); await pg.keyboard.type(P["n"]); await pg.wait_for_timeout(900)
        first = await pg.evaluate("(function(){ var a = document.querySelector('.bssrch ul li a.pl'); return a ? a.getAttribute('data-psh') : null; })()")
        await pg.keyboard.press("Enter")
        try: await pg.wait_for_selector(".pshroot", timeout=8000)
        except Exception: pass
        await pg.wait_for_timeout(400); k1 = await pg.evaluate(READ)
        check(bool(first) and k1["open"] and k1["loaded"] and k1["path"] == "/boards/" and not errs, f"a keyboard: / opens the search and Enter on the first result opens his sheet, still on /boards/ ({k1['name']!r}; {errs[:1]})")
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400); k2 = await pg.evaluate(READ)
        check(not k2["open"] and k2["path"] == "/boards/", "a keyboard:   Escape shuts it")
        await ctx.close(); await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
