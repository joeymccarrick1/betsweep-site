#!/usr/bin/env python3
"""build_mismatch.py - the Mismatch Board, /mismatches/ (owner 11/30 9:11 AM, showing another capper's "Mismatch Algorithm" chart: "Can we
make something similar but way better on BetSweep?"; 9:33 AM: "Whatever's going to get us the most engagement (which typically are overs)
and win the most consistently").

What the research said (Weeks 6-11, our frozen FanDuel legs and the final box scores; one line per player and stat, the rung nearest even):
  * a plain "soft defense" over list loses: those overs hit about 46% against 52% priced; overs on matchups the weekly WR/CB chart grades
    FAVORABLE did worst of all (41% vs 52%) - the market already charges for the mismatch everybody can see.
  * two kinds of OVER beat the price: BUY LOW - he missed this line in each of his last three games and the model still likes the over
    (57% vs 50.5%); QUIET - a receiving-yards over the model likes (top quarter of edges) where the chart does not call the matchup favorable
    (56% vs 52%). Rushing- and passing-yards overs lose even when the model likes them (41% vs 52%), so they never make the board.
  * the under on the hyped WR/CB matchups won (62.5% vs 54%; 68% when the model also leaned under) - FADE IT.
So the page leads with the overs that win, shows the hyped matchups everyone is posting (with how much of the mismatch the price already
charges), and keeps the fade list below. Every section carries its own record, counted by these same rules from the graded weeks on every
build: a backtest before this page existed, the real thing from Week 13 on.

Reads out/builder_data.json (this week's legs, prices, the model, defense ranks), in/gamelog.json, in/wrcb.json, in/legsnaps.json,
in/undersnaps.json. Writes out/mismatch.html (placed at /mismatches/ by build_site.py) and out/mismatch.json.
"""
import json, os, math, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
E = lambda s: H.escape(str(s), quote=True)
LAUNCH = 13          # the first week the board was live; earlier weeks on the scorecard are a backtest
OVER_MK = ("Receiving Yards", "Receptions")      # the over markets the board will show (rushing / passing overs lose even with an edge)
UNDER_MK = {"Under Receiving Yards": "Receiving Yards", "Under Receptions": "Receptions"}
SHORT = {"Receiving Yards": "rec yds", "Receptions": "catches", "Rushing Yards": "rush yds", "Passing Yards": "pass yds"}
QUIET_EDGE = 0.01    # model edge (model % minus FanDuel %) for a QUIET over: the top quarter of edges in the backtest started at +1 point
BUY_EDGE = 0.0       # BUY LOW: the top half started at 0
FADE_EDGE = 0.0


def f(x):
    try: return float(x)
    except Exception: return 0.0


def vals(n):
    try: v = json.load(open(os.path.join(IN, n)))["values"]; return [dict(zip(v[0], r + [""] * (len(v[0]) - len(r)))) for r in v[1:]]
    except Exception: return []


def implied(o):
    o = f(o); return 100 / (o + 100) if o > 0 else (-o / (-o + 100) if o < 0 else 0.5)


def am(o):
    o = int(round(f(o))); return f"+{o}" if o > 0 else str(o)


def jsround(x): return int(math.floor(x + 0.5))


STAT = {"Receiving Yards": lambda g: f(g["Rec Yds"]), "Receptions": lambda g: f(g["Receptions"]), "Rushing Yards": lambda g: f(g["Rush Yds"]), "Passing Yards": lambda g: f(g["Pass Yds"])}
GL = vals("gamelog.json"); BYPL = {}
for g in GL: BYPL.setdefault(g["Player"], []).append(g)
CB = {}
for x in vals("wrcb.json"):
    try: CB[(int(x["Week"]), x["WR"])] = x
    except Exception: pass


def last3(pl, m, ln, w):
    gs = sorted([g for g in BYPL.get(pl, []) if f(g["Week"]) < w], key=lambda g: f(g["Week"]))
    if len(gs) < 3: return None, None
    l3 = gs[-3:]; return sum(STAT[m](g) >= ln for g in l3), [STAT[m](g) for g in l3]


def season(pl, m, ln, w):
    gs = [g for g in BYPL.get(pl, []) if f(g["Week"]) < w]
    if not gs: return None, 0, 0
    v = [STAT[m](g) for g in gs]; return sum(x >= ln for x in v), len(v), sum(v) / len(v)


def cbflag(w, pl):
    c = CB.get((w, pl)); return (c["CB Matchup Flag"] if c else ""), (c["Primary CB"] if c else "")


def nearest_even(cands):
    """one rung per player and stat: the line FanDuel prices nearest even (the backtest's line)"""
    best = {}
    for c in cands:
        k = (c["w"], c["pl"], c["m"])
        if k not in best or abs(c["imp"] - 0.5) < abs(best[k]["imp"] - 0.5): best[k] = c
    return list(best.values())


def classify_over(c):
    """the rules, the same for this week and for the scorecard"""
    if c["m"] not in OVER_MK: return None
    hits3, _ = last3(c["pl"], c["m"], c["ln"], c["w"]); edge = c["p"] - c["imp"]; fl, _ = cbflag(c["w"], c["pl"])
    if hits3 == 0 and edge >= BUY_EDGE: return "buy"
    if c["m"] == "Receiving Yards" and edge >= QUIET_EDGE and fl != "FAVORABLE": return "quiet"
    return None


