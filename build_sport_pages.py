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
import sport_pitch as XI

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
    ("stocks/", "Players", "Stock Market", "Who is rising and falling", ("nba", "soccer")),
    ("mismatches/", "Picks", "Mismatch Board", "Soft and tough matchups", ("nba", "soccer")),
    ("first/", "Picks", {"nba": "First basket", "soccer": "First goalscorer"}, "Who scores first", ("nba", "soccer")),
    ("pairs/", "Picks", "Either-or scorers", "Two names, one leg", ("soccer",)),
    ("usage/", "Players", "Usage trends", "Rising and falling roles", ("nba", "soccer")),
    ("benefits/", "Players", "Who benefits", "When a starter is out", ("nba",)),
    ("receipts/", "Results", "Receipts", "Every game, graded", ("nba", "soccer")),
    ("how/", "Results", "How BetSweep picks", "The method and the proof", ALL),
    ("hunches/", "Picks", "Hunches", "Three signals agree", ("nba", "soccer")),
    ("season/", "Results", "Season", "The season, graded", ("nba", "soccer")),
    ("badbeats/", "Results", "Missed by one", "One short", ("nba", "soccer")),
    ("build/", "Slip tools", "Parlay Builder", "Build a slip, see its chance", ALL),
    ("shop/", "Slip tools", "Line shop", "FanDuel against DraftKings", ("soccer",)),
    ("boost/", "Slip tools", "Boost finder", "The best slip for a boost", ("soccer",)),
    ("teasers/", "Slip tools", "Teaser finder", "What teasing a college line wins", ("cfb",)),
    ("fantasy/", "Fantasy", "Fantasy", "Who to start this round", ("nba", "soccer")),
    ("beat/", "Play", "Beat the model", "Your five against its five", ("nba", "soccer")),
    ("lms/", "Play", "Last Man Standing", "One team a round, never twice", ("soccer",)),
]
ORDER = ("", "previews/", "news/", "live/", "best/", "mismatches/", "trends/", "hunches/", "first/", "pairs/", "players/", "teams/", "stocks/", "usage/", "benefits/", "build/", "shop/", "boost/", "teasers/", "fantasy/", "beat/", "lms/", "receipts/", "season/", "badbeats/", "how/")
REG.sort(key=lambda r: ORDER.index(r[0]))
OWN = {"", "stocks/"}           # pages other builders write
# folders every sport shares with the NFL: the social side is one place for everyone
SHARED = [("Play", [("/messages/", "Chats & feed", "DMs, group chats, the Lounge"), ("/social/", "Social", "Slips people posted")])]
FOLDERS = ("Games", "Picks", "Slip tools", "Players", "Fantasy", "Play", "Results")


def root(sport): return sport_nav.LEAGUE[sport]["path"] if sport in sport_nav.LEAGUE else f"/{sport}/"


def title_of(t, sport): return t.get(KIND[sport], "") if isinstance(t, dict) else t


# Pages that need a sportsbook's saved prices (roadmap item 9, 12/1). Only the Premier League has them: FanDuel's, saved twice a match
# since 12/1 by the sport-prices job. Another league or sport joins by being added here once its prices are saved.
ONLY = {"shop/": ("epl",), "boost/": ("epl",)}


def pages_for(sport):
    k = KIND[sport]
    return [r for r in REG if k in r[4] and (r[0] not in ONLY or sport in ONLY[r[0]])]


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


def next_doors(sport, path):
    """three doors at the foot of a sport's page: the pages after this one in its menu (wrapping round)"""
    P = [(root(sport) + slug, title_of(t, sport), line) for slug, _f, t, line, _k in pages_for(sport)]
    i = next((n for n, x in enumerate(P) if x[0] == path), -1)
    return [P[(i + j) % len(P)] for j in range(1, 4)] if len(P) > 3 else []


def shared_css():
    """the styles every sport page carries (the NFL's leg cards + SP_CSS): build_site.py writes them once to /s/sp-<hash>.css and
    links it (12/1: they sat inline in all 150 pages, 40 KB each)"""
    import home as HOME
    return HOME.HOME_CSS + SP_CSS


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


