"""web_vitals.py - lab baselines for the Core Web Vitals on the pages people land on (the brief's performance section: measure LCP,
INP and CLS, keep a baseline, hold a budget).

How it measures: a phone-sized Chrome (390x844) with the CPU slowed 4x and a slow-4G line - 1.6 Mbps down, 750 kbps up, 150 ms round
trip, the Lighthouse mobile preset - against a local copy of the built site, served gzip-compressed the way the host serves it.
Requests that leave the site (account sync, live scores) are blocked, as in every other page test, so a run is repeatable.

  LCP    largest-contentful-paint: the last entry before the tap
  CLS    layout shifts without recent input, summed over the load
  TBT    time long tasks ran past 50 ms, first paint to five seconds (the lab stand-in for a busy main thread)
  TAP    one real tap on the page's first control, timed by the Event Timing API: input delay + handlers + the next paint. A lab
         cannot know a visitor's worst interaction (the field INP); this is the latency of the tap most visitors make first.
Each page is loaded --runs times (default 3) and the median is kept.

  SITE=<built site> python3 tests/web_vitals.py            print the table and write research/vitals.json (the baseline)
  SITE=<built site> python3 tests/web_vitals.py --check    compare with research/vitals.json: fail when a page is past Google's
                                                           "good" line AND a quarter worse than its own baseline
  ... --only 'Desk|/build/'                                just those pages (name or path); prints, never writes the baseline
"""
import asyncio, functools, glob, gzip, http.server, json, os, re, socket, statistics, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
BASEFILE = os.path.join(HERE, "research", "vitals.json")
GOOD = {"lcp": 2500, "cls": 0.10, "tap": 200, "tbt": 300}      # Google's "good" lines (TBT: Lighthouse's mobile target for a fast page)
RUNS = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 3
CHECK = "--check" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""      # --only <regex>: just the pages whose name or path matches; the baseline file is then left alone


class Gz(http.server.SimpleHTTPRequestHandler):
    """Static files, gzip for text - GitHub Pages compresses html, css, js, json and svg; python's own server does not."""
    cache = {}
    def log_message(self, *a): pass
    def send_head(self):
        path = self.translate_path(self.path.split("?")[0].split("#")[0])
        if os.path.isdir(path): path = os.path.join(path, "index.html")
        ext = os.path.splitext(path)[1].lower()
        if ext in (".html", ".css", ".js", ".json", ".svg", ".txt", ".xml", ".webmanifest") and "gzip" in (self.headers.get("Accept-Encoding") or "") and os.path.isfile(path):
            key = (path, os.path.getmtime(path)); body = Gz.cache.get(key)
            if body is None: body = Gz.cache[key] = gzip.compress(open(path, "rb").read(), 6)
            self.send_response(200); self.send_header("Content-Type", self.guess_type(path)); self.send_header("Content-Encoding", "gzip"); self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=600"); self.end_headers()
            import io; return io.BytesIO(body)
        return super().send_head()


def pick_pages():
    """The doors: Today, the two big boards, the picks page, Live, one player, one game preview, one team, and the two busiest other sports."""
    P = [("Today", "/"), ("Matchup Boards", "/boards/"), ("Parlay Builder", "/build/"), ("Model's Best", "/best/"), ("Live", "/live/")]
    pl = sorted(glob.glob(os.path.join(SITE, "player", "*", "index.html")), key=lambda f: -os.path.getsize(f))
    if pl: P.append(("Player page (largest)", "/player/" + os.path.basename(os.path.dirname(pl[0])) + "/"))
    for lab, d in (("Game preview", "dossier"), ("Team page", "teams")):
        g = sorted(x for x in glob.glob(os.path.join(SITE, d, "*", "index.html")))
        if g: P.append((lab, f"/{d}/" + os.path.basename(os.path.dirname(g[0])) + "/"))
    for lab, d in (("Premier League boards", "epl"), ("NBA boards", "nba"), ("Sport picker", "sports")):
        if os.path.isfile(os.path.join(SITE, d, "index.html")): P.append((lab, f"/{d}/"))
    # 12/2: the Game Desk concept (desk.py) - its slate and the game with the most legs
    if os.path.isfile(os.path.join(SITE, "lab", "merged", "index.html")): P.append(("Game Desk slate", "/lab/merged/"))
    dk = sorted(glob.glob(os.path.join(SITE, "lab", "merged", "*", "data-*.js")), key=lambda f: -os.path.getsize(f))
    if dk: P.append(("Game Desk (largest game)", "/lab/merged/" + os.path.basename(os.path.dirname(dk[0])) + "/"))
    if ONLY: P = [x for x in P if re.search(ONLY, x[0] + " " + x[1])]
    return P


