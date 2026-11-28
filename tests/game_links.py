"""Trends and Preview, one tap from every game (owner 11/28 9:13 AM: "Trend check is awesome. We need to make it more plain and obvious
to get to like how Fanduel does it. Maybe on the boards and the builder we have a trends button that just takes it to that games
trends." 9:15 AM: "Also get to game previews on boards and builder quicker." And of Today: "Lines to check and under of the day can be
a lot lower").

What is held here, on the built pages themselves:
  Boards    every board's button row carries Trends (when the game has streak legs on the Trend check page) and Preview (when the game
            has a preview page) beside Game Script and Projections, each with the right address; the row stays one line, nothing
            clipped, at 360, 390 and 428px; Trends leaves a board at kickoff; the chip row leads with a Trends chip.
  Builder   the same two links beside Game lines and Player legs on every game that can still be bet, none on a game that has kicked
            off; one line at the same three widths; on a desktop the links show without the two phone buttons.
  Arriving  a tap on a board's Trends lands on that game's streak legs: its chip on and in view, only its cards, a group that has some
            open (whatever tab was open earlier in the visit), and the page opened on the legs - tabs under the header, the first card
            on the first screen. (The page is one list since 11/28: arriving for a game shows all of that game's legs, best first.) A game that has kicked off gives way to every
            game with a line that says so; a game the page has never heard of is no filter at all.
  Preview   a tap on a board's Preview opens that game's preview page.
  Today     the Trend check door sits above the day's games; Lines to check and the Under of the day sit under the track record; a
            game card's Trend check link lands the same way.

Everything expected is read from the build: which games have streak legs from the Trend check page's own chips and cards, which have a
preview from the previews' folders, kickoffs from the boards. Pages are opened as a phone with the outside world cut off.
  python3 tests/game_links.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8916; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
def read(*p):
    f = os.path.join(ROOT, *p); return open(f, encoding="utf-8").read() if os.path.exists(f) else ""
TR = read("trends", "index.html"); BD = read("boards", "index.html")
m = re.search(r'id="trg"[^>]*>(.*?)</div>', TR, re.S)
TRG = re.findall(r'data-g="([A-Z]{2,3}-[A-Z]{2,3})"', m.group(1)) if m else []                       # games with a chip on the Trend check page
NTR = {g: len(re.findall(r'<article class="(?:trw )?play trc"[^>]*data-gid="' + g + '"', TR)) for g in TRG}   # their cards, as built
PV = {d for d in (os.listdir(os.path.join(ROOT, "dossier")) if os.path.isdir(os.path.join(ROOT, "dossier")) else []) if os.path.exists(os.path.join(ROOT, "dossier", d, "index.html"))}
KO = {g: int(k) for g, k in re.findall(r'<section class="card[^"]*" id="([A-Z]{2,3}-[A-Z]{2,3})" data-ko="(\d+)"', BD)}
ROW = """(sel) => Array.from(document.querySelectorAll(sel)).map(function(c){ var v = c.querySelector(':scope > .vbtns, :scope > .gsw'); if(!v) return {id: c.id, none: 1};
  var vis = function(e){ return e.getClientRects().length > 0; }, kids = Array.from(v.children).filter(vis), tops = {};
  kids.forEach(function(k){ tops[Math.round(k.getBoundingClientRect().top)] = 1; });
  return {id: c.id.replace(/^g-/, ''), on: vis(v), off: c.classList.contains('started') || c.classList.contains('off') || c.classList.contains('done'), over: v.scrollWidth - v.clientWidth, lines: Object.keys(tops).length, h: Math.round(v.getBoundingClientRect().height),
    b: kids.map(function(k){ var r = k.getBoundingClientRect(); return {t: k.textContent.replace(/[\\u25be\\u25b4]/g, '').trim(), tag: k.tagName, href: k.getAttribute('href'), w: Math.round(r.width), h: Math.round(r.height), clip: k.scrollWidth - k.clientWidth, in: r.left >= -0.5 && r.right <= innerWidth + 0.5, fs: parseFloat(getComputedStyle(k).fontSize)}; })}; })"""
CHIP = """() => { var n = document.querySelector('nav.nav'), a = n ? n.querySelector('a.trl') : null; if(!a) return null; var r = a.getBoundingClientRect(), kids = Array.from(n.children);
  return {href: a.getAttribute('href'), txt: a.textContent.trim(), pos: kids.indexOf(a), first: kids[0] ? kids[0].className : '', in: r.left >= 0 && r.right <= innerWidth + 0.5 && r.width > 0, h: Math.round(r.height)}; }"""
LAND = """() => { var fg = document.getElementById('trg'), on = fg ? fg.querySelector('button.on') : null, fr = fg ? fg.getBoundingClientRect() : null, r = on ? on.getBoundingClientRect() : null, host = document.getElementById('wktabs');
  var vis = function(e){ return e.getClientRects().length > 0; }, shown = [Array.from(document.querySelectorAll('#trlist > .play')).filter(vis)];   /* one list since 11/28 */
  var nav = document.querySelector('.sitenav'), nb = nav ? nav.getBoundingClientRect().bottom : 0, hr = host ? host.getBoundingClientRect() : null, an = host ? host.previousElementSibling : null, first = shown[0] && shown[0][0], fs = document.getElementById('trs');
  return {on: on ? (on.getAttribute('data-g') || '') : null, chipIn: !!(r && fr && r.left >= fr.left - 1 && r.right <= fr.right + 1), groups: shown.length, gids: (shown[0] || []).map(function(c){ return c.getAttribute('data-gid'); }),
          tabsTop: hr ? Math.round(hr.top) : null, tabsBottom: hr ? Math.round(hr.bottom) : null, navBottom: Math.round(nb), anchorTop: an ? Math.round(an.getBoundingClientRect().top) : null, pin: host ? Math.round(parseFloat(getComputedStyle(host).top) || 0) : null, statsTop: fs ? Math.round(fs.getBoundingClientRect().top) : null,
          chipsTop: fr ? Math.round(fr.top) : null, cardTop: first ? Math.round(first.getBoundingClientRect().top) : null, vh: innerHeight,
          note: (document.getElementById('trgone') || {}).textContent || '', y: Math.round(scrollY), path: location.pathname + location.search + location.hash}; }"""

async def main():
    if not TR or not BD:
        check(True, "no Trend check page or no boards in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    m2 = re.search(r'id="trends"[^>]*data-built="(\d+)"', TR); built = int(m2.group(1)) if m2 else int(os.path.getmtime(os.path.join(ROOT, "trends", "index.html")) * 1000)
    ahead = sorted(k for k in KO.values() if k > built + 3600e3)
    if not ahead or not TRG:
        check(True, f"nothing left to bet on this build ({len(ahead)} games ahead, {len(TRG)} with streak legs): nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = int(max(built + 1000, ahead[0] - 36 * 3600e3))
    live = [g for g in KO if KO[g] > T0 + 3600e3]; want_tr = [g for g in live if NTR.get(g)]; G1 = max(want_tr, key=lambda g: (NTR[g], -KO[g])) if want_tr else None   # arriving is tried on the game with the most streak legs
    print(f"   {len(KO)} boards, {len(live)} still to be played at the test's clock, {len(want_tr)} of them with streak legs ({sum(NTR[g] for g in want_tr)} cards), {len(PV)} previews; arriving is tried on {G1}")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def ctx_(w, theme="light", t=T0, h=844, mobile=True):
            c = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}};(function(){{var R=Date.now,S=R();Date.now=function(){{return {int(t)}+(R()-S)}};}})();")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate); return c
        async def open_(c, path, wait=1800):
            pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="load"); await pg.wait_for_timeout(wait); return pg, errs
        def want(gid, lab2):
            return lab2 + (["Trends"] if gid in want_tr else []) + (["Preview"] if gid in PV else [])
        def hrefs_ok(r):
            return all((x["t"] != "Trends" or x["href"] == f"/trends/?g={r['id']}") and (x["t"] != "Preview" or x["href"] == f"/dossier/{r['id']}/") and (x["tag"] == "A") == (x["t"] in ("Trends", "Preview")) for x in r["b"])
        # ---------------- the boards and the builder, at three phone widths ----------------
        for w in (360, 390, 428):
            for theme in (("light", "dark") if w == 428 else ("light",)):
                c = await ctx_(w, theme)
                pg, errs = await open_(c, "/boards/")
                rows = [r for r in await pg.evaluate(ROW, ".card[data-ko]") if not r.get("none")]; act = [r for r in rows if r["id"] in live]
                bad = [(r["id"], [x["t"] for x in r["b"]]) for r in act if [x["t"] for x in r["b"]] != want(r["id"], ["Game Script", "Projections"]) or not hrefs_ok(r)]
                check(len(act) == len(live) and not bad and not errs, f"boards, {w}px {theme}: each of the {len(act)} boards still to be played carries Game Script, Projections{', Trends where the game has streak legs (' + str(len(want_tr)) + ')' if want_tr else ''} and Preview, with the game's own addresses ({bad[:2]}; {errs[:1]})")
                # measured where laid out: a board out of sight is not (content-visibility), so each is brought on screen first
                fit = []
                for r in act[:6]:
                    await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", r["id"]); await pg.wait_for_timeout(80)
                    q = [x for x in await pg.evaluate(ROW, ".card[data-ko]") if x.get("id") == r["id"]][0]; fit.append(q)
                worst = [(q["id"], q["over"], q["lines"], [(x["t"], x["w"], x["clip"]) for x in q["b"] if x["clip"] > 0 or not x["in"] or x["h"] < 38 or x["w"] < 44]) for q in fit if q["over"] > 0 or q["lines"] != 1 or any(x["clip"] > 0 or not x["in"] or x["h"] < 38 or x["w"] < 44 for x in q["b"])]
                check(fit and not worst, f"boards, {w}px {theme}: the row is one line, nothing clipped or off the screen, every button at least 44 by 38 (row {fit[0]['h']}px, type {fit[0]['b'][0]['fs']}px, widths {[x['w'] for x in fit[0]['b']]}; {worst[:2]})")
                chip = await pg.evaluate(CHIP)
                check(bool(chip) and chip["href"] == "/trends/" and chip["txt"] == "Trends" and chip["pos"] == 1 and "tool" in chip["first"] and chip["in"], f"boards, {w}px {theme}: the chip row leads with the Parlay Builder and then Trends, on screen without a swipe ({chip})")
                if SHOTS and w in (390, 428):
                    await pg.evaluate("(id) => { document.getElementById(id).scrollIntoView({block: 'start'}); window.scrollBy(0, -120); }", (G1 or act[0]["id"])); await pg.wait_for_timeout(300)
                    await pg.screenshot(path=os.path.join(SHOTS, f"game_links_boards_{w}_{theme}.png"))
                await pg.close()
                pg, errs = await open_(c, "/build/", 2200)
                rows = [r for r in await pg.evaluate(ROW, "#games .gcard") if not r.get("none")]; act = [r for r in rows if r["id"] in live and not r["off"]]
                def bwant(r): return [x["t"] for x in r["b"] if x["tag"] == "BUTTON"] + (["Trends"] if r["id"] in want_tr else []) + (["Preview"] if r["id"] in PV else [])
                bad = [(r["id"], [x["t"] for x in r["b"]]) for r in act if [x["t"] for x in r["b"]] != bwant(r) or not hrefs_ok(r) or not any(x["tag"] == "BUTTON" for x in r["b"])]
                check(len(act) >= 1 and not bad and not errs, f"builder, {w}px {theme}: each of the {len(act)} games still to be played carries its openers, then Trends where it has streak legs and Preview ({bad[:2]}; {errs[:1]})")
                fit = []
                for r in act[:6]:
                    await pg.evaluate("(id) => document.getElementById('g-' + id).scrollIntoView({block: 'center'})", r["id"]); await pg.wait_for_timeout(80)
                    fit.append([x for x in await pg.evaluate(ROW, "#games .gcard") if x.get("id") == r["id"]][0])
                worst = [(q["id"], q["over"], q["lines"], [(x["t"], x["w"], x["clip"]) for x in q["b"] if x["clip"] > 0 or not x["in"] or x["h"] < 40 or x["w"] < 44]) for q in fit if q["over"] > 0 or q["lines"] != 1 or any(x["clip"] > 0 or not x["in"] or x["h"] < 40 or x["w"] < 44 for x in q["b"])]
                check(fit and not worst, f"builder, {w}px {theme}: the row is one line, nothing clipped or off the screen, every button at least 44 by 40 (row {fit[0]['h']}px, type {fit[0]['b'][0]['fs']}px, widths {[x['w'] for x in fit[0]['b']]}; {worst[:2]})")
                chip = await pg.evaluate(CHIP)
                check(bool(chip) and chip["href"] == "/trends/" and chip["pos"] == 1 and "tool" in chip["first"] and chip["in"], f"builder, {w}px {theme}: the chip row leads with the Matchup Boards and then Trends ({chip})")
                if SHOTS and w in (390, 428):
                    await pg.evaluate("(id) => { document.getElementById('g-' + id).scrollIntoView({block: 'start'}); window.scrollBy(0, -120); }", (G1 or act[0]["id"])); await pg.wait_for_timeout(300)
                    await pg.screenshot(path=os.path.join(SHOTS, f"game_links_builder_{w}_{theme}.png"))
                await c.close()
        # ---------------- a small phone: two rows of two rather than a squeeze ----------------
        c = await ctx_(320); pg, errs = await open_(c, "/boards/")
        four = [r for r in await pg.evaluate(ROW, ".card[data-ko]") if not r.get("none") and r["id"] in live and len(r["b"]) == 4][:1]
        if four:
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", four[0]["id"]); await pg.wait_for_timeout(100)
            q = [x for x in await pg.evaluate(ROW, ".card[data-ko]") if x.get("id") == four[0]["id"]][0]
            check(q["over"] <= 0 and q["lines"] == 2 and all(x["clip"] <= 0 and x["in"] for x in q["b"]), f"boards, 320px: four buttons are two rows of two, nothing clipped ({q['lines']} lines, over {q['over']}, widths {[x['w'] for x in q['b']]})")
        await c.close()
        # ---------------- a desktop builder: the links without the two phone buttons ----------------
        c = await ctx_(1280, h=900, mobile=False); pg, errs = await open_(c, "/build/", 2200)
        rows = [r for r in await pg.evaluate(ROW, "#games .gcard") if not r.get("none") and r["id"] in live and not r["off"]]
        bad = [(r["id"], r["on"], [x["t"] for x in r["b"]]) for r in rows if (r["id"] in want_tr or r["id"] in PV) and (not r["on"] or [x["t"] for x in r["b"]] != (["Trends"] if r["id"] in want_tr else []) + (["Preview"] if r["id"] in PV else []))]
        check(rows and not bad and not errs, f"builder, desktop: a game's row shows its links alone - the header and the open price grid do the phone buttons' work ({len(rows)} games; {bad[:2]}; {errs[:1]})")
        await c.close()
        # ---------------- kickoff: Trends leaves the board, the builder's game loses both ----------------
        if G1:
            first = min(want_tr, key=lambda g: KO[g])
            c = await ctx_(390, t=KO[first] + 60e3); pg, errs = await open_(c, "/boards/")
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", first); await pg.wait_for_timeout(150)
            r = [x for x in await pg.evaluate(ROW, ".card[data-ko]") if x.get("id") == first][0]
            check([x["t"] for x in r["b"]] == ["Game Script", "Projections"] + (["Preview"] if first in PV else []) and r["over"] <= 0, f"a minute after {first} kicks off its board has no Trends button (its streak legs have left the page); the rest stay ({[x['t'] for x in r['b']]})")
            await pg.close(); pg, errs = await open_(c, "/build/", 2200)
            r = [x for x in await pg.evaluate(ROW, "#games .gcard") if x.get("id") == first]
            check(not r or r[0].get("none") or not any(x["tag"] == "A" for x in r[0]["b"]), f"   and in the builder its card has no links left ({[x['t'] for x in r[0]['b']] if r and not r[0].get('none') else 'no row'})")
            await c.close()
        # ---------------- arriving ----------------
        if G1:
            c = await ctx_(390); pg, errs = await open_(c, "/boards/")
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", G1); await pg.wait_for_timeout(150)
            # (since the same afternoon a tap opens the address in a sheet over the board - tests/game_peek.py; here the address itself is opened)
            href = await pg.evaluate("(id) => document.querySelector('#' + id + ' > .vbtns a.vtr').getAttribute('href')", G1)
            await pg.goto(f"http://127.0.0.1:{PORT}{href}", wait_until="load"); await pg.wait_for_timeout(1900)
            s = await pg.evaluate(LAND)
            check(s["path"] == f"/trends/?g={G1}" and s["on"] == G1 and s["chipIn"] and s["groups"] == 1 and s["gids"] and set(s["gids"]) == {G1} and not s["note"] and not errs,
                  f"the address behind {G1}'s Trends button lands on its streak legs: its chip on and in view, {len(s['gids'])} cards showing, all its own ({s['path']}; on {s['on']!r}; {errs[:1]})")
            # the tab row sits exactly where it pins (its place-holder is at the pinning line: nothing of the list has gone under the row), the two
            # rows of chips come next, and the first card starts on the first screen
            check(s["y"] > 0 and s["anchorTop"] is not None and abs(s["anchorTop"] - s["pin"]) <= 2 and s["tabsTop"] >= s["navBottom"] - 2 and s["statsTop"] >= s["tabsBottom"] - 2 and s["chipsTop"] > s["statsTop"] and s["cardTop"] is not None and s["cardTop"] < s["vh"] * 0.6,
                  f"   and the page opens on the legs: tabs under the header ({s['tabsTop']}px), the stat and game chips under them ({s['statsTop']}px, {s['chipsTop']}px), the first card at {s['cardTop']}px of a {s['vh']}px screen")
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, "game_links_arrive.png"))
            # a tab chosen earlier in the visit that has none of this game's legs does not win
            empty = await pg.evaluate("(g) => ['ok', 'mid', 'no'].filter(function(id){ return !Array.from(document.querySelectorAll('#trlist > .play[data-grp=\"' + id + '\"]')).some(function(c){ return c.getAttribute('data-gid') === g && !c.classList.contains('started'); }); })[0] || null", G1)
            if empty:
                await pg.evaluate("(t) => sessionStorage.setItem('bs_tab_trends', t)", empty); await pg.goto(f"http://127.0.0.1:{PORT}/trends/?g={G1}", wait_until="load"); await pg.wait_for_timeout(1900); s = await pg.evaluate(LAND)
                check(s["on"] == G1 and s["gids"] and set(s["gids"]) == {G1}, f"   and when the tab open earlier in the visit ({empty}) has none of its legs, the whole list for the game opens instead ({len(s['gids'])} cards)")
            await pg.goto(f"http://127.0.0.1:{PORT}/trends/?g=ZZZ-YYY", wait_until="load"); await pg.wait_for_timeout(1500); s = await pg.evaluate(LAND)
            check(s["on"] == "" and s["gids"] and not s["note"] and not errs, f"a link to a game the page has never heard of is no filter: every game shows ({len(set(s['gids']))} games in the open group; {errs[:1]})")
            await c.close()
            # the first game to kick off: a minute later its link gives way to the games that are left
            G0 = min(want_tr, key=lambda g: KO[g]); left = [g for g in want_tr if KO[g] > KO[G0] + 60e3]
            c = await ctx_(390, t=KO[G0] + 60e3); pg, errs = await open_(c, f"/trends/?g={G0}", 2200); s = await pg.evaluate(LAND)
            check(s["on"] == "" and "No streak legs left for" in s["note"] and "Showing every game" in s["note"] and G0 not in s["gids"] and (bool(s["gids"]) == bool(left)) and not errs,
                  f"a link to {G0} a minute after it kicks off gives way to every game, and says so ({s['note']!r}; {len(s['gids'])} cards of other games showing, {len(left)} games left; {errs[:1]})")
            await c.close()
        # ---------------- Preview ----------------
        pvg = next((g for g in live if g in PV), None)
        if pvg:
            c = await ctx_(390); pg, errs = await open_(c, "/boards/")
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", pvg); await pg.wait_for_timeout(150)
            href = await pg.evaluate("(id) => document.querySelector('#' + id + ' > .vbtns a.vpv').getAttribute('href')", pvg)
            await pg.goto(f"http://127.0.0.1:{PORT}{href}", wait_until="load"); await pg.wait_for_timeout(900)
            d = await pg.evaluate("() => ({path: location.pathname, h1: (document.querySelector('h1') || {}).textContent || '', title: document.title})"); a, bb = pvg.split("-")
            check(d["path"] == f"/dossier/{pvg}/" and (a in d["h1"] + d["title"]) and (bb in d["h1"] + d["title"]) and not errs, f"the address behind {pvg}'s Preview button is that game's preview ({d['path']}; {d['title'][:60]!r}; {errs[:1]})")
            await c.close()
        # ---------------- Today ----------------
        if read("index.html"):
            c = await ctx_(390); pg, errs = await open_(c, "/", 2200)
            d = await pg.evaluate("""() => { var all = Array.from(document.querySelectorAll('section, div.hometabs')), ix = function(id){ var e = document.getElementById(id); return e ? all.indexOf(e) : -1; };
                var vis = function(id){ var e = document.getElementById(id); return !!e && e.getClientRects().length > 0; }, a = document.querySelector('.tdlinks a[href^="/trends/?g="]');
                return {door: ix('trdoor'), day: ix('tdday'), sweep: ix('sweep'), rec: ix('record'), news: ix('tdnewsS'), tabs: ix('hometabs'), stale: ix('bsstale'), under: ix('bsunder'), doorVis: vis('trdoor'), staleVis: vis('bsstale'), underVis: vis('bsunder'), link: a ? a.getAttribute('href') : null,
                        top: function(){ var e = document.getElementById('trdoor'); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; }(), dayTop: function(){ var e = document.getElementById('tdday'); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; }()}; }""")
            if d["door"] >= 0:
                check(d["door"] < d["day"] and (d["sweep"] < 0 or d["sweep"] < d["door"]) and d["doorVis"] and d["top"] < d["dayTop"] and not errs, f"Today: the Trend check door sits above the day's games, under the Daily Sweep ({d['top']}px against the games' {d['dayTop']}px; {errs[:1]})")
            low = max(d["rec"], d["news"], d["tabs"], d["day"])
            for k, name in (("stale", "Lines to check"), ("under", "the Under of the day")):
                if d[k] >= 0: check(d[k] > low and d[k] > d["door"], f"Today: {name} sits under the games, the news and the track record ({'showing' if d[k + 'Vis'] else 'nothing to show right now'})")
            if d["link"]: check(re.fullmatch(r"/trends/\?g=[A-Z]{2,3}-[A-Z]{2,3}", d["link"]) is not None, f"Today: a game card's Trend check link lands the same way ({d['link']})")
            await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
