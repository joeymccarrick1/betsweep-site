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
aside.bslip .sstyp{display:flex;align-items:center;gap:10px;margin:0 14px 10px;padding:8px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:13px;color:var(--mute)}
aside.bslip .sstyp input{flex:none;width:96px;font:inherit;font-size:16px;text-align:center;border:1.5px solid var(--line);border-radius:8px;padding:6px;background:var(--bg);color:var(--ink)}
aside.bslip .sstyp b{font-weight:700;color:var(--ink)} aside.bslip .sstyp .up{color:var(--good)} aside.bslip .sstyp .dn{color:var(--bad)}
aside.bslip > ul.legs2 > li.l2 > .t > small i{font-style:normal;font-weight:700} aside.bslip > ul.legs2 > li.l2 > .t > small i.up{color:var(--good)} aside.bslip > ul.legs2 > li.l2 > .t > small i.dn{color:var(--bad)}
.nblad em .addmini{margin-left:2px;width:24px;height:24px;font-size:15px} .nblad em:has(.addmini){padding-right:3px;align-items:center}
.sl .sc .addmini.sca{position:absolute;right:8px;bottom:8px;margin:0} .sl .sc:has(.sca){position:relative} .sl .sc:has(.sca) .fd{padding-right:34px}
.eplmk span:has(.addmini){display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center} .eplmk span:has(.addmini) small{grid-column:1 / -1} .eplmk span .addmini{margin:0}
.addmini.in{font-size:14px}
.eplmk.eplres{grid-template-columns:repeat(3,minmax(0,1fr));padding-top:2px} .eplmk.cfadd{grid-template-columns:repeat(2,minmax(0,1fr))} .eplmk.cfadd b{font-size:15px;overflow-wrap:anywhere}
.card > .hd .tm .badge,.card:not(.summary) > .hd .tm > b{cursor:pointer}
"""

HTML = """<aside class="bslip" id="bslip" data-sport="__SPORT__" hidden>
 <div class="slipbar" id="bslipbar" role="button" tabindex="0" aria-expanded="false"><b>Your slip</b><span class="n">0</span></div>
 <h2>Your slip <span class="n"></span></h2>
 <div class="price" id="bslipPrice"></div>
 <label class="sstyp" id="sstyp" hidden><span>Your book's price for the whole slip</span><input id="sstypv" inputmode="text" placeholder="+300" aria-label="The price your book shows for the whole slip"><span id="sstypo"></span></label>
 <ul id="bslipLegs" class="legs2"></ul>
 <div class="acts books3"><a class="fd" id="bslipSend" href="#" target="_blank" rel="noopener" aria-disabled="true">Bet on FanDuel</a></div>
 <p class="note" id="bslipNote"></p>
 <div class="acts tools2"><button type="button" class="pri" id="bslipCopy">Copy</button><a class="sec" id="bslipBuild" href="/__SPORT__/build/">Open in Parlay Builder</a><button type="button" id="bslipClear">Clear</button></div>
