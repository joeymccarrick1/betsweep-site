(function(){
  var TESS = 'https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js';
  var NICK = {ARI:'Cardinals',ATL:'Falcons',BAL:'Ravens',BUF:'Bills',CAR:'Panthers',CHI:'Bears',CIN:'Bengals',CLE:'Browns',DAL:'Cowboys',DEN:'Broncos',DET:'Lions',GB:'Packers',HOU:'Texans',IND:'Colts',JAX:'Jaguars',KC:'Chiefs',LV:'Raiders',LAC:'Chargers',LA:'Rams',MIA:'Dolphins',MIN:'Vikings',NE:'Patriots',NO:'Saints',NYG:'Giants',NYJ:'Jets',PHI:'Eagles',PIT:'Steelers',SF:'49ers',SEA:'Seahawks',TB:'Buccaneers',TEN:'Titans',WAS:'Commanders'};
  var CITY = {ARI:'Arizona',ATL:'Atlanta',BAL:'Baltimore',BUF:'Buffalo',CAR:'Carolina',CHI:'Chicago',CIN:'Cincinnati',CLE:'Cleveland',DAL:'Dallas',DEN:'Denver',DET:'Detroit',GB:'Green Bay',HOU:'Houston',IND:'Indianapolis',JAX:'Jacksonville',KC:'Kansas City',LV:'Las Vegas',LAC:'Los Angeles',LA:'Los Angeles',MIA:'Miami',MIN:'Minnesota',NE:'New England',NO:'New Orleans',NYG:'New York',NYJ:'New York',PHI:'Philadelphia',PIT:'Pittsburgh',SF:'San Francisco',SEA:'Seattle',TB:'Tampa Bay',TEN:'Tennessee',WAS:'Washington'};
  // 12/17: the NFL team a game line names - its nickname, and the city before it when one is printed, so "Florida Panthers" (NHL) or
  // "Charlotte 49ers" (college) is not read as Carolina or San Francisco. A city a letter or two off in the read still counts.
  function nflTeam(title){ var t = nrm(title), w = t.split(' ');
    return Object.keys(NICK).filter(function(k){ var nk = nrm(NICK[k]), i = (' ' + t + ' ').indexOf(' ' + nk + ' '); if (i < 0) return false;
      var before = t.slice(0, i).trim(); if (!before) return true; var c = nrm(CITY[k]), bw = before.split(' '), cw = bw.slice(-c.split(' ').length).join(' ');
      return 1 - lev(cw, c) / Math.max(cw.length, c.length) >= 0.6; })[0]; }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function nrm(s){ return String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[øØ]/g, 'o').replace(/ß/g, 'ss').toLowerCase().replace(/[^a-z ]+/g, ' ').replace(/\b(jr|sr|ii|iii|iv|v|ill)\b/g, ' ').replace(/\s+/g, ' ').trim(); }
  function lev(a, b){ if (a === b) return 0; var m = a.length, n = b.length, d = [], i, j; for (i = 0; i <= n; i++) d[i] = i;
    for (i = 1; i <= m; i++){ var p = d[0]; d[0] = i; for (j = 1; j <= n; j++){ var t = d[j]; d[j] = Math.min(d[j] + 1, d[j-1] + 1, p + (a[i-1] === b[j-1] ? 0 : 1)); p = t; } } return d[n]; }
  function legKey(l){ return l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); }

  // ---- the parser (pure: text + builder data in, legs out) ----
  // 12/17 (owner: "Importer needs to be better. It's not getting ever leg from Fanduel and I know our site has these lines. Also other
  // sports need to be able to be imported"): a grey caps line this list did not know (PASSING TDS, TO SCORE 2+ TOUCHDOWNS, every NBA /
  // NHL / soccer market) used to be skipped without a word, so the leg vanished from the count. Every caps line under a title is now a
  // leg: a market below is read against this week's NFL board, anything else against the other sports' boards (/b/xlegs.json, xlegs.py),
  // and what still finds nothing is listed as not imported, with the reason.
  var MK = [[/DRIVE|QUARTER|1ST HALF|FIRST HALF|2ND HALF|SECOND HALF|1ST PERIOD|2ND PERIOD|3RD PERIOD|INNING|1ST 5/i, null], [/EITHER PLAYER/i, 'Either TD'], [/FIRST TOUCHDOWN|1ST TOUCHDOWN|FIRST TD|1ST TD/i, 'First TD'],
    [/PASSING\s*(TDS?|TOUCHDOWN)|PASS(ING)?\s*TD/i, 'Passing TDs'], [/\b3\s*\+\s*(TOUCHDOWNS?|TDS?)\b/i, '3+ TD'], [/\b2\s*\+\s*(TOUCHDOWNS?|TDS?)\b/i, '2+ TD'],
    [/TIME TOUCHDOWN|ANYTIME TD|ANY TIME TD|TOUCHDOWN SCORER/i, 'Anytime TD'], [/RUSH(ING)?\s*\+\s*REC/i, 'Rush + Rec Yards'], [/LONGEST RECEPTION/i, 'Longest Reception'],
    [/RECEPTIONS/i, 'Receptions'], [/RECEIV/i, 'Receiving Yards'], [/RUSH(ING)?\s*Y/i, 'Rushing Yards'], [/PASS(ING)?\s*Y/i, 'Passing Yards'],
    [/MONEY\s?LINE/i, 'Moneyline'], [/SPREAD/i, 'Spread'], [/TOTAL POINTS|GAME TOTAL/i, 'Total']];
  // caps lines on a FanDuel screen that are not a leg's market
  var NOTLEG = /SAME GAME|PARLAY|\bSGP\b|\bLEGS?\b|WAGER|PAYOUT|TO WIN\b(?!.*(MATCH|GAME))|CASH ?OUT|BET ?ID|PLACED|SETTLED|OPEN BETS|MY BETS|BETSLIP|BET SLIP|BOOST|NO SWEAT|SELECTIONS|REMOVE|PLACE BET|GAMBL|1-800|RESPONSIBL|DEPOSIT|ACCOUNT|SHARE|VIEW |SHOW |HIDE |STRAIGHT|ROUND ROBIN|TEASER|SINGLES|PROMOS?\b|ODDS CHANGE|ACCEPT|RECEIPT|STAKE|RETURNS|POTENTIAL|LIVE NOW|STARTS|FANDUEL|SPORTSBOOK/i;
  function descriptor(line){   // the grey caps line under each leg title: its market (one of MK's), null (a drive / quarter / half prop), '?' (any other market)
    var letters = line.replace(/[^A-Za-z]/g, ''); if (letters.length < 6) return undefined;
    var caps = line.replace(/[^A-Z]/g, '').length / letters.length; if (caps < 0.7) return undefined;
    if (HDR.test(line) || NOTLEG.test(line)) return undefined;
    for (var i = 0; i < MK.length; i++) if (MK[i][0].test(line)) return MK[i][1];
    return '?'; }
  var HDR = / @ | v | vs\.? | at /i;   // the game header ("Minnesota Vikings @ Green Bay Packers", soccer "Brentford v Newcastle")
  function oddsIn(s){ var m = String(s).match(/(?:^|\s)([+\-−~“"]?)(\d{3,6})\s*$/); if (!m) return null; var sign = m[1] === '+' ? 1 : -1; return m[1] === '+' ? +m[2] : -m[2]; }
  function players(BS){ var P = {}; (BS.legs || []).forEach(function(l){ if (!l.gl && l.pl) P[l.pl] = 1; }); (BS.__names || []).forEach(function(n){ P[n] = 1; });   // __names: the Players directory, so legs FanDuel stopped pricing at kickoff still import
    return Object.keys(P).map(function(p){ return {pl: p, n: nrm(p)}; }); }
  function matchName(text, P){   // best player whose name is in the text (exact, else within 2 edits per window)
    var t = nrm(text); if (t.length < 4) return null; var best = null, bs = 0, words = t.split(' ');
    P.forEach(function(p){ var s = 0;
      if ((' ' + t + ' ').indexOf(' ' + p.n + ' ') >= 0) s = 100 + p.n.length;
      else { var k = p.n.split(' ').length; if (k < 2) return; for (var i = 0; i + k <= words.length; i++){ var w = words.slice(i, i + k).join(' '), d = lev(w, p.n), r = 1 - d / Math.max(w.length, p.n.length); if (r >= 0.8 && r * 100 > s) s = r * 100; } }
      if (s > bs){ bs = s; best = p.pl; } });
    return best; }
  // FanDuel's share link -> its share code (letters and digits only), or null. Nothing else is accepted, so a slip can never carry
  // a link to anywhere but FanDuel's own betslip page; the link is rebuilt from the code wherever it is shown.
  var FDSHARE = 'https://sportsbook.fanduel.com/addToBetslip?shareCode=';
  function fdCode(v){ var m = String(v == null ? '' : v).trim().match(/^https:\/\/(?:[a-z]{2}\.)?sportsbook\.fanduel\.com\/addToBetslip\/?\?(?:[A-Za-z0-9_.%\[\]=-]+&)*shareCode=([A-Za-z0-9]{4,16})(?:&[A-Za-z0-9_.%\[\]=-]*)*$/); return m ? m[1] : null; }

  // ---- the other sports (12/17): /b/xlegs.json, every leg their boards' + buttons add (xlegs.py), read the way the slip reads a + ----
  var XTAG = {nba: 'NBA', cfb: 'CFB', cbb: 'CBB', nhl: 'NHL', mlb: 'MLB', epl: 'EPL', bundesliga: 'BUN', laliga: 'LIGA', seriea: 'SERIE A', mls: 'MLS', ligue1: 'LIGUE 1', ucl: 'UCL', europa: 'UEL', conference: 'UECL', facup: 'FA CUP', carabao: 'EFL CUP', copadelrey: 'COPA', dfbpokal: 'POKAL', coppaitalia: 'COPPA'};
  function statOf(s){   // a market in words -> one key, for a board's line words ("15+ points", "anytime goal") and a slip's caps line alike
    s = String(s || '').toUpperCase();
    s = s.replace(/^\s*\d+(\.\d+)?\s*\+\s*/, '');   // "15+ points": the number is not part of the market
    if (/(PTS|POINTS?|REB(OUNDS)?|AST|ASSISTS?)\s*[+&]\s*(PTS|POINTS?|REB|AST)|\bPRA\b|\bP\s*\+\s*R\b|\bPR\b|\bPA\b|\bRA\b/.test(s)) return 'combo';
    if (/SCORE OR ASSIST|GOAL OR ASSIST|GOALSCORER OR ASSIST/.test(s)) return 'ga';
    if (/SHOTS?\s*ON\s*(TARGET|GOAL)|\bSOG\b|\bSOT\b/.test(s)) return 'sot';
    if (/BLOCK/.test(s)) return 'blk';
    if (/\bSAVES?\b/.test(s)) return 'sv';
    if (/\bSHOTS?\b/.test(s)) return 'shots';
    if (/THREE|3\s*-?\s*P(OINT|T)|MADE\s*3|\b3PM\b/.test(s)) return 'fg3';
    if (/REBOUND|\bREB\b/.test(s)) return 'reb';
    if (/ASSIST|\bAST\b/.test(s)) return 'ast';
    if (/POINTS?\b|\bPTS\b/.test(s)) return 'pts';
    if (/GOAL|TO SCORE\b/.test(s)) return 'goal';
    if (/STRIKEOUT/.test(s)) return 'k'; if (/HOME RUN/.test(s)) return 'hr'; if (/\bHITS?\b/.test(s)) return 'hit';
    return null; }
  var XD = null;
  function xData(){ if (XD) return XD;
    return XD = fetch('/b/xlegs.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(d){ return d ? xIndex(d) : null; }).catch(function(){ XD = null; return null; }); }
  function xIndex(d){   // rows -> legs, the players by name, the teams by name
    var G = d.games || [], X = {legs: [], P: [], T: [], byName: {}};
    (d.legs || []).forEach(function(r){ var g = G[r[10]] || [], l = {sp: r[0], id: r[1], n: r[2], l: r[3], p: r[4], g: g[1] || '', gk: g[2] || '', ko: g[3] || 0};
      if (r[5]){ l.o = r[5]; l.bn = r[6] || 'FanDuel'; } if (r[7]) l.fd = r[7]; if (r[8]){ l.dk = r[8].slice(0, 2); if (r[8].length > 2) l.dkx = r[8][2]; } if (r[9]){ l.hr = r[9].slice(0, 2); if (r[9].length > 2) l.hrx = r[9][2]; }   // 12/23: a third item is the book's own number where it hangs another
      var c = {x: l, full: r[11] || '', st: statOf(r[3]), ln: 0, side: ''}, m;
      if ((m = /^(\d+)\+/.exec(r[3]))) c.ln = +m[1]; else if (/^anytime |to score or assist/.test(r[3])) c.ln = 1;
      if ((m = /^(Over|Under) (\d+(?:\.\d+)?)(?: goals)?$/.exec(r[2]))){ c.side = m[1]; c.ln = +m[2]; c.kind = 'tot'; }
      else if (/moneyline|match result/.test(r[3])){ c.kind = 'ml'; c.ab = r[2] === 'Draw' ? 'Draw' : r[2].replace(/ to win$/, ''); }
      else if (/spread|puck line|run line/.test(r[3]) && (m = /^(.+) ([+-]\d+(?:\.\d+)?)$/.exec(r[2]))){ c.kind = 'sp'; c.ab = m[1]; c.ln = +m[2]; }
      else if (r[2] === 'Both teams to score'){ c.kind = 'btts'; c.side = r[3]; }
      else if (c.st && c.ln){ c.kind = 'prop'; [r[2], r[11]].forEach(function(nm){ var k = nrm(nm); if (k.length < 4 || (k.indexOf(' ') < 0 && k.length < 5)) return; if (!X.byName[k]){ X.byName[k] = []; X.P.push({pl: k, n: k}); } X.byName[k].push(c); }); }
      X.legs.push(c); });
    Object.keys(d.teams || {}).forEach(function(sp){ var T = d.teams[sp]; Object.keys(T).forEach(function(ab){ (T[ab] || []).forEach(function(nm, j){ var k = nrm(nm); if (k.length >= 4) X.T.push({sp: sp, ab: ab, n: k, full: j === 0}); }); }); });
    X.T.sort(function(a, b){ return (b.full - a.full) || (b.n.length - a.n.length); });
    return X; }
  function xTeams(text, X, fullOnly){   // the teams named in the text, full names first, each once
    var t = ' ' + nrm(text) + ' ', out = [], took = '';
    X.T.forEach(function(x){ if (fullOnly && !x.full) return; if (t.indexOf(' ' + x.n + ' ') < 0) return; if (out.some(function(o){ return o.sp === x.sp && o.ab === x.ab; })) return;
      if (took.indexOf(' ' + x.n + ' ') >= 0) return; out.push(x); took += ' ' + x.n + ' '; });
    return out; }
  function inGk(c, ab){ return (' ' + c.x.gk + ' ').indexOf(' ' + ab + ' ') >= 0; }
  function xPick(C, game, X){   // several boards' legs fit: the one in the slip's game, else the soonest
    if (!C.length) return null; if (C.length > 1 && game){ var H = xTeams(game, X), inG = C.filter(function(c){ return H.some(function(h){ return h.sp === c.x.sp && inGk(c, h.ab); }); }); if (inG.length) C = inG; }
    return C.slice().sort(function(a, b){ return (a.x.ko || 9e15) - (b.x.ko || 9e15); })[0]; }
  function xOk(c, odds){ var x = c.full && c.kind === 'prop' ? Object.assign({}, c.x, {n: c.full}) : c.x, tag = XTAG[x.sp] || x.sp.toUpperCase(), w = c.kind === 'prop' ? x.n + ' ' + x.l : x.n + (c.kind === 'tot' ? ' ' + x.l + ' (' + x.gk + ')' : c.kind === 'btts' ? ': ' + x.l + ' (' + x.gk + ')' : c.kind === 'ml' && x.n === 'Draw' ? ' (' + x.gk + ')' : '');
    return {ok: true, sp: x.sp, x: x, key: 'x|' + x.sp + '|' + x.id, label: tag + ' · ' + w, odds: odds || (x.o ? parseInt(x.o, 10) : null)}; }   // the price FanDuel showed wins over ours
  function xLeg(title, desc, game, X, odds, raw){
    if (!X) return null;
    var txt = title + ' ' + desc, U = txt.toUpperCase(), num, m, C;
    var ou = title.match(/\b(Over|Under)\s*\(?\s*\+?(\d+(?:\.\d+)?)/i), plus = title.match(/(\d+(?:\.\d+)?)\s*\+/) || desc.match(/(\d+(?:\.\d+)?)\s*\+/);
    // a player's leg: his name on the caps line ("LEBRON JAMES - POINTS") or in the title
    var cap = desc.split(/\s+-\s+/)[0], who = (cap && cap !== desc ? matchName(cap, X.P) : null) || matchName(title, X.P);
    if (who){
      var rest = U.replace(new RegExp(who.split(' ').join('|'), 'gi'), ' '), st = statOf(desc.indexOf(' - ') > 0 ? desc.slice(desc.indexOf(' - ') + 3) : desc) || statOf(rest);
      if (st === 'combo') return {ok: false, raw: raw, why: 'combined stats (points + rebounds and the like) are not on our boards'};
      if (!st) return {ok: false, raw: raw, why: 'we do not price this market'};
      if (ou && /^u/i.test(ou[1])) return {ok: false, raw: raw, why: 'player unders are not on our ' + 'boards outside the NFL'};
      num = ou ? Math.floor(+ou[2]) + 1 : plus ? Math.ceil(+plus[1]) : (st === 'goal' || st === 'ast' || st === 'ga') ? 1 : 0;
      if (!num) return {ok: false, raw: raw, why: 'could not read the line'};
      C = (X.byName[who] || []).filter(function(c){ return c.st === st && c.ln === num; });
      var hit = xPick(C, game, X); if (hit) return xOk(hit, odds);
      // his market is on the board at other numbers (the NBA ladder runs 2+, 4+, 6+ assists; FanDuel also sells 3+): the leg is saved and
      // graded like the NFL's off-ladder legs - same id shape with this number, no chance or price, so it stays off the betslip
      var sib = xPick((X.byName[who] || []).filter(function(c){ return c.st === st && /\|\d+$/.test(c.x.id) && /^\d+\+ /.test(c.x.l); }), game, X);
      if (sib){ var y = {sp: sib.x.sp, id: sib.x.id.replace(/\|\d+$/, '|' + num), n: sib.x.n, l: sib.x.l.replace(/^\d+\+/, num + '+'), p: null, g: sib.x.g, gk: sib.x.gk, ko: sib.x.ko};
        var u = xOk({x: y, kind: 'prop', full: sib.full}, odds); u.unpriced = true; return u; }
      return {ok: false, raw: raw, why: 'that market is not on our board for him'}; }
    // a game line
    var kind = /BOTH TEAMS TO SCORE|\bBTTS\b/.test(U) ? 'btts' : /SPREAD|HANDICAP|PUCK\s*LINE|RUN\s*LINE/.test(U) ? 'sp' : ou && /TOTAL|OVER\s*\/\s*UNDER|GOALS|POINTS|RUNS/.test(U) ? 'tot' : /MONEY\s?LINE|TO WIN|RESULT|WIN.?DRAW.?WIN|1X2|60 MIN|REGULATION|MATCH ODDS|MATCH BETTING|WINNER/.test(U) || /^draw$/i.test(title.trim()) ? 'ml' : null;
    if (!kind) return null;
    var H = xTeams(game || '', X);
    if (kind === 'tot' || kind === 'btts' || /^draw$/i.test(title.trim())){
      C = X.legs.filter(function(c){ if (c.kind !== kind && !(kind === 'ml' && c.kind === 'ml' && c.ab === 'Draw')) return false; if (kind === 'ml' && c.ab !== 'Draw') return false;
        if (kind === 'tot' && !(c.side.toLowerCase() === ou[1].toLowerCase() && c.ln === +ou[2])) return false;
        if (kind === 'btts' && c.side !== (/\bno\b/i.test(title) ? 'no' : 'yes')) return false;
        return H.filter(function(h){ return h.sp === c.x.sp && inGk(c, h.ab); }).length >= Math.min(2, H.length) && H.length; });
      var hit2 = xPick(C, game, X); return hit2 ? xOk(hit2, odds) : {ok: false, raw: raw, why: H.length ? 'game line not on our board' : 'could not tell which game'}; }
    var tm = xTeams(title, X); if (!tm.length) return {ok: false, raw: raw, why: 'could not tell which team'};
    var sp = kind === 'sp' ? (title.replace(/[−–—~]/g, '-').match(/\(\s*([+-]?)\s*(\d+(?:\.\d+)?)\s*\)/) || title.replace(/[−–—~]/g, '-').match(/([+-]?)\s*(\d+(?:\.\d+)?)\s*$/)) : null;
    if (kind === 'sp' && !sp) return {ok: false, raw: raw, why: 'could not read the line'};
    C = X.legs.filter(function(c){ if (c.kind !== kind) return false; if (!tm.some(function(t){ return t.sp === c.x.sp && t.ab === c.ab; })) return false;
      if (kind === 'sp') return sp[1] ? c.ln === +(sp[1] + sp[2]) : Math.abs(c.ln) === +sp[2]; return true; });
    var hit3 = xPick(C, game, X); return hit3 ? xOk(hit3, odds) : {ok: false, raw: raw, why: 'game line not on our board'}; }

  function parse(text, BS, X){
    var P = players(BS), legs = BS.legs || [], out = {legs: [], odds: null, stake: null};
    var L = String(text).split(/\n+/).map(function(s){ return s.replace(/[|]/g, ' ').replace(/\s+/g, ' ').trim(); }).filter(Boolean);
    money(L, out);
    var used = {}, hdr = '';
    L.forEach(function(s, i){
      if (HDR.test(s) && descriptor(s) === undefined) hdr = s;   // 11/14: the game header sits above its legs; a total must come from that game, not the first "Over 40.5" on the board
      var m = descriptor(s); if (m === undefined) return;
      // the title: the nearest line above with real words (skip lone odds / icon noise and the game line)
      var t = '', j = i - 1; while (j >= 0 && j >= i - 3){ var c = L[j]; if (c.replace(/[^A-Za-z]/g, '').length >= 4 && !HDR.test(c) && descriptor(c) === undefined && !used[j]){ t = c; used[j] = 1; break; } j--; }
      if (m === '?' && !t) return;   // a caps line with no leg above it is screen furniture, not a leg
      var game = (L[i+1] && HDR.test(L[i+1]) && descriptor(L[i+1]) === undefined) ? L[i+1] : hdr;
      var odds = oddsIn(t) || oddsIn(s) || (L[i-1] && /^[+\-−~“"]?\d{3,6}$/.test(L[i-1]) ? oddsIn(L[i-1]) : null);
      var title = t.replace(/\s*[+\-−~“"]?\d{3,6}\s*$/, '');
      var raw = (title || s).replace(/^[^A-Za-z]*(?:[A-Za-z]{1,2}[^A-Za-z]+)?/, '');
      if (m === null){ out.legs.push({ok: false, raw: raw, why: 'drive / quarter / half props are not priced on BetSweep'}); return; }
      var r = null;
      // a game line whose team is another sport's by its full name ("Florida Panthers", not the NFL's Panthers) goes to that sport first
      if (X && (m === 'Moneyline' || m === 'Spread' || m === 'Total') && xTeams(title + ' ' + (m === 'Total' ? game : ''), X, true).length) r = xLeg(title, s, game, X, odds, raw);
      if (!(r && r.ok) && m !== '?') { var n = nflLeg(m, title, s, game, odds, raw, P, legs); if (n.ok || !r) r = n; }
      if (!(r && r.ok) && X){ var x = xLeg(title, s, game, X, odds, raw); if (x && (x.ok || !r || m === '?')) r = x; }
      out.legs.push(r || {ok: false, raw: raw, why: 'we do not price this market'});
    });
    if (out.odds == null && out.legs.length === 1 && out.legs[0].odds) out.odds = out.legs[0].odds;   // a straight bet: its one price is the slip's
    settle(out);
    return out; }
  // 12/22 (owner: "do a better job at importing the price (+6564) and how much you spend ($100) and make ($6664) based off of the betslip"):
  // the slip's price, wager and payout. Header "Same Game Parlay +6564 +8206" / "7 Leg Parlay +2002": the first price is the slip's own,
  // a second, higher one is FanDuel's boosted price. Money comes as "$100.00 $8,306.97" over "TOTAL WAGER TOTAL PAYOUT" (My Bets), or
  // "Total wager $10.00" / "Potential payout $210.00" / "To win $200.00" on one line or with the amount on the line below (the betslip).
  var MLAB = /TOTAL\s*WAGER|WAGER|STAKE|TOTAL\s*PAYOUT|POTENTIAL\s*PAYOUT|PAYOUT|TOTAL\s*RETURNS?|POTENTIAL\s*RETURNS?|RETURNS|TO\s*WIN\b(?!.*(MATCH|GAME))/gi;
  function cash(s){ var r = [], re = /\$\s*(\d[\d,]*(?:\.\d{1,2})?)/g, m; while ((m = re.exec(s))) r.push(+m[1].replace(/,/g, '')); return r; }
  function prices(s){ var r = [], re = /(?:^|[\s(\u201d"])([+\-\u2212])\s?(\d{3,6})(?![\d.%])/g, m; s = String(s).replace(/\u2122/g, ' ');
    while ((m = re.exec(s))) r.push(m[1] === '+' ? +m[2] : -m[2]); return r; }
  function money(L, out){
    var first = L.length; L.some(function(s, i){ if (descriptor(s) !== undefined){ first = i; return true; } return false; });
    L.forEach(function(s, i){
      if (out.odds == null && i < first && /\bLEGS?\b|PARLAY|\bSGP|SAME GAME|STRAIGHT|SINGLE|ROUND ROBIN|TEASER/i.test(s) && !HDR.test(s)){ var ps = prices(s);
        if (ps.length){ out.odds = ps[0]; if (ps.length > 1 && ps[0] > 0 && ps[1] > ps[0]) out.bodds = ps[1]; } }
      var bp = s.match(/BOOST\D{0,12}(\d{1,3})\s*%/i) || s.match(/(\d{1,3})\s*%\s*(?:PROFIT\s*)?BOOST/i); if (bp && out.bpct == null && +bp[1] > 0 && +bp[1] <= 300) out.bpct = +bp[1];
      var labs = s.match(MLAB); if (!labs) return;
      var amt = cash(s); if (!amt.length && i > 0 && !L[i-1].match(MLAB)) amt = cash(L[i-1]); if (!amt.length && L[i+1] && !L[i+1].match(MLAB)) amt = cash(L[i+1]);
      labs.forEach(function(lb, j){ var v = amt[j]; if (!(v > 0)) return; lb = lb.toUpperCase();
        if (/WAGER|STAKE/.test(lb)){ if (out.stake == null) out.stake = v; } else if (/TO\s*WIN/.test(lb)){ if (out.towin == null) out.towin = v; } else if (out.fdpay == null) out.fdpay = v; }); }); }
  function dec(o){ return o > 0 ? 1 + o / 100 : o < 0 ? 1 + 100 / -o : 0; }
  function settle(out){
    var st = out.stake, fp = out.fdpay != null ? out.fdpay : (st && out.towin ? st + out.towin : null), r2 = function(v){ return Math.round(v * 100) / 100; };
    if (out.odds == null && st && fp && fp > st){ var d0 = fp / st; out.odds = d0 >= 2 ? Math.round((d0 - 1) * 100) : -Math.round(100 / (d0 - 1)); }   // no price in the shot: the one its money says
    // only the boosted price was read and the boost is named: the slip's own price is that profit without the boost
    if (out.odds > 0 && !out.bodds && out.bpct && st && fp && Math.abs(st * dec(out.odds) - fp) <= Math.max(1, fp * 0.002)){ out.bodds = out.odds; out.odds = Math.floor(out.odds / (1 + out.bpct / 100)); }
    if (st && out.odds) out.pay = r2(st * dec(out.odds));
    // a boost: FanDuel paying more than the price does, or a second price in the header
    var bpay = fp && out.pay && fp > out.pay * 1.005 + 0.01 ? fp : null;
    if (bpay || out.bodds){ var bo = out.bodds || Math.floor((bpay / st - 1) * 100);
      out.boost = {odds: bo, pct: out.bpct || (out.odds > 0 ? Math.round((bo / out.odds - 1) * 100) : null), pay: bpay || (st ? r2(st * dec(bo)) : null)}; }
    if (out.pay == null && fp && !out.boost) out.pay = r2(fp);
    delete out.bodds; delete out.bpct; delete out.fdpay; delete out.towin; }
  function nflLeg(m, title, s, game, odds, raw, P, legs){   // one leg against this week's NFL board (the Parlay Builder's legs)
      if (m === 'Either TD'){ var two = title.split(/\s+or\s+/i); var a = two[0] && matchName(two[0], P), b = two[1] && matchName(two[1], P);
        if (a && b) return {ok: true, key: a + ' or ' + b + '|Either TD|1', label: a + ' or ' + b + ' anytime TD', odds: odds};
        return {ok: false, raw: raw, why: 'could not read both names'}; }
      if (m === 'Moneyline' || m === 'Spread' || m === 'Total'){
        var gl = legs.filter(function(l){ return l.gl && l.m === m; }), hit = null;
        var inGame = function(l){ return !game || game.indexOf(NICK[l.g.split('-')[0]] || '~') >= 0 || game.indexOf(NICK[l.g.split('-')[1]] || '~') >= 0; };
        if (m === 'Total'){ var tm = title.match(/(Over|Under)\s*\(?\s*\+?(\d+(?:\.\d+)?)/i); if (tm){ var pl = tm[1][0].toUpperCase() + tm[1].slice(1).toLowerCase() + ' ' + (+tm[2]);
            hit = gl.filter(function(l){ return l.pl === pl && inGame(l); })[0]; } }
        else { var ab = nflTeam(title);
          if (ab){ if (m === 'Moneyline') hit = gl.filter(function(l){ return l.pl === NICK[ab] + ' ML'; })[0];
            else { var tt2 = title.replace(/[−–—~]/g, '-'), sp = tt2.match(/\(\s*([+-]?)\s*(\d+(?:\.\d+)?)\s*\)/) || tt2.match(/([+-]?)\s*(\d+(?:\.\d+)?)\s*$/);   // 11/14: the bracketed number wins wherever it sits - the odds after it can read as junk ("(+2.5) 1M" was -111)
              if (sp){ var num = +sp[2], cand = sp[1] ? [sp[1] + num] : ['+' + num, '-' + num];   // sign lost in the read: whichever of the two this team has
                hit = gl.filter(function(l){ return cand.some(function(c){ return l.pl === ab + ' ' + c; }) && inGame(l); })[0]; } } } }
        if (hit) return {ok: true, key: legKey(hit), label: hit.pl + (m === 'Total' ? ' (' + hit.g + ')' : ''), odds: odds, leg: hit};
        return {ok: false, raw: raw, why: 'game line not on our boards'}; }
      // player props: name from the caps line (cleaner), else the title
      var capName = s.split(/\s+-\s+/)[0]; var who = (capName && capName !== s ? matchName(capName, P) : null) || matchName(title, P);
      if (!who) return {ok: false, raw: raw, why: 'player not on our boards'};
      var ln = 1, mk = m, n;
      if (m === 'Anytime TD' || m === 'First TD' || m === '2+ TD' || m === '3+ TD') ln = 1;
      else if ((n = title.match(/(\d+(?:\.\d+)?)\s*\+/))) ln = +n[1];
      else if ((n = title.match(/Over\s*\(?\s*\+?(\d+(?:\.\d+)?)/i))) ln = Math.ceil(+n[1]);
      else if ((n = title.match(/Under\s*\(?\s*\+?(\d+(?:\.\d+)?)/i))){ ln = +n[1]; mk = 'Under ' + m; }
      else if (m === 'Passing TDs' && (n = s.match(/(\d+)\s*\+/))) ln = +n[1];
      else return {ok: false, raw: raw, why: 'could not read the line'};
      if (/^Under (Passing TDs|.*TD)$/.test(mk)) return {ok: false, raw: raw, why: 'touchdown unders are not on our boards'};
      var same = legs.filter(function(l){ return l.pl === who && l.m === mk && Math.round(l.ln || 1) === Math.round(ln || 1); })[0];
      var key = same ? legKey(same) : who + '|' + mk + '|' + Math.round(ln || 1);
      var label = mk === 'Anytime TD' ? who + ' anytime TD' : mk === 'First TD' ? who + ' first TD' : /^\d\+ TD$/.test(mk) ? who + ' ' + mk.replace(' TD', ' touchdowns') : mk === 'Passing TDs' ? who + ' ' + ln + '+ passing TDs' : /^Under /.test(mk) ? who + ' under ' + ln + ' ' + mk.slice(6).toLowerCase() : who + ' ' + ln + '+ ' + mk.toLowerCase();
      return {ok: true, key: key, label: label, odds: odds, leg: same, unpriced: !same}; }

  // ---- image -> text, in the browser ----
  function loadTess(){ if (window.Tesseract) return Promise.resolve(window.Tesseract);
    return new Promise(function(res, rej){ var s = document.createElement('script'); s.src = TESS; s.onload = function(){ res(window.Tesseract); }; s.onerror = function(){ rej(new Error('could not load the reader')); }; document.head.appendChild(s); }); }
  function prep(file){ return new Promise(function(res, rej){ var img = new Image(), u = URL.createObjectURL(file);
    img.onload = function(){ var sc = img.width < 1400 ? 2 : 1, w = img.width * sc, h = img.height * sc, c = document.createElement('canvas'); c.width = w; c.height = h;
      var x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, w, h); var d = x.getImageData(0, 0, w, h), p = d.data, sum = 0, i;
      for (i = 0; i < p.length; i += 4){ var v = Math.max(p[i], p[i+1], p[i+2]); p[i] = v; sum += v; }
      var dark = sum / (p.length / 4) < 128;
      for (i = 0; i < p.length; i += 4){ var g = dark ? 255 - p[i] : p[i]; g = g < 150 ? 0 : 255; p[i] = p[i+1] = p[i+2] = g; p[i+3] = 255; }
      x.putImageData(d, 0, 0); URL.revokeObjectURL(u); res(c); };
    img.onerror = function(){ rej(new Error('that file is not a picture we can open')); }; img.src = u; }); }
  var BSD = null;
  function builderData(){ if (BSD) return Promise.resolve(BSD);
    // 12/14: the page's file leaves i / bk / e to be rebuilt from the price (bsfile.py) and carries no FanDuel ids or per-ending chances -
    // those are in the quick file the page names (window.__BSQ); a post or import made from here takes them from it.
    var QS = null;
    return fetch('/build/', {cache: 'no-cache'}).then(function(r){ return r.text(); }).then(function(h){ var q = h.match(/window\.__BSQ = "(\/build\/data-[0-9a-f]+\.js)"/); QS = q ? q[1] : null; var m = h.match(/src="(\/build\/data-[0-9a-f]+\.js)"/); return m ? fetch(m[1]).then(function(r){ return r.text(); }) : h; })
      .then(function(js){ var i = js.indexOf('window.__BS = '); if (i < 0) throw new Error('no board data'); var s = js.indexOf('{', i), dep = 0, q = false, e = false, k;
        for (k = s; k < js.length; k++){ var ch = js[k]; if (q){ if (e) e = false; else if (ch === '\\') e = true; else if (ch === '"') q = false; continue; } if (ch === '"') q = true; else if (ch === '{') dep++; else if (ch === '}'){ dep--; if (!dep) break; } }
        BSD = (function(D){ if(!D || !D.legs) return D; var L = D.legs, T = D.wt, K = D.kd;
  if(T) L.forEach(function(l){ if(Array.isArray(l.w)) l.w = l.w.map(function(i){ return T[i]; }).join('; '); });
  L.forEach(function(l, k){ if(l.i == null) l.i = k;
    if(K && l.bk === undefined && K[0][k] != null){ var o = l.o, b = Math.floor((o > 0 ? 100 / (o + 100) : -o / (-o + 100)) * 1e4 + 0.5) + K[0][k];
      l.bk = b / 1e4; if(l.e === undefined) l.e = (Math.floor((l.p - l.bk) * 1e4 + 0.5) + K[1][k]) / 1e4; } });
  return D; })(JSON.parse(js.slice(s, k + 1)));
        return (QS ? fetch(QS).then(function(r){ return r.ok ? r.text() : ''; }).then(function(t){ var a = t.indexOf('{'), b = t.indexOf(';if(window.__bsQuick'); if (a < 0 || b < a) return;
            var Q = JSON.parse(t.slice(a, b)), L = BSD.legs || []; if (Q.n !== L.length || Q.built !== BSD.built) return;
            ['sc', 'fd'].forEach(function(f){ (Q[f] || []).forEach(function(v, x){ if (v != null && L[x]) L[x][f] = v; }); }); }).catch(function(){}) : Promise.resolve())
          .then(function(){ return fetch('/player/'); }).then(function(r){ return r.ok ? r.text() : ''; }).catch(function(){ return ''; })
          .then(function(h){ var names = [], re = /<span><b>([^<]+)<\/b>/g, m; while ((m = re.exec(h))) names.push(m[1].replace(/&#x27;|&#39;/g, "'").replace(/&amp;/g, '&')); BSD.__names = names; return BSD; }); }); }

  // owner 11/1: "when I import a slip from Fanduel I can load it to my betslip on betsweep" - the open betslip is bs_slipk_w<W> (the same key the
  // builder, boards and player pages share); legs the builder prices come up in the slip with the model's numbers, the rest stay on the saved slip.
  // 11/14: a total's key has no game in it ("Over 49.5|Total|50" is a line in several games), so the builder also reads bs_slipg_w<W>
  // ({key: [gid, ...]} in slip order) to put each one back in its own game. The importer never wrote it, so every imported total opened
  // in the first game with that number (owner's 12-leg slip: seven totals all came back as DET-NE). gmapOf builds it from the matched legs.
  function gmapOf(BS, legs){ var n = {}; (BS.legs || []).forEach(function(l){ var k = legKey(l); (n[k] = n[k] || {})[l.g] = 1; });
    var g = {}; legs.forEach(function(x){ if (x && x.key && x.leg && x.leg.g && n[x.key] && (Object.keys(n[x.key]).length > 1 || x.leg.m === 'Total')) (g[x.key] = g[x.key] || []).push(x.leg.g); }); return g; }
  // 12/17: an imported leg from another sport goes on the one slip every sport shares (sport_slip.py bs_xslip, whole legs with their
  // sport), so loading a mixed slip puts its NFL legs in the builder's list and the rest in that one; the slip on every page shows both.
  function xSlipLeg(x){ var o = {}; ['id', 'n', 'l', 'p', 'g', 'gk', 'ko', 'o', 'bn', 'fd', 'dk', 'hr', 'dkx', 'hrx', 'sp'].forEach(function(k){ if (x[k] != null && x[k] !== '') o[k] = x[k]; }); return o; }
  function loadSlip(BS, keys, gm, xl){
    xl = (xl || []).filter(function(x){ return x && x.p > 0; });   /* the betslip prices every leg: an off-ladder leg stays on the saved slip only */ keys = keys.filter(function(k){ return !/^x\|/.test(k); });
    try{ localStorage.setItem('bs_xslip', JSON.stringify(xl.map(xSlipLeg))); }catch(e){}
    var W = BS.week, have = {}; (BS.legs || []).forEach(function(l){ have[legKey(l)] = 1; });
    var on = keys.filter(function(k){ return have[k]; }), off = keys.length - on.length;
    try{ localStorage.setItem('bs_slipg_w' + W, JSON.stringify(gm || {}));   /* 11/15: never removeItem here - a removal undone by the account sync reloaded the page in a loop */ }catch(e){}
    try{ localStorage.setItem('bs_slipk_w' + W, JSON.stringify(on)); if (off) sessionStorage.setItem('bs_impnote', off + ' leg' + (off === 1 ? '' : 's') + ' from your FanDuel slip ' + (off === 1 ? 'is' : 'are') + ' not on the builder board (games already under way, either-player TDs or lines we do not price) - ' + (off === 1 ? 'it stays' : 'they stay') + ' on the saved slip.'); }catch(e){}
    location.href = keys.length || !xl.length ? '/legs/#slip' : '/' + xl[0].sp + '/#bslip'; }
  window.BSLoadSlip = function(keys, gm, xl){ return builderData().then(function(BS){ loadSlip(BS, keys, gm, xl); }); };
  // ---- the card on /me/ ----
  function am(o){ o = +o; return isNaN(o) || !o ? '' : (o > 0 ? '+' + o : String(o)); }
  function usd(v){ v = Math.round(+v * 100) / 100; return v.toLocaleString('en-US', {minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2}); }
  function oddsOf(v){ var o = parseInt(String(v == null ? '' : v).replace(/[\u2212\u2013]/g, '-').replace(/[^0-9+-]/g, ''), 10); return isNaN(o) || Math.abs(o) < 100 ? null : o; }
  function stakeOf(v){ var n = parseFloat(String(v == null ? '' : v).replace(/[^0-9.]/g, '')); return n > 0 && n <= 1e6 ? Math.round(n * 100) / 100 : null; }
  function payTxt(o, st){ o = oddsOf(o); st = stakeOf(st); return o && st ? '$' + usd(st * dec(o)) : '–'; }
  // ---- a mixed / other-sport slip's record (the shape sport_slip.py keep() writes, which My BetSweep grades and Tailgate posts) ----
  function xList(){ try{ var a = JSON.parse(localStorage.getItem('bs_xslips') || '[]'); return Array.isArray(a) ? a : []; }catch(e){ return []; } }
  function xRec(x){ var r = {id: x.id, sp: x.sp, n: x.n, l: x.l, p: x.p, g: x.g, gk: x.gk, ko: x.ko || null}; if (x.o) r.o = x.o; if (x.fd) r.fd = x.fd; ['dk', 'hr', 'dkx', 'hrx'].forEach(function(k){ if (x[k] != null) r[k] = x[k]; });   /* 12/28: a post made from this record tails at all three books */ return r; }
  function nflRec(BS, l){ var L = l.leg || {}, k = l.key, g = L.g || '', G = (BS.games || []).filter(function(x){ return x.gid === g; })[0];
    return {id: 'nfl|' + k, sp: 'nfl', k: k, n: L.pl || String(k).split('|')[0], l: String(l.label || '').replace(L.pl || String(k).split('|')[0], '').trim(), p: L.p || null, g: g ? 'nfl|' + g : '', gk: g.replace('-', ' @ '), ko: G ? G.ko : null}; }
  function xKeyOf(l){ return l.sp === 'nfl' ? l.k : 'x|' + l.sp + '|' + l.id; }
  function xStore(e){ var r = {}; Object.keys(e).forEach(function(k){ if (k !== 'keys' && k !== 'xl' && k !== 'mixed') r[k] = e[k]; }); return r; }
  function sportsOf(L){ var t = []; L.forEach(function(l){ var s = l.sp === 'nfl' ? 'NFL' : XTAG[l.sp] || l.sp; if (t.indexOf(s) < 0) t.push(s); }); return t.join(' + '); }
  function setup(){
    var card = document.getElementById('import'); if (!card) return; var out = document.getElementById('impout'), inp = card.querySelector('input[type=file]');
    // 12/19: a visitor who already has saved slips knows the way - the card folds to one line (CARD_HTML)
    try { var hasS = (JSON.parse(localStorage.getItem('bs_xslips') || '[]') || []).length > 0;
      for (var ki = 0; !hasS && ki < localStorage.length; ki++){ var kk = localStorage.key(ki); if (/^bs_slips_w\d+$/.test(kk) && (JSON.parse(localStorage.getItem(kk) || '[]') || []).length) hasS = true; }
      if (hasS && card.classList.contains('impbar')) card.classList.add('small'); } catch (eS) {}
    // owner 11/22 2:09 AM ("batch import multiple slips to save multiple betslips all at once"): PEND is the queue of screenshots read
    // and not saved yet. Several pictures can be chosen at once, or added one after another (a phone pastes one picture at a time);
    // one picture looks and works as it always has, two or more get a block each and a single "Save N slips" button.
    var PEND = [], MAXB = 12, busy = false, DONE = {}, DONEBS = null;
    function say(h){ out.innerHTML = '<p class="st">' + h + '</p>'; }
    function note(h){ var n = out.querySelector('.impnote'); if (n) n.innerHTML = h; else say(h); }
    function board(){ var BS = null; PEND.forEach(function(x){ if (x.BS) BS = x.BS; }); return BS; }
    // one picture that never comes back must not jam the queue: 90 seconds, then it counts as unreadable and the next one is read
    function readT(f){ return new Promise(function(res, rej){ var over = 0, t = setTimeout(function(){ if (!over){ over = 1; rej(new Error('the reader took too long')); } }, 90000);
      window.BSImport.read(f, {x: 1}).then(function(r){ if (!over){ over = 1; clearTimeout(t); res(r); } }, function(e){ if (!over){ over = 1; clearTimeout(t); rej(e); } }); }); }
    var WAIT = [];   // pictures that arrive while others are being read wait their turn
    function go(files){ files = (files && typeof files.length === 'number' ? [].slice.call(files) : [files]).filter(Boolean); if (!files.length) return;
      if (busy){ WAIT = WAIT.concat(files); return; }
      sync(); var room = Math.max(0, MAXB - PEND.length), cut = files.length > room; files = files.slice(0, room);
      if (!files.length){ render('That is ' + MAXB + ' screenshots, the most that are read in one go. Save these, then add the rest.'); return; }
      busy = true; var i = 0, n = files.length;
      (function next(){
        if (i >= n){ busy = false; render(cut ? 'Only the first ' + MAXB + ' screenshots were read. Save these, then add the rest.' : ''); if (WAIT.length){ var w = WAIT; WAIT = []; go(w); } return; }
        say('Reading ' + (n > 1 ? 'slip ' + (i + 1) + ' of ' + n : 'your slip') + '… (the first time takes a few seconds to load the reader)');
        readT(files[i]).then(function(r){ PEND.push({R: r.R, BS: r.BS}); }, function(e){ PEND.push({err: String((e && e.message) || e || 'unknown')}); }).then(function(){ i++; next(); });
      })(); }
    function legRow(l, i, off){ return l.ok ? '<li><input type="checkbox"' + (off ? '' : ' checked') + ' data-i="' + i + '"><span>' + esc(l.label) + (l.odds ? ' <b>' + am(l.odds) + '</b>' : '') +
        '<small class="' + (l.unpriced ? 'warn' : 'ok') + '">' + (l.unpriced ? 'saved and graded - not on our board at this exact line, so no model price' : l.x ? 'matched to our ' + (XTAG[l.sp] || '') + ' board' : 'matched to this week\'s board') + '</small></span></li>'
      : '<li class="no"><span>✗ ' + esc(l.raw) + '<small>' + esc(l.why) + ' - not imported</small></span></li>'; }
    // what is typed and ticked survives a repaint (another screenshot arriving)
    function sync(){ out.querySelectorAll('.impb[data-n]').forEach(function(b){ var x = PEND[+b.dataset.n]; if (!x) return; var on = b.querySelector('.impon'); if (on) x.inc = on.checked;
      x.nm = b.querySelector('.impname').value; x.od = b.querySelector('.impodds').value; var st0 = b.querySelector('.impst'); if (st0) x.st = st0.value; var lk0 = b.querySelector('.implink'); x.lk = lk0 ? lk0.value : ''; x.un = {}; b.querySelectorAll('li input[type=checkbox]').forEach(function(c){ if (!c.checked) x.un[c.dataset.i] = 1; }); var d = b.querySelector('details'); x.open = !!(d && d.open); }); }
    function picked(b){ var x = PEND[+b.dataset.n], ls = []; b.querySelectorAll('li input[type=checkbox]').forEach(function(c){ if (c.checked) ls.push(x.R.legs[+c.dataset.i]); }); return ls; }
    function count(){ var sb = document.getElementById('impsaveall'); if (!sb) return; var n = 0; out.querySelectorAll('.impb[data-n]').forEach(function(b){ var on = b.querySelector('.impon'); if ((!on || on.checked) && picked(b).length) n++; });
      sb.textContent = 'Save ' + (n === 1 ? '1 slip' : n + ' slips'); sb.disabled = !n; }
    function render(msg){
      if (!PEND.length){ out.innerHTML = msg ? '<p class="st">' + msg + '</p>' : ''; return; }
      var many = PEND.length > 1, BS = board();
      if (!many){ var x0 = PEND[0], g0 = x0.R ? x0.R.legs.filter(function(l){ return l.ok; }) : [];   // one picture that came to nothing: the answers this card has always given
        if (x0.err){ PEND = []; say('Could not read that picture (' + esc(x0.err) + '). Try a full, uncropped screenshot of the slip.'); return; }
        if (!x0.R.legs.length){ PEND = []; say('No FanDuel legs found in that picture. Use a screenshot of the betslip or of the bet under My Bets, with the leg names showing.'); return; }
        if (!g0.length){ PEND = []; out.innerHTML = '<p class="st">Found 0 of ' + x0.R.legs.length + ' legs.</p><ul>' + x0.R.legs.map(function(l, i){ return legRow(l, i); }).join('') + '</ul><p class="st">None of these legs are on our boards, so there is nothing to save. Player props and game lines import for every sport we cover.</p>'; return; } }
      var have = []; try{ have = JSON.parse(localStorage.getItem('bs_slips_w' + (BS ? BS.week : 0)) || '[]') || []; }catch(e){ have = []; }
      var seen = {}; have.forEach(function(s){ if (s && s.keys) seen[s.keys.slice().sort().join('||')] = '"' + (s.name || 'a saved slip') + '", which is already saved'; });
      xList().forEach(function(s){ if (s && s.src === 'fanduel-screenshot' && s.legs) seen[s.legs.map(xKeyOf).sort().join('||')] = '"' + (s.name || 'a saved slip') + '", which is already saved'; });
      var h = '';
      PEND.forEach(function(x, n){
        var legs = x.R ? x.R.legs : [], good = legs.filter(function(l){ return l.ok; });
        if (x.err || !good.length){ h += '<div class="impb no"><b>Screenshot ' + (n + 1) + '</b><small>' + (x.err ? 'could not be read - try a full, uncropped screenshot of the slip' : !legs.length ? 'no FanDuel legs found in it' : 'none of its legs are markets BetSweep prices') + ' - not imported</small></div>'; return; }
        var sg = good.map(function(l){ return l.key; }).sort().join('||'), dup = seen[sg] || null; if (!dup) seen[sg] = 'screenshot ' + (n + 1);
        if (x.inc == null) x.inc = !dup;
        var odd = legs.length - good.length + good.filter(function(l){ return l.unpriced; }).length, dn = 'FanDuel ' + good.length + '-leg' + (x.R.odds ? ' ' + am(x.R.odds) : '');
        h += '<div class="impb' + (many ? '' : ' one') + '" data-n="' + n + '">' + (many ? '<label class="imph"><input type="checkbox" class="impon"' + (x.inc ? ' checked' : '') + '><b>Screenshot ' + (n + 1) + '</b></label>' : '') +
          '<p class="st">Found ' + good.length + ' of ' + legs.length + ' legs' + (x.R.odds ? ' · FanDuel ' + am(x.R.odds) : '') + '.' + (many ? '' : ' Untick anything that is wrong.') + '</p>' +
          (dup ? '<small class="warn dup">Same legs as ' + esc(dup) + (many ? ' - left out unless you tick it.' : '.') + '</small>' : '') +
          (many ? '<details' + (odd || x.open || (x.un && Object.keys(x.un).length) ? ' open' : '') + '><summary>Check the legs</summary>' : '') + '<ul>' + legs.map(function(l, i){ return legRow(l, i, x.un && x.un[i]); }).join('') + '</ul>' + (many ? '</details>' : '') +
          '<div class="row"><input type="text" class="impname"' + (many ? '' : ' id="impname"') + ' maxlength="60" aria-label="Slip name" value="' + esc(x.nm != null ? x.nm : dn) + '"></div>' +
          // 12/22: the slip's price, wager and what it pays, read off the screenshot; editing the price or wager redoes the payout
          '<div class="impm"><label><small>Price</small><input type="text" class="impodds"' + (many ? '' : ' id="impodds"') + ' inputmode="text" maxlength="9" aria-label="FanDuel odds" placeholder="+650" value="' + esc(x.od != null ? x.od : (x.R.odds ? am(x.R.odds) : '')) + '"></label>' +
          '<label><small>Wager</small><input type="text" class="impst"' + (many ? '' : ' id="impst"') + ' inputmode="decimal" maxlength="10" aria-label="Wager in dollars" placeholder="$10" value="' + esc(x.st != null ? x.st : (x.R.stake ? '$' + usd(x.R.stake) : '')) + '"></label>' +
          '<span class="imppay"><small>Pays</small><b>' + payTxt(x.od != null ? x.od : x.R.odds, x.st != null ? x.st : x.R.stake) + '</b></span></div>' +
          (x.R.boost ? '<small class="implh impbo">FanDuel\'s ' + (x.R.boost.pct ? x.R.boost.pct + '% ' : '') + 'profit boost makes it ' + am(x.R.boost.odds) + (x.R.boost.pay ? ', paying $' + usd(x.R.boost.pay) : '') + '. Saved at ' + am(x.R.odds) + ' so it grades at the slip\'s own price.</small>' : '') +
          '<div class="row"><input type="url" class="implink"' + (many ? '' : ' id="implink"') + ' inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" maxlength="200" aria-label="FanDuel share link (optional)" placeholder="FanDuel share link (optional)" value="' + esc(x.lk || '') + '"></div>' +
          '<small class="implh">Paste the link from the Share button on your FanDuel slip. If you post this slip to Tailgate, people open your exact slip on FanDuel.</small></div>'; });
      var full = PEND.length >= MAXB;
      h += '<p class="st impnote" aria-live="polite">' + (msg || '') + '</p><div class="row impact">' +
        (many ? '<button type="button" class="cta" id="impsaveall">Save slips</button>' : '<button type="button" class="cta" id="impsave">Save slip</button><button type="button" class="impsec" id="impload">Load into betslip</button>') +
        (full ? '' : '<button type="button" class="impsec" id="impmore">Add another screenshot</button>') + '<button type="button" class="impsec" id="impclear">Clear</button></div>' +
        '<p class="st impcount">' + PEND.length + ' of ' + MAXB + ' screenshots in this batch.' + (full ? ' That is the most in one go: save these, then add more.' : '') + '</p>';
      out.innerHTML = h; count(); }
    function saveAll(){
      var BS = board(); if (!BS) return; var W = BS.week, k = 'bs_slips_w' + W, all = []; try{ all = JSON.parse(localStorage.getItem(k) || '[]') || []; }catch(e){ all = []; }
      var t0 = Date.now(), saved = [], badLink = null;
      // owner 11/25 ("Make it so that people can add the fanduel link when they import a slip"): the link is optional; one that is typed
      // must be FanDuel's own share link, or nothing is saved and the note says which one to fix. Only its share code is kept.
      out.querySelectorAll('.impb[data-n]').forEach(function(b){ var on = b.querySelector('.impon'); if (on && !on.checked) return; var lk = b.querySelector('.implink'), lv = lk ? lk.value.trim() : '';
        if (lv && !fdCode(lv) && badLink == null) badLink = +b.dataset.n; });
      if (badLink != null){ note((out.querySelectorAll('.impb[data-n]').length > 1 ? 'Screenshot ' + (badLink + 1) + ': that' : 'That') + ' is not a FanDuel share link. It should look like sportsbook.fanduel.com/addToBetslip?shareCode=… - fix it or clear the box.'); return; }
      var xall = xList(), anyX = false;
      out.querySelectorAll('.impb[data-n]').forEach(function(b){ var on = b.querySelector('.impon'); if (on && !on.checked) return; var x = PEND[+b.dataset.n], tl = picked(b); if (!tl.length) return;
        var od = oddsOf(b.querySelector('.impodds').value) || x.R.odds || null, sv = b.querySelector('.impst'), stk = stakeOf(sv ? sv.value : '') || (sv && sv.value.trim() === '' ? null : x.R.stake) || null, py = od && stk ? Math.round(stk * dec(od) * 100) / 100 : null;
        var nm = (b.querySelector('.impname').value || 'FanDuel slip').trim().slice(0, 60), lk = b.querySelector('.implink'), sc = lk ? fdCode(lk.value) : null, e;
        if (tl.some(function(l){ return l.x; })){
          // 12/17: a slip with another sport's leg is one record in the mixed list (sport_slip.py keep(): bs_xslips), graded leg by leg on
          // this page from each sport's results; its NFL legs ride along by key with the week, as the sport pages save them
          e = {id: 'x' + (t0 + saved.length).toString(36), name: nm, odds: od, saved: t0, src: 'fanduel-screenshot', legs: tl.map(function(l){ return l.x ? xRec(l.x) : nflRec(BS, l); })};
          if (stk){ e.wager = stk; e.pay = py; } if (x.R.boost && od === x.R.odds) e.boost = x.R.boost; if (tl.some(function(l){ return !l.x; })) e.w = BS.week; e.keys = tl.filter(function(l){ return !l.x; }).map(function(l){ return l.key; }); e.xl = tl.filter(function(l){ return l.x; }).map(function(l){ return l.x; }); e.mixed = 1;
          if (sc){ e.sc = sc; e.fd = FDSHARE + sc; }
          xall.push(xStore(e)); anyX = true; }
        else { e = {id: 'fd' + (t0 + saved.length), name: nm, keys: tl.map(function(l){ return l.key; }), g: gmapOf(BS, tl), odds: od, stake: stk || undefined, pay: py || undefined, saved: t0, src: 'fanduel-screenshot'}; if (x.R.boost && od === x.R.odds) e.boost = x.R.boost;
          if (sc){ e.sc = sc; e.fd = FDSHARE + sc; }
          all.push(e); }
        saved.push(e); });
      if (!saved.length){ note('Nothing ticked - nothing saved.'); return; }
      try{ localStorage.setItem(k, JSON.stringify(all)); if (anyX) localStorage.setItem('bs_xslips', JSON.stringify(xall.slice(-200))); }catch(e){ note('Your browser would not let us save ' + (saved.length === 1 ? 'it' : 'them') + ' (private mode?).'); return; }
      PEND = []; DONE = {}; DONEBS = BS; saved.forEach(function(e){ DONE[e.id] = e; });
      var one = saved.length === 1;
      out.innerHTML = '<p class="st"><span class="ok">Saved ' + (one ? '"' + esc(saved[0].name) + '" with ' + saved[0].keys.length + ' legs' : saved.length + ' slips') + '.</span> ' + (one ? 'It is' : 'They are') + ' in your list below, graded after the games, and your slip alerts now watch ' + (one ? 'it' : 'them') + '.</p><ul class="impdone">' +
        saved.map(function(e){ var n = e.mixed ? e.legs.length : e.keys.length; return '<li><span><b>' + esc(e.name) + '</b><small>' + n + ' leg' + (n === 1 ? '' : 's') + (e.odds ? ' · ' + am(e.odds) : '') + ((e.wager || e.stake) ? ' · $' + usd(e.wager || e.stake) + (e.pay ? ' pays $' + usd(e.pay) : '') : '') + (e.mixed ? ' · ' + esc(sportsOf(e.legs)) : '') + '</small></span><span class="impdo"><button type="button" class="impsec" data-load="' + esc(e.id) + '">Load into betslip</button>' +
          (e.mixed ? '<a class="cta" href="/social/#postx=' + encodeURIComponent(e.id) + '">Post to Tailgate</a>' : '<button type="button" class="cta" data-psb data-w="' + W + '" data-id="' + esc(e.id) + '">Post to Tailgate</button>') + '</span></li>'; }).join('') + '</ul>';
      document.dispatchEvent(new CustomEvent('bs-account', {detail: {imported: true}})); }
    out.addEventListener('change', function(e){ if (e.target && e.target.type === 'checkbox') count(); });
    out.addEventListener('input', function(e){ var t = e.target, b = t && t.closest && t.closest('.impb'); if (!b || !t.matches('.impodds,.impst')) return;
      var p = b.querySelector('.imppay b'); if (p) p.textContent = payTxt(b.querySelector('.impodds').value, b.querySelector('.impst').value); });
    out.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('button'); if (!t) return;
      if (t.id === 'impmore'){ inp.click(); return; }
      if (t.id === 'impclear'){ PEND = []; out.innerHTML = ''; return; }
      if (t.id === 'impsave' || t.id === 'impsaveall'){ saveAll(); return; }
      if (t.id === 'impload'){ var b = out.querySelector('.impb[data-n]'), ls = b ? picked(b) : []; if (!ls.length){ note('Nothing ticked - nothing to load.'); return; } var BS = board(); loadSlip(BS, ls.filter(function(x){ return !x.x; }).map(function(x){ return x.key; }), gmapOf(BS, ls), ls.filter(function(x){ return x.x; }).map(function(x){ return x.x; })); return; }
      var d = t.getAttribute('data-load'); if (d && DONE[d] && DONEBS) loadSlip(DONEBS, DONE[d].keys, DONE[d].g, DONE[d].xl); });
    inp.addEventListener('change', function(){ var fs = [].slice.call(inp.files || []); inp.value = ''; go(fs); });
    // owner 11/1 "paste import doesn't look like it works": phones only paste into something editable, so the Paste button reads the clipboard
    // directly (Safari shows its own Paste bubble), and when the browser will not allow that it opens a box to long-press and paste into
    var pb = document.getElementById('imppbox'), pbtn = document.getElementById('imppaste');
    function fromImgEl(){ var ims = pb ? [].slice.call(pb.querySelectorAll('img')) : []; if (!ims.length) return false; var srcs = ims.map(function(im){ return im.getAttribute('src') || ''; }).filter(function(u){ return /^(data:|blob:)/.test(u); }); pb.innerHTML = 'Tap and hold here, then tap Paste.';
      if (!srcs.length) { say('That paste did not include the picture itself - save the screenshot and use Choose screenshots.'); return true; }
      Promise.all(srcs.map(function(u){ return fetch(u).then(function(r){ return r.blob(); }); })).then(function(bs){ pb.hidden = true; go(bs); }).catch(function(){ say('Could not read the pasted picture - use Choose screenshots.'); }); return true; }
    if (pb){ pb.addEventListener('input', function(){ setTimeout(fromImgEl, 50); }); pb.addEventListener('focus', function(){ if (!pb.querySelector('img')) pb.textContent = ''; }); }
    if (pbtn) pbtn.addEventListener('click', function(){
      function box(){ if (!pb) return; pb.hidden = false; pb.textContent = 'Tap and hold here, then tap Paste.'; pb.focus(); }
      if (!(navigator.clipboard && navigator.clipboard.read)) { box(); return; }
      navigator.clipboard.read().then(function(items){ var ps = []; for (var i = 0; i < items.length; i++){ var t = (items[i].types || []).filter(function(x){ return /^image\//.test(x); })[0]; if (t) ps.push(items[i].getType(t)); }
        if (ps.length) return Promise.all(ps).then(function(bs){ go(bs); });
        note('No picture on the clipboard - copy the screenshot first (open it, tap Share, Copy), then tap Paste.'); })
      .catch(function(){ box(); }); });
    document.addEventListener('paste', function(e){ var fs = [].slice.call((e.clipboardData || {}).items || []).filter(function(x){ return /^image\//.test(x.type); }).map(function(x){ return x.getAsFile(); }).filter(Boolean); if (fs.length){ e.preventDefault(); go(fs); } });
    function reveal(){ var c = card.closest('.card'); if (c) c.classList.remove('shut'); card.scrollIntoView({block: 'start'}); }
    document.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('[data-impgo]'); if (!t) return; e.preventDefault(); reveal(); inp.click(); });
    if (location.hash === '#import') setTimeout(reveal, 60);   // after the page has set which cards are folded
    window.addEventListener('hashchange', function(){ if (location.hash === '#import') reveal(); });
  }
  // owner 11/10 "Sweep my slip" (/sweep/): the same reader for another page - picture in, {R: parsed legs, BS: this week's board} out
  // 12/17: read(file, {x: 1}) also matches the other sports' legs (My BetSweep's import card); without it a reader gets NFL legs only,
  // as the pages that call it (Sweep my slip, Tailgate, Messages) price and post NFL legs only
  window.BSImport = {fdCode: fdCode, parse: parse, data: builderData, xdata: xData, gmap: gmapOf, read: function(file, opt){
    return Promise.all([builderData(), loadTess().then(function(T){ return prep(file).then(function(c){ return T.recognize(c, 'eng', {tessedit_pageseg_mode: '4'}); }); }), opt && opt.x ? xData() : null])
      .then(function(r){ return {R: parse(r[1].data.text || '', r[0], r[2]), BS: r[0]}; }); }};
  if (typeof document !== 'undefined') { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setup); else setup(); }
})();
