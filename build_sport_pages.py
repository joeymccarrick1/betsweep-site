#!/usr/bin/env python3
"""Every sport's own pages: the NFL's site, page for page, for the NBA, college football and each soccer league.

Owner 12/1 6:57 AM: "I'll want the whole menu to change too with the sport so literally every single page we've made for nfl we now have
a version for soccer, nba, and cfb." This module is two things:

  1. The registry (REG): which NFL page each sport has a version of, under the sport's own folder (/nba/news/, /epl/best/ ...), and in
     which menu folder. groups(sport) turns it into the menu, in NAV_GROUPS' own shape, so build_site.sitenav() draws a sport's menu on
     that sport's pages and the shared script (menu_js) swaps it in on every other page while that sport is picked in the footer.
     A page is in a sport's menu only when this module writes it, so there is no dead line.
  2. The pages, drawn from the board the sport's own builder left in out/ (out/<sport>_board.json, the same file its boards page reads):
       out/sp/<sport>/<slug>.html   ->  build_site places each at /<sport>/<slug>/

Each page says what it rests on. No sport has FanDuel prices yet, so nothing here is called an edge unless a posted price is beside it
(the soccer match lines ESPN carries, named as DraftKings'). College football is game lines only: Tennessee does not allow bets on
individual college athletes (sports/README.md), so it has no player pages.

    python3 build_sport_pages.py            (the hourly job, after the sports' boards; reads out/)
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys

import sport_nav

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
E = lambda s: html.escape(str(s), quote=True)

KIND = {"nba": "nba", "cfb": "cfb"}
KIND.update({k: "soccer" for k, _, _, _ in sport_nav.SOCCER})
NAME = {"nba": "NBA", "cfb": "College Football"}
NAME.update({k: n for k, n, _, _ in sport_nav.SOCCER})
SHORT = {"nba": "NBA", "cfb": "CFB", "epl": "EPL", "bundesliga": "Bundesliga", "laliga": "La Liga", "seriea": "Serie A", "mls": "MLS"}
ESPN = {"nba": "basketball/nba", "cfb": "football/college-football", "epl": "soccer/eng.1", "bundesliga": "soccer/ger.1", "laliga": "soccer/esp.1",
        "seriea": "soccer/ita.1", "mls": "soccer/usa.1"}
ALL = ("nba", "cfb", "soccer")

# ---- the registry: (slug under the sport's folder, menu folder, title, line under it, kinds that have it). "" is the sport's boards page,
# written by its own builder (build_nba / build_epl / build_soccer / build_cfb); "stocks/" is build_nba_stocks'. The rest are written here.
REG = [
    ("", "Games", "Matchup Boards", "One board per game", ALL),
    ("previews/", "Games", "Game previews", "The read before the bet", ALL),
    ("news/", "Games", "News desk", "Who is out, doubtful or back", ("nba", "soccer")),
    ("live/", "Games", "Live", "Scores against the model", ALL),
    ("best/", "Picks", "Model's Best", "The strongest reads in one list", ("nba", "soccer")),
    ("trends/", "Picks", "Trend check", "Hot streaks against the line", ("nba", "soccer")),
    ("players/", "Players", "All players", "Projections, chances, last five", ("nba", "soccer")),
    ("teams/", "Players", "Teams", "Form, ranks, who is out", ALL),
    ("stocks/", "Players", "Stock Market", "Who is rising, in graphs", ("nba",)),
    ("mismatches/", "Picks", "Mismatch Board", "Soft and tough matchups", ("nba", "soccer")),
    ("first/", "Picks", {"nba": "First basket", "soccer": "First goalscorer"}, "Who scores first", ("nba", "soccer")),
    ("pairs/", "Picks", "Either-or scorers", "Two names, one leg", ("soccer",)),
    ("usage/", "Players", "Usage trends", "Rising and falling roles", ("nba", "soccer")),
    ("benefits/", "Players", "Who benefits", "When a starter is out", ("nba",)),
    ("receipts/", "Results", "Receipts", "Every game, graded", ("nba", "soccer")),
    ("how/", "Results", "How BetSweep picks", "The method and the proof", ALL),
]
ORDER = ("", "previews/", "news/", "live/", "best/", "mismatches/", "trends/", "first/", "pairs/", "players/", "teams/", "stocks/", "usage/", "benefits/", "receipts/", "how/")
REG.sort(key=lambda r: ORDER.index(r[0]))
OWN = {"", "stocks/"}           # pages other builders write
# folders every sport shares with the NFL: the social side is one place for everyone
SHARED = [("Play", [("/messages/", "Chats & feed", "DMs, group chats, the Lounge"), ("/social/", "Social", "Slips people posted")])]
FOLDERS = ("Games", "Picks", "Slip tools", "Players", "Fantasy", "Play", "Results")


def root(sport): return sport_nav.LEAGUE[sport]["path"] if sport in sport_nav.LEAGUE else f"/{sport}/"


def title_of(t, sport): return t.get(KIND[sport], "") if isinstance(t, dict) else t


def pages_for(sport):
    k = KIND[sport]
    return [r for r in REG if k in r[4]]


def groups(sport):
    """the menu for this sport, in build_site.NAV_GROUPS' shape: [(path, title, None) | (None, folder, [(path, title, line)])]"""
    p = root(sport); out = [(p, "Today", None)]
    by = {}
    for slug, folder, title, line, _k in pages_for(sport):
        by.setdefault(folder, []).append((p + slug, title_of(title, sport), line))
    for folder, kids in SHARED: by.setdefault(folder, []).extend(kids)
    for f in FOLDERS:
        if by.get(f): out.append((None, f, by[f]))
    return out


def sums(sport):
    """the line a phone shows under a shut folder: its pages' names"""
    return {t: ", ".join(k[1] for k in kids) for _p, t, kids in groups(sport) if kids}


def sport_of(path):
    """the sport whose folder a path is in, or None (an NFL or shared page)"""
    for k in KIND:
        r = root(k)
        if path == r or path.startswith(r): return k
    return None


# ---- the menu everywhere else: while a sport other than the NFL is picked in the footer, the shared script redraws the menu as that
# sport's. The menu's HTML for each sport comes from build_site.sitenav's own drawing code, passed in (one drawing, never two).
MENU_JS = r"""
/* the menu follows the sport (build_sport_pages.py, owner 12/1) */
(function(){ try{
  var M = __MENUS__, k = 'nfl'; try { k = localStorage.getItem('bs_sport') || 'nfl'; } catch(e){}
  if(!M[k]) return; var n = document.getElementById('sitenav'); if(!n) return; var tb = n.querySelector('.tabs'); if(!tb || tb.getAttribute('data-sport')) return;
  var p = location.pathname, ask = tb.querySelector('form'), keep = ask && ask.outerHTML;
  tb.innerHTML = M[k]; tb.setAttribute('data-sport', k);
  [].forEach.call(tb.querySelectorAll('a'), function(a){ var h = a.getAttribute('href'); if(h && h !== '/' && p.indexOf(h) === 0) a.classList.add('on'); });
  [].forEach.call(tb.querySelectorAll('.dd'), function(dd){ if(dd.querySelector('a.on')) dd.classList.add('on'); });
  if(window.matchMedia('(max-width:1240px)').matches){ var c = tb.querySelector('.dd.on'); if(c) c.classList.add('open'); }
  tb.addEventListener('click', function(e){ var b = e.target.closest('.ddb'); if(!b) return; e.stopPropagation(); var dd = b.parentNode, o = !dd.classList.contains('open');
    [].forEach.call(n.querySelectorAll('.dd.open'), function(x){ x.classList.remove('open'); x.querySelector('.ddb').setAttribute('aria-expanded', 'false'); });
    if(o){ dd.classList.add('open'); b.setAttribute('aria-expanded', 'true'); } });
} catch(e){} })();
"""


def menu_js(draw):
    """draw(groups, sums, path) -> the inner HTML of .tabs (build_site.sitenav's own)"""
    m = {k: draw(groups(k), sums(k), "") for k in KIND}
    return MENU_JS.replace("__MENUS__", json.dumps(m, separators=(",", ":")))


# ---- shared bits of the pages
def css_template():
    return re.search(r"<style[^>]*>(.*?)</style>", open(os.path.join(HERE, "template.html"), encoding="utf-8").read(), re.S).group(1)


def lum(h):
    try: r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except Exception: return 0.3
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def badge(ab, color=None, alt=None):
    c = color if re.fullmatch(r"[0-9a-fA-F]{6}", str(color or "")) else "3a4656"
    ink = "#101820" if lum(c) > 0.5 else "#ffffff"
    return f'<i class="spb" style="--c:#{c};--t:{ink}">{E(ab)}</i>'


def fmt_ct(iso, f="%a %-m/%d %-I:%M %p CT"):
    try:
        d = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        try:
            from zoneinfo import ZoneInfo
            d = d.astimezone(ZoneInfo("America/Chicago"))
        except Exception:
            d = d.astimezone(dt.timezone(dt.timedelta(hours=-6)))
        return d.strftime(f)
    except Exception:
        return ""


def pct(p): return "–" if p is None else f"{round(p * 100)}%"


def f1(x): return "–" if x is None else f"{x:.1f}"


def ordinal(n):
    try: n = int(n)
    except Exception: return "–"
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def implied(o):
    try: o = float(o)
    except Exception: return None
    return 100 / (o + 100) if o > 0 else -o / (-o + 100)


def h5(vals, need, labels, what):
    """the NFL leg card's last-five bars (home.leg_h5's markup and the site-wide .h5 styles), oldest first; no logos"""
    if len(vals) < 2: return ""
    top = max(max(vals), need) * 1.12 or 1; hits = sum(1 for v in vals if v >= need)
    fmt = lambda v: str(int(round(v)))
    bars = "".join(f'<li class="{"ov" if v >= need else "un"}" title="{E(lb)}: {fmt(v)}"><span class="v">{fmt(v)}</span><span class="b" style="height:{max(7, v / top * 100):.0f}%"></span></li>' for v, lb in zip(vals, labels))
    return (f'<div class="h5" role="img" aria-label="last {len(vals)} games, oldest first: {", ".join(fmt(v) for v in vals)}. Reached {E(what)} in {hits} of {len(vals)}.">'
            f'<div class="plot"><ol>{bars}</ol><i class="ln" style="bottom:calc(var(--lg, 0px) + var(--bh) * {need / top:.4f})"></i></div>'
            f'<p><b>{hits} of {len(vals)}</b>reached {E(what)}</p></div>'), hits


def meter(p, bk=None):
    """home.meter's Model bar; with a posted price, Model against what the price needs"""
    mi = int(round(p * 100))
    if bk is None:
        return f'<div class="nums mtr" style="--lo:{mi};--hi:{mi};--b:0"><span><i>Model</i> {mi}%</span><span></span><div class="mvb nb" aria-hidden="true"><i class="mv0"></i></div></div>'
    bi = int(round(bk * 100)); e = p - bk
    return (f'<div class="nums mtr {"mtr-up" if e > 0 else "mtr-dn"}" style="--lo:{min(mi, bi)};--hi:{max(mi, bi)};--b:{bi}">'
            f'<span><i>Model</i> {mi}%</span><span class="edge {"pos" if e > 0 else "neg"}"><i>Edge</i> {e * 100:+.0f}</span>'
            f'<div class="mvb" aria-hidden="true"><i class="mv0"></i><i class="mv1"></i><i class="mv2"></i></div>'
            f'<span class="fdn" title="win rate the price needs to break even"><i>Price needs</i> {bi}%</span></div>')


def card(name, sub, line, p, bars="", badge_txt="", bk=None, extra="", attrs=""):
    """an NFL leg card (home.play_card's markup) for a sport leg"""
    tag = f'<span class="trk">{E(badge_txt)}</span>' if badge_txt else ""
    return (f'<article class="play spl"{attrs}><div class="ptop"><div class="who"><b>{name}</b><small>{sub}</small></div>{tag}</div>'
            f'<div class="what"><span class="wl">{E(line)}</span></div>{meter(p, bk)}'
            + (f'<div class="hrow">{bars}</div>' if bars else "") + extra + '</article>')


