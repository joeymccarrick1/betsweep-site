
window.bsRide = (function(){
  var ESPN = {"nfl":"football/nfl","nba":"basketball/nba","cfb":"football/college-football","cbb":"basketball/mens-college-basketball","nhl":"hockey/nhl","mlb":"baseball/mlb","epl":"soccer/eng.1","bundesliga":"soccer/ger.1","laliga":"soccer/esp.1","seriea":"soccer/ita.1","mls":"soccer/usa.1","ligue1":"soccer/fra.1","ucl":"soccer/uefa.champions","europa":"soccer/uefa.europa","conference":"soccer/uefa.europa.conf","facup":"soccer/eng.fa","carabao":"soccer/eng.league_cup","copadelrey":"soccer/esp.copa_del_rey","dfbpokal":"soccer/ger.dfb_pokal","coppaitalia":"soccer/ita.coppa_italia"}, LONG = {"nba":3.0,"nhl":3.2,"cbb":2.6,"cfb":4.0,"mlb":3.6,"nfl":3.7}, EAB = {WSH: 'WAS', LAR: 'LA', JAC: 'JAX'}, NFL = {"Passing Yards": 0, "Passing TDs": 1, "Rushing Yards": 3, "Receptions": 5, "Receiving Yards": 6, "Longest Reception": 8};
  var UNIT = {"Passing Yards": 'passing yards', "Passing TDs": 'passing TDs', "Rushing Yards": 'rushing yards', "Receptions": 'catches', "Receiving Yards": 'receiving yards', "Longest Reception": 'on his longest catch', "Rush + Rec Yards": 'rush + rec yards',
    pts: 'points', reb: 'rebounds', ast: 'assists', fg3: 'threes', pra: 'pts + reb + ast', pr: 'pts + reb', pa: 'pts + ast', ra: 'reb + ast', g: 'goals', a: 'assists', sog: 'shots on goal', blk: 'blocks', sv: 'saves', goal: 'goals', assist: 'assists', ga: 'goals + assists', shots: 'shots', sot: 'shots on target'};
  var L = [], cb = null, GM = null, PT = null, SC = {}, BX = {}, timer = null, SIG = '', RUN = 0, SOCC = {nfl: 0, nba: 0, nhl: 0, mlb: 0, cbb: 0, cfb: 0};
  function j(u){ return fetch(u, {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; }); }
  function num(v){ var x = parseFloat(String(v == null ? '' : v).split('/')[0]); return isFinite(x) ? x : 0; }
  function nk(s){ s = String(s || ''); try { s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); } catch(e){} return s.toLowerCase().replace(/[^a-z ]/g, '').replace(/\s+(jr|sr|ii|iii|iv|v)$/, '').replace(/\s+/g, ' ').trim(); }
  function eday(t){ return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(t)).replace(/\D/g, ''); }
  function soccer(sp){ return !(sp in SOCC); }
  function nflAb(x){ x = String(x || '').toUpperCase(); return EAB[x] || x; }
  function nick(w){ var N = window.bsNick || {}, k = Object.keys(N).filter(function(x){ return w.indexOf(x) >= 0; })[0]; return (w.match(/^([A-Z]{2,3}) /) || [])[1] || (k ? N[k] : ''); }   /* "SF -10.5", "49ers ML" */
  function isLine(m){ return m === 'Moneyline' || m === 'Spread' || m === 'Total'; }
  /* the game a leg is in: {sp, a, h, ko, id} off /live-games.json, else what the leg itself says */
  function game(l){ var G = GM || [], hit = null, sp = l.sp || 'nfl';
    if(sp === 'nfl'){ var q = String(l.k || '').split('|'), B = window.bsSlip, x = null, gid = l.g ? String(l.g) : '', tm = '';
      if(!gid && B && B.leg) try { x = B.leg(l.k); gid = x && x.g ? String(x.g) : ''; } catch(e){}
      if(!gid) tm = isLine(q[1]) ? nick(q[0]) : (PT || {})[nk(q[0].split(/\s+or\s+/)[0])] || '';
      var two = gid.split('-'); G.forEach(function(g){ if(g.sp !== 'nfl') return; if(two.length === 2 ? two.indexOf(g.a) >= 0 && two.indexOf(g.h) >= 0 : tm && (g.a === tm || g.h === tm)) hit = g; });
      if(hit) return hit; var ko = +l.ko || (gid && B && B.ko ? +B.ko(gid) || 0 : 0); return two.length === 2 ? {sp: sp, a: two[0], h: two[1], ko: ko} : ko ? {sp: sp, ko: ko} : null; }
    var ids = String(l.id || '').split('|'), P = G.filter(function(g){ return g.sp === sp; }), c = [String(l.g || '')].concat(ids);
    hit = P.filter(function(g){ return g.id && c.indexOf(String(g.id)) >= 0; })[0]; if(hit) return hit;
    var up = String(l.gk || '').toUpperCase().split(/[^A-Z0-9]+/); hit = P.filter(function(g){ return up.indexOf(String(g.a).toUpperCase()) >= 0 && up.indexOf(String(g.h).toUpperCase()) >= 0; })[0]; if(hit) return hit;
    if(+l.ko){ var same = P.filter(function(g){ return Math.abs(g.ko - l.ko) < 60000; }); if(same.length === 1) return same[0]; }
    var n = [String(l.g || ''), player(l) ? (sp === 'nba' ? '' : ids[1]) : ids[0]].filter(function(x){ return /^\d{6,}$/.test(x || ''); })[0] || ''; return +l.ko ? {sp: sp, ko: +l.ko, id: n, slug: soccer(sp) ? '-' + c.join('-') + '-' : ''} : null; }
  /* a soccer game kept by its name ("26-27-prem-crystal-palace-vs-arsenal"): the one game of that competition with both clubs in it */
  function bySlug(g){ var out = null; if(g.slug) Object.keys(SC).forEach(function(k){ var o = SC[k]; if(k.indexOf(g.sp + '#') === 0 && o.hn.some(function(x){ return g.slug.indexOf('-' + x + '-') >= 0; }) && o.an.some(function(x){ return g.slug.indexOf('-' + x + '-') >= 0; })) out = o; }); return out; }
  function score(g){ return g ? bySlug(g) || (g.id && SC[g.sp + '#' + g.id]) || (g.a && (SC[g.sp + ':' + g.a + '-' + g.h] || SC[g.sp + ':' + g.h + '-' + g.a])) || null : null; }
  function names(x){ var t = x.team || {}; return [t.displayName, t.shortDisplayName, t.location, t.name].map(function(v){ return nk(v).replace(/ /g, '-'); }).filter(function(v, i, a){ return v.length > 3 && a.indexOf(v) === i; }); }
  function open(g, t){ if(!g || !g.ko || t < g.ko - 60000) return false; var s = score(g); return !(s && s.st === 'post') && t < g.ko + ((LONG[g.sp] || 2.3) + 2) * 3600e3; }
  function ask(sp, d){ return j('https://site.api.espn.com/apis/site/v2/sports/' + ESPN[sp] + '/scoreboard?dates=' + d + (sp === 'cbb' ? '&groups=50&limit=400' : sp === 'cfb' ? '&groups=80&limit=200' : '')).then(function(b){
      ((b && b.events) || []).forEach(function(ev){ var c = (ev.competitions || [])[0] || {}, st = ((c.status || ev.status || {}).type || {}), by = {}; (c.competitors || []).forEach(function(x){ by[x.homeAway] = x; }); if(!by.home || !by.away) return;
        var ab = function(x){ var a = String((x.team || {}).abbreviation || '').toUpperCase(); return sp === 'nfl' ? nflAb(a) : a; };
        var o = {id: String(ev.id), st: st.state === 'post' && st.completed === false ? 'off' : st.state, d: st.shortDetail || st.detail || '', a: ab(by.away), h: ab(by.home), as: num(by.away.score), hs: num(by.home.score), hn: names(by.home), an: names(by.away)};
        SC[sp + '#' + o.id] = o; SC[sp + ':' + o.a + '-' + o.h] = o; }); }); }
  /* one game's players: {name key or id: {stat: number}} */
  function box(sp, s){ var k = sp + '#' + s.id, c = BX[k]; if(c && c.fin) return Promise.resolve();
    return j('https://site.api.espn.com/apis/site/v2/sports/' + ESPN[sp] + '/summary?event=' + s.id).then(function(b){ if(!b) return; var P = {}, any = 0;
      if(soccer(sp)) (b.rosters || []).forEach(function(t){ (t.roster || []).forEach(function(p){ if(!p.starter && !p.subbedIn) return; var v = {}; (p.stats || []).forEach(function(x){ v[x.name] = +x.value || 0; });
          any = 1; P[nk((p.athlete || {}).displayName)] = P['#' + (p.athlete || {}).id] = {goal: v.totalGoals || 0, assist: v.goalAssists || 0, ga: (v.totalGoals || 0) + (v.goalAssists || 0), shots: v.totalShots || 0, sot: v.shotsOnTarget || 0}; }); });
      else (((b.boxscore || {}).players) || []).forEach(function(tm){ (tm.statistics || []).forEach(function(cat){ var K = cat.keys || cat.names || [], LB = cat.labels || cat.names || [];
        var col = function(ks, ls){ for(var i = 0; i < ks.length; i++) if(K.indexOf(ks[i]) >= 0) return K.indexOf(ks[i]); for(i = 0; i < ls.length; i++) if(LB.indexOf(ls[i]) >= 0) return LB.indexOf(ls[i]); return -1; };
        (cat.athletes || []).forEach(function(at){ var A = at.athlete || {}, S = at.stats || [], nm = nk(A.displayName); if(nm && sp === 'nba' && at.didNotPlay) P['#' + A.id] = P[nm] = {dnp: 1}; if(!nm || !S.length || at.didNotPlay) return; any = 1; var f = function(c0){ return c0 < 0 ? null : num(S[c0]); };
          if(sp === 'nfl'){ var r = P[nm] = P[nm] || [0, 0, 0, 0, 0, 0, 0, 0, 0], g = function(n){ return num(S[K.indexOf(n)]); };
            if(cat.name === 'passing'){ r[0] = g('passingYards'); r[1] = g('passingTouchdowns'); } if(cat.name === 'rushing'){ r[3] = g('rushingYards'); r[4] = g('rushingTouchdowns'); }
            if(cat.name === 'receiving'){ r[5] = g('receptions'); r[6] = g('receivingYards'); r[7] = g('receivingTouchdowns'); r[8] = g('longReception'); } return; }
          var o = null;
          if(sp === 'nba'){ var p = f(col([], ['PTS'])) || 0, e = f(col([], ['REB'])) || 0, a = f(col([], ['AST'])) || 0; o = {pts: p, reb: e, ast: a, fg3: num(String(S[LB.indexOf('3PT')] || '0-0').split('-')[0]), pra: p + e + a, pr: p + e, pa: p + a, ra: e + a, min: f(col([], ['MIN'])), pf: f(col([], ['PF']))}; }
          else if(sp === 'nhl' && !P['#' + A.id]){ var gl = f(col(['goals'], ['G'])), as = f(col(['assists'], ['A'])), sv = f(col(['saves'], ['SV'])); o = {g: gl, a: as, pts: gl == null || as == null ? null : gl + as, sog: f(col(['shotsTotal', 'shotsOnGoal'], ['S'])), blk: f(col(['blockedShots'], ['BS', 'BLK'])), sv: sv}; }
          if(o) P['#' + A.id] = P[nm] = o; }); }); });
      if(any) BX[k] = {p: P, fin: s.st === 'post', js: sp === 'nfl' ? b : null}; }); }
  function player(l){ var sp = l.sp || 'nfl', id = String(l.id || '').split('|'); return sp === 'nfl' ? !isLine(String(l.k || '').split('|')[1]) : sp === 'nba' ? id.length === 3 : id.length >= 4; }
  function count(v, n, fin, unit, d){ if(v == null) return fin ? {s: 'wait'} : {s: 'live', d: d, t: ''}; return v >= n ? {s: 'hit', v: v, n: n, d: d, t: v + ' ' + unit} : fin ? {s: 'miss', v: v, n: n, t: 'finished on ' + v} : {s: 'live', v: v, n: n, d: d, t: v + ' of ' + n + ' ' + unit}; }
  /* a side or a total against its number: m > 0 is ahead. sure = it cannot turn back (an over already past the total) */
  function line(m, fin, sure, d, sc){ if(fin) return {s: m > 0 ? 'hit' : m < 0 ? 'miss' : m === 0 ? 'push' : 'wait', t: sc}; return {s: m > 0 && sure ? 'hit' : 'live', d: d, up: m > 0 ? 1 : m < 0 ? -1 : 0, mg: m, t: sc}; }
  function won(x, sc){ return {s: x ? 'hit' : 'miss', t: sc}; }
  function ft(d){ return /^(FT|Full Time)$/i.test(d || ''); }   /* 90 minutes: not "AET" or "FT-Pens" */
  function judge(l){ var g = game(l), t = Date.now(), s = score(g); if(!g || !g.ko) return {s: 'pre', ko: 0};
    if(!s || s.st === 'pre' || s.st === 'off'){ if(t < g.ko || (s && s.st)) return {s: 'pre', ko: g.ko, d: s && s.st === 'off' ? s.d : ''}; return t < g.ko + ((LONG[g.sp] || 2.3) + 2) * 3600e3 ? {s: 'live', ko: g.ko, d: '', t: ''} : {s: 'wait', ko: g.ko}; }
    var r = read(l, g, s, s.st === 'post'); r.ko = g.ko; if(s.st === 'post') r.f = 1; return r; }
  function read(l, g, s, fin){ var sp = l.sp || 'nfl', sc = s.a + ' ' + s.as + ', ' + s.h + ' ' + s.hs, b = (BX[sp + '#' + s.id] || {}).p, id = String(l.id || '').split('|'), d = s.d;
    if(sp === 'nfl'){ var q = String(l.k).split('|'), m = q[1] || '', n = parseFloat(q[2]), mm = q[0].match(/([+-]?\d+(?:\.\d+)?)\s*$/);
      if(m === 'Total'){ var tt = q[0].match(/^(Over|Under)\s+(\d+(?:\.\d+)?)/i); if(!tt) return {s: 'wait'}; var sum = s.as + s.hs, ov = /^o/i.test(tt[1]), x = sum - parseFloat(tt[2]); if(!ov && x > 0) return {s: 'miss', t: sum + ' points'}; return line(ov ? x : -x, fin, ov, d, sum + ' points'); }
      if(isLine(m)){ var tm = nick(q[0]); if(tm !== s.a && tm !== s.h) return fin ? {s: 'wait'} : {s: 'live', d: d, t: sc}; var mg = tm === s.h ? s.hs - s.as : s.as - s.hs; if(m === 'Spread'){ if(!mm) return {s: 'wait'}; mg += parseFloat(mm[1]); } return line(mg, fin, false, d, sc); }
      if(m === 'First TD') return fin ? {s: 'wait'} : {s: 'live', d: d, t: ''}; if(!b) return fin ? {s: 'wait'} : {s: 'live', d: d, t: ''};
      var who = q[0].split(/\s+or\s+/), rows = who.map(function(w){ return b[nk(w)]; }).filter(Boolean); if(!rows.length){ if(fin) return {s: 'wait'}; rows = [[0, 0, 0, 0, 0, 0, 0, 0, 0]]; } var w0 = rows[0];
      if(/TD$/.test(m)){ var need = /^2/.test(m) ? 2 : /^3/.test(m) ? 3 : 1, td = m === 'Either TD' ? rows.reduce(function(a, r){ return a + r[4] + r[7]; }, 0) : w0[4] + w0[7]; return td >= need ? {s: 'hit', d: d, v: td, n: need, t: need === 1 ? 'scored' : td + ' TDs'} : fin ? {s: 'miss', t: need === 1 ? 'no TD' : 'finished on ' + td} : {s: 'live', d: d, v: td, n: need, t: need === 1 ? 'no TD yet' : td + ' of ' + need + ' TDs'}; }
      if(/^Under /.test(m)){ var iu = NFL[m.slice(6)]; if(iu == null) return {s: fin ? 'wait' : 'live', d: d, t: ''}; var vu = w0[iu], top = n - .5; return vu > top ? {s: 'miss', t: 'went over, ' + vu} : fin ? {s: 'hit', t: 'finished on ' + vu} : {s: 'live', d: d, up: 1, t: vu + ', under ' + top + ' so far'}; }
      var v = m === 'Rush + Rec Yards' ? w0[3] + w0[6] : NFL[m] != null ? w0[NFL[m]] : null; return count(v, n, fin, UNIT[m] || '', d); }
    if(player(l)){ if(!b) return fin ? {s: 'wait'} : {s: 'live', d: d, t: ''}; var p = (sp !== 'nhl' && b['#' + id[0]]) || b[nk(l.n)], st = sp === 'nba' ? id[1] : id[2], nd = sp === 'nba' ? +id[2] : /^(goal|assist|ga)$/.test(st) ? (+id[3] || 1) : +id[3];
      if(p && p.dnp) return fin ? {s: 'void', t: 'did not play'} : {s: 'live', d: d, t: ''}; if(fin && soccer(sp) && !ft(d)) return {s: 'wait'}; if(!p) return fin ? {s: 'wait'} : {s: 'live', d: d, t: ''}; return count(p[st], nd, fin, UNIT[st] || '', d); }
    if(!soccer(sp)){ var e = /([+-]?\d+(?:\.\d+)?)\s*$/.exec(l.n || ''), y = e ? parseFloat(e[1]) : null, k = id[1], z = k === 'hm' ? s.hs - s.as : k === 'am' ? s.as - s.hs : y == null ? null : k === 'hs' ? s.hs + y - s.as : k === 'as' ? s.as + y - s.hs : k === 'o' ? s.hs + s.as - y : k === 'u' ? y - s.hs - s.as : null;
      if(z == null) return fin ? {s: 'wait'} : {s: 'live', d: d, t: sc}; if(k === 'u' && z < 0) return {s: 'miss', t: sc}; return line(z, fin, k === 'o', d, sc); }
    var lab = id.slice(1).join('|'), gs = s.hs + s.as, dh = s.hs - s.as, is = function(w){ return lab === s.h + w || (g.h && lab === g.h + w) ? 1 : lab === s.a + w || (g.a && lab === g.a + w) ? -1 : 0; }, sd = is(' to win'), dc = is(' or draw');
    if(fin) return !ft(d) ? {s: 'wait'} : lab === 'Draw' ? won(!dh, sc) : lab === 'Both teams to score' ? won(s.hs && s.as, sc) : lab === 'Over 1.5 goals' ? won(gs > 1, sc) : sd ? won(sd * dh > 0, sc) : dc ? won(dc * dh >= 0, sc) : {s: 'wait'}; if((lab === 'Both teams to score' && s.hs && s.as) || (lab === 'Over 1.5 goals' && gs > 1)) return {s: 'hit', d: d, t: sc}; return {s: 'live', d: d, t: sc}; }
  function tell(){ var out = L.map(judge), sig = JSON.stringify(out); if(sig !== SIG){ SIG = sig; if(cb) cb(out); } return out; }
  function tick(){ clearTimeout(timer); if(document.hidden || !L.length) return; var me = RUN, t = Date.now(), days = {}, late = {};
    L.forEach(function(l){ var g = game(l); if(!g || !ESPN[g.sp]) return; if(open(g, t)){ days[g.sp + '|' + eday(g.ko)] = 1; if(soccer(g.sp)) days[g.sp + '|' + new Date(g.ko).toISOString().slice(0, 10).replace(/-/g, '')] = 1; } });
    var ks = Object.keys(days); (ks.length ? Promise.all(ks.map(function(k){ var q = k.split('|'); return ask(q[0], q[1]); })) : Promise.resolve()).then(function(){ var need = {};
      L.forEach(function(l){ if(!player(l)) return; var s = score(game(l)), sp = l.sp || 'nfl'; if(s && (s.st === 'in' || s.st === 'post')) need[sp + '#' + s.id] = [sp, s]; });
      return Promise.all(Object.keys(need).map(function(k){ return box(need[k][0], need[k][1]); })); }).then(function(){ if(me !== RUN) return; var out = tell(), on = out.some(function(o){ return o.s === 'live' || (o.s === 'hit' && o.d); }), nx = 0;
      out.forEach(function(o){ if(o.s === 'pre' && o.ko && (!nx || o.ko < nx)) nx = o.ko; }); if(!on && !nx) return;
      clearTimeout(timer); timer = setTimeout(tick, on ? 40000 : Math.max(30000, Math.min(nx - Date.now() + 5000, 15 * 60000))); }); }
  document.addEventListener('visibilitychange', function(){ if(!document.hidden && L.length) tick(); });
  function games(){ return GM ? Promise.resolve() : (GP = GP || j('/live-games.json').then(function(d){ GM = d && Array.isArray(d.games) ? d.games : []; })); }
  /* one leg of a game that should be over, settled off its final; each day's scoreboard and each box score is read once however many legs ask */
  var GP = null, ONCE = {};
  function once(k, f){ return ONCE[k] || (ONCE[k] = f().then(function(v){ setTimeout(function(){ delete ONCE[k]; }, 20000); return v; })); }
  window.bsFinal = function(l){ return games().then(function(){ var g = game(l), t = Date.now(), sp = l.sp; if(!g || !g.ko || !ESPN[sp] || t < g.ko + 80 * 60000 || t > g.ko + 10 * 864e5) return null;
      var a = eday(g.ko), u = new Date(g.ko).toISOString().slice(0, 10).replace(/-/g, ''), D = soccer(sp) && u !== a ? [a, u] : [a];
      return Promise.all(D.map(function(d){ return once(sp + '|' + d, function(){ return ask(sp, d); }); })).then(function(){ var s = score(game(l)); if(!s || s.st !== 'post') return null;
        return (player(l) ? once(sp + '#' + s.id, function(){ return box(sp, s); }) : Promise.resolve()).then(function(){ var o = judge(l), r = {hit: 'HIT', miss: 'MISS', push: 'PUSH', 'void': 'VOID'}[o.s]; return r && o.f ? {r: r, a: o.v != null ? 'had ' + o.v : o.t || ''} : null; }); }); }).catch(function(){ return null; }); };
  /* 12/30, the "Bet it live" sheet (livesend.py): one game as it stands. -> {a, h, as, hs, d, st, v: [each leg's count so far, null = nothing on him], x: [his
     box row]} or null. Its own ask, so a page's bsRide is left alone; two asks inside 20 seconds share one answer */
  window.bsNow = function(legs){ return games().then(function(){ var g = legs[0] && game(legs[0]), sp = g && g.sp; if(!g || !g.ko || !ESPN[sp]) return null; var a = eday(g.ko), u = new Date(g.ko).toISOString().slice(0, 10).replace(/-/g, ''), D = soccer(sp) && u !== a ? [a, u] : [a];
      return Promise.all(D.map(function(d){ return once(sp + '|' + d, function(){ return ask(sp, d); }); })).then(function(){ var s = score(game(legs[0])); if(!s) return null;
        return (legs.some(player) && s.st !== 'pre' ? once(sp + '#' + s.id, function(){ return box(sp, s); }) : Promise.resolve()).then(function(){ var b = (BX[sp + '#' + s.id] || {}).p;
          return {a: s.a, h: s.h, as: s.as, hs: s.hs, d: s.d, st: s.st, js: (BX[sp + '#' + s.id] || {}).js, v: legs.map(function(l){ if(!b || !player(l)) return null; var o = read(l, g, s, false); return o.v == null ? null : o.v; }),
            x: legs.map(function(l){ return !b || !player(l) || sp === 'nfl' ? null : (sp !== 'nhl' && b['#' + String(l.id).split('|')[0]]) || b[nk(l.n)] || null; })}; }); }); }).catch(function(){ return null; }); };
  return function(legs, done){ var same = JSON.stringify(legs) === JSON.stringify(L); cb = done; if(same){ SIG = ''; if(GM) tell(); return; } L = legs; SIG = ''; RUN++; if(!L.length){ clearTimeout(timer); return; }
    var B = window.bsSlip, nfl = L.some(function(l){ return (l.sp || 'nfl') === 'nfl'; });
    Promise.all([games(), nfl && !PT ? j('/data/pteam.json').then(function(d){ PT = {}; Object.keys(d || {}).forEach(function(k){ PT[nk(k)] = d[k]; }); }) : 0,
      nfl && B && B.load ? Promise.resolve(B.load()).catch(function(){}) : 0]).then(function(){ tell(); tick(); }); };
})();
