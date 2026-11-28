#!/usr/bin/env python3
"""psheet.py - the player sheet (owner 11/27 10:34 PM, with a recording of FanDuel's new "Player Props" sheet: "I want to make sure
we're beating FanDuel's user experience as much as possible. The goal is always to make the best most efficient legs and show them why
as quickly and as best as it can").

FanDuel: tap a name in its Trends list and a sheet slides up with his last five against the line and his prices under the chart. A
price is all each rung gets. Here a tap on a name on any leg card (Today, Model's Best, Trend check) opens a sheet in place - the page
behind keeps its place, its filters and its slip - with, for every stat he is priced in:

  the chart     his last five against the rung, opponent logos under the bars (home.leg_h5 - the card's own chart, so the two agree)
  the reason    one line against and one for (why.py), and the builder's risk tag when the rung has one
  the ladder    every rung FanDuel prices: the model's chance, the win rate the price needs, the edge, and the price as the add button
                (the same link the cards use, so a tap adds it to the slip without leaving the sheet)
A tap on a rung moves the chart's line to it and recounts the five games, so "how often has he cleared 60?" is one tap, not a guess.

Nothing here is new data and nothing changes a projection or a price: every number is a leg the Parlay Builder already carries
(out/builder_data.json). Unders are left to his full page, which the sheet links (why.py gives them no reasons, and the owner's slips
are overs). A player gets a sheet when the cards link his name: single player, game log in the builder's data.

Writes out/psheet/<slug>.json = {"v", "week", "name", "slug", "ko", "html"}; build_site.py copies each beside the player's page as
/player/<slug>/sheet.json. The sheet's script and styles are SHEET_JS and SHEET_CSS below; build_site.py puts them in the script and the
stylesheet every page loads, because the site search opens the sheet too (11/28) - on a home page its price buttons are repainted
by the page's own slip (home.HOME_SLIP_JS), on any other page by the sheet itself.
Prints "wrote out/psheet: N player sheets, week W".
"""
import html, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
E = html.escape

# a chip a stat: (id, label, markets in ladder order)
STATS = [("pass", "Pass yds", ("Passing Yards",)), ("ptd", "Pass TDs", ("Passing TDs",)), ("rush", "Rush yds", ("Rushing Yards",)), ("rr", "Rush + rec", ("Rush + Rec Yards",)),
         ("recy", "Rec yds", ("Receiving Yards",)), ("rec", "Receptions", ("Receptions",)), ("long", "Long rec", ("Longest Reception",)),
         ("td", "TDs", ("Anytime TD", "2+ TD", "3+ TD", "First TD"))]
STAT = {sid: (lab, ms) for sid, lab, ms in STATS}
STAT_OF = {m: sid for sid, _, ms in STATS for m in ms}
ORDER = {"QB": ["pass", "ptd", "rush", "td"], "RB": ["rush", "rr", "recy", "rec", "td", "long"], "WR": ["recy", "rec", "td", "long", "rush", "rr"], "TE": ["recy", "rec", "td", "long", "rush", "rr"]}
TDLAB = {"Anytime TD": "Anytime", "2+ TD": "2+ TDs", "3+ TD": "3+ TDs", "First TD": "First TD"}


