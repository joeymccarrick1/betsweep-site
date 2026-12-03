#!/usr/bin/env python3
"""build_scripts.py - /scripts/ GAME SCRIPT EXPLORER (12/3, brief #10: "a page of its own showing volume by script").

The model already plays every game out four ways (the builder's game "probs": away team by 10+, close and low scoring, shootout, home
team by 10+) and prices every leg in each of them (the builder leg's "sc": its chance under each ending). This page puts that in one
place: pick a game, see how likely each ending is, then pick an ending and see which legs it lifts and which it sinks against their
overall chance - the owner's 11/8 "upset script" idea (rank legs by the model's per-ending chances, not the overall %), for every game.
Nothing new is computed: every number is the builder's own.

Reads out/builder_data.json and out/players/slugs.json. Writes out/scripts.html. Prints "wrote out/scripts.html: G games, L legs".
"""
import os, json, html
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
E = html.escape
B = json.load(open(os.path.join(OUT, "builder_data.json"), encoding="utf-8"))
try: SLUG = json.load(open(os.path.join(OUT, "players", "slugs.json"), encoding="utf-8"))
except Exception: SLUG = {}
W = B.get("week")
SKIP = {"First TD", "2+ TD", "3+ TD"}           # long shots: their per-ending chances are tiny either way
games = []
for g in sorted(B.get("games", []), key=lambda g: g.get("ko") or 0):
    pr = g.get("probs")
    if isinstance(pr, str):
        try: pr = json.loads(pr)
        except Exception: pr = None
    if not pr or len(pr) != 4: continue
    games.append({"g": g["gid"], "a": g["a"], "b": g["b"], "na": g.get("na") or g["a"], "nb": g.get("nb") or g["b"], "pr": [round(float(x), 1) for x in pr],
                  "most": g.get("most") or "", "kick": g.get("kick") or "", "ko": g.get("ko") or 0, "pa": g.get("pa"), "pb": g.get("pb")})
G = {g["g"] for g in games}
legs = []
for l in B.get("legs", []):
    sc, p, o = l.get("sc"), l.get("p"), l.get("o")
    if l.get("g") not in G or not sc or len(sc) != 4 or p is None or o is None or l.get("m") in SKIP: continue
    if not (0.04 <= p <= 0.96): continue
    if max(abs(x - p) for x in sc) < 0.03: continue   # no ending moves it 3 points: it can never make either list
    legs.append([l["g"], l["pl"], l.get("tm") or "", l["m"], l.get("ln"), o, round(p, 2), [round(x, 2) for x in sc], ((l.get("gl") or {}).get("side") or "GL") if l.get("gl") else 0, SLUG.get(l["pl"], "")])
DATA = json.dumps({"week": W, "games": games, "legs": legs}, separators=(",", ":"))

