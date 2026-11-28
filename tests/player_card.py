"""The player page's card (owner 11/28 1:20 PM: favorites, "OUT if a player's out, or IR or Questionable", "age height weight experience").
  - the bio row reads the season roster (in/roster_2026.csv): age from the birth date, height, weight, years (Rookie for 0);
  - an Out / Doubtful / Questionable player this week, or one on injured reserve, has the band across the top; others have none;
  - the star keeps him in your players on this device only (bs_favp, not in the account's sync list), survives a reload, shows on the
    Players list, and a second tap takes him out.
  python3 tests/player_card.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, csv, datetime as dt, functools, http.server, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); PORT = 8924; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
def page(slug):
    f = os.path.join(ROOT, "player", slug, "index.html"); return open(f, encoding="utf-8").read() if os.path.exists(f) else ""

async def main():
    d = os.path.join(ROOT, "player")
    slugs = sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))) if os.path.isdir(d) else []
    if not slugs: check(True, "no player pages: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    banded = [s for s in slugs if '<p class="pband' in page(s)]; plain = next((s for s in slugs if '<dl class="pbio">' in page(s) and '<p class="pband' not in page(s)), None)
    nbio = sum('<dl class="pbio">' in page(s) for s in slugs)
    check(nbio >= 0.8 * len(slugs), f"{nbio} of {len(slugs)} player pages carry age, height, weight and experience")
    bad = [s for s in banded if not re.search(r'<p class="pband (out|dbt|q)" role="status"><b>(OUT|D|Q|IR)</b> [^<]+</p>', page(s))]
    check(banded and not bad, f"{len(banded)} pages have the status band, each OUT / D / Q / IR with a few words ({bad[:2]})")
    # the bio against the roster, for the plain page
    rf = os.path.join(HERE, "in", "roster_2026.csv")
    if plain and os.path.exists(rf) and not os.environ.get("SITE"):
        h = page(plain); name = re.search(r"<h1>([^<]+)</h1>", h).group(1).replace("&#x27;", "'")
        r = next((x for x in csv.DictReader(open(rf, encoding="utf-8")) if x["full_name"] == name), None)
        if r:
            dd = dict(re.findall(r"<dt>(\w+)</dt><dd>([^<]+)</dd>", h)); hi = int(float(r["height"]))
            age = (dt.date.today() - dt.date.fromisoformat(r["birth_date"])).days / 365.25
            check(abs(float(dd["Age"]) - age) <= 0.11 and dd["Height"] == f"{hi // 12}′{hi % 12}″" and dd["Weight"] == f"{int(float(r['weight']))} lbs" and dd["Exp"] == ("Rookie" if r["years_exp"] == "0" else r["years_exp"]),
                  f"{name}'s bio is the roster's ({dd})")
    aj = os.path.join(ROOT, "account.js"); m = re.search(r"var SYNC = /(.+?)/;", open(aj, encoding="utf-8").read()) if os.path.exists(aj) else None
    check(bool(m) and re.match(m.group(1), "bs_favp") is None, "your players stay on this device: bs_favp is not in the account's sync list")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        await c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        s = plain or slugs[0]
        await pg.goto(f"http://127.0.0.1:{PORT}/player/{s}/", wait_until="load"); await pg.wait_for_timeout(800)
        g = await pg.evaluate("() => { var b = document.querySelector('button.pfav'), r = b.getBoundingClientRect(); return [b.getAttribute('aria-pressed'), Math.round(r.width), Math.round(r.height), r.right <= innerWidth]; }")
        await pg.tap("button.pfav"); await pg.wait_for_timeout(200); await pg.reload(wait_until="load"); await pg.wait_for_timeout(700)
        on = await pg.evaluate("document.querySelector('button.pfav').getAttribute('aria-pressed')")
        await pg.goto(f"http://127.0.0.1:{PORT}/player/", wait_until="load"); await pg.wait_for_timeout(800)
        row = await pg.evaluate("(s) => !!document.querySelector('.pmine a[href=\"/player/' + s + '/\"]')", s)
        await pg.goto(f"http://127.0.0.1:{PORT}/player/{s}/", wait_until="load"); await pg.wait_for_timeout(700); await pg.tap("button.pfav"); await pg.wait_for_timeout(200)
        off = await pg.evaluate("[document.querySelector('button.pfav').getAttribute('aria-pressed'), localStorage.getItem('bs_favp')]")
        check(g[0] == "false" and g[1] >= 44 and g[2] >= 44 and g[3] and on == "true" and row and off == ["false", "[]"] and not errs,
              f"the star: a 44px button that keeps him after a reload, puts him on the Players list, and a second tap takes him off ({g}, {on}, {row}, {off}; {errs[:1]})")
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
