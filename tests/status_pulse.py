#!/usr/bin/env python3
"""tests/status_pulse.py - the scheduled rebuild's pulse (12/4, roadmap #20 "a pulse for rebuilds that ran and left the site alone").

  1. reprice.write_pulse() leaves data/pulse.json in a clone: when, what it did, how many props / main lines moved and the bar.
  2. only_pulse() (tests/gate.py and tests/site_crawl.py): True when data/pulse.json is the clone's only change (new or edited), False
     when anything else changed too, False outside a git checkout - so a rebuild that moved nothing skips the crawl and the gate, and a
     real publish never does.
  3. /status/ (SITE, default ../site) shows "Rebuild checked ... ago: nothing to publish" with "N props or main lines had moved (3 needed
     to publish)" from a made-up pulse; "published a new build" when it copied; "refreshed /nba/ only" for the other sports; amber when the
     newest pulse is over 4 hours old; no page errors.
"""
import asyncio, datetime as dt, functools, http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tests"))
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
# ---- 1. the writer
import reprice as RP
d = tempfile.mkdtemp()
P = RP.write_pulse(d, {"started": "2026-12-04T21:20:05Z", "week": 13, "main_moves": 1, "previews_changed": ["nba"], "copied": 0}, "1 props or main lines moved (the bar is 3); /nba/ changed, so only that was copied", "changed", 3)
Q = json.load(open(os.path.join(d, "data", "pulse.json")))
check(Q == P and Q["moved"] == 1 and Q["bar"] == 3 and Q["previews"] == ["nba"] and Q["publish"] == "changed" and Q["at"].endswith("Z"), "write_pulse leaves data/pulse.json: when, moves, bar, what it refreshed")
# ---- 2. the step-aside check
import gate as G, importlib.util
def git(*a, cwd): return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
r = tempfile.mkdtemp(); git("init", "-q", cwd=r); git("config", "user.email", "t@t", cwd=r); git("config", "user.name", "t", cwd=r)
os.makedirs(os.path.join(r, "data")); open(os.path.join(r, "index.html"), "w").write("x"); git("add", "-A", cwd=r); git("commit", "-qm", "x", cwd=r)
check(not G.only_pulse(r), "nothing changed: not a pulse-only run")
open(os.path.join(r, "data", "pulse.json"), "w").write("{}")
check(G.only_pulse(r), "a new data/pulse.json alone: the crawl and the gate step aside")
git("add", "-A", cwd=r); git("commit", "-qm", "p", cwd=r); open(os.path.join(r, "data", "pulse.json"), "w").write('{"a":1}')
check(G.only_pulse(r), "an edited data/pulse.json alone: still steps aside")
open(os.path.join(r, "index.html"), "w").write("y")
check(not G.only_pulse(r), "the pulse plus a page: the crawl and the gate run")
check(not G.only_pulse(tempfile.mkdtemp()), "outside a git checkout: never steps aside")
spec = importlib.util.spec_from_file_location("sc_src", os.path.join(HERE, "tests", "site_crawl.py")); src = open(spec.origin).read()
check("def only_pulse(root)" in src and "if only_pulse(ROOT):" in src, "the crawl has the same check")
# ---- 3. /status/
st = os.path.join(SITE, "status", "index.html")
if not os.path.isfile(st): print("SKIP no /status/ page in this build"); print(f"status_pulse: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
def iso(m): return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ")
CASES = [({"v": 1, "at": iso(12), "publish": "changed", "moved": 0, "bar": 3, "copied": 0, "previews": [], "result": "x"}, "Rebuild checked 12 min ago: nothing to publish", "0 props or main lines had moved (3 needed to publish)", "ok"),
         ({"v": 1, "at": iso(40), "publish": "changed", "moved": 2, "bar": 3, "copied": 0, "previews": ["nba"], "result": "x"}, "Rebuild checked 40 min ago: refreshed /nba/ only", "2 props or main lines had moved (3 needed to publish)", "ok"),
         ({"v": 1, "at": iso(5), "publish": "changed", "moved": 14, "bar": 3, "copied": 812, "previews": [], "result": "x"}, "Rebuild checked 5 min ago: published a new build", "14 props or main lines had moved", "ok"),
         ({"v": 1, "at": iso(6 * 60), "publish": "changed", "moved": 0, "bar": 3, "copied": 0, "previews": [], "result": "x"}, "Rebuild checked 6 hours ago: nothing to publish", "", "warn")]
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for pulse, head, sub, lv in CASES:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
            body = json.dumps(pulse)
            def mk(b): return lambda route: route.fulfill(status=200, content_type="application/json", body=b)
            await ctx.route("**/data/pulse.json*", mk(body))
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            await pg.goto(f"http://127.0.0.1:{PORT}/status/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1200)
            rows = await pg.evaluate("""() => [...document.querySelectorAll('#stnow li')].map(li => ({c: li.className, b: (li.querySelector('b')||{}).textContent || '', s: (li.querySelector('small')||{}).textContent || ''}))""")
            hit = [x for x in rows if x["b"].startswith("Rebuild checked")]
            check(bool(hit) and hit[0]["b"] == head and (not sub or sub in hit[0]["s"]) and hit[0]["c"] == lv, f"/status/: '{head}'" + (f" / '{sub}'" if sub else "") + f" ({lv})" + ("" if hit and hit[0]["b"] == head else f" - got {hit[:1]}"))
            check(not errs, "no page errors " + "; ".join(errs)[:150])
            await ctx.close()
        await b.close()
asyncio.run(run()); srv.shutdown()
print(f"status_pulse: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
