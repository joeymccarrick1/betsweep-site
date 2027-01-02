
(function(){
  // ---- page betslip: the parlay builder's slip, on the boards. Legs are stored by key (player|market|line) so the two pages share one slip. ----
  // owner 10/28: pages with no priced slip data (fantasy, trade, first TD, DFS, season) still show the shared slip by name, so the
  // count and the legs read the same everywhere; only pages with __BSL price it
  if(document.querySelector('.slipwrap')){ var own = document.getElementById('bslip'); if(own) own.remove(); return; }   // owner 10/29: the parlay builder has its own slip (prices every leg, sends to FanDuel) - never stack the page slip on top of it
  var D = window.__BSL || {legs: [], week: +((window.__BS || {}).week || window.__BSW)};
  if(!D.week){ try { var mx = 0; for(var i = 0; i < localStorage.length; i++){ var mw = /^bs_slipk_w(\d+)$/.exec(localStorage.key(i)); if(mw) mx = Math.max(mx, +mw[1]); } D.week = mx; } catch(e){} }   // pages with no week (season): the newest slip
  if(!D.week) return;
  var legs = D.legs || [], byKey = {}; legs.forEach(function(l){ byKey[l.k] = l; if(l.wf && !l.w) l.w = (l.fl || []).filter(function(f){ return f[0] === 'bad'; }).map(function(f){ return f[2]; }).join('; '); });
  var KEY = 'bs_slipk_w' + D.week, sel = [];
  D.corr = D.corr || {}; D.glcorr = D.glcorr || {}; D.gsort = D.gsort || {};   // pages with no slip data of their own (first TD, DFS, season, team, trade)
  /* owner 12/5 11:00 PM: "I should be able to see the ML bet on the boards page betslip too. The same betslip should be on every single page
     across all sports across the whole site." This slip held only the legs behind this page's own Add buttons, so a leg added anywhere else
     (a moneyline, an under, a deep rung) sat here unpriced, and its price was this page's own sum (+1604 here, +1810 on every other page for
     the same seven legs). Now every leg also comes from the one legs file every other page prices from (/b/slip.json, window.bsSlip -
     slipdrawer.py: the Parlay Builder's legs), and the slip's price and chance are the builder's own (bsSlip.quote): the same legs and the
     same numbers as the Parlay Builder, the betslip sheet and the other sports' slips. What only this page has stays: its flags, ladders and
     other books. Until the file is in (or with no file) the slip is priced as before. */
  var SH = false, SHC = {}, SHGO = false;
  var SHORTM = {'Passing Yards': 'Pass yds', 'Rushing Yards': 'Rush yds', 'Receiving Yards': 'Rec yds', 'Receptions': 'Rec', 'Longest Reception': 'Long rec', 'Rush + Rec Yards': 'Rush + rec yds', 'Passing TDs': 'Pass TDs', 'Moneyline': 'ML'};
  function shOn(){ var B = window.bsSlip; return !!(B && B.load && B.leg && B.quote && +B.week === +D.week); }
  function shLeg(k, g){ if(!SH) return null; var ck = k + '@' + (g || ''); if(Object.prototype.hasOwnProperty.call(SHC, ck)) return SHC[ck]; var B = window.bsSlip, r = null; try { r = B.leg(k, g || null); } catch(e){ r = null; }   // a total's game (12/5): its own game's total, not the first game's with that number
    if(!r){ SHC[ck] = null; return null; }
    var gs = String(r.g || '').split('-'), b = B.bk ? B.bk(k, r.g) : null, base = /^Under /.test(r.m) ? r.m.slice(6) : r.m, side = r.gl && r.gl.k === 'M' ? r.gl.side : '';
    var l = {k: k, pl: r.pl, m: r.m, ms: SHORTM[base] || base, ln: r.ln != null && r.ln !== '' ? +r.ln : (+r.n || 1), o: +r.o, p: +r.p, bk: +r.bk, e: +r.p - +r.bk, g: r.g, c: r.c || '', gl: r.gl || null, src: r.bsrc ? 'cons' : 'fd', bsrc: r.bsrc || 0,
      tm: side || r.tm, opp: (side || r.tm) === gs[0] ? gs[1] : gs[0], side: side, fd: b && b[0] && b[1] ? {m: String(b[0]), s: String(b[1])} : null, w: '', ko: B.ko ? B.ko(r.g) : null, nm: r.nm ? 1 : 0, sh: 1};
    if(b){ var bks = {}; [['dk', b[2]], ['hr', b[3]]].forEach(function(x){ var v = x[1]; if(v && v.length === 2 && v[0]) bks[x[0]] = {s: v[0], o: v[1]}; }); if(bks.dk || bks.hr) l.bks = bks; }
    SHC[ck] = l; return l; }
  // a slip key's leg: this page's own (with the legs file's price and chance on it, so every page shows the same numbers), else the legs file's
  function legFor(k, g){ var l = byKey[k]; if(!SH) return l || null; var want = g ? [g] : (/\|Total\|/.test(k) ? gmap()[k] : null), s = shLeg(k, want && want.length ? want[0] : null); if(!s) return l || null;
    if(want && want.length && s.g && want.indexOf(s.g) < 0) return l || null;   // a total on record for a game the legs file has no such total in
    if(l){ if(l.g && s.g && l.g !== s.g) return l; l.p = s.p; l.bk = s.bk; l.o = s.o; l.e = s.e; l.c = l.c || s.c; if(s.fd && !(l.fd && l.fd.m && l.fd.s)) l.fd = s.fd; if(!l.ko && s.ko) l.ko = s.ko; l.sh = 1; return l; }
    return s; }
  function shStart(){ if(SH || SHGO || !sel.length) return;
    if(!shOn()){ if(!shStart.wait && !window.__bsNoSh){ shStart.wait = 1; var n = 0, t = setInterval(function(){ if(shOn() || ++n > 60){ clearInterval(t); shStart.wait = 0; if(shOn()) shStart(); else window.__bsNoSh = 1; } }, 100); } return; }   // the site's script (bsSlip) comes after this one
    SHGO = true;
    window.bsSlip.load().then(function(sd){ if(!sd) return; SH = true; SHC = {}; TGT.last = null; var gs = sd.gs || {}; Object.keys(gs).forEach(function(g){ if(!D.gsort[g]) D.gsort[g] = gs[g]; }); render();
      if(window.bsSlip.books) window.bsSlip.books().then(function(bk){ if(bk){ SHC = {}; render(); } }); }).catch(function(){}); }
  // the slip's price and chance, the Parlay Builder's own, when every leg on it is in the legs file at the game this page has for it
  function shQuote(ls){ if(!SH || !ls.length || ls.length !== sel.length || ls.some(function(l){ return !l.sh; })) return null;
    var q = null; try { q = window.bsSlip.quote(sel); } catch(e){ q = null; } if(!q || !q.price || q.bad.length || q.legs.length !== ls.length || !(q.dec > 1) || !(q.p > 0)) return null;
    var gOf = {}; ls.forEach(function(l){ gOf[l.k] = l.g; }); if(q.legs.some(function(x){ return gOf[x.k] !== x.g; })) return null;
    return {dec: q.dec, p: q.p, same: !!q.same}; }
  // audit 11/10: a game total's key ("Over 40.5|Total|41") is the same for every game with that number - three Week 10 games had 40.5 as
  // their main total. The Parlay Builder records which game the user picked (bs_slipg_w<W>: {key: [gid, ...]}). Here: a key whose game on
  // record is not this page's leg is not ours - it shows as a leg to price in the builder, not as another game's total at another price -
  // and adding or removing a total on this page keeps that record in step, so the builder opens the same game.
  var GKEY = 'bs_slipg_w' + D.week, ALLG = {}, PENDG = {}; legs.forEach(function(l){ (ALLG[l.k] = ALLG[l.k] || {})[l.g || ''] = l; });
  function gmap(){ try { var g = JSON.parse(localStorage.getItem(GKEY) || '{}'); return g && typeof g === 'object' && !Array.isArray(g) ? g : {}; } catch(e){ return {}; } }
  function gsync(){ var g = gmap(); byKey = {}; Object.keys(ALLG).forEach(function(k){ var m = ALLG[k], gs = Object.keys(m), want = g[k], l;
      if(want && want.length && gs.some(function(x){ return x; })) l = m[want[0]];   // a game is on record: that game's leg, or this key is not ours
      else l = m[gs[gs.length - 1]];                                                 // nothing on record: the last leg with that key, as before
      if(l) byKey[k] = l; }); }
  function load(){ try { sel = JSON.parse(localStorage.getItem(KEY) || '[]'); if(!Array.isArray(sel)) sel = []; } catch(e){ sel = []; } sel = sel.filter(function(k){ return typeof k === 'string' && k; }); gsync(); }   // 12/5: a stray null in the list no longer stops the slip
  function save(){ try { localStorage.setItem(KEY, JSON.stringify(sel));
      var g = gmap(), ch = false;
      Object.keys(g).forEach(function(k){ if(sel.indexOf(k) < 0){ delete g[k]; ch = true; } });   // a key that left the slip forgets its game
      sel.forEach(function(k){ var m = ALLG[k]; if(!m || g[k]) return; var gs = Object.keys(m).filter(function(x){ return x; }), l = m[gs[gs.length - 1]];
        if(l && l.gl && l.m === 'Total'){ g[k] = [PENDG[k] || l.g]; ch = true; } });   // a total added here means the game of the card it was tapped on (when this page has no leg for that game, the builder prices it)
      PENDG = {};
      if(ch){ if(Object.keys(g).length) localStorage.setItem(GKEY, JSON.stringify(g)); else localStorage.removeItem(GKEY); gsync(); } } catch(e){} }
  function $(s, r){ return (r||document).querySelector(s); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(ch){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]; }); }
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  function dec(o){ return o > 0 ? 1 + o/100 : 1 + 100/(-o); }
  function toAm(p){ if(p <= 0 || p >= 1) return '—'; return p < 0.5 ? '+' + Math.round((1/p - 1) * 100) : '-' + Math.round(p/(1-p) * 100); }
  function decToAm(d){ return d >= 2 ? '+' + Math.round((d-1)*100) : '-' + Math.round(100/(d-1)); }
  function pc(p){ return Math.round(p*100) + '%'; }
  function isTD(l){ return l.m === 'Anytime TD' || l.m === 'First TD'; }
  function legText(l){ if(l.gl) return l.pl; return l.pl + ' ' + (l.m === 'First TD' ? 'first TD' : isTD(l) ? 'anytime TD' : /^\d\+ TD$/.test(l.m) ? l.m : /^Under /.test(l.m) ? 'under ' + l.ln + ' ' + l.ms.toLowerCase() : l.ms.toLowerCase() + ' ' + Math.round(l.ln) + '+'); }
  function nppf(p){ var a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00],b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01],c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00],d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00],q,r;
    if(p<0.02425){q=Math.sqrt(-2*Math.log(p));return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    if(p>1-0.02425){q=Math.sqrt(-2*Math.log(1-p));return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    q=p-0.5;r=q*q;return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1); }
  function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  // game lines in one game are thresholds on the same margin / total: same kind + same side move together, opposite sides can't both hit
  function glProp(gl, pl){ var r = (D.glcorr || {})[pl.c]; if(!r) return 0; if(gl.gl.k === 'M') return gl.gl.side === pl.tm ? r.margin : -r.margin; return gl.gl.side === 'OVER' ? r.total : -r.total; }
  function corr(l1, l2){ if(l1.g !== l2.g) return 0; if(l1.gl && l2.gl) return l1.gl.k !== l2.gl.k ? 0 : (l1.gl.side === l2.gl.side ? 0.999 : -0.999); if(l1.gl) return glProp(l1, l2); if(l2.gl) return glProp(l2, l1); if(!l1.c || !l2.c) return 0; var rel = l1.pl === l2.pl ? 'SP' : (l1.tm === l2.tm ? 'TM' : 'OPP'); var k = [l1.c, l2.c].sort(); return D.corr[rel + '|' + k[0] + '|' + k[1]] || 0; }
  function chol(C){ var n = C.length, L = []; for(var i=0;i<n;i++){ L.push(new Array(n).fill(0)); for(var j=0;j<=i;j++){ var s=0; for(var k=0;k<j;k++) s += L[i][k]*L[j][k]; L[i][j] = (i===j) ? Math.sqrt(Math.max(C[i][i]-s, 1e-9)) : (C[i][j]-s)/L[j][j]; } } return L; }
  function bookLegs(ls){ var f = ls.filter(function(l){ return l.m === 'First TD'; }); return f.length ? ls.filter(function(l){ return !(l.m === 'Anytime TD' && f.some(function(x){ return x.pl === l.pl; })); }) : ls; }
  /* owner 11/24 ("This bet is actually +2924 on FanDuel"): this slip showed the legs multiplied (+8204) for eight legs of one game. FanDuel
     does not pay that on a same-game slip. Same estimate as the builder (sgp.py, build_builder.py slipPrice): for each game with two or
     more legs, exp(-c (n-1)^p) / FanDuel's own implied chances joined with our same-game correlations; one leg per game still multiplies. */
  function slipDec(ls){ var bl = bookLegs(ls), by = {}, order = [], mult = 1, d = 1, lg = 0, same = false, S = D.sgp || {}, c = S.c != null ? S.c : 0.00146, pw = S.p || (D.sgp ? 2 : 3);
    bl.forEach(function(l){ if(!by[l.g]){ by[l.g] = []; order.push(l.g); } by[l.g].push(l); mult *= dec(l.o); });
    order.forEach(function(g){ var v = by[g]; if(v.length < 2){ d *= dec(v[0].o); return; }
      var pb = joint(v.map(function(l){ var x = Object.create(l); x.p = l.bk != null ? l.bk : 1 / dec(l.o); return x; }));
      if(!(pb > 0)){ v.forEach(function(l){ d *= dec(l.o); }); return; }
      var dg = S.dog ? v.filter(function(l){ return (l.bk != null ? l.bk : 1 / dec(l.o)) < (S.dog_under || 0.45); }).length : 0;
      var m80 = S.spread ? S.spread[v.length <= 4 ? '2-4' : v.length <= 6 ? '5-6' : '7+'] : 0; if(m80 && m80 >= (S.show || 0.2)) lg += m80 * m80;
      same = true; d *= Math.max(1.01, Math.exp(-c * Math.pow(v.length - 1, pw) - (dg ? S.dog * dg : 0)) / pb); });
    var sd = Math.sqrt(lg);
    return {d: same ? d : mult, mult: mult, same: same, rng: same && sd > 0 ? [Math.max(1.01, d / Math.exp(sd)), d * Math.exp(sd)] : null}; }
  function joint(ls){
    var ftd = ls.filter(function(l){ return l.m === 'First TD'; });
    for(var a = 0; a < ftd.length; a++) for(var b = a + 1; b < ftd.length; b++) if(ftd[a].g === ftd[b].g) return 0;
    if(ftd.length) ls = ls.filter(function(l){ return !(l.m === 'Anytime TD' && ftd.some(function(f){ return f.pl === l.pl; })); });
    var n = ls.length; if(!n) return 0;
    var z = ls.map(function(l){ return nppf(Math.min(0.995, Math.max(0.005, l.p))); });
    var C = [], anyCorr = false;
    for(var i=0;i<n;i++){ C.push([]); for(var j=0;j<n;j++){ C[i][j] = i===j ? 1 : corr(ls[i], ls[j]); if(i!==j && C[i][j]) anyCorr = true; } }
    if(!anyCorr) return ls.reduce(function(a,l){ return a*l.p; }, 1);
    var L = chol(C), R = rng(7), N = 20000, hits = 0, g = new Array(n);
    for(var t=0;t<N;t++){ for(var i=0;i<n;i++){ var u1 = R() || 1e-9, u2 = R(); g[i] = Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2); }
      var ok = true; for(var i=0;i<n && ok;i++){ var x = 0; for(var j=0;j<=i;j++) x += L[i][j]*g[j]; if(x > z[i]) ok = false; } if(ok) hits++; }
    return hits / N;
  }
  function started(l){ return !!(l && l.ko && Date.now() >= l.ko); }
  /* 12/26 (owner: "Is there a way for us to be able send it. To the sportsbooks even when a game starts?"): livesend.py. During the game a leg
     stays on the slip marked LIVE, with no price or chance of ours, and goes on the links of the books that take it; after it, as before */
  function live(l){ return !!(started(l) && window.BSLV && BSLV.live(l.ko, 'nfl')); }
  function over(l){ return started(l) && !live(l); }
  function lvids(l){ return live(l) && BSLV.sub ? BSLV.sub(l, BSLV.q(l, 'nfl'), 'b') : l; }   // a live leg goes out with the ids the books use now
  function goes(l, b){ return !started(l) || !!(window.BSLV && BSLV.to(b, l.ko, 'nfl') && (b === 'fd' || bookPick(l, b))); }
  function lvText(l){ return l.gl ? l.pl + ' ' + l.m : legText(l); }
  // Lock every scorecard whose game has kicked off: status badge (FINAL with the score once the feed has it, LIVE for ~4 hours, else STARTED), locked Add buttons, players marked played.
  // Finished games sink: scorecards (and their jump links) whose game is final move below the games still to come or in progress, in kickoff order.
  // Live status: badge on the scoreboard (LIVE · Q3 8:12 / FINAL) and a ticker under it (score, possession, down & distance, last play) from ESPN's scoreboard.
  function applyLive(m){
    document.querySelectorAll('.card[data-ko]').forEach(function(card){
      var s = m[card.id]; if(!s) return;
      var parts = card.id.split('-'), g = {a: parts[0], b: parts[1]};
      var hd = card.querySelector('.hd'), b = hd && hd.querySelector('.gstat');
      if(s.st === 'pre'){ if(b) b.remove(); }
      else { if(hd && !b){ b = document.createElement('span'); b.className = 'gstat'; hd.appendChild(b); }
        var fin = s.st === 'post', sc = (s.sa != null && s.sa !== '') ? g.a + ' ' + s.sa + '–' + s.sb + ' ' + g.b : (s.finTxt || '');
        b.classList.toggle('live', !fin); b.textContent = fin ? 'Final' + (sc ? ' · ' + sc : '') : 'Live' + (s.det && !s.nofeed ? ' · ' + s.det : ''); }
      card.classList.toggle('done', s.st === 'post'); card.classList.toggle('live', s.st === 'in');
      var tk = card.querySelector(':scope > .tick');
      var html = window.BSLive.tickHtml(g, s);
      if(html){ if(!tk){ tk = document.createElement('div'); tk.className = 'tick'; tk.setAttribute('aria-live', 'polite'); hd.insertAdjacentElement('afterend', tk); } tk.innerHTML = html; tk.hidden = false; tk.classList.toggle('final', s.st === 'post'); }
      else if(tk) tk.hidden = true;
    });
    sinkPlayed();
  }
  // 11/16: finished games fold. While a game is still to come, the finished scorecards sit inside "N games already played" at the foot
  // of the grid (closed until the reader opens it, or a link asks for one of them); when nothing is left to play there is no fold and
  // every card is in the grid in kickoff order. Cards are only moved when they are out of place, so the minute-by-minute live update
  // does not disturb an open card.
  function sinkPlayed(){
    var grid = document.querySelector('.grid'); if(!grid) return;
    var cards = [].slice.call(grid.querySelectorAll('.card[data-ko]'));   // in the grid or in its fold
    cards.forEach(function(c, i){ if(c.dataset.ord == null) c.dataset.ord = i; });
    cards.sort(function(x, y){ return (+x.dataset.ord) - (+y.dataset.ord); });
    // 11/28 (owner: "Yes all of them" - your team on Boards, Live and News): the reader's team, chosen on Today or My BetSweep and kept on
    // this device (bs_fav), has its board first among the games still to come (and first among the finals), a "Your team" tag on its
    // kickoff line, and its chip first in the row. A team with no game this week changes nothing.
    var fav = ''; try { fav = localStorage.getItem('bs_fav') || ''; } catch(e){}
    var mine = function(id){ return !!fav && String(id || '').split('-').indexOf(fav) >= 0; }, favFirst = function(a){ return a.filter(function(c){ return mine(c.id); }).concat(a.filter(function(c){ return !mine(c.id); })); };
    /* the sweep is fitted to the letters themselves (the AWAY / HOME word is part of the same box): ring left of the first, arrow past the last */
    function fitSweep(b){ var sw = b.querySelector('.bssw'), tn = [].filter.call(b.childNodes, function(n){ return n.nodeType === 3 && n.nodeValue.trim(); })[0]; if(!sw || !tn) return; var rg = document.createRange(); rg.selectNodeContents(tn);
      var r = rg.getBoundingClientRect(), br = b.getBoundingClientRect(), z = b.offsetWidth ? br.width / b.offsetWidth : 1; if(!r.width || !z) return;
      /* the letters' cap height is about 70% of the line box, from 16% down; the traced drawing (owner's tiles) has them in x 108-523, y 60-229 of 653 x 304.
         Two-letter names keep most of the loop's width, as on his NE / SF tiles: the horizontal scale never drops below 0.8 of the vertical one.
         The room the loop needs either side of the letters goes into --swl / --swr, which the header uses as margins, then the letters are measured again. */
      var tw = r.width / z, ty = (r.top - br.top) / z + r.height / z * 0.16, th = r.height / z * 0.70, sy = th / 169, sx = Math.max(tw / 415, sy * 0.8), lo = 315.5 * sx - tw / 2, ro = 337.5 * sx - tw / 2;
      b.style.setProperty('--swl', Math.max(4, lo + 3).toFixed(1) + 'px'); b.style.setProperty('--swr', Math.max(4, ro + 4).toFixed(1) + 'px');
      r = rg.getBoundingClientRect(); br = b.getBoundingClientRect(); ty = (r.top - br.top) / z + r.height / z * 0.16; var cx = (r.left - br.left) / z + tw / 2;
      sw.style.left = (cx - 315.5 * sx) + 'px'; sw.style.width = (653 * sx) + 'px'; sw.style.top = (ty - 60 * sy) + 'px'; sw.style.height = (304 * sy) + 'px'; sw.style.right = 'auto'; sw.style.bottom = 'auto'; }
    /* owner 11/28 7:33 PM: on a phone a three-letter winner plus its sweep can push AWAY into HOME - drop the two small words on that card (the sweep keeps its room) */
    function bsTight(h){ h.classList.remove('bstight', 'bstight2'); var sws = h.querySelectorAll('.bssw'); [].forEach.call(sws, function(s){ s.style.display = 'none'; }); var o = function(){ var x = h.querySelector(':scope > .tm.a b'), y = h.querySelector(':scope > .tm.b b'), hr = h.getBoundingClientRect(); if(x && y && x.getBoundingClientRect().right + 6 > y.getBoundingClientRect().left) return true;
      return [].some.call(h.querySelectorAll(':scope > .tm > .badge'), function(g){ var r = g.getBoundingClientRect(); return r.width && (r.right > hr.right + 1 || r.left < hr.left - 1); }); };   /* 10:31 PM: a logo pushed off the card counts too */ if(o()) h.classList.add('bstight'); [].forEach.call(sws, function(s){ s.style.display = ''; }); }
    if(!window.__bsSwFit){ window.__bsSwFit = 1; var refit = function(){ [].forEach.call(document.querySelectorAll('.card > .hd .tm.win b'), fitSweep); [].forEach.call(document.querySelectorAll('.card > .hd.hmh'), function(h){ if(h.querySelector('.tm.win')) bsTight(h); }); [].forEach.call(document.querySelectorAll('.card > .hd .tm.win b'), fitSweep); };
      try { document.fonts.ready.then(refit); } catch(e){} window.addEventListener('resize', refit); setTimeout(refit, 700); }
    /* owner 11/28 2:27 PM: no "Your team" tag on the kickoff line - a little sweep under the team's own name in the header instead */
    cards.forEach(function(c){ var m = mine(c.id); c.classList.toggle('myteam', m);
      /* owner 11/28 4:43 PM: your team gets a gold star beside its name (the sweep now marks the team the model projects to win) */
      [].forEach.call(c.querySelectorAll(':scope > .hd .tm'), function(t){ var b = t.querySelector('b'), tx = b ? (b.getAttribute('data-t') || [].filter.call(b.childNodes, function(n){ return n.nodeType === 3; }).map(function(n){ return n.nodeValue; }).join('').trim()) : '', on = m && tx === fav, st = t.querySelector('.bsstar'); t.classList.toggle('bsmine', on);
        if(on && !st){ b.insertAdjacentHTML('afterbegin', '<i class="bsstar" role="img" aria-label="Your team">\u2605</i>'); fitSweep(b); } else if(!on && st) st.remove(); }); });
    [].forEach.call(document.querySelectorAll('.card > .hd .tm.win b'), fitSweep); [].forEach.call(document.querySelectorAll('.card > .hd.hmh'), function(h){ if(h.querySelector('.tm.win')) bsTight(h); }); [].forEach.call(document.querySelectorAll('.card > .hd .tm.win b'), fitSweep);
    var up = favFirst(cards.filter(function(c){ return !c.classList.contains('done'); })), dn = favFirst(cards.filter(function(c){ return c.classList.contains('done'); }));
    var before0 = sinkPlayed.ran ? null : [].slice.call(grid.querySelectorAll('.card[data-ko]'))[0];
    var fold = grid.querySelector(':scope > details.bdone'), same = function(x, y){ return x.length === y.length && !x.some(function(c, i){ return c !== y[i]; }); };
    if(up.length && dn.length && !document.body.classList.contains('render')){
      var made = !fold;
      if(!fold){ fold = document.createElement('details'); fold.className = 'bdone'; fold.innerHTML = '<summary><b></b> <small>finals, graded parlays and projections</small></summary><div class="bdgrid"></div>'; grid.appendChild(fold); }
      var box = fold.querySelector('.bdgrid'), open = fold.open;
      if(!same([].slice.call(grid.querySelectorAll(':scope > .card[data-ko]')), up)) up.forEach(function(c){ grid.insertBefore(c, fold); });
      if(!same([].slice.call(box.children), dn)){ dn.forEach(function(c){ if(c.parentNode !== box && c.classList.contains('expanded')) open = true; box.appendChild(c); }); }   // a card the reader has open is not folded out of sight
      if(grid.lastElementChild !== fold) grid.appendChild(fold);
      fold.querySelector('summary b').textContent = dn.length + ' game' + (dn.length === 1 ? '' : 's') + ' already played';
      // only when the fold is first made (the page arrived on a link to a finished game): later the reader's own open / closed choice stands
      var h = made && location.hash && document.getElementById(location.hash.slice(1)), jump = !!(h && fold.contains(h));
      if(jump) open = true;
      if(open && !fold.open) fold.open = true;
      if(jump) h.scrollIntoView({block: 'start'});
    } else {
      if(fold){ [].slice.call(fold.querySelectorAll('.card[data-ko]')).forEach(function(c){ grid.insertBefore(c, fold); }); fold.remove(); }
      var want = up.concat(dn);
      if(!same([].slice.call(grid.querySelectorAll(':scope > .card[data-ko]')), want)) want.forEach(function(c){ grid.appendChild(c); });
    }
    var nav = document.querySelector('nav.nav'); if(!nav) return;
    var links = [].slice.call(nav.querySelectorAll('a[href^="#"]')).filter(function(a){ return a.getAttribute('href') !== '#summary'; });
    var played = {}; cards.forEach(function(c){ if(c.classList.contains('done')) played[c.id] = 1; });
    links.forEach(function(a, i){ if(a.dataset.ord == null) a.dataset.ord = i; a.classList.toggle('played', !!played[a.getAttribute('href').slice(1)]); a.classList.toggle('bsfav', mine(a.getAttribute('href').slice(1))); });
    var rank = function(a){ return (a.classList.contains('played') ? 1000 : 0) + (a.classList.contains('bsfav') ? -500 : 0) + (+a.dataset.ord); };
    links.sort(function(x, y){ return rank(x) - rank(y); }).forEach(function(a){ nav.appendChild(a); });
    // the page arrived on a link to a game and the reader's own board has just moved above it: keep the game that was asked for in place
    if(!sinkPlayed.ran){ sinkPlayed.ran = true; var h0 = location.hash && document.getElementById(location.hash.slice(1));
      if(h0 && before0 && [].slice.call(grid.querySelectorAll('.card[data-ko]'))[0] !== before0 && h0.classList.contains('card')) h0.scrollIntoView({block: 'start'}); }
  }
  window.addEventListener('storage', function(e){ if(e.key === 'bs_fav') sinkPlayed(); });
  function lockGames(){
    var now = Date.now();
    document.querySelectorAll('.card[data-ko]').forEach(function(card){
      var ko = +card.dataset.ko; if(!ko || now < ko) return;
      card.classList.add('started'); var lv = !!(window.BSLV && BSLV.live(ko, 'nfl')) && !card.classList.contains('done'); card.classList.toggle('lv', lv); if(lv) return;   // 12/26: while the game is on its bets can still go on the slip
      card.querySelectorAll('.addbs').forEach(function(btn){ var ks = (btn.dataset.k || '').split('||'); if(ks.every(function(k){ return sel.indexOf(k) < 0; })){ btn.disabled = true; if(btn.classList.contains('addmini')) btn.style.display = 'none'; else btn.innerHTML = 'Kicked off'; btn.title = 'This game has kicked off'; } });
    });
  }
  // Other books: a leg goes to DraftKings / Hard Rock at its exact rung when the book posts it (l.bks[b]), otherwise at the book's nearest line (l.ba[b], hrswap.py / glbooks.py); the slip stays priced at FanDuel and the note says what was substituted.
  var BN = {dk: 'DraftKings', hr: 'Hard Rock'};
  function bookPick(l, b){ l = lvids(l); if(l.bks && l.bks[b]) return {s: l.bks[b].s, o: l.bks[b].o, sub: false}; if(l.ba && l.ba[b]) return {s: l.ba[b].s, o: l.ba[b].o, ln: l.ba[b].ln, far: l.ba[b].far, sub: true}; return null; }
  function subName(l, x){ if(l.gl){ var sd = l.gl.side; return l.m === 'Total' ? (sd === 'OVER' ? 'Over ' : 'Under ') + x.ln : sd + ' ' + (x.ln > 0 ? '+' : '') + x.ln; } return l.pl + (/^Under /.test(l.m) ? ' under ' + x.ln : ' ' + x.ln + '+'); }
  function pnSlug(n){ return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }   // owner 11/29 10:57 PM: a player's name in the slip opens his page (same rule as plydata.slugify)
  function legName(l){ return l.pl + (l.gl ? '' : isTD(l) ? ' anytime TD' : l.m === 'First TD' ? ' first TD' : /^\d\+ TD$/.test(l.m) ? ' ' + l.m : /^Under /.test(l.m) ? ' under ' + l.ln + ' ' + String(l.ms || '').toLowerCase() : ' ' + Math.round(l.ln) + '+ ' + String(l.ms || '').toLowerCase()); }
  function bookNote(ls){ var el = $('#bslipBkNote'); if(!el) return; var out = []; ls = ls.filter(function(l){ return !over(l); });
    ['dk', 'hr'].forEach(function(b){ if(!ls.some(function(l){ return bookPick(l, b); })) return;
      var miss = ls.filter(function(l){ return goes(l, b) && !bookPick(l, b); }), subs = ls.filter(function(l){ var x = goes(l, b) && bookPick(l, b); return x && x.sub; });
      var off = ls.filter(function(l){ return !goes(l, b); }); if(off.length && off.length < ls.length) out.push(BN[b] + ' opens without the live ' + (off.length > 1 ? 'legs' : 'leg') + ': add by hand there ' + off.map(legName).join(', ') + '.');
      /* 12/28 (owner, Hard Rock grey: "at least tell me which leg is messed up. We're supposed to always be able to send"): the book opens with the legs it has */
      if(miss.length && !(window.BSX && BSX.count())) out.push(BN[b] + ' opens with ' + (ls.length - off.length - miss.length) + ' of ' + (ls.length - off.length) + ' legs. It has no line for ' + miss.map(legName).join(', ') + '.');
      if(subs.length) out.push('Send to ' + BN[b] + ' uses its nearest line where it doesn\'t post ours: ' + subs.map(function(l){ var x = bookPick(l, b); return subName(l, x) + ' (' + am(x.o) + ') for ' + (l.gl ? l.pl : /^Under /.test(l.m) ? 'under ' + l.ln : Math.round(l.ln) + '+') + (x.far ? ', a big change' : ''); }).join(', ') + '. The prices and model % on this slip are FanDuel\'s.'); });
    el.innerHTML = out.map(esc).join('<br>'); }
  // ---- ladders (‹ › faders): every rung of a slip player's ladder is in D.legs, keyed like the builder ----
  var GROUPS = {}; legs.forEach(function(l){ if(l.gl) return; var gk = l.pl + '|' + l.m; (GROUPS[gk] = GROUPS[gk] || []).push(l); });
  Object.keys(GROUPS).forEach(function(gk){ GROUPS[gk].sort(function(a,b){ return a.ln - b.ln; }); });
  function ladderOf(l){ if(l.gl) return null; var g = GROUPS[l.pl + '|' + l.m]; return g && g.indexOf(l) >= 0 ? g : null; }   // 12/5: a leg from the legs file at a rung this page does not have gets no fader
  /* owner 12/5 11:28 PM ("I should be able to change the spread with arrows"): a leg's ladder is its keys from the easiest line to the longest,
     from the shared legs file (bsSlip.ladder: a prop's lines, a spread's or a total's alternate lines - ‹ is always the safer line), else this
     page's own rungs */
  function ladKeys(l){ if(!l || isTD(l) || l.m === 'First TD' || /^\d\+ TD$/.test(l.m)) return null; var ks = null;
    if(SH && window.bsSlip.ladder){ try { ks = window.bsSlip.ladder(l.k); } catch(e){ ks = null; } } if(ks && ks.length > 1 && ks.indexOf(l.k) >= 0) return ks;
    if(l.gl) return null; var g = ladderOf(l); return g && g.length > 1 ? g.map(function(x){ return x.k; }) : null; }
  function glNum(l){ var v = +l.ln; return l.m === 'Spread' ? (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) : String(v); }
  function fader(l){ var g = ladKeys(l); if(!g) return ''; var i = g.indexOf(l.k); if(i < 0) return '';
    return '<span class="lad" data-k="' + esc(l.k) + '"><button type="button" data-d="-1" ' + (i<=0?'disabled':'') + ' aria-label="easier line">‹</button><b>' + (l.gl ? esc(glNum(l)) : Math.round(l.ln) + '+') + '</b><button type="button" data-d="1" ' + (i>=g.length-1?'disabled':'') + ' aria-label="longer line">›</button>' + ladRange(g.map(function(x){ var y = x === l.k ? l : legFor(x); return y ? (y.gl ? glNum(y) : Math.round(y.ln) + '+') : ''; }), i) + '</span>'; }
  /* owner 12/17 ("Can this be a fader for spreads. All the dots is confusing."): the row of dots under a line is a slider now - drag it along
     the alternate lines (left safer, right pays more); the number shows while it moves and the leg changes on letting go */
  function ladRange(labs, i){ return '<span class="ladf"><input type="range" class="ladr" min="0" max="' + (labs.length - 1) + '" step="1" value="' + i + '" data-i="' + i + '" data-ls="' + esc(labs.join('\u0001')) + '" aria-label="Alt lines: slide to change the line" aria-valuetext="' + esc(labs[i] || '') + '"><span class="ladc"><i>‹ Safer</i><i>Alt lines</i><i>Pays more ›</i></span></span>'; }
  // owner 12/6 1:41 PM ("Sure let's try it and see how it works!"): "Ladder it" under a player prop's line fader opens the ladder sheet
  // (slipdrawer.py, window.bsLadder) when the leg's lines are a real step apart - the sheet's own rule (lgap there)
  var LADGAP = {'Receptions': 1, 'Passing TDs': 1, 'Passing Yards': 25};
  function ladBtn(l){ if(!l || l.gl || isTD(l) || /TD$/.test(l.m) || l.u || /^Under /.test(l.m) || started(l)) return ''; var g = ladKeys(l); if(!g) return '';
    var v = g.map(function(k){ return +String(k).split('|')[2]; }), lo = Math.min.apply(null, v), hi = Math.max.apply(null, v);
    return hi - lo >= (LADGAP[l.m] || Math.max(10, 0.2 * lo)) - 1e-9 ? '<button type="button" class="bsldr" data-k="' + esc(l.k) + '" aria-label="Ladder ' + esc(l.pl + ' ' + String(l.ms || l.m).toLowerCase()) + '">🪜 Ladder it</button>' : ''; }
  function regame(from, to, g){ if(!g) return; var gm = gmap(); delete gm[from]; gm[to] = [g]; try { localStorage.setItem(GKEY, JSON.stringify(gm)); } catch(e){} }   // a total's key names no game: its game goes on record with it
  function fade(k, d){ var l = legFor(k); if(!l) return; var g = ladKeys(l); if(!g) return; var i = g.indexOf(k); if(i < 0) return; var j = Math.max(0, Math.min(g.length-1, i + d)); if(j === i || sel.indexOf(g[j]) >= 0) return;
    if(l.gl){ regame(k, g[j], l.g); gsync(); }
    sel = sel.map(function(x){ return x === k ? g[j] : x; }); save(); render(); }
  /* owner 12/17 4:15 PM ("Need to be able to make this a first TD or multiple TDs or anytime on the betslip"): a TD leg carries a row of pills -
     Anytime, First, 2+, 3+ - for the same player's other TD bets the legs file prices; a tap swaps the leg, so the price, the model's chance and
     the book links all follow. A bet already on the slip is greyed (no double leg). */
  var TDSW = [['Anytime TD', 'Anytime'], ['First TD', 'First TD'], ['2+ TD', '2+ TDs'], ['3+ TD', '3+ TDs']];
  function tdSw(l){ if(!l || l.gl || started(l) || !TDSW.some(function(t){ return t[0] === l.m; })) return '';
    var opts = TDSW.map(function(t){ var k = l.pl + '|' + t[0] + '|1', x = k === l.k ? l : legFor(k); return x && x.o != null && !(x.g && l.g && x.g !== l.g) ? [x.k || k, t[1], x] : null; }).filter(Boolean); if(opts.length < 2) return '';
    return '<span class="tdsw" role="group" aria-label="TD bet: tap to switch">' + opts.map(function(o){ var on = o[0] === l.k;
      return '<button type="button" data-k="' + esc(l.k) + '" data-to="' + esc(o[0]) + '" aria-pressed="' + on + '"' + (!on && sel.indexOf(o[0]) >= 0 ? ' disabled title="Already on your slip"' : '') + '>' + esc(o[1]) + ' <i>' + am(o[2].o) + '</i></button>'; }).join('') + '</span>'; }
  function tdSwap(k, to){ if(!to || k === to || sel.indexOf(k) < 0 || sel.indexOf(to) >= 0 || !legFor(to)) return; sel = sel.map(function(x){ return x === k ? to : x; }); save(); render(); }
  function flagsOf(l){ if(l.fl) return l.fl; var g = ladderOf(l) || []; var src = g.filter(function(x){ return x.fl; })[0]; return src ? src.fl.filter(function(f){ return !/line|hit rate|hits? (at|this)/i.test(f[1] + ' ' + f[2]); }) : []; }
  function flagMark(l){ var fl = flagsOf(l);
    if(l.w) return ' <span class="wf" role="button" tabindex="0" aria-label="flags on this leg" title="Risk flags - tap to read">!</span>';
    if(fl.some(function(f){ return f[0] === 'good'; })) return ' <span class="wf ok" role="button" tabindex="0" aria-label="flags on this leg" title="Good flags - tap to read">✓</span>';
    if(fl.length) return ' <span class="wf nt" role="button" tabindex="0" aria-label="flags on this leg" title="Notes - tap to read">i</span>';
    return ''; }
  function whyBlock(l){ var fl = flagsOf(l); if(!fl.length && !l.w) return '';
    if(!fl.length) fl = l.w.split(';').map(function(t){ return ['bad', 'Risk', t.trim()]; }).filter(function(f){ return f[2]; });
    var nb = fl.filter(function(f){ return f[0] === 'bad'; }).length, ng = fl.filter(function(f){ return f[0] === 'good'; }).length;
    return '<div class="why" hidden><b>Flags on this leg <small>' + nb + ' risk · ' + ng + ' plus · this season only</small></b><ul>' + fl.map(function(f){ return '<li class="' + esc(f[0]) + '"><b>' + esc(f[1]) + '</b> ' + esc(f[2]) + '</li>'; }).join('') + '</ul></div>'; }
  function bookParlay(ls, k){ var d = 1, n = 0; ls.forEach(function(l){ var x = k === 'fd' ? {o: l.o} : bookPick(l, k); if (x && x.o != null){ d *= dec(x.o); n++; } }); return n === ls.length ? d : null; }
  function bookSubbed(ls, k){ return ls.some(function(l){ var x = bookPick(l, k); return x && x.sub; }); }
  function bookRow(ls, fdDec){ var dk = bookParlay(ls, 'dk'), hr = bookParlay(ls, 'hr'); if (dk == null && hr == null) return '';
    var rows = [['FanDuel', fdDec]]; if (dk != null) rows.push(['DraftKings', dk]); if (hr != null) rows.push(['Hard Rock', hr]); var best = rows.reduce(function(b, r){ return r[1] > b[1] ? r : b; });
    return '<div class="wide books3"><small>Same slip at each book (legs multiplied; SGP quotes differ)</small>' + rows.map(function(r){ var sub = (r[0] === 'DraftKings' && bookSubbed(ls, 'dk')) || (r[0] === 'Hard Rock' && bookSubbed(ls, 'hr')); return '<span class="' + (r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' <b>' + (sub ? '≈' : '') + decToAm(r[1]) + '</b></span>'; }).join('') + (bookSubbed(ls, 'dk') || bookSubbed(ls, 'hr') ? '<i>≈ uses that book\'s nearest line for a leg it doesn\'t post</i>' : '') + '</div>'; }
  function slipLegs(){ return sel.map(function(k){ return legFor(k); }).filter(Boolean).sort(function(a,b){ return ((D.gsort[a.g]||'9')+a.g).localeCompare((D.gsort[b.g]||'9')+b.g); }); }
  // owner 10/30: Post to BetSweep Social + Short link on every page's slip (social.py POST_JS / shortlinks.py BTN_JS, injected by build_site.py).
  // They read the slip through these two hooks, exactly as on the Parlay Builder.
  window.bsSlipLegs = function(){ return slipLegs(); };
  window.bsGameKo = function(gid){ for(var i = 0; i < legs.length; i++) if(legs[i].g === gid && legs[i].ko) return +legs[i].ko; try { if(SH && window.bsSlip.ko) return window.bsSlip.ko(gid); } catch(e){} return null; };
  // Never post or link a partial slip: legs this page cannot price (added in the builder, or a page with no slip prices) would be dropped silently.
  ['postsl', 'shortl'].forEach(function(id){ var b = document.getElementById(id); if(!b) return;
    b.addEventListener('click', function(e){ var others = sel.filter(function(k){ return !legFor(k); }).length, xo = 0; try { xo = window.BSX ? BSX.count() : 0; } catch(e2){}
      /* 12/17: the same rule for another sport's legs - a short link holds NFL legs only, so with an NBA or soccer leg on the slip it would
         go out as a different bet. Said here instead; Save keeps the whole slip. A Tailgate post carries every sport's legs (social.py xLegs). */
      if(xo && id === 'shortl'){ e.stopImmediatePropagation(); e.preventDefault(); var fx = $('#bslipFlags'), dx = fx && fx.closest('details'); if(dx) dx.open = true;
        fx.innerHTML = '⚠ Short links carry NFL legs only for now, and this slip has ' + xo + ' from other sports. Save keeps every leg, and Post to Tailgate posts them all.'; try { fx.scrollIntoView({block: 'center'}); } catch(e3){} return; }
      if(!others) return;
      e.stopImmediatePropagation(); e.preventDefault();
      $('#bslipFlags').innerHTML = '⚠ ' + others + ' of these legs ' + (others === 1 ? 'is' : 'are') + ' priced in the builder, not on this page - <a href="/build/" style="color:var(--ink);font-weight:700">open the slip in Every Bet</a> to ' + (id === 'postsl' ? 'post it' : 'make the link') + ' with every leg.'; }, true); });
  function fdUrl(ls){ var ok = ls.map(lvids).filter(function(l){ return l.fd && l.fd.m && l.fd.s && goes(l, 'fd'); }); if(!ok.length) return null;
    return 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd.m) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd.s); }).join('&'); }
  function bookUrl(ls, k){ var live = ls.filter(function(l){ return goes(l, k); }); var ids = live.map(function(l){ var x = bookPick(l, k); return x && x.s; }).filter(Boolean); ids = ids.filter(function(x, i){ return ids.indexOf(x) === i; }); if (!ids.length) return null;   /* 12/28: opens with the legs the book has; bookNote names the rest */
    return k === 'dk' ? 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+') : (ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]); /* share link carries one selection; the hardrock:// scheme carries a parlay (owner-tested 10/21) */ }
  function bookButton(ls, k, id, name){ var a = $(id); if (!a) return; var url = ls.length ? bookUrl(ls, k) : null, any = ls.some(function(l){ return bookPick(l, k); });
    a.style.display = any ? '' : 'none'; if (!url){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; a.title = name + ' has none of these legs'; return; }
    a.removeAttribute('aria-disabled'); a.href = url; a.title = 'Opens ' + name + ' with these legs on the betslip'; }
  function markButtons(){
    document.querySelectorAll('.addbs').forEach(function(b){ var ks = (b.dataset.k || '').split('||').filter(Boolean); var all = ks.length && ks.every(function(k){ return sel.indexOf(k) >= 0; }); b.classList.toggle('in', !!all);
      if(b.classList.contains('addmini')) b.textContent = all ? '✓' : '+';
      else { var n = +(b.dataset.n || 1); b.innerHTML = (all ? 'In slip' : '+ Add') + (n > 1 ? ' <small>' + n + ' legs</small>' : ''); } });
  }
  // a slip key this page has no priced leg for (added in the builder: an under, a game line, a deep rung): shown by name, removable, not priced here
  function unkRow(k){ var p = k.split('|'), pl = p[0] || k, m = p[1] || '', ln = +p[2]; var txt;
    if(/^Under /.test(m)) txt = m.slice(6).toLowerCase() + ' under ' + (ln - 0.5);
    else if(m === 'Anytime TD') txt = 'anytime TD'; else if(m === 'First TD') txt = 'first TD'; else if(/^\d\+ TD$/.test(m)) txt = m;
    else if(m === 'Moneyline' || m === 'Spread' || m === 'Total') txt = m.toLowerCase();
    else txt = m.toLowerCase() + (ln ? ' ' + ln + '+' : '');
    return '<li class="unk l2"><i class="hm"></i><div class="t"><b>' + esc(pl) + ' ' + esc(txt) + '</b><small>' + (SH ? 'not on this week’s board' : 'priced in the <a href="/build/" style="color:var(--ink)">builder</a>') + '</small></div><em class="o2">—</em><button type="button" class="x" data-k="' + esc(k) + '" aria-label="remove">✕</button></li>'; }
  // owner 11/5 "bet sizing": quarter Kelly on the model's fair chance vs FanDuel's price, in units (1u = 1% of bankroll), capped at 3u for a
  // single, 2u for two legs, 1u for three or more (the model's % is an estimate; full Kelly on an estimate overbets). Bankroll is optional.
  function stakeRow(p, decO, n){
    var bkr = 0; try { bkr = +localStorage.getItem('bs_bankroll') || 0; } catch(e){}
    var f = (p * decO - 1) / (decO - 1), cap = n >= 3 ? 1 : n === 2 ? 2 : 3, u = Math.max(0, Math.min(cap, f / 4 * 100));
    var txt = f <= 0 ? 'No bet by the model (negative EV) - fun money only' : (u < 0.1 ? 'Tiny edge - 0.1u at most' : (Math.round(u * 10) / 10) + 'u' + (u >= cap ? ' (capped)' : '') + (bkr ? ' = $' + (bkr * u / 100).toFixed(2) : ''));
    return '<div class="wide stake"><small>Suggested stake · quarter Kelly · 1u = 1% of bankroll</small><b style="color:' + (f > 0 ? 'var(--good)' : 'var(--mute)') + '">' + txt + '</b>' +
      '<span>Bankroll $<input type="number" inputmode="decimal" min="0" step="50" id="bkroll" value="' + (bkr || '') + '" placeholder="optional" style="width:90px"></span></div>'; }
  /* 12/17: the alt-line slider - the line shows while it moves, the leg changes on letting go (a line already in the slip: back it goes) */
  document.addEventListener('input', function(ev){ var r = ev.target; if(!r || !r.matches || !r.matches('#bslipLegs input.ladr')) return; var ls = (r.getAttribute('data-ls') || '').split('\u0001'), v = ls[+r.value] || '', b = r.closest('.lad').querySelector(':scope > b'); if(b && v) b.textContent = v; r.setAttribute('aria-valuetext', v); });
  document.addEventListener('change', function(ev){ var r = ev.target; if(!r || !r.matches || !r.matches('#bslipLegs input.ladr')) return; var i0 = +r.getAttribute('data-i'), d = +r.value - i0; if(d) fade(r.closest('.lad').dataset.k, d);
    if(r.isConnected){ r.value = i0; r.dispatchEvent(new Event('input', {bubbles: true})); } });
  document.addEventListener('change', function(ev){ if(ev.target && ev.target.id === 'bkroll'){ try { localStorage.setItem('bs_bankroll', String(Math.max(0, +ev.target.value || 0))); } catch(e){} render(); } });
  /* owner 12/1 2:34 PM: one betslip across every sport. The NFL legs are priced as before (renderNFL); then the other sports' legs
     (sport_slip.py XJS: window.BSX) are listed under them, multiplied into the headline price and chance, and put on the FanDuel link.
     XR is what renderNFL worked out for the NFL legs it could price on this page. Nothing here can stop the NFL slip from drawing. */
  var XR = null;
  function render(){ XR = null; renderNFL(); try { document.dispatchEvent(new CustomEvent('bs:slip')); } catch(e){} try { wPaint(); } catch(e){}
    try { var X = window.BSX; if(!X) return;
      var nx = X.count(), n = sel.length + nx, wrap = $('#bslip'); wrap.hidden = !n; document.body.classList.toggle('hasslip', !!n);
      document.querySelectorAll('#bslip .n').forEach(function(e){ e.textContent = n; });
      var L = XR ? XR.ls.map(function(l){ var o = {id: 'nfl|' + l.k, k: l.k, sp: 'nfl', tm: l.gl ? l.gl.side : l.tm, n: l.pl, l: l.gl ? String(l.ms || '').toLowerCase() : legText(l).slice(l.pl.length + 1), p: l.p, o: am(l.o), bn: 'FanDuel', g: 'nfl|' + l.g, gk: l.gl ? (l.g || '') : l.tm + ' vs ' + l.opp, ko: l.ko || 0};
        if(l.fd && l.fd.m && l.fd.s) o.fd = [String(l.fd.m), String(l.fd.s)];
        [['dk', 'dk'], ['hr', 'hr']].forEach(function(b){ var x = null; try { x = bookPick(l, b[0]); } catch(e){} if(x && x.s){ o[b[0]] = [String(x.s), x.o != null ? x.o : null]; if(x.sub) o[b[0] + 'x'] = x.ln; } });   /* 12/15: DraftKings / Hard Rock ids, so the slip's other-sport legs can ride the same links (sport_slip.XJS paint) */
        return o; }) : [];
      X.mirror(D.week, sel.length, L, XR ? XR.dec : null, XR ? XR.fair : null, XR ? XR.same : false);
      X.paint({ul: $('#bslipLegs'), price: $('#bslipPrice'), bar: $('#bslipbar b'), send: $('#bslipSend'), note: $('#bslipNote'), others: [$('#bslipDK'), $('#bslipHR')], rerender: render,
        nfl: {count: sel.length, priced: !!XR && L.length === sel.length, legs: L, dec: XR ? XR.dec : null, fair: XR ? XR.fair : null, same: XR ? XR.same : false}});
    } catch(e){}
    try { if(window.bsSlipGroup) bsSlipGroup($('#bslipLegs')); } catch(e){} }   /* 12/29 slipgroup.py: legs of one game sit together */
  /* 12/28: a slip holding a line only DraftKings or Hard Rock sends (rush + rec off FanDuel's main line) is not a "FanDuel price" */
  function BKP(ls){ var b = {}; ls.forEach(function(l){ b[l.bsrc || 0] = 1; }); var k = Object.keys(b); return k.length > 1 ? ['Price, mixed books', ''] : [['FanDuel price', 'FD '], ['DraftKings price', 'DK '], ['Hard Rock price', 'HR ']][+k[0] || 0]; }
  function renderNFL(){
    var ls = slipLegs(), others = sel.filter(function(k){ return !legFor(k); }).length; shStart();
    var wrap = $('#bslip'); wrap.hidden = !sel.length; document.body.classList.toggle('hasslip', !!sel.length);
    document.querySelectorAll('#bslip .n').forEach(function(n){ n.textContent = sel.length; });
    markButtons();
    var ul = $('#bslipLegs');
    if(!ls.length){ ul.innerHTML = others ? sel.filter(function(k){ return !legFor(k); }).map(unkRow).join('') + '<li class="empty">' + (SH ? 'Not on this week’s board: take ' + (others === 1 ? 'it' : 'them') + ' out.' : 'Pricing your slip…') + '</li>' : '<li class="empty">Tap Add to betslip on any leg.</li>'; $('#bslipPrice').innerHTML = ''; $('#bslipTake').hidden = true; $('#bslipFlags').innerHTML = ''; $('#bslipbar b').textContent = 'Your slip'; $('#btgt').hidden = true; send(ls); renderSaved(); return; }
    ul.innerHTML = ls.map(function(l){ var fdr = started(l) ? '' : fader(l), lad = !!fdr, tm2 = l.gl ? (l.side || '') : l.tm, glName = l.gl && lad ? (l.m === 'Spread' ? (l.side || (l.gl && l.gl.side) || l.pl) : (l.gl.side === 'OVER' ? 'Over' : 'Under')) : '';
      return '<li class="l2" data-gm="nfl|' + esc(l.g) + '"><i class="hm"' + (tm2 ? ' data-hm="' + esc(tm2) + '" role="img" aria-label="' + esc(tm2) + '"' : '') + '></i><div class="t"><b>' + (l.gl ? esc(glName || l.pl) : '<a class="pnl" href="/player/' + pnSlug(l.pl) + '/">' + esc(l.pl) + '</a>') + ' ' + (l.gl ? '<small class="glsrc">' + esc(glName ? l.m.toLowerCase() : l.ms) + (l.src === 'fd' ? '' : ' · consensus') + '</small>' : l.m === 'First TD' ? 'first TD scorer' : isTD(l) ? 'anytime TD' : /^\d\+ TD$/.test(l.m) ? esc(l.m) : /^Under /.test(l.m) ? 'under ' + esc(l.ln) + ' ' + esc(l.ms.toLowerCase()) : esc(l.ms.toLowerCase()) + (lad ? '' : ' ' + Math.round(l.ln) + '+')) + (live(l) ? '' : flagMark(l)) + '</b>'
        + (lad ? '<span class="ln2">' + fdr + '</span>' + ladBtn(l) : '')
        + '<small>' + (over(l) ? '<em class="stx">Game over</em> · ' : '') + esc(l.tm) + ' vs ' + esc(l.opp) + (live(l) ? ' · ' + BSLV.tag(lvText(l), BSLV.q && BSLV.q(l, 'nfl')) : l.nm ? ' · <b class="nmr">no model read</b> · book ' + pc(l.bk) : ' · model ' + pc(l.p) + ' vs book ' + pc(l.bk) + ' · <i class="e ' + (l.e>=0?'up':'dn') + '">' + (l.e>=0?'+':'') + (l.e*100).toFixed(1) + '</i>') + '</small></div>'
        + '<em class="o2"' + (live(l) ? ' style="font-size:13px;color:var(--mute)">live' : '>' + (l.bsrc ? '<i class="bsb">' + (l.bsrc === 1 ? 'DK' : 'HR') + '</i> ' : l.src === 'cons' ? 'Mkt ' : '') + am(l.o)) + '</em><button class="x" type="button" data-k="' + esc(l.k) + '" aria-label="remove">✕</button>' + tdSw(l) + (live(l) ? '' : whyBlock(l)) + '</li>'; }).join('')
      + (SH && window.bsSlip.mergeUI ? window.bsSlip.mergeUI(sel) : '') + sel.filter(function(k){ return !legFor(k); }).map(unkRow).join('');   // owner 10/28: builder-only legs are listed by name, so the slip reads the same on every page
    var bls = bookLegs(ls), implied = ls.length - bls.length;
    var SP = slipDec(ls), bookDec = SP.d, bookP = 1/bookDec;
    var ind = ls.reduce(function(a,l){ return a*l.p; }, 1), fair = joint(ls), ev = fair*bookDec - 1;
    var Q = shQuote(ls); if(Q){ SP.d = Q.dec; if(SP.same !== Q.same) SP.rng = null; SP.same = Q.same; bookDec = Q.dec; bookP = 1/bookDec; fair = Q.p; ev = fair*bookDec - 1; }   // 12/5: the Parlay Builder's own price and chance
    var sameGame = {}; ls.forEach(function(l){ sameGame[l.g] = (sameGame[l.g]||0) + 1; }); var sgp = Object.keys(sameGame).filter(function(g){ return sameGame[g] > 1; });
    var PB = BKP(ls);
    var __bpm =
      '<div><small>' + PB[0] + (SP.same ? ' (about)' : '') + '</small><b>' + (SP.same ? '\u2248 ' : '') + decToAm(bookDec) + '</b><span>' + (SP.same ? 'same-game estimate' + (SP.rng ? ', likely ' + decToAm(SP.rng[0]) + ' to ' + decToAm(SP.rng[1]) : '') + ' - FanDuel pays less than the legs multiplied (' + decToAm(SP.mult) + '); its betslip has the real price' : 'legs multiplied') + (implied ? ' (implied anytime TD not counted)' : '') + ' · implies ' + pc(bookP) + '</span></div>' +
      '<div><small>Model fair</small><b>' + toAm(fair) + '</b><span>' + pc(fair) + ' to hit' + (Math.abs(fair-ind) > 0.002 ? ' · ' + pc(ind) + ' if independent' : '') + '</span></div>' +
      '<div><small>Edge</small><b class="' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + ' pts</b></div>' +
      '<div><small>EV per $1</small><b class="' + (ev>=0?'up':'dn') + '">' + (ev>=0?'+':'') + '$' + ev.toFixed(2) + '</b></div>' +
      '<div class="wide"><small>Payout on $10 at ' + (SP.same ? 'about that price' : 'the FanDuel price') + '</small><b>$' + (10*bookDec).toFixed(2) + '</b></div>' + stakeRow(fair, bookDec, ls.length) + bookRow(ls, bookDec);
    /* owner 11/28 9:12 PM: the betslip sheet's look - the price and the model's chance up top, the full table under More numbers */
    $('#bslipPrice').innerHTML = '<div><small>' + PB[0] + '</small><b>' + (SP.same ? '\u2248 ' : '') + decToAm(bookDec) + '</b><span>' + (SP.same ? 'same-game estimate · legs multiply to ' + decToAm(SP.mult) : ls.length === 1 ? 'this leg' : 'legs multiplied') + '</span></div><div><small>Model</small><b>' + pc(fair) + '</b><span>to hit · fair ' + toAm(fair) + ' · edge <i class="e ' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + '</i></span></div>';
    var LVL = ls.filter(live); if(LVL.length){ $('#bslipPrice').innerHTML = BSLV.tiles(LVL.length); __bpm = '<div class="wide"><span>' + esc(BSLV.note(LVL.map(lvText))) + '</span></div>'; }
    var __bpmb = $('#bslipPriceMore'); if(__bpmb) __bpmb.innerHTML = __bpm;
    syncTarget(ls, SP.mult, SP.same);
    var tk = $('#bslipTake'); tk.hidden = !!LVL.length; tk.innerHTML = 'Take it at <b>' + toAm(fair*0.95) + '</b> or better' + (sgp.length ? ' — same-game legs are priced with the model\'s correlations, so compare to FanDuel\'s SGP quote.' : '.');
    var flags = [];
    var pls = {}; ls.forEach(function(l){ pls[l.pl] = (pls[l.pl]||0)+1; }); var dupe = Object.keys(pls).filter(function(p){ return pls[p] > 1; }); if(dupe.length) flags.push('same player twice: ' + dupe.join(', '));
    var warned = ls.filter(function(l){ return l.w && !live(l); }); if(warned.length) flags.push(warned.length + ' leg' + (warned.length>1?'s':'') + ' carr' + (warned.length>1?'y':'ies') + ' a risk flag');
    var neg = ls.filter(function(l){ return l.e < 0 && !live(l); }); if(neg.length) flags.push(neg.length + ' leg' + (neg.length>1?'s':'') + ' priced worse than the model');
    var gone = ls.filter(over); if(gone.length) flags.unshift(gone.length + ' leg' + (gone.length>1?'s are':' is') + ' from a game that is over - left out of Send to FanDuel; remove ' + (gone.length>1?'them':'it'));
    var fg = {}; ls.forEach(function(l){ if(l.m === 'First TD') fg[l.g] = (fg[l.g]||0)+1; }); if(Object.keys(fg).some(function(g){ return fg[g] > 1; })) flags.push('two First TD legs in the same game can never both hit');
    ls.forEach(function(l){ if(l.m === 'First TD' && ls.some(function(x){ return x.m === 'Anytime TD' && x.pl === l.pl; })) flags.push(l.pl + ' first TD already implies his anytime TD - FanDuel will not pay for both'); });
    $('#bslipFlags').innerHTML = flags.map(function(f){ return '⚠ ' + esc(f); }).join('<br>');
    $('#bslipbar b').textContent = sel.length + ' leg' + (sel.length>1?'s':'') + (others ? ' · ' + ls.length + ' priced' : '') + (LVL.length ? ' · live' : ' · ' + PB[1] + (SP.same ? '≈' : '') + decToAm(bookDec));   // owner 12/6 11:18 PM: no fair price on the closed slip bar (it stays inside the open slip)
    XR = {ls: ls, dec: LVL.length ? null : bookDec, fair: LVL.length ? null : fair, same: SP.same};
    send(ls); renderSaved();
  }
  function send(ls){
    bookButton(ls, 'dk', '#bslipDK', 'DraftKings'); bookButton(ls, 'hr', '#bslipHR', 'Hard Rock'); bookNote(ls);
    var a = $('#bslipSend'), note = $('#bslipNote'), url = fdUrl(ls), missing = ls.map(lvids).filter(function(l){ return !(l.fd && l.fd.m && l.fd.s); });
    /* 12/1 (roadmap item 5, found by tests/slip_parity.py): a leg this page cannot price - added in the Parlay Builder: a rush + rec line, an under,
       a game line, a deep rung - was left out of the FanDuel link while the note still read "2 of 2 legs". A partial slip is never sent
       without a word: with such a leg on the slip the button goes to the Parlay Builder, which holds the same slip and prices all of it. */
    var oth = sel.filter(function(k){ return !legFor(k); }).length;
    if(oth && SH){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; if(a.getAttribute('data-whole')){ a.removeAttribute('data-whole'); a.setAttribute('target', '_blank'); }
      note.textContent = oth + ' of your ' + sel.length + ' legs ' + (oth === 1 ? 'is' : 'are') + ' not on this week’s board. Take ' + (oth === 1 ? 'it' : 'them') + ' out to send the slip.'; return; }
    if(oth){ a.removeAttribute('aria-disabled'); a.href = '/build/'; a.setAttribute('data-whole', '1'); a.setAttribute('target', '_self');
      ['#bslipDK', '#bslipHR'].forEach(function(id){ var x = $(id); if(x){ x.setAttribute('aria-disabled', 'true'); x.href = '#'; x.title = 'Open the slip in Every Bet to send every leg'; } });
      note.textContent = oth + ' of your ' + sel.length + ' legs ' + (oth === 1 ? 'is' : 'are') + ' priced in Every Bet, not on this page. The button opens the whole slip there, so no leg is left off your bet.'; return; }
    if(a.getAttribute('data-whole')){ a.removeAttribute('data-whole'); a.setAttribute('target', '_blank'); }
    if(!url){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; note.textContent = ls.length ? 'FanDuel IDs are not available for these legs yet.' : ''; return; }
    a.removeAttribute('aria-disabled'); a.href = url;
    note.textContent = (window.BSLV ? BSLV.note(ls.filter(live).map(lvText)) : '') + 'Opens FanDuel with ' + (ls.length - missing.length) + ' of ' + ls.length + ' leg' + (ls.length>1?'s':'') + ' in your betslip at FanDuel\'s current price' + (missing.length ? ' (' + missing.map(function(l){ return l.pl; }).join(', ') + ' not linkable - add by hand)' : '') + '. Set your stake there.';
  }
  document.addEventListener('click', function(ev){
    var b = ev.target.closest('.addbs');
    if(b && b.disabled){ ev.preventDefault(); return; }
    if(b){ ev.preventDefault(); ev.stopPropagation(); var ks = (b.dataset.k || '').split('||').filter(Boolean); var all = ks.every(function(k){ return sel.indexOf(k) >= 0; });
      if(all){ sel = sel.filter(function(k){ return ks.indexOf(k) < 0; }); } else { var gc = b.closest('section.card[id], [data-gid], [id^="g-"]'), gid = gc ? (gc.getAttribute('data-gid') || gc.id.replace(/^g-/, '')) : ''; ks.forEach(function(k){ if(sel.indexOf(k) < 0){ sel.push(k); if(gid) PENDG[k] = gid; } }); }
      save(); render(); if(!all){ var bar = $('#bslipbar'); bar.classList.remove('pulse'); void bar.offsetWidth; bar.classList.add('pulse'); } return; }
    var wf = ev.target.closest('#bslipLegs .wf'); if(wf){ var li = wf.closest('li'), w = li && li.querySelector('.why'); if(w) w.hidden = !w.hidden; return; }
    var fb = ev.target.closest('#bslipLegs .lad button'); if(fb){ fade(fb.closest('.lad').dataset.k, +fb.dataset.d); return; }
    var mg = ev.target.closest('#bslipLegs .mrg[data-m]'); if(mg && window.bsSlip && bsSlip.merged){ sel = bsSlip.merged(sel, mg.getAttribute('data-m')); save(); render(); return; }   // 12/28: rushing + receiving as one leg (slipdrawer.py merges)
    var tb = ev.target.closest('#bslipLegs .tdsw button'); if(tb){ if(!tb.disabled && tb.getAttribute('aria-pressed') !== 'true') tdSwap(tb.dataset.k, tb.dataset.to); return; }
    var pf = ev.target.closest('.bestslip .wf'); if(pf){ ev.preventDefault(); ev.stopPropagation(); var box = pf.closest('.bestslip'), ex = box.querySelector('.wfnote');
      if(ex && ex.dataset.for === pf.dataset.p){ ex.remove(); return; } if(ex) ex.remove(); var nd = document.createElement('div'); nd.className = 'wfnote'; nd.dataset.for = pf.dataset.p || ''; nd.innerHTML = '<b>' + esc(pf.dataset.p || 'Flag') + ':</b> ' + esc(pf.dataset.f || pf.title || ''); box.appendChild(nd); return; }
    var x = ev.target.closest('#bslipLegs .x'); if(x){ sel = sel.filter(function(k){ return k !== x.dataset.k; }); save(); render(); }
  });
  document.addEventListener('keydown', function(ev){ if(ev.key !== 'Enter' && ev.key !== ' ') return; var t = ev.target; if(t && t.classList && t.classList.contains('wf')){ ev.preventDefault(); t.click(); } });
  // ---- target-price fader (same rule as the builder): one rung per ladder so the slip's FanDuel price lands near the target, best edge among the ways to get there ----
  /* owner 12/5 11:30 PM ("the top slider should act as a teaser affecting all"): one notch moves every leg one line together - each leg with a
     ladder (a prop's lines, a spread's or a total's alternate lines) steps the safer way to the left and the longer way to the right; a leg at
     the end of its ladder stays there, a leg with no ladder does not move. The notches count from the slip as it was when the slider was last
     touched; any other change (a leg in or out, a ‹ ›) starts them again from there. The price beside it is the slip's at that notch. */
  var TGT = {busy: false, base: null, last: null, s: 0};
  function teaseBase(){ var t = slipLegs().map(function(l){ var ks = started(l) ? null : ladKeys(l), i = ks ? ks.indexOf(l.k) : -1; return i >= 0 ? {k: l.k, ks: ks, i: i, g: l.g, gl: !!l.gl} : {k: l.k, ks: [l.k], i: 0, g: l.g, gl: !!l.gl}; });
    var lo = 0, hi = 0; t.forEach(function(x){ lo = Math.max(lo, x.i); hi = Math.max(hi, x.ks.length - 1 - x.i); }); return {legs: t, lo: -lo, hi: hi}; }
  function teaseKeys(b, n){ var used = {}; return b.legs.map(function(x){ var k = x.ks[Math.max(0, Math.min(x.ks.length - 1, x.i + n))]; if(used[k]) k = x.k; used[k] = 1; return k; }); }
  function teaseDec(b, n){ var d = 1; teaseKeys(b, n).forEach(function(k, j){ var x = b.legs[j], l = legFor(k, x && x.gl ? x.g : null); if(l && l.o) d *= dec(l.o); }); return d; }
  function teaseTo(n){ var b = TGT.base; if(!b) return; var ks = teaseKeys(b, n);
    b.legs.forEach(function(x, j){ if(x.gl && ks[j] !== x.k){ regame(sel.filter(function(k){ return x.ks.indexOf(k) >= 0; })[0] || x.k, ks[j], x.g); } });
    var mine = {}; b.legs.forEach(function(x){ x.ks.forEach(function(k){ mine[k] = 1; }); }); var keep = sel.filter(function(k){ return !mine[k]; });
    TGT.s = n; sel = ks.concat(keep); gsync(); TGT.busy = true; save(); render(); TGT.busy = false; TGT.last = sel.join('\n'); }
  function syncTarget(ls, bookDec, same){ var box = $('#btgt'), rg = $('#btgtRange'); if(!box || !rg) return;
    if(!TGT.busy && TGT.last !== sel.join('\n')){ TGT.base = teaseBase(); TGT.s = 0; TGT.last = sel.join('\n'); }   // the slip changed some other way: the notches start again here
    var b = TGT.base, tl = box.querySelector('.row span'); if(tl) tl.textContent = 'Teaser · every line moves together' + (same ? ' (legs multiplied)' : '');
    if(!ls.length || !b || b.hi - b.lo < 1 || ls.some(live)){ box.hidden = true; return; } box.hidden = false;
    rg.min = String(b.lo); rg.max = String(b.hi); rg.step = '1'; rg.setAttribute('aria-label', 'teaser: move every line together');
    $('#btgtMin').textContent = 'safest ' + decToAm(teaseDec(b, b.lo)); $('#btgtMax').textContent = 'longest ' + decToAm(teaseDec(b, b.hi)); $('#btgtVal').textContent = decToAm(bookDec);
    if(!TGT.busy) rg.value = String(TGT.s); }
  (function(){ var t = null, rg = $('#btgtRange'); if(!rg) return; rg.addEventListener('input', function(){ var b = TGT.base; if(!b) return; var n = Math.round(+rg.value); $('#btgtVal').textContent = decToAm(teaseDec(b, n)); clearTimeout(t); t = setTimeout(function(){ teaseTo(n); }, 120); }); })();
  // ---- saved slips: the same bs_slips_w<W> list the builder, the Live page and /me/ use ----
  var SLKEY = 'bs_slips_w' + D.week;
  function savedSlips(){ try{ var a = JSON.parse(localStorage.getItem(SLKEY)||'[]'); return Array.isArray(a) ? a.filter(function(x){ return x && x.id && Array.isArray(x.keys); }) : []; }catch(e){ return []; } }
  function writeSlips(a){ try{ localStorage.setItem(SLKEY, JSON.stringify(a)); }catch(e){} }
  function priceKeys(ks){ var ls = ks.map(function(k){ return legFor(k); }).filter(Boolean); if(!ls.length || ls.some(live)) return null; var bookDec = slipDec(ls).d, fair = joint(ls);
    if(SH && ls.length === ks.length && ls.every(function(l){ return l.sh; })){ try { var q = window.bsSlip.quote(ks); if(q && q.price && !q.bad.length && q.dec > 1 && q.p > 0){ bookDec = q.dec; fair = q.p; } } catch(e){} }   // 12/5: the builder's numbers, as on the slip
    return {ls: ls, missing: ks.length - ls.length, bookDec: bookDec, fair: fair, fd: fdUrl(ls)}; }
  function sameSet(a, b){ if(a.length !== b.length) return false; var m = {}; a.forEach(function(k){ m[k] = 1; }); return b.every(function(k){ return m[k]; }); }
  // owner 11/27 8:48 PM ("Whenever saved slips bust or win they need to be immediately archived. Muddies up a users betslip"): the Saved
  // list holds slips that can still be sent. A slip leaves it the moment it is decided (the Live page and My BetSweep mark res on the
  // saved slip when they grade it won, lost or void) and as soon as its first game has kicked off - from then it is followed on Live
  // and graded on My BetSweep. Kickoffs come from the legs on this page; a leg that is not on it is placed by its player's team
  // (/data/pteam.json, read once when there is a saved slip to place). One line under the list says how many moved and where to.
  var PTM = null, PTMP = null;
  function teamKos(){ var t = {}; [].forEach.call(document.querySelectorAll('.card[data-ko]'), function(c){ var p = String(c.id).split('-'), ko = +c.dataset.ko; if(p.length === 2 && ko){ t[p[0]] = ko; t[p[1]] = ko; t[c.id] = ko; t[p[1] + '-' + p[0]] = ko;
      /* 12/1: a moneyline leg is named by nickname ("Texans ML"), which the code-only match missed, so a saved slip holding one stayed in the list after kickoff */
      [].forEach.call(c.querySelectorAll('.hd b[data-t][title]'), function(b){ t['~' + b.getAttribute('title')] = ko; }); } }); return t; }
  function slipKo(x){ var t = teamKos(), min = null; (x.keys || []).forEach(function(k){ var l = legFor(k), ko = l && l.ko ? +l.ko : null;
      if(ko == null){ var q = String(k).split('|'), who = q[0] || '', gm = x.g && x.g[k] && x.g[k][0];
        if(gm && t[gm]) ko = t[gm];
        else if(/^(Total|Spread|Moneyline)$/.test(q[1] || '')){ var tm = (who.match(/^([A-Z]{2,3}) /) || [])[1]; if(tm && t[tm]) ko = t[tm]; else { var nk = who.replace(/\s+(ML|[+-]?\d+(\.\d+)?)$/, ''); if(t['~' + nk]) ko = t['~' + nk]; } }
        else if(PTM) who.split(/\s+or\s+/).forEach(function(nm){ var tk = t[PTM[nm.trim()]]; if(tk && (ko == null || tk < ko)) ko = tk; }); }
      if(ko != null && (min == null || ko < min)) min = ko; }); return min; }
  function slipShut(x){ if(x.res) return true; var ko = slipKo(x); return ko != null && Date.now() >= ko; }
  // saved slips: legs fold into a drop-down under each row (owner 10/23: one long line was unreadable on a phone)
  var SLOPEN = {};
  function slLeg(k){ var q = String(k).split('|'), who = q[0], m = String(q[1]||''), ln = q[2];
      var what = (m==='Anytime TD'||m==='First TD'||m==='Either TD') ? m.replace('TD','touchdown').toLowerCase() : (m==='Moneyline'||m==='Spread'||m==='Total') ? m.toLowerCase() : ln + '+ ' + m.toLowerCase();
      return '<li><b>' + esc(who) + '</b><span>' + esc(what) + '</span></li>'; }
  function renderSaved(){ var box = $('#bsavedList'); if(!box) return; var every = savedSlips();
    if(every.length && !PTMP){ PTMP = fetch('/data/pteam.json').then(function(r){ return r.ok ? r.json() : {}; }).catch(function(){ return {}; }).then(function(d){ PTM = d || {}; renderSaved(); }); }
    var all = every.filter(function(x){ return !slipShut(x); }), gone = every.length - all.length;
    var moved = gone ? '<p class="none moved">' + gone + ' saved slip' + (gone === 1 ? ' has' : 's have') + ' kicked off or settled and left this list: <a href="/live/">follow them on Games</a> · <a href="/me/#crec">results on My BetSweep</a></p>' : '';
    if(!all.length && gone){ box.innerHTML = moved; return; }
    if(!all.length){ box.innerHTML = '<p class="none">Nothing saved yet. Build a slip, tap <b>Save slip</b>, build another - every saved slip lines up here with its FanDuel price, model chance and edge, and sends from this table whenever you are ready. Saved slips also show on <a href="/me/">My BetSweep</a>, graded after the games' + (window.bsAccount && window.bsAccount.user ? '' : ' (sign in and they follow you to every device)') + '.</p>'; return; }
    var rows = all.map(function(x){ return {s: x, pr: priceKeys(x.keys)}; }).sort(function(a,b){ var ea = a.pr ? a.pr.fair - 1/a.pr.bookDec : -9, eb = b.pr ? b.pr.fair - 1/b.pr.bookDec : -9; return eb - ea; });
    box.innerHTML = '<table><thead><tr><th>Slip</th><th class="r">FanDuel</th><th class="r">Model</th><th class="r">Edge</th><th class="r">$10 pays</th><th></th></tr></thead><tbody>' + rows.map(function(r){ var x = r.s, pr = r.pr, isCur = sameSet(x.keys, sel);
      var e = pr ? pr.fair - 1/pr.bookDec : null, full = pr && !pr.missing;
      return '<tr class="' + (isCur ? 'cur' : '') + '"><td class="nm"><b>' + esc(x.name || 'Slip') + (x.promo ? ' <small style="display:inline">· promoted</small>' : '') + '</b><button type="button" class="lgt' + (SLOPEN[x.id] ? ' on' : '') + '" data-tog="' + esc(x.id) + '" aria-expanded="' + (SLOPEN[x.id] ? 'true' : 'false') + '">' + x.keys.length + ' legs <i>▾</i></button>' + (pr && pr.missing ? '<small>' + pr.missing + ' not on the boards (open the builder)' + '</small>' : '') + '</td>'
        + '<td class="r">' + (full ? decToAm(pr.bookDec) : (x.odds ? am(x.odds) : '—')) + '</td><td class="r">' + (full ? pc(pr.fair) : '—') + '</td><td class="r e ' + (e!=null && e>=0 ? 'up' : 'dn') + '">' + (full && e!=null ? (e>=0?'+':'') + (e*100).toFixed(1) : '—') + '</td><td class="r">' + (full ? '$' + (10*pr.bookDec).toFixed(2) : '—') + '</td>'
        + '<td class="ops">' + (full && pr.fd ? '<a class="fd" href="' + esc(pr.fd) + '" target="_blank" rel="noopener">FD</a>' : (x.fd ? '<a class="fd" href="' + esc(x.fd) + '" target="_blank" rel="noopener">FD</a>' : '')) + (full && bookUrl(pr.ls, 'dk') ? '<a class="fd dk" href="' + esc(bookUrl(pr.ls, 'dk')) + '" target="_blank" rel="noopener">DK</a>' : '') + (full && bookUrl(pr.ls, 'hr') ? '<a class="fd hr" href="' + esc(bookUrl(pr.ls, 'hr')) + '" target="_blank" rel="noopener">HR</a>' : '') + '<button type="button" data-load="' + esc(x.id) + '">' + (isCur ? 'Loaded' : 'Load') + '</button><button type="button" class="del" data-del="' + esc(x.id) + '">×</button></td></tr>' + '<tr class="lgrow"' + (SLOPEN[x.id] ? '' : ' hidden') + '><td colspan="6"><ul class="sllegs">' + x.keys.map(slLeg).join('') + '</ul></td></tr>'; }).join('') + '</tbody></table>' + moved; }
  $('#bslipSave').addEventListener('click', function(){ var ks = sel.slice(); if(!ks.length){ $('#bslipNote').textContent = 'Add a leg or two first.'; return; }
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){   /* 12/1: the slip also holds another sport's legs - it is one bet, saved whole in the mixed list My BetSweep grades leg by leg (sport_slip.XJS keep) */
      var xr = BSX.keep({w: D.week, nfl: ks.map(function(k){ var l = legFor(k) || {}, a = String(k).split('|'); return {lv: live(l) ? 1 : 0, k: k, n: a[0], l: a.slice(1).join(' '), p: l.p > 0 ? l.p : 0.5, o: l.o != null ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null}; })});
      $('#bslipNote').textContent = xr ? 'Saved with its other-sport legs as "' + xr.name + '": it is under Other sports and mixed slips on My BetSweep.' : 'This browser would not save it.'; if(xr){ try{document.dispatchEvent(new CustomEvent('bs-said',{detail:{k:'saved'}}))}catch(e){} } return; }
    var all = savedSlips(), dup = all.filter(function(x){ return sameSet(x.keys, ks); })[0]; if(dup){ $('#bslipNote').textContent = 'Already saved as "' + (dup.name||'Slip') + '".'; renderSaved(); return; }
    var box = $('#bsavedList'), pr = priceKeys(ks), dflt = 'Slip ' + (all.length + 1) + (pr && !pr.missing ? ' · ' + decToAm(pr.bookDec) : '');
    var nb = document.createElement('div'); nb.className = 'namebox'; nb.innerHTML = '<input type="text" value="' + esc(dflt) + '" aria-label="slip name" maxlength="60"><button type="button" class="pri">Save</button><button type="button" class="cx">Cancel</button>'; box.parentNode.insertBefore(nb, box);
    var inp = nb.querySelector('input'); inp.focus(); inp.select();
    function done(){ var name = inp.value.trim() || dflt; var px = {}; ks.forEach(function(k){ var l = legFor(k); if(l && l.o != null && !live(l)) px[k] = {o: l.o, p: l.p}; });
      all.push({id: 'b' + Date.now().toString(36), name: name, keys: ks, odds: pr && !pr.missing ? +decToAm(pr.bookDec).replace('+','') : null, stake: 1, fd: pr ? pr.fd : null, fair: pr && !pr.missing ? Math.round(pr.fair*10000)/10000 : null, px: px, saved: Date.now()}); writeSlips(all); nb.remove(); renderSaved(); $('#bslipNote').textContent = 'Saved. It is on My BetSweep too, graded after the games.'; try{document.dispatchEvent(new CustomEvent('bs-said',{detail:{k:'saved'}}))}catch(e){} }
    nb.querySelector('.pri').addEventListener('click', done); inp.addEventListener('keydown', function(e){ if(e.key==='Enter') done(); if(e.key==='Escape') nb.remove(); }); nb.querySelector('.cx').addEventListener('click', function(){ nb.remove(); }); });
  // 12/16 "Tell me if it wins" (winwatch.py): one tap saves the slip (as Save does, named for you) and turns on a push for when it cashes
  function wLegs(){ var N = sel.map(function(k){ var l = legFor(k) || {}, a = String(k).split('|'); return {sp: 'nfl', id: k, k: k, n: a[0], l: a.slice(1).join(' '), g: l.g || ''}; });
    var X = (window.BSX && BSX.legs) ? BSX.legs().map(function(l){ return {sp: l.sp, id: l.id, n: l.n, l: l.l, g: l.g}; }) : []; return N.concat(X); }
  function pLegs(){ var N = sel.map(function(k){ var l = legFor(k) || {}; return {sp: 'nfl', k: k, g: l.g || '', gl: l.gl, tm: l.tm, ko: l.ko, o: l.o}; }); return N.concat((window.BSX && BSX.legs) ? BSX.legs() : []); }
  function wPaint(){ var b = $('#bslipWatch'); if(!b) return; if(window.bsPriceAsk) bsPriceAsk.paint(b, pLegs); var L = wLegs(); b.hidden = !L.length || !window.bsWatch; if(b.hidden) return;
    var on = window.bsWatch.watching(L); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.querySelector('b').textContent = on ? 'Watching: we’ll tell you if it wins' : 'Tell me if it wins'; }
  addEventListener('load', wPaint); document.addEventListener('bs-account', wPaint);
  $('#bslipWatch').addEventListener('click', function(){ var L = wLegs(); if(!window.bsWatch || !L.length) return; var ks = sel.slice();
    if(window.bsWatch.watching(L)){ window.bsWatch.add({id: 'x', legs: L}, 'nfl'); return; }
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){
      var xr = BSX.keep({w: D.week, nfl: ks.map(function(k){ var l = legFor(k) || {}, a = String(k).split('|'); return {lv: live(l) ? 1 : 0, k: k, n: a[0], l: a.slice(1).join(' '), p: l.p > 0 ? l.p : 0.5, o: l.o != null ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null, g: l.g || null}; })});
      if(xr) window.bsWatch.add(xr, 'nfl'); wPaint(); return; }
    var all = savedSlips(), x = all.filter(function(y){ return sameSet(y.keys, ks); })[0];
    if(!x){ var pr = priceKeys(ks), px = {}; ks.forEach(function(k){ var l = legFor(k); if(l && l.o != null && !live(l)) px[k] = {o: l.o, p: l.p}; });
      x = {id: 'b' + Date.now().toString(36), name: 'Slip ' + (all.length + 1) + (pr && !pr.missing ? ' · ' + decToAm(pr.bookDec) : ''), keys: ks, odds: pr && !pr.missing ? +decToAm(pr.bookDec).replace('+','') : null, stake: 1, fd: pr ? pr.fd : null, fair: pr && !pr.missing ? Math.round(pr.fair*10000)/10000 : null, px: px, saved: Date.now()};
      all.push(x); writeSlips(all); renderSaved(); }
    window.bsWatch.add({id: x.id, name: x.name, w: D.week, odds: x.odds, legs: L}, 'nfl'); wPaint();
    $('#bslipNote').textContent = 'Saved as "' + (x.name || 'Slip') + '". It is on My BetSweep too, graded after the games.'; });
  $('#bsavedList').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return;
    if (b.dataset.tog){ var id = b.dataset.tog, row = b.closest('tr').nextElementSibling; SLOPEN[id] = !SLOPEN[id]; if(row && row.classList.contains('lgrow')) row.hidden = !SLOPEN[id]; b.classList.toggle('on', !!SLOPEN[id]); b.setAttribute('aria-expanded', SLOPEN[id] ? 'true' : 'false'); return; }
    if(b.dataset.load){ var x = savedSlips().filter(function(y){ return y.id === b.dataset.load; })[0]; if(!x) return; sel = x.keys.slice(); save(); render(); $('#bslipLegs').scrollIntoView({block: 'start', behavior: 'smooth'}); }
    if(b.dataset.del){ writeSlips(savedSlips().filter(function(y){ return y.id !== b.dataset.del; })); renderSaved(); } });
  document.addEventListener('bs-account', renderSaved);
  window.addEventListener('storage', function(e){ if(e.key === SLKEY) renderSaved(); });
  setInterval(function(){ if(savedSlips().length && !document.querySelector('#bsaved .namebox')) renderSaved(); }, 60000);   // a slip leaves the list at its kickoff without a reload
  $('#bslipbar').addEventListener('click', function(){ var w = $('#bslip'); w.classList.toggle('open'); $('#bslipbar').setAttribute('aria-expanded', String(w.classList.contains('open'))); });
  $('#bslipClear').addEventListener('click', function(){ sel = []; save(); try { if(window.BSX) window.BSX.clear(); } catch(e){} render(); });
  function bslipText(){ var ls = slipLegs(); if(!ls.length) return ''; var SPt = slipDec(ls), bookDec = SPt.d, fair = joint(ls); return 'BetSweep slip · Week ' + D.week + '\n' + ls.map(function(l){ return '• ' + legText(l) + ' (' + am(l.o) + ') — model ' + pc(l.p) + ' vs book ' + pc(l.bk); }).join('\n') + '\nFanDuel ' + (SPt.same ? 'about ' : '') + decToAm(bookDec) + ' · model fair ' + toAm(fair) + ' (' + pc(fair) + ')\nbetsweep.co'; }
  if(window.BSBooks) BSBooks.attach($('#bslipBooks'), $('#bslipBooksPanel'), bslipText);
  $('#bslipCopy').addEventListener('click', function(){ var txt = bslipText();
    (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(function(){ $('#bslipCopy').textContent = 'Copied'; setTimeout(function(){ $('#bslipCopy').textContent = 'Copy slip'; }, 1200); }).catch(function(){ window.prompt('Copy your slip', txt); }); });
  window.addEventListener('storage', function(e){ if(e.key === KEY){ load(); render(); } });
  // owner 10/28: the slip must read the same on every page - re-read browser storage whenever this page comes back into view
  // (a page restored from the back/forward cache keeps its old in-memory slip) and after the account sync pulls a newer copy
  function resync(){ var before = JSON.stringify(sel); load(); if(JSON.stringify(sel) !== before) render(); }
  window.addEventListener('pageshow', function(e){ if(e.persisted) resync(); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible') resync(); });
  window.addEventListener('focus', resync);
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.changed) resync(); });
  load(); render(); lockGames(); setInterval(function(){ lockGames(); render(); }, 60000);
  // 12/15: a player's row written from the page's side file (pdFill above) gets its In-slip ticks and kickoff lock like the rest
  document.addEventListener('bs:fill', function(){ markButtons(); lockGames(); });
  if(window.BSLive){ var LG = [].slice.call(document.querySelectorAll('.card[data-ko]')).map(function(c){ var p = c.id.split('-'); return {gid: c.id, a: p[0], b: p[1], ko: +c.dataset.ko, fin: c.dataset.final || ''}; });
    sinkPlayed();   /* the reader's team comes first from the start, before the first score check answers */
    window.BSLive.start(LG, applyLive); }
})();

// Player icon on player rows (owner 10/31: now his /player/ page, same tab; was ESPN news): follow it without toggling the row
(function(){function go(e){var n=e.target.closest&&e.target.closest('.newsl');if(!n)return;if(e.type==='keydown'&&e.key!=='Enter'&&e.key!==' ')return;e.preventDefault();e.stopPropagation();e.stopImmediatePropagation();var h=n.getAttribute('data-href');if(h.charAt(0)==='/'){if(e.metaKey||e.ctrlKey)window.open(h,'_blank');else location.href=h;}else window.open(h,'_blank','noopener');}
document.addEventListener('click',go,true);document.addEventListener('keydown',go,true);})();
