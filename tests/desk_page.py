"""The Game Desk (desk.py, /lab/merged/): one game a page, made of the boards' own card and the Parlay Builder's own lines and legs,
with the site's one betslip. Owner 12/2: "Keep it and make it lighter ... updated to moreso how everything else looks on the site."

What is held here: every game has a page and the slate lists them; each page carries only its own game's legs and shares the big
files with the others; it stays far under the size that froze a phone (the first Desk drew 57,858 elements); the four views show the
right part; a leg added from the board's half or the builder's half lands in the one shared slip, the site's bar and sheet price it,
and a slip that holds another game's leg stays whole; a game that has kicked off is locked and says so; the page fits a phone in
both themes; and the concept stays out of the sitemap, the menus and search engines.
SITE=<built site> OUT=<build out> python3 tests/desk_page.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, glob, gzip, html, http.server, json, os, re, socket, sys, threading, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); OUT = os.environ.get("OUT") or os.path.join(HERE, "out"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
ROOT = os.path.join(SITE, "lab", "merged"); U = "/lab/merged/"
if not os.path.isfile(os.path.join(ROOT, "index.html")): print("FAIL no Game Desk in this build (site/lab/merged/index.html)"); sys.exit(1)
D = json.load(open(os.path.join(OUT, "builder_data.json"), encoding="utf-8")); W = int(D["week"]); KEY = f"bs_slipk_w{W}"
rd = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()
gz = lambda b: len(gzip.compress(b if isinstance(b, bytes) else b.encode("utf-8"), 6))
lkey = lambda l: f'{l["pl"]}|{l["m"]}|{int(float(l.get("ln") or 1) + 0.5)}'
games = {g["gid"]: g for g in D["games"]}; by = {}
for l in D["legs"] + (D.get("nm") or []): by.setdefault(l["g"], []).append(l)   # 12/5: a game's slice carries its price-only legs too
pages = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "index.html")))
slate = rd("index.html"); meta = json.loads(rd("desk.json"))

# ---- what the build wrote
check(set(pages) == set(games) and meta.get("week") == W and all(f'{U}{g}/#v=' in slate for g in games), f"Week {W}: a page for each of the {len(games)} games, and the slate has a way into every one")
check(not os.path.exists(os.path.join(ROOT, "desk.html")) and not os.path.exists(os.path.join(ROOT, "make.py")), "the first Desk's hand-made page and its stitching script are not part of the build")
allp = [slate] + [rd(g, "index.html") for g in pages]
check(all('<meta name="robots" content="noindex">' in h for h in allp), "every Desk page tells search engines to leave it out")
sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "sitemap.xml")) else ""
into = {}
for f in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
    if os.path.commonpath([os.path.abspath(f), os.path.abspath(ROOT)]) == os.path.abspath(ROOT): continue
    hs = re.findall(r'href="(?:https://betsweep\.co)?(/lab/[^"]*)"', open(f, encoding="utf-8", errors="ignore").read())
    if hs: into[os.path.relpath(f, SITE).replace(os.sep, "/")] = hs
home = open(os.path.join(SITE, "index.html"), encoding="utf-8").read(); menu = home[home.find('id="sitenav"'):home.find("</nav>", home.find('id="sitenav"'))]
allp_ = open(os.path.join(SITE, "all", "index.html"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "all", "index.html")) else ""
check("/lab/" not in sm and "/lab/" not in menu and "/lab/" not in allp_, "the concept is in no sitemap, not in the site menu and not in the list of every page")
td = into.get("index.html", []); stray = {f: h[:2] for f, h in into.items() if f != "index.html"}
check(not stray and all(re.fullmatch(re.escape(U) + r"([A-Z]{2,3}-[A-Z]{2,3})/", h) and h.split("/")[3] in pages for h in td), f"the one way in from the rest of the site is the Game Desk link on Today's game cards, each straight to that game's page ({len(td)} links; {stray or td[:1]})")
e404 = open(os.path.join(SITE, "404.html"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "404.html")) else ""
check('location.replace("/lab/merged/")' in e404 and "[?&]g=" in slate[:slate.find('<div class="grid">')] and "location.replace" in slate[:slate.find('<div class="grid">')], "a link to a desk that is not there falls back to the slate (the 404 page), and the slate sends an old ?g= or # link on before it draws")
slices = {}; bad = []; orphan = {}
for g in pages:
    h = rd(g, "index.html"); m = re.search(r'<script src="' + re.escape(U + g) + r'/(data-[0-9a-f]+\.js)"></script>', h)
    body = rd(g, m.group(1)) if m else (re.search(r"<script>(window\.__BS = .*?);</script>", h, re.S) or [None, ""])[1]
    try: S = json.loads(body[body.index("{"):body.rindex("}") + 1])
    except Exception as e: bad.append(f"{g}: its data does not parse ({e})"); continue
    slices[g] = (S, len(body), m is not None)
    if [x["gid"] for x in S["games"]] != [g] or any(l["g"] != g for l in S["legs"]): bad.append(f"{g}: carries another game's data")
    if len(S["legs"]) != len(by.get(g, [])) or [l["i"] for l in S["legs"]] != list(range(len(S["legs"]))): bad.append(f"{g}: {len(S['legs'])} legs numbered {S['legs'][:1] and S['legs'][0]['i']}.., the builder has {len(by.get(g, []))}")
    if S.get("sug"): bad.append(f"{g}: carries the whole slate's best-legs strip")
    names = {l["pl"] for l in S["legs"]}
    if set(S.get("pf") or {}) - names or set(S.get("gl") or {}) - names or set(S.get("def") or {}) - {games[g]["a"], games[g]["b"]}: bad.append(f"{g}: carries flags, logs or defenses that are not this game's")
    have = {lkey(l) for l in S["legs"]}; want = set()
    for k in re.findall(r'class="[^"]*\baddbs\b[^"]*" data-k="([^"]*)"', h): want.update(x for x in html.unescape(k).split("||") if x)
    if want - have: orphan[g] = sorted(want - have)[:2]
big = max(slices, key=lambda g: slices[g][1]); nprop = lambda g: sum(1 for l in slices[g][0]["legs"] if not l.get("gl"))
check(not bad and len(slices) == len(pages), f"each page carries its own game's legs and nothing else, numbered the way the builder reads them ({bad[:2]})")
check(not orphan, f"every Add button on a board card names a leg the page's builder half has ({orphan})")
whole = len(json.dumps(D, separators=(",", ":"))); share = max(slices[g][1] for g in slices) / whole
check(share < 0.30, f"the heaviest game's data is {slices[big][1] // 1024} KB of the week's {whole // 1024} KB ({share:.0%}); the first Desk downloaded the week's file whole on every visit")
sh = lambda h: (sorted(set(re.findall(r'href="' + re.escape(U) + r'(c-[0-9a-f]+\.css)"', h))), sorted(set(re.findall(r'src="' + re.escape(U) + r'(j-[0-9a-f]+\.js)"', h))))
sets = {g: sh(rd(g, "index.html")) for g in pages}; one = sets[big]
inl = max((len(m) for g in pages for m in re.findall(r"<script>(.*?)</script>", rd(g, "index.html"), re.S) if not m.lstrip().startswith("window.__")), default=0)
check(all(v == one for v in sets.values()) and len(one[0]) == 1 and len(one[1]) >= 3 and all(os.path.isfile(os.path.join(ROOT, f)) for f in one[0] + one[1]) and inl < 5000,
      f"the builder's stylesheet and scripts are one shared copy beside the pages ({len(one[0])} stylesheet, {len(one[1])} scripts), not a copy in each of the {len(pages)} pages (largest script left in a page: {inl} bytes)")
first = gz(rd(big, "index.html")) + (gz(rd(big, re.search(r"data-[0-9a-f]+\.js", rd(big, "index.html")).group(0))) if slices[big][2] else 0) + sum(gz(rd(f)) for f in one[0] + one[1])
check(first < 330 * 1024, f"a first visit to the heaviest desk ({big}) downloads {first // 1024} KB compressed for the page, its legs and the shared files (the site's own stylesheet and script not counted)")
app = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(SITE, "s", "app-*.js")))
check('"/lab/"' in app and ".slipwrap:not([data-desk])" in app and all('<aside class="slipwrap" data-desk>' in rd(g, "index.html") for g in pages), "the site's betslip bar counts a Desk page as one of its own: the builder's slip panel in the page is marked as not the page's slip")

# ---- in a browser
SPY = "(() => { window.__cls = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true}); } catch (e) {} })();"
STATE = """() => { const c = document.querySelector('section.card.gdsk'), k = document.getElementById('gdskb'), vis = e => !!(e && e.getClientRects().length), q = (s, r) => [...(r || document).querySelectorAll(s)];
  const kid = s => vis(c.querySelector(':scope > ' + s));
  return {view: c.getAttribute('data-dv'), pressed: q('.vbtn[data-dv]', c).filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.getAttribute('data-dv')), hash: location.hash,
    conf: kid('.conf'), sweep: kid('.sweepsays'), best: kid('.bestslip'), scripts: kid('.scripts'), cols: kid('.cols'), more: kid('.gdskmore'), box: vis(k), tiles: q('#gdskb .glgrid .glb').filter(vis).length, players: q('#gdskb li.pc').filter(vis).length,
    els: document.getElementsByTagName('*').length, over: document.documentElement.scrollWidth - innerWidth, started: c.classList.contains('started'), pill: (c.querySelector('.hd .gstat') || {}).textContent || '',
    off: vis(document.getElementById('gdskoff')), np: vis(document.querySelector('.gdsknote.gdskp')), slipPanel: vis(document.querySelector('.slipwrap')), pageSlip: !!document.getElementById('bslip'), strips: ['mkf', 'mkdock', 'bq'].filter(i => vis(document.getElementById(i))),
    btnH: Math.min(...q('.vbtn[data-dv]', c).map(b => Math.round(b.getBoundingClientRect().height))), small: Math.min(...q('.gdsknote, .gdskfoot button, .gdsktag, .vbtn[data-dv]').filter(vis).map(e => parseFloat(getComputedStyle(e).fontSize) * (parseFloat(getComputedStyle(document.querySelector('.grid')).zoom) || 1))),
    cls: +(window.__cls || 0).toFixed(4)}; }"""
SLIP = "() => { try { return JSON.parse(localStorage.getItem('%s') || '[]'); } catch (e) { return null; } }" % KEY
BAR = "() => { const m = document.getElementById('bsdbar'); return m && m.classList.contains('on') ? m.innerText.replace(/\\s+/g, ' ') : ''; }"

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def open_(path, theme="dark", w=390, shift=0, keep=None):
            ctx = keep or await b.new_context(viewport={"width": w, "height": 844}, is_mobile=True, has_touch=True)
            if not keep: await ctx.add_init_script(f"try{{if(!sessionStorage.getItem('_t')){{sessionStorage.setItem('_t','1');localStorage.setItem('bs_theme','{theme}')}}}}catch(e){{}}" + SPY + (f";(function(){{var n=Date.now.bind(Date),s={int(shift)};Date.now=function(){{return n()+s}}}})()" if shift else ""))
            pg = await ctx.new_page(); pg.errs = []; pg.miss = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200]))
            pg.on("response", lambda r: pg.miss.append(f"{r.status} {r.url[len(B):][:80]}") if r.url.startswith(B) and r.status >= 400 and "/data/price-moves.json" not in r.url else None)
            await pg.route(lambda u: not u.startswith(B), lambda r: r.abort()); await pg.goto(B + path, wait_until="load"); await pg.wait_for_timeout(900); return ctx, pg
        view = lambda pg, v: pg.evaluate("(v) => document.querySelector('.card.gdsk .vbtn[data-dv=\"' + v + '\"]').click()", v)
        # 1. every page opens clean; sizes
        ctx, pg = await open_(U); n = await pg.evaluate("({els: document.getElementsByTagName('*').length, cards: document.querySelectorAll('section.card.gdski').length, compact: document.body.classList.contains('compact'), over: document.documentElement.scrollWidth - innerWidth})")
        check(not pg.errs and not pg.miss and n["cards"] == len(pages) and n["compact"] and n["els"] < 2500 and n["over"] <= 0, f"the slate opens clean on a phone: {n['cards']} scorecards, {n['els']} elements ({pg.errs[:1]} {pg.miss[:1]})")
        href = await pg.evaluate("(() => { const a = document.querySelector('section.card.gdski .vbtns a.vbtn:last-child'); return a.getAttribute('href'); })()")
        await pg.evaluate("document.querySelector('section.card.gdski > .hd .score').click()"); await pg.wait_for_timeout(900)
        first_gid = sorted(games.values(), key=lambda g: g.get("ko") or 0)[0]["gid"]
        check(href.endswith("#v=legs") and (await pg.evaluate("location.pathname")) == f"{U}{first_gid}/", f"a scorecard's four buttons go straight to that view of its desk, and a tap on its header opens the desk ({href})")
        await ctx.close()
        ctx, pg = await open_(U + "#" + big); p0 = await pg.evaluate("location.pathname"); await ctx.close()
        ctx, pg = await open_(U + "?g=" + big); p1 = await pg.evaluate("location.pathname"); await ctx.close()
        ctx, pg = await open_(U + "?g=ZZ-QQ"); p2 = await pg.evaluate("location.pathname"); await ctx.close()
        check(p0 == f"{U}{big}/" and p1 == f"{U}{big}/" and p2 == U, f"a link made for the first Desk ({U}#{big}, or Today's old {U}?g={big}) lands on that game's page; a game that is not on the slate stays on the slate ({p0} {p1} {p2})")
        worst = [0, 0, ""]; errs = []
        for g in pages:
            ctx, pg = await open_(f"{U}{g}/"); s0 = await pg.evaluate(STATE); await view(pg, "lines"); await view(pg, "legs"); await pg.wait_for_timeout(350); s1 = await pg.evaluate(STATE)
            if pg.errs or pg.miss: errs.append((g, pg.errs[:1], pg.miss[:1]))
            if s1["els"] > worst[1]: worst = [s0["els"], s1["els"], g]
            if s0["slipPanel"] or s0["pageSlip"] or s0["strips"] or s1["over"] > 0: errs.append((g, "slip panel / strips / overflow", s0["slipPanel"], s0["pageSlip"], s0["strips"], s1["over"]))
            if nprop(g) and not s1["players"]: errs.append((g, "no player cards drawn"))
            if not nprop(g) and not s1["np"]: errs.append((g, "no word that props are not posted"))
            await ctx.close()
        check(not errs, f"all {len(pages)} game pages open without a script error or a missing file; the builder's own slip panel, its market row and its best-legs strip are not shown ({errs[:2]})")
        check(worst[1] < 9000 and worst[0] < 6000, f"the heaviest page ({worst[2]}) is {worst[0]} elements when it opens and {worst[1]} with its lines and legs drawn - the gate's ceiling is 40,000 and the first Desk drew 57,858")
        # 2. the four views, both themes
        for theme in ("dark", "light"):
            ctx, pg = await open_(f"{U}{big}/", theme); s = await pg.evaluate(STATE)
            check(s["view"] is None and s["conf"] and s["sweep"] and s["best"] and s["more"] and not s["scripts"] and not s["cols"] and not s["box"] and s["cls"] < 0.05, f"[{theme}] it opens on the read: confidence, Sweep says and the best parlay, the other parts put away; nothing shifts as it loads (layout shift {s['cls']})")
            got = {}
            for v in ("script", "proj", "lines", "legs"): await view(pg, v); await pg.wait_for_timeout(250); got[v] = await pg.evaluate(STATE)
            a, p, l, g2 = got["script"], got["proj"], got["lines"], got["legs"]
            check(a["scripts"] and not a["best"] and not a["cols"] and not a["box"] and p["cols"] and not p["scripts"] and not p["sweep"] and not p["box"], f"[{theme}] Game script shows the script bar and its plays; Projections shows the two teams' players")
            check(l["box"] and l["tiles"] == 6 and not l["players"] and not l["conf"] and not l["cols"] and g2["box"] and g2["players"] >= 2 and not g2["tiles"], f"[{theme}] Game lines shows the builder's six prices; Player legs shows its player cards ({g2['players']})")
            check(all(got[v]["pressed"] == [v] and got[v]["hash"] == "#v=" + v for v in got), f"[{theme}] the pressed button and the address follow the view")
            await view(pg, "legs"); s = await pg.evaluate(STATE); check(s["view"] is None and s["pressed"] == [] and s["best"] and s["hash"] == "", f"[{theme}] a second tap on the open view goes back to the read")
            await ctx.close()
        # 3. the board's own handlers still work on the card
        ctx, pg = await open_(f"{U}{big}/#v=script")
        r = await pg.evaluate("""() => { const c = document.querySelector('section.card.gdsk'), seg = [...c.querySelectorAll('.scripts i[data-sc]')].find(i => !i.classList.contains('on')); if (!seg) return null; seg.click();
          const k = seg.getAttribute('data-sc'); return {on: seg.classList.contains('on'), shown: [...c.querySelectorAll('.splays[data-sc]')].filter(e => !e.hidden).map(e => e.getAttribute('data-sc')), k}; }""")
        check(r is None or (r["on"] and r["shown"] == [r["k"]]), f"a tap on a slice of the script bar swaps in that ending's plays (the boards' own handler) ({r})")
        await view(pg, "proj"); r = await pg.evaluate("""() => { const row = [...document.querySelectorAll('section.card.gdsk .cols .pl')].find(li => li.getClientRects().length && li.querySelector('.pdetail')); if (!row) return null; row.querySelector('.prow').click(); return !row.querySelector('.pdetail').hidden; }""")
        check(r is None or r is True, "a tap on a player's row in Projections opens his numbers")
        r = await pg.evaluate("""() => { const a = [...document.querySelectorAll('section.card.gdsk .cols .pl a.pall')].find(a => a.getClientRects().length); if (!a) return null; const nm = decodeURIComponent((a.getAttribute('href').match(/[?&]p=([^&#]+)/) || [])[1] || '');
          const has = (window.__BS.legs || []).some(l => l.pl === nm && !l.gl); a.click(); return new Promise(res => setTimeout(() => res({nm, has, view: document.querySelector('section.card.gdsk').getAttribute('data-dv'), open: [...document.querySelectorAll('#gdskb li.pc.open')].map(x => x.getAttribute('data-pk').split('|')[0]), path: location.pathname}), 700)); }""")
        check(r is None or not r["has"] or (r["view"] == "legs" and r["nm"] in r["open"] and r["path"] == f"{U}{big}/"), f"'All his legs' under a projection opens his card in Player legs on this page ({r and r['nm']})")
        await ctx.close()
        # 4. one slip: the board's half, the builder's half, the site's bar and sheet
        ctx, pg = await open_(f"{U}{big}/")
        bp = await pg.evaluate("(() => { const b = document.querySelector('section.card.gdsk > .bestslip .fdgo'); if (!b) return null; b.click(); return b.getAttribute('data-k').split('||'); })()")
        if bp is None: check(True, "(this game's card has no best parlay to add from)")
        else:
            await pg.wait_for_timeout(1500); sl = await pg.evaluate(SLIP); bar = await pg.evaluate(BAR); lab = await pg.evaluate("document.querySelector('section.card.gdsk > .bestslip .fdgo').textContent")
            check(sorted(sl) == sorted(bp) and bar.startswith(f"{len(bp)} leg") and "Open betslip" in bar and "In slip" in lab, f"the best parlay's Add puts its {len(bp)} legs in the shared slip, the button says so and the site's betslip bar comes up with the price ({bar})")
        await view(pg, "legs"); await pg.wait_for_timeout(300)
        add = await pg.evaluate("""() => { const li = document.querySelector('#gdskb li.pc'); if (!li) return null; li.querySelector('.pcall').click(); const o = document.querySelector('#gdskb li.pc.open'), btn = o && [...o.querySelectorAll('.pb button.add')].find(b => !b.disabled && b.textContent.trim() === '+ Add');
          if (!btn) return null; const box = btn.closest('.pb'); btn.click(); return {pl: box.getAttribute('data-pl'), i: +box.getAttribute('data-i')}; }""")
        n0 = len(bp or [])
        if add:
            await pg.wait_for_timeout(1200); sl = await pg.evaluate(SLIP); bar = await pg.evaluate(BAR); lab = await pg.evaluate("(() => { const b = [...document.querySelectorAll('#gdskb li.pc.open .pb button')].find(b => /In slip/.test(b.textContent)); return b ? b.textContent : ''; })()")
            check(len(sl) == n0 + 1 and any(k.startswith(add["pl"] + "|") for k in sl) and bar.startswith(f"{n0 + 1} leg") and "In slip" in lab, f"a leg added on a builder card joins the same slip and the bar follows without a reload ({bar})")
            await pg.evaluate("document.querySelector('#bsdbar button').click()"); await pg.wait_for_timeout(1500)
            sheet = await pg.evaluate("(() => { const d = document.querySelector('.bsdr'); return d ? {legs: d.querySelectorAll('.bsdr2 li.l2').length, text: d.innerText.replace(/\\s+/g, ' ').slice(0, 400), price: /FanDuel price/.test(d.innerText)} : null; })()")
            check(sheet and sheet["legs"] == n0 + 1 and sheet["price"] and add["pl"] in sheet["text"], f"the bar opens the site's betslip sheet with every leg and a price ({sheet and sheet['legs']} legs)")
            await pg.evaluate("(() => { const li = [...document.querySelectorAll('.bsdr2 li.l2')].find(li => /%s/.test(li.innerText)); li.querySelector('button.x').click(); })()" % re.escape(add["pl"]).replace("'", ".")); await pg.wait_for_timeout(700)
            await pg.evaluate("document.querySelector('.bsdrx').click()"); await pg.wait_for_timeout(400)
            sl = await pg.evaluate(SLIP); back = await pg.evaluate("[...document.querySelectorAll('#gdskb li.pc.open .pb button')].filter(b => /In slip/.test(b.textContent)).length")
            check(len(sl) == n0 and not any(k.startswith(add["pl"] + "|") for k in sl) and back == 0, "a leg taken out in the sheet is out of the slip and the builder card's button is back to + Add")
        else: check(True, "(no player legs posted on this game yet: the builder half of the slip test waits for them)")
        # another game's leg, then back: the slip is whole on both pages and the sheet prices both
        other = next((g for g in pages if g != big), None)
        if other:
            chip = await pg.evaluate("(g) => document.querySelector('nav.nav a[data-dg=\"/lab/merged/' + g + '/\"]').getAttribute('href')", other); await ctx.close()
            ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); seed = json.dumps(bp or [])
            await ctx2.add_init_script(f"try{{if(!sessionStorage.getItem('_s')){{sessionStorage.setItem('_s','1');localStorage.setItem('{KEY}', {json.dumps(seed)})}}}}catch(e){{}}")
            _, pg = await open_(chip, keep=ctx2); s = await pg.evaluate(STATE); await pg.evaluate("document.querySelector('#gdskb .glgrid .glb').click()"); await pg.wait_for_timeout(1300)
            sl = await pg.evaluate(SLIP); bar = await pg.evaluate(BAR)
            check(chip == f"{U}{other}/#v=legs" and s["view"] == "legs" and len(sl) == n0 + 1 and all(k in sl for k in (bp or [])) and bar.startswith(f"{n0 + 1} leg"), f"a game's chip opens its desk on the same view, and a line added there joins the legs from the first game: nothing is dropped ({bar})")
            await pg.evaluate("document.querySelector('#bsdbar button').click()"); await pg.wait_for_timeout(1500)
            sheet = await pg.evaluate("(() => { const d = document.querySelector('.bsdr'); return d ? {legs: d.querySelectorAll('.bsdr2 li.l2').length, off: d.querySelectorAll('.bsdr2 li.l2.off').length, priced: /FanDuel price\\s*[≈+−-]/.test(d.innerText.replace(/\\n/g, ' '))} : null; })()")
            check(sheet and sheet["legs"] == n0 + 1 and not sheet["off"] and sheet["priced"], f"the sheet on the second game's page prices the whole slip, both games' legs ({sheet})")
            await ctx2.close()
        else: await ctx.close()
        # 5. a phone of any width
        fits = []
        for w in (320, 360, 390, 430):
            ctx, pg = await open_(f"{U}{big}/", w=w)
            for v in ("", "script", "proj", "lines", "legs"):
                if v: await view(pg, v); await pg.wait_for_timeout(200)
                s = await pg.evaluate(STATE)
                if s["over"] > 0 or s["btnH"] < 36 or s["small"] < 11.5: fits.append((w, v or "read", s["over"], s["btnH"], round(s["small"], 1)))
                if v: await view(pg, v)
            await ctx.close()
        check(not fits, f"at 320, 360, 390 and 430 px every view fits the screen, the view buttons are at least 36px tall and the page's own text at least 11.5px ({fits[:3]})")
        # 6. kickoff and final
        ko = games[big].get("ko") or 0
        if ko:
            now = time.time() * 1000
            ctx, pg = await open_(f"{U}{big}/#v=legs", shift=ko - now + 10 * 60000); s = await pg.evaluate(STATE)
            locked = await pg.evaluate("[...document.querySelectorAll('section.card.gdsk .addbs')].every(b => b.disabled)"); txt = await pg.evaluate("document.getElementById('gdskb').innerText.replace(/\\s+/g, ' ').trim()")
            check(not pg.errs and s["started"] and s["off"] and s["pill"] == "Live" and not s["players"] and locked and txt.startswith("This game has kicked off") and len(txt) < 140, f"ten minutes after kickoff the card wears Live, its Add buttons are locked, and the bet views carry one line and the way to Live ({txt[:60]})")
            await pg.evaluate("document.querySelector('section.card.gdsk > .bestslip .fdgo') && document.querySelector('section.card.gdsk > .bestslip .fdgo').click()"); await pg.wait_for_timeout(300)
            check((await pg.evaluate(SLIP)) == [], "a locked Add button adds nothing"); await ctx.close()
            ctx, pg = await open_(f"{U}{big}/", shift=ko - now + 6 * 3600000); s = await pg.evaluate(STATE)
            check(not pg.errs and s["started"] and s["pill"] == "Final", f"six hours after kickoff the card wears Final ({s['pill']})"); await ctx.close()
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