# ---- the sheet's own styles and script, on every page (build_site.py puts them in the site stylesheet and the site script) ----
SHEET_CSS = r"""
/* the player sheet (psheet.py): his lines open in place over the page - from a name on a leg card, and from the search on every page
   (11/28), so these rules are in every page's stylesheet. Own class names throughout (psh...) and its own type, so it looks the same
   whatever page is behind it; the chart, the reasons, the shirt and the logos are the cards' own pieces, a size up. */
html.pshopen{overflow:hidden}
.pshov{position:fixed;inset:0;z-index:80;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center}
.psh{position:relative;width:100%;max-width:560px;max-height:90%;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-bottom:0;border-radius:16px 16px 0 0;outline:none;
  font-family:var(--body,"IBM Plex Sans",system-ui,sans-serif);font-size:16px;font-weight:400;line-height:normal;letter-spacing:normal;text-transform:none;text-align:left}
@media (min-width:700px){ .pshov{align-items:center} .psh{border-bottom:1px solid var(--line);border-radius:16px;max-height:84%} }
.pshx{position:absolute;top:10px;right:10px;z-index:2;width:40px;height:40px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;font-size:16px;line-height:1;cursor:pointer}
.pshin{overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:14px 14px calc(16px + env(safe-area-inset-bottom,0px))}
.pshwait{margin:0;padding:18px 48px 26px 2px;color:var(--mute);font-size:14px}
.pshhd{display:flex;align-items:center;gap:12px;padding-right:48px;margin-bottom:12px}
.pshwho{min-width:0} .pshwho h2{margin:0;font-family:var(--display);font-weight:700;font-size:24px;line-height:1.05;letter-spacing:.01em;color:var(--ink)}
.pshwho p{margin:3px 0 0;color:var(--mute);font-size:13px;line-height:1.3} .pshwho p i.hm{height:14px;margin:0 4px 0 0;vertical-align:-2px}
.pshst{display:inline-block;margin-top:5px;font-size:11.5px;font-weight:600;line-height:1.5;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:0 7px}
.pshchips{display:flex;gap:6px;overflow-x:auto;margin:0 -14px 10px;padding:0 14px 2px;scrollbar-width:none;-webkit-overflow-scrolling:touch} .pshchips::-webkit-scrollbar{display:none}
.pshchips button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;min-height:36px;padding:0 12px;border-radius:8px;border:1.5px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}
.pshchips button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.pshp[hidden],.pshwhy[hidden],.pshrk[hidden],.pshkonote[hidden],.pshbks[hidden]{display:none}
/* the rung on the chart, at each book: the leg cards' own buttons (FanDuel, DK, HR) with each book's price, the best one marked */
.pshbks .bks{display:flex;gap:8px;margin:2px 0 0} .pshbks .bks a{flex:1 1 0;min-width:0;display:inline-flex;align-items:center;justify-content:center;min-height:40px;margin:0;padding:0 6px;text-align:center;white-space:nowrap;
  text-decoration:none;font-family:var(--display);font-weight:700;font-size:12.5px;line-height:normal;letter-spacing:.06em;text-transform:uppercase;border:0;border-radius:6px}
.pshbks .bks a.fdb{flex-grow:1.4;color:#0b0f15;background:#1493ff} .pshbks .bks a.dkb{background:#53d337;color:#0b1a07} .pshbks .bks a.hrb{background:#5b2d8e;color:#fff} .pshbks .bks a:hover{filter:brightness(1.08)}
.pshbks .bks a.best{position:relative;box-shadow:0 0 0 2px var(--card),0 0 0 4px var(--good)} .pshbks .bks a::before{content:none}
.pshbks .bks a.best::after{content:"best";position:absolute;top:-9px;right:-6px;font-size:9px;letter-spacing:.08em;padding:1px 5px;border-radius:99px;background:var(--good);color:#0b1a07}
.pshko .pshbks{display:none}
.pshsel{display:grid;gap:10px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:8px}
.pshmk{margin:0;display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;line-height:1.25} .pshmk b{font-weight:600;font-size:16px;color:var(--ink)}
.pshproj{color:var(--mute);font-size:12.5px}
.pshrk{margin-left:auto;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:2px 8px;color:var(--mute);white-space:nowrap}
.pshrk.hi{border-color:var(--bad,#e07070);color:var(--bad,#e07070)}
.psh .h5{gap:14px;--bw:26px} .psh .h5 .plot{--bh:52px} .psh .h5 ol{gap:7px} .psh .h5 li .v{font-size:11px}
.psh .h5 li .b{transition:height .18s ease} .psh .h5 .ln{transition:bottom .18s ease}
.psh .h5 p{font-size:12.5px} .psh .h5 p b{display:block;font-size:20px;margin:0 0 1px} .psh .h5 p small[hidden]{display:none}
@media (prefers-reduced-motion:reduce){ .psh .h5 li .b,.psh .h5 .ln{transition:none} }
.pshlad{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.pshlad th,.pshlad td{padding:4px 0 4px 8px;text-align:right;font-size:14px;font-weight:400;border-top:1px solid var(--line);color:var(--ink);white-space:nowrap}
.pshlad thead th{border-top:0;padding-bottom:4px;font-size:10.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--mute)}
.pshlad th:first-child{text-align:left;padding-left:0;width:99%} .pshlad td.pshb{padding-left:12px}
.pshln{font:inherit;font-family:var(--display);font-weight:700;font-size:18px;line-height:1;color:var(--ink);background:none;border:0;border-left:3px solid transparent;margin:0;padding:0 8px;min-height:40px;min-width:64px;text-align:left;cursor:pointer}
.pshln0{display:inline-block;font-family:var(--display);font-weight:700;font-size:18px;line-height:1;padding:0 8px 0 11px}
.pshr.on .pshln{border-left-color:var(--red)} .pshr.on th,.pshr.on td{background:color-mix(in srgb,var(--chalk) 60%,transparent)}
.pshlad td.pshm{font-weight:600} .pshlad td.pshn{color:var(--mute)} .pshlad td.pshe.pos{color:var(--good);font-weight:600} .pshlad td.pshe.neg{color:var(--bad,#e07070)}
.pshlad .more.px{display:inline-flex;align-items:center;justify-content:space-between;gap:6px;min-width:92px;min-height:36px;padding:0 4px 0 10px;border:1.5px solid var(--line);border-radius:10px;font-family:var(--display);font-weight:700;font-size:17px;line-height:1;color:var(--ink);text-decoration:none}
.pshlad .more.px b{font-weight:700} .pshlad .more.px i{display:grid;place-items:center;width:24px;height:24px;border-radius:7px;background:var(--chalk);font-style:normal;font-family:var(--body);font-weight:600;font-size:16px;line-height:1;color:var(--ink)}
.pshlad .more.px:hover{border-color:var(--red)} .pshlad .more.px.inslip{background:var(--red);border-color:var(--red);color:#fff} .pshlad .more.px.inslip i{background:rgba(255,255,255,.22);color:#fff}
.pshko .pshlad .more.px{display:none} .pshko .pshlad thead th:last-child{visibility:hidden}
.pshkonote{margin:10px 0 0;color:var(--mute);font-size:13px}
.pshno{margin:10px 0 0;color:var(--bad,#b3372b);font-size:13px} .pshno[hidden]{display:none}
.pshslip{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:44px;margin:12px 0 0;padding:6px 6px 6px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--mute);font-size:14px;line-height:1.3}
.pshslip[hidden]{display:none} .pshslip b{color:var(--ink);font-weight:600}
.pshslip a{flex:none;display:inline-flex;align-items:center;min-height:32px;padding:0 12px;border-radius:8px;background:var(--red);color:#fff;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;text-decoration:none;white-space:nowrap}
.pshfull{display:block;margin-top:12px;padding:11px 12px;border:1.5px solid var(--line);border-radius:10px;color:var(--ink);font-weight:600;font-size:13.5px;line-height:1.3;text-decoration:none;text-align:center}
.pshfull:hover{border-color:var(--red)}
"""
SHEET_JS = r"""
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
      /* 11/28 afternoon: the betslip opens over this sheet (slipdrawer.py) - shut it and you are back on his lines. On every page, the builder too: it is the one shared slip */
      var os = t.closest('.pshslip a'); if(os && window.bsDrawer && !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey)){ ev.preventDefault(); window.bsDrawer.open(os); return; }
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
"""