SP_CSS = r"""
/* sport pages (build_sport_pages.py) */
.spb{display:inline-grid;place-items:center;min-width:34px;height:22px;padding:0 5px;box-sizing:border-box;border-radius:6px;background:var(--c);color:var(--t);font:800 11.5px/1 var(--display);letter-spacing:.04em;font-style:normal;vertical-align:middle;margin-top:-2px}
.sppre{max-width:1360px;margin:0 auto 14px;padding:10px 14px;border:1px solid var(--line);border-radius:12px;background:var(--chalk);font-size:13px;line-height:1.5;color:var(--mute)} .sppre b{color:var(--ink)}
.spwrap{max-width:1360px;margin:0 auto}
.spf{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding:0 0 10px;margin:0 0 6px} .spf::-webkit-scrollbar{display:none}
.spf button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--ink);background:none;border:1.5px solid var(--line);border-radius:999px;padding:7px 13px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;min-height:36px}
.spf button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.sph2{display:flex;align-items:baseline;gap:8px;margin:18px 0 10px;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.06em;text-transform:uppercase}
.sph2 small{font-family:var(--body);font-weight:500;font-size:12.5px;letter-spacing:0;text-transform:none;color:var(--mute)} .sph2::after{content:"";flex:1;height:1px;background:var(--line);align-self:center}
.play.spl .ptop .trk{margin-left:auto;flex:none;align-self:flex-start;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:2px 8px;color:var(--mute);white-space:nowrap}
.play.spl .why{margin:0;color:var(--mute);font-size:12.5px;line-height:1.45} .play.spl .why b{color:var(--ink);font-weight:600}
.play.spl[hidden]{display:none} .spmore{display:flex;align-items:center;justify-content:center;width:100%;min-height:46px;margin-top:12px;font:inherit;font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);background:transparent;border:1.5px solid var(--line);border-radius:10px;cursor:pointer} .spmore[hidden]{display:none}
.spgame{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;margin:0 0 16px;scroll-margin-top:150px}
.spgame > header{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:8px;align-items:center;padding:14px 14px 10px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,color-mix(in srgb,var(--ink) 4%,transparent),transparent)}
.spgame > header .sd{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0} .spgame > header .sd.h{align-items:flex-end;text-align:right}
.spgame > header .sd b{font-family:var(--display);font-weight:800;font-size:22px;line-height:1.05;letter-spacing:.01em} .spgame > header .sd small{color:var(--mute);font-size:12px}
.spgame > header .mid{text-align:center;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;color:var(--mute)} .spgame > header .mid b{display:block;font-size:26px;color:var(--ink);letter-spacing:0;font-variant-numeric:tabular-nums}
.spgame .meta{display:flex;flex-wrap:wrap;gap:6px 14px;padding:8px 14px;font-size:12.5px;color:var(--mute);border-bottom:1px solid var(--line)} .spgame .meta b{color:var(--ink);font-weight:600}
.spgame .read{margin:0;padding:12px 14px;font-size:14.5px;line-height:1.5} .spgame .read b{font-weight:700}
.spgame .cols{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line)} .spgame .cols > div{padding:10px 14px 12px;min-width:0} .spgame .cols > div + div{border-left:1px solid var(--line)}
@media (max-width:640px){ .spgame .cols{grid-template-columns:1fr} .spgame .cols > div + div{border-left:0;border-top:1px solid var(--line)} }
.spgame h3{margin:0 0 6px;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);display:flex;align-items:center;gap:7px}
.spgame ul{list-style:none;margin:0;padding:0} .spgame li{display:flex;gap:8px;align-items:baseline;padding:5px 0;border-bottom:1px dashed color-mix(in srgb,var(--line) 70%,transparent);font-size:13.5px} .spgame li:last-child{border-bottom:0}
.spgame li b{font-weight:600} .spgame li span{margin-left:auto;font-family:var(--display);font-weight:700;font-size:15px;font-variant-numeric:tabular-nums;white-space:nowrap} .spgame li small{color:var(--mute);font-size:12px}
.spgame li .tg{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.05em;text-transform:uppercase;border-radius:5px;padding:1px 6px;background:color-mix(in srgb,var(--bad) 22%,transparent);color:var(--ink);flex:none}
.spgame li .tg.q{background:color-mix(in srgb,var(--warn) 25%,transparent)}
.spbars{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;border-top:1px solid var(--line)} .spbars > div{padding:10px 12px;text-align:center;min-width:0} .spbars > div + div{border-left:1px solid var(--line)}
.spbars b{display:block;font-family:var(--display);font-weight:800;font-size:28px;line-height:1;font-variant-numeric:tabular-nums} .spbars small{display:block;margin-top:3px;font-size:11.5px;color:var(--mute);line-height:1.3}
.spbars .hi b{color:var(--good)}
.spstamp{max-width:1360px;margin:18px auto 0;color:var(--mute);font-size:12px;line-height:1.5}
.spsrch{display:flex;gap:8px;margin:0 0 10px} .spsrch input{flex:1;min-width:0;font:inherit;font-size:16px;padding:10px 12px;border:1.5px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink)}
.sptbl{width:100%;border-collapse:collapse;font-size:13.5px} .sptbl th{font-family:var(--display);font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);text-align:right;padding:6px 6px;border-bottom:1px solid var(--line);white-space:nowrap}
.sptbl th:first-child,.sptbl td:first-child{text-align:left} .sptbl td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.sptbl td:first-child{white-space:normal} .sptbl td b{font-weight:600} .sptbl td small{display:block;color:var(--mute);font-size:11.5px}
.sptbl tr.pr{cursor:pointer} .sptbl tr.pr:hover td{background:color-mix(in srgb,var(--ink) 4%,transparent)} .sptbl tr.pr[hidden]{display:none}
.sptbl tr.pd td{background:var(--chalk);white-space:normal;text-align:left;padding:10px 12px}
.spcard{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:4px 14px 8px;overflow-x:auto}
.spdet{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px} .spdet h4{margin:0 0 6px;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.spdet table{width:100%;border-collapse:collapse;font-size:12.5px} .spdet td,.spdet th{padding:3px 4px;text-align:right;border-bottom:1px solid var(--line)} .spdet td:first-child,.spdet th:first-child{text-align:left}
.spdet .lad{display:flex;flex-wrap:wrap;gap:6px} .spdet .lad span{border:1px solid var(--line);border-radius:8px;padding:4px 8px;font-size:12.5px;background:var(--card)} .spdet .lad b{font-family:var(--display);font-size:15px}
.splive{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
.splive .spgame{margin:0} .splive .st{font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;padding:2px 8px;border-radius:999px;border:1px solid var(--line)} .splive .st.in{background:var(--red);border-color:var(--red);color:#fff}
.splive .bx{padding:8px 14px 12px} .splive .bx li span em{font-style:normal;color:var(--mute);font-size:12px;margin-left:6px}
.splive .bx li.hit span{color:var(--good)}
.spmu{display:inline-flex;align-items:center;gap:5px;margin-top:2px;flex-wrap:wrap} .spmu i{font-style:normal;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.02em;color:#fff;border-radius:6px;padding:3px 8px;text-shadow:0 1px 1px rgba(0,0,0,.35)} .spmu b{font-family:var(--display);font-size:12px;color:var(--mute);text-transform:uppercase}
.spteams{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:12px}
.spteams .spgame{margin:0} .spteams .spgame > header{grid-template-columns:minmax(0,1fr) auto}
.spform{display:inline-flex;gap:3px} .spform i{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:5px;font:800 11px/1 var(--display);font-style:normal;color:#fff;background:var(--mute)} .spform i.W{background:#2f8f5b} .spform i.L{background:#b8433a} .spform i.D{background:#7a8594}
"""


def shell(sport, slug, title, desc, body, chips="", js="", css=""):
    lg = SHORT.get(sport, sport.upper())
    return (f'<title>BetSweep · {E(lg)} {E(title)}</title>\n<style>{TCSS}</style>\n<style>{HOME_CSS}{SP_CSS}{css}</style>\n'
            f'<div class="top">\n  <div class="mast">\n    <h1><small>{E(NAME.get(sport, lg))}</small><b>{E(title)}</b></h1>\n    <p>{E(desc)}</p>\n  </div>\n  <nav class="nav" aria-label="jump to">{chips}</nav>\n</div>\n'
            f'<div class="spwrap">\n{body}\n</div>\n' + (f'<script>{js}</script>\n' if js else ""))


_HAVE = None
def have():
    global _HAVE
    if _HAVE is None: _HAVE = {k: True for k in KIND if os.path.exists(os.path.join(OUT, f"{k}_board.json")) and os.path.exists(os.path.join(OUT, f"{k}-boards.html"))}
    return _HAVE


# ============================================================ NBA
NSTAT = (("pts", "points", "Points"), ("reb", "rebounds", "Rebounds"), ("ast", "assists", "Assists"), ("fg3", "threes", "Threes"))
NIDX = {"pts": 3, "reb": 4, "ast": 5, "fg3": 6}      # in a player's recent rows: [date, opp, min, pts, reb, ast, fg3]
FLOOR = {"pts": 15, "reb": 6, "ast": 4, "fg3": 2}      # the smallest line worth calling a leg (books start their main lines about here)


def rest_txt(rest):
    """the board's rest is days since the last game (build_nba's reading): 1 is the second night of a back-to-back"""
    if rest is None: return ""
    return "Second night of a back-to-back" if rest == 1 else f"{rest - 1} day{'s' if rest - 1 != 1 else ''} of rest"


def nba_ctx(B):
    import build_nba as N
    teams = B.get("teams") or {}
    col = lambda ab: (teams.get(ab) or {}).get("color") or N.COL.get(ab, ("3a4656",))[0]
    G = {g["id"]: g for g in B["games"]}
    return N, col, G


def nba_sub(p, G, col):
    g = G.get(p.get("game")) or {}
    home = g.get("home") == p["team"]
    return f'{E(p.get("pos") or p.get("grp") or "")} · {badge(p["team"], col(p["team"]))} {E(p["team"])} {"vs" if home else "@"} {E(p.get("opp") or "")} · {E((g.get("tipct") or "").replace(" PM", "p").replace(" AM", "a"))}'


def nba_previews(B):
    N, col, G = nba_ctx(B); T = B.get("teams") or {}
    by = {}
    for p in B["players"]: by.setdefault(p["team"], []).append(p)
    secs = []
    for g in B["games"]:
        a, h = g["away"], g["home"]; pa, ph = (g.get("proj") or {}).get(a), (g.get("proj") or {}).get(h)
        lead = ""
        if pa is not None and ph is not None:
            fav, dog, m = (h, a, ph - pa) if ph >= pa else (a, h, pa - ph)
            lead = (f'The model has <b>{E(fav)} by {m:.1f}</b>, {pa + ph:.0f} points in all. ')
        for ab in (a, h):
            out = [o for o in (T.get(ab) or {}).get("out") or [] if o.get("tag") in ("Out", "Doubtful")]
            if out: lead += f'{E(ab)} is without {", ".join(E(o["name"]) for o in out[:4])}{" and more" if len(out) > 4 else ""}. '
        top = sorted(B["players"], key=lambda p: -(p["proj"].get("pts") or 0))
        top = [p for p in top if p.get("game") == g["id"]][:1]
        if top: lead += f'Top scorer on the board: <b>{E(top[0]["name"])}</b>, {top[0]["proj"]["pts"]:.1f} points.'
        def side(ab):
            t = T.get(ab) or {}; ps = sorted(by.get(ab, []), key=lambda p: -(p["proj"].get("pts") or 0))[:5]
            rows = "".join(f'<li><b>{E(p["name"])}</b><small>{E(p.get("pos") or "")} · {p.get("min", 0):.0f} min</small><span>{p["proj"]["pts"]:.1f}<small> pts</small></span></li>' for p in ps)
            outs = "".join(f'<li><i class="tg{"" if o.get("tag") in ("Out", "Doubtful") else " q"}">{E(o.get("tag") or "")}</i><b>{E(o["name"])}</b><small>{E(o.get("note") or "")}</small></li>' for o in (t.get("out") or []))
            rest = t.get("rest")
            return (f'<div><h3>{badge(ab, col(ab))} {E(ab)} · who carries it</h3><ul>{rows}</ul>'
                    + (f'<h3 style="margin-top:10px">Injury report</h3><ul>{outs}</ul>' if outs else "")
                    + (f'<p class="none" style="margin-top:8px;font-size:12.5px">{rest_txt(rest)}.</p>' if rest_txt(rest) else "") + '</div>')
        state = g.get("state"); sc = g.get("score") or {}
        mid = (f'{E(sc.get(a, ""))}–{E(sc.get(h, ""))}<small style="display:block">{E(g.get("detail") or "")}</small>' if state in ("in", "post") else
               f'<b>{"–" if pa is None else f"{pa:.0f}"}–{"–" if ph is None else f"{ph:.0f}"}</b>model')
        secs.append(f'<section class="spgame" id="{E(g["key"])}"><header><div class="sd">{badge(a, col(a))}<b>{E((T.get(a) or {}).get("name") or g.get("away_name") or a)}</b><small>Away</small></div>'
                    f'<div class="mid">{mid}</div><div class="sd h">{badge(h, col(h))}<b>{E((T.get(h) or {}).get("name") or g.get("home_name") or h)}</b><small>Home</small></div></header>'
                    f'<div class="meta"><span><b>{E(g.get("tipct") or "")}</b></span><span>{E(g.get("venue") or "")}</span>'
                    + (f'<span>Line: <b>{E((g.get("line") or {}).get("details") or "")}</b></span>' if (g.get("line") or {}).get("details") else "") + '</div>'
                    f'<p class="read">{lead}</p><div class="cols">{side(a)}{side(h)}</div>'
                    f'<p class="read" style="border-top:1px solid var(--line);font-size:13px"><a href="{root("nba")}#{E(g["key"])}">Open the full board</a> · <a href="{root("nba")}trends/?g={E(g["id"])}">Trends for this game</a></p></section>')
    chips = " ".join(f'<a href="#{E(g["key"])}">{E(g["away"])}·{E(g["home"])}</a>' for g in B["games"])
    return shell("nba", "previews/", "Game previews", f"The read before tip for every NBA game on {B.get('day_label') or 'the slate'}: the model's score, who carries each side and who is out.",
                 "\n".join(secs), chips)


