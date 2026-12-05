#!/usr/bin/env python3
"""BetSweep Parlay Builder — v2026-10-14.
Reads the same ./in dumps as build_boards.py (legboard, boards, scripts, corr, gameday, games.csv) and writes
out/builder.html: one self-contained page listing every FanDuel leg on the slate priced against the model, with a slip
that prices any combination (Gaussian copula with the model's same-game correlations, Monte Carlo in the browser).
Prints "wrote .../out/builder.html: L legs, G games, week W".
"""
import json, sys, html, re, csv, datetime, os
from zoneinfo import ZoneInfo
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
E = html.escape
def vals(n): return json.load(open(os.path.join(IN, n)))["values"]
def num(x):
    try: return float(str(x).replace("%", "").replace("+", "").replace(",", ""))
    except: return None
def pct(x):
    v = num(x)
    if v is None: return None
    return v / 100 if ("%" in str(x) or abs(v) > 1.5) else v
exec(open(os.path.join(HERE, "brand.py")).read())

try:
    import weekgate as _WG; _wg = _WG.clean(IN)   # 11/16: next week's prices (Thursday's game goes up early) stay out of this week's build
    if _wg: print(_WG.report(_wg))
except Exception as _e: print("warn: weekgate skipped:", _e)
boards = vals("boards.json"); WEEK = int(float(boards[1][1]))
scripts_raw = vals("scripts.json"); legs_raw = vals("legboard.json")
# 12/5 (owner: "I feel like we're missing some available legs"): the FanDuel rungs the Leg Board has no room for (1,600 rows; 687 cut on
# 12/5), priced the Leg Board's own way - only when this build first reproduces every yardage and catch rung already on the board
# (extra_rungs.py). They carry "XR" in a 19th column and a line in their flags saying so.
try:
    import extra_rungs as _XR
    _xr_rows, _XR_INFO = _XR.rows(IN, legs_raw)
    legs_raw = legs_raw + _xr_rows
    print(_XR.report(_XR_INFO))
except Exception as _e: _XR_INFO = {"skipped": f"{type(_e).__name__}: {_e}", "added": 0}; print("warn: extra rungs skipped:", _e)
try: CORR = {r[0]: num(r[1]) for r in vals("corr.json")[1:] if r and "|" in str(r[0])}
except Exception: CORR = {}
# 11/17: the four markets added 11/5 (Passing TDs, Completions, Interceptions, Rush Attempts) had no correlation code, so a
# quarterback's 2+ passing TDs and his 225+ yards were priced as unrelated legs - the model's chance for the pair too low, the same-game
# price estimate too high. research/newmkt_corr.py measures them on 2024-25 (checked against real joint hit rates) and writes
# research/newmkt_corr.json; a row in the sheet's own table always wins.
try:
    import flag_stats as _FLS; _FS = _FLS.text(globals().get("IN", "in"))   # 11/17: the graded numbers quoted in flags, counted on every build
except Exception as _e: import flag_stats as _FLS; _FS = dict(_FLS.DEFAULT); print("warn: flag numbers not counted, the 11/17 ones stay:", _e)
NEW_CODE = {"Passing TDs": "PTD", "Completions": "CMP", "Interceptions": "INT", "Rush Attempts": "ATT"}
# 11/19: these legs carried "sk": "nm", a key no game log has - so a Passing TDs leg opened to "0 of his last 0" with no picture and "No
# defensive game log". Each market now reads its own column of the sheet's game log (GL / DEF below).
NEW_SK = {"Passing TDs": "ptd", "Completions": "cmp", "Interceptions": "int", "Rush Attempts": "att"}
NEW_COL = {"ptd": ("Pass TD", "QB"), "cmp": ("Completions", "QB"), "int": ("INT", "QB"), "att": ("Rush Att", "RB")}   # stat key -> (game-log column, the position that gets it)
try:
    _NMC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "research", "newmkt_corr.json")))
    for _k, _rho, _ev in _NMC.get("rows", []): CORR.setdefault(_k, _rho)
except Exception as _e: _NMC = {}; print("warn: new-market correlations not read (those legs price as unrelated):", _e)
def normname(x):
    x = re.sub(r"\.", "", str(x)).strip(); x = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", x, flags=re.I); return re.sub(r"\s+", " ", x).lower().strip()
LINKS = {}
try:
    for r in vals("links.json")[1:]:
        if len(r) >= 7 and r[0] and (r[4] or (r[5] and r[6])):
            mm = re.search(r"[?&]marketId=([^&#]+)", str(r[4])); ss_ = re.search(r"[?&]selectionId=([^&#]+)", str(r[4]))
            LINKS[r[0]] = {"u": r[4], "m": mm.group(1) if mm else str(r[5]), "s": ss_.group(1) if ss_ else str(r[6])}
except Exception: pass
SNAPS = {}  # 'AUTO - Snap Trends': model name -> note when the snap-decline factor is < 1
try:
    for r in vals("snaps.json")[1:]:
        if len(r) >= 10 and r[0] and num(r[9]) is not None and num(r[9]) < 0.999:
            SNAPS[r[0]] = f"Snap share down: {num(r[5])*100:.0f}% of snaps over the last 2 games vs {num(r[4])*100:.0f}% for the season (last game {num(r[6])*100:.0f}%); projection trimmed {(1-num(r[9]))*100:.0f}%"
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import flags as FLAGS
    FE = FLAGS.Engine(IN, WEEK)
except Exception as e:
    print("warn: flags engine unavailable:", e); FE = None
PF = {}  # player -> [[kind, tag, text], ...] (sent once per player; legs carry only their line-specific flag)
def leg_flags(player, market, line, team, opp):
    """All flags for a leg from flags.py. The leg's 'w' (risk) text is the bad flags only, so the clean filter keeps its meaning."""
    if not FE: return []
    try:
        fl = FE.leg({"player": player, "market": market, "line": line, "team": team, "opp": opp})
        if player not in PF: PF[player] = [[f["k"], f["tag"], f["txt"]] for f in FE.player(player, team, None, opp)]
        return [[f["k"], f["tag"], f["txt"]] for f in fl]
    except Exception: return []
def line_flags(fl, player):
    """Only the flags not already in the player's list (the this-season hit rate for this exact line)."""
    base = {tuple(x) for x in PF.get(player, [])}
    return [x for x in fl if tuple(x) not in base]
GAMEDAY = {}
try:
    for r in vals("gameday.json")[1:]:
        if len(r) >= 4 and str(r[0]) == str(WEEK) and r[1]: GAMEDAY[r[1].strip().lower()] = r[3].strip().upper()
except Exception: pass

# players -> position, team (from the boards blocks); game order follows the scripts tab like the boards do
POS, TEAM_OF = {}, {}
for _f, _pos in (("proj_qb.json", "QB"), ("proj_rb.json", "RB"), ("proj_wr.json", "WR"), ("proj_te.json", "TE")):   # fallback for players not on a board block
    try:
        for _r in vals(_f)[1:]:
            if _r and _r[0]: POS.setdefault(_r[0], _pos)
    except Exception: pass
import fillin as FILLIN
FILLS = FILLIN.load(IN, WEEK); FILL_BY_STANDIN = FILLIN.by_standin(FILLS)
if FE: FE.FILLIN = {f["player"]: f["note"] for f in FILLS}
blocks = []; i = 0
while i < len(boards):
    r = boards[i]
    if r and str(r[0]).startswith("🏈") and " vs " in r[0]:
        m = re.match(r"🏈 (\w+) vs (\w+)", r[0]); j = i + 2; pl = []
        while j < len(boards) and boards[j] and boards[j][0] and "|" not in boards[j][0] and not str(boards[j][0]).startswith("🏈"):
            p = boards[j] + [""] * (17 - len(boards[j]))
            if p[0] in FILL_BY_STANDIN and FILL_BY_STANDIN[p[0]]["team"] == p[2]: p[0] = FILL_BY_STANDIN[p[0]]["player"]; p[7] = "FILL-IN STARTER"   # real starter takes the stand-in's row
            POS[p[0]] = p[3] or POS.get(p[0], ""); TEAM_OF[p[0]] = p[2]; pl.append(p); j += 1
        blocks.append((m.group(1), m.group(2), pl)); i = j
    else: i += 1
SCRIPTS = {}
for r in scripts_raw[1:]:
    if len(r) < 11 or not r[0]: continue
    SCRIPTS[r[0]] = (r[0], r[1], num(r[2]), num(r[3]), num(r[5]), num(r[6]), num(r[7]), num(r[8]), num(r[9]), r[10])
FORMULA = {}; FINJ = {}   # our own season-average team score ('AUTO - Market Team Points' col H), injury-adjusted by confidence.py (11/5)
try:
    import confidence as _CONF
    _cf = _CONF.Conf(IN, WEEK); FORMULA = dict(_cf.formula); FINJ = {t: {"pts": p, "why": w} for t, (p, w) in _cf.inj.items()}
except Exception as _e:
    print("warn: confidence formula unavailable, raw tab used:", _e)
    try:
        for _r in vals("teammkt.json")[1:]:
            if len(_r) >= 8 and _r[0] and num(_r[7]) is not None: FORMULA[_r[0]] = num(_r[7])
    except Exception: pass
GID = {}; GAMES = []
for a, b, pl in blocks:
    s = SCRIPTS.get(a) or SCRIPTS.get(b)
    if not s: continue
    if s[0] != a: a, b = b, a
    gid = f"{a}-{b}"; GID[a] = GID[b] = gid
    GAMES.append({"gid": gid, "a": a, "b": b, "pa": s[2], "pb": s[3], "tot": s[4], "probs": [s[5], s[6], s[7], s[8]], "most": s[9], "fa": FORMULA.get(a), "fb": FORMULA.get(b), "ia": FINJ.get(a), "ib": FINJ.get(b),
                  "na": NAMES.get(a, a), "nb": NAMES.get(b, b), "ca": list(TEAMCOL.get(a, ("#444", "#999"))), "cb": list(TEAMCOL.get(b, ("#444", "#999")))})
kick = {}
try:
    with open(os.path.join(IN, "games.csv"), newline="") as f:
        for g in csv.DictReader(f):
            if g["season"] == "2026" and g["week"] == str(WEEK) and g["game_type"] == "REG":
                hh, mm = g["gametime"].split(":"); ct = (int(hh) - 1) % 24; ap = "PM" if ct >= 12 else "AM"; h12 = ct - 12 if ct > 12 else (12 if ct == 0 else ct)
                dt = datetime.date.fromisoformat(g["gameday"])
                ko = int(datetime.datetime.fromisoformat(g["gameday"] + "T" + g["gametime"]).replace(tzinfo=ZoneInfo("America/New_York")).timestamp() * 1000)
                fin = ""
                if g.get("home_score") not in ("", None, "NA") and g.get("away_score") not in ("", None, "NA"):
                    hs, as_ = int(float(g["home_score"])), int(float(g["away_score"])); fin = f"{g['home_team']} {hs} – {g['away_team']} {as_}" if hs >= as_ else f"{g['away_team']} {as_} – {g['home_team']} {hs}"
                kick[frozenset([g["away_team"], g["home_team"]])] = (g["gameday"] + "T" + g["gametime"], f"{dt.strftime('%a')} {h12}:{mm} {ap}", ko, fin, g["home_team"], g["away_team"], str(g.get("location") or "").strip().lower() == "neutral")
except Exception: pass
for g in GAMES:
    k = kick.get(frozenset([g["a"], g["b"]])); g["kick"] = k[1] if k else ""; g["sort"] = k[0] if k else "9"; g["ko"] = k[2] if k else None; g["fin"] = k[3] if k else ""
    # audit 11/10: who is at home. a / b follow the scripts tab (alphabetical in practice), NOT away / home - the home page slate, the best
    # parlay, the teaser finder and the share cards printed "NYG @ WAS" for a game played at the Giants (11 of 14 games reversed in Week 10).
    # Every "@" label now reads home / away from here (nflverse schedule); nt = neutral site (print "vs").
    if k: g["home"], g["away"] = k[4], k[5]
    if k and k[6]: g["nt"] = 1
GAMES.sort(key=lambda g: g["sort"])
# owner 11/29 6:23 PM: "Can we have the rain animation on the parlay builder too" - the same header weather the boards, Today and Live wear
# (wxfx.py: rain, snow or wind only when the kickoff forecast plainly says so; none under a roof that can close)
try:
    import wxfx as _WXFX
    for _g in GAMES:
        _k = _WXFX.kind((FE.WX.get(frozenset([_g["a"], _g["b"]])) if FE else None) or {}, _g.get("ko"))
        if _k: _g["wx"] = _k
except Exception as _e: print("note: no header weather on the builder:", _e)

# defense ranks (season + last 3) and the per-player game log, for the matchup pill and the "last games" panel
RANKS, RANKS3 = {}, {}
try:
    rr = vals("ranks.json"); DCOL = {c: i for i, c in enumerate(rr[0][1:])}; blk = RANKS
    for r in rr[1:]:
        if not r: continue
        if str(r[0]).startswith("LAST 3"): blk = RANKS3; continue
        if r[0] in ("Defense", ""): continue
        if len(r) > 1 and num(r[1]) is not None: blk[r[0]] = [int(float(x)) if num(x) is not None else None for x in r[1:16]]
except Exception: DCOL = {}
try:                                # 12/5: a last-3 block that is all one rank (the sheet read an empty window) shows no L3 rank rather than "L3 #1"
    import rank_check as _RC
    if _RC.degenerate(RANKS3): print("warn: the defense ranks' last-3 block is all one rank - no L3 ranks on the builder (rank_check.py)"); RANKS3 = {}
except ImportError: pass
def rank_col(pos, m):
    if m == "Passing Yards": return "QB Pass Yds"
    if m == "Passing TDs" and pos == "QB": return "QB Pass TD"   # 11/19: the passing-TD legs get the matchup pill their table row already had
    if m == "Rushing Yards": return f"{pos} Rush Yds"
    if m in ("Receiving Yards", "Longest Reception"): return f"{pos} Rec Yds"
    if m == "Receptions": return f"{pos} Receptions"
    if m == "Anytime TD": return "QB Rush TD" if pos == "QB" else ("RB Rush TD" if pos == "RB" else f"{pos} Rec TD")
    return None
def dranks(pos, opp, m):
    c = rank_col(pos, m)
    if not c or c not in DCOL: return None
    a = RANKS.get(opp); b = RANKS3.get(opp)
    return [a[DCOL[c]] if a else None, b[DCOL[c]] if b else None]
GL = {}
try:
    gl = vals("gamelog.json"); GH = {c: i for i, c in enumerate(gl[0])}
    def gv(r, c):
        try: return float(r[GH[c]])
        except Exception: return None
    for r in gl[1:]:
        if len(r) < 17 or not r[1]: continue
        try: wk = int(float(r[0]))
        except Exception: continue
        if wk >= WEEK: continue
        GL.setdefault(r[1], []).append({"w": wk, "opp": r[GH["Opponent"]] if "Opponent" in GH else "", "pass": gv(r, "Pass Yds"), "rush": gv(r, "Rush Yds"),
                                         "rec": gv(r, "Receptions"), "recy": gv(r, "Rec Yds"), "long": gv(r, "Longest Rec") if "Longest Rec" in GH else None,
                                         "rr": (gv(r, "Rush Yds") or 0) + (gv(r, "Rec Yds") or 0), "td": (gv(r, "Rush TD") or 0) + (gv(r, "Rec TD") or 0)})
        _gpos = r[GH["Pos"]] if "Pos" in GH else ""
        if _gpos == "QB" and (gv(r, "Pass Att") or 0) < 15: _gpos = ""   # the same games the price counts (newmkt.py): 15+ attempts, so a cameo is not drawn as a zero
        for _sk, (_col, _p) in NEW_COL.items():
            if _p == _gpos and _col in GH: GL[r[1]][-1][_sk] = gv(r, _col)
    GL_KEEP = 10   # alpha plan step 6 (11/16): the leg-details picture draws up to ten games (was six; nothing else reads GL)
    for k in GL: GL[k] = sorted(GL[k], key=lambda g: -g["w"])[:GL_KEEP]
except Exception: pass
# defense: what each D allowed per game to each position, by stat (last 6 weeks), plus league per-game averages
DEF = {}; LG = {}
try:
    tmp = {}
    for r in gl[1:]:
        if len(r) < 17 or not r[1]: continue
        try: wk = int(float(r[0]))
        except Exception: continue
        if wk >= WEEK: continue
        pos = r[GH["Pos"]]; opp = r[GH["Opponent"]]; tm = r[GH["Team"]]
        if pos not in ("QB", "RB", "WR", "TE") or not opp: continue
        vals_ = {"pass": gv(r, "Pass Yds"), "rush": gv(r, "Rush Yds"), "rec": gv(r, "Receptions"), "recy": gv(r, "Rec Yds"),
                 "long": gv(r, "Longest Rec") if "Longest Rec" in GH else None, "td": (gv(r, "Rush TD") or 0) + (gv(r, "Rec TD") or 0)}
        for _sk, (_col, _p) in NEW_COL.items():   # 11/19: what a defence allowed in the newer markets (passing TDs, completions, interceptions thrown, carries)
            if _p == pos and _col in GH and (pos != "QB" or (gv(r, "Pass Att") or 0) >= 1): vals_[_sk] = gv(r, _col)
        for sk, v in vals_.items():
            if v is None: continue
            d = tmp.setdefault((opp, pos, sk, wk), {"w": wk, "vs": tm, "tot": 0.0, "top": "", "topv": None, "pl": []})
            d["tot"] += v
            if sk == "long": d["tot"] = max(d["tot"], v)   # longest reception allowed = max, not sum
            if d["topv"] is None or v > d["topv"]: d["topv"] = v; d["top"] = r[1]
            d["pl"].append([r[1].split(" ")[-1], round(v, 1)])
    for (opp, pos, sk, wk), d in tmp.items():
        DEF.setdefault(opp, {}).setdefault(pos, {}).setdefault(sk, []).append(d)
    for opp in DEF:
        for pos in DEF[opp]:
            for sk in DEF[opp][pos]:
                DEF[opp][pos][sk] = sorted(DEF[opp][pos][sk], key=lambda d: -d["w"])[:6]
                for d in DEF[opp][pos][sk]:
                    d["tot"] = round(d["tot"], 1); d["topv"] = round(d["topv"], 1) if d["topv"] is not None else None
                    d["pl"] = sorted(d["pl"], key=lambda x: -x[1])[:3]
    for (opp, pos, sk, wk), d in tmp.items():
        LG.setdefault(pos, {}).setdefault(sk, []).append(d["tot"])
    LG = {pos: {sk: round(sum(v) / len(v), 1) for sk, v in d.items() if v} for pos, d in LG.items()}
except Exception as e: DEF, LG = {}, {}
STAT_KEY = {"Passing Yards": "pass", "Rushing Yards": "rush", "Receiving Yards": "recy", "Receptions": "rec", "Longest Reception": "long", "Anytime TD": "td", "Rush + Rec Yards": "rr"}

CODE_OF = {"Passing Yards": "PASS", "Rushing Yards": "RUSH", "Receiving Yards": "RECYDS", "Receptions": "REC", "Longest Reception": "LONG", "Anytime TD": "TD", "Rush + Rec Yards": "RUSH"}   # RR shares the rush correlation code (dominant component for the RBs who get the market)
SHORT = {"Passing Yards": "Pass yds", "Rushing Yards": "Rush yds", "Receiving Yards": "Rec yds", "Receptions": "Rec", "Longest Reception": "Long rec", "Anytime TD": "Anytime TD", "Rush + Rec Yards": "Rush+rec yds", "Passing TDs": "Pass TDs", "Interceptions": "INTs", "Completions": "Completions", "Rush Attempts": "Rush att"}
LEGS = []
NM_ROWS = []   # 12/5: Leg Board rows with a FanDuel price and no model % - shown price-only (nmlegs.py), never in LEGS
_XR_NOTE = ["info", "Price", "FanDuel lists this rung, but the sheet's Leg Board holds 1,600 legs and trims the longest ladders to fit, so BetSweep "
            "prices it with the Leg Board's own formula (same projection, same calibration). FanDuel price from the betslip-link pull."]
for r in legs_raw[1:]:
    if len(r) < 17 or not r[0]: continue
    xr = len(r) > 18 and r[18] == "XR"
    r = r + [""] * (18 - len(r))
    p, book, odds = pct(r[10]), pct(r[12]), num(r[3])
    if p is None and book is not None and odds is not None and not xr and r[6] not in ("OUT", "BYE"): NM_ROWS.append(r); continue
    if p is None or book is None or odds is None: continue
    if r[6] in ("OUT", "BYE"): continue
    team = r[4]; gid = GID.get(team)
    if not gid: continue
    pos = POS.get(r[0], "")
    _fl = leg_flags(r[0], r[1], num(r[2]), team, r[5]) + ([_XR_NOTE] if xr else [])
    LEGS.append({"i": len(LEGS), "pl": r[0], "pos": pos, "tm": team, "opp": r[5], "g": gid, "m": r[1], "ms": SHORT.get(r[1], r[1]), "ln": num(r[2]), "o": int(odds),
                 "p": round(p, 4), "bk": round(book, 4), "e": round(p - book, 4), "w": "; ".join(f[2] for f in _fl if f[0] == "bad"), "fh": line_flags(_fl, r[0]), "proj": num(r[7]), "avg": num(r[8]), "n": num(r[9]),
                 "c": f"{pos}_{CODE_OF.get(r[1], '')}" if pos else "", "gd": GAMEDAY.get(r[0].lower(), ""),
                 "fd": LINKS.get(f"{normname(r[0])}|{r[1]}|{int(num(r[2]) or 1)}"), "dr": dranks(pos, r[5], r[1]), "sk": STAT_KEY.get(r[1], ""), **({"xr": 1} if xr else {})})
# Anytime TD for every player FanDuel prices, not only the ones in the Leg Board. The odds pull that feeds the Leg Board keeps prices inside a
# window (about -350 to +260), so most anytime TD scorers (+260 and longer) never reach it; the FanDuel Links tab carries every one with its
# price and betslip IDs. Same model math as the Leg Board: P(anytime TD) = 1 - exp(-(projected rush TD + rec TD)) from the Matchup Boards tab.
import math as _mth
_have = {(l["pl"], l["m"]) for l in LEGS}
OUT_NOW = set()
try:
    for r in vals("avail.json")[1:]:
        if len(r) > 4 and str(r[0]) == str(WEEK) and r[4].strip().upper() in ("OUT", "IR", "DOUBTFUL"): OUT_NOW.add(normname(r[1]))
except Exception: pass
MODEL_BY_NORM = {}
for a_, b_, pl_ in blocks:
    for q in pl_:
        lam = (num(q[13]) or 0) + (num(q[14]) or 0)
        if q[0] and q[3] in ("QB", "RB", "WR", "TE"): MODEL_BY_NORM[normname(q[0])] = (q[0], q[2], q[4], q[3], lam)
NATD_X = 0
try:
    for r in vals("links.json")[1:]:
        if len(r) < 8 or "|Anytime TD|" not in str(r[0]): continue
        nm = normname(r[1]); mdl = MODEL_BY_NORM.get(nm); odds = num(r[7])
        if not mdl or odds is None or nm in OUT_NOW: continue
        name, team, opp, pos, lam = mdl
        if (name, "Anytime TD") in _have or lam <= 0: continue
        gid = GID.get(team)
        if not gid: continue
        pm = 1 - _mth.exp(-lam); bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100))
        fl = leg_flags(name, "Anytime TD", 1, team, opp)
        fl = fl + [["info", "Price", f"FanDuel price from the betslip-link pull ({r[9] if len(r) > 9 else 'earlier'} CT); this price sits outside the odds window the Leg Board uses, so check it on FanDuel."]]
        LEGS.append({"i": len(LEGS), "pl": name, "pos": pos, "tm": team, "opp": opp, "g": gid, "m": "Anytime TD", "ms": "Anytime TD", "ln": 1, "o": int(odds),
                     "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": "; ".join(f[2] for f in fl if f[0] == "bad"), "fh": line_flags(fl, name), "proj": round(lam, 2), "avg": None, "n": None,
                     "c": f"{pos}_TD", "gd": GAMEDAY.get(name.lower(), ""), "fd": LINKS.get(r[0]), "dr": dranks(pos, opp, "Anytime TD"), "sk": "td"})
        _have.add((name, "Anytime TD")); NATD_X += 1
except Exception as e: print("warn: extra anytime TD legs skipped:", e)
print(f"anytime TD: {sum(1 for l in LEGS if l['m'] == 'Anytime TD')} legs ({NATD_X} added from the FanDuel Links tab beyond the Leg Board)")
# 2+ / 3+ TD scorer (owner 10/28): FanDuelOdds.gs v2026-10-28 writes FanDuel's "Over 1.5 / 2.5 touchdowns" prices to the Links tab as
# '2+ TD' / '3+ TD'. Same Poisson lambda as anytime: P(>=2) = 1 - e^-l(1 + l), P(>=3) = 1 - e^-l(1 + l + l^2/2).
NTD2 = 0
try:
    for r in vals("links.json")[1:]:
        if len(r) < 8 or not ("|2+ TD|" in str(r[0]) or "|3+ TD|" in str(r[0])): continue
        mk = "2+ TD" if "|2+ TD|" in str(r[0]) else "3+ TD"
        nm = normname(r[1]); mdl = MODEL_BY_NORM.get(nm); odds = num(r[7])
        if not mdl or odds is None or nm in OUT_NOW: continue
        name, team, opp, pos, lam = mdl
        if (name, mk) in _have or lam <= 0: continue
        gid = GID.get(team)
        if not gid: continue
        pm = 1 - _mth.exp(-lam) * (1 + lam) if mk == "2+ TD" else 1 - _mth.exp(-lam) * (1 + lam + lam * lam / 2)
        bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100))
        fl = leg_flags(name, "Anytime TD", 1, team, opp) + [["info", "Price", f"FanDuel {mk} price from the betslip-link pull ({r[9] if len(r) > 9 else 'earlier'} CT). Multi-TD games are rarer than a Poisson count says for most players - treat the model number as a ceiling."]]
        LEGS.append({"i": len(LEGS), "pl": name, "pos": pos, "tm": team, "opp": opp, "g": gid, "m": mk, "ms": mk, "ln": 1, "o": int(odds),
                     "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": "; ".join(f[2] for f in fl if f[0] == "bad"), "fh": line_flags(fl, name), "proj": round(lam, 2), "avg": None, "n": None,
                     "c": f"{pos}_TD", "gd": GAMEDAY.get(name.lower(), ""), "fd": LINKS.get(r[0]), "dr": dranks(pos, opp, "Anytime TD"), "sk": "td"})
        _have.add((name, mk)); NTD2 += 1
except Exception as e: print("warn: 2+/3+ TD legs skipped:", e)
print(f"2+/3+ TD: {NTD2} legs from the FanDuel Links tab")
# Replacement starters with no game log (fillin.py): price their FanDuel lines from the sheet's fill-in projection; every leg carries a risk flag
NFILL = 0
for f in FILLS:
    gid = GID.get(f["team"]); opp = next((g["b"] if g["a"] == f["team"] else g["a"] for g in GAMES if f["team"] in (g["a"], g["b"])), "")
    if not gid: continue
    for r in vals("links.json")[1:]:
        if len(r) < 8 or normname(r[1]) != normname(f["player"]) or r[2] not in ("Passing Yards", "Rushing Yards", "Anytime TD"): continue
        ln = num(r[3]) or 1; odds = num(r[7]); pm = FILLIN.prob(f, r[2], ln)
        if odds is None or pm is None or (f["player"], r[2], ln) in {(l["pl"], l["m"], l["ln"]) for l in LEGS}: continue
        bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100))
        fl = [["bad", "Fill-in starter", f["note"]], ["info", "Price", "FanDuel price from the betslip-link pull."]]
        LEGS.append({"i": len(LEGS), "pl": f["player"], "pos": f["pos"], "tm": f["team"], "opp": opp, "g": gid, "m": r[2], "ms": SHORT.get(r[2], r[2]), "ln": ln, "o": int(odds),
                     "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": f["note"], "fh": fl, "proj": round(f["proj"]["pass" if r[2] == "Passing Yards" else "rush" if r[2] == "Rushing Yards" else "rtd"], 2), "avg": None, "n": None,
                     "c": f"{f['pos']}_{CODE_OF.get(r[2], '')}", "gd": GAMEDAY.get(f["player"].lower(), ""), "fd": LINKS.get(r[0]), "dr": dranks(f["pos"], opp, r[2]), "sk": STAT_KEY.get(r[2], "")})
        NFILL += 1
    print(f"fill-in starter: {f['player']} ({f['team']}, for {f['for']}) priced on {f['standin']}'s fill-in projection - {NFILL} legs, all risk-flagged")
# Returning starters with no 2026 game log (returning.py): last year's share x this team's current volume, flagged, short-sample.
NRET = 0
try:
    import returning as RET
    PRIOR = RET.load_prior(HERE); TVOL = RET.team_volume(IN, WEEK); CV = RET.ladder_cv(LEGS)
    have_pl = {normname(l["pl"]) for l in LEGS}
    clr = {}   # cleared/questionable availability rows this week: name -> team (the only team source for a player who changed teams)
    for r in vals("avail.json")[1:]:
        if len(r) > 4 and str(r[0]) == str(WEEK) and r[1] and r[4].strip().upper() in ("CLEARED", "QUESTIONABLE", "ACTIVE"): clr[normname(r[1])] = r[2].strip()
    nick = {g["na"]: g["a"] for g in GAMES}; nick.update({g["nb"]: g["b"] for g in GAMES})
    by_name = {}
    for r in vals("links.json")[1:]:
        if len(r) < 9 or r[2] not in ("Receiving Yards", "Receptions", "Rushing Yards", "Anytime TD", "Rush + Rec Yards"): continue
        by_name.setdefault(r[1], []).append(r)
    for name, rs in by_name.items():
        nn = normname(name)
        if nn in have_pl or nn in OUT_NOW or name in GL or any(normname(k) == nn for k in GL): continue   # has a 2026 log: the model covers him
        pri = PRIOR["players"].get(name) or next((v for k, v in PRIOR["players"].items() if normname(k) == nn), None)
        if not pri: continue
        game_teams = [nick[n] for n in nick if n and n in str(rs[0][8])]
        team = clr.get(nn) or next((t for t in pri["teams"] if t in game_teams), None)
        if not team or team not in game_teams: continue
        pos = pri["pos"]; gid = GID.get(team); opp = next((g["b"] if g["a"] == team else g["a"] for g in GAMES if team in (g["a"], g["b"])), "")
        if not gid: continue
        pr = RET.project(name, team, pos, PRIOR, TVOL)
        if not pr: continue
        for r in rs:
            ln = num(r[3]) or 1; odds = num(r[7]); mk = r[2]
            if odds is None: continue
            pm = RET.prob(pr, mk, ln, CV)
            if pm is None: continue
            bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100))
            fl = leg_flags(name, mk, ln, team, opp)
            fl = [f for f in fl if not str(f[1]).endswith("game sample")] + [["watch", "Returning", pr["note"]], ["info", "Price", "FanDuel price from the betslip-link pull."]]
            proj = {"Receiving Yards": pr["recy"], "Rushing Yards": pr["rushy"], "Receptions": pr["rec"], "Anytime TD": pr["lam_td"], "Rush + Rec Yards": pr["recy"] + pr["rushy"]}[mk]
            LEGS.append({"i": len(LEGS), "pl": name, "pos": pos, "tm": team, "opp": opp, "g": gid, "m": mk, "ms": SHORT.get(mk, mk), "ln": ln, "o": int(odds),
                         "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": "; ".join(f[2] for f in fl if f[0] == "bad"), "fh": line_flags(fl, name), "proj": round(proj, 2), "avg": None, "n": 0,
                         "c": f"{pos}_{CODE_OF.get(mk, '')}", "gd": GAMEDAY.get(name.lower(), ""), "fd": LINKS.get(r[0]), "dr": dranks(pos, opp, mk if mk != "Rush + Rec Yards" else "Rushing Yards"), "sk": STAT_KEY.get(mk, ""), "ret": True})
            NRET += 1
        have_pl.add(nn)
        print(f"returning starter: {name} ({team} {pos}) priced from 2025 share x {team} volume - tgt {pr['tgt']:.1f}, rec yds {pr['recy']:.0f}, rush yds {pr['rushy']:.0f}, TD lambda {pr['lam_td']:.2f}")
    if NRET: print(f"returning starters: {NRET} legs")
except Exception as e: print("warn: returning-starter legs skipped:", e)
# owner 11/5 new markets: Passing TDs / Interceptions / Completions / Rush Attempts (FanDuelOdds.gs 2026-11-05 pulls them to the links tab).
# newmkt.py prices them (research/newmkt.py: walk-forward 2023-26, calibrated; TDs / INTs / completions beat the plain average). The shown %
# is blended with FanDuel's price by the calibration pass below, like every yardage market. Until the odds pull runs with the new markets this adds nothing.
NNM = 0
try:
    import newmkt as _NM
    _NMP = _NM.Pricer(IN, WEEK); _opp_of = {}; _ip_of = {}
    for _g in GAMES: _opp_of[_g["a"]] = (_g["b"], _g["gid"]); _opp_of[_g["b"]] = (_g["a"], _g["gid"]); _ip_of[_g["a"]] = _g.get("pa"); _ip_of[_g["b"]] = _g.get("pb")
    for r in vals("links.json")[1:]:
        if len(r) < 8 or r[2] not in _NM.P: continue
        name, mk = r[1], r[2]; ln = num(r[3]); odds = num(r[7])
        if ln is None or odds is None or normname(name) in OUT_NOW: continue
        tm = _NMP.team.get(name) or next((t for n, t in _NMP.team.items() if normname(n) == normname(name)), None)
        nm2 = name if name in _NMP.team else next((n for n in _NMP.team if normname(n) == normname(name)), name)
        # 11/24: the leg carries the model's name for the player, as every other leg does. FanDuel's "Joe Milton" made Passing TDs legs under
        # a name with no game log ("0 of his last 0") beside his yardage legs under "Joe Milton III", and a slip key the boards did not share.
        name = nm2
        # 11/14: the pricer takes a player's team from his last game log, so a traded QB (Kirk Cousins, LV -> MIN on 11/10) kept his old
        # team and his Passing TDs leg landed in LV-SEA while FanDuel lists it under Vikings @ Packers. The game named on the FanDuel row wins.
        _gt = [t for t in _opp_of if any(g["gid"] == _opp_of[t][1] and ((g["a"] == t and g.get("na") and g["na"] in str(r[8])) or (g["b"] == t and g.get("nb") and g["nb"] in str(r[8]))) for g in GAMES)]
        if _gt and tm not in _gt:
            tm = next((t for t in _gt if any(normname(x[0]) == normname(name) and x[1] == t for x in (vals("proj_qb.json")[1:] + vals("proj_rb.json")[1:] + vals("proj_wr.json")[1:] + vals("proj_te.json")[1:]) if len(x) > 1)), None)
        if not tm or tm not in _opp_of: continue
        opp, gid = _opp_of[tm]; _ip = _ip_of.get(tm) if mk == "Passing TDs" else None
        res = _NMP.prob(nm2, mk, ln, opp, _ip)
        if not res: continue
        raw, mean, ng, avg = res
        bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100)); pm = raw   # the calibration pass below blends it toward the price, like every leg
        pos = _NMP.pos.get(nm2, "")
        try: fl = leg_flags(name, mk, ln, tm, opp)
        except Exception: fl = []
        if mk == "Passing TDs":   # 11/19: priced off the market's team total (research/ptd_model.py), not his average alone
            _nt = (f"Projection {mean:.1f} passing TDs: {tm}'s {_ip:.1f}-point team total at FanDuel and his {avg:.1f} a game over {ng} starts. " if _ip else f"Projection {mean:.1f} passing TDs from his {avg:.1f} a game over {ng} starts (no team total posted yet, so a league-average one is assumed). ") + "Tested on 570 quarterback games, 2025-26: better than the league base rate at 1+, 2+, 3+ and 4+."
            fl = list(fl) + [["info", "How it is priced", _nt]]
        else: fl = list(fl) + [["info", "New market", f"Projection {mean:.1f} ({avg:.1f} per game over {ng} games, shrunk toward the league and adjusted for {opp}); tested 2023-26, calibrated."]]
        LEGS.append({"i": len(LEGS), "pl": name, "pos": pos, "tm": tm, "opp": opp, "g": gid, "m": mk, "ms": SHORT.get(mk, mk), "ln": ln, "o": int(odds),
                     "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": "; ".join(f[2] for f in fl if f[0] == "bad"), "fh": line_flags(fl, name),
                     "proj": round(mean, 2), "avg": round(avg, 2), "n": ng, "c": (f"{pos}_{NEW_CODE[mk]}" if pos and mk in NEW_CODE else ""), "gd": GAMEDAY.get(name.lower(), ""), "fd": LINKS.get(r[0]), "dr": dranks(pos, opp, mk), "sk": NEW_SK.get(mk, "nm")})
        NNM += 1
    print(f"new markets: {NNM} legs (passing TDs / INTs / completions / rush attempts)")
except Exception as e: print("warn: new markets skipped:", e)
# Rush + Rec Yards (owner request): FanDuel prices it, the Leg Board does not. Priced here as the sum of the player's rushing and receiving
# distributions: each component's mean is the model projection and its spread is backed out of the model's own alt-ladder probabilities for
# that player (probit fit of the rungs; fallback spread = 0.5x rush proj / 0.6x rec proj when a ladder is missing); components treated as
# independent (RB rush and rec yards are near-uncorrelated within a game). Legs come from 'AUTO - FanDuel Links' rows with market
# "Rush + Rec Yards" (FanDuelOdds.gs must pull player_rush_reception_yds + its alternate ladder); until then this block adds nothing.
NRR = 0
try:
    from statistics import median as _median, NormalDist as _ND
    _Z = _ND()
    def _sigma(pl, mkt, proj):
        zs = []
        for l in LEGS:
            if l["pl"] != pl or l["m"] != mkt or not (0.08 < l["p"] < 0.92) or l.get("alt"): continue
            z = _Z.inv_cdf(1 - l["p"])
            if abs(z) > 0.15: zs.append((float(l["ln"]) - proj) / z)
        zs = [z for z in zs if z > 0]
        return _median(zs) if len(zs) >= 2 else None
    _by_pl = {}
    for l in LEGS:
        if l["m"] in ("Rushing Yards", "Receiving Yards") and l.get("proj") is not None: _by_pl.setdefault(l["pl"], {})[l["m"]] = l
    for r in vals("links.json")[1:]:
        if len(r) < 8 or r[2] != "Rush + Rec Yards": continue
        name = r[1]; comp = _by_pl.get(name) or next((v for k, v in _by_pl.items() if normname(k) == normname(name)), None)
        if not comp or "Rushing Yards" not in comp or "Receiving Yards" not in comp: continue   # need both model projections
        ru, rc = comp["Rushing Yards"], comp["Receiving Yards"]
        if normname(name) in OUT_NOW: continue
        ln = num(r[3]); odds = num(r[7])
        if ln is None or odds is None: continue
        mu_r, mu_c = float(ru["proj"]), float(rc["proj"]); mu = mu_r + mu_c
        if mu <= 0: continue
        s_r = _sigma(ru["pl"], "Rushing Yards", mu_r) or 0.5 * max(mu_r, 5); s_c = _sigma(rc["pl"], "Receiving Yards", mu_c) or 0.6 * max(mu_c, 5)
        sd = (s_r ** 2 + s_c ** 2) ** 0.5
        pm = 1 - _Z.cdf((ln - 0.5 - mu) / sd)   # X+ means at least ln; continuity correction
        pm = min(0.97, max(0.03, pm))
        bk = (100 / (odds + 100)) if odds > 0 else (-odds / (-odds + 100))
        fl = leg_flags(ru["pl"], "Rush + Rec Yards", ln, ru["tm"], ru["opp"])
        fl = fl + [["info", "Combined", f"Priced as rushing ({mu_r:.0f}) + receiving ({mu_c:.0f}) projections; spread from the model's own alt ladders (rush ±{s_r:.0f}, rec ±{s_c:.0f}). Both-sides volume: receiving is {mu_c / mu * 100:.0f}% of the total."]]
        LEGS.append({"i": len(LEGS), "pl": ru["pl"], "pos": ru["pos"], "tm": ru["tm"], "opp": ru["opp"], "g": ru["g"], "m": "Rush + Rec Yards", "ms": SHORT["Rush + Rec Yards"], "ln": ln, "o": int(odds),
                     "p": round(pm, 4), "bk": round(bk, 4), "e": round(pm - bk, 4), "w": "; ".join(f[2] for f in fl if f[0] == "bad"), "fh": line_flags(fl, ru["pl"]), "proj": round(mu, 1),
                     "avg": round((ru.get("avg") or 0) + (rc.get("avg") or 0), 1) if ru.get("avg") is not None and rc.get("avg") is not None else None, "n": ru.get("n"),
                     "c": f"{ru['pos']}_RUSH", "gd": ru.get("gd", ""), "fd": LINKS.get(r[0]), "dr": dranks(ru["pos"], ru["opp"], "Rushing Yards"), "sk": "rr", "rr": {"rush": round(mu_r, 1), "rec": round(mu_c, 1), "rec_share": round(mu_c / mu, 2)}})
        NRR += 1
    if NRR: print(f"rush + rec yards: {NRR} legs priced from combined rush/rec projections")
except Exception as e: print("warn: rush + rec legs skipped:", e)
# First touchdown scorer legs from the first-TD model (out/firsttd_all.json, written by build_firsttd.py - run it first).
# Only players with a FanDuel first-TD price become legs (the builder prices every leg against FanDuel); two First TD legs in one game
# cannot both hit, and a player's First TD leg implies his Anytime TD - the slip math in the page handles both.
NFTD = 0
try:
    for f in json.load(open(os.path.join(OUT, "firsttd_all.json"))):
        if f.get("fd") is None or f.get("imp") is None: continue
        gid = GID.get(f["t"])
        if not gid: continue
        fdl = LINKS.get(f"{normname(f['n'])}|First TD|1") or ({"u": f.get("link") or "", "m": f["mid"], "s": f["sid"]} if f.get("mid") and f.get("sid") else None)
        LEGS.append({"i": len(LEGS), "pl": f["n"], "pos": f["p"], "tm": f["t"], "opp": f["o"], "g": gid, "m": "First TD", "ms": "First TD", "ln": 1, "o": int(f["fd"]),
                     "p": round(f["pr"], 4), "bk": round(f["imp"], 4), "e": round(f["pr"] - f["imp"], 4), "w": "; ".join(x[2] for x in leg_flags(f["n"], "First TD", 1, f["t"], f["o"]) if x[0] == "bad"), "fh": line_flags(leg_flags(f["n"], "First TD", 1, f["t"], f["o"]), f["n"]), "proj": None, "avg": None, "n": None,
                     "c": f"{f['p']}_FTD", "gd": GAMEDAY.get(f["n"].lower(), ""), "fd": fdl, "dr": dranks(f["p"], f["o"], "Anytime TD"), "sk": "td"})
        NFTD += 1
except Exception as e: print("warn: first TD legs skipped:", e)
stamp = datetime.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%a %-m/%-d %-I:%M %p")
NLINK = sum(1 for l in LEGS if l["fd"])
# ---- other books ('AUTO - Book Odds' via the sheet's FanDuelOdds.gs: DraftKings + Hard Rock rungs with prices, deep links and ids) ----
BOOKODDS = {}
try:
    for r in vals("bookodds.json")[1:]:
        if len(r) < 9 or not r[1]: continue
        BOOKODDS.setdefault(r[1], {})[r[0]] = {"o": num(r[5]), "u": r[6], "s": r[8], "e": r[9] if len(r) > 9 else ""}
except Exception as e: print("note: no book odds this run:", e)
NBK = 0
for l in LEGS:
    k = f"{normname(l['pl'])}|{l['m']}|{int(round(l['ln'] or 1))}" if l["m"] != "First TD" else f"{normname(l['pl'])}|First TD|1"
    b = BOOKODDS.get(k)
    if b:
        l["bks"] = {("dk" if bk == "draftkings" else "hr" if bk == "hardrockbet" else bk): {"o": int(v["o"]) if v["o"] is not None else None, "u": v["u"], "s": v["s"]} for bk, v in b.items() if v["o"] is not None}; NBK += 1
if BOOKODDS: print(f"book odds: {len(BOOKODDS)} rungs in the tab, {NBK} legs priced at DraftKings/Hard Rock")
# ---- per-market recalibration from the graded legs (11/4 audit): the model's rushing-yard hit chances assume a symmetric miss around the
# projection, but actual / projection has a median of 0.75-0.81 with a long right tail, and passing yards run 6-7% above projection. For those
# two markets the chance to clear a line is now read off the empirical actual/projection ratio distribution of the graded Weeks (in/legsnaps.json,
# one ratio per player-market-week). 3-fold test (train two weeks, test the third), log loss blended 50/50 with the book:
#   rushing  raw/book .7213 .6831 .6820  ->  emp/book .7083 .6779 .6654 (better in all three);  passing better in two of three.
# Receiving yards / receptions got WORSE with it, so they keep the model's own number. Revert if raw beats emp two graded weeks running.
try:
    import bisect as _bis
    _lf = vals("legsnaps.json"); _LH = {c: i for i, c in enumerate(_lf[0])}; _RAT = {"Rushing Yards": {}, "Passing Yards": {}}
    for _r in _lf[1:]:
        _r = _r + [""] * (len(_lf[0]) - len(_r))
        if str(_r[_LH["Latest Snapshot"]]).upper() != "TRUE" or _r[_LH["Result"]].upper() not in ("HIT", "MISS") or _r[_LH["Market"]] not in _RAT: continue
        _pj, _ac = num(_r[_LH["Projection"]]), num(_r[_LH["Actual"]])
        if not _pj or _pj <= 0 or _ac is None: continue
        _RAT[_r[_LH["Market"]]].setdefault((_r[_LH["Week"]], _r[_LH["Player"]]), _ac / _pj)
    _RAT = {m: sorted(d.values()) for m, d in _RAT.items()}
    _nre = 0
    for l in LEGS:
        _rat = _RAT.get(l.get("m")); 
        if not _rat or len(_rat) < 150 or l.get("gl") or l.get("p") is None or not l.get("proj") or l["proj"] <= 0 or not l.get("ln"): continue
        _x = l["ln"] / l["proj"]; _pe = 1 - _bis.bisect_left(_rat, _x) / len(_rat); _pe = min(max(_pe, 0.02), 0.98)
        l["p_model"] = l["p"]; l["p"] = round(_pe, 4); _nre += 1
    print(f"recalibrated from graded ratios: {_nre} rushing / passing legs ({', '.join(f'{m} n={len(v)} median {v[len(v)//2]:.2f}' for m, v in _RAT.items() if v)})")
except Exception as e: print("warn: ratio recalibration skipped:", e)
# ---- red-zone / opportunity TD model (rztd.py, owner 11/1 study -> 11/3): anytime-TD legs use the average of the projection model's Poisson
# chance and the red-zone model's (Weeks 6-8 graded legs: log loss 0.6057 vs 0.6124 raw, best Brier; see rztd.py for the revert rule) ----
try:
    import math
    import rztd as RZ
    _rz = json.load(open(os.path.join(OUT, "rztd.json")))
    if int(_rz.get("week", 0)) != WEEK: raise ValueError(f"out/rztd.json is for week {_rz.get('week')}, not {WEEK} - run python3 rztd.py {WEEK}")
    _nrz = 0
    for l in LEGS:
        if l.get("m") != "Anytime TD" or l.get("p") is None or "/" in l["pl"]: continue
        v = RZ.lookup(_rz["players"], l["pl"], l["tm"])
        if not v: continue
        _old = l["p"]; l["p"] = round((1 - RZ.RZ_W) * _old + RZ.RZ_W * v["p"], 4); l["rz"] = v["p"]; l["rzs"] = round(float(v.get("rz_share") or 0), 3); _nrz += 1
        # owner 11/6: the same red-zone view moves his 2+ / 3+ TD legs (Poisson mean from the anytime chance, before -> after)
        _lo, _ln = -math.log(max(1e-6, 1 - min(_old, 0.99))), -math.log(max(1e-6, 1 - min(l["p"], 0.99)))
        _P = lambda lam, k: 1 - math.exp(-lam) * (1 + lam + (lam * lam / 2 if k == 3 else 0))
        for _l2 in LEGS:
            if _l2.get("pl") == l["pl"] and _l2.get("tm") == l["tm"] and _l2.get("m") in ("2+ TD", "3+ TD") and _l2.get("p") is not None:
                _k = 2 if _l2["m"] == "2+ TD" else 3; _b0 = _P(_lo, _k)
                if _b0 > 0: _l2["p"] = round(min(0.95, _l2["p"] * _P(_ln, _k) / _b0), 4)
        l.setdefault("fh", []).append(["info", "Red-zone model", f"Red-zone model {v['p']*100:.0f}% (red-zone share {v['rz_share']*100:.0f}%, {v['opp_pg']:.0f} touches/g, team implied {v['impl']:.0f} pts) vs the projection model {_old*100:.0f}% - shown number is the average."])
    print(f"red-zone TD model: {_nrz} anytime-TD legs blended ({len(_rz['players'])} players in out/rztd.json)")
except Exception as e: print("warn: red-zone TD model not applied:", e)
# owner 11/6 Questionable translator (qtrans.py): FanDuel voids a prop when the player sits, so a Questionable player's legs are priced on the
# snaps he gets IF he plays (~88-90% of usual, research/q_translator.py) and carry a note with the chance he plays; Doubtful = 0 of 61 played.
try:
    import qtrans as _QT
    from statistics import NormalDist as _NDq
    _Zq = _NDq(); _QI = _QT.load(IN, WEEK); _nq = 0
    def _sdq(pl, m):   # the spread implied by the player's own ladder in this market (median over rungs away from the projection)
        zs = []
        for x in LEGS:
            if x.get("pl") != pl or x.get("m") != m or x.get("proj") is None or x.get("p") is None or not (0.08 < x["p"] < 0.92): continue
            cut = float(x["ln"]) if m.startswith("Under ") else float(x["ln"]) - 0.5
            zz = _Zq.inv_cdf(x["p"]) if m.startswith("Under ") else _Zq.inv_cdf(1 - x["p"])
            if abs(zz) > 0.3 and (cut - float(x["proj"])) / zz > 0: zs.append((cut - float(x["proj"])) / zz)
        zs.sort(); return zs[len(zs) // 2] if len(zs) >= 2 else None
    _SDQ = {}
    for l in LEGS:   # spreads from the untouched ladders first (the loop below changes p in place)
        if not l.get("gl") and l.get("p") is not None and _QI.get(_QT.norm(l["pl"])) and (l["pl"], l["m"]) not in _SDQ: _SDQ[(l["pl"], l["m"])] = _sdq(l["pl"], l["m"])
    for l in LEGS:
        if l.get("gl") or l.get("p") is None: continue
        q = _QI.get(_QT.norm(l["pl"]))
        if not q: continue
        l["q"] = [q["st"], q["ps"], q["play"]]
        l.setdefault("fh", []).append(["bad" if q["st"] == "D" else "watch", "Doubtful" if q["st"] == "D" else f"Q · plays ~{q['play']*100:.0f}%", q["txt"] + (" - this leg is priced on those reduced snaps." if q["st"] == "Q" else "")])
        if q["st"] != "Q" or not q["snap"]: continue
        r = q["snap"]; m = l["m"]; under = m.startswith("Under "); p0 = min(0.98, max(0.02, l["p"]))
        if m in ("Anytime TD", "First TD", "2+ TD"): l["p"] = round(1 - (1 - p0) ** r if m != "2+ TD" else p0 * r * r, 4); _nq += 1; continue
        mu, ln = l.get("proj"), l.get("ln")
        if mu is None or ln is None or float(mu) <= 0: continue
        mu, ln = float(mu), float(ln); cut = ln if under else ln - 0.5
        sd = _SDQ.get((l["pl"], m)) or max(0.6 * mu, 1.0)
        p0n = _Zq.cdf((cut - mu) / sd) if under else 1 - _Zq.cdf((cut - mu) / sd)   # the same normal at the full projection: keep the model's own % and move it by the change
        mu2 = mu * r; p1n = _Zq.cdf((cut - mu2) / sd) if under else 1 - _Zq.cdf((cut - mu2) / sd)
        l["p"] = round(min(0.98, max(0.02, p0 + (p1n - p0n))), 4); _nq += 1
    print(f"questionable translator: {len(_QI)} players on the report, {_nq} legs repriced")
except Exception as _e: print("warn: questionable translator skipped:", _e)
# ---- calibration: the shown Model % for every player-prop leg is the raw model blended toward FanDuel's price (calib.py; Weeks 5-6 Brier) ----
import calib as CALIB
for l in LEGS:
    if l.get("p") is None or l.get("bk") is None: continue
    l["raw_p"] = l["p"]; l["p"] = round(CALIB.shown(l["p"], l["bk"], l.get("m"), line=l.get("ln"), proj=l.get("proj"), player=l.get("pl")), 4); l["e"] = round(l["p"] - l["bk"], 4)
_nlad = CALIB.ladder_legs(LEGS, "pl", "m", "ln", "raw_p", "bk", "proj", "p", "e")   # 11/24: the floor cut never lifts a rung over the rung under it
# ---- FanDuel UNDERS on the main lines (owner 10/27) ------------------------------------------------------------------------------------
# 'AUTO - FanDuel Unders' (FanDuelOdds.gs v2026-10-27) carries each main line's Under price + betslip ids. A main line X.5 is the same event as
# the alt rung (X+1)+ on the Leg Board, so the under's model chance = 1 - that rung's model chance (raw = 1 - raw over; shown = the same
# 50/50 blend with the under's own price). Weeks 6-7 (all frozen rungs priced -135..+115): where the model sat 8+ pts below FanDuel's over
# price, the under won 57.1% / 60.8% (n=184 / 209) - the model's strongest signal (scratchpad tier/). Unders get "u": 1; the slip flips
# their correlations; markets are named "Under <market>" so they never collide with the over rung's slip key.
# The sheet shows 'Market ID' as a number and drops the last digit (42.619720881 -> 42.61972088); the Link column keeps the full id.
def _ufd(r):
    import re as _re
    link = str(r[10]) if len(r) > 10 else ""
    mm = _re.search(r"marketId=([\d.]+)", link); ms = _re.search(r"selectionId=(\d+)", link)
    m = mm.group(1) if mm else (str(r[8]) if len(r) > 8 and r[8] else ""); s = ms.group(1) if ms else (str(r[9]) if len(r) > 9 and r[9] else "")
    return {"u": link, "m": m, "s": s} if m and s else None
NUND = 0
try:
    _rung = {}
    for l in LEGS:
        if l.get("raw_p") is not None and l["m"] in ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions") and not l.get("gl"):
            _rung[(normname(l["pl"]), l["m"], int(round(l["ln"])))] = l
    # 11/10 (deep dive): the unders tab is pulled on its own schedule and on Tuesday 11/10 still held Week 9's rows (all 401 pulled
    # 11/5, kickoffs 11/5-11/9). Rows were joined to this week's ladder by player + market + line alone, so 15 of last week's lines went
    # on the Week 10 board with last week's prices and selection ids (Maye under 25.5 rushing at -114 was the Packers game's line), into
    # Beat the model, a Sweep says line and the unders freeze. A row now counts only when its own kickoff day is this game's day.
    _kday = {g["gid"]: datetime.datetime.fromtimestamp(g["ko"] / 1000, ZoneInfo("America/Chicago")) for g in GAMES if g.get("ko")}
    def _under_now(r, gid):
        m = re.search(r"(\d{1,2})/(\d{1,2})", str(r[7]) if len(r) > 7 else ""); k = _kday.get(gid)
        return bool(m and k and (int(m.group(1)), int(m.group(2))) == (k.month, k.day))
    NSTALE = 0; RUSH_UNDER_RATE = _FS["rush_under_rate"]   # 11/17: counted from the graded main lines on every build (flag_stats.py); was a typed 0.57
    for r in vals("unders.json")[1:]:
        if len(r) < 10: continue
        mk, pt, uo = r[2], num(r[3]), num(r[4])
        if mk not in ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions") or pt is None or uo is None: continue
        base = _rung.get((normname(r[1]), mk, int(_mth.floor(pt)) + 1))
        if not base or normname(base["pl"]) in OUT_NOW or base.get("status") == "OUT": continue
        if not _under_now(r, base["g"]): NSTALE += 1; continue
        bku = (100 / (uo + 100)) if uo > 0 else (-uo / (-uo + 100))
        ov = num(r[5]); bko = ((100 / (ov + 100)) if ov > 0 else (-ov / (-ov + 100))) if ov is not None else None
        raw_u = round(1 - base["raw_p"], 4)
        # owner 11/11 ("just do the first 2"): a rushing-yards under shows the flat rate these unders have hit, not the model's number.
        # Weeks 6-9, 312 main lines: the under won 57.1% (54.5-58.4% each week), but the model's number did not sort them - where it had
        # the over at 50%+ the under still hit 59%, its 70%+ unders hit 41% (n=17), its 60%+ went 13-15 at real prices in Week 9. raw_p
        # keeps the model's number so the Tuesday unders freeze and grade go on unchanged. Re-fit RUSH_UNDER_RATE when a week is graded.
        _flat = RUSH_UNDER_RATE if mk == "Rushing Yards" else None
        _shown = _flat if _flat is not None else CALIB.shown(raw_u, bku, "Under " + mk, line=pt, proj=base.get("proj"), player=base["pl"])
        LEGS.append({"i": len(LEGS), "pl": base["pl"], "pos": base["pos"], "tm": base["tm"], "opp": base["opp"], "g": base["g"], "m": "Under " + mk, "ms": SHORT.get(mk, mk),
                     "ln": pt, "o": int(uo), "raw_p": raw_u, "p": round(_shown, 4), "bk": round(bku, 4), "e": round(_shown - bku, 4), "u": 1, **({"flat": 1} if _flat is not None else {}),
                     "bko": round(bko, 4) if bko is not None else None, "w": "",
                     "fh": [["info", "Under", (f"FanDuel main line {pt:g}: under {('+' if uo > 0 else '')}{int(uo)}. Shown at {RUSH_UNDER_RATE * 100:.0f}%: {_FS['rush_under']}. The model's own number for this one ({(1 - base['raw_p']) * 100:.0f}%) has not sorted rushing unders, so it is not used." if _flat is not None else f"FanDuel main line {pt:g}: under {('+' if uo > 0 else '')}{int(uo)}. Model projects {base.get('proj')} - {(1 - base['raw_p']) * 100:.0f}% that he stays under {pt:g}.")]],
                     "proj": base.get("proj"), "avg": base.get("avg"), "n": base.get("n"), "c": base.get("c", ""), "gd": base.get("gd", ""),
                     "fd": _ufd(r), "dr": base.get("dr"), "sk": base.get("sk", "")})
        NUND += 1
    print(f"unders: {NUND} FanDuel main-line unders priced from the model ladder" + (f"; {NSTALE} rows left out because the unders tab still holds another week's lines for those players (owner: refresh the unders pull)" if NSTALE else ""))
    # 11/4 (owner: "test the unders properly"): freeze EVERY main-line under + over price with the model's under chance, so Tuesday can grade
    # both sides of the main line at real prices (appended to 'V2 - Unders Snapshots' by the runbook; graded by unders_check.py)
    try:
        _ko2 = {g["gid"]: g.get("ko") for g in GAMES}; _now2 = datetime.datetime.now(ZoneInfo("UTC")).timestamp() * 1000
        _st2 = datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M"); _urows = []
        for r in vals("unders.json")[1:]:
            if len(r) < 8: continue
            mk, pt, uo, ov = r[2], num(r[3]), num(r[4]), num(r[5])
            if mk not in ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions") or pt is None or uo is None: continue
            base = _rung.get((normname(r[1]), mk, int(_mth.floor(pt)) + 1)); gid = base["g"] if base else None
            if not gid or not _ko2.get(gid) or _ko2[gid] <= _now2: continue
            if not _under_now(r, gid): continue      # 11/10: never freeze another week's line as this week's
            _urows.append([WEEK, _st2, base["pl"], mk, pt, int(uo), int(ov) if ov is not None else "", gid, datetime.datetime.fromtimestamp(_ko2[gid] / 1000, ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M"), round(1 - base["raw_p"], 4), r[0], r[11] if len(r) > 11 else ""])
        json.dump({"header": ["Week", "Frozen at (CT)", "Player", "Market", "Line", "Under odds", "Over odds", "Game", "Kickoff (CT)", "Raw model under %", "Key", "Pulled (CT)"], "values": _urows}, open(os.path.join(OUT, "unders_rows.json"), "w"))
        print(f"wrote out/unders_rows.json: {len(_urows)} main-line unders not yet kicked off")
    except Exception as e: print("warn: unders_rows skipped:", e)
except FileNotFoundError: print("unders: no in/unders.json (FanDuelOdds.gs v2026-10-27 not installed yet)")
except Exception as e: print("warn: unders skipped:", e)
# ---- Model's Best tier (owner 10/27: "primarily FanDuel lines around -110"; tested on Weeks 6-7 graded legs, scratchpad tier/) ----
#  even: priced -135..+115 and the model is 8+ pts off FanDuel's price (raw model vs the over's implied %): below -> the UNDER, above -> the over
#        (unders 59.0% n=393, overs 54.8% n=104 over the two weeks)
#  td:   Anytime TD the model likes (raw >= FanDuel implied) at +200 or shorter: 55.6% hit, +34% (n=18, Weeks 6-7 - small sample).
#        Longer prices were dropped 10/27: the full Week 6 pool at any price went 9-79, and bigger model-vs-book gaps did worse.
#  safe: calibrated (shown) model % >= 65% - "top-end pulled down": raw 80%+ only hit 59%, the calibrated 65%+ hit 64-68% -,
#        raw >= price, no "Cleared this line in only" warning, best-edge rung per player+market: 64.9% hit, +3.3% (n=154)
NT = {"plus": 0, "even": 0, "td": 0, "safe": 0}
_safe_best = {}
# 11/4 audit of 4,929 graded legs (Weeks 6-8): Rushing Yards lost at every depth, both sides (-19% overs; Model's Best Week 8 rushing overs
# 24% hit, unders 31%) - out of every tier. The one cut that paid in all three weeks: plus-money legs (+150 or longer) where the raw model is
# 5+ points over FanDuel's implied %, in receptions / receiving yards / anytime TD / passing yards: 150 legs, 41% hit vs 32% implied, +31% at 1u.
# owner 11/15 (Kyren Williams 10+ receiving yards lost in a 34-6 Rams win the model had called "LA by 10+"): a running back catches
# fewer passes when his team is far ahead (it runs, and starters sit), so his receiving legs are a risk in a game the model's likeliest
# ending is his team by 10+. Rushing legs keep the player-level "Lead script" plus; for TDs the either-or pair with his backup covers it.
# owner 11/15: on a short-priced floor leg, the model sitting far above FanDuel is a warning, not an edge - where the two have disagreed
# FanDuel has been closer (calib.py), and the Week 10 misses were legs like this.
# owner 11/15 (near-zero rate): a floor leg is judged by how often the player finishes near nothing, not by how often he clears the line.
# Weeks 6-9, graded FanDuel legs at -180 or shorter with 4+ earlier games (1,289 legs): players who had finished under half the line in a
# third or more of their games hit 57.6% against a price of about 66% (8.8 pts under, negative in all four weeks, 151 legs); the rest hit
# 64-66%. "Cleared it 90%+ of the time" did not help at all (7.6 under). So the near-zero rate gets the flag and the clear rate does not.
_NZ_STAT = {"Receiving Yards": "Rec Yds", "Receptions": "Receptions", "Rushing Yards": "Rush Yds", "Passing Yards": "Pass Yds", "Rush + Rec Yards": "Rush+Rec Yds"}
_nnz = _ntr = 0
for l in LEGS:
    if l.get("gl") or l.get("o") is None or str(l.get("m", "")).startswith("Under") or not FE: continue
    _tr = FE.TREL.get((l.get("tm"), l.get("m")))
    if _tr:
        _n, _h, _b, _d = _tr; l["trl"] = round(_d * 100, 1)
        if _d <= -0.04: l.setdefault("fh", []).append(["watch", "Team under its prices", f"{l['tm']} {str(l['m']).lower()} legs have hit {_h} of {_n} ({100 * _h / _n:.0f}%) against {100 * _b / _n:.0f}% priced this season. {_FS['team']}"]); _ntr += 1
        elif _d >= 0.04: l.setdefault("fh", []).append(["info", "Team hitting its prices", f"{l['tm']} {str(l['m']).lower()} legs have hit {_h} of {_n} ({100 * _h / _n:.0f}%) against {100 * _b / _n:.0f}% priced this season."])
    if l["o"] > -180 or l.get("m") not in _NZ_STAT or not l.get("ln"): continue
    _gs = [g.get(_NZ_STAT[l["m"]]) or 0 for g in FE.games(l["pl"])]
    if len(_gs) < 4: continue
    _z = sum(1 for x in _gs if x < 0.5 * l["ln"]); l["nz"] = [_z, len(_gs)]
    if _z * 3 >= len(_gs):
        l.setdefault("fh", []).append(["bad", "Near-zero risk", f"Finished under half this line ({l['ln'] / 2:g}) in {_z} of {len(_gs)} games. {_FS['near_zero']}"]); _nnz += 1
    elif _z:
        l.setdefault("fh", []).append(["info", "Near-zero games", f"Finished under half this line ({l['ln'] / 2:g}) in {_z} of {len(_gs)} games."])
print(f"near-zero: {_nnz} floor legs flagged; team under its prices: {_ntr} legs")
# owner 11/15 ("We should've never bet on Atlanta" - KC by 10+ was the model's most likely ending and Atlanta lost 35-13): yardage overs on
# the team the model's most likely ending has LOSING by 10+. Weeks 6-9, graded FanDuel floor legs (-180 or shorter): 61.0% against a 70.7%
# price on that side (439 legs, 232 player-weeks, t -2.4) vs 67.9% on the projected big winner; by FanDuel spread, underdogs of 3+ hit 61.1%
# (57-66% in each of the four weeks) vs 67.6% for favorites of 3+. Receptions held up on the losing side (69.2%), so they are left alone.
try:
    _MOSTG = {g["gid"]: g.get("most") for g in GAMES}; _nls = 0
    for l in LEGS:
        if l.get("gl") or str(l.get("m", "")).startswith("Under") or l.get("m") not in ("Rushing Yards", "Receiving Yards", "Passing Yards", "Rush + Rec Yards", "Longest Reception"): continue
        if l.get("opp") and _MOSTG.get(l.get("g")) == f'{l["opp"]} by 10+':
            l.setdefault("fh", []).append(["bad", "Losing side", f"The model's most likely ending is {l['opp']} by 10+. {_FS['losing']}"]); _nls += 1
    print(f"losing side: {_nls} yardage legs flagged")
except Exception as _e: print("warn: losing-side flag skipped:", _e)
# owner 11/15 ("Yes build all of that"): the honest chance on every leg - what graded FanDuel legs at this price in this market have
# actually hit, nudged a little by the model (honest.py; the model's own chance stays in p / raw_p). br = that band rate, hp = the chance.
try:
    import honest as _HON
    _HN = _HON.load(globals().get("IN", "in")); _nh = 0
    for l in LEGS:
        if l.get("o") is None: continue
        _mp = l.get("raw_p") if l.get("raw_p") is not None else l.get("p")
        _b = _HN.band(l.get("m"), l["o"]); _c = _HN.chance(l.get("m"), l["o"], _mp)
        if _b is None: continue
        # 11/16: the band rate rides as "bnd". It was written to l["br"] for a day (11/15-16) - the SAME key the best-rung star reads as its EV
        # (trk() in the page script), so every graded leg wore "best rung +53% EV" with its band rate as the number. Never reuse "br".
        l["bnd"] = round(_b, 4); l["hp"] = round(_c, 4)
        if not l.get("gl") and _HN.ratio(l.get("m"), l["o"])[2] != "none":
            l.setdefault("fh", []).append(["info", "Price check", f"Legs at this price in this market have hit {_b * 100:.0f}% (FanDuel's price implies {_HON.implied(l['o']) * 100:.0f}%)."]); _nh += 1
        if not l.get("gl") and l.get("m") in _NZ_STAT and l.get("ln") and FE:
            _gz = [g.get(_NZ_STAT[l["m"]]) or 0 for g in FE.games(l["pl"])]
            if len(_gz) >= 4: l["nzr"] = round(sum(1 for x in _gz if x < 0.5 * l["ln"]) / len(_gz), 3)
    print(f"honest chance: {_nh} legs carry a price check ({_HN.n} graded legs behind the table)")
except Exception as _e: print("warn: honest chance skipped:", _e)
try:
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)   # owner 11/9 + 11/15: one file with every player's and team-market's record against its prices
    json.dump({"week": WEEK, "note": "hits minus the fair rate FanDuel's price implied, shrunk toward zero (players 12 phantom legs, team-markets 20); points",
               "players": {k: {"n": v[0], "hit": v[1], "priced": round(v[2], 1), "score": round(v[3] * 100, 1)} for k, v in sorted(FE.REL.items(), key=lambda x: -x[1][3])},
               "teams": {f"{k[0]}|{k[1]}": {"n": v[0], "hit": v[1], "priced": round(v[2], 1), "score": round(v[3] * 100, 1)} for k, v in sorted(FE.TREL.items(), key=lambda x: -x[1][3])}},
              open(os.path.join(OUT, "data", "reliability.json"), "w"), separators=(",", ":"))
except Exception as _e: print("warn: reliability file skipped:", _e)
_npg = 0
for l in LEGS:
    if l.get("gl") or l.get("o") is None or l["o"] > -180 or str(l.get("m", "")).startswith("Under"): continue
    _rp = l.get("raw_p") if l.get("raw_p") is not None else l.get("p")
    _imp = l.get("bk") or (-l["o"] / (-l["o"] + 100.0))  # FanDuel's chance with the vig taken out when we have it
    if _rp is not None and _rp - _imp >= 0.08:
        l.setdefault("fh", []).append(["watch", "Price gap", f"Model {_rp * 100:.0f}% vs FanDuel {_imp * 100:.0f}% on a floor leg: when they disagree this much FanDuel has usually been closer, so check what the price knows."]); _npg += 1
print(f"price gap: {_npg} floor legs flagged")
_MOST = {g["gid"]: g.get("most") for g in GAMES}
_nbl = 0
for l in LEGS:
    if l.get("gl") or l.get("pos") != "RB" or str(l.get("m", "")).startswith("Under"): continue
    if l.get("m") in ("Receiving Yards", "Receptions", "Longest Reception") and l.get("tm") and _MOST.get(l.get("g")) == f'{l["tm"]} by 10+':
        l.setdefault("fh", []).append(["bad", "Blowout script", f'Model\'s likeliest ending is {l["tm"]} by 10+: a back\'s catches drop when his team is far ahead.']); _nbl += 1
print(f"blowout script: {_nbl} running-back receiving legs flagged")
# owner 11/6 edge map (edgemap.py): every model-edge leg gets its zone from the graded record of edges in its market x price band;
# a losing-zone leg never makes a Model's Best tier, a quick build or a listed parlay, and every edge leg shows the record behind it.
try:
    import edgemap as _EMAP
    _EM = _EMAP.load(IN, WEEK); _nz = {"g": 0, "r": 0, "n": 0}
    for l in LEGS:
        if l.get("gl") or l.get("o") is None: continue
        _z = _EM.zone(l["m"], l["o"], l.get("raw_p") if l.get("raw_p") is not None else l.get("p"))
        if not _z: continue
        l["z"] = [_z["z"], _z["roi"], _z["n"]]; _nz[_z["z"]] += 1
        if _z["z"] in ("g", "r"): l.setdefault("fh", []).append(["good" if _z["z"] == "g" else "bad", "Proven zone" if _z["z"] == "g" else "Losing zone", _z["txt"]])
    print(f"edge map: {_nz['g']} legs in proven zones, {_nz['r']} in losing zones, {_nz['n']} neutral")
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)   # risk.js flags listed-parlay legs in losing zones on every page (data/zones.json)
    json.dump({"week": WEEK, "zones": {f"{l['pl']}|{l['m']}|{int(round(float(l.get('ln') or 1)))}": l["z"] for l in LEGS if l.get("z") and l["z"][0] in ("g", "r")}}, open(os.path.join(OUT, "data", "zones.json"), "w"), separators=(",", ":"))
except Exception as _e: print("warn: edge map skipped:", _e)
_PLUS_MK = ("Receiving Yards", "Receptions", "Passing Yards", "Anytime TD")   # 11/17: Longest Reception out here too (owner 11/1: the model's weakest market; the page never listed it)
# owner 11/17 ("no shot DJ Giddens scores. I want players that are actually getting snaps, red zone looks, or potential for a long
# touchdown"): the second plus-money pick of Week 11 was a back on 7% of snaps at +3300, model 11% against 3% priced. Plus-tier TD
# legs longer than +600 had gone 2 for 41 in Weeks 9-10. A touchdown leg makes a Model's Best tier only with one of three things:
# real snaps (40%+ projected), red-zone work (15%+ of his team's red-zone chances on 20%+ of snaps), or a long-score record (a
# 30+ yard catch in two or more games this season on 25%+ of snaps).
_LONG = {}
try:
    for _r in gl[1:]:
        try:
            if float(_r[GH["Longest Rec"]] or 0) >= 30: _LONG[_r[GH["Player"]]] = _LONG.get(_r[GH["Player"]], 0) + 1
        except Exception: pass
except Exception as _e: print("warn: long-catch record not read:", _e)
try: _TDSN = json.load(open(os.path.join(OUT, "projsnaps.json")))["players"]   # projected snap shares (build_boards.py runs first)
except Exception as _e: _TDSN = {}; print("warn: TD role rule has no snap projections (run build_boards.py first):", _e)
def td_role(l):
    sn = (_TDSN.get(l["pl"]) or {}).get("proj") or 0
    if sn >= 0.40 and l.get("pos") != "QB": return "snaps"   # a quarterback is on the field every snap; for him only red-zone work counts
    if (l.get("rzs") or 0) >= 0.15 and sn >= 0.20: return "red zone"
    if _LONG.get(l["pl"], 0) >= 2 and sn >= 0.25: return "long score"
    return None
_SAFE_FLOOR = -200   # 11/18: the short-priced tier takes no leg at this price or shorter (see the tier rule below)
def _safe_role_ok(l):
    """11/18: the 11/15 near-zero rule for EVERY short-priced pick. The flag above only looks at legs priced -180 or shorter, and with the
    -200 cap most of this tier now sits between -130 and -179: four games on record, and under half this line in fewer than a third."""
    if not FE or l.get("m") not in _NZ_STAT or not l.get("ln"): return True
    if not l.get("nz"):
        _g = [g.get(_NZ_STAT[l["m"]]) or 0 for g in FE.games(l["pl"])]; l["nz"] = [sum(1 for x in _g if x < 0.5 * l["ln"]), len(_g)]
    return l["nz"][1] >= 4 and l["nz"][0] * 3 < l["nz"][1]
_td_out = []
for l in LEGS:
    if l.get("m") in ("Anytime TD", "First TD", "2+ TD", "3+ TD") and not l.get("gl") and "/" not in l["pl"] and " or " not in l["pl"]:
        l["tdr"] = td_role(l)
        if not l["tdr"] and l["m"] == "Anytime TD" and l.get("raw_p") is not None and l.get("bk") is not None and l["raw_p"] - l["bk"] >= 0.05: _td_out.append(f"{l['pl']} {l.get('o'):+d}")
print(f"TD role rule: {sum(1 for l in LEGS if l.get('tdr'))} touchdown legs have snaps / red-zone work / a long-score record; kept out of the tiers for none of them: {', '.join(_td_out[:12]) or 'nobody'}")
# owner 11/28 1:15 AM ("Yes keep players like Emanuel Wilson off"; his anytime TD at +2000 led Model's Best while ESPN's depth chart listed
# him third, behind two backs who had come back): a player the depth chart has moved down gets no tier. That is a running back ESPN lists
# behind others while our numbers still treat him as the lead (depth_check.py, "Depth chart: demoted") or a quarterback who is not the
# starter ("Depth chart: not the starter"): his recent numbers came from a role he no longer holds. Every pick list reads the tier
# (Model's Best, Today's looks, the home teaser, the short-priced pool), so he is put forward nowhere; his legs stay in the builder, on
# the boards and on his page with the flag, for anyone who disagrees with the depth chart.
_DEPTH_DOWN = ("Depth chart: demoted", "Depth chart: not the starter")
def _depth_flags(pl, fs):
    try: return FE.strip_overruled(pl, fs) if FE else fs    # a flag the owner's notes have overruled does not count
    except Exception: return fs
_DEPTH_OUT = {pl for pl, fs in PF.items() if any(len(f) > 1 and str(f[1]) in _DEPTH_DOWN for f in (_depth_flags(pl, fs or []) or []))}
print(f"depth chart rule: no tier for {len(_DEPTH_OUT)} player(s) the depth chart has moved down: {', '.join(sorted(_DEPTH_OUT)[:12]) or 'nobody'}")
for l in LEGS:
    if l.get("gl") or l.get("raw_p") is None or l.get("bk") is None or l.get("status") in ("OUT", "BYE"): continue
    if l.get("pl") in _DEPTH_OUT: continue   # 11/28: moved down the depth chart - no tier (see above)
    o = l.get("o")
    if l["m"] == "Rushing Yards" or l.get("ms") == "Rush yds": continue
    if (l.get("z") or [""])[0] == "r": continue   # 11/6 edge map: never a tier pick from a losing zone
    if l["m"] == "Anytime TD" and not l.get("tdr"): continue   # 11/17: no role, no tier (see td_role)
    # 11/17: the number the card SHOWS must agree - Schultz 20+ longest reception sat in this tier at "model 25%, book 29%, edge -4"
    # (raw model 38%, pulled under the price by the market's own calibration)
    if not l.get("u") and l["m"] in _PLUS_MK and o is not None and o >= 150 and l["raw_p"] - l["bk"] >= 0.05 and (l.get("e") or 0) > 0 and "/" not in l["pl"]: l["tier"] = "plus"; continue
    if l.get("u"):
        bo = l.get("bko") if l.get("bko") is not None else 1 - l["bk"]
        if o is not None and -135 <= o <= 115 and bo - (1 - l["raw_p"]) >= 0.08: l["tier"] = "even"
    elif l["m"] == "Anytime TD":
        if l["raw_p"] >= l["bk"] and "/" not in l["pl"] and o is not None and o <= 200: l["tier"] = "td"
    elif l["m"] in ("Passing Yards", "Receiving Yards", "Receptions"):   # owner 11/1: Longest Reception out (the model's weakest market); 11/4: Rushing Yards out
        if o is not None and -135 <= o <= 115 and l["raw_p"] - l["bk"] >= 0.08: l["tier"] = "even"
        # 11/18 (research/floor_depth.py section 5c): this tier's picks priced -200 or shorter went 112 of 185 (60.5%) against a 71.6% price,
        # -28.1 units, losing in all five graded weeks (-7.3 / -7.4 / -7.2 / -0.1 / -6.0); its picks priced longer than -200 went 54 of 71
        # (76.1% against 63.7%), +13.7 units, no losing week (+3.5 / +2.7 / +2.8 / +4.8 / 0.0). The tighter the cap the better it did
        # (-285: -0.04 a leg, -257: +0.03, -233: +0.06, -200: +0.19). -200 is the line the rest of the site already draws for a floor leg
        # (honest.FLOOR_ODDS, the best-parlay rule of 11/15 in build_boards), and Week 10 - graded after that rule - agreed (10 of 16 against
        # 27 of 44). So a short-priced pick is a favourite the model likes at -130 to -199, not a heavy one.
        # Same morning: a pick here carries none of the builder's own red flags. Seven of the twelve picks on Wednesday's board did (losing side,
        # near-zero risk, backup QB, blowout script, tough matchup, cleared 2 of 10) - legs the owner's "low-risk legs only" rule (11/7) keeps out
        # of every slip. The two with a graded record are under their prices in every week counted (flag_stats.py: near-zero 61% against 70%,
        # 247 legs, 5 of 5 weeks; yardage floors on the losing side 60% against 70%). The red flag is judged rung by rung, so a player whose
        # deepest rung is flagged can still come in at another.
        elif ((l.get("p") or 0) >= 0.65 and l["raw_p"] >= l["bk"] and o is not None and o > _SAFE_FLOOR and "Cleared this line in only" not in (l.get("w") or "")
              and not any(f[0] == "bad" for f in (l.get("fh") or [])) and _safe_role_ok(l)):
            k = (l["pl"], l["m"])
            if k not in _safe_best or l["raw_p"] - l["bk"] > _safe_best[k]["raw_p"] - _safe_best[k]["bk"]: _safe_best[k] = l
for l in _safe_best.values():
    if not l.get("tier"): l["tier"] = "safe"
# 11/18 (owner 9:09 AM, the house-slip trial - PROMO_DESK.md rule 3): the legs a trial slip is built from get their own mark so they can
# be found in the builder. -130 to -199, an over in a graded market, and the model likes it: a short-priced tier pick, or the raw model
# 8+ points over FanDuel (42 of 60, ahead in all five weeks; passing yards only as a tier pick). No red flag, a real role, one rung per
# player and market (the biggest lead). l["sp"] = 1.
_sp_best = {}
for l in LEGS:
    if l.get("gl") or l.get("u") or l.get("m") not in ("Receiving Yards", "Receptions", "Passing Yards") or l.get("raw_p") is None or l.get("bk") is None: continue
    _o = l.get("o")
    if _o is None or not (-199 <= _o <= -130) or l.get("status") in ("OUT", "BYE") or (l.get("z") or [""])[0] == "r" or l.get("pl") in _DEPTH_OUT: continue
    if not (l.get("tier") == "safe" or (l["raw_p"] - l["bk"] >= 0.08 and l["m"] != "Passing Yards")): continue
    if any(f[0] == "bad" for f in (l.get("fh") or [])) or "Cleared this line in only" in (l.get("w") or "") or not _safe_role_ok(l): continue
    _k = (l["pl"], l["m"])
    if l.get("tier") == "safe" or _k not in _sp_best or (_sp_best[_k].get("tier") != "safe" and l["raw_p"] - l["bk"] > _sp_best[_k]["raw_p"] - _sp_best[_k]["bk"]): _sp_best[_k] = l
for l in _sp_best.values(): l["sp"] = 1
print(f"sweep pool (trial): {len(_sp_best)} legs")
for l in LEGS:
    if l.get("tier"): NT[l["tier"]] += 1
print(f"model's best: {NT['plus']} plus-money edges, {NT['even']} even-odds (overs + unders), {NT['td']} TDs, {NT['safe']} short-priced legs")
# frozen copy of the tier for its own scorecard (appended to 'V2 - Model Best Picks' by the runbook, graded by build_season.py)
try:
    _ko = {g["gid"]: g.get("ko") for g in GAMES}; _now = datetime.datetime.now(ZoneInfo("UTC")).timestamp() * 1000
    _stamp = datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M")
    # owner 11/3 (three-book consensus test): DraftKings / Hard Rock implied % on the same leg + line, and the mean of every book that
    # prices it, frozen beside FanDuel's so build_season can test consensus-vs-FanDuel as the "market" in the blend after 2 graded weeks.
    def _bimp(o):
        try: o = float(o)
        except Exception: return None
        return round(100 / (o + 100) if o > 0 else -o / (-o + 100), 4)
    def _books(l):
        dk = _bimp(((l.get("bks") or {}).get("dk") or {}).get("o")); hr = _bimp(((l.get("bks") or {}).get("hr") or {}).get("o"))
        xs = [x for x in (l["bk"], dk, hr) if x is not None]
        return ["" if dk is None else dk, "" if hr is None else hr, round(sum(xs) / len(xs), 4)]
    _rows = [[WEEK, _stamp, l["g"], l["pl"], l["tm"], l["m"], l["ln"], l["o"], round(l["raw_p"], 4), round(l["bk"], 4), l["tier"],
              datetime.datetime.fromtimestamp(_ko[l["g"]] / 1000, ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M") if _ko.get(l["g"]) else ""] + _books(l)
             for l in LEGS if l.get("tier") and _ko.get(l["g"]) and _ko[l["g"]] > _now]
    json.dump({"header": ["Week", "Frozen at (CT)", "Game", "Player", "Team", "Market", "Line", "Odds", "Raw model %", "Book implied %", "Tier", "Kickoff (CT)", "DK implied %", "HR implied %", "Consensus implied %"], "values": _rows},
              open(os.path.join(OUT, "best_rows.json"), "w"))
    print(f"wrote out/best_rows.json: {len(_rows)} Model's Best legs not yet kicked off")
except Exception as e: print("warn: best_rows skipped:", e)
# ---- nearest DraftKings / Hard Rock line for legs those books do not post at our rung (hrswap.py): the send links use it automatically, the slip note says so ----
import hrswap as HRSWAP
_LAD = {}
for l in LEGS:
    if l.get("raw_p") is not None and l["m"] in HRSWAP.MAX_GAP: _LAD.setdefault((HRSWAP.normname(l["pl"]), l["m"]), []).append((l["ln"], l["raw_p"]))
NHRA = HRSWAP.attach(LEGS, _LAD, BOOKODDS) if BOOKODDS else 0
if BOOKODDS: print(f"hard rock swaps: {NHRA} legs got a nearest Hard Rock line")
# ---- Game lines: moneyline, spread and total for every game (priced in gamelines.py, shared with the matchup boards' best parlays) ----
import gamelines as GLM
import live as LIVE
import books as BOOKS
import social as SOCIAL   # BetSweep Social: 'Post to Social' in the slip panel
import shortlinks as SHORTL   # 'Short link' in the slip panel (owner 10/27)
FDGL = GLM.load_fd(IN); SCHED = GLM.load_sched(IN, WEEK)
NGL = 0; NGL_FD = 0
for G in GAMES:
    for x in GLM.game_legs(G["a"], G["b"], G["pa"] or 0, G["pb"] or 0, G["probs"], SCHED, FDGL):
        LEGS.append({"i": len(LEGS), "pl": x["disp"], "pos": {"Moneyline": "ML", "Spread": "SPR", "Total": "TOT"}[x["m"]], "tm": x["tm"], "opp": x["opp"], "g": G["gid"], "m": x["m"], "ms": x["ms"],
                     "ln": x["ln"], "o": x["o"], "p": round(x["p"], 4), "bk": round(x["bk"], 4), "e": round(x["p"] - x["bk"], 4), "w": x["risk"],
                     "fh": ([["bad", f"Model vs market {x['gap']:.0f} pts", x["risk"]]] if x["risk"] else []) + [["info", "FanDuel" if x["fd"] else "Consensus price", x["why"]]],
                     "proj": None, "avg": None, "n": None, "c": "", "gd": "", "fd": ({"u": "", "m": x["fd"][1], "s": x["fd"][2]} if x["fd"] and x["fd"][1] and x["fd"][2] else None),
                     "dr": None, "sk": "", "gl": {"k": x["k"], "side": x["side"]}, "src": x["src"], "alt": x.get("alt", False), "sc": [round(v, 3) for v in x["ps"]]})
        NGL += 1; NGL_FD += 1 if x["fd"] else 0
NALT = sum(1 for l in LEGS if l.get("alt"))
import glbooks as GLB   # DraftKings / Hard Rock game lines (gl| rows in AUTO - Book Odds): exact number -> bks, nearest number -> alt (prop-style)
try: print("game-line books: %d exact, %d nearest-number" % GLB.attach([l for l in LEGS if l.get("gl")], vals("bookodds.json")[1:], {G["gid"]: ((G["pa"] or 0) - (G["pb"] or 0), (G["pa"] or 0) + (G["pb"] or 0)) for G in GAMES}))
except Exception as e: print("note: no game-line book odds this run:", e)
try:   # owner 10/29: say so when the gl| rows are from an earlier week (the DK/HR game-line job has its own Apps Script trigger and can go quiet)
    import datetime as _dt
    _gl = [r for r in vals("bookodds.json")[1:] if len(r) > 11 and str(r[1]).startswith("gl|")]
    _newest = max((str(r[11]) for r in _gl), default="")
    _age = (_dt.datetime.now() - _dt.datetime.strptime(_newest[:16], "%Y-%m-%d %H:%M")).days if _newest else None
    def _gk(game):
        aw, _, hm = str(game).partition(" @ "); return frozenset([GLM.TEAM_FULL.get(aw.strip()), GLM.TEAM_FULL.get(hm.strip())])
    _games = {_gk(r[10]) for r in _gl}
    _this = {frozenset([G["a"], G["b"]]) for G in GAMES}
    _hit = len(_games & _this)
    if not _gl or (_age is not None and _age > 6) or _hit == 0:
        print(f"WARNING: DK/HR game lines stale - newest gl| row {_newest or 'none'} ({len(_gl)} rows, {_hit} of this week's {len(GAMES)} games). "
              "Spread/total/ML legs have no DraftKings / Hard Rock price. Owner: FanDuel odds menu > Refresh game lines (DK/HR) now, then Turn on scheduled refresh. Put this line in the run summary.")
    else: print(f"game lines fresh: newest gl| row {_newest}, {len(_gl)} rows, {_hit} of {len(GAMES)} games")
except Exception as e: print("note: game-line freshness check skipped:", e)
PLAYERS = {p: GL[p] for p in {l["pl"] for l in LEGS} if p in GL}
# Projected snap share (out/projsnaps.json, written by build_boards.py via projsnaps.py): every leg carries sn (fraction, or null when the
# player has no 2026 snaps - fill-ins, 2025 returners, game lines), sn3 (last three played games, newest first) and snw (why). The page shows
# the chip in the player panel and the 'Min snaps' filter reads sn; nothing in the pricing touches it.
PROJSN = {}
try: PROJSN = json.load(open(os.path.join(OUT, "projsnaps.json")))["players"]
except Exception as e: print("warn: projected snaps not loaded (run build_boards.py first):", e)
for l in LEGS:
    s = PROJSN.get(l["pl"]) if not l.get("gl") else None
    l["sn"] = s["proj"] if s else None; l["sn3"] = s["l3"] if s else None; l["snw"] = (s.get("why") or "") if s else ""
print(f"projected snaps: {sum(1 for l in LEGS if l['sn'] is not None)} of {len(LEGS)} legs carry a snap projection")
OPPS = {l["opp"] for l in LEGS}
GLCORR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glcorr.json")))["rho"]
for _c, _v in (_NMC.get("gl") or {}).items(): GLCORR.setdefault(_c, _v)   # the new markets against the team's margin and the game total
# owner 10/29: the player's OWN offense rank in the same stat sits next to every defense rank (offranks.py, mirror of the defense tab:
# rank 1 = the team's position group PRODUCES the most per game; season + last 3 weeks). l["or"] = [season, L3]; OSR = card header.
try:
    import offranks as _ORK
    _OR = _ORK.load(IN, WEEK)
    _chk = _ORK.check(IN, WEEK); print(f"offense ranks: {len(_OR['season'])} teams; defense self-check {_chk[1]}/{_chk[0]} cells match the sheet (max diff {_chk[2]})")
except Exception as _e: _OR = None; print("note: offense ranks unavailable:", _e)
def oranks(pos, tm, m):
    c = rank_col(pos, m)
    if not _OR or not c or not tm: return None
    return [_ORK.rank(_OR, tm, c), _ORK.rank(_OR, tm, c, "l3")]
for l in LEGS:
    if not l.get("gl") and l.get("pos"): l["or"] = oranks(l["pos"], l.get("tm"), l["m"]); l["rc"] = rank_col(l["pos"], l["m"])
TEAMS_ = {l["tm"] for l in LEGS if l.get("tm")}
OSR = {t: {pos: oranks(pos, t, {"QB": "Passing Yards", "RB": "Rushing Yards", "WR": "Receiving Yards", "TE": "Receiving Yards"}[pos]) for pos in ("QB", "RB", "WR", "TE")} for t in TEAMS_}
# full tables for the player panel's "matchup by stat" (owner 10/29: advanced views show offense and defense ranks for every stat separately)
RKTAB = {"cols": list(_ORK.COLS) if _OR else [], "off": _OR["season"] if _OR else {}, "off3": _OR["l3"] if _OR else {},
         "def": {t: RANKS[t] for t in RANKS}, "def3": {t: RANKS3[t] for t in RANKS3}, "dcols": list(DCOL.keys()) if DCOL else []}
POSR = {o: {pos: dranks(pos, o, {"QB": "Passing Yards", "RB": "Rushing Yards", "WR": "Receiving Yards", "TE": "Receiving Yards"}[pos]) for pos in ("QB", "RB", "WR", "TE")} for o in OPPS}   # card header: "GB vs QB #24"
# owner 11/1 ("when the model's projections are more likely to be wrong"): Weeks 6-7 graded legs (n=3,298) - where the model sat 10+ pts above
# FanDuel's implied %, it said ~65% and the legs hit ~50% (n=208, both weeks), and a 50/50 model-book blend beat the model alone out of sample
# in both weeks. WATCH note for now (does not gate parlays); re-test on Week 8 before it changes edges.
# Also a price-shop note: FanDuel vs DraftKings / Hard Rock on the same leg (same line), 3+ implied points apart.
def _imp(o):
    try: o = float(o)
    except Exception: return None
    return 100 / (o + 100) if o > 0 else -o / (-o + 100)
for _l in LEGS:
    if _l.get("gl"): continue
    try:
        if _l.get("p") is not None and _l.get("bk") is not None and _l["p"] - _l["bk"] >= 0.10:
            _l.setdefault("fh", []).append(["watch", "Market disagrees", f"The model says {_l['p']*100:.0f}% but FanDuel's price implies {_l['bk']*100:.0f}%. {_FS['disagree']} - treat the edge as smaller than it looks."])
        _fd = _imp(_l.get("o")); _ot = [(k, _imp(v.get("o"))) for k, v in (_l.get("bks") or {}).items() if isinstance(v, dict) and v.get("o") is not None]
        _ot = [(k, x) for k, x in _ot if x is not None]
        if _fd is not None and _ot:
            _bk, _bx = min(_ot, key=lambda t: t[1]); _nm = {"dk": "DraftKings", "hr": "Hard Rock"}.get(_bk, _bk.upper())
            if _bx <= _fd - 0.03: _l.setdefault("fh", []).append(["info", "Better price elsewhere", f"{_nm} has this at {(_l['bks'][_bk]['o']):+.0f} vs FanDuel {float(_l['o']):+.0f} - same leg, {(_fd - _bx)*100:.0f} implied points cheaper."])
            elif all(x >= _fd + 0.03 for _, x in _ot): _l.setdefault("fh", []).append(["info", "Best price: FanDuel", f"FanDuel's {float(_l['o']):+.0f} beats " + ", ".join(f"{ {'dk': 'DraftKings', 'hr': 'Hard Rock'}.get(k, k)} {(_l['bks'][k]['o']):+.0f}" for k, _ in _ot) + " on the same leg."])
    except Exception: pass
# owner 11/1 ("You have my OK to change whatever ... to get our overall percentage higher"): the leg probability the builder uses (quick builds,
# parlay prices, edges) is now 50% model + 50% FanDuel's implied % for yardage / reception / longest-catch legs; Anytime TD keeps the model
# (it beat the book on TDs). Graded Weeks 6-7: log loss 0.6933 -> 0.6720 (wk6) and 0.6700 -> 0.6637 (wk7) vs the model alone, and the 200
# likeliest legs hit 68% vs 66% (wk6) and 60.5% vs 59.5% (wk7). Edge = blended % - book %, so edges are about half the old size; the order
# of the edges does not change. l["pm"] keeps the model's own %.
# 11/3 audit: this block used to blend l["p"] AGAIN after calib.shrink had already blended it (W_MODEL 0.5), so yardage / reception legs
# were shown at 25% model / 75% book while the boards showed 50/50. One blend now: pm = the raw model %, p = calib.shrink(raw, book).
for _l in LEGS:
    if _l.get("gl") or _l.get("m") in ("Anytime TD", "First TD", "2+ TD") or _l.get("p") is None or _l.get("bk") is None or _l.get("raw_p") is None: continue
    _l["pm"] = _l["raw_p"]
    if _l.get("flat"): continue   # 11/11: a rushing under keeps the flat graded rate (see RUSH_UNDER_RATE)
    _l["p"] = round(CALIB.shown(_l["raw_p"], _l["bk"], _l.get("m"), line=_l.get("ln"), proj=_l.get("proj"), player=_l.get("pl")), 4); _l["e"] = round(_l["p"] - _l["bk"], 4)
_nlad = CALIB.ladder_legs([_l for _l in LEGS if not _l.get("gl") and not _l.get("flat")], "pl", "m", "ln", "raw_p", "bk", "proj", "p", "e")
print(f"ladder pass: {_nlad} rung(s) brought down to the rung under them")
# owner 11/5 ("how each team does against each stat percentage wise ... WR1 ... considered in our projections and parlays"): defense vs
# role (defrole.py) - the opposing QB1 / RB1 / WR1 / WR2 / TE1's record vs this defense (beat his own average; FanDuel main line when
# graded). Small tested weight (logit +0.25 x shrunk rate gap, research/def_role.py) on p, plus a flag with the numbers on the leg.
try:
    import defrole as _DR
    _DRD = _DR.load(IN, WEEK); _ndr = 0
    for _l in LEGS:
        if _l.get("gl") or _l.get("p") is None or _l.get("flat"): continue
        _m = _l.get("m", ""); _under = _m.startswith("Under ")
        _p2, _note, _inf = _DRD.adjust(_l.get("pl"), _l.get("tm"), _l.get("opp"), _m[6:] if _under else _m, _l["p"], under=_under)
        if not _inf: continue
        _l["p"] = round(_p2, 4)
        if _l.get("bk") is not None: _l["e"] = round(_l["p"] - _l["bk"], 4)
        _gap = (_inf["shr"] - _inf["lg"]) * (-1 if _under else 1)
        _l.setdefault("fh", []).append(["info", f"vs {_inf['role']}s: {_inf['over']}/{_inf['n']}" + (" (helps)" if _gap > 0.03 else " (hurts)" if _gap < -0.03 else ""), _note])
        _l["dv"] = [_inf["role"], _inf["over"], _inf["n"], round(_inf["lg"], 3), _inf["fd"][0], _inf["fd"][1]]; _ndr += 1
    print(f"defense vs role: {_ndr} legs nudged")
except Exception as _e: print("warn: defense vs role skipped:", _e)
# 11/28: a short-priced tier pick is "Model 65%+ and at or above the price, priced longer than -200" - of the number the page shows. The
# tier is given further up, before the three steps just above settle that number (the blend with FanDuel's price, the ladder pass, the
# defense-vs-role nudge), so a pick could keep its chip under 65%: J.J. McCarthy 200+ passing yards on 11/28 was a Model's Best pick
# shown at 64.4% against a 65.3% price (tests/calib_floor.py failed on it in that morning's full set; the rule had never been broken
# on a board before). A pick whose shown number has fallen under 65% gives the tier back - and with it the trial-pool mark and the row
# in the frozen copy that only the tier had earned it.
_unt = [_l for _l in LEGS if _l.get("tier") == "safe" and (_l.get("p") or 0) < 0.65]
for _l in _unt:
    del _l["tier"]
    if _l.get("sp") and not (_l["raw_p"] - _l["bk"] >= 0.08 and _l["m"] != "Passing Yards"): del _l["sp"]
if _unt:
    try:
        _br = json.load(open(os.path.join(OUT, "best_rows.json"))); _gone = {(_l["pl"], _l["m"], _l["ln"]) for _l in _unt}
        _br["values"] = [_r for _r in _br["values"] if not (_r[10] == "safe" and (_r[3], _r[5], _r[6]) in _gone)]
        json.dump(_br, open(os.path.join(OUT, "best_rows.json"), "w"))
    except Exception as _e: print("warn: the frozen copy of Model's Best was not trimmed:", _e)
    print("short-priced tier: " + ", ".join(f"{_l['pl']} {_l['ln']:g}+ {_l['m']} ({_l['p'] * 100:.1f}%)" for _l in _unt) + " gave the tier back - shown under 65% once the number was settled")
# owner 11/6 "a track record on every leg": graded frozen legs ('V2 - FanDuel Leg Snapshots', Latest Snapshot TRUE, HIT / MISS) by market and
# 10-point band of the % the site showed at the freeze (raw model blended toward the price, calib.shrink) -> D.rec[market][band] = [hits, n]
REC = {}
try:
    _ls = vals("legsnaps.json"); _H = {c: i for i, c in enumerate(_ls[0])}
    for _r in _ls[1:]:
        _r = _r + [""] * (len(_ls[0]) - len(_r))
        if str(_r[_H["Latest Snapshot"]]).upper() != "TRUE" or _r[_H["Result"]] not in ("HIT", "MISS"): continue
        _rp, _bk = num(_r[_H["Raw model %"]]), num(_r[_H["Book implied %"]])
        if _rp is None or _bk is None: continue
        _sp = CALIB.shown(_rp, _bk, _r[_H["Market"]], line=num(_r[_H["Line (X+)"]]) if "Line (X+)" in _H else None, proj=num(_r[_H["Projection"]]) if "Projection" in _H else None); _bd = str(min(80, max(10, int(_sp * 10) * 10)))
        _x = REC.setdefault(_r[_H["Market"]], {}).setdefault(_bd, [0, 0]); _x[0] += int(_r[_H["Result"]] == "HIT"); _x[1] += 1
    print("track record:", {m: sum(v[1] for v in d.values()) for m, d in REC.items()})
except Exception as _e: print("warn: track record skipped:", _e)
# owner 11/6 "best rung on the ladder": for every player-market ladder, the rung with the best expected return per unit at the final shown %
# (p x decimal odds - 1) gets l["br"] when it is positive and 2+ % - the line to bet if you like the player at all.
_lad = {}
for l in LEGS:
    if l.get("gl") or l.get("p") is None or l.get("o") is None or l.get("status") == "OUT": continue
    if str(l["m"]).replace("Under ", "") not in ("Receiving Yards", "Receptions", "Rushing Yards", "Passing Yards", "Anytime TD", "Longest Reception") or not (-200 <= l["o"] <= 400): continue   # graded markets and prices only
    _dec = (1 + l["o"] / 100) if l["o"] > 0 else (1 + 100 / -l["o"])
    _ev = l["p"] * _dec - 1
    k = (l["pl"], l["m"])
    if k not in _lad or _ev > _lad[k][0]: _lad[k] = (_ev, l)
_nbr = 0
for _ev, l in _lad.values():
    if _ev >= 0.02 and (l.get("z") or [""])[0] != "r": l["br"] = round(_ev, 3); _nbr += 1
print(f"best rung: {_nbr} ladders have a +EV best rung")
# owner 11/6 similar defenses (simdef.py): the Game preview split on every leg of the player's main stat - a chip and the best-bet tiebreaker,
# never a probability input (tested 2024-26 without predictive value; graded every Tuesday)
try:
    import simdef as _SDF
    _SDD = _SDF.load(IN, WEEK); _nsd = 0
    for l in LEGS:
        if l.get("gl"): continue
        x = _SDF.for_leg(_SDD, l.get("pl"), l.get("tm"), l.get("m"))
        if x: l["sd"] = [x["pct"], x["near"], x["season"], "/".join(x["opps"]), x["cons"]]; _nsd += 1
    print(f"similar defenses: {_nsd} legs carry the split ({len(_SDD)} players)")
except Exception as _e: print("warn: similar defenses skipped:", _e)
# owner 11/6 scenario explorer (scenario.py): every player leg's chance under each of its game's four endings [a by 10+, close & low,
# shootout, b by 10+], mixed back to its shown chance; game lines carry gamelines' own per-script chances (set where they are built).
try:
    import scenario as _SCN
    print(f"scenario explorer: {_SCN.attach(LEGS, GAMES, IN, os.path.dirname(os.path.abspath(__file__)))} player legs + {sum(1 for l in LEGS if l.get('gl') and l.get('sc'))} game lines carry per-ending chances")
except Exception as _e: print("warn: scenario explorer skipped:", _e)
# owner 11/15: flags that failed the Tuesday grade (weight 0 in sweep.TAG_W) and flags he marked wrong on a player page stay off the
# builder; the player page keeps everything.
try:
    import sweep as _SW0
    _failed = {t for t, _w in _SW0.TAG_W.items() if _w == 0}; _nf = 0
    for _pl in list(PF):
        _b4 = len(PF[_pl]); PF[_pl] = [f for f in FE.strip_overruled(_pl, PF[_pl]) if f[1] not in _failed]; _nf += _b4 - len(PF[_pl])
    for l in LEGS:
        if l.get("fh"):
            _b4 = len(l["fh"]); l["fh"] = [f for f in FE.strip_overruled(l.get("pl") or "", l["fh"]) if f[1] not in _failed]; _nf += _b4 - len(l["fh"])
    print(f"flags kept off the builder (failed the grade or marked wrong): {_nf}")
except Exception as _e: print("warn: flag cleanup skipped:", _e)
# owner 11/15: the Tuesday flag check (which flags moved the most players out of the low-risk pool, with the text each one shows) and
# the 20 biggest gaps between our model and FanDuel (each one is either a real edge or a bug in the inputs) -> data/flag-audit.json
try:
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True); _mv = {}
    for l in LEGS:
        if l.get("gl") or l.get("o") is None or _SW0.risk_score(l, {"pf": PF}) < 2: continue
        for f in [x for x in list(l.get("fh") or []) + list(PF.get(l.get("pl")) or []) if x[0] in ("bad", "watch")]:
            if _SW0.risk_score(dict(l, fh=[x for x in (l.get("fh") or []) if x is not f]), {"pf": {l.get("pl"): [x for x in (PF.get(l.get("pl")) or []) if x is not f]}}) < 2:
                _e2 = _mv.setdefault(f[1], {"tag": f[1], "kind": f[0], "legs": 0, "players": set(), "example": None}); _e2["legs"] += 1; _e2["players"].add(l.get("pl"))
                if _e2["example"] is None: _e2["example"] = {"pl": l.get("pl"), "txt": f[2] if len(f) > 2 else ""}
    _aud = sorted(({**e, "players": len(e["players"])} for e in _mv.values()), key=lambda e: -e["players"])[:25]
    _mpv = lambda l: l.get("raw_p") if l.get("raw_p") is not None else l.get("p")
    _gaps = sorted(({"pl": l["pl"], "tm": l.get("tm"), "m": l["m"], "ln": l["ln"], "o": l["o"], "model": round(_mpv(l), 3), "fd": round(l["bk"], 3), "gap": round(_mpv(l) - l["bk"], 3), "proj": l.get("proj"), "avg": l.get("avg")}
                    for l in LEGS if not l.get("gl") and l.get("pl") and l.get("o") is not None and l.get("bk") is not None and _mpv(l) is not None and -400 <= l["o"] <= 400), key=lambda x: -abs(x["gap"]))
    _seen = set(); _g20 = []
    for x in _gaps:
        if x["pl"] in _seen: continue
        _seen.add(x["pl"]); _g20.append(x)
        if len(_g20) >= 20: break
    json.dump({"week": WEEK, "built": stamp, "flags": _aud, "gaps": _g20, "overruled": sorted(k for k, v in (getattr(FE, "NOTES", {}) or {}).items() if v.get("status") == "WRONG_FLAG")},
              open(os.path.join(OUT, "data", "flag-audit.json"), "w"), separators=(",", ":"))
    print("flag check: biggest movers", [(e["tag"], e["players"]) for e in _aud[:5]], "| biggest model-vs-FanDuel gaps", [(x["pl"], x["m"], x["gap"]) for x in _g20[:3]])
except Exception as _e: print("warn: flag check skipped:", _e)
# owner 11/15 ("do everything you can think of"): the results-trained SHADOW list (learned.py) - written every build, graded on Tuesdays,
# drives nothing on the site
try:
    import learned as _LRN
    _lp = _LRN.picks(globals().get("IN", "in"), LEGS, GAMES, WEEK, out_dir=os.path.join(OUT, "data"), risk_of=lambda l: _SW0.risk_score(l, {"pf": PF}))
    print(f"shadow list: {len(_lp.get('singles', []))} singles, {len(_lp.get('pairs', []))} pairs" + (f" ({_lp['note']})" if _lp.get("note") else ""), [(r["pl"], r["m"], r["ln"], r["o"], r["edge"]) for r in _lp.get("singles", [])[:3]])
except Exception as _e: print("warn: shadow list skipped:", _e)
import sweep as _SWP
import sgp as _sgp; _SGP = _sgp.load()   # FanDuel same-game price estimate (research/sgp_discount.py, owner 11/17)
# 12/5 (owner 4:07 PM, asked whether to show the FanDuel legs the model does not price: "Yes we'll want them. These are situational players
# who could get yards based off their opportunity. Restrepo probably playin a bit more with Dike on IR and Wandale out."): those legs at
# FanDuel's own price, with the player's flags and a "No model read" flag (at least Some risk; never in a pick). They stay out of DATA["legs"]
# - every generator that picks, grades or records a model leg reads that list - and go to DATA["nm"], which the page, the Game Desk, the Live
# page and the betslip files merge back in (nmlegs.py has the rules).
NM = []
try:
    import nmlegs as _NML
    _nproj = {}
    for _f, _pos in (("proj_qb.json", "QB"), ("proj_rb.json", "RB"), ("proj_wr.json", "WR"), ("proj_te.json", "TE")):
        try:
            _v = vals(_f); _h = {c: i for i, c in enumerate(_v[0])}
            for _r in _v[1:]:
                if _r and _r[0] and "Team" in _h and len(_r) > _h["Team"] and str(_r[_h["Team"]]).strip(): _nproj.setdefault(_r[0], (str(_r[_h["Team"]]).strip(), _pos))
        except Exception: pass
    try: _nlinks = vals("links.json")
    except Exception: _nlinks = []
    NM, _nmlogs = _NML.build({"in_dir": IN, "week": WEEK, "games": GAMES, "gid": GID, "out_now": {_NML.fold(x) for x in OUT_NOW}, "nm_rows": NM_ROWS,
                              "links_rows": _nlinks, "links": LINKS, "model_players": {l["pl"] for l in LEGS if not l.get("gl")},
                              "model_pm": {(_NML.fold(l["pl"]), l["m"]) for l in LEGS if not l.get("gl")}, "team_of": TEAM_OF, "pos_of": POS, "proj": _nproj,
                              "leg_flags": leg_flags, "line_flags": line_flags, "pf": PF, "dranks": dranks, "oranks": oranks, "rank_col": rank_col,
                              "projsn": PROJSN, "gameday": GAMEDAY, "stat_key": STAT_KEY, "code_of": CODE_OF, "short": SHORT, "normname": normname,
                              "gl": GL, "start": len(LEGS), "out_dir": OUT, "now_ms": _NOW_MS if "_NOW_MS" in globals() else None})
    for _l in NM:
        if _l["pl"] in GL: PLAYERS.setdefault(_l["pl"], GL[_l["pl"]])
    for _n, _gs in _nmlogs.items(): PLAYERS.setdefault(_n, _gs[:globals().get("GL_KEEP", 10)])
    print(f"price-only legs (no model read): {len(NM)} legs for {len({l['pl'] for l in NM})} players "
          f"({len(NM_ROWS)} Leg Board rows had a price and no model %): " + ", ".join(sorted({f"{l['pl']} ({l['tm']})" for l in NM})))
except Exception as _e:
    NM = []; print("warn: price-only legs skipped:", _e)
DATA = {"week": WEEK, "built": stamp, "games": GAMES, "legs": LEGS, "pf": PF, "tw": _SWP.TAG_W, "sgp": dict(_SGP, note=_sgp.note(_SGP), show=_sgp.SHOW_RANGE), "posr": POSR, "osr": OSR, "rk": RKTAB, "corr": CORR, "glcorr": GLCORR, "nlink": NLINK, "rec": REC, "gl": PLAYERS, "def": {o: DEF[o] for o in OPPS if o in DEF}, "lg": LG}

# owner 11/11 8:28 AM: "Having this same best legs where you can scroll and add to parlay on the parlay builder page would be cool" - the
# Beat the model list (sugmatch.py: near -110, model 50%+, the matchup pair) as a sideways strip above the builder's grid.
DATA["nm"] = NM
try:
    import sugmatch as _SM
    DATA["sug"] = _SM.pick(LEGS, IN, WEEK); print(f"best legs near -110: {len(DATA['sug'])}")
except Exception as _e: DATA["sug"] = []; print("note: best-legs strip unavailable:", _e)
BUILDER_CSS = r"""
.mkf{margin:4px 0 14px} .mkf .mkr{display:flex;gap:6px;overflow-x:auto;margin:8px 0;scrollbar-width:none} .mkf .mkr::-webkit-scrollbar{display:none} .mkf .mkr button,.mkf .mkx{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;min-height:38px;padding:0 13px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);cursor:pointer} .mkf .mkr button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)} .mkf .mktd button.on{background:var(--red);border-color:var(--red);color:#fff} .mkf .mkx{border-style:dashed;color:var(--mute);font-size:12px} .mkf .mkr[hidden],.mkf .mkx[hidden]{display:none}
.mkdock{display:none;position:fixed;z-index:5;left:0;right:0;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:6px 14px 8px;box-shadow:0 8px 14px rgba(0,0,0,.18)} .top.mkdk .mkdock{display:block}
/* owner's phone, 12/2 8:45 PM screenshot: a strip of the page showed between the chip row and this dock. The dock is fixed and placed
   by script under bars that slide as an iPhone scrolls, so for a moment it can sit a few pixels low. On phones it now reaches 16px
   up behind the chip row (one layer under it), so whatever the gap, it is the dock's own background that shows. */
@media (max-width:900px){ .mkdock{z-index:4} .mkdock::before{content:"";position:absolute;left:0;right:0;bottom:100%;height:16px;background:var(--bg);pointer-events:none} }
.mkdock .mkr{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding-right:44px;mask-image:linear-gradient(90deg,#000 88%,transparent)} .mkdock .mkr::-webkit-scrollbar{display:none} .mkdock .mktd{margin-top:6px} .mkdock .mkr[hidden],.mkdock .mkx[hidden]{display:none} .mkdock .mkr button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;min-height:34px;padding:0 12px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);cursor:pointer} .mkdock .mkr button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)} .mkdock .mktd button.on{background:var(--red);border-color:var(--red);color:#fff} .mkdock .mkx{position:absolute;right:10px;top:6px;width:34px;height:34px;border-radius:50%;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);font-size:20px;line-height:1;cursor:pointer}
.gcard.mkon .gsw .gswb[disabled]{opacity:.38;cursor:not-allowed}
.pc .pcall.pcarr{width:40px;height:40px;min-height:0;padding:0;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;font-size:15px;background:var(--card);border:1.5px solid color-mix(in srgb,var(--ink) 45%,transparent);color:var(--ink)} .pc .pcall.pcarr .car{font-style:normal;margin:0} .pc:not(.open) .pcb:empty{display:none}
/* owner 11/29 4:23 PM: "put the leg matchup on the same line as the Snaps percentage" - one line under the name on a phone: matchup, then snaps
   (the last-three-games numbers and the player-page link step aside there; the name itself opens the player page) */
@media (max-width:560px){ #games .pc .pcg,#legs .pc .pcg{flex-wrap:wrap;gap:4px 5px;min-width:0} #games .pc .pcg .sn3,#legs .pc .pcg .sn3{font-size:inherit} #games .pc .pcg .sn3 i,#legs .pc .pcg .sn3 i{font-style:normal;margin:0 1px} #games .pc .pcg .mul,#legs .pc .pcg .mul{font-size:10px;letter-spacing:.03em;margin-right:-3px} #games .pc .pcg .mulp,#legs .pc .pcg .mulp{display:none} #games .pc .pcg .snchip,#legs .pc .pcg .snchip{font-size:10.5px;letter-spacing:0;padding-left:4px;padding-right:4px} #games .pc .pcg > small.pcgx{display:none} #games .pc .pcg .snchip,#legs .pc .pcg .snchip{flex:none;white-space:nowrap} #games .pc .pcg .mul,#legs .pc .pcg .mul{white-space:nowrap;flex:none} }
#games > h3.ginp{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin:18px 2px 8px;font-family:var(--display);font-size:15px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink)} #games > h3.ginp small{font-family:var(--body);font-size:12.5px;letter-spacing:0;text-transform:none;color:var(--mute);font-weight:500}
#games .pc .pch.tband,#legs .pc .pch.tband{background-image:linear-gradient(90deg,transparent 0%,color-mix(in srgb,var(--tc2) 28%,transparent) 40%,color-mix(in srgb,var(--tc1) 62%,transparent) 100%);background-repeat:no-repeat;background-size:100% var(--tbh,44px);background-position:0 0} #games .pc.mkc .pch.tband{--tbh:100%;padding-bottom:6px} @media (max-width:560px){ #games .pc:not(.mkc) .pch.tband,#legs .pc .pch.tband{background-image:none;position:relative}
  #games .pc:not(.mkc) .pch.tband::before,#legs .pc .pch.tband::before{content:"";grid-row:1;grid-column:1 / -1;align-self:stretch;margin:-9px -10px 0;background:linear-gradient(90deg,transparent 0%,color-mix(in srgb,var(--tc2) 28%,transparent) 40%,color-mix(in srgb,var(--tc1) 62%,transparent) 100%);z-index:0}
  #games .pc:not(.mkc) .pch.tband > *,#games .pc:not(.mkc) .pch.tband .pcn > *,#legs .pc .pch.tband > *,#legs .pc .pch.tband .pcn > *{position:relative;z-index:1}
  #games .pc .pch > .pz,#legs .pc .pch > .pz{grid-row:1;grid-column:1} #games .pc .pch .pcn > b,#legs .pc .pch .pcn > b{grid-row:1;grid-column:2;display:flex;align-items:center;gap:6px;min-width:0;white-space:nowrap} #games .pc .pch .pcn > b .pname,#legs .pc .pch .pcn > b .pname{overflow:hidden;text-overflow:ellipsis;min-width:0} #games .pc .pch > .pcall,#legs .pc .pch > .pcall{grid-row:1;grid-column:3;font-size:11px;padding:4px 8px} #games .pc .pch,#legs .pc .pch{column-gap:6px} }
.gcard .mkb .pc.mkc{position:relative;margin:0 0 6px} .gcard .mkb .pc.mkc .pch{padding:7px 10px 0;min-height:30px} .gcard .mkb .pc.mkc .pcb{padding:0 6px 6px} .gcard .mkb .pc.mkc .pb{position:relative;background:none;border:0;padding:2px 4px 0} .gcard .mkb .pc.mkc .pbh{position:absolute;top:5px;right:6px;margin:0} .gcard .mkb .pc.mkc .pb:not(.td) .pbl{padding-right:108px;min-height:34px} .gcard .mkb .pc.mkc .pbh .mkbtn,.gcard .mkb .pc.mkc .pb.td .pbh,.gcard .mkb .pc.mkc .pbnote,.gcard .mkb .pc.mkc .pbp > .pbn:nth-child(3),.gcard .mkb .pc.mkc .pbk > span:not(:first-child){display:none} .gcard .mkb .pc.mkc .pcn b{display:flex;align-items:center;gap:6px;min-width:0;white-space:nowrap} .gcard .mkb .pc.mkc .pname{overflow:hidden;text-overflow:ellipsis;min-width:0} .gcard .mkb .pc.mkc .pbp{flex-wrap:nowrap;gap:6px 12px} .gcard .mkb .pc.mkc .pbp .add{margin-left:auto} .gcard .mkb .pc.mkc .pbp > .pbn:nth-child(2) small > *,.gcard .mkb .pc.mkc .pbp > .pbn:nth-child(2) > small ~ *{display:none} .gcard .mkb .pc.mkc .pbh .seg button{padding:2px 7px;font-size:11px;min-height:0;line-height:1.5} .gcard .mkb .pc.mkc .pbl{grid-template-areas:"line rng"} .gcard .mkb .pc.mkc .pbline{font-size:18px} .gcard .mkb .pc.mkc .pbm{margin:3px 0} .gcard .mkb .pc.mkc .pb.td .pbm{margin-top:0} .gcard .mkb .mke{color:var(--mute);font-size:13.5px;margin:10px 14px}
.bqhold{min-height:484px} @media (max-width:410px){.bqhold{min-height:514px}} @media (max-width:375px){.bqhold{min-height:543px}} @media (max-width:340px){.bqhold{min-height:559px}} @media (min-width:761px){.bqhold{min-height:467px}}
.bq{margin:10px 0 14px} .bqh{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:0 2px} .bqh b{font-family:var(--display);font-weight:700;font-size:18px} .bqh small{color:var(--mute);font-size:12.5px}
.bqf{display:flex;gap:6px;overflow-x:auto;margin:8px 0;scrollbar-width:none} .bqf::-webkit-scrollbar{display:none} .bqf button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;min-height:38px;padding:0 13px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);cursor:pointer} .bqf button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)} .bqf i{flex:none;width:1px;background:var(--line);margin:6px 3px}
.bql{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x proximity;padding:2px 2px 10px;-webkit-overflow-scrolling:touch}
.bqc{flex:0 0 min(78vw,290px);scroll-snap-align:start;background:var(--card);border:1.5px solid var(--line);border-radius:12px;padding:11px 12px;display:flex;flex-direction:column;gap:3px} .bqc.on{border-color:var(--good)}
.bqc .t{display:flex;justify-content:space-between;gap:8px;align-items:flex-start} .bqc .t b{font-weight:600;font-size:15px;line-height:1.2} .bqc .t b i{font-style:normal;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;color:var(--mute);margin-left:5px} .bqc .t strong{font-family:var(--display);font-weight:700;font-size:22px;line-height:1}
.bqc small{color:var(--mute);font-size:12.5px;line-height:1.35} .bqc .mu{display:flex;flex-wrap:wrap;align-items:center;gap:4px 7px;margin-top:4px} .bqc .mu em{font-style:normal;font-size:11.5px;color:var(--mute)}
.bqc .mup{font-size:11.5px;border:0} .bqc .mup i{padding:3px 6px} .bqc .h5{margin:6px 0 2px} .bqc .h5 .plot{--bh:26px} .bqc .h5 p{font-size:12px}
.bqc button{margin-top:auto;font:inherit;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase;min-height:42px;border-radius:8px;border:1.5px solid var(--ink);background:var(--ink);color:var(--bg);cursor:pointer} .bqc.on button{background:none;border-color:var(--good);color:var(--good)}
.bqe{color:var(--mute);font-size:13.5px;padding:10px 2px}
.sdc{display:block;font-size:10.5px;white-space:nowrap} .sdc.up{color:var(--good)} .sdc.dn{color:var(--bad)}
.omc{display:block;font-size:10.5px;white-space:nowrap} .omc.up{color:var(--good)} .omc.dn{color:var(--mute)}
.scen:empty{display:none} .scen{margin:10px 0 4px;padding:10px 12px;border:1px solid var(--line);border-radius:10px}
.scen h4{margin:0 0 4px;font-family:var(--display);font-size:13px;letter-spacing:.06em;text-transform:uppercase} .scen h4 small{display:block;font-family:var(--body);font-size:11.5px;letter-spacing:0;text-transform:none;color:var(--mute);font-weight:500;margin-top:2px}
.scg{margin-top:8px} .sgh{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:12.5px;margin-bottom:2px} .sgh small{color:var(--mute);font-size:11px}
.scr{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 40px;align-items:center;gap:8px;width:100%;font:inherit;font-size:12.5px;text-align:left;padding:5px 6px;margin:1px 0;border:1px solid transparent;border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.scr:hover{border-color:var(--line)} .scr.on{border-color:var(--red);background:color-mix(in srgb,var(--red) 8%,transparent)} .scr.best .l{font-weight:700}
.scr .l small{display:block;color:var(--mute);font-size:10.5px;font-weight:400} .scr .b{height:8px;border-radius:4px;background:color-mix(in srgb,var(--line) 70%,transparent);overflow:hidden} .scr .b i{display:block;height:100%;background:var(--good)}
.scr .v{text-align:right;font-family:var(--display);font-weight:800} .scnote{margin:8px 0 0;font-size:12.5px} .scnote.m{color:var(--mute);font-size:11px} .scnote .scclr{font:inherit;font-size:12px;background:none;border:0;color:var(--red);text-decoration:underline;cursor:pointer;padding:0}
.scc{display:block;font-size:10.5px;color:var(--mute);white-space:nowrap} .scc.up{color:var(--good)} .scc.dn{color:var(--bad)}
.zn.b{background:color-mix(in srgb,#d7a22a 22%,transparent);color:#f0c45a}
.zn{display:inline-block;margin:2px 4px 0 0;padding:0 6px;border-radius:999px;font-size:10px;font-weight:700;white-space:nowrap} .zn.g{background:color-mix(in srgb,#2fae6a 22%,transparent);color:#5fd18b} .zn.r{background:color-mix(in srgb,#d7332a 22%,transparent);color:#ff7b72}
.trk{display:block;font-size:10px;color:var(--mute);white-space:nowrap} .ar small .trk{display:inline;margin-left:3px}

.bld{max-width:1360px;margin:0 auto;display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:14px;align-items:start}
.bld .panel,.slipwrap .panel{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.bld h2,.slipwrap h2{font-family:var(--display);font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:13px;margin:0;padding:10px 14px;border-bottom:1px solid var(--line);color:var(--mute);display:flex;align-items:center;gap:10px}
.bld h2 b,.slipwrap h2 b{color:var(--ink)}
.filters{display:flex;flex-wrap:wrap;gap:8px;padding:10px 14px;border-bottom:1px solid var(--line);align-items:center;font-size:12.5px}
.filters select,.filters input[type=search]{font:inherit;font-size:13px;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:4px;padding:5px 8px}
.filters input[type=search]{min-width:150px}
.filters label{display:inline-flex;align-items:center;gap:5px;color:var(--mute);white-space:nowrap}
.filters label input{accent-color:var(--red)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;overflow:hidden}
.seg button{font:inherit;font-size:12px;padding:5px 9px;background:none;border:0;color:var(--mute);cursor:pointer}
.seg button.on{background:var(--chalk);color:var(--ink)}
.legs{list-style:none;margin:0;padding:0;max-height:calc(100vh - 230px);overflow:auto}
.bld [hidden],.slipwrap [hidden]{display:none!important}
.tabs{display:flex;align-items:center;gap:8px;padding:10px 14px;border-bottom:1px solid var(--line)}
.helpbtn.qb{display:inline-flex;align-items:center;gap:8px;white-space:nowrap} .helpbtn.qb b{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;border:1.5px solid currentColor;font-size:13px;line-height:1} .helpbtn.qb[aria-expanded="true"]{color:var(--red)}
@media (max-width:560px){ .helpbtn.qb{padding:0;width:36px;min-height:36px;justify-content:center;border-radius:50%} .helpbtn.qb span{display:none} }
.tab{font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.08em;text-transform:uppercase;display:inline-flex;align-items:center;gap:6px;padding:8px 14px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.tab.on{background:var(--red);border-color:var(--red);color:#fff} .tab .car{font-style:normal;font-size:11px;opacity:.8} .tab[aria-expanded="true"] .car{display:inline-block;transform:rotate(180deg)}
.tabs #count{font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.filters .reset{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:none;border:1px solid var(--line);border-radius:3px;padding:6px 10px;cursor:pointer} .filters .reset:hover{border-color:var(--red)}
.filters #fQ{flex:1 1 100%;font-size:15px;padding:10px 12px}
/* Games view */
.games{display:grid;gap:10px;padding:12px 14px}
.gcard{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--card)}
.gcard.open{border-color:var(--red)} .gcard.done{opacity:.6} .gcard.live{border-color:var(--red)}
.livetag{font-style:normal;font-weight:800;color:var(--red);letter-spacing:.08em;text-transform:uppercase}
.ghd{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);grid-template-areas:"a m b" "s s s";gap:4px 10px;align-items:center;width:100%;padding:12px 14px 10px;border:0;background:var(--chalk) var(--plays,none) center/360px 130px repeat;color:var(--ink);font:inherit;text-align:left;cursor:pointer}
.ghd:disabled{cursor:not-allowed}
.ghd .gteam{grid-area:a;display:flex;align-items:center;gap:10px;min-width:0} .ghd .gteam.r{grid-area:b;flex-direction:row-reverse;text-align:right}
.ghd .gteam b{font-family:var(--brand);font-style:italic;font-weight:800;font-size:28px;line-height:1} .ghd .gteam small{display:block;color:var(--mute);font-size:10.5px;letter-spacing:.1em;text-transform:uppercase}
.ghd .gteam > span:not(.badge){display:flex;flex-direction:column}
.ghd .badge{display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;border-radius:7px;background:var(--p);color:var(--ink);font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;box-shadow:inset 0 -4px 0 var(--s);flex:none}
.ghd .gmid{grid-area:m;text-align:center;font-family:var(--display)} .ghd .gmid b{display:block;font-size:26px;font-weight:700;line-height:1.1;font-variant-numeric:tabular-nums} .ghd .gmid b i{font-style:normal;color:var(--red);margin:0 6px} .ghd .gmid small{display:block;font-family:var(--body);font-size:11px;color:var(--mute);margin-top:2px}
.ghd .gsum{grid-area:s;display:flex;align-items:center;justify-content:space-between;margin-top:6px;padding-top:8px;border-top:1px dashed var(--line);font-size:12px;color:var(--mute)} .ghd .gsum .car{font-style:normal;color:var(--ink)}
.gbody{border-top:1px solid var(--line)}
.glgrid{display:grid;grid-template-columns:minmax(0,1fr) 128px minmax(0,1fr);gap:8px 14px;padding:10px 14px 8px;border-top:1px solid var(--line);background:var(--card);align-items:start}
.glside{display:grid;grid-template-columns:1fr;gap:6px;width:128px} .glside.l{justify-self:start} .glside.r{justify-self:end} .glmid{display:grid;grid-template-rows:auto auto;gap:6px}
.glb{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;min-height:52px;padding:5px 4px;border-radius:7px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);font:inherit;cursor:pointer;font-variant-numeric:tabular-nums;line-height:1.15}
.glb small{font-size:12px;font-weight:600;color:var(--mute)} .glb b{font-family:var(--display);font-size:17px;font-weight:700;letter-spacing:.02em} .glb i{font-style:normal;font-size:10px;font-weight:700} .glb i.up{color:var(--good)} .glb i.dn{color:var(--bad)}
.glb:hover:not(:disabled){border-color:var(--red)} .glb.in{background:var(--red);border-color:var(--red);color:#fff} .glb.in small,.glb.in i{color:rgba(255,255,255,.9)}
.glb:disabled{cursor:not-allowed;opacity:.5} .glb.none{border-style:dashed;color:var(--mute);cursor:default}
.glnote{grid-column:1/-1;font-size:10.5px;color:var(--mute);text-align:right}
.altbtn{grid-column:1/-1;display:flex;align-items:center;gap:8px;margin-top:4px;padding:8px 12px;font:inherit;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:7px;cursor:pointer}
.altbtn small{font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;color:var(--mute)} .altbtn .car{margin-left:auto;font-style:normal} .altbtn:hover,.altbtn.on{border-color:var(--red)}
.altpanel{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) 128px minmax(0,1fr);gap:8px 14px;align-items:start;padding:4px 4px 8px 0;max-height:540px;overflow:auto;overscroll-behavior:contain}
.altcol{display:grid;gap:6px;width:100%;max-width:128px} .altcol:first-child{justify-self:start} .altcol.mid{justify-self:center;max-width:none} .altcol:last-child{justify-self:end}
.altcol h4{margin:0 0 2px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);text-align:center}
.altpair{display:grid;grid-template-columns:1fr 1fr;gap:6px} .altcol.mid .glb{min-height:46px}
@media (max-width:560px){ .altpanel{grid-template-columns:minmax(0,1fr) 82px minmax(0,1fr);gap:6px} .altcol{max-width:82px} .altpair{grid-template-columns:1fr;gap:5px} }
.gsw{display:none}
/* 11/28: the Trends and Preview links in that row. On a desktop the two openers stay away (the header and the open grid do their work)
   and the links sit alone at the right; on a phone all four share the row. */
.gsw a.glnk{display:inline-flex;align-items:center;justify-content:center;gap:4px;min-height:34px;padding:0 12px;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;line-height:1.2;white-space:nowrap;color:var(--ink);text-decoration:none;background:transparent;border:1.5px solid var(--line);border-radius:8px}
.gsw a.glnk::after{content:"\203A";font-size:1.3em;line-height:1;margin-top:-.14em;color:var(--red)}
.gsw a.glnk:hover{border-color:var(--red)} .gsw a.glnk:focus-visible{outline:2px solid var(--red);outline-offset:2px}
@media (min-width:761px){ .gsw.haslnk{display:flex;justify-content:flex-end;gap:8px;padding:8px 14px;border-top:1px solid var(--line)} .gsw.haslnk > button.gswb{display:none} }
@media (max-width:560px){ .glgrid{grid-template-columns:minmax(0,1fr) 82px minmax(0,1fr);gap:6px;padding:8px 10px} .glside{gap:5px;width:82px} .glb b{font-size:14px} .glb small{font-size:11px} .glb{min-height:46px;padding:4px 2px} }
.gteamlist h3{margin:0;padding:8px 14px;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink);background:color-mix(in srgb,var(--chalk) 60%,transparent);border-bottom:1px solid var(--line);display:flex;align-items:center;gap:8px}
.gteamlist h3 .hint{margin-left:auto;display:inline-flex;align-items:center;gap:5px;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--red);border:1.5px solid var(--red);border-radius:99px;padding:3px 10px;white-space:nowrap} .gteamlist h3 .hint .car{font-style:normal} @media (max-width:560px){ .gteamlist h3 .hint span{display:none} .gteamlist h3 .hint{font-size:10.5px;padding:3px 8px} }
.gteamlist h3 .badge{width:26px;height:26px;font-size:10px;border-radius:5px} .gteamlist h3 small{font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;color:var(--mute);margin-left:auto;font-size:11px}
.gteamlist .legs{max-height:none;overflow:visible}
/* 11/25: position folders in an open game, and tighter player cards inside them */
.pgrp{border-bottom:1px solid var(--line)} .gteamlist .pgrp:last-child{border-bottom:0}
.pgb{display:flex;align-items:center;gap:10px;width:100%;min-height:48px;padding:8px 14px;border:0;background:none;font:inherit;color:var(--ink);text-align:left;cursor:pointer}
.pgb b{flex:none;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.03em} .pgb small{flex:1;min-width:0;font-size:12.5px;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pgb em{flex:none;font-style:normal;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;background:var(--red);color:#fff} .pgb .car{flex:none;font-style:normal;font-size:11px;color:var(--mute)}
.pgrp.on > .pgb{background:color-mix(in srgb,var(--chalk) 60%,transparent)} .pgb:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.gbody.cmp > .gteamlist{min-width:0} .gbody.cmp .pgrp .legs,.gbody.cmp .legs.pall{padding:8px 8px 0}
.gbody.cmp .pc{margin:0 0 8px;border-radius:11px} .gbody.cmp .pc .pch{padding:9px 10px 5px;gap:8px} .gbody.cmp .pc .pcn > b{font-size:15.5px} .gbody.cmp .pc .pcn .pcg{margin-top:2px;gap:3px 8px;font-size:11.5px}
@media (max-width:900px){ .pc .pcb{grid-template-columns:minmax(0,1fr)} }
.gbody.cmp .pc .pch{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;column-gap:8px;row-gap:5px} .gbody.cmp .pc .pch .pz{padding-top:0;width:auto;min-width:20px}
.gbody.cmp .pc .pcn{display:contents} .gbody.cmp .pc .pcn > b{grid-column:2;grid-row:1} .gbody.cmp .pc .pcall{grid-column:3;grid-row:1} .gbody.cmp .pc .pcn .pcg{grid-column:1 / -1;grid-row:2;margin-top:0}
.gbody.cmp .pb .pbh{flex-wrap:wrap;row-gap:6px} .gbody.cmp .pb .seg{max-width:100%} .gbody.cmp .pb .seg button{padding:4px 8px}
.gbody.cmp .pb .pbn{min-width:0;max-width:100%} .gbody.cmp .pb .pbn small{line-height:1.55;white-space:normal}
.gbody.cmp .pc .pcb{gap:6px;padding:0 8px 8px} .gbody.cmp .pb{padding:7px 10px 8px} .gbody.cmp .pb .pbh{margin-bottom:2px} .gbody.cmp .pb .pbm{margin:5px 0 5px} .gbody.cmp .pb .tierb{margin-top:6px}
.ghd .gsum .opn{display:inline-flex;align-items:center;gap:5px;font-family:var(--display);font-weight:700;font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--red);border:1.5px solid var(--red);border-radius:99px;padding:4px 11px;white-space:nowrap;transition:background .12s,color .12s}
.ghd .gsum .opn.on{background:var(--red);color:#fff}
@media (hover:hover) and (pointer:fine){ .ghd:hover:not(:disabled) .gsum .opn{background:var(--red);color:#fff} }
.ghd:focus{outline:none} .ghd:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.ghd .gsum .opn .car{margin:0;font-style:normal}
@media (max-width:560px){ .ghd{grid-template-columns:1fr 1fr;grid-template-areas:"a b" "m m" "s s";row-gap:6px} .ghd .gteam b{font-size:24px} .ghd .gteam small{display:none} .ghd .gmid b{font-size:24px} .ghd .gsum{font-size:11px;margin-top:2px} }
/* 11/18, second pass: on a phone every game card carries the same two buttons under its header - Game lines, Player legs - in the
   look of the board cards' Game Script / Projections pair; each opens its own part of the card. The header's pill steps aside. */
@media (max-width:760px){
  .gcard.glz > .glgrid{display:none}
  .gsw{display:flex;gap:8px;padding:8px 10px 10px;border-top:1px solid var(--line);background:color-mix(in srgb,var(--ink) 7%,var(--card))}
  .gsw .gswb{flex:1;display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;padding:0 8px;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink);background:transparent;border:1.5px solid var(--line);border-radius:8px;cursor:pointer}
  .gsw .gswb.on{background:var(--ink);border-color:var(--ink);color:var(--bg)} .gsw .gswb .car{font-style:normal;font-size:11px}
  .gsw .gswb:focus-visible{outline:2px solid var(--red);outline-offset:2px}
  .gsw a.glnk{flex:1;min-height:44px;padding:0 8px}
  /* three or four in the row: each as wide as its word needs, in a size that fits a 360px phone; under 420px the two openers drop their
     carets (the filled button already says which is open), under 380px the links drop their chevrons, under 350px the row is two by two */
  .gsw.g4{gap:6px;padding:8px 8px 10px} .gsw.g4 .gswb{flex:1 1 auto;padding:0 5px;gap:4px;font-size:12px;letter-spacing:.04em;white-space:nowrap}
  .gcard .ghd .gsum{justify-content:center;text-align:center} .gcard .ghd .gsum .opn{display:none}
}
@media (max-width:419px){ .gsw.g4 .gswb .car{display:none} }
@media (max-width:379px){ .gsw.g4 a.glnk::after{display:none} }
@media (max-width:349px){ .gsw.g4{flex-wrap:wrap} .gsw.g4 .gswb{flex:1 1 40%} }
.lg{display:grid;grid-template-columns:auto minmax(0,1fr) auto auto auto auto;gap:4px 10px;align-items:center;padding:8px 14px;border-bottom:1px solid var(--line);font-size:13px}
.lg:nth-child(even){background:color-mix(in srgb,var(--chalk) 35%,transparent)}
.lg > .pz{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;color:var(--red);width:22px}
.lg > .who{min-width:0}
.lg > .who b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lg > .who span{color:var(--mute);font-size:11.5px}
.lg > .mk{font-family:var(--display);font-weight:600;font-size:14px;white-space:nowrap}
.lg > .mk small.mp{display:none} .lg > .mk small{display:block;font-family:var(--body);font-weight:500;font-size:11px;color:var(--mute);text-align:right}
.lg > .nums{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.lg > .nums b{display:block;font-size:14px}
.lg > .nums small{color:var(--mute);font-size:11px}
.lg > .nums .e{font-weight:600}
.e.up{color:var(--good)} .e.dn{color:var(--bad)}
.lg > button{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:none;border:1px solid var(--red);border-radius:3px;padding:4px 9px;cursor:pointer;white-space:nowrap}
.lg > button.in{background:var(--red);color:var(--red-ink)}
.glsrc{font-family:var(--body);font-weight:600;font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin-left:6px}
.lg > button.lockd,.alts .ar button.lockd{border-color:var(--line);color:var(--mute);cursor:not-allowed;background:none}
.slip li em.stx{font-style:normal;font-weight:700;color:var(--bad)}
.lg .wf,.slip .wf,.pc .wf{display:inline-block;color:var(--warn);cursor:pointer;font-weight:800;width:18px;height:18px;line-height:16px;text-align:center;border:1.5px solid var(--warn);border-radius:50%;font-size:12px;margin-left:4px;vertical-align:middle}.rsk{display:inline-block;font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;padding:1px 6px;border-radius:9px;margin-left:5px;vertical-align:middle;background:#f6e3b8;color:#7a4b00}.rsk.hi{background:#b3261e;color:#fff}
.why{grid-column:1/-1;margin:0;padding:8px 10px 8px 12px;background:color-mix(in srgb,var(--warn) 12%,transparent);border-left:3px solid var(--warn);border-radius:0 4px 4px 0;font-size:12.5px;line-height:1.45;color:var(--ink)}
.why b{display:block;font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11px;color:var(--warn);margin-bottom:3px}
.why b small{font-family:var(--body);font-weight:600;text-transform:none;letter-spacing:0;color:var(--mute);margin-left:6px}
.why ul{list-style:none;margin:0;padding:0;display:grid;gap:3px} .why li{padding-left:12px;position:relative} .why li::before{content:"";position:absolute;left:0;top:7px;width:6px;height:6px;border-radius:50%;background:var(--mute)}
.why li.bad::before{background:var(--bad)} .why li.good::before{background:var(--good)} .why li.watch::before{background:var(--warn)}
.why li b{display:inline;font-family:var(--body);text-transform:none;letter-spacing:0;font-size:12.5px;color:var(--ink);margin:0 4px 0 0} .why li.bad b{color:var(--bad)} .why li.good b{color:var(--good)} .why li.watch b{color:var(--warn)}
.slip .why li,.lg .why li,.alts .why li{display:block;grid-template-columns:none;padding:3px 0 3px 12px;border:0;font-size:12.5px;line-height:1.45;color:var(--ink)}
.slip .why li b,.lg .why li b,.alts .why li b{display:inline;font-weight:700} .slip .why li span{display:inline}
.slip .why{grid-column:1/-1;margin-top:4px}
.lg .wf.ok,.slip .wf.ok,.pc .wf.ok{color:var(--good);border-color:var(--good)} .lg .wf.nt,.slip .wf.nt,.pc .wf.nt{color:var(--mute);border-color:var(--mute);font-style:italic;font-family:Georgia,serif}
.why ul{margin:0;padding-left:16px} .why li{margin:2px 0}
.why[hidden]{display:none}
.lg .who b .pn{cursor:pointer}
.lg .who b .pn:hover{color:var(--red)}
.lg.open .who b .pn{color:var(--red)}
.alts{grid-column:1/-1;margin:2px 0 0;padding:4px 0 2px 10px;border-left:3px solid var(--line);display:grid;gap:0}
.alts .ar{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:4px 10px;align-items:center;padding:6px 0;border-top:1px dashed var(--line);font-size:12.5px}
.alts .ar:first-child{border-top:0}
.alts .ar .mk{font-family:var(--display);font-weight:600;font-size:13px;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px}
.alts .ar .mk small{font-family:var(--body);font-weight:500;font-size:11px;color:var(--mute)}
.alts .ar .nums{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums} .alts .ar .nums b{display:block;font-size:13px} .alts .ar .nums small{color:var(--mute);font-size:11px}
.alts .ar button{font:inherit;font-size:11px;font-weight:600;color:var(--ink);background:none;border:1px solid var(--red);border-radius:3px;padding:3px 8px;cursor:pointer;white-space:nowrap}
.alts .ar button.in{background:var(--red);color:var(--red-ink)} .alts .ar .why,.alts .ar .hist{grid-column:1/-1}
.alts .none{padding:6px 0;color:var(--mute);font-size:12px}
.dpill{display:inline-flex;align-items:center;gap:4px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.04em;padding:1px 6px;border-radius:3px;color:#fff;white-space:nowrap;vertical-align:middle}
.dpill small{font-weight:600;opacity:.85} .mup{display:inline-flex;align-items:stretch;border-radius:4px;overflow:hidden;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.03em;white-space:nowrap;vertical-align:middle;border:1px solid var(--line)}
.mup i{font-style:normal;color:#fff;padding:1px 6px;display:flex;align-items:center} .mup b{font-weight:600;font-size:10px;padding:0 4px;background:var(--chalk);color:var(--mute);display:flex;align-items:center;text-transform:lowercase}
.mup em{font-style:normal;font-weight:600;font-size:9.5px;padding:0 5px;background:var(--chalk);color:var(--mute);display:flex;align-items:center;text-transform:uppercase;letter-spacing:.06em}
.hist table.mbs{border-collapse:collapse;margin:4px 0 6px;font-size:12px;font-variant-numeric:tabular-nums} .hist table.mbs th,.hist table.mbs td{padding:3px 8px;text-align:center;border-bottom:1px solid var(--line)} .hist table.mbs tbody th{text-align:left;font-weight:600;color:var(--ink);white-space:nowrap} .hist table.mbs thead th{font-family:var(--display);font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)} .hist table.mbs tr.cur th{color:var(--red)} .rkc{display:inline-block;min-width:24px;padding:1px 4px;border-radius:3px;color:#fff;font-family:var(--display);font-weight:700;font-size:11px} .dpill.opill{box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.55)} .pc .posm + .posm{margin-left:4px}
.lg .who .tierb{display:inline-block;margin-top:4px;font-size:10px;font-weight:700;letter-spacing:.03em;padding:2px 6px;border-radius:3px;background:#d7332a;color:#fff} .lg .who .tierb.t-td{background:#7a3fd0} .lg .who .tierb.t-safe{background:#1f7a4d} .lg .who .tierb.t-sp{background:none;color:var(--ink);border:1px solid var(--line);margin-left:4px}
.lg .who .dprow{display:block;margin-top:3px;line-height:1} .lg .who .dprow .dpill{color:#fff;font-size:10px;padding:1px 5px}
.snchip{display:inline-flex;align-items:baseline;gap:4px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.04em;padding:1px 6px;border-radius:3px;border:1px solid var(--line);color:var(--mute);white-space:nowrap;vertical-align:middle;cursor:help;font-variant-numeric:tabular-nums} .alts .snrow{padding:4px 0 2px} .hist .snrow{margin-top:4px}
.mkbtn{cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.mkbtn:hover{color:var(--red)}
.l5{display:inline-flex;gap:2px;align-items:center;padding:3px 5px;border-radius:99px;background:color-mix(in srgb,var(--chalk) 80%,transparent);border:1px solid var(--line);cursor:pointer} .pb .l5:hover{border-color:var(--red)}
.l5 i{width:6px;height:6px;border-radius:50%;background:var(--line);display:inline-block}
.l5 i.ok{background:var(--good)} .l5 i.no{background:var(--bad)}
.l5 small{font-family:var(--body);font-weight:600;font-size:9.5px;color:var(--mute);margin-left:3px;letter-spacing:.04em}
.mkbtn:hover .l5{border-color:var(--red)}
.lg > .mk .pn{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;margin-right:6px;border:1px solid var(--line);border-radius:4px;cursor:pointer;vertical-align:middle}
.lg > .mk .m{display:none}
.lg > .mk .pn:hover,.lg.open > .mk .pn{border-color:var(--red)}
.pn .car{display:inline-block;font-style:normal;font-size:15px;line-height:1;color:var(--ink)}
.lg > .mk .pn.cyc{width:auto;height:auto;padding:2px 7px;gap:4px} .lg > .mk .pn.cyc small{font-family:var(--body);font-size:10px;color:var(--mute)}
.addnote{position:fixed;left:50%;bottom:calc(var(--bs-tabs,0px) + 70px);transform:translateX(-50%);z-index:60;max-width:min(92vw,520px);background:var(--ink);color:var(--bg);font-size:13px;font-weight:600;padding:10px 14px;border-radius:10px;box-shadow:0 10px 30px rgba(0,0,0,.35);transition:opacity .4s} .addnote.out{opacity:0}
.tip{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;padding:8px 14px;border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--red) 8%,transparent);font-size:12.5px;color:var(--ink)}
.tip b{font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11px;color:var(--red)}
.tip .ex{display:inline-flex;align-items:center;gap:6px;color:var(--mute)}
.tip .ex .l5{padding:2px 4px}
.tip button{margin-left:auto;font:inherit;font-size:12px;font-weight:600;background:none;border:1px solid var(--line);border-radius:3px;color:var(--ink);padding:3px 9px;cursor:pointer} @media (pointer:coarse){ .tip button{padding:8px 14px;font-size:13px} }
.tip[hidden]{display:none}
.helpbtn{font:inherit;font-size:12px;font-weight:600;letter-spacing:0;text-transform:none;color:var(--ink);background:none;border:1px solid var(--line);border-radius:3px;padding:3px 9px;cursor:pointer}
.helpbtn:hover{border-color:var(--red)}
.help{padding:10px 14px 12px;border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--chalk) 60%,transparent)}
.help dl{margin:0;display:grid;gap:8px}
.help dl > div{display:grid;grid-template-columns:92px minmax(0,1fr);gap:10px;font-size:12.5px;line-height:1.45}
.help dt{font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:11.5px;color:var(--red);padding-top:2px}
.help dd{margin:0;color:var(--ink)}
.help[hidden]{display:none}
.lg > .nums small.edgel,.alts .ar .nums small.edgel{cursor:help;border-bottom:1px dotted var(--mute)}
@media (max-width:560px){ .help dl > div{grid-template-columns:1fr;gap:2px} }
.hist{grid-column:1/-1;margin:0;padding:8px 10px 8px 12px;background:color-mix(in srgb,var(--chalk) 70%,transparent);border-left:3px solid var(--mute);border-radius:0 4px 4px 0;font-size:12.5px;line-height:1.5}
.hist b.t{display:block;font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11px;color:var(--mute);margin-bottom:4px}
.hist .gm{display:inline-flex;align-items:center;gap:5px;margin:2px 10px 2px 0;font-variant-numeric:tabular-nums}
.hist .gm i{width:8px;height:8px;border-radius:50%;background:var(--bad);display:inline-block} .hist .gm i.ok{background:var(--good)} .hist .gm i.mid{background:var(--mute)} .hist .gm i.cold{background:var(--bad)}
.hist .gm small{color:var(--mute)}
.hist .sum{display:block;margin-top:4px;color:var(--ink)}
.hist .sum b{font-weight:700}
.hist[hidden]{display:none}
details.gdone{margin:14px 0 0;border:1px solid var(--line);border-radius:12px;background:var(--card)} details.gdone>summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;min-height:48px;padding:13px 16px;color:var(--ink)}
details.gdone>summary::-webkit-details-marker{display:none} details.gdone>summary b{font-family:var(--display);font-weight:700;font-size:17px} details.gdone>summary small{color:var(--mute);font-size:13px}
details.gdone>summary::after{content:"";width:9px;height:9px;margin-left:auto;align-self:center;border-right:2px solid var(--mute);border-bottom:2px solid var(--mute);transform:translateY(-3px) rotate(45deg)} details.gdone[open]>summary::after{transform:translateY(2px) rotate(-135deg)}
details.gdone>.gcard{margin:0 10px 10px}
.hist .l10b{position:relative;height:150px;margin:2px 0 8px;max-width:440px} .hist .l10b ol{list-style:none;margin:0;padding:0 46px 0 0;height:100%;display:flex;gap:4px;align-items:stretch}   /* the gutter on the right holds the line's label, clear of the last bar */
.hist .l10b li{flex:1;min-width:0;display:grid;grid-template-rows:16px 1fr 14px 16px;justify-items:center;text-align:center;margin:0;padding:0;border:0;background:none}
.hist .l10b li .v{font-size:10.5px;font-weight:700;color:var(--ink);line-height:16px;font-variant-numeric:tabular-nums}
.hist .l10b li .b{align-self:end;width:100%;max-width:24px;border-radius:3px 3px 0 0;background:var(--bad);opacity:.75} .hist .l10b li.ov .b{background:var(--good);opacity:1}
.hist .l10b li .k{font-size:10px;font-weight:800;line-height:14px;color:var(--bad)} .hist .l10b li.ov .k{color:var(--good)}
.hist .l10b li .o{font-size:9.5px;color:var(--mute);line-height:16px;letter-spacing:.02em}
.hist .l10b .ln{position:absolute;left:0;right:0;border-top:2px dashed var(--ink);pointer-events:none} .hist .l10b .ln i{position:absolute;right:0;top:-9px;font-style:normal;font-size:10px;font-weight:700;background:var(--ink);color:var(--bg);border-radius:4px;padding:1px 5px;line-height:1.4}
.slip li .why{grid-column:1/-1} .slip li .hrs{grid-column:1/-1;font-size:12px;color:var(--mute);padding:4px 8px;border-left:3px solid #c9a227;background:rgba(201,162,39,.08)} .slip li .hrs.on{border-left-color:#1a1a1a} .slip li .hrs b{display:inline;font-weight:700;color:var(--ink)} .slip li .hrs button{font:inherit;font-size:11.5px;font-weight:700;margin-left:6px;padding:3px 8px;border:1px solid #c9a227;border-radius:3px;background:#1a1a1a;color:#e8c55a;cursor:pointer} .slip li small.swl{font-weight:700;color:#8a6d12;margin-left:4px} .slip li .hrs.dk{border-left-color:#53d337;background:rgba(83,211,55,.10)} .slip li .hrs.dk button{background:#53d337;border-color:#53d337;color:#0b1a07} .slip li .hrs.hr{border-left-color:#5b2d8e;background:rgba(91,45,142,.08)} .slip li .hrs.hr button{background:#5b2d8e;border-color:#5b2d8e;color:#fff} .slip li small.swl.dk{color:#2f8f1c} .slip li small.swl.hr{color:#5b2d8e}
.lg .gdo{color:var(--bad);font-size:10px;letter-spacing:.06em;text-transform:uppercase}
.bar{height:4px;background:var(--barbg);border-radius:2px;position:relative;width:64px;margin-left:auto}
.bar i{position:absolute;left:0;top:0;bottom:0;background:var(--bar);border-radius:2px}
.bar em{position:absolute;top:-3px;width:2px;height:10px;background:var(--red)}
.more{padding:10px 14px;color:var(--mute);font-size:12px}
.lad{display:inline-flex;align-items:center;gap:2px;vertical-align:middle}
.lad button{font:inherit;width:22px;height:22px;line-height:20px;padding:0;border:1px solid var(--line);border-radius:3px;background:var(--chalk);color:var(--ink);cursor:pointer;font-size:14px}
.lad button:disabled{opacity:.3;cursor:default}
.lad button:hover:not(:disabled){border-color:var(--red)}
.lad b{min-width:44px;text-align:center;font-family:var(--display);font-weight:600;font-size:14px}
.lad .dots{display:inline-flex;gap:2px;margin-left:4px}
.lad .dots i{width:4px;height:4px;border-radius:50%;background:var(--line)} .lad .dots i.on{background:var(--red)}
.slip li .lad b{font-size:13px;min-width:40px} .slip li .lad button{width:20px;height:20px;line-height:18px;font-size:12px}
.slip{position:sticky;top:120px}
.slip ul{list-style:none;margin:0;padding:0}
.slip li{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:8px;align-items:center;padding:8px 14px;border-bottom:1px solid var(--line);font-size:13px}
.slip li b{display:block;font-weight:600}
.slip li span{color:var(--mute);font-size:11.5px}
.slip li .x{background:none;border:0;color:var(--mute);font-size:18px;cursor:pointer;padding:0 4px}
.slip li.empty{display:block;padding:18px 14px;color:var(--mute);font-size:13px}
.price{padding:12px 14px;display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;font-size:12.5px;border-bottom:1px solid var(--line)}
.price div{display:flex;flex-direction:column}
.price small{color:var(--mute);font-size:11px;letter-spacing:.04em;text-transform:uppercase}
.price b{font-family:var(--display);font-size:22px;font-weight:700;line-height:1.1}
.price .wide{grid-column:1/-1}
.price .sgwhy{border-left:3px solid var(--line);padding-left:9px} .price .sgwhy span{font-size:12px;line-height:1.4;color:var(--mute)}
.price .sgq .sgqr{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:5px}
.price input.bkin{font:inherit;font-size:16px;width:104px;min-height:38px;padding:0 9px;margin-left:5px;border:1.5px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}   /* was the browser's bare white box */
.price .sgq input{font:inherit;font-size:16px;font-weight:700;width:92px;min-height:42px;padding:0 10px;border:1.5px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font-variant-numeric:tabular-nums}
.price .sgq input.bad{border-color:var(--bad)} .price .sgq input:focus{outline:none;border-color:var(--ink)}
.price .sgq button{font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;min-height:42px;padding:0 13px;border-radius:8px;border:1.5px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.price .sgq #sgqSign{min-width:42px;padding:0;font-size:19px;font-family:var(--body)} .price .sgq #sgqGo{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.take{padding:10px 14px;background:var(--chalk);font-size:13px;border-bottom:1px solid var(--line)}
.tgt{padding:10px 14px 12px;border-bottom:1px solid var(--line)}
.tgt .row{display:flex;align-items:baseline;justify-content:space-between;gap:10px;font-size:12px;color:var(--mute)}
.tgt .row b{font-family:var(--display);font-size:18px;color:var(--ink)}
.tgt input[type=range]{width:100%;margin:8px 0 2px;accent-color:var(--red)}
.tgt .ends{display:flex;justify-content:space-between;font-size:11px;color:var(--mute)}
.tgt .hint{font-size:11.5px;color:var(--mute);margin:6px 0 0}
.tgt[hidden]{display:none}
.take b{color:var(--good)}
.flags{padding:8px 14px;font-size:12px;color:var(--warn);border-bottom:1px solid var(--line)}
/* 12/4: the slip's notes in plain words, grouped - fix / fight / risk under the legs, the rest under More numbers */
.snotes{padding:6px 14px 2px;display:grid;gap:8px} .snotes[hidden]{display:none}
.nt{border-left:3px solid var(--warn);padding:2px 0 2px 10px} .nt b{display:block;font-size:12.5px;font-weight:800;letter-spacing:.01em;margin:0 0 2px;color:var(--ink)}
.nt ul{margin:0;padding:0;list-style:none} .slip .nt li,.nt li{display:block;padding:0;border:0;font-size:13px;line-height:1.45;color:var(--ink);margin:3px 0}
.nt.fix{border-left-color:var(--bad)} .nt.fix b{color:var(--bad)} .nt.info{border-left-color:var(--line)} .nt.info li{color:var(--mute)}
.ntfix{font:inherit;font-size:12.5px;font-weight:700;display:inline-flex;align-items:center;margin:6px 0 2px;padding:4px 12px;min-height:36px;border-radius:8px;border:1px solid var(--bad);background:transparent;color:var(--bad);cursor:pointer}
.flags .nt{margin:2px 0 8px}
.sweepv{margin:10px 14px;padding:12px 14px;border:2px solid var(--red);border-radius:12px;background:var(--chalk)}
.sweepv[hidden]{display:none}
.sweepv .vh{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}
.sweepv .vh small{font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--mute)}
.sweepv .vh b{font-family:var(--brand);font-style:italic;font-weight:800;font-size:24px;line-height:1.05;letter-spacing:-.01em}
.sweepv .vh b.ok{color:var(--good)} .sweepv .vh b.mid{color:var(--warn)} .sweepv .vh b.bad{color:var(--bad)}
.sweepv p{margin:7px 0 0;font-size:13.5px;line-height:1.45}
.sweepv p small{color:var(--mute)}
.sweepv .sw{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.sweepv .sw button{font:inherit;font-size:12.5px;font-weight:600;min-height:36px;padding:0 11px;border-radius:8px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;text-align:left}
.sweepv .sw button.go{border-color:var(--red)}
.sweepv .fine{color:var(--mute);font-size:11.5px;margin-top:8px}
.flags:empty{display:none}
.acts{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px}
.acts button{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:none;border:1px solid var(--line);border-radius:3px;padding:6px 10px;cursor:pointer}
.acts button.pri{border-color:var(--red)} .acts a.fd,.lg a.fd{font:inherit;font-size:12px;font-weight:700;color:#fff;background:#1493ff;border:1px solid #1493ff;border-radius:3px;padding:6px 10px;text-decoration:none;white-space:nowrap} .acts a.fd[aria-disabled=true]{opacity:.45;pointer-events:none}
.acts button:hover{border-color:var(--red)}
.lg > .mk small.bks{display:block;font-size:10.5px;color:var(--mute)} .bks span{margin-right:6px} .bks span.best{color:var(--good);font-weight:700} .bks em{font-style:normal;color:var(--good)}
.acts a.fd.dk,.saved .ops a.fd.dk{background:#53d337;border-color:#53d337;color:#0b1a07} .acts a.fd.hr,.saved .ops a.fd.hr{background:#5b2d8e;border-color:#5b2d8e;color:#fff} .acts a.fd[aria-disabled=true]{opacity:.5;pointer-events:none}
.price .books3{display:flex;flex-direction:row;flex-wrap:wrap;gap:4px 14px;align-items:baseline} .price .books3 small{flex-basis:100%} .price .books3 span{font-size:13px} .price .books3 span b{font-size:15px} .price .books3 span.best b{color:var(--good)} .price .books3 i{font-style:normal;font-size:11px;color:var(--mute);flex-basis:100%}
.saved{padding:10px 14px;border-top:1px solid var(--line)}
.saved h3{margin:0 0 6px;font-family:var(--display);font-size:15px;letter-spacing:.04em;text-transform:uppercase}.saved h3 small{font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;color:var(--mute);font-size:12px;margin-left:6px}
.saved .none{font-size:12.5px;color:var(--mute)} .saved .none.moved{margin:8px 0 0;line-height:1.5} .saved .none.moved a{color:var(--ink)}
.saved table{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.saved th{text-align:left;font-family:var(--display);font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);padding:4px 6px;border-bottom:1px solid var(--line)}
.saved td{padding:6px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.saved td.r,.saved th.r{text-align:right;white-space:nowrap}
.saved .lgt{display:inline-flex;align-items:center;gap:4px;margin-top:3px;font:inherit;font-size:12px;font-weight:600;color:var(--mute);background:none;border:1px solid var(--line);border-radius:12px;padding:2px 9px;cursor:pointer;white-space:nowrap} .saved .lgt i{font-style:normal;transition:transform .15s} .saved .lgt.on{color:var(--ink);border-color:var(--red)} .saved .lgt.on i{transform:rotate(180deg)} .saved tr.lgrow td{padding:0 6px 10px;border-bottom:1px solid var(--line)} .saved tr.lgrow[hidden]{display:none} .saved .sllegs{list-style:none;margin:0;padding:8px 10px;background:var(--chalk);border-radius:6px;display:grid;gap:5px} .saved .sllegs li{padding:2px 0 !important;border:0 !important;grid-template-columns:none;display:flex;flex-wrap:wrap;gap:2px 8px;align-items:baseline;font-size:13px;line-height:1.35} .saved .sllegs li b{font-weight:600;display:inline} .saved .sllegs li span{color:var(--mute)} .saved tr:has(+ tr.lgrow:not([hidden])) td{border-bottom:0} .saved td.nm b{display:block}.saved td.nm small{color:var(--mute);display:block;line-height:1.35}
.saved tr.cur td{background:color-mix(in srgb,var(--red) 8%,transparent)}
.saved .ops{white-space:nowrap}.saved .ops button,.saved .ops a{font:inherit;font-size:11.5px;font-weight:600;padding:3px 7px;border-radius:3px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer;text-decoration:none;margin-left:3px}
.saved .ops a.fd{background:#1493ff;border-color:#1493ff;color:#fff}.saved .ops button.del{color:var(--mute)}
.saved .e.up{color:var(--good)}.saved .e.dn{color:var(--bad)}
/* owner 10/31: saved slips are one card per slip (name + legs, then FanDuel / Model / Edge / $10 pays, then the buttons) so nothing runs off the side of the betslip */
.saved{overflow:hidden} .saved h3 small{display:block;margin:2px 0 0}
.saved table,.saved tbody{display:block;width:100%} .saved thead{display:none}
.saved tbody tr:not(.lgrow){display:grid;grid-template-columns:repeat(4,minmax(0,1fr));column-gap:6px;padding:9px 2px 8px;border-bottom:1px solid var(--line)}
.saved tbody tr:not(.lgrow) td{border:0 !important;padding:0;min-width:0}
.saved tbody td.nm{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;margin-bottom:6px;min-width:0} .saved tbody td.nm b{display:inline} .saved tbody td.nm small{flex-basis:100%} .saved tbody td.nm .lgt{margin-top:0}
.saved tbody td.r{text-align:left;font-size:14px;font-weight:600}
.saved tbody td.r::before{display:block;font-family:var(--display);font-size:10px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin-bottom:1px}
.saved tbody td.r:nth-child(2)::before{content:"FanDuel"} .saved tbody td.r:nth-child(3)::before{content:"Model"} .saved tbody td.r:nth-child(4)::before{content:"Edge"} .saved tbody td.r:nth-child(5)::before{content:"$10 pays"}
.saved tbody td.ops{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;white-space:normal}
.saved tbody .ops button,.saved tbody .ops a{margin-left:0;padding:6px 12px;font-size:12.5px} .saved tbody .ops button.del{margin-left:auto}
.saved tbody tr.lgrow{display:block} .saved tbody tr.lgrow td{display:block;padding:0 0 10px}
.saved tbody tr.cur{background:color-mix(in srgb,var(--red) 8%,transparent)} .saved tbody tr.cur td{background:none}
#savepin{display:none}
.svpop{position:fixed;inset:0;z-index:200;display:grid;place-items:center;padding:18px;background:rgba(8,12,20,.62)}
.svpop .svbox{display:block;width:100%;max-width:380px;box-sizing:border-box;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:16px;padding:20px;box-shadow:0 18px 50px rgba(0,0,0,.45);text-align:left}
.svpop h3{margin:0 0 4px;font-family:var(--display);font-weight:700;font-size:24px;line-height:1.1;color:var(--ink)} .svpop p{margin:0 0 14px;color:var(--mute);font-size:15px;line-height:1.45} .svpop p b{color:var(--ink)}
.svpop label{display:block;font-size:13px;font-weight:700;color:var(--mute)} .svpop input{display:block;width:100%;box-sizing:border-box;margin:6px 0 16px;font:inherit;font-size:16px;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink)}
.svpop .svbt{display:flex;gap:10px;justify-content:flex-end} .svpop .svbt button,.svpop .svbt a{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 20px;border-radius:999px;border:1px solid var(--line);background:none;color:var(--ink);font:inherit;font-weight:700;font-size:15px;text-decoration:none;cursor:pointer}
.svpop .svbt .pri{background:var(--red);border-color:var(--red);color:#fff;flex:1} .svpop .svok{width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:var(--good);color:#fff;font-size:28px;font-weight:700;margin:0 0 12px}
.saved .namebox{display:flex;gap:6px;margin:6px 0}.saved .namebox input{flex:1;font:inherit;font-size:13px;padding:6px 8px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:var(--ink)}
.quick{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px;border-bottom:1px solid var(--line)}
.quick button{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:3px;padding:6px 10px;cursor:pointer}
.quick button:hover{border-color:var(--red)}
.gen{display:grid;gap:8px;padding:10px 14px;border-bottom:1px solid var(--line);font-size:13px}
.gen .grow{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.gen .grow > b{font-family:var(--display);letter-spacing:.06em;text-transform:uppercase;font-size:13px}
.gen #genT{width:84px;font:inherit;font-size:16px;font-weight:700;padding:5px 8px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:var(--ink)}
.gen .presets{display:flex;gap:4px;flex-wrap:wrap} .gen .presets button{font:inherit;font-size:12px;padding:4px 7px;border:1px solid var(--line);border-radius:3px;background:var(--chalk);color:var(--ink);cursor:pointer}
.gen .opts label{display:inline-flex;align-items:center;gap:4px} .gen #genX{flex:1 1 160px;min-width:0;font:inherit;font-size:16px;padding:5px 8px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:var(--ink)}
.gen select{font:inherit;font-size:16px}
.gen .btn{font:inherit;font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;background:var(--red);color:#fff;border:0;border-radius:4px;padding:8px 14px;cursor:pointer}
.gen .note{color:var(--mute);font-size:12px}
.gen .sug{border:1px solid var(--line);border-radius:6px;padding:8px 10px;margin-top:6px;background:var(--card)}
.gen .sug .sh{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-family:var(--display);font-weight:700}
.gen .sug .sh b{font-size:18px} .gen .sug ul{margin:4px 0 6px;padding-left:16px} .gen .sug li{margin:1px 0}
.gen .sug button{font:inherit;font-size:12px;font-weight:600;border:1px solid var(--red);color:var(--red);background:none;border-radius:3px;padding:4px 10px;cursor:pointer}
.note{padding:10px 14px;font-size:11.5px;color:var(--mute);line-height:1.45}
.slipbar{display:none}
@media (max-width:900px){
  .bld{grid-template-columns:1fr}
  .legs{max-height:none}
  .slip{position:static}
  .slipwrap{position:fixed;left:0;right:0;bottom:var(--bs-tabs,0px);z-index:40;max-height:75vh;overflow:auto;background:var(--card);border-top:2px solid var(--red);box-shadow:0 -8px 30px rgba(0,0,0,.4);transform:translateY(calc(100% - 52px));transition:transform .2s}
  .slipwrap.open{transform:none}
  .slipbar{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:0 14px;height:52px;cursor:pointer;font-size:13px}
  .slipbar b{font-family:var(--display);font-size:16px}
  .slipbar .n{background:var(--red);color:#fff;border-radius:99px;padding:1px 8px;font-weight:700;font-size:12px}
  body{padding-bottom:64px}
  /* owner 11/14 ("the screen gets weird on the phone where I can't see some of the buttons"). Root cause: phones zoom page content 1.1x
     (BIGGER_CSS in build_site.py) and the slip sat inside the zoomed grid, so the fixed sheet came out 10% bigger than its own numbers:
     it ran up under the site header (hiding its close bar) and stopped short of the tab bar (page peeking through). On phones the script
     now moves the slip out to <body>, which the zoom skips, so its size and position are real pixels; only the slip's contents get the
     1.1x so the text matches the page. The sheet stops below the header in the visible height (dvh), the open/close bar stays pinned at
     the top while the slip scrolls, the FanDuel/DraftKings row stays pinned at the bottom, and the sheet tucks 10px behind the tab bar. */
  body > .slipwrap{bottom:calc(var(--bs-tabs,0px) - 10px);padding-bottom:10px;max-height:calc(100vh - var(--bs-tabs,0px) - 60px);max-height:calc(100dvh - var(--bs-tabs,0px) - 46px - env(safe-area-inset-top,0px));overscroll-behavior:contain;-webkit-overflow-scrolling:touch;transform:translateY(calc(100% - 62px))}
  body > .slipwrap.open{transform:none}
  body > .slipwrap > .panel{zoom:1.06;overflow:visible}
  @media (max-width:760px){ body > .slipwrap > .panel{zoom:1.1} }
  .slipwrap .slipbar{position:sticky;top:0;z-index:4;background:var(--card);border-bottom:1px solid var(--line);font-size:14px}
  .slipwrap.open .slipbar::after{content:"Close \25BE";font-size:12px;color:var(--mute);font-weight:600;white-space:nowrap}
  .slipwrap.open #savepin{display:flex;align-items:center;justify-content:center;flex:1 1 100%;min-height:44px;padding:0 18px;font-size:15px;font-weight:700;background:var(--red);border:1px solid var(--red);color:#fff;border-radius:8px}
  .slipwrap.open .acts.books3{position:sticky;bottom:0;z-index:3;background:var(--card);grid-column:1/-1;margin:0;padding:10px 14px;box-shadow:0 -8px 14px rgba(0,0,0,.14)}
  .lg{grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:"pz who who" "mk mk add";row-gap:6px}   /* owner 10/28: name + game on top; then the arrow, the prop, its dots and matchup, + Add; the prices; model / book / edge */
  .lg > .pz{grid-area:pz} .lg > .who{grid-area:who} .lg > button{grid-area:add;align-self:start;margin-top:2px} .lg > .nums:not(.bk){display:none} .lg > .mk .d,.lg > .mk small.bks,.lg > .who .dprow{display:none} .lg > .mk .m{display:inline}
  .lg > .mk .dprow.m{display:inline-flex} .lg > .mk small.bkl{display:block;flex-basis:100%;font-size:12px;color:var(--mute)} .lg > .mk small.bkl .best{color:var(--good);font-weight:700} .lg > .mk small.mp{flex-basis:100%} .lg > .mk small.mp b{font-weight:700} .lg > .mk{grid-area:mk;text-align:left;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px} .lg > .mk small{display:inline;text-align:left} .lg > .nums:not(.bk){grid-area:nums;align-self:center}
  .lg > .nums.bk{display:none} .lg > .mk small.mp{display:block} .lg > .who b{white-space:normal}
}
/* ---- player cards (owner 10/28) ---- */
.pc{list-style:none;margin:0 0 12px;padding:0;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
a.pname{color:inherit;text-decoration:none;cursor:pointer} a.pname:hover,a.pname:focus-visible{text-decoration:underline;text-underline-offset:2px;text-decoration-color:var(--red)} /* owner 10/31: tap the name for his player page */
.pc .pch{display:flex;align-items:flex-start;gap:10px;padding:12px 14px 8px} .pch .pcn{flex:1;min-width:0} .pcg small a.pplink{color:inherit;text-decoration:underline;text-underline-offset:2px} .pcg .mul{font-family:var(--display);font-weight:600;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;margin-right:-6px} .pcg .mup{max-width:100%}
.pc .pch .pz{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;color:var(--red);width:24px;padding-top:4px;flex:none}
.pc .pcn{flex:1;min-width:0} .pc .pcn > b{display:block;font-size:17px;font-weight:700;line-height:1.2}
.pc .pcn .pcg{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;margin-top:4px;color:var(--mute);font-size:12px}
.pc .posm{display:inline-flex;align-items:center;gap:4px;white-space:nowrap;font-family:var(--display);font-weight:700;font-size:11.5px;letter-spacing:.04em;padding:2px 7px;border-radius:4px;color:#fff;background:var(--c)} .pc .posm b{font-weight:800} .pc .posm small{font-weight:600;opacity:.85;font-size:10px}
.pc .pcall{flex:none;font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:none;border:1px solid var(--line);border-radius:999px;padding:5px 11px;cursor:pointer;white-space:nowrap} .pc .pcall .car{font-style:normal;font-size:10px;color:var(--mute)} .pc .pcall:hover,.pc.open .pcall{border-color:var(--red)}
.pc .why{margin:0 14px 8px}
.pc .pcb{display:grid;gap:8px;padding:0 10px 10px}
@media (min-width:901px){ .pc.open .pcb{grid-template-columns:1fr 1fr} }
.pb{background:color-mix(in srgb,var(--chalk) 55%,transparent);border:1px solid var(--line);border-radius:11px;padding:10px 12px 10px}
.pb .pbh{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px}
.pb .pbh .mkbtn{font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.02em;color:var(--ink)}
.seg{display:inline-flex;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:2px;gap:2px}
.seg button{font:inherit;font-size:12px;font-weight:700;padding:4px 10px;border:0;border-radius:6px;background:none;color:var(--mute);cursor:pointer;white-space:nowrap}
.seg button.on{background:var(--red);color:#fff} .seg button:disabled{opacity:.4;cursor:not-allowed}
.pb .pbl{display:grid;grid-template-columns:auto 1fr;grid-template-areas:"line rng" "note note";align-items:center;column-gap:12px}
.pb .pbline{grid-area:line;font-family:var(--display);font-weight:800;font-size:22px;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}
.pb .rng{grid-area:rng;width:100%;margin:0;accent-color:var(--red);height:28px} .pb .rng:disabled{opacity:.35}
.pb .pbnote{grid-area:note;font-size:10.5px;color:var(--mute);letter-spacing:.04em;text-transform:uppercase;margin-top:2px}
.pb .pbm{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:8px 0 8px} .pb .pbm .proj{color:var(--mute);font-size:11.5px}
.pb .pbp{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px}
.pb .pbk{display:inline-flex;gap:10px;font-variant-numeric:tabular-nums;font-weight:700;font-size:14px} .pb .pbk small{display:block;font-size:9.5px;font-weight:600;letter-spacing:.08em;color:var(--mute)} .pb .pbk .best{color:var(--good)}
.pb .pbn{display:inline-flex;flex-direction:column;line-height:1.1;font-variant-numeric:tabular-nums} .pb .pbn b{font-size:14px} .pb .pbn small{font-size:9.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.pb .add{margin-left:auto;font:inherit;font-size:13px;font-weight:700;color:var(--ink);background:none;border:1.5px solid var(--red);border-radius:8px;padding:7px 13px;cursor:pointer;white-space:nowrap}
.pb .add.in{background:var(--red);color:#fff} .pb .add.lockd{border-color:var(--line);color:var(--mute);cursor:not-allowed}
.pb .tierb{display:inline-block;margin-top:8px;font-size:10px;font-weight:700;letter-spacing:.03em;padding:2px 6px;border-radius:3px;background:#d7332a;color:#fff} .pb .tierb.t-td{background:#7a3fd0} .pb .tierb.t-safe{background:#1f7a4d} .pb .tierb.t-sp{background:none;color:var(--ink);border:1px solid var(--line);margin-left:4px} .pb .hist{margin-top:8px}
.pb.td .pbh{margin-bottom:2px}

/* ---- slip panel cleanup (owner 10/28): one collapsible build box, book buttons by name, a BetSweep social button ---- */
.buildbox{border-bottom:1px solid var(--line)} .buildbox summary{list-style:none;display:flex;align-items:center;gap:8px;padding:10px 14px;cursor:pointer} .buildbox summary::-webkit-details-marker{display:none}
.buildbox summary b{font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;white-space:nowrap} .buildbox summary small{color:var(--mute);font-size:11.5px} .buildbox summary .car{margin-left:auto;font-style:normal;color:var(--mute);font-size:11px;transition:transform .15s} .buildbox[open] summary .car{transform:rotate(180deg)}
.buildbox .quick{border-bottom:0;padding-top:2px} .buildbox .gen{border-bottom:0;padding-top:0}
.acts.books3{padding-bottom:4px} .acts.books3 a.fd{flex:1;text-align:center;font-size:13px;padding:9px 10px;border-radius:8px}
.acts.share{padding-top:4px;align-items:stretch}
.acts .social{flex:1;display:inline-flex;align-items:center;gap:10px;text-align:left;font:inherit;padding:8px 12px;border-radius:10px;border:1.5px solid var(--red);background:linear-gradient(135deg,color-mix(in srgb,var(--red) 14%,var(--card)),var(--card));color:var(--ink);cursor:pointer}
.acts .social img{width:34px;height:34px;border-radius:50%;flex:none} .acts .social b{display:block;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.02em;line-height:1.1} .acts .social small{display:block;color:var(--mute);font-size:11px;margin-top:2px}
.acts .social:hover{background:linear-gradient(135deg,color-mix(in srgb,var(--red) 24%,var(--card)),var(--card))}
.acts.share #shortl{border-radius:10px;padding:8px 12px;align-self:center}

/* owner 11/28 9:12 PM: the slip's sheet look is shared with the boards' slip - template.html (SLIP2 CSS) */
@media (max-width:900px){ body > .slipwrap > .panel.slip{zoom:1} .slipwrap{background:var(--bg)} .slipwrap .slipbar{background:var(--bg)} .slipwrap.open .panel.slip > .acts.books3{position:sticky;bottom:0;z-index:3;background:var(--bg);padding:8px 14px;box-shadow:0 -8px 14px rgba(0,0,0,.14)} }
/* 12/5: a price-only leg (no model read) - the dash where the model's chance and edge go, in the muted ink */
.pbn.nmr b,.nums.nmr b,b.nmr{color:var(--mute)} .pbn.nmr small,.nums.nmr small{color:var(--mute)} .nt.read{border-left-color:var(--mute)}
"""

try:
    import how_stats as _HOWS; _PLUS_TXT = _HOWS.plus_phrase(globals().get("IN", "in"), html=False)   # 11/17: counted from the graded legs on every build
except Exception as _e: _PLUS_TXT = "Weeks 6-10: 40% hit against a 30% price, +30% at a unit each (175 legs)"
try: _TIER_TXT = _HOWS.tier_phrases(globals().get("IN", "in"))   # the even / touchdown / safe chips' records, counted the same way
except Exception as _e: _TIER_TXT = {"even": "overs like this, Weeks 6-10: 59% hit against a 53% price (152 legs)", "td": "Weeks 6-10, before the role rule: 38% hit against a 39% price (47 legs, a small sample)", "safe": "Weeks 6-10: 64% hit against a 68% price (333 legs)"}
# 12/2 night (owner: "Get to work on it now"): the page's data in two files. DATA stays whole for everything that reads
# out/builder_data.json (the Game Desk, Live, Line shop, the slip files). The PAGE gets a copy without what its script only shows
# when a card is opened - each flag's sentence (kind and label stay: the risk score and every filter read only those), the defense
# game tables - and without the two link fields the script never reads (bks[book].u, fd.u; it builds links from the ids). The rest
# goes in a second file the script fetches after it has drawn (out/builder_more.js -> /build/data-<hash>.js, build_site.py).
# 12/4 (builder data split phase 2): leg fields the page's script never reads (checked by name against every script on the page, Ask
# and the slip import) - they stay in out/builder_data.json for the pages that do read them, but the page's copy leaves them out.
_PAGE_UNUSED = ("raw_p", "bnd", "dv", "trl", "nzr", "p_model", "bko", "nz", "rzs", "flat")
def _page_split(D):
    import copy as _cp, hashlib as _hl, collections as _co
    A = dict(D); fh = []; legs = []; bks = []; ba = []
    for l in D["legs"]:
        m = {k: v for k, v in l.items() if k not in _PAGE_UNUSED}
        if m.get("fh"): fh.append([f[2] if len(f) > 2 else "" for f in m["fh"]]); m["fh"] = [list(f[:2]) for f in m["fh"]]
        else: fh.append(0)
        # phase 2: the other books' prices (bks: DraftKings / Hard Rock at our rung; ba: their nearest line) go to the second file. The
        # page reads them only to show those books' prices and to make their links - FanDuel's price, the slip, the risk tags and the
        # order of the cards never use them - so until the file lands a card shows FanDuel only and the DK / HR buttons stay hidden.
        x = m.pop("bks", None)
        if isinstance(x, dict): x = {b: ({k: v for k, v in y.items() if k != "u"} if isinstance(y, dict) else y) for b, y in x.items()}
        bks.append(x or 0); ba.append(m.pop("ba", None) or 0)
        if isinstance(m.get("fd"), dict): m["fd"] = {k: v for k, v in m["fd"].items() if k != "u"}
        legs.append(m)
    # phase 2: each leg's warning (w, read by the filters as well as shown) stays in the page's file, written as numbers into one table of
    # its "; "-separated parts (589 parts for 1,765 warned legs on 12/3): the inline script after the data puts the same strings back
    # before any other script runs, and Ask does the same when it reads the file as text.
    cnt = _co.Counter(p for m in legs if isinstance(m.get("w"), str) and m["w"] for p in m["w"].split("; "))
    if cnt:
        wt = [p for p, _ in cnt.most_common()]; wi = {p: i for i, p in enumerate(wt)}
        for m in legs:
            if isinstance(m.get("w"), str) and m["w"]: m["w"] = [wi[p] for p in m["w"].split("; ")]
        A["wt"] = wt
    A["legs"] = legs
    pf = D.get("pf") or {}; A["pf"] = {k: [list(f[:2]) for f in v] for k, v in pf.items()}
    A.pop("def", None)
    M = {"n": len(legs), "built": D.get("built"), "fh": fh, "pf": {k: [f[2] if len(f) > 2 else "" for f in v] for k, v in pf.items()}, "def": D.get("def") or {}, "bks": bks, "ba": ba}
    body = "window.__BS2 = " + json.dumps(M, separators=(",", ":")) + ";if(window.__bsMore)window.__bsMore(window.__BS2);"
    return A, body, "data-" + _hl.sha1(body.encode()).hexdigest()[:12] + ".js"
_DATA_P = dict({k: v for k, v in DATA.items() if k != "nm"}, legs=LEGS + NM)   # 12/5: the price-only legs ride after the model's (their i run on)
try: DATA_PAGE, MORE_BODY, MORE_NAME = _page_split(_DATA_P)
except Exception as _e: print("warn: the data file was not split (the page carries all of it):", _e); DATA_PAGE, MORE_BODY, MORE_NAME = _DATA_P, "", ""
BUILDER_JS = r"""
(function(){
  var D = window.__BS;
  var legs = D.legs, games = {}, gorder = [];
  var PF = D.pf || {};
  // 12/2 night (owner: "Get to work on it now" - the page ready sooner): the page's data file no longer carries the flag sentences
  // or the defense game tables (a third of the file, read only when a card is opened). They come in a second file fetched once
  // this script has drawn (window.__BSM names it; __bsMore below puts them in place). Until then a flag is its kind and its
  // label - which is all the risk score, the filters and the picks ever read - with an empty sentence, and D.def is empty.
  D.def = D.def || {};
  function blank(a){ (a || []).forEach(function(f){ if(f.length < 3) f[2] = ''; }); }
  Object.keys(PF).forEach(function(k){ blank(PF[k]); });
  // Games lock at kickoff: their legs leave the list and quick builds, their Add buttons lock, and slip legs from them are marked and left out of the FanDuel link.
  function started(gid){ var g = games[gid]; return !!(g && g.ko && Date.now() >= g.ko); }
  var LV = {};   // live status per game (live.py: ESPN scoreboard, with a 4.5-hours-after-kickoff fallback)
  function finished(gid){ var s = LV[gid]; if(s) return s.st === 'post'; var g = games[gid]; return !!(g && (g.fin || (g.ko && Date.now() >= g.ko + 4.5*3600e3))); }
  legs.forEach(function(l){ var base = PF[l.pl] || []; var fh = l.fh || []; blank(fh); var bad = fh.filter(function(f){ return f[0] === 'bad'; }); l.fl = bad.concat(base).concat(fh.filter(function(f){ return f[0] !== 'bad'; })); });
  D.games.forEach(function(g){ games[g.gid] = g; gorder.push(g.gid); });
  // The slip is shared with the matchup boards: legs are stored by key (player|market|line) under one localStorage entry per week.
  var sel = {}, KEYS = 'bs_slipk_w' + D.week, extraKeys = [];
  function legKey(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }
  // Other books: a leg is sent to DraftKings / Hard Rock at its exact rung when the book posts it (l.bks[b]), otherwise at the book's nearest
  // line (l.ba[b], hrswap.py / glbooks.py). The slip itself stays priced at FanDuel; the note under the buttons lists every substituted line.
  var BN = {dk: 'DraftKings', hr: 'Hard Rock'};
  /*SLIPLINK<*/ /* the four functions between these marks make a slip's link at each book and touch nothing on the page; slipdrawer.py lifts
     them as they stand (11/28) so the betslip that opens on other pages sends the same links. `started` is the only name they use from outside. */
  function bookPick(l, b){ if(l.bks && l.bks[b]) return {s: l.bks[b].s, o: l.bks[b].o, sub: false}; if(l.ba && l.ba[b]) return {s: l.ba[b].s, o: l.ba[b].o, ln: l.ba[b].ln, sub: true}; return null; }
  /*>SLIPLINK*/
  function subName(l, x){ if(l.gl){ var sd = l.gl.side; return l.m === 'Total' ? (sd === 'OVER' ? 'Over ' : 'Under ') + x.ln : sd + ' ' + (x.ln > 0 ? '+' : '') + x.ln; } return l.pl + ' ' + x.ln + '+'; }
  var TIERL = {plus: "Model's Best · plus-money edge", even: "Model's Best · even odds", td: "Model's Best · TD", safe: "Model's Best · short-priced"};
  var TIERT = {plus: '+150 or longer and the model is 5+ points over FanDuel\'s implied chance (receptions, receiving yards, TDs, passing) - __PLUS_TXT__', even: 'Priced near even money and the model is 8+ pts off FanDuel - __EVEN_TXT__', td: 'Anytime TD at +200 or shorter that the model rates at or above FanDuel\'s price, for a player with a real role - __TD_TXT__', safe: 'Model 65%+ and at or above the price, priced longer than -200, none of our red flags - __SAFE_TXT__'};
  function tierChip(l){ return (l.tier ? '<span class="tierb t-' + l.tier + '" title="' + esc(TIERT[l.tier]) + '">' + TIERL[l.tier] + '</span>' : '')
    + (l.sp ? '<span class="tierb t-sp" title="A leg our house slip can be built from: priced -130 to -199, the model well over the price, none of our red flags. On trial since Week 11.">Sweep pool</span>' : ''); }
  function lnTxt(l){ return l.u ? 'under ' + l.ln : Math.round(l.ln) + '+'; }   // unders show FanDuel's main line ('under 74.5')
  function legName(l){ return l.pl + (isGL(l) || isTD(l) || l.m === 'First TD' ? '' : ' ' + lnTxt(l)); }
  function bookNote(ls){ var el = $('#bknote'); if(!el) return; var out = [];
    ['dk', 'hr'].forEach(function(b){ if(!ls.some(function(l){ return bookPick(l, b); })) return;
      var miss = ls.filter(function(l){ return !bookPick(l, b); }), subs = ls.filter(function(l){ var x = bookPick(l, b); return x && x.sub; });
      if(miss.length) out.push(BN[b] + ' doesn\'t price ' + miss.map(legName).join(', ') + ', so the slip can\'t be sent there as built.');
      else if(subs.length) out.push('Send to ' + BN[b] + ' uses its nearest line where it doesn\'t post ours: ' + subs.map(function(l){ var x = bookPick(l, b); return subName(l, x) + ' (' + am(x.o) + ') for ' + (l.gl ? l.pl : lnTxt(l)); }).join(', ') + '. The prices and model % on this slip are FanDuel\'s.'); });
    el.innerHTML = out.map(esc).join('<br>'); }
  var KEYIDX = {}; legs.forEach(function(l){ if(!(legKey(l) in KEYIDX)) KEYIDX[legKey(l)] = l.i; });
  // audit 11/10: a game total's key is not unique - "Over 40.5|Total|41" was the main total of three Week 10 games and an alternate total of
  // most of the others. The key alone resolved to the FIRST leg with that number, so a reload, coming back to the tab or loading a saved
  // slip silently swapped the leg to another game at another price (IND-MIA over 40.5 at -115 came back as NYG-WAS over 40.5 at -142), and
  // two games' totals with one number collapsed into one leg. The slip now also remembers which game each such key belongs to
  // (bs_slipg_w<W>: {key: [gid, ...]}, in slip order). Keys only one game uses are untouched and the key format does not change.
  var KEYG = {}; legs.forEach(function(l){ var k = legKey(l), m = KEYG[k] = KEYG[k] || {}; if(!(l.g in m)) m[l.g] = l.i; });
  var GKEY = 'bs_slipg_w' + D.week;
  function readG(){ try { var g = JSON.parse(localStorage.getItem(GKEY) || '{}'); return g && typeof g === 'object' && !Array.isArray(g) ? g : {}; } catch(e){ return {}; } }
  function resolveKeys(ks, gmap){   // keys -> leg indexes (null = not on this page), each key going to the game on record for it; with none on record, the first game as before
    var used = {}, seen = {};
    return ks.map(function(k){ var m = KEYG[k]; if(!m) return null;
      var want = (gmap && gmap[k]) || [], n = seen[k] = (seen[k] || 0) + 1, g = want[n - 1], i = null;
      if(g != null && m[g] != null && !used[m[g]]) i = m[g];
      else { var gs = Object.keys(m); for(var x = 0; x < gs.length; x++){ if(!used[m[gs[x]]]){ i = m[gs[x]]; break; } } }
      if(i != null) used[i] = 1; return i; });
  }
  function gmapOf(idxs){ var g = {}; idxs.forEach(function(i){ var l = legs[+i]; if(!l) return; var k = legKey(l); if(KEYG[k] && (Object.keys(KEYG[k]).length > 1 || l.m === 'Total')) (g[k] = g[k] || []).push(l.g); }); return g; }
  try {
    var ks = JSON.parse(localStorage.getItem(KEYS) || 'null');
    if(Array.isArray(ks)){ var ix0 = resolveKeys(ks, readG()); ks.forEach(function(k, n){ if(ix0[n] != null) sel[ix0[n]] = true; else extraKeys.push(k); }); }
    else { (JSON.parse(localStorage.getItem('bs_slip_w' + D.week) || '[]')).forEach(function(i){ if(legs[i]) sel[i] = true; }); }
  } catch(e){}
  // ?add=player|market|line (one or more): legs handed over from the home page / boards land in the slip, then the query is cleared so a reload does not re-add
  var ADDED = null;
  try {
    var adds = new URLSearchParams(location.search).getAll('add');
    if(adds.length){
      ADDED = {ok: [], late: [], missing: []};
      if(new URLSearchParams(location.search).get('new')) { Object.keys(sel).forEach(function(k){ delete sel[k]; }); extraKeys.length = 0; }   // owner 11/1: promo-swap links replace the slip
      // owner 11/5: inactive-alert swap links (?drop=Player&add=key) take the ruled-out player's legs off the open slip first
      new URLSearchParams(location.search).getAll('drop').forEach(function(nm){ var n = String(nm).toLowerCase(); Object.keys(sel).forEach(function(i){ if(legs[i] && String(legs[i].pl).toLowerCase() === n) delete sel[i]; });
        for(var x = extraKeys.length - 1; x >= 0; x--) if(String(extraKeys[x]).split('|')[0].toLowerCase() === n) extraKeys.splice(x, 1); });
      adds.forEach(function(k){ var at = String(k).split('@'); if(at.length === 2 && KEYG[at[0]] && KEYG[at[0]][at[1]] != null){ var ig = KEYG[at[0]][at[1]]; if(started(legs[ig].g)) ADDED.late.push(legs[ig]); else { sel[ig] = true; ADDED.ok.push(legs[ig]); } return; }   // 11/14: key@GAME picks a total in its own game
        if(at.length === 2) k = at[0];
        if(k in KEYIDX){ var i = KEYIDX[k]; if(started(legs[i].g)) ADDED.late.push(legs[i]); else { sel[i] = true; ADDED.ok.push(legs[i]); } } else ADDED.missing.push(k); });
      save(); history.replaceState(null, '', location.pathname + location.hash);
    }
  } catch(e){}
  var GROUPS = {}; legs.forEach(function(l){ var k = l.pl + '|' + l.m; (GROUPS[k] = GROUPS[k] || []).push(l); });
  Object.keys(GROUPS).forEach(function(k){ GROUPS[k].sort(function(a,b){ return a.ln - b.ln; }); });
  var pick = {};   // player|market -> index into its ladder (set by the fader); default = best edge
  function ladderOf(l){ return GROUPS[l.pl + '|' + l.m]; }
  // Floor legs: the strategy that graded clean in week 6 - a primary role's line at 30-60% of the projection, -130 to -400, model not fading it, no role risk, no cold streak (Trending down / Usage falling). Ranked by probability, not edge.
  var FLOOR_MIN = {'Receiving Yards': 40, 'Receptions': 3, 'Rushing Yards': 50, 'Rush + Rec Yards': 60};
  // two-way backs: when a player's receiving projection is 20%+ of his rush+rec total, the combined line is the steadier floor (two volume
  // streams, lower variance per yard of projection), so his rushing-only floor legs step aside for the Rush + Rec leg when FanDuel offers one.
  var HAS_RR = {}; legs.forEach(function(l){ if(l.m === 'Rush + Rec Yards' && l.rr && l.rr.rec_share >= 0.2) HAS_RR[l.pl] = true; });
  function isFloor(l){ if(!(l.m in FLOOR_MIN) || l.alt || l.gl || l.proj == null || !(l.proj >= FLOOR_MIN[l.m])) return false; var d = l.ln / l.proj; if(!(d > 0.3 && d <= 0.6)) return false;
    if(l.o == null || l.o > -130 || l.o < -400) return false; if(l.p < l.bk - 0.05) return false; if(l.m === 'Rushing Yards' && l.pos === 'QB') return false;
    if(l.m === 'Rushing Yards' && HAS_RR[l.pl]) return false; if(l.m === 'Rush + Rec Yards' && !(l.rr && l.rr.rec_share >= 0.2)) return false;
    var w = l.w || ''; if(/Snap share slipping|Next man up|Fill-in|Rising:/.test(w)) return false;   /* 12/1: a cold stretch no longer rules a floor leg out (home.py is_floor) */ if((l.fh || []).some(function(f){ return f[0] === 'bad'; })) return false; return true; }
  function shown(k){ var g = GROUPS[k]; if(pick[k] != null) return g[pick[k]];
    if(st.floor){ var fp = g.filter(isFloor); if(!fp.length) return null; var hb = fp[0]; fp.forEach(function(x){ if(x.p > hb.p) hb = x; }); return hb; }
    if(g[0] && g[0].nm){ var bm = g[0]; g.forEach(function(x){ if(Math.abs(x.bk - 0.533) < Math.abs(bm.bk - 0.533)) bm = x; }); return bm; }   // 12/5: no model read - FanDuel's main line (about -114)
    var pool = st.clean ? g.filter(function(x){ return !x.w; }) : g; if(!pool.length) pool = g; var best = pool[0]; pool.forEach(function(x){ if(x.e > best.e) best = x; }); return best; }
  function fader(l, cls){
    var g = ladderOf(l); if(!g || g.length < 2 || isTD(l)) return '';
    var i = g.indexOf(l);
    return '<span class="lad ' + (cls||'') + '" data-k="' + esc(l.pl + '|' + l.m) + '" data-i="' + i + '"><button type="button" data-d="-1" ' + (i<=0?'disabled':'') + ' aria-label="easier line">‹</button><b>' + Math.round(l.ln) + '+</b><button type="button" data-d="1" ' + (i>=g.length-1?'disabled':'') + ' aria-label="longer line">›</button><span class="dots" aria-hidden="true">' + g.map(function(_,j){ return '<i class="' + (j===i?'on':'') + '"></i>'; }).join('') + '</span></span>';
  }
  function fade(k, d, fromSlip){
    var g = GROUPS[k]; if(!g) return;
    var cur = shown(k); if(!cur) return; var i = Math.max(0, Math.min(g.length-1, g.indexOf(cur) + d)); if(g[i] === cur) return;
    pick[k] = i;
    var inSlip = g.filter(function(x){ return sel[x.i]; });
    if(inSlip.length || fromSlip){ inSlip.forEach(function(x){ delete sel[x.i]; }); sel[g[i].i] = true; }
    renderList(); renderSlip();
  }
  var st = { game: 'all', market: 'all', pos: 'all', odds: 'all', clean: false, best: true, floor: false, soft: false, green: false, tier: /[?&]best=1/.test(location.search), snaps: 0, q: '', sort: 'edge', limit: 80, view: 'games' };
  // projected snap share chip (projsnaps.py via build_boards.py): sn is a fraction or null (no 2026 snaps / game line), sn3 the last three played games newest first
  function snChip(l){ if(l.sn == null) return ''; var l3 = (l.sn3 || []).map(function(x){ return Math.round(x*100); }).join(' · ');
    return '<span class="snchip" title="Projected offensive snap share for this game; last three games newest first' + (l.snw ? '; ' + esc(l.snw) : '') + '">Snaps ~' + Math.round(l.sn*100) + '%' + (l3 ? '<small class="sn3"> (' + l3.replace(/ · /g, '<i>·</i>') + ')</small>' : '') + '</span>'; }
  var openG = {};   // game cards opened on the Games view
  var openPos = {};   // 11/25: position folders opened inside a game card, keyed game|team|position
  var MKF = null, MKTD = 'Anytime TD';   // 11/29: the market row - one market shown in every game (null = off); MKTD = which TD market
  var openL = {};   // 11/18: game cards whose price grid is open on a phone (the "Game lines" button; wide screens always show the grid)
  var openAlt = {}; // Alt game lines panel open per game
  function lum(h){ h = h.replace('#',''); var r = parseInt(h.substr(0,2),16)/255, g = parseInt(h.substr(2,2),16)/255, b = parseInt(h.substr(4,2),16)/255; return 0.2126*r + 0.7152*g + 0.0722*b; }
  /* owner 11/27: a game header reads away on the left, home on the right; a neutral site keeps the data's own order */
  function sides(g){ var A = {t: g.a, c: g.ca, n: g.na, p: g.pa}, B = {t: g.b, c: g.cb, n: g.nb, p: g.pb}; return (g.home && g.away && !g.nt && g.home === g.a) ? {l: B, r: A} : {l: A, r: B}; }
  /* owner 11/27 ("Figure out where else we need to put the logos"): a small team logo in front of a player's name */
  function hmI(t){ return t && /^[A-Z]{2,3}$/.test(t) ? '<i class="hm" data-hm="' + t + '" role="img" aria-label="' + t + '"></i>' : ''; }
  var HMT = '__HM_TEAMS__'.split(' ');   /* the 32 team codes that have a logo (helmets.TEAMS) */
  /* 11/27 night (owner: "Hit chart on every leg"): a leg's last five games as five bars against its line, oldest first - the same log
     (D.gl) and the same hit rule as histBlock() below, so the strip and the leg's own history always agree. home.leg_h5() draws the
     same picture on the Today and Model's Best cards. */
  function h5(l){
    if(isGL(l) || l.m === 'First TD' || !l.sk) return '';
    var gs = (D.gl[l.pl] || []).filter(function(g){ return g[l.sk] != null; }).slice(0, 5).reverse(); if(gs.length < 2) return '';
    var td = isTD(l), need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : td ? 1 : +l.ln, line = l.u ? +l.ln : need;
    var won = function(v){ return l.u ? v < l.ln : v >= need; };
    var vals = gs.map(function(g){ return +g[l.sk] || 0; }), top = Math.max(Math.max.apply(null, vals), line) * 1.12 || 1, hits = vals.filter(won).length;
    var lab = l.u ? 'under ' + l.ln : td ? (need > 1 ? need + '+ TDs' : 'a TD') : Math.round(l.ln) + '+', verb = l.u ? 'stayed' : td ? 'scored' : 'cleared';
    /* 11/28 (said to the owner 11/27 as not done yet): each bar carries that game's opponent logo and a game against THIS week's opponent
       is ringed, as on the leg cards (home.leg_h5). No logo row when any of the five opponents is not one of the 32 codes. */
    var al = function(t){ return ({LAR: 'LA', WSH: 'WAS'})[t] || t || ''; }, opp = al(l.opp), ops = gs.map(function(g){ return al(g.opp); }), logos = ops.every(function(o){ return HMT.indexOf(o) >= 0; });
    return '<div class="h5' + (logos ? ' op' : '') + '" role="img" aria-label="' + esc(l.pl + ', last ' + vals.length + ' games, oldest first: ' + vals.map(function(v, i){ return Math.round(v) + (ops[i] ? ' vs ' + ops[i] : ''); }).join(', ') + '. ' + verb.charAt(0).toUpperCase() + verb.slice(1) + ' ' + lab + ' in ' + hits + ' of ' + vals.length + '.') + '"><div class="plot"><ol>' +
      vals.map(function(v, i){ return '<li class="' + (won(v) ? 'ov' : 'un') + (logos && ops[i] === opp ? ' same' : '') + '" title="Week ' + gs[i].w + (ops[i] ? ' vs ' + esc(ops[i]) : '') + ': ' + Math.round(v) + '"><span class="v">' + Math.round(v) + '</span><span class="b" style="height:' + Math.max(7, v / top * 100).toFixed(0) + '%"></span>' + (logos ? hmI(ops[i]) : '') + '</li>'; }).join('') +
      '</ol><i class="ln" style="bottom:calc(var(--lg, 0px) + var(--bh) * ' + (line / top).toFixed(4) + ')"></i></div><p><b>' + hits + ' of ' + vals.length + '</b>' + verb + ' ' + esc(lab) + '</p></div>';
  }
  function badge(t, col){ var p = col[0], s2 = col[1]; return '<span class="badge" data-hm="' + t + '" style="--p:' + p + ';--s:' + s2 + ';--ink:' + (lum(p) > 0.45 ? '#101820' : '#ffffff') + '">' + t + '</span>'; }
  var $ = function(s, r){ return (r||document).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r||document).querySelectorAll(s)); };
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  // other books: DraftKings / Hard Rock price for the same rung, best price marked (FanDuel stays the reference everywhere else)
  function bookStrip(l){ if (!l.bks) return ''; var rows = [['FD', l.o]]; if (l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if (l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]); if (rows.length < 2) return '';
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; }); return '<small class="bks">' + rows.slice(1).map(function(r){ return '<span class="' + (r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' ' + am(r[1]) + '</span>'; }).join(' ') + (best[0] !== 'FD' ? ' <em>best ' + best[0] + '</em>' : '') + '</small>'; }
  // phone layout (owner 10/28): one line of prices - FD first, then DK / HR where they post the leg
  function booksLine(l){ var rows = [[l.src === 'cons' ? 'Mkt' : 'FD', l.o]]; if (l.bks && l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if (l.bks && l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]);
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; }); return rows.map(function(r){ return '<span class="' + (rows.length > 1 && r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' ' + am(r[1]) + '</span>'; }).join(' '); }
  /*SLIPLINK<*/
  function dkUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'dk'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+'); /* DraftKings joins betslip outcomes with '+' (each '#' as %23); a comma loaded only the first leg */ }
  // Hard Rock: the format of a real shared Hard Rock parlay (share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/<id>,<id>,...),
  // ids = the outcome ids The Odds API returns for hardrockbet (the same ids its per-leg links use)
  function hrUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'hr'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]; /* owner-tested 10/21: the share link only carries one selection into the app; the hardrock:// scheme carries the whole parlay (needs the app installed) */ }
  /*>SLIPLINK*/
  function bookParlay(ls, k){ var d = 1, n = 0; ls.forEach(function(l){ var x = k === 'fd' ? {o: l.o} : bookPick(l, k); if (x && x.o != null){ d *= dec(x.o); n++; } }); return n === ls.length ? d : null; }
  function bookSubbed(ls, k){ return ls.some(function(l){ var x = bookPick(l, k); return x && x.sub; }); }
  /*SLIPMATH<*/   /* from here to the closing mark: the slip's price and chance, and nothing that touches the page. slipdrawer.slipmath_js() lifts
     this text as it stands for the home pages' betslip bar (11/28), so the bar and this slip can never disagree. Keep it free of $(),
     of the page's own state, and of anything declared outside the marks other than D. */
  function dec(o){ return o > 0 ? 1 + o/100 : 1 + 100/(-o); }
  function toAm(p){ if(p <= 0 || p >= 1) return '—'; return p < 0.5 ? '+' + Math.round((1/p - 1) * 100) : '-' + Math.round(p/(1-p) * 100); }
  function decToAm(d){ return d >= 2 ? '+' + Math.round((d-1)*100) : '-' + Math.round(100/(d-1)); }
  function pc(p){ return Math.round(p*100) + '%'; }
  function lms(l){ return String(l.ms || '').toLowerCase().replace(/\btds\b/, 'TDs').replace(/\bints\b/, 'INTs'); }   // "pass TDs", "INTs": the short names read lower-cased inside a sentence
  function legText(l){ if(isGL(l)) return l.pl + (l.m === 'Moneyline' ? '' : '') ; return l.pl + ' ' + (l.m === 'First TD' ? 'first TD' : isTD(l) ? 'anytime TD' : lms(l) + ' ' + lnTxt(l)); }
  // ---- normal helpers + Gaussian copula Monte Carlo (same math as the boards' slips) ----
  function nppf(p){ var a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00],b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01],c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00],d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00],q,r;
    if(p<0.02425){q=Math.sqrt(-2*Math.log(p));return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    if(p>1-0.02425){q=Math.sqrt(-2*Math.log(1-p));return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    q=p-0.5;r=q*q;return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1); }
  function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function isTD(l){ return l.m === 'Anytime TD' || l.m === 'First TD' || l.m === '2+ TD' || l.m === '3+ TD'; }
  // FanDuel will not pay for a leg another leg already guarantees: a player's Anytime TD is implied by his First TD, so it is left out of the book price
  function bookLegs(ls){ var f = ls.filter(function(l){ return l.m === 'First TD'; }); return f.length ? ls.filter(function(l){ return !(l.m === 'Anytime TD' && f.some(function(x){ return x.pl === l.pl; })); }) : ls; }
  function isGL(l){ return !!l.gl; }
  function glPoint(l){ return l.m === 'Spread' ? ' ' + (l.ln > 0 ? '+' : '') + l.ln : (l.m === 'Total' ? ' ' + l.ln : ''); }
  // Game lines in the same game are thresholds on the same two numbers (margin, total): ML and spread on one side move together (+1), opposite sides (-1);
  // over/under likewise; margin vs total ~0. Game lines vs player legs: glcorr.json (stat vs own-team margin / game total, nflverse 2023-25).
  function glCorr(l1, l2){
    if(l1.gl.k !== l2.gl.k) return 0;
    return l1.gl.side === l2.gl.side ? 0.999 : -0.999;
  }
  // game line vs player leg (same game): stat-vs-margin / stat-vs-total correlations by position (nflverse 2023-25), signed by side
  function glProp(gl, pl){ var r = (D.glcorr || {})[pl.c]; if(!r) return 0; if(gl.gl.k === 'M') return gl.gl.side === pl.tm ? r.margin : -r.margin; return gl.gl.side === 'OVER' ? r.total : -r.total; }
  function corr(l1, l2){ var sgn = (l1.u ? -1 : 1) * (l2.u ? -1 : 1); return sgn * corr0(l1, l2); }   // unders: the opposite tail of the same stat
  function corr0(l1, l2){ if(l1.g !== l2.g) return 0; if(l1.gl && l2.gl) return glCorr(l1, l2); if(l1.gl) return glProp(l1, l2); if(l2.gl) return glProp(l2, l1); if(!l1.c || !l2.c) return 0; var rel = l1.pl === l2.pl ? 'SP' : (l1.tm === l2.tm ? 'TM' : 'OPP'); var k = [l1.c, l2.c].sort(); return D.corr[rel + '|' + k[0] + '|' + k[1]] || 0; }
  function chol(C){ var n = C.length, L = []; for(var i=0;i<n;i++){ L.push(new Array(n).fill(0)); for(var j=0;j<=i;j++){ var s=0; for(var k=0;k<j;k++) s += L[i][k]*L[j][k]; L[i][j] = (i===j) ? Math.sqrt(Math.max(C[i][i]-s, 1e-9)) : (C[i][j]-s)/L[j][j]; } } return L; }
  var JMEMO = {}, JMEMO_N = 0;
  function joint(ls){
    // 12/5 (after the 13-leg slider freeze): legs from different games are not correlated (corr0 is 0 across games), so the slip's chance
    // is the product of each game's own chance. The draws used to run over every leg at once - 20,000 draws x n x n - which took about
    // 0.4 s a tap on an 18-leg slip on a desktop (seconds on a phone). Each game now draws over its own legs only; same result, a fraction
    // of the work, and a single-leg game is its own chance.
    // A slip's card asks for many joints at once (the price, the fair chance, four endings for every game, the weakest-leg swap), and most
    // of them share all but one game, so each game's own chance is kept by its legs and their chances (JMEMO, emptied past 400 entries).
    var byG = {}, gOrd = [];
    ls.forEach(function(l){ var k = String(l.g); if(!byG[k]){ byG[k] = []; gOrd.push(k); } byG[k].push(l); });
    var pAll = 1;
    for(var q = 0; q < gOrd.length && pAll > 0; q++){
      var b = byG[gOrd[q]];
      if(b.length === 1 && b[0].m !== 'First TD'){ pAll *= b[0].p; continue; }
      var mk = b.map(function(l){ return (l.i != null ? l.i : l.pl + '|' + l.m + '|' + l.ln) + ':' + l.p + ':' + (l.u ? 1 : 0) + ':' + (l._sc ? 1 : 0); }).join(',');
      var hit = JMEMO[mk];
      if(hit == null){ if(JMEMO_N++ > 400){ JMEMO = {}; JMEMO_N = 0; } hit = JMEMO[mk] = joint1(b); }
      pAll *= hit;
    }
    return pAll;
  }
  function joint1(ls){
    // first-TD rules: two First TD legs in the same game cannot both hit; a player's First TD implies his Anytime TD (drop the implied leg)
    var ftd = ls.filter(function(l){ return l.m === 'First TD'; });
    for(var a = 0; a < ftd.length; a++) for(var b = a + 1; b < ftd.length; b++) if(ftd[a].g === ftd[b].g) return 0;
    if(ftd.length) ls = ls.filter(function(l){ return !(l.m === 'Anytime TD' && ftd.some(function(f){ return f.pl === l.pl; })); });
    var n = ls.length; if(!n) return 0;
    var z = ls.map(function(l){ return nppf(Math.min(0.995, Math.max(0.005, l.p))); });
    var C = []; var anyCorr = false;
    for(var i=0;i<n;i++){ C.push([]); for(var j=0;j<n;j++){ C[i][j] = i===j ? 1 : corr(ls[i], ls[j]) * (ls[i]._sc && ls[j]._sc && ls[i].g === ls[j].g ? 0.5 : 1); /* 11/6 scenario explorer: ending fixed -> about half the same-game pull is gone */ if(i!==j && C[i][j]) anyCorr = true; } }
    if(!anyCorr){ return ls.reduce(function(a,l){ return a*l.p; }, 1); }
    var L = chol(C), R = rng(7), N = 20000, hits = 0, g = new Array(n);
    for(var t=0;t<N;t++){
      for(var i=0;i<n;i++){ var u1 = R() || 1e-9, u2 = R(); g[i] = Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2); }
      var ok = true;
      for(var i=0;i<n && ok;i++){ var x = 0; for(var j=0;j<=i;j++) x += L[i][j]*g[j]; if(x > z[i]) ok = false; }
      if(ok) hits++;
    }
    return hits / N;
  }
  // ---- FanDuel's price for the slip (owner 11/17: the same-game discount) ----
  // One leg per game: the legs multiplied. Two or more legs in one game: FanDuel prices them together, so the estimate is
  // exp(-c (n-1)^p) / (FanDuel's implied chances joined with the same correlations the slip uses); c and p come from FanDuel's own quotes
  // on the same-game slips we posted (D.sgp, research/sgp_discount.py, refit on Tuesdays). Always shown as "≈": the quote is the price.
  // 11/17: the reader can type FanDuel's own price for the exact slip (SGQ, kept for this visit, keyed by the legs and their prices); every
  // number on the slip then uses it and the "≈" goes away. Change a leg and the key changes, so a stale quote can never price a new slip.
  var _spK = null, _spV = null, SGQ = {};
  function slipKey(ls){ return bookLegs(ls).map(function(l){ return l.i + ':' + l.ln + ':' + l.o + (l.u ? 'u' : ''); }).join(','); }
  function slipPrice(ls){
    var bl = bookLegs(ls), key = bl.map(function(l){ return l.i + ':' + l.ln + ':' + l.o + (l.u ? 'u' : ''); }).join(',');
    if(key === _spK) return _spV;
    var by = {}, order = [], mult = 1, d = 1, lg = 0, same = false, c = D.sgp && D.sgp.c != null ? D.sgp.c : 0.00146, pw = (D.sgp && D.sgp.p) || (D.sgp ? 2 : 3);
    bl.forEach(function(l){ if(!by[l.g]){ by[l.g] = []; order.push(l.g); } by[l.g].push(l); mult *= dec(l.o); });
    order.forEach(function(g){ var v = by[g]; if(v.length < 2){ d *= dec(v[0].o); return; }
      var pb = joint(v.map(function(l){ var x = Object.create(l); x.p = l.bk != null ? l.bk : 1 / dec(l.o); x._sc = 0; return x; }));
      if(!(pb > 0)){ v.forEach(function(l){ d *= dec(l.o); }); return; }
      var dg = (D.sgp && D.sgp.dog) ? v.filter(function(l){ return (l.bk != null ? l.bk : 1 / dec(l.o)) < (D.sgp.dog_under || 0.45); }).length : 0;
      var m80 = D.sgp && D.sgp.spread ? D.sgp.spread[v.length <= 4 ? '2-4' : v.length <= 6 ? '5-6' : '7+'] : 0; if(m80 && m80 >= (D.sgp.show || 0.2)) lg += m80 * m80;
      same = true; d *= Math.max(1.01, Math.exp(-c * Math.pow(v.length - 1, pw) - (dg ? D.sgp.dog * dg : 0)) / pb); });
    var est = same ? d : mult, q = same ? SGQ[key] : null, sd = Math.sqrt(lg), rng = same && sd > 0 ? [Math.max(1.01, est / Math.exp(sd)), est * Math.exp(sd)] : null;
    _spK = key; _spV = q ? {d: dec(q), mult: mult, same: true, quoted: q, est: est, rng: rng} : {d: est, mult: mult, same: same, rng: rng}; return _spV; }
  /*>SLIPMATH*/
  function sgqSet(){ var inp = $('#sgq'), sg = $('#sgqSign'); if(!inp) return; var n = parseInt(String(inp.value).replace(/[^0-9]/g, ''), 10), neg = /^\s*[-\u2212]/.test(inp.value) || !!(sg && sg.getAttribute('data-s') === '-');
    if(!(n >= 100 && n <= 200000)){ inp.classList.add('bad'); inp.focus(); return; }
    var ls0 = slipLegs(), q0 = neg ? -n : n; delete SGQ[slipKey(ls0)]; _spK = null; var est0 = slipPrice(ls0).d;
    SGQ[slipKey(ls0)] = q0; _spK = null; sgqSend(ls0, q0, est0); renderSlip(); }
  /* owner 11/25 ("keep every FanDuel price you type as a data point"): a signed-in reader's typed price goes to the database with the
     slip's legs and FanDuel's leg prices (fd_quote_add, sql/fd_quotes.sql), where the weekly fit of the same-game discount reads it.
     Signed out, or the function not installed: nothing is sent and nothing on the page changes. One send per slip and price. */
  var SGQ_SENT = {};
  function sgqSend(ls, q, est){ try { var A = window.bsAccount, bl = bookLegs(ls), k = slipKey(ls) + '=' + q; if(!A || !A.user || !A.client || SGQ_SENT[k] || bl.length < 2 || bl.length > 12) return;
      var e = est >= 2 ? Math.round((est - 1) * 100) : Math.round(-100 / (est - 1));
      var legs = bl.map(function(l){ var o = {pl: l.pl, m: l.m, ln: l.ln, o: l.o, tm: l.tm, g: l.g, c: l.c || ''}; if(l.gl) o.gl = l.gl; if(l.u) o.u = 1; return o; });
      SGQ_SENT[k] = 1; window.__sgqLast = {week: D.week, fanduel: q, est: e, legs: legs};
      A.client.rpc('fd_quote_add', {p_week: D.week, p_fanduel: q, p_est: isFinite(e) ? e : null, p_src: 'typed', p_legs: legs}).then(function(){}, function(){}); } catch(e){} }
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return; var b = t.closest('#sgqSign');
    if(b){ var neg = b.getAttribute('data-s') !== '-'; b.setAttribute('data-s', neg ? '-' : '+'); b.textContent = neg ? '\u2212' : '+'; b.setAttribute('aria-label', neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus'); return; }
    if(t.closest('#sgqGo')){ sgqSet(); return; }
    if(t.closest('#sgqClr')){ delete SGQ[slipKey(slipLegs())]; _spK = null; renderSlip(); } });
  document.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' && ev.target && ev.target.id === 'sgq'){ ev.preventDefault(); sgqSet(); } });
  function sgWhy(){ return (D.sgp && D.sgp.note) || 'FanDuel prices same-game legs together, so it pays less than the legs multiplied.'; }
  // ---- list ----
  function oddsOk(o){ if(st.odds==='all') return true; if(st.odds==='anchor') return o <= -200; if(st.odds==='mid') return o > -200 && o < 200; return o >= 200; }
  function filtered(){
    var q = st.q.trim().toLowerCase();
    var out = legs.filter(function(l){
      if(st.game !== 'all' && l.g !== st.game) return false;
      if(st.market !== 'all' && (st.market === 'UNDERS' ? !l.u : l.m !== st.market)) return false;
      if(st.tier && !l.tier && !l.sp && !sel[l.i]) return false;
      if(st.pos !== 'all' && l.pos !== st.pos) return false;
      if(!oddsOk(l.o)) return false;
      if(st.clean && l.w) return false;
      if(st.floor && !isFloor(l) && !sel[l.i]) return false;
      if(st.soft && !isSoft(l) && !sel[l.i]) return false;
      if(st.green && !isGreen(l) && !sel[l.i]) return false;
      if(st.snaps && !(l.sn != null && l.sn >= st.snaps) && !sel[l.i]) return false;   // null sn (no 2026 snaps, game lines) hides under any threshold
      if(l.gd.indexOf('CONFIRMED') === 0) return false;
      if(started(l.g) && !sel[l.i]) return false;
      if(q && (l.pl + ' ' + l.tm + ' ' + l.opp + ' ' + l.m).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    if(st.best){ out = out.filter(function(l){ return shown(l.pl + '|' + l.m) === l || sel[l.i]; }); }
    // sort by the ladder's best rung so a row does not jump around when you fade it
    var bestE = {}, bestP = {}; legs.forEach(function(l){ var k = l.pl + '|' + l.m; if(bestE[k] == null || l.e > bestE[k]) bestE[k] = l.e; if(bestP[k] == null || l.p > bestP[k]) bestP[k] = l.p; });
    var ke = function(l){ return l.nm ? -9 : st.best ? bestE[l.pl + '|' + l.m] : l.e; }, kp = function(l){ return l.nm ? -9 : st.best ? bestP[l.pl + '|' + l.m] : l.p; };   // 12/5: price-only legs sort last on edge and on model %
    out.sort(function(a,b){ if(st.sort==='edge') return ke(b) - ke(a) || b.e - a.e; if(st.sort==='model') return kp(b) - kp(a) || b.p - a.p; if(st.sort==='odds') return b.o - a.o; if(st.sort==='kick') return (games[a.g].sort+a.g).localeCompare(games[b.g].sort+b.g) || b.e - a.e; return 0; });
    return out;
  }
  // owner 10/26: 'soft matchup' = the opponent ranks top 12 in allowing this stat to this position both on the season and over the last 3 weeks (#1 allows the most)
  // owner 10/30: "green on both sides of offense and defense, or at least gray on offense and dark green on defense" - an OPT-IN filter.
  // Overs: off <= 10 and def <= 10, or off 11-21 and def <= 5 (rank 1 = produces / allows the most). Unders mirror it (red both sides).
  // Not a default gate: 2019-2026 nflverse shows green-both players go OVER an average-based projection ~8 pts less often than the rest
  // (regression - hot averages meet a matchup bump); Weeks 6-7 graded FanDuel legs lean the other way but not significantly (dev log 10/30).
  function isGreen(l){ var o = l.or && l.or[0], d = l.dr && l.dr[0]; if(o == null || d == null) return false;
    if(l.u) return (o >= 23 && d >= 23) || (o >= 12 && o <= 22 && d >= 28);
    return (o <= 10 && d <= 10) || (o >= 11 && o <= 21 && d <= 5); }
  function isSoft(l){ return !!(l.dr && l.dr[0] != null && l.dr[0] <= 12 && (l.dr[1] == null || l.dr[1] <= 12)); }
  function row(l){
    var ok = l.pl + '|' + l.m, cyc = cycleList(l), ci = 0;
    if(CYC[ok] != null){ var j = cyc.findIndex(function(x){ return x.i === CYC[ok]; }); if(j > 0){ l = cyc[j]; ci = j; } else delete CYC[ok]; }
    var g = games[l.g];
    return '<li class="lg' + (openPl[l.pl + '|' + l.m] ? ' open' : '') + '" data-i="' + l.i + '" data-orig="' + esc(ok) + '"><span class="pz">' + l.pos + '</span>' +
      '<span class="who"><b><a class="pname" href="/player/' + plSlug(l.pl) + '/" title="' + esc(l.pl) + ': lines at every book, hit rates, game log">' + esc(l.pl) + '</a>' + flagMark(l) + (l.gd ? ' <span class="gdo">' + esc(l.gd) + '</span>' : '') + '</b><span>' + l.tm + ' vs ' + l.opp + ' · ' + esc(g.kick) + '</span>' + ((l.dr && l.dr[0] != null) || (l.or && l.or[0] != null) ? '<span class="dprow">' + mupill(l) + '</span>' : '') + tierChip(l) + '</span>' +
      '<span class="mk">' + (cyc.length > 1 ? '<span class="pn cyc" role="button" tabindex="0" data-orig="' + esc(ok) + '" title="Next prop for ' + esc(l.pl) + ' (' + (ci + 1) + ' of ' + cyc.length + ')"><i class="car">›</i><small>' + (ci + 1) + '/' + cyc.length + '</small></span>' : '') + '<span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(l.ms) + l5(l) + '</span>' + (isTD(l) ? '' : isGL(l) ? '<small class="glsrc">' + (l.src === 'fd' ? 'FanDuel' : 'consensus') + '</small>' : (ladderOf(l).length > 1 && st.best ? ' ' + fader(l) : ' ' + lnTxt(l))) + ((l.dr && l.dr[0] != null) || (l.or && l.or[0] != null) ? '<span class="dprow m">' + mupill(l) + '</span>' : '') + '<small class="d">' + (l.src === 'cons' ? 'Mkt ' : 'FD ') + am(l.o) + (l.proj != null && l.m !== 'Anytime TD' ? ' · proj ' + l.proj : '') + '</small>' + bookStrip(l) + '<small class="bkl m">' + booksLine(l) + '</small>' + (l.nm ? '<small class="mp">No model read · book ' + pc(l.bk) + '</small></span>' : '<small class="mp">Model ' + pc(l.p) + ' · book ' + pc(l.bk) + (l.proj != null && l.m !== 'Anytime TD' ? ' · proj ' + l.proj : '') + ' · <b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + ' edge</b></small></span>') +
      '<span class="nums bk"><b>' + (l.nm ? '—' : pc(l.p)) + '</b><small>book ' + pc(l.bk) + '</small>' + trk(l) + scChip(l) + omChip(l) + sdChip(l) + '<span class="bar"><i style="width:' + Math.round((l.nm ? 0 : l.p)*100) + '%"></i><em style="left:' + Math.round(l.bk*100) + '%"></em></span></span>' +
      (l.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + '</b><small class="edgel" title="What is edge?">edge</small></span>') +
      (started(l.g) && !sel[l.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[l.i] ? 'in' : '') + '">' + (sel[l.i] ? 'In slip' : '+ Add') + '</button>') + whyBlock(l) + histBlock(l) + altsBlock(l) + '</li>';
  }
  var openPl = {};   // player names whose "other markets" strip is open
  var openHist = {}; // player|market keys whose last-games panel is open
  function rankColor(r){ var t = (r-1)/31, h, l; if(t < 0.5){ h = 140 - 95*(t/0.5); l = 0.30 + 0.08*(t/0.5); } else { h = 45 - 45*((t-0.5)/0.5); l = 0.38 - 0.10*((t-0.5)/0.5); } return 'hsl(' + Math.round(h) + ' 62% ' + Math.round(l*100) + '%)'; }
  // owner 10/29: "when I say matchup, show the literal matchup - offense ranking vs defensive ranking". One pill, two halves:
  // left = his team's offense rank in this stat (1 = produces the most), right = the opponent's defense rank (1 = allows the most). Green = good for the over on both sides.
  function mupill(l, lab){
    var o = l.or && l.or[0] != null ? l.or[0] : null, d = l.dr && l.dr[0] != null ? l.dr[0] : null; if(o == null && d == null) return '';
    var t = (o != null ? esc(l.tm) + ' offense #' + o + (l.or[1] ? ' (last 3 weeks #' + l.or[1] + ')' : '') + ' in this stat, 1 = produces the most' : '') + (o != null && d != null ? ' | ' : '') +
            (d != null ? esc(l.opp) + ' defense #' + d + (l.dr[1] ? ' (last 3 weeks #' + l.dr[1] + ')' : '') + ', 1 = allows the most' : '');
    return '<span class="mup" title="' + t + '">' + (lab ? '<em>' + lab + '</em>' : '') + (o != null ? '<i style="background:' + rankColor(o) + '">' + esc(l.tm) + ' #' + o + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(l.tm) + '</i>') + '<b>vs</b>' + (d != null ? '<i style="background:' + rankColor(d) + '">' + esc(l.opp) + ' #' + d + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(l.opp) + '</i>') + '</span>';
  }
  // advanced: every stat for his position, offense rank and defense rank side by side (season and last 3)
  var POSCOLS = {QB: ['QB Pass Yds', 'QB Pass TD', 'QB Rush Yds', 'QB Rush TD'], RB: ['RB Rush Yds', 'RB Rush TD', 'RB Rec Yds', 'RB Receptions', 'RB Rec TD'],
                 WR: ['WR Rec Yds', 'WR Receptions', 'WR Rec TD'], TE: ['TE Rec Yds', 'TE Receptions', 'TE Rec TD']};
  function rkCell(r){ return r == null ? '<td>—</td>' : '<td><span class="rkc" style="background:' + rankColor(r) + '">' + r + '</span></td>'; }
  function mbsTable(l){
    var R = D.rk || {}, cs = POSCOLS[l.pos]; if(!cs || !R.cols || !R.cols.length) return '';
    var oi = function(c){ return R.cols.indexOf(c); }, di = function(c){ return (R.dcols || []).indexOf(c); };
    var get = function(tab, t, i){ var a = tab && tab[t]; return a && i >= 0 && a[i] != null ? a[i] : null; };
    var rows = cs.map(function(c){ var lab = c.replace(/^(QB|RB|WR|TE) /, '').toLowerCase();
      return '<tr' + (c === l.rc ? ' class="cur"' : '') + '><th>' + esc(lab) + '</th>' + rkCell(get(R.off, l.tm, oi(c))) + rkCell(get(R.off3, l.tm, oi(c))) + rkCell(get(R.def, l.opp, di(c))) + rkCell(get(R.def3, l.opp, di(c))) + '</tr>'; }).join('');
    return '<b class="t" style="margin-top:8px">Matchup by stat · ' + esc(l.tm) + ' ' + l.pos + 's on offense vs ' + esc(l.opp) + ' defense vs ' + l.pos + 's</b>' +
      '<table class="mbs"><thead><tr><th></th><th>' + esc(l.tm) + ' off</th><th>L3</th><th>' + esc(l.opp) + ' def</th><th>L3</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<span class="sum">Offense: #1 = the ' + esc(l.tm) + ' ' + l.pos + ' group produces the most of this per game. Defense: #1 = ' + esc(l.opp) + ' allows the most of it to ' + l.pos + 's. Green on both sides is the over-friendly spot. L3 = last 3 weeks.</span>';
  }
  function opill(l){   // owner 10/29: the player's own offense rank in the same stat (1 = produces the most), always beside the defense pill
    if(!l.or || l.or[0] == null) return '';
    var r = l.or[0], r3 = l.or[1];
    return '<span class="dpill opill" style="background:' + rankColor(r) + '" title="' + esc(l.tm) + ' offense rank in this stat for ' + esc(l.pos) + 's: #1 produces the most, #32 the least (season' + (r3 ? ', last 3 weeks' : '') + ')">' + esc(l.tm) + ' off #' + r + (r3 ? '<small>L3 #' + r3 + '</small>' : '') + '</span>';
  }
  function dpill(l){
    if(!l.dr || l.dr[0] == null) return '';
    var r = l.dr[0], r3 = l.dr[1];
    return '<span class="dpill" style="background:' + rankColor(r) + '" title="' + esc(l.opp) + ' defense rank vs this stat: #1 allows the most, #32 the least (season' + (r3 ? ', last 3 weeks' : '') + ')">vs ' + esc(l.opp) + ' #' + r + (r3 ? '<small>L3 #' + r3 + '</small>' : '') + '</span>';
  }
  function l5(l){
    var gs = (D.gl[l.pl] || []).slice(0, 5); if(!gs.length) return '';
    var need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : isTD(l) ? 1 : l.ln;
    var won = function(v){ return l.u ? v < l.ln : v >= need; };   // unders: stayed under the line
    var dots = gs.map(function(g){ var v = g[l.sk]; return '<i class="' + (v == null ? '' : (won(v) ? 'ok' : 'no')) + '"></i>'; }).join('');
    var hit = gs.filter(function(g){ return g[l.sk] != null && won(g[l.sk]); }).length;
    if(l.m === 'First TD') return '';   // no real first-TD history per game in the feed; the anytime TD row already shows his TD games
    return '<span class="l5" title="last ' + gs.length + ' games vs this line, newest first"> ' + dots + '<small>' + hit + '/' + gs.length + '</small></span>';
  }
  // alpha plan step 6 (owner 11/16): a leg's details lead with a picture - his last games (up to ten, oldest to newest) against THIS
  // leg's line. Same drawing as the player page (build_players.last10_block): colour plus a tick or a dash, the value over each bar.
  function l10(l, gs, need, won){
    var a = gs.filter(function(g){ return g[l.sk] != null; }).slice(0, 10).reverse(); if(a.length < 2 || l.m === 'First TD') return '';
    var td = isTD(l), vals = a.map(function(g){ return +g[l.sk] || 0; }), line = l.u ? +l.ln : +need, top = Math.max(Math.max.apply(null, vals), line) * 1.12 || 1;
    var hits = vals.filter(won).length, lab = l.u ? 'under ' + l.ln : td ? (need > 1 ? need + '+ TDs' : 'a TD') : Math.round(l.ln) + '+';
    return '<div class="l10b" role="img" aria-label="' + esc(l.pl + ' ' + l.ms + ', last ' + vals.length + ' games, oldest first: ' + vals.map(function(v){ return td ? v : Math.round(v); }).join(', ') + '. ' + (l.u ? 'Stayed ' : td ? 'Scored ' : 'Cleared ') + lab + ' in ' + hits + ' of ' + vals.length + '.') + '"><ol>' +
      a.map(function(g, i){ var v = vals[i], ok = won(v); return '<li class="' + (ok ? 'ov' : 'un') + '" title="Week ' + g.w + (g.opp ? ' vs ' + esc(g.opp) : '') + ': ' + (td ? v : Math.round(v)) + '"><span class="v">' + (td ? v : Math.round(v)) + '</span><span class="b" style="height:' + Math.max(2, v / top * 100).toFixed(1) + '%"></span><span class="k">' + (ok ? '\u2713' : '\u2013') + '</span><span class="o">' + esc(g.opp || '') + '</span></li>'; }).join('') +
      '</ol><span class="ln" style="bottom:calc(30px + (100% - 46px) * ' + (line / top).toFixed(4) + ')"><i>' + esc(lab) + '</i></span></div>';
  }
  function histBlock(l){
    var k = l.pl + '|' + l.m; if(!openHist[k] || isGL(l)) return '';
    var gs = D.gl[l.pl] || []; var need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : isTD(l) ? 1 : l.ln;
    var vals = gs.map(function(g){ return g[l.sk]; });
    var shownG = gs.slice(0, 5);
    var wonH = function(v){ return v != null && (l.u ? v < l.ln : v >= need); };   // unders: stayed under the line
    var items = shownG.map(function(g){ var v = g[l.sk]; var ok = wonH(v); return '<span class="gm"><i class="' + (ok ? 'ok' : '') + '"></i>Wk ' + g.w + ' <small>' + esc(g.opp || '') + '</small> <b>' + (v == null ? '—' : (isTD(l) ? (v >= 1 ? 'TD' : 'no TD') : Math.round(v))) + '</b></span>'; }).join('');
    var l3 = gs.slice(0, 3).filter(function(g){ return g[l.sk] != null; }), l3hit = l3.filter(function(g){ return wonH(g[l.sk]); }).length;
    var all = gs.filter(function(g){ return g[l.sk] != null; }), allhit = all.filter(function(g){ return wonH(g[l.sk]); }).length;
    var lowms = lms(l);
    var line = l.u ? 'under ' + l.ln + ' ' + lowms : l.m === '2+ TD' || l.m === '3+ TD' ? 'scored ' + need + '+ TDs' : isTD(l) ? 'scored a TD' : Math.round(l.ln) + '+ ' + lowms;
    var chart = l10(l, gs, need, wonH);   // the picture replaces the five-game text row when there are two or more games to draw
    var body = gs.length ? (chart || items) + '<span class="sum"><b>' + l3hit + '</b> of his last ' + l3.length + (l.u ? ' stayed ' : isTD(l) ? ' ' : ' cleared ') + esc(line) + ' · <b>' + allhit + ' of ' + all.length + '</b> ' + (l.n != null && l.n > all.length ? 'of his last ' + all.length : 'this season') + (l.avg != null && l.m !== 'Anytime TD' ? ' · season avg ' + l.avg : '') + (l.proj != null && l.m !== 'Anytime TD' ? ' · model proj ' + l.proj : '') + '</span>' : '<span class="sum">No game log yet this season for ' + esc(l.pl) + '.</span>';
    var dgs = ((D.def[l.opp] || {})[l.pos] || {})[l.sk] || []; var lgavg = (D.lg[l.pos] || {})[l.sk];
    var posLabel = l.pos + 's', unit = isTD(l) ? 'TDs' : lowms;
    var cleared = function(g){ var c = (g.pl || []).some(function(x){ return x[1] >= need; }) || (g.topv != null && g.topv >= need); return l.u ? !c : c; };   // unders: nobody cleared the line
    var dItems = dgs.slice(0, 5).map(function(g){ var ok = cleared(g); var who = (g.pl || []).filter(function(x){ return x[1] >= need; });
      var detail = l.sk === 'td' ? '' : (who.length ? ' <small>(' + who.map(function(x){ return esc(x[0]) + ' ' + Math.round(x[1]); }).join(', ') + ')</small>' : (g.top ? ' <small>(best ' + esc(g.top.split(' ').slice(-1)[0]) + ' ' + Math.round(g.topv) + ')</small>' : ''));
      return '<span class="gm"><i class="' + (ok ? 'ok' : 'no') + '"></i>Wk ' + g.w + ' <small>vs ' + esc(g.vs) + '</small> <b>' + (l.sk === 'td' ? g.tot : Math.round(g.tot)) + '</b>' + detail + '</span>'; }).join('');
    var nHit = dgs.filter(cleared).length, n3 = dgs.slice(0, 3).filter(cleared).length, n3tot = Math.min(3, dgs.length);
    var dAvg = dgs.length ? dgs.reduce(function(a,g){ return a + g.tot; }, 0) / dgs.length : null;
    var lineTxt = l.u ? 'stayed under ' + l.ln + ' ' + esc(unit) : l.sk === 'td' ? (need > 1 ? 'scored ' + need + '+ TDs' : 'scored') : 'cleared ' + Math.round(l.ln) + '+ ' + esc(unit);
    var defBody = dgs.length ? dItems + '<span class="sum">A ' + l.pos + ' has ' + lineTxt + ' against ' + esc(l.opp) + ' in <b>' + nHit + ' of ' + dgs.length + '</b> games this season (<b>' + n3 + ' of ' + n3tot + '</b> of the last ' + n3tot + '). Green = someone at the position hit this line that week; names in parentheses are who did it. ' + esc(l.opp) + ' allows ' + (l.sk === 'td' || l.sk === 'ptd' || l.sk === 'int' ? dAvg.toFixed(1) : Math.round(dAvg)) + ' ' + esc(unit) + ' per game to ' + posLabel + '.</span>' : '<span class="sum">No defensive game log for ' + esc(l.opp) + ' yet.</span>';
    return '<div class="hist"><b class="t">Recent games · ' + esc(l.ms) + ' ' + (isTD(l) ? '' : lnTxt(l)) + '</b>' + body + (snChip(l) ? '<div class="snrow">' + snChip(l) + '</div>' : '') +
      '<b class="t" style="margin-top:8px">' + esc(l.opp) + ' defense vs ' + posLabel + ' · ' + esc(unit) + ' allowed (total, who cleared ' + (l.sk === 'td' ? 'a TD' : lnTxt(l)) + ')' + (l.dr && l.dr[0] != null ? ' ' + dpill(l) : '') + '</b>' + defBody + mbsTable(l) + '</div>';
  }
  // the player's other markets (one rung each, fixed market order) - the "scroll through props" arrow and the old dropdown both use it
  function otherMarkets(l){
    var seen = {}; seen[l.m] = true; var rows = [];
    if(isGL(l)){ rows = legs.filter(function(x){ return isGL(x) && !x.alt && x.g === l.g && x.i !== l.i; }); rows.sort(function(a,b){ return b.e - a.e; }); return rows; }
    Object.keys(GROUPS).forEach(function(k){ var g = GROUPS[k]; if(g[0].pl !== l.pl || seen[g[0].m]) return; seen[g[0].m] = true;
      if(g[0].gd.indexOf('CONFIRMED') === 0) return;
      var x = shown(k); if(!x) return; if(st.clean && x.w && !sel[x.i]){ var c = g.filter(function(y){ return !y.w; }); if(c.length){ var b = c[0]; c.forEach(function(y){ if(y.e > b.e) b = y; }); x = b; } }
      rows.push(x); });
    var MO = l.pos === 'QB' ? ['Anytime TD', 'Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'First TD']
           : l.pos === 'RB' ? ['Anytime TD', 'Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards', 'First TD']
           : ['Anytime TD', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Passing Yards', 'First TD'];
    rows.sort(function(a,b){ var ia = MO.indexOf(a.m), ib = MO.indexOf(b.m); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
    return rows;
  }
  // owner 10/28: the arrow scrolls through the player's props in place - the row swaps to his next market (dots, matchup rank,
  // prices, model %, edge all follow). CYC[origin key] = index of the leg currently shown in that row.
  var CYC = {};
  function cycleList(o){ return [o].concat(otherMarkets(o)); }
  function altsBlock(l){
    if(!openPl[l.pl + '|' + l.m]) return '';
    var seen = {}; seen[l.m] = true; var rows = [];
    if(isGL(l)){ rows = legs.filter(function(x){ return isGL(x) && !x.alt && x.g === l.g && x.i !== l.i; }); rows.sort(function(a,b){ return b.e - a.e; });
      return '<div class="alts">' + rows.map(function(x){ return '<div class="ar" data-i="' + x.i + '"><span class="mk">' + esc(x.ms) + ' ' + esc(x.pl) + '<small>' + (x.src === 'cons' ? 'Mkt ' : 'FD ') + am(x.o) + (x.nm ? ' · no model read' : ' · model ' + pc(x.p)) + ' · book ' + pc(x.bk) + '</small></span>' + (x.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (x.e >= 0 ? 'up' : 'dn') + '">' + (x.e >= 0 ? '+' : '') + (x.e*100).toFixed(1) + '</b><small class="edgel">edge</small></span>') + (started(x.g) && !sel[x.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[x.i] ? 'in' : '') + '">' + (sel[x.i] ? 'In slip' : '+ Add') + '</button>') + '</div>'; }).join('') + '</div>'; }
    Object.keys(GROUPS).forEach(function(k){ var g = GROUPS[k]; if(g[0].pl !== l.pl || seen[g[0].m]) return; seen[g[0].m] = true;
      if(g[0].gd.indexOf('CONFIRMED') === 0) return;
      var x = shown(k); if(!x) return; if(st.clean && x.w && !sel[x.i]){ var c = g.filter(function(y){ return !y.w; }); if(c.length){ var b = c[0]; c.forEach(function(y){ if(y.e > b.e) b = y; }); x = b; } }
      rows.push(x); });
    // fixed market order per position (not by edge): the headline leg is Anytime TD; then QB pass yds, rush yds; RB rush yds, rec yds,
    // receptions, longest rec; WR/TE rec yds, receptions, longest rec; First TD last
    var MO = l.pos === 'QB' ? ['Anytime TD', 'Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'First TD']
           : l.pos === 'RB' ? ['Anytime TD', 'Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards', 'First TD']
           : ['Anytime TD', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Passing Yards', 'First TD'];
    rows.sort(function(a,b){ var ia = MO.indexOf(a.m), ib = MO.indexOf(b.m); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
    var snrow = snChip(l) ? '<div class="snrow">' + snChip(l) + '</div>' : '';
    if(!rows.length) return '<div class="alts">' + snrow + '<div class="none">No other FanDuel markets for ' + esc(l.pl) + ' this week.</div></div>';
    return '<div class="alts">' + snrow + rows.map(function(x){
      return '<div class="ar" data-i="' + x.i + '"><span class="mk"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(x.ms) + l5(x) + '</span>' + (isTD(x) ? '' : isGL(x) ? ' ' + esc(x.pl) : (ladderOf(x).length > 1 ? ' ' + fader(x) : ' ' + lnTxt(x))) + '<small>' + (x.src === 'cons' ? 'Mkt ' : 'FD ') + am(x.o) + (x.proj != null && x.m !== 'Anytime TD' ? ' · proj ' + x.proj : '') + (x.nm ? ' · no model read' : ' · model ' + pc(x.p) + trk(x)) + ' · book ' + pc(x.bk) + '</small>' + dpill(x) + flagMark(x) + '</span>' +
        (x.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (x.e >= 0 ? 'up' : 'dn') + '">' + (x.e >= 0 ? '+' : '') + (x.e*100).toFixed(1) + '</b><small class="edgel" title="What is edge?">edge</small></span>') +
        (started(x.g) && !sel[x.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[x.i] ? 'in' : '') + '">' + (sel[x.i] ? 'In slip' : '+ Add') + '</button>') + whyBlock(x) + histBlock(x) + '</div>';
    }).join('') + '</div>';
  }
  function zoneTag(l){ if(!l.z || l.z[0] === 'n') return ''; var g = l.z[0] === 'g'; return '<span class="zn ' + (g ? 'g' : 'r') + '" title="' + (g ? 'Proven zone' : 'Losing zone') + ': model edges in this market at this price have returned ' + (l.z[1] >= 0 ? '+' : '') + Math.round(l.z[1] * 100) + '% (shrunk) over ' + l.z[2] + ' graded legs">' + (g ? '✓ proven zone' : '✗ losing zone') + '</span>'; }
  function trk(l){ return (l.br ? '<span class="zn b" title="Best rung on this ladder: the highest expected return per unit at the model\'s shown chance">★ best rung +' + Math.round(l.br * 100) + '% EV</span>' : '') + zoneTag(l) + trk0(l); }
  function trk0(l){ var m = String(l.m || '').replace(/^Under /, ''); if(/^Under /.test(l.m || '')) return ''; var r = ((D.rec || {})[m] || {})[String(Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)))];
    return r && r[1] >= 40 ? '<span class="trk" title="Graded Weeks 6+: legs in this market the site showed at ' + Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)) + '-' + (Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)) + 10) + '% hit ' + Math.round(r[0] / r[1] * 100) + '% (' + r[1] + ' legs)">hit ' + Math.round(r[0] / r[1] * 100) + '% of ' + r[1] + '</span>' : ''; }
  function flagMark(l){
    var fl = l.fl || [];
    if(l.w) return ' <span class="wf" role="button" tabindex="0" aria-label="flags on this leg" title="Risk flags - tap to read">!</span>';
    if(fl.some(function(f){ return f[0] === 'good'; })) return ' <span class="wf ok" role="button" tabindex="0" aria-label="flags on this leg" title="Good flags - tap to read">✓</span>';
    if(fl.length) return ' <span class="wf nt" role="button" tabindex="0" aria-label="flags on this leg" title="Notes - tap to read">i</span>';
    return '';
  }
  function whyBlock(l){
    var fl = l.fl || [];
    if(!fl.length) return '';
    var nb = fl.filter(function(f){ return f[0] === 'bad'; }).length, ng = fl.filter(function(f){ return f[0] === 'good'; }).length;
    var items = fl.map(function(f){ return '<li class="' + f[0] + '"><b>' + esc(f[1]) + '</b> ' + esc(f[2]) + '</li>'; }).join('');
    return '<div class="why" hidden><b>Flags on this leg <small>' + nb + ' risk · ' + ng + ' plus · this season only</small></b><ul>' + items + '</ul></div>';
  }
  function toggleWhy(el){ var li = el.closest('li'); var w = li && li.querySelector('.why'); if(w) w.hidden = !w.hidden; }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  // ---- Games view: one scorecard per game; open it for every player in the game (his anytime-TD leg, or his best leg when FanDuel has no TD price) ----
  function gameLegs(gid){
    // one row per player: the Anytime TD leg if he has one, else his best-edge leg; honours the clean filter and skips confirmed-out players
    var byPl = {};
    legs.forEach(function(l){ if(l.g !== gid || l.gd.indexOf('CONFIRMED') === 0 || l.m === 'First TD' || isGL(l)) return; (byPl[l.pl] = byPl[l.pl] || []).push(l); });
    return Object.keys(byPl).map(function(pl){ var ls = byPl[pl]; var td = ls.filter(function(l){ return l.m === 'Anytime TD'; })[0];
      if(!td){ var pos = ls[0].pos, order = pos === 'QB' ? ['Passing Yards', 'Rushing Yards'] : pos === 'RB' ? ['Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception'] : ['Receiving Yards', 'Receptions', 'Longest Reception'];
        order.some(function(m){ var c = ls.filter(function(l){ return l.m === m; }); if(!c.length) return false; td = c[0]; c.forEach(function(l){ if(l.e > td.e) td = l; }); return true; });
        if(!td){ ls.forEach(function(l){ if(!td || l.e > td.e) td = l; }); } }
      return td; }).filter(Boolean);
  }
  // FanDuel-style game lines on the scorecard: one row per team, Spread | Moneyline | Total; tap a cell to add it to the slip
  function glGrid(g, off){
    var gls = legs.filter(function(l){ return isGL(l) && l.g === g.gid; }); if(!gls.length) return '';
    function cell(l, top){
      if(!l) return '<span class="glb none">—</span>';
      var e = l.e*100, cls = 'glb' + (sel[l.i] ? ' in' : '') + (l.w ? ' flag' : '');
      var tip = l.pl + ' · ' + (l.src === 'fd' ? 'FanDuel ' : 'market ') + am(l.o) + (l.nm ? ' · no model read · book ' + pc(l.bk) : ' · model ' + pc(l.p) + ' vs book ' + pc(l.bk)) + (l.w ? ' · ' + l.w : '');
      return '<button type="button" class="' + cls + '" data-i="' + l.i + '" title="' + esc(tip) + '"' + (off && !sel[l.i] ? ' disabled' : '') + '>' + (top ? '<small>' + top + '</small>' : '') +
        '<b>' + am(l.o) + '</b><i class="' + (e >= 0 ? 'up' : 'dn') + '">' + (l.w ? '⚠ ' : '') + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i></button>';
    }
    function find(m, side){ return gls.filter(function(l){ return !l.alt && l.m === m && (m === 'Total' ? l.gl.side === side : l.tm === side); })[0]; }
    var alts = gls.filter(function(l){ return l.alt; });
    function altPanel(){
      if(!alts.length) return '';
      var btn = '<button type="button" class="altbtn' + (openAlt[g.gid] ? ' on' : '') + '" data-g="' + g.gid + '">Alt game lines <small>' + alts.length + ' FanDuel alternates</small><i class="car">' + (openAlt[g.gid] ? '▴' : '▾') + '</i></button>';
      if(!openAlt[g.gid]) return btn;
      var byLn = function(x, y){ return x.ln - y.ln; };
      var ha = sides(g), tA = ha.l.t, tB = ha.r.t;      /* left and right as the header has them */
      var spA = alts.filter(function(l){ return l.m === 'Spread' && l.tm === tA; }).sort(byLn), spB = alts.filter(function(l){ return l.m === 'Spread' && l.tm === tB; }).sort(byLn);
      var pts = []; alts.forEach(function(l){ if(l.m === 'Total' && pts.indexOf(l.ln) < 0) pts.push(l.ln); }); pts.sort(function(x, y){ return x - y; });
      var tot = pts.map(function(pt){ var o = alts.filter(function(l){ return l.m === 'Total' && l.gl.side === 'OVER' && l.ln === pt; })[0], u = alts.filter(function(l){ return l.m === 'Total' && l.gl.side === 'UNDER' && l.ln === pt; })[0];
        return '<div class="altpair">' + cell(o, o ? 'O ' + pt : '') + cell(u, u ? 'U ' + pt : '') + '</div>'; }).join('');
      var col = function(ls, t){ return '<div class="altcol"><h4>' + esc(t) + ' alt spreads</h4>' + (ls.map(function(l){ return cell(l, (l.ln > 0 ? '+' : '') + l.ln); }).join('') || '<span class="glnote">none</span>') + '</div>'; };
      return btn + '<div class="altpanel">' + col(spA, tA) + '<div class="altcol mid"><h4>Alt totals</h4>' + (tot || '<span class="glnote">none</span>') + '</div>' + col(spB, tB) + '</div>';
    }
    var side = function(t, lr){ var sp = find('Spread', t), ml = find('Moneyline', t);
      return '<div class="glside ' + lr + '">' + cell(ml, 'ML') + cell(sp, sp ? (sp.ln > 0 ? '+' : '') + sp.ln : 'Spread') + '</div>'; };
    var ov = find('Total', 'OVER'), un = find('Total', 'UNDER');
    var anyCons = gls.some(function(l){ return l.src === 'cons'; });
    // owner 12/2 8:46 PM ("Game lines need to be on opposite side so they're under the correct logo"): the header puts the away team
    // on the left (sides()), and this grid put g.a there whichever team that was - so a home g.a had its prices under the other
    // logo. The grid, the alternates and the two player lists now take their left and right from sides(), as the header does.
    var hs = sides(g);
    return '<div class="glgrid">' + side(hs.l.t, 'l') +
      '<div class="glmid">' + cell(ov, ov ? 'O ' + ov.ln : 'Over') + cell(un, un ? 'U ' + un.ln : 'Under') + '</div>' + side(hs.r.t, 'r') +
      '<span class="glnote">' + (anyCons ? 'market-average prices (FanDuel\'s game lines are not posted yet) · ' : '') + 'bottom number = model edge vs the price (%)</span>' + altPanel() + '</div>';
  }
  var GLK = window.__BSG || {};   /* {tr: {game: streak legs}, pv: {game: 1}} */
  // 12/3: a tap that opens or shuts part of ONE game card (its player legs, its game lines, its alternate lines) redraws that card alone.
  // The whole list used to be redrawn: 14 cards, about 1,700 elements once a game is open; on a phone-speed processor (CPU 4x) the tap
  // took 360 ms to paint, most of it laying out and restyling cards that had not changed. gOne is renderGames's own card writer, so a
  // card drawn alone is the same markup as in a full draw; anything unusual (the market row on, the card not on the page, a card that
  // came back as something else) falls back to the full draw.
  var gOne = null;
  function renderGame(gid){
    var el = document.getElementById('g-' + gid), wrap = $('#games');
    if(!gOne || !el || !wrap || !wrap.contains(el) || MKF){ renderGames(); return; }
    var t = document.createElement('div'); t.innerHTML = gOne(gid); var nu = t.firstElementChild;
    if(!nu || nu.id !== 'g-' + gid || t.children.length !== 1){ renderGames(); return; }
    el.parentNode.replaceChild(nu, el); chipState();
  }
  function renderGames(){
    var wrap = $('#games'); if(!wrap) return;
    var posOrd = {QB:0, RB:1, WR:2, TE:3};
    // finished games sink below the ones still to come or in progress (kickoff order kept within each group)
    // alpha page pass, Builder (11/16): on a Monday thirteen finished games stood under the one still to be played - 5,300 of the page's
    // 7,200 pixels, each with a grid of prices nobody can bet. Finished games fold into one closed row ("13 games already played") and
    // lose their price grid; the fold stays as the reader left it across re-draws, and is open when nothing is left to play.
    // owner 11/29 2:03 PM: "Once a game starts ... make those game cards go down to the bottom of the screen and just leave upcoming
    // games on the top" - games still to kick off first, then the ones in progress under their own heading, then the finals' fold
    var up = gorder.filter(function(gid){ return !finished(gid) && !started(gid); }), inp = gorder.filter(function(gid){ return !finished(gid) && started(gid); }), dn = gorder.filter(function(gid){ return finished(gid); });
    function one(gid){
      var g = games[gid], gl = gameLegs(gid), off = started(gid), open = !!openG[gid] && !off;
      // 11/17: the game's "best edge" names a leg worth opening - not a touchdown long shot with no role (owner on Giddens +3300: "no shot") and not a high-risk leg
      var best = null; gl.forEach(function(l){ if(l.nm || (isTD(l) && !l.tdr)) return; try { if(riskScore(l) >= 4) return; } catch(e){} if(!best || l.e > best.e) best = l; });
      var nAll = legs.filter(function(l){ return l.g === gid; }).length;
      var fav = g.pa >= g.pb ? g.a : g.b, mar = Math.abs(g.pa - g.pb);
      var hx = sides(g);
      var head = '<button type="button" class="ghd wash" style="--wa:' + hx.l.c[0] + ';--wb:' + hx.r.c[0] + '" data-g="' + gid + '" aria-expanded="' + open + '"' + (off ? ' disabled' : '') + '>' + (g.wx && !finished(gid) ? '<i class="wxfx ' + esc(g.wx) + '" aria-hidden="true"></i>' : '') +
        '<span class="gteam">' + badge(hx.l.t, hx.l.c) + '<b>' + hx.l.t + '</b><small>' + esc(hx.l.n) + '</small></span>' +
        '<span class="gmid"><b>' + hx.l.p.toFixed(1) + '<i>–</i>' + hx.r.p.toFixed(1) + '</b><small>' + (finished(gid) ? (g.fin ? 'Final: ' + esc(g.fin) : 'Final') + ' · projected above' : off ? '<em class="livetag">Live</em> · projected above' : esc(g.kick) + ' · ' + esc(g.most)) + '</small></span>' +
        '<span class="gteam r">' + badge(hx.r.t, hx.r.c) + '<b>' + hx.r.t + '</b><small>' + esc(hx.r.n) + '</small></span>' +
        '<span class="gsum"><span>' + (off ? 'Legs locked at kickoff' : !gl.length ? 'Game lines only - player props not posted yet' : (gl.length + ' players · ' + nAll + ' legs' + (best ? ' · best edge ' + esc(best.pl.split(' ').slice(-1)[0]) + ' ' + (best.e>=0?'+':'') + (best.e*100).toFixed(1) : ''))) + '</span>' +
        (off || !gl.length ? '' : MKF ? '<span class="opn on">' + esc(mkName(MKF)) + '</span>' : '<span class="opn' + (open ? ' on' : '') + '">' + (open ? 'Hide player legs <i class="car">▴</i>' : 'Tap for player legs <i class="car">▾</i>') + '</span>') + '</span></button>';
      var body = '';
      if(MKF){ body = off ? '' : mkBody(gid); }
      else if(open){
        // owner 11/25 11:35 PM ("There's too much scrolling on the parlay builder ... go by position group as folders and also make
        // everything more compact"): an open game was every player's card in one run - 18 players, about 6,900px on a phone. Each team
        // now shows a folder per position (Quarterbacks, Running backs, Wide receivers, Tight ends) naming who is inside; a folder's
        // cards are drawn only while it is open, and `openPos` keeps the reader's folders across re-draws.
        var PN = {QB: 'Quarterbacks', RB: 'Running backs', WR: 'Wide receivers', TE: 'Tight ends', X: 'Other'};
        var lastN = function(n){ var q = String(n).replace(/\s+(Jr\.?|Sr\.?|II|III|IV|V)$/i, '').split(' '); return (q.length > 2 && /^(St\.?|Van|De|Del|La|Le|Mc)$/i.test(q[q.length - 2]) ? q[q.length - 2] + ' ' : '') + q[q.length - 1]; };
        var teams = [hx.l.t, hx.r.t]; body = '<div class="gbody cmp">' + teams.map(function(tm){
          var rows = gl.filter(function(l){ return l.tm === tm; }).sort(function(a,b){ return (posOrd[a.pos] != null ? posOrd[a.pos] : 9) - (posOrd[b.pos] != null ? posOrd[b.pos] : 9) || (a.nm ? 1 : 0) - (b.nm ? 1 : 0) || b.p - a.p; });
          // owner 11/30 1:49 AM ("get rid of the position folders and just have all the players now that the cards look like this. Keep it in
          // the same order"): every player's shut card in one list per team, QB, RB, WR, TE, then the rest - each card opens on its arrow
          var html = rows.length ? '<ul class="legs pall">' + cards(rows, true) + '</ul>' : '';
          return '<div class="gteamlist"><h3>' + badge(tm, tm === g.a ? g.ca : g.cb) + ' <span class="wm" data-wm="' + tm + '">' + (tm === g.a ? esc(g.na) : esc(g.nb)) + '</span></h3>' + (html || '<ul class="legs"><li class="more">No FanDuel legs priced yet.</li></ul>') + '</div>';
        }).join('') + '</div>';
      }
      var lv = LV[gid], tk = (lv && window.BSLive) ? window.BSLive.tickHtml(g, lv) : '';
      // 11/18 (owner: "Tighten all of those"): midweek thirteen games each carried a grid of prices - six phone screens of the page's
      // eight - so on a phone the grid opens on a tap. Second pass the same afternoon (owner 3:52 PM: "I don't really like how you have
      // packaged and condensed the parlay builder and the matchup boards ... make it make a little more sense"): the first pass left
      // two different openers on a card (a pill inside the header for the player legs, a "Game lines" row under it) and treated the
      // next game differently from the rest. Every card now carries the same two buttons side by side, and each opens its own part
      // of the card: game lines first, player legs under them. The header still opens the player legs, as it always has.
      var grid = finished(gid) ? '' : glGrid(g, off), showL = !!openL[gid] && !MKF;
      // 11/29: while the market row is in use the two openers are grayed out and do nothing (owner: "those buttons can gray out")
      var mkd = MKF ? ' disabled title="Clear the market row to use this"' : '';
      var bL = grid ? '<button type="button" class="gswb' + (showL ? ' on' : '') + '" data-gl="' + gid + '" aria-expanded="' + showL + '"' + mkd + '>Game lines <i class="car">' + (showL ? '▴' : '▾') + '</i></button>' : '';
      if(MKF) grid = '';
      if(off && !finished(gid)){ bL = ''; grid = ''; }   // 11/29: a game in play sits under "In progress"; its prices are locked, so no Game lines button (owner 2:03 PM: upcoming games on top)
      var bP = (off || !gl.length) ? '' : '<button type="button" class="gswb' + (open && !MKF ? ' on' : '') + '" data-gp="' + gid + '" aria-expanded="' + (open && !MKF) + '"' + mkd + '>Player legs <i class="car">' + (open && !MKF ? '▴' : '▾') + '</i></button>';
      // owner 11/28 9:13 AM ("on the boards and the builder we have a trends button that just takes it to that games trends") and 9:15 AM
      // ("Also get to game previews on boards and builder quicker"): two links beside the two openers, for a game that can still be bet.
      // Which games have streak legs, and which have a preview, is known only after this page is built: build_site fills window.__BSG.
      var nT = off ? 0 : +((GLK.tr || {})[gid] || 0), bT = nT ? '<a class="gswb glnk" href="/trends/?g=' + gid + '" title="' + nT + (nT === 1 ? ' leg' : ' legs') + ' in this game on a 4-of-5 run">Trends</a>' : '';
      var bV = (!off && (GLK.pv || {})[gid]) ? '<a class="gswb glnk" href="/dossier/' + gid + '/" title="The read before the bet">Preview</a>' : '';
      var nB = [bL, bP, bT, bV].filter(Boolean).length;
      return '<section class="gcard' + (open || (MKF && body) ? ' open' : '') + (MKF ? ' mkon' : '') + (showL ? '' : ' glz') + (off ? ' off' : '') + (finished(gid) ? ' done' : '') + (lv && lv.st === 'in' ? ' live' : '') + '" id="g-' + gid + '">' + head + (nB ? '<div class="gsw' + (bT || bV ? ' haslnk' : '') + (nB >= 3 ? ' g4' : '') + '">' + bL + bP + bT + bV + '</div>' : '') +
        '<div class="tick' + (lv && lv.st === 'post' ? ' final' : '') + '" id="tk-' + gid + '" aria-live="polite"' + (tk ? '' : ' hidden') + '>' + tk + '</div>' + grid + body + '</section>';
    }
    gOne = one;
    wrap.innerHTML = up.map(one).join('') + (inp.length ? '<h3 class="ginp"><b>In progress</b> <small>' + inp.length + ' game' + (inp.length === 1 ? '' : 's') + ' already kicked off</small></h3>' + inp.map(one).join('') : '') + (dn.length ? '<details class="gdone"' + (doneOpen || !(up.length || inp.length) ? ' open' : '') + '><summary><b>' + dn.length + ' game' + (dn.length === 1 ? '' : 's') + ' already played</b> <small>finals and what the model projected</small></summary>' + dn.map(one).join('') + '</details>' : '');
    chipState();
  }
  // ---- owner 11/29 1:30 AM: the market row ("a button slider at the top of the parlay builder under the best legs near -110"). One tap
  // shows a single market in every game still to be bet: each scorecard opens with every player who has that market, under his team,
  // each with the line slider starting on his main line. TDs take a second choice (Anytime / First / 2+ / 3+). While a market is on,
  // the cards' Game lines and Player legs buttons gray out; a second tap on the market (or Clear) puts the cards back as they were.
  var MKL = [['TD', 'TDs'], ['Passing Yards', 'Pass Yards'], ['Passing TDs', 'Pass TDs'], ['Completions', 'Completions'], ['Rushing Yards', 'Rush Yards'], ['Rush Attempts', 'Rush Attempts'],
             ['Receiving Yards', 'Rec Yards'], ['Receptions', 'Receptions'], ['Longest Reception', 'Longest Rec'], ['Rush + Rec Yards', 'Rush + Rec'], ['Interceptions', 'INTs']];
  function mkName(k){ if(k === 'TD') return MKTD === 'Anytime TD' ? 'Anytime TD' : MKTD; var x = MKL.filter(function(r){ return r[0] === k; })[0]; return x ? x[0] : k; }
  function mkPlayers(gid, k){   // [{pl, tm, pos, sort}] with the market (TD: the chosen TD market), confirmed-out players left out
    var seen = {}, out = [];
    legs.forEach(function(l){ if(l.g !== gid || isGL(l) || seen[l.pl] || (l.gd || '').indexOf('CONFIRMED') === 0) return;
      if(k === 'TD'){ var t = GROUPS[l.pl + '|' + MKTD] || []; if(!t.length) return; seen[l.pl] = 1; out.push({pl: l.pl, tm: l.tm, pos: l.pos, s: dec(t[0].o)}); return; }
      var g = ladder(l.pl, k); if(!g.length) return; seen[l.pl] = 1; var r = g[mainIdx(l.pl, k)] || g[0]; out.push({pl: l.pl, tm: l.tm, pos: l.pos, s: -(r.ln || 0)}); });
    var po = {QB: 0, RB: 1, FB: 1, WR: 2, TE: 3};   // owner 11/29: each team's QB, RB, WR, TE in that order, then by the line
    return out.sort(function(a, b){ return ((po[a.pos] != null ? po[a.pos] : 4) - (po[b.pos] != null ? po[b.pos] : 4)) || (a.s - b.s); }); }
  function mkBody(gid){ var g = games[gid], ps = mkPlayers(gid, MKF);
    if(!ps.length) return '<div class="gbody mkb"><p class="mke">No ' + esc(mkName(MKF)) + ' lines posted for this game yet.</p></div>';
    return '<div class="gbody cmp mkb">' + [sides(g).l.t, sides(g).r.t].map(function(tm){ var rs = ps.filter(function(x){ return x.tm === tm; }); if(!rs.length) return '';
      return '<div class="gteamlist"><h3>' + badge(tm, tm === g.a ? g.ca : g.cb) + ' <span class="wm" data-wm="' + tm + '">' + (tm === g.a ? esc(g.na) : esc(g.nb)) + '</span></h3><ul class="legs">' +
        rs.map(function(x){ if(MKF === 'TD'){ var b = BOX[x.pl + '|TD']; if(!b || b.mk !== MKTD) BOX[x.pl + '|TD'] = {m: MKTD, mk: MKTD}; } return card(x.pl, gid, [MKF], x.pos, true); }).join('') + '</ul></div>'; }).join('') + '</div>'; }
  function mkRowInit(){ var grid = document.querySelector('.grid'); if(!grid) return;   // run at start-up, after the best-legs strip is in place
    var live = function(k){ return legs.some(function(l){ return !isGL(l) && !started(l.g) && (k === 'TD' ? isTD(l) : l.m === k); }); };
    var have = MKL.filter(function(r){ return live(r[0]); }); if(!have.length) return;
    var tds = TDM.filter(function(m){ return legs.some(function(l){ return l.m === m && !started(l.g); }); });
    var box = document.createElement('section'); box.className = 'mkf'; box.id = 'mkf';
    box.innerHTML = '<div class="bqh"><b>Bet by market</b><small>one market in every game · tap again to clear</small></div>' +
      '<div class="mkr" role="group" aria-label="Show one market in every game">' + have.map(function(r){ return '<button type="button" data-mk="' + esc(r[0]) + '" aria-pressed="false">' + esc(r[1]) + '</button>'; }).join('') + '</div>' +
      '<div class="mkr mktd" role="group" aria-label="Which touchdown market" hidden>' + tds.map(function(m){ return '<button type="button" data-td="' + esc(m) + '" aria-pressed="' + (m === MKTD) + '"' + (m === MKTD ? ' class="on"' : '') + '>' + (m === 'Anytime TD' ? 'Anytime' : m === 'First TD' ? 'First' : m.replace(' TD', '')) + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="mkx" hidden>Clear market · back to the cards</button>';
    var bq = document.getElementById('bq'); if(bq && bq.parentNode === grid.parentNode) bq.parentNode.insertBefore(box, bq.nextSibling); else grid.parentNode.insertBefore(box, grid);
    if(tds.indexOf(MKTD) < 0 && tds.length) MKTD = tds[0];
    // owner 11/29 10:29 PM: once the reader scrolls past the market row, the same buttons ride along under the header. The dock hangs
    // off the bottom of the sticky .top (absolute, so the page does not shift), shows the TD choices while TDs are on, and an x to clear.
    var top = document.querySelector('.top'), dock = null;
    if(top){ dock = document.createElement('div'); dock.className = 'mkdock'; dock.id = 'mkdock'; dock.setAttribute('role', 'group'); dock.setAttribute('aria-label', 'Bet by market');
      dock.innerHTML = '<div class="mkr">' + box.querySelector('.mkr').innerHTML + '</div><div class="mkr mktd" hidden>' + box.querySelector('.mktd').innerHTML + '</div><button type="button" class="mkx" aria-label="Clear market" hidden>\u00d7</button>';
      top.appendChild(dock);
      // on phones .top is display:contents (the site bar and the chip row stick on their own), so the dock is fixed and placed under
      // whichever of the two is the bottom of the header right now
      var hdb = function(){ var r = top.getBoundingClientRect(); if(r.height) return r.bottom; var n = document.querySelector('nav.nav'); return n ? n.getBoundingClientRect().bottom : 0; };
      var dk = function(){ var hb = hdb(), on = box.getBoundingClientRect().bottom < hb + 4;
        if(on){ var cur = parseFloat(dock.style.top) || 0, at = dock.getClientRects().length ? dock.getBoundingClientRect().top : null;   // set, then correct by what lands (an ancestor can shift a fixed box)
          dock.style.top = Math.round(at == null ? hb : cur + hb - at) + 'px'; }
        if(on !== top.classList.contains('mkdk')){ top.classList.toggle('mkdk', on); dock.setAttribute('aria-hidden', !on); if(on){ var a2 = dock.getBoundingClientRect().top; if(Math.abs(a2 - hb) > 1) dock.style.top = Math.round((parseFloat(dock.style.top) || 0) + hb - a2) + 'px'; } } };
      // the site bar slides as the page scrolls, so the dock follows the header's bottom for a moment after each scroll
      var dkUntil = 0, dkRun = false, dkLoop = function(){ dk(); if(Date.now() < dkUntil) requestAnimationFrame(dkLoop); else dkRun = false; };
      window.addEventListener('scroll', function(){ dkUntil = Date.now() + 450; if(!dkRun){ dkRun = true; requestAnimationFrame(dkLoop); } }, {passive: true}); window.addEventListener('resize', dk); dk(); window.bsMkDock = dk; }
    function paint(){ [box, dock].forEach(function(r){ if(!r) return;
      [].forEach.call(r.querySelectorAll('[data-mk]'), function(b){ var on = b.getAttribute('data-mk') === MKF; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      [].forEach.call(r.querySelectorAll('[data-td]'), function(b){ var on = b.getAttribute('data-td') === MKTD; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      r.querySelector('.mktd').hidden = MKF !== 'TD'; r.querySelector('.mkx').hidden = !MKF; });
      document.body.classList.toggle('mkon', !!MKF); }
    function pick(e){ var b = e.target.closest('button'); if(!b) return; var docked = dock && dock.contains(b);
      if(b.classList.contains('mkx')) MKF = null; else if(b.hasAttribute('data-td')) MKTD = b.getAttribute('data-td'); else { var k = b.getAttribute('data-mk'); MKF = MKF === k ? null : k; }
      paint(); if(window.bsBqPaint) window.bsBqPaint(); if(st.view !== 'games') setView('games'); else renderGames();
      if(docked){ var y = box.getBoundingClientRect().top + window.pageYOffset - hdb() - 6;   // from the dock: back up to the market row (its TD choices and Clear) with the first game under it
        if(y < window.pageYOffset) window.scrollTo(0, Math.max(0, y)); }
      if(dock) setTimeout(window.bsMkDock, 0); }
    box.addEventListener('click', pick); if(dock) dock.addEventListener('click', pick);
    window.bsMarketRow = function(k, td){ if(td) MKTD = td; MKF = k || null; paint(); if(window.bsBqPaint) window.bsBqPaint(); if(st.view !== 'games') setView('games'); else renderGames(); };   // for the tests
  }
  // Which chips are dimmed follows the clock, and since 11/17 so does their order (it was set once, when the page was built: a page
  // built on Tuesday and opened on Sunday afternoon led with thirteen played games). Games still to come lead, in kickoff order.
  function chipState(){ var nav = document.querySelector('nav.nav'), links = [];
    gorder.forEach(function(gid, i){ var a = document.querySelector('nav.nav a[href="#g-' + gid + '"]'); if(a){ a.classList.toggle('played', started(gid)); a.dataset.ord = i; links.push(a); } });
    if(!nav || links.length < 2) return;
    var want = links.slice().sort(function(x, y){ return (x.classList.contains('played') ? 1000 : 0) + (+x.dataset.ord) - ((y.classList.contains('played') ? 1000 : 0) + (+y.dataset.ord)); });
    var cur = [].slice.call(nav.querySelectorAll('a[href^="#g-"]'));
    if(cur.some(function(a, i){ return a !== want[i]; })) want.forEach(function(a){ nav.appendChild(a); }); }
  var doneOpen = false;
  document.addEventListener('toggle', function(e){ if(e.target && e.target.classList && e.target.classList.contains('gdone')) doneOpen = e.target.open; }, true);
  // a chip (or any link) to a finished game opens the fold first, so the jump lands on something
  document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('a[href^="#g-"]'); if(!a) return; var t = document.getElementById(a.getAttribute('href').slice(1)), d = t && t.closest('details.gdone'); if(d && !d.open){ d.open = true; doneOpen = true; } });
  function isFiltered(){ return st.game !== 'all' || st.market !== 'all' || st.pos !== 'all' || st.odds !== 'all' || st.clean || st.floor || st.soft || st.tier || !!st.snaps || !st.best || st.q.trim() !== ''; }
  function setView(v){
    st.view = v;
    $('#tabGames').classList.toggle('on', v === 'games'); $('#tabSearch').classList.toggle('on', v === 'list');
    $('#tabSearch').setAttribute('aria-expanded', String(v === 'list'));
    $('#filters').hidden = v !== 'list'; $('#games').hidden = v !== 'games'; $('#legs').hidden = v !== 'list'; $('#more').hidden = v !== 'list'; $('#count').hidden = v !== 'list';
    if(v === 'list'){ renderList(); var q = $('#fQ'); if(q && window.matchMedia('(min-width: 901px)').matches) q.focus(); } else renderGames();
  }
  function renderList(){
    if(st.view === 'games'){ renderGames(); }
    var f = filtered(); var ul = $('#legs'); ul.innerHTML = cards(f.slice(0, st.limit)) || '<li class="more">No legs match these filters.</li>';
    $('#count').textContent = f.length + ' legs';
    $('#more').style.display = f.length > st.limit ? 'block' : 'none';
    $('#more').textContent = 'Show ' + Math.min(80, f.length - st.limit) + ' more (' + (f.length - st.limit) + ' hidden)';
  }
  // ---- slip ----
  function slipLegs(){ return Object.keys(sel).map(function(i){ return legs[+i]; }).sort(function(a,b){ return (games[a.g].sort+a.g).localeCompare(games[b.g].sort+b.g); }); }
  window.bsSlipLegs = slipLegs; window.bsGameKo = function(gid){ var g = games[gid]; return g && g.ko ? +g.ko : null; };   // for "Post to Social" (social.py)
  function save(){ try { var ks = Object.keys(sel).map(function(i){ return legKey(legs[+i]); }); localStorage.setItem(KEYS, JSON.stringify(ks.concat(extraKeys))); localStorage.setItem('bs_slip_w' + D.week, JSON.stringify(Object.keys(sel).map(Number)));
      var gm = gmapOf(Object.keys(sel)); if(Object.keys(gm).length || localStorage.getItem(GKEY) != null) localStorage.setItem(GKEY, JSON.stringify(gm));   /* 11/15: never removeItem here - a removal undone by the account sync reloaded the page in a loop */ } catch(e){} }
  function reloadSel(){ try { var ks = JSON.parse(localStorage.getItem(KEYS) || '[]'); var before = JSON.stringify(Object.keys(sel).map(function(i){ return legKey(legs[+i]); }).concat(extraKeys).sort()); var was = JSON.stringify(Object.keys(sel).sort()); sel = {}; extraKeys = []; ks = Array.isArray(ks) ? ks : []; var ixr = resolveKeys(ks, readG()); ks.forEach(function(k, n){ if(ixr[n] != null) sel[ixr[n]] = true; else extraKeys.push(k); }); if(JSON.stringify(ks.slice().sort()) !== before || JSON.stringify(Object.keys(sel).sort()) !== was){ renderList(); renderSlip(); } } catch(err){} }
  window.addEventListener('storage', function(e){ if(e.key === KEYS) reloadSel(); });
  // owner 10/28: same slip on every page - re-read storage when the page comes back into view (back/forward cache keeps the old
  // in-memory slip) and after the account sync pulls a newer copy
  window.addEventListener('pageshow', function(e){ if(e.persisted) reloadSel(); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible') reloadSel(); });
  window.addEventListener('focus', reloadSel);
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.changed) reloadSel(); });
  // owner 11/1: per-leg risk score - model flags (bad 3, watch 1, good -1) plus the live risk list (ruled out 10, injury / weather / note 3).
  // 0-1 low (no tag), 2-3 medium, 4+ high. Shown on each betslip leg; the slip notes count the high ones.
  // owner 11/15: per-tag weights from the graded record (sweep.TAG_W, sent as D.tw) replace the kind's default
  function riskScore(l){ var s = 0, TW = D.tw || {}; (l.fl || []).forEach(function(f){ s += TW[f[1]] != null ? TW[f[1]] : f[0] === 'bad' ? 3 : f[0] === 'watch' ? 1 : f[0] === 'good' ? -1 : 0; });
    // owner 11/15 (watch the line move): FanDuel's price moved 3+ points against this leg since the build (data/price-moves.json) = one watch
    // point. Week 9: legs that drifted hit 6 pts under their price, legs that shortened 7 over (71 and 67 legs - a lean, not proof).
    try { var mv = !l.gl && window.BSRisk && window.BSRisk.move && window.BSRisk.move(legKey(l)); if(mv && !mv.news && mv.dir === 'DRIFTED') s += 1; } catch(e){}
    // owner 11/15: these four never wash out against good flags (keep in step with sweep.HARD_RISK)
    if((l.fl || []).some(function(f){ return f[1] === 'Losing zone' || f[1] === 'Fringe role' || f[1] === 'Blowout script' || f[1] === 'Target squeeze' || f[1] === 'Losing side' || f[1] === 'Near-zero risk' || f[1] === 'Avoid (BetSweep)' || f[1] === 'No model read'; })) s = Math.max(s, 2);
    var v = window.BSRisk && window.BSRisk.verdict(l.pl, l.m); if(v) s += v.level === 'block' ? 10 : v.level === 'warn' ? 3 : -1; return Math.max(0, s); }
  function riskTag(l){ if(isGL(l)) return ''; var s = riskScore(l); if(s < 2) return ''; var hi = s >= 4;
    return ' <span class="rsk' + (hi ? ' hi' : '') + '" title="Risk score ' + s + ': model flags plus live injury / weather / BetSweep notes">' + (hi ? 'High risk' : 'Some risk') + '</span>'; }
  document.addEventListener('bs-risk', function(){ try{ renderSlip(); }catch(e){} });
  // ---- owner 11/10 "Sweep my slip": a plain verdict on whatever is in the slip - its chance against its price, how many legs are low
  // risk, the weakest leg, and an easier swap that one tap applies. Nothing new is computed: the chance is joint(), the risk is riskScore(),
  // the conflicts are the slip notes. Opens by itself when the page is reached from /sweep/ (a screenshot read by import.js, ?sweep=1)
  // and from the "Sweep this slip" button. SWX = what the screenshot page passed along: the price printed on the slip and the legs
  // it could not match (those are named, never guessed at).
  var sweepOn = /[?&]sweep=1/.test(location.search), SWX = null;
  try { SWX = JSON.parse(sessionStorage.getItem('bs_sweep') || 'null'); } catch(e){ SWX = null; }
  function swKeys(ls){ return ls.map(legKey).sort().join('~'); }
  function swWhy(l){ var b = (l.fl || []).filter(function(f){ return f[0] === 'bad'; }).map(function(f){ return f[1]; }), w = (l.fl || []).filter(function(f){ return f[0] === 'watch'; }).map(function(f){ return f[1]; });
    var v = window.BSRisk && window.BSRisk.verdict(l.pl, l.m); if(v && v.level !== 'good') b.unshift(v.label); return b.concat(w).slice(0, 3); }
  function swName(l){ return l.pl + ' ' + (isGL(l) ? '' : l.m === 'First TD' ? 'first TD' : isTD(l) ? (l.m === 'Anytime TD' ? 'anytime TD' : l.m) : lnTxt(l) + ' ' + lms(l)); }
  function swPrice(ls){ return slipPrice(ls).d; }
  function sweepBlock(ls, fair, bookDec, flags){
    var box = $('#sweepv'), btn = $('#sweepbtn'); if(!box) return;
    if(btn) btn.textContent = sweepOn ? 'Hide the verdict' : 'Sweep this slip';
    if(!sweepOn || !ls.length){ box.hidden = true; box.innerHTML = ''; return; }
    var mine = SWX && SWX.k === swKeys(ls) ? SWX : null;                       // still the slip the screenshot gave us?
    var posted = mine && mine.odds ? dec(mine.odds) : null, priceDec = posted || bookDec, need = 1 / priceDec;
    var rs = ls.map(function(l){ return {l: l, s: isGL(l) ? 0 : riskScore(l)}; });
    var hi = rs.filter(function(x){ return x.s >= 4; }), some = rs.filter(function(x){ return x.s >= 2 && x.s < 4; }), low = rs.length - hi.length - some.length;
    var dead = flags.some(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; });
    var fight = flags.filter(function(f){ return f.indexOf('works against') >= 0 || f.indexOf('opposite directions') >= 0 || f.indexOf('offense to show up') >= 0 || f.indexOf('same bet') >= 0; });
    var gone = ls.filter(function(l){ return started(l.g); });
    // the weakest leg: the riskiest, then the one the model likes least against its price
    var weak = rs.slice().sort(function(a, b){ return (b.s - a.s) || (a.l.e - b.l.e) || (a.l.p - b.l.p); })[0];
    if(weak && weak.s < 2 && !(weak.l.e <= -0.03)) weak = null;
    var swap = null, drop = null;
    if(weak && ls.length > 1){
      var g = ladderOf(weak.l), i = g ? g.indexOf(weak.l) : -1;
      if(g && i > 0 && !weak.l.u && !isTD(weak.l)){
        var c = g.slice(0, i).reverse().filter(function(x){ return x.o != null && !started(x.g); });        // safer rungs, nearest first
        var pickR = c.filter(function(x){ return riskScore(x) < 2 && x.p > weak.l.p; })[0] || c.filter(function(x){ return riskScore(x) < weak.s && x.p > weak.l.p; })[0];
        if(pickR){ var nl = ls.map(function(x){ return x === weak.l ? pickR : x; }); swap = {to: pickR, k: weak.l.pl + '|' + weak.l.m, i: g.indexOf(pickR), fair: joint(nl), dec: swPrice(nl), s: riskScore(pickR)}; } }
      var dl = ls.filter(function(x){ return x !== weak.l; }); drop = {fair: joint(dl), dec: swPrice(dl)};
    }
    var level = dead ? 'dead' : (hi.length && !(swap && swap.s < 2 && hi.length === 1 && !some.length)) || (hi.length + some.length >= 2) || fair < need * 0.75 ? 'bad' : (weak || fight.length) ? 'mid' : 'ok';
    var head = {dead: "Can't win as built", bad: 'Risky slip', mid: 'One weak spot', ok: 'Clean slip'}[level];
    var sg = {}; ls.forEach(function(l){ sg[l.g] = (sg[l.g] || 0) + 1; }); var same = Object.keys(sg).some(function(k){ return sg[k] > 1; });
    var h = '<div class="vh"><small>Sweep says</small><b class="' + (level === 'ok' ? 'ok' : level === 'mid' ? 'mid' : 'bad') + '">' + head + '</b></div>';
    h += '<p>Chance to cash: <b>' + pc(fair) + '</b>. At ' + decToAm(priceDec) + (posted ? ' (the price on your slip)' : '') + ' it has to hit <b>' + pc(need) + '</b> of the time to break even.'
       + (!posted && same ? ' <small>That price is our estimate of FanDuel’s same-game price (the legs multiply to ' + decToAm(slipPrice(ls).mult) + '), so check the quote.</small>' : '') + '</p>';
    h += '<p>' + low + ' of ' + rs.length + ' leg' + (rs.length === 1 ? ' is' : 's are') + ' low risk' + (hi.length ? ', ' + hi.length + ' high risk' : '') + (some.length ? ', ' + some.length + ' some risk' : '') + '.'
       + (gone.length ? ' ' + gone.length + ' leg' + (gone.length === 1 ? ' is' : 's are') + ' in a game that already kicked off.' : '') + '</p>';
    if(dead) h += '<p>' + esc(flags.filter(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; })[0]) + '</p>';
    if(weak){ var why = swWhy(weak.l);
      var under = weak.l.e <= -0.03 ? 'the model is ' + Math.round(-weak.l.e * 100) + ' points under its price' : '';   // a low-risk leg is only "weak" on price: say that first
      var bits = (weak.s < 2 && under ? [under] : []).concat(why).concat(weak.s >= 2 && under ? [under] : []).slice(0, 3);
      h += '<p>Weakest leg: <b>' + esc(swName(weak.l)) + '</b> ' + am(weak.l.o) + (bits.length ? ' <small>(' + esc(bits.join(' · ')) + ')</small>' : '') + '</p><div class="sw">';
      if(swap) h += '<button type="button" class="go" data-swk="' + esc(swap.k) + '" data-swi="' + swap.i + '">Swap to ' + esc(lnTxt(swap.to)) + ' (' + am(swap.to.o) + ')<br><small>' + decToAm(bookDec) + ' → ' + decToAm(swap.dec) + ' · chance ' + pc(fair) + ' → ' + pc(swap.fair) + '</small></button>';
      if(drop) h += '<button type="button" data-swdrop="' + weak.l.i + '">Drop it<br><small>' + decToAm(bookDec) + ' → ' + decToAm(drop.dec) + ' · chance ' + pc(fair) + ' → ' + pc(drop.fair) + '</small></button>';
      h += '</div>'; }
    else if(fight.length) h += '<p>' + esc(fight[0]) + '</p>';
    if(mine && mine.off && mine.off.length) h += '<p><small>Not on our board, so not in these numbers: ' + esc(mine.off.slice(0, 4).join('; ')) + (mine.off.length > 4 ? ' and ' + (mine.off.length - 4) + ' more' : '') + '.</small></p>';
    h += '<div class="sw"><button type="button" data-swshare="1">Share the verdict</button><a href="/sweep/" style="align-self:center;font-size:12.5px;color:var(--mute)">Sweep another slip</a></div>';
    h += '<p class="fine">The model’s chance for the whole slip, with same-game legs correlated. Information, not betting advice.</p>';
    box.innerHTML = h; box.hidden = false;
    box.dataset.txt = 'BetSweep on my ' + ls.length + '-leg ' + decToAm(priceDec) + ': ' + head + '. ' + pc(fair) + ' to cash, needs ' + pc(need) + '.' + (weak ? ' Weakest leg: ' + swName(weak.l) + '.' : '');
  }
  // 12/4: a slip note's own fix ("Remove them") takes out exactly the legs it names
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('#snotes .ntfix, #flags .ntfix'); if(!b) return;
    String(b.getAttribute('data-ntdrop') || '').split(',').forEach(function(i){ if(i !== '') delete sel[+i]; }); if(st.view === 'list') renderList(); else renderGames(); renderSlip(); });
  document.addEventListener('click', function(e){
    var b = e.target.closest && e.target.closest('#sweepbtn, #sweepv button'); if(!b) return;
    if(b.id === 'sweepbtn'){ sweepOn = !sweepOn; renderSlip(); if(sweepOn){ var v = $('#sweepv'); if(v && v.scrollIntoView) v.scrollIntoView({block: 'nearest'}); } return; }
    if(b.dataset.swk){ var g = GROUPS[b.dataset.swk], i = +b.dataset.swi; if(!g || !g[i]) return; g.forEach(function(x){ delete sel[x.i]; }); sel[g[i].i] = true; pick[b.dataset.swk] = i; renderList(); renderSlip(); return; }
    if(b.dataset.swdrop){ delete sel[+b.dataset.swdrop]; renderList(); renderSlip(); return; }
    if(b.dataset.swshare){ var t = ($('#sweepv') || {dataset: {}}).dataset.txt || 'Sweep my slip on BetSweep', u = 'https://betsweep.co/sweep/';
      if(navigator.share){ navigator.share({text: t, url: u}).catch(function(){}); }
      else if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t + ' ' + u).then(function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Share the verdict'; }, 1500); }, function(){ window.prompt('Copy this', t + ' ' + u); }); }
      else window.prompt('Copy this', t + ' ' + u); }
  });
  // owner 11/5 "bet sizing": quarter Kelly on the model's fair chance vs FanDuel's price, in units (1u = 1% of bankroll), capped at 3u for a
  // single, 2u for two legs, 1u for three or more (the model's % is an estimate; full Kelly on an estimate overbets). Bankroll is optional.
  function stakeRow(p, decO, n){
    var bkr = 0, upc = 1; try { bkr = +localStorage.getItem('bs_bankroll') || 0; upc = +((JSON.parse(localStorage.getItem('bs_bankroll_plan') || 'null') || {}).pct) || 1; } catch(e){}   // owner 11/8: unit size from the /me/ bankroll tracker
    var f = (p * decO - 1) / (decO - 1), cap = n >= 3 ? 1 : n === 2 ? 2 : 3, u = Math.max(0, Math.min(cap, f / 4 * 100));
    var txt = f <= 0 ? 'No bet by the model (negative EV) - fun money only' : (u < 0.1 ? 'Tiny edge - 0.1u at most' : (Math.round(u * 10) / 10) + 'u' + (u >= cap ? ' (capped)' : '') + (bkr ? ' = $' + (bkr * u * upc / 100).toFixed(2) : ''));
    return '<div class="wide stake"><small>Suggested stake · quarter Kelly · 1u = ' + upc + '% of bankroll</small><b style="color:' + (f > 0 ? 'var(--good)' : 'var(--mute)') + '">' + txt + '</b>' +
      '<span>Bankroll $<input type="number" inputmode="decimal" min="0" step="50" id="bkroll" value="' + (bkr || '') + '" placeholder="optional" class="bkin"></span></div>'; }
  document.addEventListener('change', function(ev){ if(ev.target && ev.target.id === 'bkroll'){ try { localStorage.setItem('bs_bankroll', String(Math.max(0, +ev.target.value || 0))); } catch(e){} renderSlip(); } });
  // ---- owner 11/6 scenario explorer ("pick a game ending -> legs and slip reprice"): l.sc = the leg's chance under each of its game's four
  // endings [a by 10+, close & low, shootout, b by 10+] (build_builder.py: the boards' tested script tables, mixed back to the shown %).
  // The slip panel shows the slip's chance under each ending of each of its games; tapping one fixes that ending - every leg of that game
  // in the list shows its chance under it, and the slip reprices.
  var SCN = {};
  function scLab(g, k){ return [g.a + ' by 10+', 'Close, low', 'Shootout', g.b + ' by 10+'][k]; }
  function scLegs(ls, gid, k){ return ls.map(function(l){ var kk = l.g === gid ? k : SCN[l.g]; if(kk == null || !l.sc) return l; var c = Object.assign({}, l); c.p = l.sc[kk]; c._sc = 1; return c; }); }
  // owner 11/6 ("compare FanDuel against the other books"): FanDuel's price 3+ implied points longer than BOTH DraftKings and Hard Rock on the
  // same line = FanDuel is off the market on this leg (usually 20-40 legs a week); 3+ shorter than both = better elsewhere. Logged for grading
  // in data/offmarket-w<W>.json by the price-moves job.
  function omChip(l){ var b = l.bks || {}; if(!b.dk || !b.hr || b.dk.o == null || b.hr.o == null || l.o == null || l.gl) return ''; var ip = function(o){ return o > 0 ? 100 / (o + 100) : -o / (-o + 100); };
    var f = ip(l.o), lo = Math.min(ip(b.dk.o), ip(b.hr.o)), hi = Math.max(ip(b.dk.o), ip(b.hr.o));
    if(f <= lo - 0.03) return '<small class="omc up" title="FanDuel ' + (l.o > 0 ? '+' : '') + l.o + ' vs DraftKings ' + (b.dk.o > 0 ? '+' : '') + b.dk.o + ' and Hard Rock ' + (b.hr.o > 0 ? '+' : '') + b.hr.o + ' on the same line">🏷 FanDuel best by ' + Math.round((lo - f) * 100) + ' pts</small>';
    if(f >= hi + 0.03) return '<small class="omc dn" title="Both DraftKings and Hard Rock pay more on this line">cheaper at ' + (ip(b.dk.o) < ip(b.hr.o) ? 'DraftKings' : 'Hard Rock') + '</small>';
    return ''; }
  function sdChip(l){ var x = l.sd; if(!x || Math.abs(x[0]) < 0.15) return ''; var up = x[0] > 0, u = l.pos === 'QB' ? 'pass yds' : l.pos === 'RB' ? 'rush yds' : 'rec yds';
    return '<small class="sdc' + (up ? ' up' : ' dn') + '" title="' + esc(l.pl) + ' averaged ' + Math.round(x[1]) + ' ' + u + ' against the 3 past opponents most like ' + esc(l.opp) + '\'s defense (' + esc(x[3]) + ') vs ' + Math.round(x[2]) + ' on the season; above his average in ' + (x[4] != null ? x[4] : '?') + ' of those 3 - the Game preview split. Context and tiebreaker, not a projection input.">vs similar D ' + (up ? '+' : '') + Math.round(x[0] * 100) + '%' + (x[4] === 3 ? ' · 3/3' : x[4] === 0 ? ' · 0/3' : '') + '</small>'; }
  function scChip(l){ var k = SCN[l.g]; if(k == null || !l.sc) return ''; var g = games[l.g], d = l.sc[k] - l.p;
    return '<small class="scc' + (d >= 0.02 ? ' up' : d <= -0.02 ? ' dn' : '') + '" title="This leg\'s chance if the game ends ' + esc(scLab(g, k)) + '">if ' + esc(scLab(g, k).toLowerCase()) + ': ' + pc(l.sc[k]) + '</small>'; }
  function scenBlock(ls){
    var gids = []; ls.forEach(function(l){ if(l.sc && gids.indexOf(l.g) < 0 && !started(l.g)) gids.push(l.g); });
    if(!gids.length) return '';
    var h = '<h4>What does this slip need?<small>its chance to hit by how each game ends · tap one to explore it</small></h4>';
    gids.slice(0, 4).forEach(function(gid){
      var g = games[gid], w = (g.probs || []).map(function(x){ return Math.max(0, +x || 0); }), sw = w.reduce(function(a, b){ return a + b; }, 0) || 1, nl = ls.filter(function(l){ return l.g === gid; }).length;
      var rows = [0, 1, 2, 3].map(function(k){ return {k: k, gp: w[k] / sw, sp: joint(scLegs(ls, gid, k))}; });
      var best = rows.reduce(function(a, r){ return r.sp > a.sp ? r : a; }), mx = Math.max(best.sp, 0.01);
      h += '<div class="scg"><div class="sgh"><b>' + esc(g.a) + ' vs ' + esc(g.b) + '</b><small>' + nl + ' leg' + (nl > 1 ? 's' : '') + ' in this game</small></div>' +
        rows.map(function(r){ return '<button type="button" class="scr' + (SCN[gid] === r.k ? ' on' : '') + (r === best ? ' best' : '') + '" data-g="' + esc(gid) + '" data-k="' + r.k + '"><span class="l">' + esc(scLab(g, r.k)) + '<small>' + pc(r.gp) + ' of the time</small></span><span class="b"><i style="width:' + Math.max(2, Math.round(r.sp / mx * 100)) + '%"></i></span><span class="v">' + (r.sp < 0.005 ? '<1%' : pc(r.sp)) + '</span></button>'; }).join('') + '</div>';
    });
    var on = Object.keys(SCN).filter(function(k){ return SCN[k] != null && games[k]; });
    if(on.length){ var pj = joint(scLegs(ls)); h += '<p class="scnote">If ' + on.map(function(gid){ return esc(scLab(games[gid], SCN[gid])); }).join(' and ') + ': this slip hits <b>' + pc(pj) + '</b> (fair ' + toAm(pj) + ') · <button type="button" class="scclr">clear</button></p>'; }
    return h + '<p class="scnote m">Other games as projected. Same-game legs keep about half their pull once the ending is fixed.</p>';
  }
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return;
    var b = t.closest('#scen .scr'); if(b){ var gid = b.getAttribute('data-g'), k = +b.getAttribute('data-k'); if(SCN[gid] === k) delete SCN[gid]; else SCN[gid] = k; renderSlip(); renderList(); return; }
    if(t.closest('#scen .scclr')){ SCN = {}; renderSlip(); renderList(); } });
  // 11/25: each position folder says how many of its players' legs are in the slip; kept right without re-drawing the games
  function pgMarks(){ document.querySelectorAll('#games .pgb[data-pg]').forEach(function(b){ var q = b.dataset.pg.split('|'), ps = q[2], em = b.querySelector('em');
    var n = legs.filter(function(l){ return sel[l.i] && l.g === q[0] && l.tm === q[1] && !isGL(l) && (ps === 'X' ? ['QB', 'RB', 'WR', 'TE'].indexOf(l.pos) < 0 : l.pos === ps); }).length;
    if(n){ if(!em){ em = document.createElement('em'); b.insertBefore(em, b.querySelector('.car')); } em.textContent = n + ' in slip'; } else if(em) em.remove(); }); }
  /* owner 12/1 2:34 PM: one betslip across every sport - see template.html's render(). The NFL legs are priced as before
     (renderSlipNFL); the other sports' legs (sport_slip.py XJS: window.BSX) are listed under them, multiplied into the headline price
     and chance, and put on the FanDuel link. Nothing here can stop the NFL slip from drawing. */
  var XR = null;
  function renderSlip(){ XR = null; renderSlipNFL();
    try { var X = window.BSX; if(!X) return;
      var ls = XR ? XR.ls : [], nN = Object.keys(sel).length, nx = X.count();
      var L = ls.map(function(l){ var k = legKey(l), o = {id: 'nfl|' + k, k: k, sp: 'nfl', n: l.pl, l: isGL(l) ? String(l.ms || '').toLowerCase() : legText(l).slice(l.pl.length + 1), p: l.p, o: am(l.o), bn: 'FanDuel', g: 'nfl|' + l.g, gk: isGL(l) ? String(l.g || '') : l.tm + ' vs ' + l.opp, ko: (games[l.g] || {}).ko || 0};
        if(l.fd && l.fd.m && l.fd.s) o.fd = [String(l.fd.m), String(l.fd.s)]; return o; });
      X.mirror(D.week, nN, L, XR ? XR.dec : null, XR ? XR.fair : null, XR ? XR.same : false);
      $$('.slipbar .n').forEach(function(n){ n.textContent = nN + nx; });
      X.paint({ul: $('#slipLegs'), price: $('#price'), bar: $('.slipbar b'), send: $('#sendfd'), note: $('#fdnote'), others: [$('#senddk'), $('#sendhr')], rerender: renderSlip,
        nfl: {count: nN, priced: L.length === nN, legs: L, dec: XR ? XR.dec : null, fair: XR ? XR.fair : null, same: XR ? XR.same : false}});
    } catch(e){} }
  function renderSlipNFL(){
    pgMarks();
    try { document.dispatchEvent(new CustomEvent('bs-slip')); } catch(e){}   // the menu's Ask BetSweep repaints its "In your slip" buttons (ask.py)
    var scb = $('#scen'); if(!scb){ var tk = $('#take'); if(tk){ scb = document.createElement('div'); scb.id = 'scen'; scb.className = 'scen'; tk.parentNode.insertBefore(scb, tk.nextSibling); } }
    var ls = slipLegs(); var ul = $('#slipLegs');
    if(scb){ try { scb.innerHTML = ls.length ? scenBlock(ls) : ''; } catch(e){ scb.innerHTML = ''; } }
    $$('.slipbar .n').forEach(function(n){ n.textContent = ls.length; });
    if(!ls.length){ ul.innerHTML = '<li class="empty">Tap <b>+ Add</b> on any leg. The slip prices the combination against the model, with same-game legs correlated the way the boards do it.</li>'; $('#price').innerHTML = ''; $('#take').style.display='none'; $('#flags').innerHTML=''; if($('#snotes')){ $('#snotes').innerHTML = ''; $('#snotes').hidden = true; } try { sweepBlock([], 0, 1, []); } catch(e){} $('.slipbar b').textContent = 'Your slip'; $('#tgt').hidden = true; fdButton(ls); dkButton(ls); hrButton(ls); bookNote(ls); save(); if (typeof renderSaved === 'function') renderSaved(); return; }
    ul.innerHTML = ls.map(function(l){ var lad = !isGL(l) && !isTD(l) && l.m !== 'First TD' && ladderOf(l).length > 1, tm2 = isGL(l) ? (l.side || l.tm || '') : l.tm;
      return '<li class="l2"><i class="hm"' + (tm2 ? ' data-hm="' + esc(tm2) + '" role="img" aria-label="' + esc(tm2) + '"' : '') + '></i><div class="t"><b>' + (isGL(l) ? esc(l.pl) : '<a class="pnl" href="/player/' + plSlug(l.pl) + '/">' + esc(l.pl) + '</a>') + ' ' + (isGL(l) ? '<small class="glsrc">' + esc(l.ms) + (l.src === 'fd' ? '' : ' · consensus') + '</small>' : l.m === 'First TD' ? 'first TD scorer' : isTD(l) ? 'anytime TD' : esc(lms(l)) + (lad ? '' : ' ' + lnTxt(l))) + riskTag(l) + flagMark(l) + '</b>'
        + (lad ? '<span class="ln2">' + fader(l, 'sl') + '</span>' : '')
        + '<small>' + (started(l.g) ? '<em class="stx">Game started</em> · ' : '') + esc(l.tm) + ' vs ' + esc(l.opp) + (l.nm ? ' · <b class="nmr">no model read</b> · book ' + pc(l.bk) : ' · model ' + pc(l.p) + ' vs book ' + pc(l.bk) + ' · <i class="e ' + (l.e>=0?'up':'dn') + '">' + (l.e>=0?'+':'') + (l.e*100).toFixed(1) + '</i>') + '</small></div>'
        + '<em class="o2">' + (l.src === 'cons' ? 'Mkt ' : '') + am(l.o) + '</em><button class="x" type="button" data-i="' + l.i + '" aria-label="remove">✕</button>' + whyBlock(l) + '</li>'; }).join('');
    var bls = bookLegs(ls), implied = ls.length - bls.length;
    var sp = slipPrice(ls), bookDec = sp.d, bookP = 1/bookDec;
    var ind = ls.reduce(function(a,l){ return a*l.p; }, 1), fair = joint(ls);
    var ev = fair*bookDec - 1;
    var sameGame = {}; ls.forEach(function(l){ sameGame[l.g] = (sameGame[l.g]||0) + 1; }); var sgp = Object.keys(sameGame).filter(function(g){ return sameGame[g] > 1; });
    var __pm =
      '<div><small>FanDuel price</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + decToAm(bookDec) + '</b><span>' + (sp.quoted ? 'the price you typed · our estimate was ≈ ' + decToAm(sp.est) : sp.same ? 'same-game estimate' + (sp.rng ? ' · likely ' + decToAm(sp.rng[0]) + ' to ' + decToAm(sp.rng[1]) + ' (four in five slips this long landed that close)' : '') + ' · legs multiply to ' + decToAm(sp.mult) : 'legs multiplied') + (implied ? ' (implied anytime TD not counted)' : '') + ' · implies ' + pc(bookP) + '</span></div>' +
      '<div><small>Model fair</small><b>' + toAm(fair) + '</b><span>' + pc(fair) + ' to hit' + (Math.abs(fair-ind) > 0.002 ? ' · ' + pc(ind) + ' if independent' : '') + '</span></div>' +
      '<div><small>Edge</small><b class="e ' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + ' pts</b></div>' +
      '<div><small>EV per $1</small><b class="e ' + (ev>=0?'up':'dn') + '">' + (ev>=0?'+$':'−$') + Math.abs(ev).toFixed(2) + '</b></div>' +
      '<div class="wide"><small>Payout on $10 at ' + (sp.same && !sp.quoted ? 'about that price' : 'the FanDuel price') + '</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + '$' + (10*bookDec).toFixed(2) + '</b></div>' +
      (sp.same && !sp.quoted ? '<div class="wide sgwhy"><small>Why not the legs multiplied</small><span>' + esc(sgWhy()) + ' Check the quote on FanDuel before you bet.</span></div>' : '') +
      (sp.same ? '<div class="wide sgq"><small>' + (sp.quoted ? 'Using FanDuel\'s price for this slip' : 'Type FanDuel\'s price for this slip') + '</small><span class="sgqr"><button type="button" id="sgqSign" data-s="' + (sp.quoted < 0 ? '-' : '+') + '" aria-label="' + (sp.quoted < 0 ? 'Minus price - tap for plus' : 'Plus price - tap for minus') + '">' + (sp.quoted < 0 ? '\u2212' : '+') + '</button><input id="sgq" type="text" inputmode="numeric" autocomplete="off" maxlength="7" placeholder="' + String(decToAm(sp.quoted ? sp.est : bookDec)).replace(/^[+-]/, '') + '" value="' + (sp.quoted ? Math.abs(sp.quoted) : '') + '" aria-label="FanDuel\'s price for this exact slip"><button type="button" id="sgqGo">' + (sp.quoted ? 'Update' : 'Use it') + '</button>' + (sp.quoted ? '<button type="button" id="sgqClr">Back to the estimate</button>' : '') + '</span></div>' : '') + stakeRow(fair, bookDec, ls.length) + bookRow(ls, sp.mult);
    // owner 11/28 9:12 PM: the slip looks like the betslip sheet on every page - two tiles up top (the price, the model's chance); the full
    // table (fair odds, edge, EV, payout, the same-game note and the typed FanDuel quote) folds under "More numbers"
    $('#price').innerHTML = '<div><small>FanDuel price</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + decToAm(bookDec) + '</b><span>' + (sp.quoted ? 'the price you typed · our estimate was ≈ ' + decToAm(sp.est) : sp.same ? 'same-game estimate · legs multiply to ' + decToAm(sp.mult) : ls.length === 1 ? 'this leg' : 'legs multiplied') + '</span></div>'
      + '<div><small>Model</small><b>' + pc(fair) + '</b><span>to hit · fair ' + toAm(fair) + ' · edge <i class="e ' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + '</i></span></div>';
    var __pmb = $('#priceMore'); if(__pmb) __pmb.innerHTML = __pm;
    $('#take').style.display = ''; $('#take').innerHTML = 'Take it at <b>' + toAm(fair*0.95) + '</b> or better' + (sgp.length ? ' — it has same-game legs, so compare that number to FanDuel\'s same-game quote, not the multiplied price.' : '.');
    // 12/4 (brief #9: "plainer conflict explanations"): every slip note is written twice. The old line stays in `flags` - the Sweep
    // verdict and the "cannot win" banner read those words - and a plain one goes in `notes` with its kind: fix (the slip cannot win, or
    // cannot be placed, as it stands - with a button that does the fix where there is only one), fight (legs that work against each
    // other), risk (legs that fall together) and info (how it is priced). Fix, fight and risk notes show under the legs; info stays
    // under "More numbers".
    var flags = [], notes = [];
    function note(k, raw, plain, fix){ flags.push(raw); notes.push({k: k, t: plain, fix: fix || null}); }
    function nm(a){ return a.length <= 1 ? (a[0] || '') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }
    function legWord(n){ return n === 1 ? 'leg' : 'legs'; }
    function un(a){ return a.filter(function(x, i){ return a.indexOf(x) === i; }); }   // a player named once, however many of his legs
    if(sgp.length) note('info', sgp.length + ' game' + (sgp.length>1?'s':'') + ' with multiple legs (correlation priced in)',
      (sgp.length > 1 ? sgp.length + ' games have' : 'One game has') + ' more than one leg. The chance above already allows for how legs from the same game rise and fall together.');
    // 12/5: a price-only leg's "chance" is FanDuel's own price, so the slip's model number says nothing for or against it
    var nmP = un(ls.filter(function(l){ return l.nm; }).map(function(l){ return l.pl; }));
    if(nmP.length) note('read', 'no model read: ' + nmP.join(', '), nm(nmP) + (nmP.length > 1 ? ' have' : ' has') + ' no model read, so the model chance above counts FanDuel\'s own price for ' + (nmP.length > 1 ? 'those legs' : 'that leg') + ' - it says nothing for or against ' + (nmP.length > 1 ? 'them' : 'it') + '. Play ' + (nmP.length > 1 ? 'them' : 'it') + ' on the opportunity.');
    var pls = {}; ls.forEach(function(l){ pls[l.pl] = (pls[l.pl]||0)+1; }); var dupe = Object.keys(pls).filter(function(p){ return pls[p] > 1; });
    if(dupe.length) note('risk', 'same player twice: ' + dupe.join(', '), nm(dupe) + (dupe.length > 1 ? ' are each' : ' is') + ' in this slip more than once. One quiet game from ' + (dupe.length > 1 ? 'either' : 'him') + ' loses every one of those legs.');
    // owner 11/15 (legs that fail together): the quarterback's passing legs and his pass catchers' receiving legs are one bet on that
    // passing game (keep in step with sweep.dependence), and the correlation matrix says how many separate bets the slip really is
    // owner 11/15 (show the real hit rate for the price): l.hp = what graded legs at this price in this market have hit, nudged by the model
    if(ls.length >= 2 && ls.every(function(l){ return l.hp || isGL(l); })){ var hj = 1, mj = 1, hs = []; ls.forEach(function(l){ var h = l.hp || l.p || 0.5; hj *= h; mj *= (l.p || h); if(!isGL(l)) hs.push(Math.round(h * 100) + '%'); });
      if(hs.length && mj - hj >= 0.02) note('risk', 'reality check: legs at these prices have hit about ' + hs.join(', ') + ', so this slip is roughly ' + Math.round(hj * 100) + '% to cash before any same-game link (the model alone multiplies to ' + Math.round(mj * 100) + '%)',
        'History check: legs at these prices have hit about ' + nm(hs) + ' of the time. At those rates this slip cashes about ' + Math.round(hj * 100) + '% of the time, less than the ' + Math.round(mj * 100) + '% the model\'s own numbers multiply to (before any same-game link).'); }
    var PASSM = {'Passing Yards':1, 'Receiving Yards':1, 'Receptions':1, 'Longest Reception':1, 'Passing TDs':1, 'Completions':1}, pg = {};
    ls.forEach(function(l){ if(isGL(l) || l.u || !PASSM[l.m] || !l.tm) return; (pg[l.tm] = pg[l.tm] || []).push(l); });
    Object.keys(pg).forEach(function(tm){ var x = pg[tm]; if(ls.length < 3 || x.length < 2 || !(x.length >= 3 || x.length * 2 > ls.length)) return;
      var qb = legs.filter(function(q){ return q.tm === tm && q.pos === 'QB' && q.m === 'Passing Yards'; })[0];
      note('risk', x.length + ' of ' + ls.length + ' legs need ' + tm + '\'s passing game: one bad day from ' + (qb ? qb.pl : 'the quarterback') + ' sinks them together',
        x.length + ' of your ' + ls.length + ' legs need ' + tm + '\'s passing game to work. If ' + (qb ? qb.pl : 'the quarterback') + ' has a bad day, they all lose at once.'); });
    if(ls.length >= 3){ var tot = 0; for(var ci = 0; ci < ls.length; ci++) for(var cj = 0; cj < ls.length; cj++) tot += ci === cj ? 1 : Math.max(0, corr(ls[ci], ls[cj]));
      var neff = ls.length * ls.length / tot; if(neff <= ls.length - 0.8) note('risk', 'these ' + ls.length + ' legs move together enough to act like about ' + neff.toFixed(1) + ' separate bets, so they will tend to win or lose as a group',
        'These ' + ls.length + ' legs tend to win or lose as a group - the slip behaves more like ' + neff.toFixed(1) + ' separate bets than ' + ls.length + '.'); }
    var hiR = ls.filter(function(l){ return !isGL(l) && riskScore(l) >= 4; });
    if(hiR.length) note('risk', hiR.length + ' high-risk leg' + (hiR.length>1?'s':'') + ' (' + hiR.map(function(l){ return l.pl; }).join(', ') + ')',
      nm(un(hiR.map(function(l){ return l.pl; }))) + (un(hiR.map(function(l){ return l.pl; })).length > 1 ? ' are' : ' is') + ' rated high risk - tap the leg\'s ⚠ to see why, or swap to a safer line.');
    var warned = ls.filter(function(l){ return l.w; });
    if(warned.length) note('info', warned.length + ' leg' + (warned.length>1?'s':'') + ' carr' + (warned.length>1?'y':'ies') + ' a model warning',
      warned.length + ' ' + legWord(warned.length) + ' carr' + (warned.length > 1 ? 'y' : 'ies') + ' a model warning (' + nm(un(warned.map(function(l){ return l.pl; }))) + ') - tap the ⚠ beside ' + (warned.length > 1 ? 'each' : 'it') + ' to read it.');
    // owner 11/6 (parlay size): graded Weeks 6-8, legs at -130 or shorter returned about -9% each, and -8% to -23% even with a model edge -
    // a favorite adds price cost to a parlay, not safety. (owner 11/10: "I want the -300/200 slips" - the note keeps the graded fact and ends with
    // the house bar from /how/ instead of telling people off the format the site posts)
    // owner 11/6 (Ravens TNF): 2+ legs that need the same likely blowout loser to show up are one bet on that offense
    var bxt = {}; ls.forEach(function(l){ var g = games[l.g]; if(!g || !l.sc || !g.probs || (isGL(l) && l.m === 'Total')) return; var sw = g.probs.reduce(function(x, y){ return x + (+y || 0); }, 0) || 1;
      var kt = l.tm === g.a ? 3 : l.tm === g.b ? 0 : -1; if(kt < 0) return; if((+g.probs[kt] || 0) / sw >= 0.35 && l.sc[kt] <= l.p - 0.10){ var key = l.tm + '|' + l.g; (bxt[key] = bxt[key] || {tm: l.tm, opp: kt === 3 ? g.b : g.a, pr: (+g.probs[kt] || 0) / sw, n: 0}).n++; } });
    Object.keys(bxt).forEach(function(k){ var x = bxt[k]; if(x.n >= 2) note('fight', x.n + ' legs need ' + x.tm + '\'s offense to show up, and ' + x.opp + ' wins by 10+ ' + Math.round(x.pr * 100) + '% of the time - in that game they all lose together (see "What does this slip need?")',
      x.n + ' legs need ' + x.tm + '\'s offense to show up, but the model has ' + x.opp + ' winning by 10+ in ' + Math.round(x.pr * 100) + '% of its games. In that game all ' + x.n + ' lose together.'); });
    var fav = ls.filter(function(l){ return !isGL(l) && l.o != null && l.o <= -130; });
    if(fav.length >= 2) note('info', fav.length + ' legs at -130 or shorter: __FAV_TXT__. Keep the ones where matchup, projection and game script all agree',
      fav.length + ' legs are priced -130 or shorter. Short prices add cost, not safety: __FAV_TXT__. Keep the ones where matchup, projection and game script all agree.');
    var neg = ls.filter(function(l){ return l.e < 0; });
    if(neg.length) note('info', neg.length + ' leg' + (neg.length>1?'s':'') + ' priced worse than the model',
      'FanDuel pays less than the model thinks ' + (neg.length > 1 ? 'these ' + neg.length + ' legs are' : 'this leg is') + ' worth: ' + nm(un(neg.map(function(l){ return l.pl; }))) + '.');
    var mixG = {}; ls.forEach(function(l){ mixG[l.g] = mixG[l.g] || {gl:0, pr:0}; mixG[l.g][isGL(l) ? 'gl' : 'pr']++; });
    if(Object.keys(mixG).some(function(g){ return mixG[g].gl && mixG[g].pr; })) note('info', 'game lines and player legs from the same game are priced together: the model uses how each stat moves with the margin and the total (e.g. QB passing yards rise with the total, RB rushing yards with a lead)',
      'A game line and player legs from the same game are priced together - a quarterback\'s yards rise with the total, a back\'s rushing yards with a lead.');
    ls.forEach(function(x){ if(x.m === 'Moneyline' && ls.some(function(y){ return y.m === 'Spread' && y.g === x.g && y.tm === x.tm; })) note('fight', x.pl + ' and his spread overlap (a cover usually means a win) - the model prices that, but the multiplied FanDuel price overstates the payout; the FanDuel SGP quote will be much shorter',
      x.pl + ' and the same team\'s spread nearly always win together, so they add little chance. FanDuel\'s same-game price will be much shorter than the legs multiplied.'); });
    // owner 10/26 (Javonte Williams 2+ rec on MNF: Dallas led all night, he ran 20+ times and caught nothing): backs catch fewer passes when their
    // team is ahead (2019-26 nflverse: RB1 -0.4 receptions, +2 carries when leading by 10+), so a back's receptions leg works against legs that need his team ahead
    ls.forEach(function(x){ if(x.pos !== 'RB' || (x.m !== 'Receptions' && x.m !== 'Receiving Yards')) return;
      var win = ls.filter(function(y){ return y.g === x.g && y.tm === x.tm && (y.m === 'Moneyline' || y.m === 'Spread'); });
      var rush = ls.filter(function(y){ return y.pl === x.pl && (y.m === 'Rushing Yards' || y.m === 'Rush Attempts'); });
      if(win.length) note('fight', x.pl + ' ' + x.ms.toLowerCase() + ' works against ' + win.map(function(y){ return y.pl; }).join(' / ') + ': when ' + x.tm + ' gets ahead, backs run more and catch less - consider his rushing line instead',
        x.pl + '\'s ' + (x.m === 'Receptions' ? 'catches' : 'receiving yards') + ' leg works against ' + nm(un(win.map(function(y){ return y.pl; }))) + ': when ' + x.tm + ' gets ahead, backs run more and catch less. His rushing line fits this slip better.');
      if(rush.length) note('fight', x.pl + ' rushing and receiving legs pull in opposite directions (big rushing games come with a lead, when backs catch less) - pick one',
        x.pl + '\'s rushing and receiving legs pull against each other: his big rushing games come with a lead, when backs catch less. Keep one.'); });
    var gm = {}; ls.forEach(function(x){ if(x.m === 'Total'){ gm[x.g] = gm[x.g] || {}; gm[x.g][x.gl.side] = 1; } });
    if(Object.keys(gm).some(function(g){ return gm[g].OVER && gm[g].UNDER; })) note('fix', 'over and under on the same game can never both hit', 'This slip has the over and the under on the same game. Only one of them can hit, so the slip cannot win - remove one.');
    var cons = ls.filter(function(l){ return l.src === 'cons'; });
    if(cons.length) note('info', cons.length + ' game line' + (cons.length>1?'s are':' is') + ' priced off the consensus market, not FanDuel, and cannot be sent to FanDuel - add ' + (cons.length>1?'them':'it') + ' by hand at FanDuel\'s number',
      nm(un(cons.map(function(l){ return l.pl; }))) + ' ' + (cons.length > 1 ? 'are' : 'is') + ' priced off the wider market, not FanDuel, so ' + (cons.length > 1 ? 'they' : 'it') + ' won\'t load into the FanDuel slip - add ' + (cons.length > 1 ? 'them' : 'it') + ' by hand.');
    var gone = ls.filter(function(l){ return started(l.g); });
    if(gone.length){ flags.unshift(gone.length + ' leg' + (gone.length>1?'s are':' is') + ' from a game that already kicked off - FanDuel will not take ' + (gone.length>1?'them':'it') + ', so ' + (gone.length>1?'they are':'it is') + ' left out of the FanDuel slip; remove ' + (gone.length>1?'them':'it'));
      notes.unshift({k: 'fix', t: nm(un(gone.map(function(l){ return l.pl; }))) + (gone.length > 1 ? '\'s games have' : '\'s game has') + ' already kicked off. FanDuel won\'t take ' + (gone.length > 1 ? 'those legs' : 'that leg') + ', so ' + (gone.length > 1 ? 'they are' : 'it is') + ' left out of the FanDuel link.',
        fix: {drop: gone.map(function(l){ return l.i; }), label: 'Remove ' + (gone.length > 1 ? 'them' : 'it')}}); }
    var fg = {}; ls.forEach(function(l){ if(l.m === 'First TD') fg[l.g] = (fg[l.g]||0)+1; });
    if(Object.keys(fg).some(function(g){ return fg[g] > 1; })) note('fix', 'two First TD legs in the same game can never both hit - the slip is dead as built', 'Two first-TD legs in the same game - only one player can score first, so the slip cannot win. Remove one.');
    ls.forEach(function(l){ var a = ls.filter(function(x){ return x.m === 'Anytime TD' && x.pl === l.pl; })[0]; if(l.m === 'First TD' && a) note('fix', l.pl + ' first TD already implies his anytime TD - it adds nothing to the model chance and FanDuel will not pay for it, so it is left out of the price; remove it',
      l.pl + '\'s first TD already means he scores, so his anytime TD adds nothing - and FanDuel won\'t pay for both.', {drop: [a.i], label: 'Remove his anytime TD'}); });
    if(ls.some(function(l){ return l.m === 'First TD'; }) && !flags.some(function(f){ return f.indexOf('never both') >= 0; })) note('info', 'First TD is a high-variance market: the model treats it as independent of the other legs except the rules above',
      'First TD is a long shot by nature: the model prices it on its own, apart from the other legs.');
    if(flags.some(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; })){ $('#take').innerHTML = '<b>This slip cannot win as built</b> - see the warning below.'; }
    var NH = {fix: 'Fix before you bet', fight: 'Legs working against each other', risk: 'Legs that fall together', read: 'No model read', info: 'Worth knowing'};
    function noteGroups(ks){ return ks.map(function(k){ var x = notes.filter(function(n){ return n.k === k; }); if(!x.length) return '';
      return '<div class="nt ' + k + '"><b>' + NH[k] + '</b><ul>' + x.map(function(n){ return '<li>' + esc(n.t) + (n.fix ? '<br><button type="button" class="ntfix" data-ntdrop="' + n.fix.drop.join(',') + '">' + esc(n.fix.label) + '</button>' : '') + '</li>'; }).join('') + '</ul></div>'; }).join(''); }
    var sn = $('#snotes'); if(sn){ var top = noteGroups(['fix', 'fight', 'risk', 'read']); sn.innerHTML = top; sn.hidden = !top; }
    $('#flags').innerHTML = noteGroups(sn ? ['info'] : ['fix', 'fight', 'risk', 'read', 'info']);
    try { sweepBlock(ls, fair, bookDec, flags); } catch(e){ var _sv = $('#sweepv'); if(_sv) _sv.hidden = true; }
    $('.slipbar b').textContent = ls.length + ' leg' + (ls.length>1?'s':'') + ' · FD ' + (sp.same && !sp.quoted ? '≈' : '') + decToAm(bookDec) + ' · fair ' + toAm(fair);
    XR = {ls: ls, dec: bookDec, fair: fair, same: sp.same && !sp.quoted};
    fdButton(ls); dkButton(ls); hrButton(ls); bookNote(ls); syncTarget(ls, sp.mult, sp.same);
    save(); if (typeof renderSaved === 'function') renderSaved();
  }
  function bookRow(ls, fdDec){ var dk = bookParlay(ls, 'dk'), hr = bookParlay(ls, 'hr'); if (dk == null && hr == null) return '';
    var rows = [['FanDuel', fdDec]]; if (dk != null) rows.push(['DraftKings', dk]); if (hr != null) rows.push(['Hard Rock', hr]); var best = rows.reduce(function(b, r){ return r[1] > b[1] ? r : b; });
    return '<div class="wide books3"><small>Same slip at each book (legs multiplied; SGP quotes differ)</small>' + rows.map(function(r){ var sub = (r[0] === 'DraftKings' && bookSubbed(ls, 'dk')) || (r[0] === 'Hard Rock' && bookSubbed(ls, 'hr')); return '<span class="' + (r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' <b>' + (sub ? '≈' : '') + decToAm(r[1]) + '</b></span>'; }).join('') + (dk == null && ls.length ? '<i>DraftKings: not every leg priced</i>' : '') + (bookSubbed(ls, 'dk') || bookSubbed(ls, 'hr') ? '<i>≈ uses that book\'s nearest line for a leg it doesn\'t post</i>' : '') + '</div>'; }
  function dkButton(ls){ var a = $('#senddk'); if(!a) return; var url = ls.length ? dkUrl(ls.filter(function(l){ return !started(l.g); })) : null; if (!url || ls.some(function(l){ return started(l.g); })){ a.style.display = ls.length && ls.some(function(l){ return bookPick(l, 'dk'); }) ? '' : 'none'; a.setAttribute('aria-disabled', 'true'); a.href = '#'; a.title = 'DraftKings does not price every leg in this slip'; return; } a.style.display = ''; a.removeAttribute('aria-disabled'); a.href = url; a.title = 'Opens DraftKings with these ' + ls.length + ' legs on the betslip'; }
  function hrButton(ls){ var a = $('#sendhr'); if(!a) return; var url = ls.length && !ls.some(function(l){ return started(l.g); }) ? hrUrl(ls) : null; if (!url){ a.style.display = ls.length && ls.some(function(l){ return bookPick(l, 'hr'); }) ? '' : 'none'; a.setAttribute('aria-disabled', 'true'); a.href = '#'; a.title = 'Hard Rock does not price every leg in this slip'; return; } a.style.display = ''; a.removeAttribute('aria-disabled'); a.href = url; a.title = 'Opens Hard Rock Bet with these ' + ls.length + ' legs on the betslip'; }
  /*SLIPLINK<*/
  function fdUrl(ls){
    var ok = ls.filter(function(l){ return l.fd && l.fd.m && l.fd.s && !started(l.g); });
    if(!ok.length) return null;
    if(ok.length === 1 && ok[0].fd.u) return ok[0].fd.u;
    return 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd.m) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd.s); }).join('&');
  }
  /*>SLIPLINK*/
  function fdButton(ls){
    var a = $('#sendfd'), note = $('#fdnote'); if(!a) return;
    var missing = ls.filter(function(l){ return !(l.fd && l.fd.m && l.fd.s); });
    var url = fdUrl(ls);
    if(!D.nlink){ a.style.display = 'none'; note.textContent = ''; return; }
    a.style.display = '';
    if(!url){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; note.textContent = ls.length ? 'FanDuel IDs are not available for these legs yet.' : ''; return; }
    a.removeAttribute('aria-disabled'); a.href = url;
    note.textContent = 'Opens the FanDuel app or site with ' + (ls.length - missing.length) + ' of ' + ls.length + ' leg' + (ls.length>1?'s':'') + ' in your betslip at FanDuel\'s current price' + (missing.length ? ' (' + missing.map(function(l){ return l.pl; }).join(', ') + ' not linkable — add by hand)' : '') + '. Set your stake there.';
  }
  // ---- target-price fader: choose one rung per ladder so the slip's FanDuel price lands near the target ----
  var TGT = {min: 1, max: 1, busy: false};
  function slipGroups(){
    var ls = slipLegs(); return ls.map(function(l){ var g = ladderOf(l); if(!(g && g.length > 1 && l.m !== 'Anytime TD')) return [l];
      var c = st.clean ? g.filter(function(x){ return !x.w || sel[x.i]; }) : g; return c.length > 1 ? c : g; });
  }
  function priceRange(){
    var gs = slipGroups(); var lo = 1, hi = 1;
    gs.forEach(function(g){ var ds = g.map(function(l){ return dec(l.o); }); lo *= Math.min.apply(null, ds); hi *= Math.max.apply(null, ds); });
    return [lo, hi];
  }
  function sliderToDec(v){ return Math.exp(Math.log(TGT.min) + (v/1000) * (Math.log(TGT.max) - Math.log(TGT.min))); }
  function decToSlider(d){ return Math.round(1000 * (Math.log(d) - Math.log(TGT.min)) / Math.max(1e-9, Math.log(TGT.max) - Math.log(TGT.min))); }
  // 12/5 (owner 10:13 AM, a 13-leg slip: "When I adjust the slider, the betslip freezes and doesn't work"): the search tried every mix of
  // rungs, 8 a ladder - 8^13 is 550 billion slips, so past about 8 legs the page never came back. It now takes the legs one at a time and
  // keeps, for each price step (0.3% apart in log price), only the mix with the best edge that reaches it: at most a few hundred thousand
  // sums at 13 legs. Every rung counts now (the 8-rung cap also kept the slider's own "longest" end out of reach). Same rule as before: the
  // price nearest the target wins; within 8% of it, the best edge. TGT_STEP and slipSearch are window-visible for tests/target_slider.py.
  var TGT_STEP = 0.003;
  function slipSearch(gs, targetDec){
    var lt = Math.log(targetDec), states = new Map(); states.set(0, {ld: 0, ev: 0, p: null});
    gs.forEach(function(g){
      var rungs = g.map(function(l){ return {l: l, lg: Math.log(dec(l.o)), e: l.e || 0}; }).filter(function(r){ return isFinite(r.lg); });
      if(!rungs.length) rungs = [{l: g[0], lg: 0, e: 0}];   // a leg with no price stays in the slip and leaves the total alone
      var nx = new Map();
      states.forEach(function(s){ rungs.forEach(function(r){ var ld = s.ld + r.lg, ev = s.ev + r.e, b = Math.round(ld / TGT_STEP), cur = nx.get(b);
        if(!cur || ev > cur.ev) nx.set(b, {ld: ld, ev: ev, p: {l: r.l, up: s.p}}); }); });
      states = nx;
    });
    var best = null;
    states.forEach(function(s){ var dist = Math.abs(s.ld - lt), score = (dist <= 0.08 ? 0 : dist) * 10 - s.ev;   // inside the band: pure edge; outside: distance dominates
      if(!best || score < best.score) best = {score: score, s: s}; });
    if(!best) return null;
    var chosen = []; for(var p = best.s.p; p; p = p.up) chosen.unshift(p.l);
    return {chosen: chosen, dec: Math.exp(best.s.ld), states: states.size};
  }
  window.__bsSlipSearch = function(t){ var gs = slipGroups(); return gs.length ? slipSearch(gs, t) : null; };
  window.__bsSlipGroups = function(){ return slipGroups(); };
  function retarget(targetDec){
    var gs = slipGroups(); if(!gs.length) return;
    var best = slipSearch(gs, targetDec);
    if(!best) return;
    sel = {}; best.chosen.forEach(function(l){ sel[l.i] = true; var g = ladderOf(l); if(g && g.length > 1) pick[l.pl + '|' + l.m] = g.indexOf(l); });
    TGT.busy = true; renderList(); renderSlip(); TGT.busy = false;
  }
  function syncTarget(ls, bookDec, same){
    var box = $('#tgt'); if(!box) return;
    var lab = box.querySelector('.row span'); if(lab) lab.textContent = same ? 'Target price (legs multiplied)' : 'Target FanDuel price';
    var fadeable = ls.some(function(l){ var g = ladderOf(l); return g && g.length > 1 && l.m !== 'Anytime TD'; });
    if(!ls.length || !fadeable){ box.hidden = true; return; }
    box.hidden = false; var r = priceRange(); TGT.min = r[0]; TGT.max = r[1];
    $('#tgtMin').textContent = 'safest ' + decToAm(TGT.min); $('#tgtMax').textContent = 'longest ' + decToAm(TGT.max);
    $('#tgtVal').textContent = decToAm(bookDec);
    if(!TGT.busy) $('#tgtRange').value = decToSlider(bookDec);
  }
  // owner 10/29 ("everything needs to be way more fluid"): + Add / In slip no longer rebuilds the whole list (80 cards of innerHTML per tap,
  // which dropped the scroll position and stalled the tap on phones). syncSel flips just the buttons for that leg wherever it is on the page.
  function syncSel(i){ var on = !!sel[i], lab = on ? 'In slip \u2713' : '+ Add';
    $$('[data-i="' + i + '"]').forEach(function(el){
      if(el.classList.contains('glb')){ el.classList.toggle('in', on); return; }
      $$('button', el).forEach(function(b){ if(b.closest('[data-i]') !== el || b.disabled) return; var t = b.textContent.trim(); if(t === '+ Add' || t.indexOf('In slip') === 0){ b.classList.toggle('in', on); b.textContent = lab; } });
    }); }
  // ---- Ask BetSweep (owner 11/5) lived here as a box above the grid. Owner 11/11 12:15 AM: "Can ask betsweep just be on the Menu? ... it doesn't
  // have to be actually on any page itself" - it is in the site menu on every page now (ask.py). On this page it reads this board (window.__BS)
  // and adds to this slip through the three hooks below, so a leg added from the menu lands in the slip without a reload.
  window.bsSlipToggle = function(k){ var i = KEYIDX[k]; if(i == null) return null; var was = !!sel[i]; toggle(i); return was === !!sel[i] ? null : !!sel[i]; };   // true = now in, false = out, null = refused
  window.bsSlipHas = function(k){ var i = KEYIDX[k]; return i != null && !!sel[i]; };
  window.bsSlipCount = function(){ return Object.keys(sel).length; };
  // ---- best legs near -110 (owner 11/11 8:28 AM): the Beat the model list as a strip above the grid. D.sug = [slip key, pos, [[stat, off, def], ...]]
  (function(){ var S = D.sug || [], grid = document.querySelector('.grid'); if(!S.length || !grid) return;
    var side = 'over', pos = '', box = document.createElement('section'); box.className = 'bq'; box.id = 'bq';
    box.innerHTML = '<div class="bqh"><b>Best legs near -110</b><small>the model\'s most likely first · swipe</small></div><div class="bqf" role="group" aria-label="Filter the best legs"><button type="button" data-side="over" class="on">Overs</button><button type="button" data-side="under">Unders</button><i></i><button type="button" data-pos="" class="on">All</button><button type="button" data-pos="QB">QB</button><button type="button" data-pos="RB">RB</button><button type="button" data-pos="WR">WR</button><button type="button" data-pos="TE">TE</button></div><div class="bql" id="bql"></div>';
    grid.parentNode.insertBefore(box, grid); var ul = box.querySelector('#bql');
    function out(l){ try { var v = window.BSRisk && BSRisk.verdict ? BSRisk.verdict(l.pl, l.m) : null; return !!(v && v.level === 'block'); } catch(e){ return false; } }
    function cardHtml(s){ var i = KEYIDX[s[0]], l = i == null ? null : legs[i]; if(!l || started(l.g) || out(l) || (!!l.u) !== (side === 'under') || (pos && s[1] !== pos)) return '';
        var g = games[l.g] || {}, on = !!sel[i];
        var mu = s[2].map(function(m){ return '<span class="mup" title="' + esc(l.tm) + ' ' + s[1] + 's rank #' + m[1] + ' in ' + esc(m[0]) + ' produced; ' + esc(l.opp) + ' ranks #' + m[2] + ' allowed to ' + s[1] + 's"><i style="background:' + rankColor(l.u ? 33 - m[1] : m[1]) + '">' + esc(l.tm) + ' ' + s[1] + 's #' + m[1] + '</i><b>vs</b><i style="background:' + rankColor(l.u ? 33 - m[2] : m[2]) + '">' + esc(l.opp) + ' def #' + m[2] + '</i></span><em>' + esc(m[0]) + '</em>'; }).join('');
        return '<div class="bqc' + (on ? ' on' : '') + '"><div class="t"><b>' + hmI(l.tm) + esc(l.pl) + '<i>' + s[1] + '</i></b><strong>' + pc(l.p) + '</strong></div><small>' + esc(isTD(l) ? l.ms : l.ms + ' ' + lnTxt(l)) + ' · ' + am(l.o) + '</small><small>' + esc(l.tm) + ' v ' + esc(l.opp) + (g.kick ? ' · ' + esc(g.kick) : '') + '</small>' + h5(l) + '<div class="mu">' + mu + '</div><button type="button" data-i="' + i + '" aria-pressed="' + on + '">' + (on ? 'In slip \u2713' : '+ Add to parlay') + '</button></div>'; }
    function flip(c){ var b = c.querySelector('button[data-i]'), on = !!(b && sel[+b.getAttribute('data-i')]); if(!b || c.classList.contains('on') === on) return;
      c.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.textContent = on ? 'In slip \u2713' : '+ Add to parlay'; }
    /* 11/28: the strip is a sideways scroller with two cards in sight, yet all of them (about 150, each with bars, logos and pills) were
       built in one go: a quarter of the page's work at load, and most of a second on a phone after a tap on a filter. The first cards
       are drawn at once and the rest a batch at a time straight after (the list is aria-busy until the last batch); a batch checks the
       slip again as it lands. paint(true) draws everything in one go and keeps the scroll place - for a strip redrawn under the reader. */
    var FIRST = 6, BATCH = 24, job = 0;
    /* owner 12/3 12:28 AM ("When I press a prop like TD or pass yards or whatever. Can you make it so that the best legs also get
       filtered?"): with a market picked in the "Bet by market" row the strip shows that market only. The week's own list (D.sug) holds
       about 135 legs and few touchdowns or rushing overs, so the strip builds its list for the market from every leg in it, by the same
       rules: one line a player, the rung priced nearest -110, the model 50% or better, the model's most likely first. A touchdown leg has
       one price and is rarely near -110, so for TDs it is every player's leg in the chosen TD market (Anytime / First / 2+ / 3+), the
       model's most likely scorers first, no 50% floor. Over / Under and the position buttons still apply; TDs have no unders. The
       matchup pills are the week list's own when the leg is on it, else the leg's own season ranks (the pill the game cards show). */
    var SUGMU = {}; S.forEach(function(r){ SUGMU[r[0]] = r[2]; });
    function imp(o){ return o < 0 ? -o / (-o + 100) : 100 / (o + 100); }
    function mkTarget(){ if(typeof MKF === 'undefined' || !MKF) return null; if(MKF === 'TD') return side === 'under' ? '' : MKTD; return side === 'under' ? 'Under ' + MKF : MKF; }
    var MKLOW = false;
    function mkList(){ MKLOW = false; var m = mkTarget(); if(m === null) return S; if(!m) return [];
      var best = {};
      legs.forEach(function(l){ if(l.nm || l.m !== m || isGL(l) || started(l.g) || (l.gd || '').indexOf('CONFIRMED') === 0 || l.o == null || l.p == null) return;
        var td = isTD(l); if(!td && (l.o < -250 || l.o > 200)) return;
        var k = l.pl, cur = best[k], d = Math.abs(imp(l.o) - imp(-110));
        if(!cur || (td ? l.p > cur.l.p : d < cur.d)) best[k] = {l: l, d: d}; });
      var all = Object.keys(best).map(function(k){ return best[k].l; }).filter(function(l){ return (!pos || l.pos === pos) && !out(l); })
        .sort(function(a, b){ return b.p - a.p; }), keep = all.filter(function(l){ return isTD(l) || l.p >= 0.5; });
      // nothing in the market clears 50% (rushing overs often): the closest ones still show, and the heading says so
      MKLOW = !keep.length && all.length > 0; if(MKLOW) keep = all.slice(0, 12);
      return keep.slice(0, 40)
        .map(function(l){ var key = legKey(l), mu = SUGMU[key];
          if(!mu){ var o = l.or && l.or[0], d = l.dr && l.dr[0]; mu = (o != null && d != null) ? [[String(l.ms || l.m).toLowerCase(), o, d]] : []; }
          return [key, l.pos, mu]; }); }
    function head(){ var h = box.querySelector('.bqh'); if(!h) return; var m = mkTarget();
      h.innerHTML = m === null ? '<b>Best legs near -110</b><small>the model\'s most likely first · swipe</small>'
        : '<b>Best ' + esc(MKF === 'TD' ? MKTD : mkName(MKF)) + ' legs</b><small>' + (MKF === 'TD' ? 'the model\'s most likely scorers first' : MKLOW ? 'none near -110 clears 50% right now · the closest' : 'near -110 · the model\'s most likely first') + ' · swipe</small>'; }
    function paint(all){ var x = ul.scrollLeft, my = ++job, list = mkList().map(cardHtml).filter(Boolean), n = all ? list.length : Math.min(FIRST, list.length); head();
      if(!list.length){ ul.removeAttribute('aria-busy'); var mt = mkTarget();
        ul.innerHTML = '<p class="bqe">' + (mt === '' ? 'Touchdown legs have no unders.' : 'No ' + (side === 'under' ? 'under' : 'over') + (mt ? ' in ' + esc(MKF === 'TD' ? MKTD : mkName(MKF)) : '') + (pos ? ' for a ' + pos : '') + (mt && MKF === 'TD' ? ' is priced right now.' : ' near -110 clears 50% right now.')) + '</p>'; return; }
      ul.innerHTML = list.slice(0, n).join(''); ul.scrollLeft = x;
      if(n >= list.length){ ul.removeAttribute('aria-busy'); return; }
      ul.setAttribute('aria-busy', 'true');
      (function more(){ setTimeout(function(){ if(my !== job) return; var had = ul.children.length;
        ul.insertAdjacentHTML('beforeend', list.slice(n, n + BATCH).join('')); n += BATCH;
        for(var k = had; k < ul.children.length; k++) flip(ul.children[k]);
        if(n < list.length) more(); else ul.removeAttribute('aria-busy'); }, 30); })(); }
    ul.addEventListener('click', function(e){ var b = e.target.closest('button[data-i]'); if(b) toggle(+b.getAttribute('data-i')); });
    box.querySelector('.bqf').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; if(b.hasAttribute('data-side')) side = b.getAttribute('data-side'); else pos = b.getAttribute('data-pos');
      [].forEach.call(box.querySelectorAll('.bqf button'), function(x){ var on = x.hasAttribute('data-side') ? x.getAttribute('data-side') === side : x.getAttribute('data-pos') === pos; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); ul.scrollLeft = 0; paint(); });
    /* 11/28: a slip change only flips the cards it touches. Every add or remove anywhere on the page used to redraw the whole strip
       (about 150 cards, each with its bars and matchup pills) - most of the wait between a tap on "+ Add" and its answer on a phone.
       The strip is still drawn whole when a filter changes, or when a card on it has kicked off or been ruled out since it was drawn. */
    function sync(){ var stale = false;
      [].forEach.call(ul.querySelectorAll('.bqc'), function(c){ var b = c.querySelector('button[data-i]'), i = b ? +b.getAttribute('data-i') : -1, l = legs[i];
        if(!l || started(l.g) || out(l)){ stale = true; return; }
        flip(c); });
      if(stale) paint(true); }
    document.addEventListener('bs-slip', sync); paint();
    window.bsBqPaint = function(){ ul.scrollLeft = 0; paint(); };   // the market row calls this when the market changes
  })();
  function toggle(i){ if(sel[i]) delete sel[i]; else { if(started(legs[i].g)) return; if(window.BSRisk && window.BSRisk.blockAdd(legs[i].pl, legs[i].m)) return; sel[i] = true; } syncSel(i); renderSlip(); }
  // ---- owner 11/1 ("Start with 1-4"): how the quick builds and the parlay generator choose legs. Graded Weeks 6-7 (3,298 legs):
  //  - heavy favorites (-250 and shorter) are left out unless the model's own % clears the book's by 3+ pts ("price too short" legs lost
  //    12% per unit; -300..-150 legs hit 61.5% vs 67% implied)
  //  - on a yardage ladder, the rung the model projects 10-25% over beat the 25-50% rungs (hit 56% vs 53%, units -5% vs -14%): when a
  //    player has a 10-25% rung, his 25-50% rungs are skipped
  //  - weakest markets: Longest Reception (-13% per unit) only with a +2 pt edge; Rushing Yards (hit 45% vs 51% model) only with a 10%+ cushion
  var LADB = {}; legs.forEach(function(l){ if(!isGL(l) && !isTD(l) && !l.u && l.proj && l.ln){ var c = l.proj / l.ln - 1; if(c >= 0.10 && c < 0.25) LADB[l.pl + '|' + l.m] = 1; } });
  function smartLeg(l){
    if(isGL(l)) return true;
    if(l.nm) return false;   // 12/5: a price-only leg (no model read) is never picked for anyone
    var pm = l.pm != null ? l.pm : l.p;
    if(l.o <= -250 && !(pm >= l.bk + 0.03)) return false;
    if(l.m === 'Longest Reception' && !(l.e >= 0.02)) return false;
    var cu = (!isTD(l) && !l.u && l.proj && l.ln) ? l.proj / l.ln - 1 : null;
    if(l.m === 'Rushing Yards' && cu != null && cu < 0.10) return false;
    if(cu != null && cu >= 0.25 && cu < 0.5 && LADB[l.pl + '|' + l.m]) return false;
    return true;
  }
  // ---- quick builds ----
  function pickLegs(cands, n, opts){
    var used = {}, usedG = {}, out = [];
    cands.forEach(function(l){ if(out.length >= n) return; if(used[l.pl]) return; if(opts.distinctGames && usedG[l.g]) return;
      // game lines: at most one margin leg (ML or spread) and one total leg per game - two of the same kind are the same bet twice or can't both hit
      if(isGL(l) && out.some(function(x){ return isGL(x) && x.g === l.g && x.gl.k === l.gl.k; })) return;
      used[l.pl] = 1; usedG[l.g] = 1; out.push(l); });
    return out;
  }
  function quick(kind){
    var base, pool = base = legs.filter(function(l){ return !l.w && !l.alt && l.gd.indexOf('CONFIRMED') !== 0 && !started(l.g) && (st.game === 'all' || l.g === st.game) && !(l.z && l.z[0] === 'r') && !(window.BSRisk && window.BSRisk.avoid(l.pl, l.m)) && smartLeg(l); });   // owner 11/1: skip live injury / weather / owner-note risks; smartLeg = the 11/1 leg rules
    var bestOf = {}; pool.forEach(function(l){ var k = l.pl + '|' + l.m; if(!bestOf[k] || l.e > bestOf[k].e) bestOf[k] = l; }); pool = Object.keys(bestOf).map(function(k){ return bestOf[k]; });
    var picks = [];
    if(kind === 'anchor'){ picks = pickLegs(pool.filter(function(l){ return l.o <= -130 && l.e >= -0.005 && (l.o > -250 || l.p >= l.bk); }).sort(function(a,b){ return b.p - a.p; }), 3, {distinctGames: st.game === 'all'}); }
    if(kind === 'value'){ picks = pickLegs(pool.filter(function(l){ return l.o > -250 && l.o < 250 && l.e >= 0.015; }).sort(function(a,b){ return b.e - a.e; }), 4, {distinctGames: st.game === 'all'}); }
    if(kind === 'moon'){ picks = pickLegs(pool.filter(function(l){ return l.o >= 150 && l.e >= 0; }).sort(function(a,b){ return b.e - a.e; }), 5, {distinctGames: st.game === 'all'}); }
    // 12/4 (brief #9, templates): the Daily Sweep, the house slip - three player overs priced -130 to -199, low risk only (the builder's
    // own risk tag, as the owner's 11/7 rule asks), no touchdowns or game lines, one per player, and each leg holding up in the game's
    // likeliest ending (its chance there at most 3 points under its overall chance), most likely first. In one game when a game is picked.
    // (from every rung the filters keep, not only each player's best-edge one: that is often outside the -130 to -199 band; pickLegs then keeps
    // each player's likeliest rung in the band)
    // 12/4 9 AM: "the model likes" read as the shown edge no worse than -3 points - on the 12/4 board 27 low-risk legs sat in the band
    // and only one had a shown edge of 0 or better (the shown chance leans toward the price), so 0 left the template empty
    if(kind === 'sweep'){ picks = pickLegs(base.filter(function(l){ var g = games[l.g]; if(isGL(l) || l.u || isTD(l) || /TD/.test(l.m) || l.o == null || l.o > -130 || l.o < -199 || l.e < -0.03 || riskScore(l) >= 2) return false;
        if(g && g.probs && l.sc){ var top = g.probs.indexOf(Math.max.apply(null, g.probs)); if(l.sc[top] < l.p - 0.03) return false; } return true; })
      .sort(function(a,b){ return (b.e - a.e) || (b.p - a.p); }), 3, {distinctGames: st.game === 'all'}); }
    sel = {}; pick = {}; picks.forEach(function(l){ sel[l.i] = true; }); renderList(); renderSlip();
    if(kind === 'sweep' && picks.length < 3){ var tn = document.createElement('div'); tn.className = 'addnote';
      tn.textContent = (picks.length ? 'Only ' + picks.length + ' leg' + (picks.length > 1 ? 's meet' : ' meets') : 'No leg meets') + ' the Daily Sweep rules ' + (st.game === 'all' ? 'on the board' : 'in this game') + ' right now: a low-risk player over at -130 to -199, the model within 3 points of the price, that holds up in the likeliest script.';
      document.body.appendChild(tn); setTimeout(function(){ tn.classList.add('out'); setTimeout(function(){ tn.remove(); }, 400); }, 5200); }
    if(window.innerWidth <= 900) $('.slipwrap').classList.add('open');
  }
  // ---- "Build me a +N" (owner 10/26): the most likely slip near a target price ----
  // Pool: open games only, not confirmed out, one rung per player|market kept per search; optional clean-only / soft-matchup / leave-out.
  // Scope: the game picked in the filters (same-game parlay), else the whole slate with one leg per game.
  // Search: beam over legs ranked by model %, priced fast (legs multiplied), then the finalists are re-priced with the slip's own
  // correlation model (joint()) - model % from the model's probabilities, the FanDuel price from FanDuel's implied probabilities with
  // the same correlations (same-game prices are an ESTIMATE: FanDuel's SGP engine prices correlation its own way and keeps more hold on
  // long slips; owner quotes 10/25-26 came in 0.45-0.95x of this estimate). Ranked by model %; shows the top 3.
  function oddsIn(t){ var v = parseFloat(String(t).replace(/[^0-9.+-]/g, '')); if(!v || Math.abs(v) < 100) return null; return v > 0 ? 1 + v/100 : 1 + 100/(-v); }
  function withP(ls, key){ return ls.map(function(l){ var c = Object.create(l); c.p = l[key]; return c; }); }
  function genRun(){
    var T = oddsIn($('#genT').value); var out = $('#genOut');
    if(!T){ out.innerHTML = '<p class="note">Type a price like +500.</p>'; return; }
    var N = +$('#genN').value, clean = $('#genClean').checked, soft = $('#genSoft').checked, green = $('#genGreen') && $('#genGreen').checked;
    var xs = $('#genX').value.toLowerCase().split(/[,;]+/).map(function(x){ return x.trim(); }).filter(Boolean);
    var one = st.game !== 'all';
    var pool = legs.filter(function(l){ return !started(l.g) && l.gd.indexOf('CONFIRMED') !== 0 && (!one || l.g === st.game) && l.p >= 0.18 && l.o >= -800 && l.o <= 1500 && l.m !== 'First TD'
      && (!clean || !l.w) && (!soft || isSoft(l)) && (!green || isGreen(l)) && !xs.some(function(x){ return l.pl.toLowerCase().indexOf(x) >= 0; }) && l.e >= -0.02 && (l.o > -250 || l.p >= l.bk) && !(l.z && l.z[0] === 'r') && !(window.BSRisk && window.BSRisk.avoid(l.pl, l.m)) && smartLeg(l); });   // owner 11/1: no paying up for -250 and shorter unless model + market rate it above the price
    pool.sort(function(a, b){ return b.p - a.p; }); pool = pool.slice(0, one ? 80 : 160);
    if(pool.length < 2){ out.innerHTML = '<p class="note">Not enough open legs with these settings.</p>'; return; }
    var hiMul = one ? 2.6 : 1.25, loMul = one ? 0.9 : 0.8;
    var beam = [{ls: [], p: 1, d: 1}], fin = [], seen = {};
    function ok(ls, l){ for(var i = 0; i < ls.length; i++){ var x = ls[i]; if(x.pl === l.pl) return false; if(!one && x.g === l.g) return false;
        if(isGL(l) && isGL(x) && x.g === l.g && x.gl.k === l.gl.k) return false; } return true; }
    for(var step = 0; step < N; step++){
      var next = [];
      beam.forEach(function(b){ pool.forEach(function(l){ if(!ok(b.ls, l)) return; var d = b.d * dec(l.o); if(d > T * hiMul) return;
        var ls = b.ls.concat([l]); var key = ls.map(function(x){ return x.i; }).sort().join(','); if(seen[key]) return; seen[key] = 1;
        var st2 = {ls: ls, p: b.p * l.p, d: d}; next.push(st2); if(ls.length >= 2 && d >= T * loMul) fin.push(st2); }); });
      // keep two kinds of partial slips: the most likely ones, and the ones buying the most price per unit of probability (log p / log price),
      // so long targets (+5000) and whole-slate searches still reach the price
      var eff = function(x){ return Math.log(x.p) / Math.max(1e-6, Math.log(x.d)); };
      var byP = next.slice().sort(function(a, b){ return b.p - a.p; }).slice(0, 40), byE = next.slice().sort(function(a, b){ return eff(b) - eff(a); }).slice(0, 80);
      var mk = {}; beam = []; byP.concat(byE).forEach(function(x){ var k = x.ls.map(function(l){ return l.i; }).sort().join(','); if(!mk[k]){ mk[k] = 1; beam.push(x); } });
      if(!beam.length) break;
    }
    if(!fin.length){ out.innerHTML = '<p class="note">Nothing lands near ' + decToAm(T) + ' with these settings - try more legs or a different price.</p>'; return; }
    fin.sort(function(a, b){ return b.p - a.p; }); fin = fin.slice(0, 40);
    var scored = fin.map(function(f){ var pm = joint(f.ls); var same = f.ls.some(function(l, i){ return f.ls.some(function(m, j){ return j !== i && m.g === l.g; }); });
      var est = same ? slipPrice(f.ls).d : f.d; /* same-game: the measured discount (D.sgp) */ return {ls: f.ls, pm: pm, est: est, same: same}; })
      .filter(function(x){ return x.est >= T * 0.8 && x.est <= T * 1.3; });
    scored.sort(function(a, b){ return b.pm - a.pm; });
    var pickd = [], used = {};
    scored.forEach(function(x){ if(pickd.length >= 3) return; var sig = x.ls.map(function(l){ return l.pl; }).sort().join('|'); if(used[sig]) return; used[sig] = 1; pickd.push(x); });
    if(!pickd.length){ out.innerHTML = '<p class="note">Nothing lands near ' + decToAm(T) + ' once same-game correlation is priced in - try more legs.</p>'; return; }
    window.__GEN = pickd;
    out.innerHTML = pickd.map(function(x, k){ return '<div class="sug"><div class="sh"><span>' + x.ls.length + ' legs · model ' + (x.pm < 0.1 ? (x.pm*100).toFixed(1) + '%' : pc(x.pm)) + '</span><b>' + (x.same ? '≈' : '') + decToAm(x.est) + '</b></div><ul>' +
      x.ls.map(function(l){ return '<li>' + esc(legText(l)) + ' <small>' + am(l.o) + ' · ' + pc(l.p) + (l.dr && l.dr[0] != null ? ' · vs ' + esc(l.opp) + ' #' + l.dr[0] : '') + '</small></li>'; }).join('') +
      '</ul><button type="button" data-k="' + k + '">Load into my slip</button> <small class="note">fair ' + toAm(x.pm) + (x.same ? ' · same-game price is an estimate - check FanDuel\'s quote' : '') + '</small></div>'; }).join('');
  }
  $('#genGo').addEventListener('click', genRun);
  $$('#gen .presets button').forEach(function(b){ b.addEventListener('click', function(){ $('#genT').value = b.dataset.t; genRun(); }); });
  $('#genOut').addEventListener('click', function(ev){ var b = ev.target.closest('button[data-k]'); if(!b) return; var x = (window.__GEN || [])[+b.dataset.k]; if(!x) return;
    sel = {}; pick = {}; x.ls.forEach(function(l){ sel[l.i] = true; }); save(); renderList(); renderSlip(); if(window.innerWidth <= 900) $('.slipwrap').classList.add('open'); });
  function genScope(){ var gv = $('#fGame').value, g = gv && gv !== 'all' ? games[gv] : null; $('#genScope').textContent = g ? 'Same-game: ' + g.a + ' · ' + g.b + ' (game picked in the filters)' : 'Whole slate, one leg per game - pick a game in the filters for a same-game parlay'; }
  genScope(); $('#fGame').addEventListener('change', genScope);
  // ---- wire up ----
  var gsel = $('#fGame'); gorder.forEach(function(gid){ if(started(gid)) return; var g = games[gid]; var o = document.createElement('option'); o.value = gid; o.textContent = g.a + ' · ' + g.b + '  ' + g.kick; gsel.appendChild(o); });
  $('#fGame').addEventListener('change', function(){ st.game = this.value; st.limit = 80; renderList(); });
  $('#fMarket').addEventListener('change', function(){ st.market = this.value; st.limit = 80; renderList(); });
  // 11/19: any other player market on the board gets a filter option of its own, so a market FanDuel starts posting never sits unlisted
  (function(){ var sel = $('#fMarket'), have = {}, extra = {}; $$('#fMarket option').forEach(function(o){ have[o.value || o.textContent] = 1; });
    legs.forEach(function(l){ var m = String(l.m || ''); if(l.gl || /^Under /.test(m) || have[m] || m === '2+ TD' || m === '3+ TD') return; extra[m] = 1; });
    var before = Array.prototype.filter.call(sel.options, function(o){ return o.textContent === 'Moneyline'; })[0];
    Object.keys(extra).sort().forEach(function(m){ var o = document.createElement('option'); o.textContent = m; sel.insertBefore(o, before || null); }); })();
  $('#fPos').addEventListener('change', function(){ st.pos = this.value; st.limit = 80; renderList(); });
  $('#fSort').addEventListener('change', function(){ st.sort = this.value; renderList(); });
  $('#fClean').addEventListener('change', function(){ st.clean = this.checked; renderList(); });
  $('#fSoft').addEventListener('change', function(){ st.soft = this.checked; renderList(); });
  $('#fGreen').addEventListener('change', function(){ st.green = this.checked; renderList(); });
  $('#fTier').addEventListener('change', function(){ st.tier = this.checked; renderList(); });
  if(st.tier){ $('#fTier').checked = true; setTimeout(function(){ setView('list'); }, 0); }   // /build/?best=1 opens the leg list on the Model's Best tier
  $('#fFloor').addEventListener('change', function(){ st.floor = this.checked; if(st.floor){ st.sort = 'model'; $('#fSort').value = 'model'; } renderList(); });
  $('#fSnaps').addEventListener('change', function(){ st.snaps = parseFloat(this.value) || 0; st.limit = 80; renderList(); });
  $('#fBest').addEventListener('change', function(){ st.best = this.checked; renderList(); });
  (function(){ var qt = null; $('#fQ').addEventListener('input', function(){ var v = this.value; clearTimeout(qt); qt = setTimeout(function(){ st.q = v; st.limit = 80; renderList(); }, 140); }); })();   // owner 10/29: one render per pause in typing, not per keystroke
  $$('#fOdds button').forEach(function(b){ b.addEventListener('click', function(){ $$('#fOdds button').forEach(function(x){ x.classList.remove('on'); }); b.classList.add('on'); st.odds = b.dataset.v; st.limit = 80; renderList(); }); });
  // ---------------- player cards (owner 10/28): one card per player, every prop in its own box ----------------
  // A box shows one market: a slider over FanDuel's ladder that starts at the main line (the rung whose under FanDuel posts,
  // else the rung priced nearest -110), an Over / Under switch (FanDuel prices unders on the main line only, so Under locks the
  // slider there), the last-5 dots and the matchup rank underneath, then the prices, model %, book % and edge with + Add.
  // The TD box is a switch: Anytime / First (/ 2+ when FanDuel posts it). BOX[player|market] = {i: rung index, side: 'o'|'u'}.
  var BOX = {}, OPENP = {}, UND = {};
  legs.forEach(function(l){ if(l.u) UND[l.pl + '|' + l.m.replace(/^Under /, '')] = l; });
  var TDM = ['Anytime TD', 'First TD', '2+ TD', '3+ TD'];
  // 11/19: the newer markets were on no list here, so a quarterback's "All props" never showed his Passing TDs box (the legs existed since 11/5)
  var MORD = {QB: ['Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rush + Rec Yards'],
              RB: ['Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards'],
              WR: ['Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Rush + Rec Yards', 'Passing Yards'],
              TE: ['Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Rush + Rec Yards', 'Passing Yards']};
  function ladder(pl, m){ return (GROUPS[pl + '|' + m] || []).filter(function(x){ return !x.u; }); }
  function mainIdx(pl, m){ var g = ladder(pl, m); if(!g.length) return 0; var u = UND[pl + '|' + m];
    if(u){ var want = Math.floor(u.ln) + 1; for(var i = 0; i < g.length; i++) if(Math.round(g[i].ln) === want) return i; }
    // owner 11/1: default to the rung 10-25% under his projection (Weeks 6-7: those lines hit 56%; 25-50% under hit 53% at worse prices),
    // best edge among them; otherwise the rung priced closest to -110 as before
    var pj = g[0] && g[0].proj, cand = [];
    if(pj && !isTD(g[0]) && g[0].m !== 'Longest Reception') g.forEach(function(x, i){ if(x.ln > 0 && x.o != null && x.o >= -400 && pj / x.ln - 1 >= 0.10 && pj / x.ln - 1 <= 0.25) cand.push(i); });
    if(cand.length){ var bi = cand[0]; cand.forEach(function(i){ if((g[i].e || 0) > (g[bi].e || 0)) bi = i; }); return bi; }
    var best = 0, bd = 1e9; g.forEach(function(x, i){ var d = Math.abs((x.o == null ? 9999 : x.o) + 110); if(d < bd){ bd = d; best = i; } }); return best; }
  function overTxt(l){ return 'Over ' + (Math.round(l.ln) - 0.5); }
  function boxLeg(pl, m){ var s = BOX[pl + '|' + m]; var g = ladder(pl, m); if(!g.length) return null;
    if(s && s.side === 'u' && UND[pl + '|' + m]) return UND[pl + '|' + m];
    var i = s && s.i != null ? Math.max(0, Math.min(g.length - 1, s.i)) : mainIdx(pl, m); return g[i]; }
  function posMatch(l){ var pr = (D.posr || {})[l.opp]; var r = pr && pr[l.pos]; var oq = (D.osr || {})[l.tm]; var o = oq && oq[l.pos];
    var hl = {QB: 'pass yds', RB: 'rush yds', WR: 'rec yds', TE: 'rec yds'}[l.pos] || '';
    var pill = mupill({tm: l.tm, opp: l.opp, or: o, dr: r}); return pill ? '<span class="mul"><span class="mulp">' + l.pos + ' </span>' + hl + '</span>' + pill : ''; }
  function pricesHtml(l){ var rows = [[l.src === 'cons' ? 'Mkt' : 'FD', l.o]]; if(l.bks && l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if(l.bks && l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]);
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; });
    return rows.map(function(r){ return '<span class="' + (rows.length > 1 && r[0] === best[0] ? 'best' : '') + '"><small>' + r[0] + '</small>' + am(r[1]) + '</span>'; }).join(''); }
  function addBtn(l){ return started(l.g) && !sel[l.i] ? '<button type="button" class="add lockd" disabled>Started</button>' : '<button type="button" class="add' + (sel[l.i] ? ' in' : '') + '">' + (sel[l.i] ? 'In slip ✓' : '+ Add') + '</button>'; }
  function boxBody(l){   // the parts that change with the slider / switch
    return '<div class="pbm">' + l5(l) + mupill(l) + (l.proj != null && !isTD(l) ? '<small class="proj">proj ' + l.proj + '</small>' : '') + '</div>' +
      '<div class="pbp"><span class="pbk">' + pricesHtml(l) + '</span>' + (l.nm ? '<span class="pbn nmr" title="No model read: the model has no projection for him this week, so this is FanDuel\'s price as posted"><b>—</b><small>no model read</small></span><span class="pbn"><b>' + pc(l.bk) + '</b><small>book</small></span><span class="pbn nmr"><b>—</b><small>edge</small></span>' : '<span class="pbn"><b>' + pc(l.p) + '</b><small>model' + trk(l) + '</small>' + scChip(l) + omChip(l) + sdChip(l) + '</span><span class="pbn"><b>' + pc(l.bk) + '</b><small>book</small></span><span class="pbn"><b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + '</b><small>edge</small></span>') + addBtn(l) + '</div>' + tierChip(l);
  }
  function statBox(pl, m, pos){
    var g = ladder(pl, m); if(!g.length) return ''; var l = boxLeg(pl, m); var s = BOX[pl + '|' + m] || {}; var u = UND[pl + '|' + m]; var under = s.side === 'u' && u;
    var idx = under ? mainIdx(pl, m) : g.indexOf(l);
    return '<div class="pb ar" data-i="' + l.i + '" data-pl="' + esc(pl) + '" data-m="' + esc(m) + '">' +
      '<div class="pbh"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(m) + '</span>' +
      '<span class="seg"><button type="button" data-side="o" class="' + (under ? '' : 'on') + '">Over</button><button type="button" data-side="u" class="' + (under ? 'on' : '') + '"' + (u ? '' : ' disabled title="FanDuel has no under posted on this line yet"') + '>Under</button></span></div>' +
      '<div class="pbl"><b class="pbline">' + (under ? 'Under ' + u.ln : overTxt(l)) + '</b>' + (g.length > 1 ? '<input type="range" class="rng" min="0" max="' + (g.length - 1) + '" value="' + idx + '" step="1"' + (under ? ' disabled' : '') + ' aria-label="line">' : '') +
      '<small class="pbnote">' + (under ? 'FanDuel prices unders on the main line only' : (idx === mainIdx(pl, m) ? 'main line' : 'alt line')) + '</small></div>' +
      '<div class="pbb">' + boxBody(l) + '</div>' + (openHist[pl + '|' + m] ? histBlock(l) : '') + '</div>';
  }
  function tdBox(pl, pos){
    var have = TDM.filter(function(m){ return (GROUPS[pl + '|' + m] || []).length; }); if(!have.length) return '';
    var s = BOX[pl + '|TD'] || {}; var m = have.indexOf(s.m) >= 0 ? s.m : have[0]; var l = GROUPS[pl + '|' + m][0];
    return '<div class="pb ar td" data-i="' + l.i + '" data-pl="' + esc(pl) + '" data-m="TD">' +
      '<div class="pbh"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">Touchdown</span><span class="seg">' + have.map(function(x){ return '<button type="button" data-td="' + esc(x) + '" class="' + (x === m ? 'on' : '') + '">' + (x === 'Anytime TD' ? 'Anytime' : x === 'First TD' ? 'First' : x.replace(' TD', '')) + '</button>'; }).join('') + '</span></div>' +
      '<div class="pbb">' + boxBody(l) + '</div>' + (openHist[pl + '|' + m] ? histBlock(l) : '') + '</div>';
  }
  function tband(tm, g){   // owner 11/29 11:32 AM: a team-color banner behind the card's top line (position, logo, name, flag)
    var c = g ? (tm === g.a ? g.ca : tm === g.b ? g.cb : null) : null; if(!c || !c.length) return '';
    return ' tband" style="--tc1:' + esc(c[0]) + ';--tc2:' + esc(c[1] || c[0]); }
  function card(pl, gid, markets, pos, compact, fold){   // compact (11/29, Bet by market): one market, no All props, a short card
    var any = legs.filter(function(x){ return x.pl === pl && x.g === gid && !x.gl; })[0]; if(!any) return '';
    var g = games[gid]; var key = pl + '|' + gid; var open = !compact && !!OPENP[key];
    var all = (MORD[pos] || MORD.WR).filter(function(m){ return ladder(pl, m).length; }); var hasTD = TDM.some(function(m){ return (GROUPS[pl + '|' + m] || []).length; });
    var shownM = markets.slice(); if(open){ if(hasTD && shownM.indexOf('TD') < 0) shownM.push('TD'); all.forEach(function(m){ if(shownM.indexOf(m) < 0) shownM.push(m); }); }
    var nAll = all.length + (hasTD ? 1 : 0), more = nAll - shownM.length;
    var boxes = (fold && !open) ? '' : shownM.map(function(m){ return m === 'TD' ? tdBox(pl, pos) : statBox(pl, m, pos); }).join('');
    if(compact) return '<li class="pc mkc" data-pk="' + esc(key) + '" data-i="' + any.i + '"><div class="pch' + tband(any.tm, g) + '"><span class="pz">' + pos + '</span><div class="pcn"><b>' + hmI(any.tm) + '<a class="pname" href="/player/' + plSlug(pl) + '/" title="' + esc(pl) + ': lines at every book, hit rates, game log">' + esc(pl) + '</a>' + flagMark(any) + (any.gd ? ' <span class="gdo">' + esc(any.gd) + '</span>' : '') + '</b></div></div>' + whyBlock(any) + '<div class="pcb">' + boxes + '</div></li>';
    return '<li class="pc' + (open ? ' open' : '') + '" data-pk="' + esc(key) + '" data-i="' + any.i + '">' +
      '<div class="pch' + tband(any.tm, g) + '"><span class="pz">' + pos + '</span><div class="pcn"><b>' + hmI(any.tm) + '<a class="pname" href="/player/' + plSlug(pl) + '/" title="' + esc(pl) + ': lines at every book, hit rates, game log">' + esc(pl) + '</a>' + flagMark(any) + (any.gd ? ' <span class="gdo">' + esc(any.gd) + '</span>' : '') + '</b>' +
      '<span class="pcg">' + posMatch(any) + snChip(any) + '<small class="pcgx">' + (st.view === 'games' ? '' : any.tm + ' vs ' + any.opp + ' · ' + esc(g.kick) + ' · ') + '<a class="pplink" href="https://betsweep.co/player/' + plSlug(pl) + '/" title="His page: lines at every book, hit rates, snap share, game log">player page</a></small></span></div>' +
      (fold ? '<button type="button" class="pcall pcarr" aria-expanded="' + open + '" aria-label="' + (open ? 'Hide' : 'Show') + ' ' + esc(pl) + '’s ' + nAll + (nAll === 1 ? ' market' : ' markets') + '" title="Every leg for this player"><i class="car">' + (open ? '▴' : '▾') + '</i></button>'
        : nAll > 1 ? '<button type="button" class="pcall" aria-expanded="' + open + '" title="Every prop for this player">' + (open ? 'Less <i class="car">▴</i>' : 'All props' + (more ? ' (' + nAll + ')' : '') + ' <i class="car">▾</i>') + '</button>' : '') + '</div>' +
      whyBlock(any) + '<div class="pcb">' + boxes + '</div></li>';
  }
  // owner 10/30: /player/<slug>/ pages (build_players.py; same slug rule as plydata.slugify - dots dropped, Jr/Sr/II.. suffix dropped)
  function plSlug(n){ return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  function cards(list, fold){   // fold (owner 11/29 4:42 PM, Player legs folders): each card shut to its header and an arrow until tapped   // list = legs in display order -> one card per player+game, boxes for the markets that are in the list (their rung as the box default)
    var out = [], seen = {};
    list.forEach(function(l){
      if(l.gl){ out.push({html: row(l)}); return; }
      var key = l.pl + '|' + l.g, m = TDM.indexOf(l.m) >= 0 ? 'TD' : l.m.replace(/^Under /, '');
      var c = seen[key]; if(!c){ c = seen[key] = {pl: l.pl, g: l.g, pos: l.pos, ms: []}; out.push(c); }
      if(c.ms.indexOf(m) < 0){ c.ms.push(m);
        var bk = l.pl + '|' + m; if(!BOX[bk] || BOX[bk].auto){ if(m === 'TD') BOX[bk] = {m: l.m, auto: true}; else if(l.u) BOX[bk] = {side: 'u', i: mainIdx(l.pl, m), auto: true}; else BOX[bk] = {side: 'o', i: ladder(l.pl, m).indexOf(l), auto: true}; } }
    });
    return out.map(function(c){ return c.html || card(c.pl, c.g, c.ms, c.pos, false, fold); }).join('');
  }
  // in-place updates: slider, Over/Under, TD switch, All props
  function refreshBox(box){ var pl = box.dataset.pl, m = box.dataset.m, l;
    if(m === 'TD'){ var s = BOX[pl + '|TD'] || {}; var mm = s.m || 'Anytime TD'; l = GROUPS[pl + '|' + mm][0]; box.querySelectorAll('.seg button').forEach(function(b){ b.classList.toggle('on', b.dataset.td === mm); }); }
    else { l = boxLeg(pl, m); var u = UND[pl + '|' + m], st2 = BOX[pl + '|' + m] || {}, under = st2.side === 'u' && u; var g = ladder(pl, m);
      box.querySelector('.pbline').textContent = under ? 'Under ' + u.ln : overTxt(l);
      var r = box.querySelector('.rng'); if(r){ r.disabled = !!under; if(under) r.value = mainIdx(pl, m); else r.value = g.indexOf(l); }
      var nt = box.querySelector('.pbnote'); if(nt) nt.textContent = under ? 'FanDuel prices unders on the main line only' : (g.indexOf(l) === mainIdx(pl, m) ? 'main line' : 'alt line');
      box.querySelectorAll('.seg button').forEach(function(b){ b.classList.toggle('on', (b.dataset.side === 'u') === !!under); }); }
    box.dataset.i = l.i; box.querySelector('.pbb').innerHTML = boxBody(l); var h = box.querySelector('.hist'); if(h) h.remove(); }
  function cardsInput(ev){ var r = ev.target.closest('.rng'); if(!r) return; var box = r.closest('.pb'); var k = box.dataset.pl + '|' + box.dataset.m; BOX[k] = {side: 'o', i: +r.value}; refreshBox(box); }
  function cardsClick(ev){
    var sb = ev.target.closest('.seg button'); if(sb){ if(sb.disabled) return true; var box = sb.closest('.pb'); var pl = box.dataset.pl, m = box.dataset.m;
      if(sb.dataset.td){ BOX[pl + '|TD'] = {m: sb.dataset.td, mk: (BOX[pl + '|TD'] || {}).mk}; } else { var cur = BOX[pl + '|' + m] || {i: mainIdx(pl, m)}; BOX[pl + '|' + m] = {side: sb.dataset.side, i: sb.dataset.side === 'u' ? mainIdx(pl, m) : (cur.i != null ? cur.i : mainIdx(pl, m))}; }
      refreshBox(box); return true; }
    var pa = ev.target.closest('.pcall'); if(pa){ var pc = pa.closest('.pc'), key = pc.dataset.pk; if(OPENP[key]) delete OPENP[key]; else OPENP[key] = true;
      // 12/3: a player's card inside a game card redraws that game alone (it redrew every game card, then the list view hidden under them)
      var gc = pc.closest('#games > section.gcard'); if(gc && st.view === 'games' && gc.id.indexOf('g-') === 0){ renderGame(gc.id.slice(2)); return true; }
      renderList(); return true; }
    return false;
  }
  $('#legs').addEventListener('input', cardsInput); $('#games').addEventListener('input', cardsInput);
  function legsClick(ev){
    if(cardsClick(ev)) return;
    var gb = ev.target.closest('.glb[data-i]'); if(gb){ if(!gb.disabled) toggle(+gb.dataset.i); return; }
    var ab = ev.target.closest('.altbtn'); if(ab){ var ag = ab.dataset.g; if(openAlt[ag]) delete openAlt[ag]; else openAlt[ag] = true; renderGame(ag); return; }
    var gsl = ev.target.closest('.gswb[data-gl]'); if(gsl){ var lg = gsl.dataset.gl; if(openL[lg]) delete openL[lg]; else openL[lg] = true; renderGame(lg); return; }
    var pg = ev.target.closest('.pgb[data-pg]'); if(pg){ var pk = pg.dataset.pg; if(openPos[pk]) delete openPos[pk]; else openPos[pk] = true; renderGames(); return; }
    var gh = ev.target.closest('.ghd, .gswb[data-gp]'); if(gh && MKF) return; if(gh){ var gid = gh.dataset.g || gh.dataset.gp; if(openG[gid]) delete openG[gid]; else openG[gid] = true; renderGame(gid); if(openG[gid]) $('#g-' + gid).scrollIntoView({block:'start', behavior:'smooth'}); return; }
    var pn = ev.target.closest('.pn.cyc'); if(pn){ var ok = pn.dataset.orig; var li = pn.closest('.lg'); var cur = legs[+li.dataset.i];
      var orig = legs.filter(function(x){ return x.pl + '|' + x.m === ok; })[0]; if(!orig) return; var cl = cycleList(orig); var j = cl.findIndex(function(x){ return x.i === cur.i; }); var nx = cl[(j + 1) % cl.length];
      if(nx.i === orig.i) delete CYC[ok]; else CYC[ok] = nx.i; var html = row(orig); var tmp = document.createElement('ul'); tmp.innerHTML = html; li.replaceWith(tmp.firstElementChild); return; }
    var mb = ev.target.closest('.mkbtn, .l5'); if(mb){ var host = mb.closest('.ar') || mb.closest('.lg'); var lg = legs[+host.dataset.i]; var hk = lg.pl + '|' + lg.m; if(openHist[hk]) delete openHist[hk]; else openHist[hk] = true;
      if(host.classList.contains('pb')){ var hb = host.querySelector('.hist'); if(hb) hb.remove(); else host.insertAdjacentHTML('beforeend', histBlock(lg)); return; } renderList(); return; }
    var w = ev.target.closest('.wf'); if(w){ var host = w.closest('.ar') || w.closest('li'); var y = host && host.querySelector('.why'); if(y) y.hidden = !y.hidden; return; }
    var f = ev.target.closest('.lad button'); if(f){ fade(f.closest('.lad').dataset.k, +f.dataset.d, false); return; }
    var b = ev.target.closest('button'); if(!b || !(b.closest('.lg') || b.closest('.pc'))) return;
    var ar = b.closest('.ar'); toggle(+(ar ? ar.dataset.i : (b.closest('.lg') || b.closest('.pc')).dataset.i)); }
  $('#legs').addEventListener('click', legsClick); $('#games').addEventListener('click', legsClick);
  // live tickers update in place; the cards re-sort (full re-render) only when a game kicks off or goes final
  var sigOf = function(){ return gorder.map(function(gid){ return (started(gid) ? 's' : '') + (finished(gid) ? 'f' : ''); }).join(','); }, lastSig = sigOf();
  if(window.BSLive) window.BSLive.start(gorder.map(function(gid){ var g = games[gid]; return {gid: gid, a: g.a, b: g.b, ko: g.ko, fin: g.fin}; }), function(m){
    LV = m; var sig = sigOf();
    if(sig !== lastSig){ lastSig = sig; renderGames(); return; }
    gorder.forEach(function(gid){ var el = document.getElementById('tk-' + gid); if(!el) return; var h = window.BSLive.tickHtml(games[gid], LV[gid]); el.innerHTML = h; el.hidden = !h; el.classList.toggle('final', !!(LV[gid] && LV[gid].st === 'post')); });
  });
  $('#tabGames').addEventListener('click', function(){ setView('games'); });
  $('#tabSearch').addEventListener('click', function(){ setView(st.view === 'list' ? 'games' : 'list'); });
  $('#fReset').addEventListener('click', function(){ st.game = 'all'; st.market = 'all'; st.pos = 'all'; st.odds = 'all'; st.clean = false; st.floor = false; $('#fFloor').checked = false; st.soft = false; $('#fSoft').checked = false; st.green = false; $('#fGreen').checked = false; st.tier = false; $('#fTier').checked = false; st.snaps = 0; $('#fSnaps').value = '0'; st.best = true; st.q = ''; st.limit = 80;
    $('#fGame').value = 'all'; $('#fMarket').value = 'all'; $('#fPos').value = 'all'; $('#fQ').value = ''; $('#fClean').checked = false; $('#fBest').checked = true; $$('#fOdds button').forEach(function(x){ x.classList.toggle('on', x.dataset.v === 'all'); }); renderList(); });
  $('#more').addEventListener('click', function(){ st.limit += 80; renderList(); });
  $('#slipLegs').addEventListener('click', function(ev){
    var w = ev.target.closest('.wf'); if(w){ toggleWhy(w); return; }
    var f = ev.target.closest('.lad button'); if(f){ fade(f.closest('.lad').dataset.k, +f.dataset.d, true); return; }
    var b = ev.target.closest('.x'); if(b) toggle(+b.dataset.i); });
  $('#clear').addEventListener('click', function(){ sel = {}; try { if(window.BSX) window.BSX.clear(); } catch(e){} renderList(); renderSlip(); });
  // ---- saved slips: the same bs_slips_w<W> list the Live page tracks and /me/ grades; here they are the comparison table ----
  var SLKEY = 'bs_slips_w' + D.week;
  function savedSlips(){ try{ var a = JSON.parse(localStorage.getItem(SLKEY)||'[]'); return Array.isArray(a) ? a.filter(function(s){ return s && s.id && Array.isArray(s.keys); }) : []; }catch(e){ return []; } }
  function writeSlips(a){ try{ localStorage.setItem(SLKEY, JSON.stringify(a)); }catch(e){} }
  function legsForKeys(ks, g){ return resolveKeys(ks, g).map(function(i){ return i != null ? legs[i] : null; }); }
  function priceKeys(ks, g){ var ls = legsForKeys(ks, g).filter(Boolean); if (!ls.length) return null; var sp = slipPrice(ls); return {ls: ls, n: ks.length, missing: ks.length - ls.length, bookDec: sp.d, same: sp.same, fair: joint(ls), fd: fdUrl(ls)}; }
  function curKeys(){ return Object.keys(sel).map(function(i){ return legKey(legs[+i]); }).concat(extraKeys); }
  function sameSet(a, b){ if (a.length !== b.length) return false; var m = {}; a.forEach(function(k){ m[k] = 1; }); return b.every(function(k){ return m[k]; }); }
  // owner 11/27 8:48 PM ("Whenever saved slips bust or win they need to be immediately archived. Muddies up a users betslip"): the Saved
  // list holds slips that can still be sent. A slip leaves it the moment it is decided (the Live page and My BetSweep mark res on the
  // saved slip when they grade it won, lost or void) and as soon as its first game has kicked off - from then it is followed on Live
  // and graded on My BetSweep. Kickoffs come from the slip's legs on this board; a leg that has left the board (its game is over) is
  // placed by its player's team (/data/pteam.json, read once when there is a saved slip to place).
  var PTM = null, PTMP = null;
  function slipKo(s){ var t = {}, min = null; Object.keys(games).forEach(function(g){ var x = games[g]; if(x && x.ko){ t[x.a] = +x.ko; t[x.b] = +x.ko; } });
    var ls = legsForKeys(s.keys || [], s.g);
    (s.keys || []).forEach(function(k, n){ var l = ls[n], ko = l && games[l.g] && games[l.g].ko ? +games[l.g].ko : null;
      if(ko == null){ var q = String(k).split('|'), who = q[0] || '', gm = s.g && s.g[k] && s.g[k][0];
        if(gm && games[gm] && games[gm].ko) ko = +games[gm].ko;
        else if(/^(Total|Spread|Moneyline)$/.test(q[1] || '')){ var tm = (who.match(/^([A-Z]{2,3}) /) || [])[1]; if(tm && t[tm]) ko = t[tm]; }
        else if(PTM) who.split(/\s+or\s+/).forEach(function(nm){ var tk = t[PTM[nm.trim()]]; if(tk && (ko == null || tk < ko)) ko = tk; }); }
      if(ko != null && (min == null || ko < min)) min = ko; }); return min; }
  function slipShut(s){ if(s.res) return true; var ko = slipKo(s); return ko != null && Date.now() >= ko; }
  // saved slips: legs fold into a drop-down under each row (owner 10/23: one long line was unreadable on a phone)
  var SLOPEN = {};
  function slLeg(k){ var q = String(k).split('|'), who = q[0], m = String(q[1]||''), ln = q[2];
      var what = (m==='Anytime TD'||m==='First TD'||m==='Either TD') ? m.replace('TD','touchdown').toLowerCase() : (m==='Moneyline'||m==='Spread'||m==='Total') ? m.toLowerCase() : ln + '+ ' + m.toLowerCase();
      return '<li><b>' + esc(who) + '</b><span>' + esc(what) + '</span></li>'; }
  function renderSaved(){ var box = $('#savedList'); if(!box) return; var every = savedSlips(), cur = curKeys();
    if(every.length && !PTMP){ PTMP = fetch('/data/pteam.json').then(function(r){ return r.ok ? r.json() : {}; }).catch(function(){ return {}; }).then(function(d){ PTM = d || {}; renderSaved(); }); }
    var all = every.filter(function(s){ return !slipShut(s); }), gone = every.length - all.length;
    var moved = gone ? '<p class="none moved">' + gone + ' saved slip' + (gone === 1 ? ' has' : 's have') + ' kicked off or settled and left this list: <a href="/live/">follow on Live</a> · <a href="/me/#crec">results on My BetSweep</a></p>' : '';
    if(!all.length && gone){ box.innerHTML = moved; return; }
    if(!all.length){ box.innerHTML = '<p class="none">Nothing saved yet. Build a slip, tap <b>Save slip</b>, build another - every saved slip lines up here with its FanDuel price, model chance and edge, and sends to FanDuel from this table whenever you are ready. Saved slips also show on <a href="/me/">My BetSweep</a>, graded after the games' + (window.bsAccount && window.bsAccount.user ? '' : ' (sign in and they follow you to every device)') + '.</p>'; return; }
    var rows = all.map(function(s){ var pr = priceKeys(s.keys, s.g); return {s: s, pr: pr}; }).sort(function(a,b){ var ea = a.pr ? a.pr.fair - 1/a.pr.bookDec : -9, eb = b.pr ? b.pr.fair - 1/b.pr.bookDec : -9; return eb - ea; });
    box.innerHTML = '<table><thead><tr><th>Slip</th><th class="r">FanDuel</th><th class="r">Model</th><th class="r">Edge</th><th class="r">$10 pays</th><th></th></tr></thead><tbody>' + rows.map(function(r){ var s = r.s, pr = r.pr, isCur = sameSet(s.keys, cur);
      var e = pr ? pr.fair - 1/pr.bookDec : null;
      return '<tr class="' + (isCur ? 'cur' : '') + '"><td class="nm"><b>' + esc(s.name || 'Slip') + (s.promo ? ' <small style="display:inline">· promoted</small>' : '') + '</b><button type="button" class="lgt' + (SLOPEN[s.id] ? ' on' : '') + '" data-tog="' + esc(s.id) + '" aria-expanded="' + (SLOPEN[s.id] ? 'true' : 'false') + '">' + s.keys.length + ' legs <i>▾</i></button>' + (pr && pr.missing ? '<small>' + pr.missing + ' no longer priced' + '</small>' : '') + '</td>'
        + '<td class="r">' + (pr ? decToAm(pr.bookDec) : (s.odds ? am(s.odds) : '—')) + '</td><td class="r">' + (pr ? pc(pr.fair) : '—') + '</td><td class="r e ' + (e!=null && e>=0 ? 'up' : 'dn') + '">' + (e!=null ? (e>=0?'+':'') + (e*100).toFixed(1) : '—') + '</td><td class="r">' + (pr ? '$' + (10*pr.bookDec).toFixed(2) : '—') + '</td>'
        + '<td class="ops">' + (pr && pr.fd ? '<a class="fd" href="' + esc(pr.fd) + '" target="_blank" rel="noopener">FD</a>' : (s.fd ? '<a class="fd" href="' + esc(s.fd) + '" target="_blank" rel="noopener">FD</a>' : '')) + (pr && pr.ls.length === s.keys.length && dkUrl(pr.ls) ? '<a class="fd dk" href="' + esc(dkUrl(pr.ls)) + '" target="_blank" rel="noopener">DK</a>' : '') + (pr && pr.ls.length === s.keys.length && hrUrl(pr.ls) ? '<a class="fd hr" href="' + esc(hrUrl(pr.ls)) + '" target="_blank" rel="noopener">HR</a>' : '') + '<button type="button" data-load="' + esc(s.id) + '">' + (isCur ? 'Loaded' : 'Load') + '</button><button type="button" class="del" data-del="' + esc(s.id) + '">×</button></td></tr>' + '<tr class="lgrow"' + (SLOPEN[s.id] ? '' : ' hidden') + '><td colspan="6"><ul class="sllegs">' + s.keys.map(slLeg).join('') + '</ul></td></tr>'; }).join('') + '</tbody></table>' + moved; }
  // 11/21 (owner: "when you save a betslip when the betslip is open there's a popup or something more obvious instead of having to scroll
  // down and save"): Save used to drop a small name box above the Saved list, below the fold of the open slip, and confirm with one line
  // of grey text. It now opens a box in the middle of the screen - name, Save, then a plain "Saved" with where to find it - and the open
  // slip on a phone has its own Save button pinned beside FanDuel.
  function svPop(html){ var old = document.querySelector('.svpop'); if(old) old.remove();
    var ov = document.createElement('div'); ov.className = 'svpop'; ov.innerHTML = '<div class="svbox namebox" role="dialog" aria-modal="true" aria-label="Save this slip">' + html + '</div>'; document.body.appendChild(ov);
    ov.addEventListener('click', function(e){ if(e.target === ov || (e.target.closest && e.target.closest('.cx, .dn'))) ov.remove(); });
    document.addEventListener('keydown', function esc0(e){ if(e.key === 'Escape'){ ov.remove(); document.removeEventListener('keydown', esc0); } });
    return ov; }
  function saveFlow(){ var ks = curKeys(); if(!ks.length){ $('#fdnote').textContent = 'Add a leg or two first.'; svPop('<h3>Nothing to save yet</h3><p>Add a leg or two first.</p><div class="svbt"><button type="button" class="pri dn">OK</button></div>'); return; }
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){   /* 12/1: the slip also holds another sport's legs - it is one bet, saved whole in the mixed list My BetSweep grades leg by leg (sport_slip.XJS keep) */
      var xcl = []; try { xcl = legsForKeys(ks, gmapOf(Object.keys(sel))) || []; } catch(e){}
      var xr = BSX.keep({w: D.week, nfl: ks.map(function(k, i){ var l = xcl[i] || {}, a = String(k).split('|'); return {k: k, n: a[0], l: a.slice(1).join(' '), p: l.p > 0 ? l.p : 0.5, o: l.o != null ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null}; })});
      $('#fdnote').textContent = xr ? 'Saved with its other-sport legs.' : 'This browser would not save it.'; svPop(xr ? '<h3>Saved</h3><p><b>' + esc(xr.name) + '</b> has legs from more than one sport, so it is under Other sports and mixed slips on My BetSweep, graded leg by leg.</p><div class="svbt"><a href="/me/#xslips">My BetSweep</a><button type="button" class="pri dn">OK</button></div>' : '<h3>Not saved</h3><p>This browser would not save it.</p><div class="svbt"><button type="button" class="pri dn">OK</button></div>'); return; }
    var cg = gmapOf(Object.keys(sel));   // which game each shared total key means in this slip
    var all = savedSlips(), dup = all.filter(function(s){ return sameSet(s.keys, ks) && JSON.stringify(s.g || {}) === JSON.stringify(cg); })[0];
    if (dup){ $('#fdnote').textContent = 'Already saved as "' + (dup.name||'Slip') + '".'; renderSaved(); svPop('<h3>Already saved</h3><p>This slip is saved as <b>' + esc(dup.name || 'Slip') + '</b>. It is in Saved slips and on My BetSweep.</p><div class="svbt"><a href="/me/">My BetSweep</a><button type="button" class="pri dn">OK</button></div>'); return; }
    var pr = priceKeys(ks, cg); var dflt = 'Slip ' + (all.length + 1) + (pr ? ' · ' + decToAm(pr.bookDec) : '');
    var ov = svPop('<h3>Save this slip</h3><p class="svsub">' + ks.length + ' leg' + (ks.length === 1 ? '' : 's') + (pr ? ' · FanDuel ' + decToAm(pr.bookDec) : '') + '</p><label>Name<input type="text" value="' + esc(dflt) + '" aria-label="slip name" maxlength="60"></label><div class="svbt"><button type="button" class="cx">Cancel</button><button type="button" class="pri">Save</button></div>');
    var inp = ov.querySelector('input'); try{ inp.focus(); inp.select(); }catch(e){}
    function done(){ var name = inp.value.trim() || dflt; var px = {}; var cl = legsForKeys(ks, cg); ks.forEach(function(k, n){ var l = cl[n]; if(l && l.o != null) px[k] = {o: l.o, p: l.p}; });   // audit 11/10: was byKey (not defined on this page), so Save threw and nothing was saved
      all.push({id: 'b' + Date.now().toString(36), name: name, keys: ks, odds: pr ? +decToAm(pr.bookDec).replace('+','') : null, stake: 1, fd: pr ? pr.fd : null, fair: pr ? Math.round(pr.fair*10000)/10000 : null, px: px, g: cg, saved: Date.now()}); writeSlips(all); renderSaved(); $('#fdnote').textContent = 'Saved. It is on My BetSweep too, graded after the games.';
      ov.querySelector('.svbox').innerHTML = '<div class="svok" aria-hidden="true">✓</div><h3>Saved</h3><p><b>' + esc(name) + '</b> is in Saved slips and on My BetSweep, where it is graded after the games.</p><div class="svbt"><a href="/me/">My BetSweep</a><button type="button" class="pri dn">Done</button></div>';
      var d = ov.querySelector('.dn'); try{ d.focus(); }catch(e){} }
    ov.querySelector('.pri').addEventListener('click', function(e){ e.stopPropagation(); done(); }); inp.addEventListener('keydown', function(e){ if(e.key==='Enter') done(); }); }
  $('#savesl').addEventListener('click', saveFlow);
  (function(){ var p = $('#savepin'); if(p) p.addEventListener('click', saveFlow); })();
  $('#savedList').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return;
    if (b.dataset.tog){ var id = b.dataset.tog, row = b.closest('tr').nextElementSibling; SLOPEN[id] = !SLOPEN[id]; if(row && row.classList.contains('lgrow')) row.hidden = !SLOPEN[id]; b.classList.toggle('on', !!SLOPEN[id]); b.setAttribute('aria-expanded', SLOPEN[id] ? 'true' : 'false'); return; }
    if (b.dataset.load){ var s = savedSlips().filter(function(x){ return x.id === b.dataset.load; })[0]; if(!s) return; sel = {}; extraKeys = []; var ixs = resolveKeys(s.keys, s.g); s.keys.forEach(function(k, n){ if (ixs[n] != null) sel[ixs[n]] = true; else extraKeys.push(k); }); save(); renderList(); renderSlip(); window.scrollTo({top: $('#slipLegs').getBoundingClientRect().top + scrollY - 120, behavior: 'smooth'}); }
    if (b.dataset.del){ writeSlips(savedSlips().filter(function(x){ return x.id !== b.dataset.del; })); renderSaved(); } });
  document.addEventListener('bs-account', renderSaved);
  window.addEventListener('storage', function(e){ if(e.key === SLKEY) renderSaved(); });   // the Live page or My BetSweep marked a slip decided in another tab
  setInterval(function(){ if(savedSlips().length && !document.querySelector('.svpop')) renderSaved(); }, 60000);   // a slip leaves the list at its kickoff without a reload
  function slipText(){
    var ls = slipLegs(); if(!ls.length) return '';
    var sp = slipPrice(ls), bookDec = sp.d, fair = joint(ls);
    return 'BetSweep slip · Week ' + D.week + '\n' + ls.map(function(l){ return '• ' + legText(l) + ' (' + am(l.o) + ') — ' + (l.nm ? 'no model read (FanDuel ' + pc(l.bk) + ')' : 'model ' + pc(l.p) + ' vs book ' + pc(l.bk)); }).join('\n') + '\nFanDuel ' + (sp.same && !sp.quoted ? 'about ' : '') + decToAm(bookDec) + (sp.quoted ? ' (FanDuel\'s same-game price)' : sp.same ? ' (same-game estimate)' : '') + ' · model fair ' + toAm(fair) + ' (' + pc(fair) + ')\nbetsweep.co';
  }

  $('#copy').addEventListener('click', function(){
    var txt = slipText(); if(!txt) return;
    var done = function(ok){ $('#copy').textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function(){ $('#copy').textContent = 'Copy slip'; }, 1800); };
    if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function(){ done(true); }, function(){ done(false); }); else done(false);
  });
  $$('.quick button').forEach(function(b){ b.addEventListener('click', function(){ quick(b.dataset.k); }); });
  (function(){ var t = null; var rng = $('#tgtRange');
    rng.addEventListener('input', function(){ $('#tgtVal').textContent = decToAm(sliderToDec(+rng.value)); clearTimeout(t); t = setTimeout(function(){ retarget(sliderToDec(+rng.value)); }, 120); });
  })();
  $('.slipbar').addEventListener('click', function(){ $('.slipwrap').classList.toggle('open'); });
  // 11/14: on phones the slip is a fixed bottom sheet; it lives under <body> there so the page's 1.1x phone zoom doesn't stretch it (see the CSS note)
  (function(){ var w = $('.slipwrap'); if(!w || !window.matchMedia) return; var home = w.parentNode, mark = document.createComment('slip');
    home.insertBefore(mark, w); var mq = matchMedia('(max-width:900px)');
    function place(){ if(mq.matches){ if(w.parentNode !== document.body) document.body.appendChild(w); } else if(w.parentNode !== home){ home.insertBefore(w, mark); w.classList.remove('open'); } }
    place(); if(mq.addEventListener) mq.addEventListener('change', place); else if(mq.addListener) mq.addListener(place); })();
  // owner 11/1: a FanDuel slip loaded from My BetSweep lands here (#slip) - open the slip and say which legs could not come along
  try{ var imn = sessionStorage.getItem('bs_impnote'); if (imn){ sessionStorage.removeItem('bs_impnote'); setTimeout(function(){ var fn = $('#fdnote'); if (fn) fn.textContent = imn; }, 900); } }catch(e){}
  if (location.hash === '#slip') $('.slipwrap').classList.add('open');
  // 11/16 (alpha plan step 3): a slip read from a screenshot on Social arrives to be posted - open the post form once the slip is in.
  // Only for a flag set in the last two minutes, and only when the slip on the page is exactly the legs that were read.
  try{ var pnow = JSON.parse(sessionStorage.getItem('bs_postnow') || 'null');
    if (pnow && Date.now() - (+pnow.t || 0) < 120e3 && location.hash === '#slip') setTimeout(function(){
      var ks = slipLegs().map(legKey).sort(), b = document.getElementById('postsl');
      if (b && ks.length && pnow.keys && pnow.keys.length === ks.length && pnow.keys.every(function(k, i){ return k === ks[i]; })) b.click(); }, 1200); }catch(e){}
  function toggleHelp(force){ var h = $('#help'); h.hidden = force === true ? false : !h.hidden; if(!h.hidden) h.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }
  $('#helpbtn').addEventListener('click', function(){ toggleHelp(); });
  $('#legs').addEventListener('click', function(ev){ if(ev.target.closest('.edgel')) toggleHelp(true); }); $('#games').addEventListener('click', function(ev){ if(ev.target.closest('.edgel')) toggleHelp(true); });
  (function(){ var seen = false; try { seen = localStorage.getItem('bs_tip1') === '1'; } catch(e){}
    var t = $('#tip'); if(t && !seen) t.hidden = false;
    $('#tipok').addEventListener('click', function(){ t.hidden = true; try { localStorage.setItem('bs_tip1', '1'); } catch(e){} }); })();
  // ?p=Player Name (from a matchup-boards dropdown's 'All his legs'): open the search view filtered to him, every rung shown, then clear the query
  var JUMP = null; try { JUMP = new URLSearchParams(location.search).get('p'); } catch(e){}
  if(JUMP){
    st.q = JUMP; st.best = false; st.limit = 200; $('#fQ').value = JUMP; $('#fBest').checked = false;
    try { history.replaceState(null, '', location.pathname + location.hash); } catch(e){}
    setView('list'); renderSlip();
    var tgt = $('#filters'); if(tgt) setTimeout(function(){ tgt.scrollIntoView({block:'start'}); }, 50);
  } else {
    // 11/4 UX: /build/#g-BAL-JAX (Today, the boards' game chips, the player search) opens that game's card
    var gh = (location.hash || '').match(/^#g-([A-Z]{2,3}-[A-Z]{2,3})$/); if(gh && games[gh[1]]) openG[gh[1]] = true;
    try { mkRowInit(); } catch(e){}
    // owner 11/29 11:23 AM: the betslip sheet on any page sends Sweep this slip / Post to Social / Short link here as /build/#do=<tool>; the
    // slip is the shared one, so it is already loaded - open the slip and run the tool once the page is drawn
    (function(){ function doIt(){ var m = (location.hash || '').match(/^#do=(sweep|post|short|save)$/); if(!m) return;
      try { history.replaceState(history.state, '', location.pathname + location.search); } catch(e){}
      var w = document.querySelector('.slipwrap'); if(w) w.classList.add('open');
      setTimeout(function(){ var b = document.getElementById({sweep: 'sweepbtn', post: 'postsl', short: 'shortl', save: 'savesl'}[m[1]]); if(b && !b.disabled){ b.scrollIntoView({block: 'center'}); b.click(); } }, 400); }
      window.addEventListener('hashchange', doIt); setTimeout(doIt, 0); })();
    setView('games'); renderSlip();
    if(gh && games[gh[1]]) setTimeout(function(){ var el = $('#g-' + gh[1]); if(el) el.scrollIntoView({block: 'start'}); }, 80);
  }
  // 12/2 (page-speed baseline): the room kept for the two strips above the grid (.bqhold, written with the page) is given back now that
  // they are in place - same task, so nothing is drawn in between and the grid does not move
  (function(){ var h = document.getElementById('bqhold'); if(h && h.parentNode) h.parentNode.removeChild(h); })();
  // 12/2 (first_screen.py): the page now arrives with its first screen already drawn - the strips' first cards and every game's folded
  // card, as plain HTML - and this script has just drawn over it. A tap made on that first copy, before this script was in, went
  // nowhere; the page noted the last one (which button, by its own data- attribute) and it is pressed here on the real button, if it
  // was made in the last ten seconds. One tap only, and only a button the first copy had.
  (function(){ var t = window.__bsTap; window.__bsUp = 1; window.__bsTap = null; if(!t || !t.q || Date.now() - t.at > 10000) return;
    setTimeout(function(){ try { var r = document.querySelectorAll(t.z === 's' ? '#bq ' + t.q + ',#mkf ' + t.q : '#games ' + t.q), el = r[t.n] || r[0];
      if(el && !el.disabled) el.click(); } catch(e){} }, 0); })();
  // the second data file (see the note at the top): sentences into the flags they belong to - the same array objects l.fl holds, so
  // every list sees them - and the defense tables; then whatever is open is drawn again. It only fits the data it was built with
  // (same build stamp, same number of legs): a Game Desk page, which carries one game's slice whole, never takes it.
  window.__bsMore = function(M){ try {
    if(!M || D.__more || M.n !== legs.length || M.built !== D.built) return; D.__more = 1;
    legs.forEach(function(l, i){ var t = M.fh[i]; if(t && l.fh) l.fh.forEach(function(f, j){ if(t[j] != null) f[2] = t[j]; }); });
    Object.keys(M.pf || {}).forEach(function(k){ var a = PF[k], t = M.pf[k]; if(a && t) a.forEach(function(f, j){ if(t[j] != null) f[2] = t[j]; }); });
    if(M.def) D.def = M.def;
    // phase 2 (12/4): the other books' prices, on the same leg objects every list holds
    if(M.bks || M.ba) legs.forEach(function(l, i){ var x = M.bks && M.bks[i], y = M.ba && M.ba[i]; if(x) l.bks = x; if(y) l.ba = y; });
    // every drawn leg carries its flags as a hidden block, sentences included, so what is on the page is drawn again: the view and the slip
    try { if(st.view === 'list') renderList(); else renderGames(); } catch(e){}
    try { renderSlip(); } catch(e){}
  } catch(e){} };
  (function(){ var src = window.__BSM; if(!src || D.__more) return; if(window.__BS2){ window.__bsMore(window.__BS2); return; }
    var n = 0, go = function(){ var s = document.createElement('script'); s.src = src; s.async = true;
      s.onerror = function(){ if(++n < 3) setTimeout(go, 3000 * n); }; document.head.appendChild(s); };
    setTimeout(go, 0); })();
  if(ADDED){
    var msg = ADDED.ok.length ? 'Added to your slip: ' + ADDED.ok.map(function(l){ return l.pl + ' ' + (l.m === 'Anytime TD' ? 'anytime TD' : l.m === 'First TD' ? 'first TD' : lms(l) + ' ' + lnTxt(l)); }).join(', ') : '';
    if(ADDED.late.length) msg += (msg ? ' · ' : '') + 'Already kicked off, not added: ' + ADDED.late.map(function(l){ return l.pl; }).join(', ');
    if(ADDED.missing.length) msg += (msg ? ' · ' : '') + ADDED.missing.length + ' leg' + (ADDED.missing.length > 1 ? 's are' : ' is') + ' not on this board any more';
    if(msg){ var n = document.createElement('div'); n.className = 'addnote'; n.textContent = msg; document.body.appendChild(n); setTimeout(function(){ n.classList.add('out'); setTimeout(function(){ n.remove(); }, 400); }, 4200); }
    if(ADDED.ok.length && window.innerWidth <= 900) $('.slipwrap').classList.add('open');
  }
})();
"""

body = f'''<div class="bld">
 <section class="panel">
  <div class="tabs"><button type="button" id="tabGames" class="tab on">Games</button><button type="button" id="tabSearch" class="tab" aria-expanded="false" aria-controls="filters"><svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.5-3.5"></path></svg>Search<i class="car">▾</i></button><b id="count" hidden></b><button type="button" id="helpbtn" class="helpbtn qb" style="margin-left:auto" aria-label="What do the numbers mean?" title="What do the numbers mean?"><b>?</b><span>What the numbers mean</span></button></div>
  <div class="help" id="help" hidden>
   <dl>
    <div><dt>Model %</dt><dd>How often BetSweep expects this leg to hit: the model's history-adjusted hit rate for that line, blended half-and-half with what FanDuel's price implies. The blend is there because on the graded pre-kickoff legs the raw model ran overconfident where it disagreed with the price; the half-way number has scored better two weeks running.</dd></div>
    <div><dt>Book %</dt><dd>How often it <em>has</em> to hit for FanDuel's price to break even. −110 means 52.4%; +200 means 33.3%. The book builds its margin in here.</dd></div>
    <div><dt>Edge</dt><dd><b>Model % minus Book %</b>, in percentage points. +7.0 means the model thinks the leg hits 7 points more often than the price requires — you're being paid more than the risk deserves. Negative means FanDuel is charging more than the leg is worth. Rough guide: <b>+1 and up</b> is value, <b>+2.5 and up</b> is strong value, between −1 and +1 is a fair price, below −1 is a pass. Edge is the main sort because it's the number that makes money over time, not the hit rate on its own.</dd></div>
    <div><dt>Fair</dt><dd>The odds the model would set for the whole slip. If FanDuel's price is longer than fair, the parlay has edge; the "take it at … or better" line leaves a 5% cushion for line movement.</dd></div>
    <div><dt>EV per $1</dt><dd>Expected profit per dollar staked if the model is right: model hit chance × payout − 1. Positive is good; it is an average over many bets, not a promise on this one.</dd></div>
    <div><dt>Last 5 dots</dt><dd>Did he clear the selected line in each of his last five games, newest first. Tap for the full panel and what the defense has allowed.</dd></div>
    <div><dt>Game lines</dt><dd>The six buttons on each scorecard are FanDuel's moneyline, spread and total. The model prices them from its projected score, worked out under each game ending and mixed by the script odds, then pulled halfway toward FanDuel's no-vig price because the model's team scores have not been back-tested against closing lines yet. The small number is the edge in percentage points. "Mkt" means a consensus price from the schedule feed, not FanDuel's. A spread or total where model and market differ by 4+ points carries a risk flag.</dd></div>
    <div><dt>Live / Final</dt><dd>At kickoff a game's legs lock (you can still remove them from your slip) and the card shows LIVE with the score and last play; once it goes final it drops below the games still to come.</dd></div>
   </dl>
  </div>
  <div class="filters" id="filters" hidden>
   <input id="fQ" type="search" placeholder="Search player or team" autocomplete="off">
   <select id="fGame" aria-label="game"><option value="all">All games</option></select>
   <select id="fMarket" aria-label="market"><option value="all">All markets</option><option value="UNDERS">Unders</option><option>Anytime TD</option><option>First TD</option><option>Receiving Yards</option><option>Receptions</option><option>Rushing Yards</option><option>Rush + Rec Yards</option><option>Passing Yards</option><option>Passing TDs</option><option>Longest Reception</option><option>Moneyline</option><option>Spread</option><option>Total</option></select>
   <select id="fPos" aria-label="position"><option value="all">All positions</option><option>QB</option><option>RB</option><option>WR</option><option>TE</option></select>
   <span class="seg" id="fOdds"><button type="button" class="on" data-v="all">Any odds</button><button type="button" data-v="anchor">Anchors ≤ −200</button><button type="button" data-v="mid">−200 to +200</button><button type="button" data-v="long">+200 and up</button></span>
   <select id="fSort" aria-label="sort"><option value="edge">Sort: edge</option><option value="model">Sort: model %</option><option value="odds">Sort: odds</option><option value="kick">Sort: kickoff</option></select>
   <label><input id="fClean" type="checkbox"> clean legs only (hide flagged)</label>
   <label title="Only the Model's Best tier: plus-money legs where the model is 5+ pts over the price, lines near even money where it is 8+ pts off FanDuel, TDs the model likes, and 65%+ legs at a fair price"><input id="fTier" type="checkbox"> <b>Model's Best</b> only</label>
   <label title="Opponent ranks top 12 in allowing this stat to this position, both this season and over the last 3 weeks (#1 allows the most). Game lines have no matchup rank and drop out."><input id="fSoft" type="checkbox"> soft matchups only</label>
   <label title="His offense AND the opposing defense both green for this stat (both top 10), or offense middling (11-21) with the defense top 5. #1 = produces / allows the most. Unders flip it."><input id="fGreen" type="checkbox"> green matchups (off + def)</label>
   <label title="Primary roles only, line at 30–60% of the projection, −130 to −400, model not fading it, no role risk, no cold streak. Ranked by probability - the parlay-anchor strategy, not an edge hunt."><input id="fFloor" type="checkbox"> floor legs (anchors)</label>
   <select id="fSnaps" aria-label="minimum projected snap share" title="Hide legs whose projected offensive snap share (nflverse snaps, recency-weighted, redistributed for same-position absences and returners) is below the threshold. Legs with no snap projection (no 2026 snaps: fill-in starters, returners from 2025, game lines) stay visible under 'any' and are hidden under every threshold."><option value="0">Min snaps: any</option><option value="0.4">Min snaps: 40%</option><option value="0.55">Min snaps: 55%</option><option value="0.7">Min snaps: 70%</option></select>
   <label><input id="fBest" type="checkbox" checked> one box per player (his best line; the slider still reaches every line)</label>
   <button type="button" id="fReset" class="reset">Reset filters</button>
  </div>
  <div class="games" id="games"></div>
  <div class="tip" id="tip" hidden><b>How to dig in</b><span class="ex"><u>All props</u> opens every market for a player</span><span class="ex">Slide to change the line; Over / Under switches sides</span><span class="ex">Tap a stat or its dots <span class="l5"><i class="ok"></i><i class="no"></i><i class="ok"></i><i class="ok"></i><i class="no"></i></span> for his last 5 games and the defense's</span><button type="button" id="tipok">Got it</button></div>
  <ul class="legs" id="legs"></ul>
  <button type="button" class="more" id="more" style="background:none;border:0;cursor:pointer;width:100%;text-align:left"></button>
 </section>
 <aside class="slipwrap">
  <div class="slipbar" role="button" aria-label="open slip"><b>Your slip</b><span class="n">0</span></div>
  <section class="panel slip">
   <h2>Your slip <span class="n" style="margin-left:auto;background:var(--red);color:#fff;border-radius:99px;padding:1px 8px;font-size:12px"></span></h2>
   <div class="price" id="price"></div>
   <div class="tgt" id="tgt" hidden>
    <div class="row"><span>Target FanDuel price</span><b id="tgtVal">—</b></div>
    <input type="range" id="tgtRange" min="0" max="1000" step="1" aria-label="target FanDuel price">
    <div class="ends"><span id="tgtMin"></span><span>drag to re-pick lines</span><span id="tgtMax"></span></div>
    <p class="hint" id="tgtHint" hidden>Moves the ‹ › faders for you: every leg with a ladder is re-picked so the slip's FanDuel price lands near the target, keeping the best model edge among the ways to get there.</p>
   </div>
   <ul id="slipLegs" class="legs2"></ul>
   <div class="snotes" id="snotes" hidden></div>
   <div class="acts books3"><a class="fd" id="sendfd" href="#" target="_blank" rel="noopener" aria-disabled="true">Bet on FanDuel</a><a class="fd dk" id="senddk" href="#" target="_blank" rel="noopener" aria-disabled="true" style="display:none">DraftKings</a><a class="fd hr" id="sendhr" href="#" target="_blank" rel="noopener" aria-disabled="true" style="display:none">Hard Rock</a><button type="button" class="pri" id="savepin">Save</button></div>
   <p class="note" id="fdnote" style="padding-top:0"></p>
   <div class="acts tools2"><button type="button" class="pri save2" id="savesl">Save</button><button type="button" id="sweepbtn" title="A plain verdict on this slip: its chance against its price, the weakest leg and an easier swap">Sweep this slip</button><button type="button" class="social" id="postsl" title="Post this slip to BetSweep Social for others to tail and upvote">Post to Social</button><button type="button" class="pri" id="copy">Copy</button>{SHORTL.BTN_HTML}<button type="button" id="clear">Clear</button></div>
   <div class="sweepv" id="sweepv" hidden></div>
   <details class="more2" id="slipMore"><summary><b>More numbers</b><small>fair odds, edge, payout, warnings</small></summary><div class="price pm2" id="priceMore"></div><div class="take" id="take" style="display:none"></div><div class="flags" id="flags"></div></details>
   <details class="buildbox more2" id="buildBox"><summary><b>Build a slip for me</b><small>quick builds · pick a target price</small><i class="car">▾</i></summary>
   <div class="quick"><button type="button" data-k="sweep" title="The house slip: three low-risk player overs priced -130 to -199 that hold up in the likeliest game script">Daily Sweep 3</button><button type="button" data-k="anchor">Anchor 3</button><button type="button" data-k="value">Value 4</button><button type="button" data-k="moon">Moonshot 5</button><span class="note" style="padding:4px 0 0;flex-basis:100%">Quick builds use clean legs (player props and game lines), one per player, one per game when "All games" is selected. Daily Sweep 3 is the house slip: low-risk player overs at -130 to -199 that fit the likeliest script. Edit freely.</span></div>
   <div class="gen" id="gen">
    <div class="grow"><b>Build me a</b><input id="genT" type="text" inputmode="numeric" value="+500" aria-label="target odds"><span class="presets"><button type="button" data-t="+150">+150</button><button type="button" data-t="+300">+300</button><button type="button" data-t="+500">+500</button><button type="button" data-t="+1000">+1000</button><button type="button" data-t="+5000">+5000</button></span></div>
    <div class="grow opts"><label><input id="genClean" type="checkbox" checked> clean legs</label><label><input id="genSoft" type="checkbox"> soft matchups</label><label title="Only legs with a green matchup on both sides (offense + defense)"><input id="genGreen" type="checkbox"> green matchups</label><label>legs <select id="genN"><option>3</option><option selected>4</option><option>5</option><option>6</option><option value="7">7 (long shot)</option><option value="8">8 (long shot)</option></select></label><input id="genX" type="text" placeholder="leave out a player (e.g. Walker)" aria-label="leave out players"></div>
    <div class="grow"><button type="button" class="btn" id="genGo">Find it</button><span class="note" id="genScope"></span></div>
    <div id="genOut"></div>
   </div>
   </details>
   <details class="more2" id="savedBox"><summary><b>Saved slips</b><small id="savedN">build a few, compare, send the one you like</small></summary>
   <div class="saved" id="saved"><h3>Saved slips <small>build a few, compare, send the one you like · <a href="/me/#import" style="color:inherit">import a FanDuel screenshot</a></small></h3><div id="savedList"></div></div>
   </details>
   <details class="more2"><summary><b>How the slip is priced</b></summary>
   <p class="note" id="bknote" style="padding-top:0"></p>
   <p class="note" style="padding-top:0">DraftKings and Hard Rock load the same legs on their betslip at their price (nearest line where they don't post ours - the note above lists any). Model, edges and grading stay against FanDuel.</p>
   <p class="note">Model % is the model's history-adjusted hit rate for that line, blended 50/50 with FanDuel's price (see "What do the numbers mean?"); book % is what FanDuel's price implies; edge is the difference in points (positive = the price pays more than the risk deserves). "Fair" prices the whole combination: legs from different games are independent, legs from the same game are linked with the model's correlations (receptions ↔ receiving yards, QB ↔ his receivers, and so on). Odds move; this page was built {stamp} CT. Information only, not a guarantee — 21+, please bet responsibly.</p>
   </details>
  </section>
 </aside>
</div>
{SOCIAL.POST_HTML}<style>{SOCIAL.POST_CSS}</style>
<script>window.__BS = {json.dumps(DATA_PAGE, separators=(",", ":"))};</script>
<script>(function(D){{ if(!D || !D.wt) return; var T = D.wt; (D.legs || []).forEach(function(l){{ if(Array.isArray(l.w)) l.w = l.w.map(function(i){{ return T[i]; }}).join("; "); }}); }})(window.__BS);</script>
<script>window.__BSM = {json.dumps(("/build/" + MORE_NAME) if MORE_NAME else "")};</script>
<script>window.__BSG = /*bs:gmap*/null;</script>
<script>{LIVE.LIVE_JS}</script>
<script>{BOOKS.BOOKS_JS}</script>
<script>/*XSLIPJS*/</script>
<script>{BUILDER_JS.replace('__HM_TEAMS__', ' '.join(__import__('helmets').TEAMS)).replace('__PLUS_TXT__', _PLUS_TXT).replace('__EVEN_TXT__', _TIER_TXT['even']).replace('__TD_TXT__', _TIER_TXT['td']).replace('__SAFE_TXT__', _TIER_TXT['safe']).replace('__FAV_TXT__', _FS['fav'])}</script>'''

_NOW_MS = __import__("time").time() * 1000   # 11/16: games still to be played lead the chip row; a played game's chip is dimmed (template: nav a.played)
page = (open(os.path.join(HERE, "template.html")).read()
        .replace("<title>BetSweep Matchup Boards</title>", "<title>BetSweep Parlay Builder</title>")
        .replace("<h1>Week {{WEEK}} · <b>Matchup Boards</b></h1>", "<h1>Week {{WEEK}} · <b>Parlay Builder</b></h1>")
        .replace("</style>", BUILDER_CSS + LIVE.LIVE_CSS + BOOKS.BOOKS_CSS + "\n</style>", 1)
        .replace("{{DESC}}", f"Every FanDuel player prop on the Week {WEEK} slate, priced against the model. Filter to what you like, tap legs into a slip, and see the model's fair odds for the whole parlay next to FanDuel's. Built {stamp} CT.")
        .replace("{{NAV}}", '<a href="https://claude.ai/artifact/RTTqiN3sdMHGgojimQ9hZv" class="tool">Matchup Boards →</a> <!--bs:trl-->' + " ".join(f'<a href="#g-{g["gid"]}"{" class=\"played\"" if (g.get("ko") or 0) and g["ko"] < _NOW_MS else ""}>{g["a"]}·{g["b"]}</a>' for g in sorted(GAMES, key=lambda g: (1 if (g.get("ko") or 0) and g["ko"] < _NOW_MS else 0, g.get("ko") or 0)))).replace("{{CARDS}}", body)
        .replace("{{LOGO}}", LOGO).replace("{{BANNER}}", BANNER).replace("{{WEEK}}", str(WEEK)).replace("{{STAMP}}", stamp).replace("{{ARCHIVE}}", ""))
page = re.sub(r'<div class="key">.*?</div>\n', '', page, count=1, flags=re.S)
# 12/2 (page-speed baseline, tests/web_vitals.py): the best-legs strip and the market row are drawn by the script above the grid once the
# data file is in. Until then the grid sat where they would go, and on a slow phone it then dropped 514px in one move (layout shift
# 0.19; "good" is under 0.10). The page now keeps that room from the first paint (.bqhold: the two strips' height at each width) and
# the script gives it back as it draws them. The grid is a screen tall while it waits, so the footer is not in sight to be pushed.
_HOLD = ('<div id="bqhold" class="bqhold" aria-hidden="true"></div><script>setTimeout(function(){var h=document.getElementById("bqhold");if(h)h.remove()},15000)</script>\n' if DATA.get("sug") else "")
page = page.replace('<div class="grid">', _HOLD + '<div class="grid" style="display:block;min-height:100vh">', 1)
page += SOCIAL.POST_JS + SHORTL.BTN_JS
out = os.path.join(OUT, "builder.html"); open(out, "w").write(page)
json.dump(DATA, open(os.path.join(OUT, "builder_data.json"), "w"), separators=(",", ":"))   # for build_live.py
# 12/4: this week's main line, price and projection per player|market, one point per build that changed them (projtrail.py)
try:
    import projtrail as _PT
    _ptT, _ptn = _PT.update(OUT, DATA["week"], DATA["legs"], DATA["games"])
    print(f"projection trail: {_ptn} new point(s), {len(_ptT['k'])} player-markets on file -> out/data/{_PT.fname(DATA['week'])}")
except Exception as _e: print("note: projection trail not updated:", _e)
# the second data file, and its name beside it for build_site.py (no file when the split did not happen)
for _f in ("builder_more.js", "builder_more.name"):
    try: os.remove(os.path.join(OUT, _f))
    except OSError: pass
if MORE_BODY:
    open(os.path.join(OUT, "builder_more.js"), "w").write(MORE_BODY); open(os.path.join(OUT, "builder_more.name"), "w").write(MORE_NAME)
# 11/28 (owner: "Yes all of them" - the slip's chance on the home betslip bar): what the slip maths between the SLIPMATH marks needs to
# price any slip, and nothing else - each leg under its slip key (the first leg with that key, as KEYIDX has it), the correlation tables,
# the same-game fit and the kickoffs. build_site.py publishes it as /b/slip.json; the home pages fetch it once a slip has a leg.
try:
    import why as _WHYS
    _sk = {}; _sb = {}; _swl = []
    for _l in LEGS + NM:   # 12/5: and the price-only legs, so a slip holding one prices and opens anywhere
        _k = f'{_l["pl"]}|{_l["m"]}|{int(_mth.floor(float(_l.get("ln") or 1) + 0.5))}'   # legKey(): Math.round(l.ln || 1)
        if _k in _sk: continue
        # 11/28 (the betslip that opens anywhere): what the page's own riskScore() starts from - the plain sum of the leg's flag weights and
        # whether it carries a tag that never washes out (sweep.risk_parts). The sheet adds what is live exactly as the page does (a price
        # that drifted, the injury / weather / owner list in risk.js), so its tag is the builder's at that moment wherever it is opened.
        try: _rs, _rh = _SWP.risk_parts(_l, DATA); _rt = _SWP.risk_tag(_SWP.risk_score(_l, DATA))
        except Exception: _rs, _rh, _rt = 0, False, ""
        # and, for a tagged leg, the name of the strongest thing against it - the label of the first "against" line its card shows (why.py:
        # "Backup QB", "Fringe role", "Tough matchup"). A number into the file's own short list ("why"), 0 when the card has no such line.
        _wy = 0
        if _rt:
            try:
                _wl = next((r[1] for r in _WHYS.reasons(_l, PF) if r[0] == "bad"), "")
                if _wl:
                    if _wl not in _swl: _swl.append(_wl)
                    _wy = _swl.index(_wl) + 1
            except Exception: _wy = 0
        _sk[_k] = [_l["i"], _l["p"], _l["o"], _l.get("bk"), _l["g"], _l.get("c") or "", _l.get("tm") or "", 1 if _l.get("u") else 0, _l.get("ln"), _l.get("gl") or 0, _rs, _wy, 1 if _rh else 0] + ([1] if _l.get("nm") else [])   # [13] 12/5: a price-only leg
        _fd = _l.get("fd") or {}; _row = [_fd.get("m") or 0, _fd.get("s") or 0]
        for _b in ("dk", "hr"):
            _x = (_l.get("bks") or {}).get(_b); _a = (_l.get("ba") or {}).get(_b)
            _row.append([_x["s"], _x.get("o")] if _x and _x.get("s") else ([_a["s"], _a.get("o"), _a.get("ln")] if _a and _a.get("s") else 0))
        _sb[_k] = _row
    def _gname(g): return f'{g["away"]} @ {g["home"]}' if (g.get("home") and g.get("away") and not g.get("nt")) else f'{g["a"]} vs {g["b"]}'
    json.dump({"week": DATA["week"], "corr": DATA.get("corr") or {}, "glcorr": DATA.get("glcorr") or {}, "sgp": DATA.get("sgp"), "ko": {g["gid"]: g.get("ko") for g in DATA["games"]}, "gs": {g["gid"]: g.get("sort") or "" for g in DATA["games"]},
               "gn": {g["gid"]: _gname(g) for g in DATA["games"]}, "why": _swl, "legs": _sk},
              open(os.path.join(OUT, "slip_legs.json"), "w"), separators=(",", ":"))
    # the same keys' ids at each book - FanDuel's market and selection, DraftKings' and Hard Rock's selection at the exact rung ([id, price])
    # or at the book's nearest line ([id, price, line]) - fetched only when the betslip is opened (/b/slipbk.json)
    json.dump({"week": DATA["week"], "legs": _sb}, open(os.path.join(OUT, "slip_books.json"), "w"), separators=(",", ":"))
    print(f"wrote out/slip_legs.json and out/slip_books.json: {len(_sk)} slip keys for the betslip bar and the betslip that opens anywhere")
except Exception as _e: print("warn: slip_legs.json skipped:", _e)
print(f"game lines: {NGL} legs ({NGL_FD} FanDuel-priced, {NGL - NGL_FD} consensus, {NALT} alternate spreads/totals)")
print(f"wrote {out}: {len(LEGS)} legs, {len(GAMES)} games, week {WEEK}, {NLINK} with FanDuel links, {NFTD} first-TD legs")
