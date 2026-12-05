"""slipdrawer.py - the betslip, opened where you are; and "Did you place it?" when you come back from the book.

Owner 11/28 9:59 AM: "Please do 1-6. I like all of that". The first two of the six:
  1. "One betslip that opens anywhere. The bar now shows the slip's price and chance, but to see or change the legs you still go to
     the Builder. FanDuel's slip slides up on any screen. A tap on the bar should open it right there: legs, remove, price, chance,
     flags, the FanDuel button."
  2. "Did you place it? When you come back from FanDuel, one tap saves the slip at the price you got and starts tracking it on Live.
     Today that takes a save in the Builder or a screenshot."

What is here, for every page (build_site.py puts DRAWER_CSS in the site's stylesheet and js() in the site's script):

  window.bsSlip      the one shared slip (`bs_slipk_w<W>`): get / put, and quote(keys) - what the slip pays at FanDuel and the model's
                     chance, with the Parlay Builder's own maths on the Parlay Builder's own legs. The maths is lifted from the
                     builder's script at build (the SLIPMATH marks, as home.py did until today) and run on /b/slip.json; the legs are
                     put in the builder's own order first, because the chance is a seeded simulation.
  window.bsDrawer    open(opener) / close(): the slip as a sheet over the page. Each leg with its team, its FanDuel price, the
                     model's chance and the builder's risk tag when it has one - the tag the Parlay Builder shows at that moment,
                     the live injury / weather list included (riskNow) - with the name of the strongest thing against the leg
                     beside it ("Ruled out" from the live list, else "Backup QB", "Fringe role": the first "against" line of its
                     card, why.py); a tap takes a leg out; the price and the chance
                     follow; the book buttons send the whole slip (links made by the builder's own functions, the SLIPLINK marks,
                     from /b/slipbk.json, fetched when the sheet first opens). A leg that has kicked off or left the board is named
                     and can be cleared in one tap; until then there is no price, as on the bar.
  the bar            the home pages keep their own bar (home.py); its "Open betslip" opens the sheet. A page with no slip of its own
                     in BARS gets a bar of the same look once the slip holds a leg - the search opens a player's sheet on every
                     page since this morning, and a leg added there had nowhere to show.
  placed?            a tap on a book button - in the sheet, in the Parlay Builder, on a board's slip - is remembered for this visit.
                     Back on the page, the sheet asks once: "Did you place it?" Yes saves the slip to the week's saved slips
                     (`bs_slips_w<W>`, the list the Live page tracks and My BetSweep grades; the same fields the builder's Save
                     writes, plus `placed`) at the price typed - the estimate is offered - with the dollar bet if one is typed
                     (`stake`, which Live reads, and `wager`, which My BetSweep reads - both fields that list already has), and
                     empties the open slip. Nothing new is sent anywhere: it is the device's own list (and the account's, when
                     signed in, as before). The book the reader went to is used for the question's wording and is not kept.

Not here: the boards' and the builder's own slips stay as they are (they are already "right there" on those pages).
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))

# pages that get the bar when they have none of their own (longest match is not needed: prefixes)
BARS = ["/mismatches/", "/player/", "/dossier/", "/firsttd/", "/pairs/", "/hunches/", "/shop/", "/teams/", "/stocks/", "/usage/", "/benefits/", "/news/", "/slate/", "/boost/", "/teasers/",
        "/lab/", "/moves/"]   # 12/5: Market moves adds legs from its list; 12/2: the Game Desk's game pages (desk.py) - the builder's slip panel is in them but out of sight (data-desk), so this bar and the sheet are their slip


def _lift(a, b, wrap):
    """the builder's script between every pair of marks a ... b, as it stands"""
    src = open(os.path.join(HERE, "build_builder.py"), encoding="utf-8").read(); out = []; i = 0
    while True:
        i = src.find(a, i)
        if i < 0: break
        j = src.index(b, i); out.append(src[i + len(a):j]); i = j + len(b)
    if not out: raise ValueError(f"build_builder.py has no {a} mark")
    return wrap[0] + "\n".join(out) + wrap[1]


def slipmath_js():
    return _lift("/*SLIPMATH<*/", "/*>SLIPMATH*/", ("window.bsSlipMath = function(D){\n", "\n  return {joint: joint, slipPrice: slipPrice, decToAm: decToAm, pc: pc};\n};"))


def sliplink_js():
    return _lift("/*SLIPLINK<*/", "/*>SLIPLINK*/", ("window.bsSlipLink = function(started){\n", "\n  return {fd: fdUrl, dk: dkUrl, hr: hrUrl, pick: bookPick};\n};"))