def nba_news(B):
    N, col, G = nba_ctx(B); T = B.get("teams") or {}
    order = []
    for g in B["games"]: order += [g["away"], g["home"]]
    secs = []
    n = 0
    for ab in order:
        t = T.get(ab) or {}; outs = t.get("out") or []
        if not outs: continue
        n += len(outs)
        rows = "".join(f'<li><i class="tg{"" if o.get("tag") in ("Out", "Doubtful") else " q"}">{E(o.get("tag") or "")}</i><div><b>{E(o["name"])}</b><small> · {E(o.get("note") or "")}'
                       + (f' · back about {E(fmt_ct(o["ret"] + "T12:00:00", "%-m/%-d"))}' if o.get("ret") else "") + f'</small>'
                       + (f'<p style="margin:3px 0 0;color:var(--mute);font-size:12.5px;line-height:1.45">{E(o.get("why"))}</p>' if o.get("why") else "") + '</div></li>' for o in outs)
        secs.append(f'<section class="spgame" id="t-{E(ab)}"><header style="grid-template-columns:1fr auto"><div class="sd">{badge(ab, col(ab))}<b>{E(t.get("name") or ab)}</b><small>{"vs" if t.get("home") else "at"} {E(t.get("opp") or "")}</small></div>'
                    f'<div class="mid"><b>{len(outs)}</b>listed</div></header><div class="bx" style="padding:6px 14px 10px"><ul>{rows}</ul></div></section>')
    body = (f'<p class="sppre">From ESPN\'s injury report as of <b>{E(fmt_ct(B.get("injuries_at")))}</b>. The model treats a player listed out or doubtful as out and hands his minutes to the players who are left; '
            'questionable and probable players stay in.</p>' + ("\n".join(secs) if secs else '<p class="none">Nobody is listed on tonight\'s teams.</p>'))
    chips = " ".join(f'<a href="#t-{E(ab)}">{E(ab)}</a>' for ab in order if (T.get(ab) or {}).get("out"))
    return shell("nba", "news/", "News desk", f"Who is out, doubtful or questionable for tonight's NBA games: {n} players on the report.", body, chips)


def nba_legs(B):
    """per player and stat: his recent games against every rung of the model's ladder"""
    out = []
    for p in B["players"]:
        if p.get("status") in ("Out", "Doubtful"): continue
        rec = p.get("recent") or []
        for s, word, lab in NSTAT:
            for ln, ch in (p.get("ladder") or {}).get(s) or []:
                if ln < FLOOR[s]: continue
                vals = [r[NIDX[s]] for r in rec]
                out.append({"p": p, "s": s, "word": word, "ln": ln, "ch": ch, "vals": vals, "lab": [f"{r[0]} {r[1]}" for r in rec]})
    return out


def nba_best(B):
    N, col, G = nba_ctx(B)
    legs = [l for l in nba_legs(B) if 0.58 <= l["ch"] <= 0.9]
    # the strongest read per player: the highest line he is still likely to reach (one card per player, like Model's Best)
    best = {}
    for l in legs:
        k = l["p"]["id"]
        if k not in best or (l["ln"] / FLOOR[l["s"]], l["ch"]) > (best[k]["ln"] / FLOOR[best[k]["s"]], best[k]["ch"]): best[k] = l
    pick = sorted(best.values(), key=lambda l: -l["ch"])[:24]
    cards = []
    for i, l in enumerate(pick):
        p = l["p"]; bars, hits = h5(l["vals"], l["ln"], l["lab"], f'{l["ln"]}+') or ("", 0)
        why = f'<p class="why"><b>Projection {p["proj"][l["s"]]:.1f}</b> in {p.get("min", 0):.0f} minutes; season {p["avg"][l["s"]]:.1f}, last ten {p["l10"][l["s"]]:.1f}.</p>'
        cards.append(card(E(p["name"]), nba_sub(p, G, col), f'{l["ln"]}+ {l["word"]}', l["ch"], bars, extra=why, attrs=f' data-g="{E(p.get("game"))}"'))
    gchips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    body = ('<p class="sppre"><b>No FanDuel prices for the NBA yet,</b> so these are the model\'s strongest reads, not edges: for each player, the highest main line (15+ points, 6+ rebounds, 4+ assists, 2+ threes and up) '
            'the model gives a 58–90% chance. Once prices are saved, this page ranks by the gap between the model and the price, like the NFL\'s.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All games</button>{gchips}</div>'
            f'<div class="plays" id="spl">{"".join(cards)}</div><p class="none" id="spnone" hidden>Nothing for that game.</p>')
    return shell("nba", "best/", "Model's Best", f"The NBA model's strongest player reads for {B.get('day_label') or 'tonight'}, one per player, with his last five games against the line.", body, js=FILTER_JS)


def nba_trends(B):
    N, col, G = nba_ctx(B)
    rows = {}
    for l in nba_legs(B):
        if len(l["vals"]) < 5: continue
        hits = sum(1 for v in l["vals"] if v >= l["ln"])
        if hits < 4: continue
        k = (l["p"]["id"], l["s"])
        if k not in rows or l["ln"] > rows[k]["ln"]: rows[k] = dict(l, hits=hits)
    xs = sorted(rows.values(), key=lambda l: (-l["hits"], -l["ch"]))
    cards = []
    for l in xs:
        p = l["p"]; bars, _ = h5(l["vals"], l["ln"], l["lab"], f'{l["ln"]}+')
        tag = "Model agrees" if l["ch"] >= 0.6 else "Model doubts" if l["ch"] < 0.45 else "Coin flip"
        cards.append(card(E(p["name"]), nba_sub(p, G, col), f'{l["ln"]}+ {l["word"]}', l["ch"], bars, tag,
                          extra=f'<p class="why">The streak says {l["hits"] * 20}%. The model, with tonight\'s minutes and matchup, says <b>{pct(l["ch"])}</b>.</p>',
                          attrs=f' data-g="{E(p.get("game"))}" data-s="{l["s"]}"'))
    gchips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    schips = "".join(f'<button type="button" data-s="{s}">{lab}</button>' for s, _, lab in NSTAT)
    body = (f'<p class="sppre">A streak here: he reached this line in at least 4 of his last 5 games. One card per player and stat, the highest line still on the run, '
            'with the model\'s own chance for tonight beside it. A streak the model doubts is worth a second look before it goes on a slip.</p>'
            f'<div class="spf" id="sps"><button type="button" data-s="" class="on">All stats</button>{schips}</div>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All games</button>{gchips}</div>'
            f'<div class="plays" id="spl">{"".join(cards)}</div><button type="button" class="spmore" id="spmore" hidden>Show all</button><p class="none" id="spnone" hidden>No streaks for that filter.</p>')
    return shell("nba", "trends/", "Trend check", f"{len(xs)} NBA streaks for {B.get('day_label') or 'tonight'}: players who reached a line in 4 or 5 of their last 5, against the model's chance.", body, js=FILTER_JS)


def nba_players(B):
    N, col, G = nba_ctx(B)
    ps = sorted(B["players"], key=lambda p: -(p["proj"].get("pts") or 0))
    rows = "".join(f'<tr class="pr" data-id="{E(p["id"])}" data-n="{E((p["name"] + " " + p["team"]).lower())}"><td><b>{E(p["name"])}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("pos") or "")}'
                   + (f' · <i class="tg">{E(p["status"])}</i>' if p.get("status") else "") + f'</small></td><td>{p.get("min", 0):.0f}</td>'
                   + "".join(f'<td>{f1(p["proj"].get(s))}</td>' for s, _, _ in NSTAT) + '</tr>' for p in ps)
    body = ('<div class="spsrch"><input type="search" id="spq" placeholder="Find a player or team" aria-label="Find a player or team"></div>'
            '<div class="spcard"><table class="sptbl" id="sptbl"><thead><tr><th>Player</th><th>Min</th><th>Pts</th><th>Reb</th><th>Ast</th><th>3s</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="none" id="spnone" hidden>No player by that name tonight.</p>'
            '<p class="spstamp">Tap a player for his last five games and his chance at every line. Tonight\'s projections; everyone on tonight\'s teams.</p>')
    return shell("nba", "players/", "All players", f"Every NBA player on {B.get('day_label') or 'tonight'}'s slate: minutes, points, rebounds, assists and threes, his last five and his chance at every line.",
                 body, js=PLAYERS_JS.replace("__KIND__", "nba"))


def nba_teams(B):
    N, col, G = nba_ctx(B); T = B.get("teams") or {}
    by = {}
    for p in B["players"]: by.setdefault(p["team"], []).append(p)
    cards = []
    for g in B["games"]:
        for ab in (g["away"], g["home"]):
            t = T.get(ab) or {}; ps = sorted(by.get(ab, []), key=lambda p: -(p["proj"].get("pts") or 0))
            pr = (g.get("proj") or {}).get(ab)
            rows = "".join(f'<li><b>{E(p["name"])}</b><small>{p.get("min", 0):.0f} min</small><span>{p["proj"]["pts"]:.1f}<small> · {p["proj"]["reb"]:.1f} · {p["proj"]["ast"]:.1f}</small></span></li>' for p in ps[:8])
            outs = ", ".join(f'{E(o["name"])} ({E(o.get("tag") or "")})' for o in t.get("out") or [])
            cards.append(f'<section class="spgame" id="t-{E(ab)}"><header><div class="sd">{badge(ab, col(ab))}<b>{E(t.get("name") or ab)}</b><small>{"vs" if t.get("home") else "at"} {E(t.get("opp") or "")} · {E(g.get("tipct") or "")}</small></div>'
                         f'<div class="mid"><b>{"–" if pr is None else f"{pr:.0f}"}</b>proj pts</div></header>'
                         f'<div class="meta"><span>{t.get("games", "–")} games</span><span>{rest_txt(t.get("rest"))}</span></div>'
                         f'<div class="bx" style="padding:6px 14px 4px"><h3 style="margin:6px 0">Rotation · pts · reb · ast</h3><ul>{rows}</ul></div>'
                         + (f'<p class="read" style="font-size:13px;border-top:1px solid var(--line)"><b>Out or listed:</b> {outs}</p>' if outs else "") + '</section>')
    return shell("nba", "teams/", "Teams", f"Every NBA team playing {B.get('day_label') or 'tonight'}: projected points, rest, the rotation and who is out.",
                 f'<div class="spteams">{"".join(cards)}</div>')


# ============================================================ soccer
def s_ctx(B):
    T = B.get("teams") or {}
    col = lambda ab: (T.get(ab) or {}).get("color") or "3a4656"
    M = {m["id"]: m for m in B.get("matches") or []}
    return T, col, M


def s_name(p): return p.get("full") or p.get("name")


def s_sub(p, T, col, M):
    m = M.get(p.get("match")) or {}
    return f'{E(p.get("role") or p.get("pos") or "")} · {badge(p["team"], col(p["team"]))} {E(p["team"])} {"vs" if p.get("home") else "@"} {E(p.get("opp") or "")} · {E((m.get("koct") or ""))}'


def s_matches(B):
    return [m for m in B.get("matches") or [] if m.get("state") != "post"] or (B.get("matches") or [])


def line_markets(m):
    """[(label, model chance, the price's no-vig chance, American odds)] for the match lines ESPN carries (DraftKings')"""
    L = m.get("line") or {}; P = m.get("p") or {}; out = []
    three = [implied(L.get(k)) for k in ("home_ml", "draw_ml", "away_ml")]
    if all(three):
        s = sum(three)
        for k, lab, odd in (("home", f'{m["home"]} to win', "home_ml"), ("draw", "Draw", "draw_ml"), ("away", f'{m["away"]} to win', "away_ml")):
            if P.get(k) is not None: out.append((lab, P[k], three[("home", "draw", "away").index(k)] / s, L.get(odd)))
    ou = [implied(L.get("over")), implied(L.get("under"))]
    if all(ou) and L.get("total") == 2.5 and P.get("over25") is not None:
        s = sum(ou); out.append(("Over 2.5 goals", P["over25"], ou[0] / s, L.get("over"))); out.append(("Under 2.5 goals", 1 - P["over25"], ou[1] / s, L.get("under")))
    return out


