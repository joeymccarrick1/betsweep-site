"""The line-ups on a pitch, for the soccer boards and the soccer builders.

Owner 12/2 12:41 PM, with a picture of another app's line-up screen (a pitch, each eleven placed by its formation, a photo, shirt
number and name a player): "On our soccer pages, can boards and builder look like this? You'll see stats by clicking on a player.
Also our soccer pages need to update immediately once lineups come out."

What is drawn
  Both elevens on one pitch, the home side at the top playing down, each row a line of its formation. A player is his shirt number on
  his club's colour, his name, and his chance to score or assist. No photographs and no crests: BetSweep has no licence for either
  (the same reason the boards wear lettered badges). Tap a player and his numbers open in a sheet: on a board it is his own row from
  the list (so every + and every chip is the one already on the page), in a builder his markets with their sliders.

Where a starter stands (the same rule here in the page as sports/soccer/roles.py has for the boards)
  1. ESPN's drawn places ("CD-L", "AM-R"), once it has drawn them - some way before kickoff, match by match.
  2. Before that ESPN gives a line (G / D / M / F), a formation and each starter's place in it, 1 to 11. The numbers mean the same
     places every time a formation is used (roles.PLACES, sports/places.py), so a formation the table knows is drawn exactly.
  3. A formation the table has not met: each starter is put on his line by his usual role, and the pitch SAYS so.

Immediately
  The page does not wait for a rebuild. While a match is 95 minutes or less from kickoff and the page has no eleven for it (or only a
  provisional one), it asks ESPN's public summary for that match in the visitor's browser - the same address the live pages read -
  and draws what it gets: a minute apart for the match the visitor has open, three minutes for the others, never when the tab is
  hidden. A starter is tied to his row by ESPN's id where the board's ids are ESPN's (four leagues), by name where they are not (the
  Premier League: the rule is roles.find, written again below and tested against it).

  XI_CSS, XI_JS      the page parts (one script for boards and builders; a builder passes its own way to open a player)
  data(B, league)    a board's line-up data for its page: window.__XI
  row_attrs(B, p)    the attributes a board's player row carries for the pitch
"""
import datetime as dt
import json
import re

from sports.soccer import roles as RL

NEAR_HOURS = 30          # rows of a match this near carry a name for matching ESPN's line-up in the browser (Premier League only)
ESPN = {"epl": "soccer/eng.1", "bundesliga": "soccer/ger.1", "laliga": "soccer/esp.1", "seriea": "soccer/ita.1", "mls": "soccer/usa.1"}     # build_sport_pages.ESPN's soccer rows (tests hold the two together)


def espn_ids(B):
    """the board's player ids are ESPN's own (every league but the Premier League, whose numbers come from a data set with its own)"""
    return (B or {}).get("sport") != "epl"


def _when(s):
    try: return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception: return None


def _hex(c, d):
    return c if re.fullmatch(r"[0-9a-fA-F]{6}", str(c or "")) else d


def _lum(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return 0.2126 * r + 0.7152 * g + 0.0722 * b


TURF = "17432e"          # XI_CSS --turf


def _far(a, b):
    """how far apart two colours are (0 to 441)"""
    return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (0, 2, 4)) ** 0.5


def _ink(c): return "101820" if _lum(c) > 0.45 else "ffffff"


def kit(t, other=None, near=95):
    """The colour a side's discs wear on the pitch: its first colour, unless that is too close to the turf or to the other side's
    (Brentford v Arsenal, 12/2: two reds) - then its second, and failing that white. Like an away kit."""
    c, alt = _hex(t.get("color"), "3a4656").lower(), _hex(t.get("alt"), "f4f6f8").lower()
    clash = lambda x: _far(x, TURF) < 70 or (other is not None and _far(x, other) < near)
    for x in (c, alt, "f4f6f8", "101820"):
        if not clash(x): return x
    return c


def ga(p):
    """a player's chance to score or assist (the model's two chances, taken as separate events), or None"""
    try: return 1.0 - (1.0 - float(p["p_goal"])) * (1.0 - float(p["p_assist"]))
    except Exception: return None


def implied(o):
    """a posted American price as the chance it charges for (the book's cut still in it), or None"""
    try: o = float(o)
    except Exception: return None
    if o == 0: return None
    return 100.0 / (o + 100.0) if o > 0 else -o / (-o + 100.0)


def fair(p):
    """the American price a chance is worth: -150 for 60%, +150 for 40%"""
    return -round(p / (1 - p) * 100) if p >= 0.5 else round((1 - p) / p * 100)


def either_price(o_goal, o_assist):
    """What a book's own anytime-scorer and assist prices for one player work out to for "to score or assist", as an American price:
    1 - (1 - what the scorer price charges)(1 - what the assist price charges), the book's cut left in both, as it would be in its own
    price for the market. An estimate, and shown as one: FanDuel prices this market itself and the odds service does not carry it
    (checked 12/1 and 12/2 against its list of markets). None without both prices."""
    a, b = implied(o_goal), implied(o_assist)
    if a is None or b is None: return None
    p = 1 - (1 - a) * (1 - b)
    return fair(p) if 0 < p < 1 else None


def ga_pct(p):
    """his chance to score or assist as the whole percent the pitch shows, on a board and in a builder alike (the builder's data
    carries the chance to three places and the page rounds a half up, so this does the same)"""
    g = ga(p)
    return None if g is None else int(round(g, 3) * 100 + 0.5)