DRAWER_CSS = r"""
/* owner 11/30 1:42 AM: names in the slip are links but look like the text around them (no purple), underlined; a tap may tint them */
.bsdr a.pnl,.bsdr a.pnl:link,.bsdr a.pnl:visited{color:inherit;text-decoration:underline;text-decoration-color:color-mix(in srgb,currentColor 40%,transparent);text-decoration-thickness:1px;text-underline-offset:3px} .bsdr a.pnl:active{color:var(--red)}
/* the betslip that opens anywhere (slipdrawer.py). Own class names (bsdr...) and its own type, so it looks the same on every page. */
html.bsdropen{overflow:hidden}
.bsdrov{position:fixed;inset:0;z-index:82;background:rgba(0,0,0,.6);display:flex;align-items:flex-end;justify-content:center}
.bsdr{position:relative;width:100%;max-width:560px;max-height:88%;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-bottom:0;border-radius:16px 16px 0 0;outline:none;
  font-family:var(--body,"IBM Plex Sans",system-ui,sans-serif);font-size:15px;font-weight:400;line-height:1.35;letter-spacing:normal;text-transform:none;text-align:left}
@media (min-width:700px){ .bsdrov{align-items:center} .bsdr{border-bottom:1px solid var(--line);border-radius:16px;max-height:84%} }
.bsdr .bsdrh{display:flex;align-items:center;gap:10px;padding:12px 12px 10px 16px;border-bottom:1px solid var(--line)}
.bsdr .bsdrh h2{margin:0;font-family:var(--brand,"Barlow",sans-serif);font-style:italic;font-weight:800;font-size:22px;line-height:1.1;letter-spacing:-.01em;color:var(--ink)}
.bsdr .bsdrh small{color:var(--mute);font-size:13px;font-weight:500}
.bsdr .bsdrx{margin-left:auto;flex:none;width:40px;height:40px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;font-size:16px;line-height:1;cursor:pointer}
.bsdr .bsdrin{overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px))}
.bsdr .bsdrq{display:grid;grid-template-columns:1fr 1fr;gap:0;border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:hidden;margin:0 0 10px}
.bsdr .bsdrq > div{padding:9px 12px 8px;min-width:0} .bsdr .bsdrq > div + div{border-left:1px solid var(--line)}
.bsdr .bsdrq small{display:block;color:var(--mute);font-size:11.5px;font-weight:600;letter-spacing:.02em}
.bsdr .bsdrq b{display:block;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:800;font-size:30px;line-height:1.05;font-variant-numeric:tabular-nums;color:var(--ink)}
.bsdr .bsdrq span{display:block;color:var(--mute);font-size:12px;line-height:1.3}
.bsdr .bsdrl{list-style:none;margin:0 0 10px;padding:0;border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:hidden}
.bsdr .bsdrl li{display:flex;align-items:center;gap:10px;padding:9px 6px 9px 12px;border-top:1px solid var(--line);min-height:56px;box-sizing:border-box} .bsdr .bsdrl li:first-child{border-top:0}
.bsdr .bsdrl li i.hm{flex:none;height:22px;width:26px;margin:0}
.bsdr .bsdrl .t{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px} .bsdr .bsdrl .t b{font-weight:600;font-size:15px;line-height:1.25;color:var(--ink)} .bsdr .bsdrl .t small{color:var(--mute);font-size:12.5px;line-height:1.3}
.bsdr .bsdrl em{flex:none;font-style:normal;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:18px;font-variant-numeric:tabular-nums;color:var(--ink)}
.bsdr .bsdrl .rk{display:inline-block;margin-left:6px;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:0 6px;color:var(--mute);vertical-align:1px;white-space:nowrap}
.bsdr .bsdrl .rk.hi{border-color:var(--bad);color:var(--bad)}
.bsdr .bsdrl .t small .wy{font-weight:600;color:var(--ink)} .bsdr .bsdrl .t small .wy.hi{color:var(--bad)} .bsdr .bsdrl .t small b.nmr{font-weight:600;color:var(--mute)}
.bsdr .bsdrl li.off .t b,.bsdr .bsdrl li.off em{color:var(--mute);text-decoration:line-through} .bsdr .bsdrl li.off .t small{color:var(--bad)}
.bsdr .bsdrl button.rm{flex:none;width:44px;height:44px;border:0;border-radius:10px;background:transparent;color:var(--mute);font:inherit;font-size:18px;line-height:1;cursor:pointer} .bsdr .bsdrl button.rm:hover{color:var(--ink);background:var(--chalk)}
.bsdr .bsdrno{margin:0 0 10px;padding:9px 12px;border-radius:10px;background:var(--chalk);color:var(--ink);font-size:13.5px;line-height:1.4} .bsdr .bsdrno button{font:inherit;font-weight:700;color:var(--ink);background:none;border:0;padding:0;margin-left:4px;text-decoration:underline;cursor:pointer}
.bsdr .bsdra{display:flex;gap:8px;margin:0 0 8px}
.bsdr .bsdra a{flex:1 1 0;display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 10px;border-radius:10px;text-decoration:none;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:15px;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;text-align:center}
.bsdr .bsdra a.fd{flex-grow:2;background:#1493ff;color:#0b0f15} .bsdr .bsdra a.dk{background:#53d337;color:#0b1a07} .bsdr .bsdra a.hr{background:#5b2d90;color:#fff}
.bsdr .bsdra a[aria-disabled="true"]{opacity:.45;pointer-events:none} .bsdr .bsdra a[hidden]{display:none}
html[data-book="dk"] .bsdr .bsdra a.dk,html[data-book="hr"] .bsdr .bsdra a.hr{order:-1;flex-grow:2} html[data-book="dk"] .bsdr .bsdra a.fd,html[data-book="hr"] .bsdr .bsdra a.fd{flex-grow:1}
.bsdr .bsdrsub{margin:0 0 10px;color:var(--mute);font-size:12px;line-height:1.4}
.bsdr .bsdrf{display:flex;align-items:center;gap:8px}
.bsdr .bsdrf a,.bsdr .bsdrf button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 14px;border-radius:10px;border:1.5px solid var(--line);background:transparent;color:var(--ink);text-decoration:none;font:inherit;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase;cursor:pointer;white-space:nowrap}
.bsdr .bsdrf a{flex:1} .bsdr .bsdrf button.go{flex:1;background:var(--ink);border-color:var(--ink);color:var(--bg)}
.bsdr .bsdre{margin:6px 0 12px;color:var(--mute);font-size:14px;line-height:1.45}
/* "Did you place it?" */
.bsdr .bsdrp{display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:end;margin:0 0 12px}
.bsdr .bsdrp label{display:flex;flex-direction:column;gap:4px;color:var(--mute);font-size:12px;font-weight:600;min-width:0}
.bsdr .bsdrp .f{display:flex;align-items:stretch;border:1.5px solid var(--line);border-radius:10px;background:var(--card);overflow:hidden;min-height:48px}
.bsdr .bsdrp .f button,.bsdr .bsdrp .f i{flex:none;width:42px;display:inline-flex;align-items:center;justify-content:center;border:0;border-right:1.5px solid var(--line);background:var(--chalk);color:var(--ink);font:inherit;font-style:normal;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:20px;cursor:pointer}
.bsdr .bsdrp .f i{cursor:default}
.bsdr .bsdrp .f input{flex:1;min-width:0;width:100%;border:0;background:transparent;color:var(--ink);font:inherit;font-family:var(--display,"Barlow Condensed",sans-serif);font-weight:700;font-size:22px;padding:0 10px;outline:none;-webkit-appearance:none;appearance:none}
.bsdr .bsdrok{display:flex;align-items:center;gap:10px;margin:2px 0 12px;font-size:15px;line-height:1.4} .bsdr .bsdrok i{flex:none;width:30px;height:30px;border-radius:50%;background:var(--good);color:#0b1a07;display:inline-flex;align-items:center;justify-content:center;font-style:normal;font-weight:700}
/* the bar on a page that has no slip of its own (the home pages' own bar is home.py's .hsbar; this is its twin) */
.bsdbar{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(var(--bs-tabs,0px) + 12px);z-index:65;display:none;align-items:center;gap:12px;background:var(--ink);color:var(--bg);border-radius:999px;padding:8px 8px 8px 16px;box-shadow:0 8px 24px rgba(0,0,0,.4);
  font-family:var(--body,"IBM Plex Sans",system-ui,sans-serif);font-size:13px;font-weight:600;line-height:1.3;white-space:nowrap}
.bsdbar.on{display:flex} .bsdbar .t{display:grid;gap:1px;min-width:0} .bsdbar .t small{font-size:12px;line-height:1.2;opacity:.8;font-weight:500} .bsdbar .t small[hidden]{display:none}
.bsdbar button{font:inherit;font-weight:700;background:var(--red);color:#fff;border:0;border-radius:999px;padding:6px 12px;cursor:pointer;white-space:nowrap}
"""

