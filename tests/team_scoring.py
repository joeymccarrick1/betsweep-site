#!/usr/bin/env python3
"""tests/team_scoring.py - My team re-scores the model's projections in the league's own scoring (12/4, brief #11 "check scoring formats").

The sheet's QB projection is in the sheet's own scoring ('AUTO - Settings': 25 pass yds a point, 6 a pass TD, -2 an INT); the page used to
re-score it as if it were 4-point TDs and no INTs, so in a Sleeper-default league every QB came out about 2 x TDs - 2 x INTs high.
  1. the page's data says which base it is in (qb0), and the QB rows are in it: fp = py x qb0.py + ptd x qb0.ptd + int x qb0.int + 0.1 ry + 6 rtd
  2. the page's own scorePlayer(), run in a browser, gives the points a league's settings say, from the stat line alone:
     QB 4-pt / -1 (Sleeper's default), 6-pt / -2, 4-pt / 0, 0.05 a pass yard; RB / WR full, half and no PPR; TE premium +0.5 for TEs only
Reads SITE/team/index.html, or out/team.html when there is no built site.
"""
import asyncio, json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
P = next((p for p in (os.path.join(SITE, "team", "index.html"), os.path.join(HERE, "out", "team.html")) if os.path.isfile(p)), None)
if not P: print("SKIP no team page"); sys.exit(0)
h = open(P, encoding="utf-8").read()
m = re.search(r"window\.__BS = (\{.*?\});</script>", h, re.S)
if not m:   # the built site moves the data to /team/data-<hash>.js
    f = re.search(r'<script src="(/team/data-[0-9a-f]+\.js)"', h)
    m = re.search(r"window\.__BS = (\{.*\});?\s*$", open(os.path.join(SITE, f.group(1).lstrip("/")), encoding="utf-8").read(), re.S) if f else None
D = json.loads(m.group(1))
Q0 = D.get("qb0"); check(bool(Q0) and set(Q0) == {"py", "ptd", "int"}, f"the page says which scoring its QB numbers are in ({Q0})")
Q0 = Q0 or {"py": 0.04, "ptd": 6, "int": -2}
qbs = [p for p in D["players"] if p.get("p") == "QB" and (p.get("fp") or 0) > 3]
fit = [p for p in qbs if abs(p["fp"] - (Q0["py"] * p["py"] + Q0["ptd"] * p["ptd"] + Q0["int"] * p["int"] + 0.1 * p["ry"] + 6 * p["rtd"])) <= 0.06]
check(qbs and len(fit) >= 0.95 * len(qbs), f"QB projections are in that scoring ({len(fit)} of {len(qbs)} rows add up)")
src = re.search(r"(  function sc\(s, k, d\)\{.*?\n  function scorePlayer\(p, s\)\{.*?\n  \}\n)", h, re.S)
check(bool(src), "the page's scoring functions are found")
LEAGUES = [("Sleeper default (4-pt TD, INT -1)", {}), ("6-pt TD, INT -2", {"pass_td": 6, "pass_int": -2}), ("4-pt TD, INT 0", {"pass_int": 0}),
           ("0.05 a pass yard", {"pass_yd": 0.05}), ("half PPR", {"rec": 0.5}), ("standard", {"rec": 0}), ("TE premium +0.5", {"bonus_rec_te": 0.5})]
def want(p, s):
    g = lambda k, d: s.get(k, d)
    v = (g("pass_yd", 0.04) * p["py"] + g("pass_td", 4) * p["ptd"] + g("pass_int", -1) * p["int"] + g("rush_yd", 0.1) * p["ry"] + g("rush_td", 6) * p["rtd"]
         + g("rec", 1) * p["rec"] + g("rec_yd", 0.1) * p["rcy"] + g("rec_td", 6) * p["rctd"] + (g("bonus_rec_te", 0) * p["rec"] if p["p"] == "TE" else 0))
    return max(0.0, v)
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page()
        sample = qbs[:25] + [p for p in D["players"] if p.get("p") in ("RB", "WR", "TE") and (p.get("fp") or 0) > 3][:60]
        res = await pg.evaluate("""([src, D, sample, leagues]) => { var f = new Function('D', src + '; return scorePlayer;'), sp = f(D);
            return leagues.map(function(L){ return sample.map(function(p){ return sp(p, L[1]); }); }); }""", [src.group(1) if src else "", D, sample, LEAGUES])
        for (name, s), got in zip(LEAGUES, res):
            # QBs: from the stat line alone. RB / WR / TE: the model's full-PPR total less what the league does not pay (their fp carries
            # haircuts the stat columns do not), so the check is on the difference the league makes.
            bad = []
            for p, g in zip(sample, got):
                exp = want(p, s) if p["p"] == "QB" else max(0.0, p["fp"] + (s.get("rec", 1) - 1) * p["rec"] + (s.get("bonus_rec_te", 0) * p["rec"] if p["p"] == "TE" else 0))
                if g is None or abs(g - exp) > 0.06: bad.append((p["n"], p["p"], round(g or 0, 2), round(exp, 2)))
            check(not bad, f"{name}: the page's points are the league's ({len(sample)} players)" + (f" - e.g. {bad[:3]}" if bad else ""))
        await b.close()
asyncio.run(run())

