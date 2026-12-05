#!/usr/bin/env python3
"""build_team.py - BetSweep "Fantasy" (was My Team): import a Sleeper league in the browser and grade it against the model.

Inputs (in/, fetched by prep.py from the Sheet):
  proj_qb.json  'AUTO - QB Projections'!A1:AS300   proj_rb.json 'AUTO - RB Projections'!A1:BD300
  proj_wr.json  'AUTO - WR Projections'!A1:AV300   proj_te.json 'AUTO - TE Projections'!A1:AR250
  proj_k.json   'AUTO - Kicker Projections'!A1:P100  proj_dst.json 'AUTO - DST Projections'!A1:M50
  eligible.json 'V1 - Eligible Fantasy Projections'!A1:I650 (NFL.com designations), avail.json, boards.json (week), games.csv (kickoffs), ranks.json (defense ranks)
Sleeper's public API is called from the visitor's browser (read-only, no login); nothing is sent anywhere else.
Writes out/team.html. Full-PPR model points are re-scored per league from the stat projections.
"""
import json, html, re, csv, datetime, os
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
E = html.escape
def vals(n): return json.load(open(os.path.join(IN, n)))["values"]
def num(x):
    try: return float(str(x).replace(",", "").replace("%", "").replace("+", ""))
    except Exception: return None
exec(open(os.path.join(HERE, "brand.py")).read())
# 11/18: save every league's roster for the Sunday / Saturday pushes. Needs the push/slip-alerts.ts of 11/18 deployed (one push per
# person; tests/fantasy_push.py) - the function before it sent one push per league. See RUNBOOK "11/18, 10:35 AM".
# ON since 11/18 12:34 PM CT on the owner's word: "Updated slip alerts. Change private policy." (the Privacy Policy sentence changed in
# the same build - build_legal.py). If the function is ever rolled back to an older copy, turn this off in the same breath.
ALL_LEAGUE_ALERTS = True
boards = vals("boards.json"); WEEK = int(float(boards[1][1]))

def col(h, name):
    try: return h.index(name)
    except ValueError: return None
def nz(v): return round(v, 2) if v is not None else 0

PLAYERS = []
# QB
v = vals("proj_qb.json"); h = v[0]; c = {k: col(h, k) for k in ("Player", "Team", "Opponent", "Proj Pass Yds", "Proj Pass TD", "Proj Rush Yds", "Proj Rush TD", "Proj Fantasy Pts", "Proj INT", "Weekly Active", "Effective Weekly Role", "Availability Override", "Status", "Role Reason")}
for r in v[1:]:
    if len(r) <= c["Proj Fantasy Pts"] or not r[0]: continue
    g = lambda k: r[c[k]] if c[k] is not None and c[k] < len(r) else ""
    PLAYERS.append({"n": r[0], "t": r[1], "p": "QB", "o": g("Opponent"), "fp": nz(num(g("Proj Fantasy Pts"))), "py": nz(num(g("Proj Pass Yds"))), "ptd": nz(num(g("Proj Pass TD"))),
                    "int": nz(num(g("Proj INT"))), "ry": nz(num(g("Proj Rush Yds"))), "rtd": nz(num(g("Proj Rush TD"))), "rec": 0, "rcy": 0, "rctd": 0,
                    "act": str(g("Weekly Active")).upper() == "YES", "role": g("Effective Weekly Role"), "av": g("Availability Override"), "st": g("Status")})
# Replacement starters with no game log (fillin.py): the real starter takes the stand-in's QB row, same projection, role tagged
try:
    import fillin as FILLIN
    for f in FILLIN.load(IN, WEEK):
        for q in PLAYERS:
            if q["p"] == "QB" and q["n"] == f["standin"] and q["t"] == f["team"]: q["n"] = f["player"]; q["role"] = "FILL-IN STARTER (for " + f["for"] + ")"
except Exception as e: print("warn: fill-in starters skipped:", e)
# RB / WR / TE: receptions implied by the full-PPR total (model FP = 0.1*yds + 6*TD + 1*rec)
for fn, pos in (("proj_rb.json", "RB"), ("proj_wr.json", "WR"), ("proj_te.json", "TE")):
    v = vals(fn); h = v[0]; c = {k: col(h, k) for k in ("Opponent", "Proj Rush Yds", "Proj Rec Yds", "Proj Rush TD", "Proj Rec TD", "Proj Fantasy Pts", "Weekly Active", "Effective Weekly Role", "Availability Override", "Status")}
    for r in v[1:]:
        if len(r) <= c["Proj Fantasy Pts"] or not r[0]: continue
        g = lambda k: r[c[k]] if c[k] is not None and c[k] < len(r) else ""
        fp = num(g("Proj Fantasy Pts")) or 0; ry = num(g("Proj Rush Yds")) or 0; rcy = num(g("Proj Rec Yds")) or 0; rtd = num(g("Proj Rush TD")) or 0; rctd = num(g("Proj Rec TD")) or 0
        rec = max(0.0, fp - 0.1 * (ry + rcy) - 6 * (rtd + rctd))
        PLAYERS.append({"n": r[0], "t": r[1], "p": pos, "o": g("Opponent"), "fp": nz(fp), "py": 0, "ptd": 0, "int": 0, "ry": nz(ry), "rtd": nz(rtd), "rec": nz(rec), "rcy": nz(rcy), "rctd": nz(rctd),
                        "act": str(g("Weekly Active")).upper() == "YES", "role": g("Effective Weekly Role"), "av": g("Availability Override"), "st": g("Status")})
# K
v = vals("proj_k.json"); h = v[0]; ck = col(h, "Projected Kick Pts"); cs = col(h, "Status")
for r in v[1:]:
    if len(r) <= ck or not r[0]: continue
    fp = num(r[ck]) or 0
    PLAYERS.append({"n": r[0], "t": r[1], "p": "K", "o": r[2], "fp": nz(fp), "py": 0, "ptd": 0, "int": 0, "ry": 0, "rtd": 0, "rec": 0, "rcy": 0, "rctd": 0, "act": r[2] != "BYE" and fp > 0, "role": "K", "av": "", "st": r[cs] if cs is not None and cs < len(r) else ""})
# DST (team code as the name; Sleeper uses team codes for DEF, LAR for the Rams)
v = vals("proj_dst.json"); h = v[0]; cd = col(h, "Projected DST FP")
for r in v[1:]:
    if not r or not r[0] or r[0] == "Team": continue
    fp = num(r[cd]) if cd is not None and cd < len(r) else None
    t = r[0]
    PLAYERS.append({"n": t, "t": t, "p": "DEF", "o": r[1], "fp": nz(fp), "py": 0, "ptd": 0, "int": 0, "ry": 0, "rtd": 0, "rec": 0, "rcy": 0, "rctd": 0, "act": r[1] != "BYE" and bool(fp), "role": "DEF", "av": "", "st": ""})

# availability overrides: NFL.com designations (V1 - Eligible) and the model's weekly availability tab
ELIG = {}
_OPPN = {(p["n"], p["p"]): str(p["o"]).replace("LAR", "LA") for p in PLAYERS}
try:
    for r in vals("eligible.json"):
        # owner 11/1: the V1 tab can be weeks stale (Week 8 still carried Week 6 opponents and marked Saquon Barkley / Stefon Diggs OUT) -
        # a designation only counts when its opponent is this week's opponent
        if len(r) >= 6 and r[0] and r[5] and r[5] not in ("ACTIVE", "Eligibility") and _OPPN.get((r[0], r[2])) in (None, str(r[3]).replace("LAR", "LA")): ELIG[(r[0], r[2])] = r[5].upper()
except Exception: pass
try:
    for r in vals("avail.json")[1:]:
        if len(r) >= 5 and str(r[0]) == str(WEEK) and r[4] == "OUT": ELIG[(r[1], r[3])] = "OUT"
        elif len(r) >= 5 and str(r[0]) == str(WEEK) and r[4] in ("CLEARED", "ACTIVE", "QUESTIONABLE"): ELIG[(r[1], r[3])] = "QUESTIONABLE" if r[4] == "QUESTIONABLE" else None   # this week's availability tab wins
except Exception: pass
ELIG = {k: v for k, v in ELIG.items() if v}
SNAPS = {}
try:
    for r in vals("snaps.json")[1:]:
        if len(r) >= 10 and r[0] and num(r[9]) is not None and num(r[9]) < 0.999: SNAPS[r[0]] = (round(num(r[5]) * 100), round(num(r[4]) * 100), round((1 - num(r[9])) * 100))
except Exception: pass
# Strength of schedule (owner 10/29 "whenever you want to get to the SOS"): the same per-player multipliers the boards and Leg Board use
# (build_sos.py -> out/sos_values.json, F:I = x Pass yds, x Rush yds, x Receptions, x Rec yds; each = the two-way opponent factor over the
# sheet's own one-sided factor, so it multiplies the sheet projection directly). Yards and receptions move; TDs do not. The full-PPR model
# total moves by the stat deltas (0.04/pass yd, 0.1/rush or rec yd, 1/rec). p["sos"] = the FP delta, shown as a chip when it is 0.3+ either way.
SOS = {}
try:
    for _r in json.load(open(os.path.join(HERE, "out", "sos_values.json")))["values"]:
        if _r and _r[0]: SOS[_r[0]] = tuple((num(_r[i]) or 1.0) for i in (5, 6, 7, 8))
except Exception as e: print("note: no SOS multipliers for the fantasy / DFS pages this run:", e)
NSOS = 0
for p in PLAYERS:
    m = SOS.get(p["n"]) if p["p"] in ("QB", "RB", "WR", "TE") else None
    if not m: continue
    xp, xr, xc, xy = m; d = 0.0
    if p["p"] == "QB":
        py2 = p["py"] * xp; ry2 = p["ry"] * xr; d = 0.04 * (py2 - p["py"]) + 0.1 * (ry2 - p["ry"]); p["py"], p["ry"] = round(py2, 1), round(ry2, 1)
    else:
        ry2 = p["ry"] * xr; rcy2 = p["rcy"] * xy; rec2 = p["rec"] * xc
        d = 0.1 * (ry2 - p["ry"]) + 0.1 * (rcy2 - p["rcy"]) + 1.0 * (rec2 - p["rec"]); p["ry"], p["rcy"], p["rec"] = round(ry2, 1), round(rcy2, 1), round(rec2, 2)
    if abs(d) > 1e-9: p["fp"] = round(p["fp"] + d, 2); p["sos"] = round(d, 1); NSOS += 1
print(f"SOS applied to {NSOS} of {len(PLAYERS)} players ({sum(1 for p in PLAYERS if abs(p.get('sos') or 0) >= 0.3)} moved 0.3+ FP)")
for p in PLAYERS:
    if p["n"] in SNAPS: p["sd"] = SNAPS[p["n"]]
    e = ELIG.get((p["n"], p["p"]))
    if e in ("OUT", "IR", "DOUBTFUL", "PUP", "SUSPENDED"): p["act"] = False; p["av"] = e
    elif e == "QUESTIONABLE": p["q"] = True
# owner 11/6 Questionable translator (qtrans.py): the official report's last practice -> chance he plays; his projection is the one for the
# snaps he gets IF he plays (~88-90% of usual), and a Doubtful listing (0 of 61 played in 2024-25) takes him out of the lineup math.
try:
    import qtrans as _QT
    _QI = _QT.load(IN, WEEK); _nq = 0
    for p in PLAYERS:
        if p["p"] not in ("QB", "RB", "WR", "TE"): continue
        q = _QI.get(_QT.norm(p["n"]))
        if not q: continue
        if q["st"] == "D": p["act"] = False; p["av"] = p.get("av") or "DOUBTFUL"; continue
        p["q"] = True; p["qp"] = q["play"]; p["qps"] = q["ps"]; r = q["snap"] or 1.0
        for k in ("fp", "py", "ptd", "int", "ry", "rtd", "rec", "rcy", "rctd"):
            if isinstance(p.get(k), (int, float)): p[k] = round(p[k] * r, 2)
        _nq += 1
    print(f"questionable translator (fantasy): {_nq} players scaled, {sum(1 for q in _QI.values() if q['st'] == 'D')} doubtful")
except Exception as _e: print("warn: questionable translator (fantasy) skipped:", _e)

# owner 11/6 "Fantasy x betting" (fdimplied.py): FanDuel's ladders -> the market's expected stat line for each player (scored per league in
# the browser: "FD 13.9", and a Model / FanDuel / Blend switch) and his insurance bet for the opponent-stars card.
try:
    import fdimplied as _FDI
    _FDI.attach(PLAYERS, IN)
except Exception as _e: print("warn: FanDuel-implied fantasy stats skipped:", _e)

# kickoffs for the week (CT) so the page can say who has already played / is on Thursday
KICK = {}
KICKTS = {}   # team -> kickoff epoch ms (insurance bets disappear once the game starts)
try:
    with open(os.path.join(IN, "games.csv"), newline="") as f:
        for g in csv.DictReader(f):
            if g["season"] == "2026" and g["week"] == str(WEEK) and g["game_type"] == "REG":
                hh, mm = g["gametime"].split(":"); ct = (int(hh) - 1) % 24; ap = "PM" if ct >= 12 else "AM"; h12 = ct - 12 if ct > 12 else (12 if ct == 0 else ct)
                dt = datetime.date.fromisoformat(g["gameday"]); lab = f"{dt.strftime('%a')} {h12}:{mm} {ap}"
                KICK[g["away_team"]] = lab; KICK[g["home_team"]] = lab
                try:
                    _ts = int(datetime.datetime.fromisoformat(g["gameday"] + "T" + g["gametime"]).replace(tzinfo=__import__("zoneinfo").ZoneInfo("America/New_York")).timestamp() * 1000)
                    KICKTS[g["away_team"]] = _ts; KICKTS[g["home_team"]] = _ts
                except Exception: pass
except Exception: pass

# defense ranks for the opponent pill (season), 1 = allows the most
RANKS = {}
try:
    rr = vals("ranks.json"); DCOL = {c: i for i, c in enumerate(rr[0][1:])}
    for r in rr[1:]:
        if not r or str(r[0]).startswith("LAST 3"): break
        if r[0] in ("Defense", ""): continue
        if len(r) > 1 and num(r[1]) is not None: RANKS[r[0]] = [int(float(x)) if num(x) is not None else None for x in r[1:16]]
except Exception: DCOL = {}
RANKCOL = {"QB": "QB Pass Yds", "RB": "RB Rush Yds", "WR": "WR Rec Yds", "TE": "TE Rec Yds"}
try:
    import offranks as _ORK
    _OR = _ORK.load(IN, WEEK)
except Exception as _e: _OR = None; print("note: offense ranks unavailable on the fantasy / DFS pages:", _e)
for p in PLAYERS:
    c = RANKCOL.get(p["p"]); opp = p["o"].replace("LAR", "LA")
    p["dr"] = RANKS.get(opp, [None] * 15)[DCOL[c]] if c and c in DCOL and opp in RANKS else None
    p["or"] = _ORK.rank(_OR, p["t"].replace("LAR", "LA"), c) if (_OR and c) else None   # owner 10/29: his own offense's rank in the same stat
    p["k"] = KICK.get(p["t"].replace("LAR", "LA"), "")
    if p.get("ins"): p["ins"].append(KICKTS.get(p["t"].replace("LAR", "LA"), 0))