def s_previews(sport, B):
    T, col, M = s_ctx(B)
    by = {}
    for p in B["players"]: by.setdefault(p["match"], []).append(p)
    secs = []
    for m in s_matches(B):
        a, h = m["away"], m["home"]; P = m.get("p") or {}; xg = m.get("xg") or {}
        ta, th = T.get(a) or {}, T.get(h) or {}
        ps = by.get(m["id"], [])
        fav = max((("home", h), ("draw", None), ("away", a)), key=lambda x: P.get(x[0]) or 0)
        lead = (f'The model makes it <b>{E(h)} {xg.get("home", 0):.1f} – {xg.get("away", 0):.1f} {E(a)}</b> in expected goals'
                + (f', with <b>{E(fav[1])}</b> the likelier winner ({pct(P.get(fav[0]))}).' if fav[1] else f'; a draw is the single likeliest result ({pct(P.get("draw"))}).')
                + f' Over 2.5 goals: {pct(P.get("over25"))}. Both teams score: {pct(P.get("btts"))}.')
        n = B.get("n_clubs") or 20
        if (th.get("att") or [None])[0] and (ta.get("def") or [None])[0] and (ta.get("att") or [None])[0] and (th.get("def") or [None])[0]:
            lead += (f' Matchups, as on the boards (#1 attack scores the most, #1 defence allows the most): <b>{E(h)} attack #{th["att"][0]} vs {E(a)} defence #{n + 1 - ta["def"][0]}</b>, '
                     f'<b>{E(a)} attack #{ta["att"][0]} vs {E(h)} defence #{n + 1 - th["def"][0]}</b>.')
        edges = [x for x in line_markets(m) if x[1] - x[2] >= 0.04]
        if edges:
            e = max(edges, key=lambda x: x[1] - x[2])
            lead += f' Biggest gap with the posted price: <b>{E(e[0])}</b>, model {pct(e[1])} against {pct(e[2])} in DraftKings\' price.'
        def side(ab, t, home):
            mine = [p for p in ps if p["team"] == ab]
            gs = sorted(mine, key=lambda p: -(p.get("p_goal") or 0))[:4]; cr = sorted(mine, key=lambda p: -(p.get("p_assist") or 0))[:2]
            rows = "".join(f'<li><b>{E(s_name(p))}</b><small>{E(p.get("role") or p.get("pos") or "")}</small><span>{pct(p.get("p_goal"))}<small> to score</small></span></li>' for p in gs)
            rows += "".join(f'<li><b>{E(s_name(p))}</b><small>{E(p.get("role") or p.get("pos") or "")}</small><span>{pct(p.get("p_assist"))}<small> to assist</small></span></li>' for p in cr)
            outs = "".join(f'<li><i class="tg{" q" if x in (t.get("doubt") or []) else ""}">{E(x.get("tag") or "")}</i><b>{E(x["name"])}</b><small>{E(x.get("why") or "")}</small></li>' for x in (t.get("out") or []) + (t.get("doubt") or []))
            form = "".join(f'<i class="{c}">{c}</i>' for c in str(t.get("form") or "")[-5:])
            return (f'<div><h3>{badge(ab, col(ab))} {E(t.get("name") or ab)} {f"<span class=spform>{form}</span>" if form else ""}</h3>'
                    f'<p class="none" style="font-size:12.5px;margin:0 0 6px">{E(t.get("record") or "")}{(" · last: " + E(t["last"])) if t.get("last") else ""}</p><ul>{rows}</ul>'
                    + (f'<h3 style="margin-top:10px">Out or doubtful</h3><ul>{outs}</ul>' if outs else "") + '</div>')
        sc = (m.get("scores") or [])[:3]
        bars = (f'<div class="spbars"><div class="{"hi" if fav[0] == "home" else ""}"><b>{pct(P.get("home"))}</b><small>{E(h)} win</small></div>'
                f'<div class="{"hi" if fav[0] == "draw" else ""}"><b>{pct(P.get("draw"))}</b><small>Draw</small></div><div class="{"hi" if fav[0] == "away" else ""}"><b>{pct(P.get("away"))}</b><small>{E(a)} win</small></div></div>')
        state = m.get("state"); s = m.get("score") or {}
        mid = (f'{E(s.get(h, s.get("home", "")))}–{E(s.get(a, s.get("away", "")))}<small style="display:block">{E(m.get("detail") or "")}</small>' if state in ("in", "post") and s else
               f'<b>{xg.get("home", 0):.1f}–{xg.get("away", 0):.1f}</b>xG')
        secs.append(f'<section class="spgame" id="{E(m["key"])}"><header><div class="sd">{badge(h, col(h))}<b>{E(th.get("name") or h)}</b><small>Home</small></div>'
                    f'<div class="mid">{mid}</div><div class="sd h">{badge(a, col(a))}<b>{E(ta.get("name") or a)}</b><small>Away</small></div></header>'
                    f'<div class="meta"><span><b>{E(m.get("koct") or "")}</b></span><span>{E(m.get("venue") or "")}</span>'
                    + (f'<span>Gameweek {E(m["gw"])}</span>' if isinstance(m.get("gw"), int) and m["gw"] < 100 else "") + (f'<span>Likeliest scores: <b>{", ".join(E(x[0]) for x in sc)}</b></span>' if sc else "")
                    + ('<span><b>Line-ups in</b></span>' if m.get("lineups") else "") + f'</div>{bars}<p class="read">{lead}</p><div class="cols">{side(h, th, True)}{side(a, ta, False)}</div>'
                    f'<p class="read" style="border-top:1px solid var(--line);font-size:13px"><a href="{root(sport)}#{E(m["key"])}">Open the full board</a> · <a href="{root(sport)}trends/?g={E(m["id"])}">Trends for this match</a></p></section>')
    chips = " ".join(f'<a href="#{E(m["key"])}">{E(m["home"])}·{E(m["away"])}</a>' for m in s_matches(B))
    return shell(sport, "previews/", "Match previews", f"The read before kickoff for every {NAME[sport]} match on the board: expected goals, the result and goals chances, the threats on each side and who is out.",
                 "\n".join(secs), chips)


def s_news(sport, B):
    T, col, M = s_ctx(B)
    secs, n = [], 0
    seen = []
    for m in s_matches(B):
        for ab in (m["home"], m["away"]):
            if ab in seen: continue
            seen.append(ab); t = T.get(ab) or {}; xs = [(x, "o") for x in t.get("out") or []] + [(x, "q") for x in t.get("doubt") or []]
            if not xs: continue
            n += len(xs)
            rows = "".join(f'<li><i class="tg{" q" if k == "q" else ""}">{E(x.get("tag") or "")}</i><div><b>{E(x["name"])}</b><small> · {E(x.get("pos") or "")}'
                           + (f' · {x["starts"]} starts, {x["mins"]} min this season' if x.get("starts") is not None else "") + f'</small>'
                           + (f'<p style="margin:3px 0 0;color:var(--mute);font-size:12.5px">{E(x.get("why"))}</p>' if x.get("why") else "") + '</div></li>' for x, k in xs)
            secs.append(f'<section class="spgame" id="t-{E(ab)}"><header style="grid-template-columns:1fr auto"><div class="sd">{badge(ab, col(ab))}<b>{E(t.get("name") or ab)}</b><small>{E(m.get("koct") or "")}</small></div>'
                        f'<div class="mid"><b>{len(xs)}</b>listed</div></header><div class="bx" style="padding:6px 14px 10px"><ul>{rows}</ul></div></section>')
    lu = [m for m in s_matches(B) if m.get("lineups")]
    src = "the Fantasy Premier League feed" if sport == "epl" else "the league's injury feed"
    body = (f'<p class="sppre">From {src} as of <b>{E(fmt_ct(B.get("fpl_at") or B.get("built")))}</b>. A player listed out is left out of the model; a percentage is his chance of playing. '
            + (f'Confirmed line-ups are in for {len(lu)} match{"es" if len(lu) != 1 else ""}.' if lu else 'Line-ups land about an hour before kickoff and change the player numbers more than anything.') + '</p>'
            + ("\n".join(secs) if secs else '<p class="none">Nobody is listed for the clubs on the board.</p>'))
    if sport != "epl" and not secs:
        body = '<p class="sppre">This league\'s board has no injury list yet. Line-ups land about an hour before kickoff; check them before a player bet.</p>'
    chips = " ".join(f'<a href="#t-{E(ab)}">{E(ab)}</a>' for ab in seen if (T.get(ab) or {}).get("out") or (T.get(ab) or {}).get("doubt"))
    return shell(sport, "news/", "News desk", f"Who is out or doubtful for the {NAME[sport]} clubs on the board: {n} players listed.", body, chips)


S_STATS = (("goal", "To score", None), ("assist", "To assist", None), ("shots", "Shots", 5), ("sot", "Shots on target", 6))
SIDX = {"goal": 3, "assist": 4, "shots": 5, "sot": 6}   # recent rows: [date, opp, min, goals, assists, shots, sot, started]


def s_legs(B):
    out = []
    for p in B["players"]:
        st = (p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status")
        if st in ("Out", "0%"): continue
        rec = p.get("recent") or []; lab = [f"{r[0]} {r[1]}" for r in rec]
        for s, word, _ in S_STATS:
            vals = [r[SIDX[s]] for r in rec if len(r) > SIDX[s]]
            if s == "goal":
                if p.get("p_goal") is not None: out.append({"p": p, "s": s, "word": "Anytime goal", "ln": 1, "ch": p["p_goal"], "vals": vals, "lab": lab})
            elif s == "assist":
                if p.get("p_assist") is not None: out.append({"p": p, "s": s, "word": "Anytime assist", "ln": 1, "ch": p["p_assist"], "vals": vals, "lab": lab})
            else:
                for ln, ch in (p.get("ladder") or {}).get(s) or []:
                    out.append({"p": p, "s": s, "word": f'{ln}+ {"shots on target" if s == "sot" else "shots"}', "ln": ln, "ch": ch, "vals": vals, "lab": lab})
    return out


def s_best(sport, B):
    T, col, M = s_ctx(B)
    # match lines: the model against DraftKings' price (no-vig), where ESPN carries one
    lines = []
    for m in s_matches(B):
        if m.get("state") != "pre": continue
        for lab, p, bk, o in line_markets(m):
            if p - bk >= 0.03: lines.append((p - bk, m, lab, p, bk, o))
    lines.sort(key=lambda x: -x[0])
    lc = "".join(card(E(lab), f'{badge(m["home"], col(m["home"]))} {E(m["home"])} vs {E(m["away"])} {badge(m["away"], col(m["away"]))} · {E(m.get("koct") or "")}',
                      f'{lab} · DraftKings {"+" if (o or 0) > 0 else ""}{E(o)}', p, bk=bk, extra=f'<p class="why">The model\'s expected goals: {E(m["home"])} {(m.get("xg") or {}).get("home", 0):.2f}, {E(m["away"])} {(m.get("xg") or {}).get("away", 0):.2f}.</p>',
                      attrs=f' data-g="{E(m["id"])}"') for _, m, lab, p, bk, o in lines[:12])
    # players: the likeliest scorers and the steadiest shot lines, one per player
    legs = s_legs(B)
    sc = sorted([l for l in legs if l["s"] == "goal" and (l["p"].get("xi") is not False)], key=lambda l: -l["ch"])[:12]
    sh = {}
    for l in legs:
        if l["s"] in ("shots", "sot") and 0.58 <= l["ch"] <= 0.9:
            k = l["p"]["id"]
            if k not in sh or (l["s"] == "sot", l["ln"], l["ch"]) > (sh[k]["s"] == "sot", sh[k]["ln"], sh[k]["ch"]): sh[k] = l
    sh = sorted(sh.values(), key=lambda l: -l["ch"])[:12]
    def pc(l):
        p = l["p"]; bars, _ = h5(l["vals"], l["ln"], l["lab"], "a goal" if l["s"] == "goal" else f'{l["ln"]}+') or ("", 0)
        per = p.get("per90") or {}
        why = (f'<p class="why"><b>{per.get("xg", 0):.2f} xG per 90</b>, {per.get("shots", 0):.1f} shots per 90; '
               f'{(p.get("tot") or {}).get("goals", 0)} goals in {p.get("apps", "–")} games. Expected to play about {p.get("start_min", 0)} minutes if he starts.</p>')
        return card(E(s_name(p)), s_sub(p, T, col, M), l["word"], l["ch"], bars, extra=why, attrs=f' data-g="{E(p.get("match"))}"')
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B) if m.get("state") == "pre")
    body = ('<p class="sppre"><b>Match lines</b> are set against the price ESPN carries (DraftKings\', with the bookmaker\'s margin taken out), so the gap there is a real one. '
            '<b>No FanDuel prices for player bets yet:</b> the scorer and shot cards are the model\'s strongest reads, not edges. Check line-ups before a player bet.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div><div id="spl">'
            + (f'<h2 class="sph2">Match lines <small>model against the price</small></h2><div class="plays">{lc}</div>' if lc else '<h2 class="sph2">Match lines</h2><p class="none">No match line where the model beats the posted price by 3 points or more.</p>')
            + f'<h2 class="sph2">Likeliest scorers <small>anytime goal</small></h2><div class="plays">{"".join(pc(l) for l in sc)}</div>'
            + f'<h2 class="sph2">Shot lines <small>one per player</small></h2><div class="plays">{"".join(pc(l) for l in sh)}</div></div><p class="none" id="spnone" hidden>Nothing for that match.</p>')
    return shell(sport, "best/", "Model's Best", f"The {NAME[sport]} model's best reads: match lines against the posted price, the likeliest scorers and the steadiest shot lines.", body, js=FILTER_JS)


def s_trends(sport, B):
    T, col, M = s_ctx(B)
    rows = {}
    for l in s_legs(B):
        if len(l["vals"]) < 5 or l["s"] == "assist": continue
        hits = sum(1 for v in l["vals"] if v >= l["ln"])
        need = 3 if l["s"] == "goal" else 4
        if hits < need: continue
        k = (l["p"]["id"], l["s"])
        if k not in rows or l["ln"] > rows[k]["ln"]: rows[k] = dict(l, hits=hits)
    xs = sorted(rows.values(), key=lambda l: (l["s"] != "goal", -l["hits"], -l["ch"]))
    cards = []
    for l in xs:
        p = l["p"]; bars, _ = h5(l["vals"], l["ln"], l["lab"], "a goal" if l["s"] == "goal" else f'{l["ln"]}+')
        tag = "Model agrees" if l["ch"] >= 0.6 else "Model doubts" if l["ch"] < 0.4 else "Coin flip"
        if l["s"] == "goal": tag = "On a run"
        cards.append(card(E(s_name(p)), s_sub(p, T, col, M), l["word"], l["ch"], bars, tag,
                          extra=f'<p class="why">{l["hits"]} of his last 5. The model, with this opponent and his minutes, says <b>{pct(l["ch"])}</b>.</p>',
                          attrs=f' data-g="{E(p.get("match"))}" data-s="{l["s"]}"'))
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B))
    schips = '<button type="button" data-s="goal">Scorers</button><button type="button" data-s="shots">Shots</button><button type="button" data-s="sot">On target</button>'
    body = ('<p class="sppre">A streak here: he scored in 3 or more of his last 5, or reached a shot line in at least 4 of his last 5. One card per player and stat, the highest line still on the run, '
            'with the model\'s own chance for this match beside it. "Players tend to have streaks": this is where to see them, and where the model disagrees.</p>'
            f'<div class="spf" id="sps"><button type="button" data-s="" class="on">All</button>{schips}</div>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div>'
            f'<div class="plays" id="spl">{"".join(cards)}</div><button type="button" class="spmore" id="spmore" hidden>Show all</button><p class="none" id="spnone" hidden>No streaks for that filter.</p>')
    return shell(sport, "trends/", "Trend check", f"{len(xs)} {NAME[sport]} streaks: scorers on a run and shot lines reached in 4 or 5 of the last 5, against the model's chance.", body, js=FILTER_JS)


