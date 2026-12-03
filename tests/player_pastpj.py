"""Player pages, "Last 10" charts: BetSweep's projection before each past game, drawn on its bar (12/3, brief: "projection history
against actual"). The number comes from the frozen legs ('V2 - FanDuel Leg Snapshots', the latest copy of each leg, frozen before
kickoff): one projection a player, week and market.
  - every mark on a bar is that game's frozen projection, at the right height against the bar's own scale, and the bar's title says it;
  - a game with no frozen projection has no mark (nothing is made up), and a chart with fewer than two marks has no caption line;
  - the caption's "off by" is the average gap between the drawn bars and their marks, and "too low / too high" follows the sign;
  - on a phone the mark sits on its bar's column, the value above and the tick and opponent below are where they were.
python3 tests/player_pastpj.py      (SITE=<built site>, IN=<the build's in/>; defaults ./site and ./in)"""
import asyncio, functools, glob, html, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); IN = os.environ.get("IN") or os.path.join(HERE, "in")
import plydata as PD
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
v = json.load(open(os.path.join(IN, "legsnaps.json")))["values"]; h = {c: i for i, c in enumerate(v[0])}
PJ = {}
for r in v[1:]:
    r = list(r) + [""] * (len(v[0]) - len(r))
    if str(r[h["Latest Snapshot"]]).upper() != "TRUE": continue
    try: PJ.setdefault((PD.norm(r[h["Player"]]), int(float(r[h["Week"]])), r[h["Market"]]), float(r[h["Projection"]]))
    except Exception: pass
UNIT = {"Receiving yards": "Receiving Yards", "Catches": "Receptions", "Rushing yards": "Rushing Yards", "Passing yards": "Passing Yards", "Passing TDs": "Passing TDs"}
pages = sorted(glob.glob(os.path.join(SITE, "player", "*", "index.html")))
if not pages: print("SKIP no player pages in this build"); sys.exit(0)
marks = bars = charts = capped = bad = 0; seen_names = 0; probs = []
for f in pages:
    s = open(f, encoding="utf-8").read()
    m = re.search(r'<section class="l10">(.*?)</section>', s, re.S)
    if not m: continue
    name = html.unescape(re.search(r"<title>(.*?) props", s).group(1)) if re.search(r"<title>(.*?) props", s) else None
    if not name: continue
    seen_names += 1
    for fig in re.findall(r'<figure class="l10c"[^>]*>(.*?)</figure>', m.group(1), re.S):
        charts += 1
        unit = re.search(r'<span class="mk">(.*?)</span>', fig).group(1); mk = UNIT.get(html.unescape(unit))
        gap = []; sgn = []
        for li in re.findall(r'<li class="[^"]*"(?: data-v="[^"]*")? title="([^"]*)">(.*?)</li>', fig, re.S):
            title, inner = html.unescape(li[0]), li[1]; bars += 1
            wk = int(re.match(r"Week (\d+)", title).group(1)); val = float(re.search(r": (-?\d+)", title).group(1))
            want = PJ.get((PD.norm(name), wk, mk)) if mk else None
            has = re.search(r'<span class="pj" style="height:([\d.]+)%"></span>', inner); said = re.search(r"BetSweep projected ([\d.]+)", title)
            if want is None:
                if has or said: bad += 1; probs.append(f"{name} week {wk} {mk}: a mark with no frozen projection")
                continue
            marks += 1; gap.append(abs(val - want)); sgn.append((val, want))
            if not has or not said or abs(float(said.group(1)) - want) > (0.06 if mk in ("Receptions", "Passing TDs") else 0.51): bad += 1; probs.append(f"{name} week {wk} {mk}: mark {bool(has)}, title {said.group(1) if said else None}, frozen {want}")
        cap = re.search(r'<span class="pjc">.*?off by ([\d.]+) a game.*?\((\d+) games\)</span>', fig)
        if len(gap) >= 2:
            capped += 1; mae = sum(gap) / len(gap)
            lean = re.search(r'off by [\d.]+ a game, ([\d.]+) too (low|high) on average', fig); sb = sum(v_ - p_ for v_, p_ in sgn) / len(sgn)
            if lean and (lean.group(2) == "low") != (sb > 0): bad += 1; probs.append(f"{name} {mk}: says too {lean.group(2)} but the games average {sb:+.1f}")
            if not cap or int(cap.group(2)) != len(gap) or abs(float(cap.group(1)) - mae) > (0.06 if mk in ("Receptions", "Passing TDs") else 0.51): bad += 1; probs.append(f"{name} {mk}: caption {cap.groups() if cap else None} against {mae:.2f} over {len(gap)}")
        elif cap: bad += 1; probs.append(f"{name} {mk}: a caption with fewer than two marks")
check(marks > 100 and charts > 100, f"marks drawn: {marks} on {bars} bars in {charts} charts on {seen_names} player pages")
check(bad == 0, f"every mark is that game's frozen projection and named in the bar's title; no mark where none was frozen; every caption's 'off by' is the drawn games' average ({bad} problems: {probs[:3]})")
check(capped > 50, f"{capped} charts carry the caption line (two marks or more)")

async def main():
    s_ = __import__("socket").socket(); s_.bind(("127.0.0.1", 0)); port = s_.getsockname()[1]; s_.close()
    class Hh(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Hh, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    # the page with the most marks
    best = max(pages, key=lambda f: open(f, encoding="utf-8").read().count('class="pj"'))
    slug = best.split(os.sep)[-2]
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for theme in ("dark", "light"):
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            await pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}") else r.abort())
            await pg.goto(f"http://127.0.0.1:{port}/player/{slug}/", wait_until="load"); await pg.wait_for_timeout(800)
            tab = pg.locator("text=Last 10").first
            if await tab.count(): await tab.click(); await pg.wait_for_timeout(400)
            d = await pg.evaluate("""() => { var out = []; document.querySelectorAll('section.l10 li').forEach(function(li){ var pj = li.querySelector('.pj'); if(!pj) return;
                var R = function(e){ var r = e.getBoundingClientRect(); return {t: r.top, b: r.bottom, l: r.left, r: r.right}; }, b = R(li.querySelector('.b')), p = R(pj), v = R(li.querySelector('.v')), k = R(li.querySelector('.k')), o = R(li.querySelector('.o'));
                var area = {t: v.b, b: k.t}; out.push({inCol: p.l < b.r && p.r > b.l, inArea: p.t >= area.t - 3 && p.t <= area.b + 1, vAbove: v.b <= area.t + 1, kBelow: k.t >= b.b - 1, oBelow: o.t >= k.b - 1, w: p.r - p.l, line: getComputedStyle(pj).borderTopWidth}); }); return out; }""")
            good = [x for x in d if x["inCol"] and x["inArea"] and x["vAbove"] and x["kBelow"] and x["oBelow"] and x["w"] >= 10]
            check(d and len(good) == len(d) and not errs, f"[{theme}] /player/{slug}/ on a phone: all {len(d)} marks sit on their bars' columns inside the bar area, values above and ticks and opponents below as before ({len(good)} of {len(d)}; {errs[:1]})")
            await ctx.close()
        await b.close()
asyncio.run(main())
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
