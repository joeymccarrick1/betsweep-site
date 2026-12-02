(function(){   // owner 11/10: Sweep says share cards - drawn in the browser, square (feed) or story size, shared as an image
  if (window.__swc) return; window.__swc = 1;
  var LOGO = new Image(); LOGO.src = '/wordmark.png';
  /* owner 11/27: both teams' logos in the card's top right corner. They load when a card is first opened; a card drawn before they
     arrive is drawn again when they do. A game id that is not two NFL teams gets none. */
  var TL = {};
  function tlogo(t, done){ t = ({LAR: 'LA', WSH: 'WAS'})[t] || t; if (!/^[A-Z]{2,3}$/.test(t)) return null; if (!TL[t]){ TL[t] = new Image(); TL[t].src = '/s/nfl/' + t.toLowerCase() + '-l.webp'; }
    if (done && !(TL[t].complete)) TL[t].addEventListener('load', done); return TL[t]; }   // owner 11/10: the real wordmark on the card (cream letters, red sweep), not the word set in red type
  function wrap(ctx, text, maxW){ var w = String(text).split(/\s+/), lines = [], cur = ''; w.forEach(function(x){ var t = cur ? cur + ' ' + x : x; if (ctx.measureText(t).width > maxW && cur){ lines.push(cur); cur = x; } else cur = t; }); if (cur) lines.push(cur); return lines; }
  function draw(d, story){
    var W = 1080, H = story ? 1920 : 1080, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    x.fillStyle = '#0d1626'; x.fillRect(0, 0, W, H);
    x.strokeStyle = 'rgba(244,239,227,.06)'; x.lineWidth = 3; for (var i = -H; i < W; i += 90){ x.beginPath(); x.moveTo(i, H); x.lineTo(i + H, 0); x.stroke(); }   // chalk lines
    var top = story ? 300 : 90, pad = 90;
    x.fillStyle = '#d7332a'; x.fillRect(pad, top, 16, 120);
    x.fillStyle = '#f4efe3'; x.font = 'italic 800 64px "Barlow Condensed", Impact, sans-serif'; x.fillText('SWEEP SAYS', pad + 40, top + 62);
    x.fillStyle = 'rgba(244,239,227,.7)'; x.font = '700 40px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText((d.g || '') + '  \u00b7  WEEK ' + (d.w || ''), pad + 40, top + 112);
    // the footer is measured first so the take above it knows its room: the wordmark when it has loaded, the old red word when it has not
    var hasLogo = LOGO.complete && LOGO.naturalWidth > 0, lw = story ? 500 : 430, lh = hasLogo ? Math.round(lw * LOGO.naturalHeight / LOGO.naturalWidth) : 0;
    var ty = H - (story ? 182 : 52), ftop = hasLogo ? ty - 44 - lh : ty - 110;   // ty = the small print's baseline, ftop = top of the footer
    x.fillStyle = '#f4efe3'; var fs = story ? 66 : 58, maxL = story ? 9 : 6, y0 = top + 220, room = ftop - (story ? 60 : 34) - (d.l ? 170 + (story ? 80 : 30) : 0) - y0, ls;
    for (;;){ x.font = '600 ' + fs + 'px Georgia, "Times New Roman", serif'; ls = wrap(x, '“' + d.t + '”', W - pad * 2); if ((ls.length <= maxL && ls.length * fs * 1.25 <= room) || fs <= 40) break; fs -= 2; }
    var y = y0; ls.slice(0, maxL).forEach(function(l){ x.fillText(l, pad, y); y += fs * 1.25; });
    if (d.l){ y += story ? 80 : 30; var bh = 170; x.fillStyle = '#f4efe3'; x.fillRect(pad, y, W - pad * 2, bh); x.fillStyle = '#d7332a'; x.fillRect(pad, y, 14, bh);
      x.fillStyle = '#6b655c'; x.font = '700 32px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('THE LEG THAT BACKS IT', pad + 44, y + 52);
      x.fillStyle = '#0d1626'; var lf = 52, lt = d.l; x.font = '800 52px "Barlow Condensed", Arial Narrow, sans-serif'; while (x.measureText(lt + '   ' + d.o).width > W - pad * 2 - 80 && lf > 30){ lf -= 2; x.font = '800 ' + lf + 'px "Barlow Condensed", Arial Narrow, sans-serif'; }
      x.fillText(lt, pad + 44, y + 122); x.fillStyle = '#d7332a'; x.textAlign = 'right'; x.fillText(d.o || '', W - pad - 30, y + 122); x.textAlign = 'left'; }
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).reverse().forEach(function(t, i){ var im = tlogo(t); if (!im || !im.complete || !im.naturalWidth) return;
      var bh2 = 120, bw2 = Math.min(170, bh2 * im.naturalWidth / im.naturalHeight), hh = bw2 * im.naturalHeight / im.naturalWidth; x.drawImage(im, W - pad - (i + 1) * 180 + (180 - bw2) / 2, top + (bh2 - hh) / 2, bw2, hh); });
    if (hasLogo) x.drawImage(LOGO, pad, ty - 44 - lh, lw, lh); else { x.fillStyle = '#d7332a'; x.font = 'italic 900 64px "Barlow Condensed", Impact, sans-serif'; x.fillText('BetSweep', pad, ty - 48); }
    x.fillStyle = 'rgba(244,239,227,.75)'; x.font = '600 32px "Barlow Condensed", Arial Narrow, sans-serif'; x.fillText('betsweep.co  \u00b7  21+  \u00b7  gamble responsibly', pad, ty);
    return c; }
  function show(d){ var ov = document.createElement('div'); ov.className = 'swov'; document.body.appendChild(ov); var story = false;
    function render(){ var c = draw(d, story); ov.innerHTML = '<img alt="Sweep says card"><div class="row"><button type="button" class="p" data-a="share">Share image</button><button type="button" data-a="size">' + (story ? 'Square (feed)' : 'Story size') + '</button>' + (d.u ? '<a href="' + d.u + '" target="_blank" rel="noopener">Bet the leg on FanDuel</a>' : '') + '<button type="button" data-a="close">Close</button></div>';
      ov.querySelector('img').src = c.toDataURL('image/png'); ov._c = c; }
    render();
    if (!(LOGO.complete && LOGO.naturalWidth > 0)) LOGO.addEventListener('load', function(){ if (ov.parentNode) render(); });
    (String(d.g || '').match(/\b[A-Z]{2,3}\b/g) || []).slice(0, 2).forEach(function(t){ tlogo(t, function(){ if (ov.parentNode) render(); }); });
    ov.addEventListener('click', function(ev){ var a = ev.target.getAttribute && ev.target.getAttribute('data-a'); if (ev.target === ov || a === 'close'){ ov.remove(); return; }
      if (a === 'size'){ story = !story; render(); return; }
      if (a === 'share'){ ov._c.toBlob(function(b){ var fn = 'sweep-says-' + String(d.g).replace(/\W+/g, '-').toLowerCase() + (story ? '-story' : '') + '.png', file = new File([b], fn, {type: 'image/png'}), txt = 'Sweep says: ' + d.t + (d.l ? '\nThe leg: ' + d.l + ' ' + d.o : '') + '\nbetsweep.co';
        if (navigator.canShare && navigator.canShare({files: [file]})) navigator.share({files: [file], text: txt}).catch(function(){});
        else { var u = URL.createObjectURL(b), l = document.createElement('a'); l.href = u; l.download = fn; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 4000); } }, 'image/png'); } }); }
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.swcard'); if (!b) return; ev.preventDefault(); ev.stopPropagation();
    show({g: b.getAttribute('data-g'), t: b.getAttribute('data-t'), l: b.getAttribute('data-l'), o: b.getAttribute('data-o'), u: b.getAttribute('data-u'), w: b.getAttribute('data-w')}); }, true);
})();