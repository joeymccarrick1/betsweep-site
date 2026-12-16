(function(){
  if(window.BSX) return;   // a page with its own copy (the boards, the builder) also loads the site script's: once
  var XK = 'bs_xslip', NK = 'bs_xnfl', cur = null, TAG = {nba: 'NBA', cfb: 'CFB', cbb: 'CBB', nhl: 'NHL', mlb: 'MLB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS', ligue1: 'LIGUE 1', ucl: 'UCL', europa: 'UEL', conference: 'UECL', facup: 'FA CUP', carabao: 'EFL CUP', copadelrey: 'COPA', dfbpokal: 'POKAL', coppaitalia: 'COPPA'};
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  try { var st = document.createElement('style'); st.textContent = 'i.sptag{font-style:normal;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.06em;border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute);margin-right:2px}'; document.head.appendChild(st); } catch(e){}
  function legs(){ try { var a = JSON.parse(localStorage.getItem(XK) || '[]'); return Array.isArray(a) ? a.filter(function(l){ return l && l.id && l.p > 0 && l.p <= 1 && !(l.ko && Date.now() > l.ko); }) : []; } catch(e){ return []; } }
  function save(a){ try { if(a.length) localStorage.setItem(XK, JSON.stringify(a)); else localStorage.removeItem(XK); } catch(e){} }
  function dec(o){ o = parseFloat(String(o).replace('+', '')); if(!o || Math.abs(o) < 100) return null; return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function dam(d){ return d >= 2 ? '+' + Math.round((d - 1) * 100) : '-' + Math.round(100 / (d - 1)); }
  function fair(p){ if(!(p > 0) || p >= 1) return '–'; return p >= 0.5 ? '-' + Math.round(p / (1 - p) * 100) : '+' + Math.round((1 - p) / p * 100); }
  function pct(p){ return (p * 100).toFixed(p < 0.1 ? 1 : 0) + '%'; }
  function ok(x){ return x && /^[0-9]+(\.[0-9]+)?$/.test(String(x[0])) && /^[0-9]+$/.test(String(x[1])); }
  function BKID(x){ return x && /^[A-Za-z0-9#_-]{1,120}$/.test(String(x[0])); }
  function bkUrl(b, ids){ return b === 'dk' ? 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+') : (ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]); }
  // the NFL legs as this page just priced them, for the other sports' pages. n = how many NFL legs the slip holds (some may not be priced on this page)
  function mirror(week, n, L, d, f, same){ try { if(!n){ localStorage.removeItem(NK); return; } if(L.length < n) return;   // not all priced here: the last full copy stands
      localStorage.setItem(NK, JSON.stringify({w: week, legs: L, dec: d, fair: f, same: !!same})); } catch(e){} }
  function paint(o){ cur = o; (o.others || []).forEach(function(a){ if(a) a.style.opacity = ''; }); var X = legs(), N = o.nfl || {count: 0, legs: []}; if(!X.length) return 0;
    var em = o.ul.querySelector('li.empty'); if(em && !N.count) em.remove();
    o.ul.insertAdjacentHTML('beforeend', X.map(function(l){ var bk = l.o ? dec(l.o) : null, e = bk ? (l.p - 1 / bk) * 100 : null;
      return '<li class="l2 xs"><i class="hm"></i><div class="t"><b>' + E(l.n) + ' <span style="font-weight:500">' + E(l.l) + '</span></b><small><i class="sptag">' + E(TAG[l.sp] || 'OTHER') + '</i> ' + E(l.gk) + ' · model ' + pct(l.p) + (bk ? ' vs book ' + pct(1 / bk) + ' · <i class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>' : '') + '</small></div>'
        + '<em class="o2"' + (l.o ? '' : ' style="font-size:13px;color:var(--mute)"') + '>' + (l.o ? E(l.o) : 'fair ' + fair(l.p)) + '</em><button class="x" type="button" data-xid="' + E(l.id) + '" aria-label="remove">✕</button></li>'; }).join(''));
    var px = 1, dx = 1, priced = true, gm = {}, same = false; X.forEach(function(l){ px *= l.p; if(gm[l.g]) same = true; gm[l.g] = 1; var d = l.o ? dec(l.o) : null; if(d) dx *= d; else priced = false; });
    var hasN = N.count > 0, okN = !hasN || (N.priced && N.fair > 0 && N.dec > 1), p = okN ? (hasN ? N.fair : 1) * px : null, d = okN && priced && !same ? (hasN ? N.dec : 1) * dx : null, n = N.count + X.length, about = hasN && N.same, ed = d ? (p - 1 / d) * 100 : null;
    if(o.price) o.price.innerHTML = '<div><small>FanDuel price</small><b>' + (d ? (about ? '≈ ' : '') + dam(d) : '–') + '</b><span>' + (d ? 'all ' + n + ' legs · ' + X.length + ' from other sports multiplied in' : !okN ? 'some NFL legs are priced in the builder' : same ? 'two other-sport legs share a game: only the book prices that' : 'not every other-sport leg has a saved price') + '</span></div>'
      + '<div><small>Model</small><b>' + (p != null ? pct(p) : '–') + '</b><span>' + (p != null ? 'to hit · fair ' + fair(p) + (ed != null ? ' · edge <i class="e ' + (ed >= 0 ? 'up' : 'dn') + '">' + (ed >= 0 ? '+' : '') + ed.toFixed(1) + '</i>' : '') : '') + '</span></div>';
    if(o.bar) o.bar.textContent = n + ' leg' + (n > 1 ? 's' : '') + (d ? ' · FD ' + (about ? '≈' : '') + dam(d) : '');   // owner 12/6: no fair price on the closed bar
    var A = (N.legs || []).filter(function(l){ return ok(l.fd) && !(l.ko && Date.now() > l.ko); }), B = X.filter(function(l){ return ok(l.fd); }), pairs = A.concat(B).map(function(l){ return l.fd; });
    /* 12/1: the page has marked its button data-whole - an NFL leg on the slip is one it cannot price, so the button opens the whole slip in the
       Parlay Builder and its note says so. That stands: no partial link is written over it. */
    if(o.send && o.send.getAttribute('data-whole')){ (o.others || []).forEach(function(a){ if(a){ a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); } }); return X.length; }
    if(o.send){ if(pairs.length){ o.send.href = 'https://sportsbook.fanduel.com/addToBetslip?' + pairs.map(function(f, i){ return 'marketId[' + i + ']=' + encodeURIComponent(f[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(f[1]); }).join('&'); o.send.removeAttribute('aria-disabled'); }
      else { o.send.href = '#'; o.send.setAttribute('aria-disabled', 'true'); } }
    /* 12/15 (owner: "I want the links too so we can send from our betslip on Betsweep"): DraftKings and Hard Rock carry the other sports'
       legs too, on the NFL rule - the book's button opens only when it has an id for every leg, the NFL ones (as this page priced them, N.legs)
       and the rest. Until 12/15 these two were greyed whenever another sport's leg was on the slip. */
    (o.others || []).forEach(function(a, i){ if(!a) return; var b = i === 0 ? 'dk' : 'hr', nm = b === 'dk' ? 'DraftKings' : 'Hard Rock', NL = N.legs || [];
      var all = (N.count === NL.length) && NL.every(function(l){ return BKID(l[b]) && !(l.ko && Date.now() > l.ko); }) && X.every(function(l){ return BKID(l[b]); });
      if(all){ a.href = bkUrl(b, NL.concat(X).map(function(l){ return String(l[b][0]); })); a.removeAttribute('aria-disabled'); a.removeAttribute('hidden'); a.style.display = ''; a.style.opacity = ''; a.title = 'Opens ' + nm + ' with all ' + n + ' legs on its betslip'; }
      else { a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); a.title = nm + ' does not price every leg in this slip' + (X.some(function(l){ return !BKID(l[b]); }) ? ' (no line saved for ' + X.filter(function(l){ return !BKID(l[b]); }).map(function(l){ return l.n + ' ' + l.l; }).join('; ') + ')' : ''); a.style.opacity = '.35'; } });
    if(o.note){ var miss = X.filter(function(l){ return B.indexOf(l) < 0; }).map(function(l){ return l.n + ' ' + l.l; });
      o.note.textContent = (pairs.length ? 'Opens FanDuel with ' + pairs.length + ' of ' + n + ' legs in your betslip at FanDuel\'s current price' : 'FanDuel links are not saved for these legs yet') + (N.count > A.length ? ' (' + (N.count - A.length) + ' NFL leg' + (N.count - A.length > 1 ? 's' : '') + ' not linkable here)' : '') + (miss.length ? '. Add by hand: ' + miss.join('; ') : '') + '. Read every leg there and set your stake.'; }
    return X.length; }
  document.addEventListener('click', function(e){ var x = e.target.closest && e.target.closest('.x[data-xid]'); if(!x) return; e.preventDefault(); e.stopPropagation(); var id = x.getAttribute('data-xid'); save(legs().filter(function(l){ return l.id !== id; })); if(cur && cur.rerender) cur.rerender(); }, true);
  window.addEventListener('storage', function(e){ if(e.key === XK && cur && cur.rerender) cur.rerender(); });
  /* an NFL page's own slip holds other sports' legs too: when it is saved or marked placed there, the whole slip is one record in bs_xslips
     (sport_slip.JS keep() writes the same shape from a sport page). o: {placed, odds, wager, w, nfl: [{k, n, l, p, o, g, gk}]} */
  function keep(o){ o = o || {}; var X = legs(), N = (o.nfl || []).map(function(l){ var x = {id: 'nfl|' + l.k, k: l.k, sp: 'nfl', n: l.n, l: l.l, p: l.p, g: l.g || null, gk: l.gk || '', ko: null}; if(l.o) x.o = l.o; return x; });
    if(!X.length) return null; var list = []; try { list = JSON.parse(localStorage.getItem('bs_xslips') || '[]'); if(!Array.isArray(list)) list = []; } catch(e){ list = []; }
    var p = 1; N.concat(X).forEach(function(l){ p *= l.p; });
    var rec = {id: 'x' + Date.now().toString(36), name: 'Slip ' + (list.length + 1) + (o.odds != null ? ' · ' + (o.odds > 0 ? '+' : '') + o.odds : ''), odds: o.odds != null ? o.odds : null, fair: p > 0 && p <= 1 ? Math.round(p * 10000) / 10000 : null, saved: Date.now(),
      legs: N.concat(X.map(function(l){ var x = {id: l.id, sp: l.sp, n: l.n, l: l.l, p: l.p, g: l.g, gk: l.gk, ko: l.ko || null}; if(l.o) x.o = l.o; return x; }))};
    if(o.placed) rec.placed = Date.now(); if(o.wager > 0) rec.wager = Math.round(o.wager * 100) / 100; if(N.length && o.w) rec.w = o.w;
    list.push(rec); if(list.length > 200) list = list.slice(-200);
    try { localStorage.setItem('bs_xslips', JSON.stringify(list)); } catch(e){ return null; } return rec; }
  window.BSX = {legs: legs, count: function(){ return legs().length; }, clear: function(){ save([]); }, mirror: mirror, paint: paint, keep: keep};
})();