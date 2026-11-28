"""Share the win, from My BetSweep, for a winner of any week (owner 11/28 8:34 AM, of four things offered: "Yes all of them").

The Live page has drawn a "CASHED" picture for a slip that hits since 11/10; it could only be made while the slip was on the Live
page, that week. A slip My BetSweep grades a winner from the week's box score now carries the same button, and the picture is the
same drawing (wincard.py, one script for both pages).

Built from a finished week's real box score on the site, so nothing is invented and it runs in any week: three slips are saved
under that week - a winner with a price and a dollar stake, a winner with a pushed leg, a loser - plus an open slip this week, so
the finished week is a past week on the page. Held:
  - the two winners' rows carry Share the win (green, outlined, 34px or more), the loser's does not;
  - a tap draws the 1080x1350 picture and hands the phone's share sheet a PNG named for that week;
  - the picture says what the row says: the ticket's price, each leg in the words the Live page's picture uses, the week, and the
    bet and its return; the team logos beside the legs are the ones the row shows;
  - a winner with a pushed leg does not show a price it was not paid: the picture reads "2 FOR 2" and lists the two legs that hit;
  - on the Live page the picture's legs come out of the same function, word for word.

  python3 tests/me_win.py [shots_dir]        (SITE=/path/to/a/published/copy to check that instead of ./site)"""
import asyncio, base64, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8918; ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
def load(*p):
    f = os.path.join(ROOT, *p)
    try: return json.load(open(f, encoding="utf-8"))
    except Exception: return None
ME = open(os.path.join(ROOT, "me", "index.html"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "me", "index.html")) else ""
m = re.search(r'var NICK = (\{[^}]*\});', ME); NICK = json.loads(m.group(1)) if m else {}; CODE2NICK = {v: k for k, v in NICK.items()}
PT = load("data", "pteam.json") or {}
STAT = {"Receiving Yards": 6, "Rushing Yards": 3, "Passing Yards": 0}