</aside>"""

JS = r"""(function(){
  var W = document.getElementById('bslip'); if(!W) return;
  var SPORT = W.getAttribute('data-sport'), KEY = 'bs_sslip_' + SPORT, ALWAYS = W.hasAttribute('data-always'), slip = [], subs = [];
  function $(s){ return document.querySelector(s); }
  function E(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function load(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); slip = Array.isArray(a) ? a.filter(function(l){ return l && l.id && l.p > 0 && l.p <= 1 && !(l.ko && Date.now() > l.ko); }) : []; } catch(e){ slip = []; } }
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
      var on = has(id); b.classList.toggle('in', on); b.textContent = on ? '✓' : '+'; b.setAttribute('aria-pressed', String(on)); }); }
  function toggle(l){ if(!l || !l.id) return; var k = -1; slip.forEach(function(x, i){ if(x.id === l.id) k = i; }); if(k >= 0) slip.splice(k, 1); else slip.push(l); save(); render(); var bar = $('#bslipbar'); bar.classList.remove('pulse'); void bar.offsetWidth; bar.classList.add('pulse'); }
  function render(){
    var n = slip.length; W.hidden = !n && !ALWAYS; document.body.classList.toggle('hasslip', !W.hidden);
    [].forEach.call(W.querySelectorAll('.n'), function(x){ x.textContent = n; });
    mark(); subs.forEach(function(f){ try { f(slip); } catch(e){} });
    var ul = $('#bslipLegs'), send = $('#bslipSend'), note = $('#bslipNote'), typ = $('#sstyp');
    if(!n){ ul.innerHTML = '<li class="empty">Tap + on any leg to start a slip.</li>'; $('#bslipPrice').innerHTML = ''; $('#bslipbar b').textContent = 'Your slip'; send.setAttribute('aria-disabled', 'true'); send.setAttribute('href', '#'); note.textContent = ''; typ.hidden = true; return; }
    var p = 1, games = {}, same = false, d = 1, priced = true;
    slip.forEach(function(l){ p *= l.p; if(games[l.g]) same = true; games[l.g] = 1; var x = l.o ? dec(l.o) : null; if(x) d *= x; else priced = false; });
    var book = priced && !same ? d : null, edge = book ? (p - 1 / book) * 100 : null;
    $('#bslipbar b').textContent = n + ' leg' + (n > 1 ? 's' : '') + (book ? ' · ' + dam(book) : '') + ' · fair ' + fair(p);
    $('#bslipPrice').innerHTML = '<div><small>' + (book ? 'Posted prices' : 'Book price') + '</small><b>' + (book ? dam(book) : '–') + '</b><span>' + (book ? (n > 1 ? 'the legs\' prices multiplied' : 'this leg') : same && priced ? 'same game: only the book prices it' : 'not every leg has a saved price') + '</span></div>'
      + '<div><small>Model</small><b>' + pct(p) + '</b><span>to hit · fair ' + fair(p) + (edge != null ? ' · edge <i class="e ' + (edge >= 0 ? 'up' : 'dn') + '">' + (edge >= 0 ? '+' : '') + edge.toFixed(1) + '</i>' : '') + '</span></div>';
    ul.innerHTML = slip.map(function(l){ var bk = l.o ? dec(l.o) : null, e = bk ? (l.p - 1 / bk) * 100 : null;
      return '<li class="l2"><span class="t"><b>' + E(l.n) + (l.l ? ' <span style="font-weight:500;color:var(--mute)">' + E(l.l) + '</span>' : '') + '</b><small>' + E(l.gk) + ' · model ' + pct(l.p) + (bk ? ' vs ' + E(l.bn || 'book') + ' ' + pct(1 / bk) + ' · <i class="' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>' : '') + '</small></span>'
        + '<em class="o2"' + (l.o ? '' : ' style="font-size:13px;color:var(--mute);font-weight:600" title="No book price saved: the fair price of the model\'s chance"') + '>' + (l.o ? E(l.o) : 'fair ' + fair(l.p)) + '</em><button type="button" class="x" data-x="' + E(l.id) + '" aria-label="Remove ' + E(l.n) + ' ' + E(l.l) + '">✕</button></li>'; }).join('');
    var ok = slip.filter(function(l){ return l.fd && FDID(l.fd[0]) && /^[0-9]+$/.test(l.fd[1]); });
    if(ok.length){ send.setAttribute('href', 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd[0]) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd[1]); }).join('&')); send.setAttribute('aria-disabled', 'false'); }
    else { send.setAttribute('href', '#'); send.setAttribute('aria-disabled', 'true'); }
    note.textContent = (ok.length ? 'Opens FanDuel with ' + ok.length + ' of ' + n + ' leg' + (n > 1 ? 's' : '') + ' on your betslip at FanDuel\'s current price. Read every leg there before you place it. ' : 'FanDuel links are not saved for these legs yet: add them on FanDuel by hand. ')
      + (ok.length && ok.length < n ? 'Add by hand: ' + slip.filter(function(l){ return ok.indexOf(l) < 0; }).map(function(l){ return l.n + ' ' + l.l; }).join('; ') + '. ' : '')
      + (same ? 'Two or more legs share a game, so they move together: the model\'s chance here multiplies them as if separate and is a rough guide.' : '');
    typ.hidden = false; typed(p); }
  function typed(p){ var v = $('#sstypv').value, o = $('#sstypo'), d = dec(v); if(!d){ o.textContent = ''; return; } var e = (p - 1 / d) * 100; o.innerHTML = '<b class="' + (e >= 0 ? 'up' : 'dn') + '">Edge ' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</b> · needs ' + (100 / d).toFixed(0) + '%'; }
  document.addEventListener('click', function(ev){
    var b = ev.target.closest && ev.target.closest('.addbs'); if(b && (b.hasAttribute('data-i') || b.hasAttribute('data-leg'))){ ev.preventDefault(); ev.stopPropagation(); toggle(fromBtn(b)); return; }
    var x = ev.target.closest && ev.target.closest('#bslip .x[data-x]'); if(x){ var id = x.getAttribute('data-x'); slip = slip.filter(function(l){ return l.id !== id; }); save(); render(); return; }
    if(ev.target.closest && ev.target.closest('#bslipSend[aria-disabled="true"]')){ ev.preventDefault(); return; }
  }, true);
  function openBar(){ W.classList.toggle('open'); $('#bslipbar').setAttribute('aria-expanded', String(W.classList.contains('open'))); }
  $('#bslipbar').addEventListener('click', openBar);
  $('#bslipbar').addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); openBar(); } });
  $('#bslipClear').addEventListener('click', function(){ slip = []; save(); render(); W.classList.remove('open'); });
  $('#bslipCopy').addEventListener('click', function(){ var t = slip.map(function(l){ return l.n + ' ' + l.l + (l.o ? ' ' + l.o : '') + ' (' + l.gk + ')'; }).join('\n'), b = this;
    var done = function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Copy'; }, 1500); };
    if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, function(){}); });
  $('#sstypv').addEventListener('input', function(){ typed(slip.reduce(function(a, l){ return a * l.p; }, 1)); });
  window.addEventListener('storage', function(e){ if(e.key === KEY){ load(); render(); } });
  window.addEventListener('pageshow', function(){ load(); render(); });
  window.BSSlip = {has: has, toggle: toggle, legs: function(){ return slip.slice(); }, on: function(f){ subs.push(f); }, refresh: function(L){ var ch = false; slip = slip.map(function(l){ var x = L[l.id]; if(x){ ch = true; return x; } return l; }); if(ch){ save(); render(); } }, mark: mark};
  load(); render();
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
