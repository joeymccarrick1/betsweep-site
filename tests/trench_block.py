"""'In the trenches' on the game previews (owner 12/2: "That limit about pressure man/zone personnel groupings. I really want"): scheme.py's
numbers are sane (every rate a rate, every rank a rank, eleven men on the field), the block stands on every preview on both offenses'
tabs, it fits a phone, its credit line is on the page (a condition of the charting's licence), its fold opens, and when the numbers
are for another week or a team is missing the page has no block instead of a wrong one.
SITE=<built site> OUT=<build's out folder> python3 tests/trench_block.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, http.server, json, os, re, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); OUT = os.environ.get("OUT") or os.path.join(HERE, "out"); B = os.environ.get("BASE")
sys.path.insert(0, HERE)
import scheme
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
S = scheme.read(OUT)
if not S:
    print("SKIP no out/scheme.json in this build (the step is soft: the previews then carry no block)"); sys.exit(0)
T = S["teams"]; n = S["n"]
# ---- the numbers
RATE = ("home", "sack", "dsucc", "blitz", "pa", "screen", "rsucc", "box8", "motion", "nh", "rpo", "gun", "under", "neu")
bad = [(t, side, k, r[side][k]) for t, r in T.items() for side in ("o", "d") for k in RATE if r[side].get(k) is not None and not (0 <= r[side][k] <= 1)]
check(n >= 28 and not bad, f"{n} teams have numbers and every rate is between 0 and 1 ({bad[:2]})")
bad = [(side, k) for side in ("o", "d") for k, rk in S["rank"][side].items() if sorted(rk.values()) != list(range(1, len(rk) + 1))]
check(not bad, f"every rank list is 1 to its length with no gaps or ties ({bad[:3]})")
bad = [(side, k) for side in ("o", "d") for k, rk in S["rank"][side].items() for a in rk for b in rk if rk[a] < rk[b] and T[a][side][k] < T[b][side][k]]
check(not bad, f"#1 is the highest number in every list ({bad[:2]})")
lo, ld = S["lg"]["o"], S["lg"]["d"]
check(all(abs(lo[k] - ld[k]) < 0.01 for k in ("home", "sack", "dsucc", "rsucc") if k in lo and k in ld), f"the league's offenses and defenses average the same on the plays they share (got home {lo.get('home')} / {ld.get('home')}, sacks {lo.get('sack')} / {ld.get('sack')})")
if S["has"]["snaps"]:
    five = [T[t]["o"]["wr"] + T[t]["o"]["te"] + T[t]["o"]["rb"] for t in T if T[t]["o"].get("wr") is not None]
    check(five and all(4.7 <= x <= 5.2 for x in five), f"receivers, tight ends and backs add up to the five eligible players a snap on every team ({min(five):.2f} to {max(five):.2f}; a sixth lineman pulls it under five)")
    dbs = [T[t]["d"]["dbk"] for t in T if T[t]["d"].get("dbk") is not None]
    check(dbs and all(3.8 <= x <= 6.2 for x in dbs), f"defensive backs on the field per snap sit between base and dime on every team ({min(dbs):.2f} to {max(dbs):.2f})")
m = S["charted"]; check(m["plays"] > 0 and (not S["has"]["ftn"] or m["matched"] / m["plays"] > 0.8), f"{m['matched']} of {m['plays']} dropbacks and runs carry the weekly charting")
# ---- no block instead of a wrong one
check(scheme.block(None, "BUF", "NE") == "" and scheme.block(S, "XXX", next(iter(T))) == "" and scheme.block(S, next(iter(T)), "XXX") == "", "no numbers, or a team that is not in them: the block is left out")
texts = [t for a in T for b in T if a != b for t in scheme.reads(S, a, b)]
check(texts and not any(re.search(r"\b1st\b|None|nan", t) for t in texts) and all(len(scheme.reads(S, a, b)) <= 3 for a in T for b in T if a != b), f"the sentences over every pairing ({len(texts)}) never say '1st most', never print an empty value, and are three at most")
# ---- the pages
ddir = os.path.join(SITE, "dossier"); games = sorted(d for d in (os.listdir(ddir) if os.path.isdir(ddir) else []) if os.path.isfile(os.path.join(ddir, d, "index.html")))
BD = json.load(open(os.path.join(OUT, "builder_data.json"))); week = int(BD.get("week") or 0)
if int(S.get("week") or 0) != week:
    miss = [g for g in games if 'class="sch"' in open(os.path.join(ddir, g, "index.html"), encoding="utf-8").read()]
    check(not miss, f"the numbers are for Week {S.get('week')} and the build is Week {week}: no preview shows them ({miss[:2]})")
    print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
want = {g["gid"]: (g["a"], g["b"]) for g in BD.get("games", []) if g["a"] in T and g["b"] in T}
got = {g: open(os.path.join(ddir, g, "index.html"), encoding="utf-8").read().count('<section class="sch">') for g in games}
check(want and all(got.get(g) == 2 for g in want), f"all {len(want)} previews carry the block on both offenses' tabs ({[g for g in want if got.get(g) != 2][:3]})")
if S.get("credit"):
    check(all(open(os.path.join(ddir, g, "index.html"), encoding="utf-8").read().count("FTN Data via nflverse (CC BY-SA 4.0)") >= 2 for g in want), "the charting's credit line stands under every block")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); gid = sorted(want)[0]; a, bb = want[gid]
        for theme in ("dark", "light"):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
            await pg.goto(f"{B}/dossier/{gid}/#o{a.lower()}"); await pg.wait_for_timeout(900)
            d = await pg.evaluate("""() => { const vis = e => !!e && e.getClientRects().length > 0, all = [...document.querySelectorAll('section.sch')], s = all.find(vis); if(!s) return null;
              const rows = [...s.querySelectorAll('tbody tr')].map(r => [...r.children].map(c => c.textContent.trim())), sm = s.querySelector('details summary'), r = sm.getBoundingClientRect();
              return {n: all.length, shown: all.filter(vis).length, rows, head: [...s.querySelectorAll('thead th')].map(t => t.textContent), h2: s.querySelector('h2').textContent, over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                tw: Math.max(...[...s.querySelectorAll('.tw')].map(t => t.scrollWidth - t.clientWidth)), sum: Math.round(r.height), open: s.querySelector('details').open, text: s.innerText,
                small: Math.min(...[...s.querySelectorAll('td, small, p, li, i')].filter(vis).map(e => parseFloat(getComputedStyle(e).fontSize))), ranks: [...s.querySelectorAll('td i')].map(i => i.textContent)}; }""")
            check(bool(d) and d["n"] == 2 and d["shown"] == 1 and a in d["h2"] and bb in d["h2"] and not errs, f"{theme}: {gid} opened on {a}'s offense shows that side's block and only that one ({d and d['h2'][:60]!r}; {errs[:1]})")
            if not d: await ctx.close(); continue
            check(len(d["rows"]) >= 4 and d["head"][1].startswith(a) and d["head"][2].startswith(bb) and all(re.search(r"\d", r[1]) or r[1] == "-" for r in d["rows"]), f"   {len(d['rows'])} rows, {a}'s offense against {bb}'s defense, a number in every cell")
            check(d["over"] <= 0 and d["tw"] <= 0, f"   nothing runs off a 390px screen (page {d['over']}, table {d['tw']})")
            check(all(re.fullmatch(r"#\d{1,2}", x) and 1 <= int(x[1:]) <= n for x in d["ranks"]) and len(d["ranks"]) >= 8, f"   every rank on it reads #1 to #{n} ({len(d['ranks'])} of them)")
            check(not re.search(r"undefined|NaN|None|\bnan\b", d["text"]) and "Context, not a pick" in d["text"], "   no empty value on it, and it says it is context, not a pick")
            check(d["small"] >= 11, f"   its smallest text is {d['small']}px")
            check(d["sum"] >= 40 and not d["open"], f"   'How to read this' is shut and {d['sum']}px tall to tap")
            await pg.tap("section.sch:not([hidden]) details summary" if await pg.evaluate("() => !![...document.querySelectorAll('section.sch')].find(e => e.getClientRects().length > 0 && !e.hidden)") else "section.sch details summary"); await pg.wait_for_timeout(250)
            o = await pg.evaluate("() => { const s = [...document.querySelectorAll('section.sch')].find(e => e.getClientRects().length > 0), d = s.querySelector('details'); return {open: d.open, t: d.innerText}; }")
            check(o["open"] and "stands in for charted pressure" in o["t"] and "only after a season" in o["t"], "   a tap opens it: what 'flushed' stands in for, and that man or zone is published only after a season")
            await pg.goto(f"{B}/dossier/{gid}/"); await pg.wait_for_timeout(700)
            g0 = await pg.evaluate("() => [...document.querySelectorAll('section.sch')].filter(e => e.getClientRects().length > 0).length")
            check(g0 == 0, "   the Game tab the page opens on is as it was: the block waits on each offense's tab")
            await ctx.close()
        # ---- a team's own page: the Trenches tab
        tdir = os.path.join(SITE, "teams"); tp = {t: open(os.path.join(tdir, t.lower(), "index.html"), encoding="utf-8").read().count('<section class="sch">') for t in T if os.path.isfile(os.path.join(tdir, t.lower(), "index.html"))}
        check(len(tp) == len(T) and all(v == 1 for v in tp.values()), f"all {len(tp)} team pages carry the block once ({[t for t, v in tp.items() if v != 1][:3]})")
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); await pg.route(lambda u: not u.startswith(B), lambda r: r.abort())
        await pg.goto(f"{B}/teams/{a.lower()}/"); await pg.wait_for_timeout(800)
        VISN = "() => [...document.querySelectorAll('section.sch')].filter(e => e.getClientRects().length > 0).length"
        v0 = await pg.evaluate(VISN); tabs = await pg.evaluate("() => [...document.querySelectorAll('.fxtabs button, .fxtabs a, [role=tab]')].filter(e => e.getClientRects().length > 0).map(e => ({t: e.textContent.trim(), r: Math.round(e.getBoundingClientRect().right), h: Math.round(e.getBoundingClientRect().height)}))")
        tr = next((x for x in tabs if x["t"] == "Trenches"), None)
        check(v0 == 0 and tr is not None and tr["r"] <= 390 and tr["h"] >= 40 and not errs, f"{a}'s page opens on Stats as before, with a Trenches tab that fits the row ({[x['t'] for x in tabs]}, right edge {tr and tr['r']}; {errs[:1]})")
        await pg.goto(f"{B}/teams/{a.lower()}/#trenches"); await pg.wait_for_timeout(800)
        d = await pg.evaluate("() => { const s = [...document.querySelectorAll('section.sch')].find(e => e.getClientRects().length > 0); return s ? {head: [...s.querySelectorAll('thead th')].map(t => t.textContent), rows: s.querySelectorAll('tbody tr').length, li: s.querySelectorAll('ul.fl li').length, over: document.documentElement.scrollWidth - document.documentElement.clientWidth, h2: s.querySelector('h2').textContent} : null; }")
        check(bool(d) and d["head"][1:] == ["Offense", "Defense"] and d["rows"] >= 4 and d["li"] == 0 and d["over"] <= 0 and a in d["h2"], f"   #trenches opens it: {a}'s offense beside its own defense, no matchup sentences, nothing off the screen ({d and d['head']})")
        await ctx.close()
        ctx = await b.new_context(viewport={"width": 1280, "height": 900}); pg = await ctx.new_page(); await pg.route(lambda u: not u.startswith(B), lambda r: r.abort()); await pg.goto(f"{B}/dossier/{gid}/"); await pg.wait_for_timeout(700)
        w = await pg.evaluate("() => { const v = [...document.querySelectorAll('section.sch')].filter(e => e.getClientRects().length > 0); return {n: v.length, side: v.length === 2 && v[1].getBoundingClientRect().left >= v[0].getBoundingClientRect().right, over: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }")
        check(w["n"] == 2 and w["side"] and w["over"] <= 0, f"wide screen: both offenses' blocks are on screen, one in each column ({w})")
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