def slip2_css():
    """owner 11/29 11:23 AM: the sheet wears the Parlay Builder's slip (template.html /*SLIP2*/), scoped to the sheet's .bsdr2 box, plus the
    line fader's look. The sheet already has its own padding, so the parts' side margins go."""
    src = open(os.path.join(HERE, "template.html"), encoding="utf-8").read(); i = src.index("/*SLIP2*/"); j = src.index("</style>", i)
    css = src[i:j].replace(":is(:is(.slipwrap .panel.slip,aside.bslip),aside.bslip)", ".bsdr .bsdr2").replace(":is(.slipwrap .panel.slip,aside.bslip)", ".bsdr .bsdr2")
    css = re.sub(r"@media[^{]*\{[^@]*\}\s*\}", "", css)   # the phone rules there are the builder's sheet's own
    return css + """
.bsdr .bsdr2{display:block} .bsdr .bsdrin .bsdr2 > ul.legs2{list-style:none;padding:0} .bsdr .bsdrin .bsdr2 > ul.legs2 > li.l2 > .t > .ln2{flex-wrap:wrap} .bsdr .bsdrin .bsdr2 > .price,.bsdr .bsdrin .bsdr2 > ul.legs2,.bsdr .bsdrin .bsdr2 > .bsdrno{margin-left:0;margin-right:0} .bsdr .bsdrin .bsdr2 > .acts.books3,.bsdr .bsdrin .bsdr2 > .acts.tools2,.bsdr .bsdrin .bsdr2 > .note{padding-left:0;padding-right:0}
.bsdr .bsdr2 > .acts.tools2 > button:disabled{opacity:.45;cursor:default} .bsdr .bsdr2 > .acts.tools2 > .bsdrpost{border-color:var(--red)} .bsdr .bsdr2 > .bsdrf{margin-top:2px}
.bsdr .bsdr2 > ul.legs2 > li.l2.off > .t > b,.bsdr .bsdr2 > ul.legs2 > li.l2.off > em.o2{color:var(--mute);text-decoration:line-through} .bsdr .bsdr2 > ul.legs2 > li.l2.off > .t > small{color:var(--bad)}
.bsdr .bsdr2 .rk{display:inline-block;margin-left:6px;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:999px;padding:0 6px;color:var(--mute);vertical-align:1px;white-space:nowrap} .bsdr .bsdr2 .rk.hi{border-color:var(--bad);color:var(--bad)}
.bsdr .bsdr2 small .wy{font-weight:600;color:var(--ink)} .bsdr .bsdr2 small .wy.hi{color:var(--bad)} .bsdr .bsdr2 i.e{font-style:normal;font-weight:700}
.bsdr .bsdr2 .lad{display:inline-flex;align-items:center;gap:4px;vertical-align:middle}
.bsdr .bsdr2 .lad button{font:inherit;width:32px;height:30px;line-height:1;padding:0;border:1px solid var(--line);border-radius:8px;background:var(--chalk);color:var(--ink);cursor:pointer;font-size:16px} .bsdr .bsdr2 .lad button:disabled{opacity:.3;cursor:default}
.bsdr .bsdr2 .lad b{display:inline-block;min-width:38px;text-align:center;font-family:var(--display);font-weight:700;font-size:16px}
.bsdr .bsdr2 .lad .dots{display:inline-flex;gap:3px;margin-left:4px} .bsdr .bsdr2 .lad .dots i{width:5px;height:5px;border-radius:50%;background:var(--line)} .bsdr .bsdr2 .lad .dots i.on{background:var(--red)}
"""


