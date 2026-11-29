"""Parlay Builder: games in play sink under the ones still to come (owner 11/29 2:03 PM: "Once a game starts, on the parlay builder can
we make those game cards go down to the bottom of the screen and just leave upcoming games on the top").

The page clock is set to thirty minutes after the week's first kickoff that has games still to come after it. Checks, on a 390px phone,
both themes: every card above the "In progress" heading is a game that has not kicked off, every card between the heading and the
finals' fold has kicked off, kickoff order is kept within each group, the heading counts them; before any kickoff there is no heading.
Port 8931."""
import asyncio, functools, http.server, json, os, sys, threading
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
PORT = 8931; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
SD = json.load(open(os.path.join(ROOT, "b", "slip.json"))); KO = {g: k for g, k in (SD.get("ko") or {}).items() if k}
kos = sorted(set(KO.values()))
T1 = next((k for k in kos if any(x > k for x in kos)), None)
CLOCK = "(function(){var T=+(sessionStorage.getItem('t_now')||0);if(!T)return;var R=Date.now,S=R();Date.now=function(){return T+(R()-S)};})();"
READ = """() => { var w = document.getElementById('games'), out = [], sec = 'up';
  [].forEach.call(w.children, function(e){ if(e.matches('h3.ginp')){ sec = 'in'; out.push({h: e.textContent.replace(/\\s+/g, ' ').trim()}); return; } if(e.matches('details.gdone')){ sec = 'done'; return; } if(e.matches('.gcard')) out.push({gid: e.id.replace(/^g-/, ''), sec: sec}); });
  return out; }"""
async def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if T1 is None:
        check(True, "one kickoff time this week: nothing to sort"); srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); return
    async with async_playwright() as p:
        b = await p.chromium.launch()
        T = None
        for theme in ("dark", "light"):
            for at, label in ((kos[0] - 3600e3, "an hour before the week's first kickoff"), (None, "thirty minutes after a kickoff")):
                if at is None:
                    if T is None: check(True, f"[{theme}] no kickoff with games still to come after it among the cards: nothing to sort"); continue
                    at = T + 30 * 60e3
                ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=theme, service_workers="block")
                await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}');sessionStorage.setItem('t_now','{int(at)}');}}catch(e){{}}" + CLOCK)
                async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
                await ctx.route("**/*", gate)
                pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
                await pg.goto(f"http://127.0.0.1:{PORT}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(2500)
                rows = await pg.evaluate(READ); cards = [r for r in rows if "gid" in r]; heads = [r["h"] for r in rows if "h" in r]
                up = [c["gid"] for c in cards if c["sec"] == "up"]; inp = [c["gid"] for c in cards if c["sec"] == "in"]
                want_in = sorted([g for g in KO if KO[g] <= at and KO[g] + 4.5 * 3600e3 > at and any(c["gid"] == g for c in cards)], key=lambda g: KO[g])
                good = all(KO.get(g, 0) > at for g in up) and all(KO.get(g, 0) <= at for g in inp) and [KO[g] for g in up] == sorted(KO[g] for g in up) and [KO[g] for g in inp] == sorted(KO[g] for g in inp)
                if label.startswith("thirty"):
                    check(good and up and inp and len(heads) == 1 and heads[0].startswith("In progress") and str(len(inp)) in heads[0] and rows.index({"h": heads[0]}) == len(up) and not errs,
                          f"[{theme}] {label}: {len(up)} games to come on top, then 'In progress' with {len(inp)} under it ({heads}; {errs[:1]})")
                else:
                    # the games the page has not folded away as finals, in kickoff order: the first kickoff with a later one still to come
                    ks = sorted(set(KO[c["gid"]] for c in cards if c["sec"] == "up" and c["gid"] in KO)); T = next((k for k in ks if any(x > k for x in ks)), None)
                    check(good and not inp and not heads and not errs, f"[{theme}] {label}: every game in kickoff order, no 'In progress' heading ({len(up)} games; {errs[:1]})")
                await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
