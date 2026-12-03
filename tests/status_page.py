"""/status/ - the machine's health on one screen (12/2). The file the build writes about itself is complete and carries nothing but
names, times and counts; the page reads it and the price check's heartbeat, says plainly whether everything ran, turns amber or red
when a build is old or a step failed, fits a phone, and is kept out of the sitemap, the menu and search engines.
SITE=<built site> python3 tests/status_page.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, http.server, json, os, re, socket, sys, threading, time, datetime
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
p = os.path.join(SITE, "data", "build-status.json")
if not os.path.isfile(p) or not os.path.isfile(os.path.join(SITE, "status", "index.html")):
    print("SKIP this copy has no status page or no build record (a site step run on its own writes the page but not the record)"); sys.exit(0)
raw = open(p, encoding="utf-8").read(); S = json.loads(raw); page = open(os.path.join(SITE, "status", "index.html"), encoding="utf-8").read()
check(S.get("v") == 1 and S.get("week") and S.get("started") and S.get("finished") and len(S.get("steps") or []) >= 20 and S.get("legs"), f"the build's record is whole: Week {S.get('week')}, {len(S.get('steps') or [])} steps, {S.get('legs')} legs")
check(all(set(x) == {"l", "lv", "ok", "s"} and x["lv"] in ("hard", "soft", "flag") and isinstance(x["ok"], bool) for x in S["steps"]), "each step is a name, a level, a result and its seconds - nothing else")
leak = re.findall(r"(?i)secret|token|password|passwd|api[_-]?key|bearer|supabase|@[a-z0-9-]+\.[a-z]{2,}|https?://|/home/|ghp_|eyJ[A-Za-z0-9]{8}", raw)
check(not leak and len(raw) < 12000, f"the record holds no address, key, e-mail or path ({leak[:3]}; {len(raw)} bytes)")
check('<meta name="robots" content="noindex">' in page, "the page tells search engines to leave it out")
sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "sitemap.xml")) else ""
home = open(os.path.join(SITE, "index.html"), encoding="utf-8").read(); allp = open(os.path.join(SITE, "all", "index.html"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "all", "index.html")) else ""
check("/status/" not in sm and 'href="/status/"' not in home and 'href="/status/"' not in allp, "it is not in the sitemap, the menu or the list of every page")
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def load(theme="dark", patch=None, w=390):
            ctx = await b.new_context(viewport={"width": w, "height": 844}, is_mobile=w < 700, has_touch=w < 700); await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            async def route(r):
                u = r.request.url
                if not u.startswith(B): return await r.abort()
                if patch and "/data/build-status.json" in u: return await r.fulfill(status=200 if patch != "missing" else 404, content_type="application/json", body=json.dumps(patch) if patch != "missing" else "{}")
                await r.continue_()
            await pg.route("**/*", route); await pg.goto(B + "/status/", wait_until="load"); await pg.wait_for_timeout(900)
            d = await pg.evaluate("""() => { const q = s => [...document.querySelectorAll(s)]; return {lede: document.getElementById('stlede').textContent, now: q('#stnow li').map(li => [li.className, li.querySelector('b').textContent]), build: q('#stbuild li').length, steps: q('#ststeps li').length, open: document.querySelector('.stp details').open,
              data: q('#stdata li').map(li => [li.className, li.querySelector('b').textContent]), fresh: q('#stfresh li').map(li => [li.className, li.querySelector('b').textContent, (li.querySelector('small') || {}).textContent || '']), over: document.documentElement.scrollWidth - document.documentElement.clientWidth, text: document.querySelector('.stp').innerText, sum: Math.round(document.querySelector('.stp summary').getBoundingClientRect().height),
              small: Math.min(...q('.stp li b, .stp li small, .stp li span, .stp p').filter(e => e.getClientRects().length && e.textContent.trim()).map(e => parseFloat(getComputedStyle(e).fontSize)))}; }""")
            await ctx.close(); return d, errs
        for theme in ("dark", "light"):
            d, errs = await load(theme)
            check(not errs and len(d["now"]) >= 3 and d["build"] >= 3 and d["steps"] == len(S["steps"]) and not d["open"], f"[{theme}] the page reads the record: {len(d['now'])} lines up top, the build, and all {d['steps']} steps under a fold that starts shut ({errs[:1]})")
            check(d["over"] <= 0 and d["small"] >= 12 and d["sum"] >= 44 and not re.search(r"undefined|NaN|\bnull\b|Infinity", d["text"]), f"[{theme}] it fits a phone, its smallest text is {d['small']}px, the fold is {d['sum']}px tall to tap, and no empty value shows")
        fresh = dict(S, finished=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), steps=[dict(x, ok=True) for x in S["steps"]], checks="ok", fresh=[], suites=None, held=None)
        d, _ = await load(patch=fresh); first = d["now"][0]
        check(first[0] == "ok" and ("just now" in first[1] or "min ago" in first[1]), f"a build that just finished shows green and says so ({first})")
        ago = lambda h: (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        d, _ = await load(patch=dict(fresh, finished=ago(20))); q20 = d["now"][0]
        d, _ = await load(patch=dict(fresh, finished=ago(30))); q30 = d["now"][0]
        check(q20[0] == "ok" and q30[0] == "warn", f"a published build 20 hours old is still green and one 30 hours old is amber: a scheduled rebuild goes out only when prices have moved ({q20}, {q30})")
        old = dict(fresh, finished=ago(50))
        d, _ = await load(patch=old); check(d["now"][0][0] == "bad" and "days ago" in d["now"][0][1] and d["lede"] == "Something needs attention.", f"a build two days old turns red and the top line says something needs attention ({d['now'][0]})")
        soft = dict(fresh, steps=[dict(x, ok=(i != 3 or x["lv"] != "soft") and (x["l"] != next(y["l"] for y in fresh["steps"] if y["lv"] == "soft"))) for i, x in enumerate(fresh["steps"])])
        d, _ = await load(patch=soft); line = next((x for x in d["now"] if "did not finish" in x[1]), None)
        check(line is not None and line[0] == "warn" and d["lede"] == "Running, with something to look at.", f"an optional step that failed turns its line amber, names itself, and the page says there is something to look at ({line})")
        d, _ = await load(patch=dict(fresh, held=[{"page": "Game Desk KC-LA", "why": "script error"}])); line = next((x for x in d["now"] if "kept back" in x[1]), None)
        check(line is not None and line[0] == "warn" and "Game Desk KC-LA: script error" in d["text"] and d["lede"] == "Running, with something to look at.", f"a concept page the gate kept back is one amber line that names the page and the kind of problem ({line})")
        d, _ = await load(patch=fresh); check(not any("kept back" in x[1] for x in d["now"]), "with nothing kept back there is no such line")
        hard = dict(fresh, steps=[dict(x, ok=x["lv"] != "hard" or i > 0) for i, x in enumerate(fresh["steps"])], checks="failed")
        d, _ = await load(patch=hard); check(any(x[0] == "bad" for x in d["now"]) and d["lede"] == "Something needs attention.", "a required step that failed, or failed checks, turn red")
        d, errs = await load(patch="missing"); check(not errs and d["now"][0][0] == "bad" and "No build record" in d["now"][0][1], "with no record to read the page says so instead of showing a blank or an old answer")
        # 12/3: how fresh each source was (freshness.py). The record's own list is shown whole, one line each, and summed up top.
        F0 = S.get("fresh") or []
        if F0:
            d, _ = await load(); line = next((x for x in d["now"] if "data source" in x[1]), None)
            check(len(d["fresh"]) == len(F0) and line is not None and all(f[1].startswith(r["t"]) for f, r in zip(d["fresh"], F0)), f"the record's {len(F0)} sources are listed in its order and summed up in one line up top ({line})")
        else: check(False, "the build's record carries a freshness list (freshness.py, from 12/3)")
        mins = lambda m: ago(m / 60)
        okF = [{"k": "props", "t": "FanDuel player props", "d": "daily", "a": mins(60), "g": [1560, 3000]}, {"k": "board", "t": "The Leg Board's prices", "d": "x", "v": "98 of 100 match", "lv": "ok"},
               {"k": "epl", "t": "Premier League board", "d": "y", "a": mins(130), "l": 100, "lv": "ok"}, {"k": "nba", "t": "NBA board", "d": "z", "a": mins(700), "l": 600, "lv": "warn"}]
        d, _ = await load(patch=dict(fresh, fresh=okF[:3])); line = next((x for x in d["now"] if "data source" in x[1]), None)
        check(line == ["ok", "All 3 data sources are fresh"] and [f[0] for f in d["fresh"]] == ["ok"] * 3
              and d["fresh"][0][1] == "FanDuel player props · pulled 60 min ago" and d["fresh"][2][1] == "Premier League board · 100 min old when the site was built",
              f"all fresh: one green line up top, each source says how old it is ({line}; {[f[1] for f in d['fresh']]})")
        d, _ = await load(patch=dict(fresh, fresh=[dict(okF[0], a=mins(30 * 60))] + okF[1:3])); line = next((x for x in d["now"] if "data source" in x[1]), None)
        check(line and line[0] == "warn" and line[1] == "1 data source is behind" and d["fresh"][0][0] == "warn" and d["lede"] != "Everything that should have run, ran.",
              f"a daily pull 30 hours old is amber on the reader's clock and named up top ({line}, {d['fresh'][0]})")
        d, _ = await load(patch=dict(fresh, fresh=[dict(okF[0], a=mins(60 * 60))] + okF[1:])); line = next((x for x in d["now"] if "data source" in x[1]), None)
        check(line and line[0] == "bad" and line[1] == "2 data sources are stale" and d["fresh"][0][0] == "bad" and d["fresh"][3] == ["warn", "NBA board · 10 hours old when the site was built", "z"] and d["lede"] == "Something needs attention.",
              f"a pull missed twice is red and the top line says something needs attention; a board the build found 10 hours old keeps its amber ({line}, {d['fresh'][3]})")
        d, _ = await load(patch=dict(fresh, fresh=[dict(okF[0], m="warn", n="that run stopped before this tab")])); f0 = d["fresh"][0]
        check(f0[0] == "warn" and f0[2] == "daily · that run stopped before this tab", f"a tab the newest pull skipped is held at amber however recent its own stamp, and says why ({f0})")
        d2, _ = await load(patch=dict(fresh, fresh=[dict(okF[0], n="never shown when green")])); check("never shown" not in d2["text"], "an explanation is shown only when its line is not green")
        up = {"k": "unpriced", "t": "FanDuel players the site does not price", "d": "x", "v": "2 with yards or catch props: New Starter (NO), Rookie Tight End", "lv": "warn"}
        d, _ = await load(patch=dict(fresh, fresh=okF[:3] + [up])); line = next((x for x in d["now"] if "not priced" in x[1]), None); sumv = next((x for x in d["now"] if "data source" in x[1]), None)
        check(line == ["warn", "2 FanDuel players are not priced: New Starter (NO), Rookie Tight End"] and sumv == ["ok", "All 3 data sources are fresh"],
              f"players FanDuel prices and the site cannot get an amber line of their own up top, named; the freshness line does not count them as stale ({line}, {sumv})")
        d, _ = await load(w=1280); check(d["over"] <= 0, "nothing runs off a wide screen")
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