def s_players(sport, B):
    T, col, M = s_ctx(B)
    ps = sorted(B["players"], key=lambda p: -(p.get("p_goal") or 0))
    rows = "".join(f'<tr class="pr" data-id="{E(p["id"])}" data-n="{E((s_name(p) + " " + p["team"] + " " + (p.get("role") or "")).lower())}"><td><b>{E(s_name(p))}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("role") or p.get("pos") or "")}'
                   + (f' · <i class="tg q">{E((p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status"))}</i>' if p.get("status") else "") + f'</small></td>'
                   f'<td>{pct(p.get("p_goal"))}</td><td>{pct(p.get("p_assist"))}</td><td>{f1(p.get("shots"))}</td><td>{f1(p.get("sot"))}</td></tr>' for p in ps)
    body = ('<div class="spsrch"><input type="search" id="spq" placeholder="Find a player, club or position (RW, CDM, ST...)" aria-label="Find a player, club or position"></div>'
            '<div class="spcard"><table class="sptbl" id="sptbl"><thead><tr><th>Player</th><th>Goal</th><th>Assist</th><th>Shots</th><th>On tgt</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="none" id="spnone" hidden>No player by that name on the board.</p>'
            '<p class="spstamp">Tap a player for his last five, his season and his chance at every shot line. Positions are exact roles (RW, CDM, ST) from the clubs\' recent line-ups.</p>')
    return shell(sport, "players/", "All players", f"Every {NAME[sport]} player on the board: chance to score and assist, shots, shots on target, his last five and his season.",
                 body, js=PLAYERS_JS.replace("__KIND__", "soccer"))


def s_teams(sport, B):
    T, col, M = s_ctx(B)
    nxt = {}
    for m in s_matches(B):
        nxt.setdefault(m["home"], (m, m["away"], "vs")); nxt.setdefault(m["away"], (m, m["home"], "at"))
    n = B.get("n_clubs") or len(T)
    cards = []
    for ab, t in sorted(T.items(), key=lambda kv: ((kv[1].get("att") or [99])[0] + (kv[1].get("def") or [99])[0], kv[0])):
        m, opp, ha = nxt.get(ab, (None, "", ""))
        form = "".join(f'<i class="{c}">{c}</i>' for c in str(t.get("form") or "")[-5:])
        def rk(k, lab, per):
            v = t.get(k)
            return f'<div><b>{ordinal(v[0])}</b><small>{lab}<br>{v[1]:.2f} {per}</small></div>' if v else f'<div><b>–</b><small>{lab}</small></div>'
        outs = ", ".join(E(x["name"]) for x in (t.get("out") or []))
        cards.append(f'<section class="spgame" id="t-{E(ab)}"><header><div class="sd">{badge(ab, col(ab))}<b>{E(t.get("name") or ab)}</b><small>{E(t.get("record") or "")} · W-D-L</small></div>'
                     f'<div class="mid">{f"<span class=spform>{form}</span>" if form else ""}</div></header>'
                     f'<div class="spbars">{rk("att", "Attack", "xG/game")}{rk("def", "Defence (1st best)", "xGA/game")}{rk("shots_for", "Shots for", "a game")}</div>'
                     f'<div class="meta">' + (f'<span>Next: <b>{E(ha)} {E(opp)}</b>, {E(m.get("koct") or "")}</span>' if m else "") + (f'<span>Last: {E(t["last"])}</span>' if t.get("last") else "") + '</div>'
                     + (f'<p class="read" style="font-size:13px"><b>Out:</b> {outs}</p>' if outs else "") + '</section>')
    return shell(sport, "teams/", "Teams", f"All {n} {NAME[sport]} clubs: attack and defence ranks (1st is the best), shots, form, the next match and who is out.",
                 '<p class="sppre">Ranks run 1 (best) to ' + str(n) + ', adjusted for the schedule: attack by the goals a club creates, defence by what it allows (1st allows the least). On the boards and the Mismatch Board a defence is ranked the other way, #1 allows the most, like the NFL\'s.</p>'
                 f'<div class="spteams">{"".join(cards)}</div>')


# ============================================================ college football
def c_previews(B):
    T = B.get("teams") or {}
    col = lambda ab: (T.get(ab) or {}).get("color") or "3a4656"
    secs = []
    for g in B["games"]:
        a, h = g["away"], g["home"]; ta, th = T.get(a) or {}, T.get(h) or {}
        mk, md, L = g.get("mkt") or {}, g.get("model") or {}, g.get("line") or {}
        lead = ""
        if mk:
            fav = h if (mk.get("margin") or 0) >= 0 else a
            lead = (f'The book has <b>{E(fav)} by {abs(mk.get("margin") or 0):g}</b>, {mk.get("total", 0):g} points in all: about {E(h)} {mk.get("home", 0):.0f}, {E(a)} {mk.get("away", 0):.0f}. ')
        if md:
            lead += f'BetSweep\'s rating says {E(h)} {md.get("home", 0):.0f}–{md.get("away", 0):.0f} {E(a)}. '
        lead += ('<b>The book leads here:</b> in a test on 751 games this season its spread was closer than the rating, so the gap is a question to ask (an injury, a quarterback, weather), not a bet by itself.')
        def side(ab, t):
            last = "".join(f'<li><b>{E(x.get("ha", ""))} {E(x.get("opp", ""))}</b><small>{E(x.get("d", ""))[5:].replace("-", "/")}</small><span>{E(x.get("res", ""))} {x.get("pf", "")}–{x.get("pa", "")}</span></li>' for x in (t.get("last") or [])[:5])
            rk = lambda k: ordinal((t.get(k) or [None])[0]) if t.get(k) else "–"
            return (f'<div><h3>{badge(ab, col(ab))} {E(t.get("name") or ab)}</h3><p class="none" style="font-size:12.5px;margin:0 0 6px">{E(t.get("record") or "")}'
                    + (f' · #{t["rank"]}' if t.get("rank") else "") + f' · {E(t.get("streak") or "")} · {t.get("ppg", "–")} scored, {t.get("papg", "–")} allowed a game · offense {rk("off")}, defense {rk("def")}</p><ul>{last}</ul></div>')
        state = g.get("state"); s = g.get("score") or {}
        mid = (f'{E(s.get(a, ""))}–{E(s.get(h, ""))}<small style="display:block">{E(g.get("detail") or "")}</small>' if state in ("in", "post") and s else
               f'<b>{E(L.get("details") or "–")}</b>{("O/U " + str(L.get("total"))) if L.get("total") else ""}')
        secs.append(f'<section class="spgame" id="{E(g["key"])}"><header><div class="sd">{badge(a, col(a))}<b>{E(ta.get("short") or ta.get("name") or a)}</b><small>{"Away" if not g.get("neutral") else "Neutral"}</small></div>'
                    f'<div class="mid">{mid}</div><div class="sd h">{badge(h, col(h))}<b>{E(th.get("short") or th.get("name") or h)}</b><small>{"Home" if not g.get("neutral") else "Neutral"}</small></div></header>'
                    f'<div class="meta"><span><b>{E(g.get("name") or "")}</b></span><span>{E(g.get("koct") or "")}</span><span>{E(g.get("venue") or "")}</span>' + (f'<span>{E(", ".join(g.get("tv") or []))}</span>' if g.get("tv") else "") + '</div>'
                    + (f'<div class="spbars"><div><b>{pct(mk.get("p_home"))}</b><small>{E(h)} win, by the book</small></div><div><b>{md.get("margin", 0):+.1f}</b><small>rating\'s {E(h)} margin</small></div><div><b>{md.get("total", 0):.0f}</b><small>rating\'s total</small></div></div>' if mk and md else "")
                    + f'<p class="read">{lead}</p><div class="cols">{side(a, ta)}{side(h, th)}</div></section>')
    chips = " ".join(f'<a href="#{E(g["key"])}">{E(g["away"])}·{E(g["home"])}</a>' for g in B["games"])
    return shell("cfb", "previews/", "Game previews", "College football's games on the board: the book's spread and total, BetSweep's rating beside it, each side's form and last five.",
                 '<p class="sppre"><b>Game lines only.</b> Tennessee does not allow bets on individual college athletes, so there are no player pages for college football.</p>' + "\n".join(secs), chips)


def c_teams(B):
    T = B.get("teams") or {}
    on = set()
    for g in B["games"]: on |= {g["home"], g["away"]}
    cards = []
    for ab in sorted(on, key=lambda x: ((T.get(x) or {}).get("net") or [999])[0]):
        t = T.get(ab) or {}
        rk = lambda k, lab: f'<div><b>{ordinal(t[k][0])}</b><small>{lab}<br>{t[k][1]:+.1f}</small></div>' if t.get(k) else f'<div><b>–</b><small>{lab}</small></div>'
        last = ", ".join(f'{E(x.get("res", ""))} {E(x.get("ha", ""))} {E(x.get("opp", ""))} {x.get("pf", "")}–{x.get("pa", "")}' for x in (t.get("last") or [])[:3])
        cards.append(f'<section class="spgame" id="t-{E(ab)}"><header><div class="sd">{badge(ab, t.get("color"))}<b>{E(t.get("name") or ab)}</b><small>{E(t.get("record") or "")}{(" · #" + str(t["rank"])) if t.get("rank") else ""} · {E(t.get("streak") or "")}</small></div>'
                     f'<div class="mid"><b>{t.get("ppg", "–")}</b>pts a game</div></header><div class="spbars">{rk("off", "Offense")}{rk("def", "Defense")}{rk("net", "Overall")}</div>'
                     + (f'<p class="read" style="font-size:13px">Last three: {last}</p>' if last else "") + '</section>')
    n = B.get("n_teams") or "every"
    return shell("cfb", "teams/", "Teams", "The college football teams on the board: BetSweep's schedule-adjusted offense, defense and overall ranks, points a game and their last three.",
                 f'<p class="sppre">Ranks are among {n} teams, adjusted for who each team played; 1st is the best. Points above or below an average team are beside each rank.</p><div class="spteams">{"".join(cards)}</div>')


# ============================================================ live (every sport): the ESPN scoreboard in the browser, set against the model
def live_page(sport, B):
    kind = KIND[sport]
    if kind == "nba":
        G = [{"id": g["id"], "a": g["away"], "h": g["home"], "ko": g.get("tip"), "t": g.get("tipct")} for g in B["games"]]
        P = {p["id"]: [p["name"], p["team"], round(p["proj"].get("pts") or 0, 1), round(p["proj"].get("reb") or 0, 1), round(p["proj"].get("ast") or 0, 1), round(p["proj"].get("fg3") or 0, 1)] for p in B["players"]}
        what = "points, rebounds, assists and threes against each player's projection"
    elif kind == "soccer":
        G = [{"id": m.get("espn") or m["id"], "a": m["away"], "h": m["home"], "ko": m.get("ko"), "t": m.get("koct"), "xg": m.get("xg")} for m in B.get("matches") or []]
        P = {}
        for p in B["players"]:
            if (p.get("p_goal") or 0) >= 0.2: P[s_name(p).lower()] = [s_name(p), p["team"], round(p["p_goal"], 3)]
        what = "the score against the model's expected goals, and whether its likeliest scorers have scored"
    else:
        G = [{"id": g["id"], "a": g["away"], "h": g["home"], "ko": g.get("ko"), "t": g.get("koct"), "sp": (g.get("line") or {}).get("spread"), "tot": (g.get("line") or {}).get("total")} for g in B["games"]]
        P = {}
        what = "the score against the spread and the total"
    data = json.dumps({"k": kind, "lg": ESPN[sport], "g": G, "p": P}, separators=(",", ":"))
    G.sort(key=lambda g: str(g.get("ko") or ""))
    shell_rows = "".join(f'<section class="spgame" data-id="{E(g["id"])}"><header><div class="sd"><b>{E(g["a"])}</b><small>Away</small></div><div class="mid"><b>–</b>{E(g.get("t") or "")}</div>'
                         f'<div class="sd h"><b>{E(g["h"])}</b><small>Home</small></div></header></section>' for g in G)
    body = (f'<p class="sppre">Live from ESPN\'s scoreboard, set against the model: {what}. It refreshes every 30 seconds while a game is on.</p>'
            f'<div class="splive" id="splive" data-sp="{E(sport)}">{shell_rows}</div><script>window.__SPL = {data};</script>')
    return shell(sport, "live/", "Live", f"{NAME[sport]} live: scores from ESPN against BetSweep's model, refreshed every 30 seconds.", body, js=LIVE_JS)


