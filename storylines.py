#!/usr/bin/env python3
"""storylines.py - automatic storylines for an NFL matchup card (12/4; the brief's "Matchup experience" gap: "Automatic storylines").

Up to three one-line storylines per game, picked by weight from facts the build already has - nothing is estimated here:
  - a stand-in quarterback (flags.Engine.backup_qb, the same check as the card's "Turnover risk" flag)
  - who is newly out with a real role (the card's "<team> missing pieces" flag: share of targets / carries)
  - a line that moved since our number (the card's "News since our number" flag)
  - weather that matters (wind 15+ mph, or rain / snow likely) under an open sky - the schedule says outdoors or open
  - a rematch inside the season, and division games
  - streaks from this season's results in the nflverse schedule: straight wins or losses (3+), straight covers or misses against the
    closing spread (4+), straight overs or unders against the closing total (4+)
  - a rest edge of 3+ days (a bye, a short week)
  - where the game sits on the week's board: the highest or lowest total, the biggest spread (FanDuel's main lines)
Each storyline is a plain sentence; the card shows the best three, one per kind, under the kickoff line.

  S = load(in_dir, season, week); lines(S, a, b, qb=[...], flags=[(key, text)], wx=dict|None, fd=(spread_a, total)|None, slate=[(gid, spread, total)])
"""
import csv, os, re, html
E = html.escape
NAMES = {"ARI": "Arizona", "ATL": "Atlanta", "BAL": "Baltimore", "BUF": "Buffalo", "CAR": "Carolina", "CHI": "Chicago", "CIN": "Cincinnati", "CLE": "Cleveland",
         "DAL": "Dallas", "DEN": "Denver", "DET": "Detroit", "GB": "Green Bay", "HOU": "Houston", "IND": "Indianapolis", "JAX": "Jacksonville", "KC": "Kansas City",
         "LA": "the Rams", "LAC": "the Chargers", "LV": "Las Vegas", "MIA": "Miami", "MIN": "Minnesota", "NE": "New England", "NO": "New Orleans", "NYG": "the Giants",
         "NYJ": "the Jets", "PHI": "Philadelphia", "PIT": "Pittsburgh", "SEA": "Seattle", "SF": "San Francisco", "TB": "Tampa Bay", "TEN": "Tennessee", "WAS": "Washington"}
def nm(t): return NAMES.get(t, t)
def Nm(t): s = nm(t); return s[:1].upper() + s[1:]
def pl(t): return nm(t).startswith("the ")            # "the Rams have", "Houston has"
def has(t): return "have" if pl(t) else "has"
def adj(t): s = nm(t); return s[4:] if s.startswith("the ") else s   # "4 straight Chargers games"
def _f(x):
    try: return float(x)
    except Exception: return None

def load(in_dir, season, week):
    rows = list(csv.DictReader(open(os.path.join(in_dir, "games.csv"), newline="")))
    reg = [g for g in rows if g["season"] == str(season) and g["game_type"] == "REG"]
    past = [g for g in reg if int(g["week"]) < int(week) and _f(g["home_score"]) is not None and _f(g["away_score"]) is not None]
    return {"past": sorted(past, key=lambda g: (int(g["week"]), g["gameday"], g["gametime"])), "this": [g for g in reg if g["week"] == str(week)], "week": int(week)}

def _games(S, t): return [g for g in S["past"] if t in (g["away_team"], g["home_team"])]
def _row(g, t):
    """(margin for t, ats sign for t, over/under sign) of a finished game"""
    hs, as_ = _f(g["home_score"]), _f(g["away_score"]); home = g["home_team"] == t
    m = (hs - as_) if home else (as_ - hs)
    sp = _f(g["spread_line"])   # nflverse: the home side's closing margin, positive = home favored
    ats = None if sp is None else ((hs - as_) - sp) * (1 if home else -1)
    tl = _f(g["total_line"]); ou = None if tl is None else (hs + as_) - tl
    return m, ats, ou
def _streak(vals):
    """length and sign of the run at the end of a list of numbers (0 and None end it)"""
    n, sg = 0, 0
    for v in reversed(vals):
        if v is None or v == 0: break
        s = 1 if v > 0 else -1
        if sg and s != sg: break
        sg = s; n += 1
    return n, sg

