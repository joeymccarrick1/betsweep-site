#!/usr/bin/env python3
"""BetSweep Matchup Boards page generator (v2026-10-14c).

Reads raw Google Sheets range dumps from ./in/ (each a JSON file shaped {"values": [[...], ...]} as returned by
the Sheets connector's get_values) plus the nflverse schedule, and writes ./out/matchup-boards.html.

Inputs (ranges to dump, exactly):
  in/boards.json    '2026 Matchup Boards'!A1:Q560
  in/ranks.json     'AUTO - Defensive Stat Matchup Ranks'!A1:P68
  in/weather.json   'AUTO - Game Weather'!A3:P40
  in/avail.json     'AUTO - Weekly Availability'!A1:M300
  in/scripts.json   'V2 - Game Scripts'!A4:K20
  in/legboard.json  'V2 - Leg Board'!A4:R1604
  in/bestlegs.json  'V2 - Best Legs'!A6:K60
  in/mult.json      'AUTO - Script Multipliers'!A1:H23   (mean multipliers; TD legs in script plays)
  in/archive.json   'AUTO - Boards Archive'!A1:F60       (optional; links to past receipts)
  in/games.csv      https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv
Assets next to this script: template.html, logo_b64.txt, logo_small_b64.txt, banner_b64.txt, probit.json
"""
import json, html, re, csv, datetime, math, os, sys
from mktxt import low as _mlow
from collections import defaultdict
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
E = html.escape
def vals(name):
    return json.load(open(os.path.join(IN, name)))["values"]
def num(x):
    try: return float(str(x).replace("%", "").replace("+", ""))
    except: return None
def pct(x):
    v = num(x)
    if v is None: return None
    if "%" in str(x) or abs(v) > 1.5: return v / 100
    return v

# ---------------- inputs ----------------
try:
    import weekgate as _WG; _wg = _WG.clean(IN)   # 11/16: next week's prices (Thursday's game goes up early) stay out of this week's build
    if _wg: print(_WG.report(_wg))
except Exception as _e: print("warn: weekgate skipped:", _e)
boards = vals("boards.json"); WEEK = int(float(boards[1][1]))
ranks_raw = vals("ranks.json"); weather_raw = vals("weather.json"); avail_raw = vals("avail.json")
scripts_raw = vals("scripts.json"); legs_raw = vals("legboard.json"); best_raw = vals("bestlegs.json")
try: mult_raw = vals("mult.json")
except Exception: mult_raw = []
try: CORR = {r[0]: num(r[1]) for r in vals("corr.json")[1:] if r and "|" in str(r[0])}
except Exception: CORR = {}
GAMEDAY = {}
try:
    gd = vals("gameday.json")
    for r in gd[1:]:
        if len(r) >= 4 and str(r[0]) == str(WEEK) and r[1]: GAMEDAY[r[1].strip().lower()] = {"status": r[3].strip().upper(), "note": (r[4] if len(r) > 4 else ""), "time": (r[5] if len(r) > 5 else "")}
except Exception: pass
MULT = {r[0]: [num(x) for x in r[3:7]] for r in mult_raw[1:] if r and "|" in str(r[0])}
def normname(x):
    x = re.sub(r"\.", "", str(x)).strip(); x = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", x, flags=re.I); return re.sub(r"\s+", " ", x).lower().strip()
LINKS = {}  # 'AUTO - FanDuel Links': key -> (marketId, selectionId)
try:
    for r in vals("links.json")[1:]:
        if len(r) >= 7 and r[0] and (r[4] or (r[5] and r[6])):
            mm = re.search(r"[?&]marketId=([^&#]+)", str(r[4])); ss_ = re.search(r"[?&]selectionId=([^&#]+)", str(r[4]))
            LINKS[r[0]] = (mm.group(1) if mm else str(r[5]), ss_.group(1) if ss_ else str(r[6]))
except Exception: pass
def fd_ids(l): return LINKS.get(f"{normname(l['player'])}|{l['market']}|{int(l['line'] or 1)}")
def leg_key(l): return f"{l['player']}|{l['market']}|{int(math.floor((l['line'] or 1) + 0.5))}"   # JS Math.round, so spreads/totals (-2.5, 42.5) key the same as the builder
SLIP_USED = set()   # leg keys that appear on an Add-to-betslip button (the page embeds only those legs)
def fd_button(legs, what):
    """Add-to-betslip button for a list of leg dicts: adds them to the page's slip (priced by the model, sent to FanDuel from there)."""
    if not legs: return ""
    keys = [leg_key(l) for l in legs]; SLIP_USED.update(keys)
    return (f'<button type="button" class="fdgo addbs" data-k="{E("||".join(keys))}" data-n="{len(legs)}" title="Add {what} leg{"s" if len(legs) > 1 else ""} to your slip">'
            f'+ Add{f" <small>{len(legs)} legs</small>" if len(legs) > 1 else ""}</button>')
def plus_btn(l):
    """Small + that adds one leg to the betslip (same as the First TD strip's)."""
    k = leg_key(l); SLIP_USED.add(k)
    return f'<button type="button" class="addmini addbs" data-k="{E(k)}" title="Add {E(l["player"])} {E(l["market"].lower())}{(" " + format(l["line"], "g") + "+") if l.get("line") and l["market"] not in ("Anytime TD", "First TD") else ""} to your betslip" aria-label="Add {E(l["player"])} {E(l["market"].lower())} to your betslip">+</button>'
def fd_button_legacy(legs, what):
    ids = [fd_ids(l) for l in legs]; ok = [x for x in ids if x]
    if not ok: return ""
    q = "&".join(f"marketId[{i}]={m}&selectionId[{i}]={s}" for i, (m, s) in enumerate(ok))
    note = f"{len(ok)} legs" if len(ok) == len(legs) else f"{len(ok)} of {len(legs)} legs"
    return f'<a class="fdgo" href="https://sportsbook.fanduel.com/addToBetslip?{q}" target="_blank" rel="noopener" title="Opens FanDuel with these {what} legs on your betslip; check the lines before you place it">Add to FanDuel slip <small>{note}</small></a>'
FTD = {}   # out/firsttd_top.json from build_firsttd.py (run first): gid -> top-4 [name, pos, team, p, fair, fd odds, marketId, selectionId]
try: FTD = json.load(open(os.path.join(OUT, "firsttd_top.json")))["games"]
except Exception: pass
def ftd_strip(a, b):
    rs = FTD.get(f"{a}-{b}") or FTD.get(f"{b}-{a}")
    if not rs: return ""
    ids = [(r[6], r[7]) for r in rs if len(r) > 7 and r[6] and r[7]]
    def one(r):
        price = f' <small>FD {odds_str(r[5])}</small>' if r[5] is not None else ""
        k = f"{r[0]}|First TD|1"; SLIP_USED.add(k)
        btn = f'<button type="button" class="addmini addbs" data-k="{E(k)}" title="Add {E(r[0])} first TD to your betslip">+</button>' if r[5] is not None else ""
        return f'<span class="sp">{E(r[0])} <small>{E(r[1])}</small><b>{r[3]*100:.1f}%</b> <small>fair {E(r[4])}</small>{price}{btn}</span>'
    return (f'<div class="splays ftd"><span class="lt">First TD <small>model, whole game</small></span>{"".join(one(r) for r in rs)}'
            f'<a class="ftdmore" href="https://betsweep.co/firsttd/">Every player + FanDuel prices →</a></div>')
def _last(n):
    """surname for the coverage line: 'Asante Samuel Jr.' -> 'Samuel Jr.' (11/11: it printed 'Jr.' for the corner)"""
    t = str(n).split(" ")
    return " ".join(t[-2:]) if len(t) > 2 and t[-1].rstrip(".") in ("Jr", "Sr", "II", "III", "IV") else t[-1]
def cov_strip(a, b):
    """Mike Clay WR-CB read for both teams' receivers (flags.py WRCB): who draws the softer corner this week. One line per game card."""
    def arrow(c):
        dtr, dfr = c.get("d_tr"), c.get("d_fr")
        if dtr is not None and abs(dtr) > 1: dtr = dtr / 100.0
        if dtr is None or dfr is None: return "·", "cov-n"
        if dtr >= 0.08 and dfr >= 0.15: return "▲", "cov-up"
        if dtr <= -0.08 and dfr <= -0.15: return "▼", "cov-dn"
        return "·", "cov-n"
    def team(t):
        rs = sorted([c for c in FE.WRCB.values() if c.get("team") == t], key=lambda c: -(c.get("tgt") or 0))
        if not rs: return ""
        out = []
        for c in rs:
            ar, cls = arrow(c); dtr, dfr = c.get("d_tr"), c.get("d_fr")
            if dtr is not None and abs(dtr) > 1: dtr = dtr / 100.0
            tip = f"vs {c['cb']}" + (f" on ~{(c['exp']*100 if c['exp'] <= 1 else c['exp']):.0f}% of routes" if c.get("exp") is not None else "") + (f" · Clay: targets {dtr*100:+.0f}%, pts/route {dfr:+.2f} vs his season rates" if dtr is not None and dfr is not None else "")
            out.append(f'<span class="sp {cls}" title="{E(tip)}">{E(_last(c["name"]) if len(c["name"]) > 14 else c["name"])} <small>{E(_last(c["cb"]))}</small><b>{ar}</b></span>')
        return f'<span class="covt"><em>{t}</em>{"".join(out)}</span>'
    ta, tb = team(a), team(b)
    if not (ta or tb): return ""
    return (f'<div class="splays cov"><span class="lt">Coverage <small>Clay WR-CB · ▲ softer corner · ▼ tougher</small></span>{ta}{tb}</div>')
def ctx_strip(a, b):
    """Context desk (11/4): game-level notes from stakes.py (standings, short week, primetime, referee), def_inj.py (defensive report) and any
    other ctx_*.json 'games' entries - one collapsible line per card; watch notes are shown open."""
    ns = getattr(FE, "CTX_G", {}).get(frozenset([a, b]), [])
    if not ns: return ""
    order = {"bad": 0, "watch": 1, "good": 2, "info": 3}
    ns = sorted(ns, key=lambda n: order.get(n.get("k"), 9))
    items = "".join(f'<li class="cx-{E(n.get("k", "info"))}"><b>{E(n.get("tag", ""))}</b> {E(n.get("txt", ""))}</li>' for n in ns)
    head = " · ".join(E(n["tag"]) for n in ns[:4]) + (" · …" if len(ns) > 4 else "")
    return f'<details class="splays ctx"{" open" if any(n.get("k") in ("bad", "watch") for n in ns) else ""}><summary><span class="lt">Context <small>{head}</small></span></summary><ul class="cxl">{items}</ul></details>'
try: VOICE = json.load(open(os.path.join(OUT, "voice.json")))
except Exception: VOICE = {}
SWEEPCARD_JS = r"""<style>.swcard{display:block;margin:6px 0 10px;font:inherit;font-size:13px;font-weight:700;padding:8px 12px;border-radius:999px;border:1.5px solid #d7332a;background:transparent;color:#d7332a;cursor:pointer;text-align:left;max-width:100%}
.swcard:active{background:#d7332a;color:#fff}.swov{position:fixed;inset:0;background:rgba(10,14,24,.86);z-index:9999;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:16px}
.swov img{max-width:min(92vw,520px);max-height:70vh;border-radius:12px}.swov .row{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}.swov button,.swov a{font:inherit;font-weight:700;font-size:14px;padding:10px 14px;border-radius:10px;border:0;background:#f4efe3;color:#0d1626;text-decoration:none;cursor:pointer}.swov .p{background:#d7332a;color:#fff}</style>
<script>(function(){   // owner 11/10: Sweep says share cards - drawn in the browser, square (feed) or story size, shared as an image
  if (window.__swc) return; window.__swc = 1;
  var LOGO = new Image(); LOGO.src = '/wordmark.png';
  /* owner 11/27: both teams' logos in the card's top right corner. They load when a card is first opened; a card drawn before they
     arrive is drawn again when they do. A game id that is not two NFL teams gets none. */
  var TL = {};
  function tlogo(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TL[t]){ TL[t] = new Image(); TL[t].src = '/s/__HMSET__/' + t.toLowerCase() + '-l.webp'; }
    if (done && !(TL[t].complete)) TL[t].addEventListener('load', done); return TL[t]; }   // owner 11/10: the real wordmark on the card (cream letters, red sweep), not the word set in red type
  function wrap(ctx, text, maxW){ var w = String(text).split(/\s+/), lines = [], cur = ''; w.forEach(function(x){ var t = cur ? cur + ' ' + x : x; if (ctx.measureText(t).width > maxW && cur){ lines.push(cur); cur = x; } else cur = t; }); if (cur) lines.push(cur); return lines; }
  function draw(d, story){
    var W = 1080, H = story ? 1920 : 1080, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    x.fillStyle = '#0d1626'; x.fillRect(0, 0, W, H);
    x.strokeStyle = 'rgba(244,239,227,.06)'; x.lineWidth = 3; for (var i = -H; i < W; i += 90){ x.beginPath(); x.moveTo(i, H); x.lineTo(i + H, 0); x.stroke(); }   // chalk lines
    var top = story ? 300 : 90, pad = 90;
    x.fillStyle = '#d7332a'; x.fillRect(pad, top, 16, 120);
    x.fillStyle = '#f4efe3'; x.font = 'italic 800 64px "Barlow Condensed", Impact, sans-serif'; x.fillText('SWEEP SAYS', pad + 40, top + 62);
    x.fillStyle = 'rgba(244,239,227,.7)'; x.font = '700 40px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText((d.g || '') + '  \u00b7  WEEK ' + (d.w || ''), pad + 40, top + 112);
    // the footer is measured first so the take above it knows its room: the wordmark when it has loaded, the old red word when it has not
    var hasLogo = LOGO.complete && LOGO.naturalWidth > 0, lw = story ? 500 : 430, lh = hasLogo ? Math.round(lw * LOGO.naturalHeight / LOGO.naturalWidth) : 0;
    var ty = H - (story ? 182 : 52), ftop = hasLogo ? ty - 44 - lh : ty - 110;   // ty = the small print's baseline, ftop = top of the footer
    x.fillStyle = '#f4efe3'; var fs = story ? 66 : 58, maxL = story ? 9 : 6, y0 = top + 220, room = ftop - (story ? 60 : 34) - (d.l ? 170 + (story ? 80 : 30) : 0) - y0, ls;
    for (;;){ x.font = '600 ' + fs + 'px Georgia, "Times New Roman", serif'; ls = wrap(x, '“' + d.t + '”', W - pad * 2); if ((ls.length <= maxL && ls.length * fs * 1.25 <= room) || fs <= 40) break; fs -= 2; }
    var y = y0; ls.slice(0, maxL).forEach(function(l){ x.fillText(l, pad, y); y += fs * 1.25; });
    if (d.l){ y += story ? 80 : 30; var bh = 170; x.fillStyle = '#f4efe3'; x.fillRect(pad, y, W - pad * 2, bh); x.fillStyle = '#d7332a'; x.fillRect(pad, y, 14, bh);
      x.fillStyle = '#6b655c'; x.font = '700 32px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('THE LEG THAT BACKS IT', pad + 44, y + 52);
      x.fillStyle = '#0d1626'; var lf = 52, lt = d.l; x.font = '800 52px "Barlow Condensed", Arial Narrow, sans-serif'; while (x.measureText(lt + '   ' + d.o).width > W - pad * 2 - 80 && lf > 30){ lf -= 2; x.font = '800 ' + lf + 'px "Barlow Condensed", Arial Narrow, sans-serif'; }
      x.fillText(lt, pad + 44, y + 122); x.fillStyle = '#d7332a'; x.textAlign = 'right'; x.fillText(d.o || '', W - pad - 30, y + 122); x.textAlign = 'left'; }
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).reverse().forEach(function(t, i){ var im = tlogo(t); if (!im || !im.complete || !im.naturalWidth) return;
      var bh2 = 120, bw2 = Math.min(170, bh2 * im.naturalWidth / im.naturalHeight), hh = bw2 * im.naturalHeight / im.naturalWidth; x.drawImage(im, W - pad - (i + 1) * 180 + (180 - bw2) / 2, top + (bh2 - hh) / 2, bw2, hh); });
    if (hasLogo) x.drawImage(LOGO, pad, ty - 44 - lh, lw, lh); else { x.fillStyle = '#d7332a'; x.font = 'italic 900 64px "Barlow Condensed", Impact, sans-serif'; x.fillText('BetSweep', pad, ty - 48); }
    x.fillStyle = 'rgba(244,239,227,.75)'; x.font = '600 32px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('betsweep.co  \u00b7  21+  \u00b7  gamble responsibly', pad, ty);
    return c; }
  function show(d){ var ov = document.createElement('div'); ov.className = 'swov'; document.body.appendChild(ov); var story = false;
    function render(){ var c = draw(d, story); ov.innerHTML = '<img alt="Sweep says card"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="size">' + (story ? 'Square (feed)' : 'Story size') + '</button>' + (d.u ? '<a href="' + d.u + '" target="_blank" rel="noopener">Bet the leg on FanDuel</a>' : '') + '<button type="button" data-a="close">Close</button></div>';
      ov.querySelector('img').src = c.toDataURL('image/png'); ov._c = c; }
    render();
    if (!(LOGO.complete && LOGO.naturalWidth > 0)) LOGO.addEventListener('load', function(){ if (ov.parentNode) render(); });
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).forEach(function(t){ tlogo(t, function(){ if (ov.parentNode) render(); }); });
    ov.addEventListener('click', function(ev){ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if (ev.target === ov || a === 'close'){ ov.remove(); return; }
      if (a === 'size'){ story = !story; render(); return; }
      if (a === 'share'){ ov._c.toBlob(function(b){ var fn = 'sweep-says-' + String(d.g).replace(/\W+/g, '-').toLowerCase() + (story ? '-story' : '') + '.png', file = new File([b], fn, {type: 'image/png'}), txt = 'Sweep says: ' + d.t + (d.l ? '\nThe leg: ' + d.l + ' ' + d.o : '') + '\nbetsweep.co';
        if (navigator.canShare && navigator.canShare({files: [file]})) navigator.share({files: [file], text: txt}).catch(function(){});
        else { var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); } }, 'image/png'); } }); }
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.swcard'); if (!b) return; ev.preventDefault(); ev.stopPropagation();
    show({g: b.getAttribute('data-g'), t: b.getAttribute('data-t'), l: b.getAttribute('data-l'), o: b.getAttribute('data-o'), u: b.getAttribute('data-u'), w: b.getAttribute('data-w')}); }, true);
})();</script>
"""
_WX_WORDS = re.compile(r"\b(rain|rainy|wind|windy|gust|gusts|gusting|snow|snowy|storm|storms|weather|wet|sleet|forecast)\b", re.I)
def wx_high(a, b):
    """(True, "wind 25 mph, gusts 48, 98% rain") when the game's kickoff forecast is HIGH under an open sky (the boards' WX; a dome or a
    roof that can close is indoors), else (False, "")"""
    w = WX.get(frozenset([a, b])) or {}
    if w.get("risk") != "HIGH" or str(w.get("roof") or "").lower() in ("dome", "closed", "retractable"): return False, ""
    bits = []
    if w.get("wind") is not None: bits.append(f"wind {w['wind']:.0f} mph" + (f", gusts {w['gust']:.0f}" if (w.get("gust") or 0) >= 20 else ""))
    if (w.get("pch") or 0) >= 30 and str(w.get("ptype") or "") not in ("", "none"): bits.append(f"{w['pch']:.0f}% {w['ptype']}")
    return True, ", ".join(bits)
def voice_line(gid):
    """'Sweep says' (owner 11/4: personality): one line per game written by the rebuild session into out/voice.json per RUNBOOK Step 3-voice.
    Missing file or game = nothing printed; the line is never generated by this script - except the forecast clause below."""
    t = (VOICE.get("games") or {}).get(gid)
    if not (t and int(VOICE.get("week") or 0) == int(WEEK)): return ""
    # owner 12/4 10:22 AM ("Yes make sweep says better", after "Sweep says itself doesn't read the weather yet"): lines are written once,
    # early in the week, and the forecast moves after. A game whose kickoff forecast is HIGH under an open sky gets the forecast on its
    # line when the line does not already talk about the weather (the facts are the weather feed's, nothing else is added).
    _a, _b = (gid.split("-") + [""])[:2]; _hi, _clause = wx_high(_a, _b)
    if _hi and _clause and not _WX_WORDS.search(t): t = t.rstrip() + f" Kickoff forecast: {_clause}."; VOICE_WX_ADDED.append(gid)
    VOICE_SHOWN[gid] = t
    SWEEP_BTNS[gid] = sweep_card(gid, t)   # audit 11/10: the same button rides on the home page's game cards (out/sweepcards.json -> build_today.py)
    return f'<p class="sweepsays"><i>Sweep says</i>{E(t)}</p>' + SWEEP_BTNS[gid]
SWEEP_BTNS = {}
VOICE_WX_ADDED = []; VOICE_WX_OVER = []   # 12/4: lines that got the forecast clause; over leans set aside for a HIGH open-air forecast
VOICE_SHOWN = {}   # 12/4: the line as the card shows it (for the Today page, via out/sweepcards.json)
def sweep_lean(gid, a, b):
    """owner 11/10 ("I'd roll with sweep says more often" - Sweep says called the under while the card's best parlay printed Over 45.5 +
    MIN ML): what the game's Sweep says line tells a bettor to do, as the rebuild session wrote it down next to the line (voice.json
    "leans": {gid: {"total": "under" | "over", "side": "<TEAM>"}}, RUNBOOK 1v). Only that field counts - the text of the line is never
    parsed, and a game with no line this week has no lean. Returns {"total": "UNDER" | "OVER" | None, "side": a | b | None} or None."""
    try:   # a malformed file must never stop the boards: anything unexpected reads as "no lean"
        if not ((VOICE.get("games") or {}).get(gid) and int(VOICE.get("week") or 0) == int(WEEK)): return None
        lv = VOICE.get("leans"); x = lv.get(gid) if isinstance(lv, dict) else None
        if not isinstance(x, dict): return None
        t = str(x.get("total") or "").strip().upper(); sd = str(x.get("side") or "").strip().upper()
        out = {"total": t if t in ("UNDER", "OVER") else None, "side": sd if sd in (a, b) else None}
        # 12/4 (owner: "Yes make sweep says better"): an over call written before the forecast turned HIGH under an open sky no longer
        # steers the card - the best parlay would have to carry the Over the weather argues against (the card already drops it, 10:09 AM)
        if out["total"] == "OVER" and wx_high(a, b)[0]: out["total"] = None; VOICE_WX_OVER.append(gid)
        return out if out["total"] or out["side"] else None
    except Exception: return None
