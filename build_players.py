#!/usr/bin/env python3
"""build_players.py - one page per player at /player/<slug>/ plus a searchable directory at /player/ (owner 10/30: "a page for every
player"). Everything on a page is already in the build - nothing here changes a projection or a price:

  this week's props   every rung the Parlay Builder prices for him (out/builder_data.json): FanDuel price, DraftKings / Hard Rock price
                      where they post the same line, the model % shown on the site (calib blend), book %, edge, and how often he has
                      cleared that line this season (from the nflverse game log - games played only)
  the matchup         his offense's rank vs the opponent's defense rank in each stat he has a prop in (offranks / the sheet's tab)
  the flags           the model's notes on him (flags.py text the builder already carries)
  game log + usage    week by week: snap share, targets, carries, yards, TDs, PPR points; target / carry share season vs last 3
  status              this week's injury report line

Writes out/players/<slug>.html (page bodies, wrapped by build_site.py), out/players/index.html (the directory), out/players/player.css
and out/players/player.js (shared by every page, so each page stays small), and out/players/slugs.json {name: slug} that the other
pages use to link names here. Prints "wrote out/players: N player pages (L with props this week), week W".
Add to betslip writes the same browser key the boards / builder slip uses (bs_slipk_w<W>, keys "player|market|line"), so a leg added here
is in the slip on every page.
"""
import os, re, json, csv, html, math, datetime as dt
import json
import plydata as PD
import fantasy_nav as _FN   # the section tabs (bsTabs) - player pages open on this week's props
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); IN = os.path.join(HERE, "in")
E = html.escape
S = PD.load(HERE); W = S.week
# 12/4: how this week's main lines and projections moved, build by build (projtrail.py, written by build_builder.py)
import projtrail as PT
try: PTRAIL = PT.load(os.path.join(HERE, "out"), W, built=True)   # this build's trail (the builder already appended its point)
except Exception: PTRAIL = None
try:
    import booklinks as BL
except Exception:
    BL = None
CT = ZoneInfo("America/Chicago")

def rank_color(r):   # same scale as the boards / builder (1 = green ... 32 = red)
    t = (r - 1) / 31
    if t < 0.5: h = 140 - 95 * (t / 0.5); l = 0.30 + 0.08 * (t / 0.5)
    else: h = 45 - 45 * ((t - 0.5) / 0.5); l = 0.38 - 0.10 * ((t - 0.5) / 0.5)
    return f"hsl({h:.0f} 62% {l*100:.0f}%)"

def am(o):
    try: o = float(o)
    except Exception: return "—"
    return ("+" if o > 0 else "−") + str(int(abs(round(o))))

def _low(x): return re.sub(r"\bints\b", "INTs", re.sub(r"\btds\b", "TDs", str(x).lower()))   # "pass TDs", "INTs": short market names inside a sentence
def pc(x): return "—" if x is None else f"{100 * x:.0f}%"

def jsround(x): return int(math.floor(float(x) + 0.5))

def legkey(l): return f'{l["pl"]}|{l["m"]}|{jsround(l.get("ln") or 1)}'

# market -> (stat getter over a game-log row, label)
def _stat(m):
    base = m[6:] if m.startswith("Under ") else m
    return {"Receiving Yards": lambda g: g["recy"], "Receptions": lambda g: g["rec"], "Rushing Yards": lambda g: g["rush"],
            "Passing Yards": lambda g: g["pass"], "Rush + Rec Yards": lambda g: g["rush"] + g["recy"], "Anytime TD": lambda g: g["td"],
            "2+ TD": lambda g: g["td"], "3+ TD": lambda g: g["td"],
            # 11/19: the newer markets - a quarterback's page listed no passing-TD rung though the board had priced one since 11/5
            "Passing TDs": lambda g: g.get("ptd", 0), "Completions": lambda g: g.get("cmp", 0), "Interceptions": lambda g: g.get("int", 0),
            "Rush Attempts": lambda g: g.get("car", 0)}.get(base)
QB_START = ("Passing TDs", "Completions", "Interceptions")   # counted over his starts (15+ attempts), the games newmkt.py prices from
def _games_for(m, games):
    base = m[6:] if m.startswith("Under ") else m
    return [g for g in games if (g.get("att") or 0) >= 15] if base in QB_START else games

def cleared(l, games):
    f = _stat(l["m"]); games = _games_for(l["m"], games)
    if not f or not games: return None
    ln = float(l.get("ln") or 1)
    if l["m"] == "2+ TD": ln = 2
    if l["m"] == "3+ TD": ln = 3
    if l["m"].startswith("Under "): hit = sum(1 for g in games if f(g) < ln)
    else: hit = sum(1 for g in games if f(g) >= ln)
    return hit, len(games)

MORDER = ["Passing Yards", "Passing TDs", "Completions", "Interceptions", "Rushing Yards", "Rush Attempts", "Receiving Yards", "Receptions", "Rush + Rec Yards", "Longest Reception", "Anytime TD", "First TD", "2+ TD", "3+ TD",
          "Under Passing Yards", "Under Rushing Yards", "Under Receiving Yards", "Under Receptions"]

