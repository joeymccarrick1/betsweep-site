
(function(){
  var D = window.__BS;
  var legs = D.legs, games = {}, gorder = [];
  var PF = D.pf || {};
  // 12/2 night (owner: "Get to work on it now" - the page ready sooner): the page's data file no longer carries the flag sentences
  // or the defense game tables (a third of the file, read only when a card is opened). They come in a second file fetched once
  // this script has drawn (window.__BSM names it; __bsMore below puts them in place). Until then a flag is its kind and its
  // label - which is all the risk score, the filters and the picks ever read - with an empty sentence, and D.def is empty.
  D.def = D.def || {}; D.gl = D.gl || {};   // 12/11: the game logs come with the second file too (a Desk page carries its own)
  function blank(a){ (a || []).forEach(function(f){ if(f.length < 3) f[2] = ''; }); }
  Object.keys(PF).forEach(function(k){ blank(PF[k]); });
  // Games lock at kickoff: their legs leave the list and quick builds, their Add buttons lock, and slip legs from them are marked and left out of the FanDuel link.
  function started(gid){ var g = games[gid]; return !!(g && g.ko && Date.now() >= g.ko); }
  /* 12/26 (owner: "Is there a way for us to be able send it. To the sportsbooks even when a game starts?"): livesend.py. During the game a leg
     can still be added; it is marked LIVE, with no price or chance of ours, and goes on the links of the books that take it */
  function liveG(gid){ return !!(started(gid) && window.BSLV && BSLV.live(games[gid].ko, 'nfl') && !finished(gid)); }
  function over(gid){ return started(gid) && !liveG(gid); }
  function goes(gid, b){ return !started(gid) || (liveG(gid) && !!BSLV.books[b]); }
  function fdShut(gid){ return !goes(gid, 'fd'); }
  function lvids(l){ return liveG(l.g) && BSLV.sub ? BSLV.sub(l, BSLV.q({k: legKey(l), g: l.g, gl: l.gl, tm: l.tm}, 'nfl'), 'b') : l; }   // a live leg goes out with the ids the books use now
  function lvText(l){ return isGL(l) ? l.pl + ' ' + l.m : legText(l); }
  var LV = {};   // live status per game (live.py: ESPN scoreboard, with a 4.5-hours-after-kickoff fallback)
  function finished(gid){ var s = LV[gid]; if(s) return s.st === 'post'; var g = games[gid]; return !!(g && (g.fin || (g.ko && Date.now() >= g.ko + 4.5*3600e3))); }
  legs.forEach(function(l){ var base = PF[l.pl] || []; var fh = l.fh || []; blank(fh); var bad = fh.filter(function(f){ return f[0] === 'bad'; }); l.fl = bad.concat(base).concat(fh.filter(function(f){ return f[0] !== 'bad'; })); });
  D.games.forEach(function(g){ games[g.gid] = g; gorder.push(g.gid); });
  // The slip is shared with the matchup boards: legs are stored by key (player|market|line) under one localStorage entry per week.
  var sel = {}, KEYS = 'bs_slipk_w' + D.week, extraKeys = [];
  function legKey(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }
  // Other books: a leg is sent to DraftKings / Hard Rock at its exact rung when the book posts it (l.bks[b]), otherwise at the book's nearest
  // line (l.ba[b], hrswap.py / glbooks.py). The slip itself stays priced at FanDuel; the note under the buttons lists every substituted line.
  var BN = {dk: 'DraftKings', hr: 'Hard Rock'};
  /*SLIPLINK<*/ /* the four functions between these marks make a slip's link at each book and touch nothing on the page; slipdrawer.py lifts
     them as they stand (11/28) so the betslip that opens on other pages sends the same links. `fdShut` and `lvids` are the only names they use from outside. */
  function bookPick(l, b){ l = lvids(l); if(l.bks && l.bks[b]) return {s: l.bks[b].s, o: l.bks[b].o, sub: false}; if(l.ba && l.ba[b]) return {s: l.ba[b].s, o: l.ba[b].o, ln: l.ba[b].ln, far: l.ba[b].far, sub: true}; return null; }
  /*>SLIPLINK*/
  function subName(l, x){ if(l.gl){ var sd = l.gl.side; return l.m === 'Total' ? (sd === 'OVER' ? 'Over ' : 'Under ') + x.ln : sd + ' ' + (x.ln > 0 ? '+' : '') + x.ln; } return l.pl + (/^Under /.test(l.m) ? ' under ' + x.ln : ' ' + x.ln + '+'); }
  var TIERL = {plus: "Model's Best · plus-money edge", even: "Model's Best · even odds", td: "Model's Best · TD", safe: "Model's Best · short-priced"};
  var TIERT = {plus: '+150 or longer and the model is 5+ points over FanDuel\'s implied chance (passing yards, and TDs no longer than +600) - Weeks 6-16: 28% hit against a 25% price, +10% at a unit each (139 legs)', even: 'An over priced near even money where the model is 8+ pts over FanDuel - overs like this, Weeks 6-16: 52% hit against a 53% price (382 legs)', td: 'Anytime TD at +200 or shorter that the model rates at or above FanDuel\'s price, for a player with a real role - Weeks 6-16, before the role rule: 40% hit against a 40% price (86 legs, a small sample)', safe: 'Model 65%+ and at or above the price, priced longer than -200, none of our red flags - Weeks 6-16: 61% hit against a 67% price (841 legs)'};
  function tierChip(l){ return (l.tier ? '<span class="tierb t-' + l.tier + '" title="' + esc(TIERT[l.tier]) + '">' + TIERL[l.tier] + '</span>' : '')
    + (l.sp ? '<span class="tierb t-sp" title="A leg our house slip can be built from: priced -130 to -199, the model well over the price, none of our red flags. On trial since Week 11.">Sweep pool</span>' : ''); }
  function lnTxt(l){ return l.u ? 'under ' + l.ln : Math.round(l.ln) + '+'; }   // unders show FanDuel's main line ('under 74.5')
  function legName(l){ return l.pl + (isGL(l) || isTD(l) || l.m === 'First TD' ? '' : ' ' + lnTxt(l)); }
  function bookNote(ls){ var el = $('#bknote'); if(!el) return; var out = [];
    ['dk', 'hr'].forEach(function(b){ if(!ls.some(function(l){ return bookPick(l, b); })) return;
      var live = ls.filter(function(l){ return !over(l.g); }), miss = live.filter(function(l){ return !goes(l.g, b) || !bookPick(l, b); }), subs = live.filter(function(l){ var x = goes(l.g, b) && bookPick(l, b); return x && x.sub; });
      if(miss.length && miss.length < live.length) out.push(BN[b] + ' opens with ' + (live.length - miss.length) + ' of ' + live.length + ' legs. Add by hand there: ' + miss.map(legName).join(', ') + '.');   /* 12/23: was "so the slip can't be sent there as built" */
      if(subs.length) out.push('Send to ' + BN[b] + ' uses its nearest line where it doesn\'t post ours: ' + subs.map(function(l){ var x = bookPick(l, b); return subName(l, x) + ' (' + am(x.o) + ') for ' + (l.gl ? l.pl : lnTxt(l)) + (x.far ? ', a big change' : ''); }).join(', ') + '. The prices and model % on this slip are FanDuel\'s.'); });
    el.innerHTML = out.map(esc).join('<br>'); }
  var KEYIDX = {}; legs.forEach(function(l){ if(!(legKey(l) in KEYIDX)) KEYIDX[legKey(l)] = l.i; });
  // audit 11/10: a game total's key is not unique - "Over 40.5|Total|41" was the main total of three Week 10 games and an alternate total of
  // most of the others. The key alone resolved to the FIRST leg with that number, so a reload, coming back to the tab or loading a saved
  // slip silently swapped the leg to another game at another price (IND-MIA over 40.5 at -115 came back as NYG-WAS over 40.5 at -142), and
  // two games' totals with one number collapsed into one leg. The slip now also remembers which game each such key belongs to
  // (bs_slipg_w<W>: {key: [gid, ...]}, in slip order). Keys only one game uses are untouched and the key format does not change.
  var KEYG = {}; legs.forEach(function(l){ var k = legKey(l), m = KEYG[k] = KEYG[k] || {}; if(!(l.g in m)) m[l.g] = l.i; });
  var GKEY = 'bs_slipg_w' + D.week;
  function readG(){ try { var g = JSON.parse(localStorage.getItem(GKEY) || '{}'); return g && typeof g === 'object' && !Array.isArray(g) ? g : {}; } catch(e){ return {}; } }
  function resolveKeys(ks, gmap){   // keys -> leg indexes (null = not on this page), each key going to the game on record for it; with none on record, the first game as before
    var used = {}, seen = {};
    return ks.map(function(k){ var m = KEYG[k]; if(!m) return null;
      var want = (gmap && gmap[k]) || [], n = seen[k] = (seen[k] || 0) + 1, g = want[n - 1], i = null;
      if(g != null && m[g] != null && !used[m[g]]) i = m[g];
      else { var gs = Object.keys(m); for(var x = 0; x < gs.length; x++){ if(!used[m[gs[x]]]){ i = m[gs[x]]; break; } } }
      if(i != null) used[i] = 1; return i; });
  }
  function gmapOf(idxs){ var g = {}; idxs.forEach(function(i){ var l = legs[+i]; if(!l) return; var k = legKey(l); if(KEYG[k] && (Object.keys(KEYG[k]).length > 1 || l.m === 'Total')) (g[k] = g[k] || []).push(l.g); }); return g; }
  try {
    var ks = JSON.parse(localStorage.getItem(KEYS) || 'null');
    if(Array.isArray(ks)){ var ix0 = resolveKeys(ks, readG()); ks.forEach(function(k, n){ if(ix0[n] != null) sel[ix0[n]] = true; else extraKeys.push(k); }); }
    else { (JSON.parse(localStorage.getItem('bs_slip_w' + D.week) || '[]')).forEach(function(i){ if(legs[i]) sel[i] = true; }); }
  } catch(e){}
  // ?add=player|market|line (one or more): legs handed over from the home page / boards land in the slip, then the query is cleared so a reload does not re-add
  var ADDED = null;
  try {
    var adds = new URLSearchParams(location.search).getAll('add');
    if(adds.length){
      ADDED = {ok: [], late: [], missing: []};
      if(new URLSearchParams(location.search).get('new')) { Object.keys(sel).forEach(function(k){ delete sel[k]; }); extraKeys.length = 0; }   // owner 11/1: promo-swap links replace the slip
      // owner 11/5: inactive-alert swap links (?drop=Player&add=key) take the ruled-out player's legs off the open slip first
      new URLSearchParams(location.search).getAll('drop').forEach(function(nm){ var n = String(nm).toLowerCase(); Object.keys(sel).forEach(function(i){ if(legs[i] && String(legs[i].pl).toLowerCase() === n) delete sel[i]; });
        for(var x = extraKeys.length - 1; x >= 0; x--) if(String(extraKeys[x]).split('|')[0].toLowerCase() === n) extraKeys.splice(x, 1); });
      adds.forEach(function(k){ var at = String(k).split('@'); if(at.length === 2 && KEYG[at[0]] && KEYG[at[0]][at[1]] != null){ var ig = KEYG[at[0]][at[1]]; if(over(legs[ig].g)) ADDED.late.push(legs[ig]); else { sel[ig] = true; ADDED.ok.push(legs[ig]); } return; }   // 11/14: key@GAME picks a total in its own game
        if(at.length === 2) k = at[0];
        if(k in KEYIDX){ var i = KEYIDX[k]; if(over(legs[i].g)) ADDED.late.push(legs[i]); else { sel[i] = true; ADDED.ok.push(legs[i]); } } else ADDED.missing.push(k); });
      save(); history.replaceState(null, '', location.pathname + location.hash);
    }
  } catch(e){}
  var GROUPS = {}; legs.forEach(function(l){ var k = l.pl + '|' + l.m; (GROUPS[k] = GROUPS[k] || []).push(l); });
  Object.keys(GROUPS).forEach(function(k){ GROUPS[k].sort(function(a,b){ return a.ln - b.ln; }); });
  var pick = {};   // player|market -> index into its ladder (set by the fader); default = best edge
  function ladderOf(l){ return GROUPS[l.pl + '|' + l.m]; }
  /* owner 12/5 11:28 PM ("I should be able to change the spread with arrows"): a spread or a total has a ladder in the slip too - FanDuel's
     alternate lines for the same side of the same game, from the easiest line to the longest (a spread's most points first, an over's lowest
     total, an under's highest), so ‹ is always the safer line, as on a prop's ladder */
  var GLAD = {}; legs.forEach(function(l){ if(!l.gl || (l.m !== 'Spread' && l.m !== 'Total') || l.o == null) return; var k = '#' + l.g + '|' + l.m + '|' + l.gl.side; (GLAD[k] = GLAD[k] || []).push(l); });
  Object.keys(GLAD).forEach(function(k){ var g = GLAD[k], dn = g[0].m === 'Spread' || g[0].gl.side === 'UNDER'; g.sort(function(a, b){ return dn ? b.ln - a.ln : a.ln - b.ln; }); });
  function gladOf(l){ if(!l || !l.gl) return null; var g = GLAD['#' + l.g + '|' + l.m + '|' + l.gl.side]; return g && g.length > 1 && g.indexOf(l) >= 0 ? g : null; }
  function glNum(l){ var v = +l.ln; return l.m === 'Spread' ? (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) : String(v); }
  function glFader(l){ var g = gladOf(l); if(!g) return ''; var i = g.indexOf(l);
    return '<span class="lad sl" data-gli="' + l.i + '"><button type="button" data-d="-1" ' + (i<=0?'disabled':'') + ' aria-label="easier line">‹</button><b>' + esc(glNum(l)) + '</b><button type="button" data-d="1" ' + (i>=g.length-1?'disabled':'') + ' aria-label="longer line">›</button>' + ladRange(g.map(glNum), i) + '</span>'; }
  function glFade(i, d){ var l = legs[i]; if(!l || !sel[i]) return; var g = gladOf(l); if(!g) return; var j = Math.max(0, Math.min(g.length-1, g.indexOf(l) + d)); if(g[j] === l || sel[g[j].i]) return;
    delete sel[l.i]; sel[g[j].i] = true; renderList(); renderSlip(); }
  // Floor legs: the strategy that graded clean in week 6 - a primary role's line at 30-60% of the projection, -130 to -400, model not fading it, no role risk, no cold streak (Trending down / Usage falling). Ranked by probability, not edge.
  var FLOOR_MIN = {'Receiving Yards': 40, 'Receptions': 3, 'Rushing Yards': 50, 'Rush + Rec Yards': 60};
  // two-way backs: when a player's receiving projection is 20%+ of his rush+rec total, the combined line is the steadier floor (two volume
  // streams, lower variance per yard of projection), so his rushing-only floor legs step aside for the Rush + Rec leg when FanDuel offers one.
  var HAS_RR = {}; legs.forEach(function(l){ if(l.m === 'Rush + Rec Yards' && l.rr && l.rr.rec_share >= 0.2) HAS_RR[l.pl] = true; });
  function isFloor(l){ if(!(l.m in FLOOR_MIN) || l.alt || l.gl || l.proj == null || !(l.proj >= FLOOR_MIN[l.m])) return false; var d = l.ln / l.proj; if(!(d > 0.3 && d <= 0.6)) return false;
    if(l.o == null || l.o > -130 || l.o < -400) return false; if(l.p < l.bk - 0.05) return false; if(l.m === 'Rushing Yards' && l.pos === 'QB') return false;
    if(l.m === 'Rushing Yards' && HAS_RR[l.pl]) return false; if(l.m === 'Rush + Rec Yards' && !(l.rr && l.rr.rec_share >= 0.2)) return false;
    var w = l.w || ''; if(/Snap share slipping|Next man up|Fill-in|Rising:/.test(w)) return false;   /* 12/1: a cold stretch no longer rules a floor leg out (home.py is_floor) */ if((l.fh || []).some(function(f){ return f[0] === 'bad'; })) return false; return true; }
  function shown(k){ var g = GROUPS[k]; if(pick[k] != null) return g[pick[k]];
    if(st.floor){ var fp = g.filter(isFloor); if(!fp.length) return null; var hb = fp[0]; fp.forEach(function(x){ if(x.p > hb.p) hb = x; }); return hb; }
    if(g[0] && g[0].nm){ var bm = g[0]; g.forEach(function(x){ if(Math.abs(x.bk - 0.533) < Math.abs(bm.bk - 0.533)) bm = x; }); return bm; }   // 12/5: no model read - FanDuel's main line (about -114)
    var pool = st.clean ? g.filter(function(x){ return !x.w; }) : g; if(!pool.length) pool = g; var best = pool[0]; pool.forEach(function(x){ if(x.e > best.e) best = x; }); return best; }
  function fader(l, cls){
    var g = ladderOf(l); if(!g || g.length < 2 || isTD(l)) return '';
    var i = g.indexOf(l);
    return '<span class="lad ' + (cls||'') + '" data-k="' + esc(l.pl + '|' + l.m) + '" data-i="' + i + '"><button type="button" data-d="-1" ' + (i<=0?'disabled':'') + ' aria-label="easier line">‹</button><b>' + Math.round(l.ln) + '+</b><button type="button" data-d="1" ' + (i>=g.length-1?'disabled':'') + ' aria-label="longer line">›</button>' + ladRange(g.map(function(x){ return Math.round(x.ln) + '+'; }), i) + '</span>';
  }
  /* owner 12/17 ("Can this be a fader for spreads. All the dots is confusing."): the row of dots under a line is a slider now - drag it along
     the alternate lines (left safer, right pays more); the number shows while it moves and the leg changes on letting go */
  function ladRange(labs, i){ return '<span class="ladf"><input type="range" class="ladr" min="0" max="' + (labs.length - 1) + '" step="1" value="' + i + '" data-i="' + i + '" data-ls="' + esc(labs.join('\u0001')) + '" aria-label="Alt lines: slide to change the line" aria-valuetext="' + esc(labs[i] || '') + '"><span class="ladc"><i>‹ Safer</i><i>Alt lines</i><i>Pays more ›</i></span></span>'; }
  // owner 12/6 1:41 PM ("Sure let's try it and see how it works!"): "Ladder it" under a player prop's line fader in the slip opens the ladder
  // sheet (slipdrawer.py, window.bsLadder): the leg as two to four singles up FanDuel's alternate lines. Shown when the leg's lines are a real
  // step apart - the sheet's own rule (lgap there): a catch, a TD pass, 25 passing yards, else 10 yards or a fifth of the line, whichever is more.
  var LADGAP = {'Receptions': 1, 'Passing TDs': 1, 'Passing Yards': 25};
  function ladBtn(l){ if(isGL(l) || isTD(l) || l.m === 'First TD' || l.u || started(l.g)) return ''; var g = ladderOf(l); if(!g || g.length < 2) return '';
    var v = g.map(function(x){ return Math.round(x.ln); }), lo = Math.min.apply(null, v), hi = Math.max.apply(null, v);
    return hi - lo >= (LADGAP[l.m] || Math.max(10, 0.2 * lo)) - 1e-9 ? '<button type="button" class="bsldr" data-k="' + esc(legKey(l)) + '" aria-label="Ladder ' + esc(l.pl + ' ' + lms(l)) + '">🪜 Ladder it</button>' : ''; }
  /* owner 12/17 4:15 PM ("Need to be able to make this a first TD or multiple TDs or anytime on the betslip"): a TD leg in the slip carries a
     row of pills - Anytime, First, 2+, 3+ - for the same player's other TD bets in this game; a tap swaps the leg (price, model and the book
     links follow). The boards' slip and the pop-up betslip do the same (template.html, slipdrawer.py). */
  var TDSW = [['Anytime TD', 'Anytime'], ['First TD', 'First TD'], ['2+ TD', '2+ TDs'], ['3+ TD', '3+ TDs']], TDIX = null;
  function tdSibs(l){ if(!TDIX){ TDIX = {}; legs.forEach(function(x){ if(!isGL(x) && !x.u && TDSW.some(function(t){ return t[0] === x.m; })) (TDIX[x.pl + '|' + x.g] = TDIX[x.pl + '|' + x.g] || {})[x.m] = x; }); } return TDIX[l.pl + '|' + l.g] || {}; }
  function tdSw(l){ if(!l || isGL(l) || l.u || started(l.g) || !TDSW.some(function(t){ return t[0] === l.m; })) return ''; var sb = tdSibs(l);
    var opts = TDSW.map(function(t){ var x = t[0] === l.m ? l : sb[t[0]]; return x && x.o != null ? [x, t[1]] : null; }).filter(Boolean); if(opts.length < 2) return '';
    return '<span class="tdsw" role="group" aria-label="TD bet: tap to switch">' + opts.map(function(o){ var x = o[0], on = x === l;
      return '<button type="button" data-i="' + l.i + '" data-to="' + x.i + '" aria-pressed="' + on + '"' + (!on && sel[x.i] ? ' disabled title="Already on your slip"' : '') + '>' + esc(o[1]) + ' <i>' + am(x.o) + '</i></button>'; }).join('') + '</span>'; }
  function tdSwap(i, j){ if(i === j || !sel[i] || sel[j] || !legs[j]) return; delete sel[i]; sel[j] = true; renderList(); renderSlip(); }
  function fade(k, d, fromSlip){
    var g = GROUPS[k]; if(!g) return;
    var cur = shown(k); if(!cur) return; var i = Math.max(0, Math.min(g.length-1, g.indexOf(cur) + d)); if(g[i] === cur) return;
    pick[k] = i;
    var inSlip = g.filter(function(x){ return sel[x.i]; });
    if(inSlip.length || fromSlip){ inSlip.forEach(function(x){ delete sel[x.i]; }); sel[g[i].i] = true; }
    renderList(); renderSlip();
  }
  var st = { game: 'all', market: 'all', pos: 'all', odds: 'all', clean: false, best: true, floor: false, soft: false, green: false, tier: /[?&]best=1/.test(location.search), snaps: 0, q: '', sort: 'edge', limit: 80, view: 'games' };
  // projected snap share chip (projsnaps.py via build_boards.py): sn is a fraction or null (no 2026 snaps / game line), sn3 the last three played games newest first
  function snChip(l){ if(l.sn == null) return ''; var l3 = (l.sn3 || []).map(function(x){ return Math.round(x*100); }).join(' · ');
    return '<span class="snchip" title="Projected offensive snap share for this game; last three games newest first' + (l.snw ? '; ' + esc(l.snw) : '') + '">Snaps ~' + Math.round(l.sn*100) + '%' + (l3 ? '<small class="sn3"> (' + l3.replace(/ · /g, '<i>·</i>') + ')</small>' : '') + '</span>'; }
  var openG = {};   // game cards opened on the Games view
  var openPos = {};   // 11/25: position folders opened inside a game card, keyed game|team|position
  var MKF = null, MKTD = 'Anytime TD';   // 11/29: the market row - one market shown in every game (null = off); MKTD = which TD market
  var openL = {};   // 11/18: game cards whose price grid is open on a phone (the "Game lines" button; wide screens always show the grid)
  var openAlt = {}; // Alt game lines panel open per game
  function lum(h){ h = h.replace('#',''); var r = parseInt(h.substr(0,2),16)/255, g = parseInt(h.substr(2,2),16)/255, b = parseInt(h.substr(4,2),16)/255; return 0.2126*r + 0.7152*g + 0.0722*b; }
  /* owner 11/27: a game header reads away on the left, home on the right; a neutral site keeps the data's own order */
  /* 12/27: p = our own score (fa / fb), the board's big one; f = FanDuel's line written as a score (pa / pb), shown small and named */
  function sides(g){ var o = g.fa != null && g.fb != null, A = {t: g.a, c: g.ca, n: g.na, p: o ? g.fa : g.pa, f: o ? g.pa : null}, B = {t: g.b, c: g.cb, n: g.nb, p: o ? g.fb : g.pb, f: o ? g.pb : null}; return (g.home && g.away && !g.nt && g.home === g.a) ? {l: B, r: A} : {l: A, r: B}; }
  /* owner 11/27 ("Figure out where else we need to put the logos"): a small team logo in front of a player's name */
  function hmI(t){ return t && /^[A-Z]{2,3}$/.test(t) ? '<i class="hm" data-hm="' + t + '" role="img" aria-label="' + t + '"></i>' : ''; }
  var HMT = 'ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LA LAC LV MIA MIN NE NO NYG NYJ PHI PIT SEA SF TB TEN WAS'.split(' ');   /* the 32 team codes that have a logo (helmets.TEAMS) */
  /* 11/27 night (owner: "Hit chart on every leg"): a leg's last five games as five bars against its line, oldest first - the same log
     (D.gl) and the same hit rule as histBlock() below, so the strip and the leg's own history always agree. home.leg_h5() draws the
     same picture on the Today and Model's Best cards. */
  function h5(l){
    if(isGL(l) || l.m === 'First TD' || !l.sk) return '';
    var gs = (D.gl[l.pl] || (D.g5 || {})[l.pl] || []).filter(function(g){ return g[l.sk] != null; }).slice(0, 5).reverse(); if(gs.length < 2) return '';   // 12/11: D.g5 until the second file brings D.gl
    var td = isTD(l), need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : td ? 1 : +l.ln, line = l.u ? +l.ln : need;
    var won = function(v){ return l.u ? v < l.ln : v >= need; };
    var vals = gs.map(function(g){ return +g[l.sk] || 0; }), top = Math.max(Math.max.apply(null, vals), line) * 1.12 || 1, hits = vals.filter(won).length;
    var lab = l.u ? 'under ' + l.ln : td ? (need > 1 ? need + '+ TDs' : 'a TD') : Math.round(l.ln) + '+', verb = l.u ? 'stayed' : td ? 'scored' : 'cleared';
    /* 11/28 (said to the owner 11/27 as not done yet): each bar carries that game's opponent logo and a game against THIS week's opponent
       is ringed, as on the leg cards (home.leg_h5). No logo row when any of the five opponents is not one of the 32 codes. */
    var al = function(t){ return ({LAR: 'LA', WSH: 'WAS'})[t] || t || ''; }, opp = al(l.opp), ops = gs.map(function(g){ return al(g.opp); }), logos = ops.every(function(o){ return HMT.indexOf(o) >= 0; });
    return '<div class="h5' + (logos ? ' op' : '') + '" role="img" aria-label="' + esc(l.pl + ', last ' + vals.length + ' games, oldest first: ' + vals.map(function(v, i){ return Math.round(v) + (ops[i] ? ' vs ' + ops[i] : ''); }).join(', ') + '. ' + verb.charAt(0).toUpperCase() + verb.slice(1) + ' ' + lab + ' in ' + hits + ' of ' + vals.length + '.') + '"><div class="plot"><ol>' +
      vals.map(function(v, i){ return '<li class="' + (won(v) ? 'ov' : 'un') + (logos && ops[i] === opp ? ' same' : '') + '" title="Week ' + gs[i].w + (ops[i] ? ' vs ' + esc(ops[i]) : '') + ': ' + Math.round(v) + '"><span class="v">' + Math.round(v) + '</span><span class="b" style="height:' + Math.max(7, v / top * 100).toFixed(0) + '%"></span>' + (logos ? hmI(ops[i]) : '') + '</li>'; }).join('') +
      '</ol><i class="ln" style="bottom:calc(var(--lg, 0px) + var(--bh) * ' + (line / top).toFixed(4) + ')"></i></div><p><b>' + hits + ' of ' + vals.length + '</b>' + verb + ' ' + esc(lab) + '</p></div>';
  }
  function badge(t, col){ var p = col[0], s2 = col[1]; return '<span class="badge" data-hm="' + t + '" style="--p:' + p + ';--s:' + s2 + ';--ink:' + (lum(p) > 0.45 ? '#101820' : '#ffffff') + '">' + t + '</span>'; }
  var $ = function(s, r){ return (r||document).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r||document).querySelectorAll(s)); };
  function am(o){ return o > 0 ? '+' + o : '' + o; }
  // other books: DraftKings / Hard Rock price for the same rung, best price marked (FanDuel stays the reference everywhere else)
  function bookStrip(l){ if (!l.bks) return ''; var rows = [['FD', l.o]]; if (l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if (l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]); if (rows.length < 2) return '';
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; }); return '<small class="bks">' + rows.slice(1).map(function(r){ return '<span class="' + (r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' ' + am(r[1]) + '</span>'; }).join(' ') + (best[0] !== 'FD' ? ' <em>best ' + best[0] + '</em>' : '') + '</small>'; }
  // phone layout (owner 10/28): one line of prices - FD first, then DK / HR where they post the leg
  function booksLine(l){ var rows = [[l.src === 'cons' ? 'Mkt' : 'FD', l.o]]; if (l.bks && l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if (l.bks && l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]);
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; }); return rows.map(function(r){ return '<span class="' + (rows.length > 1 && r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' ' + am(r[1]) + '</span>'; }).join(' '); }
  /*SLIPLINK<*/
  function dkUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'dk'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return 'https://sportsbook.draftkings.com/?outcomes=' + ids.map(encodeURIComponent).join('+'); /* DraftKings joins betslip outcomes with '+' (each '#' as %23); a comma loaded only the first leg */ }
  // Hard Rock: the format of a real shared Hard Rock parlay (share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/<id>,<id>,...),
  // ids = the outcome ids The Odds API returns for hardrockbet (the same ids its per-leg links use)
  function hrUrl(ls){ var ids = ls.map(function(l){ var x = bookPick(l, 'hr'); return x && x.s; }).filter(Boolean); if (!ids.length || ids.length !== ls.length) return null; return ids.length > 1 ? 'hardrock://betslip/' + ids.join(',') : 'https://share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/' + ids[0]; /* owner-tested 10/21: the share link only carries one selection into the app; the hardrock:// scheme carries the whole parlay (needs the app installed) */ }
  /*>SLIPLINK*/
  function bookParlay(ls, k){ var d = 1, n = 0; ls.forEach(function(l){ var x = k === 'fd' ? {o: l.o} : bookPick(l, k); if (x && x.o != null){ d *= dec(x.o); n++; } }); return n === ls.length ? d : null; }
  function bookSubbed(ls, k){ return ls.some(function(l){ var x = bookPick(l, k); return x && x.sub; }); }
  /*SLIPMATH<*/   /* from here to the closing mark: the slip's price and chance, and nothing that touches the page. slipdrawer.slipmath_js() lifts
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
  /*>SLIPMATH*/
  function sgqSet(){ var inp = $('#sgq'), sg = $('#sgqSign'); if(!inp) return; var n = parseInt(String(inp.value).replace(/[^0-9]/g, ''), 10), neg = /^\s*[-\u2212]/.test(inp.value) || !!(sg && sg.getAttribute('data-s') === '-');
    if(!(n >= 100 && n <= 200000)){ inp.classList.add('bad'); inp.focus(); return; }
    var ls0 = slipLegs(), q0 = neg ? -n : n; delete SGQ[slipKey(ls0)]; _spK = null; var est0 = slipPrice(ls0).d;
    SGQ[slipKey(ls0)] = q0; _spK = null; sgqSend(ls0, q0, est0); renderSlip(); }
  /* owner 11/25 ("keep every FanDuel price you type as a data point"): a signed-in reader's typed price goes to the database with the
     slip's legs and FanDuel's leg prices (fd_quote_add, sql/fd_quotes.sql), where the weekly fit of the same-game discount reads it.
     Signed out, or the function not installed: nothing is sent and nothing on the page changes. One send per slip and price. */
  var SGQ_SENT = {};
  function sgqSend(ls, q, est){ try { var A = window.bsAccount, bl = bookLegs(ls), k = slipKey(ls) + '=' + q; if(!A || !A.user || !A.client || SGQ_SENT[k] || bl.length < 2 || bl.length > 12) return;
      var e = est >= 2 ? Math.round((est - 1) * 100) : Math.round(-100 / (est - 1));
      var legs = bl.map(function(l){ var o = {pl: l.pl, m: l.m, ln: l.ln, o: l.o, tm: l.tm, g: l.g, c: l.c || ''}; if(l.gl) o.gl = l.gl; if(l.u) o.u = 1; return o; });
      SGQ_SENT[k] = 1; window.__sgqLast = {week: D.week, fanduel: q, est: e, legs: legs};
      A.client.rpc('fd_quote_add', {p_week: D.week, p_fanduel: q, p_est: isFinite(e) ? e : null, p_src: 'typed', p_legs: legs}).then(function(){}, function(){}); } catch(e){} }
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return; var b = t.closest('#sgqSign');
    if(b){ var neg = b.getAttribute('data-s') !== '-'; b.setAttribute('data-s', neg ? '-' : '+'); b.textContent = neg ? '\u2212' : '+'; b.setAttribute('aria-label', neg ? 'Minus price - tap for plus' : 'Plus price - tap for minus'); return; }
    if(t.closest('#sgqGo')){ sgqSet(); return; }
    if(t.closest('#sgqClr')){ delete SGQ[slipKey(slipLegs())]; _spK = null; renderSlip(); } });
  document.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' && ev.target && ev.target.id === 'sgq'){ ev.preventDefault(); sgqSet(); } });
  function sgWhy(){ return (D.sgp && D.sgp.note) || 'FanDuel prices same-game legs together, so it pays less than the legs multiplied.'; }
  // ---- list ----
  function oddsOk(o){ if(st.odds==='all') return true; if(st.odds==='anchor') return o <= -200; if(st.odds==='mid') return o > -200 && o < 200; return o >= 200; }
  function filtered(){
    var q = st.q.trim().toLowerCase();
    var out = legs.filter(function(l){
      if(st.game !== 'all' && l.g !== st.game) return false;
      if(st.market !== 'all' && (st.market === 'UNDERS' ? !l.u : l.m !== st.market)) return false;
      if(st.tier && !l.tier && !l.sp && !sel[l.i]) return false;
      if(st.pos !== 'all' && l.pos !== st.pos) return false;
      if(!oddsOk(l.o)) return false;
      if(st.clean && l.w) return false;
      if(st.floor && !isFloor(l) && !sel[l.i]) return false;
      if(st.soft && !isSoft(l) && !sel[l.i]) return false;
      if(st.green && !isGreen(l) && !sel[l.i]) return false;
      if(st.snaps && !(l.sn != null && l.sn >= st.snaps) && !sel[l.i]) return false;   // null sn (no 2026 snaps, game lines) hides under any threshold
      if(l.gd.indexOf('CONFIRMED') === 0) return false;
      if(over(l.g) && !sel[l.i]) return false;
      if(q && (l.pl + ' ' + l.tm + ' ' + l.opp + ' ' + l.m).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    if(st.best){ out = out.filter(function(l){ return shown(l.pl + '|' + l.m) === l || sel[l.i]; }); }
    // sort by the ladder's best rung so a row does not jump around when you fade it
    var bestE = {}, bestP = {}; legs.forEach(function(l){ var k = l.pl + '|' + l.m; if(bestE[k] == null || l.e > bestE[k]) bestE[k] = l.e; if(bestP[k] == null || l.p > bestP[k]) bestP[k] = l.p; });
    var ke = function(l){ return l.nm ? -9 : st.best ? bestE[l.pl + '|' + l.m] : l.e; }, kp = function(l){ return l.nm ? -9 : st.best ? bestP[l.pl + '|' + l.m] : l.p; };   // 12/5: price-only legs sort last on edge and on model %
    out.sort(function(a,b){ if(st.sort==='edge') return ke(b) - ke(a) || b.e - a.e; if(st.sort==='model') return kp(b) - kp(a) || b.p - a.p; if(st.sort==='odds') return b.o - a.o; if(st.sort==='kick') return (games[a.g].sort+a.g).localeCompare(games[b.g].sort+b.g) || b.e - a.e; return 0; });
    return out;
  }
  // owner 10/26: 'soft matchup' = the opponent ranks top 12 in allowing this stat to this position both on the season and over the last 3 weeks (#1 allows the most)
  // owner 10/30: "green on both sides of offense and defense, or at least gray on offense and dark green on defense" - an OPT-IN filter.
  // Overs: off <= 10 and def <= 10, or off 11-21 and def <= 5 (rank 1 = produces / allows the most). Unders mirror it (red both sides).
  // Not a default gate: 2019-2026 nflverse shows green-both players go OVER an average-based projection ~8 pts less often than the rest
  // (regression - hot averages meet a matchup bump); Weeks 6-7 graded FanDuel legs lean the other way but not significantly (dev log 10/30).
  function isGreen(l){ var o = l.or && l.or[0], d = l.dr && l.dr[0]; if(o == null || d == null) return false;
    if(l.u) return (o >= 23 && d >= 23) || (o >= 12 && o <= 22 && d >= 28);
    return (o <= 10 && d <= 10) || (o >= 11 && o <= 21 && d <= 5); }
  function isSoft(l){ return !!(l.dr && l.dr[0] != null && l.dr[0] <= 12 && (l.dr[1] == null || l.dr[1] <= 12)); }
  function row(l){
    var ok = l.pl + '|' + l.m, cyc = cycleList(l), ci = 0;
    if(CYC[ok] != null){ var j = cyc.findIndex(function(x){ return x.i === CYC[ok]; }); if(j > 0){ l = cyc[j]; ci = j; } else delete CYC[ok]; }
    var g = games[l.g];
    return '<li class="lg' + (openPl[l.pl + '|' + l.m] ? ' open' : '') + '" data-i="' + l.i + '" data-orig="' + esc(ok) + '"><span class="pz">' + l.pos + '</span>' +
      '<span class="who"><b><a class="pname" href="/player/' + plSlug(l.pl) + '/" title="' + esc(l.pl) + ': lines at every book, hit rates, game log">' + esc(l.pl) + '</a>' + flagMark(l) + (l.gd ? ' <span class="gdo">' + esc(l.gd) + '</span>' : '') + '</b><span>' + l.tm + ' vs ' + l.opp + ' · ' + esc(g.kick) + '</span>' + ((l.dr && l.dr[0] != null) || (l.or && l.or[0] != null) ? '<span class="dprow">' + mupill(l) + '</span>' : '') + tierChip(l) + '</span>' +
      '<span class="mk">' + (cyc.length > 1 ? '<span class="pn cyc" role="button" tabindex="0" data-orig="' + esc(ok) + '" title="Next prop for ' + esc(l.pl) + ' (' + (ci + 1) + ' of ' + cyc.length + ')"><i class="car">›</i><small>' + (ci + 1) + '/' + cyc.length + '</small></span>' : '') + '<span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(l.ms) + l5(l) + '</span>' + (isTD(l) ? '' : isGL(l) ? '<small class="glsrc">' + (l.src === 'fd' ? 'FanDuel' : 'consensus') + '</small>' : (ladderOf(l).length > 1 && st.best ? ' ' + fader(l) : ' ' + lnTxt(l))) + ((l.dr && l.dr[0] != null) || (l.or && l.or[0] != null) ? '<span class="dprow m">' + mupill(l) + '</span>' : '') + '<small class="d">' + (l.src === 'cons' ? 'Mkt ' : 'FD ') + am(l.o) + (l.proj != null && l.m !== 'Anytime TD' && l.m !== 'Longest Reception' ? ' · proj ' + l.proj : '') + '</small>' + bookStrip(l) + '<small class="bkl m">' + booksLine(l) + '</small>' + (l.nm ? '<small class="mp">No model read · book ' + pc(l.bk) + '</small></span>' : '<small class="mp">Model ' + pc(l.p) + ' · book ' + pc(l.bk) + (l.proj != null && l.m !== 'Anytime TD' && l.m !== 'Longest Reception' ? ' · proj ' + l.proj : '') + ' · <b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + ' edge</b></small></span>') +
      '<span class="nums bk"><b>' + (l.nm ? '—' : pc(l.p)) + '</b><small>book ' + pc(l.bk) + '</small>' + trk(l) + scChip(l) + omChip(l) + sdChip(l) + '<span class="bar"><i style="width:' + Math.round((l.nm ? 0 : l.p)*100) + '%"></i><em style="left:' + Math.round(l.bk*100) + '%"></em></span></span>' +
      (l.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + '</b><small class="edgel" title="What is edge?">edge</small></span>') +
      (over(l.g) && !sel[l.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[l.i] ? 'in' : '') + '">' + (sel[l.i] ? 'In slip' : '+ Add') + '</button>') + whyBlock(l) + histBlock(l) + altsBlock(l) + '</li>';
  }
  var openPl = {};   // player names whose "other markets" strip is open
  var openHist = {}; // player|market keys whose last-games panel is open
  function rankColor(r){ var t = (r-1)/31, h, l; if(t < 0.5){ h = 140 - 95*(t/0.5); l = 0.30 + 0.08*(t/0.5); } else { h = 45 - 45*((t-0.5)/0.5); l = 0.38 - 0.10*((t-0.5)/0.5); } return 'hsl(' + Math.round(h) + ' 62% ' + Math.round(l*100) + '%)'; }
  // owner 10/29: "when I say matchup, show the literal matchup - offense ranking vs defensive ranking". One pill, two halves:
  // left = his team's offense rank in this stat (1 = produces the most), right = the opponent's defense rank (1 = allows the most). Green = good for the over on both sides.
  function mupill(l, lab){
    var o = l.or && l.or[0] != null ? l.or[0] : null, d = l.dr && l.dr[0] != null ? l.dr[0] : null; if(o == null && d == null) return '';
    var t = (o != null ? esc(l.tm) + ' offense #' + o + (l.or[1] ? ' (last 3 weeks #' + l.or[1] + ')' : '') + ' in this stat, 1 = produces the most' : '') + (o != null && d != null ? ' | ' : '') +
            (d != null ? esc(l.opp) + ' defense #' + d + (l.dr[1] ? ' (last 3 weeks #' + l.dr[1] + ')' : '') + ', 1 = allows the most' : '');
    return '<span class="mup" title="' + t + '">' + (lab ? '<em>' + lab + '</em>' : '') + (o != null ? '<i style="background:' + rankColor(o) + '">' + esc(l.tm) + ' #' + o + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(l.tm) + '</i>') + '<b>vs</b>' + (d != null ? '<i style="background:' + rankColor(d) + '">' + esc(l.opp) + ' #' + d + '</i>' : '<i style="background:var(--line);color:var(--ink)">' + esc(l.opp) + '</i>') + '</span>';
  }
  // advanced: every stat for his position, offense rank and defense rank side by side (season and last 3)
  var POSCOLS = {QB: ['QB Pass Yds', 'QB Pass TD', 'QB Rush Yds', 'QB Rush TD'], RB: ['RB Rush Yds', 'RB Rush TD', 'RB Rec Yds', 'RB Receptions', 'RB Rec TD'],
                 WR: ['WR Rec Yds', 'WR Receptions', 'WR Rec TD'], TE: ['TE Rec Yds', 'TE Receptions', 'TE Rec TD']};
  function rkCell(r){ return r == null ? '<td>—</td>' : '<td><span class="rkc" style="background:' + rankColor(r) + '">' + r + '</span></td>'; }
  function mbsTable(l){
    var R = D.rk || {}, cs = POSCOLS[l.pos]; if(!cs || !R.cols || !R.cols.length) return '';
    var oi = function(c){ return R.cols.indexOf(c); }, di = function(c){ return (R.dcols || []).indexOf(c); };
    var get = function(tab, t, i){ var a = tab && tab[t]; return a && i >= 0 && a[i] != null ? a[i] : null; };
    var rows = cs.map(function(c){ var lab = c.replace(/^(QB|RB|WR|TE) /, '').toLowerCase();
      return '<tr' + (c === l.rc ? ' class="cur"' : '') + '><th>' + esc(lab) + '</th>' + rkCell(get(R.off, l.tm, oi(c))) + rkCell(get(R.off3, l.tm, oi(c))) + rkCell(get(R.def, l.opp, di(c))) + rkCell(get(R.def3, l.opp, di(c))) + '</tr>'; }).join('');
    return '<b class="t" style="margin-top:8px">Matchup by stat · ' + esc(l.tm) + ' ' + l.pos + 's on offense vs ' + esc(l.opp) + ' defense vs ' + l.pos + 's</b>' +
      '<table class="mbs"><thead><tr><th></th><th>' + esc(l.tm) + ' off</th><th>L3</th><th>' + esc(l.opp) + ' def</th><th>L3</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<span class="sum">Offense: #1 = the ' + esc(l.tm) + ' ' + l.pos + ' group produces the most of this per game. Defense: #1 = ' + esc(l.opp) + ' allows the most of it to ' + l.pos + 's. Green on both sides is the over-friendly spot. L3 = last 3 weeks.</span>';
  }
  function opill(l){   // owner 10/29: the player's own offense rank in the same stat (1 = produces the most), always beside the defense pill
    if(!l.or || l.or[0] == null) return '';
    var r = l.or[0], r3 = l.or[1];
    return '<span class="dpill opill" style="background:' + rankColor(r) + '" title="' + esc(l.tm) + ' offense rank in this stat for ' + esc(l.pos) + 's: #1 produces the most, #32 the least (season' + (r3 ? ', last 3 weeks' : '') + ')">' + esc(l.tm) + ' off #' + r + (r3 ? '<small>L3 #' + r3 + '</small>' : '') + '</span>';
  }
  function dpill(l){
    if(!l.dr || l.dr[0] == null) return '';
    var r = l.dr[0], r3 = l.dr[1];
    return '<span class="dpill" style="background:' + rankColor(r) + '" title="' + esc(l.opp) + ' defense rank vs this stat: #1 allows the most, #32 the least (season' + (r3 ? ', last 3 weeks' : '') + ')">vs ' + esc(l.opp) + ' #' + r + (r3 ? '<small>L3 #' + r3 + '</small>' : '') + '</span>';
  }
  function l5(l){
    var gs = (D.gl[l.pl] || []).slice(0, 5); if(!gs.length) return '';
    var need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : isTD(l) ? 1 : l.ln;
    var won = function(v){ return l.u ? v < l.ln : v >= need; };   // unders: stayed under the line
    var dots = gs.map(function(g){ var v = g[l.sk]; return '<i class="' + (v == null ? '' : (won(v) ? 'ok' : 'no')) + '"></i>'; }).join('');
    var hit = gs.filter(function(g){ return g[l.sk] != null && won(g[l.sk]); }).length;
    if(l.m === 'First TD') return '';   // no real first-TD history per game in the feed; the anytime TD row already shows his TD games
    return '<span class="l5" title="last ' + gs.length + ' games vs this line, newest first"> ' + dots + '<small>' + hit + '/' + gs.length + '</small></span>';
  }
  // alpha plan step 6 (owner 11/16): a leg's details lead with a picture - his last games (up to ten, oldest to newest) against THIS
  // leg's line. Same drawing as the player page (build_players.last10_block): colour plus a tick or a dash, the value over each bar.
  function l10(l, gs, need, won){
    var a = gs.filter(function(g){ return g[l.sk] != null; }).slice(0, 10).reverse(); if(a.length < 2 || l.m === 'First TD') return '';
    var td = isTD(l), vals = a.map(function(g){ return +g[l.sk] || 0; }), line = l.u ? +l.ln : +need, top = Math.max(Math.max.apply(null, vals), line) * 1.12 || 1;
    var hits = vals.filter(won).length, lab = l.u ? 'under ' + l.ln : td ? (need > 1 ? need + '+ TDs' : 'a TD') : Math.round(l.ln) + '+';
    return '<div class="l10b" role="img" aria-label="' + esc(l.pl + ' ' + l.ms + ', last ' + vals.length + ' games, oldest first: ' + vals.map(function(v){ return td ? v : Math.round(v); }).join(', ') + '. ' + (l.u ? 'Stayed ' : td ? 'Scored ' : 'Cleared ') + lab + ' in ' + hits + ' of ' + vals.length + '.') + '"><ol>' +
      a.map(function(g, i){ var v = vals[i], ok = won(v); return '<li class="' + (ok ? 'ov' : 'un') + '" title="Week ' + g.w + (g.opp ? ' vs ' + esc(g.opp) : '') + ': ' + (td ? v : Math.round(v)) + '"><span class="v">' + (td ? v : Math.round(v)) + '</span><span class="b" style="height:' + Math.max(2, v / top * 100).toFixed(1) + '%"></span><span class="k">' + (ok ? '\u2713' : '\u2013') + '</span><span class="o">' + esc(g.opp || '') + '</span></li>'; }).join('') +
      '</ol><span class="ln" style="bottom:calc(30px + (100% - 46px) * ' + (line / top).toFixed(4) + ')"><i>' + esc(lab) + '</i></span></div>';
  }
  function histBlock(l){
    var k = l.pl + '|' + l.m; if(!openHist[k] || isGL(l)) return '';
    var gs = D.gl[l.pl] || []; var need = l.m === '2+ TD' ? 2 : l.m === '3+ TD' ? 3 : isTD(l) ? 1 : l.ln;
    var vals = gs.map(function(g){ return g[l.sk]; });
    var shownG = gs.slice(0, 5);
    var wonH = function(v){ return v != null && (l.u ? v < l.ln : v >= need); };   // unders: stayed under the line
    var items = shownG.map(function(g){ var v = g[l.sk]; var ok = wonH(v); return '<span class="gm"><i class="' + (ok ? 'ok' : '') + '"></i>Wk ' + g.w + ' <small>' + esc(g.opp || '') + '</small> <b>' + (v == null ? '—' : (isTD(l) ? (v >= 1 ? 'TD' : 'no TD') : Math.round(v))) + '</b></span>'; }).join('');
    var l3 = gs.slice(0, 3).filter(function(g){ return g[l.sk] != null; }), l3hit = l3.filter(function(g){ return wonH(g[l.sk]); }).length;
    var all = gs.filter(function(g){ return g[l.sk] != null; }), allhit = all.filter(function(g){ return wonH(g[l.sk]); }).length;
    var lowms = lms(l);
    var line = l.u ? 'under ' + l.ln + ' ' + lowms : l.m === '2+ TD' || l.m === '3+ TD' ? 'scored ' + need + '+ TDs' : isTD(l) ? 'scored a TD' : Math.round(l.ln) + '+ ' + lowms;
    var chart = l10(l, gs, need, wonH);   // the picture replaces the five-game text row when there are two or more games to draw
    var body = gs.length ? (chart || items) + '<span class="sum"><b>' + l3hit + '</b> of his last ' + l3.length + (l.u ? ' stayed ' : isTD(l) ? ' ' : ' cleared ') + esc(line) + ' · <b>' + allhit + ' of ' + all.length + '</b> ' + (l.n != null && l.n > all.length ? 'of his last ' + all.length : 'this season') + (l.avg != null && l.m !== 'Anytime TD' ? ' · season avg ' + l.avg : '') + (l.proj != null && l.m !== 'Anytime TD' ? ' · model proj ' + l.proj : '') + '</span>' : '<span class="sum">No game log yet this season for ' + esc(l.pl) + '.</span>';
    var dgs = ((D.def[l.opp] || {})[l.pos] || {})[l.sk] || []; var lgavg = (D.lg[l.pos] || {})[l.sk];
    var posLabel = l.pos + 's', unit = isTD(l) ? 'TDs' : lowms;
    var cleared = function(g){ var c = (g.pl || []).some(function(x){ return x[1] >= need; }) || (g.topv != null && g.topv >= need); return l.u ? !c : c; };   // unders: nobody cleared the line
    var dItems = dgs.slice(0, 5).map(function(g){ var ok = cleared(g); var who = (g.pl || []).filter(function(x){ return x[1] >= need; });
      var detail = l.sk === 'td' ? '' : (who.length ? ' <small>(' + who.map(function(x){ return esc(x[0]) + ' ' + Math.round(x[1]); }).join(', ') + ')</small>' : (g.top ? ' <small>(best ' + esc(g.top.split(' ').slice(-1)[0]) + ' ' + Math.round(g.topv) + ')</small>' : ''));
      return '<span class="gm"><i class="' + (ok ? 'ok' : 'no') + '"></i>Wk ' + g.w + ' <small>vs ' + esc(g.vs) + '</small> <b>' + (l.sk === 'td' ? g.tot : Math.round(g.tot)) + '</b>' + detail + '</span>'; }).join('');
    var nHit = dgs.filter(cleared).length, n3 = dgs.slice(0, 3).filter(cleared).length, n3tot = Math.min(3, dgs.length);
    var dAvg = dgs.length ? dgs.reduce(function(a,g){ return a + g.tot; }, 0) / dgs.length : null;
    var lineTxt = l.u ? 'stayed under ' + l.ln + ' ' + esc(unit) : l.sk === 'td' ? (need > 1 ? 'scored ' + need + '+ TDs' : 'scored') : 'cleared ' + Math.round(l.ln) + '+ ' + esc(unit);
    var defBody = dgs.length ? dItems + '<span class="sum">A ' + l.pos + ' has ' + lineTxt + ' against ' + esc(l.opp) + ' in <b>' + nHit + ' of ' + dgs.length + '</b> games this season (<b>' + n3 + ' of ' + n3tot + '</b> of the last ' + n3tot + '). Green = someone at the position hit this line that week; names in parentheses are who did it. ' + esc(l.opp) + ' allows ' + (l.sk === 'td' || l.sk === 'ptd' || l.sk === 'int' ? dAvg.toFixed(1) : Math.round(dAvg)) + ' ' + esc(unit) + ' per game to ' + posLabel + '.</span>' : '<span class="sum">No defensive game log for ' + esc(l.opp) + ' yet.</span>';
    return '<div class="hist"><b class="t">Recent games · ' + esc(l.ms) + ' ' + (isTD(l) ? '' : lnTxt(l)) + '</b>' + body + (snChip(l) ? '<div class="snrow">' + snChip(l) + '</div>' : '') +
      '<b class="t" style="margin-top:8px">' + esc(l.opp) + ' defense vs ' + posLabel + ' · ' + esc(unit) + ' allowed (total, who cleared ' + (l.sk === 'td' ? 'a TD' : lnTxt(l)) + ')' + (l.dr && l.dr[0] != null ? ' ' + dpill(l) : '') + '</b>' + defBody + mbsTable(l) + '</div>';
  }
  // the player's other markets (one rung each, fixed market order) - the "scroll through props" arrow and the old dropdown both use it
  function otherMarkets(l){
    var seen = {}; seen[l.m] = true; var rows = [];
    if(isGL(l)){ rows = legs.filter(function(x){ return isGL(x) && !x.alt && x.g === l.g && x.i !== l.i; }); rows.sort(function(a,b){ return b.e - a.e; }); return rows; }
    Object.keys(GROUPS).forEach(function(k){ var g = GROUPS[k]; if(g[0].pl !== l.pl || seen[g[0].m]) return; seen[g[0].m] = true;
      if(g[0].gd.indexOf('CONFIRMED') === 0) return;
      var x = shown(k); if(!x) return; if(st.clean && x.w && !sel[x.i]){ var c = g.filter(function(y){ return !y.w; }); if(c.length){ var b = c[0]; c.forEach(function(y){ if(y.e > b.e) b = y; }); x = b; } }
      rows.push(x); });
    var MO = l.pos === 'QB' ? ['Anytime TD', 'Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'First TD']
           : l.pos === 'RB' ? ['Anytime TD', 'Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards', 'First TD']
           : ['Anytime TD', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Passing Yards', 'First TD'];
    rows.sort(function(a,b){ var ia = MO.indexOf(a.m), ib = MO.indexOf(b.m); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
    return rows;
  }
  // owner 10/28: the arrow scrolls through the player's props in place - the row swaps to his next market (dots, matchup rank,
  // prices, model %, edge all follow). CYC[origin key] = index of the leg currently shown in that row.
  var CYC = {};
  function cycleList(o){ return [o].concat(otherMarkets(o)); }
  function altsBlock(l){
    if(!openPl[l.pl + '|' + l.m]) return '';
    var seen = {}; seen[l.m] = true; var rows = [];
    if(isGL(l)){ rows = legs.filter(function(x){ return isGL(x) && !x.alt && x.g === l.g && x.i !== l.i; }); rows.sort(function(a,b){ return b.e - a.e; });
      return '<div class="alts">' + rows.map(function(x){ return '<div class="ar" data-i="' + x.i + '"><span class="mk">' + esc(x.ms) + ' ' + esc(x.pl) + '<small>' + (x.src === 'cons' ? 'Mkt ' : 'FD ') + am(x.o) + (x.nm ? ' · no model read' : ' · model ' + pc(x.p)) + ' · book ' + pc(x.bk) + '</small></span>' + (x.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (x.e >= 0 ? 'up' : 'dn') + '">' + (x.e >= 0 ? '+' : '') + (x.e*100).toFixed(1) + '</b><small class="edgel">edge</small></span>') + (over(x.g) && !sel[x.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[x.i] ? 'in' : '') + '">' + (sel[x.i] ? 'In slip' : '+ Add') + '</button>') + '</div>'; }).join('') + '</div>'; }
    Object.keys(GROUPS).forEach(function(k){ var g = GROUPS[k]; if(g[0].pl !== l.pl || seen[g[0].m]) return; seen[g[0].m] = true;
      if(g[0].gd.indexOf('CONFIRMED') === 0) return;
      var x = shown(k); if(!x) return; if(st.clean && x.w && !sel[x.i]){ var c = g.filter(function(y){ return !y.w; }); if(c.length){ var b = c[0]; c.forEach(function(y){ if(y.e > b.e) b = y; }); x = b; } }
      rows.push(x); });
    // fixed market order per position (not by edge): the headline leg is Anytime TD; then QB pass yds, rush yds; RB rush yds, rec yds,
    // receptions, longest rec; WR/TE rec yds, receptions, longest rec; First TD last
    var MO = l.pos === 'QB' ? ['Anytime TD', 'Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'First TD']
           : l.pos === 'RB' ? ['Anytime TD', 'Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards', 'First TD']
           : ['Anytime TD', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Passing Yards', 'First TD'];
    rows.sort(function(a,b){ var ia = MO.indexOf(a.m), ib = MO.indexOf(b.m); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); });
    var snrow = snChip(l) ? '<div class="snrow">' + snChip(l) + '</div>' : '';
    if(!rows.length) return '<div class="alts">' + snrow + '<div class="none">No other FanDuel markets for ' + esc(l.pl) + ' this week.</div></div>';
    return '<div class="alts">' + snrow + rows.map(function(x){
      return '<div class="ar" data-i="' + x.i + '"><span class="mk"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(x.ms) + l5(x) + '</span>' + (isTD(x) ? '' : isGL(x) ? ' ' + esc(x.pl) : (ladderOf(x).length > 1 ? ' ' + fader(x) : ' ' + lnTxt(x))) + '<small>' + (x.src === 'cons' ? 'Mkt ' : 'FD ') + am(x.o) + (x.proj != null && x.m !== 'Anytime TD' ? ' · proj ' + x.proj : '') + (x.nm ? ' · no model read' : ' · model ' + pc(x.p) + trk(x)) + ' · book ' + pc(x.bk) + '</small>' + dpill(x) + flagMark(x) + '</span>' +
        (x.nm ? '<span class="nums nmr"><b class="e">—</b><small class="edgel">no read</small></span>' : '<span class="nums"><b class="e ' + (x.e >= 0 ? 'up' : 'dn') + '">' + (x.e >= 0 ? '+' : '') + (x.e*100).toFixed(1) + '</b><small class="edgel" title="What is edge?">edge</small></span>') +
        (over(x.g) && !sel[x.i] ? '<button type="button" class="lockd" disabled>Started</button>' : '<button type="button" class="' + (sel[x.i] ? 'in' : '') + '">' + (sel[x.i] ? 'In slip' : '+ Add') + '</button>') + whyBlock(x) + histBlock(x) + '</div>';
    }).join('') + '</div>';
  }
  function zoneTag(l){ if(!l.z || l.z[0] === 'n' || l.z[3] === 0) return ''; var g = l.z[0] === 'g'; return '<span class="zn ' + (g ? 'g' : 'r') + '" title="' + (g ? 'Proven zone' : 'Losing zone') + ': model edges in this market at this price have returned ' + (l.z[1] >= 0 ? '+' : '') + Math.round(l.z[1] * 100) + '% (shrunk) over ' + l.z[2] + ' graded legs">' + (g ? '✓ proven zone' : '✗ losing zone') + '</span>'; }
  function trk(l){ return (l.br ? '<span class="zn b" title="Best rung on this ladder: the highest expected return per unit at the model\'s shown chance">★ best rung +' + Math.round(l.br * 100) + '% EV</span>' : '') + zoneTag(l) + trk0(l); }
  function trk0(l){ var m = String(l.m || '').replace(/^Under /, ''); if(/^Under /.test(l.m || '')) return ''; var r = ((D.rec || {})[m] || {})[String(Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)))];
    return r && r[1] >= 40 ? '<span class="trk" title="Graded Weeks 6+: legs in this market the site showed at ' + Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)) + '-' + (Math.min(80, Math.max(10, Math.floor(l.p * 10) * 10)) + 10) + '% hit ' + Math.round(r[0] / r[1] * 100) + '% (' + r[1] + ' legs)">hit ' + Math.round(r[0] / r[1] * 100) + '% of ' + r[1] + '</span>' : ''; }
  function flagMark(l){
    var fl = l.fl || [];
    if(l.w) return ' <span class="wf" role="button" tabindex="0" aria-label="flags on this leg" title="Risk flags - tap to read">!</span>';
    if(fl.some(function(f){ return f[0] === 'good'; })) return ' <span class="wf ok" role="button" tabindex="0" aria-label="flags on this leg" title="Good flags - tap to read">✓</span>';
    if(fl.length) return ' <span class="wf nt" role="button" tabindex="0" aria-label="flags on this leg" title="Notes - tap to read">i</span>';
    return '';
  }
  function whyBlock(l){
    var fl = l.fl || [];
    if(!fl.length) return '';
    var nb = fl.filter(function(f){ return f[0] === 'bad'; }).length, ng = fl.filter(function(f){ return f[0] === 'good'; }).length;
    var items = fl.map(function(f){ return '<li class="' + f[0] + '"><b>' + esc(f[1]) + '</b> ' + esc(f[2]) + '</li>'; }).join('');
    return '<div class="why" hidden><b>Flags on this leg <small>' + nb + ' risk · ' + ng + ' plus · this season only</small></b><ul>' + items + '</ul></div>';
  }
  function toggleWhy(el){ var li = el.closest('li'); var w = li && li.querySelector('.why'); if(w) w.hidden = !w.hidden; }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  // ---- Games view: one scorecard per game; open it for every player in the game (his anytime-TD leg, or his best leg when FanDuel has no TD price) ----
  function gameLegs(gid){
    // one row per player: the Anytime TD leg if he has one, else his best-edge leg; honours the clean filter and skips confirmed-out players
    var byPl = {};
    legs.forEach(function(l){ if(l.g !== gid || l.gd.indexOf('CONFIRMED') === 0 || l.m === 'First TD' || isGL(l)) return; (byPl[l.pl] = byPl[l.pl] || []).push(l); });
    return Object.keys(byPl).map(function(pl){ var ls = byPl[pl]; var td = ls.filter(function(l){ return l.m === 'Anytime TD'; })[0];
      if(!td){ var pos = ls[0].pos, order = pos === 'QB' ? ['Passing Yards', 'Rushing Yards'] : pos === 'RB' ? ['Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception'] : ['Receiving Yards', 'Receptions', 'Longest Reception'];
        order.some(function(m){ var c = ls.filter(function(l){ return l.m === m; }); if(!c.length) return false; td = c[0]; c.forEach(function(l){ if(l.e > td.e) td = l; }); return true; });
        if(!td){ ls.forEach(function(l){ if(!td || l.e > td.e) td = l; }); } }
      return td; }).filter(Boolean);
  }
  // FanDuel-style game lines on the scorecard: one row per team, Spread | Moneyline | Total; tap a cell to add it to the slip
  function glGrid(g, off){
    var gls = legs.filter(function(l){ return isGL(l) && l.g === g.gid; }); if(!gls.length) return '';
    function cell(l, top){
      if(!l) return '<span class="glb none">—</span>';
      var e = l.e*100, cls = 'glb' + (sel[l.i] ? ' in' : '') + (l.w ? ' flag' : '');
      var tip = l.pl + ' · ' + (l.src === 'fd' ? 'FanDuel ' : 'market ') + am(l.o) + (l.nm ? ' · no model read · book ' + pc(l.bk) : ' · model ' + pc(l.p) + ' vs book ' + pc(l.bk)) + (l.w ? ' · ' + l.w : '');
      return '<button type="button" class="' + cls + '" data-i="' + l.i + '" title="' + esc(tip) + '"' + (off && !sel[l.i] ? ' disabled' : '') + '>' + (top ? '<small>' + top + '</small>' : '') +
        '<b>' + am(l.o) + '</b><i class="' + (e >= 0 ? 'up' : 'dn') + '">' + (l.w ? '⚠ ' : '') + (e >= 0 ? '+' : '') + e.toFixed(1) + '</i></button>';
    }
    function find(m, side){ return gls.filter(function(l){ return !l.alt && l.m === m && (m === 'Total' ? l.gl.side === side : l.tm === side); })[0]; }
    var alts = gls.filter(function(l){ return l.alt; });
    function altPanel(){
      if(!alts.length) return '';
      var btn = '<button type="button" class="altbtn' + (openAlt[g.gid] ? ' on' : '') + '" data-g="' + g.gid + '">Alt game lines <small>' + alts.length + ' FanDuel alternates</small><i class="car">' + (openAlt[g.gid] ? '▴' : '▾') + '</i></button>';
      if(!openAlt[g.gid]) return btn;
      var byLn = function(x, y){ return x.ln - y.ln; };
      var ha = sides(g), tA = ha.l.t, tB = ha.r.t;      /* left and right as the header has them */
      var spA = alts.filter(function(l){ return l.m === 'Spread' && l.tm === tA; }).sort(byLn), spB = alts.filter(function(l){ return l.m === 'Spread' && l.tm === tB; }).sort(byLn);
      var pts = []; alts.forEach(function(l){ if(l.m === 'Total' && pts.indexOf(l.ln) < 0) pts.push(l.ln); }); pts.sort(function(x, y){ return x - y; });
      var tot = pts.map(function(pt){ var o = alts.filter(function(l){ return l.m === 'Total' && l.gl.side === 'OVER' && l.ln === pt; })[0], u = alts.filter(function(l){ return l.m === 'Total' && l.gl.side === 'UNDER' && l.ln === pt; })[0];
        return '<div class="altpair">' + cell(o, o ? 'O ' + pt : '') + cell(u, u ? 'U ' + pt : '') + '</div>'; }).join('');
      var col = function(ls, t){ return '<div class="altcol"><h4>' + esc(t) + ' alt spreads</h4>' + (ls.map(function(l){ return cell(l, (l.ln > 0 ? '+' : '') + l.ln); }).join('') || '<span class="glnote">none</span>') + '</div>'; };
      return btn + '<div class="altpanel">' + col(spA, tA) + '<div class="altcol mid"><h4>Alt totals</h4>' + (tot || '<span class="glnote">none</span>') + '</div>' + col(spB, tB) + '</div>';
    }
    var side = function(t, lr){ var sp = find('Spread', t), ml = find('Moneyline', t);
      return '<div class="glside ' + lr + '">' + cell(ml, 'ML') + cell(sp, sp ? (sp.ln > 0 ? '+' : '') + sp.ln : 'Spread') + '</div>'; };
    var ov = find('Total', 'OVER'), un = find('Total', 'UNDER');
    var anyCons = gls.some(function(l){ return l.src === 'cons'; });
    // owner 12/2 8:46 PM ("Game lines need to be on opposite side so they're under the correct logo"): the header puts the away team
    // on the left (sides()), and this grid put g.a there whichever team that was - so a home g.a had its prices under the other
    // logo. The grid, the alternates and the two player lists now take their left and right from sides(), as the header does.
    var hs = sides(g);
    return '<div class="glgrid">' + side(hs.l.t, 'l') +
      '<div class="glmid">' + cell(ov, ov ? 'O ' + ov.ln : 'Over') + cell(un, un ? 'U ' + un.ln : 'Under') + '</div>' + side(hs.r.t, 'r') +
      '<span class="glnote">' + (anyCons ? 'market-average prices (FanDuel\'s game lines are not posted yet) · ' : '') + 'bottom number = model edge vs the price (%)</span>' + altPanel() + '</div>';
  }
  var GLK = window.__BSG || {};   /* {tr: {game: streak legs}, pv: {game: 1}} */
  // 12/3: a tap that opens or shuts part of ONE game card (its player legs, its game lines, its alternate lines) redraws that card alone.
  // The whole list used to be redrawn: 14 cards, about 1,700 elements once a game is open; on a phone-speed processor (CPU 4x) the tap
  // took 360 ms to paint, most of it laying out and restyling cards that had not changed. gOne is renderGames's own card writer, so a
  // card drawn alone is the same markup as in a full draw; anything unusual (the market row on, the card not on the page, a card that
  // came back as something else) falls back to the full draw.
  var gOne = null;
  function renderGame(gid){
    var el = document.getElementById('g-' + gid), wrap = $('#games');
    if(!gOne || !el || !wrap || !wrap.contains(el) || MKF){ renderGames(); return; }
    var t = document.createElement('div'); t.innerHTML = gOne(gid); var nu = t.firstElementChild;
    if(!nu || nu.id !== 'g-' + gid || t.children.length !== 1){ renderGames(); return; }
    el.parentNode.replaceChild(nu, el); chipState();
  }
  function renderGames(){
    var wrap = $('#games'); if(!wrap) return;
    var posOrd = {QB:0, RB:1, WR:2, TE:3};
    // finished games sink below the ones still to come or in progress (kickoff order kept within each group)
    // alpha page pass, Builder (11/16): on a Monday thirteen finished games stood under the one still to be played - 5,300 of the page's
    // 7,200 pixels, each with a grid of prices nobody can bet. Finished games fold into one closed row ("13 games already played") and
    // lose their price grid; the fold stays as the reader left it across re-draws, and is open when nothing is left to play.
    // owner 11/29 2:03 PM: "Once a game starts ... make those game cards go down to the bottom of the screen and just leave upcoming
    // games on the top" - games still to kick off first, then the ones in progress under their own heading, then the finals' fold
    var up = gorder.filter(function(gid){ return !finished(gid) && !started(gid); }), inp = gorder.filter(function(gid){ return !finished(gid) && started(gid); }), dn = gorder.filter(function(gid){ return finished(gid); });
    function one(gid){
      var g = games[gid], gl = gameLegs(gid), off = started(gid), open = !!openG[gid] && !off;
      // 11/17: the game's "best edge" names a leg worth opening - not a touchdown long shot with no role (owner on Giddens +3300: "no shot") and not a high-risk leg
      var best = null; gl.forEach(function(l){ if(l.nm || (isTD(l) && !l.tdr)) return; try { if(riskScore(l) >= 4) return; } catch(e){} if(!best || l.e > best.e) best = l; });
      var nAll = legs.filter(function(l){ return l.g === gid; }).length;
      var hx = sides(g);
      var head = '<button type="button" class="ghd wash" style="--wa:' + hx.l.c[0] + ';--wb:' + hx.r.c[0] + '" data-g="' + gid + '" aria-expanded="' + open + '"' + (off ? ' disabled' : '') + '>' + (g.wx && !finished(gid) ? '<i class="wxfx ' + esc(g.wx) + '" aria-hidden="true"></i>' : '') +
        '<span class="gteam">' + badge(hx.l.t, hx.l.c) + '<b>' + hx.l.t + '</b><small>' + esc(hx.l.n) + '</small></span>' +
        '<span class="gmid"><b>' + hx.l.p.toFixed(1) + '<i>–</i>' + hx.r.p.toFixed(1) + '</b><small>' + (finished(gid) ? (g.fin ? 'Final: ' + esc(g.fin) : 'Final') + ' · projected above' : off ? '<em class="livetag">Live</em> · projected above' : esc(g.kick) + ' · ' + esc(g.most)) + '</small>' + (hx.l.f != null && hx.r.f != null ? '<small class="fdl">FanDuel ' + hx.l.f.toFixed(1) + '–' + hx.r.f.toFixed(1) + '</small>' : '') + '</span>' +
        '<span class="gteam r">' + badge(hx.r.t, hx.r.c) + '<b>' + hx.r.t + '</b><small>' + esc(hx.r.n) + '</small></span>' +
        '<span class="gsum"><span>' + (off ? 'Legs locked at kickoff' : !gl.length ? 'Game lines only - player props not posted yet' : (gl.length + ' players · ' + nAll + ' legs' + (best ? ' · best edge ' + esc(best.pl.split(' ').slice(-1)[0]) + ' ' + (best.e>=0?'+':'') + (best.e*100).toFixed(1) : ''))) + '</span>' +
        (off || !gl.length ? '' : MKF ? '<span class="opn on">' + esc(mkName(MKF)) + '</span>' : '<span class="opn' + (open ? ' on' : '') + '">' + (open ? 'Hide player legs <i class="car">▴</i>' : 'Tap for player legs <i class="car">▾</i>') + '</span>') + '</span></button>';
      var body = '';
      if(MKF){ body = off ? '' : mkBody(gid); }
      else if(open){
        // owner 11/25 11:35 PM ("There's too much scrolling on the parlay builder ... go by position group as folders and also make
        // everything more compact"): an open game was every player's card in one run - 18 players, about 6,900px on a phone. Each team
        // now shows a folder per position (Quarterbacks, Running backs, Wide receivers, Tight ends) naming who is inside; a folder's
        // cards are drawn only while it is open, and `openPos` keeps the reader's folders across re-draws.
        var PN = {QB: 'Quarterbacks', RB: 'Running backs', WR: 'Wide receivers', TE: 'Tight ends', X: 'Other'};
        var lastN = function(n){ var q = String(n).replace(/\s+(Jr\.?|Sr\.?|II|III|IV|V)$/i, '').split(' '); return (q.length > 2 && /^(St\.?|Van|De|Del|La|Le|Mc)$/i.test(q[q.length - 2]) ? q[q.length - 2] + ' ' : '') + q[q.length - 1]; };
        var teams = [hx.l.t, hx.r.t]; body = '<div class="gbody cmp">' + teams.map(function(tm){
          var rows = gl.filter(function(l){ return l.tm === tm; }).sort(function(a,b){ return (posOrd[a.pos] != null ? posOrd[a.pos] : 9) - (posOrd[b.pos] != null ? posOrd[b.pos] : 9) || (a.nm ? 1 : 0) - (b.nm ? 1 : 0) || b.p - a.p; });
          // owner 11/30 1:49 AM ("get rid of the position folders and just have all the players now that the cards look like this. Keep it in
          // the same order"): every player's shut card in one list per team, QB, RB, WR, TE, then the rest - each card opens on its arrow
          var html = rows.length ? '<ul class="legs pall">' + cards(rows, true) + '</ul>' : '';
          return '<div class="gteamlist"><h3>' + badge(tm, tm === g.a ? g.ca : g.cb) + ' <span class="wm" data-wm="' + tm + '">' + (tm === g.a ? esc(g.na) : esc(g.nb)) + '</span></h3>' + (html || '<ul class="legs"><li class="more">No FanDuel legs priced yet.</li></ul>') + '</div>';
        }).join('') + '</div>';
      }
      var lv = LV[gid], tk = (lv && window.BSLive) ? window.BSLive.tickHtml(g, lv) : '';
      // 11/18 (owner: "Tighten all of those"): midweek thirteen games each carried a grid of prices - six phone screens of the page's
      // eight - so on a phone the grid opens on a tap. Second pass the same afternoon (owner 3:52 PM: "I don't really like how you have
      // packaged and condensed the parlay builder and the matchup boards ... make it make a little more sense"): the first pass left
      // two different openers on a card (a pill inside the header for the player legs, a "Game lines" row under it) and treated the
      // next game differently from the rest. Every card now carries the same two buttons side by side, and each opens its own part
      // of the card: game lines first, player legs under them. The header still opens the player legs, as it always has.
      var grid = finished(gid) ? '' : glGrid(g, off), showL = !!openL[gid] && !MKF;
      // 11/29: while the market row is in use the two openers are grayed out and do nothing (owner: "those buttons can gray out")
      var mkd = MKF ? ' disabled title="Clear the market row to use this"' : '';
      var bL = grid ? '<button type="button" class="gswb' + (showL ? ' on' : '') + '" data-gl="' + gid + '" aria-expanded="' + showL + '"' + mkd + '>Game lines <i class="car">' + (showL ? '▴' : '▾') + '</i></button>' : '';
      if(MKF) grid = '';
      if(off && !finished(gid)){ bL = ''; grid = ''; }   // 11/29: a game in play sits under "In progress"; its prices are locked, so no Game lines button (owner 2:03 PM: upcoming games on top)
      var bP = (off || !gl.length) ? '' : '<button type="button" class="gswb' + (open && !MKF ? ' on' : '') + '" data-gp="' + gid + '" aria-expanded="' + (open && !MKF) + '"' + mkd + '>Player legs <i class="car">' + (open && !MKF ? '▴' : '▾') + '</i></button>';
      // owner 11/28 9:13 AM ("on the boards and the builder we have a trends button that just takes it to that games trends") and 9:15 AM
      // ("Also get to game previews on boards and builder quicker"): two links beside the two openers, for a game that can still be bet.
      // Which games have streak legs, and which have a preview, is known only after this page is built: build_site fills window.__BSG.
      var nT = off ? 0 : +((GLK.tr || {})[gid] || 0), bT = nT ? '<a class="gswb glnk" href="/trends/?g=' + gid + '" title="' + nT + (nT === 1 ? ' leg' : ' legs') + ' in this game on a 4-of-5 run">Trends</a>' : '';
      var bV = (!off && (GLK.pv || {})[gid]) ? '<a class="gswb glnk" href="/dossier/' + gid + '/" title="The read before the bet">Breakdown</a>' : '';
      var nB = [bL, bP, bT, bV].filter(Boolean).length;
      return '<section class="gcard' + (open || (MKF && body) ? ' open' : '') + (MKF ? ' mkon' : '') + (showL ? '' : ' glz') + (off ? ' off' : '') + (finished(gid) ? ' done' : '') + (lv && lv.st === 'in' ? ' live' : '') + '" id="g-' + gid + '">' + head + (nB ? '<div class="gsw' + (bT || bV ? ' haslnk' : '') + (nB >= 3 ? ' g4' : '') + '">' + bL + bP + bT + bV + '</div>' : '') +
        '<div class="tick' + (lv && lv.st === 'post' ? ' final' : '') + '" id="tk-' + gid + '" aria-live="polite"' + (tk ? '' : ' hidden') + '>' + tk + '</div>' + grid + body + '</section>';
    }
    gOne = one;
    wrap.innerHTML = up.map(one).join('') + (inp.length ? '<h3 class="ginp"><b>In progress</b> <small>' + inp.length + ' game' + (inp.length === 1 ? '' : 's') + ' already kicked off</small></h3>' + inp.map(one).join('') : '') + (dn.length ? '<details class="gdone"' + (doneOpen || !(up.length || inp.length) ? ' open' : '') + '><summary><b>' + dn.length + ' game' + (dn.length === 1 ? '' : 's') + ' already played</b> <small>finals and what the model projected</small></summary>' + dn.map(one).join('') + '</details>' : '');
    chipState();
  }
  // ---- owner 11/29 1:30 AM: the market row ("a button slider at the top of the parlay builder under the best legs near -110"). One tap
  // shows a single market in every game still to be bet: each scorecard opens with every player who has that market, under his team,
  // each with the line slider starting on his main line. TDs take a second choice (Anytime / First / 2+ / 3+). While a market is on,
  // the cards' Game lines and Player legs buttons gray out; a second tap on the market (or Clear) puts the cards back as they were.
  var MKL = [['TD', 'TDs'], ['Passing Yards', 'Pass Yards'], ['Passing TDs', 'Pass TDs'], ['Completions', 'Completions'], ['Rushing Yards', 'Rush Yards'], ['Rush Attempts', 'Rush Attempts'],
             ['Receiving Yards', 'Rec Yards'], ['Receptions', 'Receptions'], ['Longest Reception', 'Longest Rec'], ['Rush + Rec Yards', 'Rush + Rec'], ['Interceptions', 'INTs']];
  function mkName(k){ if(k === 'TD') return MKTD === 'Anytime TD' ? 'Anytime TD' : MKTD; var x = MKL.filter(function(r){ return r[0] === k; })[0]; return x ? x[0] : k; }
  function mkPlayers(gid, k){   // [{pl, tm, pos, sort}] with the market (TD: the chosen TD market), confirmed-out players left out
    var seen = {}, out = [];
    legs.forEach(function(l){ if(l.g !== gid || isGL(l) || seen[l.pl] || (l.gd || '').indexOf('CONFIRMED') === 0) return;
      if(k === 'TD'){ var t = GROUPS[l.pl + '|' + MKTD] || []; if(!t.length) return; seen[l.pl] = 1; out.push({pl: l.pl, tm: l.tm, pos: l.pos, s: dec(t[0].o)}); return; }
      var g = ladder(l.pl, k); if(!g.length) return; seen[l.pl] = 1; var r = g[mainIdx(l.pl, k)] || g[0]; out.push({pl: l.pl, tm: l.tm, pos: l.pos, s: -(r.ln || 0)}); });
    var po = {QB: 0, RB: 1, FB: 1, WR: 2, TE: 3};   // owner 11/29: each team's QB, RB, WR, TE in that order, then by the line
    return out.sort(function(a, b){ return ((po[a.pos] != null ? po[a.pos] : 4) - (po[b.pos] != null ? po[b.pos] : 4)) || (a.s - b.s); }); }
  function mkBody(gid){ var g = games[gid], ps = mkPlayers(gid, MKF);
    if(!ps.length) return '<div class="gbody mkb"><p class="mke">No ' + esc(mkName(MKF)) + ' lines posted for this game yet.</p></div>';
    return '<div class="gbody cmp mkb">' + [sides(g).l.t, sides(g).r.t].map(function(tm){ var rs = ps.filter(function(x){ return x.tm === tm; }); if(!rs.length) return '';
      return '<div class="gteamlist"><h3>' + badge(tm, tm === g.a ? g.ca : g.cb) + ' <span class="wm" data-wm="' + tm + '">' + (tm === g.a ? esc(g.na) : esc(g.nb)) + '</span></h3><ul class="legs">' +
        rs.map(function(x){ if(MKF === 'TD'){ var b = BOX[x.pl + '|TD']; if(!b || b.mk !== MKTD) BOX[x.pl + '|TD'] = {m: MKTD, mk: MKTD}; } return card(x.pl, gid, [MKF], x.pos, true); }).join('') + '</ul></div>'; }).join('') + '</div>'; }
  function mkRowInit(){ var grid = document.querySelector('.grid'); if(!grid) return;   // run at start-up, after the best-legs strip is in place
    var live = function(k){ return legs.some(function(l){ return !isGL(l) && !started(l.g) && (k === 'TD' ? isTD(l) : l.m === k); }); };
    var have = MKL.filter(function(r){ return live(r[0]); }); if(!have.length) return;
    var tds = TDM.filter(function(m){ return legs.some(function(l){ return l.m === m && !started(l.g); }); });
    var box = document.createElement('section'); box.className = 'mkf'; box.id = 'mkf';
    box.innerHTML = '<div class="bqh"><b>Bet by market</b><small>one market in every game · tap again to clear</small></div>' +
      '<div class="mkr" role="group" aria-label="Show one market in every game">' + have.map(function(r){ return '<button type="button" data-mk="' + esc(r[0]) + '" aria-pressed="false">' + esc(r[1]) + '</button>'; }).join('') + '</div>' +
      '<div class="mkr mktd" role="group" aria-label="Which touchdown market" hidden>' + tds.map(function(m){ return '<button type="button" data-td="' + esc(m) + '" aria-pressed="' + (m === MKTD) + '"' + (m === MKTD ? ' class="on"' : '') + '>' + (m === 'Anytime TD' ? 'Anytime' : m === 'First TD' ? 'First' : m.replace(' TD', '')) + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="mkx" hidden>Clear market · back to the cards</button>';
    var bq = document.getElementById('bq'); if(bq && bq.parentNode === grid.parentNode) bq.parentNode.insertBefore(box, bq.nextSibling); else grid.parentNode.insertBefore(box, grid);
    if(tds.indexOf(MKTD) < 0 && tds.length) MKTD = tds[0];
    // owner 11/29 10:29 PM: once the reader scrolls past the market row, the same buttons ride along under the header. The dock hangs
    // off the bottom of the sticky .top (absolute, so the page does not shift), shows the TD choices while TDs are on, and an x to clear.
    var top = document.querySelector('.top'), dock = null;
    if(top){ dock = document.createElement('div'); dock.className = 'mkdock'; dock.id = 'mkdock'; dock.setAttribute('role', 'group'); dock.setAttribute('aria-label', 'Bet by market');
      dock.innerHTML = '<div class="mkr">' + box.querySelector('.mkr').innerHTML + '</div><div class="mkr mktd" hidden>' + box.querySelector('.mktd').innerHTML + '</div><button type="button" class="mkx" aria-label="Clear market" hidden>\u00d7</button>';
      top.appendChild(dock);
      // on phones .top is display:contents (the site bar and the chip row stick on their own), so the dock is fixed and placed under
      // whichever of the two is the bottom of the header right now
      var hdb = function(){ var r = top.getBoundingClientRect(); if(r.height) return r.bottom; var n = document.querySelector('nav.nav'); return n ? n.getBoundingClientRect().bottom : 0; };
      var dk = function(){ var hb = hdb(), on = box.getBoundingClientRect().bottom < hb + 4;
        if(on){ var cur = parseFloat(dock.style.top) || 0, at = dock.getClientRects().length ? dock.getBoundingClientRect().top : null;   // set, then correct by what lands (an ancestor can shift a fixed box)
          dock.style.top = Math.round(at == null ? hb : cur + hb - at) + 'px'; }
        if(on !== top.classList.contains('mkdk')){ top.classList.toggle('mkdk', on); dock.setAttribute('aria-hidden', !on); if(on){ var a2 = dock.getBoundingClientRect().top; if(Math.abs(a2 - hb) > 1) dock.style.top = Math.round((parseFloat(dock.style.top) || 0) + hb - a2) + 'px'; } } };
      // the site bar slides as the page scrolls, so the dock follows the header's bottom for a moment after each scroll
      var dkUntil = 0, dkRun = false, dkLoop = function(){ dk(); if(Date.now() < dkUntil) requestAnimationFrame(dkLoop); else dkRun = false; };
      window.addEventListener('scroll', function(){ dkUntil = Date.now() + 450; if(!dkRun){ dkRun = true; requestAnimationFrame(dkLoop); } }, {passive: true}); window.addEventListener('resize', dk); dk(); window.bsMkDock = dk; }
    function paint(){ [box, dock].forEach(function(r){ if(!r) return;
      [].forEach.call(r.querySelectorAll('[data-mk]'), function(b){ var on = b.getAttribute('data-mk') === MKF; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      [].forEach.call(r.querySelectorAll('[data-td]'), function(b){ var on = b.getAttribute('data-td') === MKTD; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      r.querySelector('.mktd').hidden = MKF !== 'TD'; r.querySelector('.mkx').hidden = !MKF; });
      document.body.classList.toggle('mkon', !!MKF); }
    function pick(e){ var b = e.target.closest('button'); if(!b) return; var docked = dock && dock.contains(b);
      if(b.classList.contains('mkx')) MKF = null; else if(b.hasAttribute('data-td')) MKTD = b.getAttribute('data-td'); else { var k = b.getAttribute('data-mk'); MKF = MKF === k ? null : k; }
      paint(); if(window.bsBqPaint) window.bsBqPaint(); if(st.view !== 'games') setView('games'); else renderGames();
      if(docked){ var y = box.getBoundingClientRect().top + window.pageYOffset - hdb() - 6;   // from the dock: back up to the market row (its TD choices and Clear) with the first game under it
        if(y < window.pageYOffset) window.scrollTo(0, Math.max(0, y)); }
      if(dock) setTimeout(window.bsMkDock, 0); }
    box.addEventListener('click', pick); if(dock) dock.addEventListener('click', pick);
    window.bsMarketRow = function(k, td){ if(td) MKTD = td; MKF = k || null; paint(); if(window.bsBqPaint) window.bsBqPaint(); if(st.view !== 'games') setView('games'); else renderGames(); };   // for the tests
  }
  // Which chips are dimmed follows the clock, and since 11/17 so does their order (it was set once, when the page was built: a page
  // built on Tuesday and opened on Sunday afternoon led with thirteen played games). Games still to come lead, in kickoff order.
  function chipState(){ var nav = document.querySelector('nav.nav'), links = [];
    gorder.forEach(function(gid, i){ var a = document.querySelector('nav.nav a[href="#g-' + gid + '"]'); if(a){ a.classList.toggle('played', started(gid)); a.dataset.ord = i; links.push(a); } });
    if(!nav || links.length < 2) return;
    var want = links.slice().sort(function(x, y){ return (x.classList.contains('played') ? 1000 : 0) + (+x.dataset.ord) - ((y.classList.contains('played') ? 1000 : 0) + (+y.dataset.ord)); });
    var cur = [].slice.call(nav.querySelectorAll('a[href^="#g-"]'));
    if(cur.some(function(a, i){ return a !== want[i]; })) want.forEach(function(a){ nav.appendChild(a); }); }
  var doneOpen = false;
  document.addEventListener('toggle', function(e){ if(e.target && e.target.classList && e.target.classList.contains('gdone')) doneOpen = e.target.open; }, true);
  // a chip (or any link) to a finished game opens the fold first, so the jump lands on something
  document.addEventListener('click', function(e){ var a = e.target.closest && e.target.closest('a[href^="#g-"]'); if(!a) return; var t = document.getElementById(a.getAttribute('href').slice(1)), d = t && t.closest('details.gdone'); if(d && !d.open){ d.open = true; doneOpen = true; } });
  function isFiltered(){ return st.game !== 'all' || st.market !== 'all' || st.pos !== 'all' || st.odds !== 'all' || st.clean || st.floor || st.soft || st.tier || !!st.snaps || !st.best || st.q.trim() !== ''; }
  function setView(v){
    st.view = v;
    $('#tabGames').classList.toggle('on', v === 'games'); $('#tabSearch').classList.toggle('on', v === 'list');
    $('#tabSearch').setAttribute('aria-expanded', String(v === 'list'));
    $('#filters').hidden = v !== 'list'; $('#games').hidden = v !== 'games'; $('#legs').hidden = v !== 'list'; $('#more').hidden = v !== 'list'; $('#count').hidden = v !== 'list';
    if(v === 'list'){ renderList(); var q = $('#fQ'); if(q && window.matchMedia('(min-width: 901px)').matches) q.focus(); } else renderGames();
  }
  function renderList(){
    if(st.view === 'games'){ renderGames(); }
    var f = filtered(); var ul = $('#legs'); ul.innerHTML = cards(f.slice(0, st.limit)) || '<li class="more">No legs match these filters.</li>';
    $('#count').textContent = f.length + ' legs';
    $('#more').style.display = f.length > st.limit ? 'block' : 'none';
    $('#more').textContent = 'Show ' + Math.min(80, f.length - st.limit) + ' more (' + (f.length - st.limit) + ' hidden)';
  }
  // ---- slip ----
  function slipLegs(){ return Object.keys(sel).map(function(i){ return legs[+i]; }).sort(function(a,b){ return (games[a.g].sort+a.g).localeCompare(games[b.g].sort+b.g); }); }
  window.bsSlipLegs = slipLegs; window.bsGameKo = function(gid){ var g = games[gid]; return g && g.ko ? +g.ko : null; };   // for "Post to Tailgate" (social.py)
  /* 12/17: a short link holds NFL legs only. With another sport's leg on the slip (sport_slip.XJS) it would go out as a different bet, so
     the tap says so instead (the boards' slip does the same, template.html); Save keeps the whole slip. Later the same day a Tailgate
     post learned to carry every sport's legs (social.py POST_JS xLegs), so Post to Tailgate is no longer stopped here. */
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('#shortl'); if(!b) return; var xo = 0; try { xo = window.BSX ? BSX.count() : 0; } catch(e2){} if(!xo) return;
    e.stopImmediatePropagation(); e.preventDefault(); var fx = document.getElementById('flags'), dx = fx && fx.closest('details'); if(!fx) return; if(dx) dx.open = true;
    fx.innerHTML = '⚠ Short links carry NFL legs only for now, and this slip has ' + xo + ' from other sports. Save keeps every leg, and Post to Tailgate posts them all.'; try { fx.scrollIntoView({block: 'center'}); } catch(e3){} }, true);
  function save(){ try { var ks = Object.keys(sel).map(function(i){ return legKey(legs[+i]); }); localStorage.setItem(KEYS, JSON.stringify(ks.concat(extraKeys))); localStorage.setItem('bs_slip_w' + D.week, JSON.stringify(Object.keys(sel).map(Number)));
      var gm = gmapOf(Object.keys(sel)); if(Object.keys(gm).length || localStorage.getItem(GKEY) != null) localStorage.setItem(GKEY, JSON.stringify(gm));   /* 11/15: never removeItem here - a removal undone by the account sync reloaded the page in a loop */ } catch(e){} }
  function reloadSel(){ try { var ks = JSON.parse(localStorage.getItem(KEYS) || '[]'); var before = JSON.stringify(Object.keys(sel).map(function(i){ return legKey(legs[+i]); }).concat(extraKeys).sort()); var was = JSON.stringify(Object.keys(sel).sort()); sel = {}; extraKeys = []; ks = Array.isArray(ks) ? ks : []; var ixr = resolveKeys(ks, readG()); ks.forEach(function(k, n){ if(ixr[n] != null) sel[ixr[n]] = true; else extraKeys.push(k); }); if(JSON.stringify(ks.slice().sort()) !== before || JSON.stringify(Object.keys(sel).sort()) !== was){ renderList(); renderSlip(); } } catch(err){} }
  window.addEventListener('storage', function(e){ if(e.key === KEYS) reloadSel(); });
  // owner 10/28: same slip on every page - re-read storage when the page comes back into view (back/forward cache keeps the old
  // in-memory slip) and after the account sync pulls a newer copy
  window.addEventListener('pageshow', function(e){ if(e.persisted) reloadSel(); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible') reloadSel(); });
  window.addEventListener('focus', reloadSel);
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.changed) reloadSel(); });
  // owner 11/1: per-leg risk score - model flags (bad 3, watch 1, good -1) plus the live risk list (ruled out 10, injury / weather / note 3).
  // 0-1 low (no tag), 2-3 medium, 4+ high. Shown on each betslip leg; the slip notes count the high ones.
  // owner 11/15: per-tag weights from the graded record (sweep.TAG_W, sent as D.tw) replace the kind's default
  // owner 11/15: these never wash out against good flags (keep in step with sweep.HARD_RISK; tests/backup_return.py checks). 12/8: the
  // Daily Sweep template keeps a Sweep-pool leg with one out (the owner's slip rules); the pool leg's risk score does not decide.
  function hardFlag(l){ return (l.fl || []).some(function(f){ return f[1] === 'Losing zone' || f[1] === 'Fringe role' || f[1] === 'Blowout script' || f[1] === 'Target squeeze' || f[1] === 'Losing side' || f[1] === 'Near-zero risk' || f[1] === 'Avoid (BetSweep)' || f[1] === 'No model read' || f[1] === 'Back as the backup'; }); }
  function riskScore(l){ var s = 0, TW = D.tw || {}; (l.fl || []).forEach(function(f){ s += TW[f[1]] != null ? TW[f[1]] : f[0] === 'bad' ? 3 : f[0] === 'watch' ? 1 : f[0] === 'good' ? -1 : 0; });
    // owner 11/15 (watch the line move): FanDuel's price moved 3+ points against this leg since the build (data/price-moves.json) = one watch
    // point. Week 9: legs that drifted hit 6 pts under their price, legs that shortened 7 over (71 and 67 legs - a lean, not proof).
    try { var mv = !l.gl && window.BSRisk && window.BSRisk.move && window.BSRisk.move(legKey(l)); if(mv && !mv.news && mv.dir === 'DRIFTED') s += 1; } catch(e){}
    // owner 11/15: these never wash out against good flags (keep in step with sweep.HARD_RISK; tests/backup_return.py checks)
    if(hardFlag(l)) s = Math.max(s, 2);
    var v = window.BSRisk && window.BSRisk.verdict(l.pl, l.m); if(v) s += v.level === 'block' ? 10 : v.level === 'warn' ? 3 : -1; return Math.max(0, s); }
  function riskTag(l){ if(isGL(l)) return ''; var s = riskScore(l); if(s < 2) return ''; var hi = s >= 4;
    return ' <span class="rsk' + (hi ? ' hi' : '') + '" title="Risk score ' + s + ': model flags plus live injury / weather / BetSweep notes">' + (hi ? 'High risk' : 'Some risk') + '</span>'; }
  document.addEventListener('bs-risk', function(){ try{ renderSlip(); }catch(e){} });
  // ---- owner 11/10 "Sweep my slip": a plain verdict on whatever is in the slip - its chance against its price, how many legs are low
  // risk, the weakest leg, and an easier swap that one tap applies. Nothing new is computed: the chance is joint(), the risk is riskScore(),
  // the conflicts are the slip notes. Opens by itself when the page is reached from /sweep/ (a screenshot read by import.js, ?sweep=1)
  // and from the "Sweep this slip" button. SWX = what the screenshot page passed along: the price printed on the slip and the legs
  // it could not match (those are named, never guessed at).
  var sweepOn = /[?&]sweep=1/.test(location.search), SWX = null;
  try { SWX = JSON.parse(sessionStorage.getItem('bs_sweep') || 'null'); } catch(e){ SWX = null; }
  function swKeys(ls){ return ls.map(legKey).sort().join('~'); }
  function swWhy(l){ var b = (l.fl || []).filter(function(f){ return f[0] === 'bad'; }).map(function(f){ return f[1]; }), w = (l.fl || []).filter(function(f){ return f[0] === 'watch'; }).map(function(f){ return f[1]; });
    var v = window.BSRisk && window.BSRisk.verdict(l.pl, l.m); if(v && v.level !== 'good') b.unshift(v.label); return b.concat(w).slice(0, 3); }
  function swName(l){ return l.pl + ' ' + (isGL(l) ? '' : l.m === 'First TD' ? 'first TD' : isTD(l) ? (l.m === 'Anytime TD' ? 'anytime TD' : l.m) : lnTxt(l) + ' ' + lms(l)); }
  function swPrice(ls){ return slipPrice(ls).d; }
  function sweepBlock(ls, fair, bookDec, flags){
    var box = $('#sweepv'), btn = $('#sweepbtn'); if(!box) return;
    if(btn) btn.textContent = sweepOn ? 'Hide the verdict' : 'Sweep this slip';
    if(!sweepOn || !ls.length){ box.hidden = true; box.innerHTML = ''; return; }
    var mine = SWX && SWX.k === swKeys(ls) ? SWX : null;                       // still the slip the screenshot gave us?
    // 12/22: a picture read in part (2 of its 3 legs on the board) is not the slip the price on it belongs to. The verdict then covers the
    // legs read, at the builder's own price for them, and says so first; it used to hold two legs' chance against three legs' price.
    var swOff = (mine && mine.off) || [], swCut = (mine && mine.cut) || [];   // off: legs the board does not have; cut: legs the visitor unticked on /sweep/
    var part = !!(swOff.length || swCut.length), total = part ? (mine.n || ls.length + swOff.length + swCut.length) : ls.length;
    var posted = mine && mine.odds && !part ? dec(mine.odds) : null, priceDec = posted || bookDec, need = 1 / priceDec;
    var rs = ls.map(function(l){ return {l: l, s: isGL(l) ? 0 : riskScore(l)}; });
    var hi = rs.filter(function(x){ return x.s >= 4; }), some = rs.filter(function(x){ return x.s >= 2 && x.s < 4; }), low = rs.length - hi.length - some.length;
    var dead = flags.some(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; });
    var fight = flags.filter(function(f){ return f.indexOf('works against') >= 0 || f.indexOf('opposite directions') >= 0 || f.indexOf('offense to show up') >= 0 || f.indexOf('same bet') >= 0; });
    var gone = ls.filter(function(l){ return started(l.g); });
    // the weakest leg: the riskiest, then the one the model likes least against its price
    var weak = rs.slice().sort(function(a, b){ return (b.s - a.s) || (a.l.e - b.l.e) || (a.l.p - b.l.p); })[0];
    if(weak && weak.s < 2 && !(weak.l.e <= -0.03)) weak = null;
    var swap = null, drop = null;
    if(weak && ls.length > 1){
      var g = ladderOf(weak.l), i = g ? g.indexOf(weak.l) : -1;
      if(g && i > 0 && !weak.l.u && !isTD(weak.l)){
        var c = g.slice(0, i).reverse().filter(function(x){ return x.o != null && !started(x.g); });        // safer rungs, nearest first
        var pickR = c.filter(function(x){ return riskScore(x) < 2 && x.p > weak.l.p; })[0] || c.filter(function(x){ return riskScore(x) < weak.s && x.p > weak.l.p; })[0];
        if(pickR){ var nl = ls.map(function(x){ return x === weak.l ? pickR : x; }); swap = {to: pickR, k: weak.l.pl + '|' + weak.l.m, i: g.indexOf(pickR), fair: joint(nl), dec: swPrice(nl), s: riskScore(pickR)}; } }
      var dl = ls.filter(function(x){ return x !== weak.l; }); drop = {fair: joint(dl), dec: swPrice(dl)};
    }
    var level = dead ? 'dead' : (hi.length && !(swap && swap.s < 2 && hi.length === 1 && !some.length)) || (hi.length + some.length >= 2) || fair < need * 0.75 ? 'bad' : (weak || fight.length) ? 'mid' : 'ok';
    var head = {dead: "Can't win as built", bad: 'Risky slip', mid: 'One weak spot', ok: 'Clean slip'}[level];
    var sg = {}; ls.forEach(function(l){ sg[l.g] = (sg[l.g] || 0) + 1; }); var same = Object.keys(sg).some(function(k){ return sg[k] > 1; });
    var h = '<div class="vh"><small>Sweep says' + (part ? ', on ' + ls.length + ' of ' + total + ' legs' : '') + '</small><b class="' + (level === 'ok' ? 'ok' : level === 'mid' ? 'mid' : 'bad') + '">' + head + '</b></div>';
    if(part) h += '<p class="swpart"><b>We read ' + ls.length + ' of the ' + total + ' legs in your picture.</b> This covers those ' + ls.length + ' only, at our price for them, not the price on your slip. ' + (swOff.length ? 'Not on our board: ' + esc(swOff.slice(0, 4).join('; ')) + (swOff.length > 4 ? ' and ' + (swOff.length - 4) + ' more' : '') + '.' : '') + (swCut.length ? (swOff.length ? ' ' : '') + 'You left out: ' + esc(swCut.slice(0, 4).join('; ')) + (swCut.length > 4 ? ' and ' + (swCut.length - 4) + ' more' : '') + '.' : '') + '</p>';
    h += '<p>Chance to cash: <b>' + pc(fair) + '</b>. At ' + decToAm(priceDec) + (posted ? ' (the price on your slip)' : '') + ' it has to hit <b>' + pc(need) + '</b> of the time to break even.'
       + (!posted && same ? ' <small>That price is our estimate of FanDuel’s same-game price (the legs multiply to ' + decToAm(slipPrice(ls).mult) + '), so check the quote.</small>' : '') + '</p>';
    h += '<p>' + low + ' of ' + rs.length + ' leg' + (rs.length === 1 ? ' is' : 's are') + ' low risk' + (hi.length ? ', ' + hi.length + ' high risk' : '') + (some.length ? ', ' + some.length + ' some risk' : '') + '.'
       + (gone.length ? ' ' + gone.length + ' leg' + (gone.length === 1 ? ' is' : 's are') + ' in a game that already kicked off.' : '') + '</p>';
    if(dead) h += '<p>' + esc(flags.filter(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; })[0]) + '</p>';
    if(weak){ var why = swWhy(weak.l);
      var under = weak.l.e <= -0.03 ? 'the model is ' + Math.round(-weak.l.e * 100) + ' points under its price' : '';   // a low-risk leg is only "weak" on price: say that first
      var bits = (weak.s < 2 && under ? [under] : []).concat(why).concat(weak.s >= 2 && under ? [under] : []).slice(0, 3);
      h += '<p>Weakest leg: <b>' + esc(swName(weak.l)) + '</b> ' + am(weak.l.o) + (bits.length ? ' <small>(' + esc(bits.join(' · ')) + ')</small>' : '') + '</p><div class="sw">';
      if(swap) h += '<button type="button" class="go" data-swk="' + esc(swap.k) + '" data-swi="' + swap.i + '">Swap to ' + esc(lnTxt(swap.to)) + ' (' + am(swap.to.o) + ')<br><small>' + decToAm(bookDec) + ' → ' + decToAm(swap.dec) + ' · chance ' + pc(fair) + ' → ' + pc(swap.fair) + '</small></button>';
      if(drop) h += '<button type="button" data-swdrop="' + weak.l.i + '">Drop it<br><small>' + decToAm(bookDec) + ' → ' + decToAm(drop.dec) + ' · chance ' + pc(fair) + ' → ' + pc(drop.fair) + '</small></button>';
      h += '</div>'; }
    else if(fight.length) h += '<p>' + esc(fight[0]) + '</p>';
    h += '<div class="sw"><button type="button" data-swshare="1">Share the verdict</button><a href="/sweep/" style="align-self:center;font-size:12.5px;color:var(--mute)">Sweep another slip</a></div>';
    h += '<p class="fine">The model’s chance for the whole slip, with same-game legs correlated. Information, not betting advice.</p>';
    box.innerHTML = h; box.hidden = false;
    box.dataset.txt = 'BetSweep on ' + (part ? ls.length + ' of the ' + total + ' legs of my slip (' + decToAm(priceDec) + ' for those ' + ls.length + ')' : 'my ' + ls.length + '-leg ' + decToAm(priceDec)) + ': ' + head + '. ' + pc(fair) + ' to cash, needs ' + pc(need) + '.' + (weak ? ' Weakest leg: ' + swName(weak.l) + '.' : '');
  }
  // 12/4: a slip note's own fix ("Remove them") takes out exactly the legs it names
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('#snotes .ntfix, #flags .ntfix'); if(!b) return;
    String(b.getAttribute('data-ntdrop') || '').split(',').forEach(function(i){ if(i !== '') delete sel[+i]; }); if(st.view === 'list') renderList(); else renderGames(); renderSlip(); });
  document.addEventListener('click', function(e){
    var b = e.target.closest && e.target.closest('#sweepbtn, #sweepv button'); if(!b) return;
    if(b.id === 'sweepbtn'){ sweepOn = !sweepOn; renderSlip(); if(sweepOn){ var v = $('#sweepv'); if(v && v.scrollIntoView) v.scrollIntoView({block: 'nearest'}); } return; }
    if(b.dataset.swk){ var g = GROUPS[b.dataset.swk], i = +b.dataset.swi; if(!g || !g[i]) return; g.forEach(function(x){ delete sel[x.i]; }); sel[g[i].i] = true; pick[b.dataset.swk] = i; renderList(); renderSlip(); return; }
    if(b.dataset.swdrop){ delete sel[+b.dataset.swdrop]; renderList(); renderSlip(); return; }
    if(b.dataset.swshare){ var t = ($('#sweepv') || {dataset: {}}).dataset.txt || 'Sweep my slip on BetSweep', u = 'https://betsweep.co/sweep/';
      if(navigator.share){ navigator.share({text: t, url: u}).catch(function(){}); }
      else if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t + ' ' + u).then(function(){ b.textContent = 'Copied'; setTimeout(function(){ b.textContent = 'Share the verdict'; }, 1500); }, function(){ window.prompt('Copy this', t + ' ' + u); }); }
      else window.prompt('Copy this', t + ' ' + u); }
  });
  // owner 11/5 "bet sizing": quarter Kelly on the model's fair chance vs FanDuel's price, in units (1u = 1% of bankroll), capped at 3u for a
  // single, 2u for two legs, 1u for three or more (the model's % is an estimate; full Kelly on an estimate overbets). Bankroll is optional.
  function stakeRow(p, decO, n){
    var bkr = 0, upc = 1; try { bkr = +localStorage.getItem('bs_bankroll') || 0; upc = +((JSON.parse(localStorage.getItem('bs_bankroll_plan') || 'null') || {}).pct) || 1; } catch(e){}   // owner 11/8: unit size from the /me/ bankroll tracker
    var f = (p * decO - 1) / (decO - 1), cap = n >= 3 ? 1 : n === 2 ? 2 : 3, u = Math.max(0, Math.min(cap, f / 4 * 100));
    var txt = f <= 0 ? 'No bet by the model (negative EV) - fun money only' : (u < 0.1 ? 'Tiny edge - 0.1u at most' : (Math.round(u * 10) / 10) + 'u' + (u >= cap ? ' (capped)' : '') + (bkr ? ' = $' + (bkr * u * upc / 100).toFixed(2) : ''));
    return '<div class="wide stake"><small>Suggested stake · quarter Kelly · 1u = ' + upc + '% of bankroll</small><b style="color:' + (f > 0 ? 'var(--good)' : 'var(--mute)') + '">' + txt + '</b>' +
      '<span>Bankroll $<input type="number" inputmode="decimal" min="0" step="50" id="bkroll" value="' + (bkr || '') + '" placeholder="optional" class="bkin"></span></div>'; }
  document.addEventListener('change', function(ev){ if(ev.target && ev.target.id === 'bkroll'){ try { localStorage.setItem('bs_bankroll', String(Math.max(0, +ev.target.value || 0))); } catch(e){} renderSlip(); } });
  // ---- owner 11/6 scenario explorer ("pick a game ending -> legs and slip reprice"): l.sc = the leg's chance under each of its game's four
  // endings [a by 10+, close & low, shootout, b by 10+] (build_builder.py: the boards' tested script tables, mixed back to the shown %).
  // The slip panel shows the slip's chance under each ending of each of its games; tapping one fixes that ending - every leg of that game
  // in the list shows its chance under it, and the slip reprices.
  var SCN = {};
  function scLab(g, k){ return [g.a + ' by 10+', 'Close, low', 'Shootout', g.b + ' by 10+'][k]; }
  function scLegs(ls, gid, k){ return ls.map(function(l){ var kk = l.g === gid ? k : SCN[l.g]; if(kk == null || !l.sc) return l; var c = Object.assign({}, l); c.p = l.sc[kk]; c._sc = 1; return c; }); }
  // owner 11/6 ("compare FanDuel against the other books"): FanDuel's price 3+ implied points longer than BOTH DraftKings and Hard Rock on the
  // same line = FanDuel is off the market on this leg (usually 20-40 legs a week); 3+ shorter than both = better elsewhere. Logged for grading
  // in data/offmarket-w<W>.json by the price-moves job.
  function omChip(l){ var b = l.bks || {}; if(!b.dk || !b.hr || b.dk.o == null || b.hr.o == null || l.o == null || l.gl) return ''; var ip = function(o){ return o > 0 ? 100 / (o + 100) : -o / (-o + 100); };
    var f = ip(l.o), lo = Math.min(ip(b.dk.o), ip(b.hr.o)), hi = Math.max(ip(b.dk.o), ip(b.hr.o));
    if(f <= lo - 0.03) return '<small class="omc up" title="FanDuel ' + (l.o > 0 ? '+' : '') + l.o + ' vs DraftKings ' + (b.dk.o > 0 ? '+' : '') + b.dk.o + ' and Hard Rock ' + (b.hr.o > 0 ? '+' : '') + b.hr.o + ' on the same line">🏷 FanDuel best by ' + Math.round((lo - f) * 100) + ' pts</small>';
    if(f >= hi + 0.03) return '<small class="omc dn" title="Both DraftKings and Hard Rock pay more on this line">cheaper at ' + (ip(b.dk.o) < ip(b.hr.o) ? 'DraftKings' : 'Hard Rock') + '</small>';
    return ''; }
  function sdChip(l){ var x = l.sd; if(!x || Math.abs(x[0]) < 0.15) return ''; var up = x[0] > 0, u = l.pos === 'QB' ? 'pass yds' : l.pos === 'RB' ? 'rush yds' : 'rec yds';
    return '<small class="sdc' + (up ? ' up' : ' dn') + '" title="' + esc(l.pl) + ' averaged ' + Math.round(x[1]) + ' ' + u + ' against the 3 past opponents most like ' + esc(l.opp) + '\'s defense (' + esc(x[3]) + ') vs ' + Math.round(x[2]) + ' on the season; above his average in ' + (x[4] != null ? x[4] : '?') + ' of those 3 - the Game breakdown split. Context and tiebreaker, not a projection input.">vs similar D ' + (up ? '+' : '') + Math.round(x[0] * 100) + '%' + (x[4] === 3 ? ' · 3/3' : x[4] === 0 ? ' · 0/3' : '') + '</small>'; }
  function scChip(l){ var k = SCN[l.g]; if(k == null || !l.sc) return ''; var g = games[l.g], d = l.sc[k] - l.p;
    return '<small class="scc' + (d >= 0.02 ? ' up' : d <= -0.02 ? ' dn' : '') + '" title="This leg\'s chance if the game ends ' + esc(scLab(g, k)) + '">if ' + esc(scLab(g, k).toLowerCase()) + ': ' + pc(l.sc[k]) + '</small>'; }
  function scenBlock(ls){
    var gids = []; ls.forEach(function(l){ if(l.sc && gids.indexOf(l.g) < 0 && !started(l.g)) gids.push(l.g); });
    if(!gids.length) return '';
    var h = '<h4>What does this slip need?<small>its chance to hit by how each game ends · tap one to explore it</small></h4>';
    gids.slice(0, 4).forEach(function(gid){
      var g = games[gid], w = (g.probs || []).map(function(x){ return Math.max(0, +x || 0); }), sw = w.reduce(function(a, b){ return a + b; }, 0) || 1, nl = ls.filter(function(l){ return l.g === gid; }).length;
      var rows = [0, 1, 2, 3].map(function(k){ return {k: k, gp: w[k] / sw, sp: joint(scLegs(ls, gid, k))}; });
      var best = rows.reduce(function(a, r){ return r.sp > a.sp ? r : a; }), mx = Math.max(best.sp, 0.01);
      h += '<div class="scg"><div class="sgh"><b>' + esc(g.a) + ' vs ' + esc(g.b) + '</b><small>' + nl + ' leg' + (nl > 1 ? 's' : '') + ' in this game</small></div>' +
        rows.map(function(r){ return '<button type="button" class="scr' + (SCN[gid] === r.k ? ' on' : '') + (r === best ? ' best' : '') + '" data-g="' + esc(gid) + '" data-k="' + r.k + '"><span class="l">' + esc(scLab(g, r.k)) + '<small>' + pc(r.gp) + ' of the time</small></span><span class="b"><i style="width:' + Math.max(2, Math.round(r.sp / mx * 100)) + '%"></i></span><span class="v">' + (r.sp < 0.005 ? '<1%' : pc(r.sp)) + '</span></button>'; }).join('') + '</div>';
    });
    var on = Object.keys(SCN).filter(function(k){ return SCN[k] != null && games[k]; });
    if(on.length){ var pj = joint(scLegs(ls)); h += '<p class="scnote">If ' + on.map(function(gid){ return esc(scLab(games[gid], SCN[gid])); }).join(' and ') + ': this slip hits <b>' + pc(pj) + '</b> (fair ' + toAm(pj) + ') · <button type="button" class="scclr">clear</button></p>'; }
    return h + '<p class="scnote m">Other games as projected. Same-game legs keep about half their pull once the ending is fixed.</p>';
  }
  document.addEventListener('click', function(ev){ var t = ev.target; if(!t.closest) return;
    var b = t.closest('#scen .scr'); if(b){ var gid = b.getAttribute('data-g'), k = +b.getAttribute('data-k'); if(SCN[gid] === k) delete SCN[gid]; else SCN[gid] = k; renderSlip(); renderList(); return; }
    if(t.closest('#scen .scclr')){ SCN = {}; renderSlip(); renderList(); } });
  // 11/25: each position folder says how many of its players' legs are in the slip; kept right without re-drawing the games
  function pgMarks(){ document.querySelectorAll('#games .pgb[data-pg]').forEach(function(b){ var q = b.dataset.pg.split('|'), ps = q[2], em = b.querySelector('em');
    var n = legs.filter(function(l){ return sel[l.i] && l.g === q[0] && l.tm === q[1] && !isGL(l) && (ps === 'X' ? ['QB', 'RB', 'WR', 'TE'].indexOf(l.pos) < 0 : l.pos === ps); }).length;
    if(n){ if(!em){ em = document.createElement('em'); b.insertBefore(em, b.querySelector('.car')); } em.textContent = n + ' in slip'; } else if(em) em.remove(); }); }
  /* owner 12/1 2:34 PM: one betslip across every sport - see template.html's render(). The NFL legs are priced as before
     (renderSlipNFL); the other sports' legs (sport_slip.py XJS: window.BSX) are listed under them, multiplied into the headline price
     and chance, and put on the FanDuel link. Nothing here can stop the NFL slip from drawing. */
  var XR = null;
  /* 12/26: a leg in a live game that has left this page's own list (the page is rebuilt during the games) is still in the site's legs file
     (/b/slip.json, livesend.keep): listed and sent with the rest instead of dropping off the bet without a word */
  var EXL = 0;
  function liveExtras(){ var S = window.bsSlip; if(!extraKeys.length || !S || !S.load || !window.BSLV) return []; if(!EXL){ EXL = 1; S.load().then(function(){ return S.books(); }).then(function(){ EXL = 2; renderSlip(); }); return []; } if(EXL < 2) return [];
    return extraKeys.map(function(k){ var r = S.leg(k), b = r && S.bk(k, r.g), ko = r && S.ko(r.g); if(!r || !BSLV.live(ko, 'nfl')) return null; var u = r.u || /^Under /.test(r.m), td = /TD$/.test(r.m), o = {id: 'nfl|' + k, k: k, sp: 'nfl', tm: r.gl ? r.gl.side : r.tm, n: r.pl, l: r.gl ? r.m.toLowerCase() : td ? r.m : u ? 'under ' + r.ln + ' ' + r.m.replace(/^Under /, '').toLowerCase() : r.n + '+ ' + r.m.toLowerCase(), p: r.p, g: 'nfl|' + r.g, gk: String(r.g).replace('-', ' @ '), ko: ko};
      if(b && b[0] && b[1]) o.fd = [String(b[0]), String(b[1])]; [['dk', 2], ['hr', 3]].forEach(function(x){ var v = b && b[x[1]]; if(v && v[0]){ o[x[0]] = [String(v[0]), v[1] != null ? v[1] : null]; if(v.length > 2) o[x[0] + 'x'] = v[2]; } }); return o; }).filter(Boolean); }
  addEventListener('load', function(){ if(extraKeys.length) renderSlip(); });
  function renderSlip(){ XR = null; renderSlipNFL();
    try { var X = window.BSX; if(!X) return;
      var ls = XR ? XR.ls : [], nN = Object.keys(sel).length, EX = liveExtras(), nx = X.count() + EX.length;
      var L = ls.map(function(l){ var k = legKey(l), o = {id: 'nfl|' + k, k: k, sp: 'nfl', tm: l.gl ? l.gl.side : l.tm, n: l.pl, l: isGL(l) ? String(l.ms || '').toLowerCase() : legText(l).slice(l.pl.length + 1), p: l.p, o: am(l.o), bn: 'FanDuel', g: 'nfl|' + l.g, gk: isGL(l) ? String(l.g || '') : l.tm + ' vs ' + l.opp, ko: (games[l.g] || {}).ko || 0};
        if(l.fd && l.fd.m && l.fd.s) o.fd = [String(l.fd.m), String(l.fd.s)];
        [['dk', 'dk'], ['hr', 'hr']].forEach(function(b){ var x = null; try { x = bookPick(l, b[0]); } catch(e){} if(x && x.s){ o[b[0]] = [String(x.s), x.o != null ? x.o : null]; if(x.sub) o[b[0] + 'x'] = x.ln; } });   /* 12/15: DraftKings / Hard Rock ids, so the slip's other-sport legs can ride the same links (sport_slip.XJS paint) */
        return o; });
      X.mirror(D.week, nN, L, XR ? XR.dec : null, XR ? XR.fair : null, XR ? XR.same : false);
      $$('.slipbar .n').forEach(function(n){ n.textContent = nN + nx; });
      X.paint({ul: $('#slipLegs'), price: $('#price'), bar: $('.slipbar b'), send: $('#sendfd'), note: $('#fdnote'), others: [$('#senddk'), $('#sendhr')], rerender: renderSlip, extra: EX,
        nfl: {count: nN, priced: L.length === nN, legs: L, dec: XR ? XR.dec : null, fair: XR ? XR.fair : null, same: XR ? XR.same : false}});
    } catch(e){}
    try { if(window.bsSlipGroup) bsSlipGroup($('#slipLegs')); } catch(e){} }   /* 12/29 slipgroup.py: legs of one game sit together */
  function gmT(gid){ var g = games[gid]; return g && g.home && g.away ? ' data-gt="' + esc(g.nt ? g.a + ' vs ' + g.b : g.away + ' @ ' + g.home) + '"' : ''; }   /* slipgroup.py: the game's name on its heading */
  function renderSlipNFL(){
    pgMarks();
    try { document.dispatchEvent(new CustomEvent('bs-slip')); } catch(e){}   // the menu's Ask BetSweep repaints its "In your slip" buttons (ask.py)
    var scb = $('#scen'); if(!scb){ var tk = $('#take'); if(tk){ scb = document.createElement('div'); scb.id = 'scen'; scb.className = 'scen'; tk.parentNode.insertBefore(scb, tk.nextSibling); } }
    var ls = slipLegs(); var ul = $('#slipLegs');
    if(scb){ try { scb.innerHTML = ls.length ? scenBlock(ls) : ''; } catch(e){ scb.innerHTML = ''; } }
    $$('.slipbar .n').forEach(function(n){ n.textContent = ls.length; });
    if(!ls.length){ ul.innerHTML = '<li class="empty">Tap <b>+ Add</b> on any leg. The slip prices the combination against the model, with same-game legs correlated the way the boards do it.</li>'; $('#price').innerHTML = ''; $('#take').style.display='none'; $('#flags').innerHTML=''; if($('#snotes')){ $('#snotes').innerHTML = ''; $('#snotes').hidden = true; } try { sweepBlock([], 0, 1, []); } catch(e){} $('.slipbar b').textContent = 'Your slip'; $('#tgt').hidden = true; fdButton(ls); dkButton(ls); hrButton(ls); bookNote(ls); save(); if (typeof renderSaved === 'function') renderSaved(); return; }
    ul.innerHTML = ls.map(function(l){ var lad = !isGL(l) && !isTD(l) && l.m !== 'First TD' && ladderOf(l).length > 1, tm2 = isGL(l) ? (l.side || l.tm || '') : l.tm, glf = isGL(l) && !started(l.g) ? glFader(l) : '', gln = glf ? (l.m === 'Spread' ? l.gl.side : (l.gl.side === 'OVER' ? 'Over' : 'Under')) : '';
      return '<li class="l2" data-gm="nfl|' + esc(l.g) + '"' + gmT(l.g) + '><i class="hm"' + (tm2 ? ' data-hm="' + esc(tm2) + '" role="img" aria-label="' + esc(tm2) + '"' : '') + '></i><div class="t"><b>' + (isGL(l) ? esc(gln || l.pl) : '<a class="pnl" href="/player/' + plSlug(l.pl) + '/">' + esc(l.pl) + '</a>') + ' ' + (isGL(l) ? '<small class="glsrc">' + esc(gln ? l.m.toLowerCase() : l.ms) + (l.src === 'fd' ? '' : ' · consensus') + '</small>' : l.m === 'First TD' ? 'first TD scorer' : l.m === 'Anytime TD' ? 'anytime TD' : /^\d\+ TD$/.test(l.m) ? esc(l.m) : esc(lms(l)) + (lad ? '' : ' ' + lnTxt(l))) + (liveG(l.g) ? '' : riskTag(l) + flagMark(l)) + '</b>'
        + (lad ? '<span class="ln2">' + fader(l, 'sl') + '</span>' + ladBtn(l) : glf ? '<span class="ln2">' + glf + '</span>' : '')
        + '<small>' + (over(l.g) ? '<em class="stx">Game over</em> · ' : '') + esc(l.tm) + ' vs ' + esc(l.opp) + (liveG(l.g) ? ' · ' + BSLV.tag(lvText(l), BSLV.q && BSLV.q({k: legKey(l), g: l.g, gl: l.gl, tm: l.tm}, 'nfl')) : l.nm ? ' · <b class="nmr">no model read</b> · book ' + pc(l.bk) : ' · model ' + pc(l.p) + ' vs book ' + pc(l.bk) + ' · <i class="e ' + (l.e>=0?'up':'dn') + '">' + (l.e>=0?'+':'') + (l.e*100).toFixed(1) + '</i>') + '</small></div>'
        + '<em class="o2"' + (liveG(l.g) ? ' style="font-size:13px;color:var(--mute)">live' : '>' + (l.src === 'cons' ? 'Mkt ' : '') + am(l.o)) + '</em><button class="x" type="button" data-i="' + l.i + '" aria-label="remove">✕</button>' + tdSw(l) + (liveG(l.g) ? '' : whyBlock(l)) + '</li>'; }).join('');
    var bls = bookLegs(ls), implied = ls.length - bls.length;
    var sp = slipPrice(ls), bookDec = sp.d, bookP = 1/bookDec;
    var ind = ls.reduce(function(a,l){ return a*l.p; }, 1), fair = joint(ls);
    var ev = fair*bookDec - 1;
    var sameGame = {}; ls.forEach(function(l){ sameGame[l.g] = (sameGame[l.g]||0) + 1; }); var sgp = Object.keys(sameGame).filter(function(g){ return sameGame[g] > 1; });
    var __pm =
      '<div><small>FanDuel price</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + decToAm(bookDec) + '</b><span>' + (sp.quoted ? 'the price you typed · our estimate was ≈ ' + decToAm(sp.est) : sp.same ? 'same-game estimate' + (sp.rng ? ' · likely ' + decToAm(sp.rng[0]) + ' to ' + decToAm(sp.rng[1]) + ' (four in five slips this long landed that close)' : '') + ' · legs multiply to ' + decToAm(sp.mult) : 'legs multiplied') + (implied ? ' (implied anytime TD not counted)' : '') + ' · implies ' + pc(bookP) + '</span></div>' +
      '<div><small>Model fair</small><b>' + toAm(fair) + '</b><span>' + pc(fair) + ' to hit' + (Math.abs(fair-ind) > 0.002 ? ' · ' + pc(ind) + ' if independent' : '') + '</span></div>' +
      '<div><small>Edge</small><b class="e ' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + ' pts</b></div>' +
      '<div><small>EV per $1</small><b class="e ' + (ev>=0?'up':'dn') + '">' + (ev>=0?'+$':'−$') + Math.abs(ev).toFixed(2) + '</b></div>' +
      '<div class="wide"><small>Payout on $10 at ' + (sp.same && !sp.quoted ? 'about that price' : 'the FanDuel price') + '</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + '$' + (10*bookDec).toFixed(2) + '</b></div>' +
      (sp.same && !sp.quoted ? '<div class="wide sgwhy"><small>Why not the legs multiplied</small><span>' + esc(sgWhy()) + ' Check the quote on FanDuel before you bet.</span></div>' : '') +
      (sp.same ? '<div class="wide sgq"><small>' + (sp.quoted ? 'Using FanDuel\'s price for this slip' : 'Type FanDuel\'s price for this slip') + '</small><span class="sgqr"><button type="button" id="sgqSign" data-s="' + (sp.quoted < 0 ? '-' : '+') + '" aria-label="' + (sp.quoted < 0 ? 'Minus price - tap for plus' : 'Plus price - tap for minus') + '">' + (sp.quoted < 0 ? '\u2212' : '+') + '</button><input id="sgq" type="text" inputmode="numeric" autocomplete="off" maxlength="7" placeholder="' + String(decToAm(sp.quoted ? sp.est : bookDec)).replace(/^[+-]/, '') + '" value="' + (sp.quoted ? Math.abs(sp.quoted) : '') + '" aria-label="FanDuel\'s price for this exact slip"><button type="button" id="sgqGo">' + (sp.quoted ? 'Update' : 'Use it') + '</button>' + (sp.quoted ? '<button type="button" id="sgqClr">Back to the estimate</button>' : '') + '</span></div>' : '') + stakeRow(fair, bookDec, ls.length) + bookRow(ls, sp.mult);
    // owner 11/28 9:12 PM: the slip looks like the betslip sheet on every page - two tiles up top (the price, the model's chance); the full
    // table (fair odds, edge, EV, payout, the same-game note and the typed FanDuel quote) folds under "More numbers"
    $('#price').innerHTML = '<div><small>FanDuel price</small><b>' + (sp.same && !sp.quoted ? '≈ ' : '') + decToAm(bookDec) + '</b><span>' + (sp.quoted ? 'the price you typed · our estimate was ≈ ' + decToAm(sp.est) : sp.same ? 'same-game estimate · legs multiply to ' + decToAm(sp.mult) : ls.length === 1 ? 'this leg' : 'legs multiplied') + '</span></div>'
      + '<div><small>Model</small><b>' + pc(fair) + '</b><span>to hit · fair ' + toAm(fair) + ' · edge <i class="e ' + (fair-bookP>=0?'up':'dn') + '">' + (fair-bookP>=0?'+':'') + ((fair-bookP)*100).toFixed(1) + '</i></span></div>';
    var LVL = ls.filter(function(l){ return liveG(l.g); }); if(LVL.length){ $('#price').innerHTML = BSLV.tiles(LVL.length); __pm = '<div class="wide"><span>' + esc(BSLV.note(LVL.map(lvText))) + '</span></div>'; }
    var __pmb = $('#priceMore'); if(__pmb) __pmb.innerHTML = __pm;
    $('#take').style.display = LVL.length ? 'none' : ''; $('#take').innerHTML = 'Take it at <b>' + toAm(fair*0.95) + '</b> or better' + (sgp.length ? ' — it has same-game legs, so compare that number to FanDuel\'s same-game quote, not the multiplied price.' : '.');
    // 12/4 (brief #9: "plainer conflict explanations"): every slip note is written twice. The old line stays in `flags` - the Sweep
    // verdict and the "cannot win" banner read those words - and a plain one goes in `notes` with its kind: fix (the slip cannot win, or
    // cannot be placed, as it stands - with a button that does the fix where there is only one), fight (legs that work against each
    // other), risk (legs that fall together) and info (how it is priced). Fix, fight and risk notes show under the legs; info stays
    // under "More numbers".
    var flags = [], notes = [];
    function note(k, raw, plain, fix){ flags.push(raw); notes.push({k: k, t: plain, fix: fix || null}); }
    function nm(a){ return a.length <= 1 ? (a[0] || '') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }
    function legWord(n){ return n === 1 ? 'leg' : 'legs'; }
    function un(a){ return a.filter(function(x, i){ return a.indexOf(x) === i; }); }   // a player named once, however many of his legs
    if(sgp.length && !LVL.length) note('info', sgp.length + ' game' + (sgp.length>1?'s':'') + ' with multiple legs (correlation priced in)',
      (sgp.length > 1 ? sgp.length + ' games have' : 'One game has') + ' more than one leg. The chance above already allows for how legs from the same game rise and fall together.');
    // 12/5: a price-only leg's "chance" is FanDuel's own price, so the slip's model number says nothing for or against it
    var nmP = un(ls.filter(function(l){ return l.nm; }).map(function(l){ return l.pl; }));
    if(nmP.length) note('read', 'no model read: ' + nmP.join(', '), nm(nmP) + (nmP.length > 1 ? ' have' : ' has') + ' no model read, so the model chance above counts FanDuel\'s own price for ' + (nmP.length > 1 ? 'those legs' : 'that leg') + ' - it says nothing for or against ' + (nmP.length > 1 ? 'them' : 'it') + '. Play ' + (nmP.length > 1 ? 'them' : 'it') + ' on the opportunity.');
    var pls = {}; ls.forEach(function(l){ pls[l.pl] = (pls[l.pl]||0)+1; }); var dupe = Object.keys(pls).filter(function(p){ return pls[p] > 1; });
    if(dupe.length) note('risk', 'same player twice: ' + dupe.join(', '), nm(dupe) + (dupe.length > 1 ? ' are each' : ' is') + ' in this slip more than once. One quiet game from ' + (dupe.length > 1 ? 'either' : 'him') + ' loses every one of those legs.');
    // owner 11/15 (legs that fail together): the quarterback's passing legs and his pass catchers' receiving legs are one bet on that
    // passing game (keep in step with sweep.dependence), and the correlation matrix says how many separate bets the slip really is
    // owner 11/15 (show the real hit rate for the price): l.hp = what graded legs at this price in this market have hit, nudged by the model
    if(!LVL.length && ls.length >= 2 && ls.every(function(l){ return l.hp || isGL(l); })){ var hj = 1, mj = 1, hs = []; ls.forEach(function(l){ var h = l.hp || l.p || 0.5; hj *= h; mj *= (l.p || h); if(!isGL(l)) hs.push(Math.round(h * 100) + '%'); });
      if(hs.length && mj - hj >= 0.02) note('risk', 'reality check: legs at these prices have hit about ' + hs.join(', ') + ', so this slip is roughly ' + Math.round(hj * 100) + '% to cash before any same-game link (the model alone multiplies to ' + Math.round(mj * 100) + '%)',
        'History check: legs at these prices have hit about ' + nm(hs) + ' of the time. At those rates this slip cashes about ' + Math.round(hj * 100) + '% of the time, less than the ' + Math.round(mj * 100) + '% the model\'s own numbers multiply to (before any same-game link).'); }
    var PASSM = {'Passing Yards':1, 'Receiving Yards':1, 'Receptions':1, 'Longest Reception':1, 'Passing TDs':1, 'Completions':1}, pg = {};
    ls.forEach(function(l){ if(isGL(l) || l.u || !PASSM[l.m] || !l.tm) return; (pg[l.tm] = pg[l.tm] || []).push(l); });
    Object.keys(pg).forEach(function(tm){ var x = pg[tm]; if(ls.length < 3 || x.length < 2 || !(x.length >= 3 || x.length * 2 > ls.length)) return;
      var qb = legs.filter(function(q){ return q.tm === tm && q.pos === 'QB' && q.m === 'Passing Yards'; })[0];
      note('risk', x.length + ' of ' + ls.length + ' legs need ' + tm + '\'s passing game: one bad day from ' + (qb ? qb.pl : 'the quarterback') + ' sinks them together',
        x.length + ' of your ' + ls.length + ' legs need ' + tm + '\'s passing game to work. If ' + (qb ? qb.pl : 'the quarterback') + ' has a bad day, they all lose at once.'); });
    if(ls.length >= 3){ var tot = 0; for(var ci = 0; ci < ls.length; ci++) for(var cj = 0; cj < ls.length; cj++) tot += ci === cj ? 1 : Math.max(0, corr(ls[ci], ls[cj]));
      var neff = ls.length * ls.length / tot; if(neff <= ls.length - 0.8) note('risk', 'these ' + ls.length + ' legs move together enough to act like about ' + neff.toFixed(1) + ' separate bets, so they will tend to win or lose as a group',
        'These ' + ls.length + ' legs tend to win or lose as a group - the slip behaves more like ' + neff.toFixed(1) + ' separate bets than ' + ls.length + '.'); }
    var hiR = ls.filter(function(l){ return !isGL(l) && riskScore(l) >= 4; });
    if(hiR.length) note('risk', hiR.length + ' high-risk leg' + (hiR.length>1?'s':'') + ' (' + hiR.map(function(l){ return l.pl; }).join(', ') + ')',
      nm(un(hiR.map(function(l){ return l.pl; }))) + (un(hiR.map(function(l){ return l.pl; })).length > 1 ? ' are' : ' is') + ' rated high risk - tap the leg\'s ⚠ to see why, or swap to a safer line.');
    var warned = ls.filter(function(l){ return l.w; });
    if(warned.length) note('info', warned.length + ' leg' + (warned.length>1?'s':'') + ' carr' + (warned.length>1?'y':'ies') + ' a model warning',
      warned.length + ' ' + legWord(warned.length) + ' carr' + (warned.length > 1 ? 'y' : 'ies') + ' a model warning (' + nm(un(warned.map(function(l){ return l.pl; }))) + ') - tap the ⚠ beside ' + (warned.length > 1 ? 'each' : 'it') + ' to read it.');
    // owner 11/6 (parlay size): graded Weeks 6-8, legs at -130 or shorter returned about -9% each, and -8% to -23% even with a model edge -
    // a favorite adds price cost to a parlay, not safety. (owner 11/10: "I want the -300/200 slips" - the note keeps the graded fact and ends with
    // the house bar from /how/ instead of telling people off the format the site posts)
    // owner 11/6 (Ravens TNF): 2+ legs that need the same likely blowout loser to show up are one bet on that offense
    var bxt = {}; ls.forEach(function(l){ var g = games[l.g]; if(!g || !l.sc || !g.probs || (isGL(l) && l.m === 'Total')) return; var sw = g.probs.reduce(function(x, y){ return x + (+y || 0); }, 0) || 1;
      var kt = l.tm === g.a ? 3 : l.tm === g.b ? 0 : -1; if(kt < 0) return; if((+g.probs[kt] || 0) / sw >= 0.35 && l.sc[kt] <= l.p - 0.10){ var key = l.tm + '|' + l.g; (bxt[key] = bxt[key] || {tm: l.tm, opp: kt === 3 ? g.b : g.a, pr: (+g.probs[kt] || 0) / sw, n: 0}).n++; } });
    Object.keys(bxt).forEach(function(k){ var x = bxt[k]; if(x.n >= 2) note('fight', x.n + ' legs need ' + x.tm + '\'s offense to show up, and ' + x.opp + ' wins by 10+ ' + Math.round(x.pr * 100) + '% of the time - in that game they all lose together (see "What does this slip need?")',
      x.n + ' legs need ' + x.tm + '\'s offense to show up, but the model has ' + x.opp + ' winning by 10+ in ' + Math.round(x.pr * 100) + '% of its games. In that game all ' + x.n + ' lose together.'); });
    var fav = ls.filter(function(l){ return !isGL(l) && l.o != null && l.o <= -130; });
    if(fav.length >= 2) note('info', fav.length + ' legs at -130 or shorter: graded Weeks 6-16, favorites returned about -9% per leg (-7% even where the model had an edge). Keep the ones where matchup, projection and game script all agree',
      fav.length + ' legs are priced -130 or shorter. Short prices add cost, not safety: graded Weeks 6-16, favorites returned about -9% per leg (-7% even where the model had an edge). Keep the ones where matchup, projection and game script all agree.');
    var neg = ls.filter(function(l){ return l.e < 0 && !liveG(l.g); });
    if(neg.length) note('info', neg.length + ' leg' + (neg.length>1?'s':'') + ' priced worse than the model',
      'FanDuel pays less than the model thinks ' + (neg.length > 1 ? 'these ' + neg.length + ' legs are' : 'this leg is') + ' worth: ' + nm(un(neg.map(function(l){ return l.pl; }))) + '.');
    var mixG = {}; ls.forEach(function(l){ mixG[l.g] = mixG[l.g] || {gl:0, pr:0}; mixG[l.g][isGL(l) ? 'gl' : 'pr']++; });
    if(Object.keys(mixG).some(function(g){ return mixG[g].gl && mixG[g].pr; })) note('info', 'game lines and player legs from the same game are priced together: the model uses how each stat moves with the margin and the total (e.g. QB passing yards rise with the total, RB rushing yards with a lead)',
      'A game line and player legs from the same game are priced together - a quarterback\'s yards rise with the total, a back\'s rushing yards with a lead.');
    ls.forEach(function(x){ if(x.m === 'Moneyline' && ls.some(function(y){ return y.m === 'Spread' && y.g === x.g && y.tm === x.tm; })) note('fight', x.pl + ' and his spread overlap (a cover usually means a win) - the model prices that, but the multiplied FanDuel price overstates the payout; the FanDuel SGP quote will be much shorter',
      x.pl + ' and the same team\'s spread nearly always win together, so they add little chance. FanDuel\'s same-game price will be much shorter than the legs multiplied.'); });
    // owner 10/26 (Javonte Williams 2+ rec on MNF: Dallas led all night, he ran 20+ times and caught nothing): backs catch fewer passes when their
    // team is ahead (2019-26 nflverse: RB1 -0.4 receptions, +2 carries when leading by 10+), so a back's receptions leg works against legs that need his team ahead
    ls.forEach(function(x){ if(x.pos !== 'RB' || (x.m !== 'Receptions' && x.m !== 'Receiving Yards')) return;
      var win = ls.filter(function(y){ return y.g === x.g && y.tm === x.tm && (y.m === 'Moneyline' || y.m === 'Spread'); });
      var rush = ls.filter(function(y){ return y.pl === x.pl && (y.m === 'Rushing Yards' || y.m === 'Rush Attempts'); });
      if(win.length) note('fight', x.pl + ' ' + x.ms.toLowerCase() + ' works against ' + win.map(function(y){ return y.pl; }).join(' / ') + ': when ' + x.tm + ' gets ahead, backs run more and catch less - consider his rushing line instead',
        x.pl + '\'s ' + (x.m === 'Receptions' ? 'catches' : 'receiving yards') + ' leg works against ' + nm(un(win.map(function(y){ return y.pl; }))) + ': when ' + x.tm + ' gets ahead, backs run more and catch less. His rushing line fits this slip better.');
      if(rush.length) note('fight', x.pl + ' rushing and receiving legs pull in opposite directions (big rushing games come with a lead, when backs catch less) - pick one',
        x.pl + '\'s rushing and receiving legs pull against each other: his big rushing games come with a lead, when backs catch less. Keep one.'); });
    var gm = {}; ls.forEach(function(x){ if(x.m === 'Total'){ gm[x.g] = gm[x.g] || {}; gm[x.g][x.gl.side] = 1; } });
    if(Object.keys(gm).some(function(g){ return gm[g].OVER && gm[g].UNDER; })) note('fix', 'over and under on the same game can never both hit', 'This slip has the over and the under on the same game. Only one of them can hit, so the slip cannot win - remove one.');
    var cons = ls.filter(function(l){ return l.src === 'cons'; });
    if(cons.length) note('info', cons.length + (cons.every(isGL) ? ' game line' : ' leg') + (cons.length>1?'s are':' is') + ' priced off the wider market (DraftKings / Hard Rock / consensus), not FanDuel, and cannot be sent to FanDuel - add ' + (cons.length>1?'them':'it') + ' by hand at FanDuel\'s number',
      nm(un(cons.map(function(l){ return l.pl; }))) + ' ' + (cons.length > 1 ? 'are' : 'is') + ' priced off the wider market, not FanDuel, so ' + (cons.length > 1 ? 'they' : 'it') + ' won\'t load into the FanDuel slip - add ' + (cons.length > 1 ? 'them' : 'it') + ' by hand.');
    var gone = ls.filter(function(l){ return over(l.g); });
    if(gone.length){ flags.unshift(gone.length + ' leg' + (gone.length>1?'s are':' is') + ' from a game that is over - FanDuel will not take ' + (gone.length>1?'them':'it') + ', so ' + (gone.length>1?'they are':'it is') + ' left out of the FanDuel slip; remove ' + (gone.length>1?'them':'it'));
      notes.unshift({k: 'fix', t: nm(un(gone.map(function(l){ return l.pl; }))) + (gone.length > 1 ? '\'s games are' : '\'s game is') + ' over. FanDuel won\'t take ' + (gone.length > 1 ? 'those legs' : 'that leg') + ', so ' + (gone.length > 1 ? 'they are' : 'it is') + ' left out of the FanDuel link.',
        fix: {drop: gone.map(function(l){ return l.i; }), label: 'Remove ' + (gone.length > 1 ? 'them' : 'it')}}); }
    var fg = {}; ls.forEach(function(l){ if(l.m === 'First TD') fg[l.g] = (fg[l.g]||0)+1; });
    if(Object.keys(fg).some(function(g){ return fg[g] > 1; })) note('fix', 'two First TD legs in the same game can never both hit - the slip is dead as built', 'Two first-TD legs in the same game - only one player can score first, so the slip cannot win. Remove one.');
    ls.forEach(function(l){ var a = ls.filter(function(x){ return x.m === 'Anytime TD' && x.pl === l.pl; })[0]; if(l.m === 'First TD' && a) note('fix', l.pl + ' first TD already implies his anytime TD - it adds nothing to the model chance and FanDuel will not pay for it, so it is left out of the price; remove it',
      l.pl + '\'s first TD already means he scores, so his anytime TD adds nothing - and FanDuel won\'t pay for both.', {drop: [a.i], label: 'Remove his anytime TD'}); });
    if(ls.some(function(l){ return l.m === 'First TD'; }) && !flags.some(function(f){ return f.indexOf('never both') >= 0; })) note('info', 'First TD is a high-variance market: the model treats it as independent of the other legs except the rules above',
      'First TD is a long shot by nature: the model prices it on its own, apart from the other legs.');
    if(flags.some(function(f){ return f.indexOf('never both') >= 0 || f.indexOf('slip is dead') >= 0; })){ $('#take').innerHTML = '<b>This slip cannot win as built</b> - see the warning below.'; }
    var NH = {fix: 'Fix before you bet', fight: 'Legs working against each other', risk: 'Legs that fall together', read: 'No model read', info: 'Worth knowing'};
    function noteGroups(ks){ return ks.map(function(k){ var x = notes.filter(function(n){ return n.k === k; }); if(!x.length) return '';
      return '<div class="nt ' + k + '"><b>' + NH[k] + '</b><ul>' + x.map(function(n){ return '<li>' + esc(n.t) + (n.fix ? '<br><button type="button" class="ntfix" data-ntdrop="' + n.fix.drop.join(',') + '">' + esc(n.fix.label) + '</button>' : '') + '</li>'; }).join('') + '</ul></div>'; }).join(''); }
    var sn = $('#snotes'); if(sn){ var top = noteGroups(['fix', 'fight', 'risk', 'read']); sn.innerHTML = top; sn.hidden = !top; }
    $('#flags').innerHTML = noteGroups(sn ? ['info'] : ['fix', 'fight', 'risk', 'read', 'info']);
    try { if(LVL.length) sweepBlock([], 0, 1, []); else sweepBlock(ls, fair, bookDec, flags); } catch(e){ var _sv = $('#sweepv'); if(_sv) _sv.hidden = true; }
    $('.slipbar b').textContent = ls.length + ' leg' + (ls.length>1?'s':'') + (LVL.length ? ' · live' : ' · FD ' + (sp.same && !sp.quoted ? '≈' : '') + decToAm(bookDec));   // owner 12/6 11:18 PM: no fair price on the closed slip bar (it stays inside the open slip)
    XR = {ls: ls, dec: LVL.length ? null : bookDec, fair: LVL.length ? null : fair, same: sp.same && !sp.quoted};
    fdButton(ls); dkButton(ls); hrButton(ls); bookNote(ls); syncTarget(ls, sp.mult, sp.same);
    save(); if (typeof renderSaved === 'function') renderSaved();
  }
  function bookRow(ls, fdDec){ var dk = bookParlay(ls, 'dk'), hr = bookParlay(ls, 'hr'); if (dk == null && hr == null) return '';
    var rows = [['FanDuel', fdDec]]; if (dk != null) rows.push(['DraftKings', dk]); if (hr != null) rows.push(['Hard Rock', hr]); var best = rows.reduce(function(b, r){ return r[1] > b[1] ? r : b; });
    return '<div class="wide books3"><small>Same slip at each book (legs multiplied; SGP quotes differ)</small>' + rows.map(function(r){ var sub = (r[0] === 'DraftKings' && bookSubbed(ls, 'dk')) || (r[0] === 'Hard Rock' && bookSubbed(ls, 'hr')); return '<span class="' + (r[0] === best[0] ? 'best' : '') + '">' + r[0] + ' <b>' + (sub ? '≈' : '') + decToAm(r[1]) + '</b></span>'; }).join('') + (dk == null && ls.length ? '<i>DraftKings: not every leg priced</i>' : '') + (bookSubbed(ls, 'dk') || bookSubbed(ls, 'hr') ? '<i>≈ uses that book\'s nearest line for a leg it doesn\'t post</i>' : '') + '</div>'; }
  /* 12/23 (owner, a slip with DraftKings and Hard Rock greyed: "Why don't I have hard rock or draft kings available"): a book's button
     used to open only when it priced every leg. Now it opens with the legs it has, the way FanDuel's does, and bookNote names the rest
     to add by hand there. Hidden only when the book has none of the legs still to play. */
  function bkHave(ls, b){ return ls.filter(function(l){ return goes(l.g, b) && bookPick(l, b); }); }
  function bkButton(ls, b, sel, nm, mk){ var a = $(sel); if(!a) return; var have = bkHave(ls, b), live = ls.filter(function(l){ return !over(l.g); }), url = have.length ? mk(have) : null;
    if (!url){ a.style.display = 'none'; a.setAttribute('aria-disabled', 'true'); a.href = '#'; a.title = nm + ' has none of these legs'; return; }
    a.style.display = ''; a.removeAttribute('aria-disabled'); a.href = url; a.title = 'Opens ' + nm + ' with ' + (have.length < live.length ? have.length + ' of ' + live.length : 'these ' + have.length) + ' legs on the betslip'; }
  function dkButton(ls){ bkButton(ls, 'dk', '#senddk', 'DraftKings', dkUrl); }
  function hrButton(ls){ bkButton(ls, 'hr', '#sendhr', 'Hard Rock Bet', hrUrl); }
  /*SLIPLINK<*/
  function fdUrl(ls){
    var ok = ls.map(lvids).filter(function(l){ return l.fd && l.fd.m && l.fd.s && !fdShut(l.g); });
    if(!ok.length) return null;
    if(ok.length === 1 && ok[0].fd.u) return ok[0].fd.u;
    return 'https://sportsbook.fanduel.com/addToBetslip?' + ok.map(function(l, i){ return 'marketId[' + i + ']=' + encodeURIComponent(l.fd.m) + '&selectionId[' + i + ']=' + encodeURIComponent(l.fd.s); }).join('&');
  }
  /*>SLIPLINK*/
  function fdButton(ls){
    var a = $('#sendfd'), note = $('#fdnote'); if(!a) return;
    var missing = ls.map(lvids).filter(function(l){ return !(l.fd && l.fd.m && l.fd.s); });
    var url = fdUrl(ls);
    if(!D.nlink){ a.style.display = 'none'; note.textContent = ''; return; }
    a.style.display = '';
    if(!quickReady() && ls.length){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; note.textContent = 'Loading the FanDuel link…'; return; }   // 12/14: the ids are in the quick file
    if(!url){ a.setAttribute('aria-disabled', 'true'); a.href = '#'; note.textContent = ls.length ? 'FanDuel IDs are not available for these legs yet.' : ''; return; }
    a.removeAttribute('aria-disabled'); a.href = url;
    note.textContent = (window.BSLV ? BSLV.note(ls.filter(function(l){ return liveG(l.g); }).map(lvText)) : '') + 'Opens the FanDuel app or site with ' + (ls.length - missing.length) + ' of ' + ls.length + ' leg' + (ls.length>1?'s':'') + ' in your betslip at FanDuel\'s current price' + (missing.length ? ' (' + missing.map(function(l){ return l.pl; }).join(', ') + ' not linkable — add by hand)' : '') + '. Set your stake there.';
  }
  // ---- target-price fader: choose one rung per ladder so the slip's FanDuel price lands near the target ----
  var TGT = {min: 1, max: 1, busy: false};
  function slipGroups(){
    var ls = slipLegs(); return ls.map(function(l){ var g = ladderOf(l); if(!(g && g.length > 1 && l.m !== 'Anytime TD')) return [l];
      var c = st.clean ? g.filter(function(x){ return !x.w || sel[x.i]; }) : g; return c.length > 1 ? c : g; });
  }
  function priceRange(){
    var gs = slipGroups(); var lo = 1, hi = 1;
    gs.forEach(function(g){ var ds = g.map(function(l){ return dec(l.o); }); lo *= Math.min.apply(null, ds); hi *= Math.max.apply(null, ds); });
    return [lo, hi];
  }
  function sliderToDec(v){ return Math.exp(Math.log(TGT.min) + (v/1000) * (Math.log(TGT.max) - Math.log(TGT.min))); }
  function decToSlider(d){ return Math.round(1000 * (Math.log(d) - Math.log(TGT.min)) / Math.max(1e-9, Math.log(TGT.max) - Math.log(TGT.min))); }
  // 12/5 (owner 10:13 AM, a 13-leg slip: "When I adjust the slider, the betslip freezes and doesn't work"): the search tried every mix of
  // rungs, 8 a ladder - 8^13 is 550 billion slips, so past about 8 legs the page never came back. It now takes the legs one at a time and
  // keeps, for each price step (0.3% apart in log price), only the mix with the best edge that reaches it: at most a few hundred thousand
  // sums at 13 legs. Every rung counts now (the 8-rung cap also kept the slider's own "longest" end out of reach). Same rule as before: the
  // price nearest the target wins; within 8% of it, the best edge. TGT_STEP and slipSearch are window-visible for tests/target_slider.py.
  var TGT_STEP = 0.003;
  function slipSearch(gs, targetDec){
    var lt = Math.log(targetDec), states = new Map(); states.set(0, {ld: 0, ev: 0, p: null});
    gs.forEach(function(g){
      var rungs = g.map(function(l){ return {l: l, lg: Math.log(dec(l.o)), e: l.e || 0}; }).filter(function(r){ return isFinite(r.lg); });
      if(!rungs.length) rungs = [{l: g[0], lg: 0, e: 0}];   // a leg with no price stays in the slip and leaves the total alone
      var nx = new Map();
      states.forEach(function(s){ rungs.forEach(function(r){ var ld = s.ld + r.lg, ev = s.ev + r.e, b = Math.round(ld / TGT_STEP), cur = nx.get(b);
        if(!cur || ev > cur.ev) nx.set(b, {ld: ld, ev: ev, p: {l: r.l, up: s.p}}); }); });
      states = nx;
    });
    var best = null;
    states.forEach(function(s){ var dist = Math.abs(s.ld - lt), score = (dist <= 0.08 ? 0 : dist) * 10 - s.ev;   // inside the band: pure edge; outside: distance dominates
      if(!best || score < best.score) best = {score: score, s: s}; });
    if(!best) return null;
    var chosen = []; for(var p = best.s.p; p; p = p.up) chosen.unshift(p.l);
    return {chosen: chosen, dec: Math.exp(best.s.ld), states: states.size};
  }
  window.__bsSlipSearch = function(t){ var gs = slipGroups(); return gs.length ? slipSearch(gs, t) : null; };
  window.__bsSlipGroups = function(){ return slipGroups(); };
  /* owner 12/5 11:30 PM ("the top slider should act as a teaser affecting all"): one notch moves every leg one line together - a prop along its
     ladder, a spread or a total along FanDuel's alternate lines (gladOf), the safer way to the left and the longer way to the right; a leg at
     the end of its ladder stays there, a leg with no ladder does not move. The notches count from the slip as it was when the slider was last
     touched; any other change (a leg in or out, a ‹ ›) starts them again from there. Until 12/5 the slider re-picked rungs for a target price
     (slipSearch above, kept for tests/target_slider.py's enumeration check); the owner asked for the teaser instead. */
  function ladFor(l){ if(isTD(l) || l.m === 'First TD' || /^\d\+ TD$/.test(l.m)) return null; if(isGL(l)) return gladOf(l);
    var g = ladderOf(l); if(!(g && g.length > 1)) return null; var c = st.clean ? g.filter(function(x){ return !x.w || sel[x.i]; }) : g; c = c.length > 1 ? c : g; return c.indexOf(l) >= 0 ? c : null; }
  function selSig(){ return Object.keys(sel).filter(function(i){ return sel[i]; }).sort().join(','); }
  function teaseBase(){ var t = slipLegs().map(function(l){ var g = started(l.g) ? null : ladFor(l), i = g ? g.indexOf(l) : -1; return i >= 0 ? {l: l, g: g, i: i} : {l: l, g: [l], i: 0}; });
    var lo = 0, hi = 0; t.forEach(function(x){ lo = Math.max(lo, x.i); hi = Math.max(hi, x.g.length - 1 - x.i); }); return {legs: t, lo: -lo, hi: hi}; }
  function teasePick(b, n){ var used = {}; return b.legs.map(function(x){ var r = x.g[Math.max(0, Math.min(x.g.length - 1, x.i + n))]; if(used[r.i]) r = x.l; used[r.i] = 1; return r; }); }
  function teaseDec(b, n){ return teasePick(b, n).reduce(function(d, l){ return l.o != null ? d * dec(l.o) : d; }, 1); }
  function teaseTo(n){ var b = TGT.base; if(!b) return; var ls = teasePick(b, n);
    sel = {}; ls.forEach(function(l){ sel[l.i] = true; if(!isGL(l)){ var g = ladderOf(l); if(g && g.length > 1) pick[l.pl + '|' + l.m] = g.indexOf(l); } });
    TGT.s = n; TGT.busy = true; renderList(); renderSlip(); TGT.busy = false; TGT.last = selSig(); }
  window.__bsTease = function(n){ if(n == null) return TGT.base ? {lo: TGT.base.lo, hi: TGT.base.hi, s: TGT.s} : null; teaseTo(n); };   // tests/target_slider.py
  function syncTarget(ls, bookDec, same){
    var box = $('#tgt'), rg = $('#tgtRange'); if(!box || !rg) return;
    if(!TGT.busy && TGT.last !== selSig()){ TGT.base = teaseBase(); TGT.s = 0; TGT.last = selSig(); }   // the slip changed some other way: the notches start again here
    var b = TGT.base, lab = box.querySelector('.row span'); if(lab) lab.textContent = 'Teaser · every line moves together' + (same ? ' (legs multiplied)' : '');
    if(!ls.length || !b || b.hi - b.lo < 1 || ls.some(function(l){ return liveG(l.g); })){ box.hidden = true; return; }
    box.hidden = false; rg.min = String(b.lo); rg.max = String(b.hi); rg.step = '1';
    $('#tgtMin').textContent = 'safest ' + decToAm(teaseDec(b, b.lo)); $('#tgtMax').textContent = 'longest ' + decToAm(teaseDec(b, b.hi));
    $('#tgtVal').textContent = decToAm(bookDec);
    if(!TGT.busy) rg.value = String(TGT.s);
  }
  // owner 10/29 ("everything needs to be way more fluid"): + Add / In slip no longer rebuilds the whole list (80 cards of innerHTML per tap,
  // which dropped the scroll position and stalled the tap on phones). syncSel flips just the buttons for that leg wherever it is on the page.
  function syncSel(i){ var on = !!sel[i], lab = on ? 'In slip \u2713' : '+ Add';
    $$('[data-i="' + i + '"]').forEach(function(el){
      if(el.classList.contains('glb')){ el.classList.toggle('in', on); return; }
      $$('button', el).forEach(function(b){ if(b.closest('[data-i]') !== el || b.disabled) return; var t = b.textContent.trim(); if(t === '+ Add' || t.indexOf('In slip') === 0){ b.classList.toggle('in', on); b.textContent = lab; } });
    }); }
  // ---- Ask BetSweep (owner 11/5) lived here as a box above the grid. Owner 11/11 12:15 AM: "Can ask betsweep just be on the Menu? ... it doesn't
  // have to be actually on any page itself" - it is in the site menu on every page now (ask.py). On this page it reads this board (window.__BS)
  // and adds to this slip through the three hooks below, so a leg added from the menu lands in the slip without a reload.
  window.bsSlipToggle = function(k){ var i = KEYIDX[k]; if(i == null) return null; var was = !!sel[i]; toggle(i); return was === !!sel[i] ? null : !!sel[i]; };   // true = now in, false = out, null = refused
  window.bsSlipHas = function(k){ var i = KEYIDX[k]; return i != null && !!sel[i]; };
  window.bsSlipCount = function(){ return Object.keys(sel).length; };
  // ---- best legs near -110 (owner 11/11 8:28 AM): the Beat the model list as a strip above the grid. D.sug = [slip key, pos, [[stat, off, def], ...]]
  (function(){ var S = D.sug || [], grid = document.querySelector('.grid'); if(!S.length || !grid) return;
    var side = 'over', pos = '', box = document.createElement('section'); box.className = 'bq'; box.id = 'bq';
    box.innerHTML = '<div class="bqh"><b>Best legs near -110</b><small>the model\'s most likely first · swipe</small></div><div class="bqf" role="group" aria-label="Filter the best legs"><button type="button" data-side="over" class="on">Overs</button><button type="button" data-side="under">Unders</button><i></i><button type="button" data-pos="" class="on">All</button><button type="button" data-pos="QB">QB</button><button type="button" data-pos="RB">RB</button><button type="button" data-pos="WR">WR</button><button type="button" data-pos="TE">TE</button></div><div class="bql" id="bql"></div>';
    grid.parentNode.insertBefore(box, grid); var ul = box.querySelector('#bql');
    function out(l){ try { var v = window.BSRisk && BSRisk.verdict ? BSRisk.verdict(l.pl, l.m) : null; return !!(v && v.level === 'block'); } catch(e){ return false; } }
    function cardHtml(s){ var i = KEYIDX[s[0]], l = i == null ? null : legs[i]; if(!l || started(l.g) || out(l) || (!!l.u) !== (side === 'under') || (pos && s[1] !== pos)) return '';
        var g = games[l.g] || {}, on = !!sel[i];
        var mu = s[2].map(function(m){ return '<span class="mup" title="' + esc(l.tm) + ' ' + s[1] + 's rank #' + m[1] + ' in ' + esc(m[0]) + ' produced; ' + esc(l.opp) + ' ranks #' + m[2] + ' allowed to ' + s[1] + 's"><i style="background:' + rankColor(l.u ? 33 - m[1] : m[1]) + '">' + esc(l.tm) + ' ' + s[1] + 's #' + m[1] + '</i><b>vs</b><i style="background:' + rankColor(l.u ? 33 - m[2] : m[2]) + '">' + esc(l.opp) + ' def #' + m[2] + '</i></span><em>' + esc(m[0]) + '</em>'; }).join('');
        return '<div class="bqc' + (on ? ' on' : '') + '"><div class="t"><b>' + hmI(l.tm) + esc(l.pl) + '<i>' + s[1] + '</i></b><strong>' + pc(l.p) + '</strong></div><small>' + esc(isTD(l) ? l.ms : l.ms + ' ' + lnTxt(l)) + ' · ' + am(l.o) + '</small><small>' + esc(l.tm) + ' v ' + esc(l.opp) + (g.kick ? ' · ' + esc(g.kick) : '') + '</small>' + h5(l) + '<div class="mu">' + mu + '</div><button type="button" data-i="' + i + '" aria-pressed="' + on + '">' + (on ? 'In slip \u2713' : '+ Add to parlay') + '</button></div>'; }
    function flip(c){ var b = c.querySelector('button[data-i]'), on = !!(b && sel[+b.getAttribute('data-i')]); if(!b || c.classList.contains('on') === on) return;
      c.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.textContent = on ? 'In slip \u2713' : '+ Add to parlay'; }
    /* 11/28: the strip is a sideways scroller with two cards in sight, yet all of them (about 150, each with bars, logos and pills) were
       built in one go: a quarter of the page's work at load, and most of a second on a phone after a tap on a filter. The first cards
       are drawn at once and the rest a batch at a time straight after (the list is aria-busy until the last batch); a batch checks the
       slip again as it lands. paint(true) draws everything in one go and keeps the scroll place - for a strip redrawn under the reader. */
    var FIRST = 6, BATCH = 24, job = 0;
    /* owner 12/3 12:28 AM ("When I press a prop like TD or pass yards or whatever. Can you make it so that the best legs also get
       filtered?"): with a market picked in the "Bet by market" row the strip shows that market only. The week's own list (D.sug) holds
       about 135 legs and few touchdowns or rushing overs, so the strip builds its list for the market from every leg in it, by the same
       rules: one line a player, the rung priced nearest -110, the model 50% or better, the model's most likely first. A touchdown leg has
       one price and is rarely near -110, so for TDs it is every player's leg in the chosen TD market (Anytime / First / 2+ / 3+), the
       model's most likely scorers first, no 50% floor. Over / Under and the position buttons still apply; TDs have no unders. The
       matchup pills are the week list's own when the leg is on it, else the leg's own season ranks (the pill the game cards show). */
    var SUGMU = {}; S.forEach(function(r){ SUGMU[r[0]] = r[2]; });
    function imp(o){ return o < 0 ? -o / (-o + 100) : 100 / (o + 100); }
    function mkTarget(){ if(typeof MKF === 'undefined' || !MKF) return null; if(MKF === 'TD') return side === 'under' ? '' : MKTD; return side === 'under' ? 'Under ' + MKF : MKF; }
    var MKLOW = false;
    function mkList(){ MKLOW = false; var m = mkTarget(); if(m === null) return S; if(!m) return [];
      var best = {};
      legs.forEach(function(l){ if(l.nm || l.m !== m || isGL(l) || started(l.g) || (l.gd || '').indexOf('CONFIRMED') === 0 || l.o == null || l.p == null) return;
        var td = isTD(l); if(!td && (l.o < -250 || l.o > 200)) return;
        var k = l.pl, cur = best[k], d = Math.abs(imp(l.o) - imp(-110));
        if(!cur || (td ? l.p > cur.l.p : d < cur.d)) best[k] = {l: l, d: d}; });
      var all = Object.keys(best).map(function(k){ return best[k].l; }).filter(function(l){ return (!pos || l.pos === pos) && !out(l); })
        .sort(function(a, b){ return b.p - a.p; }), keep = all.filter(function(l){ return isTD(l) || l.p >= 0.5; });
      // nothing in the market clears 50% (rushing overs often): the closest ones still show, and the heading says so
      MKLOW = !keep.length && all.length > 0; if(MKLOW) keep = all.slice(0, 12);
      return keep.slice(0, 40)
        .map(function(l){ var key = legKey(l), mu = SUGMU[key];
          if(!mu){ var o = l.or && l.or[0], d = l.dr && l.dr[0]; mu = (o != null && d != null) ? [[String(l.ms || l.m).toLowerCase(), o, d]] : []; }
          return [key, l.pos, mu]; }); }
    function head(){ var h = box.querySelector('.bqh'); if(!h) return; var m = mkTarget();
      h.innerHTML = m === null ? '<b>Best legs near -110</b><small>the model\'s most likely first · swipe</small>'
        : '<b>Best ' + esc(MKF === 'TD' ? MKTD : mkName(MKF)) + ' legs</b><small>' + (MKF === 'TD' ? 'the model\'s most likely scorers first' : MKLOW ? 'none near -110 clears 50% right now · the closest' : 'near -110 · the model\'s most likely first') + ' · swipe</small>'; }
    function paint(all){ var x = ul.scrollLeft, my = ++job, list = mkList().map(cardHtml).filter(Boolean), n = all ? list.length : Math.min(FIRST, list.length); head();
      if(!list.length){ ul.removeAttribute('aria-busy'); var mt = mkTarget();
        ul.innerHTML = '<p class="bqe">' + (mt === '' ? 'Touchdown legs have no unders.' : 'No ' + (side === 'under' ? 'under' : 'over') + (mt ? ' in ' + esc(MKF === 'TD' ? MKTD : mkName(MKF)) : '') + (pos ? ' for a ' + pos : '') + (mt && MKF === 'TD' ? ' is priced right now.' : ' near -110 clears 50% right now.')) + '</p>'; return; }
      ul.innerHTML = list.slice(0, n).join(''); ul.scrollLeft = x;
      if(n >= list.length){ ul.removeAttribute('aria-busy'); return; }
      ul.setAttribute('aria-busy', 'true');
      (function more(){ setTimeout(function(){ if(my !== job) return; var had = ul.children.length;
        ul.insertAdjacentHTML('beforeend', list.slice(n, n + BATCH).join('')); n += BATCH;
        for(var k = had; k < ul.children.length; k++) flip(ul.children[k]);
        if(n < list.length) more(); else ul.removeAttribute('aria-busy'); }, 30); })(); }
    ul.addEventListener('click', function(e){ var b = e.target.closest('button[data-i]'); if(b) toggle(+b.getAttribute('data-i')); });
    box.querySelector('.bqf').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; if(b.hasAttribute('data-side')) side = b.getAttribute('data-side'); else pos = b.getAttribute('data-pos');
      [].forEach.call(box.querySelectorAll('.bqf button'), function(x){ var on = x.hasAttribute('data-side') ? x.getAttribute('data-side') === side : x.getAttribute('data-pos') === pos; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); ul.scrollLeft = 0; paint(); });
    /* 11/28: a slip change only flips the cards it touches. Every add or remove anywhere on the page used to redraw the whole strip
       (about 150 cards, each with its bars and matchup pills) - most of the wait between a tap on "+ Add" and its answer on a phone.
       The strip is still drawn whole when a filter changes, or when a card on it has kicked off or been ruled out since it was drawn. */
    function sync(){ var stale = false;
      [].forEach.call(ul.querySelectorAll('.bqc'), function(c){ var b = c.querySelector('button[data-i]'), i = b ? +b.getAttribute('data-i') : -1, l = legs[i];
        if(!l || started(l.g) || out(l)){ stale = true; return; }
        flip(c); });
      if(stale) paint(true); }
    document.addEventListener('bs-slip', sync); paint();
    window.bsBqPaint = function(){ ul.scrollLeft = 0; paint(); };   // the market row calls this when the market changes
    window.bsBqMore = function(){ paint(); };   // 12/11: the second file brought the game logs - the cards' hit charts, drawn again where the strip is
  })();
  function toggle(i){ if(sel[i]) delete sel[i]; else { if(over(legs[i].g)) return; if(window.BSRisk && window.BSRisk.blockAdd(legs[i].pl, legs[i].m)) return; sel[i] = true; } syncSel(i); renderSlip(); }
  // ---- owner 11/1 ("Start with 1-4"): how the quick builds and the parlay generator choose legs. Graded Weeks 6-7 (3,298 legs):
  //  - heavy favorites (-250 and shorter) are left out unless the model's own % clears the book's by 3+ pts ("price too short" legs lost
  //    12% per unit; -300..-150 legs hit 61.5% vs 67% implied)
  //  - on a yardage ladder, the rung the model projects 10-25% over beat the 25-50% rungs (hit 56% vs 53%, units -5% vs -14%): when a
  //    player has a 10-25% rung, his 25-50% rungs are skipped
  //  - weakest markets: Longest Reception (-13% per unit) only with a +2 pt edge; Rushing Yards (hit 45% vs 51% model) only with a 10%+ cushion
  var LADB = {}; legs.forEach(function(l){ if(!isGL(l) && !isTD(l) && !l.u && l.proj && l.ln){ var c = l.proj / l.ln - 1; if(c >= 0.10 && c < 0.25) LADB[l.pl + '|' + l.m] = 1; } });
  function smartLeg(l){
    if(isGL(l)) return true;
    if(l.nm) return false;   // 12/5: a price-only leg (no model read) is never picked for anyone
    var pm = l.pm != null ? l.pm : l.p;
    if(l.o <= -250 && !(pm >= l.bk + 0.03)) return false;
    if(l.m === 'Longest Reception' && !(l.e >= 0.02)) return false;
    var cu = (!isTD(l) && !l.u && l.proj && l.ln) ? l.proj / l.ln - 1 : null;
    if(l.m === 'Rushing Yards' && cu != null && cu < 0.10) return false;
    if(cu != null && cu >= 0.25 && cu < 0.5 && LADB[l.pl + '|' + l.m]) return false;
    return true;
  }
  // ---- quick builds ----
  function pickLegs(cands, n, opts){
    var used = {}, usedG = {}, out = [];
    cands.forEach(function(l){ if(out.length >= n) return; if(used[l.pl]) return; if(opts.distinctGames && usedG[l.g]) return;
      // game lines: at most one margin leg (ML or spread) and one total leg per game - two of the same kind are the same bet twice or can't both hit
      if(isGL(l) && out.some(function(x){ return isGL(x) && x.g === l.g && x.gl.k === l.gl.k; })) return;
      used[l.pl] = 1; usedG[l.g] = 1; out.push(l); });
    return out;
  }
  function quick(kind){
    var base, pool = base = legs.filter(function(l){ return !l.w && !l.alt && l.gd.indexOf('CONFIRMED') !== 0 && !started(l.g) && (st.game === 'all' || l.g === st.game) && !(l.z && l.z[0] === 'r') && !(window.BSRisk && window.BSRisk.avoid(l.pl, l.m)) && smartLeg(l); });   // owner 11/1: skip live injury / weather / owner-note risks; smartLeg = the 11/1 leg rules
    var bestOf = {}; pool.forEach(function(l){ var k = l.pl + '|' + l.m; if(!bestOf[k] || l.e > bestOf[k].e) bestOf[k] = l; }); pool = Object.keys(bestOf).map(function(k){ return bestOf[k]; });
    var picks = [];
    if(kind === 'anchor'){ picks = pickLegs(pool.filter(function(l){ return l.o <= -130 && l.e >= -0.005 && (l.o > -250 || l.p >= l.bk); }).sort(function(a,b){ return b.p - a.p; }), 3, {distinctGames: st.game === 'all'}); }
    if(kind === 'value'){ picks = pickLegs(pool.filter(function(l){ return l.o > -250 && l.o < 250 && l.e >= 0.015; }).sort(function(a,b){ return b.e - a.e; }), 4, {distinctGames: st.game === 'all'}); }
    if(kind === 'moon'){ picks = pickLegs(pool.filter(function(l){ return l.o >= 150 && l.e >= 0; }).sort(function(a,b){ return b.e - a.e; }), 5, {distinctGames: st.game === 'all'}); }
    // 12/4 (brief #9, templates; 12/8 below: Sweep-pool legs go first): the Daily Sweep, the house slip - three player overs priced -130 to -199, low risk only (the builder's
    // own risk tag, as the owner's 11/7 rule asks), no touchdowns or game lines, one per player, and each leg holding up in the game's
    // likeliest ending (its chance there at most 3 points under its overall chance), most likely first. In one game when a game is picked.
    // (from every rung the filters keep, not only each player's best-edge one: that is often outside the -130 to -199 band; pickLegs then keeps
    // each player's likeliest rung in the band)
    // 12/4 9 AM: "the model likes" read as the shown edge no worse than -3 points - on the 12/4 board 27 low-risk legs sat in the band
    // and only one had a shown edge of 0 or better (the shown chance leans toward the price), so 0 left the template empty
    // 12/8 (owner 2:13 PM: "Do what you think on the daily sweep"). That afternoon the template was set to legs shown at or above the price
    // with the risk tag off; the evening audit (research/sweep_pool_audit.py, Weeks 10-13 graded on the boards as they stood before
    // kickoff) found the number behind it - 62.6% against 61.2% - counted hard-flagged and Sweep-pool legs the rule itself left out: the
    // legs it really picked went 13 of 25 here (52.0% against 61.0%) and the board had none on most days, as the 12/4 note above warned.
    // What the graded record does say: the Sweep pool - the legs marked sp, PROMO_DESK rule 3 - went 16 of 20 (80.0% against 63.0%) in
    // Weeks 11-13, after 66 of 92 before; the risk SCORE had kept 17 of those 20 out. So: pool legs first, with no risk-score veto (a
    // hard flag - the owner's 11/15 slip rules - or a Wind / Rain / Snow red flag - the weather rule - still keeps one out), then the
    // 12/4 template's legs (low risk, the model within 3 points of the price) to fill what the pool leaves. Every leg must still hold
    // up in the game's likeliest ending.
    // 12/9, said plainly: `base` above already drops every leg that carries ANY red flag (l.w), so the pool legs this button can use
    // are the ones with no red flag at all - what "no risk-score veto" lets in here is a pool leg whose watch flags add up to 2 or 3.
    // The house rule's 12/9 exception (ONE pool leg whose only hard flag is "Fringe role" - PROMO_DESK rule 1) is NOT used by the
    // button: the page's own slip verdict would call that slip risky. The desk's Sweep can carry one; the button fills instead.
    if(kind === 'sweep'){
      var inS = function(l){ var g = games[l.g]; if(isGL(l) || l.u || isTD(l) || /TD/.test(l.m) || l.o == null || l.o > -130 || l.o < -199) return false;
        if(g && g.probs && l.sc){ var top = g.probs.indexOf(Math.max.apply(null, g.probs)); if(l.sc[top] < l.p - 0.03) return false; } return true; };
      var byE = function(a,b){ return (b.e - a.e) || (b.p - a.p); };
      var wxRed = function(l){ return (l.fl || []).some(function(f){ return f[0] === 'bad' && /^(Wind|Rain|Snow)$/.test(f[1]); }); };   // the weather rule
      picks = pickLegs(base.filter(function(l){ return l.sp && inS(l) && !hardFlag(l) && !wxRed(l); }).sort(byE)
        .concat(base.filter(function(l){ return !l.sp && inS(l) && l.e >= -0.03 && riskScore(l) < 2; }).sort(byE)), 3, {distinctGames: st.game === 'all'}); }
    sel = {}; pick = {}; picks.forEach(function(l){ sel[l.i] = true; }); renderList(); renderSlip();
    if(kind === 'sweep' && picks.length < 3){ var tn = document.createElement('div'); tn.className = 'addnote';
      tn.textContent = (picks.length ? 'Only ' + picks.length + ' leg' + (picks.length > 1 ? 's meet' : ' meets') : 'No leg meets') + ' the Daily Sweep rules ' + (st.game === 'all' ? 'on the board' : 'in this game') + ' right now: a player over at -130 to -199 that holds up in the likeliest script - a Sweep-pool leg, or a low-risk one the model has within 3 points of the price.';
      document.body.appendChild(tn); setTimeout(function(){ tn.classList.add('out'); setTimeout(function(){ tn.remove(); }, 400); }, 5200); }
    if(window.innerWidth <= 900) $('.slipwrap').classList.add('open');
  }
  // ---- "Build me a +N" (owner 10/26): the most likely slip near a target price ----
  // Pool: open games only, not confirmed out, one rung per player|market kept per search; optional clean-only / soft-matchup / leave-out.
  // Scope: the game picked in the filters (same-game parlay), else the whole slate with one leg per game.
  // Search: beam over legs ranked by model %, priced fast (legs multiplied), then the finalists are re-priced with the slip's own
  // correlation model (joint()) - model % from the model's probabilities, the FanDuel price from FanDuel's implied probabilities with
  // the same correlations (same-game prices are an ESTIMATE: FanDuel's SGP engine prices correlation its own way and keeps more hold on
  // long slips; owner quotes 10/25-26 came in 0.45-0.95x of this estimate). Ranked by model %; shows the top 3.
  function oddsIn(t){ var v = parseFloat(String(t).replace(/[^0-9.+-]/g, '')); if(!v || Math.abs(v) < 100) return null; return v > 0 ? 1 + v/100 : 1 + 100/(-v); }
  function withP(ls, key){ return ls.map(function(l){ var c = Object.create(l); c.p = l[key]; return c; }); }
  function genRun(){
    var T = oddsIn($('#genT').value); var out = $('#genOut');
    if(!T){ out.innerHTML = '<p class="note">Type a price like +500.</p>'; return; }
    var N = +$('#genN').value, clean = $('#genClean').checked, soft = $('#genSoft').checked, green = $('#genGreen') && $('#genGreen').checked;
    var xs = $('#genX').value.toLowerCase().split(/[,;]+/).map(function(x){ return x.trim(); }).filter(Boolean);
    var one = st.game !== 'all';
    var pool = legs.filter(function(l){ return !started(l.g) && l.gd.indexOf('CONFIRMED') !== 0 && (!one || l.g === st.game) && l.p >= 0.18 && l.o >= -800 && l.o <= 1500 && l.m !== 'First TD'
      && (!clean || !l.w) && (!soft || isSoft(l)) && (!green || isGreen(l)) && !xs.some(function(x){ return l.pl.toLowerCase().indexOf(x) >= 0; }) && l.e >= -0.02 && (l.o > -250 || l.p >= l.bk) && !(l.z && l.z[0] === 'r') && !(window.BSRisk && window.BSRisk.avoid(l.pl, l.m)) && smartLeg(l); });   // owner 11/1: no paying up for -250 and shorter unless model + market rate it above the price
    pool.sort(function(a, b){ return b.p - a.p; }); pool = pool.slice(0, one ? 80 : 160);
    if(pool.length < 2){ out.innerHTML = '<p class="note">Not enough open legs with these settings.</p>'; return; }
    var hiMul = one ? 2.6 : 1.25, loMul = one ? 0.9 : 0.8;
    var beam = [{ls: [], p: 1, d: 1}], fin = [], seen = {};
    function ok(ls, l){ for(var i = 0; i < ls.length; i++){ var x = ls[i]; if(x.pl === l.pl) return false; if(!one && x.g === l.g) return false;
        if(isGL(l) && isGL(x) && x.g === l.g && x.gl.k === l.gl.k) return false; } return true; }
    for(var step = 0; step < N; step++){
      var next = [];
      beam.forEach(function(b){ pool.forEach(function(l){ if(!ok(b.ls, l)) return; var d = b.d * dec(l.o); if(d > T * hiMul) return;
        var ls = b.ls.concat([l]); var key = ls.map(function(x){ return x.i; }).sort().join(','); if(seen[key]) return; seen[key] = 1;
        var st2 = {ls: ls, p: b.p * l.p, d: d}; next.push(st2); if(ls.length >= 2 && d >= T * loMul) fin.push(st2); }); });
      // keep two kinds of partial slips: the most likely ones, and the ones buying the most price per unit of probability (log p / log price),
      // so long targets (+5000) and whole-slate searches still reach the price
      var eff = function(x){ return Math.log(x.p) / Math.max(1e-6, Math.log(x.d)); };
      var byP = next.slice().sort(function(a, b){ return b.p - a.p; }).slice(0, 40), byE = next.slice().sort(function(a, b){ return eff(b) - eff(a); }).slice(0, 80);
      var mk = {}; beam = []; byP.concat(byE).forEach(function(x){ var k = x.ls.map(function(l){ return l.i; }).sort().join(','); if(!mk[k]){ mk[k] = 1; beam.push(x); } });
      if(!beam.length) break;
    }
    if(!fin.length){ out.innerHTML = '<p class="note">Nothing lands near ' + decToAm(T) + ' with these settings - try more legs or a different price.</p>'; return; }
    fin.sort(function(a, b){ return b.p - a.p; }); fin = fin.slice(0, 40);
    var scored = fin.map(function(f){ var pm = joint(f.ls); var same = f.ls.some(function(l, i){ return f.ls.some(function(m, j){ return j !== i && m.g === l.g; }); });
      var est = same ? slipPrice(f.ls).d : f.d; /* same-game: the measured discount (D.sgp) */ return {ls: f.ls, pm: pm, est: est, same: same}; })
      .filter(function(x){ return x.est >= T * 0.8 && x.est <= T * 1.3; });
    scored.sort(function(a, b){ return b.pm - a.pm; });
    var pickd = [], used = {};
    scored.forEach(function(x){ if(pickd.length >= 3) return; var sig = x.ls.map(function(l){ return l.pl; }).sort().join('|'); if(used[sig]) return; used[sig] = 1; pickd.push(x); });
    if(!pickd.length){ out.innerHTML = '<p class="note">Nothing lands near ' + decToAm(T) + ' once same-game correlation is priced in - try more legs.</p>'; return; }
    window.__GEN = pickd;
    out.innerHTML = pickd.map(function(x, k){ return '<div class="sug"><div class="sh"><span>' + x.ls.length + ' legs · model ' + (x.pm < 0.1 ? (x.pm*100).toFixed(1) + '%' : pc(x.pm)) + '</span><b>' + (x.same ? '≈' : '') + decToAm(x.est) + '</b></div><ul>' +
      x.ls.map(function(l){ return '<li>' + esc(legText(l)) + ' <small>' + am(l.o) + ' · ' + pc(l.p) + (l.dr && l.dr[0] != null ? ' · vs ' + esc(l.opp) + ' #' + l.dr[0] : '') + '</small></li>'; }).join('') +
      '</ul><button type="button" data-k="' + k + '">Load into my slip</button> <small class="note">fair ' + toAm(x.pm) + (x.same ? ' · same-game price is an estimate - check FanDuel\'s quote' : '') + '</small></div>'; }).join('');
  }
  $('#genGo').addEventListener('click', genRun);
  $$('#gen .presets button').forEach(function(b){ b.addEventListener('click', function(){ $('#genT').value = b.dataset.t; genRun(); }); });
  $('#genOut').addEventListener('click', function(ev){ var b = ev.target.closest('button[data-k]'); if(!b) return; var x = (window.__GEN || [])[+b.dataset.k]; if(!x) return;
    sel = {}; pick = {}; x.ls.forEach(function(l){ sel[l.i] = true; }); save(); renderList(); renderSlip(); if(window.innerWidth <= 900) $('.slipwrap').classList.add('open'); });
  function genScope(){ var gv = $('#fGame').value, g = gv && gv !== 'all' ? games[gv] : null; $('#genScope').textContent = g ? 'Same-game: ' + g.a + ' · ' + g.b + ' (game picked in the filters)' : 'Whole slate, one leg per game - pick a game in the filters for a same-game parlay'; }
  genScope(); $('#fGame').addEventListener('change', genScope);
  // ---- wire up ----
  var gsel = $('#fGame'); gorder.forEach(function(gid){ if(started(gid)) return; var g = games[gid]; var o = document.createElement('option'); o.value = gid; o.textContent = g.a + ' · ' + g.b + '  ' + g.kick; gsel.appendChild(o); });
  $('#fGame').addEventListener('change', function(){ st.game = this.value; st.limit = 80; renderList(); });
  $('#fMarket').addEventListener('change', function(){ st.market = this.value; st.limit = 80; renderList(); });
  // 11/19: any other player market on the board gets a filter option of its own, so a market FanDuel starts posting never sits unlisted
  (function(){ var sel = $('#fMarket'), have = {}, extra = {}; $$('#fMarket option').forEach(function(o){ have[o.value || o.textContent] = 1; });
    legs.forEach(function(l){ var m = String(l.m || ''); if(l.gl || /^Under /.test(m) || have[m] || m === '2+ TD' || m === '3+ TD') return; extra[m] = 1; });
    var before = Array.prototype.filter.call(sel.options, function(o){ return o.textContent === 'Moneyline'; })[0];
    Object.keys(extra).sort().forEach(function(m){ var o = document.createElement('option'); o.textContent = m; sel.insertBefore(o, before || null); }); })();
  $('#fPos').addEventListener('change', function(){ st.pos = this.value; st.limit = 80; renderList(); });
  $('#fSort').addEventListener('change', function(){ st.sort = this.value; renderList(); });
  $('#fClean').addEventListener('change', function(){ st.clean = this.checked; renderList(); });
  $('#fSoft').addEventListener('change', function(){ st.soft = this.checked; renderList(); });
  $('#fGreen').addEventListener('change', function(){ st.green = this.checked; renderList(); });
  $('#fTier').addEventListener('change', function(){ st.tier = this.checked; renderList(); });
  if(st.tier){ $('#fTier').checked = true; setTimeout(function(){ setView('list'); }, 0); }   // /build/?best=1 opens the leg list on the Model's Best tier
  $('#fFloor').addEventListener('change', function(){ st.floor = this.checked; if(st.floor){ st.sort = 'model'; $('#fSort').value = 'model'; } renderList(); });
  $('#fSnaps').addEventListener('change', function(){ st.snaps = parseFloat(this.value) || 0; st.limit = 80; renderList(); });
  $('#fBest').addEventListener('change', function(){ st.best = this.checked; renderList(); });
  (function(){ var qt = null; $('#fQ').addEventListener('input', function(){ var v = this.value; clearTimeout(qt); qt = setTimeout(function(){ st.q = v; st.limit = 80; renderList(); }, 140); }); })();   // owner 10/29: one render per pause in typing, not per keystroke
  $$('#fOdds button').forEach(function(b){ b.addEventListener('click', function(){ $$('#fOdds button').forEach(function(x){ x.classList.remove('on'); }); b.classList.add('on'); st.odds = b.dataset.v; st.limit = 80; renderList(); }); });
  // ---------------- player cards (owner 10/28): one card per player, every prop in its own box ----------------
  // A box shows one market: a slider over FanDuel's ladder that starts at the main line (the rung whose under FanDuel posts,
  // else the rung priced nearest -110), an Over / Under switch (FanDuel prices unders on the main line only, so Under locks the
  // slider there), the last-5 dots and the matchup rank underneath, then the prices, model %, book % and edge with + Add.
  // The TD box is a switch: Anytime / First (/ 2+ when FanDuel posts it). BOX[player|market] = {i: rung index, side: 'o'|'u'}.
  var BOX = {}, OPENP = {}, UND = {};
  legs.forEach(function(l){ if(l.u) UND[l.pl + '|' + l.m.replace(/^Under /, '')] = l; });
  var TDM = ['Anytime TD', 'First TD', '2+ TD', '3+ TD'];
  // 11/19: the newer markets were on no list here, so a quarterback's "All props" never showed his Passing TDs box (the legs existed since 11/5)
  var MORD = {QB: ['Passing Yards', 'Passing TDs', 'Completions', 'Interceptions', 'Rushing Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Rush + Rec Yards'],
              RB: ['Rushing Yards', 'Rush Attempts', 'Rush + Rec Yards', 'Receiving Yards', 'Receptions', 'Longest Reception', 'Passing Yards'],
              WR: ['Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Rush + Rec Yards', 'Passing Yards'],
              TE: ['Receiving Yards', 'Receptions', 'Longest Reception', 'Rushing Yards', 'Rush + Rec Yards', 'Passing Yards']};
  function ladder(pl, m){ return (GROUPS[pl + '|' + m] || []).filter(function(x){ return !x.u; }); }
  function mainIdx(pl, m){ var g = ladder(pl, m); if(!g.length) return 0; var u = UND[pl + '|' + m];
    if(u){ var want = Math.floor(u.ln) + 1; for(var i = 0; i < g.length; i++) if(Math.round(g[i].ln) === want) return i; }
    // owner 11/1: default to the rung 10-25% under his projection (Weeks 6-7: those lines hit 56%; 25-50% under hit 53% at worse prices),
    // best edge among them; otherwise the rung priced closest to -110 as before
    var pj = g[0] && g[0].proj, cand = [];
    if(pj && !isTD(g[0]) && g[0].m !== 'Longest Reception') g.forEach(function(x, i){ if(x.ln > 0 && x.o != null && x.o >= -400 && pj / x.ln - 1 >= 0.10 && pj / x.ln - 1 <= 0.25) cand.push(i); });
    if(cand.length){ var bi = cand[0]; cand.forEach(function(i){ if((g[i].e || 0) > (g[bi].e || 0)) bi = i; }); return bi; }
    var best = 0, bd = 1e9; g.forEach(function(x, i){ var d = Math.abs((x.o == null ? 9999 : x.o) + 110); if(d < bd){ bd = d; best = i; } }); return best; }
  function overTxt(l){ return 'Over ' + (Math.round(l.ln) - 0.5); }
  function boxLeg(pl, m){ var s = BOX[pl + '|' + m]; var g = ladder(pl, m); if(!g.length) return null;
    if(s && s.side === 'u' && UND[pl + '|' + m]) return UND[pl + '|' + m];
    var i = s && s.i != null ? Math.max(0, Math.min(g.length - 1, s.i)) : mainIdx(pl, m); return g[i]; }
  function posMatch(l){ var pr = (D.posr || {})[l.opp]; var r = pr && pr[l.pos]; var oq = (D.osr || {})[l.tm]; var o = oq && oq[l.pos];
    var hl = {QB: 'pass yds', RB: 'rush yds', WR: 'rec yds', TE: 'rec yds'}[l.pos] || '';
    var pill = mupill({tm: l.tm, opp: l.opp, or: o, dr: r}); return pill ? '<span class="mul"><span class="mulp">' + l.pos + ' </span>' + hl + '</span>' + pill : ''; }
  function pricesHtml(l){ var rows = [[l.src === 'cons' ? 'Mkt' : 'FD', l.o]]; if(l.bks && l.bks.dk && l.bks.dk.o != null) rows.push(['DK', l.bks.dk.o]); if(l.bks && l.bks.hr && l.bks.hr.o != null) rows.push(['HR', l.bks.hr.o]);
    var best = rows.reduce(function(b, r){ return dec(r[1]) > dec(b[1]) ? r : b; });
    return rows.map(function(r){ return '<span class="' + (rows.length > 1 && r[0] === best[0] ? 'best' : '') + '"><small>' + r[0] + '</small>' + am(r[1]) + '</span>'; }).join(''); }
  function addBtn(l){ return over(l.g) && !sel[l.i] ? '<button type="button" class="add lockd" disabled>Started</button>' : '<button type="button" class="add' + (sel[l.i] ? ' in' : '') + '">' + (sel[l.i] ? 'In slip ✓' : '+ Add') + '</button>'; }
  function boxBody(l){   // the parts that change with the slider / switch
    // 12/9: no "proj" beside a longest-reception rung (here and in the list rows): the Leg Board's "Model proj" on those rows is his
    // projected RECEPTIONS, so the box said "proj 6.11" under a 30-yard line
    return '<div class="pbm">' + l5(l) + mupill(l) + (l.proj != null && !isTD(l) && l.m !== 'Longest Reception' ? '<small class="proj">proj ' + l.proj + '</small>' : '') + '</div>' +
      '<div class="pbp"><span class="pbk">' + pricesHtml(l) + '</span>' + (l.nm ? '<span class="pbn nmr" title="No model read: the model has no projection for him this week, so this is FanDuel\'s price as posted"><b>—</b><small>no model read</small></span><span class="pbn"><b>' + pc(l.bk) + '</b><small>book</small></span><span class="pbn nmr"><b>—</b><small>edge</small></span>' : '<span class="pbn"><b>' + pc(l.p) + '</b><small>model' + trk(l) + '</small>' + scChip(l) + omChip(l) + sdChip(l) + '</span><span class="pbn"><b>' + pc(l.bk) + '</b><small>book</small></span><span class="pbn"><b class="e ' + (l.e >= 0 ? 'up' : 'dn') + '">' + (l.e >= 0 ? '+' : '') + (l.e*100).toFixed(1) + '</b><small>edge</small></span>') + addBtn(l) + '</div>' + tierChip(l);
  }
  function statBox(pl, m, pos){
    var g = ladder(pl, m); if(!g.length) return ''; var l = boxLeg(pl, m); var s = BOX[pl + '|' + m] || {}; var u = UND[pl + '|' + m]; var under = s.side === 'u' && u;
    var idx = under ? mainIdx(pl, m) : g.indexOf(l);
    return '<div class="pb ar" data-i="' + l.i + '" data-pl="' + esc(pl) + '" data-m="' + esc(m) + '">' +
      '<div class="pbh"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">' + esc(m) + '</span>' +
      '<span class="seg"><button type="button" data-side="o" class="' + (under ? '' : 'on') + '">Over</button><button type="button" data-side="u" class="' + (under ? 'on' : '') + '"' + (u ? '' : ' disabled title="FanDuel has no under posted on this line yet"') + '>Under</button></span></div>' +
      '<div class="pbl"><b class="pbline">' + (under ? 'Under ' + u.ln : overTxt(l)) + '</b>' + (g.length > 1 ? '<input type="range" class="rng" min="0" max="' + (g.length - 1) + '" value="' + idx + '" step="1"' + (under ? ' disabled' : '') + ' aria-label="line">' : '') +
      '<small class="pbnote">' + (under ? 'FanDuel prices unders on the main line only' : (idx === mainIdx(pl, m) ? 'main line' : 'alt line')) + '</small></div>' +
      '<div class="pbb">' + boxBody(l) + '</div>' + (openHist[pl + '|' + m] ? histBlock(l) : '') + '</div>';
  }
  function tdBox(pl, pos){
    var have = TDM.filter(function(m){ return (GROUPS[pl + '|' + m] || []).length; }); if(!have.length) return '';
    var s = BOX[pl + '|TD'] || {}; var m = have.indexOf(s.m) >= 0 ? s.m : have[0]; var l = GROUPS[pl + '|' + m][0];
    return '<div class="pb ar td" data-i="' + l.i + '" data-pl="' + esc(pl) + '" data-m="TD">' +
      '<div class="pbh"><span class="mkbtn" role="button" tabindex="0" title="Recent games and matchup">Touchdown</span><span class="seg">' + have.map(function(x){ return '<button type="button" data-td="' + esc(x) + '" class="' + (x === m ? 'on' : '') + '">' + (x === 'Anytime TD' ? 'Anytime' : x === 'First TD' ? 'First' : x.replace(' TD', '')) + '</button>'; }).join('') + '</span></div>' +
      '<div class="pbb">' + boxBody(l) + '</div>' + (openHist[pl + '|' + m] ? histBlock(l) : '') + '</div>';
  }
  function tband(tm, g){   // owner 11/29 11:32 AM: a team-color banner behind the card's top line (position, logo, name, flag)
    var c = g ? (tm === g.a ? g.ca : tm === g.b ? g.cb : null) : null; if(!c || !c.length) return '';
    return ' tband" style="--tc1:' + esc(c[0]) + ';--tc2:' + esc(c[1] || c[0]); }
  function card(pl, gid, markets, pos, compact, fold){   // compact (11/29, Bet by market): one market, no All props, a short card
    var any = legs.filter(function(x){ return x.pl === pl && x.g === gid && !x.gl; })[0]; if(!any) return '';
    var g = games[gid]; var key = pl + '|' + gid; var open = !compact && !!OPENP[key];
    var all = (MORD[pos] || MORD.WR).filter(function(m){ return ladder(pl, m).length; }); var hasTD = TDM.some(function(m){ return (GROUPS[pl + '|' + m] || []).length; });
    var shownM = markets.slice(); if(open){ if(hasTD && shownM.indexOf('TD') < 0) shownM.push('TD'); all.forEach(function(m){ if(shownM.indexOf(m) < 0) shownM.push(m); }); }
    var nAll = all.length + (hasTD ? 1 : 0), more = nAll - shownM.length;
    var boxes = (fold && !open) ? '' : shownM.map(function(m){ return m === 'TD' ? tdBox(pl, pos) : statBox(pl, m, pos); }).join('');
    if(compact) return '<li class="pc mkc" data-pk="' + esc(key) + '" data-i="' + any.i + '"><div class="pch' + tband(any.tm, g) + '"><span class="pz">' + pos + '</span><div class="pcn"><b>' + hmI(any.tm) + '<a class="pname" href="/player/' + plSlug(pl) + '/" title="' + esc(pl) + ': lines at every book, hit rates, game log">' + esc(pl) + '</a>' + flagMark(any) + (any.gd ? ' <span class="gdo">' + esc(any.gd) + '</span>' : '') + '</b></div></div>' + whyBlock(any) + '<div class="pcb">' + boxes + '</div></li>';
    return '<li class="pc' + (open ? ' open' : '') + '" data-pk="' + esc(key) + '" data-i="' + any.i + '">' +
      '<div class="pch' + tband(any.tm, g) + '"><span class="pz">' + pos + '</span><div class="pcn"><b>' + hmI(any.tm) + '<a class="pname" href="/player/' + plSlug(pl) + '/" title="' + esc(pl) + ': lines at every book, hit rates, game log">' + esc(pl) + '</a>' + flagMark(any) + (any.gd ? ' <span class="gdo">' + esc(any.gd) + '</span>' : '') + '</b>' +
      '<span class="pcg">' + posMatch(any) + snChip(any) + '<small class="pcgx">' + (st.view === 'games' ? '' : any.tm + ' vs ' + any.opp + ' · ' + esc(g.kick) + ' · ') + '<a class="pplink" href="https://betsweep.co/player/' + plSlug(pl) + '/" title="His page: lines at every book, hit rates, snap share, game log">player page</a></small></span></div>' +
      (fold ? '<button type="button" class="pcall pcarr" aria-expanded="' + open + '" aria-label="' + (open ? 'Hide' : 'Show') + ' ' + esc(pl) + '’s ' + nAll + (nAll === 1 ? ' market' : ' markets') + '" title="Every leg for this player"><i class="car">' + (open ? '▴' : '▾') + '</i></button>'
        : nAll > 1 ? '<button type="button" class="pcall" aria-expanded="' + open + '" title="Every prop for this player">' + (open ? 'Less <i class="car">▴</i>' : 'All props' + (more ? ' (' + nAll + ')' : '') + ' <i class="car">▾</i>') + '</button>' : '') + '</div>' +
      whyBlock(any) + '<div class="pcb">' + boxes + '</div></li>';
  }
  // owner 10/30: /player/<slug>/ pages (build_players.py; same slug rule as plydata.slugify - dots dropped, Jr/Sr/II.. suffix dropped)
  function plSlug(n){ return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  function cards(list, fold){   // fold (owner 11/29 4:42 PM, Player legs folders): each card shut to its header and an arrow until tapped   // list = legs in display order -> one card per player+game, boxes for the markets that are in the list (their rung as the box default)
    var out = [], seen = {};
    list.forEach(function(l){
      if(l.gl){ out.push({html: row(l)}); return; }
      var key = l.pl + '|' + l.g, m = TDM.indexOf(l.m) >= 0 ? 'TD' : l.m.replace(/^Under /, '');
      var c = seen[key]; if(!c){ c = seen[key] = {pl: l.pl, g: l.g, pos: l.pos, ms: []}; out.push(c); }
      if(c.ms.indexOf(m) < 0){ c.ms.push(m);
        var bk = l.pl + '|' + m; if(!BOX[bk] || BOX[bk].auto){ if(m === 'TD') BOX[bk] = {m: l.m, auto: true}; else if(l.u) BOX[bk] = {side: 'u', i: mainIdx(l.pl, m), auto: true}; else BOX[bk] = {side: 'o', i: ladder(l.pl, m).indexOf(l), auto: true}; } }
    });
    return out.map(function(c){ return c.html || card(c.pl, c.g, c.ms, c.pos, false, fold); }).join('');
  }
  // in-place updates: slider, Over/Under, TD switch, All props
  function refreshBox(box){ var pl = box.dataset.pl, m = box.dataset.m, l;
    if(m === 'TD'){ var s = BOX[pl + '|TD'] || {}; var mm = s.m || 'Anytime TD'; l = GROUPS[pl + '|' + mm][0]; box.querySelectorAll('.seg button').forEach(function(b){ b.classList.toggle('on', b.dataset.td === mm); }); }
    else { l = boxLeg(pl, m); var u = UND[pl + '|' + m], st2 = BOX[pl + '|' + m] || {}, under = st2.side === 'u' && u; var g = ladder(pl, m);
      box.querySelector('.pbline').textContent = under ? 'Under ' + u.ln : overTxt(l);
      var r = box.querySelector('.rng'); if(r){ r.disabled = !!under; if(under) r.value = mainIdx(pl, m); else r.value = g.indexOf(l); }
      var nt = box.querySelector('.pbnote'); if(nt) nt.textContent = under ? 'FanDuel prices unders on the main line only' : (g.indexOf(l) === mainIdx(pl, m) ? 'main line' : 'alt line');
      box.querySelectorAll('.seg button').forEach(function(b){ b.classList.toggle('on', (b.dataset.side === 'u') === !!under); }); }
    box.dataset.i = l.i; box.querySelector('.pbb').innerHTML = boxBody(l); var h = box.querySelector('.hist'); if(h) h.remove(); }
  function cardsInput(ev){ var r = ev.target.closest('.rng'); if(!r) return; var box = r.closest('.pb'); var k = box.dataset.pl + '|' + box.dataset.m; BOX[k] = {side: 'o', i: +r.value}; refreshBox(box); }
  function cardsClick(ev){
    var sb = ev.target.closest('.seg button'); if(sb){ if(sb.disabled) return true; var box = sb.closest('.pb'); var pl = box.dataset.pl, m = box.dataset.m;
      if(sb.dataset.td){ BOX[pl + '|TD'] = {m: sb.dataset.td, mk: (BOX[pl + '|TD'] || {}).mk}; } else { var cur = BOX[pl + '|' + m] || {i: mainIdx(pl, m)}; BOX[pl + '|' + m] = {side: sb.dataset.side, i: sb.dataset.side === 'u' ? mainIdx(pl, m) : (cur.i != null ? cur.i : mainIdx(pl, m))}; }
      refreshBox(box); return true; }
    var pa = ev.target.closest('.pcall'); if(pa){ var pc = pa.closest('.pc'), key = pc.dataset.pk; if(OPENP[key]) delete OPENP[key]; else OPENP[key] = true;
      // 12/3: a player's card inside a game card redraws that game alone (it redrew every game card, then the list view hidden under them)
      var gc = pc.closest('#games > section.gcard'); if(gc && st.view === 'games' && gc.id.indexOf('g-') === 0){ renderGame(gc.id.slice(2)); return true; }
      renderList(); return true; }
    return false;
  }
  $('#legs').addEventListener('input', cardsInput); $('#games').addEventListener('input', cardsInput);
  function legsClick(ev){
    if(cardsClick(ev)) return;
    var gb = ev.target.closest('.glb[data-i]'); if(gb){ if(!gb.disabled) toggle(+gb.dataset.i); return; }
    var ab = ev.target.closest('.altbtn'); if(ab){ var ag = ab.dataset.g; if(openAlt[ag]) delete openAlt[ag]; else openAlt[ag] = true; renderGame(ag); return; }
    var gsl = ev.target.closest('.gswb[data-gl]'); if(gsl){ var lg = gsl.dataset.gl; if(openL[lg]) delete openL[lg]; else openL[lg] = true; renderGame(lg); return; }
    var pg = ev.target.closest('.pgb[data-pg]'); if(pg){ var pk = pg.dataset.pg; if(openPos[pk]) delete openPos[pk]; else openPos[pk] = true; renderGames(); return; }
    var gh = ev.target.closest('.ghd, .gswb[data-gp]'); if(gh && MKF) return; if(gh){ var gid = gh.dataset.g || gh.dataset.gp; if(openG[gid]) delete openG[gid]; else openG[gid] = true; renderGame(gid); if(openG[gid]) $('#g-' + gid).scrollIntoView({block:'start', behavior:'smooth'}); return; }
    var pn = ev.target.closest('.pn.cyc'); if(pn){ var ok = pn.dataset.orig; var li = pn.closest('.lg'); var cur = legs[+li.dataset.i];
      var orig = legs.filter(function(x){ return x.pl + '|' + x.m === ok; })[0]; if(!orig) return; var cl = cycleList(orig); var j = cl.findIndex(function(x){ return x.i === cur.i; }); var nx = cl[(j + 1) % cl.length];
      if(nx.i === orig.i) delete CYC[ok]; else CYC[ok] = nx.i; var html = row(orig); var tmp = document.createElement('ul'); tmp.innerHTML = html; li.replaceWith(tmp.firstElementChild); return; }
    var mb = ev.target.closest('.mkbtn, .l5'); if(mb){ var host = mb.closest('.ar') || mb.closest('.lg'); var lg = legs[+host.dataset.i]; var hk = lg.pl + '|' + lg.m; if(openHist[hk]) delete openHist[hk]; else openHist[hk] = true;
      if(host.classList.contains('pb')){ var hb = host.querySelector('.hist'); if(hb) hb.remove(); else host.insertAdjacentHTML('beforeend', histBlock(lg)); return; } renderList(); return; }
    var w = ev.target.closest('.wf'); if(w){ var host = w.closest('.ar') || w.closest('li'); var y = host && host.querySelector('.why'); if(y) y.hidden = !y.hidden; return; }
    var f = ev.target.closest('.lad button'); if(f){ fade(f.closest('.lad').dataset.k, +f.dataset.d, false); return; }
    var b = ev.target.closest('button'); if(!b || !(b.closest('.lg') || b.closest('.pc'))) return;
    var ar = b.closest('.ar'); toggle(+(ar ? ar.dataset.i : (b.closest('.lg') || b.closest('.pc')).dataset.i)); }
  $('#legs').addEventListener('click', legsClick); $('#games').addEventListener('click', legsClick);
  // live tickers update in place; the cards re-sort (full re-render) only when a game kicks off or goes final
  var sigOf = function(){ return gorder.map(function(gid){ return (started(gid) ? 's' : '') + (finished(gid) ? 'f' : ''); }).join(','); }, lastSig = sigOf();
  if(window.BSLive) window.BSLive.start(gorder.map(function(gid){ var g = games[gid]; return {gid: gid, a: g.a, b: g.b, ko: g.ko, fin: g.fin}; }), function(m){
    LV = m; var sig = sigOf();
    if(sig !== lastSig){ lastSig = sig; renderGames(); return; }
    gorder.forEach(function(gid){ var el = document.getElementById('tk-' + gid); if(!el) return; var h = window.BSLive.tickHtml(games[gid], LV[gid]); el.innerHTML = h; el.hidden = !h; el.classList.toggle('final', !!(LV[gid] && LV[gid].st === 'post')); });
  });
  $('#tabGames').addEventListener('click', function(){ setView('games'); });
  $('#tabSearch').addEventListener('click', function(){ setView(st.view === 'list' ? 'games' : 'list'); });
  $('#fReset').addEventListener('click', function(){ st.game = 'all'; st.market = 'all'; st.pos = 'all'; st.odds = 'all'; st.clean = false; st.floor = false; $('#fFloor').checked = false; st.soft = false; $('#fSoft').checked = false; st.green = false; $('#fGreen').checked = false; st.tier = false; $('#fTier').checked = false; st.snaps = 0; $('#fSnaps').value = '0'; st.best = true; st.q = ''; st.limit = 80;
    $('#fGame').value = 'all'; $('#fMarket').value = 'all'; $('#fPos').value = 'all'; $('#fQ').value = ''; $('#fClean').checked = false; $('#fBest').checked = true; $$('#fOdds button').forEach(function(x){ x.classList.toggle('on', x.dataset.v === 'all'); }); renderList(); });
  $('#more').addEventListener('click', function(){ st.limit += 80; renderList(); });
  /* 12/17: the alt-line slider (list rows and the slip) - the line shows while it moves, the leg changes on letting go */
  document.addEventListener('input', function(ev){ var r = ev.target; if(!r || !r.matches || !r.matches('.lad input.ladr')) return; var ls = (r.getAttribute('data-ls') || '').split('\u0001'), v = ls[+r.value] || '', b = r.closest('.lad').querySelector(':scope > b'); if(b && v) b.textContent = v; r.setAttribute('aria-valuetext', v); });
  document.addEventListener('change', function(ev){ var r = ev.target; if(!r || !r.matches || !r.matches('.lad input.ladr')) return; var fl = r.closest('.lad'), i0 = +r.getAttribute('data-i'), d = +r.value - i0;
    if(d){ if(fl.hasAttribute('data-gli')) glFade(+fl.getAttribute('data-gli'), d); else fade(fl.dataset.k, d, !!r.closest('#slipLegs')); }
    if(r.isConnected){ r.value = i0; r.dispatchEvent(new Event('input', {bubbles: true})); } });
  $('#slipLegs').addEventListener('click', function(ev){
    var w = ev.target.closest('.wf'); if(w){ toggleWhy(w); return; }
    var f = ev.target.closest('.lad button'); if(f){ var fl = f.closest('.lad'); if(fl.hasAttribute('data-gli')){ if(!f.disabled) glFade(+fl.getAttribute('data-gli'), +f.dataset.d); return; } fade(fl.dataset.k, +f.dataset.d, true); return; }
    var tb = ev.target.closest('.tdsw button'); if(tb){ if(!tb.disabled && tb.getAttribute('aria-pressed') !== 'true') tdSwap(+tb.dataset.i, +tb.dataset.to); return; }
    var b = ev.target.closest('.x'); if(b) toggle(+b.dataset.i); });
  $('#clear').addEventListener('click', function(){ sel = {}; try { if(window.BSX) window.BSX.clear(); } catch(e){} renderList(); renderSlip(); });
  // ---- saved slips: the same bs_slips_w<W> list the Live page tracks and /me/ grades; here they are the comparison table ----
  var SLKEY = 'bs_slips_w' + D.week;
  function savedSlips(){ try{ var a = JSON.parse(localStorage.getItem(SLKEY)||'[]'); return Array.isArray(a) ? a.filter(function(s){ return s && s.id && Array.isArray(s.keys); }) : []; }catch(e){ return []; } }
  function writeSlips(a){ try{ localStorage.setItem(SLKEY, JSON.stringify(a)); }catch(e){} }
  function legsForKeys(ks, g){ return resolveKeys(ks, g).map(function(i){ return i != null ? legs[i] : null; }); }
  function priceKeys(ks, g){ var ls = legsForKeys(ks, g).filter(Boolean); if (!ls.length || ls.some(function(l){ return liveG(l.g); })) return null; var sp = slipPrice(ls); return {ls: ls, n: ks.length, missing: ks.length - ls.length, bookDec: sp.d, same: sp.same, fair: joint(ls), fd: fdUrl(ls)}; }
  function curKeys(){ return Object.keys(sel).map(function(i){ return legKey(legs[+i]); }).concat(extraKeys); }
  function sameSet(a, b){ if (a.length !== b.length) return false; var m = {}; a.forEach(function(k){ m[k] = 1; }); return b.every(function(k){ return m[k]; }); }
  // owner 11/27 8:48 PM ("Whenever saved slips bust or win they need to be immediately archived. Muddies up a users betslip"): the Saved
  // list holds slips that can still be sent. A slip leaves it the moment it is decided (the Live page and My BetSweep mark res on the
  // saved slip when they grade it won, lost or void) and as soon as its first game has kicked off - from then it is followed on Live
  // and graded on My BetSweep. Kickoffs come from the slip's legs on this board; a leg that has left the board (its game is over) is
  // placed by its player's team (/data/pteam.json, read once when there is a saved slip to place).
  var PTM = null, PTMP = null;
  function slipKo(s){ var t = {}, min = null; Object.keys(games).forEach(function(g){ var x = games[g]; if(x && x.ko){ t[x.a] = +x.ko; t[x.b] = +x.ko; } });
    var ls = legsForKeys(s.keys || [], s.g);
    (s.keys || []).forEach(function(k, n){ var l = ls[n], ko = l && games[l.g] && games[l.g].ko ? +games[l.g].ko : null;
      if(ko == null){ var q = String(k).split('|'), who = q[0] || '', gm = s.g && s.g[k] && s.g[k][0];
        if(gm && games[gm] && games[gm].ko) ko = +games[gm].ko;
        else if(/^(Total|Spread|Moneyline)$/.test(q[1] || '')){ var tm = (who.match(/^([A-Z]{2,3}) /) || [])[1]; if(tm && t[tm]) ko = t[tm]; }
        else if(PTM) who.split(/\s+or\s+/).forEach(function(nm){ var tk = t[PTM[nm.trim()]]; if(tk && (ko == null || tk < ko)) ko = tk; }); }
      if(ko != null && (min == null || ko < min)) min = ko; }); return min; }
  function slipShut(s){ if(s.res) return true; var ko = slipKo(s); return ko != null && Date.now() >= ko; }
  // saved slips: legs fold into a drop-down under each row (owner 10/23: one long line was unreadable on a phone)
  var SLOPEN = {};
  function slLeg(k){ var q = String(k).split('|'), who = q[0], m = String(q[1]||''), ln = q[2];
      var what = (m==='Anytime TD'||m==='First TD'||m==='Either TD') ? m.replace('TD','touchdown').toLowerCase() : (m==='Moneyline'||m==='Spread'||m==='Total') ? m.toLowerCase() : ln + '+ ' + m.toLowerCase();
      return '<li><b>' + esc(who) + '</b><span>' + esc(what) + '</span></li>'; }
  function renderSaved(){ var box = $('#savedList'); if(!box) return; var every = savedSlips(), cur = curKeys();
    if(every.length && !PTMP){ PTMP = fetch('/data/pteam.json').then(function(r){ return r.ok ? r.json() : {}; }).catch(function(){ return {}; }).then(function(d){ PTM = d || {}; renderSaved(); }); }
    var all = every.filter(function(s){ return !slipShut(s); }), gone = every.length - all.length;
    var moved = gone ? '<p class="none moved">' + gone + ' saved slip' + (gone === 1 ? ' has' : 's have') + ' kicked off or settled and left this list: <a href="/live/">follow them on Games</a> · <a href="/me/#crec">results on My BetSweep</a></p>' : '';
    if(!all.length && gone){ box.innerHTML = moved; return; }
    if(!all.length){ box.innerHTML = '<p class="none">Nothing saved yet. Build a slip, tap <b>Save slip</b>, build another - every saved slip lines up here with its FanDuel price, model chance and edge, and sends to FanDuel from this table whenever you are ready. Saved slips also show on <a href="/me/">My BetSweep</a>, graded after the games' + (window.bsAccount && window.bsAccount.user ? '' : ' (sign in and they follow you to every device)') + '.</p>'; return; }
    var rows = all.map(function(s){ var pr = priceKeys(s.keys, s.g); return {s: s, pr: pr}; }).sort(function(a,b){ var ea = a.pr ? a.pr.fair - 1/a.pr.bookDec : -9, eb = b.pr ? b.pr.fair - 1/b.pr.bookDec : -9; return eb - ea; });
    box.innerHTML = '<table><thead><tr><th>Slip</th><th class="r">FanDuel</th><th class="r">Model</th><th class="r">Edge</th><th class="r">$10 pays</th><th></th></tr></thead><tbody>' + rows.map(function(r){ var s = r.s, pr = r.pr, isCur = sameSet(s.keys, cur);
      var e = pr ? pr.fair - 1/pr.bookDec : null;
      return '<tr class="' + (isCur ? 'cur' : '') + '"><td class="nm"><b>' + esc(s.name || 'Slip') + (s.promo ? ' <small style="display:inline">· promoted</small>' : '') + '</b><button type="button" class="lgt' + (SLOPEN[s.id] ? ' on' : '') + '" data-tog="' + esc(s.id) + '" aria-expanded="' + (SLOPEN[s.id] ? 'true' : 'false') + '">' + s.keys.length + ' legs <i>▾</i></button>' + (pr && pr.missing ? '<small>' + pr.missing + ' no longer priced' + '</small>' : '') + '</td>'
        + '<td class="r">' + (pr ? decToAm(pr.bookDec) : (s.odds ? am(s.odds) : '—')) + '</td><td class="r">' + (pr ? pc(pr.fair) : '—') + '</td><td class="r e ' + (e!=null && e>=0 ? 'up' : 'dn') + '">' + (e!=null ? (e>=0?'+':'') + (e*100).toFixed(1) : '—') + '</td><td class="r">' + (pr ? '$' + (10*pr.bookDec).toFixed(2) : '—') + '</td>'
        + '<td class="ops">' + (pr && pr.fd ? '<a class="fd" href="' + esc(pr.fd) + '" target="_blank" rel="noopener">FD</a>' : (s.fd ? '<a class="fd" href="' + esc(s.fd) + '" target="_blank" rel="noopener">FD</a>' : '')) + (pr && pr.ls.length === s.keys.length && dkUrl(pr.ls) ? '<a class="fd dk" href="' + esc(dkUrl(pr.ls)) + '" target="_blank" rel="noopener">DK</a>' : '') + (pr && pr.ls.length === s.keys.length && hrUrl(pr.ls) ? '<a class="fd hr" href="' + esc(hrUrl(pr.ls)) + '" target="_blank" rel="noopener">HR</a>' : '') + '<button type="button" data-load="' + esc(s.id) + '">' + (isCur ? 'Loaded' : 'Load') + '</button><button type="button" class="del" data-del="' + esc(s.id) + '">×</button></td></tr>' + '<tr class="lgrow"' + (SLOPEN[s.id] ? '' : ' hidden') + '><td colspan="6"><ul class="sllegs">' + s.keys.map(slLeg).join('') + '</ul></td></tr>'; }).join('') + '</tbody></table>' + moved; }
  // 11/21 (owner: "when you save a betslip when the betslip is open there's a popup or something more obvious instead of having to scroll
  // down and save"): Save used to drop a small name box above the Saved list, below the fold of the open slip, and confirm with one line
  // of grey text. It now opens a box in the middle of the screen - name, Save, then a plain "Saved" with where to find it - and the open
  // slip on a phone has its own Save button pinned beside FanDuel.
  function svPop(html){ var old = document.querySelector('.svpop'); if(old) old.remove();
    var ov = document.createElement('div'); ov.className = 'svpop'; ov.innerHTML = '<div class="svbox namebox" role="dialog" aria-modal="true" aria-label="Save this slip">' + html + '</div>'; document.body.appendChild(ov);
    ov.addEventListener('click', function(e){ if(e.target === ov || (e.target.closest && e.target.closest('.cx, .dn'))) ov.remove(); });
    document.addEventListener('keydown', function esc0(e){ if(e.key === 'Escape'){ ov.remove(); document.removeEventListener('keydown', esc0); } });
    return ov; }
  function saveFlow(){ var ks = curKeys(); if(!ks.length){ $('#fdnote').textContent = 'Add a leg or two first.'; svPop('<h3>Nothing to save yet</h3><p>Add a leg or two first.</p><div class="svbt"><button type="button" class="pri dn">OK</button></div>'); return; }
    if(window.BSX && BSX.keep && BSX.count && BSX.count()){   /* 12/1: the slip also holds another sport's legs - it is one bet, saved whole in the mixed list My BetSweep grades leg by leg (sport_slip.XJS keep) */
      var xcl = []; try { xcl = legsForKeys(ks, gmapOf(Object.keys(sel))) || []; } catch(e){}
      var xr = BSX.keep({w: D.week, nfl: ks.map(function(k, i){ var l = xcl[i] || {}, a = String(k).split('|'); return {lv: l.g && liveG(l.g) ? 1 : 0, k: k, n: a[0], l: a.slice(1).join(' '), p: l.p > 0 ? l.p : 0.5, o: l.o != null ? (l.o > 0 ? '+' : '') + Math.round(l.o) : null}; })});
      $('#fdnote').textContent = xr ? 'Saved with its other-sport legs.' : 'This browser would not save it.'; svPop(xr ? '<h3>Saved</h3><p><b>' + esc(xr.name) + '</b> has legs from more than one sport, so it is under Other sports and mixed slips on My BetSweep, graded leg by leg.</p><div class="svbt"><a href="/me/#xslips">My BetSweep</a><button type="button" class="pri dn">OK</button></div>' : '<h3>Not saved</h3><p>This browser would not save it.</p><div class="svbt"><button type="button" class="pri dn">OK</button></div>'); return; }
    var cg = gmapOf(Object.keys(sel));   // which game each shared total key means in this slip
    var all = savedSlips(), dup = all.filter(function(s){ return sameSet(s.keys, ks) && JSON.stringify(s.g || {}) === JSON.stringify(cg); })[0];
    if (dup){ $('#fdnote').textContent = 'Already saved as "' + (dup.name||'Slip') + '".'; renderSaved(); svPop('<h3>Already saved</h3><p>This slip is saved as <b>' + esc(dup.name || 'Slip') + '</b>. It is in Saved slips and on My BetSweep.</p><div class="svbt"><a href="/me/">My BetSweep</a><button type="button" class="pri dn">OK</button></div>'); return; }
    var pr = priceKeys(ks, cg); var dflt = 'Slip ' + (all.length + 1) + (pr ? ' · ' + decToAm(pr.bookDec) : '');
    var ov = svPop('<h3>Save this slip</h3><p class="svsub">' + ks.length + ' leg' + (ks.length === 1 ? '' : 's') + (pr ? ' · FanDuel ' + decToAm(pr.bookDec) : '') + '</p><label>Name<input type="text" value="' + esc(dflt) + '" aria-label="slip name" maxlength="60"></label><div class="svbt"><button type="button" class="cx">Cancel</button><button type="button" class="pri">Save</button></div>');
    var inp = ov.querySelector('input'); try{ inp.focus(); inp.select(); }catch(e){}
    function done(){ var name = inp.value.trim() || dflt; var px = {}; var cl = legsForKeys(ks, cg); ks.forEach(function(k, n){ var l = cl[n]; if(l && l.o != null && !liveG(l.g)) px[k] = {o: l.o, p: l.p}; });   // audit 11/10: was byKey (not defined on this page), so Save threw and nothing was saved
      all.push({id: 'b' + Date.now().toString(36), name: name, keys: ks, odds: pr ? +decToAm(pr.bookDec).replace('+','') : null, stake: 1, fd: pr ? pr.fd : null, fair: pr ? Math.round(pr.fair*10000)/10000 : null, px: px, g: cg, saved: Date.now()}); writeSlips(all); renderSaved(); $('#fdnote').textContent = 'Saved. It is on My BetSweep too, graded after the games.';
      ov.querySelector('.svbox').innerHTML = '<div class="svok" aria-hidden="true">✓</div><h3 class="svdone"><span class="svsw">Saved</span></h3><p><b>' + esc(name) + '</b> is in Saved slips and on My BetSweep, where it is graded after the games.</p><div class="svbt"><a href="/me/">My BetSweep</a><button type="button" class="pri dn">Done</button></div>';
      var d = ov.querySelector('.dn'); try{ d.focus(); }catch(e){} }
    ov.querySelector('.pri').addEventListener('click', function(e){ e.stopPropagation(); done(); }); inp.addEventListener('keydown', function(e){ if(e.key==='Enter') done(); }); }
  $('#savesl').addEventListener('click', saveFlow);
  (function(){ var p = $('#savepin'); if(p) p.addEventListener('click', saveFlow); })();
  $('#savedList').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return;
    if (b.dataset.tog){ var id = b.dataset.tog, row = b.closest('tr').nextElementSibling; SLOPEN[id] = !SLOPEN[id]; if(row && row.classList.contains('lgrow')) row.hidden = !SLOPEN[id]; b.classList.toggle('on', !!SLOPEN[id]); b.setAttribute('aria-expanded', SLOPEN[id] ? 'true' : 'false'); return; }
    if (b.dataset.load){ var s = savedSlips().filter(function(x){ return x.id === b.dataset.load; })[0]; if(!s) return; sel = {}; extraKeys = []; var ixs = resolveKeys(s.keys, s.g); s.keys.forEach(function(k, n){ if (ixs[n] != null) sel[ixs[n]] = true; else extraKeys.push(k); }); save(); renderList(); renderSlip(); window.scrollTo({top: $('#slipLegs').getBoundingClientRect().top + scrollY - 120, behavior: 'smooth'}); }
    if (b.dataset.del){ writeSlips(savedSlips().filter(function(x){ return x.id !== b.dataset.del; })); renderSaved(); } });
  document.addEventListener('bs-account', renderSaved);
  window.addEventListener('storage', function(e){ if(e.key === SLKEY) renderSaved(); });   // the Live page or My BetSweep marked a slip decided in another tab
  setInterval(function(){ if(savedSlips().length && !document.querySelector('.svpop')) renderSaved(); }, 60000);   // a slip leaves the list at its kickoff without a reload
  function slipText(){
    var ls = slipLegs(); if(!ls.length) return '';
    var sp = slipPrice(ls), bookDec = sp.d, fair = joint(ls);
    return 'BetSweep slip · Week ' + D.week + '\n' + ls.map(function(l){ return '• ' + legText(l) + ' (' + am(l.o) + ') — ' + (l.nm ? 'no model read (FanDuel ' + pc(l.bk) + ')' : 'model ' + pc(l.p) + ' vs book ' + pc(l.bk)); }).join('\n') + '\nFanDuel ' + (sp.same && !sp.quoted ? 'about ' : '') + decToAm(bookDec) + (sp.quoted ? ' (FanDuel\'s same-game price)' : sp.same ? ' (same-game estimate)' : '') + ' · model fair ' + toAm(fair) + ' (' + pc(fair) + ')\nbetsweep.co';
  }

  $('#copy').addEventListener('click', function(){
    var txt = slipText(); if(!txt) return;
    var done = function(ok){ $('#copy').textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function(){ $('#copy').textContent = 'Copy slip'; }, 1800); };
    if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function(){ done(true); }, function(){ done(false); }); else done(false);
  });
  // 12/14: a quick build tapped before the quick file is in (the Daily Sweep reads each leg's per-ending chances) runs once it lands
  $$('.quick button').forEach(function(b){ b.addEventListener('click', function(){ if(quickReady()) return quick(b.dataset.k);
    b.setAttribute('aria-busy', 'true'); window.bsQuickIn(function(){ b.removeAttribute('aria-busy'); quick(b.dataset.k); }); }); });
  (function(){ var t = null; var rng = $('#tgtRange');
    rng.addEventListener('input', function(){ var b = TGT.base; if(!b) return; var n = Math.round(+rng.value); $('#tgtVal').textContent = decToAm(teaseDec(b, n)); clearTimeout(t); t = setTimeout(function(){ teaseTo(n); }, 120); });   // 12/5: the teaser
  })();
  $('.slipbar').addEventListener('click', function(){ $('.slipwrap').classList.toggle('open'); });
  $('.slipbar').addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); $('.slipwrap').classList.toggle('open'); } });   // 12/22 a11y: the bar is a keyboard stop now
  // 11/14: on phones the slip is a fixed bottom sheet; it lives under <body> there so the page's 1.1x phone zoom doesn't stretch it (see the CSS note)
  (function(){ var w = $('.slipwrap'); if(!w || !window.matchMedia) return; var home = w.parentNode, mark = document.createComment('slip');
    home.insertBefore(mark, w); var mq = matchMedia('(max-width:900px)');
    function place(){ if(mq.matches){ if(w.parentNode !== document.body) document.body.appendChild(w); } else if(w.parentNode !== home){ home.insertBefore(w, mark); w.classList.remove('open'); } }
    place(); if(mq.addEventListener) mq.addEventListener('change', place); else if(mq.addListener) mq.addListener(place); })();
  // owner 11/1: a FanDuel slip loaded from My BetSweep lands here (#slip) - open the slip and say which legs could not come along
  try{ var imn = sessionStorage.getItem('bs_impnote'); if (imn){ sessionStorage.removeItem('bs_impnote'); setTimeout(function(){ var fn = $('#fdnote'); if (fn) fn.textContent = imn; }, 900); } }catch(e){}
  if (location.hash === '#slip') $('.slipwrap').classList.add('open');
  // 11/16 (alpha plan step 3): a slip read from a screenshot on Social arrives to be posted - open the post form once the slip is in.
  // Only for a flag set in the last two minutes, and only when the slip on the page is exactly the legs that were read.
  try{ var pnow = JSON.parse(sessionStorage.getItem('bs_postnow') || 'null');
    if (pnow && Date.now() - (+pnow.t || 0) < 120e3 && location.hash === '#slip') setTimeout(function(){
      var ks = slipLegs().map(legKey).sort(), b = document.getElementById('postsl');
      if (b && ks.length && pnow.keys && pnow.keys.length === ks.length && pnow.keys.every(function(k, i){ return k === ks[i]; })) b.click(); }, 1200); }catch(e){}
  function toggleHelp(force){ var h = $('#help'); h.hidden = force === true ? false : !h.hidden; if(!h.hidden) h.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }
  $('#helpbtn').addEventListener('click', function(){ toggleHelp(); });
  $('#legs').addEventListener('click', function(ev){ if(ev.target.closest('.edgel')) toggleHelp(true); }); $('#games').addEventListener('click', function(ev){ if(ev.target.closest('.edgel')) toggleHelp(true); });
  (function(){ var seen = false; try { seen = localStorage.getItem('bs_tip1') === '1'; } catch(e){}
    var t = $('#tip'); if(t && !seen) t.hidden = false;
    $('#tipok').addEventListener('click', function(){ t.hidden = true; try { localStorage.setItem('bs_tip1', '1'); } catch(e){} }); })();
  // ?p=Player Name (from a matchup-boards dropdown's 'All his legs'): open the search view filtered to him, every rung shown, then clear the query
  var JUMP = null; try { JUMP = new URLSearchParams(location.search).get('p'); } catch(e){}
  if(JUMP){
    st.q = JUMP; st.best = false; st.limit = 200; $('#fQ').value = JUMP; $('#fBest').checked = false;
    try { history.replaceState(null, '', location.pathname + location.hash); } catch(e){}
    setView('list'); renderSlip();
    var tgt = $('#filters'); if(tgt) setTimeout(function(){ tgt.scrollIntoView({block:'start'}); }, 50);
  } else {
    // 11/4 UX: /build/#g-BAL-JAX (Today, the boards' game chips, the player search) opens that game's card
    var gh = (location.hash || '').match(/^#g-([A-Z]{2,3}-[A-Z]{2,3})$/); if(gh && games[gh[1]]) openG[gh[1]] = true;
    try { mkRowInit(); } catch(e){}
    // owner 11/29 11:23 AM: the betslip sheet on any page sends Sweep this slip / Post to Social / Short link here as /build/#do=<tool>; the
    // slip is the shared one, so it is already loaded - open the slip and run the tool once the page is drawn
    (function(){ function doIt(){ var m = (location.hash || '').match(/^#do=(sweep|post|short|save)$/); if(!m) return;
      try { history.replaceState(history.state, '', location.pathname + location.search); } catch(e){}
      var w = document.querySelector('.slipwrap'); if(w) w.classList.add('open');
      setTimeout(function(){ var b = document.getElementById({sweep: 'sweepbtn', post: 'postsl', short: 'shortl', save: 'savesl'}[m[1]]); if(b && !b.disabled){ b.scrollIntoView({block: 'center'}); b.click(); } }, 400); }
      window.addEventListener('hashchange', doIt); setTimeout(doIt, 0); })();
    setView('games'); renderSlip();
    if(gh && games[gh[1]]) setTimeout(function(){ var el = $('#g-' + gh[1]); if(el) el.scrollIntoView({block: 'start'}); }, 80);
  }
  // 12/2 (page-speed baseline): the room kept for the two strips above the grid (.bqhold, written with the page) is given back now that
  // they are in place - same task, so nothing is drawn in between and the grid does not move
  (function(){ var h = document.getElementById('bqhold'); if(h && h.parentNode) h.parentNode.removeChild(h); })();
  // 12/2 (first_screen.py): the page now arrives with its first screen already drawn - the strips' first cards and every game's folded
  // card, as plain HTML - and this script has just drawn over it. A tap made on that first copy, before this script was in, went
  // nowhere; the page noted the last one (which button, by its own data- attribute) and it is pressed here on the real button, if it
  // was made in the last ten seconds. One tap only, and only a button the first copy had.
  (function(){ var t = window.__bsTap; window.__bsUp = 1; if(!window.__BSQ) document.documentElement.classList.add('bsup'); window.__bsTap = null; if(!t || !t.q || Date.now() - t.at > 10000) return;
    setTimeout(function(){ try { var r = document.querySelectorAll(t.z === 's' ? '#bq ' + t.q + ',#mkf ' + t.q : '#games ' + t.q), el = r[t.n] || r[0];
      if(el && !el.disabled) el.click(); } catch(e){} }, 0); })();
  // the second data file (see the note at the top): sentences into the flags they belong to - the same array objects l.fl holds, so
  // every list sees them - and the defense tables; then whatever is open is drawn again. It only fits the data it was built with
  // (same build stamp, same number of legs): a Game Desk page, which carries one game's slice whole, never takes it.
  window.__bsMore = function(M){ try {
    if(!M || D.__more || M.n !== legs.length || M.built !== D.built) return; D.__more = 1;
    legs.forEach(function(l, i){ var t = M.fh[i]; if(t && l.fh) l.fh.forEach(function(f, j){ if(t[j] != null) f[2] = t[j]; }); });
    Object.keys(M.pf || {}).forEach(function(k){ var a = PF[k], t = M.pf[k]; if(a && t) a.forEach(function(f, j){ if(t[j] != null) f[2] = t[j]; }); });
    if(M.def) D.def = M.def;
    // phase 2 (12/4): the other books' prices, on the same leg objects every list holds
    if(M.bks || M.ba) legs.forEach(function(l, i){ var x = M.bks && M.bks[i], y = M.ba && M.ba[i]; if(x) l.bks = x; if(y) l.ba = y; });
    // 12/11: the game logs and the four shown-only leg fields (sd, sn3, snw, hp)
    if(M.gl) D.gl = M.gl;
    if(M.late) Object.keys(M.late).forEach(function(k){ var a = M.late[k]; if(a) legs.forEach(function(l, i){ if(a[i] != null) l[k] = a[i]; }); });
    // every drawn leg carries its flags as a hidden block, sentences included, so what is on the page is drawn again: the view and the slip
    try { if(st.view === 'list') renderList(); else renderGames(); } catch(e){}
    try { renderSlip(); } catch(e){}
    try { if(M.gl && window.bsBqMore) window.bsBqMore(); } catch(e){}
  } catch(e){} };
  // 12/14 (owner picked "Full plan, small quick file"): the per-ending chances (sc) and the FanDuel ids (fd) come in a small quick file
  // (window.__BSQ, build_builder.py _PAGE_QUICK), asked for first; the big second file waits for it, so the two do not share the line.
  // What reads them - the FanDuel button and link, "What does this slip need?", the slip's blowout note, the Daily Sweep quick build,
  // the short link and the posts - waits for it (bsQuickIn); a Desk page carries both in its own data and has no pointer.
  var QW = [];
  function quickReady(){ return !window.__BSQ || !!D.__quick; }
  window.bsQuickIn = function(cb, ms){ if(quickReady()) return cb(); var done = false, f = function(){ if(done) return; done = true; cb(); };
    QW.push(f); setTimeout(f, ms || 8000); };
  window.__bsQuick = function(M){ try {
    if(!M || D.__quick || M.n !== legs.length || M.built !== D.built) return; D.__quick = 1;
    ['sc', 'fd'].forEach(function(k){ var a = M[k]; if(a) legs.forEach(function(l, i){ if(a[i] != null) l[k] = a[i]; }); });
    try { if(st.view === 'list') renderList(); else renderGames(); } catch(e){}
    try { renderSlip(); } catch(e){}
  } catch(e){} finally { if(!D.__quick){ D.__quick = 2; try { renderSlip(); } catch(e){} }   // 2 = not this page's file: links say the ids are missing, nothing waits
    document.documentElement.classList.add('bsup');   // 12/15: the helmets come after the quick file, so they don't slow the FanDuel link
    var w = QW; QW = []; w.forEach(function(f){ try { f(); } catch(e){} }); } };
  function fetchJs(src, ok){ var n = 0, go = function(){ var s = document.createElement('script'); s.src = src; s.async = true; s.onload = function(){ ok && ok(); };
      s.onerror = function(){ if(++n < 3) setTimeout(go, 3000 * n); else if(ok) ok(); }; document.head.appendChild(s); }; setTimeout(go, 0); }
  function moreGo(){ var src = window.__BSM; if(!src || D.__more) return; if(window.__BS2){ window.__bsMore(window.__BS2); return; } fetchJs(src); }
  (function(){ var q = window.__BSQ; if(!q || D.__quick){ moreGo(); return; } if(window.__BS3){ window.__bsQuick(window.__BS3); moreGo(); return; }
    fetchJs(q, function(){ if(!D.__quick) window.__bsQuick(null); moreGo(); }); })();   // never came: stop waiting, links work without ids
  if(ADDED){
    var msg = ADDED.ok.length ? 'Added to your slip: ' + ADDED.ok.map(function(l){ return l.pl + ' ' + (l.m === 'Anytime TD' ? 'anytime TD' : l.m === 'First TD' ? 'first TD' : lms(l) + ' ' + lnTxt(l)); }).join(', ') : '';
    if(ADDED.late.length) msg += (msg ? ' · ' : '') + 'Already kicked off, not added: ' + ADDED.late.map(function(l){ return l.pl; }).join(', ');
    if(ADDED.missing.length) msg += (msg ? ' · ' : '') + ADDED.missing.length + ' leg' + (ADDED.missing.length > 1 ? 's are' : ' is') + ' not on this board any more';
    if(msg){ var n = document.createElement('div'); n.className = 'addnote'; n.textContent = msg; document.body.appendChild(n); setTimeout(function(){ n.classList.add('out'); setTimeout(function(){ n.remove(); }, 400); }, 4200); }
    if(ADDED.ok.length && window.innerWidth <= 900) $('.slipwrap').classList.add('open');
  }
})();
