"""/mismatches/ - the Mismatch Board (owner 11/30 9:11 AM). Checks, on the built site, on a phone and a desktop: the four sections are
there in order (Quiet overs, Buy low, Hyped, Fade it), each record shows a hit rate against FanDuel's price, every listed leg has a
price and a + Slip button that puts its key in this week's slip (and takes it out again), a hyped leg shows its priced-in bar, nothing is
wider than the screen, and no script errors. Leg keys must match the builder's (player|market|rounded line).
  [SITE=<built site dir>] python3 tests/mismatch_page.py
"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

SITE = os.environ.get("SITE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
PORT = 8934
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + msg)

D = json.load(open(os.path.join(OUT, "mismatch.json")))
B = json.load(open(os.path.join(OUT, "builder_data.json")))
import math
bkeys = {f"{l['pl']}|{l['m']}|{int(math.floor((l['ln'] or 1) + 0.5))}" for l in B["legs"]}
listed = [x for s in ("buy", "quiet", "hyped", "fade") for x in D[s]]
check(all(x["k"] in bkeys for x in listed), f"every leg on the board is a builder leg ({len(listed)} legs; strays {[x['k'] for x in listed if x['k'] not in bkeys][:3]})")
check(all(x["m"] not in ("Rushing Yards", "Passing Yards") for x in D["buy"] + D["quiet"]), "no rushing- or passing-yards over is backed (they lost even with an edge)")
check(not ({x["k"] for x in D["hyped"]} & {x["k"] for x in D["buy"] + D["quiet"]}), "a leg the board backs is not also listed as hype")


def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in ((390, 844), (1280, 900)):
            c = b.new_context(viewport={"width": w, "height": h}, service_workers="block")
            c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
            pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(f"http://127.0.0.1:{PORT}/mismatches/", wait_until="load"); pg.wait_for_timeout(700)
            ids = pg.evaluate("Array.from(document.querySelectorAll('section.mm')).map(function(s){ return s.id; })")
            check(ids == ["quiet", "buy", "hyped", "fade"], f"[{w}] the sections in order: {ids}")
            recs = pg.evaluate("Array.from(document.querySelectorAll('section.mm .rec')).map(function(r){ return r.textContent.replace(/\\s+/g, ' ').trim(); })")
            check(recs and all(("FanDuel priced" in r) or ("No graded" in r) for r in recs), f"[{w}] each record reads against FanDuel's price ({recs[0][:70] if recs else ''})")
            rows = pg.evaluate("Array.from(document.querySelectorAll('section.mm .rows li')).map(function(li){ var a = li.querySelector('.add'); return {k: a && a.getAttribute('data-k'), px: (li.querySelector('.px b') || {}).textContent || ''}; })")
            check(len(rows) == len(listed) and all(r["k"] and r["px"] for r in rows), f"[{w}] {len(rows)} rows, each with a price and a + Slip button")
            if rows:
                k = rows[0]["k"]
                pg.click(f'section.mm .add[data-k="{k}"]'); pg.wait_for_timeout(200)
                on = pg.evaluate(f"(function(){{ try {{ return JSON.parse(localStorage.getItem('bs_slipk_w{D['week']}') || '[]'); }} catch(e){{ return []; }} }})()")
                pr = pg.get_attribute(f'section.mm .add[data-k="{k}"]', "aria-pressed")
                pg.click(f'section.mm .add[data-k="{k}"]'); pg.wait_for_timeout(200)
                off = pg.evaluate(f"(function(){{ try {{ return JSON.parse(localStorage.getItem('bs_slipk_w{D['week']}') || '[]'); }} catch(e){{ return []; }} }})()")
                check(k in on and pr == "true" and k not in off, f"[{w}] + Slip adds {k} to this week's slip and a second tap takes it out")
            if D["hyped"]:
                check(pg.locator("section#hyped .pi i").count() == len(D["hyped"]), f"[{w}] each hyped leg has its priced-in bar")
            # 11/30 11:39 AM: Share the board draws the whole board as one picture
            pg.click(".mmw .share"); pg.wait_for_timeout(900)
            g = pg.evaluate("(function(){ var im = document.querySelector('.mmov img'); if(!im) return null; var c = window.bsMismatchDraw && window.bsMismatchDraw(); return {src: (im.src || '').slice(0, 22), w: c && c.width, h: c && c.height, btn: !!document.querySelector('.mmov [data-a=share]')}; })()")
            rowsN = sum(min(len(D[s_]), k_) for s_, k_ in (("quiet", 6), ("buy", 5), ("hyped", 10), ("fade", 4)))
            check(g and g["src"].startswith("data:image/png") and g["w"] == 1080 and g["h"] >= 400 + 74 * rowsN and g["btn"], f"[{w}] Share the board opens a 1080-wide picture of the whole board with a Share image button ({g})")
            pg.click(".mmov [data-a=close]"); pg.wait_for_timeout(200)
            over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(over <= 0, f"[{w}] nothing wider than the screen ({over}px over)")
            check(not errs, f"[{w}] no script errors {errs[:2]}")
            c.close()
        b.close()
    srv.shutdown()


main()
print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