# ---------------- the scorecard: the same rules on every graded week ----------------
def scorecard():
    weeks = {}
    rows = []
    for r in vals("legsnaps.json"):
        if r.get("Result") not in ("HIT", "MISS") or r.get("Market") not in OVER_MK: continue
        rows.append({"w": int(f(r["Week"])), "pl": r["Player"], "m": r["Market"], "ln": f(r["Line (X+)"]), "o": f(r["FanDuel odds"]), "imp": implied(r["FanDuel odds"]),
                     "p": f(r["Model % (hist-adj)"]), "hit": r["Result"] == "HIT"})
    for c in nearest_even(rows):
        s = classify_over(c)
        if s: weeks.setdefault(s, {}).setdefault(c["w"], []).append(c)
    gl = {(int(f(g["Week"])), g["Player"]): g for g in GL}
    urows = []
    for u in vals("undersnaps.json"):
        m = u.get("Market")
        if m not in OVER_MK: continue
        w = int(f(u["Week"])); g = gl.get((w, u["Player"]))
        if not g or not f(u.get("Under odds")): continue
        fl, _ = cbflag(w, u["Player"])
        if fl != "FAVORABLE": continue
        urows.append({"w": w, "pl": u["Player"], "m": m, "ln": f(u["Line"]), "o": f(u["Under odds"]), "imp": implied(u["Under odds"]), "p": f(u["Raw model under %"]), "hit": STAT[m](g) < f(u["Line"])})
    for c in nearest_even(urows):
        if c["p"] - c["imp"] >= FADE_EDGE: weeks.setdefault("fade", {}).setdefault(c["w"], []).append(c)
    out = {}
    for s, byw in weeks.items():
        allc = [c for v in byw.values() for c in v]
        units = sum(((100 / -c["o"]) if c["o"] < 0 else c["o"] / 100) if c["hit"] else -1 for c in allc)
        out[s] = {"n": len(allc), "hit": sum(c["hit"] for c in allc), "priced": round(sum(c["imp"] for c in allc) / max(1, len(allc)), 3), "units": round(units, 1),
                  "weeks": [{"w": w, "n": len(v), "hit": sum(c["hit"] for c in v)} for w, v in sorted(byw.items())]}
    return out


# ---------------- this week ----------------
D = json.load(open(os.path.join(OUT, "builder_data.json")))
W = int(D["week"]); KO = {g["gid"]: g.get("ko") for g in D["games"]}
LEGS = [l for l in D["legs"] if not l.get("gl") and l.get("pos") and l.get("o") is not None]


def started(l):
    import time; ko = KO.get(l["g"]); return bool(ko) and ko <= time.time() * 1000


def item(l, extra):
    k = f"{l['pl']}|{l['m']}|{jsround(l['ln'] or 1)}"
    return dict({"k": k, "pl": l["pl"], "pos": l["pos"], "tm": l["tm"], "opp": l["opp"], "g": l["g"], "m": l["m"], "ln": l["ln"], "o": l["o"], "p": round(l["p"], 3),
                 "bk": round(l["bk"], 3), "fd": (l.get("fd") or {}).get("u"), "ko": KO.get(l["g"]), "proj": (round(l["proj"], 1) if l.get("proj") is not None else None)}, **extra)


cands = [dict(l, w=W, imp=l["bk"]) for l in LEGS if l["m"] in OVER_MK and not started(l)]
buy, quiet = [], []
for c in nearest_even(cands):
    s = classify_over(c)
    if not s: continue
    h3, v3 = last3(c["pl"], c["m"], c["ln"], W); hs, ns, avg = season(c["pl"], c["m"], c["ln"], W); fl, cbn = cbflag(W, c["pl"])
    it = item(c, {"h3": h3, "v3": v3, "hs": hs, "ns": ns, "avg": round(avg, 1), "cb": fl, "cbn": cbn, "edge": round(c["p"] - c["bk"], 3)})
    (buy if s == "buy" else quiet).append(it)
buy.sort(key=lambda x: -x["edge"]); quiet.sort(key=lambda x: -x["edge"])
# the hyped matchups: what a mismatch chart would post - a FAVORABLE WR/CB matchup, or a top-6 defense to beat for that stat (season or last 3)
hyped = []
for c in nearest_even([dict(l, w=W, imp=l["bk"]) for l in LEGS if l["m"] in STAT and not started(l)]):
    fl, cbn = cbflag(W, c["pl"]); dr = c.get("dr") or [None, None]
    soft = [x for x in dr if x]; rank = min(soft) if soft else 99
    if fl != "FAVORABLE" and rank > 6: continue
    hs, ns, avg = season(c["pl"], c["m"], c["ln"], W)
    if not ns: continue
    raised = (c["ln"] - avg) / avg if avg else 0      # how far the line already sits above his own average
    hyped.append(item(c, {"cb": fl, "cbn": cbn, "dr": dr, "avg": round(avg, 1), "hs": hs, "ns": ns, "raised": round(raised, 3),
                          "score": round(min(99, 50 + (7 - min(rank, 7)) * 6 + (20 if fl == "FAVORABLE" else 0) + max(0, min(15, (hs / ns - 0.5) * 30)))), "mkt": c["m"]}))
