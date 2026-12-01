"""sweat.py - FanDuel-style live tracking on posted slips (owner 11/30 8:18 PM, with a screenshot of his FanDuel My Bets: "On posted
betslips and what not, can we live track how it's looking like on fanduel?").

Any page that lists a posted slip's legs as <li data-sk="Player|Market|N" data-g="AWY-HOM"> gets, once that leg's game has kicked off:
a bar under the leg with the player's number so far in a bubble and the line as a tick (43 ... 70), a green check when it is hit, a red
cross when it can no longer hit, and one line per game above the legs: LIVE, the score and the clock (or FINAL).
The browser reads ESPN's public scoreboard and box score itself (the same two calls the Live page makes), every 30 seconds while a
game is on and the page is in view; nothing runs before kickoff or on a page with no such legs. Used by the promo pages (/b/wN-S,
shortlinks.promo_page) and the home page's Daily Sweep and promoted-bet cards (home.promo_card).

Keys are the builder's: "Bucky Irving|Rushing Yards|60" (60+), "Bucky Irving|Anytime TD|1", "Chuba Hubbard or Tetairoa McMillan|Either TD|1",
"Baker Mayfield|Under Passing Yards|203.5", "CAR +4.5|Spread|5", "Under 45.5|Total|46", "Carolina Panthers|Moneyline|1".
"""

SWEAT_CSS = r"""
.swg{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 8px;padding:7px 10px;border-radius:10px;background:color-mix(in srgb,var(--red,#d7332a) 10%,transparent);font-size:13px;font-weight:600;color:var(--ink)}
.swg i{font-style:normal;font-family:var(--display,'Barlow Condensed',sans-serif);font-weight:800;font-size:11px;letter-spacing:.1em;color:#fff;background:var(--red,#d7332a);border-radius:4px;padding:1px 6px}
.swg.fin{background:color-mix(in srgb,var(--ink) 6%,transparent)} .swg.fin i{background:var(--mute,#888)}
.swg b{font-family:var(--display,'Barlow Condensed',sans-serif);font-weight:800;font-size:17px;letter-spacing:.02em;font-variant-numeric:tabular-nums} .swg small{color:var(--mute);font-weight:500;margin-left:auto}
li[data-sk] .sw{display:block;grid-column:1/-1;margin:8px 2px 2px;position:relative;height:28px;float:none;width:auto}
li[data-sk] .sw > i{position:absolute;display:block;margin:0;font-style:normal}
li[data-sk] .sw > i.tr{left:0;right:0;top:11px;height:5px;border-radius:3px;background:color-mix(in srgb,var(--ink) 16%,transparent)}
li[data-sk] .sw > i.go{top:11px;height:5px;border-radius:3px;background:#2fbf6a;right:0}
li[data-sk] .sw > i.fl{left:0;top:11px;height:5px;border-radius:3px;background:color-mix(in srgb,var(--ink) 45%,transparent)}
li[data-sk] .sw > i.bb{top:2px;transform:translateX(-50%);min-width:26px;padding:1px 7px;border-radius:99px;border:2px solid color-mix(in srgb,var(--ink) 35%,transparent);background:var(--card,var(--bg,#fff));font:700 12.5px/17px var(--display,'Barlow Condensed',sans-serif);text-align:center;color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap}
li[data-sk] .sw > i.tk{top:19px;transform:translateX(-50%);font-size:10.5px;line-height:12px;color:var(--mute);font-variant-numeric:tabular-nums;padding-top:4px}
li[data-sk] .sw.txt{position:static;height:auto;font-size:12.5px;color:var(--mute);margin-top:6px}
li[data-sk].swhit .sw > i.bb{border-color:#2fbf6a;color:#1d9a52} li[data-sk].swhit .sw > i.fl{background:#2fbf6a}
li[data-sk].swdead .sw > i.bb{border-color:var(--bad,#d7332a);color:var(--bad,#d7332a)} li[data-sk].swdead .sw > i.fl{background:var(--bad,#d7332a)}
li[data-sk] .swm{display:inline-flex;align-items:center;justify-content:center;width:17px;height:17px;border-radius:50%;margin-right:6px;font-size:10.5px;font-weight:800;font-style:normal;vertical-align:1px;border:2px solid color-mix(in srgb,var(--ink) 30%,transparent);color:transparent;line-height:1}
li[data-sk].swhit .swm{border-color:#2fbf6a;color:#2fbf6a;background:color-mix(in srgb,#2fbf6a 14%,transparent)} li[data-sk].swdead .swm{border-color:var(--bad,#d7332a);color:var(--bad,#d7332a)}
li[data-sk].swdead > b{text-decoration:line-through;text-decoration-color:color-mix(in srgb,var(--bad,#d7332a) 60%,transparent)}
"""

