"""Your team on the Matchup Boards, Live, the News desk and My BetSweep (owner 11/28 8:34 AM: "Yes all of them").

The reader's team is chosen on Today or on My BetSweep and kept on the device (localStorage.bs_fav, nothing sent anywhere). Where it
has a game this week:
  - Boards: its board is first among the games still to come with a little sweep under its name in the header (no tag on the kickoff line, owner 11/28 2:27 PM); its chip is first, with a star;
    the tag does not change the size of the board's top between shut and open; a link to another game still lands on that game.
  - Live: its game is first among the games to come, its header says "Your team", its chip is first.
  - News desk: its chip is first after All teams, with a star, and still filters.
  - My BetSweep: a "Your team" row beside Theme sets and clears the choice.
A team with no game (or no note) changes nothing.

Everything expected is read from the pages themselves, so the test runs in any week. Pages are opened at 390x844, light theme (the
dark theme is the same code), the outside world cut off, three hours before the next kickoff after the build.
  python3 tests/fav_pages.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8913; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(); m = re.search(r"window\.__TD = (\{.*?\});</script>", h, re.S)
TD = json.loads(m.group(1)) if m else {"games": [], "teams": []}

BOARDS = """() => { var vis = function(e){ return !!(e && (e.offsetWidth || e.offsetHeight)); }, grid = document.querySelector('.grid');
  var cards = Array.from(grid.querySelectorAll(':scope > .card[data-ko]')).map(function(c){ var t = c.querySelector(':scope > .hd .tm.bsmine b'), sw = c.querySelector(':scope > .hd .tm.bsmine b > .bsstar'), cr = c.getBoundingClientRect(), tr = t ? t.getBoundingClientRect() : null;
    return {id: c.id, ko: +c.dataset.ko, mine: c.classList.contains('myteam'), tag: t && sw ? (t.getAttribute('data-t') || Array.from(t.childNodes).filter(function(n){ return n.nodeType === 3; }).map(function(n){ return n.nodeValue; }).join('').trim()) : '', tagOk: !t || (vis(t) && tr.left >= cr.left && tr.right <= cr.right + 0.5)}; });
  var chips = Array.from(document.querySelectorAll('nav.nav a[href^="#"]')).filter(function(a){ return a.getAttribute('href') !== '#summary'; }).map(function(a){ return {id: a.getAttribute('href').slice(1), fav: a.classList.contains('bsfav'), star: getComputedStyle(a, '::before').content, played: a.classList.contains('played')}; });
  return {cards: cards, chips: chips, folded: Array.from(grid.querySelectorAll('details.bdone .card[data-ko]')).map(function(c){ return c.id; }), over: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }"""
TOP = """(id) => { var c = document.getElementById(id), h = c.querySelector(':scope > .hd'), g = c.querySelector(':scope > .ginfo'), v = c.querySelector(':scope > .vbtns');
  return [h, g, v].map(function(e){ return e ? Math.round(e.getBoundingClientRect().height) : 0; }); }"""
LIVE = """() => { var vis = function(e){ return !!(e && (e.offsetWidth || e.offsetHeight)); };
  var secs = Array.from(document.querySelectorAll('#lv section.lg2[id^="lv-"]')).filter(function(x){ return !x.closest('.finin'); }).map(function(x){ var t = x.querySelector('.ghd2 .bsfavt'), hr = x.querySelector('.ghd2').getBoundingClientRect(), tr = t ? t.getBoundingClientRect() : null;
    return {id: x.id.slice(3), tag: t ? t.textContent : '', tagOk: !t || (vis(t) && tr.left >= hr.left && tr.right <= hr.right + 0.5), tog: (x.querySelector('.ghd2 .tog') || {}).textContent || ''}; });
  var chips = Array.from(document.querySelectorAll('nav.nav a[href^="#lv-"]')).map(function(a){ return {id: a.getAttribute('href').slice(4), fav: a.classList.contains('bsfav')}; });
  return {secs: secs, chips: chips, over: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }"""
NEWS = """() => { var f = document.getElementById('nwf'); if(!f) return null; var bs = Array.from(f.querySelectorAll('button[data-t]'));
  return {chips: bs.map(function(b){ return {t: b.getAttribute('data-t'), fav: b.classList.contains('bsfav'), on: b.classList.contains('on'), star: getComputedStyle(b, '::before').content}; }),
          shown: Array.from(document.querySelectorAll('#news .nwgrp:not(.fxoff) .tdnewsl li')).filter(function(li){ return !li.hidden; }).map(function(li){ return li.getAttribute('data-team'); })}; }"""

async def main():
    games = [g for g in TD.get("games", []) if g.get("ko")]; teams = [t[0] for t in TD.get("teams", [])]
    if not games or not teams:
        check(True, "this build carries no games or no team list: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    built = __import__("datetime").datetime.fromisoformat(TD["built"]).timestamp() * 1000
    fut = sorted([g for g in games if g["ko"] > built + 60e3], key=lambda g: g["ko"])
    if len(fut) < 2:
        check(True, "fewer than two games are still to come on this build: no second game to move up"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    T0 = max(built + 1000, fut[0]["ko"] - 3 * 3600e3)
    idle = next((t for t in teams if not any(t in (g["a"], g["b"]) for g in games)), None)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def open_(path, fav=None, wait=2500):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme="light")
            await ctx.add_init_script("try{localStorage.setItem('bs_theme','light');" + (f"if(!sessionStorage.getItem('__f')){{sessionStorage.setItem('__f','1');localStorage.setItem('bs_fav','{fav}');}}" if fav else "") + f"}}catch(e){{}};(function(){{var R=Date.now,S=R();Date.now=function(){{return {int(T0)}+(R()-S)}};}})();")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await ctx.route("**/*", gate)
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="domcontentloaded"); await pg.wait_for_timeout(wait)
            return pg, ctx, errs
        star = lambda c: "★" in (c or "")

        # ================= Matchup Boards =================
        pg, ctx, errs = await open_("/boards/"); b0 = await pg.evaluate(BOARDS); await ctx.close()
        up0 = [c["id"] for c in b0["cards"]]
        if len(up0) < 2: check(True, "Boards: fewer than two boards still to come: no second board to move up")
        else:
            gid = up0[-1]; fav = gid.split("-")[0]; chips0 = [c["id"] for c in b0["chips"]]
            check(not any(c["mine"] or c["tag"] for c in b0["cards"]) and not any(c["fav"] for c in b0["chips"]), f"Boards: with no team chosen no board is marked and no chip starred ({len(up0)} boards to come)")
            pg, ctx, errs = await open_("/boards/", fav=fav)
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'center'})", gid); await pg.wait_for_timeout(300)   # a board out of sight is not laid out, so bring it up before measuring its tag
            b1 = await pg.evaluate(BOARDS); up1 = [c["id"] for c in b1["cards"]]; c1 = b1["cards"][0]
            check(up1 == [gid] + [x for x in up0 if x != gid] and c1["mine"] and c1["tag"] == fav and c1["tagOk"] and sum(1 for c in b1["cards"] if c["mine"]) == 1 and b1["over"] <= 0 and not errs,
                  f"Boards: with {fav} chosen its board ({gid}) is first of the games to come and has a gold star beside its name in the header (owner 11/28 4:43 PM), inside the card; the others keep their order ({up1[:3]}; {errs[:1]})")
            ch1 = [c["id"] for c in b1["chips"]]; f1 = b1["chips"][0]
            check(ch1 == [gid] + [x for x in chips0 if x != gid] and f1["fav"] and star(f1["star"]) and sum(1 for c in b1["chips"] if c["fav"]) == 1, f"Boards:   its chip is first in the row with a star, the rest as they were ({ch1[:3]}, {f1['star']})")
            shut = await pg.evaluate(TOP, gid)
            await pg.evaluate("(id) => document.querySelector('#' + id + ' > .vbtns .vbtn[data-view=proj]').click()", gid); await pg.wait_for_timeout(350); opened = await pg.evaluate(TOP, gid)
            check(shut == opened and min(shut) > 0, f"Boards:   and the tag leaves the board's top the same size shut and open, as the owner asked 11/28 1:24 AM (header, kickoff line, buttons: {shut} -> {opened})")
            if SHOTS: await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'start'})", gid); await pg.evaluate("window.scrollBy(0, -150)"); await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(SHOTS, "fav_boards.png"))
            await ctx.close()
            # a link to another game still lands on that game, though the reader's board has moved above it
            other = up0[0] if up0[0] != gid else up0[1]
            pg, ctx, errs = await open_(f"/boards/#{other}", fav=fav, wait=3000)
            pos = await pg.evaluate("(id) => { var r = document.getElementById(id).getBoundingClientRect(); return {top: Math.round(r.top), vh: innerHeight}; }", other)
            check(-40 <= pos["top"] <= pos["vh"] * 0.5, f"Boards:   a link to another game ({other}) still lands on it ({pos['top']}px from the top of a {pos['vh']}px screen)"); await ctx.close()
            if idle:
                pg, ctx, errs = await open_("/boards/", fav=idle); b2 = await pg.evaluate(BOARDS); await ctx.close()
                check([c["id"] for c in b2["cards"]] == up0 and not any(c["mine"] or c["tag"] for c in b2["cards"]) and not any(c["fav"] for c in b2["chips"]), f"Boards: a team with no game this week ({idle}) changes nothing")

        # ================= Live =================
        pg, ctx, errs = await open_("/live/", wait=3200); l0 = await pg.evaluate(LIVE); await ctx.close()
        s0 = [x["id"] for x in l0["secs"]]; futids = {g["gid"] for g in fut}
        pre0 = [x for x in s0 if x in futids]
        if len(pre0) < 2: check(True, "Live: fewer than two games to come are listed: no second game to move up")
        else:
            gid = pre0[-1]; gg = next(g for g in games if g["gid"] == gid); fav = gg["a"]
            check(not any(x["tag"] for x in l0["secs"]) and not any(c["fav"] for c in l0["chips"]), f"Live: with no team chosen no game is marked ({len(pre0)} games to come)")
            pg, ctx, errs = await open_("/live/", fav=fav, wait=3200); l1 = await pg.evaluate(LIVE); s1 = [x["id"] for x in l1["secs"]]; pre1 = [x for x in s1 if x in futids]; x1 = next(x for x in l1["secs"] if x["id"] == gid)
            check(pre1 == [gid] + [x for x in pre0 if x != gid] and x1["tag"] == "Your team" and x1["tagOk"] and sum(1 for x in l1["secs"] if x["tag"]) == 1 and "watch list" in x1["tog"] and l1["over"] <= 0 and not errs,
                  f"Live: with {fav} chosen its game ({gid}) is first of the games to come and its header says 'Your team' beside the watch-list count ({pre1[:3]}; {x1['tog']!r}; {errs[:1]})")
            lc = [c["id"] for c in l1["chips"]]; lc0 = [c["id"] for c in l0["chips"]]
            check(lc == [gid] + [x for x in lc0 if x != gid] and l1["chips"][0]["fav"] and sum(1 for c in l1["chips"] if c["fav"]) == 1, f"Live:   its chip is first in the row, the rest as they were ({lc[:3]})")
            # the header still opens the game at a tap
            await pg.tap(f'#lv .ghd2[data-g="{gid}"]'); await pg.wait_for_timeout(400)
            check(await pg.evaluate("(g) => document.querySelector('#lv .ghd2[data-g=\"' + g + '\"]').getAttribute('aria-expanded')", gid) == "true", "Live:   and a tap on its header still opens it")
            if SHOTS: await pg.evaluate("window.scrollTo(0, 0)"); await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(SHOTS, "fav_live.png"))
            await ctx.close()
            if idle:
                pg, ctx, errs = await open_("/live/", fav=idle, wait=3200); l2 = await pg.evaluate(LIVE); await ctx.close()
                check([x["id"] for x in l2["secs"]] == s0 and not any(x["tag"] for x in l2["secs"]) and not any(c["fav"] for c in l2["chips"]), f"Live: a team with no game this week ({idle}) changes nothing")

        # ================= News desk =================
        if not os.path.exists(os.path.join(ROOT, "news", "index.html")): check(True, "News desk: no page in this build")
        else:
            pg, ctx, errs = await open_("/news/"); n0 = await pg.evaluate(NEWS); await ctx.close()
            tc = [c["t"] for c in (n0 or {}).get("chips", []) if c["t"]]
            if len(tc) < 2: check(True, "News desk: fewer than two teams have a note: no second chip to move up")
            else:
                fav = tc[-1]
                pg, ctx, errs = await open_("/news/", fav=fav); n1 = await pg.evaluate(NEWS); t1 = [c["t"] for c in n1["chips"]]
                check(t1 == ["", fav] + [x for x in tc if x != fav] and n1["chips"][1]["fav"] and star(n1["chips"][1]["star"]) and n1["chips"][0]["on"] and sum(1 for c in n1["chips"] if c["fav"]) == 1 and not errs,
                      f"News desk: with {fav} chosen its chip is first after All teams, with a star; All teams is still the one that is on ({t1[:4]}; {errs[:1]})")
                await pg.tap(f'#nwf button[data-t="{fav}"]'); await pg.wait_for_timeout(300); n2 = await pg.evaluate(NEWS)
                check(next(c for c in n2["chips"] if c["t"] == fav)["on"] and len(n2["shown"]) >= 1 and set(n2["shown"]) == {fav}, f"News desk:   a tap on it shows that team's notes only ({len(n2['shown'])} on screen)")
                if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, "fav_news.png"))
                await ctx.close()
                nochip = next((t for t in teams if t not in tc), None)
                if nochip:
                    pg, ctx, errs = await open_("/news/", fav=nochip); n3 = await pg.evaluate(NEWS); await ctx.close()
                    check([c["t"] for c in n3["chips"]] == [""] + tc and not any(c["fav"] for c in n3["chips"]), f"News desk: a team with no note ({nochip}) changes nothing")

        # ================= My BetSweep: the row that sets it =================
        ME = "() => { var s = document.getElementById('mefav'); if(!s) return null; var r = s.getBoundingClientRect(), row = document.getElementById('cfav').getBoundingClientRect(); return {v: s.value, n: s.options.length, fs: parseFloat(getComputedStyle(s).fontSize), h: Math.round(r.height), fits: r.left >= 0 && r.right <= innerWidth + 0.5, label: (document.querySelector('label[for=mefav]') || {}).textContent, saved: localStorage.getItem('bs_fav'), w: Math.round(row.width)}; }"
        pg, ctx, errs = await open_("/me/"); m0 = await pg.evaluate(ME)
        check(bool(m0) and m0["v"] == "" and m0["n"] == len(teams) + 1 and m0["label"] == "Your team" and m0["fs"] >= 16 and m0["h"] >= 40 and m0["fits"] and m0["saved"] is None,
              f"My BetSweep: a 'Your team' row lists No team and all {len(teams)} teams, big enough to tap and to keep an iPhone from zooming ({m0})")
        if m0:
            t = fut[0]["a"]; await pg.select_option("#mefav", t); await pg.wait_for_timeout(200); m1 = await pg.evaluate(ME)
            check(m1["v"] == t and m1["saved"] == t, f"My BetSweep:   choosing {t} keeps it on this device ({m1['saved']})")
            if SHOTS: await pg.evaluate("document.getElementById('cfav').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(SHOTS, "fav_me.png"))
            await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(1500); m2 = await pg.evaluate(ME)
            check(m2["v"] == t, f"My BetSweep:   and the row shows it after a reload ({m2['v']})")
            await pg.select_option("#mefav", ""); await pg.wait_for_timeout(200); m3 = await pg.evaluate(ME)
            check(m3["v"] == "" and m3["saved"] is None and not errs, f"My BetSweep:   'No team' clears it ({m3['saved']}; {errs[:1]})")
        await ctx.close(); await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
