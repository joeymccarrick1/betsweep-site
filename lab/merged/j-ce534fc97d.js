(function(){
  var btn = document.getElementById('postsl'), dlg = document.getElementById('sdlg'); if(!dlg) return;
  var $ = function(id){ return document.getElementById(id); };
  // 11/22 (owner: "Make it easier for you to send saved betslips to social"): the same form can be opened for a list of legs handed to
  // it - window.BSPostLegs(legs, {week, ko(gid), title, odds, done(postId), say(text)}) - which is how My BetSweep posts a saved slip
  // without a trip through the builder. SRC is that hand-off; with none, the form posts the open slip exactly as before.
  var SRC = null;
  /* 12/17 (owner: "I want social to be way more prominent"; plan part 3, Tailgate takes every sport): the open slip's legs from the other
     sports (sport_slip.XJS: window.BSX) post with the NFL ones. Such a leg goes up as its own page wrote it - {id, sp, n, l, p, g, gk, ko} plus
     pl/m/o for the code that reads NFL legs - and is graded from its sport's results file (GRADE_JS xVal), the way My BetSweep grades it. */
  /* 12/24 (owner: "we only have a tail on Fanduel link on tailgate slips. We need hardrock and draftkings too"): the slip's own
     DraftKings / Hard Rock ids ([id, price] and, at the book's nearest line, its number in dkx / hrx) ride on the post the way FanDuel's
     do - {s: id, o: price, ln: the book's own number} - the shape the slip page (shortlinks.py bookBtns) already reads. */
  function bkPack(v, x){ if(!v || v[0] == null || !/^[A-Za-z0-9#_-]{1,120}$/.test(String(v[0]))) return null; var o = {s: String(v[0])}; if(v[1] != null && isFinite(+v[1])) o.o = Math.round(+v[1]); if(x != null && /^[+-]?[0-9]+(\.[0-9]+)?$/.test(String(x))) o.ln = +x; return o; }
  window.bsBkPack = bkPack;
  function xLegs(){ var a = []; try { a = window.BSX && BSX.legs ? BSX.legs() : []; } catch(e){ a = []; }
    return a.filter(function(l){ return l && l.id && l.sp && l.sp !== 'nfl'; }).map(function(l){ var o = parseInt(String(l.o == null ? '' : l.o).replace('\u2212', '-'), 10), f = l.fd;
      return {x: 1, k: l.id, id: l.id, sp: l.sp, pl: l.n, m: l.l || '', n: l.n, l: l.l || '', p: l.p, o: !isNaN(o) && Math.abs(o) >= 100 ? o : null, g: l.g || null, gk: l.gk || '', ko: l.ko || null,
        fd: f && f[0] && f[1] ? {m: String(f[0]), s: String(f[1])} : null, dk: bkPack(l.dk, l.dkx), hr: bkPack(l.hr, l.hrx)}; }); }
  function legsNow(){ return SRC ? SRC.legs : (window.bsSlipLegs ? window.bsSlipLegs() : []).concat(xLegs()); }
  function koOf(l){ if(l && l.x) return l.ko ? +l.ko : null; var g = l && l.g; return SRC && SRC.ko ? SRC.ko(g) : (window.bsGameKo ? window.bsGameKo(g) : null); }
  /* a sport page's slip shows the NFL legs but cannot post them (their games and FanDuel numbers are the Parlay Builder's): the whole slip is
     posted from there */
  function nflElsewhere(){ if(window.bsSlipLegs) return 0; try { var k = JSON.parse(localStorage.getItem('bs_slipk_w' + (+window.__BSW || 0)) || '[]'); return Array.isArray(k) ? k.length : 0; } catch(e){ return 0; } }
  function msg(t, err){ var m = $('sdM'); m.textContent = t || ''; m.className = 'msg' + (err ? ' err' : ''); }
  if(btn) btn.addEventListener('click', function(){ if(nflElsewhere()){ location.href = '/build/#do=post'; return; } SRC = null; $('sdF').value = ''; openForm(); });
  /* owner 11/29 6:49 PM: "when you post slips on Social page you can also import Fanduel link". Only FanDuel's own share link is taken
     (https://[xx.]sportsbook.fanduel.com/addToBetslip?...shareCode=<4-16 letters/digits>), and only its code is kept - the card rebuilds the
     link from it, as for a saved slip's code. Anything else in the box is refused with a plain message. */
  function fdCode(v){ v = String(v || '').trim(); if(!v) return ''; var m = /^https:\/\/(?:[a-z]{2}\.)?sportsbook\.fanduel\.com\/addToBetslip\?(?:[^#\s]*&)?shareCode=([A-Za-z0-9]{4,16})(?:&[^#\s]*)?$/.exec(v); return m ? m[1] : null; }
  window.BSPostLegs = function(ls, opt){ opt = opt || {}; SRC = {legs: ls || [], ko: opt.ko, week: opt.week, done: opt.done, say: opt.say, sc: /^[A-Za-z0-9]{4,16}$/.test(opt.sc || '') ? opt.sc : null};
    $('sdT').value = opt.title || ''; $('sdO').value = opt.odds ? ((+opt.odds > 0 ? '+' : '') + (+opt.odds)) : ''; $('sdF').value = SRC.sc ? 'https://sportsbook.fanduel.com/addToBetslip?shareCode=' + SRC.sc : ''; openForm(); };
  /* 1/1/27 (owner, on token play: "I think we should just do this from the betslip"): the open slip packed as a post would carry it, for
     tokens.py's "Play it for tokens". {go} when the slip has NFL legs this page can't pack (the Parlay Builder can), {err} in plain words. */
  window.bsPostRow = function(){ if(nflElsewhere()) return {go: '/build/#do=tokens'}; var was = SRC; SRC = null; try { var ls = legsNow(); if(!ls.length) return {err: 'Add some legs first.'}; if(ls.length > 25) return {err: 'A token slip takes up to 25 legs.'};
      var kos = ls.map(koOf); if(kos.some(function(k){ return !k; })) return {err: 'Could not read the start times for these legs.'}; if(kos.some(function(k){ return Date.now() >= k; })) return {err: 'Remove the legs from games that already started first.'};
      var dec = ls.reduce(function(a, l){ return l.o ? a * (l.o > 0 ? 1 + l.o / 100 : 1 + 100 / -l.o) : a; }, 1), all = !ls.some(function(l){ return !l.o; });
      return {week: (window.__BS || {}).week || (window.__BSL || {}).week || +window.__BSW || null, legs: packLegs(ls), fd_odds: all ? Math.round(dec >= 2 ? (dec - 1) * 100 : -100 / (dec - 1)) : null, dec: all ? dec : null}; } finally { SRC = was; } };
  function legLine(l){ if(l.x) return l.n + (l.l ? ' ' + l.l : ''); if(l.gl) return l.pl; if(/^(Anytime|First|Either|2\+|3\+) ?TD$/.test(l.m)) return l.pl + ' ' + l.m.toLowerCase(); if(/^Under /.test(l.m)) return l.pl + ' under ' + l.ln + ' ' + l.m.slice(6).toLowerCase(); return l.pl + ' ' + Math.round(l.ln || 1) + '+ ' + String(l.m).toLowerCase(); }
  function packLegs(ls){ return ls.map(function(l){ if(l.x){ var xr = {k: l.k, id: l.id, sp: l.sp, pl: l.pl, m: l.m, n: l.n, l: l.l, p: l.p, o: l.o, g: l.g, gk: l.gk, ko: l.ko, fd: l.fd}; if(l.dk) xr.dk = l.dk; if(l.hr) xr.hr = l.hr; return xr; }
      return {k: l.pl + '|' + l.m + '|' + Math.round(l.ln || 1), pl: l.pl, m: l.m, ms: l.ms, ln: l.ln, o: l.o, g: l.g, tm: l.tm, opp: l.opp,
      fd: l.fd && l.fd.m && l.fd.s ? {m: l.fd.m, s: l.fd.s} : null, gl: l.gl ? {k: l.gl.k, side: l.gl.side} : null, ko: koOf(l), ob: l.ob ? 1 : undefined}; }); }
  /* 12/26 (owner: people can't post "the exact same bet twice", "it needs to say user so and so already posted on tailgate"): the database
     decides what the same bet is and refuses it (sql/social_v6_no_repeats.sql). The form asks when it opens (feed_dup), and says the same thing if
     the insert is refused. Until that SQL is run the question errors and the form works as before. */
  var dupN = 0;
  function dupMsg(t, id){ msg(t + (id ? '. ' : '.'), true); $('sdGo').disabled = true; if(!id) return;
    var a = document.createElement('a'); a.href = '/b/?p=' + (+id); a.textContent = /^You /.test(t) ? 'See your slip' : 'See it and tail it'; a.style.cssText = 'display:inline-block;padding:10px 0;color:inherit;font-weight:700;text-decoration:underline'; $('sdM').appendChild(a); }
  function dupAsk(A, ls){ var n = ++dupN; try { A.client.rpc('feed_dup', {p_legs: packLegs(ls)}).then(function(r){ var d = r && !r.error && r.data;
      if(n !== dupN || dlg.hidden || !d || !d.id || !d.handle) return; dupMsg(d.mine ? 'You already posted this on Tailgate' : '@' + d.handle + ' already posted this on Tailgate', d.id); }, function(){}); } catch(e){} }
  function openForm(){
    var A = window.bsAccount; var ls = legsNow();
    if(!ls.length){ alertish('Add some legs first.'); return; }
    // a slip handed over from a list has no betslip on the page to look at, so the form says what is about to go up
    var L = $('sdL'); if(L){ L.hidden = !SRC; L.textContent = SRC ? ls.length + ' leg' + (ls.length === 1 ? '' : 's') + ': ' + ls.slice(0, 4).map(legLine).join('; ') + (ls.length > 4 ? '; and ' + (ls.length - 4) + ' more' : '') : ''; }
    // a slip read from a screenshot on Social (bs_postnow): the price on the picture is offered only while the slip is exactly those legs
    try{ var pn = JSON.parse(sessionStorage.getItem('bs_postnow') || 'null'), ks = ls.map(function(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }).sort();
      if(pn && pn.odds && Date.now() - (+pn.t || 0) < 30 * 60e3 && !$('sdO').value && pn.keys && pn.keys.length === ks.length && pn.keys.every(function(k, i){ return k === ks[i]; })) $('sdO').value = (pn.odds > 0 ? '+' : '') + pn.odds; }catch(e){}
    if(!A || !A.client){ alertish('Accounts are not available right now.'); return; }
    if(!A.user){ var s = document.querySelector('#bsacct button'); if(s) s.click(); return; }   // opens the sign-in dialog
    var started = ls.filter(function(l){ var k0 = koOf(l); return k0 && Date.now() >= k0; });
    msg(started.length ? 'Remove the legs from games that already started first.' : '', !!started.length);
    $('sdH').textContent = '…'; A.client.from('feed_profiles').select('handle').eq('user_id', A.user.id).then(function(q){ var h = q && q.data && q.data[0] && q.data[0].handle;   // 11/16: the name the account chose (sql/social_v4.sql), else the assigned one
      if(h){ $('sdH').textContent = '@' + h; return; } return A.client.rpc('feed_handle', {u: A.user.id}).then(function(r){ $('sdH').textContent = r.data ? '@' + r.data : '(assigned when you post)'; }); }, function(){ $('sdH').textContent = '(assigned when you post)'; });
    $('sdGo').disabled = !!started.length; dlg.hidden = false; $('sdT').focus();
    dupN++; if(!started.length) dupAsk(A, ls);
  }
  function alertish(t){ if(SRC && SRC.say){ SRC.say(t); return; } var f = document.getElementById('flags') || document.getElementById('bslipFlags') || document.getElementById('bslipNote'); if(f){ f.innerHTML = '⚠ ' + t; } }
  // same list and normalisation as feed_clean() in the SQL: instant feedback here, the server has the final say
  var BAD1 = ['fuck','fck','fuk','fvck','phuck','shit','cunt','bitch','asshole','pussy','whore','slut','nigg','retard','kike','chink','wetback','tranny','dyke','twat','jizz','rape','nazi','hitler','porn','blowjob','handjob','motherf','bastard','douche','wank','bollock','arsehole','pedo','paedo'];
  var BAD2 = ['ass','damn','piss','tit','hoe','sex','anal','nig','fag','coon','dick','cock','cum','spic','cox'];
  function clean(t){ if(!t) return true; var n = t.toLowerCase(); var L = {'0':'o','1':'i','3':'e','4':'a','5':'s','7':'t','8':'b','@':'a','$':'s','!':'i','|':'l'}; n = n.replace(/[01345789@$!|]/g, function(c){ return L[c] || c; }).replace(/[^a-z ]/g, '');
    var j = n.replace(/ /g, ''); for(var i = 0; i < BAD1.length; i++) if(j.indexOf(BAD1[i]) >= 0) return false;
    for(i = 0; i < BAD2.length; i++) if(new RegExp('(^|\\s)' + BAD2[i] + 's?(\\s|$)').test(n)) return false; return true; }
  $('sdX').addEventListener('click', function(){ dlg.hidden = true; });
  dlg.addEventListener('click', function(e){ if(e.target === dlg) dlg.hidden = true; });
  // 12/14: on the Parlay Builder the legs' FanDuel ids come in its quick file (window.__BSQ); a post tapped before it lands waits for it once
  var qWait = 0;
  $('sdGo').addEventListener('click', function(){
    if(!SRC && !qWait && window.bsQuickIn && window.__BSQ && !(window.__BS || {}).__quick){ qWait = 1; window.bsQuickIn(function(){ $('sdGo').click(); }); return; } qWait = 0;
    var A = window.bsAccount, ls = legsNow(); if(ls.length > 25){ msg('Tailgate posts take up to 25 legs - this slip has ' + ls.length + '.', true); return; } var h = ($('sdH').textContent || '').replace(/^@/, ''), t = $('sdT').value.trim(), o = $('sdO').value.trim().replace(/[^0-9+-]/g, '');
    if(!/^[A-Za-z0-9_.]{2,20}$/.test(h)) h = 'sweeper';   // the server assigns the real one on insert
    if(!clean(t)){ msg('Keep the title clean - that one will not post.', true); return; }
    var odds = o ? parseInt(o, 10) : null; if(o && (isNaN(odds) || Math.abs(odds) < 100)){ msg('Price looks off - use American odds like +650 or -120.', true); return; }
    var kos = ls.map(koOf).filter(Boolean);
    if(!kos.length || ls.some(function(l){ return l.x && !l.ko; })){ msg('Could not read the start times for these legs.', true); return; }
    var legs = packLegs(ls);
    var fc = fdCode($('sdF').value); if(fc === null){ msg('That is not a FanDuel share link - copy it from FanDuel\'s betslip (Share), like https://sportsbook.fanduel.com/addToBetslip?shareCode=…', true); return; }
    var sc = fc || (SRC && SRC.sc) || ''; if(sc && legs.length) legs[0].sc = sc;   // 11/25: the poster's own FanDuel share code rides on the first leg (no new column); the feed rebuilds the link from it
    if(odds == null && ls.some(function(l){ return !l.o; })){ msg('Type the price your book gave for the whole slip - a leg BetSweep has no line for has no price of its own.', true); return; }
    var dec = ls.reduce(function(a, l){ return l.o ? a * (l.o > 0 ? 1 + l.o / 100 : 1 + 100 / -l.o) : a; }, 1);
    var row = {handle: h, title: t || null, week: ((SRC && SRC.week) || (window.__BS || {}).week || (window.__BSL || {}).week || +window.__BSW || null), legs: legs, fd_odds: odds != null ? odds : Math.round(dec >= 2 ? (dec - 1) * 100 : -100 / (dec - 1)),
      first_ko: new Date(Math.min.apply(null, kos)).toISOString(), last_ko: new Date(Math.max.apply(null, kos)).toISOString()};
    dupN++; $('sdGo').disabled = true; msg('Posting…');
    A.client.from('feed_posts').insert(row).select('id').then(function(r){
      $('sdGo').disabled = false;
      if(r.error){ var em = r.error.message || '', ec = r.error.code || ''; if(r.error.hint === 'feed_dup'){ dupMsg(em, r.error.details); return; } msg((ec === '42P01' || ec === 'PGRST205') ? 'Tailgate is still being set up - try again soon.' : /title_check/.test(em) ? 'That title is too long (60 characters max).' : /legs_check/.test(em) ? 'Tailgate posts take 1 to 25 legs.' : /fd_odds_check/.test(em) ? 'That price looks off - check the odds.' : 'Could not post: ' + em + (ec ? ' (' + ec + ')' : ''), true); try{ console.error('feed post', r.error); }catch(e){} return; }
      var pid = (r.data && r.data[0] && r.data[0].id) || '';
      try{document.dispatchEvent(new CustomEvent('bs-said',{detail:{k:'posted'}}))}catch(e){}   /* 12/23 slipsaid.py: the "Bet posted to Tailgate" pill, kept across the page change that follows */
      if(SRC && SRC.done){ var d0 = SRC.done; msg('Posted to Tailgate.'); setTimeout(function(){ dlg.hidden = true; msg(''); d0(pid); }, 700); return; }   // My BetSweep: stay here, the slip's row says it is on Tailgate
      msg('Posted! Opening Tailgate…'); setTimeout(function(){ location.href = '/social/#p' + pid; }, 600);
    });
  });
})();