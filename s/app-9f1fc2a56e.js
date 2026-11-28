if(!window.bsTabs){
(function(){
  function $(s, r){ return (r || document).querySelector(s); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function ord(n){ var s = ['th','st','nd','rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }

  // ---------- section tabs ----------
  // mount(host, [{id, label}], {root, key, start, onShow}) -> {show(id, quiet), cur(), count(id, n)}
  function tabsMount(host, tabs, opt){ opt = opt || {}; var root = opt.root || document, cur = null;
    host.classList.add('tabs'); host.classList.add('fxtabs'); host.setAttribute('role', 'tablist');
    var anchor = document.createElement('div'); anchor.className = 'fxanchor'; host.parentNode.insertBefore(anchor, host);   // where the row sits when it is not pinned
    host.innerHTML = tabs.map(function(t){ return '<button type="button" class="tab" role="tab" data-t="' + esc(t.id) + '">' + esc(t.label) + '<small></small></button>'; }).join('');
    // a row too wide for the screen keeps the chosen tab in view (again after a count changes a tab's width)
    function keep(){ var b = host.querySelector('.tab.on'); if(b && host.scrollWidth > host.clientWidth + 2) host.scrollLeft = Math.max(0, b.offsetLeft - (host.clientWidth - b.offsetWidth) / 2); }
    function show(id, quiet){ if(!tabs.some(function(t){ return t.id === id; })) id = tabs[0].id; cur = id;
      Array.prototype.forEach.call(host.children, function(b){ var on = b.dataset.t === id; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
      keep();
      Array.prototype.forEach.call(root.querySelectorAll('[data-tab]'), function(el){ el.classList.toggle('fxoff', el.dataset.tab !== id); });
      if(opt.key){ try{ sessionStorage.setItem(opt.key, id); }catch(e){} }
      // a tap while the row is pinned: bring the new section's start up under it instead of leaving the reader mid-way down
      if(!quiet){ var off = parseFloat(getComputedStyle(host).top) || 0, y = anchor.getBoundingClientRect().top + window.scrollY - off; if(window.scrollY > y) window.scrollTo(0, Math.max(0, y)); }
      if(opt.onShow) opt.onShow(id); }
    host.addEventListener('click', function(e){ var b = e.target.closest('.tab'); if(b) show(b.dataset.t); });
    var first = opt.start; if(!first && opt.key){ try{ first = sessionStorage.getItem(opt.key); }catch(e){} }
    show(first || tabs[0].id, true);
    return { show: show, cur: function(){ return cur; }, count: function(id, n){ var b = host.querySelector('[data-t="' + id + '"] small'); if(b){ var x = n ? ' ' + n : ''; if(b.textContent !== x){ b.textContent = x; keep(); } } } }; }
  window.bsTabs = { mount: tabsMount };

})();
}

(function(){
  // ---- 11/4 UX audit: three site-wide behaviours ----
  // 1. game deep links: the home page and Today link to /boards/#g-BAL-JAX, the boards card is id="BAL-JAX", the builder's is "g-BAL-JAX" and
  //    the Live page's is "lv-BAL-JAX" - land on the game whichever form the link used
  function landOnHash(){ var h = (location.hash || '').slice(1); if(!h) return; var el = document.getElementById(h);
    if(!el){ var m = h.match(/^(?:g-|lv-|box-|td-)?([A-Z]{2,3}-[A-Z]{2,3})$/); if(!m) return;
      el = ['g-' + m[1], 'lv-' + m[1], 'td-' + m[1], m[1]].map(function(id){ return document.getElementById(id); }).filter(Boolean)[0]; if(!el) return; }
    if(el.classList.contains('gcard') || el.classList.contains('lg2') || el.classList.contains('tdgame')) el.classList.add('open');
    if(el.classList.contains('card')) el.classList.add('expanded');   // boards card (template.html folds .card:not(.expanded) on phones)
    var det = el.querySelector('details'); if(det && el.tagName !== 'DETAILS') det.open = true;
    setTimeout(function(){
      // land just below the sticky chrome as it will look once scrolled (the header compacts on scroll), whatever the page's own margins
      document.body.classList.add('bs-scrolled');
      var nav = document.querySelector('.sitenav'), top = document.querySelector('.top');
      var chips = document.querySelector('.top .nav');   // phones: the chip row sticks on its own (the title scrolls away)
      var chrome = (nav ? nav.getBoundingClientRect().height : 0) + (top && getComputedStyle(top).position === 'sticky' ? top.getBoundingClientRect().height : 0)
                 + (chips && getComputedStyle(chips).position === 'sticky' && !(top && top.getBoundingClientRect().height) ? chips.getBoundingClientRect().height : 0) + 8;
      var y = el.getBoundingClientRect().top + (window.scrollY || 0) - chrome; window.scrollTo(0, Math.max(0, y)); lastY = y; }, 60); }
  window.addEventListener('load', landOnHash); window.addEventListener('hashchange', landOnHash);
  // 1b. 11/10 evening: on a phone the first screen of many pages was the title and eight lines of explanation. An introduction longer
  //     than about three lines folds to three with a "More" button; nothing is removed, and wide screens are untouched.
  function foldIntro(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    [].slice.call(document.querySelectorAll('h1 + p, h1 + .sub, h1 + .lead, h1 + .lede')).forEach(function(p){
      if(p.closest('.sitenav, .top, article, .tdhead, .bssrch, dialog') || p.dataset.fold) return; p.dataset.fold = '1';
      if((p.textContent || '').trim().length < 190) return;
      p.classList.add('bsclamp'); var b = document.createElement('button'); b.type = 'button'; b.className = 'bsmore'; b.textContent = 'More'; b.setAttribute('aria-expanded', 'false');
      b.addEventListener('click', function(){ var open = p.classList.toggle('bsclamp') === false; b.textContent = open ? 'Less' : 'More'; b.setAttribute('aria-expanded', open); });
      p.parentNode.insertBefore(b, p.nextSibling); });
    // 11/17 (page pass, Model's Best): the rule line above a list of picks ran five lines of small print before the first card. One
    // that long folds to two lines, same More button.
    [].slice.call(document.querySelectorAll('main.wk .subt')).forEach(function(p){ if(p.dataset.fold) return; p.dataset.fold = '1';
      if((p.textContent || '').trim().length < 110) return;
      p.classList.add('bsclamp', 'two'); var b = document.createElement('button'); b.type = 'button'; b.className = 'bsmore'; b.textContent = 'More'; b.setAttribute('aria-expanded', 'false');
      b.addEventListener('click', function(){ var open = p.classList.toggle('bsclamp') === false; b.textContent = open ? 'Less' : 'More'; b.setAttribute('aria-expanded', open); });
      p.parentNode.insertBefore(b, p.nextSibling); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldIntro); else foldIntro();
  // 1b. 11/17 (page pass): the Season page is one summary card and seven long report cards - ten phone screens. On a phone each report
  //     card opens on its title and a tap opens it; a link straight to one (#id) arrives with it open. Nothing is removed.
  function foldCards(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    [].slice.call(document.querySelectorAll('section.card.calib')).forEach(function(c){ var h = c.querySelector('h2'); if(!h || h.parentNode !== c || c.dataset.fold) return; c.dataset.fold = '1';
      var open = !!(c.id && location.hash === '#' + c.id); if(!open) c.classList.add('bsfold');
      h.classList.add('bsfh'); h.setAttribute('role', 'button'); h.setAttribute('tabindex', '0'); h.setAttribute('aria-expanded', open ? 'true' : 'false');
      function tog(){ var o = !c.classList.toggle('bsfold'); h.setAttribute('aria-expanded', o ? 'true' : 'false'); }
      h.addEventListener('click', function(e){ if(e.target.closest('a')) return; tog(); });
      h.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); tog(); } }); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldCards); else foldCards();
  // 1c. 11/17 (page pass): a weekly receipt's scorecard is five groups of tiles and tables - six phone screens before the first game.
  //     On a phone it shows one group at a time under a row of tabs (Lines / Posted / Calls / Projections / Games, from the groups the
  //     page has). "Copy card as image" and "Story" still draw the whole card: every group is laid out while the picture is taken.
  function foldScore(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches || !window.bsTabs) return;
    var card = document.querySelector('section.card.scorecard'), sb = card && card.querySelector('.scbody'); if(!sb || sb.dataset.fold) return;
    var kids = [].slice.call(sb.children); if(kids.filter(function(e){ return e.tagName === 'H3'; }).length < 3) return; sb.dataset.fold = '1';
    var NAME = [[/fanduel/i, 'Lines'], [/posted/i, 'Posted'], [/calls/i, 'Calls'], [/projection/i, 'Projections'], [/game by game/i, 'Games']], tabs = [], cur = null;
    kids.forEach(function(el){
      if(el.tagName === 'H3'){ var txt = el.textContent.trim(), lab = txt.split(' ')[0]; NAME.some(function(n){ if(n[0].test(txt)){ lab = n[1]; return true; } return false; });
        cur = document.createElement('div'); cur.setAttribute('data-tab', 'sc' + tabs.length); sb.insertBefore(cur, el); tabs.push({ id: 'sc' + tabs.length, label: lab }); }
      if(cur) cur.appendChild(el); });
    var host = document.createElement('div'); sb.insertBefore(host, sb.firstChild); bsTabs.mount(host, tabs, { root: sb }); }
  // 1d. 11/17: the picture buttons on a card ("Copy card as image", "Story 9:16"). While the page's own handler draws, the card carries
  //     .bsshoot (styles in the shared sheet). Found while testing the scorecard tabs, on the published pages as they were:
  //       - the receipt scorecard's picture failed with "Could not render": the image tool (html2canvas 1.4.1) cannot read the color()
  //         value a browser reports for color-mix(), and the scorecard's tables had one as their background;
  //       - every other card's picture (Season, a receipt's Calls) stopped at 992px: the tool draws an off-screen copy of the page,
  //         where a lazy card is never "on screen" and keeps its 900px placeholder height.
  //     With .bsshoot the card is laid out in full, a folded scorecard shows every group, and its tables take a plain background.
  //     The class comes off when the picture lands, or after 12 seconds.
  document.addEventListener('click', function(e){ var bt = e.target.closest && e.target.closest('button.snap:not(.more)'); if(!bt) return;
    var card = document.getElementById(bt.getAttribute('data-target') || ''); if(!card) return; card.classList.add('bsshoot');
    var mo = null, t = setTimeout(done, 12000); function done(){ card.classList.remove('bsshoot'); if(mo) mo.disconnect(); clearTimeout(t); }
    if(window.MutationObserver){ mo = new MutationObserver(function(ms){ if(ms.some(function(m){ return [].some.call(m.addedNodes, function(n){ return n.classList && n.classList.contains('shotwrap'); }); })) done(); }); mo.observe(card, { childList: true }); } }, true);
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldScore); else foldScore();
  // 1d. 11/18 (owner: "Tighten all of those you listed" - Guide, How, the legal pages, Boards, Home). All on a phone only, nothing removed.
  //   foldDoc: a long reading page opens on its section titles. Each h2 and what follows it (to the next h2) folds under the title; the
  //     first section, and one a link points at (#id), start open; "Open all" undoes it.
  function foldDoc(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    var hs = [].slice.call(document.querySelectorAll('.how > h2, article.legal > h2, .gd > section[id] > h2:first-child')).filter(function(h){ return !h.closest('.card, .fxtabs, .allg') && !h.dataset.fold; });
    if(!/^\/(guide|how|privacy|terms|responsible-gambling)\//.test(location.pathname) || hs.length < 4) return;
    var all = [];
    hs.forEach(function(h, i){ h.dataset.fold = '1'; var body = document.createElement('div'); body.className = 'bsdfb'; var n = h.nextSibling, kids = [];
      while(n && !(n.nodeType === 1 && n.tagName === 'H2')){ kids.push(n); n = n.nextSibling; }
      if(!kids.length) return; h.parentNode.insertBefore(body, kids[0]); kids.forEach(function(k){ body.appendChild(k); });
      var sec = h.parentNode.tagName === 'SECTION' ? h.parentNode : null, id = h.id || (sec && sec.id) || '';
      function set(o){ body.hidden = !o; h.setAttribute('aria-expanded', o ? 'true' : 'false'); h.classList.toggle('open', !!o); }
      h.classList.add('bsdfh'); h.setAttribute('role', 'button'); h.setAttribute('tabindex', '0'); set((i === 0 && !h.closest('article.legal')) || (id && location.hash === '#' + id));   // a legal page keeps its opening summary above the titles
      h.addEventListener('click', function(e){ if(e.target.closest('a')) return; set(body.hidden); });
      h.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); set(body.hidden); } });
      all.push({h: h, body: body, set: set, id: id}); });
    if(!all.length) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'bsdfall'; b.textContent = 'Open all sections';
    b.addEventListener('click', function(){ var shut = all.some(function(x){ return x.body.hidden; }); all.forEach(function(x){ x.set(shut); }); b.textContent = shut ? 'Close all sections' : 'Open all sections'; });
    all[0].h.parentNode.insertBefore(b, all[0].h);
    function toHash(){ var id = (location.hash || '').slice(1); if(!id) return; var el = document.getElementById(id); if(!el) return;
      all.forEach(function(x){ if(x.id === id || x.body.contains(el) || x.h === el){ x.set(true); setTimeout(function(){ el.scrollIntoView({block: 'start'}); }, 30); } }); }
    window.addEventListener('hashchange', toHash); toHash(); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldDoc); else foldDoc();
  //   tidyBoards (11/18, 4:45 PM; owner 3:52 PM: "I don't really like how you have packaged and condensed the parlay builder and the
  //     matchup boards. I think we can make it make a little more sense"). The first pass (foldBoards, 3:08 PM) cut every game card to
  //     its header and one row, "Show the game" - which hid the kickoff, the best parlay and the card's own two buttons behind a third
  //     button. That row is gone. A card is the scorecard it always was: teams and projected score, the kickoff line, Game Script /
  //     Projections, the confidence line, the best parlay with its legs. What folds on a phone is fine print: the stadium, the detail of
  //     calm weather and a spread / total that only repeats the header leave the kickoff line (they are back when the board is opened);
  //     the best parlay's "+ Add" button sits beside its price instead of on a row of its own; the leg-by-leg reasoning opens under
  //     "Show the work", which was a bold label on text that was always showing. Thirteen cards: 11.3 phone screens before, 8 now.
  function tidyBoards(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    // board cards only (they carry a best parlay). The first pass matched any card with a kickoff line, so it had also cut the weekly
    // Receipts' game cards down to "Show the game" - nobody asked for that; they are as they were again.
    var cards = [].slice.call(document.querySelectorAll('section.card[id]')).filter(function(c){ return c.querySelector(':scope > .bestslip') && !c.dataset.fold; });
    if(cards.length < 4) return;
    cards.forEach(function(c){ c.dataset.fold = '1'; c.classList.add('bstidy');
      var gi = c.querySelector(':scope > .ginfo');
      if(gi){ var kids = [].slice.call(gi.children).filter(function(el){ return !el.classList.contains('bsfavt'); }),   /* the "Your team" tag (template.html) is not one of the line's pieces: it is never folded and takes no dot */
            shown = function(el){ return el.tagName === 'SPAN' && !el.classList.contains('bsx'); };
        kids.forEach(function(el){ if(el.tagName === 'SPAN' && ((!el.classList.contains('gk') && !el.classList.contains('wx') && !el.classList.contains('mkt')) || (el.classList.contains('mkt') && el.classList.contains('agree')))) el.classList.add('bsx'); });
        // a dot stays only between two pieces that are still showing
        kids.forEach(function(el, i){ if(el.tagName !== 'I') return; var before = false, after = false, k;
          for(k = i - 1; k >= 0; k--){ if(kids[k].tagName === 'I' && !kids[k].classList.contains('bsx')) break; if(shown(kids[k])){ before = true; break; } }
          for(k = i + 1; k < kids.length; k++){ if(shown(kids[k])){ after = true; break; } }
          if(!before || !after) el.classList.add('bsx'); }); }
      var bs = c.querySelector(':scope > .bestslip'), wk = bs && bs.querySelector(':scope > .bpwork');
      if(wk){ var b = document.createElement('button'); b.type = 'button'; b.className = 'bpmore'; b.setAttribute('aria-expanded', 'false'); b.innerHTML = 'Show the work <i aria-hidden="true">▾</i>';
        bs.insertBefore(b, wk); bs.classList.add('bswk');
        b.addEventListener('click', function(ev){ ev.stopPropagation(); var o = !bs.classList.contains('bsopen'); bs.classList.toggle('bsopen', o); b.setAttribute('aria-expanded', o ? 'true' : 'false'); b.firstChild.textContent = o ? 'Hide the work ' : 'Show the work '; }); } }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tidyBoards); else tidyBoards();
  //   homeTabs: under today's game the home page stacked Model's Best, the best parlay, the news desk and the track record - two
  //     screens. One row of tabs shows one at a time (the choice is kept for the visit; a link to one opens it).
  function homeTabs(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches || !window.bsTabs) return;
    if(location.pathname !== '/' && location.pathname !== '/today/') return;
    var want = [['bestt', "Model's Best"], ['parlay', 'Best parlay'], ['tdnewsS', 'News'], ['record', 'Record']], secs = [];
    want.forEach(function(w){ var e = document.getElementById(w[0]); if(e && !e.hidden && e.getClientRects().length) secs.push([e, w]); });
    if(secs.length < 3 || document.getElementById('hometabs')) return;
    var first = secs[0][0], wrap = document.createElement('div'); wrap.id = 'hometabs'; wrap.className = 'hometabs'; first.parentNode.insertBefore(wrap, first);
    var host = document.createElement('div'); wrap.appendChild(host);
    secs.forEach(function(x){ x[0].setAttribute('data-tab', x[1][0]); wrap.appendChild(x[0]); });
    var h = (location.hash || '').slice(1), start = secs.some(function(x){ return x[1][0] === h; }) ? h : null;
    var T = bsTabs.mount(host, secs.map(function(x){ return { id: x[1][0], label: x[1][1] }; }), { root: wrap, key: start ? null : 'bs_tab_home', start: start || secs[0][1][0] });
    // a section the page hides later (the lead parlay once its game has kicked off) gives up its tab
    function prune(){ secs.forEach(function(x){ var bt = host.querySelector('[data-t="' + x[1][0] + '"]'); if(!bt) return; var gone = x[0].hidden; bt.hidden = gone;
        if(gone && T && T.cur() === x[1][0]){ var nx = secs.filter(function(y){ return !y[0].hidden; })[0]; if(nx) T.show(nx[1][0], true); } }); }
    prune(); setTimeout(prune, 800); setTimeout(prune, 3000);
    window.addEventListener('hashchange', function(){ var k = (location.hash || '').slice(1); if(T && secs.some(function(x){ return x[1][0] === k; })) T.show(k); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', homeTabs); else homeTabs();
  // 2. the page's sticky header collapses while scrolling down (CSS: body.bs-scrolled; phones hide the mast, desktop keeps title + chips)
  //    11/22: on a desktop the header keeps its place at the top and gets shorter when it collapses. The browser answers a change of height above the reader by moving
  //    the scroll position to hold his place (scroll anchoring), and that move is a scroll event in the opposite direction - so the header opened, closed, opened, sixty
  //    times a second, and after a jump made by a script it never stopped (found by the NBA page's test: nothing on the page could be clicked). After the header changes,
  //    the scroll events of the next quarter second only record where the page is; they cannot change it back.
  var lastY = 0, holdTo = 0; window.addEventListener('scroll', function(){ var y = window.scrollY || 0, now = Date.now(), cl = document.body.classList, on = cl.contains('bs-scrolled');
    if(now < holdTo){ lastY = y; return; }
    if(!on && y > 140 && y > lastY + 4){ cl.add('bs-scrolled'); holdTo = now + 250; } else if(on && (y < lastY - 12 || y < 80)){ cl.remove('bs-scrolled'); holdTo = now + 250; }
    lastY = y; }, {passive: true});
  // 3. player search from any page: /b/players.json (name, slug, team, pos, opp, has props) -> player page, builder, boards
  var sb = document.getElementById('bssrchbtn');
  if(sb){ var IDX = null, box = null, list = null, inp = null, sel = 0;
    function build(){ box = document.createElement('div'); box.className = 'bssrch'; box.innerHTML = '<div class="box"><div class="row"><input type="search" placeholder="Player, team or position" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Find a player"><button type="button" class="x" aria-label="Close">×</button></div><ul></ul><div class="hint">Tap a name for his lines and prices this week (his page when he has none). Builder opens his legs in the Parlay Builder; Board opens his game. Type a team code (BUF) or a position (TE).</div></div>'; document.body.appendChild(box); inp = box.querySelector('input'); list = box.querySelector('ul');
      box.addEventListener('click', function(e){ if(e.target === box || e.target.classList.contains('x')){ close(); return; }
        /* 11/28 (owner: "Yes all of them" - the player sheet from search): a player with lines this week opens his sheet over the page
           the reader is on (psheet.SHEET_JS); a modified click, or a player with no lines, goes to his page as before */
        var a = e.target.closest && e.target.closest('a.pl[data-psh]'); if(a && sheet(a) && !(e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) e.preventDefault(); });
      inp.addEventListener('input', function(){ sel = 0; render(); });
      inp.addEventListener('keydown', function(e){ var items = list.querySelectorAll('li'); if(e.key === 'ArrowDown'){ sel = Math.min(sel + 1, items.length - 1); paint(); e.preventDefault(); } else if(e.key === 'ArrowUp'){ sel = Math.max(sel - 1, 0); paint(); e.preventDefault(); } else if(e.key === 'Enter'){ var a = items[sel] && items[sel].querySelector('a.pl'); if(a && a.getAttribute('href') && !sheet(a)) location.href = a.getAttribute('href'); } else if(e.key === 'Escape') close(); }); }
    function sheet(a){ if(!a.hasAttribute('data-psh') || !window.bsPsheet) return false; close(); window.bsPsheet.open(a, a.getAttribute('data-psh'), null, sb); return true; }
    function paint(){ list.querySelectorAll('li').forEach(function(li, i){ li.classList.toggle('on', i === sel); }); }
    function norm(s){ return String(s || '').toLowerCase().replace(/[.'\u2019]/g, ''); }
    function render(){ var q = norm(inp.value).trim(); if(!IDX){ list.innerHTML = '<li><a class="pl">Loading players…</a></li>'; return; }
      var terms = q.split(/\s+/).filter(Boolean); var hits = !terms.length ? [] : IDX.filter(function(p){ var hay = norm(p.n) + ' ' + norm(p.t) + ' ' + norm(p.p) + ' ' + norm(p.o); return terms.every(function(t){ return hay.indexOf(t) >= 0; }); });
      hits.sort(function(a, b){ var an = norm(a.n).indexOf(terms[0]) === 0 ? 0 : 1, bn = norm(b.n).indexOf(terms[0]) === 0 ? 0 : 1; return an - bn || (b.l - a.l) || a.n.localeCompare(b.n); });
      list.innerHTML = hits.slice(0, 12).map(function(p){ var gid = p.t && p.o ? [p.t, p.o].sort().join('-') : ''; return '<li><a class="pl" href="/player/' + p.s + '/"' + (p.l ? ' data-psh="' + esc(p.s) + '" data-n="' + esc(p.n) + '"' : '') + '>' + esc(p.n) + '<small>' + esc(p.p) + ' · ' + esc(p.t) + (p.o ? ' ' + (p.o === 'BYE' ? '· bye' : 'vs ' + esc(p.o)) : '') + (p.l ? ' · props this week' : '') + '</small></a><span class="go">' + (p.l ? '<a href="/build/?p=' + encodeURIComponent(p.n) + '">Builder</a>' : '') + (gid && p.o !== 'BYE' ? '<a href="/boards/#' + gid + '">Board</a>' : '') + '</span></li>'; }).join('') || (terms.length ? '<li><a class="pl">No player, team or position matches "' + esc(inp.value) + '"</a></li>' : ''); paint(); }
    function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
    function open(){ if(!box) build(); box.classList.add('open'); inp.value = ''; list.innerHTML = ''; setTimeout(function(){ inp.focus(); }, 30);
      if(!IDX){ fetch('/b/players.json', {cache: 'force-cache'}).then(function(r){ return r.ok ? r.json() : []; }).then(function(j){ IDX = Array.isArray(j) ? j : []; render(); }).catch(function(){ IDX = []; render(); }); } }
    function close(){ if(box) box.classList.remove('open'); }
    sb.addEventListener('click', open);
    document.addEventListener('keydown', function(e){ if((e.key === '/' || (e.key === 'k' && (e.metaKey || e.ctrlKey))) && !/input|textarea|select/i.test((document.activeElement || {}).tagName || '')){ e.preventDefault(); open(); } }); }
  // full-bleed header: inner pages pad/margin the body, so measure the nav's inset and pull it back to the viewport edge
  function bleed(){ var n = document.getElementById('sitenav'); if(!n) return; var d = document.documentElement.style; d.setProperty('--bs-inset', '0px'); var l = Math.round(n.getBoundingClientRect().left); if(l > 0) d.setProperty('--bs-inset', l + 'px'); }
  window.addEventListener('resize', bleed); window.addEventListener('orientationchange', bleed);
  if('serviceWorker' in navigator){ window.addEventListener('load', function(){ navigator.serviceWorker.register('/sw.js').catch(function(){}); }); }
  // install hint: Chrome/Android fire beforeinstallprompt; iOS gets a one-line how-to. Dismissal is remembered for 30 days.
  var bar = document.getElementById('installbar'); if(!bar) return;
  var dismissed = 0; try { dismissed = +localStorage.getItem('bs_install_dismissed') || 0; } catch(e){}
  var standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  if(standalone || Date.now() - dismissed < 30*864e5) return;
  var deferred = null;
  window.addEventListener('beforeinstallprompt', function(e){ e.preventDefault(); deferred = e; bar.querySelector('.msg').textContent = 'Add BetSweep to your home screen - opens full screen, works like an app.'; bar.querySelector('.go').hidden = false; bar.classList.add('show'); });
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream;
  if(ios){ bar.querySelector('.msg').innerHTML = 'Install BetSweep: tap <b>Share</b> then <b>Add to Home Screen</b>.'; bar.classList.add('show'); }
  bar.querySelector('.go').addEventListener('click', function(){ if(deferred){ deferred.prompt(); deferred = null; } bar.classList.remove('show'); });
  bar.querySelector('.x').addEventListener('click', function(){ bar.classList.remove('show'); try { localStorage.setItem('bs_install_dismissed', String(Date.now())); } catch(e){} });
})();
(function(){
  // 11/4 UX audit: Theme switch (Auto / Dark / Light). Auto follows the phone; the choice is kept in localStorage and applied before
  // paint by the one-line script in <head>. Home stays dark (hero landing); every app page honours data-theme.
  // 11/11 (owner: "put theme in My Betsweep rather than the menu"): the buttons are a card on /me/ (account.me_page); this binds any .thm group.
  var gs = [].slice.call(document.querySelectorAll('.thm')); if(!gs.length) return;
  function cur(){ try { var t = localStorage.getItem('bs_theme'); return (t === 'dark' || t === 'light') ? t : 'auto'; } catch(e){ return 'auto'; } }
  function paint(){ var c = cur(); gs.forEach(function(g){ g.querySelectorAll('button[data-thm]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-thm') === c); b.setAttribute('aria-pressed', b.getAttribute('data-thm') === c ? 'true' : 'false'); }); }); }
  gs.forEach(function(g){ g.addEventListener('click', function(e){
    var b = e.target.closest('button[data-thm]'); if(!b) return;
    var t = b.getAttribute('data-thm');
    try { if(t === 'auto') localStorage.removeItem('bs_theme'); else localStorage.setItem('bs_theme', t); } catch(err){}
    if(t === 'auto') document.documentElement.removeAttribute('data-theme'); else document.documentElement.setAttribute('data-theme', t);
    paint();
  }); });
  window.addEventListener('storage', function(e){ if(e.key === 'bs_theme') paint(); });
  paint();
})();

/* Ask BetSweep in the menu (11/11): see ask.py */
(function(){
  var wrap = document.getElementById('navask'); if(!wrap) return;
  var nav = document.getElementById('sitenav'), form = document.getElementById('navaskf'), inp = document.getElementById('navaskq'), out = document.getElementById('navaskout');
  var D = null, legs = [], BYI = {}, games = {}, PIDX = {}, ready = null, NAMES = null, lastQ = '';
  var wide = window.matchMedia ? window.matchMedia('(min-width:1241px)') : {matches: false};
  function ph(){ inp.placeholder = wide.matches ? 'Ask BetSweep' : 'Any player, stat, line or team'; }
  ph(); if(wide.addEventListener) wide.addEventListener('change', ph);
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  function isTD(l){ return l.m === 'Anytime TD' || l.m === 'First TD' || l.m === '2+ TD' || l.m === '3+ TD'; }
  function isU(l){ return /^Under /.test(l.m); }
  function slug(n){ var p = PIDX[n]; if(p && p.s) return p.s; return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  function norm(s){ return String(s).toLowerCase().replace(/[^a-z0-9.+ ]/g, ' ').replace(/\s+/g, ' ').trim(); }
  function toks(n){ return norm(n).replace(/\./g, '').split(' ').filter(function(t){ return t && !/^(jr|sr|ii|iii|iv)$/.test(t); }); }
  function key(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }
  function what(l){ var ms = String(l.ms || l.m); return isTD(l) ? ms : isU(l) ? 'under ' + l.ln + ' ' + ms.replace(/^under\s+/i, '').toLowerCase() : Math.round(l.ln || 1) + '+ ' + ms.toLowerCase(); }
  function started(gid){ var g = games[gid]; return !!(g && g.ko && Date.now() >= g.ko); }
  function openLegs(){ return legs.filter(function(l){ return !started(l.g); }); }
  function verdict(l){ try { return (window.BSRisk && BSRisk.verdict) ? BSRisk.verdict(l.pl, l.m) : null; } catch(e){ return null; } }
  // ---- the week's board: the builder's own on the Parlay Builder, otherwise its data file read as text (it sets a global other pages use for their own data)
  function board(){ var b = window.__BS; if(b && b.legs && b.games) return Promise.resolve(b);
    return fetch('/b/ask.json', {cache: 'no-store'}).then(function(r){ if(!r.ok) throw new Error('pointer'); return r.json(); })
      .then(function(j){ if(!j || !j.src) throw new Error('pointer'); return fetch(j.src); })
      .then(function(r){ if(!r.ok) throw new Error('board'); return r.text(); })
      .then(function(js){ var s = js.indexOf('{'), e = js.lastIndexOf('}'); if(s < 0 || e < s) throw new Error('board'); return JSON.parse(js.slice(s, e + 1)); }); }
  function load(){ if(ready) return ready;
    var idx = fetch('/b/players.json', {cache: 'force-cache'}).then(function(r){ return r.ok ? r.json() : []; }).catch(function(){ return []; });
    ready = Promise.all([board(), idx]).then(function(r){ D = r[0]; games = {}; (D.games || []).forEach(function(g){ games[g.gid] = g; });
      legs = (D.legs || []).filter(function(l){ return !l.gl; }); BYI = {}; legs.forEach(function(l){ BYI[l.i] = l; });
      PIDX = {}; (Array.isArray(r[1]) ? r[1] : []).forEach(function(p){ if(p && p.n) PIDX[p.n] = p; }); NAMES = null; });
    ready.catch(function(){ ready = null; }); return ready; }
  // ---- the slip: shared with every page through one browser key; the Parlay Builder keeps its own and offers these two hooks
  function wk(){ return 'bs_slipk_w' + D.week; }
  function slipGet(){ try { var a = JSON.parse(localStorage.getItem(wk()) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function inSlip(k){ return window.bsSlipHas ? !!window.bsSlipHas(k) : slipGet().indexOf(k) >= 0; }
  function slipN(){ return window.bsSlipCount ? window.bsSlipCount() : slipGet().length; }
  function slipToggle(l){ var k = key(l);   // true = now in, false = taken out, null = refused, undefined = no storage (the link opens the builder instead)
    if(window.bsSlipToggle) return window.bsSlipToggle(k);
    var a = slipGet(), i = a.indexOf(k);
    if(i >= 0) a.splice(i, 1);
    else { if(started(l.g)) return null; if(window.BSRisk && BSRisk.blockAdd && BSRisk.blockAdd(l.pl, l.m)) return null; a.push(k); }
    var v = JSON.stringify(a); try { localStorage.setItem(wk(), v); if(localStorage.getItem(wk()) !== v) return undefined; } catch(e){ return undefined; }
    try { window.dispatchEvent(new StorageEvent('storage', {key: wk(), newValue: v})); } catch(e){}
    return i < 0; }
  function addBtn(l){ var on = inSlip(key(l)); return '<a class="go naadd' + (on ? ' in' : '') + '" data-i="' + l.i + '" href="/build/?add=' + encodeURIComponent(key(l)) + '" role="button" aria-pressed="' + on + '">' + (on ? 'In your slip ✓' : 'Add to slip') + '</a>'; }
  function slipLink(){ var n = D ? slipN() : 0; return '<a class="naslip" href="/build/"' + (n ? '' : ' hidden') + '>Open betslip (' + n + ')</a>'; }
  function paintSlip(){ [].slice.call(out.querySelectorAll('.naadd')).forEach(function(a){ var l = BYI[+a.getAttribute('data-i')]; if(!l) return; var on = inSlip(key(l)); a.classList.toggle('in', on); a.setAttribute('aria-pressed', on); a.textContent = on ? 'In your slip ✓' : 'Add to slip'; });
    var n = slipN(); [].slice.call(out.querySelectorAll('.naslip')).forEach(function(a){ a.hidden = !n; a.textContent = 'Open betslip (' + n + ')'; }); }
  // ---- reading the question
  var ASKM = [[/rush(ing)?\s*(\+|and)?\s*rec|scrimmage/, 'Rush + Rec Yards'], [/long(est)?/, 'Longest Reception'], [/pass(ing)?\s*(tds?|touchdowns?)|(tds?|touchdowns?)\s*pass(es)?/, 'Passing TDs'],
    [/first\s*(td|touchdown)|1st\s*(td|touchdown)|scores?\s*first/, 'First TD'], [/\b(2|two)\s*\+?\s*(tds?|touchdowns?)/, '2+ TD'], [/\b(3|three)\s*\+?\s*(tds?|touchdowns?)/, '3+ TD'], [/\btds?\b|touchdowns?|\bscores?\b|anytime/, 'Anytime TD'],
    [/rec(eiving)?\s*y(ar)?ds?|receiving/, 'Receiving Yards'], [/rush(ing)?|carries/, 'Rushing Yards'], [/pass(ing)?|throws?/, 'Passing Yards'], [/\brec(eptions?)?\b|catch(es)?/, 'Receptions']];
  function market(s){ var mk = null; ASKM.some(function(x){ if(x[0].test(s)){ mk = x[1]; return true; } return false; }); return mk; }
  function names(){ if(NAMES) return NAMES; var s = {}; legs.forEach(function(l){ s[l.pl] = 1; }); Object.keys(D.gl || {}).forEach(function(n){ s[n] = 1; }); Object.keys(D.pf || {}).forEach(function(n){ s[n] = 1; }); Object.keys(PIDX).forEach(function(n){ s[n] = 1; }); NAMES = Object.keys(s); return NAMES; }
  // the best-matching player, or the players who tie for it (a last name two players share)
  function player(q, mk){ var ns = names(), qt = toks(q), firsts = {}, L = openLegs(), sc = [];
    ns.forEach(function(n){ var f = toks(n)[0]; firsts[f] = (firsts[f] || 0) + 1; });
    ns.forEach(function(n){ var t = toks(n), last = t[t.length - 1], s = 0;
      t.forEach(function(x, k){ if(x.length > 1 && qt.indexOf(x) >= 0) s += (x === last ? 3 : (k === 0 && firsts[x] === 1 ? 2.5 : 1)); });
      if(!s) return;
      var has = L.filter(function(l){ return l.pl === n; });
      s += (mk && has.some(function(l){ return l.m === mk || l.m === 'Under ' + mk; }) ? 2 : 0) + (has.length ? 0.5 : 0);
      sc.push([s, n]); });
    sc.sort(function(a, b){ return b[0] - a[0]; });
    if(!sc.length || sc[0][0] < 2.5) return null;
    var top = sc.filter(function(x){ return x[0] > sc[0][0] - 0.01; }).map(function(x){ return x[1]; });
    return top.length > 1 ? {amb: top.slice(0, 8)} : {name: top[0]}; }
  function fair(p){ var o = p >= 0.5 ? -Math.round(100 * p / (1 - p)) : Math.round(100 * (1 - p) / p); return o > 0 ? '+' + o : '' + o; }
  function where(n){ var p = PIDX[n]; return p ? [p.p, p.t + (p.o ? (p.o === 'BYE' ? ', bye week' : ' vs ' + p.o) : '')].filter(Boolean).join(' · ') : ''; }
  function card(l, note){ var g = games[l.g] || {}, v = verdict(l), out2 = v && v.level === 'block';
    var fl = (l.fh || []).slice(0, 4).map(function(f){ return '<li class="' + esc(f[0]) + '"><b>' + esc(f[1]) + '</b> ' + esc(f[2] || '') + '</li>'; }).join('');
    return '<div class="nac main"><div class="nah"><b>' + esc(l.pl) + ' ' + esc(what(l)) + '</b><small>' + esc(l.tm) + ' vs ' + esc(l.opp) + (g.kick ? ' · ' + esc(g.kick) : '') + '</small></div>' + (note ? '<p class="nt">' + esc(note) + '</p>' : '') +
      '<div class="nag"><span><small>FanDuel</small><b>' + am(l.o) + '</b></span><span><small>Model</small><b>' + Math.round(l.p * 100) + '%</b></span><span><small>Edge</small><b class="' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e * 100).toFixed(1) + '</b></span><span><small>Fair</small><b>' + fair(l.p) + '</b></span>' + (l.proj != null ? '<span><small>Proj</small><b>' + (Math.round(l.proj * 10) / 10) + '</b></span>' : '') + '</div>' +
      (v ? '<p class="' + (v.level === 'good' ? 'nt' : 'wr') + '">' + esc(v.label) + (v.why ? ': ' + esc(v.why) : '') + '</p>' : '') + (l.w ? '<p class="wr">' + esc(l.w) + '</p>' : '') + (fl ? '<ul class="naf">' + fl + '</ul>' : '') +
      '<p class="nab">' + (out2 ? '' : addBtn(l)) + slipLink() + '<a href="/player/' + slug(l.pl) + '/">Player page</a></p></div>'; }
  function list(ls, bare){ return ls.length ? '<ul class="nal">' + ls.map(function(l){ return '<li><a href="#" class="napick" data-q="' + esc(l.pl + ' ' + (isTD(l) ? (l.m === 'First TD' ? 'first td' : l.m === 'Anytime TD' ? 'td' : l.m) : (isU(l) ? 'under ' : '') + (l.ms || l.m) + ' ' + (isU(l) ? l.ln : Math.round(l.ln || 1)))) + '">' + (bare ? '' : esc(l.pl) + ' ') + esc(what(l)) + '</a><small>' + am(l.o) + ' · ' + Math.round(l.p * 100) + '% · edge ' + (l.e >= 0 ? '+' : '') + (l.e * 100).toFixed(1) + '</small></li>'; }).join('') + '</ul>' : '<p>Nothing priced in the model\'s favour right now.</p>'; }
  function noLines(pl){ var p = PIDX[pl] || {}, gid = p.t && p.o && p.o !== 'BYE' ? [p.t, p.o].sort().join('-') : '', g = games[gid], v = null; try { v = window.BSRisk && BSRisk.verdict ? BSRisk.verdict(pl, '') : null; } catch(e){}
    var why = p.o === 'BYE' ? 'On a bye this week.' : (g && started(gid)) ? 'His game has kicked off, so the board is closed for him.' : (v && v.level === 'block') ? esc(v.label) + (v.why ? ': ' + esc(v.why) : '') : 'FanDuel has no lines for him on the board right now. They may not be posted yet.';
    return '<div class="nac"><div class="nah"><b>' + esc(pl) + '</b><small>' + esc(where(pl)) + '</small></div><p>' + why + '</p><p class="nab"><a class="go" href="/player/' + slug(pl) + '/">Player page</a>' +
      (g ? (started(gid) ? '<a href="/live/#lv-' + esc(gid) + '">Live</a>' : '<a href="/boards/#' + esc(gid) + '">Matchup board</a>') : '') + '</p></div>'; }
  function answer(raw){
    var q = norm(raw), L = openLegs(), words = q.split(' ');
    var team = Object.keys(games).map(function(g){ return games[g]; }).filter(function(g){
      var alt = [norm(g.na || ''), norm(g.nb || '')].concat(words.length <= 3 ? [String(g.a).toLowerCase(), String(g.b).toLowerCase()] : []).filter(Boolean);
      return alt.length && new RegExp('\\b(' + alt.map(function(a){ return a.replace(/[.+]/g, '\\$&'); }).join('|') + ')\\b').test(q); });
    var hit = player(q, market(q)), pl = hit && hit.name;
    var bq = /benefit|without|\bout\b|replace|fill.?in/.test(q);
    if(bq && !pl){ var tk = words.filter(function(t){ return t.length > 3 && !/^(who|benefits?|without|with|replace|fill|does|from|when|sits?)$/.test(t); })[0];
      if(tk){ var mm = null, cap = tk.charAt(0).toUpperCase() + tk.slice(1); L.some(function(l){ return (l.fh || []).concat((D.pf || {})[l.pl] || []).some(function(f){ var m = new RegExp("([A-Z][A-Za-z.'-]+ " + cap.replace(/[^A-Za-z'-]/g, '') + "(?: Jr\\.)?)").exec(String(f[2] || '')); if(m){ mm = m[1]; return true; } return false; }); }); if(mm){ pl = mm; hit = {name: mm}; } } }
    if(bq && pl){ var last = pl.split(' ').pop(), RET = /return|is back|back this week|back from/i, OUTN = /out this week|vacated|fill.?in|steps into|without|ruled out|inactive|sidelined|room thinned/i;
      var about = function(l, re, not){ return l.pl !== pl && (l.fh || []).concat((D.pf || {})[l.pl] || []).some(function(f){ var t = String(f[1] || '') + ' ' + String(f[2] || ''); return (String(f[2] || '').indexOf(pl) >= 0 || String(f[1] || '').indexOf(last) >= 0) && re.test(t) && !(not && not.test(t)); }); };
      var top8 = function(ls){ var seen = {}; return ls.sort(function(a, b){ return b.e - a.e; }).filter(function(l){ if(seen[l.pl + l.m]) return false; seen[l.pl + l.m] = 1; return true; }).slice(0, 8); };
      var outs = top8(L.filter(function(l){ return about(l, OUTN, RET); })), backs = outs.length ? [] : top8(L.filter(function(l){ return about(l, RET); }));
      return '<div class="nac"><b>' + (outs.length || !backs.length ? 'With ' + esc(pl) + ' out' : esc(pl) + ' is back this week') + '</b>' +
        (outs.length ? '<p>Legs whose model notes account for his absence, best price first.</p>' + list(outs) : backs.length ? '<p>Nobody is filling in for him. These legs carry a note that his return takes work away from them.</p>' + list(backs) : '<p>No leg on the board carries a note about his absence right now.</p>') +
        '<p class="nab"><a href="/benefits/">Who benefits</a><a href="/player/' + slug(pl) + '/">Player page</a></p></div>'; }
    if(hit && hit.amb){ var qt = toks(q);
      return '<div class="nac"><b>Which one?</b><ul class="nal">' + hit.amb.map(function(n){ var rest = words.filter(function(w){ return toks(n).indexOf(w.replace(/\./g, '')) < 0; }).join(' ');
        return '<li><a href="#" class="napick" data-q="' + esc((n + ' ' + rest).trim()) + '">' + esc(n) + '</a><small>' + esc(where(n)) + '</small></li>'; }).join('') + '</ul></div>'; }
    if(pl){ var nt = toks(pl), rest = words.filter(function(w){ return nt.indexOf(w.replace(/\./g, '')) < 0; }).join(' '), mk = market(rest);
      var num = (rest.match(/(\d+(\.\d+)?)/) || [])[1], under = /\bunder\b/.test(q);
      var all = L.filter(function(l){ return l.pl === pl; }); if(!all.length) return noLines(pl);
      var mine = all.filter(function(l){ return (!mk || l.m === mk || l.m === 'Under ' + mk) && (under ? isU(l) : !isU(l)); }), note = '';
      if(!mine.length && under && mk){ mine = all.filter(function(l){ return l.m === mk; }); if(mine.length) note = 'No under is on the board for him at that stat. This is the over.'; }
      if(!mine.length){ note = mk ? 'FanDuel has no ' + mk.toLowerCase() + ' line for him on the board. These are his other lines.' : ''; mk = null; mine = all; }
      if(num != null && mk){ var n = +num; mine.sort(function(a, b){ return Math.abs((a.ln || 1) - n) - Math.abs((b.ln || 1) - n); }); var h = mine[0];
        return card(h, note || (!isTD(h) && Math.abs((h.ln || 1) - n) > 0.6 ? 'FanDuel has no ' + n + (isU(h) ? '' : '+') + ' line. The closest is ' + (isU(h) ? h.ln : Math.round(h.ln || 1) + '+') + '.' : '')); }
      if(mk){ mine.sort(function(a, b){ return Math.abs(a.p - 0.55) - Math.abs(b.p - 0.55); });   // the main rung first
        return card(mine[0], note) + (mine.length > 1 ? '<div class="nac"><b>Other ' + esc(mk.toLowerCase()) + ' lines</b>' + list(mine.slice(1, 7), true) + '</div>' : ''); }
      return '<div class="nac"><div class="nah"><b>' + esc(pl) + '</b><small>' + esc(where(pl)) + '</small></div>' + (note ? '<p class="nt">' + esc(note) + '</p>' : '') + list(mine.slice().sort(function(a, b){ return b.e - a.e; }).slice(0, 8), true) +
        '<p class="nab"><a href="/player/' + slug(pl) + '/">Player page</a>' + slipLink() + '</p></div>'; }
    if(team.length){ var g = team[0], gl = L.filter(function(l){ return l.g === g.gid && l.e > 0; }).sort(function(a, b){ return b.e - a.e; }).slice(0, 6);
      return '<div class="nac"><div class="nah"><b>' + esc(g.away || g.a) + ' at ' + esc(g.home || g.b) + '</b><small>' + esc(g.kick || '') + '</small></div>' +
        (started(g.gid) ? '<p>This game has kicked off.</p>' : gl.length ? list(gl) : '<p>No player prop in this game is priced in the model\'s favour right now.</p>') +
        '<p class="nab"><a class="go" href="' + (started(g.gid) ? '/live/#lv-' : '/boards/#') + esc(g.gid) + '">' + (started(g.gid) ? 'Live' : 'Matchup board') + '</a><a href="/dossier/' + esc(g.gid) + '/">Preview</a><a href="/teams/' + esc(String(g.a).toLowerCase()) + '/">' + esc(g.a) + '</a><a href="/teams/' + esc(String(g.b).toLowerCase()) + '/">' + esc(g.b) + '</a></p></div>'; }
    if(/\b(best|top|safest|safe|locks?|plus.?money|long.?shots?|value|edges?)\b/.test(q)){   // the Model's Best tiers the model assigned, nothing new
      var tier = /\bsafe(st)?\b|\blocks?\b/.test(q) ? 'safe' : /plus.?money|long.?shots?/.test(q) ? 'plus' : null, mk2 = market(q);
      var bl = L.filter(function(l){ var v = verdict(l); return l.tier && (!tier || l.tier === tier) && (!mk2 || l.m === mk2) && !(v && v.level === 'block'); }).sort(function(a, b){ return tier === 'safe' ? b.p - a.p : b.e - a.e; }).slice(0, 8);
      return '<div class="nac"><b>Model\'s Best' + (tier === 'safe' ? ', short-priced legs' : tier === 'plus' ? ', plus money' : '') + (mk2 ? ', ' + esc(mk2.toLowerCase()) : '') + '</b>' + (bl.length ? list(bl) : '<p>None on the board right now.</p>') + '<p class="nab"><a class="go" href="/best/">Model\'s Best</a>' + slipLink() + '</p></div>'; }
    return '<div class="nac"><p style="margin:0">No player or team in that one. Try <b>' + esc(wrap.getAttribute('data-eg') || 'a player and a stat') + '</b>, <b>' + esc(wrap.getAttribute('data-team') || 'a team') + '</b>, <b>best td</b> or <b>who benefits</b> and a player who is out.</p></div>'; }
  function show(html){ out.hidden = false; wrap.classList.add('has');
    out.innerHTML = '<div class="nahd"><small>' + (D ? 'Week ' + esc(D.week) + ' board' + (D.built ? ', built ' + esc(D.built) : '') : '') + '</small><button type="button" class="nax" aria-label="Close the answer">×</button></div>' + html; }
  function hide(){ out.hidden = true; out.innerHTML = ''; wrap.classList.remove('has'); }
  function run(raw){ raw = String(raw || '').trim(); lastQ = raw; if(!raw){ hide(); return; }
    show('<div class="nac"><p style="margin:0">Reading this week\'s board…</p></div>');
    load().then(function(){ if(lastQ !== raw) return;
      show(answer(raw) + '<div class="nam"><button type="button" class="namgo">Ask the model for a written answer</button><p class="namout" hidden></p></div>');
      if(!wide.matches){ var tb = nav.querySelector('.tabs'); if(tb) tb.scrollTop = 0; } })
    .catch(function(){ if(lastQ === raw) show('<div class="nac"><p style="margin:0">This week\'s board did not load. Check the connection and ask again.</p></div>'); }); }
  form.addEventListener('submit', function(e){ e.preventDefault(); run(inp.value); if(!wide.matches){ try { inp.blur(); } catch(x){} } });
  inp.addEventListener('input', function(){ if(!inp.value.trim()){ lastQ = ''; hide(); } });
  out.addEventListener('click', function(e){ var t = e.target; if(!t.closest) return;
    var p = t.closest('.napick'); if(p){ e.preventDefault(); inp.value = p.getAttribute('data-q'); run(inp.value); return; }
    if(t.closest('.nax')){ hide(); return; }
    var ad = t.closest('.naadd'); if(ad){ if(e.metaKey || e.ctrlKey || e.shiftKey) return; var l = BYI[+ad.getAttribute('data-i')]; if(!l) return;
      var r = slipToggle(l); if(r === undefined) return; e.preventDefault(); paintSlip(); return; }
    if(t.closest('.naslip') && window.bsSlipToggle){ e.preventDefault(); nav.classList.remove('open'); var mb0 = nav.querySelector('.menu'); if(mb0) mb0.setAttribute('aria-expanded', 'false'); if(wide.matches) hide(); return; }   // on the builder the slip is this page's own
    if(t.closest('.namin')){ var s = document.querySelector('#bsacct .in'); if(s) s.click(); return; }
    var mg = t.closest('.namgo'); if(!mg) return;
    // the written answer (the home page's old "Ask the model"): signed-in visitors, 20 a day, from the alerts function
    var box = out.querySelector('.namout'), CFG = window.__BS_ACCOUNT || {}, acct = window.bsAccount; box.hidden = false;
    if(!acct || !acct.user || !acct.client){ box.innerHTML = 'A written answer needs a free account, 20 questions a day. ' + (document.querySelector('#bsacct .in') ? '<button type="button" class="namin">Sign in</button>' : 'Sign in from the home page.'); return; }
    mg.disabled = true; box.textContent = 'Thinking…'; var asked = lastQ;
    acct.client.auth.getSession().then(function(r){ var tok = r.data && r.data.session && r.data.session.access_token;
      return fetch((CFG.url || '') + '/functions/v1/slip-alerts', {method: 'POST', headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok, 'apikey': CFG.key || ''}, body: JSON.stringify({mode: 'ask', q: asked})}); })
    .then(function(r){ return r.json(); }).then(function(j){ box.textContent = (j && j.a ? j.a : (j && j.error) || 'No answer came back.') + (j && typeof j.left === 'number' ? '\n\n' + j.left + ' questions left today.' : ''); })
    .catch(function(){ box.textContent = 'Could not reach the model desk.'; }).then(function(){ mg.disabled = false; }); });
  window.addEventListener('storage', function(e){ if(D && !out.hidden && (!e.key || e.key === wk())) paintSlip(); });
  document.addEventListener('bs-slip', function(){ if(D && !out.hidden) paintSlip(); });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !out.hidden){ hide(); } });
  // wide screens: the answer is a panel under the box, so a click anywhere else puts it away (a phone keeps it in the open menu)
  document.addEventListener('click', function(e){ if(out.hidden || !wide.matches) return; var t = e.target; if(!t || !document.contains(t) || (t.closest && t.closest('#navask'))) return; hide(); });
  // a link with ?ask=... on any page opens the menu with the answer (the builder's old /build/?ask= links; this form without script)
  try { var q0 = new URLSearchParams(location.search).get('ask');
    if(q0 !== null){ nav.classList.add('open'); var mb = nav.querySelector('.menu'); if(mb) mb.setAttribute('aria-expanded', 'true'); inp.value = q0;
      if(q0.trim()) run(q0); else setTimeout(function(){ try { inp.focus(); } catch(e){} }, 80); } } catch(e){}
})();


/* the player sheet (psheet.py; owner 11/27 10:34 PM, FanDuel opens a sheet on a tap of a name): a tap on a name on a leg card opens his
   lines in place - chart, reasons and every rung with the model's chance beside its price. The page behind keeps its place, its filters
   and its slip. The name stays a plain link: a new-tab click, a missing sheet or a failed load still lands on his page.
   11/28 (owner: "Yes all of them" - the player sheet from search): this runs on every page, and window.bsPsheet.open is what the
   site search calls for a player with lines this week. */
(function(){
  var ov = null, from = null, seq = 0;
  function $(q, r){ return (r || document).querySelector(q); }
  function $$(q, r){ return [].slice.call((r || document).querySelectorAll(q)); }
  function closeDom(){ if(!ov) return; ov.remove(); ov = null; seq++; document.documentElement.classList.remove('pshopen'); if(from && from.focus){ try { from.focus({preventScroll: true}); } catch(e){} } }
  /* the phone's back gesture closes the sheet (open() adds a history entry), so closing by hand steps back over that entry */
  function close(){ if(!ov) return; var mine = false; try { mine = !!(history.state && history.state.bsPsh); } catch(e){} if(mine) history.back(); else closeDom(); }
  /* a rung: the chart's line moves to it and the five games are recounted against it; its reasons and its risk tag replace the last rung's */
  function rung(panel, row){
    $$('.pshr', panel).forEach(function(r){ var on = r === row, b = $('.pshln', r); r.classList.toggle('on', on); if(b) b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    var w = row.getAttribute('data-w'); $$('.pshwhy', panel).forEach(function(d){ d.hidden = d.getAttribute('data-w') !== w; });
    var bk = row.getAttribute('data-k'); $$('.pshbks', panel).forEach(function(d){ d.hidden = d.getAttribute('data-k') !== bk; });   /* the book buttons follow the rung */
    var t = $('.pshmk b', panel); if(t) t.textContent = row.getAttribute('data-full') || '';
    var rk = $('.pshrk', panel), rv = row.getAttribute('data-rk') || ''; if(rk){ rk.textContent = rv; rk.hidden = !rv; rk.classList.toggle('hi', rv === 'High risk'); }
    var h5 = $('.h5', panel), need = parseFloat(row.getAttribute('data-need')); if(!h5 || !isFinite(need)) return;
    var lis = $$('ol li', h5), vals = lis.map(function(li){ return parseFloat(($('.v', li) || {}).textContent) || 0; }), top = (Math.max(Math.max.apply(null, vals), need) * 1.12) || 1, hits = 0;
    lis.forEach(function(li, i){ var ok = vals[i] >= need, b = $('.b', li); if(ok) hits++; li.classList.toggle('ov', ok); li.classList.toggle('un', !ok); if(b) b.style.height = Math.max(7, vals[i] / top * 100).toFixed(0) + '%'; });
    var ln = $('.ln', h5); if(ln) ln.style.bottom = 'calc(var(--lg, 0px) + var(--bh) * ' + (need / top).toFixed(4) + ')';
    var p = $('p', h5), b = p && $('b', p), verb = row.getAttribute('data-verb') || 'cleared', lab = row.getAttribute('data-lab') || '';
    if(b){ b.textContent = hits + ' of ' + lis.length; if(b.nextSibling && b.nextSibling.nodeType === 3) b.nextSibling.nodeValue = verb + ' ' + lab;
      var sn = $('small:not(.vs)', p), st = row.getAttribute('data-sn') || ''; if(sn){ sn.textContent = st; sn.hidden = !st; sn.className = row.getAttribute('data-snc') || ''; } }
    h5.setAttribute('aria-label', (h5.getAttribute('aria-label') || '').replace(/\.\s[^.]*\.$/, '. ' + verb.charAt(0).toUpperCase() + verb.slice(1) + ' ' + lab + ' in ' + hits + ' of ' + lis.length + '.'));
  }
  function chip(root, sid){
    $$('.pshchips button', root).forEach(function(b){ var on = b.getAttribute('data-st') === sid; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); if(on && b.scrollIntoView){ try { b.scrollIntoView({block: 'nearest', inline: 'nearest'}); } catch(e){} } });
    $$('.pshp', root).forEach(function(p){ p.hidden = p.getAttribute('data-st') !== sid; }); }
  /* a game that has kicked off sells nothing: the price buttons go and one line says why */
  function closed(root){ var ko = +root.getAttribute('data-ko'), off = !!(ko && Date.now() >= ko), n = $('.pshkonote', root); root.classList.toggle('pshko', off); if(n) n.hidden = !off; }
  /* the slip. The home pages run their own (home.HOME_SLIP_JS: its click handler takes every "/build/?add=" link, the sheet's too, and
     window.bsSlipPaint repaints them). On every other page the sheet does it itself, the two ways Ask BetSweep does: the Parlay
     Builder's hooks where they exist, else the one browser key every page shares - and the page is told through a storage event. */
  function keyOf(a){ try { return new URL(a.getAttribute('href'), location.origin).searchParams.get('add') || ''; } catch(e){ return ''; } }
  function skey(root){ return 'bs_slipk_w' + root.getAttribute('data-week'); }
  function sget(root){ try { var a = JSON.parse(localStorage.getItem(skey(root)) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  /* how many legs the slip holds now, and the way to it: the page's own slip bar is under the sheet, and some pages have none */
  function slipLine(root){ var n = window.bsSlipCount ? window.bsSlipCount() : sget(root).length, p = $('.pshslip', root);
    if(!p){ if(!n) return; p = document.createElement('p'); p.className = 'pshslip'; p.setAttribute('role', 'status'); var f = $('.pshfull', root); (f ? f.parentNode : root).insertBefore(p, f || null); }
    p.hidden = !n; if(n) p.innerHTML = '<span><b>' + n + (n === 1 ? ' leg' : ' legs') + '</b> in your slip</span>' + (location.pathname.indexOf('/build') === 0 ? '' : '<a href="/build/">Open betslip</a>'); }
  function paintPx(root){ slipLine(root); if(window.bsSlipPaint){ window.bsSlipPaint(); return; }
    var s = window.bsSlipHas ? null : sget(root);
    $$('a.more.px', root).forEach(function(a){ var k = keyOf(a), on = !!k && (s ? s.indexOf(k) >= 0 : !!window.bsSlipHas(k)), px = a.getAttribute('data-px') || '';
      a.classList.toggle('inslip', on); a.innerHTML = '<b></b><i aria-hidden="true">' + (on ? '\u2713' : '+') + '</i>'; a.firstChild.textContent = px;
      a.setAttribute('role', 'button'); a.setAttribute('aria-pressed', on ? 'true' : 'false'); a.setAttribute('aria-label', (on ? 'In your slip at ' : 'Add to slip at ') + px); a.title = on ? 'In your betslip - tap to remove' : 'Add to your betslip (stays on this page)'; }); }
  function say(root, msg){ var n = $('.pshno', root); if(!n){ if(!msg) return; n = document.createElement('p'); n.className = 'pshno'; n.setAttribute('role', 'status'); var f = $('.pshfull', root); (f ? f.parentNode : root).insertBefore(n, f || null); } n.textContent = msg || ''; n.hidden = !msg; }
  function toggle(a){ var root = a.closest('.pshroot'), k = keyOf(a), r; if(!root || !k) return;
    if(window.bsSlipToggle) r = window.bsSlipToggle(k);   /* true = now in, false = taken out, null = refused (kicked off, or ruled out) */
    else { var s = sget(root), i = s.indexOf(k), pm = k.split('|');
      if(i >= 0){ s.splice(i, 1); r = false; } else if(window.BSRisk && BSRisk.blockAdd && BSRisk.blockAdd(pm[0], pm[1])) r = null; else { s.push(k); r = true; }
      if(r !== null){ var v = JSON.stringify(s);
        try { localStorage.setItem(skey(root), v); if(localStorage.getItem(skey(root)) !== v){ location.href = a.href; return; } } catch(e){ location.href = a.href; return; }   /* no storage: the link opens the builder with the leg */
        try { window.dispatchEvent(new StorageEvent('storage', {key: skey(root), newValue: v})); } catch(e){} } }
    say(root, r === null ? 'That leg cannot be added right now: he is ruled out, or his game has kicked off.' : ''); paintPx(root); }
  function fill(box, js, want){
    box.innerHTML = js.html; var root = $('.pshroot', box); if(!root) return false; root.setAttribute('data-week', js.week);
    var row = want ? $$('.pshr', root).filter(function(r){ return r.getAttribute('data-k') === want; })[0] : null;   /* the leg on the card that was tapped */
    if(row){ var panel = row.closest('.pshp'); chip(root, panel.getAttribute('data-st')); if(row.hasAttribute('data-need')) rung(panel, row); }
    closed(root); paintPx(root);
    return true; }
  function open(a, slug, want, back){   /* a: his link (its words name him, its href is where a failed load goes); back: what gets the focus when the sheet shuts, if not the link */
    if(ov) closeDom(); from = back || a; var my = ++seq, name = (a.getAttribute('data-n') || a.textContent || '').replace(/\s+/g, ' ').trim();
    ov = document.createElement('div'); ov.className = 'pshov';
    ov.innerHTML = '<div class="psh" role="dialog" aria-modal="true" tabindex="-1"><button type="button" class="pshx" aria-label="Close">\u2715</button><div class="pshin"><p class="pshwait"></p></div></div>';
    $('.psh', ov).setAttribute('aria-label', name + ': lines and prices'); $('.pshwait', ov).textContent = 'Loading ' + name + '\u2026';
    document.body.appendChild(ov); document.documentElement.classList.add('pshopen');
    try { history.pushState({bsPsh: slug}, ''); } catch(e){}
    try { $('.psh', ov).focus({preventScroll: true}); } catch(e){}
    /* no sheet for him, or the load failed: his page, in place of the history entry the sheet took */
    var bail = function(){ if(my !== seq || !ov) return; var mine = false; try { mine = !!(history.state && history.state.bsPsh); } catch(e){} closeDom(); if(mine) location.replace(a.href); else location.href = a.href; };
    fetch('/player/' + slug + '/sheet.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(js){
      if(my !== seq || !ov) return; if(!js || !js.html || !fill($('.pshin', ov), js, want)) bail(); }).catch(bail);
  }
  document.addEventListener('click', function(ev){
    var t = ev.target; if(!t || !t.closest) return;
    if(ov){
      if(t === ov || t.closest('.pshx')){ ev.preventDefault(); close(); return; }
      var cb = t.closest('.pshchips button'); if(cb){ chip(cb.closest('.pshroot'), cb.getAttribute('data-st')); return; }
      var rb = t.closest('.pshln'); if(rb){ var r = rb.closest('.pshr'); rung(r.closest('.pshp'), r); return; }
      var pb = t.closest('.pshlad a.more.px');
      if(pb && window.bsSlipPaint){ var pr = pb.closest('.pshroot'); setTimeout(function(){ if(pr && pr.isConnected) slipLine(pr); }, 0); }   /* a home page's own handler takes the tap; the count follows it */
      else if(pb && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){ ev.preventDefault(); toggle(pb); return; }
      var fl = t.closest('a.pshfull, .pshslip a'); if(fl && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){   /* his page (or the betslip) takes the sheet's history entry, so Back returns to this page with the sheet shut */
        var mine = false; try { mine = !!(history.state && history.state.bsPsh); } catch(e){} if(mine){ ev.preventDefault(); closeDom(); location.replace(fl.href); } return; }
    }
    var a = t.closest('.play .who a[href^="/player/"]'); if(!a || ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var m = /^\/player\/([a-z0-9\-]+)\/$/.exec(a.getAttribute('href') || ''); if(!m) return;
    var card = a.closest('.play'), px = card && card.querySelector('a.more[href^="/build/?add="]'), want = null;
    try { want = px ? new URL(px.getAttribute('href'), location.origin).searchParams.get('add') : null; } catch(e){}
    ev.preventDefault(); open(a, m[1], want);
  });
  document.addEventListener('keydown', function(e){
    if(!ov) return;
    if(e.key === 'Escape'){ e.preventDefault(); close(); return; }
    if(e.key === 'Tab'){ var f = $$('button, a[href]', ov).filter(function(x){ return x.offsetParent !== null; }); if(!f.length) return; var i = f.indexOf(document.activeElement);   /* focus stays inside the sheet */
      if(e.shiftKey && i <= 0){ e.preventDefault(); f[f.length - 1].focus(); } else if(!e.shiftKey && (i < 0 || i === f.length - 1)){ e.preventDefault(); f[0].focus(); } }
  });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  window.bsPsheet = {open: open, close: close};
})();

/* page counts (owner 11/10): one anonymous +1 per page view - the page's path and nothing else. No cookie, no id. Skipped when the browser sends Do Not Track or Global Privacy Control. */
(function(){ try{ var n = navigator; if(n.globalPrivacyControl || n.doNotTrack === '1' || window.doNotTrack === '1') return; if(/bot|crawl|spider|headless|lighthouse/i.test(n.userAgent || '')) return;
  var p = location.pathname.toLowerCase().replace(/index\.html$/, ''); if(!/^\/[a-z0-9\/_-]*$/.test(p) || p.length > 80) return;
  fetch('https://fuwiqijgkgbzvnfnsans.supabase.co/rest/v1/rpc/hit', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', apikey: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ1d2lxaWpna2dienZuZm5zYW5zIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTI1NDMxNzMsImV4cCI6MjEwODExOTE3M30.cHHSmNne8GWkMvVO5n3DRIyrmC2D0hmpI8DNbOxs7eU', Authorization: 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ1d2lxaWpna2dienZuZm5zYW5zIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTI1NDMxNzMsImV4cCI6MjEwODExOTE3M30.cHHSmNne8GWkMvVO5n3DRIyrmC2D0hmpI8DNbOxs7eU'}, body: JSON.stringify({p: p})}).catch(function(){}); }catch(e){} })();