# ESPN news link (same rule as the boards: ESPN player news by id from the nflverse roster, else Google News)
_ESPN = {}
try:
    with open(os.path.join(IN, "roster_2026.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            eid = (r.get("espn_id") or "").strip()
            if eid and eid not in ("NA",): _ESPN[PD.norm(r.get("full_name"))] = eid.split(".")[0]
except Exception: pass
def news_url(name):
    eid = _ESPN.get(PD.norm(name))
    if eid: return f"https://www.espn.com/nfl/player/news/_/id/{eid}/{PD.slugify(name)}", "ESPN"
    import urllib.parse
    return "https://news.google.com/search?q=" + urllib.parse.quote(f'"{name}" NFL'), "Google News"

# owner 11/28 1:20 PM (Sleeper's player cards: "I like being able to add the players as favorites, I like seeing OUT if a player's out, or
# IR or Questionable ... I like the other descriptions too age height weight experience"). The facts are the season roster's (in/roster_2026.csv,
# nflverse - the file the jersey numbers come from): birth date, height in inches, weight, years in the league, and status RES = injured reserve.
_BIO = None
def bio_of(p):
    global _BIO
    if _BIO is None:
        _BIO = {}
        try:
            import csv as _csv
            with open(os.path.join(IN, "roster_2026.csv"), newline="", encoding="utf-8") as f:
                for r in _csv.DictReader(f):
                    if r.get("game_type", "REG") not in ("REG", ""): continue
                    k = (PD.norm(r.get("full_name")), r.get("team"))
                    if k not in _BIO or int(r.get("week") or 0) >= int(_BIO[k].get("week") or 0): _BIO[k] = r
        except Exception as e: print("note: roster not read for player bios:", e)
    return _BIO.get((PD.norm(p["name"]), p["team"]))

def bio_row(p):
    r = bio_of(p)
    if not r: return ""
    import datetime as _dt
    cells = []
    try:
        bd = _dt.date.fromisoformat(r["birth_date"]); cells.append(("Age", f"{(_dt.date.today() - bd).days / 365.25:.1f}"))
    except Exception: pass
    try: h = int(float(r["height"])); cells.append(("Height", f"{h // 12}′{h % 12}″"))
    except Exception: pass
    try: cells.append(("Weight", f"{int(float(r['weight']))} lbs"))
    except Exception: pass
    try:
        x = int(float(r["years_exp"])); cells.append(("Exp", "Rookie" if x == 0 else str(x)))
    except Exception: pass
    if not cells: return ""
    return '<dl class="pbio">' + "".join(f'<div><dt>{a}</dt><dd>{E(v)}</dd></div>' for a, v in cells) + '</dl>'

def status_band(p):
    """the band across the top of his card: injured reserve (roster), else this week's report when it is Out, Doubtful or Questionable"""
    r = bio_of(p) or {}
    if r.get("status") == "RES": return '<p class="pband out" role="status"><b>IR</b> Injured reserve</p>', True
    st = p.get("status")
    if st and st[0] in ("Out", "Doubtful", "Questionable"):
        inj = st[2] or ""; m = re.search(r"(?:Out|Doubtful|Questionable)\s*\(([^)]{2,30})\)", inj)
        short = m.group(1).strip() if m else ("" if re.match(r"^[A-Z ]+:", inj) else re.split(r" - |; |\(", inj)[0].strip()[:40])   # "AUTO HOURLY: X: Out (Ankle) - ..." -> "Ankle"
        cls = {"Out": "out", "Doubtful": "dbt", "Questionable": "q"}[st[0]]
        return f'<p class="pband {cls}" role="status"><b>{ {"Out": "OUT", "Doubtful": "D", "Questionable": "Q"}[st[0]] }</b> {(E(short) or "Ruled out") if st[0] == "Out" else E(st[0]) + ((" · " + E(short)) if short else "")}</p>', True
    return "", False

def status_badge(st):
    if not st: return ""
    rep, prac, inj = st
    if rep in ("Out", "Doubtful", "Questionable"):
        cls = {"Out": "out", "Doubtful": "dbt", "Questionable": "q"}[rep]
        short = re.split(r" - |; |\(", inj)[0].strip()[:40] if inj else ""
        return f'<span class="st {cls}" title="{E(inj)}">{E(rep)}{(" · " + E(short)) if short else ""}</span>'
    if prac and not prac.startswith("Full"):
        return f'<span class="st q">{E(prac.replace(" In Practice", "").replace("Participation", "practice"))}{(" · " + E(inj)) if inj else ""}</span>'
    return ""

def pill(tm, o, opp, d):
    if o is None and d is None: return ""
    a = f'<i style="background:{rank_color(o)}">{E(tm)} #{o}</i>' if o is not None else f'<i class="nr">{E(tm)}</i>'
    b = f'<i style="background:{rank_color(d)}">{E(opp)} #{d}</i>' if d is not None else f'<i class="nr">{E(opp)}</i>'
    return f'<span class="mup">{a}<b>vs</b>{b}</span>'

def kick_text(g):
    if not g: return ""
    return E(g.get("kick") or "")

# which players get a page: a prop this week, or a real role this season (2+ games and 4+ PPR / game or 25%+ snaps)
pages = {}
def _role(k):
    p = S.players[k]; gs = p["games"]; u = S.usage(k, [g["w"] for g in gs]) if gs else None
    return bool(u and u["n"] >= 2 and ((u["ppr"] or 0) >= 4 or (u["snap"] or 0) >= 0.25))
# audit 11/10: one page per player. A traded player's earlier-team entry (plydata marks it "old") has no page of its own; if he earned a
# page there, his current entry keeps it (two games for the new team are not needed again).
_earned = {S.players[k].get("id") for k in S.players if S.players[k].get("old") and S.players[k].get("id") and _role(k)}
for k, p in S.players.items():
    if p.get("old"): continue
    if p["legs"] or p.get("nm") or _role(k) or (p.get("id") and p["id"] in _earned):
        pages[k] = p
by_team = {}
for k, p in pages.items(): by_team.setdefault(p["team"], []).append(k)

PCSS = r""".hrlw{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),560px));gap:12px;padding:10px 12px 4px}
.hrl{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 12px 8px;min-width:0}
.hrl figcaption{display:flex;flex-direction:column;gap:2px;margin-bottom:8px} .hrl .mk{font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.hrl .ct{font-size:15px;color:var(--ink);line-height:1.3} .hrl .ct b{font-family:var(--display);font-size:19px} .hrl .ct small{display:block;color:var(--mute);font-size:12px}
.hrl .plot{position:relative;height:176px} .hrl ol{list-style:none;margin:0;padding:0 34px 0 0;height:100%;display:flex;gap:3px;align-items:stretch;position:relative}
.hrl li{flex:1;min-width:0;display:grid;grid-template-rows:16px 1fr 12px 16px;justify-items:center;text-align:center}
.hrl li .v{font-size:10px;font-weight:700;color:var(--ink);font-variant-numeric:tabular-nums;line-height:16px;white-space:nowrap}
.hrl li .c{position:relative;width:100%;display:flex;justify-content:center;align-items:flex-end}
.hrl li .b{width:100%;max-width:22px;border-radius:4px 4px 0 0;background:var(--mute);opacity:.55} .hrl li.ov .b{background:var(--good);opacity:1}
.hrl li .t{position:absolute;left:0;right:0;height:0;border-top:2px solid var(--ink);box-shadow:0 0 0 1px var(--card)}
.hrl li .k{font-size:8px;line-height:12px;color:var(--good)} .hrl li .o{font-size:10px;color:var(--mute);line-height:16px;white-space:nowrap}
.hrl .gr{position:absolute;left:0;right:0;border-top:1px dashed var(--line);pointer-events:none} .hrl .gr i{position:absolute;right:0;top:-7px;font-style:normal;font-size:9.5px;color:var(--mute);background:var(--card);padding-left:3px}
.hrl .g100{top:16px} .hrl .g50{top:calc(16px + (100% - 44px) / 2)}
.hrl .lg{display:flex;flex-wrap:wrap;gap:4px 12px;margin:8px 0 0;font-size:11px;color:var(--mute);line-height:1.4} .hrl .lg span{display:inline-flex;align-items:center;gap:5px}
.hrl .sw{display:inline-block;font-style:normal} .hrl .sw.b{width:10px;height:10px;border-radius:2px 2px 0 0;background:var(--mute);opacity:.55} .hrl .sw.b.g{background:var(--good);opacity:1;margin-left:-3px} .hrl .sw.t{width:14px;border-top:2px solid var(--ink)} .hrl .sw.k{color:var(--good);font-size:9px}
.l10 .l10w{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
.l10c{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 12px 8px;min-width:0}
.l10c figcaption{display:flex;flex-direction:column;gap:2px;margin-bottom:6px} .l10c .mk{font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.l10c .ct{font-size:15px;color:var(--ink);line-height:1.3} .l10c .ct b{font-family:var(--display);font-size:19px} .l10c .ct small{color:var(--mute);font-size:12px;margin-left:4px}
.l10c .plot{position:relative;height:190px} .l10c ol{list-style:none;margin:0;padding:0 48px 0 0;height:100%;display:flex;gap:4px;align-items:stretch}
.l10c li{flex:1;min-width:0;display:grid;grid-template-rows:18px 1fr 16px 18px;justify-items:center;text-align:center}
.l10c li .v{font-size:11px;font-weight:700;color:var(--ink);font-variant-numeric:tabular-nums;line-height:18px}
.l10c li .b{grid-row:2;grid-column:1;align-self:end;width:100%;max-width:26px;border-radius:4px 4px 0 0;background:var(--mute)}
.l10c li.ov .b{background:var(--good)} .l10c li.un .b{background:var(--bad);opacity:.75}
.l10c li .k{font-size:11px;font-weight:800;line-height:16px;color:var(--mute)} .l10c li.ov .k{color:var(--good)} .l10c li.un .k{color:var(--bad)}
.l10c li .o{font-size:10px;color:var(--mute);line-height:18px;letter-spacing:.02em}
.l10c li .pj{grid-row:2;grid-column:1;align-self:end;width:calc(100% + 4px);max-width:30px;border-top:3px solid var(--ink);border-radius:2px;pointer-events:none}
.l10c figcaption{position:relative;padding-right:80px} .l10adj{position:absolute;right:0;top:0;display:flex;gap:6px;align-items:center}
.l10adj .l10b{width:34px;height:34px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:20px;line-height:1;font-weight:700;cursor:pointer;touch-action:manipulation}
.l10adj .l10x{border:0;background:none;color:var(--mute);font-size:12px;text-decoration:underline;padding:0 2px;cursor:pointer;position:absolute;right:18px;top:40px;white-space:nowrap}
.l10c .pjc{display:block;margin-top:3px;font-size:12px;line-height:1.35;color:var(--mute)} .l10c .pjc i{display:inline-block;width:14px;height:0;border-top:3px solid var(--ink);border-radius:2px;vertical-align:middle;margin-right:6px}
.l10c .ln{position:absolute;left:0;right:0;border-top:2px dashed var(--ink);pointer-events:none} .l10c .ln i{position:absolute;right:0;top:-9px;font-style:normal;font-size:10.5px;font-weight:700;background:var(--ink);color:var(--bg);border-radius:4px;padding:1px 5px;line-height:1.4}

.pp{max-width:1100px;margin:16px auto 40px}
.pp a{color:var(--ink)}
.pp .crumb{font-size:13.5px;color:var(--mute);margin:0 0 10px;line-height:28px}.pp .crumb a{color:var(--mute);padding:4px 0}
.pp header{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;align-items:center;background:var(--chalk) var(--plays) center/360px 130px repeat;border:1px solid var(--line);border-radius:14px;padding:18px 18px 16px;margin-bottom:14px}
/* 11/28: the player's number, large and faint behind the header, over a wash of his team's colour */
.pp header.pwash{position:relative;overflow:hidden;isolation:isolate;background:linear-gradient(100deg,transparent 46%,color-mix(in srgb,var(--wa,transparent) 34%,transparent)),var(--chalk) var(--plays) center/360px 130px repeat}
.pp header .pnum{position:absolute;right:10px;bottom:-22px;z-index:-1;font-style:italic;font-family:var(--brand);font-weight:800;font-size:132px;line-height:1;letter-spacing:-.04em;color:color-mix(in srgb,var(--ink) 11%,transparent);pointer-events:none;user-select:none}
.pp header .sub .jnum{font-family:var(--display);font-weight:700;color:var(--ink)}
/* owner 11/28 1:20 PM: status band, bio row, favorite star */
.pp .pband{margin:0 0 -1px;padding:7px 14px;border:1px solid var(--line);border-bottom:0;border-radius:14px 14px 0 0;font-size:13.5px;font-weight:600;color:var(--ink);background:var(--chalk);display:flex;align-items:center;gap:8px}
.pp .pband b{font-family:var(--display);font-weight:800;font-size:13px;letter-spacing:.06em;padding:1px 8px;border-radius:999px;color:#fff;background:var(--bad)}
.pp .pband.q b{background:#c98a12} .pp .pband.dbt b{background:#d0602a}
.pp .pband + header{border-top-left-radius:0;border-top-right-radius:0}
.pp header .pbio{grid-column:1 / -1;display:flex;gap:0;margin:6px 0 2px;padding:0} .pp header .pbio div{flex:1;min-width:0;padding:0 10px;border-left:1px solid var(--line)} .pp header .pbio div:first-child{padding-left:0;border-left:0}
.pp header .pbio dt{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)} .pp header .pbio dd{margin:0;font-family:var(--display);font-weight:800;font-size:20px;color:var(--ink);white-space:nowrap}
.pp header .acts button.pfav{display:inline-flex;align-items:center;justify-content:center;width:44px;min-height:44px;margin-left:auto;border:1.5px solid var(--line);border-radius:50%;background:var(--card);color:var(--ink);font-size:22px;line-height:1;cursor:pointer}
.pp header .acts button.pfav[aria-pressed="true"]{border-color:#c98a12;color:#c98a12}
.pmine{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 12px} .pmine b{font-family:var(--display);font-size:14px;letter-spacing:.04em;text-transform:uppercase;margin-right:4px}
.pmine a{display:inline-flex;align-items:center;gap:4px;min-height:36px;padding:0 12px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);text-decoration:none;font-weight:600;font-size:14px} .pmine a small{color:var(--mute);font-weight:500}
@media (max-width:560px){ .pp header .pnum{font-size:104px;bottom:-16px;right:6px} }
.pp .tb{grid-row:1/3;display:inline-flex;align-items:center;justify-content:center;width:56px;height:56px;border-radius:10px;background:var(--p,#333);box-shadow:inset 0 -6px 0 var(--s,#000);color:#fff;font-family:var(--display);font-weight:700;font-size:22px;letter-spacing:.04em}
.pp h1{margin:0;font-family:var(--brand);font-style:italic;font-weight:800;font-size:clamp(28px,5vw,40px);line-height:1;letter-spacing:-.01em}
.pp .sub{display:flex;flex-wrap:wrap;gap:4px 0;align-items:center;color:var(--mute);font-size:13.5px} .pp .sub>*:not(:last-child)::after{content:"·";margin:0 8px;color:var(--mute)} .pp .sub .st{margin-left:0} .pp .sub .st::after{content:none}
.pp .sub b{color:var(--ink);font-weight:600} .pp .sub a{display:inline-flex;align-items:center;min-height:26px;vertical-align:middle}   /* 12/1 audit: the team and opponent links were 19px tall on 416 player pages */
.pp .st{font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;padding:2px 8px;border-radius:3px;color:#fff;background:var(--warn)}
.pp .st.out{background:var(--red)} .pp .st.dbt{background:#b3372b} .pp .st.q{background:var(--warn);color:#0f141c}
.pp .acts{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.pp .acts a{display:inline-flex;align-items:center;min-height:36px;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;text-decoration:none;border:1.5px solid var(--line);background:transparent;border-radius:8px;padding:0 12px;white-space:nowrap}
.pp .acts a.pri{background:var(--red);border-color:var(--red);color:#fff}
.pp .acts a:hover{border-color:var(--red)}
.pp section{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 14px;overflow:hidden}
.pp h2{margin:0;padding:12px 14px;border-bottom:1px solid var(--line);font-family:var(--display);font-weight:700;letter-spacing:.01em;text-transform:none;font-size:18px;display:flex;gap:10px;align-items:baseline}
.pp h2 small{font-family:var(--body);font-weight:400;letter-spacing:0;text-transform:none;color:var(--mute);font-size:12.5px}
.pp .tw{overflow-x:auto}
.pp table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
.pp th,.pp td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
.pp th:first-child,.pp td:first-child{text-align:left}
.pp thead th{font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:11.5px;color:var(--mute)}
.pp tr.mk td{background:color-mix(in srgb,var(--chalk) 70%,transparent);font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:12px;text-align:left;padding:6px 10px}
.pp tr.mk td .mup{margin-left:8px;vertical-align:1px}
.pp tr.mk td .mvt{font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;color:var(--mute);font-size:12px;margin-left:4px}   /* 12/4: how the line / projection moved this week (projtrail.py) */
.pp .e.up{color:var(--good);font-weight:700} .pp .e.dn{color:var(--bad)}
.pp .hr{color:var(--mute)} .pp .hr b{color:var(--ink)}
.pp .bk a{display:inline-block;font-size:12px;font-weight:700;text-decoration:none;padding:4px 9px;border-radius:6px;margin-left:4px;color:#fff;background:#1493ff}
@media (pointer:coarse){ .pp .bk a{padding:9px 11px;margin:2px 0 2px 5px} }
.pp .bk a.dkb{background:#53d337;color:#0b1a07} .pp .bk a.hrb{background:#5b2d8e} .pp .bk a.best{outline:2px solid var(--good);outline-offset:1px}
.pp .add{font:inherit;font-size:16px;font-weight:700;width:28px;height:28px;border-radius:8px;border:1.5px solid var(--red);background:none;color:var(--ink);cursor:pointer;line-height:1;position:relative} .pp .add::after{content:"";position:absolute;inset:-7px} .pp .add:active{background:var(--red);color:#fff}
.pp .add.in{background:var(--red);color:#fff} .pp .add:disabled{opacity:.35;cursor:not-allowed}
.pp .mup{display:inline-flex;align-items:center;gap:3px;font-family:var(--body);font-size:11px;font-weight:700;letter-spacing:0;text-transform:none}
.pp .mup i{font-style:normal;color:#fff;padding:1px 6px;border-radius:3px} .pp .mup i.nr{background:var(--line);color:var(--ink)} .pp .mup b{color:var(--mute);font-weight:600}
.pp ul.fl{list-style:none;margin:0;padding:10px 14px;display:grid;gap:6px}
.pp ul.fl li{font-size:13px;line-height:1.45;padding-left:12px;position:relative}
.pp ul.fl li::before{content:"";position:absolute;left:0;top:7px;width:6px;height:6px;border-radius:50%;background:var(--mute)}
.pp ul.fl li.good::before{background:var(--good)} .pp ul.fl li.bad::before{background:var(--bad)} .pp ul.fl li.watch::before{background:var(--warn)}
.pp ul.fl li b{margin-right:5px} .pp ul.fl li.good b{color:var(--good)} .pp ul.fl li.bad b{color:var(--bad)} .pp ul.fl li.watch b{color:var(--warn)}
.pp .use{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0}
.pp .use div{padding:10px 14px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.pp .use small{display:block;color:var(--mute);font-size:11px;letter-spacing:.06em;text-transform:uppercase}
.pp .use b{font-family:var(--display);font-size:22px} .pp .use em{font-style:normal;font-size:12px;margin-left:6px}
.pp .use em.up{color:var(--good)} .pp .use em.dn{color:var(--bad)}
.pp .bars{display:flex;align-items:flex-end;gap:6px;height:90px;padding:12px 14px 4px}
.pp .bars div{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;font-size:10.5px;color:var(--mute)}
.pp .bars i{display:block;width:100%;max-width:38px;background:var(--red);border-radius:3px 3px 0 0;min-height:2px}
.pp .bars i.lim{background:var(--warn)} .pp .bars span{margin-top:3px}
/* owner 11/28 1:12 PM: every stat box is a button that charts its stat */
.pp .use button.ucell{display:block;text-align:left;font:inherit;color:inherit;background:transparent;border:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:10px 14px;cursor:pointer;min-height:64px;-webkit-tap-highlight-color:transparent}
.pp .use button.ucell[aria-pressed="true"]{background:var(--chalk);box-shadow:inset 0 -3px 0 var(--red)}
.pp .use em.pj{color:var(--mute)}
.pp .usew .ush{margin:12px 14px 0;font-family:var(--display);font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink)} .pp .usew .ush small{font-family:var(--body);text-transform:none;letter-spacing:0;font-weight:400;color:var(--mute);margin-left:6px;font-size:12px}
.pp .usew .uchart{margin:12px 14px 0;font-size:13px;color:var(--mute)} .pp .usew .uchart b{color:var(--ink)}
.pp .bars{position:relative;height:auto} .pp .bars b.bv{font-family:var(--display);font-size:11px;line-height:14px;height:14px;color:var(--ink);font-weight:700;margin-bottom:2px;white-space:nowrap}
.pp .bars em.pl{display:flex;align-items:flex-end;justify-content:center;width:100%;height:80px;flex:none} .pp .bars em.pl i{flex:none}
.pp .bars div > span{display:block;height:14px;line-height:14px;margin-top:3px}
.pp .bars .ubar{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;font:inherit;font-size:10.5px;color:var(--mute);background:none;border:0;padding:0 0 3px;border-radius:6px;cursor:pointer} .pp .bars .ubar:disabled{cursor:default}
.pp .bars .ubar > span{display:block;height:14px;line-height:14px;margin-top:3px} .pp .bars .ubar small.uo{display:block;height:13px;line-height:13px;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.03em;color:var(--ink);opacity:.8}
.pp .bars .ubar[aria-pressed=true]{background:var(--chalk)} .pp .bars .ubar[aria-pressed=true] i{background:var(--ink)} .pp .bars .ubar:focus-visible{outline:2px solid var(--red);outline-offset:1px}
.pp .ugame{margin:6px 14px 12px;border:1.5px solid var(--line);border-radius:10px;padding:10px 12px} .pp .ugame[hidden]{display:none} .pp .ugame p{margin:0 0 8px;display:flex;align-items:center;gap:6px;font-size:14px} .pp .ugame p a{font-weight:700;color:var(--ink)}
.pp .ugame .ugx{margin-left:auto;width:30px;height:30px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:18px;line-height:1;cursor:pointer}
.pp .ugame dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(78px,1fr));gap:8px;margin:0} .pp .ugame dt{font-size:11px;color:var(--mute);text-transform:uppercase;letter-spacing:.06em} .pp .ugame dd{margin:0;font-family:var(--display);font-weight:700;font-size:20px;color:var(--ink)}
.pp .bars .pjl{position:absolute;left:14px;right:14px;margin:0;border-top:2px dashed var(--ink);pointer-events:none}
.pp .note{margin:0;padding:8px 14px 10px;color:var(--mute);font-size:12px;line-height:1.45}
.pp .mates{display:grid;gap:14px;padding:12px 14px 16px}
.pp .mgrp h3{margin:0 0 7px;font-size:12px} .pp .mpos{display:inline-block;font-family:var(--display);font-weight:700;letter-spacing:.08em;font-size:12px;padding:2px 9px;border-radius:6px;background:var(--ink);color:var(--bg)}
.pp .mcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px} @media (max-width:520px){ .pp .mcards{grid-template-columns:1fr 1fr} }
.pp .mcards a{display:flex;flex-direction:column;gap:2px;text-decoration:none;color:var(--ink);border:1.5px solid var(--line);border-radius:10px;padding:8px 10px 9px;background:var(--chalk);min-width:0}
.pp .mcards a:hover,.pp .mcards a:focus-visible{border-color:var(--ink)}
.pp .mcards b{font-family:var(--display);font-weight:700;font-size:16px;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pp .mcards b{font-size:15px} .pp .mcards small{font-size:11px;line-height:1.4;color:var(--mute);display:flex;flex-wrap:wrap;column-gap:8px} .pp .mcards small span{white-space:nowrap} .pp .mcards small span:last-child{color:var(--ink);font-weight:600}
.pp .mcards .msb{display:block;height:4px;border-radius:2px;background:var(--line);margin-top:4px;overflow:hidden} .pp .mcards .msb i{display:block;height:100%;background:var(--red);border-radius:2px}
.pp .none{padding:12px 14px;color:var(--mute);font-size:13px;margin:0}
.pp h2{flex-wrap:wrap}
.pp details.pg{border-top:1px solid var(--line)} .pp details.pg:first-of-type{border-top:0}
.pp details.pg>summary{list-style:none;cursor:pointer;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;padding:11px 14px;background:color-mix(in srgb,var(--chalk) 55%,transparent)}
.pp details.pg>summary::-webkit-details-marker{display:none}
.pp details.pg>summary b.gt{font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:14px}
.pp details.pg>summary b.gt::before{content:"\25B8";display:inline-block;margin-right:7px;color:var(--red);transition:transform .15s}
.pp details.pg[open]>summary b.gt::before{transform:rotate(90deg)}
.pp details.pg>summary .gs{color:var(--mute);font-size:12.5px} .pp details.pg>summary .gs i{font-style:normal;font-weight:700} .pp i.up{color:var(--good)} .pp i.dn{color:var(--bad)}
.pp details.pg>summary .mup{margin-left:auto}
.pp details.pg thead th{background:none}
.pp .rec{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.pp .rec div{padding:10px 14px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.pp .rec small{display:block;color:var(--mute);font-size:11px;letter-spacing:.06em;text-transform:uppercase} .pp .rec b{font-family:var(--display);font-size:24px;margin-right:8px}
.pp .rec i{font-style:normal;font-weight:700} .pp .rec em{font-style:normal;color:var(--mute);font-size:12px}
@media (max-width:640px){
 .pp table.props thead{display:none}
 .pp table.props tr:not(.mk){display:grid;grid-template-columns:1fr auto auto;grid-template-areas:"ln e ad" "bk bk bk" "mp bp hr";gap:6px 10px;padding:9px 12px;border-bottom:1px solid var(--line)}
 .pp table.props tr.mk{display:block} .pp table.props tr.mk td{display:block;white-space:normal;padding:6px 12px}
 .pp table.props td{border:0;padding:0;text-align:left}
 .pp table.props td.ln{grid-area:ln;font-weight:700;font-size:15px;align-self:center} .pp table.props td.e{grid-area:e;align-self:center;font-size:14px}
 .pp table.props td.nmr{color:var(--mute)}   /* 12/5: no model read - the dash in Model and Edge */
 .pp table.props td.ad{grid-area:ad} .pp table.props td.bk{grid-area:bk;white-space:normal} .pp table.props td.bk a:first-child{margin-left:0}
 .pp table.props td.mp{grid-area:mp} .pp table.props td.bp{grid-area:bp} .pp table.props td.hr{grid-area:hr}
 .pp table.props td[data-l]::before{content:attr(data-l) " ";color:var(--mute);font-size:11px;text-transform:uppercase;letter-spacing:.04em}
 .pp table.props td.mp,.pp table.props td.bp,.pp table.props td.hr{font-size:12.5px}
 .pp header{padding:14px} .pp .tb{width:46px;height:46px;font-size:18px}
}
.ppbar{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(var(--bs-tabs,0px) + 12px);z-index:65;display:none;align-items:center;gap:12px;background:var(--ink);color:var(--bg);border-radius:999px;padding:8px 8px 8px 16px;box-shadow:0 8px 24px rgba(0,0,0,.4);font-size:13px;font-weight:600}
.ppbar.on{display:flex} .ppbar a{background:var(--red);color:#fff;text-decoration:none;border-radius:999px;padding:6px 12px;font-weight:700}
/* directory */
.pd{max-width:1100px;margin:16px auto 40px}
.pd h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;letter-spacing:-.01em;line-height:1;margin:0 0 6px} .pd p.m{color:var(--mute);margin:0 0 12px;line-height:1.5;max-width:70ch}
.pd .ctl{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.pd input{flex:1 1 220px;font:inherit;font-size:16px;min-height:42px;padding:8px 12px;border-radius:8px;border:1.5px solid var(--line);background:var(--card);color:var(--ink)}
.pd .pos{display:flex;gap:6px;flex-wrap:wrap}
.pd .pos button{font:inherit;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase;min-height:42px;padding:0 14px;border-radius:8px;border:1.5px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}
.pd .pos button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.pd ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}
.pd li a{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:12px;padding:9px 12px}
.pd li a:hover{border-color:var(--red)}
.pd li .tb{flex:none;display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:7px;background:var(--p,#333);box-shadow:inset 0 -4px 0 var(--s,#000);color:#fff;font-family:var(--display);font-weight:700;font-size:13px}
.pd li b{display:block;font-weight:600} .pd li small{color:var(--mute);font-size:12px}
.pd li .st{margin-left:auto;font-size:10px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;padding:2px 6px;border-radius:3px;background:var(--red);color:#fff}
.pd li .st.q{background:var(--warn);color:#0f141c}
.pd .cnt{color:var(--mute);font-size:12px;margin:8px 0 0} .pd .pdmore{margin:10px 0 0} .pd .pdmore[hidden]{display:none} .pd .pdmore .bsbtn{width:100%} .pd li[hidden]{display:none}
.pd ul:not(.js) li:nth-child(n+31){display:none}   /* until the script has run: the same first 30, so the list does not flash at full length */
"""

# the tab row on a .pp page (player, team, game preview): flush with the cards, a little air under the header
PP_TABS_CSS = """
.pp .fxtabs{margin:0 0 12px} .pp header + .fxanchor + .fxtabs{margin-top:-4px}
"""
PJS = r"""
(function(){
  /* owner 11/28 1:20 PM: a star keeps a player in "your players" - on this device only (bs_favp: [{s, n, t}]), like your team */
  var KEY = 'bs_favp';
  function get(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function paint(){ var a = get(); [].forEach.call(document.querySelectorAll('button.pfav'), function(b){ var on = a.some(function(x){ return x.s === b.getAttribute('data-slug'); });
    b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.firstChild.textContent = on ? '\u2605' : '\u2606'; b.setAttribute('aria-label', (on ? 'Remove ' : 'Add ') + b.getAttribute('data-n') + (on ? ' from' : ' to') + ' your players'); }); }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('button.pfav'); if(!b) return; var s = b.getAttribute('data-slug'), a = get(), had = a.some(function(x){ return x.s === s; });
    a = had ? a.filter(function(x){ return x.s !== s; }) : a.concat([{s: s, n: b.getAttribute('data-n'), t: b.getAttribute('data-t')}]);
    try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(x){} paint(); });
  window.addEventListener('storage', function(e){ if(e.key === KEY) paint(); }); paint();
  /* the Players list: a row of your players above it */
  var pd = document.querySelector('.pd'), a0 = get(); if(pd && a0.length && !document.querySelector('.pmine')){ var row = document.createElement('p'); row.className = 'pmine';
    row.innerHTML = '<b>\u2605 Your players</b>' + a0.map(function(x){ return '<a href="/player/' + encodeURIComponent(x.s) + '/">' + String(x.n).replace(/[&<>"]/g, '') + ' <small>' + String(x.t || '').replace(/[^A-Z]/g, '') + '</small></a>'; }).join('') + '<a href="/watch/"><b>Watchlist \u2192</b></a>';   /* 12/4: their lines this week */
    pd.insertBefore(row, pd.firstChild); }
})();
(function(){
  /* owner 11/28 1:12 PM: a tap on a stat box charts that stat by week; a projection is a dashed line */
  var dj = document.getElementById('usedata'), bx = document.getElementById('ubars'), cap = document.getElementById('uchart'); if(!dj || !bx) return;
  var D = {}; try { D = JSON.parse(dj.textContent); } catch(e){ return; }
  function draw(key){ var S = D.s[key]; if(!S) return; var vs = S.v.filter(function(v){ return v != null; }), top = Math.max.apply(null, vs.concat([S.p || 0, S.pct ? 100 : 0.0001]));
    if(S.pct) top = 100;
    var h = '';
    D.w.forEach(function(w, i){ var v = S.v[i], hh = v == null ? 0 : Math.max(2, Math.round(v / top * 100));
      var o = (D.o || [])[i], g = !!(D.d || [])[i];
      h += '<button type="button" class="ubar" data-i="' + i + '" aria-pressed="' + (SEL === i) + '"' + (g ? '' : ' disabled') + ' title="Week ' + w + (o ? ' vs ' + o : '') + ': ' + (v == null ? (o ? 'no data' : 'did not play') : v + (S.pct ? '%' : '')) + '"><b class="bv">' + (v == null ? '' : (S.pct ? Math.round(v) + '%' : (Math.round(v * 10) / 10))) + '</b><em class="pl"><i style="height:' + hh + '%"></i></em><span>' + (o ? 'W' + w : 'out') + '</span><small class="uo">' + (o || '') + '</small></button>'; });
    if(S.p != null) h += '<p class="pjl" style="bottom:calc(4px + 33px + 80px * ' + Math.min(1, S.p / top) + ')"></p>';
    bx.innerHTML = h; bx.setAttribute('aria-label', S.l + ' by week');
    if(cap) cap.innerHTML = '<b>' + S.l + '</b> by week' + (S.p != null ? ' \u00b7 dashed line: Week ' + D.W + ' projection, <b>' + S.p + '</b>' : '');
    [].forEach.call(document.querySelectorAll('.use button.ucell'), function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-s') === key ? 'true' : 'false'); }); }
  var SEL = -1, gp = document.getElementById('ugame');
  function game(i){ SEL = SEL === i ? -1 : i;   // owner 11/29: tap a bar for that game's full line; tap it again to close
    [].forEach.call(bx.querySelectorAll('.ubar'), function(b){ b.setAttribute('aria-pressed', +b.getAttribute('data-i') === SEL ? 'true' : 'false'); });
    if(!gp) return; var d = SEL < 0 ? null : (D.d || [])[SEL]; if(!d){ gp.hidden = true; gp.innerHTML = ''; return; }
    var e = function(x){ return String(x).replace(/[&<>"]/g, ''); };
    gp.innerHTML = '<p><b>Week ' + D.w[SEL] + '</b> vs <a href="/teams/' + e(D.o[SEL]).toLowerCase() + '/">' + e(D.o[SEL]) + '</a><button type="button" class="ugx" aria-label="Close">\u00d7</button></p><dl>' +
      d.map(function(r){ return '<div><dt>' + e(r[0]) + '</dt><dd>' + e(r[1]) + '</dd></div>'; }).join('') + '</dl>';
    gp.hidden = false; }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('.use button.ucell'); if(b){ draw(b.getAttribute('data-s')); return; }
    var u = e.target.closest && e.target.closest('#ubars .ubar'); if(u){ game(+u.getAttribute('data-i')); return; }
    if(e.target.closest && e.target.closest('#ugame .ugx')) game(SEL); });
  if(D.s.snap) draw('snap');
})();
(function(){
  var wk = document.querySelector('[data-week]'), W = wk ? +wk.getAttribute('data-week') : 0; if(!W) return;
  var KEY = 'bs_slipk_w' + W;
  function get(){ try{ var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; }catch(e){ return []; } }
  function put(a){ try{ localStorage.setItem(KEY, JSON.stringify(a)); }catch(e){} }
  var bar = document.getElementById('ppbar');
  function paint(){ var a = get(), m = {}; a.forEach(function(k){ m[k] = 1; });
    document.querySelectorAll('.pp .add[data-k]').forEach(function(b){ var on = !!m[b.getAttribute('data-k')]; b.classList.toggle('in', on); b.textContent = on ? '✓' : '+'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    if(bar){ bar.classList.toggle('on', a.length > 0); var n = bar.querySelector('b'); if(n) n.textContent = a.length + (a.length === 1 ? ' leg' : ' legs') + ' in your slip'; } }
  document.querySelectorAll('.pp .add[data-k]').forEach(function(b){
    var ko = +b.getAttribute('data-ko') || 0; if(ko && Date.now() >= ko){ b.disabled = true; b.title = 'This game has kicked off'; return; }
    b.addEventListener('click', function(){ var k = b.getAttribute('data-k'), a = get(), i = a.indexOf(k); if(i >= 0) a.splice(i, 1); else a.push(k); put(a); paint(); }); });
  window.addEventListener('storage', paint); paint();
  // directory filter
  var q = document.getElementById('pdq'); if(!q) return;
  var items = [].slice.call(document.querySelectorAll('.pd li')), pos = 'ALL', cnt = document.getElementById('pdcnt');
  // 11/17 (page pass): the list opened with every player on it (34 phone screens). It opens on the first 30 - the players with props this
  // week, biggest roles first - and a search or a position starts short again; one button shows the rest.
  var CAP = 30, all = false, more = document.getElementById('pdmore'), mb = document.getElementById('pdmoreb'), ul = document.querySelector('.pd ul'); if(ul) ul.classList.add('js');
  function f(){ var s = q.value.trim().toLowerCase(), n = 0; items.forEach(function(li){ var ok = (pos === 'ALL' || li.getAttribute('data-pos') === pos) && (!s || li.getAttribute('data-s').indexOf(s) >= 0); if(ok) n++; li.hidden = !ok || (!all && n > CAP); });
    if(more){ more.hidden = all || n <= CAP; mb.textContent = 'Show all ' + n; }
    if(cnt) cnt.textContent = n ? (n > CAP && !all ? 'First ' + CAP + ' of ' + n + ' players' : n + ' player' + (n === 1 ? '' : 's')) : 'Nobody matches that. Try a last name or a team.'; }
  q.addEventListener('input', function(){ all = false; f(); });
  if(mb) mb.addEventListener('click', function(){ all = true; f(); });
  document.querySelectorAll('.pd .pos button').forEach(function(b){ b.addEventListener('click', function(){ pos = b.getAttribute('data-p'); all = false; document.querySelectorAll('.pd .pos button').forEach(function(x){ x.classList.toggle('on', x === b); }); f(); }); });
  try{ var h = new URLSearchParams(location.search).get('q'); if(h){ q.value = h; } }catch(e){}
  f();
})();

(function(){
  /* 12/3 (brief: "adjustable-threshold chart"): on each Last 10 chart, - and + move the line by a step; the bars turn green at or over it,
     the ticks and the count follow, and a link goes back to FanDuel's line (or the average when FanDuel has none) */
  function fmt(x){ return (Math.round(x * 10) / 10).toString(); }
  function paint(f, ln){
    var top = parseFloat(f.getAttribute('data-top')), base = parseFloat(f.getAttribute('data-line')), fd = f.getAttribute('data-fd') === '1', at = Math.abs(ln - base) < 1e-9;
    var lis = f.querySelectorAll('li[data-v]'), n = lis.length, h = 0;
    [].forEach.call(lis, function(li){ var v = parseFloat(li.getAttribute('data-v')), over = v >= ln; if(over) h++;
      if(!fd && at){ li.className = 'na'; li.querySelector('.k').textContent = ''; } else { li.className = over ? 'ov' : 'un'; li.querySelector('.k').textContent = over ? '\u2713' : '\u2013'; } });
    var lab = (!fd && at) ? 'avg ' + (ln >= 10 ? Math.round(ln) : fmt(ln)) : fmt(ln) + '+';
    var el = f.querySelector('.ln'); if(el){ el.style.bottom = 'calc(34px + (100% - 52px) * ' + Math.min(1, ln / top).toFixed(4) + ')'; el.querySelector('i').textContent = lab; }
    var ct = f.querySelector('.ct'), pj = ct.querySelector('.pjc'), pjh = pj ? pj.outerHTML : '';
    if(at) ct.innerHTML = f.__ct0; else ct.innerHTML = 'Cleared <b>' + fmt(ln) + '+</b> in <b>' + h + ' of ' + n + '</b> <small>your line</small>' + pjh;
    f.querySelector('.l10x').hidden = at;
  }
  [].forEach.call(document.querySelectorAll('figure.l10c[data-line]'), function(f){
    f.__ct0 = f.querySelector('.ct').innerHTML; f.__ln = parseFloat(f.getAttribute('data-line'));
    f.querySelector('.l10adj').addEventListener('click', function(ev){
      var b = ev.target.closest('button'); if(!b) return;
      var step = parseFloat(f.getAttribute('data-step')) || 1, top = parseFloat(f.getAttribute('data-top')) / 1.12;
      if(b.classList.contains('l10x')) f.__ln = parseFloat(f.getAttribute('data-line'));
      else { var d = parseInt(b.getAttribute('data-d'), 10), cur = f.__ln, nx = d > 0 ? Math.floor(cur / step + 1e-9) * step + step : Math.ceil(cur / step - 1e-9) * step - step;
        f.__ln = Math.max(step, Math.min(Math.max(step, Math.ceil(top / step) * step), nx)); }
      paint(f, f.__ln);
    });
  });
})();
"""

def team_colors(team):
    g = S.game_of(team)
    if g:
        c = g.get("ca") if g.get("a") == team else g.get("cb")
        if c and len(c) >= 2: return c[0], c[1]
    return "#2b3442", "#141a24"

def head(title, desc):
    link, base = __import__("account")._base_css()
    return f'<title>{E(title)}</title>\n<meta name="description" content="{E(desc)}">\n{link}\n<link rel="stylesheet" href="/player/player.css">\n<style>/* styles: /player/player.css */</style>\n'

PGROUPS = {"td": ("Touchdowns", ["Anytime TD", "First TD", "2+ TD", "3+ TD"]),
           "rec": ("Receiving", ["Receiving Yards", "Receptions", "Longest Reception"]),
           "rush": ("Rushing", ["Rushing Yards", "Rush Attempts", "Rush + Rec Yards"]),
           "pass": ("Passing", ["Passing Yards", "Passing TDs", "Completions", "Interceptions"]),
           "und": ("Unders", ["Under Passing Yards", "Under Rushing Yards", "Under Receiving Yards", "Under Receptions"])}
PORDER = {"QB": ["pass", "rush", "td", "und"], "RB": ["rush", "rec", "td", "und"], "WR": ["rec", "td", "rush", "und"], "TE": ["rec", "td", "rush", "und"]}
TDLAB = {"Anytime TD": "Anytime", "First TD": "First TD", "2+ TD": "2+ TDs", "3+ TD": "3+ TDs"}
def allp(p):
    """12/5: his model-priced legs and his price-only ones (plydata "nm": FanDuel lines the model has no projection for, nmlegs.py)"""
    return p["legs"] + p.get("nm", [])

def _leg_row(p, l, m, lab, played, ko):
    hr = cleared(l, played)
    e = l.get("e"); ecls = "up" if (e or 0) > 0 else "dn"
    if l.get("nm"):   # 12/5: no model read - a dash where the model's chance and the edge go
        mcell = '<td class="mp nmr" data-l="Model" title="No model read: the model has no projection for him this week">—</td>'
        ecell = '<td class="e nmr" data-l="Edge">—</td>'
    else:
        mcell = f'<td class="mp" data-l="Model">{pc(l.get("p"))}</td>'
        ecell = f'<td class="e {ecls}" data-l="Edge">{("+" if (e or 0) >= 0 else "")}{(e or 0) * 100:.1f}</td>'
    fd = (l.get("fd") or {}).get("u")
    bk = (f'<a href="{E(fd)}" target="_blank" rel="noopener" title="Open FanDuel with this leg">FD {am(l["o"])}</a>' if fd else f'<span class="hr">FD {am(l["o"])}</span>')
    if BL:
        try: bk += BL.buttons([l], price=True)
        except Exception: pass
    return (f'<tr><td class="ln">{E(lab)}</td><td class="bk">{bk}</td>{mcell}<td class="bp" data-l="Book">{pc(l.get("bk"))}</td>'
            f'{ecell}'
            f'<td class="hr" data-l="Season">{("<b>" + str(hr[0]) + "</b>/" + str(hr[1])) if hr else "—"}</td>'
            f'<td class="ad"><button type="button" class="add" data-k="{E(legkey(l))}" data-ko="{ko}" aria-label="Add {E(p["name"])} {E(m)} {E(lab)} to betslip">+</button></td></tr>')

# ---------- alpha plan step 6 (owner 11/16): the page leads with a picture - his last games against this week's FanDuel line ----------
# One small bar chart per main market for his position: a bar a game (oldest to newest, up to ten), the line drawn across, each bar
# marked over or under it by colour AND by a tick or a dash under the bar, and the count in words. The line is the FanDuel rung priced
# closest to even money this week; with no props on the board the season average is drawn instead and nothing is called a hit.
L10_MARKETS = {"QB": ["Passing Yards", "Passing TDs", "Rushing Yards"], "RB": ["Rushing Yards", "Receiving Yards", "Receptions"], "WR": ["Receiving Yards", "Receptions"], "TE": ["Receiving Yards", "Receptions"]}
L10_UNIT = {"Passing Yards": "passing yards", "Passing TDs": "passing TDs", "Rushing Yards": "rushing yards", "Receiving Yards": "receiving yards", "Receptions": "catches"}
def _imp(o):
    try: o = float(o); return 100 / (o + 100) if o > 0 else -o / (-o + 100)
    except Exception: return None
def last10_block(p):
    gs_all = sorted(p["games"] + p.get("prev_games", []), key=lambda g: g["w"])[-10:]
    if len(gs_all) < 2: return ""
    charts = []
    for m in L10_MARKETS.get(p["pos"], []):
        gs = _games_for(m, gs_all)
        if len(gs) < 2: continue
        f = _stat(m); vals = [float(f(g) or 0) for g in gs]
        if max(vals) <= 0: continue
        rungs = [l for l in allp(p) if l["m"] == m and l.get("ln") is not None and _imp(l.get("o")) is not None]
        main = min(rungs, key=lambda l: abs(_imp(l["o"]) - 0.5)) if rungs else None
        line = float(jsround(main["ln"])) if main else sum(vals) / len(vals)
        pjs = [PASTPJ.get((PD.norm(p["name"]), g["w"], m)) for g in gs]          # 12/3: the model's number before each game, where it was frozen
        top = max(max(vals), line, max([x for x in pjs if x is not None], default=0)) * 1.12 or 1
        hits = sum(1 for v in vals if v >= line)
        cnt = m in ("Receptions", "Passing TDs"); nf = lambda x: (f"{x:.1f}" if cnt else f"{x:.0f}").replace(".0", "") if cnt and float(x).is_integer() else (f"{x:.1f}" if cnt else f"{x:.0f}")
        bars = "".join(
            f'<li class="{("ov" if v >= line else "un") if main else "na"}" data-v="{v:g}" title="Week {g["w"]} vs {E(g["opp"])}: {v:.0f}{(" · BetSweep projected " + nf(pj)) if pj is not None else ""}"><span class="v">{v:.0f}</span><span class="b" style="height:{max(2, v / top * 100):.1f}%"></span>'
            + (f'<span class="pj" style="height:{pj / top * 100:.1f}%"></span>' if pj is not None else "") +
            f'<span class="k">{("✓" if v >= line else "–") if main else ""}</span><span class="o">{E(g["opp"])}</span></li>' for g, v, pj in zip(gs, vals, pjs))
        if main: cap = f'Cleared <b>{line:.0f}+</b> in <b>{hits} of {len(vals)}</b> <small>FanDuel {am(main["o"])}</small>'; lab = f'{line:.0f}+'
        else: cap = f'Averaging <b>{line:.1f}</b> <small>no FanDuel line on the board this week</small>'; lab = f'avg {line:.0f}' if line >= 10 else f'avg {line:.1f}'
        pv = [(v, pj) for v, pj in zip(vals, pjs) if pj is not None]
        if len(pv) >= 2:   # how far the model's number landed from what he did, in the games drawn
            mae = sum(abs(v - pj) for v, pj in pv) / len(pv); bias = sum(v - pj for v, pj in pv) / len(pv)
            side = "" if abs(bias) < 0.25 * mae or abs(bias) < (0.5 if cnt else 3) else f', {nf(abs(bias))} too {"low" if bias > 0 else "high"} on average'
            cap += f'<span class="pjc"><i aria-hidden="true"></i>BetSweep\'s projection before the game: off by {nf(mae)} a game{side} ({len(pv)} games)</span>'
        # 12/3 (brief: "adjustable-threshold chart"): - and + move the line; the bars, ticks and count follow (player.js); the page as drawn is FanDuel's line
        step = 1 if cnt or m in ("Passing TDs",) else (10 if m == "Passing Yards" else 5)
        adj = (f'<span class="l10adj" aria-label="Move the line"><button type="button" class="l10b" data-d="-1" aria-label="Lower the line">−</button>'
               f'<button type="button" class="l10b" data-d="1" aria-label="Raise the line">+</button><button type="button" class="l10x" hidden aria-label="Back to {"FanDuel's line" if main else "his average"}">Reset</button></span>')
        charts.append(f'<figure class="l10c" data-top="{top:.4f}" data-line="{line:g}" data-step="{step}" data-fd="{1 if main else 0}" data-fdo="{E(am(main["o"])) if main else ""}"><figcaption><span class="mk">{E(L10_UNIT[m][:1].upper() + L10_UNIT[m][1:])}</span><span class="ct">{cap}</span>{adj}</figcaption>'
                      f'<div class="plot" role="img" aria-label="{E(p["name"])} {L10_UNIT[m]}, last {len(vals)} games: {", ".join(f"{v:.0f}" for v in vals)}. {("Line " + lab + ", cleared " + str(hits) + " of " + str(len(vals))) if main else ("Average " + f"{line:.1f}")}.'
                      f'{(" BetSweep projected " + ", ".join(nf(pj) if pj is not None else "none" for pj in pjs) + ".") if len(pv) >= 2 else ""}">'
                      f'<ol>{bars}</ol><span class="ln" style="bottom:calc(34px + (100% - 52px) * {line / top:.4f})"><i>{lab}</i></span></div></figure>')
    if not charts: return ""
    return (f'<section class="l10"><h2>Last {len(gs_all)} games <small>oldest to newest · the line is this week\'s FanDuel number</small></h2>'
            f'<div class="l10w">{"".join(charts)}</div></section>')

# ---------- roadmap (brief: "hit-rate chart per line"): his season against every line FanDuel posts in a market ----------
# The props table already says "7/9" beside each line; a ladder of them is easier to read as a picture. One small chart a market:
# a bar a line (lowest to highest), its height the share of his games this season that cleared it, and a tick across the bar at
# the chance FanDuel's price implies. A bar that stands above its tick is a line he has cleared more often than it is priced; the
# bar is then green and carries a small mark over it, so colour is not the only sign. The count sits on every bar. Nothing here is
# a model number - the model's % stays in the table - and the caption says how few games it is.
HRL_MIN_GAMES, HRL_MIN_RUNGS, HRL_MAX_RUNGS, HRL_GAP = 4, 3, 12, 0.05
def _lnlab(l): return f'{jsround(l["ln"]) if float(l["ln"]).is_integer() else l["ln"]}+'
def ladder_chart(p, m, ls, played):
    if m.startswith("Under ") or m not in L10_UNIT and m not in ("Completions", "Rush Attempts", "Rush + Rec Yards", "Longest Reception", "Interceptions"): return ""
    rows = []
    for l in ls:
        hr = cleared(l, played); bk = _imp(l.get("o"))
        if not hr or bk is None or hr[1] < HRL_MIN_GAMES: continue
        rows.append((l, hr[0], hr[1], bk))
    if len(rows) < HRL_MIN_RUNGS: return ""
    if len(rows) > HRL_MAX_RUNGS:      # a long ladder: keep the lines priced nearest even money, where the bets are
        keep = sorted(rows, key=lambda r: abs(r[3] - 0.5))[:HRL_MAX_RUNGS]; rows = [r for r in rows if r in keep]
    n = rows[0][2]; unit = _low(L10_UNIT.get(m) or m)
    bars = []; said = []
    for l, h, g, bk in rows:
        share = h / g; over = share - bk >= HRL_GAP - 1e-9      # five points clear of the price: a hair over it in eight games says nothing
        tip = f'{_lnlab(l)}: cleared in {h} of {g} ({100 * share:.0f}%) · FanDuel {am(l["o"])} implies {100 * bk:.0f}%'
        bars.append(f'<li class="{"ov" if over else "un"}" title="{E(tip)}"><span class="v">{h}/{g}</span><span class="c"><span class="b" style="height:{max(1.5, 100 * share):.1f}%"></span>'
                    f'<i class="t" style="bottom:{100 * bk:.1f}%"></i></span><span class="k">{"▲" if over else ""}</span><span class="o">{E(_lnlab(l))}</span></li>')
        said.append(f'{_lnlab(l)} {h} of {g}, priced {100 * bk:.0f}%')
    # the caption: the line where his season runs furthest ahead of the price (needs a real gap), else that none does
    best = max(rows, key=lambda r: r[1] / r[2] - r[3]); gap = best[1] / best[2] - best[3]
    if gap >= 0.10:
        cap = (f'Cleared <b>{_lnlab(best[0])}</b> in <b>{best[1]} of {best[2]}</b> <small>{100 * best[1] / best[2]:.0f}% of his games · FanDuel {am(best[0]["o"])} prices it at {100 * best[3]:.0f}%</small>')
    else:
        cap = f'No line here where his season runs well ahead of FanDuel\'s price <small>{n} games this season</small>'
    return (f'<figure class="hrl"><figcaption><span class="mk">{E(unit[:1].upper() + unit[1:])} · every line against his season</span><span class="ct">{cap}</span></figcaption>'
            f'<div class="plot" role="img" aria-label="{E(p["name"])} {E(unit)}: games this season that cleared each FanDuel line, and the chance the price implies. {E("; ".join(said))}.">'
            f'<span class="gr g100"><i>100%</i></span><span class="gr g50"><i>50%</i></span><ol>{"".join(bars)}</ol></div>'
            f'<p class="lg"><span><i class="sw b"></i><i class="sw b g"></i>share of his {n} games that cleared the line</span><span><i class="sw t"></i>the chance FanDuel\'s price implies</span><span><i class="sw k">▲</i>cleared at least 5 points more often than priced</span></p></figure>')

def props_block(p):
    """owner 10/30: like props grouped (Touchdowns: anytime / first / 2+ / 3+; Receiving; Rushing; Passing), each group collapsible.
    His main group (by position) opens; the rest are closed with a one-line summary: lines, best edge and where it is."""
    legs = [l for l in allp(p) if l["m"] in MORDER]
    if not legs: return '<section><h2>This week\'s props</h2><p class="none">No FanDuel player props for him on the board this week' + (" (his game has kicked off or he is not active)" if p["games"] else "") + '.</p></section>'
    g = S.games.get(legs[0].get("g")) or S.game_of(p["team"]); ko = (g or {}).get("ko") or 0
    played = [x for x in p["games"] if x["w"] < W] or p["games"]
    order = PORDER.get(p["pos"], ["rec", "rush", "td", "pass"]); order = order + [k for k in PGROUPS if k not in order]
    blocks = []; first = True
    for gk in order:
        gname, ms = PGROUPS[gk]
        gl = [l for l in legs if l["m"] in ms]
        if not gl: continue
        rows = []; charts = []
        if gk == "td":
            l0 = gl[0]; o, d = (l0.get("or") or [None])[0], (l0.get("dr") or [None])[0]
            for m in ms:
                for l in [l for l in gl if l["m"] == m]: rows.append(_leg_row(p, l, m, TDLAB[m], played, ko))
            mup = pill(p["team"], o, l0.get("opp"), d) if (o is not None or d is not None) else ""
        else:
            mup = ""
            for m in ms:
                ls = sorted([l for l in gl if l["m"] == m], key=lambda l: float(l.get("ln") or 0))
                if not ls: continue
                l0 = ls[0]; o, d = (l0.get("or") or [None])[0], (l0.get("dr") or [None])[0]
                _mv = PT.note(PTRAIL, f'{p["name"]}|{m}') if PTRAIL else ""   # 12/4: how the main line / projection moved this week
                rows.append(f'<tr class="mk"><td colspan="8">{E(m)}{(" · proj " + str(round(l0["proj"], 1))) if isinstance(l0.get("proj"), (int, float)) else ""}{(' <small class="mvt">· ' + E(_mv) + '</small>') if _mv else ""}{pill(p["team"], o, l0.get("opp"), d) if (o is not None or d is not None) else ""}</td></tr>')
                for l in ls:
                    lab = ("Under " + str(l["ln"])) if m.startswith("Under ") else f'{jsround(l["ln"]) if float(l["ln"]).is_integer() else l["ln"]}+'
                    rows.append(_leg_row(p, l, m, lab, played, ko))
                try: charts.append(ladder_chart(p, m, ls, played))
                except Exception: pass
        mgl = [l for l in gl if not l.get("nm")]   # 12/5: a price-only line has no edge to be the best of
        if mgl:
            best = max(mgl, key=lambda l: (l.get("e") if l.get("e") is not None else -9))
            be = best.get("e") or 0
            bl = TDLAB.get(best["m"]) or (("under " + str(best["ln"])) if best["m"].startswith("Under ") else f'{jsround(best["ln"])}+ {_low(best.get("ms") or best["m"])}')
            gs_ = f'best edge <i class="{"up" if be > 0 else "dn"}">{"+" if be >= 0 else ""}{100 * be:.1f}</i> {E(bl)}'
        else:
            gs_ = 'no model read'
        summ = (f'<summary><b class="gt">{gname}</b><span class="gs">{len(gl)} line{"s" if len(gl) != 1 else ""} · {gs_}</span>{mup}</summary>')
        _ch = "".join(c for c in charts if c)
        blocks.append(f'<details class="pg"{" open" if first else ""}>{summ}{("<div class=hrlw>" + _ch + "</div>") if _ch else ""}<div class="tw"><table class="props"><thead><tr><th>Line</th><th>Bet it</th><th>Model</th><th>Book</th><th>Edge</th><th>This season</th><th>Slip</th></tr></thead><tbody>'
                      + "".join(rows) + '</tbody></table></div></details>')
        first = False
    return ('<section><h2>This week\'s props <small>tap a group to open it · FanDuel price · model % (what the site shows) · book % · edge · cleared this line in his games this season</small></h2>'
            + "".join(blocks) +
            '<p class="note">Model % is the number the whole site shows (the model blended with FanDuel\'s price). "This season" counts the games he played, before this week. The charts draw that count for every line beside the chance the price implies: it is his history over a handful of games, not the model\'s view of this week. DK / HR buttons show their price when they post the same line; ≈ means their nearest line.</p>'
            + ('<p class="note">A dash in Model and Edge is a line with no model read: the model has no projection for him this week (a small or new role), so it is FanDuel\'s price as posted. The Parlay Builder lists those lines too, never in its own picks.</p>' if any(l.get("nm") for l in legs) else '')
            + '</section>')

# ---- the model's record on him (owner 10/30): every leg frozen before kickoff and graded from the box score ('V2 - FanDuel Leg Snapshots',
# in/legsnaps.json, the latest frozen copy of each leg). "Liked" = the verdict the boards show (VALUE / STRONG VALUE); units at the FanDuel price.
REC = {}
try:
    _v = json.load(open(os.path.join(IN, "legsnaps.json")))["values"]; _h = {c: i for i, c in enumerate(_v[0])}
    for _r in _v[1:]:
        _r = list(_r) + [""] * (len(_v[0]) - len(_r))
        if str(_r[_h["Latest Snapshot"]]).upper() != "TRUE" or _r[_h["Result"]] not in ("HIT", "MISS"): continue
        try: _u = float(_r[_h["Units (1u)"]])
        except Exception: _u = None
        try: _bk = float(_r[_h["Book implied %"]])
        except Exception: _bk = None
        REC.setdefault(PD.norm(_r[_h["Player"]]), []).append({"w": int(float(_r[_h["Week"]])), "m": _r[_h["Market"]], "hit": _r[_h["Result"]] == "HIT", "u": _u, "bk": _bk,
            "liked": str(_r[_h["Verdict"]]).upper() in ("VALUE", "STRONG VALUE")})
except Exception as _e:
    print("note: no leg snapshots for player records:", _e)
# 12/3 (brief: "projection history against actual"): the model's own number before each past game, from the same frozen legs (the
# latest copy of each leg, frozen before kickoff); every rung of a market carries the same projection, so one number a player, week
# and market. The last-games charts draw it as a short mark on each bar.
PASTPJ = {}
try:
    for _r in _v[1:]:
        _r = list(_r) + [""] * (len(_v[0]) - len(_r))
        if str(_r[_h["Latest Snapshot"]]).upper() != "TRUE": continue
        try: _pj = float(_r[_h["Projection"]]); _wk = int(float(_r[_h["Week"]]))
        except Exception: continue
        if _pj >= 0: PASTPJ.setdefault((PD.norm(_r[_h["Player"]]), _wk, _r[_h["Market"]]), _pj)
except Exception as _e:
    print("note: no frozen projections for the last-games charts:", _e)

def record_block(p):
    rs = REC.get(PD.norm(p["name"]))
    if not rs: return ""
    lk = [r for r in rs if r["liked"]]
    wk = sorted({r["w"] for r in rs}); span = f"Week {wk[0]}" + (f"-{wk[-1]}" if len(wk) > 1 else "")
    def wl(xs): h = sum(r["hit"] for r in xs); return f"{h}-{len(xs) - h}"
    def un(xs): u = sum(r["u"] for r in xs if r["u"] is not None); return f'<i class="{"up" if u >= 0 else "dn"}">{"+" if u >= 0 else "\u2212"}{abs(u):.1f}u</i>'
    hit = sum(r["hit"] for r in rs) / len(rs); bks = [r["bk"] for r in rs if r["bk"] is not None]; bk = sum(bks) / len(bks) if bks else None
    head = (f'<div class="rec"><div><small>Legs we flagged as value</small><b>{wl(lk) if lk else "—"}</b>{un(lk) if lk else ""}</div>'
            f'<div><small>Every line we priced on him</small><b>{100 * hit:.0f}%</b><em>hit{(" · book expected " + format(100 * bk, ".0f") + "%") if bk is not None else ""}</em></div></div>')
    bym = {}
    for r in rs: bym.setdefault(r["m"], []).append(r)
    rows = "".join(f'<tr><td>{E(m)}</td><td>{len(xs)}</td><td>{wl(xs)}</td><td>{wl([r for r in xs if r["liked"]]) if any(r["liked"] for r in xs) else "—"}</td><td>{un([r for r in xs if r["liked"]]) if any(r["liked"] for r in xs) else "—"}</td></tr>'
                   for m, xs in sorted(bym.items(), key=lambda kv: -len(kv[1])))
    return ('<section><h2>BetSweep\'s record on him <small>' + span + ' · every line frozen before kickoff, graded from the box score</small></h2>' + head +
            '<details class="pg"><summary><b class="gt">By market</b></summary><div class="tw"><table><thead><tr><th>Market</th><th>Lines</th><th>All W-L</th><th>Value W-L</th><th>Value units</th></tr></thead><tbody>' + rows +
            '</tbody></table></div></details><p class="note">"Value" = the legs the boards marked VALUE or STRONG VALUE before kickoff; units are 1 unit each at the FanDuel price. Every week\'s full grading is on the <a href="/receipts/">receipts</a>.</p></section>')

def jsonld(p, opp):
    import json as _j
    g = S.game_of(p["team"]); tn = None
    if g: tn = g.get("na") if g.get("a") == p["team"] else g.get("nb")
    POSN = {"QB": "quarterback", "RB": "running back", "WR": "wide receiver", "TE": "tight end"}
    d = {"@context": "https://schema.org", "@type": "ProfilePage", "name": f'{p["name"]} props, stats & matchup',
         "mainEntity": {"@type": "Person", "name": p["name"], "jobTitle": f'NFL {POSN.get(p["pos"], p["pos"])}', **({"memberOf": {"@type": "SportsTeam", "name": tn, "sport": "American football"}} if tn else {})}}
    return '<script type="application/ld+json">' + _j.dumps(d).replace("</", "<\\/") + '</script>'

def flags_block(p):
    seen, items = set(), []
    # 12/5: a player whose lines are all price-only (no model read) - the reason to look at him is his opportunity, which the builder's
    # player-level flags carry ("Steps into vacated work: out this week - Chimere Dike, Wan'Dale Robinson"), so those lead his list
    if p.get("nm") and not p["legs"]:
        for f in ((S.B.get("pf") or {}).get(p["nm"][0]["pl"]) or []):
            if len(f) >= 3 and f[2] not in seen:
                seen.add(f[2]); items.append(f'<li class="{E(f[0])}"><b>{E(f[1])}</b>{E(f[2])}</li>')
    for l in allp(p):
        for f in (l.get("fh") or []):
            if len(f) >= 3 and f[2] not in seen:
                seen.add(f[2]); items.append(f'<li class="{E(f[0])}"><b>{E(f[1])}</b>{E(f[2])}</li>')
    for l in allp(p):
        for t in str(l.get("w") or "").split(";"):
            t = t.strip()
            if t and t not in seen and not any(t in s for s in seen): seen.add(t); items.append(f'<li>{E(t)}</li>')
    if not items: return ""
    return '<section><h2>What the model sees</h2><ul class="fl">' + "".join(items[:14]) + '</ul></section>'

# owner 11/28 1:12 PM: "Stats tab should actually have the projected stats along with the usage stats. When you click on a box, snap share,
# carries, passing yards, etc., the chart should adjust accordingly." The model's numbers for this week sit beside his season average, and
# every box is a button: the chart below draws that stat week by week (this week's projection as a dashed line where there is one).
# The projection is the one the site prices with: his leg's projection in that market when he has a leg (build_builder), else the sheet's
# projection tab for his position (in/proj_<pos>.json, Step 2). Nothing is computed here.
_PROJ = None
def _proj_tabs():
    global _PROJ
    if _PROJ is not None: return _PROJ
    _PROJ = {}
    COLS = {"qb": {"pass": "Proj Pass Yds", "ptd": "Proj Pass TD", "int": "Proj INT", "rush": "Proj Rush Yds", "fp": "Proj Fantasy Pts"},
            "rb": {"car": "Proj Carries", "rush": "Proj Rush Yds", "rec": "Projected Receptions (Audit)", "recy": "Proj Rec Yds", "fp": "Proj Fantasy Pts"},
            "wr": {"rec": "Projected Receptions (Audit)", "recy": "Proj Rec Yds", "fp": "Proj Fantasy Pts"},
            "te": {"recy": "Proj Rec Yds", "fp": "Proj Fantasy Pts"}}
    for pos, cols in COLS.items():
        try:
            v = json.load(open(os.path.join(IN, f"proj_{pos}.json"))); v = v.get("values", v) if isinstance(v, dict) else v
            h = {c: n for n, c in enumerate(v[0])}
            for r in v[1:]:
                if not r or len(r) < 2: continue
                d = {}
                for key, col in cols.items():
                    try: d[key] = float(str(r[h[col]]).replace(",", ""))
                    except Exception: pass
                if d: _PROJ[(PD.norm(r[h["Player"]]), str(r[h["Team"]]).strip())] = d
        except Exception as e: print("note: projection tab", pos, "not read:", e)
    return _PROJ

LEGM = {"pass": "Passing Yards", "ptd": "Passing TDs", "int": "Interceptions", "rush": "Rushing Yards", "car": "Rush Attempts", "rec": "Receptions", "recy": "Receiving Yards"}
def proj_of(p):
    out = dict(_proj_tabs().get((PD.norm(p["name"]), p["team"])) or {})
    for key, m in LEGM.items():
        v = next((l.get("proj") for l in p["legs"] if l.get("m") == m and isinstance(l.get("proj"), (int, float))), None)
        if v is not None: out[key] = float(v)
    return out

def usage_block(k, p):
    gs = p["games"]
    if not gs: return ""
    past = [g for g in gs if g["w"] < W] or gs
    tw = [w for w in S.team_weeks.get(p["team"], []) if w < W]; l3 = tw[-3:]
    s = S.usage(k, [g["w"] for g in past]); r = S.usage(k, l3)
    P = lambda x: f"{100 * x:.0f}%"; N = lambda x: f"{x:.1f}"
    have = {g["w"]: g for g in gs}; weeks = S.team_weeks.get(p["team"], [])
    def avg(key):
        xs = [g.get(key) for g in past if g.get(key) is not None]; return sum(xs) / len(xs) if xs else None
    series = {}
    def cell(key, lab, a, b, fmt, pct=False, proj=None, gkey=None):
        if a is None and proj is None: return ""
        gk = gkey or key
        series[key] = {"l": lab, "pct": 1 if pct else 0, "v": [None if (w not in have or have[w].get(gk) is None) else round(have[w][gk] * (100 if pct else 1), 1) for w in weeks],
                       "p": None if proj is None else round(proj, 1)}
        em = ""
        if proj is not None: em = f'<em class="pj">avg {fmt(a)}</em>' if a is not None else ""
        elif b is not None and a is not None:
            d = b - a; em = f'<em class="{("up" if d > 0 else "dn") if abs(d) >= (0.03 if pct else 0.5) else ""}">L3 {fmt(b)}</em>'
        big = fmt(proj) if proj is not None else fmt(a)
        return f'<button type="button" class="ucell" data-s="{key}" aria-pressed="false"><small>{lab}</small><b>{big}</b>{em}</button>'
    pj = proj_of(p); pos = p["pos"]
    top = ""
    if pj:
        Q = {"QB": [("pass", "Pass yds", N), ("ptd", "Pass TD", lambda x: f"{x:.2f}".rstrip("0").rstrip(".") if x < 10 else N(x)), ("int", "INT", lambda x: f"{x:.2f}".rstrip("0").rstrip(".")), ("rush", "Rush yds", N)],
             "RB": [("car", "Carries", N), ("rush", "Rush yds", N), ("rec", "Receptions", N), ("recy", "Rec yds", N)],
             "WR": [("rec", "Receptions", N), ("recy", "Rec yds", N)], "TE": [("rec", "Receptions", N), ("recy", "Rec yds", N)]}.get(pos, [])
        for key, lab, fmt in Q:
            if key in pj: top += cell("p" + key, lab, avg(key), None, fmt, proj=pj[key], gkey=key)
        # (the tab's fantasy points are not on the PPR scale the season average uses, so they are left out rather than set side by side)
    cells = cell("snap", "Snap share", s["snap"], r["snap"] if r else None, P, True)
    if pos in ("WR", "TE", "RB"): cells += cell("ts", "Target share", s["ts"], r["ts"] if r else None, P, True) + cell("tgt", "Targets / game", s["tgt"], r["tgt"] if r else None, N)
    if pos in ("RB", "QB"): cells += cell("car", "Carries / game", s["car"], r["car"] if r else None, N)
    if pos == "RB": cells += cell("cs", "Carry share", s["cs"], r["cs"] if r else None, P, True)
    cells += cell("ppr", "PPR pts / game", s["ppr"], r["ppr"] if r else None, N)
    # the chart starts on snap share, drawn here so it is there without scripts; a tap on any box redraws it (player.js)
    # owner 11/29 10:33 PM: each bar names the team he played that week; 10:34 PM: a tap on a bar opens that game's line under the chart
    opp = [have[w]["opp"] if w in have else None for w in weeks]
    def gline(g):
        if not g: return None
        n = lambda k: None if g.get(k) is None else round(g[k], 1) if isinstance(g[k], float) and g[k] != int(g[k]) else int(g[k])
        sn = None if g.get("snap") is None else f'{round(g["snap"] * 100)}%'
        if pos == "QB": L = [("Snaps", sn), ("Att", n("att")), ("Pass yds", n("pass")), ("Pass TD", n("ptd")), ("INT", n("int")), ("Carries", n("car")), ("Rush yds", n("rush")), ("Rush TD", n("td")), ("PPR", None if g.get("ppr") is None else f'{g["ppr"]:.1f}')]
        else:
            L = [("Snaps", sn), ("Targets", n("tgt")), ("Catches", n("rec")), ("Rec yds", n("recy")), ("Carries", n("car")), ("Rush yds", n("rush")), ("TD", n("td")),
                 ("Tgt share", None if g.get("ts") is None else f'{100 * g["ts"]:.0f}%'), ("PPR", None if g.get("ppr") is None else f'{g["ppr"]:.1f}')]
            if pos in ("WR", "TE"): L = [x for x in L if not (x[0] in ("Carries", "Rush yds") and not x[1])]
        return [[a, b] for a, b in L if b is not None]
    det = [gline(have.get(w)) for w in weeks]
    bars = ""
    for i, w in enumerate(weeks):
        g = have.get(w); v = (g or {}).get("snap")
        h = 0 if v is None else max(2, round(v * 100))
        bars += (f'<button type="button" class="ubar" data-i="{i}" aria-pressed="false"{"" if g else " disabled"} title="Week {w}{(" vs " + g["opp"]) if g else ""}: {("%d%% of snaps" % round(v * 100)) if v is not None else ("did not play" if not g else "no snap data")}">'
                 f'<b class="bv">{("%d%%" % round(v * 100)) if v is not None else ""}</b><em class="pl"><i style="height:{h}%"></i></em><span>{("W" + str(w)) if g else "out"}</span><small class="uo">{E(g["opp"]) if g else ""}</small></button>')
    data = json.dumps({"w": weeks, "s": series, "W": W, "o": opp, "d": det}, separators=(",", ":")).replace("</", "<\\/")
    head_ = (f'<h3 class="ush">Week {W} projection <small>the model\'s number, season average beside it - tap one to chart it</small></h3><div class="use upj">{top}</div>' if top else "")
    return (f'<section class="usew"><h2>Stats <small>projection for Week {W}, then usage: season and last 3 team games (L3)</small></h2>' + head_ +
            '<h3 class="ush">Usage</h3><div class="use">' + cells + '</div>'
            f'<p class="uchart" id="uchart"><b>Snap share</b> by week</p><div class="bars" id="ubars" aria-label="snap share by week">{bars}</div><div class="ugame" id="ugame" hidden></div>'
            f'<script type="application/json" id="usedata">{data}</script></section>')

def log_block(p):
    gs = sorted(p["games"] + p.get("prev_games", []), key=lambda g: g["w"])   # audit 11/10: a traded player's games for his earlier team are his games too
    if not gs: return '<section><h2>Game log</h2><p class="none">No games for him in the 2026 game log yet.</p></section>'
    qb = p["pos"] == "QB"
    if qb:
        hdr = "<th>Wk</th><th>Opp</th><th>Snap</th><th>Att</th><th>Pass yds</th><th>Pass TD</th><th>INT</th><th>Car</th><th>Rush yds</th><th>Rush TD</th><th>PPR</th>"
        def row(g): return (f'<td>{g["w"]}{(" <small>" + E(g["tm"]) + "</small>") if g.get("tm") else ""}</td><td><a href="/teams/{g["opp"].lower()}/">{E(g["opp"])}</a></td><td>{("%d%%" % round(g["snap"] * 100)) if g["snap"] is not None else "—"}</td><td>{g["att"]:.0f}</td><td>{g["pass"]:.0f}</td><td>{g["ptd"]:.0f}</td><td>{g["int"]:.0f}</td>'
                            f'<td>{g["car"]:.0f}</td><td>{g["rush"]:.0f}</td><td>{g["td"]:.0f}</td><td>{g["ppr"]:.1f}</td>')
    else:
        hdr = "<th>Wk</th><th>Opp</th><th>Snap</th><th>Tgt</th><th>Rec</th><th>Rec yds</th><th>Car</th><th>Rush yds</th><th>TD</th><th>Tgt share</th><th>PPR</th>"
        def row(g): return (f'<td>{g["w"]}{(" <small>" + E(g["tm"]) + "</small>") if g.get("tm") else ""}</td><td><a href="/teams/{g["opp"].lower()}/">{E(g["opp"])}</a></td><td>{("%d%%" % round(g["snap"] * 100)) if g["snap"] is not None else "—"}</td><td>{g["tgt"]:.0f}</td><td>{g["rec"]:.0f}</td><td>{g["recy"]:.0f}</td>'
                            f'<td>{g["car"]:.0f}</td><td>{g["rush"]:.0f}</td><td>{g["td"]:.0f}</td><td>{100 * g["ts"]:.0f}%</td><td>{g["ppr"]:.1f}</td>')
    body = "".join(f"<tr>{row(g)}</tr>" for g in reversed(gs))
    # 11/22: the Stock Market page (build_stocks.py) draws any of these columns game by game; /stocks/#p=<slug> opens straight to him
    return (f'<section><h2>Game log <small>2026 regular season, newest first</small></h2><div class="tw"><table><thead><tr>{hdr}</tr></thead><tbody>{body}</tbody></table></div>'
            f'<p class="none glgraph"><a href="/stocks/#p={p["slug"]}">Graph these game by game on the Stock Market page</a></p></section>')

def mates_block(k, p):
    # owner 11/29 10:35 PM "make this look better": the pill cloud became the depth chart - grouped QB / RB / WR / TE, each teammate a
    # card with his last-3 snap share as a bar and the number that tells his role (targets share for pass catchers, carries for backs)
    ms = [kk for kk in by_team.get(p["team"], []) if kk != k]
    if not ms: return ""
    tw = [w for w in S.team_weeks.get(p["team"], []) if w < W]; l3 = tw[-3:]
    U = {}
    for kk in ms:
        gw = [g["w"] for g in pages[kk]["games"]]
        U[kk] = (S.usage(kk, gw) if gw else None) or {}, (S.usage(kk, l3) if l3 and gw else None) or {}
    ms.sort(key=lambda kk: -(U[kk][0].get("ppr") or 0)); ms = ms[:16]
    out = ""
    for pos in ("QB", "RB", "WR", "TE", None):
        grp = [kk for kk in ms if (pages[kk]["pos"] == pos if pos else pages[kk]["pos"] not in ("QB", "RB", "WR", "TE"))]
        if not grp: continue
        cards = ""
        for kk in grp:
            s_, r_ = U[kk]; q = pages[kk]
            sn = r_.get("snap") if r_.get("snap") is not None else s_.get("snap")
            bits = []
            if sn is not None: bits.append(f"{100 * sn:.0f}% snaps")
            if q["pos"] in ("WR", "TE") and (r_.get("ts") or s_.get("ts")): bits.append(f'{100 * (r_.get("ts") or s_.get("ts")):.0f}% tgts')
            elif q["pos"] == "RB" and (r_.get("car") or s_.get("car")): bits.append(f'{(r_.get("car") or s_.get("car")):.1f} car')
            if s_.get("ppr") is not None: bits.append(f'{s_["ppr"]:.1f} PPR')
            bar = f'<i class="msb"><i style="width:{max(2, round(100 * sn))}%"></i></i>' if sn is not None else ""
            cards += (f'<a href="/player/{q["slug"]}/"><b>{E(q["name"])}</b><small>{"".join(f"<span>{x}</span>" for x in bits) if bits else "no games yet"}</small>{bar}</a>')
        out += f'<div class="mgrp"><h3><span class="mpos">{pos or "Other"}</span></h3><div class="mcards">{cards}</div></div>'
    return '<section class="matew"><h2>Teammates <small>snap share over the last 3 games, then role and PPR per game</small></h2><div class="mates">' + out + '</div></section>'

def page(k, p):
    g = S.game_of(p["team"]); c1, c2 = team_colors(p["team"])
    opp = (g["b"] if g["a"] == p["team"] else g["a"]) if g else None
    home = g and g.get("b") == p["team"]
    tp = (g["pb"] if home else g["pa"]) if g else None
    # owner 11/27 8:31 PM ("I love all 8": jersey numbers as the stand-in until headshots): his number, said in the line under his name
    # and drawn large and faint behind the header, over a wash of the team's colour. No number on the roster = neither.
    _jn = __import__("helmets").num(IN, p["name"], p["team"])
    sub = f'<b>{p["pos"]}</b>' + (f'<span>also {E(p["listed"])}</span>' if p.get("listed") and p["listed"] != p["pos"] else "") + (f'<span class="jnum">#{E(_jn)}</span>' if _jn else "") + f'<span><a class="wma" href="/teams/{p["team"].lower()}/">{__import__("helmets").wm(p["team"], p["team"])}</a></span>'
    if g: sub += f'<span>{"vs" if home else "@"} <a href="/teams/{opp.lower()}/">{E(opp)}</a></span><span>{kick_text(g)}</span>' + (f'<span>team total {tp:.1f} (model)</span>' if isinstance(tp, (int, float)) else "")
    nu, nsrc = news_url(p["name"])
    top = sorted([l for l in p["legs"] if l["m"] in MORDER and l.get("e") is not None], key=lambda l: -l["e"])[:1]
    desc = f'{p["name"]} ({p["pos"]}, {p["team"]}) Week {W}' + (f' vs {opp}' if opp else "") + ': props with FanDuel, DraftKings and Hard Rock prices, the BetSweep model\'s chance and edge, hit rates, matchup ranks, snap share and game log.'
    acts = (f'<a class="pri" href="/build/?p={E(p["name"])}">Parlay Builder</a>' if allp(p) else "") + (f'<a href="/boards/#{E(g["gid"])}">Matchup board</a>' if g else "") + f'<a href="{E(nu)}" target="_blank" rel="noopener" title="News ({nsrc})">News</a>'
    # 11/17 (page pass, owner: "Okay keep working"): the page was one 6.7-screen scroll on a phone with the charts ahead of the lines.
    # This week's props open first; the charts, the model's notes with our record on him, and the stats are one tap away each.
    _l10 = last10_block(p); _n10 = min(10, len(p["games"] + p.get("prev_games", [])))
    _blocks = [(i, lab, h) for i, lab, h in (("props", "Props", props_block(p)), ("last", f"Last {_n10}", _l10), ("model", "Model", flags_block(p) + record_block(p)),
                                             ("stats", "Stats", usage_block(k, p) + log_block(p) + mates_block(k, p))) if h]
    _bandh, _band = status_band(p)
    _th, _tb = _FN.panels("ppTabs", _blocks, None, start="props" if allp(p) else next((i for i, _, _ in _blocks if i != "props"), "props"))
    body = (head(f'{p["name"]} props, stats & matchup · Week {W} · BetSweep', desc) +
            f'<div class="pp" data-week="{W}"><p class="crumb"><a href="/player/">Players</a> › <a href="/teams/{p["team"].lower()}/">{E(p["team"])}</a> › {E(p["name"])}</p>'
            + _bandh +
            f'<header class="pwash{" hasband" if _band else ""}" style="--wa:{c1}">{f'<i class="pnum" aria-hidden="true">{E(_jn)}</i>' if _jn else ""}<a class="tb" data-hm="{E(p["team"])}" href="/teams/{p["team"].lower()}/" title="{E(p["team"])} team page: stats, results, box scores" style="--p:{c1};--s:{c2}">{E(p["team"])}</a><h1>{E(p["name"])}</h1><div class="sub">{sub} {"" if _band else status_badge(p["status"])}</div>{bio_row(p)}<div class="acts">{acts}<button type="button" class="pfav" data-slug="{E(p["slug"])}" data-n="{E(p["name"])}" data-t="{E(p["team"])}" aria-pressed="false" aria-label="Add {E(p["name"])} to your players"><span aria-hidden="true">☆</span></button></div></header>'
            + _th + _tb + jsonld(p, opp) +
            '</div><div class="ppbar" id="ppbar"><b></b><a href="/build/">Open betslip</a></div><script src="/player/player.js" defer></script>')
    return body, desc

os.makedirs(os.path.join(OUT, "players"), exist_ok=True)
for f in os.listdir(os.path.join(OUT, "players")): os.remove(os.path.join(OUT, "players", f))
slugs = {}; n_legs = 0
for k, p in pages.items():
    body, desc = page(k, p)
    open(os.path.join(OUT, "players", p["slug"] + ".html"), "w").write(body)
    slugs[p["name"]] = p["slug"]; n_legs += bool(allp(p))
open(os.path.join(OUT, "players", "player.css"), "w").write(__import__("account")._base_css()[1] + PCSS + _FN.TABS_CSS + PP_TABS_CSS)   # site tokens + light/dark, once for every page; the section tabs (player, team and game-preview pages all link this file)
open(os.path.join(OUT, "players", "player.js"), "w").write(PJS)
json.dump(slugs, open(os.path.join(OUT, "players", "slugs.json"), "w"))
json.dump({o: n for o, n in getattr(S, "moved", {}).items() if n in set(slugs.values())}, open(os.path.join(OUT, "players", "redirects.json"), "w"))   # audit 11/10: old team-suffixed addresses of traded players
# 11/4 UX: the site-wide player search (build_site APP_JS) reads /b/players.json - name, slug, team, position, this week's opponent
def _opp(p):
    g = S.game_of(p["team"]); return ((g["b"] if g["a"] == p["team"] else g["a"]) if g else "")
json.dump([{"n": p["name"], "s": p["slug"], "t": p.get("team", ""), "p": p.get("pos", ""), "o": _opp(p), "l": 1 if allp(p) else 0} for k, p in pages.items()], open(os.path.join(OUT, "players", "index.json"), "w"), separators=(",", ":"))

# directory
def dir_item(k, p):
    c1, c2 = team_colors(p["team"]); g = S.game_of(p["team"])
    opp = (g["b"] if g["a"] == p["team"] else g["a"]) if g else ""
    top = sorted([l for l in p["legs"] if l["m"] in MORDER and l.get("e") is not None], key=lambda l: -l["e"])[:1]
    sub = f'{p["pos"]} · {p["team"]}' + (f' vs {opp}' if opp else " · bye") + (f' · {len([1 for l in allp(p) if l["m"] in MORDER])} props' if allp(p) else "")
    st = p["status"] and p["status"][0] in ("Out", "Doubtful", "Questionable") and p["status"][0]
    sp = f'<span class="st{"" if st in ("Out", "Doubtful") else " q"}">{E(st)}</span>' if st else ""
    s = (p["name"] + " " + p["team"] + " " + p["pos"] + " " + (opp or "")).lower()
    u = S.usage(k, [g["w"] for g in p["games"]]) if p["games"] else None
    return (-(1 if allp(p) else 0), -((u or {}).get("ppr") or 0)), f'<li data-pos="{p["pos"]}" data-s="{E(s)}"><a href="/player/{p["slug"]}/"><span class="tb" style="--p:{c1};--s:{c2}">{E(p["team"])}</span><span><b>{E(p["name"])}</b><small>{E(sub)}</small></span>{sp}</a></li>'
items = sorted(dir_item(k, p) for k, p in pages.items())
idx = (head(f"NFL player props & stats · Week {W} · BetSweep", f"Every NFL player with a prop or a role this season: FanDuel, DraftKings and Hard Rock prices against the BetSweep model, hit rates, matchups, snap share and game logs. Week {W}.") +
       f'<div class="pd" data-week="{W}"><h1>Players</h1><p class="m">Every player with a prop on the board this week (listed first) or a real role this season. One page each: his lines at FanDuel, DraftKings and Hard Rock against the model, how often he has cleared them, his offense vs the defense, snap share and game log.</p>'
       '<div class="ctl"><input id="pdq" type="search" placeholder="Search a player, team or position" autocomplete="off" aria-label="Search players"><div class="pos">' +
       "".join(f'<button type="button" data-p="{x}"{" class=\"on\"" if x == "ALL" else ""}>{x}</button>' for x in ("ALL", "QB", "RB", "WR", "TE")) +
       '</div></div><ul>' + "".join(h for _, h in items) + '</ul><p class="pdmore" id="pdmore" hidden><button type="button" class="bsbtn sec" id="pdmoreb">Show all</button></p><p class="cnt" id="pdcnt"></p></div><script src="/player/player.js" defer></script>')
open(os.path.join(OUT, "players", "index.html"), "w").write(idx)
print(f"wrote out/players: {len(pages)} player pages ({n_legs} with props this week), week {W}")