def lines(S, a, b, qb=(), flags=(), wx=None, fd=None, slate=(), n=3):
    out = []   # (weight, kind, text)
    qb = list(qb)
    if len(qb) == 2:   # stand-ins on both sides: one line
        out.append((110, "qb", "Stand-in quarterbacks on both sides: " + " and ".join(f"{q['qb'] or 'a stand-in'} for {nm(t)} in place of {q['for']}" for t, q in qb) + "."))
    for t, q in qb[:1] if len(qb) == 1 else []:
        out.append((100, "qb", f"{q['qb'] or 'A stand-in'} starts at quarterback for {nm(t)} in place of {q['for']}" + (f" ({q['starts']} start{'s' if q.get('starts') != 1 else ''} this season)." if q.get("starts") is not None else ".")))
    for k, txt in flags:
        m = re.match(r"(\w+) missing pieces$", k or "")
        if m:
            x = re.search(r"Newly out: ([^.]+?)\. ", (txt or "") + " ")
            if x: out.append((80, "out", f"{Nm(m.group(1))} {'are' if pl(m.group(1)) else 'is'} without {x.group(1)}.")); continue
        if k == "News since our number":
            x = re.search(r"line moved ([\d.]+) pts? toward (\w+)", txt or "")
            if x and float(x.group(1)) >= 1.5: out.append((60 + min(20, 4 * float(x.group(1))), "move", f"The line has moved {float(x.group(1)):g} points toward {nm(x.group(2))} since our numbers were set."))
    cur = next((g for g in S["this"] if {g["away_team"], g["home_team"]} == {a, b}), None)
    # weather only under an open sky: the schedule says outdoors or open (a retractable roof not yet decided - '' - is left out: Atlanta
    # and Arizona close theirs for rain) and the forecast row is not a dome
    open_sky = (cur.get("roof") in ("outdoors", "open")) if cur else str((wx or {}).get("roof") or "").lower() not in ("dome", "closed", "retractable")
    if wx and open_sky and str(wx.get("roof") or "").lower() not in ("dome", "closed"):
        wind, gust, pt, pch = wx.get("wind") or 0, wx.get("gust") or 0, str(wx.get("ptype") or "").lower(), wx.get("pch") or 0
        bits = []
        if pt in ("rain", "snow", "sleet", "mix") and pch >= 60: bits.append(f"{pt} likely")
        if wind >= 15: bits.append(f"wind {wind:.0f} mph" + (f", gusts to {gust:.0f}" if gust and gust >= wind + 5 else ""))
        if bits: out.append((70 if (wind >= 18 or pt == "snow") else 55, "wx", "Weather game: " + " and ".join(bits) + "."))
    meet = [g for g in S["past"] if {g["away_team"], g["home_team"]} == {a, b}]
    if meet:
        g = meet[-1]; m, _, _ = _row(g, a); w_, l_ = (a, b) if m > 0 else (b, a)
        hs, as_ = int(_f(g["home_score"])), int(_f(g["away_score"]))
        out.append((65, "rematch", f"Second meeting this season: {nm(w_)} won the first {max(hs, as_)}-{min(hs, as_)} in Week {g['week']}." if m else f"Second meeting this season: the first, in Week {g['week']}, ended in a tie."))
    elif cur and str(cur.get("div_game")) == "1":
        out.append((20, "div", "A division game, the first of two this season."))
    for t in (a, b):
        R = [_row(g, t) for g in _games(S, t)]
        if not R: continue
        k, sg = _streak([r[0] for r in R])
        if k >= 3: out.append((40 + 3 * k, "wl:" + t, f"{Nm(t)} {has(t)} {'won' if sg > 0 else 'lost'} {k} straight."))
        k, sg = _streak([r[1] for r in R])
        if k >= 4: out.append((35 + 3 * k, "ats:" + t, f"{Nm(t)} {has(t)} {'covered' if sg > 0 else 'failed to cover'} the spread in {k} straight games."))
        k, sg = _streak([r[2] for r in R])
        if k >= 4: out.append((30 + 3 * k, "ou:" + t, f"{k} straight {adj(t)} games have gone {'over' if sg > 0 else 'under'} the total."))
    if cur:
        ra, rh = _f(cur.get("away_rest")), _f(cur.get("home_rest"))
        if ra is not None and rh is not None and abs(ra - rh) >= 3:
            t, o, x, y = (cur["away_team"], cur["home_team"], ra, rh) if ra > rh else (cur["home_team"], cur["away_team"], rh, ra)
            out.append((50, "rest", f"{Nm(t)} {'come' if pl(t) else 'comes'} in {'off a bye' if x >= 13 else f'with {x:.0f} days of rest'} - {nm(o)} {has(o)} had {y:.0f}."))
    if fd and slate and len(slate) >= 6:
        tots = sorted(s[2] for s in slate if s[2]); sps = sorted(abs(s[1]) for s in slate if s[1] is not None)
        if fd[1] and tots and fd[1] == tots[0]: out.append((28, "slate", f"The week's lowest total ({fd[1]:g})."))
        elif fd[1] and tots and fd[1] == tots[-1]: out.append((28, "slate", f"The week's highest total ({fd[1]:g})."))
        if fd[0] is not None and sps and abs(fd[0]) == sps[-1] and abs(fd[0]) >= 6: out.append((26, "slate2", f"The week's biggest spread ({abs(fd[0]):g} points)."))
    seen, pick = set(), []
    for w, k, t in sorted(out, key=lambda x: -x[0]):   # one storyline of a kind (a streak kind once per team)
        if k in seen: continue
        seen.add(k); pick.append(t)
        if len(pick) >= n: break
    return pick

def html_block(items):
    if not items: return ""
    return '<div class="story"><b>Storylines</b><ul>' + "".join(f"<li>{E(t)}</li>" for t in items) + "</ul></div>"
