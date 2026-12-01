"""The sport switch in the footer (owner 12/1 1:04 AM: "start working on making the button that changes the whole site to each sport";
11/30 11:50 PM: "you click the button on the footer that changes what sport you're on and basically now the whole app acts according to
that sport just like we have with nfl").

First step, built 12/1:
  * The footer's fifth tab is the sport you are on (NFL until you pick another). Tapping it opens a sheet of the sports and leagues;
    picking one is remembered on this device (localStorage bs_sport) and takes you to that sport's boards.
  * Opening a sport's page (/nba/, /epl/, /laliga/ ...) also switches you to it; opening an NFL page does not switch you back, so a
    soccer person can still read the NFL side without losing their place.
  * While a sport other than the NFL is on, Today and Boards in the footer lead to that sport's boards (the only page it has so far),
    and Builder and Live carry a small "NFL" tag: those pages are the NFL's until each sport has its own.
  * A sport whose page is not in this build (out of season, no fresh board) is shown as "Not on today" and does not link.
  * /sports/ is the same list as a page, for a browser that runs no script.
The rest of the plan (each sport's own Today, Builder, Live and promos) follows as each is built and backtested.
"""
import html
import os
import sport_nav

E = html.escape
ICON = {"nfl": '<svg viewBox="0 0 24 24"><ellipse cx="12" cy="12" rx="9" ry="5.5" transform="rotate(-35 12 12)"/><path d="M9.5 14.5l5-5M10 11.5l2.5 2.5M11.8 9.7l2.5 2.5"/></svg>',
        "nba": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M5.6 5.6c3.6 3.6 3.6 9.2 0 12.8M18.4 5.6c-3.6 3.6-3.6 9.2 0 12.8"/></svg>',
        "cfb": '<svg viewBox="0 0 24 24"><ellipse cx="12" cy="12" rx="9" ry="5.5" transform="rotate(-35 12 12)"/><path d="M9.5 14.5l5-5"/></svg>',
        "soccer": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7.5l3.8 2.8-1.5 4.5H9.7l-1.5-4.5z"/><path d="M12 3v4.5M20.6 9.3l-4.8 1M17.4 19.3l-3.1-4.5M6.6 19.3l3.1-4.5M3.4 9.3l4.8 1"/></svg>'}


def entries(have):
    """[(key, label, short, path, group, on)] - every sport and league, with whether its page is in this build"""
    out = [("nfl", "NFL", "NFL", "/boards/", "nfl", True)]
    if True:
        out.append(("nba", "NBA", "NBA", "/nba/", "nba", bool(have.get("nba"))))
        out.append(("cfb", "College Football", "CFB", "/cfb/", "cfb", bool(have.get("cfb"))))
    for k, name, path, _ in sport_nav.SOCCER:
        out.append((k, name, {"epl": "EPL", "bundesliga": "BUN", "laliga": "LIGA", "seriea": "SERIE A", "mls": "MLS"}.get(k, k.upper()), path, "soccer", bool(have.get(k))))
    return out


def js_list(have):
    import json
    return json.dumps([{"k": k, "n": n, "s": s, "p": p, "g": g, "on": on} for k, n, s, p, g, on in entries(have)], separators=(",", ":"))


SWITCH_CSS = r"""
/* owner 12/1 2:16 PM: "a little more emphasis on the sports selector button on our footer ... to make separation between the other
   buttons" - a hairline before it, its icon in a ringed chip, and a small caret: it opens a picker, the other four go to a page */
.apptabs a.spt{flex:1;position:relative} .apptabs a.spt::before{content:"";position:absolute;left:0;top:6px;bottom:6px;width:1px;background:#2f3848} .apptabs a.spt svg{box-sizing:content-box;width:20px;height:20px;padding:4px;margin:-3px 0 -2px;border-radius:50%;background:#222b39;box-shadow:0 0 0 1.5px #46526a}
.apptabs a.spt.on svg,.apptabs a.spt.go svg{box-shadow:0 0 0 1.5px #d7332a} .apptabs a.spt{color:#e9e3d4} .apptabs a.spt span{position:relative;overflow:visible !important;max-width:none !important} .apptabs a.spt span::after{content:"";position:absolute;left:100%;top:50%;margin:-1.5px 0 0 4px;border:3.5px solid transparent;border-top-color:currentColor;border-bottom:0}   /* 2:29 PM ("Text centering looks odd"): the caret hangs off the word, so the word itself sits centred under the icon */
.apptabs a.spt,.apptabs a:has(.ntag){position:relative} .spsheet a,.spsheet .off{width:100%;box-sizing:border-box} .apptabs a.spt span{max-width:64px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.apptabs a .ntag{position:absolute;top:4px;right:calc(50% - 22px);font:800 8.5px/1 var(--display);letter-spacing:.06em;padding:2px 4px;border-radius:4px;background:var(--line);color:var(--ink)}
.spsheet{position:fixed;inset:0;z-index:90;display:flex;align-items:flex-end;justify-content:center;background:rgba(6,10,16,.55)} .spsheet[hidden]{display:none}
.spsheet .in{width:min(520px,100%);max-height:80vh;overflow:auto;background:var(--card,var(--bg));color:var(--ink);border-radius:18px 18px 0 0;padding:14px 14px calc(18px + env(safe-area-inset-bottom));box-shadow:0 -8px 30px rgba(0,0,0,.35)}
.spsheet h2{margin:2px 4px 10px;font-family:var(--display);font-weight:800;font-size:22px;letter-spacing:.02em}
.spsheet .grp{margin:10px 4px 6px;font-family:var(--display);font-weight:800;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.spsheet a,.spsheet .off{display:flex;align-items:center;gap:12px;min-height:52px;padding:6px 12px;border-radius:12px;text-decoration:none;color:var(--ink);font-weight:600;font-size:16px}
.spsheet a:hover,.spsheet a:focus-visible{background:color-mix(in srgb,var(--ink) 7%,transparent)} .spsheet a.cur{background:color-mix(in srgb,var(--red) 14%,transparent)}
.spsheet a svg,.spsheet .off svg{width:26px;height:26px;fill:none;stroke:currentColor;stroke-width:1.6;flex:none}
.spsheet a small,.spsheet .off small{margin-left:auto;font-size:12px;color:var(--mute);font-weight:500} .spsheet .off{opacity:.5}
.spsheet .x{float:right;border:0;background:none;color:var(--mute);font-size:26px;line-height:1;min-width:44px;min-height:44px;cursor:pointer}
.sportspage ul{list-style:none;padding:0;margin:0 0 14px} .sportspage li a,.sportspage li span{display:flex;gap:10px;align-items:center;min-height:48px;padding:6px 4px;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none;font-weight:600}
.sportspage li span{opacity:.5} .sportspage li small{margin-left:auto;color:var(--mute);font-weight:500}
"""

SWITCH_JS = r"""
/* sport switch (sports_switch.py, owner 12/1) */
(function(){ try{
  var L = __SPORTS__, by = {}; L.forEach(function(x){ by[x.k] = x; });
  var ICON = __ICONS__;
  // which sports have a page today: each preview page has a sig.json beside it while it is published (reprice.PREVIEWS)
  function live(x){ return x.k === 'nfl' ? Promise.resolve(true) : fetch(x.p + 'sig.json', {method: 'HEAD', cache: 'no-store'}).then(function(r){ return r.ok; }, function(){ return false; }); }
  function cur(){ try { var k = localStorage.getItem('bs_sport'); return by[k] ? k : 'nfl'; } catch(e){ return 'nfl'; } }
  function setk(k){ try { localStorage.setItem('bs_sport', k); } catch(e){} }
  // a sport's own page switches you to it
  L.forEach(function(x){ if(x.k !== 'nfl' && x.on && location.pathname.indexOf(x.p) === 0) setk(x.k); });
  var tabs = document.querySelector('.apptabs'); if(!tabs) return;
  var k = cur(), me = by[k], sp = tabs.querySelector('a.spt');
  if(k !== 'nfl') live(me).then(function(ok){ if(!ok){ setk('nfl'); location.reload(); } });   // its page went (out of season / stale board): back to the NFL
  if(sp){ sp.querySelector('span').textContent = me.s; var ic = ICON[me.g]; if(ic){ var old = sp.querySelector('svg'); if(old) old.outerHTML = ic; } sp.setAttribute('aria-label', 'Sport: ' + me.n + '. Change sport');
    if(k !== 'nfl' && location.pathname === me.p) sp.classList.add('on'); }
  if(k !== 'nfl'){
    [].forEach.call(tabs.querySelectorAll('a'), function(a){ var h = a.getAttribute('href');
      if(h === '/boards/'){ a.setAttribute('href', me.p); a.classList.toggle('on', location.pathname === me.p); }   /* 12/1: Today ('/') stays: it carries every sport now */
      else if(h === '/live/'){ a.setAttribute('href', me.p + 'live/'); a.classList.toggle('on', location.pathname.indexOf(me.p + 'live/') === 0); }   /* 12/1: every sport has its own Live */
      else if(h === '/build/'){ a.setAttribute('href', me.p + 'build/'); a.classList.toggle('on', location.pathname.indexOf(me.p + 'build/') === 0); }   /* 12/1: each sport's own Parlay Builder (CFB: game lines only, none yet) */
      else if(h === '/build/'){ if(!a.querySelector('.ntag')){ var t = document.createElement('i'); t.className = 'ntag'; t.textContent = 'NFL'; a.appendChild(t); } } });
  }
  var sh = null;
  function open(){
    if(!sh){ sh = document.createElement('div'); sh.className = 'spsheet'; sh.hidden = true; sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); sh.setAttribute('aria-label', 'Choose a sport');
      var g0 = '', h = '<div class="in"><button type="button" class="x" aria-label="Close">×</button><h2>Pick your sport</h2>';
      L.forEach(function(x){ var gn = x.g === 'soccer' ? 'Soccer' : ''; if(gn && gn !== g0){ h += '<div class="grp">' + gn + '</div>'; g0 = gn; }
        h += x.on ? '<a href="' + x.p + '" data-k="' + x.k + '"' + (x.k === cur() ? ' class="cur" aria-current="true"' : '') + '>' + (ICON[x.g] || '') + x.n + (x.k === cur() ? '<small>You are here</small>' : '') + '</a>'
                  : '<span class="off">' + (ICON[x.g] || '') + x.n + '<small>Not on today</small></span>'; });
      sh.innerHTML = h + '</div>'; document.body.appendChild(sh);
      L.forEach(function(x){ if(x.k === 'nfl') return; live(x).then(function(ok){ if(ok) return; var a = sh.querySelector('a[data-k="' + x.k + '"]'); if(!a) return;
        var o = document.createElement('span'); o.className = 'off'; o.innerHTML = (ICON[x.g] || '') + x.n + '<small>Not on today</small>'; a.replaceWith(o); }); });
      sh.addEventListener('click', function(e){ var a = e.target.closest('a[data-k]'); if(a){ setk(a.getAttribute('data-k')); return; } if(e.target === sh || e.target.closest('.x')) close(); });
      document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && sh && !sh.hidden) close(); }); }
    sh.hidden = false; var f = sh.querySelector('a.cur, a'); if(f) f.focus(); }
  function close(){ if(sh) sh.hidden = true; if(sp) sp.focus(); }
  if(sp) sp.addEventListener('click', function(e){ e.preventDefault(); open(); });
} catch(e){} })();
"""


def js(have=None):
    import json
    have = have or {k: True for k in sport_nav.PAGES}     # checked in the browser (sig.json) when the sheet opens
    return SWITCH_JS.replace("__SPORTS__", js_list(have)).replace("__ICONS__", json.dumps(ICON))


def page(have):
    """/sports/ - the same list as a page"""
    rows, g0 = [], None
    for k, n, s, p, g, on in entries(have):
        if g == "soccer" and g0 != "soccer":
            rows.append('</ul><h2>Soccer</h2><ul>'); g0 = "soccer"
        rows.append(f'<li><a href="{E(p)}">{n}<small>{E(s)}</small></a></li>' if on else f'<li><span>{n}<small>Not on today</small></span></li>')
    return ('<title>Pick your sport · BetSweep</title>\n<meta name="description" content="Switch BetSweep between the NFL, NBA, college football and soccer.">\n<style></style>\n'
            '<div class="sportspage" style="max-width:620px;margin:0 auto;padding:14px">\n<h1>Pick your sport</h1>\n'
            '<p class="lede">BetSweep started with the NFL. The other sports have their boards so far; their own Today, Builder and Live pages are on the way.</p>\n'
            '<ul>' + "".join(rows) + '</ul>\n</div>\n')
