"""player_hitrate.py - the per-line hit-rate chart on player pages (build_players.py ladder_chart).

Read from the built pages, no model code:
  - every bar agrees with the props table under it: the same "h/g" as the line's "This season" cell, the bar's height h/g, the tick
    at the chance the FanDuel price in that row implies
  - a bar is marked (green + the mark) exactly when his share is five points or more above the price
  - the caption names a line only when the gap is ten points or more, and then the widest one; its numbers are that bar's
  - no chart with under three lines or under four games; none for unders or touchdowns
  - on a phone (360 and 390px) the chart does not make the page scroll sideways and no label is cut; desktop keeps it under 600px
  SITE=<built site> python3 tests/player_hitrate.py
"""
import asyncio, functools, glob, html, http.server, os, re, socket, sys, threading
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else:
        BAD.append(what)
        if len(BAD) <= 12: print("  FAIL", what)
def imp(a):
    a = a.replace("−", "-").replace("+", ""); o = float(a); return 100 / (o + 100) if o > 0 else -o / (-o + 100)

pages = sorted(glob.glob(os.path.join(SITE, "player", "*", "index.html"))); withc = []; nfig = nbar = 0
for f in pages:
    h = open(f, encoding="utf-8").read(); slug = os.path.basename(os.path.dirname(f))
    for det in re.findall(r'<details class="pg".*?</details>', h, flags=re.S):
        figs = re.findall(r'<figure class="hrl">.*?</figure>', det, flags=re.S)
        gname = re.search(r'<b class="gt">(.*?)</b>', det).group(1)
        # the table: market header rows, then line rows
        rows = {}; cur = None
        for tr in re.findall(r'<tr.*?</tr>', det, flags=re.S):
            if tr.startswith('<tr class="mk"'):
                cur = html.unescape(re.sub(r'<[^>]+>', '|', tr)).strip('|').split('|')[0].split(' · ')[0].strip(); rows[cur] = []; continue
            m = re.search(r'<td class="ln">(.*?)</td>.*?FD ([+\-−]?\d+)<.*?<td class="hr"[^>]*>(.*?)</td>', tr, flags=re.S)
            if m and cur: rows[cur].append((html.unescape(m.group(1)), m.group(2), re.sub(r'<[^>]+>', '', m.group(3))))
        if gname in ("Touchdowns", "Unders"): ck(not figs, f"{slug}: no chart in {gname}"); continue
        if figs: withc.append(slug)
        seen = set()
        for fg in figs:
            nfig += 1
            unit = html.unescape(re.search(r'<span class="mk">(.*?) · ', fg).group(1)).lower()
            mk = next((k for k in rows if k not in seen and (k.lower() == unit or {"catches": "receptions"}.get(unit) == k.lower())), None)
            ck(mk is not None, f"{slug}: the chart '{unit}' has its market in the table ({list(rows)})")
            if not mk: continue
            seen.add(mk); tab = {a: (o, hr) for a, o, hr in rows[mk]}
            bars = re.findall(r'<li class="(ov|un)" title="([^"]*)"><span class="v">(\d+)/(\d+)</span><span class="c"><span class="b" style="height:([\d.]+)%"></span><i class="t" style="bottom:([\d.]+)%"></i></span><span class="k">(.*?)</span><span class="o">(.*?)</span></li>', fg)
            ck(3 <= len(bars) <= 12 and len(bars) == fg.count("<li "), f"{slug} {mk}: 3 to 12 bars, all read ({len(bars)} of {fg.count('<li ')})")
            gaps = []
            for cls, tip, hh, gg, ht, tk, mark, lab in bars:
                nbar += 1; hh = int(hh); gg = int(gg); lab = html.unescape(lab)
                ck(lab in tab, f"{slug} {mk} {lab}: the line is in the table")
                if lab not in tab: continue
                o, hr = tab[lab]; bk = imp(o); sh = hh / gg; gaps.append((sh - bk, lab, hh, gg, bk, o))
                ck(hr == f"{hh}/{gg}", f"{slug} {mk} {lab}: the bar's count is the table's ({hh}/{gg} vs {hr})")
                ck(gg >= 4, f"{slug} {mk} {lab}: four games or more ({gg})")
                ck(abs(float(ht) - max(1.5, 100 * sh)) < 0.11, f"{slug} {mk} {lab}: bar height {ht} is {100 * sh:.1f}")
                ck(abs(float(tk) - 100 * bk) < 0.11, f"{slug} {mk} {lab}: tick {tk} is the price's {100 * bk:.1f}")
                want = sh - bk >= 0.05 - 1e-9
                ck((cls == "ov") == want and (mark == "▲") == want, f"{slug} {mk} {lab}: marked exactly when 5+ points over the price ({cls}, {sh - bk:+.3f})")
            cap = re.sub(r'<[^>]+>', ' ', re.search(r'<span class="ct">(.*?)</span></figcaption>', fg, flags=re.S).group(1)); cap = html.unescape(re.sub(r'\s+', ' ', cap))
            if gaps:
                best = max(gaps)
                if best[0] >= 0.10 - 1e-9:
                    ck(cap.startswith(f"Cleared {best[1]} in {best[2]} of {best[3]}") and f"prices it at {100 * best[4]:.0f}%" in cap, f"{slug} {mk}: the caption names the widest gap ({cap[:90]} / want {best[1]} {best[2]} of {best[3]})")
                else: ck(cap.startswith("No line here"), f"{slug} {mk}: no line named without a ten-point gap ({cap[:70]})")
            ck('role="img" aria-label="' in fg and "priced" in fg, f"{slug} {mk}: the chart is described in words")