def fair_am(p):
    if not p or p <= 0 or p >= 1: return "–"
    return f"-{round(p / (1 - p) * 100)}" if p >= 0.5 else f"+{round((1 - p) / p * 100)}"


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
.spf button[hidden]{display:none} .spf button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.sph2{display:flex;align-items:baseline;gap:8px;margin:18px 0 10px;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.06em;text-transform:uppercase}
.sph2 small{font-family:var(--body);font-weight:500;font-size:12.5px;letter-spacing:0;text-transform:none;color:var(--mute)} .sph2::after{content:"";flex:1;height:1px;background:var(--line);align-self:center}
.play.spl .ptop .trk{margin-left:auto;flex:none;align-self:flex-start;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:2px 8px;color:var(--mute);white-space:nowrap}
.play.spl details.ctx{margin:2px 0 0} .play.spl details.ctx summary{cursor:pointer;font-size:12.5px;font-weight:600;color:var(--ink);padding:6px 0;min-height:32px} .play.spl details.ctx .why{margin:0 0 5px} .play.spl details.ctx .ctxn{font-size:11.5px}
.play.spl .fdrow{margin:4px 0 0;display:flex} .play.spl .fdrow .fdgo{margin-left:0;min-height:36px}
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
.spmine{max-width:1360px;margin:0 auto 14px} .spmine h2{font-family:var(--display);font-size:20px;letter-spacing:.02em;margin:0 0 8px} .spmine h2 small{font:500 12.5px/1.3 var(--body, inherit);color:var(--mute);margin-left:6px;letter-spacing:0}
.spmine .ms{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:12px;padding:10px 12px;margin:0 0 10px} .spmine .ms.w{border-left-color:var(--good)} .spmine .ms.l{border-left-color:var(--bad)}
.spmine .ms > b{font-family:var(--display);font-size:17px;letter-spacing:.02em} .spmine .ms > span{float:right;font-family:var(--display);font-weight:700;font-size:12.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.spmine .ms.w > span{color:var(--good)} .spmine .ms.l > span{color:var(--bad)} .spmine ul{list-style:none;margin:6px 0 0;padding:0;display:grid;gap:5px}
.spmine li{display:grid;grid-template-columns:30px minmax(0,1fr);gap:6px;align-items:baseline;font-size:14px;line-height:1.35} .spmine li > i{font-style:normal;font-weight:700;font-size:12px;text-align:center;color:var(--mute)}
.spmine li.hit > i{color:var(--good)} .spmine li.miss > i{color:var(--bad)} .spmine li em{font-style:normal;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.06em;border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute)}
.spmine li u{text-decoration:none;color:var(--mute)} .spmine li small{display:block;color:var(--mute);font-size:12px} .spmine li.live small{color:var(--ink)} .spmine .more{font-size:12.5px;color:var(--mute);margin:0}
.spmu{display:inline-flex;align-items:center;gap:5px;margin-top:2px;flex-wrap:wrap} .spmu i{font-style:normal;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.02em;color:#fff;border-radius:6px;padding:3px 8px;text-shadow:0 1px 1px rgba(0,0,0,.35)} .spmu b{font-family:var(--display);font-size:12px;color:var(--mute);text-transform:uppercase}
.spteams{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:12px}
.spteams .spgame{margin:0} .spteams .spgame > header{grid-template-columns:minmax(0,1fr) auto}
.spform{display:inline-flex;gap:3px} .spform i{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:5px;font:800 11px/1 var(--display);font-style:normal;color:#fff;background:var(--mute)} .spform i.W{background:#2f8f5b} .spform i.L{background:#b8433a} .spform i.D{background:#7a8594}
"""


def shell(sport, slug, title, desc, body, chips="", js="", css=""):
    lg = SHORT.get(sport, sport.upper())
    return (f'<title>BetSweep · {E(lg)} {E(title)}</title>\n<style>{TCSS}</style>\n<style>{HOME_CSS}{SP_CSS}</style>\n' + (f'<style>{css}</style>\n' if css else '') +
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


ROLE_UP = 3.0        # minutes above his recent baseline that count as a bigger role tonight


def nba_best(B):
    N, col, G = nba_ctx(B)
    legs = [l for l in nba_legs(B) if 0.58 <= l["ch"] <= 0.9]
    # the strongest read per player: the highest line he is still likely to reach (one card per player, like Model's Best)
    best = {}
    for l in legs:
        k = l["p"]["id"]
        if k not in best or (l["ln"] / FLOOR[l["s"]], l["ch"]) > (best[k]["ln"] / FLOOR[best[k]["s"]], best[k]["ch"]): best[k] = l
    # 12/1 (research/nba_role_edge.py, two seasons): the model's lead over a player's season average on points is 12 to 16% when it has him
    # 3+ minutes above his recent baseline (teammates out) and 1 to 2.5% for everyone else - so those players lead the page, on a
    # points line when they have one in range.
    up = lambda p: (p.get("min") or 0) - (p.get("base_min") or p.get("min") or 0)
    for l in legs:
        k = l["p"]["id"]
        if up(l["p"]) >= ROLE_UP and l["s"] == "pts" and (best[k]["s"] != "pts" or l["ln"] > best[k]["ln"]): best[k] = l
    pick = sorted(best.values(), key=lambda l: (0 if up(l["p"]) >= ROLE_UP else 1, -l["ch"]))[:24]
    nrole = sum(1 for l in pick if up(l["p"]) >= ROLE_UP)
    cards = []
    for i, l in enumerate(pick):
        p = l["p"]; bars, hits = h5(l["vals"], l["ln"], l["lab"], f'{l["ln"]}+') or ("", 0); role = up(p) >= ROLE_UP
        why = (f'<p class="why"><b>Projection {p["proj"][l["s"]]:.1f}</b> in {p.get("min", 0):.0f} minutes' + (f' <b>(usually {p["base_min"]:.0f})</b>' if role else '')
               + f'; season {p["avg"][l["s"]]:.1f}, last ten {p["l10"][l["s"]]:.1f}.</p>')
        cards.append(card(E(p["name"]), nba_sub(p, G, col), f'{l["ln"]}+ {l["word"]}', l["ch"], bars, badge_txt=(f'+{up(p):.0f} min tonight' if role else ""), extra=why,
                          attrs=f' data-g="{E(p.get("game"))}"' + (' data-role="up"' if role else '')))
    gchips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    body = ('<p class="sppre"><b>No FanDuel prices for the NBA yet,</b> so these are the model\'s strongest reads, not edges: for each player, the highest main line (15+ points, 6+ rebounds, 4+ assists, 2+ threes and up) '
            'the model gives a 58–90% chance. Once prices are saved, this page ranks by the gap between the model and the price, like the NFL\'s.</p>'
            + (f'<p class="sppre sprole"><b>{nrole} {"player has" if nrole == 1 else "players have"} a bigger role tonight</b> and {"leads" if nrole == 1 else "lead"} the list. With teammates out, the model has them 3 or more minutes above their usual. '
               'Over two seasons of tests this is where it beat a player\'s season average by the most: 12 to 16% on points and about 5% on rebounds and assists, against about 2% for everyone else.</p>' if nrole else '') +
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


def s_full(p):
    """his full name as the data set has it - what a sportsbook's list is matched on, never what a page shows"""
    return p.get("full") or p.get("name")


_DISP = {}
_LEGAL = set()        # full names from a data set that carries LEGAL names (the Premier League's); see legal() and s_name()
_PARTICLE = {"de", "da", "do", "dos", "das", "di", "del", "della", "der", "den", "van", "von", "la", "le", "el", "al", "bin", "ten", "ter"}
def legal(sport, B):
    """Mark a board whose player names are legal names. Only the Premier League's source is like that: the other leagues' names come from a
    scoreboard that already prints the name he is known by ("Giovanni Di Lorenzo", "Albert Sambi Lokonga"), and trimming those to first +
    last was wrong as often as right when it was tried - so they are shown as they come."""
    if sport == "epl":
        for p in B.get("players") or []:
            if p.get("full"): _LEGAL.add(p["full"])
    return B


def s_name(p):
    """The name a reader knows him by (roadmap item 8: the Premier League's data set carries legal names - "Estêvão Almeida de Oliveira
    Gonçalves", "António João Pereira de Albuquerque Tavares da Silva" - and the sport pages printed them). Two words or fewer, or a board
    that is not marked legal(): as it is. Longer: built from the short name the board already uses (the official fantasy game's):
      an initial and a surname        -> the initial spelled out ("B.Fernandes" -> "Bruno Fernandes", "Bruno G." -> "Bruno Guimarães")
      the last words of his full name -> his full name when that is four words or fewer ("Alexis Mac Allister", "Sepp van den Berg"),
                                         else first name + surname ("Matheus Cunha", "António Silva")
      the middle word of three        -> first name + that word, a first surname ("Emiliano Martínez", "Moisés Caicedo", "David Raya")
      the first word of three         -> the full name when the second word is a particle ("Virgil van Dijk"), else the first two words,
                                         again a first surname ("Yéremy Pino")
      several words otherwise         -> that name ("João Pedro", "Igor Jesus", "Pedro Porro")
      anything else                   -> the one name he goes by ("Estêvão", "Evanilson", "Costinha")."""
    full = str(p.get("full") or p.get("name") or "").strip(); short = str(p.get("name") or "").strip()
    k = (full, short)
    if k in _DISP: return _DISP[k]
    words = full.split(); out = full
    if full in _LEGAL and len(words) > 2 and short and short != full:
        from sports.soccer import roles as RL
        fw = [RL.fold(w) for w in words]; toks = short.replace(".", ". ").split()
        ini = [t[0].lower() for t in toks if len(t) == 2 and t.endswith(".")]; rest = [t for t in toks if not (len(t) == 2 and t.endswith("."))]
        rf = [RL.fold(t) for t in rest]; first = " ".join(words[:2]) if len(words[0]) <= 2 else words[0]
        asis = lambda t: next((w for w, f in zip(words, fw) if f == RL.fold(t)), t)      # the word as the full name spells it (accents kept)
        tail = len(rf) and fw[-len(rf):] == rf and len(rf) < len(fw)
        if ini and rest:                                          # "B.Fernandes", "Bruno G.": spell the initial out from the full name
            exp = next((w for w, f in zip(words, fw) if f[:1] == ini[0] and f not in rf), None); rest = [asis(t) for t in rest]
            out = " ".join(([exp] + rest) if exp and toks[0].endswith(".") and len(toks[0]) == 2 else (rest + [exp]) if exp else rest)
        elif tail and len(words) <= 4 and len(rf) >= 2: out = full                       # "Mac Allister", "Van den Berg": the full name is the known one
        elif tail: out = f"{first} {' '.join(words[-len(rf):])}"                         # "Cunha", "Silva", "Neto": first name + surname
        elif len(rf) == 1 and len(words) == 3 and rf[0] == fw[1]: out = f"{words[0]} {words[1]}"   # "Martinez" of Emiliano Martínez Romero: a first surname
        elif len(rf) == 1 and len(words) == 3 and rf[0] == fw[0]: out = full if words[1].lower() in _PARTICLE else f"{words[0]} {words[1]}"
        else: out = short
    _DISP[k] = out or full
    return _DISP[k]


def s_sub(p, T, col, M):
    m = M.get(p.get("match")) or {}
    return f'{E(p.get("role") or p.get("pos") or "")} · {badge(p["team"], col(p["team"]))} {E(p["team"])} {"vs" if p.get("home") else "@"} {E(p.get("opp") or "")} · {E((m.get("koct") or ""))}'


_RD = {}
def role_def(sport, B):
    """Owner 12/1: "I'll want last five of defense against that position too. So I want to see what other cdms did against that team
    before I bet on torp ... rm or rw not midfielder or striker". {club: {role: [[name, his club, m/d, min, goals, assists, shots, on target], ...]}}
    - the last five starters in each exact role against each club, newest first, from this season's ESPN elevens on the feed
    (sports/soccer/roles.py reads the role). For the page: tested 12/1 as a model input (exp/epl_roles.py) and it did not hold up on
    the season's second half, so no number is moved by it."""
    if sport in _RD: return _RD[sport]
    out = {}
    try:
        from sports.soccer import roles as RL
        S = feed_json(f"{FEED_DIR[sport]}/season.json") or {}
        esp = {str(t.get("id")): t.get("abbr") for t in S.get("teams") or []}
        mine = {str(t.get("espn")): ab for ab, t in (B.get("teams") or {}).items() if t.get("espn")}       # ESPN's code -> the board's
        ab = lambda tid: mine.get(esp.get(str(tid)), esp.get(str(tid)))
        for mt in sorted((S.get("matches") or {}).values(), key=lambda x: str(x.get("d")), reverse=True):
            for tid, opp in ((mt["h"], mt["a"]), (mt["a"], mt["h"])):
                xi = [r for r in mt.get("p") or [] if r[0] == tid and r[4] == 1]; eleven = [r[3] for r in xi]
                for r in xi:
                    ro = RL.role(r[3], eleven)
                    if not ro or ro == "GK": continue
                    L = out.setdefault(ab(opp), {}).setdefault(ro, [])
                    if len(L) < 5: L.append([r[2], ab(tid), fmt_ct(mt["d"], "%-m/%-d"), r[5], r[6], r[7], int(r[8]), int(r[9])])
    except Exception as e:
        print(f"{sport}: role-by-role defence not in reach - {type(e).__name__}: {e}")
    _RD[sport] = out
    return out


def role_line(sport, B, p):
    """one sentence for a leg card: what the last five starters in his role did against this opponent"""
    L = (role_def(sport, B).get(p.get("opp")) or {}).get(p.get("role")) or []
    if len(L) < 3: return ctx_line(sport, B, p)
    n = len(L); sh = sum(x[6] for x in L); so = sum(x[7] for x in L); g = sum(x[4] for x in L); a = sum(x[5] for x in L)
    return (f'<p class="why"><b>Last {n} {E(p["role"])}s to start against {E(p["opp"])}:</b> {sh} shots ({sh / n:.1f} a game), {so} on target, {g} goal{"" if g == 1 else "s"}, {a} assist{"" if a == 1 else "s"}'
            f' <span style="white-space:nowrap">({E(", ".join(x[0].split(" ")[-1] for x in L[:3]))}{"…" if n > 3 else ""})</span>.</p>'
            + ctx_line(sport, B, p))


_CX = {}
def ctx_def(sport, B):
    """Owner 12/1 1:14 PM, on the five things tested that day and left out of the model (position-group defence, head-to-head, short
    rest, similar defences, exact-role defence): "I want all of this to be seen somewhere". So each is worked out here from this
    season's ESPN elevens and shown on a player's card and in his drawer for the reader to judge; no number is moved by any of them.
    {"id|match": {"grp": [group, shots per starter over the opponent's last 5, league's, goals, n starters],
                  "h2h": [[m/d, min, g, a, sh, sot], ...], "rest": [his club's days, opponent's days],
                  "sim": [games, min, shots per 90, his season's per 90, [clubs]]}}  (the exact role is role_def's)"""
    if sport in _CX: return _CX[sport]
    out = {}
    try:
        from sports.soccer import roles as RL
        import datetime as dt
        S = feed_json(f"{FEED_DIR[sport]}/season.json") or {}
        esp = {str(t.get("id")): t.get("abbr") for t in S.get("teams") or []}
        mine = {str(t.get("espn")): ab for ab, t in (B.get("teams") or {}).items() if t.get("espn")}
        ab = lambda tid: mine.get(esp.get(str(tid)), esp.get(str(tid)))
        day = lambda d: dt.datetime.strptime(str(d)[:16].replace("Z", ""), "%Y-%m-%dT%H:%M")
        ms = sorted((S.get("matches") or {}).values(), key=lambda x: str(x.get("d")), reverse=True)
        allow, lg, played, mine_rows, sha = {}, {}, {}, {}, {}
        for mt in ms:
            for tid, opp in ((mt["h"], mt["a"]), (mt["a"], mt["h"])):
                me, them = ab(tid), ab(opp)
                played.setdefault(me, []).append(mt["d"])
                st = (mt.get("st") or {}).get(str(tid)) or {}
                if st.get("sh") is not None: sha.setdefault(them, []).append(float(st["sh"]))          # shots `them` allowed that day
                xi = [r for r in mt.get("p") or [] if r[0] == tid and r[4] == 1]; eleven = [r[3] for r in xi]
                per = {}
                for r in xi:
                    g = RL.GROUP.get(RL.role(r[3], eleven) or "")
                    if not g or g == "GK": continue
                    per.setdefault(g, [0, 0, 0]); per[g][0] += 1; per[g][1] += int(r[8]); per[g][2] += int(r[6])
                    L = lg.setdefault(g, [0, 0]); L[0] += 1; L[1] += int(r[8])
                for g, v in per.items():
                    A = allow.setdefault(them, {}).setdefault(g, [])
                    if len(A) < 5: A.append(v)
                for r in mt.get("p") or []:
                    if r[0] == tid and r[5]: mine_rows.setdefault(me, {}).setdefault(RL.fold(r[2]), []).append([them, mt["d"], r[5], r[6], r[7], int(r[8]), int(r[9])])
        rate = {c: sum(v) / len(v) for c, v in sha.items() if v}
        ko = {m["id"]: m.get("ko") for m in B.get("matches") or []}
        def rest(club, k):
            try: prev = [x for x in played.get(club) or [] if day(x) < day(k)]; return round((day(k) - day(prev[0])).total_seconds() / 86400) if prev else None
            except Exception: return None
        for p in B.get("players") or []:
            opp, c = p.get("opp"), {}
            g = p.get("pos") if p.get("pos") in ("DEF", "MID", "FWD") else RL.GROUP.get(p.get("role") or "")
            A = (allow.get(opp) or {}).get(g) or []
            if len(A) >= 3 and lg.get(g, [0])[0]:
                n = sum(x[0] for x in A); c["grp"] = [g, round(sum(x[1] for x in A) / n, 2), round(lg[g][1] / lg[g][0], 2), sum(x[2] for x in A), n, len(A)]
            club = mine_rows.get(p.get("team")) or {}
            key = RL.find([p.get("full"), p.get("name")], club); rows = club.get(key) or [] if key else []
            h = [[fmt_ct(r[1], "%-m/%-d")] + r[2:] for r in rows if r[0] == opp]
            if h: c["h2h"] = h
            k = ko.get(p.get("match"))
            if k:
                a, b = rest(p.get("team"), k), rest(opp, k)
                if a is not None and b is not None: c["rest"] = [a, b]
            if opp in rate:
                near = sorted((x for x in rate if x != opp), key=lambda x: abs(rate[x] - rate[opp]))[:4]
                sm = [r for r in rows if r[0] in near]; mn = sum(r[2] for r in sm)
                if len(sm) >= 2 and mn >= 120:
                    c["sim"] = [len(sm), mn, round(sum(r[5] for r in sm) * 90 / mn, 2), round(((p.get("per90") or {}).get("shots") or 0), 2), sum(r[3] for r in sm), sum(r[4] for r in sm), sorted({r[0] for r in sm})]
            if c: out[f'{p["id"]}|{p.get("match")}'] = c
    except Exception as e:
        print(f"{sport}: matchup context not in reach - {type(e).__name__}: {e}")
    _CX[sport] = out
    return out


GRPW = {"DEF": "defenders", "MID": "midfielders", "FWD": "forwards"}
def ctx_line(sport, B, p):
    """the card's fold-out: the four other checks, in a sentence each"""
    c = ctx_def(sport, B).get(f'{p["id"]}|{p.get("match")}')
    if not c: return ""
    opp, bits = E(p.get("opp") or ""), []
    if c.get("grp"):
        g, r, l, gl, n, k = c["grp"]
        bits.append(f'<b>{opp} against {GRPW[g]}:</b> {r:.1f} shots per starter over its last {k} games (league {l:.1f}), {gl} goal{"" if gl == 1 else "s"} from {n} starters.')
    if c.get("sim"):
        n, mn, r, sr, g, a, cl = c["sim"]
        bits.append(f'<b>Against defences like {opp}\'s</b> ({E(", ".join(cl))}): {r:.1f} shots per 90 in {n} games, {g} goal{"" if g == 1 else "s"}, {a} assist{"" if a == 1 else "s"}; his season is {sr:.1f}.')
    if c.get("h2h"):
        bits.append(f'<b>Earlier against {opp}:</b> ' + "; ".join(f'{h[0]}: {h[1]} min, {h[4]} shot{"" if h[4] == 1 else "s"}, {h[2]} goal{"" if h[2] == 1 else "s"}, {h[3]} assist{"" if h[3] == 1 else "s"}' for h in c["h2h"]) + ".")
    else:
        bits.append(f'<b>Earlier against {opp}:</b> first league meeting this season.')
    if c.get("rest"):
        a, b = c["rest"]
        bits.append(f'<b>Rest:</b> {E(p.get("team"))} {a} day{"" if a == 1 else "s"} since its last league match, {opp} {b}' + (" - short for his side." if a <= 4 < b else " - short for the opponent." if b <= 4 < a else "."))
    return ('<details class="ctx"><summary>More on this matchup</summary>' + "".join(f'<p class="why">{x}</p>' for x in bits)
            + '<p class="why ctxn">Shown for your read. Each was tested as a model input and did not make the numbers closer, so none of them moves his chance. League matches only.</p></details>')


def s_matches(B):
    return [m for m in B.get("matches") or [] if m.get("state") != "post"] or (B.get("matches") or [])


_FD = {}
FDID = re.compile(r"^[0-9]+(\.[0-9]+)?$")
FDEV = re.compile(r"^soccer/[a-z0-9-]{1,80}/[a-z0-9-]{1,160}-[0-9]{4,12}$")
def fd_event(sport, B, mid):
    """FanDuel's page for a match, as a full address, or None when no saved snapshot carries one"""
    ev = (fd_prices(sport, B).get(mid) or {}).get("ev")
    return f"https://sportsbook.fanduel.com/{ev}" if ev and FDEV.match(ev) else None
ALIAS = {"manchester city": "man city", "manchester united": "man utd", "nottingham forest": "nott'm forest", "tottenham hotspur": "spurs", "wolverhampton wanderers": "wolves"}
def fd_prices(sport, B):
    """FanDuel's saved prices for this board's matches (the sport-prices job, owner 12/1 - he added the key that day):
    {board match id: {"at": stamp, "h2h": {"home","draw","away"}, "dc": {"home","away"}, "btts": yes price,
                      "pl": {folded name: {"goal": price, "assist": price, "shots": {X: price}, "sot": {X: price}}}}}
    The newest snapshot of each match. Empty when the branch is not in reach or nothing is saved for the sport yet."""
    if sport in _FD: return _FD[sport]
    out = {}
    try:
        import subprocess
        from sports.soccer import roles as RL
        if not CLONE or sport != "epl": raise LookupError("no saved prices for this sport")
        subprocess.run(["git", "-C", CLONE, "fetch", "-q", "--depth", "1", "origin", "+sport-prices:refs/remotes/origin/sport-prices"], capture_output=True)
        show = lambda f: json.loads(subprocess.run(["git", "-C", CLONE, "show", f"origin/sport-prices:{f}"], capture_output=True).stdout)
        idx = show(f"{sport}/index.json"); T = B.get("teams") or {}
        def club(api):
            a = ALIAS.get(str(api).lower(), str(api).lower())
            for ab, t in T.items():
                n = str(t.get("name") or "").lower()
                if n and (n == a or a.startswith(n) or n.startswith(a)): return ab
        for m in B.get("matches") or []:
            if m.get("state") != "pre": continue
            ev = [x for x in idx.values() if club(x.get("home")) == m["home"] and club(x.get("away")) == m["away"] and str(x.get("ko"))[:10] == str(m.get("ko"))[:10] and x.get("files")]
            if not ev: continue
            r = show(f"{sport}/{ev[0]['files'][-1]}"); d = {"at": r.get("at"), "pl": {}, "ids": {}}
            if FDEV.match(str(r.get("ev") or "")): d["ev"] = r["ev"]        # FanDuel's page for the match (12/2, snapshot_prices.ev_path): where 'to score or assist' is listed
            # FanDuel's market and selection numbers, saved beside each price from 12/1 (snapshot_prices.ids): a bet link per leg
            def keep(k, o):
                if FDID.match(str(o.get("mid") or "")) and str(o.get("sid") or "").isdigit(): d["ids"][k] = [str(o["mid"]), str(o["sid"])]
            for mk in r.get("markets") or []:
                k, O = mk.get("key"), mk.get("o") or []
                if k == "h2h":
                    d["h2h"] = {("home" if club(o["n"]) == m["home"] else "away" if club(o["n"]) == m["away"] else "draw"): o["p"] for o in O}
                    for o in O: keep("h2h:" + ("home" if club(o["n"]) == m["home"] else "away" if club(o["n"]) == m["away"] else "draw"), o)
                elif k == "double_chance":
                    d["dc"] = {}
                    for o in O:
                        a_, _, b_ = str(o["n"]).partition(" or ")
                        if b_.strip().lower() == "draw": d["dc"]["home" if club(a_) == m["home"] else "away"] = o["p"]; keep("dc:" + ("home" if club(a_) == m["home"] else "away"), o)
                elif k == "btts":
                    d["btts"] = next((o["p"] for o in O if o.get("n") == "Yes"), None)
                    for o in O:
                        if o.get("n") == "Yes": keep("btts", o)
                else:
                    # 12/2: "to score or assist" - the odds service's list of markets on its site does not show a key for it, but its own
                    # list of FanDuel's markets for a match does (player_to_score_or_assist, found by snapshot_prices.probe that evening)
                    st = {"player_goal_scorer_anytime": "goal", "player_assists": "assist", "player_to_score_or_assist": "ga", "player_shots": "shots", "player_shots_on_target": "sot"}.get(k)
                    for o in O:
                        if not st or not o.get("d") or o.get("n") not in ("Yes", "Over"): continue
                        if st == "ga" and o.get("pt") not in (None, 0.5): continue           # the leg is one or more of either; a 1.5 line, should one appear, is another bet
                        e = d["pl"].setdefault(RL.fold(o["d"]), {})
                        if st in ("goal", "assist", "ga"): e[st] = o["p"]; keep(f'{RL.fold(o["d"])}|{st}', o)
                        else:
                            n_ = int(round(float(o.get("pt") or 0) + 0.5)); e.setdefault(st, {})[n_] = o["p"]; keep(f'{RL.fold(o["d"])}|{st}|{n_}', o)
            # which of FanDuel's names is which board player (12/2): FanDuel writes 'Rodrigo Muniz', 'Dominic Solanke', 'Erling Braut
            # Haaland' where the board has 'Rodrigo Muniz Carvalho', 'Dominic Solanke-Mitchell', 'Erling Haaland' - on the same name
            # alone 149 of 288 players in nine matches had a price, with roles.pair_listed 183, and every FanDuel name with a player
            # on the board found him. One pairing per match, both clubs together, so no two players share a FanDuel name.
            ps = [p for p in B.get("players") or [] if p.get("match") == m["id"]]
            d["who"] = {fd_who(p): k for p, k in zip(ps, RL.pair_listed([(s_full(p), p.get("name") or "") for p in ps], d["pl"])) if k}
            out[m["id"]] = d
    except Exception as e:
        if sport == "epl": print(f"{sport}: FanDuel prices not in reach - {type(e).__name__}: {e}")
    _FD[sport] = out
    return out


def fd_sig(sport):
    """the part of a sport's signature that moves when a newer FanDuel snapshot is on the page: '' when no prices are saved for it"""
    d = _FD.get(sport) or {}
    return ("|fd:" + ",".join(sorted(f"{k}@{v.get('at')}" for k, v in d.items()))) if d else ""


def fd_who(p):
    """a board player's key in fd_prices()[match]["who"]"""
    return f'{s_full(p)}|{p.get("name") or ""}'


def fd_leg(sport, B, l):
    """FanDuel's price for a soccer leg, or None"""
    try:
        d = fd_prices(sport, B).get(l["p"].get("match")) or {}
        e = (d.get("pl") or {}).get((d.get("who") or {}).get(fd_who(l["p"])))
        if not e: return None
        return e.get(l["s"]) if l["s"] in ("goal", "assist", "ga") else (e.get(l["s"]) or {}).get(l["ln"]) if l["s"] in ("shots", "sot") else None
    except Exception: return None


def fd_leg_ids(sport, B, l):
    """[market, selection] for a soccer player leg, or None"""
    try:
        d = fd_prices(sport, B).get(l["p"].get("match")) or {}
        k = (d.get("who") or {}).get(fd_who(l["p"]))
        tail = l["s"] if l["s"] in ("goal", "assist", "ga") else f'{l["s"]}|{l["ln"]}'
        return (d.get("ids") or {}).get(f'{k}|{tail}') if k else None
    except Exception: return None


def fd_line_ids(m, fd, lab):
    """[market, selection] for a match-line label of line_markets, or None"""
    I = (fd or {}).get("ids") or {}
    k = {f'{m["home"]} to win': "h2h:home", "Draw": "h2h:draw", f'{m["away"]} to win': "h2h:away", f'{m["home"]} or draw': "dc:home", f'{m["away"]} or draw': "dc:away", "Both teams to score": "btts"}.get(lab)
    return I.get(k) if k else None


def fd_btn(ids, what):
    """the NFL pages' FanDuel button (template.html .fdgo) for one leg; nothing when the numbers are not saved"""
    if not ids: return ""
    return (f'<p class="fdrow"><a class="fdgo" href="https://sportsbook.fanduel.com/addToBetslip?marketId[0]={E(ids[0])}&selectionId[0]={E(ids[1])}" target="_blank" rel="noopener" '
            f'title="Opens FanDuel with {E(what)} on your betslip; check the price before you place it">Add to FanDuel</a></p>')


def am(o): return ("+" if (o or 0) > 0 else "") + str(o)


def line_markets(m, dc=False, fd=None):
    """fd = this match's saved FanDuel prices (fd_prices): then the book's side is FanDuel's own price, and the chance is what that
    price needs to break even (margin in, as on the NFL pages). m["_book"] names the book the rows came from."""
    if fd and fd.get("h2h") and all(fd["h2h"].get(k) is not None for k in ("home", "draw", "away")):
        P = m.get("p") or {}; out = []; m["_book"] = "FanDuel"
        for k, lab in (("home", f'{m["home"]} to win'), ("draw", "Draw"), ("away", f'{m["away"]} to win')):
            if P.get(k) is not None: out.append((lab, P[k], implied(fd["h2h"][k]), fd["h2h"][k]))
        if dc:
            for k, lab in (("home", f'{m["home"]} or draw'), ("away", f'{m["away"]} or draw')):
                o = (fd.get("dc") or {}).get(k)
                if o is not None and P.get(k) is not None and P.get("draw") is not None: out.append((lab, P[k] + P["draw"], implied(o), o))
        if fd.get("btts") is not None and P.get("btts") is not None: out.append(("Both teams to score", P["btts"], implied(fd["btts"]), fd["btts"]))
        return out
    m["_book"] = "DraftKings"
    return _line_markets_dk(m, dc)


def _line_markets_dk(m, dc=False):
    """[(label, model chance, the price's no-vig chance, American odds)] for the match lines ESPN carries (DraftKings')"""
    L = m.get("line") or {}; P = m.get("p") or {}; out = []
    three = [implied(L.get(k)) for k in ("home_ml", "draw_ml", "away_ml")]
    if all(three):
        s = sum(three)
        for k, lab, odd in (("home", f'{m["home"]} to win', "home_ml"), ("draw", "Draw", "draw_ml"), ("away", f'{m["away"]} to win', "away_ml")):
            if P.get(k) is not None: out.append((lab, P[k], three[("home", "draw", "away").index(k)] / s, L.get(odd)))
        # owner 12/1 ("Double chance ... when it's a good bet over just MLs or Tie"): two results in one leg. ESPN carries no double-chance
        # price, so the book's side is DraftKings' own three-way price with the margin out, added up - a real double-chance price sits a
        # little under it. odds = None marks it as worked out, not posted.
        if dc:
            nv = [x / s for x in three]
            for a_, b_, lab in ((0, 1, f'{m["home"]} or draw'), (2, 1, f'{m["away"]} or draw')):
                ka, kb = ("home", "draw", "away")[a_], ("home", "draw", "away")[b_]
                if P.get(ka) is not None and P.get(kb) is not None: out.append((lab, P[ka] + P[kb], nv[a_] + nv[b_], None))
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
        FDm = fd_prices(sport, B).get(m["id"])
        LM = {x[0]: x for x in line_markets(m, dc=True, fd=FDm)}
        for side in (h, a):
            w, d2 = LM.get(f"{side} to win"), LM.get(f"{side} or draw")
            if w and d2 and (w[1] - w[2] >= 0.02 or d2[1] - d2[2] >= 0.02):
                ew, ed = w[1] - w[2], d2[1] - d2[2]
                lead += (f' <b>{E(side)}: {"double chance" if ed > ew else "the win"} is the better bet.</b> Win: model {pct(w[1])} against {pct(w[2])} priced ({ew * 100:+.0f}). '
                         f'Win or draw: {pct(d2[1])} against {pct(d2[2])} ({ed * 100:+.0f}; ' + (f'{m["_book"]} {am(d2[3])}).' if d2[3] is not None else f'fair {fair_am(d2[2])}, a posted double-chance price runs a little shorter).'))
        edges = [x for x in line_markets(m, fd=FDm) if x[1] - x[2] >= 0.04]
        if edges:
            e = max(edges, key=lambda x: x[1] - x[2])
            lead += f' Biggest gap with the posted price: <b>{E(e[0])}</b>, model {pct(e[1])} against {pct(e[2])} in {m["_book"]}\'s price.'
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


S_STATS = (("goal", "To score", None), ("assist", "To assist", None), ("ga", "To score or assist", None), ("shots", "Shots", 5), ("sot", "Shots on target", 6))
SIDX = {"goal": 3, "assist": 4, "shots": 5, "sot": 6}   # recent rows: [date, opp, min, goals, assists, shots, sot, started]


def next_match_players(B):
    """a soccer board can hold a midweek and a weekend round, so a player can be on it twice: his next match only (12/1: Fantasy and
    Model's Best listed the same man twice)"""
    ko = {m["id"]: str(m.get("ko") or "") for m in B.get("matches") or [] if m.get("state") != "post"}
    best = {}
    for p in B["players"]:
        if p.get("match") not in ko: continue
        if p["id"] not in best or ko[p["match"]] < ko[best[p["id"]]["match"]]: best[p["id"]] = p
    return list(best.values()) or B["players"]


def s_legs(B, every=False):
    """every: each of a player's matches on the board (the boards and the builder list both rounds), not only his next"""
    out = []
    for p in (B["players"] if every else next_match_players(B)):
        st = (p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status")
        if st in ("Out", "0%"): continue
        rec = p.get("recent") or []; lab = [f"{r[0]} {r[1]}" for r in rec]
        for s, word, _ in S_STATS:
            if s == "ga":
                # owner 12/1 ("To score or assist is a big bet on Fanduel too"): 1 - (no goal)(no assist). Checked on every start of
                # two seasons (exp/epl_upgrades.py): said 18.2%, happened 17.1% in 2026-27; 18.3% / 19.1% in 2025-26.
                if p.get("p_goal") is not None and p.get("p_assist") is not None:
                    out.append({"p": p, "s": s, "word": "To score or assist", "ln": 1, "ch": 1 - (1 - p["p_goal"]) * (1 - p["p_assist"]), "vals": [r[3] + r[4] for r in rec if len(r) > 4], "lab": lab})
                continue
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
        for lab, p, bk, o in line_markets(m, dc=True, fd=fd_prices(sport, B).get(m["id"])):
            if p - bk >= 0.03: lines.append((p - bk, m, lab, p, bk, o, m["_book"], fd_line_ids(m, fd_prices(sport, B).get(m["id"]), lab)))
    lines.sort(key=lambda x: -x[0])
    # a gap of more than 10 points with the book on a match line is far more often the model missing something (form, a line-up, a
    # promoted side still being learned) than the book being wrong: those go under their own heading, never at the top (12/1)
    wide = [x for x in lines if x[0] > 0.10]; lines = [x for x in lines if x[0] <= 0.10]
    mk = lambda L: "".join(card(E(lab), f'{badge(m["home"], col(m["home"]))} {E(m["home"])} vs {E(m["away"])} {badge(m["away"], col(m["away"]))} · {E(m.get("koct") or "")}',
                      (f'{lab} · {bkn} {am(o)}' if o is not None else f'{lab} · double chance, fair {fair_am(bk)} from DraftKings\' three-way price'), p, bk=bk, extra=f'<p class="why">The model\'s expected goals: {E(m["home"])} {(m.get("xg") or {}).get("home", 0):.2f}, {E(m["away"])} {(m.get("xg") or {}).get("away", 0):.2f}.</p>' + fd_btn(fi, lab),
                      attrs=f' data-g="{E(m["id"])}"') for _, m, lab, p, bk, o, bkn, fi in L)
    lc = mk(lines[:12]); wc = mk(wide[:8])
    # players: the likeliest scorers and the steadiest shot lines, one per player
    legs = s_legs(B)
    sc = sorted([l for l in legs if l["s"] == "goal" and (l["p"].get("xi") is not False)], key=lambda l: -l["ch"])[:12]
    sh = {}
    for l in legs:
        if l["s"] in ("shots", "sot") and 0.58 <= l["ch"] <= 0.9:
            k = l["p"]["id"]
            if k not in sh or (l["s"] == "sot", l["ln"], l["ch"]) > (sh[k]["s"] == "sot", sh[k]["ln"], sh[k]["ch"]): sh[k] = l
    sh = sorted(sh.values(), key=lambda l: -l["ch"])[:12]
    ga = sorted([l for l in legs if l["s"] == "ga" and (l["p"].get("xi") is not False)], key=lambda l: -l["ch"])[:12]
    def pc(l):
        p = l["p"]; bars, _ = h5(l["vals"], l["ln"], l["lab"], {"goal": "a goal", "ga": "a goal or assist"}.get(l["s"], f'{l["ln"]}+')) or ("", 0)
        per = p.get("per90") or {}
        why = (f'<p class="why"><b>{per.get("xg", 0):.2f} xG per 90</b>, {per.get("shots", 0):.1f} shots per 90; '
               f'{(p.get("tot") or {}).get("goals", 0)} goals in {p.get("apps", "–")} games. Expected to play about {p.get("start_min", 0)} minutes if he starts.</p>')
        o = fd_leg(sport, B, l)
        return card(E(s_name(p)), s_sub(p, T, col, M), l["word"] + (f' · FanDuel {am(o)}' if o is not None else ""), l["ch"], bars, bk=implied(o) if o is not None else None, extra=why + role_line(sport, B, p) + fd_btn(fd_leg_ids(sport, B, l), f'{s_name(p)} {l["word"].lower()}'), attrs=f' data-g="{E(p.get("match"))}"')
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B) if m.get("state") == "pre")
    has_fd = bool(fd_prices(sport, B))
    said = fd_said(sport) if has_fd else ""
    note = ('<p class="sppre"><b>FanDuel\'s prices are now saved for these matches</b> (started 12/1), so each card shows the price and the gap to the model. '
            + (f'<b>Tracked, not a lead:</b> {E(said)} Until that turns, a gap where the model is above the price is a question to check (a role, a line-up), not an edge.</p>' if (said and float(((record_of(sport) or {}).get("fd") or {}).get("total", {}).get("all", {}).get("liked_units") or 0) < 0)
               else f'<b>Tracked, not a lead yet:</b> {E(said) + " " if said else "nothing here has been graded against FanDuel. "}A big gap on a short price is more often the model missing something (a role, a line-up) than free money.</p>')) if has_fd else ""
    body = (note + '<p class="sppre"><b>Match lines</b> are set against the posted price (FanDuel\'s where it is saved, otherwise DraftKings\' with the margin taken out). ' +
            ('Player cards carry FanDuel\'s price where it has one. ' if has_fd else '<b>No FanDuel prices for player bets yet:</b> the scorer and shot cards are the model\'s strongest reads, not edges. ') + 'Check line-ups before a player bet.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div><div id="spl">'
            + (f'<h2 class="sph2">Match lines <small>model against the price</small></h2><div class="plays">{lc}</div>' if lc else '<h2 class="sph2">Match lines</h2><p class="none">No match line where the model beats the posted price by 3 points or more.</p>')
            + (f'<h2 class="sph2">Big disagreements <small>model 10+ points off the book: check why first</small></h2><div class="plays">{wc}</div>' if wc else "")
            + f'<h2 class="sph2">Likeliest scorers <small>anytime goal</small></h2><div class="plays">{"".join(pc(l) for l in sc)}</div>'
            + f'<h2 class="sph2">To score or assist <small>a goal or an assist</small></h2><div class="plays">{"".join(pc(l) for l in ga)}</div>'
            + f'<h2 class="sph2">Shot lines <small>one per player</small></h2><div class="plays">{"".join(pc(l) for l in sh)}</div></div><p class="none" id="spnone" hidden>Nothing for that match.</p>')
    return shell(sport, "best/", "Model's Best", f"The {NAME[sport]} model's best reads: match lines against the posted price, the likeliest scorers and the steadiest shot lines.", body, js=FILTER_JS)


def s_trends(sport, B):
    T, col, M = s_ctx(B)
    rows = {}
    for l in s_legs(B):
        if len(l["vals"]) < 5 or l["s"] == "assist": continue
        hits = sum(1 for v in l["vals"] if v >= l["ln"])
        need = 3 if l["s"] in ("goal", "ga") else 4
        if hits < need: continue
        k = (l["p"]["id"], l["s"])
        if k not in rows or l["ln"] > rows[k]["ln"]: rows[k] = dict(l, hits=hits)
    xs = sorted(rows.values(), key=lambda l: (l["s"] != "goal", -l["hits"], -l["ch"]))
    cards = []
    for l in xs:
        p = l["p"]; bars, _ = h5(l["vals"], l["ln"], l["lab"], {"goal": "a goal", "ga": "a goal or assist"}.get(l["s"], f'{l["ln"]}+'))
        tag = "Model agrees" if l["ch"] >= 0.6 else "Model doubts" if l["ch"] < 0.4 else "Coin flip"
        if l["s"] in ("goal", "ga"): tag = "On a run"
        o = fd_leg(sport, B, l)
        cards.append(card(E(s_name(p)), s_sub(p, T, col, M), l["word"] + (f' · FanDuel {am(o)}' if o is not None else ""), l["ch"], bars, tag, bk=implied(o) if o is not None else None,
                          extra=f'<p class="why">{l["hits"]} of his last 5. The model, with this opponent and his minutes, says <b>{pct(l["ch"])}</b>.</p>' + role_line(sport, B, p) + fd_btn(fd_leg_ids(sport, B, l), f'{s_name(p)} {l["word"].lower()}'),
                          attrs=f' data-g="{E(p.get("match"))}" data-s="{l["s"]}"'))
    gchips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B))
    schips = '<button type="button" data-s="goal">Scorers</button><button type="button" data-s="ga">Score or assist</button><button type="button" data-s="shots">Shots</button><button type="button" data-s="sot">On target</button>'
    body = ('<p class="sppre">A streak here: he scored in 3 or more of his last 5, or reached a shot line in at least 4 of his last 5. One card per player and stat, the highest line still on the run, '
            'with the model\'s own chance for this match beside it. "Players tend to have streaks": this is where to see them, and where the model disagrees.</p>'
            f'<div class="spf" id="sps"><button type="button" data-s="" class="on">All</button>{schips}</div>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All matches</button>{gchips}</div>'
            f'<div class="plays" id="spl">{"".join(cards)}</div><button type="button" class="spmore" id="spmore" hidden>Show all</button><p class="none" id="spnone" hidden>No streaks for that filter.</p>')
    return shell(sport, "trends/", "Trend check", f"{len(xs)} {NAME[sport]} streaks: scorers on a run and shot lines reached in 4 or 5 of the last 5, against the model's chance.", body, js=FILTER_JS)