FILTER_JS = r"""(function(){
  var l = document.getElementById('spl'); if(!l) return; var g = '', s = '', none = document.getElementById('spnone');
  try { var q = new URLSearchParams(location.search); g = q.get('g') || ''; s = q.get('s') || ''; } catch(e){}
  function row(id, a){ var r = document.getElementById(id); if(!r) return null; if(!r.querySelector('[' + a + '="' + (a === 'data-g' ? g : s) + '"]')){ if(a === 'data-g') g = ''; else s = ''; } return r; }
  var rg = row('spg', 'data-g'), rs = row('sps', 'data-s');
  function on(r, a, v){ if(r) [].forEach.call(r.children, function(b){ b.classList.toggle('on', (b.getAttribute(a) || '') === v); }); }
  var more = document.getElementById('spmore'), open = false, CAP = 24;
  function apply(){ var n = 0; [].forEach.call(l.querySelectorAll('.play'), function(c){ var ok = (!g || c.getAttribute('data-g') === g) && (!s || c.getAttribute('data-s') === s); if(ok) n++; c.hidden = !ok || (!open && n > CAP); });
    if(more){ more.hidden = open || n <= CAP; more.textContent = 'Show all ' + n; }
    [].forEach.call(l.querySelectorAll('.sph2'), function(h){ var p = h.nextElementSibling; h.hidden = p && p.classList.contains('plays') && !p.querySelector('.play:not([hidden])'); if(p && p.classList.contains('plays')) p.hidden = h.hidden; });
    if(none) none.hidden = n > 0; on(rg, 'data-g', g); on(rs, 'data-s', s); }
  if(more) more.addEventListener('click', function(){ open = true; apply(); });
  if(rg) rg.addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; g = b.getAttribute('data-g') || ''; open = false; apply(); });
  if(rs) rs.addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; s = b.getAttribute('data-s') || ''; open = false; apply(); });
  apply();
})();"""

PLAYERS_JS = r"""(function(){
  var K = '__KIND__', tb = document.getElementById('sptbl'), q = document.getElementById('spq'), none = document.getElementById('spnone'); if(!tb) return;
  var rows = [].slice.call(tb.querySelectorAll('tr.pr')), B = null, by = {};
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function pc(x){ return x == null ? '–' : Math.round(x * 100) + '%'; }
  q.addEventListener('input', function(){ var v = q.value.trim().toLowerCase(), n = 0; rows.forEach(function(r){ var ok = !v || r.getAttribute('data-n').indexOf(v) >= 0; r.hidden = !ok; if(ok) n++; var d = r.nextElementSibling; if(d && d.classList.contains('pd')) d.hidden = !ok; }); none.hidden = n > 0; });
  function load(){ return B ? Promise.resolve(B) : fetch('../board.json', {cache: 'no-store'}).then(function(r){ return r.json(); }).then(function(b){ B = b; (b.players || []).forEach(function(p){ by[p.id] = p; }); return b; }); }
  function det(p){
    var h = '<div class="spdet">';
    if(K === 'nba'){
      h += '<div><h4>Last five</h4><table><tr><th>Game</th><th>Min</th><th>Pts</th><th>Reb</th><th>Ast</th><th>3s</th></tr>' + (p.recent || []).map(function(r){ return '<tr><td>' + E(r[0]) + ' ' + E(r[1]) + '</td><td>' + r[2] + '</td><td>' + r[3] + '</td><td>' + r[4] + '</td><td>' + r[5] + '</td><td>' + r[6] + '</td></tr>'; }).join('') + '</table></div>';
      h += '<div><h4>Season · last ten · tonight</h4><table><tr><th></th><th>Pts</th><th>Reb</th><th>Ast</th><th>3s</th></tr>' + [['Season', p.avg], ['Last 10', p.l10], ['Tonight', p.proj]].map(function(x){ var v = x[1] || {}; return '<tr><td>' + x[0] + '</td><td>' + (v.pts == null ? '–' : v.pts.toFixed(1)) + '</td><td>' + (v.reb == null ? '–' : v.reb.toFixed(1)) + '</td><td>' + (v.ast == null ? '–' : v.ast.toFixed(1)) + '</td><td>' + (v.fg3 == null ? '–' : v.fg3.toFixed(1)) + '</td></tr>'; }).join('') + '</table></div>';
      var L = p.ladder || {}, nm = {pts: 'pts', reb: 'reb', ast: 'ast', fg3: '3s'};
      h += '<div><h4>Chance of each line tonight</h4>' + ['pts', 'reb', 'ast', 'fg3'].map(function(s){ return '<div class="lad" style="margin-bottom:6px">' + (L[s] || []).map(function(x){ return '<span><b>' + x[0] + '+</b> ' + nm[s] + ' ' + pc(x[1]) + '</span>'; }).join('') + '</div>'; }).join('') + '</div>';
      if(p.warn && p.warn.length) h += '<div><h4>Flags</h4>' + p.warn.map(function(w){ return '<p style="margin:0 0 4px;font-size:12.5px">' + E(w) + '</p>'; }).join('') + '</div>';
    } else {
      h += '<div><h4>Last five</h4><table><tr><th>Game</th><th>Min</th><th>G</th><th>A</th><th>Sh</th><th>SoT</th></tr>' + (p.recent || []).map(function(r){ return '<tr><td>' + E(r[0]) + ' ' + E(r[1]) + (r[7] ? '' : ' <small>(sub)</small>') + '</td><td>' + r[2] + '</td><td>' + r[3] + '</td><td>' + r[4] + '</td><td>' + r[5] + '</td><td>' + r[6] + '</td></tr>'; }).join('') + '</table></div>';
      var t = p.tot || {}, r = p.per90 || {};
      h += '<div><h4>Season</h4><table><tr><th></th><th>Total</th><th>Per 90</th></tr><tr><td>Goals</td><td>' + (t.goals || 0) + '</td><td>' + (r.goals || 0).toFixed(2) + '</td></tr><tr><td>xG</td><td>' + (t.xg || 0) + '</td><td>' + (r.xg || 0).toFixed(2) + '</td></tr><tr><td>Assists</td><td>' + (t.assists || 0) + '</td><td>' + (r.assists || 0).toFixed(2) + '</td></tr><tr><td>Shots</td><td>' + (t.shots || 0) + '</td><td>' + (r.shots || 0).toFixed(2) + '</td></tr><tr><td>On target</td><td>' + (t.sot || 0) + '</td><td>' + (r.sot || 0).toFixed(2) + '</td></tr></table><p style="font-size:12px;margin:6px 0 0">' + (p.starts || 0) + ' starts in ' + (p.apps || 0) + ' games; ' + (p.starts5 || 0) + ' of the last 5.</p></div>';
      var L = p.ladder || {};
      h += '<div><h4>This match</h4><div class="lad" style="margin-bottom:6px"><span><b>Goal</b> ' + pc(p.p_goal) + '</span><span><b>2+ goals</b> ' + pc(p.p_goal2) + '</span><span><b>Assist</b> ' + pc(p.p_assist) + '</span></div>'
        + ['shots', 'sot'].map(function(s){ return '<div class="lad" style="margin-bottom:6px">' + (L[s] || []).map(function(x){ return '<span><b>' + x[0] + '+</b> ' + (s === 'sot' ? 'on target' : 'shots') + ' ' + pc(x[1]) + '</span>'; }).join('') + '</div>'; }).join('')
        + (p.status ? '<p style="font-size:12.5px;margin:4px 0 0"><b>' + E(p.status.tag || p.status) + '</b> ' + E(p.status.why || '') + '</p>' : '') + '</div>';
    }
    return h + '</div>'; }
  tb.addEventListener('click', function(e){ var r = e.target.closest('tr.pr'); if(!r) return; var n = r.nextElementSibling;
    if(n && n.classList.contains('pd')){ n.remove(); r.setAttribute('aria-expanded', 'false'); return; }
    var d = document.createElement('tr'); d.className = 'pd'; d.innerHTML = '<td colspan="6">Loading…</td>'; r.after(d); r.setAttribute('aria-expanded', 'true');
    load().then(function(){ var p = by[r.getAttribute('data-id')]; d.firstChild.innerHTML = p ? det(p) : 'Not on this board.'; }, function(){ d.firstChild.textContent = 'Could not load his numbers. Try again.'; }); });
  rows.forEach(function(r){ r.tabIndex = 0; r.setAttribute('role', 'button'); r.setAttribute('aria-expanded', 'false'); r.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); r.click(); } }); });
})();"""

LIVE_JS = r"""(function(){
  var D = window.__SPL, host = document.getElementById('splive'); if(!D || !host) return;
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var base = 'https://site.api.espn.com/apis/site/v2/sports/' + D.lg + '/', box = {}, timer = null;
  function ds(){ var s = {}; D.g.forEach(function(g){ if(g.ko){ var d = new Date(g.ko); if(!isNaN(d)) s[d.toISOString().slice(0, 10).replace(/-/g, '')] = 1; } }); return Object.keys(s); }
  function ev(e){ var c = (e.competitions || [])[0] || {}, t = {}; (c.competitors || []).forEach(function(x){ t[x.homeAway] = x; }); return {c: c, h: t.home || {}, a: t.away || {}, st: (e.status || {}).type || {}}; }
  function nbaBox(id, sec){ fetch(base + 'summary?event=' + id).then(function(r){ return r.json(); }).then(function(j){
      var rows = []; ((j.boxscore || {}).players || []).forEach(function(tm){ var st = (tm.statistics || [])[0] || {}, L = st.labels || st.names || [];
        var ix = function(n){ return L.indexOf(n); };
        (st.athletes || []).forEach(function(a){ var p = D.p[(a.athlete || {}).id]; if(!p || !a.stats || !a.stats.length) return; var s = a.stats;
          var th = String(s[ix('3PT')] || '0-0').split('-')[0];
          rows.push([p, +s[ix('PTS')] || 0, +s[ix('REB')] || 0, +s[ix('AST')] || 0, +th || 0, s[ix('MIN')] || '0']); }); });
      rows.sort(function(x, y){ return y[0][2] - x[0][2]; });
      var h = '<div class="bx"><h3>Against the projection · pts / reb / ast / 3s</h3><ul>' + rows.slice(0, 10).map(function(r){ var p = r[0];
        return '<li class="' + (r[1] >= p[2] ? 'hit' : '') + '"><b>' + E(p[0]) + '</b><small>' + E(p[1]) + ' · ' + E(r[5]) + ' min</small><span>' + r[1] + '/' + r[2] + '/' + r[3] + '/' + r[4] + '<em>proj ' + p[2] + '/' + p[3] + '/' + p[4] + '/' + p[5] + '</em></span></li>'; }).join('') + '</ul></div>';
      box[id] = h; var b = sec.querySelector('.bx'); if(b) b.outerHTML = h; else sec.insertAdjacentHTML('beforeend', h); }).catch(function(){}); }
  function soccerBox(g, x, sec){ var gl = []; ((x.c || {}).details || []).forEach(function(d){ if(d.scoringPlay || /goal/i.test(((d.type || {}).text) || '')) (d.athletesInvolved || []).slice(0, 1).forEach(function(a){ gl.push([(a.displayName || ''), (d.clock || {}).displayValue || '']); }); });
    var mine = Object.keys(D.p).map(function(k){ return D.p[k]; }).filter(function(p){ return p[1] === g.h || p[1] === g.a; }).sort(function(a, b){ return b[2] - a[2]; }).slice(0, 6);
    var scored = function(n){ n = n.toLowerCase(); return gl.some(function(x){ var y = x[0].toLowerCase(); return y === n || y.split(' ').pop() === n.split(' ').pop(); }); };
    var h = '<div class="bx">' + (gl.length ? '<h3>Goals</h3><ul>' + gl.map(function(x){ return '<li><b>' + E(x[0]) + '</b><span>' + E(x[1]) + '</span></li>'; }).join('') + '</ul>' : '')
      + '<h3' + (gl.length ? ' style="margin-top:10px"' : '') + '>The model\'s likeliest scorers</h3><ul>' + mine.map(function(p){ var s = scored(p[0]); return '<li class="' + (s ? 'hit' : '') + '"><b>' + E(p[0]) + '</b><small>' + E(p[1]) + '</small><span>' + (s ? 'Scored' : Math.round(p[2] * 100) + '%') + '</span></li>'; }).join('') + '</ul>'
      + (g.xg ? '<p class="none" style="font-size:12.5px;margin-top:8px">Model xG: ' + E(g.h) + ' ' + g.xg.home.toFixed(1) + ', ' + E(g.a) + ' ' + g.xg.away.toFixed(1) + '</p>' : '') + '</div>';
    var b = sec.querySelector('.bx'); if(b) b.outerHTML = h; else sec.insertAdjacentHTML('beforeend', h); }
  function cfbBox(g, x, sec){ var hs = +x.h.score || 0, as = +x.a.score || 0, h = '<div class="bx"><ul>';
    if(g.sp != null){ var m = hs + g.sp - as; h += '<li class="' + (m > 0 ? 'hit' : '') + '"><b>' + E(g.h) + ' ' + (g.sp > 0 ? '+' : '') + g.sp + '</b><small>the spread</small><span>' + (m > 0 ? 'covering' : m < 0 ? 'not covering' : 'push') + '</span></li>'; }
    if(g.tot != null){ var t = hs + as; h += '<li class="' + (t > g.tot ? 'hit' : '') + '"><b>Total ' + g.tot + '</b><small>' + t + ' so far</small><span>' + (t > g.tot ? 'over' : 'under ' + (g.tot - t).toFixed(1) + ' to go') + '</span></li>'; }
    h += '</ul></div>'; var b = sec.querySelector('.bx'); if(b) b.outerHTML = h; else sec.insertAdjacentHTML('beforeend', h); }
  function draw(evs){ var by = {}; evs.forEach(function(e){ by[e.id] = e; }); var live = false;
    D.g.forEach(function(g){ var sec = host.querySelector('[data-id="' + g.id + '"]'), e = by[g.id]; if(!sec || !e) return; var x = ev(e), st = x.st.state;
      var mid = sec.querySelector('.mid'); if(st === 'pre') mid.innerHTML = '<b>–</b>' + E(g.t || x.st.shortDetail || '');
      else { mid.innerHTML = '<b>' + E(x.a.score) + '–' + E(x.h.score) + '</b><span class="st' + (st === 'in' ? ' in' : '') + '">' + E(x.st.shortDetail || '') + '</span>'; }
      if(st === 'in') live = true;
      if(st !== 'pre'){ if(D.k === 'nba'){ if(st === 'in' || !box[g.id]) nbaBox(g.id, sec); } else if(D.k === 'soccer') soccerBox(g, x, sec); else cfbBox(g, x, sec); } });
    clearTimeout(timer); timer = setTimeout(tick, live ? 30000 : 300000); }
  function tick(){ var d = ds(); Promise.all(d.map(function(x){ return fetch(base + 'scoreboard?dates=' + x).then(function(r){ return r.json(); }).then(function(j){ return j.events || []; }, function(){ return []; }); }))
      .then(function(a){ draw([].concat.apply([], a)); }); }
  tick();
})();"""


