"""risk.py - the live risk layer (owner 11/1: "Injuries and weather seem to be the biggest challenges for us today what can we do to flag
these things and keep legs off our betslips that could be affected" -> "Yes I'll want you to do all of them").

One shared list, public.risk_feed in Supabase, that every page reads live (no rebuild needed):
  injury   written every 10 minutes by the slip-alerts Edge Function from ESPN's injury report: OUT / DOUBTFUL / QUESTIONABLE (+ body part)
  weather  same run: open-air games kicking off within 24 hours whose kickoff-window forecast reaches wind 15+ mph (gusts 28+) or real rain;
           carries the passing / receiving players of that game, the legs wind and rain hurt
  note     the owner's own one-tap notes from any player page (admin only): HURT, LIMITED, OUT, STARTING, ROLE UP, with a short note
Rows the function stops seeing are deleted after 25 minutes; owner notes stay until the owner clears them (or the week rolls).

risk.js (this module's RISK_JS, written to /risk.js by build_site.py and loaded on every page next to account.js):
  - a chip next to the player's name wherever it appears (boards, builder list + cards, player page, Live page rows, promo pages):
      red  "Ruled out" (Out / owner Out) - add buttons ( + with data-k ) refuse the leg with a note
      amber "Doubtful", "Questionable (hamstring)", "Owner: hurt - could barely walk", "Weather: wind 21 mph" (passing / receiving legs only)
      green "Owner: starting" / "Role up"
  - a pill above the bottom tabs when the open betslip (bs_slipk_w<W>) holds risky legs: tap for the list and "Remove ruled-out legs"
  - window.BSRisk.avoid(player, market): the builder's quick builds and "Build me a +N" skip those legs
  - the owner's note panel on player pages (shown only when bs_is_admin() says yes)
The rebuild reads the owner notes too (RUNBOOK Step 2a): OUT -> OUT, HURT / LIMITED -> QUESTIONABLE with the note, STARTING -> CLEARED
(QB: Forced Role QB1), so the next build's projections move with them.
"""
import account as ACCT

SQL = r"""-- BetSweep live risk list (owner 11/1). Run once in the Supabase SQL editor.
create table if not exists public.risk_feed (
  id         text primary key,                 -- inj|<player>  wx|<game>  note|<player>
  kind       text not null check (kind in ('injury', 'weather', 'note')),
  week       int  not null,
  player     text,
  team       text,
  gid        text,
  status     text not null,                    -- OUT DOUBTFUL QUESTIONABLE | WEATHER | HURT LIMITED OUT STARTING ROLE_UP
  level      text not null check (level in ('block', 'warn', 'good')),
  detail     text check (detail is null or length(detail) <= 300),
  players    jsonb,                            -- weather: the passing / receiving players in that game
  by_owner   boolean not null default false,
  updated_at timestamptz not null default now()
);
alter table public.risk_feed enable row level security;
drop policy if exists "read risk" on public.risk_feed;
create policy "read risk" on public.risk_feed for select using (true);
drop policy if exists "owner notes in" on public.risk_feed;
create policy "owner notes in" on public.risk_feed for insert with check (public.bs_is_admin() and kind = 'note');
drop policy if exists "owner notes up" on public.risk_feed;
create policy "owner notes up" on public.risk_feed for update using (public.bs_is_admin() and kind = 'note') with check (public.bs_is_admin() and kind = 'note');
drop policy if exists "owner notes out" on public.risk_feed;
create policy "owner notes out" on public.risk_feed for delete using (public.bs_is_admin() and kind = 'note');
-- the owner's user id, for promo-watch pushes (Edge Function only)
create or replace function public.bs_owner_id() returns uuid language sql stable security definer set search_path = public, auth as $$
  select id from auth.users where lower(email) = '__OWNER_EMAIL__' limit 1
$$;
revoke all on function public.bs_owner_id() from public, anon, authenticated;
"""

