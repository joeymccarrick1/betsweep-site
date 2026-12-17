(function(){   // owner 12/14: the matchup board graphic, on the brand kit (matchupart.py)
  if (window.__muc) return; window.__muc = 1;
  var TL = {}, KA = null;
  function tlogo(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TL[t]){ TL[t] = new Image(); TL[t].src = '/s/nfl/' + t.toLowerCase() + '-l.webp'; }
    if (done && !TL[t].complete) TL[t].addEventListener('load', done); return TL[t]; }
  function kitLoad(done){ if (KA) return done(KA); var G = window.bsGfx; if (!G) return done({}); var src = {lockup: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png'}; if (G.V3 && G.V3.brush) src.brush = G.V3.brush; G.load(src, function(A){ KA = A; done(A); }); }
  /* d = {w: week, a / b: left (away) / right (home) codes, an / bn: their nicknames, pa / pb: projected points, win: the model's winner
     ('' under half a point), mg: margin, tot: model total, fs: FanDuel spread ("MIN -3.5" / "PICK"), ft: FanDuel total, k: kickoff,
     st: stadium, wx: forecast words, cf: confidence grade, sc: [[label, pct]...] (the card's order), bp: {o: price, n: legs, legs: [[name, sel, odds]...]} or null} */
  /* 12/17 (owner on the CASHED sample in the Matchup Boards look: "Can we make the aesthetic of all of our graphics like this?"): the board
     look (gfx.py v4) - this picture is the board's own scorecard. Midnight and his grain, his lockup, MATCHUP on his red brush, then the
     cream scorecard: kickoff and stadium on the strip, a stripe in the two teams' colours, both logos and wordmarks either side of the
     model's score in ink over a red brush line, tiles for the model against FanDuel's main line, and the four game scripts (the likeliest
     in green). Story size adds a second card: the best parlay, a ticket row per leg with its price. */
  var TW = {};
  function twm(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TW[t]){ TW[t] = new Image(); TW[t].src = '/s/wm/' + t.toLowerCase() + '.webp'; }
    if (done && !TW[t].complete){ TW[t].addEventListener('load', done); TW[t].addEventListener('error', done); } return TW[t]; }
  function draw(d, story, A){
    var G = window.bsGfx, T = G.T, F = G.F, W = 1080, H = story ? 1920 : 1350, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    var K = G.kit(x, G.hash('mu|' + d.a + d.b + '|' + d.w), W, H), rgba = G.rgba, INK = '#0D171E', DIM = '#5d584c', GO = '#17794A', key = function(t){ return ({LAR: 'LA', WSH: 'WAS'})[t] || t; };
    var bp = story && d.bp && d.bp.legs && d.bp.legs.length ? d.bp : null, fy = story ? H - 230 : 1196, CX = 54, CW = W - 108;
    var L = story ? {lk: [140, 380], eye: 212, hb: bp ? 436 : 500, hs: bp ? 150 : 180, top: bp ? 486 : 580} : {lk: [22, 300], eye: 92, hb: 268, hs: 150, top: 306};
    K.ground4(A); K.header(A.lockup, L.lk[0], L.lk[1], 48 + L.lk[1] / 2);
    if (d.w) K.caps4('Week ' + d.w, W - 64, L.eye, 28, T.red, 0.24, null, 'right');
    K.head4(A, 'Matchup', 56, L.hb, L.hs, W - 130);
    var th = story && !bp ? 330 : bp ? 244 : 286, ct = 64, tl = 96, sch = story && !bp ? 96 : bp ? 70 : 84, ch = 62 + th + ct + tl + 44 + 2 * sch + 12 + 22;
    var y0 = K.card4(A, CX, L.top, CW, ch, {left: [d.k, d.st].filter(Boolean).join(' \u00b7 '), right: d.wx || '', cols: [d.a, d.b].map(function(t){ return (G.TC || {})[key(t)]; }).filter(Boolean)});
    /* the teams either side of the model's score */
    var ty = y0 + th * 0.44, lh = th * 0.5;
    [[d.a, d.an, CX + 150], [d.b, d.bn, CX + CW - 150]].forEach(function(t){ var im = tlogo(t[0]), wm = twm(t[0]);
      if (im && im.complete && im.naturalWidth){ var bw = Math.min(220, lh * im.naturalWidth / im.naturalHeight), bh = bw * im.naturalHeight / im.naturalWidth; x.drawImage(im, t[2] - bw / 2, ty - bh / 2, bw, bh); }
      else { x.strokeStyle = rgba(INK, 0.5); x.lineWidth = 3; K.rrect(t[2] - 70, ty - 40, 140, 80, 8); x.stroke(); x.fillStyle = INK; x.font = '700 44px ' + F.cond; x.textAlign = 'center'; x.fillText(String(t[0]).toUpperCase(), t[2], ty + 16); }
      if (wm && wm.complete && wm.naturalWidth){ var ww = Math.min(210, 34 * wm.naturalWidth / wm.naturalHeight), wh = ww * wm.naturalHeight / wm.naturalWidth; x.drawImage(wm, t[2] - ww / 2, ty + lh / 2 + 34 - wh / 2, ww, wh); }
      else { var nm = String(t[1] || t[0]).toUpperCase(), ns = K.fit(nm, '700 SZpx ' + F.cond, 38, 260, 20); x.font = '700 ' + ns + 'px ' + F.cond; x.textAlign = 'center'; x.fillStyle = INK; x.fillText(nm, t[2], ty + lh / 2 + 46); } });
    x.textAlign = 'left'; K.caps4('Model projection', W / 2, y0 + 44, 20, DIM, 0.2, null, 'center');
    K.num4(Number(d.pa).toFixed(1) + '\u2013' + Number(d.pb).toFixed(1), W / 2, y0 + 50, th * 0.58, CW - 560);
    /* the call */
    var wl = (d.win ? d.win + ' BY ' + Number(d.mg).toFixed(1) : 'TOO CLOSE TO CALL'), cy0 = y0 + th;
    x.fillStyle = rgba(INK, 0.16); x.fillRect(CX + 26, cy0 - 2, CW - 52, 2);
    var ws = K.fit(wl + '     TOTAL ' + Number(d.tot).toFixed(1), 'italic 900 SZpx ' + F.head, 40, CW - 120, 22); x.font = 'italic 900 ' + ws + 'px ' + F.head; x.fillStyle = INK;
    var w1 = x.measureText(wl).width, t2 = 'TOTAL ' + Number(d.tot).toFixed(1), w2 = x.measureText(t2).width, gapw = ws * 1.2, sx = (W - (w1 + gapw + w2)) / 2;
    x.fillText(wl, sx, cy0 + ct * 0.66); x.fillStyle = DIM; x.fillText(t2, sx + w1 + gapw, cy0 + ct * 0.66);
    /* the model against FanDuel's main line */
    var msp = d.win ? d.win + ' -' + Number(d.mg).toFixed(1) : 'PICK', cells = [{k: 'Model spread', v: msp}, {k: 'FanDuel spread', v: d.fs || '\u2014'}, {k: 'Model total', v: Number(d.tot).toFixed(1)}, {k: 'FanDuel total', v: d.ft != null && d.ft !== '' ? String(d.ft) : '\u2014'}];
    if (d.cf) cells.push({k: 'Confidence', v: String(d.cf), c: T.win});
    K.tiles4(CX, cy0 + ct, CW, tl, cells);
    /* how the model sees it ending: the four scripts, two by two; the likeliest one in green */
    var gy = cy0 + ct + tl + 44, X = CX + 22, mw = CW - 44, cw = (mw - 14) / 2, top = 0;
    K.caps4('How the model sees it ending', W / 2, gy - 14, 20, DIM, 0.2, null, 'center');
    (d.sc || []).forEach(function(s){ top = Math.max(top, s[1]); });
    (d.sc || []).slice(0, 4).forEach(function(s, i){ var cx0 = X + (i % 2) * (cw + 14), cyy = gy + Math.floor(i / 2) * (sch + 12), best = s[1] === top;
      K.rrect(cx0 - 2, cyy - 2, cw + 4, sch + 4, 8); x.fillStyle = best ? GO : rgba(INK, 0.3); x.fill(); K.rrect(cx0, cyy, cw, sch, 6); x.fillStyle = best ? '#E4EFDD' : '#FFFCF4'; x.fill();
      var lb = String(s[0]).toUpperCase(), lz = K.fit(lb, '700 SZpx ' + F.cond, 28, cw - 150, 16, 0.05); x.font = '700 ' + lz + 'px ' + F.cond; x.fillStyle = INK; x.textAlign = 'left'; K.sdraw(lb, cx0 + 20, cyy + sch * 0.48, lz * 0.05);
      x.font = 'italic 900 46px ' + F.head; x.textAlign = 'right'; x.fillStyle = best ? GO : INK; x.fillText(Math.round(s[1]) + '%', cx0 + cw - 20, cyy + sch * 0.58); x.textAlign = 'left';
      var bx = cx0 + 20, bw2 = cw - 40, by = cyy + sch - 20; x.fillStyle = rgba(INK, 0.12); x.fillRect(bx, by, bw2, 7);
      x.fillStyle = best ? GO : '#7d8994'; x.fillRect(bx, by, Math.max(8, bw2 * Math.min(1, s[1] / 100)), 7); });
    K.cardEnd4();
    /* story: the card's best parlay, every leg, on its own card */
    if (bp){ var py = L.top + ch + 30, n = bp.legs.length, nc = n > 5 ? 2 : 1, nr = Math.ceil(n / nc), room = fy - 36 - py - 62 - 28, gap = 9, rh = Math.min(92, (room - gap * (nr - 1)) / nr), two = rh >= 70, lh4 = nr * (rh + gap) - gap, ph = 62 + 28 + lh4;
      var q0 = K.card4(A, CX, py, CW, ph, {left: ''});
      var ht = 'BEST PARLAY  \u00b7  ' + n + ' LEGS' + (bp.o ? '  \u00b7  \u2248 ' + bp.o : ''); x.font = 'italic 900 30px ' + F.head; x.fillStyle = T.cream; x.textAlign = 'left'; x.fillText(ht, CX + 24, py + 37);
      var rows = bp.legs.map(function(l){ return {name: l[0], sel: l[2] || '', small: l[2] && two && nc === 1 ? 'FanDuel' : '', mark: 'pick', sub: two ? l[1] : '', res: two ? '' : l[1]}; }), cw4 = (CW - 28 - (nc - 1) * 12) / nc;
      for (var ci = 0; ci < nc; ci++){ var part = rows.slice(ci * nr, (ci + 1) * nr); if (part.length) K.legs4(part, {x: CX + 14 + ci * (cw4 + 12), y: q0 + 14, w: cw4, h: part.length * (rh + gap) - gap}, {maxH: rh, slots: part.length}); }
      K.cardEnd4(); }
    K.footer3(A, d.w ? 'Week ' + d.w : '', fy, 'betsweep.co', story ? {wx: 64, ww: 340, ux: 620, fs: 56} : {wx: 64, ww: 300, ux: 620, fs: 50});
    K.rg(story ? H - 90 : H - 16, 'Model projection, not a guarantee');
    c.__says = {card: [CX, L.top, CW, ch], look: 'board'};
    return c; }
  window.bsMatchupArt = {draw: draw, load: function(d, done){ var n = 5, f = function(){ if (--n === 0) done(KA || {}); }; kitLoad(f); [d.a, d.b].forEach(function(t){ var im = tlogo(t); if (!im || im.complete) f(); else { im.addEventListener('load', f); im.addEventListener('error', f); }
      var wm = twm(t); if (!wm || wm.complete) f(); else { wm.addEventListener('load', f); wm.addEventListener('error', f); } }); }};
  function show(d){ var ov = document.createElement('div'); ov.className = 'swov'; document.body.appendChild(ov); var story = false;
    function render(){ var c = draw(d, story, KA || {}); ov.innerHTML = '<img alt="Matchup card"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="size">' + (story ? 'Feed size' : 'Story size (with best parlay)') + '</button><button type="button" data-a="close">Close</button></div>';
      ov.querySelector('img').src = c.toDataURL('image/png'); ov._c = c; }
    render(); window.bsMatchupArt.load(d, function(){ if (ov.parentNode) render(); });
    ov.addEventListener('click', function(ev){ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if (ev.target === ov || a === 'close'){ ov.remove(); return; }
      if (a === 'size'){ story = !story; render(); return; }
      if (a === 'share'){ ov._c.toBlob(function(b){ var fn = 'matchup-' + (d.a + '-' + d.b).toLowerCase() + (story ? '-story' : '') + '.png', file = new File([b], fn, {type: 'image/png'}),
          txt = d.a + ' @ ' + d.b + ': the model has ' + (d.win ? d.win + ' by ' + Number(d.mg).toFixed(1) : 'it too close to call') + ', total ' + Number(d.tot).toFixed(1) + '\nbetsweep.co';
        if (navigator.canShare && navigator.canShare({files: [file]})) navigator.share({files: [file], text: txt}).catch(function(){});
        else { var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); } }, 'image/png'); } }); }
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.mucard'); if (!b) return; ev.preventDefault(); ev.stopPropagation();
    var d; try { d = JSON.parse(b.getAttribute('data-m')); } catch (e) { return; } show(d); }, true);
})();