def need_of(m, ln):
    """what a game has to reach for the leg to win; None for First TD, which no game log can grade"""
    if m == "First TD": return None
    return 2 if m == "2+ TD" else 3 if m == "3+ TD" else 1 if str(m).endswith("TD") else float(ln)


def short(m, ln):
    """the rung's name in the ladder: "60+", "Anytime", "2+ TDs" """
    return TDLAB.get(m) or f"{int(math.floor(float(ln) + 0.5))}+"


def cap_lab(m, ln):
    """the words home.leg_h5 puts after "cleared" / "scored" for this rung - the sheet's script rewrites the caption with them"""
    if str(m).endswith("TD"): n = need_of(m, ln); return "a TD" if n == 1 else f"{n}+ TDs"
    return f"{int(math.floor(float(ln) + 0.5))}+"


def season_of(x):
    """("info", "6/10 this season") from the leg's own flags - the pill the cards print under the bars"""
    return next(((h[0], h[1]) for h in (x.get("fh") or []) if h[0] in ("good", "info", "bad") and "/" in str(h[1]) and str(h[1]).endswith("this season")), None)


def default_rung(ls):
    """the rung a panel opens on: the one priced nearest even money (the lower line on a tie); First TD never"""
    c = [l for l in ls if l["m"] != "First TD"]
    return min(c, key=lambda l: (abs((l.get("bk") if l.get("bk") is not None else 0.5) - 0.5), float(l.get("ln") or 0))) if c else None


def status_text(st):
    """the injury report's line for him in plain words (his game status, else a missed or limited practice); "" when there is nothing to say"""
    if not st: return ""
    rep, prac, inj = (list(st) + ["", "", ""])[:3]
    if rep in ("Out", "Doubtful", "Questionable"): return rep
    pr = str(prac or "").strip().lower()
    if pr.startswith("did not"): return "Did not practice"
    if pr.startswith("limited"): return "Limited in practice"
    return ""