# 3. /team/compare/ ("Who should I start?", build_startsit.py), 12/4: one QB base for the projection, the FanDuel swap and the recent games
#    (4-pt pass TD, -1 INT). It used to show the projection in the sheet's base (6 / -2) beside games scored 4 / -2.
CP = next((p for p in (os.path.join(SITE, "team", "compare", "index.html"), os.path.join(HERE, "out", "startsit.html")) if os.path.isfile(p)), None)
CJ = next((p for p in (os.path.join(SITE, "team", "compare", "data.json"), os.path.join(HERE, "out", "startsit.json")) if os.path.isfile(p)), None)
if CP and CJ:
    ch = open(CP, encoding="utf-8").read(); CD = json.load(open(CJ))
    QS = CD.get("qbs"); check(QS == {"py": 0.04, "ptd": 4, "int": -1} and bool(CD.get("qb0")), f"the compare page's data names both QB bases (sheet {CD.get('qb0')}, page {QS})")
    QS = QS or {"py": 0.04, "ptd": 4, "int": -1}; CQ0 = CD.get("qb0") or Q0
    csrc = re.search(r"(  function qbAdj\(p\)\{.*?\n  function pts\(p\)\{.*?\}\n)", ch, re.S)
    check(bool(csrc), "the compare page's scoring functions are found")
    cq = [p for p in CD["players"] if p.get("p") == "QB" and (p.get("fp") or 0) > 3][:25]
    co = [p for p in CD["players"] if p.get("p") in ("RB", "WR", "TE") and (p.get("fp") or 0) > 3][:40]
    async def run2():
        from playwright.async_api import async_playwright
        async with async_playwright() as pw:
            b = await pw.chromium.launch(); pg = await b.new_page()
            r = await pg.evaluate("""([src, q0, qs, sample]) => [1, 0.5, 0].map(function(rec){ var f = new Function('Q0', 'QS', 'REC', 'TEP', src + '; return pts;')(q0, qs, rec, 0);
                return sample.map(function(p){ return f(p); }); })""", [csrc.group(1) if csrc else "", CQ0, QS, cq + co])
            # 12/5: the pass-TD switch (6 points) and the tight end premium (+0.5 a catch), full PPR
            r2 = await pg.evaluate("""([src, q0, qs, sample]) => { var q6 = Object.assign({}, qs, {ptd: 6}); var f = new Function('Q0', 'QS', 'REC', 'TEP', src + '; return pts;')(q0, q6, 1, 0.5);
                return sample.map(function(p){ return f(p); }); }""", [csrc.group(1) if csrc else "", CQ0, QS, cq + co])
            await b.close(); return r, r2
    res, res2 = asyncio.run(run2())
    bad = []
    for p, g in zip(cq + co, res2):
        exp = (QS["py"] * p["py"] + 6 * p["ptd"] + QS["int"] * p["int"] + 0.1 * p["ry"] + 6 * p["rtd"]) if p["p"] == "QB" else p["fp"] + (0.5 * p["rec"] if p["p"] == "TE" else 0)
        if g is None or abs(g - exp) > 0.06: bad.append((p["n"], round(g or 0, 2), round(exp, 2)))
    check(not bad and any(p["p"] == "TE" for p in co), "compare page switches: 6-point passing TDs re-score QBs, +0.5 a catch lifts tight ends only" + (f" - e.g. {bad[:3]}" if bad else ""))
    for rec, got in zip((1, 0.5, 0), res):
        bad = []
        for p, g in zip(cq + co, got):
            exp = (QS["py"] * p["py"] + QS["ptd"] * p["ptd"] + QS["int"] * p["int"] + 0.1 * p["ry"] + 6 * p["rtd"]) if p["p"] == "QB" else p["fp"] - (1 - rec) * p["rec"]
            if g is None or abs(g - exp) > 0.06: bad.append((p["n"], round(g or 0, 2), round(exp, 2)))
        check(not bad, f"compare page, {rec} a catch: QBs at 4-pt TD / -1 INT from the stat line, others from the model's total ({len(cq)} QBs, {len(co)} others)" + (f" - e.g. {bad[:3]}" if bad else ""))
    # the recent games under the same QB base, straight from the game log
    INP = os.environ.get("IN") or os.path.join(HERE, "in"); GL = os.path.join(INP, "gamelog.json")
    if os.path.isfile(GL):
        G = json.load(open(GL)); G = G.get("values", G) if isinstance(G, dict) else G; GH = {k: i for i, k in enumerate(G[0])}
        def gv(r, k):
            try: return float(str(r[GH[k]]).replace(",", "")) if k in GH and GH[k] < len(r) and str(r[GH[k]]).strip() != "" else 0.0
            except Exception: return 0.0
        nm = lambda s: re.sub(r"\s+", " ", re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", re.sub(r"\.", "", str(s)).strip(), flags=re.I)).lower().strip()
        logs = {}
        for r in G[1:]:
            try: logs[(nm(r[1]), int(float(r[0])))] = r
            except Exception: pass
        bad = []; n = 0
        for p in cq:
            for x in p.get("g") or []:
                r = logs.get((nm(p["n"]), int(x["w"])))
                if not r: continue
                n += 1
                exp = (QS["py"] * gv(r, "Pass Yds") + QS["ptd"] * gv(r, "Pass TD") + QS["int"] * gv(r, "INT") + 0.1 * gv(r, "Rush Yds") + 6 * gv(r, "Rush TD")
                       + gv(r, "Receptions") + 0.1 * gv(r, "Rec Yds") + 6 * gv(r, "Rec TD") + 2 * gv(r, "Pass 2PT"))
                if abs(exp - x["fp"]) > 0.11: bad.append((p["n"], x["w"], x["fp"], round(exp, 1)))
        check(n > 0 and not bad, f"compare page: QBs' recent games are scored the same way ({n} games)" + (f" - e.g. {bad[:3]}" if bad else ""))
else:
    print("SKIP no compare page")
print(f"team_scoring: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
