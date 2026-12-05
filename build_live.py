#!/usr/bin/env python3
"""build_live.py - the Live page: during games, every model-liked leg that has not happened yet, with the live box score and the
model's chance from here.

Inputs: out/builder_data.json (written by build_builder.py: every priced leg + games), out/best_parlays.json (build_boards.py),
template assets. Output: out/live.html. The page itself polls ESPN's public scoreboard and game summaries (box scores) in the
browser every 30 seconds while a game is in progress. Finished games come with the build (finals.py: score, stat lines, who did not
play), so a final needs no ESPN call; the one thing fetched at build time is a newer nflverse copy when a finished game is missing from it.

Live chance from here (client side, per leg):
  yards / receptions  X_final = current + remaining, remaining ~ N(mu*f, sigma*sqrt(f)), f = fraction of regulation left; mu is the
                      pregame projection, sigma backed out of the pregame chance at that line (so it matches the site's pregame number)
  longest reception   P(a longer catch is still coming) = 1 - (1 - p_pregame)^f once the current long is below the line
  anytime TD          lambda = -ln(1 - p_pregame); P = 1 - exp(-lambda*f) until he scores
  first TD            settled by the first touchdown of the game (ESPN scoring plays); pregame chance until then
  game lines          remaining margin ~ N(mu_m*f, 12.6*sqrt(f)), remaining total ~ N(mu_t*f, 12.9*sqrt(f)), mu backed out of the
                      chances the site showed pregame, so they agree at kickoff
These are the same shapes the pregame model uses, pushed forward in time; they do not know about injuries during the game, garbage
time or pace, so treat them as a guide to what is still open, then price it against FanDuel's live number yourself.
"""
import json, os, re, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out")
exec(open(os.path.join(HERE, "brand.py")).read())
import live as LIVE
import wxfx as WXFX   # 11/28: rain, snow or wind across a Live header when the kickoff forecast plainly says so
D = json.load(open(os.path.join(OUT, "builder_data.json")))
WEEK = D["week"]
try: BP = {b["gid"]: b for b in json.load(open(os.path.join(OUT, "best_parlays.json")))}
except Exception: BP = {}
# legs the page tracks: one per player-market (the best edge, clean preferred), every anytime TD and first TD, the six main game lines; no alternates
keep = []; seen = {}
for l in sorted(D["legs"], key=lambda l: -(l["e"] + (0.5 if not l["w"] else 0))):
    if l.get("alt"): continue
    if l.get("gl"): keep.append(l); continue
    k = (l["pl"], l["m"])
    if k in seen: continue
    seen[k] = 1; keep.append(l)
bp_keys = {(p, m, int(ln) if m not in ("Spread", "Total") else ln) for b in BP.values() for (p, m, ln, o, pr, e) in b["legs"]}
for l in keep: l["bp"] = (l["pl"], l["m"], int(l["ln"]) if l["m"] not in ("Spread", "Total") else l["ln"]) in bp_keys
FIELDS = ("i", "pl", "pos", "tm", "opp", "g", "m", "ms", "ln", "o", "p", "bk", "e", "w", "proj", "c", "gl", "src", "bp", "alt", "u", "nm")   # 12/5: "nm" = a price-only leg (no model read)   # 11/6: "u" was missing, so the Live page graded unders as overs
def _slim(l):
    o = {k: l[k] for k in FIELDS if k in l}
    if l.get("fd") and l["fd"].get("m"): o["fd"] = {"m": l["fd"]["m"], "s": l["fd"]["s"]}   # FanDuel market/selection ids: "Open in FanDuel" on a slip
    return o
slim = [_slim(l) for l in keep]
keep_ids = {l["i"] for l in keep}
extra = [_slim(l) for l in D["legs"] if l["i"] not in keep_ids]
# 12/5: the price-only legs (builder_data "nm", nmlegs.py) are tracked like any other leg once a slip holds one - never in the kept list
extra += [_slim(l) for l in D.get("nm") or []]
for _x in extra:   # 11/5 speed: extra legs are only tracked on slips / matched on import - no long notes, projections or sources
    for _k in ("proj", "c", "src"): _x.pop(_k, None)   # keep "ms" - the leg label uses it
    if _x.get("w"): _x["w"] = str(_x["w"])[:70]   # everything else, so a slip leg of any kind can be tracked
games = [{k: g[k] for k in ("gid", "a", "b", "pa", "pb", "tot", "probs", "most", "na", "nb", "ca", "cb", "kick", "ko", "fin", "sort", "fa", "fb", "ia", "ib") if k in g} for g in D["games"]]
# owner 11/5: "show me home teams on the left and away teams on the right" + "put weather, stadium, all that info on live page".
# The builder orders a game by the scripts tab (not home/away), so flip the display fields here; live scores match by team abbreviation
# and the gamecast reads ESPN's homeAway, so nothing downstream depends on which side a team is on. gid is left alone (legs point at it).
def _rows(n):
    try: j = json.load(open(os.path.join(IN, n)))
    except Exception: return []
    if isinstance(j, dict) and "rows" in j: return [j.get("header", [])] + j["rows"]
    return j.get("values", []) if isinstance(j, dict) else []
SCHED = {}
try:
    import csv as _csv
    for _r in _csv.DictReader(open(os.path.join(IN, "games.csv"))):
        if _r.get("season") == "2026" and str(_r.get("week")) == str(WEEK): SCHED[frozenset([_r["home_team"], _r["away_team"]])] = _r
except Exception: pass
WX = {}
for _r in _rows("weather.json")[1:]:
    if len(_r) >= 15 and str(_r[0]) == str(WEEK): WX[frozenset([_r[2], _r[3]])] = _r
_PAIRS = (("a", "b"), ("pa", "pb"), ("fa", "fb"), ("na", "nb"), ("ca", "cb"), ("ia", "ib"))
def _ni(x):
    try: return int(float(x))
    except Exception: return None
for g in games:
    k = frozenset([g["a"], g["b"]]); s_ = SCHED.get(k); w_ = WX.get(k)
    home = s_["home_team"] if s_ else None
    if not home and w_:
        m_ = re.search(r"\((\w+) home\)", w_[4] or ""); home = m_.group(1) if m_ else None
    if home and home == g["b"]:
        for x, y in _PAIRS:
            if x in g or y in g: g[x], g[y] = g.get(y), g.get(x)
        if isinstance(g.get("probs"), list) and len(g["probs"]) == 4: g["probs"] = [g["probs"][3], g["probs"][1], g["probs"][2], g["probs"][0]]   # [A by 10+, close-low, shootout, B by 10+]
    info = {"home": home}
    if s_:
        info.update({"st": s_.get("stadium") or "", "neu": s_.get("location") == "Neutral", "roof": s_.get("roof") or "", "surf": s_.get("surface") or "",
                     "div": s_.get("div_game") == "1", "ref": s_.get("referee") or "",
                     "rest": [_ni(s_.get("home_rest")), _ni(s_.get("away_rest"))], "coach": [s_.get("home_coach") or "", s_.get("away_coach") or ""]})
    if w_:
        info["wx"] = {"roof": w_[5], "t": w_[8], "w": w_[9], "gu": w_[10], "pt": w_[11], "pc": w_[12], "risk": w_[14], "upd": w_[7]}
        _wk = WXFX.kind(dict(info["wx"], field=(w_[13] if len(w_) > 13 else "")), g.get("ko"))
        if _wk: info["wxk"] = _wk
        if not info.get("st"): info["st"] = re.sub(r"\s*\(.*$", "", w_[4] or "")
    g["info"] = info
# owner 11/1: FanDuel stops pricing a leg at kickoff, so a rebuild during the games drops it from the builder data and a saved slip (or a promo)
# with that leg could no longer be tracked here. Add the latest pre-kickoff frozen copy of every leg this week ('V2 - FanDuel Leg Snapshots',
# in/legsnaps.json) that the builder no longer carries, so every slip leg keeps its live line, status and model chance.
try:
    _MS = {l["m"]: l["ms"] for l in D["legs"] if l.get("ms")}   # 11/15: snapshot legs had no short market name and blanked the Live page once a slip held one
    _have = {(l["pl"], l["m"], round(float(l.get("ln") or 1))) for l in D["legs"]}; _gids = {g["gid"] for g in D["games"]}; _add = 0
    _v = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "in", "legsnaps.json")))["values"]; _h = {c: i for i, c in enumerate(_v[0])}
    for _r in _v[1:]:
        _r = list(_r) + [""] * (len(_v[0]) - len(_r))
        if str(_r[_h["Latest Snapshot"]]).upper() != "TRUE" or str(_r[_h["Week"]]).split(".")[0] != str(WEEK): continue
        try: _ln = float(_r[_h["Line (X+)"]]); _o = int(float(str(_r[_h["FanDuel odds"]]).replace("+", "")))
        except Exception: continue
        try: _p = float(_r[_h["Model % (hist-adj)"]]); _nm = 0
        except Exception: _p = None; _nm = 1   # 12/5: a price-only leg (no model read): FanDuel's price stands in, as on the builder
        _pl, _m, _tm, _op = _r[_h["Player"]], _r[_h["Market"]], _r[_h["Team"]], _r[_h["Opp"]]
        _g = "-".join(sorted([_tm, _op]))
        if _g not in _gids or (_pl, _m, round(_ln)) in _have: continue
        _have.add((_pl, _m, round(_ln)))
        try: _bk = float(_r[_h["Book implied %"]])
        except Exception: _bk = None
        if _nm:
            if _bk is None or "defense" in str(_pl).lower(): continue
            _p = _bk
        extra.append(dict({"pl": _pl, "m": _m, "ms": _MS.get(_m, _m), "ln": _ln, "o": _o, "p": _p, "bk": _bk, "tm": _tm, "opp": _op, "g": _g, "snap": 1}, **({"nm": 1, "e": 0.0} if _nm else {}))); _add += 1
    print(f"live page: {_add} legs restored from the pre-kickoff snapshots (no longer priced by FanDuel)")
except Exception as _e:
    print("note: no leg snapshots for the live page:", _e)
# owner 11/5 ("better way of knowing when to fade"): the game preview's tested situational spots (beat -110 in both 2006-15 and 2016-25)
try:
    _DS = json.load(open(os.path.join(OUT, "dossier.json"))).get("games", {})
    for _g in games:
        _sp = [s["t"].split(";")[0] for s in (_DS.get(_g["gid"]) or {}).get("spots", []) if s.get("k") == "lean"]
        if _sp: _g["sp"] = _sp
except Exception as _e: print("note: situational spots unavailable on the live page:", _e)
# owner 11/6 "bad beat or bad bet?": each tracked player's usual volume this season (games before this week) - targets, carries, pass
# attempts per game - so a settled leg can say whether he got the work and missed (bad beat) or the role shrank (bad read).
VOL = {}
try:
    import csv as _csv
    _need = {l["pl"] for l in slim} | {l["pl"] for l in extra}
    _acc = {}
    for _r in _csv.DictReader(open(os.path.join(IN, "stats_player_week_2026.csv"))):
        if _r.get("season_type") != "REG" or _r.get("player_display_name") not in _need: continue
        try: _w = int(float(_r["week"]))
        except Exception: continue
        if _w >= WEEK: continue
        a = _acc.setdefault(_r["player_display_name"], [0, 0.0, 0.0, 0.0])
        a[0] += 1; a[1] += float(_r.get("targets") or 0); a[2] += float(_r.get("carries") or 0); a[3] += float(_r.get("attempts") or 0)
    VOL = {n: [round(a[1] / a[0], 1), round(a[2] / a[0], 1), round(a[3] / a[0], 1)] for n, a in _acc.items() if a[0] >= 2}
except Exception as _e: print("note: usual volume unavailable on the live page:", _e)
SKILL = set()   # owner 11/5 "what changed": every projected QB / RB / WR / TE / K, so injuries to players with no props left still show
for _f in ("proj_qb.json", "proj_rb.json", "proj_wr.json", "proj_te.json", "proj_k.json"):
    try:
        for _r in json.load(open(os.path.join(IN, _f)))["values"][1:]:
            if _r and _r[0]: SKILL.add(str(_r[0]))
    except Exception: pass
# 11/17: what the build already knows about this week's finished games (scores, each leg player's stat line, who did not play), so the page
# can grade a final without ESPN and never settles a leg it has no numbers for. finals.py has the story of the bug this closes.
FB = {}
try:
    import finals as _FIN
    _FIN.refresh(IN, 2026, WEEK)
    FB = _FIN.build(IN, WEEK, games, slim + extra)
except Exception as _e: print("note: no finals for the live page (it will ask ESPN instead):", _e)
# the first kickoff of next week, for the "this week is finished" state
NEXT = None
try:
    import csv as _csv
    _nx = [_r for _r in _csv.DictReader(open(os.path.join(IN, "games.csv"))) if _r.get("season") == "2026" and _r.get("game_type") == "REG" and str(_r.get("week")) == str(WEEK + 1) and _r.get("gametime")]
    if _nx:
        _r = min(_nx, key=lambda r: (r["gameday"], r["gametime"])); _hh, _mm = _r["gametime"].split(":"); _ct = (int(_hh) - 1) % 24   # the schedule is in Eastern time; the site shows Central
        NEXT = {"kick": f"{datetime.date.fromisoformat(_r['gameday']).strftime('%a')} {_ct - 12 if _ct > 12 else (12 if _ct == 0 else _ct)}:{_mm} {'PM' if _ct >= 12 else 'AM'}", "a": _r["away_team"], "h": _r["home_team"], "week": WEEK + 1}
except Exception as _e: print("note: next week's first kickoff unavailable on the live page:", _e)
LD = {"week": WEEK, "games": games, "legs": slim, "built": D["built"], "sk": sorted(SKILL), "vol": VOL, "fb": FB, "next": NEXT, "nick": {v: k for k, v in NAMES.items()}, "xn": len(extra)}
# 12/3 (owner: "As long as the live page still functions the same then go for it"): the 2,000+ untracked legs (extra: read only to find the
# legs of saved slips, imports, the week log and a game's drill-down) were 55% of the page's data file, and the first draw waited for all of
# it (largest paint 2.7 s in the lab; 2.2 s without them). They now come in a second file the page fetches as it starts (window.__LVM
# names it; window.__LV2 = {week, built, extra}). A visitor with slips or pinned legs this week waits for both files before the first
# draw, exactly as before; everyone else gets the tracked legs drawn first and the rest merged a moment later.
import hashlib as _hl
MORE_BODY = "window.__LV2 = " + json.dumps({"week": WEEK, "built": D["built"], "extra": extra}, separators=(",", ":")) + ";"
MORE_NAME = "data-" + _hl.sha1(MORE_BODY.encode()).hexdigest()[:12] + ".js"
open(os.path.join(OUT, "live_more.js"), "w").write(MORE_BODY); open(os.path.join(OUT, "live_more.name"), "w").write(MORE_NAME)
# 11/4 (owner: grade the live page's "from here" numbers): the tracked legs with their pregame chance go to out/live_legs.json; build_site publishes it
# as /b/live-legs.json and the feeds workflow pins the first in-game copy of each week on the `feeds` branch, so live_grade.py can replay every
# snapshot against the pregame numbers the page actually showed.
json.dump({"week": WEEK, "built": D["built"], "games": [{"gid": g["gid"], "a": g["a"], "b": g["b"], "ko": g.get("ko")} for g in games],
           "legs": [{k: l[k] for k in ("pl", "tm", "opp", "g", "m", "ln", "o", "p", "bk", "e", "proj") if k in l} for l in slim if not l.get("gl") and not l.get("alt")]},
          open(os.path.join(OUT, "live_legs.json"), "w"), separators=(",", ":"))
print(f"live page: {len(slim)} tracked legs across {len(games)} games")