CSS = """
.sx{max-width:1100px;margin:16px auto 40px}
.sx h1{font-family:var(--display);font-size:30px;margin:0 0 4px;letter-spacing:.02em} .sx p.m{color:var(--mute);margin:0 0 12px;line-height:1.5;max-width:860px}
.sx a{color:var(--ink)}
.sx .gch{display:flex;gap:6px;overflow-x:auto;padding:2px 0 10px;scrollbar-width:none} .sx .gch::-webkit-scrollbar{display:none}
.sx .gch button{flex:0 0 auto;font:inherit;font-size:13px;font-weight:700;padding:9px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;min-height:40px}
.sx .gch button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.sx section{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 14px;overflow:hidden}
.sx h2{margin:0;padding:12px 14px;border-bottom:1px solid var(--line);font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:15px;display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
.sx h2 small{font-family:var(--body);font-weight:400;letter-spacing:0;text-transform:none;color:var(--mute);font-size:12.5px}
.sx .ends{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:12px 14px} @media (max-width:640px){.sx .ends{grid-template-columns:repeat(2,minmax(0,1fr))}}
.sx .end{font:inherit;text-align:left;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);padding:10px 12px;cursor:pointer;min-height:64px;position:relative;overflow:hidden}
.sx .end b{display:block;font-family:var(--display);font-size:26px;line-height:1.05} .sx .end span{display:block;font-size:12.5px;color:var(--mute);margin-top:2px}
.sx .end i{position:absolute;left:0;bottom:0;height:4px;background:var(--red)} .sx .end.on{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.sx .end.most span:after{content:" · likeliest"}
.sx .meta{padding:0 14px 12px;color:var(--mute);font-size:13px}
.sx .two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px} @media (max-width:820px){.sx .two{grid-template-columns:minmax(0,1fr)}}
.sx ol{list-style:none;margin:0;padding:0}
.sx li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;padding:10px 14px;border-bottom:1px solid var(--line)} .sx li:last-child{border-bottom:0}
.sx li .w{font-weight:700;min-width:0;overflow:hidden;text-overflow:ellipsis} .sx li .w small{font-weight:400;color:var(--mute)}
.sx li .px{color:var(--mute);font-size:12.5px;font-variant-numeric:tabular-nums}
.sx li .d{font-family:var(--display);font-weight:700;font-size:18px;text-align:right;font-variant-numeric:tabular-nums} .sx li .d.up{color:var(--good)} .sx li .d.dn{color:var(--bad)}
.sx li .r{text-align:right;color:var(--mute);font-size:12.5px;font-variant-numeric:tabular-nums}
.sx .ctl{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px;border-bottom:1px solid var(--line)}
.sx .ctl button{font:inherit;font-size:12.5px;font-weight:700;padding:7px 11px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}
.sx .ctl button.on{background:var(--red);border-color:var(--red);color:#fff}
.sx .none{padding:12px 14px;color:var(--mute);margin:0}
"""
def head(title, desc):
    link, base = __import__("account")._base_css()
    return f"<title>{E(title)}</title>\n<meta name=\"description\" content=\"{E(desc)}\">\n{link}\n<style>{base}{CSS}</style>\n"

