"""The builder's finished-games fold and the last-games picture in a leg's details (11/16).
Serves ./site and freezes the page clock one hour before the week's last kickoff, so earlier games count as played whatever day the test runs.
  python3 tests/builder_fold.py [shots_dir]"""
import asyncio, json, os, sys, threading, http.server, functools
from playwright.async_api import async_playwright
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
FREEZE = "(function(){ var T = +(localStorage.getItem('t_now') || 0); if(T) Date.now = function(){ return T; }; })();"
STATE = """() => { var o = document.documentElement, d = document.querySelector('#games details.gdone'), all = Array.from(document.querySelectorAll('#games section.gcard'));
  var inside = all.filter(function(c){ return !!c.closest('details.gdone'); }), outside = all.filter(function(c){ return !c.closest('details.gdone'); });
  var chips = Array.from(document.querySelectorAll('nav.nav a[href^="#g-"]'));
  return {cards: all.length, inside: inside.length, outside: outside.length, doneOutside: outside.filter(function(c){ return c.classList.contains('done'); }).length, liveInside: inside.filter(function(c){ return !c.classList.contains('done'); }).length,
          fold: !!d, open: !!(d && d.open), sum: d ? d.querySelector('summary b').textContent : '', sumH: d ? d.querySelector('summary').getBoundingClientRect().height : 0,
          foldLast: !d || !d.nextElementSibling, chips: chips.map(function(a){ return (a.classList.contains('played') ? 'p' : 'u'); }).join(''), firstPlayed: (chips.filter(function(a){ return a.classList.contains('played'); })[0] || {getAttribute: function(){ return ''; }}).getAttribute('href'),
          over: o.scrollWidth - o.clientWidth, h: o.scrollHeight}; }"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8853), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("light", "dark"):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}" + FREEZE)
            await ctx.route("**/site.api.espn.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"events":[]}'))
            await ctx.route("**/*supabase*/**", lambda r: r.abort())
            # 11/16 late: a build made after the week's last game already carries that game's final score, and a final beats the clock - so
            # "an hour before the last kickoff" would still show every game as played. While `strip` is on, the page is served its own data
            # with the last game's final taken out (nothing else is changed); the "everything is played" case below gets the data as built.
            strip = {"on": True}
            async def data(route, request, strip=strip):
                import glob, re as _re
                f = os.path.join(ROOT, "build", request.url.split("/build/")[-1].split("?")[0]); src = open(f).read()
                if strip["on"]:
                    i, j = src.index("{"), src.rindex("}") + 1; d = json.loads(src[i:j]); g = max(d["games"], key=lambda x: x.get("ko") or 0); g.pop("fin", None); src = src[:i] + json.dumps(d, separators=(",", ":")) + src[j:]
                await route.fulfill(status=200, content_type="application/javascript", body=src)
            await ctx.route("**/build/data-*.js", data)
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto("http://127.0.0.1:8853/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
            kos = await pg.evaluate("() => Object.keys(window.__BS.games || {}).map(function(k){ return window.__BS.games[k].ko || 0; }).concat((window.__BS.gorder || []).map(function(){ return 0; })).filter(Boolean)")
            if not kos: kos = await pg.evaluate("() => (window.__BS.games || []).map(function(g){ return g.ko || 0; }).filter(Boolean)")
            last = max(kos); days = len({int(k // 86400e3) for k in kos})
            # ---- one hour before the last kickoff: earlier games are played, the last is still to come ----
            await pg.evaluate(f"localStorage.setItem('t_now', '{int(last - 3600e3)}')"); await pg.goto("http://127.0.0.1:8853/build/?t=1", wait_until="domcontentloaded"); await pg.wait_for_timeout(2000)
            s = await pg.evaluate(STATE); print(f"   [{theme}] before the last game:", json.dumps(s)[:600])
            if days < 2: print("   (single-day week: fold checks that need an earlier game day are skipped)")
            else:
                check(s["fold"] and s["inside"] >= 1 and s["outside"] >= 1 and s["doneOutside"] == 0 and s["liveInside"] == 0 and s["inside"] + s["outside"] == s["cards"], f"[{theme}] every finished game sits in the fold and every game still to come sits above it ({s['outside']} up, {s['inside']} folded)")
                check(not s["open"] and s["sum"] == f"{s['inside']} game{'' if s['inside'] == 1 else 's'} already played" and s["sumH"] >= 44 and s["foldLast"], f"[{theme}] the fold starts closed, says how many games it holds, and is the last thing in the list ({s['sum']})")
                # the dimming AND the order of the chips follow the clock since 11/17 (the order used to be set when the page was built,
                # so this check failed on a page built before the week's first game: twelve dimmed chips led the row)
                check("u" in s["chips"] and "p" in s["chips"] and s["chips"].count("u") == s["outside"] and s["chips"].lstrip("u").strip("p") == "",
                      f"[{theme}] chips are dimmed by the clock and lead with games still to come ({s['chips']})")
                check(s["over"] == 0, f"[{theme}] no sideways scroll")
                if SHOTS: await pg.evaluate("document.querySelector('#games').scrollIntoView({block: 'start'})"); await pg.wait_for_timeout(200); await pg.screenshot(path=f"{SHOTS}/builder-fold-{theme}.png")
                # a chip to a played game opens the fold and lands on that game
                href = s["firstPlayed"]; await pg.evaluate("""(h) => { var a = document.querySelector('nav.nav a[href="' + h + '"]'); a.scrollIntoView({inline: 'center', block: 'nearest'}); a.click(); }""", href); await pg.wait_for_timeout(900)
                j = await pg.evaluate("""(h) => { var d = document.querySelector('#games details.gdone'), t = document.getElementById(h.slice(1)), r = t.getBoundingClientRect(); return {open: d.open, top: Math.round(r.top), vis: r.height > 0}; }""", href)
                check(j["open"] and j["vis"] and -5 <= j["top"] <= 500, f"[{theme}] tapping a played game's chip opens the fold and lands on its card ({href}, top {j['top']}px)")
                # the fold stays open when the list redraws (opening a game redraws it)
                await pg.evaluate("""() => { var h = document.querySelector('#games > section.gcard .ghd'); if(h) h.click(); }"""); await pg.wait_for_timeout(600)
                check(await pg.evaluate("document.querySelector('#games details.gdone').open"), f"[{theme}] the fold stays open when the list redraws")
                h_open = (await pg.evaluate(STATE))["h"]; check(s["h"] < h_open, f"[{theme}] folding the played games shortens the page ({s['h']}px closed, {h_open}px open)")
            # ---- a leg's details lead with the last-games picture (in a game still to come) ----
            await pg.goto("http://127.0.0.1:8853/build/?t=2", wait_until="domcontentloaded"); await pg.wait_for_timeout(1800)
            # ---- 11/25 (owner: "too much scrolling on the parlay builder ... position group as folders ... more compact") ----
            f = await pg.evaluate("""() => { var g = document.querySelector('#games > section.gcard'); if(!g) return {none: 1}; if(!g.classList.contains('open')) g.querySelector('.ghd').click();
                g = document.querySelector('#games > section.gcard'); var fs = Array.from(g.querySelectorAll('.pgb')), out = {n: fs.length, open0: fs.filter(function(b){ return b.getAttribute('aria-expanded') === 'true'; }).length, cards0: g.querySelectorAll('li.pc').length,
                  h0: Math.round(g.getBoundingClientRect().height), names: fs.map(function(b){ return b.querySelector('b').textContent; }), who: fs.every(function(b){ return (b.querySelector('small').textContent || '').length > 2; }), tap: Math.min.apply(null, fs.map(function(b){ return Math.round(b.getBoundingClientRect().height); }))};
                var k = fs[0].getAttribute('data-pg'); fs[0].click(); g = document.querySelector('#games > section.gcard'); var on = g.querySelector('.pgrp.on');
                out.cards1 = g.querySelectorAll('li.pc').length; out.inFolder = on ? on.querySelectorAll('li.pc').length : 0; out.openKey = (g.querySelector('.pgb[aria-expanded="true"]') || {getAttribute: function(){}}).getAttribute('data-pg') === k;
                var o = document.documentElement; out.over = o.scrollWidth - o.clientWidth; out.right = Math.max.apply(null, Array.from(g.querySelectorAll('li.pc, li.pc .pb, li.pc .add')).map(function(e){ return Math.round(e.getBoundingClientRect().right); }).concat([0])); out.vw = innerWidth;
                out.fold0 = g.querySelectorAll('li.pc .pb').length; out.arrows = g.querySelectorAll('li.pc .pcarr').length;
                var arr = g.querySelector('li.pc .pcarr'); if(arr){ arr.click(); g = document.querySelector('#games > section.gcard'); }   /* 11/29: a card in a folder opens from its arrow */
                var add = g.querySelector('li.pc .add:not(.lockd)'); if(add){ add.click(); g = document.querySelector('#games > section.gcard'); var em = g.querySelector('.pgb[data-pg="' + k + '"] em'); out.pill = em ? em.textContent : ''; add = g.querySelector('li.pc .add.in'); if(add) add.click(); g = document.querySelector('#games > section.gcard'); out.pillGone = !g.querySelector('.pgb[data-pg="' + k + '"] em'); }
                g.querySelector('.pgb[data-pg="' + k + '"]').click(); g = document.querySelector('#games > section.gcard'); out.cards2 = g.querySelectorAll('li.pc').length; out.h2 = Math.round(g.getBoundingClientRect().height); return out; }""")
            if f.get("none"): print(f"   [{theme}] no game still to come - folder checks skipped")
            else:
                print(f"   [{theme}]", json.dumps(f)[:500])
                check(f["n"] >= 2 and f["open0"] == 0 and f["cards0"] == 0 and f["who"] and f["tap"] >= 44 and set(f["names"]) <= {"Quarterbacks", "Running backs", "Wide receivers", "Tight ends", "Other"}, f"[{theme}] an open game shows a folder per position naming who is inside, none open, no player card drawn yet ({f['n']} folders, {f['h0']}px)")
                check(f["h0"] <= 1100, f"[{theme}] an open game with its folders shut is about a screen, not a scroll ({f['h0']}px)")
                check(f["cards1"] >= 1 and f["cards1"] == f["inFolder"] and f["openKey"], f"[{theme}] opening a folder draws only that position's players ({f['cards1']} cards)")
                check(f["over"] <= 0 and f["right"] <= f["vw"], f"[{theme}] the cards in a folder stay inside the screen (right edge {f['right']} of {f['vw']})")
                check(f.get("fold0") == 0 and f.get("arrows") == f["cards1"], f"[{theme}] each player card in a folder is shut to its header with an arrow, no legs open (owner 11/29 4:42 PM: {f.get('arrows')} arrows, {f.get('fold0')} boxes)")
                check(f.get("pill") == "1 in slip" and f.get("pillGone"), f"[{theme}] the folder says how many of its legs are in the slip, and stops when the leg comes out ({f.get('pill')!r})")
                check(f["cards2"] == 0 and f["h2"] == f["h0"], f"[{theme}] closing the folder puts the game back to its short form ({f['h2']}px)")
            l = await pg.evaluate("""() => { var g = document.querySelector('#games > section.gcard'); if(!g) return {none: 'no game still to come'}; if(!g.classList.contains('open')) g.querySelector('.ghd').click();
                for(var n = 0; n < 12; n++){ var pb = document.querySelector('#games > section.gcard').querySelector('.pgb[aria-expanded="false"]'); if(!pb) break; pb.click(); }
                g = document.querySelector('#games > section.gcard'); var bs = Array.from(g.querySelectorAll('.l5, .mkbtn')), out = {tried: 0, n: bs.length};
                for(var i = 0; i < bs.length && i < 40; i++){ var host = bs[i].closest('.ar') || bs[i].closest('.lg'); if(!host) continue; bs[i].click(); out.tried++; g = document.querySelector('#games > section.gcard');
                  var c = g.querySelector('.hist .l10b'); if(c){ var hist = c.closest('.hist'), o = document.documentElement; c.scrollIntoView({block: 'center'});
                    out.bars = c.querySelectorAll('ol li').length; out.label = c.getAttribute('aria-label'); out.line = (c.querySelector('.ln i') || {}).textContent || ''; out.marks = Array.from(c.querySelectorAll('ol li .k')).map(function(k){ return k.textContent; }).join('');
                    out.first = hist.firstElementChild === c || hist.querySelector('.l10b') === hist.querySelector(':scope > *:not(b):not(h4):not(small)'); out.w = Math.round(c.getBoundingClientRect().width); out.over = o.scrollWidth - o.clientWidth; return out; }
                  bs = Array.from(document.querySelector('#games > section.gcard').querySelectorAll('.l5, .mkbtn')); }
                return out; }""")
            print(f"   [{theme}] leg details:", json.dumps(l, ensure_ascii=False)[:500])
            if l.get("none") or not l.get("n"): print("   (no open leg to test in a game still to come; chart checks skipped)")
            else:
                check(2 <= l.get("bars", 0) <= 10 and len(l.get("marks", "")) == l.get("bars") and set(l.get("marks", "")) <= {"✓", "–"}, f"[{theme}] a leg's details open on a bar for each of his last games (up to ten), each marked hit or miss ({l.get('bars')} bars)")
                check(bool(l.get("line")) and "oldest first" in (l.get("label") or "") and (" of " + str(l.get("bars")) + ".") in (l.get("label") or ""), f"[{theme}] the FanDuel line is drawn and named, and a screen reader hears the same numbers ({l.get('line')})")
                check(l.get("over") == 0 and l.get("w", 0) <= 390, f"[{theme}] the picture fits the phone ({l.get('w')}px wide)")
                if SHOTS: await pg.wait_for_timeout(200); await pg.screenshot(path=f"{SHOTS}/builder-l10-{theme}.png")
            # ---- five hours after the last kickoff: everything is played, so the fold is simply open ----
            strip["on"] = False
            await pg.evaluate(f"localStorage.setItem('t_now', '{int(last + 5 * 3600e3)}')"); await pg.goto("http://127.0.0.1:8853/build/?t=3", wait_until="domcontentloaded"); await pg.wait_for_timeout(1800)
            e = await pg.evaluate(STATE)
            check(e["fold"] and e["open"] and e["outside"] == 0 and e["inside"] == e["cards"] and e["chips"].strip("p") == "", f"[{theme}] once every game is played the fold is open on its own, so the page is never empty ({e['sum']})")
            await pg.evaluate("localStorage.removeItem('t_now')")
            check(not errs, f"[{theme}] no script errors {errs[:2]}")
            await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