def s_players(sport, B):
    T, col, M = s_ctx(B)
    ps = sorted(B["players"], key=lambda p: -(p.get("p_goal") or 0))
    rows = "".join(f'<tr class="pr" data-id="{E(p["id"])}" data-n="{E((s_name(p) + " " + s_full(p) + " " + p["team"] + " " + (p.get("role") or "")).lower())}"><td><b>{E(s_name(p))}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("role") or p.get("pos") or "")}'
                   + (f' · <i class="tg q">{E((p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status"))}</i>' if p.get("status") else "") + f'</small></td>'
                   f'<td>{pct(p.get("p_goal"))}</td><td>{pct(p.get("p_assist"))}</td><td>{f1(p.get("shots"))}</td><td>{f1(p.get("sot"))}</td></tr>' for p in ps)
    body = ('<div class="spsrch"><input type="search" id="spq" placeholder="Find a player, club or position (RW, CDM, ST...)" aria-label="Find a player, club or position"></div>'
            '<div class="spcard"><table class="sptbl" id="sptbl"><thead><tr><th>Player</th><th>Goal</th><th>Assist</th><th>Shots</th><th>On tgt</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="none" id="spnone" hidden>No player by that name on the board.</p>'
            '<p class="spstamp">Tap a player for his last five, his season and his chance at every shot line. Positions are exact roles (RW, CDM, ST) from the clubs\' recent line-ups.</p>')
    rd = role_def(sport, B)
    if rd: body += f'<script>window.__RD = {json.dumps(rd, separators=(",", ":"), ensure_ascii=False)};</script>'
    cx = ctx_def(sport, B)
    if cx: body += f'<script>window.__CX = {json.dumps(cx, separators=(",", ":"), ensure_ascii=False)};</script>'
    return shell(sport, "players/", "All players", f"Every {NAME[sport]} player on the board: chance to score and assist, shots, shots on target, his last five, his season, and what the last five starters in his position did against this opponent.",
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
        mk, md, L = g.get("mkt") or {}, (g.get("model") or {}) if g.get("rated") is not False else {}, g.get("line") or {}     # 12/5: no rating for a game with an FCS side
        lead = ""
        past = g.get("state") in ("in", "post")      # 12/5: a game under way or over is drawn with its kickoff numbers (build_cfb.apply_locks), so they read in the past tense
        if mk:
            fav = h if (mk.get("margin") or 0) >= 0 else a
            lead = (f'{"At kickoff the book had" if past else "The book has"} <b>{E(fav)} by {abs(mk.get("margin") or 0):g}</b>, {mk.get("total", 0):g} points in all: about {E(h)} {mk.get("home", 0):.0f}, {E(a)} {mk.get("away", 0):.0f}. ')
        if md:
            lead += f'BetSweep\'s rating {"said" if past else "says"} {E(h)} {md.get("home", 0):.0f}–{md.get("away", 0):.0f} {E(a)}. '
        lead += ('<b>The book leads here:</b> in a test on 751 games this season its spread was closer than the rating, so the gap is a question to ask (an injury, a quarterback, weather), not a bet by itself.' if md
                 else 'Our rating covers FBS teams only, so this game has the book\'s line alone.')
        def side(ab, t):
            last = "".join(f'<li><b>{E(x.get("ha", ""))} {E(x.get("opp", ""))}</b><small>{E(x.get("d", ""))[5:].replace("-", "/")}</small><span>{E(x.get("res", ""))} {x.get("pf", "")}–{x.get("pa", "")}</span></li>' for x in (t.get("last") or [])[:5])
            rk = lambda k: ordinal((t.get(k) or [None])[0]) if t.get(k) else "–"
            return (f'<div><h3>{badge(ab, col(ab))} {E(t.get("name") or ab)}</h3><p class="none" style="font-size:12.5px;margin:0 0 6px">{E(t.get("record") or "")}'
                    + (f' · #{t["rank"]}' if t.get("rank") else "") + f' · {E(t.get("streak") or "")} · {t.get("ppg", "–")} scored, {t.get("papg", "–")} allowed a game · offense {rk("off")}, defense {rk("def")}</p><ul>{last}</ul></div>')
        state = g.get("state"); s = g.get("score") or {}
        sa, sh = s.get("away", s.get(a, "")), s.get("home", s.get(h, ""))      # 12/5: the board keys a score "home"/"away" - finals had shown a bare dash
        mid = (f'{E(str(sa))}–{E(str(sh))}<small style="display:block">{E(g.get("detail") or "")}</small>' if state in ("in", "post") and s else
               f'<b>{E(L.get("details") or "–")}</b>{("O/U " + str(L.get("total"))) if L.get("total") else ""}')
        secs.append(f'<section class="spgame" id="{E(g["key"])}"><header><div class="sd">{badge(a, col(a))}<b>{E(ta.get("short") or ta.get("name") or a)}</b><small>{"Away" if not g.get("neutral") else "Neutral"}</small></div>'
                    f'<div class="mid">{mid}</div><div class="sd h">{badge(h, col(h))}<b>{E(th.get("short") or th.get("name") or h)}</b><small>{"Home" if not g.get("neutral") else "Neutral"}</small></div></header>'
                    f'<div class="meta"><span><b>{E(g.get("name") or "")}</b></span><span>{E(g.get("koct") or "")}</span><span>{E(g.get("venue") or "")}</span>' + (f'<span>{E(", ".join(g.get("tv") or []))}</span>' if g.get("tv") else "") + '</div>'
                    + (f'<div class="spbars"><div><b>{pct(mk.get("p_home"))}</b><small>{E(h)} win, by the book</small></div><div><b>{md.get("margin", 0):+.1f}</b><small>rating\'s {E(h)} margin</small></div><div><b>{md.get("total", 0):.0f}</b><small>rating\'s total</small></div></div>' if mk and md else "")
                    + f'<p class="read">{lead}</p><div class="cols">{side(a, ta)}{side(h, th)}</div></section>')
    chips = " ".join(f'<a href="#{E(g["key"])}">{E(g["away"])}·{E(g["home"])}</a>' for g in B["games"])
    return shell("cfb", "previews/", "Game previews", "College football's games on the board: the book's spread and total, BetSweep's rating beside it, each side's form and last five.",
                 '<p class="sppre"><b>Game lines only.</b> Tennessee does not allow bets on individual college athletes, so there are no player pages for college football.</p>' + "\n".join(secs), chips)


# Teaser finder for college football (roadmap item 9, 12/5). The NFL finder scores teased legs on the NFL's own history at the closing line;
# college had no line history, so it waited. sports/cfb/teaser_hist.json holds three seasons (2023-2025, 2,796 games with a book spread, a
# total and a final) tallied by the kind of move, the NFL page's kinds plus "big" for a double-digit line that passes neither 3 nor 7.
# What it says, before a single game: a college leg teased 6 points has won about 65%, the best kind (through both 3 and 7) 71%, and a
# two-leg teaser at -130 needs 75.2% a leg. The page lists this slate's legs with their kind's record and says plainly what clears.
CFB_TEASE = (6.0, 6.5, 7.0)
CFB_TEASE_PRICE = {6.0: -130, 6.5: -140, 7.0: -150}      # FanDuel's usual two-leg teaser prices, as on the NFL page
CFB_KIND_TXT = {"k2": "through 3 and 7", "k1": "through 3 or 7", "z": "favorite teased past zero", "k0": "through neither", "big": "a double-digit line", "tot": "a total"}
def cfb_tease_kind(lo, hi):
    if lo * hi < 0 or lo == 0 or hi == 0: return "z"
    a, b = sorted([abs(lo), abs(hi)])
    if a <= 3 <= b and a <= 7 <= b: return "k2"
    if a <= 3 <= b or a <= 7 <= b: return "k1"
    return "big" if abs(lo) >= 10 else "k0"


def c_teasers(B):
    try: H = json.load(open(os.path.join(HERE, "sports", "cfb", "teaser_hist.json"), encoding="utf-8"))
    except Exception: H = None
    if not H: return shell("cfb", "teasers/", "Teaser finder", "College spreads and totals teased 6, 6.5 and 7 points.", '<p class="sppre">The line history is not in this build.</p>')
    R = H["rec"]
    rate = lambda pts, k: (lambda w, l: (w / (w + l), w, l) if w + l >= 150 else (None, w, l))(*R[str(pts)][k][:2])
    T = B.get("teams") or {}
    nm = lambda ab: (T.get(ab) or {}).get("short") or (T.get(ab) or {}).get("name") or ab
    legs = []
    for g in B["games"]:
        L = g.get("line") or {}
        if g.get("state") != "pre" or L.get("spread") is None: continue
        sp, tl = float(L["spread"]), L.get("total")
        at = f'{nm(g["away"])} at {nm(g["home"])}' if not g.get("neutral") else f'{nm(g["away"])} vs {nm(g["home"])}'
        for pts in CFB_TEASE:
            for team, line in ((g["home"], sp), (g["away"], -sp)):
                k = cfb_tease_kind(line, line + pts); r = rate(pts, k)
                legs.append({"pts": pts, "g": g["key"], "t": f'{nm(team)} {line + pts:+g}', "from": f'{line:+g}', "k": k, "p": r[0], "w": r[1], "l": r[2], "at": at, "kick": g.get("koct") or ""})
            if tl is not None:
                r = rate(pts, "tot")
                for word, line in (("Over", tl - pts), ("Under", tl + pts)):
                    legs.append({"pts": pts, "g": g["key"], "t": f'{word} {line:g}', "from": f'{tl:g}', "k": "tot", "p": r[0], "w": r[1], "l": r[2], "at": at, "kick": g.get("koct") or ""})
    def need(price): be = (-price) / (-price + 100); return be ** 0.5
    secs = []
    for pts in CFB_TEASE:
        price = CFB_TEASE_PRICE[pts]; nd = need(price)
        best_k = max((k for k in CFB_KIND_TXT), key=lambda k: rate(pts, k)[0] or 0); bk = rate(pts, best_k)
        allw = sum(R[str(pts)][k][0] for k in CFB_KIND_TXT); alll = sum(R[str(pts)][k][1] for k in CFB_KIND_TXT)
        head = (f'<p class="read">At {price} a two-leg teaser needs each leg to win <b>{nd * 100:.1f}%</b>. In three seasons of college lines a leg teased {pts:g} points won '
                f'<b>{allw / (allw + alll) * 100:.1f}%</b> ({allw:,}&ndash;{alll:,}); the best kind, {CFB_KIND_TXT[best_k]}, won <b>{bk[0] * 100:.1f}%</b> ({bk[1]:,}&ndash;{bk[2]:,}). '
                + ("So no kind clears this price: two of the best kind cash about " + f'{bk[0] ** 2 * 100:.0f}% against the {(-price) / (-price + 100) * 100:.0f}% the price needs.' if bk[0] < nd else
                   f'Two of that kind clear it.') + '</p>')
        mine = sorted((l for l in legs if l["pts"] == pts), key=lambda l: (-(l["p"] or 0), l["kick"]))
        rows = "".join(f'<tr><td><b>{E(l["t"])}</b><small class="g">{E(l["at"])} · {E(l["kick"])} · from {E(l["from"])}</small></td>'
                       f'<td class="r"><b>{(l["p"] or 0) * 100:.0f}%</b><small>{l["w"]:,}&ndash;{l["l"]:,}</small><small>{E(CFB_KIND_TXT[l["k"]])}</small></td></tr>' for l in mine[:16])
        pair = ""
        top = [l for l in mine if l["p"]]
        if len({l["g"] for l in top}) >= 2:
            a = top[0]; b = next(l for l in top if l["g"] != a["g"]); j = a["p"] * b["p"]
            pair = (f'<p class="read">The likeliest pair from two games: <b>{E(a["t"])}</b> and <b>{E(b["t"])}</b>, about <b>{j * 100:.0f}%</b> to cash by history, '
                    f'{"above" if j >= (-price) / (-price + 100) else "below"} the {(-price) / (-price + 100) * 100:.0f}% {price} needs.</p>')
        secs.append(f'<section class="card cfbt" id="t{int(pts * 10)}"><h2 class="brush">{pts:g} points</h2>{head}{pair}'
                    + (f'<table class="sptbl"><thead><tr><th>Teased leg</th><th class="r">Legs like it won</th></tr></thead><tbody>{rows}</tbody></table>' if rows else
                       '<p class="none">No college game on the board has a line yet.</p>') + '</section>')
    chips = " ".join(f'<a href="#t{int(p * 10)}">{p:g} pts</a>' for p in CFB_TEASE)
    intro = (f'<p class="sppre"><b>How to read it.</b> Each leg shows how legs like it did in {H["seasons"][0]}&ndash;{H["seasons"][-1]} ({H["games"]:,} games with a book spread, '
             'a total and a final), grouped by what the move does: through 3 and 7, through one of them, a favorite teased into an underdog, a double-digit line, or a total. '
             'College margins spread wider than the NFL\'s and land on 3 and 7 less often, which is why the NFL\'s classic teaser does much less here. '
             'Lines are the book ESPN names (DraftKings). History, not a promise.</p>')
    return shell("cfb", "teasers/", "Teaser finder", "College spreads and totals teased 6, 6.5 and 7 points, scored on three seasons of college lines: what each kind of leg has won and whether any clears the price.",
                 intro + "\n".join(secs), chips, css=CFBT_CSS)


CFBT_CSS = (".cfbt{padding:6px 14px 12px;margin:0 0 14px} .cfbt h2.brush{margin:8px 0 2px;font-size:22px} .cfbt .read{margin:8px 0 10px;font-size:14.5px;line-height:1.5}"
            " .cfbt .sptbl{margin:4px 0 0} @media (max-width:560px){ .cfbt .sptbl td,.cfbt .sptbl th{padding-left:4px;padding-right:4px} }")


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
        G = [{"id": m.get("espn") or m["id"], "b": m["id"], "a": m["away"], "h": m["home"], "ko": m.get("ko"), "t": m.get("koct"), "xg": m.get("xg")} for m in B.get("matches") or []]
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
            f'<div class="spmine" id="spmine" hidden></div><div class="splive" id="splive" data-sp="{E(sport)}">{shell_rows}</div><script>window.__SPL = {data};</script>')
    return shell(sport, "live/", "Live", f"{NAME[sport]} live: scores from ESPN against BetSweep's model, refreshed every 30 seconds.", body, js=LIVE_JS)


FILTER_JS = r"""(function(){
  var l = document.getElementById('spl'); if(!l) return; var g = '', s = '', none = document.getElementById('spnone');
  try { var q = new URLSearchParams(location.search); g = q.get('g') || ''; s = q.get('s') || ''; } catch(e){}
  function row(id, a){ var r = document.getElementById(id); if(!r) return null; if(!r.querySelector('[' + a + '="' + (a === 'data-g' ? g : s) + '"]')){ if(a === 'data-g') g = ''; else s = ''; } return r; }
  var rg = row('spg', 'data-g'), rs = row('sps', 'data-s');
  // a game with nothing on this page gets no chip (owner 12/1: "Are there some games that just don't have trends?" - the round after next has none yet: a player's cards are for his next match)
  if(rg){ var has = {}; [].forEach.call(l.querySelectorAll('.play'), function(c){ has[c.getAttribute('data-g') || ''] = 1; });
    [].forEach.call(rg.children, function(b){ var v = b.getAttribute('data-g') || ''; if(v && !has[v]){ b.hidden = true; if(g === v) g = ''; } }); }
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
      var R = ((window.__RD || {})[p.opp] || {})[p.role];
      if(R && R.length) h += '<div><h4>Last ' + R.length + ' ' + E(p.role) + 's to start against ' + E(p.opp) + '</h4><table><tr><th>Player</th><th>Min</th><th>G</th><th>A</th><th>Sh</th><th>SoT</th></tr>'
        + R.map(function(r){ return '<tr><td>' + E(r[0]) + ' <small>' + E(r[1]) + ' ' + E(r[2]) + '</small></td><td>' + r[3] + '</td><td>' + r[4] + '</td><td>' + r[5] + '</td><td>' + r[6] + '</td><td>' + r[7] + '</td></tr>'; }).join('') + '</table></div>';
      var C = (window.__CX || {})[p.id + '|' + p.match];
      if(C){ var GW = {DEF: 'defenders', MID: 'midfielders', FWD: 'forwards'}, t2 = '';
        if(C.grp) t2 += '<tr><td>' + E(p.opp) + ' against ' + GW[C.grp[0]] + ', last ' + C.grp[5] + '</td><td>' + C.grp[1].toFixed(1) + ' shots a starter <small>(league ' + C.grp[2].toFixed(1) + ')</small></td></tr>';
        if(C.sim) t2 += '<tr><td>Against defences like ' + E(p.opp) + '\'s <small>(' + E(C.sim[6].join(', ')) + ')</small></td><td>' + C.sim[2].toFixed(1) + ' shots per 90 <small>(season ' + C.sim[3].toFixed(1) + ')</small></td></tr>';
        t2 += '<tr><td>Earlier against ' + E(p.opp) + '</td><td>' + (C.h2h ? C.h2h.map(function(x){ return x[0] + ': ' + x[4] + ' sh, ' + x[2] + ' g, ' + x[3] + ' a'; }).join('; ') : 'First meeting') + '</td></tr>';
        if(C.rest) t2 += '<tr><td>Days since last league match</td><td>' + E(p.team) + ' ' + C.rest[0] + ', ' + E(p.opp) + ' ' + C.rest[1] + '</td></tr>';
        h += '<div><h4>More on this matchup</h4><table>' + t2 + '</table><p style="font-size:12px;margin:6px 0 0">Shown for your read: each was tested and does not move his numbers.</p></div>'; }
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
  /* ---- your saved slips, as the games stand (12/1; sport_slip.py keep() writes them to this device's bs_xslips) ----
     A slip with a leg in this sport is listed above the games. A leg here is read from the same ESPN data the page already draws; a leg from
     another sport shows its result once My BetSweep has graded it. Nothing is written back: My BetSweep does the grading of record. */
  var SP = host.getAttribute('data-sp'), LV = {g: {}, p: {}, sum: {}, asked: {}}, TAGS = {nfl: 'NFL', nba: 'NBA', cfb: 'CFB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS'}, BID = {};
  D.g.forEach(function(g){ BID[g.b || g.id] = g.id; });
  function mineOpen(){ try { var a = JSON.parse(localStorage.getItem('bs_xslips') || '[]'); return (Array.isArray(a) ? a : []).filter(function(s){ var L = s.legs || []; return L.some(function(l){ return l.sp === SP; }) && !L.every(function(l){ return l.r; }); }); } catch(e){ return []; } }
  function nm(a, b){ a = String(a || '').toLowerCase(); b = String(b || '').toLowerCase(); return !!a && !!b && (a === b || a.split(' ').pop() === b.split(' ').pop()); }
  function judge(l){
    if(l.r) return {s: l.r === 'HIT' ? 'hit' : l.r === 'MISS' ? 'miss' : 'void', t: l.a || ''};
    if(l.sp !== SP) return {s: 'other', t: 'graded on My BetSweep after its game'};
    var id = String(l.id).split('|'), eid = BID[l.g], g = LV.g[eid]; if(!g || g.st === 'pre') return {s: 'pre', t: 'not started'};
    var fin = g.st === 'post', v, n, r;
    if(D.k === 'nba'){ r = LV.p[id[0] + '|' + eid]; n = +id[2]; if(!r) return fin ? {s: 'void', t: 'did not play'} : {s: 'live', t: g.d};
      v = r[id[1]] || 0; return v >= n ? {s: 'hit', t: v + ' so far'} : fin ? {s: 'miss', t: 'finished on ' + v} : {s: 'live', t: v + ' of ' + n + ' · ' + g.d}; }
    if(D.k === 'cfb'){ var m = /([+-]?\d+(?:\.\d+)?)\s*$/.exec(l.n || ''), x = m ? parseFloat(m[1]) : null, k = id[1];
      var d = k === 'hm' ? g.hs - g.as : k === 'am' ? g.as - g.hs : x == null ? null : k === 'hs' ? g.hs + x - g.as : k === 'as' ? g.as + x - g.hs : k === 'o' ? g.hs + g.as - x : x - g.hs - g.as;
      if(d == null) return {s: 'live', t: g.sc + ' · ' + g.d}; if(fin) return {s: d > 0 ? 'hit' : d < 0 ? 'miss' : 'void', t: g.sc}; if(k === 'o' && d > 0) return {s: 'hit', t: g.sc};
      return {s: 'live', t: g.sc + ' · ' + (d > 0 ? 'ahead' : d < 0 ? 'behind' : 'level') + (d ? ' by ' + Math.abs(d) : '') + ' · ' + g.d}; }
    if(id.length >= 4){ var st = id[2], rows = LV.sum[eid]; n = /^(goal|assist|ga)$/.test(st) ? 1 : +id[3];
      r = rows ? rows.filter(function(p){ return p.id === id[0]; })[0] || rows.filter(function(p){ return nm(p.n, l.n); })[0] : null;
      if(st === 'goal' && !r) return (g.gl || []).some(function(x){ return nm(x, l.n); }) ? {s: 'hit', t: 'scored'} : {s: 'live', t: fin ? 'full time: graded on My BetSweep' : 'not yet · ' + g.d};
      if(!r) return {s: 'live', t: fin ? 'full time: graded on My BetSweep' : g.d};
      v = st === 'goal' ? r.g : st === 'assist' ? r.a : st === 'ga' ? r.g + r.a : st === 'shots' ? r.sh : r.sot;
      return v >= n ? {s: 'hit', t: v + ' so far'} : fin ? {s: 'miss', t: 'finished on ' + v} : {s: 'live', t: v + ' of ' + n + ' · ' + g.d}; }
    var lab = id.slice(1).join('|'), ok = lab === 'Draw' ? g.hs === g.as : lab === 'Both teams to score' ? g.hs > 0 && g.as > 0 : lab === g.H + ' to win' ? g.hs > g.as : lab === g.A + ' to win' ? g.as > g.hs
      : lab === g.H + ' or draw' ? g.hs >= g.as : lab === g.A + ' or draw' ? g.as >= g.hs : null;
    if(ok == null) return {s: 'live', t: g.sc + ' · ' + g.d}; if(fin) return {s: ok ? 'hit' : 'miss', t: g.sc}; if(lab === 'Both teams to score' && ok) return {s: 'hit', t: g.sc};
    return {s: 'live', t: g.sc + ' · as it stands ' + (ok ? 'yes' : 'no') + ' · ' + g.d}; }
  function mine(){ var el = document.getElementById('spmine'); if(!el) return; var S = mineOpen(); if(!S.length){ el.hidden = true; el.innerHTML = ''; return; }
    el.hidden = false; el.innerHTML = '<h2>Your slips <small>saved slips with a leg here, as the games stand</small></h2>' + S.slice().reverse().map(function(s){ var J = (s.legs || []).map(function(l){ return [l, judge(l)]; });
      var res = J.some(function(x){ return x[1].s === 'miss'; }) ? 'l' : J.every(function(x){ return x[1].s === 'hit' || x[1].s === 'void'; }) ? 'w' : '';
      return '<div class="ms ' + res + '"><b>' + E(s.name || 'Slip') + '</b><span>' + (res === 'l' ? 'Lost' : res === 'w' ? 'Every leg in' : J.filter(function(x){ return x[1].s === 'hit'; }).length + ' of ' + J.length + ' in') + '</span><ul>'
        + J.map(function(x){ var l = x[0], j = x[1]; return '<li class="' + j.s + '"><i>' + (j.s === 'hit' ? '\u2713' : j.s === 'miss' ? '\u2715' : j.s === 'void' ? 'void' : j.s === 'live' ? '\u25cf' : '\u2026') + '</i><span><em>' + E(TAGS[l.sp] || '') + '</em> ' + E(l.n) + ' <u>' + E(l.l || '') + '</u><small>' + E(j.t) + '</small></span></li>'; }).join('')
        + '</ul></div>'; }).join('') + '<p class="more">Graded for the record on <a href="/me/#xslips">My BetSweep</a> once each game is final.</p>'; }
  function soccerSum(eid){ fetch(base + 'summary?event=' + eid).then(function(r){ return r.json(); }).then(function(j){ var rows = [];
      (j.rosters || []).forEach(function(t){ (t.roster || []).forEach(function(p){ if(!p.starter && !p.subbedIn) return; var st = {}; (p.stats || []).forEach(function(x){ st[x.name] = +x.value || 0; });
        rows.push({id: String((p.athlete || {}).id), n: (p.athlete || {}).displayName || '', g: st.totalGoals || 0, a: st.goalAssists || 0, sh: st.totalShots || 0, sot: st.shotsOnTarget || 0}); }); });
      if(rows.length){ LV.sum[eid] = rows; mine(); } }).catch(function(){}); }
  window.addEventListener('storage', function(e){ if(e.key === 'bs_xslips') mine(); });
  function ds(){ var s = {}; D.g.forEach(function(g){ if(g.ko){ var d = new Date(g.ko); if(!isNaN(d)) s[d.toISOString().slice(0, 10).replace(/-/g, '')] = 1; } }); return Object.keys(s); }
  function ev(e){ var c = (e.competitions || [])[0] || {}, t = {}; (c.competitors || []).forEach(function(x){ t[x.homeAway] = x; }); return {c: c, h: t.home || {}, a: t.away || {}, st: (e.status || {}).type || {}}; }
  function nbaBox(id, sec){ fetch(base + 'summary?event=' + id).then(function(r){ return r.json(); }).then(function(j){
      var rows = []; ((j.boxscore || {}).players || []).forEach(function(tm){ var st = (tm.statistics || [])[0] || {}, L = st.labels || st.names || [];
        var ix = function(n){ return L.indexOf(n); };
        (st.athletes || []).forEach(function(a){ if(!a.stats || !a.stats.length) return; var s = a.stats, th = String(s[ix('3PT')] || '0-0').split('-')[0];
          LV.p[(a.athlete || {}).id + '|' + id] = {pts: +s[ix('PTS')] || 0, reb: +s[ix('REB')] || 0, ast: +s[ix('AST')] || 0, fg3: +th || 0};
          var p = D.p[(a.athlete || {}).id]; if(!p) return;
          rows.push([p, +s[ix('PTS')] || 0, +s[ix('REB')] || 0, +s[ix('AST')] || 0, +th || 0, s[ix('MIN')] || '0']); }); });
      rows.sort(function(x, y){ return y[0][2] - x[0][2]; });
      var h = '<div class="bx"><h3>Against the projection · pts / reb / ast / 3s</h3><ul>' + rows.slice(0, 10).map(function(r){ var p = r[0];
        return '<li class="' + (r[1] >= p[2] ? 'hit' : '') + '"><b>' + E(p[0]) + '</b><small>' + E(p[1]) + ' · ' + E(r[5]) + ' min</small><span>' + r[1] + '/' + r[2] + '/' + r[3] + '/' + r[4] + '<em>proj ' + p[2] + '/' + p[3] + '/' + p[4] + '/' + p[5] + '</em></span></li>'; }).join('') + '</ul></div>';
      box[id] = h; var b = sec.querySelector('.bx'); if(b) b.outerHTML = h; else sec.insertAdjacentHTML('beforeend', h); mine(); }).catch(function(){}); }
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
      var gl = []; ((x.c || {}).details || []).forEach(function(dd){ if(dd.scoringPlay || /goal/i.test(((dd.type || {}).text) || '')) (dd.athletesInvolved || []).slice(0, 1).forEach(function(a){ if(!/own goal/i.test(((dd.type || {}).text) || '')) gl.push(a.displayName || ''); }); });
      LV.g[g.id] = {st: st, hs: +x.h.score || 0, as: +x.a.score || 0, H: g.h, A: g.a, d: x.st.shortDetail || '', sc: g.h + ' ' + (+x.h.score || 0) + '\u2013' + (+x.a.score || 0) + ' ' + g.a, gl: gl};
      if(D.k === 'soccer' && st !== 'pre' && (st === 'in' || !LV.sum[g.id]) && mineOpen().some(function(s){ return (s.legs || []).some(function(l){ return l.sp === SP && !l.r && BID[l.g] === g.id && String(l.id).split('|').length >= 4; }); })) soccerSum(g.id);
      if(st !== 'pre'){ if(D.k === 'nba'){ if(st === 'in' || !box[g.id]) nbaBox(g.id, sec); } else if(D.k === 'soccer') soccerBox(g, x, sec); else cfbBox(g, x, sec); } });
    mine(); clearTimeout(timer); timer = setTimeout(tick, live ? 30000 : 300000); }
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


def nba_mu(B, p, s):
    """A player's matchup in one stat, as the boards show it since 12/2 (owner: "that teams position stats ranking vs opponent defensive
    ranking against that positions stats"): (position, its plural, his team's row at the position [rank, per game, rank last ten],
    what the other side allows the position [rank, per game, rank last ten]). A board from before 12/2 has only the older row - the
    opponent's defense against guards / forwards / centers, per minute - and no row for his own team: (group, plural, None, [rank, ...])."""
    import build_nba as N
    T = B.get("teams") or {}; opp = (T.get(p["team"]) or {}).get("opp") or p.get("opp")
    k = N.mu_key(B, p); a, b = N.mu_pair(B, p["team"], opp, k, s) if k else (None, None)
    if a: return k, N.mu_plural(B, k), a, b
    r = (((T.get(p["team"]) or {}).get("opp_def") or {}).get(p.get("grp")) or {}).get(s)
    return (p.get("grp"), GRPN.get(p.get("grp"), "his position"), None, r) if r else (None, None, None, None)


