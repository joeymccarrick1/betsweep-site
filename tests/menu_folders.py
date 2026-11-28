"""The menu's folders (owner 11/28 9:25 AM: "Can we make the menu organization a little better. Add folders if you have to just make
everything optimized a bit better").

Betting was one folder of ten pages. The menu is now seven folders - Games, Picks, Slip tools, Players, Fantasy, Play, Results - none
longer than six; a shut folder on a phone says in one line what is inside it; My BetSweep is the second line of a phone's menu.

Held here, on the built pages:
  the list      the folders and their order; no folder past six pages; no page in two folders; every link is a page of this build; Trend
                check is in Picks; the "Every page" directory lists the same folders and the same pages (one list, two places).
  a phone       Today, then My BetSweep, then the folders; with every folder shut the whole menu fits a 390x844 screen without a scroll
                and each folder shows one line of what is inside, on one line; the folder of the page you are on is open and the page
                marked; a tap opens a folder and shuts the other; the open folder's own summary line is away.
  a desktop     at 1241, 1280, 1366 and 1440px the row is one line and inside the screen - also with the signed-in pill in it - and
                each folder's list opens under its name, inside the screen, without the summary line.
  older pages   a page built in an earlier week (their menus are refreshed at every build) carries the same folders.

  python3 tests/menu_folders.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, glob, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8917; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
WANT = ["Games", "Picks", "Slip tools", "Players", "Fantasy", "Play", "Results"]
def nav_of(path):
    f = os.path.join(ROOT, path.strip("/"), "index.html") if path != "/" else os.path.join(ROOT, "index.html")
    if not os.path.exists(f): return None
    m = re.search(r'<nav class="sitenav".*?</nav>', open(f, encoding="utf-8").read(), re.S); return m.group(0) if m else None
def folders(nav):
    out = []
    for m in re.finditer(r'<div class="dd[^"]*"><button[^>]*class="ddb"[^>]*><span class="ddl"><b>([^<]+)</b><small class="dds">([^<]*)</small></span>.*?<div class="ddm">(.*?)</div></div>', nav, re.S):
        out.append((m.group(1), m.group(2), re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)<small>', m.group(3))))
    return out
def is_page(h):
    p = h.split("#")[0].split("?")[0]
    return os.path.exists(os.path.join(ROOT, p.strip("/"), "index.html")) if p != "/" else os.path.exists(os.path.join(ROOT, "index.html"))
STATE = """() => { var n = document.getElementById('sitenav'), t = n.querySelector('.tabs'), vis = function(e){ return e.getClientRects().length > 0; };
  var rows = Array.from(t.children).filter(vis).map(function(e){ var r = e.getBoundingClientRect(), b = e.querySelector ? e.querySelector('.ddb') : null, s = b ? b.querySelector('.dds') : null, nm = b ? b.querySelector('.ddl b') : null;
    return {cls: e.className, txt: nm ? nm.textContent : (e.id === 'navask' ? 'ask' : e.textContent.trim().slice(0, 30)), top: Math.round(r.top), h: Math.round(r.height), open: e.classList.contains('open'), on: e.classList.contains('on'),
            sum: s && vis(s) ? {t: s.textContent, h: Math.round(s.getBoundingClientRect().height), clip: s.scrollWidth - s.clientWidth} : null, links: b ? Array.from(e.querySelectorAll('.ddm a')).filter(vis).length : 0}; });
  var tr = t.getBoundingClientRect(), tabsBar = document.querySelector('.apptabs'), tb = tabsBar && vis(tabsBar) ? tabsBar.getBoundingClientRect().top : innerHeight;
  return {rows: rows, sh: t.scrollHeight, ch: t.clientHeight, bottom: Math.round(tr.bottom), bar: Math.round(tb), vh: innerHeight, over: document.documentElement.scrollWidth - innerWidth, cur: (t.querySelector('.ddm a.on') || {}).textContent || ''}; }"""
DESK = """() => { var n = document.getElementById('sitenav'), inn = n.querySelector('.in'), t = n.querySelector('.tabs'), vis = function(e){ return e.getClientRects().length > 0; };
  var kids = Array.from(inn.querySelectorAll(':scope > *, .tabs > *')).filter(vis).filter(function(e){ return e !== t; }), tops = {}, right = 0;
  kids.forEach(function(e){ var r = e.getBoundingClientRect(); tops[Math.round((r.top + r.bottom) / 2 / 12)] = 1; right = Math.max(right, r.right); });
  return {h: Math.round(n.getBoundingClientRect().height), rows: Object.keys(tops).length, right: Math.round(right), vw: innerWidth, over: document.documentElement.scrollWidth - innerWidth, menuBtn: vis(n.querySelector('.menu')),
          sums: Array.from(n.querySelectorAll('.dds')).filter(vis).length, labels: Array.from(n.querySelectorAll('.ddb')).map(function(b){ var r = b.getBoundingClientRect(); return [b.querySelector('.ddl b').textContent, Math.round(r.left), Math.round(r.right), b.scrollWidth - b.clientWidth]; }),
          ask: (function(){ var i = n.querySelector('#navaskq'); return i ? Math.round(i.getBoundingClientRect().width) : null; })()}; }"""

async def main():
    nav = nav_of("/boards/") or nav_of("/")
    if not nav:
        check(False, "no page with the site menu in this build"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1)
    F = folders(nav); names = [f[0] for f in F]; links = [h for f in F for h, _ in f[2]]
    check(names == WANT, f"the folders, in order: {names}")
    check(all(1 <= len(f[2]) <= 6 for f in F) and len(links) == len(set(links)), f"no folder runs past six pages and no page is filed twice ({ {f[0]: len(f[2]) for f in F} })")
    check(all(f[1].strip() for f in F), f"every folder has its one line of what is inside ({[f[1] for f in F][:3]} ...)")
    miss = [h for h in links if not is_page(h)]
    check(not miss, f"every one of the {len(links)} links is a page of this build ({miss[:4]})")
    by = {f[0]: [h for h, _ in f[2]] for f in F}
    check("/trends/" in by.get("Picks", []) and "/best/" in by.get("Picks", []) and "/build/" in by.get("Slip tools", []) and "/boards/" in by.get("Games", []) and by.get("Picks", [None])[0] == "/best/" and by.get("Slip tools", [None])[0] == "/build/",
          f"Trend check is in Picks beside Model's Best; the Parlay Builder leads Slip tools (Picks: {by.get('Picks')})")
    tops = re.findall(r'<div class="tabs">.*', nav, re.S)[0]
    order = re.findall(r'<a href="(/|/me/)" class="[^"]*">([^<]+)</a>|<div class="dd', tops)
    check([o[1] for o in order[:2]] == ["Today", "My BetSweep"] and order[2] == ("", ""), f"Today, then My BetSweep, then the folders ({[o[1] or 'folder' for o in order[:4]]})")
    allp = open(os.path.join(ROOT, "all", "index.html"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "all", "index.html")) else ""
    if allp:
        body = allp.split("</nav>", 1)[-1]; heads = [h for h in re.findall(r"<h2[^>]*>([^<]+)", body)]
        there = [h for h in links if f'href="{h}"' in body]
        check(all(n in heads for n in WANT) and len(there) == len(links), f"Every page lists the same folders and the same {len(links)} pages ({[n for n in WANT if n not in heads]}; missing {[h for h in links if h not in there][:3]})")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def ctx_(w, h, mobile, theme="light"):
            c = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate); return c
        # ---------------- a phone ----------------
        for theme in ("light", "dark"):
            c = await ctx_(390, 844, True, theme); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            # a page that is in no folder: every folder is shut
            await pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1200)
            await pg.tap("#sitenav button.menu"); await pg.wait_for_timeout(300); s = await pg.evaluate(STATE)
            rows = [r for r in s["rows"] if r["txt"] != "ask"]; fold = [r for r in rows if "dd" in r["cls"].split()]
            check([r["txt"] for r in rows[:2]] == ["Today", "My BetSweep"] and [r["txt"] for r in fold] == WANT and not any(r["open"] for r in fold) and not errs, f"phone, {theme}: the menu opens on Today, My BetSweep and seven shut folders ({[r['txt'] for r in rows[:3]]}; {errs[:1]})")
            bad = [(r["txt"], r["sum"]) for r in fold if not r["sum"] or r["sum"]["h"] > 22 or r["sum"]["clip"] > 0 or not r["sum"]["t"].strip()]
            check(not bad, f"phone, {theme}: each shut folder says what is inside, on one line, nothing cut off ({bad[:2]}; rows {fold[0]['h']}px)")
            check(s["sh"] <= s["ch"] + 1 and s["bottom"] <= s["bar"] + 1 and s["over"] <= 0, f"phone, {theme}: with every folder shut the whole menu is on the screen - no scroll ({s['sh']}px of menu in {s['ch']}px, ends at {s['bottom']}px, tab bar at {s['bar']}px)")
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"menu_folders_shut_{theme}.png"))
            # a tap opens a folder and shuts the other
            async def tap_folder(name):
                await pg.evaluate("(nm) => Array.from(document.querySelectorAll('#sitenav .dd')).forEach(function(d){ d.toggleAttribute('data-tap', d.querySelector('.ddl b').textContent === nm); })", name)
                await pg.tap("#sitenav .dd[data-tap] .ddb"); await pg.wait_for_timeout(250); st = await pg.evaluate(STATE); return {r["txt"]: r for r in st["rows"] if "dd" in r["cls"].split()}
            f2 = await tap_folder("Picks"); f3 = await tap_folder("Slip tools")
            check([k for k, r in f2.items() if r["open"]] == ["Picks"] and f2["Picks"]["links"] == len(by["Picks"]) and f2["Picks"]["sum"] is None and [k for k, r in f3.items() if r["open"]] == ["Slip tools"] and f3["Picks"]["links"] == 0 and f3["Picks"]["sum"] is not None and f3["Slip tools"]["links"] == len(by["Slip tools"]),
                  f"phone, {theme}: a tap opens a folder (Picks: {f2['Picks']['links']} pages, its summary line away) and the next tap shuts it for the other ({[k for k, r in f3.items() if r['open']]}, {f3['Slip tools']['links']} pages)")
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"menu_folders_open_{theme}.png"))
            # the folder of the page you are on is open, the page marked
            await pg.goto(f"http://127.0.0.1:{PORT}/trends/", wait_until="domcontentloaded"); await pg.wait_for_timeout(900)
            await pg.tap("#sitenav button.menu"); await pg.wait_for_timeout(300); s = await pg.evaluate(STATE); fold = [r for r in s["rows"] if "dd" in r["cls"].split()]
            check([r["txt"] for r in fold if r["open"]] == ["Picks"] and s["cur"].startswith("Trend check") and s["over"] <= 0 and not errs, f"phone, {theme}: on Trend check the menu opens with Picks open and Trend check marked ({s['cur'][:20]!r}; {errs[:1]})")
            await c.close()
        # ---------------- a desktop ----------------
        for w in (1241, 1280, 1366, 1440):
            c = await ctx_(w, 900, False); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1000); d = await pg.evaluate(DESK)
            check(not d["menuBtn"] and d["rows"] == 1 and d["h"] <= 60 and d["right"] <= d["vw"] and d["over"] <= 0 and d["sums"] == 0 and not any(x[3] > 0 for x in d["labels"]) and [x[0] for x in d["labels"]] == WANT and not errs,
                  f"desktop {w}px: the row is one line inside the screen, seven folder names, no summary lines ({d['h']}px tall, ends at {d['right']}px, Ask box {d['ask']}px; {errs[:1]})")
            # the signed-in row: the pill and Out in place of the My BetSweep tab (what account.py paints)
            await pg.evaluate("""() => { var s = document.getElementById('bsacct'); s.innerHTML = '<a class="me" href="/me/"><i>J</i>My BetSweep</a><button type="button" class="out">Out</button>'; var m = document.querySelector('.sitenav .tabs .mme'); if(m) m.remove(); }""")
            await pg.wait_for_timeout(150); d2 = await pg.evaluate(DESK)
            check(d2["rows"] == 1 and d2["h"] <= 60 and d2["right"] <= d2["vw"] and d2["over"] <= 0 and (d2["ask"] or 0) >= 100, f"desktop {w}px: and signed in, with the My BetSweep pill and Out in the row ({d2['h']}px tall, ends at {d2['right']}px, Ask box {d2['ask']}px)")
            if w == 1280:
                o = []
                for i, nm in enumerate(WANT):
                    await pg.evaluate("(i) => document.querySelectorAll('#sitenav .ddb')[i].click()", i); await pg.wait_for_timeout(150)
                    o.append(await pg.evaluate("""(i) => { var dd = document.querySelectorAll('#sitenav .dd')[i], m = dd.querySelector('.ddm'), b = dd.querySelector('.ddb'), r = m.getBoundingClientRect(), br = b.getBoundingClientRect();
                        return {open: getComputedStyle(m).display !== 'none', left: Math.round(r.left), right: Math.round(r.right), under: Math.abs(r.left - br.left) <= 2 && r.top >= br.bottom - 4, in: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, n: m.querySelectorAll('a').length, others: document.querySelectorAll('#sitenav .dd.open').length}; }""", i))
                    if SHOTS and nm == "Picks": await pg.screenshot(path=os.path.join(SHOTS, "menu_folders_desktop.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 460})
                badd = [(WANT[i], x) for i, x in enumerate(o) if not (x["open"] and x["under"] and x["in"] and x["others"] == 1 and x["n"] == len(by[WANT[i]]))]
                check(not badd, f"desktop 1280px: each folder's list opens under its own name, inside the screen, one at a time ({badd[:2]})")
            await c.close()
        await b.close()
    srv.shutdown()
    # ---------------- older pages ----------------
    old = sorted(glob.glob(os.path.join(ROOT, "b", "w*", "index.html")) + glob.glob(os.path.join(ROOT, "receipts", "week*", "index.html")))
    if old:
        stale = []
        for f in old:
            m = re.search(r'<nav class="sitenav".*?</nav>', open(f, encoding="utf-8", errors="ignore").read(), re.S)
            if m and [x[0] for x in folders(m.group(0))] != WANT: stale.append(os.path.relpath(f, ROOT))
        check(not stale, f"the {len(old)} pages built in earlier weeks carry the same folders ({stale[:3]})")
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