def lean_text(lean): return " and ".join(x for x in (("the " + lean["total"].lower()) if lean.get("total") else "", lean.get("side") or "") if x)
LEAN_LOG = []   # one entry per game with a lean: what it was, the slip built under it and the slip the same run would have printed without it
_RISKW = {"bad": 3, "watch": 1, "good": -1}
def _risk(l):
    """the share card's risk gate, in step with sweep.risk_score since 11/17: graded tag weights replace the kind's default, and the
    hard-risk tags (Losing side, Blowout script, Losing zone ...) never wash out against good flags (owner 11/15). Until then a Losing
    side leg with three good flags counted as low risk here and rode on the card."""
    fs = l.get("flags") or []
    s = sum(_SWPB.TAG_W[f.get("tag")] if f.get("tag") in _SWPB.TAG_W else _RISKW.get(f.get("k"), 0) for f in fs)
    if {f.get("tag") for f in fs} & _SWPB.HARD_RISK: s = max(s, 2)
    return max(0, s)
SWEEP_NOTES = []   # (gid, why) for every game line whose card shares the line alone - printed after the build so the run can fix line or pick
_PLAY_RE = re.compile(r"\b(?:play|take|bet|back|ride|tail|hammer|grab)\s+((?:[A-Z][A-Za-z.'\-]+\s?){1,3})")
def _last(n): return re.sub(r"\s+(Jr\.?|Sr\.?|II|III|IV|V)$", "", str(n).strip()).split(" ")[-1]
def _half_up(x): return int(math.floor(float(x) + 0.5))
def sweep_pick(gid, line, pick, legs):
    """-> (leg, "") or (None, why). The leg is the rebuild session's pick for this line (voice.json "picks": {gid: "Player|Market|Line"},
    RUNBOOK 1v) and nothing else. owner 11/10 evening ("You're saying play Skattebo catching passes and then share a different leg. I like
    McCarthy passing but that's not what sweep says"): the card used to fall back to the game's safest leg when the pick was refused,
    which put McCarthy's passing yards under a line about Skattebo. Now a pick that is missing, is not on this game's board, has no
    price, belongs to a player who is out or questionable, is not low risk (score 2+), or is not a player the line itself tells the
    reader to play, leaves the card with the line alone - never with another leg."""
    a, b = (gid.split("-") + [""])[:2]
    if not pick: return None, "no pick written for this line"
    pp = [x.strip() for x in str(pick).split("|")]
    try: want = _half_up(pp[2]) if len(pp) > 2 and pp[2] != "" else 1
    except Exception: return None, f"pick '{pick}' has a line that is not a number"
    if len(pp) < 2: return None, f"pick '{pick}' is not Player|Market|Line"
    cand = [l for l in legs if l["team"] in (a, b) and l["player"] == pp[0] and l["market"] == pp[1] and _half_up(l["line"] or 1) == want]
    if not cand: return None, f"pick '{pick}' is not a leg on this game's board" + (" (the boards carry no player unders)" if pp[1].startswith("Under") else "")
    l = cand[0]
    if l["status"] in ("OUT", "BYE", "QUESTIONABLE"): return None, f"pick '{pick}': the player is {l['status']}"
    if l.get("odds") is None or l.get("p") is None: return None, f"pick '{pick}' has no FanDuel price"
    # owner 11/10 ("Skattebo's the unquestioned guy in that room ... if he's back he'll be full go"): the owner can clear a player's flags for
    # the share card by name (voice.json "owner_ok": ["Cam Skattebo"], RUNBOOK 1v). It never clears OUT / questionable above.
    _ok = VOICE.get("owner_ok") if isinstance(VOICE.get("owner_ok"), list) else []
    if _risk(l) >= 2 and pp[0] not in _ok:
        tags = [f.get("tag", "") for f in (l.get("flags") or []) if f.get("k") in ("bad", "watch")]
        return None, f"pick '{pick}' is not low risk (score {_risk(l)}: {', '.join(tags[:4])})"
    # the play the line names must be the pick: "play Skattebo catching passes" cannot ride with a McCarthy leg
    board = {_last(x["player"]) for x in legs if x["team"] in (a, b)}
    told = {w.strip(".,'") for m in _PLAY_RE.finditer(str(line)) for w in m.group(1).split()} & board
    if told and _last(pp[0]) not in told: return None, f"the line tells the reader to play {' / '.join(sorted(told))} but the pick is {pp[0]}"
    return l, ""
def sweep_card(gid, line):
    """owner 11/10: shareable 'Sweep says' card - the game's line plus the ONE low-risk leg that backs it (sweep_pick), or the line alone.
    The image is drawn in the browser (SWEEPCARD_JS), nothing is stored."""
    a, b = (gid.split("-") + [""])[:2]
    leg, why = sweep_pick(gid, line, (VOICE.get("picks") or {}).get(gid) if isinstance(VOICE.get("picks"), dict) else None, LEGS)
    if leg is None: SWEEP_NOTES.append((gid, why))
    lt = lu = lo = ""
    if leg is not None:
        mk = leg["market"]
        if mk == "Anytime TD": lt = f'{leg["player"]} anytime TD'
        elif mk.startswith("Under "): lt = f'{leg["player"]} under {leg["line"]:g} {mk[6:].lower()}'
        elif mk in ("Moneyline", "Spread", "Total") or leg["player"].startswith(("Over ", "Under ")): lt = leg["player"]
        else: lt = f'{leg["player"]} {int(leg["line"] or 1)}+ {_mlow(mk)}'
        lo = odds_str(leg["odds"]); ids = fd_ids(leg)
        if ids: lu = f"https://sportsbook.fanduel.com/addToBetslip?marketId={ids[0]}&selectionId={ids[1]}"
    try: _gi = game_for(a, b)   # audit 11/10: "WAS @ NYG" from the schedule; a-b is the scripts tab's order, not away-home
    except Exception: _gi = None
    _glab = (f'{_gi["away_team"]} @ {_gi["home_team"]}' if _gi and str(_gi.get("location") or "").strip().lower() != "neutral" else f"{a} vs {b}")
    return (f'<button type="button" class="swcard" data-g="{E(_glab)}" data-t="{E(line)}" data-l="{E(lt)}" data-o="{E(lo)}" data-u="{E(lu)}" data-w="{WEEK}">'
            f'Share this take{(" + " + E(lt)) if lt else ""}</button>')
PROBIT = {r[0]: r[3:11] for r in json.load(open(os.path.join(HERE, "probit.json")))}
import calib as CALIB
exec(open(os.path.join(HERE, "brand.py")).read())   # NAMES, TEAMCOL, badge(), PLAYS, SWOOSH, LOGO, LOGO_S, BANNER
# owner 11/28 4:43 PM: the sweep round a team's name (ring before the first letter, the run under them, rising past the last into the arrow);
# template.html's fitSweep() fits it to the letters once the fonts are in
# owner 11/28 8:15 PM: his own 32 name stickers (assets/sw/<team>.webp, transparent; letter holes made black, all scaled by one factor so
# the letters match; shipped to /s/sw/). The projected winner's name IS his sticker; the plain letters stay for screen readers and the star.
SW_DIMS = {"ARI": [214, 127], "ATL": [216, 127], "BAL": [214, 127], "BUF": [221, 126], "CAR": [217, 129], "CHI": [213, 129], "CIN": [210, 129], "CLE": [223, 130], "DAL": [227, 137], "DEN": [227, 137], "DET": [221, 137], "GB": [215, 135], "HOU": [228, 133], "IND": [221, 133], "JAX": [220, 133], "KC": [221, 133], "LAC": [214, 129], "LA": [213, 125], "LV": [210, 130], "MIA": [211, 131], "MIN": [214, 127], "NE": [212, 126], "NO": [209, 126], "NYG": [210, 126], "NYJ": [239, 112], "PHI": [232, 112], "PIT": [221, 112], "SEA": [224, 112], "SF": [218, 117], "TB": [216, 116], "TEN": [235, 118], "WAS": [254, 120]}
SW_ALIAS = {"LAR": "LA", "WSH": "WAS"}
def win_name(t):
    k = SW_ALIAS.get(t, t); d = SW_DIMS.get(k)
    if not d: return f'<b title="{NAMES.get(t, t)}" data-t="{t}">{t}{NAMESWEEP}</b>'
    # owner 11/28 8:52 PM: no black outline, and the letters in the site's own text colour - the red sweep is one picture (<team>.webp),
    # the letters are a cut-out (<team>-l.webp) painted with currentColor, so they follow the theme
    return (f'<b title="{NAMES.get(t, t)}" data-t="{t}" class="bsstkb"><span class="bsvh">{t}</span>'
            f'<span class="bsstk" style="--k:{d[1] / 132:.3f};--ar:{d[0]}/{d[1]};--m:url(/s/sw/{k.lower()}-l.webp)">'
            f'<img src="/s/sw/{k.lower()}.webp" alt="" width="{d[0]}" height="{d[1]}" decoding="async"><i></i></span></b>')
# owner 11/28 7:33 PM: traced from his own 32 team tiles (BAL tile, 653 x 304 crop); letters sit in x 108-523, y 60-229.
NAMESWEEP = ('<svg class="bssw" viewBox="0 0 653 304" preserveAspectRatio="none" aria-hidden="true">'
  '<path fill="#e0262b" fill-rule="evenodd" d="M641.8 107.0 639.0 101.5 635.2 98.8 627.0 98.0 559.5 128.2 557.2 131.2 556.0 136.8 558.8 142.2 564.5 145.2 574.0 142.8 596.0 134.0 597.8 135.0 576.2 164.0 554.0 188.2 528.0 209.2 493.2 229.8 458.8 245.5 417.0 257.8 360.5 266.0 319.5 269.0 260.2 269.0 256.8 268.0 243.2 268.0 199.2 264.0 154.8 257.8 117.8 249.8 96.0 243.0 93.8 239.5 93.8 229.0 92.2 223.5 84.5 211.2 71.8 201.8 58.8 198.0 46.0 198.0 36.8 201.0 28.5 205.8 21.8 211.5 16.8 219.0 13.2 227.0 12.0 233.0 12.0 245.8 15.8 256.8 19.8 263.2 26.5 270.0 31.2 273.5 46.0 278.8 57.8 278.8 66.0 276.8 78.2 270.0 85.2 263.2 88.0 263.0 126.0 275.5 179.0 285.8 208.0 289.8 262.0 293.8 316.8 293.8 342.8 291.8 356.2 289.8 364.8 289.8 422.8 279.8 457.8 270.5 485.2 260.2 506.8 250.0 534.0 233.2 558.2 215.0 573.0 201.2 595.0 176.2 614.2 150.0 616.0 152.2 614.0 177.8 615.2 181.5 620.0 185.8 626.8 185.8 630.2 184.0 633.0 180.8 634.8 175.8 640.8 128.8ZM51.8 216.0 61.8 218.2 67.0 221.5 71.8 227.5 75.0 237.2 73.8 244.2 70.2 251.0 62.2 257.8 55.5 260.0 47.8 259.8 38.8 255.2 34.0 249.2 30.8 239.5 32.2 231.0 37.8 222.5 44.0 218.2ZM312.0 28.8 312.0 30.5 315.8 30.8 332.2 27.8 362.2 24.8 421.5 23.8 474.0 30.0 498.0 36.0 516.8 42.2 546.2 56.0 562.0 66.5 574.2 76.8 592.2 98.2 601.8 95.0 606.8 90.8 605.2 84.8 591.0 66.5 577.2 53.8 563.0 43.5 540.2 31.5 527.2 26.5 495.8 18.0 471.8 14.0 450.8 12.0 410.0 12.0 358.0 18.0 327.0 24.0 320.2 26.8 314.2 27.0Z"/></svg>')

FULL = {v if k not in("LA","LAC","NYG","NYJ") else k: k for k, v in NAMES.items()}
FULLNAME = {"Arizona Cardinals":"ARI","Atlanta Falcons":"ATL","Baltimore Ravens":"BAL","Buffalo Bills":"BUF","Carolina Panthers":"CAR","Chicago Bears":"CHI","Cincinnati Bengals":"CIN",
"Cleveland Browns":"CLE","Dallas Cowboys":"DAL","Denver Broncos":"DEN","Detroit Lions":"DET","Green Bay Packers":"GB","Houston Texans":"HOU","Indianapolis Colts":"IND",
"Jacksonville Jaguars":"JAX","Kansas City Chiefs":"KC","Las Vegas Raiders":"LV","Los Angeles Chargers":"LAC","Los Angeles Rams":"LA","Miami Dolphins":"MIA","Minnesota Vikings":"MIN",
"New England Patriots":"NE","New Orleans Saints":"NO","New York Giants":"NYG","New York Jets":"NYJ","Philadelphia Eagles":"PHI","Pittsburgh Steelers":"PIT","San Francisco 49ers":"SF",
"Seattle Seahawks":"SEA","Tampa Bay Buccaneers":"TB","Tennessee Titans":"TEN","Washington Commanders":"WAS"}

# ---- defense ranks (season + last 3) ----
DCOLS = ranks_raw[0][1:]; DCOL = {c: i for i, c in enumerate(DCOLS)}
RANKS, RANKS3 = {}, {}
block = RANKS
for r in ranks_raw[1:]:
    if not r: continue
    if str(r[0]).startswith("LAST 3"): block = RANKS3; continue
    if r[0] == "Defense" or r[0] == "": continue
    if len(r) > 1 and num(r[1]) is not None: block[r[0]] = [int(float(x)) if num(x) is not None else None for x in r[1:16]]
import rank_check as _RC
if _RC.degenerate(RANKS3):          # 12/5: every team tied at #1 over the last 3 weeks is an empty window, not a ranking - show no L3 rank
    print("warn: the defense ranks' last-3 block is all one rank - the boards show no L3 ranks (rank_check.py)"); RANKS3.clear()
def drank(opp, col, last3=False):
    t = (RANKS3 if last3 else RANKS).get(opp); return None if not t or col not in DCOL else t[DCOL[col]]
def rank_color(r):
    t = (r - 1) / 31
    if t < 0.5: h = 140 - 95 * (t / 0.5); l = 0.30 + 0.08 * (t / 0.5)
    else: h = 45 - 45 * ((t - 0.5) / 0.5); l = 0.38 - 0.10 * ((t - 0.5) / 0.5)
    return f"hsl({h:.0f} 62% {l*100:.0f}%)"

# ---- schedule / venues ----
GAMES = []
with open(os.path.join(IN, "games.csv"), newline="") as f:
    for g in csv.DictReader(f):
        if g["season"] == "2026" and g["week"] == str(WEEK) and g["game_type"] == "REG":
            GAMES.append(g)
def game_for(a, b):
    for g in GAMES:
        if {g["away_team"], g["home_team"]} == {a, b}: return g
    return None

# ---- weather by team pair ----
WX = {}
wh = weather_raw[0]
for r in weather_raw[1:]:
    if len(r) < 4 or str(r[0]) != str(WEEK): continue
    r = r + [""] * (16 - len(r))
    _vh = re.search(r"\((\w+) home\)", str(r[4]))
    if _vh and _vh.group(1) not in (r[2], r[3]): continue   # stale row: the matchup columns rolled to this week but the venue/forecast are still last week's refresh (seen Tue 10/20: Week 6 Lambeau wind under CLE-TEN)
    WX[frozenset([r[2], r[3]])] = {"roof": r[5], "temp": num(r[8]), "wind": num(r[9]), "gust": num(r[10]), "ptype": r[11], "pch": num(r[12]), "risk": {"MODERATE": "MED"}.get((r[14] or "").split()[0], (r[14] or "").split()[0]) if r[14] else "", "updated": r[7],
                                  "src": r[6], "field": r[13], "rng": r[15]}   # 11/24: several forecasts (feeds: wx_multi.py) - what it stands on, the last look, the range

# ---- availability ----
OUT_LIST = defaultdict(list); QUEST = {}
for r in avail_raw[1:]:
    if len(r) < 5 or str(r[0]) != str(WEEK): continue
    r = r + [""] * (13 - len(r))
    if r[4] == "OUT": OUT_LIST[r[2]].append((r[1], r[3], r[9]))
    if r[4] == "QUESTIONABLE": QUEST[r[1]] = r[9]

# ---- game scripts ----
SCRIPTS = {}
for r in scripts_raw[1:]:
    if len(r) < 11 or not r[0]: continue
    SCRIPTS[r[0]] = (r[0], r[1], num(r[2]), num(r[3]), num(r[5]), num(r[6]), num(r[7]), num(r[8]), num(r[9]), r[10])

# ---- leg board ----
LEGS = []
for r in legs_raw[1:]:
    if len(r) < 17 or not r[0]: continue
    r = r + [""] * (18 - len(r))
    _p, _bk = pct(r[10]), pct(r[12]); _ps = CALIB.shown(_p, _bk, r[1], line=num(r[2]), proj=num(r[7]), player=r[0])   # shown % = raw model blended toward the price (calib.py); edge follows it
    LEGS.append({"player": r[0], "market": r[1], "line": num(r[2]), "odds": num(r[3]), "team": r[4], "opp": r[5], "status": r[6], "proj": num(r[7]),
                 "p": _ps, "fair": r[11], "book": _bk, "edge": (_ps - _bk) if _ps is not None and _bk is not None else pct(r[13]), "verdict": r[14], "warn": r[15], "game": r[16], "kick": r[17], "raw_p": _p})
_nlad = CALIB.ladder_legs(LEGS, "player", "market", "line", "raw_p", "book", "proj", "p", "edge", nd=0)   # 11/24: same ladder rule as the builder (calib.ladder)
# owner 11/6: the red-zone TD model (rztd.py) graded better than the projection model and FanDuel on Weeks 6-8 anytime-TD legs (345 legs: log loss
# 0.600 vs 0.605 raw, 0.614 FanDuel) - the builder already averaged it in; the boards' TD picks and parlays now use the same average.
try:
    import rztd as _RZ
    _rzt = json.load(open(os.path.join(OUT, "rztd.json")))
    if int(_rzt.get("week", 0)) == int(WEEK):
        _nrzb = 0
        for l in LEGS:
            if l["market"] != "Anytime TD" or l.get("raw_p") is None or "/" in l["player"]: continue
            v = _RZ.lookup(_rzt["players"], l["player"], l["team"])
            if not v: continue
            l["raw_p"] = (1 - _RZ.RZ_W) * l["raw_p"] + _RZ.RZ_W * v["p"]; l["p"] = CALIB.shown(l["raw_p"], l["book"], l["market"], player=l["player"])
            if l["p"] is not None and l.get("book") is not None: l["edge"] = l["p"] - l["book"]
            _nrzb += 1
        print(f"boards: red-zone TD model averaged into {_nrzb} anytime-TD legs")
except Exception as _e: print("note: boards red-zone TD model skipped:", _e)
def odds_str(o):
    if o is None: return ""
    return f"+{int(o)}" if o > 0 else f"{int(o)}"

# ---- player flags (flags.py): this-season form, usage, matchup, weather, script, injuries/vacated volume, FD line hit-rate ----
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flags as FLAGS
import wxfx as WXFX   # 11/28: rain, snow or wind across a board header when the kickoff forecast plainly says so
FE = FLAGS.Engine(IN, WEEK)
# owner 11/15 ("Yes build all of that"): the honest chance - what graded FanDuel legs at this price in this market have actually hit,
# nudged a little by the model (honest.py). The game-card parlay shows and prices itself on it; the model's own number stays in the tooltip.
import honest as HONEST
HON = HONEST.load(IN)
import sweep as _SWPB
import sgp as _SGPB; _SGPC = _SGPB.load()   # FanDuel's same-game price, estimated from its own quotes on our posted slips (owner 11/17)
import bp_pick as _BPK   # which candidate slip the card shows (11/17 evening)
_FAILED_TAGS = {t for t, _w in _SWPB.TAG_W.items() if _w == 0}   # flags that failed the Tuesday grade: off the boards, still on the player page
import faceoff as FACEOFF   # receiver face-off on each game card (owner 10/22: Burden over Odunze was visible in usage + corner data)
try: FO = FACEOFF.load(IN, WEEK)
except Exception as e: FO = {}; print("note: receiver face-off unavailable:", e)
def faceoff_block(a, b):
    try: return FACEOFF.block(FO, LEGS, FE.WRCB, a, b)
    except Exception as e: print("note: face-off failed for", a, b, e); return ""
# owner 11/5: defense vs role (defrole.py) - small tested nudge on the shown % (so the best parlays and edges see it) + a note flag
try:
    import defrole as DEFROLE
    _DRD = DEFROLE.load(IN, WEEK)
except Exception as e: print("note: defense vs role unavailable:", e); _DRD = None
for l in LEGS:
    try: fl = FE.leg(l)
    except Exception: fl = []
    if _DRD and l.get("p") is not None:
        try:
            _p2, _note, _inf = _DRD.adjust(l["player"], l["team"], l["opp"], l["market"], l["p"])
            if _inf:
                l["p"] = _p2
                if l.get("book") is not None: l["edge"] = _p2 - l["book"]
                _gap = _inf["shr"] - _inf["lg"]
                fl = list(fl) + [{"k": "good" if _gap > 0.05 else "watch" if _gap < -0.05 else "info", "tag": f"vs {_inf['role']}s", "txt": _note}]
        except Exception: pass
    try: fl = [f for f in FE.strip_overruled(l["player"], list(fl)) if f.get("tag") not in _FAILED_TAGS]   # flags the owner marked wrong / flags that failed the grade
    except Exception: pass
    try:
        _mp = l.get("raw_p") if l.get("raw_p") is not None else l.get("p")
        l["br"] = HON.band(l["market"], l["odds"]) if l.get("odds") is not None else None
        l["hp"] = HON.chance(l["market"], l["odds"], _mp) if l.get("odds") is not None else None
    except Exception: l["br"] = l["hp"] = None
    l["flags"] = fl; l["warn"] = FLAGS.warn_text(fl); l["note"] = FLAGS.note_text(fl); l["good"] = FLAGS.good_text(fl); l["hit"] = FLAGS.hit_of(fl)
# ---- projected snap share (projsnaps.py): recency-weighted share, redistributed for same-position OUTs / returners; computed once
# per build, out/projsnaps.json is read by build_builder.py. Shown as a small chip on each player's row; nothing else uses it. ----
import projsnaps as PS
try: PROJSN = PS.build(IN, OUT, WEEK)
except Exception as e: print("warn: projected snaps skipped:", e); PROJSN = {}
def snaps_chip(name):
    s = PROJSN.get(name)
    if not s or s.get("proj") is None: return ""
    l3 = " · ".join(f"{x*100:.0f}" for x in s.get("l3") or [])
    tip = "Projected offensive snap share for this game; last three games newest first" + (f"; {s['why']}" if s.get("why") else "")
    return f'<span class="role sn" title="{E(tip)}">Snaps ~{s["proj"]*100:.0f}%{f" ({l3})" if l3 else ""}</span>'
def flag_tip(l):
    """Tooltip text for a leg: bad / watch / good lines, in that order."""
    parts = []
    for k, lab in (("bad", "RISK"), ("watch", "WATCH"), ("info", "NOTE"), ("good", "PLUS")):
        for f in l.get("flags", []):
            if f["k"] == k: parts.append(f"{lab}: {f['txt']}")
    return " | ".join(parts) if parts else "no flags"
