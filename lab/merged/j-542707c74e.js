(function(){   // owner 12/14: the matchup board graphic, on the brand kit (matchupart.py)
  if (window.__muc) return; window.__muc = 1;
  var TL = {}, KA = null;
  function tlogo(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TL[t]){ TL[t] = new Image(); TL[t].src = '/s/nfl/' + t.toLowerCase() + '-l.webp'; }
    if (done && !TL[t].complete) TL[t].addEventListener('load', done); return TL[t]; }
  function kitLoad(done){ if (KA) return done(KA); var G = window.bsGfx; if (!G) return done({}); G.load({lockup: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png'}, function(A){ KA = A; done(A); }); }
  /* d = {w: week, a / b: left (away) / right (home) codes, an / bn: their nicknames, pa / pb: projected points, win: the model's winner
     ('' under half a point), mg: margin, tot: model total, fs: FanDuel spread ("MIN -3.5" / "PICK"), ft: FanDuel total, k: kickoff,
     st: stadium, wx: forecast words, cf: confidence grade, sc: [[label, pct]...] (the card's order), bp: {o: price, n: legs, legs: [[name, sel, odds]...]} or null} */
  function draw(d, story, A){
    var G = window.bsGfx, T = G.T, F = G.F, W = 1080, H = story ? 1920 : 1350, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    var K = G.kit(x, G.hash('mu|' + d.a + d.b + '|' + d.w), W, H), rgba = G.rgba;
    K.backdrop(A.tex); K.torn(false); K.torn(true);
    var bp = story && d.bp && d.bp.legs && d.bp.legs.length ? d.bp : null, fy = H - (story ? 230 : 112);
    /* story: the parlay's room is what is left; with no parlay the blocks sit lower so the picture stays balanced */
    var off = story ? (bp ? 0 : 150) : 0, tight = !!bp;   /* tight: a story with a parlay packs the top so every leg gets a full row */
    K.header(A.lockup, story ? (tight ? 64 : 110 + off * 0.5) : 18, story ? (tight ? 420 : 480) : 360);
    var py = (story ? (tight ? 290 : 380) : 196) + off; K.brush(W / 2, py, story ? 640 : 560, story ? 118 : 100, -0.035);
    var hs = K.fit('MATCHUP', 'italic 800 SZpx ' + F.head, story ? 104 : 90, 520, 50); x.save(); x.translate(W / 2, py + hs * 0.36); x.rotate(-0.035); x.textAlign = 'center'; x.font = 'italic 800 ' + hs + 'px ' + F.head;
    x.fillStyle = 'rgba(0,0,0,.5)'; x.fillText('MATCHUP', 6, 7); x.fillStyle = T.cream; x.fillText('MATCHUP', 0, 0); x.restore();
    /* kickoff, stadium, forecast */
    var il = [d.k, d.st, d.wx].filter(Boolean).join('  ·  ').toUpperCase(), iy = py + (story ? 112 : 100);
    if (il){ var is = K.fit(il, '700 SZpx ' + F.cond, 30, W - 150, 18, 0.1); x.font = '700 ' + is + 'px ' + F.cond; x.fillStyle = T.slate; var iw = K.sw(il, is * 0.1); K.sdraw(il, (W - iw) / 2, iy, is * 0.1); }
    /* the teams either side of the model's score */
    var ty = iy + (story && !tight ? 190 : 170), lh = story && !tight ? 200 : 180;
    [[d.a, d.an, 190], [d.b, d.bn, W - 190]].forEach(function(t){ var im = tlogo(t[0]);
      if (im && im.complete && im.naturalWidth){ var bw = Math.min(250, lh * im.naturalWidth / im.naturalHeight), bh = bw * im.naturalHeight / im.naturalWidth; x.drawImage(im, t[2] - bw / 2, ty - bh / 2, bw, bh); }
      else K.badge(t[0], t[2], ty, lh * 0.8);
      var nm = String(t[1] || t[0]).toUpperCase(), ns = K.fit(nm, 'italic 800 SZpx ' + F.head, 44, 300, 24); x.font = 'italic 800 ' + ns + 'px ' + F.head; x.textAlign = 'center';
      x.fillStyle = T.cream; x.fillText(nm, t[2], ty + lh / 2 + 56);
      if (d.win === t[0]){ x.strokeStyle = T.red; x.lineWidth = 6; x.lineCap = 'round'; var hw = Math.min(150, x.measureText(nm).width / 2 + 10); x.beginPath(); x.moveTo(t[2] - hw, ty + lh / 2 + 76); x.quadraticCurveTo(t[2], ty + lh / 2 + 66, t[2] + hw, ty + lh / 2 + 72); x.stroke(); x.lineCap = 'butt'; } });
    var sc = Number(d.pa).toFixed(1) + '–' + Number(d.pb).toFixed(1), ss = K.fit(sc, 'italic 800 SZpx ' + F.head, story ? 112 : 104, 420, 50);
    x.font = 'italic 800 ' + ss + 'px ' + F.head; x.textAlign = 'center'; x.fillStyle = 'rgba(0,0,0,.45)'; x.fillText(sc, W / 2 + 5, ty + ss * 0.3 + 6); x.fillStyle = T.cream; x.fillText(sc, W / 2, ty + ss * 0.3);
    x.font = '700 22px ' + F.cond; x.fillStyle = T.slate; var pl = 'MODEL PROJECTION', pw = K.sw(pl, 3); K.sdraw(pl, (W - pw) / 2, ty - ss * 0.62, 3);
    var wl = (d.win ? d.win + ' BY ' + Number(d.mg).toFixed(1) : 'TOO CLOSE TO CALL') + '   ·   TOTAL ' + Number(d.tot).toFixed(1);
    var ws = K.fit(wl, '700 SZpx ' + F.cond, 34, 440, 20, 0.06); x.font = '700 ' + ws + 'px ' + F.cond; x.fillStyle = T.cream; var ww = K.sw(wl, ws * 0.06); K.sdraw(wl, (W - ww) / 2, ty + ss * 0.3 + 58, ws * 0.06);
    x.textAlign = 'left';
    /* the model against FanDuel's main line */
    var my = ty + lh / 2 + (story && !tight ? 120 : 112), mh = story && !tight ? 210 : 196, X = 80, mw = W - 160, c1 = X + 40, c2 = X + mw * 0.53, c3 = X + mw * 0.83;
    K.panel(X, my, mw, mh, 16);
    x.font = '700 22px ' + F.cond; x.fillStyle = T.slate; x.textAlign = 'center';
    x.fillText('MODEL', c2, my + 44); x.fillText('FANDUEL', c3, my + 44);
    x.textAlign = 'left'; x.fillText(d.cf ? 'CONFIDENCE ' + String(d.cf).toUpperCase() : '', c1, my + 44);
    var msp = d.win ? d.win + ' -' + Number(d.mg).toFixed(1) : 'PICK';
    [['SPREAD', msp, d.fs || '—'], ['TOTAL', Number(d.tot).toFixed(1), d.ft != null && d.ft !== '' ? String(d.ft) : '—']].forEach(function(r, i){ var ry = my + (story && !tight ? 110 : 104) + i * (story && !tight ? 66 : 62);
      x.font = 'italic 800 40px ' + F.head; x.fillStyle = T.cream; x.textAlign = 'left'; x.fillText(r[0], c1, ry);
      x.font = '700 42px ' + F.cond; x.textAlign = 'center'; x.fillText(r[1], c2, ry); x.fillText(r[2], c3, ry); x.textAlign = 'left';
      if (!i){ x.strokeStyle = rgba(T.cream, 0.16); x.lineWidth = 1.5; x.beginPath(); x.moveTo(c1, ry + 22); x.lineTo(X + mw - 40, ry + 22); x.stroke(); } });
    /* how the model sees it ending: the four scripts, two by two; the likeliest one's bar in red */
    var gy = my + mh + (story && !tight ? 64 : 56), cw = (mw - 18) / 2, ch = tight ? 84 : story ? 96 : 92, top = 0;
    x.font = '700 22px ' + F.cond; x.fillStyle = T.slate; var gl = 'HOW THE MODEL SEES IT ENDING', gw = K.sw(gl, 3); K.sdraw(gl, (W - gw) / 2, gy - 18, 3);
    (d.sc || []).forEach(function(s){ top = Math.max(top, s[1]); });
    (d.sc || []).slice(0, 4).forEach(function(s, i){ var cx0 = X + (i % 2) * (cw + 18), cy0 = gy + Math.floor(i / 2) * (ch + 16);
      K.panel(cx0, cy0, cw, ch, 14);
      var lb = String(s[0]).toUpperCase(), lz = K.fit(lb, '600 SZpx ' + F.cond, 30, cw - 150, 18, 0.05); x.font = '600 ' + lz + 'px ' + F.cond; x.fillStyle = T.cream; x.textAlign = 'left'; K.sdraw(lb, cx0 + 22, cy0 + ch * 0.5, lz * 0.05);
      x.font = 'italic 800 50px ' + F.head; x.textAlign = 'right'; x.fillStyle = s[1] === top ? T.red : T.cream; x.fillText(Math.round(s[1]) + '%', cx0 + cw - 22, cy0 + ch * 0.58); x.textAlign = 'left';
      var bx = cx0 + 22, bw2 = cw - 44, by = cy0 + ch - 22; x.fillStyle = rgba(T.cream, 0.12); K.rrect(bx, by, bw2, 8, 4); x.fill();
      x.fillStyle = s[1] === top ? T.red : T.slate; K.rrect(bx, by, Math.max(8, bw2 * Math.min(1, s[1] / 100)), 8, 4); x.fill(); });
    var gEnd = gy + 2 * ch + 16;
    /* story: the card's best parlay, every leg */
    if (bp){ var hy = gEnd + 66, ht = 'BEST PARLAY  ·  ' + bp.legs.length + ' LEGS' + (bp.o ? '  ·  ≈ ' + bp.o : '');
      x.font = 'italic 800 40px ' + F.head; x.fillStyle = T.cream; x.textAlign = 'center'; x.fillText(ht, W / 2, hy); x.textAlign = 'left';
      var ra = {x: X, y: hy + 26, w: mw, h: fy - 70 - (hy + 26)};
      K.rows(bp.legs.map(function(l){ return {name: l[0], sel: l[1], res: l[2] || '', vc: T.cream, mark: '', codes: [], imgs: []}; }), ra, {cols: bp.legs.length > 5 ? 2 : 1, maxH: 92, valMax: 40}); }
    K.footer(d.w ? 'Week ' + d.w : '', fy, 'betsweep.co');
    K.rg(story ? H - 90 : H - 16, 'Model projection, not a guarantee');
    return c; }
  window.bsMatchupArt = {draw: draw, load: function(d, done){ var n = 3, f = function(){ if (--n === 0) done(KA || {}); }; kitLoad(f); [d.a, d.b].forEach(function(t){ var im = tlogo(t); if (!im || im.complete) f(); else { im.addEventListener('load', f); im.addEventListener('error', f); } }); }};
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