# ============================================================ batch 2 (owner 12/1): mismatches, first scorer, either-or, usage, who benefits, receipts, how
import math
GRPN = {"G": "guards", "F": "forwards", "C": "centers"}


def rung_near(p, s, target=0.55):
    """the rung of a player's ladder whose chance is nearest a coin-and-a-bit (the line a book would hang)"""
    lad = (p.get("ladder") or {}).get(s) or []
    return min(lad, key=lambda x: abs(x[1] - target)) if lad else None


def nba_mismatch(B):
    N, col, G = nba_ctx(B); T = B.get("teams") or {}
    soft, tough = [], []
    for p in B["players"]:
        if p.get("status") in ("Out", "Doubtful") or (p.get("min") or 0) < 20: continue
        od = (T.get(p["team"]) or {}).get("opp_def") or {}
        for s, word, lab in NSTAT:
            r = ((od.get(p.get("grp")) or {}).get(s) or [None])[0]
            ln = rung_near(p, s)
            if not r or not ln or (p["proj"].get(s) or 0) < FLOOR[s] * 0.6: continue
            x = (r, p, s, word, ln)
            if r <= 4: soft.append(x)
            elif r >= 27: tough.append(x)
    def cards(xs, good):
        out = []
        for r, p, s, word, ln in xs:
            bars, _ = h5([q[NIDX[s]] for q in p.get("recent") or []], ln[0], [f"{q[0]} {q[1]}" for q in p.get("recent") or []], f"{ln[0]}+")
            why = (f'<p class="why"><b>{E(p.get("opp"))} ranks #{r} of 30</b> in {word} allowed to {GRPN.get(p.get("grp"), "his position")} '
                   f'({"the most" if good else "the fewest"} is #{"1" if good else "30"}). Projection {p["proj"][s]:.1f}; season {p["avg"][s]:.1f}.</p>')
            out.append(card(E(p["name"]), nba_sub(p, G, col), f'{ln[0]}+ {word}', ln[1], bars, f"#{r} vs {p.get('grp')}", extra=why, attrs=f' data-g="{E(p.get("game"))}" data-s="{s}"'))
        return "".join(out)
    soft.sort(key=lambda x: (x[0], -x[4][1])); tough.sort(key=lambda x: (-x[0], x[4][1]))
    gchips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    body = ('<p class="sppre">The NFL\'s Mismatch Board, for the NBA: players facing a defense that allows the most (or the fewest) to their position in a stat, ranked 1 to 30 this season. '
            '<b>Read it with care:</b> in the NBA the model\'s tests found minutes and who is out matter far more than the matchup, so the chance on each card already counts the matchup at its real, small size.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All games</button>{gchips}</div><div id="spl">'
            f'<h2 class="sph2">Soft spots <small>defense ranks 1–4 against his position</small></h2><div class="plays">{cards(soft[:24], True)}</div>'
            f'<h2 class="sph2">Tough spots <small>ranks 27–30: the fades</small></h2><div class="plays">{cards(tough[:18], False)}</div></div><p class="none" id="spnone" hidden>Nothing for that game.</p>')
    return shell("nba", "mismatches/", "Mismatch Board", f"NBA matchups for {B.get('day_label') or 'tonight'}: who faces a defense that is soft or tough against his position, with the model's chance at the line.", body, js=FILTER_JS)


def rcol(r, n):
    """the boards' rank colour (build_nba.rank_color): #1 green, the last red"""
    import build_nba as N
    return N.rank_color(1 + (r - 1) * 29 / max(1, n - 1))


def s_mismatch(sport, B):
    T, col, M = s_ctx(B); n = B.get("n_clubs") or len(T) or 20
    sides = []
    for m in s_matches(B):
        for ab, opp, home in ((m["home"], m["away"], True), (m["away"], m["home"], False)):
            t, o = T.get(ab) or {}, T.get(opp) or {}
            a, d = (t.get("att") or [None])[0], (o.get("def") or [None])[0]
            if a and d: d = n + 1 - d; sides.append((a + d, m, ab, opp, a, d, home))     # d: the boards' reading, #1 allows the most
    sides.sort(key=lambda x: x[0])
    by = {}
    for p in B["players"]: by.setdefault((p["match"], p["team"]), []).append(p)
    def blk(x):
        gap, m, ab, opp, a, d, home = x; xg = (m.get("xg") or {}).get("home" if home else "away")
        ps = sorted(by.get((m["id"], ab), []), key=lambda p: -(p.get("p_goal") or 0))[:3]
        rows = "".join(f'<li><b>{E(s_name(p))}</b><small>{E(p.get("role") or p.get("pos") or "")}</small><span>{pct(p.get("p_goal"))}<small> goal · {f1(p.get("shots"))} shots</small></span></li>' for p in ps)
        return (f'<section class="spgame" data-g="{E(m["id"])}"><header style="grid-template-columns:1fr auto"><div class="sd"><b>{badge(ab, col(ab))} {E(ab)} <small style="display:inline">{"vs" if home else "at"}</small> {E(opp)} {badge(opp, col(opp))}</b>'
                f'<span class="spmu"><i style="background:{rcol(a, n)}">{E(ab)} attack #{a}</i><b>vs</b><i style="background:{rcol(d, n)}">{E(opp)} defence #{d}</i></span>'
                f'<small>{E(m.get("koct") or "")} · {"home" if home else "away"} · ranks of {n}</small></div><div class="mid"><b>{"" if xg is None else f"{xg:.2f}"}</b>xG</div></header>'
                f'<div class="bx" style="padding:6px 14px 10px"><h3 style="margin:4px 0">Who takes the shots</h3><ul>{rows}</ul></div></section>')
    good = [x for x in sides if x[0] <= n * 0.8][:10]; bad = [x for x in sides if x[0] >= n * 1.4][::-1][:8]
    body = ('<p class="sppre">Attack against defence, read like the NFL\'s offense-against-defense pills and the boards: <b>#1 attack scores the most, #1 defence allows the most</b>, so two small numbers are the mismatch. With the model\'s expected goals for that side and the players most likely to profit. Exact-role matchups (how this defence did against wingers, strikers or holding midfielders) come next.</p>'
            f'<div id="spl"><h2 class="sph2">The mismatches <small>a strong attack into a leaky defence</small></h2>{"".join(blk(x) for x in good) or "<p class=none>No big gaps this round.</p>"}'
            f'<h2 class="sph2">Uphill <small>a weak attack into a strong defence</small></h2>{"".join(blk(x) for x in bad) or "<p class=none>None this round.</p>"}</div>')
    return shell(sport, "mismatches/", "Mismatch Board", f"{NAME[sport]} attack against defence for every match on the board: where the goals should come, and who takes the shots.", body)


def s_first(sport, B):
    T, col, M = s_ctx(B)
    by = {}
    for p in B["players"]: by.setdefault(p["match"], []).append(p)
    rows = []
    for m in s_matches(B):
        if m.get("state") != "pre": continue
        xg = m.get("xg") or {}; L = (xg.get("home") or 0) + (xg.get("away") or 0)
        if L <= 0: continue
        for p in by.get(m["id"], []):
            q = p.get("p_goal") or 0
            if q <= 0 or q >= 0.99: continue
            lam = -math.log(1 - q); rows.append((lam / L * (1 - math.exp(-L)), p, m, math.exp(-L)))
    rows.sort(key=lambda x: -x[0])
    cards = "".join(card(E(s_name(p)), s_sub(p, T, col, M), "First goalscorer", f, extra=f'<p class="why">{pct(p.get("p_goal"))} to score at any time; the match has a {pct(none)} chance of no goal at all.</p>',
                         attrs=f' data-g="{E(m["id"])}"') for f, p, m, none in rows[:60])
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B) if m.get("state") == "pre")
    body = ('<p class="sppre">The chance a player scores the <b>first</b> goal of the match: his share of the goals the model expects from everyone on the pitch, times the chance there is a goal at all. '
            'A starter who is subbed off early or a late line-up change moves it a lot: check line-ups first.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div><div class="plays" id="spl">{cards}</div>'
            '<button type="button" class="spmore" id="spmore" hidden>Show all</button><p class="none" id="spnone" hidden>Nothing for that match.</p>')
    return shell(sport, "first/", "First goalscorer", f"Who scores first in each {NAME[sport]} match on the board, by the model.", body, js=FILTER_JS)


def s_pairs(sport, B):
    T, col, M = s_ctx(B)
    by = {}
    for p in B["players"]: by.setdefault((p["match"], p["team"]), []).append(p)
    cards = []
    for m in s_matches(B):
        if m.get("state") != "pre": continue
        for ab in (m["home"], m["away"]):
            ps = sorted(by.get((m["id"], ab), []), key=lambda p: -(p.get("p_goal") or 0))[:2]
            if len(ps) < 2: continue
            a, b = ps; pr = 1 - (1 - a["p_goal"]) * (1 - b["p_goal"])
            cards.append(card(f'{E(s_name(a))} <small style="font-weight:500">or</small> {E(s_name(b))}', f'{badge(ab, col(ab))} {E(ab)} {"vs" if ab == m["home"] else "@"} {E(m["away"] if ab == m["home"] else m["home"])} · {E(m.get("koct") or "")}',
                              "Either to score", pr, extra=f'<p class="why">{E(s_name(a))} {pct(a["p_goal"])}, {E(s_name(b))} {pct(b["p_goal"])} on their own. {E(ab)} expected goals: {(m.get("xg") or {}).get("home" if ab == m["home"] else "away", 0):.2f}.</p>',
                              attrs=f' data-g="{E(m["id"])}"'))
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B) if m.get("state") == "pre")
    body = ('<p class="sppre">Two names, one leg: the two likeliest scorers on each side, and the chance at least one of them scores. Counted as if their chances were separate; '
            'on a day the team scores, both are likelier, so the true number is a little lower.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div><div class="plays" id="spl">{"".join(cards)}</div><p class="none" id="spnone" hidden>Nothing for that match.</p>')
    return shell(sport, "pairs/", "Either-or scorers", f"For each {NAME[sport]} side on the board, the two likeliest scorers and the chance one of them scores.", body, js=FILTER_JS)


def nba_first(B):
    N, col, G = nba_ctx(B)
    by = {}
    for p in B["players"]:
        if p.get("status") not in ("Out", "Doubtful"): by.setdefault(p["team"], []).append(p)
    rows = []
    for g in B["games"]:
        for ab in (g["away"], g["home"]):
            st = sorted(by.get(ab, []), key=lambda p: -(p.get("min") or 0))[:5]
            tot = sum(p["proj"].get("pts") or 0 for p in st) or 1
            for p in st: rows.append((0.5 * (p["proj"].get("pts") or 0) / tot, p, g))
    rows.sort(key=lambda x: -x[0])
    cards = "".join(card(E(p["name"]), nba_sub(p, G, col), "First basket", f, extra=f'<p class="why">{p["proj"]["pts"]:.1f} projected points, the {"top" if f == max(x[0] for x in rows if x[2] is g) else "a"} share among his team\'s likely starters.</p>',
                         attrs=f' data-g="{E(g["id"])}"') for f, p, g in rows[:40])
    gchips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    body = ('<p class="sppre"><b>A rough number, said plainly:</b> the tip-off winner is a coin flip to the model, and each team\'s first basket is split among its five likeliest starters by their share of the points they are projected to score. '
            'It does not know who takes the opening shot. Use it to rank names, not as a price.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All games</button>{gchips}</div><div class="plays" id="spl">{cards}</div>'
            '<button type="button" class="spmore" id="spmore" hidden>Show all</button><p class="none" id="spnone" hidden>Nothing for that game.</p>')
    return shell("nba", "first/", "First basket", f"Who scores the first basket in each NBA game on {B.get('day_label') or 'tonight'}: a rough ranking from the likely starters' projected points.", body, js=FILTER_JS)