def flags_html(name, team=None, pos=None, opp=None):
    fl = FE.player(name, team, pos, opp)
    if not fl: return '<div class="flags empty"><span class="fg info">no flags</span></div>'
    pills = "".join(f'<span class="fg {f["k"]}" title="{E(f["txt"])}">{E(f["tag"])}</span>' for f in fl)
    items = "".join(f'<li class="{f["k"]}"><b>{E(f["tag"])}</b>{E(f["txt"])}</li>' for f in fl)
    nb = sum(1 for f in fl if f["k"] == "bad"); ng = sum(1 for f in fl if f["k"] == "good")
    return f'<details class="flags"><summary>{pills}<i class="more" title="tap for the full read">{nb} risk · {ng} plus ▾</i></summary><ul>{items}</ul></details>'

# ---- FanDuel main line per player + market (line priced nearest -112) ----
MAIN = {}
for l in LEGS:
    if l["market"] in ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions") and l["odds"] is not None and l["line"] is not None:
        k = (l["player"], l["market"]); d = abs(l["odds"] + 112)
        if k not in MAIN or d < MAIN[k][1]: MAIN[k] = (l["line"], d, l["proj"], l)
MK_OF = {"pass yds": "Passing Yards", "rush yds": "Rushing Yards", "rec yds": "Receiving Yards", "rec": "Receptions"}
# owner 10/28: FanDuel's anytime-TD price + a "+" on the TD chip too (RB/QB: the rush TD chip, WR/TE: the TD chip - one per player)
ATD = {}
for l in LEGS:
    if l["market"] == "Anytime TD" and l["odds"] is not None and "/" not in l["player"] and l["player"] not in ATD: ATD[l["player"]] = l
def fd_note(player, label, val):
    if label in ("TD", "rush TD"):
        leg = ATD.get(player)
        if not leg or leg.get("p") is None or leg.get("status") in ("OUT", "BYE"): return ""
        return (f'<span class="fd" title="FanDuel anytime touchdown at {odds_str(leg["odds"])}; model {leg["p"]*100:.0f}%">FD anytime TD'
                f'<small class="fdo">{odds_str(leg["odds"])}</small>{plus_btn(leg)}</span>')
    mk = MK_OF.get(label)
    if not mk or (player, mk) not in MAIN: return ""
    line, _, _, leg = MAIN[(player, mk)]; v = num(val)
    if v is None: return ""
    diff = v - line; cls = "up" if diff > 0 else "down"
    # owner 10/26: "+" right on the stat adds FanDuel's line for it (the rung priced nearest -112) to the betslip
    add = plus_btn(leg) if leg.get("p") is not None and leg.get("status") not in ("OUT", "BYE") else ""
    dtxt = f"{diff:+.1f}" if mk == "Passing TDs" else f"{diff:+.0f}"   # 11/23: touchdowns need the decimal (2.4 against a 3+ line reads -0.6, not -1)
    return (f'<span class="fd {cls}" title="FanDuel main line {line:g}+ at {odds_str(leg["odds"])} (the rung priced nearest -112) vs the model">FD {line:g} <b>{dtxt}</b>'
            f'<small class="fdo">{odds_str(leg["odds"])}</small>{add}</span>')

# ---- boards blocks ----
blocks = []; i = 0
while i < len(boards):
    r = boards[i]
    if r and str(r[0]).startswith("🏈") and " vs " in r[0]:
        m = re.match(r"🏈 (\w+) vs (\w+)", r[0]); players = []; j = i + 2
        while j < len(boards) and boards[j] and boards[j][0] and "|" not in boards[j][0] and not str(boards[j][0]).startswith("🏈"):
            players.append(boards[j] + [""] * (17 - len(boards[j]))); j += 1
        if players: blocks.append((m.group(1), m.group(2), players))
        i = j
    else: i += 1
# Replacement starters with no game log (fillin.py): the real starter takes over the stand-in's row, same projection, tagged
import fillin as FILLIN
FILLS = FILLIN.load(IN, WEEK); FILL_BY_STANDIN = FILLIN.by_standin(FILLS); FILL_BY_NAME = {f["player"]: f for f in FILLS}
for _a, _b, _pl in blocks:
    for _p in _pl:
        f = FILL_BY_STANDIN.get(_p[0])
        if f and _p[2] == f["team"]: _p[0] = f["player"]; _p[7] = "FILL-IN STARTER"
FE.FILLIN = {f["player"]: f["note"] for f in FILLS}
if FILLS: print("fill-in starters:", ", ".join(f"{f['player']} ({f['team']}, for {f['for']}, on {f['standin']}'s row)" for f in FILLS))
# owner 11/1 ("How come Charbonnet's not on our matchup boards"): a returning starter with no 2026 game log has no row on the sheet's boards
# tab (the projection tabs only know players with a log), though the builder prices him (returning.py). Give him a row from the same
# projection - last year's share x this team's volume, first-game discounts - tagged RETURNING STARTER. Source: this week's availability rows
# marked CLEARED / ACTIVE / QUESTIONABLE whose reason says "no 2026 game log" (Step 2a writes them that way).
try:
    import returning as _RET
    _PRIOR = _RET.load_prior(HERE); _TVOL = _RET.team_volume(IN, WEEK); _nret = []
    _onboard = {_RET.normname(_p[0]) for _a, _b, _pl in blocks for _p in _pl}
    for _r in avail_raw[1:]:
        if len(_r) < 10 or str(_r[0]) != str(WEEK) or str(_r[4]).strip().upper() not in ("CLEARED", "ACTIVE", "QUESTIONABLE"): continue
        if "no 2026 game log" not in str(_r[9]).lower() or _RET.normname(_r[1]) in _onboard or str(_r[3]) not in ("RB", "WR", "TE"): continue
        _blk = next(((_a, _b, _pl) for _a, _b, _pl in blocks if _r[2] in (_a, _b)), None)
        _pr = _RET.project(_r[1], _r[2], _r[3], _PRIOR, _TVOL) if _blk else None
        if not _pr: continue
        _opp = _blk[1] if _blk[0] == _r[2] else _blk[0]
        _tch = (_pr["tgt"] + _pr["car"]) or 1; _rtd = _pr["lam_td"] * _pr["car"] / _tch; _ctd = _pr["lam_td"] * _pr["tgt"] / _tch
        _ppr = 0.1 * (_pr["rushy"] + _pr["recy"]) + _pr["rec"] + 6 * _pr["lam_td"]
        _blk[2].append([_r[1], "", _r[2], _r[3], _opp, f"{_ppr:.2f}", "", "RETURNING STARTER", "", f"{_pr['rushy']:.1f}" if _pr["car"] >= 1 else "",
                        f"{_pr['recy']:.1f}", f"{_pr['rec']:.1f}", "", f"{_rtd:.2f}" if _pr["car"] >= 1 else "", f"{_ctd:.2f}", "", ""])
        _nret.append(f"{_r[1]} ({_r[2]} {_r[3]}, {_ppr:.1f} PPR)")
    if _nret: print("returning starters on the boards:", ", ".join(_nret))
except Exception as _e: print("note: returning-starter board rows skipped:", _e)

def kick_ms(a, b):
    """Kickoff as epoch ms (nflverse gametime is US Eastern); None when the schedule has no time."""
    g = game_for(a, b)
    if not g or not g.get("gametime"): return None
    return int(datetime.datetime.fromisoformat(g["gameday"] + "T" + g["gametime"]).replace(tzinfo=ZoneInfo("America/New_York")).timestamp() * 1000)
def final_text(a, b):
    """'DEN 17 – SEA 14' once the schedule feed carries the final score (refreshed on every rebuild), else ''."""
    g = game_for(a, b)
    if not g or g.get("home_score", "") in ("", None) or g.get("away_score", "") in ("", None): return ""
    hs, as_ = int(float(g["home_score"])), int(float(g["away_score"])); h, aw = g["home_team"], g["away_team"]
    return f"{h} {hs} – {aw} {as_}" if hs >= as_ else f"{aw} {as_} – {h} {hs}"
# order the cards by kickoff (nflverse schedule: gameday + gametime), unknown kickoffs last
def _kick_key(blk):
    g = game_for(blk[0], blk[1])
    return (g["gameday"], g["gametime"]) if g else ("9999-99-99", "99:99")
blocks.sort(key=_kick_key)

# owner 11/23 ("How come I can't add passing TDs from the matchup boards"): FanDuel's Passing TDs legs are priced only in the builder
# (newmkt.py, 11/19), so the boards' "pass TD" box had no FanDuel line and no +. Priced here the builder's way - newmkt.Pricer with the
# team's projected points as the team total, then calib.shown - so the board and the builder carry the same number for the same rung
# (tests/boards_ptd.py holds them together). Kept OUT of LEGS on purpose: the boards' listed parlays, script plays and picks do not change.
PTD_LEGS = []
try:
    import newmkt as _NM
    if "Passing TDs" in _NM.P:
        _NMP = _NM.Pricer(IN, WEEK); _pts = {}
        for _s in SCRIPTS.values():
            if _s[0] and _s[1]: _pts[_s[0]] = (_s[1], _s[2]); _pts[_s[1]] = (_s[0], _s[3])
        _qb_team = {normname(_p[0]): (_p[0], _p[2]) for _a, _b, _pl in blocks for _p in _pl if _p[3] == "QB"}
        _out = {normname(_r[1]) for _r in avail_raw[1:] if len(_r) > 4 and str(_r[0]) == str(WEEK) and str(_r[4]).strip().upper() in ("OUT", "IR", "DOUBTFUL")}
        for _r in vals("links.json")[1:]:
            if len(_r) < 8 or _r[2] != "Passing TDs": continue
            _ln, _od = num(_r[3]), num(_r[7]); _qn = normname(_r[1])
            if _ln is None or _od is None or _qn not in _qb_team or _qn in _out: continue
            _bn, _tm = _qb_team[_qn]
            if _tm not in _pts: continue
            _opp, _ip = _pts[_tm]
            _nm2 = _r[1] if _r[1] in _NMP.team else next((n for n in _NMP.team if normname(n) == _qn), _r[1])
            _res = _NMP.prob(_nm2, "Passing TDs", _ln, _opp, _ip)
            if not _res: continue
            _raw, _mean = round(_res[0], 4), _res[1]   # the builder rounds the raw chance before calibrating
            _bk = (100 / (_od + 100)) if _od > 0 else (-_od / (-_od + 100))
            _p = round(CALIB.shown(_raw, round(_bk, 4), "Passing TDs", line=_ln, proj=round(_mean, 2)), 4)
            PTD_LEGS.append({"player": _bn, "_board": _bn, "market": "Passing TDs", "line": _ln, "odds": _od, "team": _tm, "opp": _opp, "status": "", "proj": round(_mean, 2),
                             "p": _p, "fair": "", "book": round(_bk, 4), "edge": _p - round(_bk, 4), "verdict": "", "warn": "", "game": "", "kick": "", "raw_p": _raw})
        print(f"boards: {len(PTD_LEGS)} passing-TD legs priced for the QB boxes")
except Exception as _e: print("note: boards passing-TD legs skipped:", _e)
for l in PTD_LEGS:
    k = (l["_board"], l["market"]); d = abs(l["odds"] + 112)
    if k not in MAIN or d < MAIN[k][1]: MAIN[k] = (l["line"], d, l["proj"], l)
MK_OF["pass TD"] = "Passing TDs"

# ---------------- rendering helpers ----------------
ICONS = {
 "sun": '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1" stroke-linecap="round"/>',
 "moon": '<path d="M20 15.5A8.5 8.5 0 0 1 8.5 4a7 7 0 1 0 11.5 11.5z"/>',
 "cloud": '<path d="M7 18h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 9.6 4.2 4.2 0 0 0 7 18z"/>',
 "rain": '<path d="M7 15h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 6.6 4.2 4.2 0 0 0 7 15z"/><path d="M8 18l-1 3M12 18l-1 3M16 18l-1 3" stroke-linecap="round"/>',
 "snow": '<path d="M7 14h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 5.6 4.2 4.2 0 0 0 7 14z"/><path d="M8 17v4M6.5 18.5l3 1M6.5 20l3-1M12 17v4M10.5 18.5l3 1M10.5 20l3-1M16 17v4M14.5 18.5l3 1M14.5 20l3-1" stroke-linecap="round"/>',
 "wind": '<path d="M3 8h11a2.5 2.5 0 1 0-2.5-2.5M3 12h15a2.5 2.5 0 1 1-2.5 2.5M3 16h9a2 2 0 1 1-2 2" stroke-linecap="round"/>',
 "dome": '<path d="M3 15a9 9 0 0 1 18 0"/><path d="M2 15h20M5 15v4M19 15v4M12 6v-2" stroke-linecap="round"/>'}
# owner 10/29: the player's OWN offense rank in the same stat (offranks.py: rank 1 = his team's position group produces the most per game,
# season + last 3) sits next to the defense rank in every stat box, labelled def / off.
try:
    import offranks as _ORK
    _OR = _ORK.load(IN, WEEK)
except Exception as _e: _OR = None; print("note: offense ranks unavailable on the boards:", _e)
def orank(tm, col, last3=False): return _ORK.rank(_OR, tm, col, "l3" if last3 else "season") if (_OR and tm and col) else None
def chip(label, val, opp, col, fd="", sub="", tm=None):
    """One stat cell: label, projected value (+ an optional sub-line, e.g. the carries behind a rush-yard projection), opponent defense rank pill
    and the player's own offense rank pill (season + L3 each), FanDuel main-line note."""
    if val in ("", None): return ""
    sub = f'<em class="sub">{E(sub)}</em>' if sub else ""
    r = drank(opp, col) if col else None
    o = orank(tm, col); o3 = orank(tm, col, True); r3 = drank(opp, col, True) if r is not None else None
    if r is None and o is None: return f'<span class="sc"><span class="sch"><small>{E(label)}</small></span><b>{E(str(val))}</b>{sub}{fd}</span>'
    # owner 10/29 "when I say matchup, show the literal matchup": his offense's rank in this stat vs the opponent's defense rank, one pill
    tip = ((f"{tm} offense #{o} of 32 in {col} produced" + ("" if o3 is None else f" (last 3 weeks #{o3})") + ", 1 = produces the most") if o else "") + \
          (" | " if (o and r) else "") + ((f"{opp} defense #{r} of 32 in {col} allowed" + ("" if r3 is None else f" (last 3 weeks #{r3})") + ", 1 = allows the most") if r else "")
    mu = (f'<span class="mu">' + (f'<i style="background:{rank_color(o)}">{E(tm)} #{o}</i>' if o else (f'<i style="background:var(--line);color:var(--ink)">{E(tm)}</i>' if tm else '')) + '<b>vs</b>' +
          (f'<i style="background:{rank_color(r)}">{E(opp)} #{r}</i>' if r else f'<i style="background:var(--line);color:var(--ink)">{E(opp)}</i>') + '</span>')
    # owner 11/30 2:52 PM ("we can make this look a lot better"): label and matchup share the tile's top line, the projection stands alone, FanDuel sits on the bottom line
    return (f'<span class="sc"{(' style="--c:' + rank_color(r) + '"') if r else ""} title="{E(tip)}"><span class="sch"><small>{E(label)}</small>{mu}</span><b>{E(str(val))}<i class="pjl">proj</i></b>{sub}{fd}</span>')

# advanced view (owner 10/29): every stat, each team's offense rank next to the other team's defense rank, season + last 3
MBS_ROWS = [("QB", "pass yds", "QB Pass Yds"), ("QB", "pass TD", "QB Pass TD"), ("QB", "rush yds", "QB Rush Yds"), ("QB", "rush TD", "QB Rush TD"),
            ("RB", "rush yds", "RB Rush Yds"), ("RB", "rush TD", "RB Rush TD"), ("RB", "rec yds", "RB Rec Yds"), ("RB", "receptions", "RB Receptions"), ("RB", "rec TD", "RB Rec TD"),
            ("WR", "rec yds", "WR Rec Yds"), ("WR", "receptions", "WR Receptions"), ("WR", "rec TD", "WR Rec TD"),
            ("TE", "rec yds", "TE Rec Yds"), ("TE", "receptions", "TE Receptions"), ("TE", "rec TD", "TE Rec TD")]
def _rkc(r, r3):
    if r is None: return "<td>—</td>"
    return f'<td><span class="rkc" style="background:{rank_color(r)}">{r}</span>{"" if r3 is None else f"<small>{r3}</small>"}</td>'
def mbs_block(a, b):
    if not _OR: return ""
    rows, last = [], None
    for pos, lab, col in MBS_ROWS:
        head = f'<tr class="pg"><th colspan="5">{pos}</th></tr>' if pos != last else ""; last = pos
        rows.append(head + f'<tr><th>{E(lab)}</th>{_rkc(orank(a, col), orank(a, col, True))}{_rkc(drank(b, col), drank(b, col, True))}'
                    f'{_rkc(orank(b, col), orank(b, col, True))}{_rkc(drank(a, col), drank(a, col, True))}</tr>')
    return (f'<details class="mbsg"><summary><span class="lt">Matchup by stat <small>each offense vs the other defense, every stat · rank 1 = produces / allows the most · small number = last 3 weeks</small></span></summary>'
            f'<div class="mbtbl"><table><thead><tr><th></th><th>{E(a)} off</th><th>{E(b)} def</th><th>{E(b)} off</th><th>{E(a)} def</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')
# projected carries (owner 10/26): 'AUTO - RB Projections' column BD "Proj Carries" = the carries the rush-yard projection is built on
# (season carries + injury carry transfer, x snap trend). Missing column (old input) -> no chip.
CARRIES = {}
try:
    _v = json.load(open(os.path.join(IN, "proj_rb.json")))["values"]; _h = _v[0]
    if "Proj Carries" in _h:
        _i = _h.index("Proj Carries")
        for _r in _v[1:]:
            if len(_r) > _i and _r[0] and num(_r[_i]): CARRIES[_r[0]] = num(_r[_i])
except Exception: pass
def ei(x, pre=""):
    """edge pill: rounded first (no "-0"), coloured by sign (audit 10/26: "-1" edges were green)"""
    v = int(round((x or 0) * 100)); return f'<i class="{"en" if v < 0 else "ep" if v > 0 else "ez"}">{pre}{"0" if v == 0 else f"{v:+d}"}</i>'
# owner 10/27 (accuracy item 1): FanDuel's implied team total scales yards and TDs ('AUTO - Market Team Points' O:Z, fitted 2019-23 /
# tested 2024-26 - scratchpad volume/results.md). The Leg Board applies the same multipliers in its Model proj column, so the chips here
# show the same numbers the legs are priced from.
TMULT = {}
try:
    _v = json.load(open(os.path.join(IN, "teammkt.json")))["values"]; _h = _v[0]
    _cols = {k: _h.index(k) for k in ("x Pass yds", "x Pass TD", "x Rush yds", "x Rush TD", "x Receptions", "x Rec yds", "x Rec TD") if k in _h}
    if len(_cols) == 7:
        for _r in _v[1:]:
            if _r and _r[0]: TMULT[_r[0]] = {k: (num(_r[i]) if i < len(_r) and num(_r[i]) else 1.0) for k, i in _cols.items()}
except Exception: pass
# 11/17: FanDuel's own main spread and total per team (same tab). The card's kickoff strip printed the schedule feed's line, which sat a
# point off FanDuel's on two Week 11 cards (HOU -12.5 above a Sweep says line and a "Market's read" that both said -11.5).
FDMAIN = {}
try:
    _is, _it = _h.index("FD spread (main)"), _h.index("FD total (main)")
    for _r in _v[1:]:
        if _r and _r[0] and len(_r) > max(_is, _it) and num(_r[_is]) is not None and num(_r[_it]): FDMAIN[_r[0]] = (num(_r[_is]), num(_r[_it]))
except Exception: pass
# 12/4: automatic storylines (storylines.py) - this season's schedule and results, and the week's FanDuel lines for "the week's lowest total"
import storylines as STORY
try: STORY_S = STORY.load(IN, 2026, WEEK)
except Exception as _e: STORY_S = {"past": [], "this": [], "week": WEEK}; print("note: storylines have no schedule:", _e)
STORY_SLATE = [(t, v[0], v[1]) for t, v in FDMAIN.items()]
# 2026-10-29 (owner 10/27 "do the others"): strength-of-schedule multipliers per player (build_sos.py -> out/sos_values.json ->
# 'AUTO - SOS Adjust'; the Leg Board applies them in Model proj as z_s), so the yards / receptions chips match the legs again.
SMULT = {}
try:
    _sv = json.load(open(os.path.join(OUT, "sos_values.json")))["values"]
    for _r in _sv:
        if _r and _r[0]: SMULT[_r[0]] = {"x Pass yds": num(_r[5]) or 1.0, "x Rush yds": num(_r[6]) or 1.0, "x Receptions": num(_r[7]) or 1.0, "x Rec yds": num(_r[8]) or 1.0}
except Exception: pass
def _mx(val, team, key, nd=1, name=None):
    v = num(val); m = (TMULT.get(team, {}).get(key) or 1.0) * (SMULT.get(name, {}).get(key, 1.0) if name else 1.0)
    if v is None or abs(m - 1) < 1e-9: return val
    return f"{v * m:.{nd}f}"
def statline(p):
    pos, opp, nm = p[3], p[4], p[0]; py, ry, rcy, rec, ptd, rtd, rctd = p[8:15]
    tm_ = p[2]; py, ry, rcy, rec = _mx(py, tm_, "x Pass yds", 1, nm), _mx(ry, tm_, "x Rush yds", 1, nm), _mx(rcy, tm_, "x Rec yds", 1, nm), _mx(rec, tm_, "x Receptions", 1, nm)
    ptd, rtd, rctd = _mx(ptd, tm_, "x Pass TD", 2), _mx(rtd, tm_, "x Rush TD", 2), _mx(rctd, tm_, "x Rec TD", 2)
    def c(label, val, col): return chip(label, val, opp, col, fd_note(nm, label, val), tm=tm_)
    if pos == "QB": return c("pass yds", py, "QB Pass Yds") + c("pass TD", ptd, "QB Pass TD") + c("rush yds", ry, "QB Rush Yds") + c("rush TD", rtd, "QB Rush TD")
    # owner 10/27: carries ride inside the rush-yards box (their own box cluttered the card)
    if pos == "RB": return chip("rush yds", ry, opp, "RB Rush Yds", fd_note(nm, "rush yds", ry), f"{CARRIES[nm]:.1f} carries" if nm in CARRIES else "", tm=tm_) + c("rec yds", rcy, "RB Rec Yds") + c("rec", rec, "RB Receptions") + c("rush TD", rtd, "RB Rush TD") + chip("rec TD", rctd, opp, "RB Rec TD", tm=tm_)
    if pos in ("WR", "TE"): return c("rec yds", rcy, pos + " Rec Yds") + c("rec", rec, pos + " Receptions") + c("TD", rctd, pos + " Rec TD")
    return ""