def nba_mismatch(B):
    N, col, G = nba_ctx(B)
    soft, tough = [], []
    for p in B["players"]:
        if p.get("status") in ("Out", "Doubtful") or (p.get("min") or 0) < 20: continue
        for s, word, lab in NSTAT:
            k, pl, own, alw = nba_mu(B, p, s); r = alw[0] if alw else None
            ln = rung_near(p, s)
            if not r or not ln or (p["proj"].get(s) or 0) < FLOOR[s] * 0.6: continue
            x = (r, p, s, word, ln, k, pl, own, alw)
            if r <= 4: soft.append(x)
            elif r >= 27: tough.append(x)
    import build_nba as N_
    def cards(xs, good):
        out = []
        for r, p, s, word, ln, k, pl, own, alw in xs:
            bars, _ = h5([q[NIDX[s]] for q in p.get("recent") or []], ln[0], [f"{q[0]} {q[1]}" for q in p.get("recent") or []], f"{ln[0]}+")
            why = (f'<p class="why"><b>{E(p.get("opp"))} ranks #{r} of 30</b> in {word} allowed to {E(pl)} '
                   f'({"the most" if good else "the fewest"} is #{"1" if good else "30"})'
                   + (f'; {E(p["team"])}\'s own {E(pl)} rank #{own[0]} in {word}' + (f' - though {E(N_.miss_words(p["team"], N_.mu_miss(B, p["team"], k)))}' if N_.mu_miss(B, p["team"], k) else "") if own else "")
                   + f'. Projection {p["proj"][s]:.1f}; season {p["avg"][s]:.1f}.</p>')
            tag = f'{p["team"]} {k} #{own[0]} vs {p.get("opp")} #{r}' if own else f"#{r} vs {k}"
            out.append(card(E(p["name"]), nba_sub(p, G, col), f'{ln[0]}+ {word}', ln[1], bars, tag, extra=why, attrs=f' data-g="{E(p.get("game"))}" data-s="{s}"'))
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
             ("Proof", "In tests it is 2 to 3% closer than a player's season average on points, rebounds and assists once the season is a month old, and about 11% closer in the opening weeks, when a season average rests on a handful of games. Those tests know who sat out that night; the live board does not know a late scratch, and its lead has been smaller. Live is the real exam: every game is locked at tip and graded against the box score, and the running number is on the Season and Receipts pages, whatever it says.")]),
    "soccer": ("How the soccer model works",
               [("Attack and defence", "Each club's attack and defence, solved together so a hard schedule is not mistaken for a bad team, on a blend of expected goals and goals. Home and away count."),
                ("Every scoreline", "Each side's expected goals give the chance of every score, and from those: home, draw, away, totals and both teams to score."),
                ("Players", "Minutes when he starts, times his goals, assists and shots per 90 (pulled toward a prior when he has few minutes), times what this opponent allows. In the Premier League a player new to the league is cut 15%: the backtest showed he was rated too high."),
                ("Form", "His last eight appearances nudge his numbers up or down against his season rate. Tested on two seasons and kept because both agreed; the gain is small."),
                ("Tested and left out", "Defence by position group and by exact role, head-to-head earlier in the season, short rest and similar-defence weighting were each tested on 12/1 and did not make the numbers closer, so none of them moves a number. All five are still shown: the exact-role last five on a player's card, and the other four under \"More on this matchup\" on his card and in his row on All players, for you to judge."),
                ("Score or assist, double chance", "Score-or-assist is one minus the chance of neither; double chance is two of the three results added. Both were checked against two seasons of results before they went on the page."),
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


# ============================================================ batch 3 (owner 12/1 9:39 AM): Season, Missed by one, Hunches
# Season and Missed by one read the graded history the feeds-sports job keeps (record.json, locks/<day>.json, graded-*.json on the
# feeds-sports branch, reached through the site clone like build_nba.py's board): every game locked before it starts, graded after.
FEED_DIR = {"nba": "nba", "cfb": "cfb", "epl": "epl", "bundesliga": "bun", "laliga": "lal", "seriea": "sea", "mls": "mls"}
CLONE = None


def feed_ls(sport, sub=""):
    import subprocess
    if not CLONE: return []
    r = subprocess.run(["git", "-C", CLONE, "ls-tree", "--name-only", "origin/feeds-sports", f"{FEED_DIR[sport]}/{sub}"], capture_output=True, text=True)
    return [x for x in r.stdout.split("\n") if x.strip()] if r.returncode == 0 else []


def feed_json(path):
    import subprocess
    if not CLONE: return None
    r = subprocess.run(["git", "-C", CLONE, "show", f"origin/feeds-sports:{path}"], capture_output=True)
    try: return json.loads(r.stdout) if r.returncode == 0 else None
    except Exception: return None


def fd_said(sport):
    """12/5: the Premier League's player legs graded against FanDuel's saved prices (sports/epl/fd_grade.py; build_epl puts its totals in
    out/epl_record.json as "fd"). One plain sentence on how the legs the model rated above FanDuel's price have done, for the pages that
    show a price beside the model - or '' while nothing is graded. Before this the pages said nothing had been graded, which stopped being
    true when the first matches were (12/2)."""
    fd = (record_of(sport) or {}).get("fd") or {}
    a = (fd.get("total") or {}).get("all") or {}
    if not a.get("legs"): return ""
    nm = len(fd.get("matches") or {}); u = float(a.get("liked_units") or 0); n = a.get("liked") or 0
    return (f'Graded so far ({nm} {"match" if nm == 1 else "matches"}): the model rated {n:,} of {a["legs"]:,} FanDuel-priced player legs above the price; '
            f'{a.get("liked_hit", 0)} hit, and a unit on each would have {"won" if u >= 0 else "lost"} {abs(u):.1f} units.')


def record_of(sport):
    p = os.path.join(OUT, f"{sport}_record.json")
    if os.path.exists(p):
        try: return json.load(open(p))
        except Exception: pass
    return feed_json(f"{FEED_DIR[sport]}/record.json")


def cal_table(rows, label):
    """record.json's calibration: [n, hits, expected] per bucket of stated chance (under 20, 20-40, 40-60, 60-80, 80+)"""
    names = ("Under 20%", "20–40%", "40–60%", "60–80%", "80% and up")
    tr = ""
    for nm, r in zip(names, rows or []):
        n, hit, exp = (r + [0, 0, 0])[:3]
        if not n: continue
        said, got = exp / n, hit / n
        tr += f'<tr><td>{nm}</td><td>{n:,}</td><td>{said * 100:.0f}%</td><td><b>{got * 100:.0f}%</b></td><td>{(got - said) * 100:+.0f}</td></tr>'
    return (f'<h2 class="sph2">{E(label)} <small>said against happened</small></h2><div class="spcard"><table class="sptbl"><thead><tr><th>Model said</th><th>Lines</th><th>Said</th><th>Happened</th><th>Gap</th></tr></thead><tbody>{tr}</tbody></table></div>') if tr else ""


def spark(vals, labels, fmt="{:+.1f}%", good_up=True):
    """bars, one per night or round: how much closer than the plain average the model was (+ is better)"""
    if not vals: return ""
    top = max(abs(v) for v in vals) or 1; w = 100 / len(vals)
    bars = "".join(f'<rect x="{i * w + w * .15:.2f}" y="{50 - max(v, 0) / top * 46:.2f}" width="{w * .7:.2f}" height="{abs(v) / top * 46:.2f}" rx="1" fill="{"var(--good)" if (v >= 0) == good_up else "var(--bad)"}"><title>{E(lb)}: {fmt.format(v)}</title></rect>'
                   for i, (v, lb) in enumerate(zip(vals, labels)))
    return (f'<div class="spcard" style="padding:12px"><svg viewBox="0 0 100 100" preserveAspectRatio="none" style="width:100%;height:150px" role="img" aria-label="by night: {E(", ".join(fmt.format(v) for v in vals))}">'
            f'<line x1="0" x2="100" y1="50" y2="50" stroke="var(--line)" stroke-width=".4"/>{bars}</svg>'
            f'<p class="none" style="font-size:12px;margin:6px 0 0">{E(labels[0])} to {E(labels[-1])}. Above the line: the model was closer than the plain average.</p></div>')


def season(sport, B):
    kind = KIND[sport]; R = record_of(sport)
    if not R or not (R.get("nights") or R.get("rounds")):
        body = '<p class="sppre">Grading starts with the first game locked on this board. Every game is locked before it starts and graded against the result; the season shows here after the first one.</p>'
        return shell(sport, "season/", "Season", f"The {NAME[sport]} model's season: how close it has been, game by game, and whether its chances come true.", body)
    T = R.get("total") or {}
    if kind == "nba":
        rows = [n for n in R.get("nights") or [] if n.get("stats")]
        pts = [(n["stats"]["pts"]["base"] - n["stats"]["pts"]["model"]) / max(1, n["stats"]["pts"]["base"]) * 100 for n in rows]
        labs = [fmt_ct(str(n.get("day")) + "T18:00:00+00:00", "%-m/%-d") for n in rows]
        st = T.get("stats") or {}
        cells = "".join(f'<div><b>{(st[s]["base"] - st[s]["model"]) / max(1, st[s]["base"]) * 100:+.1f}%</b><small>{lab}<br>closer than his average</small></div>' for s, _, lab in NSTAT if s in st)
        body = (f'<p class="sppre"><b>{T.get("games", 0)} games, {T.get("players", 0):,} player lines</b> graded since {E(R.get("since") or "the start")}. '
                'Each number is how much smaller the model\'s miss was than a player\'s season average, summed over every player. Positive means the model was closer.</p>'
                f'<div class="spcard" style="padding:0"><div class="spbars" style="grid-template-columns:repeat(4,1fr);border-top:0">{cells}</div></div>'
                f'<h2 class="sph2">Night by night <small>points, closer than his average</small></h2>{spark(pts, labs)}'
                + "".join(cal_table((T.get("cal") or {}).get(s), f"{lab} lines") for s, _, lab in NSTAT))
    else:
        rows = R.get("rounds") or []
        vals = [((r.get("res") or {}).get("base", 0) - (r.get("res") or {}).get("brier", 0)) / max(1e-9, (r.get("res") or {}).get("base", 1)) * 100 for r in rows if (r.get("res") or {}).get("n")]
        labs = [str(r.get("gw") or r.get("round") or i + 1) for i, r in enumerate(rows) if (r.get("res") or {}).get("n")]
        res = T.get("res") or {}; pl = T.get("pl") or {}; g = pl.get("goal") or {}
        cells = (f'<div><b>{res.get("top", 0)}/{res.get("n", 0)}</b><small>results called<br>(the likeliest one)</small></div>'
                 f'<div><b>{(res.get("base", 0) - res.get("brier", 0)) / max(1e-9, res.get("base", 1)) * 100:+.1f}%</b><small>result accuracy<br>vs the plain baseline</small></div>'
                 f'<div><b>{g.get("hit", 0)} / {g.get("exp", 0):.0f}</b><small>scorers: scored /<br>the model expected</small></div>')
        body = (f'<p class="sppre"><b>{T.get("matches", 0)} matches</b> graded. The result score is the Brier score (lower is better) against a baseline of each club\'s plain averages; '
                'positive means the model\'s chances were sharper. Scorers: how many of the players it rated scored, against how many it expected.</p>'
                f'<div class="spcard" style="padding:0"><div class="spbars" style="border-top:0">{cells}</div></div>'
                f'<h2 class="sph2">Round by round <small>result accuracy vs the baseline</small></h2>{spark(vals, labs)}'
                + cal_table(T.get("cal"), "Match results") + cal_table((pl.get("cal") or {}).get("goal"), "Anytime scorers") + cal_table((pl.get("cal") or {}).get("assist"), "Anytime assists"))
    return shell(sport, "season/", "Season", f"The {NAME[sport]} model's season so far: how close it has been, game by game, and whether the chances it gave came true.", body)


def badbeats(sport, B):
    """Missed by one: lines the model gave 60%+ that came up one short (a point, a rebound, a three; a shot, a shot on target)"""
    kind = KIND[sport]; fd = FEED_DIR[sport]; near = []
    graded = sorted(feed_ls(sport, "")) if CLONE else []
    gfiles = [f for f in graded if os.path.basename(f).startswith("graded-")][-4:]
    locks = {}
    for f in sorted(feed_ls(sport, "locks/"))[-8:]:
        L = feed_json(f) or {}
        for gid, g in (L.get("games") or L.get("matches") or {}).items():
            for p in g.get("players") or []: locks[(str(gid), str(p.get("id")))] = p
    for f in gfiles:
        G = feed_json(f) or {}
        for gid, g in (G.get("games") or G.get("matches") or {}).items():
            gk = g.get("key", "")
            for r in g.get("rows") or []:
                L = locks.get((str(gid), str(r.get("id"))))
                if not L: continue
                if kind == "nba":
                    for s, word, _ in NSTAT:
                        act = (r.get(s) or [None, None, None])[-1]
                        if act is None: continue
                        for ln, ch in (L.get("ladder") or {}).get(s) or []:
                            if ch >= 0.6 and act == ln - 1: near.append((ch, r["name"], r.get("team"), f"{ln}+ {word}", act, gk, fmt_ct(str(G.get("day")) + "T18:00:00+00:00", "%-m/%-d") or ""))
                else:
                    got = r.get("got") or {}
                    for s, k, word in (("shots", "sh", "shots"), ("sot", "sot", "shots on target")):
                        act = got.get(k)
                        if act is None: continue
                        for ln, ch in (L.get("ladder") or {}).get(s) or []:
                            if ch >= 0.6 and act == ln - 1: near.append((ch, r["name"], r.get("team"), f"{ln}+ {word}", act, gk, f"round {G.get('gw', '')}"))
    near.sort(key=lambda x: -x[0])
    rows = "".join(f'<tr><td><b>{E(n)}</b><small>{E(t)} · {E(gk)} · {E(when)}</small></td><td>{E(line)}</td><td>{ch * 100:.0f}%</td><td><b>{act:g}</b></td></tr>' for ch, n, t, line, act, gk, when in near[:60])
    unit = "a point, a rebound, an assist or a three" if kind == "nba" else "a shot or a shot on target"
    body = (f'<p class="sppre">Lines the model gave <b>60% or more</b> that came up exactly one short: {unit}. From the last few graded {"nights" if kind == "nba" else "rounds"}, '
            'every number locked before the game. A near miss is not a good bet that lost, or a bad one; it is the cost of a short line.</p>'
            + (f'<div class="spcard"><table class="sptbl"><thead><tr><th>Player</th><th>Line</th><th>Model</th><th>Got</th></tr></thead><tbody>{rows}</tbody></table></div>' if rows
               else '<p class="none">No graded line missed by one yet.</p>'))
    return shell(sport, "badbeats/", "Missed by one", f"{NAME[sport]} near misses: lines the model liked at 60%+ that fell one short, from the last graded games.", body)


def hunches(sport, B):
    """three signals on one leg: the model likes it, he has been doing it lately, and the matchup does not fight it"""
    kind = KIND[sport]; cards = []
    if kind == "nba":
        N, col, G = nba_ctx(B)
        for l in nba_legs(B):
            if not (0.6 <= l["ch"] <= 0.9) or len(l["vals"]) < 5: continue
            hits = sum(1 for v in l["vals"] if v >= l["ln"])
            k, pl, own, alw = nba_mu(B, l["p"], l["s"]); r = alw[0] if alw else None      # 12/2: by his own position where the board has it
            if hits < 4 or (r and r >= 24): continue
            score = l["ch"] + hits * 0.03 + (0.05 if r and r <= 10 else 0)
            bars, _ = h5(l["vals"], l["ln"], l["lab"], f'{l["ln"]}+')
            why = f'<p class="why"><b>All three agree:</b> model {pct(l["ch"])}, {hits} of his last 5, and {E(l["p"].get("opp"))} ranks #{r or "–"} of 30 against {E(pl or "his position")} in {l["word"]}.</p>'
            cards.append((score, l["p"]["id"], card(E(l["p"]["name"]), nba_sub(l["p"], G, col), f'{l["ln"]}+ {l["word"]}', l["ch"], bars, "Three signals", extra=why, attrs=f' data-g="{E(l["p"].get("game"))}"')))
        chips = "".join(f'<button type="button" data-g="{E(g["id"])}">{E(g["away"])} @ {E(g["home"])}</button>' for g in B["games"])
    else:
        T, col, M = s_ctx(B); n = B.get("n_clubs") or 20
        for l in s_legs(B):
            if l["s"] not in ("shots", "sot") or not (0.6 <= l["ch"] <= 0.9) or len(l["vals"]) < 5: continue
            hits = sum(1 for v in l["vals"] if v >= l["ln"])
            o = T.get(l["p"].get("opp")) or {}; d = (o.get("def") or [None])[0]; d = n + 1 - d if d else None
            if hits < 4 or (d and d > n * 0.7): continue
            score = l["ch"] + hits * 0.03 + (0.05 if d and d <= n * 0.3 else 0)
            bars, _ = h5(l["vals"], l["ln"], l["lab"], f'{l["ln"]}+')
            why = f'<p class="why"><b>All three agree:</b> model {pct(l["ch"])}, {hits} of his last 5, and {E(l["p"].get("opp"))}\'s defence ranks #{d or "–"} of {n} (#1 allows the most).</p>' + role_line(sport, B, l["p"])
            cards.append((score, l["p"]["id"], card(E(s_name(l["p"])), s_sub(l["p"], T, col, M), l["word"], l["ch"], bars, "Three signals", extra=why, attrs=f' data-g="{E(l["p"].get("match"))}"')))
        chips = "".join(f'<button type="button" data-g="{E(m["id"])}">{E(m["home"])} v {E(m["away"])}</button>' for m in s_matches(B))
    seen, keep = set(), []
    for sc, pid, c in sorted(cards, key=lambda x: -x[0]):
        if pid in seen: continue
        seen.add(pid); keep.append(c)
    body = ('<p class="sppre">A hunch the numbers back: legs where three separate signals point the same way. The model gives it 60% or more, he has reached it in 4 or 5 of his last 5, '
            'and the opponent is not one of the hardest at stopping it. One per player. Still a chance, not an edge, until prices are saved.</p>'
            f'<div class="spf" id="spg"><button type="button" data-g="" class="on">All games</button>{chips}</div><div class="plays" id="spl">{"".join(keep[:30])}</div><p class="none" id="spnone" hidden>Nothing lines up in that game.</p>')
    return shell(sport, "hunches/", "Hunches", f"{NAME[sport]} legs where the model, the recent streak and the matchup all agree.", body, js=FILTER_JS)


# ============================================================ batch 4 (owner 12/1 9:39 AM): Fantasy, Last Man Standing, Beat the model, Builder
FPL_G = {"GK": 6, "DEF": 6, "MID": 5, "FWD": 4}; FPL_CS = {"GK": 4, "DEF": 4, "MID": 1, "FWD": 0}
NBA_DK = {"pts": 1.0, "reb": 1.25, "ast": 1.5, "fg3": 0.5}


def lam(p):
    try: return -math.log(max(1e-9, 1 - float(p)))
    except Exception: return 0.0


def fantasy(sport, B):
    kind = KIND[sport]
    if kind == "nba":
        N, col, G = nba_ctx(B)
        xs = []
        for p in B["players"]:
            if p.get("status") in ("Out", "Doubtful"): continue
            fp = sum(NBA_DK[s] * (p["proj"].get(s) or 0) for s in NBA_DK); av = sum(NBA_DK[s] * (p["avg"].get(s) or 0) for s in NBA_DK)
            xs.append((fp, av, p))
        xs.sort(key=lambda x: -x[0])
        grp = {"G": "Guards", "F": "Forwards", "C": "Centers"}
        secs = ""
        for g, lab in grp.items():
            rows = "".join(f'<tr><td><b>{E(p["name"])}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("pos") or "")} · {p.get("min", 0):.0f} min</small></td><td><b>{fp:.1f}</b></td><td>{av:.1f}</td><td>{fp - av:+.1f}</td></tr>'
                           for fp, av, p in [x for x in xs if x[2].get("grp") == g][:15])
            secs += f'<h2 class="sph2">{lab} <small>start the top of the list</small></h2><div class="spcard"><table class="sptbl"><thead><tr><th>Player</th><th>Tonight</th><th>Season</th><th>Change</th></tr></thead><tbody>{rows}</tbody></table></div>'
        body = ('<p class="sppre">Fantasy points tonight, DraftKings-style scoring: a point per point, 1.25 a rebound, 1.5 an assist, 0.5 a three. Steals, blocks and turnovers are not in the model yet, '
                'so big defenders run a little low. "Change" is tonight against his season: minutes and who is out move it most.</p>' + secs)
        return shell(sport, "fantasy/", "Fantasy", f"NBA fantasy tonight: who to start, by position, on projected DraftKings-style points.", body)
    T, col, M = s_ctx(B)
    xg_against = {}
    for m in B.get("matches") or []:
        xg = m.get("xg") or {}; xg_against[m["home"]] = xg.get("away") or 0; xg_against[m["away"]] = xg.get("home") or 0
    xs = []
    xg_against = {}
    nxt = next_match_players(B); MM = {m["id"]: m for m in B.get("matches") or []}
    for p in nxt:
        m = MM.get(p.get("match")) or {}; xg = m.get("xg") or {}
        xg_against[(p["team"], p.get("match"))] = (xg.get("away") if p.get("home") else xg.get("home")) or 0
    for p in nxt:
        st = (p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status")
        if st in ("Out", "0%"): continue
        pos = p.get("pos") or "MID"; mins = p.get("start_min") or 0
        app = 2 if mins >= 60 else 1 if mins > 0 else 0
        cs = math.exp(-(xg_against.get((p["team"], p.get("match"))) or 0)) if mins >= 60 else 0
        xp = app + lam(p.get("p_goal") or 0) * FPL_G.get(pos, 5) + lam(p.get("p_assist") or 0) * 3 + cs * FPL_CS.get(pos, 0)
        xs.append((xp, cs, p))
    xs.sort(key=lambda x: -x[0])
    secs = ""
    for pos, lab in (("GK", "Goalkeepers"), ("DEF", "Defenders"), ("MID", "Midfielders"), ("FWD", "Forwards")):
        rows = "".join(f'<tr><td><b>{E(s_name(p))}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} {"vs" if p.get("home") else "@"} {E(p.get("opp") or "")} · {E(p.get("role") or pos)}</small></td>'
                       f'<td><b>{xp:.1f}</b></td><td>{pct(p.get("p_goal"))}</td><td>{pct(p.get("p_assist"))}</td><td>{pct(cs) if FPL_CS.get(pos) else "–"}</td></tr>'
                       for xp, cs, p in [x for x in xs if (x[2].get("pos") or "MID") == pos][:15])
        secs += f'<h2 class="sph2">{lab}</h2><div class="spcard"><table class="sptbl"><thead><tr><th>Player</th><th>xPts</th><th>Goal</th><th>Assist</th><th>Clean sheet</th></tr></thead><tbody>{rows}</tbody></table></div>'
    fpl = " (Fantasy Premier League scoring)" if sport == "epl" else " (Fantasy Premier League-style scoring)"
    body = (f'<p class="sppre">Expected fantasy points this round{fpl}: 2 for playing 60 minutes, goals ({", ".join(f"{k} {v}" for k, v in FPL_G.items())}), 3 an assist, '
            'and a clean sheet (4 for keepers and defenders, 1 for midfielders) from the chance the other side scores none. Bonus points, saves and cards are not in it. Captain the top of the list.</p>' + secs)
    return shell(sport, "fantasy/", "Fantasy", f"{NAME[sport]} fantasy this round: expected points by position, from the model's goals, assists and clean sheets.", body)


LMS_JS = r"""(function(){
  var el = document.getElementById('lms'), K = 'bs_lms_' + (el ? el.getAttribute('data-k') : ''), used = [];
  try { used = JSON.parse(localStorage.getItem(K) || '[]'); } catch(e){}
  var box = document.getElementById('lms'); if(!box) return;
  function save(){ try { localStorage.setItem(K, JSON.stringify(used)); } catch(e){} }
  function draw(){ var rows = [].slice.call(box.querySelectorAll('tr[data-t]')), best = null;
    rows.forEach(function(r){ var t = r.getAttribute('data-t'), u = used.indexOf(t) >= 0; r.classList.toggle('used', u); r.querySelector('button').textContent = u ? 'Used' : 'Mark used';
      r.querySelector('button').setAttribute('aria-pressed', u ? 'true' : 'false'); if(!u && !best) best = r; r.classList.remove('pick'); });
    if(best) best.classList.add('pick');
    var b = document.getElementById('lmsbest'); if(b) b.innerHTML = best ? 'Your pick this round: <b>' + best.getAttribute('data-n') + '</b>, ' + best.getAttribute('data-p') + ' to win' : 'Every team on the board is marked used.'; }
  box.addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; var t = b.closest('tr').getAttribute('data-t'), i = used.indexOf(t); if(i >= 0) used.splice(i, 1); else used.push(t); save(); draw(); });
  draw();
})();"""


def lms(sport, B):
    T, col, M = s_ctx(B); rows = []
    pre = [m for m in s_matches(B) if m.get("state") == "pre"]
    rnd = min((m.get("gw") for m in pre if m.get("gw") is not None), default=None)     # one round only: the board can hold a midweek and a weekend round
    for m in pre:
        if rnd is not None and m.get("gw") != rnd: continue
        P = m.get("p") or {}
        rows.append((P.get("home") or 0, m["home"], m["away"], "vs", m)); rows.append((P.get("away") or 0, m["away"], m["home"], "at", m))
    rows.sort(key=lambda x: -x[0])
    tr = "".join(f'<tr data-t="{E(t)}" data-n="{E((T.get(t) or {}).get("name") or t)}" data-p="{pct(p)}"><td><b>{badge(t, col(t))} {E((T.get(t) or {}).get("name") or t)}</b><small>{ha} {E(o)} · {E(m.get("koct") or "")}</small></td>'
                 f'<td><b>{pct(p)}</b></td><td>{pct((m.get("p") or {}).get("draw"))}</td><td><button type="button" class="lmsb">Mark used</button></td></tr>' for p, t, o, ha, m in rows)
    css = ".lmsb{font:inherit;font-size:12.5px;border:1.5px solid var(--line);border-radius:999px;background:none;color:var(--ink);padding:5px 10px;cursor:pointer;min-height:32px} #lms tr.used td{opacity:.45} #lms tr.pick td{background:color-mix(in srgb,var(--good) 12%,transparent)} #lms tr.pick td:first-child b::after{content:' · the pick';color:var(--good);font-size:12px}"
    body = ('<p class="sppre"><b>Last Man Standing:</b> pick one team a round to win (a draw knocks you out too), and never the same team twice. Mark the teams you have used; '
            'the best team left is your pick. Win chances are the model\'s, with the draw beside them because a draw is a loss here. Your marks stay on this phone.</p>'
            f'<p class="sppre" id="lmsbest" style="color:var(--ink)"></p><div class="spcard" id="lms" data-k="{E(sport)}"><table class="sptbl"><thead><tr><th>Team</th><th>Win</th><th>Draw</th><th></th></tr></thead><tbody>{tr}</tbody></table></div>')
    return shell(sport, "lms/", "Last Man Standing", f"{NAME[sport]} Last Man Standing: this round's win chances, the teams you have used, and the best pick left.", body, js=LMS_JS, css=css)


BEAT_JS = r"""(function(){
  var D = window.__BEAT, box = document.getElementById('beat'); if(!D || !box) return;
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var KEY = 'bs_beat_' + D.sport + '_' + D.day, mine = [];
  try { mine = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch(e){}
  function save(){ try { localStorage.setItem(KEY, JSON.stringify(mine)); } catch(e){} }
  var base = 'https://site.api.espn.com/apis/site/v2/sports/' + D.lg + '/', box2 = {}, res = {};
  function got(l){ var b = box2[l.g]; if(!b) return null; if(D.k === 'nba'){ var r = b[l.pid]; return r ? r[l.s] : null; } var n = String(l.name).toLowerCase(), r = b[n] || b[n.split(' ').pop()]; return r ? r[l.s] : null; }
  function grade(){ var gids = {}; D.pool.concat(D.model).forEach(function(l){ gids[l.e] = 1; });
    Object.keys(gids).forEach(function(e){ if(!e || box2[e]) return; fetch(base + 'summary?event=' + e).then(function(r){ return r.json(); }).then(function(j){
      var st = (((j.header || {}).competitions || [])[0] || {}).status || {}; if(((st.type || {}).state) !== 'post') return; var m = {};
      if(D.k === 'nba'){ ((j.boxscore || {}).players || []).forEach(function(t){ var s = (t.statistics || [])[0] || {}, L = s.labels || s.names || [];
        (s.athletes || []).forEach(function(a){ var v = a.stats || []; if(!v.length) return; m[(a.athlete || {}).id] = {pts: +v[L.indexOf('PTS')] || 0, reb: +v[L.indexOf('REB')] || 0, ast: +v[L.indexOf('AST')] || 0, fg3: +String(v[L.indexOf('3PT')] || '0').split('-')[0] || 0}; }); }); }
      else { (j.rosters || []).forEach(function(t){ (t.roster || []).forEach(function(a){ var o = {}; (a.stats || []).forEach(function(x){ o[x.name] = +x.value || 0; });
        var rec = {goal: o.totalGoals || 0, shots: o.totalShots || 0, sot: o.shotsOnTarget || 0}, nm = String((a.athlete || {}).displayName || '').toLowerCase(); m[nm] = rec; m[nm.split(' ').pop()] = rec; }); }); }
      box2[e] = m; draw(); }).catch(function(){}); }); }
  function row(l, picked, can){ var g = got(l), h = g == null ? '' : (g >= l.ln ? '<b style="color:var(--good)">Hit · ' + g + '</b>' : '<b style="color:var(--bad)">Miss · ' + g + '</b>');
    return '<li><b>' + E(l.name) + '</b><small>' + E(l.line) + ' · ' + E(l.gk) + '</small><span>' + (h || Math.round(l.p * 100) + '%') + (can ? ' <button type="button" class="bmb" data-i="' + E(l.id) + '">' + (picked ? 'Remove' : 'Pick') + '</button>' : '') + '</span></li>'; }
  function score(L){ var n = 0, h = 0; L.forEach(function(l){ var g = got(l); if(g != null){ n++; if(g >= l.ln) h++; } }); return n ? h + ' of ' + n + ' graded' : 'not graded yet'; }
  function draw(){ var by = {}; D.pool.forEach(function(l){ by[l.id] = l; }); var me = mine.map(function(i){ return by[i]; }).filter(Boolean);
    var started = D.model.some(function(l){ var t = new Date(l.ko); return !isNaN(t) && t < new Date(); });
    box.innerHTML = '<div class="cols"><div><h3>The model\'s five <small>' + score(D.model) + '</small></h3><ul>' + D.model.map(function(l){ return row(l, false, false); }).join('') + '</ul></div>'
      + '<div><h3>Your five <small>' + (me.length ? score(me) : 'pick five below') + '</small></h3><ul>' + me.map(function(l){ return row(l, true, !started); }).join('') + '</ul></div></div>'
      + '<div class="bx" style="padding:10px 14px"><h3>The pool <small>' + (started ? 'locked: the first game has started' : 'tap Pick, up to five') + '</small></h3><ul>' + D.pool.filter(function(l){ return mine.indexOf(l.id) < 0; }).slice(0, 60).map(function(l){ return row(l, false, !started && mine.length < 5); }).join('') + '</ul></div>'; }
  box.addEventListener('click', function(e){ var b = e.target.closest('.bmb'); if(!b) return; var i = b.getAttribute('data-i'), k = mine.indexOf(i); if(k >= 0) mine.splice(k, 1); else if(mine.length < 5) mine.push(i); save(); draw(); });
  draw(); grade();
})();"""


def beat(sport, B):
    kind = KIND[sport]; pool = []
    if kind == "nba":
        N, col, G = nba_ctx(B); EV = {g["id"]: g for g in B["games"]}
        for l in nba_legs(B):
            if 0.5 <= l["ch"] <= 0.85:
                g = EV.get(l["p"].get("game")) or {}
                pool.append({"id": f'{l["p"]["id"]}|{l["s"]}|{l["ln"]}', "pid": l["p"]["id"], "name": l["p"]["name"], "s": l["s"], "ln": l["ln"], "line": f'{l["ln"]}+ {l["word"]}', "p": round(l["ch"], 3),
                             "e": l["p"].get("game"), "gk": f'{g.get("away", "")} @ {g.get("home", "")}', "ko": g.get("tip")})
        day = B.get("day") or ""
    else:
        T, col, M = s_ctx(B)
        for l in s_legs(B):
            if l["s"] in ("assist", "ga"): continue      # graded from ESPN's box in the browser: goals and shots only
            if 0.45 <= l["ch"] <= 0.85 or (l["s"] == "goal" and l["ch"] >= 0.3):
                m = M.get(l["p"].get("match")) or {}
                pool.append({"id": f'{l["p"]["id"]}|{l["s"]}|{l["ln"]}', "pid": l["p"]["id"], "name": s_name(l["p"]), "s": l["s"], "ln": l["ln"], "line": l["word"], "p": round(l["ch"], 3),
                             "e": m.get("espn") or "", "gk": f'{m.get("home", "")} v {m.get("away", "")}', "ko": m.get("ko")})
        day = str(min([str(m.get("ko") or "") for m in s_matches(B)] or [""]))[:10]
    pool.sort(key=lambda l: -l["p"])
    seen, model = set(), []
    for l in pool:      # the model's five: its highest chances, one per player and per game
        if l["pid"] in seen or l["e"] in {x["e"] for x in model}: continue
        seen.add(l["pid"]); model.append(l)
        if len(model) == 5: break
    started = any(str(l.get("ko") or "") and dt.datetime.fromisoformat(str(l["ko"]).replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc) for l in model + pool[:1]) if model else False
    data = json.dumps({"sport": sport, "k": kind, "lg": ESPN[sport], "day": day, "model": model, "pool": pool[:120], "started": False}, separators=(",", ":"))
    css = ".bmb{font:inherit;font-size:12px;border:1.5px solid var(--line);border-radius:999px;background:none;color:var(--ink);padding:3px 9px;margin-left:6px;cursor:pointer;min-height:30px} #beat h3 small{font-family:var(--body);font-weight:500;text-transform:none;letter-spacing:0;font-size:12px;margin-left:6px}"
    body = ('<p class="sppre"><b>Beat the model:</b> it picks its five likeliest legs, one per player and per game; you pick yours from the same pool. Both are graded from ESPN\'s box scores when the games end. '
            'Your picks stay on this phone. No money, just bragging rights.</p>'
            f'<section class="spgame" id="beat"></section><script>window.__BEAT = {data};</script>')
    return shell(sport, "beat/", "Beat the model", f"{NAME[sport]} Beat the model: the model's five likeliest legs against yours, graded from the box scores.", body, js=BEAT_JS, css=css)


BUILD_JS = r"""(function(){
  /* owner 12/1 1:53 PM: "I also want the parlay builder to look like how we have it for nfl on all sports." 2:21 PM: "We should make
     sliders where it makes sense on the parlay builder for other sports. Also organize things like we organize things on nfl."
     The NFL builder's order: the best legs to swipe, a market across every game, then each game as a card - Game lines | Player legs -
     with its players under their team, each opening to one box a market. A market with more than one line (shots, points) has a
     slider across its lines. The slip is the sport's shared one (sport_slip.py): the same legs a + on the boards adds. */
  var D = window.__BLD, S = window.BSSlip; if(!D || !S) return;
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function imp(o){ o = parseFloat(String(o).replace('+', '')); if(!o) return null; return o > 0 ? 100 / (o + 100) : -o / (-o + 100); }
  function am(o){ return (o > 0 ? '+' : '') + o; }
  function pc(p){ return Math.round(p * 100) + '%'; }
  function live(g){ return !(g && g.ko && Date.now() > g.ko); }   // a game that has kicked off leaves the builder: its legs can no longer be bet as shown
  var G = D.games, by = {}, MK = {}; D.markets.forEach(function(m){ MK[m[0]] = m; });
  function word(m, ln){ return MK[m][2].replace('{n}', ln); }
  // one leg, as the slip keeps it: a player's market at one line (r = [line, chance, FanDuel price, market no., selection no.])
  function pleg(p, m, r){ var g = G[p.g], l = {id: p.id + '|' + (D.idg ? g.id + '|' : '') + m + '|' + r[0], n: p.n, l: word(m, r[0]), p: r[1], g: g.id, gk: g.gk, ko: g.ko};
    if(r[2] != null){ l.o = am(r[2]); l.bn = 'FanDuel'; } if(r[3] && r[4]) l.fd = [r[3], r[4]]; return l; }
  function gleg(x){ var g = G[x.g], l = {id: x.id.replace('~', g.id), n: x.n, l: x.l, p: x.p, g: g.id, gk: g.gk, ko: g.ko}; if(x.o){ l.o = x.o; l.bn = x.bn; } if(x.fd) l.fd = x.fd; return l; }
  D.lines.forEach(function(x){ var l = gleg(x); x.leg = l; by[l.id] = l; });
  D.pl.forEach(function(p){ Object.keys(p.mk).forEach(function(m){ p.mk[m].forEach(function(r){ var l = pleg(p, m, r); by[l.id] = l; }); }); });
  S.refresh(by);                                           // a leg added earlier takes today's chance and price
  // where a slider starts: the line FanDuel prices nearest -110 when prices are saved, else the line the model has nearest 60%
  function start(L){ var k = 0, best = 1e9; L.forEach(function(r, i){ var d = r[2] != null ? Math.abs(imp(r[2]) - 0.524) : Math.abs(r[1] - 0.6) + 0.5; if(d < best){ best = d; k = i; } }); return k; }
  var mk = '', q = '', view = {}, openP = {}, pick = {};
  var XP = window.BSPitch, XD = window.__XI;
  function hasXI(g){ var m = XD && XD.m[g.key]; return !!(XP && m && m.h && m.a); }
  function boxOf(id){ return document.querySelector('.bgc[data-xi-id="' + String(id).replace(/[^A-Za-z0-9_-]/g, '') + '"]'); }
  if(XP) XP.host({
    box: boxOf, full: true,                               // this page names a player in full: the pitch shortens him
    row: function(box, pid){ if(pid == null || !box) return null; var gi = +box.getAttribute('data-gi'); for(var i = 0; i < D.pl.length; i++) if(D.pl[i].g === gi && String(D.pl[i].id) === String(pid)) return {pi: i}; return null; },
    name: function(r){ return D.pl[r.pi].n; },
    value: function(r){ var p = D.pl[r.pi]; return p.mk.ga ? Math.round(p.mk.ga[0][1] * 100) : null; },
    usual: function(r){ return D.pl[r.pi].r || null; },
    rows: function(box, side){ var gi = +box.getAttribute('data-gi'), sd = side === 'h' ? 0 : 1, out = []; D.pl.forEach(function(p, i){ if(p.g === gi && p.s === sd) out.push({pi: i}); }); return out; },
    names: function(r){ return [D.pl[r.pi].fn || '', D.pl[r.pi].n]; },
    id: function(r){ return String(D.pl[r.pi].id); },
    sheet: function(r, body){ body.innerHTML = '<ul class="bpcl">' + pcard(r.pi, '*') + '</ul>'; return true; },
    isOpen: function(id){ var b = boxOf(id); return !!b && b.classList.contains('open'); },
    arrived: function(id, m, first){ var b = boxOf(id); if(!b) return; var gi = +b.getAttribute('data-gi'); if(first && !view[gi]) view[gi] = 'xi'; if(b.classList.contains('open')) regame(gi); }
  });
  function at(pi, m){ var key = pi + '|' + m; if(pick[key] == null) pick[key] = start(D.pl[pi].mk[m]); return pick[key]; }
  function addBtn(l, cls, on, off){ var has = S.has(l.id); return '<button type="button" class="' + cls + (has ? ' in' : '') + '" data-add="' + E(l.id) + '" data-on="' + E(on) + '" data-off="' + E(off) + '" aria-pressed="' + has + '">' + (has ? on : off) + '</button>'; }
  function nums(l){ var b = l.o ? imp(l.o) : null, e = b != null ? (l.p - b) * 100 : null;
    return (l.o ? '<span class="pbk"><span><small>FD</small>' + E(l.o) + '</span></span>' : '') + '<span class="pbn"><b>' + pc(l.p) + '</b><small>model</small></span>'
      + (b != null ? '<span class="pbn"><b>' + pc(b) + '</b><small>book</small></span><span class="pbn"><b class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</b><small>edge</small></span>' : '<span class="pbn"><b>' + fair(l.p) + '</b><small>fair price</small></span>'); }
  function fair(p){ if(!(p > 0) || p >= 1) return '–'; return p >= 0.5 ? '-' + Math.round(p / (1 - p) * 100) : '+' + Math.round((1 - p) / p * 100); }
  function box(pi, m){ var p = D.pl[pi], L = p.mk[m], k = at(pi, m), l = pleg(p, m, L[k]);
    return '<div class="pb" data-p="' + pi + '" data-m="' + E(m) + '"><div class="pbh"><span class="mkt">' + E(MK[m][1]) + '</span></div>'
      + (L.length > 1 ? '<div class="pbl"><b class="pbline">' + E(l.l) + '</b><input type="range" class="rng" min="0" max="' + (L.length - 1) + '" value="' + k + '" step="1" aria-label="' + E(p.n + ' ' + MK[m][1]) + ' line"><small class="pbnote">' + L[0][0] + '+ to ' + L[L.length - 1][0] + '+</small></div>' : '')
      + '<div class="pbp"><span class="pbv">' + nums(l) + '</span>' + addBtn(l, 'add', '✓ Added', '+ Add') + '</div>'
      + (m === 'ga' && l.o == null ? '<p class="pbest">' + (p.eg ? 'FanDuel\'s own scorer (' + am(p.eg[1]) + ') and assist (' + am(p.eg[2]) + ') prices for him make this about <b>' + am(p.eg[0]) + '</b>. ' : '') + 'FanDuel prices this market itself, on the match page; that price is not one we can read yet, so add this leg there by hand.'
        + (/^https:\/\/sportsbook\.fanduel\.com\/soccer\/[a-z0-9\/-]+$/.test(G[p.g].fde || '') ? ' <a class="pbfd" href="' + E(G[p.g].fde) + '" target="_blank" rel="noopener">Open the match on FanDuel ›</a>' : '') + '</p>' : '') + '</div>'; }
  function pcard(pi, only){ var p = D.pl[pi], g = G[p.g], c = p.s ? g.cb : g.ca, isOpen = !!openP[pi] || !!only, ms = (only && only !== '*' ? [only] : D.markets.map(function(m){ return m[0]; })).filter(function(m){ return p.mk[m]; });   // only '*': every market, open (the line-ups sheet)
    var top = p.mk[D.lead] ? p.mk[D.lead][at(pi, D.lead)] : null;
    return '<li class="bpc' + (isOpen ? ' open' : '') + '" data-pi="' + pi + '"><div class="pch" style="--tc:#' + E(c) + '"' + (only ? '' : ' role="button" tabindex="0" aria-expanded="' + isOpen + '"') + '><span class="pz">' + E(p.r || '') + '</span><b class="pcn">' + E(p.n) + (p.tg ? ' <i class="ptg">' + E(p.tg) + '</i>' : '') + '</b>'
      + (top && !only ? '<small class="pcs">' + E(word(D.lead, top[0])) + ' ' + pc(top[1]) + '</small>' : '') + (only ? '' : '<i class="car" aria-hidden="true">' + (isOpen ? '▴' : '▾') + '</i>') + '</div>'
      + (isOpen ? '<div class="pcb">' + ms.map(function(m){ return box(pi, m); }).join('') + '</div>' : '') + '</li>'; }
  function best(){
    var L = D.best.filter(function(b){ return (!mk || b[1] === mk) && live(G[D.pl[b[0]].g]); }).slice(0, 12);
    document.getElementById('bbest').innerHTML = L.map(function(b){ var p = D.pl[b[0]], g = G[p.g], l = pleg(p, b[1], p.mk[b[1]][b[2]]);
      return '<article class="bbc"><div class="bbt"><b>' + E(l.n) + (p.r ? ' <small>' + E(p.r) + '</small>' : '') + '</b><i>' + pc(l.p) + '</i></div><p>' + E(l.l) + (l.o ? ' · FanDuel ' + E(l.o) : '') + (p.ru ? ' · <b class="bbru">+' + p.ru + ' min tonight</b>' : '') + '</p><p>' + E(g.gk) + ' · ' + E(g.when) + '</p>' + addBtn(l, 'bbadd', '✓ In your parlay', '+ Add to parlay') + '</article>'; }).join('')
      || (D.lines.filter(function(x){ return x.b && live(G[x.g]) && (!mk || x.m === mk); }).slice(0, 12).map(function(x){ var g = G[x.g];
        return '<article class="bbc"><div class="bbt"><b>' + E(x.n) + '</b><i>' + pc(x.p) + '</i></div><p>' + E(x.l) + (x.o ? ' · ' + E(x.bn || '') + ' ' + E(x.o) : '') + '</p><p>' + E(g.gk) + ' · ' + E(g.when) + '</p>' + addBtn(x.leg, 'bbadd', '✓ In your parlay', '+ Add to parlay') + '</article>'; }).join('') || '<p class="none">' + (mk && D.pl.some(function(p){ return p.mk[mk] && live(G[p.g]); }) ? 'None of the best legs is in this market. Every player\'s number for it is in the games below.' : 'No leg in that market right now.') + '</p>'); }
  function gbody(gi){ var g = G[gi], xi = hasXI(g), v = view[gi] || (xi ? 'xi' : D.pl.length ? 'pl' : 'gl'), qq = q.toLowerCase(), isLine = !!mk && !MK[mk][2];
    if(isLine) v = 'gl'; else if(mk || qq) v = 'pl';
    if(v === 'xi' && !xi) v = D.pl.length ? 'pl' : 'gl';
    /* owner 12/2: "can boards and builder look like this? You'll see stats by clicking on a player." A match whose elevens are in opens
       to them on a pitch (sport_pitch.py); a tap on a player opens his markets in a sheet, each with its slider and its Add. */
    var tabs = D.pl.length ? '<div class="gtabs">' + (xi ? '<button type="button" data-v="xi"' + (v === 'xi' ? ' class="on"' : '') + '>Line-ups</button>' : '') + '<button type="button" data-v="gl"' + (v === 'gl' ? ' class="on"' : '') + '>Game lines</button><button type="button" data-v="pl"' + (v === 'pl' ? ' class="on"' : '') + '>Player legs</button>'
      + '<a href="/' + E(D.sport) + '/previews/#' + E(g.key) + '">Preview <i>›</i></a><a href="/' + E(D.sport) + '/#' + E(g.key) + '">Board <i>›</i></a></div>' : '';
    if(v === 'xi') return tabs + '<div class="ptv on"></div>';
    if(v === 'gl'){ var X = D.lines.filter(function(x){ return x.g === gi && (!mk || x.m === mk); });
      return tabs + '<ul class="bgl">' + (X.map(function(x){ var b = x.o ? imp(x.o) : null, e = b != null ? Math.round((x.p - b) * 100) : null;
        return '<li><span class="t"><b>' + E(x.n) + '</b><small>' + E(x.l) + (x.o ? ' · ' + E(x.bn || '') + ' ' + E(x.o) : '') + '</small></span><span class="pcx">' + pc(x.p) + (e != null ? '<em class="' + (e > 0 ? 'up' : 'dn') + '">' + (e > 0 ? '+' : '') + e + '</em>' : '') + '</span>' + addBtn(x.leg, 'addmini', '✓', '+') + '</li>'; }).join('') || '<li><small>No game line here.</small></li>') + '</ul>'; }
    var h = tabs;
    [0, 1].forEach(function(side){ var P = []; D.pl.forEach(function(p, pi){ if(p.g === gi && p.s === side && (!mk || p.mk[mk]) && (!qq || (p.n + ' ' + (p.r || '')).toLowerCase().indexOf(qq) >= 0)) P.push(pi); });
      if(!P.length) return; if(mk) P.sort(function(a, b){ return D.pl[b].mk[mk][at(b, mk)][1] - D.pl[a].mk[mk][at(a, mk)][1]; });
      var ab = side ? g.b : g.a, shown = P.slice(0, mk || qq ? 40 : 60);
      h += '<div class="tmh"><span class="spb" style="--c:#' + E(side ? g.cb : g.ca) + ';--t:' + E(side ? g.tb : g.ta) + '">' + E(ab) + '</span><b>' + E((side ? g.nb : g.na) || ab) + '</b><small>' + P.length + ' player' + (P.length === 1 ? '' : 's') + '</small></div><ul class="bpcl">' + shown.map(function(pi){ return pcard(pi, mk); }).join('') + '</ul>'; });
    return h === tabs ? tabs + '<p class="none" style="padding:10px 14px">No player matches here.</p>' : h; }
  var open = {};
  function games(){ var qq = q.toLowerCase();
    document.getElementById('bgames').innerHTML = G.map(function(g, gi){ if(!live(g)) return '';
      var np = 0, hit = 0; D.pl.forEach(function(p){ if(p.g === gi){ np++; if((!mk || p.mk[mk]) && (!qq || (p.n + ' ' + (p.r || '')).toLowerCase().indexOf(qq) >= 0)) hit++; } });
      var nl = D.lines.filter(function(x){ return x.g === gi && (!mk || x.m === mk); }).length, isLine = !!mk && !MK[mk][2];
      if((qq && !hit) || (mk && !(isLine ? nl : hit))) return '';
      var isOpen = !!open[gi] || !!qq;
      return '<section class="spgame bgc' + (isOpen ? ' open' : '') + '" data-gi="' + gi + '"' + (XD && XD.m[g.key] ? ' data-xi-id="' + E(g.key) + '"' : '') + '><header class="bgh" style="--wa:#' + E(g.ca) + ';--wb:#' + E(g.cb) + '" role="button" tabindex="0" aria-expanded="' + isOpen + '">'
        + '<div class="sd"><span class="spb" style="--c:#' + E(g.ca) + ';--t:' + E(g.ta) + '">' + E(g.a) + '</span><b>' + E(g.a) + '</b></div><div class="mid">' + E(g.when) + '<small>' + (np ? np + ' players · ' : '') + D.lines.filter(function(x){ return x.g === gi; }).length + ' game lines</small></div>'
        + '<div class="sd h"><b>' + E(g.b) + '</b><span class="spb" style="--c:#' + E(g.cb) + ';--t:' + E(g.tb) + '">' + E(g.b) + '</span></div></header>' + (isOpen ? '<div class="gbody">' + gbody(gi) + '</div>' : '') + '</section>'; }).join('') || '<p class="none">Nothing matches.</p>'; pitches(); }
  function draw(){ best(); games(); }
  function regame(gi){ var s = document.querySelector('.bgc[data-gi="' + gi + '"] .gbody'); if(s){ s.innerHTML = gbody(gi); pitches(); } else games(); }
  function pitches(){ if(XP) [].forEach.call(document.querySelectorAll('.bgc[data-xi-id] .ptv.on'), function(v){ XP.draw(v.closest('.bgc').getAttribute('data-xi-id')); }); }
  document.addEventListener('click', function(e){ var t = e.target, b;
    if((b = t.closest('[data-add]'))){ var l = by[b.getAttribute('data-add')]; if(l) S.toggle(l); return; }
    if((b = t.closest('#bmk button'))){ mk = mk === b.getAttribute('data-m') ? '' : b.getAttribute('data-m'); [].forEach.call(document.querySelectorAll('#bmk button'), function(x){ x.classList.toggle('on', x.getAttribute('data-m') === mk && !!mk); }); if(mk && G.filter(live).length <= 12) G.forEach(function(g, i){ open[i] = true; }); draw(); return; }
    if((b = t.closest('.gtabs button'))){ var gi = +b.closest('.bgc').getAttribute('data-gi'); view[gi] = b.getAttribute('data-v'); regame(gi); return; }
    if((b = t.closest('.pch[role=button]'))){ var li = b.parentNode, pi = +li.getAttribute('data-pi'); openP[pi] = !openP[pi]; li.outerHTML = pcard(pi, ''); return; }
    if((b = t.closest('.bgh'))){ var i = +b.parentNode.getAttribute('data-gi'); open[i] = !b.parentNode.classList.contains('open'); games(); if(open[i]){ var s = document.querySelector('.bgc[data-gi="' + i + '"]'); if(s && s.getBoundingClientRect().top < 0) s.scrollIntoView(); } return; } });
  document.addEventListener('keydown', function(e){ var b = e.target.closest && e.target.closest('.bgh,.pch[role=button]'); if(b && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); b.click(); } });
  // a slider moves its market to another line: the box's own words change in place, so the thumb is never torn from the finger
  document.addEventListener('input', function(e){ var r = e.target; if(!r.classList || !r.classList.contains('rng')) return;
    var bx = r.closest('.pb'), pi = +bx.getAttribute('data-p'), m = bx.getAttribute('data-m'), p = D.pl[pi]; pick[pi + '|' + m] = +r.value; var l = pleg(p, m, p.mk[m][+r.value]);
    bx.querySelector('.pbline').textContent = l.l; bx.querySelector('.pbv').innerHTML = nums(l); var a = bx.querySelector('[data-add]'), has = S.has(l.id); a.setAttribute('data-add', l.id); a.classList.toggle('in', has); a.setAttribute('aria-pressed', String(has)); a.textContent = has ? a.getAttribute('data-on') : a.getAttribute('data-off'); });
  document.getElementById('bldq').addEventListener('input', function(e){ q = e.target.value; games(); });
  S.on(function(){ [].forEach.call(document.querySelectorAll('[data-add]'), function(b){ var on = S.has(b.getAttribute('data-add')); b.classList.toggle('in', on); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? b.getAttribute('data-on') : b.getAttribute('data-off'); }); });
  if(G.filter(live).length === 1) G.forEach(function(g, i){ open[i] = true; });
  draw();
})();"""


XI_BUILD_CSS = r"""
.ptv.on{display:block;border-top:0} .bgc .ptv.on .pth:first-child{border-top:0}
.ptsheet .ptsbody ul.bpcl{list-style:none;margin:0;padding:0} .ptsheet .ptsbody li.bpc{border:0;margin:0;border-radius:0;background:none} .ptsheet .ptsbody li.bpc > .pch{display:none} .ptsheet .ptsbody .pcb{border-top:0;padding:0}
"""


BUILD_CSS = r"""
.bsec{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:18px 0 8px} .bsec b{font-family:var(--display);font-weight:700;font-size:21px;letter-spacing:.01em} .bsec small{color:var(--mute);font-size:13px}
#bbest{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding:2px 2px 10px;margin:0 -2px;scrollbar-width:none} #bbest::-webkit-scrollbar{display:none}
.bbru{color:var(--ink);font-weight:700} .bbc{flex:0 0 84%;max-width:330px;scroll-snap-align:start;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 13px 13px;display:flex;flex-direction:column;gap:3px}
.bbc .bbt{display:flex;align-items:baseline;justify-content:space-between;gap:10px} .bbc .bbt b{font-size:16.5px;font-weight:600;min-width:0} .bbc .bbt b small{font-family:var(--display);font-weight:700;font-size:12px;color:var(--mute);letter-spacing:.04em}
.bbc .bbt i{font-style:normal;font-family:var(--display);font-weight:700;font-size:22px;font-variant-numeric:tabular-nums} .bbc p{margin:0;color:var(--mute);font-size:13.5px;line-height:1.4}
.bbadd{margin-top:9px;min-height:44px;border:0;border-radius:10px;background:var(--ink);color:var(--bg);font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.06em;text-transform:uppercase;cursor:pointer} .bbadd.in{background:var(--red);color:#fff}
#bmk{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding:0 0 10px} #bmk::-webkit-scrollbar{display:none}
#bmk button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);background:none;border:1.5px solid var(--line);border-radius:999px;padding:8px 14px;min-height:38px;cursor:pointer} #bmk button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.spgame.bgc{margin-bottom:12px} .spgame.bgc > header.bgh{cursor:pointer;background:linear-gradient(90deg,color-mix(in srgb,var(--wa,transparent) 34%,transparent),transparent 44%,transparent 56%,color-mix(in srgb,var(--wb,transparent) 34%,transparent)),var(--chalk);border-bottom:0;padding:14px}
.spgame.bgc.open > header.bgh{border-bottom:1px solid var(--line)} .spgame.bgc > header .sd{flex-direction:row;align-items:center;gap:8px} .spgame.bgc > header .sd b{font-size:22px}
.spgame.bgc > header .mid{font-size:12.5px;line-height:1.3} .spgame.bgc > header .mid small{display:block;font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;font-size:11.5px;margin-top:2px}
.gtabs{display:flex;gap:6px;padding:10px 12px;border-bottom:1px solid var(--line);background:var(--chalk);overflow-x:auto;scrollbar-width:none} .gtabs::-webkit-scrollbar{display:none}
.gtabs button,.gtabs a{flex:1 0 auto;display:inline-flex;align-items:center;justify-content:center;gap:4px;min-height:42px;padding:0 12px;border:1.5px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;text-decoration:none;cursor:pointer;white-space:nowrap}
.gtabs button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)} .gtabs a i{font-style:normal;color:var(--red)}
.tmh{display:flex;align-items:center;gap:8px;padding:10px 14px 8px;border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--ink) 4%,transparent)} .tmh b{font-family:var(--display);font-weight:800;font-style:italic;font-size:19px;letter-spacing:.01em;text-transform:uppercase} .tmh small{margin-left:auto;color:var(--mute);font-size:12px}
.spgame.bgc ul.bpcl{list-style:none;margin:0;padding:10px 10px 4px} .spgame.bgc li.bpc{display:block;padding:0;border:1px solid var(--line);border-radius:12px;background:var(--card);margin:0 0 9px;overflow:hidden}
.pch{display:flex;align-items:center;gap:9px;padding:11px 12px;min-height:50px;box-sizing:border-box;background:linear-gradient(90deg,transparent 0%,color-mix(in srgb,var(--tc) 10%,transparent) 45%,color-mix(in srgb,var(--tc) 44%,transparent) 100%)} .pch[role=button]{cursor:pointer}
.pch .pz{flex:none;min-width:30px;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.06em;color:var(--red)} .pch .pcn{flex:1;min-width:0;font-weight:600;font-size:16px;line-height:1.2} .pch .ptg{font-style:normal;font-family:var(--display);font-size:10.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:1px 6px;color:var(--mute);vertical-align:2px;background:var(--card)}
.pch .pcs{flex:none;max-width:38%;text-align:right;line-height:1.25;color:var(--ink);font-size:12px;font-weight:600;opacity:.8} .pch .car{flex:none;font-style:normal;width:34px;height:34px;display:grid;place-items:center;border:1px solid var(--line);border-radius:50%;background:var(--card);font-size:11px;color:var(--mute)}
.pcb{padding:8px 9px 2px;border-top:1px solid var(--line)} .pb{border:1px solid var(--line);border-radius:11px;background:var(--chalk);padding:10px 11px 10px;margin:0 0 8px}
.pb .pbh .mkt{font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.02em} .pb .pbl{display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;gap:2px 12px;margin:6px 0 2px}
.pb .pbline{font-family:var(--display);font-weight:800;font-size:23px;line-height:1.1;white-space:nowrap} .pb .rng{width:100%;min-height:34px;margin:0;accent-color:var(--red)} .pb .pbnote{grid-column:1 / -1;font-family:var(--display);font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.pb .pbp{display:flex;align-items:flex-end;gap:10px;margin-top:8px} .pb .pbv{flex:1;display:flex;flex-wrap:wrap;gap:6px 16px;align-items:flex-end;min-width:0}
.pb .pbk span,.pb .pbn{display:flex;flex-direction:column;font-variant-numeric:tabular-nums} .pb .pbk span,.pb .pbn b{font-size:17px;font-weight:600;line-height:1.15} .pb small{font-family:var(--display);font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.pb .pbest{margin:8px 0 0;font-size:12.5px;line-height:1.45;color:var(--mute)} .pb .pbest b{color:var(--ink);font-variant-numeric:tabular-nums} .pb .pbest .pbfd{display:inline-block;padding:4px 0;color:var(--ink);font-weight:600;white-space:nowrap}
.pb .e.up{color:var(--good)} .pb .e.dn{color:var(--bad)} .pb .add{flex:none;min-height:42px;padding:0 15px;border:1.5px solid var(--red);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;font-weight:700;font-size:14px;cursor:pointer;white-space:nowrap} .pb .add.in{background:var(--red);color:#fff}
.spgame.bgc ul.bgl{list-style:none;margin:0;padding:2px 14px 8px} .bgl li{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px dashed var(--line);min-height:44px} .bgl li:last-child{border-bottom:0}
.bgl .t{flex:1;min-width:0} .bgl .t b{display:block;font-weight:600;font-size:14.5px} .bgl .t small{display:block;color:var(--mute);font-size:12.5px} .bgl .pcx{flex:none;font-family:var(--display);font-weight:700;font-size:17px;font-variant-numeric:tabular-nums}
.bgl .pcx em{font-style:normal;font-family:var(--body);font-size:12px;font-weight:700;margin-left:5px;color:var(--mute)} .bgl .pcx em.up{color:var(--good)} .bgl .addmini{flex:none;width:34px;height:34px;margin:0}
@media (min-width:900px){ .bbc{flex-basis:300px} #bgames{display:grid;grid-template-columns:1fr 1fr;gap:0 14px;align-items:start} }
"""


def builder(sport, B):
    """The sport's Parlay Builder, organised as the NFL's is (owner 12/1 1:53 and 2:21 PM): best legs to swipe, a market across every
    game, then each game as a card - Game lines | Player legs - with its players under their team and one box a market. A market with
    several lines (shots, shots on target; points, rebounds, assists, threes) carries them all, for the page's slider.
    The data: games; lines (game-line legs); pl (a player in one game: mk = {market: [[line, chance, FanDuel price, market no., selection no.]]});
    markets = [key, name, the words of one line ("{n}+ shots") or "" for a game-line market]; best = [player, market, which line]."""
    import sport_slip as SS
    import build_nba as NB
    kind = KIND[sport]; lines = []; games = []; pl = []; best = []
    ink = lambda c: "#101820" if NB.lum(c) > 0.45 else "#ffffff"
    hexc = lambda c: c if re.fullmatch(r"[0-9a-fA-F]{6}", str(c or "")) else "3a4656"
    gi = {}
    def game(gid, key, a, b, ca, cb, ko, sep, na="", nb=""):
        t = None
        try: t = dt.datetime.fromisoformat(str(ko).replace("Z", "+00:00"))
        except Exception: pass
        ca, cb = hexc(ca), hexc(cb); gi[gid] = len(games)
        games.append({"id": gid, "key": key, "a": a, "b": b, "na": na, "nb": nb, "ca": ca, "cb": cb, "ta": ink(ca), "tb": ink(cb), "gk": f"{a} {sep} {b}", "when": fmt_ct(ko, "%a %-m/%-d %-I:%M %p") if ko else "", "ko": int(t.timestamp() * 1000) if t else 0})
    def line(gid, tail, n, l, p, m, o=None, bn=None, fd=None, b=0):
        x = {"id": f"~|{tail}", "n": n, "l": l, "p": round(p, 3), "g": gi[gid], "m": m}
        if o is not None: x["o"] = am(o); x["bn"] = bn or "FanDuel"
        if fd: x["fd"] = fd
        if b: x["b"] = 1
        lines.append(x)
    lead = None; idg = False
    if kind == "cfb":
        # game lines only (Tennessee: no bets on college athletes). The book leads the rating here, so a leg's chance is the book's own:
        # a spread or a total is a coin flip at its number, the moneyline is the book's win chance. A parlay calculator, not an edge finder.
        T = B.get("teams") or {}
        for g in B["games"]:
            if g.get("state") != "pre": continue
            L, mk = g.get("line") or {}, g.get("mkt") or {}
            if L.get("spread") is None and L.get("total") is None and mk.get("p_home") is None: continue
            game(g["id"], g.get("key") or "", g["away"], g["home"], (T.get(g["away"]) or {}).get("color"), (T.get(g["home"]) or {}).get("color"), g.get("ko"), "@", (T.get(g["away"]) or {}).get("short") or "", (T.get(g["home"]) or {}).get("short") or "")
            if mk.get("p_home") is not None:
                line(g["id"], "hm", f'{g["home"]} to win', "moneyline", mk["p_home"], "ml", b=mk["p_home"] >= 0.5)
                line(g["id"], "am", f'{g["away"]} to win', "moneyline", 1 - mk["p_home"], "ml", b=mk["p_home"] < 0.5)
            if L.get("spread") is not None:
                sp = float(L["spread"])
                line(g["id"], "hs", f'{g["home"]} {sp:+g}', "spread", 0.5, "spread"); line(g["id"], "as", f'{g["away"]} {-sp:+g}', "spread", 0.5, "spread")
            if L.get("total") is not None:
                line(g["id"], "o", f'Over {L["total"]:g}', "total points", 0.5, "total"); line(g["id"], "u", f'Under {L["total"]:g}', "total points", 0.5, "total")
        markets = [["ml", "Moneyline", ""], ["spread", "Spread", ""], ["total", "Total", ""]]
        best_note = "favourites to win, at the book's own chance"
    elif kind == "nba":
        N, col, G = nba_ctx(B); T = B.get("teams") or {}
        for g in B["games"]:
            if g.get("state") == "pre": game(g["id"], g.get("key") or "", g["away"], g["home"], col(g["away"]), col(g["home"]), g.get("tip"), "@", N.nick(T.get(g["away"]) or {}), N.nick(T.get(g["home"]) or {}))
        markets = [[s, lab, "{n}+ " + word] for s, word, lab in NSTAT]; lead = "pts"
        for p in sorted(B["players"], key=lambda p: -((p.get("proj") or {}).get("pts") or 0)):
            if p.get("game") not in gi or ((p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else p.get("status")) in ("Out", "Doubtful"): continue
            g = games[gi[p["game"]]]; mk = {}
            for s, _, _ in NSTAT:
                R = [[ln, round(ch, 3)] for ln, ch in (p.get("ladder") or {}).get(s) or [] if 0.03 <= ch <= 0.985]
                if R: mk[s] = R
            if not mk: continue
            st = (p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else None
            ru = (p.get("min") or 0) - (p.get("base_min") or p.get("min") or 0)       # a bigger role tonight (nba_best has the evidence): those legs lead
            pl.append({"id": p["id"], "n": p["name"], "r": p.get("pos") or p.get("grp") or "", "g": gi[p["game"]], "s": 0 if p["team"] == g["a"] else 1, "mk": mk, **({"tg": st} if st else {}),
                       **({"ru": int(round(ru))} if ru >= ROLE_UP else {})})
            for s, R in mk.items():
                c = [i for i, r in enumerate(R) if 0.52 <= r[1] <= 0.72 and r[0] >= FLOOR[s]]
                if c: best.append((R[c[0]][1] + (2.0 + (1.0 if s == "pts" else 0.0) if ru >= ROLE_UP else 0.0), len(pl) - 1, s, c[0]))
        best_note = "players with a bigger role tonight first, then the model's 52 to 72% legs, most likely first"
    else:
        T, col, M = s_ctx(B); FD = fd_prices(sport, B); idg = True; MB = {m["id"]: m for m in B.get("matches") or []}
        for m in s_matches(B):
            if m.get("state") != "pre": continue
            game(m["id"], m.get("key") or "", m["home"], m["away"], col(m["home"]), col(m["away"]), m.get("ko"), "v", (T.get(m["home"]) or {}).get("name") or "", (T.get(m["away"]) or {}).get("name") or "")
            fd = FD.get(m["id"]); P = m.get("p") or {}; seen = set()
            if fd_event(sport, B, m["id"]): games[-1]["fde"] = fd_event(sport, B, m["id"])
            for lab, p, bk, o in (line_markets(m, dc=True, fd=fd) if fd else []):
                if o is None: continue
                seen.add(lab); line(m["id"], lab, lab, "yes" if lab == "Both teams to score" else "double chance" if " or " in lab else "match result", p, "res", o, m["_book"], fd_line_ids(m, fd, lab), b=-250 <= o <= 150)
            for lab, p in ((f'{m["home"]} to win', P.get("home")), ("Draw", P.get("draw")), (f'{m["away"]} to win', P.get("away")), ("Both teams to score", P.get("btts"))):
                if p is not None and lab not in seen: line(m["id"], lab, lab, "yes" if lab == "Both teams to score" else "match result", p, "res", b=0.45 <= p <= 0.72 and not fd)
        markets = [["goal", "Anytime goal", "anytime goal"], ["assist", "Anytime assist", "anytime assist"], ["ga", "To score or assist", "to score or assist"], ["shots", "Shots", "{n}+ shots"], ["sot", "Shots on target", "{n}+ shots on target"], ["res", "Result", ""]]
        lead = "goal"; nxt = {(p["id"], p.get("match")) for p in next_match_players(B)}
        byp = {}
        for l in s_legs(B, every=True):
            p = l["p"]
            if p.get("match") in gi and 0.03 <= l["ch"] <= 0.985: byp.setdefault((p["id"], p.get("match")), []).append(l)
        for (pid, mid), L in sorted(byp.items(), key=lambda kv: -(kv[1][0]["p"].get("p_goal") or 0)):
            p = L[0]["p"]; g = games[gi[mid]]; mk = {}; fdo = {}
            for l in L:
                o = fd_leg(sport, B, l); fi = fd_leg_ids(sport, B, l)
                if o is not None and l["s"] in ("goal", "assist"): fdo[l["s"]] = o
                mk.setdefault(l["s"], []).append([l["ln"], round(l["ch"], 3)] + ([o] + (list(fi) if fi else []) if o is not None else []))
            # 12/2: "to score or assist" has no saved FanDuel price (the odds service does not carry the market). What FanDuel's own scorer and
            # assist prices for him work out to rides along as `eg` - shown in words as an estimate, never as his price, never in the slip's sums
            eg = XI.either_price(fdo.get("goal"), fdo.get("assist")) if ("ga" in mk and len(mk["ga"][0]) < 3) else None       # only where FanDuel's own price for the leg is not saved
            st = (p.get("status") or {}).get("tag") if isinstance(p.get("status"), dict) else None
            xi = {"start": "XI", "bench": "Bench"}.get(p.get("xi"))
            fn = re.search(r'data-fn="([^"]*)"', XI.row_attrs(B, p, MB.get(mid), XI.espn_ids(B)))       # his full name, folded, for the pitch's own check with ESPN (a near match, Premier League only)
            pl.append({"id": pid, "n": s_name(p), "r": p.get("role") or p.get("pos") or "", "g": gi[mid], "s": 0 if p["team"] == g["a"] else 1, "mk": mk, **({"tg": st or xi} if (st or xi) else {}), **({"fn": fn.group(1)} if fn else {}), **({"eg": [eg, fdo["goal"], fdo["assist"]]} if eg is not None else {})})
            if (pid, mid) in nxt and p.get("xi") != "no":
                for s, R in mk.items():
                    # "to score or assist" stays out of Best legs (12/2, with its first real prices): FanDuel prices it far short of the
                    # model's fair price for nearly every player (Tottenham v Fulham: its prices add up to 8.0 players doing it, the model's
                    # to 4.9, a 2.4-goal match gives about 4), so "priced like a main line, most likely first" would list legs the model
                    # itself rates poor value. The weekly grade (fd_grade) now covers the leg; revisit with its record.
                    if s == "ga": continue
                    # best legs: with a FanDuel price, the ones priced like a main line (-200 to +150); without, the model's 50 to 72%
                    c = [i for i, r in enumerate(R) if ((-200 <= r[2] <= 150) if len(r) > 2 else (0.5 <= r[1] <= 0.72 and not FD.get(mid)))]
                    if c:
                        k = max(c, key=lambda i: R[i][1]); best.append((R[k][1], len(pl) - 1, s, k))
        best_note = "priced like a main line at FanDuel where its price is saved, most likely first" if FD else "the model's 50 to 72% legs, most likely first"
    best.sort(key=lambda b: -b[0]); seen = set(); bl = []
    for _, pi, s, k in best:
        if pi in seen: continue
        seen.add(pi); bl.append([pi, s, k])
        if len(bl) >= 40: break
    data = json.dumps({"sport": sport, "name": NAME[sport], "games": games, "lines": lines, "pl": pl, "markets": markets, "best": bl, "lead": lead, "idg": idg}, separators=(",", ":"), ensure_ascii=False)
    intro = ('Game lines only (Tennessee does not allow bets on college athletes), each at the book\'s own chance: a spread or a total is a coin flip at its number. '
             if kind == "cfb" else 'Every leg the model prices' + (', with FanDuel\'s price and the gap to the model where it is saved (Premier League)' if kind == "soccer" else '') + '. Open a game, pick a player, and slide a market to the line you want. ')
    body = ('<p class="sppre"><b>' + E(NAME[sport]) + ' Parlay Builder.</b> ' + intro + 'The slip shows the chance of the whole thing, its fair price and the edge against your book\'s price, and follows you to the boards.</p>'
            f'<div class="bsec"><b>Best legs</b><small>{E(best_note)} · swipe</small></div><div id="bbest"></div>'
            '<div class="bsec"><b>Bet by market</b><small>one market in every game · tap again to clear</small></div>'
            '<div id="bmk">' + "".join(f'<button type="button" data-m="{E(k)}">{E(lab)}</button>' for k, lab, _ in markets) + '</div>'
            '<div class="spsrch"><input type="search" id="bldq" placeholder="Find a player" aria-label="Find a player"></div>'
            f'<div id="bgames"></div><script>window.__BLD = {data};</script>' + SS.block(sport, always=True)
            + ((XI.script(XI.data(B, XI.ESPN[sport], XI.espn_ids(B))) + XI.XI_JS) if kind == "soccer" else ""))
    return shell(sport, "build/", "Parlay Builder", f"The {NAME[sport]} Parlay Builder: the best legs, every market and every game, sliders across each line, and a slip with its chance, fair price and edge.", body, js=BUILD_JS,
                 css=SS.css() + BUILD_CSS + (XI.XI_CSS + XI_BUILD_CSS if kind == "soccer" else ""))


# ============================================================ one Today for every sport (owner 12/1 9:39 AM: "Create a today page that encompasses every sport")
# /today/ stays the NFL's page (build_today.py); this puts an "Every sport today" section on it: each sport's games on the reader's day
# (America/Chicago, picked in the browser like the NFL cards), the model's read of each game and its strongest leg, with links to the
# sport's preview and board. Written into out/today.html before build_site.py places it.
def today_data():
    out = []
    for sport in KIND:
        if not have().get(sport): continue
        try: B = legal(sport, json.load(open(os.path.join(OUT, f"{sport}_board.json"), encoding="utf-8")))
        except Exception: continue
        kind = KIND[sport]; r = root(sport); G = []
        if kind == "nba":
            best = {}
            for l in nba_legs(B):
                if 0.6 <= l["ch"] <= 0.9:
                    k = l["p"].get("game")
                    if k not in best or (l["ln"] / FLOOR[l["s"]], l["ch"]) > (best[k]["ln"] / FLOOR[best[k]["s"]], best[k]["ch"]): best[k] = l
            for g in B["games"]:
                pa, ph = (g.get("proj") or {}).get(g["away"]), (g.get("proj") or {}).get(g["home"])
                read = "" if pa is None or ph is None else (f'{g["home"] if ph >= pa else g["away"]} by {abs(ph - pa):.1f}, {pa + ph:.0f} total')
                b = best.get(g["id"]); leg = f'{b["p"]["name"]} {b["ln"]}+ {b["word"]}' if b else ""
                G.append({"ko": g.get("tip"), "t": g.get("tipct"), "a": g["away"], "h": g["home"], "read": read, "leg": leg, "pct": round(b["ch"] * 100) if b else None,
                          "u": r + "previews/#" + g["key"], "st": g.get("state")})
        elif kind == "soccer":
            for m in B.get("matches") or []:
                P = m.get("p") or {}
                fav = max((("home", m["home"] + " win"), ("draw", "Draw"), ("away", m["away"] + " win")), key=lambda x: P.get(x[0]) or 0)
                ps = sorted([p for p in B.get("players") or [] if p.get("match") == m["id"]], key=lambda p: -(p.get("p_goal") or 0))
                G.append({"ko": m.get("ko"), "t": m.get("koct"), "a": m["away"], "h": m["home"], "read": f'{fav[1]} {pct(P.get(fav[0]))}, over 2.5 {pct(P.get("over25"))}',
                          "leg": (s_name(ps[0]) + " to score") if ps else "", "pct": round(ps[0]["p_goal"] * 100) if ps and ps[0].get("p_goal") else None,
                          "u": r + "previews/#" + m["key"], "st": m.get("state"), "home_first": True})
        else:
            for g in B["games"]:
                L = g.get("line") or {}
                G.append({"ko": g.get("ko"), "t": g.get("koct"), "a": g["away"], "h": g["home"], "read": " · ".join(x for x in (L.get("details") or "", f'O/U {L["total"]}' if L.get("total") else "") if x),
                          "leg": "", "pct": None, "u": r + "previews/#" + g["key"], "st": g.get("state")})
        if G: out.append({"k": sport, "n": SHORT.get(sport, sport), "full": NAME.get(sport, sport), "r": r, "g": G})
    return out


TODAY_CSS = r"""
.tdsp .tdspt{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:0 0 10px} .tdsp .tdspt::-webkit-scrollbar{display:none}
.tdsp .tdspt button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--ink);background:none;border:1.5px solid var(--line);border-radius:999px;padding:7px 13px;min-height:36px;cursor:pointer}
.tdsp .tdspt button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)} .tdsp .tdspt button i{font-style:normal;opacity:.65;margin-left:5px}
.tdsp .tdspl{display:grid;gap:8px} .tdsp .tdspg{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:4px 12px;align-items:center;padding:11px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:inherit;text-decoration:none}
.tdsp .tdspg .k{font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.05em;text-transform:uppercase;color:var(--mute);min-width:62px}
.tdsp .tdspg .m{min-width:0} .tdsp .tdspg .m b{font-family:var(--display);font-weight:800;font-size:17px;letter-spacing:.01em} .tdsp .tdspg .m small{display:block;color:var(--mute);font-size:12.5px;margin-top:2px;line-height:1.35}
.tdsp .tdspg .p{text-align:right;font-family:var(--display);font-weight:800;font-size:20px;font-variant-numeric:tabular-nums} .tdsp .tdspg .p small{display:block;font-family:var(--body);font-weight:500;font-size:11px;color:var(--mute)}
.tdsp .tdspg.live .k{color:var(--red)} .tdsp .tdspg.post{opacity:.6}
.tdsp .tdspmore{display:block;margin-top:10px;font-size:13px;color:var(--ink)}
.tdsp .tdspall{font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);background:none;border:1px dashed var(--line);border-radius:12px;padding:11px 12px;min-height:44px;cursor:pointer;width:100%}
"""

TODAY_JS = r"""(function(){
  var D = window.__TDSP, box = document.getElementById('tdsp'); if(!D || !box || !D.length) return;
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function ct(d){ try { return new Date(d).toLocaleDateString('en-CA', {timeZone: 'America/Chicago'}); } catch(e){ return ''; } }
  var now = new Date(), today = ct(now), pick = null;
  try { pick = localStorage.getItem('bs_sport'); } catch(e){}
  /* the reader's day; a sport with nothing today shows its next day with games */
  var S = D.map(function(s){ var days = {}; s.g.forEach(function(g){ var d = ct(g.ko); if(d && d >= today) (days[d] = days[d] || []).push(g); });
    var ks = Object.keys(days).sort(), d = ks[0]; return {s: s, day: d, g: d ? days[d].sort(function(a, b){ return String(a.ko).localeCompare(String(b.ko)); }) : []}; }).filter(function(x){ return x.g.length; });
  if(!S.length){ box.hidden = true; return; }
  S.sort(function(a, b){ return (a.day === today ? 0 : 1) - (b.day === today ? 0 : 1) || a.day.localeCompare(b.day); });
  var on = S.some(function(x){ return x.s.k === pick; }) ? pick : S[0].s.k, all = {}, SHOW = 3;
  /* 12/1: the list ran to every game of the night (eight NBA games = 1,037px) and pushed the home past its 6.5-screen limit. Three rows now -
     live first, then what is to come, finished games last - and one button opens the rest in place. */
  function rank(g){ return g.st === 'in' ? 0 : g.st === 'post' ? 2 : 1; }
  S.forEach(function(x){ x.g.sort(function(a, b){ return rank(a) - rank(b) || String(a.ko).localeCompare(String(b.ko)); }); });
  function draw(){ var x = S.filter(function(y){ return y.s.k === on; })[0], rows = all[on] ? x.g : x.g.slice(0, SHOW), left = x.g.length - rows.length;
    box.querySelector('.tdspt').innerHTML = S.map(function(y){ return '<button type="button" data-k="' + y.s.k + '" class="' + (y.s.k === on ? 'on' : '') + '">' + E(y.s.n) + '<i>' + y.g.length + '</i></button>'; }).join('');
    var when = x.day === today ? 'Today' : new Date(x.day + 'T12:00:00').toLocaleDateString('en-US', {weekday: 'long', month: 'numeric', day: 'numeric'});
    box.querySelector('.tdspl').innerHTML = rows.map(function(g){ var t = new Date(g.ko), tm = isNaN(t) ? (g.t || '') : t.toLocaleTimeString('en-US', {hour: 'numeric', minute: '2-digit', timeZone: 'America/Chicago'});
      var title = g.home_first ? (E(g.h) + ' v ' + E(g.a)) : (E(g.a) + ' @ ' + E(g.h)), live = g.st === 'in', post = g.st === 'post';
      return '<a class="tdspg' + (live ? ' live' : post ? ' post' : '') + '" href="' + E(g.u) + '"><span class="k">' + (live ? 'Live' : post ? 'Final' : E(tm)) + '</span><span class="m"><b>' + title + '</b><small>' + E(g.read)
        + (g.leg ? ' · ' + E(g.leg) : '') + '</small></span><span class="p">' + (g.pct != null ? g.pct + '%<small>model</small>' : '') + '</span></a>'; }).join('')
      + (left > 0 ? '<button type="button" class="tdspall">Show all ' + x.g.length + ' games</button>' : '');
    box.querySelector('.tdsph small').textContent = x.s.full + ' · ' + when;
    box.querySelector('.tdspmore').innerHTML = '<a href="' + E(x.s.r) + '">All ' + E(x.s.n) + ' boards</a> · <a href="' + E(x.s.r) + 'best/">Model\'s Best</a> · <a href="' + E(x.s.r) + 'live/">Live</a>'; }
  box.addEventListener('click', function(e){ if(e.target.closest('.tdspall')){ all[on] = 1; draw(); return; } var b = e.target.closest('.tdspt button'); if(!b) return; on = b.getAttribute('data-k'); draw(); });
  box.hidden = false; draw();
})();"""


def today_section():
    D = today_data()
    if not D: return ""
    return (f'<style>{TODAY_CSS}</style><section class="sec tdsp" id="tdsp" hidden><h2 class="t tdsph">Every sport today <small class="tsub"></small></h2>'
            f'<div class="tdspt" role="tablist" aria-label="Sport"></div><div class="tdspl"></div><p class="tdspmore"></p>'
            f'<p class="none" style="margin-top:6px;font-size:12px">NBA and soccer: the model\'s strongest read per game (a chance, not an edge, until FanDuel prices are saved). College football: the book\'s line.</p></section>'
            f'<script>window.__TDSP = {json.dumps(D, separators=(",", ":"))};</script><script>{TODAY_JS}</script>')


def patch_today():
    p = os.path.join(OUT, "today.html")
    if not os.path.exists(p): return "no out/today.html"
    h = open(p, encoding="utf-8").read()
    h = re.sub(r"<!--sp:today-->.*?<!--/sp:today-->", "", h, flags=re.S)       # a second run replaces, never stacks
    sec = today_section()
    if not sec: return "no sport boards"
    mk = '<section class="sec" id="tdyou"'
    if mk not in h: return "the Today page has no place for it"
    h = h.replace(mk, f"<!--sp:today-->{sec}<!--/sp:today-->\n" + mk, 1)
    open(p, "w", encoding="utf-8").write(h)
    return f"every sport today: {len(today_data())} sports"


# ============================================================ writing them
def s_stocks(sport, B):
    """the soccer Stock Market (owner 12/1): whose shooting is up or down - his last five games' shots per 90 against his season's -
    with his goals and assists in the run and what the model gives him next. The last eight games already nudge the model (form)."""
    T, col, M = s_ctx(B); xs = []
    for p in next_match_players(B):
        rec = p.get("recent") or []; mn = sum(r[2] for r in rec); per = p.get("per90") or {}
        if len(rec) < 3 or mn < 180 or not per.get("shots"): continue
        sh5 = 90.0 * sum(r[5] for r in rec) / mn; gi = sum(r[3] + r[4] for r in rec)
        xs.append((sh5 - per["shots"], sh5, gi, p))
    def rows(L):
        return "".join(f'<tr><td><b>{E(s_name(p))}</b><small>{badge(p["team"], col(p["team"]))} {E(p["team"])} · {E(p.get("role") or p.get("pos") or "")} · next {"vs" if p.get("home") else "@"} {E(p.get("opp") or "")}</small></td>'
                       f'<td>{(p.get("per90") or {}).get("shots", 0):.1f}</td><td><b>{sh5:.1f}</b></td><td><b style="color:var(--{"good" if d > 0 else "bad"})">{d:+.1f}</b></td><td>{gi}</td><td>{pct(p.get("p_goal"))}</td></tr>'
                       for d, sh5, gi, p in L)
    head = '<thead><tr><th>Player</th><th>Season</th><th>Last 5</th><th>+/-</th><th>G+A</th><th>Goal</th></tr></thead>'
    up = sorted([x for x in xs if x[0] >= 0.6], key=lambda x: -x[0])[:25]; dn = sorted([x for x in xs if x[0] <= -0.6], key=lambda x: x[0])[:20]
    hot = sorted([x for x in xs if x[2] >= 3], key=lambda x: (-x[2], -x[0]))[:15]
    body = ('<p class="sppre">Whose stock is moving: shots per 90 minutes this season against his last five games, his goals and assists in that run (G+A), and his chance to score next. '
            'Form already moves the model a little (his last eight games nudge his numbers), so "Goal next" has the run in it.</p>'
            f'<h2 class="sph2">Rising <small>shooting more lately</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(up)}</tbody></table></div>'
            f'<h2 class="sph2">On a run <small>3+ goals and assists in his last five</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(hot)}</tbody></table></div>'
            f'<h2 class="sph2">Falling <small>shooting less</small></h2><div class="spcard"><table class="sptbl">{head}<tbody>{rows(dn)}</tbody></table></div>')
    return shell(sport, "stocks/", "Stock Market", f"{NAME[sport]} stock market: whose shooting is rising or falling over the last five games, who is on a scoring run, and his chance next.", body)


def dec_of(o):
    o = float(o); return 1 + o / 100 if o > 0 else 1 + 100 / -o


SHOP_CSS = """
.shopm{max-width:1360px;margin:0 auto 12px} .shopm h2{margin:0 0 6px;font-family:var(--display);font-weight:800;font-size:19px;letter-spacing:.01em;display:flex;align-items:center;flex-wrap:wrap;gap:4px 8px}
.shopm h2 small{font-family:var(--body);font-weight:500;font-size:12.5px;letter-spacing:0;color:var(--mute)}
.shopm .sptbl td.best{font-weight:700;color:var(--ink)} .shopm .sptbl td.best::after{content:"best";display:inline-block;margin-left:5px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--good);vertical-align:1px}
.shopm .sptbl td.none{color:var(--mute)} .shopm .sptbl td.same{color:var(--ink)}
.shopm .hold{margin:8px 0 2px;font-size:12.5px;line-height:1.45;color:var(--mute)} .shopm .hold b{color:var(--ink)}
.shopm a.fdl{color:var(--ink);font-size:12px;text-underline-offset:2px;display:inline-block;padding:4px 0}
@media (max-width:560px){ .shopm .sptbl{font-size:13px} .shopm .sptbl td,.shopm .sptbl th{padding-left:4px;padding-right:4px} }
"""


def s_shop(sport, B):
    """Line shop (roadmap item 9): the match result at the two books whose prices are in reach - FanDuel's saved price and DraftKings' as
    ESPN's scoreboard shows it - side by side, the better one marked, with the model's chance and what each book keeps on the market."""
    T, col, M = s_ctx(B); FD = fd_prices(sport, B); cards = []; both = 0; fdb = dkb = tie = 0
    for m in sorted([m for m in s_matches(B) if m.get("state") == "pre"], key=lambda m: m.get("ko") or ""):
        fd = FD.get(m["id"]) or {}; h2h = fd.get("h2h") or {}; dk = m.get("line") or {}; P = m.get("p") or {}
        trip = [("home", f'{m["home"]} to win', h2h.get("home"), dk.get("home_ml")), ("draw", "Draw", h2h.get("draw"), dk.get("draw_ml")), ("away", f'{m["away"]} to win', h2h.get("away"), dk.get("away_ml"))]
        if not any(a is not None or b is not None for _k, _l, a, b in trip): continue
        two = all(a is not None and b is not None for _k, _l, a, b in trip); both += two
        rows = ""; bestimp = []
        for k, lab, a, b in trip:
            da, db = (dec_of(a) if a is not None else 0), (dec_of(b) if b is not None else 0)
            ca = "none" if a is None else "best" if (b is not None and da > db + 1e-9) else "same" if (b is not None and abs(da - db) <= 1e-9) else ""
            cb = "none" if b is None else "best" if (a is not None and db > da + 1e-9) else "same" if (a is not None and abs(da - db) <= 1e-9) else ""
            if two: fdb += ca == "best"; dkb += cb == "best"; tie += ca == "same"
            top = a if da >= db else b
            if top is not None: bestimp.append(implied(top))
            ch = P.get(k); edge = (ch - implied(top)) if (ch is not None and top is not None) else None
            ids = fd_line_ids(m, fd, lab)
            link = (f'<small><a class="fdl" href="https://sportsbook.fanduel.com/addToBetslip?marketId[0]={E(ids[0])}&selectionId[0]={E(ids[1])}" target="_blank" rel="noopener" '
                    f'aria-label="Add {E(lab)} to your FanDuel betslip">Add at FanDuel</a></small>') if (ids and a is not None and cb != "best") else ""      # not offered where DraftKings pays more
            rows += (f'<tr><td><b>{E(lab)}</b>{link}</td><td class="{ca}">{E(am(a)) if a is not None else "–"}</td><td class="{cb}">{E(am(b)) if b is not None else "–"}</td>'
                     f'<td>{pct(ch)}<small>{("edge " + ("+" if edge >= 0 else "−") + f"{abs(edge) * 100:.1f}") if edge is not None else ""}</small></td></tr>')
        hold = lambda xs: (sum(xs) - 1) if len(xs) == 3 and all(x is not None for x in xs) else None
        hf = hold([implied(a) if a is not None else None for _k, _l, a, _b in trip]); hd = hold([implied(b) if b is not None else None for _k, _l, _a, b in trip]); hb = hold(bestimp) if two else None
        bits = []
        if hf is not None: bits.append(f"FanDuel keeps <b>{hf * 100:.1f}%</b> of this market")
        if hd is not None: bits.append(f"DraftKings <b>{hd * 100:.1f}%</b>")
        note = ", ".join(bits) + ("." if bits else "")
        if hb is not None: note += f" Taking the better price on each outcome leaves <b>{hb * 100:.1f}%</b>."
        if not two: note += " Only one book has this match priced so far." if (hf is None) != (hd is None) else ""
        cards.append(f'<section class="shopm" data-g="{E(m["id"])}"><h2>{badge(m["home"], col(m["home"]))} {E(m["home"])} v {E(m["away"])} {badge(m["away"], col(m["away"]))} <small>{E(m.get("koct") or "")}</small></h2>'
                     f'<div class="spcard"><table class="sptbl"><thead><tr><th>Match result</th><th>FanDuel</th><th>DraftKings</th><th>Model</th></tr></thead><tbody>{rows}</tbody></table>'
                     f'<p class="hold">{note}</p></div></section>')
    at = max([str(v.get("at") or "") for v in FD.values()] or [""])
    n3 = fdb + dkb + tie
    lead = (f'<b>{both}</b> {"match" if both == 1 else "matches"} priced at both books. Of {n3} outcomes, FanDuel has the better price on <b>{fdb}</b>, DraftKings on <b>{dkb}</b>' + (f', level on {tie}' if tie else '') + '. ') if both else ''
    body = (f'<p class="sppre">{lead}The same bet pays differently from book to book; over a season the better price is worth more than most picks. '
            '<b>Model</b> is the chance from the board, <b>edge</b> is that chance less what the better price needs to break even.</p>'
            + ("".join(cards) if cards else '<p class="none">No match on the board has a price saved yet. FanDuel\'s are saved about a day before kick-off.</p>')
            + f'<p class="none" style="max-width:1360px;margin:10px auto 0;font-size:12px">FanDuel: the price BetSweep saved{(" " + E(fmt_ct(at))) if at else ""}. DraftKings: the line on ESPN\'s scoreboard{(" " + E(fmt_ct(B.get("espn_at")))) if B.get("espn_at") else ""}. Both move, so check the app before you bet.</p>')
    return shell(sport, "shop/", "Line shop", f"{NAME[sport]} match result at FanDuel and DraftKings side by side: the better price on each outcome, the model's chance, and what each book keeps.", body, css=SHOP_CSS)


BOOST_SP_JS = r"""(function(){
  var D = window.__BZ, $ = function(i){ return document.getElementById(i); }; if(!D || !$('bzout')) return;
  /* What a leg is worth before a boost: the lower of the model's chance and FanDuel's break-even less a fee. The fee is the 7 per 100 our
     graded NFL legs have paid - this sport's legs are not graded against FanDuel's price yet, and the page says so. */
  var FEE = 0.93, FLOOR = 0.10;
  function dec(o){ return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function am(d){ if(!(d > 1)) return ''; return d >= 2 ? '+' + Math.round((d - 1) * 100) : '−' + Math.round(100 / (d - 1)); }
  function amo(o){ return o > 0 ? '+' + o : '−' + (-o); }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function money(x){ return (x < 0 ? '−$' : '$') + Math.abs(x).toFixed(2); }
  function boosted(d, b){ return 1 + (d - 1) * (1 + b); }
  function find(o){
    var now = Date.now(), by = {};
    D.legs.forEach(function(l){ var g = D.games[l.g]; if(!g || (g.ko && g.ko <= now)) return; if(!o.gl && l.gl) return; if(!o.pl && !l.gl) return;
      var d = dec(l.o); if(o.minLeg != null && d < dec(o.minLeg) - 1e-9) return; var pe = Math.min(l.p, FEE / d); (by[l.g] = by[l.g] || []).push({l: l, d: d, pe: pe, v: pe * d}); });
    var gs = Object.keys(by), per = o.n >= 5 ? 3 : o.n === 4 ? 6 : 99;
    gs.forEach(function(g){ var a = by[g].slice().sort(function(x, y){ return (y.v - x.v) || (y.pe - x.pe); }).slice(0, per), b = by[g].slice().sort(function(x, y){ return y.pe - x.pe; }).slice(0, 2);
      b.forEach(function(x){ if(a.indexOf(x) < 0) a.push(x); }); by[g] = a; });
    if(gs.length < o.n) return {games: gs.length};
    var minD = o.minTot != null ? dec(o.minTot) : 0, best = null, safe = null, pick = [];
    function rec(i, left, P, Dd){
      if(left === 0){ if(Dd < minD - 1e-9) return; var ev = P * boosted(Dd, o.b) - 1;
        if(P >= FLOOR && (!best || ev > best.ev + 1e-12)) best = {ev: ev, P: P, D: Dd, legs: pick.slice()};
        if(!safe || P > safe.P + 1e-12) safe = {ev: ev, P: P, D: Dd, legs: pick.slice()}; return; }
      if(gs.length - i < left) return;
      rec(i + 1, left, P, Dd);
      var a = by[gs[i]]; for(var k = 0; k < a.length; k++){ pick.push(a[k].l); rec(i + 1, left - 1, P * a[k].pe, Dd * a[k].d); pick.pop(); }
    }
    rec(0, o.n, 1, 1);
    return {best: best, safe: safe, games: gs.length};
  }
  function fd(legs){ return 'https://sportsbook.fanduel.com/addToBetslip?' + legs.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fm) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fs); }).join('&'); }
  function verdict(ev0, ev1){
    var a = 'Per $10 staked, over time: <b class="' + (ev0 >= 0 ? 'up' : 'dn') + '">' + money(ev0 * 10) + '</b> without the boost, <b class="' + (ev1 >= 0 ? 'up' : 'dn') + '">' + money(ev1 * 10) + '</b> with it (the boost is worth ' + money((ev1 - ev0) * 10) + '). ';
    return a + (ev1 >= 0.005 ? '<b class="up">The boost puts this one in front.</b>' : ev1 >= -0.03 ? '<b>About even with the boost.</b> As good as a boost gets on this board.' : '<b class="dn">Still behind, even boosted.</b> A bigger boost or a shorter slip would be needed.'); }
  function card(title, sub, r, b, cls){
    var bd = boosted(r.D, b);
    return '<section class="card ' + cls + '"><h2 class="brush">' + title + ' <small>' + sub + '</small></h2><ul class="legs">' +
      r.legs.map(function(l){ return '<li><b>' + esc(l.t) + '<small class="bzm">' + esc(D.games[l.g].at) + '</small></b><span>' + Math.round(Math.min(l.p, FEE / dec(l.o)) * 100) + '% · ' + amo(l.o) + '</span></li>'; }).join('') + '</ul>' +
      '<div class="nums"><div><small>Pays</small><b><s>' + am(r.D) + '</s>' + am(bd) + '</b></div><div><small>All hit</small><b>about ' + Math.round(r.P * 100) + '%</b></div></div>' +
      '<p class="verd">' + verdict(r.P * r.D - 1, r.ev) + '</p>' +
      '<a class="bsbtn" href="' + esc(fd(r.legs)) + '" target="_blank" rel="noopener">Open on FanDuel <small>' + am(r.D) + ' before the boost</small></a></section>';
  }
  function same(a, b){ return a && b && a.legs.length === b.legs.length && a.legs.every(function(l, i){ return l === b.legs[i]; }); }
  function run(){
    var out = $('bzout');
    var o = {b: (+$('bzb').value) / 100, n: +$('bzn').value, minLeg: $('bzleg').value === '' ? null : +$('bzleg').value, minTot: $('bztot').value === '' ? null : +$('bztot').value, gl: $('bzgl').checked, pl: $('bzpl').checked};
    if(!o.gl && !o.pl){ out.innerHTML = '<p class="none">Tick match lines, player legs, or both.</p>'; return; }
    var r = find(o);
    if(!r.safe){ out.innerHTML = '<p class="none">' + (r.games < o.n ? 'Only ' + r.games + ' match' + (r.games === 1 ? ' has' : 'es have') + ' a FanDuel price that fits, so a ' + o.n + '-leg slip from different matches is not there yet. FanDuel’s prices are saved about a day before kick-off. Try fewer legs.' : 'No ' + o.n + '-leg slip on this board clears those prices. Loosen one of the rules.') + '</p>'; return; }
    var h = '<p class="rule">A boost is paid on your winnings, not your stake, so it does more on a longer price. One leg per match, so the price is simply the legs multiplied.</p>';
    h += card('Most likely to land', 'inside these rules', r.safe, o.b, 'best');
    if(r.best && !same(r.best, r.safe) && r.best.ev > r.safe.ev + 0.005) h += card('More boost for the risk', 'longer price, still lands 1 in 10 or better', r.best, o.b, '');
    out.innerHTML = h;
  }
  ['bzb', 'bzn', 'bzleg', 'bztot', 'bzgl', 'bzpl'].forEach(function(i){ $(i).addEventListener('change', run); });
  run();
})();"""


def s_boost(sport, B):
    """Boost finder (roadmap item 9), the NFL page's method on this sport's FanDuel-priced legs: one leg per match, a leg's chance is the lower
    of the model's and FanDuel's break-even less the fee, and the page finds the slip closest to fair before the boost."""
    import build_boost as BZ
    T, col, M = s_ctx(B); FD = fd_prices(sport, B); legs = []; games = {}; PER = 8
    by = {}
    for l in s_legs(B):
        o = fd_leg(sport, B, l); ids = fd_leg_ids(sport, B, l)
        if o is None or not ids or l["ch"] is None or not (-600 <= o <= 600): continue
        by.setdefault(l["p"].get("match"), []).append({"t": f'{s_name(l["p"])} {l["word"][0].lower() + l["word"][1:]}', "k": (l["p"]["id"], l["s"]), "gl": 0, "o": int(o), "p": round(l["ch"], 4), "fm": ids[0], "fs": ids[1]})
    for m in s_matches(B):
        if m.get("state") != "pre": continue
        fd = FD.get(m["id"]) or {}; pool = []
        if not fd: continue
        for lab, ch, _imp, o in line_markets(dict(m), dc=True, fd=fd):
            ids = fd_line_ids(m, fd, lab)
            if o is None or not ids or ch is None or not (-600 <= o <= 600) or m.get("_book") == "DraftKings": continue
            pool.append({"t": lab, "k": ("line", lab), "gl": 1, "o": int(o), "p": round(ch, 4), "fm": ids[0], "fs": ids[1]})
        pool += by.get(m["id"], [])
        pool.sort(key=lambda x: -(x["p"] * dec_of(x["o"]))); seen = set(); n = 0
        for x in pool:
            if x["k"] in seen: continue          # one rung per player and stat: the one closest to fair
            seen.add(x["k"]); n += 1; legs.append({"t": x["t"], "g": m["id"], "gl": x["gl"], "o": x["o"], "p": x["p"], "fm": x["fm"], "fs": x["fs"]})
            if n >= PER: break
        if n:
            try: ko = int(dt.datetime.fromisoformat(str(m.get("ko")).replace("Z", "+00:00")).timestamp() * 1000)
            except Exception: ko = 0
            games[m["id"]] = {"at": f'{m["home"]} v {m["away"]}', "ko": ko}
    data = {"legs": legs, "games": games}
    form = ('<section class="card"><h2 class="brush">Your boost</h2><div class="bzform">'
            '<label>Boost<select id="bzb"><option value="10">10%</option><option value="20">20%</option><option value="25" selected>25%</option><option value="30">30%</option><option value="33">33%</option><option value="40">40%</option><option value="50">50%</option><option value="100">100%</option></select></label>'
            '<label>Legs<select id="bzn"><option>2</option><option selected>3</option><option>4</option><option>5</option></select></label>'
            '<label>Each leg at least<select id="bzleg"><option value="">any price</option><option value="-500">-500</option><option value="-300">-300</option><option value="-200">-200</option><option value="-150">-150</option><option value="100">+100</option></select></label>'
            '<label>Slip total at least<select id="bztot"><option value="">any price</option><option value="100">+100</option><option value="200">+200</option><option value="300">+300</option><option value="400">+400</option><option value="500">+500</option><option value="1000">+1000</option></select></label>'
            '<label class="chk"><input type="checkbox" id="bzgl" checked> Match lines: result, double chance, both teams to score</label>'
            '<label class="chk"><input type="checkbox" id="bzpl" checked> Player legs: goals, assists, shots</label></div>'
            f'<p class="fine">{len(legs)} FanDuel-priced legs over {len(games)} {"match" if len(games) == 1 else "matches"}. '
            + (f'{E(fd_said(sport))} So a leg\'s chance here is the lower of the model\'s number ' if fd_said(sport) else f'{E(NAME[sport])} legs are not graded against FanDuel\'s price yet, so a leg\'s chance here is the lower of the model\'s number ')
            + 'and FanDuel\'s break-even less the fee our graded NFL legs have paid (about 7 per 100). No slip shows a profit before the boost.</p></section>')
    body = (f'<div class="bz"><p class="sub" style="margin:0 4px 14px">A boost is the one time the book gives some of its fee back. Spend it on the slip that was closest to fair to begin with.</p>{form}<div id="bzout"></div>'
            '<p class="foot">The chances are the model\'s, not guarantees. A boost has rules of its own (max stake, which markets, when it expires): read them in the app. 21+ | Gamble responsibly.</p></div>'
            f'<script>window.__BZ = {json.dumps(data, separators=(",", ":"), ensure_ascii=False)};</script>')
    css = BZ.CSS + "\n.bz{margin-top:0} .bz .legs li b small.bzm{display:block;font-weight:500;font-size:12px;color:var(--mute)}"
    return shell(sport, "boost/", "Boost finder", f"Got a FanDuel profit boost? Set its rules and BetSweep finds the {NAME[sport]} slip closest to fair before the boost, so the boost does the most work.", body, js=BOOST_SP_JS, css=css)


WRITERS = {
    "nba": {"previews/": nba_previews, "news/": nba_news, "best/": nba_best, "trends/": nba_trends, "players/": nba_players, "teams/": nba_teams,
            "mismatches/": nba_mismatch, "first/": nba_first, "usage/": nba_usage, "benefits/": nba_benefits},
    "soccer": {"previews/": s_previews, "news/": s_news, "best/": s_best, "trends/": s_trends, "players/": s_players, "teams/": s_teams,
               "mismatches/": s_mismatch, "first/": s_first, "pairs/": s_pairs, "usage/": s_usage, "shop/": s_shop, "boost/": s_boost},
    "cfb": {"previews/": c_previews, "teams/": c_teams, "teasers/": c_teasers},
}
TCSS = HOME_CSS = ""


def results(sport):
    """What a saved slip is graded from (owner 12/1: one slip across every sport; sport_slip.XJS grades it on the device): the finals and
    the players' lines of the last few graded days, from the files the feeds-sports job already keeps for this sport's own record.
    {"at", "g": {game id: [home score, away score, home, away]}, "p": {"player id|game id": {stat: n} or {"dnp": 1}}, "rows": [game ids
    whose players are in]} - a game in "g" but not in "rows" has its final and is still waiting for player results."""
    kind = KIND[sport]; fd = FEED_DIR[sport]; out = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "g": {}, "p": {}, "rows": []}
    if not CLONE: return out
    try:
        if kind == "cfb":
            for r in (feed_json(f"{fd}/record.json") or {}).get("rows") or []:
                f = r.get("final") or []
                if len(f) == 2 and r.get("id"): out["g"][str(r["id"])] = [f[1], f[0], r.get("home"), r.get("away")]
            return out
        files = [f for f in sorted(feed_ls(sport, "")) if os.path.basename(f).startswith("graded-")][-6:]
        for f in files:
            G = feed_json(f) or {}
            for gid, g in (G.get("games") or G.get("matches") or {}).items():
                gid = str(gid); fin = g.get("final") or {}
                if kind == "nba":
                    a_, _, h_ = str(g.get("key") or "").partition("-")
                    if h_ in fin and a_ in fin: out["g"][gid] = [int(float(fin[h_])), int(float(fin[a_])), h_, a_]
                elif "home" in fin and "away" in fin and not g.get("beyond"):
                    out["g"][gid] = [int(fin["home"]), int(fin["away"]), g.get("home"), g.get("away")]
                if g.get("rows") is None or gid not in out["g"]: continue
                out["rows"].append(gid)
                for r in g["rows"]:
                    k = f'{r.get("id")}|{gid}'
                    if kind == "nba":
                        out["p"][k] = {"dnp": 1} if r.get("dnp") else {s_: (r.get(s_) or [None, None, None])[2] for s_ in ("pts", "reb", "ast", "fg3")}
                    else:
                        got = r.get("got") or {}
                        out["p"][k] = ({"g": got["g"], "a": got.get("a", 0), "sh": got.get("sh"), "sot": got.get("sot")} if "g" in got else {"u": 1}) if got.get("min") else {"dnp": 1}      # "u": he came on as a substitute and the record keeps only his minutes
    except Exception as e:
        print(f"{sport}: results for saved slips not built - {type(e).__name__}: {e}")
    return out


def write_sport(sport):
    B = legal(sport, json.load(open(os.path.join(OUT, f"{sport}_board.json"), encoding="utf-8")))
    kind = KIND[sport]; d = os.path.join(OUT, "sp", sport); os.makedirs(d, exist_ok=True)
    made = []
    for slug, _f, title, _l, kinds in pages_for(sport):
        if slug == "" or (slug == "stocks/" and kind == "nba"): continue      # those are other builders' pages
        fn = WRITERS[kind].get(slug)
        if slug == "live/": h = live_page(sport, B)
        elif slug == "receipts/": h = receipts(sport, B)
        elif slug == "how/": h = how(sport, B)
        elif slug == "season/": h = season(sport, B)
        elif slug == "badbeats/": h = badbeats(sport, B)
        elif slug == "hunches/": h = hunches(sport, B)
        elif slug == "stocks/": h = s_stocks(sport, B)
        elif slug == "fantasy/": h = fantasy(sport, B)
        elif slug == "lms/": h = lms(sport, B)
        elif slug == "beat/": h = beat(sport, B)
        elif slug == "build/": h = builder(sport, B)
        elif fn is None: raise SystemExit(f"{sport}: the registry lists /{sport}/{slug} but nothing writes it")
        else: h = fn(B) if kind != "soccer" else fn(sport, B)
        open(os.path.join(d, slug.strip("/") + ".html"), "w", encoding="utf-8").write(h); made.append(slug)
    json.dump(results(sport), open(os.path.join(d, "res.json"), "w"), separators=(",", ":"))      # /<sport>/res.json, for grading saved slips
    return made


def main():
    global TCSS, HOME_CSS, CLONE
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]): CLONE = sys.argv[1]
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
        # - and, from 12/2, the time of each match's newest saved FanDuel prices: a pull taken after the elevens is news by itself
        #   (owner: "once lineups come out a lot of Fanduel lines get updated too. That's when people mostly make bets on soccer")
        sp = os.path.join(OUT, f"{sport}_sig.json")
        try:
            S = json.load(open(sp)); S["sig"] = str(S.get("sig")).split("|pages:")[0] + f"|pages:{ver}:" + ",".join(made) + fd_sig(sport); json.dump(S, open(sp, "w"))
        except Exception as e: print(f"{sport}: signature not updated - {e}")
        print(f"{sport} pages: " + ", ".join(f"/{sport}/{s}" for s in made))
    try: print(patch_today())
    except Exception as e: print(f"every sport today: not written - {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
