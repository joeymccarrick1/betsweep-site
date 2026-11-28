"""peek.py - a game's Trends and its Preview open over the board you are on, not on another page.

Owner 11/28 9:59 AM: "Please do 1-6. I like all of that". The fourth: "A game in one place. Board, legs, trends and preview are four
pages with buttons between them (the buttons go live shortly). FanDuel keeps a game on one screen. Next step: Trends and Preview open
inside the board itself, no page change."

The buttons that went live that morning (build_site.game_links) are links to /trends/?g=<game> and /dossier/<game>/. With this they
open in a sheet over the page - the same page, shown in a frame - and closing the sheet puts the reader back on the board exactly where
he was: nothing has reloaded, his open board is still open. The link is still a link: a long press, a new tab, a browser without scripts
all get the page itself, and the sheet has an "Open page" button that goes there.

  window.bsPeek.open(url, title, opener) / close()      (build_site.py puts PEEK_CSS in the site's stylesheet and PEEK_JS in its script)

Which links: a board's Trends and Preview (.vbtns a.vbtn), the builder's (.gsw a.glnk) and the Today game card's Trend check and
Preview (.tdlinks) - a plain tap only.

The page inside the sheet. A page that finds itself in a frame of this same site (html.bsembed, set in <head> by build_site.wrap before
the first paint) puts the site's own furniture away - the menu, the bottom tabs, the page title the sheet already shows - and pins its
tab row to the top of the frame. Its betslip bar stays (a leg added there is added to the one shared slip; the board's own slip hears
of it through the storage event, as it does from another tab). A link in it to another page of the site takes the whole window there.
A link in it to the page the sheet lies over (a preview's "Matchup board", opened from
the boards) closes the sheet instead - nothing reloads. A page framed by anybody else is left exactly as it is.

Not possible to check here: an iPhone. The sheet is the player sheet's shape (psheet.py), which is on the owner's phone since 11/28.
"""

PEEK_CSS = r"""
/* a page opened over the page you are on (peek.py) */
html.bspkopen{overflow:hidden}
.bspkov{position:fixed;inset:0;z-index:78;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center}
/* the site zooms what sits in <body> (build_site.BIGGER_CSS: 1.1 on a phone, 1.06 on a desktop), and a zoomed box zooms the page in a frame
   inside it. The page in the frame already zooms itself - twice would make it a tenth bigger and a tenth narrower than on its own address. */
body > .bspkov{zoom:1 !important}
.bspk{position:relative;width:100%;max-width:820px;height:94%;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);border:0;border-top:1px solid var(--line);border-radius:16px 16px 0 0;overflow:hidden;outline:none;
  font-family:var(--body,"IBM Plex Sans",system-ui,sans-serif);font-size:15px;font-weight:400;line-height:1.3;letter-spacing:normal;text-transform:none;text-align:left}
@media (min-width:900px){ .bspkov{align-items:center} .bspk{height:90%;border:1px solid var(--line);border-radius:16px} }
.bspk .bspkh{flex:none;display:flex;align-items:center;gap:8px;padding:8px 8px 8px 16px;border-bottom:1px solid var(--line);background:var(--card)}
.bspk .bspkh b{flex:1;min-width:0;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:18px;letter-spacing:.04em;text-transform:uppercase;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bspk .bspkh a,.bspk .bspkh button{flex:none;display:inline-flex;align-items:center;justify-content:center;min-height:40px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);font:inherit;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;text-decoration:none;cursor:pointer}
.bspk .bspkh a{padding:0 12px} .bspk .bspkh button{width:40px;font-size:16px}
.bspk .bspkb{position:relative;flex:1;min-height:0} .bspk iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:var(--bg)}
.bspk .bspkw{position:absolute;left:0;right:0;top:0;margin:0;padding:18px 16px;color:var(--mute);font-size:14px} .bspk.in .bspkw{display:none}
/* this page, shown inside that sheet: the site's furniture steps aside (the sheet has the title and the way out) */
html.bsembed .sitenav,html.bsembed .apptabs,html.bsembed .installbar,html.bsembed .wk > .wkh,html.bsembed nav.nx{display:none !important}
html.bsembed{--bs-tabs:0px !important} html.bsembed body{padding-bottom:0 !important} html.bsembed .fxtabs{top:0 !important}
"""

PEEK_JS = r"""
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
    ev.preventDefault(); open(u2.pathname + u2.search, (u2.pathname.indexOf('/trends/') === 0 ? 'Trends' : 'Preview') + (g ? ' · ' + g : ''), a); });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  document.addEventListener('keydown', function(e){ if(ov && e.key === 'Escape' && !document.querySelector('.pshov, .bsdrov')){ e.preventDefault(); close(); } });
  window.addEventListener('message', function(e){ if(!ov || e.origin !== location.origin || !e.data || e.data.bsPeek !== 'close') return;
    /* closed from inside. With a place on this page to go to (#SEA-SF): go there, unless it is the game the reader opened the sheet from - he is there already */
    var h = String(e.data.hash || ''), t = null, f0 = from; try { t = h.length > 1 ? document.getElementById(decodeURIComponent(h.slice(1))) : null; } catch(x){}
    close(); if(t && !(f0 && t.contains(f0))) setTimeout(function(){ try { location.hash = h; } catch(x){} }, 150); });
})();
"""

# the line for a page's <head>, run before the first paint (build_site.wrap): framed by this same site -> html.bsembed
HEAD_JS = 'try{if(window.top!==window.self&&window.parent.location.origin===location.origin)document.documentElement.classList.add("bsembed")}catch(e){}'

if __name__ == "__main__":
    print(len(PEEK_JS), "bytes of script;", len(PEEK_CSS), "of styles")
