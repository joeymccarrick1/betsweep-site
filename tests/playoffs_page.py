#!/usr/bin/env python3
"""tests/playoffs_page.py - /playoffs/ fantasy playoff schedule (12/4, brief #11 "playoff schedule").

Data: 32 teams; every team's Weeks 14-18 opponents agree with in/games.csv (when it is beside the tests); each position's number for a
defense is (the strength-of-schedule factor mix - 1) x 100 from out/sos_debug.json (QB pass yds; RB 60% rush + 40% rec yds; WR / TE rec
yds); listed players are projected above zero this week.
Page (390 px phone): 32 rows, ranked by the window's average (a bye counts zero), soft green / tough red past 5%, the position and window
switches re-sort and keep themselves in the address, the table fits the screen, no page errors. Serves SITE (default ../site) itself.
"""
import os, sys, json, re, csv, socket, threading, functools, http.server, asyncio
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
p = os.path.join(ROOT, "playoffs", "index.html")
if not os.path.isfile(p): print("SKIP no /playoffs/ page in this build"); sys.exit(0)
html = open(p, encoding="utf-8").read()
D = json.loads(re.search(r"window\.__PO = (\{.*?\});</script>", html, re.S).group(1))
check(len(D["teams"]) == 32 and set(D["ease"]) == {"QB", "RB", "WR", "TE"}, f"data: {len(D['teams'])} teams, four positions")
G = os.path.join(HERE, "in", "games.csv")
if os.path.exists(G):
    want = {}
    for g in csv.DictReader(open(G, newline="")):
        if g["season"] == "2026" and g["game_type"] == "REG" and 14 <= int(g["week"]) <= 18:
            want.setdefault(g["away_team"], {})[g["week"]] = [g["home_team"], 0]; want.setdefault(g["home_team"], {})[g["week"]] = [g["away_team"], 1]
    check(want == D["sched"], "Weeks 14-18 opponents and home / away match the schedule")
S = os.path.join(HERE, "out", "sos_debug.json")
if os.path.exists(S):
    F = json.load(open(S))["factors"]; MIX = {"QB": {"QB_pass_yds": 1}, "RB": {"RB_rush_yds": .6, "RB_rec_yds": .4}, "WR": {"WR_rec_yds": 1}, "TE": {"TE_rec_yds": 1}}
    bad = [(pos, t) for pos, mix in MIX.items() for t in D["teams"] if abs(D["ease"][pos][t] - round(100 * (sum(w * F[st]["b"].get(t, 1) for st, w in mix.items()) - 1), 1)) > 1e-9]
    check(not bad, "every number is the factor mix from the strength-of-schedule step" + (f" - {bad[:3]}" if bad else ""))
check(all(p_[2] > 0 for pos in D["top"].values() for ps in pos.values() for p_ in ps), "listed players are projected above zero this week")
def avg(pos, t, win): s = D["sched"].get(t, {}); return sum(D["ease"][pos].get(s[str(w)][0], 0) if str(w) in s else 0 for w in win) / len(win)
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}"
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE + "/playoffs/", wait_until="domcontentloaded"); await pg.wait_for_timeout(500)
        rows = await pg.locator("#pot tbody tr").count(); check(rows == 32, f"32 rows ({rows})")
        teams = [t.strip() for t in await pg.locator("#pot tbody td.t b").all_inner_texts()]
        exp = sorted(D["teams"], key=lambda t: -avg("RB", t, (15, 16, 17)))
        check([round(avg("RB", t, (15, 16, 17)), 6) for t in teams] == [round(avg("RB", t, (15, 16, 17)), 6) for t in exp], "RB, Weeks 15-17 by default, softest first")
        cls = await pg.evaluate("""() => [...document.querySelectorAll('#pot td.w i')].map(i => [i.className, i.textContent])""")
        check(all((c == "soft") == (t.startswith("+") and int(t[1:-1]) >= 5) for c, t in cls if t[:1] in "+") and cls, "green only for 5%+ softer")
        await pg.locator('#posw button[data-p="WR"]').click(); await pg.locator('#winw button[data-w="16-17-18"]').click(); await pg.wait_for_timeout(150)
        teams = [t.strip() for t in await pg.locator("#pot tbody td.t b").all_inner_texts()]
        check([round(avg("WR", t, (16, 17, 18)), 6) for t in teams] == sorted([round(avg("WR", t, (16, 17, 18)), 6) for t in D["teams"]], reverse=True), "WR, Weeks 16-18 re-sorts")
        check((await pg.locator("#pot thead th").all_inner_texts())[2:5] == ["WK 16", "WK 17", "WK 18"] or (await pg.locator("#pot thead th").all_inner_texts())[2:5] == ["Wk 16", "Wk 17", "Wk 18"], "the columns follow the window")
        await pg.reload(); await pg.wait_for_timeout(400)
        check(await pg.locator('#posw button[aria-pressed="true"]').get_attribute("data-p") == "WR" and await pg.locator('#winw button[aria-pressed="true"]').get_attribute("data-w") == "16-17-18", "the address keeps the position and the window")
        check(await pg.evaluate("document.documentElement.scrollWidth") <= 390, "no sideways scroll at 390 px")
        tw = await pg.evaluate("document.getElementById('pot').getBoundingClientRect().right"); check(tw <= 390, f"the table fits the phone ({tw:.0f} px)")
        check(not errs, "no page errors " + "; ".join(errs)[:200])
        await b.close()
asyncio.run(run()); srv.shutdown()
print(f"playoffs_page: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
