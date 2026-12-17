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
  /* 12/17 (owner on the CASHED sample in the Matchup Boards look: "Can we make the aesthetic of all of our graphics like this?"): the board
     look (gfx.py v4). Midnight and his grain, his lockup, SWEEP SAYS on his red brush, then the game's scorecard: a strip with the game
     and week, a stripe in the two teams' colours, both logos and wordmarks either side of an @, the take in ink under a red quote mark
     with every number underlined, signed "- Sweep", and the leg that backs it as a ticket row with its price and the boards' ink +. */
  var TW = {};
  function twm(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TW[t]){ TW[t] = new Image(); TW[t].src = '/s/wm/' + t.toLowerCase() + '.webp'; }
    if (done && !(TW[t].complete)) TW[t].addEventListener('load', done); return TW[t]; }
  function draw(d, story){
    var G = window.bsGfx, T = G.T, F = G.F, A = KA || {}, W = 1080, H = story ? 1920 : 1080, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), INK = '#0D171E';
    var K = G.kit(x, G.hash('sw|' + d.g + '|' + d.t), W, H), L = story ? {lk: [150, 380], eye: [222, 30], hb: 480, hs: 170, top: 550, th: 210, leg: 110, fy: 1690, rg: 1880, ff: {wx: 64, ww: 340, ux: 560, fs: 56}}
                                                                      : {lk: [18, 270], eye: [84, 26], hb: 232, hs: 112, top: 272, th: 128, leg: 84, fy: 940, rg: 1056, ff: {wx: 64, ww: 270, ux: 540, fs: 44}};
    var tm = (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2), key = function(t){ return ({LAR: 'LA', WSH: 'WAS'})[t] || t; };
    K.ground4(A); K.header3(A, L.lk[0], L.lk[1], 48 + L.lk[1] / 2);
    if (d.w) K.caps4('Week ' + d.w, W - 64, L.eye[0], L.eye[1], T.red, 0.24, null, 'right');
    K.head4(A, 'Sweep Says', 56, L.hb, L.hs, W - 130);
    var CX = 54, CW = W - 108, ch = L.fy - 34 - L.top, cols = tm.map(function(t){ return (G.TC || {})[key(t)]; }).filter(Boolean);
    var y0 = K.card4(A, CX, L.top, CW, ch, {left: String(d.g || ''), right: 'The read', cols: cols});
    /* the game: logo and wordmark either side of an @ */
    var th = tm.length === 2 ? L.th : 0, ly = y0 + th / 2 + 4, lz = th * 0.62;
    if (th){ x.font = 'italic 900 ' + Math.round(lz * 0.5) + 'px ' + F.head; x.fillStyle = T.red; x.textAlign = 'center'; x.fillText('@', W / 2, ly + lz * 0.17); x.textAlign = 'left';
      tm.forEach(function(t, i){ var im = tlogo(t), wm = twm(t), dir = i ? 1 : -1, cx = W / 2 + dir * (CW * 0.36), bw = 0;
        if (im && im.complete && im.naturalWidth){ bw = Math.min(lz * 1.4, lz * im.naturalWidth / im.naturalHeight); var bh = bw * im.naturalHeight / im.naturalWidth; x.drawImage(im, cx - bw / 2, ly - bh / 2, bw, bh); }
        if (wm && wm.complete && wm.naturalWidth){ var ww = Math.min(CW * 0.2, lz * 0.42 * wm.naturalWidth / wm.naturalHeight), wh = ww * wm.naturalHeight / wm.naturalWidth, wx = W / 2 + dir * (CW * 0.36 - bw / 2 - 18 - ww / 2); x.drawImage(wm, wx - ww / 2, ly - wh / 2, ww, wh); } });
      x.fillStyle = 'rgba(13,23,30,.2)'; x.fillRect(CX + 26, y0 + th, CW - 52, 2); }
    /* the take: as big as the card allows; every number underlined */
    var legH = d.l ? L.leg + 30 : 0, ny = y0 + th, nh = L.top + ch - ny - legH, tx = CX + 120, tw = CW - 120 - 50, fs = story ? 72 : 56, lines, lh, words = String(d.t || '').split(/\s+/);
    function isNum(wd){ return /\d/.test(wd); }
    function lay(){ lines = [[]]; var cur = 0; words.forEach(function(wd){ x.font = (isNum(wd) ? '700 ' : '600 ') + fs + 'px ' + F.cond; var ww = x.measureText(wd).width, sp = fs * 0.26;
      if (cur && cur + sp + ww > tw){ lines.push([]); cur = 0; } lines[lines.length - 1].push([wd, ww]); cur += (cur ? sp : 0) + ww; }); lh = Math.round(fs * 1.24); }
    for (;;){ lay(); if ((lines.length + 1) * lh + fs * 0.5 <= nh - 20 || fs <= 24) break; fs -= 2; }
    var y = ny + Math.max(lh * 0.95, (nh - (lines.length + 1) * lh) / 2 + lh * 0.75);
    x.fillStyle = T.red; var qs = Math.min(180, Math.round(fs * 3.2)); x.font = 'italic 900 ' + qs + 'px ' + F.head; x.textAlign = 'left'; x.fillText('\u201c', CX + 22, y - fs * 0.72 + qs * 0.74);
    lines.forEach(function(ln){ var px = tx; ln.forEach(function(it){ var wd = it[0], ww = it[1];
      if (isNum(wd)){ x.font = '700 ' + fs + 'px ' + F.cond; var core = wd.replace(/[,.;:!?)]+$/, ''), cw = x.measureText(core).width; x.fillStyle = 'rgba(227,41,32,.85)'; x.fillRect(px - 1, y + fs * 0.1, cw + 2, Math.max(3, fs * 0.07)); } else x.font = '600 ' + fs + 'px ' + F.cond;
      x.fillStyle = INK; x.fillText(wd, px, y); px += ww + fs * 0.26; }); y += lh; });
    x.fillStyle = INK; x.font = 'italic 900 ' + Math.round(fs * 0.8) + 'px ' + F.head; x.textAlign = 'right'; x.fillText('\u2014 Sweep', CX + CW - 50, Math.min(ny + nh - 14, y + fs * 0.1)); x.textAlign = 'left';
    /* the leg that backs it: a ticket row, the price on its stub, the boards' ink + */
    if (legH) K.legs4([{name: String(d.l), sel: d.o || '', small: d.o ? 'FanDuel' : '', mark: 'pick', sub: 'The leg that backs it'}], {x: CX + 14, y: L.top + ch - L.leg - 16, w: CW - 28, h: L.leg}, {maxH: L.leg, slots: 1});
    K.cardEnd4();
    K.footer3(A, d.w ? 'Week ' + d.w : '', L.fy, 'betsweep.co/boards', L.ff);
    K.rg3(L.rg, story ? 16 : 13);
    c.__says = {card: [CX, L.top, CW, ch], take: fs, lines: lines.length, leg: !!legH, look: 'board'};
    return c; }
  function show(d){ var ov = document.createElement('div'); ov.className = 'swov'; document.body.appendChild(ov); var story = false;
    function render(){ var c = draw(d, story); ov.innerHTML = '<img alt="Sweep says card"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="size">' + (story ? 'Square (feed)' : 'Story size') + '</button>' + (d.u ? '<a href="' + d.u + '" target="_blank" rel="noopener">Bet the leg on FanDuel</a>' : '') + '<button type="button" data-a="close">Close</button></div>';
      ov.querySelector('img').src = c.toDataURL('image/png'); ov._c = c; }
    render(); kitLoad(function(){ if (ov.parentNode) render(); });
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).forEach(function(t){ tlogo(t, function(){ if (ov.parentNode) render(); }); twm(t, function(){ if (ov.parentNode) render(); }); });
    ov.addEventListener('click', function(ev){ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if (ev.target === ov || a === 'close'){ ov.remove(); return; }
      if (a === 'size'){ story = !story; render(); return; }
      if (a === 'share'){ ov._c.toBlob(function(b){ var fn = 'sweep-says-' + String(d.g).replace(/\W+/g, '-').toLowerCase() + (story ? '-story' : '') + '.png', file = new File([b], fn, {type: 'image/png'}), txt = 'Sweep says: ' + d.t + (d.l ? '\nThe leg: ' + d.l + ' ' + d.o : '') + '\nbetsweep.co';
        if (navigator.canShare && navigator.canShare({files: [file]})) navigator.share({files: [file], text: txt}).catch(function(){});
        else { var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); } }, 'image/png'); } }); }
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.swcard'); if (!b) return; ev.preventDefault(); ev.stopPropagation();
    show({g: b.getAttribute('data-g'), t: b.getAttribute('data-t'), l: b.getAttribute('data-l'), o: b.getAttribute('data-o'), u: b.getAttribute('data-u'), w: b.getAttribute('data-w')}); }, true);
})();