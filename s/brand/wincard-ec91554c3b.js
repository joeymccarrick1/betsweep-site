(function(){
  var HMT = ["ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE", "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC", "LA", "LAC", "LV", "MIA", "MIN", "NE", "NO", "NYG", "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS"], SHORT = {"Passing Yards":"Pass yds","Rushing Yards":"Rush yds","Receiving Yards":"Rec yds","Receptions":"Rec","Longest Reception":"Long rec","Anytime TD":"Anytime TD","Rush + Rec Yards":"Rush+rec yds","Passing TDs":"Pass TDs","Interceptions":"INTs","Completions":"Completions","Rush Attempts":"Rush att"}, COL = {"ARI":["#97233F","#000000"],"ATL":["#A71930","#000000"],"BAL":["#241773","#9E7C0C"],"BUF":["#00338D","#C60C30"],"CAR":["#0085CA","#101820"],"CHI":["#0B162A","#C83803"],"CIN":["#FB4F14","#000000"],"CLE":["#311D00","#FF3C00"],"DAL":["#003594","#869397"],"DEN":["#FB4F14","#002244"],"DET":["#0076B6","#B0B7BC"],"GB":["#203731","#FFB612"],"HOU":["#03202F","#A71930"],"IND":["#002C5F","#A2AAAD"],"JAX":["#006778","#D7A22A"],"KC":["#E31837","#FFB81C"],"LV":["#000000","#A5ACAF"],"LAC":["#0080C6","#FFC20E"],"LA":["#003594","#FFA300"],"MIA":["#008E97","#FC4C02"],"MIN":["#4F2683","#FFC62F"],"NE":["#002244","#C60C30"],"NO":["#D3BC8D","#101820"],"NYG":["#0B2265","#A71930"],"NYJ":["#125740","#000000"],"PHI":["#004C54","#A5ACAF"],"PIT":["#FFB612","#101820"],"SF":["#AA0000","#B3995D"],"SEA":["#002244","#69BE28"],"TB":["#D50A0A","#34302B"],"TEN":["#0C2340","#4B92DB"],"WAS":["#5A1414","#FFB612"]};
  function dec(o){ o = +o; return o > 0 ? 1 + o / 100 : o < 0 ? 1 + 100 / (-o) : 0; }
  function am(o){ o = Math.round(+o); var t = String(Math.abs(o)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); return (o > 0 ? '+' : '-') + t; }
  function team(t){ var k = ({WSH: 'WAS', LAR: 'LA'})[t] || t; return k && HMT.indexOf(k) >= 0 ? k.toLowerCase() : ''; }
  function parts(k, ln){ var q = String(k).split('|'), pl = q[0], m = q[1] || '', n = q[2];
    if(m === 'Moneyline') return {name: pl.replace(/\s+ML$/i, ''), sel: 'Moneyline'};
    if(m === 'Spread' || m === 'Total') return {name: pl, sel: m};
    if(m === 'First TD') return {name: pl, sel: 'first TD'}; if(m === 'Anytime TD' || m === 'Either TD') return {name: pl, sel: 'anytime TD'};
    if(m === '2+ TD' || m === '3+ TD') return {name: pl, sel: m};
    var u = /^Under /.test(m), base = u ? m.slice(6) : m, ms = String(SHORT[base] || base).toLowerCase().replace(/\btds\b/, 'TDs').replace(/\bints\b/, 'INTs');
    return {name: pl, sel: ms + ' ' + (u ? 'under ' + (ln != null ? ln : (+n - 0.5)) : n + '+')}; }
  function words(k, ln){ var q = String(k).split('|'), p = parts(k, ln); return /^(Moneyline|Spread|Total)$/.test(q[1] || '') ? q[0] : p.name + ' ' + p.sel; }
  function money(v){ if(v == null || v === '') return ''; if(typeof v === 'string' && /[^0-9.]/.test(v)) return v; return '$' + (+v).toFixed(2); }
  /* Only a verified winner is CASHED: a slip with a lost leg, or one the caller marks unsettled, draws nothing */
  function card(o, btn){
    if(!window.bsGfx) return null;
    var all = (o.legs || []).filter(function(l){ return l && (l.t || l.name || l.k); }); if(!all.length) return null;
    if(o.settled === false || all.some(function(l){ return /^(lost|loss|miss|open|pending)$/i.test(String(l.st || '')); })) return null;
    if(btn) btn.disabled = true;
    var ls = all.map(function(l){ var p = l.name ? {name: l.name, sel: l.sel || ''} : l.k ? parts(l.k, l.ln) : {name: l.t, sel: ''}, vd = /^(void|push)$/i.test(String(l.st || ''));
      return {name: String(p.name || '').trim(), sel: String(p.sel || '').trim(), res: String(l.res || (vd ? 'Void' : '')).trim(), tm: l.tm || '', tm2: l.tm2 || '', logo: l.logo || '',
              nfl: String(l.sp || o.sport || 'nfl').toLowerCase() === 'nfl', mark: vd ? 'void' : 'win',
              line: l.t ? String(l.t) : (l.k ? words(l.k, l.ln) : (p.name + (p.sel ? ' ' + p.sel : '')))}; });
    var story = o.shape ? o.shape === 'story' : o.share !== false, DY = story ? 235 : 0;   /* 12/30 (owner "Looks great" on the sample): a story is the same drawing on a taller ground */
    var G = window.bsGfx, T = G.T, F = G.F, W = 1080, H = story ? 1920 : 1350, base = o.base || '', price = +o.price || 0;
    var won = ls.filter(function(l){ return l.mark === 'win'; }).length, big = price ? am(price) : won + ' FOR ' + won;
    var nm = String(o.name || '').trim(), hasName = nm && !/^(slip|my slip|builder slip)\b/i.test(nm), named = hasName && o.showName !== false;
    var bet = o.bet ? String(o.bet) : ls.length === 1 ? 'Straight bet' : ls.length + '-leg ' + (o.sgp ? 'same game parlay' : 'parlay');
    var sub = [o.book || '', bet].filter(Boolean).join(' \u00b7 ');
    var tag = String(o.tag || (o.week ? 'Week ' + o.week : '') || o.event || o.date || '').trim(), segs = String(o.note || '').split(' \u00b7 ').map(function(s){ return s.trim(); }).filter(Boolean);
    if(!tag && segs.length) tag = segs.shift(); var extra = segs.filter(function(s){ return s.toUpperCase() !== tag.toUpperCase(); }).join(' \u00b7 ');
    /* wager and payout only when the caller gives both (a payout is never worked out here) - and, 12/22 (owner "work on ALL items", M9:
       "Hide balance, wager ..."), only on the owner's own tool (share: false) or when the visitor turned the switch on in "Share this
       picture?" (sharepic.py). o.money is the caller's own stake-and-return words ("$10.00 -> $74.00"), under the same switch: off unless asked. */
    var mayPay = o.share === false || o.showMoney === true;
    var pay = mayPay && (o.wager != null && o.wager !== '' && o.payout != null && o.payout !== '') ? 'WAGER ' + money(o.wager) + '  \u00b7  PAID ' + money(o.payout) : '';
    if(!pay && mayPay && o.money) pay = String(o.money);
    var note = String(o.note || (o.week ? 'Week ' + o.week : ''));
    /* every leg is shown: up to eight to a picture, and a longer slip runs over as many pictures as it needs, evenly */
    var pages = Math.ceil(ls.length / 8), per = Math.ceil(ls.length / pages), chunks = [];
    for(var p0 = 0; p0 < ls.length; p0 += per) chunks.push(ls.slice(p0, p0 + per));
    var seed = G.hash(JSON.stringify([price, ls.map(function(l){ return l.line; }), o.week || '', nm]));
    var canv = [];

    function draw(A){
      var start = 0;
      chunks.forEach(function(rows, pi){
        var c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d'), K = G.kit(x, seed + pi, W, H);
        /* 12/17 (owner, on the board-look sample: "I like it! Let's use that."): the Matchup Boards' look. Midnight and his grain, his lockup
           top left, CASHED in heavy italic on his red brush beside a green check, then the scorecard: the price in ink, book / bet / result
           tiles, and a ticket row per leg (gfx.py v4). The 12/15 plate, lights, torn paper and cut lettering are no longer drawn. */
        var cmp = per >= 5, hs = cmp ? 0.8 : 1;
        K.ground4(A); x.save(); x.translate(0, DY); var lh = K.header3(A, 22, 330, 48 + 165);
        K.caps4('Winning slip' + (pages > 1 ? ' \u00b7 ' + (pi + 1) + ' of ' + pages : ''), W - 64, 96, 30, T.red, 0.24, null, 'right');
        var hsz = Math.round(214 * hs), hb = cmp ? 296 : 336, hw = K.head4(A, 'CASHED', 56, hb, hsz, 760), ts = Math.round(150 * hs);
        K.checkTile4(W - 70 - ts, hb - hsz * 0.72 + (hsz * 0.72 - ts) / 2, ts);
        var lines = [pay, extra].filter(Boolean), CX = 54, CW = W - 108, top = cmp ? 344 : 410, maxBot = 1172 - lines.length * 40, tl = cmp ? 72 : 86, pad = cmp ? 12 : 16;
        var avail = maxBot - top - 62 - tl - pad * 2, phMin = cmp ? 112 : 150, phMax = per <= 2 ? 300 : per <= 3 ? 240 : 190, gap = per <= 5 ? 9 : 7;
        var rh = Math.min(per <= 2 ? 130 : per <= 3 ? 104 : 90, (avail - phMin - gap * (per - 1)) / per), need = per * (rh + gap) - gap, ph = Math.max(phMin, Math.min(phMax, avail - need));
        var ch = 62 + ph + tl + pad * 2 + rows.length * (rh + gap) - gap, slack = (pages > 1 ? 0 : Math.max(0, maxBot - top - ch)); top += Math.round(slack * 0.35);
        var items = rows.map(function(l, j){ var codes = [l.tm, l.tm2].filter(Boolean), keys = codes.map(function(cd){ return l.nfl ? team(cd) : ''; }), imgs = keys.map(function(k){ return k ? A['t:' + k] : null; });
          var k0 = keys.length === 1 ? keys[0] : '', cc = k0 ? COL[k0.toUpperCase()] : null;
          if(l.logo && A['u:' + l.logo]){ codes = ['x']; imgs = [A['u:' + l.logo]]; }
          return {name: l.name, sel: l.sel, res: l.res && l.mark !== 'void' ? l.res : '', mark: l.mark, codes: codes, imgs: imgs, wm: k0 ? A['w:' + k0] : null, c1: cc ? cc[0] : '', c2: cc ? cc[1] : '', small: 'Leg ' + (start + j + 1) + ' of ' + ls.length}; });
        var cols = []; items.forEach(function(it){ if(it.c1 && cols.indexOf(it.c1) < 0) cols.push(it.c1); });
        var stripL = [named ? nm : (o.week && String(o.sport || 'nfl').toLowerCase() === 'nfl' && !o.tag ? 'NFL' : ''), tag].filter(Boolean).join(' \u00b7 ');
        var voids = ls.length - won, stripR = price ? won + ' for ' + won + (voids ? ' \u00b7 ' + voids + ' void' : '') : '';
        var y0 = K.card4(A, CX, top, CW, ch, {left: stripL, right: stripR, cols: cols});
        K.num4(big, W / 2, y0, ph, CW - 120);
        K.tiles4(CX, y0 + ph, CW, tl, [o.book ? {k: 'Book', v: o.book} : null, {k: 'Bet', v: bet}, {k: 'Result', v: 'Cashed', c: T.win}].filter(Boolean));
        var rr = K.legs4(items, {x: CX + 14, y: y0 + ph + tl + pad, w: CW - 28, h: rows.length * (rh + gap) - gap}, {maxH: rh, slots: rows.length});
        K.cardEnd4();
        lines.forEach(function(s, q){ var es = K.fit(s, '600 SZpx ' + F.cond, 30, W - 200, 18); x.font = '600 ' + es + 'px ' + F.cond; x.fillStyle = q === 0 && pay ? T.win : T.cream; x.textAlign = 'center'; x.fillText(s, W / 2, top + ch + 46 + q * 38); });
        x.textAlign = 'left'; K.footer3(A, tag, 1196, 'betsweep.co', {wx: 64, ww: 300, ux: 620, fs: 50}); K.rg3(1330, 14); x.restore();
        c.__logos = Object.keys(A).filter(function(k){ return /^t:/.test(k) && A[k] && A[k].naturalWidth; }).map(function(k){ return k.slice(2); });
        c.__wms = Object.keys(A).filter(function(k){ return /^w:/.test(k) && A[k] && A[k].naturalWidth; }).map(function(k){ return k.slice(2); });
        c.__says = {big: big, name: named ? nm : '', sub: sub, legs: rows.map(function(l){ return l.line; }), rows: rows.map(function(l){ return {name: l.name, sel: l.sel, res: l.res, mark: l.mark}; }),
                    more: 0, note: note, tag: tag, extra: extra, pay: pay, type: rr.type, rh: rr.rh, logo: lh > 0, page: pi + 1, pages: pages, strip: [stripL, stripR], card: [CX, top + DY, CW, ch], look: 'board', shape: story ? 'story' : 'post'};
        start += rows.length; canv.push(c); });
      var c0 = canv[0]; c0.__pages = canv;
      /* the first picture answers for the slip: every leg, across its pages */
      c0.__says = Object.assign({}, c0.__says, {legs: ls.map(function(l){ return l.line; }), rows: ls.map(function(l){ return {name: l.name, sel: l.sel, res: l.res, mark: l.mark}; })});
      window.__bsWinCard = c0;
      if(o.share === false && !o.__files){ if(btn) btn.disabled = false; return; }
      Promise.all(canv.map(function(cv, k){ return new Promise(function(ok){ var qs = [0.95, 0.92, 0.88, 0.84]; (function go(i){ cv.toBlob(function(b){ if(b && b.size > 600000 && i < qs.length - 1) return go(i + 1);
        ok(b ? new File([b], 'betsweep-cashed-' + (o.file || 'w' + (o.week || '')) + (story ? '-story' : '') + (canv.length > 1 ? '-' + (k + 1) : '') + '.jpg', {type: 'image/jpeg'}) : null); }, 'image/jpeg', qs[i]); })(0); }); }))
      .then(function(fs){ if(btn) btn.disabled = false; fs = fs.filter(Boolean); if(o.__files) return o.__files(fs); if(!fs.length) return;
        /* 12/22 (M9): the picture is looked at and agreed to before it leaves the page; the stake and the slip's own name are the visitor's to add or drop */
        if(window.bsShare){ var opts = []; if(o.money || (o.wager != null && o.wager !== '' && o.payout != null && o.payout !== '')) opts.push({k: 'money', t: 'Show what I bet and what it paid', on: false});
          if(hasName) opts.push({k: 'name', t: 'Show my slip\u2019s name', on: o.showName !== false});
          window.bsShare.pic(fs, {title: 'Cashed on BetSweep', text: 'Cashed ' + big + ' - betsweep.co', shows: 'the price, the book and every winning leg' + (named ? ', and the name you gave the slip' : ''), opts: opts, sizes: [{k: 'story', t: 'Story'}, {k: 'post', t: 'Post'}], size: story ? 'story' : 'post',
            redraw: function(st){ return new Promise(function(ok){ card(Object.assign({}, o, {showMoney: !!st.money, showName: st.name !== false, shape: st.size || 'story', share: true, __files: ok}), null); }); }}).then(function(how){
              try { if(window.bsTrack) window.bsTrack('win_share', {how: how, shape: (window.__bsWinCard && window.__bsWinCard.__says || {}).shape || null, from: o.from || location.pathname, legs: ls.length}); } catch(e){} }); return; }
        try { if(navigator.canShare && navigator.canShare({files: fs})){ navigator.share({files: fs, title: 'Cashed on BetSweep', text: 'Cashed ' + big + ' - betsweep.co'}).catch(function(){}); return; } } catch(e){}
        fs.forEach(function(f){ var a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); }); });
    }
    /* the owner's lockup and grain, and the legs' team logos (a logo that will not load is left out, its team's code shown instead) */
    var src = {lockupOld: base + '/s/brand/wordmark-lockup.png', tex: base + '/s/brand/texture.png'}; for(var k3 in (G.V3 || {})) src[k3] = base + G.V3[k3];
    ls.forEach(function(l){ if(l.logo) src['u:' + l.logo] = l.logo; if(l.nfl) [l.tm, l.tm2].forEach(function(cd){ var k = team(cd); if(k) src['t:' + k] = base + '/s/nfl/' + k + '-l.webp'; });
      /* the team's wordmark (the owner's file, only ever on cream) for a leg with one team */
      if(l.nfl && l.tm && !l.tm2 && !l.logo){ var kw = team(l.tm); if(kw) src['w:' + kw] = base + '/s/wm/' + kw + '.webp'; } });
    var holder = document.createElement('canvas'); holder.width = W; holder.height = H; window.__bsWinCard = null;
    G.load(src, draw);
    return holder;
  }
  window.bsWin = {card: card, words: words, parts: parts, team: team, dec: dec, am: am};
})();