(function(){   // owner 11/10: Sweep says share cards - drawn in the browser, square (feed) or story size, shared as an image
  if (window.__swc) return; window.__swc = 1;
  /* owner 11/27: both teams' logos in the card's top right corner. They load when a card is first opened; a card drawn before they
     arrive is drawn again when they do. A game id that is not two NFL teams gets none. */
  var TL = {};
  function tlogo(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TL[t]){ TL[t] = new Image(); TL[t].src = '/s/nfl/' + t.toLowerCase() + '-l.webp'; }
    if (done && !(TL[t].complete)) TL[t].addEventListener('load', done); return TL[t]; }   // owner 11/10: the real wordmark on the card (cream letters, red sweep), not the word set in red type
  function wrap(ctx, text, maxW){ var w = String(text).split(/\s+/), lines = [], cur = ''; w.forEach(function(x){ var t = cur ? cur + ' ' + x : x; if (ctx.measureText(t).width > maxW && cur){ lines.push(cur); cur = x; } else cur = t; }); if (cur) lines.push(cur); return lines; }
  /* 12/14 (owner: every graphic on the brand kit, "All existing, in order"): drawn with gfx.py's kit in the CASHED picture's look -
     the owner's lockup, SWEEP SAYS on the red brush plate, the game with both teams' logos, the take, the leg that backs it in a
     red-outlined card with its price, the week tab and betsweep.co, the 21+ line */
  var KA = null;
  function kitLoad(done){ if (KA) return done(KA); var G = window.bsGfx; if (!G) return done({}); var src = {lockupOld: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png'}; for (var k in (G.V3 || {})) src[k] = G.V3[k]; G.load(src, function(A){ KA = A; done(A); }); }
  /* 12/15 (owner: "use these and try to get closer to what these are doing", his plate, brush and corners - gfx v3): the analyst's
     notebook. His plate, the lockup, SWEEP SAYS on his red brush, both teams' logos, the game and week, the take written on a ruled
     notebook page under a big red quote mark with every number marked in red, signed "- Sweep", the leg that backs it on a paper
     strip with its price, WEEK on the brush and betsweep.co, the 21+ line. */
  function draw(d, story){
    var G = window.bsGfx, T = G.T, F = G.F, A = KA || {}, W = 1080, H = story ? 1920 : 1080, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    var K = G.kit(x, G.hash('sw|' + d.g + '|' + d.t), W, H), L = story ? {lk: [130, 440], br: [130, 300, 820, 210], ts: 140, lg: [580, 120], gl: [700, 28], nb: 740, leg: 140, fy: 1620, rg: 1880, ff: {wx: 168, ww: 340, ux: 560, fs: 56}}
                                                                      : {lk: [14, 300], br: [190, 92, 700, 175], ts: 104, lg: [296, 84], gl: [372, 22], nb: 400, leg: 100, fy: 924, rg: 1052, ff: {wx: 168, ww: 280, ux: 540, fs: 46}};
    K.plate3(A);
    K.header3(A, L.lk[0], L.lk[1]);
    K.brush3(A, L.br[0], L.br[1], L.br[2], L.br[3], -0.04);
    var ts = K.title3('Sweep Says', W / 2, L.br[1] + L.br[3] / 2 + L.ts * 0.34, L.ts, L.br[2] - 120, -0.04);
    /* the game: both teams' logos either side of an @ */
    var tm = (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2), ly = L.lg[0], lz = L.lg[1];
    x.font = 'italic 800 ' + Math.round(lz * 0.5) + 'px ' + F.head; x.fillStyle = 'rgba(241,232,215,.72)'; x.textAlign = 'center'; x.fillText(tm.length === 2 ? '@' : '', W / 2, ly + lz * 0.18);
    tm.forEach(function(t, i){ var im = tlogo(t); if (!im || !im.complete || !im.naturalWidth) return; var bw = Math.min(lz * 1.4, lz * im.naturalWidth / im.naturalHeight), bh = bw * im.naturalHeight / im.naturalWidth, cx = i ? W / 2 + 60 + bw / 2 : W / 2 - 60 - bw / 2;
      x.save(); x.shadowColor = 'rgba(0,0,0,.6)'; x.shadowBlur = 16; x.shadowOffsetY = 10; x.drawImage(im, cx - bw / 2, ly - bh / 2, bw, bh); x.restore(); });
    K.track3(String(d.g || '') + (d.w ? '  ·  Week ' + d.w : ''), W / 2, L.gl[0], L.gl[1], 0.24, T.slate);
    /* the notebook page */
    var legH = d.l ? L.leg : 0, nx = 70, ny = L.nb, nw = W - 140, nh = L.fy - 40 - ny - (legH ? legH + 30 : 0);
    x.save(); x.translate(nx + nw / 2, ny + nh / 2); x.rotate(0.012); x.translate(-nw / 2, -nh / 2);
    x.shadowColor = 'rgba(0,0,0,.6)'; x.shadowBlur = 50; x.shadowOffsetY = 26; x.fillStyle = '#F2EADA'; x.fillRect(0, 0, nw, nh); x.shadowColor = 'transparent'; x.shadowBlur = 0; x.shadowOffsetY = 0;
    if (A.grain){ x.save(); x.beginPath(); x.rect(0, 0, nw, nh); x.clip(); x.globalCompositeOperation = 'multiply'; x.globalAlpha = 0.3; for (var gy = 0; gy < nh; gy += 440) for (var gx = 0; gx < nw; gx += 720) x.drawImage(A.grain, gx, gy, 720, 440); x.restore(); }
    /* the take: as big as the page allows; every number marked */
    var tx = 130, tw = nw - tx - 52, fs = story ? 72 : 58, lines, lh, words = String(d.t || '').split(/\s+/);
    function isNum(wd){ return /\d/.test(wd); }
    function lay(){ lines = [[]]; var cur = 0; words.forEach(function(wd){ x.font = (isNum(wd) ? '700 ' : '600 ') + fs + 'px ' + F.cond; var ww = x.measureText(wd).width, sp = fs * 0.26;
      if (cur && cur + sp + ww > tw){ lines.push([]); cur = 0; } lines[lines.length - 1].push([wd, ww]); cur += (cur ? sp : 0) + ww; }); lh = Math.round(fs * 1.3); }
    for (;;){ lay(); if ((lines.length + 1) * lh + fs * 1.6 <= nh - 40 || fs <= 26) break; fs -= 2; }
    var top = Math.max(lh * 0.9, (nh - (lines.length + 1) * lh) / 2 + lh * 0.4);
    x.strokeStyle = 'rgba(70,110,150,.22)'; x.lineWidth = 2; for (var ry = top + lh * 0.25; ry < nh - 8; ry += lh){ x.beginPath(); x.moveTo(0, ry); x.lineTo(nw, ry); x.stroke(); }
    x.fillStyle = 'rgba(227,41,32,.55)'; x.fillRect(96, 0, 2, nh);
    [70, nh / 2 - 15, nh - 100].forEach(function(hy){ x.fillStyle = '#0b1217'; x.beginPath(); x.arc(45, hy + 15, 15, 0, 7); x.fill(); });
    x.fillStyle = T.red; x.font = 'italic 900 ' + Math.round(fs * 3.6) + 'px ' + F.head; x.textAlign = 'left'; x.fillText('“', 108, Math.round(fs * 2.4));
    var y = top; lines.forEach(function(ln){ var px = tx; ln.forEach(function(it){ var wd = it[0], ww = it[1];
      if (isNum(wd)){ x.font = '700 ' + fs + 'px ' + F.cond; var core = wd.replace(/[,.;:!?)]+$/, ''), cw = x.measureText(core).width; x.fillStyle = 'rgba(227,41,32,.32)'; x.fillRect(px - 3, y - fs * 0.3, cw + 6, fs * 0.38); } else x.font = '600 ' + fs + 'px ' + F.cond;
      x.fillStyle = '#1c2329'; x.fillText(wd, px, y); px += ww + fs * 0.26; }); y += lh; });
    x.fillStyle = '#B81D16'; x.font = 'italic 800 ' + Math.round(fs * 0.9) + 'px ' + F.head; x.textAlign = 'right'; x.fillText('— Sweep', nw - 50, Math.min(nh - 26, y + fs * 0.2)); x.textAlign = 'left';
    x.restore();
    /* the leg that backs it */
    if (legH){ var sy = L.fy - 40 - legH; K.paper3(A, 70, sy, W - 140, legH, -0.004);
      x.fillStyle = T.red; x.save(); x.translate(160, sy + legH / 2); x.transform(1, 0, -0.25, 1, 0, 0); x.fillRect(-3, -legH * 0.26, 6, legH * 0.52); x.restore();
      var nf = story ? 46 : 36, of = nf, ow = 0; if (d.o){ x.font = 'italic 900 ' + of + 'px ' + F.head; ow = x.measureText(d.o).width; x.fillStyle = '#C8231B'; x.textAlign = 'right'; x.fillText(d.o, W - 110, sy + legH / 2 + of * 0.36); x.textAlign = 'left'; }
      nf = K.fit(String(d.l).toUpperCase(), 'italic 900 SZpx ' + F.head, nf, W - 140 - 110 - ow - 120, 18); x.font = 'italic 900 ' + nf + 'px ' + F.head; x.fillStyle = '#15191d'; x.fillText(String(d.l).toUpperCase(), 190, sy + legH / 2 + nf * 0.05);
      x.font = 'italic 600 ' + Math.round(nf * 0.42) + 'px ' + F.head; x.fillStyle = '#2a2f34'; K.sdraw('THE LEG THAT BACKS IT', 190, sy + legH / 2 + nf * 0.62, nf * 0.06); }
    K.footer3(A, d.w ? 'Week ' + d.w : '', L.fy, 'betsweep.co/boards', L.ff);
    K.rg3(L.rg, story ? 16 : 13);
    return c; }
  function show(d){ var ov = document.createElement('div'); ov.className = 'swov'; document.body.appendChild(ov); var story = false;
    function render(){ var c = draw(d, story); ov.innerHTML = '<img alt="Sweep says card"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="size">' + (story ? 'Square (feed)' : 'Story size') + '</button>' + (d.u ? '<a href="' + d.u + '" target="_blank" rel="noopener">Bet the leg on FanDuel</a>' : '') + '<button type="button" data-a="close">Close</button></div>';
      ov.querySelector('img').src = c.toDataURL('image/png'); ov._c = c; }
    render(); kitLoad(function(){ if (ov.parentNode) render(); });
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).forEach(function(t){ tlogo(t, function(){ if (ov.parentNode) render(); }); });
    ov.addEventListener('click', function(ev){ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if (ev.target === ov || a === 'close'){ ov.remove(); return; }
      if (a === 'size'){ story = !story; render(); return; }
      if (a === 'share'){ ov._c.toBlob(function(b){ var fn = 'sweep-says-' + String(d.g).replace(/\W+/g, '-').toLowerCase() + (story ? '-story' : '') + '.png', file = new File([b], fn, {type: 'image/png'}), txt = 'Sweep says: ' + d.t + (d.l ? '\nThe leg: ' + d.l + ' ' + d.o : '') + '\nbetsweep.co';
        if (navigator.canShare && navigator.canShare({files: [file]})) navigator.share({files: [file], text: txt}).catch(function(){});
        else { var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); } }, 'image/png'); } }); }
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.swcard'); if (!b) return; ev.preventDefault(); ev.stopPropagation();
    show({g: b.getAttribute('data-g'), t: b.getAttribute('data-t'), l: b.getAttribute('data-l'), o: b.getAttribute('data-o'), u: b.getAttribute('data-u'), w: b.getAttribute('data-w')}); }, true);
})();