_shown = {x["k"] for x in buy + quiet}; hyped = [x for x in hyped if x["k"] not in _shown]   # a leg shows once: an over the board backs is not also listed as hype
hyped.sort(key=lambda x: -x["score"]); hyped = hyped[:20]
fade = []
for c in nearest_even([dict(l, w=W, imp=l["bk"], m=UNDER_MK[l["m"]], um=l["m"]) for l in LEGS if l["m"] in UNDER_MK and not started(l)]):
    fl, cbn = cbflag(W, c["pl"])
    if fl != "FAVORABLE" or c["p"] - c["bk"] < FADE_EDGE: continue
    hs, ns, avg = season(c["pl"], c["m"], c["ln"], W)
    it = item(c, {"cb": fl, "cbn": cbn, "avg": round(avg, 1), "edge": round(c["p"] - c["bk"], 3)}); it["m"] = c["um"]; it["k"] = f"{c['pl']}|{c['um']}|{jsround(c['ln'] or 1)}"
    fade.append(it)
fade.sort(key=lambda x: -x["edge"])
SC = scorecard()
json.dump({"week": W, "buy": buy, "quiet": quiet, "hyped": hyped, "fade": fade, "record": SC}, open(os.path.join(OUT, "mismatch.json"), "w"), indent=1)


# ---------------- the page ----------------
try:
    import helmets as HM; hm = HM.hm
except Exception: hm = lambda t, cls="": ""


def rec_line(s, label):
    r = SC.get(s)
    if not r or not r["n"]: return '<p class="rec">No graded weeks yet.</p>'
    pre = [x for x in r["weeks"] if x["w"] < LAUNCH]; live = [x for x in r["weeks"] if x["w"] >= LAUNCH]
    pct = r["hit"] / r["n"] * 100
    bars = "".join(f'<i title="Week {x["w"]}: {x["hit"]} of {x["n"]}" class="{"up" if x["hit"] / x["n"] >= r["priced"] else "dn"}{" bt" if x["w"] < LAUNCH else ""}"><b style="height:{max(8, round(x["hit"] / x["n"] * 100))}%"></b><small>W{x["w"]}</small></i>' for x in r["weeks"])
    tag = "Backtest" if not live else ("Live" if not pre else "Backtest + live")
    return (f'<div class="rec"><div><b>{pct:.0f}%</b> hit <span>vs {r["priced"] * 100:.0f}% FanDuel priced</span><em>{r["hit"]} of {r["n"]} · {r["units"]:+.1f} units at 1 unit each · {tag}, Weeks {r["weeks"][0]["w"]}–{r["weeks"][-1]["w"]}</em></div>'
            f'<div class="wk" aria-label="by week">{bars}</div></div>')


def odds_cell(x):
    pj = f'<small class="pj">Proj <b>{x["proj"]:g}</b></small>' if x.get("proj") is not None else ""
    return f'<span class="px"><b>{E(am(x["o"]))}</b><small>model {round(x["p"] * 100)}% · FD {round(x["bk"] * 100)}%</small>{pj}</span>'


def add_btn(x): return f'<button type="button" class="add" data-k="{E(x["k"])}" aria-pressed="false">+ Slip</button>'


def leg_name(x, under=False):
    return f'{"Under " if under else ""}{E(SHORT.get(x["m"], x["m"]))} {"" if under else ""}{E(("%g" % x["ln"]) + ("" if under else "+"))}'


def card_over(x, kind):
    if kind == "buy":
        why = f'0 for his last 3 at this line ({", ".join("%g" % v for v in x["v3"])}) - the model still likes it'
    else:
        why = f'Model edge +{x["edge"] * 100:.1f} pts and a matchup nobody is hyping' + (f' (chart: {E(x["cb"].lower())})' if x["cb"] else "")
    season_txt = f'{x["hs"]}/{x["ns"]} this season' if x["ns"] else ""
    return (f'<li>{hm(x["tm"])}<div class="who"><a href="/player/{E(slug(x["pl"]))}/">{E(x["pl"])}</a> <small>{E(x["pos"])} · {E(x["tm"])} vs {E(x["opp"])}</small>'
            f'<span class="leg">{leg_name(x)}</span></div><div class="side">{odds_cell(x)}{add_btn(x)}</div><div class="more"><span class="why">{why}{(" · " + season_txt) if season_txt else ""}</span></div></li>')


def slug(n):
    import re
    s = re.sub(r"\.", "", n).strip(); s = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", s, flags=re.I); return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fd_all(xs):
    ok = [x for x in xs if x.get("fd")]
    if len(ok) < 2: return ""
    import urllib.parse as U
    q = []
    for i, x in enumerate(ok[:12]):
        p = dict(U.parse_qsl(U.urlparse(x["fd"]).query)); q.append(f'marketId[{i}]={U.quote(p.get("marketId", ""))}&selectionId[{i}]={U.quote(p.get("selectionId", ""))}')
    return "https://sportsbook.fanduel.com/addToBetslip?" + "&".join(q)