INIT = r"""(() => { const v = window.__v = {lcp: 0, lcpEl: '', cls: 0, shifts: [], long: [], fcp: 0, ev: []};
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { v.lcp = e.startTime; const el = e.element; v.lcpEl = el ? (el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '')) : (e.url || ''); } }).observe({type: 'largest-contentful-paint', buffered: true}); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { v.cls += e.value; const s = (e.sources || [])[0]; v.shifts.push([Math.round(e.startTime), +e.value.toFixed(4), s && s.node && s.node.nodeType === 1 ? (s.node.tagName.toLowerCase() + (s.node.id ? '#' + s.node.id : '') + (typeof s.node.className === 'string' && s.node.className ? '.' + s.node.className.trim().split(/\s+/)[0] : '')) : '']); } }).observe({type: 'layout-shift', buffered: true}); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) v.long.push([e.startTime, e.duration]); }).observe({type: 'longtask', buffered: true}); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') v.fcp = e.startTime; }).observe({type: 'paint', buffered: true}); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.interactionId) v.ev.push([e.name, Math.round(e.duration), Math.round(e.processingStart - e.startTime), Math.round(e.processingEnd - e.processingStart)]); }).observe({type: 'event', durationThreshold: 16, buffered: true}); } catch (e) {}
})();"""
READ = r"""() => { const v = window.__v || {}, n = performance.getEntriesByType('navigation')[0] || {}, res = performance.getEntriesByType('resource');
  const tbt = (v.long || []).filter(t => t[0] >= (v.fcp || 0) && t[0] < 5000).reduce((a, t) => a + Math.max(0, t[1] - 50), 0);
  return {lcp: Math.round(v.lcp || 0), lcpEl: v.lcpEl || '', cls: +(v.cls || 0).toFixed(4), shift: (v.shifts || []).sort((a, b) => b[1] - a[1]).slice(0, 2), fcp: Math.round(v.fcp || 0), tbt: Math.round(tbt), ttfb: Math.round(n.responseStart || 0),
    dcl: Math.round(n.domContentLoadedEventEnd || 0), load: Math.round(n.loadEventEnd || 0), kb: Math.round(((n.transferSize || 0) + res.reduce((a, r) => a + (r.transferSize || 0), 0)) / 1024), html: Math.round((n.transferSize || 0) / 1024),
    req: res.length + 1, els: document.getElementsByTagName('*').length}; }"""
TAPS = ['.fxtabs .tab:not(.on)', '#games .ghd', 'section.card .vbtns .vbtn', 'main summary', '.pp summary', '.wrap summary', 'main button:not([disabled])', '.wrap button:not([disabled])', 'button:not([disabled])']
FIND = r"""(sels) => { for (const s of sels) { const e = [...document.querySelectorAll(s)].find(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && e.checkVisibility() && !e.closest('header.bsbar, .bsfoot, nav.bsnav, #bsmenu'); });
  if (e) { e.setAttribute('data-vtap', '1'); return s; } } return ''; }"""


