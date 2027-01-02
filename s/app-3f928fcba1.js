
(function(){
  if(window.bsTZ) return;
  var CT = 'America/Chicago', ET = 'America/New_York', KEEP = ".m .bd,.m .rp,.rpto,.pv,.post .who .t,.wm1,.rl-b h3,.cap,textarea,[contenteditable],[data-keeptz]", zone = '', F = {}, OC = {};
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch(e){}
  var api = window.bsTZ = {zone: zone, on: false, text: function(s){ return s; }};
  if(!zone || /^(Etc\/)?(UTC|GMT|UCT|Zulu|Universal|Greenwich)$/i.test(zone)) return;   /* the device hides its zone: Central stays */
  function fmt(z){ return F[z] || (F[z] = new Intl.DateTimeFormat('en-US', {timeZone: z, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric'})); }
  function wall(z, ms){ var o = {}; fmt(z).formatToParts(new Date(ms)).forEach(function(p){ o[p.type] = +p.value; }); return Date.UTC(o.year, o.month - 1, o.day, o.hour % 24, o.minute); }
  function off(z, ms){ var q = Math.floor(ms / 9e5) * 9e5, k = z + q; return k in OC ? OC[k] : (OC[k] = (wall(z, q) - q) / 6e4); }   /* minutes ahead of UTC at that quarter hour */
  try { off(zone, Date.now()); off(CT, Date.now()); } catch(e){ return; }
  var US = {EST: 'ET', EDT: 'ET', CST: 'CT', CDT: 'CT', MST: 'MT', MDT: 'MT', PST: 'PT', PDT: 'PT', AKST: 'AKT', AKDT: 'AKT', HST: 'HT'};
  function label(ms){ try { var p = new Intl.DateTimeFormat('en-US', {timeZone: zone, timeZoneName: 'short'}).formatToParts(new Date(ms)).filter(function(x){ return x.type === 'timeZoneName'; })[0].value; return US[p] || p.replace(/^GMT[+-]0$/, 'GMT'); } catch(e){ return ''; } }
  var LAB = {MT: 1, PT: 1, AKT: 1, HT: 1, MST: 1, MDT: 1, PST: 1, PDT: 1, GMT: 1, UTC: 1};
  var WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], WL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DAY = 864e5, SEP = '(?:,? (?:at |[\u00b7-] )?)';
  var RE = new RegExp('(?:\\b(Sun|Mon|Tue|Wed|Thu|Fri|Sat)((?:day|sday|nesday|rsday|urday)?)(' + SEP + '))?' +
    '(?:(?:(\\d{1,2})/(\\d{1,2})|\\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)([a-z]*\\.? )(\\d{1,2}))(' + SEP + '))?' +
    '(\\d{1,2})(:\\d\\d)?([ \u00a0\u202f]?)(AM|PM)(?![A-Za-z])(\u200c{0,2})(?:([ \u00a0])(CT|CST|CDT|Central|ET|EST|EDT|Eastern)(?![A-Za-z]))?', 'g');
  function rep(all, wd, wdx, s1, mo, da, mn, mnx, mda, s2, hh, mm, sp, ap, loc, zs, zn, at, str){
    var h = +hh; if(h < 1 || h > 12 || /[\d:.\/]/.test(str.charAt(at - 1))) return all;
    var now = Date.now(), min = mm ? +mm.slice(1) : 0, own = label(now), after = str.slice(at + all.length);
    if(loc) return loc.length === 2 && own ? all.replace(/\u200c+/, '') + ' ' + own : all;   /* already the device's own */
    var lb = /^[ \u00a0]([A-Z]{2,4}(?:[+-]\d{1,2}(?::\d\d)?)?)(?![A-Za-z])/.exec(after); if(lb && (lb[1] === own || LAB[lb[1]])) return all;   /* one of ours, or a zone that is neither Central nor Eastern */
    var src = zn && zn.charAt(0) === 'E' ? ET : CT, day = Math.floor(wall(src, now) / DAY) * DAY, dated = false;
    if(mo || mn){ var m = mo ? +mo - 1 : MO.indexOf(mn), d = +(da || mda), y = new Date(day).getUTCFullYear(), best = null;
      if(m < 0 || m > 11 || d < 1 || d > 31) return all;
      [y - 1, y, y + 1].forEach(function(yy){ var t = Date.UTC(yy, m, d); if(best === null || Math.abs(t - day) < Math.abs(best - day)) best = t; }); day = best; dated = true; }
    else if(wd){ var df = (WD.indexOf(wd) - new Date(day).getUTCDay() + 7) % 7; day += (df > 3 ? df - 7 : df) * DAY; dated = true; }
    var w = day + ((h % 12 + (ap === 'PM' ? 12 : 0)) * 60 + min) * 6e4, ms = w - off(src, w) * 6e4; ms = w - off(src, ms) * 6e4;
    var t = ms + off(zone, ms) * 6e4; if(t === w) return all;
    var D = new Date(t), shift = Math.floor(t / DAY) - Math.floor(w / DAY), H = D.getUTCHours(), M = D.getUTCMinutes(), out = '';
    if(wd) out += (wdx ? WL : WD)[D.getUTCDay()] + s1;
    if(mo) out += (D.getUTCMonth() + 1) + '/' + D.getUTCDate() + s2;
    else if(mn) out += (mnx.length > 1 && mn !== 'May' && mnx !== '. ' && mnx !== 't ' ? D.toLocaleDateString('en-US', {month: 'long', timeZone: 'UTC'}) + ' ' : MO[D.getUTCMonth()] + mnx) + D.getUTCDate() + s2;
    out += (H % 12 || 12) + (mm || M ? ':' + (M < 10 ? '0' : '') + M : '') + sp + (H < 12 ? 'AM' : 'PM');
    var L = label(ms); if(L){ LAB[L] = 1; out += (zs || ' ') + L; }
    return out + (shift && !dated ? (shift > 0 ? ' (next day)' : ' (day before)') : ''); }
  function text(s){ return s && /\d ?[\u00a0\u202f]?[AP]M/.test(s) ? s.replace(RE, rep) : s; }
  api.on = true; api.text = text;
  var SKIP = {SCRIPT: 1, STYLE: 1, TEXTAREA: 1, NOSCRIPT: 1, TEMPLATE: 1};
  function node(n){ var s = n.nodeValue; if(!s || s.indexOf('M', 1) < 1) return; var p = n.parentElement; if(!p || SKIP[p.nodeName]) return;
    var t = text(s); if(t === s || p.closest(KEEP)) return;
    if(p.nodeName === 'OPTION' && !p.hasAttribute('value')) p.setAttribute('value', p.value);   /* an option's words are its value unless it has one */
    n.nodeValue = t;
    var x = n.nextSibling || p.nextSibling; if(x && x.nodeType === 3 && /[AP]M( \S+)?$/.test(t)) x.nodeValue = x.nodeValue.replace(/^\s+(CT|Central)\b/, ''); }
  function attrs(e){ ['title', 'aria-label'].forEach(function(a){ var s = e.getAttribute(a); if(!s || s.indexOf('M', 1) < 1) return; var t = text(s); if(t !== s && !e.closest(KEEP)) e.setAttribute(a, t); }); }
  function walk(r){ if(r.nodeType === 3) return node(r); if(r.nodeType !== 1 || SKIP[r.nodeName]) return;
    var w = document.createTreeWalker(r, 4), L = [], n; while((n = w.nextNode())) if(n.nodeValue.indexOf('M', 1) > 0) L.push(n); L.forEach(node);
    attrs(r); var q = r.querySelectorAll('[title*="AM"],[title*="PM"],[aria-label*="AM"],[aria-label*="PM"]'); for(var i = 0; i < q.length; i++) attrs(q[i]); }
  if(!document.documentElement || !window.MutationObserver) return;
  walk(document.body || document.documentElement);
  new MutationObserver(function(ms){ ms.forEach(function(m){
    if(m.type === 'childList') for(var i = 0; i < m.addedNodes.length; i++) walk(m.addedNodes[i]);
    else if(m.type === 'characterData') node(m.target); else attrs(m.target); }); })
    .observe(document.body || document.documentElement, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['title', 'aria-label']});
})();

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
    [].slice.call(document.querySelectorAll('h1 + p, h1 + .sub, h1 + .lead, h1 + .lede, .bspth + p, .bspth + .sub, .bspth + .lead, .bspth + .lede')).forEach(function(p){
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
    var hs = [].slice.call(document.querySelectorAll('.how > h2, .sphow > h2, article.legal > h2, .gd > section[id] > h2:first-child')).filter(function(h){ return !h.closest('.card, .fxtabs, .allg') && !h.dataset.fold; });
    if(!/^\/(guide|how|privacy|terms|responsible-gambling)\//.test(location.pathname) && !/^\/[a-z0-9]+\/how\//.test(location.pathname) || hs.length < 4) return;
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
  // 12/2: until this pass has run, a phone's board page wears 'bspre' (written with the page: build_site._TIDY_FIRST) and the stylesheet
  // draws an untidied card with the tidied card's geometry, so nothing moves when the pass lands. Done or not needed, the class comes off.
  function tidyDone(){ try { tidyBoards(); } finally { try { document.body.classList.remove('bspre'); } catch(e){} } }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tidyDone); else tidyDone();
  //   homeTabs: under today's game the home page stacked Model's Best, the best parlay, the news desk and the track record - two
  //     screens. One row of tabs shows one at a time (the choice is kept for the visit; a link to one opens it).
  function homeTabs(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches || !window.bsTabs) return;
    if(location.pathname !== '/today/') return;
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
    function build(){ box = document.createElement('div'); box.className = 'bssrch'; box.innerHTML = '<div class="box"><div class="row"><input type="search" placeholder="Player, team or position" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Find a player"><button type="button" class="x" aria-label="Close">×</button></div><ul></ul><div class="hint">Tap a name for his lines and prices this week (his page when he has none). Builder opens his legs in Every Bet; Board opens his game. Type a team code (BUF) or a position (TE).</div></div>'; document.body.appendChild(box); inp = box.querySelector('input'); list = box.querySelector('ul');
      box.addEventListener('click', function(e){ if(e.target === box || e.target.classList.contains('x')){ close(); return; }
        /* 11/28 (owner: "Yes all of them" - the player sheet from search): a player with lines this week opens his sheet over the page
           the reader is on (psheet.SHEET_JS); a modified click, or a player with no lines, goes to his page as before */
        var a = e.target.closest && e.target.closest('a.pl[data-psh]'); if(a && sheet(a) && !(e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) e.preventDefault(); });
      inp.addEventListener('input', function(){ sel = 0; render(); });
      inp.addEventListener('keydown', function(e){ var items = list.querySelectorAll('li'); if(e.key === 'ArrowDown'){ sel = Math.min(sel + 1, items.length - 1); paint(); e.preventDefault(); } else if(e.key === 'ArrowUp'){ sel = Math.max(sel - 1, 0); paint(); e.preventDefault(); } else if(e.key === 'Enter'){ var a = items[sel] && items[sel].querySelector('a.pl'); if(a && a.getAttribute('href') && !sheet(a)) location.href = a.getAttribute('href'); } else if(e.key === 'Escape') close(); }); }
    function sheet(a){ if(!a.hasAttribute('data-psh') || !window.bsPsheet) return false; close(); window.bsPsheet.open(a, a.getAttribute('data-psh'), null, sb.offsetParent ? sb : (document.querySelector('#sitenav .menu') || sb)); return true; }   /* 12/17: on a phone the button lives in the menu (search is the Ask box, ask.py), so the focus goes back to Menu */
    function paint(){ list.querySelectorAll('li').forEach(function(li, i){ li.classList.toggle('on', i === sel); }); }
    function norm(s){ return String(s || '').toLowerCase().replace(/[.'\u2019]/g, ''); }
    function render(){ var q = norm(inp.value).trim(); if(!IDX){ list.innerHTML = '<li><a class="pl">Loading players…</a></li>'; return; }
      var terms = q.split(/\s+/).filter(Boolean); var hits = !terms.length ? [] : IDX.filter(function(p){ var hay = norm(p.n) + ' ' + norm(p.t) + ' ' + norm(p.p) + ' ' + norm(p.o); return terms.every(function(t){ return hay.indexOf(t) >= 0; }); });
      hits.sort(function(a, b){ var an = norm(a.n).indexOf(terms[0]) === 0 ? 0 : 1, bn = norm(b.n).indexOf(terms[0]) === 0 ? 0 : 1; return an - bn || (b.l - a.l) || a.n.localeCompare(b.n); });
      list.innerHTML = hits.slice(0, 12).map(function(p){ var gid = p.t && p.o ? [p.t, p.o].sort().join('-') : ''; return '<li><a class="pl" href="/player/' + p.s + '/"' + (p.l ? ' data-psh="' + esc(p.s) + '" data-n="' + esc(p.n) + '"' : '') + '>' + esc(p.n) + '<small>' + esc(p.p) + ' · ' + esc(p.t) + (p.o ? ' ' + (p.o === 'BYE' ? '· bye' : 'vs ' + esc(p.o)) : '') + (p.l ? ' · props this week' : '') + '</small></a><span class="go">' + (p.l ? '<a href="/build/?p=' + encodeURIComponent(p.n) + '">Every Bet</a>' : '') + (gid && p.o !== 'BYE' ? '<a href="/boards/#' + gid + '">Board</a>' : '') + '</span></li>'; }).join('') || (terms.length ? '<li><a class="pl">No player, team or position matches "' + esc(inp.value) + '"</a></li>' : ''); paint(); }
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
  // 12/24 (audit, "one ask per visit"): a brand-new visitor was shown the welcome and this hint at the same moment (33 of 72 people
  // who saw the welcome left without another tap). The hint waits until the welcome has been answered on this device (tour.py: bs_tour); a /b/ slip link never shows the welcome, so the hint is not held there.
  try { if(!navigator.webdriver && !/^\/b\//.test(location.pathname) && !localStorage.getItem('bs_tour')) return; } catch(e){}
  var deferred = null;
  window.addEventListener('beforeinstallprompt', function(e){ e.preventDefault(); deferred = e; bar.querySelector('.msg').textContent = 'Add BetSweep to your home screen - opens full screen, works like an app.'; bar.querySelector('.go').hidden = false; bar.classList.add('show'); });
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream;
  if(ios){ bar.querySelector('.msg').innerHTML = 'Install BetSweep: tap <b>Share</b> then <b>Add to Home Screen</b>.'; bar.classList.add('show'); }
  bar.querySelector('.go').addEventListener('click', function(){ if(deferred){ deferred.prompt(); deferred = null; } bar.classList.remove('show'); });
  bar.querySelector('.x').addEventListener('click', function(){ bar.classList.remove('show'); try { localStorage.setItem('bs_install_dismissed', String(Date.now())); } catch(e){} });
})();
(function(){
  // owner 11/28 9:59 AM ("Please do 1-6"; the fifth: "Your book first. Pick FanDuel, DraftKings or Hard Rock once and that book's button
  // leads on every leg and slip"). The choice is `bs_book` ('dk' or 'hr'; FanDuel is no entry), made on My BetSweep and kept on this
  // device only. A page's <head> puts it on <html data-book> before the first paint and the site stylesheet does the rest; this
  // sets it for a page built before 11/28 (its head has no such line) and follows a change made in another tab.
  function book(){ var b = ''; try { b = localStorage.getItem('bs_book') || ''; } catch(e){} var h = document.documentElement;
    if(b === 'dk' || b === 'hr') h.setAttribute('data-book', b); else h.removeAttribute('data-book'); }
  book(); window.addEventListener('storage', function(e){ if(e.key === 'bs_book') book(); }); document.addEventListener('bs-book', book);
})();
(function(){
  // owner 11/28 9:59 AM (the sixth: "Faster page to page. Start loading a page the moment a finger touches its link, so the five main
  // tabs feel instant"). Two things. The tab under the finger lights the moment it is touched - until now nothing on the screen
  // answered until the next page arrived. And the page behind it starts loading on finger-down instead of finger-up: a head start of
  // the length of the tap (about a tenth of a second), which the browser's cache hands to the navigation that follows. Only the
  // bottom tabs and the menu - a touch there is never the start of a scroll, so nothing is fetched that is not about to be opened -
  // and never on a connection that asked to save data or a 2G one. A mouse gets the same after resting on a link for a moment.
  var seen = {}, conn = navigator.connection || {}, lean = !!conn.saveData || /(^|-)2g$/.test(conn.effectiveType || '');
  function warm(a){ if(lean || !a || a.target === '_blank' || !window.fetch) return; var u; try { u = new URL(a.href, location.href); } catch(e){ return; }
    if(u.origin !== location.origin || u.pathname === location.pathname || seen[u.pathname] || !/\/$/.test(u.pathname)) return;   /* pages only (their addresses end in a slash), once each */
    seen[u.pathname] = 1; try { fetch(u.pathname + u.search, {credentials: 'same-origin'}).catch(function(){}); } catch(e){} }
  window.__bsWarmed = seen;
  document.addEventListener('touchstart', function(e){ var a = e.target.closest && e.target.closest('.apptabs a, .sitenav .tabs a'); if(!a) return;
    if(a.parentNode.classList.contains('apptabs')){ [].forEach.call(a.parentNode.children, function(x){ x.classList.toggle('go', x === a); }); }
    warm(a); }, {passive: true, capture: true});
  var hov = null; document.addEventListener('mouseover', function(e){ var a = e.target.closest && e.target.closest('a[href]'); if(!a) return; clearTimeout(hov); hov = setTimeout(function(){ warm(a); }, 90); });
  document.addEventListener('mouseout', function(){ clearTimeout(hov); });
  /* 12/30 (owner's shot of a board with Fantasy lit): a thumb that lands on the bar and slides, or lifts without a tap, opens nothing - the tab goes dark again */
  var gone = 0; function ungo(){ clearTimeout(gone); [].forEach.call(document.querySelectorAll('.apptabs a.go:not(.spt)'), function(x){ x.classList.remove('go'); }); }
  document.addEventListener('touchmove', function(){ if(document.querySelector('.apptabs a.go:not(.spt)')) ungo(); }, {passive: true, capture: true}); document.addEventListener('touchcancel', ungo, {passive: true, capture: true});
  document.addEventListener('touchend', function(){ clearTimeout(gone); gone = setTimeout(ungo, 700); }, {passive: true, capture: true}); document.addEventListener('click', function(){ clearTimeout(gone); }, true);
  window.addEventListener('pageshow', function(){ [].forEach.call(document.querySelectorAll('.apptabs a.go'), function(x){ x.classList.remove('go'); }); });   /* back from the page-cache: no tab left lit */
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
      .then(function(j){ if(!j || !j.src) throw new Error('pointer');
        // 12/2 night: the builder's data is in two files (build_builder.py _page_split) - the flag sentences and the defense tables
        // are in the second (j.more). Ask reads sentences, so it takes both; without the second the answers only lose their detail.
        var txt = function(u){ return fetch(u).then(function(r){ if(!r.ok) throw new Error('board'); return r.text(); }).then(function(js){ var s = js.indexOf('{'), e = js.lastIndexOf('}'); if(s < 0 || e < s) throw new Error('board'); return JSON.parse(js.slice(s, e + 1)); }); };
        return Promise.all([txt(j.src), j.more ? txt(j.more).catch(function(){ return null; }) : null]); })
      .then(function(r){ var b = r[0], M = r[1];
        // 12/4: the page's file writes each leg's warning as numbers into one table (b.wt); the Parlay Builder's inline script puts the
        // strings back when the file runs, and a page reading it as text does the same here.
        // 12/14: and i / bk / e, which the file leaves for its reader to rebuild from the price (bsfile.py) - the page's own function
        if(b) (function(D){ if(!D || !D.legs) return D; var L = D.legs, T = D.wt, K = D.kd;
  if(T) L.forEach(function(l){ if(Array.isArray(l.w)) l.w = l.w.map(function(i){ return T[i]; }).join('; '); });
  L.forEach(function(l, k){ if(l.i == null) l.i = k;
    if(K && l.bk === undefined && K[0][k] != null){ var o = l.o, b = Math.floor((o > 0 ? 100 / (o + 100) : -o / (-o + 100)) * 1e4 + 0.5) + K[0][k];
      l.bk = b / 1e4; if(l.e === undefined) l.e = (Math.floor((l.p - l.bk) * 1e4 + 0.5) + K[1][k]) / 1e4; } });
  return D; })(b);
        if(M && M.n === (b.legs || []).length && M.built === b.built){
          b.legs.forEach(function(l, i){ var t = M.fh[i]; if(t && l.fh) l.fh.forEach(function(f, k){ if(t[k] != null) f[2] = t[k]; }); });
          Object.keys(M.pf || {}).forEach(function(k){ var a = (b.pf || {})[k], t = M.pf[k]; if(a && t) a.forEach(function(f, x){ if(t[x] != null) f[2] = t[x]; }); });
          if(M.def) b.def = M.def;
          if(M.gl) b.gl = M.gl;   // 12/11: the game logs and four shown-only leg fields moved to the second file
          if(M.late) Object.keys(M.late).forEach(function(k){ var a = M.late[k]; if(a) b.legs.forEach(function(l, i){ if(a[i] != null) l[k] = a[i]; }); }); }
        return b; }); }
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
  // 12/9 (brief #12): two players in one question - "jefferson or addison", "compare chase and higgins rec yds" - is a question for the
  // side-by-side page (/compare/, build_compare.py). Only when each half names one player who has a line on the open board; anything
  // else ("rush and rec yards", a team "vs" a team, one name) is answered as before.
  var CMPS = {'Receiving Yards': 'recy', 'Receptions': 'rec', 'Rushing Yards': 'rush', 'Passing Yards': 'pass', 'Passing TDs': 'ptd', 'Rush + Rec Yards': 'rr', 'Longest Reception': 'long', 'Anytime TD': 'td', '2+ TD': 'td', '3+ TD': 'td'};
  function pair(q){ if(!/\b(vs|versus|or|and|against|compare)\b/.test(q)) return null;
    var parts = q.replace(/\bcompare\b/g, ' ').split(/\b(?:vs|versus|or|and|against)\b/).map(function(x){ return x.trim(); }).filter(Boolean);
    if(parts.length !== 2) return null;
    var mk = market(q), a = player(parts[0], mk), b = player(parts[1], mk);
    if(!a || !b || !a.name || !b.name || a.name === b.name) return null;
    var L = openLegs(), has = function(n){ return L.some(function(l){ return l.pl === n && !l.gl; }); };
    return has(a.name) && has(b.name) ? [a.name, b.name, CMPS[mk] || ''] : null; }
  function fair(p){ var o = p >= 0.5 ? -Math.round(100 * p / (1 - p)) : Math.round(100 * (1 - p) / p); return o > 0 ? '+' + o : '' + o; }
  function where(n){ var p = PIDX[n]; return p ? [p.p, p.t + (p.o ? (p.o === 'BYE' ? ', bye week' : ' vs ' + p.o) : '')].filter(Boolean).join(' · ') : ''; }
  function card(l, note){ var g = games[l.g] || {}, v = verdict(l), out2 = v && v.level === 'block';
    var fl = (l.fh || []).slice(0, 4).map(function(f){ return '<li class="' + esc(f[0]) + '"><b>' + esc(f[1]) + '</b> ' + esc(f[2] || '') + '</li>'; }).join('');
    return '<div class="nac main"><div class="nah"><b>' + esc(l.pl) + ' ' + esc(what(l)) + '</b><small>' + esc(l.tm) + ' vs ' + esc(l.opp) + (g.kick ? ' · ' + esc(g.kick) : '') + '</small></div>' + (note ? '<p class="nt">' + esc(note) + '</p>' : '') +
      '<div class="nag"><span><small>FanDuel</small><b>' + am(l.o) + '</b></span>' + (l.nm ? '<span><small>Model</small><b>no read</b></span>' : '<span><small>Model</small><b>' + Math.round(l.p * 100) + '%</b></span><span><small>Edge</small><b class="' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e * 100).toFixed(1) + '</b></span><span><small>Fair</small><b>' + fair(l.p) + '</b></span>') + (l.proj != null ? '<span><small>Proj</small><b>' + (Math.round(l.proj * 10) / 10) + '</b></span>' : '') + '</div>' +
      (v ? '<p class="' + (v.level === 'good' ? 'nt' : 'wr') + '">' + esc(v.label) + (v.why ? ': ' + esc(v.why) : '') + '</p>' : '') + (l.w ? '<p class="wr">' + esc(l.w) + '</p>' : '') + (fl ? '<ul class="naf">' + fl + '</ul>' : '') +
      '<p class="nab">' + (out2 ? '' : addBtn(l)) + slipLink() + '<a href="/player/' + slug(l.pl) + '/">Player page</a></p></div>'; }
  function list(ls, bare){ return ls.length ? '<ul class="nal">' + ls.map(function(l){ return '<li><a href="#" class="napick" data-q="' + esc(l.pl + ' ' + (isTD(l) ? (l.m === 'First TD' ? 'first td' : l.m === 'Anytime TD' ? 'td' : l.m) : (isU(l) ? 'under ' : '') + (l.ms || l.m) + ' ' + (isU(l) ? l.ln : Math.round(l.ln || 1)))) + '">' + (bare ? '' : esc(l.pl) + ' ') + esc(what(l)) + '</a><small>' + am(l.o) + (l.nm ? ' · no model read' : ' · ' + Math.round(l.p * 100) + '% · edge ' + (l.e >= 0 ? '+' : '') + (l.e * 100).toFixed(1)) + '</small></li>'; }).join('') + '</ul>' : '<p>Nothing priced in the model\'s favour right now.</p>'; }
  function noLines(pl){ var p = PIDX[pl] || {}, gid = p.t && p.o && p.o !== 'BYE' ? [p.t, p.o].sort().join('-') : '', g = games[gid], v = null; try { v = window.BSRisk && BSRisk.verdict ? BSRisk.verdict(pl, '') : null; } catch(e){}
    var why = p.o === 'BYE' ? 'On a bye this week.' : (g && started(gid)) ? 'His game has kicked off, so the board is closed for him.' : (v && v.level === 'block') ? esc(v.label) + (v.why ? ': ' + esc(v.why) : '') : 'FanDuel has no lines for him on the board right now. They may not be posted yet.';
    return '<div class="nac"><div class="nah"><b>' + esc(pl) + '</b><small>' + esc(where(pl)) + '</small></div><p>' + why + '</p><p class="nab"><a class="go" href="/player/' + slug(pl) + '/">Player page</a>' +
      (g ? (started(gid) ? '<a href="/live/#lv-' + esc(gid) + '">Live score</a>' : '<a href="/boards/#' + esc(gid) + '">Matchup board</a>') : '') + '</p></div>'; }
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
    var two = bq ? null : pair(q);
    if(two) return '<div class="nac"><div class="nah"><b>' + esc(two[0]) + ' or ' + esc(two[1]) + '</b><small>side by side</small></div><p>FanDuel\'s line and price for each, the model\'s chance against it, the matchup and the last five games.</p>' +
      '<p class="nab"><a class="go" href="/compare/?p=' + slug(two[0]) + ',' + slug(two[1]) + (two[2] ? '&s=' + two[2] : '') + '">Compare them</a><a href="/player/' + slug(two[0]) + '/">' + esc(two[0]) + '</a><a href="/player/' + slug(two[1]) + '/">' + esc(two[1]) + '</a></p></div>';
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
        '<p class="nab"><a class="go" href="' + (started(g.gid) ? '/live/#lv-' : '/boards/#') + esc(g.gid) + '">' + (started(g.gid) ? 'Live score' : 'Matchup board') + '</a><a href="/dossier/' + esc(g.gid) + '/">Breakdown</a><a href="/teams/' + esc(String(g.a).toLowerCase()) + '/">' + esc(g.a) + '</a><a href="/teams/' + esc(String(g.b).toLowerCase()) + '/">' + esc(g.b) + '</a></p></div>'; }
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
/* 12/17 6:49 PM (owner: "Can you just incorporate search into ask BetSweep"): below 1241px the header has no search button, so the Ask box
   is the player search too. Two letters in, up to five matching players show under the box (/b/players.json, the search button's own
   index): a player with lines this week opens his sheet over the page (the menu shuts), one without goes to his page. Ask still answers
   whatever is typed; the list goes away when Ask is pressed. A desktop keeps its search button and gets no list. */
(function(){
  var wrap = document.getElementById('navask'), inp = document.getElementById('navaskq'), nav = document.getElementById('sitenav'); if(!wrap || !inp || !nav) return;
  var wide = window.matchMedia ? window.matchMedia('(min-width:1241px)') : {matches: false}, IDX = null, ul = document.createElement('ul');
  ul.className = 'navaskpl'; ul.hidden = true; var row = wrap.querySelector('.navaskr'); if(row) row.parentNode.insertBefore(ul, row.nextSibling); else return;
  function norm(s){ return String(s || '').toLowerCase().replace(/[.'\u2019]/g, ''); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function draw(){ var q = norm(inp.value).trim(), terms = q.split(/\s+/).filter(Boolean);
    if(wide.matches || q.length < 2 || !IDX){ ul.hidden = true; ul.innerHTML = ''; return; }
    var hits = IDX.filter(function(p){ var hay = norm(p.n) + ' ' + norm(p.t) + ' ' + norm(p.p); return terms.every(function(t){ return hay.indexOf(t) >= 0; }); });
    hits.sort(function(a, b){ var an = norm(a.n).indexOf(terms[0]) === 0 ? 0 : 1, bn = norm(b.n).indexOf(terms[0]) === 0 ? 0 : 1; return an - bn || (b.l - a.l) || a.n.localeCompare(b.n); });
    ul.innerHTML = hits.slice(0, 5).map(function(p){ return '<li><a class="pl" href="/player/' + p.s + '/"' + (p.l ? ' data-psh="' + esc(p.s) + '" data-n="' + esc(p.n) + '"' : '') + '>' + esc(p.n)
      + '<small>' + esc(p.p) + ' · ' + esc(p.t) + (p.o && p.o !== 'BYE' ? ' vs ' + esc(p.o) : '') + (p.l ? ' · props this week' : '') + '</small></a></li>'; }).join('');
    ul.hidden = !hits.length; }
  inp.addEventListener('input', function(){ if(IDX){ draw(); return; }
    fetch('/b/players.json', {cache: 'force-cache'}).then(function(r){ return r.ok ? r.json() : []; }).catch(function(){ return []; }).then(function(j){ IDX = Array.isArray(j) ? j : []; draw(); }); });
  wrap.addEventListener('submit', function(){ ul.hidden = true; }, true);
  ul.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('a.pl'); if(!a || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if(!a.hasAttribute('data-psh') || !window.bsPsheet) return;
    e.preventDefault(); ul.hidden = true; nav.classList.remove('open'); var mb = nav.querySelector('.menu'); if(mb) mb.setAttribute('aria-expanded', 'false');
    window.bsPsheet.open(a, a.getAttribute('data-psh'), null, mb || inp); });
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
    var t = $('.pshmk b', panel); if(t) t.textContent = row.getAttribute('data-full') || ''; addLab(panel);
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
  /* the add button under the chart: the rung on the chart, its price, and whether it is in the slip already (its ladder button's own state) */
  function addLab(panel){ var b = $('.pshadd', panel), row = $('.pshr.on', panel), px = row && $('a.more.px', row); if(!b) return; b.hidden = !px; if(!px) return;
    var on = px.classList.contains('inslip'), ln = row.getAttribute('data-full') || '', pr = px.getAttribute('data-px') || '';
    b.classList.toggle('inslip', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.textContent = on ? '\u2713 In your slip: ' + ln + ' at ' + pr : 'Add ' + ln + ' at ' + pr; b.title = on ? 'Tap to take it out of your slip' : 'Add this leg to your betslip at this price'; }
  function addLabs(root){ $$('.pshp', root).forEach(addLab); }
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
  function paintPx(root){ slipLine(root); if(window.bsSlipPaint){ window.bsSlipPaint(); addLabs(root); return; }
    var s = window.bsSlipHas ? null : sget(root);
    $$('a.more.px', root).forEach(function(a){ var k = keyOf(a), on = !!k && (s ? s.indexOf(k) >= 0 : !!window.bsSlipHas(k)), px = a.getAttribute('data-px') || '';
      a.classList.toggle('inslip', on); a.innerHTML = '<b></b><i aria-hidden="true">' + (on ? '\u2713' : '+') + '</i>'; a.firstChild.textContent = px;
      a.setAttribute('role', 'button'); a.setAttribute('aria-pressed', on ? 'true' : 'false'); a.setAttribute('aria-label', (on ? 'In your slip at ' : 'Add to slip at ') + px); a.title = on ? 'In your betslip - tap to remove' : 'Add to your betslip (stays on this page)'; }); addLabs(root); }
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
      var ab = t.closest('.pshadd'); if(ab){ ev.preventDefault(); var ar = $('.pshr.on', ab.closest('.pshp')), ap = ar && $('a.more.px', ar); if(ap) ap.click(); return; }   /* the rung's own price button takes it */
      var pb = t.closest('.pshlad a.more.px');
      if(pb && window.bsSlipPaint){ var pr = pb.closest('.pshroot'); setTimeout(function(){ if(pr && pr.isConnected){ slipLine(pr); addLabs(pr); } }, 0); }   /* a home page's own handler takes the tap; the count follows it */
      else if(pb && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){ ev.preventDefault(); toggle(pb); return; }
      /* 11/28 afternoon: the betslip opens over this sheet (slipdrawer.py) - shut it and you are back on his lines. On every page, the builder too: it is the one shared slip */
      var os = t.closest('.pshslip a'); if(os && window.bsDrawer && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){ ev.preventDefault(); window.bsDrawer.open(os); return; }
      var fl = t.closest('a.pshfull, .pshslip a'); if(fl && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){   /* his page (or the betslip) takes the sheet's history entry, so Back returns to this page with the sheet shut */
        var mine = false; try { mine = !!(history.state && history.state.bsPsh); } catch(e){} if(mine){ ev.preventDefault(); closeDom(); location.replace(fl.href); } return; }
    }
    /* 12/13 (owner: "On player and game pages, tapping a name opens his sheet"): a name build_site.py marked with data-psh (a player page's
       Teammates, a game preview's tables: only players with a sheet this week, so nobody else waits on a "Loading" that turns into his page).
       The site search's own rows (a.pl) are left to the search's handler. */
    var a = t.closest('.play .who a[href^="/player/"]') || t.closest('a[data-psh]:not(.pl)'); if(!a || ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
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

/* sweepmark.HEAD_JS: Joey's swoop under section headings (12/18) */
(function(){var Q='.brush,.gd h2,.sec h2.t',busy=0,X;
var IO=null;try{if(window.IntersectionObserver&&!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)){IO=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('swgo');IO.unobserve(e.target)}})},{threshold:.6});document.documentElement.classList.add('swio')}}catch(e){IO=null}
function one(h){h.classList.remove('swsub','swin'); var n=h.firstChild,first=null,last=null,after=null;
 for(;n;n=n.nextSibling){if(n.nodeType==1&&(n.tagName=='SMALL'||/(^|\s)(tsub|swrec)/.test(n.className))){after=n;break}
  if(n.nodeType==3&&!n.textContent.trim()&&!first)continue; if(n.nodeType==8)continue; first=first||n; last=n;}
 if(!first)return; var r=document.createRange(); if(first.nodeType==3)r.setStart(first,first.textContent.length-first.textContent.replace(/^\s+/,'').length);else r.setStartBefore(first);
 if(last.nodeType==3)r.setEnd(last,last.textContent.replace(/\s+$/,'').length);else r.setEndAfter(last); var rs=r.getClientRects(); if(!rs.length)return;
 var b=-1e9,i,L=1e9,R=-1e9; for(i=0;i<rs.length;i++) if(rs[i].width>0) b=Math.max(b,rs[i].bottom);
 for(i=0;i<rs.length;i++) if(rs[i].width>0&&rs[i].bottom>b-2){L=Math.min(L,rs[i].left);R=Math.max(R,rs[i].right);}
 if(R<L)return; var cs=getComputedStyle(last.nodeType==1?last:h); X=X||document.createElement('canvas').getContext('2d');
 X.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily; var d=X.measureText('Hg').fontBoundingBoxDescent; if(!(d>=0))d=parseFloat(cs.fontSize)*.2;
 var base=b-d*(h.offsetWidth?h.getBoundingClientRect().width/h.offsetWidth:1);
 var hb=h.getBoundingClientRect(),z=h.offsetWidth?hb.width/h.offsetWidth:1; z=z>0?z:1; /* a page zoom on an outer box: rects are zoomed, CSS px are not */
 h.style.setProperty('--swl',((R-L)/z).toFixed(1)+'px'); h.style.setProperty('--swx',((L-hb.left)/z).toFixed(1)+'px'); h.style.setProperty('--swt',((base-hb.top)/z).toFixed(1)+'px');
 h.classList.remove('swsub','swin'); if(after){h.classList.add('swin'); /* the note moves over; if that wraps it, it gets room under the words instead */
 if(after.getBoundingClientRect().top>=base-1){h.classList.remove('swin');h.classList.add('swsub');}}}
function fit(){busy=0;document.querySelectorAll(Q).forEach(function(h){try{one(h)}catch(e){} if(IO&&!h.__sw){h.__sw=1;IO.observe(h)}})}
function soon(){if(!busy){busy=1;requestAnimationFrame(fit)}}
fit(); if(document.fonts)document.fonts.ready.then(fit); addEventListener('resize',soon); addEventListener('load',soon); document.addEventListener('toggle',soon,true);
if(window.MutationObserver)new MutationObserver(soon).observe(document.body,{childList:true,subtree:true});})();
window.bsFrame = window.bsFrame || function(src, o){ return new Promise(function(res){
  function go(){ var G = window.bsGfx; if(!G || !G.frame) return res(src); G.load({lockup: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png', brush: (G.V3 || {}).brush || '/s/brand/series/brush.webp'}, function(A){ try { res(G.frame(src, o || {}, A)); } catch(e){ res(src); } }); }
  if(window.bsGfx && window.bsGfx.frame) return go(); var s = document.createElement('script'); s.src = '/s/brand/gfx-42ecbc6a82.js'; s.onload = go; s.onerror = function(){ res(src); }; document.head.appendChild(s); }); };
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
window.__BSW=17;
window.bsSlipMath = function(D){
   /* from here to the closing mark: the slip's price and chance, and nothing that touches the page. slipdrawer.slipmath_js() lifts
     this text as it stands for the home pages' betslip bar (11/28), so the bar and this slip can never disagree. Keep it free of $(),
     of the page's own state, and of anything declared outside the marks other than D. */
  function dec(o){ return o > 0 ? 1 + o/100 : 1 + 100/(-o); }
  function toAm(p){ if(p <= 0 || p >= 1) return '—'; return p < 0.5 ? '+' + Math.round((1/p - 1) * 100) : '-' + Math.round(p/(1-p) * 100); }
  function decToAm(d){ return d >= 2 ? '+' + Math.round((d-1)*100) : '-' + Math.round(100/(d-1)); }
  function pc(p){ return Math.round(p*100) + '%'; }
  function lms(l){ return String(l.ms || '').toLowerCase().replace(/\btds\b/, 'TDs').replace(/\bints\b/, 'INTs'); }   // "pass TDs", "INTs": the short names read lower-cased inside a sentence
  function legText(l){ if(isGL(l)) return l.pl + (l.m === 'Moneyline' ? '' : '') ; return l.pl + ' ' + (l.m === 'First TD' ? 'first TD' : isTD(l) ? 'anytime TD' : lms(l) + ' ' + lnTxt(l)); }
  // ---- normal helpers + Gaussian copula Monte Carlo (same math as the boards' slips) ----
  function nppf(p){ var a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00],b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01],c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00],d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00],q,r;
    if(p<0.02425){q=Math.sqrt(-2*Math.log(p));return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    if(p>1-0.02425){q=Math.sqrt(-2*Math.log(1-p));return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
    q=p-0.5;r=q*q;return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1); }
  function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function isTD(l){ return l.m === 'Anytime TD' || l.m === 'First TD' || l.m === '2+ TD' || l.m === '3+ TD'; }
  // FanDuel will not pay for a leg another leg already guarantees: a player's Anytime TD is implied by his First TD, so it is left out of the book price
  function bookLegs(ls){ var f = ls.filter(function(l){ return l.m === 'First TD'; }); return f.length ? ls.filter(function(l){ return !(l.m === 'Anytime TD' && f.some(function(x){ return x.pl === l.pl; })); }) : ls; }
  function isGL(l){ return !!l.gl; }
  function glPoint(l){ return l.m === 'Spread' ? ' ' + (l.ln > 0 ? '+' : '') + l.ln : (l.m === 'Total' ? ' ' + l.ln : ''); }
  // Game lines in the same game are thresholds on the same two numbers (margin, total): ML and spread on one side move together (+1), opposite sides (-1);
  // over/under likewise; margin vs total ~0. Game lines vs player legs: glcorr.json (stat vs own-team margin / game total, nflverse 2023-25).
  function glCorr(l1, l2){
    if(l1.gl.k !== l2.gl.k) return 0;
    return l1.gl.side === l2.gl.side ? 0.999 : -0.999;
  }
  // game line vs player leg (same game): stat-vs-margin / stat-vs-total correlations by position (nflverse 2023-25), signed by side
  function glProp(gl, pl){ var r = (D.glcorr || {})[pl.c]; if(!r) return 0; if(gl.gl.k === 'M') return gl.gl.side === pl.tm ? r.margin : -r.margin; return gl.gl.side === 'OVER' ? r.total : -r.total; }
  function corr(l1, l2){ var sgn = (l1.u ? -1 : 1) * (l2.u ? -1 : 1); return sgn * corr0(l1, l2); }   // unders: the opposite tail of the same stat
  function corr0(l1, l2){ if(l1.g !== l2.g) return 0; if(l1.gl && l2.gl) return glCorr(l1, l2); if(l1.gl) return glProp(l1, l2); if(l2.gl) return glProp(l2, l1); if(!l1.c || !l2.c) return 0; var rel = l1.pl === l2.pl ? 'SP' : (l1.tm === l2.tm ? 'TM' : 'OPP'); var k = [l1.c, l2.c].sort(); return D.corr[rel + '|' + k[0] + '|' + k[1]] || 0; }
  function chol(C){ var n = C.length, L = []; for(var i=0;i<n;i++){ L.push(new Array(n).fill(0)); for(var j=0;j<=i;j++){ var s=0; for(var k=0;k<j;k++) s += L[i][k]*L[j][k]; L[i][j] = (i===j) ? Math.sqrt(Math.max(C[i][i]-s, 1e-9)) : (C[i][j]-s)/L[j][j]; } } return L; }
  var JMEMO = {}, JMEMO_N = 0;
  function joint(ls){
    // 12/5 (after the 13-leg slider freeze): legs from different games are not correlated (corr0 is 0 across games), so the slip's chance
    // is the product of each game's own chance. The draws used to run over every leg at once - 20,000 draws x n x n - which took about
    // 0.4 s a tap on an 18-leg slip on a desktop (seconds on a phone). Each game now draws over its own legs only; same result, a fraction
    // of the work, and a single-leg game is its own chance.
    // A slip's card asks for many joints at once (the price, the fair chance, four endings for every game, the weakest-leg swap), and most
    // of them share all but one game, so each game's own chance is kept by its legs and their chances (JMEMO, emptied past 400 entries).
    var byG = {}, gOrd = [];
    ls.forEach(function(l){ var k = String(l.g); if(!byG[k]){ byG[k] = []; gOrd.push(k); } byG[k].push(l); });
    var pAll = 1;
    for(var q = 0; q < gOrd.length && pAll > 0; q++){
      var b = byG[gOrd[q]];
      if(b.length === 1 && b[0].m !== 'First TD'){ pAll *= b[0].p; continue; }
      var mk = b.map(function(l){ return (l.i != null ? l.i : l.pl + '|' + l.m + '|' + l.ln) + ':' + l.p + ':' + (l.u ? 1 : 0) + ':' + (l._sc ? 1 : 0); }).join(',');
      var hit = JMEMO[mk];
      if(hit == null){ if(JMEMO_N++ > 400){ JMEMO = {}; JMEMO_N = 0; } hit = JMEMO[mk] = joint1(b); }
      pAll *= hit;
    }
    return pAll;
  }
  function joint1(ls){
    // first-TD rules: two First TD legs in the same game cannot both hit; a player's First TD implies his Anytime TD (drop the implied leg)
    var ftd = ls.filter(function(l){ return l.m === 'First TD'; });
    for(var a = 0; a < ftd.length; a++) for(var b = a + 1; b < ftd.length; b++) if(ftd[a].g === ftd[b].g) return 0;
    if(ftd.length) ls = ls.filter(function(l){ return !(l.m === 'Anytime TD' && ftd.some(function(f){ return f.pl === l.pl; })); });
    var n = ls.length; if(!n) return 0;
    var z = ls.map(function(l){ return nppf(Math.min(0.995, Math.max(0.005, l.p))); });
    var C = []; var anyCorr = false;
    for(var i=0;i<n;i++){ C.push([]); for(var j=0;j<n;j++){ C[i][j] = i===j ? 1 : corr(ls[i], ls[j]) * (ls[i]._sc && ls[j]._sc && ls[i].g === ls[j].g ? 0.5 : 1); /* 11/6 scenario explorer: ending fixed -> about half the same-game pull is gone */ if(i!==j && C[i][j]) anyCorr = true; } }
    if(!anyCorr){ return ls.reduce(function(a,l){ return a*l.p; }, 1); }
    var L = chol(C), R = rng(7), N = 20000, hits = 0, g = new Array(n);
    for(var t=0;t<N;t++){
      for(var i=0;i<n;i++){ var u1 = R() || 1e-9, u2 = R(); g[i] = Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2); }
      var ok = true;
      for(var i=0;i<n && ok;i++){ var x = 0; for(var j=0;j<=i;j++) x += L[i][j]*g[j]; if(x > z[i]) ok = false; }
      if(ok) hits++;
    }
    return hits / N;
  }
  // ---- FanDuel's price for the slip (owner 11/17: the same-game discount) ----
  // One leg per game: the legs multiplied. Two or more legs in one game: FanDuel prices them together, so the estimate is
  // exp(-c (n-1)^p) / (FanDuel's implied chances joined with the same correlations the slip uses); c and p come from FanDuel's own quotes
  // on the same-game slips we posted (D.sgp, research/sgp_discount.py, refit on Tuesdays). Always shown as "≈": the quote is the price.
  // 11/17: the reader can type FanDuel's own price for the exact slip (SGQ, kept for this visit, keyed by the legs and their prices); every
  // number on the slip then uses it and the "≈" goes away. Change a leg and the key changes, so a stale quote can never price a new slip.
  var _spK = null, _spV = null, SGQ = {};
  function slipKey(ls){ return bookLegs(ls).map(function(l){ return l.i + ':' + l.ln + ':' + l.o + (l.u ? 'u' : ''); }).join(','); }
  function slipPrice(ls){
    var bl = bookLegs(ls), key = bl.map(function(l){ return l.i + ':' + l.ln + ':' + l.o + (l.u ? 'u' : ''); }).join(',');
    if(key === _spK) return _spV;
    var by = {}, order = [], mult = 1, d = 1, lg = 0, same = false, c = D.sgp && D.sgp.c != null ? D.sgp.c : 0.00146, pw = (D.sgp && D.sgp.p) || (D.sgp ? 2 : 3);
    bl.forEach(function(l){ if(!by[l.g]){ by[l.g] = []; order.push(l.g); } by[l.g].push(l); mult *= dec(l.o); });
    order.forEach(function(g){ var v = by[g]; if(v.length < 2){ d *= dec(v[0].o); return; }
      var pb = joint(v.map(function(l){ var x = Object.create(l); x.p = l.bk != null ? l.bk : 1 / dec(l.o); x._sc = 0; return x; }));
      if(!(pb > 0)){ v.forEach(function(l){ d *= dec(l.o); }); return; }
      var dg = (D.sgp && D.sgp.dog) ? v.filter(function(l){ return (l.bk != null ? l.bk : 1 / dec(l.o)) < (D.sgp.dog_under || 0.45); }).length : 0;
      var m80 = D.sgp && D.sgp.spread ? D.sgp.spread[v.length <= 4 ? '2-4' : v.length <= 6 ? '5-6' : '7+'] : 0; if(m80 && m80 >= (D.sgp.show || 0.2)) lg += m80 * m80;
      same = true; d *= Math.max(1.01, Math.exp(-c * Math.pow(v.length - 1, pw) - (dg ? D.sgp.dog * dg : 0)) / pb); });
    var est = same ? d : mult, q = same ? SGQ[key] : null, sd = Math.sqrt(lg), rng = same && sd > 0 ? [Math.max(1.01, est / Math.exp(sd)), est * Math.exp(sd)] : null;
    _spK = key; _spV = q ? {d: dec(q), mult: mult, same: true, quoted: q, est: est, rng: rng} : {d: est, mult: mult, same: same, rng: rng}; return _spV; }
  
  return {joint: joint, slipPrice: slipPrice, decToAm: decToAm, pc: pc};
};
window.bsSlipLink = function(fdShut){
  function lvids(l){ return l; }   /* links() below has done it */
 /* the four functions between these marks make a slip's link at each book and touch nothing on the page; slipdrawer.py lifts
     them as they stand (11/28) so the betslip that opens on other pages sends the same links. `fdShut` and `lvids` are the only names they use from outside. */
  function bookPick(l, b){ l = lvids(l); if(l.bks && l.bks[b]) return {s: l.bks[b].s, o: l.bks[b].o, sub: false}; if(l.ba && l.ba[b]) return {s: l.ba[b].s, o: l.ba[b].o, ln: l.ba[b].ln, far: l.ba[b].far, sub: true}; return null; }
  

  function dkUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'dk'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+'); /* DraftKings joins betslip outcomes with '+' (each '#' as %23); a comma loaded only the first leg */ }
  // Hard Rock: the format of a real shared Hard Rock parlay (share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/<id>,<id>,...),
  // ids = the outcome ids The Odds API returns for hardrockbet (the same ids its per-leg links use)
  function hrUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'hr'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]; /* owner-tested 10/21: the share link only carries one selection into the app; the hardrock:// scheme carries the whole parlay (needs the app installed) */ }
  

  function fdUrl(ls){
    var ok = ls.map(lvids).filter(function(l){ return l.fd && l.fd.m && l.fd.s && !fdShut(l.g); });
    if(!ok.length) return null;
    if(ok.length === 1 && ok[0].fd.u) return ok[0].fd.u;
    return 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd.m) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd.s); }).join('&');
  }
  
  return {fd: fdUrl, dk: dkUrl, hr: hrUrl, pick: bookPick};
};

/* ---- 12/19 owner: "it's just the same betslip throughout the whole site the picks never go away unless they're cleared. I think we
   need to make a toggle whether your betslip clears or not after sending to sportsbook or saving a slip." ----
   window.bsSlipKeep: one switch for the whole site (localStorage bs_slip_clear = '1'; off = the slip stays until Clear, the default).
   On: a tap on a sportsbook button (any slip, once the book has opened) or any save (a new record in bs_slips_w<W> or bs_xslips, whatever page wrote it) empties
   the slip - every sport (bs_slipk_w*, bs_slipg_w*, bs_xslip, bs_xnfl). Every slip draws the switch as an input[data-bskeep], worded 'Keep my legs after I bet or save' since 12/23: ticked = keep. */
(function(){
  if(window.bsSlipKeep) return; var K = 'bs_slip_clear';
  function on(){ try { return localStorage.getItem(K) === '1'; } catch(e){ return false; } }
  function paint(){ var v = on(); document.querySelectorAll('input[data-bskeep]').forEach(function(i){ i.checked = !v; }); }   /* 12/23: the switch reads 'Keep my legs' - ticked = keep (bs_slip_clear unset) */
  function told(k){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: null})); } catch(e){} }
  function clearAll(){ var ks = []; try { for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i) || ''; if(/^bs_slip[kg]_w\d+$/.test(k) || k === 'bs_xslip' || k === 'bs_xnfl') ks.push(k); } } catch(e){}
    ks.forEach(function(k){ try { localStorage.removeItem(k); } catch(e){} told(k); });
    if(window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){}
    try { document.dispatchEvent(new CustomEvent('bs-slip-cleared')); } catch(e){} }
  /* 12/28 owner, on the question back from the book: "This screen we need to ask to put the legs back in the betslip". The legs a sportsbook tap
     took off the slip are kept for this visit; back() puts them on again, beside any added since. held() = there are some, and not all of them are on it. */
  var WAS = 'bs_slip_was';
  function hold(){ var m = {}, n = 0; try { for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i) || ''; if(/^bs_slip[kg]_w\d+$/.test(k) || k === 'bs_xslip' || k === 'bs_xnfl'){ var v = localStorage.getItem(k); if(v && v !== '[]' && v !== '{}' && v !== 'null'){ m[k] = v; n++; } } } if(n) sessionStorage.setItem(WAS, JSON.stringify({t: Date.now(), m: m})); } catch(e){} }
  function held(){ var w = null; try { w = JSON.parse(sessionStorage.getItem(WAS) || 'null'); } catch(e){} if(!w || !w.m || Date.now() - w.t > 2 * 3600e3) return null;
    return Object.keys(w.m).some(function(k){ return (/^bs_slipk/.test(k) || k === 'bs_xslip') && join(k, w.m[k]) !== (localStorage.getItem(k) || '[]'); }) ? w : null; }
  function join(k, v){ var a = null, b = JSON.parse(v); try { a = JSON.parse(localStorage.getItem(k) || 'null'); } catch(e){}
    if(!Array.isArray(b)) return JSON.stringify(Object.assign({}, b, a || {})); a = Array.isArray(a) ? a : []; var id = function(x){ return x && x.id ? (x.sp || '') + '~' + x.id : JSON.stringify(x); }, h = {}; a.forEach(function(x){ h[id(x)] = 1; }); return JSON.stringify(a.concat(b.filter(function(x){ return !h[id(x)]; }))); }
  function putBack(){ var w = held(); if(!w) return false; Object.keys(w.m).forEach(function(k){ try { localStorage.setItem(k, join(k, w.m[k])); } catch(e){} told(k); });
    try { sessionStorage.removeItem(WAS); } catch(e){} if(window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} if(window.bsSaid) window.bsSaid('back', {t: 'Your legs are back in your slip'}); return true; }
  function done(){ if(!on()) return false; setTimeout(clearAll, 0); return true; }
  /* a sportsbook tap: the slip empties only once the book has actually opened - this page loses focus or goes to the background
     within 15 seconds of the tap. A tap something else catches first (a sign-up or Tailgate pop-up before the book) clears nothing. */
  var armed = null;
  function book(before){ if(!on()) return false; armed = {t: Date.now(), f: before || null}; return true; }
  function fire(){ var a = armed; armed = null; if(!a || Date.now() - a.t > 15000 || !on()) return; if(a.f) try { a.f(); } catch(e){} hold(); clearAll(); }
  window.addEventListener('blur', fire); document.addEventListener('visibilitychange', function(){ if(document.hidden) fire(); }); window.addEventListener('pagehide', fire);
  /* a save is a new record at the end of a saved-slips list made in the last few seconds (an account sync bringing older slips is not) */
  try { var SET = Storage.prototype.setItem;
    Storage.prototype.setItem = function(k, v){ var grew = false;
      try { if(this === window.localStorage && (k === 'bs_xslips' || /^bs_slips_w\d+$/.test(k))){ var a = JSON.parse(this.getItem(k) || '[]'), b = JSON.parse(v), z = Array.isArray(b) && b[b.length - 1];
        grew = !!z && !window.bsAutoSaving && z.from !== 'link' && b.length > (Array.isArray(a) ? a.length : 0) && Date.now() - (+(z.placed || z.saved) || 0) < 15000; }   /* 12/22: saving a shared link's slip is not a save of the slip being built */ } catch(e){}
      var r = SET.apply(this, arguments); if(grew) done(); return r; }; } catch(e){}
  document.addEventListener('change', function(e){ var t = e.target; if(!t || !t.matches || !t.matches('input[data-bskeep]')) return;
    try { localStorage.setItem(K, t.checked ? '0' : '1'); } catch(e){} paint(); });   /* 12/28 owner: "Carry the memory of whether you click save legs or not for other betslips". Either answer is written down ('0' = keep), so it follows the account (account.py SYNC) to the home-screen app and other browsers */
  window.addEventListener('storage', function(e){ if(e.key === K) paint(); });
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', paint); else paint();
  window.bsSlipKeep = {on: on, done: done, book: book, clear: clearAll, paint: paint, held: function(){ return !!held(); }, back: putBack};
})();
(function(){
  var W = +(window.__BSW || 0); if(!W) return;
  var KEY = 'bs_slipk_w' + W, GKEY = 'bs_slipg_w' + W, SKEY = 'bs_slips_w' + W, BARS = ["/mismatches/", "/player/", "/dossier/", "/firsttd/", "/pairs/", "/hunches/", "/shop/", "/teams/", "/stocks/", "/usage/", "/benefits/", "/news/", "/slate/", "/boost/", "/teasers/", "/lab/", "/moves/"];
  function $(q, r){ return (r || document).querySelector(q); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function am(o){ o = Math.round(+o); return o > 0 ? '+' + o : '−' + Math.abs(o); }
  function get(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a.filter(function(k){ return typeof k === 'string'; }) : []; } catch(e){ return []; } }
  function told(k, v){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: v})); } catch(e){} }
  function put(a){ var v = JSON.stringify(a); try { localStorage.setItem(KEY, v); } catch(e){} told(KEY, v); if(window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} }
  /* ---- the slip's numbers: the builder's maths on the builder's legs ---- */
  var SD = null, SM = null, LK = null, BK = null, BKT = null, pLoad = null, pBooks = null;
  function load(){ return pLoad || (pLoad = fetch('/b/slip.json').then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if(j && j.legs && +j.week === W && window.bsSlipMath){ SD = j; SM = window.bsSlipMath(j); } return SD; }).catch(function(){ return null; })); }
  function books(){ return pBooks || (pBooks = fetch('/b/slipbk.json').then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if(j && j.legs && +j.week === W && window.bsSlipLink){ BK = j.legs; BKT = j.tg || null; LK = window.bsSlipLink(function(g){ return !goes(g, 'fd'); }); } return BK; }).catch(function(){ return null; })); }
  function started(g){ var ko = SD && SD.ko ? SD.ko[g] : 0; return !!(ko && Date.now() >= ko); }
  /* 12/26 (owner: "Is there a way for us to be able send it. To the sportsbooks even when a game starts?"): livesend.py - a leg in a live game comes back in
     quote().bad with why 'live': the slip has no price, and the leg still goes on the links of the books that take it */
  function lvOn(g){ return !!(window.BSLV && SD && SD.ko && BSLV.live(SD.ko[g], 'nfl')); }
  function goes(g, b){ return !started(g) || !!(window.BSLV && BSLV.to(b, SD.ko[g], 'nfl')); }
  /* 12/5: a total's key names no game - the slip's record of its game (bs_slipg_w<W>) picks that game's total from "tg" (key@game); with a game on
     record and no such total on the board, it is not on the board */
  function gOf(k){ try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}'); return gm && gm[k] && gm[k][0] != null ? String(gm[k][0]) : null; } catch(e){ return null; } }
  function rowOf(k, g){ if(!SD || typeof k !== 'string') return null; if(k.split('|')[1] === 'Total' && SD.tg){ if(g == null) g = gOf(k); if(g != null) return SD.tg[k + '@' + g] || null; } return SD.legs[k] || null; }
  function bkOf(k, g){ if(typeof k !== 'string') return null; if(k.split('|')[1] === 'Total' && BKT){ if(g == null) g = gOf(k); if(g != null) return BKT[k + '@' + g] || null; } return BK ? BK[k] || null : null; }
  function legOf(k, g){ var r = rowOf(k, g); if(!r) return null; var q = k.split('|');
    return {k: k, i: r[0], p: r[1], o: r[2], bk: r[3], g: r[4], c: r[5], tm: r[6], u: r[7] ? 1 : 0, ln: r[8], gl: r[9] || null, rs: +r[10] || 0, hard: r[12] ? 1 : 0, nm: r[13] ? 1 : 0, bsrc: +r[14] || 0, pj: r[15] != null ? r[15] : null, why: r[11] ? ((SD.why || [])[r[11] - 1] || '') : '', pl: q[0], m: q[1] || '', n: q[2]}; }
  /* a leg's risk as the Parlay Builder shows it at this moment - its riskScore(), step for step: the build's sum of flag weights, a point
     for a price that has drifted against the leg, never under 2 with a tag that does not wash out, then the live list (ruled out 10,
     injury / weather / note 3, a good note -1). 0-1 no tag, 2-3 Some risk, 4+ High risk. The name beside the tag is the live reason when
     there is one ("Ruled out", "Questionable (hamstring)"), else the strongest line against the leg on its card. */
  function riskNow(l){ if(l.gl) return {n: 0, why: ''}; var s = l.rs, R = window.BSRisk, v = null;
    try { var mv = R && R.move && R.move(l.k); if(mv && !mv.news && mv.dir === 'DRIFTED') s += 1; } catch(e){}
    if(l.hard) s = Math.max(s, 2);
    try { v = R && R.verdict ? R.verdict(l.pl, l.m) : null; } catch(e){ v = null; }
    if(v) s += v.level === 'block' ? 10 : v.level === 'warn' ? 3 : -1; s = Math.max(0, s);
    var n = s >= 4 ? 2 : s >= 2 ? 1 : 0; return {n: n, why: n ? (v && v.level !== 'good' && v.why ? String(v.why) : l.why) : ''}; }
  /* quote(keys): null until the legs file is in. legs = the ones that can be priced, in the builder's own order (its slipLegs(): by game, then
     by leg - the chance is a seeded simulation, so the order is part of the answer); bad = the ones that cannot (gone from the board, kicked
     off). A price only when every leg can be priced, as the bar has always done. */
  function quote(keys){ if(!SD || !SM) return null; var ls = [], bad = [];
    keys.forEach(function(k){ var l = legOf(k); if(!l) bad.push({k: k, why: 'gone'}); else if(started(l.g)){ l.lv = lvOn(l.g) ? 1 : 0; bad.push({k: k, why: l.lv ? 'live' : 'off', l: l}); } else ls.push(l); });
    var gs = SD.gs || {}; ls.sort(function(x, y){ return String((gs[x.g] || '') + x.g).localeCompare(String((gs[y.g] || '') + y.g)) || x.i - y.i; });
    var out = {n: keys.length, legs: ls, bad: bad, price: '', chance: '', dec: 0, p: 0, same: false};
    if(!bad.length && ls.length){ try { var p = SM.joint(ls); if(p > 0){ var sp = SM.slipPrice(ls); out.p = p; out.dec = sp.d; out.same = !!sp.same; out.price = (sp.same ? '≈ ' : '') + SM.decToAm(sp.d); out.chance = SM.pc(p); } } catch(e){} }
    return out; }
  /* 12/5 (owner 11:00 PM: "The same betslip should be on every single page across all sports across the whole site"): the boards' own slip
     (template.html) and the pages that wear it take every leg, and the slip's price and chance, from here - leg(k) is the leg as this file
     has it, ko(g) a game's kickoff, bk(k) its book ids once books() is in, data() the whole file */
  window.bsSlip = {week: W, key: KEY, get: get, put: put, load: load, quote: quote, leg: legOf, books: books, data: function(){ return SD; },
    bk: function(k, g){ return bkOf(k, g); }, ko: function(g){ return SD && SD.ko && SD.ko[g] ? +SD.ko[g] : null; },
    ladder: function(k){ return ladOf(legOf(k)); },   // a leg's ladder, easiest line first (spreads and totals too)
    merges: merges, merged: merged, mergeUI: mergeUI,   // 12/28: a rushing and a receiving leg as one rush + rec leg
    risk: function(k){ var l = legOf(k); return l ? riskNow(l) : null; }};   // 12/6: the builder's risk score for a leg now ({n, why}; 2+ Some, 4+ High) - the boards' stat deck shows it
  /* ---- words ---- */
  function words(l){ var m = l.m;
    if(l.gl) return {a: l.pl, b: ''};
    if(m === 'First TD') return {a: l.pl, b: 'first TD'}; if(m === 'Anytime TD') return {a: l.pl, b: 'anytime TD'}; if(m === '2+ TD' || m === '3+ TD') return {a: l.pl, b: m};
    if(l.u || /^Under /.test(m)) return {a: l.pl, b: 'under ' + l.ln + ' ' + m.replace(/^Under /, '').toLowerCase()};
    return {a: l.pl, b: l.n + '+ ' + m.toLowerCase().replace(/\btds\b/, 'TDs')}; }
  function pnSlug(n){ return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }   // owner 11/29 10:57 PM: names open the player page
  function plain(k){ var q = String(k).split('|'); return q[0] + (q[1] && !/^(Moneyline|Spread|Total)$/.test(q[1]) ? ' ' + (/TD$/.test(q[1]) ? q[1] : q[2] + '+ ' + q[1].toLowerCase()) : ''); }
  /* ---- the sheet ---- */
  var ov = null, from = null, mode = 'slip', ask = null;
  function close(){ if(!ov) return; var mine = false; try { mine = !!(history.state && history.state.bsDr); } catch(e){} closeDom(); if(mine) try { history.back(); } catch(e){} }
  function closeDom(){ if(!ov) return; ov.remove(); ov = null; document.documentElement.classList.remove('bsdropen'); var f = from; from = null; mode = 'slip'; ask = null; if(f && f.focus) try { f.focus({preventScroll: true}); } catch(e){} }
  function shell(title, sub){ return '<div class="bsdr" role="dialog" aria-modal="true" tabindex="-1" aria-label="' + esc(title) + '"><div class="bsdrh"><h2>' + esc(title) + '</h2><small class="bsdrn">' + esc(sub || '') + '</small><button type="button" class="bsdrx" aria-label="Close">✕</button></div><div class="bsdrin"></div></div>'; }
  function mount(title, sub, opener){ var keep = ov ? from : null; if(ov){ from = null; closeDom(); }   /* one sheet taking another's place keeps its way back: the same history entry, the same opener */
    from = opener || keep || null; ov = document.createElement('div'); ov.className = 'bsdrov'; ov.innerHTML = shell(title, sub); document.body.appendChild(ov);
    document.documentElement.classList.add('bsdropen'); var have = false; try { have = !!(history.state && history.state.bsDr); } catch(e){} if(!have) try { history.pushState({bsDr: 1}, ''); } catch(e){}
    try { $('.bsdr', ov).focus({preventScroll: true}); } catch(e){} }
  function links(q){ /* the three book buttons, from the builder's own link makers */
    var out = {fd: null, dk: null, hr: null, dkAny: false, hrAny: false}; if(!q || !BK || !LK || q.bad.some(function(b){ return b.why !== 'live'; })) return out; var all = q.legs.concat(q.bad.map(function(b){ return b.l; })); if(!all.length) return out;
    var ls = all.map(function(l){ var r = bkOf(l.k, l.g) || [0, 0, 0, 0], x = {g: l.g, pl: l.pl, q: l, fd: r[0] && r[1] ? {m: r[0], s: r[1], u: 'https://sportsbook.fanduel.com/addToBetslip?marketId=' + encodeURIComponent(r[0]) + '&selectionId=' + encodeURIComponent(r[1])} : null, bks: {}, ba: {}};
      [['dk', r[2]], ['hr', r[3]]].forEach(function(b){ var v = b[1]; if(!v) return; if(v.length > 2) x.ba[b[0]] = {s: v[0], o: v[1], ln: v[2], far: v[3]}; else x.bks[b[0]] = {s: v[0], o: v[1]}; }); return lvOn(l.g) && BSLV.sub ? BSLV.sub(x, BSLV.q(l, 'nfl'), 'b') : x; });
    /* 12/28 (owner, Hard Rock grey on the Live page's slip: "at least tell me which leg is messed up. We're supposed to always be able to send
       and just adjust to the nearest leg"): this sheet still wanted every leg. Now, as on the other slips since 12/23, a book opens with the
       legs it has; say() names a leg it has no line for and every leg that goes in at another number. */
    try { var L2 = function(b){ return ls.filter(function(l){ return goes(l.g, b) && LK.pick(l, b); }); };
      out.say = function(b, nm){ var got = L2(b), lost = ls.filter(function(l){ return got.indexOf(l) < 0; }), t = ''; if(!got.length) return '';
        if(lost.length) t += ' ' + nm + ' opens with ' + got.length + ' of ' + ls.length + ' legs. Not on it: ' + lost.map(function(l){ var w = words(l.q); return (w.a + ' ' + w.b).trim(); }).join('; ') + '.';
        var sb = got.filter(function(l){ return LK.pick(l, b).sub; }); if(sb.length) t += ' ' + nm + ' uses its closest line: ' + sb.map(function(l){ var x = LK.pick(l, b), w = words(l.q), u = /^Under /.test(l.q.m);
          return (l.q.gl ? w.a + ' at ' + (l.q.m === 'Spread' && x.ln > 0 ? '+' : '') + x.ln : l.pl + ' ' + (u ? 'under ' + x.ln : x.ln + '+')) + (x.o != null ? ' (' + am(x.o) + ')' : '') + (l.q.gl ? '' : ' instead of ' + w.b) + (x.far ? ', a big change' : ''); }).join('; ') + '.';
        return t; };
      out.fd = LK.fd(ls); out.dk = LK.dk(L2('dk')); out.hr = LK.hr(L2('hr')); out.dkN = L2('dk').length; out.hrN = L2('hr').length; out.dkAny = ls.some(function(l){ return LK.pick(l, 'dk'); }); out.hrAny = ls.some(function(l){ return LK.pick(l, 'hr'); }); out.fdN = ls.filter(function(l){ return l.fd; }).length; } catch(e){}
    return out; }
  /* owner 11/29 11:23 AM: "Can this same betslip be on all pages? Tried opening on today page and I can't adjust sliders or anything" - the
     sheet draws the Parlay Builder's slip (template.html SLIP2, lifted into this sheet's CSS by slip2_css()): the two tiles, the leg rows with
     a line fader where the leg has other lines on the board, the book buttons on one line and one row of tools. Save, Copy and Clear work here;
     Sweep this slip, Post to Tailgate and Short link open the Parlay Builder with this slip and run that tool there (#do=...). */
  /* owner 12/5 11:28 PM ("I should be able to change the spread with arrows"): spreads and totals have ladders too - FanDuel's alternate lines
     for the same side of the same game (#game|Spread|team, #game|Total|OVER). Every ladder runs from the easiest line to the longest, so ‹ is
     always the safer line: a prop's lowest line first, a spread's most points first, an over's lowest total, an under's highest. */
  var LAD = null;
  function ladders(){ if(LAD || !SD) return LAD || {}; LAD = {}; var dir = {};
    var LN = {};   // each ladder's lines, by key (a total's from its own game)
    Object.keys(SD.legs).forEach(function(k){ var r = SD.legs[k], q = k.split('|'), gk; if(q.length < 3) return;
      if(r[9]){ if(q[1] !== 'Spread' && !(q[1] === 'Total' && !SD.tg)) return; gk = '#' + r[4] + '|' + q[1] + '|' + r[9].side; dir[gk] = q[1] === 'Spread' || r[9].side === 'UNDER' ? -1 : 1; }
      else { if(r[7] || /TD$/.test(q[1] || '')) return; gk = q[0] + '|' + q[1]; }
      (LAD[gk] = LAD[gk] || []).push(k); (LN[gk] = LN[gk] || {})[k] = +r[8] || 0; });
    Object.keys(SD.tg || {}).forEach(function(kg){ var r = SD.tg[kg], k = kg.slice(0, kg.lastIndexOf('@')), gk = '#' + r[4] + '|Total|' + r[9].side; dir[gk] = r[9].side === 'UNDER' ? -1 : 1;
      (LAD[gk] = LAD[gk] || []).push(k); (LN[gk] = LN[gk] || {})[k] = +r[8] || 0; });
    Object.keys(LAD).forEach(function(g){ var s = dir[g] || 1, ln = LN[g]; LAD[g].sort(function(a, b){ return s * (ln[a] - ln[b]); }); }); return LAD; }
  function ladOf(l){ if(!l || l.u || /TD$/.test(l.m)) return null; var g = l.gl ? (l.m === 'Spread' || l.m === 'Total' ? ladders()['#' + l.g + '|' + l.m + '|' + l.gl.side] : null) : ladders()[l.pl + '|' + l.m];
    if(g && l.m === RR){ var fdl = g.some(function(k){ return !SD.legs[k][14]; }); if(fdl) g = g.filter(function(k){ return k === l.k || !SD.legs[k][14] || (+SD.legs[k][8]) % 5 === 0; }); }   // 12/28: with FanDuel's own rush + rec line up, the other books' main lines a yard either side of it (142, 144) are not steps
    return g && g.length > 1 && g.indexOf(l.k) >= 0 ? g : null; }
  /* 12/28 (owner: "We need to make rushing + receiving easier to bet on"; the NBA slip's merge, sport_slip.py): a player's rushing and receiving
     yards as two legs can be one rush + rec leg. It goes to FanDuel's line when that is within five yards of the two added up, else to the
     nearest line any of the three books post - up or down, the easier of two as near; nothing within ten yards, no offer. merges(keys) -> [{k: the new leg, legs: the two, sum, p, pb}] */
  var RR = 'Rush + Rec Yards', BKN = ['FanDuel', 'DraftKings', 'Hard Rock'];
  function merges(keys){ var by = {}, out = []; if(!SD) return out;
    keys.forEach(function(k){ var l = legOf(k); if(!l || started(l.g)) return; if(l.m === 'Rushing Yards') (by[l.pl] = by[l.pl] || {}).ru = l; if(l.m === 'Receiving Yards') (by[l.pl] = by[l.pl] || {}).rc = l; });
    Object.keys(by).forEach(function(n){ var ru = by[n].ru, rc = by[n].rc; if(!ru || !rc) return; var g = ladders()[n + '|' + RR] || []; if(!g.length || g.some(function(k){ return keys.indexOf(k) >= 0; })) return;
      var sum = +ru.n + +rc.n, near = function(a){ return a.slice().sort(function(x, y){ x = legOf(x); y = legOf(y); return Math.abs(x.n - sum) - Math.abs(y.n - sum) || x.n - y.n; })[0]; },
        fd = near(g.filter(function(k){ return !SD.legs[k][14]; })), k = fd && Math.abs(legOf(fd).n - sum) <= 5 ? fd : near(g), pb = ru.p * rc.p; try { if(SM) pb = SM.joint([ru, rc]) || pb; } catch(e){}
      if(Math.abs(legOf(k).n - sum) > 10) return;   // a step of the ladder at most, as on the NBA slip: further off it is a different bet
      out.push({k: k, l: legOf(k), legs: [ru, rc], sum: sum, pb: pb}); }); return out; }
  function merged(keys, k){ var m = merges(keys).filter(function(x){ return x.k === k; })[0]; if(!m) return keys; var a = [], put1 = 0; keys.forEach(function(x){ if(x === m.legs[0].k || x === m.legs[1].k){ if(!put1){ a.push(k); put1 = 1; } } else a.push(x); }); return a; }
  function mergeUI(keys){ return merges(keys).map(function(m){ var l = m.l; return '<li class="l2 mrgh" data-gm="nfl|' + esc(l.g) + '"><i class="hm" data-hm="' + esc(l.tm) + '"></i><div class="t"><b>Merge into rush + rec ' + esc(l.n) + '+</b><small>' + esc(l.pl) + ': ' + m.legs[0].n + '+ rush and ' + m.legs[1].n + '+ rec as one leg'
      + (+l.n !== m.sum ? ', the closest line to ' + m.sum + '+ at ' + BKN[l.bsrc] : l.bsrc ? ' at ' + BKN[l.bsrc] : '') + ' · ' + pct(l.p) + ' to hit vs about ' + pct(m.pb) + ' as two</small></div><em class="o2">' + esc(am(l.o)) + '</em><button type="button" class="mrg" data-m="' + esc(m.k) + '">Merge</button></li>'; }).join(''); }
  function glNum(l){ var v = +l.ln; return l.m === 'Spread' ? (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) : String(v); }   // a spread's number with its sign, a total's as it is
  function fader(l){ var g = ladOf(l); if(!g) return ''; var i = g.indexOf(l.k);
    return '<span class="lad sl" data-k="' + esc(l.k) + '"><button type="button" data-d="-1" ' + (i <= 0 ? 'disabled' : '') + ' aria-label="easier line">‹</button><b>' + (l.gl ? esc(glNum(l)) : esc(l.n) + '+') + '</b><button type="button" data-d="1" ' + (i >= g.length - 1 ? 'disabled' : '') + ' aria-label="longer line">›</button>' + ladRange(g.map(function(x){ var y = x === l.k ? l : legOf(x, l.gl ? l.g : null); return y ? (y.gl ? glNum(y) : y.n + '+') : ''; }), i) + '</span>'; }
  /* owner 12/17 ("Can this be a fader for spreads. All the dots is confusing."): the row of dots under a line is a slider now - drag it along
     the alternate lines (left safer, right pays more); the number shows while it moves and the leg changes on letting go */
  function ladRange(labs, i){ return '<span class="ladf"><input type="range" class="ladr" min="0" max="' + (labs.length - 1) + '" step="1" value="' + i + '" data-i="' + i + '" data-ls="' + esc(labs.join('\u0001')) + '" aria-label="Alt lines: slide to change the line" aria-valuetext="' + esc(labs[i] || '') + '"><span class="ladc"><i>‹ Safer</i><i>Alt lines</i><i>Pays more ›</i></span></span>'; }
  function shift(k, d){ var l = legOf(k), g = ladOf(l); if(!g) return; var j = Math.max(0, Math.min(g.length - 1, g.indexOf(k) + d)); if(g[j] === k) return;
    var keys = get(); if(keys.indexOf(g[j]) >= 0) return;
    if(l.gl){ try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; delete gm[k]; gm[g[j]] = [l.g]; localStorage.setItem(GKEY, JSON.stringify(gm)); } catch(e){} }   // a total's key names no game: the game goes on record with it
    put(keys.map(function(x){ return x === k ? g[j] : x; })); paint(); }
  /* owner 12/17 4:15 PM ("Need to be able to make this a first TD or multiple TDs or anytime on the betslip"): a TD leg carries a row of pills -
     Anytime, First, 2+, 3+ - for the same player's other TD bets in the legs file; a tap swaps the leg, so the price, the model's chance and the
     book links follow. Same control as the boards' slip and the Parlay Builder (template.html, build_builder.py). */
  var TDSW = [['Anytime TD', 'Anytime'], ['First TD', 'First TD'], ['2+ TD', '2+ TDs'], ['3+ TD', '3+ TDs']];
  function tdSw(l, keys){ if(!l || l.gl || l.u || !TDSW.some(function(t){ return t[0] === l.m; })) return '';
    var opts = TDSW.map(function(t){ var k = l.pl + '|' + t[0] + '|1', x = k === l.k ? l : legOf(k); return x && x.o != null && x.g === l.g ? [k, t[1], x] : null; }).filter(Boolean); if(opts.length < 2) return '';
    return '<span class="tdsw" role="group" aria-label="TD bet: tap to switch">' + opts.map(function(o){ var on = o[0] === l.k;
      return '<button type="button" data-k="' + esc(l.k) + '" data-to="' + esc(o[0]) + '" aria-pressed="' + on + '"' + (!on && keys.indexOf(o[0]) >= 0 ? ' disabled title="Already on your slip"' : '') + '>' + esc(o[1]) + ' <i>' + esc(am(o[2].o)) + '</i></button>'; }).join('') + '</span>'; }
  function tdSwap(k, to){ var keys = get(); if(!to || k === to || keys.indexOf(k) < 0 || keys.indexOf(to) >= 0 || !legOf(to)) return; put(keys.map(function(x){ return x === k ? to : x; })); paint(); }
  function pct(p){ return Math.round(p * 100) + '%'; }
  function slipText(q){ return 'BetSweep slip · Week ' + W + '\n' + q.legs.map(function(l){ var w = words(l); return '• ' + w.a + (w.b ? ' ' + w.b : '') + ' (' + am(l.o) + ') — ' + (l.nm ? 'no model read (FanDuel ' + pct(l.bk) + ')' : 'model ' + pct(l.p) + ' vs book ' + pct(l.bk)); }).concat(q.bad.filter(function(b){ return b.why === 'live'; }).map(function(b){ var w = words(b.l); return '• ' + w.a + (w.b ? ' ' + w.b : '') + ' (live: price set at the sportsbook)'; })).join('\n') + (q.price ? '\nFanDuel ' + q.price + (q.same ? ' (same-game estimate)' : '') + ' · model ' + q.chance : '') + '\nbetsweep.co'; }
  function xNfl(keys){ var q = quote(keys); return q ? q.legs.concat(q.bad.filter(function(b){ return b.why === 'live'; }).map(function(b){ return b.l; })).map(function(l){ return {lv: l.lv || 0, k: l.k, n: l.pl || String(l.k).split('|')[0], l: String(l.k).split('|').slice(1).join(' '), p: l.p, o: l.o ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null}; }) : keys.map(function(k){ return {k: k, n: String(k).split('|')[0], l: String(k).split('|').slice(1).join(' '), p: 0.5}; }); }
  function saveSlip(){ var keys = get(); if(!keys.length) return null;
    if(window.BSX && BSX.keep && BSX.count && BSX.count()) return BSX.keep({w: W, nfl: xNfl(keys)});   /* a slip with another sport's legs is saved whole in the mixed list (see place()) */
    var q = quote(keys), all = saved(), o = q && q.dec ? +SM.decToAm(q.dec).replace('+', '').replace('−', '-') : null, fd = null, g = {};
    try { fd = links(q).fd; } catch(e){} try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}'); keys.forEach(function(k){ if(gm && gm[k]) g[k] = gm[k]; }); } catch(e){}
    for(var i = 0; i < all.length; i++) if(all[i] && Array.isArray(all[i].keys) && same(all[i].keys, keys)) return all[i];   /* already saved: the same slip is not written twice */
    var rec = {id: 's' + Date.now().toString(36), name: 'Slip ' + (all.length + 1) + (o != null && !isNaN(o) ? ' · ' + (o > 0 ? '+' : '') + o : ''), keys: keys.slice(), odds: isNaN(o) ? null : o, stake: 1, fd: fd || null, fair: q && q.p ? Math.round(q.p * 10000) / 10000 : null,
               px: q ? q.legs.reduce(function(m, l){ m[l.k] = {o: l.o, p: l.p}; return m; }, {}) : {}, g: g, saved: Date.now()};
    all.push(rec); var v = JSON.stringify(all); try { localStorage.setItem(SKEY, v); } catch(e){} told(SKEY, v); return rec; }
  function grp(box){ try { if(window.bsSlipGroup) bsSlipGroup($('.legs2', box)); } catch(e){} }   /* 12/29 slipgroup.py: legs of one game sit together */
  function paint(){ if(!ov || mode !== 'slip') return; var keys = get(), q = quote(keys), box = $('.bsdrin', ov), n = keys.length;
    $('.bsdrn', ov).textContent = n ? n + (n === 1 ? ' leg' : ' legs') : '';
    if(!n && window.BSX && window.BSX.count()){ box.innerHTML = '<div class="bsdr2"><div class="price"></div><ul class="legs2"></ul><div class="acts books3"><a class="fd" target="_blank" rel="noopener" href="#" aria-disabled="true">Bet on FanDuel</a><a class="fd dk" target="_blank" rel="noopener" href="#" aria-disabled="true">DraftKings</a><a class="fd hr" target="_blank" rel="noopener" href="#" aria-disabled="true">Hard Rock</a></div>' + "<label class=\"bskeep\"><input type=\"checkbox\" role=\"switch\" data-bskeep checked><span><b>Keep my legs after I bet or save</b><small class=\"k1\">On: your legs stay on the slip, on every page, until you tap Clear</small><small class=\"k0\">Off: your slip empties once you send it to a sportsbook or save it</small></span></label>" + '<p class="note"></p><div class="acts tools2"><button type="button" class="bsdrall">Clear</button></div></div>';
      try { window.BSX.paint({ul: $('.legs2', box), price: $('.price', box), bar: $('.bsdrn', ov), send: $('.books3 a.fd:not(.dk):not(.hr)', box), note: $('p.note', box), others: [$('.books3 a.dk', box), $('.books3 a.hr', box)], rerender: paint, nfl: {count: 0, legs: []}}); } catch(e){} grp(box); bsSlipKeep.paint(); return; }
    if(!n){ box.innerHTML = '<p class="bsdre">Nothing in your slip yet. Tap the price on any leg to add it - on a leg card, in a player’s sheet, on a board.</p><div class="bsdrf"><a href="/best/">Model’s Best</a><a href="/build/">Every Bet</a></div>'; return; }
    var h = '<div class="bsdr2">';
    if(q && q.price){ var bp = q.dec ? 1 / q.dec : 0, ed = (q.p - bp) * 100;
      h += '<div class="price"><div><small>' + (function(){ var b = {}; q.legs.forEach(function(l){ b[l.bsrc] = 1; }); var k = Object.keys(b); return k.length > 1 ? 'Price, mixed books' : BKN[+k[0] || 0] + ' price'; })() + '</small><b>' + esc(q.price) + '</b><span>' + (q.same ? 'same-game estimate' : n === 1 ? 'this leg' : 'legs multiplied') + '</span></div>'
         + '<div><small>Model</small><b>' + esc(q.chance) + '</b><span>to hit · fair ' + esc(SM.decToAm(1 / q.p)) + ' · edge <i class="e ' + (ed >= 0 ? 'up' : 'dn') + '">' + (ed >= 0 ? '+' : '') + ed.toFixed(1) + '</i></span></div></div>'; }
    var LVL = q ? q.bad.filter(function(b){ return b.why === 'live'; }).map(function(b){ var w = words(b.l); return w.a + ' ' + w.b + ' ' + (b.l.gl ? b.l.m : ''); }) : [];
    if(LVL.length) h += '<div class="price">' + BSLV.tiles(LVL.length) + '</div>';
    if(q && q.bad.length > LVL.length){ var dead = q.bad.filter(function(b){ return b.why !== 'live'; }), off = dead.filter(function(b){ return b.why === 'off'; }).length, gone = dead.length - off;
      h += '<p class="bsdrno" role="status">' + (off ? off + (off === 1 ? ' leg’s game has' : ' legs’ games have') + ' ended' : '') + (off && gone ? ', and ' : '') + (gone ? gone + (gone === 1 ? ' leg is' : ' legs are') + ' not on this week’s board' : '') + '. No price or link until ' + (dead.length === 1 ? 'it is' : 'they are') + ' out.<button type="button" class="bsdrclr">Take ' + (dead.length === 1 ? 'it' : 'them') + ' out</button></p>'; }
    h += '<ul class="legs2">' + keys.map(function(k){ var l = q ? legOf(k) : null, on = !!l && lvOn(l.g), dead = l ? started(l.g) && !on : !!q;
      if(!l) return '<li class="l2' + (q ? ' off' : '') + '" data-k="' + esc(k) + '"><i class="hm"></i><div class="t"><b>' + esc(plain(k)) + '</b>' + (q ? '<small>not on this week’s board</small>' : '') + '</div><button type="button" class="x" aria-label="Take ' + esc(plain(k)) + ' out">✕</button></li>';
      var w = words(l), tm = l.gl ? (l.gl.side === l.tm ? l.tm : '') : l.tm, rk = on ? {n: 0, why: ''} : riskNow(l), fd = dead || on ? '' : fader(l), gs = String(l.g).split('-'), opp = gs[0] === l.tm ? gs[1] : gs[0], e = (l.p - l.bk) * 100;
      if(fd && l.gl) w = {a: l.m === 'Spread' ? l.gl.side : (l.gl.side === 'OVER' ? 'Over' : 'Under'), b: ''};   // 12/5: "GB spread ‹ −6.5 ›", "Over total ‹ 41.5 ›"
      var what = fd ? ' ' + esc(l.m.toLowerCase().replace(/\btds\b/, 'TDs')) : (w.b ? ' ' + esc(w.b) : '');
      return '<li class="l2' + (dead ? ' off' : '') + '" data-k="' + esc(k) + '" data-gm="nfl|' + esc(l.g) + '">' + (tm ? '<i class="hm" data-hm="' + esc(tm) + '" role="img" aria-label="' + esc(tm) + '"></i>' : '<i class="hm"></i>')
        + '<div class="t"><b>' + (l.gl || !l.pl ? esc(w.a) : '<a class="pnl" href="/player/' + pnSlug(l.pl) + '/">' + esc(w.a) + '</a>') + what + (rk.n ? '<span class="rk' + (rk.n > 1 ? ' hi' : '') + '">' + (rk.n > 1 ? 'High risk' : 'Some risk') + '</span>' : '') + '</b>'
        + (fd ? '<span class="ln2">' + fd + '</span>' + ladBtn(l) : '')
        + '<small>' + (dead ? 'game over' : (l.gl ? esc((SD.gn || {})[l.g] || l.g) : esc(l.tm) + ' vs ' + esc(opp)) + (on ? ' · ' + BSLV.tag(w.a + ' ' + w.b + ' ' + (l.gl ? l.m : ''), BSLV.q && BSLV.q(l, 'nfl')) : l.nm ? ' · <b class="nmr">no model read</b> · book ' + pct(l.bk) : ' · model ' + pct(l.p) + ' vs book ' + pct(l.bk) + ' · <i class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>') + (rk.n && rk.why ? ' · <span class="wy' + (rk.n > 1 ? ' hi' : '') + '">' + esc(rk.why) + '</span>' : '')) + '</small></div>'
        + '<em class="o2"' + (on ? ' style="font-size:13px;color:var(--mute)"' : '') + '>' + (on ? 'live' : (l.bsrc ? '<i class="bsb">' + (l.bsrc === 1 ? 'DK' : 'HR') + '</i> ' : '') + esc(am(l.o))) + '</em><button type="button" class="x" aria-label="Take ' + esc(w.a + (w.b ? ' ' + w.b : '')) + ' out">✕</button>' + (dead || on ? '' : tdSw(l, keys)) + '</li>'; }).join('') + mergeUI(keys) + '</ul>';
    var L = links(q), ready = !!(BK && LK), can = !!(q && (q.price || (LVL.length && q.bad.length === LVL.length))), tot = q ? q.legs.length + LVL.length : 0;
    h += '<div class="acts books3"><a class="fd" target="_blank" rel="noopener" data-book="fd"' + (L.fd ? ' href="' + esc(L.fd) + '"' : ' href="#" aria-disabled="true"') + '>' + (can && !ready ? 'Getting the link…' : 'Bet on FanDuel') + '</a>'
       + '<a class="fd dk" target="_blank" rel="noopener" data-book="dk"' + (L.dk ? ' href="' + esc(L.dk) + '"' : ' href="#" aria-disabled="true"' + (L.dkAny ? '' : ' hidden')) + '>DraftKings</a>'
       + '<a class="fd hr" target="_blank" rel="noopener" data-book="hr"' + (L.hr ? ' href="' + esc(L.hr) + '"' : ' href="#" aria-disabled="true"' + (L.hrAny ? '' : ' hidden')) + '>Hard Rock</a></div>';
    var bsay = L.say && !(window.BSX && BSX.count && BSX.count()) ? (L.say('dk', 'DraftKings') + L.say('hr', 'Hard Rock')).trim() : ''; if(bsay) h += '<p class="bksay" role="status" style="margin:8px 0 10px;font-size:14px;line-height:1.4">' + esc(bsay) + '</p>';   /* 12/28: right under the buttons, where the missing leg is looked for */
    h += "<label class=\"bskeep\"><input type=\"checkbox\" role=\"switch\" data-bskeep checked><span><b>Keep my legs after I bet or save</b><small class=\"k1\">On: your legs stay on the slip, on every page, until you tap Clear</small><small class=\"k0\">Off: your slip empties once you send it to a sportsbook or save it</small></span></label>";
    h += '<p class="note">' + (LVL.length ? esc(BSLV.note(LVL)) : '') + (can ? (ready && !L.fd ? 'FanDuel has no link for these legs yet.' : 'Opens the book with the slip on its betslip, at its price now. Set your stake there.') + (L.fd && L.fdN < tot ? ' ' + (tot - L.fdN) + ' of the legs cannot be linked: add by hand.' : '') : (q ? '' : 'Pricing the slip…')) + '</p>';
    h += '<div class="acts tools2"><button type="button" class="save2 bsdrsave"' + (can ? '' : ' disabled') + '>Save</button><a href="/build/#do=sweep" title="A plain verdict on this slip, in Every Bet">Sweep this slip</a><a class="bsdrpost" href="/build/#do=post" title="Post this slip to BetSweep Tailgate, from Every Bet">Post to Tailgate</a>'
       + '<button type="button" class="bsdrcopy"' + (q && (q.legs.length || LVL.length) ? '' : ' disabled') + '>Copy</button><a href="/build/#do=short" title="A short betsweep.co link for this slip, made in Every Bet">Short link</a><button type="button" class="bsdrall">Clear</button></div>';
    h += '<div class="bsdrf"><a href="/build/">Open in Every Bet</a></div></div>';
    box.innerHTML = h; bsSlipKeep.paint();   /* 12/28: KEEP_HTML is drawn ticked; the reader's own choice goes on it each time the sheet is drawn */
    /* owner 12/1 2:34 PM: one betslip across every sport - the other sports' legs under the NFL ones, in the price, on the FanDuel link (sport_slip.py XJS) */
    try { var X = window.BSX; if(X && (X.count() || (q && q.price)) && $('.bsdr2 .legs2', box)){
      if(!$('.bsdr2 .price', box)) $('.bsdr2', box).insertAdjacentHTML('afterbegin', '<div class="price"></div>');
      var NL = q ? q.legs.concat(q.bad.filter(function(b){ return b.why === 'live'; }).map(function(b){ return b.l; })).map(function(l){ var r = bkOf(l.k, l.g) || [], w2 = words(l), o = {id: 'nfl|' + l.k, k: l.k, g: 'nfl|' + l.g, gl: l.gl, tm: l.tm, sp: 'nfl', p: l.p, o: l.lv || l.o == null ? null : am(l.o), n: w2.a, l: w2.b || (l.gl ? l.m.toLowerCase() : ''), ko: l.lv && lvOn(l.g) ? SD.ko[l.g] : 0}; if(r[0] && r[1]) o.fd = [String(r[0]), String(r[1])];
        [['dk', r[2]], ['hr', r[3]]].forEach(function(b){ if(b[1] && b[1][0]){ o[b[0]] = [String(b[1][0]), b[1][1] != null ? b[1][1] : null]; if(b[1].length > 2) o[b[0] + 'x'] = b[1][2]; } });   /* 12/15: DraftKings / Hard Rock (exact rung or the book's nearest line, as the NFL buttons above use) */
        return o; }) : [];
      X.paint({ul: $('.bsdr2 .legs2', box), price: $('.bsdr2 .price', box), bar: $('.bsdrn', ov), send: $('.bsdr2 .books3 a.fd:not(.dk):not(.hr)', box), note: $('.bsdr2 p.note', box), others: [$('.bsdr2 .books3 a.dk', box), $('.bsdr2 .books3 a.hr', box)], rerender: paint,
        nfl: {count: n, priced: !!(q && q.price), legs: NL, dec: q ? q.dec : null, fair: q ? q.p : null, same: q ? q.same : false, subs: 1}}); } } catch(e){}
    grp(box);
  }
  function open(opener){ mode = 'slip'; mount('Your slip', '', opener); paint(); load().then(function(){ paint(); books().then(paint); }); }
  addEventListener('bslv-ids', paint);
  window.bsDrawer = {open: open, close: close};
  /* ---- the ladder (owner 12/6 1:41 PM: "Sure let's try it and see how it works!") ----
     "Ladder it" on a player prop in a slip - this sheet's, the Parlay Builder's, a board's - turns the leg into two to four single bets up
     FanDuel's alternate lines: a safe rung, a middle one, a top one. One stake is split across them, the most on the safe rung; a slider for
     what he finishes with lights the rungs that cash and says what comes back; each rung has its own FanDuel button, and one button puts them
     all on FanDuel's betslip, to be bet as singles. The slip itself is not changed.
     The rungs are picked the way sweeper101 picks its ladders (bot_make.ladders): the reader's own line is the safe rung; each rung is a real
     step above the last - a catch, a TD pass, 25 passing yards, else 10 yards or a fifth of the line, whichever is more; the top rung is the
     longest no further out than +650; the middle one is the rung between them nearest even money. With nothing a step above the reader's
     line, that line is the top rung and the safe one is picked below it (nearest -150). The reader can pick other rungs, two to four. */
  var LGAP = {'Receptions': 1, 'Passing TDs': 1, 'Passing Yards': 25};
  function lgap(m, n){ return LGAP[m] || Math.max(10, 0.2 * (+n || 0)); }
  function lfits(m, lines){ var v = (lines || []).map(Number).filter(function(x){ return !isNaN(x); }); if(v.length < 2) return false;
    var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v); return hi - lo >= lgap(m, lo) - 1e-9; }
  var LUNIT = {'Receiving Yards': ['receiving yards', 'rec yds', 'If he finishes with ', ' receiving yards'], 'Receptions': ['catches', 'catches', 'If he finishes with ', ' catches'],
    'Rushing Yards': ['rushing yards', 'rush yds', 'If he finishes with ', ' rushing yards'], 'Rush + Rec Yards': ['rushing + receiving yards', 'rush + rec', 'If he finishes with ', ' rushing + receiving yards'],
    'Passing Yards': ['passing yards', 'pass yds', 'If he throws for ', ' yards'], 'Passing TDs': ['TD passes', 'TD passes', 'If he throws ', ' TD passes'],
    'Longest Reception': ['longest catch', 'yd catch', 'If his longest catch goes ', ' yards']};
  function lunit(m){ var lm = String(m || '').toLowerCase(); return LUNIT[m] || [lm, lm, 'If he finishes with ', ' ' + lm]; }
  function ldec(o){ o = +o; return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function lmoney(v){ var r = Math.round(Math.abs(v) * 100) / 100; return '$' + (Math.abs(r - Math.round(r)) < 0.005 ? String(Math.round(r)) : r.toFixed(2)); }
  var LSPLIT = {2: [0.6, 0.4], 3: [0.5, 0.3, 0.2], 4: [0.4, 0.3, 0.2, 0.1]}, LSTEPS = [1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 250, 500, 1000];
  function lsplit(n, total){ var w = LSPLIT[n] || [1], c = Math.round(total * 100), left = c;   /* cents, the last rung taking what rounding leaves */
    return w.map(function(x, i){ var v = i === w.length - 1 ? left : Math.round(c * x); left -= v; return v / 100; }); }
  function lstep(v, d){ var s = d > 0 ? LSTEPS.filter(function(x){ return x > v + 1e-9; })[0] : LSTEPS.filter(function(x){ return x < v - 1e-9; }).pop(); return s || v; }
  function lstakeTxt(v){ return Math.abs(v - Math.round(v)) < 0.005 ? String(Math.round(v)) : v.toFixed(2); }
  function lfdUrl(ks){ var ids = ks.map(function(k){ return bkOf(k); }).filter(function(r){ return r && r[0] && r[1]; }); if(!ids.length) return null;   /* the builder's own link formats (fdUrl) */
    if(ids.length === 1) return 'https://sportsbook.fanduel.com/addToBetslip?marketId=' + encodeURIComponent(ids[0][0]) + '&selectionId=' + encodeURIComponent(ids[0][1]);
    return 'https://sportsbook.fanduel.com/addToBetslip?' + ids.map(function(r, i){ return 'marketId[' + i + ']=' + encodeURIComponent(r[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(r[1]); }).join('&'); }
  function lnum(x){ return +x.n; }
  function lhasFd(k){ var r = bkOf(k); return !BK || !!(r && r[0] && r[1]); }
  function autoRungs(g, k){ var L = g.map(function(x){ return legOf(x); }), i0 = g.indexOf(k), j; if(i0 < 0 || !L[i0]) return [];
    var m = L[i0].m, base = i0, top = -1, gp = lgap(m, lnum(L[i0])), up = [];
    for(j = i0 + 1; j < g.length; j++) if(L[j] && lnum(L[j]) >= lnum(L[i0]) + gp - 1e-9 && L[j].o <= 650 && lhasFd(g[j])) up.push(j);
    if(up.length) top = up[up.length - 1];
    else { var dn = []; for(j = 0; j < i0; j++) if(L[j] && lnum(L[i0]) >= lnum(L[j]) + lgap(m, lnum(L[j])) - 1e-9 && lhasFd(g[j])) dn.push(j);
      if(!dn.length) return [i0];
      top = i0; base = dn.reduce(function(a, b){ return Math.abs(L[b].o + 150) < Math.abs(L[a].o + 150) ? b : a; }); gp = lgap(m, lnum(L[base])); }
    var mid = []; for(j = base + 1; j < top; j++) if(L[j] && lnum(L[j]) >= lnum(L[base]) + gp - 1e-9 && lnum(L[j]) <= lnum(L[top]) - gp + 1e-9 && lhasFd(g[j])) mid.push(j);
    var m2 = mid.filter(function(x){ return L[x].o >= -135 && L[x].o <= 180; }); if(!m2.length) m2 = mid;
    var mi = m2.length ? m2.reduce(function(a, b){ return Math.abs(L[b].o) < Math.abs(L[a].o) ? b : a; }) : -1;
    return [base].concat(mi >= 0 ? [mi] : [], [top]); }
  function lname(i, n, o){ return i === 0 ? 'Safe' : i === n - 1 ? (o >= 200 ? 'Moonshot' : 'Top') : (n === 4 && i === 2 ? 'Higher' : 'Middle'); }
  function lmax(m, L, on){ var top = lnum(L[on[on.length - 1]]), all = lnum(L[L.length - 1]);
    if(m === 'Receptions' || m === 'Passing TDs') return Math.max(top + 2, all + 1);
    return Math.ceil(Math.max(top * 1.25, top + 2 * lgap(m, top), all + lgap(m, all))); }
  function ladBtn(l){ if(!l || l.gl || l.u || /TD$/.test(l.m) || started(l.g)) return ''; var g = ladOf(l);
    if(!g || !lfits(l.m, g.map(function(x){ return +String(x).split('|')[2]; }))) return '';
    return '<button type="button" class="bsldr" data-k="' + esc(l.k) + '" aria-label="Ladder ' + esc(l.pl + ' ' + lunit(l.m)[0]) + '">🪜 Ladder it</button>'; }
  var LS = null;   /* the open ladder: {k: the slip's leg, back: opened from this sheet's slip, g: the leg's ladder (easiest first), on: the rungs chosen (indexes into g), stake, v: the slider} */
  function ladOpen(k, opener){ var back = !!(ov && mode === 'slip'); mount('Ladder it', '', opener); mode = 'ladder'; var me = LS = {k: String(k || ''), back: back, g: null, on: [], stake: 10, v: null};
    $('.bsdrin', ov).innerHTML = '<p class="bsdre">Building the ladder…</p>';
    load().then(function(){ return books(); }).then(function(){ if(LS !== me || !ov || mode !== 'ladder') return;
      var l0 = legOf(me.k); me.g = l0 && !l0.gl && !l0.u ? ladOf(l0) : null; me.on = me.g ? autoRungs(me.g, me.k) : []; ladPaint(); }); }
  function ladPaint(){ if(!ov || mode !== 'ladder' || !LS) return; var box = $('.bsdrin', ov), l0 = legOf(LS.k), g = LS.g;
    var foot = '<div class="bsdrf">' + (LS.back ? '<button type="button" class="bslbk">Back to slip</button>' : '<button type="button" class="bsdrnot">Done</button>') + '</div>';
    $('.bsdrn', ov).textContent = l0 ? l0.pl : '';
    if(!SD){ box.innerHTML = '<p class="bsdre">The week’s lines did not load. Close this and try again in a moment.</p>' + foot; return; }
    if(!l0){ box.innerHTML = '<p class="bsdre">' + esc(plain(LS.k)) + ' is not on this week’s board any more.</p>' + foot; return; }
    if(started(l0.g)){ box.innerHTML = '<p class="bsdre">' + esc(l0.pl) + '’s game has kicked off, so there is no ladder to build now.</p>' + foot; return; }
    var U = lunit(l0.m);
    if(!g || LS.on.length < 2){ box.innerHTML = '<p class="bsdre">FanDuel has no lines far enough apart on ' + esc(l0.pl) + '’s ' + esc(U[0]) + ' to build a ladder.</p>' + foot; return; }
    var L = g.map(function(x){ return legOf(x); }), on = LS.on = LS.on.slice().sort(function(a, b){ return a - b; }), n = on.length, mx = lmax(l0.m, L, on);
    if(LS.v == null){ var v = null; L.forEach(function(x){ if(x && !x.nm && x.p >= 0.5) v = lnum(x); }); LS.v = v != null ? v : Math.max(0, lnum(L[on[0]]) - 1); }   /* where the model has him: the longest line it gives 50% or better */
    LS.v = Math.max(0, Math.min(LS.v, mx));
    var ks = on.map(function(j){ return g[j]; }), all = lfdUrl(ks), nl = ks.filter(function(k){ var r = bkOf(k); return r && r[0] && r[1]; }).length;
    var h = '<p class="bslin"><b>' + esc(l0.pl) + '’s ' + esc(U[0]) + '</b> as ' + ['', '', 'two', 'three', 'four'][n] + ' bets up FanDuel’s ladder. The safe rung cashes most often; the top one pays the most.</p>';
    h += '<ol class="bslr" aria-label="The ladder, top rung first">' + on.map(function(j, i){ var x = L[j], url = lfdUrl([g[j]]);
        return '<li class="bslg" data-j="' + j + '"><span class="bslt"><small>' + lname(i, n, x.o) + '</small><b>' + esc(x.n) + '+</b><i>' + esc(U[1]) + '</i></span>'
          + '<span class="bslo"><b>' + esc(am(x.o)) + '</b><small>' + (x.nm ? 'no model read' : 'model ' + pct(x.p)) + '</small><small>FanDuel ' + pct(x.bk) + '</small></span>'
          + '<span class="bsls"><b data-ls="' + i + '"></b><small data-lw="' + i + '"></small></span>'
          + (url ? '<a class="bslfd" target="_blank" rel="noopener" href="' + esc(url) + '" aria-label="Bet ' + esc(x.n) + '+ ' + esc(U[0]) + ' on FanDuel">FanDuel</a>' : '<span class="bslfd">No link</span>') + '</li>'; }).reverse().join('') + '</ol>';
    h += '<div class="bslc"><p class="bslcl">Rungs<small>tap to pick two to four</small></p><div class="bslcs">' + L.map(function(x, j){ if(!x) return ''; var o = on.indexOf(j) >= 0, ok = lhasFd(g[j]);
        return '<button type="button" class="bslch' + (o ? ' on' : '') + '" data-j="' + j + '" aria-pressed="' + (o ? 'true' : 'false') + '"' + (!o && !ok ? ' disabled title="FanDuel has no link for this line"' : '') + '><b>' + esc(x.n) + '+</b><small>' + esc(am(x.o)) + '</small></button>'; }).join('') + '</div><p class="bslcn" role="status"></p></div>';
    h += '<div class="bslk"><span class="bslkl">Total stake<small>split ' + LSPLIT[n].map(function(x){ return Math.round(x * 100); }).join(' / ') + ', the most on the safe rung</small></span><span class="f"><button type="button" class="bslkd" data-d="-1" aria-label="Less">−</button><i>$</i><input type="text" inputmode="decimal" autocomplete="off" maxlength="7" class="bslst" value="' + lstakeTxt(LS.stake) + '" aria-label="Total stake in dollars"><button type="button" class="bslkd" data-d="1" aria-label="More">+</button></span></div>';
    h += '<div class="bslv"><label for="bsldv">' + esc(U[2]) + '<b class="bslvn">' + LS.v + '</b>' + esc(U[3]) + '</label><input type="range" id="bsldv" class="bsldv" min="0" max="' + mx + '" step="1" value="' + LS.v + '">'
       + '<div class="bslsc" aria-hidden="true">' + on.map(function(j){ return '<span style="left:' + (100 * lnum(L[j]) / mx).toFixed(2) + '%">' + esc(L[j].n) + '</span>'; }).join('') + '</div><p class="bslres" role="status"></p></div>';
    h += '<p class="bslm"></p><div class="bsdra"><a class="bslall" target="_blank" rel="noopener"' + (all ? ' href="' + esc(all) + '"' : ' href="#" aria-disabled="true"') + '>' + (nl > 1 ? 'Open all ' + nl + ' on FanDuel' : nl === 1 ? 'Open it on FanDuel' : 'No FanDuel link') + '</a></div>'
       + '<p class="bsdrsub">Each rung is its own bet: on FanDuel’s betslip, put the stakes in the singles, not the parlay.' + (BK && nl < n ? ' ' + (n - nl) + ' of the rungs ' + (n - nl === 1 ? 'has' : 'have') + ' no FanDuel link: add ' + (n - nl === 1 ? 'it' : 'them') + ' by hand.' : '') + ' Your slip stays as it is.</p>'
       + '<div class="bsdrf"><button type="button" class="bslcp">Copy ladder</button>' + (LS.back ? '<button type="button" class="bslbk">Back to slip</button>' : '<button type="button" class="bsdrnot">Done</button>') + '</div>';
    box.innerHTML = h; ladNums(); }
  function ladNums(){ if(!ov || mode !== 'ladder' || !LS || !LS.g || LS.on.length < 2) return; var g = LS.g, on = LS.on, n = on.length, st = lsplit(n, LS.stake), back = 0, hit = 0, tot = 0, avg = 0, nm = false;
    on.forEach(function(j, i){ var x = legOf(g[j]); if(!x) return; var d = ldec(x.o), s = st[i], c = LS.v >= lnum(x), b = $('[data-ls="' + i + '"]', ov), w = $('[data-lw="' + i + '"]', ov), li = $('.bslg[data-j="' + j + '"]', ov);
      tot += s; if(c){ back += s * d; hit++; } if(x.nm) nm = true; else avg += s * (x.p * d - 1);
      if(b) b.textContent = lmoney(s); if(w) w.textContent = 'wins ' + lmoney(s * (d - 1)); if(li){ li.classList.toggle('hit', c); li.classList.toggle('miss', !c); } });
    var vn = $('.bslvn', ov), res = $('.bslres', ov), mm = $('.bslm', ov), net = back - tot, lo = legOf(g[on[0]]), hi = legOf(g[on[n - 1]]);
    if(vn) vn.textContent = LS.v;
    if(res) res.innerHTML = !hit ? 'No rung cashes: the ' + esc(lmoney(tot)) + ' is lost.'
      : (hit === n ? (n === 2 ? 'Both rungs cash' : 'All ' + n + ' rungs cash') : hit + ' of ' + n + ' rungs cash' + (hit === 1 ? 'es' : '')) + ': ' + esc(lmoney(back)) + ' back on ' + esc(lmoney(tot)) + ', <b class="' + (net >= 0 ? 'up' : 'dn') + '">' + (net >= 0 ? 'up ' : 'down ') + esc(lmoney(net)) + '</b>.';
    if(mm) mm.textContent = nm || !lo || !hi ? 'The model has no read on some of these lines.' : 'Model: the safe rung cashes ' + pct(lo.p) + ' of the time and ' + (n === 2 ? 'both rungs ' : 'all ' + ['', '', 'two', 'three', 'four'][n] + ' ') + pct(hi.p) + '. Played many times, ' + lmoney(tot) + ' on this ladder ' + (Math.abs(avg) < 0.005 ? 'about breaks even.' : avg > 0 ? 'averages a profit of ' + lmoney(avg) + '.' : 'averages a loss of ' + lmoney(avg) + ': FanDuel’s prices carry its cut.'); }
  function ladPick(j){ var i = LS.on.indexOf(j), cn = $('.bslcn', ov);
    if(i >= 0){ if(LS.on.length <= 2){ if(cn) cn.textContent = 'A ladder needs two rungs at least.'; return; } LS.on.splice(i, 1); }
    else { if(LS.on.length >= 4){ if(cn) cn.textContent = 'Four rungs at most: take one off first.'; return; } LS.on.push(j); }
    var bx = $('.bsdrin', ov), sc = bx ? bx.scrollTop : 0; ladPaint(); bx = $('.bsdrin', ov); if(bx) bx.scrollTop = sc; }
  function ladText(){ var g = LS.g, on = LS.on, n = on.length, st = lsplit(n, LS.stake), L = on.map(function(j){ return legOf(g[j]); }), U = lunit(L[0].m);
    return 'BetSweep ladder · Week ' + W + '\n' + L[0].pl + '’s ' + U[0] + ', ' + n + ' singles\n' + L.map(function(x, i){ return '• ' + x.n + '+ at ' + am(x.o) + ': ' + lmoney(st[i]) + ' to win ' + lmoney(st[i] * (ldec(x.o) - 1)); }).reverse().join('\n')
      + (L.some(function(x){ return x.nm; }) ? '' : '\nModel: safe rung ' + pct(L[0].p) + ', ' + (n === 2 ? 'both ' : 'all ' + ['', '', 'two', 'three', 'four'][n] + ' ') + pct(L[n - 1].p)) + '\nbetsweep.co'; }
  window.bsLadder = {open: function(k, opener){ ladOpen(k, opener || null); }, fits: lfits, gap: lgap};
  /* ---- "Did you place it?" ---- */
  function went(){ try { var w = JSON.parse(sessionStorage.getItem('bs_went') || 'null'); return w && w.w === W && Array.isArray(w.keys) ? w : null; } catch(e){ return null; } }
  function setWent(w){ try { if(w) sessionStorage.setItem('bs_went', JSON.stringify(w)); else sessionStorage.removeItem('bs_went'); } catch(e){} }
  function leave(book, t0){ var keys = get(); if(!keys.length){ if(window.bsSlipKeep) bsSlipKeep.book(); return; } var q = quote(keys), o = q && q.dec ? +SM.decToAm(q.dec).replace('+', '') : null;
    var fd = null; try { fd = links(q).fd; } catch(e){}
    setWent({w: W, t: t0 || Date.now(), keys: keys, book: book || 'fd', odds: o, same: !!(q && q.same), fair: q && q.p ? Math.round(q.p * 10000) / 10000 : null, fd: fd,
             px: q ? q.legs.reduce(function(m, l){ m[l.k] = {o: l.o, p: l.p}; return m; }, {}) : {}});
    /* 12/28 (autosave.py): the tap saves the slip; the question below waits for "Add my bet" on the card that says so */
    if(window.bsAutoSave){ var wa = went(), id = wa && window.bsAutoSave.own(wa.t, function(){ return record(wa, wa.odds, 0, false); }, {fd: 'fanduel', dk: 'draftkings', hr: 'hardrock'}[book || 'fd']); if(id){ wa.auto = id; var lo = window.bsAutoSave.odds(id); if(lo) wa.odds = lo.o; setWent(wa); window.bsAutoSave.repaint(); } }
    /* 12/19: the "clear after I bet" switch - the slip empties now; its legs (and the other sports' list) ride along in the question */
    if(window.bsSlipKeep) bsSlipKeep.book(function(){ var w = went(); if(w){ w.cl = 1; try { w.xs = localStorage.getItem('bs_xslip'); w.gm = localStorage.getItem(GKEY); } catch(e){} setWent(w); } }); }
  function saved(){ try { var a = JSON.parse(localStorage.getItem(SKEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function same(a, b){ if(a.length !== b.length) return false; var m = {}; a.forEach(function(k){ m[k] = 1; }); return b.every(function(k){ return m[k]; }); }
  /* 12/28: "Add my bet" on the saved card: true asks whether there is a slip to add it to */
  window.bsAskBet = function(can){ var w = went(), ok = !!(w && w.auto && window.bsAutoSave.has(w.auto)); if(can === true || !ok) return ok; askPlaced(true); return true; };
  function askPlaced(now){ var w = went(); if(!w || (!now && (w.asked || w.auto)) || (ov && mode !== 'slip')) return; var age = Date.now() - w.t; if((!now && age < 2500) || age > 2 * 3600e3) return;
    if(!now && !w.cl && !same(get(), w.keys)){ setWent(null); return; }   /* w.cl: the switch emptied it on the way out (leave) - the question still stands */   /* the slip has changed since: the question no longer has an answer */
    /* the slip's own sheet is usually still open - the book button is in it - and the question takes its place */
    w.asked = 1; setWent(w); if(window.BSX && BSX.count && BSX.count()) w.odds = null;   /* our estimate covers the NFL legs only: with another sport's legs on the slip no price is offered */
    var ln = w.auto ? window.bsAutoSave.legs(w.auto) : w.keys.length; mount(w.auto ? 'Add my bet' : 'Did you place it?', ln + (ln === 1 ? ' leg' : ' legs'), null); mode = 'ask'; ask = w;
    var neg = w.odds != null && w.odds < 0, BN = {fd: 'FanDuel', dk: 'DraftKings', hr: 'Hard Rock'}[w.book] || 'the book';
    $('.bsdrin', ov).innerHTML = '<p class="bsdre">' + (w.odds != null ? 'Our price for it was ' + (w.same ? 'about ' : '') + esc(am(w.odds)) + '. ' : '') + (w.auto ? 'Type what ' + esc(BN) + ' gave you and what you bet. Your slip is already saved,' : 'Type what ' + esc(BN) + ' gave you and it is saved at that price,') + ' tracked on Games and graded on My BetSweep.</p>'
      + '<div class="bsdrp"><label>The price you got<span class="f"><button type="button" class="bsdrsg" data-s="' + (neg ? '-' : '+') + '" aria-label="' + (neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus') + '">' + (neg ? '−' : '+') + '</button><input type="text" inputmode="numeric" autocomplete="off" maxlength="6" class="bsdrpo" value="' + (w.odds != null ? Math.abs(w.odds) : '') + '" aria-label="The price you got"></span></label>'
      + '<label>Your bet<span class="f"><i>$</i><input type="text" inputmode="decimal" autocomplete="off" maxlength="7" class="bsdrpw" placeholder="optional" aria-label="Your bet in dollars"></span></label></div>'
      + '<div class="bsdrf"><button type="button" class="go bsdryes">' + (w.auto ? 'Save my bet' : 'Yes, track it') + '</button><button type="button" class="bsdrnot">Not yet</button></div>' + (window.bsSlipKeep && bsSlipKeep.held() ? '<div class="bsdrf"><button type="button" class="bsdrback">Put the legs back in my slip</button></div>' : '')
      /* owner 12/19 ("importing needs to be ... more obvious"): a slip changed at the book is brought in from its screenshot (slipimport.py) */
      + (w.book === 'fd' ? '<p class="bsdre" style="margin-top:10px">Changed it on FanDuel? <a href="/me/#import">Add the screenshot instead</a></p>' : ''); }
  function named(n, o){ return String(n || 'Slip').replace(/ \u00b7 [+-]\d+$/, '') + (o != null ? ' \u00b7 ' + (o > 0 ? '+' : '') + o : ''); }
  function priced(r, odds, wg){ if(odds != null){ r.odds = odds; r.name = named(r.name, odds); } r.placed = Date.now(); if(wg > 0){ r.wager = Math.round(wg * 100) / 100; if(r.keys) r.stake = r.wager; } }
  /* the slip that went to the book, written to the saved slips: the week's list, or the mixed list when it also holds another sport's legs */
  function record(w, odds, wg, placed){
    if(window.BSX && BSX.keep && BSX.count && BSX.count()) return BSX.keep({placed: placed ? 1 : 0, odds: null, wager: null, w: W, nfl: xNfl(w.keys)});   /* only a typed price is kept there: our estimate covers the NFL legs only */
    var all = saved(), g = {}; try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}'); w.keys.forEach(function(k){ if(gm && gm[k]) g[k] = gm[k]; }); } catch(e){}
    var rec = {id: 'p' + Date.now().toString(36), name: named('Slip ' + (all.length + 1), odds), keys: w.keys.slice(), odds: odds, stake: 1, fd: w.fd || null, fair: w.fair, px: w.px || {}, g: g, saved: Date.now()};   /* which book it went to is not written down: this list goes to the account when signed in, and that would be a new kind of fact in it */
    /* the dollars typed: `stake` is what the Live page reads ("$10.00 wins ..."), `wager` what My BetSweep reads first (a stake of exactly 1 is the builder's placeholder there) */
    if(placed) rec.placed = Date.now(); if(wg > 0){ rec.stake = Math.round(wg * 100) / 100; rec.wager = rec.stake; }
    all.push(rec); var v = JSON.stringify(all); try { localStorage.setItem(SKEY, v); } catch(e){ return null; } told(SKEY, v); return rec; }
  function place(){ if(!ask || !ov) return; var sg = $('.bsdrsg', ov).getAttribute('data-s'), n = parseInt(String($('.bsdrpo', ov).value).replace(/[^0-9]/g, ''), 10), wg = parseFloat(String($('.bsdrpw', ov).value).replace(/[^0-9.]/g, ''));
    var odds = n >= 100 ? (sg === '-' ? -n : n) : (ask.odds != null ? ask.odds : null);   /* American odds are 100 or more either way; anything else keeps our estimate */
    if(ask.cl && !ask.auto){ try { if(ask.xs) localStorage.setItem('bs_xslip', ask.xs); if(ask.gm) localStorage.setItem(GKEY, ask.gm); } catch(e){} }   /* the switch emptied the slip at the book: the record is made from what went */
    /* 12/1: the slip also holds legs from another sport - it is one bet, so it is saved whole in the mixed list (sport_slip.XJS keep), which My BetSweep
       grades leg by leg; the NFL week list would grade its NFL legs alone and call the slip won. Only a typed price is kept: our estimate covers the NFL legs only. */
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){ var nl = xNfl(ask.keys);
      var xo = n >= 100 ? (sg === '-' ? -n : n) : null, xr = ask.auto && window.bsAutoSave ? window.bsAutoSave.edit(ask.auto, function(r){ priced(r, xo, wg); }) : null;
      if(!xr) xr = BSX.keep({placed: 1, odds: n >= 100 ? (sg === '-' ? -n : n) : null, wager: wg > 0 ? wg : null, w: W, nfl: nl});
      if(xr){ setWent(null); ask = null; mode = 'done';   /* 12/19: the slip stays (owner: "the picks never go away unless they're cleared") - unless the switch is on, and then the save itself empties it (bsSlipKeep) */
        $('.bsdr h2', ov).textContent = 'Tracking it'; $('.bsdrn', ov).textContent = '';
        $('.bsdrin', ov).innerHTML = '<p class="bsdrok"><i aria-hidden="true">✓</i><span>Saved as <b>' + esc(xr.name) + '</b>' + (xr.wager ? ', $' + xr.wager.toFixed(2) + ' on it' : '') + '. It has legs from more than one sport, so My BetSweep grades it leg by leg under Other sports and mixed slips.</span></p><div class="bsdrf bsdrsoc"><a class="go" href="/social/#postx=' + encodeURIComponent(xr.id) + '">Step 2: post it to Tailgate</a></div><div class="bsdrf"><a href="/me/#xslips">My BetSweep</a><button type="button" class="bsdrnot">Done</button></div>'; return; } }
    var rec = ask.auto && window.bsAutoSave ? window.bsAutoSave.edit(ask.auto, function(r){ priced(r, odds, wg); }) : null;   /* 12/28: the tap saved it already - the price and the bet go on that record */
    if(!rec) rec = record(ask, odds, wg, true);
    setWent(null); ask = null; mode = 'done';
    $('.bsdr h2', ov).textContent = 'Tracking it'; $('.bsdrn', ov).textContent = '';
    /* owner 12/5 11:38 PM ("Should be able to post to social from here"): the placed slip goes up from here - the Social page opens its post form
       for this saved slip (#post=<id>, social.py SAVED_JS), with the price typed here */
    $('.bsdrin', ov).innerHTML = '<p class="bsdrok"><i aria-hidden="true">✓</i><span>Saved as <b>' + esc(rec.name) + '</b>' + (rec.wager ? ', $' + rec.wager.toFixed(2) + ' on it' : '') + '. Games follows it leg by leg; My BetSweep grades it from the box score.</span></p><div class="bsdrf bsdrsoc"><a class="go" href="/social/#post=' + encodeURIComponent(rec.id) + '">Step 2: post it to Tailgate</a></div><div class="bsdrf"><a href="/live/">See it on Games</a><a href="/me/">My BetSweep</a><button type="button" class="bsdrnot">Done</button></div>'; }
  /* ---- taps ---- */
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t || !t.closest) return; var plainTap = !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey);
    if(ov){
      if(t === ov || t.closest('.bsdrx') || t.closest('.bsdrnot')){ ev.preventDefault(); close(); return; }
      if(mode === 'ladder' && LS){
        var lch = t.closest('.bslch'); if(lch){ if(!lch.disabled) ladPick(+lch.getAttribute('data-j')); return; }
        var lkd = t.closest('.bslkd'); if(lkd){ LS.stake = lstep(LS.stake, +lkd.getAttribute('data-d')); var lsi = $('.bslst', ov); if(lsi) lsi.value = lstakeTxt(LS.stake); ladNums(); return; }
        if(t.closest('.bslbk')){ open(null); return; }
        var lcp = t.closest('.bslcp'); if(lcp){ var ltx = ladText(), ldn = function(ok){ lcp.textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function(){ if(lcp.isConnected) lcp.textContent = 'Copy ladder'; }, 1800); };
          if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(ltx).then(function(){ ldn(true); }, function(){ ldn(false); }); else ldn(false); return; } }
      var ldb = t.closest('.bsdr2 button.bsldr'); if(ldb){ ladOpen(ldb.getAttribute('data-k'), null); return; }   /* the ladder takes the slip's place in this sheet; "Back to slip" brings it back */
      var rm = t.closest('.bsdr2 li.l2 button.x'); if(rm){ var k = rm.closest('li').getAttribute('data-k'); put(get().filter(function(x){ return x !== k; })); paint(); return; }
      var lb = t.closest('.bsdr2 .lad button'); if(lb){ if(!lb.disabled) shift(lb.closest('.lad').getAttribute('data-k'), +lb.getAttribute('data-d')); return; }
      var mg = t.closest('.bsdr2 .mrg[data-m]'); if(mg){ put(merged(get(), mg.getAttribute('data-m'))); paint(); return; }
      var tb = t.closest('.bsdr2 .tdsw button'); if(tb){ if(!tb.disabled && tb.getAttribute('aria-pressed') !== 'true') tdSwap(tb.getAttribute('data-k'), tb.getAttribute('data-to')); return; }
      var sv = t.closest('.bsdrsave'); if(sv){ if(sv.disabled) return; var rec = saveSlip(); if(rec){ try{document.dispatchEvent(new CustomEvent('bs-said',{detail:{k:'saved'}}))}catch(e){} }   /* 12/23 slipsaid.py: the "Bet saved" pill */ if(rec && window.bsSlipKeep) bsSlipKeep.done(); sv.textContent = rec ? 'Saved ✓' : 'Save'; if(rec) setTimeout(function(){ if(sv.isConnected) sv.textContent = 'Save'; }, 1800); return; }
      var cp = t.closest('.bsdrcopy'); if(cp){ var qq = quote(get()); if(!qq || !qq.legs.length) return; var txt = slipText(qq), dn = function(ok){ cp.textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function(){ if(cp.isConnected) cp.textContent = 'Copy'; }, 1800); };
        if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function(){ dn(true); }, function(){ dn(false); }); else dn(false); return; }
      if(t.closest('.bsdrclr')){ var q = quote(get()); if(q) put(get().filter(function(x){ return !q.bad.some(function(b){ return b.k === x && b.why !== 'live'; }); })); paint(); return; }
      if(t.closest('.bsdrall')){ try { if(window.BSX) window.BSX.clear(); } catch(e){} put([]); try { localStorage.removeItem(GKEY); } catch(e){} paint(); return; }
      var sg = t.closest('.bsdrsg'); if(sg){ var neg = sg.getAttribute('data-s') !== '-'; sg.setAttribute('data-s', neg ? '-' : '+'); sg.textContent = neg ? '−' : '+'; sg.setAttribute('aria-label', neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus'); return; }
      if(t.closest('.bsdrback')){ close(); if(window.bsSlipKeep) bsSlipKeep.back(); return; }
      if(t.closest('.bsdryes')){ place(); return; }
      var bk = t.closest('.bsdr2 .books3 a[href]'); if(bk && bk.getAttribute('aria-disabled') !== 'true'){ leave(bk.getAttribute('data-book')); return; }   /* the link itself opens the book in a new tab */
      var out = t.closest('.bsdr a[href]'); if(out && plainTap && out.target !== '_blank'){ ev.preventDefault();
        var here = false; try { var ou = new URL(out.href, location.href); here = ou.pathname === location.pathname && !ou.search; } catch(e){}
        if(here && !out.hash){ close(); return; }
        if(here){ closeDom(); location.hash = out.hash; return; }   /* the builder's own #do= tools, on the builder */   /* "Open in the Parlay Builder", on the Parlay Builder: its own slip is right under the sheet */
        var mine = false; try { mine = !!(history.state && history.state.bsDr); } catch(e){} closeDom(); if(mine) location.replace(out.href); else location.href = out.href; return; }   /* a page takes the sheet's history entry */
      return; }
    /* the bars: the home pages' own (its "Open betslip" is a link to the builder for a browser without scripts) and this file's */
    var hb = t.closest('#hsbar a[href="/build/"]'); if(hb && plainTap){ ev.preventDefault(); open(hb); return; }
    /* Ask BetSweep's own "Open betslip (2)" under an answer: the same sheet, the menu put away - except on the builder, where the slip is the page's */
    var ab = t.closest('.navask a.naslip'); if(ab && plainTap && location.pathname.indexOf('/build') !== 0){ ev.preventDefault(); var nv = document.getElementById('sitenav'); if(nv) nv.classList.remove('open'); open(ab); return; }
    var mb = t.closest('.bsdbar button'); if(mb){ open(mb); return; }
    /* "Ladder it" on the Parlay Builder's slip or a board's: the ladder opens over the page */
    var lbo = t.closest('button.bsldr'); if(lbo){ ev.preventDefault(); ladOpen(lbo.getAttribute('data-k'), lbo); return; }
    /* a book button on the Parlay Builder's slip or a board's: remembered, so the question can be asked on the way back */
    var sb = t.closest('#sendfd, #senddk, #sendhr, #bslipSend, #bslipDK, #bslipHR, #slip .ezbk a, .ezbar a.ezgo'); if(sb && sb.getAttribute('aria-disabled') !== 'true' && !sb.classList.contains('off') && sb.getAttribute('href') && sb.getAttribute('href').charAt(0) !== '#' && !sb.getAttribute('data-whole')){   /* data-whole (12/1): that tap opens the whole slip in the builder, it does not go to the book */ var id = sb.id || ('x' + (sb.classList.contains('dk') ? 'dk' : sb.classList.contains('hr') ? 'hr' : 'fd')), t0 = Date.now(); load().then(function(){ leave(/dk$/i.test(id) ? 'dk' : /hr$/i.test(id) ? 'hr' : 'fd', t0); back(); }); }   /* the legs file may arrive only once the reader is back from the book: the tap's own time is kept, and the question is put then */
  });
  /* the ladder's slider and its typed stake: the numbers follow without drawing the sheet again (a drag keeps its hold) */
  document.addEventListener('input', function(e){ var t = e.target; if(!ov || mode !== 'ladder' || !LS || !t || !t.classList) return;
    if(t.classList.contains('bsldv')){ LS.v = +t.value; ladNums(); return; }
    if(t.classList.contains('bslst')){ var v = parseFloat(String(t.value).replace(/[^0-9.]/g, '')); if(v >= 1 && v <= 10000){ LS.stake = Math.round(v * 100) / 100; ladNums(); } } });
  /* 12/17: the alt-line slider - the line shows while it moves, the leg changes on letting go (a line already in the slip: back it goes) */
  document.addEventListener('input', function(e){ var r = e.target; if(!r || !r.matches || !r.matches('.bsdr2 .lad input.ladr')) return; var ls = (r.getAttribute('data-ls') || '').split('\u0001'), v = ls[+r.value] || '', b = r.closest('.lad').querySelector(':scope > b'); if(b && v) b.textContent = v; r.setAttribute('aria-valuetext', v); });
  document.addEventListener('change', function(e){ var r = e.target; if(!r || !r.matches || !r.matches('.bsdr2 .lad input.ladr')) return; var i0 = +r.getAttribute('data-i'), d = +r.value - i0; if(d) shift(r.closest('.lad').getAttribute('data-k'), d);
    if(r.isConnected){ r.value = i0; r.dispatchEvent(new Event('input', {bubbles: true})); } });
  document.addEventListener('change', function(e){ var t = e.target; if(ov && mode === 'ladder' && LS && t && t.classList && t.classList.contains('bslst')) t.value = lstakeTxt(LS.stake); });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  document.addEventListener('keydown', function(e){ if(ov && e.key === 'Escape'){ e.preventDefault(); close(); } });
  window.addEventListener('storage', function(e){ if(!e.key || e.key === KEY || e.key === 'bs_xslip' || e.key === 'bs_xnfl'){ paint(); bar(); } });   /* 12/19: another sport's legs too - the bar counts them */
  document.addEventListener('bs-risk', function(){ if(ov && mode === 'slip') paint(); });   /* the live list has news (risk.js): the tags follow */
  function back(){ if(document.visibilityState && document.visibilityState !== 'visible') return; if(went()) load().then(function(){ setTimeout(askPlaced, 350); }); }
  document.addEventListener('visibilitychange', back); window.addEventListener('pageshow', back); window.addEventListener('focus', back);
  /* ---- the bar, on a page that has no slip of its own ---- */
  /* 12/5 (owner 11:00 PM: "The same betslip should be on every single page across all sports across the whole site"): every page with no slip
     of its own gets the bar once the slip holds a leg - My BetSweep, Social, Live, Messages, the guides, the watchlist - not only the pages in
     BARS. The promo studio (the owner's tool) is the one page left out. */
  var NOBAR = ['/studio/'];
  var mini = null, wantsBar = !document.getElementById('hsbar') && !document.getElementById('bslipbar') && !document.querySelector('.slipwrap:not([data-desk])') && !NOBAR.some(function(p){ return location.pathname.indexOf(p) === 0; });
  function bar(){ if(!wantsBar) return; var s = get(), xn = 0; try { xn = window.BSX ? window.BSX.count() : 0; } catch(e){}
    if(!mini){ if(!s.length && !xn) return; mini = document.createElement('div'); mini.className = 'bsdbar'; mini.id = 'bsdbar'; mini.innerHTML = '<span class="t"><b></b><small hidden></small></span><button type="button">Open betslip</button>'; document.body.appendChild(mini); }
    var q = s.length ? quote(s) : null, c = s.length + (s.length === 1 ? ' leg' : ' legs');
    mini.classList.toggle('on', s.length + xn > 0); $('b', mini).textContent = q && q.price ? c + ' · ' + q.price : c + ' in your slip'; var sm = $('small', mini); sm.textContent = q && q.price ? q.chance + ' to hit' : ''; sm.hidden = !(q && q.price);
    if(xn){ var all = s.length + xn; $('b', mini).textContent = all + (all === 1 ? ' leg' : ' legs') + ' in your slip'; sm.textContent = s.length ? s.length + ' NFL · ' + xn + ' from other sports' : (function(){ var c = {}, o = []; try { window.BSX.legs().forEach(function(l){ var t = String(l.sp || '').toUpperCase(); if(t && !c[t]){ c[t] = 1; o.push(t); } }); } catch(e){} return o.length && o.length <= 3 ? o.join(' · ') : 'other sports'; })(); sm.hidden = false; }   /* 12/1: one slip across every sport */
    if(s.length && !SD) load().then(function(){ if(SD) bar(); }); }
  bar();
  /* a home page's bar was painted before this script arrived: give it the numbers now. (Only where there is such a bar: the builder and
     the boards price their own slips from their own data, and the legs file is not fetched for them - tests/slip_bar.py counts.) */
  try { if(window.BSX && window.BSX.count() && window.bsSlipPaint) window.bsSlipPaint(); } catch(e){}
  if(get().length && document.getElementById('hsbar')) load().then(function(){ if(SD && window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} });
  back();
})();

(function(){
  var V = window.BSLV; if(!V || V.px) return;
  var URL_ = 'https://fuwiqijgkgbzvnfnsans.supabase.co/functions/v1/live-odds', EV = null, GM = {}, IDX = {}, ASK = {}, SIG = '', every = 60, due = 0, busy = false, off = 0, B = ['FD', 'DK', 'HR'], BN = ['FanDuel', 'DraftKings', 'Hard Rock'];
  /* the site's home is not always the feed's home, and a soccer board prints a player's short name */
  function key(Q, M){ var i = Q.indexOf('>'), g = Q.slice(0, i), s = Q.slice(i + 1), e = (EV || M || {})[g]; if(!e) return null;
    s = s.replace(/^(ml|dc)\|@(.+)$/, function(_, a, t){ return a + '|' + (t === e[2] ? 'h' : t === e[3] ? 'a' : '?'); });
    if(e[1]) s = s.replace(/^(ml|sp|dc)\|([ha])(?=\||$)/, function(_, a, t){ return a + '|' + (t === 'h' ? 'a' : 'h'); });
    var G = GM[e[0]]; if(G && !G.p[s]){ var p = s.split('|'); if(p.length === 3 && !/^(sp|tot)$/.test(p[0])){ var I = IDX[e[0]] || (IDX[e[0]] = {}), c = p[0] + '|' + p[1]; if(I[c] === undefined){ var w = p[1].split(' '), hit = {}; Object.keys(G.p).forEach(function(x){ var y = x.split('|'); if(y.length === 3 && y[0] === p[0]){ var n = y[1].split(' '); if(w.every(function(u){ return n.indexOf(u) >= 0; })) hit[y[1]] = 1; } }); hit = Object.keys(hit); I[c] = hit.length === 1 ? hit[0] : ''; } if(I[c]) s = p[0] + '|' + I[c] + '|' + p[2]; } }
    return {e: e[0], s: s}; }
  function am(o){ return (o > 0 ? '+' : '\u2212') + Math.abs(o); }
  function old(G){ return Date.now() - G.at - off > 12 * 60e3; }
  /* -> {r: [fd, dk, hr], at} | {none: 1} the books have the game up but not this bet | null no live prices for it yet */
  function px(Q){ if(!Q) return null; var k = key(Q), G = k && GM[k.e]; if(!G || old(G) || !G.n) return null; var r = G.p[k.s]; return r ? {r: r, at: G.at} : {none: 1, at: G.at}; }
  /* the ids of a bet at each book now -> {id: [[market, selection], id, id], p: prices, gone: this book still prices the player's bet, but not at this number} | null */
  function ids(Q){ if(!Q) return null; var k = key(Q), G = k && GM[k.e]; if(!G || old(G) || !G.n) return null; var I = (G.ids || {})[k.s] || [0, 0, 0], r = G.p[k.s] || [0, 0, 0], a = k.s.split('|'), gone = [0, 0, 0];
    if(a.length === 3 && !/^(sp|tot)$/.test(a[0]) && a[2].charAt(0) !== 'u'){ var pre = a[0] + '|' + a[1] + '|', any = [0, 0, 0]; Object.keys(G.p).forEach(function(x){ if(x.indexOf(pre) === 0) G.p[x].forEach(function(o, i){ if(o) any[i] = 1; }); }); gone = any.map(function(y, i){ return y && !r[i]; }); }
    return {id: I, p: r, gone: gone}; }
  function best(r){ var o = 0; r.forEach(function(x){ if(x && (!o || (x > 0 ? x / 100 : 100 / -x) > (o > 0 ? o / 100 : 100 / -o))) o = x; }); return o; }
  function ago(t){ var m = Math.floor((Date.now() - t - off) / 60e3); return m < 1 ? 'just now' : m + ' min ago'; }
  function say(x, t){ return x && x.r ? x.r.map(function(o, i){ return o ? '<span class="lvo" title="' + BN[i] + '">' + B[i] + ' ' + am(o) + '</span>' : ''; }).filter(Boolean).join(' · ') + ' · ' + ago(x.at) : x ? 'no live price posted for this right now' : 'price set at the sportsbook' + (V.moves(t) ? ' · the number may have moved' : ''); }
  function A(s){ return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }
  /* for the "Bet it live" sheet. nums: every number a book prices now for the player's bet Q is about ("20+" kept as 20, unders left out).
     lines: the game's winner, spread and total as the site's own home and away -> {h, a, p: {'ml|h': prices, 'sp|h|-3.5': ..}} | null */
  function nums(Q){ var k = key(Q), g = k && GM[k.e]; if(!g || old(g) || !g.n) return []; var pre = k.s.slice(0, k.s.lastIndexOf('|') + 1), o = []; Object.keys(g.p).forEach(function(x){ if(x.indexOf(pre) === 0 && /^\d+$/.test(x.slice(pre.length))) o.push(+x.slice(pre.length)); }); return o.sort(function(a, b){ return a - b; }); }
  function lines(g){ var e = EV && EV[g], M = e && GM[e[0]]; if(!M || old(M) || !M.n) return null; var o = {h: e[2], a: e[3], p: {}}; Object.keys(M.p).forEach(function(k){ if(/^(ml|sp|tot)\|/.test(k)) o.p[e[1] ? k.replace(/^(ml|sp)\|([ha])(?=\||$)/, function(_, m, t){ return m + '|' + (t === 'h' ? 'a' : 'h'); }) : k] = M.p[k]; }); return o; }
  V.nums = nums; V.lines = lines; V.imp = imp;
  V.px = px; V.key = key; V.age = function(at){ return Date.now() - at - off; }; V.best = best; V.ids = ids;
  V.tag = function(t, Q){ return '<i class="lvt">LIVE</i> <span class="lvpx"' + (Q ? ' data-lvq="' + A(Q) + '" data-lvtx="' + A(t) + '"' : '') + '>' + say(px(Q), t) + '</span>'; };
  /* a small price under a chip of the "Bet it live" list */
  V.chip = function(Q){ var x = px(Q); return Q ? '<small class="lvc" data-lvc="' + A(Q) + '">' + (x && x.r ? am(best(x.r)) : '') + '</small>' : ''; };
  /* ---- the main numbers of the game, for its card: the spread and the total whose two sides are priced closest to even ---- */
  function imp(o){ return o > 0 ? 100 / (o + 100) : -o / (100 - o); }
  function main(g){ var e = EV && EV[g], G = e && GM[e[0]]; if(!G || old(G) || !G.n) return ''; var h = e[1] ? 'a' : 'h', a = e[1] ? 'h' : 'a', sp = null, tot = null, out = [];
    Object.keys(G.p).forEach(function(k){ var p = k.split('|'), b, d; if(p[0] === 'sp' && p[1] === h){ b = G.p['sp|' + a + '|' + (p[2] === '0' ? '0' : String(-p[2]))]; if(b){ d = gap(G.p[k], b); if(d != null && (!sp || d < sp.d)) sp = {d: d, n: +p[2], r: G.p[k], o: b}; } } else if(p[0] === 'tot' && p[1] === 'o'){ b = G.p['tot|u|' + p[2]]; if(b){ d = gap(G.p[k], b); if(d != null && (!tot || d < tot.d)) tot = {d: d, n: +p[2], r: G.p[k], o: b}; } } });
    function gap(x, y){ for(var i = 0; i < 3; i++) if(x[i] && y[i]) return Math.abs(imp(x[i]) - imp(y[i])); return null; }
    function pt(n){ return n ? (n > 0 ? '+' : '\u2212') + Math.abs(n) : 'even'; }
    if(sp) out.push('<span><small>Spread</small><b>' + A(sp.n <= 0 ? e[2] : e[3]) + ' ' + pt(sp.n <= 0 ? sp.n : -sp.n) + '</b><i>' + am(best(sp.n <= 0 ? sp.r : sp.o)) + '</i></span>'); if(tot) out.push('<span><small>Total</small><b>' + tot.n + '</b><i>o ' + am(best(tot.r)) + ' · u ' + am(best(tot.o)) + '</i></span>');
    var mh = G.p['ml|' + h], ma = G.p['ml|' + a]; if(mh && ma) out.push('<span><small>To win</small><b>' + A(e[3]) + ' ' + am(best(ma)) + '</b><i>' + A(e[2]) + ' ' + am(best(mh)) + '</i></span>');
    return out.length ? out.join('') + '<em>Live, best of FanDuel, DraftKings and Hard Rock · ' + ago(G.at) + '</em>' : ''; }
  V.main = main;
  /* ---- fill what is on the page ---- */
  function set(el, h){ if(el.innerHTML !== h && el.__h !== h){ el.innerHTML = h; } el.__h = h; }
  function row(el){ var x = px(el.getAttribute('data-lvq')), li = el.closest('li.l2'), o = li && li.querySelector('em.o2'); if(o){ var t = x && x.r ? am(best(x.r)) : 'live'; if(o.textContent !== t){ o.textContent = t; o.style.cssText = x && x.r ? '' : 'font-size:13px;color:var(--mute)'; } } return x; }
  function fill(root){ [].forEach.call((root || document).querySelectorAll('.lvpx[data-lvq]'), function(el){ set(el, say(row(el), el.getAttribute('data-lvtx') || '')); });
    [].forEach.call(document.querySelectorAll('.lvc[data-lvc]'), function(el){ var x = px(el.getAttribute('data-lvc')), t = x && x.r ? am(best(x.r)) : ''; if(el.textContent !== t) el.textContent = t; });
    [].forEach.call(document.querySelectorAll('button.lvgo'), function(b){ var h = main(b.getAttribute('data-sp') + ':' + b.getAttribute('data-g')), n = b.previousElementSibling; n = n && n.classList.contains('lvln') ? n : null; if(!h){ if(n) n.remove(); return; } if(!n){ n = document.createElement('div'); n.className = 'lvln'; b.insertAdjacentElement('beforebegin', n); } set(n, h); });  slip(); }
  /* ---- 12/29 the whole slip's price now: every leg's row already shows a price (a live leg the books' best now, the rest the slip's own), so the
     tile multiplies what the rows say. One leg without a price and the tile stays as livesend.py wrote it. Two live legs of one game: said, the book pays less ---- */
  function dc(o){ return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function slip(){ [].forEach.call(document.querySelectorAll('[data-lvs]'), function(t){ var root = t.parentNode, i = 0; while(root && i++ < 5 && !root.querySelector('li.l2')) root = root.parentNode; if(!root || !root.querySelector) return;
    if(t.__d == null) t.__d = t.innerHTML; var d = 1, n = 0, wait = 0, G = {}, same = false;
    [].forEach.call(root.querySelectorAll('li.l2'), function(li){ if(/(^| )(late|off|unk)( |$)/.test(li.className) || li.querySelector('.stx')) return; var e = li.querySelector('.lvpx[data-lvq]'), o = 0, m;
      if(e){ var Q = e.getAttribute('data-lvq'), x = px(Q), g = Q.slice(0, Q.indexOf('>')); if(G[g]) same = true; G[g] = 1; o = x && x.r ? best(x.r) : 0; }
      else { m = li.querySelector('em.o2'); m = m && /([+\-\u2212])\s*(\d{3,6})\s*$/.exec(m.textContent.replace(/,/g, '')); o = m ? (m[1] === '+' ? 1 : -1) * m[2] : 0; }
      if(!o){ wait++; return; } d *= dc(o); n++; });
    if(wait || !n || !(d > 1)){ set(t, t.__d); return; }
    set(t, '<small>Slip price now</small><b>\u2248 ' + am(d >= 2 ? Math.round((d - 1) * 100) : -Math.round(100 / (d - 1))) + '</b><span>' + (n === 1 ? 'this leg, live' : 'live prices, legs multiplied') + (same ? ' · same-game legs pay less than that' : '') + ' · the sportsbook sets the real price</span>'); }); }
  /* ---- which games to ask about: on the slip, in the open list, and the live cards on the screen ---- */
  function near(el){ var r = el.getBoundingClientRect(); return r.height && r.bottom > -300 && r.top < innerHeight + 300; }
  function want(){ var W = {}, K = {}; function add(g, s){ var e = EV[g]; if(!e) return; W[g.split(':')[0] + ':' + e[0]] = 1; if(s){ (K[e[0]] = K[e[0]] || {})[s] = 1; } }
    [].forEach.call(document.querySelectorAll('[data-lvq],[data-lvc]'), function(el){ if(!el.getClientRects().length) return; var Q = el.getAttribute('data-lvq') || el.getAttribute('data-lvc'), k = key(Q); add(Q.slice(0, Q.indexOf('>')), el.hasAttribute('data-lvq') && k ? k.s : ''); });
    [].forEach.call(document.querySelectorAll('button.lvgo'), function(b){ if(near(b)) add(b.getAttribute('data-sp') + ':' + b.getAttribute('data-g')); });
    [].forEach.call(document.querySelectorAll('.lvp[data-lvg]'), function(el){ add(el.getAttribute('data-lvg')); });
    [].forEach.call(document.querySelectorAll('.rdn[data-rq]'), function(el){ if(!el.parentNode.getClientRects().length) return; var Q = el.getAttribute('data-rq'), N = el.getAttribute('data-lvr'), k = N && key(N); add(Q.slice(0, Q.indexOf('>')), k ? k.s : ''); });   /* rideit.py: a cashed leg's next number */
    return {g: Object.keys(W).slice(0, 8), k: K}; }
  function any(){ return document.querySelector('[data-lvq],[data-lvc],button.lvgo,.lvp[data-lvg],.rdn[data-rdn]'); }
  var FAIL = 0;
  function tick(){ if(document.hidden || busy || !any()) return;
    if(!EV){ busy = true; fetch('/b/liveev.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : {}; }).catch(function(){ return {}; }).then(function(d){ EV = d || {}; busy = false; tick(); }); return; }
    var w = want(), miss = w.g.some(function(g){ var e = g.split(':')[1]; return !GM[e] || Object.keys(w.k[e] || {}).some(function(s){ return !(ASK[e] || {})[s]; }); }); if(!w.g.length || (Date.now() < due && !(miss && Date.now() > due - every * 1000 + 1500 + 5000 * FAIL))) { fill(); return; }   /* a leg just put on the slip: its ids are asked for at once (the answer is the shared one, no credits) */
    busy = true; due = Date.now() + every * 1000; var k = {}; Object.keys(w.k).forEach(function(e){ k[e] = Object.keys(w.k[e]).slice(0, 40); });
    fetch(URL_, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({g: w.g, k: k})}).then(function(r){ if(!r.ok) throw 0; return r.json(); }).then(function(d){
      off = Date.now() - d.at; var got = 0; Object.keys(d.games || {}).forEach(function(e){ var g = d.games[e]; g.n = Object.keys(g.p || {}).length; GM[e] = g; ASK[e] = w.k[e] || {}; delete IDX[e]; got++; }); var sig = JSON.stringify(Object.keys(GM).map(function(e){ return GM[e].ids; })), nw = sig !== SIG; SIG = sig; FAIL = got ? 0 : Math.min(FAIL + 1, 40); every = Math.max(45, Math.min(d.every || 60, 60)); due = Date.now() + every * 1000 * (FAIL > 2 ? 5 : 1); if(nw) try { window.dispatchEvent(new Event('bslv-ids')); } catch(e){} }).catch(function(){ FAIL = Math.min(FAIL + 1, 40); due = Date.now() + every * 1000 * (FAIL > 2 ? 10 : 1); }).then(function(){ busy = false; fill(); try { window.dispatchEvent(new Event('bslv-px')); } catch(e){} }); }
  V.tick = tick; V.out = function(){ return FAIL > 0; };      /* the last ask brought no prices */
  function go(){ var t = 0; function soon(){ if(!t) t = setTimeout(function(){ t = 0; if(any()){ fill(); tick(); } }, 250); }
    new MutationObserver(function(ms){ if(ms.some(function(m){ return [].some.call(m.addedNodes, function(n){ return n.nodeType === 1 && (n.matches('[data-lvq],[data-lvc],button.lvgo,.rdn') || n.querySelector('[data-lvq],[data-lvc],button.lvgo,.rdn')); }); })){ if(EV) fill(); soon(); } }).observe(document.body, {childList: true, subtree: true});
    addEventListener('scroll', soon, {passive: true}); document.addEventListener('visibilitychange', soon); setInterval(function(){ if(any()) tick(); }, 10000); soon(); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
(function(){
  if(window.bsLivePick || !window.BSLV) return; var V = window.BSLV, XL = null, ov = null, G = null, NOWJS = '/s/riding.js?v=a459025c49';
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function told(k, v){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: v})); } catch(e){} }
  function rd(k, d){ try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch(e){ return d; } }
  function wr(k, v){ v = JSON.stringify(v); try { localStorage.setItem(k, v); } catch(e){} told(k, v); if(window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} }
  function xl(){ return XL || (XL = fetch('/b/xlegs.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ XL = null; return null; })); }
  function can(fd, dk, hr){ return !!((fd && fd[0] && fd[1] && V.books.fd) || (dk && dk[0] && V.books.dk) || (hr && hr[0] && V.books.hr)); }
  /* ---- the game's saved bets that a book we send live legs to has an id for -> [{h: who, s: what, x: chip, n: number, add: the leg}] ---- */
  function nfl(gid){ var S = window.bsSlip; if(!S || !S.load) return Promise.resolve([]);
    return S.load().then(function(D){ return S.books().then(function(){ if(!D) return []; var out = [];
      function one(k, r, g){ if(r[4] !== gid) return; var b = S.bk(k, g) || []; if(!can([b[0], b[1]], b[2], b[3])) return; var q = k.split('|'), m = q[1] || '', gl = r[9], o = {k: k, g: gid, tm: gl && gl.side, tot: m === 'Total'};
        if(gl){ var sd = gl.side, ln = +r[8]; o.h = m === 'Total' ? 'Game total' : m; o.o = 0; o.n = m === 'Moneyline' ? 0 : ln; o.x = m === 'Moneyline' ? sd : m === 'Total' ? (sd === 'OVER' ? 'Over ' : 'Under ') + ln : sd + ' ' + (ln > 0 ? '+' : ln < 0 ? '\u2212' : '') + Math.abs(ln); }
        else { o.h = q[0]; o.o = 1; if(/TD$/.test(m)){ o.s = 'touchdowns'; o.x = m.replace('Anytime TD', 'Anytime'); o.n = {'Anytime TD': 1, 'First TD': 0}[m]; if(o.n == null) o.n = parseInt(m, 10); }
          else if(r[7] || /^Under /.test(m)){ o.s = m.replace(/^Under /, '').toLowerCase(); o.x = 'Under ' + r[8]; o.n = -1; } else { o.s = m.toLowerCase().replace(/\btds\b/, 'TDs'); o.x = q[2] + '+'; o.n = +q[2]; } }
        out.push(o); }
      Object.keys(D.legs).forEach(function(k){ if(!(D.tg && /\|Total\|/.test(k))) one(k, D.legs[k], null); });
      Object.keys(D.tg || {}).forEach(function(kg){ one(kg.slice(0, kg.lastIndexOf('@')), D.tg[kg], gid); }); return out; }); }); }
  function other(sp, gid, all){ return xl().then(function(D){ if(!D) return []; var out = [];
      D.legs.forEach(function(r){ var g = D.games[r[10]]; if(r[0] !== sp || !g || String(g[1]) !== String(gid) || (!all && !can(r[7], r[8], r[9]))) return;
        var l = {id: r[1], sp: sp, n: r[2], l: r[3], p: r[4], g: g[1], gk: g[2], ko: g[3]}; if(r[5]){ l.o = r[5]; l.bn = r[6] || 'FanDuel'; } if(r[7]) l.fd = r[7]; if(r[8]){ l.dk = r[8].slice(0, 2); if(r[8].length > 2) l.dkx = r[8][2]; } if(r[9]){ l.hr = r[9].slice(0, 2); if(r[9].length > 2) l.hrx = r[9][2]; }
        var m = /^(\d+)\+\s*(.*)$/.exec(r[3] || ''); out.push(m ? {h: r[2], s: m[2], x: m[1] + '+', n: +m[1], o: 1, l: l} : String(r[1]).split('|').length > 2 ? {h: r[2], s: '', x: r[3] || '', n: +String(r[1]).split('|').pop() || 0, o: 1, l: l} : {h: 'Game lines', s: '', x: (r[2] + ' ' + (r[3] || '')).trim(), n: 0, o: 0, l: l}); }); return out; }); }
  /* a side or a total keeps one id whatever its number, so the slip holds it only at the number in its name */
  function has(b){ return b.k ? window.bsSlip.get().indexOf(b.k) >= 0 && (!b.tot || ((rd('bs_slipg_w' + window.bsSlip.week, {}) || {})[b.k] || [b.g])[0] === b.g) : (rd('bs_xslip', []) || []).some(function(l){ return l.id === b.l.id && (b.o || l.n === b.l.n); }); }
  function flip(b){ var was = has(b);
    if(b.k){ var S = window.bsSlip, a = S.get().filter(function(k){ return k !== b.k; }); if(b.tot){ var gk = 'bs_slipg_w' + S.week, gm = rd(gk, {}) || {}; if(was) delete gm[b.k]; else gm[b.k] = [b.g]; try { localStorage.setItem(gk, JSON.stringify(gm)); } catch(e){} } if(!was) a.push(b.k); S.put(a); }
    else { var x = (rd('bs_xslip', []) || []).filter(function(l){ return l.id !== b.l.id; }); if(!was) x.push(b.l); wr('bs_xslip', x); } }
  /* ---- 12/30 the sheet ---- */
  var KN = {pts: 'Points', reb: 'Rebounds', ast: 'Assists', fg3: 'Threes', pra: 'Pts + reb + ast', pr: 'Pts + reb', pa: 'Pts + ast', ra: 'Reb + ast', g: 'Goals', a: 'Assists', sog: 'Shots on goal', blk: 'Blocked shots', sv: 'Saves', goal: 'To score', assist: 'Assist', ga: 'Score or assist', shots: 'Shots', sot: 'Shots on target'};
  var UN = {pts: 'pts', reb: 'reb', ast: 'ast', fg3: 'threes', pra: 'P+R+A', pr: 'P+R', pa: 'P+A', ra: 'R+A', g: 'goals', a: 'assists', sog: 'shots', blk: 'blocks', sv: 'saves', goal: 'goals', assist: 'assists', ga: 'goals + assists', shots: 'shots', sot: 'on target', touchdowns: 'TDs', receptions: 'catches', 'longest reception': 'yd long'};
  var ORD = ['goal', 'g', 'pts', 'touchdowns', 'receiving yards', 'rushing yards', 'receptions', 'passing yards', 'passing TDs', 'reb', 'ast', 'fg3', 'sog', 'a', 'pra', 'pr', 'pa', 'ra', 'shots', 'sot', 'assist', 'ga', 'blk', 'sv'];
  function at(k){ var i = ORD.indexOf(k); return i < 0 ? 99 : i; }
  function kn(k){ return KN[k] || k.charAt(0).toUpperCase() + k.slice(1); }
  function am(o){ return (o > 0 ? '+' : '\u2212') + Math.abs(o); }
  function sg(n){ return n ? (n > 0 ? '+' : '\u2212') + Math.abs(n) : 'PK'; }
  function even(a){ var b = null; a.forEach(function(z){ if(z.o == null || z.u) return; var d = Math.abs(V.imp(z.o) - 110 / 210); if(!b || d < b.d) b = {d: d, z: z}; }); return b && b.z; }
  function price(Q){ var x = Q && V.px ? V.px(Q) : null; return x && x.r ? V.best(x.r) || null : null; }
  function qOf(b){ return V.q(b.l || {k: b.k, g: b.g, tm: b.tm}, b.l ? b.l.sp : 'nfl'); }
  /* the players' rows: {id, k: stat, h: name, l: a leg to read his count by, a: [{x, n, q, o: price, b: the bet}]}. on = the feed has the game: only priced numbers */
  function people(on){ var R = {}, ord = [];
    G.b.forEach(function(b){ if(!b.o) return; var a = b.l ? String(b.l.id).split('|') : null, k = a ? a[a.length - 2] : b.s, id = k + '|' + (a ? a[0] : b.h), r = R[id]; if(!r){ r = R[id] = {id: id, k: k, h: b.h, who: a ? a[0] : b.h, by: {}, bs: [], a: []}; ord.push(id); } r.bs.push(b); if(b.l) r.by[b.n] = b; });
    return ord.map(function(id){ var r = R[id], t = r.bs[0], one = /^(goal|assist|ga)$/.test(r.k), nm = function(n){ return one && n === 1 ? 'Yes' : n + '+'; }; r.l = t.l || {sp: 'nfl', k: (r.bs.filter(function(b){ return !/\|(Under |First TD)/.test(b.k); })[0] || t).k, g: t.g};
      if(!t.l || !on) r.bs.forEach(function(b){ if(b.no && !on) return; var Q = qOf(b), o = price(Q); if(on && o == null) return; r.a.push({x: b.l && b.n ? nm(b.n) : b.x, n: b.n, u: b.n < 0, q: Q, o: o, b: b}); });
      else { var pl = r.bs.filter(function(b){ return /^\d+\+ /.test(b.l.l || ''); })[0]; V.nums(qOf(t)).forEach(function(n){ var b = r.by[n], l, x;
          if(!b){ if(!pl || one) return; l = {}; for(x in pl.l) if(!/^(o|bn|fd|dk|hr|dkx|hrx)$/.test(x)) l[x] = pl.l[x]; l.id = l.id.replace(/\d+$/, n); l.l = l.l.replace(/^\d+/, n); b = {h: r.h, s: t.s, x: n + '+', n: n, o: 1, l: l, nw: 1}; }
          var Q = qOf(b), o = price(Q); if(o != null) r.a.push({x: nm(n), n: n, q: Q, o: o, b: b}); }); }
      r.a.sort(function(x, y){ return (x.u ? 1 : 0) - (y.u ? 1 : 0) || x.n - y.n; }); r.ev = even(r.a); return r; }).filter(function(r){ return r.a.length; }); }
  /* the game's own rows. Not the NFL's or soccer's: those come off the saved list (the NFL's slip knows a side by its saved key, a soccer bet by its words) */
  function game(on){ var L = on && V.lines ? V.lines(G.sp + ':' + G.id) : null, o = [], own = {}; function row(h, a){ a = a.filter(Boolean); if(a.length) o.push({id: 'game|' + h, k: 'game', h: h, a: a, ev: a.length > 2 ? even(a) : null}); }
    if(L && /^(nba|cbb|cfb|nhl|mlb)$/.test(G.sp) && G.g){ var P = L.p, KS = Object.keys(P), tw = {nhl: ['puck line', 'total goals'], mlb: ['run line', 'total runs']}[G.sp] || ['spread', 'total points'];
      var mk = function(id, n, l, q, x, v){ if(!P[q]) return null; var g = {id: G.id + '|' + id, sp: G.sp, n: n, l: l, p: 0, g: G.g[1], gk: G.g[2], ko: G.g[3]}, sv = G.b.filter(function(b){ return b.l && b.l.id === g.id && b.l.n === n; })[0], b = sv || {h: 'Game lines', s: '', x: x, n: v, o: 0, l: g, nw: 1}, Q = qOf(b), pr = price(Q); return pr == null ? null : {x: x, n: v, q: Q, o: pr, b: b}; };
      var ns = function(p){ return KS.filter(function(k){ return k.indexOf(p) === 0; }).map(function(k){ return +k.slice(p.length); }).sort(function(a, b){ return a - b; }); }, pn = function(n){ return (n > 0 ? '+' : '') + n; };
      row('To win', [mk('am', L.a + ' to win', 'moneyline', 'ml|a', L.a, 0), mk('hm', L.h + ' to win', 'moneyline', 'ml|h', L.h, 1)]);
      ['a', 'h'].forEach(function(t){ row(L[t] + ' ' + tw[0], ns('sp|' + t + '|').map(function(n){ return mk(t + 's', L[t] + ' ' + pn(n), tw[0], 'sp|' + t + '|' + n, sg(n), n); })); });
      [['o', 'Over'], ['u', 'Under']].forEach(function(t){ row(t[1], ns('tot|' + t[0] + '|').map(function(n){ return mk(t[0], t[1] + ' ' + n, tw[1], 'tot|' + t[0] + '|' + n, String(n), n); })); }); return o; }
    G.b.forEach(function(b){ if(b.o || (b.no && !on)) return; var Q = qOf(b), p = price(Q); if(on && p == null) return; var h = b.k ? (b.h === 'Moneyline' ? 'To win' : b.h === 'Spread' ? b.tm + ' spread' : b.tm === 'OVER' ? 'Over' : 'Under') : 'Game'; (own[h] = own[h] || []).push({x: b.h === 'Game total' ? String(b.n) : b.h === 'Spread' ? sg(b.n) : b.x, n: b.n, q: Q, o: p, b: b}); });
    Object.keys(own).sort(function(x, y){ var s = function(h){ return h === 'To win' ? 0 : / spread$/.test(h) ? 1 : 2; }; return s(x) - s(y); }).forEach(function(h){ row(h, own[h].sort(function(x, y){ return x.n - y.n; })); }); return o; }
  function cnt(r){ var W = G.now, i = W ? G.ask.indexOf(r.id) : -1; if(i < 0) return ''; var v = W.v[i], x = W.x[i], u = UN[r.k] || (/yards$/.test(r.k) ? 'yds' : /TDs$/.test(r.k) ? 'TDs' : ''); if(v == null) return x && x.dnp ? 'Not playing' : G.sp === 'nba' && W.st === 'in' ? 'Not in yet' : ''; if(!u) return '';
    if(v === 1) u = u.replace(/^(goal|assist|shot|save|block|three|TD)s$/, '$1').replace(/^catches$/, 'catch'); return '<b>' + v + '</b> ' + u + (x && x.min != null ? ' · ' + x.min + ' min' : '') + (x && x.pf >= 3 ? '</small><small>' + x.pf + ' fouls' : ''); }
  /* js = ESPN's summary of the game, for who got hurt in it. names = the game's players -> {name: 1} hurt and not seen back */
  function favHurt(js, P){ var H = {}, ALT = {WSH: 'WAS', LAR: 'LA', JAC: 'JAX', HST: 'HOU', CLV: 'CLE', BLT: 'BAL', ARZ: 'ARI'}, D = (js && js.drives) || {}, dr = (D.previous || []).slice(); if(D.current && !dr.some(function(d){ return d.id === D.current.id; })) dr.push(D.current);
    function who(tm, t){ var m = /^\s*(?:\d+-)?([A-Z][A-Za-z']*)\.\s?(.+?)\s*$/.exec(t), c = function(s){ return s.toLowerCase().replace(/\s+(jr|sr|ii|iii|iv|v)\.?$/, '').replace(/[^a-z]/g, ''); }; if(!m) return null;
      var a = Object.keys(P).filter(function(n){ var w = n.split(' '); return P[n].tm === (ALT[tm] || tm) && c(w[0]).indexOf(c(m[1])) === 0 && c(w.slice(1).join(' ')) === c(m[2]); }); return a.length === 1 ? a[0] : null; }
    dr.forEach(function(d){ (d.plays || []).forEach(function(p){ String(p.text || '').replace(/([A-Z]{2,3})-([^,;:]+?) (was injured during the play|has returned to the game)/g, function(z, tm, t, w){ var n = who(tm, t); if(n){ if(/^was/.test(w)) H[n] = 1; else delete H[n]; } return z; }); }); }); return H; }
  /* our chance right now that he gets to ln: now = what he has, pj = his whole-game projection, el = share of the game played. Fitted on 96 games of 2026 and checked
     on weeks it was not fitted on: bets it called 60-70% hit 67%, 70-80% hit 77% */
  function favChance(m, now, pj, el, ln){ var need = ln - now, lam = pj * (1 - el), R = m === 'Receptions' ? 1 : 0, Q = m === 'Rushing Yards' ? 1 : 0; if(need <= 0) return 1; if(!(lam > 0)) return 0; lam = Math.max(lam, .05);
    var z = (lam - need + .5) / Math.sqrt(lam * (R ? 1 : Q ? 4.5 : 9)), t = -.379 + .627 * z + .345 * Math.log(lam / need) + .312 * R + .037 * Q + .443 * z * R - .034 * z * Q - .129 * z * el; return 1 / (1 + Math.exp(-t)); }
  /* G: {a, b: the teams, el, q: quarter, ma: a's lead, P: {name: {tm, pos, u: [targets, carries] a game, m: {market: [ours, last five, liked, v defenses like this, his average, rank v his position]},
        td: [rank, liked]}}, box: {name: [targets, carries, catches, rush yds, rec yds, tds]}, out: {name: 1}, hurt: {name: 1}, lines: f(name, market) -> [[number, best price]]}  -> {f: favorites, t: touchdown shots, no: why none} */
  function favCore(G){ var F = [], T = [], el = G.el, far = el >= .5 && Math.abs(G.ma) >= 17; if(!(el >= .15)) return {f: F, t: T, no: 'early'}; if(el > .92 || G.q > 4) return {f: F, t: T, no: 'late'}; if(far) return {f: F, t: T, no: 'far'};
    function imp(o){ return o > 0 ? 100 / (o + 100) : -o / (100 - o); }
    function r0(n){ return Math.round(n); } function r1(n){ return n < 10 ? Math.round(10 * n) / 10 : Math.round(n); } function nth(n){ return n === 1 ? 'most' : n + (n === 2 ? 'nd' : n === 3 ? 'rd' : 'th') + ' most'; }
    Object.keys(G.P).forEach(function(n){ var p = G.P[n], x = G.box[n] || [0, 0, 0, 0, 0, 0], u = p.u || [0, 0], opp = p.tm === G.a ? G.b : G.a, mine = p.tm === G.a ? G.ma : -G.ma, best = null; if((G.out || {})[n] || (G.hurt || {})[n]) return;
      Object.keys(p.m || {}).forEach(function(m){ var M = p.m[m], run = m === 'Rushing Yards', now = run ? x[3] : m === 'Receptions' ? x[2] : x[4], tch = run ? x[1] : x[0], ut = run ? u[1] : u[0], pj = M[0] || M[1], v = M[1] || M[0], W = [], A = [], un = run ? 'rushing yards' : m === 'Receptions' ? 'catches' : 'receiving yards'; if(!(pj > 0)) return;
        if(el >= .3 && tch < .4 * ut * el) return;                                                   /* not getting the ball */
        if(M[2]) W.push(['liked', 'We liked him before the game' + (M[0] ? ', projected ' + r1(M[0]) + ' ' + un : '')]);
        if(M[3] && M[4] && M[3] >= 1.1 * M[4]) W.push(['sim', 'Averages ' + r1(M[3]) + ' against defenses like ' + opp + ', ' + r1(M[4]) + ' overall']);
        if(M[5] && M[5] <= 8) W.push(['soft', opp + ' gives up the ' + nth(M[5]) + ' ' + un + ' to ' + p.pos + 's']);
        if(tch >= 3 && now >= 1.5 * v * el) W.push(['hot', 'Heating up: ' + r0(now) + ' ' + un + ' already, usually about ' + r1(v * el) + ' by now']);
        if(now < .8 * pj * el && tch >= .8 * ut * el) A.push('Still getting the ball: ' + tch + ' ' + (run ? (tch === 1 ? 'carry' : 'carries') : tch === 1 ? 'target' : 'targets') + ', and only ' + r0(now) + ' of our projected ' + r1(pj));
        if(el >= .4 && (run ? mine >= 4 : mine <= -4)) A.push(p.tm + (run ? ' is ahead, so more runs' : ' is behind, so more passes'));
        var h = Object.keys(G.hurt || {}).filter(function(k){ var q = G.P[k]; return q && k !== n && (G.hurt || {})[k] && q.tm === p.tm && (q.pos === 'RB') === (p.pos === 'RB') && q.u && q.u[0] + q.u[1] >= 4; })[0]; if(h) A.push(h + ' got hurt, so there is more for him');
        G.lines(n, m).forEach(function(l){ var c, i = imp(l[1]), w; if(l[0] <= now || i < .45 || i > .8) return; c = favChance(m, now, pj, el, l[0]); if(c < .55 || c < i - .05) return; w = W.slice(); if(c >= i + .03) w.push(['price', 'A good live price for what he still needs']); if(w.length < 2) return;
          if(!best || w.length > best.why.length || (w.length === best.why.length && c > best.c)) best = {n: n, tm: p.tm, pos: p.pos, m: m, ln: l[0], o: l[1], c: c, say: .25 * c + .75 * i, now: now, pj: pj, un: un, why: w, also: A}; }); });
      if(best) F.push(best);
      var td = p.td, tc = x[0] + x[1], ue = (u[0] + u[1]) * el; if(!td || x[5] || el > .85 || !(tc >= 3 && tc >= 1.3 * ue)) return; var w = []; if(td[1]) w.push(['liked', 'We liked his touchdown price before the game']); if(td[0] && td[0] <= 8) w.push(['soft', opp + ' gives up the ' + nth(td[0]) + ' touchdowns to ' + p.pos + 's']); if(!w.length) return;
      var L = G.lines(n, 'Anytime TD')[0]; if(!L || imp(L[1]) < .1) return; w.unshift(['hot', 'Heating up: ' + tc + ' carries and targets, usually about ' + Math.max(1, r0(ue)) + ' by now']); T.push({n: n, tm: p.tm, pos: p.pos, m: 'Anytime TD', ln: 1, o: L[1], why: w, also: []}); });
    F.sort(function(a, b){ return b.why.length - a.why.length || b.c - a.c; }); T.sort(function(a, b){ return b.why.length - a.why.length || imp(b.o) - imp(a.o); }); F = F.slice(0, 5); T = T.slice(0, 2); return {f: F, t: T, no: F.length || T.length ? '' : 'none'}; }

  var FAV = null, FNO = {early: 'The game is young. Favorites start about nine minutes in, once we can see who is getting the ball.', late: 'The game is almost over, so we have stopped picking.', far: 'This one is getting out of hand. Starters sit in blowouts, so there are no favorites right now.', none: 'Nothing stands out right now. This looks again every 30 seconds.'};
  function favFacts(){ return FAV || (FAV = fetch('/data/livefav.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ FAV = null; return null; })); }
  function favKey(s){ return String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[.'\u2019]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().replace(/ (jr|sr|ii|iii|iv|v)$/, ''); }
  function favBox(js){ var B = {}; ((js && js.boxscore || {}).players || []).forEach(function(t){ (t.statistics || []).forEach(function(c){ if(c.name !== 'rushing' && c.name !== 'receiving') return; (c.athletes || []).forEach(function(a){ var k = favKey(a.athlete && a.athlete.displayName), S = {}, r = B[k] = B[k] || [0, 0, 0, 0, 0, 0]; (c.keys || []).forEach(function(z, i){ S[z] = parseFloat(a.stats[i]) || 0; });
      if(c.name === 'rushing'){ r[1] = S.rushingAttempts || 0; r[3] = S.rushingYards || 0; r[5] += S.rushingTouchdowns || 0; } else { r[0] = S.receivingTargets || 0; r[2] = S.receptions || 0; r[4] = S.receivingYards || 0; r[5] += S.receivingTouchdowns || 0; } }); }); }); return B; }
  /* "14:57 - 2nd", "Halftime", "End of 1st" -> [quarter, share of the game played] */
  function favClock(d){ var m, q; if(/half/i.test(d)) return [2, .5]; if(/OT/i.test(d)) return [5, 1]; m = /(\d)(?:st|nd|rd|th)/.exec(d || ''); if(!m) return null; q = +m[1]; if(/^end/i.test(d)) return [q, q / 4]; m = /(\d+):(\d+)/.exec(d); return m ? [q, (q * 900 - m[1] * 60 - m[2]) / 3600] : null; }
  function favs(R){ var W = G.now, C = W && favClock(W.d), X = G.fav && G.fav.g && G.fav.g[G.id]; if(!W || !W.js || !C) return {f: [], t: [], no: 'wait'}; if(!X) return {f: [], t: [], no: 'none'};
    var bx = favBox(W.js), box = {}, out = {}, by = {}, I = {}; Object.keys(X.p).forEach(function(n){ box[n] = bx[favKey(n)]; I[favKey(n)] = n; }); (W.js.injuries || []).forEach(function(t){ (t.injuries || []).forEach(function(j){ if(/^(out|injured reserve|doubtful)$/i.test(j.status || '')){ var n = I[favKey(j.athlete && j.athlete.displayName)]; if(n && !box[n]) out[n] = 1; } }); });
    R.forEach(function(r){ r.a.forEach(function(z){ if(z.o != null && !z.u && z.b.k) by[z.b.k] = z; }); });
    return favCore({a: W.a, b: W.h, el: C[1], q: C[0], ma: W.as - W.hs, P: X.p, box: box, out: out, hurt: favHurt(W.js, X.p), lines: function(n, m){ var o = []; Object.keys(by).forEach(function(k){ var q = k.split('|'); if(q[0] === n && q[1] === m) o.push([by[k].n, by[k].o]); }); return o; }, by: by}); }
  function favRow(x, R){ var td = x.m === 'Anytime TD', k = null, z = null; R.forEach(function(r){ r.a.forEach(function(y){ var q = (y.b.k || '').split('|'); if(q[0] === x.n && q[1] === x.m && (td || y.n === x.ln)) z = y; }); }); if(!z) return ''; k = G.v.push(z.b) - 1; var un = td ? 'Anytime TD' : x.ln + '+ ' + x.un;
    return '<li class="lvf"><div class="lvfh"><span><b>' + E(x.n) + '</b><small>' + E(un) + (td ? '' : ', <span>has <b>' + Math.round(x.now) + '</b></span>') + '</small></span>' + (td ? '' : '<span class="lvfc"><b>' + Math.round(100 * x.say) + '%</b><small>chance now</small></span>') + '<div class="lvr"><button type="button" data-lvi="' + k + '" aria-pressed="' + has(z.b) + '" aria-label="Add ' + E(x.n + ' ' + un) + '">' + (td ? 'TD' : x.ln + '+') + (V.chip ? V.chip(z.q) : '') + '</button></div></div><ul>' + x.why.map(function(w){ return '<li>' + E(w[1]) + '</li>'; }).join('') + x.also.map(function(w){ return '<li class="a">' + E(w) + '</li>'; }).join('') + '</ul></li>'; }
  function favHtml(R){ var A = favs(R), T = G.fav && G.fav.rec, h; if(A.no === 'wait') return '<li class="lvfn">Reading the game\u2026</li>'; h = A.f.map(function(x){ return favRow(x, R); }).join('') + (A.t.length ? '<li class="lvh">Touchdown shots</li><li class="lvfs">Long shots. About one in three of these has scored.</li>' + A.t.map(function(x){ return favRow(x, R); }).join('') : '');
    if(!h) return '<li class="lvfn">' + FNO[A.no || 'none'] + '<button type="button" data-lvpg="all">See every live bet</button></li>';
    return h + '<li class="lvfs">' + (T && T[1] >= 20 ? T[0] + ' of ' + T[1] + ' favorites have hit since Week ' + T[2] + '.' : 'In 96 games this season, picks like these hit about 63% of the time, close to what their prices said.') + '</li>'; }
  function pages(){ var d = ov.querySelector('.lvpg'); d.hidden = G.sp !== 'nfl'; [].forEach.call(d.children, function(x){ x.setAttribute('aria-pressed', String(x.getAttribute('data-lvpg') === (G.pg ? 'fav' : 'all'))); }); }
  function draw(){ if(!ov || !G.b) return;
    if(G.now && G.now.st === 'post'){ if(G.sig === 'over') return; G.sig = 'over'; G.v = []; ov.querySelector('.lvs').textContent = 'This game is over.'; ov.querySelector('.lvpg').hidden = ov.querySelector('.lvq').hidden = ov.querySelector('.lvtb').hidden = true; ov.querySelector('.lvl').innerHTML = ''; mark(); return; }   /* 12/31: a final kept its last prices up, and tappable */
    var on = !!(V.lines && V.lines(G.sp + ':' + G.id)), late = Date.now() - G.t0 > 4000, ul = ov.querySelector('.lvl'), q = G.q.toLowerCase(), keep = {};
    if(!on && V.lines && !late && !G.heard && !(V.out && V.out())) return;   /* the feed's first answer, a failure to answer, or 4 seconds: then the saved bets */
    if(G.pg && !on){ G.pg = 0; pages(); }                  /* no live prices: nothing to pick from, so the saved bets */
    ov.querySelector('.lvq').hidden = !!G.pg;
    if(G.pg){ if(ov.__down && !G.tap){ G.wait = 1; return; } G.v = []; var fh = favHtml(people(on)); ov.querySelector('.lvtb').hidden = true; ov.querySelector('.lvs').textContent = 'The bets we like most right now, and why. Tap to add.'; if(G.sig !== 'fav' + fh){ G.sig = 'fav' + fh; ul.innerHTML = fh; } return; }
    var R = people(on), M = game(on), T = []; R.forEach(function(r){ if(T.indexOf(r.k) < 0) T.push(r.k); }); T.sort(function(a, b){ return at(a) - at(b); }); if(M.length) T.push('game'); if(T.indexOf(G.t) < 0) G.t = T[0];
    var S = q ? R.filter(function(r){ return (r.h + ' ' + kn(r.k)).toLowerCase().indexOf(q) >= 0; }).sort(function(a, b){ return a.h.localeCompare(b.h) || (a.who < b.who ? -1 : a.who > b.who ? 1 : 0) || at(a.k) - at(b.k); }).concat(M.filter(function(r){ return ('game lines moneyline ' + r.h).toLowerCase().indexOf(q) >= 0; }))
      : G.t === 'game' ? M : R.filter(function(r){ return r.k === G.t; }).sort(function(a, b){ return a.ev && b.ev ? b.ev.n - a.ev.n || V.imp(b.ev.o) - V.imp(a.ev.o) : a.h.localeCompare(b.h); });
    var note = on ? 'Tap to add. Best live price of the three books.' : 'Tap to add. The sportsbook sets the live price, and may have moved a spread, total or over/under.', sig = JSON.stringify([q, G.t, T, on, S.map(function(r){ return [r.id, cnt(r), r.ev && r.ev.n, r.a.map(function(z){ return z.x; })]; })]);
    if(sig === G.sig) return; if(ov.__down && !G.tap){ G.wait = 1; return; }                                  /* never under a finger */
    var same = G.at === q + '#' + G.t; [].forEach.call(ul.querySelectorAll('.lvr'), function(d){ keep[d.getAttribute('data-r')] = d.scrollLeft; }); G.sig = sig; G.at = q + '#' + G.t; G.v = [];
    ov.querySelector('.lvs').textContent = note; var tb = ov.querySelector('.lvtb'), th = q || T.length < 2 ? '' : T.map(function(k){ return '<button type="button" data-lvt="' + E(k) + '" aria-pressed="' + (k === G.t) + '">' + (k === 'game' ? 'Game lines' : E(kn(k))) + '</button>'; }).join(''); if(tb.__h !== th){ tb.innerHTML = tb.__h = th; } tb.hidden = !th;
    ul.innerHTML = S.length ? S.map(function(r, i){ var g = r.k === 'game', c = g ? '' : cnt(r); return (q && !g && !(i && S[i - 1].h === r.h && S[i - 1].who === r.who) ? '<li class="lvh">' + E(r.h) + '</li>' : '') + '<li><span class="lvw"><b>' + E(q && !g ? kn(r.k) : r.h) + '</b>' + (c ? '<small>' + c + '</small>' : '') + '</span><div class="lvr" data-r="' + E(r.id) + '">' + r.a.map(function(z){ var n = G.v.push(z.b) - 1;
        return '<button type="button" data-lvi="' + n + '"' + (z === r.ev ? ' class="ev"' : '') + ' aria-pressed="' + has(z.b) + '" aria-label="' + E(r.h + (g ? ' ' : ' ' + kn(r.k) + ' ') + z.x) + '">' + E(z.x) + (V.chip ? V.chip(z.q) : '') + '</button>'; }).join('') + '</div></li>'; }).join('') : '<li>' + (q ? 'Nothing here by that name.' : G.b.length || on ? 'No live prices up right now.' : 'No saved bets for this game.') + '</li>';
    [].forEach.call(ul.querySelectorAll('.lvr'), function(d){ var k = d.getAttribute('data-r'), e = d.querySelector('.ev'); if(same && k in keep) d.scrollLeft = keep[k]; else if(e) d.scrollLeft = Math.max(0, e.offsetLeft - (e.previousElementSibling ? e.previousElementSibling.offsetWidth + 6 : 0)); }); }
  /* what each player has, every 30 seconds while the sheet is open */
  function reader(){ return window.bsNow ? Promise.resolve() : new Promise(function(ok){ var s = document.createElement('script'); s.src = NOWJS; s.onload = s.onerror = ok; document.head.appendChild(s); }); }
  function now(){ var g = G; if(!ov || !g.b || document.hidden) return; var R = people(false).concat(people(true)), ids = [], L = []; R.forEach(function(r){ if(ids.indexOf(r.id) < 0){ ids.push(r.id); L.push(r.l); } }); if(!L.length && g.b[0]) L.push(g.b[0].l || {sp: 'nfl', k: g.b[0].k, g: g.b[0].g}); if(!L.length && g.g) L.push({sp: g.sp, id: g.id + '|hm', n: '', g: g.id, gk: g.g[2], ko: g.g[3]}); if(!L.length) return;
    reader().then(function(){ return window.bsNow ? window.bsNow(L) : null; }).then(function(w){ if(!w || G !== g || !ov) return; g.now = w; g.ask = ids; if(w.st !== 'pre') ov.querySelector('.bsdrn').textContent = w.a + ' ' + w.as + ' · ' + w.h + ' ' + w.hs + (w.d ? ' · ' + w.d : ''); draw(); }); }
  function close(){ if(ov){ clearInterval(G.iv); ov.remove(); ov = null; document.documentElement.classList.remove('bsdropen'); if(G && G.from) try { G.from.focus({preventScroll: true}); } catch(e){} } }
  function open(sp, gid, name, from){ close(); G = {b: null, v: [], from: from, sp: sp, id: String(gid), q: '', t: '', t0: Date.now(), ask: [], pg: sp === 'nfl' ? 1 : 0, fav: null}; ov = document.createElement('div'); ov.className = 'bsdrov lvp'; ov.setAttribute('data-lvg', sp + ':' + gid);
    ov.innerHTML = '<div class="bsdr" role="dialog" aria-modal="true" tabindex="-1" aria-label="Bet it live"><div class="bsdrh"><h2>Bet it live</h2><small class="bsdrn">' + E(name || '') + '</small><button type="button" class="bsdrx" aria-label="Close">✕</button></div><div class="bsdrin"><div class="lvpg" hidden><button type="button" data-lvpg="fav" aria-pressed="true">Our favorites</button><button type="button" data-lvpg="all" aria-pressed="false">Every live bet</button></div><p class="lvs">Tap to add.</p><input class="lvq" type="search" placeholder="Find a player or bet" aria-label="Find a player or bet"><div class="lvtb" hidden></div><ul class="lvl"><li>Getting the live prices…</li></ul></div></div>';
    document.body.appendChild(ov); document.documentElement.classList.add('bsdropen'); try { ov.firstChild.focus({preventScroll: true}); } catch(e){}
    pages(); var me = ov, g = G; if(sp === 'nfl') favFacts().then(function(d){ g.fav = d || {}; if(G === g) draw(); }); ov.addEventListener('touchstart', function(){ me.__down = 1; }, {passive: true}); ['touchend', 'touchcancel'].forEach(function(n){ ov.addEventListener(n, function(e){ if(e.touches.length) return; setTimeout(function(){ me.__down = 0; if(G === g && g.wait){ g.wait = 0; draw(); } }, 600); }, {passive: true}); });
    (sp === 'nfl' ? nfl(gid) : Promise.all([other(sp, gid, true), xl()]).then(function(r){ g.g = ((r[1] || {}).games || []).filter(function(x){ return x[0] === sp && String(x[1]) === String(gid); })[0] || null; r[0].forEach(function(b){ b.no = !can(b.l.fd, b.l.dk, b.l.hr); }); return r[0]; })).then(function(b){ if(ov !== me) return; g.b = b; if(V.tick) V.tick(); draw(); now(); g.iv = setInterval(now, 30000); setTimeout(function(){ if(G === g) draw(); }, 4100); }); }
  function add(b){ var on = has(b); if(!on && b.nw){ var o = price(qOf(b)); if(o == null) return; b.l.p = Math.round(V.imp(o) * 1000) / 1000; } flip(b); }   /* a number we have no chance for goes on the slip with the chance its price stands for */
  document.addEventListener('click', function(e){ var t = e.target; if(!t.closest) return;
    var go = t.closest('button.lvgo'); if(go){ e.preventDefault(); e.stopPropagation(); open(go.getAttribute('data-sp'), go.getAttribute('data-g'), go.getAttribute('data-nm'), go); return; }
    if(!ov || !ov.contains(t)) return; e.stopPropagation(); if(t === ov || t.closest('.bsdrx')){ close(); return; }
    var pg = t.closest('button[data-lvpg]'); if(pg){ G.pg = pg.getAttribute('data-lvpg') === 'fav' ? 1 : 0; G.sig = ''; pages(); G.tap = 1; draw(); G.tap = 0; ov.querySelector('.bsdr').scrollTop = 0; return; }
    var tb = t.closest('button[data-lvt]'); if(tb){ G.t = tb.getAttribute('data-lvt'); G.tap = 1; draw(); G.tap = 0; var on = ov.querySelector('.lvtb [aria-pressed="true"]'); if(on) try { on.scrollIntoView({block: 'nearest', inline: 'center'}); on.focus({preventScroll: true}); } catch(_){} return; }
    var b = t.closest('button[data-lvi]'); if(b){ add(G.v[+b.getAttribute('data-lvi')]); [].forEach.call(ov.querySelectorAll('button[data-lvi]'), function(x){ x.setAttribute('aria-pressed', String(has(G.v[+x.getAttribute('data-lvi')]))); }); } }, true);
  document.addEventListener('input', function(e){ if(ov && e.target.matches && e.target.matches('.lvq')){ G.q = e.target.value.trim(); G.tap = 1; draw(); G.tap = 0; } });
  document.addEventListener('keydown', function(e){ if(ov && e.key === 'Escape') close(); });
  addEventListener('bslv-px', function(){ if(ov){ G.heard = 1; draw(); } }); document.addEventListener('visibilitychange', function(){ if(ov && !document.hidden) now(); });
  /* ---- the button: on every board card whose game is on ---- */
  function sport(){ var a = document.getElementById('bslip'), s = a && a.getAttribute('data-sport'); return s || ((/^\/(nba|cbb|cfb|nhl|mlb|epl|bundesliga|laliga|seriea|mls|ligue1|ucl|europa|conference|facup|carabao|copadelrey|dfbpokal|coppaitalia)\//.exec(location.pathname) || [])[1]) || 'nfl'; }
  function mark(){ var sp = sport(); [].forEach.call(document.querySelectorAll('section.card[data-ko]'), function(c){ var h = c.querySelector(':scope > .hd'), b = c.querySelector(':scope > .lvgo'); if(!h) return;
      var is = V.live(+c.getAttribute('data-ko'), sp) && !c.classList.contains('done') && !(window.bsGame && (bsGame(sp, c.getAttribute('data-gid') || c.id, c.getAttribute('data-gk') || c.id, +c.getAttribute('data-ko')) || {}).st === 'post');   /* 12/30: over by ESPN's word, though another game that started with it is still on */ if(!is){ if(b) b.remove(); return; } if(b) return;
      var g = sp === 'nfl' ? c.id : c.getAttribute('data-gid'), nm = sp === 'nfl' ? String(c.id).replace('-', ' @ ') : c.getAttribute('data-gk') || ''; if(!g || (sp === 'nfl' && !/^[A-Z]{2,3}-[A-Z]{2,3}$/.test(g))) return;
      b = document.createElement('button'); b.type = 'button'; b.className = 'lvgo'; b.setAttribute('data-sp', sp); b.setAttribute('data-g', g); b.setAttribute('data-nm', nm); b.innerHTML = '<i class="lvt">LIVE</i> Bet this game live'; var tk = c.querySelector(':scope > .tick'); (tk || h).insertAdjacentElement('afterend', b); }); }
  window.bsLivePick = {sport: sport, open: open, mark: mark, has: has, flip: flip, bets: other};
  function go(){ mark(); setInterval(mark, 30000); addEventListener('bs-scores', mark); }   /* the scores' own answer takes the button off a final at once */ if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
(function(){
if(window.bsSports)return;
var K=["nfl", "nba", "cfb", "cbb", "nhl", "mlb", "golf", "soccer"],N={"nfl": "NFL", "nba": "NBA", "cfb": "College Football", "cbb": "College Basketball", "nhl": "NHL", "mlb": "MLB", "golf": "Golf", "soccer": "Soccer"};
function list(){try{var a=JSON.parse(localStorage.getItem('bs_hide')||'[]');a=Array.isArray(a)?K.filter(function(k){return a.indexOf(k)>=0}):[];return a.length<K.length?a:[]}catch(e){return[]}}
function paint(){var a=list(),h=document.documentElement,was=h.getAttribute('data-hide')||'',v=a.join(' ');if(v)h.setAttribute('data-hide',v);else h.removeAttribute('data-hide');feed(document);return v!==was}
function tell(){try{document.dispatchEvent(new CustomEvent('bs-hide',{detail:list()}))}catch(e){}}
if(!window.bsHidden)window.bsHidden=function(c){c=String(c||"").toLowerCase();if(!c||c==="all")return false;if(!/^(nfl|nba|cfb|cbb|nhl|mlb|golf)$/.test(c))c="soccer";return(" "+(document.documentElement.getAttribute("data-hide")||"")+" ").indexOf(" "+c+" ")>=0};
/* set(sport, on): false when it would turn the last one off. An empty list is kept as [] and not removed, so the account's copy clears too */
function set(k,on){var a=list(),i=a.indexOf(k);if(K.indexOf(k)<0)return false;if(on){if(i>=0)a.splice(i,1)}else if(i<0){if(a.length>=K.length-1)return false;a.push(k)}
 try{localStorage.setItem('bs_hide',JSON.stringify(a))}catch(e){}paint();tell();try{if(window.bsTrack)bsTrack('sport_hide',{sport:k,on:on?1:0})}catch(e){}return true}
function names(){return list().map(function(k){return N[k]})}
/* Tailgate: a post says its legs' sports (data-sp="nfl epl"); one with nothing left to show steps aside. Your own always stay. */
function feed(r){var ps=r.querySelectorAll?r.querySelectorAll('.post[data-sp]'):[];[].forEach.call(ps,function(p){var s=(p.getAttribute('data-sp')||'').split(' ').filter(Boolean);
  p.classList.toggle('sphid',!!s.length&&!p.classList.contains('mine')&&s.every(window.bsHidden))});
 var l=document.getElementById('feed');if(!l)return;var all=l.querySelectorAll('.post[data-sp]'),off=l.querySelectorAll('.post.sphid').length,n=l.querySelector('.sphidn'),show=off&&off===all.length;
 if(!show){if(n)n.remove()}else if(!n)l.insertAdjacentHTML('afterbegin',note('The slips here are all from sports you turned off.'))}
function note(t){return '<p class="sphidn">'+t+' <button type="button" data-sportsedit>Your sports</button></p>'}
window.bsSports={keys:K,hidden:list,names:names,set:set,note:note,edit:function(){}};
paint();
if(document.querySelector('.soc')&&window.MutationObserver)new MutationObserver(function(m){if(m.some(function(x){return[].some.call(x.addedNodes,function(n){return n.nodeType===1&&!n.classList.contains('sphidn')})}))feed(document)}).observe(document.querySelector('.soc'),{childList:true,subtree:true});
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-sportsedit]');if(b){e.preventDefault();window.bsSports.edit(b)}});
document.addEventListener('bs-account',function(){if(paint())tell()});
addEventListener('storage',function(e){if(e.key==='bs_hide'&&paint())tell()});
})();
(function(){
if(window.bsLevel)return;
var OK={'new':1,mid:1,pro:1};
function get(){try{var v=localStorage.getItem('bs_level');return OK[v]?v:''}catch(e){return''}}
function paint(){var v=get(),h=document.documentElement;if(v==='new'||v==='pro')h.setAttribute('data-level',v);else h.removeAttribute('data-level')}
function set(v,from){if(!OK[v])return;var was=get();try{localStorage.setItem('bs_level',v)}catch(e){}paint();
  if(v!==was){try{if(window.bsTrack)bsTrack('level_set',{level:v,from:from||''})}catch(e){}}
  try{document.dispatchEvent(new CustomEvent('bs-level',{detail:v}))}catch(e){}}
window.bsLevel={get:function(){return get()||'mid'},picked:function(){return !!get()},set:set};
paint();document.addEventListener('bs-account',function(){paint();try{document.dispatchEvent(new CustomEvent('bs-level',{detail:get()}))}catch(x){}});   // a signed-in account's copy pulled
addEventListener('storage',function(e){if(e.key==='bs_level'){paint();try{document.dispatchEvent(new CustomEvent('bs-level',{detail:get()}))}catch(x){}}});
})();
(function(){var T=[{"id": "parlay", "re": "\\b(?:same[- ]game )?parlays?\\b", "cs": false, "t": "Parlay", "d": "Several bets joined into one: every leg has to win for it to pay, and it pays much more than the bets would alone."}, {"id": "sgp", "re": "\\bSGP\\b", "cs": true, "t": "SGP", "d": "Same-game parlay: a parlay whose legs all come from one game."}, {"id": "leg", "re": "\\blegs?\\b", "cs": false, "t": "Leg", "d": "One bet inside a parlay. Every leg has to hit for the parlay to cash."}, {"id": "odds", "re": "(?<![\\w.,])[+\\-−]\\d{3,4}(?![\\d.,])", "cs": false, "t": "Odds like +300 or -150", "d": "American odds: +300 means a $10 bet wins $30; -150 means you bet $15 to win $10."}, {"id": "spread", "re": "\\bspreads?\\b", "cs": false, "t": "Spread", "d": "The points a favorite must win by (or an underdog can lose by) for the bet to win, like -5.5."}, {"id": "ml", "re": "\\bmoneylines?\\b|\\bML\\b", "cs": false, "t": "Moneyline", "d": "Just pick who wins the game. No points involved."}, {"id": "total", "re": "\\bO/U\\b|\\bover/under\\b", "cs": false, "t": "Over/under (total)", "d": "A bet on whether the two teams' combined score lands over or under the number."}, {"id": "units", "re": "(?<![\\w.])[+\\-−]?\\d+(?:\\.\\d+)?u\\b|\\bunits?\\b", "cs": false, "t": "Units", "d": "A unit is your normal bet size. +8.8u means up 8.8 times that amount; -3u means down 3."}, {"id": "edge", "re": "\\bedges?\\b", "cs": false, "t": "Edge", "d": "The model's chance minus the chance the price implies. Plus means the bet is better than its price; minus means the book is asking too much."}, {"id": "implied", "re": "\\bimplie[sd]\\b|\\bimplied chance\\b", "cs": false, "t": "Implied chance", "d": "The chance of winning that a sportsbook's price works out to. -110 implies about 52%."}, {"id": "fair", "re": "\\bfair odds\\b|\\bfair price\\b", "cs": false, "t": "Fair odds", "d": "The price a bet would have if it matched the model's chance exactly. Getting a better price than fair is the goal."}, {"id": "vig", "re": "\\bno[- ]vig\\b|\\bvig\\b|\\bjuice\\b", "cs": false, "t": "Vig", "d": "The sportsbook's cut built into every price. No-vig means the price with that cut taken out."}, {"id": "prop", "re": "\\b(?:player )?props?\\b", "cs": false, "t": "Prop", "d": "A bet on one player's stat, like 60+ receiving yards or an anytime touchdown."}, {"id": "alt", "re": "\\balt(?:ernate)? (?:lines?|spreads?|totals?)\\b", "cs": false, "t": "Alt line", "d": "The same bet at a different number for a different price, like -10.5 instead of -5.5."}, {"id": "ladder", "re": "\\bladders?\\b|\\brungs?\\b", "cs": false, "t": "Ladder", "d": "The same stat at several numbers (40+, 50+, 60+), each its own bet with its own price. Each number is a rung."}, {"id": "lN", "re": "\\bL(?:3|5|10)\\b", "cs": true, "t": "L3 / L5 / L10", "d": "His last 3, 5 or 10 games."}, {"id": "proj", "re": "\\bproj(?:ected|ection)?\\b", "cs": false, "t": "Projection", "d": "The model's best guess for his number in this game."}, {"id": "push", "re": "\\bpushe[sd]\\b", "cs": false, "t": "Push", "d": "The result lands exactly on the line: no win, no loss, your stake comes back."}, {"id": "void", "re": "\\bvoid(?:ed|s)?\\b", "cs": false, "t": "Void", "d": "A leg that was cancelled, usually because the player didn't play. The parlay pays as if that leg was never there."}, {"id": "cashed", "re": "\\bcash(?:ed|es)\\b", "cs": false, "t": "Cashed", "d": "The bet won and paid out."}, {"id": "slip", "re": "\\b(?:bet)?slips?\\b", "cs": false, "t": "Slip", "d": "Your list of picked legs, ready to place at a sportsbook."}, {"id": "ftd", "re": "\\bfirst (?:TD|touchdown)(?: scorer)?\\b", "cs": false, "t": "First TD", "d": "Wins only if he scores the game's first touchdown."}, {"id": "atd", "re": "\\banytime (?:TD|touchdown)\\b", "cs": false, "t": "Anytime TD", "d": "Wins if he scores a touchdown at any point in the game."}, {"id": "clv", "re": "\\bCLV\\b|\\bclosing lines?\\b", "cs": false, "t": "Closing line", "d": "The last price before the game starts. Beating it over time is the clearest sign of good bets."}, {"id": "fade", "re": "\\bfade[sd]?\\b", "cs": false, "t": "Fade", "d": "Bet against it."}, {"id": "tail", "re": "\\btail(?:s|ed|ing)?\\b", "cs": false, "t": "Tail", "d": "Copy someone else's bet."}, {"id": "dog", "re": "\\bunderdogs?\\b|\\bdogs?\\b", "cs": false, "t": "Underdog", "d": "The team the book expects to lose. Underdog bets pay more because they win less often."}, {"id": "fav", "re": "\\bfavou?rites?\\b|\\bfavs?\\b", "cs": false, "t": "Favorite", "d": "The team the book expects to win. Favorite bets pay less because they win more often."}, {"id": "ppr", "re": "\\bPPR\\b", "cs": true, "t": "PPR", "d": "Fantasy scoring where every catch is worth 1 point."}, {"id": "dfs", "re": "\\bDFS\\b", "cs": true, "t": "DFS", "d": "Daily fantasy sports: pick a new fantasy lineup for one slate of games, under a salary cap."}, {"id": "books", "re": "\\b(?:FD|DK|HR)\\b", "cs": true, "t": "FD / DK / HR", "d": "FanDuel, DraftKings and Hard Rock, the three sportsbooks we compare."}],MAX=60,PER=3;

if(window.bsGloss)return;
if(!(window.CSS&&CSS.highlights&&window.Highlight))return;   // the marks are a CSS highlight: no page element is touched
var RX=T.map(function(t){try{return new RegExp(t.re,t.cs?'g':'gi')}catch(e){return null}}),cnt={},TERM=new Map();
var HL=new Highlight();CSS.highlights.set('bsgl',HL);
var SKIP='.alp,a,button,input,textarea,select,option,label,script,style,noscript,svg,canvas,code,pre,nav,.sitenav,.bsreel,#myslips,.bskey,.bsks,.bsglb,.bsauto,.bstour-tip,[contenteditable],[aria-hidden="true"],[role=button],[role=link],[onclick],title,h1,summary,.bnav,#bsbot,footer,.tabs,.mfc,.mfrow,.bssh,.lvln,.lvpx';
var seen=new WeakMap(),done=new WeakSet(),bub=null,openR=null;
function box(n){return n.closest('section,article,li,.card,.pc,.bqc,tr,details,p')||document.body}
function tidy(){HL.forEach(function(r){if(r.collapsed||!r.startContainer.isConnected){HL.delete(r);var k=TERM.get(r);if(k!=null)cnt[k]--;TERM.delete(r)}})}
// 12/17 (level.py): an every-week bettor gets no dotted words; switching back marks the page afresh
function pro(){return document.documentElement.getAttribute('data-level')==='pro'}
function scan(){if(pro()){HL.clear();TERM.clear();cnt={};done=new WeakSet();seen=new WeakMap();hide();return}tidy();if(HL.size>=MAX)return;var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
  if(done.has(n)||!n.nodeValue||!/\S+\s+\S+\s+\S+\s+\S/.test(n.nodeValue))return 2;var p=n.parentElement;if(!p||p.closest(SKIP))return 2;if(!p.getClientRects().length)return 3;return 1}});
  var n;while((n=w.nextNode())&&HL.size<MAX){done.add(n);var s=n.nodeValue,b=box(n.parentElement),used=seen.get(b);if(!used){used={};seen.set(b,used)}
    var from=0;while(HL.size<MAX){var best=null;
      for(var k=0;k<T.length;k++){if(!RX[k]||used[T[k].id]||(cnt[k]||0)>=PER)continue;RX[k].lastIndex=from;var m=RX[k].exec(s);if(m&&m[0].trim()&&(!best||m.index<best.i))best={i:m.index,l:m[0].length,k:k}}
      if(!best)break;used[T[best.k].id]=1;cnt[best.k]=(cnt[best.k]||0)+1;var r=new Range();r.setStart(n,best.i);r.setEnd(n,best.i+best.l);HL.add(r);TERM.set(r,best.k);from=best.i+best.l}}}
function hit(x,y){var f=null;HL.forEach(function(r){if(f)return;var q=r.getClientRects();for(var i=0;i<q.length;i++){var c=q[i];if(x>=c.left-3&&x<=c.right+3&&y>=c.top-4&&y<=c.bottom+4){f={r:r,c:c};return}}});return f}
function show(h){var t=T[TERM.get(h.r)];if(!t)return;if(!bub){bub=document.createElement('div');bub.className='bsglb';bub.setAttribute('role','tooltip');bub.setAttribute('aria-live','polite');document.body.appendChild(bub)}
  bub.innerHTML='<b></b><span></span><i></i>';bub.firstChild.textContent=t.t;bub.children[1].textContent=t.d;bub.hidden=false;
  var r=h.c,bw=bub.offsetWidth,bh=bub.offsetHeight,sx=scrollX,sy=scrollY,x=Math.max(10,Math.min(innerWidth-bw-10,r.left+r.width/2-bw/2)),up=r.top>bh+70;
  bub.className='bsglb '+(up?'up':'dn');bub.style.left=(x+sx)+'px';bub.style.top=(up?r.top+sy-bh-9:r.bottom+sy+9)+'px';bub.style.setProperty('--ax',Math.max(10,Math.min(bw-20,r.left+r.width/2-x-5))+'px');openR=h.r}
function hide(){if(bub)bub.hidden=true;openR=null}
document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.bsglb'))return;
  var h=(e.target.closest&&e.target.closest('a,button,input,select,textarea,label,[role=button],[role=link]'))?null:hit(e.clientX,e.clientY);
  if(h){e.preventDefault();e.stopPropagation();if(openR===h.r)hide();else show(h);return}
  hide();setTimeout(function(){try{scan()}catch(x){}},700)},true);
document.addEventListener('keydown',function(e){if(e.key==='Escape')hide()});
addEventListener('scroll',hide,{passive:true});
var go=function(){try{scan()}catch(e){}};var idle=window.requestIdleCallback||function(f){setTimeout(f,200)};
window.bsGloss={scan:go,terms:T,marks:function(){var o=[];HL.forEach(function(r){var c=r.getClientRects()[0];o.push({k:TERM.get(r),txt:r.toString(),x:c?c.left+c.width/2:null,y:c?c.top+c.height/2:null,el:r.startContainer.parentElement})});return o}};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){idle(go)});else idle(go);
addEventListener('load',function(){setTimeout(go,2500)});
document.addEventListener('bs-level',go);
})();
(function(){var K=[{"id": "good", "s": "i.ep, td.num.up, .edge.pos, b.e.up, b.pos, .bkt .best, .mup i, .dm, .rkc, .good > i", "w": "<i class=\"kd kg\"></i>", "t": "Green = good for the bet", "d": "Green always means it helps the bet: the model rates it better than the price, a soft matchup, a best price, or a win."}, {"id": "bad", "s": "i.en, td.num.dn, .edge.neg, b.e.dn, b.neg, .mup i, .dm, .rkc, .bad > i, small.bad", "w": "<i class=\"kd kr\"></i>", "t": "Red = against it", "d": "Red always means it works against the bet: the price is better than the model's chance, a tough matchup, or a loss."}, {"id": "pct", "s": "i.ep, i.en, td.num, .nums .edge, small.mp", "w": "<b class=\"kt\">66%</b>", "t": "chance it hits", "d": "The percentage is the model's chance the leg hits. 66% means it should hit about 2 times in 3."}, {"id": "edge", "s": "i.ep, i.en, td.num.up, td.num.dn, .nums .edge, b.e.up, b.e.dn", "w": "<b class=\"kt kgt\">+2</b>", "t": "edge: model vs price", "d": "The small + or - number is the edge: the model's chance minus the chance the price implies. Plus (green) = the model likes it more than the book does. Minus (red) = the book is asking too much."}, {"id": "star", "s": ".bpl > em", "w": "<b class=\"kt ksr\">★</b>", "t": "strongest leg", "d": "The star marks the strongest leg in that parlay: the best mix of chance and edge, with the fewest worries."}, {"id": "mbest", "s": ".pbt", "w": "<b class=\"kt kpill\">MODEL'S BEST</b>", "t": "Model's Best", "d": "Model's Best: legs that pass every one of the model's pick rules this week. Start here if you only read one thing."}, {"id": "risk", "s": ".bprk", "w": "<b class=\"kt kam\">SOME RISK</b>", "t": "amber = check news first", "d": "Amber/yellow means wait and check: a questionable player, a role or weather worry. Not a no, just read before you bet."}, {"id": "conf", "s": "span.cg", "w": "<b class=\"kt kpill kcg\">HIGH</b>", "t": "Confidence", "d": "Game confidence: green HIGH = the model's read on this game is solid, amber MEDIUM = some doubt, red LOW = lots of doubt. A LOW game can still have good legs, just fewer."}, {"id": "lean", "s": "span.lp", "w": "<b class=\"kt kout\">PASS-LEAN</b>", "t": "Pass / run lean", "d": "Pass-lean or run-lean is how the model expects that team to move the ball this game. Pass-lean helps passing and receiving overs, run-lean helps rushing overs."}, {"id": "match", "s": ".mup i, .dm, .rkc", "w": "<b class=\"kt kgrad\"><i></i><i></i><i></i></b>", "t": "matchup: green easy, red tough", "d": "Matchup colours: green = the defense gives up a lot of this stat (easy spot for an over), amber = middle of the pack, red = the defense shuts it down. #1 = gives up the most."}, {"id": "books", "s": ".bkt .best, .bks .best, .bk3 .best", "w": "<b class=\"kt kbest\">DK -105</b>", "t": "outlined = best price", "d": "FD, DK and HR are FanDuel, DraftKings and Hard Rock. The outlined price is the best one of the three: bet it there."}, {"id": "add", "s": "button.addmini, button.add, .addbs", "w": "<b class=\"kt kadd\">+</b>", "t": "add to slip", "d": "Tap + to put a leg on your slip. The slip shows the chance of the whole parlay and opens it at your sportsbook."}, {"id": "checks", "s": ".good > i, .bad > i", "w": "<b class=\"kt\"><span class=\"kgt\">✓</span> <span class=\"krt\">✗</span></b>", "t": "reasons for / against", "d": "Each ✓ is a reason the leg looks good, each ✗ a reason to worry. More ✓ than ✗ is what you want."}, {"id": "units", "s": "b.pos, b.neg | ^[+-−]?[0-9.]+u$", "w": "<b class=\"kt kgt\">+8.8u</b>", "t": "units won / lost", "d": "u = units: the profit or loss if you bet 1 unit on every leg. Green plus = made money, red minus = lost money."}, {"id": "hype", "s": ".leg > span.sc", "w": "<b class=\"kt kpill\">HYPE 99</b>", "t": "Hype score", "d": "Hype score (out of 99) is how loudly the usual mismatch charts push this over. High hype is often already in the price."}, {"id": "wx", "s": ".wx u", "w": "<b class=\"kt kam\">Weather game</b>", "t": "Weather game", "d": "Weather game: wind, rain, snow or deep cold at kickoff could cut passing and kicking, so the card leans to unders and run legs."}, {"id": "heat", "s": ".hcm.hot, .hcm.cold", "w": "<span class=\"hcm\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path fill=\"#F0641E\" d=\"M8.7.7c.4 2.6 4.3 4.5 4.3 8.7a5 5 0 0 1-10 0c0-2 1-3.2 2-4.2.1 1.3.6 2.1 1.4 2.4C6.1 5.1 6.9 2.4 8.7.7z\"/><path fill=\"#FFC53D\" d=\"M8.2 8.2c.3 1.2 1.9 1.9 1.9 3.5a2.2 2.2 0 0 1-4.4 0c0-1.5 1.8-2 2.5-3.5z\"/></svg><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path fill=\"none\" stroke=\"#3E9BE0\" stroke-width=\"1.5\" stroke-linecap=\"round\" d=\"M8 1.5v13M2.4 4.8l11.2 6.4M13.6 4.8 2.4 11.2M6.2 2.7 8 4.3l1.8-1.6M6.2 13.3 8 11.7l1.8 1.6\"/></svg></span>", "t": "hot / cold tonight", "d": "While his game is on: a flame means he is well ahead of our number for this point of the game, a snowflake means he is well behind it. It is what has happened so far, not a pick."}, {"id": "takeover", "s": ".nmu", "w": "<b class=\"kt kup\">&#8599;</b>", "t": "may pass the starter", "d": "Blue arrow: a backup tight end who may be passing the starter. He played about as many snaps last game, the starter's targets are falling and the defense is soft on tight ends. Open his row for the numbers."}];

if(window.bsKey)return;
var bar=null, sheet=null, shown='', ST='bs_key_min';
function has(s){var p=s.split(' | '),re=p[1]?new RegExp(p[1]):null;try{var a=document.querySelectorAll(p[0]);for(var i=0;i<a.length;i++){if(a[i].closest('.bskey,.bsks,template,.sitenav,#bsdrawer,.bsdrw'))continue;if(!re||re.test((a[i].textContent||'').trim()))return true}}catch(e){}return false}
function found(){var o=[];for(var i=0;i<K.length;i++)if(has(K[i].s))o.push(K[i]);
  // the pair always comes together: a page that shows one colour shows what the other means
  var ids=o.map(function(k){return k.id});if((ids.indexOf('good')>=0)!==(ids.indexOf('bad')>=0)){var m=ids.indexOf('good')<0?'good':'bad';for(var j=0;j<K.length;j++)if(K[j].id===m)o.splice(m==='good'?0:1,0,K[j])}
  return o}
function anchor(){var h=document.querySelector('main h1, .top h1, .tdhead h1, .sp h1, h1');if(!h)return null;
  // 12/25 (owner: "Name looks off"): a player or team page's name sits in a header card laid out as a grid; the Key dropped in after the
  // name took the next grid cell and squeezed the name into a thin column. There the Key goes under the whole card.
  var a=h.closest('.bbtop,.bsptop,.mast,.wkh,.tdhead,.pp>header')||h;if(a===h){var n=h.nextElementSibling;if(n&&n.tagName==='P')a=n}
  var m=a.nextElementSibling;if(!a.matches('.bsptop')&&m&&m.classList.contains('bsmore'))a=m;   // 12/19: a folded intro's More stays with its text; the Key comes after it, not before
  return a}
// 12/17 (level.py): a hand fold / unfold ('1' / '0') wins; with none it starts as the folded pill (12/27: the
// picks come first, one helper at a time), open only for someone who said they are new to it and has the site tour behind them. level.HEAD_JS
// asks the same before the first paint
function min(){try{var v=localStorage.getItem(ST);if(v==='1'||v==='0')return v==='1';if(document.documentElement.getAttribute('data-level')!=='new')return true;var t=localStorage.getItem('bs_tour');return !navigator.webdriver&&t!=='done'&&t!=='skip'}catch(e){return true}}
function setMin(v){try{localStorage.setItem(ST,v?'1':'0')}catch(e){}shown='';render()}
function openSheet(){var ks=found();if(!sheet){sheet=document.createElement('div');sheet.className='bsks';sheet.setAttribute('role','dialog');sheet.setAttribute('aria-modal','true');sheet.setAttribute('aria-label','What the colours and marks mean');
  sheet.addEventListener('click',function(e){if(e.target===sheet||e.target.closest('.kc'))sheet.hidden=true});document.body.appendChild(sheet);
  /* the page under an open sheet does not scroll (CSS above); every way of closing it sets hidden, so the lock follows that attribute */
  var lock=function(){document.documentElement.classList.toggle('bsks-on',!sheet.hidden)};
  if(window.MutationObserver)new MutationObserver(lock).observe(sheet,{attributes:true,attributeFilter:['hidden']});
  var y0=0;sheet.addEventListener('touchstart',function(e){y0=e.touches[0].clientY},{passive:true});
  sheet.addEventListener('touchmove',function(e){var w=e.target.closest&&e.target.closest('.kw');if(!w){e.preventDefault();return}
    var dy=e.touches[0].clientY-y0;if((dy>0&&w.scrollTop<=0)||(dy<0&&w.scrollTop+w.clientHeight>=w.scrollHeight-1))e.preventDefault()},{passive:false})}
  var hasPair=ks.some(function(k){return k.id==='good'});
  sheet.innerHTML='<div class="kw"><h2>What it all means</h2><p class="ksub">Only the marks on this page.</p>'+
   (hasPair?'<div class="kbig"><div class="g">Green<small>good for the bet</small></div><div class="r">Red<small>against the bet</small></div></div>':'')+
   '<dl>'+ks.filter(function(k){return k.id!=='good'&&k.id!=='bad'}).map(function(k){return '<dt>'+k.w+'</dt><dd><b>'+k.t+'.</b> '+k.d+'</dd>'}).join('')+'</dl>'+
   '<div class="kgd"><h3>How to read BetSweep</h3><p>Everything else on the site, one topic at a time.</p><div class="kgs"><a class="kgl" href="/guide/">Open the full guide</a></div></div>'+
   '<button type="button" class="kc">Got it</button></div>';
  guide()
  sheet.hidden=false;document.documentElement.classList.add('bsks-on');sheet.querySelector('.kw').scrollTop=0;var c=sheet.querySelector('.kc');if(c)c.focus({preventScroll:true})}
// 12/17 (page map): the "How to read BetSweep" page lives in this sheet too - its sections, fetched once from /guide/ when the sheet opens
var G=null;
function guide(){var box=sheet&&sheet.querySelector('.kgs');if(!box||location.pathname.indexOf('/guide/')===0)return;
  // a page's own reading notes (the boards' #keylist) lead, open
  var own=document.getElementById('keylist'),pre=own&&own.querySelector('dt')?'<details data-g="page" open><summary>Reading this page</summary><div class="kgb"><dl class="kgo">'+own.innerHTML+'</dl></div></details>':'';
  function fill(h){box.innerHTML=pre+(h||'')+'<a class="kgl" href="/guide/">Open the full guide</a>'}
  if(pre&&G===null)fill('');
  if(G!==null){fill(G);return}
  try{fetch('/guide/',{credentials:'same-origin'}).then(function(r){return r.ok?r.text():''}).then(function(t){if(!t)return;
    var d=new DOMParser().parseFromString(t,'text/html'),o='';
    [].forEach.call(d.querySelectorAll('.gd section[id]'),function(s){var h=s.querySelector('h2');if(!h)return;var t2=h.textContent;h.remove();
      o+='<details data-g="'+s.id+'"><summary>'+t2.replace(/[<&]/g,function(c){return c==='<'?'&lt;':'&amp;'})+'</summary><div class="kgb">'+s.innerHTML+'</div></details>'});
    G=o;fill(o)}).catch(function(){})}catch(e){}}
// owner 12/18 4:28 PM ("Do all of these": "Red = against it" opened Today): the everyday screens carry no key bar - the Parlay Builder,
// Today, Live, Tailgate, Fantasy, Messages and My BetSweep, any sport's too. The boards and the number pages keep it.
var OFF=/^\/(?:[a-z0-9]+\/)?(?:legs|today|live|tailgate|social|me|team|fantasy|messages|status)\/$/.test(location.pathname)||location.pathname==='/';
function render(){document.documentElement.classList.add('bsk');if(OFF){if(bar){bar.remove();bar=null}return}var ks=found(),sig=ks.map(function(k){return k.id}).join(',');if(!ks.length){if(bar){bar.remove();bar=null}shown='';return}
  if(sig===shown&&bar&&document.body.contains(bar))return;var a=anchor();if(!a)return;
  if(!bar){bar=document.createElement('div');bar.className='bskey';bar.setAttribute('role','note');bar.setAttribute('aria-label','Colour key');
    bar.addEventListener('click',function(e){if(e.target.closest('.kx')){setMin(true);return}if(e.target.closest('.km')){openSheet()}})}
  var SH=6,more=ks.length-SH;
  bar.innerHTML='<span class="kh">Key</span><span></span><button type="button" class="km">'+(min()?'Key':'What it all means')+'</button><button type="button" class="kx" aria-label="Fold the key">×</button><span class="kl">'+ks.slice(0,SH).map(function(k){return '<span class="ki'+(k.id==='good'||k.id==='bad'?' k0':'')+'">'+k.w+'<span>'+k.t+'</span></span>'}).join('')+(more>0?'<span class="ki kmore">+'+more+' more in What it all means</span>':'')+'</span>';
  bar.classList.toggle('min',min());
  // 12/18 (boardtop.py): on the boards' title card the folded pill sits in the card's top corner; the open bar goes under the card
  var into=min()&&a.classList&&a.classList.contains('bbtop')?a.querySelector('.hd'):min()&&a.classList&&a.classList.contains('bsptop')?a:null;   /* 12/27: and at the right end of every other page's title row (pagetop.py) */
  if(into){if(bar.parentNode!==into)into.appendChild(bar)}else if(bar.parentNode!==a.parentNode||bar.previousElementSibling!==a)a.parentNode.insertBefore(bar,a.nextSibling);shown=sig}
var t=0;function soon(){clearTimeout(t);t=setTimeout(render,250)}
window.bsKey={render:render,open:openSheet};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',render);else render();
addEventListener('load',function(){soon();setTimeout(render,2000);setTimeout(render,5000)});
document.addEventListener('click',function(e){if(!e.target.closest('.bskey,.bsks'))setTimeout(render,600)},true);
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&sheet&&!sheet.hidden)sheet.hidden=true});
document.addEventListener('bs-level',function(){shown='';render()});
})();
(function(){
if(window.bsTour)return;
var STEPS=[{"p":"/","t":[".pbhero h1"],"h":"Parlay Builder","x":"Home base. Every leg on today's slate, every sport, ranked by one thing: how likely it is to hit."},{"p":"/","t":[".eztiers"],"h":"Move through the steps","x":"Best, Good and Bigger payout legs, then Your slip with ready-made slips we built. Tap a step, swipe sideways, or use Next at the bottom."},{"p":"/","t":[".ezsec.cur .ez .ezc",".ez .ezc"],"go":"best","h":"Tap + to add a leg","x":"Tap Why on a leg to see why it made the list. Your slip builds at the bottom, then one tap sends it to FanDuel, DraftKings or Hard Rock."},{"p":"/","t":["#bssppill"],"h":"Pick your sport","x":"NFL, NBA, NHL, college and soccer. Switching keeps you on the same kind of page."},{"p":"/boards/","t":["section.card.bb .hd","section.card.bb",".apptabs a[href='/boards/']"],"h":"Matchup Boards","x":"Every game broken down: who has the edge, player props and stat graphs. Tap a stat to slide the line and see how often it hits."},{"p":"/today/","t":["#sitenav .brand .wmk","#sitenav .brand"],"h":"Tap the logo for Today","x":"The BetSweep logo at the top of every page brings you to Today, your game day on one page."},{"p":"/today/","t":["#tx","#sweep"],"h":"Today: your game day","x":"It changes with the clock. How many games are on, the Daily Sweep, the best legs you can still bet, live scores, how yesterday's picks did, and news that just moved a leg."},{"p":"/today/","t":["#sweep .swtop","#sweep h2"],"h":"The Daily Sweep","x":"Our best slip of the day from every sport, around +300 ($10 wins about $30). Tap to tail it at your book. Every result goes on the record."},{"p":"/team/","t":["#sleeperBox",".tm-wrap .panel",".apptabs a[href='/team/']"],"h":"Fantasy","x":"Type your Sleeper username (or build your team by hand) to grade it: your best lineup, your chance to win this week and the swap that matters. No password."},{"p":"/live/","t":["#lv > section.lg2:not(.hub)","#lv > section","#lv",".apptabs a[href='/live/']"],"h":"Games","x":"Live scores for today's games with the legs to watch in each one, and your slip graded leg by leg as it happens."},{"p":"/me/","t":["#import",".apptabs a[href='/me/']"],"h":"Already bet on FanDuel?","x":"Screenshot your slip and add it here. We track every leg live and grade it for you. It's the fastest way to use BetSweep."},{"p":"/social/","t":[".pltabs[data-tl4]",".soc article.hcard",".apptabs a[href='/social/']"],"h":"Tailgate","x":"On your phone, the BS logo at the bottom opens this. For You is what bettors are posting right now. Tap + to post a take or your slip, and follow people to fill your Following tab."},{"p":"","t":["button.menu"],"h":"Everything else is in the menu","x":"Ask BetSweep about any player or team, plus game lines at three books, news, players and teams, fantasy tools and our full record."},{"p":"","t":["#bsacct .in","#bsacct","button.menu"],"h":"Save your slips","x":"Sign in free to keep your slips on every device and get a ping when a leg hits. You can do it any time."}],N=STEPS.length,K='bs_tour',d=document,w=window,root=d.documentElement,q=location.search;
function get(){try{return localStorage.getItem(K)}catch(e){return null}}
function put(v){try{localStorage.setItem(K,String(v))}catch(e){}}
function track(n,p){try{if(w.bsTrack)bsTrack(n,p||{})}catch(e){}}
function path(){return location.pathname.replace(/index\.html$/,'')}
function vis(e){if(!e)return false;var r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'}
function find(s){for(var i=0;i<s.t.length;i++){var l=d.querySelectorAll(s.t[i]);for(var j=0;j<l.length;j++)if(vis(l[j]))return l[j]}return null}
function been(){try{var L=localStorage;if(L.getItem('bs_legs_intro')||L.getItem('bs_start_done'))return true;var f=L.getItem('bs_first');
  if(f&&(f==='old'||f!==new Date().toDateString()))return true;
  for(var i=0;i<L.length;i++){var k=L.key(i);if(/^bs_slips_w|^bs_xslips|^sb-.*-auth-token$/.test(k))return true}}catch(e){return true}return false}
var veil,hole,card,pill,cur=-1,tgt=null,raf=0;
function clear(){cancelAnimationFrame(raf);[veil,hole,card,pill].forEach(function(e){e&&e.parentNode&&e.parentNode.removeChild(e)});veil=hole=card=pill=null;tgt=null;root.classList.remove('bstouring')}
function el(t,c,h){var e=d.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function shutIntro(){try{localStorage.setItem('bs_legs_intro','1');localStorage.setItem('bs_start_done','1')}catch(e){}var b=d.getElementById('bsstart');if(b)b.hidden=true;var p=d.querySelector('.pbintro');if(p)p.hidden=true}
// The site zooms every child of <body> 1.1x on a phone (BIGGER_CSS), and browsers disagree on how they measure a box inside it:
//   0: Chrome gives the box as it is on screen;
//   1: Chromium without standardized zoom gives it unzoomed (scale by the zoom);
//   2: iPhone Safari gives it unzoomed AND counts the page's scroll unzoomed, so the light rose by a tenth of the scroll: right at the
//      top of a page, up a row on the Builder's steps, off the screen on Live (owner's screenshots 12/18 and 12/19).
// rect() works out which one this browser is by asking it what sits just inside each candidate's edges (elementsFromPoint is in screen
// pixels in every browser) and keeps the answer. zf() is the old probe, used only until a page has given an answer.
var ZF=null,ZM=null,ZS=0,off=0;
function zf(){if(ZF!==null)return ZF;ZF=0;try{var o=el('div'),i=el('div');o.style.cssText='position:absolute;left:0;top:0;visibility:hidden;pointer-events:none';
  i.style.cssText='width:100px;height:10px';o.appendChild(i);d.body.appendChild(o);var z=zoomOf(i),wd=i.getBoundingClientRect().width;d.body.removeChild(o);
  if(z>1.01&&Math.abs(wd-100)<Math.abs(wd-100*z))ZF=1}catch(e){}return ZF}
function zoomOf(e){var z=1;for(;e&&e.nodeType===1;e=e.parentElement){var v=parseFloat(getComputedStyle(e).zoom);if(v>0&&v!==1)z*=v}return z}
function box(t,l,wd,h){return{top:t,left:l,width:wd,height:h,bottom:t+h,right:l+wd}}
function ways(r,z){var sx=w.scrollX||w.pageXOffset||0,sy=w.scrollY||w.pageYOffset||0;
  return[box(r.top,r.left,r.width,r.height),box(r.top*z,r.left*z,r.width*z,r.height*z),
    box((r.top+sy)*z-sy,(r.left+sx)*z-sx,r.width*z,r.height*z)]}
// a way is right when the target is under all four edges of its box, just inside (a wrong way is off by 10% of the box's place or
// of the scroll, so at least one edge misses); edges off the screen are not asked, and three must be asked
function hits(e,b){if(!d.elementsFromPoint)return false;var mx=b.left+b.width/2,my=b.top+b.height/2,
  P=[[b.left+4,my],[b.right-4,my],[mx,b.top+4],[mx,b.bottom-4]],n=0;
  for(var k=0;k<4;k++){var x=P[k][0],y=P[k][1];if(x<1||y<1||x>innerWidth-1||y>innerHeight-1)continue;n++;
    var l=d.elementsFromPoint(x,y),on=false;for(var i=0;i<l.length&&!on;i++)on=l[i]===e||e.contains(l[i]);if(!on)return false}
  return n>=3}
function rect(e){var r=e.getBoundingClientRect(),z=zoomOf(e);if(z===1)return r;var c=ways(r,z),sy=w.scrollY||w.pageYOffset||0;
  // ways 1 and 2 only part once the page is scrolled, so an answer found at the top is asked again further down
  if(ZM===null||(!ZS&&sy>40)){for(var i=0;i<3;i++)if(hits(e,c[i])){ZM=i;ZS=sy>40?1:0;break}}
  return c[ZM===null?zf():ZM]}
// owner 12/18: the card sits right under what is lit (or right over it when there is no room below), not at a fixed edge
function fit(){if(!card)return;
  if(!tgt||!hole){card.style.top=card.style.bottom='';card.className=card.className.replace(/ (top|bot|mid)/g,'')+' mid';return}
  // the page drew the target again (Live redraws its cards as scores come in): a node that has left the page measures 0,0 and the
  // light went to the top left corner (owner's screenshot 12/19), so find the stop's target again
  if(!tgt.isConnected&&cur>=0){var nt=find(STEPS[cur]);if(!nt)return;tgt=nt}
  var r=rect(tgt);   // the page moved it off screen and kept it there (the Boards move a game that has started to the end): light the stop's first match again, the visitor can't scroll
  if(r.bottom<0||r.top>innerHeight){if(++off>20){off=0;if(cur>=0)tgt=find(STEPS[cur])||tgt;bring(tgt);r=rect(tgt)}}else off=0;
  var pad=6,ht=r.top-pad,hb=r.bottom+pad;hole.style.top=ht+'px';hole.style.left=(r.left-pad)+'px';hole.style.width=(r.width+2*pad)+'px';hole.style.height=(hb-ht)+'px';
  var bar=d.querySelector('.apptabs'),floor=Math.min(innerHeight,bar&&bar.getBoundingClientRect().height?bar.getBoundingClientRect().top:innerHeight),ch=card.offsetHeight,gap=12;
  if(hb+gap+ch<=floor-8){card.style.top=Math.max(8,hb+gap)+'px';card.style.bottom='auto'}
  else if(ht-gap-ch>=8&&ht-gap<=floor){card.style.top=(ht-gap-ch)+'px';card.style.bottom='auto'}
  else{card.style.top='';card.style.bottom=''}}
// the light follows its target every frame while a stop is up: sticky bars, a header that slides away and the Builder's sideways
// steps all move things without a scroll event
function follow(){fit();if(card&&hole)raf=requestAnimationFrame(follow)}
function place(){cancelAnimationFrame(raf);raf=requestAnimationFrame(follow)}
// owner 12/18 ("lock movement and just be allowed to press the buttons on the popup"): while a card is up the page does not scroll
// by touch, wheel or keys, and a tap off the card does nothing; the tour scrolls the page itself to bring each stop into view
function lockEv(e){if(root.classList.contains('bstouring')&&e.cancelable)e.preventDefault()}
function lockKey(e){if(root.classList.contains('bstouring')&&/^(ArrowUp|ArrowDown|PageUp|PageDown|Home|End| )$/.test(e.key)&&!(card&&card.contains(e.target)&&e.key===' '))e.preventDefault()}
addEventListener('touchmove',lockEv,{passive:false});addEventListener('wheel',lockEv,{passive:false});addEventListener('keydown',lockKey);
// bring a stop into view: its top about a sixth of the way down, under the header, so the card fits below it
function bring(t){var r=rect(t);if(r.top>=70&&r.bottom<=innerHeight*0.5)return;var y=r.top-Math.max(110,innerHeight/6);
  if(getComputedStyle(t).position==='fixed')return;function by(v){try{scrollBy({top:v,left:0,behavior:'instant'})}catch(e){scrollBy(0,v)}}by(y);
  // the Builder's sport and step rows stick to the top: a leg is brought to rest under them, not behind them (12/27: the legs start higher up)
  var S=t.closest('.ezsec')&&d.querySelector('.eztiers');if(S){var o=rect(S).bottom+12-rect(t).top;if(o>0)by(-o)}}
function end(how){var at=cur;clear();cur=-1;if(how==='done'){put('done');track('tour_done',{})}else{put('skip');track('tour_skip',{at:at,how:how||'x'})}}
function welcome(){clear();shutIntro();root.classList.add('bstouring');veil=el('div','bstour-veil');d.body.appendChild(veil);
  card=el('div','bstour-card welcome mid','<button type="button" class="x" aria-label="Close">\u00d7</button><h3>Welcome to BetSweep \ud83d\udc4b</h3>'+
   '<p>Picks and parlays for NFL, NBA, NHL, college and soccer, priced at FanDuel, DraftKings and Hard Rock. Take a one-minute tour?</p>'+
   '<div class="wl"><p class="q">How much do you bet?</p><div class="bslv" data-from="tour" role="radiogroup" aria-label="How much do you bet?"><button type="button" role="radio" aria-checked="false" data-lv="new"><b>I\'m new to it</b><i>Explain the words and the odds as I go</i></button><button type="button" role="radio" aria-checked="false" data-lv="mid"><b>Now and then</b><i>Keep it simple, show me the best legs</i></button><button type="button" role="radio" aria-checked="false" data-lv="pro"><b>Every week</b><i>Less explaining, more numbers</i></button></div></div>'+
   '<div class="wb"><button type="button" class="nx go">Show me around</button><button type="button" class="bk been">I\u2019ve been here before</button></div>');
  card.setAttribute('role','dialog');card.setAttribute('aria-modal','true');card.setAttribute('aria-label','Welcome to BetSweep');d.body.appendChild(card);
  function mark(){var v='';try{v=localStorage.getItem('bs_level')||''}catch(e){}card.querySelectorAll('[data-lv]').forEach(function(b){var on=b.dataset.lv===v;b.classList.toggle('on',on);b.setAttribute('aria-checked',on)})}
  card.querySelector('.bslv').addEventListener('click',function(e){var b=e.target.closest('[data-lv]');if(!b)return;if(w.bsLevel)bsLevel.set(b.dataset.lv,'tour');else try{localStorage.setItem('bs_level',b.dataset.lv)}catch(x){}mark()});mark();
  card.querySelector('.go').onclick=function(){track('tour_start',{});go(0)};
  card.querySelector('.been').onclick=function(){end('been');back()};
  card.querySelector('.x').onclick=function(){end('x')};
  track('tour_shown',{page:path()})}
function back(){clear();root.classList.add('bstouring');veil=el('div','bstour-veil');d.body.appendChild(veil);
  var si=d.querySelector('#bsacct .in');
  card=el('div','bstour-card mid','<h3>Welcome back</h3><p>Sign in to bring your saved slips and picks over to this device. Replay the tour any time from How it works on the Parlay Builder.</p>'+
   '<div class="tf"><span class="tsp"></span><button type="button" class="bk ok">Not now</button>'+(si?'<button type="button" class="nx in">Sign in</button>':'')+'</div>');
  d.body.appendChild(card);card.querySelector('.ok').onclick=clear;
  var b=card.querySelector('.in');if(b)b.onclick=function(){clear();var s=d.querySelector('#bsacct .in');if(s)s.click()}}
function go(n){if(n>=N){finish();return}if(n<0)n=0;var s=STEPS[n];put(n);
  if(s.p&&s.p!==path()){location.href=s.p;return}
  show(n)}
function show(n){var s=STEPS[n];clear();cur=n;root.classList.add('bstouring');shutIntro();
  if(s.go==='best'){var a=d.querySelectorAll('.eztiers a[data-t]');for(var i=0;i<a.length;i++)if(a[i].dataset.t!=='ready'&&vis(a[i])){a[i].click();break}}
  setTimeout(function(){
  tgt=find(s);
  if(tgt){bring(tgt);veil=el('div','bstour-veil hole');hole=el('div','bstour-hole')}else{veil=el('div','bstour-veil')}
  d.body.appendChild(veil);if(hole)d.body.appendChild(hole);
  var dots='';for(var i=0;i<N;i++)dots+='<i'+(i<=n?' class="on"':'')+'></i>';
  card=el('div','bstour-card bot','<span class="tn">'+(n+1)+' of '+N+'</span><h3>'+esc(s.h)+'</h3><p>'+esc(s.x)+'</p>'+
    '<div class="tf"><button type="button" class="sk">Skip tour</button><span class="tsp"></span>'+(n?'<button type="button" class="bk">Back</button>':'')+
    '<button type="button" class="nx">'+(n===N-1?'Finish':'Next')+'</button></div><div class="dots">'+dots+'</div>');
  card.setAttribute('role','dialog');card.setAttribute('aria-label',s.h);d.body.appendChild(card);
  card.querySelector('.nx').onclick=function(){go(n+1)};var bk=card.querySelector('.bk');if(bk)bk.onclick=function(){go(n-1)};
  card.querySelector('.sk').onclick=function(){end('skip')};
  place();
  track('tour_step',{n:n+1})},s.go?260:60)}
function finish(){clear();cur=-1;put('done');track('tour_done',{});root.classList.add('bstouring');veil=el('div','bstour-veil');d.body.appendChild(veil);
  card=el('div','bstour-card mid','<h3>You\u2019re all set \u2705</h3><p>Start with today\u2019s best legs, or tail the Daily Sweep. Replay it any time from How it works on the Parlay Builder.</p>'+
   '<div class="tf"><span class="tsp"></span><button type="button" class="bk ok">Close</button><button type="button" class="nx b">Start building</button></div>');
  d.body.appendChild(card);card.querySelector('.ok').onclick=clear;card.querySelector('.b').onclick=function(){clear();if(path()!=='/')location.href='/'}}
function paused(n){clear();pill=el('div','bstour-pill','<span>Tour paused</span><button type="button" class="r">Resume</button><button type="button" class="e">End</button>');d.body.appendChild(pill);
  pill.querySelector('.r').onclick=function(){go(n)};pill.querySelector('.e').onclick=function(){cur=n;end('paused')}}
function menuLink(){var c=d.querySelector('.pbintro .pbcard'),ok=c&&c.querySelector('.pbok');if(!ok||c.querySelector('.pbtour'))return;
  var a=el('button','pbtour','Take the full site tour');a.type='button';a.onclick=function(){if(w.bsLegsIntro)bsLegsIntro.shut();welcome()};ok.parentNode.insertBefore(a,ok)}
w.bsTour={start:welcome,go:go,end:end};
function boot(){menuLink();
  if(/^\/b\//.test(path()))return;
  if(/[?&]tour=1(&|$)/.test(q)){welcome();return}
  var s=get(),n=parseInt(s,10);
  if(s!==null&&!isNaN(n)&&n>=0&&n<N){var st=STEPS[n];if(!st.p||st.p===path())show(n);else paused(n);return}
  if(s!==null||navigator.webdriver||/[?&]notour(&|=|$)/.test(q))return;
  if(been()){put('skip');return}
  if(1)offer();else welcome()}
// 12/24, FIRST = "bar": the offer is one thin bar under the header and the page under it is open. The Builder's intro is not counted as
// seen (been() would then end the offer on the next page); bs_tour_bar counts the pages it has shown on.
function offer(){var n=0;try{n=+localStorage.getItem('bs_tour_bar')||0}catch(e){}
  if(n>=3){put('skip');return}
  try{localStorage.setItem('bs_tour_bar',String(n+1))}catch(e){}
  var a=d.querySelector('nav.pltabs')||d.querySelector('nav.sptabs')||d.getElementById('sitenav');if(!a||d.querySelector('.bstour-bar'))return;
  var b=el('div','bstour-bar','<span><b>New here?</b> '+(path()==='/'?'Tap + on a leg you like.':'See how it works.')+'</span><button type="button" class="go">'+(path()==='/'?'Full tour':'Take the tour')+'</button><button type="button" class="x" aria-label="No thanks">\u00d7</button>');
  b.setAttribute('role','region');b.setAttribute('aria-label','New to BetSweep');
  var nx=a.nextElementSibling;while(nx&&nx.tagName==='SCRIPT')nx=nx.nextElementSibling;a.parentNode.insertBefore(b,nx);
  b.querySelector('.go').onclick=function(){b.parentNode&&b.parentNode.removeChild(b);welcome()};
  b.querySelector('.x').onclick=function(){b.parentNode&&b.parentNode.removeChild(b);put('skip');track('tour_skip',{at:-1,how:'bar'})};
  track('tour_offer_shown',{page:path(),n:n+1});if(path()==='/')tip(b)}
// 12/28 (owner: "I like a short thing", and "it's good to have the long thing we made"): the Builder's bar is itself the first half of a
// two-line guide. The first leg added swaps it for one small tip above the slip bar; the full tour stays a tap away on both and in How it works.
function tip(b){var B=d.querySelector('.ezbar'),t=null,iv=setInterval(function(){
    if(get()!==null&&!t){clearInterval(iv);return}
    if(!t&&B&&vis(B)){if(b.parentNode)b.parentNode.removeChild(b);put('skip');
      t=el('div','bstour-tip','<span><b>That\u2019s your slip.</b> Add more, or tap the bet button. We save it when your sportsbook opens. <button type="button" class="ft">Full tour</button></span><button type="button" class="x" aria-label="Got it">\u00d7</button>');
      t.setAttribute('role','status');B.insertBefore(t,B.firstChild);track('tip_shown',{});
      t.querySelector('.x').onclick=function(e){e.stopPropagation();off('close')};t.querySelector('.ft').onclick=function(e){e.stopPropagation();off('tour');welcome()};
      B.addEventListener('click',function(e){if(e.target.closest('.ezgo'))off('review')},true)}
    else if(t&&!t.parentNode)clearInterval(iv)},250);
  function off(a){if(t&&t.parentNode){t.parentNode.removeChild(t);track('tip',{a:a})}clearInterval(iv)}}
function wait(t){var g=d.getElementById('bssting');if(g&&!/\bout\b/.test(g.className)&&t<7000){setTimeout(function(){wait(t+250)},250);return}boot()}
if(d.readyState==='loading')d.addEventListener('DOMContentLoaded',function(){setTimeout(function(){wait(0)},300)});else setTimeout(function(){wait(0)},300);
})();

(function(){
  var framed = false; try { framed = window.top !== window.self && window.parent.location.origin === location.origin; } catch(e){}
  if(framed){
    /* this page is the one in the sheet. (Its <head> has already put the furniture away; a page built before 11/28 does it now.) */
    document.documentElement.classList.add('bsembed');
    /* a link to another page of the site takes the whole window there. On window, so every handler on the page has had its say first:
       a tap the page handled itself (a price added to the slip, a name opening a sheet) has been taken and is left alone. */
    window.addEventListener('click', function(ev){ if(ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      var a = ev.target.closest && ev.target.closest('a[href]'); if(!a || a.target === '_blank') return; var u; try { u = new URL(a.href, location.href); } catch(e){ return; }
      if(u.origin !== location.origin || (u.pathname === location.pathname && u.search === location.search)) return;   /* another site opens as it would; a jump within this page stays in the frame */
      ev.preventDefault();
      /* a link to the very page the sheet lies over (a preview's "Matchup board", opened from the boards): the sheet steps aside, nothing reloads */
      var tp = null; try { tp = window.top.location; } catch(e){}
      if(tp && u.pathname === tp.pathname && u.search === tp.search){ try { window.parent.postMessage({bsPeek: 'close', hash: u.hash || ''}, location.origin); } catch(x){} return; }
      try { window.top.location.href = u.href; } catch(e){ location.href = u.href; } });
    document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !document.querySelector('.pshov, .bsdrov')) try { window.parent.postMessage({bsPeek: 'close'}, location.origin); } catch(x){} });
    return; }
  var ov = null, from = null;
  function closeDom(){ if(!ov) return; ov.remove(); ov = null; document.documentElement.classList.remove('bspkopen'); var f = from; from = null; if(f && f.focus) try { f.focus({preventScroll: true}); } catch(e){} }
  function close(){ if(!ov) return; var mine = false; try { mine = !!(history.state && history.state.bsPk); } catch(e){} closeDom(); if(mine) try { history.back(); } catch(e){} }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function open(url, title, opener){ if(ov) closeDom(); from = opener || null;
    ov = document.createElement('div'); ov.className = 'bspkov';
    ov.innerHTML = '<div class="bspk" role="dialog" aria-modal="true" tabindex="-1" aria-label="' + esc(title) + '"><div class="bspkh"><b>' + esc(title) + '</b><a href="' + esc(url) + '">Open page</a><button type="button" class="bspkx" aria-label="Close">✕</button></div>'
      + '<div class="bspkb"><p class="bspkw">Loading ' + esc(title) + '…</p><iframe title="' + esc(title) + '" src="' + esc(url) + '"></iframe></div></div>';
    document.body.appendChild(ov); document.documentElement.classList.add('bspkopen');
    var box = ov.querySelector('.bspk'), fr = ov.querySelector('iframe'); fr.addEventListener('load', function(){ box.classList.add('in'); });
    try { history.pushState({bsPk: 1}, ''); } catch(e){} try { box.focus({preventScroll: true}); } catch(e){} }
  window.bsPeek = {open: open, close: close};
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t || !t.closest) return; var plain = !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey);
    if(ov){
      if(t === ov || t.closest('.bspkx')){ ev.preventDefault(); close(); return; }
      var full = t.closest('.bspkh a'); if(full && plain){ ev.preventDefault(); var mine = false; try { mine = !!(history.state && history.state.bsPk); } catch(e){} var u = full.href; closeDom(); if(mine) location.replace(u); else location.href = u; }   /* the page takes the sheet's history entry */
      return; }
    var a = t.closest('.vbtns a.vbtn, .gsw a.glnk, .tdlinks a[href^="/trends/?g="], .tdlinks a[href^="/dossier/"]'); if(!a || !plain || a.target === '_blank') return;
    var u2; try { u2 = new URL(a.href, location.href); } catch(e){ return; } if(u2.origin !== location.origin) return;
    var g = (u2.searchParams.get('g') || (u2.pathname.match(/\/dossier\/([A-Z]{2,3}-[A-Z]{2,3})\//) || [])[1] || '').replace('-', ' · ');
    ev.preventDefault(); open(u2.pathname + u2.search, (u2.pathname.indexOf('/trends/') === 0 ? 'Trends' : 'Breakdown') + (g ? ' · ' + g : ''), a); });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  document.addEventListener('keydown', function(e){ if(ov && e.key === 'Escape' && !document.querySelector('.pshov, .bsdrov')){ e.preventDefault(); close(); } });
  window.addEventListener('message', function(e){ if(!ov || e.origin !== location.origin || !e.data || e.data.bsPeek !== 'close') return;
    /* closed from inside. With a place on this page to go to (#SEA-SF): go there, unless it is the game the reader opened the sheet from - he is there already */
    var h = String(e.data.hash || ''), t = null, f0 = from; try { t = h.length > 1 ? document.getElementById(decodeURIComponent(h.slice(1))) : null; } catch(x){}
    close(); if(t && !(f0 && t.contains(f0))) setTimeout(function(){ try { location.hash = h; } catch(x){} }, 150); });
})();

(function(){
  if(window.bsImgView) return;
  var ov = null, from = null, file = null, fileFor = null;
  function isPic(a){ if(!a || a.hasAttribute('data-noview')) return false; var h = a.getAttribute('href') || '';
    if(!/\.(png|jpe?g|webp)([?#]|$)/i.test(h)) return false;
    try { var u = new URL(h, location.href); if(u.origin !== location.origin) return false; return a.hasAttribute('download') || /^\/(promo|img)\//.test(u.pathname); } catch(e){ return false; } }
  function nameOf(a, url){ var d = a && a.getAttribute('download'); if(d) return d; var f = String(url).split(/[?#]/)[0].split('/').pop() || 'betsweep.png'; return /^betsweep/i.test(f) ? f : 'betsweep-' + f; }
  function closeDom(){ if(!ov) return; ov.remove(); ov = null; file = null; fileFor = null; document.documentElement.classList.remove('bsivon'); var f = from; from = null; if(f && f.focus) try { f.focus({preventScroll: true}); } catch(e){} }
  function close(){ if(!ov) return; var mine = false; try { mine = !!(history.state && history.state.bsIv); } catch(e){} closeDom(); if(mine) try { history.back(); } catch(e){} }
  function open(url, name, opener){
    closeDom(); from = opener || document.activeElement; var abs = new URL(url, location.href).href;
    ov = document.createElement('div'); ov.className = 'bsiv'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Picture');
    var canFiles = !!(navigator.share && navigator.canShare);
    ov.innerHTML = '<div class="bsivbar"><button type="button" class="bsivx">Close</button></div>'
      + '<div class="bsivimg"><img alt="" src="' + abs.replace(/"/g, '%22') + '"></div>'
      + '<div class="bsivgo"><button type="button" class="bsivsh"' + (canFiles ? ' disabled' : ' hidden') + '>Share or save</button><a class="bsivdl" href="' + abs.replace(/"/g, '%22') + '" download="' + String(name).replace(/"/g, '') + '" data-noview="1"' + (canFiles ? ' hidden' : '') + '>Download</a></div>'
      + '<p class="bsivtip">On a phone, press and hold the picture to save it to Photos.</p>';
    document.body.appendChild(ov); document.documentElement.classList.add('bsivon');
    try { history.pushState({bsIv: 1}, ''); } catch(e){}
    try { ov.querySelector('.bsivx').focus({preventScroll: true}); } catch(e){}
    // the share sheet needs the picture as a file, handed over inside the tap itself - fetched now, so the button is ready when tapped
    if(canFiles){ var want = abs; fetch(abs).then(function(r){ if(!r.ok) throw 0; return r.blob(); }).then(function(b){
        if(!ov || want !== abs) return; var f = new File([b], name, {type: b.type || 'image/png'}), sh = ov.querySelector('.bsivsh');
        if(navigator.canShare({files: [f]})){ file = f; fileFor = abs; sh.disabled = false; } else { sh.hidden = true; ov.querySelector('.bsivdl').hidden = false; } }).catch(function(){ if(ov){ ov.querySelector('.bsivsh').hidden = true; ov.querySelector('.bsivdl').hidden = false; } }); }   // a phone that cannot share the file: Download (and the press-and-hold) instead
  }
  document.addEventListener('click', function(ev){
    if(ov && ov.contains(ev.target)){
      var t = ev.target;
      if(t.closest('.bsivx') || t === ov || t.classList.contains('bsivimg') || t.classList.contains('bsivbar')){ ev.preventDefault(); close(); return; }
      if(t.closest('.bsivsh')){ ev.preventDefault(); if(file) navigator.share({files: [file]}).catch(function(){}); return; }
      return; }
    if(ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var a = ev.target.closest && ev.target.closest('a[href]'); if(!isPic(a)) return;
    ev.preventDefault(); open(a.href, nameOf(a, a.href), a);
  }, true);
  document.addEventListener('keydown', function(ev){ if(ov && ev.key === 'Escape'){ ev.preventDefault(); close(); } });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  window.bsImgView = {open: function(u, n){ open(u, n || nameOf(null, u), null); }, close: close};
})();
(function(){
  if(window.bsShare) return;
  var PRIV = ["wager", "stake", "payout", "pays", "paid", "balance", "bankroll", "email", "user", "user_id", "uid", "account", "handle", "username", "notes", "private", "token", "session", "money"], TRK = new RegExp("^(utm_[a-z]+|fbclid|gclid|gbraid|wbraid|msclkid|mc_[a-z]+|igshid|ref|ref_src|src|sid|uid|user|email|token)$", 'i'), ov = null, done = null, from = null;
  function clean(t){ return String(t == null ? '' : t).replace(/\b[\w.+-]+@[\w-]+(\.[\w-]+)+\b/g, '').replace(/(https?:\/\/[^\s?#]+|\bbetsweep\.co[^\s?#]*)\?([^\s#]*)/gi, function(m, base, q){
      var keep = q.split('&').filter(function(p){ return p && !TRK.test(p.split('=')[0]); }); return base + (keep.length ? '?' + keep.join('&') : ''); }).replace(/[ \t]{2,}/g, ' ').trim(); }
  function safe(o){ if(Array.isArray(o)) return o.map(safe); if(!o || typeof o !== 'object') return o; var out = {};
    Object.keys(o).forEach(function(k){ if(PRIV.indexOf(String(k).toLowerCase()) < 0) out[k] = safe(o[k]); }); return out; }
  function canFiles(fs){ try { return !!(navigator.share && navigator.canShare && navigator.canShare({files: fs})); } catch(e){ return false; } }
  function shut(how){ if(!ov) return; var o = ov, d = done, f = from; ov = null; done = null; from = null; (o.__urls || []).forEach(function(u){ try { URL.revokeObjectURL(u); } catch(e){} });
    o.remove(); document.documentElement.classList.remove('bsshon'); if(f && f.focus) try { f.focus({preventScroll: true}); } catch(e){} if(d) d(how); }
  function esc(t){ return String(t == null ? '' : t).replace(/[&<>"']/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  function pic(files, o){
    o = o || {}; files = (files || []).filter(Boolean); if(!files.length) return Promise.resolve('cancel'); if(ov) shut('cancel');
    if(!document.getElementById('bsshcss')){ var stl = document.createElement('style'); stl.id = 'bsshcss'; stl.textContent = "html.bsshon{overflow:hidden} .bssh{position:fixed;inset:0;z-index:95;background:rgba(0,0,0,.88);display:flex;flex-direction:column;align-items:center;padding:calc(env(safe-area-inset-top,0px) + 10px) 14px calc(env(safe-area-inset-bottom,0px) + 14px);box-sizing:border-box;color:#fff} .bssh .bsshbar{width:100%;max-width:560px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex:none} .bssh h2{margin:0;font:inherit;font-weight:800;font-size:17px;color:#fff} .bssh .bsshx{font:inherit;font-weight:700;font-size:15px;min-height:44px;padding:0 16px;border-radius:999px;border:0;background:#fff;color:#0b0f15;cursor:pointer} .bssh .bsshimg{flex:1;min-height:0;width:100%;display:flex;align-items:center;justify-content:center;padding:10px 0;position:relative} .bssh .bsshimg img{max-width:100%;max-height:100%;object-fit:contain;border-radius:10px;box-shadow:0 10px 40px rgba(0,0,0,.5)} .bssh .bsshimg small{position:absolute;right:8px;bottom:16px;background:rgba(0,0,0,.7);border-radius:999px;padding:3px 9px;font-size:12px} .bssh .bsshsay{flex:none;width:100%;max-width:560px;margin:0;padding:0;list-style:none;font-size:13px;line-height:1.4;color:rgba(255,255,255,.86)} .bssh .bsshsay li{margin:0 0 3px} .bssh .bsshsay b{color:#fff} .bssh .bsshop{flex:none;width:100%;max-width:560px;display:flex;flex-direction:column;gap:2px;margin:4px 0 0} .bssh .bsshop label{display:flex;align-items:center;gap:10px;min-height:44px;font-size:14px;cursor:pointer} .bssh .bsshop input{width:22px;height:22px;flex:none;accent-color:#58CC91} .bssh .bsshsz{flex:none;width:100%;max-width:560px;display:flex;gap:6px;margin:0 0 8px;padding:4px;border-radius:12px;background:rgba(255,255,255,.12);box-sizing:border-box} .bssh .bsshsz button{flex:1;min-height:44px;border:0;border-radius:9px;background:transparent;color:#fff;font:inherit;font-weight:700;font-size:14px;cursor:pointer} .bssh .bsshsz button[aria-pressed=true]{background:#F1E8D7;color:#0D171E} .bssh .bsshgo{flex:none;width:100%;max-width:560px;display:flex;gap:8px;margin-top:8px} .bssh .bsshgo>*{flex:1;display:flex;align-items:center;justify-content:center;min-height:46px;border-radius:12px;font:inherit;font-weight:700;font-size:15px;cursor:pointer;box-sizing:border-box} .bssh .bsshok{border:0;background:#1493ff;color:#fff} .bssh .bsshok:disabled{opacity:.6;cursor:default} .bssh .bsshno{border:1px solid rgba(255,255,255,.35);color:#fff;background:transparent;flex:0 0 34%} .bssh button:focus-visible,.bssh input:focus-visible{outline:3px solid #fff;outline-offset:2px} @media (max-height:620px){.bssh .bsshsay{font-size:12px}}"; document.head.appendChild(stl); }
    return new Promise(function(res){
      done = res; from = document.activeElement; var st = {}; (o.opts || []).forEach(function(p){ st[p.k] = !!p.on; }); if(o.size) st.size = o.size;
      ov = document.createElement('div'); ov.className = 'bssh'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-labelledby', 'bsshh');
      ov.innerHTML = '<div class="bsshbar"><h2 id="bsshh">Share this picture?</h2><button type="button" class="bsshx">Cancel</button></div>'
        + ((o.sizes || []).length ? '<div class="bsshsz" role="group" aria-label="Picture size">' + o.sizes.map(function(z){ return '<button type="button" data-z="' + esc(z.k) + '" aria-pressed="' + (z.k === o.size) + '">' + esc(z.t) + '</button>'; }).join('') + '</div>' : '')
        + '<div class="bsshimg"><img alt="The picture you are about to share"></div>'
        + '<ul class="bsshsay"><li><b>On it:</b> ' + esc(o.shows || 'what you see above') + '.</li><li><b>Never on it:</b> your account, e-mail or balance' + ((o.opts || []).length ? '' : ', or what you bet') + '.</li></ul>'
        + ((o.opts || []).length ? '<div class="bsshop">' + o.opts.map(function(p){ return '<label><input type="checkbox" data-k="' + esc(p.k) + '"' + (p.on ? ' checked' : '') + '>' + esc(p.t) + '</label>'; }).join('') + '</div>' : '')
        + '<div class="bsshgo"><button type="button" class="bsshok"></button><button type="button" class="bsshno">Cancel</button></div>';
      function show(fs){ files = fs.filter(Boolean); (ov.__urls || []).forEach(function(u){ try { URL.revokeObjectURL(u); } catch(e){} }); ov.__urls = files.map(function(f){ return URL.createObjectURL(f); });
        var w = ov.querySelector('.bsshimg'), n = w.querySelector('small'); w.querySelector('img').src = ov.__urls[0]; if(n) n.remove();
        if(files.length > 1){ n = document.createElement('small'); n.textContent = '1 of ' + files.length + ' pictures'; w.appendChild(n); }
        var ok = ov.querySelector('.bsshok'); ok.disabled = false; ok.textContent = canFiles(files) ? 'Share' : 'Save picture'; ov.__files = files; }
      show(files); document.body.appendChild(ov); document.documentElement.classList.add('bsshon');
      try { ov.querySelector('.bsshok').focus({preventScroll: true}); } catch(e){}
      var turn = 0;   /* two quick taps: only the last drawing asked for is shown */
      function again(){ var ok = ov.querySelector('.bsshok'), mine = ov, my = ++turn; ok.disabled = true; Promise.resolve(o.redraw(Object.assign({}, st))).then(function(fs){ if(ov !== mine || my !== turn) return; if(fs && fs.length) show(fs); else ok.disabled = false; }, function(){ if(ov === mine && my === turn) ok.disabled = false; }); }
      ov.addEventListener('change', function(ev){ var b = ev.target; if(!b || !b.getAttribute || !b.getAttribute('data-k') || !o.redraw) return; st[b.getAttribute('data-k')] = b.checked; again(); });
      ov.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return;
        if(t.closest('.bsshx, .bsshno')){ shut('cancel'); return; }
        var z = t.closest('.bsshsz button'); if(z){ if(z.getAttribute('aria-pressed') === 'true' || !o.redraw) return; st.size = z.getAttribute('data-z'); [].forEach.call(ov.querySelectorAll('.bsshsz button'), function(q){ q.setAttribute('aria-pressed', q === z ? 'true' : 'false'); }); again(); return; }
        if(!t.closest('.bsshok') || t.closest('.bsshok').disabled) return; var fs = ov.__files;
        if(canFiles(fs)){ var d = {files: fs}; if(o.title) d.title = clean(o.title); if(o.text) d.text = clean(o.text);
          try { navigator.share(d).then(function(){ shut('shared'); }, function(){}); } catch(e){}   /* the phone's own sheet was closed: this one stays, so they can try again or cancel */
          return; }
        fs.forEach(function(f){ var a = document.createElement('a'), u = URL.createObjectURL(f); a.href = u; a.download = f.name; a.setAttribute('data-noview', '1'); document.body.appendChild(a); a.click(); a.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); });
        shut('saved'); });
    }); }
  document.addEventListener('keydown', function(ev){ if(ov && ev.key === 'Escape'){ ev.stopPropagation(); shut('cancel'); } }, true);
  /* the three pictures: the kit (gfx.py) and the drawings (PICS_JS) are fetched the first time one is made */
  var kitP = null;
  function script(src){ return new Promise(function(ok, no){ var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  function kit(){ return kitP || (kitP = (window.bsGfx ? Promise.resolve() : script('/s/brand/gfx-42ecbc6a82.js')).then(function(){ return window.bsSharePic ? null : script('/s/brand/sharepic-a2f6f868d4.js'); }).then(function(){
      return new Promise(function(ok){ var G = window.bsGfx, src = {lockupOld: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png'}; for(var k in (G.V3 || {})) src[k] = G.V3[k]; G.load(src, ok); }); })['catch'](function(e){ kitP = null; throw e; })); }
  function blob(c){ return new Promise(function(ok){ var qs = [0.95, 0.92, 0.88, 0.84]; (function go(i){ c.toBlob(function(b){ if(b && b.size > 600000 && i < qs.length - 1) return go(i + 1); ok(b); }, 'image/jpeg', qs[i]); })(0); }); }
  function make(kind, o, btn){
    if(btn) btn.disabled = true; var d = safe(o || {});
    return kit().then(function(A){ var c = window.bsSharePic[kind](d, A); window.__bsSharePic = c; if(!c) return 'cancel'; if(o && o.share === false) return c;
      return blob(c).then(function(b){ if(!b) return 'cancel'; var f = new File([b], 'betsweep-' + String(d.file || kind).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') + '.jpg', {type: 'image/jpeg'});
        return pic([f], {title: d.title || 'BetSweep', text: d.text || '', shows: c.__shows}); }); })
      .then(function(r){ if(btn) btn.disabled = false; return r; }, function(e){ if(btn) btn.disabled = false; try { console.warn(e); } catch(x){} return 'cancel'; }); }
  /* the CASHED picture on a page that does not carry wincard.py (Tailgate): the kit and the drawing are fetched on the first tap */
  function win(o, btn){ if(btn) btn.disabled = true; return (window.bsGfx ? Promise.resolve() : script('/s/brand/gfx-42ecbc6a82.js')).then(function(){ return window.bsWin ? null : script('/s/brand/wincard-ec91554c3b.js'); })
    .then(function(){ if(btn) btn.disabled = false; return window.bsWin.card(typeof o === 'function' ? o() : o, btn); }, function(){ if(btn) btn.disabled = false; return null; }); }
  window.bsShare = {pic: pic, win: win, clean: clean, safe: safe, make: make, kit: kit, close: function(){ shut('cancel'); }};
  /* the Report Card's button (build_results.py): the picture is drawn from the list on the page, line for line */
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.rcshare'); if(!b) return; var ul = document.querySelector('ul.rcard'); if(!ul) return;
    var rows = [].map.call(ul.querySelectorAll('li'), function(li){ var k = li.querySelector('.rc-k'), m = li.querySelector('.rc-v b'), s = li.querySelector('.rc-v small'), sc = s ? s.cloneNode(true) : null;
      if(sc) [].forEach.call(sc.querySelectorAll('a'), function(a){ a.remove(); });
      return {k: k ? k.textContent.trim() : '', v: m ? m.textContent.replace(/\s+/g, ' ').trim() : '', s: sc ? sc.textContent.replace(/\s+/g, ' ').trim() : ''}; }).filter(function(r){ return r.v; });
    var wk = b.getAttribute('data-w') || ''; make('report', {week: wk, rows: rows, file: 'report-card-week-' + wk, title: 'BetSweep Week ' + wk + ' Report Card',
      text: 'BetSweep Week ' + wk + ' Report Card: what the model got right and what it got wrong. betsweep.co/receipts/week' + wk + '/'}, b); });
})();

(function(){
  if(window.__bstk) return; window.__bstk = 1;
  var nav = document.getElementById('sitenav'); if(!nav || !window.fetch) return;
  var TAG = {"nfl":"NFL","nba":"NBA","cfb":"CFB","cbb":"CBB","nhl":"NHL","mlb":"MLB","epl":"EPL","bundesliga":"BUN","laliga":"LIGA","seriea":"SER A","mls":"MLS","ligue1":"LIG 1","ucl":"UCL","europa":"UEL","conference":"UECL","facup":"FA CUP","carabao":"EFL CUP","copadelrey":"COPA","dfbpokal":"POKAL","coppaitalia":"COPPA"}, ESPN = {"nfl":"football/nfl","nba":"basketball/nba","cfb":"football/college-football","cbb":"basketball/mens-college-basketball","nhl":"hockey/nhl","mlb":"baseball/mlb","epl":"soccer/eng.1","bundesliga":"soccer/ger.1","laliga":"soccer/esp.1","seriea":"soccer/ita.1","mls":"soccer/usa.1","ligue1":"soccer/fra.1","ucl":"soccer/uefa.champions","europa":"soccer/uefa.europa","conference":"soccer/uefa.europa.conf","facup":"soccer/eng.fa","carabao":"soccer/eng.league_cup","copadelrey":"soccer/esp.copa_del_rey","dfbpokal":"soccer/ger.dfb_pokal","coppaitalia":"soccer/ita.coppa_italia"}, LONG = {"nba":3.0,"nhl":3.2,"cbb":2.6,"cfb":4.0,"mlb":3.6,"nfl":3.7}, NFLX = {LA: 'LAR', WAS: 'WSH'}, SK = 'bs_tk';
  var G = null, SC = {}, busy = {}, box = null, gotAt = 0, timer = null;
  var T0 = Date.now(), TQ = /[?&]tknow=(\d{10,13})/.exec(window.__tkq || location.search);   /* ?tknow=<ms>: the row as it reads at that moment (tests); the Builder tidies its address before this runs, so a test keeps the query in window.__tkq */
  function now(){ return TQ ? +TQ[1] + (Date.now() - T0) : Date.now(); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function eday(t){ try { return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(t)).replace(/-/g, ''); } catch(e){ var d = new Date(t - 5 * 3600000); return d.getUTCFullYear() + String(d.getUTCMonth() + 1).padStart(2, '0') + String(d.getUTCDate()).padStart(2, '0'); } }
  function ab(sp, x){ x = String(x || '').toUpperCase(); return sp === 'nfl' ? (NFLX[x] || x) : x; }
  function key(g){ return g.sp + ':' + ab(g.sp, g.a) + '-' + ab(g.sp, g.h); }
  function sc(g){ return (g.id && SC[g.sp + '#' + g.id]) || SC[key(g)] || null; }
  /* 12/29, for the slips (livesend.py live()): what ESPN last said of the game of this sport that started at ko. 'in' = in play, 'post' = over
     (final, postponed, cancelled), '' = no word. Several games can share a start: any of them in play says 'in', and only all of them over says 'post',
     so a slip is never closed on another game's final. */
  window.bsGameSt = function(sp, ko){ var n = 0, inp = 0, post = 0; (G || []).forEach(function(g){ if(g.sp !== sp || Math.abs(g.ko - ko) > 60000) return; var s = sc(g); n++; if(s && s.st === 'in') inp++; else if(s && s.st === 'post') post++; });
    return inp ? 'in' : n && post === n ? 'post' : ''; };
  /* 12/30, for the board cards (livecard.py): what ESPN last said of one game -> {id: ESPN's, st, d: the clock, a, h: the score, A, H: whose} | null.
     By ESPN's id, else by the start and both teams' letters */
  window.bsGame = function(sp, id, gk, ko){ var w = String(gk || '').toUpperCase().split(/[^A-Z0-9&]+/), g = (G || []).filter(function(g){ return g.sp === sp && ((g.id && String(g.id) === String(id)) || (Math.abs(g.ko - ko) < 60000 && w.indexOf(String(g.a).toUpperCase()) >= 0 && w.indexOf(String(g.h).toUpperCase()) >= 0)); })[0], s = g && sc(g);
    return s ? {id: s.id, st: s.st, d: s.d, a: s.a, h: s.h, A: g.a, H: g.h} : null; };
  /* 12/31, for a Live page with nothing on (build_live.py, build_sport_pages.py): the sports with games in play -> [{sp, t: its short name, n, u: its Live page}] */
  window.bsOnNow = function(but){ var by = {}, o = []; (G || []).forEach(function(g){ var s = sc(g); if(g.sp === but || (window.bsHidden && bsHidden(g.sp)) || !s || s.st !== 'in') return; if(!by[g.sp]) o.push(by[g.sp] = {sp: g.sp, t: TAG[g.sp] || g.sp.toUpperCase(), n: 0, u: String(g.u).split('#')[0]}); by[g.sp].n++; }); return o.sort(function(a, b){ return b.n - a.n; }); };
  /* a game is worth asking ESPN about from ten minutes before kickoff until it is final (or its usual length plus an hour has passed) */
  function inWin(g, t){ var s = sc(g); if(s && s.st === 'post') return false; return t >= g.ko - 600000 && t < g.ko + ((LONG[g.sp] || 2.3) + 1) * 3600000; }
  function mine(){ var m = []; ['bs_xslip', 'bs_xnfl'].forEach(function(k){ try { var a = JSON.parse(localStorage.getItem(k) || '[]'); if(Array.isArray(a)) m = m.concat(a); } catch(e){} }); return m; }
  function hasLeg(g, legs){ return legs.some(function(l){ if(!l || (l.sp || 'nfl') !== g.sp) return false;
    var w = String(l.gk || '') + ' ' + String(l.g || ''), A = String(g.a).toUpperCase(), H = String(g.h).toUpperCase(), up = w.toUpperCase().split(/[^A-Z0-9]+/);
    if(up.indexOf(A) >= 0 && up.indexOf(H) >= 0) return true; return !!(l.ko && g.ko && Math.abs(l.ko - g.ko) < 60000 && (up.indexOf(A) >= 0 || up.indexOf(H) >= 0)); }); }
  function mount(){ if(box && box.isConnected) return box; box = document.createElement('div'); box.className = 'bstk'; box.id = 'bstk'; box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Live games'); box.hidden = true;
    nav.insertAdjacentElement('afterend', box); return box; }
  function show(h){ var b = mount(); if(!h){ b.hidden = true; b.innerHTML = ''; return; } if(b.innerHTML !== h) b.innerHTML = h; b.hidden = false; }
  function draw(){ if(!G) return; var t = now(), legs = mine(), on = [];
    G.forEach(function(g){ var s = sc(g); var m = s && s.st === 'in' && hasLeg(g, legs); if(s && s.st === 'in' && (m || !(window.bsHidden && bsHidden(g.sp)))) on.push({g: g, s: s, m: m}); });   /* 1/1/27 mysports.py: a sport turned off shows only a game with a leg of yours */
    on.sort(function(x, y){ return (y.m - x.m) || (x.g.ko - y.g.ko); });
    var h = on.length ? '<span class="bstk-l" aria-hidden="true"><i></i>Live</span><div class="bstk-r">' + on.map(function(o){ var g = o.g, s = o.s;
      return '<a href="' + esc(g.u) + '" aria-label="' + esc((TAG[g.sp] || g.sp.toUpperCase()) + ' ' + g.a + ' ' + s.a + ', ' + g.h + ' ' + s.h + ', ' + s.d + (o.m ? ', a leg in your slip' : '')) + '"><em>' + esc(TAG[g.sp] || g.sp.toUpperCase()) + '</em><b>' + esc(g.a) + '</b> ' + esc(s.a) + ' <b>' + esc(g.h) + '</b> ' + esc(s.h) + '<u>' + esc(s.d) + '</u>' + (o.m ? '<s title="A leg in your slip"></s>' : '') + '</a>'; }).join('') + '</div>' : '';
    show(h); try { sessionStorage.setItem(SK, JSON.stringify({at: Date.now(), h: h})); } catch(e){} }
  function ask(t){ var need = {};
    G.forEach(function(g){ if(ESPN[g.sp] && inWin(g, t)){ (need[g.sp] = need[g.sp] || {})[eday(g.ko)] = 1; } });
    var sps = Object.keys(need); if(!sps.length){ draw(); return false; }
    sps.forEach(function(sp){ Object.keys(need[sp]).forEach(function(d){ var k = sp + d; if(busy[k]) return; busy[k] = 1;
      var u = 'https://site.api.espn.com/apis/site/v2/sports/' + ESPN[sp] + '/scoreboard?dates=' + d + (sp === 'cbb' ? '&groups=50&limit=400' : sp === 'cfb' ? '&groups=80&limit=200' : '');
      fetch(u, {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ busy[k] = 0; if(!j) return;
        (j.events || []).forEach(function(ev){ var c = (ev.competitions || [])[0] || {}, st = ((c.status || ev.status || {}).type || {}), hm = null, aw = null;
          (c.competitors || []).forEach(function(x){ if(x.homeAway === 'home') hm = x; else aw = x; }); if(!hm || !aw) return;
          var o = {id: String(ev.id || ''), st: st.state, d: st.shortDetail || st.detail || '', a: aw.score, h: hm.score};
          SC[sp + '#' + ev.id] = o; SC[sp + ':' + String((aw.team || {}).abbreviation || '').toUpperCase() + '-' + String((hm.team || {}).abbreviation || '').toUpperCase()] = o; });
        draw(); try { window.dispatchEvent(new Event('bs-scores')); } catch(e){} }).catch(function(){ busy[k] = 0; }); }); });
    return true; }
  function tick(){ clearTimeout(timer); if(document.hidden) return; var t = now();
    if(!G || t - gotAt > 30 * 60000){ load(); return; }
    var live = ask(t); timer = setTimeout(tick, live ? 30000 : 5 * 60000); }
  function load(){ gotAt = now(); fetch('/live-games.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ G = j && Array.isArray(j.games) ? j.games : (G || []); tick(); }).catch(function(){ G = G || []; tick(); }); }
  try { var c = JSON.parse(sessionStorage.getItem(SK) || 'null'); if(c && c.h && Date.now() - c.at < 90000) show(c.h); } catch(e){}
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) tick(); });
  addEventListener('storage', function(e){ if(e.key === 'bs_xslip' || e.key === 'bs_xnfl') draw(); });
  document.addEventListener('bs-hide', function(){ draw(); try { window.dispatchEvent(new Event('bs-scores')); } catch(e){} });
  load();
})();

(function(){
  if(window.bsLiveCard) return;
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function $(c, s){ return c.querySelector(':scope > ' + s); }
  function txt(e){ return e ? e.textContent.trim() : ''; }
  /* the parts of the header the score takes over, as the page was built */
  function parts(c){ var h = $(c, '.hd.hmh'); if(!h) return null; var p = h.querySelectorAll('.score > .pt'), t = h.querySelector('.bbtop > span'), l = h.querySelector('.bbtop > b'), b = h.querySelector('.tline > b'); return p.length === 2 && t && l && b ? [p[0], p[1], t, l, b] : null; }
  function put(e, h){ if(e.__lc !== h){ e.innerHTML = h; e.__lc = h; } }
  function score(c, s){ var P = parts(c); if(!P) return; if(!s){ if(c.__was){ P.forEach(function(e, i){ e.innerHTML = c.__was[i]; e.__lc = null; }); c.__was = null; c.classList.remove('livehd', 'lva', 'lvb'); } return; }
    if(!c.__was) c.__was = P.map(function(e){ return e.innerHTML; });
    var first = txt($(c, '.hd.hmh').querySelector('.tm.a > b')).toUpperCase(), turned = first === String(s.H).toUpperCase(), x = turned ? s.h : s.a, y = turned ? s.a : s.h;      /* soccer lists the home side first */
    put(P[0], E(x)); put(P[1], E(y)); put(P[2], s.st === 'post' ? E(s.d || 'Final') : '<i class="lvt">LIVE</i>' + E(String(s.d).replace(' - ', ' '))); put(P[3], '');
    var w = document.createElement('i'); w.innerHTML = c.__was[4]; put(P[4], (/line/i.test(c.__was[3]) ? 'Line was ' : 'We had ') + E(w.textContent.trim()));
    c.classList.add('livehd'); c.classList.toggle('lva', +x > +y); c.classList.toggle('lvb', +y > +x); }
  function fold(c, on){ var b = $(c, '.pgb'); c.classList.toggle('inplay', on); if(!on){ if(b) b.remove(); c.classList.remove('pgo'); return; }
    var any = c.querySelector(':scope > .eplmk:not(.eplres):not(.eplq), :scope > .bbgl, :scope > .cfgap:not(.cbres)'); if(b || !any) return;
    var m = c.querySelectorAll(':scope > .cfmk > span > b'), t = m.length > 1 ? [txt(m[0]), txt(m[1])].filter(function(x){ return x && x !== '\u2014'; }) : [];
    b = document.createElement('button'); b.type = 'button'; b.className = 'pgb'; b.setAttribute('aria-expanded', 'false'); b.innerHTML = '<b>Before the game</b><span>' + (t.length === 2 ? E(t[0]) + ' \u00b7 total ' + E(t[1]) : 'lines and notes') + '</span>';
    any.insertAdjacentElement('beforebegin', b); }
  function mark(){ var V = window.BSLV, sp = window.bsLivePick && bsLivePick.sport ? bsLivePick.sport() : ''; if(!V || !sp || sp === 'nfl') return;
    [].forEach.call(document.querySelectorAll('section.card[data-ko]'), function(c){ var ko = +c.getAttribute('data-ko'); if(!ko || Date.now() < ko || c.classList.contains('done')){ if(c.classList.contains('inplay')){ score(c, null); fold(c, false); } return; }
      var s = window.bsGame ? bsGame(sp, c.getAttribute('data-gid'), c.getAttribute('data-gk'), ko) : null, over = !!(s && s.st === 'post');
      if(s && ((s.st !== 'in' && !over) || s.a == null || s.h == null || s.a === '' || s.h === '' || /postpon|cancel|delay|suspend/i.test(s.d))) s = null;
      if(over && !$(c, '.hd.hmh')) return;      /* rebuilt since: its final is already on it */
      var on = V.live(ko, sp) || !!s, ln = $(c, '.lvln'); if(ln && !$(c, '.lvgo')) ln.remove(); fold(c, on); score(c, on ? s : null); }); }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('.card > .pgb'); if(!b) return; e.preventDefault(); e.stopPropagation(); var o = b.parentNode.classList.toggle('pgo'); b.setAttribute('aria-expanded', String(o)); }, true);
  window.bsLiveCard = {mark: mark};
  function go(){ mark(); setInterval(mark, 15000); addEventListener('bs-scores', mark); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
(function(){
  if(window.bsHC) return;
  /* stat: [name for one, lead needed for hot, lag needed for cold (0: never cold), place in the player's row of numbers] */
  var K = {nba: {pts: ['points', 4, 6, 2], reb: ['rebounds', 3, 3, 3], ast: ['assists', 3, 3, 4], fg3: ['threes', 2, 2, 5]},
           nhl: {sog: ['shots', 2, 1.5, 2], pts: ['points', 1.5, 0, 3], blk: ['blocks', 2, 0, 4]},
           nfl: {recy: ['rec yards', 25, 8, 1], rush: ['rush yards', 20, 15, 2], rec: ['catches', 2, 1.5, 3], pass: ['pass yards', 50, 50, 4]}},
      SH = {points: 'pts', rebounds: 'reb', assists: 'ast', 'rec yards': 'rec yds', 'rush yards': 'rush yds', 'pass yards': 'pass yds'}, ONE = {rebounds: 'rebound', assists: 'assist', points: 'point', threes: 'three', shots: 'shot', blocks: 'block', catches: 'catch', reb: 'reb', ast: 'ast', pts: 'pt'},
      F = "<svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path fill=\"#F0641E\" d=\"M8.7.7c.4 2.6 4.3 4.5 4.3 8.7a5 5 0 0 1-10 0c0-2 1-3.2 2-4.2.1 1.3.6 2.1 1.4 2.4C6.1 5.1 6.9 2.4 8.7.7z\"/><path fill=\"#FFC53D\" d=\"M8.2 8.2c.3 1.2 1.9 1.9 1.9 3.5a2.2 2.2 0 0 1-4.4 0c0-1.5 1.8-2 2.5-3.5z\"/></svg>", S = "<svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path fill=\"none\" stroke=\"#3E9BE0\" stroke-width=\"1.5\" stroke-linecap=\"round\" d=\"M8 1.5v13M2.4 4.8l11.2 6.4M13.6 4.8 2.4 11.2M6.2 2.7 8 4.3l1.8-1.6M6.2 13.3 8 11.7l1.8 1.6\"/></svg>";
  function key(s){ s = String(s || ''); try { s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); } catch(e){} return s.toLowerCase().replace(/[^a-z ]/g, '').replace(/\s+(jr|sr|ii|iii|iv|v)$/, '').replace(/\s+/g, ' ').trim(); }
  function short(k){ var w = k.split(' '); return w[0].slice(0, 3) + ' ' + w.slice(1).join(' '); }
  function num(v){ var m = /-?\d+(\.\d+)?/.exec(String(v == null ? '' : v)); return m ? +m[0] : 0; }
  /* the share of the game played, from ESPN's own words: "5:15 - 4th", "End of 3rd", "Halftime"; null when they say nothing */
  function share(sp, d){ var L = {nba: [4, 12], nfl: [4, 15], nhl: [3, 20]}[sp], m, n, x; d = String(d || ''); if(!L) return null; if(/^half/i.test(d)) return .5; if(/\bOT|\dOT\b|\bSO\b|overtime|shootout/i.test(d)) return 1;
    m = /(\d+)(?:st|nd|rd|th)/i.exec(d); if(!m) return null; n = +m[1]; if(/^end/i.test(d)) return Math.min(1, n / L[0]); x = /(\d*):(\d\d)|(\d+\.\d)/.exec(d); if(!x) return null;
    return Math.max(0, Math.min(1, (n - (x[3] ? +x[3] / 60 : +x[1] + x[2] / 60) / L[1]) / L[0])); }
  function mark(c, v, p, el, playing){ if(p == null) return 0; var xp = p*el; if(el >= .125 && v >= 1.5*xp && v - xp >= c[1]) return 1; return c[2] && playing && el >= .45 && v <= .6*xp && xp - v >= c[2] ? -1 : 0; }
  /* who each team's plays say was hurt and has not come back, as "team first-letter last name" */
  function hurt(j){ var H = {}, D = j.drives || {}, L = (D.previous || []).concat(D.current ? [D.current] : []); L.forEach(function(d){ (d.plays || []).forEach(function(p){ String(p.text || '').replace(/[A-Z]{2,3}-(?:\d+-)?([A-Z])[A-Za-z']*\.\s?([^,;:]+?) (was injured during the play|has returned to the game)/g, function(z, a, n, w){ var k = a.toLowerCase() + ' ' + key(n); if(/^was/.test(w)) H[k] = 1; else delete H[k]; return z; }); }); }); return H; }
  /* P: {NBA athlete id | key(name): the player's row of numbers}. -> {same key: {m: the name's mark, s: {stat: mark}, k: the stat the name's mark is for, v: {stat: count}, x: {stat: where he should be by now}}} */
  function read(sp, j, P, el){ var C = K[sp], R = {}; if(!C || !j || !P || el == null) return R; var H = sp === 'nfl' ? hurt(j) : {}, last = {};
    if(sp !== 'nba') Object.keys(P).forEach(function(k){ var q = short(k); last[q] = q in last ? null : k; });      /* ESPN's Matt Hibner is our Matthew Hibner */
    function put(k, a, v, playing, ghost){ var p = P[k], r = R[k] = R[k] || {m: 0, s: {}, v: {}, x: {}}, top = 0; Object.keys(v).forEach(function(s){ var c = C[s], pj = p ? p[c[3]] : null; if(pj == null && ghost) pj = 0;
        r.v[s] = v[s]; r.x[s] = (pj || 0)*el; r.s[s] = p || !ghost ? mark(c, v[s], pj, el, playing) : el >= .125 && v[s] >= 2*c[1] ? 1 : 0; });
      r.m = 0; Object.keys(r.s).forEach(function(s){ var c = C[s], m = r.s[s], w = m > 0 ? (r.v[s] - r.x[s])/c[1]/(r.x[s] ? 1 : 2) + 100 : m < 0 ? (r.x[s] - r.v[s])/c[2] : 0; if(w > top){ top = w; r.m = m; r.k = s; } }); }
    ((j.boxscore || {}).players || []).forEach(function(t){ (t.statistics || []).forEach(function(g){ var L = g.labels || g.names || [], N = g.keys || []; (g.athletes || []).forEach(function(a){ var x = a.stats, A = a.athlete || {}, at = function(n, q){ var i = q ? N.indexOf(q) : -1; if(i < 0) i = L.indexOf(n); return i < 0 ? 0 : num(x[i]); }; if(!x || !x.length) return;
      if(sp === 'nba'){ var p = P[A.id]; if(p) put(String(A.id), a, {pts: at('PTS'), reb: at('REB'), ast: at('AST'), fg3: at('3PT')}, at('MIN') >= .6*(p[6] || 0)*el && at('MIN') > 0 && !a.ejected); return; }
      var k0 = key(A.displayName), k = P[k0] ? k0 : last[short(k0)] || (sp === 'nhl' ? '' : k0);
      if(sp === 'nhl'){ if(!k || /goal/i.test(g.name || g.text || '')) return; put(k, a, {sog: at('S', 'shotsTotal'), pts: at('G', 'goals') + at('A', 'assists'), blk: at('BS', 'blockedShots')}, at('TOI') >= 9*el); R[k0] = R[k]; return; }
      var f = k0.split(' '), ok = !H[f[0].charAt(0) + ' ' + f.slice(1).join(' ')], v = g.name === 'receiving' ? {rec: at('REC'), recy: at('YDS')} : g.name === 'rushing' ? {rush: at('YDS')} : g.name === 'passing' ? {pass: at('YDS')} : null; if(v){ put(k, a, v, ok, true); R[k0] = R[k]; } }); }); });
    return R; }
  function word(sp, s, v){ var w = K[sp][s][0]; return v === 1 ? ONE[w] || w : w; }
  function say(sp, r, s){ var x = r.x[s]; return (r.s[s] > 0 ? 'Hot: ' : 'Cold: ') + r.v[s] + ' ' + word(sp, s, r.v[s]) + (x ? ', we had him at ' + (x < .5 ? 'under 1' : 'about ' + Math.round(x)) + ' by now' : ''); }
  function ico(sp, r, s, n){ var m = r && r.s[s]; if(!m) return ''; var t = say(sp, r, s), w = word(sp, s, r.v[s]); return '<span class="hcm ' + (m > 0 ? 'hot' : 'cold') + '" role="img" title="' + t + '" aria-label="' + t + '">' + (m > 0 ? F : S) + (n ? '<b>' + r.v[s] + ' ' + (r.v[s] === 1 && ONE[SH[w]] || SH[w] || w) + '</b>' : '') + '</span>'; }
  window.bsHC = {key: key, share: share, read: read, stat: ico, name: function(sp, r, n){ return r && r.m ? ico(sp, r, r.k, n) : ''; },
    note: function(h){ var a = h.indexOf('hcm hot') >= 0, b = h.indexOf('hcm cold') >= 0; return a || b ? '<p class="hcn">' + (a ? '<span><i class="hcm">' + F + '</i>well ahead of our number so far</span>' : '') + (b ? '<span><i class="hcm">' + S + '</i>well behind it</span>' : '') + '</p>' : ''; }};

  /* ---- the boards ---- */
  var ST = {'rec yds': 'recy', 'rush yds': 'rush', rec: 'rec', 'pass yds': 'pass'}, NUM = null, asked = 0, G = {}, t0 = 0;
  function sport(){ return window.bsLivePick && bsLivePick.sport ? bsLivePick.sport() : ''; }
  function rows(sp, c){ var o = {}; if(!NUM) return o; if(sp === 'nfl'){ var w = c.id.split('-'); Object.keys(NUM.p || {}).forEach(function(n){ if(w.indexOf(NUM.p[n][0]) >= 0) o[key(n)] = NUM.p[n]; }); return o; }
    var g = (NUM.g || []).filter(function(g){ return String(g.id) === c.getAttribute('data-gid'); })[0]; if(!g) return o; if(sp === 'nba') return g.p; g.p.forEach(function(p){ o[key(p[0])] = p; }); return o; }
  function put(at, h){ var e = at.querySelector(':scope > .hcm'); if(!e && !h || e && at.__hc === h) return; if(e) e.remove(); if(h) at.insertAdjacentHTML('beforeend', h); at.__hc = h; }
  function draw(sp, c, R){ var by = {}; if(R && sp === 'nfl') Object.keys(R).forEach(function(k){ var q = short(k); by[q] = q in by && R[by[q]] !== R[k] ? null : k; });
    [].forEach.call(c.querySelectorAll('li.pl'), function(li){ var nm = li.querySelector('.who > .nm'), id = li.getAttribute('data-pid'), n = li.getAttribute('data-pl') || (nm && nm.firstChild ? nm.firstChild.nodeValue : ''), r = R && (R[sp === 'nba' ? id : key(n)] || (sp === 'nfl' && R[by[short(key(n))]])); if(!nm) return;
      put(nm, r ? bsHC.name(sp, r, 1) : ''); [].forEach.call(li.querySelectorAll('.pdetail .sc[data-st]'), function(c){ var h = c.querySelector(':scope > .sch') || c, s = c.getAttribute('data-st'); s = sp === 'nfl' ? ST[s] : s; put(h.querySelector('small') || h, r && s && K[sp][s] ? ico(sp, r, s) : ''); }); }); }
  function tick(){ var sp = sport(); if(!K[sp] || document.hidden || !window.bsGame) return; var now = Date.now();
    [].forEach.call(document.querySelectorAll('section.card[data-ko]'), function(c){ var ko = +c.getAttribute('data-ko'), id = c.id, g = G[id]; if(!ko || now < ko || !c.querySelector('li.pl')) return;
      var s = bsGame(sp, c.getAttribute('data-gid'), c.getAttribute('data-gk') || id, ko), on = s && s.st === 'in' && s.id; if(!on){ if(g){ draw(sp, c, null); delete G[id]; } return; }
      if(!NUM){ if(now - asked > 60000){ asked = now; fetch({nfl: '/data/projlive.json', nba: '/data/heat-nba.json', nhl: '/data/heat-nhl.json'}[sp]).then(function(r){ return r.ok ? r.json() : null; }).then(function(d){ NUM = d; tick(); }).catch(function(){}); } return; }
      g = G[id] = g || {at: 0}; if(g.j) draw(sp, c, read(sp, g.j, rows(sp, c), share(sp, s.d)));
      var q = c.getBoundingClientRect(); if(!q.height || q.bottom < -400 || q.top > innerHeight + 400 || now - g.at < 40000) return; g.at = now;      /* only a card on the screen asks for its box score */
      fetch('https://site.api.espn.com/apis/site/v2/sports/' + {nfl: 'football/nfl', nba: 'basketball/nba', nhl: 'hockey/nhl'}[sp] + '/summary?event=' + s.id).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ if(!j || G[id] !== g) return; g.j = {boxscore: j.boxscore, drives: sp === 'nfl' ? j.drives : null}; var n = bsGame(sp, c.getAttribute('data-gid'), c.getAttribute('data-gk') || id, ko); if(n && n.st === 'in') draw(sp, c, read(sp, g.j, rows(sp, c), share(sp, n.d))); }).catch(function(){}); }); }
  function go(){ tick(); setInterval(tick, 10000); addEventListener('bs-scores', tick); var w; addEventListener('scroll', function(){ clearTimeout(w); w = setTimeout(tick, 250); }, {passive: true});
    document.addEventListener('click', function(e){ if(e.target.closest && e.target.closest('li.pl, section.card')) [80, 700].forEach(function(t){ setTimeout(tick, t); }); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();

(function(){
  if(window.__bsoff) return; window.__bsoff = 1;
  var nav = document.getElementById('sitenav'); if(!nav) return;
  var box = null, saved = false, at = 0, shown = false, T0 = Date.now();
  function when(t){ if(!t) return ''; var d = new Date(t), n = new Date(), s = '';
    try { s = d.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}) + '\u200c'; if(d.toDateString() !== n.toDateString()) s = d.toLocaleDateString([], {weekday: 'short'}) + ' ' + s; } catch(e){ s = ''; }
    return s; }
  function mount(){ if(box && box.isConnected) return box; box = document.createElement('div'); box.className = 'bsoff'; box.id = 'bsoff'; box.setAttribute('role', 'status'); box.hidden = true;
    nav.insertAdjacentElement('afterend', box);
    box.addEventListener('click', function(e){ if(e.target && e.target.closest && e.target.closest('button')) location.reload(); });
    return box; }
  function draw(off){ var b = mount(), w;
    if(off){ shown = true; b.classList.remove('on');
      if(saved){ w = when(at); b.innerHTML = '<b>Offline</b><span>last saved version' + (w ? ' \u00b7 ' + w : '') + '</span><button type="button">Try again</button>'; }
      else { w = when(T0); b.innerHTML = '<b>Offline</b><span>page as of ' + w + '</span><button type="button">Try again</button>'; }
      b.hidden = false; return; }
    if(!shown){ b.hidden = true; return; }
    b.classList.add('on'); b.innerHTML = '<b>Back online</b><button type="button">Refresh</button>'; b.hidden = false; }
  function ask(){ var sw = navigator.serviceWorker, c = sw && sw.controller; if(!c || !window.MessageChannel) return Promise.resolve(null);
    return new Promise(function(res){ var ch = new MessageChannel(), done = false; ch.port1.onmessage = function(e){ done = true; res(e.data || null); };
      try { c.postMessage({bs: 'saved?', url: location.href}, [ch.port2]); } catch(e){ res(null); return; } setTimeout(function(){ if(!done) res(null); }, 3000); }); }
  function check(){ ask().then(function(r){ if(r && r.off){ saved = true; at = r.at || 0; draw(true); } else if(navigator.onLine === false) draw(true); }); }
  addEventListener('offline', function(){ draw(true); });
  addEventListener('online', function(){ draw(false); });
  check();
})();

(function(){
 /* 12/17 (owner, on the Parlay Builder's Ready slips: "Let's also put house slips on here that can slide like on the today page"): every
    .bsreel on a page runs on its own. Today's (#bsreel) reads Today's cards; one with a .rl-feed (the Builder's, feed_html below) reads
    the house slips the build wrote into it. */
 function run(sec){
  if(sec.getAttribute('data-rl-on')) return; sec.setAttribute('data-rl-on', '1');
  var track = sec.querySelector('.rl-t'), bars = sec.querySelector('.rl-bars'), FEED = null;
  try { var fe = sec.querySelector('script.rl-feed'); if(fe) FEED = JSON.parse(fe.textContent || '[]'); } catch(e){ FEED = []; }
  var TOP = null, cards = [], at = 0, sig = '', holds = {}, seen = true, mq = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function scr(e){ var m = /^sc-([a-z]{2,5})$/.exec(e || ''); return m ? '<img class="scp" src="/s/scraps/' + m[1] + '.svg" alt="" width="40" height="40">' : /^ph-[0-9a-f]{16}$/.test(e || '') ? '<img class="scp" src="https://fuwiqijgkgbzvnfnsans.supabase.co/storage/v1/object/public/avatars/' + e.slice(3) + '.jpg" alt="" width="40" height="40" onerror="this.remove()">' : esc(e); }   /* 12/28: a Scraps picture or an emoji (scraps.py); 1/1: or their own photo (pfp.py) */
  function tx(e){ return e ? String(e.textContent || '').replace(/\s+/g, ' ').trim() : ''; }
  function am(o){ o = +o; return !o ? '' : (o > 0 ? '+' : '') + Math.round(o); }
  // ---- the house slips, read off Today's own cards ----
  // three legs have to fit one line each on a phone: "LeBron James Points 15+" -> "LeBron James 15+ pts", long first names -> initial
  var AB = {'points':'pts','assists':'ast','rebounds':'reb','receptions':'rec','receiving yards':'rec yds','rushing yards':'rush yds','passing yards':'pass yds','shots on target':'SOT','shots':'shots','goals':'goal','threes':'3s','3-pointers made':'3s','made threes':'3s','pts + reb + ast':'PRA','saves':'saves','hits':'hits','strikeouts':'Ks'};
  function short(who, mk){ who = String(who || '').trim(); mk = String(mk || '').trim(); if(!who || !mk) return [];
    /* 12/30: a game line is not a name ("NEB +2.5 (FLA @ NEB)" came out "N+(@N CFB Spread"): it drops the market, then the matchup, never the pick */
    var gl = who.match(/^(.+?)\s*\([^()]*\s(?:@|vs?\.?)\s[^()]*\)$/); if(gl || /\b(spread|moneyline|total|puck line|run line|match result)$/i.test(mk)) return [who + ' ' + mk, who].concat(gl ? [gl[1]] : []);
    var m = mk.match(/^(.*?)\s+(\d[\d.]*\+)$/); if(m) mk = m[2] + ' ' + (AB[m[1].toLowerCase()] || m[1].toLowerCase());
    var w = who.split(' '), out = [who + ' ' + mk]; if(w.length > 1){ out.push(w[0].charAt(0) + '. ' + w.slice(1).join(' ') + ' ' + mk); out.push(w.slice(1).join(' ') + ' ' + mk);
      var ini = who.split(/[\s-]+/).map(function(p){ return p.charAt(0); }).join('').toUpperCase(); if(ini.length > 2) out.push(ini + ' ' + mk); }
    return out; }
  // a leg that still runs past its line takes the next shorter name (full -> initial -> last name -> last name a size smaller -> SGA-style initials for hyphenated names)
  function over(sp){ var w = sp.getBoundingClientRect().width; if(!w) return false; try { var r = document.createRange(); r.selectNodeContents(sp); return r.getBoundingClientRect().width > w + 0.1; } catch(e){ return sp.scrollWidth > sp.clientWidth; } }
  function fit(){ [].forEach.call(track.querySelectorAll('.rl-l span[data-alt]'), function(sp){ var a = sp.getAttribute('data-alt').split('|'), ini = a.length > 3 ? a.pop() : '', i = 0; sp.textContent = a[0];
      sp.style.fontSize = ''; while(over(sp) && i < a.length - 1){ i++; sp.textContent = a[i]; }
      if(over(sp)) sp.style.fontSize = '11.5px'; if(over(sp) && ini){ sp.style.fontSize = ''; sp.textContent = ini; } }); }
  function shown(c){ if(c.hidden || c.classList.contains('busted') || c.dataset.arch || c.dataset.filed || c.dataset.live === 'L') return false; var p = c.closest('[hidden], details:not([open]):not(#txfold)'); return !p; }   /* 12/19 (owner: "All the side action house slips should be here on the moving ticker"): Today folds most of the page into "More on today" (#txfold); a slip folded only by that still rides the strip */
  // ---- the house slips the build wrote into a feed strip: off the strip 4.5 h after the last start, status by the clock (home._pst) ----
  var BKN = {fd: 'FanDuel', dk: 'DraftKings', hr: 'Hard Rock'};
  /* the reader's own sportsbook: '' until they have said (or when they use more than one), so Tail it asks */
  function bkPick(){ try { var p = localStorage.getItem('bs_book_pick'), b = localStorage.getItem('bs_book'); p = p || (b === 'dk' || b === 'hr' ? b : ''); return BKN[p] ? p : ''; } catch(e){ return ''; } }
  function bkKeep(b){ try { if(localStorage.getItem('bs_book_pick') === 'all') return; localStorage.setItem('bs_book_pick', b); if(b === 'fd') localStorage.removeItem('bs_book'); else localStorage.setItem('bs_book', b); } catch(e){} setTimeout(function(){ document.dispatchEvent(new CustomEvent('bs-book')); }, 0); }
  function bkHas(L){ return ['fd', 'dk', 'hr'].filter(function(b){ return L[b]; }); }
  /* which book Tail it opens: theirs, the only one there is, or '' = ask */
  function bkUse(L){ var h = bkHas(L), p = bkPick(); return p && L[p] ? p : h.length === 1 ? h[0] : ''; }
  function bkLinks(L, near, part){ return '<div class="bkpk">' + bkHas(L).map(function(b){ return '<a class="k-' + b + '" data-bk="' + b + '" href="' + String(L[b]).replace(/&/g, '&amp;').replace(/"/g, '&quot;') + '" target="_blank" rel="noopener">' + BKN[b] + ((near || []).indexOf(b) >= 0 ? '\u2248' : '') + ((part || {})[b] ? '<small>' + part[b] + '</small>' : '') + '</a>'; }).join('') + '</div>'; }
  function bkNote(L, near){ var no = ['fd', 'dk', 'hr'].filter(function(b){ return !L[b]; }).map(function(b){ return BKN[b]; }), nr = (near || []).map(function(b){ return BKN[b]; });
    return (no.length ? no.join(' and ') + (no.length > 1 ? ' don\u2019t' : ' doesn\u2019t') + ' have this slip. ' : '') + (nr.length ? '\u2248 ' + nr.join(' and ') + (nr.length > 1 ? ' use their' : ' uses its') + ' closest line. ' : '') + 'We\u2019ll remember your pick.'; }
  function fed(){ var now = Date.now(), out = [];
    (FEED || []).forEach(function(x){ var fk = +x.fk || 0, lk = +x.lk || fk; if(lk && now > lk + 4.5 * 3600e3) return;
      var st = fk && now >= fk ? 'In play' : 'Pregame';
      out.push({k: 'h', id: x.id, code: 'w' + String(x.id).slice(3), sweep: !!x.sweep, kind: x.kind, title: x.title, legs: (x.legs || []).map(function(l){ return {alt: short(l.who, l.mk), t: l.t, c: ''}; }),
        px: x.px, book: 'FanDuel', st: st, stc: st === 'In play' ? 'live' : '', on: st === 'In play', href: st === 'In play' ? x.open : '', go: st === 'In play' ? 'Follow' : '', links: x.links || {}, near: x.near || [], part: x.part || {}, open: x.open}); });
    out.sort(order); return out.slice(0, 6); }
  function order(a, b){ return (a.on ? 1 : 0) - (b.on ? 1 : 0) || (b.sweep ? 1 : 0) - (a.sweep ? 1 : 0); }   /* 12/27: a slip that can still be bet leads; one under way is followed, not tailed */
  function house(){ if(FEED) return fed(); var out = []; [].forEach.call(document.querySelectorAll('#sweep article.promo, #promo article.promo'), function(c, n){ if(!shown(c)) return;
      if(!c.id) c.id = 'rlsrc' + n;
      var st = c.querySelector('[data-role=pst]'), big = c.querySelector('.pf .big'), bk = big && big.querySelector('small'), px = (tx(big).match(/[+\u2212-]\d[\d,]*/) || [''])[0], L = {}, near = [], part = {}, on = +c.dataset.firstKo > 0 && Date.now() >= +c.dataset.firstKo, fo = c.querySelector('.pa a.fol');
      ['fd', 'dk', 'hr'].forEach(function(b){ var a = c.querySelector('.pa a.' + b + '[href]'); if(!a) return; L[b] = a.getAttribute('href'); var m = tx(a).match(/\d+ of \d+ legs/); if(m) part[b] = m[0]; if(/\u2248/.test(tx(a))) near.push(b); });
      var lis = [].slice.call(c.querySelectorAll('ul.pl > li'));
      var lk = c.querySelector('a[href^="/b/w"]'); out.push({k: 'h', id: c.id, code: lk ? lk.getAttribute('href').split('/')[2] : '', sweep: c.classList.contains('sweep'), kind: c.classList.contains('sweep') ? 'Daily Sweep' : (tx(c.querySelector('.ph small')) || 'House slip'), title: tx(c.querySelector('h3')),
        legs: lis.map(function(li){ var b = li.querySelector('b'), s = li.querySelector('small'); return {alt: short(li.getAttribute('data-who'), li.getAttribute('data-mk')), t: (tx(b) + ' ' + tx(s).split(' \u00b7 ')[0]).trim() || tx(li), c: li.classList.contains('hit') ? 'hit' : li.classList.contains('dead') ? 'dead' : ''}; }),
        px: px, book: tx(bk), st: tx(st), stc: st && /\blive\b/.test(st.className) ? 'live' : st && /\bwin\b/.test(st.className) ? 'win' : '', on: on, href: on && fo ? fo.getAttribute('href') : '', go: on && fo ? 'Follow' : '', links: L, near: near, part: part}); });
    out.sort(order); return out.slice(0, 10); }   /* 12/19: every house slip (a Sweep + 6 side slips that Saturday), not the first five */
  // ---- the top Tailgate slip (social.STRIP_JS hands it over) ----
  function tleg(l){ if(!l) return ''; if(l.sp && l.sp !== 'nfl') return String(l.n || l.pl || '') + (l.l ? ' ' + l.l : ''); if(l.gl || /TD$/.test(l.m)) return l.pl + (l.gl ? '' : ' ' + String(l.m).toLowerCase()); if(/^Under /.test(l.m)) return l.pl + ' under ' + l.ln; return l.pl + ' ' + Math.round(l.ln) + '+ ' + String(l.m || '').toLowerCase(); }
  function inits(h){ var m = String(h || '').match(/[A-Z]/g) || []; return (m.slice(0, 2).join('') || String(h || '?').slice(0, 2)).toUpperCase(); }
  if(sec.id === 'bsreel') window.bsReelTop = function(p, q){ TOP = p ? {k: 't', id: 'tg' + p.id, kind: '#1 on Tailgate', title: p.title || (tleg((p.legs || [])[0]) + ((p.legs || []).length > 1 ? ' + ' + ((p.legs || []).length - 1) + ' more' : '')),
      legs: (p.legs || []).map(function(l){ return {t: tleg(l), c: ''}; }), px: am(p.fd_odds), book: '', st: p._st === 'cashed' ? 'Cashed' : p._st === 'live' ? 'Live' : 'Open', stc: p._st === 'cashed' ? 'win' : p._st === 'live' ? 'live' : '',
      who: p.handle, av: (q && q.emoji) || inits(p.handle), up: p.score || 0, tails: p.tails || 0, href: '/b/?p=' + encodeURIComponent(p.id), go: 'Open slip'} : null; sync(true); };
  // the right end of a house ticket: Tail it opens the reader's own sportsbook, the name under it changes it; with none chosen yet Tail it asks
  function tail(x){ var h = bkHas(x.links || {}); if(x.href || x.k !== 'h' || !h.length) return x.href ? '<a class="rl-go" href="' + esc(x.href) + '">' + esc(x.go) + '</a>' : '';
    var b = bkUse(x.links), ask = ' data-ask aria-haspopup="true" aria-expanded="false"';
    return (b ? '<a class="rl-go" href="' + esc(x.links[b]) + '" target="_blank" rel="noopener" aria-label="Tail it at ' + BKN[b] + '">Tail it</a>' : '<button type="button" class="rl-go"' + ask + '>Tail it</button>') +
      (h.length > 1 ? '<button type="button" class="rl-bk"' + ask + (b ? ' aria-label="' + BKN[b] + ', change sportsbook"' : '') + '>' + (b ? BKN[b] : 'Pick a book') + ' <span aria-hidden="true">\u25be</span></button>' : '<span class="rl-bk">' + BKN[b] + '</span>'); }
  function pickBox(x){ return x.k === 'h' && !x.href && bkHas(x.links || {}).length > 1 ? '<div class="rl-ch" role="group" aria-label="Choose a sportsbook" hidden><div class="rl-chh"><span>Tail it at</span><button type="button" class="rl-x" aria-label="Close">\u00d7</button></div>' + bkLinks(x.links, x.near, x.part) + '<p class="rl-chn">' + esc(bkNote(x.links, x.near)) + '</p></div>' : ''; }
  function html(x){
    if(x.k === 'i') return '<article class="rl-c rl-inv"><span class="rl-sp" aria-hidden="true">Your slip</span><div class="rl-b"><div class="rl-k"><em>Tailgate</em></div><h3>Yours could ride here</h3><p>Post a slip. The one with the most upvotes rides this strip for everyone who opens BetSweep.</p></div><div class="rl-r"><a class="rl-go" href="/legs/">Post a slip</a></div></article>';
    /* 12/17 (owner, on a 3-leg Daily Sweep ticket showing two and "+1 more leg": "Can you just have the 3rd leg on this?"): three legs show; a longer slip shows three and the count of the rest */
    var legs = x.legs.slice(0, 3).map(function(l){ return '<li' + (l.c ? ' class="' + l.c + '"' : '') + '><span' + (l.alt && l.alt.length ? ' data-alt="' + esc(l.alt.join('|')) + '">' + esc(l.alt[0]) : '>' + esc(l.t)) + '</span></li>'; }).join(''), more = x.legs.length - 3;
    var ub = x.k === 'h' && !x.href ? bkUse(x.links || {}) : '', own = !ub ? '' : (x.part || {})[ub] ? BKN[ub] + ' takes ' + x.part[ub] : (x.near || []).indexOf(ub) >= 0 ? BKN[ub] + ' uses its closest line' : '';   /* what differs at the reader's own book */
    var tc = window.bsTails ? window.bsTails.html(x.k === 't' ? 'p' + String(x.id).slice(2) : x.code) : '';   /* 12/30 tailcount.py: "8 tailed this", from 3 people */
    var meta = x.k === 't' ? '<i class="rl-av" aria-hidden="true">' + scr(x.av) + '</i> @' + esc(x.who) + ' \u00b7 \u25b2 ' + x.up + (tc ? ' \u00b7 ' + tc : '') + (more > 0 ? ' \u00b7 +' + more + ' more legs' : '')
                         : (more > 0 ? '+' + more + ' more leg' + (more === 1 ? '' : 's') + ' \u00b7 ' : '') + (own ? own : tc ? tc : x.open ? 'tap for the whole slip' : 'tap for the legs and why');
    var open = x.k === 't' || x.open ? '<a class="rl-open" href="' + esc(x.k === 't' ? x.href : x.open) + '">Open ' + esc(x.title) + '</a>' : '<button type="button" class="rl-open" data-src="' + esc(x.id) + '">Show ' + esc(x.title) + ' on this page</button>';
    return '<article class="rl-c ' + (x.k === 't' ? 'rl-tg' : x.sweep ? 'rl-sw' : 'rl-hs') + '" data-id="' + esc(x.id) + '"><span class="rl-sp" aria-hidden="true">' + (x.k === 't' ? 'Tailgate' : 'House') + '</span>' +
      '<div class="rl-b"><div class="rl-k"><em>' + esc(x.kind) + '</em><i class="rl-st ' + x.stc + '">' + esc(x.st) + '</i></div><h3>' + esc(x.title) + '</h3><ul class="rl-l">' + legs + '</ul><div class="rl-m">' + meta + '</div></div>' + open +
      '<div class="rl-r"><b class="rl-o">' + (x.book && x.px ? '<small>' + esc(x.book) + '</small>' : '') + esc(x.px) + '</b>' + tail(x) + '</div>' + pickBox(x) + '</article>'; }
  // ---- turning ----
  function still(){ return !!(mq && mq.matches); }
  function auto(){ return cards.length > 1 && !still(); }
  function held(){ for(var k in holds) if(holds[k]) return true; return !seen || document.hidden; }
  function paint(){ sec.classList.toggle('auto', auto()); sec.classList.toggle('held', held()); 

    [].forEach.call(bars.children, function(b, i){ b.classList.toggle('on', i === at); b.classList.toggle('done', i < at); b.setAttribute('aria-current', i === at ? 'true' : 'false'); }); }
  function restart(){ var u = bars.children[at] && bars.children[at].querySelector('u'); if(u){ u.style.animation = 'none'; void u.offsetWidth; u.style.animation = ''; } }
  function off(c){ return c.offsetLeft - (track.children[0] ? track.children[0].offsetLeft : 0); }
  function go(i, smooth){ if(!cards.length) return; at = (i + cards.length) % cards.length; var c = track.children[at];
    if(c){ try { track.scrollTo({left: off(c), behavior: smooth === false || still() ? 'auto' : 'smooth'}); } catch(e){ track.scrollLeft = off(c); } }
    paint(); restart(); }
  bars.addEventListener('animationend', function(e){ if(e.animationName === 'rlfill' && auto() && !held()) go(at + 1); });
  bars.addEventListener('click', function(e){ var b = e.target.closest('button'); if(b) go([].indexOf.call(bars.children, b)); });

  var sT = 0; track.addEventListener('scroll', function(){ clearTimeout(sT); sT = setTimeout(function(){ var x = track.scrollLeft, best = 0, d = 1e9;
      [].forEach.call(track.children, function(c, i){ var dd = Math.abs(off(c) - x); if(dd < d){ d = dd; best = i; } });
      if(track.scrollWidth > track.clientWidth + 2 && x + track.clientWidth >= track.scrollWidth - 2) best = cards.length - 1;   // the last ticket cannot reach the left edge
      if(best !== at){ at = best; paint(); restart(); } }, 140); }, {passive: true});
  function hold(k, v){ holds[k] = v; paint(); }
  var tT = 0; track.addEventListener('touchstart', function(){ clearTimeout(tT); hold('touch', true); }, {passive: true});
  function letGo(){ clearTimeout(tT); tT = setTimeout(function(){ hold('touch', false); }, 3 * 1000); }
  track.addEventListener('touchend', letGo, {passive: true}); track.addEventListener('touchcancel', letGo, {passive: true});
  sec.addEventListener('pointerenter', function(e){ if(e.pointerType === 'mouse') hold('hover', true); }); sec.addEventListener('pointerleave', function(){ hold('hover', false); });
  sec.addEventListener('focusin', function(e){ var k = false; try { k = e.target.matches(':focus-visible'); } catch(e2){} hold('focus', k); });   /* keyboard focus only: a tap leaves focus behind, and the strip must start again after it */ sec.addEventListener('focusout', function(){ hold('focus', false); });
  document.addEventListener('visibilitychange', paint);
  if(window.IntersectionObserver) new IntersectionObserver(function(es){ var was = seen; seen = es[es.length - 1].intersectionRatio >= .5; if(seen && !was) fit(); paint(); }, {threshold: [0, .5, 1]}).observe(sec);
  if(mq){ var mf = function(){ paint(); restart(); }; if(mq.addEventListener) mq.addEventListener('change', mf); else if(mq.addListener) mq.addListener(mf); }
  // the choice of sportsbook: opens over its ticket, holds the strip still, and the book tapped is the one kept for the whole site
  function box(c, on){ [].forEach.call(track.querySelectorAll('.rl-ch'), function(o){ var w = on && c && c.contains(o); if(o.hidden === !w) return; o.hidden = !w;
      [].forEach.call(o.parentNode.querySelectorAll('[data-ask]'), function(b){ b.setAttribute('aria-expanded', w ? 'true' : 'false'); }); }); hold('pick', !!on); }
  track.addEventListener('click', function(e){ var c = e.target.closest('.rl-c'); if(!c) return;
    if(e.target.closest('[data-ask]')){ box(c, true); var f = c.querySelector('.bkpk a'); if(f) try { f.focus({preventScroll: true}); } catch(e2){} return; }
    if(e.target.closest('.rl-x')){ box(c, false); var k = c.querySelector('[data-ask]'); if(k) try { k.focus({preventScroll: true}); } catch(e3){} return; }
    var a = e.target.closest('.rl-ch a[data-bk]'); if(a){ bkKeep(a.getAttribute('data-bk')); setTimeout(function(){ box(null, false); }, 0); } });
  sec.addEventListener('keydown', function(e){ if(e.key === 'Escape' && holds.pick){ var o = track.querySelector('.rl-ch:not([hidden])'), k = o && o.parentNode.querySelector('[data-ask]'); box(null, false); if(k) k.focus({preventScroll: true}); } });
  // a house ticket opens its own card further down the page
  track.addEventListener('click', function(e){ var b = e.target.closest('button.rl-open'); if(!b) return; var c = document.getElementById(b.getAttribute('data-src')); if(!c) return;
    var tf = c.closest('details#txfold'); if(tf && !tf.open) tf.open = true;
    var fold = c.querySelector('button[aria-expanded="false"]'); if(fold && c.classList.contains('fold')) fold.click();
    try { c.scrollIntoView({behavior: still() ? 'auto' : 'smooth', block: 'start'}); } catch(e2){ c.scrollIntoView(); } });
  // ---- keep it true to the page ----
  function sync(force){ var hs = house(), list = hs.concat(TOP ? [TOP] : []); if(list.length && !FEED) list.push({k: 'i', id: 'inv'});
    var s = list.map(function(x){ return x.id + (x.on ? '!' : ''); }).join('|');
    if(s !== sig || force){ var keep = cards[at] && cards[at].id; sig = s; cards = list; sec.hidden = !list.length; if(!list.length) return;
      track.innerHTML = list.map(html).join(''); bars.innerHTML = list.length > 1 ? list.map(function(x, i){ return '<button type="button" aria-label="Slip ' + (i + 1) + ' of ' + list.length + '"><i><u></u></i></button>'; }).join('') : '';
      fit(); var k = 0; list.forEach(function(x, i){ if(x.id === keep) k = i; }); go(k, false); return; }
    list.forEach(function(x, i){ var c = track.children[i]; if(!c || x.k === 'i') return; var st = c.querySelector('.rl-st'); if(st && st.textContent !== x.st){ st.textContent = x.st; st.className = 'rl-st ' + x.stc; }
      [].forEach.call(c.querySelectorAll('.rl-l li'), function(li, j){ var w = (x.legs[j] || {}).c || ''; if(li.className !== w) li.className = w; }); }); }
  function start(){ sync(true); setInterval(sync, 5000); document.addEventListener('bs-tails', function(){ if(!holds.pick) sync(true); }); document.addEventListener('bs-book', function(){ box(null, false); sync(true); }); window.addEventListener('pageshow', function(e){ if(e.persisted) sync(true); }); var rz; window.addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(fit, 150); }); if(document.fonts){ if(document.fonts.ready) document.fonts.ready.then(fit); try { document.fonts.addEventListener('loadingdone', fit); } catch(e){} } }
  start();
 }
 function all(){ [].forEach.call(document.querySelectorAll('section.bsreel'), run); }
 if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', all); else all();
})();
/* 12/27: a house slip whose games have started is no longer offered as a bet. Every promo card with a kick-off time gets .begun then (home.py's
   CSS swaps its sportsbook buttons for the slip's own page). */
(function(){
 function run(){ var now = Date.now(), P = document.querySelectorAll('article.promo[data-first-ko]'); if(!P.length) return false;
  [].forEach.call(P, function(c){ var f = +c.dataset.firstKo || 0, l = +c.dataset.lastKo || f, on = !!f && now >= f; c.classList.toggle('begun', on); if(!on) return;
   var a = c.querySelector('.pa a.fol'), t = c.dataset.res || c.dataset.live === 'W' || c.dataset.live === 'L' || now > l + 4.5 * 3600e3 ? 'See how it did' : 'Follow this slip'; if(a && a.textContent !== t) a.textContent = t; });
  return true; }
 function go(){ if(run()){ setInterval(run, 30000); document.addEventListener('visibilitychange', run); } }
 if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();

/* vvfix.py (12/5): bottom bars back at the bottom when iOS keeps the keyboard's viewport after the keyboard closes */
(function(){
  var vv = window.visualViewport; if(!vv || window.__bsVV) return; window.__bsVV = 1;
  var root = document.documentElement, fix = 0, nudged = 0, t = 0;
  function typing(){ var a = document.activeElement; if(!a || a === document.body) return false;
    if(a.isContentEditable || a.tagName === 'TEXTAREA' || a.tagName === 'SELECT') return true;
    return a.tagName === 'INPUT' && !/^(button|checkbox|radio|range|submit|reset|file|color|image|hidden)$/i.test(a.type || 'text'); }
  function set(px){ px = Math.max(0, Math.round(px)); if(px === fix) return; fix = px;
    if(px){ root.style.setProperty('--bs-vvfix', px + 'px'); root.classList.add('bsvvfix'); } else { root.classList.remove('bsvvfix'); root.style.removeProperty('--bs-vvfix'); } }
  function check(){
    t = 0;
    if(typing() || Math.abs((vv.scale || 1) - 1) > 0.02) return;                 // the keyboard is up, or the reader zoomed in: leave it
    var bar = document.querySelector('.apptabs'); if(!bar) return;
    var cs = getComputedStyle(bar); if(cs.display === 'none' || cs.position !== 'fixed'){ set(0); return; }
    var inner = window.innerHeight, raw = bar.getBoundingClientRect().bottom - fix + (parseFloat(cs.bottom) || 0);  // where the bar's box ends without the push
    var gap = inner - raw, short = inner - (vv.offsetTop + vv.height);              // how far up it sits; how short WebKit's viewport is
    if(gap > 24 && Math.abs(gap - short) < 24){
      if(!nudged){ nudged = 1; var y = window.scrollY; window.scrollTo(window.scrollX, y + 1); window.scrollTo(window.scrollX, y);
        requestAnimationFrame(function(){ requestAnimationFrame(check); }); return; }
      set(gap);
    } else set(0);
  }
  function soon(ms){ if(t) clearTimeout(t); t = setTimeout(check, ms == null ? 160 : ms); }
  vv.addEventListener('resize', function(){ soon(); }); vv.addEventListener('scroll', function(){ soon(); });
  window.addEventListener('scroll', function(){ soon(); }, {passive: true});
  window.addEventListener('resize', function(){ soon(); });
  window.addEventListener('orientationchange', function(){ soon(500); });
  window.addEventListener('pageshow', function(){ nudged = 0; soon(300); });
  document.addEventListener('visibilitychange', function(){ if(!document.hidden){ nudged = 0; soon(300); } });
  document.addEventListener('focusout', function(){ nudged = 0; soon(450); }, true);   // after the keyboard's closing slide
  window.__bsVVcheck = check;                                                           // tests/vv_fix.py
  soon(600);
})();


(function(){ // 12/22 accessibility batch 1 (a11y.py)
  function head(){ return document.querySelector('main h1, h1, main h2, h2'); }
  function skip(){ if(document.querySelector('.bsskip') || !document.body) return; var h = head(); if(!h) return;
    var a = document.createElement('a'); a.className = 'bsskip'; a.href = '#'; a.textContent = 'Skip to content';
    a.addEventListener('click', function(e){ e.preventDefault(); var t = head(); if(!t) return; if(!t.hasAttribute('tabindex')) t.setAttribute('tabindex', '-1'); t.focus(); t.scrollIntoView({block: 'start'}); });
    document.body.insertBefore(a, document.body.firstChild); }
  function name(el){ var n = el; while(n && n !== document.body){ var p = n.previousElementSibling; while(p){ if(/^H[1-6]$/.test(p.tagName)) return p.textContent.trim(); var h = p.querySelector && p.querySelector('h1,h2,h3,h4'); if(h) return h.textContent.trim(); p = p.previousElementSibling; } n = n.parentElement; } return 'Table'; }
  function regions(){ var els = document.querySelectorAll('.tblwrap, .cbup-x');
    for(var i = 0; i < els.length; i++){ var el = els[i]; if(el.hasAttribute('tabindex') || el.scrollWidth <= el.clientWidth + 1) continue;
      if(el.querySelector('a[href], button, input, select, [tabindex]')) continue;
      el.setAttribute('tabindex', '0'); el.setAttribute('role', 'region'); el.classList.add('bsscroll');
      if(!el.hasAttribute('aria-label')) el.setAttribute('aria-label', (name(el) || 'Table').slice(0, 80) + ', scrolls sideways'); } }
  /* 12/30 the page's main part, so a screen reader can jump past the menu and the tabs (WCAG 2.4.1). Nothing is moved or wrapped: the
     tallest block of the page itself that is not a menu, a title bar, a footer or something floating over the page gets the role. */
  function landmark(){ if(!document.body || document.querySelector('main, [role="main"]')) return; var best = null, h = 0, k = document.body.children;
    for(var i = 0; i < k.length; i++){ var e = k[i]; if(!/^(DIV|SECTION|ARTICLE)$/.test(e.tagName) || e.hasAttribute('role') || e.getAttribute('aria-hidden') === 'true') continue;
      if(e.offsetHeight <= h || /^(fixed|absolute)$/.test(getComputedStyle(e).position)) continue; best = e; h = e.offsetHeight; }
    if(best) best.setAttribute('role', 'main'); }
  function run(){ skip(); regions(); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
  window.addEventListener('load', function(){ setTimeout(function(){ regions(); landmark(); }, 600); });
})();


/* sport switch (sports_switch.py, owner 12/1) */
(function(){ try{
  var L = [{"k":"nfl","n":"NFL","s":"NFL","p":"/boards/","g":"nfl","on":true},{"k":"nba","n":"NBA","s":"NBA","p":"/nba/","g":"nba","on":true},{"k":"cfb","n":"College Football","s":"CFB","p":"/cfb/","g":"cfb","on":true},{"k":"cbb","n":"College Basketball","s":"CBB","p":"/cbb/","g":"cbb","on":true},{"k":"nhl","n":"NHL","s":"NHL","p":"/nhl/","g":"nhl","on":true},{"k":"mlb","n":"MLB","s":"MLB","p":"/mlb/","g":"mlb","on":true},{"k":"golf","n":"Golf","s":"GOLF","p":"/golf/","g":"golf","on":true,"b":1},{"k":"epl","n":"Premier League","s":"EPL","p":"/epl/","g":"soccer","on":true},{"k":"bundesliga","n":"Bundesliga","s":"BUN","p":"/bundesliga/","g":"soccer","on":true},{"k":"laliga","n":"La Liga","s":"LIGA","p":"/laliga/","g":"soccer","on":true},{"k":"seriea","n":"Serie A","s":"SERIE A","p":"/seriea/","g":"soccer","on":true},{"k":"mls","n":"MLS","s":"MLS","p":"/mls/","g":"soccer","on":true},{"k":"ligue1","n":"Ligue 1","s":"LIGUE 1","p":"/ligue1/","g":"soccer","on":true},{"k":"ucl","n":"Champions League","s":"UCL","p":"/ucl/","g":"soccer","on":true,"t":1},{"k":"europa","n":"Europa League","s":"UEL","p":"/europa/","g":"soccer","on":true,"t":1},{"k":"conference","n":"Conference League","s":"UECL","p":"/conference/","g":"soccer","on":true,"t":1},{"k":"facup","n":"FA Cup","s":"FA CUP","p":"/facup/","g":"soccer","on":true,"t":1},{"k":"carabao","n":"Carabao Cup","s":"EFL CUP","p":"/carabao/","g":"soccer","on":true,"t":1},{"k":"copadelrey","n":"Copa del Rey","s":"COPA","p":"/copadelrey/","g":"soccer","on":true,"t":1},{"k":"dfbpokal","n":"DFB-Pokal","s":"POKAL","p":"/dfbpokal/","g":"soccer","on":true,"t":1},{"k":"coppaitalia","n":"Coppa Italia","s":"COPPA","p":"/coppaitalia/","g":"soccer","on":true,"t":1}], by = {}; L.forEach(function(x){ by[x.k] = x; });
  var ICON = {"nfl": "<svg viewBox=\"0 0 24 24\"><ellipse cx=\"12\" cy=\"12\" rx=\"9\" ry=\"5.5\" transform=\"rotate(-35 12 12)\"/><path d=\"M9.5 14.5l5-5M10 11.5l2.5 2.5M11.8 9.7l2.5 2.5\"/></svg>", "nba": "<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M3 12h18M12 3v18M5.6 5.6c3.6 3.6 3.6 9.2 0 12.8M18.4 5.6c-3.6 3.6-3.6 9.2 0 12.8\"/></svg>", "cfb": "<svg viewBox=\"0 0 24 24\"><ellipse cx=\"12\" cy=\"12\" rx=\"9\" ry=\"5.5\" transform=\"rotate(-35 12 12)\"/><path d=\"M9.5 14.5l5-5\"/></svg>", "cbb": "<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M3 12h18M12 3v18M5.6 5.6c3.6 3.6 3.6 9.2 0 12.8M18.4 5.6c-3.6 3.6-3.6 9.2 0 12.8\"/></svg>", "nhl": "<svg viewBox=\"0 0 24 24\"><path d=\"M5 3l5 13h4\"/><path d=\"M19 3l-5 13\"/><ellipse cx=\"12\" cy=\"19\" rx=\"5\" ry=\"2\"/></svg>", "mlb": "<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M7 4.5c2.5 4 2.5 11 0 15M17 4.5c-2.5 4-2.5 11 0 15\"/></svg>", "golf": "<svg viewBox=\"0 0 24 24\"><path d=\"M9 20V3l9 3.5-9 3.5\"/><path d=\"M4 20.5c3-1.7 9-1.7 13 0\"/><circle cx=\"18\" cy=\"18\" r=\"1.6\"/></svg>", "soccer": "<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7.5l3.8 2.8-1.5 4.5H9.7l-1.5-4.5z\"/><path d=\"M12 3v4.5M20.6 9.3l-4.8 1M17.4 19.3l-3.1-4.5M6.6 19.3l3.1-4.5M3.4 9.3l4.8 1\"/></svg>"};
  // which sports have a page today: each preview page has a sig.json beside it while it is published (reprice.PREVIEWS)
  function live(x){ return x.k === 'nfl' ? Promise.resolve(true) : fetch(x.p + 'sig.json', {method: 'HEAD', cache: 'no-store'}).then(function(r){ return r.ok; }, function(){ return false; }); }
  // 12/16 (owner: "If I click a new sport I want it to open up to the same page I was just on but now be for the sport I newly selected"):
  // PG says which pages each sport has (same_pages() below). The page you are on is the one whose address is the longest start of this
  // one; picking another sport takes you to that sport's page of the same kind, or to its boards when it has none (NHL and MLB have fewer).
  var PG = {"s":["previews/","news/","live/","heat/","bracket/","best/","mismatches/","trends/","hunches/","first/","pairs/","players/","teams/","stocks/","usage/","benefits/","build/","shop/","boost/","teasers/","fantasy/","team/","compare/","trade/","targets/","schedule/","transfers/","fixtures/","beat/","survivor/","lms/","receipts/","season/","badbeats/","how/","guide/","all/"],"k":{"nba":[0,1,2,3,5,6,7,8,9,11,12,13,14,15,16,20,21,22,23,24,25,28,29,31,32,33,34,35,36],"cfb":[0,2,3,12,16,19,31,32,34,36],"cbb":[2,3,4,12,16,31,32,34],"nhl":[2,3,12,16,21,34],"mlb":[],"epl":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,21,22,26,27,28,30,31,32,33,34,35,36],"bundesliga":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"laliga":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"seriea":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"mls":[31,32,33,34],"ligue1":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"ucl":[31,32,33,34],"europa":[31,32,33,34],"conference":[31,32,33,34],"facup":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"carabao":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"copadelrey":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36],"dfbpokal":[31,32,33,34],"coppaitalia":[0,1,2,3,5,6,7,8,9,10,11,12,13,14,16,17,18,20,28,30,31,32,33,34,35,36]},"nfl":{"":"/boards/","previews/":"/dossier/","news/":"/news/","live/":"/live/","best/":"/best/","mismatches/":"/mismatches/","trends/":"/trends/","hunches/":"/hunches/","first/":"/firsttd/","pairs/":"/pairs/","players/":"/player/","teams/":"/teams/","stocks/":"/stocks/","usage/":"/usage/","benefits/":"/benefits/","build/":"/build/","shop/":"/shop/","boost/":"/boost/","teasers/":"/teasers/","fantasy/":"/fantasy/","team/":"/team/","compare/":"/team/compare/","trade/":"/trade/","targets/":"/targets/","beat/":"/beat/","survivor/":"/survivor/","receipts/":"/receipts/","season/":"/season/","badbeats/":"/badbeats/","how/":"/how/","guide/":"/guide/","all/":"/all/"}};
  // 12/22 (leadsport.py; off unless the owner turns it on): the sport a visitor who has NOT picked one is shown once football is over.
  // Worked out at each build from that day's boards, trusted for a day, never saved on the device, and a pick of the visitor's own -
  // the NFL included - always wins. LEAD is null while the switch is off or the NFL has games left: then nothing here changes.
  var LEAD = null;
  function lead(){ try { if(!LEAD || !by[LEAD.k] || !by[LEAD.k].on || Math.abs(Date.now() - LEAD.t) > 26 * 3600e3) return null;
    if(sessionStorage.getItem('bs_lead_off') || off(LEAD.k)) return null; return LEAD.k; } catch(e){ return null; } }
  /* 1/1/27 (mysports.py): the sports this visitor turned off. One of them is never the sport they are on, except while on one of its own pages */
  function off(k){ return !!(window.bsHidden && window.bsHidden(k)); }
  var HERE = null; L.forEach(function(x){ if(x.k !== 'nfl' && x.on && location.pathname.indexOf(x.p) === 0) HERE = x.k; });
  function first(){ var f = L.filter(function(x){ return x.on && !off(x.k); })[0]; return f ? f.k : 'nfl'; }
  function picked(){ try { var k = localStorage.getItem('bs_sport'); return by[k] ? k : null; } catch(e){ return null; } }
  window.__bsLead = lead;
  function pageOf(k, s){ var x = by[k]; if(!x) return null; if(k === 'nfl') return PG.nfl ? (PG.nfl[s] || null) : (s === '' ? x.p : null);
    if(s === '') return x.p; var a = (PG.k || {})[k], i = (PG.s || []).indexOf(s); return a && i >= 0 && a.indexOf(i) >= 0 ? x.p + s : null; }
  function here(){ var p = location.pathname, best = null, n = -1;
    function t(k, s, f){ if(f && p.indexOf(f) === 0 && f.length > n){ n = f.length; best = {k: k, s: s}; } }
    if(PG.nfl) Object.keys(PG.nfl).forEach(function(s){ t('nfl', s, PG.nfl[s]); });
    L.forEach(function(x){ if(x.k === 'nfl') return; t(x.k, '', x.p); ((PG.k || {})[x.k] || []).forEach(function(i){ t(x.k, PG.s[i], x.p + PG.s[i]); }); });
    return best; }
  function dest(k){ var x = by[k]; if(!x) return null; var h = here(); return (h && h.k !== k && pageOf(k, h.s)) || x.p; }
  function cur(){ if(HERE && off(HERE)) return HERE; var k = picked() || lead() || 'nfl'; return off(k) ? first() : k; }
  window.__bsCur = cur;
  function setk(k){ try { localStorage.setItem('bs_sport', k); } catch(e){} }
  // a sport's own page switches you to it
  L.forEach(function(x){ if(x.k !== 'nfl' && x.on && location.pathname.indexOf(x.p) === 0 && !off(x.k) && !(picked() === null && lead() === x.k)) setk(x.k); });   /* 12/22: following the lead to its own page is not a pick - the lead still moves with the day */
  var tabs = document.querySelector('.apptabs'); if(!tabs) return;
  var k = cur(), me = by[k], sp = document.querySelector('#sitenav a.sppill') || tabs.querySelector('a.spt');   /* 12/17: the switch is the header's pill (it was the bar's fifth tab) */
  if(k !== 'nfl') live(me).then(function(ok){ if(!ok){ if(off(k)) return; if(picked() === k) setk('nfl'); else if(picked()) return; else { try { sessionStorage.setItem('bs_lead_off', '1'); } catch(e){ return; } } location.reload(); } });   // its page went (out of season / stale board): back to the NFL
  if(sp){ sp.querySelector('span').textContent = me.s; var ic = ICON[me.g]; if(ic){ var old = sp.querySelector('svg'); if(old) old.outerHTML = ic; } sp.setAttribute('aria-label', me.s + ' (' + me.n + '): change sport'); if(k !== 'nfl') sp.classList.add('go');
    if(k !== 'nfl' && location.pathname === me.p) sp.classList.add('on'); }
  if(k !== 'nfl'){
    [].forEach.call(tabs.querySelectorAll('a'), function(a){ var h = a.getAttribute('href');
      if(h === '/boards/'){ a.setAttribute('href', me.p); a.classList.toggle('on', location.pathname === me.p); }   /* 12/1: Today stays: it carries every sport now */
      else if((h === '/live/' || h === '/build/') && me.b){ if(!a.querySelector('.ntag')){ var t = document.createElement('i'); t.className = 'ntag'; t.textContent = 'NFL'; a.appendChild(t); } }   /* 12/10: a sport with only its boards so far (college basketball) - these two stay the NFL's pages, and say so */
      else if(h === '/live/'){ a.setAttribute('href', me.p + 'live/'); a.classList.toggle('on', location.pathname.indexOf(me.p + 'live/') === 0); }   /* 12/1: every sport has its own Live */
      else if(h === '/legs/' || h === '/'){ if(BL(k)){ a.setAttribute('href', '/?s=' + BL(k)); }   /* 12/17: the Builder is the front door ("/") */   /* 12/16 night: the Builder tab is the Parlay Builder (/legs/, bestlegs.py SPORTS: NFL, NBA, NHL), opened on the chosen sport's legs */
        else if(me.b){ if(!a.querySelector('.ntag')){ var t2 = document.createElement('i'); t2.className = 'ntag'; t2.textContent = 'NFL'; a.appendChild(t2); } }
        else { a.setAttribute('href', me.p + 'build/'); a.classList.toggle('on', location.pathname.indexOf(me.p + 'build/') === 0); } }   /* a sport the Parlay Builder has no legs for yet keeps its own builder */
      else if(h === '/team/' && (k === 'nba' || k === 'epl' || k === 'nhl')){ a.setAttribute('href', me.p + 'team/'); a.classList.toggle('on', /^\/(nba|epl|nhl)\/(team|compare|trade|targets|schedule|transfers|fixtures|fantasy|survivor)\//.test(location.pathname)); }   /* 12/18: the NBA, the Premier League and (12/18) the NHL have their own Fantasy (sport_fantasy.py): the tab goes there, lit on its pages */
      else if(h === '/team/'){ if(!a.querySelector('.ntag')){ var t3 = document.createElement('i'); t3.className = 'ntag'; t3.textContent = 'NFL'; a.appendChild(t3); } }   /* 12/17: Fantasy (Sleeper, NFL only) stays the NFL's page, and says so */
      else if(h === '/build/'){ a.setAttribute('href', me.p + 'build/'); a.classList.toggle('on', location.pathname.indexOf(me.p + 'build/') === 0); } });   /* 12/1: each sport's own Parlay Builder (CFB: game lines only) */
  }
  /* 12/31: the Parlay Builder has had college and soccer legs since 12/18; with one of those chosen the tab still went to Every Bet */
  function BL(k){ return /^(nba|nhl|cfb|cbb)$/.test(k) ? k : by[k] && by[k].g === 'soccer' ? 'soc' : null; }
  var sh = null;
  function open(v){
    if(!sh){ sh = document.createElement('div'); sh.className = 'spsheet'; sh.hidden = true; sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); sh.setAttribute('aria-label', 'Choose a sport');
      function row(x){ return x.on ? '<a href="' + dest(x.k) + '" data-k="' + x.k + '" data-hk="' + x.g + '"' + (x.k === cur() ? ' class="cur" aria-current="true"' : '') + '>' + (ICON[x.g] || '') + x.n + '<em class="gc" data-gc="' + x.k + '"></em>' + (x.k === cur() ? '<small>You are here</small>' : '') + '</a>'
                                  : '<span class="off" data-hk="' + x.g + '">' + (ICON[x.g] || '') + x.n + '<small>Not on today</small></span>'; }
      /* 12/15 (owner): Soccer is one row on the first list; it opens the soccer list - Leagues, then Tournaments - with a way back */
      var sc = L.filter(function(x){ return x.g === 'soccer'; }), me0 = by[cur()], inS = me0 && me0.g === 'soccer';
      var h = '<div class="in"><button type="button" class="x" aria-label="Close">×</button><button type="button" class="ed" data-go="edit">Edit</button><div class="spslist" data-lv="top"><h2>Pick your sport</h2>';
      L.forEach(function(x){ if(x.g !== 'soccer') h += row(x); });
      if(sc.length) h += '<button type="button" class="sub' + (inS ? ' cur' : '') + '" data-go="soccer" data-hk="soccer" aria-haspopup="true">' + (ICON.soccer || '') + 'Soccer<em class="gc" data-gc="soccer"></em>' + (inS ? '<small>' + me0.n + '</small>' : '') + '</button>';
      h += '<div class="hid" hidden><span></span><button type="button" data-go="edit">Change</button></div></div>';
      /* 1/1/27 (owner: "if someone doesn't care about soccer then they can filter that out"): Edit turns the list into switches */
      var seen = {}; h += '<div class="spslist edl" data-lv="edit" hidden><h2>Your sports</h2><p class="nt">Turn off what you don\u2019t follow and it leaves your pages. The Daily Sweep and your saved slips always stay.</p>';
      L.forEach(function(x){ if(seen[x.g]) return; seen[x.g] = 1; h += '<button type="button" class="sw" role="switch" aria-checked="true" data-sw="' + x.g + '">' + (ICON[x.g] || '') + '<span>' + (x.g === 'soccer' ? 'Soccer' : x.n) + '</span><i aria-hidden="true"></i></button>'; });
      h += '<p class="nt kp" role="status"></p></div>';
      if(sc.length){ h += '<div class="spslist" data-lv="soccer" hidden><button type="button" class="back" data-go="top">All sports</button><h2>Soccer</h2>';
        [['Leagues', 0], ['Tournaments', 1]].forEach(function(p){ var g = sc.filter(function(x){ return !!x.t === !!p[1]; }); if(g.length) h += '<div class="grp">' + p[0] + '</div>' + g.map(row).join(''); });
        h += '</div>'; }
      sh.innerHTML = h + '</div>'; document.body.appendChild(sh);
      L.forEach(function(x){ if(x.k === 'nfl') return; live(x).then(function(ok){ if(ok) return; var a = sh.querySelector('a[data-k="' + x.k + '"]'); if(!a) return;
        var o = document.createElement('span'); o.className = 'off'; o.setAttribute('data-hk', x.g); o.hidden = off(x.k); o.innerHTML = (ICON[x.g] || '') + x.n + '<small>Not on today</small>'; a.replaceWith(o); }); });
      sh.addEventListener('click', function(e){ var a = e.target.closest('a[data-k]'); if(a){ setk(a.getAttribute('data-k')); return; }
        var w = e.target.closest('[data-sw]'); if(w){ var on = w.getAttribute('aria-checked') !== 'true', done = window.bsSports && bsSports.set(w.getAttribute('data-sw'), on); marks(); sh.querySelector('.kp').textContent = done ? '' : 'Keep at least one sport on.'; return; }
        var b = e.target.closest('[data-go]'); if(b){ var to = b.getAttribute('data-go'); if(b.classList.contains('ed') && b.classList.contains('done')){ if(OWN || cur() !== k){ close(); return; } to = 'top'; } view(to, b.classList.contains('back')); return; } if(e.target === sh || e.target.closest('.x')) close(); });
      document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && sh && !sh.hidden) close(); }); }
    marks(); counts(); BACK = document.activeElement; OWN = v === 'edit'; sh.hidden = false; view(v === 'edit' ? 'edit' : v === 'soccer' && sh.querySelector('.spslist[data-lv="soccer"]') ? 'soccer' : 'top'); }
  /* 12/18 (owner, on a phone shot of this sheet: "Maybe on this page we can say how many games are playing today from each sport in small
     lettering"): under each sport's name, how many of its games start on today's Central-time date. The games are the live ticker's
     /live-games.json (livetick.py: every sport on the site, yesterday to two days ahead, rewritten each build); the Soccer row adds up
     its leagues and tournaments. No file, no line - the sheet is as it was. */
  var GC = null, OWN = false, BACK = null;
  function marks(){ if(!sh) return; [].forEach.call(sh.querySelectorAll('[data-hk]'), function(e){ e.hidden = off(e.getAttribute('data-hk')); });
    [].forEach.call(sh.querySelectorAll('[data-sw]'), function(e){ e.setAttribute('aria-checked', String(!off(e.getAttribute('data-sw')))); });
    var n = window.bsSports ? bsSports.names() : [], h = sh.querySelector('.hid'); h.hidden = !n.length; h.querySelector('span').textContent = 'Turned off: ' + n.join(', '); }
  function counts(){
    var day = function(ms){ return new Date(ms).toLocaleDateString('en-CA', {timeZone: 'America/Chicago'}); };
    function fill(){ if(!sh || !GC) return; var t = day(Date.now()), n = {};
      GC.forEach(function(g){ if(!g || !g.ko || day(g.ko) !== t) return; n[g.sp] = (n[g.sp] || 0) + 1; var x = by[g.sp]; if(x && x.g === 'soccer') n.soccer = (n.soccer || 0) + 1; });
      [].forEach.call(sh.querySelectorAll('.gc[data-gc]'), function(e){ var c = n[e.getAttribute('data-gc')] || 0; e.textContent = c ? c + (c === 1 ? ' game' : ' games') + ' today' : 'No games today'; }); }
    if(GC) return fill();
    fetch('/live-games.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(d){ if(d && d.games && d.games.forEach){ GC = d.games; fill(); } }, function(){}); }
  function view(v, back){ if(!sh) return; var ed = sh.querySelector('.ed'); ed.hidden = v === 'soccer'; ed.classList.toggle('done', v === 'edit'); ed.textContent = v === 'edit' ? 'Done' : 'Edit'; sh.setAttribute('aria-label', v === 'edit' ? 'Your sports' : 'Choose a sport'); [].forEach.call(sh.querySelectorAll('.spslist'), function(d){ d.hidden = d.getAttribute('data-lv') !== v; });
    var w = sh.querySelector('.spslist[data-lv="' + v + '"]'), f = w && (v === 'edit' ? w.querySelector('.sw') : v === 'top' ? ((back && w.querySelector('button.sub')) || w.querySelector('.cur:not([hidden])') || w.querySelector('a:not([hidden])')) : (w.querySelector('a.cur') || w.querySelector('.back')));
    sh.querySelector('.in').scrollTop = 0; if(f) f.focus(); }
  /* turning off the sport you were on moves you to the next one: the pill, the bar and the menu are drawn for a sport, so the page is read again */
  function close(){ if(sh) sh.hidden = true; if(off(picked())) setk(first()); if(cur() !== k){ setk(cur()); location.reload(); return; } var f = BACK && BACK.isConnected && (OWN || !(sp && sp.offsetParent)) ? BACK : sp; if(f) f.focus(); }
  if(window.bsSports) bsSports.edit = function(){ open('edit'); };
  if(sp) sp.addEventListener('click', function(e){ e.preventDefault(); open(); });
  // 12/17: the menu's Soccer chip opens the sheet on its soccer list (delegated: the menu is redrawn when another sport is picked)
  document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('#sitenav .sprow a.spt'); if(!a) return; e.preventDefault();
    var n = document.getElementById('sitenav'); if(n) n.classList.remove('open'); open(a.getAttribute('data-view')); });
  // 1/1/27: the sport row on Boards and Live (strip()): its links are already this page in each sport; a tap remembers the sport, Soccer opens its list
  document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('.sptabs a[data-k]'); if(!a) return; var s = a.getAttribute('data-k');
    if(s !== 'soccer'){ setk(s); return; } e.preventDefault(); a.focus(); open('soccer'); });
  // the menu's Sports folder and the league pills go to the same page of the sport too (the sheet's own rows already carry it); the
  // footer tabs are left alone - they are this sport's own pages
  document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('#sitenav .sprow a[data-k], .nbsw a[href]'); if(!a) return;   /* 12/17: the menu's sport row (it was the Sports folder) */
    var h = a.getAttribute('href'), x = null; L.forEach(function(y){ if(y.on && y.p === h) x = y; }); if(!x) return;
    var d = dest(x.k); if(d && d !== h) a.setAttribute('href', d); setk(x.k); }, true);
} catch(e){} })();


/* the menu follows the sport (build_sport_pages.py, owner 12/1) */
(function(){ try{
  var M = {"nba":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"on\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/nba/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/nba/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/nba/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/nba/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/nba/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/nba/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/nba/first/\" data-opt class=\"\">First basket<small>Who scores first</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nba/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/nba/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/nba/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/nba/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/nba/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/nba/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/nba/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/nba/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News, who benefits</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/nba/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a><a href=\"/nba/benefits/\" data-opt class=\"\">Who benefits<small>When a starter is out</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nba/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/nba/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/nba/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/nba/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nba/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, my team, start or sit, trade calc, trade desk, schedule, survivor</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/nba/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/nba/team/\" data-opt class=\"\">My team<small>Start tonight, Sleeper import</small></a><a href=\"/nba/compare/\" data-opt class=\"\">Who should I start?<small>Players side by side</small></a><a href=\"/nba/trade/\" data-opt class=\"\">Trade calculator<small>Six weeks of value, both sides</small></a><a href=\"/nba/targets/\" data-opt class=\"\">Trade desk<small>Buy low, sell high</small></a><a href=\"/nba/schedule/\" data-opt class=\"\">Schedule planner<small>Games a week, back-to-backs</small></a><a href=\"/nba/survivor/\" data-opt class=\"\">Survivor<small>One team a night, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nba/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/nba/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/nba/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/nba/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/nba/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/nba/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/nba/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","cfb":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"on\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/cfb/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/cfb/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/cfb/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/cfb/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/cfb/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/cfb/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/cfb/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, teasers</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/cfb/teasers/\" data-opt class=\"\">Teaser finder<small>What teasing a college line wins</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/cfb/teams/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Teams</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/cfb/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/cfb/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, how we pick, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/cfb/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/cfb/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/cfb/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/cfb/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","cbb":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"on\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/cbb/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/cbb/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/cbb/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, heat map, bracket</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/cbb/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/cbb/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/cbb/bracket/\" data-opt class=\"\">Bracket<small>March Madness, with our chance on every game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/cbb/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/cbb/teams/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Teams</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/cbb/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/cbb/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/cbb/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/cbb/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/cbb/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","nhl":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"on\">NHL</a><a href=\"/sports/\" class=\"spt\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/nhl/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/nhl/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nhl/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, heat map</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/nhl/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/nhl/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/nhl/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/nhl/teams/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Teams</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/nhl/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nhl/team/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">My team</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/nhl/team/\" data-opt class=\"\">My team<small>Tonight's best lineup, free pickups</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/nhl/how/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">How we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/nhl/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","mlb":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/mlb/\" data-k=\"mlb\" class=\"on\">MLB</a><a href=\"/sports/\" class=\"spt\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/mlb/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/mlb/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","epl":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/epl/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/epl/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/epl/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/epl/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/epl/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/epl/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/epl/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/epl/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/epl/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/epl/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/epl/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/epl/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/epl/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/epl/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/epl/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/epl/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/epl/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/epl/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/epl/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/epl/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/epl/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/epl/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/epl/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/epl/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, my team, start or sit, transfers, fixtures, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/epl/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/epl/team/\" data-opt class=\"\">My team<small>Your fifteen: best eleven, captain</small></a><a href=\"/epl/compare/\" data-opt class=\"\">Who should I start?<small>Players side by side</small></a><a href=\"/epl/transfers/\" data-opt class=\"\">Transfer planner<small>Best buys by price and fixtures</small></a><a href=\"/epl/fixtures/\" data-opt class=\"\">Fixture planner<small>Six gameweeks, shaded</small></a><a href=\"/epl/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/epl/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/epl/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/epl/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/epl/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/epl/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/epl/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/epl/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","bundesliga":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/bundesliga/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/bundesliga/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/bundesliga/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/bundesliga/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/bundesliga/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/bundesliga/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/bundesliga/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/bundesliga/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/bundesliga/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/bundesliga/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/bundesliga/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/bundesliga/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/bundesliga/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/bundesliga/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/bundesliga/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/bundesliga/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/bundesliga/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/bundesliga/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/bundesliga/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/bundesliga/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/bundesliga/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/bundesliga/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/bundesliga/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/bundesliga/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/bundesliga/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/bundesliga/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/bundesliga/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/bundesliga/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","laliga":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/laliga/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/laliga/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/laliga/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/laliga/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/laliga/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/laliga/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/laliga/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/laliga/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/laliga/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/laliga/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/laliga/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/laliga/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/laliga/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/laliga/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/laliga/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/laliga/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/laliga/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/laliga/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/laliga/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/laliga/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/laliga/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/laliga/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/laliga/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/laliga/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/laliga/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/laliga/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/laliga/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/laliga/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","seriea":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/seriea/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/seriea/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/seriea/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/seriea/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/seriea/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/seriea/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/seriea/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/seriea/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/seriea/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/seriea/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/seriea/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/seriea/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/seriea/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/seriea/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/seriea/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/seriea/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/seriea/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/seriea/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/seriea/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/seriea/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/seriea/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/seriea/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/seriea/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/seriea/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/seriea/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/seriea/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/seriea/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/seriea/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","mls":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/mls/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/mls/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/mls/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/mls/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/mls/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/mls/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/mls/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","ligue1":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/ligue1/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/ligue1/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/ligue1/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/ligue1/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/ligue1/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/ligue1/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/ligue1/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/ligue1/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/ligue1/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/ligue1/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/ligue1/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/ligue1/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/ligue1/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/ligue1/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/ligue1/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/ligue1/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/ligue1/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/ligue1/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/ligue1/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/ligue1/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/ligue1/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/ligue1/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/ligue1/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/ligue1/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/ligue1/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/ligue1/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/ligue1/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/ligue1/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","ucl":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/ucl/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/ucl/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/ucl/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/ucl/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/ucl/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/ucl/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/ucl/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","europa":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/europa/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/europa/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/europa/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/europa/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/europa/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/europa/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/europa/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","conference":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/conference/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/conference/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/conference/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/conference/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/conference/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/conference/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/conference/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","facup":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/facup/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/facup/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/facup/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/facup/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/facup/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/facup/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/facup/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/facup/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/facup/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/facup/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/facup/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/facup/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/facup/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/facup/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/facup/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/facup/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/facup/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/facup/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/facup/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/facup/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/facup/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/facup/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/facup/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/facup/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/facup/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/facup/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/facup/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/facup/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/facup/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/facup/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/facup/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/facup/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/facup/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","carabao":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/carabao/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/carabao/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/carabao/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/carabao/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/carabao/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/carabao/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/carabao/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/carabao/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/carabao/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/carabao/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/carabao/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/carabao/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/carabao/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/carabao/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/carabao/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/carabao/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/carabao/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/carabao/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/carabao/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/carabao/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/carabao/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/carabao/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/carabao/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/carabao/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/carabao/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/carabao/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/carabao/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/carabao/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","copadelrey":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/copadelrey/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/copadelrey/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/copadelrey/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/copadelrey/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/copadelrey/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/copadelrey/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/copadelrey/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/copadelrey/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/copadelrey/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/copadelrey/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/copadelrey/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/copadelrey/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/copadelrey/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/copadelrey/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/copadelrey/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/copadelrey/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/copadelrey/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/copadelrey/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/copadelrey/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/copadelrey/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/copadelrey/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/copadelrey/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/copadelrey/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/copadelrey/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/copadelrey/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/copadelrey/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/copadelrey/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/copadelrey/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","dfbpokal":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/dfbpokal/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/dfbpokal/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/dfbpokal/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/dfbpokal/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/dfbpokal/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/dfbpokal/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/dfbpokal/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>","coppaitalia":"<div class=\"sprow\" aria-label=\"Sport\"><a href=\"/boards/\" data-k=\"nfl\" class=\"\">NFL</a><a href=\"/nba/\" data-k=\"nba\" class=\"\">NBA</a><a href=\"/cbb/\" data-k=\"cbb\" class=\"\">College hoops</a><a href=\"/cfb/\" data-k=\"cfb\" class=\"\">College FB</a><a href=\"/nhl/\" data-k=\"nhl\" class=\"\">NHL</a><a href=\"/sports/\" class=\"spt on\" data-view=\"soccer\">Soccer</a></div><a href=\"/me/\" class=\"mme\">My BetSweep</a><span class=\"plh\">Bet</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/build/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Parlay Builder</b><small class=\"dds\">Every Bet, value, matchups, streaks, hunches, first scorer, either-or</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Parlay Builder</span><div class=\"ddm\"><a href=\"/coppaitalia/build/\" data-opt class=\"\">Every Bet<small>Build a slip, see its chance</small></a><a href=\"/coppaitalia/best/\" data-opt class=\"\">Model's Best<small>The strongest reads in one list</small></a><a href=\"/coppaitalia/mismatches/\" data-opt class=\"\">Mismatch Board<small>Soft and tough matchups</small></a><a href=\"/coppaitalia/trends/\" data-opt class=\"\">Trend check<small>Hot streaks against the line</small></a><a href=\"/coppaitalia/hunches/\" data-opt class=\"\">Hunches<small>Three signals agree</small></a><a href=\"/coppaitalia/first/\" data-opt class=\"\">First goalscorer<small>Who scores first</small></a><a href=\"/coppaitalia/pairs/\" data-opt class=\"\">Either-or scorers<small>Two names, one leg</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Boards</b><small class=\"dds\">Boards, breakdowns, heat map, stocks</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Boards</span><div class=\"ddm\"><a href=\"/coppaitalia/\" data-opt class=\"\">Matchup Boards<small>One board per game</small></a><a href=\"/coppaitalia/previews/\" data-opt class=\"\">Game breakdowns<small>The read before the bet</small></a><a href=\"/coppaitalia/heat/\" data-opt class=\"\">Heat Map<small>Every edge on one screen</small></a><a href=\"/coppaitalia/stocks/\" data-opt class=\"\">Stock Market<small>Who is rising and falling</small></a></div></div><a href=\"/today/\" class=\"pl1\"><b>Today</b><small class=\"dds\">The Daily Sweep and tonight</small></a><a href=\"/coppaitalia/live/\" class=\"pl1\"><b>Games</b><small class=\"dds\">Live scores against the model</small></a><div class=\"dd\"><a class=\"ddb\" href=\"/social/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Tailgate</b><small class=\"dds\">Slips people posted, chats, contest</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Tailgate</span><div class=\"ddm\"><a href=\"/social/\" data-opt class=\"\">Tailgate<small>Slips people posted</small></a><a href=\"/tokens/\" data-opt class=\"\">Play<small>Free Pick'em, trivia, the Locker</small></a><a href=\"/messages/\" data-opt class=\"\">Messages<small>DMs and group chats</small></a><a href=\"/me/\" data-opt class=\"\">My slips<small>Every slip you saved, graded</small></a><a href=\"/coppaitalia/beat/\" data-opt class=\"\">Beat the model<small>Your five against its five</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/lines/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Lines</b><small class=\"dds\">Game lines, line shop, boosts</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Lines</span><div class=\"ddm\"><a href=\"/lines/\" data-opt class=\"\">Game lines<small>Every sport at three books, best price lit</small></a><a href=\"/coppaitalia/shop/\" data-opt class=\"\">Line shop<small>FanDuel against DraftKings</small></a><a href=\"/coppaitalia/boost/\" data-opt class=\"\">Boost finder<small>The best slip for a boost</small></a></div></div></div><span class=\"plh\">Dig in</span><div class=\"plg\"><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/news/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>News</b><small class=\"dds\">News</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">News</span><div class=\"ddm\"><a href=\"/coppaitalia/news/\" data-opt class=\"\">News desk<small>Who is out, doubtful or back</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/players/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Players &amp; Teams</b><small class=\"dds\">Players, teams, usage</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Players &amp; Teams</span><div class=\"ddm\"><a href=\"/coppaitalia/players/\" data-opt class=\"\">All players<small>Projections, chances, last five</small></a><a href=\"/coppaitalia/teams/\" data-opt class=\"\">Teams<small>Form, ranks, who is out</small></a><a href=\"/coppaitalia/usage/\" data-opt class=\"\">Usage trends<small>Rising and falling roles</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/fantasy/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Fantasy</b><small class=\"dds\">Fantasy, last man</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Fantasy</span><div class=\"ddm\"><a href=\"/coppaitalia/fantasy/\" data-opt class=\"\">Fantasy<small>Who to start this round</small></a><a href=\"/coppaitalia/lms/\" data-opt class=\"\">Last Man Standing<small>One team a round, never twice</small></a></div></div><div class=\"dd\"><a class=\"ddb\" href=\"/coppaitalia/receipts/\" aria-haspopup=\"true\"><span class=\"ddl\"><b>Record</b><small class=\"dds\">Receipts, season, bad beats, how we pick, how to read, every page</small></span> <i aria-hidden=\"true\">\u25be</i></a><span class=\"ddh\">Record</span><div class=\"ddm\"><a href=\"/coppaitalia/receipts/\" data-opt class=\"\">Receipts<small>Every game, graded</small></a><a href=\"/coppaitalia/season/\" data-opt class=\"\">Season<small>The season, graded</small></a><a href=\"/coppaitalia/badbeats/\" data-opt class=\"\">Missed by one<small>One short</small></a><a href=\"/coppaitalia/how/\" data-opt class=\"\">How BetSweep picks<small>The method and the proof</small></a><a href=\"/coppaitalia/guide/\" data-opt class=\"\">How to read BetSweep<small>Chances, prices, tags</small></a><a href=\"/coppaitalia/all/\" data-opt class=\"\">Every page<small>The whole sport on one screen</small></a></div></div></div><div class=\"plf\"><a href=\"/all/\">Every page</a><a href=\"/privacy/\">Privacy</a><a href=\"/terms/\">Terms</a><a href=\"/responsible-gambling/\">21+ Play responsibly</a></div>"}, k = 'nfl'; try { k = (window.__bsCur && window.__bsCur()) || localStorage.getItem('bs_sport') || (window.__bsLead && window.__bsLead()) || 'nfl'; } catch(e){}   /* 12/22: leadsport.py fills the blank after football, when it is on */
  if(!M[k]) return; var n = document.getElementById('sitenav'); if(!n) return; var tb = n.querySelector('.tabs'); if(!tb || tb.getAttribute('data-sport')) return;
  var p = location.pathname, ask = tb.querySelector('form'), keep = ask && ask.outerHTML;
  tb.innerHTML = M[k]; tb.setAttribute('data-sport', k);
  [].forEach.call(tb.querySelectorAll('a'), function(a){ var h = a.getAttribute('href'); if(h && h !== '/' && p.indexOf(h) === 0) a.classList.add('on'); });
  [].forEach.call(tb.querySelectorAll('.dd'), function(dd){ if(dd.querySelector('a.on')) dd.classList.add('on'); });
  if(window.matchMedia('(max-width:1240px)').matches){ var c = tb.querySelector('.dd.on'); if(c) c.classList.add('open'); }
  tb.addEventListener('click', function(e){ var b = e.target.closest('.ddb'); if(!b) return; e.stopPropagation(); var dd = b.parentNode, o = !dd.classList.contains('open');
    [].forEach.call(n.querySelectorAll('.dd.open'), function(x){ x.classList.remove('open'); x.querySelector('.ddb').setAttribute('aria-expanded', 'false'); });
    if(o){ dd.classList.add('open'); b.setAttribute('aria-expanded', 'true'); } });
} catch(e){} })();

/* analytics (owner 11/30): PostHog visits and taps, Sentry errors. See the Privacy Policy. */
(function(){ try{ var n = navigator; if(n.globalPrivacyControl || n.doNotTrack === '1' || window.doNotTrack === '1') return; if(/bot|crawl|spider|headless|lighthouse/i.test(n.userAgent || '')) return;
  // 12/18 (plan item 16): link scanners that run the page like a person. Meta opens every link posted on Instagram / Facebook within
  // seconds (facebook.com referrer, a new id each time) and a scanner on AWS does the same from a 2000 x 2000 screen; 20 of the 65
  // "people" PostHog counted 12/15-12/17 were these. No phone or monitor is 2000 x 2000.
  // Meta's own scanners (IPv6 2a03:2880::/32) can only be told by address: PostHog's custom bot rule "Meta link scanner" marks those.
  if(screen.width === 2000 && screen.height === 2000) return;
  if(!/(^|\.)betsweep\.co$/.test(location.hostname)) return;   // local copies and tests send nothing
  // 12/11 (owner: "Fix measurement first"): this device can opt out of visit counting. betsweep.co/me/#noanalytics or the switch on My
  // BetSweep sets bs_noan; #analytics clears it. Errors still go to Sentry. Read on every send, so the switch works without a reload.
  try { if(/^#no-?analytics$/i.test(location.hash)) localStorage.setItem('bs_noan', '1'); else if(/^#analytics$/i.test(location.hash)) localStorage.removeItem('bs_noan'); } catch(e){}
  function off(){ try { return localStorage.getItem('bs_noan') === '1'; } catch(e){ return false; } }
  function rid(){ return (Date.now().toString(36) + Math.random().toString(36).slice(2, 10)); }
  var did; try { did = localStorage.getItem('bs_aid') || ''; if(!did){ did = rid(); localStorage.setItem('bs_aid', did); } } catch(e){ did = rid(); }
  function sid(){ try { var t = Date.now(), v = JSON.parse(sessionStorage.getItem('bs_asid') || 'null'); if(!v || t - v.t > 30 * 60000) v = {id: rid(), t: t}; v.t = t; sessionStorage.setItem('bs_asid', JSON.stringify(v)); return v.id; } catch(e){ return did; } }
  function uid(){ try { var A = window.bsAccount; return A && A.user && A.user.id || null; } catch(e){ return null; } }
  var path = location.pathname.replace(/index\.html$/, ''), ref = document.referrer && document.referrer.indexOf(location.origin) !== 0 ? document.referrer.replace(/[?#].*$/, '') : '';
  // 12/15 audit (plan item 16): PostHog sorts people from bots by the browser's user agent ($raw_user_agent). Without it every event
  // read "Automation / no user agent", so bots could not be split out. The user agent is the browser's own public string (what every
  // web server already logs); $browser / $os / $device_type are read from it here, the way PostHog's own script does, for the
  // device breakdowns. in_app names the social app whose built-in browser opened the page (those send no referrer).
  var ua = String(n.userAgent || ''), refDom = (ref.match(/^https?:\/\/([^\/]+)/) || [])[1] || '$direct';
  var dev = /iPad|Tablet|PlayBook|Silk|Android(?!.*Mobi)/i.test(ua) || (n.platform === 'MacIntel' && n.maxTouchPoints > 1) ? 'Tablet' : (/Mobi|iPhone|iPod|Android/i.test(ua) ? 'Mobile' : 'Desktop');
  var os = /iPhone|iPad|iPod/.test(ua) || (n.platform === 'MacIntel' && n.maxTouchPoints > 1) ? 'iOS' : /Android/.test(ua) ? 'Android' : /CrOS/.test(ua) ? 'Chrome OS' : /Windows/.test(ua) ? 'Windows' : /Mac OS X|Macintosh/.test(ua) ? 'Mac OS X' : /Linux/.test(ua) ? 'Linux' : null;
  var br = /Instagram/.test(ua) ? 'Instagram' : /FBAN|FBAV|FB_IAB/.test(ua) ? 'Facebook Mobile' : /EdgA?\/|EdgiOS/.test(ua) ? 'Microsoft Edge' : /SamsungBrowser/.test(ua) ? 'Samsung Internet' : /OPR\/|Opera/.test(ua) ? 'Opera'
    : /FxiOS|Firefox\//.test(ua) ? 'Firefox' : /CriOS/.test(ua) ? 'Chrome iOS' : /Chrome\//.test(ua) ? 'Chrome' : /Safari\//.test(ua) ? (os === 'iOS' ? 'Mobile Safari' : 'Safari') : null;
  var app = /Instagram/.test(ua) ? 'instagram' : /FBAN|FBAV|FB_IAB/.test(ua) ? 'facebook' : /TwitterAndroid|Twitter for/i.test(ua) ? 'x' : /musical_ly|BytedanceWebview|TikTok/i.test(ua) ? 'tiktok' : /Snapchat/i.test(ua) ? 'snapchat' : null;
  // 12/18: an app's built-in browser often sends no referrer; name the app as the referring site so PostHog counts it as social, not direct.
  if(refDom === '$direct' && app) refDom = {instagram: 'instagram.com', facebook: 'facebook.com', x: 't.co', tiktok: 'tiktok.com', snapchat: 'snapchat.com'}[app];
  // 12/15: links posted on Instagram and X carry utm_ tags (PROMO_DESK "Link tags"). They are read once, kept for this visit (the
  // tab's 30-minute session) so taps and book taps carry the source too, then taken out of the address bar, so a link someone copies
  // and shares on does not credit the post that brought the first person. Every other part of the address is left as it was.
  var UTM = {}; try { var q = new URLSearchParams(location.search), got = false;
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function(k){ var v = q.get(k); if(v != null){ got = true; q.delete(k); if(v) UTM[k] = v.toLowerCase().replace(/[^a-z0-9_.-]/g, '').slice(0, 60); } });
    if(got){ sessionStorage.setItem('bs_utm', JSON.stringify({s: sid(), u: UTM})); var qs = q.toString(); history.replaceState(history.state, '', location.pathname + (qs ? '?' + qs : '') + location.hash); }
    else { var sv = JSON.parse(sessionStorage.getItem('bs_utm') || 'null'); if(sv && sv.s === sid()) UTM = sv.u || {}; } } catch(e){ UTM = {}; }
  function send(ev, props){ try { if(off()) return; var u = uid(), p = {distinct_id: u || did, $session_id: sid(), $current_url: location.origin + path + (location.hash && !/[@=]/.test(location.hash) ? location.hash : ''), $pathname: path, $host: location.host,
      $referrer: ref || '$direct', $referring_domain: refDom, $screen_width: screen.width, $screen_height: screen.height, $viewport_width: innerWidth, $lib: 'betsweep', $process_person_profile: !!u,
      $device_id: did, $raw_user_agent: ua.slice(0, 500), $device_type: dev, $os: os, $browser: br, in_app: app};
    for(var t in UTM) p[t] = UTM[t];
    for(var k in props) p[k] = props[k]; if(u) p.$anon_distinct_id = did;
    fetch('https://us.i.posthog.com/i/v0/e/', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json'}, body: JSON.stringify({api_key: 'phc_xU3dRCFYRPrj7oazEdJToPqFXVfprtqV2cBFZsQmh9i3', event: ev, properties: p, timestamp: new Date().toISOString()})}).catch(function(){}); } catch(e){} }
  send('$pageview', {});
  // a tap names the control, never what anyone typed or posted: the button's own label (cut short), its id / data- name, and a link's path on this site
  document.addEventListener('click', function(e){ var el = e.target && e.target.closest && e.target.closest('a,button,[role="button"],summary,label'); if(!el || el.__bsNudged || el.closest('.bd,.post .take,textarea,input')) return;
    var d = [].filter.call(el.attributes || [], function(a){ return /^data-/.test(a.name); }).map(function(a){ return a.name.slice(5); }).slice(0, 4).join(','), h = el.getAttribute('href') || '';
    var lab = (el.getAttribute('aria-label') || (el.matches('.msg *, .soc #feed *') ? '' : el.textContent) || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    send('tap', {el: el.tagName.toLowerCase(), id: el.id || null, data: d || null, label: lab || null, href: /^\//.test(h) ? h.replace(/[?#].*$/, '') : (h ? (h.match(/^https?:\/\/([^\/]+)/) || [])[1] || null : null)}); }, true);
  addEventListener('pagehide', function(){ send('$pageleave', {}); });
  // 12/22 (owner picked "Record it from every visitor" for real-phone page speed): one '$web_vitals' event per page view, named and
  // shaped the way PostHog's own script sends it, so its Web vitals tab reads it. Numbers only - how long this page took to answer,
  // paint and finish loading on this device - never what is on the page. LCP, CLS and INP are sent where the browser measures them
  // (most iPhones before iOS 26 give first paint and the load times only). Sent once: when the page is hidden or left, or 12 seconds
  // after it finished loading, whichever comes first.
  (function(){ var P = window.performance; if(!P || !P.getEntriesByType) return; var v = {lcp: 0, cls: 0, inp: 0}, sent = false;
    function ob(type, fn, extra){ try { var o = {type: type, buffered: true}; for(var k in (extra || {})) o[k] = extra[k]; new PerformanceObserver(function(l){ l.getEntries().forEach(fn); }).observe(o); } catch(e){} }
    ob('largest-contentful-paint', function(e){ v.lcp = e.startTime; });
    ob('layout-shift', function(e){ if(!e.hadRecentInput) v.cls += e.value; });
    ob('event', function(e){ if(e.interactionId && e.duration > v.inp) v.inp = e.duration; }, {durationThreshold: 40});
    function go(){ if(sent) return; var n = P.getEntriesByType('navigation')[0]; if(!n || !(n.responseStart > 0)) return; sent = true;
      var fcp = 0; try { P.getEntriesByType('paint').forEach(function(e){ if(e.name === 'first-contentful-paint') fcp = e.startTime; }); } catch(e){}
      var p = {ttfb_ms: Math.round(n.responseStart), dcl_ms: Math.round(n.domContentLoadedEventEnd || 0) || null, load_ms: Math.round(n.loadEventEnd || 0) || null, nav_type: n.type || null,
               html_kb: n.transferSize ? Math.round(n.transferSize / 1024) : null, net: (navigator.connection && navigator.connection.effectiveType) || null};
      if(fcp) p.$web_vitals_FCP_value = Math.round(fcp);
      if(v.lcp) p.$web_vitals_LCP_value = Math.round(v.lcp);
      if(window.PerformanceObserver && (PerformanceObserver.supportedEntryTypes || []).indexOf('layout-shift') >= 0) p.$web_vitals_CLS_value = Math.round(v.cls * 10000) / 10000;
      if(v.inp) p.$web_vitals_INP_value = Math.round(v.inp);
      send('$web_vitals', p); }
    document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'hidden') go(); });
    addEventListener('pagehide', go);
    function later(){ setTimeout(go, 12000); }
    if(document.readyState === 'complete') later(); else addEventListener('load', later);
  })();
  // 12/11: named events, so a FanDuel tap says which slip and sport it came from (the 'tap' above only knows the button's words).
  // Only what is already printed on the page is sent: the slip's short-link code, its public name, its price and the sport. Never
  // anything typed, never what a share or copy contained - only the betsweep.co page it pointed at.
  window.bsTrack = function(ev, props){ send(ev, props || {}); };
  // 12/22 (owner: "Please work on ALL items"; the 12/22 sheet's row 66): saves are counted. A save is a new record at the end of a
  // saved-slips list, made in the last few seconds (an account sync bringing older slips is not). slip_save = the record read back
  // from the browser; slip_save_failed = the browser refused the write or did not keep it (private mode, some in-app browsers).
  // Sent: where it was saved from, how many legs, which sports, a shared link's code. Never the legs, the name, a stake or a price.
  // My BetSweep sends saved_slip_seen when that slip is looked at again later (mehome.py), which closes the loop.
  try { var SETC = Storage.prototype.setItem, arr = function(v){ try { var b = JSON.parse(v); return Array.isArray(b) ? b : []; } catch(e){ return []; } };
    Storage.prototype.setItem = function(k, v){ var rec = null, n0 = 0, r;
      try { if(this === window.localStorage && (k === 'bs_xslips' || /^bs_slips_w\d+$/.test(k))){ var b = arr(v), z = b[b.length - 1]; n0 = arr(this.getItem(k)).length;
        if(z && b.length > n0 && Date.now() - (+(z.placed || z.saved) || 0) < 15000) rec = z; } } catch(e){}
      var tell = function(ok){ try { var sp = []; (rec.legs || []).forEach(function(l){ var q = (l && l.sp) || 'nfl'; if(sp.indexOf(q) < 0) sp.push(q); }); if(!sp.length) sp = ['nfl'];
        window.bsSaveLast = {t: Date.now(), ok: ok}; send(ok ? 'slip_save' : 'slip_save_failed', {from: rec.from || (rec.placed ? 'placed' : 'slip'), legs: (rec.legs || rec.keys || []).length, sports: sp.sort().join('+'), code: rec.code || null}); } catch(e){} };
      try { r = SETC.apply(this, arguments); } catch(err){ if(rec) tell(false); throw err; }
      if(rec){ var kept = 0; try { kept = arr(this.getItem(k)).length; } catch(e){} tell(kept > n0); }
      return r; }; } catch(e){}
  var SP = path.match(/^\/(nba|cbb|nhl|mlb|cfb|epl|bundesliga|laliga|seriea|mls|ligue1|ucl|europa|conference|facup|carabao|copadelrey|dfbpokal|coppaitalia)(\/|$)/), sport = SP ? SP[1] : 'nfl';
  var pageCode = (path.match(/^\/b\/([a-z0-9-]+)\/$/i) || [])[1] || null, pageName = pageCode ? document.title.replace(/\s*·\s*BetSweep\s*$/, '') : null;
  // 12/31: a bet on the reader's OWN slip is not a tap on a house slip. The Parlay Builder's "Your slip" step has the house strip inside it,
  // so its buttons took the strip's first code, and the betslip drawer over a /b/ page took that page's. A house card inside is still itself.
  var OWN = '#slip,.ezbar,#bslip,.bslip,.bsdr,.bsdrov';
  function slipOf(el){ var mine = !!(el && el.closest && el.closest(OWN) && !el.closest('article')), o = {slip: mine ? null : pageCode, slip_name: mine ? null : pageName, odds: null}, box = el;
    for(var i = 0; box && box !== document.body && i < 8; i++, box = box.parentElement){
      if(!mine && !o.slip && box.querySelector){ var s = box.querySelector('[data-url*="/b/"],[data-copy*="/b/"],a[href^="/b/"]'); if(s){ var mm = (s.getAttribute('data-url') || s.getAttribute('data-copy') || s.getAttribute('href') || '').match(/\/b\/([a-z0-9-]+)/i); if(mm) o.slip = mm[1]; } }
      if(!mine && !o.slip_name && box.querySelector){ var t = box.querySelector('[data-name]'); if(t) o.slip_name = (t.getAttribute('data-name') || '').slice(0, 60); }
      if(o.odds === null && box.getAttribute && box.getAttribute('data-odds')) o.odds = +box.getAttribute('data-odds') || null;
      if(box.matches && box.matches('article,.promo,.leg,.lg,li,.card,section,aside')) break; }
    return o; }
  document.addEventListener('click', function(e){ var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a) return;
    // 12/31: tgnudge.py holds a slip's sportsbook tap behind its sheet and stops the event before it gets here, then taps the link again
    // when the book opens. That second tap was skipped as "already counted", so no bet sent through the sheet was ever a book_tap (all 9
    // from 12/28 to 12/30). It is counted now, once: a tap that did get here first is not counted again.
    if(a.__bsNudged && Date.now() - (a.__bsBk || 0) < 18e5) return; a.__bsBk = a.__bsNudged ? 0 : Date.now();
    var bk = (a.getAttribute('href') || '').match(/^https?:\/\/[^\/]*(fanduel|draftkings|betmgm|caesars|espnbet|fanatics|bet365|hardrock|betrivers)\./i) || (a.getAttribute('href') || '').match(/^(hardrock):\/\//i); if(!bk) return;   /* 12/29: a Hard Rock parlay is an app link (hardrock://betslip/...), and none of those taps were counted */
    var o = slipOf(a), tc = window.bsTails && window.bsTails.code(a); if(tc) o.slip = tc;   /* 12/30: the Riding now strip and Tailgate posts were sent with no slip */
    var pm = (a.textContent || '').match(/([+-]\d{3,6})/); if(pm) o.odds = +pm[1];
    o.book = bk[1].toLowerCase(); o.sport = sport; o.kind = (a.closest('.sweep') || /^daily sweep/i.test(o.slip_name || '')) ? 'sweep' : (a.classList.contains('fdb') ? 'leg' : 'slip');
    send('book_tap', o); }, true);
  // a share or a copy: which betsweep.co page it pointed at (null for copied text without a link), and how
  function shared(how, d){ var t = typeof d === 'string' ? d : (d && (d.url || d.text)) || '', m = String(t).match(/betsweep\.co(\/[a-z0-9\/_-]*)?/i);
    send('share', {method: how, target: m ? (m[1] || '/') : null, sport: sport}); }
  try { if(n.share){ var sh0 = n.share.bind(n); n.share = function(d){ shared('native', d); return sh0(d); }; } } catch(e){}
  try { if(n.clipboard && n.clipboard.writeText){ var cw0 = n.clipboard.writeText.bind(n.clipboard); n.clipboard.writeText = function(t){ shared('copy', t); return cw0(t); }; } } catch(e){}
  // the Daily Sweep card seen (half of it on screen), once per card per page; a Daily Sweep's own /b/ page counts as seen on load
  function sweeps(){ try { if(pageCode && /^daily sweep/i.test(pageName || '')) send('sweep_viewed', {slip: pageCode, where: 'slip page', sport: sport});
    if(!window.IntersectionObserver) return; var io = new IntersectionObserver(function(es){ es.forEach(function(x){ if(!x.isIntersecting) return; io.unobserve(x.target);
      var o = slipOf(x.target.querySelector('.swshare,a[href^="/b/"]') || x.target); send('sweep_viewed', {slip: o.slip, day: x.target.getAttribute('data-day') || null, result: x.target.getAttribute('data-res') || null, where: path === '/' ? 'today' : path, sport: sport}); }); }, {threshold: 0.5});
    [].forEach.call(document.querySelectorAll('article.promo.sweep'), function(el){ io.observe(el); }); } catch(e){} }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sweeps); else sweeps();
  // sign-in: once per account per device. A sign_up is an account made in the last 24 hours (the first deploy also sends one
  // sign_in for each device that is already signed in).
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; if(!u || !u.id) return;
    try { if(localStorage.getItem('bs_an_si') === u.id) return; localStorage.setItem('bs_an_si', u.id); } catch(x){ return; }
    var age = u.created_at ? Date.now() - Date.parse(u.created_at) : NaN, fr = null;
    try { var f = JSON.parse(localStorage.getItem('bs_si_from') || 'null'); if(f && Date.now() - f.t < 864e5) fr = f.from; localStorage.removeItem('bs_si_from'); } catch(x){}
    send(age >= 0 && age < 864e5 ? 'sign_up' : 'sign_in', {from: fr}); });
  // Sentry: errors only
  window.sentryOnLoad = function(){ try { Sentry.init({sendDefaultPii: false, tracesSampleRate: 0, replaysSessionSampleRate: 0, replaysOnErrorSampleRate: 0, environment: 'production',
    beforeSend: function(ev){ try { var u = uid(); ev.user = u ? {id: u} : undefined; if(ev.request && ev.request.url) ev.request.url = ev.request.url.replace(/[?#].*$/, ''); } catch(x){} return ev; }}); } catch(e){} };
  // 12/24 (audit): Sentry had not recorded one error in 90 days and nothing had ever proved it could. betsweep.co/how/#errtest (any page that keeps its hash; the home page clears it) throws one
  // named error after the loader is in, so the owner can open that address once and see it arrive in Sentry. Nothing else reads the hash.
  if(/^#errtest$/i.test(location.hash)) addEventListener('load', function(){ setTimeout(function(){ throw new Error('BetSweep error tracking test (' + path + ')'); }, 1500); });
  var sc = document.createElement('script'); sc.src = 'https://js.sentry-cdn.com/c990af49cd4bf0cee9b57d945a12af03.min.js'; sc.crossOrigin = 'anonymous'; sc.async = true; document.head.appendChild(sc);
}catch(e){} })();