def leg_html(t, name=""):
    if not t or t.startswith("no FanDuel"): return '<span class="leg none"><em>Best leg</em>no FanDuel line yet</span>'
    parts = [s.strip() for s in t.lstrip("! ").split("|")]
    market, odds, edge = (parts + ["", "", ""])[:3]; ev = num(edge)
    cls = "pos" if ev is not None and ev >= 0 else "neg"
    # the flag on the best leg is the player's risk flags plus the this-season hit rate for that exact line
    w = ""
    m = re.match(r"(.*?)\s+(\d+(?:\.\d+)?)\+$", market)
    lk = {"player": name, "market": m.group(1) if m else market, "line": num(m.group(2)) if m else (1 if "TD" in market else None), "team": None, "opp": None}
    try: fl = FE.leg(lk) if name else []
    except Exception: fl = []
    bad = [f for f in fl if f["k"] == "bad"]
    if bad: w = f'<span class="warn" title="{E(" | ".join(f["txt"] for f in bad))}">!</span>'
    fdb = ""
    if name:
        match = [l for l in LEGS if l["player"] == name and l["market"] == lk["market"] and l["line"] == lk["line"]]
        if match: fdb = fd_button(match[:1], "best leg")
    return f'<span class="leg"><em>Best leg</em>{w}<span class="mk">{E(market)}</span><span class="od">{E(odds)}</span><span class="ed {cls}">{E(edge)}</span>{fdb}</span>'
def dsummary(opp, team):
    items = [("QB", "QB Pass Yds"), ("RB", "RB Rush Yds"), ("WR", "WR Rec Yds"), ("TE", "TE Rec Yds")]   # position overalls; the per-stat ranks live in each player's dropdown
    out = []
    for lab, col in items:
        r = drank(opp, col); r3 = drank(opp, col, True)
        if r is None: continue
        out.append(f'<span class="dm" style="--c:{rank_color(r)}" title="{E(opp)} ranks #{r} of 32 in {E(col)} allowed this season{"" if r3 is None else f", #{r3} last 3 weeks"}"><span class="dl">{lab}</span><b>#{r}</b>{"" if r3 is None else f"<u>L3 #{r3}</u>"}</span>')
    inj = OUT_LIST.get(team, [])
    injhtml = "" if not inj else '<li class="inj"><span>Out this week</span>' + "".join(f'<em>{E(n)} <small>{E(p)} · {E(w[:60])}</small></em>' for n, p, w in inj) + '</li>'
    return f'<li class="dsum">{badge(team)}<span>vs {E(opp)} D</span><span class="dgrid">{"".join(out)}</span></li>' + injhtml
from urllib.parse import quote as _q
_NEWS_SVG = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M2 3h9v10H3a1 1 0 0 1-1-1V3zm10 2h2v7a1 1 0 0 1-1 1h-1V5zM4 5v2h5V5H4zm0 3.5v1h5v-1H4zm0 2v1h5v-1H4z"/></svg>'
_ESPN_ID = None
def _espn_ids():
    """name -> ESPN player id from the nflverse roster (in/roster_2026.csv; downloaded once if a build step has not already fetched it).
    Latest week wins, so a traded player keeps one id either way (ids never change)."""
    global _ESPN_ID
    if _ESPN_ID is not None: return _ESPN_ID
    _ESPN_ID = {}
    rp = os.path.join(HERE, "in", "roster_2026.csv")
    try:
        if not os.path.exists(rp):
            import urllib.request
            urllib.request.urlretrieve("https://github.com/nflverse/nflverse-data/releases/download/rosters/roster_2026.csv", rp)
        import csv as _csv
        best = {}
        for r in _csv.DictReader(open(rp, newline="")):
            eid = (r.get("espn_id") or "").strip()
            if not eid or eid == "NA": continue
            try: wk = int(r.get("week") or 0)
            except ValueError: wk = 0
            for nm in {(r.get("full_name") or "").strip(), ((r.get("football_name") or "").strip() + " " + (r.get("last_name") or "").strip()).strip()}:
                if nm and (nm not in best or wk >= best[nm][0]): best[nm] = (wk, eid.split(".")[0])
        _ESPN_ID = {k: v[1] for k, v in best.items()}
        print(f"news links: ESPN ids for {len(_ESPN_ID)} roster names")
    except Exception as e:
        print("warn: news links fall back to Google News (roster not read):", e)
    return _ESPN_ID
_CARD_SVG = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M2.5 2h11A1.5 1.5 0 0 1 15 3.5v9a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 1 12.5v-9A1.5 1.5 0 0 1 2.5 2zm0 1.3a.2.2 0 0 0-.2.2v9c0 .1.1.2.2.2h11c.1 0 .2-.1.2-.2v-9a.2.2 0 0 0-.2-.2h-11zM5.5 5a1.6 1.6 0 1 1 0 3.2 1.6 1.6 0 0 1 0-3.2zM3 11c0-1.3 1.1-2.1 2.5-2.1S8 9.7 8 11H3zm6.5-5.5H13v1.2H9.5V5.5zm0 2.5H13v1.2H9.5V8z"/></svg>'
def _pslug(name):
    # same rule as plydata.slugify (dots dropped, Jr/Sr/II.. dropped) so the link lands on build_players.py's page
    s = re.sub(r"\.", "", str(name)).strip(); s = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", s, flags=re.I); s = re.sub(r"\s+", " ", s).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def news_icon(name):
    """Owner 10/31: the icon next to a player's name now opens his BetSweep player page (/player/<slug>/: lines at every book, hit
    rates, game log) in the same tab; the ESPN news link lives on that page. (10/22-10/30 it opened ESPN player news / Google News.)
    A span (not <a>) because the row is a <button>; template.html follows it and stops the tap from also opening the row.
    The function keeps its old name so nothing else changes."""
    u = f"/player/{_pslug(name)}/"
    return f'<span class="newsl" role="link" tabindex="0" data-href="{E(u)}" title="{E(name)}: player page" aria-label="Player page: {E(name)}">{_CARD_SVG}</span>'

_PL_ORDER = ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions", "Rush + Rec Yards", "Anytime TD")
_PL_SHORT = {"Passing Yards": "Pass yds", "Rushing Yards": "Rush yds", "Receiving Yards": "Rec yds", "Receptions": "Rec", "Rush + Rec Yards": "Rush+rec", "Anytime TD": "TD"}
_PL_BY = None
CHIP_USED = set()   # leg keys on a player-dropdown chip: embedded as that single rung only (no ladder, no flag triples) to keep the page light
def _chip_btn(l):
    k = leg_key(l); CHIP_USED.add(k)
    return f'<button type="button" class="addmini addbs" data-k="{E(k)}" title="Add {E(l["player"])} {E(l["market"].lower())}{(" " + format(l["line"], "g") + "+") if l.get("line") and l["market"] not in ("Anytime TD", "First TD") else ""} to your betslip" aria-label="Add {E(l["player"])} {E(l["market"].lower())} to your betslip">+</button>'
def player_legs_html(name):
    """Owner 10/25: bet a player straight from his boards dropdown. One rung per market - the best model edge among unflagged rungs the
    model gives 55-85% (parlay-leg range; else any 55-85% rung; else the rung closest to 70%; anytime TD has one rung) - each with a + that drops it into the shared slip (same key as the parlay builder, so it
    shows up there too), and a link that opens the builder filtered to him for every rung and market."""
    global _PL_BY
    if _PL_BY is None:
        _PL_BY = defaultdict(list)
        for l in LEGS:
            if l["market"] in _PL_SHORT and l["p"] is not None and l["book"] is not None and l["odds"] is not None and l["status"] not in ("OUT", "BYE"):
                _PL_BY[(l["player"], l["market"])].append(l)
    chips = []
    for mk in _PL_ORDER:
        rungs = _PL_BY.get((name, mk))
        if not rungs: continue
        mid = [x for x in rungs if 0.55 <= x["p"] <= 0.85 and not x.get("warn")] or [x for x in rungs if 0.55 <= x["p"] <= 0.85]
        l = max(mid, key=lambda x: (x["p"] - x["book"], x["p"])) if mid else min(rungs, key=lambda x: abs(x["p"] - 0.70))
        ln = "" if mk == "Anytime TD" else f' {int(l["line"]) if l["line"] == int(l["line"]) else l["line"]}+'
        e = l["p"] - l["book"]; w = '<i class="pw" title="' + E(str(l.get("warn"))[:90]) + '">!</i>' if l.get("warn") else ""
        chips.append(f'<span class="pleg">{w}<b>{_PL_SHORT[mk]}{ln}</b><small>{odds_str(l["odds"])}</small><span class="pp {"up" if e >= 0 else "down"}">{l["p"]*100:.0f}%</span>{_chip_btn(l)}</span>')
    url = "https://betsweep.co/build/?p=" + _q(str(name))
    link = f'<a class="pall" href="{E(url)}" title="Open the parlay builder filtered to {E(name)}: every market and rung">All his legs &rarr;</a>'
    # owner 10/27: the "Add to slip" chip row is gone (the best leg + the builder link cover it); the link stays
    return f'<div class="plegs">{link}</div>'

def team_col(players, team, maxppr):
    opp = [x for x in players if x[2] == team][0][4]
    rows = [dsummary(opp, team)]
    POSORD = {"QB": 0, "RB": 1, "WR": 2, "TE": 3}; seen_pos = {}
    for p in sorted([x for x in players if x[2] == team], key=lambda x: (POSORD.get(x[3], 9), -(num(x[5]) or 0))):
        ppr = num(p[5]) or 0; role = p[7]
        keep = {"QB": 1, "RB": 1, "WR": 2, "TE": 1}.get(p[3], 0); seen_pos[p[3]] = seen_pos.get(p[3], 0) + 1
        xtra = "" if seen_pos[p[3]] <= keep else " xtra"
        chipr = ""  # role signal now lives in the flag strip
        q = f'<span class="role note" title="{E(QUEST[p[0]])}">Questionable</span>' if p[0] in QUEST else ""
        gdst = GAMEDAY.get(p[0].lower())
        if gdst:
            st = gdst["status"]
            if st.startswith("CONFIRMED"): q += f'<span class="role down gd" title="{E(gdst["note"])} ({E(gdst["time"])})">OUT - inactive</span>'
            elif st.startswith("PROPS") or st.startswith("UNCONF"): q += f'<span class="role note gd" title="{E(gdst["note"])} ({E(gdst["time"])})">props pulled - verify</span>'
            elif st.startswith("ACTIVE") or st.startswith("FALSE"): q += f'<span class="role up gd" title="{E(gdst["note"])} ({E(gdst["time"])})">Active (game day)</span>'
        if gdst and gdst["status"].startswith("CONFIRMED"): xtra += " scratched"
        q += snaps_chip(p[0])   # 'Snaps ~65% (73 · 66 · 50)': projected share, last three played games newest first (skipped when he has no 2026 snaps)
        rows.append(f'''<li class="pl pos-{p[3]}{xtra}">
  <button type="button" class="prow" aria-expanded="false"><span class="pos">{p[3]}</span><span class="who"><span class="nm">{E(p[0])}{news_icon(p[0])}</span>{q}</span>
   <span class="ppr"><span class="v"><small>Proj</small>{p[5]}<small>fantasy pts</small></span><i style="--w:{(ppr/maxppr*100) if maxppr else 0:.1f}%"></i><span class="rk">#{p[6]} {p[3]}</span></span><i class="car" aria-hidden="true">▾</i></button>
  <div class="pdetail" hidden><div class="sl">{statline(p)}</div>{flags_html(p[0], p[2], p[3], p[4])}{leg_html(p[15], p[0])}{player_legs_html(p[0])}</div></li>''')
    return "\n".join(rows)

# ---- alt-line ladders ----
LADDER_MARKETS = ("Receiving Yards", "Rushing Yards", "Passing Yards", "Receptions", "Longest Reception")
def ladders_for(team, players, n=2):
    by = defaultdict(list)
    for l in LEGS:
        if l["team"] == team and l["market"] in LADDER_MARKETS and l["p"] is not None and l["line"] is not None: by[(l["player"], l["market"])].append(l)
    cands = [(k, sorted(v, key=lambda x: x["line"])) for k, v in by.items() if len(v) >= 3]
    ppr = {p[0]: num(p[5]) or 0 for p in players}
    cands.sort(key=lambda kv: (-len(kv[1]), -ppr.get(kv[0][0], 0)))
    out = []
    for (pl, mk), rungs in cands[:n]:
        cells = []
        for l in rungs:
            cls = "up" if (l["edge"] or 0) >= 0 else "down"; w = "!" if l["warn"] else ""
            cells.append(f'<span class="rung {cls}" title="{E(flag_tip(l))}"><b>{int(l["line"]) if l["line"]==int(l["line"]) else l["line"]}+</b><span>{l["p"]*100:.0f}%</span><small>{odds_str(l["odds"])}</small>{ei(l["edge"], w)}</span>')
        out.append(f'<div class="ladder"><span class="lt">{E(pl)} <small>{E(mk.lower())}</small></span>{"".join(cells)}</div>')
    return "".join(out)

