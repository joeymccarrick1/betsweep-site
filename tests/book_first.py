"""Your book first (owner 11/28 9:59 AM, "Please do 1-6. I like all of that"; the fifth: "Your book first. Pick FanDuel, DraftKings or
Hard Rock once and that book's button leads on every leg and slip").

The choice is made on My BetSweep ("Your book"), kept on this device only (`bs_book`), and put on <html data-book> before the page
paints; the site's stylesheet does the rest. Held here, on the built pages:
  My BetSweep   the row offers FanDuel, DraftKings and Hard Rock; a pick is kept, shown again after a reload, and FanDuel takes it away;
                the key is not one the account sync carries.
  a leg card    with no pick: FanDuel leads, as always. With DraftKings picked: on a card that has a DraftKings button it comes first,
                is the widest and reads "Add to DK ..." while FanDuel shrinks to "FD"; a card DraftKings does not price keeps FanDuel
                exactly as it was. The same for Hard Rock. Nothing leaves the card; every button stays a 38px target.
  the builder   the slip's three book buttons lead with the picked one.
  before paint  the attribute is on <html> when the page's own head has run; a page built in an earlier week gets it from the site script.

  python3 tests/book_first.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, glob, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8919; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
CARDS = """() => Array.from(document.querySelectorAll('article.play')).filter(function(c){ return c.getClientRects().length && c.querySelector('.foot .bks'); }).slice(0, 40).map(function(c){
  var b = c.querySelector('.foot .bks'), cr = c.getBoundingClientRect(), kids = Array.from(b.children).filter(function(a){ return a.getClientRects().length; }).sort(function(x, y){ return x.getBoundingClientRect().left - y.getBoundingClientRect().left; });
  return {k: c.getAttribute('data-k') || (b.querySelector('a.fdb') ? b.querySelector('a.fdb').getAttribute('href') : '') || '', has: {dk: !!b.querySelector('a.dkb'), hr: !!b.querySelector('a.hrb'), fd: !!b.querySelector('a.fdb')}, rows: (function(){ var t = {}; kids.forEach(function(a){ t[Math.round(a.getBoundingClientRect().top)] = 1; }); return Object.keys(t).length; })(),
    btns: kids.map(function(a){ var r = a.getBoundingClientRect(), bf = getComputedStyle(a, '::before').content, own = parseFloat(getComputedStyle(a).fontSize) > 0 ? a.textContent.trim() : '';
      return {cls: a.classList.contains('fdb') ? 'fd' : a.classList.contains('dkb') ? 'dk' : 'hr', says: ((bf && bf !== 'none' && bf !== 'normal' ? bf.replace(/^"|"$/g, '') : '') + own).trim(), w: Math.round(r.width), h: Math.round(r.height), in: r.left >= cr.left - 0.5 && r.right <= cr.right + 0.5, href: a.getAttribute('href') || ''}; })}; })"""

async def main():
    best = os.path.join(ROOT, "best", "index.html")
    if not os.path.exists(best):
        check(True, "no Model's Best page in this build: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    me = open(os.path.join(ROOT, "me", "index.html"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "me", "index.html")) else ""
    # the account's sync list lives in /account.js (account.py: `var SYNC = /^bs_(...)$/`): a key it does not match never leaves the device
    aj = os.path.join(ROOT, "account.js"); m = re.search(r"var SYNC = /(.+?)/;", open(aj, encoding="utf-8").read()) if os.path.exists(aj) else None
    check(bool(m) and re.match(m.group(1), "bs_book") is None and re.match(m.group(1), "bs_fav") is None and re.match(m.group(1), "bs_slips_w12") is not None, "the pick is not one of the keys the account sync carries: it stays on this device (nor is the favorite team; a saved slip is, so the list was read right)")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def ctx_(book=None, theme="light", w=390):
            c = await b.new_context(viewport={"width": w, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme=theme)
            await c.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}'); {('localStorage.setItem(' + json.dumps('bs_book') + ',' + json.dumps(book) + ')') if book else ''}}}catch(e){{}}")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate); return c
        async def cards(c, path="/best/"):
            pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="domcontentloaded"); early = await pg.evaluate("document.documentElement.getAttribute('data-book')"); await pg.wait_for_timeout(1500)
            return pg, await pg.evaluate(CARDS), early, errs
        # ---------------- no pick ----------------
        c = await ctx_(); pg, base, early, errs = await cards(c)
        three = [x for x in base if x["has"]["fd"] and (x["has"]["dk"] or x["has"]["hr"])]
        if not three:
            check(True, "no leg card on Model's Best offers a second book right now: nothing to compare"); await b.close(); srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
        check(early is None and all(x["btns"][0]["cls"] == "fd" and x["btns"][0]["says"] == "Add to FanDuel" for x in three) and not errs, f"with no pick FanDuel leads every leg card, as always ({len(three)} cards with a second book; {errs[:1]})")
        await c.close()
        # ---------------- a pick ----------------
        for book, word in (("dk", "DK"), ("hr", "HR")):
            for theme in (("light", "dark") if book == "dk" else ("light",)):
                c = await ctx_(book, theme); pg, cs, early, errs = await cards(c)
                mine = [x for x in cs if x["has"][book] and x["has"]["fd"]]; rest = [x for x in cs if not x["has"][book] and x["has"]["fd"]]
                if not mine: check(True, f"{word}: no leg card on Model's Best has that book right now"); await c.close(); continue
                bad = [(x["k"], [(q["cls"], q["says"], q["w"]) for q in x["btns"]]) for x in mine if not (x["btns"][0]["cls"] == book and x["btns"][0]["says"].startswith("Add to " + word) and x["btns"][0]["w"] == max(q["w"] for q in x["btns"])
                       and next(q for q in x["btns"] if q["cls"] == "fd")["says"] == "FD" and x["rows"] == 1 and all(q["in"] and q["h"] >= 38 and q["w"] >= 36 for q in x["btns"]))]
                check(early == book and not bad and not errs, f"[{theme}] {word} picked: on each of the {len(mine)} cards that have it, its button comes first, is the widest and reads 'Add to {word} ...'; FanDuel is 'FD'; one row, nothing off the card ({bad[:1]}; first: {[(q['says'], q['w']) for q in mine[0]['btns']]}; {errs[:1]})")
                before = {x["k"]: x for x in base}
                same = [x["k"] for x in rest if x["k"] in before and [(q["cls"], q["says"]) for q in x["btns"]] != [(q["cls"], q["says"]) for q in before[x["k"]]["btns"]]]
                if rest: check(not same and all(x["btns"][0]["says"] == "Add to FanDuel" for x in rest), f"[{theme}] {word} picked: a card it does not price keeps FanDuel exactly as it was ({len(rest)} cards; {same[:2]})")
                hrefs = [x for x in mine if before.get(x["k"]) and sorted(q["href"] for q in x["btns"]) != sorted(q["href"] for q in before[x["k"]]["btns"])]
                check(not hrefs, f"[{theme}] {word} picked: every button still opens what it opened ({len(mine)} cards)")
                if SHOTS and theme == "light":
                    await pg.evaluate("(k) => { var c = Array.from(document.querySelectorAll('article.play')).filter(function(x){ var f = x.querySelector('.foot .bks a.fdb'); return x.getAttribute('data-k') === k || (f && f.getAttribute('href') === k); })[0]; if(c){ c.scrollIntoView({block: 'center'}); } }", mine[0]["k"]); await pg.wait_for_timeout(250)
                    await pg.screenshot(path=os.path.join(SHOTS, f"book_first_{book}.png"))
                await c.close()
        # ---------------- My BetSweep: the row ----------------
        if me:
            c = await ctx_(); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/me/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1500)
            row = await pg.evaluate("""() => { var s = document.getElementById('mebook'), r = document.getElementById('cbook'); if(!s) return null; var q = s.getBoundingClientRect(), f = document.getElementById('mefav');
                return {opts: Array.from(s.options).map(function(o){ return [o.value, o.textContent]; }), val: s.value, h: Math.round(q.height), fs: parseFloat(getComputedStyle(s).fontSize), in: q.left >= 0 && q.right <= innerWidth, vis: r.getClientRects().length > 0, label: (r.querySelector('label') || {}).textContent || '', afterTeam: !!f && !!(f.compareDocumentPosition(s) & 4)}; }""")
            check(bool(row) and row["opts"] == [["", "FanDuel"], ["dk", "DraftKings"], ["hr", "Hard Rock"]] and row["val"] == "" and row["label"] == "Your book" and row["h"] >= 40 and row["fs"] >= 16 and row["in"] and row["vis"] and row["afterTeam"] and not errs,
                  f"My BetSweep has a Your book row under Your team: FanDuel, DraftKings, Hard Rock, a 40px target in 16px type ({row}; {errs[:1]})")
            if row:
                await pg.select_option("#mebook", "dk"); await pg.wait_for_timeout(200); s1 = await pg.evaluate("() => [localStorage.getItem('bs_book'), document.documentElement.getAttribute('data-book')]")
                await pg.reload(wait_until="domcontentloaded"); await pg.wait_for_timeout(900); s2 = await pg.evaluate("() => [localStorage.getItem('bs_book'), document.documentElement.getAttribute('data-book'), document.getElementById('mebook').value]")
                await pg.select_option("#mebook", ""); await pg.wait_for_timeout(200); s3 = await pg.evaluate("() => [localStorage.getItem('bs_book'), document.documentElement.getAttribute('data-book')]")
                check(s1 == ["dk", "dk"] and s2 == ["dk", "dk", "dk"] and s3 == [None, None], f"a pick is kept and takes effect at once, is shown again after a reload, and FanDuel takes it away ({s1}, {s2}, {s3})")
            await c.close()
        # ---------------- the builder's slip ----------------
        bld = os.path.join(ROOT, "build", "index.html")
        if os.path.exists(bld):
            for book in ("", "dk"):
                c = await ctx_(book or None); pg = await c.new_page()
                await pg.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(2200)
                o = await pg.evaluate("""() => { var a = document.querySelector('.acts.books3'); if(!a) return null; ['#sendfd', '#senddk', '#sendhr'].forEach(function(q){ var e = a.querySelector(q); if(e) e.style.display = ''; });
                    return Array.from(a.querySelectorAll('a')).sort(function(x, y){ return x.getBoundingClientRect().left - y.getBoundingClientRect().left || x.getBoundingClientRect().top - y.getBoundingClientRect().top; }).map(function(x){ return x.id; }); }""")
                if o: check(o[0] == ("senddk" if book else "sendfd"), f"the builder's slip leads with {'DraftKings' if book else 'FanDuel'} when {'DraftKings is' if book else 'nothing is'} picked ({o})")
                await c.close()
        # ---------------- a page built in an earlier week ----------------
        old = sorted(glob.glob(os.path.join(ROOT, "receipts", "week*", "index.html")))
        if old:
            path = "/" + os.path.relpath(os.path.dirname(old[-1]), ROOT).replace(os.sep, "/") + "/"
            c = await ctx_("hr"); pg = await c.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="load"); await pg.wait_for_timeout(700)
            check(await pg.evaluate("document.documentElement.getAttribute('data-book')") == "hr", f"a page built in an earlier week ({path}) carries the pick too - the site's script sets it")
            await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
