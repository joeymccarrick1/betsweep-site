#!/usr/bin/env python3
"""projtrail.py - how this week's numbers moved, build by build (12/4; brief #12 "Research tools" gap: "Projection-movement timeline").

At every build the Parlay Builder's data has, for each player and market, FanDuel's rungs and the model's projection. This file keeps,
per player|market, the MAIN line (the rung FanDuel prices nearest -115), its price and the projection, one point per build that
changed any of them, from the week's first build to kickoff:

  data/projtrail-w<W>.json   {"week": W, "k": {"Player|Market": [[minutes since 1970, line, FanDuel odds, projection], ...]}}

The published copy (the site clone, BS_SITE) is read first and the new point appended, so the trail survives every rebuild; a game that
has kicked off gets no new points. At most 30 points a key (the first is kept). build_players.py prints "since Tue 9 AM: main line
87.5+ -> 91.5+, projection 88.2 -> 91.0" on the market's row of the player's props when the first and last points differ.

  T = update(out_dir, week, legs, games)     # builder_data.json's legs and games; writes out/data/projtrail-w<W>.json
  moved(T, "Bijan Robinson|Rushing Yards")   # (first point, last point) or None
"""
import json, os, time, datetime
MK = ("Passing Yards", "Passing TDs", "Rushing Yards", "Rush + Rec Yards", "Receiving Yards", "Receptions")
def fname(week): return f"projtrail-w{int(week)}.json"
def load(out_dir, week, built=False):
    """update() reads the published copy (BS_SITE) first, so the trail survives every rebuild. built=True is for pages drawn AFTER the
    builder ran in this same build (build_players.py): this build's merged copy in out/data comes first. 12/4 22:44 publish: the
    player pages read the published copy, one point behind, and Bijan Robinson's row said 28.8 -> 28.3 under "proj 29.1"."""
    site = [os.path.join(os.environ["BS_SITE"], "data", fname(week))] if os.environ.get("BS_SITE") else []
    mine = [os.path.join(out_dir, "data", fname(week))]
    paths = (mine + site) if built else (site + mine)
    for p in paths:
        try:
            d = json.load(open(p, encoding="utf-8"))
            if int(d.get("week") or 0) == int(week) and isinstance(d.get("k"), dict): return d
        except Exception: pass
    return {"week": int(week), "k": {}}
def _num(x):
    try: return float(x)
    except Exception: return None
def update(out_dir, week, legs, games, now=None):
    now = now or time.time(); T = load(out_dir, week); K = T["k"]; tmin = int(now // 60)
    ko = {g.get("gid"): (g.get("ko") or 0) for g in games or []}
    by = {}
    for l in legs or []:
        if l.get("gl") or l.get("m") not in MK or _num(l.get("o")) is None: continue
        if ko.get(l.get("g")) and ko[l["g"]] <= now * 1000: continue          # kicked off: the trail stops at its last pre-game point
        by.setdefault(f'{l["pl"]}|{l["m"]}', []).append(l)
    n_new = 0
    for k, ls in by.items():
        b = min(ls, key=lambda l: (abs(_num(l["o"]) + 115), _num(l.get("ln")) or 0))
        pj = _num(b.get("proj")); pt = [tmin, _num(b.get("ln")), int(round(_num(b["o"]))), None if pj is None else round(pj, 1)]
        arr = K.setdefault(k, [])
        if arr and arr[-1][1:] == pt[1:]: continue
        arr.append(pt); n_new += 1
        if len(arr) > 30: del arr[1:len(arr) - 29]
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    json.dump(T, open(os.path.join(out_dir, "data", fname(week)), "w", encoding="utf-8"), separators=(",", ":"))
    return T, n_new
def moved(T, key):
    a = (T or {}).get("k", {}).get(key) or []
    if len(a) < 2 or a[0][1:] == a[-1][1:]: return None
    return a[0], a[-1]
def when(tmin):
    try:
        d = datetime.datetime.fromtimestamp(tmin * 60, __import__("zoneinfo").ZoneInfo("America/Chicago"))
        return d.strftime("%a %-I %p").replace(" 12 PM", " noon")
    except Exception: return ""
def line_txt(v):
    if v is None: return "—"
    return f"{int(v)}+" if float(v).is_integer() else f"{v:g}+"
def am(o): return f"+{o}" if o > 0 else str(o)
def note(T, key):
    """the plain line for a player's market, or '' (nothing moved, or only one build so far)"""
    m = moved(T, key)
    if not m: return ""
    a, b = m; bits = []
    if a[1] != b[1]: bits.append(f"main line {line_txt(a[1])} → {line_txt(b[1])}")
    elif a[2] != b[2]: bits.append(f"FanDuel {am(a[2])} → {am(b[2])} at {line_txt(b[1])}")
    if a[3] is not None and b[3] is not None and abs(a[3] - b[3]) >= 0.1: bits.append(f"projection {a[3]:g} → {b[3]:g}")
    return (f"since {when(a[0])}: " + ", ".join(bits)) if bits else ""