DRAWER_JS = r"""
(function(){
  var W = +(window.__BSW || 0); if(!W) return;
  var KEY = 'bs_slipk_w' + W, GKEY = 'bs_slipg_w' + W, SKEY = 'bs_slips_w' + W, BARS = __BARS__;
  function $(q, r){ return (r || document).querySelector(q); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function am(o){ o = Math.round(+o); return o > 0 ? '+' + o : '−' + Math.abs(o); }
  function get(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a.filter(function(k){ return typeof k === 'string'; }) : []; } catch(e){ return []; } }
  function told(k, v){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: v})); } catch(e){} }
  function put(a){ var v = JSON.stringify(a); try { localStorage.setItem(KEY, v); } catch(e){} told(KEY, v); if(window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} }
  /* ---- the slip's numbers: the builder's maths on the builder's legs ---- */
  var SD = null, SM = null, LK = null, BK = null, pLoad = null, pBooks = null;
  function load(){ return pLoad || (pLoad = fetch('/b/slip.json').then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if(j && j.legs && +j.week === W && window.bsSlipMath){ SD = j; SM = window.bsSlipMath(j); } return SD; }).catch(function(){ return null; })); }
  function books(){ return pBooks || (pBooks = fetch('/b/slipbk.json').then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
      if(j && j.legs && +j.week === W && window.bsSlipLink){ BK = j.legs; LK = window.bsSlipLink(started); } return BK; }).catch(function(){ return null; })); }
  function started(g){ var ko = SD && SD.ko ? SD.ko[g] : 0; return !!(ko && Date.now() >= ko); }
  function legOf(k){ var r = SD && SD.legs[k]; if(!r) return null; var q = k.split('|');
    return {k: k, i: r[0], p: r[1], o: r[2], bk: r[3], g: r[4], c: r[5], tm: r[6], u: r[7] ? 1 : 0, ln: r[8], gl: r[9] || null, rs: +r[10] || 0, hard: r[12] ? 1 : 0, nm: r[13] ? 1 : 0, why: r[11] ? ((SD.why || [])[r[11] - 1] || '') : '', pl: q[0], m: q[1] || '', n: q[2]}; }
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
    keys.forEach(function(k){ var l = legOf(k); if(!l) bad.push({k: k, why: 'gone'}); else if(started(l.g)) bad.push({k: k, why: 'off', l: l}); else ls.push(l); });
    var gs = SD.gs || {}; ls.sort(function(x, y){ return String((gs[x.g] || '') + x.g).localeCompare(String((gs[y.g] || '') + y.g)) || x.i - y.i; });
    var out = {n: keys.length, legs: ls, bad: bad, price: '', chance: '', dec: 0, p: 0, same: false};
    if(!bad.length && ls.length){ try { var p = SM.joint(ls); if(p > 0){ var sp = SM.slipPrice(ls); out.p = p; out.dec = sp.d; out.same = !!sp.same; out.price = (sp.same ? '≈ ' : '') + SM.decToAm(sp.d); out.chance = SM.pc(p); } } catch(e){} }
    return out; }
  window.bsSlip = {week: W, key: KEY, get: get, put: put, load: load, quote: quote};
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
    var out = {fd: null, dk: null, hr: null, dkAny: false, hrAny: false}; if(!q || !q.legs.length || q.bad.length || !BK || !LK) return out;
    var ls = q.legs.map(function(l){ var r = BK[l.k] || [0, 0, 0, 0], x = {g: l.g, pl: l.pl, fd: r[0] && r[1] ? {m: r[0], s: r[1], u: 'https://sportsbook.fanduel.com/addToBetslip?marketId=' + encodeURIComponent(r[0]) + '&selectionId=' + encodeURIComponent(r[1])} : null, bks: {}, ba: {}};
      [['dk', r[2]], ['hr', r[3]]].forEach(function(b){ var v = b[1]; if(!v) return; if(v.length > 2) x.ba[b[0]] = {s: v[0], o: v[1], ln: v[2]}; else x.bks[b[0]] = {s: v[0], o: v[1]}; }); return x; });
    try { out.fd = LK.fd(ls); out.dk = LK.dk(ls); out.hr = LK.hr(ls); out.dkAny = ls.some(function(l){ return LK.pick(l, 'dk'); }); out.hrAny = ls.some(function(l){ return LK.pick(l, 'hr'); }); out.fdN = ls.filter(function(l){ return l.fd; }).length; } catch(e){}
    return out; }
  /* owner 11/29 11:23 AM: "Can this same betslip be on all pages? Tried opening on today page and I can't adjust sliders or anything" - the
     sheet draws the Parlay Builder's slip (template.html SLIP2, lifted into this sheet's CSS by slip2_css()): the two tiles, the leg rows with
     a line fader where the leg has other lines on the board, the book buttons on one line and one row of tools. Save, Copy and Clear work here;
     Sweep this slip, Post to Social and Short link open the Parlay Builder with this slip and run that tool there (#do=...). */
  var LAD = null;
  function ladders(){ if(LAD || !SD) return LAD || {}; LAD = {};
    Object.keys(SD.legs).forEach(function(k){ var r = SD.legs[k], q = k.split('|'); if(r[7] || r[9] || /TD$/.test(q[1] || '') || q.length < 3) return; (LAD[q[0] + '|' + q[1]] = LAD[q[0] + '|' + q[1]] || []).push(k); });
    Object.keys(LAD).forEach(function(g){ LAD[g].sort(function(a, b){ return (+SD.legs[a][8] || 0) - (+SD.legs[b][8] || 0); }); }); return LAD; }
  function ladOf(l){ if(!l || l.gl || l.u || /TD$/.test(l.m)) return null; var g = ladders()[l.pl + '|' + l.m]; return g && g.length > 1 && g.indexOf(l.k) >= 0 ? g : null; }
  function fader(l){ var g = ladOf(l); if(!g) return ''; var i = g.indexOf(l.k);
    return '<span class="lad sl" data-k="' + esc(l.k) + '"><button type="button" data-d="-1" ' + (i <= 0 ? 'disabled' : '') + ' aria-label="easier line">‹</button><b>' + esc(l.n) + '+</b><button type="button" data-d="1" ' + (i >= g.length - 1 ? 'disabled' : '') + ' aria-label="longer line">›</button><span class="dots" aria-hidden="true">' + g.map(function(_, j){ return '<i class="' + (j === i ? 'on' : '') + '"></i>'; }).join('') + '</span></span>'; }
  function shift(k, d){ var l = legOf(k), g = ladOf(l); if(!g) return; var j = Math.max(0, Math.min(g.length - 1, g.indexOf(k) + d)); if(g[j] === k) return;
    var keys = get(); if(keys.indexOf(g[j]) >= 0) return; put(keys.map(function(x){ return x === k ? g[j] : x; })); paint(); }
  function pct(p){ return Math.round(p * 100) + '%'; }
  function slipText(q){ return 'BetSweep slip · Week ' + W + '\n' + q.legs.map(function(l){ var w = words(l); return '• ' + w.a + (w.b ? ' ' + w.b : '') + ' (' + am(l.o) + ') — ' + (l.nm ? 'no model read (FanDuel ' + pct(l.bk) + ')' : 'model ' + pct(l.p) + ' vs book ' + pct(l.bk)); }).join('\n') + (q.price ? '\nFanDuel ' + q.price + (q.same ? ' (same-game estimate)' : '') + ' · model ' + q.chance : '') + '\nbetsweep.co'; }
  function xNfl(keys){ var q = quote(keys); return q ? q.legs.map(function(l){ return {k: l.k, n: l.pl || String(l.k).split('|')[0], l: String(l.k).split('|').slice(1).join(' '), p: l.p, o: l.o ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null}; }) : keys.map(function(k){ return {k: k, n: String(k).split('|')[0], l: String(k).split('|').slice(1).join(' '), p: 0.5}; }); }
  function saveSlip(){ var keys = get(); if(!keys.length) return null;
    if(window.BSX && BSX.keep && BSX.count && BSX.count()) return BSX.keep({w: W, nfl: xNfl(keys)});   /* a slip with another sport's legs is saved whole in the mixed list (see place()) */
    var q = quote(keys), all = saved(), o = q && q.dec ? +SM.decToAm(q.dec).replace('+', '').replace('−', '-') : null, fd = null, g = {};
    try { fd = links(q).fd; } catch(e){} try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}'); keys.forEach(function(k){ if(gm && gm[k]) g[k] = gm[k]; }); } catch(e){}
    for(var i = 0; i < all.length; i++) if(all[i] && Array.isArray(all[i].keys) && same(all[i].keys, keys)) return all[i];   /* already saved: the same slip is not written twice */
    var rec = {id: 's' + Date.now().toString(36), name: 'Slip ' + (all.length + 1) + (o != null && !isNaN(o) ? ' · ' + (o > 0 ? '+' : '') + o : ''), keys: keys.slice(), odds: isNaN(o) ? null : o, stake: 1, fd: fd || null, fair: q && q.p ? Math.round(q.p * 10000) / 10000 : null,
               px: q ? q.legs.reduce(function(m, l){ m[l.k] = {o: l.o, p: l.p}; return m; }, {}) : {}, g: g, saved: Date.now()};
    all.push(rec); var v = JSON.stringify(all); try { localStorage.setItem(SKEY, v); } catch(e){} told(SKEY, v); return rec; }
  function paint(){ if(!ov || mode !== 'slip') return; var keys = get(), q = quote(keys), box = $('.bsdrin', ov), n = keys.length;
    $('.bsdrn', ov).textContent = n ? n + (n === 1 ? ' leg' : ' legs') : '';
    if(!n && window.BSX && window.BSX.count()){ box.innerHTML = '<div class="bsdr2"><div class="price"></div><ul class="legs2"></ul><div class="acts books3"><a class="fd" target="_blank" rel="noopener" href="#" aria-disabled="true">Bet on FanDuel</a></div><p class="note"></p><div class="acts tools2"><button type="button" class="bsdrall">Clear</button></div></div>';
      try { window.BSX.paint({ul: $('.legs2', box), price: $('.price', box), bar: $('.bsdrn', ov), send: $('.books3 a.fd', box), note: $('p.note', box), rerender: paint, nfl: {count: 0, legs: []}}); } catch(e){} return; }
    if(!n){ box.innerHTML = '<p class="bsdre">Nothing in your slip yet. Tap the price on any leg to add it - on a leg card, in a player’s sheet, on a board.</p><div class="bsdrf"><a href="/best/">Model’s Best</a><a href="/build/">Parlay Builder</a></div>'; return; }
    var h = '<div class="bsdr2">';
    if(q && q.price){ var bp = q.dec ? 1 / q.dec : 0, ed = (q.p - bp) * 100;
      h += '<div class="price"><div><small>FanDuel price</small><b>' + esc(q.price) + '</b><span>' + (q.same ? 'same-game estimate' : n === 1 ? 'this leg' : 'legs multiplied') + '</span></div>'
         + '<div><small>Model</small><b>' + esc(q.chance) + '</b><span>to hit · fair ' + esc(SM.decToAm(1 / q.p)) + ' · edge <i class="e ' + (ed >= 0 ? 'up' : 'dn') + '">' + (ed >= 0 ? '+' : '') + ed.toFixed(1) + '</i></span></div></div>'; }
    if(q && q.bad.length){ var off = q.bad.filter(function(b){ return b.why === 'off'; }).length, gone = q.bad.length - off;
      h += '<p class="bsdrno" role="status">' + (off ? off + (off === 1 ? ' leg’s game has' : ' legs’ games have') + ' kicked off' : '') + (off && gone ? ', and ' : '') + (gone ? gone + (gone === 1 ? ' leg is' : ' legs are') + ' not on this week’s board' : '') + '. No price until ' + (q.bad.length === 1 ? 'it is' : 'they are') + ' out.<button type="button" class="bsdrclr">Take ' + (q.bad.length === 1 ? 'it' : 'them') + ' out</button></p>'; }
    h += '<ul class="legs2">' + keys.map(function(k){ var l = q ? legOf(k) : null, dead = l ? started(l.g) : !!q;
      if(!l) return '<li class="l2' + (q ? ' off' : '') + '" data-k="' + esc(k) + '"><i class="hm"></i><div class="t"><b>' + esc(plain(k)) + '</b>' + (q ? '<small>not on this week’s board</small>' : '') + '</div><button type="button" class="x" aria-label="Take ' + esc(plain(k)) + ' out">✕</button></li>';
      var w = words(l), tm = l.gl ? (l.gl.side === l.tm ? l.tm : '') : l.tm, rk = riskNow(l), fd = dead ? '' : fader(l), gs = String(l.g).split('-'), opp = gs[0] === l.tm ? gs[1] : gs[0], e = (l.p - l.bk) * 100;
      var what = fd ? ' ' + esc(l.m.toLowerCase().replace(/\btds\b/, 'TDs')) : (w.b ? ' ' + esc(w.b) : '');
      return '<li class="l2' + (dead ? ' off' : '') + '" data-k="' + esc(k) + '">' + (tm ? '<i class="hm" data-hm="' + esc(tm) + '" role="img" aria-label="' + esc(tm) + '"></i>' : '<i class="hm"></i>')
        + '<div class="t"><b>' + (l.gl || !l.pl ? esc(w.a) : '<a class="pnl" href="/player/' + pnSlug(l.pl) + '/">' + esc(w.a) + '</a>') + what + (rk.n ? '<span class="rk' + (rk.n > 1 ? ' hi' : '') + '">' + (rk.n > 1 ? 'High risk' : 'Some risk') + '</span>' : '') + '</b>'
        + (fd ? '<span class="ln2">' + fd + '</span>' : '')
        + '<small>' + (dead ? 'kicked off' : (l.gl ? esc((SD.gn || {})[l.g] || l.g) : esc(l.tm) + ' vs ' + esc(opp)) + (l.nm ? ' · <b class="nmr">no model read</b> · book ' + pct(l.bk) : ' · model ' + pct(l.p) + ' vs book ' + pct(l.bk) + ' · <i class="e ' + (e >= 0 ? 'up' : 'dn') + '">' + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i>') + (rk.n && rk.why ? ' · <span class="wy' + (rk.n > 1 ? ' hi' : '') + '">' + esc(rk.why) + '</span>' : '')) + '</small></div>'
        + '<em class="o2">' + esc(am(l.o)) + '</em><button type="button" class="x" aria-label="Take ' + esc(w.a + (w.b ? ' ' + w.b : '')) + ' out">✕</button></li>'; }).join('') + '</ul>';
    var L = links(q), ready = !!(BK && LK), can = !!(q && q.price);
    h += '<div class="acts books3"><a class="fd" target="_blank" rel="noopener" data-book="fd"' + (L.fd ? ' href="' + esc(L.fd) + '"' : ' href="#" aria-disabled="true"') + '>' + (can && !ready ? 'Getting the link…' : 'Bet on FanDuel') + '</a>'
       + '<a class="fd dk" target="_blank" rel="noopener" data-book="dk"' + (L.dk ? ' href="' + esc(L.dk) + '"' : ' href="#" aria-disabled="true"' + (L.dkAny ? '' : ' hidden')) + '>DraftKings</a>'
       + '<a class="fd hr" target="_blank" rel="noopener" data-book="hr"' + (L.hr ? ' href="' + esc(L.hr) + '"' : ' href="#" aria-disabled="true"' + (L.hrAny ? '' : ' hidden')) + '>Hard Rock</a></div>';
    h += '<p class="note">' + (can ? (ready && !L.fd ? 'FanDuel has no link for these legs yet.' : 'Opens the book with the slip on its betslip, at its price now. Set your stake there.') + (L.fd && L.fdN < q.legs.length ? ' ' + (q.legs.length - L.fdN) + ' of the legs cannot be linked: add by hand.' : '') : (q ? '' : 'Pricing the slip…')) + '</p>';
    h += '<div class="acts tools2"><button type="button" class="save2 bsdrsave"' + (can ? '' : ' disabled') + '>Save</button><a href="/build/#do=sweep" title="A plain verdict on this slip, in the Parlay Builder">Sweep this slip</a><a class="bsdrpost" href="/build/#do=post" title="Post this slip to BetSweep Social, from the Parlay Builder">Post to Social</a>'
       + '<button type="button" class="bsdrcopy"' + (q && q.legs.length ? '' : ' disabled') + '>Copy</button><a href="/build/#do=short" title="A short betsweep.co link for this slip, made in the Parlay Builder">Short link</a><button type="button" class="bsdrall">Clear</button></div>';
    h += '<div class="bsdrf"><a href="/build/">Open in the Parlay Builder</a></div></div>';
    box.innerHTML = h;
    /* owner 12/1 2:34 PM: one betslip across every sport - the other sports' legs under the NFL ones, in the price, on the FanDuel link (sport_slip.py XJS) */
    try { var X = window.BSX; if(X && X.count() && $('.bsdr2 .legs2', box)){
      if(!$('.bsdr2 .price', box)) $('.bsdr2', box).insertAdjacentHTML('afterbegin', '<div class="price"></div>');
      var NL = q ? q.legs.map(function(l){ var r = (BK && BK[l.k]) || [], o = {id: 'nfl|' + l.k, p: l.p, ko: 0}; if(r[0] && r[1]) o.fd = [String(r[0]), String(r[1])]; return o; }) : [];
      X.paint({ul: $('.bsdr2 .legs2', box), price: $('.bsdr2 .price', box), bar: $('.bsdrn', ov), send: $('.bsdr2 .books3 a.fd:not(.dk):not(.hr)', box), note: $('.bsdr2 p.note', box), others: [$('.bsdr2 .books3 a.dk', box), $('.bsdr2 .books3 a.hr', box)], rerender: paint,
        nfl: {count: n, priced: !!(q && q.price), legs: NL, dec: q ? q.dec : null, fair: q ? q.p : null, same: q ? q.same : false}}); } } catch(e){}
  }
  function open(opener){ mode = 'slip'; mount('Your slip', '', opener); paint(); load().then(function(){ paint(); books().then(paint); }); }
  window.bsDrawer = {open: open, close: close};
  /* ---- "Did you place it?" ---- */
  function went(){ try { var w = JSON.parse(sessionStorage.getItem('bs_went') || 'null'); return w && w.w === W && Array.isArray(w.keys) ? w : null; } catch(e){ return null; } }
  function setWent(w){ try { if(w) sessionStorage.setItem('bs_went', JSON.stringify(w)); else sessionStorage.removeItem('bs_went'); } catch(e){} }
  function leave(book, t0){ var keys = get(); if(!keys.length) return; var q = quote(keys), o = q && q.dec ? +SM.decToAm(q.dec).replace('+', '') : null;
    var fd = null; try { fd = links(q).fd; } catch(e){}
    setWent({w: W, t: t0 || Date.now(), keys: keys, book: book || 'fd', odds: o, same: !!(q && q.same), fair: q && q.p ? Math.round(q.p * 10000) / 10000 : null, fd: fd,
             px: q ? q.legs.reduce(function(m, l){ m[l.k] = {o: l.o, p: l.p}; return m; }, {}) : {}}); }
  function saved(){ try { var a = JSON.parse(localStorage.getItem(SKEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function same(a, b){ if(a.length !== b.length) return false; var m = {}; a.forEach(function(k){ m[k] = 1; }); return b.every(function(k){ return m[k]; }); }
  function askPlaced(){ var w = went(); if(!w || w.asked || (ov && mode !== 'slip')) return; var age = Date.now() - w.t; if(age < 2500 || age > 2 * 3600e3) return;
    if(!same(get(), w.keys)){ setWent(null); return; }   /* the slip has changed since: the question no longer has an answer */
    /* the slip's own sheet is usually still open - the book button is in it - and the question takes its place */
    w.asked = 1; setWent(w); if(window.BSX && BSX.count && BSX.count()) w.odds = null;   /* our estimate covers the NFL legs only: with another sport's legs on the slip no price is offered */
    mount('Did you place it?', w.keys.length + (w.keys.length === 1 ? ' leg' : ' legs'), null); mode = 'ask'; ask = w;
    var neg = w.odds != null && w.odds < 0, BN = {fd: 'FanDuel', dk: 'DraftKings', hr: 'Hard Rock'}[w.book] || 'the book';
    $('.bsdrin', ov).innerHTML = '<p class="bsdre">' + (w.odds != null ? 'Our price for it was ' + (w.same ? 'about ' : '') + esc(am(w.odds)) + '. ' : '') + 'Type what ' + esc(BN) + ' gave you and it is saved at that price, tracked on Live and graded on My BetSweep.</p>'
      + '<div class="bsdrp"><label>The price you got<span class="f"><button type="button" class="bsdrsg" data-s="' + (neg ? '-' : '+') + '" aria-label="' + (neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus') + '">' + (neg ? '−' : '+') + '</button><input type="text" inputmode="numeric" autocomplete="off" maxlength="6" class="bsdrpo" value="' + (w.odds != null ? Math.abs(w.odds) : '') + '" aria-label="The price you got"></span></label>'
      + '<label>Your bet<span class="f"><i>$</i><input type="text" inputmode="decimal" autocomplete="off" maxlength="7" class="bsdrpw" placeholder="optional" aria-label="Your bet in dollars"></span></label></div>'
      + '<div class="bsdrf"><button type="button" class="go bsdryes">Yes, track it</button><button type="button" class="bsdrnot">Not yet</button></div>'; }
  function place(){ if(!ask || !ov) return; var sg = $('.bsdrsg', ov).getAttribute('data-s'), n = parseInt(String($('.bsdrpo', ov).value).replace(/[^0-9]/g, ''), 10), wg = parseFloat(String($('.bsdrpw', ov).value).replace(/[^0-9.]/g, ''));
    var odds = n >= 100 ? (sg === '-' ? -n : n) : (ask.odds != null ? ask.odds : null);   /* American odds are 100 or more either way; anything else keeps our estimate */
    /* 12/1: the slip also holds legs from another sport - it is one bet, so it is saved whole in the mixed list (sport_slip.XJS keep), which My BetSweep
       grades leg by leg; the NFL week list would grade its NFL legs alone and call the slip won. Only a typed price is kept: our estimate covers the NFL legs only. */
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){ var nl = xNfl(ask.keys);
      var xr = BSX.keep({placed: 1, odds: n >= 100 ? (sg === '-' ? -n : n) : null, wager: wg > 0 ? wg : null, w: W, nfl: nl});
      if(xr){ try { localStorage.removeItem(GKEY); } catch(e){} put([]); BSX.clear(); setWent(null); ask = null; mode = 'done';
        $('.bsdr h2', ov).textContent = 'Tracking it'; $('.bsdrn', ov).textContent = '';
        $('.bsdrin', ov).innerHTML = '<p class="bsdrok"><i aria-hidden="true">✓</i><span>Saved as <b>' + esc(xr.name) + '</b>' + (xr.wager ? ', $' + xr.wager.toFixed(2) + ' on it' : '') + '. It has legs from more than one sport, so My BetSweep grades it leg by leg under Other sports and mixed slips.</span></p><div class="bsdrf"><a href="/me/#xslips">My BetSweep</a><button type="button" class="bsdrnot">Done</button></div>'; return; } }
    var all = saved(), g = {}; try { var gm = JSON.parse(localStorage.getItem(GKEY) || '{}'); ask.keys.forEach(function(k){ if(gm && gm[k]) g[k] = gm[k]; }); } catch(e){}
    var rec = {id: 'p' + Date.now().toString(36), name: 'Slip ' + (all.length + 1) + (odds != null ? ' · ' + (odds > 0 ? '+' : '') + odds : ''), keys: ask.keys.slice(), odds: odds, stake: 1, fd: ask.fd || null, fair: ask.fair, px: ask.px || {}, g: g, saved: Date.now(), placed: Date.now()};   /* which book it went to is not written down: this list goes to the account when signed in, and that would be a new kind of fact in it */
    /* the dollars typed: `stake` is what the Live page reads ("$10.00 wins ..."), `wager` what My BetSweep reads first (a stake of exactly 1 is the builder's placeholder there) */
    if(wg > 0){ rec.stake = Math.round(wg * 100) / 100; rec.wager = rec.stake; }
    all.push(rec); var v = JSON.stringify(all); try { localStorage.setItem(SKEY, v); } catch(e){} told(SKEY, v);
    try { localStorage.removeItem(GKEY); } catch(e){} put([]); setWent(null); ask = null; mode = 'done';
    $('.bsdr h2', ov).textContent = 'Tracking it'; $('.bsdrn', ov).textContent = '';
    $('.bsdrin', ov).innerHTML = '<p class="bsdrok"><i aria-hidden="true">✓</i><span>Saved as <b>' + esc(rec.name) + '</b>' + (rec.wager ? ', $' + rec.wager.toFixed(2) + ' on it' : '') + '. Live follows it leg by leg; My BetSweep grades it from the box score.</span></p><div class="bsdrf"><a href="/live/">See it on Live</a><a href="/me/">My BetSweep</a><button type="button" class="bsdrnot">Done</button></div>'; }
  /* ---- taps ---- */
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t || !t.closest) return; var plainTap = !(ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey);
    if(ov){
      if(t === ov || t.closest('.bsdrx') || t.closest('.bsdrnot')){ ev.preventDefault(); close(); return; }
      var rm = t.closest('.bsdr2 li.l2 button.x'); if(rm){ var k = rm.closest('li').getAttribute('data-k'); put(get().filter(function(x){ return x !== k; })); paint(); return; }
      var lb = t.closest('.bsdr2 .lad button'); if(lb){ if(!lb.disabled) shift(lb.closest('.lad').getAttribute('data-k'), +lb.getAttribute('data-d')); return; }
      var sv = t.closest('.bsdrsave'); if(sv){ if(sv.disabled) return; var rec = saveSlip(); sv.textContent = rec ? 'Saved ✓' : 'Save'; if(rec) setTimeout(function(){ if(sv.isConnected) sv.textContent = 'Save'; }, 1800); return; }
      var cp = t.closest('.bsdrcopy'); if(cp){ var qq = quote(get()); if(!qq || !qq.legs.length) return; var txt = slipText(qq), dn = function(ok){ cp.textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function(){ if(cp.isConnected) cp.textContent = 'Copy'; }, 1800); };
        if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function(){ dn(true); }, function(){ dn(false); }); else dn(false); return; }
      if(t.closest('.bsdrclr')){ var q = quote(get()); if(q) put(get().filter(function(x){ return !q.bad.some(function(b){ return b.k === x; }); })); paint(); return; }
      if(t.closest('.bsdrall')){ try { if(window.BSX) window.BSX.clear(); } catch(e){} put([]); try { localStorage.removeItem(GKEY); } catch(e){} paint(); return; }
      var sg = t.closest('.bsdrsg'); if(sg){ var neg = sg.getAttribute('data-s') !== '-'; sg.setAttribute('data-s', neg ? '-' : '+'); sg.textContent = neg ? '−' : '+'; sg.setAttribute('aria-label', neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus'); return; }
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
    /* a book button on the Parlay Builder's slip or a board's: remembered, so the question can be asked on the way back */
    var sb = t.closest('#sendfd, #senddk, #sendhr, #bslipSend, #bslipDK, #bslipHR'); if(sb && sb.getAttribute('aria-disabled') !== 'true' && sb.getAttribute('href') && sb.getAttribute('href') !== '#' && !sb.getAttribute('data-whole')){   /* data-whole (12/1): that tap opens the whole slip in the builder, it does not go to the book */ var id = sb.id, t0 = Date.now(); load().then(function(){ leave(/dk$/i.test(id) ? 'dk' : /hr$/i.test(id) ? 'hr' : 'fd', t0); back(); }); }   /* the legs file may arrive only once the reader is back from the book: the tap's own time is kept, and the question is put then */
  });
  window.addEventListener('popstate', function(){ if(ov) closeDom(); });
  document.addEventListener('keydown', function(e){ if(ov && e.key === 'Escape'){ e.preventDefault(); close(); } });
  window.addEventListener('storage', function(e){ if(!e.key || e.key === KEY){ paint(); bar(); } });
  document.addEventListener('bs-risk', function(){ if(ov && mode === 'slip') paint(); });   /* the live list has news (risk.js): the tags follow */
  function back(){ if(document.visibilityState && document.visibilityState !== 'visible') return; if(went()) load().then(function(){ setTimeout(askPlaced, 350); }); }
  document.addEventListener('visibilitychange', back); window.addEventListener('pageshow', back); window.addEventListener('focus', back);
  /* ---- the bar, on a page that has no slip of its own ---- */
  var mini = null, wantsBar = !document.getElementById('hsbar') && !document.getElementById('bslipbar') && !document.querySelector('.slipwrap:not([data-desk])') && BARS.some(function(p){ return location.pathname.indexOf(p) === 0; });
  function bar(){ if(!wantsBar) return; var s = get(), xn = 0; try { xn = window.BSX ? window.BSX.count() : 0; } catch(e){}
    if(!mini){ if(!s.length && !xn) return; mini = document.createElement('div'); mini.className = 'bsdbar'; mini.id = 'bsdbar'; mini.innerHTML = '<span class="t"><b></b><small hidden></small></span><button type="button">Open betslip</button>'; document.body.appendChild(mini); }
    var q = s.length ? quote(s) : null, c = s.length + (s.length === 1 ? ' leg' : ' legs');
    mini.classList.toggle('on', s.length + xn > 0); $('b', mini).textContent = q && q.price ? c + ' · ' + q.price : c + ' in your slip'; var sm = $('small', mini); sm.textContent = q && q.price ? q.chance + ' to hit' : ''; sm.hidden = !(q && q.price);
    if(xn){ var all = s.length + xn; $('b', mini).textContent = all + (all === 1 ? ' leg' : ' legs') + ' in your slip'; sm.textContent = s.length ? s.length + ' NFL · ' + xn + ' other sports' : 'other sports'; sm.hidden = false; }   /* 12/1: one slip across every sport */
    if(s.length && !SD) load().then(function(){ if(SD) bar(); }); }
  bar();
  /* a home page's bar was painted before this script arrived: give it the numbers now. (Only where there is such a bar: the builder and
     the boards price their own slips from their own data, and the legs file is not fetched for them - tests/slip_bar.py counts.) */
  try { if(window.BSX && window.BSX.count() && window.bsSlipPaint) window.bsSlipPaint(); } catch(e){}
  if(get().length && document.getElementById('hsbar')) load().then(function(){ if(SD && window.bsSlipPaint) try { window.bsSlipPaint(); } catch(e){} });
  back();
})();
"""


def js(week):
    """the site-wide script: the week, the builder's slip maths and link makers (lifted), and the sheet"""
    return (f"window.__BSW={int(week)};\n" + slipmath_js() + "\n" + sliplink_js() + "\n" + DRAWER_JS.replace("__BARS__", json.dumps(BARS)))


if __name__ == "__main__":
    s = js(12); print(len(s), "bytes of script;", len(DRAWER_CSS), "of styles")