# 11/19 (owner, on the Waivers tab: "Michael Carter has 0 shot to score 9.3 points"): the sheet projects a skill player off whatever games
# he has, however old. Carter's one game was Week 7 (3 carries); Tennessee has played three times since without him. In Week 10 the 13
# RB/WR/TE with one or two games on the log were projected 6.4 a man and scored 2.6 - eight of them never took the field.
# p["gn"] = games on this season's log, p["lw"] = the last week he played, p["idle"] = his team's games since then.
try:
    _gl = vals("gamelog.json"); _gh = {h: i for i, h in enumerate(_gl[0])}; _pw, _tw = {}, {}
    for _r in _gl[1:]:
        if len(_r) < 4 or not str(_r[0]).isdigit(): continue
        _w = int(_r[0])
        if _w >= int(WEEK): continue
        _pw.setdefault(_r[_gh["Player"]], set()).add(_w); _tw.setdefault(_r[_gh["Team"]], set()).add(_w)
    for p in PLAYERS:
        if p["p"] not in ("RB", "WR", "TE") or p["n"] not in _pw: continue
        _ws = _pw[p["n"]]; p["gn"] = len(_ws); p["lw"] = max(_ws); p["idle"] = sum(1 for _w in _tw.get(p["t"], ()) if _w > p["lw"])
except Exception as _e: print("[team] game-log recency skipped:", _e)

stamp = datetime.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%a %-m/%-d %-I:%M %p")
# 12/4: the sheet scores its QB projection ('Proj Fantasy Pts') with its own settings - 'AUTO - Settings' Pass Yds / FP, Pass TD FP,
# INT FP: 25, 6 and -2 today (research/model_port/port.py fp_qb reproduces every row) - but scorePlayer() re-scored from a base of 4-point
# passing TDs and no interceptions: in a Sleeper-default league (4 / -1) every QB came out 2 x pass TDs - 2 x INTs high (about +1.8 points),
# and a 6-point league counted 8. The page now re-scores from the sheet's own base, read here.
def _qb_base():
    try:
        st = {str(r[0]).strip(): r[1] for r in vals("settings.json") if len(r) > 1}
        f = lambda k, d: float(str(st.get(k, d)).replace(",", "") or d)
        return {"py": round(1 / f("Pass Yds / FP", 25), 6), "ptd": f("Pass TD FP", 6), "int": f("INT FP", -2)}
    except Exception as e:
        print("note: the sheet's QB scoring base was not read, using 25 yds / 6 / -2:", e); return {"py": 0.04, "ptd": 6.0, "int": -2.0}
QB0 = _qb_base(); print(f"QB scoring base (the sheet's): {QB0}")
DATA = {"week": WEEK, "stamp": stamp, "players": PLAYERS, "all_alerts": ALL_LEAGUE_ALERTS, "qb0": QB0}
n_act = sum(1 for p in PLAYERS if p["act"])

import fantasy_nav as _FN   # owner 11/17 evening: league bar + section tabs ("a lot of scrolling ... I have a ton of sleeper teams")
TEAM_CSS = r"""
/* owner 11/9: import a roster from ESPN / Yahoo screenshots (read on-device with tesseract.js) */
.mimp{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin:0 0 10px}
.mimp .impb{display:inline-block;font:inherit;font-weight:700;font-size:14px;padding:10px 14px;border-radius:10px;background:var(--red,#d7332a);color:#fff;cursor:pointer}
.mimp .hint{margin:0;flex:1 1 220px}

.tm-wrap{max-width:1360px;margin:0 auto;display:grid;gap:14px}
/* 11/17 evening: the page had two intro cards filling a phone's first screen and 8.2 screens in all. Two small buttons, the league bar
   once Sleeper is connected (the connect form goes), and the graded team in four tabs. */
.tm-wrap .quick{display:flex;gap:8px;flex-wrap:wrap}
.tm-wrap .quick a{flex:1 1 150px;text-decoration:none}
.tm-wrap #sleeperBox.conn > h2,.tm-wrap #sleeperBox.conn .connect,.tm-wrap #sleeperBox .leagues{display:none}
.tm-wrap #sleeperBox .lgbar{margin:12px 14px}
.tm-wrap #sleeperBox .allg{margin:0 14px 12px}

.tm-wrap details.howd{flex-basis:100%;color:var(--mute);font-size:13px}
.tm-wrap details.howd > summary{cursor:pointer;min-height:32px;display:flex;align-items:center;color:var(--mute);text-decoration:underline}
.tm-wrap #out{display:grid;gap:14px;min-width:0}
.tm-wrap #out[hidden]{display:none}
.tm-wrap #out > [data-tab]{display:grid;gap:14px;min-width:0}
.tm-wrap #out .fxtabs{margin:0}
body:has(#tmTabs) .top .nav{position:static}   /* the page-links row scrolls away here; the section tabs are the row that stays */
.sscta{display:flex;align-items:center;gap:4px 14px;flex-wrap:wrap;text-decoration:none;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px 14px 20px;margin:0 0 12px;position:relative}.sscta::before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 2px 2px 0;background:var(--red)}.sscta b{font-family:var(--brand);font-style:italic;font-weight:800;font-size:22px;letter-spacing:-.01em;flex-basis:100%}.sscta span{color:var(--mute);font-size:14px;line-height:1.45;flex:1 1 260px}.sscta i{font-style:normal;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;color:var(--red);white-space:nowrap}
.tm-wrap .panel{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.tm-wrap h2{font-family:var(--display);font-weight:700;letter-spacing:.01em;text-transform:none;font-size:18px;margin:0;padding:12px 14px;border-bottom:1px solid var(--line);color:var(--ink);display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.tm-wrap h2 b{color:var(--ink)} .tm-wrap h2 .r{margin-left:auto;font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;font-size:12px}
.connect{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:14px}
.connect label{font-family:var(--body);font-weight:600;font-size:13.5px;color:var(--mute);flex-basis:100%}
.connect input{font:inherit;font-size:16px;color:var(--ink);background:var(--bg);border:1.5px solid var(--line);border-radius:8px;padding:9px 12px;min-width:220px;min-height:44px;flex:1 1 220px} .connect input:focus{outline:none;border-color:var(--red);box-shadow:0 0 0 3px color-mix(in srgb,var(--red) 22%,transparent)}
.connect button{font:inherit;font-family:var(--display);font-weight:700;letter-spacing:.05em;text-transform:uppercase;font-size:14px;color:var(--red-ink);background:var(--red);border:0;border-radius:8px;padding:0 18px;min-height:44px;cursor:pointer}
.connect button:disabled{opacity:.6;cursor:wait}
.connect .how{flex-basis:100%;margin:0;color:var(--mute);font-size:13px;line-height:1.5;max-width:70ch}
.msg{padding:10px 14px;font-size:13px;color:var(--ink);border-top:1px solid var(--line)} .msg.err{color:var(--bad)} .msg[hidden]{display:none}
.leagues{display:flex;flex-wrap:wrap;gap:8px;padding:10px 14px;border-top:1px solid var(--line)}
.leagues button{font:inherit;font-size:13px;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:6px;padding:8px 12px;cursor:pointer;text-align:left}
.leagues button.on{border-color:var(--red);box-shadow:inset 0 0 0 1px var(--red)}
.leagues button small{display:block;color:var(--mute);font-size:11px}
/* owner 10/31: once a league is chosen, only that league shows; "Switch league" opens the rest */
.leagues.picked button.lgo:not(.on){display:none}
.leagues button.lgsw{background:none;border-style:dashed;color:var(--mute);align-self:center}
.leagues:not(.picked) button.lgsw{display:none}
.scoreline{display:flex;flex-wrap:wrap;gap:6px 14px;padding:8px 14px;border-top:1px solid var(--line);font-size:12.5px;color:var(--mute)} .scoreline b{color:var(--ink)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1px;background:var(--line)}
.tiles > div{background:var(--card);padding:12px 14px}
.tiles small{display:block;font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11px;color:var(--mute)}
.tiles b{display:block;font-family:var(--display);font-weight:800;font-size:30px;line-height:1.05;margin-top:2px}
.tiles span{display:block;color:var(--mute);font-size:12px;margin-top:2px}
.tiles .wp b{color:var(--red)}
.lineup{list-style:none;margin:0;padding:0}
.lineup li{display:grid;grid-template-columns:52px minmax(0,1fr) auto;gap:4px 10px;align-items:center;padding:8px 14px;border-bottom:1px solid var(--line);font-size:13px}
.lineup li:nth-child(even){background:color-mix(in srgb,var(--chalk) 35%,transparent)}
.lineup .slot{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;color:var(--red)}
.lineup .who{min-width:0} .lineup .who b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lineup .who span{color:var(--mute);font-size:11.5px}
.lineup .pts{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap} .lineup .pts b{display:block;font-family:var(--display);font-size:17px}
.lineup .pts small{color:var(--mute);font-size:11px}
.pts small.fdx{display:block;font-size:11px;color:var(--mute);font-family:var(--body)} .pts small.fdx.up{color:var(--good)} .pts small.fdx.dn{color:var(--bad)}
.fdm{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:8px 14px 10px;border-bottom:1px solid var(--line);font-size:12px;color:var(--mute)} .fdm>span{font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11px;margin-right:2px}
.fdm button{font:inherit;font-size:12px;font-weight:600;padding:5px 11px;border:1px solid var(--line);border-radius:999px;background:var(--chalk);color:var(--ink);cursor:pointer} .fdm button.on{background:var(--ink);color:var(--card);border-color:var(--ink)}
.fdm small{flex-basis:100%;font-size:11.5px;line-height:1.35} .fdm[hidden],.ins[hidden]{display:none}
.ins{padding:10px 14px 12px;border-top:1px solid var(--line)} .ins h3{margin:0;font-family:var(--display);font-size:13px;letter-spacing:.06em;text-transform:uppercase} .ins p.r{margin:2px 0 6px;color:var(--mute);font-size:12px}
.ins ul{list-style:none;margin:0;padding:0} .ins li{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 0;border-top:1px dashed var(--line)} .ins li:first-child{border-top:0}
.ins li span{color:var(--mute);font-size:12.5px} .ins li small{display:block;font-size:12px;margin-top:2px} .ins .fdb{flex:none;font-size:12px;font-weight:700;text-decoration:none;color:#fff;background:#1493ff;border-radius:6px;padding:7px 11px;white-space:nowrap}
.lineup li.chg{box-shadow:inset 4px 0 0 var(--good)}
.lineup .was{grid-column:2/-1;font-size:12px;color:var(--mute);padding:2px 0 0}
.lineup .was b{color:var(--good);font-weight:600}
.bt{display:inline-block;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.06em;padding:1px 5px;border-radius:3px;margin-left:5px;vertical-align:1px;text-transform:uppercase}
.bt.sos.up{background:color-mix(in srgb,var(--good) 22%,transparent);color:var(--good);border:1px solid color-mix(in srgb,var(--good) 50%,transparent)} .bt.sos.dn{background:color-mix(in srgb,var(--bad) 18%,transparent);color:var(--bad);border:1px solid color-mix(in srgb,var(--bad) 45%,transparent)} .bt.out{background:var(--bad);color:#fff} .bt.q{background:var(--warn);color:var(--card)} .bt.bye{background:var(--line);color:var(--ink)} .bt.np{background:var(--line);color:var(--mute)} .bt.hot{background:var(--red);color:#fff} .bt.sd{background:var(--warn);color:var(--card)}
.dpill{display:inline-flex;align-items:center;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.04em;padding:1px 5px;border-radius:3px;color:#fff;white-space:nowrap;vertical-align:1px;margin-left:5px} .mup{display:inline-flex;align-items:stretch;border-radius:4px;overflow:hidden;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.03em;white-space:nowrap;vertical-align:middle;border:1px solid var(--line);margin-left:5px} .mup i{font-style:normal;color:#fff;padding:1px 6px;display:flex;align-items:center} .mup b{font-weight:600;font-size:9px;padding:0 4px;background:var(--chalk,rgba(127,127,127,.15));color:var(--mute);display:flex;align-items:center}
.roster{list-style:none;margin:0;padding:0;columns:2;column-gap:0}
.roster li{break-inside:avoid;display:grid;grid-template-columns:30px minmax(0,1fr) auto;gap:4px 10px;align-items:center;padding:7px 14px;border-bottom:1px solid var(--line);font-size:13px}
.roster .pz{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;color:var(--red)}
.roster .who b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .roster .who span{color:var(--mute);font-size:11.5px}
.roster .pts{text-align:right;font-variant-numeric:tabular-nums} .roster .pts b{display:block;font-family:var(--display);font-size:16px} .roster .pts small{color:var(--mute);font-size:11px}
.roster li.st{background:color-mix(in srgb,var(--good) 8%,transparent)}
.panel h2 .share{margin-left:auto;font:inherit;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#fff;background:var(--red);border:0;border-radius:999px;padding:6px 12px;cursor:pointer}
.prwrap{padding:12px 14px} .prcard{--pi:#efe9da;--pm:#9aa3b2;--pl:#2b3442;background:#0f141c;color:var(--pi);border:1px solid var(--pl);border-radius:14px;padding:14px 14px 10px;max-width:560px}
.prtop{display:flex;align-items:center;gap:10px;margin-bottom:8px} .prtop img{width:34px;height:34px;border-radius:8px} .prtop b{display:block;color:var(--pi);font-family:var(--brand);font-style:italic;font-weight:800;font-size:22px;letter-spacing:-.01em;line-height:1} .prtop small{display:block;color:var(--pm);font-size:12px;margin-top:2px}
.pr{list-style:none;margin:0;padding:0;counter-reset:pr} .pr li{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:8px;align-items:baseline;padding:6px 0;border-top:1px solid var(--pl);font-size:14px;color:var(--pi)} .pr li::before{counter-increment:pr;content:counter(pr);font-family:var(--display);font-weight:800;font-size:16px;color:var(--pm)} .pr li b{color:var(--pi);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .pr li small{color:var(--pm);font-size:11.5px;margin-left:6px} .pr li em{font-style:normal;font-family:var(--display);font-weight:800;font-size:17px;font-variant-numeric:tabular-nums;color:var(--pi)} .pr li.me{background:rgba(215,51,42,.18);margin:0 -6px;padding-left:6px;padding-right:6px;border-radius:6px} .pr li.me::before{color:#d7332a}
.mups{margin-top:10px;border-top:2px solid var(--pl);padding-top:8px;display:grid;gap:4px} .mup2{display:grid;grid-template-columns:minmax(0,1fr) auto auto auto minmax(0,1fr);gap:6px;align-items:center;font-size:13px;color:var(--pi)} .mup2 .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .mup2 .nm.r{text-align:right} .mup2 b{font-family:var(--display);font-weight:800;font-size:15px;font-variant-numeric:tabular-nums;color:var(--pi)} .mup2 b.fav{color:#5fcf93} .mup2 i{font-style:normal;font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.08em;color:#d7332a;text-transform:uppercase;white-space:nowrap} .mup2.mhd{color:var(--pm);font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-family:var(--display);font-weight:700} .mup2.mhd i{color:var(--pm)}
.prfoot{margin-top:10px;color:var(--pm);font-size:11px;letter-spacing:.02em}
.waiv{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.waiv > div{background:var(--card);border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.waiv h3{margin:0;padding:8px 14px;font-family:var(--display);font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:12px;color:var(--red);border-bottom:1px solid var(--line)}
.waiv ul{list-style:none;margin:0;padding:0}
.waiv li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;padding:7px 14px;border-bottom:1px solid var(--line);font-size:13px;align-items:center}
.waiv li b{font-weight:600} .waiv li span{display:block;color:var(--mute);font-size:11.5px}
.waiv li span.bt{display:inline-block;vertical-align:middle;margin-left:6px}   /* 11/17: the matchup chip was stretched across the row by the rule above */
.waiv li .pts{font-family:var(--display);font-size:16px;text-align:right}
.waiv li .pts small{display:block;font-family:var(--body);font-size:10.5px;color:var(--good)}
.note{padding:8px 14px;color:var(--mute);font-size:12px;line-height:1.5;border-top:1px solid var(--line);margin:0}
.oppbar{display:grid;grid-template-columns:1fr auto 1fr;gap:10px;align-items:center;padding:12px 14px;border-top:1px solid var(--line)}
.oppbar .side{min-width:0} .oppbar .side b{display:block;font-family:var(--display);font-size:26px;line-height:1} .oppbar .side span{display:block;color:var(--mute);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.oppbar .side.r{text-align:right} .oppbar .vs{font-family:var(--display);font-weight:700;color:var(--mute);letter-spacing:.1em}
.meter{height:8px;background:var(--barbg);border-radius:99px;overflow:hidden;margin:0 14px 12px} .meter i{display:block;height:100%;background:var(--red)}
.hid[hidden]{display:none}
.mode{display:flex;border-bottom:1px solid var(--line)}
.mode button{flex:1;font:inherit;font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:13px;padding:12px 10px;background:var(--chalk);color:var(--mute);border:0;border-bottom:3px solid transparent;cursor:pointer}
.mode button.on{background:var(--card);color:var(--ink);border-bottom-color:var(--red)}
#sleeperBox[hidden],#manualBox[hidden],.slist[hidden]{display:none}
#manualBox button.ghost{background:none;color:var(--ink);border:1px solid var(--line);margin-left:6px}
#msaved{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
#msaved li{display:flex;align-items:center;gap:10px;padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card)}
#msaved li.on{border-color:var(--red);background:color-mix(in srgb,var(--red) 8%,var(--card))}
#msaved li b{font-family:var(--display);font-size:16px}#msaved li span{color:var(--mute);font-size:12.5px;flex:1}
#msaved li button{font:inherit;font-size:12px;font-weight:600;padding:4px 10px;border-radius:6px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
#msaved li button.rm{color:var(--mute)}#msaved li.none{color:var(--mute);font-size:13px;border-style:dashed}
.mstep{display:grid;grid-template-columns:150px minmax(0,1fr);gap:8px 14px;padding:12px 14px;border-bottom:1px solid var(--line);align-items:start}
.mstep .lab{font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:12px;color:var(--mute);padding-top:6px}
.mstep .lab small{display:block;font-family:var(--body);font-weight:500;text-transform:none;letter-spacing:0;font-size:11px}
.mstep .hint,.mstep .chips{grid-column:2}
.mstep .hint{margin:0;color:var(--mute);font-size:12px;line-height:1.5}
#mscore{display:flex;flex-wrap:wrap;gap:8px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:5px;overflow:hidden}
.seg button{font:inherit;font-size:12.5px;padding:6px 10px;background:none;border:0;color:var(--mute);cursor:pointer}
.seg button.on{background:var(--red);color:var(--red-ink)}
#mslots{display:flex;flex-wrap:wrap;gap:8px 14px}
#mslots label{font-family:var(--display);font-weight:700;letter-spacing:.06em;font-size:12px;color:var(--mute);display:inline-flex;align-items:center;gap:6px}
#mslots input{width:46px;font:inherit;font-size:14px;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:4px;padding:4px 6px;text-align:center}
.srch{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.srch input{font:inherit;font-size:16px;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:6px;padding:8px 12px;flex:1 1 240px;min-width:0}
.srch .cnt{color:var(--mute);font-size:12px}
.slist{position:absolute;left:0;top:100%;z-index:20;margin-top:4px;min-width:280px;max-width:100%;background:var(--card);border:1px solid var(--line);border-radius:8px;box-shadow:0 10px 30px rgba(0,0,0,.35);overflow:hidden}
.slist button{display:flex;flex-direction:column;align-items:flex-start;width:100%;font:inherit;font-size:13px;color:var(--ink);background:none;border:0;border-bottom:1px solid var(--line);padding:7px 12px;text-align:left;cursor:pointer}
.slist button:hover{background:var(--chalk)} .slist button b{font-weight:600} .slist button span{color:var(--mute);font-size:11.5px}
.chips{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px}
.chips li{display:grid;grid-template-columns:auto auto minmax(0,1fr) auto;gap:6px;align-items:center;padding:5px 6px 5px 4px;background:var(--chalk);border:1px solid var(--line);border-radius:6px;font-size:13px}
.chips li.st{border-color:var(--good);box-shadow:inset 0 0 0 1px var(--good)}
.chips li.empty{display:block;grid-column:1/-1;background:none;border-style:dashed;color:var(--mute);font-size:12.5px;padding:10px 12px}
.chips .pz{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;color:var(--red)}
.chips .who{min-width:0} .chips .who b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .chips .who span{color:var(--mute);font-size:11px}
.chips button{font:inherit;background:none;border:0;color:var(--mute);cursor:pointer;font-size:16px;line-height:1;padding:2px 4px}
.chips button.star{color:var(--warn);font-size:17px} .chips li.st button.star{color:var(--good)}
.chips button.rm:hover{color:var(--bad)}
@media (max-width:760px){ .mstep{grid-template-columns:1fr} .mstep .hint,.mstep .chips{grid-column:1} .mode button{font-size:13px;padding:12px 8px;letter-spacing:.06em} }
#out[hidden]{display:none} #out{scroll-margin-top:175px}
@media (max-width:760px){ .roster{columns:1} .tiles b{font-size:24px} }
"""

