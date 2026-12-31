(function(){
  var T = {"midnight": "#0D171E", "panel": "#192832", "cream": "#F1E8D7", "red": "#E32920", "slate": "#98A6B3", "win": "#58CC91", "void": "#E6B94F", "sel": "#B4BCC3"}, F = {"head": "'Barlow','Barlow Condensed',sans-serif", "cond": "'Barlow Condensed','IBM Plex Sans',sans-serif", "body": "'IBM Plex Sans',system-ui,sans-serif", "mono": "'IBM Plex Mono','IBM Plex Sans',monospace"}, RG = "21+ \u00b7 Gambling problem? Call 1-800-GAMBLER";
  function rnd(seed){ var a = seed >>> 0; return function(){ a = (a + 0x6D2B79F5) >>> 0; var t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function hash(s){ var h = 2166136261; s = String(s); for(var i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rgba(hex, a){ var n = parseInt(hex.slice(1), 16); return 'rgba(' + (n >> 16) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')'; }
  /* pictures and fonts first; a picture that will not load is null, and nothing waits past 2.5 s */
  function load(srcs, done){ var out = {}, keys = Object.keys(srcs), left = keys.length + 1, fired = false;
    function one(){ if(fired || --left > 0) return; fired = true; done(out); }
    keys.forEach(function(k){ out[k] = null; var im = new Image(); im.onload = function(){ out[k] = im; one(); }; im.onerror = one; im.src = srcs[k]; });
    try { Promise.all(['italic 900 100px Barlow', 'italic 600 100px Barlow', 'italic 800 100px Barlow', '700 100px "Barlow Condensed"', '600 100px "Barlow Condensed"', '500 100px "IBM Plex Mono"'].map(function(f){ return document.fonts.load(f).catch(function(){}); })).then(one, one); } catch(e){ one(); }
    setTimeout(function(){ if(!fired){ fired = true; done(out); } }, 2500); }

  function kit(x, seed, W, H){
    var R = rnd(seed), K = {R: R, W: W, H: H};
    K.sw = function(t, sp){ t = String(t); var w = 0; for(var i = 0; i < t.length; i++) w += x.measureText(t[i]).width; return w + (sp || 0) * Math.max(0, t.length - 1); };
    K.sdraw = function(t, x0, y, sp){ t = String(t); x.textAlign = 'left'; for(var i = 0; i < t.length; i++){ x.fillText(t[i], x0, y); x0 += x.measureText(t[i]).width + sp; } return x0; };
    K.fit = function(txt, font, size, max, min, sp){ do { x.font = font.replace('SZ', size); if(K.sw(txt, sp ? size * sp : 0) <= max) break; size -= 1; } while(size > min); return size; };
    K.rrect = function(x0, y0, w, h, r){ x.beginPath(); x.moveTo(x0 + r, y0); x.arcTo(x0 + w, y0, x0 + w, y0 + h, r); x.arcTo(x0 + w, y0 + h, x0, y0 + h, r); x.arcTo(x0, y0 + h, x0, y0, r); x.arcTo(x0, y0, x0 + w, y0, r); x.closePath(); };

    /* the stadium: navy to near-black, the stands' lights, two light towers, chalk playbook marks, vignette, the owner's grain */
    K.backdrop = function(tex){
      var g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#13202a'); g.addColorStop(0.45, T.midnight); g.addColorStop(1, '#091218'); x.fillStyle = g; x.fillRect(0, 0, W, H);
      for(var i = 0; i < 260; i++){ var sx = R() * W, sy = H * 0.13 + R() * H * 0.31, side = Math.abs(sx - W / 2) / (W / 2); if(R() > 0.25 + side * 0.75) continue;
        var r = 1.5 + R() * 5, a = 0.04 + R() * 0.12 * side, rg = x.createRadialGradient(sx, sy, 0, sx, sy, r * 2.4); rg.addColorStop(0, rgba(T.cream, a)); rg.addColorStop(1, rgba(T.cream, 0)); x.fillStyle = rg; x.fillRect(sx - r * 2.4, sy - r * 2.4, r * 4.8, r * 4.8); }
      [[W * 0.139, 172, 1], [W * 0.863, 150, -1]].forEach(function(p){ var lx = p[0], ly = p[1];
        x.save(); x.globalCompositeOperation = 'lighter'; var gl = x.createRadialGradient(lx, ly, 0, lx, ly, 360); gl.addColorStop(0, 'rgba(255,250,235,.55)'); gl.addColorStop(0.12, 'rgba(255,245,225,.22)'); gl.addColorStop(0.4, 'rgba(255,240,215,.06)'); gl.addColorStop(1, 'rgba(255,245,225,0)'); x.fillStyle = gl; x.fillRect(lx - 360, ly - 360, 720, 720);
        for(var k = 0; k < 7; k++){ var an = (k / 6 - 0.5) * 1.6 + (p[2] > 0 ? 0.55 : -0.55) + Math.PI / 2, rr = x.createLinearGradient(lx, ly, lx + Math.cos(an) * 420, ly + Math.sin(an) * 420); rr.addColorStop(0, 'rgba(255,248,230,.07)'); rr.addColorStop(1, 'rgba(255,248,230,0)'); x.strokeStyle = rr; x.lineWidth = 26; x.beginPath(); x.moveTo(lx, ly); x.lineTo(lx + Math.cos(an) * 420, ly + Math.sin(an) * 420); x.stroke(); }
        x.restore();
        x.save(); x.translate(lx, ly); x.rotate(p[2] * 0.1); x.fillStyle = 'rgba(16,22,27,.85)'; x.fillRect(-46, -30, 92, 60); x.fillStyle = 'rgba(24,31,37,.9)'; x.fillRect(-3, 30, 6, 130);
        for(var r2 = 0; r2 < 3; r2++) for(var c2 = 0; c2 < 4; c2++){ x.fillStyle = '#fffdf4'; x.shadowColor = 'rgba(255,250,230,1)'; x.shadowBlur = 18; x.beginPath(); x.arc(-30 + c2 * 20, -17 + r2 * 17, 6.5, 0, 7); x.fill(); }
        x.shadowBlur = 0; x.restore(); });
      x.save(); x.strokeStyle = rgba(T.cream, 0.075); x.lineWidth = 3; x.lineCap = 'round';
      [[60, 0.47], [W - 70, 0.52], [52, 0.75], [W - 56, 0.73], [W * 0.28, 0.35], [W * 0.73, 0.34]].forEach(function(p, i){ var px = p[0], py = p[1] * H;
        if(i % 2 === 0){ x.beginPath(); x.moveTo(px - 11, py - 11); x.lineTo(px + 11, py + 11); x.moveTo(px + 11, py - 11); x.lineTo(px - 11, py + 11); x.stroke(); } else { x.beginPath(); x.arc(px, py, 12, 0, 7); x.stroke(); } });
      [[40, 0.56, 120, 0.51, 70, 0.43], [W - 40, 0.64, W - 120, 0.59, W - 70, 0.46]].forEach(function(a){ var y1 = a[1] * H, y2 = a[3] * H, y3 = a[5] * H; x.setLineDash([9, 9]); x.beginPath(); x.moveTo(a[0], y1); x.quadraticCurveTo(a[2], y2, a[4], y3); x.stroke(); x.setLineDash([]);
        var ang = Math.atan2(y3 - y2, a[4] - a[2]); x.beginPath(); x.moveTo(a[4] - 16 * Math.cos(ang - 0.5), y3 - 16 * Math.sin(ang - 0.5)); x.lineTo(a[4], y3); x.lineTo(a[4] - 16 * Math.cos(ang + 0.5), y3 - 16 * Math.sin(ang + 0.5)); x.stroke(); });
      x.restore();
      var v = x.createRadialGradient(W / 2, H * 0.48, 280, W / 2, H * 0.5, Math.max(W, H) * 0.67); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.55)'); x.fillStyle = v; x.fillRect(0, 0, W, H);
      if(tex && tex.naturalWidth){ x.save(); x.globalCompositeOperation = 'screen'; x.globalAlpha = 0.4; x.fillStyle = x.createPattern(tex, 'repeat'); x.fillRect(0, 0, W, H); x.restore(); }
      var nz = document.createElement('canvas'); nz.width = nz.height = 192; var nx = nz.getContext('2d'), id = nx.createImageData(192, 192);
      for(var j = 0; j < id.data.length; j += 4){ var on = R(); id.data[j] = id.data[j + 1] = id.data[j + 2] = on > 0.5 ? 255 : 0; id.data[j + 3] = on > 0.95 || on < 0.05 ? 22 : 0; }
      nx.putImageData(id, 0, 0); x.fillStyle = x.createPattern(nz, 'repeat'); x.fillRect(0, 0, W, H);
    };
    /* torn paper: a cream sheet under a red one, ragged edges, top-left (flip false) or bottom-right (flip true) */
    K.torn = function(flip){
      x.save(); if(flip){ x.translate(W, H); x.rotate(Math.PI); }
      function edge(len, depth, off){ var pts = [], n = 70; for(var i = 0; i <= n; i++){ var t = i / n; pts.push([t * len, depth * (1 - t) + off + (R() - 0.5) * 7 + (R() > 0.85 ? (R() - 0.3) * 16 : 0)]); } return pts; }
      function sheet(len, depth, off, fill, shade){ var e = edge(len, depth, off); x.beginPath(); x.moveTo(0, 0); x.lineTo(len, 0); for(var i = e.length - 1; i >= 0; i--) x.lineTo(e[i][0], e[i][1]); x.closePath();
        x.shadowColor = 'rgba(0,0,0,.55)'; x.shadowBlur = 18; x.shadowOffsetY = 6; x.fillStyle = fill; x.fill(); x.shadowColor = 'transparent';
        x.save(); x.clip(); x.strokeStyle = shade; x.lineWidth = 2; for(var k = -400; k < len; k += 9){ x.beginPath(); x.moveTo(k, 0); x.lineTo(k + 260, 260); x.stroke(); } x.restore(); }
      x.save(); x.rotate(-0.05); sheet(flip ? 230 : 290, flip ? 70 : 96, 22, T.cream, 'rgba(120,100,70,.05)'); x.restore();
      x.save(); x.rotate(-0.05); sheet(flip ? 210 : 266, flip ? 56 : 80, 0, T.red, 'rgba(0,0,0,.05)'); x.restore();
      x.restore();
    };
    /* the red dry-brush plate: a ragged body, streaks off both ends, worn spots */
    K.brush = function(cx, cy, w, h, rot){
      x.save(); x.translate(cx, cy); x.rotate(rot); var hw = w / 2, hh = h / 2, n = 40, i;
      x.beginPath(); x.moveTo(-hw, -hh * 0.7);
      for(i = 0; i <= n; i++){ var t = i / n; x.lineTo(-hw + t * w, -hh + Math.sin(t * Math.PI) * -6 + (R() - 0.5) * 18); }
      x.lineTo(hw + 14, hh * 0.2);
      for(i = n; i >= 0; i--){ var t2 = i / n; x.lineTo(-hw + t2 * w, hh + (R() - 0.5) * 20); }
      x.closePath(); var g = x.createLinearGradient(0, -hh, 0, hh); g.addColorStop(0, '#ec3a2f'); g.addColorStop(1, '#b81d16'); x.fillStyle = g; x.fill();
      for(i = 0; i < 22; i++){ var yy = -hh + R() * h, x0 = -hw - 10 - R() * 50, len = 50 + R() * 160, side = R() > 0.5;
        x.strokeStyle = rgba(T.red, 0.35 + R() * 0.5); x.lineWidth = 1 + R() * 3.5; x.beginPath();
        if(side){ x.moveTo(hw - len * 0.4, yy); x.lineTo(hw + 10 + R() * 60, yy + (R() - 0.5) * 8); } else { x.moveTo(x0, yy); x.lineTo(x0 + len, yy + (R() - 0.5) * 8); } x.stroke(); }
      x.globalCompositeOperation = 'destination-out'; for(i = 0; i < 160; i++){ x.fillStyle = 'rgba(0,0,0,' + (0.2 + R() * 0.5) + ')'; x.fillRect(-hw + R() * w, -hh + R() * h, 1 + R() * 3, 1 + R() * 2); }
      x.restore();
    };
    /* the header: the owner's lockup (wordmark + tagline), its own pixels. Its dark ground is dropped by a lighten blend (cream and red
       are lighter than the backdrop in every channel, so they land exactly as they are in the file); the crop's edges are feathered. */
    K.header = function(lockup, y, w, cx){   /* cx: the centre (default the middle of the picture) */
      if(!(lockup && lockup.naturalWidth)) return 0;
      var h = w * lockup.naturalHeight / lockup.naturalWidth, oc = document.createElement('canvas'); oc.width = Math.round(w); oc.height = Math.round(h); var o = oc.getContext('2d');
      o.drawImage(lockup, 0, 0, oc.width, oc.height); o.globalCompositeOperation = 'destination-in';
      var fx = o.createLinearGradient(0, 0, oc.width, 0); fx.addColorStop(0, 'rgba(0,0,0,0)'); fx.addColorStop(0.03, '#000'); fx.addColorStop(0.97, '#000'); fx.addColorStop(1, 'rgba(0,0,0,0)'); o.fillStyle = fx; o.fillRect(0, 0, oc.width, oc.height);
      var fy = o.createLinearGradient(0, 0, 0, oc.height); fy.addColorStop(0, 'rgba(0,0,0,0)'); fy.addColorStop(0.06, '#000'); fy.addColorStop(0.985, '#000'); fy.addColorStop(1, 'rgba(0,0,0,0)'); o.fillStyle = fy; o.fillRect(0, 0, oc.width, oc.height);
      x.save(); x.globalCompositeOperation = 'lighten'; x.drawImage(oc, (cx == null ? W / 2 : cx) - oc.width / 2, y); x.restore(); return h;
    };
    K.check = function(cx, cy, r){
      var g = x.createRadialGradient(cx - r * 0.3, cy - r * 0.35, r * 0.1, cx, cy, r); g.addColorStop(0, '#7fe3ad'); g.addColorStop(1, '#3aa66f');
      x.fillStyle = g; x.beginPath(); x.arc(cx, cy, r, 0, 7); x.fill(); x.strokeStyle = 'rgba(255,255,255,.18)'; x.lineWidth = 2; x.stroke();
      x.strokeStyle = '#ffffff'; x.lineWidth = r * 0.24; x.lineCap = 'round'; x.lineJoin = 'round'; x.beginPath(); x.moveTo(cx - r * 0.45, cy + r * 0.02); x.lineTo(cx - r * 0.12, cy + r * 0.34); x.lineTo(cx + r * 0.48, cy - r * 0.32); x.stroke(); x.lineCap = 'butt';
    };
    /* a void leg: neutral, a gold ring with a dash - never a tick, never a cross */
    K.voidMark = function(cx, cy, r){ x.strokeStyle = T.void; x.lineWidth = Math.max(3, r * 0.16); x.beginPath(); x.arc(cx, cy, r * 0.9, 0, 7); x.stroke(); x.lineCap = 'round'; x.beginPath(); x.moveTo(cx - r * 0.42, cy); x.lineTo(cx + r * 0.42, cy); x.stroke(); x.lineCap = 'butt'; };
    /* an open leg (a pick, not a result): its number in a red ring */
    K.numMark = function(cx, cy, r, n){ x.strokeStyle = T.red; x.lineWidth = Math.max(3, r * 0.14); x.beginPath(); x.arc(cx, cy, r * 0.9, 0, 7); x.stroke();
      x.fillStyle = T.cream; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = 'italic 800 ' + Math.round(r * 1.05) + 'px ' + F.head; x.fillText(String(n), cx - r * 0.04, cy + r * 0.06); x.textBaseline = 'alphabetic'; x.textAlign = 'left'; };
    K.badge = function(code, cx, cy, s){ x.save(); x.strokeStyle = rgba(T.cream, 0.5); x.lineWidth = 2; K.rrect(cx - s * 0.62, cy - s * 0.36, s * 1.24, s * 0.72, 8); x.stroke();
      x.fillStyle = T.cream; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '700 ' + Math.round(s * 0.36) + 'px ' + F.cond; x.fillText(String(code).toUpperCase().slice(0, 4), cx, cy + 1); x.restore(); x.textBaseline = 'alphabetic'; };

    /* rows: one red-outlined card per item, in one or more columns, every item shown (the caller pages a list too long for one picture).
       item = {name, sel, res (right-hand value), vc (its colour; green by default), mark: 'win' | 'void' | 'num' (with num) | '', imgs: [picture or null], codes: [team code]}; area = {x, y, w, h}; opt = {cols, maxH, slots: the row count to size for, so the pages of one slip match, valMax: the right-hand value's largest size} */
    /* panel: the red-outlined dark card (a row, a list's box) */
    K.panel = function(X, y, w, h, r){ K.rrect(X, y, w, h, r); var g = x.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, 'rgba(26,36,44,.94)'); g.addColorStop(1, 'rgba(10,17,22,.94)');
      x.fillStyle = g; x.shadowColor = rgba(T.red, 0.35); x.shadowBlur = 14; x.fill(); x.shadowColor = 'transparent'; x.shadowBlur = 0;
      x.strokeStyle = rgba(T.red, 0.92); x.lineWidth = 2.5; x.stroke(); };
    K.rows = function(items, area, opt){
      opt = opt || {}; var n = items.length, cols = Math.max(1, opt.cols || 1), per = Math.max(Math.ceil(n / cols), opt.slots || 0), gap = per <= 5 ? 16 : 10, cg = 18;
      var rh = Math.min(opt.maxH || 116, (area.h - gap * (per - 1)) / per), one = rh < 84 || cols > 1, cw = (area.w - cg * (cols - 1)) / cols;
      var used = per * (rh + gap) - gap, top = area.y + Math.max(0, Math.floor((area.h - used) / 2));
      var cr = Math.min(31, rh * (one ? 0.3 : 0.27)), anyLogo = items.some(function(l){ return (l.codes || []).length; });
      var slot = anyLogo ? Math.min(84, rh * (one ? 0.78 : 0.68)) * 1.25 : 0, pad = cols > 1 ? 14 : 22;
      var bare = !items.some(function(l){ return l.mark; });   /* no item carries a mark (a pick, not a result): no empty mark room or divider */
      var nx0 = bare ? pad + 8 + (anyLogo ? slot + 12 : 0) : pad + cr * 2 + 22 + 18 + (anyLogo ? slot + 12 : 0);
      var rfs = Math.round(Math.min(rh * (one ? 0.42 : opt.valMax ? 0.4 : 0.3), opt.valMax || 34)), resW = 0; x.font = '700 ' + rfs + 'px ' + F.cond;
      items.forEach(function(l){ if(l.res) resW = Math.max(resW, x.measureText(String(l.res).toUpperCase()).width); }); resW = Math.min(resW, cw * 0.28);
      var textMax = cw - nx0 - 22 - (resW ? resW + 16 : 0);
      /* one size of type for every name and one for every selection: the size the longest needs */
      var nsz = Math.round(one ? Math.min(rh * 0.5, 40) : Math.min(rh * 0.38, 50)), ssz = Math.round(one ? Math.min(rh * 0.42, 32) : Math.min(rh * 0.25, 32));
      items.forEach(function(l){ var nm = String(l.name).toUpperCase(), se = String(l.sel || '').toUpperCase();
        if(one){ x.font = 'italic 800 ' + nsz + 'px ' + F.head; var w1 = x.measureText(nm + '  ').width; x.font = '600 ' + ssz + 'px ' + F.cond; var w2 = K.sw(se, ssz * 0.06);
          if(w1 + w2 > textMax){ var f = textMax / (w1 + w2); nsz = Math.max(14, Math.floor(nsz * f)); ssz = Math.max(13, Math.floor(ssz * f)); } }
        else { nsz = Math.min(nsz, K.fit(nm, 'italic 800 SZpx ' + F.head, nsz, textMax, 20)); ssz = Math.min(ssz, K.fit(se, '600 SZpx ' + F.cond, ssz, textMax, 15, 0.08)); } });
      items.forEach(function(l, j){ var col = Math.floor(j / per), rj = j % per, X = area.x + col * (cw + cg), y = top + rj * (rh + gap), cy = y + rh / 2;
        K.panel(X, y, cw, rh, Math.min(16, rh * 0.2));
        var ckx = X + pad + cr; if(l.mark === 'void') K.voidMark(ckx, cy, cr); else if(l.mark === 'win') K.check(ckx, cy, cr); else if(l.mark === 'num') K.numMark(ckx, cy, cr, l.num);
        var dvx = bare ? X + pad - 10 : ckx + cr + 22; if(!bare){ x.strokeStyle = rgba(T.cream, 0.45); x.lineWidth = 2; x.beginPath(); x.moveTo(dvx + 5, cy - rh * 0.26); x.lineTo(dvx - 5, cy + rh * 0.26); x.stroke(); }
        var codes = l.codes || [], imgs = l.imgs || [];
        if(codes.length){ var lx = dvx + 18, each = slot / codes.length, lh = Math.min(rh * 0.7, each * 0.9);
          codes.forEach(function(cd, q){ var im = imgs[q], ccx = lx + each * q + each / 2;
            if(im && im.naturalWidth){ var w2 = Math.min(lh * im.naturalWidth / im.naturalHeight, each * 0.95), h2 = w2 * im.naturalHeight / im.naturalWidth; x.drawImage(im, ccx - w2 / 2, cy - h2 / 2, w2, h2); }
            else K.badge(cd, ccx, cy, Math.min(lh, each * 0.75)); }); }
        var nm = String(l.name).toUpperCase(), se = String(l.sel || '').toUpperCase(), tx = X + nx0;
        x.textAlign = 'left'; x.fillStyle = T.cream; x.font = 'italic 800 ' + nsz + 'px ' + F.head;
        if(one){ var by = cy + nsz * 0.36; x.fillText(nm, tx, by); var ex = tx + x.measureText(nm + '  ').width; x.font = '600 ' + ssz + 'px ' + F.cond; x.fillStyle = T.sel; K.sdraw(se, ex, by, ssz * 0.06); }
        else if(se){ x.fillText(nm, tx, y + rh * 0.48); x.font = '600 ' + ssz + 'px ' + F.cond; x.fillStyle = T.sel; K.sdraw(se, tx + 2, y + rh * 0.8, ssz * 0.08); }
        else x.fillText(nm, tx, cy + nsz * 0.36);
        if(l.res){ var rs = K.fit(String(l.res).toUpperCase(), '700 SZpx ' + F.cond, rfs, resW || 200, 12); x.font = '700 ' + rs + 'px ' + F.cond; x.fillStyle = l.vc || (l.mark === 'void' ? T.void : T.win); x.textAlign = 'right'; x.fillText(String(l.res).toUpperCase(), X + cw - 22, cy + rs * 0.36); x.textAlign = 'left'; } });
      return {bottom: top + used, type: nsz, sel: ssz, rh: rh, one: one};
    };
    /* the foot: the red tab (week, date or event), a slash, betsweep.co over a red stroke */
    K.footer = function(tag, fy, site){
      var tagU = String(tag || '').toUpperCase(), lx = W * 0.306, rx = W * 0.74;
      if(tagU){ var tsz = K.fit(tagU, 'italic 800 SZpx ' + F.head, 54, W * 0.3, 22); x.font = 'italic 800 ' + tsz + 'px ' + F.head; var tw = x.measureText(tagU).width;
        K.brush(lx, fy - 4, Math.max(200, tw + 70), 80, -0.05); x.save(); x.translate(lx, fy + tsz * 0.34); x.rotate(-0.05); x.textAlign = 'center'; x.fillStyle = T.cream; x.fillText(tagU, 0, 0); x.restore();
        x.strokeStyle = rgba(T.cream, 0.8); x.lineWidth = 3; x.beginPath(); x.moveTo(W * 0.53, fy - 46); x.lineTo(W * 0.511, fy + 46); x.stroke(); } else rx = W / 2;
      var st = String(site || 'betsweep.co').toUpperCase(), fz = K.fit(st, '700 SZpx ' + F.cond, 42, tagU ? W * 0.4 : W * 0.8, 24, 7 / 42); x.font = '700 ' + fz + 'px ' + F.cond; x.fillStyle = T.cream; var stw = K.sw(st, fz / 6); K.sdraw(st, rx - stw / 2, fy + 12, fz / 6);
      x.strokeStyle = T.red; x.lineWidth = 5; x.lineCap = 'round'; x.beginPath(); x.moveTo(rx - stw / 2 + 10, fy + 36); x.quadraticCurveTo(rx, fy + 28, rx + stw / 2, fy + 32); x.stroke(); x.lineCap = 'butt';
    };
    /* ---- v3 (owner 12/15): his own art. A = load(bsGfx.V3) -> {plate, mid, brush, lockup, torntl, tornbr, grain} ---- */
    /* the background plate: at 4:5 as he sent it; other sizes get its top and bottom slices at full width with its plain middle between */
    K.plate3 = function(A, top, bot){
      var p = A.plate; x.fillStyle = '#05090b'; x.fillRect(0, 0, W, H); if(!p) return K.backdrop(A.tex);
      var k = W / 1080, ph = 1350 * k, sy = p.naturalHeight / 1350;
      if(Math.abs(H - ph) < 2){ x.drawImage(p, 0, 0, W, H); return; }
      top = top || Math.min(560, H / k * 0.45); bot = bot || Math.min(560, H / k * 0.45);
      if(A.mid){ var mh = W * A.mid.naturalHeight / A.mid.naturalWidth; for(var y = 0; y < H; y += mh) x.drawImage(A.mid, 0, y, W, mh); }
      x.drawImage(p, 0, 0, p.naturalWidth, top * sy, 0, 0, W, top * k);
      x.drawImage(p, 0, (1350 - bot) * sy, p.naturalWidth, bot * sy, 0, H - bot * k, W, bot * k);
    };
    K.brush3 = function(A, x0, y0, w, h, rot){ if(!A.brush) return K.brush(x0 + w / 2, y0 + h / 2, w * 0.9, h * 0.6, rot || 0); x.save(); x.translate(x0 + w / 2, y0 + h / 2); x.rotate(rot || 0); x.drawImage(A.brush, -w / 2, -h / 2, w, h); x.restore(); };
    K.header3 = function(A, y, w, cx){ var im = A.lockup; if(!im) return K.header(A.lockupOld, y, w, cx); cx = cx == null ? W / 2 : cx; var h = w * im.naturalHeight / im.naturalWidth; x.drawImage(im, cx - w / 2, y, w, h); return h; };
    /* a heavy italic title, slanted, with the owner's drop shadow */
    K.title3 = function(t, cx, y, size, maxW, rot, skew){ t = String(t).toUpperCase(); size = K.fit(t, 'italic 900 SZpx ' + F.head, size, maxW || W - 80, 20); x.save(); x.translate(cx, y); x.rotate(rot || 0); x.transform(1, 0, -(skew || 0.12), 1, 0, 0);
      x.font = 'italic 900 ' + size + 'px ' + F.head; x.textAlign = 'center'; x.fillStyle = 'rgba(0,0,0,.5)'; x.fillText(t, 4, 6); x.fillStyle = T.cream; x.fillText(t, 0, 0); x.restore(); return size; };
    /* tracked caps line (the name under a title, book + bet type) */
    K.track3 = function(t, cx, y, size, sp, col){ t = String(t).toUpperCase(); x.font = 'italic 600 ' + size + 'px ' + F.head; x.fillStyle = col || T.cream; var w = K.sw(t, size * (sp || 0.3)); K.sdraw(t, cx - w / 2, y, size * (sp || 0.3)); return w; };
    K.rule3 = function(x0, y0, w, rot){ x.save(); x.translate(x0, y0); x.rotate(rot || 0); x.fillStyle = T.red; x.fillRect(0, -2.5, w, 5); x.restore(); };
    /* cream paper with the grain and his torn red corners; returns nothing, draw on it after */
    K.paper3 = function(A, x0, y0, w, h, rot){ x.save(); x.translate(x0 + w / 2, y0 + h / 2); x.rotate(rot || 0); x.translate(-w / 2, -h / 2);
      x.shadowColor = 'rgba(0,0,0,.65)'; x.shadowBlur = 50; x.shadowOffsetY = 26; x.fillStyle = '#EAE3D4'; x.fillRect(0, 0, w, h); x.shadowColor = 'transparent'; x.shadowBlur = 0; x.shadowOffsetY = 0;
      if(A.grain){ x.save(); x.beginPath(); x.rect(0, 0, w, h); x.clip(); x.globalCompositeOperation = 'multiply'; x.globalAlpha = 0.42; for(var gy = 0; gy < h; gy += 440) for(var gx = 0; gx < w; gx += 720) x.drawImage(A.grain, gx, gy, 720, 440); x.restore(); }
      var g = x.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.3, w / 2, h / 2, Math.max(w, h) * 0.7); g.addColorStop(0, 'rgba(110,85,50,0)'); g.addColorStop(1, 'rgba(110,85,50,.32)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
      if(A.torntl) x.drawImage(A.torntl, 0, 0, 150, 150 * A.torntl.naturalHeight / A.torntl.naturalWidth);
      if(A.tornbr){ var bh = 150 * A.tornbr.naturalHeight / A.tornbr.naturalWidth; x.drawImage(A.tornbr, w - 150, h - bh, 150, bh); }
      x.restore(); };
    /* WEEK on the brush, a slash, the address over a red stroke */
    K.footer3 = function(A, tag, fy, site, o){ o = o || {}; var tagU = String(tag || '').toUpperCase(), wx = o.wx == null ? 168 : o.wx, ww = o.ww || 330, ux = o.ux || 560, fs = o.fs || 54;
      if(tagU){ K.brush3(A, wx, fy, ww, ww * 0.3, -0.07); var tz = K.fit(tagU, 'italic 900 SZpx ' + F.head, fs * 0.9, ww * 0.78, 18); x.save(); x.translate(wx + ww / 2, fy + ww * 0.15 + tz * 0.36); x.rotate(-0.07); x.transform(1, 0, -0.14, 1, 0, 0); x.textAlign = 'center'; x.font = 'italic 900 ' + tz + 'px ' + F.head; x.fillStyle = T.cream; x.fillText(tagU, 0, 0); x.restore();
        x.strokeStyle = T.cream; x.lineWidth = 3; x.beginPath(); x.moveTo(ux - 30, fy + 2); x.lineTo(ux - 52, fy + ww * 0.3); x.stroke(); } else ux = W / 2 - 200;
      var st = String(site || 'betsweep.co').toUpperCase(), uf = K.fit(st, 'italic 600 SZpx ' + F.head, fs * 0.62, W - ux - 50, 16, 0.22); x.font = 'italic 600 ' + uf + 'px ' + F.head; x.fillStyle = T.cream; var sw = K.sw(st, uf * 0.22); K.sdraw(st, ux, fy + ww * 0.07 + uf, uf * 0.22);
      K.rule3(ux + 6, fy + ww * 0.07 + uf * 1.5, sw, -0.015); };
    K.rg3 = function(y, size, pre){ var t = ((pre ? pre + ' • ' : '') + RG.replace(/ · /g, ' • ')).toUpperCase(); x.font = 'italic 600 ' + (size || 14) + 'px ' + F.head; x.fillStyle = 'rgba(241,232,215,.88)'; var sp = (size || 14) * 0.2; K.sdraw(t, (W - K.sw(t, sp)) / 2, y, sp); };

    /* ---- v4 (owner 12/17, "I like it! Let's use that. Can we make the aesthetic of all of our graphics like this?"): the Matchup Boards' look.
       A midnight ground with his grain, a heavy italic headline on his red brush, a cream scorecard (midnight strip, team-colour stripe, an ink
       italic number over a red brush line, midnight scoreboard tiles) and ticket rows: a slanted team-colour rail, the logo, the name in ink,
       the team's wordmark (only ever on cream), a five-bar meter, and a ticket stub that ends in a green check. Red is never a result. ---- */
    var INK = T.midnight, GO = '#17794A', PAPER = '#F6F0E2', STUB = '#FFFCF4';
    K.ground4 = function(A){   /* on a story (1920 tall) the grain's tiles are turned about, so no seam shows on the bare ground above and below the card */
      x.fillStyle = T.midnight; x.fillRect(0, 0, W, H);
      if(A.tex && A.tex.naturalWidth){ for(var ty = 0; ty < H; ty += 440) for(var tx = 0; tx < W; tx += 720){ if(H < 1800){ x.drawImage(A.tex, tx, ty, 720, 440); continue; }
        var fx = (tx / 720) % 2, fy = (ty / 440) % 2; x.save(); x.translate(tx + (fx ? 720 : 0), ty + (fy ? 440 : 0)); x.scale(fx ? -1 : 1, fy ? -1 : 1); x.drawImage(A.tex, 0, 0, 720, 440); x.restore(); } }
      var gl = x.createRadialGradient(W - 240, 200, 0, W - 240, 200, 380); gl.addColorStop(0, rgba(T.cream, 0.17)); gl.addColorStop(1, rgba(T.cream, 0)); x.fillStyle = gl; x.fillRect(0, 0, W, 600);
      var v = x.createRadialGradient(W / 2, H * 0.4, Math.min(W, H) * 0.45, W / 2, H * 0.45, Math.max(W, H) * 0.8); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.5)'); x.fillStyle = v; x.fillRect(0, 0, W, H);
    };
    /* the headline: heavy italic cream over his red brush, left-set; returns its width */
    K.head4 = function(A, t, x0, base, size, maxW){ t = String(t).toUpperCase(); size = K.fit(t, 'italic 900 SZpx ' + F.head, size, maxW, 40); x.font = 'italic 900 ' + size + 'px ' + F.head; var w = x.measureText(t).width;
      K.brush3(A, x0 - 20, base - size * 0.1, w + 70, size * 0.35, -0.026);
      x.textAlign = 'left'; x.fillStyle = 'rgba(0,0,0,.45)'; x.fillText(t, x0, base + size * 0.033); x.fillStyle = T.cream; x.fillText(t, x0, base); return w; };
    /* tracked caps (an eyebrow, a strip label): align 'left' | 'right' | 'center' */
    K.caps4 = function(t, x0, y, size, col, sp, font, align){ t = String(t).toUpperCase(); x.font = (font || '700 SZpx ' + F.cond).replace('SZ', size); x.fillStyle = col; var s = size * (sp == null ? 0.2 : sp), w = K.sw(t, s);
      K.sdraw(t, align === 'right' ? x0 - w : align === 'center' ? x0 - w / 2 : x0, y, s); return w; };
    K.tick4 = function(cx, cy, s, col, lw){ x.strokeStyle = col || '#fff'; x.lineWidth = lw || s * 0.15; x.lineCap = 'round'; x.lineJoin = 'round'; x.beginPath(); x.moveTo(cx - s * 0.29, cy + s * 0.02); x.lineTo(cx - s * 0.12, cy + s * 0.2); x.lineTo(cx + s * 0.29, cy - s * 0.23); x.stroke(); x.lineCap = 'butt'; x.lineJoin = 'miter'; };
    /* the big green check tile beside a headline */
    K.checkTile4 = function(x0, y0, s){ x.save(); x.translate(x0 + s / 2, y0 + s / 2); x.transform(1, 0, -0.158, 1, 0, 0);
      K.rrect(-s / 2, -s / 2 + 8, s, s, 10); x.fillStyle = 'rgba(0,0,0,.4)'; x.fill(); K.rrect(-s / 2 - 3, -s / 2 - 3, s + 6, s + 6, 12); x.fillStyle = T.cream; x.fill(); K.rrect(-s / 2, -s / 2, s, s, 10); x.fillStyle = GO; x.fill(); x.restore();
      K.tick4(x0 + s / 2, y0 + s / 2, s * 0.8, '#fff', s * 0.12); };
    /* the red brush line under a number or a word (two dry strokes, as on the boards) */
    K.line4 = function(x0, y0, w, h){ x.save(); x.translate(x0, y0); x.scale(w / 60, h / 8); x.strokeStyle = T.red; x.lineCap = 'round';
      x.lineWidth = 3.4; x.beginPath(); x.moveTo(1.5, 5.2); x.bezierCurveTo(10, 2.6, 18, 2.2, 27, 3.4); x.bezierCurveTo(34, 4.4, 41, 6, 48, 5); x.bezierCurveTo(52, 4.4, 55, 3.1, 58, 2.1); x.stroke();
      x.lineWidth = 1.5; x.beginPath(); x.moveTo(3, 6.4); x.bezierCurveTo(12, 5.1, 20, 4.4, 29, 5.4); x.bezierCurveTo(36, 6.2, 42, 7.4, 48, 6.5); x.stroke(); x.restore(); x.lineCap = 'butt'; };
    /* the scorecard: cream paper in an ink outline with a midnight strip (left words, right words in green) and a stripe of the colours given.
       Returns the y where its body starts. Everything drawn after is clipped to the card until K.cardEnd4(). */
    K.card4 = function(A, X, Y, w, h, o){ o = o || {}; var r = 14, sh = o.strip == null ? 52 : o.strip;
      x.save(); x.shadowColor = 'rgba(0,0,0,.8)'; x.shadowBlur = 40; x.shadowOffsetY = 26; K.rrect(X, Y + 20, w, h - 20, r); x.fillStyle = '#000'; x.fill(); x.restore();
      K.rrect(X - 5, Y - 5, w + 10, h + 10, r + 5); x.fillStyle = rgba(T.cream, 0.5); x.fill(); K.rrect(X - 3, Y - 3, w + 6, h + 6, r + 3); x.fillStyle = INK; x.fill();
      x.save(); K.rrect(X, Y, w, h, r); x.clip(); x.fillStyle = PAPER; x.fillRect(X, Y, w, h);
      if(A.tex && A.tex.naturalWidth){ x.save(); x.globalCompositeOperation = 'soft-light'; for(var ty = Y; ty < Y + h; ty += 550) for(var tx = X; tx < X + w; tx += 900) x.drawImage(A.tex, tx, ty, 900, 550); x.restore(); }
      x.fillStyle = INK; x.fillRect(X, Y, w, sh);
      if(o.left) K.caps4(o.left, X + 26, Y + sh / 2 + 7, 21, T.cream, 0.06, '500 SZpx ' + F.mono);
      if(o.right) K.caps4(o.right, X + w - 26, Y + sh / 2 + 8, 22, T.win, 0.22, null, 'right');
      var cols = (o.cols && o.cols.length) ? o.cols : [T.red], n = cols.length, sw = w / n;
      cols.forEach(function(c, i){ x.fillStyle = c; x.beginPath(); x.moveTo(X + i * sw + (i ? 2 : 0), Y + sh); x.lineTo(X + (i + 1) * sw + 2, Y + sh); x.lineTo(X + (i + 1) * sw - 2, Y + sh + 10); x.lineTo(X + i * sw - (i ? 2 : 0), Y + sh + 10); x.closePath(); x.fill();
        if(i){ x.fillStyle = INK; x.beginPath(); x.moveTo(X + i * sw - 2, Y + sh); x.lineTo(X + i * sw + 4, Y + sh); x.lineTo(X + i * sw, Y + sh + 10); x.lineTo(X + i * sw - 6, Y + sh + 10); x.closePath(); x.fill(); } });
      return Y + sh + 10; };
    K.cardEnd4 = function(){ x.restore(); };
    /* the hero number: ink italic on the cream, the red brush line under it */
    K.num4 = function(t, cx, y0, h, maxW){ var size = K.fit(t, 'italic 900 SZpx ' + F.head, Math.round(h * 0.79), maxW, 50); x.font = 'italic 900 ' + size + 'px ' + F.head; x.textAlign = 'center'; x.fillStyle = INK;
      var base = y0 + h / 2 + size * 0.3; x.fillText(t, cx, base); var w = x.measureText(t).width * 0.92; K.line4(cx - w / 2, base + size * 0.06, w, Math.max(12, size * 0.13)); x.textAlign = 'left'; return size; };
    /* scoreboard tiles: [{k: 'Book', v: 'FanDuel', c: colour}] in one midnight band */
    K.tiles4 = function(X, Y, w, h, cells){ x.fillStyle = INK; x.fillRect(X, Y - 3, w, h + 3); var n = cells.length, cw = w / n;
      cells.forEach(function(c, i){ var cx = X + cw * i + cw / 2; if(i){ x.fillStyle = rgba(T.cream, 0.18); x.fillRect(X + cw * i - 1, Y, 2, h); }
        K.caps4(c.k, cx, Y + h * 0.36, Math.round(h * 0.21), T.slate, 0.22, null, 'center');
        var v = String(c.v).toUpperCase(), vs = K.fit(v, 'italic 900 SZpx ' + F.head, Math.round(h * 0.42), cw - 30, 14); x.font = 'italic 900 ' + vs + 'px ' + F.head; x.textAlign = 'center'; x.fillStyle = c.c || T.cream; x.fillText(v, cx, Y + h * 0.82); x.textAlign = 'left'; }); };
    /* ticket rows on the scorecard. item = {name, sel (the stub's big words), res (verified result: replaces HIT), mark: 'win' | 'void' | 'loss' | 'pend',
       sub: a line of small words under the name in place of the wordmark and meter, codes, imgs, wm: wordmark picture or null,
       c1, c2: the team's colours, small: the stub's small line ('LEG 1 OF 4')}; area = {x, y, w, h}; opt = {maxH, slots}.
       A hit is green, a void gold, a miss the boards' muted Pass clay (red is an accent, never a result), a pending leg slate. */
    var MARK4 = {win: {col: GO, fill: GO, g: ['#CFE6D4', '#E4EFDD', '#F3F2E4'], lab: 'Hit'}, void: {col: '#8a6a14', fill: T.void, g: ['#F1E4BE', '#F3ECD6', '#F5F0E2'], lab: 'Void'},
                 loss: {col: '#9a4a3c', fill: '#B9604F', g: ['#EBD6CB', '#EFE2D5', '#F2EADD'], lab: 'Missed'}, pick: {col: INK, fill: INK, g: ['#FBF6EA', '#FBF6EA', '#F6F0E2'], lab: ''}, pend: {col: '#55606a', fill: '#7d8994', g: ['#DFE2DE', '#EAE8DE', '#F3EFE2'], lab: 'Pending'}};
    K.mark4 = function(kind, cx, cy, s){ x.save(); x.lineCap = 'round'; x.lineJoin = 'round'; x.strokeStyle = kind === 'void' ? INK : '#fff'; x.lineWidth = s * 0.12; x.beginPath();
      if(kind === 'win'){ x.restore(); return K.tick4(cx, cy, s, '#fff', s * 0.12); }
      if(kind === 'pick'){ x.strokeStyle = T.cream; x.lineWidth = s * 0.09; x.moveTo(cx - s * 0.2, cy); x.lineTo(cx + s * 0.2, cy); x.moveTo(cx, cy - s * 0.2); x.lineTo(cx, cy + s * 0.2); }
      else if(kind === 'void'){ x.moveTo(cx - s * 0.22, cy); x.lineTo(cx + s * 0.22, cy); }
      else if(kind === 'loss'){ x.moveTo(cx - s * 0.19, cy - s * 0.19); x.lineTo(cx + s * 0.19, cy + s * 0.19); x.moveTo(cx + s * 0.19, cy - s * 0.19); x.lineTo(cx - s * 0.19, cy + s * 0.19); }
      else { x.lineWidth = s * 0.09; x.arc(cx, cy, s * 0.26, 0, 7); x.moveTo(cx, cy - s * 0.15); x.lineTo(cx, cy); x.lineTo(cx + s * 0.11, cy + s * 0.07); }
      x.stroke(); x.restore(); };
    K.legs4 = function(items, area, opt){
      opt = opt || {}; var n = items.length, per = Math.max(n, opt.slots || 0), gap = per <= 5 ? 9 : 7, rh = Math.min(opt.maxH || 90, (area.h - gap * (per - 1)) / per), two = opt.two != null ? !!opt.two : rh >= 70;   /* opt.two: force the two-line row (name over its sub line) on a short row */
      var rail = Math.round(rh * 0.5), anyLogo = items.some(function(l){ return (l.codes || []).length; }), slot = anyLogo ? Math.min(rh * 1.02, 100) : 0, tx0 = rail + (anyLogo ? slot + 18 : 12);
      var sth = Math.round(rh * 0.78), ckw = opt.noMark ? 0 : Math.round(sth * 0.92),   /* opt.noMark: a narrow row keeps the stub but drops its mark tile */
           bsz = Math.round(two ? rh * 0.34 : rh * 0.4), smz = Math.round(two ? rh * 0.18 : 0), stubMax = area.w * 0.46, stw = 0;
      items.forEach(function(l){ var se = String(l.sel || '').toUpperCase(); bsz = Math.min(bsz, K.fit(se || ' ', 'italic 900 SZpx ' + F.head, bsz, stubMax - ckw - 36, 15)); });
      items.forEach(function(l){ x.font = 'italic 900 ' + bsz + 'px ' + F.head; var a = x.measureText(String(l.sel || '').toUpperCase()).width, b = 0; if(smz){ x.font = '700 ' + smz + 'px ' + F.cond; b = K.sw(String(l.small || '').toUpperCase(), smz * 0.14); } stw = Math.max(stw, Math.max(a, b) + 36 + ckw); });
      var anySel = items.some(function(l){ return l.sel; }); if(!anySel) stw = ckw;
      var nsz = Math.round(Math.min(rh * 0.48, 50)), textMax = area.w - tx0 - stw - 12 - 18;
      var resz = Math.round(two ? rh * 0.21 : rh * 0.36);
      items.forEach(function(l){ var nm = String(l.name).toUpperCase(), extra = 0; if(!two && l.res){ x.font = '700 ' + resz + 'px ' + F.cond; extra = K.sw(String(l.res).toUpperCase(), resz * 0.12) + 16; }
        nsz = Math.min(nsz, K.fit(nm, '700 SZpx ' + F.cond, nsz, textMax - extra, 16)); });
      (opt.fit || []).forEach(function(nm){ nsz = Math.min(nsz, K.fit(String(nm).toUpperCase(), '700 SZpx ' + F.cond, nsz, textMax, 16)); });   /* opt.fit: names in a sister column, so both columns set one size */
      var used = n * (rh + gap) - gap;
      items.forEach(function(l, j){ var X = area.x, y = area.y + j * (rh + gap), cy = y + rh / 2, M = MARK4[l.mark] || MARK4.win, vd = l.mark === 'void', hit = M === MARK4.win, col = M.col;
        x.save(); K.rrect(X, y, area.w, rh, 7); x.clip();
        var g = x.createLinearGradient(X, 0, X + area.w, 0); g.addColorStop(0, M.g[0]); g.addColorStop(0.55, M.g[1]); g.addColorStop(1, M.g[2]);
        x.fillStyle = g; x.fillRect(X, y, area.w, rh);
        var c1 = l.c1 || (l.mark && !hit || opt.kindRail ? M.fill : INK), c2 = l.c2 || (opt.kindRail ? INK : T.slate); x.fillStyle = c1; x.beginPath(); x.moveTo(X, y); x.lineTo(X + rail * 0.64, y); x.lineTo(X + rail * 0.46, y + rh); x.lineTo(X, y + rh); x.closePath(); x.fill();
        x.fillStyle = c2; x.beginPath(); x.moveTo(X + rail * 0.64, y); x.lineTo(X + rail * 0.9, y); x.lineTo(X + rail * 0.72, y + rh); x.lineTo(X + rail * 0.46, y + rh); x.closePath(); x.fill();
        var codes = l.codes || [], imgs = l.imgs || [];
        if(codes.length){ var lx = X + rail + 2, each = slot / codes.length, lh = rh * 0.8;
          codes.forEach(function(cd, q){ var im = imgs[q], ccx = lx + each * q + each / 2;
            if(im && im.naturalWidth){ var w2 = Math.min(lh * im.naturalWidth / im.naturalHeight, each * 0.95), h2 = w2 * im.naturalHeight / im.naturalWidth; x.drawImage(im, ccx - w2 / 2, cy - h2 / 2, w2, h2); }
            else { var bs = Math.min(lh, each * 0.8); x.strokeStyle = rgba(INK, 0.55); x.lineWidth = 2; K.rrect(ccx - bs * 0.55, cy - bs * 0.32, bs * 1.1, bs * 0.64, 5); x.stroke(); x.fillStyle = INK; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '700 ' + Math.round(bs * 0.34) + 'px ' + F.cond; x.fillText(String(cd).toUpperCase().slice(0, 4), ccx, cy + 1); x.textBaseline = 'alphabetic'; x.textAlign = 'left'; } }); }
        var nm = String(l.name).toUpperCase(), tx = X + tx0, lab = String(l.res || M.lab).toUpperCase(); x.fillStyle = INK; x.font = '700 ' + nsz + 'px ' + F.cond; x.textAlign = 'left';
        if(two && l.sub){ x.fillText(nm, tx, y + rh * 0.5); var sb = String(l.sub).toUpperCase(), sz2 = K.fit(sb, '700 SZpx ' + F.cond, resz, textMax, 11, 0.1); x.font = '700 ' + sz2 + 'px ' + F.cond; x.fillStyle = '#4d5a55'; K.sdraw(sb, tx, y + rh * 0.8, sz2 * 0.1); }
        else if(two){ var nb = y + rh * 0.5; x.fillText(nm, tx, nb); var my = y + rh * 0.76, mx = tx;
          if(l.wm && l.wm.naturalWidth){ var wh = rh * 0.22, ww = wh * l.wm.naturalWidth / l.wm.naturalHeight; if(ww > 140){ ww = 140; wh = ww * l.wm.naturalHeight / l.wm.naturalWidth; } x.drawImage(l.wm, tx, my - wh / 2, ww, wh); mx = tx + ww + 12; }
          var bw = rh * 0.16, bh = rh * 0.2; for(var q2 = 0; q2 < 5; q2++){ x.save(); x.translate(mx + q2 * (bw + 4) + bw / 2, my); x.transform(1, 0, -0.25, 1, 0, 0); if(!hit){ x.strokeStyle = col; x.lineWidth = 2; x.strokeRect(-bw / 2 + 1, -bh / 2 + 1, bw - 2, bh - 2); } else { x.fillStyle = GO; x.fillRect(-bw / 2, -bh / 2, bw, bh); } x.restore(); }
          x.font = '700 ' + resz + 'px ' + F.cond; x.fillStyle = col; var lx2 = mx + 5 * (bw + 4) + 8, lmax = X + area.w - stw - 12 - 12 - lx2, ls = resz; while(ls > 11 && K.sw(lab, ls * 0.16) > lmax){ ls -= 1; x.font = '700 ' + ls + 'px ' + F.cond; } K.sdraw(lab, lx2, my + ls * 0.36, ls * 0.16); }
        else { var by = cy + nsz * 0.36; x.fillText(nm, tx, by); if(l.res || (!hit && M.lab)){ var ex = tx + x.measureText(nm).width + 16; x.font = '700 ' + resz + 'px ' + F.cond; x.fillStyle = col; K.sdraw(lab, ex, by, resz * 0.12); } }
        x.restore();
        /* the ticket stub: what the leg was, a perforation, the green check (a void leg: gold, a dash) */
        if(stw > 0){ var sx = X + area.w - 12 - stw, sy = cy - sth / 2; x.fillStyle = rgba(INK, 0.16); K.rrect(sx, sy + 4, stw, sth, 6); x.fill();
        K.rrect(sx - 2.5, sy - 2.5, stw + 5, sth + 5, 8); x.fillStyle = col; x.fill(); x.save(); K.rrect(sx, sy, stw, sth, 6); x.clip(); x.fillStyle = STUB; x.fillRect(sx, sy, stw, sth);
        x.fillStyle = M.fill; x.fillRect(sx + stw - ckw, sy, ckw, sth);
        if(ckw){ if(hit) K.tick4(sx + stw - ckw / 2, cy, sth * 0.72, '#fff', sth * 0.085); else K.mark4(l.mark, sx + stw - ckw / 2, cy, sth * 0.8); }
        if(anySel){ x.strokeStyle = rgba(INK, 0.35); x.lineWidth = 2.5; if(ckw){ x.setLineDash([7, 5]); x.beginPath(); x.moveTo(sx + stw - ckw - 1, sy); x.lineTo(sx + stw - ckw - 1, sy + sth); x.stroke(); x.setLineDash([]); }
          var se = String(l.sel || '').toUpperCase(); x.fillStyle = col; x.font = 'italic 900 ' + bsz + 'px ' + F.head;
          if(smz){ x.fillText(se, sx + 18, cy + sth * 0.3); x.font = '700 ' + smz + 'px ' + F.cond; x.fillStyle = '#4d5a55'; K.sdraw(String(l.small || '').toUpperCase(), sx + 18, cy - sth * 0.16, smz * 0.14); } else x.fillText(se, sx + 18, cy + bsz * 0.36); }
        x.restore(); } });
      return {bottom: area.y + used, type: nsz, sel: bsz, rh: rh, one: !two, stub: stw};
    };
    /* responsible gambling line, on every betting graphic */
    K.rg = function(y, pre){ var t = (pre ? pre + ' \u00b7 ' : '') + RG; x.font = '500 19px ' + F.cond; x.fillStyle = rgba(T.slate, 0.85); x.textAlign = 'center'; K.sdraw(t, (W - K.sw(t, 1.5)) / 2, y, 1.5); };
    return K;
  }
  /* frame: a picture the page took of one of its own cards (html2canvas), set in the brand frame - backdrop, the owner's lockup, the
     title on the red brush, the card in the scorecard's edge, the tab + site footer, the 21+ line. o = {title, tag, site, story};
     A = {lockup, tex, brush} from load(). Feed: 1080 wide, as tall as the card needs. Story: 1080 x 1920, the card scaled to fit. */
  function frame(src, o, A){
    o = o || {}; A = A || {}; var W = 1080, pad = 54, title = String(o.title || '').toUpperCase(), story = !!o.story;
    var hy = story ? 96 : 18, lw = story ? 500 : 380, lh = A.lockup && A.lockup.naturalWidth ? lw * A.lockup.naturalHeight / A.lockup.naturalWidth : 0;
    var py = hy + lh + (title ? (story ? 90 : 66) : 0), y0 = py + (title ? (story ? 90 : 72) : 24), foot = story ? 300 : 200;
    var maxW = W - pad * 2, k = maxW / src.width, H;
    if(story){ H = 1920; k = Math.min(k, (H - foot - y0) / src.height); } else H = Math.round(y0 + src.height * k + foot);
    var cw = src.width * k, ch = src.height * k, cx = (W - cw) / 2, cy = story ? y0 + Math.max(0, (H - foot - y0 - ch) / 2) : y0;
    var c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), K = kit(x, hash('frame|' + title + '|' + (o.tag || '')), W, H);
    /* owner 12/17 (every graphic in the Matchup Boards look): the midnight ground, the lockup and the title in heavy italic on his brush,
       left-set; the page's card in the scorecard's edge (cream hairline, ink border, a red stripe over it); the week on the brush. */
    K.ground4(A); K.header(A.lockup, hy, lw, 48 + lw / 2);
    if(o.tag) K.caps4(o.tag, W - 64, hy + lh * 0.56, story ? 30 : 26, T.red, 0.24, null, 'right');
    if(title) K.head4(A, title, 56, py + (story ? 40 : 34), story ? 104 : 88, W - 130);
    x.save(); x.shadowColor = 'rgba(0,0,0,.8)'; x.shadowBlur = 40; x.shadowOffsetY = 22; K.rrect(cx, cy + 16, cw, ch - 16, 15); x.fillStyle = '#000'; x.fill(); x.restore();
    K.rrect(cx - 6, cy - 6, cw + 12, ch + 12, 20); x.fillStyle = rgba(T.cream, 0.5); x.fill(); K.rrect(cx - 4, cy - 4, cw + 8, ch + 8, 18); x.fillStyle = T.midnight; x.fill();
    x.save(); K.rrect(cx, cy, cw, ch, 15); x.clip(); x.imageSmoothingQuality = 'high'; x.drawImage(src, cx, cy, cw, ch); x.fillStyle = T.red; x.fillRect(cx, cy, cw, 6); x.restore();
    K.footer3(A, o.tag || '', H - (story ? 236 : 150), o.site || 'betsweep.co', story ? {wx: 64, ww: 340, ux: 620, fs: 56} : {wx: 64, ww: 290, ux: 600, fs: 48});
    K.rg(story ? H - 90 : H - 24);
    c.__card = [Math.round(cx), Math.round(cy), Math.round(cw), Math.round(ch)];   // where the card sits (tests/page_fold.py)
    return c; }
  window.bsGfx = {T: T, F: F, SIZES: {"portrait": [1080, 1350], "square": [1080, 1080], "landscape": [1600, 900], "story": [1080, 1920]}, V3: {"plate": "/s/brand/series/plate.jpg", "mid": "/s/brand/series/mid.jpg", "brush": "/s/brand/series/brush.webp", "lockup": "/s/brand/series/lockup.webp", "torntl": "/s/brand/series/torn-tl.webp", "tornbr": "/s/brand/series/torn-br.webp", "grain": "/s/brand/series/grain.jpg", "cashed": "/s/brand/series/cashed.webp"}, TC: {"ARI":"#97233F","ATL":"#A71930","BAL":"#241773","BUF":"#00338D","CAR":"#0085CA","CHI":"#0B162A","CIN":"#FB4F14","CLE":"#311D00","DAL":"#003594","DEN":"#FB4F14","DET":"#0076B6","GB":"#203731","HOU":"#03202F","IND":"#002C5F","JAX":"#006778","KC":"#E31837","LV":"#000000","LAC":"#0080C6","LA":"#003594","MIA":"#008E97","MIN":"#4F2683","NE":"#002244","NO":"#D3BC8D","NYG":"#0B2265","NYJ":"#125740","PHI":"#004C54","PIT":"#FFB612","SF":"#AA0000","SEA":"#002244","TB":"#D50A0A","TEN":"#0C2340","WAS":"#5A1414"}, kit: kit, load: load, rnd: rnd, hash: hash, rgba: rgba, frame: frame};
})();