ck(len(set(withc)) >= 20 or not any('class="props"' in open(f, encoding="utf-8").read() for f in pages[:40]), f"charts are on the pages with props ({len(set(withc))} pages)")

async def look():
    from playwright.async_api import async_playwright
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"; pick = sorted(set(withc))[::max(1, len(set(withc)) // 6)][:6]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (360, 390, 1280):
            ctx = await b.new_context(viewport={"width": w, "height": 900}, service_workers="block"); pg = await ctx.new_page()
            await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())
            for slug in pick:
                await pg.goto(f"{base}/player/{slug}/"); await pg.evaluate("document.querySelectorAll('details.pg').forEach(function(d){d.open=true})"); await pg.wait_for_timeout(150)
                r = await pg.evaluate("""()=>({sw:document.documentElement.scrollWidth, figs:[].map.call(document.querySelectorAll('figure.hrl'),function(f){var r=f.getBoundingClientRect();
                  var cut=[].some.call(f.querySelectorAll('li .o, li .v'),function(x){return x.scrollWidth>x.clientWidth+1});
                  var bars=[].map.call(f.querySelectorAll('li'),function(li){var c=li.querySelector('.c').getBoundingClientRect(),b=li.querySelector('.b').getBoundingClientRect(),t=li.querySelector('.t').getBoundingClientRect();return [c.height,b.height,c.bottom-t.top,parseFloat(li.querySelector('.b').style.height),parseFloat(li.querySelector('.t').style.bottom)]});
                  return {w:r.width,l:r.left,r:r.right,cut:cut,bars:bars}})})""")
                ck(r["sw"] <= w + 1, f"{w}px {slug}: the page does not scroll sideways ({r['sw']})")
                for i, f in enumerate(r["figs"]):
                    ck(f["l"] >= 0 and f["r"] <= w + 1 and not f["cut"], f"{w}px {slug} chart {i}: inside the page, no label cut ({f['l']:.0f}-{f['r']:.0f}, cut {f['cut']})")
                    if w == 1280: ck(f["w"] <= 600, f"{w}px {slug} chart {i}: no wider than a column ({f['w']:.0f})")
                    ck(all(abs(x[1] - x[0] * x[3] / 100) < 1.5 and abs(x[2] - x[0] * x[4] / 100) < 2.5 for x in f["bars"]), f"{w}px {slug} chart {i}: bars and ticks are drawn to the same scale")
            await ctx.close()
        await b.close()
    srv.shutdown()
if withc: asyncio.run(look())
print(f"player_hitrate: {nfig} charts, {nbar} bars on {len(set(withc))} of {len(pages)} pages - {OK[0]} checks passed, {len(BAD)} failed")
sys.exit(1 if BAD else 0)
