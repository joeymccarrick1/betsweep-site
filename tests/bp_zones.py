#!/usr/bin/env python3
"""tests/bp_zones.py - a game card's best parlay never carries a leg the page itself calls a losing zone (12/4).

Owner 12/4, with a picture of the TEN-WAS card (Jayden Daniels passing yards 175+ under an amber "this kind of leg sits in a losing zone -
consider a swap"): "How about instead of saying this we just find a better leg". The amber note is risk.js reading data/zones.json, which the
builder writes from its own chance; the card's picker now checks the same chance (ratiocal.py) and moves on to the next leg.
  1. On the built /boards/ page: no leg key on any best-parlay card (.bestslip data-k) is a losing zone ("r") in data/zones.json.
  2. ratiocal.py gives the builder's own chance: for every passing / rushing yards leg in out/builder_data.json that the questionable
     translator left alone, raw_p equals ratiocal.p(market, line, projection) (only where the build's out/ folder is beside the tests).
  3. The module: no table under 150 graded ratios, a lower line is never a smaller chance, the chance stays inside 2-98%.
  SITE=<built site> python3 tests/bp_zones.py
"""
import html, json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tests"))
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import ratiocal as RC
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
# ---- 1. the built page against the zones the page reads
P, Z = os.path.join(SITE, "boards", "index.html"), os.path.join(SITE, "data", "zones.json")
if os.path.exists(P) and os.path.exists(Z):
    h = open(P, encoding="utf-8").read(); ZN = json.load(open(Z)).get("zones") or {}
    def div_at(s, i):   # the whole <div ...>...</div> starting at i (risk.js reads [data-k] inside the .bestslip element only)
        dep, j = 0, i
        for t in re.finditer(r'<div\b|</div>', s[i:]):
            dep += 1 if t.group(0) == "<div" else -1
            if dep == 0: return s[i:i + t.end()]
        return s[i:]
    keys, ncard = [], 0
    for m in re.finditer(r'<div class="bestslip(?: [^"]*)?"', h):
        seg = div_at(h, m.start())
        ks = [html.unescape(k) for k in re.findall(r'data-k="([^"]+)"', seg)]
        if ks: ncard += 1
        for k in ks:
            for kk in k.split("||"): keys.append(kk)
    bad = sorted({k for k in keys if (ZN.get(k) or [""])[0] == "r"})
    check(ncard > 0, f"the page has best-parlay cards with legs ({ncard})")
    check(not bad, f"no best-parlay leg is a losing zone in data/zones.json ({len(set(keys))} leg keys checked)" + (f": {bad[:5]}" if bad else ""))
    # 12/4: a leg the builder flags for the side of the likeliest ending it is on (Losing side / Blowout script - "Some risk" or worse there)
    # carries the card's Some risk tag too
    try:
        import bsdata; BD = bsdata.load(SITE)
        FH = {f"{l['pl']}|{l['m']}|{int(float(l['ln'] or 1) + 0.5)}": {str(f[1]) for f in (l.get("fh") or []) if isinstance(f, (list, tuple)) and len(f) > 1} for l in BD["legs"] if not l.get("gl")}
        side, miss = 0, []
        for m in re.finditer(r'<div class="bestslip(?: [^"]*)?"', h):
            for chunk in re.split(r'(?=<span class="bpl[ "])|(?=<span class="bpwork")', div_at(h, m.start()))[1:]:
                km = re.search(r'class="addmini addbs" data-k="([^"]+)"', chunk)
                if not chunk.startswith('<span class="bpl') or not km: continue
                k = html.unescape(km.group(1)); t = FH.get(k) or set()
                if t & {"Losing side", "Blowout script"}:
                    side += 1
                    if 'class="bprk"' not in chunk: miss.append(k)
        check(not miss, f"every best-parlay leg the builder flags Losing side / Blowout script shows Some risk on the card ({side} such legs)" + (f": {miss[:4]}" if miss else ""))
    except Exception as e: print("note: builder flags not read - side-tag check skipped:", type(e).__name__, e)
    # owner 12/4 10:09 AM ("Yes use different legs"): a game whose kickoff forecast is HIGH under an open sky has no passing / receiving over
    # and no Over on its best parlay (the forecast the card used is filed in data/scripts-w<W>.json with the game's pre-kickoff read)
    import glob as _gl
    SCF = sorted(_gl.glob(os.path.join(SITE, "data", "scripts-w*.json")), key=lambda f: int(re.search(r"w(\d+)", os.path.basename(f)).group(1)))
    if SCF:
        G = json.load(open(SCF[-1])).get("games") or {}
        hi = {g for g, x in G.items() if (x.get("wx") or {}).get("risk") == "HIGH" and str((x.get("wx") or {}).get("roof") or "").lower() not in ("dome", "closed", "retractable")}
        WXM = ("Passing Yards", "Passing TDs", "Receiving Yards", "Receptions", "Longest Reception"); badw, nlegs = [], 0
        for gid in hi:
            i = h.find(f'id="{gid}"'); m = re.search(r'<div class="bestslip(?: [^"]*)?"', h[i:]) if i >= 0 else None
            if not m: continue
            for k in re.findall(r'class="addmini addbs" data-k="([^"]+)"', div_at(h, i + m.start())):
                k = html.unescape(k); pl, mk = k.split("|")[0], k.split("|")[1]; nlegs += 1
                if mk in WXM or (mk == "Total" and pl.startswith("Over")): badw.append((gid, k))
        check(not badw, f"no passing / receiving over and no Over on the best parlay of an open-air game with a HIGH forecast ({len(hi)} such games, {nlegs} legs)" + (f": {badw[:4]}" if badw else ""))
        # owner 12/4 10:22 AM ("Yes make sweep says better"): such a game's Sweep says line talks about the weather (the session's words, or
        # the kickoff forecast the boards add when the line does not)
        WXW = re.compile(r"\b(rain|rainy|wind|windy|gust|gusts|gusting|snow|snowy|storm|storms|weather|wet|sleet|forecast)\b", re.I); nsw, mute = 0, []
        for gid in hi:
            i = h.find(f'id="{gid}"'); e = h.find('<section class="card', i + 10) if i >= 0 else -1
            sw = re.search(r'<p class="sweepsays"><i>Sweep says</i>(.*?)</p>', h[i:e if e > 0 else None], re.S) if i >= 0 else None
            if not sw: continue
            nsw += 1
            if not WXW.search(html.unescape(re.sub(r"<[^>]+>", "", sw.group(1)))): mute.append(gid)
        check(not mute, f"every Sweep says line in an open-air game with a HIGH forecast talks about the weather ({nsw} lines)" + (f": {mute}" if mute else ""))
    else: print("note: no data/scripts-w*.json - weather check skipped")
