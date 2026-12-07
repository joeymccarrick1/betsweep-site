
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
    var img = document.createElement('img'); img.className='shot'; img.alt='Board image'; img.src = src; img.style.maxWidth = '320px';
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
  function renderStory(btn){
    var card = document.getElementById(btn.dataset.target);
    if(!card || typeof html2canvas!=='function'){ btn.textContent='Image tool did not load'; return; }
    btn.disabled = true; btn.textContent = 'Rendering…';
    var old = card.querySelector('.shotwrap'); if(old) old.remove();
    var frame = document.createElement('div'); frame.className='storyframe';
    var head = document.createElement('div'); head.className='shead';
    var logo = document.querySelector('.mast .roundel img, .mast img'); if(logo){ var im=document.createElement('img'); im.src=logo.src; head.appendChild(im); }
    var bb=document.createElement('b'); bb.textContent='BetSweep'; head.appendChild(bb);
    var wk=document.createElement('span'), mh=document.querySelector('.mast h1'); wk.textContent=mh?Array.prototype.map.call(mh.childNodes,function(n){ return (n.textContent||'').trim(); }).filter(Boolean).join(' '):''; head.appendChild(wk);   // 12/3: "Week 12 Receipt", not "Week 12Receipt" (the title is a <small> and a <b>)
    var clone = card.cloneNode(true); clone.removeAttribute('id'); clone.classList.add('open'); var sw=clone.querySelector('.shotwrap'); if(sw) sw.remove();
    clone.querySelectorAll('.snap').forEach(function(b){ b.remove(); });
    var foot=document.createElement('p'); foot.className='sfoot'; foot.textContent='Picks. Data. Edge. Sweep.';
    frame.appendChild(head); frame.appendChild(clone); frame.appendChild(foot); document.body.appendChild(frame);
    var h = Math.max(frame.scrollHeight, 960);
    shoot(frame, {width: 540, height: h, windowWidth: 540, scrollX: 0, scrollY: 0}).then(function(canvas){
      frame.remove(); deliver(card, canvas, 'Story image', function(){ btn.disabled=false; btn.textContent='Story 9:16'; });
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
  // Player rows: tap the name line to open his stats, flags and best leg.
  document.querySelectorAll('.pl .prow').forEach(function(b){
    b.addEventListener('click', function(ev){ ev.stopPropagation(); var d = b.parentNode.querySelector('.pdetail'); if(!d) return; d.hidden = !d.hidden; b.setAttribute('aria-expanded', String(!d.hidden)); });
  });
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
        if(!wasOpen) card.classList.remove('open');
        deliver(card, canvas, 'Card image', function(){ btn.disabled=false; btn.textContent='Copy card as image'; });
      }).catch(function(e){ if(!wasOpen) card.classList.remove('open'); fail(btn, 'Copy card as image', e); });
    });
  });
})();