def legs_of(bd):
    """{player: [legs]} - overs and touchdowns of single players the cards link (a game log in the builder's data)"""
    by = {}; gl = bd.get("gl") or {}
    for l in bd.get("legs") or []:
        if l.get("gl") or l.get("u") or str(l.get("m") or "").startswith("Under ") or l.get("m") not in STAT_OF or l.get("pl") not in gl: continue
        by.setdefault(l["pl"], []).append(l)
    return by


def sheet(name, legs, D, G, HOME, HM, WHY, SW, IN_, slug, status=""):
    bd = D["bd"]; pf = HOME._CARD.get("pf"); l0 = legs[0]; tm, opp, gid = l0["tm"], l0["opp"], l0["g"]; g = G.get(gid) or {}
    pos = l0.get("pos") or ""; home = g.get("b") == tm
    order = list(ORDER.get(pos, ORDER["WR"])); order += [sid for sid, _, _ in STATS if sid not in order]
    chips, panels = [], []
    for sid in order:
        lab, ms = STAT[sid]; ls = sorted([l for l in legs if l["m"] in ms], key=lambda l: (ms.index(l["m"]), float(l.get("ln") or 0)))
        if not ls: continue
        d = default_rung(ls); whys = []; rows = []; books = []
        for l in ls:
            x = HOME._mb(D, l, G); need = need_of(l["m"], l["ln"]); sn = season_of(x); risk = SW.risk_tag(SW.risk_score(l, bd)) if need is not None else ""
            w = WHY.html(x, pf) if need is not None else ""
            if w and w not in whys: whys.append(w)
            e = x.get("e") or 0; bk = x.get("bk"); er = int(math.floor(abs(e) * 100 + 0.5)) * (1 if e >= 0 else -1)   # the edge in whole points; a rounded zero is no edge either way
            price = (f'<a class="more px" href="{E(HOME.build_href(gid, [(l["pl"], l["m"], l["ln"])]))}" data-px="{E(HOME.odds_str(l["o"]))}" '
                     f'title="Open the parlay builder with this leg in your slip">{E(HOME.odds_str(l["o"]))}</a>')
            if need is not None:
                # 11/28 (owner 1:38 AM: "other ways we can beat fanduel"): the rung on the chart can be sent straight to a book, with each
                # book's own price on its button and the best one marked - the same buttons and the same rule as a leg card's foot
                # (booklinks.best: exact rungs only, ties to FanDuel). FanDuel's own sheet shows one price.
                bb = HOME.BL.best(x)
                fdb = (f'<a class="fdb{" best" if bb == "fd" and (x.get("bks") or {}) else ""}" href="{E(x["fd"])}" target="_blank" rel="noopener" '
                       f'title="{"Best price for this leg. " if bb == "fd" and (x.get("bks") or {}) else ""}Opens FanDuel with this leg on the betslip">FanDuel {E(HOME.BL._am(l["o"]))}</a>') if x.get("fd") else ""
                bh = fdb + HOME.BL.buttons([x], price=True)
                if bh: books.append((HOME.leg_key(l["pl"], l["m"], l["ln"]), bh))
            name_cell = (f'<button type="button" class="pshln" aria-label="Show {E(HOME.leg_line(l["m"], l["ln"]))} on the chart">{E(short(l["m"], l["ln"]))}</button>' if need is not None
                         else f'<span class="pshln0">{E(short(l["m"], l["ln"]))}</span>')
            rows.append(
                f'<tr class="pshr{" on" if l is d else ""}" data-k="{E(HOME.leg_key(l["pl"], l["m"], l["ln"]))}"'
                + (f' data-need="{need:g}" data-lab="{E(cap_lab(l["m"], l["ln"]))}" data-verb="{"scored" if l["m"].endswith("TD") else "cleared"}"' if need is not None else "")
                + f' data-full="{E(HOME.leg_line(l["m"], l["ln"]))}" data-sn="{E(sn[1]) if sn else ""}" data-snc="{E(sn[0]) if sn else ""}" data-w="{whys.index(w) if w else ""}" data-rk="{E(risk)}">'
                f'<th scope="row">{name_cell}</th><td class="pshm">{x["p"] * 100:.0f}%</td><td class="pshn">{(f"{bk * 100:.0f}%") if bk else "—"}</td>'
                f'<td class="pshe {"pos" if er > 0 else "neg" if er < 0 else ""}">{(f"{er:+d}" if er else "0") if bk else "—"}</td><td class="pshb">{price}</td></tr>')
        head = ""
        if d:
            xd = HOME._mb(D, d, G); rk = SW.risk_tag(SW.risk_score(d, bd)); wd = WHY.html(xd, pf)
            proj = f'<span class="pshproj">proj {float(d["proj"]):.1f}</span>' if (isinstance(d.get("proj"), (int, float)) and not d["m"].endswith("TD")) else ""
            head = (f'<div class="pshsel"><p class="pshmk"><b>{E(HOME.leg_line(d["m"], d["ln"]))}</b>{proj}<span class="pshrk{" hi" if rk == "High risk" else ""}"{"" if rk else " hidden"}>{E(rk)}</span></p>'
                    + HOME.leg_h5(xd, season_of(xd))
                    + "".join(f'<div class="pshwhy" data-w="{i}"{"" if w == wd else " hidden"}>{w}</div>' for i, w in enumerate(whys))
                    + "".join(f'<div class="pshbks" data-k="{E(k)}"{"" if k == HOME.leg_key(d["pl"], d["m"], d["ln"]) else " hidden"}><span class="bks">{h}</span></div>' for k, h in books) + '</div>')
        chips.append((sid, lab))
        panels.append(f'<section class="pshp" data-st="{sid}" data-mks="{E("|".join(sorted({l["m"] for l in ls})))}"{"" if not panels else " hidden"}>{head}'
                      f'<table class="pshlad"><thead><tr><th scope="col">Line</th><th scope="col">Model</th><th scope="col">Needs</th><th scope="col">Edge</th><th scope="col">FanDuel</th></tr></thead>'
                      f'<tbody>{"".join(rows)}</tbody></table></section>')
    if not panels: return None
    jersey = HM.jersey(tm, HM.num(IN_, name, tm))
    sub = " · ".join(s for s in [E(pos), HM.hm(tm) + E(tm) + (" vs " if home else " @ ") + E(opp), E(g.get("kick", ""))] if s)
    st = f'<span class="pshst">{E(status)}</span>' if status else ""
    chip_html = "".join(f'<button type="button" data-st="{sid}" class="{"on" if i == 0 else ""}" aria-pressed="{"true" if i == 0 else "false"}">{E(lab)}</button>' for i, (sid, lab) in enumerate(chips))
    return (f'<div class="pshroot" data-week="{bd.get("week") or 0}" data-ko="{g.get("ko") or ""}" data-slug="{E(slug)}">'
            f'<header class="pshhd">{jersey}<div class="pshwho"><h2 id="pshname">{E(name)}</h2><p>{sub}</p>{st}</div></header>'
            + (f'<div class="pshchips" role="group" aria-label="Stat">{chip_html}</div>' if len(chips) > 1 else "")
            + "".join(panels)
            + '<p class="pshkonote" hidden>His game has kicked off, so these prices are closed.</p>'
            f'<a class="pshfull" href="/player/{E(slug)}/">His full page: every book\'s price, unders, last 10 and stats</a></div>')