JS = r"""
(function(){
  var D = window.__SX, E = function(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); };
  var gi = 0, ei = -1, kind = 'props';
  var q = (location.hash || '').slice(1).split('/'); D.games.forEach(function(g, i){ if(g.g === q[0]) gi = i; });
  function endName(g, i){ return [g.na + ' by 10+', 'Close, low scoring', 'Shootout', g.nb + ' by 10+'][i]; }
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  function legName(l){ var m = l[3], ln = l[4];
    if(l[8]) return E(l[1]);
    var under = /^Under /.test(m), base = m.replace(/^Under /, '');
    var rung = ln == null ? '' : (under ? 'under ' + ln : (base === 'Anytime TD' ? 'anytime TD' : (Math.round(ln) === ln ? ln + '+' : 'over ' + ln)));
    return (l[9] ? '<a href="/player/' + E(l[9]) + '/">' + E(l[1]) + '</a>' : E(l[1])) + ' <small>' + E(l[2]) + '</small> · ' + E(base === 'Anytime TD' ? '' : base.toLowerCase()) + ' ' + E(rung); }
  function row(l, i){ var d = l[7][i] - l[6], cls = d >= 0 ? 'up' : 'dn';
    return '<li><span class="w">' + legName(l) + '</span><span class="d ' + cls + '">' + Math.round(l[7][i] * 100) + '%</span>' +
      '<span class="px">FanDuel ' + am(l[5]) + ' · ' + Math.round(l[6] * 100) + '% overall</span><span class="r">' + (d >= 0 ? '+' : '') + Math.round(d * 100) + ' pts</span></li>'; }
  function draw(){
    var g = D.games[gi]; if(!g) return;
    [].forEach.call(document.querySelectorAll('#sxg button'), function(b, i){ b.classList.toggle('on', i === gi); });
    var top = g.pr.indexOf(Math.max.apply(null, g.pr)); if(ei < 0) ei = top;
    document.getElementById('sxe').innerHTML = g.pr.map(function(p, i){ return '<button type="button" class="end' + (i === ei ? ' on' : '') + (i === top ? ' most' : '') + '" data-i="' + i + '" aria-pressed="' + (i === ei) + '"><b>' + Math.round(p) + '%</b><span>' + E(endName(g, i)) + '</span><i style="width:' + Math.round(p) + '%"></i></button>'; }).join('');
    document.getElementById('sxm').innerHTML = E(g.na + ' at ' + g.nb + ' · ' + g.kick) + (g.pa != null ? ' · model score ' + E(g.a) + ' ' + g.pa + ', ' + E(g.b) + ' ' + g.pb : '') + ' · <a href="/build/?g=' + E(g.g) + '">Parlay Builder</a> · <a href="/dossier/' + E(g.g) + '/">Game preview</a>';
    var L = D.legs.filter(function(l){ return l[0] === g.g && (kind === 'lines' ? l[8] : !l[8]); });
    // one row per player and market (or per game-line market and side): a ladder's rungs would otherwise fill the list with one player
    var by = function(s){ var seen = {}; return L.slice().sort(function(x, y){ return s * ((y[7][ei] - y[6]) - (x[7][ei] - x[6])); })
      .filter(function(l){ var k = l[8] ? l[3].replace(/^Under /, '') + '|' + l[8] : l[1] + '|' + l[3]; if(seen[k]) return false; seen[k] = 1; return true; }); };
    var up = by(1).filter(function(l){ return l[7][ei] - l[6] >= 0.03; }).slice(0, 12), dn = by(-1).filter(function(l){ return l[7][ei] - l[6] <= -0.03; }).slice(0, 12);
    var nm = E(endName(g, ei));
    document.getElementById('sxu').innerHTML = '<h2>Lifted by this ending <small>' + nm + ': chance in this ending, against the overall %</small></h2>' + (up.length ? '<ol>' + up.map(function(l){ return row(l, ei); }).join('') + '</ol>' : '<p class="none">No leg gains 3 points or more in this ending.</p>');
    document.getElementById('sxd').innerHTML = '<h2>Sunk by this ending <small>' + nm + '</small></h2>' + (dn.length ? '<ol>' + dn.map(function(l){ return row(l, ei); }).join('') + '</ol>' : '<p class="none">No leg loses 3 points or more in this ending.</p>');
    try { history.replaceState(null, '', '#' + g.g); } catch(e){}
  }
  document.getElementById('sxg').innerHTML = D.games.map(function(g, i){ return '<button type="button" data-i="' + i + '">' + E(g.a) + ' · ' + E(g.b) + '</button>'; }).join('');
  document.getElementById('sxg').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if(!b) return; gi = +b.getAttribute('data-i'); ei = -1; draw(); });
  document.getElementById('sxe').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if(!b) return; ei = +b.getAttribute('data-i'); draw(); });
  document.getElementById('sxk').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if(!b) return; kind = b.getAttribute('data-k');
    [].forEach.call(document.querySelectorAll('#sxk button'), function(x){ x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); draw(); });
  draw();
})();
"""
page = (head(f"NFL game script explorer: which props each game script helps · Week {W} · BetSweep",
             f"Week {W}: how likely each game is to end in a blowout, a close low-scoring game or a shootout, and which player props and game lines each of those endings lifts or sinks, by the BetSweep model.")
        + '<div class="sx"><h1>Game Script Explorer</h1>'
        '<p class="m">The model plays every game out four ways. Pick a game, then an ending: the legs that ending lifts and the ones it sinks, '
        'each with its chance in that ending against its overall chance. Useful when you think a game goes a way the price does not expect - '
        'build the slip for that script instead of the likeliest one.</p>'
        '<div class="gch" id="sxg" role="toolbar" aria-label="Games"></div>'
        '<section><h2>How it ends <small>the model\'s four endings, tap one</small></h2><div class="ends" id="sxe"></div><p class="meta" id="sxm"></p></section>'
        '<section><div class="ctl" id="sxk"><button type="button" class="on" data-k="props" aria-pressed="true">Player props</button><button type="button" data-k="lines" aria-pressed="false">Game lines</button></div>'
        '<div class="two"><div id="sxu"></div><div id="sxd"></div></div></section>'
        f'<script>window.__SX = {DATA};</script><script>{JS}</script></div>')
open(os.path.join(OUT, "scripts.html"), "w").write(page)
print(f"wrote out/scripts.html: {len(games)} games, {len(legs)} legs")