TEAM_JS = r"""
(function(){
  var D = window.__BS, P = D.players, WEEK = D.week;
  var $ = function(s){ return document.querySelector(s); };
  var API = 'https://api.sleeper.app/v1/';
  function norm(s){ return String(s||'').toLowerCase().replace(/\./g,'').replace(/['’]/g,'').replace(/\s+(jr|sr|ii|iii|iv|v)$/,'').replace(/[^a-z0-9 ]/g,'').replace(/\s+/g,' ').trim(); }
  var TEAMFIX = {LA:'LAR'};  // model code -> Sleeper code
  var byName = {}, byNameTeam = {};
  P.forEach(function(p){ var k = norm(p.n); (byName[k] = byName[k] || []).push(p); byNameTeam[k + '|' + (TEAMFIX[p.t] || p.t)] = p; });

  // ---- league scoring: re-score the model's full-PPR projection from its stat lines ----
  function sc(s, k, d){ var v = s && s[k]; return (v === undefined || v === null) ? d : Number(v); }
  function scorePlayer(p, s){
    if(!p) return null;
    if(p.p === 'K' || p.p === 'DEF') return p.fp;   // kicker/defense models already produce fantasy points
    var pts = p.fp;
    var Q0 = D.qb0 || {py: 0.04, ptd: 6, int: -2};   // 12/4: the sheet's own QB scoring, the base its projection is in
    pts += (sc(s,'pass_yd',0.04) - Q0.py) * p.py + (sc(s,'pass_td',4) - Q0.ptd) * p.ptd + (sc(s,'pass_int',-1) - Q0.int) * p.int;
    pts += (sc(s,'rush_yd',0.1) - 0.1) * p.ry + (sc(s,'rush_td',6) - 6) * p.rtd;
    pts += (sc(s,'rec',1) - 1) * p.rec + (sc(s,'rec_yd',0.1) - 0.1) * p.rcy + (sc(s,'rec_td',6) - 6) * p.rctd;
    if(p.p === 'TE') pts += sc(s,'bonus_rec_te',0) * p.rec;
    // yardage bonuses: approximate with a smooth probability of clearing the threshold
    function pb(mean, thr, sd){ if(!mean) return 0; var z = (thr - mean) / sd; return 1 / (1 + Math.exp(1.7 * z)); }
    pts += sc(s,'bonus_pass_yd_300',0) * pb(p.py, 300, 55) + sc(s,'bonus_pass_yd_400',0) * pb(p.py, 400, 55);
    pts += sc(s,'bonus_rush_yd_100',0) * pb(p.ry, 100, 28) + sc(s,'bonus_rec_yd_100',0) * pb(p.rcy, 100, 30);
    return Math.max(0, pts);
  }
  // owner 11/6 "Fantasy x betting": p.fd = what FanDuel's ladders add up to (fdimplied.py); scored here under this league's settings by
  // swapping each stat FanDuel prices into our projection. FPM = which points drive the page: m (our model), f (FanDuel), b (half and half).
  var FPM = 'm'; try { FPM = localStorage.getItem('bs_fp_mode') || 'm'; } catch(e){}
  if(!/^[mfb]$/.test(FPM)) FPM = 'm';
  var LASTR = null;
  function fdPts(p, s){
    if(!p || !p.fd || p.p === 'K' || p.p === 'DEF') return null; var base = scorePlayer(p, s); if(base == null) return null;
    var f = p.fd, d = 0, te = p.p === 'TE' ? sc(s,'bonus_rec_te',0) : 0;
    if(f.py != null) d += sc(s,'pass_yd',0.04) * (f.py - (p.py || 0));
    if(f.ptd != null) d += sc(s,'pass_td',4) * (f.ptd - (p.ptd || 0));
    if(f.int != null) d += sc(s,'pass_int',-1) * (f.int - (p.int || 0));
    if(f.ry != null) d += sc(s,'rush_yd',0.1) * (f.ry - (p.ry || 0));
    if(f.rec != null) d += (sc(s,'rec',1) + te) * (f.rec - (p.rec || 0));
    if(f.rcy != null) d += sc(s,'rec_yd',0.1) * (f.rcy - (p.rcy || 0));
    if(f.td != null){ var mt = (p.rtd || 0) + (p.rctd || 0), sh = mt > 0 ? (p.rtd || 0) / mt : (p.p === 'WR' || p.p === 'TE' ? 0.05 : 0.8);
      d += (f.td - mt) * (sh * sc(s,'rush_td',6) + (1 - sh) * sc(s,'rec_td',6)); }
    return Math.max(0, base + d); }
  function ptsFor(p, s){ var m = scorePlayer(p, s); if(m == null || FPM === 'm') return m; var f = fdPts(p, s); if(f == null) return m; return FPM === 'f' ? f : (m + f) / 2; }
  function altPts(e, s){
    if(!e || !e.mp || !e.mp.fd || e.flag === 'out' || e.flag === 'bye') return ''; var m = scorePlayer(e.mp, s), f = fdPts(e.mp, s); if(f == null || m == null) return '';
    var d = f - m, cls = d >= 1.5 ? ' up' : d <= -1.5 ? ' dn' : '';
    return '<small class="fdx' + cls + '" title="FanDuel\'s props add up to ' + f1(f) + ' pts in this league\'s scoring; our model says ' + f1(m) + '">' + (FPM === 'm' ? 'FD ' + f1(f) : FPM === 'f' ? 'Model ' + f1(m) : 'M ' + f1(m) + ' · FD ' + f1(f)) + '</small>'; }
  function invNorm(p){   // Acklam's inverse normal
    var a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.3577518672690, -30.66479806614716, 2.506628277459239],
        b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
        c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783],
        d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416], q, r;
    if(p < 0.02425){ q = Math.sqrt(-2 * Math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
    if(p > 0.97575){ q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
    q = p - 0.5; r = q * q; return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5]) * q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1); }
  function scoringLabel(s){
    var rec = sc(s,'rec',1), ptd = sc(s,'pass_td',4), te = sc(s,'bonus_rec_te',0);
    var out = [rec === 1 ? 'Full PPR' : rec === 0.5 ? 'Half PPR' : rec === 0 ? 'Standard (no PPR)' : rec + ' per catch'];
    out.push(ptd + '-pt pass TD'); if(te) out.push('TE +' + te + '/catch');
    if(sc(s,'pass_int',-1) !== -1) out.push(sc(s,'pass_int',-1) + ' per INT');
    return out.join(' · ');
  }
  var FLEX = {FLEX:['RB','WR','TE'], SUPER_FLEX:['QB','RB','WR','TE'], REC_FLEX:['WR','TE'], WRRB_FLEX:['RB','WR'], WRRB_WRT:['RB','WR','TE'], QB:['QB'], RB:['RB'], WR:['WR'], TE:['TE'], K:['K'], DEF:['DEF'], DL:[], LB:[], DB:[], IDP_FLEX:[]};
  function slotOrder(s){ var e = FLEX[s]; return e ? e.length : 9; }
  function optimal(slots, pool){
    // pool: [{id, pos, pts}] ; fill most restrictive slots first, then improve by swaps
    var order = slots.map(function(s, i){ return {s: s, i: i}; }).filter(function(x){ return x.s !== 'BN' && x.s !== 'IR' && x.s !== 'TAXI'; }).sort(function(a, b){ return slotOrder(a.s) - slotOrder(b.s) || a.i - b.i; });
    var used = {}, assign = {};
    order.forEach(function(x){
      var el = FLEX[x.s] || []; var best = null;
      pool.forEach(function(p){ if(used[p.id] || el.indexOf(p.pos) < 0) return; if(!best || p.pts > best.pts) best = p; });
      if(best){ used[best.id] = 1; assign[x.i] = best; }
    });
    // swap pass: a bench player who fits a slot better than its occupant, or two starters who should trade slots
    for(var it = 0; it < 3; it++){
      var changed = false;
      order.forEach(function(x){
        var el = FLEX[x.s] || []; var cur = assign[x.i];
        pool.forEach(function(p){
          if(used[p.id] || el.indexOf(p.pos) < 0) return;
          if(!cur || p.pts > cur.pts + 1e-9){ if(cur) delete used[cur.id]; used[p.id] = 1; assign[x.i] = p; cur = p; changed = true; }
        });
      });
      if(!changed) break;
    }
    return assign;
  }
  function pct(x){ return (x * 100).toFixed(0) + '%'; }
  function f1(x){ return (Math.round(x * 10) / 10).toFixed(1); }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function rankColor(r){ if(!r) return 'var(--mute)'; var h = 140 - (r - 1) * (140 / 31); return 'hsl(' + h.toFixed(0) + ' 55% 36%)'; }
  function opill(p){ return p && p.or ? '<span class="dpill opill" style="background:' + rankColor(p.or) + '" title="' + esc(p.t) + ' offense ranks #' + p.or + ' of 32 in ' + p.p + ' production this season (1 = produces the most)">' + esc(p.t) + ' off #' + p.or + '</span>' : ''; }
  // owner 10/29: the matchup pill is the literal matchup - his offense's rank in his headline stat vs the opponent defense's rank
  function dpill(p){ if(!p || !p.o) return ''; if(!p.or && !p.dr) return dpill0(p);
    var t = (p.or ? esc(p.t) + ' offense #' + p.or + ' of 32 in ' + p.p + ' production (1 = produces the most)' : '') + (p.or && p.dr ? ' | ' : '') + (p.dr ? esc(p.o) + ' defense #' + p.dr + ' of 32 in ' + p.p + ' production allowed (1 = allows the most)' : '');
    return '<span class="mup" title="' + t + '">' + (p.or ? '<i style="background:' + rankColor(p.or) + '">' + esc(p.t) + ' #' + p.or + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(p.t) + '</i>') + '<b>vs</b>' + (p.dr ? '<i style="background:' + rankColor(p.dr) + '">' + esc(p.o) + ' #' + p.dr + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(p.o) + '</i>') + '</span>'; }
  function dpill0(p){ return p && p.dr ? '<span class="dpill" style="background:' + rankColor(p.dr) + '" title="' + esc(p.o) + ' defense ranks #' + p.dr + ' of 32 in ' + p.p + ' production allowed this season (1 = allows the most)">vs ' + esc(p.o) + ' #' + p.dr + '</span>' : (p && p.o ? '<span class="dpill" style="background:var(--line);color:var(--ink)">vs ' + esc(p.o) + '</span>' : ''); }
  function normalCdf(z){ var t = 1 / (1 + 0.2316419 * Math.abs(z)); var d = 0.3989423 * Math.exp(-z * z / 2); var p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; }

  // ---- Sleeper fetches ----
  function get(path){ return fetch(API + path).then(function(r){ if(!r.ok) throw new Error(path + ' -> ' + r.status); return r.json(); }); }
  var PMAP = null, PMAPP = null;
  function playersMap(){
    if(PMAP) return Promise.resolve(PMAP);
    try{ var c = JSON.parse(localStorage.getItem('bs_sleeper_players') || 'null'); if(c && Date.now() - c.t < 36e5 * 20){ PMAP = c.m; return Promise.resolve(PMAP); } }catch(e){}
    if(PMAPP) return PMAPP;   // 11/18: the all-leagues read asks while the first league is still loading - one download, not two
    return PMAPP = get('players/nfl').then(function(all){
      var m = {}; Object.keys(all).forEach(function(id){ var x = all[id]; if(!x || !x.position) return;
        if(['QB','RB','WR','TE','K','DEF'].indexOf(x.position) < 0 && !(x.fantasy_positions || []).some(function(f){ return ['QB','RB','WR','TE','K','DEF'].indexOf(f) >= 0; })) return;
        m[id] = {n: x.position === 'DEF' ? id : (x.full_name || ((x.first_name || '') + ' ' + (x.last_name || ''))), t: x.team || '', p: x.position, i: x.injury_status || '', s: x.status || ''}; });
      PMAP = m; try{ localStorage.setItem('bs_sleeper_players', JSON.stringify({t: Date.now(), m: m})); }catch(e){}
      return m; }).catch(function(e){ PMAPP = null; throw e; });
  }
  function modelFor(sp){
    if(!sp) return null;
    if(sp.mp) return sp.mp;
    if(sp.p === 'DEF'){ var code = sp.n; return byNameTeam[norm(code) + '|' + code] || (byName[norm(code)] || [])[0] || null; }
    var k = norm(sp.n); var hit = byNameTeam[k + '|' + sp.t]; if(hit) return hit;
    var c = (byName[k] || []).filter(function(p){ return p.p === sp.p; }); if(c.length === 1) return c[0];
    if(c.length > 1){ c.sort(function(a, b){ return b.fp - a.fp; }); return c[0]; }
    return (byName[k] || [])[0] || null;
  }
  function badInjury(sp){ return sp && /^(Out|IR|PUP|Sus|Doubtful|NA)$/i.test(sp.i || ''); }
  // 11/18: one starter, scored and flagged - shared by the Lineup tab and the all-leagues check so the two never disagree
  function mkEntry(pm, s){ return function(id){
      var sp = pm[id] || {n: id, t: '', p: '?', i: ''}; var mp = modelFor(sp); var pts = mp ? ptsFor(mp, s) : null;
      var flag = '';
      if(mp && mp.o === 'BYE'){ pts = 0; flag = 'bye'; }
      else if(badInjury(sp)){ pts = 0; flag = 'out'; }
      else if(mp && !mp.act){ pts = 0; flag = mp.av ? 'out' : 'np'; }
      else if(/Questionable/i.test(sp.i || '') || (mp && mp.q)) flag = 'q';
      if(pts === null && !flag) flag = 'np';
      return {id: id, sp: sp, mp: mp, pos: sp.p === 'DEF' ? 'DEF' : (mp ? mp.p : sp.p), pts: pts || 0, flag: flag, name: sp.p === 'DEF' ? (sp.n + ' D/ST') : sp.n};
  }; }

  // ---- 11/18 "Keep working": every league at once (owner 11/17: "I have a ton of sleeper teams") ----
  // One rosters call per league (the league bar already makes it) is enough to read a lineup: Sleeper's `starters` is the lineup as it is
  // set right now. A league NEEDS YOU when a starter cannot play (out, IR, bye), a lineup spot is empty, or the model's best lineup from
  // the same roster is worth a point or more over the one that is set. Best-ball leagues set themselves and are never listed.
  var GAIN_MIN = 1.0, PICK_MIN = 2.0;   // a pickup has to beat the starter by two points to be worth a claim
  function lineupCheck(l, pm, rosters){
    var me = state.user && state.user.user_id, mine = (rosters || []).filter(function(r){ return r.owner_id === me || (r.co_owners || []).indexOf(me) >= 0; })[0];
    if(!mine) return null;
    var s = l.scoring_settings || {}, slots = l.roster_positions || [], entry = mkEntry(pm, s), byId = {};
    var roster = (mine.players || []).map(entry); roster.forEach(function(e){ byId[e.id] = e; });
    var cur = (mine.starters || []).filter(function(id){ return id && id !== '0'; });
    var nSlot = slots.filter(function(x){ return x !== 'BN' && x !== 'IR' && x !== 'TAXI'; }).length;
    var bb = !!(l.settings && Number(l.settings.best_ball) === 1);
    var best = optimal(slots, roster.filter(function(e){ return e.flag !== 'out' && e.flag !== 'bye'; }).map(function(e){ return {id: e.id, pos: e.pos, pts: e.pts, e: e}; }));
    var bestTotal = 0; Object.keys(best).forEach(function(i){ bestTotal += best[i].pts; });
    var curTotal = 0, dead = [], q = 0, st = [];
    cur.forEach(function(id){ var e = byId[id] || entry(id); curTotal += e.pts; st.push([e.name, e.flag]);
      if(e.flag === 'out' || e.flag === 'bye') dead.push([e.name, e.flag === 'bye' ? 'bye' : (e.sp.i && /IR|PUP|Sus/i.test(e.sp.i) ? e.sp.i : 'out')]);
      else if(e.flag === 'q') q++; });
    var open = cur.length ? Math.max(0, nSlot - cur.length) : 0;
    var gain = cur.length ? Math.max(0, bestTotal - curTotal) : 0, swaps = cur.length ? Object.keys(best).filter(function(i){ return cur.indexOf(best[i].id) < 0; }).length : 0;
    var need = (bb || !cur.length) ? 0 : (dead.length || open) ? 2 : gain >= GAIN_MIN ? 1 : 0;
    // free agents who would START this week: the Waivers tab's own comparison (his points against the weakest starter the model would
    // play at that spot), kept when it is worth PICK_MIN or more. A spot with nobody to start counts as zero.
    var fa = [];
    if(!bb){ var worst = {}, owned = {}; Object.keys(best).forEach(function(i){ var p = best[i]; if(!(p.pos in worst) || p.pts < worst[p.pos]) worst[p.pos] = p.pts; });
      slots.forEach(function(sl){ if(['QB','RB','WR','TE','K','DEF'].indexOf(sl) >= 0 && !(sl in worst)) worst[sl] = 0; });
      (rosters || []).forEach(function(r){ (r.players || []).forEach(function(id){ owned[id] = 1; }); });
      var taken = new Set(), seen = new Set(); Object.keys(owned).forEach(function(id){ var m = modelFor(pm[id]); if(m) taken.add(m); });
      Object.keys(pm).forEach(function(id){ if(owned[id]) return; var sp = pm[id], mp = modelFor(sp); if(!mp || !mp.act || mp.o === 'BYE' || badInjury(sp) || !(mp.p in worst)) return;
        if(taken.has(mp) || seen.has(mp) || stale(mp, 0) || (sp.p !== 'DEF' && (!sp.t || sp.p !== mp.p))) return; seen.add(mp);   // 11/19: same rules as the Waivers tab
        var pts = ptsFor(mp, s), up = pts - worst[mp.p]; if(pts > 1 && up >= PICK_MIN) fa.push([sp.p === 'DEF' ? sp.n + ' D/ST' : sp.n, mp.p, Math.round(up * 10) / 10, mp.t || '', mp.o || '']); });
      fa.sort(function(a, b){ return b[2] - a[2]; }); fa = fa.slice(0, 3); }
    return { fa: fa, txt: bb ? 'Best ball' : !cur.length ? 'No lineup' : need === 2 ? 'Fix ' + (dead.length + open) : need === 1 ? '+' + f1(gain) : 'Set',
      cls: need === 2 ? 'sell' : (need === 0 && !bb && cur.length) ? 'buy' : '', title: 'Lineup check, Week ' + (state.week || WEEK),
      ord: need * 1000 + Math.min(999, Math.round(gain * 10)), need: need, dead: dead, open: open, gain: Math.round(gain * 10) / 10, swaps: swaps, q: q, bb: bb, none: !cur.length, st: st };
  }
  // owner 11/5: a signed-in user's roster follows the account (fantasy_rosters) so the alert function can push official inactives on
  // Sunday and the Saturday-night lineup check. Starters = Sleeper's current lineup; bench = the rest. One row per league.
  function syncRoster(l, roster, curStarters){
    try { var acct = window.bsAccount, curSet = {}; curStarters.forEach(function(id){ curSet[id] = 1; });
      if (acct && acct.user && acct.client) { var row = { user_id: acct.user.id, league_id: String(l.league_id || l.id || ''), league: l.name || '', sleeper: state.user.display_name || state.user.username || '',
          starters: roster.filter(function(e){ return curSet[e.id]; }).map(function(e){ return {name: e.sp.n, pos: e.pos, team: e.sp.t || '', id: String(e.id)}; }),
          bench: roster.filter(function(e){ return !curSet[e.id]; }).map(function(e){ return {name: e.sp.n, pos: e.pos, team: e.sp.t || '', id: String(e.id)}; }), updated_at: new Date().toISOString() };
        if (row.league_id) acct.client.from('fantasy_rosters').upsert(row, {onConflict: 'user_id,league_id'}).then(function(r){ if (r.error && !/relation|does not exist/i.test(r.error.message)) console.warn('roster sync', r.error.message); }); } } catch(e){}
  }
  // 11/18: the same row for EVERY league on the account, written as the all-leagues read goes round - so Sunday's inactives and Saturday's
  // lineup check cover leagues the reader never opened. OFF (D.all_alerts, build flag ALL_LEAGUE_ALERTS) until the owner has deployed
  // the slip-alerts.ts that sends one push per person: the old function sent one per league. Best-ball leagues have no lineup to set
  // and are not saved; nor is a league with no lineup yet.
  function saveLeague(l, pm, rosters){
    if(!D.all_alerts) return; var me = state.user && state.user.user_id, mine = (rosters || []).filter(function(r){ return r.owner_id === me || (r.co_owners || []).indexOf(me) >= 0; })[0];
    if(!mine || (l.settings && Number(l.settings.best_ball) === 1)) return;
    var cur = (mine.starters || []).filter(function(id){ return id && id !== '0'; }); if(!cur.length) return;
    syncRoster(l, (mine.players || []).map(mkEntry(pm, l.scoring_settings || {})), cur); }
  var AFTER = null;   // run once after the next league finishes loading (a tap on the checklist lands on that league's Lineup tab)
  var SCANNED = false;   // the read of the other leagues has been started
  function allRender(){ var box = $('#allg'); if(!box) return; var S = bsLg.state(), ls = S.leagues || [];
    if(ls.length < 2 || !state.user){ box.hidden = true; box.innerHTML = ''; return; }
    var done = 0, need = [], set = 0, bb = 0, q = 0, none = 0, off = 0, cnt = {};
    ls.forEach(function(l){ var c = S.chip[l.league_id]; if(c === undefined) return; done++; if(!c || c.need === undefined){ off++; return; }
      if(c.bb) bb++; else if(c.none) none++; else if(c.need) need.push([l, c]); else set++;
      if(c.q && !c.bb && !c.none) q++;
      if(!c.bb) (c.st || []).forEach(function(x){ var k = x[0]; if(!cnt[k]) cnt[k] = {n: 0, f: x[1]}; cnt[k].n++; }); });
    need.sort(function(a, b){ return b[1].ord - a[1].ord; });
    var total = ls.length, unread = total - done, busy = unread > 0 && (S.busy > 0 || !SCANNED), live = total - off - bb - none - unread;
    var openPref = null; try{ openPref = sessionStorage.getItem('bs_allg'); }catch(e){}
    var isOpen = openPref === '1';   // one line until asked: an account with many leagues to fix would push the league itself a screen down
    function shortName(n){ n = String(n); var i = n.indexOf(' '); return (i < 1 || / D\/ST$/.test(n)) ? n : n.charAt(0) + '. ' + n.slice(i + 1); }   // "Q. Judkins": a row stays two lines
    function why(c){ var p = [];
      if(c.dead.length) p.push(c.dead.length + ' starter' + (c.dead.length > 1 ? 's' : '') + ' can\'t play: ' + c.dead.slice(0, 3).map(function(d){ return esc(shortName(d[0])) + ' (' + esc(String(d[1]).toLowerCase() === 'bye' ? 'bye' : d[1] === 'out' ? 'out' : d[1]) + ')'; }).join(', ') + (c.dead.length > 3 ? ' and ' + (c.dead.length - 3) + ' more' : ''));
      if(c.open) p.push(c.open + ' empty lineup spot' + (c.open > 1 ? 's' : ''));
      if(c.gain >= GAIN_MIN) p.push('+' + f1(c.gain) + ' pts with ' + (c.swaps === 1 ? 'one swap' : 'the model\'s lineup'));
      return p.join(' · '); }
    var curId = state.league && state.league.league_id;
    var rows = need.map(function(x){ var l = x[0], c = x[1];
      return '<li><button type="button" class="allgr' + (l.league_id === curId ? ' on' : '') + '" data-id="' + esc(l.league_id) + '"><span class="tx"><b>' + esc(l.name) + '</b><small>' + why(c) + '</small></span><span class="lgchip ' + esc(c.cls || '') + '">' + esc(c.txt) + '</span></button></li>'; }).join('');
    var foot = [];
    if(!busy){
      if(need.length && set) foot.push(set + (set === 1 ? ' lineup is' : ' lineups are') + ' already the model\'s best.');
      if(q) foot.push(q + (q === 1 ? ' has' : ' have') + ' a questionable starter to check before kickoff.');
      if(bb) foot.push(bb + ' best-ball league' + (bb === 1 ? ' sets itself.' : 's set themselves.'));
      if(none) foot.push('No lineup set yet in ' + none + '.');
      if(off) foot.push('Not on a roster in ' + off + '.');
      // said where it happens: with the switch on, a signed-in reader's lineups in these leagues are kept on his account for the pushes
      if(D.all_alerts && window.bsAccount && window.bsAccount.user) foot.push('Signed in: these lineups are saved to your account so inactive and lineup alerts cover every league.');
      if(unread) foot.push('Sleeper did not answer for ' + unread + ' - open the league list to try again.'); }
    var top = Object.keys(cnt).filter(function(k){ return cnt[k].n >= 2; }).sort(function(a, b){ return cnt[b].n - cnt[a].n || (a < b ? -1 : 1); }).slice(0, 8);
    var most = (!busy && top.length) ? '<details class="allgm"><summary>Who you start the most</summary><p>' + top.map(function(k){ var f = cnt[k].f;
        return '<span>' + esc(k) + ' <b>' + cnt[k].n + '</b>' + (f === 'q' ? '<i class="bt q">Q</i>' : f === 'bye' ? '<i class="bt bye">BYE</i>' : f === 'out' ? '<i class="bt out">OUT</i>' : '') + '</span>'; }).join('') + '</p><p class="r">How many of your lineups each player is in this week.</p></details>' : '';
    var pk = {}; ls.forEach(function(l){ var c = S.chip[l.league_id]; if(!c || !c.fa) return; c.fa.forEach(function(f){ var k = f[0] + '|' + f[1], o = pk[k] || (pk[k] = {n: f[0], pos: f[1], tm: f[3], opp: f[4], ls: [], sum: 0}); o.ls.push([l, f[2]]); o.sum += f[2]; }); });
    var plist = Object.keys(pk).map(function(k){ return pk[k]; }).sort(function(a, b){ return b.ls.length - a.ls.length || b.sum - a.sum || (a.n < b.n ? -1 : 1); }).slice(0, 5);
    var picks = (!busy && plist.length) ? '<details class="allgm allgk"><summary>Free agents who would start for you <i>' + plist.length + '</i></summary>' + plist.map(function(o){
        o.ls.sort(function(a, b){ return b[1] - a[1]; });
        return '<div class="pk"><b>' + esc(o.n) + '</b> <small>' + esc(o.pos) + (o.tm ? ' · ' + esc(o.tm) + (o.opp ? ' vs ' + esc(o.opp) : '') : '') + ' · free in ' + o.ls.length + (o.ls.length === 1 ? ' league' : ' leagues') + '</small><p>'
          + o.ls.slice(0, 3).map(function(x){ return '<button type="button" class="allgo" data-id="' + esc(x[0].league_id) + '" data-go="waivers">' + esc(x[0].name) + ' <b>+' + f1(x[1]) + '</b></button>'; }).join('')
          + (o.ls.length > 3 ? '<span class="more">and ' + (o.ls.length - 3) + ' more</span>' : '') + '</p></div>'; }).join('')
      + '<p class="r">Points over the starter the model would play at that spot this week. A tap opens that league\'s waiver list.</p></details>' : '';
    var head = busy ? 'Checking your ' + total + ' lineups…' : need.length ? need.length + ' of ' + live + ' lineups need you' : 'All ' + live + ' lineups are set';
    var sub = busy ? done + ' of ' + total + ' read' : (need.length && !isOpen) ? esc(need[0][0].name) + ': ' + why(need[0][1]) + (need.length > 1 ? ' · and ' + (need.length - 1) + ' more' : '')
      : 'Week ' + (state.week || WEEK) + ((!need.length && !isOpen && plist.length) ? ' · ' + plist.length + ' free agent' + (plist.length === 1 ? '' : 's') + ' who would start for you' : ' · every league on this account');
    box.hidden = false; box.className = 'allg' + (busy ? ' busy' : need.length ? ' need' : ' ok') + (isOpen ? ' open' : '');
    box.innerHTML = '<button type="button" class="allgh" aria-expanded="' + (isOpen ? 'true' : 'false') + '"><span class="tx"><b>' + head + '</b><small>' + sub + '</small></span><span class="chev" aria-hidden="true">▾</span></button>'
      + '<div class="allgb"' + (isOpen ? '' : ' hidden') + '>' + (rows ? '<ul>' + rows + '</ul>' : '') + (foot.length ? '<p class="allgf">' + foot.join(' ') + '</p>' : '') + picks + most + '</div>'; }
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return;
    var h = t.closest('#allg .allgh'); if(h){ var box = $('#allg'), now = !box.classList.contains('open'); try{ sessionStorage.setItem('bs_allg', now ? '1' : '0'); }catch(e){} allRender(); return; }
    var r = t.closest('#allg .allgr, #allg .allgo'); if(!r) return;
    var l = state.leagues.filter(function(x){ return x.league_id === r.dataset.id; })[0]; if(!l) return; var tab = r.dataset.go || 'lineup';
    AFTER = function(){ TABS.show(tab, true); var a = $('#tmTabs'); if(a && a.scrollIntoView) a.scrollIntoView({block: 'start'}); };
    if(state.league && state.league.league_id === l.league_id && !out.hidden){ var f = AFTER; AFTER = null; f(); return; }
    QUIET = true; pick(l, $('#leagues').children[state.leagues.indexOf(l)]); });

  var state = {user: null, leagues: [], league: null, week: WEEK, season: null};
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('#fdm [data-fm]'); if(!b) return; FPM = b.getAttribute('data-fm'); try { localStorage.setItem('bs_fp_mode', FPM); } catch(e){} if(LASTR) render.apply(null, LASTR); });
  var msg = $('#msg'), out = $('#out');
  function say(t, err){ msg.hidden = !t; msg.textContent = t || ''; msg.classList.toggle('err', !!err); }

  $('#go').addEventListener('click', function(){ connect(true); }); $('#user').addEventListener('keydown', function(e){ if(e.key === 'Enter') connect(true); });
  // 11/17 evening. One row of tabs for the graded team; the league bar and its sheet replace the wall of league buttons.
  var TABS = bsTabs.mount($('#tmTabs'), [{id: 'lineup', label: 'Lineup'}, {id: 'roster', label: 'Roster'}, {id: 'league', label: 'League'}, {id: 'waivers', label: 'Waivers'}], {root: out, key: 'bs_tab_team'});
  var QUIET = false;   // true while the page loads a league by itself (a saved username, a league picked from the sheet): no jump down the page
  bsLg.mount({bar: $('#lgbar'), get: get, ns: 'lu', sortLabel: 'Needs you first',
    extra: function(l, ros){ return playersMap().then(function(pm){ try{ saveLeague(l, pm, ros); }catch(e){ console.error(e); } return lineupCheck(l, pm, ros); }); },
    onUpdate: function(){ allRender(); },
    onPick: function(l){ QUIET = true; pick(l, $('#leagues').children[state.leagues.indexOf(l)]); },
    onChange: function(){ bsLg.clear(); state.user = null; allRender(); $('#sleeperBox').classList.remove('conn'); out.hidden = true; var i = $('#user'); i.value = ''; i.focus(); } });
  function connect(byHand){ QUIET = !byHand;
    var u = $('#user').value.trim().replace(/^@/, ''); if(!u) return;
    $('#go').disabled = true; say('Looking up ' + u + ' on Sleeper…'); out.hidden = true; $('#leagues').innerHTML = ''; $('#leagues').classList.remove('picked');
    get('state/nfl').then(function(st){ state.season = String(st.season || new Date().getFullYear()); state.week = st.week || WEEK; return get('user/' + encodeURIComponent(u)); })
    .then(function(user){ if(!user || !user.user_id) throw new Error('no user'); state.user = user; try{ localStorage.setItem('bs_sleeper_user', u); }catch(e){}
      return get('user/' + user.user_id + '/leagues/nfl/' + state.season); })
    .then(function(ls){ ls = (ls || []).filter(function(l){ return l.status !== 'pre_draft'; }); state.leagues = ls;
      if(!ls.length){ say('No ' + state.season + ' NFL leagues on that account.', true); return; }
      say(''); var box = $('#leagues'); var last = ''; try{ last = localStorage.getItem('bs_sleeper_league') || ''; }catch(e){}
      $('#sleeperBox').classList.add('conn'); bsLg.set(state.user, u, ls, null); allRender();
      ls.forEach(function(l){ var b = document.createElement('button'); b.type = 'button'; b.className = 'lgo'; b.innerHTML = esc(l.name) + '<small>' + l.total_rosters + ' teams · ' + esc(scoringLabel(l.scoring_settings)) + '</small>'; b.addEventListener('click', function(){ pick(l, b); }); box.appendChild(b); });
      if(ls.length > 1){ var sw = document.createElement('button'); sw.type = 'button'; sw.className = 'lgsw'; sw.textContent = 'Switch league (' + ls.length + ') ▾'; sw.addEventListener('click', function(){ box.classList.remove('picked'); }); box.appendChild(sw); }
      var auto = ls.filter(function(l){ return l.league_id === last; })[0] || ls[0];
      if(auto) pick(auto, box.children[ls.indexOf(auto)]); })
    .catch(function(e){ say('Could not find that Sleeper username. Check the spelling (it is the username, not the team name).', true); console.error(e); })
    .then(function(){ $('#go').disabled = false; });
  }
  function pick(l, btn){
    state.league = l; try{ localStorage.setItem('bs_sleeper_league', l.league_id); }catch(e){} bsLg.current(l);
    Array.prototype.forEach.call($('#leagues').children, function(b){ b.classList.toggle('on', b === btn); });
    $('#leagues').classList.add('picked');
    say('Loading ' + l.name + '…'); out.hidden = true;
    var wk = Math.min(Math.max(state.week || WEEK, 1), 18);
    Promise.all([playersMap(), get('league/' + l.league_id + '/rosters'), get('league/' + l.league_id + '/users'), get('league/' + l.league_id + '/matchups/' + wk).catch(function(){ return []; }), get('players/nfl/trending/add?lookback_hours=24&limit=40').catch(function(){ return []; })])
    .then(function(r){ var chk; try{ chk = lineupCheck(l, r[0], r[1]); }catch(e){ console.error(e); }
      bsLg.note(l.league_id, r[1], chk); render(l, r[0], r[1], r[2], r[3], r[4], wk); say('');
      if(AFTER){ var f = AFTER; AFTER = null; f(); }
      if(state.leagues.length > 1){ SCANNED = true; bsLg.scan(); allRender(); } })   // the other leagues: one rosters call each, three at a time, kept for half an hour
    .catch(function(e){ say('Sleeper did not answer for that league. Try again in a moment.', true); console.error(e); });
  }

  function render(l, pm, rosters, users, matchups, trending, wk){
    LASTR = [l, pm, rosters, users, matchups, trending, wk];
    var s = l.scoring_settings || {}; var slots = l.roster_positions || [];
    var me = l.me || (state.user && state.user.user_id); var manual = !!l.manual;
    var mine = rosters.filter(function(r){ return r.owner_id === me || (r.co_owners || []).indexOf(me) >= 0; })[0];
    if(!mine){ say('You are not on a roster in ' + l.name + '.', true); return; }
    var uname = {}; users.forEach(function(u){ uname[u.user_id] = (u.metadata && u.metadata.team_name) || u.display_name; });
    var hot = {}; (trending || []).forEach(function(t){ hot[t.player_id] = t.count; });
    var owned = {}; rosters.forEach(function(r){ (r.players || []).forEach(function(id){ owned[id] = r.roster_id; }); });

    var entry = mkEntry(pm, s);
    var roster = (mine.players || []).map(entry);
    var pool = roster.filter(function(e){ return e.flag !== 'out' && e.flag !== 'bye'; }).map(function(e){ return {id: e.id, pos: e.pos, pts: e.pts, e: e}; });
    var best = optimal(slots, pool);
    var byId = {}; roster.forEach(function(e){ byId[e.id] = e; });
    var curStarters = (mine.starters || []).filter(function(id){ return id && id !== '0'; }); var noCur = !curStarters.length;
    var curTotal = 0; curStarters.forEach(function(id){ var e = byId[id]; if(e) curTotal += e.pts; });
    var bestTotal = 0; Object.keys(best).forEach(function(i){ bestTotal += best[i].pts; });
    var startSet = {}; Object.keys(best).forEach(function(i){ startSet[best[i].id] = 1; });

    // opponent this week
    var myM = (matchups || []).filter(function(m){ return m.roster_id === mine.roster_id; })[0];
    var oppM = myM ? (matchups || []).filter(function(m){ return m.matchup_id === myM.matchup_id && m.roster_id !== mine.roster_id; })[0] : null;
    var oppRoster = oppM ? rosters.filter(function(r){ return r.roster_id === oppM.roster_id; })[0] : null;
    var oppTotal = 0, oppN = 0;
    if(oppM){ (oppM.starters || []).forEach(function(id){ if(id && id !== '0'){ var e = entry(id); oppTotal += e.pts; oppN++; } }); }
    var oppName = oppRoster ? (uname[oppRoster.owner_id] || 'Opponent') : '';
    var myName = uname[mine.owner_id] || state.user.display_name;

    // tiles
    var nStart = Object.keys(best).length; var sd = Math.sqrt(nStart) * 5.2; // ~5.2 pts of noise per starter, independent
    var wp = oppM ? normalCdf((bestTotal - oppTotal) / (sd * Math.SQRT2)) : null;
    var gain = bestTotal - curTotal;
    $('#tiles').innerHTML =
      '<div><small>Model lineup</small><b>' + f1(bestTotal) + '</b><span>best ' + nStart + ' starters by the model</span></div>' +
      (noCur ? '<div><small>Your current lineup</small><b>—</b><span>' + (manual ? 'star your current starters to see what the swaps are worth' : 'no starters set in Sleeper yet') + '</span></div>' : '<div><small>Your current lineup</small><b>' + f1(curTotal) + '</b><span>' + (gain > 0.05 ? '<span style="color:var(--good)">+' + f1(gain) + ' available</span> with the swaps below' : 'already the model\'s lineup') + '</span></div>') +
      (oppM ? '<div><small>' + esc(oppName) + '</small><b>' + f1(oppTotal) + '</b><span>their current starters, same model</span></div><div class="wp"><small>Win chance</small><b>' + pct(wp) + '</b><span>model lineup vs their current one</span></div>' : '<div><small>Matchup</small><b>—</b><span>no Week ' + wk + ' matchup found</span></div>');
    $('#oppbar').innerHTML = oppM ? '<div class="side"><b>' + f1(bestTotal) + '</b><span>' + esc(myName) + '</span></div><div class="vs">VS</div><div class="side r"><b>' + f1(oppTotal) + '</b><span>' + esc(oppName) + '</span></div>' : '';
    $('#meter').innerHTML = oppM ? '<i style="width:' + (wp * 100).toFixed(1) + '%"></i>' : ''; $('#meter').hidden = !oppM;
    // owner 11/6 insurance: their best starters and the FanDuel over that cashes in exactly the game where he beats you. The win chance
    // "if it hits" moves their total by what an over has meant for a fantasy day: research/insurance_shift.py (2024-26, his own median as
    // the line) - over on the main stat = +24% of his average for a QB, +34% RB, +46% WR, +45% TE; a TD = +34 / 61 / 74 / 78%. Lines that
    // are not coin flips scale by the normal tail (E[x | over] grows as the over gets less likely).
    var OVUP = {QB: 0.24, RB: 0.34, WR: 0.46, TE: 0.45}, TDUP = {QB: 0.34, RB: 0.61, WR: 0.74, TE: 0.78};
    var insH = '';
    if(oppM){
      var ostars = (oppM.starters || []).filter(function(id){ return id && id !== '0'; }).map(entry)
        .filter(function(e){ var b = e.mp && e.mp.ins; return b && e.flag !== 'out' && e.flag !== 'bye' && !(b[7] && Date.now() > b[7]); })
        .sort(function(a, b){ return b.pts - a.pts; }).slice(0, 3);
      if(ostars.length) insH = '<h3>Insure against their stars</h3><p class="r">If one of these goes off you probably lose your matchup - each bet cashes in exactly that game.</p><ul>' + ostars.map(function(e){
        var b = e.mp.ins, ph = Math.min(0.95, Math.max(0.05, b[5])), z = invNorm(1 - ph), ps = e.mp.p;
        var up = e.pts * (b[6] === 't' ? (TDUP[ps] || 0.6) : (OVUP[ps] || 0.4) * (Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI) / ph) / 0.7979);
        var wpHit = normalCdf((bestTotal - oppTotal - up) / (sd * Math.SQRT2));
        var url = 'https://sportsbook.fanduel.com/addToBetslip?marketId[0]=' + encodeURIComponent(b[3]) + '&selectionId[0]=' + encodeURIComponent(b[4]);
        return '<li><div><b>' + esc(e.name) + '</b> <span>' + (b[6] === 't' ? 'anytime TD' : 'over ' + b[1] + ' ' + esc(b[0])) + ' · ' + (b[2] > 0 ? '+' + b[2] : b[2]) + '</span>' +
          '<small>If it hits, your win chance goes ' + pct(wp) + ' → <b>' + pct(wpHit) + '</b></small></div><a class="fdb" href="' + url + '" target="_blank" rel="noopener">FanDuel</a></li>'; }).join('') + '</ul>';
    }
    $('#ins').innerHTML = insH; $('#ins').hidden = !insH;
    var nfd = roster.filter(function(e){ return e.mp && e.mp.fd; }).length;
    $('#fdm').hidden = !nfd;
    $('#fdm').innerHTML = '<span>Points</span>' + [['m', 'Our model'], ['f', 'FanDuel lines'], ['b', 'Blend']].map(function(x){ return '<button type="button" data-fm="' + x[0] + '" class="' + (FPM === x[0] ? 'on' : '') + '">' + x[1] + '</button>'; }).join('') +
      '<small>' + (FPM === 'f' ? 'Each player\'s FanDuel props added up and scored your league\'s way (our model where FanDuel has no line).' : FPM === 'b' ? 'Half our model, half FanDuel\'s lines - on single props that mix has graded better than either alone.' : '<b>FD</b> under each player = what his FanDuel props add up to in your scoring.') + '</small>';

    // lineup list
    var li = ''; var changes = 0;
    var benched = curStarters.filter(function(id){ return byId[id] && !startSet[id]; }).map(function(id){ return byId[id]; });
    slots.forEach(function(sl, i){
      if(sl === 'BN' || sl === 'IR' || sl === 'TAXI') return;
      var p = best[i]; var cur = null;
      if(p && curStarters.indexOf(p.id) < 0){ var el = FLEX[sl] || []; var k = -1;
        benched.forEach(function(b, j){ if(k < 0 && b.pos === p.pos) k = j; }); if(k < 0) benched.forEach(function(b, j){ if(k < 0 && el.indexOf(b.pos) >= 0) k = j; });
        if(k >= 0) cur = benched.splice(k, 1)[0]; }
      var wasStarting = p && curStarters.indexOf(p.id) >= 0; var chg = p && !wasStarting && !noCur;
      if(chg) changes++;
      li += '<li class="' + (chg ? 'chg' : '') + '"><span class="slot">' + esc(sl.replace('SUPER_FLEX', 'SFLX').replace('REC_FLEX', 'W/T').replace('WRRB_FLEX', 'W/R')) + '</span>' +
        (p ? '<span class="who"><b>' + esc(p.e.name) + tagFor(p.e) + '</b><span>' + esc(p.pos) + (p.e.mp ? ' · ' + esc(p.e.mp.t) + (p.e.mp.k ? ' · ' + esc(p.e.mp.k) : '') : '') + '</span></span><span class="pts"><b>' + f1(p.pts) + '</b>' + dpill(p.e.mp) + altPts(p.e, s) + '</span>' : '<span class="who"><b style="color:var(--mute)">nobody healthy fits</b></span><span class="pts"><b>0.0</b></span>') +
        (chg ? '<span class="was">' + (cur ? 'over <b>' + esc(cur.name) + '</b> (' + f1(cur.pts) + (cur.flag === 'out' ? ', out' : cur.flag === 'bye' ? ', bye' : '') + ')' : 'moves into the lineup') + '</span>' : '') + '</li>';
    });
    $('#lineup').innerHTML = li;
    $('#lineupH').innerHTML = '<b>Lineup check</b> ' + (noCur ? '<span class="r">the model\'s lineup for this roster</span>' : changes ? '<span class="r" style="color:var(--good)">' + changes + ' change' + (changes > 1 ? 's' : '') + ' · +' + f1(gain) + ' pts</span>' : '<span class="r">your starters match the model</span>');

    // owner 11/5: a signed-in user's roster follows the account (fantasy_rosters) so the alert function can push official inactives on
    // Sunday ("X is inactive - best bench play Y") and the Saturday-night lineup check. Starters = Sleeper's current lineup; bench = the rest.
    syncRoster(l, roster, curStarters);
    // full roster
    roster.sort(function(a, b){ return b.pts - a.pts || a.name.localeCompare(b.name); });
    $('#roster').innerHTML = roster.map(function(e){ return '<li class="' + (startSet[e.id] ? 'st' : '') + '"><span class="pz">' + esc(e.pos) + '</span><span class="who"><b>' + esc(e.name) + tagFor(e) + '</b><span>' + (e.mp ? esc(e.mp.t) + (e.mp.o ? ' vs ' + esc(e.mp.o) : '') + (e.mp.role && e.mp.role !== e.pos ? ' · ' + esc(e.mp.role) : '') : 'not in the model this week') + '</span></span><span class="pts"><b>' + f1(e.pts) + '</b><small>' + (startSet[e.id] ? 'start' : 'bench') + '</small>' + altPts(e, s) + '</span></li>'; }).join('');

    // waivers: best unowned by position, with trending-add flag; compare to your weakest starter at that position
    var worst = {}; Object.keys(best).forEach(function(i){ var p = best[i]; if(!(p.pos in worst) || p.pts < worst[p.pos]) worst[p.pos] = p.pts; });
    // 11/19 (owner: "Ken Walker is not on the waiver wire in ANY league"): Sleeper lists a second, unsigned "Kenneth Walker" and the name match
    // handed him the Chiefs back's projection. A model player someone already rosters is never a free agent, whatever other entry shares his name.
    var taken = new Set(); Object.keys(owned).forEach(function(id){ var m = modelFor(pm[id]); if(m) taken.add(m); });
    var fa = [], faSeen = new Map(); Object.keys(pm).forEach(function(id){ if(owned[id]) return; var sp = pm[id]; var mp = modelFor(sp); if(!mp || !mp.act || mp.o === 'BYE' || badInjury(sp)) return;
      if(taken.has(mp) || stale(mp, hot[id])) return;
      if(sp.p !== 'DEF' && (!sp.t || sp.p !== mp.p)) return;   // an entry with no team, or at another position, is not the man the model projects
      if(faSeen.has(mp)) return; faSeen.set(mp, id); var pts = ptsFor(mp, s); if(pts > 1) fa.push({id: id, sp: sp, mp: mp, pts: pts, hot: hot[id] || 0}); });
    var wh = ''; ['QB','RB','WR','TE','K','DEF'].forEach(function(pos){
      if(!slots.some(function(sl){ return (FLEX[sl] || []).indexOf(pos) >= 0; })) return;
      var list = fa.filter(function(x){ return x.mp.p === pos; }).sort(function(a, b){ return b.pts - a.pts; }).slice(0, 5);
      if(!list.length) return;
      wh += '<div><h3>' + pos + '</h3><ul>' + list.map(function(x){ var up = (pos in worst) ? x.pts - worst[pos] : null; return '<li><div><b>' + esc(pos === 'DEF' ? x.sp.n + ' D/ST' : x.sp.n) + thinTag(x.mp) + snapTag(x.mp) + sosTag(x.mp) + (x.hot ? '<span class="bt hot" title="' + x.hot + ' adds on Sleeper in the last 24h">trending</span>' : '') + (/Questionable/i.test(x.sp.i) ? '<span class="bt q">Q</span>' : '') + '</b><span>' + esc(x.mp.t) + ' vs ' + esc(x.mp.o) + (x.mp.role && x.mp.role !== pos ? ' · ' + esc(x.mp.role) : '') + '</span></div><div class="pts">' + f1(x.pts) + (up !== null && up >= 0.05 ? '<small>+' + f1(up) + ' over your ' + pos + (worst[pos] === 0 ? ' hole' : '') + '</small>' : '') + '</div></li>'; }).join('') + '</ul></div>';
    });
    $('#waiv').innerHTML = wh || '<div><p class="note">No free agents clear the model this week.</p></div>';
    $('#waivH').innerHTML = manual ? '<b>Players to target</b> <span class="r">best players not on your roster, by the model · the ones your league mates have not grabbed are your waiver claims</span>' : '<b>Waiver wire</b> <span class="r">best free agents in this league by the model · trending = most-added on Sleeper today</span>';
    $('#waivNote').textContent = manual ? '"Over your X" compares the player to the weakest player the model would start at that spot this week. Check your league\'s free-agent list to see which of these are actually available.' : '"Over your X" compares the free agent to the weakest player the model would start at that spot this week. A one-week number is not a season-long ranking; treat the big gaps as the ones worth a claim.';
    // owner 11/4 ("the few apps on the phone"): the whole league by the model - power rankings + every matchup with a win chance, shareable
    try {
      var sdAll = Math.sqrt(Math.max(nStart, 1)) * 5.2;
      var teams = rosters.map(function(r){ var ro = (r.players || []).map(entry); var pl = ro.filter(function(e){ return e.flag !== 'out' && e.flag !== 'bye'; }).map(function(e){ return {id: e.id, pos: e.pos, pts: e.pts, e: e}; });
        var b = optimal(slots, pl); var tot = 0; Object.keys(b).forEach(function(i){ tot += b[i].pts; });
        var top = null; Object.keys(b).forEach(function(i){ if(!top || b[i].pts > top.pts) top = b[i]; });
        var curT = 0; (r.starters || []).forEach(function(id){ if(id && id !== '0'){ var e = ro.filter(function(x){ return x.id === id; })[0]; if(e) curT += e.pts; }});
        var rec = (r.settings && r.settings.wins != null) ? (r.settings.wins + '-' + (r.settings.losses || 0) + ((r.settings.ties) ? '-' + r.settings.ties : '')) : '';
        return {r: r, name: uname[r.owner_id] || ('Team ' + r.roster_id), tot: tot, cur: curT, top: top ? top.e.name : '', rec: rec, me: r.roster_id === mine.roster_id}; });
      teams.sort(function(a, b){ return b.tot - a.tot; });
      if(teams.length >= 3 && !manual){
        $('#prTitle').textContent = l.name; $('#prSub').textContent = 'Power rankings by the BetSweep model · Week ' + wk + ' · ' + scoringLabel(s);
        $('#pr').innerHTML = teams.map(function(t, i){ return '<li class="' + (t.me ? 'me' : '') + '"><b>' + esc(t.name) + (t.rec ? '<small>' + esc(t.rec) + '</small>' : '') + (t.top ? '<small>' + esc(t.top) + '</small>' : '') + '</b><em>' + f1(t.tot) + '</em></li>'; }).join('');
        var byRid = {}; teams.forEach(function(t){ byRid[t.r.roster_id] = t; });
        var pairs = {}; (matchups || []).forEach(function(m){ if(m.matchup_id == null) return; (pairs[m.matchup_id] = pairs[m.matchup_id] || []).push(m); });
        var mh = ''; Object.keys(pairs).forEach(function(k){ var pr = pairs[k]; if(pr.length !== 2) return; var A = byRid[pr[0].roster_id], B = byRid[pr[1].roster_id]; if(!A || !B) return;
          var w = normalCdf((A.tot - B.tot) / (sdAll * Math.SQRT2)); var af = w >= 0.5;
          mh += '<div class="mup2"><span class="nm">' + esc(A.name) + '</span><b class="' + (af ? 'fav' : '') + '">' + f1(A.tot) + '</b><i>' + (af ? '◀ ' + pct(w) : pct(1 - w) + ' ▶') + '</i><b class="' + (af ? '' : 'fav') + '">' + f1(B.tot) + '</b><span class="nm r">' + esc(B.name) + '</span></div>'; });
        $('#mups').innerHTML = mh ? '<div class="mup2 mhd"><span class="nm">This week</span><b></b><i>win chance</i><b></b><span class="nm r">model pts</span></div>' + mh : '';
        $('#leaguePanel').hidden = false;
        var sh = $('#prShare'); if(sh && !sh.dataset.wired){ sh.dataset.wired = '1'; sh.addEventListener('click', function(){ var el = $('#prcard'); if(!window.html2canvas){ if(navigator.share) navigator.share({title: l.name + ' by the model', url: location.href}); return; } sh.disabled = true;
          html2canvas(el, {backgroundColor: '#0f141c', scale: 2, useCORS: true, logging: false}).then(function(c){ return new Promise(function(res){ c.toBlob(res, 'image/png'); }); }).then(function(blob){ var f = new File([blob], 'league-by-the-model.png', {type: 'image/png'});
            if(navigator.canShare && navigator.canShare({files: [f]})) return navigator.share({files: [f], title: l.name + ' by the model', text: 'Power rankings by the BetSweep model - betsweep.co/team/'});
            var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'league-by-the-model.png'; a.click(); }).catch(function(e){ console.warn(e); }).then(function(){ sh.disabled = false; }); }); }
      } else { $('#leaguePanel').hidden = true; }
    } catch(e){ console.warn('league block', e); }
    $('#leagueH').innerHTML = '<b>' + esc(l.name) + '</b> <span class="r">' + esc(scoringLabel(s)) + ' · Week ' + wk + (wk !== WEEK ? ' (model is on Week ' + WEEK + ')' : '') + (manual ? ' · built by hand' : '') + '</span>';
    // a hand-built team has no league to rank: that tab goes, and the reader is not left on it
    var lt = $('#tmTabs [data-t="league"]'); if(lt){ lt.hidden = $('#leaguePanel').hidden; if(lt.hidden && TABS.cur() === 'league') TABS.show('lineup', true); }
    out.hidden = false; if(!QUIET) out.scrollIntoView({block: 'start', behavior: 'smooth'}); QUIET = false;
  }
  function sosTag(mp){ var d = mp && mp.sos; if(!d || Math.abs(d) < 0.3) return ''; return '<span class="bt sos ' + (d > 0 ? 'up' : 'dn') + '" title="Strength of schedule: the defenses this player has faced so far made his season numbers look ' + (d > 0 ? 'worse' : 'better') + ' than they are; projection ' + (d > 0 ? 'raised' : 'lowered') + ' ' + Math.abs(d).toFixed(1) + ' pts for this matchup">SOS ' + (d > 0 ? '+' : '\u2212') + Math.abs(d).toFixed(1) + '</span>'; }
  // 11/19: thin or old evidence. stale() keeps a man off the Waivers list (one or two games all year and his team has played twice or more
  // since) unless Sleeper managers are adding him today; thinTag() says so wherever his projection is still shown.
  function stale(mp, hot){ return !!(mp && mp.gn != null && mp.gn <= 2 && mp.idle >= 2 && !hot); }
  function thinTag(mp){ if(!mp || mp.gn == null) return ''; if(mp.idle >= 2) return '<span class="bt sd" title="He has not played in his team\'s last ' + mp.idle + ' games. The projection is built on older games - treat it as a guess.">last played Wk ' + mp.lw + '</span>'; if(mp.gn <= 2) return '<span class="bt sd" title="Only ' + mp.gn + ' game' + (mp.gn === 1 ? '' : 's') + ' this season behind this projection.">' + mp.gn + ' game' + (mp.gn === 1 ? '' : 's') + '</span>'; return ''; }
  function snapTag(mp){ return mp && mp.sd ? '<span class="bt sd" title="Snap share down: ' + mp.sd[0] + '% of snaps over the last 2 games vs ' + mp.sd[1] + '% for the season; projection trimmed ' + mp.sd[2] + '%">snaps ↓' + mp.sd[2] + '%</span>' : ''; }
  function tagFor(e){ return (e.mp ? thinTag(e.mp) + snapTag(e.mp) + sosTag(e.mp) : '') + (e.flag === 'out' ? '<span class="bt out">' + (e.sp.i && /IR|PUP|Sus/i.test(e.sp.i) ? esc(e.sp.i) : 'OUT') + '</span>' : e.flag === 'bye' ? '<span class="bt bye">BYE</span>' : e.flag === 'q' ? '<span class="bt q" title="' + (e.mp && e.mp.qp ? 'Questionable: players in this spot played ' + Math.round(e.mp.qp * 100) + '% of the time in 2024-25; projection uses the snaps he gets if he plays' : 'Questionable') + '">Q' + (e.mp && e.mp.qp ? ' · plays ~' + Math.round(e.mp.qp * 100) + '%' : '') + '</span>' : e.flag === 'np' ? '<span class="bt np">no proj</span>' : ''); }


  // ---- Manual roster builder (no Sleeper) ----
  var M = {roster: [], starters: {}, opp: []};
  var active = P.map(function(p, i){ return {i: i, p: p}; }).filter(function(x){ return true; });
  function pLabel(p){ return (p.p === 'DEF' ? p.n + ' D/ST' : p.n) + ' · ' + p.p + ' · ' + p.t + (p.o === 'BYE' ? ' · bye' : ''); }
  function searchBox(inputSel, listSel, onPick){
    var inp = $(inputSel), list = $(listSel);
    function show(){
      var q = norm(inp.value); list.innerHTML = ''; if(q.length < 2){ list.hidden = true; return; }
      var hits = active.filter(function(x){ return norm(x.p.n).indexOf(q) >= 0 || (x.p.p === 'DEF' && norm(x.p.t).indexOf(q) >= 0); }).sort(function(a, b){ return (b.p.act - a.p.act) || (b.p.fp - a.p.fp); }).slice(0, 8);
      if(!hits.length){ list.hidden = true; return; }
      hits.forEach(function(x){ var b = document.createElement('button'); b.type = 'button'; b.innerHTML = '<b>' + esc(x.p.p === 'DEF' ? x.p.n + ' D/ST' : x.p.n) + '</b><span>' + esc(x.p.p + ' · ' + x.p.t + (x.p.o && x.p.o !== 'BYE' ? ' vs ' + x.p.o : x.p.o === 'BYE' ? ' · bye' : '') + (x.p.act ? '' : ' · inactive')) + '</span>'; b.addEventListener('mousedown', function(ev){ ev.preventDefault(); onPick(x.i); inp.value = ''; list.hidden = true; inp.focus(); }); list.appendChild(b); });
      list.hidden = false;
    }
    inp.addEventListener('input', show); inp.addEventListener('focus', show); inp.addEventListener('blur', function(){ setTimeout(function(){ list.hidden = true; }, 150); });
    inp.addEventListener('keydown', function(e){ if(e.key === 'Enter'){ e.preventDefault(); var f = list.querySelector('button'); if(f && !list.hidden) f.dispatchEvent(new MouseEvent('mousedown')); } });
  }
  function chips(){
    $('#mroster').innerHTML = M.roster.map(function(i){ var p = P[i]; return '<li class="' + (M.starters[i] ? 'st' : '') + '"><button type="button" class="star" data-i="' + i + '" title="' + (M.starters[i] ? 'in your current lineup (tap to bench)' : 'tap if this player is in your current lineup') + '">' + (M.starters[i] ? '★' : '☆') + '</button><span class="pz">' + esc(p.p) + '</span><span class="who"><b>' + esc(p.p === 'DEF' ? p.n + ' D/ST' : p.n) + '</b><span>' + esc(p.t + (p.o === 'BYE' ? ' · bye' : p.o ? ' vs ' + p.o : '')) + '</span></span><button type="button" class="rm" data-i="' + i + '" aria-label="remove">×</button></li>'; }).join('') || '<li class="empty">No players yet. Search above and add your whole roster, bench included.</li>';
    $('#mopp').innerHTML = M.opp.map(function(i){ var p = P[i]; return '<li><span class="pz">' + esc(p.p) + '</span><span class="who"><b>' + esc(p.p === 'DEF' ? p.n + ' D/ST' : p.n) + '</b><span>' + esc(p.t) + '</span></span><button type="button" class="rm" data-i="' + i + '" aria-label="remove">×</button></li>'; }).join('') || '<li class="empty">Optional: add your opponent\'s starters to get a win chance.</li>';
    var n = M.roster.length, ns = Object.keys(M.starters).length; $('#mcount').textContent = n ? (n + ' players' + (ns ? ' · ' + ns + ' starred as current starters' : '')) : '';
    try{ localStorage.setItem('bs_manual', JSON.stringify({r: M.roster.map(function(i){ return P[i].n + '|' + P[i].t + '|' + P[i].p; }), s: M.roster.filter(function(i){ return M.starters[i]; }).map(function(i){ return P[i].n + '|' + P[i].t + '|' + P[i].p; }), o: M.opp.map(function(i){ return P[i].n + '|' + P[i].t + '|' + P[i].p; }), sc: readScoring(), sl: readSlots()})); }catch(e){}
  }
  $('#mroster').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; var i = +b.dataset.i; if(b.classList.contains('rm')){ M.roster = M.roster.filter(function(x){ return x !== i; }); delete M.starters[i]; } else { if(M.starters[i]) delete M.starters[i]; else M.starters[i] = 1; } chips(); });
  $('#mopp').addEventListener('click', function(e){ var b = e.target.closest('button.rm'); if(!b) return; var i = +b.dataset.i; M.opp = M.opp.filter(function(x){ return x !== i; }); chips(); });
  searchBox('#msearch', '#mlist', function(i){ if(M.roster.indexOf(i) < 0) M.roster.push(i); chips(); });
  searchBox('#osearch', '#olist', function(i){ if(M.opp.indexOf(i) < 0) M.opp.push(i); chips(); });
  // ---- owner 11/9: import a roster from ESPN / Yahoo screenshots. OCR runs in the browser (tesseract.js, loaded on first use);
  // every line is matched against this week's player pool: full name, or "J. Allen" + team/position to break ties, D/ST by nickname or city.
  // Lines that start with a lineup slot (QB, RB, WR, TE, FLEX, W/R/T, D/ST, DEF, K, OP) are starred as current starters; BE / BN / IR are bench.
  var TESS = 'https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js';
  function loadTess(){ if(window.Tesseract) return Promise.resolve(window.Tesseract);
    return new Promise(function(res, rej){ var s = document.createElement('script'); s.src = TESS; s.onload = function(){ res(window.Tesseract); }; s.onerror = rej; document.head.appendChild(s); }); }
  var NICK = {ARI:'cardinals arizona',ATL:'falcons atlanta',BAL:'ravens baltimore',BUF:'bills buffalo',CAR:'panthers carolina',CHI:'bears chicago',CIN:'bengals cincinnati',CLE:'browns cleveland',DAL:'cowboys dallas',DEN:'broncos denver',DET:'lions detroit',GB:'packers green bay',HOU:'texans houston',IND:'colts indianapolis',JAX:'jaguars jacksonville',KC:'chiefs kansas city',LAC:'chargers',LA:'rams',LAR:'rams',LV:'raiders las vegas',MIA:'dolphins miami',MIN:'vikings minnesota',NE:'patriots new england',NO:'saints new orleans',NYG:'giants',NYJ:'jets',PHI:'eagles philadelphia',PIT:'steelers pittsburgh',SEA:'seahawks seattle',SF:'49ers niners san francisco',TB:'buccaneers bucs tampa bay',TEN:'titans tennessee',WAS:'commanders washington'};
  var START = /^(qb|rb|wr|te|flex|w ?r ?t|wr ?te|rb ?wr|rb ?wr ?te|wr ?rb|op|sflex|superflex|super flex|q ?w ?r ?t|dst|d ?st|def|k|dl|db|lb|idp)$/, BENCH = /^(be|bn|bench|ir|ir\+|res|out)$/;
  function tokens(s){ return String(s || '').replace(/[|\[\](){}“”"]/g, ' ').replace(/\//g, ' ').split(/\s+/).filter(Boolean); }
  function matchLine(raw){
    var n = norm(raw.replace(/[\/]/g, ' ')); if(n.length < 3) return null;
    var words = n.split(' '), up = ' ' + raw.toUpperCase().replace(/[^A-Z ]/g, ' ').replace(/\s+/g, ' ') + ' ';
    var best = null, bestScore = 0;
    P.forEach(function(p, i){
      if(p.p === 'DEF'){ var keys = (NICK[p.t] || '').split(' ').concat([norm(p.n)]).filter(function(k){ return k.length > 3; });
        if(/\b(d ?st|def|defense)\b/.test(n) && keys.some(function(k){ return n.indexOf(k) >= 0; })){ if(3 > bestScore){ best = i; bestScore = 3; } } return; }
      var nm = norm(p.n).split(' '); if(nm.length < 2) return; var first = nm[0], last = nm.slice(1).join(' ');
      var li = n.indexOf(last); if(li < 0) return;
      if(li > 0 && /[a-z0-9]/.test(n[li - 1])) return;   // whole word
      var after = n[li + last.length]; if(after && /[a-z0-9]/.test(after)) return;
      var pre = n.slice(0, li).trim().split(' '), w = pre[pre.length - 1] || '';
      var sc = 0;
      if(n.indexOf(first + ' ' + last) >= 0) sc = 4;
      else if(w === first[0] || (w.length <= 2 && w[0] === first[0])) sc = 2;   // "J. Allen" (dot already stripped)
      else return;
      if(up.indexOf(' ' + String(p.t).toUpperCase() + ' ') >= 0 || (p.t === 'LAR' && up.indexOf(' LAR ') >= 0)) sc += 1;
      if(up.indexOf(' ' + p.p + ' ') >= 0) sc += 0.5;
      sc += (p.act ? 0.3 : 0) + Math.min(0.2, (p.fp || 0) / 100);
      if(sc > bestScore){ best = i; bestScore = sc; }
    });
    if(best == null) return null;
    var first2 = norm(raw).split(' ')[0] || '', slot = START.test(first2) ? 's' : (BENCH.test(first2) ? 'b' : '');
    return {i: best, slot: slot};
  }
  function parseText(txt, out){
    var mode = '';
    txt.split(/\n/).forEach(function(line){ var l = line.trim(); if(!l) return; var nl = norm(l);
      if(/^(bench|bn|be)$/.test(nl) || /^bench\b/.test(nl)) { mode = 'b'; return; }
      if(/^(starters|lineup|starting lineup|active roster)$/.test(nl)) { mode = 's'; return; }
      var m = matchLine(l); if(!m) return; var slot = m.slot || mode;
      if(!(m.i in out)) out[m.i] = slot; else if(slot === 's') out[m.i] = 's'; });
  }
  $('#mimg').addEventListener('change', function(){
    var files = Array.prototype.slice.call(this.files || [], 0, 4); this.value = ''; if(!files.length) return;
    var st = $('#mimgs'); st.textContent = 'Reading ' + files.length + ' screenshot' + (files.length > 1 ? 's' : '') + '… (first time loads the reader, ~10 s)';
    loadTess().then(function(T){ var found = {}, k = 0;
      return files.reduce(function(pr, f){ return pr.then(function(){ return T.recognize(f, 'eng', {logger: function(m){ if(m.status === 'recognizing text') st.textContent = 'Reading screenshot ' + (k + 1) + ' of ' + files.length + '… ' + Math.round((m.progress || 0) * 100) + '%'; }}).then(function(r){ k++; parseText(r.data.text || '', found); }); }); }, Promise.resolve()).then(function(){ return found; });
    }).then(function(found){
      var ids = Object.keys(found).map(Number), added = 0, starred = 0;
      ids.forEach(function(i){ if(M.roster.indexOf(i) < 0){ M.roster.push(i); added++; } if(found[i] === 's'){ M.starters[i] = 1; starred++; } });
      chips();
      st.textContent = ids.length ? ('Found ' + ids.length + ' players (' + added + ' new' + (starred ? ', ' + starred + ' starred as starters' : '') + '). Check the list below - add anyone we missed with the search, tap ✕ on any mistakes.') : 'Could not find any players in that screenshot. Try a clearer, uncropped shot of the roster page, or add them with the search.';
    }).catch(function(){ st.textContent = 'Could not load the screenshot reader - check your connection, or add players with the search.'; });
  });
  document.querySelectorAll('#mscore .seg').forEach(function(seg){ seg.addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; seg.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); }); chips(); }); });
  function segVal(id){ var b = $('#' + id + ' button.on'); return b ? Number(b.dataset.v) : 0; }
  function readScoring(){ return {rec: segVal('sc_rec'), pass_td: segVal('sc_ptd'), bonus_rec_te: segVal('sc_te'), pass_yd: 0.04, rush_yd: 0.1, rec_yd: 0.1, rush_td: 6, rec_td: 6, pass_int: segVal('sc_int')}; }
  function readSlots(){ var o = {}; document.querySelectorAll('#mslots input').forEach(function(i){ o[i.dataset.s] = Math.max(0, Math.min(4, parseInt(i.value || '0', 10) || 0)); }); return o; }
  function slotList(o){ var out = []; ['QB','RB','WR','TE','FLEX','SUPER_FLEX','K','DEF'].forEach(function(k){ for(var i = 0; i < (o[k] || 0); i++) out.push(k); }); return out; }
  document.querySelectorAll('#mslots input').forEach(function(i){ i.addEventListener('change', chips); });
  $('#mgo').addEventListener('click', function(){
    if(!M.roster.length){ say('Add at least a few players first.', true); return; }
    var slots = slotList(readSlots()); if(!slots.length){ say('Set at least one lineup slot.', true); return; }
    var pm = {}; M.roster.concat(M.opp).forEach(function(i){ var p = P[i]; pm['m' + i] = {n: p.n, t: p.t, p: p.p, i: '', mp: p}; });
    var ids = M.roster.map(function(i){ return 'm' + i; }); var st = M.roster.filter(function(i){ return M.starters[i]; }).map(function(i){ return 'm' + i; });
    var oids = M.opp.map(function(i){ return 'm' + i; });
    // everyone else is "available": give the target list the full model pool
    P.forEach(function(p, i){ if(!pm['m' + i]) pm['m' + i] = {n: p.n, t: p.t, p: p.p, i: '', mp: p}; });
    var rosters = [{roster_id: 1, owner_id: 'me', players: ids, starters: st}]; var matchups = [];
    if(oids.length){ rosters.push({roster_id: 2, owner_id: 'opp', players: oids, starters: oids}); matchups = [{roster_id: 1, matchup_id: 1, starters: st}, {roster_id: 2, matchup_id: 1, starters: oids}]; }
    var l = {name: 'My roster', scoring_settings: readScoring(), roster_positions: slots, manual: true, me: 'me'};
    say(''); render(l, pm, rosters, [{user_id: 'me', display_name: 'My roster'}, {user_id: 'opp', display_name: 'Opponent'}], matchups, [], WEEK);
  });
  document.querySelectorAll('.mode button').forEach(function(b){ b.addEventListener('click', function(){ document.querySelectorAll('.mode button').forEach(function(x){ x.classList.toggle('on', x === b); }); var man = b.dataset.m === 'manual'; $('#sleeperBox').hidden = man; $('#manualBox').hidden = !man; out.hidden = true; say(''); try{ localStorage.setItem('bs_team_mode', b.dataset.m); }catch(e){} }); });
  // ---- saved teams (bs_teams: [{id, name, data: same shape as bs_manual, saved}]) ----
  function teams(){ try{ var a = JSON.parse(localStorage.getItem('bs_teams') || '[]'); return Array.isArray(a) ? a : []; }catch(e){ return []; } }
  function writeTeams(a){ try{ localStorage.setItem('bs_teams', JSON.stringify(a)); }catch(e){} }
  function curData(){ try{ return JSON.parse(localStorage.getItem('bs_manual') || 'null'); }catch(e){ return null; } }
  var curTeam = null; try{ curTeam = localStorage.getItem('bs_team_cur') || null; }catch(e){}
  function renderTeams(){ var a = teams(), ul = $('#msaved'); if(!ul) return;
    ul.innerHTML = a.length ? a.map(function(t){ var n = (t.data && t.data.r || []).length; return '<li class="' + (t.id === curTeam ? 'on' : '') + '"><b>' + esc(t.name) + '</b><span>' + n + ' players' + (t.data && t.data.o && t.data.o.length ? ' · opponent set' : '') + '</span><button type="button" data-load="' + esc(t.id) + '">' + (t.id === curTeam ? 'Open' : 'Load') + '</button><button type="button" class="rm" data-del="' + esc(t.id) + '" aria-label="delete">×</button></li>'; }).join('') : '<li class="none">No saved teams yet.</li>'; }
  $('#msave').addEventListener('click', function(){ var d = curData(); if(!d || !(d.r || []).length){ say('Add some players before saving.', true); return; }
    var a = teams(), t = a.filter(function(x){ return x.id === curTeam; })[0];
    var name = prompt(t ? 'Save changes to this team (or rename it):' : 'Name this team (e.g. Work league, Home league):', t ? t.name : 'Team ' + (a.length + 1)); if(name === null) return; name = name.trim() || (t ? t.name : 'Team ' + (a.length + 1));
    if(t){ t.name = name; t.data = d; t.saved = Date.now(); } else { t = {id: 't' + Date.now().toString(36), name: name, data: d, saved: Date.now()}; a.push(t); curTeam = t.id; try{ localStorage.setItem('bs_team_cur', curTeam); }catch(e){} }
    writeTeams(a); renderTeams(); say('Saved "' + name + '".' + (window.bsAccount && window.bsAccount.user ? ' It follows you to every device.' : ' Sign in to keep it on every device.')); });
  $('#mnew').addEventListener('click', function(){ M.roster = []; M.starters = {}; M.opp = []; curTeam = null; try{ localStorage.removeItem('bs_team_cur'); }catch(e){} chips(); renderTeams(); out.hidden = true; say(''); $('#msearch').focus(); });
  $('#msaved').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return;
    if(b.dataset.del){ if(!confirmDel(b)) return; writeTeams(teams().filter(function(x){ return x.id !== b.dataset.del; })); if(curTeam === b.dataset.del){ curTeam = null; try{ localStorage.removeItem('bs_team_cur'); }catch(e){} } renderTeams(); return; }
    if(b.dataset.load){ var t = teams().filter(function(x){ return x.id === b.dataset.load; })[0]; if(!t) return; M.roster = []; M.starters = {}; M.opp = []; restoreManual(t.data); curTeam = t.id; try{ localStorage.setItem('bs_team_cur', curTeam); }catch(e){} chips(); renderTeams(); $('#mgo').click(); } });
  function confirmDel(b){ if(b.dataset.armed){ return true; } b.dataset.armed = '1'; b.textContent = 'Delete?'; setTimeout(function(){ delete b.dataset.armed; b.textContent = '×'; }, 2500); return false; }
  function restoreManual(mv){ if(!mv) return;
    var find = function(k){ var a = k.split('|'); for(var i = 0; i < P.length; i++){ if(P[i].n === a[0] && P[i].t === a[1] && P[i].p === a[2]) return i; } for(var j = 0; j < P.length; j++){ if(P[j].n === a[0] && P[j].p === a[2]) return j; } return -1; };
    M.roster = (mv.r || []).map(find).filter(function(i){ return i >= 0; }); (mv.s || []).map(find).forEach(function(i){ if(i >= 0) M.starters[i] = 1; }); M.opp = (mv.o || []).map(find).filter(function(i){ return i >= 0; });
    if(mv.sc){ [['sc_rec', mv.sc.rec], ['sc_ptd', mv.sc.pass_td], ['sc_te', mv.sc.bonus_rec_te], ['sc_int', mv.sc.pass_int]].forEach(function(x){ document.querySelectorAll('#' + x[0] + ' button').forEach(function(b){ b.classList.toggle('on', Number(b.dataset.v) === Number(x[1])); }); }); }
    if(mv.sl){ document.querySelectorAll('#mslots input').forEach(function(i){ if(i.dataset.s in mv.sl) i.value = mv.sl[i.dataset.s]; }); } }
  document.addEventListener('bs-account', renderTeams);
  // restore a hand-built roster
  try{ var mv = JSON.parse(localStorage.getItem('bs_manual') || 'null'); if(mv){
    var find = function(k){ var a = k.split('|'); for(var i = 0; i < P.length; i++){ if(P[i].n === a[0] && P[i].t === a[1] && P[i].p === a[2]) return i; } return -1; };
    M.roster = (mv.r || []).map(find).filter(function(i){ return i >= 0; }); (mv.s || []).map(find).forEach(function(i){ if(i >= 0) M.starters[i] = 1; }); M.opp = (mv.o || []).map(find).filter(function(i){ return i >= 0; });
    if(mv.sc){ [['sc_rec', mv.sc.rec], ['sc_ptd', mv.sc.pass_td], ['sc_te', mv.sc.bonus_rec_te], ['sc_int', mv.sc.pass_int]].forEach(function(x){ document.querySelectorAll('#' + x[0] + ' button').forEach(function(b){ b.classList.toggle('on', Number(b.dataset.v) === Number(x[1])); }); }); }
    if(mv.sl){ document.querySelectorAll('#mslots input').forEach(function(i){ if(i.dataset.s in mv.sl) i.value = mv.sl[i.dataset.s]; }); }
  } }catch(e){}
  chips(); renderTeams();
  try{ if(localStorage.getItem('bs_team_mode') === 'manual' && !new URLSearchParams(location.search).get('u')) $('.mode button[data-m="manual"]').click(); }catch(e){}
  try{ var saved = localStorage.getItem('bs_sleeper_user'); if(saved){ $('#user').value = saved; } }catch(e){}
  var q = new URLSearchParams(location.search).get('u'); if(q){ $('#user').value = q; connect(true); }
  // 11/17 evening: a username already on this device grades the last league by itself - no typing, no button - unless the reader
  // works from a hand-built team.
  else if($('#user').value && !$('#sleeperBox').hidden) connect(false);
})();
"""

