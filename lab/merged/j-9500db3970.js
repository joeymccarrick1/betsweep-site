
(function(){
  /* the Game Desk (desk.py). The board card's own handlers (the script bar, a player's row) are the template's; the lines and the legs
     are the Parlay Builder's script, untouched. This only joins them: the four views, the board's Add buttons, and the news of a
     changed slip for the betslip that opens anywhere. */
  var card = document.querySelector('section.card.gdsk'); if(!card) return;
  var GID = card.id, W = +(window.__BSW || (window.__BS || {}).week || 0), KEY = 'bs_slipk_w' + W, ko = +card.getAttribute('data-ko') || 0;
  function $(q, r){ return (r || document).querySelector(q); }
  function keys(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a.filter(function(k){ return typeof k === 'string'; }) : []; } catch(e){ return []; } }
  function started(){ return !!(ko && Date.now() >= ko); }
  /* ---- the views ---- */
  var VIEWS = ['script', 'proj', 'lines', 'legs'], drawn = false;
  /* the builder's two openers for this game are pressed once, while its half is still out of sight (pressed in sight, its script
     scrolls the page to its own card); after that a view only shows or hides what is already drawn */
  function engine(){ if(drawn) return; drawn = true;
    try { var b = $('#g-' + GID + ' .gswb[data-gl]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click();
      b = $('#g-' + GID + ' .gswb[data-gp]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click(); } catch(e){} }
  function show(v){ if(VIEWS.indexOf(v) < 0) v = '';
    if(v === 'lines' || v === 'legs') engine();
    if(v) card.setAttribute('data-dv', v); else card.removeAttribute('data-dv');
    card.querySelectorAll('.vbtn[data-dv]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-dv') === v ? 'true' : 'false'); });
    try { history.replaceState(history.state, '', location.pathname + location.search + (v ? '#v=' + v : '')); } catch(e){}
    /* the chips to the other games open them on the same view */
    document.querySelectorAll('nav.nav a[data-dg]').forEach(function(a){ a.setAttribute('href', a.getAttribute('data-dg') + (v ? '#v=' + v : '')); });
    off(); float(); }
  function cur(){ return card.getAttribute('data-dv') || ''; }
  /* a game that has kicked off: the builder locks its legs and takes its prices down, so the two bet views say so. On the boards the
     card then wears a Live / Final pill and a score strip under its header (the template's applyLive); that script is not at work on
     this page (the builder's is, and the live feed answers to one page script at a time), so the pill is set here and the strip is
     the builder's own strip for this game, copied each time the builder re-draws it. */
  function off(){ var n = document.getElementById('gdskoff'), on = started(); if(n) n.hidden = !on; if(on) live(); }
  function live(){ var hd = card.querySelector('.hd'); if(!hd || !started()) return;
    var gc = document.getElementById('g-' + GID), tk = document.getElementById('tk-' + GID), fin = !!(gc && gc.classList.contains('done'));
    card.classList.add('started'); card.classList.toggle('done', fin); card.classList.toggle('live', !fin);
    var b = hd.querySelector('.gstat'); if(!b){ b = document.createElement('span'); b.className = 'gstat'; hd.appendChild(b); }
    var txt = fin ? 'Final' : 'Live'; if(b.textContent !== txt) b.textContent = txt; b.classList.toggle('live', !fin);
    var mine = card.querySelector(':scope > .tick'), h = tk && !tk.hidden ? tk.innerHTML : '';
    if(h && !mine){ mine = document.createElement('div'); mine.className = 'tick'; mine.setAttribute('aria-live', 'polite'); hd.insertAdjacentElement('afterend', mine); }
    if(mine){ if(mine.innerHTML !== h) mine.innerHTML = h; mine.hidden = !h; mine.classList.toggle('final', !!(tk && tk.classList.contains('final'))); } }
  var gm = document.getElementById('games'), lq = false;
  if(gm && window.MutationObserver) new MutationObserver(function(){ if(lq || !started()) return; lq = true; setTimeout(function(){ lq = false; live(); }, 60); }).observe(gm, {childList: true, subtree: true});
  /* under the site bar and the row of games, which both stay put at the top of a phone */
  function under(){ var n = document.querySelector('nav.nav'), s = document.getElementById('sitenav'), b = 0;
    [n, s].forEach(function(e){ if(!e) return; var r = e.getBoundingClientRect(), p = getComputedStyle(e).position; if((p === 'sticky' || p === 'fixed') && r.bottom > b && r.top < 200) b = r.bottom; }); return b; }
  var calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e){}
  function go(el){ if(!el) return; var y = el.getBoundingClientRect().top + window.pageYOffset - under() - 8; window.scrollTo({top: Math.max(0, y), behavior: calm ? 'auto' : 'smooth'}); }
  /* the row of games: a game that has kicked off since the page was built is dimmed, as on the builder (the build can only dim what had kicked off by then) */
  function dim(){ var now = Date.now(); document.querySelectorAll('nav.nav a[data-dg][data-ko]').forEach(function(a){ var k = +a.getAttribute('data-ko'); if(k && now >= k) a.classList.add('played'); }); }
  dim(); setInterval(dim, 60000);
  /* this game's own chip in the row of games: back to the top of its card, where the views are */
  document.addEventListener('click', function(ev){ var a = ev.target.closest && ev.target.closest('nav.nav a.on[data-dg]'); if(!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return; ev.preventDefault(); go(card); });
  card.addEventListener('click', function(ev){ var t = ev.target;
    var vb = t.closest('.vbtn[data-dv]'); if(vb){ var v = vb.getAttribute('data-dv'); show(cur() === v ? '' : v); return; }
    /* the board's Add buttons: the same shared slip, through the builder's own way in */
    var ab = t.closest('.addbs'); if(ab){ ev.preventDefault(); ev.stopPropagation(); if(ab.disabled) return;
      var ks = (ab.getAttribute('data-k') || '').split('||').filter(Boolean), have = keys(), all = ks.every(function(k){ return have.indexOf(k) >= 0; });
      ks.forEach(function(k){ var has = have.indexOf(k) >= 0; if(all ? has : !has) toggle(k); }); sync(true); return; }
    /* "All his legs" under a player's projection: his card in the Player legs view, not a trip to the builder */
    var al = t.closest('a.pall'); if(al){ var m = /[?&]p=([^&#]+)/.exec(al.getAttribute('href') || ''), nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : '';
      if(nm && !started() && ((window.__BS || {}).legs || []).some(function(l){ return l.pl === nm && !l.gl; })){ ev.preventDefault(); show('legs'); player(nm); } return; }
    var pm = t.closest('.bestslip > .bpmore'); if(pm){ var bs = pm.parentNode, o = !bs.classList.contains('bsopen'); bs.classList.toggle('bsopen', o); pm.setAttribute('aria-expanded', o ? 'true' : 'false'); pm.firstChild.textContent = o ? 'Hide the work ' : 'Show the work '; return; }
    var pf = t.closest('.bestslip .wf'); if(pf){ ev.preventDefault(); var box = pf.closest('.bestslip'), ex = box.querySelector('.wfnote'), same = ex && ex.getAttribute('data-for') === (pf.getAttribute('data-p') || '');
      if(ex) ex.remove(); if(same) return; var nd = document.createElement('div'); nd.className = 'wfnote'; nd.setAttribute('data-for', pf.getAttribute('data-p') || '');
      var b = document.createElement('b'); b.textContent = (pf.getAttribute('data-p') || 'Flag') + ': '; nd.appendChild(b); nd.appendChild(document.createTextNode(pf.getAttribute('data-f') || pf.title || '')); box.appendChild(nd); return; }
  });
  /* 12/5 (known problem since 12/2: "the Game Desk's four view buttons scroll away on a long list of legs"): the views live in the card
     and the legs run on below it, so a long list left the buttons a long scroll up. Once the card's row of views has scrolled under the
     top bars while the legs or lines are open, a copy of the row rides at the top; a tap there switches the view and brings the card back. */
  var fl = null, flq = false;
  function float(){ flq = false; var row = card.querySelector(':scope > .vbtns.gdskv'), body = card.nextElementSibling; if(!row) return;
    var top = under(), on = (cur() === 'legs' || cur() === 'lines') && row.getBoundingClientRect().bottom < top && body && body.getBoundingClientRect().bottom > top + 80;
    if(on && !fl){ fl = document.createElement('div'); fl.id = 'gdskfloat'; fl.className = 'vbtns gdskv'; fl.setAttribute('role', 'group'); fl.setAttribute('aria-label', 'What to show');
      fl.innerHTML = row.innerHTML; document.body.appendChild(fl);
      fl.addEventListener('click', function(ev){ var b = ev.target.closest('.vbtn[data-dv]'); if(!b) return; var v = b.getAttribute('data-dv'); show(cur() === v ? '' : v); go(card); }); }
    if(fl){ fl.hidden = !on; if(on){ fl.style.top = top + 'px'; fl.querySelectorAll('.vbtn[data-dv]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-dv') === cur() ? 'true' : 'false'); }); } } }
  window.addEventListener('scroll', function(){ if(!flq){ flq = true; requestAnimationFrame(float); } }, {passive: true});
  window.addEventListener('resize', function(){ if(!flq){ flq = true; requestAnimationFrame(float); } });
  function player(nm){ function find(){ var hit = null; document.querySelectorAll('#g-' + GID + ' li.pc').forEach(function(li){ if(!hit && String(li.getAttribute('data-pk') || '').split('|')[0] === nm) hit = li; }); return hit; }
    var li = find(); if(!li) return; if(!li.classList.contains('open')){ var b = li.querySelector('.pcall'); if(b) b.click(); }
    setTimeout(function(){ go(find()); }, 80); }
  /* "What the numbers mean": the builder's own panel and its own switch. The panel is moved under this button (it sat at the top of the
     builder's block, a long scroll from a button at the foot of the legs), so it opens where it was asked for. */
  var hb = document.getElementById('gdskhelp'), hp = document.getElementById('help');
  if(hb && hp){ try { hb.parentNode.insertAdjacentElement('afterend', hp); } catch(e){}
    hb.setAttribute('aria-expanded', 'false'); hb.setAttribute('aria-controls', 'help');
    hb.addEventListener('click', function(){ var b = document.getElementById('helpbtn'); if(b) b.click(); var open = !hp.hidden; hb.setAttribute('aria-expanded', open ? 'true' : 'false'); if(open) setTimeout(function(){ go(hb.parentNode); }, 30); }); }
  /* ---- the slip ---- */
  function toggle(k){ var r = null; try { r = window.bsSlipToggle ? window.bsSlipToggle(k) : null; } catch(e){ r = null; }
    if(r !== null) return;   /* the builder took it. Else (a key this page's slice does not carry): the shared slip itself */
    var a = keys(), i = a.indexOf(k); if(i >= 0) a.splice(i, 1); else if(!started()) a.push(k); else return;
    try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(e){} }
  function mark(){ var have = keys(), lock = started(); card.classList.toggle('started', lock);
    card.querySelectorAll('.addbs').forEach(function(b){ var ks = (b.getAttribute('data-k') || '').split('||').filter(Boolean), all = !!ks.length && ks.every(function(k){ return have.indexOf(k) >= 0; });
      b.classList.toggle('in', all);
      if(lock && !all){ b.disabled = true; b.title = 'This game has kicked off'; if(b.classList.contains('addmini')) b.style.display = 'none'; else b.textContent = 'Kicked off'; return; }
      if(b.classList.contains('addmini')) b.textContent = all ? '✓' : '+';
      else { var n = +(b.getAttribute('data-n') || 1); b.textContent = all ? 'In slip' : '+ Add'; if(n > 1){ var s = document.createElement('small'); s.textContent = ' ' + n + ' legs'; b.appendChild(s); } } }); }
  /* The builder saves the slip without telling anyone (on its own page nobody else is listening). Here the site's bar is: after any
     tap or slide, if the stored slip changed, say so the way another tab would. The builder hears it too and finds nothing new. */
  var last = null; try { last = localStorage.getItem(KEY); } catch(e){}
  function sync(force){ var v = null; try { v = localStorage.getItem(KEY); } catch(e){}
    if(v === last && !force) return; var ch = v !== last; last = v;
    if(ch) try { window.dispatchEvent(new StorageEvent('storage', {key: KEY, newValue: v})); } catch(e){}
    mark(); }
  ['click', 'change', 'input', 'keyup'].forEach(function(t){ document.addEventListener(t, function(){ setTimeout(sync, 0); setTimeout(sync, 300); }, true); });
  window.addEventListener('storage', function(e){ if(!e.key || e.key === KEY){ try { last = localStorage.getItem(KEY); } catch(x){} mark(); } });
  window.addEventListener('pageshow', function(){ sync(true); off(); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible'){ sync(true); off(); } });
  if(ko && !started()){ var wait = ko - Date.now(); if(wait < 2147000000) setTimeout(function(){ mark(); off(); }, wait + 500); }
  /* ---- start: the view the address names (a chip from another game's desk carries it), else the read ---- */
  var m = /^#v=([a-z]+)$/.exec(location.hash || ''); show(m ? m[1] : ''); mark();
  window.addEventListener('hashchange', function(){ var h = /^#v=([a-z]+)$/.exec(location.hash || ''); if(h && h[1] !== cur()) show(h[1]); });
})();