def section(sid, title, lede, xs, cardf, rec, empty):
    keys = "|".join(x["k"] for x in xs)
    acts = (f'<div class="acts"><button type="button" class="all" data-ks="{E(json.dumps([x["k"] for x in xs]))}">Add all {len(xs)} to slip</button></div>') if len(xs) > 1 else ""
    return (f'<section class="mm" id="{sid}"><header><h2>{title}</h2><p>{lede}</p></header>{rec_line(rec, title) if rec else ""}'
            + (f'<ul class="rows">{"".join(cardf(x) for x in xs)}</ul>{acts}' if xs else f'<p class="none">{empty}</p>') + '</section>')


def card_hyped(x):
    dr = x["dr"] or [None, None]
    why = []
    if x["cb"] == "FAVORABLE": why.append(f'WR/CB chart: favorable' + (f' vs {E(x["cbn"])}' if x["cbn"] else ""))
    if dr[0] and dr[0] <= 8: why.append(f'{E(x["opp"])} gives up the {ordinal(dr[0])}-most {E(SHORT.get(x["mkt"], x["mkt"]))} to {E(x["pos"])}s')
    elif dr[1] and dr[1] <= 6: why.append(f'{E(x["opp"])} gives up the {ordinal(dr[1])}-most {E(SHORT.get(x["mkt"], x["mkt"]))} to {E(x["pos"])}s over the last 3 weeks')
    pi = x["raised"]
    meter = max(0, min(100, round(50 + pi * 150)))
    verdict = "Priced in" if pi >= 0.08 else ("Partly priced" if pi >= -0.05 else "Still a gap")
    return (f'<li class="hy">{hm(x["tm"])}<div class="who"><a href="/player/{E(slug(x["pl"]))}/">{E(x["pl"])}</a> <small>{E(x["pos"])} · vs {E(x["opp"])}</small>'
            f'<span class="leg">{E(SHORT.get(x["mkt"], x["mkt"]))} {"%g" % x["ln"]}+ <span class="sc" title="Hype score, 0-99: how strong the matchup looks on paper - not a chance to win">hype score {x["score"]}/99</span></span></div><div class="side">{odds_cell(x)}{add_btn(x)}</div>'
            f'<div class="more"><span class="why">{" · ".join(why)}</span><span class="pi"><i style="left:calc({meter}% - 1px)"></i></span><span class="why"><b>{verdict}:</b> FanDuel set this line {abs(pi) * 100:.0f}% {"above" if pi >= 0 else "below"} his {x["avg"]:g} average</span></div></li>')


def ordinal(n):
    n = int(n); return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def card_fade(x):
    return (f'<li>{hm(x["tm"])}<div class="who"><a href="/player/{E(slug(x["pl"]))}/">{E(x["pl"])}</a> <small>{E(x["pos"])} · vs {E(x["opp"])}</small>'
            f'<span class="leg">Under {E(SHORT.get(x["m"], x["m"]))} {"%g" % x["ln"]}</span></div><div class="side">{odds_cell(x)}{add_btn(x)}</div><div class="more"><span class="why">The chart calls it favorable' + (f' vs {E(x["cbn"])}' if x["cbn"] else "") + f' - the model leans under (+{x["edge"] * 100:.1f} pts)</span></div></li>')


try:
    import account as ACCT; _link, _base = ACCT._base_css()
except Exception: _link, _base = "", ""
def _g(x, kind):
    return {"pl": x["pl"], "tm": x["tm"], "opp": x["opp"], "pos": x["pos"], "leg": (("Under " + SHORT.get(x["m"], x["m"]) + " " + ("%g" % x["ln"])) if kind == "fade" else (SHORT.get(x.get("mkt", x["m"]), x["m"]) + " " + ("%g" % x["ln"]) + "+")),
            "o": am(x["o"]), "p": round(x["p"] * 100), "bk": round(x["bk"] * 100), "score": x.get("score"), "dr": x.get("dr"), "raised": x.get("raised"), "avg": x.get("avg"), "proj": x.get("proj")}
def _r(sid):
    r = SC.get(sid)
    return {"hit": r["hit"], "n": r["n"], "priced": round(r["priced"] * 100), "units": r["units"], "bt": all(w["w"] < LAUNCH for w in r["weeks"])} if r and r["n"] else None
GFX = {"week": W, "set": getattr(__import__("helmets"), "SET", "nfl"), "sections": [
    {"id": "quiet", "t": "Quiet overs", "sub": "Rec-yds overs the model likes, in matchups nobody is hyping", "rows": [_g(x, "quiet") for x in quiet[:6]], "rec": _r("quiet")},
    {"id": "buy", "t": "Buy low", "sub": "0 for his last 3 at this line - the model still likes the over", "rows": [_g(x, "buy") for x in buy[:5]], "rec": _r("buy")},
    {"id": "hyped", "t": "Hyped matchups", "sub": "What the mismatch charts post - and how much FanDuel already charges", "rows": [_g(x, "hyped") for x in hyped[:10]], "rec": None},
    {"id": "fade", "t": "Fade it", "sub": "Unders on the hyped WR/CB matchups, where the model leans under", "rows": [_g(x, "fade") for x in fade[:4]], "rec": _r("fade")}]}