def data(B, league, espn_ids, now=None):
    """window.__XI for a board's page: {"league": ESPN's path ("soccer/eng.1"), "ids": the rows' ids are ESPN's own, "places": the
    formation table, "m": {card id: {"e": ESPN's event id, "ko": kickoff in ms, "c": [home colour, home ink, away colour, away ink],
    "n": [home name, away name], "h": side or None, "a": side or None, "at": when the feed first had the elevens}}} - every match still
    to start, and (12/2 evening) a match under way or finished that has its line-ups, marked "s": its state. The page never asks ESPN
    about a match that has started: the next build brings who came on."""
    T = B.get("teams") or {}; out = {}
    for m in B.get("matches") or []:
        pre = m.get("state") == "pre"
        if not m.get("espn") or not (pre or m.get("xi")): continue
        t = _when(m.get("ko"))
        if not t: continue
        hc, ac = kit(T.get(m["home"]) or {}), kit(T.get(m["away"]) or {}, other=None)
        ac = kit(T.get(m["away"]) or {}, other=hc)
        cs = [hc, _ink(hc), ac, _ink(ac)]
        x = m.get("xi") or {}
        out[m["key"]] = {"e": str(m["espn"]), "ko": int(t.timestamp() * 1000), "c": cs, "n": [(T.get(m["home"]) or {}).get("name") or m["home"], (T.get(m["away"]) or {}).get("name") or m["away"]],
                         "h": x.get("home"), "a": x.get("away"), **({"at": x["at"]} if x.get("at") else {}), **({} if pre else {"s": str(m.get("state") or "in")})}
    return {"league": league, "ids": bool(espn_ids), "places": RL.places(B.get("places")), "m": out}


def row_attrs(B, p, m, espn_ids, now=None):
    """What a player's row on a board carries for the pitch: data-ga (his chance to score or assist, a whole percent) and - where the
    board's ids are not ESPN's and the match is near enough to get an eleven before the next build - data-fn, his full name folded
    for matching (roles.fold)."""
    g = ga_pct(p); a = f' data-ga="{g}"' if g is not None else ""
    if not espn_ids and m and m.get("state") == "pre" and not m.get("xi"):
        t = _when(m.get("ko")); now = now or dt.datetime.now(dt.timezone.utc)
        if t and (t - now).total_seconds() <= NEAR_HOURS * 3600:
            fn = RL.fold(p.get("full") or p.get("name"))
            if fn: a += f' data-fn="{fn}"'
    return a


