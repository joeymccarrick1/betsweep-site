(function(){
  if(window.BSLV) return;
  var B = {"fd": 1, "hr": 1, "dk": 1}, H = {"nfl": 4, "cfb": 4.25, "nba": 3, "cbb": 2.75, "nhl": 3.25, "mlb": 4, "": 2.5};
  function on(ko){ return !!(ko && Date.now() >= +ko); }
  /* 12/29: the clock alone called a game live for its usual length, whatever happened in it: a game that went to overtime past that stopped taking
     bets here in its last minutes, and one that ended early (or was postponed) kept its LIVE tag. The score row under the header (livetick.py)
     already asks ESPN about every game that is on, so its word comes first: final = over, in play = live for up to an hour past the usual
     length (the row stops asking then). Where it has no word (the row not loaded yet, a game it does not list) the clock decides, as before. */
  function live(ko, sp){ sp = String(sp || '').toLowerCase(); var h = H[sp] || H[''], st = ''; if(!on(ko)) return false;
    try { st = window.bsGameSt ? window.bsGameSt(sp || 'nfl', +ko) : ''; } catch(e){}
    return st !== 'post' && Date.now() < +ko + (h + (st === 'in' ? 1 : 0)) * 3600e3; }
  /* does a leg go on this book's link: before the start always, during the game where the book's switch is on, after it never */
  function to(b, ko, sp){ return !on(ko) || (live(ko, sp) && !!B[b]); }
  /* a spread, a total or an over/under: the book moves its number during the game. "25+ points", a moneyline and a touchdown stay as they are */
  function moves(t){ return /\b(over|under)\s*\d/i.test(t) || /(^|\s)[+\-\u2212]\d+(\.\d+)?(\s|$)/.test(t) || /\b(spread|total)\b/i.test(t); }
  /* = fold() in push/live-odds.ts: one spelling of a name on both sides */
  function fold(s){ return String(s == null ? '' : s).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[.'’]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().replace(/ (jr|sr|ii|iii|iv)$/, ''); }
  function n1(s){ var m = /([+\-\u2212]?)(\d+(?:\.\d+)?)\s*(goals)?\s*$/.exec(String(s || '').trim()); return m ? (m[1] === '-' || m[1] === '\u2212' ? -1 : 1) * m[2] : null; }
  /* ---- the bet, as the feed names it: "nba:401910188>pts|brandon miller|20". '' = a bet the feed has no name for ---- */
  function q(l, sp){ if(!l) return ''; sp = String(sp || l.sp || 'nfl').toLowerCase(); var k = l.k || (/^nfl\|/.test(l.id || '') ? String(l.id).slice(4) : ''), a, m, s = '';
    if(sp === 'nfl' && k){ a = k.split('|'); m = a[1] || ''; var g = String(l.g || l.gid || '').replace(/^nfl[|:]/i, ''), t = g.split('-'); if(t.length !== 2) return '';
      if(m === 'Moneyline' || m === 'Spread'){ var nm = a[0].replace(/ ML$/, '').replace(/\s[+\-\u2212]?[\d.]+$/, ''), sd = (l.gl && l.gl.side) || l.tm || nm; sd = sd === t[1] ? 'h' : sd === t[0] ? 'a' : ''; if(!sd) return ''; if(m === 'Moneyline') s = 'ml|' + sd; else { var x = n1(a[0]); s = x == null ? '' : 'sp|' + sd + '|' + x; } }
      else if(m === 'Total') s = 'tot|' + (/^under/i.test(a[0]) ? 'u' : 'o') + '|' + n1(a[0]);
      else if(m === 'Anytime TD') s = 'td|' + fold(a[0]) + '|1'; else if(/^\d\+ TD$/.test(m)) s = 'td|' + fold(a[0]) + '|' + parseInt(m, 10); else if(m === 'First TD') return '';
      else if(/^Under /.test(m)) s = m.slice(6).toLowerCase() + '|' + fold(a[0]) + '|u' + (+a[2] - 0.5); else s = m.toLowerCase() + '|' + fold(a[0]) + '|' + a[2];
      return s ? 'nfl:' + g + '>' + s : ''; }
    a = String(l.id || '').split('|'); if(l.g == null || a.length < 2) return ''; var e = a[a.length - 1];
    if(a.length >= 3) s = a[a.length - 2] + '|' + fold(l.n) + '|' + e;
    else if(e === 'hm' || e === 'am') s = 'ml|' + e[0]; else if(e === 'hs' || e === 'as'){ var y = n1(l.n); s = y == null ? '' : 'sp|' + e[0] + '|' + y; }
    else if(e === 'o' || e === 'u'){ var z = n1(l.n); s = z == null ? '' : 'tot|' + e + '|' + z; }
    else if(e === 'Draw') s = 'ml|d'; else if(/ to win$/.test(e)) s = 'ml|@' + e.slice(0, -7); else if(/ or draw$/.test(e)) s = 'dc|@' + e.slice(0, -8); else if(/^Both teams/.test(e)) s = 'btts|y'; else if(e === 'Over 1.5 goals') s = 'tot|o|1.5';
    return s ? sp + ':' + l.g + '>' + s : ''; }
  /* a live leg with the ids the books use for it now -> a copy. at = how this slip writes its ids: 'b' {fd: {m, s}, bks: {dk: {s, o}}, ba: the nearest
     line}, 'k' {fd: [m, s], bk: {dk: [id, price]}}, else {fd: [m, s], dk: [id, price], dkx: the nearest line} */
  function sub(l, Q, at){ var o = {}, F = window.BSLV.ids ? window.BSLV.ids(Q) : null, x; for(x in l) o[x] = l[x];
    if(at === 'b'){ o.bks = {}; for(x in l.bks || {}) o.bks[x] = l.bks[x]; o.ba = {}; for(x in l.ba || {}) o.ba[x] = l.ba[x]; } else if(at === 'k'){ o.bk = {}; for(x in l.bk || {}) o.bk[x] = l.bk[x]; }
    ['fd', 'dk', 'hr'].forEach(function(b, i){ var id = F && F.id[i], p = F ? F.p[i] || null : null; if(!id && b !== 'dk' && !(F && F.gone[i])) return;
      if(b === 'fd') o.fd = !id ? null : at === 'b' ? {m: id[0], s: id[1]} : [String(id[0]), String(id[1])];
      else if(at === 'b'){ delete o.ba[b]; if(id) o.bks[b] = {s: id, o: p}; else delete o.bks[b]; }
      else if(at === 'k'){ o.bk[b] = id ? [id, p] : null; (o.lvx = o.lvx || {})[b] = 1; }   /* 12/27 lvx: the live answer stands, so no pre-game nearest line (bestlegs.py bkOf) */
      else { delete o[b + 'x']; if(id) o[b] = [id, p]; else delete o[b]; } });
    return o; }
  function A(s){ return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }
  function tag(t, Q){ return '<i class="lvt">LIVE</i> <span class="lvpx"' + (Q ? ' data-lvq="' + A(Q) + '" data-lvtx="' + A(t) + '"' : '') + '>price set at the sportsbook' + (moves(t) ? ' · the number may have moved' : '') + '</span>'; }
  function n(k, one, many){ return k + ' ' + (k === 1 ? one : many); }
  /* the two tiles at the top of a slip that holds a live leg. data-lvs: liveodds.py writes the slip's price now there once every leg has one */
  function tiles(k){ return '<div data-lv="1" data-lvs="1"><small>Slip price</small><b>–</b><span>set at the sportsbook: ' + n(k, 'leg is', 'legs are') + ' in a live game</span></div><div data-lv="1"><small>Model</small><b>–</b><span>our chances are from before the game</span></div>'; }
  function note(ts){ var k = ts.length, m = ts.filter(moves).length; if(!k) return '';
    return (k === 1 ? 'One leg is' : k + ' legs are') + ' in a live game, so the sportsbook sets the price. ' + (m ? 'Check the number on ' + (m === 1 ? 'the spread, total or over/under' : 'each spread, total and over/under') + ' there: it may have moved. ' : ''); }
  window.BSLV = {books: B, on: on, live: live, to: to, moves: moves, tag: tag, q: q, sub: sub, tiles: tiles, note: note};
  try { var s = document.createElement('style'); s.textContent = 'i.lvt{display:inline-block;font-style:normal;font-family:var(--display);font-weight:800;font-size:11px;line-height:1;letter-spacing:.08em;color:#fff;background:#c8102e;border-radius:4px;padding:3px 5px;margin-right:3px;vertical-align:1px}'; document.head.appendChild(s); } catch(e){}
})();
(function(){
  if(window.bsSlipGroup) return;
  try { var st = document.createElement('style'); st.textContent = '.gmh{display:flex;align-items:center;justify-content:space-between;gap:10px;box-sizing:border-box;font:700 14px/1.15 var(--display);letter-spacing:.03em;color:var(--ink);background:color-mix(in srgb,var(--ink) 9%,transparent)}.gmh b{font:inherit;min-width:0;overflow-wrap:anywhere} .gmh > span{flex:none;font-size:12px;font-weight:600;letter-spacing:.02em;color:var(--mute);white-space:nowrap}ul.legs2.legs2.legs2.legs2 > li.l2.gm{flex-wrap:wrap;box-shadow:inset 4px 0 color-mix(in srgb,var(--ink) 55%,transparent)}ul.legs2.legs2.legs2.legs2 > li.l2.gm > .gmh{flex:0 0 calc(100% + 14px);margin:-9px -6px 5px -8px;padding:9px 12px 8px}ul.legs2.legs2.legs2.legs2 > li.l2.gmz:not(:last-child){border-bottom:8px solid var(--bg)}ul.legs2.legs2.legs2.legs2 > li.l2:not(.gmz) + li.l2.gma{border-top:8px solid var(--bg)}ul.legs2.legs2.legs2.legs2 > li.l2.gm.mrgh{margin:0;border-radius:0}ul.ezlist.ezlist > li.gm > .gmh{grid-column:1 / -1;margin:-9px -8px 4px -10px;padding:9px 12px 8px;border-radius:0 8px 0 0}ul.ezlist.ezlist > li.gm{border-radius:0} ul.ezlist.ezlist > li.gma{border-radius:8px 8px 0 0} ul.ezlist.ezlist > li.gmz{border-radius:0 0 8px 8px}ul.ezlist.ezlist > li.gm:not(.gma){margin-top:-5px;border-top:1px solid var(--line)}ul.ezlist.ezlist > li.gma:not(:first-child),ul.ezlist.ezlist > li.gmz + li:not(.gma){margin-top:5px}'; document.head.appendChild(st); } catch(e){}
  /* an NFL game's id is its two teams in alphabetical order: its real "away @ home" name is in the slip's own file, once that is loaded */
  function name(id, t){ if(id.indexOf('nfl|') === 0){ var g = id.slice(4), B = window.bsSlip, D = null; try { D = B && B.data && B.data(); } catch(e){} return (D && D.gn && D.gn[g]) || t || g.replace('-', ' vs '); } return t || ''; }
  window.bsSlipGroup = function(ul){ if(!ul) return;
    var rows = [].filter.call(ul.children, function(li){ return li.tagName === 'LI' && !li.classList.contains('empty'); }), by = {}, ord = [];
    rows.forEach(function(li, i){ li.classList.remove('gm', 'gma', 'gmz'); var h = li.querySelector(':scope > .gmh'); if(h) h.remove();
      var k = li.getAttribute('data-gm') || '', id = k || '~' + i; if(!by[id]){ by[id] = {k: k, legs: [], mrg: [], t: ''}; ord.push(by[id]); }
      by[id][li.classList.contains('mrgh') ? 'mrg' : 'legs'].push(li); if(!by[id].t) by[id].t = li.getAttribute('data-gt') || ''; });
    var want = []; ord.forEach(function(g){ g.all = g.legs.concat(g.mrg); want = want.concat(g.all); });
    if(want.some(function(li, i){ return li !== rows[i]; })){ var end = rows[rows.length - 1].nextSibling; want.forEach(function(li){ ul.insertBefore(li, end); }); }
    ord.forEach(function(g){ if(!g.k || g.legs.length < 2) return; g.all.forEach(function(li){ li.classList.add('gm'); });
      g.all[0].classList.add('gma'); g.all[g.all.length - 1].classList.add('gmz');
      var h = document.createElement('div'), b = document.createElement('b'), s = document.createElement('span'); h.className = 'gmh'; b.textContent = name(g.k, g.t); s.textContent = 'Same game \u00b7 ' + g.legs.length + ' legs';
      h.appendChild(b); h.appendChild(s); g.all[0].insertBefore(h, g.all[0].firstChild); }); };
})();
(function(){
  if(window.bsNbaLink) return;
  var LK = {"pts|reb":0.22,"pts|ast":0.14,"pts|fg3":0.67,"pts|pra":0.9,"pts|pr":0.94,"pts|pa":0.95,"pts|ra":0.24,"reb|ast":0.18,"reb|pra":0.53,"reb|pr":0.53,"reb|pa":0.26,"reb|ra":0.82,"ast|pra":0.4,"ast|pr":0.17,"ast|pa":0.4,"ast|ra":0.69,"fg3|pra":0.57,"fg3|pr":0.59,"fg3|pa":0.63,"pra|pr":0.97,"pra|pa":0.95,"pra|ra":0.61,"pr|pa":0.91,"pr|ra":0.47,"pa|ra":0.41}, STAT = {pts: 1, reb: 1, ast: 1, fg3: 1, pra: 1, pr: 1, pa: 1, ra: 1};
  function Phi(x){ var t = 1 / (1 + .2316419 * Math.abs(x)), d = .3989422804014327 * Math.exp(-x * x / 2), q = d * t * (.31938153 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return x >= 0 ? 1 - q : q; }
  function Inv(p){ p = Math.min(1 - 1e-9, Math.max(1e-9, p)); var a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239], b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
      c = [-.007784894002430293, -.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783], d = [.007784695709041462, .3224671290700398, 2.445134137142996, 3.754408661907416], q, r;
    if(p < .02425){ q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    if(p > 1 - .02425){ q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    q = p - .5; r = q * q; return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
  function key(l){ if(!l || l.sp !== 'nba') return null; var m = /^(\d+)\|([a-z0-9]+)\|/.exec(String(l.id || '')); return m && STAT[m[2]] ? [m[1], m[2]] : null; }
  function rho(a, b){ return a === b ? .985 : (LK[a + '|' + b] || LK[b + '|' + a] || 0); }   // two lines of one stat: the higher one carries the lower
  function two(pa, pb, r){ if(!r) return pa * pb; var za = Inv(pa), zb = Inv(pb), s = Math.sqrt(1 - r * r), lo = -8, n = 400, h = (za - lo) / n, t = 0;
    for(var i = 0; i <= n; i++){ var x = lo + i * h, f = .3989422804014327 * Math.exp(-x * x / 2) * Phi((zb - r * x) / s); t += f * (i === 0 || i === n ? 1 : i % 2 ? 4 : 2); }
    return Math.max(0, Math.min(Math.min(pa, pb), t * h / 3)); }
  function many(ps, R){ var k = ps.length, z = ps.map(Inv), L = null, sh = 1;
    for(var tr = 0; tr < 12 && !L; tr++){ L = []; for(var i = 0; i < k && L; i++){ L.push([]); for(var j = 0; j <= i; j++){ var v = i === j ? 1 : R[i][j] * sh; for(var m = 0; m < j; m++) v -= L[i][m] * L[j][m];
          if(i === j){ if(v <= 1e-9){ L = null; break; } L[i][j] = Math.sqrt(v); } else L[i][j] = v / L[j][j]; } } sh *= .93; }
    if(!L) return ps.reduce(function(a, b){ return a * b; }, 1);
    var seed = 20261223, rnd = function(){ seed = (seed + 0x6D2B79F5) | 0; var t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return (((t ^ (t >>> 14)) >>> 0) + .5) / 4294967296; }, N = 60000, hit = 0, e = [];
    for(var q = 0; q < N; q++){ for(var c = 0; c < k; c++) e[c] = Math.sqrt(-2 * Math.log(rnd())) * Math.cos(6.283185307179586 * rnd());
      var ok = true; for(var r = 0; r < k && ok; r++){ var x = 0; for(var w = 0; w <= r; w++) x += L[r][w] * e[w]; if(x > z[r]) ok = false; } if(ok) hit++; }
    return hit / N; }
  /* the legs' joined chance over the legs multiplied: 1 when no two NBA legs are on one player */
  function adj(legs){ var by = {}, f = 1, n = 0; (legs || []).forEach(function(l){ var k = key(l); if(k && l.p > 0 && l.p < 1) (by[k[0]] = by[k[0]] || []).push([k[1], l.p]); });
    Object.keys(by).forEach(function(pid){ var G = by[pid]; if(G.length < 2) return; var ps = G.map(function(x){ return x[1]; }), R = G.map(function(a){ return G.map(function(b){ return rho(a[0], b[0]); }); });
      if(!R.some(function(row, i){ return row.some(function(v, j){ return i !== j && v; }); })) return;
      var prod = ps.reduce(function(a, b){ return a * b; }, 1), j = G.length === 2 ? two(ps[0], ps[1], R[0][1]) : many(ps, R); j = Math.max(prod, Math.min(Math.min.apply(null, ps), j)); f *= j / prod; n += G.length; });
    return {f: f, n: n}; }
  window.bsNbaLink = {adj: adj, two: two, rho: rho};
})();
(function(){
  if(window.bsXAlt) return;
  var F = {}, A = {}, subs = [];
  function pre(id){ var a = String(id == null ? '' : id).split('|'); if(a.length < 3 || !/^\d+(\.\d+)?$/.test(a[a.length - 1])) return null; a.pop(); return a.join('|'); }
  function num(l){ return +String(l.id).split('|').pop(); }
  function am(o){ o = Math.round(+o); return o > 0 ? '+' + o : String(o); }
  function FDID(x){ return /^[0-9]+(\.[0-9]+)?$/.test(String(x)); }
  function BKID(x){ return x && /^[A-Za-z0-9#_-]{1,120}$/.test(String(x[0])); }
  function bkAttr(v){ var a = String(v || '').split('|'); if(!a[0] || !BKID(a)) return null; var o = parseFloat(a[1]); return [a[0], isFinite(o) && Math.abs(o) >= 100 ? Math.round(o) : null]; }
  function bkStr(v){ return v && BKID(v) ? String(v[0]) + '|' + (v[1] != null ? v[1] : '') : null; }
  /* the leg's own line as a rung, for a line the sport's file no longer lists (the board was rebuilt since the leg was added) */
  function own(l){ var o = parseFloat(String(l.o || '').replace('+', '')); return [num(l), +l.p, isFinite(o) && Math.abs(o) >= 100 ? Math.round(o) : null, l.fd ? l.fd[0] : null, l.fd ? l.fd[1] : null, bkStr(l.dk), bkStr(l.hr), l.l || null, l.o && l.bn && l.bn !== 'FanDuel' ? l.bn : null]; }
  function has(a, x){ return !!a && a.some(function(r){ return +r[0] === x; }); }
  function need(sp){ if(!sp || sp === 'nfl' || F[sp] || !window.fetch) return; F[sp] = 1;
    fetch('/b/xalt-' + sp + '.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(d){ if(!d || !d.a) return; A[sp] = d.a; subs.forEach(function(f){ try { f(sp); } catch(e){} }); }).catch(function(){}); }
  /* a leg's lines, easiest first: today's from its sport's file when they hold the leg's own line, else the ladder the leg carried
     (a merged combo sits on a number the file does not list), else today's with the leg's own line put in its place */
  function of(l){ if(!l || l.dead || l.sp === 'nfl') return null; var p = pre(l.id); if(!p) return null; need(l.sp);
    var x = num(l), f = A[l.sp] && A[l.sp][p], mine = Array.isArray(l.alt) && l.alt.length > 1 ? l.alt : null;
    if(f && f.length > 1 && has(f, x)) return f;
    if(mine && has(mine, x)) return mine;
    if(f && f.length){ return f.concat([own(l)]).sort(function(a, b){ return a[0] - b[0]; }); }
    return null; }
  function at(l, a){ a = a || of(l); if(!a) return -1; var x = num(l); for(var i = 0; i < a.length; i++) if(+a[i][0] === x) return i; return -1; }
  function lab(r){ return r[0] + '+' + (r[2] != null ? ' ' + am(r[2]) : ''); }
  function idAt(l, r){ var a = String(l.id).split('|'); a[a.length - 1] = String(r[0]); return a.join('|'); }
  /* the leg moved to rung r: its id, words, chance, price and every book's link numbers */
  function set(l, r){ l.id = idAt(l, r); l.l = r[7] ? String(r[7]) : String(l.l || '').replace(/^\d+(\.\d+)?\+/, r[0] + '+'); l.p = +r[1];
    if(r[2] != null){ l.o = am(r[2]); l.bn = r[8] || 'FanDuel'; } else { delete l.o; delete l.bn; }
    if(r[3] && r[4] && FDID(r[3]) && /^[0-9]+$/.test(String(r[4]))) l.fd = [String(r[3]), String(r[4])]; else delete l.fd;
    ['dk', 'hr'].forEach(function(k, j){ var v = bkAttr(r[5 + j]); if(v) l[k] = v; else delete l[k]; delete l[k + 'x']; }); }
  /* 12/31 (owner, "1 of 3 legs" at Hard Rock on a Tailgate slip): a game line, or another bet with no ladder, that came without a book's id
     looks for it in /b/xalt-lines.json (xlegs.lines): the bets the boards have now. The same bet -> [id, price], or with the book's own number
     when it hangs another. When our line has moved since, the book's line stands in only inside the boards' own limits (sports/cbb/fd.py
     NEAR_GAP, near_gap), and says its number. */
  function nm(n, l){ var m = /([+-]?\d+(?:\.\d+)?)\s*$/.exec(String(n || '')); if(m) return m[1]; if((m = /^win by (\d+) or more/i.exec(l || ''))) return String(.5 - m[1]);   // the Parlay Builder's words for a spread
    m = /^(?:covers|over|under) ([+-]?\d+(?:\.\d+)?)/i.exec(l || ''); return m ? m[1] : null; }
  function line(l, b){ if(!l.id || !l.sp || l.sp === 'nfl' || l.dead) return null; need('lines'); var r = A.lines && A.lines[l.sp] && A.lines[l.sp][String(l.id).replace(/^[a-z0-9]+\|gl\|/, '')]; if(!r) return null;
    var s = String(r[b === 'dk' ? 2 : 3] || ''), v = bkAttr(s), own = s.split('|')[2] || null, k = String(l.id).split('|').pop(), my = nm(l.n || l.pl, l.l), its = own || nm(r[0]); if(!v) return null;
    if(k === 'hm' || k === 'am' || (r[0] === (l.n || l.pl) && r[1] === (l.l || ''))) return own ? [v[0], v[1], own] : v;
    var tot = k === 'o' || k === 'u', low = tot && +my < 20; if(!(tot || k === 'hs' || k === 'as') || my == null || its == null) return null;
    if(!tot && (/puck|run/i.test(r[1] || '') || l.sp === 'nhl' || l.sp === 'mlb') && +its !== +my) return null;
    var d = Math.abs(+its - +my); return !d ? v : d <= (tot ? (low ? 1 : 4.5) : 3.5) ? [v[0], v[1], String(its)] : null; }
  /* 12/28 (owner: "We're supposed to always be able to send and just adjust to the nearest leg"): a player line a book does not hang goes to it
     at the closest line it does, from the same ladder -> [id, price, the book's number] (no third = its own line after all), or null. Goals
     have no neighbour that is nearly the same bet, as NFL touchdowns do not. */
  function near(l, b){ if(l && !pre(l.id)) return line(l, b);
    var a = of(l), j = b === 'dk' ? 5 : 6, x = num(l), hit = null, goal = /\|(g|goal)\|[^|]*$/.test(String(l.id)); if(!a) return null;
    a.forEach(function(r){ var v = bkAttr(r[j]), d = Math.abs(+r[0] - x); if(!v || ((r[7] || goal) && d)) return; if(!hit || d < hit[0]) hit = [d, v, +r[0]]; });
    return !hit ? null : hit[0] ? [hit[1][0], hit[1][1], hit[2]] : hit[1]; }
  window.bsXAlt = {near: near, of: of, at: at, lab: lab, set: set, idAt: idAt, on: function(f){ subs.push(f); }};
  /* 12/31 (owner's tap on "Show my book's odds"): the slips on the boards add up at the reader's own sportsbook, as the Parlay Builder's does
     (bestlegs.py ownLegs). Drawn over the slip once it has priced itself at FanDuel: when DraftKings or Hard Rock is the reader's book and has a
     price for every leg, the price, the model's chance and each row take its prices; a leg it moves names its line, and that leg's chance shifts by
     the gap between the two prices (log-odds). One leg without its price, a leg in a live game, a price the reader typed: the slip stays as it was.
     o: {price, bar, ul, note: [elements], legs: [{id, k, sp, o, p, dk, dkx, hr, hrx}], dec, p} -> the book's name or '' */
  function dc(o){ o = parseFloat(String(o == null ? '' : o).replace('+', '').replace('−', '-')); return Math.abs(o) >= 100 ? (o > 0 ? 1 + o / 100 : 1 + 100 / -o) : 0; }
  function da(d){ return d >= 2 ? '+' + Math.round((d - 1) * 100) : '-' + Math.round(100 / (d - 1)); }
  function lg(x){ return Math.log(x / (1 - x)); }
  function pct(p){ return (p * 100).toFixed(p < 0.1 ? 1 : 0) + '%'; }
  function edge(p, d){ var e = (p - 1 / d) * 100; return '<i class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>'; }
  function mine(){ try { var p = localStorage.getItem('bs_book_pick') || localStorage.getItem('bs_book'); return p === 'dk' || p === 'hr' ? p : ''; } catch(e){ return ''; } }
  window.bsOwn = function(o){ try { var b = mine(), N = {dk: 'DraftKings', hr: 'Hard Rock'}[b], L = o.legs || [], k = 1, q = 1;
    if(!N || !o.price || !L.length || !(o.dec > 1) || !(o.p > 0 && o.p < 1) || /you typed/.test(o.price.textContent)) return '';
    var W = L.map(function(l){ var v = l[b], fd = dc(l.o), p = +l.p; v = BKID(v) ? (l[b + 'x'] != null ? [v[0], v[1], l[b + 'x']] : v) : l.sp !== 'nfl' ? near(l, b) : null;
      var d = v ? dc(v[1]) : 0; if(!d || !fd || !(p > 0 && p < 1)) return null; var mv = v[2] != null, p2 = p; if(mv) p2 = Math.min(.99, Math.max(.01, 1 / (1 + Math.exp(-(lg(p) + lg(1 / d) - lg(1 / fd))))));
      k *= d / fd; q *= p2 / p; return {o: am(v[1]), d: d, p: p2, x: mv ? String(v[2]) : ''}; });
    if(W.some(function(w){ return !w; })) return ''; var D = Math.max(1.01, o.dec * k), P = Math.min(.99, o.p * q), mvd = W.filter(function(w){ return w.x; }).length;
    o.price.innerHTML = '<div><small>' + N + ' price</small><b>≈ ' + da(D) + '</b><span>' + (mvd ? mvd + (mvd > 1 ? ' legs at its own lines' : ' leg at its own line') : L.length > 1 ? 'all ' + L.length + ' legs at its prices' : 'this leg') + '; its betslip has the exact price</span></div>'
      + '<div><small>Model</small><b>' + pct(P) + '</b><span>to hit · fair ' + da(1 / P) + ' · edge ' + edge(P, D) + '</span></div>';
    if(o.bar && o.bar.textContent.indexOf(' · ') > 0) o.bar.textContent = o.bar.textContent.split(' · ')[0] + ' · ≈' + da(D);
    var li = o.ul ? [].filter.call(o.ul.querySelectorAll('li.l2'), function(x){ return x.querySelector('.o2'); }) : [];
    L.forEach(function(l, i){ var w = W[i], ids = [String(l.id), String(l.k == null ? l.id : l.k)], row = li.filter(function(x){ var c = x.querySelector('button.x'); return c && ['data-x', 'data-xid', 'data-k'].some(function(a){ return c.hasAttribute(a) && ids.indexOf(c.getAttribute(a)) >= 0; }); })[0] || (li[i] && li[i].querySelector('button.x[data-i]') ? li[i] : null);
      if(!row) return; row.querySelector('.o2').textContent = w.o; var s = [].filter.call(row.querySelectorAll('.t > small'), function(x){ return / vs [^·]*%/.test(x.textContent); })[0]; if(!s) return;
      s.innerHTML = s.innerHTML.replace(/model [\d.]+% vs [^·%<]*?[\d.]+% · <i class="[^"]*">[^<]*<\/i>/, 'model ' + pct(w.p) + ' vs ' + N + ' ' + pct(1 / w.d) + ' · ' + edge(w.p, w.d)) + (w.x ? '<br>' + N + '’s line: ' + w.x.replace(/[<>&]/g, '') : ''); });
    (o.note || []).forEach(function(n){ if(n && /The prices and model % on this slip are FanDuel's\./.test(n.innerHTML)) n.innerHTML = n.innerHTML.replace(/The prices and model % on this slip are FanDuel's\./g, b === 'dk' || b === 'hr' ? 'The prices and model % on this slip are ' + N + '\'s.' : '$&'); });
    return N; } catch(e){ return ''; } };
})();
(function(){
  if(window.BSX) return;   // a page with its own copy (the boards, the builder) also loads the site script's: once
  var XK = 'bs_xslip', NK = 'bs_xnfl', cur = null, TAG = {nfl: 'NFL', nba: 'NBA', cfb: 'CFB', cbb: 'CBB', nhl: 'NHL', mlb: 'MLB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS', ligue1: 'LIGUE 1', ucl: 'UCL', europa: 'UEL', conference: 'UECL', facup: 'FA CUP', carabao: 'EFL CUP', copadelrey: 'COPA', dfbpokal: 'POKAL', coppaitalia: 'COPPA'};
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  try { var st = document.createElement('style'); st.textContent = 'i.sptag{font-style:normal;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute);margin-right:2px}' + '.xlad{flex:0 0 100%;width:100%;box-sizing:border-box;display:flex;align-items:center;flex-wrap:wrap;gap:4px;margin:6px 0 2px;grid-column:1 / -1}' + ' .xlad > button{font:inherit;flex:none;width:32px;height:30px;line-height:1;padding:0;border:1px solid var(--line);border-radius:8px;background:var(--chalk);color:var(--ink);cursor:pointer;font-size:16px} .xlad > button:disabled{opacity:.3;cursor:default}' + ' .xlad > b{flex:none;min-width:74px;text-align:center;font-family:var(--display);font-weight:700;font-size:14px;font-variant-numeric:tabular-nums;color:var(--ink)}' + ' .xlad .xladf{display:flex;flex-direction:column;flex:1 1 130px;min-width:120px;margin-left:8px} .xlad .xladr{width:100%;height:26px;margin:0;accent-color:var(--red);cursor:pointer;touch-action:pan-y}' + ' .xlad .xladc{display:flex;justify-content:space-between;gap:6px;margin-top:-2px;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);white-space:nowrap} .xlad .xladc i{font-style:normal} .xlad .xladc i:nth-child(2){color:var(--ink)}' + ' li.l2.xs:has(.xlad){flex-wrap:wrap}'  + '.spjump{display:flex;align-items:center;gap:6px;flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none;margin:0 14px 8px;padding:6px 0;position:sticky;top:0;z-index:3;background:var(--bg)} .spjump[hidden]{display:none} .spjump::-webkit-scrollbar{display:none} .spjump > span{flex:none;font-size:12px;color:var(--mute);margin-right:2px;white-space:nowrap} .spjump button{flex:none;font:700 12px/1 var(--display);letter-spacing:.05em;padding:7px 10px;border-radius:999px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;white-space:nowrap} .spjump button b{font-weight:700;color:var(--mute);margin-left:2px} li.l2.late{opacity:.62} li.l2.jmp{animation:spjmp 1.1s ease-out} @keyframes spjmp{0%{background:color-mix(in srgb,var(--red) 22%,transparent)}100%{background:transparent}}'; document.head.appendChild(st); } catch(e){}
  /* 12/17: a leg whose game has started stays on the slip for 12 hours, marked, out of the price and the links (sport_slip.JS says why) */
  function started(l){ return !!(l && l.ko && Date.now() > l.ko); }
  /* 12/26 (owner: "Is there a way for us to be able send it. To the sportsbooks even when a game starts?"): livesend.py */
  function lv(l){ return !!(l && l.ko && window.BSLV && BSLV.live(l.ko, l.sp || 'nfl')); }
  function over(l){ return started(l) && !lv(l); }
  function goes(l, b){ return !started(l) || !!(window.BSLV && BSLV.to(b, l.ko, l.sp || 'nfl')); }
  function lvids(l){ return lv(l) && BSLV.sub ? BSLV.sub(l, BSLV.q(l)) : l; }   /* a live leg goes out with the ids the books use now */
  addEventListener('bslv-ids', function(){ if(cur && cur.rerender) cur.rerender(); });
  document.addEventListener('bs-book', function(){ if(cur && cur.rerender) cur.rerender(); });   /* 12/31: another sportsbook picked */
  function lvt(l){ return (l.n || l.name || '') + ' ' + (l.l || l.label || ''); }
  function legs(){ try { var a = JSON.parse(localStorage.getItem(XK) || '[]'); return Array.isArray(a) ? a.filter(function(l){ return l && l.id && l.p > 0 && l.p <= 1 && !(l.ko && Date.now() > l.ko + 12 * 3600e3); }) : []; } catch(e){ return []; } }
  function bySport(a){ var seen = [], k = {}; a.forEach(function(l, i){ var sp = l.sp || ''; if(seen.indexOf(sp) < 0) seen.push(sp); k[l.id] = i; });
    return a.slice().sort(function(x, y){ var d = seen.indexOf(x.sp || '') - seen.indexOf(y.sp || ''); if(d) return d; d = (x.ko || 0) - (y.ko || 0); return d || k[x.id] - k[y.id]; }); }
  /* what the NFL slip says about its own legs only, marked as such while another sport's legs are on the slip: the teaser slider and the
     "More numbers" table move and add up the NFL legs, not the whole bet */
  function nflOnly(root, on){ if(!root) return; var t = root.querySelector('.tgt .row span'), m = root.querySelector('details.more2 > summary small');
    if(t){ var a = t.textContent.replace(/^NFL legs only · /, ''); t.textContent = (on ? 'NFL legs only · ' : '') + a; }
    if(m){ if(m.getAttribute('data-was') == null) m.setAttribute('data-was', m.textContent); m.textContent = on ? 'your NFL legs only: fair odds, edge, payout, warnings' : m.getAttribute('data-was'); } }
  function jump(o, N, X){ var ul = o.ul, el = ul.previousElementSibling && ul.previousElementSibling.className === 'spjump' ? ul.previousElementSibling : null, c = {}, ord = [];
    if(N.count){ c.nfl = N.count; ord.push('nfl'); } X.forEach(function(l){ var sp = l.sp || ''; if(!c[sp]){ c[sp] = 0; ord.push(sp); } c[sp]++; });
    if(!X.length || ord.length < 2){ if(el) el.remove(); return; }
    if(!el){ el = document.createElement('div'); el.className = 'spjump'; ul.parentNode.insertBefore(el, ul); }
    var n = N.count + X.length; el.innerHTML = '<span>' + n + ' legs · ' + ord.length + ' sports</span>' + ord.map(function(sp){ return '<button type="button" data-jsp="' + E(sp) + '">' + E(sp === 'nfl' ? 'NFL' : TAG[sp] || 'OTHER') + ' <b>' + c[sp] + '</b></button>'; }).join(''); }
  function save(a){ try { if(a.length) localStorage.setItem(XK, JSON.stringify(a)); else localStorage.removeItem(XK); } catch(e){} }
  function dec(o){ o = parseFloat(String(o).replace('+', '')); if(!o || Math.abs(o) < 100) return null; return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function dam(d){ return d >= 2 ? '+' + Math.round((d - 1) * 100) : '-' + Math.round(100 / (d - 1)); }
  function fair(p){ if(!(p > 0) || p >= 1) return '–'; return p >= 0.5 ? '-' + Math.round(p / (1 - p) * 100) : '+' + Math.round((1 - p) / p * 100); }
  function pct(p){ return (p * 100).toFixed(p < 0.1 ? 1 : 0) + '%'; }
  function ok(x){ return x && /^[0-9]+(\.[0-9]+)?$/.test(String(x[0])) && /^[0-9]+$/.test(String(x[1])); }
  function BKID(x){ return x && /^[A-Za-z0-9#_-]{1,120}$/.test(String(x[0])); }
  function bkUrl(b, ids){ return b === 'dk' ? 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+') : (ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]); }
  // the NFL legs as this page just priced them, for the other sports' pages. n = how many NFL legs the slip holds (some may not be priced on this page)
  /* 12/22 (owner: "All of these should be adjustable"): the slider under another sport's leg, on the NFL boards' slip, the Parlay
     Builder's and the sheet (the sport boards' own slip draws its own, sport_slip.JS). Its own class names: these pages' handlers
     take every .lad for an NFL leg's. */
  function altUI(l){ var Z = window.bsXAlt, A = Z && Z.of(l), i = A ? Z.at(l, A) : -1; if(i < 0 || A.length < 2) return '';
    return '<span class="xlad" data-x="' + E(l.id) + '"><button type="button" data-d="-1" ' + (i <= 0 ? 'disabled' : '') + ' aria-label="easier line">‹</button><b>' + E(Z.lab(A[i])) + '</b><button type="button" data-d="1" ' + (i >= A.length - 1 ? 'disabled' : '') + ' aria-label="longer line">›</button>'
      + '<span class="xladf"><input type="range" class="xladr" min="0" max="' + (A.length - 1) + '" step="1" value="' + i + '" aria-label="Alt lines: slide to change the line" aria-valuetext="' + E(Z.lab(A[i])) + '"><span class="xladc"><i>‹ Safer</i><i>Alt lines</i><i>Pays more ›</i></span></span></span>'; }
  function shift(id, to, by){ var Z = window.bsXAlt, a = legs(), l = a.filter(function(x){ return x.id === id; })[0], A = l && Z && Z.of(l); if(!A){ return; }
    var i = Z.at(l, A), j = Math.max(0, Math.min(A.length - 1, by ? i + to : to)), nid = Z.idAt(l, A[j]);
    if(nid !== l.id && !a.some(function(x){ return x.id === nid; })){ Z.set(l, A[j]); save(a); }
    if(cur && cur.rerender) cur.rerender(); }
  if(window.bsXAlt) window.bsXAlt.on(function(){ if(cur && cur.rerender && legs().length) cur.rerender(); });
  function mirror(week, n, L, d, f, same){ try { if(!n){ localStorage.removeItem(NK); return; } if(L.length < n) return;   // not all priced here: the last full copy stands
      localStorage.setItem(NK, JSON.stringify({w: week, legs: L, dec: d, fair: f, same: !!same})); } catch(e){} }
  function paint(o){ cur = o; (o.others || []).forEach(function(a){ if(a) a.style.opacity = ''; }); var X = bySport((o.extra || []).concat(legs())).map(lvids), N = Object.assign({count: 0}, o.nfl, {legs: ((o.nfl || {}).legs || []).map(lvids)}), root = o.ul.closest ? o.ul.closest('aside,.bsdr2,.slipwrap') : null;
    nflOnly(root, X.length > 0 && N.count > 0); jump(o, N, X); if(!X.length){ if(N.count && N.priced && window.bsOwn && !N.legs.some(started)) bsOwn({price: o.price, bar: o.bar, ul: o.ul, note: [document.getElementById('bslipBkNote')], legs: N.legs, dec: N.dec, p: N.fair}); return 0; }
    var em = o.ul.querySelector('li.empty'); if(em && !N.count) em.remove();
    /* the NFL rows wear their tag too once the slip is mixed, so every leg says its sport */
    [].forEach.call(o.ul.querySelectorAll('li.l2:not(.xs)'), function(li){ li.setAttribute('data-sp', 'nfl'); var sm = li.querySelector('.t small, small'); if(sm && !sm.querySelector('i.sptag')) sm.insertAdjacentHTML('afterbegin', '<i class="sptag">NFL</i> '); });
    o.ul.insertAdjacentHTML('beforeend', X.map(function(l){ var st = started(l), on = lv(l), bk = !st && l.o ? dec(l.o) : null, e = bk ? (l.p - 1 / bk) * 100 : null;
      return '<li class="l2 xs' + (st && !on ? ' late' : '') + '" data-sp="' + E(l.sp || '') + '"' + (l.g ? ' data-gm="' + E((l.sp || '') + '|' + l.g) + '" data-gt="' + E(l.gk) + '"' : '') + '><i class="hm"></i><div class="t"><b>' + E(l.n) + ' <span style="font-weight:500">' + E(l.l) + '</span></b><small><i class="sptag">' + E(TAG[l.sp] || 'OTHER') + '</i> ' + E(l.gk) + (on ? ' · ' + BSLV.tag(lvt(l), BSLV.q && BSLV.q(l)) : st ? ' · game over: not in the price or the links' : ' · model ' + pct(l.p)) + (bk ? ' vs book ' + pct(1 / bk) + ' · <i class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>' : '') + '</small></div>'
        + '<em class="o2"' + (l.o && !st ? '' : ' style="font-size:13px;color:var(--mute)"') + '>' + (on ? 'live' : st ? 'over' : l.o ? E(l.o) : 'fair ' + fair(l.p)) + '</em><button class="x" type="button" data-xid="' + E(l.id) + '" aria-label="remove">✕</button>' + (st ? '' : altUI(l)) + '</li>'; }).join(''));
    var late = X.filter(over).length; X = X.filter(function(l){ return !over(l); }); var LVL = (N.legs || []).concat(X).filter(lv);
    var px = 1, dx = 1, priced = true, gm = {}, same = false, nun = 0, du = 1; X.forEach(function(l){ px *= l.p; if(gm[l.g]) same = true; gm[l.g] = 1; var d = l.o ? dec(l.o) : null; if(d) dx *= d; else { priced = false; nun++; du *= 1 / l.p; } });
    if(window.bsNbaLink) px *= window.bsNbaLink.adj(X).f;   /* 12/23: NBA legs on one player joined, not multiplied */
    /* 12/17: a leg with no saved book price no longer blanks the price - the slip shows an estimate, that leg at the fair price of the model's
       chance, and says so (no edge then: an edge against our own number means nothing) */
    var hasN = N.count > 0, okN = !LVL.length && (!hasN || (N.priced && N.fair > 0 && N.dec > 1)), p = okN ? (hasN ? N.fair : 1) * px : null, d = okN && priced && !same ? (hasN ? N.dec : 1) * dx : null, n = N.count + X.length, npr = N.count + X.length - nun;
    var est = !d && okN && !same && nun > 0 && npr > 0 ? (hasN ? N.dec : 1) * dx * du : null, about = (hasN && N.same) || !!est, shown = d || est, ed = d ? (p - 1 / d) * 100 : null, all = n + late;
    if(o.price) o.price.innerHTML = '<div><small>' + (est ? 'Estimated price' : 'FanDuel price') + '</small><b>' + (shown ? (about ? '≈ ' : '') + dam(shown) : '–') + '</b><span>' + (d ? 'all ' + n + ' legs · ' + X.length + ' from other sports multiplied in' : est ? npr + ' leg' + (npr > 1 ? 's' : '') + ' at FanDuel\'s price, ' + nun + ' at our fair price (no book price saved)' : !okN ? 'some NFL legs are priced in the builder' : same ? 'two other-sport legs share a game: only the book prices that' : !n ? 'every game here is over' : 'no book price yet: it fills in when the book posts these legs, checked through the day') + '</span></div>'
      + '<div><small>Model</small><b>' + (p != null && n ? pct(p) : '–') + '</b><span>' + (p != null && n ? 'to hit · fair ' + fair(p) + (ed != null ? ' · edge <i class="e ' + (ed >= 0 ? 'up' : 'dn') + '">' + (ed >= 0 ? '+' : '') + ed.toFixed(1) + '</i>' : '') : '') + '</span></div>';
    if(o.price && LVL.length) o.price.innerHTML = BSLV.tiles(LVL.length);
    if(o.bar) o.bar.textContent = all + ' leg' + (all > 1 ? 's' : '') + (shown ? ' · ' + (est ? '' : 'FD ') + (about ? '≈' : '') + dam(shown) : '');
    if(d && p > 0 && !LVL.length && window.bsOwn) bsOwn({price: o.price, bar: o.bar, ul: o.ul, note: [document.getElementById('bslipBkNote')], legs: (N.legs || []).concat(X), dec: d, p: p});   // owner 12/6: no fair price on the closed bar
    var A = (N.legs || []).filter(function(l){ return ok(l.fd) && goes(l, 'fd'); }), B = X.filter(function(l){ return ok(l.fd) && goes(l, 'fd'); }), pairs = A.concat(B).map(function(l){ return l.fd; });
    /* 12/1: the page has marked its button data-whole - an NFL leg on the slip is one it cannot price, so the button opens the whole slip in the
       Parlay Builder and its note says so. That stands: no partial link is written over it. */
    if(o.send && o.send.getAttribute('data-whole')){ (o.others || []).forEach(function(a){ if(a){ a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); } }); return X.length + late; }
    if(o.send){ if(pairs.length){ o.send.href = 'https://sportsbook.fanduel.com/addToBetslip?' + pairs.map(function(f, i){ return 'marketId[' + i + ']=' + encodeURIComponent(f[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(f[1]); }).join('&'); o.send.removeAttribute('aria-disabled'); }
      else { o.send.href = '#'; o.send.setAttribute('aria-disabled', 'true'); } }
    /* 12/15 (owner: "I want the links too so we can send from our betslip on Betsweep"): DraftKings and Hard Rock carry the other sports'
       legs too, on the NFL rule - the book's button opens only when it has an id for every leg, the NFL ones (as this page priced them, N.legs)
       and the rest. Until 12/15 these two were greyed whenever another sport's leg was on the slip. */
    var subsay = '';   // 12/23: another sport's spread or total a book hangs at another number goes to it at its nearest line, and is named
    /* 12/23 (owner: "Why don't I have hard rock or draft kings available"): a book's button opens with the legs it has, like FanDuel's,
       and the note names the rest to add by hand there. Off only when it has none of them. */
    (o.others || []).forEach(function(a, i){ if(!a) return; var b = i === 0 ? 'dk' : 'hr', nm = b === 'dk' ? 'DraftKings' : 'Hard Rock', NL = N.legs || [];
      var bkAt = function(l){ var v = l[b]; if(BKID(v)) return l[b + 'x'] != null ? [v[0], v[1], l[b + 'x']] : v; return !lv(l) && window.bsXAlt && l.sp !== 'nfl' ? bsXAlt.near(l, b) : null; };
      var okN = NL.filter(function(l){ return BKID(l[b]) && goes(l, b); }), okX = X.filter(function(l){ return goes(l, b) && bkAt(l); }), got = okN.concat(okX),
        lost = X.filter(function(l){ return okX.indexOf(l) < 0; }).concat(NL.filter(function(l){ return okN.indexOf(l) < 0 && !over(l); })), short = n - got.length;
      if(got.length){ a.href = bkUrl(b, got.map(function(l){ return String(bkAt(l)[0]); }).filter(function(x, i, z){ return z.indexOf(x) === i; })); a.removeAttribute('aria-disabled'); a.removeAttribute('hidden'); a.style.display = ''; a.style.opacity = ''; a.title = 'Opens ' + nm + ' with ' + (short > 0 ? got.length + ' of ' + n : 'all ' + n) + ' legs on its betslip';
        if(short > 0) subsay += ' ' + nm + ' opens with ' + got.length + ' of ' + n + ' legs' + (lost.length ? '; add by hand there: ' + lost.map(function(l){ return (l.n || l.name || '') + ' ' + (l.l || l.label || ''); }).join('; ') : '') + '.';
        var sb = (N.subs ? got : okX).filter(function(l){ return bkAt(l)[2] != null; });   /* N.subs: the page has no note of its own for the NFL legs' swaps */
         if(sb.length) subsay += ' ' + nm + ' uses its nearest line for ' + sb.map(function(l){ return l.n + (l.sp === 'nfl' && l.l ? ' ' + l.l : '') + ' (its line ' + bkAt(l)[2] + ')'; }).join('; ') + '.'; }
      else { a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); a.title = nm + ' has none of these legs'; a.style.opacity = '.35'; } });
    if(o.note){ var miss = X.filter(function(l){ return B.indexOf(l) < 0; }).map(function(l){ return l.n + ' ' + l.l; });
      o.note.textContent = (LVL.length ? BSLV.note(LVL.map(lvt)) : '') + (late ? late + ' leg' + (late > 1 ? 's are' : ' is') + ' from a game that is over: left out of the price and the book links. ' : '') + (pairs.length ? 'Opens FanDuel with ' + pairs.length + ' of ' + n + ' legs in your betslip at FanDuel\'s current price' : 'FanDuel has not posted these legs yet (we check from early morning and through the day)') + (N.count > A.length ? ' (' + (N.count - A.length) + ' NFL leg' + (N.count - A.length > 1 ? 's' : '') + ' not linkable here)' : '') + (miss.length ? '. Add by hand: ' + miss.join('; ') : '') + '. Read every leg there and set your stake.' + subsay; }
    return X.length + late; }
  document.addEventListener('click', function(e){ var jb = e.target.closest && e.target.closest('.spjump button[data-jsp]');
    if(jb && !jb.closest('#bslipJump')){ var ul = jb.parentNode.nextElementSibling, li = ul && ul.querySelector('li.l2[data-sp="' + jb.getAttribute('data-jsp') + '"]'); if(li){ try { li.scrollIntoView({block: 'center', behavior: 'smooth'}); } catch(e2){ li.scrollIntoView(); } li.classList.remove('jmp'); void li.offsetWidth; li.classList.add('jmp'); } return; }
    var lb = e.target.closest && e.target.closest('.xlad > button[data-d]'); if(lb){ e.preventDefault(); e.stopPropagation(); if(!lb.disabled) shift(lb.parentNode.getAttribute('data-x'), +lb.getAttribute('data-d'), true); return; }
    var x = e.target.closest && e.target.closest('.x[data-xid]'); if(!x) return; e.preventDefault(); e.stopPropagation(); var id = x.getAttribute('data-xid'); if(id.indexOf('nfl|') === 0){ var S = window.bsSlip; if(S) S.put(S.get().filter(function(k){ return k !== id.slice(4); })); if(cur && cur.rerender) cur.rerender(); return; } save(legs().filter(function(l){ return l.id !== id; })); if(cur && cur.rerender) cur.rerender(); }, true);
  document.addEventListener('input', function(e){ var r = e.target; if(!r || !r.matches || !r.matches('input.xladr')) return; var w = r.closest('.xlad'), id = w.getAttribute('data-x'), l = legs().filter(function(q){ return q.id === id; })[0], A = l && window.bsXAlt && window.bsXAlt.of(l), b = w.querySelector(':scope > b');
    if(A && A[+r.value] && b){ b.textContent = window.bsXAlt.lab(A[+r.value]); r.setAttribute('aria-valuetext', b.textContent); } });
  document.addEventListener('change', function(e){ var r = e.target; if(!r || !r.matches || !r.matches('input.xladr')) return; shift(r.closest('.xlad').getAttribute('data-x'), +r.value, false); });
  window.addEventListener('storage', function(e){ if(e.key === XK && cur && cur.rerender) cur.rerender(); });
  /* an NFL page's own slip holds other sports' legs too: when it is saved or marked placed there, the whole slip is one record in bs_xslips
     (sport_slip.JS keep() writes the same shape from a sport page). o: {placed, odds, wager, w, nfl: [{k, n, l, p, o, g, gk}]} */
  function keep(o){ o = o || {}; var X = legs(), N = (o.nfl || []).map(function(l){ var x = {id: 'nfl|' + l.k, k: l.k, sp: 'nfl', n: l.n, l: l.l, p: l.p, g: l.g || null, gk: l.gk || '', ko: null}; if(l.lv) x.lv = 1; else if(l.o) x.o = l.o; return x; });
    if(!X.length) return null; var list = []; try { list = JSON.parse(localStorage.getItem('bs_xslips') || '[]'); if(!Array.isArray(list)) list = []; } catch(e){ list = []; }
    var p = 1; N.concat(X).forEach(function(l){ p *= l.p; }); if((o.nfl || []).some(function(l){ return l.lv; }) || X.some(lv)) p = 0;   // 12/26: no chance of ours on a slip with a live leg
    var rec = {id: 'x' + Date.now().toString(36), name: 'Slip ' + (list.length + 1) + (o.odds != null ? ' · ' + (o.odds > 0 ? '+' : '') + o.odds : ''), odds: o.odds != null ? o.odds : null, fair: p > 0 && p <= 1 ? Math.round(p * 10000) / 10000 : null, saved: Date.now(),
      legs: N.concat(X.map(function(l){ var x = {id: l.id, sp: l.sp, n: l.n, l: l.l, p: l.p, g: l.g, gk: l.gk, ko: l.ko || null}; if(lv(l)) x.lv = 1; else if(l.o) x.o = l.o; if(l.fd) x.fd = l.fd; ['dk', 'hr', 'dkx', 'hrx'].forEach(function(k){ if(l[k] != null) x[k] = l[k]; }); return x; }))};
    if(o.placed) rec.placed = Date.now(); if(o.wager > 0) rec.wager = Math.round(o.wager * 100) / 100; if(N.length && o.w) rec.w = o.w;
    list.push(rec); if(list.length > 200) list = list.slice(-200);
    try { localStorage.setItem('bs_xslips', JSON.stringify(list)); } catch(e){ return null; } return rec; }
  window.BSX = {legs: legs, count: function(){ return legs().length; }, clear: function(){ save([]); }, mirror: mirror, paint: paint, keep: keep};
})();