share = f"BetSweep Mismatch Board, Week {W}:\n" + "\n".join(f"{x['pl']} {SHORT.get(x['m'], x['m'])} {x['ln']:g}+ ({am(x['o'])})" for x in (buy + quiet)[:6]) + "\nbetsweep.co/mismatches/"
CSS = """
.mmw{max-width:820px;margin:14px auto 60px;padding:0 14px}
.mmw h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:34px;line-height:1;margin:6px 0 6px}
.mmw .lede{color:var(--mute);line-height:1.5;margin:0 0 12px;font-size:15px}
.mmw .jump{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px} .mmw .jump a{font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;text-transform:uppercase;text-decoration:none;color:var(--ink);border:1.5px solid var(--line);border-radius:999px;padding:7px 12px}
.mmw .jump a.b{background:var(--red);border-color:var(--red);color:#fff}
.mm{border:1.5px solid var(--line);border-radius:14px;background:var(--card);margin:0 0 16px;overflow:hidden;scroll-margin-top:120px}
.mm > header{padding:14px 14px 4px} .mm h2{font-family:var(--display);font-weight:800;font-size:26px;margin:0 0 4px;letter-spacing:.01em} .mm > header p{margin:0;color:var(--mute);font-size:14px;line-height:1.45}
.mm .rec{display:flex;gap:14px;align-items:flex-end;justify-content:space-between;margin:10px 14px 6px;padding:10px 12px;border-radius:10px;background:var(--bg);flex-wrap:wrap}
.mm .rec > div:first-child b{font-family:var(--display);font-weight:800;font-size:30px;line-height:1} .mm .rec span{color:var(--mute);font-size:13px;margin-left:4px} .mm .rec em{display:block;font-style:normal;font-size:12px;color:var(--mute);margin-top:3px}
.mm .rec p{margin:0} .mm .wk{display:flex;gap:4px;align-items:flex-end;height:44px} .mm .wk i{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;width:22px;height:100%;font-style:normal}
.mm .wk i b{display:block;width:14px;border-radius:3px 3px 0 0;background:var(--good,#2e9d5b)} .mm .wk i.dn b{background:var(--bad,#c0392b)} .mm .wk i.bt b{opacity:.55} .mm .wk small{font-size:10.5px;color:var(--mute)}
.mm .rows{list-style:none;margin:0;padding:0}
.mm .rows li{display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:2px 10px;align-items:start;padding:12px 14px;border-top:1px solid var(--line)} .mm .side{display:flex;flex-direction:column;align-items:flex-end;gap:6px} .mm .more{grid-column:2 / -1}
.mm .rows li .hm{width:30px;height:30px;background-size:contain;background-repeat:no-repeat;background-position:center;margin-top:2px}
.mm .who{min-width:0} .mm .who a{font-weight:700;font-size:16px;color:var(--ink);text-decoration:none} .mm .who small{color:var(--mute);font-size:12px}
.mm .leg{display:block;font-family:var(--display);font-weight:800;font-size:19px;letter-spacing:.01em;margin-top:1px} .mm .why{display:block;font-size:12.5px;color:var(--mute);line-height:1.4;margin-top:2px}
.mm .sc{display:inline-block;margin-left:6px;padding:0 7px;border-radius:6px;background:#1e8449;color:#fff;font-size:12px;vertical-align:2px}
.mm .pi{display:block;height:6px;border-radius:3px;background:linear-gradient(90deg,#1e8449,#b7950b 50%,#c0392b);margin:6px 0 2px;position:relative;max-width:240px} .mm .pi i{position:absolute;top:-3px;width:3px;height:12px;background:var(--ink);border-radius:2px;left:0}
.mm .px{display:flex;flex-direction:column;align-items:flex-end;text-align:right} .mm .px b{font-family:var(--display);font-weight:800;font-size:20px} .mm .px small{font-size:11px;color:var(--mute);white-space:nowrap} .mm .px small.pj{color:var(--ink);font-size:12px} .mm .px small.pj b{font-family:var(--display);font-weight:800;font-size:15px}
.mm .add{min-height:34px;padding:0 12px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.04em;text-transform:uppercase;cursor:pointer}
.mm .add[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.mm .acts{display:flex;gap:8px;flex-wrap:wrap;padding:10px 14px 14px;border-top:1px solid var(--line)} .mm .acts button,.mm .acts a{min-height:40px;padding:0 14px;border-radius:999px;border:0;background:var(--red);color:#fff;font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;text-transform:uppercase;display:inline-flex;align-items:center;text-decoration:none;cursor:pointer}
.mm .none{padding:10px 14px 16px;margin:0;color:var(--mute);font-size:14px;line-height:1.45}
.mmw .share{font:inherit;font-weight:700;font-size:14px;min-height:42px;padding:0 16px;border-radius:999px;border:0;background:var(--ink);color:var(--bg);cursor:pointer;margin:0 0 14px}
.mmov{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.72);display:flex;align-items:center;justify-content:center;padding:14px} .mmov .bx{max-width:560px;width:100%;max-height:100%;display:flex;flex-direction:column;gap:10px} .mmov img{width:100%;max-height:calc(100vh - 120px);object-fit:contain;border-radius:12px;background:#0f141c} .mmov .row{display:flex;gap:8px;flex-wrap:wrap;justify-content:center} .mmov button{font:inherit;font-weight:700;font-size:15px;min-height:44px;padding:0 16px;border-radius:999px;border:0;background:#efe9da;color:#0f141c;cursor:pointer} .mmov button.p{background:#d7332a;color:#fff}
.mmw .foot{font-size:12.5px;color:var(--mute);line-height:1.5}
@media (max-width:560px){ .mm .rows li{grid-template-columns:30px minmax(0,1fr) auto;gap:2px 8px} .mm .leg{font-size:17px} .mm .px b{font-size:18px} .mm .px small{white-space:normal;max-width:96px} }
"""
games_left = sorted({x["g"] for x in buy + quiet + hyped + fade})
page = f"""<title>Mismatch Board · Week {W} · BetSweep</title>
<meta name="description" content="The matchups everyone is posting, how much the price already charges for them, and the overs and unders that have actually beaten FanDuel's price, with the record.">
{_link}
<style>{_base}{CSS}</style>
<main class="mmw" data-week="{W}">
<h1>Mismatch Board</h1>
<p class="lede">Most mismatch charts list the softest defenses. FanDuel prices those in, and in our graded weeks the hyped overs lost. This board leads with the overs that have beaten the price, then shows the hyped matchups, and fades the ones that are overdone. Every list has its own record.</p>
<div class="jump"><a class="b" href="#quiet">Quiet overs</a><a href="#buy">Buy low</a><a href="#hyped">Hyped</a><a href="#fade">Fade it</a></div>
<button type="button" class="share" data-t="{E(share)}">Share the board (image)</button>
{section("quiet", "Quiet overs", "Receiving-yards overs the model likes most, in matchups nobody is hyping.", quiet, lambda x: card_over(x, "quiet"), "quiet", "No quiet overs left on this week's board.")}
{section("buy", "Buy low", "He missed this line in each of his last 3 games, but the model still likes the over. The market overreacts to a cold streak.", buy, lambda x: card_over(x, "buy"), "buy", "No buy-low overs left on this week's board.")}
{section("hyped", "Hyped matchups", "What the mismatch charts are posting: a favorable WR/CB matchup or a bottom-6 defense for the stat. The hype score (0-99) rates how strong the matchup looks on paper - defense rank, the WR/CB chart and his hit rate - not his chance to cash. The bar shows how much of it FanDuel already charges.", hyped, card_hyped, None, "No hyped matchups left on this week's board.")}
{section("fade", "Fade it", "Unders on the WR/CB matchups the chart calls favorable, where the model also leans under. The crowd is on the over.", fade, card_fade, "fade", "No fades left on this week's board.")}
<p class="foot">Lines are the rung FanDuel prices nearest even for each player and stat. Records count every leg the same rules would have picked in each graded week, at FanDuel's price when we froze it; weeks before Week {LAUNCH} are a backtest (lighter bars). Rushing- and passing-yards overs are left out: they lost even when the model liked them. {len(games_left)} game{"s" if len(games_left) != 1 else ""} on the board.</p>
</main>
<script>
(function(){{
  var W = {W}, KEY = 'bs_slipk_w' + W;
  function get(){{ try {{ var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; }} catch(e){{ return []; }} }}
  function put(a){{ try {{ localStorage.setItem(KEY, JSON.stringify(a)); }} catch(e){{}} try {{ window.dispatchEvent(new StorageEvent('storage', {{key: KEY}})); }} catch(e){{}} paint(); }}
  function paint(){{ var s = get(); [].forEach.call(document.querySelectorAll('.mm .add'), function(b){{ var on = s.indexOf(b.getAttribute('data-k')) >= 0; b.setAttribute('aria-pressed', on); b.textContent = on ? 'In slip' : '+ Slip'; }}); }}
  document.addEventListener('click', function(e){{
    var b = e.target.closest && e.target.closest('.mm .add');
    if(b){{ var k = b.getAttribute('data-k'), s = get(), i = s.indexOf(k); if(i >= 0) s.splice(i, 1); else s.push(k); put(s); return; }}
    var a = e.target.closest && e.target.closest('.mm .all');
    if(a){{ var s2 = get(); JSON.parse(a.getAttribute('data-ks')).forEach(function(k){{ if(s2.indexOf(k) < 0) s2.push(k); }}); put(s2); if(window.bsDrawer) window.bsDrawer.open(); return; }}
    var sh = e.target.closest && e.target.closest('.mmw .share');
    if(sh){{ gfx(sh.getAttribute('data-t')); }}
  }});
  window.addEventListener('storage', function(e){{ if(!e.key || e.key === KEY) paint(); }});
  /* owner 11/30 11:39 AM: "When I share the board can it share a graphic similar to Cody's that has everything there?" - the whole board
     drawn on one 1080-wide picture (sections, logos, lines, prices, model vs FanDuel, the records), shared as an image file */
  var G = __GFX__, TL = {{}}, LOGO = new Image(); LOGO.src = '/wordmark.png';
  function tlogo(t){{ t = ({{LAR: 'LA', WSH: 'WAS'}})[t] || t; if(!TL[t]){{ TL[t] = new Image(); TL[t].src = '/s/' + G.set + '/' + String(t).toLowerCase() + '-l.webp'; }} return TL[t]; }}
  function rr(x, X, Y, w, h, r){{ x.beginPath(); x.moveTo(X + r, Y); x.arcTo(X + w, Y, X + w, Y + h, r); x.arcTo(X + w, Y + h, X, Y + h, r); x.arcTo(X, Y + h, X, Y, r); x.arcTo(X, Y, X + w, Y, r); x.closePath(); }}
  function ord(n){{ n = +n; var s = (n % 100 >= 11 && n % 100 <= 13) ? 'th' : ({{1: 'st', 2: 'nd', 3: 'rd'}})[n % 10] || 'th'; return n + s; }}
  function draw(){{
    var W0 = 1080, pad = 44, rowH = 74, secs = G.sections.filter(function(s){{ return s.rows.length; }});
    var H0 = 250 + secs.reduce(function(a, s){{ return a + 142 + s.rows.length * rowH + 18; }}, 0) + 150;
    var c = document.createElement('canvas'); c.width = W0; c.height = H0; var x = c.getContext('2d');
    x.fillStyle = '#0f141c'; x.fillRect(0, 0, W0, H0);
    x.fillStyle = '#d7332a'; x.fillRect(0, 0, W0, 10);
    if(LOGO.complete && LOGO.naturalWidth){{ var lh = 62, lw = LOGO.naturalWidth * lh / LOGO.naturalHeight; x.drawImage(LOGO, pad, 40, lw, lh); }}
    else {{ x.fillStyle = '#d7332a'; x.font = 'italic 900 60px "Barlow Condensed", Impact, sans-serif'; x.fillText('BetSweep', pad, 92); }}
    x.fillStyle = '#efe9da'; x.font = 'italic 800 76px "Barlow Condensed", Impact, sans-serif'; x.fillText('MISMATCH BOARD', pad, 178);
    x.fillStyle = 'rgba(239,233,218,.65)'; x.font = '600 30px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('WEEK ' + G.week + '  \u00b7  THE OVERS THAT BEAT THE PRICE, THE HYPE, THE FADES', pad, 222);
    var y = 262;
    secs.forEach(function(s){{
      x.fillStyle = '#18202b'; rr(x, pad - 14, y, W0 - 2 * pad + 28, 128 + s.rows.length * rowH, 18); x.fill();
      x.fillStyle = s.id === 'hyped' ? '#e0a526' : (s.id === 'fade' ? '#7fb3ff' : '#3fbf74'); x.fillRect(pad - 14, y, 8, 128 + s.rows.length * rowH);
      x.fillStyle = '#efe9da'; x.font = '800 44px "Barlow Condensed", Impact, sans-serif'; x.fillText(s.t.toUpperCase(), pad + 6, y + 50);
      x.fillStyle = 'rgba(239,233,218,.6)'; x.font = '500 23px "IBM Plex Sans", Arial, sans-serif'; x.fillText(s.sub, pad + 6, y + 84);
      if(s.rec){{ var t1 = Math.round(s.rec.hit / s.rec.n * 100) + '% HIT', t2 = 'vs ' + s.rec.priced + '% priced \u00b7 ' + (s.rec.units >= 0 ? '+' : '') + s.rec.units + 'u' + (s.rec.bt ? ' \u00b7 backtest' : '');
        x.textAlign = 'right'; x.fillStyle = s.rec.hit / s.rec.n * 100 >= s.rec.priced ? '#3fbf74' : '#e05a4f'; x.font = '800 40px "Barlow Condensed", Impact, sans-serif'; x.fillText(t1, W0 - pad - 4, y + 48);
        x.fillStyle = 'rgba(239,233,218,.6)'; x.font = '500 20px "IBM Plex Sans", Arial, sans-serif'; x.fillText(t2, W0 - pad - 4, y + 80); x.textAlign = 'left'; }}
      x.fillStyle = 'rgba(239,233,218,.45)'; x.font = '700 17px "IBM Plex Sans", Arial, sans-serif'; x.fillText('PLAYER', pad + 84, y + 118); x.fillText('LINE', 455, y + 118);
      x.textAlign = 'center'; x.fillText('MODEL PROJ', 745, y + 118); if(s.id === 'hyped') x.fillText('HYPE SCORE', 868, y + 118); x.textAlign = 'right'; x.fillText('FD ODDS', W0 - pad - 4, y + 118); x.textAlign = 'left';
      var ry = y + 128;
      s.rows.forEach(function(r, i){{
        if(i){{ x.fillStyle = 'rgba(239,233,218,.08)'; x.fillRect(pad + 6, ry, W0 - 2 * pad - 12, 2); }}
        var im = tlogo(r.tm); if(im.complete && im.naturalWidth){{ var h = 46, w = Math.min(64, im.naturalWidth * h / im.naturalHeight); x.drawImage(im, pad + 6, ry + 14, w, h); }}
        x.fillStyle = '#efe9da'; x.font = '700 30px "IBM Plex Sans", Arial, sans-serif'; var nm = r.pl; while(x.measureText(nm).width > 330 && nm.length > 4) nm = nm.slice(0, -2) + '\u2026'; x.fillText(nm, pad + 84, ry + 36);
        x.fillStyle = 'rgba(239,233,218,.55)'; x.font = '500 20px "IBM Plex Sans", Arial, sans-serif';
        var sub = s.id === 'hyped' ? ((r.dr && r.dr[0] && r.dr[0] <= 8) ? r.opp + ' allows ' + ord(r.dr[0]) + '-most' : ('vs ' + r.opp)) + (r.raised != null ? (r.raised >= 0.08 ? ' \u00b7 priced in' : r.raised >= -0.05 ? ' \u00b7 partly priced' : ' \u00b7 still a gap') : '') : (r.pos + ' \u00b7 vs ' + r.opp + ' \u00b7 model ' + r.p + '% / FD ' + r.bk + '%');
        x.fillText(sub, pad + 84, ry + 62);
        x.fillStyle = '#efe9da'; x.font = '800 36px "Barlow Condensed", Impact, sans-serif'; var lg = r.leg.toUpperCase(); while(x.measureText(lg).width > 225 && lg.length > 4) lg = lg.slice(0, -1); x.fillText(lg, 455, ry + 48);
        if(r.proj != null){{ x.textAlign = 'center'; x.fillStyle = '#efe9da'; x.font = '800 34px "Barlow Condensed", Impact, sans-serif'; x.fillText(String(r.proj), 745, ry + 48); x.textAlign = 'left'; }}
        if(s.id === 'hyped' && r.score != null){{ x.fillStyle = r.score >= 75 ? '#1e8449' : '#2e9d5b'; rr(x, 826, ry + 18, 84, 40, 8); x.fill(); x.fillStyle = '#fff'; x.textAlign = 'center'; x.font = '800 28px "Barlow Condensed", Impact, sans-serif'; x.fillText(r.score, 868, ry + 48); x.textAlign = 'left'; }}
        x.textAlign = 'right'; x.fillStyle = '#efe9da'; x.font = '800 36px "Barlow Condensed", Impact, sans-serif'; x.fillText(r.o, W0 - pad - 4, ry + 48); x.textAlign = 'left';
        ry += rowH; }});
      y += 128 + s.rows.length * rowH + 30; }});
    x.fillStyle = 'rgba(239,233,218,.75)'; x.font = '600 28px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('betsweep.co/mismatches  \u00b7  21+  \u00b7  gamble responsibly', pad, H0 - 84);
    x.fillStyle = 'rgba(239,233,218,.45)'; x.font = '500 18px "IBM Plex Sans", Arial, sans-serif'; x.fillText('HYPE SCORE = how good the matchup looks on paper (defense rank, WR/CB chart, his hit rate), 0-99 - not a chance to win.', pad, H0 - 46); x.fillText('MODEL PROJ = BetSweep projection. Prices as of the build; records use the same rules every week.', pad, H0 - 18);
    return c; }}
  function gfx(txt){{
    var ov = document.createElement('div'); ov.className = 'mmov'; ov.innerHTML = '<div class="bx"><img alt="Mismatch Board graphic"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="text">Share as text</button><button type="button" data-a="close">Close</button></div></div>'; document.body.appendChild(ov);
    function render(){{ var c = draw(); ov._c = c; ov.querySelector('img').src = c.toDataURL('image/png'); }}
    var all = [LOGO].concat(G.sections.reduce(function(a, s){{ return a.concat(s.rows.map(function(r){{ return tlogo(r.tm); }})); }}, []));
    render(); all.forEach(function(im){{ if(!im.complete) im.addEventListener('load', function(){{ if(ov.parentNode) render(); }}); }});
    if(document.fonts && document.fonts.ready) document.fonts.ready.then(function(){{ if(ov.parentNode) render(); }});
    ov.addEventListener('click', function(ev){{ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if(ev.target === ov || a === 'close'){{ ov.remove(); return; }}
      if(a === 'text'){{ if(navigator.share) navigator.share({{text: txt}}).catch(function(){{}}); else {{ try {{ navigator.clipboard.writeText(txt); ev.target.textContent = 'Copied'; }} catch(x){{}} }} return; }}
      if(a === 'share') ov._c.toBlob(function(b){{ var fn = 'betsweep-mismatch-board-week-' + G.week + '.png', file = new File([b], fn, {{type: 'image/png'}});
        if(navigator.canShare && navigator.canShare({{files: [file]}})) navigator.share({{files: [file], text: 'BetSweep Mismatch Board, Week ' + G.week + ' - betsweep.co/mismatches/'}}).catch(function(){{}});
        else {{ var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){{ URL.revokeObjectURL(u); }}, 4000); }} }}, 'image/png'); }}); }}
  window.bsMismatchDraw = draw;
  paint();
}})();
</script>
"""
open(os.path.join(OUT, "mismatch.html"), "w").write(page.replace("__GFX__", json.dumps(GFX).replace("</", "<\\/")))
print(f"wrote out/mismatch.html: Week {W} - buy low {len(buy)}, quiet {len(quiet)}, hyped {len(hyped)}, fade {len(fade)}; record " +
      ", ".join(f"{s} {r['hit']}/{r['n']} vs {r['priced'] * 100:.0f}% priced" for s, r in SC.items()))