SWEAT_JS = r"""<script>(function(){ function start(){
  if(window.__bsSweat) return; window.__bsSweat = 1;
  var lis = [].slice.call(document.querySelectorAll('li[data-sk][data-g]')); if(!lis.length || !window.fetch) return;
  var ESPN = {WSH: 'WAS', LAR: 'LA'}; function ab(x){ return ESPN[x] || x; }
  function norm(n){ return String(n || '').toLowerCase().replace(/\./g, '').replace(/\s+(jr|sr|ii|iii|iv|v)$/, '').replace(/[^a-z ]/g, '').replace(/\s+/g, ' ').trim(); }
  function num(v){ var m = String(v == null ? '' : v).match(/-?\d+(\.\d+)?/); return m ? +m[0] : 0; }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  var L = lis.map(function(li){ var q = li.getAttribute('data-sk').split('|'); return {li: li, pl: q[0] || '', m: q[1] || '', n: +q[2] || 0, g: li.getAttribute('data-g'), ko: +li.getAttribute('data-ko') || 0}; });
  var G = {}, BOX = {}, FIRST = {}, SUM = {}, last = 0;
  var kos = L.map(function(l){ return l.ko; }).filter(Boolean);
  function soon(){ var t = Date.now(); return !kos.length || kos.some(function(k){ return t >= k - 6e5 && t <= k + 6 * 36e5; }); }
  function ymd(t){ var d = new Date(t); return d.getFullYear() + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0'); }
  function parseBox(js, gid){ try {
    (js.boxscore.players || []).forEach(function(tm){ (tm.statistics || []).forEach(function(cat){ var keys = cat.keys || cat.labels || [];
      (cat.athletes || []).forEach(function(a){ var n = norm(a.athlete && (a.athlete.displayName || a.athlete.shortName)); if(!n) return;
        var r = BOX[n] = BOX[n] || {pass: 0, ptd: 0, int: 0, cmp: 0, rush: 0, ratt: 0, rec: 0, recy: 0, long: 0, rtd: 0, ctd: 0, xtd: 0}; var S = {}; keys.forEach(function(k, i){ S[k] = a.stats[i]; });
        if(cat.name === 'passing'){ var ca = String(S['completions/passingAttempts'] != null ? S['completions/passingAttempts'] : (S['C/ATT'] || '0/0')).split('/'); r.pass = num(S.passingYards != null ? S.passingYards : S.YDS); r.ptd = num(S.passingTouchdowns != null ? S.passingTouchdowns : S.TD); r.int = num(S.interceptions != null ? S.interceptions : S.INT); r.cmp = num(ca[0]); }
        if(cat.name === 'rushing'){ r.rush = num(S.rushingYards != null ? S.rushingYards : S.YDS); r.ratt = num(S.rushingAttempts != null ? S.rushingAttempts : S.CAR); r.rtd = num(S.rushingTouchdowns != null ? S.rushingTouchdowns : S.TD); }
        if(cat.name === 'receiving'){ r.rec = num(S.receptions != null ? S.receptions : S.REC); r.recy = num(S.receivingYards != null ? S.receivingYards : S.YDS); r.long = num(S.longReception != null ? S.longReception : S.LONG); r.ctd = num(S.receivingTouchdowns != null ? S.receivingTouchdowns : S.TD); }
        if(cat.name === 'kickReturns' || cat.name === 'puntReturns'){ var tk = Object.keys(S).filter(function(k){ return /touchdown/i.test(k) || k === 'TD'; })[0]; if(tk) r[cat.name] = num(S[tk]); }
        r.xtd = (r.kickReturns || 0) + (r.puntReturns || 0);
      }); }); });
    var sp = (js.scoringPlays || []).filter(function(p){ return (p.type && /touchdown/i.test(p.type.text || '')) || /\bTD\b|touchdown/i.test(p.text || ''); });
    if(sp.length){ var m = (sp[0].text || '').match(/^([A-Z][\w.'-]+(?:\s[A-Z][\w.'-]+){0,3}?)\s+\d+\s+(?:Yd|Yard)/i); FIRST[gid] = m ? norm(m[1]) : '?'; }
    if((js.boxscore.players || []).length) SUM[gid] = 1;
  } catch(e){} }
  function td(r){ return r ? (r.rtd || 0) + (r.ctd || 0) + (r.xtd || 0) : 0; }
  var F = {'Passing Yards': 'pass', 'Passing TDs': 'ptd', 'Interceptions': 'int', 'Completions': 'cmp', 'Rushing Yards': 'rush', 'Rush Attempts': 'ratt', 'Receiving Yards': 'recy', 'Receptions': 'rec', 'Longest Reception': 'long'};
  // -> {st: 'pre'|'open'|'hit'|'dead', v: number so far, need: the line, under: bool, text: for game lines}
  function leg(l){
    var g = G[l.g]; if(!g || g.st === 'pre') return {st: 'pre'}; var fin = g.st === 'post', sa = +g.sa || 0, sb = +g.sb || 0, p = l.g.split('-');
    if(l.m === 'Spread' || l.m === 'Moneyline'){ var t = l.pl.match(/^([A-Z]{2,3})\s*([+-]\d+(?:\.\d+)?)?/), side = t ? ab(t[1]) : null;
      if(!side){ var nm = norm(l.pl); side = [g.a, g.b].filter(function(x){ return nm.indexOf(norm(g.n && g.n[x] || '')) >= 0 && g.n && g.n[x]; })[0] || null; }
      if(!side || (side !== p[0] && side !== p[1])) return {st: fin ? 'open' : 'open', text: g.a + ' ' + sa + ' - ' + sb + ' ' + g.b};
      var me = side === p[0] ? sa : sb, them = side === p[0] ? sb : sa, h = l.m === 'Moneyline' ? 0 : (t && t[2] ? +t[2] : 0), mg = me - them + h;
      return {st: fin ? (mg > 0 ? 'hit' : 'dead') : 'open', text: side + (h ? ' ' + (h > 0 ? '+' : '') + h : ' ML') + ': ' + (mg > 0 ? 'covering by ' + (+mg.toFixed(1)) : mg === 0 ? 'right on the number' : 'short by ' + (+(-mg).toFixed(1)))}; }
    if(l.m === 'Total'){ var u = /^Under/i.test(l.pl), ln = num(l.pl), tot = sa + sb;
      return {st: u ? (tot > ln ? 'dead' : fin ? 'hit' : 'open') : (tot > ln ? 'hit' : fin ? 'dead' : 'open'), v: tot, need: ln, under: u}; }
    var under = /^Under /.test(l.m), m = l.m.replace(/^Under /, ''), names = m === 'Either TD' ? l.pl.split(/\s+or\s+/) : [l.pl], rows = names.map(function(n){ return BOX[norm(n)]; }), r = rows[0], seen = rows.some(Boolean);
    if(m === 'First TD'){ var f = FIRST[l.g]; return {st: f ? (f === norm(l.pl) ? 'hit' : 'dead') : (fin && SUM[l.g] ? 'dead' : 'open')}; }
    var v, need = l.n || 1;
    if(/TD$/.test(m) && !F[m]){ v = Math.max.apply(null, rows.map(td)); need = m === 'Anytime TD' || m === 'Either TD' ? 1 : (parseInt(m, 10) || need); }
    else if(m === 'Rush + Rec Yards') v = r ? (r.rush || 0) + (r.recy || 0) : 0;
    else if(F[m]) v = r ? (r[F[m]] || 0) : 0;
    else return {st: 'open'};
    // a player with no box line yet is never called dead (not in yet / a name the box spells differently); a final with his line is
    if(under) return {st: v > need ? 'dead' : (fin && seen ? 'hit' : 'open'), v: v, need: need, under: true};
    need = Math.ceil(need);
    return {st: v >= need ? 'hit' : (fin && seen ? 'dead' : 'open'), v: v, need: need};
  }
  function bar(s){
    if(s.text) return '<span class="sw txt">' + esc(s.text) + '</span>';
    if(s.v == null) return '';
    var top = Math.max(s.need * 1.25, s.v, 1), x = Math.min(100, s.v / top * 100), t = Math.min(100, s.need / top * 100);
    return '<span class="sw"><i class="tr"></i>' + (s.under ? '<i class="go" style="left:0;right:' + (100 - t) + '%"></i>' : '<i class="go" style="left:' + t + '%"></i>') +
      '<i class="fl" style="width:' + x + '%"></i><i class="bb" style="left:' + Math.max(6, Math.min(94, x)) + '%">' + esc(+(+s.v).toFixed(1)) + '</i><i class="tk" style="left:' + t + '%">' + esc((s.under ? 'u' : '') + s.need) + '</i></span>'; }
  function head(gid){ var g = G[gid]; if(!g || g.st === 'pre') return ''; var p = gid.split('-');
    return '<div class="swg' + (g.st === 'post' ? ' fin' : '') + '" data-swg="' + esc(gid) + '"><i>' + (g.st === 'post' ? 'FINAL' : 'LIVE') + '</i><b>' + esc(p[0] + ' ' + (g.sa || 0) + ' - ' + (g.sb || 0) + ' ' + p[1]) + '</b><small>' + esc(g.st === 'post' ? 'Final' : (g.det || '')) + '</small></div>'; }
  function paint(){
    L.forEach(function(l){ var s = leg(l), li = l.li; li.classList.toggle('swhit', s.st === 'hit'); li.classList.toggle('swdead', s.st === 'dead');
      var old = li.querySelector(':scope > .sw'); if(old) old.remove(); var mk = li.querySelector('.swm'), nb = li.querySelector(':scope > b') || li;
      if(s.st === 'pre'){ if(mk) mk.remove(); return; }
      if(!mk){ mk = document.createElement('i'); mk.className = 'swm'; nb.insertBefore(mk, nb.firstChild); } mk.textContent = s.st === 'hit' ? '✓' : s.st === 'dead' ? '✕' : '';
      var h = bar(s); if(h) li.insertAdjacentHTML('beforeend', h); });
    // one status line per game, above the list it belongs to
    var lists = []; L.forEach(function(l){ var ul = l.li.parentNode; if(lists.indexOf(ul) < 0) lists.push(ul); });
    lists.forEach(function(ul){ [].slice.call(ul.parentNode.querySelectorAll(':scope > .swg')).forEach(function(x){ x.remove(); });
      var gs = []; L.forEach(function(l){ if(l.li.parentNode === ul && gs.indexOf(l.g) < 0) gs.push(l.g); });
      var html = gs.slice(0, 4).map(head).join(''); if(html) ul.insertAdjacentHTML('beforebegin', html); });
    var pill = document.querySelector('.bl .hd .st'), sts = Object.keys(G).map(function(k){ return G[k].st; });
    if(pill && sts.length && !/Cashed|Missed/.test(pill.textContent)){ var dead = L.some(function(l){ return l.li.classList.contains('swdead'); }), all = L.every(function(l){ return l.li.classList.contains('swhit'); });
      pill.textContent = dead ? 'Busted' : all ? 'Cashed' : sts.indexOf('in') >= 0 ? 'Live' : sts.every(function(x){ return x === 'post'; }) ? 'Final' : pill.textContent; }
  }
  function read(){
    if(document.hidden || !soon()) return; last = Date.now();
    var gs = []; L.forEach(function(l){ if(gs.indexOf(l.g) < 0) gs.push(l.g); });
    var t0 = kos.length ? Math.min.apply(null, kos) : Date.now(), t1 = kos.length ? Math.max.apply(null, kos) : Date.now();
    fetch('https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=' + ymd(t0 - 864e5) + '-' + ymd(t1 + 864e5), {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(js){
      if(!js) return; (js.events || []).forEach(function(ev){ var c = (ev.competitions || [])[0]; if(!c) return; var by = {}, nm = {};
        (c.competitors || []).forEach(function(x){ var a = ab(x.team && x.team.abbreviation); by[a] = x.score; nm[a] = x.team && x.team.displayName; });
        gs.forEach(function(gid){ var p = gid.split('-'); if(!(p[0] in by) || !(p[1] in by)) return; var st = ev.status || c.status || {}, ty = st.type || {};
          G[gid] = {eid: ev.id, st: ty.state || 'pre', a: p[0], b: p[1], sa: by[p[0]], sb: by[p[1]], det: ty.shortDetail || '', n: nm}; }); });
      var on = gs.filter(function(gid){ return G[gid] && G[gid].st !== 'pre' && !(G[gid].st === 'post' && SUM[gid] === 2); });
      return Promise.all(on.map(function(gid){ return fetch('https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=' + G[gid].eid, {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; })
        .then(function(s){ if(s){ parseBox(s, gid); if(G[gid].st === 'post' && SUM[gid]) SUM[gid] = 2; } }).catch(function(){}); }));
    }).then(paint, paint);
  }
  read(); setInterval(function(){ if(Date.now() - last >= 29e3) read(); }, 5e3);
  document.addEventListener('visibilitychange', function(){ if(!document.hidden && Date.now() - last > 8e3) read(); });
} if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start(); })();</script>"""


def block():
    """CSS + script, once per page"""
    return "<style>" + SWEAT_CSS + "</style>" + SWEAT_JS
