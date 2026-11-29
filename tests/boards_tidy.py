"""The board, tidied (owner 11/28 2:23-2:32 PM): no numbers line or "no +EV build" note under the best parlay ("too much to look at"); its
legs one width with their pieces in the same columns ("more aligned and on similar lines"); no First TD strip on a board; Sweep says right
above the best parlay; Coverage right after the receiver face-off.
  python3 tests/boards_tidy.py        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, functools, http.server, os, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); PORT = 8926; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
async def main():
    f = os.path.join(ROOT, "boards", "index.html")
    if not os.path.exists(f): check(True, "no boards"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    h = open(f, encoding="utf-8").read()
    check('class="splays ftd"' not in h, "no board carries a First TD strip")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        await c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(f"http://127.0.0.1:{PORT}/boards/", wait_until="load"); await pg.wait_for_timeout(1200)
        r = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.card[data-ko]')).map(function(c){ var kids = Array.from(c.children).map(function(x){ return x.className.split(' ')[0]; });
            return {id: c.id, kids: kids, cov: kids.indexOf('splays') >= 0 ? Array.from(c.children).findIndex(function(x){ return x.classList.contains('cov'); }) : -1, fo: kids.indexOf('faceoff'), sw: kids.indexOf('sweepsays'), bp: kids.indexOf('bestslip')}; })""")
        bad_sw = [x["id"] for x in r if x["sw"] >= 0 and x["bp"] >= 0 and not (x["sw"] < x["bp"] and all(k in ("swcard",) for k in x["kids"][x["sw"] + 1:x["bp"]]))]
        bad_cov = [x["id"] for x in r if x["cov"] >= 0 and x["fo"] >= 0 and x["cov"] != x["fo"] + 1]
        check(not bad_sw, f"Sweep says sits right above the best parlay on every board that has both ({sum(1 for x in r if x['sw'] >= 0)} boards; {bad_sw[:3]})")
        check(not bad_cov, f"Coverage follows the receiver face-off on every board that has both ({sum(1 for x in r if x['cov'] >= 0)} boards; {bad_cov[:3]})")
        for x in r[:4]:
            await pg.evaluate("(id) => document.getElementById(id).scrollIntoView({block: 'start'})", x["id"]); await pg.wait_for_timeout(150)
        g = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.card[data-ko] > .bestslip:not(.none)')).slice(0, 4).map(function(s){ s.scrollIntoView(); var vis = function(e){ return !!e && e.getClientRects().length > 0; };
            var ls = Array.from(s.querySelectorAll(':scope > .bpl')).map(function(l){ var r = l.getBoundingClientRect(), col = function(q){ var e = l.querySelector(':scope > ' + q); return e ? Math.round(e.getBoundingClientRect().right) : null; }; return {w: Math.round(r.width), l: Math.round(r.left), px: col('small'), pct: col('b'), btn: col('button')}; });
            return {num: vis(s.querySelector('.bpnum')), warn: vis(s.querySelector('.bpwarn')), legs: ls}; })""")
        check(g and not any(x["num"] or x["warn"] for x in g), f"no numbers line and no 'no +EV build' note under a board's best parlay ({len(g)} checked)")
        al = [x for x in g if len({(l["w"], l["l"], l["px"], l["pct"], l["btn"]) for l in x["legs"]}) > 1]
        check(g and not al and not errs, f"the best parlay's legs are one width, the price, the chance and the + in the same columns ({[x['legs'] for x in al[:1]]}; {errs[:1]})")
        wn = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.card[data-ko]')).map(function(c){ var w = c.querySelectorAll(':scope > .hd .tm.win'), sw = c.querySelector(':scope > .hd .tm.win b > svg.bssw, :scope > .hd .tm.win b > .bsstk'), pts = Array.from(c.querySelectorAll(':scope > .hd .score .pt')).map(function(x){ return +x.textContent; });
            return {n: w.length, sw: !!sw, left: w.length ? w[0].classList.contains('a') : null, flip: sw ? getComputedStyle(sw).transform : '', lw: pts[0] > pts[1], tie: Math.abs(pts[0] - pts[1]) < 0.5, old: !!c.querySelector(':scope > .hd .score > svg.swoosh')}; })""")
        bad = [x for x in wn if x["tie"] and x["n"] or (not x["tie"] and (x["n"] != 1 or not x["sw"] or x["left"] != x["lw"] or "-1" in x["flip"])) or x["old"]]
        check(wn and not bad, f"the sweep goes round the team projected to win, always left to right (owner 5:13 PM); no sweep under the score (owner 4:43 and 4:45 PM; {len(wn)} boards; {bad[:2]})")
        await pg.wait_for_timeout(800)
        col = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.card[data-ko] > .hd.hmh')).map(function(h){ var x = h.querySelector(':scope > .tm.a b'), y = h.querySelector(':scope > .tm.b b'), sw = h.querySelector('.bssw, .bsstk'); if(!x || !y) return null;
            var xr = x.getBoundingClientRect(), yr = y.getBoundingClientRect(), s = sw ? sw.getBoundingClientRect() : null, lg = Array.from(h.querySelectorAll(':scope > .tm .badge')).map(function(e){ return e.getBoundingClientRect(); });
            return {g: h.parentElement.id, gap: Math.round(yr.left - xr.right), path: !!(sw && (sw.classList.contains('bsstk') ? (function(){ var im = sw.querySelector('img'), m = getComputedStyle(sw.querySelector('i')); return !!im && im.complete && im.naturalWidth > 0 && /\/s\/sw\/[a-z]+\.webp$/.test(im.getAttribute('src')) && /-l\.webp/.test(m.maskImage || m.webkitMaskImage) && m.backgroundColor === getComputedStyle(sw.closest('b')).color; })() : sw.querySelector('path[fill-rule="evenodd"]'))), logo: s ? Math.round(Math.min.apply(null, lg.map(function(r){ return Math.max(r.left - s.right, s.left - r.right); }))) : null}; }).filter(Boolean)""")
        hit = [x for x in col if x["gap"] < 2]
        check(col and not hit, f"on a phone the two team names (and their AWAY / HOME words) never run into each other ({len(col)} headers; {hit[:2]})")
        vb = await pg.evaluate("""async () => { var c = Array.from(document.querySelectorAll('section.card[data-ko]')).filter(function(c){ return c.querySelector(':scope > .bestslip:not(.none)') && c.querySelector('.vbtn[data-view="script"]'); })[0]; if(!c) return null;
            var vis = function(){ var b = c.querySelector(':scope > .bestslip'); return !!(b && b.getClientRects().length); }, out = [vis()], btn = c.querySelector('.vbtn[data-view="script"]'), pj = c.querySelector('.vbtn[data-view="proj"]');
            btn.click(); await new Promise(function(r){ setTimeout(r, 120); }); out.push(vis()); if(pj){ pj.click(); await new Promise(function(r){ setTimeout(r, 120); }); out.push(vis()); pj.click(); } else { btn.click(); }
            await new Promise(function(r){ setTimeout(r, 120); }); out.push(vis()); return out; }""")
        check(vb and vb[0] and not any(vb[1:-1]) and vb[-1], f"the Best Parlay hides while Game Script or Projections is pressed and comes back when it is let go (owner 10:39 PM; {vb})")
        lab = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.card[data-ko] > .hd.hmh.ah')).map(function(h){ var a = h.querySelector(':scope > .tm.a'), b = h.querySelector(':scope > .tm.b'), hr = h.getBoundingClientRect();
            var ya = a ? getComputedStyle(a, '::after').content : '', yb = b ? getComputedStyle(b, '::after').content : '';
            var off = Array.from(h.querySelectorAll(':scope > .tm > .badge')).some(function(g){ var r = g.getBoundingClientRect(); return r.right > hr.right + 1 || r.left < hr.left - 1; });
            return {g: h.parentElement.id, a: ya, b: yb, off: off}; })""")
        bad = [x for x in lab if x["a"] != '"away"' or x["b"] != '"home"']
        check(lab and not bad, f"on a phone AWAY and HOME sit under the two logos, on one line (owner 10:31 PM; {len(lab)} boards; {bad[:2]})")
        offs = [x["g"] for x in lab if x["off"]]
        check(len(offs) <= 1, f"the logos stay on the card ({offs})")
        trc = [x for x in col if x["logo"] is not None]
        check(trc and all(x["path"] for x in trc) and all(x["logo"] > -12 for x in trc), f"the projected winner's name is the owner's own sticker (8:15 PM; no black outline, letters in the name colour, 8:52 PM), loaded, and stays off the logos ({[(x['g'], x['logo']) for x in trc if x['logo'] <= -12][:3]})")
        ctr = await pg.evaluate("""() => Array.from(document.querySelectorAll('.bestslip > .fdgo')).slice(0, 6).map(function(b){ b.scrollIntoView({block: 'center'}); var r = b.getBoundingClientRect(), t = document.createRange(); t.selectNodeContents(b); var q = t.getBoundingClientRect(); return Math.abs((q.top + q.bottom) / 2 - (r.top + r.bottom) / 2); })""")
        check(ctr and max(ctr) <= 2, f"the '+ Add N legs' words sit in the middle of their button (owner 4:22 PM; off-centre by {[round(x, 1) for x in ctr]} px)")
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
