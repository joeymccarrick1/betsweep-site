"""Red zone on the Live page (owner 11/29 1:57 PM: "On the live page can we have a banner or flag when there's a team in the red zone?").

A game in progress with a team inside the 20 (ESPN's situation.isRedZone) gets a red strip at the top of the page naming the team with
the ball and the down and distance, linked to the game, and a red banner over the game's own card: "<team> in the red zone", the down and
distance, and how many touchdown legs on the card are still live. Out of the red zone: no strip, no banner. A little football sits beside
the team with the ball (owner 11/29 3:56 PM).
Touchdown (owner 11/29 1:59 PM: "can we add an animation or something for a little when a touchdown happens on the live page?"): the
score going up by 7 between two updates shows a celebration over the card in the team's colors and a toast at the top, both gone after
about four seconds; a field goal (+3) shows nothing.

Runs in any week: a game is taken from the page's own data, its final is taken out, the page clock is set to forty minutes after its
kickoff, and ESPN, the change feed and the account service are faked or cut off.
  python3 tests/live_rz.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, glob, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8930; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
_ref = re.search(r"/live/(data-[0-9a-f]+\.js)", open(os.path.join(ROOT, "live", "index.html")).read())
SRC = open(os.path.join(ROOT, "live", _ref.group(1)) if _ref else glob.glob(os.path.join(ROOT, "live", "data-*.js"))[0]).read(); _m = re.match(r"\s*window\.__LV\s*=\s*", SRC); D0 = json.loads(SRC[_m.end():].rstrip().rstrip(";"))
import lvdata as _lvd; D0.setdefault("extra", _lvd.extra(ROOT))   # 12/3: the untracked legs are in a second file
D = json.loads(json.dumps(D0)); D["fb"] = {}
for _g in D["games"]: _g.pop("fin", None)
BODY = "window.__LV = " + json.dumps(D, separators=(",", ":")) + ";"
ESPN = {"LA": "LAR", "WAS": "WSH"}
GS = sorted([g for g in D["games"] if g.get("ko") and (g.get("info") or {}).get("home") in (g["a"], g["b"])], key=lambda g: g["ko"])
G = GS[0]; HOME = G["info"]["home"]; AWAY = G["b"] if G["a"] == HOME else G["a"]
CLOCK = "(function(){var T=+(localStorage.getItem('t_now')||0);if(!T)return;var R=Date.now;var S=R();Date.now=function(){return T+(R()-S)};})();"

AWS = {"v": 17}   # the away score the faked feed gives (a test bumps it between two updates)
NOPOSS = {"v": False}   # ESPN leaves possession out between plays: the football stays with the last team it named
def scoreboard(rz):
    si = {"possession": "1", "isRedZone": True, "downDistanceText": f"2nd & 4 at {ESPN.get(HOME, HOME)} 12"} if rz else {"possession": "1", "isRedZone": False, "downDistanceText": f"2nd & 4 at {ESPN.get(AWAY, AWAY)} 40"}
    return {"events": [{"id": "401", "status": {"period": 2, "displayClock": "8:12", "type": {"state": "in", "completed": False, "shortDetail": "8:12 - 2nd"}},
                        "competitions": [{"competitors": [{"homeAway": "home", "team": {"abbreviation": ESPN.get(HOME, HOME), "id": "2"}, "score": "13"},
                                                           {"homeAway": "away", "team": {"abbreviation": ESPN.get(AWAY, AWAY), "id": "1"}, "score": str(AWS["v"])}], "situation": ({} if NOPOSS["v"] else si)}]}]}

READ = """(gid) => { var strip = document.querySelector('.lvrz'), card = document.getElementById('lv-' + gid), ban = card && card.querySelector(':scope > .rzban'), r = strip ? strip.getBoundingClientRect() : null;
  return {strip: strip ? {txt: strip.textContent.replace(/\\s+/g, ' ').trim(), href: (strip.querySelector('a') || {getAttribute: function(){ return null; }}).getAttribute('href'), team: (strip.querySelector('a [data-hm]') || {getAttribute: function(){ return null; }}).getAttribute('data-hm'),
            fits: r.left >= 0 && r.right <= innerWidth + 0.5, bg: getComputedStyle(strip).backgroundColor} : null,
          ban: ban ? {txt: ban.textContent.replace(/\\s+/g, ' ').trim(), first: card.firstElementChild === ban, h: Math.round(ban.getBoundingClientRect().height)} : null, inrz: !!(card && card.classList.contains('inrz')),
          over: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }"""

async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"   game {G['gid']}: {AWAY} at {HOME}, {AWAY} with the ball")
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("light", "dark"):
            for rz in (True, False):
                ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme=theme)
                await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}');localStorage.setItem('t_now','{int(G['ko'] + 40 * 60e3)}');}}catch(e){{}}" + CLOCK)
                async def on_espn(route, request, rz=rz): await route.fulfill(status=200, content_type="application/json", body=json.dumps({"boxscore": {"players": []}} if "summary" in request.url else scoreboard(rz)))
                async def on_feed(route, request): await route.fulfill(status=200, content_type="application/json", body=json.dumps({"events": []} if "changes.json" in request.url else {}))
                async def on_data(route, request): await route.fulfill(status=200, content_type="application/javascript", body=BODY)
                await ctx.route("**/*espn.com/**", on_espn); await ctx.route("**/raw.githubusercontent.com/**", on_feed); await ctx.route("**/data/price-moves.json", on_feed); await ctx.route("**/*supabase*/**", lambda r: r.abort()); await ctx.route("**/live/data-*.js", on_data)
                pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
                await pg.goto(f"http://127.0.0.1:{PORT}/live/", wait_until="domcontentloaded"); await pg.wait_for_timeout(4200)
                s = await pg.evaluate(READ, G["gid"])
                if rz:
                    st, bn = s["strip"] or {}, s["ban"] or {}
                    # 11/29 6:07 PM: "I don't think we need the red zone tracker that you put on there that shows all the games" - the strip is gone, the card banner stays
                    check(not s["strip"] and s["over"] <= 0 and not errs, f"[{theme}] {AWAY} at the 12: no red-zone strip at the top of the page ({errs[:1]})")
                    pb = await pg.evaluate("(gid) => { var c = document.getElementById('lv-' + gid), b = c && c.querySelectorAll('.ghd2 .pball'); return b ? [b.length, b[0] ? b[0].getAttribute('aria-label') : '', b[0] ? Math.round(b[0].getBoundingClientRect().width) : 0] : null; }", G["gid"])
                    check(pb and pb[0] == 1 and pb[1] == f"{AWAY} has the ball" and pb[2] >= 14, f"[{theme}]   a little football marks {AWAY} as the team with the ball ({pb})")
                    check(bool(bn) and bn["first"] and f"{AWAY} in the red zone" in bn["txt"] and "2nd & 4" in bn["txt"] and s["inrz"] and 24 <= bn["h"] <= 60,
                          f"[{theme}]   the game's card carries a red banner over its header ({bn.get('txt')!r}, {bn.get('h')}px)")
                    if len(sys.argv) > 1: await pg.screenshot(path=os.path.join(sys.argv[1], f"live_rz_{theme}.png"))
                    NOPOSS["v"] = True; await pg.evaluate("window.BSLive && BSLive.refresh && BSLive.refresh()"); await pg.wait_for_timeout(1500)
                    pb2 = await pg.evaluate("(gid) => { var c = document.getElementById('lv-' + gid), b = c && c.querySelectorAll('.ghd2 .pball'); return b ? [b.length, b[0] ? b[0].getAttribute('aria-label') : ''] : null; }", G["gid"])
                    check(pb2 == [1, f"{AWAY} has the ball"], f"[{theme}]   when the feed leaves possession out for a moment the football stays with {AWAY} ({pb2})")
                    NOPOSS["v"] = False
                    # a touchdown: 17 -> 24 between two updates; then a field goal: 24 -> 27
                    AWS["v"] = 24; await pg.evaluate("window.BSLive && BSLive.refresh && BSLive.refresh()"); await pg.wait_for_timeout(1800)
                    t = await pg.evaluate("(gid) => { var c = document.querySelector('#lv-' + gid + ' > .tdcel'), t = document.getElementById('tdtoast'); return {cel: c ? c.textContent.replace(/\\s+/g, ' ').trim() : null, toast: t && t.classList.contains('on') ? t.textContent.replace(/\\s+/g, ' ').trim() : null, top: t ? Math.round(t.getBoundingClientRect().top) : null}; }", G["gid"])
                    check(t["cel"] and "Touchdown" in t["cel"] and t["toast"] and f"Touchdown {AWAY}" in t["toast"] and "24" in t["toast"] and t["top"] is not None and 0 <= t["top"] < 80 and not errs,
                          f"[{theme}] {AWAY} 17 -> 24: the card celebrates and a toast drops in at the top ({t['toast']!r}; {errs[:1]})")
                    if len(sys.argv) > 1: await pg.screenshot(path=os.path.join(sys.argv[1], f"live_td_{theme}.png"))
                    await pg.wait_for_timeout(5000); t2 = await pg.evaluate("(gid) => [!!document.querySelector('#lv-' + gid + ' > .tdcel'), !!(document.getElementById('tdtoast') || {classList: {contains: function(){ return false; }}}).classList.contains('on')]", G["gid"])
                    check(t2 == [False, False], f"[{theme}]   both are gone after about four seconds ({t2})")
                    AWS["v"] = 27; await pg.evaluate("window.BSLive && BSLive.refresh && BSLive.refresh()"); await pg.wait_for_timeout(1800)
                    t3 = await pg.evaluate("(gid) => !!document.querySelector('#lv-' + gid + ' > .tdcel')", G["gid"])
                    check(not t3, f"[{theme}]   a field goal (24 -> 27) shows nothing")
                    AWS["v"] = 17
                else:
                    check(not s["strip"] and not s["ban"] and not s["inrz"] and not errs, f"[{theme}] {AWAY} at its own 40: no strip, no banner ({errs[:1]})")
                await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
