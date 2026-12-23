(function(){
  if(window.bsSharePic) return;
  var G = window.bsGfx, T = G.T, F = G.F, W = 1080, INK = T.midnight, GO = '#17794A', MUTE = '#5b6670';
  function fmt(v){ return (Math.round(+v * 10) / 10).toString(); }
  function am(o){ o = Math.round(+o); return isNaN(o) || !o ? '' : (o > 0 ? '+' : '\u2212') + Math.abs(o); }
  function wrap(x, t, font, maxW, maxLines){ x.font = font; var ws = String(t || '').split(/\s+/).filter(Boolean), out = [], cur = '';
    ws.forEach(function(w){ var tr = cur ? cur + ' ' + w : w; if(x.measureText(tr).width <= maxW || !cur) cur = tr; else { out.push(cur); cur = w; } }); if(cur) out.push(cur);
    if(maxLines && out.length > maxLines){ out = out.slice(0, maxLines); var l = out[maxLines - 1]; while(l.length > 1 && x.measureText(l + '\u2026').width > maxW) l = l.slice(0, -1); out[maxLines - 1] = l + '\u2026'; }
    return out; }
  function top(x, K, A, eyebrow, head, tag, H){ K.ground4(A); K.header3(A, 22, 330, 48 + 165); if(tag) K.caps4(tag, W - 64, 96, 30, T.red, 0.24, null, 'right');
    K.caps4(eyebrow, 60, 218, 26, T.slate, 0.24); K.head4(A, head, 56, 326, 150, W - 120); }
  function foot(x, K, A, tag, site, note, H){ if(note){ x.font = '600 19px ' + F.cond; x.fillStyle = T.slate; x.textAlign = 'center'; var ls = wrap(x, note, '600 19px ' + F.cond, W - 160, 2); ls.forEach(function(l, i){ x.fillText(l, W / 2, H - 196 - (ls.length - 1 - i) * 26); }); x.textAlign = 'left'; }
    K.footer3(A, tag, H - 154, site, {wx: 64, ww: 300, ux: 520, fs: site.length > 22 ? 40 : 50}); K.rg3(H - 20, 14); }
  /* bars against a line on the cream card: games = [[week, opponent, value]] oldest first */
  function bars(x, K, games, ln, X, Y, w, h, td, dated){
    var n = games.length, vals = games.map(function(g){ return g[2] == null ? 0 : +g[2]; }), mx = Math.max.apply(null, vals.concat([ln != null ? ln * 1.2 : 1, 1])), lab = n > 8 ? 20 : 24, botH = lab * 2 + 16, topH = 44, ph = h - botH - topH;
    var slot = (w - 90) / n, bw = Math.min(110, slot * 0.68), hits = 0;
    if(ln != null){ var ly = Y + topH + ph - ph * ln / mx; x.save(); x.strokeStyle = T.red; x.lineWidth = 4; x.setLineDash([14, 10]); x.beginPath(); x.moveTo(X, ly); x.lineTo(X + w - 86, ly); x.stroke(); x.restore();
      x.textAlign = 'right'; x.fillStyle = T.red; x.font = 'italic 900 28px ' + F.head; x.fillText(td && ln === 1 ? 'TD' : fmt(ln) + '+', X + w, ly + 10); }
    games.forEach(function(g, j){ var v = g[2] == null ? null : +g[2], bh = v == null ? 0 : Math.max(6, ph * v / mx), cx = X + slot * j + slot / 2, by = Y + topH + ph - bh, hit = v != null && ln != null && v >= ln; if(hit) hits++;
      x.fillStyle = hit ? GO : '#AEB4B4'; K.rrect(cx - bw / 2, by, bw, bh + 0.01, Math.min(10, bw / 5)); x.fill(); x.fillRect(cx - bw / 2, by + bh - Math.min(10, bh / 2), bw, Math.min(10, bh / 2));
      x.textAlign = 'center'; x.font = 'italic 900 ' + (n > 8 ? 28 : 36) + 'px ' + F.head; x.lineJoin = 'round'; x.strokeStyle = '#F6F0E2'; x.lineWidth = 9; x.strokeText(v == null ? '\u2013' : fmt(v), cx, by - 9);   /* a paper edge, so the line never runs through a number */
      x.fillStyle = INK; x.fillText(v == null ? '\u2013' : fmt(v), cx, by - 9);
      x.fillStyle = MUTE; x.font = '700 ' + lab + 'px ' + F.cond; x.fillText((dated ? '' : 'W') + g[0], cx, Y + h - lab - 8); x.fillText(String(g[1] || ''), cx, Y + h - 6); });
    x.fillStyle = INK; x.fillRect(X, Y + topH + ph, w - 80, 3);
    x.textAlign = 'left'; return hits; }
  function stripe(tm){ var c = (G.TC || {})[String(tm || '').toUpperCase()]; return c ? [c] : null; }
  function vsLine(o){ return [o.tm, o.opp ? 'vs ' + o.opp : ''].filter(Boolean).join(' '); }

  /* one player, one stat: o = {pl, stat ('receiving yards'), tm, opp, week, pj, ln, td, price, chance (0-1), games, season: [values], site}.
     Other sports (sport_deck.py): tag ('NBA') in place of the week, dated: true (a game is a date, not a week), seasonHit: [hits, games], big: 'Our chance' when the tile's number is a chance */
  function projection(o, A){
    var H = 1350, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), K = G.kit(x, G.hash('pj|' + o.pl + '|' + o.stat + '|' + o.week), W, H);
    var games = (o.games || []).slice(-5), td = !!o.td, ln = o.ln == null ? null : +o.ln, tag = o.tag || (o.week ? 'Week ' + o.week : '');
    top(x, K, A, 'Player projection', o.pl, tag, H);
    var CX = 54, CW = W - 108, cy = 400, ph = 200, tl = 96, chH = games.length ? 290 : 0, ch = 62 + ph + tl + (chH ? 50 + chH + 18 : 0);
    var y0 = K.card4(A, CX, cy, CW, ch, {left: [o.stat, vsLine(o)].filter(Boolean).join(' \u00b7 '), right: o.big || 'Our number', cols: stripe(o.tm)});
    K.num4(String(o.pj), W / 2, y0, ph, CW - 160);
    var hits = 0, sea = (o.season || []).filter(function(v){ return v != null; }), sh = ln != null ? sea.filter(function(v){ return v >= ln; }).length : 0;
    var tiles = [ln != null ? {k: 'The line', v: td && ln === 1 ? 'Anytime TD' : fmt(ln) + '+'} : null, am(o.price) ? {k: 'FanDuel', v: am(o.price)} : null, o.chance && o.big !== 'Our chance' ? {k: 'Model chance', v: Math.round(o.chance * 100) + '%', c: T.win} : null,
                 o.seasonHit ? {k: 'This season', v: o.seasonHit[0] + ' of ' + o.seasonHit[1]} : ln != null && sea.length ? {k: 'This season', v: sh + ' of ' + sea.length} : null].filter(Boolean);
    if(tiles.length) K.tiles4(CX, y0 + ph, CW, tl, tiles);
    if(chH){ var by = y0 + ph + tl + 50; K.caps4('His last ' + games.length + (games.length === 1 ? ' game' : ' games'), CX + 30, by - 14, 22, MUTE, 0.2); hits = bars(x, K, games, ln, CX + 30, by, CW - 60, chH, td, o.dated); }
    K.cardEnd4();
    foot(x, K, A, tag, o.site || 'betsweep.co/boards', (o.big === 'Our chance' ? 'Our chance is the BetSweep model\u2019s estimate.' : 'Our number is the BetSweep model\u2019s projection.') + ' Past games are what happened, not a promise.', H);
    c.__says = {kind: 'projection', head: o.pl, strip: [o.stat, vsLine(o)].filter(Boolean).join(' \u00b7 '), big: String(o.pj), tiles: tiles.map(function(t){ return t.k + ': ' + t.v; }), bars: games.length, hits: hits, site: o.site || 'betsweep.co/boards', card: [CX, cy, CW, ch]};
    c.__shows = o.pl + '\u2019s projection, the line, the FanDuel price and his last games'; return c; }

  /* a research chart: o = {pl, stat, tm, opp, week, ln, td, label ('as a favorite'), games (every game in the split), seasonAvg, site} */
  function chart(o, A){
    var H = 1350, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), K = G.kit(x, G.hash('rc|' + o.pl + '|' + o.stat + '|' + o.label), W, H);
    var all = (o.games || []).filter(function(g){ return g[2] != null; }), games = all.slice(-10), td = !!o.td, ln = o.ln == null ? null : +o.ln, tag = o.tag || (o.week ? 'Week ' + o.week : ''), n = all.length;
    var vs = all.map(function(g){ return +g[2]; }), over = ln != null ? vs.filter(function(v){ return v >= ln; }).length : null, avg = n ? vs.reduce(function(a, b){ return a + b; }, 0) / n : 0, r2 = function(v){ return (Math.round(v * (td ? 100 : 10)) / (td ? 100 : 10)).toString(); };
    top(x, K, A, 'Research chart', o.pl, tag, H);
    var CX = 54, CW = W - 108, cy = 400, ph = 190, tl = 96, chH = 300, ch = 62 + ph + tl + 50 + chH + 18;
    var y0 = K.card4(A, CX, cy, CW, ch, {left: o.stat + ' ' + o.label, right: n + (n === 1 ? ' game' : ' games'), cols: stripe(o.tm)});
    var big = over != null ? over + ' of ' + n : r2(avg); K.num4(big, W / 2, y0, ph, CW - 160);
    var tiles = [over != null ? {k: td && ln === 1 ? 'Games with a TD' : 'Over the line', v: td && ln === 1 ? over + ' of ' + n : fmt(ln) + '+'} : null, {k: td ? 'TDs a game' : 'Average in these', v: r2(avg)}, o.seasonAvg != null ? {k: 'Season average', v: r2(o.seasonAvg)} : null, {k: 'Sample', v: n + (n === 1 ? ' game' : ' games')}].filter(Boolean);
    K.tiles4(CX, y0 + ph, CW, tl, tiles);
    var by = y0 + ph + tl + 50; K.caps4(games.length < (o.of || n) ? 'The latest ' + games.length + ' of ' + (o.of || n) : 'Every game in the split', CX + 30, by - 14, 22, MUTE, 0.2); var hits = bars(x, K, games, ln, CX + 30, by, CW - 60, chH, td, o.dated);
    K.cardEnd4();
    foot(x, K, A, tag, o.site || 'betsweep.co/boards', 'A split is context, not a pick: ' + n + (n === 1 ? ' game is' : ' games are') + ' a small sample and small samples swing.', H);
    c.__says = {kind: 'chart', head: o.pl, strip: [o.stat + ' ' + o.label, n + ' games'], big: big, tiles: tiles.map(function(t){ return t.k + ': ' + t.v; }), bars: games.length, hits: hits, n: n, site: o.site || 'betsweep.co/boards', card: [CX, cy, CW, ch]};
    c.__shows = o.pl + '\u2019s ' + n + ' games ' + o.label + ', with the count of games'; return c; }

  /* the weekly Report Card: o = {week, rows: [{k: 'Closest call', v: main words, s: small words}], site}. Every row, in order; it grows taller with more. */
  function report(o, A){
    var rows = (o.rows || []).filter(function(r){ return r && r.v; }), CX = 54, CW = W - 108, kx = CX + 30, vx = CX + 300, vw = CW - 300 - 34, tag = o.week ? 'Week ' + o.week : '';
    var m = document.createElement('canvas').getContext('2d'), VF = '700 31px ' + F.cond, SF = '600 23px ' + F.cond, lay = [], hsum = 0, last = '';
    rows.forEach(function(r){ var k = r.k || '', vl = wrap(m, r.v, VF, vw, 3), sl = r.s ? wrap(m, r.s, SF, vw, 3) : [], h = 26 + vl.length * 37 + (sl.length ? 4 + sl.length * 29 : 0) + 20; lay.push({k: k, vl: vl, sl: sl, h: h}); hsum += h; });
    var cy = 400, ch = 62 + 14 + hsum + 10, H = Math.max(1350, cy + ch + 270), c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), K = G.kit(x, G.hash('rpt|' + o.week + '|' + rows.length), W, H);
    top(x, K, A, 'How the model did', 'Report Card', tag, H);
    var y = K.card4(A, CX, cy, CW, ch, {left: 'What it got right and what it got wrong', right: rows.length + ' lines'}) + 14;
    lay.forEach(function(r, i){ if(i){ x.fillStyle = 'rgba(13,23,30,.16)'; x.fillRect(CX + 24, y, CW - 48, 2); }
      var ty = y + 26 + 28; if(r.k){ var kl = wrap(x, r.k.toUpperCase(), '700 21px ' + F.cond, 185, 2); kl.forEach(function(l, j){ K.caps4(l, kx, ty - 4 + j * 26, 21, MUTE, 0.12); }); }
      x.textAlign = 'left'; x.fillStyle = INK; x.font = VF; r.vl.forEach(function(l, j){ x.fillText(l, vx, ty + j * 37); });
      x.fillStyle = MUTE; x.font = SF; r.sl.forEach(function(l, j){ x.fillText(l, vx, ty + (r.vl.length - 1) * 37 + 34 + j * 29); });
      y += r.h; });
    K.cardEnd4();
    var site = o.site || ('betsweep.co/receipts' + (o.week ? '/week' + o.week : ''));
    foot(x, K, A, tag, site, 'Every line comes from numbers frozen before kickoff and graded from the box score.', H);
    c.__says = {kind: 'report', head: 'Report Card', rows: lay.map(function(r){ return [r.k, r.vl.join(' '), r.sl.join(' ')]; }), n: rows.length, site: site, card: [CX, cy, CW, ch], H: H};
    c.__shows = 'the Week ' + (o.week || '') + ' Report Card, every line of it'; return c; }
  window.bsSharePic = {projection: projection, chart: chart, report: report};
})();