body = f'''<div class="tm-wrap">
 <div class="quick"><a class="bsbtn sec" href="/team/compare/">Who should I start?</a><a class="bsbtn sec" href="/trade/#league">Buy or sell?</a></div>
 <section class="panel">
  <div class="mode"><button type="button" class="on" data-m="sleeper">From Sleeper</button><button type="button" data-m="manual">Build it by hand</button></div>
  <div id="sleeperBox">
  <h2><b>Connect your Sleeper</b> <span class="r">read-only · no password · nothing leaves your browser except the Sleeper lookups</span></h2>
  <div class="connect">
   <label for="user">Sleeper username</label>
   <input id="user" type="text" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="Your Sleeper username">
   <button type="button" id="go">Grade my team</button>
   <details class="howd"><summary>How this works</summary><p class="how">Sleeper publishes leagues, rosters and scoring rules through a public read-only feed, so there is nothing to log into. We pull your leagues, apply <b>your league's scoring</b> (PPR, half, TE premium, 6-point passing TDs, all of it) to the model's stat projections for every player, then show the lineup the model would start, what it is worth over your current one, and the best free agents in your league.</p></details>
  </div>
  <div class="lgbar" id="lgbar" hidden></div>
  <div class="allg" id="allg" hidden></div>
  <div class="leagues" id="leagues"></div>
  </div>
  <div id="manualBox" hidden>
   <h2><b>Build your roster</b> <span class="r">any platform · save as many teams as you play · synced when you sign in</span></h2>
   <div class="mstep"><span class="lab">1 · Scoring</span><div id="mscore">
    <span class="seg" id="sc_rec"><button type="button" data-v="1" class="on">Full PPR</button><button type="button" data-v="0.5">Half PPR</button><button type="button" data-v="0">Standard</button></span>
    <span class="seg" id="sc_ptd"><button type="button" data-v="4" class="on">4-pt pass TD</button><button type="button" data-v="6">6-pt pass TD</button></span>
    <span class="seg" id="sc_te"><button type="button" data-v="0" class="on">No TE premium</button><button type="button" data-v="0.5">TE +0.5</button><button type="button" data-v="1">TE +1</button></span>
    <span class="seg" id="sc_int"><button type="button" data-v="-1" class="on">INT −1</button><button type="button" data-v="-2">INT −2</button><button type="button" data-v="0">INT 0</button></span>
   </div></div>
   <div class="mstep"><span class="lab">2 · Lineup slots</span><div id="mslots">
    <label>QB <input type="number" min="0" max="4" value="1" data-s="QB"></label><label>RB <input type="number" min="0" max="4" value="2" data-s="RB"></label><label>WR <input type="number" min="0" max="4" value="2" data-s="WR"></label><label>TE <input type="number" min="0" max="4" value="1" data-s="TE"></label><label>FLEX <input type="number" min="0" max="4" value="1" data-s="FLEX"></label><label>SUPERFLEX <input type="number" min="0" max="2" value="0" data-s="SUPER_FLEX"></label><label>K <input type="number" min="0" max="2" value="1" data-s="K"></label><label>DEF <input type="number" min="0" max="2" value="1" data-s="DEF"></label>
   </div></div>
   <div class="mstep"><span class="lab">3 · Your players</span><div class="mimp"><label class="impb">📷 Import from screenshots<input type="file" id="mimg" accept="image/*" multiple hidden></label><span class="hint" id="mimgs">Upload 1-2 screenshots of your ESPN, Yahoo or other team page; we read the names and add them, starters starred. Nothing is uploaded: it is read on your phone.</span></div><div class="srch"><input id="msearch" type="search" autocomplete="off" placeholder="type a name… e.g. Bijan, JSN, Ravens D"><div class="slist" id="mlist" hidden></div><span class="cnt" id="mcount"></span></div>
    <ul class="chips" id="mroster"></ul>
    <p class="hint">Add everyone, bench included. Tap the ☆ next to the players who are in your lineup right now and the model will show you what each swap is worth; leave them blank and it just builds the best lineup.</p></div>
   <div class="mstep"><span class="lab">4 · Opponent <small>(optional)</small></span><div class="srch"><input id="osearch" type="search" autocomplete="off" placeholder="your opponent's starters, for a win chance"><div class="slist" id="olist" hidden></div></div>
    <ul class="chips" id="mopp"></ul></div>
   <div class="connect" style="padding-top:4px"><button type="button" id="mgo">Grade my roster</button><button type="button" id="msave" class="ghost">Save team</button><button type="button" id="mnew" class="ghost">New team</button></div>
   <div class="mstep" id="msavedWrap"><span class="lab">Saved teams</span><div><ul class="saved" id="msaved"></ul><p class="hint" id="msavedHint">Save every team you play - a home league, a work league, a best-ball - and switch between them here. Signed in, they follow you to every device and show on My BetSweep.</p></div></div>
  </div>
  <div class="msg" id="msg" hidden></div>
 </section>
 <div id="out" hidden>
  <div id="tmTabs"></div>
  <div data-tab="lineup">
  <section class="panel">
   <h2 id="leagueH"></h2>
   <div class="tiles" id="tiles"></div>
   <div class="oppbar" id="oppbar"></div>
   <div class="meter" id="meter" hidden></div>
   <div class="ins" id="ins" hidden></div>
  </section>
  <section class="panel">
   <h2 id="lineupH"><b>Lineup check</b></h2>
   <div class="fdm" id="fdm" hidden></div>
   <ul class="lineup" id="lineup"></ul>
   <p class="note">Green bar = a player the model would start who is not in your lineup right now. Points are the model's projection under this league's scoring. Players Sleeper lists as Out, IR or Doubtful, players on bye, and players the model has inactive are scored 0 and never recommended. Sleeper has no public way to set a lineup from here, so make the swaps in the Sleeper app.</p>
  </section>
  </div>
  <div data-tab="roster">
  <section class="panel">
   <h2><b>Your roster</b> <span class="r">highlighted = model starter</span></h2>
   <ul class="roster" id="roster"></ul>
  </section>
  </div>
  <div data-tab="league">
  <section class="panel" id="leaguePanel" hidden>
   <h2 id="prH"><b>The league, by the model</b> <span class="r">every roster's best lineup under this league's scoring · this week's matchups with a win chance</span><button type="button" class="share" id="prShare" title="Share this as an image to the league chat">Share to the chat</button></h2>
   <div class="prwrap" id="prwrap">
    <div class="prcard" id="prcard">
     <div class="prtop"><img src="/favicon.png" alt=""><div><b id="prTitle"></b><small id="prSub"></small></div></div>
     <ol class="pr" id="pr"></ol>
     <div class="mups" id="mups"></div>
     <div class="prfoot">betsweep.co/team/ · model projections, not Sleeper's · start/sit, waivers and trades graded the same way</div>
    </div>
   </div>
   <p class="note">Power rankings = each team's best possible lineup this week by the model (bye and out players score 0). Win chance assumes about 5 points of noise per starter. Drop the image in the league chat and let them argue.</p>
  </section>
  </div>
  <div data-tab="waivers">
  <section class="panel">
   <h2 id="waivH"><b>Waiver wire</b></h2>
   <div class="waiv" id="waiv"></div>
   <p class="note" id="waivNote"></p>
  </section>
  </div>
 </div>
</div>
<script>window.__BS = {json.dumps(DATA, separators=(",", ":"))};</script>
<script>{_FN.JS}</script>
<script>{TEAM_JS}</script>'''