async def main():
    weeks = sorted(int(re.search(r"box-w(\d+)\.json", f).group(1)) for f in os.listdir(os.path.join(ROOT, "data")) if re.fullmatch(r"box-w\d+\.json", f)) if os.path.isdir(os.path.join(ROOT, "data")) else []
    bd = load("b", "slip.json") or {}; cur = int(bd.get("week") or (max(weeks) if weeks else 0))
    past = [w for w in weeks if w < cur and (load("data", f"box-w{w}.json") or {}).get("final") and len((load("data", f"box-w{w}.json") or {}).get("box") or {}) > 60]
    if not ME or not past or not NICK:
        check(True, f"no My BetSweep page, or no finished week's box score on this copy ({len(weeks)} weeks): nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    W0 = past[-1]; D = load("data", f"box-w{W0}.json"); box = D["box"]; games = D["games"]
    # ---- legs that really hit, really missed and really pushed that week ----
    def pick(mk, lo, n, skip=()):
        out = []
        for nm, b in sorted(box.items(), key=lambda kv: -kv[1][STAT[mk]]):
            if len(out) >= n: break
            if nm in skip or " " not in nm or b[STAT[mk]] < lo: continue
            out.append((nm, mk, int(b[STAT[mk]] // 2)))            # half of what he put up: a line he cleared
        return out
    rec = pick("Receiving Yards", 60, 2); rush = pick("Rushing Yards", 60, 1, skip=[r[0] for r in rec]); pas = pick("Passing Yards", 200, 1, skip=[r[0] for r in rec + rush])
    win_g = next(((g, s) for g, s in games.items() if s[0] != s[1] and CODE2NICK.get(g.split("-")[0 if s[0] > s[1] else 1])), None)
    if len(rec) < 2 or not rush or not pas or not win_g:
        check(True, f"week {W0}'s box score has too little to build the slips from: nothing to check"); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(0)
    wg, ws = win_g; wcode = wg.split("-")[0 if ws[0] > ws[1] else 1]; ml = f"{CODE2NICK[wcode]} ML|Moneyline|1"
    k = lambda t: f"{t[0]}|{t[1]}|{t[2]}"
    pg_, ps_ = next(iter(games.items())); tot = int(ps_[0] + ps_[1]); push = f"Over {tot}|Total|{tot}"
    miss = (rec[0][0], "Receiving Yards", int(box[rec[0][0]][6]) + 40)
    SLIPS = [{"id": "w1", "name": "Sunday four", "keys": [k(rec[0]), k(rush[0]), k(pas[0]), ml], "odds": 612, "wager": 5, "stake": 5},
             {"id": "w2", "name": "Slip", "keys": [k(rec[1]), k(rush[0]), push], "odds": 300, "g": {push: [pg_]}},
             {"id": "l1", "name": "The one that got away", "keys": [k(rec[1]), k(miss)], "odds": 250}]
    words = lambda key: None
    print(f"   week {W0} (this build is week {cur}); winner: {SLIPS[0]['keys']}; pushed leg: {push} in {pg_} ({tot} points)")
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme in ("light", "dark"):
            c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block", color_scheme=theme)
            seed = {f"bs_slips_w{W0}": SLIPS, f"bs_slips_w{cur}": [{"id": "o1", "name": "Open this week", "keys": ["Nobody Yet|Receiving Yards|40"], "odds": 150}]}
            await c.add_init_script(f"""try{{localStorage.setItem('bs_theme','{theme}'); var S = {json.dumps(seed)}; Object.keys(S).forEach(function(k){{ if(!localStorage.getItem(k)) localStorage.setItem(k, JSON.stringify(S[k])); }});}}catch(e){{}}
                window.__shared = []; try {{ navigator.canShare = function(d){{ return !!(d && d.files && d.files.length); }}; navigator.share = function(d){{ window.__shared.push({{name: d.files[0].name, type: d.files[0].type, size: d.files[0].size, text: d.text || ''}}); return Promise.resolve(); }}; }} catch(e){{}}""")
            async def gate(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate)
            pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/me/", wait_until="load"); await pg.wait_for_timeout(2500)
            # the finished week is a past week on the page: its rows open from its own header
            await pg.evaluate("(w) => { var h = document.querySelector('#slips li.wkh[data-w=\"' + w + '\"] .wkt'); if(h && !document.querySelector('#slips li.sl.w' + w + ':not(.wkoff)')) h.click(); }", W0); await pg.wait_for_timeout(400)
            rows = await pg.evaluate("""(w) => Array.from(document.querySelectorAll('#slips li.sl.w' + w)).map(function(li){ var b = li.querySelector('button[data-wsb]'), cs = b ? getComputedStyle(b) : null, r = b ? b.getBoundingClientRect() : null, good = getComputedStyle(document.documentElement).getPropertyValue('--good').trim();
                var probe = document.createElement('i'); probe.style.color = good; document.body.appendChild(probe); var gc = getComputedStyle(probe).color; probe.remove();
                return {name: li.querySelector(':scope > b').textContent, res: (li.querySelector('.res') || {}).textContent || '', vis: li.getClientRects().length > 0, btn: b ? {txt: b.textContent.trim(), key: b.getAttribute('data-wsb'), h: Math.round(r.height), ink: cs.color, line: cs.borderTopColor, bg: cs.backgroundColor, good: gc, in: r.left >= 0 && r.right <= innerWidth} : null,
                        logos: Array.from(li.querySelectorAll('.legs .ln i.hm')).map(function(i){ return i.getAttribute('data-hm'); }), legs: Array.from(li.querySelectorAll('.legs .lg')).map(function(g){ return [g.querySelector('i.g').textContent, g.querySelector('.ln').getAttribute('data-pl')]; })}; })""", W0)
            by = {r["name"]: r for r in rows}; w1, w2, l1 = by.get("Sunday four"), by.get("Slip"), by.get("The one that got away")
            check(bool(w1 and w2 and l1) and all(r["vis"] for r in rows) and w1["res"] == "Cashed" and w2["res"] == "Cashed" and l1["res"] == "Missed" and not errs, f"[{theme}] week {W0} opens as a past week: two winners and a loser, graded from its box score ({[(r['name'], r['res']) for r in rows]}; {errs[:1]})")
            if not (w1 and w2 and l1): await c.close(); continue
            bt = w1["btn"]
            check(bool(bt) and bool(w2["btn"]) and l1["btn"] is None and bt["txt"] == "Share the win" and bt["h"] >= 34 and bt["in"] and bt["ink"] == bt["line"] == bt["good"] and bt["bg"] in ("rgba(0, 0, 0, 0)", "transparent"),
                  f"[{theme}] each winner's row carries Share the win, green and outlined; the loser's does not ({bt})")
            # ---- the winner with a price and a stake ----
            await pg.tap(f'#slips button[data-wsb="{bt["key"]}"]'); await pg.wait_for_function("window.__bsWinCard && window.__bsWinCard.__says && window.__shared.length >= 1", timeout=8000)
            s = await pg.evaluate("""() => { var c = window.__bsWinCard; return {w: c.width, h: c.height, says: c.__says, logos: c.__logos, shared: window.__shared.slice(), words: null}; }""")
            want = await pg.evaluate("(ks) => ks.map(function(k){ return window.bsWin.words(k); })", SLIPS[0]["keys"])
            check(s["w"] == 1080 and s["h"] == 1350 and s["shared"][0]["name"] == f"betsweep-cashed-w{W0}.png" and s["shared"][0]["type"] == "image/png" and s["shared"][0]["size"] > 20000 and not errs,
                  f"[{theme}] a tap draws the 1080x1350 picture and hands the share sheet a PNG named for week {W0} ({s['shared'][0]['name']}, {s['shared'][0]['size'] // 1000} KB; {errs[:1]})")
            check(s["says"]["big"] == "+612" and s["says"]["name"] == "Sunday four" and s["says"]["legs"] == want and s["says"]["note"] == f"Week {W0} · $5.00 → $35.60" and "+612" in s["shared"][0]["text"],
                  f"[{theme}] the picture says what the row says: +612, the slip's name, its four legs, the week, $5.00 to $35.60 ({s['says']['legs'][:2]} ...; {s['says']['note']!r})")
            exp = sorted({t.lower() for t in w1["logos"] if os.path.exists(os.path.join(ROOT, "s", "nfl", t.lower() + ".webp"))})
            check(sorted(s["logos"]) == exp and (wcode.lower() in s["logos"] or not os.path.exists(os.path.join(ROOT, "s", "nfl", wcode.lower() + ".webp"))),
                  f"[{theme}] the logos on the picture are the ones the row's legs show, the moneyline's team among them ({s['logos']} - the row shows {w1['logos']})")
            if SHOTS:
                png = await pg.evaluate("() => window.__bsWinCard.toDataURL('image/png')"); open(os.path.join(SHOTS, f"me_win_card_{theme}.png"), "wb").write(base64.b64decode(png.split(",", 1)[1]))
                await pg.evaluate(f"document.querySelector('#slips li.sl.w{W0}').scrollIntoView({{block: 'start'}}); window.scrollBy(0, -140)"); await pg.wait_for_timeout(250); await pg.screenshot(path=os.path.join(SHOTS, f"me_win_rows_{theme}.png"))
            # ---- the winner with a pushed leg ----
            await pg.evaluate("window.__bsWinCard = null"); await pg.tap(f'#slips button[data-wsb="{w2["btn"]["key"]}"]'); await pg.wait_for_function("window.__bsWinCard && window.__bsWinCard.__says && window.__shared.length >= 2", timeout=8000)
            s2 = await pg.evaluate("() => ({says: window.__bsWinCard.__says, shared: window.__shared.slice()})"); want2 = await pg.evaluate("(ks) => ks.map(function(k){ return window.bsWin.words(k); })", SLIPS[1]["keys"][:2])
            check(s2["says"]["big"] == "2 FOR 2" and s2["says"]["legs"] == want2 and s2["says"]["name"] == "" and s2["says"]["note"] == f"Week {W0}" and "+300" not in s2["shared"][1]["text"] and ["=", "Over " + str(tot)] in [[g[0], g[1]] for g in w2["legs"]],
                  f"[{theme}] a winner with a pushed leg does not show a price it was not paid: the picture reads {s2['says']['big']!r} with the two legs that hit ({s2['says']['legs']})")
            await c.close()
        # ---- the Live page draws through the same function ----
        if os.path.exists(os.path.join(ROOT, "live", "index.html")):
            c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
            await c.add_init_script("window.__shared = []; try { navigator.canShare = function(d){ return !!(d && d.files && d.files.length); }; navigator.share = function(d){ window.__shared.push(d.files[0].name); return Promise.resolve(); }; } catch(e){}")
            async def gate2(route, request): await (route.continue_() if "127.0.0.1" in request.url else route.abort())
            await c.route("**/*", gate2); pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/live/", wait_until="load"); await pg.wait_for_timeout(2500)
            has = await pg.evaluate("() => !!(window.bsWin && window.__bsWin && window.__bsWinKeys)")
            if has:
                keys = await pg.evaluate("() => window.__bsWinKeys(3)")
                if keys:
                    await pg.evaluate("(ks) => { window.__bsWin(ks, 'Live three', 450, 10); }", keys); await pg.wait_for_function("window.__bsWinCard && window.__bsWinCard.__says", timeout=8000)
                    sl = await pg.evaluate("() => window.__bsWinCard.__says")
                    plain = [x for x in keys if not re.search(r"\|(Under |Moneyline|Spread|Total)", x)]
                    wl = await pg.evaluate("(ks) => ks.map(function(k){ return window.bsWin.words(k); })", plain)
                    check(sl["big"] == "+450" and len(sl["legs"]) == len(keys) and all(x in sl["legs"] for x in wl) and sl["note"] == "$10.00 → $55.00" and not errs, f"the Live page's picture is the same drawing: its legs read as the shared function words them ({sl['legs'][:2]}; {errs[:1]})")
            else: check(False, "the Live page has no shared win picture (window.bsWin)")
            await c.close()
        await b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