RISK_JS = r"""(function(){
  if (window.BSRisk) return;
  var SB = '__SB__', KEY = '__KEY__';
  function nrm(s){ return String(s || '').replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase(); }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var WXM = /^(Passing Yards|Receiving Yards|Receptions|Longest Reception|Rush \+ Rec Yards)$/;
  var P = {}, WX = {}, ROWS = [], loaded = false;
  function index(rows){ P = {}; WX = {}; ROWS = rows || [];
    ROWS.forEach(function(r){
      if (r.kind === 'weather'){ (r.players || []).forEach(function(n){ (WX[nrm(n)] = WX[nrm(n)] || []).push(r); }); return; }
      if (!r.player) return; (P[nrm(r.player)] = P[nrm(r.player)] || []).push(r); }); }
  // one verdict per player (+ market for weather): the worst of injury / owner note / weather
  function verdict(pl, m){ var n = nrm(pl), out = null, rk = {block: 3, warn: 2, good: 1};
    (P[n] || []).forEach(function(r){ var v = r.kind === 'note' ? noteV(r) : injV(r); if (v && (!out || rk[v.level] > rk[out.level])) out = v; });
    if ((!out || out.level !== 'block') && (WX[n] || []).length && (!m || WXM.test(String(m).replace(/^Under /, '')))){
      var w = WX[n][0]; if (!/^Under /.test(m || '')){ var v2 = {level: 'warn', label: 'Weather', why: w.detail || 'wind / rain at kickoff', short: 'Weather'}; if (!out || out.level === 'good') out = v2; } }
    return out; }
  // owner 11/6 Questionable translator: feeds q.json (this week's official report) adds the last practice and the chance he plays
  var QT = {}; function loadQ(){ try { fetch('https://raw.githubusercontent.com/joeymccarrick1/betsweep-site/feeds/q.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ var o = {}; Object.keys((j && j.players) || {}).forEach(function(k){ o[nrm(k)] = j.players[k]; }); QT = o; decorate(); }).catch(function(){}); } catch(e){} }
  setTimeout(loadQ, 900); setInterval(loadQ, 6e5);
  // owner 11/10 ("Cam Skattebo says ruled out on betsweep but that's not true ... he was out last week but will be back"): ESPN's injury
  // page keeps LAST game's "Out" tag on a player until the new week's report replaces it, and the feed that fills risk_feed takes that
  // tag at face value. feeds notout.json (.github/feeds.py, every 10 minutes) lists the players whose "Out" / "Doubtful" is contradicted:
  // by ESPN's own note on the same line ("listed as a full participant in Tuesday's practice") or by the owner's call
  // (data/risk-clear.json). For those the chip is "Questionable" (ESPN's note) or "Good to go" (owner), never "Ruled out",
  // and their legs are not refused. An owner note of Out on the player page still blocks.
  var NO = {}; function loadNO(){ try { fetch('https://raw.githubusercontent.com/joeymccarrick1/betsweep-site/feeds/notout.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ var o = {}; Object.keys((j && j.players) || {}).forEach(function(k){ o[nrm(k)] = j.players[k]; }); NO = o; decorate(); document.dispatchEvent(new CustomEvent('bs-risk')); }).catch(function(){}); } catch(e){} }
  loadNO(); setInterval(loadNO, 6e5);
  var PW = {Full: 'full practice', Limited: 'limited in practice', DNP: 'did not practice', none: 'no practice listed'};
  function qtx(n){ var q = QT[nrm(n)]; return q && q.play != null ? q : null; }
  function injV(r){ var s = r.status, no = NO[nrm(r.player || '')];
    // a game-day inactive (detail "Inactive", written about 90 minutes before kickoff) is never overridden
    if (no && (s === 'OUT' || s === 'DOUBTFUL') && !/^inactive$/i.test(String(r.detail || '').trim())) return no.src === 'owner' ? {level: 'good', label: 'Good to go', why: 'BetSweep: ' + (no.why || 'expected to play') + ' (ESPN\'s injury page still shows an older tag)', short: 'OK'}
      : {level: 'warn', label: 'Questionable', why: 'ESPN still lists him ' + (s === 'OUT' ? 'Out' : 'Doubtful') + ', but its own note says: ' + (no.why || 'practising'), short: 'Q'};
    if (s === 'OUT') return {level: 'block', label: 'Ruled out', why: 'Out' + (r.detail ? ' (' + r.detail + ')' : '') + ' on the injury report', short: 'Out'};
    var q = qtx(r.player || '');
    if (s === 'DOUBTFUL') return {level: 'warn', label: 'Doubtful', why: 'Doubtful' + (r.detail ? ' (' + r.detail + ')' : '') + ' - none of 61 doubtful starters played in 2024-25', short: 'Doubtful'};
    if (s === 'QUESTIONABLE') return {level: 'warn', label: q ? 'Q · plays ~' + Math.round(q.play * 100) + '%' : 'Questionable', why: 'Questionable' + (r.detail ? ' (' + r.detail + ')' : '') + (q ? ' - ' + PW[q.ps] + ': players in this spot played ' + Math.round(q.play * 100) + '% of the time in 2024-25, and when they played got ~' + Math.round((q.snap || 0.9) * 100) + '% of their usual snaps' : ''), short: 'Q'};
    return null; }
  function noteV(r){ var d = r.detail ? ': ' + r.detail : '';
    if (r.status === 'OUT') return {level: 'block', label: 'Ruled out', why: 'BetSweep note - out' + d, short: 'Out'};
    if (r.status === 'HURT') return {level: 'warn', label: 'Hurt', why: 'BetSweep note - playing hurt' + d, short: 'Hurt'};
    if (r.status === 'LIMITED') return {level: 'warn', label: 'Limited', why: 'BetSweep note - limited role' + d, short: 'Limited'};
    if (r.status === 'STARTING') return {level: 'good', label: 'Starting', why: 'BetSweep note - starting' + d, short: 'Starting'};
    if (r.status === 'ROLE_UP') return {level: 'good', label: 'Role up', why: 'BetSweep note - bigger role' + d, short: 'Role up'};
    if (r.status === 'AVOID') return {level: 'warn', label: 'Avoid', why: 'BetSweep note - keep him off slips' + d, short: 'Avoid'};
    if (r.status === 'WRONG_FLAG') return {level: 'good', label: 'Flag overruled', why: 'BetSweep note - a flag on him was marked wrong' + d + '. The next rebuild takes it off.', short: 'Overruled'};
    return null; }
  function chip(v){ return '<span class="bsrc bsr-' + v.level + '" title="' + esc(v.why) + '">' + (v.level === 'block' ? '⛔ ' : v.level === 'warn' ? '⚠ ' : '▲ ') + esc(v.label) + '</span>'; }
  // ---- decorate names wherever they appear ----
  function hosts(){ var out = [];
    document.querySelectorAll('.lg[data-orig]').forEach(function(el){ var q = el.getAttribute('data-orig').split('|'); var a = el.querySelector('a.pname'); if (a) out.push([a, q[0], q[1]]); });
    document.querySelectorAll('.pc[data-pk]').forEach(function(el){ var a = el.querySelector('a.pname'); if (a) out.push([a, el.getAttribute('data-pk').split('|')[0], null]); });
    document.querySelectorAll('tr[data-k]').forEach(function(el){ var q = el.getAttribute('data-k').split('|'); var b = el.querySelector('td.who b'); if (b) out.push([b, q[0], q[1]]); });
    document.querySelectorAll('span.nm').forEach(function(el){ var t = (el.firstChild && el.firstChild.nodeType === 3) ? el.firstChild.nodeValue : el.textContent; out.push([el, t.trim(), null]); });
    document.querySelectorAll('ul.legs > li > b').forEach(function(el){ var sm = el.parentNode.querySelector('small'); out.push([el, el.textContent.trim(), sm ? mkt(sm.textContent) : null]); });
    var h = document.querySelector('.pp h1'); if (h){ var t2 = (h.firstChild && h.firstChild.nodeType === 3) ? h.firstChild.nodeValue : h.textContent; out.push([h, t2.trim(), null]); }
    return out; }
  function mkt(t){ t = String(t).toLowerCase(); return /passing/.test(t) ? 'Passing Yards' : /receiving|reception|rec /.test(t) ? 'Receiving Yards' : /rushing/.test(t) ? 'Rushing Yards' : null; }
  var MOVES = {};
  // 12/5 (with /moves/ and the one-push digest): "our way" only when the price moved toward the model's own number - a leg the model rated above
  // FanDuel got shorter, or one it rated below got longer. A shorter price on a leg the model rates below FanDuel used to say "market moving our
  // way" too (Market moves lists those under "Moving away from the model"). With no model number on the move, a shorter price, as before.
  function mvImp(o){ o = +o; return o > 0 ? 100 / (o + 100) : -o / (-o + 100); }
  function mvTow(mv){ return typeof mv.p === 'number' ? (mv.p - mvImp(mv.built)) * (mvImp(mv.now) - mvImp(mv.built)) > 0 : mv.dir === 'SHORTENED'; }
  function mvTxt(mv){ var pts = (mv.pts > 0 ? '+' : '') + mv.pts, up = mv.dir === 'SHORTENED', tow = mvTow(mv);
    return up ? (tow ? '📈 market moving our way ' + pts : '📈 price shorter ' + pts + ' · model disagrees') : (tow ? '📉 price longer ' + pts + ' · model agrees' : '📉 market drifted ' + pts); }
  function loadMoves(){ try { fetch('/data/price-moves.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ MOVES = {}; if (j && Array.isArray(j.moves)) j.moves.forEach(function(m){ if (m.key) MOVES[m.key] = m; });
      if (j && Array.isArray(j.news)) j.news.forEach(function(n){ if (n.key) MOVES[n.key] = {news: 1, out: n.out, detail: n.detail, now: n.now}; }); decorate(); }).catch(function(){}); } catch(e){} }
  loadMoves(); setInterval(loadMoves, 10 * 60e3);
  var busy = false;
  function decorate(){ if (!loaded || busy) return; busy = true;
    try {
      hosts().forEach(function(h){ var el = h[0], v = verdict(h[1], h[2]); var cur = el.querySelector(':scope > .bsrc');
        var html = v ? chip(v) : ''; if (cur && cur.outerHTML === html) return; if (cur) cur.remove(); if (v) el.insertAdjacentHTML('beforeend', ' ' + html); });
      document.querySelectorAll('[data-k]').forEach(function(b){ if (b.tagName !== 'BUTTON') return; var q = b.getAttribute('data-k').split('|'), v = verdict(q[0], q[1]);
        b.classList.toggle('bsrblock', !!(v && v.level === 'block')); if (v && v.level === 'block') b.title = q[0] + ': ' + v.why;
        // price moves (11/4): a chip on any leg button whose FanDuel price moved 3+ implied points since the build (data/price-moves.json)
        // 12/2 (owner, with a picture: "I can't read that market down thing"): on a board the host was the player's whole row, so every
        // tile's button shared one chip, and it was put after the first <b> in the row - since that morning the "vs" inside the first
        // tile's matchup pills, where it was cut off, on a tile whose price had not moved. A board tile (.sc) is its own host: the chip
        // goes under that tile's FanDuel line, on a line of its own that wraps. Elsewhere the anchor is never a <b> inside the pills.
        var mv = MOVES[b.getAttribute('data-k')]; var tile = b.closest('.sc'); var host = tile || b.closest('tr, .pb, .lg, .gdp, .sp, li') || b.parentNode; if (!host) return; var cur = host.querySelector(':scope .bsrmv');
        if (!tile && cur && cur.closest('.sc')) { cur = null; [].forEach.call(host.querySelectorAll('.bsrmv'), function(c){ if (!cur && !c.closest('.sc')) cur = c; }); }   // a row's own button never takes a tile's chip
        var html = mv && mv.news ? '<span class="bsrmv up" title="' + esc(mv.detail) + '">⚡ ' + esc(String(mv.out).split(' ').slice(-1)[0]) + ' out · price hasn\'t moved</span>' : mv ? '<span class="bsrmv ' + (mv.value || mvTow(mv) ? 'up' : 'dn') + '" title="' + esc(mv.detail) + '">' + (mv.value ? '💰 better price now ' + (mv.now > 0 ? '+' : '') + Math.round(mv.now) : mvTxt(mv)) + '</span>' : '';
        if (cur && cur.outerHTML === html) return; if (cur) cur.remove();
        if (mv) { if (tile) { tile.insertAdjacentHTML('beforeend', html); return; }
          var anchor = null, cs = host.querySelectorAll('.who b, .pbn, b'); for (var ci = 0; ci < cs.length; ci++) if (!cs[ci].closest('.mu')) { anchor = cs[ci]; break; }
          (anchor || b).insertAdjacentHTML('afterend', ' ' + html); } });
      // 11/17: any row that names its player with data-rk="Player|Market" (the First TD tables and lists were outside every selector
      // above: a ruled-out player kept a live "Add to slip" link). Ruled out = a chip by his name, the row marked bsr-out, and its
      // FanDuel link refuses the tap.
      document.querySelectorAll('[data-rk]').forEach(function(el){ var q = el.getAttribute('data-rk').split('|'), v = verdict(q[0], q[1]), blk = !!(v && v.level === 'block');
        var nm = el.querySelector('[data-rkn]') || el.querySelector('.n'); if (nm){ var cur = nm.parentNode.querySelector(':scope > .bsrc'), html = blk ? chip(v) : '';
          if (!(cur && cur.outerHTML === html)){ if (cur) cur.remove(); if (blk) nm.insertAdjacentHTML('afterend', ' ' + html); } }
        if (el.classList.contains('bsr-out') !== blk) el.classList.toggle('bsr-out', blk);
        el.querySelectorAll('a.fdgo, a.bsbtn, a[href*="fanduel.com"], a[href*="draftkings.com"], a[href*="hardrock.bet"]').forEach(function(a){ if (a.classList.contains('bsrblock') !== blk) a.classList.toggle('bsrblock', blk); if (blk) a.title = q[0] + ': ' + v.why; }); });
      pill(); stale();
    } catch(e){} busy = false; }
  // owner 11/5 "lists that don't go stale on Sunday morning": a ruled-out player (injury report, game-day inactive, owner OUT note) drops off
  // Model's Best / single-pick cards right away, and any listed parlay holding him gets a red "swap this leg" banner - no rebuild needed.
  var ZONES = null; function loadZones(){ try { fetch('/data/zones.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ ZONES = (j && j.zones) || {}; decorate(); }).catch(function(){}); } catch(e){} }
  setTimeout(loadZones, 800);
  function stale(){
    var nameOf = function(el){ var t = (el.firstChild && el.firstChild.nodeType === 3) ? el.firstChild.nodeValue : el.textContent; return String(t || '').trim(); };
    var hidden = new Map();
    document.querySelectorAll('article.play, .bestslip, div.parlay').forEach(function(card){   // div.parlay (11/17): the ready-made parlays on Today and Model's Best were outside this - no banner, "Add all to FanDuel" still live
      var names = []; card.querySelectorAll('.who b, ul.plegs li b, ul.pl li b, ul.legs li b, span.nm').forEach(function(e){ var n = nameOf(e); if (n && names.indexOf(n) < 0) names.push(n); });
      card.querySelectorAll('[data-k]').forEach(function(e){ var n = String(e.getAttribute('data-k') || '').split('|')[0].trim(); if (n && names.indexOf(n) < 0) names.push(n); });
      var out = names.filter(function(n){ var v = verdict(n, null); return v && v.level === 'block'; });
      var multi = card.matches('.bestslip') || !!card.querySelector('ul.plegs, ul.pl, ul.legs');
      var ban = card.querySelector(':scope > .bsrdead');
      // 11/6 edge map: a listed parlay leg in a losing zone gets an amber note (the next rebuild leaves it out)
      if (ZONES && card.matches('.bestslip')){ var lz = []; card.querySelectorAll('[data-k]').forEach(function(e){ var k = e.getAttribute('data-k'), z = ZONES[k]; if (z && z[0] === 'r' && lz.indexOf(k.split('|')[0]) < 0) lz.push(k.split('|')[0]); });
        var zb = card.querySelector(':scope > .bsrzone'), zh = lz.length ? '<div class="bsrzone">⚠ ' + esc(lz.join(', ')) + ': this kind of leg sits in a losing zone (model edges there have lost money) - consider a swap.</div>' : '';
        if (zh && (!zb || zb.outerHTML !== zh)){ if (zb) zb.remove(); card.insertAdjacentHTML('afterbegin', zh); } else if (!zh && zb) zb.remove(); }
      if (!out.length){ if (ban) ban.remove(); card.classList.remove('bsr-dead'); if (card.dataset.bsrHid){ card.style.display = ''; delete card.dataset.bsrHid; } return; }
      if (multi){ var html = '<div class="bsrdead">⛔ ' + esc(out.join(', ')) + ' ruled out since this was built - swap ' + (out.length > 1 ? 'those legs' : 'that leg') + ' before betting.</div>';
        if (!ban || ban.outerHTML !== html){ if (ban) ban.remove(); card.insertAdjacentHTML('afterbegin', html); } card.classList.add('bsr-dead'); }
      else { card.style.display = 'none'; card.dataset.bsrHid = '1'; var par = card.parentNode; hidden.set(par, (hidden.get(par) || []).concat(out)); }
    });
    document.querySelectorAll('.bsrhid').forEach(function(n){ if (!hidden.has(n.parentNode)) n.remove(); });
    hidden.forEach(function(ns, par){ var note = par.querySelector(':scope > .bsrhid'), html = '<div class="bsrhid">⛔ Hidden since the build: ' + esc(ns.join(', ')) + ' (ruled out).</div>';
      if (!note || note.outerHTML !== html){ if (note) note.remove(); par.insertAdjacentHTML('beforeend', html); } });
  }
  // ---- the open betslip ----
  function slipKey(){ var best = null, w = -1; try{ for (var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i), m = /^bs_slipk_w(\d+)$/.exec(k || ''); if (m && +m[1] > w){ w = +m[1]; best = k; } } }catch(e){} return best; }
  function slipRisk(){ var k = slipKey(); if (!k) return []; var keys = []; try{ keys = JSON.parse(localStorage.getItem(k) || '[]') || []; }catch(e){}
    return keys.map(function(x){ var q = String(x).split('|'); var v = verdict(q[0], q[1]); return v && v.level !== 'good' ? {k: x, pl: q[0], m: q[1], v: v} : null; }).filter(Boolean); }
  // owner 11/22 1:47 AM ("Closing the 'leg in your betslip is at risk' popup still won't close"): Close only folded the list - the bar
  // itself stayed on the screen, over the page (the 11/21 fix made that fold reliable; it was never what he was asking for). Close, and
  // the x on the bar, now take the whole box away. It stays away on every page until what it would say changes: another leg at risk, a
  // leg moving from a caution to ruled out, or a different kind of reason. Remembered in this browser (bs_risk_closed); a slip with
  // nothing at risk forgets it, so the next warning shows.
  var CLOSED = null;
  function sig(rs){ return rs.map(function(r){ return r.k + '~' + r.v.level + '~' + (r.v.label || ''); }).sort().join('||'); }
  function closedSig(){ if (CLOSED != null) return CLOSED; try{ return localStorage.getItem('bs_risk_closed') || ''; }catch(e){ return ''; } }
  function setClosed(v){ CLOSED = v; try{ if (v) localStorage.setItem('bs_risk_closed', v); else localStorage.removeItem('bs_risk_closed'); }catch(e){} }
  function pill(){ var rs = slipRisk(), el = document.getElementById('bsrpill');
    if (!rs.length){ if (el) el.remove(); if (loaded && closedSig()) setClosed(''); return; }
    if (closedSig() === sig(rs)){ if (el) el.remove(); return; }
    if (!el){ el = document.createElement('div'); el.id = 'bsrpill'; document.body.appendChild(el);
      el.addEventListener('click', function(e){ var b = e.target.closest('button'); if (!b) { el.classList.toggle('open'); return; }
        if (b.dataset.act === 'rm'){ var k = slipKey(), keys = []; try{ keys = JSON.parse(localStorage.getItem(k) || '[]') || []; }catch(x){}
          var bad = {}; slipRisk().forEach(function(r){ if (r.v.level === 'block') bad[r.k] = 1; }); keys = keys.filter(function(x){ return !bad[x]; });
          try{ localStorage.setItem(k, JSON.stringify(keys)); }catch(x){} location.reload(); }
        if (b.dataset.act === 'x'){ setClosed(sig(slipRisk())); el.remove(); } }); }
    var nb = rs.filter(function(r){ return r.v.level === 'block'; }).length;
    // 11/21 (owner: "When I press close, it's not closing"): this runs on every page mutation, and rewriting the box was itself a mutation,
    // so it redrew itself four times a second. A tap that landed while the Close button was being replaced was lost (iPhone drops the
    // click when its target leaves the page mid-tap). The box is now rewritten only when what it says has changed.
    var cls = (el.className.indexOf('open') >= 0 ? 'open ' : '') + (nb ? 'bad' : 'warn'); if (el.className !== cls) el.className = cls;
    var html = '<div class="bsrh"><span>' + (nb ? '⛔ ' : '⚠ ') + rs.length + ' leg' + (rs.length === 1 ? '' : 's') + ' in your betslip ' + (rs.length === 1 ? 'is' : 'are') + ' at risk</span><button type="button" data-act="x" class="bsrx" aria-label="Close this warning">✕</button></div>' +
      '<div class="bsrb"><ul>' + rs.map(function(r){ return '<li><b>' + esc(r.pl) + '</b> ' + esc(r.m || '') + '<small>' + esc(r.v.why) + '</small></li>'; }).join('') + '</ul>' +
      (nb ? '<button type="button" data-act="rm">Remove ruled-out legs</button>' : '') + '<button type="button" data-act="x" class="sec">Close</button></div>'; if (el.__h !== html){ el.__h = html; el.innerHTML = html; } }
  // ---- block adds of ruled-out players ----
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('button.bsrblock, a.bsrblock'); if (!b) return;
    e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation(); toast(b.title || 'Ruled out'); }, true);
  function toast(t){ var d = document.createElement('div'); d.className = 'bsrtoast'; d.textContent = '⛔ ' + t + ' - not added'; document.body.appendChild(d); setTimeout(function(){ d.remove(); }, 3200); }
  // ---- fetch ----
  function load(){ return fetch(SB + '/rest/v1/risk_feed?select=id,kind,week,player,team,gid,status,level,detail,players,updated_at', {headers: {apikey: KEY, Authorization: 'Bearer ' + KEY}, cache: 'no-store'})
    .then(function(r){ return r.ok ? r.json() : []; }).catch(function(){ return []; }).then(function(rows){ index(Array.isArray(rows) ? rows : []); loaded = true; decorate(); owner(); document.dispatchEvent(new CustomEvent('bs-risk')); }); }
  var mo = null, tmr = null; function watch(){ if (mo || !window.MutationObserver) return; mo = new MutationObserver(function(){ clearTimeout(tmr); tmr = setTimeout(decorate, 250); }); mo.observe(document.body, {childList: true, subtree: true}); }
  window.addEventListener('storage', function(e){ if (e.key === 'bs_risk_closed') CLOSED = null; if (/^bs_slipk_w/.test(e.key || '') || e.key === 'bs_risk_closed') pill(); });
  // ---- the owner's note panel on player pages ----
  var ownerChecked = false;
  // owner 11/5: "I don't think we need the Your BetSweep note section" - the panel is off; owner notes still come from the sheet (RUNBOOK Step 2a)
  function owner(){ return; var pp = document.querySelector('.pp h1'); if (!pp || ownerChecked) return; var A = window.bsAccount; if (!A || !A.client || !A.user) return; ownerChecked = true;
    A.client.rpc('bs_is_admin').then(function(r){ if (!r || r.data !== true) return; var name = ((pp.firstChild && pp.firstChild.nodeType === 3) ? pp.firstChild.nodeValue : pp.textContent).trim();
      var cur = (P[nrm(name)] || []).filter(function(x){ return x.kind === 'note'; })[0] || {};
      var box = document.createElement('div'); box.className = 'bsrnote';
      box.innerHTML = '<div class="bsrh"><b>Your BetSweep note</b><span>Only you see this box</span></div><p>Shows on every page within minutes; the next rebuild adjusts his numbers.</p><div class="row">' +
        '<select id="bsrst">' + [['', '- none -'], ['HURT', 'Hurt / playing through it'], ['LIMITED', 'Limited role'], ['OUT', 'Out'], ['STARTING', 'Starting'], ['ROLE_UP', 'Role up'], ['AVOID', 'Avoid - keep him off slips'], ['WRONG_FLAG', 'A flag on him is wrong (name it in the note)']].map(function(o){ return '<option value="' + o[0] + '"' + (cur.status === o[0] ? ' selected' : '') + '>' + o[1] + '</option>'; }).join('') + '</select>' +
        '<input id="bsrdt" maxlength="200" placeholder="e.g. could barely walk last week" value="' + esc(cur.detail || '') + '"><button type="button" id="bsrsv">Save</button></div><small id="bsrmsg"></small>';
      var hd = pp.closest('header') || pp; hd.parentNode.insertBefore(box, hd.nextSibling);   // below the whole name / team header, full width
      document.getElementById('bsrsv').addEventListener('click', function(){ var st = document.getElementById('bsrst').value, dt = document.getElementById('bsrdt').value.trim().slice(0, 200), id = 'note|' + nrm(name), msg = document.getElementById('bsrmsg');
        var W = +((document.querySelector('.pp') || {}).getAttribute ? document.querySelector('.pp').getAttribute('data-week') : 0) || 0;
        var q = !st ? A.client.from('risk_feed').delete().eq('id', id)
          : A.client.from('risk_feed').upsert({id: id, kind: 'note', week: W, player: name, status: st, level: (st === 'OUT' ? 'block' : (st === 'STARTING' || st === 'ROLE_UP' || st === 'WRONG_FLAG') ? 'good' : 'warn'), detail: dt || null, by_owner: true, updated_at: new Date().toISOString()});
        q.then(function(r){ msg.textContent = r && r.error ? 'Could not save: ' + r.error.message : (st ? 'Saved - live on every page now.' : 'Cleared.'); load(); }); }); }); }
  document.addEventListener('bs-account', function(){ owner(); });
  window.BSRisk = {move: function(k){ return MOVES[k] || null; }, blockAdd: function(pl, m){ var v = verdict(pl, m); if (v && v.level === 'block'){ toast(pl + ': ' + v.why); return true; } return false; }, verdict: verdict, avoid: function(pl, m){ var v = verdict(pl, m); return !!(v && v.level !== 'good'); }, rows: function(){ return ROWS; }, reload: load};
  function start(){ watch(); load(); setInterval(load, 180000); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
"""