else: print(f"note: no built boards page / zones file under {SITE} - page check skipped")
# ---- 1b. owner 12/4 9:27 AM (GB-NO card): "These best parlay legs are a lot bigger than all the other games" - the iPhone's own text
# autosizing. Every page turns it off: the boards page in its own styles, the others through the shared stylesheet.
def page_css(rel):
    p = os.path.join(SITE, rel)
    if not os.path.exists(p): return None
    h = open(p, encoding="utf-8").read(); css = h
    for href in re.findall(r'<link[^>]+rel="?stylesheet"?[^>]+href="(/[^"]+\.css)"', h) + re.findall(r'<link[^>]+href="(/[^"]+\.css)"[^>]+rel="?stylesheet"?', h):
        f = os.path.join(SITE, href.lstrip("/").split("?")[0])
        if os.path.exists(f): css += open(f, encoding="utf-8").read()
    return css
for rel in ("boards/index.html", "index.html", "build/index.html", "scripts/index.html"):
    css = page_css(rel)
    if css is None: print(f"note: no {rel} - skipped"); continue
    check(bool(re.search(r'html\{[^}]*-webkit-text-size-adjust:100%', css)), f"{rel}: iPhone text autosizing is off (html -webkit-text-size-adjust:100%)")
# ---- 2. the module against the builder's own numbers
B = os.path.join(HERE, "out", "builder_data.json"); IN = os.path.join(HERE, "in")
if os.path.exists(B) and os.path.exists(os.path.join(IN, "legsnaps.json")):
    D = json.load(open(B)); R = RC.load(IN); n = miss = 0; ex = []
    for l in D.get("legs", []):
        if l.get("gl") or l.get("m") not in RC.MARKETS or l.get("q") or l.get("p_model") is None or l.get("raw_p") is None: continue
        v = R.p(l["m"], l.get("ln"), l.get("proj")); n += 1
        if v is None or abs(v - l["raw_p"]) > 1e-9: miss += 1; ex.append((l.get("pl"), l["m"], l.get("ln"), l["raw_p"], v))
    check(n > 0 and not miss, f"ratiocal gives the builder's chance on {n} passing / rushing legs" + (f" - {miss} differ, e.g. {ex[:3]}" if miss else ""))
else: print("note: no out/builder_data.json + in/legsnaps.json beside the tests - builder comparison skipped")
# ---- 3. the module on made-up ratios
import tempfile
d = tempfile.mkdtemp(); hdr = ["Week", "Player", "Market", "Projection", "Actual", "Result", "Latest Snapshot"]
rows = [[str(1 + i % 9), f"P{i}", "Passing Yards", "200", str(140 + i), "HIT", "TRUE"] for i in range(160)] + [["1", "Q", "Rushing Yards", "50", "60", "HIT", "TRUE"]]
json.dump({"values": [hdr] + rows}, open(os.path.join(d, "legsnaps.json"), "w"))
R2 = RC.load(d)
check(R2.p("Rushing Yards", 40, 50) is None and R2.n("Rushing Yards") == 1, "no chance from a market with under 150 graded ratios")
ps = [R2.p("Passing Yards", ln, 200) for ln in (100, 150, 200, 250, 320)]
check(all(a >= b for a, b in zip(ps, ps[1:])), f"a lower line is never a smaller chance {ps}")
check(min(ps) >= 0.02 and max(ps) <= 0.98, "the chance stays inside 2-98%")
check(R2.p("Passing Yards", 200, 0) is None and R2.p("Passing Yards", 0, 200) is None, "no chance without a projection or a line")
print(f"bp_zones: {ok[0]} passed, {ok[1]} failed")
sys.exit(1 if ok[1] else 0)
