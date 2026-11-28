"""wincard.py - the "Share the win" picture, one text for every page that offers it.

Owner 11/10 (deep dive): "win cards to share when a slip hits" - the Live page draws a 1080x1350 picture on a canvas when a slip
cashes: CASHED, the ticket price, each leg with its tick, the stake and return when the visitor typed them, the wordmark. 11/28 it
got the legs' team logos (the owner's logo files). Owner 11/28 8:34 AM, of four things offered: "Yes all of them" - one was the
same picture from My BetSweep, for a winner of any week.

So the drawing lives here and both pages call it:

  window.bsWin.card(o, btn)      draws the picture and hands it to the phone's share sheet (saved as a PNG where the sheet takes no
                                 files). o = {price: American odds or 0, name, legs: [{t: words, tm: team code or ''}], note, week}
                                 price 0 (a ticket whose price is not on record, or one with a pushed leg, whose price was not what
                                 it paid) -> the big line reads "3 FOR 3" instead of a price the slip did not pay.
  window.bsWin.words(key, ln)    a leg in the picture's words, from its slip key ("Aaron Jones|Receiving Yards|5" -> "Aaron Jones
                                 rec yds 5+"). The short market names are the Parlay Builder's own table (SHORT in build_builder.py,
                                 read from its source at build so there is one table); ln is the real line of an under.
  window.bsWin.team(code)        the logo file's name for a team code ('LAR' -> 'la'), or '' when there is no such logo

The canvas is left on window.__bsWinCard for the tests, with what it drew (`__says`) and which logos made it (`__logos`).

Nothing here reads the page: the caller says what the slip was. Live's adapter is build_live.winCard(); My BetSweep's is in
account.ME_JS (a winner graded from the week's box score, its legs' teams from the same list its rows use).
"""
import ast, json, os, re
import helmets as HM
HERE = os.path.dirname(os.path.abspath(__file__))


def short_names():
    """the builder's short market names ("Receiving Yards" -> "Rec yds"), from its source: one table, not a copy"""
    src = open(os.path.join(HERE, "build_builder.py"), encoding="utf-8").read()
    m = re.search(r"^SHORT = (\{.*\})\s*$", src, re.M)
    if not m: raise ValueError("build_builder.py has no SHORT table for the win picture's words")
    return ast.literal_eval(m.group(1))