RISK_CSS = r"""
.bsrmv{display:inline-flex;align-items:center;margin-left:6px;padding:1px 7px;border-radius:99px;font:600 11px/1.5 'IBM Plex Sans',system-ui,sans-serif;border:1px solid #2a8a4a;color:#2a8a4a;white-space:nowrap} .bsrmv.dn{border-color:#b7791f;color:#b7791f}
.sc > .bsrmv{display:block;align-self:flex-start;max-width:100%;margin:6px 0 0;padding:2px 8px;border-radius:10px;white-space:normal;line-height:1.35;overflow-wrap:anywhere}
.bsrzone{margin:0 0 8px;padding:7px 10px;border-radius:8px;background:color-mix(in srgb,#c98a12 16%,transparent);border:1px solid #c98a12;font-size:12.5px} .bsrdead{margin:0 0 8px;padding:8px 10px;border-radius:8px;background:color-mix(in srgb,#d7332a 18%,transparent);border:1px solid #d7332a;color:inherit;font-size:13px;font-weight:600} .bsr-dead{outline:2px solid #d7332a;outline-offset:-2px} .bsrhid{grid-column:1/-1;margin:6px 0;font-size:12.5px;color:#d7332a} .bsrc{display:inline-flex;align-items:center;gap:2px;margin-left:6px;padding:1px 7px;border-radius:99px;font:600 11px/1.5 'IBM Plex Sans',system-ui,sans-serif;letter-spacing:0;text-transform:none;vertical-align:middle;white-space:nowrap;cursor:help}
.bsr-block{background:#b3261e;color:#fff} .bsr-warn{background:#f6e3b4;color:#6b4a00} .bsr-good{background:#dcefdc;color:#1f5d2b}
button.bsrblock,a.bsrblock{opacity:.35;filter:grayscale(1)}
.parlay.bsr-dead .pfoot .fdb,.parlay.bsr-dead .pfoot .dkb,.parlay.bsr-dead .pfoot .hrb,.parlay.bsr-dead .pfoot a.more[href*="/build/?"]{display:none}
.parlay > .bsrdead{position:relative;z-index:1;background:color-mix(in srgb,#d7332a 22%,var(--card,#fff))}
#bsrpill{position:fixed;left:12px;right:12px;bottom:calc(var(--bs-tabs, 0px) + 74px);z-index:65;max-width:420px;margin:0 auto;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.3);font:14px/1.4 'IBM Plex Sans',system-ui,sans-serif;cursor:pointer;overflow:hidden}
#bsrpill.warn{background:#fff4d6;color:#4d3600;border:1px solid #e3c477} #bsrpill.bad{background:#fde7e5;color:#5c120d;border:1px solid #e8a39d}
#bsrpill .bsrh{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:2px 4px 2px 14px;font-weight:700} #bsrpill .bsrh span{padding:8px 0;min-width:0} #bsrpill .bsrb{display:none;padding:0 14px 12px} #bsrpill.open .bsrb{display:block}
#bsrpill ul{margin:0 0 10px;padding:0;list-style:none;display:grid;gap:6px} #bsrpill li small{display:block;opacity:.8;font-size:12.5px}
#bsrpill button{font:inherit;font-weight:700;font-size:14px;min-height:44px;padding:7px 16px;border-radius:8px;border:0;background:#b3261e;color:#fff;margin-right:6px;cursor:pointer} #bsrpill button.sec{background:none;border:1px solid currentColor;color:inherit}
#bsrpill button.bsrx{flex:none;min-width:44px;min-height:44px;margin:0;padding:0;background:none;border:0;color:inherit;font-size:17px;line-height:1}
.bsrtoast{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(var(--bs-tabs, 0px) + 20px);z-index:80;background:#141a24;color:#fff;padding:10px 14px;border-radius:10px;font:600 13.5px 'IBM Plex Sans',system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.35);max-width:90vw}
.bsrnote{margin:12px 0 16px;padding:12px 14px;background:var(--card,#fff);border:1px solid var(--line,#d8d1c2);border-left:4px solid #d7332a;border-radius:10px;font-size:14px;line-height:1.4;font-style:normal;text-align:left}
.bsrnote .bsrh{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}
.bsrnote .bsrh b{font-family:var(--display,inherit);font-weight:800;letter-spacing:.05em;text-transform:uppercase;font-size:13px}
.bsrnote .bsrh span{font-size:11.5px;color:var(--mute,#6b655c);border:1px solid var(--line,#d8d1c2);border-radius:99px;padding:1px 8px}
.bsrnote p{margin:4px 0 10px;color:var(--mute,#6b655c);font-size:12.5px}
.bsrnote .row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr) auto;gap:8px;align-items:stretch}
@media (max-width:560px){.bsrnote .row{grid-template-columns:1fr auto}.bsrnote .row select{grid-column:1/-1}}
.bsrnote select,.bsrnote input{box-sizing:border-box;width:100%;font:inherit;font-size:16px;padding:9px 10px;border:1px solid var(--line,#d8d1c2);border-radius:8px;background:var(--paper,var(--bg,#fff));color:var(--ink,inherit)}
.bsrnote button{font:inherit;font-weight:700;font-size:15px;padding:9px 16px;border-radius:8px;border:0;background:#d7332a;color:#fff;cursor:pointer}
.bsrnote small#bsrmsg{display:block;margin-top:6px;font-size:12.5px;color:var(--mute,#6b655c)}
@media (min-width:761px){ #bsrpill{left:auto;right:16px;bottom:16px;margin:0} }
"""

def js():
    import json
    css = "(function(){var s=document.createElement('style');s.textContent=" + json.dumps(RISK_CSS) + ";document.head.appendChild(s);})();\n"
    return css + RISK_JS.replace("__SB__", ACCT.SUPABASE_URL).replace("__KEY__", ACCT.SUPABASE_ANON)