async def one(b, base, path):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=3)
    await ctx.add_init_script(INIT); pg = await ctx.new_page(); await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())
    cdp = await ctx.new_cdp_session(pg); await cdp.send("Network.enable")
    await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})
    await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    try: await pg.goto(base + path, wait_until="load", timeout=60000)
    except Exception as e: await ctx.close(); return {"err": str(e)[:120]}
    await pg.wait_for_timeout(5200); d = await pg.evaluate(READ)
    sel = await pg.evaluate(FIND, TAPS); d["tapOn"] = sel; d["tap"] = None
    if sel:
        try:
            await pg.locator("[data-vtap]").first.scroll_into_view_if_needed(timeout=3000); await pg.wait_for_timeout(300); await pg.evaluate("() => { window.__v.ev = []; }")
            await pg.tap("[data-vtap]", timeout=5000); await pg.wait_for_timeout(1500)
            ev = await pg.evaluate("() => window.__v.ev"); d["tap"] = max((e[1] for e in ev), default=8); d["tapParts"] = max(ev, key=lambda e: e[1])[2:] if ev else None   # no entry = faster than the 16 ms floor
        except Exception as e: d["tapErr"] = str(e)[:100]
    await ctx.close(); return d


async def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Gz, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lab, path in pick_pages():
            runs = [r for r in [await one(b, base, path) for _ in range(RUNS)] if "err" not in r]
            if not runs: out[lab] = {"path": path, "err": "did not load"}; continue
            med = lambda k: statistics.median([r[k] for r in runs if r.get(k) is not None]) if any(r.get(k) is not None for r in runs) else None
            mid = sorted(runs, key=lambda r: r["lcp"])[len(runs) // 2]
            out[lab] = {"path": path, **{k: med(k) for k in ("lcp", "cls", "tbt", "tap", "fcp", "ttfb", "dcl", "load", "kb", "html", "req", "els")}, "lcpEl": mid["lcpEl"], "shift": mid["shift"], "tapOn": mid["tapOn"], "tapParts": mid.get("tapParts")}
        await b.close()
    print(f"{'page':24s} {'LCP':>7s} {'CLS':>6s} {'TBT':>6s} {'TAP':>6s} {'FCP':>6s} {'KB':>6s} {'req':>4s} {'elements':>8s}   largest paint · tapped")
    for lab, d in out.items():
        if "err" in d: print(f"{lab:24s} {d['err']}"); continue
        mark = lambda k: "!" if d.get(k) is not None and d[k] > GOOD[k] else " "
        print(f"{lab:24s} {d['lcp']:6.0f}{mark('lcp')} {d['cls']:5.3f}{mark('cls')} {d['tbt']:5.0f}{mark('tbt')} {(d['tap'] if d['tap'] is not None else -1):5.0f}{mark('tap')} {d['fcp']:6.0f} {d['kb']:6.0f} {d['req']:4.0f} {d['els']:8.0f}   {d['lcpEl'][:34]} · {d['tapOn'][:30]}")
    print(f"\n'!' = past Google's good line (LCP {GOOD['lcp']} ms, CLS {GOOD['cls']}, tap {GOOD['tap']} ms; TBT {GOOD['tbt']} ms). CPU 4x slower, slow 4G, median of {RUNS}.")
    if CHECK:
        try: base0 = json.load(open(BASEFILE))["pages"]
        except Exception: print("no baseline on file: run without --check first"); sys.exit(2)
        bad = []
        for lab, d in out.items():
            b0 = base0.get(lab)
            if not b0 or "err" in d or "err" in b0: continue
            for k in ("lcp", "cls", "tap"):
                if d.get(k) is None or b0.get(k) is None: continue
                if d[k] > GOOD[k] and d[k] > b0[k] * 1.25 + (0.02 if k == "cls" else 50): bad.append(f"{lab}: {k.upper()} {d[k]} (baseline {b0[k]}, good line {GOOD[k]})")
        print("\n" + ("\n".join("FAIL " + x for x in bad) if bad else "PASS no page is past the good line and a quarter worse than its baseline")); sys.exit(1 if bad else 0)
    if ONLY: return
    os.makedirs(os.path.dirname(BASEFILE), exist_ok=True)
    json.dump({"how": "390x844 Chrome, CPU 4x slower, slow 4G (1.6 Mbps / 750 kbps / 150 ms), local gzip server, outside requests blocked, median of %d" % RUNS, "good": GOOD, "pages": out}, open(BASEFILE, "w"), indent=1)
    print("wrote", os.path.relpath(BASEFILE, HERE))
asyncio.run(main())