def build(IN_=IN, OUT_=OUT):
    import home as HOME, helmets as HM, why as WHY, sweep as SW
    D = HOME.load(IN_, OUT_); bd = D["bd"]; W = bd.get("week") or 0; G = {g["gid"]: g for g in bd["games"]}
    try:
        import plydata as PD
        slugify = PD.slugify
        try: PL = {p["name"]: p for p in PD.load(HERE).players.values()}
        except Exception as e: PL = {}; print("note: player sheets built without the injury report line:", e)
    except Exception as e:
        print("note: no player sheets (plydata):", e); return 0
    outd = os.path.join(OUT_, "psheet"); os.makedirs(outd, exist_ok=True)
    for f in os.listdir(outd):
        if f.endswith(".json"): os.remove(os.path.join(outd, f))
    n = 0
    for name, legs in sorted(legs_of(bd).items()):
        p = PL.get(name) or {}; slug = p.get("slug") or slugify(name)
        try: h = sheet(name, legs, D, G, HOME, HM, WHY, SW, IN_, slug, status_text(p.get("status")))
        except Exception as e:
            print(f"note: no sheet for {name}: {e}"); continue
        if not h: continue
        json.dump({"v": 1, "week": W, "name": name, "slug": slug, "ko": (G.get(legs[0]["g"]) or {}).get("ko"), "html": h}, open(os.path.join(outd, slug + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        n += 1
    print(f"wrote out/psheet: {n} player sheets, week {W}")
    return n


if __name__ == "__main__":
    build()
