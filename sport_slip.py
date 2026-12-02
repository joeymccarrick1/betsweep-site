"""The slip every other sport shares with its own Parlay Builder (owner 12/1 1:53 PM: "I want add buttons on the matchup builder just
like we have for nfl. I want that site wide for all leagues. I also want the parlay builder to look like how we have it for nfl on all
sports.").

One slip per sport, kept on the device (localStorage bs_sslip_<sport>): a list of whole legs, so a page needs no leg file to show a slip
that was started on another page. It wears the NFL slip's own markup and classes (template.html: aside.bslip, .slipbar, ul.legs2, the
book button), so it looks the same; it does not load the NFL slip's script, which prices NFL legs and nothing else.

A leg: {id, n: name, l: line, p: the model's chance, g: game id, gk: "COV v IPS", ko: kickoff ms,
        o: the book's price ("-145"), bn: the book's name, fd: [market, selection]}   (o, bn and fd only where a price is saved)

What it says, and does not: the model's chance of the whole slip (legs multiplied; a note when two share a game, because those move
together), the fair price of that chance, and the legs' posted prices multiplied when every leg has one and no two share a game. It
never states a same-game price: only the book prices that. The FanDuel button carries the legs whose numbers are saved.
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def css():
    """the NFL slip's own rules, for a page that does not wear template.html's stylesheet (the sport pages): every line of it that
    styles the slip or an add button, in order"""
    t = re.search(r"<style[^>]*>(.*?)</style>", open(os.path.join(HERE, "template.html"), encoding="utf-8").read(), re.S).group(1)
    keep = [ln for ln in t.split("\n") if re.search(r"bslip|addmini|bspulse|hasslip", ln) and "storyframe" not in ln]
    return "\n".join(keep) + "\n" + EXTRA_CSS


# what the sport slip adds to the NFL's rules: the price it is typed against, and a + inside a ladder rung or a stat tile
EXTRA_CSS = r"""
aside.bslip .ssask{margin:10px 14px 14px;padding:12px 14px;border:1.5px solid var(--ink);border-radius:14px;background:var(--card)} aside.bslip .ssask h3{margin:0 0 4px;font-family:var(--display);font-size:19px;letter-spacing:.02em}
aside.bslip .ssask p{margin:0 0 10px;font-size:13px;line-height:1.45;color:var(--mute)} aside.bslip .ssask p b{color:var(--ink)}
aside.bslip .ssaf{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px} aside.bslip .ssaf label{display:grid;gap:4px;font-size:12px;color:var(--mute)}
aside.bslip .ssaf label span{display:flex;align-items:center;gap:6px;border:1.5px solid var(--line);border-radius:10px;padding:4px 8px;background:var(--bg)} aside.bslip .ssaf label span i{font-style:normal;color:var(--mute)}
aside.bslip .ssaf input{flex:1;min-width:0;width:100%;font:inherit;font-size:16px;border:0;background:none;color:var(--ink);padding:5px 0;outline:0}
aside.bslip .ssaf button{flex:none;width:30px;height:30px;border-radius:8px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);font:700 17px/1 var(--display);cursor:pointer}
aside.bslip .ssab{display:flex;gap:8px} aside.bslip .ssab > *{flex:1;text-align:center;font:inherit;font-family:var(--display);font-weight:700;font-size:15px;letter-spacing:.03em;text-transform:uppercase;text-decoration:none;padding:10px 8px;border-radius:10px;border:1.5px solid var(--line);background:none;color:var(--ink);cursor:pointer}
aside.bslip .ssab > .pri{background:var(--ink);color:var(--bg);border-color:var(--ink)}
aside.bslip .sstyp{display:flex;align-items:center;gap:10px;margin:0 14px 10px;padding:8px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:13px;color:var(--mute)}
aside.bslip .sstyp input{flex:none;width:96px;font:inherit;font-size:16px;text-align:center;border:1.5px solid var(--line);border-radius:8px;padding:6px;background:var(--bg);color:var(--ink)}
aside.bslip i.sptag,.bslip i.sptag{font-style:normal;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.06em;border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute);margin-right:2px}
aside.bslip .sstyp b{font-weight:700;color:var(--ink)} aside.bslip .sstyp .up{color:var(--good)} aside.bslip .sstyp .dn{color:var(--bad)}
aside.bslip > ul.legs2 > li.l2 > .t > small i{font-style:normal;font-weight:700} aside.bslip > ul.legs2 > li.l2 > .t > small i.up{color:var(--good)} aside.bslip > ul.legs2 > li.l2 > .t > small i.dn{color:var(--bad)}
.nblad em .addmini{margin-left:2px;width:24px;height:24px;font-size:15px} .nblad em:has(.addmini){padding-right:3px;align-items:center}
.sl .sc .addmini.sca{position:absolute;right:8px;top:8px;bottom:auto;margin:0} .sl .sc:has(.sca){position:relative} .sl .sc:has(.sca) .sch > small{flex:0 0 100%;display:flex;align-items:center;min-height:28px;padding-right:36px;box-sizing:border-box}   /* owner 12/1 8:01 PM: at the bottom the + sat over '2+: 16%'. It now sits in the box's top corner, beside the label */
.eplmk span:has(.addmini){display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center} .eplmk span:has(.addmini) small{grid-column:1 / -1} .eplmk span .addmini{margin:0}
.addmini.in{font-size:14px}
.eplmk.eplres{grid-template-columns:repeat(3,minmax(0,1fr));padding-top:2px} .eplmk.cfadd{grid-template-columns:repeat(2,minmax(0,1fr))} .eplmk.cfadd b{font-size:15px;overflow-wrap:anywhere}
.card > .hd .tm .badge,.card:not(.summary) > .hd .tm > b{cursor:pointer}
"""

HTML = """<aside class="bslip" id="bslip" data-sport="__SPORT__" hidden>
 <div class="slipbar" id="bslipbar" role="button" tabindex="0" aria-expanded="false"><b>Your slip</b><span class="n">0</span></div>
 <h2>Your slip <span class="n"></span></h2>
 <div class="ssask" id="bslipAsk" hidden></div>
 <div class="price" id="bslipPrice"></div>
 <label class="sstyp" id="sstyp" hidden><span>Your book's price for the whole slip</span><input id="sstypv" inputmode="text" placeholder="+300" aria-label="The price your book shows for the whole slip"><span id="sstypo"></span></label>
 <ul id="bslipLegs" class="legs2"></ul>
 <div class="acts books3"><a class="fd" id="bslipSend" href="#" target="_blank" rel="noopener" aria-disabled="true">Bet on FanDuel</a></div>
 <p class="note" id="bslipNote"></p>
 <div class="acts tools2"><button type="button" class="pri" id="bslipCopy">Copy</button><a class="sec" id="bslipBuild" href="/__SPORT__/build/">Open in Parlay Builder</a><button type="button" id="bslipSave">Save</button><button type="button" id="bslipClear">Clear</button></div>
