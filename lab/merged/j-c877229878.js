
(function(){
  var bg = getComputedStyle(document.body).getPropertyValue('--card').trim() || '#161d28';
  var skip = function(el){ return el.classList && (el.classList.contains('shotwrap') || el.classList.contains('snap')); };
  // Render an element to a canvas. First try the full-quality render; if html2canvas
  // throws or returns a blank canvas, retry once at scale 1 without the chalk tile.
  function shoot(el, opts){
    var base = {backgroundColor: bg, useCORS: true, logging: false, ignoreElements: skip};
    function run(extra){ var o = Object.assign({}, base, opts, extra); return html2canvas(el, o).then(function(c){ if(!c || !c.width || !c.height) throw new Error('blank canvas'); return c; }); }
    return run({scale: 2}).catch(function(e1){
      el.classList.add('noplays');
      return run({scale: 1}).catch(function(e2){ throw (e2 && e2.message ? e2 : e1); });
    }).then(function(c){ el.classList.remove('noplays'); return c; }, function(e){ el.classList.remove('noplays'); throw e; });
  }
  function toPng(canvas){
    try { return canvas.toDataURL('image/png'); }
    catch(e){ // very large canvases can fail on phones: downscale and try again
      var c2 = document.createElement('canvas'); var k = Math.min(1, 4000 / Math.max(canvas.width, canvas.height));
      c2.width = Math.round(canvas.width * k); c2.height = Math.round(canvas.height * k);
      c2.getContext('2d').drawImage(canvas, 0, 0, c2.width, c2.height); return c2.toDataURL('image/png');
    }
  }
  function deliver(card, canvas, note, done){
    var src = toPng(canvas);
    var wrap = document.createElement('div'); wrap.className='shotwrap';
    var img = document.createElement('img'); img.className='shot'; img.alt='Board image'; img.src = src; img.style.maxWidth = '320px'; if(canvas.__card) img.setAttribute('data-card', canvas.__card.join(','));
    var p = document.createElement('p'); p.className='shotnote'; wrap.appendChild(img); wrap.appendChild(p); card.appendChild(wrap);
    var size = ' (' + canvas.width + '×' + canvas.height + ')';
    if (navigator.clipboard && window.ClipboardItem && canvas.toBlob){
      canvas.toBlob(function(blob){
        if(!blob){ p.textContent = 'Long-press or right-click the image to save or share it.' + size; done(); return; }
        navigator.clipboard.write([new ClipboardItem({'image/png': blob})])
          .then(function(){ p.textContent = note + ' copied. Long-press or right-click the image to save or share it.' + size; done(); })
          .catch(function(){ p.textContent = 'Long-press or right-click the image to save or share it.' + size; done(); });
      });
    } else { p.textContent = 'Long-press or right-click the image to save or share it.' + size; done(); }
  }
  function fail(btn, label, e){ btn.disabled=false; btn.hidden=false; btn.textContent = 'Could not render — ' + ((e && e.message) || e || 'unknown error').toString().slice(0, 60); setTimeout(function(){ btn.textContent = label; }, 6000); }
  // 12/14 (owner: every graphic on the brand kit, "All existing, in order"): a card's picture is set in the brand frame (gfx.py via
  // app.js bsFrame) - the owner's lockup, the page title on the red brush plate, the card in a red-outlined panel, the week tab and
  // betsweep.co, the 21+ line. Without bsFrame (or if it fails) the card's own picture is given, as before.
  function meta(story){ var h = document.querySelector('.mast h1'), b = h && h.querySelector('b'), sm = h && h.querySelector('small');
    var t = b ? b.textContent.trim() : (h ? h.textContent.trim() : ''); return {title: t, tag: sm ? sm.textContent.trim() : '', story: !!story}; }
  function framed(canvas, story){ return window.bsFrame ? window.bsFrame(canvas, meta(story)) : Promise.resolve(canvas); }
  function renderStory(btn){
    var card = document.getElementById(btn.dataset.target);
    if(!card || typeof html2canvas!=='function'){ btn.textContent='Image tool did not load'; return; }
    btn.disabled = true; btn.textContent = 'Rendering…';
    var old = card.querySelector('.shotwrap'); if(old) old.remove();
    var frame = document.createElement('div'); frame.className='storyframe';   // 12/14: just the card - the lockup, title and footer come from the brand frame
    var clone = card.cloneNode(true); clone.removeAttribute('id'); clone.classList.add('open'); var sw=clone.querySelector('.shotwrap'); if(sw) sw.remove();
    clone.querySelectorAll('.snap').forEach(function(b){ b.remove(); });
    frame.appendChild(clone); document.body.appendChild(frame);
    // a tall card is laid out wider (up to 1400px) until its shape suits the story's card box (about 1.2 tall to 1 wide), so it is not
    // a thin strip in the 1080 x 1920 picture
    var fw = 540, h = frame.scrollHeight;
    for(var i = 0; i < 4 && h / fw > 1.3 && fw < 1400; i++){ fw = Math.min(1400, Math.round(Math.sqrt(h * fw / 1.2))); frame.style.width = fw + 'px'; h = frame.scrollHeight; }
    shoot(frame, {width: fw, height: h, windowWidth: fw, scrollX: 0, scrollY: 0}).then(function(canvas){
      frame.remove(); return framed(canvas, true); }).then(function(canvas){ deliver(card, canvas, 'Story image', function(){ btn.disabled=false; btn.textContent='Story 9:16'; });
    }).catch(function(e){ frame.remove(); fail(btn, 'Story 9:16', e); });
  }
  // Scorecards-only mode on pages with game cards (boards, receipts): tap a scorecard to open its board.
  var gameCards = document.querySelectorAll('.card[id]:not(.summary) .hd');
  if(gameCards.length > 1 && !document.body.classList.contains('nocompact')){
    document.body.classList.add('compact');
    // owner 11/30 2:47 PM: links from Today use #at-g-<game> - the board opens at that game with every card still collapsed
    function expandHash(){ var at = /^#at-/.test(location.hash || ''), h = location.hash && document.getElementById(at ? location.hash.slice(4).replace(/^g-/, '') : location.hash.slice(1)); if(h && h.classList.contains('card')){ var d = h.closest('details.bdone'); if(d) d.open = true; if(!at) h.classList.add('expanded'); h.scrollIntoView({block:'start'}); } }
    // a link to a finished game (its chip, the slate table) opens the fold before the jump, also when the address already ends in that game
    document.addEventListener('click', function(ev){ var a = ev.target.closest && ev.target.closest('a[href^="#"]'); if(!a || a.getAttribute('href').length < 2) return; var t = document.getElementById(a.getAttribute('href').slice(1)), d = t && t.closest('details.bdone'); if(d && !d.open){ d.open = true; if(location.hash === a.getAttribute('href')){ t.classList.add('expanded'); t.scrollIntoView({block:'start'}); } } });
    document.querySelectorAll('.card.summary .hd').forEach(function(hd){
      hd.addEventListener('click', function(ev){ if(ev.target.closest('a,button')) return; var c = hd.closest('.card'); var open = c.classList.toggle('expanded'); if(open) c.scrollIntoView({block:'start', behavior:'smooth'}); });
    });
    window.addEventListener('hashchange', expandHash); expandHash();
  }
  // ---- owner 12/6 10:42 PM: the stat deck ("a little graph of the last 5 games when I click on a stats card ... a deck that has multiple pages
  // with useful info ... some way of adjusting the prop line"). A tile with data-st (build_boards.deck_attrs) opens a panel under its row:
  // page 1, the last five games as bars against the line (hit bars green) with the line's own ‹ › walking FanDuel's rungs (price, the model's
  // chance, the risk tag the builder gives it, Add); page 2, the matchup and the season. Games: /b/last5.json, fetched on the first tap.
  // Rungs: the shared legs file (window.bsSlip), the same numbers as the Parlay Builder and the betslip.
  // 12/7 (owner 7:38 AM: "Maybe I can see what you're thinking with opening over the board"): the same deck as a sheet over the board -
  // a bigger chart, a third page with every FanDuel rung side by side (price, model, last 5, season, risk, Add) and tabs. The card deck's
  // expand button opens it; ?deck=over makes a tap open it straight away on this device (?deck=card goes back). ----
  (function(){
    var MODE = (function(){ try { var q = new URLSearchParams(location.search).get('deck'); if(q === 'over' || q === 'card'){ localStorage.setItem('bs_deck', q); return q; } return localStorage.getItem('bs_deck') === 'over' ? 'over' : 'card'; } catch(e){ return 'card'; } })();
    var UP = '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path d="M9.5 2.5h4v4M13.5 2.5 9 7M6.5 13.5h-4v-4M2.5 13.5 7 9" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    var L5 = null, L5P = null, L5D = {}, L5C = '', L5Q = null;
    function games(){ if(!L5P) L5P = fetch('/b/last5.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; }).then(function(d){ L5 = (d && d.p) || {}; L5D = (d && d.def) || {}; L5C = (d && d.credit) || ''; L5Q = (d && d.qlg) || null; return L5; }); return L5P; }
    function esc(t){ return String(t == null ? '' : t).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
    function am(o){ o = Math.round(+o); return isNaN(o) ? '' : (o > 0 ? '+' + o : '−' + Math.abs(o)); }
    var TDS = {'TD': 1, 'rush TD': 1, 'rec TD': 1, 'pass TD': 1}, STN = {'pass yds': 'passing yards', 'pass TD': 'passing TDs', 'rush yds': 'rushing yards', 'rec yds': 'receiving yards', 'rec': 'catches', 'TD': 'touchdowns', 'rush TD': 'touchdowns', 'rec TD': 'receiving TDs', 'rush+rec': 'rushing + receiving yards'};
    function shared(){ var B = window.bsSlip; return B && B.load && B.leg && B.ladder ? B : null; }
    function lineOf(k){ var q = String(k || '').split('|'); return q.length > 2 ? +q[2] : null; }
    function cols(sl){ try { var cs = getComputedStyle(sl); return cs.display === 'grid' ? cs.gridTemplateColumns.split(' ').filter(Boolean).length : 1; } catch(e){ return 1; } }
    function place(dk, tile){ var sl = tile.parentNode;
      if(sl.querySelector(':scope > .rrw')){ var sib = [].filter.call(sl.children, function(c){ return c.classList && c.classList.contains('sc') && c.offsetTop === tile.offsetTop; }); (sib[sib.length - 1] || tile).insertAdjacentElement('afterend', dk); return; }   // 12/28: a full-width row sits among the tiles (rushrec.py)
      var ts = [].filter.call(sl.children, function(c){ return c.classList && c.classList.contains('sc'); }), n = cols(sl), i = ts.indexOf(tile);
      var last = ts[Math.min(ts.length - 1, (Math.floor(i / n) + 1) * n - 1)] || tile; last.insertAdjacentElement('afterend', dk); }
    function closeDk(dk, fromPop){ if(!dk) return; var t = dk.__t; if(t) t.setAttribute('aria-expanded', 'false');
      if(dk.classList.contains('big')){ var ov = dk.closest('.stsh'); if(ov) ov.remove(); document.documentElement.classList.remove('stshon');
        if(!fromPop){ var mine = false; try { mine = !!(history.state && history.state.stdk); } catch(e){} if(mine) try { history.back(); } catch(e){} }
        if(t) setTimeout(function(){ try { t.focus({preventScroll: true}); } catch(e){} }, 0);   // after Back the browser settles first
        return; }
      dk.remove(); }
    function load(dk, d){
      games().then(function(){ if(!dk.isConnected) return; var p = L5[d.pl]; dk.__s.g = p && p[d.st] ? p[d.st] : {l5: [], all: []}; dk.__s.m = (p && p._) || {}; paint(dk); });
      if(d.k) spots().then(function(){ if(dk.isConnected && hasSpots(dk.__s)) paint(dk); });
      var B = shared(); if(B && d.k) B.load().then(function(){ if(!dk.isConnected) return; var ks = null; try { ks = B.ladder(d.k); } catch(e){ ks = null; } if(ks && ks.length > 1 && dk.__s.ks.length < 2){ var cur = dk.__s.ks[dk.__s.i] || d.k; dk.__s.ks = ks; dk.__s.i = Math.max(0, ks.indexOf(cur)); } paint(dk); }).catch(function(){}); }
    function openSheet(tile, carry){
      var old = document.querySelector('.stsh .stdk'); if(old) closeDk(old, true);
      var d = tile.dataset, ov = document.createElement('div'); ov.className = 'stsh';
      ov.innerHTML = '<div class="stshb"></div>';
      var dk = document.createElement('div'); dk.className = 'stdk big'; dk.__t = tile; dk.setAttribute('role', 'dialog'); dk.setAttribute('aria-modal', 'true'); dk.setAttribute('aria-label', d.pl + ' ' + d.st);
      dk.__s = carry ? {pl: carry.pl, st: carry.st, k: carry.k, ks: carry.ks.slice(), i: carry.i, g: carry.g, m: carry.m, sp: carry.sp} : {pl: d.pl, st: d.st, k: d.k || '', ks: d.k ? [d.k] : [], i: 0, g: null};
      ov.appendChild(dk); document.body.appendChild(ov); document.documentElement.classList.add('stshon'); tile.setAttribute('aria-expanded', 'true');
      try { history.pushState({stdk: 1}, ''); } catch(e){}
      paint(dk); if(!carry || !carry.g || carry.ks.length < 2) load(dk, d);
      try { dk.querySelector('.sdkx').focus({preventScroll: true}); } catch(e){}
    }
    function open(tile){
      if(MODE === 'over') return openSheet(tile);
      var sl = tile.parentNode, old = sl.querySelector(':scope > .stdk'), same = old && old.__t === tile; closeDk(old); if(same){ tile.focus({preventScroll: true}); return; }
      var dk = document.createElement('div'); dk.className = 'stdk'; dk.__t = tile; dk.setAttribute('role', 'region');
      var d = tile.dataset; dk.__s = {pl: d.pl, st: d.st, k: d.k || '', ks: d.k ? [d.k] : [], i: 0, g: null};
      dk.setAttribute('aria-label', d.pl + ' ' + d.st);
      tile.setAttribute('aria-expanded', 'true'); place(dk, tile); paint(dk); load(dk, d);
    }
    function chart(S, ln, big, gs, lab){
      var g = gs || (S.g && S.g.l5) || [], W = 320, H = big ? 176 : 132, top = 18, bot = 24, n = g.length;
      if(!n) return '<p class="sdke">' + (S.g ? 'No games logged for him yet this season.' : 'Reading his games…') + '</p>';
      var vals = g.map(function(x){ return x[2] == null ? 0 : +x[2]; }), mx = Math.max.apply(null, vals.concat([ln != null ? ln * 1.2 : 1, 1])), sc = function(v){ return (H - top - bot) * v / mx; };
      var bw = Math.min(46, (W - 40) / n - 12), gap = (W - 40 - bw * n) / Math.max(1, n), out = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + (lab ? esc(lab) : gs ? 'His ' + n + ' games against similar defenses' : 'Last ' + n + ' games') + '">';
      g.forEach(function(x, j){ var v = x[2] == null ? null : +x[2], h = v == null ? 0 : Math.max(2, sc(v)), X = 4 + gap / 2 + j * (bw + gap), Y = H - bot - h, hit = v != null && ln != null && v >= ln;
        out += '<rect class="sdkb' + (hit ? ' hit' : '') + '" x="' + X.toFixed(1) + '" y="' + Y.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="4"/>'
          + '<text x="' + (X + bw / 2).toFixed(1) + '" y="' + (Y - 5).toFixed(1) + '" text-anchor="middle">' + (v == null ? '–' : esc(v)) + '</text>'
          + '<text class="x" x="' + (X + bw / 2).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle">W' + esc(x[0]) + ' ' + esc(x[1]) + '</text>'; });
      if(ln != null){ var y = (H - bot - sc(ln)).toFixed(1); out += '<line class="ln" x1="0" x2="' + (W - 30) + '" y1="' + y + '" y2="' + y + '"/><text class="lt" x="' + (W - 2) + '" y="' + (+y + 4) + '" text-anchor="end">' + esc(fmt(ln)) + '+</text>'; }
      return out + '</svg>'; }
    function fmt(v){ return (Math.round(v * 10) / 10).toString(); }
    function ladder(S, td, B){
      if(!S.ks.length) return '<p class="sdke">FanDuel has no line on this for him this week.</p>';
      var inSlip = []; try { inSlip = JSON.parse(localStorage.getItem('bs_slipk_w' + ((window.__BSL || {}).week || '')) || '[]') || []; } catch(e){}
      var rows = S.ks.map(function(k, j){ var L = null, rk = null; if(B){ try { L = B.leg(k); rk = B.risk ? B.risk(k) : null; } catch(e){} }
        if(!L){ var own = ((window.__BSL || {}).legs || []).filter(function(x){ return x.k === k; })[0]; if(own) L = {o: own.o, p: own.p}; }
        var ln = lineOf(k), c5 = S.g ? count((S.g.l5 || []).map(function(x){ return x[2]; }), ln) : null, cs = S.g ? count(S.g.all, ln) : null, on = inSlip.indexOf(k) >= 0;
        var rt = rk && rk.n >= 4 ? '<i class="rsk hi">High</i>' : rk && rk.n >= 2 ? '<i class="rsk">Some</i>' : '';
        return '<div class="sdkri' + (j === S.i ? ' on' : '') + '" role="listitem"><button type="button" class="sdkrs" data-ri="' + j + '" aria-pressed="' + (j === S.i) + '"><b>' + (td && ln === 1 ? 'TD' : esc(fmt(ln)) + '+') + '</b><span>' + (L ? esc(am(L.o)) + (L.bsrc ? ' <i class="bsb">' + (L.bsrc === 1 ? 'DK' : 'HR') + '</i>' : '') : '–') + '</span><span>' + (L && L.p ? Math.round(L.p * 100) + '%' : '–') + rt + '</span><span>' + (c5 && c5.n ? c5.h + '/' + c5.n : '–') + '</span><span>' + (cs && cs.n ? cs.h + '/' + cs.n : '–') + '</span></button>'
          + '<button type="button" class="addbs sdkra' + (on ? ' on' : '') + '" data-k="' + esc(k) + '" aria-pressed="' + on + '" aria-label="' + (on ? 'In your slip: ' : 'Add to your slip: ') + esc(S.pl) + ' ' + (td && ln === 1 ? 'anytime TD' : esc(fmt(ln)) + '+') + '">' + (on ? '✓' : '+') + '</button></div>'; }).join('');
      return '<div class="sdkrh" aria-hidden="true"><span>Line</span><span>FanDuel</span><span>Model</span><span>Last 5</span><span>Season</span><span></span></div><div class="sdkr" role="list">' + rows + '</div>'
        + '<p class="sdkn">Tap a line to see it on the chart. Model is our chance; Last 5 and Season count the games at or over the line.</p>'; }
    /* owner 12/21 12:09 AM CT ("2nd page Matchups of similar defenses and how that stat did"): the deck's second page. The same bars and
       the same line as page one, over his games against the defenses nearest this week's opponent in what they allow his position in
       THIS stat (simstat.py; /b/last5.json "sim"), then what this defense itself has let the position do in the stat. A minus is plain
       grey, never red (owner 12/18), and the words say what happened, not what will. */
    var POSN = {QB: 'QBs', RB: 'backs', WR: 'receivers', TE: 'tight ends'};
    function pct(r){ var v = Math.round(r * 100); return '<span class="sdkpc' + (v > 0 ? ' up' : '') + '">' + (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%</span>'; }
    /* owner 12/25 2:15 PM CT ("It'd be amazing to get player quarter usage ... how a player could be involved in the first quarter for
       example or last quarter. I know a lot of users like to play quarter bets"), 6:10 PM ("anything ... that could help with betting on
       this?") and 6:13 PM ("scroll to see even more games earlier in the season. Like you can see how many games he's gone 10+ yards in
       the 1st quarter all season"): the deck's "By quarter" page (quarters.py; /b/last5.json "_" q and "qlg"). "All four" is his average
       in each quarter; a quarter is every game of his season in that quarter, newest at the right and scrolling back, against a line
       the arrows move (a quarter bet has its own line), with the count of games at or over it. When his team is a favorite or an
       underdog this week, one chip keeps to his games in that role and one line says what the league does in the 4th quarter then;
       a running back's share of the opening drive sits beside his share of the game. Context only: nothing reads a quarter back, and
       a minus is never red. */
    var QN = ['1st', '2nd', '3rd', '4th'], QSTEP = {'pass yds': 10, 'rush yds': 5, 'rec yds': 5}, QUSE = {'pass yds': 'at', 'pass TD': 'at', 'rush yds': 'ca', 'rec yds': 'tg', 'rec': 'tg', 'rec TD': 'tg'}, QUN = {tg: 'targets', ca: 'carries', at: 'pass attempts'},
        QANY = {'rec yds': 'catch', 'rec': 'catch', 'rush yds': 'carry', 'pass yds': 'completion', 'TD': 'TD', 'rush TD': 'TD', 'rec TD': 'TD', 'pass TD': 'TD pass'};
    /* owner 12/30 10:22 PM ET (yes to "one line with what we expect this week, like 'about 19 yards in the 1st'"): our projection on the tile x
       the league's share of that quarter, from teams in his spot (favorite or underdog by 4+) where that helped (quarters.py _est). A guide. */
    function qest(S, d, Q){ var E = L5Q && L5Q.est && L5Q.est[S.st], pj = parseFloat(d.pj); if(!E || !(pj > 0)) return null;
      var f = +Q.fav || 0, sh = E[Math.abs(f) >= 4 ? (f > 0 ? 1 : 2) : 0]; return sh.map(function(x){ var v = pj * x; return S.st === 'rec' ? (Math.round(v * 10) / 10).toFixed(1) : String(Math.round(v)); }); }
    function qpage(S, td, d){
      var Q = S.m && S.m.q, V = Q && Q.s && Q.s[S.st];
      if(!Q || !V || !Q.g || Q.g.length < 2) return '<p class="sdke">' + (S.g ? 'No quarter-by-quarter games for him yet.' : 'Reading his games…') + '</p>';
      var n0 = Q.g.length, role = Q.fav ? (Q.fav > 0 ? 1 : -1) : 0, idx = [], j;
      var nrole = role ? (Q.r || []).filter(function(x){ return x === role; }).length : 0, canRole = role && nrole >= 2 && nrole < n0;
      if(S.qr && !canRole) S.qr = false;
      for(j = 0; j < n0; j++) if(!S.qr || Q.r[j] === role) idx.push(j);
      var n = idx.length, at = function(A, j, q){ return +A[j * 4 + q] || 0; }, avg = function(A, q){ var t = 0; idx.forEach(function(j){ t += at(A, j, q); }); return t / n; },
        r1 = function(v){ return (Math.round(v * (td ? 100 : 10)) / (td ? 100 : 10)).toString(); }, what = td ? (S.st === 'pass TD' ? 'TD passes' : 'TDs') : (STN[S.st] || S.st), unit = S.st.indexOf('yds') > 0 ? ' yards' : '',
        uk = QUSE[S.st], U = uk && Q.u && Q.u[uk], qv = S.qv == null ? -1 : S.qv, W = 320, H = 176, top = 18, bot = 24, out, note, rows = '';
      var chips = '<div class="sdkc sdkqc' + (canRole ? ' scr' : '') + '" role="group" aria-label="Pick a quarter"><button type="button" data-qv="-1" aria-pressed="' + (qv < 0) + '">All four</button>'
        + QN.map(function(t, q){ return '<button type="button" data-qv="' + q + '" aria-pressed="' + (qv === q) + '">' + t + '</button>'; }).join('')
        + (canRole ? '<button type="button" data-qr="1" aria-pressed="' + !!S.qr + '">' + (role > 0 ? 'Favorite' : 'Underdog') + '<i>' + nrole + ' games</i></button>' : '') + '</div>';
      var est = qest(S, d, Q), estl = !est ? '' : qv < 0 ? '<p class="sdkqe"><b>This week, about ' + est[0] + (S.st === 'rec' ? ' catches' : ' yards') + ' in the 1st</b><small>Then ' + est[1] + ' in the 2nd, ' + est[2] + ' in the 3rd and ' + est[3] + ' in the 4th. Our ' + esc(d.pj) + ' for the game, split the way the league' + (Math.abs(+Q.fav || 0) >= 4 && S.st !== 'rush yds' ? '\u2019s ' + (Q.fav > 0 ? 'favorites' : 'underdogs') + ' split' : ' splits') + ' it.</small></p>'
          : '<p class="sdkqe"><b>This week, about ' + est[qv] + (S.st === 'rec' ? ' catches' : ' yards') + ' in the ' + QN[qv] + '</b></p>';
      var inrole = S.qr ? (role > 0 ? ' as a favorite' : ' as an underdog') : '';
      if(qv < 0){
        var av = [0, 1, 2, 3].map(function(q){ return avg(V, q); }), mx = Math.max.apply(null, av.concat([td ? 0.2 : 1])), best = av.indexOf(Math.max.apply(null, av)), bw = 46, gap = (W - 40 - bw * 4) / 4;
        out = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="His average ' + esc(what) + ' in each quarter">';
        av.forEach(function(v, q){ var h = Math.max(2, (H - top - bot) * v / mx), X = 20 + gap / 2 + q * (bw + gap), Y = H - bot - h;
          out += '<rect class="sdkb' + (q === best && v > 0 ? ' hit' : '') + '" x="' + X.toFixed(1) + '" y="' + Y.toFixed(1) + '" width="' + bw + '" height="' + h.toFixed(1) + '" rx="4"/><text x="' + (X + bw / 2).toFixed(1) + '" y="' + (Y - 5).toFixed(1) + '" text-anchor="middle">' + esc(r1(v)) + '</text>'
            + '<text class="x" x="' + (X + bw / 2).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle">' + QN[q] + ' qtr</text>'; });
        out += '</svg>';
        note = '<p class="sdkn sdkcn"><b>' + esc(r1(av[0])) + (td ? ' ' + esc(what) : unit) + ' a game in the 1st quarter</b>' + (best > 0 ? ' · ' + esc(r1(av[best])) + ' in the ' + QN[best] + ', his biggest' : ', his biggest')
          + '<small>Averages over his ' + n + ' games' + inrole + ' this season. Tap a quarter for every game.</small></p>';
        if(U) rows += '<div><span>' + QUN[uk].charAt(0).toUpperCase() + QUN[uk].slice(1) + ' a game, by quarter</span><b>' + [0, 1, 2, 3].map(function(q){ return esc(r1(avg(U, q))); }).join(' · ') + '</b></div>';
        var any = function(q){ var A = S.st === 'rec yds' && Q.s.rec ? Q.s.rec : (S.st === 'rush yds' && Q.u && Q.u.ca ? Q.u.ca : V); return idx.filter(function(j){ return at(A, j, q) > 0; }).length; };
        if(QANY[S.st] && S.st !== 'pass yds') rows += '<div><span>Games with a 1st-quarter ' + QANY[S.st] + '</span><b>' + any(0) + ' of ' + n + '</b></div><div><span>Games with a 4th-quarter ' + QANY[S.st] + '</span><b>' + any(3) + ' of ' + n + '</b></div>';
      } else {
        var vals = idx.map(function(j){ return at(V, j, qv); }), a1 = vals.reduce(function(x, y){ return x + y; }, 0) / n, step = td ? 1 : (QSTEP[S.st] || 1);
        S.ql = S.ql || {}; var key = S.st + qv, ln = S.ql[key]; if(ln == null) ln = S.ql[key] = Math.max(step, Math.round(a1 / step) * step);
        var hit = vals.filter(function(v){ return v >= ln; }).length, mxv = Math.max.apply(null, vals.concat([ln * 1.2, 1])), bw2 = 40, pitch = 58, cw = Math.max(W, 12 + n * pitch + 34), sc = function(v){ return (H - top - bot) * Math.max(0, v) / mxv; }, y = (H - bot - sc(ln)).toFixed(1);
        out = '<div class="sdkqs" tabindex="0" aria-label="Every game, oldest first"><svg style="width:' + (cw / W * 100).toFixed(1) + '%" viewBox="0 0 ' + cw + ' ' + H + '" role="img" aria-label="His ' + esc(what) + ' in the ' + QN[qv] + ' quarter, ' + n + ' games">';
        idx.forEach(function(j, i){ var v = vals[i], h = Math.max(2, sc(v)), X = 8 + i * pitch, Y = H - bot - h;
          out += '<rect class="sdkb' + (v >= ln ? ' hit' : '') + '" x="' + X + '" y="' + Y.toFixed(1) + '" width="' + bw2 + '" height="' + h.toFixed(1) + '" rx="4"/><text x="' + (X + bw2 / 2) + '" y="' + (Y - 5).toFixed(1) + '" text-anchor="middle">' + esc(v) + '</text>'
            + '<text class="x" x="' + (X + bw2 / 2) + '" y="' + (H - 8) + '" text-anchor="middle">W' + esc(Q.g[j][0]) + ' ' + esc(Q.g[j][1]) + '</text>'; });
        out += '<line class="ln" x1="0" x2="' + (cw - 30) + '" y1="' + y + '" y2="' + y + '"/><text class="lt" x="' + (cw - 2) + '" y="' + (+y + 4) + '" text-anchor="end">' + esc(ln) + '+</text></svg></div>';
        note = '<p class="sdkn sdkcn"><b>' + hit + ' of ' + n + '</b> games with ' + esc(ln) + '+ ' + esc(td ? what : what.replace(/^(passing|rushing|receiving) /, '$1 ')) + ' in the ' + QN[qv] + ' quarter' + inrole + ' · avg ' + esc(r1(a1))
          + '<small>' + QN[qv] + ' quarter only' + (n > 5 ? ', all ' + n + ' games: slide the chart back for earlier weeks' : '') + '. Set the line to the one your book posts.</small></p>'
          + '<div class="sdkl sdkql"><span class="lad"><button type="button" data-qd="-1"' + (ln <= step ? ' disabled' : '') + ' aria-label="Lower line">‹</button><b>' + esc(ln) + '+</b><button type="button" data-qd="1" aria-label="Higher line">›</button></span>'
          + '<span class="px"><b>' + QN[qv] + '-quarter line</b><small>' + hit + ' of ' + n + ' at or over it</small></span></div>';
        rows += '<div><span>' + QN[qv] + ' quarter, season</span><b>avg ' + esc(r1(a1)) + ' · high ' + esc(Math.max.apply(null, vals)) + ' · low ' + esc(Math.min.apply(null, vals)) + '</b></div>';
        if(U){ var mine = 0, all = 0; idx.forEach(function(j){ for(var q = 0; q < 4; q++){ var x = at(U, j, q); all += x; if(q === qv) mine += x; } }); var lg = L5Q && L5Q.sh && L5Q.sh[uk];
          if(all >= 20) rows += '<div><span>His ' + QUN[uk] + ' in the ' + QN[qv] + '</span><b>' + Math.round(mine / all * 100) + '%' + (lg ? ' · league ' + Math.round(lg[qv] * 100) + '%' : '') + '</b></div>'; }
      }
      if(Q.od && S.st.indexOf('rush') === 0) rows += '<div><span>Opening-drive carry share</span><b>' + Math.round(Q.od[0] / Q.od[1] * 100) + '% · all game ' + Math.round(Q.od[2] / Q.od[3] * 100) + '%</b></div>';
      var RL = L5Q && L5Q.role, rl = '';
      if(role && RL && Math.abs(Q.fav) >= (RL.pts || 4) && (uk === 'tg' || uk === 'ca' || uk === 'at')){ var kk = uk === 'ca' ? 'ca' : 'tg';
        rl = '<p class="sdkn sdkqr"><b>' + esc(d.tm || 'His team') + ' ' + (role > 0 ? 'is favored by ' : 'is an underdog by ') + esc(Math.abs(Q.fav)) + ' this week.</b> League-wide this season, ' + (kk === 'ca' ? 'favorites like that run it ' + (+RL.ca[0]).toFixed(1) + ' times in the 4th quarter and underdogs ' + (+RL.ca[1]).toFixed(1) : 'underdogs like that throw ' + (+RL.tg[1]).toFixed(1) + ' targets in the 4th quarter and favorites ' + (+RL.tg[0]).toFixed(1)) + '.</p>'; }
      return chips + out + estl + note + (rows ? '<div class="sdkm">' + rows + '</div>' : '') + rl + '<p class="sdkn sdkqf">A quarter split is context, not a pick: one quarter is a small sample.' + (n0 < (S.g && S.g.all ? S.g.all.filter(function(v){ return v != null; }).length : n0) ? ' Overtime is not counted.' : '') + '</p>'; }
    function simpage(S, ln, td, big, d){
      var G = S.g, M = S.m || {}, x = G && G.sim, opp = M.opp || d.opp || 'this defense', what = td ? 'touchdowns' : (STN[S.st] || S.st), pos = POSN[M.ps] || '';
      if(!G) return '<p class="sdke">Reading his games…</p>';
      /* owner 12/25 7:30 PM CT ("I'd like to also bet on this page"): page one's own bet row (the line and its arrows, FanDuel's price, + Add,
         the three books) right under these bars, so a step of the line moves both charts and the pick goes to the same slip */
      var bet = S.add ? '<div class="sdkbt">' + S.add + '</div>' : '';
      if(!x) return '<p class="sdke">Not enough games yet to match ' + esc(opp) + ' against the defenses he has faced.</p>' + bet;
      var out = '';
      if(x.g && x.g.length){ var n = x.g.length, c = ln != null ? count(x.g.map(function(q){ return q[2]; }), ln) : null;
        out += '<p class="sdksh">His ' + n + ' games against the defenses most like <b>' + esc(opp) + '</b>' + (pos ? ' for ' + esc(pos) + '’ ' + esc(what) : '') + '</p>' + chart(S, ln, big, x.g) + bet
          + '<div class="sdkm sdksm">' + (c && c.n ? '<div><span>' + (td && ln === 1 ? 'Games with a TD' : 'Over ' + esc(fmt(ln)) + '+') + '</span><b>' + c.h + ' of ' + c.n + '</b></div>' : '')
          + (x.s > 0 ? '<div><span>' + (td ? 'TDs a game' : 'Average') + ' in these<small>season ' + esc(fmt(x.s)) + '</small></span><b>' + esc(fmt(x.v)) + pct(x.v / x.s - 1) + '</b></div>' : ''); }
      else out += '<p class="sdksh">He has not faced enough other defenses for a look-alike set yet.</p>' + bet + '<div class="sdkm sdksm">';
      if(x.lk) out += '<div><span>' + esc(opp) + ' vs ' + esc(pos || 'his position') + '<small>' + esc(what) + ', against their own averages</small></span><b>#' + x.rk + ' of ' + x.of + pct(x.lk - 1) + '</b></div>';
      /* 12/21 1:09 AM CT ("packages, stronger safeties, wr/cb matchups, blitz percentages, trenches ... defensive fronts like 3-4 or 4-3"):
         his corner this week (the row's own Matchup tile, receivers only) and how this defense plays - the same numbers the match uses */
      var mx = S.t && S.t.parentNode ? S.t.parentNode.querySelector('.mxt .mr') : null, lab = mx && mx.querySelector('.ml small');
      if(mx && lab && lab.textContent.trim() === 'WR/CB'){ var mp = mx.querySelector('.mp'), mt = mx.querySelector('.ml').textContent.replace('WR/CB', '').trim(), v = mp ? parseFloat(mp.textContent.replace('−', '-').replace(/[^\d.+-]/g, '')) : NaN;
        out += '<div><span>His corner<small>targets against him vs usual</small></span><b>' + esc(mt.replace(/^vs /, '')) + (isNaN(v) ? '' : pct(v / 100)) + '</b></div>'; }
      out += '</div>';
      var rush = S.st === 'rush yds' || S.st === 'rush TD' || (M.ps === 'RB' && td), P = (L5D[opp] || {})[rush ? 'rush' : 'pass'];
      if(P && P.length) out += '<p class="sdksh sdkhw">How <b>' + esc(opp) + '</b> plays ' + (rush ? 'the run' : 'the pass') + '</p><div class="sdkhp">' + P.map(function(r){
        return '<span><small>' + esc(r[0]) + '</small><b>' + esc(r[1]) + (r[2] ? '<i>#' + r[2] + '</i>' : '') + '</b></span>'; }).join('') + '</div>';
      return out + '<p class="sdkn">Similar = closest in what a defense allows ' + esc(pos || 'his position') + ' in this stat' + (x.sch ? ' and in how it plays' : '') + '. Not a pick: five games is a small sample.'
        + (P && P.length ? ' # is the rank of 32, 1 the most.' + (L5C ? ' <span class="sdkcr">' + esc(L5C) + '</span>' : '') : '') + '</p>'; }
    /* owner 12/30 10:22 PM ET (yes to "a card that shows how similar past legs did"): the "Spots like this" page (spotslike.py, /b/spots.json).
       Follows the line on page one. A miss is grey, never red (owner 12/18); the count and what the prices said stand side by side. */
    var SPT = null, SPTP = null;
    function spots(){ if(!SPTP) SPTP = fetch('/b/spots.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; }).then(function(d){ SPT = d && d.l && String(d.week) === String((window.__BSL || {}).week || d.week) ? d : {l: {}, m: []}; }); return SPTP; }
    function hasSpots(S){ return !!SPT && S.ks.some(function(k){ return !!SPT.l[k]; }); }
    function spotpage(S, ln, td){
      var x = SPT.l[S.ks[S.i] || '']; if(!x) return '<p class="sdke">No past bets close enough to this line. Try the next line over.</p>';
      var un = S.st === 'rec' ? '' : ' yds', wk = SPT.wk || [], word = td ? 'touchdown' : (STN[S.st] || S.st);
      return '<p class="sdksh">Past FanDuel bets most like <b>' + esc(S.pl) + ' ' + (td ? 'to score' : esc(fmt(ln)) + '+ ' + esc(word)) + '</b></p>'
        + '<div class="sdksp"><span><b>' + x[0] + ' of ' + x[1] + '</b><small>came in (' + Math.round(x[0] / x[1] * 100) + '%)</small></span><span><b>' + x[2] + '%</b><small>is what their prices said</small></span></div>'
        + '<p class="sdksh sdkhw"><b>The five closest</b></p><div class="sdkm sdksm">' + x[3].map(function(i){ var m = SPT.m[i]; if(!m) return '';
            return '<div><span><i class="spn">' + esc(m[1]) + ' ' + (td ? 'TD' : esc(fmt(m[2])) + '+') + '</i><small>Week ' + m[0] + ' \u00b7 ' + esc(m[4]) + (m[5] ? ' ' + (m[5] > 0 ? '+' : '\u2212') + Math.abs(m[5]) : '') + ' vs ' + esc(m[6]) + ' \u00b7 ' + esc(am(m[3])) + '</small></span><b class="' + (m[8] ? 'spy' : 'spx') + '">' + (td ? (m[8] ? 'Scored' : 'No TD') : m[7] == null ? (m[8] ? 'Hit' : 'Missed') : esc(m[7]) + un) + (m[8] ? ' \u2713' : ' \u2715') + '</b></div>'; }).join('') + '</div>'
        + '<p class="sdkn">Alike in the bet, the price, his line against his usual, the spread and the total. ' + (wk.length ? 'Weeks ' + wk[0] + ' to ' + wk[1] + ', one per player a game. ' : '') + 'Context, not a pick.</p>'; }
    /* the deck page on screen, and a control on it: the bet row sits on two pages, so focus after a repaint stays on the one he tapped */
    function pageOn(dk){ var p = dk.querySelector('.sdkp'); return p ? p.children[Math.round(p.scrollLeft / Math.max(1, p.clientWidth))] || null : null; }
    function onPage(dk, sel){ var g = pageOn(dk); return (g && g.querySelector(sel)) || dk.querySelector(sel); }
    function count(arr, ln){ var a = (arr || []).filter(function(v){ return v != null; }); return {h: a.filter(function(v){ return v >= ln; }).length, n: a.length}; }
    function paint(dk){
      /* a shared research view (#rs=..., below) opens on its chip and its line once the games and the ladder are in */
      var Wn = dk.__want; if(Wn){ var S0 = dk.__s; if(Wn.lab && S0.m && S0.m.sp){ S0.m.sp.forEach(function(c, j){ if(c.t === Wn.lab && (!c.st || c.st.indexOf(S0.st) >= 0)) S0.sp = j; }); Wn.lab = ''; }
        if(Wn.x != null && S0.ks.length > 1){ for(var wi = 0; wi < S0.ks.length; wi++) if(lineOf(S0.ks[wi]) === Wn.x){ S0.i = wi; Wn.x = null; break; } } }
      var S = dk.__s, t = dk.__t, d = t.dataset, td = !!TDS[S.st], B = shared(), k = S.ks[S.i] || '', L = null, rk = null, big = dk.classList.contains('big');
      if(B && k){ try { L = B.leg(k); rk = B.risk ? B.risk(k) : null; } catch(e){ L = null; } }
      if(!L && k){ var own = ((window.__BSL || {}).legs || []).filter(function(x){ return x.k === k; })[0]; if(own) L = {o: own.o, p: own.p}; }   // before the legs file is in: the page's own leg
      var ln = k ? lineOf(k) : (td ? 1 : null), cur = dk.querySelector('.sdkp'), sx = cur ? cur.scrollLeft : 0, ccur = dk.querySelector('.sdkc'), csx = ccur ? ccur.scrollLeft : 0;
      var c5 = ln != null && S.g ? count((S.g.l5 || []).map(function(x){ return x[2]; }), ln) : null, cs = ln != null && S.g ? count(S.g.all, ln) : null;
      /* owner 12/22 12:39 PM CT (the split chips: "without his WR1, as a favorite", a similar total, "with the game count shown"): a row
         of chips over the first chart. A chip redraws the same bars against the same line from his games in that split (splits.py;
         /b/last5.json "_" sp + gw) and the note says what happened in them, with the season beside it. Context only: no projection,
         probability or pick reads a split, the count is on every chip, and a minus is never red (owner 12/18). */
      var SP = (S.m && S.m.sp) || [], GW = (S.m && S.m.gw) || [], cut = null, C = null;
      if(S.sp != null && SP[S.sp] && S.g && S.g.all && GW.length === S.g.all.length){ C = SP[S.sp]; cut = []; GW.forEach(function(q, j){ if(C.w.indexOf(q[0]) >= 0 && S.g.all[j] != null) cut.push([q[0], q[1], S.g.all[j]]); }); if(!cut.length){ cut = null; C = null; S.sp = null; } } else S.sp = null;
      /* 12/22 4:42 PM CT (defensive schemes, bottom-ten defenses): a chip may belong to some of his stats only (c.st), so a blitz chip
         sits on his receiving stats and a stacked-box chip on his rushing ones. More than four chips ride one row that slides sideways. */
      var SPV = SP.map(function(c, j){ return !c.st || c.st.indexOf(S.st) >= 0 ? j : -1; }).filter(function(j){ return j >= 0; });
      if(C && SPV.indexOf(S.sp) < 0){ cut = null; C = null; S.sp = null; }
      var chips = SPV.length && S.g && GW.length === (S.g.all || []).length ? '<div class="sdkc' + (SPV.length > 3 ? ' scr' : '') + '" role="group" aria-label="Split his games"><button type="button" data-sp="-1" aria-pressed="' + !cut + '">Last 5</button>'
        + SPV.map(function(j){ var c = SP[j]; return '<button type="button" data-sp="' + j + '" aria-pressed="' + (cut && S.sp === j) + '">' + esc(c.t) + '<i>' + c.w.length + ' games</i></button>'; }).join('') + '</div>' : '';
      var note = cut ? (function(){ var vs = cut.map(function(q){ return +q[2]; }), cc = ln != null ? count(vs, ln) : null, av = vs.reduce(function(x, y){ return x + y; }, 0) / vs.length,
          a = (S.g.all || []).filter(function(v){ return v != null; }), sv = a.length ? a.reduce(function(x, y){ return x + y; }, 0) / a.length : null,
          ph = esc(C.k === 'tier' ? 'against the ' + (C.t.replace(/\D+/g, '') || '10') + ' defenses that give ' + ({QB: 'quarterbacks', RB: 'backs', WR: 'receivers', TE: 'tight ends'}[S.m.ps] || 'his position') + ' the ' + (C.d === 'm' ? 'most ' : 'fewest ') + (STN[S.st] || S.st) : C.ph ? C.ph : C.k === 'tot' ? 'with a total near ' + C.t.replace(/^\D+/, '') : C.k === 'fav' ? 'as a favorite' : C.k === 'dog' ? 'as an underdog' : C.t.charAt(0).toLowerCase() + C.t.slice(1)), r2 = function(v){ return (Math.round(v * (td ? 100 : 10)) / (td ? 100 : 10)).toString(); };
        return '<p class="sdkn sdkcn">' + (cc && cc.n ? '<b>' + cc.h + ' of ' + cc.n + '</b> ' + (td && ln === 1 ? 'games with a TD' : 'over ' + esc(fmt(ln)) + '+') + ' ' + ph + ' · ' : '<b>' + vs.length + ' games</b> ' + ph + ' · ')
          + (td ? esc(r2(av)) + ' TDs a game' : 'avg ' + esc(r2(av))) + (sv != null ? ', season ' + esc(r2(sv)) : '')
          + '<small>A split is context, not a pick: small samples swing.' + (cut.length > 5 ? ' Bars show the latest 5 of ' + cut.length + '.' : '') + '</small>' + (C.c && L5C ? '<small class="sdkcr">' + esc(L5C) + '</small>' : '') + '</p>'; })()
        : c5 && c5.n ? '<p class="sdkn">' + (ln != null ? '<b>' + c5.h + ' of ' + c5.n + '</b> ' + (td && ln === 1 ? 'games with a TD' : 'over ' + esc(fmt(ln)) + '+') + ' in his last ' + c5.n + (cs && cs.n > c5.n ? ' · ' + cs.h + ' of ' + cs.n + ' this season' : '') : '') + '</p>' : '';
      /* owner 12/22 7:12 PM CT ("Build steadiness"): one small line under the receiving-yards chart - how wide his weeks have run around
         our number ("most weeks" = six in ten; steady.py; /b/last5.json "sd"). Context only: nothing reads it back, and it is never red text. */
      var stdy = (function(){ var q = S.g && S.g.sd, pv = parseFloat(d.pj); if(!q || cut || td || S.st !== 'rec yds' || !(pv >= 20)) return '';
        var lo = Math.round(pv * q.lo), hi = Math.round(pv * q.hi), mx = Math.max(hi * 1.25, 1), pc = function(v){ return (Math.min(v / mx, 1) * 100).toFixed(1) + '%'; };
        return '<div class="sdks" title="From his ' + q.n + ' games this season: receivers who have run this ' + (q.k === 's' ? 'steady' : 'uneven') + ' land in this range about six weeks in ten."><p><span><b class="sdks-' + esc(q.k) + '">' + esc(q.t) + '</b> · most weeks <b>' + lo + ' to ' + hi + ' yds</b></span></p>'
          + '<div class="sdksb" aria-hidden="true"><i style="left:' + pc(lo) + ';width:' + ((hi - lo) / mx * 100).toFixed(1) + '%"></i><u style="left:' + pc(pv) + '"></u></div></div>'; })();
      var add = '';
      if(k){ /* 12/16 (the Builder on the board): Over / Under where the books post an under on this line (the main line); the under is the
           Builder's own leg, key "<player>|Under <market>|<n>" */
        var k0 = k, uk = k.replace('|', '|Under '), UL = null; if(B && document.body.classList.contains('bbon')){ try { UL = B.leg(uk); } catch(e){ UL = null; } }
        if(S.u && !UL) S.u = false;
        if(S.u){ k = uk; L = UL; try { rk = B.risk ? B.risk(uk) : null; } catch(e){ rk = null; } }
        var lab = S.u ? 'Under ' + esc(fmt(UL.ln != null ? +UL.ln : ln - 0.5)) : esc(fmt(ln)) + '+';
        var ou = UL ? '<div class="bbou" role="group" aria-label="Over or under"><button type="button" data-ou="0" aria-pressed="' + !S.u + '">Over</button><button type="button" data-ou="1" aria-pressed="' + !!S.u + '">Under</button></div>' : '';
        var on = false; try { on = (JSON.parse(localStorage.getItem('bs_slipk_w' + ((window.__BSL || {}).week || '')) || '[]') || []).indexOf(k) >= 0; } catch(e){}
        var risk = rk && rk.n >= 2 ? '<span class="rsk' + (rk.n >= 4 ? ' hi' : '') + '">' + (rk.n >= 4 ? 'High risk' : 'Some risk') + '</span>' : '';
        add = ou + '<div class="sdkl">' + (S.ks.length > 1 ? '<span class="lad"><button type="button" data-dd="-1"' + (S.i <= 0 ? ' disabled' : '') + ' aria-label="Easier line">‹</button><b>' + lab + '</b><button type="button" data-dd="1"' + (S.i >= S.ks.length - 1 ? ' disabled' : '') + ' aria-label="Longer line">›</button></span>' : '')
          + '<span class="px"><b>' + (L ? ['FanDuel', 'DK', 'HR'][L.bsrc || 0] + ' ' + am(L.o) : (S.ks.length > 1 || !B ? 'FanDuel' : '')) + '</b><small>' + (L && L.p ? 'model ' + Math.round(L.p * 100) + '%' : (L && L.nm ? 'no model read' : '')) + risk + '</small></span>'
          + '<button type="button" class="addbs sdka' + (on ? ' on' : '') + '" data-k="' + esc(k) + '" aria-pressed="' + on + '" aria-label="' + (on ? 'In your slip: ' : 'Add to your slip: ') + esc(S.pl) + ' ' + (td && ln === 1 ? 'anytime TD' : lab + ' ' + esc(STN[S.st] || S.st)) + '">' + (on ? 'In slip ✓' : '+ Add') + '</button></div><div class="bbbk" data-k="' + esc(k) + '"></div>'; k = k0; }
      S.add = add;   // simpage() shows the same row
      var pj = d.pj, mk = '<div class="sdkm">'
        + (d.tm && d.o ? '<div><span>' + esc(d.tm) + ' offense, ' + esc(STN[S.st] || S.st) + '</span><b>#' + esc(d.o) + (d.o3 ? ' · last 3 #' + esc(d.o3) : '') + '</b></div>' : '')
        + (d.opp && d.r ? '<div><span>' + esc(d.opp) + ' defense allows</span><b>#' + esc(d.r) + (d.r3 ? ' · last 3 #' + esc(d.r3) : '') + '</b></div>' : '')
        + '<div><span>Our projection</span><b>' + esc(pj) + (ln != null && !td ? ' · line ' + esc(fmt(ln)) + '+' : '') + '</b></div>'
        + (S.g && S.g.all && S.g.all.length ? (function(){ var a = S.g.all.filter(function(v){ return v != null; }); if(!a.length) return ''; var av = a.reduce(function(x, y){ return x + y; }, 0) / a.length;
            return '<div><span>This season (' + a.length + ' game' + (a.length === 1 ? '' : 's') + ')</span><b>avg ' + esc(fmt(av)) + ' · high ' + esc(fmt(Math.max.apply(null, a))) + ' · low ' + esc(fmt(Math.min.apply(null, a))) + '</b></div>'; })() : '')
        + '</div>' + (d.r || d.o ? '<p class="sdkn">Ranks: 1 = produces or allows the most, so a low defense number is a soft matchup.</p>' : '');
      var lad = big ? ladder(S, td, B) : '';
      var pages = [['Last 5', '<section class="sdkg" aria-label="Last games and the line">' + chips + (cut ? chart(S, ln, big, cut.slice(-5), 'His games: ' + C.t) : chart(S, ln, big)) + note + stdy + add
        /* 12/22 4:42 PM CT ("Sharing research with a group"): the view on screen - his stat, the chip, the line - goes to a chat as a small card that opens it again */
        + (note ? '<button type="button" class="sdksh" data-shl="' + esc(C ? C.t : '') + '" data-shx="' + (ln != null ? ln : '') + '">Share this view to a chat ›</button>' : '') + '</section>']];
      if(S.m && S.m.q && S.m.q.s && S.m.q.s[S.st]) pages.push(['By quarter', '<section class="sdkg" aria-label="His games by quarter">' + qpage(S, td, d) + '</section>']);
      S.t = t; if(S.st !== 'rush+rec') pages.push(['Similar D’s', '<section class="sdkg" aria-label="This stat against similar defenses">' + simpage(S, ln, td, big, d) + '</section>']);
      if(hasSpots(S)) pages.push(['Spots like this', '<section class="sdkg" aria-label="Past bets like this one">' + spotpage(S, ln, td) + '</section>']);
      if(big) pages.push(['Every line', '<section class="sdkg" aria-label="Every FanDuel line">' + lad + '</section>']);
      pages.push(['Matchup', '<section class="sdkg" aria-label="Matchup and season">' + mk + '</section>']);
      var sub = esc(td ? 'touchdowns' : STN[S.st] || S.st) + (big && d.opp ? ' · ' + (d.tm ? esc(d.tm) + ' ' : '') + 'vs ' + esc(d.opp) : '');
      dk.innerHTML = (big ? '<span class="stgrab" aria-hidden="true"></span>' : '') + '<div class="sdkh"><b>' + esc(S.pl) + '<small>' + sub + '</small></b>' + '<button type="button" class="sdksh2" aria-label="Share this as a picture">Share</button>' + (big ? '' : '<button type="button" class="sdkup" aria-label="Open over the board">' + UP + '</button>') + '<button type="button" class="sdkx" aria-label="Close">✕</button></div>'
        + (big ? '<div class="sdkt" role="tablist">' + pages.map(function(pg, j){ return '<button type="button" role="tab" data-pg="' + j + '" aria-current="' + (j === 0) + '">' + pg[0] + '</button>'; }).join('') + '</div>' : '')
        + '<div class="sdkp" tabindex="0">' + pages.map(function(pg){ return pg[1]; }).join('') + '</div>'
        + (big ? '' : '<div class="sdkd">' + pages.map(function(pg, j){ return '<button type="button" data-pg="' + j + '" aria-label="' + pg[0] + '" aria-current="' + (j === 0) + '"><i></i></button>'; }).join('') + '</div>');
      var qs = dk.querySelector('.sdkqs'); if(qs) qs.scrollLeft = S.qsx != null ? S.qsx : qs.scrollWidth; S.qsx = null;
      var p = dk.querySelector('.sdkp'); if(sx) p.scrollLeft = sx; var cn = dk.querySelector('.sdkc'), con = cn && cn.querySelector('[aria-pressed="true"]'); if(cn){ if(csx) cn.scrollLeft = csx; if(con && (con.offsetLeft < cn.scrollLeft || con.offsetLeft + con.offsetWidth > cn.scrollLeft + cn.clientWidth - 24)) cn.scrollLeft = Math.max(0, con.offsetLeft - 40); }
      /* 12/30 (owner's recording: a quick swipe ran past the last page to an empty panel, and the panel changed height under his finger): the dots
         follow the swipe, the height waits for it. In the board's own panel the pager is as tall as the page showing (12/29), set once the page has come to rest */
      var pgAt = function(){ return Math.max(0, Math.min(p.children.length - 1, Math.round(p.scrollLeft / Math.max(1, p.clientWidth)))); }, tid = 0;
      var dots = function(){ var pg = pgAt(); dk.querySelectorAll('[data-pg]').forEach(function(b){ var v = +b.dataset.pg === pg ? 'true' : 'false'; if(b.getAttribute('aria-current') !== v) b.setAttribute('aria-current', v); }); };
      var fit = function(){ clearTimeout(tid); if(dk.classList.contains('big')) return; var pg = pgAt(), sec = p.children[pg]; if(!sec || Math.abs(p.scrollLeft - pg * p.clientWidth) > 4) return;
        var h = sec.offsetHeight; if(h > 0 && p.__h !== h){ p.__h = h; p.style.height = h + 'px'; } };
      dots(); fit(); p.addEventListener('scroll', function(){ dots(); clearTimeout(tid); tid = setTimeout(fit, 140); }, {passive: true}); p.addEventListener('scrollend', fit);
    }
    /* owner 12/22 4:42 PM CT ("Please work on ALL items"; A4: "Individual player projections ... Custom research charts ... Each graphic
       should automatically inherit your branding and link back to the relevant page"): Share on a deck makes a picture of what is on it.
       The first page with "Last 5" on is the projection (our number, the line, FanDuel's price, the model's chance, his last games); a
       split chip, or the Similar D's page, is a research chart of those games with the count of games in its strip. Drawn by
       sharepic.py's kit pictures and shown in "Share this picture?" before anything leaves the page. */
    function sharePic(dk, btn){ if(!window.bsShare) return; var S = dk.__s, d = dk.__t.dataset, td = !!TDS[S.st], B = shared(), k = S.ks[S.i] || '', L = null, ln = k ? lineOf(k) : (td ? 1 : null), G = S.g || {}, M = S.m || {};
      if(B && k){ try { L = B.leg(k); } catch(e){ L = null; } } if(!L && k){ var own = ((window.__BSL || {}).legs || []).filter(function(x){ return x.k === k; })[0]; if(own) L = {o: own.o, p: own.p}; }
      var p = dk.querySelector('.sdkp'), pg = p ? Math.round(p.scrollLeft / Math.max(1, p.clientWidth)) : 0, on = pageOn(dk), sim = !!on && (on.getAttribute('aria-label') || '').indexOf('similar defenses') >= 0, wk = (window.__BSL || {}).week || '', what = td ? 'touchdowns' : (STN[S.st] || S.st), opp = M.opp || d.opp || '';
      var stat = what.charAt(0).toUpperCase() + what.slice(1), card = dk.__t.closest('.card'), gid = card && card.id ? card.id : '', url = 'betsweep.co/boards/' + (gid ? '#' + gid : '');
      var o = {pl: S.pl, stat: stat, tm: d.tm || '', opp: opp, week: wk, ln: ln, td: td, site: 'betsweep.co/boards'}, SP = M.sp || [], GW = M.gw || [], cut = null, lab = '';
      if(sim && G.sim && G.sim.g && G.sim.g.length){ cut = G.sim.g; lab = 'against defenses like ' + opp; }
      else if(pg === 0 && S.sp != null && SP[S.sp] && G.all && GW.length === G.all.length){ var C = SP[S.sp]; cut = []; GW.forEach(function(q, j){ if(C.w.indexOf(q[0]) >= 0 && G.all[j] != null) cut.push([q[0], q[1], G.all[j]]); });
        lab = C.k === 'tot' ? 'with a total near ' + C.t.replace(/^\D+/, '') : C.k === 'fav' ? 'as a favorite' : C.k === 'dog' ? 'as an underdog' : C.t.charAt(0).toLowerCase() + C.t.slice(1); }
      var a = (G.all || []).filter(function(v){ return v != null; }), sv = a.length ? a.reduce(function(x, y){ return x + y; }, 0) / a.length : null, slug = S.pl + ' ' + S.st + ' week ' + wk;
      if(cut && cut.length){ o.label = lab; o.games = cut; o.seasonAvg = sv; o.file = slug + ' research'; o.title = S.pl + ': ' + what + ' ' + lab;
        o.text = S.pl + ', ' + what + ' ' + lab + ' (' + cut.length + (cut.length === 1 ? ' game' : ' games') + '). The research behind the pick: ' + url; return window.bsShare.make('chart', o, btn); }
      o.pj = d.pj; o.games = G.l5 || []; o.season = G.all || []; if(L && !S.u){ o.price = L.o; o.chance = L.p; } o.file = slug + ' projection'; o.title = S.pl + ' by the BetSweep model';
      o.text = S.pl + ': our number is ' + d.pj + ' ' + what + (ln != null && !td ? ', the line is ' + fmt(ln) + '+' : '') + '. ' + url; return window.bsShare.make('projection', o, btn); }
    /* 12/28 (rushrec.py): the rush + rec row and its open panel stay on one line, whichever is stepped */
    function stepped(dk){ try { document.dispatchEvent(new CustomEvent('bs:deckline', {detail: {tile: dk.__t, k: dk.__s.ks[dk.__s.i]}})); } catch(e){} }
    window.bsDeckLine = function(tile, k){ [].forEach.call(document.querySelectorAll('.stdk'), function(dk){ if(dk.__t !== tile) return; var i = dk.__s.ks.indexOf(k); if(i >= 0){ dk.__s.i = i; paint(dk); } }); };
    document.addEventListener('click', function(ev){
      var t = ev.target; if(!t.closest) return;
      if(t.classList && t.classList.contains('stshb')){ closeDk(document.querySelector('.stsh .stdk')); return; }
      var dk = t.closest('.stdk');
      if(dk){ if(t.closest('.sdksh2')){ sharePic(dk, t.closest('.sdksh2')); return; }
        if(t.closest('.sdkx')){ var tl = dk.__t; closeDk(dk); if(tl) try { tl.focus({preventScroll: true}); } catch(e){} return; }
        var ouB = t.closest('[data-ou]'); if(ouB){ dk.__s.u = ouB.dataset.ou === '1'; paint(dk); var ob = onPage(dk, '[data-ou="' + ouB.dataset.ou + '"]'); if(ob) ob.focus({preventScroll: true}); return; }
        var shB = t.closest('button.sdksh'); if(shB){ var nn = dk.querySelector('.sdkp > .sdkg .sdkn'), cl = nn ? nn.cloneNode(true) : null; if(cl) [].forEach.call(cl.querySelectorAll('small'), function(x){ x.remove(); });
          var S9 = dk.__s, lab9 = shB.getAttribute('data-shl') || '';
          try { localStorage.setItem('bs_rshare', JSON.stringify({at: Date.now(), t: S9.pl + ' \u00b7 ' + (STN[S9.st] || S9.st) + ' \u00b7 ' + (lab9 || 'Last 5'), l: cl ? cl.textContent.replace(/\s+/g, ' ').trim() : '',
            u: location.pathname + '#rs=' + [S9.pl, S9.st, lab9, shB.getAttribute('data-shx') || ''].map(encodeURIComponent).join(';')})); } catch(e){}
          location.href = '/messages/#share'; return; }
        var qvB = t.closest('[data-qv]'); if(qvB){ dk.__s.qv = +qvB.dataset.qv < 0 ? null : +qvB.dataset.qv; paint(dk); var qb = dk.querySelector('[data-qv="' + qvB.dataset.qv + '"]'); if(qb) qb.focus({preventScroll: true}); return; }
        var qrB = t.closest('[data-qr]'); if(qrB){ dk.__s.qr = !dk.__s.qr; paint(dk); var qb2 = dk.querySelector('[data-qr]'); if(qb2) qb2.focus({preventScroll: true}); return; }
        var qdB = t.closest('[data-qd]'); if(qdB && !qdB.disabled){ var S7 = dk.__s, k7 = S7.st + S7.qv, st7 = TDS[S7.st] ? 1 : (QSTEP[S7.st] || 1), qs7 = dk.querySelector('.sdkqs'); S7.ql[k7] = Math.max(st7, S7.ql[k7] + st7 * (+qdB.dataset.qd)); S7.qsx = qs7 ? qs7.scrollLeft : null; paint(dk); var qb3 = dk.querySelector('[data-qd="' + qdB.dataset.qd + '"]'); if(qb3 && !qb3.disabled) qb3.focus({preventScroll: true}); return; }
        var spB = t.closest('[data-sp]'); if(spB){ var sv = +spB.dataset.sp; dk.__s.sp = sv < 0 || dk.__s.sp === sv ? null : sv; paint(dk); var sb = dk.querySelector('[data-sp="' + (dk.__s.sp == null ? -1 : sv) + '"]'); if(sb) sb.focus({preventScroll: true}); return; }
        var st = t.closest('[data-dd]'); if(st && !st.disabled){ var S = dk.__s; S.i = Math.max(0, Math.min(S.ks.length - 1, S.i + (+st.dataset.dd))); stepped(dk); paint(dk); var nb = onPage(dk, '[data-dd="' + st.dataset.dd + '"]'); if(nb && !nb.disabled) nb.focus({preventScroll: true}); return; }
        if(t.closest('.sdkup')){ var tl2 = dk.__t, S2 = dk.__s; closeDk(dk); openSheet(tl2, S2); return; }
        var ri = t.closest('[data-ri]'); if(ri){ dk.__s.i = +ri.dataset.ri; stepped(dk); paint(dk); var b2 = dk.querySelector('[data-ri="' + ri.dataset.ri + '"]'); if(b2) b2.focus({preventScroll: true}); return; }
        var pg = t.closest('[data-pg]'); if(pg){ var p = dk.querySelector('.sdkp'); p.scrollTo({left: +pg.dataset.pg * p.clientWidth, behavior: 'smooth'}); return; }
        if(t.closest('.addbs')) setTimeout(function(){ if(dk.isConnected) paint(dk); }, 0);   // the page's own handler adds it; then the button says so
        return; }
      var tile = t.closest('.pdetail .sl .sc[data-st]'); if(!tile || t.closest('.addbs, a, button')) return;
      ev.preventDefault(); open(tile);
    });
    document.addEventListener('keydown', function(ev){ var t = ev.target; if(!t || !t.matches) return;
      if(t.matches('.pdetail .sl .sc[data-st]') && (ev.key === 'Enter' || ev.key === ' ')){ ev.preventDefault(); open(t); return; }
      if(ev.key === 'Escape'){ var dk = (t.closest && t.closest('.stdk')) || document.querySelector('.stsh .stdk'); if(dk){ var tl = dk.__t; closeDk(dk); if(tl) try { tl.focus({preventScroll: true}); } catch(e){} } } });
    window.addEventListener('popstate', function(){ var dk = document.querySelector('.stsh .stdk'); if(dk) closeDk(dk, true); });
    /* 12/22 4:42 PM CT: a research view shared to a chat (.sdksh above; messages.py draws the card) comes back as /boards/#rs=<player>;<stat>;<chip>;<line>.
       Open his game card, his row and that stat's deck, on the chip and line the sender was looking at. A player or chip that is gone
       (a new week, a scratch) opens what is still there and nothing else. */
    function fromLink(){ var m = /^#rs=(.+)$/.exec(location.hash || ''); if(!m) return; var q = m[1].split(';').map(function(x){ try { return decodeURIComponent(x); } catch(e){ return ''; } });
      var li = [].filter.call(document.querySelectorAll('section.card li.pl'), function(l){ return l.getAttribute('data-pl') === q[0]; })[0]; if(!li){ if(window.bsGames && window.bsGamesLeft() && !fromLink.w){ fromLink.w = 1; window.bsGames().then(fromLink); } return; }   /* 12/26 (gamelater.py): his game is still on its way */
      var c = li.closest('section.card'), v = c.querySelector(':scope > .vbtns .vbtn[data-view="proj"]'); if(v && c.getAttribute('data-view') !== 'proj') v.click(); else c.classList.add('expanded');
      if(li.classList.contains('xtra')) c.classList.add('open');
      var pr = li.querySelector(':scope > .prow'); if(pr && pr.getAttribute('aria-expanded') !== 'true') pr.click();
      var n = 0, go = function(){ var tile = [].filter.call(li.querySelectorAll('.pdetail .sl .sc[data-st]'), function(x){ return x.dataset.st === q[1] || (x.dataset.st === 'TD' && / TD$/.test(q[1])); })[0];   /* 12/28: a back's rush TD and rec TD boxes are one; a view shared before that opens it */
        if(!tile){ if(++n < 30) setTimeout(go, 100); return; }
        if(MODE === 'over'){ openSheet(tile); } else { var old = tile.parentNode.querySelector(':scope > .stdk'); if(!old || old.__t !== tile) open(tile); }
        var dk = MODE === 'over' ? document.querySelector('.stsh .stdk') : tile.parentNode.querySelector(':scope > .stdk'); if(!dk) return;
        dk.__want = {lab: q[2] || '', x: q[3] !== '' && q[3] != null && !isNaN(+q[3]) ? +q[3] : null}; paint(dk);
        setTimeout(function(){ try { (MODE === 'over' ? dk : li).scrollIntoView({block: 'start'}); } catch(e){} }, 250); };
      setTimeout(go, 60); }
    /* on a fresh load the link waits for every script on the page: the row and card handlers it presses are registered after this one */
    window.addEventListener('hashchange', fromLink); if(document.readyState === 'complete') setTimeout(fromLink, 0); else window.addEventListener('load', function(){ setTimeout(fromLink, 0); });
  })();
  // owner 12/6 10:28 PM: the weather chip opens and closes the card's rain-by-hour panel (wx_hours.py), so the card keeps its size until asked
  document.addEventListener('click', function(ev){ var w = ev.target.closest && ev.target.closest('.wx[data-wxh]'); if(!w) return; var p = document.getElementById(w.getAttribute('data-wxh')); if(!p) return;
    var o = !p.classList.contains('open'), b = w.querySelector('button.wxv'); p.classList.toggle('open', o); if(b) b.setAttribute('aria-expanded', o ? 'true' : 'false'); });
  // Game Script / Projections buttons: open the card on that view (scorecard pages) or jump to it.
  document.querySelectorAll('.vbtn[data-view]').forEach(function(b){
    b.addEventListener('click', function(ev){
      ev.stopPropagation(); var card = b.closest('.card'); if(!card) return; var v = b.dataset.view;
      if(card.dataset.view === v && card.classList.contains('expanded')){ delete card.dataset.view; card.classList.remove('expanded'); card.scrollIntoView({block:'nearest'}); return; }
      card.dataset.view = v; card.classList.add('expanded');
      var target = card.querySelector(v === 'script' ? '.scripts' : '.cols');
      if(target && !document.body.classList.contains('compact')) target.scrollIntoView({block:'start', behavior:'smooth'});
      else card.scrollIntoView({block:'start', behavior:'smooth'});
    });
  });
  /* 12/15 (page weight, gap item 4): on the published page a player's fold-out is not in the HTML. build_site.detach_details moves every
     one into a pd-<hash>.json beside the page (the row keeps its place in data-pd) - 1.6 MB of the page's 2.6 MB was
     closed rows. The file is fetched once, when a card is opened or a row is first pressed, and a row is written from it when it opens.
     Whatever reads the buttons inside a row (the slip's In-slip ticks, the kickoff lock) runs again on 'bs:fill'. out/matchup-boards.html,
     the Game Desk pages and render_images keep every row whole, so this only runs on the site's /boards/. */
  /* 12/22 (owner: "Please work on ALL items" - load only the open game): the fold-outs are one file per game now (window.__BSPG =
     {card id: file}; a row's data-pd is its place in its own game's file). A press on a game fetches that game's file - about a
     sixteenth of the old whole-week file - and no other game's. window.bsFill() still writes every row (it asks for every file). */
  var PD = {};
  function pdKey(d){ var c = d.closest && d.closest('section.card[id]'), G = window.__BSPG || {}, k = c ? c.id : ''; return G[k] ? k : (G[''] && !c ? '' : null); }
  function pdFile(k){ var G = window.__BSPG; if(!G || k == null || !G[k]) return null;
    return PD[k] || (PD[k] = fetch(G[k]).then(function(r){ if(!r.ok) throw new Error(r.status); return r.json(); })['catch'](function(e){ PD[k] = null; throw e; })); }
  function pdFill(d){ var k = d.getAttribute('data-pd'), p; if(k == null) return Promise.resolve(d); if(d.__pdw) return d.__pdw; if(!(p = pdFile(pdKey(d)))) return Promise.resolve(d);
    d.classList.remove('pderr'); d.setAttribute('aria-busy', 'true');
    return (d.__pdw = p.then(function(a){ d.__pdw = null; d.removeAttribute('aria-busy'); if(d.getAttribute('data-pd') !== k) return d;
      d.removeAttribute('data-pd'); d.innerHTML = a[+k] || ''; try { document.dispatchEvent(new CustomEvent('bs:fill', {detail: d})); } catch(e){} return d; },
      function(){ d.__pdw = null; d.removeAttribute('aria-busy'); d.classList.add('pderr'); d.innerHTML = '<button type="button" class="pdre" onclick="event.stopPropagation();location.reload()">Reload the board</button>'; return d; })); }
  // every row under root (default: the page) written now; resolves once they are in. Suites and the screenshot tools call it before they read closed rows.
  window.bsFill = function(root){ if(!root && window.bsGames && window.bsGamesLeft()) return window.bsGames().then(function(){ return window.bsFill(document); });   /* 12/26 (gamelater.py): every game first, then every row */
    return Promise.all([].map.call((root || document).querySelectorAll('.pdetail[data-pd]'), pdFill)); };
  function pdAhead(el){ var p = pdFile(pdKey(el)); if(p) p['catch'](function(){}); }
  document.addEventListener('pointerdown', function(e){ var t = e.target && e.target.closest && e.target.closest('.card[data-ko] .hd, .vbtn[data-view], li.pl'); if(t) pdAhead(t); }, true);
  // Player rows: tap the name line to open his stats, flags and best leg.
  function rowTaps(root){ root.querySelectorAll('.pl .prow').forEach(function(b){ if(b.__row) return; b.__row = 1;
    b.addEventListener('click', function(ev){ if(ev.target.closest && ev.target.closest('.bbq[data-k]')) return; /* 12/16: the row's ticket adds a leg, it does not open the row */ ev.stopPropagation(); var d = b.parentNode.querySelector('.pdetail'); if(!d) return; if(d.hidden) pdFill(d); d.hidden = !d.hidden; b.setAttribute('aria-expanded', String(!d.hidden)); });
  }); }
  rowTaps(document); document.addEventListener('bs:game', function(e){ rowTaps(e.detail); });   // 12/26 (gamelater.py): a lower game's rows arrive after the page
  // Script bar: tap a slice to swap in that game script's plays and slip.
  document.querySelectorAll('.scripts i[data-sc]').forEach(function(seg){
    function pick(){
      var card = seg.closest('.card'), k = seg.dataset.sc; if(!card) return;
      card.querySelectorAll('.scripts i[data-sc]').forEach(function(s){ s.classList.toggle('on', s === seg); });
      card.querySelectorAll('.splays[data-sc],.slip[data-sc]').forEach(function(el){ el.hidden = el.dataset.sc !== k; });
    }
    seg.addEventListener('click', pick);
    seg.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' || ev.key === ' '){ ev.preventDefault(); pick(); } });
  });
  var kb = document.getElementById('keybtn'), kl = document.getElementById('keylist');
  if(kb && kl){ kb.addEventListener('click', function(){ kl.hidden = !kl.hidden; kb.setAttribute('aria-expanded', String(!kl.hidden)); }); }
  document.querySelectorAll('.snap.more').forEach(function(btn){
    btn.addEventListener('click', function(){
      var card = document.getElementById(btn.dataset.target); if(!card) return;
      card.classList.toggle('open'); btn.textContent = card.classList.contains('open') ? 'Show fewer' : 'Show all players';
    });
  });
  document.querySelectorAll('button.snap.story').forEach(function(btn){ btn.addEventListener('click', function(){ renderStory(btn); }); });
  // Pre-rendered images (links written by render_images.py): show inline instead of opening a tab, because the
  // artifact viewer can block pop-ups and Safari blocks canvas export. Offer the native share sheet when available.
  document.querySelectorAll('a.snap[href]').forEach(function(a){
    a.addEventListener('click', function(ev){
      ev.preventDefault();
      var card = a.closest('.card'); if(!card) return;
      var old = card.querySelector('.shotwrap');
      if(old && old.dataset.src === a.getAttribute('href')){ old.remove(); return; }
      if(old) old.remove();
      var wrap = document.createElement('div'); wrap.className='shotwrap'; wrap.dataset.src = a.getAttribute('href');
      var img = document.createElement('img'); img.className='shot'; img.alt = a.textContent; img.src = a.href; img.loading = 'eager';
      if(a.classList.contains('story')) img.style.maxWidth = '320px';
      var note = document.createElement('p'); note.className='shotnote'; note.textContent = 'Loading image…';
      var row = document.createElement('p'); row.className='shotnote';
      var share = document.createElement('button'); share.type='button'; share.className='snap'; share.textContent = (navigator.share ? 'Share / save' : 'Open full size');
      var hide = document.createElement('button'); hide.type='button'; hide.className='snap'; hide.textContent='Hide'; hide.style.marginLeft='8px';
      row.appendChild(share); row.appendChild(hide);
      wrap.appendChild(img); wrap.appendChild(note); wrap.appendChild(row); card.appendChild(wrap);
      img.onload = function(){ note.textContent = 'Long-press (phone) or right-click (desktop) the image to save it' + (navigator.share ? ', or use Share / save.' : '.') + ' ' + img.naturalWidth + '×' + img.naturalHeight; };
      img.onerror = function(){ note.textContent = 'Image failed to load: ' + a.href; };
      hide.addEventListener('click', function(){ wrap.remove(); });
      share.addEventListener('click', function(){
        if(!navigator.share){ window.open(a.href, '_blank'); return; }
        share.disabled = true; share.textContent = 'Preparing…';
        fetch(a.href).then(function(r){ return r.blob(); }).then(function(blob){
          var name = a.getAttribute('href').split('/').pop();
          var file = new File([blob], name, {type: 'image/png'});
          var data = {files: [file], title: 'BetSweep ' + a.textContent};
          if(navigator.canShare && !navigator.canShare(data)) data = {title: 'BetSweep', url: a.href};
          return navigator.share(data);
        }).then(function(){ share.disabled=false; share.textContent='Share / save'; })
          .catch(function(e){ share.disabled=false; share.textContent='Share / save'; if(e && e.name !== 'AbortError') note.textContent = 'Share not available here (' + (e.message||e) + '). Long-press the image to save it instead.'; });
      });
      wrap.scrollIntoView({block: 'nearest', behavior: 'smooth'});
    });
  });
  document.querySelectorAll('button.snap:not(.story):not(.more)').forEach(function(btn){
    btn.addEventListener('click', function(){
      var card = document.getElementById(btn.dataset.target);
      if(!card || typeof html2canvas!=='function'){ btn.textContent='Image tool did not load'; return; }
      btn.disabled = true; btn.textContent = 'Rendering…';
      var old = card.querySelector('.shotwrap'); if(old) old.remove();
      var wasOpen = card.classList.contains('open'); card.classList.add('open');
      shoot(card, {}).then(function(canvas){
        if(!wasOpen) card.classList.remove('open'); return framed(canvas, false); }).then(function(canvas){
        deliver(card, canvas, 'Card image', function(){ btn.disabled=false; btn.textContent='Copy card as image'; });
      }).catch(function(e){ if(!wasOpen) card.classList.remove('open'); fail(btn, 'Copy card as image', e); });
    });
  });
})();