WIN_JS = r"""(function(){
  var HMT = __HM_TEAMS__, SHORT = __SHORT__;
  function dec(o){ o = +o; return o > 0 ? 1 + o / 100 : o < 0 ? 1 + 100 / (-o) : 0; }
  function am(o){ o = Math.round(+o); var t = String(Math.abs(o)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); return (o > 0 ? '+' : '-') + t; }
  function team(t){ var k = ({WSH: 'WAS', LAR: 'LA'})[t] || t; return k && HMT.indexOf(k) >= 0 ? k.toLowerCase() : ''; }
  function words(k, ln){ var q = String(k).split('|'), pl = q[0], m = q[1] || '', n = q[2];
    if(m === 'Moneyline' || m === 'Spread' || m === 'Total') return pl;
    if(m === 'First TD') return pl + ' first TD'; if(m === 'Anytime TD' || m === 'Either TD') return pl + ' anytime TD'; if(m === '2+ TD' || m === '3+ TD') return pl + ' ' + m;
    var u = /^Under /.test(m), base = u ? m.slice(6) : m, ms = String(SHORT[base] || base).toLowerCase().replace(/\btds\b/, 'TDs').replace(/\bints\b/, 'INTs');
    return pl + ' ' + ms + ' ' + (u ? 'under ' + (ln != null ? ln : (+n - 0.5)) : n + '+'); }
  function card(o, btn){
    var ls = (o.legs || []).filter(function(l){ return l && l.t; }); if(!ls.length) return null; if(btn) btn.disabled = true;
    var price = +o.price || 0, W = 1080, H = 1350, pad = 84, c = document.createElement('canvas'); c.width = W; c.height = H; var x = c.getContext('2d');
    var brand = "'Barlow','Barlow Condensed',sans-serif", disp = "'Barlow Condensed','IBM Plex Sans',sans-serif", body = "'IBM Plex Sans',system-ui,sans-serif";
    var big = price ? am(price) : ls.length + ' FOR ' + ls.length, note = String(o.note || (o.week ? 'Week ' + o.week : ''));
    function fit(txt, font, size, max, min){ do { x.font = font.replace('SZ', size); if(x.measureText(txt).width <= max) break; size -= 2; } while(size > min); return size; }
    function draw(logo){
      x.fillStyle = '#0e1820'; x.fillRect(0, 0, W, H);
      x.save(); x.translate(W / 2, 318); x.rotate(-0.045); x.fillStyle = '#d7332a'; x.beginPath(); x.moveTo(-470, -118); x.lineTo(486, -132); x.lineTo(468, 112); x.lineTo(-488, 124); x.closePath(); x.fill(); x.restore();
      x.fillStyle = '#efe9da'; x.textAlign = 'center'; x.textBaseline = 'middle';
      x.font = "italic 800 216px " + brand; x.save(); x.translate(W / 2, 322); x.rotate(-0.045); x.fillText('CASHED', 0, 0); x.restore();
      x.textBaseline = 'alphabetic'; x.font = "800 150px " + disp; x.fillText(big, W / 2, 590);
      var nm = String(o.name || '').trim(), named = nm && !/^(slip|my slip|builder slip)\b/i.test(nm); if(named){ var ns = fit(nm, "italic 800 SZpx " + brand, 54, W - 2 * pad, 34); x.font = "italic 800 " + ns + "px " + brand; x.fillStyle = '#97a5b3'; x.fillText(nm, W / 2, 664); }
      var n = Math.min(ls.length, 9), top = 742, room = 1120 - top, step = Math.min(104, room / n), fs = Math.max(30, Math.min(58, step * 0.56)); x.textAlign = 'left';
      /* one column for the logos, as wide as the widest allowed, so every leg's words start on the same line (a total has no logo and leaves its place empty) */
      var lcol = ls.slice(0, n).some(function(l){ var g = LG[team(l.tm)]; return g && g.naturalWidth; }) ? fs * 0.92 * 1.5 + 18 : 0, lx0 = pad + 62 + lcol;
      /* and one size of type for the legs: the size the longest one needs (each leg used to be fitted alone, so a long name sat smaller than its neighbours) */
      var sz = ls.slice(0, n).reduce(function(a, l){ return Math.min(a, fit(l.t, "600 SZpx " + body, fs, W - pad - lx0 - 8, 24)); }, fs);
      ls.slice(0, n).forEach(function(l, i){ var y = top + i * step + step * 0.62;
        x.fillStyle = '#5fcf93'; x.font = "800 " + fs + "px " + disp; x.fillText('✓', pad, y);
        /* the leg's team logo after the tick (the owner's logo files, the dark-background set): a player's team, or the side of a moneyline or spread */
        var lg = LG[team(l.tm)]; if(lg && lg.naturalWidth){ var lh2 = fs * 0.92, lw2 = Math.min(lh2 * lg.naturalWidth / lg.naturalHeight, lh2 * 1.5); x.drawImage(lg, pad + 62 + (lcol - 18 - lw2) / 2, y - lh2 * 0.82, lw2, lh2); }
        x.font = "600 " + sz + "px " + body; x.fillStyle = '#efe9da'; x.fillText(l.t, lx0, y); });
      if(ls.length > n){ x.fillStyle = '#97a5b3'; x.font = "500 30px " + body; x.fillText('+ ' + (ls.length - n) + ' more', pad + 62, top + n * step + 30); }
      x.strokeStyle = '#2a3b4b'; x.lineWidth = 2; x.beginPath(); x.moveTo(pad, 1168); x.lineTo(W - pad, 1168); x.stroke();
      if(logo && logo.naturalWidth){ var lw = 400, lh = lw * logo.naturalHeight / logo.naturalWidth; x.drawImage(logo, pad, 1262 - lh / 2, lw, lh); }
      else { x.fillStyle = '#d7332a'; x.font = "italic 800 64px " + brand; x.textAlign = 'left'; x.fillText('BetSweep', pad, 1282); }
      x.textAlign = 'right'; x.fillStyle = '#97a5b3'; var nz = fit(note, "600 SZpx " + body, 30, W - 2 * pad - 430, 20); x.font = "600 " + nz + "px " + body;
      x.fillText(note, W - pad, 1250); x.font = "600 30px " + body; x.fillText('betsweep.co', W - pad, 1294);
      c.__logos = Object.keys(LG).filter(function(k){ return LG[k] && LG[k].naturalWidth; });   /* which team logos made it onto the picture */
      c.__says = {big: big, name: named ? nm : '', legs: ls.slice(0, n).map(function(l){ return l.t; }), more: Math.max(0, ls.length - n), note: note, type: sz};
      c.toBlob(function(blob){ if(btn) btn.disabled = false; if(!blob) return;
        var f = new File([blob], 'betsweep-cashed-w' + (o.week || '') + '.png', {type: 'image/png'});
        try { if(navigator.canShare && navigator.canShare({files: [f]})){ navigator.share({files: [f], title: 'Cashed on BetSweep', text: 'Cashed ' + big + ' - betsweep.co'}).catch(function(){}); return; } } catch(e){}
        var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); }, 'image/png'); }
    var go = function(img){ try { if(document.fonts && document.fonts.ready){ document.fonts.ready.then(function(){ draw(img); }); return; } } catch(e){} draw(img); };
    /* the wordmark and the legs' team logos load first (a logo that will not load is simply left out); then the picture is drawn once */
    var LG = {}, wm = null, waiting = 1, fired = false, fire = function(){ if(fired || --waiting > 0) return; fired = true; go(wm); };
    ls.slice(0, 9).forEach(function(l){ var k = team(l.tm); if(!k || k in LG) return; LG[k] = null; waiting++;
      var ti = new Image(); ti.onload = function(){ LG[k] = ti; fire(); }; ti.onerror = fire; ti.src = '/s/__HMSET__/' + k + '.webp'; });
    var im = new Image(); im.onload = function(){ wm = im; fire(); }; im.onerror = fire; im.src = '/wordmark.png';
    setTimeout(function(){ if(!fired){ fired = true; go(wm); } }, 2500);   /* a picture that never answers does not hold the card up */
    window.__bsWinCard = c; return c;
  }
  window.bsWin = {card: card, words: words, team: team, dec: dec, am: am};
})();"""


def js():
    """the script, with the 32 team codes, the logo set and the builder's short market names filled in"""
    return (WIN_JS.replace("__HM_TEAMS__", json.dumps(list(HM.TEAMS))).replace("__HMSET__", HM.SET)
            .replace("__SHORT__", json.dumps(short_names(), separators=(",", ":"))))


if __name__ == "__main__":
    s = js(); print(len(s), "bytes;", len(short_names()), "short market names")