</aside>"""

JS = r"""(function(){
  var W = document.getElementById('bslip'); if(!W) return;
  /* owner 12/1 2:34 PM: "Our betslip needs to be able run across all pages on all sports. So I can add a leg from nfl, nba, and epl all
     at the same time and send it to Fanduel". One list for every sport but the NFL (bs_xslip; a leg says its sport), and the NFL slip's
     own legs as its pages last priced them (bs_xnfl, written by the NFL slip): this slip shows both, counts both, sends both. */
  var SPORT = W.getAttribute('data-sport'), KEY = 'bs_xslip', NKEY = 'bs_xnfl', ALWAYS = W.hasAttribute('data-always'), slip = [], subs = [], NFL = null;
  var TAG = {nfl: 'NFL', nba: 'NBA', cfb: 'CFB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS'};
  function $(s){ return document.querySelector(s); }
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function load(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); slip = Array.isArray(a) ? a.filter(function(l){ return l && l.id && l.p > 0 && l.p <= 1 && !(l.ko && Date.now() > l.ko); }) : []; } catch(e){ slip = []; }
    // a slip started before 12/1 2:34 PM sat in its own sport's list: brought into the one list, once
    try { Object.keys(TAG).forEach(function(sp){ var k = 'bs_sslip_' + sp, o = JSON.parse(localStorage.getItem(k) || 'null'); if(!Array.isArray(o)) return; o.forEach(function(l){ if(l && l.id && !has(l.id) && !(l.ko && Date.now() > l.ko)){ l.sp = sp; slip.push(l); } }); localStorage.removeItem(k); save(); }); } catch(e){}
    try { var m = JSON.parse(localStorage.getItem(NKEY) || 'null'); NFL = m && Array.isArray(m.legs) && m.legs.length ? m : null; if(NFL) NFL.legs = NFL.legs.filter(function(l){ return l && l.id && l.p > 0; }); } catch(e){ NFL = null; } }
  function nflLegs(){ return NFL ? NFL.legs : []; }
  // the NFL legs, priced now by the site's own slip maths (slipdrawer.py: window.bsSlip, the Parlay Builder's numbers) with FanDuel's
  // link numbers from /b/slipbk.json; the copy an NFL page left (bs_xnfl) is what shows until that answers, or if it cannot
  var nflBusy = false;
  function nflWords(l){ var m = l.m || ''; if(l.gl) return ''; if(m === 'First TD') return 'first TD'; if(m === 'Anytime TD') return 'anytime TD'; if(/^\d\+ TD$/.test(m)) return m;
    if(l.u || /^Under /.test(m)) return 'under ' + l.ln + ' ' + m.replace(/^Under /, '').toLowerCase(); return l.n + '+ ' + m.toLowerCase().replace(/\btds\b/, 'TDs'); }
  function nflRefresh(){ var B = window.bsSlip; if(!B || !B.load || nflBusy) return; nflBusy = true;
    B.load().then(function(){ var keys = B.get(); if(!keys.length){ nflBusy = false; if(NFL){ NFL = null; try { localStorage.removeItem(NKEY); } catch(e){} render(); } return; }
      var q = B.quote(keys); if(!q){ nflBusy = false; return; }
      return fetch('/b/slipbk.json').then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; }).then(function(bk){ var K = (bk && bk.legs) || {};
        var L = q.legs.map(function(l){ var r = K[l.k] || [], o = {id: 'nfl|' + l.k, k: l.k, sp: 'nfl', n: l.pl, l: nflWords(l), p: l.p, o: (l.o > 0 ? '+' : '') + Math.round(l.o), bn: 'FanDuel', g: 'nfl|' + l.g, gk: String(l.g).replace('-', ' @ '), ko: 0};
          if(r[0] && r[1]) o.fd = [String(r[0]), String(r[1])]; return o; });
        q.bad.forEach(function(b){ L.push({id: 'nfl|' + b.k, k: b.k, sp: 'nfl', n: String(b.k).split('|')[0], l: b.why === 'off' ? 'kicked off' : 'not on this week\'s board', p: 1, dead: 1, g: 'nfl|x' + b.k, gk: 'take it out', ko: 0}); });
        NFL = {w: B.week, legs: L, dec: q.dec || null, fair: q.p || null, same: !!q.same, dead: q.bad.length}; nflBusy = false; render(); }); }).catch(function(){ nflBusy = false; }); }
  // an NFL leg leaves from here too: out of the NFL slip's own list (its keys, by week) and out of the copy this page reads
  function dropNfl(id){ if(!NFL) return; var l = NFL.legs.filter(function(x){ return x.id === id; })[0]; NFL.legs = NFL.legs.filter(function(x){ return x.id !== id; }); NFL.dec = null; NFL.fair = null; NFL.dead = NFL.legs.filter(function(x){ return x.dead; }).length;
    try { var B = window.bsSlip; if(l && l.k && B && B.put){ B.put(B.get().filter(function(k){ return k !== l.k; })); if(!NFL.legs.length){ localStorage.removeItem(NKEY); NFL = null; } setTimeout(nflRefresh, 0); return; } } catch(e){}
    try { if(l && l.k && NFL.w){ var kk = 'bs_slipk_w' + NFL.w, a = JSON.parse(localStorage.getItem(kk) || '[]'); if(Array.isArray(a)) localStorage.setItem(kk, JSON.stringify(a.filter(function(k){ return k !== l.k; }))); }
      if(NFL.legs.length) localStorage.setItem(NKEY, JSON.stringify(NFL)); else { localStorage.removeItem(NKEY); NFL = null; } } catch(e){} }
  function save(){ try { if(slip.length) localStorage.setItem(KEY, JSON.stringify(slip)); else localStorage.removeItem(KEY); } catch(e){} }
  function has(id){ return slip.some(function(l){ return l.id === id; }); }
  function fair(p){ if(!(p > 0) || p >= 1) return '–'; return p >= 0.5 ? '-' + Math.round(p / (1 - p) * 100) : '+' + Math.round((1 - p) / p * 100); }
  function dec(o){ o = parseFloat(String(o).replace('+', '')); if(!o || Math.abs(o) < 100) return null; return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function dam(d){ return d >= 2 ? '+' + Math.round((d - 1) * 100) : '-' + Math.round(100 / (d - 1)); }
  function pct(p){ return (p * 100).toFixed(p < 0.1 ? 1 : 0) + '%'; }
  function FDID(x){ return /^[0-9]+(\.[0-9]+)?$/.test(String(x)); }
  // a + on a board: the leg is on the button, its player and game are read from the row and the card it sits in
  function fromBtn(b){
    if(b.hasAttribute('data-leg')){ try { return JSON.parse(b.getAttribute('data-leg')); } catch(e){ return null; } }
    var li = b.closest('li.pl'), card = b.closest('section.card'), nm = b.getAttribute('data-n');
    if(!nm && li){ var n = li.querySelector('.nm'); nm = n ? (n.childNodes[0] && n.childNodes[0].nodeType === 3 ? n.childNodes[0].nodeValue : n.textContent).trim() : ''; }
    var id = b.getAttribute('data-i'); if(id.charAt(0) === '~') id = (li ? li.getAttribute('data-pid') : '') + '|' + (card ? card.getAttribute('data-gid') : '') + '|' + id.slice(1);   // a player's leg: his id and the game's are on the row and the card
    var l = {id: id, n: nm || '', l: b.getAttribute('data-l') || '', p: parseFloat(b.getAttribute('data-p')), g: card ? (card.getAttribute('data-gid') || card.id) : '', gk: card ? (card.getAttribute('data-gk') || '') : '', ko: card ? +card.getAttribute('data-ko') || 0 : 0};
    var o = b.getAttribute('data-o'), f = (b.getAttribute('data-f') || '').split('|');
    if(o){ l.o = o; l.bn = b.getAttribute('data-b') || 'FanDuel'; }
    if(f.length === 2 && FDID(f[0]) && /^[0-9]+$/.test(f[1])) l.fd = f;
    return l.id && l.p > 0 ? l : null; }
  function mark(){ [].forEach.call(document.querySelectorAll('.addbs[data-i],.addbs[data-leg]'), function(b){ var id = b.getAttribute('data-i'); if(!id){ try { id = JSON.parse(b.getAttribute('data-leg')).id; } catch(e){} }
      else if(id.charAt(0) === '~'){ var li = b.closest('li.pl'), cd = b.closest('section.card'); id = (li ? li.getAttribute('data-pid') : '') + '|' + (cd ? cd.getAttribute('data-gid') : '') + '|' + id.slice(1); }
      var on = has(id);
      /* only a button whose state changed is touched. A soccer board has about 5,000 of these, and rewriting every one on each tap (text, class,
         attribute) made Safari re-check the page's :has() rules thousands of times: the page froze (owner's phone, 12/1 7:44 PM). */
      if((b.getAttribute('aria-pressed') === 'true') === on && b.hasAttribute('aria-pressed')) return;
      b.classList.toggle('in', on); b.textContent = on ? '✓' : '+'; b.setAttribute('aria-pressed', String(on)); }); }
  function toggle(l){ if(!l || !l.id) return; if(!l.sp) l.sp = SPORT; var k = -1; slip.forEach(function(x, i){ if(x.id === l.id) k = i; }); if(k >= 0) slip.splice(k, 1); else slip.push(l); save(); render(); var bar = $('#bslipbar'); bar.classList.remove('pulse'); void bar.offsetWidth; bar.classList.add('pulse'); }
  function render(){
    var NL = nflLegs(), n = slip.length + NL.length; W.hidden = !n && !ALWAYS; document.body.classList.toggle('hasslip', !W.hidden);
    [].forEach.call(W.querySelectorAll('.n'), function(x){ x.textContent = n; });
    mark(); subs.forEach(function(f){ try { f(slip); } catch(e){} });
    var ul = $('#bslipLegs'), send = $('#bslipSend'), note = $('#bslipNote'), typ = $('#sstyp');
    if(!n){ ul.innerHTML = '<li class="empty">Tap + on any leg to start a slip.</li>'; $('#bslipPrice').innerHTML = ''; $('#bslipbar b').textContent = 'Your slip'; send.setAttribute('aria-disabled', 'true'); send.setAttribute('href', '#'); note.textContent = ''; typ.hidden = true; return; }
    var p = 1, games = {}, same = false, d = 1, priced = true, about = false;
    slip.forEach(function(l){ p *= l.p; if(games[l.g]) same = true; games[l.g] = 1; var x = l.o ? dec(l.o) : null; if(x) d *= x; else priced = false; });
    // the NFL legs: the NFL slip's own numbers for them together when it left them (same-game legs joined its way), else one by one
    if(NL.length && NFL.dead){ priced = false; p = NaN; }
    else if(NL.length){ if(NFL.fair > 0 && NFL.dec > 1){ p *= NFL.fair; d *= NFL.dec; about = !!NFL.same; }
      else { var ng = {}; NL.forEach(function(l){ p *= l.p; if(ng[l.g]) same = true; ng[l.g] = 1; var x = l.o ? dec(l.o) : null; if(x) d *= x; else priced = false; }); } }
    var book = priced && !same ? d : null, edge = book ? (p - 1 / book) * 100 : null, ALL = NL.concat(slip);
    $('#bslipbar b').textContent = n + ' leg' + (n > 1 ? 's' : '') + (book ? ' · ' + (about ? '≈' : '') + dam(book) : '') + (p >= 0 ? ' · fair ' + fair(p) : '');
    $('#bslipPrice').innerHTML = '<div><small>' + (book ? 'Posted prices' : 'Book price') + '</small><b>' + (book ? (about ? '≈ ' : '') + dam(book) : '–') + '</b><span>' + (book ? (about ? 'NFL same-game legs estimated, the rest multiplied' : n > 1 ? 'the legs\' prices multiplied' : 'this leg') : same && priced ? 'same game: only the book prices it' : 'not every leg has a saved price') + '</span></div>'
      + '<div><small>Model</small><b>' + (p >= 0 ? pct(p) : '–') + '</b><span>' + (p >= 0 ? 'to hit · fair ' + fair(p) : 'an NFL leg has kicked off or left the board: take it out') + (edge != null ? ' · edge <i class="e ' + (edge >= 0 ? 'up' : 'dn') + '">' + (edge >= 0 ? '+' : '') + edge.toFixed(1) + '</i>' : '') + '</span></div>';
    ul.innerHTML = ALL.map(function(l){ var bk = l.o ? dec(l.o) : null, e = bk ? (l.p - 1 / bk) * 100 : null;
      return '<li class="l2"><span class="t"><b>' + E(l.n) + (l.l ? ' <span style="font-weight:500;color:var(--mute)">' + E(l.l) + '</span>' : '') + '</b><small><i class="sptag">' + E(TAG[l.sp] || '') + '</i> ' + E(l.gk) + '' + (l.dead ? '' : ' · model ' + pct(l.p)) + (bk ? ' vs ' + E(l.bn || 'book') + ' ' + pct(1 / bk) + ' · <i class="' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>' : '') + '</small></span>'
        + '<em class="o2"' + (l.o ? '' : ' style="font-size:13px;color:var(--mute);font-weight:600" title="No book price saved: the fair price of the model\'s chance"') + '>' + (l.dead ? '–' : l.o ? E(l.o) : 'fair ' + fair(l.p)) + '</em><button type="button" class="x" data-x="' + E(l.id) + '" aria-label="Remove ' + E(l.n) + ' ' + E(l.l) + '">✕</button></li>'; }).join('');
    var ok = ALL.filter(function(l){ return l.fd && FDID(l.fd[0]) && /^[0-9]+$/.test(l.fd[1]) && !(l.ko && Date.now() > l.ko); });
    if(ok.length){ send.setAttribute('href', 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd[1]); }).join('&')); send.setAttribute('aria-disabled', 'false'); }
    else { send.setAttribute('href', '#'); send.setAttribute('aria-disabled', 'true'); }
    note.textContent = (ok.length ? 'Opens FanDuel with ' + ok.length + ' of ' + n + ' leg' + (n > 1 ? 's' : '') + ' on your betslip at FanDuel\'s current price. Read every leg there before you place it. ' : 'FanDuel links are not saved for these legs yet: add them on FanDuel by hand. ')
      + (ok.length && ok.length < n ? 'Add by hand: ' + ALL.filter(function(l){ return ok.indexOf(l) < 0; }).map(function(l){ return l.n + ' ' + l.l; }).join('; ') + '. ' : '')
      + (same ? 'Two or more legs share a game, so they move together: the model\'s chance here multiplies them as if separate and is a rough guide.' : '');
    LAST = {book: book, p: p >= 0 ? p : null, about: about};
    typ.hidden = !(p >= 0); if(p >= 0) typed(p); }
  function typed(p){ var v = $('#sstypv').value, o = $('#sstypo'), d = dec(v); if(!d){ o.textContent = ''; return; } var e = (p - 1 / d) * 100; o.innerHTML = '<b class="' + (e >= 0 ? 'up' : 'dn') + '">Edge ' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</b> · needs ' + (100 / d).toFixed(0) + '%'; }
  document.addEventListener('click', function(ev){
    var b = ev.target.closest && ev.target.closest('.addbs'); if(b && (b.hasAttribute('data-i') || b.hasAttribute('data-leg'))){ ev.preventDefault(); ev.stopPropagation(); toggle(fromBtn(b)); return; }
    var x = ev.target.closest && ev.target.closest('#bslip .x[data-x]'); if(x){ var id = x.getAttribute('data-x'); if(id.indexOf('nfl|') === 0) dropNfl(id); else { slip = slip.filter(function(l){ return l.id !== id; }); save(); } render(); return; }
    if(ev.target.closest && ev.target.closest('#bslipSend[aria-disabled="true"]')){ ev.preventDefault(); return; }
  }, true);
  function openBar(){ W.classList.toggle('open'); $('#bslipbar').setAttribute('aria-expanded', String(W.classList.contains('open'))); }
  $('#bslipbar').addEventListener('click', openBar);
  $('#bslipbar').addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); openBar(); } });
  $('#bslipClear').addEventListener('click', function(){ slip = []; save(); nflLegs().slice().forEach(function(l){ dropNfl(l.id); }); render(); W.classList.remove('open'); });
  $('#bslipCopy').addEventListener('click', function(){ var t = nflLegs().concat(slip).map(function(l){ return l.n + ' ' + l.l + (l.o ? ' ' + l.o : '') + ' (' + l.gk + ')'; }).join('\n'), b = this;
    var done = function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Copy'; }, 1500); };
    if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, function(){}); });
  $('#sstypv').addEventListener('input', function(){ render(); });
  window.addEventListener('storage', function(e){ if(e.key === KEY || e.key === NKEY){ load(); render(); } else if(/^bs_slipk_w/.test(e.key || '')) nflRefresh(); });
  window.addEventListener('pageshow', function(){ load(); render(); nflRefresh(); setTimeout(askPlaced, 400); });
  document.addEventListener('bs:fill', function(){ mark(); });   /* a player's row was just written into the page (build_nba.py fill): tick the legs already on the slip */
  /* ---- Save, and "Did you place it?" (owner 12/1: one slip across every sport; this is its record) ----
     A slip with any non-NFL leg is kept in its own device list, bs_xslips, not in the NFL week lists: those are graded from NFL box scores
     and a slip with an EPL leg in it would be marked won on its NFL legs alone. My BetSweep shows this list and grades each leg from
     /<sport>/res.json. Device only: it is not in the account's synced keys. Which book the slip went to is not written down. */
  var LAST = {book: null, p: null, about: false}, XS = 'bs_xslips', WENT = 'bs_xwent';
  function nflWeek(){ var w = null; try { for(var i = 0; i < localStorage.length; i++){ var m = /^bs_slipk_w(\d+)$/.exec(localStorage.key(i) || ''); if(m && (JSON.parse(localStorage.getItem(m[0]) || '[]') || []).length) w = Math.max(w || 0, +m[1]); } } catch(e){} return w; }
  function sigNow(){ return nflLegs().concat(slip).map(function(l){ return l.id; }).sort().join('\n'); }
  function keep(placed, odds, wager){ var ALL = nflLegs().concat(slip); if(!ALL.length) return null;
    var list = []; try { list = JSON.parse(localStorage.getItem(XS) || '[]'); if(!Array.isArray(list)) list = []; } catch(e){ list = []; }
    var est = LAST.book ? +dam(LAST.book).replace('+', '') : null, o = odds != null ? odds : est;
    var rec = {id: 'x' + Date.now().toString(36), name: 'Slip ' + (list.length + 1) + (o != null ? ' · ' + (o > 0 ? '+' : '') + o : ''), odds: o, fair: LAST.p != null ? Math.round(LAST.p * 10000) / 10000 : null, saved: Date.now(),
      legs: ALL.map(function(l){ var x = {id: l.id, sp: l.sp, n: l.n, l: l.l, p: l.p, g: l.g, gk: l.gk, ko: l.ko || null}; if(l.o) x.o = l.o; if(l.k) x.k = l.k; return x; })};
    if(placed) rec.placed = Date.now(); if(wager > 0) rec.wager = Math.round(wager * 100) / 100;
    if(ALL.some(function(l){ return l.sp === 'nfl'; })) rec.w = nflWeek();
    list.push(rec); if(list.length > 200) list = list.slice(-200);
    try { localStorage.setItem(XS, JSON.stringify(list)); } catch(e){ return null; } return rec; }
  function went(){ try { return JSON.parse(sessionStorage.getItem(WENT) || 'null'); } catch(e){ return null; } }
  function setWent(w){ try { if(w) sessionStorage.setItem(WENT, JSON.stringify(w)); else sessionStorage.removeItem(WENT); } catch(e){} }
  function askBox(html){ var a = $('#bslipAsk'); a.innerHTML = html; a.hidden = !html; if(html){ W.classList.add('open'); $('#bslipbar').setAttribute('aria-expanded', 'true'); } }
  function askPlaced(){ var w = went(); if(!w || w.asked) return; var age = Date.now() - w.t; if(age < 2500 || age > 2 * 3600e3) return;
    if(w.sig !== sigNow() || !w.sig){ setWent(null); return; }
    w.asked = 1; setWent(w); var est = LAST.book ? +dam(LAST.book).replace('+', '') : null, neg = est != null && est < 0;
    askBox('<h3>Did you place it?</h3><p>' + (est != null ? 'Our price for it was ' + (LAST.about ? 'about ' : '') + (est > 0 ? '+' : '') + est + '. ' : '') + 'Type what FanDuel gave you and it is saved at that price and graded on My BetSweep.</p>'
      + '<div class="ssaf"><label>The price you got<span><button type="button" id="ssasg" data-s="' + (neg ? '-' : '+') + '" aria-label="Plus or minus price">' + (neg ? '−' : '+') + '</button><input id="ssapo" type="text" inputmode="numeric" autocomplete="off" maxlength="6" value="' + (est != null ? Math.abs(est) : '') + '" aria-label="The price you got"></span></label>'
      + '<label>Your bet<span><i>$</i><input id="ssapw" type="text" inputmode="decimal" autocomplete="off" maxlength="7" placeholder="optional" aria-label="Your bet in dollars"></span></label></div>'
      + '<div class="ssab"><button type="button" class="pri" id="ssayes">Yes, track it</button><button type="button" id="ssano">Not yet</button></div>'); }
  function clearAll(){ slip = []; save(); nflLegs().slice().forEach(function(l){ dropNfl(l.id); }); render(); }
  W.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return;
    if(t.closest('#bslipSend') && $('#bslipSend').getAttribute('aria-disabled') !== 'true'){ setWent({t: Date.now(), sig: sigNow()}); return; }
    if(t.closest('#bslipSave')){ var b = $('#bslipSave'), r = keep(false, null, null); b.textContent = r ? 'Saved ✓' : 'Save'; if(r) setTimeout(function(){ b.textContent = 'Save'; }, 1800); return; }
    if(t.closest('#ssasg')){ var sg = $('#ssasg'), neg = sg.getAttribute('data-s') !== '-'; sg.setAttribute('data-s', neg ? '-' : '+'); sg.textContent = neg ? '−' : '+'; return; }
    if(t.closest('#ssano')){ askBox(''); return; }
    if(t.closest('#ssadone')){ askBox(''); W.classList.remove('open'); return; }
    if(t.closest('#ssayes')){ var n = parseInt(String($('#ssapo').value).replace(/[^0-9]/g, ''), 10), wg = parseFloat(String($('#ssapw').value).replace(/[^0-9.]/g, ''));
      var r2 = keep(true, n >= 100 ? ($('#ssasg').getAttribute('data-s') === '-' ? -n : n) : null, wg); setWent(null);
      if(!r2){ askBox('<p>This browser would not save it.</p><div class="ssab"><button type="button" id="ssano">Close</button></div>'); return; }
      clearAll(); W.hidden = false; document.body.classList.add('hasslip');
      askBox('<h3>Tracking it</h3><p>Saved as <b>' + E(r2.name) + '</b>' + (r2.wager ? ', $' + r2.wager.toFixed(2) + ' on it' : '') + '. My BetSweep grades it leg by leg after the games.</p><div class="ssab"><a class="pri" href="/me/#xslips">My BetSweep</a><button type="button" id="ssadone">Done</button></div>'); return; }
  });
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) setTimeout(askPlaced, 300); });
  window.addEventListener('focus', function(){ setTimeout(askPlaced, 300); });
  window.BSSlip = {has: has, toggle: toggle, legs: function(){ return slip.slice(); }, on: function(f){ subs.push(f); }, refresh: function(L){ var ch = false; slip = slip.map(function(l){ var x = L[l.id]; if(x){ ch = true; return x; } return l; }); if(ch){ save(); render(); } }, mark: mark};
  load(); render(); nflRefresh();
})();"""


def block(sport, always=False):
    """the slip and its script, for the end of a page"""
    h = HTML.replace("__SPORT__", E(sport))
    if always: h = h.replace(' hidden>', ' data-always hidden>', 1)
    return "<style>" + EXTRA_CSS + "</style>\n" + h + "\n<script>" + JS + "</script>\n"


def btn(leg_id, line, p, name=None, odds=None, book=None, fd=None, cls="", what=None):
    """a + for a board: the leg rides on the button (its player and game are read from the row and card around it)"""
    if p is None or not (0 < float(p) <= 1): return ""
    a = f' data-i="{E(leg_id)}" data-l="{E(line)}" data-p="{float(p):.3f}"'
    if name: a += f' data-n="{E(name)}"'
    if odds is not None: a += f' data-o="{E(odds)}"' + (f' data-b="{E(book)}"' if book and book != "FanDuel" else "")
    if fd and len(fd) == 2: a += f' data-f="{E(fd[0])}|{E(fd[1])}"'
    t = E(what or f"{name + ' ' if name else ''}{line}")
    return f'<button type="button" class="addmini addbs{(" " + cls) if cls else ""}"{a} aria-label="Add {t}">+</button>'


def leg_json(l):
    return json.dumps(l, separators=(",", ":"), ensure_ascii=False)


# The other sports' legs inside the NFL's two slips (template.html's page slip, build_builder.py's own). They keep pricing NFL legs their
# own way; this adds the rest: rows for the other sports' legs, the headline price and chance with them multiplied in (they are other
# games, so independent of the NFL legs), their numbers on the FanDuel link, and a copy of the NFL legs as just priced (bs_xnfl) for
# the other sports' pages to show. build_site.py puts it wherever a page says /*XSLIPJS*/.
XJS = r"""(function(){
  if(window.BSX) return;   // a page with its own copy (the boards, the builder) also loads the site script's: once
  var XK = 'bs_xslip', NK = 'bs_xnfl', cur = null, TAG = {nba: 'NBA', cfb: 'CFB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS'};
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  try { var st = document.createElement('style'); st.textContent = 'i.sptag{font-style:normal;font-family:var(--display);font-weight:700;font-size:10px;letter-spacing:.06em;border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute);margin-right:2px}'; document.head.appendChild(st); } catch(e){}
  function legs(){ try { var a = JSON.parse(localStorage.getItem(XK) || '[]'); return Array.isArray(a) ? a.filter(function(l){ return l && l.id && l.p > 0 && l.p <= 1 && !(l.ko && Date.now() > l.ko); }) : []; } catch(e){ return []; } }
  function save(a){ try { if(a.length) localStorage.setItem(XK, JSON.stringify(a)); else localStorage.removeItem(XK); } catch(e){} }
  function dec(o){ o = parseFloat(String(o).replace('+', '')); if(!o || Math.abs(o) < 100) return null; return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  function dam(d){ return d >= 2 ? '+' + Math.round((d - 1) * 100) : '-' + Math.round(100 / (d - 1)); }
  function fair(p){ if(!(p > 0) || p >= 1) return '–'; return p >= 0.5 ? '-' + Math.round(p / (1 - p) * 100) : '+' + Math.round((1 - p) / p * 100); }
  function pct(p){ return (p * 100).toFixed(p < 0.1 ? 1 : 0) + '%'; }
  function ok(x){ return x && /^[0-9]+(\.[0-9]+)?$/.test(String(x[0])) && /^[0-9]+$/.test(String(x[1])); }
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
    if(o.bar) o.bar.textContent = n + ' leg' + (n > 1 ? 's' : '') + (d ? ' · FD ' + (about ? '≈' : '') + dam(d) : '') + (p != null ? ' · fair ' + fair(p) : '');
    var A = (N.legs || []).filter(function(l){ return ok(l.fd) && !(l.ko && Date.now() > l.ko); }), B = X.filter(function(l){ return ok(l.fd); }), pairs = A.concat(B).map(function(l){ return l.fd; });
    /* 12/1: the page has marked its button data-whole - an NFL leg on the slip is one it cannot price, so the button opens the whole slip in the
       Parlay Builder and its note says so. That stands: no partial link is written over it. */
    if(o.send && o.send.getAttribute('data-whole')){ (o.others || []).forEach(function(a){ if(a){ a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); } }); return X.length; }
    if(o.send){ if(pairs.length){ o.send.href = 'https://sportsbook.fanduel.com/addToBetslip?' + pairs.map(function(f, i){ return 'marketId[' + i + ']=' + encodeURIComponent(f[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(f[1]); }).join('&'); o.send.removeAttribute('aria-disabled'); }
      else { o.send.href = '#'; o.send.setAttribute('aria-disabled', 'true'); } }
    (o.others || []).forEach(function(a){ if(a){ a.setAttribute('aria-disabled', 'true'); a.setAttribute('href', '#'); a.title = 'This link carries NFL legs only: take the other sports\' legs out to use it'; a.style.opacity = '.35'; } });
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
})();"""