CSS = r"""
/* owner 11/10 sweat rooms */
.swb{font:inherit;font-size:12px;line-height:1;margin-left:6px;padding:3px 6px;border-radius:999px;border:1px solid var(--line,#d8d1c2);background:transparent;cursor:pointer;vertical-align:middle}
#swov{position:fixed;inset:0;background:rgba(10,14,24,.55);z-index:9000;display:none;align-items:flex-end;justify-content:center}
#swov .swin{background:var(--paper,#fbf8f1);color:var(--ink,#1b1a17);width:min(560px,100%);border-radius:16px 16px 0 0;padding:16px 18px 22px;max-height:70vh;overflow:auto;box-shadow:0 -8px 30px rgba(0,0,0,.25)}
#swov .swh{display:flex;align-items:baseline;gap:8px} #swov .swh small{color:var(--mute,#6b655c)} #swov .swx{margin-left:auto;font:inherit;font-size:18px;background:none;border:0;cursor:pointer}
#swov .swn{margin:10px 0;font-size:14px} #swov .swon,#swov .swsign{font:inherit;font-weight:700;font-size:14px;padding:10px 16px;border-radius:10px;border:1.5px solid #d7332a;background:transparent;color:#d7332a;cursor:pointer} #swov .swon.on{background:#d7332a;color:#fff}
#swov .swe{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 10px} #swov .swr{font-size:24px;padding:6px 10px;border-radius:12px;border:1px solid var(--line,#d8d1c2);background:#fff;cursor:pointer;position:relative} #swov .swr:disabled{opacity:.45}
#swov .swr small{font-size:11px;font-weight:700;margin-left:3px;vertical-align:super} #swov .swf{font-size:22px;line-height:1.5;word-break:break-all;min-height:30px} #swov .swf small{font-size:13px;color:var(--mute,#6b655c)}

.hub{padding:0;overflow:hidden} .hubt{display:flex;gap:8px;overflow-x:auto;padding:10px;scroll-snap-type:x proximity;-webkit-overflow-scrolling:touch;scrollbar-width:none} .hubt::-webkit-scrollbar{display:none}
.hubb{flex:0 0 auto;scroll-snap-align:start;display:flex;flex-direction:column;align-items:flex-start;gap:2px;min-width:118px;padding:8px 14px;border:1px solid var(--line);border-radius:10px;background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer} .hubb b{font-size:15px;white-space:nowrap} .hubb small{font-size:11px;color:var(--mute);white-space:nowrap} .hubb.on{border-color:var(--red);box-shadow:inset 0 -3px 0 var(--red)} .hubb.on b{color:var(--red)} .hubb.new small{color:var(--red);font-weight:700}
.hubp>section{margin:0;border:0;border-radius:0;border-top:1px solid var(--line);box-shadow:none} .hubp>section>.ghd2{display:none}
.lv{max-width:1100px;margin:0 auto}
.lvbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 14px;margin-bottom:12px;background:var(--card);border:1px solid var(--line);border-radius:10px;font-size:12.5px;color:var(--mute)}
.lvbar b{color:var(--ink)} .lvbar .seg{margin-left:auto}
.lvbar .seg button.on{background:var(--red);color:#fff}
.lvbar .upd{font-variant-numeric:tabular-nums}
.lg2{background:var(--card);border:1px solid var(--line);border-radius:10px;margin-bottom:14px;overflow:hidden}
.lg2.live{border-color:var(--red)} .lg2.pre{opacity:.85}
.lg2 .ghd2{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);grid-template-areas:"a m b" "p p p" "s s s";align-items:center;gap:6px 10px;padding:12px 14px;background:var(--chalk);border:0;border-bottom:1px solid var(--line);width:100%;text-align:left;font:inherit;color:inherit;cursor:pointer}
.lg2 .ghd2 > .t:first-child{grid-area:a} .lg2 .ghd2 > .mid{grid-area:m} .lg2 .ghd2 > .t.r{grid-area:b}
.lg2 .ghd2 .tog{grid-area:s;display:flex;align-items:center;justify-content:space-between;margin-top:4px;padding-top:6px;border-top:1px dashed var(--line);font-size:12px;color:var(--mute)}
.lg2 .ghd2 .tog .bsfavt{font-family:var(--display);font-weight:800;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--red);border:1.5px solid var(--red);border-radius:99px;padding:1px 8px;margin-right:8px;white-space:nowrap}
.lg2 .ghd2 .tog .car{font-style:normal;font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--red);border:1.5px solid var(--red);border-radius:99px;padding:3px 10px}
.lg2 .ghd2 .tog .car::before{content:"Show "} .lg2.open > .ghd2 .tog .car::before{content:"Hide "}
.logcard .ghd2 .t{color:var(--red)} .logbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--mute)} .logcard td.st{font-size:14px;font-weight:700} .logcard tr.hit td.st{color:var(--good)} .logcard tr.dead td.st{color:var(--bad)}
.lg2:not(.open) .ghd2{border-bottom:0} .lg2:not(.open) .ghd2 .mdl{display:none} @media (hover:hover) and (pointer:fine){ .lg2 .ghd2:hover .tog .car{background:var(--red);color:#fff} } .lg2.open > .ghd2 .tog .car{background:var(--red);color:#fff}
.lg2 .ghd2:focus{outline:none} .lg2 .ghd2:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.lg2 .ghd2 .t{display:flex;align-items:center;gap:8px;font-family:var(--display);font-weight:800;font-size:22px} .lg2 .ghd2 .t.r{justify-content:flex-end} .lg2 .ghd2 .t small{font-family:var(--body);font-weight:500;font-size:12px;color:var(--mute)}
.lg2 .ghd2 .mid{text-align:center;font-family:var(--display)} .lg2 .ghd2 .mid b{display:block;font-size:30px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1} .lg2 .ghd2 .mid b i{font-style:normal;color:var(--red);margin:0 8px}
.lg2 .ghd2 .mid small{display:block;font-family:var(--body);font-size:11.5px;color:var(--mute);margin-top:3px} .lg2 .ghd2 .mid .lvtag{color:var(--red);font-weight:800;letter-spacing:.1em;text-transform:uppercase;font-size:11px}
.lg2 .sit{padding:6px 14px;font-size:12px;color:var(--mute);border-bottom:1px solid var(--line);background:var(--card)} .lg2 .sit b{color:var(--ink)}
.lg2 h4{margin:0;padding:8px 14px 4px;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mute)}
.lg2 h4.hot{color:var(--red)}
table.lvt{width:100%;border-collapse:collapse;font-size:13px} table.lvt td{padding:7px 14px;border-top:1px solid var(--line);vertical-align:middle}
table.lvt td.who b{display:block;font-weight:600} table.lvt td.who small{color:var(--mute);font-size:11.5px}
table.lvt td.now{white-space:nowrap;font-variant-numeric:tabular-nums} table.lvt td.now b{font-size:15px} table.lvt td.now small{display:block;color:var(--mute);font-size:11px}
table.lvt td.pr{text-align:right;white-space:nowrap} table.lvt td.pr b{font-family:var(--display);font-size:20px;font-weight:800} table.lvt td.pr small{display:block;color:var(--mute);font-size:11px}
table.lvt td.pr b.up{color:var(--good)} table.lvt td.pr b.dn{color:var(--bad)}
table.lvt tr.hit td{background:color-mix(in srgb,var(--good) 10%,var(--card))} table.lvt tr.dead td{opacity:.5}
table.lvt .chip{display:inline-block;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.1em;text-transform:uppercase;padding:2px 7px;border-radius:99px;border:1px solid var(--line);color:var(--mute);margin-left:6px;vertical-align:1px}
table.lvt .chip.hit{background:var(--good);border-color:var(--good);color:#fff} table.lvt .chip.bp{border-color:var(--red);color:var(--red)} table.lvt .chip.warn{border-color:var(--warn);color:var(--warn)}
.bar{position:relative;height:5px;border-radius:3px;background:var(--line);margin-top:4px;min-width:90px} .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;background:var(--red)} .bar.ok i{background:var(--good)}
.lvnote{font-size:12px;color:var(--mute);padding:8px 14px 12px;line-height:1.5}
/* game drill-down: box score + play by play (11/4) */
.drillbar{display:flex;align-items:center;gap:10px;padding:8px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--mute)}
.drill{font:inherit;font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--red);background:transparent;border:1.5px solid var(--red);border-radius:99px;padding:5px 12px;cursor:pointer} .drill:hover{background:var(--red);color:#fff}
#lvdrill{position:fixed;inset:0;z-index:60;background:rgba(10,16,28,.55);overflow:auto;-webkit-overflow-scrolling:touch;padding:12px} body.drillopen{overflow:hidden}
#lvdrill .dwrap{max-width:760px;margin:0 auto;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;min-height:50vh}
#lvdrill .dhd{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;background:var(--chalk);border-bottom:1px solid var(--line)} #lvdrill .dt{font-family:var(--display);font-weight:800;font-size:20px;display:flex;align-items:center;gap:6px;flex-wrap:wrap} #lvdrill .dt b{font-size:26px} #lvdrill .dt small{flex-basis:100%;font-family:var(--body);font-weight:500;font-size:12px;color:var(--mute)}
#lvdrill .dclose{font:inherit;font-size:26px;line-height:1;background:transparent;border:0;color:var(--mute);cursor:pointer;padding:4px 8px}
#lvdrill .dtabs{display:flex;gap:6px;padding:10px 14px;border-bottom:1px solid var(--line)} #lvdrill .dtab{font:inherit;font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.08em;text-transform:uppercase;padding:6px 12px;border-radius:99px;border:1.5px solid var(--line);background:transparent;color:var(--mute);cursor:pointer} #lvdrill .dtab.on{border-color:var(--red);background:var(--red);color:#fff}
#lvdrill .dbody{padding:10px 14px 18px} #lvdrill h4{font-family:var(--display);font-size:14px;letter-spacing:.08em;text-transform:uppercase;margin:12px 0 6px;color:var(--mute)}
.bxw{overflow-x:auto;-webkit-overflow-scrolling:touch;margin-bottom:10px} table.bx{width:100%;border-collapse:collapse;font-size:12.5px} table.bx th{font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);text-align:right;padding:4px 6px;border-bottom:1px solid var(--line)} table.bx th:first-child{text-align:left} table.bx td{padding:5px 6px;text-align:right;font-variant-numeric:tabular-nums;border-bottom:1px solid color-mix(in srgb,var(--line) 60%,transparent)} table.bx td.nm{text-align:left;font-weight:600;white-space:nowrap}
table.bx tr.mine td{background:color-mix(in srgb,var(--red) 8%,var(--card))} .lms{display:flex;flex-wrap:wrap;gap:4px;margin-top:3px} .lm{display:inline-block;font-size:10.5px;font-weight:600;padding:1px 7px;border-radius:99px;border:1px solid var(--line);color:var(--mute);white-space:nowrap} .lm.hit{border-color:var(--good);color:var(--good)} .lm.dead{border-color:var(--bad);color:var(--bad);text-decoration:line-through} .lm.open{border-color:var(--red);color:var(--red)}
table.bx.sc td{text-align:left} table.bx.sc td.q,table.bx.sc td.tm{white-space:nowrap;font-weight:700} table.bx.sc td small{display:block;font-weight:500;color:var(--mute);font-size:11px} table.bx.sc td.scr{text-align:right;font-family:var(--display);font-weight:800;white-space:nowrap}
.drv{border:1px solid var(--line);border-radius:10px;margin-bottom:10px;overflow:hidden} .drv.score{border-color:var(--good)} .drv .dh{padding:7px 10px;background:var(--chalk);font-size:12px;color:var(--mute)} .drv .dh b{color:var(--ink)} .drv .dh i{font-style:normal;font-weight:700;color:var(--red);margin-left:6px}
.drv .pl{display:grid;grid-template-columns:70px minmax(0,1fr) auto;gap:8px;padding:6px 10px;font-size:12.5px;border-top:1px solid color-mix(in srgb,var(--line) 60%,transparent)} .drv .pl .dd{color:var(--mute);font-size:11px;white-space:nowrap} .drv .pl .tx{text-align:left} .drv .dh{text-align:left} .drv .pl .ck{color:var(--mute);font-size:11px;white-space:nowrap}
.drv .pl.td{background:color-mix(in srgb,var(--good) 14%,var(--card))} .drv .pl.td b.sc{color:var(--good);font-family:var(--display);letter-spacing:.06em;text-transform:uppercase;font-size:11px} .drv .pl.mine .tx{font-weight:700} .drv .pl.mine{box-shadow:inset 3px 0 0 var(--red)}
/* owner 11/1 cleanup: one toolbar, help folded away, finished games grouped, quieter rows */
.lvtools{gap:6px} .lvtools .upd{flex-basis:100%;font-size:11.5px} .lvtools #lvrefresh{font-size:15px;line-height:1;padding:5px 10px}
.lvhelp{margin:-4px 0 12px;font-size:12.5px;color:var(--mute)} .lvhelp summary{cursor:pointer;font-weight:600;padding:2px 2px 6px;list-style:none} .lvhelp summary::-webkit-details-marker{display:none} .lvhelp summary::before{content:'ⓘ  '}
.lvhelp[open]{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px} .lvhelp p{margin:6px 0;line-height:1.5}
.fingrp .ghd2.fin{grid-template-columns:1fr;grid-template-areas:"a" "s"} .fingrp .ghd2.fin .t{font-size:18px} .finin .lg2{margin:8px 10px;border-radius:8px}
.lvt td.who small{white-space:normal}
.mixgrp .mxh{padding:12px 14px 4px;font-family:var(--display);font-weight:700;font-size:18px;letter-spacing:.02em} .mixgrp .mxh small{font:500 12.5px/1.3 inherit;font-family:inherit;color:var(--mute);margin-left:8px;letter-spacing:0}
.mixgrp .mxs{margin:8px 12px;padding:10px 12px;border:1px solid var(--line);border-left:4px solid var(--line);border-radius:12px} .mixgrp .mxs.dead{border-left-color:var(--bad)}
.mixgrp .mxt{display:flex;justify-content:space-between;gap:8px;align-items:baseline} .mixgrp .mxt b{font-family:var(--display);font-size:17px} .mixgrp .mxt span{font-family:var(--display);font-weight:700;font-size:12.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.mixgrp table.mxl{width:100%;border-collapse:collapse;margin-top:4px} .mixgrp table.mxl td{padding:4px 0;vertical-align:baseline;font-size:14px} .mixgrp table.mxl td.st{width:26px;text-align:center;font-weight:700;color:var(--mute)}
.mixgrp table.mxl tr.hit td.st{color:var(--good)} .mixgrp table.mxl tr.dead td.st{color:var(--bad)} .mixgrp table.mxl small{display:block;color:var(--mute);font-size:12px} .mixgrp .mxn{margin:6px 14px 12px;font-size:12.5px;color:var(--mute)}
.ovl{margin:8px 12px 10px;padding:9px 12px;border-left:3px solid var(--warn);background:color-mix(in srgb,var(--warn) 10%,transparent);border-radius:6px;font-size:12.5px;line-height:1.4} .ovl b{color:var(--warn)}
.lg2.slipcard{transition:box-shadow .3s;scroll-margin-top:96px} .lg2.slipcard.hl{box-shadow:0 0 0 3px var(--red)}
table.lvt td.st,table.lvt td.who{display:table-cell;background:none;border-radius:0;gap:0;line-height:1.3;font-size:13px;white-space:normal;flex:none;padding:7px 14px;text-align:left} table.lvt td.st{width:28px;padding-right:0;vertical-align:top;text-align:center;padding-top:6px} .star{margin-top:-1px} .star{font:inherit;font-size:17px;line-height:1;background:none;border:0;color:var(--mute);cursor:pointer;padding:2px 4px} tr.starred .star{color:var(--warn)}
table.lvt .chip.slip{background:var(--ink);border-color:var(--ink);color:var(--bg)}
/* owner 11/29: red zone - a strip at the top of the page and a banner over the game's card */
.lvrz{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:0 0 12px;padding:8px 12px;border-radius:12px;background:var(--red);color:#fff;font-size:13.5px}
.lvrz > b{font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.08em;text-transform:uppercase;margin-right:2px}
.lvrz > a{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:0 10px;border-radius:999px;background:rgba(255,255,255,.16);color:#fff;text-decoration:none;font-weight:700}
.lvrz > a small{font-weight:500;opacity:.9;font-size:12px}
.lg2.inrz{border-color:var(--red);box-shadow:0 0 0 1px var(--red)}
.ghd2 .pball{display:inline-block;flex:none;width:20px;height:13px;margin:0 5px;vertical-align:middle;background:no-repeat center/contain url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 26'%3E%3Cellipse cx='20' cy='13' rx='19' ry='12' fill='%238a4a1f' stroke='%23ffffff' stroke-width='1.5'/%3E%3Cpath d='M13 13h14' stroke='%23fff' stroke-width='2' stroke-linecap='round'/%3E%3Cpath d='M16 10v6M19 10v6M22 10v6M25 10v6' stroke='%23fff' stroke-width='1.6' stroke-linecap='round'/%3E%3Cpath d='M5 6c2 4 2 10 0 14M35 6c-2 4-2 10 0 14' stroke='%23fff' stroke-width='1.5' fill='none'/%3E%3C/svg%3E")}
.lvrz > a .badge{width:24px;height:24px;min-width:0;font-size:0;margin:0;flex:none}
/* owner 11/29: a touchdown - a short celebration over the scoring game's card, and a toast at the top of the screen */
.lg2{position:relative}
.lg2 > .tdcel{position:absolute;inset:0;z-index:5;pointer-events:none;overflow:hidden;border-radius:inherit;background:linear-gradient(120deg,color-mix(in srgb,var(--c1) 82%,transparent),color-mix(in srgb,var(--c2) 70%,transparent));animation:tdin .35s ease-out both}
.lg2 > .tdcel.out{animation:tdout .45s ease-in both}
.lg2 > .tdcel .tdw{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:4px;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.45);animation:tdpop .6s cubic-bezier(.2,1.4,.4,1) both}
.lg2 > .tdcel .tdw b{font-family:var(--display);font-weight:800;font-size:clamp(30px,9vw,46px);letter-spacing:.06em;text-transform:uppercase;line-height:1} .lg2 > .tdcel .tdw span{font-family:var(--display);font-weight:700;font-size:16px;letter-spacing:.12em}
.lg2 > .tdcel .tdw .badge{width:44px;height:44px;font-size:0}
.lg2 > .tdcel > i{position:absolute;top:-12px;left:var(--x);width:8px;height:14px;border-radius:2px;background:var(--k);transform:rotate(var(--r));animation:tdfall 2.6s linear var(--d) both}
@keyframes tdin{from{opacity:0}to{opacity:1}} @keyframes tdout{to{opacity:0}} @keyframes tdpop{from{transform:translate(-50%,-50%) scale(.4);opacity:0}to{transform:translate(-50%,-50%) scale(1);opacity:1}}
@keyframes tdfall{to{transform:translateY(420px) rotate(calc(var(--r) + 540deg))}}
#tdtoast{position:fixed;left:50%;top:calc(env(safe-area-inset-top,0px) + 10px);z-index:90;transform:translate(-50%,-140%);transition:transform .35s ease;max-width:calc(100% - 24px)}
#tdtoast.on{transform:translate(-50%,0)}
#tdtoast a{display:flex;align-items:center;gap:10px;padding:8px 16px 8px 8px;border-radius:999px;background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.35);white-space:nowrap}
#tdtoast a .badge{width:30px;height:30px;font-size:0;flex:none} #tdtoast a b{font-family:var(--display);font-weight:800;font-size:17px;letter-spacing:.06em;text-transform:uppercase} #tdtoast a span{font-size:13px;opacity:.92}
@media (prefers-reduced-motion:reduce){ .lg2 > .tdcel,.lg2 > .tdcel .tdw{animation:none} .lg2 > .tdcel > i{display:none} #tdtoast{transition:none} }
.lg2 > .rzban{display:flex;flex-wrap:wrap;align-items:center;gap:2px 10px;padding:7px 12px;background:var(--red);color:#fff;font-size:13px;line-height:1.3}
.lg2 > .rzban b{font-family:var(--display);font-weight:800;font-size:14px;letter-spacing:.06em;text-transform:uppercase}
.lg2 > .rzban small{opacity:.92;font-size:12.5px} .lg2 > .rzban em{margin-left:auto;font-style:normal;font-weight:700;font-size:12px;background:rgba(0,0,0,.18);border-radius:999px;padding:2px 8px}
.lg2 > .rzban .rzf{width:9px;height:9px;border-radius:50%;background:#fff;animation:rzp 1.4s ease-in-out infinite}
@keyframes rzp{0%,100%{opacity:1}50%{opacity:.25}} @media (prefers-reduced-motion:reduce){ .lg2 > .rzban .rzf{animation:none} } table.lvt .chip.rz{background:var(--red);border-color:var(--red);color:#fff}
.pace{display:inline-block;font-size:10.5px;font-weight:600;color:var(--mute);margin-left:6px;vertical-align:1px} .pace.up{color:var(--good)} .pace.dn{color:var(--bad)}
@keyframes lvflash{0%{background:color-mix(in srgb,var(--warn) 35%,var(--card))}100%{background:transparent}} table.lvt tr.flash td{animation:lvflash 2.5s ease-out}
.lg2.slipcard{border-color:var(--ink)} .lg2 .ghd2.static{cursor:default} .lg2 .ghd2.static .t{font-size:18px}
.lvbar .rfr{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:4px;padding:5px 10px;cursor:pointer} .lvbar .rfr:hover{border-color:var(--red)}
.empty{padding:14px;color:var(--mute);font-size:13px}
/* 11/17: "not graded yet" (final, no numbers yet) and "void" (did not play); the finished-week line; the flash on a game a chip jumped to */
table.lvt .chip.wt{border-style:dashed} .sc2 .scp.wait b{font-size:20px;color:var(--mute)} .sc2 .scp.wait small{white-space:normal}
.lvnote{margin:0;padding:8px 14px 2px;font-size:12px;line-height:1.45;color:var(--mute)}
.lvbar a{color:var(--ink);text-decoration:underline;text-underline-offset:2px}
.lvbar.lvdone{display:block;font-size:13.5px;line-height:1.5} .lvbar.lvdone > span:first-child{display:block}
.lvbar.lvdone > .lvgo{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px} .lvbar .lvgo a{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border:1.5px solid var(--red);border-radius:99px;color:var(--red);font-family:var(--display);font-weight:800;font-size:12px;letter-spacing:.06em;text-transform:uppercase;text-decoration:none}
.lvbar .lvgo a:first-child{background:var(--red);color:#fff}
/* 11/17: the tools (import, refresh, "updated") were a card of their own above the games; they are one quiet line now */
.lvbar.lvtools{background:none;border:0;padding:0 2px;margin-bottom:10px;gap:8px;flex-wrap:nowrap;align-items:center;justify-content:flex-start}
.lvbar.lvtools .upd{order:-1;flex:1 1 auto;min-width:0;font-size:11.5px;line-height:1.35}
.lvbar.lvtools .rfr{flex:none;min-height:40px;padding:0 14px;border-radius:99px;background:var(--card)} .lvbar.lvtools #lvrefresh{min-width:40px;padding:0 10px;font-size:16px}
nav.nav a.livenow{border-color:var(--red)} nav.nav a.livenow::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--red);margin-right:6px;flex:none}
.lg2.jumped{box-shadow:0 0 0 2px var(--red)} @media (prefers-reduced-motion:no-preference){ .lg2{transition:box-shadow .5s} }
table.lvt td.st{width:30px} table.lvt td.st .add{display:block;font:inherit;font-size:15px;font-weight:700;line-height:1;background:none;border:1.5px solid var(--line);border-radius:5px;color:var(--mute);cursor:pointer;padding:1px 5px;margin:4px auto 0} table.lvt td.st .add.in{background:var(--ink);border-color:var(--ink);color:var(--bg)}
table.lvt td.st .rm{font:inherit;font-size:14px;line-height:1;background:none;border:0;color:var(--mute);cursor:pointer;padding:4px 6px} table.lvt td.st .rm:hover{color:var(--bad)}
.slipcard .ghd2 .t input{font:inherit;font-family:var(--display);font-weight:800;font-size:18px;border:0;border-bottom:1px dashed var(--line);background:none;color:inherit;width:100%;min-width:0;padding:0} .slipcard .ghd2 .t.r small{text-align:right;white-space:normal}
.slipbar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 14px;border-top:1px solid var(--line);font-size:12px;color:var(--mute)} .slipbar .rfr{font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:4px;padding:5px 10px;cursor:pointer;text-decoration:none} .slipbar .rfr.fd{border-color:var(--red);color:var(--red)} .slipbar .rfr:hover{border-color:var(--red)}
.cob{margin:6px 14px 10px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;font-size:13px;line-height:1.4}
.cob h5{margin:0 0 4px;font-family:var(--display);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)} .cob h5:not(:first-child){margin-top:12px;padding-top:10px;border-top:1px dashed var(--line)}
.cob p{margin:4px 0} .cob p.hint{color:var(--mute);font-size:12px} .cob p.ok b,.cob b.g{color:var(--good)} .cob p.no b,.cob b.r{color:var(--bad)} .cob p.mid b{color:var(--warn)}
.cob label{display:flex;align-items:center;gap:6px;margin-top:6px;font-size:12px;color:var(--mute)} .cob input{font:inherit;font-size:13px;width:92px;border:1px solid var(--line);border-radius:4px;padding:5px 7px;background:var(--card);color:var(--ink)}
.slipbar label{display:inline-flex;align-items:center;gap:4px} .slipbar input{font:inherit;font-size:12px;width:64px;border:1px solid var(--line);border-radius:4px;padding:4px 6px;background:var(--card);color:var(--ink)}
.addmenu{position:absolute;z-index:40;background:var(--card);border:1px solid var(--ink);border-radius:8px;box-shadow:0 8px 24px rgba(0,0,0,.18);padding:6px;min-width:190px;max-width:260px} .addmenu button{display:block;width:100%;text-align:left;font:inherit;font-size:13px;background:none;border:0;border-radius:5px;padding:7px 9px;cursor:pointer;color:var(--ink)} .addmenu button:hover{background:var(--chalk)} .addmenu button.in::before{content:"✓ ";color:var(--good);font-weight:700} .addmenu button.new{color:var(--red);font-weight:700;border-top:1px solid var(--line);border-radius:0;margin-top:4px;padding-top:9px} .addmenu small{display:block;padding:2px 9px 4px;color:var(--mute);font-size:11px}
.imp{background:var(--card);border:1px solid var(--ink);border-radius:10px;padding:12px 14px;margin-bottom:14px;font-size:13px} .imp h3{margin:0 0 6px;font-family:var(--display);font-size:16px} .imp p{margin:0 0 8px;color:var(--mute);font-size:12px;line-height:1.45}
.imp textarea{width:100%;box-sizing:border-box;min-height:110px;font:inherit;font-size:13px;border:1px solid var(--line);border-radius:6px;padding:8px;background:var(--bg);color:var(--ink)} .imp .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px} .imp .row input{font:inherit;font-size:13px;border:1px solid var(--line);border-radius:6px;padding:6px 8px;background:var(--bg);color:var(--ink)} .imp .row input.nm{flex:1;min-width:140px} .imp .row input.od{width:84px}
.imp ul{list-style:none;margin:10px 0 0;padding:0;border-top:1px solid var(--line)} .imp li{display:flex;gap:8px;align-items:flex-start;padding:7px 0;border-bottom:1px solid var(--line)} .imp li i{font-style:normal;font-weight:800;width:18px;flex:none} .imp li.ok i{color:var(--good)} .imp li.near i{color:var(--warn)} .imp li.no i{color:var(--bad)} .imp li small{display:block;color:var(--mute);font-size:11.5px} .imp li s{color:var(--mute)}
.imp .rfr{font:inherit;font-size:12.5px;font-weight:600;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:4px;padding:6px 12px;cursor:pointer} .imp .rfr.go{background:var(--red);border-color:var(--red);color:#fff} .imp .rfr[disabled]{opacity:.5;cursor:default}
@media (max-width:560px){ .lg2.slipcard .ghd2{grid-template-columns:minmax(0,1.4fr) auto minmax(0,1fr)} .lg2.slipcard .ghd2 .t small{display:block} .lg2.slipcard .ghd2 .t.r small{font-size:10.5px} .slipbar{padding:8px 8px} }
@media (max-width:560px){ .lg2 .ghd2{gap:6px 6px;padding:10px 10px} .lg2 .ghd2 .t{font-size:15px;gap:5px} .lg2 .ghd2 .t small{display:none} .lg2 .ghd2 .t .badge{width:30px;height:30px;font-size:9px;border-radius:6px} .lg2 .ghd2 .mid b{font-size:22px} .lg2 .ghd2 .mid small{font-size:10.5px} table.lvt td,table.lvt td.st,table.lvt td.who{padding:8px 6px} table.lvt td.who{padding-left:2px} table.lvt td.who b{font-size:13.5px} table.lvt td.who small{font-size:11px;line-height:1.35} table.lvt td.now{padding-left:4px;padding-right:4px} table.lvt td.now b{font-size:13px} table.lvt td.pr{padding-right:8px} table.lvt td.pr b{font-size:17px} table.lvt td.pr small{font-size:10px;max-width:84px;white-space:normal;line-height:1.2} table.lvt .chip{font-size:9px;padding:1px 5px;margin-left:4px} }
/* ---- 11/5 evening (owner: "buggy and words not lined up", "more collapsible", "scrolling on the box score is a little wrong", "a ticker with a football field ... Gamecast") ---- */
.lvbar .seg{margin-left:0} .lvtools{justify-content:flex-start}
.lvtools .seg{display:inline-flex;gap:6px}
@media (max-width:620px){
  .lvt, .lvt tbody{display:block}
  .lvt tr{display:grid;grid-template-columns:34px minmax(0,1fr) auto;grid-template-areas:"st who pr" "st now pr";column-gap:8px;padding:9px 12px 9px 6px;border-top:1px solid var(--line);align-items:start}
  .lvt td, .lvt td.st, table.lvt td.who, .lvt td.now, .lvt td.pr{display:block;padding:0;border:0 !important;box-shadow:none;background:none}
  .lvt td.st{grid-area:st;width:auto;padding-top:2px} .lvt td.who{grid-area:who;min-width:0} .lvt td.now{grid-area:now;white-space:normal;margin-top:4px}
  .lvt td.now b{font-size:13.5px;font-weight:600} .lvt td.now b:empty{display:none} .lvt td.pr{grid-area:pr;align-self:center;min-width:64px}
  .lvt td.who b{line-height:1.25} .lvt .chip{margin:3px 4px 0 0;vertical-align:baseline}
  .lvt td.who b .chip:first-of-type{margin-left:6px}
}
.lg2 h4.subtog{cursor:pointer;display:flex;align-items:center;justify-content:space-between;user-select:none}
.lg2 h4.subtog i{font-style:normal;font-size:12px}
.upgrp .finin, .fingrp .finin{padding:0 0 4px}
/* the box score sheet: fixed header and tabs, one scroll area, above the bottom tabs, background locked */
#lvdrill{z-index:95;overflow:hidden;padding:max(10px, env(safe-area-inset-top)) 10px max(10px, env(safe-area-inset-bottom))}
#lvdrill .dwrap{display:flex;flex-direction:column;height:100%;max-height:100%;min-height:0}
#lvdrill .dhd, #lvdrill .dtabs, #lvdrill .gcw{flex:none}
#lvdrill .dbody{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:auto}
#lvdrill .bxw{overflow-x:auto;overscroll-behavior-x:contain}
body.drillopen{overflow:hidden;position:fixed;left:0;right:0;width:100%}
/* Gamecast */
.gcw{padding:10px 14px 12px;border-bottom:1px solid var(--line);background:var(--card)}
.gc-top{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:8px}
.gc-dd{font-family:var(--display);font-weight:800;font-size:17px} .gc-dd small{font-family:var(--body);font-weight:500;font-size:12px;color:var(--mute);margin-left:6px}
.gc-wp{font-size:11.5px;color:var(--mute);text-align:right;white-space:nowrap} .gc-wp b{color:var(--ink)}
.gc-field{display:block;width:100%;height:auto;border-radius:8px;overflow:hidden}
.gc-last{margin-top:8px;font-size:13px;line-height:1.4} .gc-last b{font-family:var(--display);font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:11px;color:var(--mute);margin-right:6px}
.gc-tick{display:flex;gap:8px;overflow-x:auto;margin-top:8px;padding-bottom:2px;scrollbar-width:none} .gc-tick::-webkit-scrollbar{display:none}
/* 11/28: every drive as a chip under the field, and the win chance through the game as one line */
.gc-drv{display:flex;gap:6px;overflow-x:auto;margin-top:8px;padding-bottom:2px;scrollbar-width:none} .gc-drv::-webkit-scrollbar{display:none}
.gc-drv .dv{flex:none;display:grid;grid-template-columns:auto auto;grid-template-rows:auto auto;column-gap:6px;align-items:center;padding:5px 9px 5px 7px;border:1px solid var(--line);border-radius:9px;background:var(--chalk);font-size:11.5px;line-height:1.2}
.gc-drv .dv i.hm{grid-row:1 / span 2;height:20px;margin:0;vertical-align:0} .gc-drv .dv em{grid-row:1 / span 2;font-style:normal;font-family:var(--display);font-weight:700;font-size:12px;color:var(--mute)}
.gc-drv .dv b{font-family:var(--display);font-weight:700;font-size:12.5px;letter-spacing:.03em;text-transform:uppercase;white-space:nowrap} .gc-drv .dv small{color:var(--mute);white-space:nowrap;font-size:11px}
.gc-drv .dv.dvs{border-color:var(--good)} .gc-drv .dv.dvs b{color:var(--good)} .gc-drv .dv.dvt{border-color:var(--bad,#e07070)} .gc-drv .dv.dvt b{color:var(--bad,#e07070)} .gc-drv .dv.dvc{border-color:var(--ink);background:var(--card)}
.gc-drv .dv small{text-transform:none;letter-spacing:0;font-family:var(--body);font-weight:400}
.gc-wpl{position:relative;margin-top:8px;height:60px;border:1px solid var(--line);border-radius:9px;background:var(--chalk);overflow:hidden}
.gc-wpl svg{display:block;width:100%;height:100%} .gc-wpl .wln{fill:none;stroke:var(--ink);stroke-width:1.75;stroke-linejoin:round} .gc-wpl .wm{stroke:var(--mute);stroke-width:1;stroke-dasharray:3 4;vector-effect:non-scaling-stroke;opacity:.7} .gc-wpl .wq{stroke:var(--line);stroke-width:1;vector-effect:non-scaling-stroke}
.gc-wpl .wl{position:absolute;left:7px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.08em;color:var(--mute);pointer-events:none} .gc-wpl .wl.t{top:4px} .gc-wpl .wl.b{bottom:4px}
.gc-wpl .wdot{position:absolute;width:8px;height:8px;margin:-4px 0 0 -10px;border-radius:50%;background:var(--ink);box-shadow:0 0 0 2px var(--chalk)}
#lvdrill .gc-drv,#lvdrill .gc-wpl{display:none}
.gc-tick span{flex:none;max-width:250px;font-size:11.5px;line-height:1.35;color:var(--mute);background:var(--chalk);border-radius:8px;padding:6px 8px;white-space:normal}
.gc-tick span.td{color:#fff;background:var(--good)} .gc-tick span.to{color:#fff;background:var(--bad)}
.sc2 .sch{display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:10px;align-items:center;padding:12px 14px 10px}
.sc2 .sliptog{position:static;width:34px;height:34px}
.sc2 .scn{min-width:0} .sc2 .scn input{font:inherit;font-family:var(--display);font-weight:800;font-size:20px;line-height:1.1;border:0;border-bottom:1px dashed transparent;background:none;color:var(--ink);width:100%;padding:0}
.sc2 .scn input:focus{outline:none;border-bottom-color:var(--line)} .sc2 .scn small{display:block;color:var(--mute);font-size:12px;margin-top:3px}
.sc2 .scp{text-align:right} .sc2 .scp b{display:block;font-family:var(--display);font-weight:800;font-size:30px;line-height:1} .sc2 .scp small{display:block;color:var(--mute);font-size:11px;margin-top:2px;white-space:nowrap}
.sc2 .winrow{padding:0 12px 10px} .sc2 .winrow .winshare{border-color:var(--good);color:var(--good);font-weight:700} .sc2 .scp.cashed b{color:var(--good)} .sc2 .scp.dead b{color:var(--bad);font-size:22px}
.sc2 .scm{display:flex;border-top:1px solid var(--line);border-bottom:1px solid var(--line)} .sc2 .scm span{flex:1;padding:8px 14px;border-right:1px solid var(--line);min-width:0} .sc2 .scm span:last-child{border-right:0}
.sc2 .scm small{display:block;color:var(--mute);font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;font-family:var(--display);font-weight:700} .sc2 .scm b{font-family:var(--display);font-weight:800;font-size:17px}
.sc2.folded .scm{border-bottom:0}
@media (max-width:620px){ .lvt tr.hit{background:color-mix(in srgb,var(--good) 10%,transparent)} .lvt tr.hit td, .lvt tr.dead td{background:none !important}
  .sc2 .slipbar{display:grid;grid-template-columns:1fr 1fr auto;gap:8px;align-items:center} .sc2 .slipbar .fd{grid-column:1/-1;text-align:center}
  .sc2 .slipbar label{display:flex;align-items:center;gap:6px;min-width:0} .sc2 .slipbar label input{width:100%;min-width:0} }
.slipsgrp .finin{padding:8px 10px 10px;display:grid;gap:10px} .slipsgrp .finin .lg2{margin:0}
.setlh{display:flex;align-items:center;justify-content:space-between;gap:10px;width:100%;min-height:44px;padding:8px 12px;font:inherit;text-align:left;color:var(--ink);background:var(--chalk);border:1px solid var(--line);border-radius:10px;cursor:pointer}
.setlh span{font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.05em;text-transform:uppercase} .setlh small{font-family:var(--body);font-weight:500;font-size:12.5px;letter-spacing:0;text-transform:none;color:var(--mute);margin-left:8px} .setlh .car{font-style:normal;color:var(--mute)} .setlh small b.w{color:var(--good);font-weight:700}
.setln{margin:0;font-size:13px;color:var(--mute)}
.winstrip{display:grid;gap:8px;margin:0 0 8px}
.winline{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px;border:1px solid color-mix(in srgb,var(--good) 55%,var(--line));border-radius:12px;background:color-mix(in srgb,var(--good) 9%,var(--card))}
.winline span{min-width:0} .winline b{display:block;font-family:var(--display);font-weight:800;font-size:20px;line-height:1.1;letter-spacing:.01em;color:var(--good)}
.winline small{display:block;margin-top:2px;font-size:12.5px;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.winstrip .winline button.winshare{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;min-height:40px;padding:0 14px;border-radius:99px;border:1.5px solid var(--good);background:transparent;color:var(--good);cursor:pointer;white-space:nowrap}
.winstrip .winline button.winshare:disabled{opacity:.6}
.tmsel{display:flex;gap:8px;padding:10px 0 6px;margin-top:-10px;position:sticky;top:-10px;background:var(--card);z-index:2} .tmb{flex:1;font:inherit;font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.04em;text-transform:uppercase;padding:9px 10px;border-radius:8px;border:1.5px solid var(--line);background:var(--chalk);color:var(--ink);cursor:pointer} .tmb.on{background:var(--red);border-color:var(--red);color:#fff}
.tfbar{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px 14px;border-bottom:1px solid var(--line)}
.tfb{display:flex;align-items:center;gap:8px;min-width:0;min-height:44px;padding:6px 10px;border-radius:10px;border:1.5px solid var(--line);background:var(--chalk);color:var(--ink);font:inherit;font-family:var(--display);font-weight:700;font-size:14px;cursor:pointer;text-align:left}
.tfb span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap} .tfb.on{border-color:var(--red);background:color-mix(in srgb,var(--red) 14%,var(--chalk))}
.lg2 .ghd2 > .mdl{grid-area:p;font-family:var(--body);display:grid;gap:3px;margin-top:2px;font-size:11.5px;color:var(--mute);line-height:1.3;text-align:left;justify-items:center}
.lg2 .ghd2 .mdl .pj{display:flex;gap:6px;align-items:baseline;white-space:nowrap;flex-wrap:wrap;justify-content:center}
.lg2 .ghd2 .mdl .pj b{font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);min-width:58px;text-align:right}
.lg2 .ghd2 .mdl .pj em{font-style:normal;font-variant-numeric:tabular-nums;color:var(--ink)} .lg2 .ghd2 .mdl .pj i{font-style:normal}
.lg2 .ghd2 .mdl .pj.lk em{color:var(--mute)}
.lg2 .ghd2 .mdl .gi{display:block;text-align:center;margin-top:3px;font-size:11.5px;color:var(--mute);white-space:normal;line-height:1.35}
.wxr{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:999px;font-family:var(--display);font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:#fff;vertical-align:1px}
/* owner 11/5: "I'd like the scores to be bigger on the cards" */
.lg2[id^="lv-"] .ghd2 .mid b{font-size:46px;letter-spacing:.01em} .lg2[id^="lv-"] .ghd2 .mid b i{margin:0 10px} .lg2[id^="lv-"] .ghd2 .mid b.vs{font-size:28px}
.lg2 .ghd2 .mdl .pj em{font-size:14px;font-weight:600} .lg2 .ghd2 .mdl .pj.lk em{font-size:12.5px;font-weight:500}
@media (max-width:560px){ .lg2[id^="lv-"] .ghd2 .mid b{font-size:40px} .lg2[id^="lv-"] .ghd2 .mid b i{margin:0 7px} .lg2[id^="lv-"] .ghd2 .mid b.vs{font-size:24px} .lg2 .ghd2 .mdl .pj em{font-size:13.5px} }
.lg2 .ghd2 .mdl .gi.inj{white-space:normal;font-size:11.5px;line-height:1.4;max-width:100%} .lg2 .ghd2 .mdl .gi.inj b{display:block;font-family:var(--display);font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:#c98a12} .lg2 .ghd2 .mdl .gi.inj span{display:block;font-family:var(--body);text-transform:none;letter-spacing:0;font-weight:400;font-size:11.5px;color:var(--mute)}
table.lvt td.pr i.fair{display:block;font-style:normal;font-size:10.5px;color:var(--ink);font-family:var(--display);letter-spacing:.04em;margin-top:2px;white-space:nowrap}
.seasoncard h4.sh{margin:0;padding:8px 14px;font-family:var(--display);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);border-top:1px solid var(--line)} table.ssn{width:100%;border-collapse:collapse;display:table} table.ssn tr{display:table-row} table.ssn td{display:table-cell;padding:8px 10px;font-size:13px;border-top:1px solid var(--line);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums} table.ssn td.lb{text-align:left;white-space:normal;width:40%} table.ssn tr.hd, table.ssn tr.hd td{background:none} table.ssn tr.hd td{font-size:10.5px;color:var(--mute);font-family:var(--display);letter-spacing:.06em;text-transform:uppercase;border-top:0} table.ssn td.up{color:var(--good)} table.ssn td.dn{color:var(--bad)}
.wkshare{position:fixed;left:-9999px;top:0;width:360px;padding:22px;background:#0f141c;color:#f3efe6;font-family:var(--body);border:2px solid #d7332a;border-radius:16px}
.wkshare .wh{display:flex;justify-content:space-between;align-items:center} .wkshare .wh img{height:22px} .wkshare .wh span{font-family:var(--display);letter-spacing:.08em;text-transform:uppercase;color:#d7332a;font-weight:800}
.wkshare .wr{margin:14px 0 6px} .wkshare .wr b{display:block;font-family:var(--display);font-size:56px;line-height:1;font-weight:800} .wkshare .wr small{color:#9aa4b2;font-size:13px}
.wkshare h5{margin:14px 0 4px;font-family:var(--display);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#9aa4b2} .wkshare p{margin:3px 0;font-size:14px} .wkshare p.ok{color:#5fd18b} .wkshare p i{font-style:normal;color:#f3efe6} .wkshare p em{font-style:normal;color:#9aa4b2;margin-left:4px}
.wkshare .wf{margin-top:16px;font-size:11px;color:#9aa4b2;letter-spacing:.04em}
ul.chg{list-style:none;margin:0;padding:0} ul.chg li{display:grid;grid-template-columns:22px 1fr auto;gap:8px;align-items:baseline;padding:9px 14px;border-top:1px solid var(--line);font-size:13px;line-height:1.35} ul.chg li.mine{background:color-mix(in srgb,var(--red) 10%,transparent)} ul.chg li small{color:var(--mute);font-size:11px} ul.chg li a{color:inherit} ul.chg li.none{display:block;color:var(--mute)} .chgn{display:inline-block;min-width:20px;padding:1px 6px;margin-right:6px;border-radius:999px;background:var(--red);color:#fff;font-size:11px;text-align:center}
.vd{display:inline-block;margin:0 4px 0 0;padding:0 6px;border-radius:999px;font-size:10px;font-weight:800;letter-spacing:.03em;text-transform:uppercase;vertical-align:1px;white-space:nowrap}
.vd.bb{background:color-mix(in srgb,#c98a12 25%,transparent);color:#f0c45a} .vd.br{background:color-mix(in srgb,#d7332a 25%,transparent);color:#ff7b72} .vd.cl{background:color-mix(in srgb,#8a94a6 25%,transparent);color:#c7cedb} .vd.ea{background:color-mix(in srgb,#2fae6a 25%,transparent);color:#5fd18b} .vd.lk{background:color-mix(in srgb,#6a7cff 25%,transparent);color:#a8b3ff}
.wxr.high{background:var(--bad)} .wxr.moderate{background:#c98a12}
.gdet{display:flex;flex-wrap:wrap;gap:6px 14px;padding:10px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--mute);background:color-mix(in srgb,var(--chalk) 60%,var(--card))}
.gdet span{white-space:nowrap} .gdet b{font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);margin-right:5px}
@media (max-width:560px){ .gdet{padding:9px 10px;gap:5px 12px;font-size:11.5px} .gdet span{white-space:normal} }
/* slip fold */ .lg2.slipcard{position:relative} .lg2.slipcard .ghd2{padding-left:44px} .sliptog{position:absolute;left:8px;top:12px;width:30px;height:30px;border-radius:8px;border:1.5px solid var(--line);background:var(--chalk);color:var(--ink);font-size:13px;line-height:1;cursor:pointer;z-index:1} .lg2.slipcard.folded{opacity:.92}
#lvdrill .gc-tick, #lvdrill .gc-last + .gc-last{display:none} #lvdrill .gcw{padding:8px 14px 10px} #lvdrill .gc-last{font-size:12.5px;margin-top:6px}
.gc-wpbar{display:flex;height:6px;border-radius:99px;overflow:hidden;margin-top:6px;background:var(--chalk)} .gc-wpbar i{display:block;height:100%}

"""

