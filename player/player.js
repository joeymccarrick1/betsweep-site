
(function(){
  /* owner 11/28 1:20 PM: a star keeps a player in "your players" - on this device only (bs_favp: [{s, n, t}]), like your team */
  var KEY = 'bs_favp';
  function get(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function paint(){ var a = get(); [].forEach.call(document.querySelectorAll('button.pfav'), function(b){ var on = a.some(function(x){ return x.s === b.getAttribute('data-slug'); });
    b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.firstChild.textContent = on ? '\u2605' : '\u2606'; b.setAttribute('aria-label', (on ? 'Remove ' : 'Add ') + b.getAttribute('data-n') + (on ? ' from' : ' to') + ' your players'); }); }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('button.pfav'); if(!b) return; var s = b.getAttribute('data-slug'), a = get(), had = a.some(function(x){ return x.s === s; });
    a = had ? a.filter(function(x){ return x.s !== s; }) : a.concat([{s: s, n: b.getAttribute('data-n'), t: b.getAttribute('data-t')}]);
    try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(x){} paint(); });
  window.addEventListener('storage', function(e){ if(e.key === KEY) paint(); }); paint();
  /* the Players list: a row of your players above it */
  var pd = document.querySelector('.pd'), a0 = get(); if(pd && a0.length && !document.querySelector('.pmine')){ var row = document.createElement('p'); row.className = 'pmine';
    row.innerHTML = '<b>\u2605 Your players</b>' + a0.map(function(x){ return '<a href="/player/' + encodeURIComponent(x.s) + '/">' + String(x.n).replace(/[&<>"]/g, '') + ' <small>' + String(x.t || '').replace(/[^A-Z]/g, '') + '</small></a>'; }).join('');
    pd.insertBefore(row, pd.firstChild); }
})();
(function(){
  /* owner 11/28 1:12 PM: a tap on a stat box charts that stat by week; a projection is a dashed line */
  var dj = document.getElementById('usedata'), bx = document.getElementById('ubars'), cap = document.getElementById('uchart'); if(!dj || !bx) return;
  var D = {}; try { D = JSON.parse(dj.textContent); } catch(e){ return; }
  function draw(key){ var S = D.s[key]; if(!S) return; var vs = S.v.filter(function(v){ return v != null; }), top = Math.max.apply(null, vs.concat([S.p || 0, S.pct ? 100 : 0.0001]));
    if(S.pct) top = 100;
    var h = '';
    D.w.forEach(function(w, i){ var v = S.v[i], hh = v == null ? 0 : Math.max(2, Math.round(v / top * 100));
      var o = (D.o || [])[i], g = !!(D.d || [])[i];
      h += '<button type="button" class="ubar" data-i="' + i + '" aria-pressed="' + (SEL === i) + '"' + (g ? '' : ' disabled') + ' title="Week ' + w + (o ? ' vs ' + o : '') + ': ' + (v == null ? (o ? 'no data' : 'did not play') : v + (S.pct ? '%' : '')) + '"><b class="bv">' + (v == null ? '' : (S.pct ? Math.round(v) + '%' : (Math.round(v * 10) / 10))) + '</b><em class="pl"><i style="height:' + hh + '%"></i></em><span>' + (o ? 'W' + w : 'out') + '</span><small class="uo">' + (o || '') + '</small></button>'; });
    if(S.p != null) h += '<p class="pjl" style="bottom:calc(4px + 33px + 80px * ' + Math.min(1, S.p / top) + ')"></p>';
    bx.innerHTML = h; bx.setAttribute('aria-label', S.l + ' by week');
    if(cap) cap.innerHTML = '<b>' + S.l + '</b> by week' + (S.p != null ? ' \u00b7 dashed line: Week ' + D.W + ' projection, <b>' + S.p + '</b>' : '');
    [].forEach.call(document.querySelectorAll('.use button.ucell'), function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-s') === key ? 'true' : 'false'); }); }
  var SEL = -1, gp = document.getElementById('ugame');
  function game(i){ SEL = SEL === i ? -1 : i;   // owner 11/29: tap a bar for that game's full line; tap it again to close
    [].forEach.call(bx.querySelectorAll('.ubar'), function(b){ b.setAttribute('aria-pressed', +b.getAttribute('data-i') === SEL ? 'true' : 'false'); });
    if(!gp) return; var d = SEL < 0 ? null : (D.d || [])[SEL]; if(!d){ gp.hidden = true; gp.innerHTML = ''; return; }
    var e = function(x){ return String(x).replace(/[&<>"]/g, ''); };
    gp.innerHTML = '<p><b>Week ' + D.w[SEL] + '</b> vs <a href="/teams/' + e(D.o[SEL]).toLowerCase() + '/">' + e(D.o[SEL]) + '</a><button type="button" class="ugx" aria-label="Close">\u00d7</button></p><dl>' +
      d.map(function(r){ return '<div><dt>' + e(r[0]) + '</dt><dd>' + e(r[1]) + '</dd></div>'; }).join('') + '</dl>';
    gp.hidden = false; }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('.use button.ucell'); if(b){ draw(b.getAttribute('data-s')); return; }
    var u = e.target.closest && e.target.closest('#ubars .ubar'); if(u){ game(+u.getAttribute('data-i')); return; }
    if(e.target.closest && e.target.closest('#ugame .ugx')) game(SEL); });
  if(D.s.snap) draw('snap');
})();
(function(){
  var wk = document.querySelector('[data-week]'), W = wk ? +wk.getAttribute('data-week') : 0; if(!W) return;
  var KEY = 'bs_slipk_w' + W;
  function get(){ try{ var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; }catch(e){ return []; } }
  function put(a){ try{ localStorage.setItem(KEY, JSON.stringify(a)); }catch(e){} }
  var bar = document.getElementById('ppbar');
  function paint(){ var a = get(), m = {}; a.forEach(function(k){ m[k] = 1; });
    document.querySelectorAll('.pp .add[data-k]').forEach(function(b){ var on = !!m[b.getAttribute('data-k')]; b.classList.toggle('in', on); b.textContent = on ? '✓' : '+'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    if(bar){ bar.classList.toggle('on', a.length > 0); var n = bar.querySelector('b'); if(n) n.textContent = a.length + (a.length === 1 ? ' leg' : ' legs') + ' in your slip'; } }
  document.querySelectorAll('.pp .add[data-k]').forEach(function(b){
    var ko = +b.getAttribute('data-ko') || 0; if(ko && Date.now() >= ko){ b.disabled = true; b.title = 'This game has kicked off'; return; }
    b.addEventListener('click', function(){ var k = b.getAttribute('data-k'), a = get(), i = a.indexOf(k); if(i >= 0) a.splice(i, 1); else a.push(k); put(a); paint(); }); });
  window.addEventListener('storage', paint); paint();
  // directory filter
  var q = document.getElementById('pdq'); if(!q) return;
  var items = [].slice.call(document.querySelectorAll('.pd li')), pos = 'ALL', cnt = document.getElementById('pdcnt');
  // 11/17 (page pass): the list opened with every player on it (34 phone screens). It opens on the first 30 - the players with props this
  // week, biggest roles first - and a search or a position starts short again; one button shows the rest.
  var CAP = 30, all = false, more = document.getElementById('pdmore'), mb = document.getElementById('pdmoreb'), ul = document.querySelector('.pd ul'); if(ul) ul.classList.add('js');
  function f(){ var s = q.value.trim().toLowerCase(), n = 0; items.forEach(function(li){ var ok = (pos === 'ALL' || li.getAttribute('data-pos') === pos) && (!s || li.getAttribute('data-s').indexOf(s) >= 0); if(ok) n++; li.hidden = !ok || (!all && n > CAP); });
    if(more){ more.hidden = all || n <= CAP; mb.textContent = 'Show all ' + n; }
    if(cnt) cnt.textContent = n ? (n > CAP && !all ? 'First ' + CAP + ' of ' + n + ' players' : n + ' player' + (n === 1 ? '' : 's')) : 'Nobody matches that. Try a last name or a team.'; }
  q.addEventListener('input', function(){ all = false; f(); });
  if(mb) mb.addEventListener('click', function(){ all = true; f(); });
  document.querySelectorAll('.pd .pos button').forEach(function(b){ b.addEventListener('click', function(){ pos = b.getAttribute('data-p'); all = false; document.querySelectorAll('.pd .pos button').forEach(function(x){ x.classList.toggle('on', x === b); }); f(); }); });
  try{ var h = new URLSearchParams(location.search).get('q'); if(h){ q.value = h; } }catch(e){}
  f();
})();
