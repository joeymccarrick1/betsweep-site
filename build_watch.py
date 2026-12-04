#!/usr/bin/env python3
"""build_watch.py - /watch/ WATCHLIST (12/4, brief #16 "Accounts and personalization": the gap "Watchlists").

The players a reader stars on their pages (the ☆ on /player/<slug>/, saved on this device only as bs_favp - never synced, the owner's
rule) on one page with this week's props: for each player his game and kickoff, then his main line in each market (the rung FanDuel
prices nearest -115), FanDuel's price, the model's chance and its edge, with a + that puts the leg in the slip. Everything is read in
the browser from the files the site already publishes - the Parlay Builder's data (through /b/ask.json, as Ask does) - so the page is
the same for everyone and holds no reader's data. risk.js marks a ruled-out player and a price that moved (data-rk / data-k), as it
does on every other page. Under a row, how its main line or projection moved since the week's first build (data/projtrail-w<W>.json,
projtrail.py), once that file has two different points.

Writes out/watch.html. Prints "wrote out/watch.html".
"""
import os, html
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
E = html.escape
CSS = """
.wl{max-width:860px;margin:16px auto 40px}
.wl h1{font-family:var(--display);font-size:30px;margin:0 0 4px;letter-spacing:.02em} .wl p.m{color:var(--mute);margin:0 0 14px;line-height:1.5}
.wl a{color:var(--ink)}
.wl .card{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 12px;overflow:hidden}
.wl .hd{display:flex;align-items:center;gap:10px;padding:12px 14px;border-bottom:1px solid var(--line)}
.wl .hd .nm{font-weight:800;font-size:17px;text-decoration:none} .wl .hd small{color:var(--mute);font-size:12.5px;display:block;margin-top:2px}
.wl .hd .x{margin-left:auto;font:inherit;font-size:20px;line-height:1;background:none;border:1px solid var(--line);border-radius:8px;min-width:40px;min-height:40px;color:var(--ink);cursor:pointer}
.wl ul{list-style:none;margin:0;padding:0}
.wl li{display:grid;grid-template-columns:minmax(0,1fr) auto auto auto 44px;gap:4px 12px;align-items:center;padding:9px 14px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
.wl li:last-child{border-bottom:0} .wl li .mk{font-weight:600;min-width:0} .wl li .mk small.mv{display:block;font-weight:500;font-size:12px;color:var(--mute);margin-top:2px} .wl li .px{font-family:var(--display);font-weight:700;font-size:17px}
.wl li .pc{color:var(--mute);font-size:13px} .wl li .ed{font-size:13px;font-weight:700} .wl li .ed.up{color:var(--good)} .wl li .ed.dn{color:var(--bad)}
.wl li .add{font:inherit;font-weight:800;font-size:18px;min-width:40px;min-height:40px;border-radius:8px;border:1.5px solid var(--red);background:none;color:var(--ink);cursor:pointer}
.wl li .add.in{background:var(--red);border-color:var(--red);color:#fff} .wl li .add[disabled]{opacity:.45;cursor:default}
.wl .none{padding:12px 14px;color:var(--mute);margin:0}
.wl .empty{background:var(--card);border:1px dashed var(--line);border-radius:12px;padding:18px 16px;line-height:1.5}
.wl .empty a.go{display:inline-flex;align-items:center;min-height:40px;margin-top:8px;padding:0 14px;border-radius:8px;background:var(--red);color:#fff;font-weight:700;text-decoration:none}
@media (max-width:520px){ .wl li{grid-template-columns:minmax(0,1fr) auto auto 44px} .wl li .pc{display:none} }
"""
JS = r"""
(function(){
  var KEY = 'bs_favp', root = document.getElementById('wl'); if(!root) return;
  var E = function(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); };
  function favs(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function put(a){ try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(e){} }
  var ORDER = ['Passing Yards', 'Passing TDs', 'Rushing Yards', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Anytime TD', 'Longest Reception'];
  var SHORT = {'Passing Yards': 'pass yds', 'Passing TDs': 'pass TDs', 'Rushing Yards': 'rush yds', 'Rush + Rec Yards': 'rush + rec yds', 'Receiving Yards': 'rec yds', 'Receptions': 'catches', 'Longest Reception': 'longest catch'};
  var D = null, W = 0, TR = null;
  function lt(v){ return v == null ? '-' : (Math.round(v) === v ? v + '+' : v + '+'); }
  function when(t){ try { return new Date(t * 60000).toLocaleString('en-US', {weekday: 'short', hour: 'numeric', timeZone: 'America/Chicago'}).replace(',', ''); } catch(e){ return ''; } }
  function moved(k){ var a = TR && TR[k]; if(!a || a.length < 2) return ''; var f = a[0], l = a[a.length - 1], b = [];
    if(f[1] !== l[1]) b.push('main line ' + lt(f[1]) + ' → ' + lt(l[1])); else if(f[2] !== l[2]) b.push('FanDuel ' + am(f[2]) + ' → ' + am(l[2]));
    if(f[3] != null && l[3] != null && Math.abs(f[3] - l[3]) >= 0.1) b.push('projection ' + f[3] + ' → ' + l[3]);
    return b.length ? 'since ' + when(f[0]) + ': ' + b.join(', ') : ''; }
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  function key(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }
  function slip(){ try { var a = JSON.parse(localStorage.getItem('bs_slipk_w' + W) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function started(g){ return !!(g && g.ko && Date.now() >= g.ko); }
  function rung(l){ return l.m === 'Anytime TD' ? 'anytime TD' : (Math.round(l.ln) === l.ln ? l.ln + '+ ' : 'over ' + l.ln + ' ') + (SHORT[l.m] || l.m.toLowerCase()); }
  function empty(){ root.innerHTML = '<div class="empty"><b>Your watchlist is empty.</b><br>Star a player on his page (the ☆ by his name) and he shows up here with this week\'s lines, FanDuel\'s price and the model\'s chance. Saved on this device.<br><a class="go" href="/player/">Find a player</a></div>'; }
  function draw(){
    var F = favs(); if(!F.length){ empty(); return; }
    var games = {}; (D.games || []).forEach(function(g){ games[g.gid] = g; });
    var inSlip = {}; slip().forEach(function(k){ inSlip[k] = 1; });
    root.innerHTML = F.map(function(f){
      var L = (D.legs || []).filter(function(l){ return !l.gl && l.pl === f.n && !/^Under /.test(l.m) && ORDER.indexOf(l.m) >= 0 && l.o != null; });
      var g = L.length ? games[L[0].g] : null, opp = L.length ? L[0].opp : '';
      var sub = g ? (L[0].tm === g.home ? 'vs ' : '@ ') + E(opp) + ' · ' + E(g.kick || '') + (started(g) ? ' · kicked off' : '') : 'No props on this week\'s board';
      var rows = ORDER.map(function(m){ var x = L.filter(function(l){ return l.m === m; }); if(!x.length) return '';
        var b = x.reduce(function(p, l){ return Math.abs(l.o + 115) < Math.abs(p.o + 115) ? l : p; }), k = key(b), on = !!inSlip[k], e = Math.round((b.e || 0) * 1000) / 10;
        var mv = moved(b.pl + '|' + b.m);
        return '<li data-rk="' + E(b.pl + '|' + b.m) + '"><span class="mk" data-rkn>' + E(rung(b)) + (mv ? '<small class="mv">' + E(mv) + '</small>' : '') + '</span><span class="px">' + am(b.o) + '</span><span class="pc">model ' + Math.round(b.p * 100) + '%</span>'
          + '<span class="ed ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</span><button type="button" class="add' + (on ? ' in' : '') + '" data-k="' + E(k) + '" aria-pressed="' + on + '" aria-label="' + (on ? 'In your slip: ' : 'Add to slip: ') + E(b.pl + ' ' + rung(b)) + '"' + (started(g) ? ' disabled' : '') + '>' + (on ? '✓' : '+') + '</button></li>'; }).join('');
      return '<section class="card" data-s="' + E(f.s) + '"><div class="hd"><div><a class="nm" href="/player/' + encodeURIComponent(f.s) + '/">' + E(f.n) + '</a> <small>' + E(f.t || '') + ' · ' + sub + '</small></div>'
        + '<button type="button" class="x" data-x="' + E(f.s) + '" aria-label="Take ' + E(f.n) + ' off your watchlist">★</button></div>'
        + (rows ? '<ul>' + rows + '</ul>' : '<p class="none">Nothing to show this week: no FanDuel line on him yet (a bye, an injury or a late post).</p>') + '</section>'; }).join('');
  }
  root.addEventListener('click', function(ev){
    var x = ev.target.closest('button.x'); if(x){ put(favs().filter(function(f){ return f.s !== x.getAttribute('data-x'); })); draw(); return; }
    var b = ev.target.closest('button.add'); if(!b || b.disabled) return;
    var k = b.getAttribute('data-k'), a = slip(), i = a.indexOf(k);
    if(i >= 0) a.splice(i, 1); else { if(window.BSRisk && BSRisk.blockAdd && BSRisk.blockAdd(k.split('|')[0], k.split('|')[1])) return; a.push(k); }
    var v = JSON.stringify(a); try { localStorage.setItem('bs_slipk_w' + W, v); } catch(e){ return; }
    try { window.dispatchEvent(new StorageEvent('storage', {key: 'bs_slipk_w' + W, newValue: v})); } catch(e){}
    draw();
  });
  window.addEventListener('storage', function(e){ if(D && (e.key === KEY || e.key === 'bs_slipk_w' + W)) draw(); });
  if(!favs().length){ empty(); return; }
  root.innerHTML = '<p class="none">Loading this week\'s lines…</p>';
  fetch('/b/ask.json', {cache: 'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.json(); })
    .then(function(j){ return fetch(j.src).then(function(r){ if(!r.ok) throw 0; return r.text(); }); })
    .then(function(js){ var s = js.indexOf('{'), e = js.lastIndexOf('}'); D = JSON.parse(js.slice(s, e + 1)); W = D.week; draw();
      // 12/4: how each main line moved this week (projtrail.py) - drawn again when it lands; without it the rows simply have no "since" line
      fetch('/data/projtrail-w' + W + '.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(t){ if(t && t.k){ TR = t.k; draw(); } }).catch(function(){}); })
    .catch(function(){ root.innerHTML = '<p class="none">This week\'s board could not be loaded - try again in a minute.</p>'; });
})();
"""
def head(title, desc):
    link, base = __import__("account")._base_css()
    return f"<title>{E(title)}</title>\n<meta name=\"description\" content=\"{E(desc)}\">\n<meta name=\"robots\" content=\"noindex\">\n{link}\n<style>{base}{CSS}</style>\n"
page = (head("Watchlist · BetSweep", "Your starred players with this week's lines: FanDuel's price, the model's chance and its edge, one tap to the slip.")
        + '<div class="wl"><h1>Watchlist</h1><p class="m">Your starred players with this week\'s main lines: FanDuel\'s price, the model\'s chance and its edge. '
          'Tap + to put a leg in your slip. Saved on this device; star or unstar a player on his page.</p><div id="wl"></div>'
          '<p class="m" style="font-size:12.5px;margin-top:14px">Main line = the rung FanDuel prices nearest -115 in each market. Information, not betting advice.</p></div>'
        + f"<script>{JS}</script>")
open(os.path.join(OUT, "watch.html"), "w").write(page)
print("wrote out/watch.html")