JS = r"""
(function(){
  // 12/3: the second data file (build_live.py MORE_BODY). A visitor with anything saved for this week (the builder slip, slips made here,
  // pinned legs) waits for it, so slips resolve exactly as before; anyone else starts at once and the untracked legs merge when they land.
  var W0 = window.__LV, src = window.__LVM, started = false, mine = true;
  if(!W0.extra) W0.extra = [];
  try { mine = ['bs_slipk_w', 'bs_slips_w', 'bs_livestar_w'].some(function(p){ var v = JSON.parse(localStorage.getItem(p + W0.week) || '[]'); return Array.isArray(v) && v.length > 0; }); } catch(e){ mine = true; }
  function start(){ if(started) return; started = true; lvApp(); }
  window.__lvMore = function(M){ if(!M || W0.__more || M.week !== W0.week || M.built !== W0.built) return; W0.__more = true; W0.extra = M.extra || [];
    if(!started) start(); else if(window.__lvMerge) window.__lvMerge(); };
  var need = !!src && !W0.extra.length && !W0.__more;
  if(need){ if(window.__LV2) window.__lvMore(window.__LV2);
    else { var n = 0, go = function(){ var s = document.createElement('script'); s.src = src; s.async = true;
        s.onload = function(){ if(window.__LV2) window.__lvMore(window.__LV2); };
        s.onerror = function(){ if(++n < 3) setTimeout(go, 1500 * n); else start(); }; document.head.appendChild(s); };
      go(); setTimeout(start, 6000); } }   // never a blank page: after 6 s the page starts with what it has
  if(!need || !mine) start();
})();
function lvApp(){
  var D = window.__LV, legs = D.legs, games = {}, order = []; D.games.forEach(function(g){ games[g.gid] = g; order.push(g.gid); });
  var $ = function(s, r){ return (r||document).querySelector(s); };
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(ch){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]; }); }
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  function fairAm(p){ var o = p >= 0.5 ? -Math.round(100 * p / (1 - p)) : Math.round(100 * (1 - p) / p); o = Math.abs(o) >= 1000 ? Math.round(o / 50) * 50 : Math.abs(o) >= 200 ? Math.round(o / 5) * 5 : o; return o > 0 ? '+' + o : '' + o; }
  function pc(p){ return Math.round(p*100) + '%'; }
  // owner 11/6 "bad beat or bad bet?": a settled leg's volume vs the player's usual (D.vol: targets, carries, pass attempts per game)
  function verdictOf(l, r){
    if(!r || (r.status !== 'hit' && r.status !== 'dead')) return null;
    var gs = STATE[l.g]; if(!gs || gs.st !== 'post') return null;   // only once the game is final - volume so far is not the whole game
    var v = (D.vol || {})[l.pl], b = BOX[norm(l.pl)]; if(!v || !b) return null;
    var m = String(l.m || '').replace(/^Under /, ''), under = /^Under /.test(l.m || ''), exp, act, what;
    if(/Rushing|Rush Att/.test(m)){ exp = v[1]; act = b.ratt || 0; what = 'carries'; }
    else if(/Passing|Completions|Interceptions/.test(m)){ exp = v[2]; act = b.patt || 0; what = 'pass attempts'; }
    else if(/Rec|Longest/.test(m)){ exp = v[0]; act = b.tgt || 0; what = 'targets'; }
    else if(/TD/.test(m)){ exp = v[0] + v[1]; act = (b.tgt || 0) + (b.ratt || 0); what = 'touches + targets'; }
    else return null;
    if(!(exp > 0.5)) return null;
    var ratio = act / exp, got = act + ' ' + what + ' vs ~' + (Math.round(exp * 10) / 10) + ' usual', won = r.status === 'hit';
    var vol = under ? (ratio <= 0.75 ? 'low' : ratio >= 1.1 ? 'high' : 'ok') : (ratio >= 0.9 ? 'high' : ratio <= 0.6 ? 'low' : 'ok');
    if(!under){
      if(!won) return vol === 'high' ? {k: 'bb', t: 'Bad beat', w: 'Got the work (' + got + ') - it just did not convert'} : vol === 'low' ? {k: 'br', t: 'Bad read', w: 'Role shrank (' + got + ')'} : {k: 'cl', t: 'Close', w: 'A bit under his usual work (' + got + ')'};
      return vol === 'low' ? {k: 'lk', t: 'Lucky', w: 'Hit on light work (' + got + ')'} : {k: 'ea', t: 'Earned', w: 'Got the work (' + got + ')'};
    }
    if(!won) return vol === 'high' ? {k: 'br', t: 'Bad read', w: 'Role grew (' + got + ')'} : {k: 'bb', t: 'Bad beat', w: 'Normal-or-less work (' + got + ') and still went over'};
    return vol === 'high' ? {k: 'lk', t: 'Lucky', w: 'More work than usual (' + got + ') and still stayed under'} : {k: 'ea', t: 'Earned', w: (vol === 'low' ? 'Light work, as the under needed (' : 'Usual work and stayed under (') + got + ')'};
  }
  function verdictChip(l, r){ var x = verdictOf(l, r); return x ? '<span class="vd ' + x.k + '" title="' + esc(x.w) + '">' + x.t + '</span>' : ''; }
  // owner 11/5: a shareable My week card (image) - record, units, best hits, the open legs still alive
  function shareWeek(btn){
    var rows = window.__BSLOG || []; if(!rows.length) return;
    var w = rows.filter(function(r){ return r[7] === 'WIN'; }), lz = rows.filter(function(r){ return r[7] === 'LOSS'; }), op = rows.filter(function(r){ return r[7] === 'OPEN'; });
    var u = w.reduce(function(a, r){ return a + (r[5] > 0 ? r[5] / 100 : 100 / -r[5]); }, 0) - lz.length;
    var T = window.__BSLOGT || []; rows = rows.map(function(r, i){ return r.concat([T[i] || (r[2] + ' ' + r[3])]); }); w = rows.filter(function(r){ return r[7] === 'WIN'; }); lz = rows.filter(function(r){ return r[7] === 'LOSS'; }); op = rows.filter(function(r){ return r[7] === 'OPEN'; });
    var lab = function(r){ return esc(r[10]) + ' <em>' + (r[5] > 0 ? '+' : '') + r[5] + '</em>'; };
    var best = w.slice().sort(function(a, b){ return b[5] - a[5]; }).slice(0, 5);
    var el = document.createElement('div'); el.className = 'wkshare';
    el.innerHTML = '<div class="wh"><img src="/wordmark.png" alt="BetSweep"><span>Week ' + D.week + '</span></div><div class="wr"><b>' + w.length + '–' + lz.length + '</b><small>' + (u >= 0 ? '+' : '') + u.toFixed(2) + 'u at 1u each' + (op.length ? ' · ' + op.length + ' still open' : '') + '</small></div>' +
      (best.length ? '<h5>Cashed</h5>' + best.map(function(r){ return '<p class="ok">✓ ' + lab(r) + '</p>'; }).join('') : '') +
      (op.length ? '<h5>Still alive</h5>' + op.slice(0, 4).map(function(r){ return '<p>· ' + lab(r) + '</p>'; }).join('') : '') + '<div class="wf">betsweep.co · track yours free</div>';
    document.body.appendChild(el); btn.disabled = true;
    var done = function(){ btn.disabled = false; el.remove(); };
    if(!window.html2canvas){ done(); if(navigator.share) navigator.share({title: 'My week on BetSweep', text: 'Week ' + D.week + ': ' + w.length + '-' + lz.length + ', ' + (u >= 0 ? '+' : '') + u.toFixed(2) + 'u', url: 'https://betsweep.co/live/'}); return; }
    html2canvas(el, {backgroundColor: '#0f141c', scale: 2, useCORS: true, logging: false}).then(function(c){ return new Promise(function(res){ c.toBlob(res, 'image/png'); }); }).then(function(blob){
      var f = new File([blob], 'betsweep-week-' + D.week + '.png', {type: 'image/png'});
      if(navigator.canShare && navigator.canShare({files: [f]})) return navigator.share({files: [f], title: 'My week on BetSweep', text: 'Week ' + D.week + ' on BetSweep - betsweep.co'});
      var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'betsweep-week-' + D.week + '.png'; a.click(); }).catch(function(e){ console.warn(e); }).then(done); }
  var SHORTM = {'Passing TDs': 'pass TDs', 'Interceptions': 'INTs', 'Completions': 'completions', 'Rush Attempts': 'rush att', 'Receiving Yards': 'rec yds', 'Rushing Yards': 'rush yds', 'Passing Yards': 'pass yds', 'Receptions': 'rec', 'Longest Reception': 'long rec', 'Anytime TD': 'anytime TD', 'Rush + Rec Yards': 'rush+rec'};
  function lum(h){ h = h.replace('#',''); return 0.2126*parseInt(h.substr(0,2),16)/255 + 0.7152*parseInt(h.substr(2,2),16)/255 + 0.0722*parseInt(h.substr(4,2),16)/255; }
  /* owner 11/27: a game header reads away on the left, home on the right; a neutral site keeps the data's own order */
  function sides(g, s){ var A = {t: g.a, c: g.ca, n: g.na, s: s.sa}, B = {t: g.b, c: g.cb, n: g.nb, s: s.sb}, hm_ = g.info && g.info.home, ah = !!hm_ && !(g.info && g.info.neu), sw = ah && hm_ === g.a; return sw ? {l: B, r: A, sw: true, ah: ah} : {l: A, r: B, sw: false, ah: ah}; }
  function badge(t, col){ return '<span class="badge" data-hm="' + t + '" style="--p:' + col[0] + ';--s:' + col[1] + ';--ink:' + (lum(col[0]) > 0.45 ? '#101820' : '#ffffff') + '">' + t + '</span>'; }
  function norm(s){ return String(s||'').replace(/\./g,'').replace(/\s+(jr|sr|ii|iii|iv|v)$/i,'').replace(/\s+/g,' ').toLowerCase().trim(); }
  function phi(z){ var t = 1/(1+0.2316419*Math.abs(z)), d = 0.3989423*Math.exp(-z*z/2), p = d*t*(0.3193815+t*(-0.3565638+t*(1.781478+t*(-1.821256+t*1.330274)))); return z >= 0 ? 1-p : p; }
  function nppf(p){ var a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00],b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01],c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00],d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00],q,r;
    p = Math.min(0.9999, Math.max(0.0001, p));
    if(p<0.02425){q=Math.sqrt(-2*Math.log(p));return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    if(p>1-0.02425){q=Math.sqrt(-2*Math.log(1-p));return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    q=p-0.5;r=q*q;return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1); }
  var TF = {};
  var POSS = {}, STATE = {}, BOX = {}, FIRST = {}, lastBox = {}, mode = 'likes', OPEN = {}, SUMM = {}, DRILL = null;
  // ---- 11/17: never settle a leg without real numbers ----
  // Found on a finished week: once the build held a final for every game that had kicked off, the score feed was never asked, so every leg
  // was graded against 0-0 and an empty box score - five winning legs read "0 hit · 5 dead" and were saved into My week / My season as losses.
  // HAVE[gid] = 'espn' once ESPN's box score for that game is in BOX. FB = the finals the build holds (finals.py): score, each leg
  // player's stat line, who did not play (VOID). A finished game with neither is "not graded yet" - shown as waiting, never as a loss.
  var HAVE = {}, FB = D.fb || {}, VOID = {}, NEEDSUM = {}, BOXTRY = {}, CHIPSEEN = false;
  // 11/17: the inactives list (out about 90 minutes before kickoff) says who will not play, and the book voids a leg on him. Such a leg
  // used to sit at "0 / 50 - open" all game (Ladd McConkey, Monday 11/16: listed inactive at 5:00 PM CT, 2 h 15 before kickoff).
  // INACT[name] = {tm, ts} from the change feed's "inactive" notes. A man who then shows up in the box score played: the note is ignored.
  var INACT = {};
  function inactive(l, g){ if(l.gl) return false; var x = INACT[norm(l.pl)]; if(!x || (x.tm && l.tm && x.tm !== l.tm)) return false;
    var ko = g && g.ko ? +g.ko : 0; if(ko && (x.ts < ko - 36 * 36e5 || x.ts > ko + 6 * 36e5)) return false;   // a note from this game's own inactives list, not an older one
    var b = BOX[norm(l.pl)]; return !(b && ((b.pass || 0) + (b.rush || 0) + (b.rec || 0) + (b.recy || 0) + (b.td || 0) + (b.ratt || 0) + (b.tgt || 0) + (b.patt || 0) > 0)); }
  Object.keys(FB).forEach(function(gid){ var fb = FB[gid]; if(!fb || !fb.box) return;
    Object.keys(fb.box).forEach(function(n){ var r = fb.box[n]; BOX[norm(n)] = {pass: r[0], ptd: r[1], int: r[2], rush: r[3], rec: r[5], recy: r[6], td: r[4] + r[7] + (r[12] || 0), long: null, cmp: r[8], patt: r[9], ratt: r[10], tgt: r[11], name: n, fb: 1}; });   // td: rushing + receiving + (11/17) returns and recovered fumbles
    (fb.dnp || []).forEach(function(n){ VOID[norm(n)] = gid; }); });
  // the final score the build holds for a game: used when the score feed has none
  function finScore(gid){ var g = games[gid]; if(!g) return null; var fb = FB[gid];
    if(fb && fb.sc && fb.sc[g.a] != null && fb.sc[g.b] != null) return [fb.sc[g.a], fb.sc[g.b]];
    var m = String(g.fin || '').match(/^([A-Z]{2,3}) (\d+) \D+ ([A-Z]{2,3}) (\d+)$/); if(!m) return null;
    var o = {}; o[m[1]] = +m[2]; o[m[3]] = +m[4]; return (o[g.a] != null && o[g.b] != null) ? [o[g.a], o[g.b]] : null; }
  function withFinals(m){ Object.keys(m || {}).forEach(function(gid){ var x = m[gid]; if(!x || x.st !== 'post' || (x.sa != null && x.sb != null)) return; var sc = finScore(gid); if(sc){ x.sa = sc[0]; x.sb = sc[1]; } }); return m; }
  var SKEY = 'bs_livestar_w' + D.week, STARS = {}; try { (JSON.parse(localStorage.getItem(SKEY) || '[]')).forEach(function(k){ STARS[k] = true; }); } catch(e){}
  function saveStars(){ try { localStorage.setItem(SKEY, JSON.stringify(Object.keys(STARS))); } catch(e){} }
  function legKey(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }
  var SLIP = {}, BKEYS = []; function loadSlip(){ SLIP = {}; BKEYS = []; try { (JSON.parse(localStorage.getItem('bs_slipk_w' + D.week) || '[]')).forEach(function(k){ SLIP[k] = true; BKEYS.push(k); }); } catch(e){} }
  function saveBuilderSlip(){ try { localStorage.setItem('bs_slipk_w' + D.week, JSON.stringify(BKEYS)); } catch(e){} }
  // ---- slips: the builder slip (shared with the boards / builder) plus any number of slips built or imported here; each is tracked live as one parlay ----
  var SLKEY = 'bs_slips_w' + D.week, SLIPS = [], INSLIP = {}, INLEG = {}, LEGIDX = {}, KEYG = {};
  legs.concat(D.extra || []).forEach(function(l){ var k = legKey(l); if(!(k in LEGIDX)) LEGIDX[k] = l; var m = KEYG[k] = KEYG[k] || {}; if(!(l.g in m)) m[l.g] = l; });
  // 11/17: a game total's key ("Over 38.5|Total|39") is the main or an alternate total of most games, and the key alone went to the FIRST
  // game with that number - Monday's Daily Sweep total (BAL-LAC, over 38.5) was tracked here against ARI-LA's. The builder has kept a
  // game map for such keys since 11/10 (a saved slip's g = {key: [gid, ...]} in slip order; the builder slip's bs_slipg_w<W>); this page
  // now reads and writes it. With no game on record: the one game the slip's other legs are in, else the first game as before.
  function shared(k){ var m = KEYG[k]; return !!m && Object.keys(m).length > 1; }
  function builderG(){ try { var g = JSON.parse(localStorage.getItem('bs_slipg_w' + D.week) || '{}'); return g && typeof g === 'object' && !Array.isArray(g) ? g : {}; } catch(e){ return {}; } }
  function saveBuilderG(g){ try { localStorage.setItem('bs_slipg_w' + D.week, JSON.stringify(g)); } catch(e){} }
  function resolveSlip(sl){   // one entry per key, in slip order: the leg it stands for, or null when this week's page does not carry it
    var gmap = sl.builder ? builderG() : (sl.g || {}), seen = {}, used = [], homes = {};
    sl.keys.forEach(function(k){ var m = KEYG[k]; if(m){ var gs = Object.keys(m); if(gs.length === 1) homes[gs[0]] = 1; } });
    var hs = Object.keys(homes), home = hs.length === 1 ? hs[0] : null;
    return sl.keys.map(function(k){ var m = KEYG[k]; if(!m) return null; var gs = Object.keys(m), n = seen[k] = (seen[k] || 0) + 1, want = (gmap[k] || [])[n - 1], l = null;
      if(want != null && m[want] && used.indexOf(m[want]) < 0) l = m[want];
      else if(gs.length > 1 && home && m[home] && used.indexOf(m[home]) < 0) l = m[home];
      else { for(var x = 0; x < gs.length; x++){ if(used.indexOf(m[gs[x]]) < 0){ l = m[gs[x]]; break; } } }
      if(l) used.push(l); return l; }); }
  function legSlips(l){ var k = legKey(l); return (shared(k) ? INLEG[k + '@' + l.g] : INSLIP[k]) || null; }   // the slips THIS leg is in (for a shared key: in this game)
  function starKey(l){ var k = legKey(l); return shared(k) ? k + '@' + l.g : k; }
  function isStar(l){ return !!STARS[starKey(l)]; }
  function loadSlips(){ loadSlip(); SLIPS = []; try { SLIPS = JSON.parse(localStorage.getItem(SLKEY) || '[]'); if(!Array.isArray(SLIPS)) SLIPS = []; } catch(e){ SLIPS = []; }
    SLIPS = SLIPS.filter(function(s){ return s && s.id && Array.isArray(s.keys); });
    INSLIP = {}; INLEG = {};
    allSlips().forEach(function(sl){ var ls = resolveSlip(sl); sl.keys.forEach(function(k, i){ if((INSLIP[k] = INSLIP[k] || []).indexOf(sl.id) < 0) INSLIP[k].push(sl.id); if(ls[i]){ var a = k + '@' + ls[i].g; (INLEG[a] = INLEG[a] || []).push(sl.id); } }); }); }
  function saveSlips(){ try { localStorage.setItem(SLKEY, JSON.stringify(SLIPS)); } catch(e){} }
  var SLDIRTY = false;   // a slip's won / lost mark changed while the cards were drawn: saved once after the draw
  var BMETA = {}; try { BMETA = JSON.parse(localStorage.getItem('bs_slipmeta_w' + D.week) || '{}') || {}; } catch(e){}
  function saveBMeta(){ try { localStorage.setItem('bs_slipmeta_w' + D.week, JSON.stringify(BMETA)); } catch(e){} }
  function allSlips(){ var out = []; var bk = BKEYS.slice(); if(bk.length) out.push({id: 'builder', name: BMETA.name || 'Builder slip', keys: bk, odds: BMETA.odds, stake: BMETA.stake, co: BMETA.co, cot: BMETA.cot, ho: BMETA.ho, builder: true}); return out.concat(SLIPS); }
  function slipById(id){ return id === 'builder' ? allSlips()[0] : SLIPS.filter(function(s){ return s.id === id; })[0]; }
  // owner 11/10 (deep dive, "win cards to share when a slip hits"): a cashed slip gets "Share the win" - a 1080x1350 picture drawn on a
  // canvas (no library): CASHED, the ticket price, the legs with their ticks, the stake and return when the visitor typed them, and
  // the wordmark. Shared through the phone's share sheet when it takes files, saved as a PNG otherwise.
  function winCard(sl, btn){
    /* 11/28: the drawing itself is wincard.py's (window.bsWin.card), shared with My BetSweep; this says what the slip was */
    var ls = slipLegs(sl); if(!ls.length || !window.bsWin) return;
    var legsDec = ls.reduce(function(a, l){ return a * dec(l.o); }, 1), price = sl.odds || amer(legsDec);
    window.bsWin.card({price: price, name: sl.name, week: D.week,
      legs: ls.map(function(l){ return {t: window.bsWin.words(l.pl + '|' + l.m + '|' + Math.round(l.ln || 1), (l.u || /^Under /.test(l.m || '')) ? l.ln : null), tm: (!l.gl || l.gl.side === l.tm) ? (l.tm || '') : ''}; }),   /* a total has no side, so it gets no logo */
      note: +sl.stake > 0 ? '$' + (+sl.stake).toFixed(2) + ' \u2192 $' + ((+sl.stake) * dec(price)).toFixed(2) : 'Week ' + D.week}, btn);
  }
  window.__bsWin = function(keys, name, odds, stake){ winCard({id: 'demo', name: name, keys: keys, odds: odds, stake: stake}, document.createElement('button')); return window.__bsWinCard; };   // tests/deepdive_pages.py
  window.__bsWinKeys = function(n){ return Object.keys(LEGIDX).slice(0, n || 4); };
  function toggleIn(id, k, gid){   // gid: the game of the leg that was tapped (matters only for a key more than one game uses)
    var s = id === 'builder' ? {builder: true, keys: BKEYS} : slipById(id); if(!s) return;
    var sh = !!gid && shared(k), ls = resolveSlip(s), g = s.builder ? builderG() : (s.g || {}), i = -1;
    s.keys.forEach(function(kk, n){ if(i < 0 && kk === k && (!sh || (ls[n] && ls[n].g === gid))) i = n; });
    var at = []; s.keys.forEach(function(kk, n){ if(kk === k) at.push(n); });   // where this key sits in the slip, in order
    if(sh || g[k]){ var arr = at.map(function(n, j){ return (g[k] || [])[j] || (ls[n] ? ls[n].g : null); });   // put the game of every copy on record before changing anything
      if(i >= 0) arr.splice(at.indexOf(i), 1); else arr.push(gid || null);
      if(arr.length && arr.some(Boolean)) g[k] = arr; else delete g[k]; }
    if(i >= 0) s.keys.splice(i, 1); else s.keys.push(k);
    if(s.builder){ SLIP = {}; BKEYS.forEach(function(kk){ SLIP[kk] = true; }); saveBuilderSlip(); saveBuilderG(g); }
    else { if(Object.keys(g).length) s.g = g; else delete s.g; saveSlips(); }
    loadSlips(); render(); }
  function gmapOf(ls){ var g = {}; ls.forEach(function(l){ var k = legKey(l); if(shared(k)) (g[k] = g[k] || []).push(l.g); }); return g; }
  function newSlip(name, keys, odds, stake, g){ var s = {id: 's' + Date.now().toString(36), name: name || ('Slip ' + (SLIPS.length + 1)), keys: keys || [], odds: odds || null, stake: stake || null, px: {}, made: Date.now()};
    if(g && Object.keys(g).length) s.g = g;
    resolveSlip(s).forEach(function(l, i){ if(l && l.o != null) s.px[s.keys[i]] = {o: l.o, p: l.p}; });
    SLIPS.push(s); saveSlips(); loadSlips(); return s; }
  function dec(o){ return o > 0 ? 1 + o/100 : 1 + 100/(-o); } function amer(d){ return d >= 2 ? Math.round((d - 1)*100) : -Math.round(100/(d - 1)); }
  function parseOdds(v){ var m = String(v == null ? '' : v).trim().match(/^([+-])?\s*(\d{3,5})$/); return m ? (m[1] === '-' ? -1 : 1) * (+m[2]) : null; }
  function slipLegs(sl){ return resolveSlip(sl).filter(Boolean); }
  // owner 11/6 (cash-out advisor + hedge): what riding the ticket is worth right now (our live chance x payout) against FanDuel's cash-out offer,
  // and on the last open leg the hedge that locks the same profit either way. Live prices for the other side are not in our data, so the user types
  // FanDuel's; until then the math runs at the fair price from our live chance.
  function oppText(l){
    if(l.gl) return 'the other side';
    if(l.m === 'First TD') return l.pl + ' not first TD'; if(l.m === 'Anytime TD') return l.pl + ' no TD';
    if(l.m === '2+ TD') return l.pl + ' under 1.5 TDs'; if(l.m === '3+ TD') return l.pl + ' under 2.5 TDs';
    var under = l.u || /^Under /.test(l.m || '');
    return l.pl + ' ' + String(l.ms || l.m).toLowerCase() + ' ' + (under ? 'over ' + l.ln : 'under ' + (Math.round(l.ln) - 0.5)); }
  function cashBlock(sl, sr, pj, pay, alive, no){
    if(!alive) return '';
    if(pay == null) return '<div class="cob"><p class="hint">Add your stake below (and the ticket price) to see what a fair cash-out is and how to hedge.</p></div>';
    var fair = pay * pj, co = sl.co > 0 ? +sl.co : null, coCost = null;
    var h = '<div class="cob"><h5>Cash out or ride?</h5><p>Riding is worth <b>$' + fair.toFixed(2) + '</b> right now (' + pc(pj) + ' to cash × $' + pay.toFixed(2) + ').</p>';
    if(co != null){
      coCost = fair - co; var pct = coCost / fair, age = sl.cot ? Math.round((Date.now() - sl.cot) / 6e4) : 0;
      h += pct <= 0 ? '<p class="ok"><b>Take it.</b> $' + co.toFixed(2) + ' is $' + (-coCost).toFixed(2) + ' more than riding is worth.</p>'
        : pct <= 0.04 ? '<p class="mid"><b>Fair offer.</b> $' + co.toFixed(2) + ' is within ' + Math.max(1, Math.round(pct * 100)) + '% of fair - your call.</p>'
        : '<p class="no"><b>Hold</b> unless you want out: $' + co.toFixed(2) + ' gives up $' + coCost.toFixed(2) + ' (' + Math.round(pct * 100) + '%) of what it is worth.</p>';
      if(age >= 3) h += '<p class="hint">Offer typed ' + age + ' min ago - offers move every play, so re-enter it.</p>';
    }
    h += '<label>FanDuel cash-out $<input type="text" inputmode="decimal" class="slipco" data-sid="' + esc(sl.id) + '" placeholder="' + fair.toFixed(2) + '" value="' + (co != null ? co : '') + '"></label>';
    if(no === 1){
      var x = sr.filter(function(y){ return y.r.status !== 'hit' && y.r.status !== 'dead'; })[0], ph = x ? x.r.p : null;
      if(ph != null && ph > 0.02 && ph < 0.98){
        var fo = amer(1 / (1 - ph)), ho = sl.ho ? +sl.ho : null, dh = dec(ho || fo);
        var H = pay / dh, back = pay - H, net = back - (+sl.stake), cost = H * (1 - (1 - ph) * dh);   // hedge H so both outcomes return the same: back = pay - H
        h += '<h5>Hedge the last leg</h5><p>Bet <b>$' + H.toFixed(2) + '</b> on ' + esc(oppText(x.l)) + ' at ' + am(ho || fo) + (ho ? '' : ' (fair)') + ' → <b>$' + back.toFixed(2) + ' back either way</b> (' +
          (net >= 0 ? '<b class="g">+$' + net.toFixed(2) + '</b>' : '<b class="r">-$' + (-net).toFixed(2) + '</b>') + ' on your $' + (+sl.stake).toFixed(2) + ').</p>';
        if(co != null) h += '<p class="' + (back >= co ? 'ok' : 'mid') + '"><b>' + (back >= co ? 'Hedge beats' : 'Cash-out beats') + '</b> ' + (back >= co ? 'FanDuel\'s $' + co.toFixed(2) + ' cash-out by $' + (back - co).toFixed(2) : 'this hedge by $' + (co - back).toFixed(2)) + '.</p>';
        if(ho) h += cost > 0.005 ? '<p class="hint">That price gives up about $' + cost.toFixed(2) + ' of value (fair is ' + am(fo) + ').</p>'
                       : '<p class="ok"><b>Better than fair</b> (fair is ' + am(fo) + ') - the hedge itself is a good bet.</p>';
        else h += '<p class="hint">Type FanDuel\'s price for the other side to get the real numbers.</p>';
        if(/TD/.test(x.l.m) && !x.l.gl) h += '<p class="hint">FanDuel rarely lists a "no TD" side - if it is not there, there is no clean hedge.</p>';
        h += '<label>other side <input type="text" inputmode="numeric" class="sliphedge" data-sid="' + esc(sl.id) + '" placeholder="' + am(fo) + '" value="' + (ho ? am(ho) : '') + '"></label>';
      }
    }
    return h + '</div>'; }
  // owner 11/6 ("don't stack the same bet across slips"): the same leg in 2+ open slips, or one game carrying legs in 3+ slips, is really one
  // bigger bet - say so above the cards so the stakes can be sized as one.
  function overlapNote(all){
    var byLeg = {}, byGame = {};
    all.forEach(function(sl){ var gs = {}; slipLegs(sl).forEach(function(l){ var rr = live(l, games[l.g], STATE[l.g] || {st: 'pre'}), st = rr.status; if(st === 'hit' || st === 'dead' || st === 'void' || rr.wait) return;
      var k = legKey(l); (byLeg[k] = byLeg[k] || {l: l, n: 0}).n++; gs[l.g] = 1; }); Object.keys(gs).forEach(function(g){ byGame[g] = (byGame[g] || 0) + 1; }); });
    var legs = Object.keys(byLeg).filter(function(k){ return byLeg[k].n >= 2; }).sort(function(a, b){ return byLeg[b].n - byLeg[a].n; });
    var gms = Object.keys(byGame).filter(function(g){ return byGame[g] >= 3; });
    if(!legs.length && !gms.length) return '';
    var t = [];
    if(legs.length) t.push(legs.slice(0, 4).map(function(k){ return esc(legText(byLeg[k].l)) + ' (' + byLeg[k].n + ' slips)'; }).join(', '));
    if(gms.length) t.push(gms.map(function(g){ return esc(matchup(g)) + ' in ' + byGame[g] + ' slips'; }).join(', '));
    return '<p class="ovl"><b>Same bet, several slips:</b> ' + t.join(' · ') + '. If that leg or game goes wrong they all lose together - size them as one bet.</p>'; }
  function slipCard(sl){
    var ls = slipLegs(sl); var missing = sl.keys.length - ls.length;
    var sr = ls.map(function(l){ var g = games[l.g], s = STATE[l.g] || {st:'pre'}; return {l: l, r: live(l, g, s), s: s}; });
    var nh = sr.filter(function(x){ return x.r.status === 'hit'; }).length, nd = sr.filter(function(x){ return x.r.status === 'dead'; }).length;
    var nv = sr.filter(function(x){ return x.r.status === 'void'; }).length, nw = sr.filter(function(x){ return x.r.wait; }).length, no = sr.length - nh - nd - nv;   // 11/17: void = he did not play; wait = final, not graded yet
    var pj = sr.reduce(function(a, x){ return a * (x.r.status === 'hit' || x.r.status === 'void' ? 1 : x.r.status === 'dead' ? 0 : x.r.p); }, 1);
    var pre = sr.reduce(function(a, x){ return a * (x.r.status === 'void' ? 1 : x.l.p); }, 1);   // a void leg is out of the slip: it is not part of the pregame chance either
    var legsDec = ls.reduce(function(a, l){ return a * dec(l.o); }, 1); var price = sl.odds || (ls.length ? amer(legsDec) : null);
    var toWin = (sl.stake && price) ? sl.stake * (dec(price) - 1) : null;
    var pay = (sl.stake && price) ? sl.stake * dec(price) : null, alive = !nd && !nw && no > 0 && pj > 0 && pj < 1 && !missing;   // owner 11/6 cash-out advisor: gross return if it cashes
    var fdOk = ls.filter(function(l){ return l.fd && l.fd.m; });
    var fdUrl = fdOk.length ? 'https://sportsbook.fanduel.com/addToBetslip?' + fdOk.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd.m) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd.s); }).join('&') : '';
    var done = nd ? 'DEAD' : (no === 0 && nh ? 'CASHED' : no === 0 && nv ? 'VOID' : nw ? 'Grading' : pc(pj));
    /* owner 11/27 8:48 PM ("Whenever saved slips bust or win they need to be immediately archived. Muddies up a users betslip"): the moment a
       saved slip is decided it is marked on the slip itself - res 'L' (a leg is dead), 'W' (every leg hit), 'V' (every leg void) - so the
       betslip's Saved list, My BetSweep and this page all put it away at once. A slip with a leg this page cannot follow is never marked
       won; one that comes back to life (its dead leg taken out) loses the mark. The builder's working slip is not a saved slip. */
    var rz = nd ? 'L' : (no === 0 && !missing && sr.length ? (nh ? 'W' : nv ? 'V' : '') : '');
    if(!sl.builder && (sl.res || '') !== rz){ if(rz){ sl.res = rz; sl.resAt = Date.now(); } else { delete sl.res; delete sl.resAt; } SLDIRTY = true; }
    var sub = nd ? nh + ' hit · ' + nd + ' dead' : (no === 0 && nh ? 'all ' + nh + ' hit' : nh + ' hit · ' + no + ' open · chance from here' + (ls.length ? ' (pregame ' + pc(pre) + ')' : ''));
    var rows = sr.map(function(x){ var l = x.l, r = x.r, st = x.s; return '<tr class="' + (r.status === 'hit' ? 'hit' : r.status === 'dead' ? 'dead' : '') + '"><td class="st"><button type="button" class="rm" data-sid="' + esc(sl.id) + '" data-k="' + esc(legKey(l)) + '" data-gm="' + esc(l.g) + '" title="Remove from this slip">×</button></td><td class="who"><b>' + esc(legText(l)) + (r.status === 'hit' ? '<span class="chip hit">Hit</span>' : r.status === 'dead' ? '<span class="chip">Dead</span>' : r.status === 'void' ? '<span class="chip">Void</span>' : r.wait ? '<span class="chip wt">Not graded yet</span>' : '') + '</b><small>' + esc(l.tm) + ' vs ' + esc(l.opp) + ' · FD ' + am(l.o) + ' · ' + (st.st === 'in' ? esc(st.det || 'live') : st.st === 'post' ? 'final' : esc(games[l.g].kick)) + '</small></td><td class="now"><b>' + esc(r.now || '') + '</b></td><td class="pr">' + (r.status === 'void' || r.wait ? '<b>–</b><small>' + (r.status === 'void' ? 'void' : 'final') + '</small>' : '<b class="' + (r.status === 'hit' ? 'up' : r.status === 'dead' ? 'dn' : '') + '">' + pc(r.p) + '</b><small>' + (st.st === 'pre' ? 'pregame' : 'from here') + '</small>') + '</td></tr>'; }).join('');
    if(nv) rows += '<tr><td class="st"></td><td class="who" colspan="3"><small>' + (nv > 1 ? nv + ' legs are' : '1 leg is') + ' on a player who is inactive or did not play. FanDuel voids a leg like that and pays the rest of the slip at a shorter price.</small></td></tr>';
    if(nw && !nd) rows += '<tr><td class="st"></td><td class="who" colspan="3"><small>The game is over but the final numbers for ' + (nw > 1 ? nw + ' legs are' : '1 leg is') + ' not in yet. Nothing is marked won or lost until they are.</small></td></tr>';
    if(missing) rows += '<tr><td class="st"></td><td class="who" colspan="3"><small>' + missing + ' leg' + (missing > 1 ? 's' : '') + ' from an older board are not on this week\'s page and cannot be tracked.</small></td></tr>';
    if(!ls.length && !missing) rows = '<tr><td class="who" colspan="4"><small>Empty - tap + on any leg below to add it here.</small></td></tr>';
    var so = OPEN['slip|' + sl.id] === true || (FOCUS && (FOCUS === 'all' || FOCUS === sl.id) && !(('slip|' + sl.id) in OPEN));   // owner 11/5: slips start folded ("make them all collapsed by default"); opening one is remembered; a ?slip= link opens its slip
    // owner 11/5: "I don't like how this looks. I like what it says though" - one clean header: name + chance on top, the facts as a strip below
    var stCls = nd ? 'dead' : (no === 0 && nh ? 'cashed' : (nw || (no === 0 && nv)) ? 'wait' : '');
    var facts = [nh + ' hit', (nd ? nd + ' dead' : nw ? ((no - nw) ? (no - nw) + ' open · ' : '') + nw + ' not graded yet' : no + ' open')]; if(nv) facts.push(nv + ' void');
    if(!nd && !nw && !(no === 0 && (nh || nv)) && ls.length) facts.push('pregame ' + pc(pre));
    var money = [];
    if(price) money.push('<span><small>' + (sl.odds ? 'Ticket' : 'Legs imply') + '</small><b>' + am(price) + '</b></span>');
    if(alive && pay != null) money.push('<span><small>Fair cash-out</small><b>$' + (pay * pj).toFixed(2) + '</b></span>');
    else if(no && !nw && pj > 0 && pj < 1) money.push('<span><small>Fair from here</small><b>' + am(amer(1/pj)) + '</b></span>');
    if(toWin != null && !nv) money.push('<span><small>$' + (+sl.stake).toFixed(2) + ' wins</small><b>$' + toWin.toFixed(2) + '</b></span>');
    return '<section class="lg2 slipcard sc2' + (so ? ' open' : ' folded') + '" data-sid="' + esc(sl.id) + '"><div class="sch">' +
      '<button type="button" class="sliptog" data-sid="' + esc(sl.id) + '" aria-expanded="' + so + '" aria-label="' + (so ? 'Collapse' : 'Expand') + ' slip">' + (so ? '▴' : '▾') + '</button>' +
      '<div class="scn"><input type="text" class="slipname" data-sid="' + esc(sl.id) + '" value="' + esc(sl.name) + '" aria-label="Slip name"><small>' + ls.length + ' leg' + (ls.length === 1 ? '' : 's') + ' · ' + facts.join(' · ') + (sl.builder ? ' · shared with the builder' : '') + '</small></div>' +
      '<div class="scp ' + stCls + '"><b>' + done + '</b><small>' + (stCls === 'wait' && nw ? 'final numbers not in yet' : stCls ? '' : 'to cash from here') + '</small></div></div>' +
      (money.length ? '<div class="scm">' + money.join('') + '</div>' : '') +
      (stCls === 'cashed' && !nv ? '<div class="winrow"><button type="button" class="rfr winshare" data-sid="' + esc(sl.id) + '">Share the win</button></div>' : '') +
      (so ? '<table class="lvt">' + rows + '</table>' + cashBlock(sl, sr, pj, pay, alive, no) : '') +
      '<div class="slipbar"' + (so ? '' : ' hidden') + '>' + (fdUrl ? '<a class="rfr fd" href="' + fdUrl + '" target="_blank" rel="noopener">Open in FanDuel' + (fdOk.length < ls.length ? ' (' + fdOk.length + '/' + ls.length + ')' : '') + '</a>' : '') +
      '<label>ticket <input type="text" inputmode="numeric" class="slipodds" data-sid="' + esc(sl.id) + '" placeholder="+593" value="' + (sl.odds ? am(sl.odds) : '') + '"></label><label>stake $<input type="text" inputmode="decimal" class="slipstake" data-sid="' + esc(sl.id) + '" placeholder="10" value="' + (sl.stake || '') + '"></label>' +
      '<button type="button" class="rfr slipdel" data-sid="' + esc(sl.id) + '">' + (sl.builder ? 'Clear' : 'Delete') + '</button></div></section>'; }
  try { (JSON.parse(localStorage.getItem('bs_live_open') || '[]') || []).forEach(function(k){ OPEN[k] = true; }); } catch(e){}
  try { var so0 = localStorage.getItem('bs_live_slipsopen'); if(so0 === '1') OPEN.__slips = true; else if(so0 === '0') OPEN.__slips = false; } catch(e){}
  try { if(localStorage.getItem('bs_live_setlopen') === '1') OPEN.__setl = true; } catch(e){}   // the Settled fold inside Your slips: shut unless the reader opened it
  // owner 11/8: What changed / Your slips / My week / My season share one box with a sliding tab row - one panel open at a time, remembered
  var HUB = ''; try { HUB = localStorage.getItem('bs_live_hub') || ''; } catch(e){}
  var HUBK = ['__chg', '__slips', 'log', 'season'], HUBO = {__chg: '__chg', __slips: '__slips', log: '__log', season: '__season'}, HUBN = {__chg: 'What changed', __slips: 'Your slips', log: 'My week', season: 'My season'};
  var PREV = {}, FLASH = {};   // status per leg from the last render, to flash what just changed   // OPEN[gid] = true/false once the user has toggled; otherwise live games open, others closed
  // ---- ESPN game summary -> per-player box + first TD scorer ----
  function parseBox(js){
    var box = {}, first = null;
    try {
      (js.boxscore.players || []).forEach(function(tm){
        (tm.statistics || []).forEach(function(cat){
          var keys = cat.keys || cat.labels || [];
          (cat.athletes || []).forEach(function(a){
            var n = norm(a.athlete && (a.athlete.displayName || a.athlete.shortName)); if(!n) return;
            var row = box[n] = box[n] || {pass:0, rush:0, rec:0, recy:0, long:0, td:0, ptd:0, int:0, cmp:0, ratt:0, tgt:0, patt:0, name: a.athlete.displayName};
            var S = {}; keys.forEach(function(k, i){ S[k] = a.stats[i]; });
            var num = function(v){ var m = String(v == null ? '' : v).match(/-?\d+(\.\d+)?/); return m ? +m[0] : 0; };
            if(cat.name === 'passing'){ row.pass = num(S.passingYards != null ? S.passingYards : S.YDS); row.ptd = num(S.passingTouchdowns != null ? S.passingTouchdowns : S.TD); row.int = num(S.interceptions != null ? S.interceptions : S.INT); row.cmp = num(String(S['completions/passingAttempts'] != null ? S['completions/passingAttempts'] : (S['C/ATT'] || '0')).split('/')[0]); row.patt = num(String(S['completions/passingAttempts'] != null ? S['completions/passingAttempts'] : (S['C/ATT'] || '0/0')).split('/')[1]); }
            if(cat.name === 'rushing'){ row.ratt = num(S.rushingAttempts != null ? S.rushingAttempts : S.CAR); row.rush = num(S.rushingYards != null ? S.rushingYards : S.YDS); row.td += num(S.rushingTouchdowns != null ? S.rushingTouchdowns : S.TD); }
            if(cat.name === 'receiving'){ row.tgt = num(S.receivingTargets != null ? S.receivingTargets : S.TGTS); row.rec = num(S.receptions != null ? S.receptions : S.REC); row.recy = num(S.receivingYards != null ? S.receivingYards : S.YDS); row.long = Math.max(row.long, num(S.longReception != null ? S.longReception : S.LONG)); row.td += num(S.receivingTouchdowns != null ? S.receivingTouchdowns : S.TD); }
            if(cat.name === 'kickReturns' || cat.name === 'puntReturns'){ var tk = Object.keys(S).filter(function(k){ return /touchdown/i.test(k) || k === 'TD'; })[0]; if(tk) row.td += num(S[tk]); }   // 11/17: a return touchdown pays an anytime-TD leg too
          });
        });
      });
      var sp = (js.scoringPlays || []).filter(function(p){ return p.type && /touchdown/i.test(p.type.text || '') || /\bTD\b|touchdown/i.test(p.text || ''); });
      if(sp.length){ var t = sp[0].text || ''; var m = t.match(/^([A-Z][\w.'-]+(?:\s[A-Z][\w.'-]+){0,3}?)\s+\d+\s+(?:Yd|Yard)/i); first = m ? norm(m[1]) : t; }
    } catch(e){}
    return {box: box, first: first};
  }
  function remainingFrac(s){
    if(!s || s.st === 'pre') return 1; if(s.st === 'post') return 0;
    var per = s.period || 1, m = String(s.clock || '0:00').split(':'), secs = (+m[0] || 0)*60 + (+m[1] || 0);
    if(per > 4) return Math.max(0.02, secs/3600);   // overtime: a little time left
    return Math.max(0, ((4 - per)*900 + secs)/3600);
  }
  function statFor(l, b){ return l.m === 'Passing TDs' ? (b.ptd || 0) : l.m === 'Interceptions' ? (b.int || 0) : l.m === 'Completions' ? (b.cmp || 0) : l.m === 'Rush Attempts' ? (b.ratt || 0) : l.m === 'Passing Yards' ? b.pass : l.m === 'Rushing Yards' ? b.rush : l.m === 'Receiving Yards' ? b.recy : l.m === 'Receptions' ? b.rec : l.m === 'Longest Reception' ? b.long : (l.m === 'Anytime TD' || l.m === 'First TD' || l.m === '2+ TD' || l.m === '3+ TD') ? b.td : null; }
  // live chance for one leg; returns {p, status: 'open'|'hit'|'dead'|'pre', now: text}
  function live(l, g, s){
    if(l.u || /^Under /.test(l.m || '')){ var o2 = Object.assign({}, l, {m: l.m.replace(/^Under /, ''), u: 0, p: 1 - l.p, ln: Math.floor(l.ln) + 1}); var r2 = live(o2, g, s);   // under = the other side of the (X+1)+ over
      return {p: 1 - r2.p, status: r2.status === 'hit' ? 'dead' : r2.status === 'dead' ? 'hit' : r2.status, now: r2.now, wait: r2.wait}; }
    var f = remainingFrac(s);
    if(inactive(l, g)) return {p: l.p, status: 'void', now: 'inactive'};
    if(!s || s.st === 'pre') return {p: l.p, status: 'pre', now: ''};
    // 11/17: a leg is settled only when the game is FINAL and the page holds real numbers for it. The end of regulation is not final
    // (overtime), a final with no score or no stat line is "not graded yet" (wait), and a man who did not play is void - never a loss.
    var fin = s.st === 'post'; if(!fin && f <= 0) f = 0.01;
    if(l.gl && (s.sa == null || s.sb == null)) return {p: l.p, status: 'open', now: fin ? 'final score not in yet' : 'score delayed', wait: fin};
    var sa = +(s.sa||0), sb = +(s.sb||0), m = sa - sb, tot = sa + sb;
    if(l.gl){
      var sd = l.gl.k === 'M' ? 12.6 : 12.9;
      if(l.m === 'Moneyline'){ var pt0 = 0, mu = -nppf(1 - l.p)*12.6 * (l.tm === g.a ? 1 : -1); var mm = l.tm === g.a ? m : -m; if(f <= 0) return {p: mm > 0 ? 1 : 0, status: mm > 0 ? 'hit' : 'dead', now: sa + '-' + sb}; return {p: 1 - phi((0 - mm - (l.tm === g.a ? mu : -mu)*f)/(sd*Math.sqrt(f))), status: 'open', now: (l.tm === g.a ? g.a : g.b) + (mm >= 0 ? ' +' : ' ') + mm}; }
      if(l.m === 'Spread'){ var pt = l.ln, mm2 = l.tm === g.a ? m : -m, muS = -pt - nppf(1 - l.p)*12.6; if(f <= 0) return {p: mm2 + pt > 0 ? 1 : 0, status: mm2 + pt > 0 ? 'hit' : 'dead', now: 'final ' + sa + '-' + sb}; return {p: 1 - phi((-pt - mm2 - muS*f)/(sd*Math.sqrt(f))), status: 'open', now: (mm2 >= 0 ? '+' : '') + mm2 + ' now · needs ' + (pt > 0 ? '+' : '') + pt}; }
      if(l.m === 'Total'){ var over = l.gl.side === 'OVER', L = l.ln, muT = L - nppf(1 - (over ? l.p : 1 - l.p))*12.9; var pOver = f <= 0 ? (tot > L ? 1 : 0) : 1 - phi((L - tot - muT*f)/(sd*Math.sqrt(f))); var p = over ? pOver : 1 - pOver; var done = f <= 0 || (over && tot > L); return {p: p, status: done ? (p > 0.5 ? 'hit' : 'dead') : 'open', now: tot + ' pts · line ' + L}; }
    }
    var nk = norm(l.pl);
    if(fin && VOID[nk] === g.gid) return {p: l.p, status: 'void', now: 'did not play'};
    var b = BOX[nk]; var cur = b ? statFor(l, b) : (HAVE[g.gid] && !fin ? 0 : null);   // in play: box loaded and he is not in it = no stats yet. Final: no stat line = not known (he may not have played)
    if(l.m === 'First TD'){ var ft = FIRST[g.gid]; if(ft){ return {p: ft === norm(l.pl) ? 1 : 0, status: ft === norm(l.pl) ? 'hit' : 'dead', now: ft === norm(l.pl) ? 'scored first' : 'first TD gone'}; }
      if(!fin) return {p: l.p, status: 'open', now: 'no TD yet'};
      return HAVE[g.gid] === 'espn' ? {p: 0, status: 'dead', now: 'no TD scored'} : {p: l.p, status: 'open', wait: true, now: 'first TD not in yet'}; }
    if(fin && cur == null) return {p: l.p, status: 'open', wait: true, now: b ? 'not in yet' : (HAVE[g.gid] || (FB[g.gid] && FB[g.gid].box)) ? 'no stat line yet' : 'final stats not in yet'};
    if(l.m === '2+ TD' || l.m === '3+ TD'){ var needT = l.m === '2+ TD' ? 2 : 3; if(cur != null && cur >= needT) return {p: 1, status: 'hit', now: cur + ' TD'}; var lamT = -Math.log(1 - Math.min(0.99, l.p)) * tilt(l, g, s); var left = needT - (cur || 0); var pr = 0; if(f > 0){ var mu = lamT * f; var term = Math.exp(-mu), cum = term; for(var kk = 1; kk < left; kk++){ term *= mu / kk; cum += term; } pr = Math.max(0, 1 - cum); } return {p: f > 0 ? Math.min(0.97, pr) : 0, status: f > 0 ? 'open' : 'dead', now: (cur || 0) + ' TD so far, needs ' + needT}; }
    if(l.m === 'Anytime TD'){ if(cur != null && cur >= 1) return {p: 1, status: 'hit', now: cur + ' TD'}; var lam = -Math.log(1 - Math.min(0.99, l.p)) * tilt(l, g, s); var rz = s.rz && s.poss === l.tm; return {p: f > 0 ? Math.min(0.97, 1 - Math.exp(-lam*f) + (rz ? 0.06 : 0)) : 0, status: f > 0 ? 'open' : 'dead', now: rz ? 'no TD yet · team in the red zone' : 'no TD yet', rz: rz}; }
    if(cur == null){ var fsx = (window.BSLive.status && window.BSLive.status()) || {}; return {p: l.p, status: f > 0 ? 'open' : 'dead', now: fsx.ok === false ? 'score feed down' : (s.st === 'post' ? 'stats not loaded' : 'waiting for stats')}; }
    var L = l.ln;
    if(cur >= L) return {p: 1, status: 'hit', now: cur + ' / ' + L};
    if(f <= 0) return {p: 0, status: 'dead', now: cur + ' / ' + L};
    if(l.m === 'Longest Reception'){ return {p: 1 - Math.pow(1 - Math.min(0.99, l.p), f), status: 'open', now: 'long ' + cur + ' / ' + L}; }
    var mu = (l.proj != null ? l.proj : L) * tilt(l, g, s); var z = nppf(1 - Math.min(0.99, Math.max(0.01, l.p))); var kmin = l.m === 'Passing Yards' ? 0.28 : l.m === 'Rushing Yards' ? 0.45 : l.m === 'Receptions' ? 0.35 : 0.5;   // floor on the spread: a pregame chance near 50% backs out an unrealistically tight sigma
    var sig = Math.abs(z) > 0.05 ? Math.abs((L - 0.5 - mu)/z) : 0; sig = Math.min(Math.max(sig, kmin*mu, 2), 1.2*mu + 5);
    return {p: 1 - phi((L - 0.5 - cur - mu*f)/(sig*Math.sqrt(f))), status: 'open', now: cur + ' / ' + L};
  }
  // game-state tilt for the rest of the game: after halftime a team trailing by 7+ throws more (pass/rec x1.12, rush x0.88); leading by 10+ runs more (rush x1.12, pass/rec x0.9); TD rate follows the team's own scoring tilt
  function tilt(l, g, s){
    if(!s || s.st !== 'in' || (s.period || 1) < 3) return 1;
    var m = (+(s.sa||0)) - (+(s.sb||0)); var mine = l.tm === g.a ? m : -m;
    var pass = l.m === 'Passing Yards' || l.m === 'Receiving Yards' || l.m === 'Receptions' || l.m === 'Longest Reception', rush = l.m === 'Rushing Yards', td = l.m === 'Anytime TD';
    if(mine <= -7){ return pass ? 1.12 : rush ? 0.88 : td ? 1.04 : 1; }
    if(mine >= 10){ return pass ? 0.9 : rush ? 1.12 : td ? 0.96 : 1; }
    return 1;
  }
  // pace: current stat vs the share of the game already played, against the line
  function pace(l, r, s){
    if(l.gl || l.m === 'First TD' || l.m === 'Anytime TD' || l.m === 'Longest Reception' || !s || s.st !== 'in') return '';
    var f = remainingFrac(s), el = 1 - f; if(el < 0.12) return '';
    var cur = +String(r.now).split(' / ')[0].replace(/[^\d.]/g, ''); if(!(cur >= 0)) return '';
    var onp = cur / el; var rel = onp / l.ln;
    return rel >= 1.15 ? '<span class="pace up">ahead of pace</span>' : rel >= 0.9 ? '' : '<span class="pace dn">behind</span>';
  }
  function legText(l){ if(l.gl) return l.pl; return l.pl + ' ' + (l.m === 'First TD' ? 'first TD' : l.m === 'Anytime TD' ? 'anytime TD' : (l.m === '2+ TD' || l.m === '3+ TD') ? l.m : String(l.ms || l.m || '').toLowerCase() + ' ' + ((l.u || /^Under /.test(l.m || '')) ? 'under ' + l.ln : Math.round(l.ln) + '+')); }
  function liked(l){ return l.bp || (l.e >= 0.05 && !l.w) || (l.m === 'Anytime TD' && l.e >= 0.03 && !l.w); }
  function pickScore(l){ return (legSlips(l) ? 400 : 0) + (isStar(l) ? 300 : 0) + (l.bp ? 200 : 0) + (l.e || 0) * 100; }
  // ---- DOM diff: replace only the cards whose HTML changed, keep the rest (and the scroll position) in place ----
  var LASTSCROLL = 0, RENDER_WAIT = null, LASTHTML = {};
  ['scroll', 'touchmove', 'touchstart', 'wheel'].forEach(function(ev){ window.addEventListener(ev, function(){ LASTSCROLL = Date.now(); }, {passive: true}); });
  /* 11/28: a tap is a request, not a scroll. The touch that makes a tap had just set LASTSCROLL, so on a phone every tap that redraws
     without force (open a game, Settled, a slip, a star, a quarter filter) waited out the "never re-render under a finger" second
     before it showed - a mouse click showed at once, and so did every test, which clicked. A click only arrives once the finger is
     up, so it lifts the hold, first, before any tap handler runs. An update that lands while a finger is really moving is still held. */
  window.addEventListener('click', function(){ LASTSCROLL = 0; }, true);
  function applyParts(wrap, parts){
    var want = {}; parts.forEach(function(p){ want[p[0]] = true; });
    wrap.style.minHeight = wrap.offsetHeight + 'px';   // no height collapse mid-swap
    Array.prototype.slice.call(wrap.children).forEach(function(el){ if(!want[el.getAttribute('data-key')]){ el.remove(); delete LASTHTML[el.getAttribute('data-key')]; } });
    var prev = null;
    parts.forEach(function(p){
      var key = p[0], h = p[1]; var el = null;
      for(var i = 0; i < wrap.children.length; i++){ if(wrap.children[i].getAttribute('data-key') === key){ el = wrap.children[i]; break; } }
      if(!el || LASTHTML[key] !== h){
        var tmp = document.createElement('div'); tmp.innerHTML = h; var nel = tmp.firstElementChild; if(!nel) return; nel.setAttribute('data-key', key);
        if(el) wrap.replaceChild(nel, el); else wrap.insertBefore(nel, prev ? prev.nextSibling : wrap.firstChild);
        el = nel; LASTHTML[key] = h;
      } else if(el.previousElementSibling !== prev){ wrap.insertBefore(el, prev ? prev.nextSibling : wrap.firstChild); }
      prev = el;
    });
    requestAnimationFrame(function(){ wrap.style.minHeight = ''; });
  }

  // ---- owner 11/10: sweat rooms - per leg: how many BetSweep users are riding it ("I'm on it") + live reactions. Supabase tables
  // sweat_tails / sweat_reacts (sql/betsweep-sweat.sql, owner-run), polled; signed-out visitors can watch, signing in lets them join.
  var SWC = {}, SWR = {}, SWOPEN = null, SWCH = null, SWMINE = {};
  function swCl(){ var A = window.bsAccount; return A && A.client ? A.client : null; }
  function swWeek(){ return +(D && D.week) || 0; }
  var SWSEQ = 0, SWSHOWN = 0;   // 12/4 (race audit): a timer, the account event and each reaction ask again - an older answer landing last is dropped
  function swLoad(){ var cl = swCl(), w = swWeek(); if(!cl || !w) return; var my = ++SWSEQ;
    // audit 11/10 (privacy): counts and reactions come through two functions that never return who (sweat_counts, sweat_feed); the tables
    // themselves are readable only by a row's owner. The first draft read every row, user id included.
    Promise.all([cl.rpc('sweat_counts', {p_week: w}), cl.rpc('sweat_feed', {p_week: w})]).then(function(rs){
      if(my < SWSHOWN || rs[0].error || rs[1].error) return; SWSHOWN = my; SWC = {}; SWMINE = {}; SWR = {};
      (rs[0].data || []).forEach(function(t){ var c = SWC[t.leg] = SWC[t.leg] || {t: 0, r: 0}; c.t = +t.n || 0; if(t.mine) SWMINE[t.leg] = 1; });
      (rs[1].data || []).forEach(function(r){ var c = SWC[r.leg] = SWC[r.leg] || {t: 0, r: 0}; c.r++; (SWR[r.leg] = SWR[r.leg] || []).push(r); });
      document.querySelectorAll('.swb').forEach(function(b){ b.innerHTML = swLabel(b.getAttribute('data-k')); }); if(SWOPEN) swPaint(); }).catch(function(){}); }
  function swLabel(k){ var c = SWC[k]; return c && (c.t || c.r) ? '🔥' + (c.t ? ' ' + c.t : '') : '💬'; }
  function swChip(k){ return '<button type="button" class="swb" data-k="' + esc(k) + '" title="Sweat room: who\'s riding this leg">' + swLabel(k) + '</button>'; }
  function swPaint(){ var ov = document.getElementById('swov'); if(!ov || !SWOPEN) return; var k = SWOPEN, c = SWC[k] || {t: 0, r: 0}, mine = !!SWMINE[k], cl = swCl(), signed = !!(window.bsAccount && window.bsAccount.user);
    var rec = (SWR[k] || []).slice(0, 40).map(function(r){ var t = new Date(r.at); return '<span title="' + t.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}) + '">' + r.emoji + '</span>'; }).join('');
    var counts = {}; (SWR[k] || []).forEach(function(r){ counts[r.emoji] = (counts[r.emoji] || 0) + 1; });
    ov.querySelector('.swin').innerHTML = '<div class="swh"><b>' + esc(k.split('|')[0]) + '</b><small>' + esc(k.split('|').slice(1).join(' ')) + '+</small><button type="button" class="swx" aria-label="Close">✕</button></div>'
      + '<p class="swn"><b>' + c.t + '</b> ' + (c.t === 1 ? 'person is' : 'people are') + ' riding this leg on BetSweep' + (mine ? ' - including you' : '') + '.</p>'
      + (signed ? '<button type="button" class="swon' + (mine ? ' on' : '') + '">' + (mine ? '✓ I\'m on it' : 'I\'m on it') + '</button>' : '<p class="swn"><button type="button" class="swsign">Sign in</button> to join the sweat.</p>')
      + '<div class="swe">' + ['🔥', '😬', '💀', '🙏', '💰', '😤'].map(function(e){ return '<button type="button" class="swr" data-e="' + e + '"' + (signed ? '' : ' disabled') + '>' + e + (counts[e] ? '<small>' + counts[e] + '</small>' : '') + '</button>'; }).join('') + '</div>'
      + '<div class="swf">' + (rec || '<small>No reactions yet. Be the first.</small>') + '</div>'; }
  function swOpen(k){ SWOPEN = k; var ov = document.getElementById('swov'); if(!ov){ ov = document.createElement('div'); ov.id = 'swov'; ov.innerHTML = '<div class="swin"></div>'; document.body.appendChild(ov);
      ov.addEventListener('click', function(ev){ var t = ev.target; if(t === ov || t.closest('.swx')){ ov.style.display = 'none'; SWOPEN = null; return; }
        var cl = swCl(), w = swWeek(), kk = SWOPEN; if(!cl || !kk) return;
        if(t.closest('.swsign')){ var s = document.querySelector('#bsacct .in'); if(s) s.click(); return; }
        if(t.closest('.swon')){ var me = window.bsAccount.user && window.bsAccount.user.id; if(!me) return;
          (SWMINE[kk] ? cl.from('sweat_tails').delete().eq('week', w).eq('leg', kk).eq('user_id', me) : cl.from('sweat_tails').insert({week: w, leg: kk})).then(function(){ swLoad(); }); return; }
        var rb = t.closest('.swr'); if(rb && !rb.disabled){ rb.disabled = true; setTimeout(function(){ rb.disabled = false; }, 10000);
          cl.from('sweat_reacts').insert({week: w, leg: kk, emoji: rb.getAttribute('data-e')}).then(function(){ swLoad(); }); } }); }
    ov.style.display = 'flex'; swPaint(); swLoad(); }
  function swLive(){ if(SWCH) return; SWCH = setInterval(function(){ if(SWOPEN && !document.hidden) swLoad(); }, 15000); }   // an open room refreshes every 15 s (no realtime feed: it would broadcast whole rows)
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.swb'); if(!b) return; ev.preventDefault(); ev.stopPropagation(); swOpen(b.getAttribute('data-k')); }, true);
  setTimeout(function(){ swLoad(); swLive(); }, 1500); setInterval(swLoad, 60000); document.addEventListener('bs-account', function(){ swLoad(); swLive(); });
  // owner 11/15 9:00 AM (screenshot: Live "legit just actually blank" once DET-NE kicked off): one bad field in a live game's data threw inside
  // render, every redraw threw the same way (the cached summary brought it back on reload), and nothing was ever drawn. Now each live
  // game's Gamecast is drawn on its own (a failure drops only that panel), and any other failure still draws a line saying what broke.
  var RENDER_FAILS = 0;
  function render(force){
    try { renderCore(force); RENDER_FAILS = 0; }
    catch(err){ RENDER_FAILS++; try { console.error('BetSweep live render', err); } catch(e){}
      if(RENDER_FAILS === 1){ try { localStorage.removeItem('bs_live_cache_w' + D.week); } catch(e){} SUMM = {}; try { renderCore(force); RENDER_FAILS = 0; return; } catch(e3){} }
      var u = $('#upd'); if(u) u.textContent = 'Live could not draw this page (' + String(err && err.message || err).slice(0, 120) + '). Tap \u21bb to retry; scores still update.'; }
  }
  function renderCore(force){
    var wrap = $('#lv'); var now = Date.now(); var html = ''; var parts = []; loadSlips();
    var ae = document.activeElement; if(!force && ae && ae.tagName === 'INPUT' && ae.dataset && ae.dataset.sid && wrap.contains(ae)){ if(!RENDER_WAIT){ RENDER_WAIT = setTimeout(function(){ RENDER_WAIT = null; render(); }, 1500); } return; }   // 11/6: never re-render under a cursor - a live update mid-typing wiped the field
    if(!force && Date.now() - LASTSCROLL < 900){ if(!RENDER_WAIT){ RENDER_WAIT = setTimeout(function(){ RENDER_WAIT = null; render(); }, 1000); } return; }   // never re-render under a finger: iOS kills the scroll
    // slips: the builder slip plus anything built or imported on this page, each tracked live as one parlay
    // owner 11/5: "put all of our slips into its own collapsed folder ... call it your slips" - one folder, closed until opened (remembered); a ?slip= link opens it
    var ALLS = allSlips();
    if(FOCUS && !FOCUSED && HUB !== '__slips') HUB = '__slips';   // a ?slip= link opens the slips tab
    HUBK.forEach(function(k){ OPEN[HUBO[k]] = HUB === HUBO[k]; });
    // ---- What changed (owner 11/5): feeds changes.json + price moves, since the last time this card was opened ----
    try {
      var since = CHG_SEEN || new Date(Date.now() - 864e5).toISOString();
      var evs = CHG.filter(function(e){ return e.ts > since; }).sort(function(a, b){ return a.ts < b.ts ? 1 : -1; });
      var co = OPEN.__chg === true;
      var ago = function(ts){ var m = Math.round((Date.now() - Date.parse(ts)) / 6e4); return m < 60 ? m + 'm' : m < 1440 ? Math.round(m / 60) + 'h' : Math.round(m / 1440) + 'd'; };
      var ico = {injury: '🩹', inactive: '⛔', weather: '🌦', news: '📰', move: '📈'};
      var lst = evs.slice(0, 40).map(function(e){ var mine = e.pl && MYPL[String(e.pl).toLowerCase()];
        return '<li class="' + (mine ? 'mine' : '') + '"><span class="ic">' + (ico[e.k] || '•') + '</span><span class="tx">' + (e.u ? '<a href="' + esc(e.u) + '" target="_blank" rel="noopener">' + esc(e.t) + '</a>' : esc(e.t).replace(/ -&gt; /g, ' → ')) + (mine ? ' <b class="chip slip">your leg</b>' : '') + '</span><small>' + ago(e.ts) + '</small></li>'; }).join('');
      parts.push(['__chg', '<section class="lg2 fingrp chggrp' + (co ? ' open' : '') + '"><button type="button" class="ghd2 fin" data-g="__chg" aria-expanded="' + co + '"><span class="t">What changed<small>' + (evs.length ? evs.length + ' update' + (evs.length === 1 ? '' : 's') + ' since ' + (CHG_SEEN ? 'you last looked (' + ago(CHG_SEEN) + ' ago)' : 'yesterday') : 'nothing new since ' + (CHG_SEEN ? ago(CHG_SEEN) + ' ago' : 'yesterday')) + '</small></span><span class="tog">' + (evs.length ? '<b class="chgn">' + evs.length + '</b>' : '') + '<i class="car">' + (co ? '▴' : '▾') + '</i></span></button>' +
        (co ? '<div class="finin"><ul class="chg">' + (lst || '<li class="none">Injuries, inactives, weather, line moves and player news show up here as they happen.</li>') + '</ul></div>' : '') + '</section>']);
    } catch(e){}
    if(ALLS.length){
      var cards = ALLS.map(function(sl){ return slipCard(sl); }), nc = 0, nd2 = 0, chances = [];
      if(SLDIRTY){ SLDIRTY = false; saveSlips(); }
      var cOpen = [], cSet = [], sW = 0, sL = 0, sV = 0; ALLS.forEach(function(sl, i){ if(sl.res && !sl.builder){ cSet.push(cards[i]); if(sl.res === 'W') sW++; else if(sl.res === 'L') sL++; else sV++; } else cOpen.push(cards[i]); });
      var so2 = OPEN.__setl === true, setl = cSet.length ? '<button type="button" class="setlh" data-setl="1" aria-expanded="' + so2 + '"><span>Settled<small>' + [sW ? '<b class="w">' + sW + ' cashed</b>' : '', sL ? sL + ' dead' : '', sV ? sV + ' void' : ''].filter(Boolean).join(' · ') + '</small></span><i class="car">' + (so2 ? '▴' : '▾') + '</i></button>' + (so2 ? cSet.join('') : '') : '';
      /* owner 11/27 8:31 PM ("I love all 8": share your winner) and 11/28 1:29 AM ("make sure all 8 ... are finished"): since decided slips fold
         away under Settled the moment they are graded, a cashed slip's "Share the win" button was out of sight. The newest two winners
         now have a line of their own above the fold - the price it cashed at and the button - whenever the fold is shut. */
      var winLines = (!so2 && sW) ? ALLS.filter(function(sl){ return sl.res === 'W' && !sl.builder && slipLegs(sl).length; }).sort(function(a, b){ return (+b.resAt || 0) - (+a.resAt || 0); }).slice(0, 2).map(function(sl){
        var wl = slipLegs(sl), pr = sl.odds || amer(wl.reduce(function(a, l){ return a * dec(l.o); }, 1)), nm = String(sl.name || '').trim();
        return '<div class="winline"><span><b>Cashed ' + esc(am(pr)) + '</b><small>' + esc((nm ? nm + ' \u00b7 ' : '') + wl.length + (wl.length === 1 ? ' leg' : ' legs')) + '</small></span><button type="button" class="rfr winshare" data-sid="' + esc(sl.id) + '">Share the win</button></div>'; }).join('') : '', winStrip = winLines ? '<div class="winstrip">' + winLines + '</div>' : '';   /* no empty box when a winner's legs are not in this week's data */
      var noOpen = (!cOpen.length && cSet.length) ? '<p class="setln">No open slips. ' + (cSet.length === 1 ? 'Your saved slip is' : 'All ' + cSet.length + ' saved slips are') + ' settled.</p>' : '';
      var ngr = 0; cards.forEach(function(h){ if(/class="scp cashed"/.test(h)) nc++; else if(/class="scp dead"/.test(h)) nd2++; else if(/class="scp wait"/.test(h)) ngr++; else { var m = h.match(/class="scp "><b>(\d+)%/); if(m) chances.push(+m[1]); } });
      var yo = ('__slips' in OPEN) ? OPEN.__slips : !!FOCUS;
      var sum = ALLS.length + ' slip' + (ALLS.length === 1 ? '' : 's') + (nc ? ' · ' + nc + ' cashed' : '') + (nd2 ? ' · ' + nd2 + ' dead' : '') + (ngr ? ' · ' + ngr + ' being graded' : '') + (chances.length ? ' · ' + chances.length + ' alive' : '');
      parts.push(['__slips', '<section class="lg2 fingrp slipsgrp' + (yo ? ' open' : '') + '"><button type="button" class="ghd2 fin" data-g="__slips" aria-expanded="' + yo + '"><span class="t">Your slips<small>' + sum + '</small></span><span class="tog">' + (chances.length ? 'best ' + Math.max.apply(null, chances) + '% to cash' : '') + '<i class="car">' + (yo ? '▴' : '▾') + '</i></span></button>' + (yo ? '<div class="finin">' + overlapNote(ALLS.filter(function(sl){ return !sl.res || sl.builder; })) + noOpen + cOpen.join('') + winStrip + setl + '</div>' : '') + '</section>']);
    }
    /* 12/1 (roadmap item 3): slips saved with another sport's legs live in their own device list (sport_slip.py keep(): bs_xslips), not in the
       week's saved slips. A slip like that with an NFL leg is listed here: its NFL legs are read by this page's own tracker, the others show
       their result once graded and link to that sport's Live page. Nothing is written back - My BetSweep grades it for the record. */
    try { var MX = JSON.parse(localStorage.getItem('bs_xslips') || '[]'); MX = (Array.isArray(MX) ? MX : []).filter(function(sx){ var Lx = sx.legs || []; return Lx.some(function(l){ return l.sp === 'nfl'; }) && !Lx.every(function(l){ return l.r; }) && (!sx.w || +sx.w === +D.week); });   /* this week's only: an older one is My BetSweep's to grade */
      if(MX.length){ var XT = {nba: 'NBA', cfb: 'CFB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS'};
        var mh = MX.slice().reverse().map(function(sx){ var nk = (sx.legs || []).filter(function(l){ return l.sp === 'nfl' && l.k; }).map(function(l){ return l.k; }), rs = resolveSlip({keys: nk}), byk = {}; nk.forEach(function(k, j){ byk[k] = rs[j]; });
          var nin = 0, dead = false, rows = (sx.legs || []).map(function(l){ var st = '', tx = '';
            if(l.r){ st = l.r === 'HIT' ? 'hit' : l.r === 'MISS' ? 'dead' : ''; tx = esc(l.a || (l.r === 'VOID' ? 'void' : l.r === 'PUSH' ? 'push' : '')); }
            else if(l.sp === 'nfl'){ var ll = byk[l.k]; if(ll){ var rr = live(ll, games[ll.g], STATE[ll.g] || {st: 'pre'}); st = rr.status === 'hit' ? 'hit' : rr.status === 'dead' ? 'dead' : '';
                tx = rr.status === 'void' ? 'inactive: void' : rr.wait ? 'final, not graded yet' : rr.status === 'pre' ? 'not started' : esc(rr.now || ''); } else tx = 'not on this week\'s page'; }
            else tx = '<a href="/' + esc(l.sp) + '/live/">' + esc(XT[l.sp] || l.sp) + ' Live</a>';
            if(st === 'hit') nin++; if(st === 'dead') dead = true;
            return '<tr class="' + st + '"><td class="st">' + (st === 'hit' ? '\u2713' : st === 'dead' ? '\u2717' : '\u00b7') + '</td><td class="who"><b>' + esc(l.n) + ' ' + esc(l.l || '') + '</b><small>' + esc(l.sp === 'nfl' ? 'NFL' : (XT[l.sp] || '')) + (tx ? ' \u00b7 ' + tx : '') + '</small></td></tr>'; }).join('');
          return '<div class="mxs' + (dead ? ' dead' : '') + '"><div class="mxt"><b>' + esc(sx.name || 'Slip') + '</b><span>' + (dead ? 'Dead' : nin + ' of ' + (sx.legs || []).length + ' in') + '</span></div><table class="mxl">' + rows + '</table></div>'; }).join('');
        parts.push(['__mixed', '<section class="lg2 fingrp mixgrp open"><div class="mxh">Mixed slips<small>' + MX.length + ' with legs from another sport</small></div>' + mh + '<p class="mxn">Graded for the record on <a href="/me/#xslips">My BetSweep</a> once every game is final.</p></section>']); }
    } catch(e){}
    // week log: the legs you pinned or carried in your slip, as they resolve - copy or download it after the games
    var mine = legs.concat(D.extra || []).filter(function(l){ return isStar(l) || legSlips(l); });
    if(mine.length){
      var mr = mine.map(function(l){ var g = games[l.g], s = STATE[l.g] || {st:'pre'}; return {l: l, r: live(l, g, s), s: s}; });
      var w = mr.filter(function(x){ return x.r.status === 'hit'; }).length, lz = mr.filter(function(x){ return x.r.status === 'dead'; }).length;
      var nvd = mr.filter(function(x){ return x.r.status === 'void'; }).length, nwt = mr.filter(function(x){ return x.r.wait; }).length, op = mr.length - w - lz - nvd - nwt;   // 11/17: void and not-graded-yet legs are neither open nor lost
      mr.forEach(function(x){ if(x.r.wait && x.s.st === 'post') NEEDSUM[x.l.g] = 1; });
      var units = mr.reduce(function(a, x){ return a + (x.r.status === 'hit' ? (x.l.o > 0 ? x.l.o / 100 : 100 / -x.l.o) : x.r.status === 'dead' ? -1 : 0); }, 0);
      var lrow = function(x){ var l = x.l, r = x.r; return '<tr class="' + (r.status === 'hit' ? 'hit' : r.status === 'dead' ? 'dead' : '') + '"><td class="st">' + (r.status === 'hit' ? '✓' : r.status === 'dead' ? '✗' : '·') + '</td><td class="who"><b>' + esc(legText(l)) + '</b> ' + verdictChip(l, r) + '<small>' + esc(matchup(l.g)) + ' · FD ' + am(l.o) + ' · model ' + pc(l.p) + (legSlips(l) ? ' · ' + legSlips(l).map(function(id){ var sx = slipById(id); return sx ? sx.name : id; }).join(', ') : '') + '</small></td><td class="now"><b>' + esc(r.now || (x.s.st === 'pre' ? 'not started' : '')) + '</b></td><td class="pr"><b class="' + (r.status === 'hit' ? 'up' : r.status === 'dead' ? 'dn' : '') + '">' + (r.status === 'hit' ? 'WIN' : r.status === 'dead' ? 'LOSS' : r.status === 'void' ? 'VOID' : r.wait ? '–' : pc(r.p)) + '</b></td></tr>'; };
      // owner 11/5: separate folders for live, not started, won and lost legs; My week itself starts folded
      var srt = function(a, b){ return (a.l.g > b.l.g ? 1 : a.l.g < b.l.g ? -1 : 0) || (b.r.p - a.r.p); };
      var FOLD = [['live', 'Live', function(x){ return x.r.status !== 'hit' && x.r.status !== 'dead' && x.r.status !== 'void' && x.s.st === 'in'; }, true],
                  ['pre', 'Not started', function(x){ return x.r.status !== 'hit' && x.r.status !== 'dead' && x.r.status !== 'void' && !x.r.wait && x.s.st !== 'in'; }, false],
                  ['wait', 'Final, not graded yet', function(x){ return !!x.r.wait; }, true],
                  ['won', 'Won', function(x){ return x.r.status === 'hit'; }, false],
                  ['lost', 'Lost', function(x){ return x.r.status === 'dead'; }, false],
                  ['void', 'Void (inactive or did not play)', function(x){ return x.r.status === 'void'; }, false]];
      var lrows = FOLD.map(function(f){ var xs = mr.filter(f[2]).sort(srt); if(!xs.length) return ''; var key = '__log|' + f[0], ov = (key in OPEN) ? OPEN[key] : f[3];
        return '<h4 class="subtog' + (f[0] === 'live' ? ' hot' : '') + '" data-g="' + key + '" aria-expanded="' + ov + '">' + f[1] + ' · ' + xs.length + '<i>' + (ov ? '▴' : '▾') + '</i></h4>' + (ov ? '<table class="lvt">' + xs.map(lrow).join('') + '</table>' : ''); }).join('');
      parts.push(['log', '<section class="lg2 logcard' + (OPEN.__log === true ? ' open' : '') + '"><button type="button" class="ghd2" data-g="__log" aria-expanded="' + (OPEN.__log === true) + '"><span class="t">My week<small>' + mine.length + ' legs you pinned or slipped</small></span><span class="mid"><b>' + w + '–' + lz + '</b><small>' + (op ? op + ' still open · ' : '') + (nwt ? nwt + ' not graded yet · ' : '') + (units >= 0 ? '+' : '') + units.toFixed(2) + 'u at 1u each</small></span><span class="tog"><i class="car">' + (OPEN.__log === true ? '▴' : '▾') + '</i></span></button>' +
        (OPEN.__log === true ? '<div class="logbar"><button type="button" class="rfr" id="logshare">Share my week</button><button type="button" class="rfr" id="logcopy">Copy as text</button><button type="button" class="rfr" id="logcsv">Download CSV</button><span>Pin a leg (☆) or add it to your slip and it shows up here; results fill in as the games end.</span></div>' + lrows : '') + '</section>']);
      // owner 11/5 "a season ledger": keep this week's settled legs (synced to the account like slips) so My season can total every week
      try { var lk = 'bs_log_w' + D.week, prevLog = localStorage.getItem(lk), prevBy = {};
        try { (JSON.parse(prevLog || '[]') || []).forEach(function(r){ prevBy[r[0] + '|' + r[1] + '|' + r[2]] = r; }); } catch(e){}
        var lw = []; mr.forEach(function(x){ if(x.r.status === 'hit' || x.r.status === 'dead') lw.push([x.l.pl, x.l.m, x.l.ln, x.l.o, x.r.status === 'hit' ? 1 : 0]);
          else if(x.r.wait){ var pr0 = prevBy[x.l.pl + '|' + x.l.m + '|' + x.l.ln]; if(pr0) lw.push(pr0); } });
        var nl = JSON.stringify(lw); if(lw.length && prevLog !== nl) localStorage.setItem(lk, nl);
        // owner 11/6 "your own closing-line value": every tracked leg's price at tracking time, compared with FanDuel's last pre-kickoff price
        var ck = 'bs_clv_w' + D.week, cv = {}; try { cv = JSON.parse(localStorage.getItem(ck) || '{}') || {}; } catch(e){ cv = {}; }
        var chg = false; mr.forEach(function(x){ var l = x.l; if(l.gl || /^Under /.test(l.m) || l.o == null) return; var k = (l.pl + '|' + l.m + '|' + (Math.round(l.ln || 1) === +l.ln ? Math.round(l.ln || 1) : l.ln)).toLowerCase(); if(!(k in cv)){ cv[k] = +l.o; chg = true; } });
        if(chg) localStorage.setItem(ck, JSON.stringify(cv)); } catch(e){}
      window.__BSLOGT = mr.map(function(x){ return legText(x.l); });
      window.__BSLOG = mr.map(function(x){ var l = x.l, r = x.r; return [D.week, l.g, l.pl, l.m, l.ln, l.o, Math.round(l.p * 1000) / 10, r.status === 'hit' ? 'WIN' : r.status === 'dead' ? 'LOSS' : r.status === 'void' ? 'VOID' : r.wait ? 'NOT GRADED' : 'OPEN', r.now || '', (legSlips(l) || []).map(function(id){ var sx = slipById(id); return sx ? sx.name : id; }).join('; ')]; });
    }
    // ---- My season (owner 11/5): every saved week's settled legs (bs_log_w*), 1u each ----
    try {
      var SW = []; for(var si = 0; si < localStorage.length; si++){ var sk = localStorage.key(si); var mw = /^bs_log_w(\d+)$/.exec(sk || ''); if(mw){ try { (JSON.parse(localStorage.getItem(sk)) || []).forEach(function(r){ SW.push({w: +mw[1], pl: r[0], m: r[1], o: +r[3], h: r[4]}); }); } catch(e){} } }
      if(SW.length){
        var u1 = function(x){ return x.h ? (x.o > 0 ? x.o / 100 : 100 / -x.o) : -1; };
        var agg = function(xs){ var w = 0, u = 0; xs.forEach(function(x){ w += x.h; u += u1(x); }); return {n: xs.length, w: w, u: u, roi: xs.length ? u / xs.length : 0}; };
        var tot = agg(SW), wks = {}, mks = {}, bands = {};
        var band = function(o){ return o <= -200 ? '-200 or shorter' : o < -110 ? '-199 to -111' : o <= 110 ? '-110 to +110' : o <= 250 ? '+111 to +250' : '+251 and longer'; };
        SW.forEach(function(x){ (wks[x.w] = wks[x.w] || []).push(x); (mks[x.m] = mks[x.m] || []).push(x); (bands[band(x.o)] = bands[band(x.o)] || []).push(x); });
        var row = function(lab, a){ return '<tr><td class="lb"><b>' + esc(lab) + '</b></td><td>' + a.w + '–' + (a.n - a.w) + '</td><td>' + Math.round(a.w / a.n * 100) + '%</td><td class="' + (a.u >= 0 ? 'up' : 'dn') + '"><b>' + (a.u >= 0 ? '+' : '') + a.u.toFixed(2) + 'u</b></td><td>' + (a.roi >= 0 ? '+' : '') + Math.round(a.roi * 100) + '%</td></tr>'; };
        var tbl = function(title, obj, order_){ var ks = order_ || Object.keys(obj).sort(function(a, b){ return obj[b].length - obj[a].length; }); return '<h4 class="sh">' + title + '</h4><table class="ssn"><tr class="hd"><td></td><td>W–L</td><td>Hit</td><td>Units</td><td>ROI</td></tr>' + ks.filter(function(k){ return obj[k]; }).map(function(k){ return row(k, agg(obj[k])); }).join('') + '</table>'; };
        var so = OPEN.__season === true;
        var clvTxt = ''; try { var cl = clvSummary(); if(cl && cl.n) clvTxt = '<div class="logbar"><span><b>Closing-line value:</b> ' + cl.beat + ' of ' + cl.n + ' legs you tracked got a better price than FanDuel\'s last pre-kickoff price (avg ' + (cl.avg >= 0 ? '+' : '') + cl.avg.toFixed(1) + ' implied pts). Beating the close more often than not is the clearest sign of real edge.</span></div>'; } catch(e){}
        parts.push(['season', '<section class="lg2 logcard seasoncard' + (so ? ' open' : '') + '"><button type="button" class="ghd2" data-g="__season" aria-expanded="' + so + '"><span class="t">My season<small>' + Object.keys(wks).length + ' week' + (Object.keys(wks).length === 1 ? '' : 's') + ' · ' + tot.n + ' settled legs</small></span><span class="mid"><b>' + tot.w + '–' + (tot.n - tot.w) + '</b><small>' + (tot.u >= 0 ? '+' : '') + tot.u.toFixed(2) + 'u · ROI ' + (tot.roi >= 0 ? '+' : '') + Math.round(tot.roi * 100) + '%</small></span><span class="tog"><i class="car">' + (so ? '▴' : '▾') + '</i></span></button>' +
          (so ? clvTxt + (FIXED ? '<div class="logbar"><span><b>' + FIXED + ' saved result' + (FIXED === 1 ? ' was' : 's were') + ' corrected</b> from the final box scores of earlier weeks. This page used to mark a leg lost when it had no numbers for it.</span></div>' : '') + '<div class="logbar"><span>Every leg you pinned or slipped, once it settled, at 1 unit each at the price when it was tracked. Saved per week and synced to your account when signed in.</span></div>' +
            tbl('By week', (function(){ var o = {}; Object.keys(wks).sort(function(a, b){ return b - a; }).forEach(function(k){ o['Week ' + k] = wks[k]; }); return o; })(), Object.keys(wks).sort(function(a, b){ return b - a; }).map(function(k){ return 'Week ' + k; })) +
            tbl('By market', mks) + tbl('By price', bands, ['-200 or shorter', '-199 to -111', '-110 to +110', '+111 to +250', '+251 and longer']) : '') + '</section>']);
      }
    } catch(e){}
    try {
      var hp = parts.filter(function(p){ return HUBK.indexOf(p[0]) >= 0; });
      // 11/17: with no slips, no pinned legs and nothing new the hub was a box holding one tab that said "nothing new" - it pushed the game down the screen
      if(hp.length === 1 && hp[0][0] === '__chg' && !/class="chgn"/.test(hp[0][1]) && HUB !== '__chg'){ parts = parts.filter(function(p){ return p[0] !== '__chg'; }); hp = []; }
      if(hp.length){
        var hsum = function(k, h){ var m;
          if(k === '__chg'){ m = h.match(/class="chgn">(\d+)</); return m ? m[1] + ' new' : 'nothing new'; }
          if(k === '__slips'){ m = h.match(/<span class="tog">([^<]+)</); var n = h.match(/<span class="t">Your slips<small>(\d+) slip/); return m ? m[1] : (n ? n[1] + ' slip' + (n[1] === '1' ? '' : 's') : ''); }
          m = h.match(/<span class="mid"><b>([^<]+)<\/b>/); return m ? m[1] : ''; };
        var act = hp.filter(function(p){ return HUBO[p[0]] === HUB; })[0];
        var tabs = hp.map(function(p){ var on = HUBO[p[0]] === HUB; return '<button type="button" class="hubb' + (on ? ' on' : '') + (p[0] === '__chg' && /class="chgn"/.test(p[1]) ? ' new' : '') + '" data-hub="' + HUBO[p[0]] + '" aria-pressed="' + on + '"><b>' + HUBN[p[0]] + '</b><small>' + esc(hsum(p[0], p[1])) + '</small></button>'; }).join('');
        parts = parts.filter(function(p){ return HUBK.indexOf(p[0]) < 0; });
        parts.unshift(['__hub', '<section class="lg2 hub' + (act ? ' open' : '') + '"><div class="hubt" role="tablist">' + tabs + '</div>' + (act ? '<div class="hubp">' + act[1] + '</div>' : '') + '</section>']);
      }
    } catch(e){}
    var liveG = order.filter(function(gid){ var s = STATE[gid]; return s && s.st === 'in'; });
    var preG = order.filter(function(gid){ var s = STATE[gid]; return !s || s.st === 'pre'; });
    var doneG = order.filter(function(gid){ var s = STATE[gid]; return s && s.st === 'post'; });
    /* 11/28 (owner: "Yes all of them" - your team on Boards, Live and News): the reader's team (bs_fav, chosen on Today or My BetSweep,
       kept on this device) has its game first among the live ones, the ones to come and the finals; while another game is live its
       game is not folded into "Later this week"; its header says "Your team" and its chip comes first. No game this week: no change. */
    var favT = ''; try { favT = localStorage.getItem('bs_fav') || ''; } catch(e){}
    var favG = function(gid){ var g = games[gid]; return !!favT && !!g && (g.a === favT || g.b === favT); }, favFirst = function(a){ return a.filter(favG).concat(a.filter(function(x){ return !favG(x); })); };
    liveG = favFirst(liveG); preG = favFirst(preG); doneG = favFirst(doneG);
    var seq = liveG.concat(preG).concat(doneG);
    if(!liveG.length){
      if(preG.length){ var nxt = games[preG.slice().sort(function(x, y){ return (games[x].ko || 0) - (games[y].ko || 0); })[0]];
        parts.push(['bar', '<div class="lvbar"><span>No game in progress · next kickoff <b>' + esc(nxt.kick) + '</b> (<a href="#lv-' + nxt.gid + '">' + nxt.a + '·' + nxt.b + '</a>) · the watch list in each game is what the model likes going in</span></div>']); }
      else {   // 11/17: every game is final - this used to promise a watch list "below" that was not there
        var nx = D.next;
        parts.push(['bar', '<div class="lvbar lvdone"><span><b>Week ' + D.week + ' is finished.</b> Every game is final' + (nx ? ' · next kickoff <b>' + esc(nx.kick) + '</b> (' + esc(nx.a) + ' at ' + esc(nx.h) + ')' : '') + '</span><span class="lvgo"><a href="/results/">How the week graded</a><a href="/me/">Your slips and record</a></span></div>']); } }
    /* owner 11/29 1:57 PM: "On the live page can we have a banner or flag when there's a team in the red zone?" - ESPN's situation says
       so (live.py: rz, with the team that has the ball and the down & distance). A strip at the top names every game with a team inside
       the 20 (a tap goes to that game) and the game's own card carries a red banner over its header. */
    var RZG = liveG.filter(function(gid){ var s = STATE[gid]; return s && s.st === 'in' && s.rz; });
    if(false && RZG.length) parts.push(['rz', '<div class="lvrz" role="status"><b>Red zone</b>' + RZG.map(function(gid){ var g = games[gid], s = STATE[gid], ps = s.poss || '';
      return '<a href="#lv-' + gid + '">' + (ps ? badge(ps, ps === g.a ? g.ca : g.cb) : esc(g.a + '·' + g.b)) + (s.dd ? '<small>' + esc(s.dd) + '</small>' : '') + '</a>'; }).join('') + '</div>']);
    var FIN = [], UP = [];
    seq.forEach(function(gid){
      var g = games[gid], s = STATE[gid] || {st:'pre'}; var f = remainingFrac(s);
      var gl = legs.filter(function(l){ return l.g === gid; });
      if(mode !== 'all'){   // picks view: your slip + pinned + best-parlay legs, then the clearest clean edges up to 8 rows, one line per player-market
        var keep = gl.filter(function(l){ return legSlips(l) || isStar(l) || l.bp; });
        var rest = gl.filter(function(l){ return keep.indexOf(l) < 0 && !l.w && (l.e || 0) > 0; }).sort(function(a, b){ return (liked(b) ? 1 : 0) - (liked(a) ? 1 : 0) || (b.e - a.e); });
        var seenPM = {}; keep.forEach(function(l){ seenPM[l.pl + '|' + l.m] = true; });
        rest.forEach(function(l){ var pm = l.pl + '|' + l.m; if(keep.length < 8 && !seenPM[pm]){ keep.push(l); seenPM[pm] = true; } });
        var OTHER = gl.filter(function(l){ return keep.indexOf(l) < 0; });
        gl = keep;
      } else var OTHER = [];
      var TFv = null;   // owner 11/8: team buttons removed from game cards (box score keeps its own); every list shows both teams
      if(TFv){ var byT = function(l){ return l.tm === TFv || (l.gl && l.m === 'Total'); }; gl = gl.filter(byT); OTHER = OTHER.filter(byT); }
      var rows = gl.map(function(l){ var r = live(l, g, s); return {l: l, r: r}; });
      var open = rows.filter(function(x){ return x.r.status === 'open' || x.r.status === 'pre'; }).sort(function(a, b){ var sa_ = isStar(a.l) ? 1 : 0, sb_ = isStar(b.l) ? 1 : 0; return (sb_ - sa_) || (b.r.p - a.r.p); });
      var hit = rows.filter(function(x){ return x.r.status === 'hit'; }), dead = rows.filter(function(x){ return x.r.status === 'dead'; }), voided = rows.filter(function(x){ return x.r.status === 'void'; });
      var isOpen = (gid in OPEN) ? OPEN[gid] : false;   // owner 11/8: every game starts collapsed, live ones too
      if(isOpen && s.st === 'post' && open.length) NEEDSUM[gid] = 1;   // an open card of a final with legs it cannot grade: ask ESPN for that one box score
      var hx = sides(g, s);
      // owner 11/29 3:56 PM: "a marker on the live page of when a team has possession. Maybe a little football next to their logo." (ESPN's situation.possession, live.py `poss`)
      // 11/29 6:07 PM ("It should be all games that have a football next to the logo of the team that has possession"): ESPN's scoreboard
      // leaves possession out between plays, after a score and on kickoffs - the last team it named for this game (POSS) stands until it names
      // another; not at halftime, and the team that ran the last play when it never named one
      var pw = s.st === 'in' ? (s.poss || POSS[gid] || s.lpt || '') : ''; if(s.st === 'in' && s.poss) POSS[gid] = s.poss; if(/half/i.test(s.det || '')) pw = '';
      var pball = function(t){ return pw && pw === t ? '<i class="pball" role="img" aria-label="' + esc(t) + ' has the ball" title="' + esc(t) + ' has the ball"></i>' : ''; };
      var rzN = s.st === 'in' && s.rz ? rows.filter(function(x){ return x.r.status === 'open' && x.r.rz; }).length : 0;
      var rzb = s.st === 'in' && s.rz ? '<div class="rzban" role="status"><span class="rzf" aria-hidden="true"></span><b>' + (s.poss ? esc(s.poss) + ' in the red zone' : 'Red zone') + '</b>' + (s.dd ? '<small>' + esc(s.dd) + '</small>' : '') + (rzN ? '<em>' + rzN + (rzN === 1 ? ' TD leg' : ' TD legs') + ' live</em>' : '') + '</div>' : '';
      var head = rzb + '<button type="button" class="ghd2 wash" style="--wa:' + hx.l.c[0] + ';--wb:' + hx.r.c[0] + '" data-g="' + gid + '" aria-expanded="' + isOpen + '">' + (g.info && g.info.wxk && s.st !== 'post' ? '<i class="wxfx ' + g.info.wxk + '" aria-hidden="true"></i>' : '') + '<span class="t">' + badge(hx.l.t, hx.l.c) + pball(hx.l.t) + hx.l.t + '<small>' + esc(hx.l.n) + '</small></span><span class="mid"><b' + (s.st === 'pre' ? ' class="vs"' : '') + '>' + (s.st === 'pre' ? '<i>' + (hx.sw || hx.ah ? '@' : 'vs') + '</i>' : (hx.l.s != null ? hx.l.s : '–') + '<i>–</i>' + (hx.r.s != null ? hx.r.s : '–')) + '</b><small>' + (s.st === 'in' ? '<span class="lvtag">Live</span> · ' + esc(s.det || '') : s.st === 'post' ? 'Final' : esc(g.kick)) + '</small></span><span class="t r"><small>' + esc(hx.r.n) + '</small>' + hx.r.t + pball(hx.r.t) + badge(hx.r.t, hx.r.c) + '</span><span class="mdl">' + modelLine(g, s.st) + '</span>' +
        '<span class="tog">' + (favG(gid) ? '<span class="togt"><b class="bsfavt">Your team</b>' : '') + (s.st === 'in' ? open.length + ' open · ' + hit.length + ' hit' : s.st === 'pre' ? open.length + ' on the watch list' : hit.length + ' hit · ' + dead.length + ' gone' + (open.length ? ' · ' + open.length + ' not graded yet' : '')) + (favG(gid) ? '</span>' : '') + '<i class="car">' + (isOpen ? '▴' : '▾') + '</i></span></button>';
      var sit = s.st === 'in' ? '<div class="sit">' + (s.poss ? '<b>' + esc(s.poss) + ' ball</b>' + (s.dd ? ', ' + esc(s.dd) : '') + ' · ' : '') + Math.round(f*100) + '% of regulation left' + (s.last ? ' · last: ' + esc(s.last) : '') + (BOX && Object.keys(BOX).length ? '' : ' · box score loading…') + '</div>' : '';
      var tr = function(x){ var l = x.l, r = x.r; var d = r.p - l.p; var k = legKey(l), sk = starKey(l), ins = legSlips(l); var cls = (r.status === 'hit' ? 'hit' : r.status === 'dead' ? 'dead' : '') + (FLASH[k] ? ' flash' : '') + (STARS[sk] ? ' starred' : '');
        var chips = verdictChip(l, r) + (r.status === 'hit' ? '<span class="chip hit">Hit</span>' : r.status === 'void' ? '<span class="chip">Void</span>' : '') + (ins ? '<span class="chip slip">' + (ins.length > 1 ? ins.length + ' slips' : esc((slipById(ins[0]) || {name: 'slip'}).name)) + '</span>' : '') + (l.bp ? '<span class="chip bp">Best parlay</span>' : '') + (r.rz ? '<span class="chip rz">Red zone</span>' : '') + (l.w ? '<span class="chip warn" title="' + esc(l.w) + '">⚠</span>' : '') + pace(l, r, s) + (l.gl ? '' : swChip(k));
        var prog = (!l.gl && r.status === 'open' && /\//.test(r.now)) ? '<div class="bar' + (r.p >= 0.5 ? ' ok' : '') + '"><i style="width:' + Math.min(100, Math.round(100*(+r.now.split(' / ')[0].replace(/[^\d.]/g,'') || 0)/l.ln)) + '%"></i></div>' : '';
        return '<tr class="' + cls + '" data-k="' + esc(k) + '"><td class="st"><button type="button" class="star" data-k="' + esc(sk) + '" title="' + (STARS[sk] ? 'Unpin' : 'Pin to the top') + '">' + (STARS[sk] ? '★' : '☆') + '</button><button type="button" class="add' + (ins ? ' in' : '') + '" data-k="' + esc(k) + '" data-gm="' + esc(l.g) + '" title="Add to a slip">+</button></td><td class="who"><b>' + esc(legText(l)) + chips + '</b><small>' + esc(l.tm) + ' · ' + (l.src === 'cons' ? 'mkt ' : 'FD ') + am(l.o) + ' · model ' + pc(l.p) + '</small></td>' +
          '<td class="now"><b>' + esc(r.now || (s.st === 'pre' ? '' : '—')) + '</b>' + prog + '</td>' +
          (r.status === 'void' || r.wait ? '<td class="pr"><b>–</b><small>' + (r.status === 'void' ? 'void' : 'not graded') + '</small></td></tr>' : '<td class="pr"><b class="' + (r.status === 'hit' ? 'up' : r.status === 'dead' ? 'dn' : (d >= 0 ? 'up' : '')) + '">' + (s.st === 'pre' ? pc(l.p) : pc(r.p)) + '</b><small>' + (s.st === 'pre' ? 'pregame' : r.status === 'hit' ? 'cashed' : r.status === 'dead' ? 'gone' : (Math.round(d*100) ? (d >= 0 ? '▲' : '▼') + Math.abs(Math.round(d*100)) + ' since kickoff' : 'from here')) + '</small>' + (s.st === 'in' && r.status === 'open' && r.p > 0.02 && r.p < 0.98 ? '<i class="fair" title="Our fair live price for this leg from here. If FanDuel\'s live price pays more than this, the live bet has value by our numbers.">fair ' + fairAm(r.p) + '</i>' : '') + '</td></tr>'); };
      var body = '';
      var subOpen = function(k, def){ return (k in OPEN) ? OPEN[k] : def; };
      var otherBlock = function(){ if(!OTHER.length) return ''; var otv = subOpen(gid + '|other', false);   // owner 11/5: "Make an other legs folder under already hit"
        var h = '<h4 class="subtog" data-g="' + gid + '|other" aria-expanded="' + otv + '">Other legs · ' + OTHER.length + '<i>' + (otv ? '▴' : '▾') + '</i></h4>';
        if(otv){ var orows = OTHER.map(function(l){ return {l: l, r: live(l, g, s)}; }).sort(function(a, b){ var ra = a.r.status === 'hit' ? 0 : a.r.status === 'dead' ? 2 : 1, rb = b.r.status === 'hit' ? 0 : b.r.status === 'dead' ? 2 : 1; return (ra - rb) || (b.r.p - a.r.p); });
          h += '<table class="lvt">' + orows.map(tr).join('') + '</table>'; }
        return h; };
      // 11/17: a game with nothing in the picks said so and stopped - its other legs (every game line, at least) could not be reached
      if(!rows.length) body = '<div class="empty">Nothing tracked for this game' + (mode === 'likes' ? ' in the picks yet' : '') + '.</div>' + otherBlock();
      else {
        var oo = (gid + '|open') in OPEN ? OPEN[gid + '|open'] : false;   // owner 11/5: start folded   // owner 11/5: "Make it so I can collapse the still open legs"
        body += '<h4 class="subtog' + (s.st === 'in' ? ' hot' : '') + '" data-g="' + gid + '|open" aria-expanded="' + oo + '">' + (s.st === 'in' ? 'Still open · ' + open.length : s.st === 'pre' ? 'Watch list · ' + open.length : 'Not graded yet · ' + open.length) + '<i>' + (oo ? '▴' : '▾') + '</i></h4>' + (oo ? (s.st === 'post' && open.length ? '<p class="lvnote">The game is over, but the final numbers for these are not in yet. Nothing is marked won or lost until they are.</p>' : '') + '<table class="lvt">' + open.map(tr).join('') + '</table>' : '');
        if(hit.length){ var ho = subOpen(gid + '|hit', false); body += '<h4 class="subtog" data-g="' + gid + '|hit" aria-expanded="' + ho + '">Already hit · ' + hit.length + '<i>' + (ho ? '▴' : '▾') + '</i></h4>' + (ho ? '<table class="lvt">' + hit.map(tr).join('') + '</table>' : ''); }
        body += otherBlock();
        if(voided.length){ var vov = subOpen(gid + '|void', false); body += '<h4 class="subtog" data-g="' + gid + '|void" aria-expanded="' + vov + '">' + (s.st === 'post' ? 'Did not play' : 'Inactive') + ' · ' + voided.length + '<i>' + (vov ? '▴' : '▾') + '</i></h4>' + (vov ? '<p class="lvnote">FanDuel voids a leg on a player who is inactive or did not play.</p><table class="lvt">' + voided.map(tr).join('') + '</table>' : ''); }
        if(dead.length){ var dov = subOpen(gid + '|dead', false); body += '<h4 class="subtog" data-g="' + gid + '|dead" aria-expanded="' + dov + '">Gone · ' + dead.length + '<i>' + (dov ? '▴' : '▾') + '</i></h4>' + (dov ? '<table class="lvt">' + dead.map(tr).join('') + '</table>' : ''); }
      }
      var tbtn = function(t, nm, c){ return '<button type="button" class="tfb' + (TFv === t ? ' on' : '') + '" data-g="' + gid + '" data-t="' + t + '">' + badge(t, c) + '<span>' + esc(nm || t) + '</span></button>'; };
      var teamBar = '';
      var drill = (s.st === 'in' || s.st === 'post') && s.eid ? '<div class="drillbar"><button type="button" class="drill" data-g="' + gid + '">Box score &amp; plays</button>' + (s.st === 'in' ? '<span>scoring plays highlighted · your legs marked</span>' : '') + '</div>' : '';
      if(s.st === 'in' && SUMM[gid]){ try { sit = gamecast(gid); } catch(gcErr){ sit = ''; try { console.error('BetSweep gamecast ' + gid, gcErr); } catch(e){} } }
      // 11/17: once a game has kicked off its pregame notes (home, field, rest, coaches, tested spots, forecast) sat above the field and the legs;
      // they now come last, folded. Before kickoff they stay where they were - that is when they are read.
      var notes = '';
      if(isOpen && s.st !== 'pre'){ var nov = (gid + '|notes') in OPEN ? OPEN[gid + '|notes'] : false; notes = '<h4 class="subtog" data-g="' + gid + '|notes" aria-expanded="' + nov + '">Pregame notes<i>' + (nov ? '▴' : '▾') + '</i></h4>' + (nov ? details(g, s) : ''); }
      var sec = '<section class="lg2 ' + (s.st === 'in' ? 'live' : s.st) + (rzb ? ' inrz' : '') + (isOpen ? ' open' : '') + '" id="lv-' + gid + '">' + head + (isOpen ? (s.st === 'pre' ? details(g, s) : '') + sit + drill + teamBar + body + notes : '') + '</section>';
      if(s.st === 'post') FIN.push([gid, sec, hit.length, dead.length, open.length]); else if(s.st === 'pre' && liveG.length && !favG(gid)) UP.push([gid, sec, g]); else parts.push([gid, sec]);
    });
    if(UP.length){   // owner 11/5: "more collapsible" - while a game is live, the rest of the week folds into one group
      var uo = OPEN.__up === true;
      parts.push(['__up', '<section class="lg2 fingrp upgrp' + (uo ? ' open' : '') + '"><button type="button" class="ghd2 fin" data-g="__up" aria-expanded="' + uo + '"><span class="t">Later this week<small>' + UP.length + ' game' + (UP.length === 1 ? '' : 's') + '</small></span><span class="tog">next ' + esc(UP[0][2].kick || '') + '<i class="car">' + (uo ? '▴' : '▾') + '</i></span></button>' + (uo ? '<div class="finin">' + UP.map(function(x){ return x[1]; }).join('') + '</div>' : '') + '</section>']);
    }
    if(FIN.length){   // owner 11/1 cleanup: finished games fold into one group at the bottom
      var fo = OPEN.__fin === true, fh = FIN.reduce(function(a, x){ return a + x[2]; }, 0), fd = FIN.reduce(function(a, x){ return a + x[3]; }, 0), fw = FIN.reduce(function(a, x){ return a + x[4]; }, 0);
      parts.push(['__fin', '<section class="lg2 fingrp' + (fo ? ' open' : '') + '"><button type="button" class="ghd2 fin" data-g="__fin" aria-expanded="' + fo + '"><span class="t">Final · ' + FIN.length + ' game' + (FIN.length === 1 ? '' : 's') + '</span><span class="tog">Watch list: ' + fh + ' hit · ' + fd + ' gone' + (fw ? ' · ' + fw + ' not graded yet' : '') + '<i class="car">' + (fo ? '▴' : '▾') + '</i></span></button>' + (fo ? '<div class="finin">' + FIN.map(function(x){ return x[1]; }).join('') + '</div>' : '') + '</section>']); }
    FLASH = {}; legs.forEach(function(l){ var s = STATE[l.g]; if(!s || s.st !== 'in') return; var r = live(l, games[l.g], s); var k = legKey(l); if(PREV[k] && PREV[k] !== r.status) FLASH[k] = true; PREV[k] = r.status; });
    if(Object.keys(FLASH).length){ parts = parts.map(function(p){ return [p[0], p[1].replace(/<tr class="([^"]*)" data-k="([^"]*)"/g, function(m0, c, k){ return FLASH[k.replace(/&amp;/g,'&').replace(/&#39;/g, "'").replace(/&quot;/g,'"')] ? '<tr class="' + c + ' flash" data-k="' + k + '"' : m0; })]; }); }
    applyParts(wrap, parts);
    try { var chips = [].slice.call(document.querySelectorAll('nav.nav a[href^="#lv-"]'));
      chips.forEach(function(a, i){ var gid0 = a.getAttribute('href').slice(4), st = (STATE[gid0] || {}).st; if(a.dataset.ord == null) a.dataset.ord = i; a.classList.toggle('played', st === 'post'); a.classList.toggle('livenow', st === 'in'); a.classList.toggle('bsfav', favG(gid0)); });
      var cwant = chips.slice().sort(function(x, y){ return (x.classList.contains('bsfav') ? -500 : 0) + (+x.dataset.ord) - ((y.classList.contains('bsfav') ? -500 : 0) + (+y.dataset.ord)); });
      if(cwant.some(function(a, i){ return a !== chips[i]; })) cwant.forEach(function(a){ a.parentNode.appendChild(a); });   /* the reader's team's chip first, the rest as built */
      var lc = document.querySelector('nav.nav a.livenow'); if(lc && !CHIPSEEN){ CHIPSEEN = true; var nv = lc.parentNode; if(nv.scrollWidth > nv.clientWidth) nv.scrollLeft = Math.max(0, lc.offsetLeft - nv.offsetLeft - 130); } } catch(e){}   // bring the game that is on into view in the chip row, once
    var nLiveOpen = 0; order.forEach(function(gid){ var s = STATE[gid]; if(s && s.st === 'in') nLiveOpen++; }); document.title = (nLiveOpen ? '● ' : '') + 'BetSweep Live';
    var fs = (window.BSLive.status && window.BSLive.status()) || {}; var ft = fs.at ? new Date(fs.at).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit', second: '2-digit'}) : '';
    // 11/17: one time, not two - while a game is on the score feed's own time is the one that matters ("updated" and "scores" were seconds apart and wrapped on a phone)
    var nowT = new Date().toLocaleTimeString([], {hour: 'numeric', minute: '2-digit', second: '2-digit'});
    $('#upd').textContent = nLiveOpen && fs.ok === true ? 'Live scores as of ' + ft + (fs.src === 'cdn' ? ' (backup feed)' : '') : fs.ok === false && nLiveOpen ? 'Live scores delayed, retrying · ' + nowT : 'Updated ' + nowT;
    // owner 11/1: a live slip notification opens /live/?slip=<id> - jump to that slip card (its legs already show hit / open / gone) and flash it
    if(FOCUS && !FOCUSED){ var fe = FOCUS === 'all' ? wrap.querySelector('.slipcard') : [].slice.call(wrap.querySelectorAll('.slipcard')).filter(function(x){ return x.getAttribute('data-sid') === FOCUS; })[0];
      if(fe){ FOCUSED = true; HLID = fe.getAttribute('data-sid'); HLT = Date.now() + 5000; setTimeout(function(){ fe.scrollIntoView({block: 'start', behavior: 'smooth'}); }, 60); setTimeout(render, 5100); } }
    [].slice.call(wrap.querySelectorAll('.slipcard')).forEach(function(x){ x.classList.toggle('hl', !!HLID && Date.now() < HLT && x.getAttribute('data-sid') === HLID); });
  }
  var FOCUS = (function(){ try { return new URLSearchParams(location.search).get('slip'); } catch(e){ return null; } })(), FOCUSED = false, HLID = null, HLT = 0;
  // ---- 11/17: put right the weeks this page already saved ----
  // Until 11/17 the page could save losses for legs it had no numbers for (see "never settle a leg without real numbers"). The week it is on
  // heals itself; a week that has rolled cannot, so each saved earlier week is checked against that week's graded file
  // (/data/box-w<W>.json: final stat lines and scores). Only what the file settles is touched: a player with a stat line, a moneyline
  // or spread whose team played, a game total when that week's saved slips put one game on record for it. Any other total (the row does not
  // say which game), a first touchdown, a push and a player the file does not list are left exactly as saved; no row is added or removed. A week is looked at again only when its saved text changes.
  var FIXED = 0;
  function regradeRow(r, d){ var who = String(r[0]), m = String(r[1]), ln = +r[2], S = {'Passing Yards': 0, 'Passing TDs': 1, 'Interceptions': 2, 'Rushing Yards': 3, 'Receptions': 5, 'Receiving Yards': 6, 'Longest Reception': 8};
    if(m === 'Moneyline' || m === 'Spread'){ var nk = D.nick || {}, t = null; Object.keys(nk).forEach(function(n){ if(who.indexOf(n) >= 0) t = nk[n]; });
      if(!t){ var ab = who.match(/^([A-Z]{2,3})\b/); t = ab ? ab[1] : null; } if(!t) return null;
      var mg = null; Object.keys(d.games || {}).forEach(function(g){ var q = g.split('-'), sc = d.games[g]; if(q[0] === t) mg = sc[0] - sc[1]; else if(q[1] === t) mg = sc[1] - sc[0]; });   // "AWAY-HOME": [away, home]
      if(mg == null || isNaN(mg) || (m === 'Spread' && isNaN(ln))) return null; var v = mg + (m === 'Spread' ? ln : 0); return v === 0 ? null : (v > 0 ? 1 : 0); }
    if(m === 'Total'){   // which game? only when that week's saved slips put exactly one game on record for this total (the builder has done so since 11/10)
      var gk = who + '|Total|' + Math.round(ln || 1), gs = {}; (d.__slips || []).forEach(function(sx){ (((sx && sx.g) || {})[gk] || []).forEach(function(g){ if(g) gs[String(g).split('-').sort().join('-')] = 1; }); });
      var one = Object.keys(gs), sum = null; if(one.length !== 1) return null;
      Object.keys(d.games || {}).forEach(function(g){ if(g.split('-').sort().join('-') === one[0]) sum = (+d.games[g][0]) + (+d.games[g][1]); });
      var side = /^under/i.test(who) ? 'U' : /^over/i.test(who) ? 'O' : null; if(sum == null || isNaN(sum) || isNaN(ln) || !side || sum === ln) return null;
      return ((sum > ln) === (side === 'O')) ? 1 : 0; }
    if(m === 'First TD' || !d.box) return null;
    if(!d.__n){ d.__n = {}; Object.keys(d.box).forEach(function(n){ d.__n[norm(n)] = d.box[n]; }); }
    var under = /^Under /.test(m), base = under ? m.slice(6) : m, b = d.box[who] || d.__n[norm(who)]; if(!b) return null;
    var td = base === 'Anytime TD' || base === '2+ TD' || base === '3+ TD', val = td ? (+b[4] || 0) + (+b[7] || 0) : (S[base] != null ? +b[S[base]] : null); if(val == null || isNaN(val)) return null;
    var need = base === 'Anytime TD' ? 1 : base === '2+ TD' ? 2 : base === '3+ TD' ? 3 : under ? Math.floor(ln) + 1 : ln; if(isNaN(need)) return null;
    var hit = val >= need; if(td && !hit) return null;   // the weekly file has rushing and receiving touchdowns only - a return touchdown is not in it, so it can confirm a TD leg but never take one away
    return (under ? !hit : hit) ? 1 : 0; }
  function logSig(t){ var h = 5381; for(var i = 0; i < t.length; i++) h = ((h << 5) + h + t.charCodeAt(i)) | 0; return t.length + ':' + h; }
  function fixSavedWeeks(){ var wk = +D.week, todo = [], chk = {}; try { chk = JSON.parse(localStorage.getItem('bs_logchk') || '{}') || {}; } catch(e){ chk = {}; }
    try { for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i), m = /^bs_log_w(\d+)$/.exec(k || ''); if(m && +m[1] < wk && chk[m[1]] !== logSig(localStorage.getItem(k) || '')) todo.push(+m[1]); } } catch(e){}
    var next = function(){ var w = todo.shift(); if(w == null) return;
      fetch('/data/box-w' + w + '.json').then(function(r){ return r.ok ? r.json() : null; }).then(function(d){
        if(d && d.box && d.final !== false){ var key = 'bs_log_w' + w, raw = localStorage.getItem(key) || '[]', rows = []; try { rows = JSON.parse(raw) || []; } catch(e){ rows = []; }
          try { d.__slips = JSON.parse(localStorage.getItem('bs_slips_w' + w) || '[]') || []; } catch(e){ d.__slips = []; }
          var n = 0; rows.forEach(function(r){ if(!r || r.length < 5) return; var h = regradeRow(r, d); if(h != null && h !== +r[4]){ r[4] = h; n++; } });
          var out = n ? JSON.stringify(rows) : raw; if(n){ localStorage.setItem(key, out); FIXED += n; }
          chk[w] = logSig(out); try { localStorage.setItem('bs_logchk', JSON.stringify(chk)); } catch(e){} if(n) render(true); }
        next(); }).catch(function(){ next(); }); };
    next(); }
  setTimeout(fixSavedWeeks, 3500);
  // 11/17: the game chips under the title (and "Live" links from search) point at #lv-GID, but a finished game sits inside the closed
  // "Final" fold and is not on the page until that opens - so the chip did nothing. Open the fold, open the card, then scroll.
  function jumpTo(gid){ if(!games[gid]) return false; var s = STATE[gid] || {st: 'pre'};
    if(s.st === 'post') OPEN.__fin = true; else if(s.st === 'pre' && order.some(function(x){ return STATE[x] && STATE[x].st === 'in'; })) OPEN.__up = true;
    OPEN[gid] = true; render(true);
    // land the card just under the bars that stay on screen (the site header and this chip row). The title above the chips scrolls away, so
    // where "just under" is only settles once the page has moved: move, measure again, correct.
    setTimeout(function(){ var el = document.getElementById('lv-' + gid); if(!el) return;
      var land = function(){ var nv = document.querySelector('nav.nav'), hd = document.getElementById('sitenav'), nb = nv ? nv.getBoundingClientRect().bottom : 0, hb = hd ? hd.getBoundingClientRect().bottom : 0;
        var d = el.getBoundingClientRect().top - (Math.max(nb, hb, 0) + 10); if(Math.abs(d) > 3) window.scrollBy(0, d); };
      land(); land(); requestAnimationFrame(land);
      el.classList.add('jumped'); setTimeout(function(){ el.classList.remove('jumped'); }, 1600); }, 80);
    return true; }
  document.addEventListener('click', function(ev){ var a = ev.target.closest && ev.target.closest('a[href^="#lv-"]'); if(!a) return; var gid = a.getAttribute('href').slice(4); if(jumpTo(gid)){ ev.preventDefault(); try { history.replaceState(null, '', '#lv-' + gid); } catch(e){} } });
  window.addEventListener('hashchange', function(){ var m = (location.hash || '').match(/^#lv-([A-Z]{2,3}-[A-Z]{2,3})$/); if(m) jumpTo(m[1]); });
  // ---- game drill-down (owner 11/1 Tuesday list): box score, play-by-play with scoring plays highlighted, your legs marked ----
  function myLegsFor(gid){ var out = {}; legs.concat(D.extra || []).forEach(function(l){ if(l.g !== gid || l.gl) return; if(legSlips(l) || isStar(l)) (out[norm(l.pl)] = out[norm(l.pl)] || []).push(l); }); return out; }
  function legMark(l){ var g = games[l.g], s = STATE[l.g] || {st: 'in'}; var r = live(l, g, s); var cls = r.status === 'hit' ? 'hit' : r.status === 'dead' ? 'dead' : 'open'; return '<span class="lm ' + cls + '">' + (r.status === 'hit' ? '✓ ' : r.status === 'dead' ? '✗ ' : '') + esc(legText(l).replace(l.pl, '').trim()) + (r.now ? ' · ' + esc(r.now) : '') + '</span>'; }
  function drillBox(js, gid){
    var mine = myLegsFor(gid), html = '';
    // owner 11/5: a button per team (left team first) so the box score shows one team at a time
    var TMS = (js.boxscore && js.boxscore.players || []), pick = (DRILL && DRILL.team) || (TMS[0] && TMS[0].team && TMS[0].team.abbreviation);
    if(TMS.length > 1) html += '<div class="tmsel">' + TMS.map(function(tm){ var a2 = tm.team && tm.team.abbreviation || ''; return '<button type="button" class="tmb' + (a2 === pick ? ' on' : '') + '" data-tm="' + esc(a2) + '">' + esc(tm.team && tm.team.displayName || a2) + '</button>'; }).join('') + '</div>';
    TMS.forEach(function(tm){
      var ab = tm.team && tm.team.abbreviation || ''; if(TMS.length > 1 && ab !== pick) return; if(TMS.length < 2) html += '<h4>' + esc(tm.team && tm.team.displayName || ab) + '</h4>';
      (tm.statistics || []).forEach(function(cat){
        if(['passing', 'rushing', 'receiving', 'fumbles', 'interceptions', 'kicking', 'kickReturns', 'puntReturns', 'defensive'].indexOf(cat.name) < 0) return;
        var labs = cat.labels || []; if(!(cat.athletes || []).length) return;
        html += '<div class="bxw"><table class="bx"><thead><tr><th>' + esc(cat.text || cat.name) + '</th>' + labs.map(function(x){ return '<th>' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>';
        (cat.athletes || []).forEach(function(a){ var nm = a.athlete && a.athlete.displayName || ''; var ml = mine[norm(nm)]; html += '<tr' + (ml ? ' class="mine"' : '') + '><td class="nm">' + esc(a.athlete && a.athlete.shortName || nm) + (ml ? '<div class="lms">' + ml.map(legMark).join('') + '</div>' : '') + '</td>' + (a.stats || []).map(function(v){ return '<td>' + esc(v) + '</td>'; }).join('') + '</tr>'; });
        html += '</tbody></table></div>';
      });
    });
    return html || '<p class="none">No box score yet.</p>';
  }
  function drillScoring(js){
    var sp = js.scoringPlays || []; if(!sp.length) return '<p class="none">No scoring plays yet.</p>';
    return '<table class="bx sc"><tbody>' + sp.map(function(p){ return '<tr><td class="q">Q' + (p.period && p.period.number) + '<small>' + esc(p.clock && p.clock.displayValue || '') + '</small></td><td class="tm">' + esc(p.team && p.team.abbreviation || '') + '<small>' + esc(p.type && p.type.text || '') + '</small></td><td class="tx">' + esc(p.text || '') + '</td><td class="scr">' + esc(p.awayScore) + '–' + esc(p.homeScore) + '</td></tr>'; }).join('') + '</tbody></table>';
  }
  function drillPlays(js, gid){
    var dr = (js.drives && js.drives.previous || []).slice(); if(js.drives && js.drives.current && (!dr.length || dr[dr.length-1].id !== js.drives.current.id)) dr.push(js.drives.current);
    if(!dr.length) return '<p class="none">No plays yet.</p>';
    var mine = myLegsFor(gid), names = Object.keys(mine).map(function(n){ var p = n.split(' '); return p.length > 1 ? p[p.length - 1] : n; });
    return dr.slice().reverse().map(function(d){
      var plays = (d.plays || []).slice().reverse();
      return '<div class="drv' + (/touchdown|field goal/i.test(d.result || d.displayResult || '') ? ' score' : '') + '"><div class="dh"><b>' + esc(d.team && d.team.abbreviation || '') + '</b> ' + esc(d.description || '') + ' <i>' + esc(d.displayResult || d.result || (d.isScore ? 'Score' : '')) + '</i></div>' +
        plays.map(function(p){ var t = p.text || ''; var hit = names.length && names.some(function(n){ return n.length > 2 && new RegExp('\\b' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'i').test(t); });
          return '<div class="pl' + (p.scoringPlay ? ' td' : '') + (hit ? ' mine' : '') + '"><span class="dd">' + esc(p.start && p.start.shortDownDistanceText || (p.start && p.start.downDistanceText) || '') + '</span><span class="tx">' + (p.scoringPlay ? '<b class="sc">' + esc(p.type && p.type.text || 'Score') + '</b> ' : '') + esc(t) + '</span><span class="ck">' + esc(p.clock && p.clock.displayValue || '') + (p.period ? ' Q' + p.period.number : '') + '</span></div>'; }).join('') + '</div>';
    }).join('');
  }
  // ---- Gamecast (owner 11/5: "a ticker with a football field that showed like a Gamecast") ----
  // ESPN yardLine = yards from the HOME team's goal line; the home end zone is drawn on the left.
  var HMT = '__HMTEAMS__'.split(',');
  function tcode(t){ var k = ({WSH: 'WAS', LAR: 'LA'})[t] || t; return k && HMT.indexOf(k) >= 0 ? k.toLowerCase() : ''; }
  function gamecast(gid){
    var js = SUMM[gid]; if(!js) return '';
    var comp = (js.header && js.header.competitions && js.header.competitions[0]) || {}, cs = {}; (comp.competitors || []).forEach(function(c){ cs[c.homeAway] = c; });
    var home = cs.home && cs.home.team || {}, away = cs.away && cs.away.team || {}, idAb = {}; idAb[home.id] = home.abbreviation; idAb[away.id] = away.abbreviation;
    var col = function(t, fb){ return '#' + ((t && (t.color || t.alternateColor)) || fb); };
    var dr = js.drives || {}, cur = dr.current || null, prev = dr.previous || [];
    var all = []; prev.forEach(function(d){ (d.plays || []).forEach(function(p){ all.push(p); }); }); if(cur && (!prev.length || prev[prev.length - 1].id !== cur.id)) (cur.plays || []).forEach(function(p){ all.push(p); });
    var last = all.length ? all[all.length - 1] : null, e = last && last.end || {}, yl = (typeof e.yardLine === 'number') ? e.yardLine : null;
    var possId = e.team && e.team.id || (cur && cur.team && cur.team.id), poss = idAb[possId] || '', homePoss = possId && possId === home.id;
    /* 11/27 night: the field faces the way the header does - away team's end zone on the left, home team's on the right (owner 11/27:
       "away team on the left with the home team on the right"). The feed's yard line counts from the home goal line, so it runs right to left. */
    var X = function(y){ return 1100 - y * 10; }, svg = '<svg class="gc-field" viewBox="0 0 1200 230" role="img" aria-label="Field position">';
    svg += '<rect x="0" y="0" width="1200" height="230" fill="#2f6b3a"/>';
    for(var i = 0; i < 10; i++) if(i % 2) svg += '<rect x="' + (100 + i * 100) + '" y="0" width="100" height="230" fill="#2a6234"/>';
    svg += '<rect x="0" y="0" width="100" height="230" fill="' + col(away, '334') + '"/><rect x="1100" y="0" width="100" height="230" fill="' + col(home, '334') + '"/>';
    /* owner 11/27 ("home teams logo in the center and wordmarks in the endzone"): each end zone carries its team's wordmark, turned to
       read along the goal line and laid down in one colour that shows on the team's paint (white on a dark end zone, near-black on a
       light one) - the file's own shape, nothing drawn. A team without a file keeps the plain abbreviation. */
    var lum = function(hex){ var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || ''); return m ? (0.299 * parseInt(m[1], 16) + 0.587 * parseInt(m[2], 16) + 0.114 * parseInt(m[3], 16)) / 255 : 0; };
    var fid = 'gcf-' + String(gid).replace(/[^A-Za-z0-9]/g, '');
    svg += '<defs><filter id="' + fid + 'w" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1 0"/></filter><filter id="' + fid + 'k" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 .07  0 0 0 0 .09  0 0 0 0 .12  0 0 0 1 0"/></filter></defs>';
    var ezone = function(t, fb, cx, rot){ var k = tcode(t.abbreviation);
      if(!k) return '<text x="' + cx + '" y="115" fill="#fff" font-size="34" font-weight="800" text-anchor="middle" dominant-baseline="middle" transform="rotate(' + rot + ' ' + cx + ' 115)" font-family="Barlow, sans-serif">' + esc(t.abbreviation || '') + '</text>';
      return '<image href="/s/wm/' + k + '.webp" x="-104" y="-36" width="208" height="72" preserveAspectRatio="xMidYMid meet" transform="translate(' + cx + ' 115) rotate(' + rot + ')" filter="url(#' + fid + (lum(col(t, fb)) > 0.62 ? 'k' : 'w') + ')"><title>' + esc(t.abbreviation || '') + '</title></image>'; };
    svg += ezone(away, '334', 50, -90) + ezone(home, '334', 1150, 90);
    for(var y = 10; y <= 90; y += 10){ var n = y <= 50 ? y : 100 - y; svg += '<line x1="' + X(y) + '" y1="0" x2="' + X(y) + '" y2="230" stroke="rgba(255,255,255,.55)" stroke-width="2"/><text x="' + X(y) + '" y="40" fill="rgba(255,255,255,.75)" font-size="26" font-weight="700" text-anchor="middle" font-family="Barlow, sans-serif">' + n + '</text><text x="' + X(y) + '" y="210" fill="rgba(255,255,255,.75)" font-size="26" font-weight="700" text-anchor="middle" font-family="Barlow, sans-serif">' + n + '</text>'; }
    svg += '<line x1="100" y1="0" x2="100" y2="230" stroke="#fff" stroke-width="3"/><line x1="1100" y1="0" x2="1100" y2="230" stroke="#fff" stroke-width="3"/>';
    var hk = tcode(home.abbreviation); if(hk) svg += '<image href="/s/__HMSET__/' + hk + '-l.webp" x="520" y="47" width="160" height="136" preserveAspectRatio="xMidYMid meet"><title>' + esc(home.abbreviation || '') + '</title></image>';   // the home team's logo at midfield, over the 50, under the ball
    if(yl != null && poss){
      var ds = cur && cur.start && typeof cur.start.yardLine === 'number' ? cur.start.yardLine : null;
      if(ds != null && cur && cur.team && cur.team.id === possId){ var a0 = Math.min(X(ds), X(yl)), a1 = Math.max(X(ds), X(yl)); svg += '<rect x="' + a0 + '" y="92" width="' + Math.max(4, a1 - a0) + '" height="46" rx="8" fill="rgba(255,255,255,.22)"/>'; }
      var dist = e.distance || 0; if(dist && e.down){ var fd = homePoss ? yl + dist : yl - dist; fd = Math.max(0, Math.min(100, fd)); svg += '<line x1="' + X(fd) + '" y1="0" x2="' + X(fd) + '" y2="230" stroke="#f5d33b" stroke-width="5"/>'; }
      svg += '<line x1="' + X(yl) + '" y1="0" x2="' + X(yl) + '" y2="230" stroke="#4aa3ff" stroke-width="5"/>';
      var dir = homePoss ? -1 : 1, bx = X(yl);
      svg += '<ellipse cx="' + bx + '" cy="115" rx="22" ry="14" fill="#8a4b22" stroke="#fff" stroke-width="3"/><path d="M' + (bx + dir * 30) + ' 115 l' + (-dir * 14) + ' -11 v22 z" fill="#fff"/>';
    }
    svg += '</svg>';
    var wpArr = js.winprobability || [], wp = wpArr.length ? wpArr[wpArr.length - 1].homeWinPercentage : null;
    var wph = wp != null ? Math.round(wp * 100) : 0, wpa = 100 - wph, wpht = esc(home.abbreviation || '') + ' ' + wph + '%', wpat = esc(away.abbreviation || '') + ' ' + wpa + '%';
    /* 11/28 (owner 11/27 8:31 PM, "I love all 8": a live win-chance line and a drive strip). Both read what the summary already holds.
       The line: the home team's win chance after every play, the middle rule at 50%, the area above it in the home colour and below
       it in the away colour, a faint rule where each quarter begins. Fewer than eight points draws nothing.
       The strip: every drive, newest first (the page redraws this block, so the newest has to be where the eye lands) - whose it
       was, how it ended, plays and yards. A score is marked, a giveaway is marked, the drive on the field says so. */
    var mixc = function(c){ return 'color-mix(in srgb,' + c + ' 72%,var(--ink) 28%)'; }, wpl = '';
    if(wpArr.length >= 8){ var Wd = 600, Hd = 60, nW = wpArr.length, per = {}; all.forEach(function(p){ if(p.id != null && p.period) per[p.id] = p.period.number; });
      var pts = wpArr.map(function(p, i){ var v = Math.max(0, Math.min(1, +p.homeWinPercentage || 0)); return [i / (nW - 1) * Wd, Hd - v * Hd]; });
      var dln = pts.map(function(p, i){ return (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(''), area = dln + 'L' + Wd + ' ' + (Hd / 2) + 'L0 ' + (Hd / 2) + 'Z', qs = '', lastQ = null;
      wpArr.forEach(function(p, i){ var q = per[p.playId]; if(q && lastQ != null && q !== lastQ) qs += '<line x1="' + pts[i][0].toFixed(1) + '" y1="0" x2="' + pts[i][0].toFixed(1) + '" y2="' + Hd + '" class="wq"/>'; if(q) lastQ = q; });
      var lp = pts[nW - 1], cid = 'gcl-' + String(gid).replace(/[^A-Za-z0-9]/g, '');
      wpl = '<div class="gc-wpl"><span class="wl t">' + esc(home.abbreviation || '') + '</span><span class="wl b">' + esc(away.abbreviation || '') + '</span>' +
        '<svg viewBox="0 0 ' + Wd + ' ' + Hd + '" preserveAspectRatio="none" role="img" aria-label="Win chance through the game: ' + wpat + ', ' + wpht + ' now"><defs><clipPath id="' + cid + 't"><rect x="0" y="0" width="' + Wd + '" height="' + (Hd / 2) + '"/></clipPath><clipPath id="' + cid + 'b"><rect x="0" y="' + (Hd / 2) + '" width="' + Wd + '" height="' + (Hd / 2) + '"/></clipPath></defs>' +
        '<path d="' + area + '" clip-path="url(#' + cid + 't)" style="fill:' + mixc(col(home, '555')) + '" fill-opacity=".5"/><path d="' + area + '" clip-path="url(#' + cid + 'b)" style="fill:' + mixc(col(away, '999')) + '" fill-opacity=".5"/>' +
        qs + '<line x1="0" y1="' + (Hd / 2) + '" x2="' + Wd + '" y2="' + (Hd / 2) + '" class="wm"/><path d="' + dln + '" class="wln" vector-effect="non-scaling-stroke"/></svg>' +
        '<i class="wdot" style="left:' + (lp[0] / Wd * 100).toFixed(2) + '%;top:' + (lp[1] / Hd * 100).toFixed(2) + '%"></i></div>'; }
    var dlist = prev.slice(); if(cur && (!dlist.length || dlist[dlist.length - 1].id !== cur.id)) dlist.push(cur);
    var drv = dlist.length ? '<div class="gc-drv" aria-label="Drives, newest first">' + dlist.slice().reverse().map(function(d){ var ab = d.team && d.team.abbreviation || idAb[d.team && d.team.id] || '', k = tcode(ab), isCur = !!(cur && d.id === cur.id);
        var res = String(d.shortDisplayResult || d.displayResult || d.result || '').trim(), live = isCur && !res, m = /(\d+)\s+plays?,\s*(-?\d+)\s+yards?/i.exec(d.description || '');
        /* plays and yards: the feed's own two numbers first (offensivePlays, yards), the sentence only when they are missing */
        var np = d.offensivePlays != null && isFinite(+d.offensivePlays) ? +d.offensivePlays : m ? +m[1] : null, yd = d.yards != null && isFinite(+d.yards) ? +d.yards : m ? +m[2] : null;
        /* a drive that ended in a giveaway is marked as one even when points came of it (a pick-six is the defense's score, not this team's);
           a feed without the score flag is read from the result's words */
        var give = /INT|FUM|DOWNS|SAFETY|MISS|BLOCK/i.test(res), scored = d.isScore != null ? !!d.isScore : /touchdown|field goal|^TD$|^FG$/i.test(res);
        var kind = give ? 'dvt' : scored ? 'dvs' : '';   /* own names: plain ones (.sc, .to, .cur) are styled elsewhere on the site */
        return '<span class="dv ' + kind + (live ? ' dvc' : '') + '">' + (k ? '<i class="hm" data-hm="' + k.toUpperCase() + '" role="img" aria-label="' + esc(ab) + '"></i>' : '<em>' + esc(ab) + '</em>') + '<b>' + esc(live ? 'On the field' : res || 'Drive') + '</b>' + (np != null && (np > 0 || yd) ? '<small>' + np + (np === 1 ? ' play' : ' plays') + ' \u00b7 ' + (yd || 0) + ' yds</small>' : '') + '</span>'; }).join('') + '</div>' : '';
    var dd = e.downDistanceText || (STATE[gid] && STATE[gid].dd) || '';
    var tick = all.slice(-6).reverse().map(function(p){ var t = p.text || '', to = /intercept|fumble/i.test(t) && /recovered by|intercepted/i.test(t); return '<span class="' + (p.scoringPlay ? 'td' : to ? 'to' : '') + '">' + esc((p.period ? 'Q' + p.period.number + ' ' : '') + (p.clock ? p.clock.displayValue + ' · ' : '') + (p.start && p.start.shortDownDistanceText ? p.start.shortDownDistanceText + ' · ' : '') + t) + '</span>'; }).join('');
    return '<div class="gcw"><div class="gc-top"><div class="gc-dd">' + (poss ? esc(poss) + ' ball' : 'Between plays') + (dd ? '<small>' + esc(dd) + '</small>' : '') + '</div>' +
      (wp != null ? '<div class="gc-wp">Win chance ' + (wpa > wph ? '<b>' + wpat + '</b>' : wpat) + ' · ' + (wph >= wpa ? '<b>' + wpht + '</b>' : wpht) + '<div class="gc-wpbar"><i style="width:' + wpa + '%;background:' + col(away, '999') + '"></i><i style="width:' + wph + '%;background:' + col(home, '555') + '"></i></div></div>' : '') + '</div>' + svg + drv + wpl +
      (last ? '<div class="gc-last"><b>Last play</b>' + esc(last.text || '') + '</div>' : '') + (cur && cur.description ? '<div class="gc-last"><b>Drive</b>' + esc((cur.team && cur.team.abbreviation ? cur.team.abbreviation + ' · ' : '') + cur.description) + '</div>' : '') +
      (tick ? '<div class="gc-tick">' + tick + '</div>' : '') + '</div>';
  }
  // owner 11/5: "show both scores ... it's confusing when we say model CIN by 10+ but the projection says CIN by 3" - the model's projected score
  // and its pick always show as the projection; the most likely script is labelled as what it is (the single likeliest of four game shapes, with its chance)
  // owner 11/5: "I want FanDuel's score ... but also the actual score that the model is projecting" - both projected scores on every game:
  // FanDuel's is implied by its main spread and total (favorite = (total + spread) / 2), the model's is its projection
  var FDL = {};
  function fdLine(g){
    if(g.gid in FDL) return FDL[g.gid]; var sp = null, tot = null;
    legs.forEach(function(l){ if(l.g !== g.gid || !l.gl || l.alt) return; if(l.m === 'Spread' && l.tm === g.b) sp = +l.ln; if(l.m === 'Total' && tot == null) tot = +l.ln; });
    if(sp == null) legs.forEach(function(l){ if(l.g === g.gid && l.gl && !l.alt && l.m === 'Spread' && l.tm === g.a) sp = -l.ln; });
    var r = (sp == null || tot == null) ? null : {pb: (tot - sp) / 2, pa: (tot + sp) / 2, sp: sp, tot: tot};   // sp = g.b's line (negative = g.b favored)
    FDL[g.gid] = r; return r;
  }
  // owner 11/5: stadium, weather and game details. Weather starts from the build's snapshot and refreshes from the feeds mirror
  // (raw.githubusercontent, public repo; the feeds job re-pulls Open-Meteo every few minutes in game windows).
  var CHG = [], CHG_SEEN = null, MYPL = {};
  try { CHG_SEEN = localStorage.getItem('bs_chg_seen'); } catch(e){}
  function pullChanges(){
    try {
      var mp = {}; legs.concat(D.extra || []).forEach(function(l){ if(isStar(l) || legSlips(l)) mp[String(l.pl).toLowerCase()] = 1; }); MYPL = mp;
      var known = {}; legs.forEach(function(l){ if(!l.gl) known[String(l.pl).toLowerCase()] = 1; }); (D.sk || []).forEach(function(n){ known[String(n).toLowerCase()] = 1; });
      var a = fetch('https://raw.githubusercontent.com/joeymccarrick1/betsweep-site/feeds/changes.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; });
      var b = fetch('/data/price-moves.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; });
      Promise.all([a, b]).then(function(x){
        var ina = {}; ((x[0] || {}).events || []).forEach(function(e){ if(e.k !== 'inactive' || !e.pl) return; var t = Date.parse(e.ts); if(isNaN(t)) return; var n = norm(e.pl); if(!ina[n] || t > ina[n].ts) ina[n] = {tm: e.tm || '', ts: t}; });
        if(x[0]) INACT = ina;   // a feed that did not load leaves the last list in place
        var ev = ((x[0] || {}).events || []).filter(function(e){ return e.k === 'weather' || !e.pl || known[String(e.pl).toLowerCase()]; });
        var pm = x[1] || {};
        if(String(pm.week) === String(D.week)) (pm.moves || []).forEach(function(m){ var my = MYPL[String(m.pl).toLowerCase()];
          if(!my && Math.abs(m.pts) < 8) return;   // every move on your legs; elsewhere only the big ones (8+ implied pts)
          var mm = /^(\d{4}-\d\d-\d\d) (\d{1,2}):(\d\d)/.exec(String(m.pulled || '')), dd = mm ? new Date(mm[1] + 'T' + ('0' + mm[2]).slice(-2) + ':' + mm[3] + ':00-06:00') : null;   // 11/6: '0:11' (one-digit hour) made an invalid date and killed the feed
          var t = dd && !isNaN(dd) ? dd.toISOString() : pm.checked;
          ev.push({ts: t, k: 'move', pl: m.pl, t: m.detail}); });
        CHG = ev; render(); });
    } catch(e){}
  }
  setTimeout(pullChanges, 1200); setInterval(pullChanges, 3e5);
  var CLOSE = {}, CLOSE_TRY = {};
  function impO(o){ o = +o; return o > 0 ? 100 / (o + 100) : -o / (-o + 100); }
  function clvSummary(){ var n = 0, beat = 0, sum = 0;
    for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i), m = /^bs_clv_w(\d+)$/.exec(k || ''); if(!m) continue; var w = m[1];
      if(!(w in CLOSE)){ if(!CLOSE_TRY[w]){ CLOSE_TRY[w] = 1; fetch('/data/closing-w' + w + '.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then((function(ww){ return function(j){ CLOSE[ww] = (j && j.rows) || {}; render(); }; })(w)).catch(function(){}); } continue; }
      var cv = {}; try { cv = JSON.parse(localStorage.getItem(k) || '{}') || {}; } catch(e){}
      Object.keys(cv).forEach(function(key){ var c = CLOSE[w][key]; if(!c || c.o == null) return; var d = (impO(c.o) - impO(cv[key])) * 100; n++; sum += d; if(d > 0.01) beat++; }); }
    return {n: n, beat: beat, avg: n ? sum / n : 0}; }
  var WXL = {}, WXURL = 'https://raw.githubusercontent.com/joeymccarrick1/betsweep-site/feeds/weather.json';
  function matchup(gid){ var g = games[gid]; return g ? g.b + ' @ ' + g.a : String(gid).replace('-', ' @ '); }   // a = home after the 11/5 flip
  function pairK(a, b){ return [a, b].sort().join('|'); }
  function wxOf(g){ return WXL[pairK(g.a, g.b)] || (g.info && g.info.wx) || null; }
  function wxText(w){ if(!w) return ''; var r = String(w.risk || '');
    if(/dome|closed/i.test(w.roof || '') || /^NONE/.test(r)) return 'Indoors';
    if(/^UNKNOWN/.test(r)) return 'No forecast';
    var t = []; if(w.t !== '' && w.t != null) t.push(w.t + '°F');
    if(w.w !== '' && w.w != null) t.push('wind ' + w.w + ((+w.gu > +w.w + 4) ? ', gusts ' + w.gu : '') + ' mph');
    if(w.pt && w.pt !== 'none' && !/dome/.test(w.pt)) t.push((w.pc !== '' ? w.pc + '% ' : '') + w.pt); else if(+w.pc >= 20) t.push(w.pc + '% chance of rain'); else t.push('dry');
    return t.join(' · ') + (/roof can close/.test(r) ? ' · roof can close' : ''); }
  function riskTag(w){ var r = String(w && w.risk || '').split(' ')[0]; return r === 'HIGH' ? '<b class="wxr high">Weather risk</b>' : r === 'MODERATE' ? '<b class="wxr moderate">Weather watch</b>' : ''; }
  function infoLine(g){ var i = g.info || {}, w = wxOf(g), bits = [];
    if(i.st) bits.push(esc(i.st) + (i.neu ? ' (neutral site)' : ''));
    var wt = wxText(w); if(wt) bits.push(esc(wt));
    return bits.length ? '<span class="gi">' + bits.join(' · ') + riskTag(w) + '</span>' : ''; }
  var SURF = {grass: 'Grass', fieldturf: 'FieldTurf', sportturf: 'SportTurf', matrixturf: 'Matrix Turf', a_turf: 'A-Turf', astroturf: 'AstroTurf'};
  var ROOF = {outdoors: 'Open air', dome: 'Dome', closed: 'Roof closed', open: 'Roof open', retractable: 'Retractable roof'};
  function details(g, s){ var i = g.info || {}, d = [], w = wxOf(g), home = g.a, away = g.b;
    var roof = (w && w.roof) || i.roof; var fld = [ROOF[roof] || roof || '', SURF[i.surf] || i.surf || ''].filter(Boolean).join(' · ');
    d.push(['Home', esc(g.na || home)]);
    if(fld) d.push(['Field', esc(fld)]);
    if(s.tv) d.push(['TV', esc(s.tv)]);
    if(i.rest && i.rest[0] != null) d.push(['Rest', esc(home + ' ' + i.rest[0] + ' days · ' + away + ' ' + i.rest[1] + ' days')]);
    if(i.coach && i.coach[0]) d.push(['Coaches', esc(home + ' ' + i.coach[0] + ' · ' + away + ' ' + i.coach[1])]);
    if(i.div) d.push(['Division', 'Divisional game']);
    (g.sp || []).forEach(function(t){ d.push(['Tested spot', esc(t) + ' - small edge']); });
    if(i.ref) d.push(['Referee', esc(i.ref)]);
    if(w && w.upd && wxText(w) && !/Indoors|No forecast/.test(wxText(w))) d.push(['Forecast', 'kickoff hour, updated ' + esc(String(w.upd).replace(/^\d{4}-\d\d-\d\d /, ''))]);
    return '<div class="gdet">' + d.map(function(x){ return '<span><b>' + x[0] + '</b>' + x[1] + '</span>'; }).join('') + '</div>'; }
  function pullWx(){ try { fetch(WXURL, {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if(!j || !j.rows || String(j.week) !== String(D.week)) return; var ch = false;
      j.rows.forEach(function(r){ var k = pairK(r[2], r[3]), v = {roof: r[5], t: r[8], w: r[9], gu: r[10], pt: r[11], pc: r[12], risk: r[14], upd: r[7]}; if(JSON.stringify(WXL[k]) !== JSON.stringify(v)){ WXL[k] = v; ch = true; } });
      if(ch) render(); }).catch(function(){}); } catch(e){} }
  setTimeout(pullWx, 1500); setInterval(pullWx, 6e5);
  function modelLine(g, st){
    var ma = g.fa != null ? g.fa : g.pa, mb = g.fb != null ? g.fb : g.pb;
    var m = (mb || 0) - (ma || 0), fav = m > 0 ? g.b : g.a, am_ = Math.abs(m);
    var pick = am_ < 1 ? "pick'em" : fav + ' by ' + (Math.round(am_ * 2) / 2);
    var pr = g.probs; try { if(typeof pr === 'string') pr = JSON.parse(pr); } catch(e){ pr = null; }
    var pct = Array.isArray(pr) && pr.length === 4 ? Math.round(Math.max.apply(null, pr)) : null;
    var f = fdLine(g), one = function(x){ return (Math.round(x * 2) / 2).toFixed(1); };
    var swp = sides(g, st || {}).sw;   /* owner 11/27: away on the left, home on the right - these two score lines read the way the header above them does */
    var row = function(lab, a, b, tail){ return '<span class="pj"><b>' + lab + '</b><em>' + (swp ? esc(g.b) + ' ' + one(b) + ' – ' + one(a) + ' ' + esc(g.a) : esc(g.a) + ' ' + one(a) + ' – ' + one(b) + ' ' + esc(g.b)) + '</em>' + (tail ? '<i>' + tail + '</i>' : '') + '</span>'; };
    var fdTail = f ? esc((f.sp < 0 ? g.b + ' ' + f.sp : g.a + ' ' + (-f.sp)) + ' · o/u ' + f.tot) : '';
    var out = row('Model', ma, mb, esc(pick + ' · o/u ' + one(ma + mb))) + (f ? row('FanDuel', f.pa, f.pb, fdTail) : '');
    var injs = [[g.a, g.ia], [g.b, g.ib]].filter(function(x){ return x[1] && Math.abs(x[1].pts) >= 0.5; });   // 11/5: injury-adjusted model score (every adjustment is in the score; only 0.5+ pt ones get a note)
    // owner 11/5: the score is injury-adjusted silently - no note
    if(st !== 'in' && st !== 'post' && g.most) out += '<span class="pj lk"><b>Likeliest</b><em>' + esc(g.most) + (pct != null ? ' (' + pct + '%)' : '') + '</em><i>by FanDuel line</i></span>';
    return out + infoLine(g);
  }
  function drawDrill(){
    if(!DRILL) return; var gid = DRILL.gid, js = SUMM[gid], g = games[gid], s = STATE[gid] || {}; var box = $('#lvdrill');
    var tabs = ['box', 'plays', 'scoring'].map(function(t){ return '<button type="button" class="dtab' + (DRILL.tab === t ? ' on' : '') + '" data-t="' + t + '">' + ({box: 'Box score', plays: 'Play by play', scoring: 'Scoring'})[t] + '</button>'; }).join('');
    var body = !js ? '<p class="none">Loading from ESPN…</p>' : DRILL.tab === 'box' ? drillBox(js, gid) : DRILL.tab === 'plays' ? drillPlays(js, gid) : drillScoring(js);
    box.innerHTML = '<div class="dwrap"><div class="dhd"><div class="dt">' + badge(g.a, g.ca) + ' ' + g.a + ' <b>' + (s.sa != null ? s.sa : '–') + '–' + (s.sb != null ? s.sb : '–') + '</b> ' + g.b + ' ' + badge(g.b, g.cb) + '<small>' + (s.st === 'in' ? '<span class="lvtag">Live</span> ' + esc(s.det || '') : s.st === 'post' ? 'Final' : '') + ' · refreshes every 10 s</small></div><button type="button" class="dclose" aria-label="Close">×</button></div>' + (s.st === 'in' && js ? gamecast(gid) : '') + '<div class="dtabs">' + tabs + '</div><div class="dbody">' + body + '</div></div>';
    var keepScroll = DRILL.sy, bodyEl = box.querySelector('.dbody'); if(keepScroll != null && bodyEl) bodyEl.scrollTop = keepScroll;
    if(bodyEl) bodyEl.addEventListener('scroll', function(){ if(DRILL) DRILL.sy = bodyEl.scrollTop; }, {passive: true});
    if(box.hidden){ box.hidden = false; LOCKY = window.scrollY || 0; document.body.style.top = (-LOCKY) + 'px'; document.body.classList.add('drillopen'); }
  }
  function openDrill(gid, tab){ DRILL = {gid: gid, tab: tab || (DRILL && DRILL.tab) || 'box', sy: 0}; drawDrill(); if(!SUMM[gid]){ lastBox[gid] = 0; busy[gid] = false; pullBox(gid); } try { history.replaceState(null, '', '#box-' + gid); } catch(e){} }
  var LOCKY = 0;
  function closeDrill(){ DRILL = null; var box = $('#lvdrill'); box.hidden = true; box.innerHTML = ''; document.body.classList.remove('drillopen'); document.body.style.top = ''; window.scrollTo(0, LOCKY); try { history.replaceState(null, '', location.pathname + location.search); } catch(e){} }
  document.addEventListener('click', function(ev){
    var b = ev.target.closest('.drill'); if(b){ openDrill(b.dataset.g); return; }
    if(ev.target.closest('.dclose') || (ev.target.id === 'lvdrill')){ closeDrill(); return; }
    var t = ev.target.closest('.dtab'); if(t && DRILL){ DRILL.tab = t.dataset.t; DRILL.sy = 0; drawDrill(); return; }
    var tb = ev.target.closest('.tmb'); if(tb && DRILL){ DRILL.team = tb.dataset.tm; DRILL.sy = 0; drawDrill(); } });
  document.addEventListener('keydown', function(ev){ if(ev.key === 'Escape' && DRILL) closeDrill(); });
  (function(){ var m = (location.hash || '').match(/^#box-([A-Z]{2,3}-[A-Z]{2,3})$/); if(m && games[m[1]]) setTimeout(function(){ openDrill(m[1]); }, 1200); })();
  (function(){ var m = (location.hash || '').match(/^#lv-([A-Z]{2,3}-[A-Z]{2,3})$/); if(m && games[m[1]]) setTimeout(function(){ jumpTo(m[1]); }, 700); })();
  // ---- polling: scoreboard (BSLive) + one summary call per live game every 30 s ----
  var busy = {};
  function pullBox(gid){
    var s = STATE[gid]; if(!s || !s.eid || busy[gid] || !window.fetch) return; if(lastBox[gid] && Date.now() - lastBox[gid] < 11000) return;   // owner 11/5: box score / Gamecast every ~10 s while live
    busy[gid] = true; BOXTRY[gid] = (BOXTRY[gid] || 0) + 1;
    fetch('https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=' + s.eid, {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(js){
      busy[gid] = false; lastBox[gid] = Date.now(); if(!js) return; SUMM[gid] = js; cacheSave(); if(DRILL && DRILL.gid === gid) drawDrill(); var pb = parseBox(js); Object.keys(pb.box).forEach(function(k){ BOX[k] = pb.box[k]; }); if(Object.keys(pb.box).length) HAVE[gid] = 'espn'; if(pb.first) FIRST[gid] = pb.first; render();
    }).catch(function(){ busy[gid] = false; lastBox[gid] = Date.now(); });
  }
  // ---- speed (owner 11/5: "this whole page seems like it takes a while to load") ----
  // 1) last scores + summaries of live games are kept for 10 minutes, so a reload paints the scores, box and Gamecast at once and ESPN refreshes them;
  // 2) a live game's summary is requested at load in parallel with the scoreboard (its ESPN id is remembered), not after it.
  var CKEY = 'bs_live_cache_w' + D.week;
  function cacheSave(){ try { var keepS = {}; Object.keys(STATE).forEach(function(g){ var x = STATE[g]; if(x && (x.st === 'in' || x.st === 'post')) keepS[g] = x; });
    var keepJ = {}; Object.keys(SUMM).forEach(function(g){ if(STATE[g] && STATE[g].st === 'in') keepJ[g] = SUMM[g]; });
    localStorage.setItem(CKEY, JSON.stringify({t: Date.now(), state: keepS, summ: keepJ})); } catch(e){ try { localStorage.removeItem(CKEY); } catch(e2){} } }
  (function(){ try { var c = JSON.parse(localStorage.getItem(CKEY) || 'null'); if(!c || Date.now() - c.t > 600000) return;
    Object.keys(c.state || {}).forEach(function(g){ if(!STATE[g]) STATE[g] = c.state[g]; });
    Object.keys(c.summ || {}).forEach(function(g){ SUMM[g] = c.summ[g]; var pb = parseBox(c.summ[g]); Object.keys(pb.box).forEach(function(k){ BOX[k] = pb.box[k]; }); if(Object.keys(pb.box).length) HAVE[g] = 'espn'; if(pb.first) FIRST[g] = pb.first; });
    withFinals(STATE);
    render(); Object.keys(STATE).forEach(function(g){ if(STATE[g] && STATE[g].st === 'in'){ lastBox[g] = 0; pullBox(g); } }); } catch(e){} })();
  // which games need ESPN's box score: one in play, always; a final only when the build's finals do not cover it, or the reader is looking
  // at a leg they cannot grade (first TD, longest reception). One good copy of a final box is enough; a failed try waits a minute.
  function wantBox(gid){ var s = STATE[gid]; if(!s || !s.eid) return false; if(s.st === 'in') return true;
    if(s.st !== 'post' || HAVE[gid] === 'espn' || (BOXTRY[gid] || 0) >= 6) return false;
    if(lastBox[gid] && Date.now() - lastBox[gid] < 60000) return false;
    return !(FB[gid] && FB[gid].box) || !!NEEDSUM[gid]; }
  function pullWanted(){ order.forEach(function(gid){ if(wantBox(gid)) pullBox(gid); }); }
  // The shared score feed stops asking once every started game has a final in the build (right for the boards). This page still wants the
  // feed once: it carries each finished game's ESPN id, which the box score & plays view needs, and the box score when the build has none.
  var SBASK = 0;
  function askScores(){ if(SBASK && Date.now() - SBASK < 3e5) return; if(!order.some(function(gid){ var s = STATE[gid]; return s && s.st === 'post' && !s.eid; })) return;
    SBASK = Date.now(); if(window.BSLive.refresh) window.BSLive.refresh(); }
  /* owner 11/29 1:59 PM: "can we add an animation or something for a little when a touchdown happens on the live page?" - between two
     live updates a minute or two apart, a team's score going up by 6 to 9 is a touchdown (a field goal is 3, a safety 2). The game's card
     gets a short celebration in the scoring team's colors and a toast at the top of the screen says it, for about four seconds. Nothing
     on the first update after the page opens (the scores it remembers may be hours old), and no motion for readers who ask for less. */
  var TDPREV = null;
  function tdCheck(prev, next){ var out = []; if(!prev) return out;
    Object.keys(next || {}).forEach(function(gid){ var a = prev[gid], b = next[gid], g = games[gid]; if(!a || !b || !g || b.st === 'pre') return;
      [['sa', g.a], ['sb', g.b]].forEach(function(x){ var o = +a[x[0]], n = +b[x[0]]; if(a[x[0]] === '' || a[x[0]] == null || isNaN(o) || isNaN(n)) return; var d = n - o; if(d >= 6 && d <= 9) out.push({gid: gid, tm: x[1]}); }); });
    return out; }
  function celebrate(gid, tm){ var g = games[gid]; if(!g) return; var col = tm === g.a ? g.ca : g.cb, s = STATE[gid] || {}, other = tm === g.a ? g.b : g.a, sc = s.sa != null && s.sb != null ? (tm === g.a ? s.sa + '–' + s.sb : s.sb + '–' + s.sa) : '';
    var card = document.getElementById('lv-' + gid);
    if(card){ var old = card.querySelector(':scope > .tdcel'); if(old) old.remove();
      var c = document.createElement('div'); c.className = 'tdcel'; c.setAttribute('aria-hidden', 'true'); c.style.setProperty('--c1', col[0]); c.style.setProperty('--c2', col[1] || col[0]);
      var bits = ''; for(var i = 0; i < 18; i++) bits += '<i style="--x:' + Math.round(Math.random() * 100) + '%;--d:' + (Math.random() * 0.5).toFixed(2) + 's;--r:' + Math.round(Math.random() * 360) + 'deg;--k:' + (i % 2 ? 'var(--c1)' : 'var(--c2)') + '"></i>';
      c.innerHTML = '<div class="tdw">' + badge(tm, col) + '<b>Touchdown</b><span>' + esc(tm) + '</span></div>' + bits; card.appendChild(c);
      setTimeout(function(){ c.classList.add('out'); setTimeout(function(){ c.remove(); }, 500); }, 3800); }
    var t = document.getElementById('tdtoast'); if(!t){ t = document.createElement('div'); t.id = 'tdtoast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.style.setProperty('--c1', col[0]); t.style.setProperty('--c2', col[1] || col[0]);
    t.innerHTML = '<a href="#lv-' + gid + '">' + badge(tm, col) + '<b>Touchdown ' + esc(tm) + '</b>' + (sc ? '<span>' + esc(tm) + ' ' + esc(sc) + ' ' + esc(other) + '</span>' : '') + '</a>';
    t.classList.remove('on'); void t.offsetWidth; t.classList.add('on'); clearTimeout(t._h); t._h = setTimeout(function(){ t.classList.remove('on'); }, 4200); }
  window.bsCelebrate = celebrate;   // for the tests
  window.BSLive.start(D.games.map(function(g){ return {gid: g.gid, a: g.a, b: g.b, ko: g.ko, fin: g.fin}; }), function(m){
    var tds = [], tnow = Date.now(); if(TDPREV && tnow - TDPREV.t < 3 * 60e3) tds = tdCheck(TDPREV.s, m); TDPREV = {t: tnow, s: JSON.parse(JSON.stringify(m || {}))};
    STATE = withFinals(m); render(); cacheSave();
    tds.forEach(function(x, i){ setTimeout(function(){ celebrate(x.gid, x.tm); }, i * 1200); });
    pullWanted(); askScores();
  });
  $('#lv').addEventListener('click', function(ev){
    if(ev.target.id === 'logshare'){ shareWeek(ev.target); return; }
    if(ev.target.id === 'logcopy' || ev.target.id === 'logcsv'){ var rows = window.__BSLOG || []; var hdr = ['week', 'game', 'player', 'market', 'line', 'fd_odds', 'model_pct', 'result', 'final_stat', 'slips'];
      if(ev.target.id === 'logcsv'){ var csv = [hdr].concat(rows).map(function(r){ return r.map(function(v){ return '"' + String(v).replace(/"/g, '""') + '"'; }).join(','); }).join('\n'); var a = document.createElement('a'); a.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv); a.download = 'betsweep-week' + D.week + '-log.csv'; document.body.appendChild(a); a.click(); a.remove(); }
      else { var txt = 'BetSweep week ' + D.week + ' log\n' + rows.map(function(r){ return r[7] + ' · ' + r[2] + ' ' + r[3] + ' ' + r[4] + '+ (' + am(r[5]) + ', model ' + r[6] + '%)' + (r[8] ? ' · ' + r[8] : ''); }).join('\n'); (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(function(){ ev.target.textContent = 'Copied'; setTimeout(function(){ ev.target.textContent = 'Copy as text'; }, 1500); }).catch(function(){ prompt('Copy your log:', txt); }); }
      return; }
    var ad = ev.target.closest('.add'); if(ad){ openAddMenu(ad, ad.dataset.k, ad.dataset.gm); return; }
    var rm = ev.target.closest('.rm'); if(rm){ toggleIn(rm.dataset.sid, rm.dataset.k, rm.dataset.gm); return; }
    var wsb = ev.target.closest('.winshare'); if(wsb){ var wsl = slipById(wsb.dataset.sid); if(wsl) winCard(wsl, wsb); return; }
    var dl = ev.target.closest('.slipdel'); if(dl){ var sx = slipById(dl.dataset.sid); if(!sx) return; if(!confirm((sx.builder ? 'Clear' : 'Delete') + ' "' + sx.name + '"?')) return; if(sx.builder){ SLIP = {}; BKEYS = []; saveBuilderSlip(); saveBuilderG({}); } else { SLIPS = SLIPS.filter(function(x){ return x.id !== sx.id; }); saveSlips(); } loadSlips(); render(); return; }
    var st = ev.target.closest('.star'); if(st){ var k = st.dataset.k; if(STARS[k]) delete STARS[k]; else STARS[k] = true; saveStars(); render(); return; }
    var stg = ev.target.closest('.sliptog'); if(stg){ var sk2 = 'slip|' + stg.dataset.sid; OPEN[sk2] = stg.getAttribute('aria-expanded') !== 'true'; try { localStorage.setItem('bs_live_open', JSON.stringify(Object.keys(OPEN).filter(function(k){ return /^slip\|/.test(k) && OPEN[k] === true; }))); } catch(e){} render(); return; }
    var tfb = ev.target.closest('.tfb'); if(tfb){ var tg = tfb.dataset.g, tt = tfb.dataset.t; TF[tg] = TF[tg] === tt ? null : tt; render(); return; }
    var hb = ev.target.closest('.hubb'); if(hb){ var nk = hb.dataset.hub; if(HUB === '__chg'){ CHG_SEEN = new Date().toISOString(); try { localStorage.setItem('bs_chg_seen', CHG_SEEN); } catch(e){} } HUB = HUB === nk ? '' : nk; try { localStorage.setItem('bs_live_hub', HUB); } catch(e){} render(true); return; }
    var sh = ev.target.closest('.subtog'); if(sh){ var sk = sh.dataset.g; OPEN[sk] = sh.getAttribute('aria-expanded') !== 'true'; render(); return; }
    var sth = ev.target.closest('.setlh'); if(sth){ OPEN.__setl = sth.getAttribute('aria-expanded') !== 'true'; try { localStorage.setItem('bs_live_setlopen', OPEN.__setl ? '1' : '0'); } catch(e){} render(); return; }
    var h = ev.target.closest('.ghd2'); if(!h || h.classList.contains('static')) return; if(h.dataset.g === '__slips'){ OPEN.__slips = h.getAttribute('aria-expanded') !== 'true'; try { localStorage.setItem('bs_live_slipsopen', OPEN.__slips ? '1' : '0'); } catch(e){} render(); return; } var gid = h.dataset.g; if(gid === '__log'){ OPEN.__log = OPEN.__log !== true; render(); return; } if(gid === '__season'){ OPEN.__season = OPEN.__season !== true; render(); return; } if(gid === '__chg'){ OPEN.__chg = OPEN.__chg !== true; if(!OPEN.__chg){ CHG_SEEN = new Date().toISOString(); try { localStorage.setItem('bs_chg_seen', CHG_SEEN); } catch(e){} } render(); return; } var cur = h.getAttribute('aria-expanded') === 'true'; OPEN[gid] = !cur; render(); });   // owner 11/1 cleanup: the header knows its own state (empty live games and the Final group start folded)
  // slip name / ticket price / stake edits (change event: typing must not re-render under the cursor)
  $('#lv').addEventListener('change', function(ev){
    var t = ev.target, id = t.dataset.sid; if(!id) return; var sx = slipById(id); if(!sx) return;
    var set = function(k, v){ if(sx.builder){ BMETA[k] = v; saveBMeta(); } else { sx[k] = v; saveSlips(); } };
    if(t.classList.contains('slipname')) set('name', t.value.trim() || sx.name);
    if(t.classList.contains('slipodds')) set('odds', parseOdds(t.value));
    if(t.classList.contains('slipstake')){ var v = parseFloat(String(t.value).replace(/[^\d.]/g, '')); set('stake', v > 0 ? v : null); }
    if(t.classList.contains('slipco')){ var cv = parseFloat(String(t.value).replace(/[^\d.]/g, '')); set('co', cv > 0 ? cv : null); set('cot', cv > 0 ? Date.now() : null); }
    if(t.classList.contains('sliphedge')) set('ho', parseOdds(t.value));
    loadSlips(); render(true); });
  $('#lv').addEventListener('keydown', function(ev){ if(ev.key === 'Enter' && ev.target.dataset && ev.target.dataset.sid){ ev.target.blur(); } });
  // + menu: which slip to put the leg in
  var MENU = null; function closeMenu(){ if(MENU){ MENU.remove(); MENU = null; } }
  function openAddMenu(btn, k, gid){
    closeMenu(); var l = (gid && KEYG[k] && KEYG[k][gid]) || LEGIDX[k], inx = (l && legSlips(l)) || []; var m = document.createElement('div'); m.className = 'addmenu';
    var h = '<small>' + esc(l ? legText(l) + (shared(k) ? ' (' + matchup(l.g) + ')' : '') : k) + '</small>';
    h += '<button type="button" data-sid="builder" class="' + (inx.indexOf('builder') >= 0 ? 'in' : '') + '">' + esc(BMETA.name || 'Builder slip') + '</button>';
    SLIPS.forEach(function(sx){ h += '<button type="button" data-sid="' + esc(sx.id) + '" class="' + (inx.indexOf(sx.id) >= 0 ? 'in' : '') + '">' + esc(sx.name) + '</button>'; });
    h += '<button type="button" data-sid="__new" class="new">+ New slip…</button>';
    m.innerHTML = h; document.body.appendChild(m); MENU = m;
    var r = btn.getBoundingClientRect(); var left = Math.min(r.left + window.scrollX, window.scrollX + window.innerWidth - m.offsetWidth - 8); m.style.left = Math.max(8, left) + 'px'; m.style.top = (r.bottom + window.scrollY + 4) + 'px';
    m.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if(!b) return; var id = b.dataset.sid; closeMenu();
      if(id === '__new'){ var nm = prompt('Name this slip', 'Slip ' + (SLIPS.length + 1)); if(nm === null) return; var ns = newSlip(nm.trim(), [k], null, null, l ? gmapOf([l]) : null); render(); return; }
      toggleIn(id, k, gid); }); }
  document.addEventListener('click', function(ev){ if(MENU && !ev.target.closest('.addmenu') && !ev.target.closest('.add')) closeMenu(); }, true);
  // ---- import: paste a slip (one leg per line) and match it to this week's legs ----
  var PLAYERS = {}; legs.concat(D.extra || []).forEach(function(l){ if(l.gl) return; var n = norm(l.pl); if(!PLAYERS[n]) PLAYERS[n] = {name: l.pl, tm: l.tm, g: l.g, legs: []}; PLAYERS[n].legs.push(l); });
  var TEAMS = {}; D.games.forEach(function(g){ [[g.a, g.na], [g.b, g.nb]].forEach(function(t){ TEAMS[t[0].toLowerCase()] = t[0]; TEAMS[norm(t[1])] = t[0]; }); });
  function matchLine(raw){
    var t = raw.replace(/[•·|\/@]/g, ' ').replace(/\bvs\.?\b/gi, ' ').replace(/\s+/g, ' ').trim(); if(!t) return null;
    var low = t.toLowerCase().replace(/\.(?!\d)/g, '').replace(/,/g, '').replace(/\s+(jr|sr|ii|iii|iv|v)\b/g, '').replace(/\s+/g, ' ').trim(); var oddsM = low.match(/(^|\s)([+-]\d{3,5})(\s|$)/); var odds = oddsM ? +oddsM[2] : null; low = low.replace(/(^|\s)[+-]\d{3,5}(\s|$)/g, ' ').trim();
    var m = null;
    if(/first (td|touchdown)|1st (td|touchdown)|first scorer/.test(low)) m = 'First TD';
    else if(/anytime|any time|to score|\btd\b|touchdown/.test(low)) m = 'Anytime TD';
    else if(/longest/.test(low)) m = 'Longest Reception';
    else if(/rec(eiving)? ?(yds|yards)|receiving/.test(low)) m = 'Receiving Yards';
    else if(/rush(ing)? ?(yds|yards)|rushing/.test(low)) m = 'Rushing Yards';
    else if(/pass(ing)? ?(yds|yards)|passing/.test(low)) m = 'Passing Yards';
    else if(/receptions?|\brecs?\b|catches/.test(low)) m = 'Receptions';
    else if(/\bover\b|\bunder\b|\bo ?\d|\bu ?\d|total/.test(low)) m = 'Total';
    else if(/moneyline|\bml\b|to win/.test(low)) m = 'Moneyline';
    else if(/[+-] ?\d+(\.\d+)?/.test(low)) m = 'Spread';
    var out = {raw: raw, m: m, odds: odds, leg: null, note: ''};
    if(!m){ out.note = 'could not tell the market'; return out; }
    if(m === 'Total' || m === 'Spread' || m === 'Moneyline'){
      var tm = null; Object.keys(TEAMS).sort(function(a, b){ return b.length - a.length; }).some(function(k){ if(new RegExp('(^|\\s)' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(\\s|$)').test(low)){ tm = TEAMS[k]; return true; } return false; });
      if(!tm){ out.note = 'no team found'; return out; }
      var cands = legs.concat(D.extra || []).filter(function(l){ return l.gl && l.m === m && (l.tm === tm || (m === 'Total' && l.opp === tm)); });
      if(m === 'Total'){ var side = /\bunder\b|\bu ?\d/.test(low) ? 'UNDER' : 'OVER'; cands = cands.filter(function(l){ return l.gl.side === side; }); var nT = low.match(/(\d+(\.\d+)?)/); if(!nT){ out.note = 'no total number'; return out; } out.leg = nearest(cands, +nT[1], out, 1.5); }
      else if(m === 'Spread'){ cands = cands.filter(function(l){ return l.gl.side === tm; }); var nS = low.match(/([+-]) ?(\d+(\.\d+)?)/); if(!nS){ out.note = 'no spread number'; return out; } out.leg = nearest(cands, (nS[1] === '-' ? -1 : 1) * +nS[2], out, 1.5); }
      else { cands = cands.filter(function(l){ return l.gl.side === tm; }); out.leg = cands[0] || null; if(!out.leg) out.note = 'no moneyline on the board'; }
      return out; }
    // player prop: last name as a whole word, first name / initial to break ties
    var words = low.split(' ');
    var hits = Object.keys(PLAYERS).filter(function(n){ var p = n.split(' '); var last = p[p.length - 1]; return last.length > 2 && words.indexOf(last) >= 0 && PLAYERS[n].legs.some(function(l){ return l.m === m; }); });
    if(hits.length > 1){ var h2 = hits.filter(function(n){ var f = n.split(' ')[0]; return words.indexOf(f) >= 0 || words.some(function(w){ return w.length <= 2 && f.charAt(0) === w.charAt(0); }); }); if(h2.length) hits = h2; }
    if(!hits.length){ out.note = 'no player with that market on this week\'s board'; return out; }
    if(hits.length > 1){ out.note = 'ambiguous: ' + hits.map(function(n){ return PLAYERS[n].name; }).join(' / '); return out; }
    var P = PLAYERS[hits[0]]; var cands2 = P.legs.filter(function(l){ return l.m === m; });
    if(m === 'Anytime TD' || m === 'First TD'){ out.leg = cands2[0]; return out; }
    var nm = low.replace(new RegExp(hits[0].split(' ').join('|'), 'g'), ' ').match(/(\d+(\.\d+)?)/); if(!nm){ out.note = 'no line number'; return out; }
    out.leg = nearest(cands2, +nm[1], out, m === 'Receptions' ? 1 : 10); return out; }
  function nearest(cands, want, out, tol){
    if(!cands.length){ out.note = 'not priced on the board'; return null; }
    var ex = cands.filter(function(l){ return Math.abs(l.ln - want) < 0.01; }); if(ex.length) return ex[0];
    var best = cands.slice().sort(function(a, b){ return Math.abs(a.ln - want) - Math.abs(b.ln - want); })[0];
    if(Math.abs(best.ln - want) > tol){ out.note = 'line ' + want + ' not on the board (closest ' + best.ln + ')'; return null; }
    out.note = 'closest line on the board: ' + best.ln + ' (you had ' + want + ')'; return best; }
  var IMPM = [];
  function runImport(){ var txt = $('#imptxt').value; IMPM = txt.split(/\n/).map(matchLine).filter(Boolean);
    var ok = IMPM.filter(function(x){ return x.leg; });
    $('#implist').innerHTML = IMPM.length ? IMPM.map(function(x){ var cls = x.leg ? (x.note ? 'near' : 'ok') : 'no'; return '<li class="' + cls + '"><i>' + (x.leg ? (x.note ? '≈' : '✓') : '✗') + '</i><span>' + (x.leg ? '<b>' + esc(legText(x.leg)) + '</b> <small>' + esc(x.leg.tm) + ' · FD ' + am(x.leg.o) + ' · model ' + pc(x.leg.p) + '</small>' : '<s>' + esc(x.raw) + '</s>') + (x.note ? '<small>' + esc(x.note) + '</small>' : '') + '</span></li>'; }).join('') : '';
    $('#impgo').disabled = !ok.length; $('#impgo').textContent = ok.length ? 'Track ' + ok.length + ' leg' + (ok.length > 1 ? 's' : '') + ' as a slip' : 'Nothing matched yet';
  }
  $('#impopen').addEventListener('click', function(){ var w = $('#impwrap'); w.hidden = !w.hidden; if(!w.hidden) $('#imptxt').focus(); });
  if($('#impnew')) $('#impnew').addEventListener('click', function(){ var nm = prompt('Name this slip', 'Slip ' + (SLIPS.length + 1)); if(nm === null) return; newSlip(nm.trim(), []); render(); window.scrollTo({top: 0, behavior: 'smooth'}); });
  $('#impmatch').addEventListener('click', runImport); $('#imptxt').addEventListener('input', function(){ clearTimeout(window.__impT); window.__impT = setTimeout(runImport, 400); });
  $('#impgo').addEventListener('click', function(){ var ok = IMPM.filter(function(x){ return x.leg; }); if(!ok.length) return; var keys = [], kept = [], seenI = {}; ok.forEach(function(x){ var k = legKey(x.leg), id = k + '@' + x.leg.g; if(seenI[id]) return; seenI[id] = 1; keys.push(k); kept.push(x.leg); });
    var stake = parseFloat(String($('#impstake').value).replace(/[^\d.]/g, ''));
    newSlip(($('#impname').value || '').trim() || ('Imported slip ' + (SLIPS.length + 1)), keys, parseOdds($('#impodds').value), stake > 0 ? stake : null, gmapOf(kept));
    $('#imptxt').value = ''; $('#impname').value = ''; $('#impodds').value = ''; $('#impstake').value = ''; $('#implist').innerHTML = ''; $('#impgo').disabled = true; $('#impwrap').hidden = true; render(); window.scrollTo({top: 0, behavior: 'smooth'}); });
  $('#lvrefresh').addEventListener('click', function(){ lastBox = {}; window.BSLive.refresh && window.BSLive.refresh(); order.forEach(function(gid){ var s = STATE[gid]; if(s && s.st !== 'pre') pullBox(gid); }); render(); });
  window.addEventListener('pageshow', function(e){ if(e.persisted){ loadSlips(); render(); } });   // owner 10/28: same slip on every page
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible'){ loadSlips(); render(); } });
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.changed){ loadSlips(); render(); } });
  window.addEventListener('storage', function(e){ if(e.key === 'bs_slipk_w' + D.week || e.key === 'bs_slipg_w' + D.week || e.key === SLKEY || e.key === SKEY || e.key === 'bs_fav'){ if(e.key === SKEY){ STARS = {}; try { (JSON.parse(e.newValue || '[]')).forEach(function(k){ STARS[k] = true; }); } catch(x){} } render(); } });
  [].forEach.call(document.querySelectorAll('#lvmode button'), function(){}); document.querySelectorAll('#lvmode button').forEach(function(b){ b.addEventListener('click', function(){ document.querySelectorAll('#lvmode button').forEach(function(x){ x.classList.remove('on'); }); b.classList.add('on'); mode = b.dataset.v; render(); }); });
  // 12/3: the untracked legs landed after the first draw: the indexes that read them are made again and the page drawn once more
  window.__lvMerge = function(){ LEGIDX = {}; KEYG = {}; PLAYERS = {};
    legs.concat(D.extra || []).forEach(function(l){ var k = legKey(l); if(!(k in LEGIDX)) LEGIDX[k] = l; var m = KEYG[k] = KEYG[k] || {}; if(!(l.g in m)) m[l.g] = l; });
    legs.concat(D.extra || []).forEach(function(l){ if(l.gl) return; var n = norm(l.pl); if(!PLAYERS[n]) PLAYERS[n] = {name: l.pl, tm: l.tm, g: l.g, legs: []}; PLAYERS[n].legs.push(l); });
    loadSlips(); render(true); };
  render();
}
"""
stamp = datetime.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%a %-m/%-d %-I:%M %p")
body = f'''<div class="lv">
 <div class="lvbar lvtools"><button type="button" class="rfr" id="impopen">Import a slip</button><button type="button" class="rfr" id="lvrefresh" title="Pull the scores and box scores again now">↻</button><span class="upd" id="upd"></span></div>
 <div class="imp" id="impwrap" hidden><h3>Import a slip</h3><p>One leg per line, the way you'd say it or the way FanDuel shows it: <em>Bijan Robinson 60+ rushing yards</em> · <em>Drake London anytime TD</em> · <em>Commanders -3.5</em> · <em>Over 48.5 SF/WAS</em> · <em>Kittle 4+ receptions</em>. Lines are matched to this week's board; a leg at a line the board doesn't carry is matched to the closest one and marked ≈.</p>
  <textarea id="imptxt" placeholder="Paste or type your legs here…"></textarea>
  <div class="row"><input type="text" class="nm" id="impname" placeholder="Slip name (optional)"><input type="text" class="od" id="impodds" inputmode="numeric" placeholder="+593"><input type="text" class="od" id="impstake" inputmode="decimal" placeholder="stake $"><button type="button" class="rfr" id="impmatch">Match</button><button type="button" class="rfr go" id="impgo" disabled>Nothing matched yet</button></div>
  <ul id="implist"></ul></div>
 <div id="lv"></div>
 <div id="lvdrill" hidden></div>

</div>
<script>window.__LV = {json.dumps(LD, separators=(",", ":"))};</script>
<script>window.__LVM = {json.dumps("/live/" + MORE_NAME)};</script>
<script>{LIVE.LIVE_JS}</script>
<script>{__import__("wincard").js()}</script>
<script>{JS.replace("__HMSET__", __import__("helmets").SET).replace("__HMTEAMS__", ",".join(__import__("helmets").TEAMS))}</script>'''
page = (open(os.path.join(HERE, "template.html")).read()
        .replace("<title>BetSweep Matchup Boards</title>", "<title>BetSweep Live</title>")
        .replace("<h1>Week {{WEEK}} · <b>Matchup Boards</b></h1>", "<h1>Week {{WEEK}} · <b>Live</b></h1>")
        .replace("</style>", CSS + "\n</style>", 1)
        .replace("{{DESC}}", f"What the model likes that has not happened yet. Every tracked Week {WEEK} leg against the live box score, with the model's chance from here. Built {stamp} CT.")
        .replace("{{NAV}}", '<a href="https://claude.ai/artifact/FQVqm3BhG4BfMPd63tRQRa" class="tool">Parlay Builder →</a> ' + " ".join(f'<a href="#lv-{g["gid"]}">{g["a"]}·{g["b"]}</a>' for g in sorted(games, key=lambda g: g.get("ko") or 0))).replace("{{CARDS}}", body)
        .replace("{{LOGO}}", LOGO).replace("{{BANNER}}", BANNER).replace("{{WEEK}}", str(WEEK)).replace("{{STAMP}}", stamp).replace("{{ARCHIVE}}", ""))
page = re.sub(r'<div class="key">.*?</div>\n', '', page, count=1, flags=re.S)
page = page.replace('<div class="grid">', '<div class="grid" style="display:block">', 1)
# the boards' own slip/lock scripts expect board markup; strip them from this page (keep styles)
page = re.sub(r'<script>window.__BSL = /\*SLIPDATA\*/null;</script>\n<script>/\*LIVEJS\*/</script>', '', page)
page = re.sub(r'<script>\n\(function\(\)\{\n  // ---- page betslip.*?\}\)\(\);\n</script>', '', page, flags=re.S)
out = os.path.join(OUT, "live.html"); open(out, "w").write(page)
print(f"wrote {out}: {len(slim)} legs, {len(games)} games, week {WEEK}")