def script(d):
    return "<script>window.__XI=" + json.dumps(d, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";</script>"


XI_CSS = r"""
.vbtn[data-view="pitch"][hidden]{display:none}
.card[data-view="pitch"] .vbtn[data-view="pitch"]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.ptv{display:none}
.card.expanded[data-view="pitch"] > .ptv{display:block}
.card.expanded[data-view="pitch"] > .cols,.card.expanded[data-view="pitch"] > .mbsg,.card.expanded[data-view="pitch"] > .nbfoot{display:none}
.pt{--turf:#17432e;--turf2:#1b4c35;--chalkline:rgba(255,255,255,.3);position:relative;margin:0;padding:6px 6px;color:#fff;
  background:repeating-linear-gradient(180deg,var(--turf) 0 76px,var(--turf2) 76px 152px);overflow:hidden}
.pt::before{content:"";position:absolute;left:10px;right:10px;top:10px;bottom:10px;border:1.5px solid var(--chalkline);border-radius:3px;pointer-events:none}
.pt .mid{position:relative;height:0;margin:8px 10px;border-top:1.5px solid var(--chalkline);pointer-events:none}
.pt .mid::before{content:"";position:absolute;left:50%;top:-43px;width:84px;height:84px;margin-left:-42px;border:1.5px solid var(--chalkline);border-radius:50%}
.pt .half{position:relative;display:flex;flex-direction:column;justify-content:space-around;padding:6px 4px;min-height:330px}
.pt .half::before{content:"";position:absolute;left:50%;width:58%;height:64px;margin-left:-29%;border:1.5px solid var(--chalkline);pointer-events:none}
.pt .half.h::before{top:4px;border-top:0} .pt .half.a::before{bottom:4px;border-bottom:0}
.pt .ptr{position:relative;display:flex;justify-content:space-evenly;align-items:flex-start;gap:2px;min-height:66px}
.pp{flex:1 1 0;max-width:92px;min-width:0;display:flex;flex-direction:column;align-items:center;gap:2px;padding:3px 0 2px;margin:0;border:0;background:none;color:inherit;font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
.pp .pd{width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:var(--p,#3a4656);color:var(--k,#fff);font-family:var(--display);font-weight:800;font-size:17px;line-height:1;
  box-shadow:0 0 0 2px rgba(255,255,255,.92),0 2px 6px rgba(0,0,0,.35);font-variant-numeric:tabular-nums}
.pp .pn{max-width:100%;padding:0 1px;font-size:11.5px;font-weight:600;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-shadow:0 1px 2px rgba(0,0,0,.6)}
.pp .pv{font-family:var(--display);font-weight:700;font-size:11.5px;line-height:1;letter-spacing:.02em;padding:2px 6px 2px;border-radius:999px;background:rgba(0,0,0,.32);font-variant-numeric:tabular-nums}
.pp .pv.e{background:none;opacity:.7;font-weight:600} .pp.best .pv{background:#fff;color:#101820}
.pp{position:relative;top:auto;z-index:auto} .pp.off .pd{opacity:.55} .pp.off .pn{opacity:.85}
.pp .psub{position:absolute;top:25px;left:50%;margin-left:7px;width:16px;height:16px;border-radius:50%;display:grid;place-items:center;background:#fff;color:#101820;font-style:normal;font-weight:800;font-size:11px;line-height:1;box-shadow:0 1px 3px rgba(0,0,0,.4)}
.ptb .on{border-color:var(--ink)} .ptb .psub{font-style:normal;font-weight:800;margin-left:1px}
.pp:focus-visible{outline:0} .pp:focus-visible .pd{box-shadow:0 0 0 2px #fff,0 0 0 5px var(--red,#e0342b)} .pp:active .pd{transform:scale(.94)}
.half.h .pp{--p:var(--hp);--k:var(--hk)} .half.a .pp{--p:var(--ap);--k:var(--ak)}
.pth{display:flex;align-items:center;gap:8px;padding:9px 14px;background:color-mix(in srgb,var(--ink) 6%,var(--card));border-top:1px solid var(--line);font-size:13px}
.pth b{font-family:var(--display);font-weight:800;font-style:italic;font-size:18px;letter-spacing:.01em;text-transform:uppercase} .pth span{margin-left:auto;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.04em;color:var(--mute);font-variant-numeric:tabular-nums}
.pth i.dot{flex:none;width:12px;height:12px;border-radius:50%;background:var(--p);box-shadow:0 0 0 1.5px var(--line)}
.vbtns .vbtn[data-view="pitch"]:not([hidden]) ~ .vbtn .eplxi{display:none}
@media (max-width:480px){ .vbtns .vbtn[data-view="pitch"]:not([hidden]),.vbtns .vbtn[data-view="pitch"]:not([hidden]) ~ .vbtn{flex:1 1 0;min-width:0;padding-left:4px;padding-right:4px;letter-spacing:.02em} }
.ptb{display:flex;gap:6px;align-items:center;overflow-x:auto;scrollbar-width:none;padding:8px 14px;border-top:1px dashed var(--line)} .ptb::-webkit-scrollbar{display:none}
.ptb small{flex:none;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.ptb button,.ptb span{flex:none;display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:0 10px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font:inherit;font-size:12.5px;white-space:nowrap}
.ptb button{cursor:pointer} .ptb span{color:var(--mute)} .ptb b{font-family:var(--display);font-weight:700;font-variant-numeric:tabular-nums}
.ptn{margin:0;padding:9px 14px 11px;border-top:1px solid var(--line);color:var(--mute);font-size:12.5px;line-height:1.45} .ptn b{color:var(--ink);font-weight:600}
.ptwait{margin:0;padding:22px 16px;text-align:center;color:var(--mute);font-size:13.5px;line-height:1.5} .ptwait b{display:block;color:var(--ink);font-family:var(--display);font-size:17px;letter-spacing:.02em;margin-bottom:2px}
.eplxi.now{background:var(--red);color:#fff;border-color:var(--red)}
.ptsheet{position:fixed;inset:0;z-index:240;display:flex;flex-direction:column;justify-content:flex-end} .ptsheet[hidden]{display:none}
.ptsheet .ptsb{position:absolute;inset:0;background:rgba(8,12,16,.52)}
.ptsheet .ptsw{position:relative;max-height:84vh;max-height:84dvh;overflow-y:auto;overscroll-behavior:contain;background:var(--card);color:var(--ink);border-radius:16px 16px 0 0;box-shadow:0 -10px 30px rgba(0,0,0,.3);padding-bottom:env(safe-area-inset-bottom,0);outline:0;animation:ptup .18s ease-out}
@keyframes ptup{from{transform:translateY(24px);opacity:.6}to{transform:none;opacity:1}}
@media (prefers-reduced-motion:reduce){.ptsheet .ptsw{animation:none} .pp:active .pd{transform:none}}
.ptsh{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:10px;padding:10px 8px 10px 14px;background:var(--card);border-bottom:1px solid var(--line)}
.ptsh .pd{flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--p,#3a4656);color:var(--k,#fff);font-family:var(--display);font-weight:800;font-size:16px}
.ptsh .ptst{flex:1;min-width:0} .ptsh .ptst b{display:block;font-size:16.5px;font-weight:600;line-height:1.2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} .ptsh .ptst small{display:block;color:var(--mute);font-size:12.5px;line-height:1.3}
.ptsx{flex:none;width:44px;height:44px;border:0;border-radius:50%;background:none;color:var(--ink);font-size:18px;cursor:pointer}
.ptsheet ul.col{border-left:0;padding:0 0 10px} .ptsheet ul.col > li.pl{border-top:0} .ptsheet li.pl > .prow{display:none}
.ptsheet li.pl > .pdetail{padding:10px 14px 6px} .ptsheet .ptsn{margin:0;padding:18px 16px 22px;color:var(--mute);font-size:14px;line-height:1.5} .ptsheet .ptsn b{color:var(--ink)}
.ptsheet .ptsbody{padding:10px 10px 6px}
@media (min-width:760px){ .ptv{background:color-mix(in srgb,var(--ink) 4%,var(--card))} .pt{max-width:600px;margin:12px auto;border-radius:12px} .ptsheet{justify-content:center;align-items:center} .ptsheet .ptsw{width:min(560px,92vw);border-radius:16px;max-height:86vh} .pt .half{min-height:350px} .pp .pd{width:40px;height:40px;font-size:18px} .pp .pn{font-size:12.5px} }
"""


XI_JS = r"""<script>
(function(){
  var X = window.__XI; if(!X || !X.m) return;
  var PL = X.places || {}, BASE = 'https://site.api.espn.com/apis/site/v2/sports/' + X.league + '/summary?event=';
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function up(c){ return String(c == null ? '' : c).toUpperCase().trim(); }
  /* ---- where a starter stands: sports/soccer/roles.py role(), detailed(), fine(), written again for the page (tests/soccer_pitch.py holds the two together) */
  var CENTRAL = {'CM':1,'CM-L':1,'CM-R':1,'DM':1,'SW':1,'M':1};
  function detailed(S){ return S.some(function(c){ c = up(c); return c && !/^[GDMF]$/.test(c) && role(c, S) != null; }); }     /* a code this page cannot read ("SUB" on a starter: ESPN, 12/2, an MLS eleven) is no drawn place */
  function role(place, S){
    var c = up(place); S = S.map(up);
    var has = function(x){ return S.indexOf(x) >= 0; }, three = has('CD') && (has('CD-L') || has('CD-R'));
    if(c === 'G' || c === 'GK') return 'GK';
    if(c === 'CD' || c === 'CD-L' || c === 'CD-R') return 'CB';
    if(c === 'LB' || c === 'RB') return three ? (c === 'LB' ? 'LWB' : 'RWB') : c;
    if(c === 'LWB' || c === 'RWB') return c;
    if(c === 'DM' || c === 'SW') return 'CDM';
    if(c === 'CM' || c === 'CM-L' || c === 'CM-R' || c === 'M') return 'CM';
    if(c === 'AM') return 'CAM';
    if(c === 'AM-L' || c === 'AM-R') return has('AM') ? (c === 'AM-L' ? 'LW' : 'RW') : 'CAM';
    if(c === 'LF' || c === 'LW') return 'LW';
    if(c === 'RF' || c === 'RW') return 'RW';
    if(c === 'F' || c === 'CF' || c === 'ST' || c === 'RCF' || c === 'LCF') return 'ST';
    if(c === 'CF-L' || c === 'CF-R') return has('F') ? (c === 'CF-L' ? 'LW' : 'RW') : 'ST';
    if(c === 'LM' || c === 'RM'){
      var central = S.filter(function(x){ return CENTRAL[x]; }).length;
      if(central === 0) return 'CDM';
      if(central === 1) return 'CM';
      if(three && !has('LB') && !has('RB')) return c === 'LM' ? 'LWB' : 'RWB';
      return c;
    }
    return null;
  }
  function lineOf(c){ return c === 'G' ? 'G' : /^(CD|CD-L|CD-R|LB|RB|LWB|RWB)$/.test(c) ? 'D' : /^(F|CF|CF-L|CF-R|LF|RF|ST)$/.test(c) ? 'F' : 'M'; }
  function fine(f, codes, nums){
    var S = codes.map(up); if(detailed(S)) return S;
    var T = PL[String(f == null ? '' : f).trim()]; if(!T) return null;
    var N = nums.map(function(n){ return String(n == null ? '' : n).trim(); });
    if(N.length !== S.length || N.slice().sort(function(a, b){ return a - b; }).join(',') !== '1,2,3,4,5,6,7,8,9,10,11') return null;
    var got = N.map(function(n){ return T[n]; });
    for(var i = 0; i < S.length; i++){ var a = S[i], b = got[i];
      if(/^[GDMF]$/.test(a) && a !== lineOf(b) && !(a === 'D' && (b === 'LM' || b === 'RM')) && !(a === 'M' && lineOf(b) === 'F') && !(a === 'F' && lineOf(b) === 'M')) return null; }
    return got;
  }
  var DEPTH = {GK: 0, CB: 1, LB: 1, RB: 1, CDM: 2, CM: 3, LM: 3, RM: 3, CAM: 4, LW: 4.5, RW: 4.5, ST: 5};
  function lat(c){ return /^(LB|LWB|LM|LF|LW)$/.test(c) ? -2 : (/-L$/.test(c) || c === 'LCF') ? -1 : /^(RB|RWB|RM|RF|RW)$/.test(c) ? 2 : (/-R$/.test(c) || c === 'RCF') ? 1 : 0; }
  function latRole(r){ return /^(LB|LWB|LM|LW)$/.test(r) ? -2 : /^(RB|RWB|RM|RW)$/.test(r) ? 2 : 0; }
  function digits(f){ var d = String(f == null ? '' : f).split('-').map(function(x){ return /^[0-9]+$/.test(x) ? parseInt(x, 10) : 0; });
    return d.every(function(x){ return x > 0; }) && d.reduce(function(a, b){ return a + b; }, 0) === 10 ? d : null; }
  /* side = {f, p: [[name, shirt, ESPN place, formation place, row id]]}; usual(row id) -> the role his row shows, or null.
     -> {rows: [[index ...] the keeper's row first, each from the side's own left to its right], roles: [...], src: 'espn' | 'fp' | 'est'} */
  function layout(side, usual){
    var P = side.p, codes = P.map(function(r){ return r[2]; }), F = fine(side.f, codes, P.map(function(r){ return r[3]; }));
    var src = F ? (detailed(codes) ? 'espn' : 'fp') : 'est', d = digits(side.f), d0 = d ? d[0] : 4;
    var it = P.map(function(r, i){
      var c = up(F ? F[i] : r[2]), ro, dep, la;
      if(F){ ro = role(c, F); dep = ro == null ? 3 : (ro === 'LWB' || ro === 'RWB') ? (d0 >= 5 ? 1 : 3) : DEPTH[ro]; la = lat(c); }
      else { var u = usual ? usual(r[4]) : null; if(!(u in DEPTH) && u !== 'LWB' && u !== 'RWB') u = null;
        ro = c === 'G' ? 'GK' : (u && u !== 'GK' ? u : (c === 'D' ? 'CB' : c === 'F' ? 'ST' : 'CM'));
        var band = c === 'G' ? 0 : c === 'D' ? 1 : c === 'F' ? 5 : null;       /* ESPN's line is kept; inside the midfield the usual role orders the rows */
        dep = band != null ? band : Math.min(4.5, Math.max(2, (ro === 'LWB' || ro === 'RWB') ? 3 : DEPTH[ro]));
        la = latRole(ro); }
      return {i: i, role: ro, dep: dep, lat: la};
    });
    var gk = it.filter(function(x){ return x.role === 'GK'; }), out = it.filter(function(x){ return x.role !== 'GK'; });
    out.sort(function(a, b){ return a.dep - b.dep || a.i - b.i; });
    var rows = [], k = 0;
    if(d && out.length === 10 && gk.length === 1) d.forEach(function(n){ rows.push(out.slice(k, k + n)); k += n; });
    else [[-1, 1.9], [1.9, 3.6], [3.6, 9]].forEach(function(b){ var r = out.filter(function(x){ return x.dep >= b[0] && x.dep < b[1]; }); if(r.length) rows.push(r); });
    rows.forEach(function(r){ r.sort(function(a, b){ return a.lat - b.lat || a.i - b.i; }); });
    return {rows: [gk].concat(rows).map(function(r){ return r.map(function(x){ return x.i; }); }), roles: it.map(function(x){ return x.role; }), src: src};
  }
  /* ---- names: roles.py fold() and find(), for tying ESPN's eleven to the page's rows where the rows' ids are not ESPN's */
  var LET = {'ß':'ss','ø':'o','đ':'d','ð':'d','ł':'l','ı':'i','æ':'ae','œ':'oe','þ':'th'};
  function fold(n){ var x = String(n == null ? '' : n).toLowerCase().replace(/[ßøđðłıæœþ]/g, function(c){ return LET[c]; });
    try { x = x.normalize('NFKD'); } catch(e){}
    return x.replace(/[^\x00-\x7f]/g, '').replace(/-/g, ' ').replace(/[^a-z ]/g, '').replace(/\s+/g, ' ').trim(); }
  function find(names, club){            /* club: [folded ESPN names]; -> one of them or null */
    var mine = names.map(fold).filter(Boolean), i, n, c;
    for(i = 0; i < mine.length; i++) if(club.indexOf(mine[i]) >= 0) return mine[i];
    for(i = 0; i < mine.length; i++){ n = mine[i].replace(/ /g, ''); c = club.filter(function(k){ return k.replace(/ /g, '') === n; }); if(c.length) return c[c.length - 1]; }
    var sub = function(a, b){ return a.every(function(w){ return b.indexOf(w) >= 0; }); };
    for(i = 0; i < mine.length; i++){ var w = mine[i].split(' ').filter(function(v, j, a){ return a.indexOf(v) === j; });
      c = club.filter(function(k){ var kw = k.split(' '); return sub(w, kw) || sub(kw, w); }); if(w.length >= 2 && c.length === 1) return c[0]; }
    for(i = 0; i < mine.length; i++){ var last = mine[i].split(' ').pop(); c = club.filter(function(k){ return k.split(' ').pop() === last; }); if(last.length > 3 && c.length === 1) return c[0]; }
    for(i = 0; i < mine.length; i++){ n = mine[i]; if(n.indexOf(' ') < 0 && n.length > 3){ c = club.filter(function(k){ return k.split(' ').indexOf(n) >= 0; }); if(c.length === 1) return c[0]; } }
    return null;
  }
  var PARTICLE = {de:1,da:1,do:1,dos:1,das:1,di:1,del:1,della:1,der:1,den:1,van:1,von:1,la:1,le:1,el:1,al:1,bin:1,ten:1,ter:1};
  function shortName(full){ var w = String(full == null ? '' : full).trim().split(/\s+/); if(w.length < 2) return w[0] || '';
    var k = w.length - 1; if(/^(j[uú]nior|jr\.?)$/i.test(w[k])) return w[k - 1] + ' Jr';         /* 'Vinícius Júnior' is Vinícius, not Mr Júnior */
    while(k > 1 && PARTICLE[w[k - 1].toLowerCase()]) k--; if(k === 1 && PARTICLE[w[0].toLowerCase()]) k = 0; return w.slice(k).join(' '); }
  var ROLEN = {GK:'goalkeeper',CB:'center back',LB:'left back',RB:'right back',LWB:'left wing-back',RWB:'right wing-back',CDM:'defensive midfielder',CM:'center midfielder',LM:'left midfielder',RM:'right midfielder',CAM:'attacking midfielder',LW:'left wing',RW:'right wing',ST:'striker'};
  /* ---- the host page says how a player is read and opened. A board (the default): his row in the card. */
  var HOST = {
    box: function(id){ return document.getElementById(id); },
    row: function(box, pid){ return pid == null ? null : box.querySelector('.pl[data-pid="' + String(pid).replace(/[^A-Za-z0-9_-]/g, '') + '"]'); },
    name: function(li){ var n = li.querySelector('.nm'); return n ? (n.firstChild && n.firstChild.nodeType === 3 ? n.firstChild.nodeValue : n.textContent).trim() : ''; },
    value: function(li){ var v = li.getAttribute('data-ga'); return v == null || v === '' ? null : +v; },
    usual: function(li){ var p = li.querySelector('.pos'); return p ? p.textContent.trim() : null; },
    rows: function(box, side){ var ul = box.querySelectorAll('.cols > ul.col')[side === 'h' ? 0 : 1]; return ul ? [].slice.call(ul.querySelectorAll('.pl[data-pid]')) : []; },
    names: function(li){ return [li.getAttribute('data-fn') || '', HOST.name(li)]; },
    id: function(li){ return li.getAttribute('data-pid'); },
    what: 'to score or assist'
  };
  function fmtTime(iso){ try { var d = new Date(iso); if(isNaN(d)) return ''; return new Intl.DateTimeFormat('en-US', {timeZone: 'America/Chicago', hour: 'numeric', minute: '2-digit'}).format(d) + ' CT'; } catch(e){ return ''; } }
  /* ---- drawing */
  function half(id, m, key){
    var side = m[key], box = HOST.box(id), L = layout(side, function(pid){ var li = HOST.row(box, pid); return li ? HOST.usual(li) : null; });
    var rows = L.rows.slice(), top = key === 'h'; if(!top) rows.reverse();
    var best = -1, bi = -1; side.p.forEach(function(r, i){ var li = HOST.row(box, r[4]), v = li ? HOST.value(li) : null; if(v != null && v > best && L.roles[i] !== 'GK'){ best = v; bi = i; } });
    side._src = L.src; side._roles = L.roles;
    return '<div class="half ' + key + '">' + rows.map(function(r){ var rr = top ? r.slice().reverse() : r;      /* the side at the top plays down the screen: its right is the viewer's left */
      return '<div class="ptr">' + rr.map(function(i){
        var p = side.p[i], li = HOST.row(box, p[4]), nm = li && !X.ids && !HOST.full ? HOST.name(li) : shortName(p[0] || (li ? HOST.name(li) : '')), v = li ? HOST.value(li) : null, ro = L.roles[i];   /* a row named in full (ESPN's leagues, a builder) is shortened for the pitch */
        return '<button type="button" class="pp' + (i === bi ? ' best' : '') + (p[5] ? ' off' : '') + '" data-pk="' + key + '" data-pi="' + i + '" aria-label="' + E((p[0] || nm) + (p[1] ? ', number ' + p[1] : '') + (ROLEN[ro] ? ', ' + ROLEN[ro] : '') + (p[5] ? ', has gone off' : '')
          + (v != null && ro !== 'GK' ? ', ' + v + '% ' + HOST.what : '') + '. Open his numbers') + '"><span class="pd">' + E(p[1] || '') + '</span>' + (p[5] ? '<i class="psub" aria-hidden="true">↓</i>' : '') + '<span class="pn">' + E(nm) + '</span>'
          + (ro === 'GK' ? '<span class="pv e">GK</span>' : v != null ? '<span class="pv">' + v + '%</span>' : '<span class="pv e">–</span>') + '</button>'; }).join('') + '</div>'; }).join('') + '</div>';
  }
  function bench(id, m, key){ var side = m[key], box = HOST.box(id); if(!side.b || !side.b.length) return '';
    return '<div class="ptb" data-pk="' + key + '"><small>' + E(m.n[key === 'h' ? 0 : 1]) + ' bench</small>' + side.b.map(function(p, i){ var li = HOST.row(box, p[2]), nm = li ? HOST.name(li) : shortName(p[0]);
      if(li && (X.ids || HOST.full)) nm = shortName(p[0] || nm);
      var on = p[3] ? '<i class="psub on" aria-hidden="true">↑</i>' : '';
      return li ? '<button type="button" data-pb="' + i + '"' + (p[3] ? ' class="on"' : '') + ' aria-label="' + E((p[0] || nm) + (p[3] ? ', came on' : ', on the bench') + '. Open his numbers') + '"><b>' + E(p[1] || '') + '</b>' + E(nm) + on + '</button>' : '<span' + (p[3] ? ' class="on"' : '') + '><b>' + E(p[1] || '') + '</b>' + E(nm) + on + '</span>'; }).join('') + '</div>'; }
  function strip(m, key){ var i = key === 'h' ? 0 : 1; return '<div class="pth" style="--p:#' + E(m.c[i * 2]) + '"><i class="dot"></i><b>' + E(m.n[i]) + '</b><span>' + E(m[key].f || '') + '</span></div>'; }
  function draw(id){
    var m = X.m[id], box = HOST.box(id); if(!m || !box) return;
    var v = box.querySelector('.ptv'); if(!v) return;
    if(!(m.h && m.a)){ v.innerHTML = '<p class="ptwait"><b>Line-ups are not in yet</b>They usually arrive about an hour before kickoff. This page checks for them by itself and draws them here as soon as ESPN has them.</p>'; return; }
    var hh = half(id, m, 'h'), aa = half(id, m, 'a'), src = [m.h._src, m.a._src];
    var how = src.indexOf('est') >= 0 ? 'ESPN has not drawn ' + (src[0] === 'est' && src[1] === 'est' ? 'these sides' : E(m.n[src[0] === 'est' ? 0 : 1])) + ' yet in a shape this page knows, so each starter is placed on his line by his usual role. <b>Who starts is confirmed; exactly where is our reading.</b>'
            : src.indexOf('fp') >= 0 ? 'Places are ESPN\'s formation numbers. A late change of shape shows here when ESPN redraws it.' : 'Places as ESPN draws them.';
    v.innerHTML = strip(m, 'h') + '<div class="pt" style="--hp:#' + E(m.c[0]) + ';--hk:#' + E(m.c[1]) + ';--ap:#' + E(m.c[2]) + ';--ak:#' + E(m.c[3]) + '">' + hh + '<div class="mid"></div>' + aa + '</div>' + strip(m, 'a')
      + bench(id, m, 'h') + bench(id, m, 'a')
      + (m.s ? '<p class="ptn"><b>The elevens that kicked off.</b> ↓ has gone off, ↑ has come on, as of this page\'s last build. The number under a name is the chance ' + E(HOST.what) + ' he was given before kickoff; the white one was his side\'s best. Tap a player for all his numbers.</p>'
         : '<p class="ptn"><b>Line-ups in' + (m.at ? ' since ' + E(fmtTime(m.at)) : '') + (m.now ? ' (read from ESPN just now; this page\'s own numbers follow in a few minutes)' : '') + '.</b> The number under a name is his chance ' + E(HOST.what) + ' if he plays the match; the white one is his side\'s best. Tap a player for all his numbers. ' + how + '</p>');
  }
  /* ---- the sheet: on a board the player's own row is carried into it and put back when it closes */
  var open = null;
  function sheet(box){ var s = box.querySelector(':scope > .ptsheet'); if(s) return s;
    s = document.createElement('div'); s.className = 'ptsheet'; s.hidden = true; s.setAttribute('role', 'dialog'); s.setAttribute('aria-modal', 'true');
    s.innerHTML = '<div class="ptsb" data-ptclose></div><div class="ptsw" tabindex="-1"><div class="ptsh"><span class="pd"></span><span class="ptst"><b></b><small></small></span><button type="button" class="ptsx" data-ptclose aria-label="Close">✕</button></div><ul class="col"></ul><div class="ptsbody" hidden></div><p class="ptsn" hidden></p></div>';
    box.appendChild(s); return s; }
  function close(){ if(!open) return; var o = open; open = null;
    if(o.li && o.home){ var d = o.li.querySelector('.pdetail'), b = o.li.querySelector('.prow'); if(d) d.hidden = !o.was; if(b) b.setAttribute('aria-expanded', o.was ? 'true' : 'false'); o.home.insertBefore(o.li, o.next && o.next.parentNode === o.home ? o.next : null); }
    o.s.hidden = true; o.s.querySelector('.ptsbody').innerHTML = ''; if(o.from && o.from.focus) try { o.from.focus({preventScroll: true}); } catch(e){} }
  function show(id, key, p, pid, onBench, from){
    close(); var m = X.m[id], box = HOST.box(id), s = sheet(box), li = HOST.row(box, pid), i = key === 'h' ? 0 : 1, side = m[key];
    var ro = !onBench && side._roles ? side._roles[side.p.indexOf(p)] : null;
    s.style.setProperty('--p', '#' + m.c[i * 2]); s.style.setProperty('--k', '#' + m.c[i * 2 + 1]);
    s.querySelector('.ptsh .pd').textContent = p[1] || ''; s.querySelector('.ptst b').textContent = p[0] || (li ? HOST.name(li) : '');
    s.querySelector('.ptst small').textContent = m.n[i] + ' · ' + (onBench ? 'on the bench' : 'in the eleven' + (ROLEN[ro] ? ', ' + ROLEN[ro] : ''));
    s.setAttribute('aria-label', (p[0] || '') + ': his numbers');
    var ul = s.querySelector('ul.col'), body = s.querySelector('.ptsbody'), note = s.querySelector('.ptsn'); ul.hidden = body.hidden = note.hidden = true;
    open = {s: s, from: from};
    if(HOST.sheet){ var h = li ? HOST.sheet(li, body) : null; if(h){ body.hidden = false; } else { note.hidden = false; note.innerHTML = nonote(p, onBench); } }
    else if(li){ var d = li.querySelector('.pdetail'), b = li.querySelector('.prow'); open.li = li; open.home = li.parentNode; open.next = li.nextSibling; open.was = d ? !d.hidden : false;
      ul.appendChild(li); if(window.bsFill) window.bsFill(li); if(d) d.hidden = false; if(b) b.setAttribute('aria-expanded', 'true'); ul.hidden = false; }
    else { note.hidden = false; note.innerHTML = nonote(p, onBench); }
    s.hidden = false; var w = s.querySelector('.ptsw'); w.scrollTop = 0; try { w.focus({preventScroll: true}); } catch(e){}
  }
  function nonote(p, onBench){ return '<b>' + E(p[0] || 'He') + (onBench ? ' is on the bench.' : ' starts.') + '</b> The model has no numbers for him in this match: he has not played enough of his club\'s recent matches to go on.'; }
  document.addEventListener('click', function(e){ var t = e.target, b; if(!t.closest) return;
    if(t.closest('[data-ptclose]')){ e.preventDefault(); close(); return; }
    if((b = t.closest('.pp[data-pk]'))){ var box = b.closest('[data-xi-id]'); if(!box) return; var id = box.getAttribute('data-xi-id'), m = X.m[id], k = b.getAttribute('data-pk'), p = m[k].p[+b.getAttribute('data-pi')]; show(id, k, p, p[4], false, b); return; }
    if((b = t.closest('.ptb [data-pb]'))){ var bx = b.closest('[data-xi-id]'); if(!bx) return; var id2 = bx.getAttribute('data-xi-id'), k2 = b.parentNode.getAttribute('data-pk'), q = X.m[id2][k2].b[+b.getAttribute('data-pb')]; show(id2, k2, q, q[2], true, b); return; }
  });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && open){ e.preventDefault(); close(); } });
  /* ---- ESPN, in the visitor's browser: the elevens the moment they are out */
  function sideFrom(r, box, key){
    var xi = [], bn = []; (r.roster || []).forEach(function(p){ var a = p.athlete || {}, pos = up((p.position || {}).abbreviation) || null, fp = p.formationPlace;
      var one = {id: a.id == null ? null : String(a.id), n: a.displayName || '', no: p.jersey == null || p.jersey === '' ? null : String(p.jersey), pos: pos, fp: (fp == null || fp === '' || fp === '0' || fp === 0) ? null : String(fp)};
      (p.starter ? xi : bn).push(one); });
    if(xi.length < 11) return null;
    var rows = HOST.rows(box, key), pid = {};
    if(X.ids) rows.forEach(function(li){ pid[HOST.id(li)] = HOST.id(li); });
    else { var by = {}; xi.concat(bn).forEach(function(p){ by[fold(p.n)] = p; }); var club = Object.keys(by);
      rows.forEach(function(li){ var k = find(HOST.names(li), club); if(k != null && by[k] && pid[by[k].id] == null) pid[by[k].id] = HOST.id(li); }); }
    return {f: r.formation || null, p: xi.map(function(p){ return [p.n, p.no, p.pos, p.fp, pid[p.id] == null ? null : pid[p.id]]; }), b: bn.map(function(p){ return [p.n, p.no, pid[p.id] == null ? null : pid[p.id]]; })};
  }
  function sig(s){ return s ? JSON.stringify([s.f, s.p.map(function(p){ return [p[0], p[2], p[3]]; })]) : ''; }
  function take(id, j){
    var m = X.m[id], box = HOST.box(id); if(!m || !box) return false;
    var got = {}; (j.rosters || []).forEach(function(r){ var k = r.homeAway === 'home' ? 'h' : r.homeAway === 'away' ? 'a' : null; if(k) got[k] = sideFrom(r, box, k); });
    if(!(got.h && got.a)) return false;
    if(sig(got.h) === sig(m.h) && sig(got.a) === sig(m.a)) return false;
    var first = !(m.h && m.a); m.h = got.h; m.a = got.a; if(first) m.now = true; if(first || !m.at) m.at = new Date().toISOString();      /* "read from ESPN just now" is for an eleven the page did not have; a redrawn shape of one it had says nothing new about the numbers */
    if(HOST.arrived) HOST.arrived(id, m, first); else arrived(id, m, first);
    return true;
  }
  function arrived(id, m, first){ var box = HOST.box(id);
    var b = box.querySelector('.vbtn[data-view="pitch"]'); if(b) b.hidden = false;
    var pv = box.querySelector('.vbtn[data-view="proj"]'); if(pv && !pv.querySelector('.eplxi')) pv.insertAdjacentHTML('beforeend', ' <i class="eplxi now">line-ups in</i>');
    box.setAttribute('data-defview', 'pitch'); draw(id);
    /* the list says who starts too: the tag beside a name, as a rebuilt page would have it */
    [['h', m.h], ['a', m.a]].forEach(function(x){ var st = {}, bn = {}; x[1].p.forEach(function(p){ if(p[4] != null) st[p[4]] = 1; }); x[1].b.forEach(function(p){ if(p[2] != null) bn[p[2]] = 1; });
      HOST.rows(box, x[0]).forEach(function(li){ var nm = li.querySelector('.nm'); if(!nm) return; [].forEach.call(nm.querySelectorAll('.t-p,.t-d'), function(t){ t.remove(); });
        var pid = HOST.id(li); if(st[pid]) nm.insertAdjacentHTML('beforeend', '<i class="nbtag t-p">XI</i>'); else if(bn[pid]) nm.insertAdjacentHTML('beforeend', '<i class="nbtag t-d">Bench</i>'); }); });
  }
  var asked = {};
  function settled(m){ return m.h && m.a && m.h._src === 'espn' && m.a._src === 'espn'; }
  function watch(){
    if(document.hidden || !window.fetch) return;
    var now = Date.now();
    Object.keys(X.m).forEach(function(id){ var m = X.m[id], box = HOST.box(id); if(!m || !m.e || !box) return;
      var mins = (m.ko - now) / 60000; if(m.s || mins > 95 || mins < -2 || settled(m)) return;
      var a = asked[id] || (asked[id] = {t: 0, busy: false}); if(a.busy) return;
      var have = !!(m.h && m.a), opened = HOST.isOpen ? HOST.isOpen(id) : box.classList.contains('expanded');
      var gap = have ? 300000 : opened ? 55000 : 170000;                 /* an eleven on the page is only looked at again for ESPN's own drawing of it */
      if(now - a.t < gap) return;
      a.t = now; a.busy = true;
      fetch(BASE + encodeURIComponent(m.e)).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ a.busy = false; if(j) take(id, j); }).catch(function(){ a.busy = false; });
    });
  }
  window.BSPitch = {role: role, fine: fine, detailed: detailed, layout: layout, fold: fold, find: find, shortName: shortName, draw: draw, take: take, watch: watch, close: close, host: function(h){ for(var k in h) HOST[k] = h[k]; }, X: X};
  function start(){ Object.keys(X.m).forEach(function(id){ var box = HOST.box(id); if(box && box.querySelector('.ptv')) draw(id); }); watch(); setInterval(watch, 20000); document.addEventListener('visibilitychange', watch); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else setTimeout(start, 0);
})();
</script>"""
