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
  function kitLoad(done){ if (KA) return done(KA); var G = window.bsGfx; if (!G) return done({}); G.load({lockup: '/s/brand/wordmark-lockup.png', tex: '/s/brand/texture.png'}, function(A){ KA = A; done(A); }); }
  function draw(d, story){
    var G = window.bsGfx, T = G.T, F = G.F, A = KA || {}, W = 1080, H = story ? 1920 : 1080, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    var K = G.kit(x, G.hash('sw|' + d.g + '|' + d.t), W, H), pad = 90;
    K.backdrop(A.tex); K.torn(false); K.torn(true);
    K.header(A.lockup, story ? 120 : 18, story ? 520 : 380);
    var py = story ? 470 : 232; K.brush(W / 2, py, 720, story ? 150 : 128, -0.035);
    var hs = K.fit('SWEEP SAYS', 'italic 800 SZpx ' + F.head, story ? 124 : 108, 640, 60); x.save(); x.translate(W / 2, py + hs * 0.36); x.rotate(-0.035); x.textAlign = 'center'; x.font = 'italic 800 ' + hs + 'px ' + F.head;
    x.fillStyle = 'rgba(0,0,0,.5)'; x.fillText('SWEEP SAYS', 6, 7); x.fillStyle = T.cream; x.fillText('SWEEP SAYS', 0, 0); x.restore();
    /* the game, with both teams' logos either side */
    var gy = py + (story ? 150 : 122), gl = String(d.g || '').toUpperCase() + (d.w ? '  \u00b7  WEEK ' + d.w : ''), gs = story ? 40 : 34;
    x.font = '700 ' + gs + 'px ' + F.cond; x.fillStyle = T.slate; var gw = K.sw(gl, gs * 0.12); K.sdraw(gl, (W - gw) / 2, gy, gs * 0.12);
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).forEach(function(t, i){ var im = tlogo(t); if (!im || !im.complete || !im.naturalWidth) return;
      var bh = story ? 84 : 70, bw = Math.min(bh * 1.4, bh * im.naturalWidth / im.naturalHeight), hh = bw * im.naturalHeight / im.naturalWidth, cx = i ? (W + gw) / 2 + 30 + bw / 2 : (W - gw) / 2 - 30 - bw / 2; x.drawImage(im, cx - bw / 2, gy - gs * 0.36 - hh / 2, bw, hh); });
    /* the take, as big as its room allows, under a red quote mark */
    var fy = H - (story ? 230 : 112), legH = d.l ? (story ? 150 : 124) : 0, y0 = gy + (story ? 150 : 104), room = fy - 70 - (legH ? legH + (story ? 70 : 34) : 0) - y0, fs = story ? 96 : 74, maxL = story ? 9 : 6, ls;
    for (;;){ x.font = '600 ' + fs + 'px ' + F.cond; ls = wrap(x, d.t, W - pad * 2); if ((ls.length <= maxL && ls.length * fs * 1.18 <= room) || fs <= 34) break; fs -= 2; }
    var used = Math.min(ls.length, maxL) * fs * 1.18, y = y0 + Math.max(0, (room - used) / 2);
    x.fillStyle = T.red; x.font = 'italic 800 ' + Math.round(fs * 2.2) + 'px ' + F.head; x.textAlign = 'left'; x.fillText('\u201c', pad - 30, y + fs * 0.55);
    x.fillStyle = T.cream; x.font = '600 ' + fs + 'px ' + F.cond; ls.slice(0, maxL).forEach(function(l){ x.fillText(l, pad + 30, y); y += fs * 1.18; });
    if (d.l) K.rows([{name: d.l, sel: 'The leg that backs it', res: d.o || '', vc: T.cream, mark: '', codes: [], imgs: []}], {x: 70, y: fy - 70 - legH, w: W - 140, h: legH}, {maxH: legH, valMax: story ? 52 : 46});
    K.footer(d.w ? 'Week ' + d.w : '', fy, 'betsweep.co');
    K.rg(story ? H - 90 : H - 16);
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