def nba_usage(B):
    N, col, G = nba_ctx(B); xs = []
    for p in B["players"]:
        rec = p.get("recent") or []
        if len(rec) < 3 or not p.get("base_min"): continue
        r5 = sum(r[2] for r in rec) / len(rec); xs.append((r5 - p["base_min"], r5, p))
    up = sorted([x for x in xs if x[0] >= 3], key=lambda x: -x[0])[:24]; dn = sorted([x for x in xs if x[0] <= -3], key=lambda x: x[0])[:18]
    def rows(L):
        return "".join(f'<tr><td><b>{E(p["name"])}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("pos") or "")}</small></td><td>{p["base_min"]:.1f}</td><td>{r5:.1f}</td><td><b>{d:+.1f}</b></td><td>{p.get("min", 0):.1f}</td></tr>' for d, r5, p in L)
    head = '<thead><tr><th>Player</th><th>Season min</th><th>Last 5</th><th>Change</th><th>Tonight</th></tr></thead>'
    body = ('<p class="sppre">Minutes are the NBA model\'s biggest input: the test results rewarded them over everything else. Here is whose role is growing or shrinking: '
            'his last five games against his season, and the minutes the model gives him tonight with who is out.</p>'
            f'<h2 class="sph2">Rising <small>3+ more minutes lately</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(up)}</tbody></table></div>'
            f'<h2 class="sph2">Falling <small>3+ fewer</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(dn)}</tbody></table></div>')
    return shell("nba", "usage/", "Usage trends", "NBA minutes trends: whose role is growing or shrinking over the last five games, against his season and tonight's projection.", body)


def nba_benefits(B):
    N, col, G = nba_ctx(B); T = B.get("teams") or {}; secs = []
    for g in B["games"]:
        for ab in (g["away"], g["home"]):
            t = T.get(ab) or {}; outs = [o for o in t.get("out") or [] if o.get("tag") in ("Out", "Doubtful")]
            if not outs: continue
            gain = sorted([p for p in B["players"] if p["team"] == ab and (p.get("min") or 0) - (p.get("base_min") or 0) >= 1.5], key=lambda p: -((p.get("min") or 0) - (p.get("base_min") or 0)))
            if not gain: continue
            rows = "".join(f'<li><b>{E(p["name"])}</b><small>{E(p.get("pos") or "")} · {p["base_min"]:.0f} → {p["min"]:.0f} min</small><span>+{p["min"] - p["base_min"]:.1f}<small> min · {p["proj"]["pts"]:.1f} pts</small></span></li>' for p in gain[:6])
            secs.append(f'<section class="spgame"><header style="grid-template-columns:1fr auto"><div class="sd">{badge(ab, col(ab))}<b>{E(t.get("name") or ab)}</b><small>without {", ".join(E(o["name"]) for o in outs)}</small></div>'
                        f'<div class="mid"><b>{len(gain)}</b>gain</div></header><div class="bx" style="padding:6px 14px 10px"><ul>{rows}</ul></div></section>')
    body = ('<p class="sppre">When a player sits, his minutes go to the ones who are left: each team has 240 to hand out. These are the players the model gives more minutes tonight than in his usual games, '
            'because of who is out. Their lines often still price the old role.</p>' + ("\n".join(secs) or '<p class="none">No team on tonight\'s slate is missing a rotation player.</p>'))
    return shell("nba", "benefits/", "Who benefits", "NBA players who gain minutes tonight because a teammate is out, from the model's 240-minute budget.", body)


def s_usage(sport, B):
    T, col, M = s_ctx(B); xs = []
    for p in B["players"]:
        rec = p.get("recent") or []
        if len(rec) < 3 or not p.get("apps"): continue
        rs = sum(1 for r in rec if len(r) > 7 and r[7]) / len(rec); ss = (p.get("starts") or 0) / max(1, p.get("apps") or 1)
        xs.append((rs - ss, rs, ss, p))
    up = sorted([x for x in xs if x[0] >= 0.3], key=lambda x: (-x[0], -(x[3].get("p_goal") or 0)))[:24]; dn = sorted([x for x in xs if x[0] <= -0.3], key=lambda x: x[0])[:18]
    def rows(L):
        return "".join(f'<tr><td><b>{E(s_name(p))}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("role") or p.get("pos") or "")}</small></td><td>{p.get("starts", 0)}/{p.get("apps", 0)}</td>'
                       f'<td>{round(rs * len(p.get("recent") or []))}/{len(p.get("recent") or [])}</td><td>{sum(r[2] for r in p.get("recent") or []) // max(1, len(p.get("recent") or []))}</td><td>{pct(p.get("p_goal"))}</td></tr>' for d, rs, ss, p in L)
    head = '<thead><tr><th>Player</th><th>Starts</th><th>Last 5</th><th>Min/gm</th><th>Goal</th></tr></thead>'
    body = ('<p class="sppre">Starting is everything for a player bet: a starter plays 70–90 minutes, a substitute 15–25. Whose place in the XI is growing or slipping: starts in his last five against his season.</p>'
            f'<h2 class="sph2">Into the XI <small>starting more lately</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(up)}</tbody></table></div>'
            f'<h2 class="sph2">Out of the XI <small>starting less</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(dn)}</tbody></table></div>')
    return shell(sport, "usage/", "Usage trends", f"{NAME[sport]} roles on the move: who is starting more or less over the last five, against his season.", body)


def receipts(sport, B):
    kind = KIND[sport]; Rp = os.path.join(OUT, f"{sport}_record.json")
    R = json.load(open(Rp)) if os.path.exists(Rp) else None
    if kind == "nba":
        import build_nba as N; blk = N.record_block(R) if R else ""
        css = re.search(r"/\* the grading record.*?(?=\n\S|\Z)", N.NB_CSS, re.S)
        css = N.NB_CSS
        rows = "".join(f'<tr><td>{E(fmt_ct(str(n.get("day")) + "T18:00:00+00:00", "%a %-m/%-d") or n.get("day") or "")}</td><td>{n.get("games", 0)}</td><td>{n.get("players", 0)}</td>'
                       + "".join(f'<td>{(n["stats"][s]["base"] - n["stats"][s]["model"]) / max(1, n["stats"][s]["base"]) * 100:+.1f}%</td>' for s in ("pts", "reb", "ast", "fg3")) + '</tr>'
                       for n in ((R or {}).get("nights") or [])[::-1] if n.get("stats"))
        tbl = (f'<h2 class="sph2">Night by night <small>how much closer than his season average (+ is better)</small></h2><div class="spcard"><table class="sptbl"><thead><tr><th>Night</th><th>Games</th><th>Players</th><th>Pts</th><th>Reb</th><th>Ast</th><th>3s</th></tr></thead><tbody>{rows}</tbody></table></div>' if rows else "")
    else:
        import build_epl as K; blk = K.record_block(R) if R else ""
        css = K.EPL_CSS if hasattr(K, "EPL_CSS") else ""
        rows = "".join(f'<tr><td>{E(r.get("gw") or r.get("round") or r.get("day") or i + 1)}</td><td>{(r.get("res") or {}).get("n", 0)}</td><td>{(r.get("res") or {}).get("top", 0)}/{(r.get("res") or {}).get("n", 0)}</td>'
                       f'<td>{(r.get("o25") or {}).get("hit", 0)}/{(r.get("o25") or {}).get("n", 0)}</td><td>{((r.get("pl") or {}).get("goal") or {}).get("hit", 0)} / {((r.get("pl") or {}).get("goal") or {}).get("exp", 0):.1f}</td></tr>'
                       for i, r in list(enumerate((R or {}).get("rounds") or []))[::-1])
        tbl = (f'<h2 class="sph2">Round by round</h2><div class="spcard"><table class="sptbl"><thead><tr><th>Round</th><th>Matches</th><th>Result right</th><th>Over 2.5 hit</th><th>Goals: scored / expected</th></tr></thead><tbody>{rows}</tbody></table></div>' if rows else "")
    body = (blk + tbl) if R else '<p class="sppre">The grading record is not in reach for this build. Every game is locked before it starts and graded against the box score; the record shows here once it is.</p>'
    return shell(sport, "receipts/", "Receipts", f"How the {NAME[sport]} model has graded since it went up: every game locked before kickoff and checked against the result.", body, css=css)


HOW = {
    "nba": ("How the NBA model works",
            [("Minutes first", "Each player's minutes come from his season and his last five games, then are fitted to the 240 minutes his team has to hand out among the players who are active. When a starter is out, his minutes go to the ones who are left. In the tests this was the biggest single gain."),
             ("Per-minute rates", "Points, rebounds, assists and threes per minute, from earlier games only, times tonight's minutes."),
             ("The matchup, at its real size", "What tonight's opponent allows to guards, forwards and centers, against the league. It moves the numbers a little: in the tests it was worth far less than minutes."),
             ("Chance of every line", "Each projection becomes a chance of reaching 15, 20, 25 points and so on, fitted on past misses."),
             ("Proof", "Every game is locked at tip and graded against the box score: the Receipts page. On 2026-27 games through mid-November it was about 7% closer than a player's season average on points, rebounds and assists.")]),
    "soccer": ("How the soccer model works",
               [("Attack and defence", "Each club's attack and defence, solved together so a hard schedule is not mistaken for a bad team, on a blend of expected goals and goals. Home and away count."),
                ("Every scoreline", "Each side's expected goals give the chance of every score, and from those: home, draw, away, totals and both teams to score."),
                ("Players", "Minutes when he starts, times his goals, assists and shots per 90 (pulled toward a prior when he has few minutes), times what this opponent allows. In the Premier League a player new to the league is cut 15%: the backtest showed he was rated too high."),
                ("Line-ups", "Confirmed line-ups land about an hour before kickoff and change player numbers more than anything else."),
                ("Proof", "Every match is locked before kickoff and graded: the Receipts page. Match lines are set against the posted price where ESPN carries one.")]),
    "cfb": ("How the college football page works",
            [("The book leads", "In a test on 751 games this season the sportsbook's spread missed by 11.9 points on average and BetSweep's rating by 13.3; taking the rating's side went 352–389. So the book's spread and total are the starting point, as with the NFL's game scripts."),
             ("The rating beside it", "A schedule-adjusted offense and defense rating, with lower-division teams pooled. A gap between it and the book is a question to ask (a quarterback out, weather, opt-outs), not a bet by itself."),
             ("Game lines only", "Tennessee does not allow bets on individual college athletes, so there are no player pages.")]),
}


def how(sport, B):
    t, parts = HOW[KIND[sport]]
    body = "".join(f'<section class="spgame"><p class="read"><b>{E(h)}.</b> {E(x)}</p></section>' for h, x in parts)
    body += '<p class="spstamp">For entertainment; not betting advice. <a href="/how/">How the NFL model works</a></p>'
    return shell(sport, "how/", "How BetSweep picks", f"{t}: what goes into each number on the {NAME[sport]} pages, and how it is checked.", body)


# ============================================================ writing them
WRITERS = {
    "nba": {"previews/": nba_previews, "news/": nba_news, "best/": nba_best, "trends/": nba_trends, "players/": nba_players, "teams/": nba_teams,
            "mismatches/": nba_mismatch, "first/": nba_first, "usage/": nba_usage, "benefits/": nba_benefits},
    "soccer": {"previews/": s_previews, "news/": s_news, "best/": s_best, "trends/": s_trends, "players/": s_players, "teams/": s_teams,
               "mismatches/": s_mismatch, "first/": s_first, "pairs/": s_pairs, "usage/": s_usage},
    "cfb": {"previews/": c_previews, "teams/": c_teams},
}
TCSS = HOME_CSS = ""


def write_sport(sport):
    B = json.load(open(os.path.join(OUT, f"{sport}_board.json"), encoding="utf-8"))
    kind = KIND[sport]; d = os.path.join(OUT, "sp", sport); os.makedirs(d, exist_ok=True)
    made = []
    for slug, _f, title, _l, kinds in REG:
        if slug in OWN or kind not in kinds: continue
        fn = WRITERS[kind].get(slug)
        if slug == "live/": h = live_page(sport, B)
        elif slug == "receipts/": h = receipts(sport, B)
        elif slug == "how/": h = how(sport, B)
        elif fn is None: raise SystemExit(f"{sport}: the registry lists /{sport}/{slug} but nothing writes it")
        else: h = fn(B) if kind != "soccer" else fn(sport, B)
        open(os.path.join(d, slug.strip("/") + ".html"), "w", encoding="utf-8").write(h); made.append(slug)
    return made


def main():
    global TCSS, HOME_CSS
    import shutil
    TCSS = css_template()
    import home as HOME
    HOME_CSS = HOME.HOME_CSS
    if os.path.isdir(os.path.join(OUT, "sp")): shutil.rmtree(os.path.join(OUT, "sp"))
    ver = hashlib.sha1(open(__file__, "rb").read()).hexdigest()[:10]
    for sport in KIND:
        if not have().get(sport):
            continue
        try:
            made = write_sport(sport)
        except Exception as e:
            import traceback; traceback.print_exc()
            print(f"{sport}: its own pages were not written - {type(e).__name__}: {e}")
            if os.path.isdir(os.path.join(OUT, "sp", sport)): shutil.rmtree(os.path.join(OUT, "sp", sport))
            continue
        # the sport's signature carries this module's version, so a change to these pages counts as a change to the sport's folder (reprice.preview_changed)
        sp = os.path.join(OUT, f"{sport}_sig.json")
        try:
            S = json.load(open(sp)); S["sig"] = str(S.get("sig")).split("|pages:")[0] + f"|pages:{ver}:" + ",".join(made); json.dump(S, open(sp, "w"))
        except Exception as e: print(f"{sport}: signature not updated - {e}")
        print(f"{sport} pages: " + ", ".join(f"/{sport}/{s}" for s in made))


if __name__ == "__main__":
    main()