page = (open(os.path.join(HERE, "template.html")).read()
        .replace("<title>BetSweep Matchup Boards</title>", "<title>BetSweep Fantasy</title>")
        .replace("<h1>Week {{WEEK}} · <b>Matchup Boards</b></h1>", "<h1>Week {{WEEK}} · <b>Fantasy</b></h1>")
        .replace("</style>", TEAM_CSS + _FN.CSS + "\n</style>", 1)
        .replace("{{DESC}}", f"Import your Sleeper league and the model grades it: the lineup it would start under your league's scoring, how many points you are leaving on the bench, your matchup odds, and the best free agents available. {n_act} players projected for Week {WEEK}. Built {stamp} CT.")
        .replace("{{NAV}}", '<a href="https://claude.ai/artifact/RTTqiN3sdMHGgojimQ9hZv" class="tool">Matchup Boards →</a> <a href="/team/compare/">Who should I start?</a> <a href="/trade/">Trade calculator</a> <a href="/dfs/">DFS</a>').replace("{{CARDS}}", body)
        .replace("{{LOGO}}", LOGO).replace("{{BANNER}}", BANNER).replace("{{WEEK}}", str(WEEK)).replace("{{STAMP}}", stamp).replace("{{ARCHIVE}}", ""))
page = re.sub(r'<div class="key">.*?</dl>\n</div>\n', '', page, count=1, flags=re.S)
page = page.replace('<div class="grid">', '<div class="grid" style="display:block">', 1)
out = os.path.join(OUT, "team.html"); open(out, "w").write(page)
print(f"wrote {out}: {len(PLAYERS)} players ({n_act} active), week {WEEK}, {len(page)//1024} KB")
# owner 11/1: /team/compare/ "Who should I start?" (build_startsit.py) - same players and projections as this page
try:
    import build_startsit as _BSS
    _BSS.build(PLAYERS, WEEK, IN, OUT, qb0=QB0)
except Exception as _e: print("note: /team/compare/ not built:", _e)