# ---- script plays (probit transform) ----
SC_IDX = {"LEAD": 0, "CLOSE_LOW": 1, "SHOOTOUT": 2, "TRAIL": 3}
STAT_OF = {"Passing Yards": "passing_yards", "Rushing Yards": "rushing_yards", "Receiving Yards": "receiving_yards", "Receptions": "receptions"}
def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def nppf(p):  # Acklam
    a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00]
    b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01]
    c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00]
    d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00]
    pl, ph = 0.02425, 1 - 0.02425
    if p < pl: q = math.sqrt(-2*math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > ph: q = math.sqrt(-2*math.log(1-p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5; r = q*q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
def roles_for(players):
    roles = {}
    for pos in ("QB", "RB", "WR", "TE"):
        for team in {p[2] for p in players}:
            ps = sorted([p for p in players if p[3] == pos and p[2] == team], key=lambda x: -(num(x[5]) or 0))
            for k, p in enumerate(ps, 1): roles[p[0]] = f"{pos}{k}"
    return roles
SC_LABEL = lambda a, b: [f"{a} by 10+", "close, low", "shootout", f"{b} by 10+"]
def sc_order(a, b):
    """owner 11/27 10:19 PM ("we need to swap the side that the Script Strip is reading. Titans on the left should read like their 4% chance
    to win by 10 first. Close game under next. Shootout and then jags by 10+"): the four endings are shown the way the header reads -
    the team on the left of the header first, the team on the right last. Returns the script indexes in display order; the scripts
    tab's own order (a, close-low, shootout, b) is untouched everywhere else. Same rule as the header: the schedule's home team is on
    the right; a neutral site or a game the schedule does not have keeps a-b."""
    g = game_for(a, b); ah = bool(g) and str(g.get("location") or "").strip().lower() != "neutral"
    return [3, 1, 2, 0] if (ah and g["home_team"] == a) else [0, 1, 2, 3]
def script_plays(a, b, players, s, k=None):
    """Top legs if script k happens (default: the most-likely script). s = SCRIPTS tuple for team a."""
    probs = s[5:9]; kk = max(range(4), key=lambda i: probs[i] or 0)
    if k is None: k = kk
    most = s[9] if k == kk else SC_LABEL(a, b)[k]
    sc_a = ["LEAD", "CLOSE_LOW", "SHOOTOUT", "TRAIL"][k]; sc_b = {"LEAD": "TRAIL", "TRAIL": "LEAD"}.get(sc_a, sc_a)
    roles = roles_for(players); out = []
    for l in LEGS:
        if l["team"] not in (a, b) or l["p"] is None or l["book"] is None or l["status"] in ("OUT", "BYE"): continue
        sc = sc_a if l["team"] == a else sc_b; role = roles.get(l["player"], ""); p = l["p"]
        if l["market"] == "Anytime TD":
            key = f"{role}|td"
            if key not in MULT or "/" in l["player"]: continue
            m = MULT[key][SC_IDX[sc]] or 1
            ps = min(0.99, max(0.01, 1 - (1 - p) ** m))
            out.append((ps - l["book"], ps, l, sc)); continue
        st = STAT_OF.get(l["market"]); key = f"{role}|{st}"
        if key not in PROBIT: continue
        ab = PROBIT[key][SC_IDX[sc]*2: SC_IDX[sc]*2+2]
        ps = min(0.99, max(0.01, ncdf(ab[0] + ab[1] * nppf(min(0.99, max(0.01, p))))))
        out.append((ps - l["book"], ps, l, sc))
    out.sort(key=lambda x: -x[0])
    seen = set(); picks = []
    for e, ps, l, sc in out:
        if (l["player"], l["market"]) in seen or ps < (0.40 if l["market"] == "Anytime TD" else 0.55): continue
        if l["warn"]: continue   # owner 10/21 (Kalif Raymond / Xavier Hutchinson): a leg with a risk flag - cold last 3, targets or snaps falling, boom/bust, fill-in - never rides in a listed parlay, this strip included
        seen.add((l["player"], l["market"])); picks.append((e, ps, l, sc))
        if len(picks) == 4: break
    if not picks: return "", most
    items = "".join(f'<span class="sp{" w" if l["warn"] else ""}" title="{E(flag_tip(l))}">{E(l["player"])} {"anytime TD" if l["market"]=="Anytime TD" else E(l["market"].lower()) + " " + str(int(l["line"])) + "+"} <small>{odds_str(l["odds"])}</small><b>{ps*100:.0f}%</b>{ei(e)}{plus_btn(l)}</span>' for e, ps, l, sc in picks)
    return f'<div class="splays" data-sc="{k}"><span class="lt">If {E(most)} <small>({probs[k]:.0f}%)</small></span>{items}{fd_button([l for _, _, l, _ in picks], "script")}</div>', most

import time as _time
def wx_block(a, b, kick_hour):
    w = WX.get(frozenset([a, b]))
    if not w: return ""
    roof, temp, wind, gust, ptype, pch, risk = w["roof"], w["temp"], w["wind"], w["gust"], w["ptype"], w["pch"], w["risk"] or "LOW"
    # owner 11/23 7:21 PM ("It's raining in DC why does it say clear night", then "It's literally pissing down rain"): the label said
    # "Clear night" at an 8% chance and "Rain likely" at 4% (whenever the forecast typed the precipitation as rain). A kickoff-hour forecast
    # cannot promise a clear sky, so the label now follows the chance alone and never says Clear, and a card built after kickoff says
    # it is the pre-game forecast, not tonight's weather.
    pc = pch or 0
    if roof == "dome": ic, lab = "dome", "Dome"
    elif roof in ("retractable", "closed") and (pc >= 30 or (wind or 0) >= 15 or (gust or 0) >= 30): ic, lab = "dome", ("Roof likely closed" if roof == "retractable" else "Roof closed")   # owner 11/28 10:45 PM: a roof that can close, with weather outside - the game is played indoors
    elif ptype.startswith("snow") and pc >= 30: ic, lab = "snow", ("Snow likely" if pc >= 60 else "Snow possible")
    elif pc >= 60: ic, lab = "rain", "Rain likely"
    elif pc >= 30: ic, lab = "rain", "Rain possible"
    elif (wind or 0) >= 15 or (gust or 0) >= 30: ic, lab = "wind", "Windy"
    elif pc >= 5 or ptype.startswith(("rain", "snow")): ic, lab = "cloud", f"{pc:.0f}% chance of {'snow' if ptype.startswith('snow') else 'rain'}"
    else: ic, lab = "cloud", "Dry forecast"
    _ko = kick_ms(a, b); field = (w.get("field") or "").lower()
    # 11/24: the last look near kickoff beats any quoted chance - rain falling at the stadium is said as that
    if roof != "dome" and field == "rain now": ic, lab = "rain", "Raining at the stadium now"
    elif roof != "dome" and field == "rain within 2 hours": ic, lab = "rain", "Rain moving in"
    elif roof != "dome" and _ko and _time.time() * 1000 >= _ko: lab = "Pre-game forecast: " + lab[0].lower() + lab[1:]
    _rg = re.match(r"forecasts (\d+)-(\d+)%", w.get("rng") or ""); spread = ""
    if roof != "dome" and _rg and int(_rg.group(2)) - int(_rg.group(1)) >= 25: spread = f"forecasts disagree: {_rg.group(1)}% to {_rg.group(2)}%"
    src = (w.get("src") or "").strip() or "kickoff-hour forecast, Open-Meteo"
    svg = f'<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">{ICONS[ic]}</svg>'
    if roof == "dome": head, txt = "Dome", "indoors · no weather"
    elif temp is None: head, txt = lab, "forecast pending"
    else:
        head = f"{lab} · {temp:.0f}°F"
        txt = f"wind {wind:.0f} mph" + (f" (gusts {gust:.0f})" if (gust or 0) >= 20 else "") + f" · {pch:.0f}% precip" + (" · roof can close" if roof == "retractable" else "")
    if roof in ("retractable", "closed") and ic == "dome": risk = "LOW"; head = lab; txt = (("rain" if not ptype.startswith("snow") else "snow") + f" outside ({pch:.0f}%)" if pch >= 30 else "windy outside") + " · " + txt   # one line on a phone; the weather outside rides in the tooltip
    return (f'<span class="wx r-{risk.lower()}" title="{E(txt)} · {E(src)}{E(" · " + spread if spread else "")} · updated {E(w["updated"])}">{svg}{head}{f" <u>{risk}</u>" if risk in ("HIGH", "MED") else ""}'
            f'{"" if roof == "dome" or temp is None or ic == "dome" else f"<small>wind {wind:.0f}" + (f" (g {gust:.0f})" if (gust or 0) >= 20 else "") + (f", {_rg.group(1)}-{_rg.group(2)}% precip" if spread else f", {pch:.0f}% precip") + "</small>"}</span>')   # a range when the forecasts disagree (the words are in the title; the line stays two lines on a phone)

# ---- SGP pricing: Gaussian copula, Monte Carlo (deterministic seed) ----
import random
CODE_OF = {"Passing Yards": "PASS", "Rushing Yards": "RUSH", "Receiving Yards": "RECYDS", "Receptions": "REC", "Longest Reception": "LONG", "Anytime TD": "TD"}
def leg_code(l, players):
    pos = next((p[3] for p in players if p[0] == l["player"]), None)
    if not pos: return None
    return f"{pos}_{CODE_OF.get(l['market'], '')}"
GLCORR = json.load(open(os.path.join(HERE, "glcorr.json")))["rho"]   # stat-vs-margin/total copula correlations (nflverse 2023-25)
def gl_prop_corr(gl, c):
    """Correlation between a game-line leg and a player leg with code pos_STAT in the same game: margin legs by whether the line is on the player's team, total legs by over/under."""
    r = GLCORR.get(c)
    if not r: return 0.0
    if gl["gl"]["k"] == "M": return r["margin"] if gl["gl"]["side"] == gl.get("_pteam") else -r["margin"]
    return r["total"] if gl["gl"]["side"] == "OVER" else -r["total"]
def corr_between(l1, c1, l2, c2):
    if l1.get("gl") and l2.get("gl"):
        if l1["gl"]["k"] != l2["gl"]["k"]: return 0.0
        return 0.999 if l1["gl"]["side"] == l2["gl"]["side"] else -0.999
    if l1.get("gl") or l2.get("gl"):
        gl, pl, c = (l1, l2, c2) if l1.get("gl") else (l2, l1, c1)
        if not c: return 0.0
        gl = dict(gl); gl["_pteam"] = pl["team"]; return gl_prop_corr(gl, c)
    if l1["player"] == l2["player"]: rel = "SP"
    elif l1["team"] == l2["team"]: rel = "TM"
    else: rel = "OPP"
    a, b = sorted([c1, c2]); return CORR.get(f"{rel}|{a}|{b}", 0.0)
def chol(C):
    n = len(C); L = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            ssum = sum(L[i][k]*L[j][k] for k in range(j))
            if i == j: L[i][j] = math.sqrt(max(C[i][i]-ssum, 1e-9))
            else: L[i][j] = (C[i][j]-ssum)/L[j][j]
    return L
def joint_prob(ps, C, n=30000):
    k = len(ps); z = [nppf(min(0.995, max(0.005, p))) for p in ps]
    L = chol(C); rng = random.Random(7); hits = 0
    for _ in range(n):
        g = [rng.gauss(0, 1) for _ in range(k)]
        ok = True
        for i in range(k):
            x = sum(L[i][j]*g[j] for j in range(i+1))
            if x > z[i]: ok = False; break      # leg hits when latent < Phi^-1(p)
        hits += ok
    return hits / n
def fair_odds(p):
    if p <= 0 or p >= 1: return ""
    return f"+{(1/p-1)*100:.0f}" if p < 0.5 else f"-{p/(1-p)*100:.0f}"
def slip_for(a, b, players, s, k=None):
    """Pick up to 3 legs from the script-play candidates (distinct players), price base + if-script with correlations."""
    probs = s[5:9]; kk = max(range(4), key=lambda i: probs[i] or 0)
    if k is None: k = kk
    most = s[9] if k == kk else SC_LABEL(a, b)[k]
    sc_a = ["LEAD", "CLOSE_LOW", "SHOOTOUT", "TRAIL"][k]; sc_b = {"LEAD": "TRAIL", "TRAIL": "LEAD"}.get(sc_a, sc_a)
    roles = roles_for(players); cands = []
    for l in LEGS:
        if l["team"] not in (a, b) or l["p"] is None or l["book"] is None or l["status"] in ("OUT", "BYE") or l["warn"]: continue
        if GAMEDAY.get(l["player"].lower(), {}).get("status", "").startswith("CONFIRMED"): continue
        sc = sc_a if l["team"] == a else sc_b; role = roles.get(l["player"], ""); p = l["p"]
        if l["market"] == "Anytime TD":
            key = f"{role}|td"
            if key not in MULT or "/" in l["player"]: continue
            ps = min(0.99, max(0.01, 1 - (1 - p) ** (MULT[key][SC_IDX[sc]] or 1)))
        else:
            key = f"{role}|{STAT_OF.get(l['market'], '')}"
            if key not in PROBIT: continue
            ab = PROBIT[key][SC_IDX[sc]*2: SC_IDX[sc]*2+2]
            ps = min(0.99, max(0.01, ncdf(ab[0] + ab[1] * nppf(min(0.99, max(0.01, p))))))
        if p < 0.55 and l["market"] != "Anytime TD": continue
        if l["market"] == "Anytime TD" and p < 0.40: continue
        cands.append((ps - l["book"], ps, l))
    cands.sort(key=lambda x: -x[0]); picks = []; used = set()
    for e, ps, l in cands:
        if l["player"] in used or e < -0.02: continue
        used.add(l["player"]); picks.append((e, ps, l))
        if len(picks) == 3: break
    if len(picks) < 2: return ""
    codes = [leg_code(l, players) or "" for _, _, l in picks]
    n = len(picks); C = [[1.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n): C[i][j] = C[j][i] = corr_between(picks[i][2], codes[i], picks[j][2], codes[j])
    p_base = joint_prob([l["p"] for _, _, l in picks], C); p_script = joint_prob([ps for _, ps, _ in picks], C)
    ind_book = 1.0
    for _, _, l in picks: ind_book *= l["book"]
    legs_html = "".join(f'<span class="sp">{E(l["player"])} {"anytime TD" if l["market"]=="Anytime TD" else E(l["market"].lower()) + " " + str(int(l["line"])) + "+"} <small>{odds_str(l["odds"])}</small><b>{l["p"]*100:.0f}%</b>{plus_btn(l)}</span>' for _, _, l in picks)
    return (f'<div class="slip" data-sc="{k}"><span class="lt">BetSweep slip <small>{n} legs, same-game links priced</small></span>{legs_html}'
            f'<span class="sfair">fair <b>{fair_odds(p_base)}</b> <small>({p_base*100:.0f}%)</small> · if {E(most)} <b>{fair_odds(p_script)}</b> <small>({p_script*100:.0f}%)</small> · book legs multiply to {fair_odds(ind_book)}</span>'
            f'<span class="stake">Take it at <b>{fair_odds(p_base * 0.95)}</b> or better</span>{fd_button([l for _, _, l in picks], "slip")}</div>')


# ---- Best Parlay: the slip most likely to cash at a FanDuel price between -110 and +500, built from the script strips ----
def dec_odds(o): return 1 + o/100 if o > 0 else 1 + 100/(-o)
def am_from_dec(d): return f"+{(d-1)*100:.0f}" if d >= 2 else f"-{100/(d-1):.0f}"
BP_LO, BP_HI = 100/110 + 1, 6.0      # -110 .. +500 as decimal odds
import gamelines as GLM
GL_FD = GLM.load_fd(IN); GL_SCHED = GLM.load_sched(IN, WEEK)
GL_LEGS = []   # every game-line leg the boards show (for the betslip dataset)
GL_MT = {}   # gid -> (model margin a-b, model total) for glbooks.py's nearest-number pricing
def gl_legs(a, b, s):
    """Moneyline / spread / total legs for this game, priced per game script (gamelines.py), as leg dicts the best parlay can use."""
    out = []; GL_MT[f"{a}-{b}"] = ((s[2] or 0) - (s[3] or 0), (s[2] or 0) + (s[3] or 0))
    for x in GLM.game_legs(a, b, s[2] or 0, s[3] or 0, list(s[5:9]), GL_SCHED, GL_FD):
        if x.get("alt"): continue   # alternate spreads/totals live on the parlay builder; the best parlay sticks to FanDuel's main lines
        l = {"player": x["disp"], "market": x["m"], "line": x["ln"], "odds": x["o"], "book": x["bk"], "p": x["p"], "team": x["tm"], "opp": x["opp"], "status": "",
             "warn": x["risk"], "hit": None, "gl": {"k": x["k"], "side": x["side"]}, "ps": x["ps"], "src": x["src"], "g": f"{a}-{b}",
             "fdid": (x["fd"][1], x["fd"][2]) if x["fd"] and x["fd"][1] and x["fd"][2] else None,
             "flags": ([{"k": "bad", "tag": "Model vs market", "txt": x["risk"]}] if x["risk"] else []) + [{"k": "info", "tag": "Game line", "txt": x["why"]}]}
        out.append(l); GL_LEGS.append(l)
    return out
BP_ROWS = {}   # gid -> best_parlay's scored legs (each with its chance under all four endings) - reused for "legs that hit either way"
try:
    import edgemap as _EMAPB
    _EMB = _EMAPB.load(IN, WEEK)
except Exception as _e: print("note: edge map unavailable on the boards:", _e); _EMB = None
try:
    import ratiocal as _RCAL   # 12/4: the builder's passing / rushing yards chance, for the losing-zone check below
    _RCB = _RCAL.load(IN)
except Exception as _e: print("note: graded-ratio chances unavailable on the boards:", _e); _RCB = None
BP_ZONE_OUT = []   # legs the game-card parlay passed over because the builder (and the page's note) calls them a losing zone
BP_SIDE_TAG = set()   # legs tagged Some risk for the side of the likeliest ending they are on (the builder's Losing side / Blowout script)
BP_WX_M = ("Passing Yards", "Passing TDs", "Receiving Yards", "Receptions", "Longest Reception")   # 12/4: overs these markets leave out under a HIGH forecast
BP_WX_OUT = set()
try:
    import simdef as _SDF
    _SDD = _SDF.load(IN, WEEK)
except Exception as _e: print("note: similar defenses unavailable on the boards:", _e); _SDF = None; _SDD = {}
def _team_total(tm):
    """Market implied points for team tm this week (schedule feed spread / total), None when the feed has no line."""
    for k, gi in (GL_SCHED or {}).items():
        if tm not in k: continue
        sp, tot = num(gi.get("spread_line")), num(gi.get("total_line"))
        if tot is None or sp is None: return None
        return tot / 2 + (sp / 2 if gi.get("home_team") == tm else -sp / 2)
    return None
BP_RISK_OUT = []   # legs the game-card parlay passed over on the risk check (printed at the end of the build)
BP_EDGE_STEPS = (0.08, 0.04, 0.0, -0.03)   # owner 11/17: "I want there to be a best parlay but do your best" - see the retry inside best_parlay
def best_parlay(a, b, players, s, wts=None, lean=None, edge_min=0.08, allow_gl=False):
    """Legs come from the four script strips (top plays under each ending); each leg's chance is averaged over the model's
    script odds so the slip does not depend on one ending. Pick the combination (2-4 legs, distinct players, 2+ scripts
    represented) with the highest joint hit chance whose FanDuel price lands between -110 and +500 and is not worse than the
    model's fair price; if nothing in range is +EV, take the best-EV build in range and say so. Returns (html, record).
    lean (sweep_lean): the slip may not fight the game's Sweep says line - no game line on the other side, no leg that is 10+ points
    likelier in the ending the line fades than in the one it calls - and it carries the line's own game leg (the under, the side)
    when a slip with it is within 5 cents of fair. The chances shown are never tilted by the lean; only which legs may be used is."""
    probs = [(x or 0) / 100 for x in (wts or s[5:9])]; tot = sum(probs) or 1; w = [x / tot for x in probs]
    roles = roles_for(players); rows = {}
    for l in LEGS:
        if l["team"] not in (a, b) or l["p"] is None or l["book"] is None or l["odds"] is None or l["status"] in ("OUT", "BYE", "QUESTIONABLE"): continue   # a questionable player is not a "cash often" leg
        # trend gate: a line the player has cleared in only a minority of recent games is not a "cash often" leg; other
        # warnings (projection far from season average / market) stay in but are shown with a flag
        h = l.get("hit"); trend_bad = bool(h and h[1] >= 3 and h[0] / h[1] <= 0.4)
        if h and h[1] >= 5 and l.get("br") is not None and h[0] / h[1] < l["br"] - 0.15: continue   # owner 11/15 (show the work): no best-bet label when he has done it far less often than legs at this price do
        if trend_bad and h[0] / h[1] < 0.3: continue   # never use a line he has cleared under 30% of the time this season
        if GAMEDAY.get(l["player"].lower(), {}).get("status", "").startswith("CONFIRMED"): continue
        if "/" in l["player"]: continue
        # owner 10/27: best-parlay player legs come from the Model's Best tier only (Weeks 6-7: 65%+ legs at or above the price hit 64.9%;
        # even-money lines the model is 8+ pts above hit 55%) - TDs keep their own rule below
        _rp = l.get("raw_p"); _o = l.get("odds")
        _zz = _EMB.zone(l["market"], l.get("odds"), l.get("raw_p")) if _EMB else None
        if _zz and _zz["z"] == "r": continue   # 11/6 edge map: no listed-parlay leg from a losing zone
        # owner 12/4 (TEN-WAS card, Daniels passing yards 175+ with "consider a swap" on it): "How about instead of saying this we just find a
        # better leg". The page's note reads the builder's zone, and for passing / rushing yards the builder's chance comes from the graded
        # ratios (ratiocal.py) - so the card checks that chance too and moves on to the next leg instead of showing one the page warns about.
        if _EMB and _RCB and l["market"] in _RCAL.MARKETS:
            _zb = _EMB.zone(l["market"], l.get("odds"), _RCB.p(l["market"], l.get("line"), l.get("proj")))
            if _zb and _zb["z"] == "r": BP_ZONE_OUT.append((l["player"], l["market"], l.get("line"), l.get("odds"))); continue
        if any(f.get("k") == "bad" and "(hurts)" in str(f.get("tag", "")) or "(hurts)" in str(f.get("tag", "")) for f in l.get("flags", [])): continue   # owner 11/21, the matchup rule: no leg whose WR/CB or similar-defense split hurts
        if l["market"] == "Longest Reception": continue   # owner 11/1: the model's weakest market stays out of listed parlays
        # owner 12/4 10:09 AM, "Yes use different legs" - asked whether a game whose kickoff forecast is HIGH (TEN-WAS: rain, gusts to 42)
        # should swap its passing and receiving legs the way the card now swaps losing zones: under an open sky with a HIGH forecast, no
        # passing / receiving over rides the card's parlay and the card moves on to the next leg. MODERATE, roofed and dome games: unchanged.
        _wxg = WX.get(frozenset([a, b])) or {}
        if l["market"] in BP_WX_M and _wxg.get("risk") == "HIGH" and str(_wxg.get("roof") or "").lower() not in ("dome", "closed", "retractable"):
            BP_WX_OUT.add((f"{a}-{b}", l["player"], l["market"], l.get("line"))); continue
        if l["market"] == "Rushing Yards": continue   # 11/4 audit: rushing yards -19% at every depth, both sides (Weeks 6-8) - out of listed parlays
        # owner 11/6 (Ravens TNF, implied 15 pts): receiving-yards overs on teams the market expects under 19 points went -21% / -11% / +3% in
        # Weeks 6-8 and -79% on TNF (research/team_total_overs.py). Provisional - out of listed parlays; re-check Tuesdays.
        if l["market"] == "Receiving Yards" and _team_total(l["team"]) is not None and _team_total(l["team"]) < 19: continue
        # owner 11/15 (move the best bet off floor legs). Weeks 6-9, receiving yards / receptions / passing yards: legs the model liked at
        # -200 or shorter hit 62.7% against 72.1% priced (-12.6% a leg, 161 legs); legs it had 8+ points over the price from -199 to +250
        # returned +5% to +14% a leg (mid 100 legs, even 124, plus 136; positive in three of four weeks, not yet proven). So: nothing at
        # -200 or shorter, and a player leg needs the model 8+ over the price (or 65%+ and at/above the price between -199 and -130).
        _pc0 = ((l["line"] - l["proj"]) if str(l["market"]).startswith("Under") else (l["proj"] - l["line"])) / l["line"] if (l.get("proj") is not None and l.get("line")) else None
        # owner 11/28 11:44 PM (option C): a leg from -200 to -250 rides when the model's projection clears the line by 25%+
        if _o is None or _o <= -251 or (_o <= -200 and not (_pc0 is not None and _pc0 >= 0.25 and l["market"] != "Anytime TD")): continue
        # owner 11/28 11:05 PM: a second way in - the model's own projection clears the line by 20%+ (at -199 to +150). The price route above
        # rarely opens: the shown chance is half FanDuel's, so it seldom sits 8 points over FanDuel's own price.
        _pcush = (l["proj"] - l["line"]) / l["line"] if (l.get("proj") is not None and l.get("line")) else None
        _byproj = bool(_pcush is not None and ((_pcush >= 0.20 and -199 <= _o <= 150) or (_pcush >= 0.25 and -250 <= _o <= -200)) and l["market"] in ("Receiving Yards", "Receptions", "Passing Yards", "Rush + Rec Yards", "Passing TDs"))
        if l["market"] != "Anytime TD" and not _byproj and not (_rp is not None and l["book"] is not None and ((_o <= 250 and _rp - l["book"] >= edge_min) or (-199 <= _o <= -130 and l["p"] >= 0.65 and _rp >= l["book"]))): continue
        if l["market"] == "Anytime TD" and not (_rp is not None and _rp >= l["book"] and _o <= 200): continue
        # owner 11/28 11:05 PM ("I want our model projections to be better and utilized more"; steps 1-3 approved): a yardage / catches leg
        # rides on the card only when the model's own projection clears the line by a real margin - 10% of the line and at least 5 yards
        # (half a catch) - not on the price comparison alone
        if l["market"] != "Anytime TD" and l.get("proj") is not None and l.get("line"):
            _cush = (l["line"] - l["proj"]) if str(l["market"]).startswith("Under") else (l["proj"] - l["line"]); _need = max(0.10 * l["line"], 0.5 if l["market"].replace("Under ", "") in ("Receptions", "Passing TDs") else 5.0)
            if _cush < _need: continue
        role = roles.get(l["player"], ""); p = l["p"]; ps = []
        for k in range(4):
            sc_a = ["LEAD", "CLOSE_LOW", "SHOOTOUT", "TRAIL"][k]; sc = sc_a if l["team"] == a else {"LEAD": "TRAIL", "TRAIL": "LEAD"}.get(sc_a, sc_a)
            if l["market"] == "Anytime TD":
                key = f"{role}|td"
                if key not in MULT: ps = None; break
                ps.append(min(0.99, max(0.01, 1 - (1 - p) ** (MULT[key][SC_IDX[sc]] or 1))))
            else:
                key = f"{role}|{STAT_OF.get(l['market'], '')}"
                if key not in PROBIT:
                    # 11/17: no script table for this role and stat (passing TDs, rush + rec, completions ...). On the usual bar the leg
                    # is left out, as before. On a stepped-down bar it rides with the same chance in every ending rather than not at all.
                    if edge_min < BP_EDGE_STEPS[0]: ps.append(min(0.99, max(0.01, p))); continue
                    ps = None; break
                ab = PROBIT[key][SC_IDX[sc]*2: SC_IDX[sc]*2+2]
                ps.append(min(0.99, max(0.01, ncdf(ab[0] + ab[1] * nppf(min(0.99, max(0.01, p)))))))
        if ps is None: continue
        floor = 0.40 if l["market"] == "Anytime TD" else 0.55
        # risk flags count against a leg here: the model's % is season-weighted, the flags are recency-weighted, and a "cash often" slip
        # should not lean on a player whose usage, form, snaps or matchup have turned (3+ risk flags = out; otherwise -6% per flag for ranking)
        nbad = sum(1 for f in l.get("flags", []) if f["k"] == "bad" and not f["tag"].startswith("O/U"))
        if nbad >= 3: continue
        # owner 10/22 (Hutchinson in the HOU best parlay after his target-competition flag): a ROLE-risk flag keeps the leg out entirely -
        # same list as home.py ROLE_RISK; trail script only on rushing / TD legs. Context flags (matchup, total, hit rate) still just cost 6%.
        if any(f["k"] == "bad" and (f["tag"].startswith(ROLE_RISK) or (f["tag"] == "Trail script" and l["market"] in ("Rushing Yards", "Rush + Rec Yards", "Anytime TD"))) for f in l.get("flags", [])): continue
        # owner 11/15 ("Why in the world would we have Germie Bernard 4+ receptions as the models best bet for this game. He has 0."): the
        # game-card parlay now has to pass the same risk check as the Parlay Builder's tag (sweep.risk_score: bad 3, watch 1, good -1, hard
        # tags) - Some risk or High risk = out. Bernard carried "FD rec yds 1/4" (bad) and "Fill-in fading" (watch: his 6-11-3-5 catch run
        # was first blamed on Skowronek's absence - wrong, the owner corrected it: Pittman and Roman Wilson were the ones out) = 4 = High risk on the builder while this card called him the best parlay;
        # the ROLE_RISK gate above only reads `bad` flags. Weeks 8-9 best-parlay player legs: low risk 16 hit / 6 missed, Some or High 2 / 4.
        try:
            import sweep as _SWP
            _rsk = _SWP.risk_score({"pl": l["player"], "fh": [[f["k"], f["tag"]] for f in l.get("flags", [])]}, None)
            # 12/4: the builder's two flags about which side of the likeliest ending a leg is on (both in sweep.HARD_RISK there, so at least
            # "Some risk") are not among the board's own flags - so GB-NO showed Chris Olave's 50+ yards clean while the builder tagged it.
            # Same rules here: a yardage over on the team the likeliest ending has losing by 10+ ("Losing side", owner 11/15) and a running
            # back's catches / receiving yards when it has his own team winning by 10+ ("Blowout script", owner 11/15).
            _most = str(s[9]) if len(s) > 9 else ""
            if (l["market"] in ("Rushing Yards", "Receiving Yards", "Passing Yards", "Rush + Rec Yards", "Longest Reception") and _most == f"{l.get('opp')} by 10+") or \
               (str(roles.get(l["player"], "")).startswith("RB") and l["market"] in ("Receiving Yards", "Receptions", "Longest Reception") and _most == f"{l.get('team')} by 10+"):
                _rsk = max(_rsk, 2); BP_SIDE_TAG.add((l["player"], l["market"], l.get("line")))
            # owner 11/28 11:44 PM (option C): "Some risk" (2-3) legs may ride, shown with their tag; High risk (4+) stays out
            if _rsk >= 4: BP_RISK_OUT.append((l["player"], l["market"], l.get("line"))); continue
            l["_rsk"] = _rsk
            # and the builder's near-zero rule for floor legs: under half the line in a third or more of his games = not a "cash often" leg
            _nzc = {"Receiving Yards": "Rec Yds", "Receptions": "Receptions", "Passing Yards": "Pass Yds", "Rush + Rec Yards": "Rush+Rec Yds"}.get(l["market"])
            if _nzc and _o is not None and _o <= -180 and l.get("line"):
                _gsz = [g.get(_nzc) or 0 for g in FE.games(l["player"])]
                if len(_gsz) >= 4 and sum(1 for x in _gsz if x < 0.5 * l["line"]) * 3 >= len(_gsz): BP_RISK_OUT.append((l["player"], l["market"], l.get("line"))); continue
        except Exception as _e: print("warn: best-parlay risk gate skipped:", _e)
        prob = sum(w[k] * ps[k] for k in range(4))
        rows[id(l)] = {"l": l, "ps": ps, "prob": prob, "hf": (min(1.3, max(0.5, l["hp"] / l["p"])) if l.get("hp") and l.get("p") else 1.0), "padj": prob * (1 - 0.06 * nbad) * (0.95 if (l.get("_rsk") or 0) >= 2 else 1.0), "nbad": nbad, "pmin": min(ps), "scripts": set(), "floor": floor, "tb": trend_bad}
    # game lines (moneyline / spread / total) compete for the same slip: each already carries its chance under each ending, so it mixes with
    # the player legs coherently (a JAX -2.5 is near-certain when the game ends "JAX by 10+" and a coin flip when it ends close). Legs where the
    # model and the market disagree by 4+ points are left out (the model's game projections are not back-tested yet).
    # owner 11/28 10:49 PM (JAX -14.5 with Parker Washington and Tuten out): the game lines' chances come from FanDuel's own spread and total,
    # so a game line is the market's coin flip, not a model view. It rides only when Sweep says calls that side or total (backs(), below), or as
    # the last resort when no card parlay can be built from player legs at any bar (allow_gl).
    _wxg = WX.get(frozenset([a, b])) or {}; _wx_hi = _wxg.get("risk") == "HIGH" and str(_wxg.get("roof") or "").lower() not in ("dome", "closed", "retractable")
    for l in gl_legs(a, b, s):
        if l["warn"]: continue
        # owner 12/4 10:09 AM ("Yes use different legs", weather): with the passing / receiving legs gone, these cards fell back to game lines
        # and picked the Over (TEN-WAS, CHI-JAX, CIN-CLE, DEN-MIA) - the wrong side of a HIGH forecast. No Over rides those cards either.
        if _wx_hi and l["market"] == "Total" and str((l.get("gl") or {}).get("side") or "").upper() == "OVER": BP_WX_OUT.add((f"{a}-{b}", l["player"], l["market"], l.get("line"))); continue
        if not allow_gl:
            _g = l.get("gl") or {}
            if not (lean and ((l["market"] == "Total" and _g.get("side") == lean.get("total")) or (l["market"] != "Total" and _g.get("side") == lean.get("side")))): continue
        ps = l["ps"]; prob = sum(w[k] * ps[k] for k in range(4))
        rows[id(l)] = {"l": l, "ps": ps, "prob": prob, "padj": prob, "nbad": 0, "pmin": min(ps), "scripts": set(), "floor": 0.55, "tb": False}
    # owner 11/6 (Ravens TNF: every Ravens catch / yardage over died together in the 31-? blowout): a leg is blowout-exposed when its own team is
    # 35%+ to lose by 10+ and the leg's chance in that ending is 10+ pts under its mixed chance. One such leg per listed parlay at most - a
    # stack of them is one bet on the trailing offense showing up.
    for r in rows.values():
        tm = r["l"].get("team"); kt = 3 if tm == a else 0 if tm == b else None
        r["bx"] = bool(kt is not None and not (r["l"].get("gl") and r["l"]["market"] == "Total") and w[kt] >= 0.35 and r["ps"][kt] <= r["prob"] - 0.10)
    BP_ROWS[f"{a}-{b}"] = rows
    # script membership: a leg "belongs" to an ending when it is a play under that ending - clears the strip's probability floor
    # and is priced at or better than fair there (the card's strip shows the top four of these; the parlay may use any of them)
    for k in range(4):
        for r in rows.values():
            if r["ps"][k] >= r["floor"]: r["scripts"].add(k)
    # keep legs priced within a few points of fair (edge >= -3 pts); loosen to -6 when the book leaves a game thin
    # legs the player has cleared under half the time lately are a last resort (flagged on the chip when used)
    nplayers = lambda rs: len({r["l"]["player"] for r in rs})
    # owner 11/6: the similar-defense split breaks ties between qualifying legs (+-3 pts of ranking at +-50%) - never the leg's probability
    def _sdb(r):
        x = _SDF.for_leg(_SDD, r["l"].get("player"), r["l"].get("team"), r["l"].get("market")) if _SDD else None
        return 0.06 * max(-0.5, min(0.5, x["pct"])) if x else 0.0
    import itertools
    # owner 11/10: Sweep says leads. A leg fights the lean when it is the game line on the other side, or when it is 10+ points likelier
    # in the ending the line fades than in the one it calls (an over that needs a shootout under an unders call; the other team's
    # front-runner leg under a side call). backs() = the line's own game leg: the under / over itself, the side's moneyline or spread.
    def against(r):
        if not lean: return False
        l = r["l"]; g = l.get("gl"); ps = r["ps"]
        if g: return bool(lean["total"] and g["side"] != lean["total"]) if l["market"] == "Total" else bool(lean["side"] and g["side"] != lean["side"])
        if lean["total"] == "UNDER" and ps[2] - ps[1] >= 0.10: return True
        if lean["total"] == "OVER" and ps[1] - ps[2] >= 0.10: return True
        if lean["side"] == a and ps[3] - ps[0] >= 0.10: return True
        if lean["side"] == b and ps[0] - ps[3] >= 0.10: return True
        return False
    def backs(r):
        g = r["l"].get("gl")
        return bool(lean and g and ((r["l"]["market"] == "Total" and g["side"] == lean["total"]) or (r["l"]["market"] != "Total" and g["side"] == lean["side"])))
    # 11/17 evening: no moneyline the model itself has under a coin flip. A card's Best parlay is not a bet on the side its own projection
    # has losing - PHI-PIT read "Model has PIT 21.5-17" over Eagles ML + Over 38.5 at +423, LAC-NYJ carried the Jets moneyline: with every
    # game-line pair 6 to 10 cents under fair, the long moneyline won on a slightly smaller hold. A Sweep says call for that side still
    # rides (the lean rules above decide then); the spread on either side is untouched.
    def dogml(r):
        l = r["l"]
        return bool(l.get("gl") and l["market"] == "Moneyline" and r["prob"] < 0.5 and not (lean and lean.get("side") == l["gl"]["side"]))
    def choose(pool_rows, need_back=False):
        """the slip picked from these legs: (pj, ev, d, combo, C, plus, near) or None when no slip lands in the price window"""
        pool_rows = [r for r in pool_rows if not dogml(r)]
        cands = [r for r in pool_rows if r["scripts"] and not r["tb"] and r["prob"] - r["l"]["book"] >= -0.015]
        if nplayers(cands) < 4: cands = [r for r in pool_rows if r["scripts"] and not r["tb"] and r["prob"] - r["l"]["book"] >= -0.03]
        if nplayers(cands) < 4: cands = [r for r in pool_rows if r["scripts"] and r["prob"] - r["l"]["book"] >= -0.03]
        # one line per player: keep his most likely strip leg
        byp = {}
        for r in cands:
            pl = (r["l"]["player"], r["l"]["market"])
            if pl not in byp or r["prob"] > byp[pl]["prob"]: byp[pl] = r
        def _pc(r):   # owner 11/28: the projection's cushion over the line counts in the ranking (up to 6 points at a 50% cushion)
            l = r["l"]
            return 0.12 * max(0.0, min(0.5, (l["proj"] - l["line"]) / l["line"])) if (not l.get("gl") and l.get("proj") is not None and l.get("line")) else 0.0
        cands = sorted(byp.values(), key=lambda r: -(r["padj"] + (r["prob"] - r["l"]["book"]) + _sdb(r) + _pc(r)))[:18]
        if need_back and not any(backs(r) for r in cands):   # the line's own game leg did not make the top 18: bring the best one in
            bk = sorted([r for r in byp.values() if backs(r)], key=lambda r: -(r["padj"] + (r["prob"] - r["l"]["book"])))
            if not bk: return None
            cands = cands[:17] + bk[:1]
        if len(cands) < 2: return None
        codes = {id(r): (leg_code(r["l"], players) or "") for r in cands}
        out = []
        for n in (2, 3, 4):
            for combo in itertools.combinations(cands, n):
                if need_back and not any(backs(r) for r in combo): continue
                if len({r["l"]["player"] for r in combo}) < n: continue
                gk = [r["l"]["gl"]["k"] for r in combo if r["l"].get("gl")]
                if len(gk) != len(set(gk)): continue   # one margin leg (ML or spread) and one total leg at most
                if sum(1 for r in combo if r.get("bx")) > 1: continue   # 11/6: at most one leg that needs a likely blowout loser to show up
                d = 1.0
                for r in combo: d *= dec_odds(r["l"]["odds"])
                if d < BP_LO or d > BP_HI: continue
                # script-coherent screen: the legs share ONE game ending, so the slip's chance is the mix over endings of
                # "all legs hit given that ending" - not the product of each leg's script-averaged chance. Builds whose legs
                # need different endings (e.g. a QB yardage leg that needs a shootout next to a run leg that needs a lead) sink.
                pen = 1.0
                for r in combo: pen *= r["padj"] / r["prob"] if r["prob"] else 1
                ind = pen * sum(w[k] * math.prod(r["ps"][k] for r in combo) for k in range(4))
                out.append((ind, d, combo))
        if not out: return None
        out.sort(key=lambda x: -x[0]); short = out[:14]
        priced = []
        for ind, d, combo in short:
            n = len(combo); C = [[1.0]*n for _ in range(n)]
            for i in range(n):
                for j in range(i+1, n): C[i][j] = C[j][i] = corr_between(combo[i]["l"], codes[id(combo[i])], combo[j]["l"], codes[id(combo[j])])
            pj = sum(w[k] * joint_prob([r["ps"][k] for r in combo], C, n=3000) for k in range(4) if w[k] > 0)
            # owner 11/17 (the same-game discount): every slip here is one game, and FanDuel does not pay the legs multiplied on those.
            # The price is the estimate from its own quotes (sgp.py): exp(-c (n-1)^p) / its implied chances joined with these correlations.
            pb = joint_prob([r["l"]["book"] for r in combo], C, n=3000)
            de = _SGPB.price(n, pb, _SGPC, [r["l"]["book"] for r in combo]) if pb > 0 else d
            priced.append((pj, pj * de - 1, de, combo, C))
        if priced and max(x[1] for x in priced) < -_BPK.NEAR and not need_back:
            # Nothing is within 5 cents of fair, so the pick below compares slips inside a 3-cent tie. At 3,000 draws a slip's EV moves about
            # two cents by simulation alone - the size of the tie - so these few are re-priced with the draws the card itself prints.
            _fine = []
            for _pj, _ev, _de, combo, C in priced:
                _pb = joint_prob([r["l"]["book"] for r in combo], C, n=30000)
                de = _SGPB.price(len(combo), _pb, _SGPC, [r["l"]["book"] for r in combo]) if _pb > 0 else _de
                pj = sum(w[k] * joint_prob([r["ps"][k] for r in combo], C, n=12000) for k in range(4) if w[k] > 0)
                _fine.append((pj, pj * de - 1, de, combo, C))
            priced = _fine
        if os.environ.get("BP_DEBUG"):
            for _x in sorted(priced, key=lambda x: -x[1]):
                print(f"BPDBG   {a}-{b} cand: " + " + ".join(str(r["l"]["player"]) for r in _x[3]) + f" | pj {_x[0]:.3f} ev {_x[1]:+.3f} dec {_x[2]:.2f} | per ending " + " ".join(f"{math.prod(r['ps'][k] for r in _x[3]):.2f}" for k in range(4)) + f" | w {' '.join(f'{x:.2f}' for x in w)}")
        # which one the card shows: bp_pick.py (11/17 evening: when nothing is within 5 cents of fair, slips within 3 cents of the best
        # EV are tied and the most likely to cash wins - "best EV by a cent" kept putting the longest price on a game-lines card)
        pk, plus, near, _rule = _BPK.pick(priced, has_player=lambda x: any(not r["l"].get("gl") for r in x[3]))
        if need_back and not (plus or near): return None   # the line's own game leg rides only when the slip with it is within 5 cents of fair
        if os.environ.get("BP_DEBUG"): print(f"BPDBG   {a}-{b} picked (rule {_rule}): " + " + ".join(str(r["l"]["player"]) for r in pk[3]))
        return pk + (plus, near)
    allrows = list(rows.values())
    if os.environ.get("BP_DEBUG"):
        _pr = [r for r in allrows if not r["l"].get("gl")]
        print(f"BPDBG {a}-{b} bar {edge_min}: player rows {len(_pr)} ({len({r['l']['player'] for r in _pr})} players), with a script {sum(1 for r in _pr if r['scripts'])}, edge>=-3 {sum(1 for r in _pr if r['scripts'] and r['prob'] - r['l']['book'] >= -0.03)}", sorted({(r['l']['player'], r['l']['market'], r['l']['line'], r['l']['odds'], round(r['prob'], 2), round(r['l']['book'], 2)) for r in _pr})[:10])
    got = free = choose(allrows)   # what this run prints when no Sweep says lean is on record (unchanged from before 11/10)
    # owner 11/17. On the Week 11 Tuesday board 12 of 13 cards were two game lines at about -6% EV: the 11/15 bar (model 8+ points over
    # the price) left 9 legs from 2 players on the whole slate, none in Thursday's game. He wants a real parlay on every card. When no
    # slip with a player leg comes out, the bar steps down - 8, then 4, then "model at or above the price" - and everything else stays
    # (nothing at -200 or shorter, the risk check, no losing zones, the role and trend gates). The card says which bar it used.
    if (free is None or all(r["l"].get("gl") for r in free[3])) and edge_min > BP_EDGE_STEPS[-1] and any(l["team"] in (a, b) and l.get("p") is not None and l.get("odds") is not None for l in LEGS):
        nxt = next(x for x in BP_EDGE_STEPS if x < edge_min)
        h, rec = best_parlay(a, b, players, s, wts, lean, edge_min=nxt, allow_gl=allow_gl)
        if rec and rec.get("gl_fallback"): return h, rec   # the last-resort game-line slip (below), passed up as it is
        if rec and any(x[1] not in ("Spread", "Total", "Moneyline") for x in rec.get("legs", [])):
            if "bpbar" not in h:
                note = "model 4+ over the price" if nxt >= 0.04 else "model at or above the price" if nxt >= 0 else "model within 3 points of the price"
                h = h.replace('<span class="lt">Best parlay', f'<span class="lt">Best parlay <small class="bpbar" title="No slip in this game clears the usual bar (every player leg 8+ points over FanDuel\'s price). This is the best one with the bar at: {note}.">best available</small>', 1)
            rec.setdefault("bar", nxt)
            return h, rec
    sw_note = ""
    if lean:
        ok_rows = [r for r in allrows if not against(r)]
        got = choose(ok_rows, need_back=True) or choose(ok_rows)
        _legs = lambda x: [(r["l"]["player"], r["l"]["market"], r["l"]["line"], r["l"]["odds"]) for r in x[3]] if x else None
        _same = bool(got and free and {id(r) for r in got[3]} == {id(r) for r in free[3]})
        LEAN_LOG.append({"gid": f"{a}-{b}", "lean": lean, "text": lean_text(lean), "built": _legs(got), "built_dec": got[2] if got else None, "built_pj": got[0] if got else None,
                         "free": _legs(free), "free_dec": free[2] if free else None, "free_pj": free[0] if free else None, "changed": not _same,
                         "backed": bool(got and any(backs(r) for r in got[3])), "dropped": len(allrows) - len(ok_rows)})
        if got is None:
            return (f'<div class="bestslip none"><span class="lt">Best parlay</span><span class="bpwarn">no build this run: Sweep says leans {E(lean_text(lean))} here, and nothing clean '
                    f'in the -110 to +500 window agrees with it</span></div>'), None
        _was = ("" if _same or not free else " Without the lean this run would have printed " + ", ".join(E(str(r["l"]["player"])) + ("" if r["l"].get("gl") else " " + E(str(r["l"]["market"]).lower())) for r in free[3]) + f" at {am_from_dec(free[2])}.")
        sw_note = (f'<span class="bpsw" title="Sweep says leads on this card: the slip uses no game line on the other side and no leg that needs the opposite kind of game.{_was}">'
                   f'{"Rebuilt to agree" if not _same and free else "Agrees"} with <b>Sweep says</b> ({E(lean_text(lean))})</span>')
    if got is None:
        # owner 11/17 "I want there to be a best parlay": nothing from player legs at the last bar - game lines come back as the last resort
        if not allow_gl and edge_min <= BP_EDGE_STEPS[-1]:
            h2, r2 = best_parlay(a, b, players, s, wts, lean, edge_min=BP_EDGE_STEPS[0], allow_gl=True)
            if r2: r2["gl_fallback"] = True
            return h2, r2
        return "", None
    pj, ev, d, combo, C, plus, near = got
    d_mult = math.prod(dec_odds(r["l"]["odds"]) for r in combo)
    _pb = joint_prob([r["l"]["book"] for r in combo], C, n=30000)
    if _pb > 0: d = _SGPB.price(len(combo), _pb, _SGPC, [r["l"]["book"] for r in combo])          # the same estimate, with more draws for the number on the card
    by_k = [joint_prob([r["ps"][k] for r in combo], C, n=12000) if w[k] > 0 else 0.0 for k in range(4)]
    pj = sum(w[k] * by_k[k] for k in range(4)); ev = pj * d - 1
    # the honest version of the same slip: each leg's chance under each ending scaled by (honest chance / model chance)
    by_kh = [joint_prob([min(0.99, r["ps"][k] * r.get("hf", 1.0)) for r in combo], C, n=12000) if w[k] > 0 else 0.0 for k in range(4)]
    pjh = sum(w[k] * by_kh[k] for k in range(4)); evh = pjh * d - 1
    fit_k = max(range(4), key=lambda k: w[k] * by_k[k])   # the ending this slip is built for (largest share of its hit chance)
    best = max(combo, key=lambda r: r["padj"] + (r["prob"] - r["l"]["book"]) - 0.05 * r["nbad"] - (0.1 if r["tb"] else 0))
    covered = sorted(set().union(*[r["scripts"] for r in combo]))
    lab = SC_LABEL(a, b)
    def leg_html(r):
        l = r["l"]; e = r["prob"] - l["book"]
        mk = "" if l.get("gl") else ("anytime TD" if l["market"] == "Anytime TD" else f'{E(l["market"].lower())} {int(l["line"])}+')
        if not l.get("gl") and (l.get("_rsk") or 0) >= 2: mk += ' <span class="bprk">Some risk</span>'   # option C: shown with its tag
        # owner 11/28 (step 3): the model's projection beside the line
        if not l.get("gl") and l["market"] != "Anytime TD" and l.get("proj") is not None: mk += f' <small class="bpproj">proj {l["proj"]:.1f}</small>' if l["market"] in ("Receptions", "Passing TDs") else f' <small class="bpproj">proj {l["proj"]:.0f}</small>' 
        why = f'{l["prob"]*100 if False else r["prob"]*100:.0f}% to hit averaged over the four endings (worst case {r["pmin"]*100:.0f}%); FanDuel price implies {l["book"]*100:.0f}%; shows up in the {", ".join(lab[k] for k in sorted(r["scripts"]))} strip{"s" if len(r["scripts"])>1 else ""}'
        flag = l["warn"]
        why += ". " + flag_tip(l)
        if l.get("gl"):
            by_end = ", ".join(f"{lab[k]} {r['ps'][k]*100:.0f}%" for k in range(4))
            why = f'{r["prob"]*100:.0f}% to hit mixing its chance under each ending ({by_end}); {"FanDuel" if l["src"] == "fd" else "the consensus line"} implies {l["book"]*100:.0f}%. ' + flag_tip(l)
        return (f'<span class="bpl{" best" if r is best else ""}{" glbpl" if l.get("gl") else ""}" title="{E(why)}">{"<em title=\"best leg\">★</em>" if r is best else ""}<span class="bpn">{E(l["player"])}{(" " + mk) if mk else ""}{" <span class=wf role=button tabindex=0 title=" + chr(34) + E(flag) + chr(34) + " data-f=" + chr(34) + E(flag) + chr(34) + " data-p=" + chr(34) + E(l["player"]) + chr(34) + ">⚠</span>" if flag else ""}</span> <small>{odds_str(l["odds"])}</small>'
                f'<b>{min(0.99, r["prob"] * r.get("hf", 1.0))*100:.0f}%</b>{ei(e)}{plus_btn(l)}</span>')
    legs_html = "".join(leg_html(r) for r in combo)
    def work_txt(r):   # owner 11/15 (show the work on every best bet): how often he has done it, FanDuel's chance, what legs at this price hit
        l = r["l"]
        if l.get("gl") or l.get("br") is None: return ""
        h = l.get("hit"); own = f"done it {h[0]} of {h[1]}" if h and h[1] else "no games on record"
        return f'{E(l["player"])}: {own} · FanDuel implies {l["book"]*100:.0f}% · legs at this price have hit {l["br"]*100:.0f}%'
    _work = "<br>".join(x for x in (work_txt(r) for r in combo) if x)
    work_html = f'<span class="bpwork" style="display:block;flex-basis:100%;font-size:12px;line-height:1.4;opacity:.85;margin-top:6px"><b>Show the work</b><br>{_work}</span>' if _work else ""
    note = "" if plus else ('<span class="bpwarn">no +EV build lands in the -110 to +500 window this run; this one is within 5 cents of fair</span>' if near else '<span class="bpwarn">no +EV build lands in the -110 to +500 window this run; of the closest, this is the most likely to hit</span>')
    note += sw_note
    html_ = (f'<div class="bestslip"><span class="lt">Best parlay <small>{len(combo)} legs</small></span><span class="bpodds" title="About what FanDuel pays on this same-game slip. The legs multiply to {am_from_dec(d_mult)}; FanDuel prices same-game legs together, so check the quote.">≈ {am_from_dec(d)}</span>{legs_html}{work_html}'
             f'<span class="bpnum">about <b>{pjh*100:.0f}%</b> to hit <small title="What legs at these prices have actually hit this season, nudged by our model. The model alone says {pj*100:.0f}%.">graded</small> · fair {fair_odds(pjh)} · EV <b class="{"up" if evh>=0 else "dn"}">{"+" if evh>=0 else ""}${evh:.2f}</b> per $1 · does best if <b title="if the game ends {E(lab[fit_k])}, this slip hits {by_k[fit_k]*100:.0f}% of the time">{E(lab[fit_k])}</b> <span title="the model&#39;s chance of that ending">({w[fit_k]*100:.0f}% likely)</span></span>{note}{fd_button([r["l"] for r in combo], "best parlay")}</div>')
    rec = {"gid": f"{a}-{b}", "a": a, "b": b, "pj": pj, "pjh": pjh, "ev": ev, "dec": d, "dec_mult": d_mult, "fit": lab[fit_k], "by_k": by_k, "legs": [(r["l"]["player"], r["l"]["market"], r["l"]["line"], r["l"]["odds"], r["prob"], r["prob"] - r["l"]["book"]) for r in combo], "best": best["l"]["player"], "lean": (dict(lean, changed=LEAN_LOG[-1]["changed"], backed=LEAN_LOG[-1]["backed"]) if lean else None)}
    return html_, rec
BEST_PARLAYS = []
# ---- the pre-kickoff best parlay stays on the card (alpha plan 1b) ----
_BP_NOW = float(os.environ.get("BS_NOW_MS") or 0) or __import__("time").time() * 1000      # BS_NOW_MS: tests only
_BP_FILE = f"best-parlays-w{WEEK}.json"
def _bp_load():
    """the parlays on file: the published copy (the site clone, BS_SITE) first, else the last local build's"""
    for path in ([os.path.join(os.environ["BS_SITE"], "data", _BP_FILE)] if os.environ.get("BS_SITE") else []) + [os.path.join(OUT, "data", _BP_FILE)]:
        try:
            d = json.load(open(path, encoding="utf-8"))
            if int(d.get("week") or 0) == int(WEEK) and isinstance(d.get("games"), dict): return d["games"]
        except Exception: pass
    return {}
BP_FROZEN = _bp_load()
# owner 11/17 ("I want all four": save each week's game scripts). The model's read of every game - projected points, the four endings,
# the likeliest - as its card shows it, filed at every build until the game kicks off: data/scripts-w<week>.json. Before this a past
# week's scripts could only be dug out of the site's history (research/freeze_scripts.py did that once, Weeks 8-10), so a flag defined
# on "the model's most likely ending" (Losing side) was graded on the closing spread instead. flag_stats.scripts() reads these.
_SC_FILE = f"scripts-w{WEEK}.json"
def _sc_load():
    for path in ([os.path.join(os.environ["BS_SITE"], "data", _SC_FILE)] if os.environ.get("BS_SITE") else []) + [os.path.join(OUT, "data", _SC_FILE)]:
        try:
            d = json.load(open(path, encoding="utf-8"))
            if int(d.get("week") or 0) == int(WEEK) and isinstance(d.get("games"), dict): return d["games"]
        except Exception: pass
    return {}
SC_FROZEN = _sc_load()
def bp_grade(rec, a, b):
    """('W' | 'L' | None, hits, legs, text of the leg that lost) for a filed parlay: player legs from the game log (home._glog - the
    sheet's, or the nflverse weekly file), game lines from the final score. None until every leg can be graded or one has lost."""
    try: import home as _HM, gamelines as _GLM
    except Exception: return (None, 0, 0, "")
    G = _HM._glog(IN); g = game_for(a, b); legs = rec.get("legs") or []; hits = 0; unknown = 0
    fin = bool(g) and g.get("home_score", "") not in ("", None) and g.get("away_score", "") not in ("", None)
    ab = {n.lower(): t for t, n in _GLM.NICK.items()}
    for l in legs:
        name, mk, ln = str(l[0]), str(l[1]), l[2]; ok = None
        if mk in ("Total", "Moneyline", "Spread"):
            if fin:
                hs, as_ = float(g["home_score"]), float(g["away_score"]); sc = {g["home_team"]: hs, g["away_team"]: as_}
                if mk == "Total":
                    m = re.match(r"\s*(Over|Under)\s+(\d+(?:\.\d+)?)", name, re.I)
                    if m: ok = (hs + as_ > float(m.group(2))) if m.group(1).lower() == "over" else (hs + as_ < float(m.group(2)))
                else:
                    t = name.split()[0]; side = t if t in sc else ab.get(t.lower())
                    if side in sc:
                        m = re.search(r"([+-]\d+(?:\.\d+)?)", name) if mk == "Spread" else None
                        opp = [v for k, v in sc.items() if k != side][0]
                        if mk == "Moneyline": ok = sc[side] > opp
                        elif m: ok = sc[side] + float(m.group(1)) > opp
        elif mk in _HM._GSTAT:
            row = G.get((str(WEEK), _HM._pkey(name)))
            if row and not (mk == "Longest Reception" and row.get("_nolong")):
                try: ok = sum(row.get(c, 0) for c in _HM._GSTAT[mk]) >= (2 if mk == "2+ TD" else float(ln))
                except Exception: ok = None
        if ok is None: unknown += 1
        elif ok: hits += 1
        else: return ("L", hits, len(legs), f"{name}" + (f" {int(ln) if float(ln) == int(ln) else ln}+ {_mlow(mk)}" if mk in _HM._GSTAT and mk not in ("Anytime TD", "2+ TD") else (" TD" if mk == "Anytime TD" else "")))
    return ("W", hits, len(legs), "") if legs and not unknown else (None, hits, len(legs), "")
def _bp_locked(fz, a, b):
    """the filed card with its state: locked at kickoff, then Cashed / Missed"""
    k, hits, n, why = bp_grade(fz.get("rec") or {}, a, b)
    chip = ('<em class="bpst won">Cashed</em>' if k == "W" else f'<em class="bpst lost">Missed: {html.escape(why)}</em>' if k == "L" else '<em class="bpst">Locked at kickoff</em>')
    h = str(fz.get("html") or "")
    return h.replace('<div class="bestslip">', f'<div class="bestslip locked{" won" if k == "W" else " lost" if k == "L" else ""}">', 1).replace('<span class="lt">Best parlay', f'<span class="lt">Best parlay {chip}', 1)
ROLE_RISK = ("Target competition", "Backfield competition", "Rising", "Limited", "Snaps down", "Role Down",
             "Fill-in", "Boom/bust", "Backup QB", "Fringe role", "Target squeeze")   # keep in step with home.py (12/1: the cold-streak tags left it)

# ---------------- confidence + market script (owner 10/26 - see confidence.py) ----------------
import confidence as CONF
CF = CONF.Conf(IN, WEEK, GL_FD, GL_SCHED)
import runlean as RUNLEAN   # pregame run-lean read per team (runlean_v1.json; owner 10/26)
try: RL = RUNLEAN.RunLean(json.load(open(os.path.join(IN, "gamelog.json")))["values"], int(WEEK))
except Exception as _e: print("warn: run-lean skipped:", _e); RL = None
def lean_reads(a, b):
    sp, tot = CF.market(a, b)
    if RL is None or sp is None or tot is None: return {}
    out = {}
    for t, o, s_ in ((a, b, sp), (b, a, -sp)):
        x = RL.read(t, o, s_, tot)
        if x: out[t] = x
    return out
CONF_ROWS = []   # (gid, grade, score, flags) for the summary card
CONF_ARC = []    # rows for 'AUTO - Confidence Archive' (graded on the season page) - out/conf_rows.json, appended by the runbook
CONF_HDR = ["Week", "Frozen at (CT)", "Game", "A", "B", "Grade", "Score", "Flags", "Model A pts", "Model B pts", "FD spread (A)", "FD total",
            "Mkt A by 10+ %", "Mkt close-low %", "Mkt shootout %", "Mkt B by 10+ %", "Run-lean A", "Run-lean B"]
def either_way(a, b):
    """Legs whose chance stays 60%+ under every ending (min over the four scripts) - the ones that do not need us to call the game right."""
    rows = [r for r in BP_ROWS.get(f"{a}-{b}", {}).values() if not r["l"].get("warn") and not r["tb"] and r["pmin"] >= 0.60 and r["nbad"] == 0
            and r["prob"] - (r["l"]["book"] or 1) >= -0.03]
    rows.sort(key=lambda r: -r["pmin"]); seen = set(); out = []
    for r in rows:
        if r["l"]["player"] in seen: continue
        seen.add(r["l"]["player"]); out.append(r)
        if len(out) == 4: break
    return out
def lean_html(lr):
    items = []
    for tm, x in lr.items():
        if not x["flag"]: continue
        if x["flag"] == "RUN":
            items.append(f'<li class="lean run"><b>{E(tm)} run-lean</b> expected run rate {x["pred"]*100:.0f}% vs its usual {x["norm"]*100:.0f}% (backs ~{x["rb_car"]:.0f} carries). Leans: lead back\'s carries / rushing yards; fade his catches.</li>')
        else:
            items.append(f'<li class="lean pass"><b>{E(tm)} pass-lean</b> expected run rate {x["pred"]*100:.0f}% vs its usual {x["norm"]*100:.0f}%. Backs\' catches hold up better than their rushing here.</li>')
    if not items: return ""
    return ('<ul class="leans">' + "".join(items) + '</ul><p class="cfctx">Run-lean comes from each team\'s run rate, run game vs this defense, and the spread and total. In 2024-26 tests flagged teams\' lead backs went over their carries 55% of the time (49% overall) and over their catches 35% (40%) - a lean, not a lock.</p>')
def conf_block(a, b, s, cf, ew, lr=None):
    g = cf["grade"]; m = cf["mkt"]
    head = {"HIGH": "High confidence", "MEDIUM": "Medium confidence", "LOW": "Low confidence"}[g]
    lede = {"HIGH": "No major flags. The script and player numbers should hold up." if cf["flags"] else "No flags. The script and player numbers should hold up.",
            "MEDIUM": "A few flags - read them before betting this game.",
            "LOW": "Lots of flags: this game can go sideways. Favor the 'hit either way' legs and keep stakes small."}[g]
    fl = "".join(f'<li><b>{E(k)}</b> {E(t)}</li>' for p, k, t in sorted(cf["flags"], key=lambda x: -x[0]))
    ctx = f'<p class="cfctx">Context: {E("; ".join(cf["context"]))}</p>' if cf["context"] else ""
    mk = ""; fo = cf["form"]
    if fo["used"]:
        pr = fo["probs"]; kk = max(range(4), key=lambda i: pr[i]); lab = SC_LABEL(a, b)
        mk = (f'<div class="mread"><span class="lt">Our formula\'s read <small>season averages only: {a} {fo["pa"]:.1f}, {b} {fo["pb"]:.1f} (the score above is FanDuel\'s line)</small></span>'
              f'<div class="mscripts">' + "".join(f'<i class="s{i+1}{" on" if k == kk else ""}" style="--p:{pr[k]:.0f}%"><em>{E(lab[k])}</em><b>{pr[k]:.0f}%</b></i>' for i, k in enumerate(sc_order(a, b))) +
              f'</div><small class="mnote">Game scripts use FanDuel\'s spread and total once posted: from 2019-26 the line\'s endings beat this formula\'s (avg miss 9.5 vs 10.3 pts). Player projections are still ours.</small></div>')
    elif m:
        pr = m["probs"]; kk = max(range(4), key=lambda i: pr[i]); lab = SC_LABEL(a, b)
        mk = (f'<div class="mread"><span class="lt">Market\'s read <small>FanDuel {a} {m["spread_a"]:+g} · O/U {m["total"]:g} → {a} {m["pa"]:.1f}, {b} {m["pb"]:.1f}</small></span>'
              f'<div class="mscripts">' + "".join(f'<i class="s{i+1}{" on" if k == kk else ""}" style="--p:{pr[k]:.0f}%"><em>{E(lab[k])}</em><b>{pr[k]:.0f}%</b></i>' for i, k in enumerate(sc_order(a, b))) +
              f'</div><small class="mnote">Most likely per the market: <b>{E(lab[kk])}</b> ({pr[kk]:.0f}%). The best parlay below is weighted by these odds - in 2019-26 tests the market\'s endings beat our formula\'s.</small></div>')
    ewh = ""
    if ew:
        items = "".join(f'<span class="sp" title="{E(flag_tip(r["l"]))}">{E(r["l"]["player"])} {"anytime TD" if r["l"]["market"]=="Anytime TD" else E(r["l"]["market"].lower()) + (" " + format(r["l"]["line"], "g") + ("+" if r["l"].get("gl") is None else "") if r["l"]["line"] is not None else "")} <small>{odds_str(r["l"]["odds"])}</small><b>{r["pmin"]*100:.0f}%+</b>{plus_btn(r["l"]) if r["l"].get("gl") is None else ""}</span>' for r in ew)
        ewh = f'<div class="splays ew"><span class="lt">Hit either way <small>60%+ under all four endings</small></span>{items}{fd_button([r["l"] for r in ew], "either")}</div>'
    return (f'<details class="conf c-{g.lower()}"><summary><span class="cg">{head}</span><span class="cl">{E(lede)}</span>'
            + "".join(f'<span class="lp {x["flag"].lower()}">{E(tm)} {"run" if x["flag"] == "RUN" else "pass"}-lean</span>' for tm, x in (lr or {}).items() if x["flag"]) +
            f'<span class="cn">{len(cf["flags"])} flag{"s" if len(cf["flags"]) != 1 else ""}</span></summary>'
            f'{"<ul>" + fl + "</ul>" if fl else "<p class=cfctx>No flags.</p>"}{ctx}{lean_html(lr or {})}{mk}{ewh}</details>')

# ---------------- cards ----------------
cards, nav, summary_rows = [], [], {"mkt": [], "wx": [], "plays": []}
for a, b, pl_all in blocks:
    pl = [p for p in pl_all if p[3] != "K"]
    s = SCRIPTS.get(a) or SCRIPTS.get(b)
    if not s: continue
    if s[0] != a: a, b = b, a  # align with script table order
    maxppr = max((num(p[5]) or 0) for p in pl) or 1
    fav = a if s[2] > s[3] else b; margin = abs(s[2] - s[3]); gid = f"{a}-{b}"
    nav.append(f'<a href="#{gid}">{a}·{b}</a>')
    gi = game_for(a, b); info = ""; ct = 12
    if gi:
        hh, mm = gi["gametime"].split(":"); ct = (int(hh) - 1) % 24; ampm = "PM" if ct >= 12 else "AM"; ct12 = ct - 12 if ct > 12 else (12 if ct == 0 else ct)
        dt = datetime.date.fromisoformat(gi["gameday"]); kick = f"{dt.strftime('%a %-m/%-d')} {ct12}:{mm} {ampm} CT"
        roof = {"dome": "dome", "outdoors": "outdoors", "closed": "roof closed", "open": "roof open"}.get(gi["roof"] or "", "retractable roof")
        sp = num(gi["spread_line"]) or 0; tot = num(gi["total_line"]); _msrc = "closing-line market from the schedule feed"
        mkt_fav = gi["home_team"] if sp > 0 else gi["away_team"]
        _fd = FDMAIN.get(a)
        if _fd is not None:   # FanDuel's main line when the market tab has it
            sp = abs(_fd[0]); tot = _fd[1]; mkt_fav = a if _fd[0] < 0 else b; _msrc = "FanDuel's main line"
        mkt = f"{mkt_fav} -{abs(sp):g}" if sp else "pick"
        diff = abs(abs(sp) - margin) if mkt_fav == fav else abs(sp) + margin
        agree = "agree" if diff <= 3 else "differ"
        if agree == "differ": summary_rows["mkt"].append((diff, f"{gi['away_team']} @ {gi['home_team']}", f"market {mkt}, model {fav} by {margin:.1f}"))
        info = (f'<div class="ginfo"><span class="gk">{kick}</span><i>·</i><span title="{roof} · {E(gi["surface"])}">{E(gi["stadium"])}</span><i>·</i>{wx_block(a, b, ct)}<i>·</i>'
                f'<span class="mkt {agree}" title="{_msrc}; model {fav} by {margin:.1f}, {s[4]:.1f} total">{mkt} · O/U {tot:g}</span>'
                f'</div><div class="vbtns"><button type="button" class="vbtn" data-view="script">Game Script</button><button type="button" class="vbtn" data-view="proj">Projections</button><!--bs:gl:{gid}--></div>')   # the mark: build_site.game_links() puts this game's Trends and Preview links here (11/28)
    w = WX.get(frozenset([a, b]))
    if w and w["risk"] in ("HIGH", "MED"): summary_rows["wx"].append((w["risk"], f"{a}/{b}", f"wind {w['wind']:.0f} mph" + (f", gusts {w['gust']:.0f}" if w["gust"] else "") + (f", {w['ptype']}" if w["ptype"] not in ("none", "") else "")))
    _ko = kick_ms(a, b); _lr = lean_reads(a, b)
    cf = CF.assess(a, b, s[2] or 0, s[3] or 0)
    # owner 11/27: a game with a stand-in quarterback is flagged for turnovers (the check is written up in flags.py). The wind line is
    # added only with a stand-in: wind alone showed no lift. It adds a line to the card's flags; the confidence grade is not changed.
    for _t, _o in ((a, b), (b, a)):
        _tq = FE.backup_qb(_t, struggling=False)
        if _tq:
            _windy = bool(w and (w.get("wind") or 0) >= 12 and str(w.get("roof")) != "dome")
            cf["flags"].append((2, "Turnover risk", f"{_tq['qb'] or 'A stand-in'} starts at quarterback for {_t} in place of {_tq['for']}. Since 2022 a defense facing a stand-in has scored a touchdown in 8.9% of games against 5.2% otherwise" + (f", and 11.7% with wind of 12+ mph (a small sample); the forecast has {w['wind']:.0f}" if _windy else "") + f". Be careful with {_t}'s touchdown legs."))
    # 12/4 (brief: "Automatic storylines"): up to three one-line storylines under the kickoff line, from facts this build already has
    try:
        _qbs = [(_t, FE.backup_qb(_t, struggling=False)) for _t in (a, b)]
        story_html = STORY.html_block(STORY.lines(STORY_S, a, b, qb=[x for x in _qbs if x[1]], flags=[(k, t_) for _, k, t_ in cf["flags"]],
                                                  wx=WX.get(frozenset([a, b])), fd=FDMAIN.get(a), slate=STORY_SLATE))
    except Exception as _e: story_html = ""; print(f"note: storylines skipped for {a}-{b}:", _e)
    _lean = sweep_lean(gid, a, b)
    # owner 11/16 (first Monday rebuild since the publish check was fixed): a game that has kicked off gets no best parlay. Its pre-game
    # prices are gone, and a slip for a finished game reads as broken (DET-NE "Under 50.5 + NE +2.5" sat on the card the morning after
    # a 35-10 final).
    # Alpha plan 1b (11/16, later the same day): the card KEEPS the parlay it showed before kickoff. Every build before a game's kickoff
    # files that game's parlay in BP_FROZEN (published as data/best-parlays-w<week>.json); after kickoff the card shows the filed one,
    # marked as locked, and grades it once the box score is in. A game with nothing on file shows no parlay (never a new one).
    if _ko and float(_ko) < _BP_NOW:
        _fz = BP_FROZEN.get(gid)
        bp_html, bp_rec = (_bp_locked(_fz, a, b), _fz.get("rec")) if _fz and _fz.get("html") else ("", None)
    else:
        bp_html, bp_rec = best_parlay(a, b, pl, s, None if cf["form"]["used"] or not cf["mkt"] else cf["mkt"]["probs"], _lean)
        if bp_rec and bp_html: BP_FROZEN[gid] = {"html": bp_html, "rec": bp_rec, "ko": _ko, "at": datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M")}
        else: BP_FROZEN.pop(gid, None)
    if not (_ko and float(_ko) < _BP_NOW):   # not kicked off: this build's read of the game replaces the one on file
        SC_FROZEN[gid] = {"a": a, "b": b, "pa": s[2], "pb": s[3], "probs": [s[5], s[6], s[7], s[8]], "most": s[9], "ko": _ko, "at": datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M")}
        # 12/4: the kickoff forecast the board showed, kept with the game's last read before kickoff - so far no forecast was kept anywhere
        # (the feeds branch is one commit; the sheet tab is overwritten), which left a weather study with nothing to measure. A study of
        # passing / receiving legs by wind and rain can start once a few weeks of these are on file (data/scripts-w<W>.json).
        _wf = WX.get(frozenset([a, b]))
        if _wf: SC_FROZEN[gid]["wx"] = {k: _wf.get(k) for k in ("roof", "temp", "wind", "gust", "ptype", "pch", "risk", "updated")}
    CONF_ROWS.append((gid, cf["grade"], cf["score"], [(k, t_) for _, k, t_ in cf["flags"]]))
    if _ko is None or _ko > datetime.datetime.now(ZoneInfo("UTC")).timestamp() * 1000:
        _m = cf["mkt"] or {}
        CONF_ARC.append([WEEK, datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M"), gid, a, b, cf["grade"], cf["score"],
                         " | ".join(f"{k}: {t_}" for _, k, t_ in cf["flags"])[:1500], round(s[2] or 0, 2), round(s[3] or 0, 2),
                         _m.get("spread_a", ""), _m.get("total", "")] + list(_m.get("probs", ["", "", "", ""]))
                        + [round(_lr[t_]["lean"], 4) if t_ in _lr else "" for t_ in (a, b)])
    conf_html = conf_block(a, b, s, cf, either_way(a, b), _lr)
    if bp_rec: BEST_PARLAYS.append(bp_rec)
    elif bp_html: pass   # 11/10: a lean with no agreeing slip explains itself
    elif _ko and float(_ko) < _BP_NOW: bp_html = ""   # 11/16: a game that has kicked off with no parlay on file shows nothing - "FanDuel has too few legs priced" is not the reason any more
    elif any(x[0] == gid for x in BP_WX_OUT):
        # owner 12/4 10:09 AM ("Yes use different legs"): a HIGH open-air forecast takes the passing / receiving legs and the Over off the
        # card; when nothing else clean agrees with Sweep says, the card says so in those words (not "too few legs priced")
        _w = WX.get(frozenset([a, b])) or {}
        _wt = ", ".join(x for x in ((f"wind {_w['wind']:.0f} mph" + (f", gusts {_w['gust']:.0f}" if (_w.get("gust") or 0) >= 20 else "")) if _w.get("wind") is not None else "",
                                    (f"{_w['pch']:.0f}% {_w.get('ptype') or 'rain'}" if (_w.get("pch") or 0) >= 30 and str(_w.get("ptype") or "") not in ("", "none") else "")) if x)
        bp_html = ('<div class="bestslip none"><span class="lt">Best parlay</span><span class="bpwarn">none this run: the kickoff forecast is HIGH'
                   + (f" ({E(_wt)})" if _wt else "") + ', so passing and receiving legs and the Over sit out, and nothing else clean agrees with Sweep says</span></div>')
    else: bp_html = '<div class="bestslip none"><span class="lt">Best parlay</span><span class="bpwarn">no build this run: FanDuel has too few clean, healthy legs priced in this game to land a -110 to +500 slip</span></div>'
    plays_html, most = script_plays(a, b, pl, s)
    kk = max(range(4), key=lambda i: (s[5:9][i] or 0))
    sc_blocks = ""
    for k in range(4):
        ph, _ = script_plays(a, b, pl, s, k); sh = slip_for(a, b, pl, s, k)
        if k != kk: ph = ph.replace('<div class="splays"', '<div class="splays" hidden', 1); sh = sh.replace('<div class="slip"', '<div class="slip" hidden', 1)
        sc_blocks += (ph or f'<div class="splays none" data-sc="{k}"{"" if k == kk else " hidden"}><span class="lt">If {E(SC_LABEL(a, b)[k])} <small>({s[5+k]:.0f}%)</small></span><small>no leg clears 55% under this script</small></div>') + sh
    _ko = kick_ms(a, b); _fin = final_text(a, b)
    BRAND_COL = lambda t: (TEAMCOL.get(t) or ("transparent",))[0]   # 11/27: a soft wash of each team's colour behind its side of the header
    # owner 11/27: the header reads away on the left, home on the right (the schedule's word; a-b is the scripts tab's order). A neutral
    # site, or a game the schedule does not have, keeps a-b. Only the header turns: the columns under it are labelled by team.
    # owner 11/27 2:15 PM: no wordmark in a board header ("It just makes everything a little long") - the nickname is plain text again
    _hg = game_for(a, b); _ah = bool(_hg) and str(_hg.get("location") or "").strip().lower() != "neutral"
    _hl, _hr = ((b, a) if (_ah and _hg["home_team"] == a) else (a, b)); _sl, _sr = ((s[3], s[2]) if _hl == b else (s[2], s[3]))
    _sco = sc_order(a, b); _scl = [f"{a} by 10+", "close, low", "shootout", f"{b} by 10+"]; _scw = [f"{a} wins by 10+", "close game, under 51 total points", "shootout (close, 51+ points)", f"{b} wins by 10+"]
    # owner 11/28 2:32 PM: no First TD strip on a board (the First TD page has every player); Sweep says sits right above the best parlay;
    # Coverage follows the receiver face-off (they read the same matchups)
    # owner 11/28 4:43 PM (his mock-up): the sweep goes round the team the model projects to win - the BS logo's ring, run and rising arrow -
    # in place of the sweep under the score; the line under the score is "TOTAL 41.5 / MIN BY 7.0", the winner's part the louder one.
    # Under half a point there is no winner to mark.
    _win = fav if margin >= 0.5 else None
    cards.append(f'''<section class="card{" scf" if _sco[0] == 3 else ""}" id="{gid}"{f' data-ko="{_ko}"' if _ko else ""}{f' data-final="{E(_fin)}"' if _fin else ""}>
 <header class="hd hmh wash{" ah" if _ah else ""}" style="--wa:{BRAND_COL(_hl)};--wb:{BRAND_COL(_hr)}">{WXFX.tag(WXFX.kind(WX.get(frozenset([a, b])), _ko))}{PLAYS}
  <div class="tm a{" win" if _hl == _win else ""}">{badge(_hl)}{win_name(_hl) if _hl == _win else f'<b title="{NAMES.get(_hl, _hl)}" data-t="{_hl}">{_hl}</b>'}</div>
  <div class="score"><span class="pt">{_sl:.1f}</span><span class="dash">–</span><span class="pt">{_sr:.1f}</span>
    <small class="tline"><span>total {s[4]:.1f}</span><i aria-hidden="true"></i><b>{fav} by {margin:.1f}</b></small></div>
  <div class="tm b{" win" if _hr == _win else ""}">{badge(_hr)}{win_name(_hr) if _hr == _win else f'<b title="{NAMES.get(_hr, _hr)}" data-t="{_hr}">{_hr}</b>'}</div>
 </header>
 {info}
 {story_html}
 {conf_html}
 {voice_line(gid)}
 {bp_html}
 <div class="scripts" aria-label="game script odds · tap a script to see its plays" data-on="{kk}">
  {"".join(f'<i class="s{_i+1}{" on" if kk == _k else ""}" data-sc="{_k}" role="button" tabindex="0" style="--p:{s[5+_k]:.0f}%"><em>{_scl[_k]}</em><b>{s[5+_k]:.0f}%</b></i>' for _i, _k in enumerate(_sco))}
 </div>
 <p class="schint">Tap a slice of the bar to see the plays and slip for that game script.</p>
 <p class="legend"><b>{"How the game should end, from FanDuel's spread and total" if cf["form"]["used"] else ("How the model sees the game ending" + ((" · model total " + format(s[4], ".1f") + (" vs market " + format(tot, "g") if gi and tot else "")) if s[4] else ""))}:</b>
  {"".join(f'<span><i class="d s{_i+1}"></i>{s[5+_k]:.0f}% {_scw[_k]}</span>' for _i, _k in enumerate(_sco))}</p>
 {sc_blocks}
 {faceoff_block(a, b)}
 {cov_strip(a, b)}
 {ctx_strip(a, b)}
 {mbs_block(a, b)}
 <div class="cols"><ul class="col">{team_col(pl, a, maxppr)}</ul><ul class="col">{team_col(pl, b, maxppr)}</ul></div>
 <footer class="ft"><span class="brand"><img class="wmc" src="/wordmark.png" alt="BetSweep" width="104" height="22"><img class="wmi" src="/wordmark-ink.png" alt="BetSweep" width="104" height="22"></span><span>PPR projection · bar scaled to this game's top player · Week {WEEK}</span><button class="snap more" type="button" data-target="{gid}">Show all players</button></footer>
</section>''')

json.dump({"header": CONF_HDR, "values": CONF_ARC}, open(os.path.join(HERE if "HERE" in globals() else os.path.dirname(os.path.abspath(__file__)), "out", "conf_rows.json"), "w"))
print(f"wrote out/conf_rows.json: {len(CONF_ARC)} games graded for confidence ({sum(1 for r in CONF_ARC if r[5] == 'LOW')} low, {sum(1 for r in CONF_ARC if r[5] == 'MEDIUM')} medium)")
# ---------------- summary card ----------------
# best clean legs: shown edge >= +2.5 pts (raw model +5 before the calib.py blend), >= 55% to hit, active, no risk flags (this-season form/usage/matchup/weather/line hit-rate), one per player
_seen = set(); best = []
for l in sorted(LEGS, key=lambda x: -((x["edge"] or 0))):
    if l["status"] != "ACTIVE" or l["p"] is None or l["edge"] is None or l["odds"] is None or "/" in l["player"]: continue
    if l["p"] < 0.55 or l["edge"] < 0.025 or l["warn"] or l["player"] in _seen or l["player"] in QUEST: continue
    if GAMEDAY.get(l["player"].lower(), {}).get("status", "").startswith("CONFIRMED"): continue
    _seen.add(l["player"]); best.append([l["player"], l["market"], f"{l['line']:g}" if l["line"] is not None else "", odds_str(l["odds"]), l["team"], l["opp"], f"{l['edge']*100:+.1f}", f"{l['p']*100:.0f}%", l["good"], plus_btn(l)])
    if len(best) == 6: break
best_html = "".join(f'<li title="{E(r[8]) if r[8] else "no risk flags"}"><span class="bl-p">{E(r[0])}{r[9]}</span><span class="bl-m">{E(r[1])} {E(r[2])}+ <small>{E(r[3])} · {E(r[7])}</small></span><span class="bl-n">{E(r[4])} <small>vs {E(r[5])}</small></span><b class="pos">{E(r[6])}</b></li>' for r in best) or '<li class="none">No clean legs clear the filter yet (FanDuel posts more lines closer to kickoff).</li>'
conf_html_sum = "".join([f'<li><span class="bl-p"><a href="#{E(g)}">{E(g.replace("-", " · "))}</a></span><span class="bl-m">{E(", ".join(k for k, _ in fl[:3]))}</span><b class="{"neg" if gr == "LOW" else "warnc"}">{gr}</b></li>'
    for g, gr, sc, fl in sorted(CONF_ROWS, key=lambda x: -x[2]) if gr != "HIGH"][:5]) or "<li class='none'>No game carries more than one flag this week.</li>"
mkt_html = "".join(f'<li><span class="bl-p">{E(g)}</span><span class="bl-m">{E(t)}</span><b>{d:.1f} pts</b></li>' for d, g, t in sorted(summary_rows["mkt"], reverse=True)[:4]) or "<li class='none'>Market and model agree within 3 points everywhere.</li>"
wx_html = "".join(f'<li><span class="bl-p">{E(g)}</span><span class="bl-m">{E(t)}</span><b class="{ "neg" if r=="HIGH" else "warnc"}">{r}</b></li>' for r, g, t in sorted(summary_rows["wx"])) or "<li class='none'>No weather flags this week.</li>"
# script plays across the slate: re-run per game and collect top edges
allplays = []
for a, b, pl_all in blocks:
    s = SCRIPTS.get(a) or SCRIPTS.get(b)
    if not s: continue
    if s[0] != a: a, b = b, a
    html_p, most = script_plays(a, b, [p for p in pl_all if p[3] != "K"], s)
    for m in re.finditer(r'<span class="sp( w)?" title="([^"]*)">(.*?) <small>([^<]*)</small><b>(\d+)%</b><i>([+-]\d+)</i>(?:<button[^>]*?data-k="([^"]*)"[^>]*>[^<]*</button>)?</span>', html_p):
        allplays.append((int(m.group(6)), m.group(3), m.group(4), m.group(5), most, bool(m.group(1)), m.group(7)))
allplays.sort(key=lambda x: -x[0])
plays_html = "".join(f'<li><span class="bl-p">{p}{" <span class=warn>!</span>" if w else ""}{(chr(32)[:0] + f'<button type="button" class="addmini addbs" data-k="{k}" title="Add to your betslip">+</button>') if k else ""}</span><span class="bl-m">if {E(most)} <small>{o}</small></span><span class="bl-n">{hit}%</span><b class="pos">{e:+d}</b></li>' for e, p, o, hit, most, w, k in allplays[:6]) or "<li class='none'>No script plays above 55% yet.</li>"
summary = f'''<section class="card summary" id="summary">
 <header class="hd">{PLAYS}<div class="tm a"><b>Slate</b><span>Week {WEEK} at a glance</span></div><div class="score"><span class="pt">{len(cards)}</span><small class="bsvh">games on the board</small><span class="bsgob" style="--m:url(/s/sw/gob-l.webp)"><img src="/s/sw/gob.webp" alt="" width="900" height="117" decoding="async"><i></i></span></div><div class="tm b"><img class="bsmark" src="data:image/png;base64,{LOGO_S}" alt="BS"><span>BetSweep model</span></div></header>
 <div class="sumgrid">
  <div><h3>Best clean legs <small>model edge, no risk flags this season</small></h3><ul class="bl">{best_html}</ul></div>
  <div><h3>Script plays <small>if the likely script happens</small></h3><ul class="bl">{plays_html}</ul></div>
  <div><h3>Trust least <small>most flags · tap a game</small></h3><ul class="bl">{conf_html_sum}</ul></div>
  <div><h3>Weather watch <small>kickoff-hour forecast</small></h3><ul class="bl">{wx_html}</ul></div>
 </div>
 <footer class="ft"><span class="brand"><img class="wmc" src="/wordmark.png" alt="BetSweep" width="104" height="22"><img class="wmi" src="/wordmark-ink.png" alt="BetSweep" width="104" height="22"></span><span>Picks. Data. Edge. Sweep.</span></footer>
</section>'''

stamp = datetime.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%a %-m/%-d %-I:%M %p")
ARCHIVE = ""
try:
    arc = [r for r in vals("archive.json")[1:] if len(r) >= 3 and r[2].startswith("http")]
    ARCHIVE = '<nav class="archive" aria-label="past weeks"><span>Tools</span><a href="https://claude.ai/artifact/FQVqm3BhG4BfMPd63tRQRa">Parlay builder</a><span>Receipts</span><a href="https://claude.ai/artifact/A7tt7rCuMgVvwSqBm9A7Pv">Season to date</a>' + " ".join(f'<a href="{E(r[2])}">Week {E(r[0])}</a>' for r in sorted(arc, key=lambda r: -(num(r[0]) or 0))) + '</nav>'
except Exception: pass
# ---- betslip dataset: every leg behind an Add-to-betslip button, with what the slip needs to price it (same fields as the builder) ----
SHORT = {"Passing Yards": "Pass yds", "Rushing Yards": "Rush yds", "Receiving Yards": "Rec yds", "Receptions": "Rec", "Longest Reception": "Long rec", "Anytime TD": "Anytime TD", "First TD": "First TD"}
GID_OF = {}; PLAYERS_OF = {}
for a_, b_, pl_ in blocks:
    for t_ in (a_, b_): GID_OF[t_] = f"{a_}-{b_}"; PLAYERS_OF[t_] = pl_
SLIP_LEGS = []; _seenk = set()
def fl_triples(l): return [[f.get("k", "info"), f.get("tag", ""), f.get("txt", "")] for f in (l.get("flags") or []) if f.get("txt")]
# every rung of a player|market ladder rides along once any rung of it is on an Add button, so the slip's ‹ › faders and target price work here as in the builder
USED_PM = {tuple(k.split("|")[:2]) for k in SLIP_USED}
for l in LEGS + PTD_LEGS:   # 11/23: passing-TD rungs ride along like the rest
    k = leg_key(l)
    if (k not in SLIP_USED and k not in CHIP_USED and (l["player"], l["market"]) not in USED_PM) or k in _seenk or l["p"] is None or l["book"] is None or l["odds"] is None or l["status"] in ("OUT", "BYE"): continue
    _seenk.add(k); ids = fd_ids(l)
    SLIP_LEGS.append({"k": k, "pl": l["player"], "m": l["market"], "ms": SHORT.get(l["market"], l["market"]), "ln": l["line"] or 1, "o": int(l["odds"]), "p": round(l["p"], 4), "bk": round(l["book"], 4),
                      "e": round(l["p"] - l["book"], 4), "tm": l["team"], "opp": l["opp"], "g": GID_OF.get(l["team"], ""), "c": leg_code(l, PLAYERS_OF.get(l["team"], [])) or "",
                      "fd": {"m": ids[0], "s": ids[1]} if ids else None, "w": l.get("warn", ""), "fl": fl_triples(l) if k in SLIP_USED else None, "proj": l.get("proj")})   # flags ride on the button rung; faded rungs borrow them in the page (keeps the page ~0.5 MB smaller)
try:
    for f in json.load(open(os.path.join(OUT, "firsttd_all.json"))):
        k = f"{f['n']}|First TD|1"
        if k not in SLIP_USED or k in _seenk or f.get("fd") is None or f.get("imp") is None: continue
        _seenk.add(k)
        SLIP_LEGS.append({"k": k, "pl": f["n"], "m": "First TD", "ms": "First TD", "ln": 1, "o": int(f["fd"]), "p": round(f["pr"], 4), "bk": round(f["imp"], 4), "e": round(f["pr"] - f["imp"], 4),
                          "tm": f["t"], "opp": f["o"], "g": GID_OF.get(f["t"], ""), "c": f"{f['p']}_FTD", "fd": {"m": f["mid"], "s": f["sid"]} if f.get("mid") and f.get("sid") else None, "w": ""})
except Exception as e: print("warn: first TD slip legs skipped:", e)
for l in GL_LEGS:   # game-line legs on a best parlay (same key, price and FanDuel IDs as the parlay builder's game-line buttons)
    k = leg_key(l)
    # audit 11/10: once per GAME, not once per key - a total's key has no game in it ("Over 40.5|Total|41" was three Week 10 games' main
    # total), so only the first game got a slip leg and the Add button on the other two cards put the first game's total in the slip.
    # The page slip (template.html) picks the leg for the card that was tapped.
    if k not in SLIP_USED or (k, l["g"]) in _seenk: continue
    _seenk.add((k, l["g"]))
    SLIP_LEGS.append({"k": k, "pl": l["player"], "m": l["market"], "ms": {"Moneyline": "ML"}.get(l["market"], l["market"]), "ln": l["line"], "o": int(l["odds"]), "p": round(l["p"], 4), "bk": round(l["book"], 4),
                      "e": round(l["p"] - l["book"], 4), "tm": l["team"], "opp": l["opp"], "g": l["g"], "c": "", "gl": l["gl"], "src": l["src"],
                      "fd": {"m": l["fdid"][0], "s": l["fdid"][1]} if l["fdid"] else None, "w": l["warn"], "fl": fl_triples(l)})
KO_OF = {}
for a_, b_, _ in blocks:
    KO_OF[f"{a_}-{b_}"] = kick_ms(a_, b_)
for l_ in SLIP_LEGS: l_["ko"] = KO_OF.get(l_["g"])
# other books on the page slip ('AUTO - Book Odds': DraftKings + Hard Rock prices, deep links and selection ids; same join as build_builder.py)
BOOKODDS = {}
try:
    for r in vals("bookodds.json")[1:]:
        if len(r) < 9 or not r[1]: continue
        BOOKODDS.setdefault(r[1], {})[r[0]] = {"o": num(r[5]), "s": r[8]}
except Exception as e: print("note: no book odds this run:", e)
NBK = 0
for l_ in SLIP_LEGS:
    b_ = BOOKODDS.get(f"{normname(l_['pl'])}|{l_['m']}|{int(round(l_['ln'] or 1))}" if l_["m"] != "First TD" else f"{normname(l_['pl'])}|First TD|1")
    if b_:
        l_["bks"] = {("dk" if bk == "draftkings" else "hr" if bk == "hardrockbet" else bk): {"o": int(v["o"]), "s": v["s"]} for bk, v in b_.items() if v["o"] is not None}; NBK += 1
if BOOKODDS: print(f"book odds: {NBK} of {len(SLIP_LEGS)} slip legs priced at DraftKings/Hard Rock")
import hrswap as HRSWAP   # nearest Hard Rock line for prop legs Hard Rock does not post at our rung (offered as an explicit swap on the slip)
_LAD = {}
for l in LEGS:
    if l.get("raw_p") is not None and l["market"] in HRSWAP.MAX_GAP and l.get("line") is not None: _LAD.setdefault((HRSWAP.normname(l["player"]), l["market"]), []).append((l["line"], l["raw_p"]))
if BOOKODDS: print(f"hard rock swaps: {HRSWAP.attach(SLIP_LEGS, _LAD, BOOKODDS)} slip legs got a nearest Hard Rock line")
import glbooks as GLB   # DraftKings / Hard Rock game lines (gl| rows in AUTO - Book Odds): exact number -> bks, nearest number -> alt
try: print("game-line books: %d exact, %d nearest-number" % GLB.attach(SLIP_LEGS, vals("bookodds.json")[1:], GL_MT))
except Exception as e: print("note: no game-line book odds this run:", e)
GSORT = {}
for a_, b_, _ in blocks:
    g_ = game_for(a_, b_); GSORT[f"{a_}-{b_}"] = (g_["gameday"] + " " + g_["gametime"]) if g_ else "9999"
for l_ in SLIP_LEGS:   # trim: the page rebuilds the warning text from the bad flags; hra is the pre-alt field name
    if l_.get("fl") and l_.get("w"): l_["w"] = ""; l_["wf"] = 1
    l_.pop("hra", None)
SLIP_DATA = {"week": WEEK, "legs": SLIP_LEGS, "corr": CORR, "glcorr": GLCORR, "gsort": GSORT, "builder": "https://betsweep.co/build/"}
try: SLIP_DATA["sgp"] = {"c": _SGPC["c"], "p": _SGPC.get("p", 2.0), "dog": _SGPC.get("dog", 0.0), "dog_under": _SGPC.get("dog_under", 0.45), "spread": _SGPC.get("spread", {}), "show": _SGPB.SHOW_RANGE}   # owner 11/24: the slip panel prices same-game legs like the builder (template.html slipDec)
except Exception as _e: print("warn: no same-game discount for the slip panel:", _e)
import live as LIVE
import books as BOOKS
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
json.dump({"week": WEEK, "games": BP_FROZEN, "note": "the best parlay each game card showed at its last build before kickoff"}, open(os.path.join(OUT, "data", _BP_FILE), "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"week": WEEK, "games": SC_FROZEN, "note": "the model's read of each game at its last build before kickoff: projected points (pa, pb), the four endings (a by 10+, close and low, shootout, b by 10+) and the likeliest"}, open(os.path.join(OUT, "data", _SC_FILE), "w", encoding="utf-8"))
print(f"best parlays on file: {len(BP_FROZEN)} game(s) -> out/data/{_BP_FILE}")
json.dump(BEST_PARLAYS, open(os.path.join(OUT, "best_parlays.json"), "w"))   # for build_calls.py (model-calls archive)
json.dump({"week": int(WEEK), "games": LEAN_LOG}, open(os.path.join(OUT, "sweep_leans.json"), "w"))   # owner 11/10: Sweep says leads; build_calls.py archives what the lean changed
_nb = len(SWEEP_BTNS); _alone = [x for x in SWEEP_NOTES if x[1] != "no pick written for this line"]
print(f"sweep cards: {_nb} lines, {_nb - len(SWEEP_NOTES)} carry their leg, {len(SWEEP_NOTES) - len(_alone)} have no pick" + ("" if not _alone else "; PICK REFUSED (fix the pick or the line, then run this script again): " + "; ".join(f"{g}: {w}" for g, w in _alone)))
print(f"sweep leans: {len(LEAN_LOG)} games with a lean on record" + ("" if not LEAN_LOG else "; best parlay changed in " + str(sum(1 for x in LEAN_LOG if x["changed"])) + ", carries the line's own leg in " + str(sum(1 for x in LEAN_LOG if x["backed"])) + ", no agreeing slip in " + str(sum(1 for x in LEAN_LOG if not x["built"])) + ": " + "; ".join(x["gid"] + " " + x["text"] + (" (changed)" if x["changed"] else "") for x in LEAN_LOG)))
page = (open(os.path.join(HERE, "template.html")).read().replace("/*SLIPDATA*/null", json.dumps(SLIP_DATA, separators=(",", ":"))).replace("/*LIVEJS*/", LIVE.LIVE_JS).replace("/*BOOKSJS*/", BOOKS.BOOKS_JS).replace("/*BOOKSCSS*/", BOOKS.BOOKS_CSS).replace("<!--BOOKSHTML-->", BOOKS.panel_html("bslipBooksPanel")).replace("/*LIVECSS*/", LIVE.LIVE_CSS)
        .replace("{{NAV}}", '<a href="https://claude.ai/artifact/FQVqm3BhG4BfMPd63tRQRa" class="tool">Parlay Builder →</a> <!--bs:trl--><a href="#summary">Slate</a> ' + " ".join(nav)).replace("{{CARDS}}", summary + "\n" + "\n".join(cards))
        .replace("{{LOGO}}", LOGO).replace("{{BANNER}}", BANNER).replace("{{WEEK}}", str(WEEK)).replace("{{STAMP}}", stamp).replace("{{ARCHIVE}}", ARCHIVE).replace("{{DESC}}", f"Model projections, matchup colors and the best FanDuel leg per player, from the Fantasy Projection Model 2026. Page built {stamp} CT from the live sheet: projections, per-game defense ranks (season and last 3 weeks), FanDuel lines and the kickoff-hour forecast."))
SWEEPCARD_JS = SWEEPCARD_JS.replace("__HMSET__", __import__("helmets").SET)
page = (page.replace("</body>", SWEEPCARD_JS + "</body>", 1) if "</body>" in page else page + SWEEPCARD_JS)   # owner 11/10: Sweep says share cards
try:   # alpha plan step 5 (11/16): each game card says how many posted slips have a leg in that game and links to them
    import social as _SOCB; _sj = _SOCB.cards_js(WEEK)
    page = (page.replace("</body>", _sj + "</body>", 1) if "</body>" in page else page + _sj)
except Exception as _e: print("note: Social counts on game cards skipped:", _e)
try: json.dump({"week": int(WEEK), "js": SWEEPCARD_JS, "btn": SWEEP_BTNS, "lines": VOICE_SHOWN}, open(os.path.join(OUT, "sweepcards.json"), "w"))   # for build_today.py: the home cards show the same Sweep says line (12/4: with the forecast clause - "lines")
except Exception as _e: print("note: sweepcards.json not written:", _e)
out = os.path.join(OUT, "matchup-boards.html"); open(out, "w").write(page)
print(f"best-parlay risk gate: {len(BP_RISK_OUT)} legs passed over (Some/High risk or near-zero)")
_bpz = sorted(set(BP_ZONE_OUT), key=str)
print(f"best-parlay side-of-the-ending tag: {len(BP_SIDE_TAG)} legs at least Some risk (the builder's Losing side / Blowout script)")
print(f"sweep says weather: forecast added to {len(set(VOICE_WX_ADDED))} line(s) {sorted(set(VOICE_WX_ADDED))}; over lean set aside in {len(set(VOICE_WX_OVER))} {sorted(set(VOICE_WX_OVER))}")
print(f"best-parlay weather: {len(BP_WX_OUT)} passing / receiving legs and Overs passed over in {len({x[0] for x in BP_WX_OUT})} open-air games with a HIGH forecast")
print(f"best-parlay zone check (builder's chance): {len(_bpz)} legs passed over" + (": " + "; ".join(f"{p} {m} {ln:g}+ {int(o):+d}" for p, m, ln, o in _bpz[:8]) if _bpz else ""))
print(f"wrote {out}: {len(cards)} games, {len(page)//1024} KB, week {WEEK}")
