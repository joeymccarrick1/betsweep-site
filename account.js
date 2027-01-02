
(function(){
  var CFG = window.__BS_ACCOUNT || {}; if(!CFG.url || !window.supabase) return;
  var sb = window.supabase.createClient(CFG.url, CFG.key, {auth: {persistSession: true, autoRefreshToken: true, detectSessionInUrl: true}});
  window.bsAccount = {client: sb, user: null};

/* Alerts that stay on (owner 11/23: "I keep having to turn on alerts. Why won't it just stay on?").
   A phone can drop its push sign-up by itself (iPhone home-screen apps are known for it), and the alert service removes a device its
   push service reports gone. Nothing put either back: the reader met "Turn on alerts" again, and the choices made on the old sign-up
   (slip posts, big-name news, favorite team) went with it. This keeps one note on the device (on or off, whose it is, the sign-up's
   address, the choices) and, while that same reader is signed in and notifications are still allowed, makes a missing sign-up again,
   saves a missing row again and puts the choices back. Never after "Turn off on this device", never for another account, and never
   when the browser would have to ask permission, which takes a tap. One copy runs per page: account.js carries it to every page and
   My BetSweep carries its own, so a fresh page never leans on an older cached account.js. */
window.bsPushKeep = window.bsPushKeep || (function(){
  var KEY = 'bs_push_dev', VAPID = 'BD3UuhEHyS404Cj8rHy4BOKOpVbRoWsAwL280ALvqmPlhct0Pc42PDiQ9UazK8KHF-sG4IxqEBpBWg3acsYljWk', COLS = ['live', 'weekly', 'promo', 'news', 'team'], busy = null, busyForce = false;
  function C(){ return window.bsAccount && window.bsAccount.client; }
  function U(){ return window.bsAccount && window.bsAccount.user; }
  function note(){ try { return JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch(e){ return {}; } }
  function put(o){ try { localStorage.setItem(KEY, JSON.stringify(o)); } catch(e){} }
  function ok(){ return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window; }
  function key(s){ s = s.replace(/-/g, '+').replace(/_/g, '/'); while(s.length % 4) s += '='; var b = atob(s), u = new Uint8Array(b.length); for(var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  function opts(){ return {userVisibleOnly: true, applicationServerKey: key(VAPID)}; }
  function wait(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
  /* a service worker that never comes up must not leave the card waiting for good */
  function sw(){ return Promise.race([navigator.serviceWorker.ready, wait(8000).then(function(){ throw new Error('The app is still starting. Reload the page and try again.'); })]); }
  function row(ep){ return C().from('push_subs').select('*').eq('endpoint', ep).maybeSingle().then(function(r){ if(r && r.error) throw r.error; return (r && r.data) || null; }); }
  function choices(r){ var c = {}; COLS.forEach(function(k){ if(r && k in r) c[k] = r[k]; }); return c; }
  /* the database must hold this sign-up. A row that has to be made again gets the choices the device remembers, and the row of the address it replaces goes. */
  function ensure(sub, made){
    var u = U(), c = C(), j = sub.toJSON(), n = note(), mine = !!u && n.u === u.id, lost = false;
    var old = mine && n.ep && n.ep !== j.endpoint ? n.ep : null, had = mine && n.on === 1 && n.c ? n.c : {};
    return row(j.endpoint).then(function(r0){
      if(r0) return r0;
      lost = mine && n.on === 1;
      return c.from('push_subs').upsert({endpoint: j.endpoint, user_id: u.id, p256dh: j.keys.p256dh, auth: j.keys.auth, ua: navigator.userAgent.slice(0, 200)}, {onConflict: 'endpoint'}).then(function(r){
        if(r && r.error){ if(r.error.code === '42501' || /row-level security/i.test(r.error.message || '')){ var e = new Error('This device is signed up for alerts under another account.'); e.foreign = true; throw e; } throw r.error; }
        return Promise.all(Object.keys(had).map(function(k){ var v = {}; v[k] = had[k]; return c.from('push_subs').update(v).eq('endpoint', j.endpoint).then(function(){}, function(){}); }));
      }).then(function(){ return row(j.endpoint); });
    }).then(function(r1){
      if(old) c.from('push_subs').delete().eq('endpoint', old).then(function(){}, function(){});
      var m = {on: 1, u: u.id, ep: j.endpoint, c: choices(r1), t: Date.now(), rn: mine ? (n.rn || 0) : 0, re: mine ? (n.re || 0) : 0, h: mine && n.h ? n.h.slice(-5) : []};
      /* counted as lost only when something really was: a new address, or a row that had to be made again. A browser that says "none" and then hands back the same sign-up lost nothing. */
      if(lost || (made && old)){ m.rn += 1; m.re = Date.now(); }
      if(made) m.h.push(Date.now());
      put(m); return r1;
    });
  }
  /* the check every page runs. force (My BetSweep) skips the half-hour rest between database checks and the ten-minute rest after a failed try. */
  function keep(force){
    if(busy){ if(busyForce || !force) return busy; return busy.then(function(){ return keep(true); }); }
    busyForce = !!force;
    busy = Promise.resolve().then(function(){
      var u = U(), n = note();
      if(!u || !C() || !ok() || Notification.permission !== 'granted') return {sub: null};
      var mine = n.on === 1 && n.u === u.id;
      return sw().then(function(reg){
        return reg.pushManager.getSubscription().then(function(sub){
          if(sub) return {sub: sub, made: false};
          if(!mine) return {sub: null};
          if(!force && Date.now() - (n.f || 0) < 600000) return {sub: null};
          /* a browser that keeps answering "none" must not be signed up over and over: three tries an hour in the background, then only My BetSweep */
          if(!force && (n.h || []).filter(function(t){ return Date.now() - t < 3600000; }).length >= 3) return {sub: null};
          /* the device says alerts are on but the browser gave no sign-up: ask once more (an iPhone can answer "none" right after the app opens), then make it again */
          return wait(1200).then(function(){ return reg.pushManager.getSubscription(); }).then(function(s2){
            if(s2) return {sub: s2, made: false};
            return reg.pushManager.subscribe(opts()).then(function(s3){ return {sub: s3, made: true}; }, function(e){ var m = note(); m.f = Date.now(); put(m); return {sub: null, err: e}; });
          });
        });
      }).then(function(x){
        if(!x.sub) return x;
        if(mine){
          if(!force && n.ep === x.sub.endpoint && Date.now() - (n.t || 0) < 1800000){ if(x.made){ var m0 = note(); m0.h = (m0.h || []).slice(-5); m0.h.push(Date.now()); put(m0); } return {sub: x.sub, row: null}; }
          return ensure(x.sub, x.made).then(function(r){ return {sub: x.sub, row: r, made: x.made}; }, function(e){ return e && e.foreign ? {sub: null, foreign: true} : {sub: x.sub, row: null, err: e}; });
        }
        /* no note for this reader (a device from before 11/23, or another account's sign-up): alerts are on only if this account already has the row. Never make one unasked.
           When the database cannot be asked, a device that carries no other account's note keeps reading as on, as it did before. */
        if(n.on === 0 && n.u === u.id) return {sub: null};
        if(!force && n.su === u.id && Date.now() - (n.st || 0) < 1800000) return {sub: null, stray: true};
        return row(x.sub.endpoint).then(function(r){
          if(!r){ var ms = note(); ms.su = u.id; ms.st = Date.now(); put(ms); return {sub: null, stray: true}; }
          put({on: 1, u: u.id, ep: x.sub.endpoint, c: choices(r), t: Date.now(), rn: 0, re: 0});
          return {sub: x.sub, row: r};
        }, function(e){ return n.u && n.u !== u.id ? {sub: null, err: e} : {sub: x.sub, row: null, err: e}; });
      });
    }).then(function(res){ busy = null; return res; }, function(e){ busy = null; return {sub: null, err: e}; });
    return busy;
  }
  /* from a tap: may ask for permission. A sign-up that belongs to another account on this device is replaced by a new one for this account. */
  function turnOn(){
    return Notification.requestPermission().then(function(p){
      if(p !== 'granted') throw new Error('Notifications were not allowed.');
      return sw();
    }).then(function(reg){
      return reg.pushManager.getSubscription().then(function(s){ return s || reg.pushManager.subscribe(opts()); }).then(function(sub){
        return ensure(sub, false).then(function(r){ return {sub: sub, row: r}; }, function(e){
          if(!e || !e.foreign) throw e;
          return sub.unsubscribe().then(function(){ return reg.pushManager.subscribe(opts()); }).then(function(s2){ return ensure(s2, false).then(function(r){ return {sub: s2, row: r}; }); });
        });
      });
    }).then(function(r){ try { if(window.bsTrack) window.bsTrack('alerts_on', {}); } catch(e){} return r; });   // 12/11: counted in PostHog
  }
  /* the note goes to "off" first, so nothing switches alerts back on if the rest is cut short */
  function turnOff(){
    var n = note(), u = U(), c = C(), eps = [];
    put({on: 0, u: u ? u.id : (n.u || null), t: Date.now()});
    if(u && n.u === u.id && n.ep) eps.push(n.ep);
    if(!ok()) return Promise.resolve();
    return sw().then(function(reg){ return reg.pushManager.getSubscription(); }).then(function(sub){
      if(!sub) return; if(eps.indexOf(sub.endpoint) < 0) eps.push(sub.endpoint);
      return sub.unsubscribe();
    }).then(function(){ if(!c) return; return Promise.all(eps.map(function(ep){ return c.from('push_subs').delete().eq('endpoint', ep).then(function(){}, function(){}); })); });
  }
  /* save choices. A save that changed no row is not a save: the row is put back and the save tried once more before anything is reported. */
  function save(ep, vals){
    var c = C(); if(!c || !ep) return Promise.resolve({error: {message: 'Alerts are not on for this device.'}});
    function go(){ return c.from('push_subs').update(vals).eq('endpoint', ep).select('endpoint').then(function(r){ return r || {}; }); }
    return go().then(function(r){
      if(r.error || (r.data || []).length) return r;
      return sw().then(function(reg){ return reg.pushManager.getSubscription(); }).then(function(sub){
        if(!sub || sub.endpoint !== ep) return {error: {message: 'This device lost its alert sign-up. Reload the page to switch it back on.'}};
        return ensure(sub, false).then(go);
      });
    }).then(function(r){
      if(!r.error && !(r.data || []).length) r = {error: {message: 'That did not save. Turn alerts off and on again.'}};
      if(!r.error){ var m = note(); if(m.ep === ep){ m.c = m.c || {}; Object.keys(vals).forEach(function(k){ m.c[k] = vals[k]; }); put(m); } }
      return r;
    }, function(e){ return {error: {message: String(e && (e.message || e))}}; });
  }
  return {note: note, keep: keep, turnOn: turnOn, turnOff: turnOff, save: save, supported: ok};
})();
  /* 11/23: any page keeps the device's alerts alive, and looks once more when the app comes back to the front. My BetSweep runs its own check. */
  /* owner 11/30 11:55 AM: a Messages button in the header with a count of messages not yet read (all chats not muted, plus requests).
     Asked on sign-in, every 60 seconds while the page is in view, and on return to the tab; /messages/ updates it as chats are read. */
  (function(){ var T = null;
    function badge(n){ var b = document.getElementById('bsmsgn'), a = document.getElementById('bsmsgbtn'); n = +n || 0;   /* 1/1/27: on Tailgate's own pages your picture has the button's place and the count is on the Messages tab alone */
      if(b && a){ b.hidden = !n; b.textContent = n > 99 ? '99+' : String(n); a.setAttribute('aria-label', n ? 'Messages, ' + n + ' unread' : 'Messages'); a.title = n ? n + ' unread' : 'Messages'; }
      /* 11/30 10:54 PM: the button always opens Chats first (Feed is the second tab) */
      var t = document.getElementById('sctn'); if(t){ t.hidden = !n; t.textContent = n > 99 ? '99+' : String(n); } }
    window.bsMsgBadge = badge;
    function check(){ var A = window.bsAccount; if(!A || !A.client || !A.user || document.hidden){ if(A && !A.user) badge(0); return; }
      A.client.from('msg_age').select('user_id').eq('user_id', A.user.id).then(function(r){ if(r.error || !r.data || !r.data.length) return badge(0);
        A.client.rpc('msg_inbox').then(function(x){ if(x.error) return; badge((x.data || []).reduce(function(t, m){ return t + (m.kind === 'lounge' ? 0 : m.state === 'request' ? Math.max(1, m.unread || 0) : (m.muted ? 0 : (m.unread || 0))); }, 0)); }); }); }
    window.bsMsgCheck = check;
    document.addEventListener('bs-account', function(){ check(); clearInterval(T); T = setInterval(check, 60000); });
    document.addEventListener('visibilitychange', function(){ if(!document.hidden) check(); });
  })();
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.user && window.bsPushKeep && location.pathname.indexOf('/me/') !== 0) setTimeout(function(){ window.bsPushKeep.keep(false); }, 1500); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible' && window.bsAccount && window.bsAccount.user && window.bsPushKeep && location.pathname.indexOf('/me/') !== 0) window.bsPushKeep.keep(false); });
  // ---- which browser-storage keys follow the account (everything a person builds; not caches) ----
  var SYNC = /^bs_(bankroll(?:_plan)?|clv_w\d+|log_w\d+|slips?_w\d+|slipk_w\d+|slipg_w\d+|slipmeta_w\d+|xslips?|trade_\d+|manual|teams|team_cur|sleeper_user|sleeper_league|team_mode|tip|tracked.*|dfs_saved|dfs_lu_.*|dfs_site|dfs_fmt|dfs_sal_.*|handle|follow|survivor|watch|pricewatch|heat|livestar_w\d+|slip_clear|level|hide)$/;   /* 1/1/27 hide: mysports.py, the sports turned off */   /* 12/28 slip_clear: the slip's 'Keep my legs' switch (slipdrawer.py); 12/28 heat + livestar: the heating up alert (push/slip-alerts.ts heatUp) reads the switch and the Live stars; 12/16 watch: winwatch.py; 12/17 level: level.py (how much you bet) */
  var META_KEY = 'bs_sync_meta', meta = {}; try{ meta = JSON.parse(localStorage.getItem(META_KEY)||'{}')||{}; }catch(e){}
  function saveMeta(){ try{ localStorage.setItem(META_KEY, JSON.stringify(meta)); }catch(e){} }
  var user = null, pending = {}, timer = null, ready = false;
  /* 12/19 (owner's iPhone recording: a slip cleared on the Builder came back on the Boards): the watch on writes used to be put on
     localStorage itself (localStorage.setItem = ...). Safari follows the storage spec there: that line saves an item named "setItem" and
     leaves the real method alone, so on an iPhone no slip change ever reached the account, and every page's pull brought the account's
     old slip back over a clear. Chrome lets the line through, so tests there passed. The watch now sits on Storage.prototype, which every
     browser honours (slipdrawer.py and slipclash.py already watch there), and only for localStorage. */
  var SP = Storage.prototype, _setP = SP.setItem, _rmP = SP.removeItem;
  function _set(k, v){ return _setP.call(localStorage, k, v); }
  function _rm(k){ return _rmP.call(localStorage, k); }
  function seen(k, v){ if (SYNC.test(k)){ meta[k] = Date.now(); saveMeta(); if (user && ready){ pending[k] = v; schedule(); } } }
  try { SP.setItem = function(k, v){ var r = _setP.apply(this, arguments); if (this === localStorage) seen(String(k), String(v)); return r; };
        SP.removeItem = function(k){ var r = _rmP.apply(this, arguments); if (this === localStorage) seen(String(k), null); return r; }; } catch(e){}
  try { ['setItem', 'removeItem'].forEach(function(m){ if (typeof _getP(m) === 'string') _rmP.call(localStorage, m); }); } catch(e){}   // the stray items the old line left on iPhones
  function _getP(k){ return SP.getItem.call(localStorage, k); }
  function schedule(){ clearTimeout(timer); timer = setTimeout(flush, 800); }
  window.addEventListener('pagehide', function(){ if (Object.keys(pending).length) flush(); });   // owner 10/28: push the slip before leaving the page, not 800 ms later
  function flush(){ if(!user) return; var rows = [], dels = []; Object.keys(pending).forEach(function(k){ if (pending[k]===null) dels.push(k); else rows.push({user_id: user.id, key: k, value: {v: pending[k]}, updated_at: new Date(meta[k]||Date.now()).toISOString()}); }); pending = {};
    /* 12/19 (owner: "several times I've cleared it from one page and then go to the builder and the legs are back"): a removal used to
       delete the account's row. Another copy of this browser's storage - the home-screen app and Safari keep separate ones, so does an
       in-app browser - then found no row, took its own old copy for "only here" and sent it back up: a cleared slip came back. A removal
       is now a row with no value (a tombstone, dated like any write), so every copy learns of it and the newest write wins. */
    dels.forEach(function(k){ rows.push({user_id: user.id, key: k, value: {v: null}, updated_at: new Date(meta[k]||Date.now()).toISOString()}); });
    if (rows.length) sb.from('user_state').upsert(rows, {onConflict: 'user_id,key'}).then(function(r){ if(r.error) console.warn('sync', r.error.message); }); }
  function pull(){ return sb.from('user_state').select('key,value,updated_at').then(function(r){ if (r.error){ console.warn('sync', r.error.message); if (/relation|does not exist/i.test(r.error.message)) toast('Account storage is not set up yet (table missing).'); return false; }
      var changed = false, remote = {}, moved = []; (r.data||[]).forEach(function(x){ remote[x.key] = x; });
      // remote newer than local -> take it; local newer (or only local) -> push it
      Object.keys(remote).forEach(function(k){ var rt = Date.parse(remote[k].updated_at)||0, lt = meta[k]||0, lv = null; try{ lv = localStorage.getItem(k); }catch(e){}
        var rv = remote[k].value && remote[k].value.v;
        if (rv == null){   /* a removal made on another copy (see flush): newer than this copy's own write -> gone here too; older -> this copy's value goes up */
          if (lv !== null && rt > lt){ _rm(k); meta[k] = rt; changed = true; moved.push(k); } else if (lv !== null && lt > rt) pending[k] = lv; return; }
        if (lv === null && lt > rt){ pending[k] = null; return; }   // 11/15: removed here after the account copy was written - push the removal, don't restore it
        if (lv === null || rt > lt){ if (lv !== rv){ _set(k, rv); changed = true; moved.push(k); } meta[k] = rt; } else if (lt > rt && lv !== rv){ pending[k] = lv; } });
      try{ for (var i=0;i<localStorage.length;i++){ var k = localStorage.key(i); if (SYNC.test(k) && !remote[k]) pending[k] = localStorage.getItem(k); } }catch(e){}
      saveMeta(); flush();
      /* every slip on the page listens for its keys: what the account brought shows at once (the sync reload below is held to one in 2 minutes) */
      moved.forEach(function(k){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: localStorage.getItem(k)})); } catch(e){} });
      return changed; }); }
  /* 12/19: coming back to a page that stayed open (another tab, the home-screen app, back/forward) asks the account again, so a slip changed
     on another copy shows here without a reload (pull() tells every slip what moved) */
  var lastPull = 0;
  function repull(){ if (!user || !ready || document.hidden || Date.now() - lastPull < 4000) return; lastPull = Date.now(); if (Object.keys(pending).length) flush(); pull(); }
  document.addEventListener('visibilitychange', repull); window.addEventListener('pageshow', function(e){ if (e.persisted) repull(); }); window.addEventListener('focus', repull);
  // ---- UI ----
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function scr(e){ var m = /^sc-([a-z]{2,5})$/.exec(e || ''); return m ? '<img class="scp" src="/s/scraps/' + m[1] + '.svg" alt="" width="40" height="40">' : /^ph-[0-9a-f]{16}$/.test(e || '') ? '<img class="scp" src="https://fuwiqijgkgbzvnfnsans.supabase.co/storage/v1/object/public/avatars/' + e.slice(3) + '.jpg" alt="" width="40" height="40" onerror="this.remove()">' : esc(e); }   /* 12/28: a Scraps picture or an emoji (scraps.py); 1/1: or their own photo (pfp.py) */
  var slot = document.getElementById('bsacct'); if(!slot) return;
  function prof(){ if (!user) return null; if (window.bsAccount.profile && window.bsAccount.profile.user_id === user.id) return window.bsAccount.profile; try { var p = JSON.parse(localStorage.getItem('bs_prof') || 'null'); return p && p.user_id === user.id ? p : null; } catch(e){ return null; } }
  // 11/19 (owner: "My BetSweep and my profile on the social page need to combine"): one identity. The header shows the avatar picked on My BetSweep.
  window.bsAccount.setProfile = function(p){ if (!p || !p.handle) return; window.bsAccount.profile = p; try { localStorage.setItem('bs_prof', JSON.stringify({user_id: p.user_id, handle: p.handle, color: p.color, emoji: p.emoji || null})); } catch(e){} paint(); document.dispatchEvent(new CustomEvent('bs-profile', {detail: p})); };
  function profLoad(){ if (!user || !sb.rpc) return; var c = prof(), fresh = 0; try { fresh = +sessionStorage.getItem('bs_prof_at') || 0; } catch(e){} if (c) window.bsAccount.profile = c; if (c && Date.now() - fresh < 600000) return;
    sb.rpc('feed_profile_me').then(function(r){ if (r && r.data && r.data.user_id && user && r.data.user_id === user.id){ try { sessionStorage.setItem('bs_prof_at', String(Date.now())); } catch(e){} window.bsAccount.setProfile(r.data); } }, function(){}); }
  function paint(){ if (user){ var e = user.email||'', pf = prof(), ini = pf && pf.emoji ? pf.emoji : ((pf && pf.handle ? pf.handle[0] : e[0])||'?').toUpperCase(); slot.innerHTML = '<a class="me" href="/me/" title="'+esc(e)+'"><i>'+scr(ini)+'</i>My BetSweep</a><button type="button" class="out" title="Sign out">Out</button>'; slot.querySelector('.out').addEventListener('click', function(){ sb.auth.signOut().then(function(){ location.reload(); }); });
      var tabs = document.querySelector('.sitenav .tabs'); if (tabs && !tabs.querySelector('.mout')){ var mo = document.createElement('a'); mo.href = '#'; mo.className = 'mout'; mo.textContent = 'Sign out'; mo.addEventListener('click', function(e){ e.preventDefault(); sb.auth.signOut().then(function(){ location.reload(); }); }); tabs.appendChild(mo); }
      var mm0 = tabs && tabs.querySelector('.mme'); if (mm0) mm0.parentNode.removeChild(mm0); }
    else { slot.innerHTML = '<button type="button" class="in">Sign in</button>'; slot.querySelector('.in').addEventListener('click', function(){ openDlg({from: 'header'}); });
      // 11/11: the Theme switch moved from the menu to My BetSweep (owner). Signed in, the header pill goes there; signed out there was no
      // way to the page from the menu, so the menu gets one line for it (the page works without an account: this browser's slips, record, theme).
      var tabs2 = document.querySelector('.sitenav .tabs'); if (tabs2 && !tabs2.querySelector('.mme')){ var mm = document.createElement('a'); mm.href = '/me/'; mm.className = 'mme' + (location.pathname.indexOf('/me/') === 0 ? ' on' : ''); mm.textContent = 'My BetSweep'; tabs2.appendChild(mm); } } }
  var dlg = null;
  window.bsAccount.signIn = function(o){ openDlg(o || {}); };
  window.bsAccount.oauth = function(provider, from){ if(!dlg) build(); window.bsAccount._oauth(provider, from); };   // 11/30: Messages (and any page) can open the sign-in box
  /* owner 12/17 ("rebuild the whole box", after "it seems very clunky"): one box for new and returning readers, in three steps.
     1. "Sign in or create your free account": what an account gets you, the email, "Email me a code", Google / Apple when switched on
        (GOOGLE / APPLE above, each needs its provider set up in Supabase), and "Use my phone number instead" when PHONE is on, and one line that continuing confirms 21+ and the Terms
        (the separate checkbox cost a tap and an error, and its label broke up on a phone). over21 / accepted_terms_at still go in the
        account's metadata.
     2. "Check your email": the code on its own step, sent to <email> - Change, a resend after 60 s (Supabase's own limit).
        12/17 bug: Supabase sends an 8-digit code, but the box said "6-digit" and tried the first 6 digits as soon as they were typed,
        so every reader saw "That code did not work" midway. Now it tries when 8 digits are in, or 6-7 after a 1.2 s pause (if the
        project is ever set back to 6), and never with fewer.
     3. "You're in": the slips that now follow them, push alerts (one tap, where this device can get them) and My BetSweep. Shown after
        any sign-in started from this box (code, email link or Google/Apple), also after the sync reload; not for the cash and win-watch
        asks, which show their own "You're In" Allow box.
     12/15: a page that asks with {from, title, lead} says why the box opened; PostHog hears sign_in_open / sign_in_sent {from}. */
  var DLG_H = 'Sign in or create your free account', DLG_P = '', dlgFrom = 'header', CODE_LEN = 8, WELCOME = 'bs_si_welcome';
  var DLG_WHY = '<ul class="why"><li>Your saved slips on every device</li><li>A push the moment a slip cashes</li><li>Your record, graded every week</li></ul>';
  function strack(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function wantWelcome(){ try { if(dlgFrom === 'cash' || dlgFrom === 'watch' || dlgFrom === 'nudge') return;   /* tgnudge.py shows its own sheet after a sign-in it started */ localStorage.setItem(WELCOME, JSON.stringify({t: Date.now()})); } catch(e){} }
  function step(n){ if(!dlg) return; [].forEach.call(dlg.querySelectorAll('[data-step]'), function(el){ el.hidden = el.getAttribute('data-step') !== String(n); }); }
  function build(){ dlg = document.createElement('div'); dlg.className = 'bsdlg'; dlg.hidden = true;
    var soc = (CFG.google ? '<button class="g" type="button" id="bsgoogle"><b class="gl" aria-hidden="true">G</b>Continue with Google</button>' : '')
      + (CFG.apple ? '<button class="g ap" type="button" id="bsapple">Continue with Apple</button>' : '');
    dlg.innerHTML = '<div class="box" role="dialog" aria-label="Sign in"><button class="x" type="button" aria-label="close">×</button>'
      + '<div data-step="1"><h2 id="bsh"></h2><p class="why" id="bswhy"></p>'
      + '<input type="email" id="bsemail" placeholder="you@email.com" autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false">'
      + (CFG.phone ? '<input type="tel" id="bsphone" placeholder="(555) 555-5555" autocomplete="tel-national" inputmode="tel" hidden>' : '')
      + '<button class="go" type="button" id="bsgo">Email me a code</button>' + (CFG.phone ? '<button type="button" class="lnk swap" id="bsswap">Use my phone number instead</button>' : '') + (soc ? '<p class="or">or</p>' + soc : '')
      + '<div class="msg" id="bsmsg"></div><small class="lg">By continuing you confirm you are 21 or older and accept the <a href="/terms/" target="_blank">Terms</a> and <a href="/privacy/" target="_blank">Privacy Policy</a>. No password, ever. Information only, please bet responsibly.</small></div>'
      + '<div data-step="2" hidden><h2 id="bsh2">Check your email</h2><p class="sent">We sent a code to <b id="bsto"></b> · <button type="button" class="lnk" id="bschg">Change</button></p>'
      + '<input type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="' + '0'.repeat(CODE_LEN) + '" id="bsotp" aria-label="Code from the email">'
      + '<button class="go" type="button" id="bsverify">Sign in</button><div class="msg" id="bsmsg2"></div>'
      + '<div class="row"><span>Signs in as soon as the code is in</span><button type="button" class="lnk" id="bsresend" disabled>Resend</button></div>'
      + '<small class="lg" id="bstip">On iPhone, tap the code above the keyboard to fill it in. The link in the email works too.</small></div>'
      + '<div data-step="3" hidden><div class="okh"><i aria-hidden="true">✓</i><h2>You’re in</h2></div><div class="kl" id="bskl"></div><button class="go" type="button" id="bsdone">Done</button></div></div>';
    document.body.appendChild(dlg);
    var em = '', ph = '', T = null, byPhone = false;
    function codeLen(){ return byPhone ? 6 : CODE_LEN; }   // Twilio Verify sends 6 digits; Supabase email codes are 8
    function phoneE164(v){ var d = String(v).replace(/[^\d+]/g, ''); if (/^\+\d{8,15}$/.test(d)) return d; d = d.replace(/\D/g, ''); if (d.length === 11 && d[0] === '1') d = d.slice(1); return d.length === 10 ? '+1' + d : ''; }
    function msg(id, t, err){ var m = dlg.querySelector(id); m.textContent = t; m.className = 'msg' + (err ? ' err' : ''); }
    function close(){ dlg.hidden = true; try { localStorage.removeItem(WELCOME); } catch(e){} }
    dlg.addEventListener('click', function(e){ if (e.target === dlg || e.target.closest('.x') || e.target.closest('#bsdone')) close(); });
    function timer(){ var b = dlg.querySelector('#bsresend'), left = 60; clearInterval(T); b.disabled = true;
      function tick(){ if(left <= 0){ clearInterval(T); b.disabled = false; b.textContent = 'Resend code'; return; } b.textContent = 'Resend in ' + Math.floor(left / 60) + ':' + ('0' + left % 60).slice(-2); left--; }
      tick(); T = setInterval(tick, 1000); }
    function send(again){ var b = dlg.querySelector(again ? '#bsresend' : '#bsgo'); b.disabled = true; if(!again) msg('#bsmsg', 'Sending…'); else msg('#bsmsg2', 'Sending a new code…');
      var meta = {over21: true, accepted_terms_at: new Date().toISOString()};
      (byPhone ? sb.auth.signInWithOtp({phone: ph, options: {channel: 'sms', data: meta}}) : sb.auth.signInWithOtp({email: em, options: {emailRedirectTo: location.origin + location.pathname, data: meta}})).then(function(r){ b.disabled = false;
        if (r.error){ var t = /rate|seconds/i.test(r.error.message) ? 'Please wait a minute before asking for another code.' : r.error.message; if(again) msg('#bsmsg2', t, true); else msg('#bsmsg', t, true); return; }
        strack('sign_in_sent', {from: dlgFrom, again: !!again, via: byPhone ? 'sms' : 'email'}); try { localStorage.setItem('bs_si_from', JSON.stringify({from: dlgFrom, t: Date.now()})); } catch(e){} wantWelcome();
        msg('#bsmsg', ''); msg('#bsmsg2', again ? 'New code sent. Use the newest ' + (byPhone ? 'text.' : 'email.') : ''); dlg.querySelector('#bsto').textContent = byPhone ? ph : em; var o = dlg.querySelector('#bsotp'); o.value = ''; o.placeholder = '0'.repeat(codeLen());
        dlg.querySelector('#bsh2').textContent = byPhone ? 'Check your texts' : 'Check your email';
        dlg.querySelector('#bstip').textContent = byPhone ? 'On iPhone, tap the code above the keyboard to fill it in.' : 'On iPhone, tap the code above the keyboard to fill it in. The link in the email works too.';
        step(2); timer(); setTimeout(function(){ o.focus(); }, 50); }); }
    dlg.querySelector('#bsgo').addEventListener('click', function(){
      if (byPhone){ ph = phoneE164(dlg.querySelector('#bsphone').value); if(!ph){ msg('#bsmsg', 'Enter a 10-digit US phone number.', true); return; } send(false); return; }
      em = dlg.querySelector('#bsemail').value.trim(); if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)){ msg('#bsmsg', 'Enter your email.', true); return; } send(false); });
    var sw = dlg.querySelector('#bsswap'); if (sw) sw.addEventListener('click', function(){ byPhone = !byPhone; var e1 = dlg.querySelector('#bsemail'), p1 = dlg.querySelector('#bsphone');
      e1.hidden = byPhone; p1.hidden = !byPhone; dlg.querySelector('#bsgo').textContent = byPhone ? 'Text me a code' : 'Email me a code'; sw.textContent = byPhone ? 'Use my email instead' : 'Use my phone number instead'; msg('#bsmsg', ''); (byPhone ? p1 : e1).focus(); });
    var p0 = dlg.querySelector('#bsphone'); if (p0) p0.addEventListener('keydown', function(e){ if (e.key === 'Enter') dlg.querySelector('#bsgo').click(); });
    dlg.querySelector('#bsemail').addEventListener('keydown', function(e){ if (e.key === 'Enter') dlg.querySelector('#bsgo').click(); });
    dlg.querySelector('#bschg').addEventListener('click', function(){ clearInterval(T); step(1); var i = dlg.querySelector(byPhone ? '#bsphone' : '#bsemail'); i.value = byPhone ? ph : em; i.focus(); });
    dlg.querySelector('#bsresend').addEventListener('click', function(){ send(true); });
    var vin = dlg.querySelector('#bsotp'), vb = dlg.querySelector('#bsverify'), busy = false, W = null;
    function verify(){ var code = vin.value.replace(/\D/g, ''); clearTimeout(W); if (busy) return; if (code.length < 6){ msg('#bsmsg2', 'Enter the ' + codeLen() + '-digit code from the ' + (byPhone ? 'text.' : 'email.'), true); return; }
      busy = true; vb.disabled = true; msg('#bsmsg2', 'Signing in…');
      (byPhone ? sb.auth.verifyOtp({phone: ph, token: code, type: 'sms'}) : sb.auth.verifyOtp({email: em, token: code, type: 'email'})).then(function(v){ busy = false; vb.disabled = false;
        if (v.error){ msg('#bsmsg2', /expired|invalid/i.test(v.error.message) ? 'That code didn’t work. Check it against the newest ' + (byPhone ? 'text' : 'email') + ', or tap Resend.' : v.error.message, true); vin.select(); return; }
        msg('#bsmsg2', ''); }); }
    vb.addEventListener('click', verify); vin.addEventListener('keydown', function(e){ if (e.key === 'Enter') verify(); });
    vin.addEventListener('input', function(){ var n = vin.value.replace(/\D/g, '').length; clearTimeout(W); msg('#bsmsg2', ''); if (n >= codeLen()) verify(); else if (n >= 6) W = setTimeout(verify, 1200); });
    function oauth(provider){ strack('sign_in_sent', {from: dlgFrom, via: provider}); try { localStorage.setItem('bs_si_from', JSON.stringify({from: dlgFrom, t: Date.now()})); } catch(e){} wantWelcome();
      sb.auth.signInWithOAuth({provider: provider, options: {redirectTo: location.origin + location.pathname}}); }
    window.bsAccount._oauth = function(provider, from){ if (from) dlgFrom = String(from).slice(0, 20); oauth(provider); };   /* tgnudge.py: Google straight from its sheet */
    var g = dlg.querySelector('#bsgoogle'); if (g) g.addEventListener('click', function(){ oauth('google'); });
    var ap = dlg.querySelector('#bsapple'); if (ap) ap.addEventListener('click', function(){ oauth('apple'); }); }
  function openDlg(o){ o = o && o.from ? o : {from: 'header'}; dlgFrom = String(o.from).slice(0, 20); if(!dlg) build();
    dlg.querySelector('#bsh').textContent = o.title || DLG_H; var w = dlg.querySelector('#bswhy'), nw = document.createElement('div'); nw.innerHTML = o.lead ? '<p class="why"></p>' : DLG_WHY; nw = nw.firstChild; nw.id = 'bswhy'; if (o.lead) nw.textContent = o.lead; w.parentNode.replaceChild(nw, w);
    dlg.querySelector('#bsmsg').textContent = ''; step(1);
    strack('sign_in_open', {from: dlgFrom});
    dlg.hidden = false;
    /* tgnudge.py: an email typed in its sheet goes straight to the code step ({email, go}) */
    if (o.email){ var ie = dlg.querySelector('#bsemail'); ie.value = String(o.email).slice(0, 120); if (o.go){ dlg.querySelector('#bsgo').click(); return; } }
    setTimeout(function(){ var i = dlg.querySelector('#bsemail'); if(i) i.focus(); }, 50); }
  /* step 3 after a sign-in this box started (the code here, the email link in another tab, or the Google / Apple round trip) */
  function welcome(u){ var w = null; try { w = JSON.parse(localStorage.getItem(WELCOME) || 'null'); } catch(e){} if(!w || Date.now() - w.t > 3600e3) return;
    if(!dlg) build(); var n = 0; try { for (var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i), v = localStorage.getItem(k); if (/^bs_(slips_w\d+|xslips)$/.test(k) && v && v.length > 4) try { n += (JSON.parse(v) || []).length || 0; } catch(x){} } } catch(e){}
    var K = window.bsPushKeep, ios = /iphone|ipad|ipod/i.test(navigator.userAgent), sa = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
    var canPush = K && K.supported && K.supported() && !(ios && !sa) && (typeof Notification === 'undefined' || Notification.permission !== 'denied');
    var rows = '<div><span>' + (n ? 'Your ' + n + ' saved slip' + (n === 1 ? '' : 's') + ' now follow' + (n === 1 ? 's' : '') + ' you to any device' : 'What you save now follows you to any device') + '</span><b class="ok">✓</b></div>'
      + (canPush ? '<div id="bswpush"><span>A push the moment a slip cashes</span><button type="button" class="lnk" id="bswon">Turn on</button></div>' : '')
      + '<div><span>Your record, graded every week</span><a class="lnk" href="/me/">My BetSweep</a></div>';
    dlg.querySelector('#bskl').innerHTML = rows; step(3); dlg.hidden = false; strack('sign_in_welcome', {slips: n, push: !!canPush});
    var on = dlg.querySelector('#bswon'); if (on) on.addEventListener('click', function(){ on.disabled = true; on.textContent = 'Turning on…';
      K.turnOn().then(function(r){ return K.save(r.sub.endpoint, {promo: true}); }).then(function(){ on.outerHTML = '<b class="ok">On ✓</b>'; try { if(window.bsAlertAsk) window.bsAlertAsk.paintSw(true); } catch(e){} strack('alerts_on', {from: 'welcome'}); },
        function(){ on.disabled = false; on.textContent = 'Turn on'; toast(typeof Notification !== 'undefined' && Notification.permission === 'denied' ? 'Notifications are off for BetSweep. Allow them in Settings.' : 'Alerts stay off.'); }); });
    if (K && K.keep && canPush) K.keep(false).then(function(res){ if (res && res.sub && on && dlg.contains(on)) on.outerHTML = '<b class="ok">On ✓</b>'; }, function(){}); }
  document.addEventListener('bs-account', function(e){ if (e.detail && e.detail.user) setTimeout(function(){ welcome(e.detail.user); }, 250); });
  /* 12/17: a Google / Apple sign-in carries no metadata of ours, so the box's "By continuing you confirm 21+ and accept the Terms" is
     written to the account once, like an email sign-in does it */
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; if (!u || !sb.auth.updateUser) return; var m = u.user_metadata || {};
    if (m.over21 || (u.app_metadata && u.app_metadata.provider === 'email')) return;
    sb.auth.updateUser({data: {over21: true, accepted_terms_at: new Date().toISOString()}}).then(function(){}, function(){}); });
  function toast(t){ var el = document.createElement('div'); el.textContent = t; el.style.cssText = 'position:fixed;left:50%;bottom:70px;transform:translateX(-50%);background:#1b1a17;color:#fff;padding:9px 14px;border-radius:999px;font:13px IBM Plex Sans,system-ui,sans-serif;z-index:120;box-shadow:0 8px 24px rgba(0,0,0,.3)'; document.body.appendChild(el); setTimeout(function(){ el.remove(); }, 3500); }
  function onSession(s){ var u = s && s.user; if (u && (!user || user.id !== u.id)){ user = u; window.bsAccount.user = u; paint(); profLoad(); lastPull = Date.now(); pull().then(function(changed){ ready = true; document.dispatchEvent(new CustomEvent('bs-account', {detail: {user: u, changed: changed}})); if (changed && !/\/me\//.test(location.pathname)){ toast('Synced from your account');
        // 11/15 (owner video: the builder "freaking out flashing"): a page that rewrote a synced key on load made every pull look like a change, so
        // the page reloaded itself over and over. One sync reload per tab per 2 minutes; past that the synced data shows on the next visit.
        var last = 0; try { last = +sessionStorage.getItem('bs_sync_rl') || 0; } catch(e){}
        if (Date.now() - last > 120000){ try { sessionStorage.setItem('bs_sync_rl', String(Date.now())); } catch(e){} setTimeout(function(){ location.reload(); }, 900); } } }); }
    else if (!u){ user = null; window.bsAccount.user = null; ready = false; paint(); document.dispatchEvent(new CustomEvent('bs-account', {detail: {user: null}})); } }
  paint();
  sb.auth.getSession().then(function(r){ onSession(r.data && r.data.session); });
  sb.auth.onAuthStateChange(function(ev, s){ if (ev === 'SIGNED_IN' || ev === 'INITIAL_SESSION' || ev === 'TOKEN_REFRESHED') onSession(s); if (ev === 'SIGNED_OUT') onSession(null); if (ev === 'SIGNED_IN' && dlg) dlg.hidden = true; });
})();

/* owner 12/13: "make it like Apple does when there's a popup that says share push notifications" + "Turn on or off push alerts".
   1. An Apple-style ask ("BetSweep" Would Like to Send You Notifications, Not Now / Allow) for SIGNED-IN readers only (owner's pick:
      alerts follow the account, so Allow must work in one tap). Shown from the second page a device opens, never on My BetSweep (its
      card does the same job), never while another box is open, and only while the browser has not been asked yet (permission
      "default"), alerts are off and the reader never switched them off on this device. Not Now rests 7 days; after 3 Not Nows it stops.
      Allow is the tap the browser needs: it calls the real permission prompt at once (iPhone refuses one that does not come from a tap).
   2. On an iPhone in Safari (not the Home Screen app) alerts cannot work at all, so the same box says how to add BetSweep to the
      Home Screen instead (its own 7-day rest and 3-time cap).
   3. "Push alerts  On/Off" in the Menu on every page (phones and tablets; a wide screen has no Menu button, so there the box and
      toast point to My BetSweep), signed in: one tap turns this device on (the same permission prompt) or off
      (bsPushKeep.turnOff, which also keeps it off). My BetSweep > Slip alerts keeps the finer choices. */
(function(){
  var K = window.bsPushKeep, ASK = 'bs_alert_ask', PV = 'bs_pv', DAY = 864e5;
  if(!K) return;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  var onMe = location.pathname.indexOf('/me/') === 0;
  function A(){ return window.bsAccount || {}; }
  function get(k){ try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch(e){ return null; } }
  function set(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch(e){} }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  var pv = (+get(PV) || 0) + 1; set(PV, pv);
  var CSS = '.bsask{position:fixed;inset:0;z-index:130;display:flex;align-items:center;justify-content:center;background:rgba(0,0,0,.42);padding:20px;opacity:0;transition:opacity .18s}'
    + '.bsask.in{opacity:1}.bsask .al{width:280px;max-width:100%;background:var(--card,#152230);color:var(--ink,#efe9da);border-radius:16px;text-align:center;overflow:hidden;box-shadow:0 18px 50px rgba(0,0,0,.45);transform:scale(1.08);transition:transform .2s;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","IBM Plex Sans",system-ui,sans-serif}'
    + '.bsask.in .al{transform:none}.bsask .ic{width:52px;height:52px;border-radius:12px;margin:18px auto 0;display:block}'
    + '.bsask h2{font:600 17px/1.3 -apple-system,BlinkMacSystemFont,"SF Pro Text","IBM Plex Sans",system-ui,sans-serif;margin:10px 16px 4px;letter-spacing:-.01em}'
    + '.bsask p{font-size:13px;line-height:1.4;margin:0 16px 16px;color:var(--ink,#efe9da);opacity:.86}.bsask p .sh{display:inline-block;vertical-align:-3px}'
    + '.bsask .bt{display:flex;border-top:1px solid var(--line,#2a3b4b)}.bsask .bt button{flex:1;background:none;border:0;color:#0a84ff;font:400 17px/1 -apple-system,BlinkMacSystemFont,"SF Pro Text","IBM Plex Sans",system-ui,sans-serif;padding:13px 0;cursor:pointer;-webkit-tap-highlight-color:transparent}'
    + '.bsask .bt button+button{border-left:1px solid var(--line,#2a3b4b);font-weight:600}.bsask .bt button:active{background:rgba(127,127,127,.15)}.bsask .bt button:focus{outline:none}.bsask .bt button:focus-visible{outline:2px solid #0a84ff;outline-offset:-3px}'
    + '[data-theme="light"] .bsask .bt button{color:#007aff}'
    + '.bstoast2{position:fixed;left:50%;bottom:70px;transform:translateX(-50%);background:#1b1a17;color:#fff;padding:9px 14px;border-radius:999px;font:13px IBM Plex Sans,system-ui,sans-serif;z-index:131;box-shadow:0 8px 24px rgba(0,0,0,.3);max-width:90vw;text-align:center}'
    + '.sitenav .tabs a.malert{display:flex;align-items:center;justify-content:space-between;gap:10px}.malert .sw{position:relative;width:38px;height:22px;border-radius:999px;background:var(--line,#2a3b4b);flex:none;transition:background .15s}'
    + '.malert .sw:after{content:"";position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff;transition:transform .15s;box-shadow:0 1px 3px rgba(0,0,0,.3)}.malert.ison .sw{background:#34c759}.malert.ison .sw:after{transform:translateX(16px)}'
    + '@media (min-width:1241px){.sitenav .tabs a.malert{display:none}}';   /* a wide screen shows the menu as a row of tabs (no Menu button): the switch is on My BetSweep there */
  function style(){ if(document.getElementById('bsaskcss')) return; var s = document.createElement('style'); s.id = 'bsaskcss'; s.textContent = CSS; document.head.appendChild(s); }
  function toast(t){ style(); var el = document.createElement('div'); el.className = 'bstoast2'; el.textContent = t; document.body.appendChild(el); setTimeout(function(){ el.remove(); }, 4200); }
  var SHARE = '<svg class="sh" viewBox="0 0 24 24" width="16" height="16" aria-label="Share"><path d="M12 3v12M8 7l4-4 4 4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 11H5v10h14V11h-1" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';
  function where(){ return window.innerWidth > 1240 ? 'My BetSweep' : 'the Menu'; }
  var open = null;
  /* the box: title, words, [left, right]; right is the bold one, as on an iPhone */
  function box(kind, title, html, left, right, onRight, onLeft){
    if(open) return null; style();
    var w = document.createElement('div'); w.className = 'bsask'; w.id = 'bsask'; w.setAttribute('data-kind', kind);
    w.innerHTML = '<div class="al" role="alertdialog" aria-modal="true" aria-labelledby="bsaskt" aria-describedby="bsaskp"><img class="ic" src="/apple-touch-icon.png" alt=""><h2 id="bsaskt"></h2><p id="bsaskp"></p><div class="bt"><button type="button" class="no"></button><button type="button" class="yes"></button></div></div>';
    w.querySelector('h2').textContent = title; w.querySelector('p').innerHTML = html;
    w.querySelector('.no').textContent = left; w.querySelector('.yes').textContent = right;
    function close(){ document.removeEventListener('keydown', esc); w.classList.remove('in'); setTimeout(function(){ w.remove(); }, 200); open = null; }
    function esc(e){ if(e.key === 'Escape'){ close(); if(onLeft) onLeft(); } }
    w.querySelector('.no').addEventListener('click', function(){ close(); if(onLeft) onLeft(); });
    w.querySelector('.yes').addEventListener('click', function(){ close(); onRight(); });
    document.addEventListener('keydown', esc);
    document.body.appendChild(w); open = w; requestAnimationFrame(function(){ w.classList.add('in'); }); setTimeout(function(){ w.classList.add('in'); }, 30);
    return w;
  }
  function turnOn(){
    return K.turnOn().then(function(){ toast('Alerts are on. Turn them off any time in ' + where() + '.'); paintSw(true); return true; }, function(e){
      var t = String(e && (e.message || e));
      if(typeof Notification !== 'undefined' && Notification.permission === 'denied') toast('Notifications are off for BetSweep. Allow them in Settings to get alerts.');
      else toast(/not allowed/i.test(t) ? 'Alerts stay off.' : 'Could not turn alerts on: ' + t);
      paintSw(false); return false; });
  }
  function homeTip(){
    box('ios', 'Get Alerts on Your iPhone', 'iPhone only sends alerts from BetSweep on your Home Screen. Tap Share ' + SHARE + ', then <b>Add to Home Screen</b>, open BetSweep from there and sign in.', 'Not Now', 'OK', function(){ track('alerts_ask', {kind: 'ios', a: 'ok'}); }, function(){ track('alerts_ask', {kind: 'ios', a: 'not_now'}); });
  }
  function askOn(){
    box('push', '“BetSweep” Would Like to Send You Notifications', 'A heads-up when a player on your slip is ruled out, when a BetSweep slip posts and when your legs hit. Change it any time in ' + where() + '.', 'Not Now', 'Allow',
      function(){ track('alerts_ask', {kind: 'push', a: 'allow'}); turnOn(); },
      function(){ track('alerts_ask', {kind: 'push', a: 'not_now'}); });
  }
  /* the rest between asks: 7 days, at most 3 asks per kind on this device */
  function due(kind){ var a = get(ASK) || {}, r = a[kind] || {}; return (r.n || 0) < 3 && Date.now() - (r.t || 0) > 7 * DAY; }
  function spend(kind){ var a = get(ASK) || {}, r = a[kind] || {}; a[kind] = {n: (r.n || 0) + 1, t: Date.now()}; set(ASK, a); }
  function busy(){ var d = document.querySelector('.bsdlg'); if(d && !d.hidden) return true; return !!open || document.hidden || (document.getElementById('sitenav') || {className: ''}).className.indexOf('open') >= 0; }
  var tried = false;
  function maybeAsk(){
    if(tried || onMe || pv < 2) return; var u = A().user; if(!u) return;
    var n = K.note();
    if(n.on === 0 && n.u === u.id) return;   // switched off on this device: never asked again
    if(ios && !standalone){ if(!due('ios')) return; tried = true; setTimeout(function(){ if(busy()) return; spend('ios'); homeTip(); track('alerts_ask_shown', {kind: 'ios'}); }, 3500); return; }
    if(!K.supported() || Notification.permission !== 'default' || !due('push')) return;
    tried = true;
    K.keep(false).then(function(res){ if(res && res.sub) return;
      setTimeout(function(){ if(busy() || Notification.permission !== 'default') return; spend('push'); askOn(); track('alerts_ask_shown', {kind: 'push'}); }, 3500); });
  }
  /* the switch in the Menu */
  var swOn = false;
  function paintSw(on){ swOn = !!on; var a = document.querySelector('.sitenav .tabs .malert'); if(!a) return; a.classList.toggle('ison', swOn); a.setAttribute('aria-checked', swOn ? 'true' : 'false'); a.setAttribute('aria-label', 'Push alerts ' + (swOn ? 'on' : 'off')); }
  function menuSw(u){
    var tabs = document.querySelector('.sitenav .tabs'); if(!tabs) return; var a = tabs.querySelector('.malert');
    var can = K.supported() || (ios && !standalone);
    if(!u || !can){ if(a) a.remove(); return; }
    style();
    if(!a){ a = document.createElement('a'); a.href = '#'; a.className = 'malert'; a.setAttribute('role', 'switch'); a.innerHTML = '<span class="lb">Push alerts</span><span class="sw" aria-hidden="true"></span>';
      var out = tabs.querySelector('.mout'); if(out) tabs.insertBefore(a, out); else tabs.appendChild(a);
      a.addEventListener('click', function(e){ e.preventDefault();
        if(!K.supported()){ homeTip(); return; }
        if(Notification.permission === 'denied'){ toast('Notifications are blocked for betsweep.co in this browser’s settings. Allow them there, then reload.'); return; }
        if(swOn){ paintSw(false); K.turnOff().then(function(){ track('alerts_off', {from: 'menu'}); toast('Alerts are off on this device.'); }, function(){ toast('Alerts are off on this device.'); }); }
        else { paintSw(true); turnOn(); }
      }); }
    paintSw(false);
    if(K.supported() && Notification.permission === 'granted') K.keep(false).then(function(res){ paintSw(!!(res && res.sub)); });
  }
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; menuSw(u); if(u) setTimeout(maybeAsk, 400); });
  window.bsAlertAsk = {ask: askOn, homeTip: homeTip, box: box, toast: toast, busy: busy, paintSw: paintSw, where: where, SHARE: SHARE};
})();

/* owner 12/15 (picked "All three" on the sign-up gap): 0 sign-ups since 12/11 while 12 outside readers tapped a slip's FanDuel button.
   The ask now comes at the moment of value: right after a reader sends a BetSweep slip to the sportsbook, "Get a Push When This Cashes".
   - Only for a BetSweep slip (a promo card, or a /b/w<week>-<slot>/ page) whose games are not over yet: the alert service tells every
     device with push_subs.promo = true the moment such a slip cashes (slip-alerts.ts promoWin), so the promise is one it keeps.
   - Shown when the reader comes back from the sportsbook (or 4 s after the tap if the page never left), never on top of another box.
   - Alerts stay for SIGNED-IN readers only (owner 12/13): signed out, the right button opens the sign-in box with a line that says why,
     and once signed in (same page, or the email link's page within the hour) one more box asks Allow, the tap the browser needs.
     Signed in, Notify Me is that tap. Either way it turns this device on and sets promo = true (slip posts and cashes).
   - An iPhone Safari tab cannot get pushes at all: the box says how to add BetSweep to the Home Screen instead.
   - Rests: at most once a day; Not Now rests 3 days; after 3 Not Nows it stops. Never again once this device has promo alerts on.
   PostHog: cash_ask_shown {kind}, cash_ask {kind, a}, cash_on {}; the sign-in box adds sign_in_open / sign_in_sent {from: 'cash'}. */
(function(){
  var K = window.bsPushKeep, AA = window.bsAlertAsk; if(!K || !AA) return;
  var CK = 'bs_cash_ask', WANT = 'bs_cash_want', PEND = 'bs_cash_pend', DAY = 864e5;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  var path = location.pathname.replace(/index\.html$/, '');
  if(/^\/(nba|cbb|nhl|mlb|cfb|epl|bundesliga|laliga|seriea|mls|ligue1|ucl|europa|conference|facup|carabao|copadelrey|dfbpokal|coppaitalia)(\/|$)/.test(path)) return;   // the cash alert covers NFL BetSweep slips only
  function get(k, st){ try { return JSON.parse((st || localStorage).getItem(k) || 'null'); } catch(e){ return null; } }
  function set(k, v, st){ try { (st || localStorage).setItem(k, JSON.stringify(v)); } catch(e){} }
  function del(k, st){ try { (st || localStorage).removeItem(k); } catch(e){} }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function user(){ return (window.bsAccount || {}).user || null; }
  /* this device already gets slip posts and cashes: the row says so, or (a check under half an hour old returns no row) the device's note */
  function hasPromo(res){ if(!res || !res.sub) return false; if(res.row) return !!res.row.promo; var n = K.note(); return n.on === 1 && n.ep === res.sub.endpoint && !!(n.c && n.c.promo); }
  function due(){ var r = get(CK) || {}; if(r.on) return false; return (r.no || 0) < 3 && Date.now() - (r.t || 0) > (r.no ? 3 * DAY : DAY); }
  function spend(no){ var r = get(CK) || {}; r.t = Date.now(); if(no) r.no = (r.no || 0) + 1; set(CK, r); }
  function done(){ var r = get(CK) || {}; r.on = 1; set(CK, r); }
  /* a BetSweep slip whose games are not over: its last kickoff is on the card or the /b/ page */
  function slipOf(a){
    var art = a.closest('article.promo, article.pbtail'), host = art || (/^\/b\/w\d+-\d+\/$/.test(path) ? document.querySelector('[data-last-ko]') : null);
    if(!host) return null;
    var lk = +(host.getAttribute('data-last-ko') || 0); if(!lk || Date.now() > lk + 4 * 3600e3) return null;
    return {sweep: !!(art ? art.classList.contains('sweep') : /^daily sweep/i.test(document.title)), t: Date.now()};
  }
  document.addEventListener('click', function(e){
    var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a || !/^https?:\/\/[^\/]*fanduel\./i.test(a.getAttribute('href') || '')) return;
    var sl = slipOf(a); if(!sl || !due()) return;
    set(PEND, sl, sessionStorage); setTimeout(maybe, 4000);
  }, true);
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) setTimeout(maybe, 700); });
  addEventListener('pageshow', function(){ setTimeout(maybe, 900); });
  function on(kind){
    return K.turnOn().then(function(r){ return K.save(r.sub.endpoint, {promo: true}); }).then(function(r){
      if(r && r.error) throw new Error(r.error.message);
      done(); AA.paintSw(true); track('cash_on', {kind: kind});
      AA.toast('Done. You get a push the moment it cashes (and when a new BetSweep slip posts). Turn alerts off any time in ' + AA.where() + '.');
    }, function(e){
      var t = String(e && (e.message || e));
      if(typeof Notification !== 'undefined' && Notification.permission === 'denied') AA.toast('Notifications are off for BetSweep. Allow them in Settings to get alerts.');
      else AA.toast(/not allowed/i.test(t) ? 'Alerts stay off.' : 'Could not turn alerts on: ' + t);
    });
  }
  function ask(kind, title, html, right, go){
    if(!AA.box('cash', title, html, 'Not Now', right, function(){ track('cash_ask', {kind: kind, a: 'yes'}); go(); }, function(){ spend(true); track('cash_ask', {kind: kind, a: 'not_now'}); })) return false;
    spend(false); track('cash_ask_shown', {kind: kind}); return true;
  }
  var tries = 0;
  function maybe(){
    var p = get(PEND, sessionStorage); if(!p) return;
    if(Date.now() - p.t > 30 * 60e3 || !due()){ del(PEND, sessionStorage); return; }
    if(document.hidden) return;
    if(AA.busy()){ if(++tries < 5) setTimeout(maybe, 2500); return; }
    del(PEND, sessionStorage);
    var T = 'Get a Push When This Cashes';
    if(ios && !standalone){
      ask('ios', T, 'iPhone sends BetSweep alerts only from the Home Screen app. Tap Share ' + AA.SHARE + ', then <b>Add to Home Screen</b>, open BetSweep there and sign in.', 'OK', function(){});
      return;
    }
    if(!K.supported() || Notification.permission === 'denied') return;
    if(!user()){
      ask('signin', T, 'We’ll send a push the moment the last leg hits. Alerts come with a free BetSweep account: one email code, no password.', 'Sign In', function(){
        set(WANT, {t: Date.now()});
        if(window.bsAccount && window.bsAccount.signIn) window.bsAccount.signIn({from: 'cash', title: 'Sign in for your cash alert', lead: 'Enter your email and type the code we send (no password). One more tap after that turns on a push for the moment this slip cashes.'});
      });
      return;
    }
    K.keep(false).then(function(res){
      if(hasPromo(res)){ done(); return; }
      ask('push', T, '“BetSweep” will send a push the moment the last leg hits. You’ll also hear when a new BetSweep slip posts.', 'Notify Me', function(){ on('push'); });
    });
  }
  /* signed in from the cash ask (this page, or the page the email link opened): one more box, because Allow must come from a tap */
  document.addEventListener('bs-account', function(e){
    var u = e.detail && e.detail.user, w = get(WANT); if(!u || !w) return; del(WANT);
    if(Date.now() - w.t > 3600e3 || (ios && !standalone) || !K.supported() || Notification.permission === 'denied') return;
    setTimeout(function(){
      K.keep(false).then(function(res){
        if(hasPromo(res)){ done(); AA.toast('You’re signed in. Cash alerts are already on for this device.'); return; }
        ask('after_signin', 'You’re In', 'One more tap: allow notifications and we’ll push you the moment this slip cashes.', 'Allow', function(){ on('after_signin'); });
      });
    }, 300);
  });
})();

/* "Tell me if it wins" (owner 12/16). winwatch.py says how it works. */
(function(){
  var K = window.bsPushKeep, AA = window.bsAlertAsk;
  var KEY = 'bs_watch', DEV = 'bs_watch_dev', WANT = 'bs_watch_want', DAY = 864e5, KEEP = 5 * DAY;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  function get(k){ try { var a = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function put(k, a){ try { if(a.length) localStorage.setItem(k, JSON.stringify(a)); else localStorage.removeItem(k); } catch(e){} }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function user(){ return (window.bsAccount || {}).user || null; }
  function fresh(a){ var t = Date.now(); return a.filter(function(s){ return s && s.id && t - (+s.at || 0) < KEEP; }); }
  function merge(a, b){ var seen = {}, out = []; a.concat(b).forEach(function(s){ if(s && s.id && !seen[s.id]){ seen[s.id] = 1; out.push(s); } }); return fresh(out).slice(-30); }
  function sig(legs){ return (legs || []).map(function(l){ return String(l.sp || 'nfl').toLowerCase() + ':' + (l.k || l.id || ''); }).sort().join('\n'); }
  function all(){ return merge(get(KEY), get(DEV)); }
  /* the slip as the service needs it: its sport, the leg's id in that sport's results file, the game, the words, the NFL key */
  function compact(rec){
    return {id: String(rec.id), name: String(rec.name || 'Your slip').slice(0, 60), w: rec.w || null, at: Date.now(), odds: rec.odds != null ? rec.odds : null,
      legs: (rec.legs || []).map(function(l){ var x = {sp: String(l.sp || 'nfl').toLowerCase(), id: String(l.id || l.k || ''), g: l.g != null ? String(l.g) : '', n: String(l.n || '').slice(0, 80)};
        if(l.l) x.l = String(l.l).slice(0, 60); if(l.k) x.k = String(l.k); return x; })};
  }
  function watching(legs){ var s = sig(legs); return !!s && all().some(function(x){ return sig(x.legs) === s; }); }
  /* signed in: the device's waiting slips join the account's list */
  function settle(){ if(!user()) return; var d = get(DEV); if(!d.length) return; put(KEY, merge(get(KEY), d)); put(DEV, []); }
  function on(kind, from){
    if(!K) return Promise.resolve(false);
    return K.turnOn().then(function(){ track('watch_on', {from: from || '', kind: kind}); if(AA) AA.paintSw(true);
      AA.toast('Done. We’ll push you the moment it cashes.'); return true; }, function(e){
      var t = String(e && (e.message || e));
      if(typeof Notification !== 'undefined' && Notification.permission === 'denied') AA.toast('Notifications are off for BetSweep. Allow them in Settings to get the alert.');
      else AA.toast(/not allowed/i.test(t) ? 'Saved. Alerts stay off, so check My BetSweep for the result.' : 'Saved, but alerts could not turn on: ' + t);
      return false; });
  }
  function box(kind, title, html, right, go, from){
    if(!AA) return false;
    if(!AA.box('watch', title, html, 'Not Now', right, function(){ go(); }, function(){ track('watch_ask', {kind: kind, a: 'not_now', from: from}); AA.toast('Saved to My BetSweep. No alert.'); })){ AA.toast('Saved. Tap the button again in a moment to turn on the alert.'); return false; }
    track('watch_ask', {kind: kind, a: 'shown', from: from}); return true;
  }
  function ask(from){
    var T = 'Get a Push When It Wins';
    if(ios && !standalone){
      box('ios', T, 'Saved. iPhone sends BetSweep alerts only from the Home Screen app: tap Share ' + (AA ? AA.SHARE : '') + ', then <b>Add to Home Screen</b>, open BetSweep there and sign in' + (user() ? '' : ' (sign in here first and this slip comes with you)') + '.', 'OK', function(){ if(!user() && window.bsAccount && window.bsAccount.signIn) window.bsAccount.signIn({from: 'watch', title: 'Sign in to keep this slip', lead: 'Enter your email and type the code we send (no password). Your watched slip follows you to the Home Screen app.'}); }, from);
      return;
    }
    if(!K || !K.supported()){ AA && AA.toast('Saved to My BetSweep. This browser can’t get alerts.'); return; }
    if(Notification.permission === 'denied'){ AA.toast('Saved. Notifications are blocked for BetSweep in this browser’s settings, so check My BetSweep for the result.'); return; }
    if(!user()){
      box('signin', T, 'We’ll send one push the moment every leg hits. Alerts come with a free BetSweep account: one email code, no password.', 'Sign In', function(){
        try { localStorage.setItem(WANT, JSON.stringify({t: Date.now(), from: from})); } catch(e){}
        track('watch_ask', {kind: 'signin', a: 'yes', from: from});
        if(window.bsAccount && window.bsAccount.signIn) window.bsAccount.signIn({from: 'watch', title: 'Sign in for your win alert', lead: 'Enter your email and type the code we send (no password). One more tap after that turns on the push for when your slip cashes.'});
      }, from);
      return;
    }
    K.keep(false).then(function(res){
      if(res && res.sub){ track('watch_on', {from: from, kind: 'already'}); AA.toast('Watching it. We’ll push you the moment it cashes.'); return; }
      box('push', T, '“BetSweep” will send one push the moment every leg on this slip hits.', 'Allow', function(){ track('watch_ask', {kind: 'push', a: 'yes', from: from}); on('push', from); }, from);
    });
  }
  /* rec: a saved slip {id, name, w, odds, legs: [{sp, id, g, n, l, k}]}; from: 'easy' | 'nfl' | <sport>. Returns false when there is nothing to watch. */
  function add(rec, from){
    if(!rec || !rec.legs || !rec.legs.length) return false;
    var c = compact(rec);
    if(!watching(c.legs)){ if(user()) put(KEY, merge(get(KEY), [c])); else put(DEV, merge(get(DEV), [c])); }
    track('watch_tap', {from: from || '', legs: c.legs.length, signed: !!user()});
    ask(from || '');
    return true;
  }
  document.addEventListener('bs-account', function(e){
    var u = e.detail && e.detail.user; if(!u) return; settle();
    var w = null; try { w = JSON.parse(localStorage.getItem(WANT) || 'null'); } catch(x){}
    if(!w) return; try { localStorage.removeItem(WANT); } catch(x){}
    if(Date.now() - w.t > 3600e3 || (ios && !standalone) || !K || !K.supported() || Notification.permission === 'denied') return;
    setTimeout(function(){ K.keep(false).then(function(res){
      if(res && res.sub){ track('watch_on', {from: w.from || '', kind: 'already'}); AA.toast('You’re signed in. We’ll push you the moment your slip cashes.'); return; }
      box('after_signin', 'You’re In', 'One more tap: allow notifications and we’ll push you the moment your slip cashes.', 'Allow', function(){ on('after_signin', w.from); }, w.from || '');
    }); }, 300);
  });
  window.bsWatch = {add: add, watching: watching, list: all};
})();

(function(){ if(window.bsPriceAsk) return;
  var KEY = 'bs_pricewatch', DEV = 'bs_pricewatch_dev', WANT = 'bs_pricewatch_want', MAX = 10, KEEP = 5 * 3600e3, LAD = [-500,-450,-400,-350,-300,-250,-200,-190,-180,-170,-160,-150,-140,-130,-120,-110,100,110,120,130,140,150,160,170,180,190,200,225,250,275,300,325,350,375,400,425,450,475,500,550,600,650,700,750,800,850,900,950,1000,1100,1200,1300,1400,1500,1600,1700,1800,1900,2000,2500,3000,4000,5000], EV = null, K = window.bsPushKeep, AA = window.bsAlertAsk;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1), home = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  function get(k){ try { var a = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function put(k, a){ try { if(a.length) localStorage.setItem(k, JSON.stringify(a)); else if(localStorage.getItem(k) != null) localStorage.setItem(k, '[]'); } catch(e){} }
  function user(){ return (window.bsAccount || {}).user || null; }
  function live(a){ return a.filter(function(x){ return x && x.id && x.e && x.ko && Date.now() < +x.ko + KEEP; }); }
  function all(){ var s = {}; return live(get(KEY).concat(get(DEV))).filter(function(x){ if(s[x.id]) return false; s[x.id] = 1; return true; }); }
  function add(x){ var k = user() ? KEY : DEV, a = live(get(k)).filter(function(y){ return !(y.e === x.e && y.s === x.s); }); a.push(x); put(k, a); }
  function drop(id){ [KEY, DEV].forEach(function(k){ var a = get(k), b = a.filter(function(y){ return y && y.id !== id; }); if(b.length !== a.length) put(k, b); }); }
  function settle(){ var d = live(get(DEV)); if(!user() || !d.length) return; var h = live(get(KEY)), s = {}; h.forEach(function(x){ s[x.e + x.s] = 1; }); put(KEY, h.concat(d.filter(function(x){ return !s[x.e + x.s]; })).slice(-MAX)); put(DEV, []); }
  function track(p){ try { if(window.bsTrack) window.bsTrack('price_ask', p); } catch(e){} }
  function esc(s){ return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  function am(o){ return (o > 0 ? '+' : '\u2212') + Math.abs(o); }
  function dec(o){ return o > 0 ? 1 + o / 100 : 1 + 100 / -o; }
  /* a leg in words: "Jahmyr Gibbs to score", "DET to win" */
  function words(l){ var k = l.k ? String(l.k).split('|') : null, n = String(l.n || ''), t = String(l.l || ''); if(!k || k.length < 2) return (n + (t && n.indexOf(t) < 0 ? ' ' + t : '')).slice(0, 80);
    var m = k[1]; return (m === 'Anytime TD' ? k[0] + ' to score' : /^\d\+ TD$/.test(m) ? k[0] + ' ' + m + 's' : m === 'Moneyline' ? k[0].replace(/ ML$/, '') + ' to win' : m === 'Spread' || m === 'Total' ? k[0] : /^Under /.test(m) ? k[0] + ' under ' + (k[2] - 0.5) + ' ' + m.slice(6).toLowerCase() : k[0] + ' ' + k[2] + '+ ' + m.toLowerCase()).slice(0, 80); }
  /* the slip's legs that can be waited on: [{e, s, sp, n, g, ko, now}] */
  function rows(legs){ var V = window.BSLV, out = []; if(!V || !V.q || !V.key) return out;
    (legs || []).forEach(function(l){ var sp = String(l.sp || 'nfl').toLowerCase(), g = String(l.g == null ? '' : l.g).replace(/^nfl[|:]/i, ''), Q = V.q(l, sp), ko = +l.ko || (sp === 'nfl' && window.bsSlip && bsSlip.ko ? +bsSlip.ko(g) || 0 : 0); if(V.on(ko) && !V.live(ko, sp)) return;
      var k = Q && ko ? V.key(Q, EV) : null; if(!k || !/^[0-9a-f]{32}$/.test(k.e) || /\?|null|NaN/.test(k.s) || (sp !== 'nfl' && /^(sp|tot)\|/.test(k.s))){ out.push({no: 1, n: words(l)}); return; }
      var x = V.on(ko) ? V.px(Q) : null, o = l.o != null ? parseInt(String(l.o).replace('\u2212', '-'), 10) : 0; out.push({e: k.e, s: k.s, sp: sp, n: words(l), g: g, ko: ko, now: x && x.r ? V.best(x.r) : 0, was: o && Math.abs(o) >= 100 ? o : 0}); }); return out; }
  /* the first price worth waiting for: about a fifth more back than now */
  function start(o){ if(!o) return 200; var d = 1 + (dec(o) - 1) * 1.2; for(var i = 0; i < LAD.length; i++) if(dec(LAD[i]) >= d - 1e-9) return LAD[i]; return LAD[LAD.length - 1]; }
  function sel(o){ return '<select aria-label="Price to wait for">' + LAD.map(function(p){ return '<option value="' + p + '"' + (p === o ? ' selected' : '') + '>' + am(p) + '</option>'; }).join('') + '</select>'; }
  function mine(x){ return all().filter(function(y){ return y.e === x.e && y.s === x.s; })[0]; }
  function onRow(y, sub){ return '<div class="r"><span><b>' + esc(y.n) + '</b><small>' + (sub || 'waiting for ' + am(y.o) + ' or better') + '</small></span><button type="button" class="on" data-off="' + esc(y.id) + '">On \u00b7 Remove</button></div>'; }
  var LIST = {};
  function draw(p){ var R = rows(p.__f()), h = '', no = '', seen = {}; LIST = {};
    R.forEach(function(x, i){ if(x.no){ no += '<div class="r"><span><b>' + esc(x.n) + '</b><small>no live price from us for this one</small></span></div>'; return; } var y = mine(x); if(seen[x.e + x.s]) return; seen[x.e + x.s] = 1; LIST[i] = x; h += y ? onRow(y) : '<div class="r"><span><b>' + esc(x.n) + '</b><small>' + (x.now ? 'live now ' + am(x.now) : x.was ? am(x.was) + ' before the game' : 'no price right now') + '</small></span>' + sel(start(x.now || x.was)) + '<button type="button" data-on="' + i + '">Alert me</button></div>'; });
    all().forEach(function(y){ if(!seen[y.e + y.s]) h += onRow(y); });
    p.innerHTML = h + no + '<p>We check FanDuel, DraftKings and Hard Rock about every 2 minutes while the game is on. Prices move fast, so it may have changed by the time you tap.</p>'; }
  function label(b){ var n = all().length; b.classList.toggle('on', n > 0); b.querySelector('b').textContent = n ? 'Price alerts: ' + n + ' on' : 'Alert me at a price'; }
  function ready(f){ if(EV) return f(); fetch('/b/liveev.json', {cache: 'no-cache'}).then(function(r){ return r.ok ? r.json() : {}; }).catch(function(){ return {}; }).then(function(d){ EV = d || {}; f(); }); }
  function css(){ if(document.getElementById('bspwcss')) return; var s = document.createElement('style'); s.id = 'bspwcss'; s.textContent = ".bspw{margin:-4px 14px 12px;border:1px solid var(--line);border-radius:10px;overflow:hidden;font-size:13.5px;line-height:1.35} .bspw[hidden]{display:none} .bspw .r{display:flex;align-items:center;gap:8px;padding:8px 10px;border-top:1px solid var(--line)} .bspw .r:first-child{border-top:0}.bspw .r>span{flex:1 1 auto;min-width:0} .bspw .r b{display:block;font-weight:700;overflow-wrap:anywhere} .bspw small{display:block;font-size:12.5px;color:var(--mute)}.bspw select,.bspw button{flex:none;min-height:44px;border:1.5px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:700 16px/1 var(--display);padding:0 8px} .bspw button{font-size:14px;padding:0 11px;cursor:pointer} .bspw button.on{border-color:#1f9d55;color:#1f9d55}.bspw p{margin:0;padding:8px 10px;border-top:1px solid var(--line);font-size:12.5px;color:var(--mute)} .ezsact .bspw,.ezsact .bspwb{grid-column:1 / -1;margin:0;width:100%} .bspw.me{margin:12px 0 0}"; document.head.appendChild(s); }
  /* w = the slip's "Tell me if it wins" button; f = its legs now */
  function paint(w, f){ if(!w || !AA) return; var b = w.__pw, L = f() || [], any = !!(window.BSLV && BSLV.key && L.some(function(l){ return BSLV.q(l, String(l.sp || 'nfl').toLowerCase()); }));
    if(!b){ if(!any) return; css(); b = w.__pw = document.createElement('button'); b.type = 'button'; b.className = w.className.replace(/\bon\b/, '') + ' bspwb'; b.setAttribute('aria-expanded', 'false'); b.innerHTML = '<span aria-hidden="true">\uD83D\uDCB0</span> <b></b>'; var p = b.__p = document.createElement('div'); p.className = 'bspw'; p.hidden = true; p.__f = f; w.insertAdjacentElement('afterend', b); b.insertAdjacentElement('afterend', p); p.addEventListener('click', tap);
      b.addEventListener('click', function(){ if(!p.hidden){ p.hidden = true; b.setAttribute('aria-expanded', 'false'); return; } ready(function(){ draw(p); p.hidden = false; b.setAttribute('aria-expanded', 'true'); track({a: 'open'}); }); }); }
    b.__p.__f = f; b.hidden = !any; if(!any) b.__p.hidden = true; label(b); if(!b.__p.hidden && !(document.activeElement && b.__p.contains(document.activeElement))) draw(b.__p); }
  function again(){ [].forEach.call(document.querySelectorAll('.bspwb'), label); [].forEach.call(document.querySelectorAll('.bspw'), function(p){ if(p.__f && !p.hidden) draw(p); }); me(); }
  function tap(e){ var t = e.target.closest('button'); if(!t) return; e.stopPropagation(); var off = t.getAttribute('data-off'), i = t.getAttribute('data-on');
    if(off){ drop(off); track({a: 'off'}); again(); return; } var x = LIST[i]; if(!x) return; if(all().length >= MAX){ AA.toast('That\u2019s ' + MAX + ' price alerts. Remove one to add another.'); return; }
    var o = +t.parentNode.querySelector('select').value; add({id: 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), e: x.e, sp: x.sp, s: x.s, n: x.n, g: x.g, ko: x.ko, o: o, at: Date.now()}); track({a: 'on', sp: x.sp, odds: o}); again(); ask(x.n, o); }
  /* ---- the push itself: the same steps as winwatch.py ---- */
  function on(){ return K.turnOn().then(function(){ AA.paintSw(true); AA.toast('Done. We\u2019ll push you when a book gets there.'); }, function(e){ AA.toast(Notification.permission === 'denied' ? 'Notifications are off for BetSweep. Allow them in Settings to get the alert.' : 'Saved, but alerts could not turn on: ' + String(e && (e.message || e))); }); }
  function ask(n, o){ var T = 'Get a Push at Your Price', no = function(){ AA.toast('Kept. No alert until notifications are on.'); };
    if(ios && !home){ AA.box('price', T, 'iPhone sends BetSweep alerts only from the Home Screen app: tap Share ' + AA.SHARE + ', then <b>Add to Home Screen</b>, and open BetSweep there' + (user() ? '' : '. Sign in here first and this alert comes with you') + '.', 'Not Now', user() ? 'OK' : 'Sign In', function(){ if(!user()) sign(); }, no); return; }
    if(!K || !K.supported()){ AA.toast('This browser can\u2019t get alerts. Set it on your phone instead.'); return; }
    if(Notification.permission === 'denied'){ AA.toast('Notifications are blocked for BetSweep in this browser\u2019s settings.'); return; }
    if(!user()){ AA.box('price', T, 'Alerts come with a free BetSweep account: one email code, no password.', 'Not Now', 'Sign In', sign, no); return; }
    K.keep(false).then(function(r){ if(r && r.sub){ AA.toast('We\u2019ll push you when ' + n + ' is ' + am(o) + ' or better.'); return; } AA.box('price', T, '\u201cBetSweep\u201d will send one push when a sportsbook gets to your price during the game.', 'Not Now', 'Allow', on, no); }); }
  function sign(){ try { localStorage.setItem(WANT, String(Date.now())); } catch(e){} if(window.bsAccount && bsAccount.signIn) bsAccount.signIn({from: 'price', title: 'Sign in for your price alert', lead: 'Enter your email and type the code we send (no password).'}); }
  document.addEventListener('bs-account', function(e){ if(!(e.detail && e.detail.user)){ again(); return; } settle(); again(); var w = 0; try { w = +localStorage.getItem(WANT) || 0; localStorage.removeItem(WANT); } catch(x){} var y = all().pop(); if(w && y && Date.now() - w < 3600e3) setTimeout(function(){ ask(y.n, y.o); }, 300); });
  /* My BetSweep: the alerts that are on, in the Slip alerts card */
  function me(){ var c = document.getElementById('alerts'); if(!c || !/^\/me\//.test(location.pathname)) return; var A = all(), p = c.querySelector('.bspw'); if(!A.length){ if(p) p.remove(); return; } css(); if(!p){ p = document.createElement('div'); p.className = 'bspw me'; c.appendChild(p); p.addEventListener('click', tap); } p.innerHTML = A.map(function(y){ return onRow(y); }).join(''); }
  window.bsPriceAsk = {paint: paint, list: all};
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', me); else me();
})();

(function(){
  if (window.BSClash) return;
  var RE = /^bs_slipk_w\d+$/, SKIP = /^(Total|Spread|Moneyline)$/, rawSet = Storage.prototype.setItem;
  function slipKey(){ var best = null, bw = -1; try { for (var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i); if (RE.test(k)){ var w = +k.replace('bs_slipk_w', ''); if (w > bw){ bw = w; best = k; } } } } catch(e){} return best; }
  function read(k){ try { var a = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function lineText(q){ var m = String(q[1]), ln = q[2]; if (/^Under /.test(m)) return 'under ' + ln; if (/TD$/.test(m)) return m.toLowerCase(); return ln + '+'; }
  function find(keys){ var by = {}, order = [], out = [];
    (keys || []).forEach(function(k){ var q = String(k).split('|'); if (q.length < 3 || !q[0] || SKIP.test(q[1])) return; var b = q[0] + '|' + String(q[1]).replace(/^Under /, '');
      if (!by[b]){ by[b] = []; order.push(b); } if (by[b].map(function(x){ return x.key; }).indexOf(k) < 0) by[b].push({key: k, text: lineText(q)}); });
    order.forEach(function(b){ if (by[b].length > 1){ var q = b.split('|'); out.push({player: q[0], market: q[1], legs: by[b]}); } });
    return out; }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function hushed(c){ try { return sessionStorage.getItem('bs_clash_ok') === c.legs.map(function(l){ return l.key; }).sort().join('~'); } catch(e){ return false; } }
  function bar(){ var el = document.getElementById('bsclash'); if (el) return el;
    el = document.createElement('div'); el.id = 'bsclash'; el.setAttribute('role', 'alert'); el.hidden = true;
    el.style.cssText = 'position:fixed;left:8px;right:8px;bottom:calc(84px + env(safe-area-inset-bottom, 0px));z-index:2147483000;max-width:560px;margin:0 auto;padding:12px 14px;border-radius:14px;border:2px solid var(--bad, #b3261e);background:var(--chalk, #f4efe2);color:var(--ink, #14212e);box-shadow:0 8px 28px rgba(0,0,0,.35);font:500 14px/1.4 var(--body, system-ui, sans-serif)';
    document.body.appendChild(el); return el; }
  function check(){ if (!document.body) return; var k = slipKey(), cs = k ? find(read(k)).filter(function(c){ return !hushed(c); }) : [], el = document.getElementById('bsclash');
    if (!cs.length){ if (el) el.hidden = true; return; }
    var c = cs[0]; el = bar();
    var btn = 'font:700 13px/1 var(--display, system-ui, sans-serif);letter-spacing:.03em;padding:10px 12px;border-radius:10px;border:1px solid var(--line, #c9c2ae);background:var(--ink, #14212e);color:var(--chalk, #f4efe2);cursor:pointer';
    el.innerHTML = '<b style="display:block;font:700 15px/1.25 var(--display, system-ui, sans-serif);margin-bottom:4px">Two lines for the same bet</b>'
      + '<span>' + esc(c.player) + ' ' + esc(c.market.toLowerCase()) + ' is on your slip ' + (c.legs.length === 2 ? 'twice' : c.legs.length + ' times') + ' (' + c.legs.map(function(l){ return esc(l.text); }).join(' and ') + '). FanDuel takes one line per player and market, so its betslip will not accept both.</span>'
      + '<span style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px">' + c.legs.map(function(l, i){ return '<button type="button" data-keep="' + i + '" style="' + btn + '">Keep ' + esc(l.text) + '</button>'; }).join('')
      + '<button type="button" data-keep="all" style="' + btn + ';background:transparent;color:var(--ink, #14212e)">Leave both</button></span>';
    el.hidden = false;
    el.onclick = function(ev){ var t = ev.target && ev.target.closest ? ev.target.closest('button[data-keep]') : null; if (!t) return; var v = t.getAttribute('data-keep');
      if (v === 'all'){ try { sessionStorage.setItem('bs_clash_ok', c.legs.map(function(l){ return l.key; }).sort().join('~')); } catch(e){} check(); return; }
      var keep = c.legs[+v].key, drop = c.legs.map(function(l){ return l.key; }).filter(function(x){ return x !== keep; }), now = read(k).filter(function(x){ return drop.indexOf(x) < 0; });
      try { rawSet.call(localStorage, k, JSON.stringify(now)); localStorage.removeItem(k.replace('bs_slipk_w', 'bs_slip_w')); } catch(e){}
      el.hidden = true; setTimeout(function(){ location.reload(); }, 60); }; }
  var timer = null; function soon(){ clearTimeout(timer); timer = setTimeout(check, 30); }
  try { Storage.prototype.setItem = function(k, v){ var r = rawSet.apply(this, arguments); if (RE.test(String(k))) soon(); return r; }; } catch(e){}
  window.addEventListener('storage', function(e){ if (!e.key || RE.test(e.key)) soon(); });
  window.addEventListener('pageshow', soon);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', soon); else soon();
  window.BSClash = {find: find, check: check};
})();

/* tgnudge.py (owner 12/18-19, "Get more people using Tailgate"): the popup before a slip goes to the sportsbook, and the small ads. See tgnudge.py. */
(function(){
  if(window.__bsNudge) return; window.__bsNudge = 1;
  var CSS = "\n.tgscrim{position:fixed;inset:0;background:rgba(5,10,14,.62);z-index:140;opacity:0;transition:opacity .18s}\n.tgscrim.in{opacity:1}\n.tgs{position:fixed;left:0;right:0;bottom:0;z-index:141;max-width:520px;margin:0 auto;max-height:92vh;overflow:auto;background:#FFFCF4;color:#0D171E;border-radius:22px 22px 0 0;padding:10px 18px calc(20px + env(safe-area-inset-bottom));font-family:'IBM Plex Sans',system-ui,sans-serif;box-shadow:0 -10px 40px rgba(0,0,0,.4);transform:translateY(100%);transition:transform .22s ease-out;--ink:#0D171E;--mute:#5d6676;--line:rgba(13,23,30,.18)}\n.tgs.in{transform:none}\n@media (prefers-reduced-motion: reduce){.tgs,.tgscrim{transition:none}}\n.tgs .grab{width:40px;height:5px;border-radius:3px;background:rgba(13,23,30,.18);margin:0 auto 12px}\n.tgs .tgx{position:absolute;right:14px;top:12px;width:32px;height:32px;border-radius:50%;border:1px solid rgba(13,23,30,.2);background:none;font-size:15px;line-height:1;color:#5d6676;cursor:pointer}\n.tgs .kick{font:600 12px 'Barlow Condensed',sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#5d6676}\n.tgs .kick.ok{color:#1f7a45}\n.tgs h3{font:italic 800 23px/1.1 'Barlow',sans-serif;margin:3px 40px 4px 0;letter-spacing:-.01em;color:#0D171E}\n.tgs p.lead{font-size:14px;line-height:1.4;color:#3c4654;margin:0 0 12px}\n.tgs .tk{border:1px solid rgba(13,23,30,.18);border-left:4px solid #2E8B57;border-radius:12px;padding:9px 12px;margin-bottom:12px;background:#fff}\n.tgs .tk .tgtop{display:flex;justify-content:space-between;align-items:center;font:700 13px 'Barlow Condensed',sans-serif;letter-spacing:.05em;text-transform:uppercase;color:#5d6676;margin-bottom:5px}\n.tgs .tk .tgtop b{font:700 20px 'Barlow Condensed',sans-serif;color:#0D171E;letter-spacing:0}\n.tgs .tk .tglg{display:flex;justify-content:space-between;gap:10px;font:600 16px/1.35 'Barlow Condensed',sans-serif;color:#0D171E}\n.tgs .tk .tglg span{color:#5d6676;font-weight:500;flex:none}\n.tgs .tk .tgwho{display:flex;align-items:center;gap:8px;margin-top:7px;padding-top:7px;border-top:1px dashed rgba(13,23,30,.18);font-size:12.5px;line-height:1.35;color:#3c4654;text-align:left}\n.tgs .tk .tgwho[hidden]{display:none}\n.tgs .av{display:inline-flex;flex:none}\n.tgs .av i{width:22px;height:22px;border-radius:50%;border:2px solid #fff;margin-left:-7px;font:normal 700 11px/18px 'Barlow Condensed',sans-serif;text-align:center;color:#fff;text-transform:uppercase}\n.tgs .av i:first-child{margin-left:0}\n.tgs ul.get{list-style:none;padding:0;margin:0 0 14px;display:grid;gap:8px}\n.tgs ul.get li{display:flex;gap:10px;align-items:flex-start;font-size:14px;line-height:1.35;color:#0D171E}\n.tgs ul.get li em{flex:0 0 28px;height:28px;border-radius:50%;background:#EBF3E6;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:15px}\n.tgs ul.get li b{font-weight:600}\n.tgs .seg{display:flex;gap:6px;margin:0 0 4px}\n.tgs .seg button{flex:1;min-height:38px;border:1px solid rgba(13,23,30,.22);border-radius:19px;background:none;color:#0D171E;font:700 14px 'Barlow Condensed',sans-serif;letter-spacing:.04em;text-transform:uppercase;cursor:pointer;padding:0 4px}\n.tgs .seg button.on{background:#0D171E;color:#FFFCF4;border-color:#0D171E}\n.tgs .btn{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:50px;border-radius:26px;font:700 16px 'Barlow Condensed',sans-serif;letter-spacing:.06em;text-transform:uppercase;border:0;margin-top:8px;cursor:pointer}\n.tgs .btn.fd{background:#1493FF;color:#fff} .tgs .btn.dk{background:#53D337;color:#0D171E} .tgs .btn.hr{background:#6A2C91;color:#fff}\n.tgs .btn.g{background:#fff;color:#0D171E;border:1px solid rgba(13,23,30,.28)}\n.tgs .btn[disabled]{opacity:.6}\n.tgs .skip{display:block;width:100%;background:none;border:0;text-align:center;margin-top:10px;padding:6px 0;font:inherit;font-size:13.5px;color:#5d6676;text-decoration:underline;text-underline-offset:3px;cursor:pointer}\n.tgs .fine{font-size:11.5px;color:#7a8290;text-align:center;margin-top:6px}\n.tgs .or{display:flex;align-items:center;gap:8px;font-size:12px;color:#7a8290;margin:10px 0 2px}.tgs .or:before,.tgs .or:after{content:\"\";flex:1;height:1px;background:rgba(13,23,30,.14)}\n.tgs .mail{display:flex;gap:6px;margin-top:6px}\n.tgs .mail input{flex:1;min-width:0;border:1px solid rgba(13,23,30,.28);border-radius:22px;padding:11px 14px;font:inherit;font-size:16px;background:#fff;color:#0D171E}\n.tgs .mail button{flex:none;border:0;border-radius:22px;padding:0 16px;background:#0D171E;color:#FFFCF4;font:700 15px 'Barlow Condensed',sans-serif;letter-spacing:.05em;text-transform:uppercase;cursor:pointer}\n.tgs .tgmsg{font-size:13px;color:#b3261e;min-height:0;margin-top:6px}\n.tgs .tgmsg:empty{display:none}\n/* small ads */\n.bsad{position:relative;display:flex;gap:12px;align-items:center;background:#FFFCF4;color:#0D171E;border:1px solid rgba(13,23,30,.12);border-left:4px solid #2E8B57;border-radius:14px;padding:12px 14px;margin:12px 0;font-family:'IBM Plex Sans',system-ui,sans-serif;text-align:left}\n.bsad.cash{border-left-color:#E0A800}\n.bsad .e{font-size:26px;flex:none;line-height:1}\n.bsad .t{flex:1;min-width:0}\n.bsad .t b{font:italic 800 17px/1.15 'Barlow',sans-serif;display:block;color:#0D171E}\n.bsad .t span{font-size:13px;color:#3c4654;line-height:1.35;display:block;margin-top:2px}\n.bsad .go{align-self:flex-end;flex:none;background:#0D171E;color:#FFFCF4;border:0;border-radius:18px;padding:9px 13px;font:700 13px 'Barlow Condensed',sans-serif;letter-spacing:.05em;text-transform:uppercase;text-decoration:none;cursor:pointer;white-space:nowrap}\n/* 12/19 owner (\"sit too close\"): the Join button sat centred, 5px under the close x; it now sits at the foot of the card, clear of it */\n.bsad .adx{position:absolute;right:4px;top:2px;width:26px;height:26px;border:0;background:none;color:#8a909a;font-size:13px;cursor:pointer}\n.tgchip{display:inline-flex;gap:6px;align-items:center;background:#FFFCF4;color:#0D171E;border:1px solid rgba(13,23,30,.14);border-radius:14px;padding:2px 9px 2px 3px;font:600 13px 'Barlow Condensed',sans-serif;text-decoration:none;margin:4px 0 0;vertical-align:middle;white-space:nowrap}\n.tgchip .av{display:inline-flex}\n.tgchip .av i{width:18px;height:18px;border-radius:50%;border:2px solid #FFFCF4;margin-left:-6px;font:normal 700 11px/14px 'Barlow Condensed',sans-serif;text-align:center;color:#fff;text-transform:uppercase;display:inline-block}\n.tgchip .av i:first-child{margin-left:0}\n";
  var st = document.createElement('style'); st.textContent = CSS; (document.head || document.documentElement).appendChild(st);
  window.bsNudgeHooks = window.bsNudgeHooks || [];
  var REST = 'bs_nudge', PEND = 'bs_nudge_pend', DAY = 864e5, BOOKS = {fd: 'FanDuel', dk: 'DraftKings', hr: 'Hard Rock'};
  var AV = ['#E32920', '#2E8B57', '#1493FF', '#8A5CF6', '#E0A800', '#0D7C86'];
  function get(k){ try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch(e){ return null; } }
  function set(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch(e){} }
  function del(k){ try { localStorage.removeItem(k); } catch(e){} }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function acct(){ return window.bsAccount || null; }
  function user(){ var a = acct(); return a && a.user || null; }
  function am(o){ o = +o; return !o || isNaN(o) ? '' : (o > 0 ? '+' + o : '\u2212' + Math.abs(o)); }
  function pct(p){ p = +p; return p > 0 && p < 1 ? Math.round(p * 100) + '%' : ''; }
  function bookOf(h){ h = String(h || ''); return /fanduel\./i.test(h) ? 'fd' : /draftkings\./i.test(h) ? 'dk' : /hardrock/i.test(h) ? 'hr' : ''; }
  function initials(h){ return String(h || '?').replace(/[^A-Za-z0-9]/g, '').charAt(0) || '?'; }
  function avs(hs){ return '<span class="av" aria-hidden="true">' + hs.slice(0, 4).map(function(h, i){ return '<i style="background:' + AV[i % AV.length] + '">' + esc(initials(h)) + '</i>'; }).join('') + '</span>'; }
  window.bsNudgeAv = avs;

  /* ---------- the slip behind a tapped book link ---------- */
  function slipFor(a){ var H = window.bsNudgeHooks || []; for(var i = 0; i < H.length; i++){ try { var s = H[i](a); if(s && s.legs && s.legs.length) return s; } catch(e){} } return null; }
  /* every slip of other-sport legs (sport pages' #bslip, the betslip sheet's mixed view) is window.BSX's (sport_slip.py) */
  window.bsNudgeHooks.push(function(a){
    var X = window.BSX; if(!X || !X.count || !X.count()) return null;
    if(!a.closest('#bslip, .bsdr2')) return null;
    if(!a.closest('.bsdr2')){ try { var w = +window.__BSW || 0, k = JSON.parse(localStorage.getItem('bs_slipk_w' + w) || '[]'); if(Array.isArray(k) && k.length) return null; } catch(e){} }   // NFL legs too: that slip posts from the Parlay Builder
    var L = X.legs();
    var dec = L.reduce(function(d, l){ var o = parseInt(String(l.o == null ? '' : l.o).replace('\u2212', '-'), 10); return !isNaN(o) && Math.abs(o) >= 100 ? d * (o > 0 ? 1 + o / 100 : 1 + 100 / -o) : NaN; }, 1);
    var same = {}, sg = L.some(function(l){ var g = l.gk || l.g; if(!g) return false; if(same[g]) return true; same[g] = 1; return false; });
    return {legs: L.map(function(l){ return {t: String(l.n || '') + (l.l ? ' ' + l.l : ''), p: l.p}; }), odds: isNaN(dec) || sg || dec <= 1 ? null : Math.round(dec >= 2 ? (dec - 1) * 100 : -100 / (dec - 1)),
      key: L.map(function(l){ return l.id; }).sort().join('~'), save: function(){ return X.keep ? X.keep({}) : null; }};
  });

  /* ---------- rests ---------- */
  function rest(){ return get(REST) || {}; }
  function due(kind, key){ var r = rest(); if(r.asked === key && Date.now() - (r.t || 0) < DAY) return false;   // one ask per slip
    var nk = kind + 'No', until = r[kind + 'Until'] || 0; return Date.now() > until; }
  function spend(kind, key, no){ var r = rest(); r.asked = key; r.t = Date.now(); var nk = kind + 'No';
    if(no){ r[nk] = (r[nk] || 0) + 1; if(r[nk] >= 2){ r[kind + 'Until'] = Date.now() + 3 * DAY; r[nk] = 0; } } else r[nk] = 0; set(REST, r); }

  /* ---------- open the book from a tap in the sheet ---------- */
  /* the page's own link is tapped again (page handlers such as "Did you place it?" still run; analytics skips the replay), else a new tab */
  var held = null;
  function openBook(href, tgt){ var a = held; held = null;
    if(a && document.documentElement.contains(a) && a.getAttribute('href') === href){ a.__bsNudged = 1; try { a.click(); } finally { a.__bsNudged = 0; } return tgt !== '_self'; }
    track('book_tap', {book: {fd: 'fanduel', dk: 'draftkings', hr: 'hardrock'}[bookOf(href)] || null, kind: 'slip', slip: null, via: 'sheet'});   // no link left to tap again (back from the sign-in), so nothing else counts it
    if(tgt === '_self'){ location.href = href; return false; }
    var w = null; try { w = window.open(href, '_blank', 'noopener'); } catch(e){ w = null; }
    if(!w){ location.href = href; return false; } return true; }

  /* ---------- the sheet ---------- */
  var cur = null;
  function close(){ if(!cur) return; var c = cur; cur = null; c.sh.classList.remove('in'); c.sc.classList.remove('in'); setTimeout(function(){ c.sh.remove(); c.sc.remove(); }, 230); document.removeEventListener('keydown', onKey); }
  function onKey(e){ if(e.key === 'Escape' && cur){ var f = cur.onDismiss; close(); if(f) f(); } }
  function sheet(html, onDismiss){ close(); var sc = document.createElement('div'); sc.className = 'tgscrim'; var sh = document.createElement('div'); sh.className = 'tgs'; sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true');
    sh.innerHTML = '<div class="grab" aria-hidden="true"></div><button type="button" class="tgx" aria-label="Close">\u2715</button>' + html;
    document.body.appendChild(sc); document.body.appendChild(sh); cur = {sh: sh, sc: sc, onDismiss: onDismiss};
    requestAnimationFrame(function(){ sc.classList.add('in'); sh.classList.add('in'); });
    sc.addEventListener('click', function(){ close(); if(onDismiss) onDismiss(); }); sh.querySelector('.tgx').addEventListener('click', function(){ close(); if(onDismiss) onDismiss(); });
    document.addEventListener('keydown', onKey); var h = sh.querySelector('h3'); if(h){ h.id = 'tgsh'; sh.setAttribute('aria-labelledby', 'tgsh'); } return sh; }
  function ticket(s){ var n = s.legs.length;
    return '<div class="tk"><div class="tgtop"><span>' + (n === 1 ? 'Single' : n + '-leg parlay') + '</span>' + (s.odds ? '<b>' + esc(am(s.odds)) + '</b>' : '') + '</div>'
      + s.legs.slice(0, 6).map(function(l){ return '<div class="tglg">' + esc(l.t) + '<span>' + esc(pct(l.p)) + '</span></div>'; }).join('')
      + (n > 6 ? '<div class="tglg">and ' + (n - 6) + ' more<span></span></div>' : '') + '<div class="tgwho" hidden></div></div>'; }

  /* a real line about Tailgate today (posts since midnight Central): hidden when there is nothing to say */
  function proof(sh){ var A = acct(); if(!A || !A.client) return; var box = sh.querySelector('.tgwho'); if(!box) return;
    var now = new Date(), ct = new Date(now.toLocaleString('en-US', {timeZone: 'America/Chicago'})), mid = new Date(now.getTime() - ((ct.getHours() * 60 + ct.getMinutes()) * 60 + ct.getSeconds()) * 1000);
    try { A.client.from('feed_posts').select('handle', {count: 'exact'}).gte('created_at', mid.toISOString()).order('created_at', {ascending: false}).limit(12).then(function(r){
      if(!r || r.error) return; var n = r.count || (r.data || []).length, hs = []; (r.data || []).forEach(function(x){ if(x.handle && hs.indexOf(x.handle) < 0) hs.push(x.handle); });
      if(n < 2 || !hs.length) return;
      box.innerHTML = avs(hs) + '<span><b>' + n + ' slips posted on Tailgate today.</b> When yours cashes, it lands on your record.</span>'; box.hidden = false; }, function(){}); } catch(e){} }

  function signedOut(a, s, href, tgt, book){
    var key = s.key || '', A = acct(), G = !!(window.__BS_ACCOUNT && window.__BS_ACCOUNT.google);
    var sh = sheet('<div class="kick">Before ' + esc(BOOKS[book]) + ' opens</div><h3>Track this slip for free</h3>'
      + '<p class="lead">Make a free BetSweep account and this slip comes with you.</p>' + ticket(s)
      + '<ul class="get"><li><em aria-hidden="true">\u2705</em><span><b>Graded leg by leg.</b> Your record builds on its own.</span></li>'
      + '<li><em aria-hidden="true">\uD83D\uDD14</em><span><b>A push the second it cashes.</b></span></li>'
      + '<li><em aria-hidden="true">\uD83D\uDD25</em><span><b>Join Tailgate.</b> Post it public, tail hot hands, chat with your crew.</span></li></ul>'
      + (G ? '<button type="button" class="btn g tgg"><svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.5l6.7-6.7C35.6 2.4 30.2 0 24 0 14.6 0 6.6 5.4 2.7 13.2l7.8 6C12.4 13.6 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.1 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.4c-.5 2.9-2.2 5.3-4.6 6.9l7.4 5.8c4.3-4 6.9-9.9 6.9-17.2z"/><path fill="#FBBC05" d="M10.5 28.8c-.5-1.4-.8-3-.8-4.8s.3-3.3.8-4.8l-7.8-6C1 16.5 0 20.1 0 24s1 7.5 2.7 10.8l7.8-6z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.4-5.8c-2.1 1.4-4.8 2.3-8.5 2.3-6.3 0-11.6-4.2-13.5-9.9l-7.8 6C6.6 42.6 14.6 48 24 48z"/></svg>Continue with Google</button><div class="or">or email</div>' : '')
      + '<div class="mail"><input type="email" class="tgem" placeholder="you@email.com" autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false" aria-label="Email"><button type="button" class="tgcode">Send code</button></div><div class="tgmsg" aria-live="polite"></div>'
      + '<button type="button" class="skip tgjust">Just send it to ' + esc(BOOKS[book]) + '</button><div class="fine">Free \u00b7 21+ \u00b7 no password \u00b7 ' + esc(BOOKS[book]) + ' opens right after</div>',
      function(){ track('nudge', {kind: 'account', a: 'close'}); });
    track('nudge_shown', {kind: 'account'}); spend('account', key, false);
    function hold(){ var rec = null; try { rec = s.save(); } catch(e){} set(PEND, {href: href, tgt: tgt, book: book, rec: rec && rec.id || null, path: location.pathname, t: Date.now()}); }
    var g = sh.querySelector('.tgg'); if(g) g.addEventListener('click', function(){ track('nudge', {kind: 'account', a: 'google'}); hold(); if(A && A.oauth) A.oauth('google', 'nudge'); });
    function code(){ var em = sh.querySelector('.tgem').value.trim(), m = sh.querySelector('.tgmsg'); if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)){ m.textContent = 'Enter your email.'; return; }
      track('nudge', {kind: 'account', a: 'email'}); hold(); close(); if(A && A.signIn) A.signIn({from: 'nudge', title: 'Track this slip for free', lead: 'Enter the code we just emailed you. ' + BOOKS[book] + ' opens right after.', email: em, go: true}); }
    sh.querySelector('.tgcode').addEventListener('click', code);
    sh.querySelector('.tgem').addEventListener('keydown', function(e){ if(e.key === 'Enter') code(); });
    sh.querySelector('.tgjust').addEventListener('click', function(){ track('nudge', {kind: 'account', a: 'just'}); spend('account', key, true); close(); openBook(href, tgt); });
  }

  function signedIn(s, href, tgt, book, fresh){
    var key = s.key || '', mode = 'all';
    var LAB = {all: 'Post it + bet on ', crew: 'Send to my crew + bet on ', me: 'Save it + bet on '};
    var sh = sheet('<div class="kick' + (fresh ? ' ok' : '') + '">' + (fresh ? 'You\u2019re in \u2713 \u00b7 your slip is saved' : 'Before ' + esc(BOOKS[book]) + ' opens') + '</div><h3>Post it to Tailgate?</h3>'
      + '<p class="lead">Let people ride with you. When it cashes, it lands on your record for everyone to see.</p>' + ticket(s)
      + '<div class="seg" role="radiogroup" aria-label="Who sees it"><button type="button" class="on" data-m="all" role="radio" aria-checked="true">Everyone</button><button type="button" data-m="crew" role="radio" aria-checked="false">My crew chat</button><button type="button" data-m="me" role="radio" aria-checked="false">Just me</button></div>'
      + '<button type="button" class="btn ' + book + ' tggo"></button>'
      + '<button type="button" class="skip tgjust">Just bet, don\u2019t post</button><div class="fine">Saved to My slips and graded either way</div>',
      function(){ track('nudge', {kind: 'post', a: 'close'}); if(fresh) del(PEND); });
    track('nudge_shown', {kind: fresh ? 'post_after_signin' : 'post'}); spend('post', key, false); proof(sh);
    var go = sh.querySelector('.tggo'); function paint(){ go.textContent = LAB[mode] + BOOKS[book]; } paint();
    [].forEach.call(sh.querySelectorAll('.seg button'), function(b){ b.addEventListener('click', function(){ mode = b.getAttribute('data-m');
      [].forEach.call(sh.querySelectorAll('.seg button'), function(x){ var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-checked', on ? 'true' : 'false'); }); paint(); }); });
    function rec(){ var p = get(PEND), r = null; if(fresh && p && p.rec){ var all = get('bs_xslips') || []; r = all.filter(function(x){ return x && x.id === p.rec; })[0] || null; } if(!r){ try { r = s.save(); } catch(e){ r = null; } } return r; }
    go.addEventListener('click', function(){ var r = rec(); del(PEND); track('nudge', {kind: 'post', a: mode}); close();
      var left = openBook(href, tgt);
      if(!r || !r.id) return;
      if(mode === 'all'){ var to = '/social/#postx=' + encodeURIComponent(r.id) + '&go=1'; if(left) setTimeout(function(){ location.href = to; }, 350); else set('bs_nudge_go', {to: to, t: Date.now()}); return; }
      if(mode === 'crew'){ var txt = 'My slip' + (s.odds ? ' (' + am(s.odds) + ')' : '') + ': ' + s.legs.map(function(l){ return l.t; }).join(' \u00b7 '); try { sessionStorage.setItem('bs_chat_draft', txt.slice(0, 290)); } catch(e){}
        if(left) setTimeout(function(){ location.href = '/messages/'; }, 350); return; }
      toast('Saved to My slips. We grade it leg by leg.'); });
    sh.querySelector('.tgjust').addEventListener('click', function(){ var r = rec(); del(PEND); track('nudge', {kind: 'post', a: 'just'}); spend('post', key, true); close(); openBook(href, tgt); });
  }
  function toast(t){ var el = document.createElement('div'); el.textContent = t; el.style.cssText = 'position:fixed;left:50%;bottom:76px;transform:translateX(-50%);background:#1b1a17;color:#fff;padding:9px 14px;border-radius:999px;font:13px IBM Plex Sans,system-ui,sans-serif;z-index:150;box-shadow:0 8px 24px rgba(0,0,0,.3);max-width:90vw;text-align:center'; document.body.appendChild(el); setTimeout(function(){ el.remove(); }, 3200); }

  document.addEventListener('click', function(e){
    if(e.defaultPrevented || e.button > 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a || a.__bsNudged) return;
    var href = a.getAttribute('href') || '', book = bookOf(href); if(!book || !/^https:\/\//i.test(href) || a.getAttribute('aria-disabled') === 'true') return;
    if(a.closest('article.promo')) return;   // the house slips: account.py's cash ask is theirs
    var A = acct(); if(!A || !A.client) return;
    var s = slipFor(a); if(!s) return;
    var kind = user() ? 'post' : 'account'; if(!due(kind, s.key || '')) return;
    e.preventDefault(); e.stopImmediatePropagation();
    held = a;
    var tgt = (a.getAttribute('target') || '_self') === '_self' ? '_self' : '_blank';
    if(kind === 'post') signedIn(s, href, tgt, book, false); else signedOut(a, s, href, tgt, book);
  }, true);

  /* back from Google, or the code typed in the sign-in box: the slip held before the sign-in comes back as the signed-in sheet */
  function resume(){ var p = get(PEND); if(!p || !user()) return; if(Date.now() - (p.t || 0) > 30 * 60e3 || p.path !== location.pathname){ del(PEND); return; }
    if(cur) return; var all = get('bs_xslips') || [], r = all.filter(function(x){ return x && x.id === p.rec; })[0];
    var s = r ? {legs: (r.legs || []).map(function(l){ return {t: String(l.n || '') + (l.l ? ' ' + l.l : ''), p: l.p}; }), odds: r.odds, key: r.legs ? r.legs.map(function(l){ return l.id; }).sort().join('~') : '', save: function(){ return r; }} : null;
    if(!s || !s.legs.length){ del(PEND); return; }
    signedIn(s, p.href, p.tgt || '_blank', p.book || 'fd', true); }
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.user) setTimeout(resume, 400); });
  /* the book opened in this tab (a blocked new tab): back here, the post goes up */
  addEventListener('pageshow', function(){ var g = get('bs_nudge_go'); if(!g) return; del('bs_nudge_go'); if(Date.now() - (g.t || 0) < 30 * 60e3 && /^\/social\/#postx=/.test(g.to)) location.href = g.to; });

  /* =================== small ads =================== */
  var AD = 'bs_ads', path = location.pathname.replace(/index\.html$/, '');
  function adOk(id){ var r = get(AD) || {}; return !(r[id] && Date.now() < r[id]); }
  function adRest(id, days){ var r = get(AD) || {}; r[id] = Date.now() + days * DAY; set(AD, r); }
  var shown = false;
  function topOf(){ return document.querySelector('.bsptop') || document.querySelector('main h1') || document.querySelector('h1') || document.querySelector('main'); }
  function card(id, o){ if(shown || !adOk(id) || !o.at) return null; shown = true;
    var el = document.createElement('div'); el.className = 'bsad' + (o.cls ? ' ' + o.cls : ''); el.setAttribute('data-ad', id);
    el.innerHTML = '<div class="e" aria-hidden="true">' + o.e + '</div><div class="t"><b>' + esc(o.t) + '</b><span>' + esc(o.s) + '</span></div>'
      + (o.href ? '<a class="go" href="' + esc(o.href) + '">' + esc(o.b) + '</a>' : '<button type="button" class="go">' + esc(o.b) + '</button>') + '<button type="button" class="adx" aria-label="Hide this">\u2715</button>';
    if(o.where === 'before') o.at.parentNode.insertBefore(el, o.at); else if(o.where === 'prepend') o.at.insertBefore(el, o.at.firstChild); else o.at.parentNode.insertBefore(el, o.at.nextSibling);
    el.querySelector('.adx').addEventListener('click', function(){ adRest(id, 7); track('ad', {ad: id, a: 'close'}); el.remove(); });
    el.querySelector('.go').addEventListener('click', function(ev){ track('ad', {ad: id, a: 'go'}); adRest(id, 2); if(o.go){ ev.preventDefault(); o.go(el); } });
    track('ad_shown', {ad: id}); return el; }
  function savedCount(){ var n = 0; try { for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i); if(/^bs_(slips_w\d+|xslips)$/.test(k)){ var v = JSON.parse(localStorage.getItem(k) || '[]'); if(Array.isArray(v)) n += v.filter(function(x){ return x && !x.promo && !x.post; }).length; } } } catch(e){} return n; }
  window.bsAdSlot = card;   // pages may place an ad themselves

  /* signed out with saved slips: Today and My slips */
  function hasSession(){ try { for(var i = 0; i < localStorage.length; i++) if(/^sb-.*-auth-token$/.test(localStorage.key(i))) return true; } catch(e){} return false; }
  function phoneOnly(){ if(user() || hasSession() || !acct() || !acct().client) return; if(!/^\/(today\/)?$|^\/slips\/$/.test(path)) return;
    var n = savedCount(); if(n < 2) return;
    var at = document.querySelector('.bsreel') || topOf();
    card('phone', {at: at, where: at && at.tagName === 'MAIN' ? 'prepend' : 'after', e: '\uD83D\uDCF1', t: n + ' slips live on this phone only', s: 'A free account keeps them on every device and grades every leg.', b: 'Keep them',
      go: function(){ var A = acct(); if(A && A.signIn) A.signIn({from: 'ad_phone'}); }}); }
  /* a saved slip that cashed (My slips' cashed tickets, My BetSweep's wins shelf; both carry a Share button, .wsb): share the win */
  function cashed(){ if(!/^\/slips\/$/.test(path)) return;   /* My BetSweep's own wins shelf already sits near its top */ var t0 = Date.now(), iv = setInterval(function(){
      var sh = document.querySelector('article.tk.win .wsb'); if(!sh && Date.now() - t0 < 8000) return; clearInterval(iv); if(!sh || shown) return;
      var top = topOf();
      card('cashed', {at: top, where: top && top.tagName === 'MAIN' ? 'prepend' : 'after', cls: 'cash', e: '\uD83D\uDCB0', t: 'It cashed!', s: 'Show it off. Winning slips get the CASHED card for your story.', b: 'Share it',
        go: function(){ sh.scrollIntoView({block: 'center', behavior: 'smooth'}); setTimeout(function(){ sh.click(); }, 450); }}); }, 600); }
  /* Live pages while one of that sport's games is on (the live ticker's /live-games.json: kicked off under 3 hours ago): the game's thread */
  function liveRoom(){ var m = /^\/(?:([a-z0-9]+)\/)?live\/$/.exec(path); if(!m) return; var sp = m[1] || 'nfl';
    fetch('/live-games.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ if(!j || shown) return; var now = Date.now();
      var on = (j.games || []).filter(function(g){ return g && g.sp === sp && +g.ko && now >= +g.ko && now < +g.ko + 3 * 3600e3; }); if(!on.length) return;
      var g = on[0], top = topOf();
      card('room', {at: top, where: top && top.tagName === 'MAIN' ? 'prepend' : 'after', e: '\uD83C\uDFDF\uFE0F', t: (on.length === 1 ? g.a + ' @ ' + g.h + ' has its own thread' : 'Every game has its own thread'), s: 'The score, the slips riding on it and what people are saying.', b: 'Open', href: on.length === 1 && window.bsGTL ? '/social/#gt=' + window.bsGTL.key(sp, +g.ko, g.a, g.h) : '/messages/'}); }, function(){}); }
  /* right after a Tailgate post (social.py says so with bs-posted): bring your crew */
  document.addEventListener('bs-posted', function(e){ var at = (e.detail && e.detail.at) || document.querySelector('#savout') || document.querySelector('main'); if(!at) return; shown = false;
    card('crew', {at: at, where: 'after', e: '\uD83D\uDC65', t: 'Bring your crew', s: 'Start a group chat and send the invite. Crew record, belt, streaks.', b: 'Invite', href: '/messages/#newgroup'}); });
  function ads(){ phoneOnly(); cashed(); liveRoom(); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(ads, 1200); }); else setTimeout(ads, 1200);

  /* "N on Tailgate" on Parlay Builder legs posted in the last 36 hours (the post's leg id; NFL legs by player|market|line) */
  window.bsTailgateCounts = function(cb){ var A = acct(); if(!A || !A.client){ cb({}); return; } try {
    var since = new Date(Date.now() - 36 * 3600e3).toISOString();
    A.client.from('feed_posts').select('handle,legs,last_ko').gte('last_ko', new Date().toISOString()).gte('created_at', since).limit(300).then(function(r){
      var m = {}; if(r && !r.error) (r.data || []).forEach(function(p){ (p.legs || []).forEach(function(l){ var k = l && (l.id || l.k); if(!k) return; var x = m[k] = m[k] || {n: 0, h: []}; if(x.h.indexOf(p.handle) < 0){ x.n++; x.h.push(p.handle); } }); });
      cb(m); }, function(){ cb({}); }); } catch(e){ cb({}); } };
})();

(function(){ if(window.bsLiveLog) return;
  var ESPN = {"nfl": "football/nfl", "nba": "basketball/nba", "cfb": "football/college-football", "cbb": "basketball/mens-college-basketball", "nhl": "hockey/nhl", "mlb": "baseball/mlb", "epl": "soccer/eng.1", "bundesliga": "soccer/ger.1", "laliga": "soccer/esp.1", "seriea": "soccer/ita.1", "mls": "soccer/usa.1", "ligue1": "soccer/fra.1", "ucl": "soccer/uefa.champions", "europa": "soccer/uefa.europa", "conference": "soccer/uefa.europa.conf", "facup": "soccer/eng.fa", "carabao": "soccer/eng.league_cup", "copadelrey": "soccer/esp.copa_del_rey", "dfbpokal": "soccer/ger.dfb_pokal", "coppaitalia": "soccer/ita.coppa_italia"}, EAB = {WSH: 'WAS', LAR: 'LA', JAC: 'JAX'}, BK = [[/fanduel/i, 0], [/draftkings/i, 1], [/hardrock/i, 2]];
  function dec(o){ return o > 0 ? 1 + o / 100 : 1 - 100 / o; }
  function gid(l){ return String(l.g == null ? '' : l.g).replace(/^nfl[|:]/i, ''); }
  /* the record's legs that are in a game that is on */
  function legs(r){ var S = window.bsSlip, V = window.BSLV; if(!V || !V.live) return {n: 0, on: []};
    var L = r.keys ? r.keys.map(function(k){ var g = r.g && r.g[k] ? r.g[k][0] : null, x = null; try { x = S && S.leg ? S.leg(k, g) : null; } catch(e){} return {sp: 'nfl', k: k, g: g || (x && x.g) || '', tm: x && x.gl ? x.gl.side : null}; }) : (r.legs || []);
    return {n: L.length, on: L.map(function(l){ var sp = String(l.sp || 'nfl').toLowerCase(), g = gid(l), ko = +l.ko || (sp === 'nfl' && g && S && S.ko ? +S.ko(g) || 0 : 0); return {l: l, sp: sp, g: g, ko: ko, lv: l.lv || V.live(ko, sp)}; }).filter(function(x){ return x.lv; })}; }
  /* -> the live side of a slip about to be kept, or null: {ko: the first start among its live games, lv, odds} */
  function read(r, href, t){ var X = legs(r), V = window.BSLV, b = -1, d = 1, seen = {}, whole = X.on.length === X.n; if(!X.on.length) return null;
    BK.forEach(function(x){ if(x[0].test(String(href || '').split(/[?#]/)[0])) b = x[1]; });
    var out = {t: t, l: X.on.map(function(x){ var q = V.q ? V.q(x.l, x.sp) : '', p = q && V.px ? V.px(q) : null, o = {q: q || x.sp + ':' + x.g + '>'}; if(p && p.r){ o.p = p.r.slice(0, 3).map(function(v){ return v || 0; }); o.a = Math.max(0, Math.round((V.age ? V.age(p.at) : t - p.at) / 1000)); }
      var c = o.p && b >= 0 ? o.p[b] : 0, g = x.sp + ':' + x.g; if(!c || seen[g]) whole = false; else d *= dec(c); seen[g] = 1; return o; })};
    return {ko: X.on.reduce(function(a, x){ return x.ko && (!a || x.ko < a) ? x.ko : a; }, 0), lv: out, games: X.on, odds: whole ? Math.round(d >= 2 ? (d - 1) * 100 : -100 / (d - 1)) : null}; }
  /* the same legs again: is the slip already kept this bet, or the one from before the game? */
  function same(old, L){ return !L || !!old.lv || (L.ko > 0 && +(old.saved || old.placed || 0) >= L.ko); }
  function put(r, L){ if(!L || r.lv) return; r.lv = L.lv; if(r.placed) return; r.odds = L.odds; r.name = String(r.name || 'Slip').replace(/ \u00b7 [+-]\d+$/, '') + (L.odds != null ? ' \u00b7 ' + (L.odds > 0 ? '+' : '') + L.odds : ''); }
  /* ---- the score and the clock ---- */
  function day(t){ return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(t)).replace(/\D/g, ''); }
  function state(L){ var by = {}, got = {}, t = L.lv.t; L.games.forEach(function(x){ if(!ESPN[x.sp]) return; var k = x.sp + '|' + day(x.ko || t); (by[k] = by[k] || []).push(x); });
    return Promise.all(Object.keys(by).map(function(k){ var q = k.split('|'), u = 'https://site.api.espn.com/apis/site/v2/sports/' + ESPN[q[0]] + '/scoreboard?dates=' + q[1] + (q[0] === 'cbb' ? '&groups=50&limit=400' : q[0] === 'cfb' ? '&groups=80&limit=200' : '');
      return fetch(u, {cache: 'no-store', keepalive: true}).then(function(r){ return r.ok && Date.now() - t < 45 * 1000 ? r.json() : null; }).then(function(d){ ((d && d.events) || []).forEach(function(ev){ var c = (ev.competitions || [])[0] || {}, st = c.status || ev.status || {}, T = {};
          (c.competitors || []).forEach(function(x){ var a = String((x.team || {}).abbreviation || '').toUpperCase(); T[x.homeAway] = {a: q[0] === 'nfl' ? EAB[a] || a : a, s: +x.score || 0}; }); if(!T.home || !T.away || (st.type || {}).state !== 'in') return;
          by[k].forEach(function(x){ var up = String(x.l.gk || '').toUpperCase().split(/[^A-Z0-9]+/), id = [x.g].concat(String(x.l.id || '').split('|')); if(!(q[0] === 'nfl' ? x.g === T.away.a + '-' + T.home.a : id.indexOf(String(ev.id)) >= 0 || (up.indexOf(T.away.a) >= 0 && up.indexOf(T.home.a) >= 0))) return;
            got[x.sp + ':' + x.g] = {d: (st.type || {}).shortDetail || '', a: T.away.a, h: T.home.a, as: T.away.s, hs: T.home.s}; }); }); }).catch(function(){}); })).then(function(){ return Object.keys(got).length ? got : null; }); }
  /* autosave.js has written the record; the score follows when ESPN answers. edit(f) changes the record */
  function after(L, edit){ state(L).then(function(s){ if(s) edit(function(r){ if(r.lv && r.lv.t === L.lv.t) r.lv.s = s; });
    try { if(window.bsTrack){ var sp = {}; L.games.forEach(function(x){ sp[x.sp] = 1; }); window.bsTrack('live_bet', {sports: Object.keys(sp).sort().join('+'), legs: L.lv.l.length, bets: JSON.stringify(L.lv.l), odds: L.odds, state: s ? JSON.stringify(s) : null}); } } catch(e){} }); }
  /* "6:59 - 2nd" as "2nd 6:59"; the first live game's score */
  function words(lv){ var k = lv && lv.s && Object.keys(lv.s)[0], s = k && lv.s[k]; return s ? String(s.d).replace(/^(\d*:?\d+(?:\.\d)?) - (.+)$/, '$2 $1') + ', ' + s.a + ' ' + s.as + ', ' + s.h + ' ' + s.hs : ''; }
  window.bsLiveLog = {read: read, same: same, put: put, after: after, words: words};
})();

(function(){ if(window.bsAutoSave) return;
  var K = 'bs_auto', MS = 9000, DAY = 864e5, BOOK = /^(https?:\/\/[^\/]*(fanduel|draftkings|hardrock)[^\/]*\/|hardrock:)/i, card = null, timer = null;
  function arr(k){ try { var a = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function put(k, a){ window.bsAutoSaving = 1; try { localStorage.setItem(k, JSON.stringify(a)); return true; } catch(e){ return false; } finally { window.bsAutoSaving = 0; } }
  function pend(v){ try { if(v === undefined) return JSON.parse(sessionStorage.getItem(K) || 'null'); if(v){ sessionStorage.setItem(K, JSON.stringify(v)); sessionStorage.setItem('bs_auto_t', String(v.t)); } else sessionStorage.removeItem(K); } catch(e){} return null; }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function told(k){ try { window.dispatchEvent(new StorageEvent('storage', {key: k, newValue: null})); } catch(e){} try { if(window.bsPaintSave) window.bsPaintSave(); } catch(e){} }
  function lists(){ var o = []; try { for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i) || ''; if(k === 'bs_xslips' || /^bs_slips_w\d+$/.test(k)) o.push(k); } } catch(e){} return o; }
  /* one slip, whichever list holds it: the same legs read the same (an NFL leg by its board key, any other by its results id) */
  function sig(r){ return (r.keys ? r.keys.map(String) : (r.legs || []).map(function(l){ return String(l.k || l.id || l.n + l.l); })).slice().sort().join('\n'); }
  function where(id){ var hit = null; lists().forEach(function(k){ arr(k).forEach(function(s){ if(s && s.id === id) hit = {k: k, s: s}; }); }); return hit; }
  function drop(id){ var w = where(id); if(!w) return false; put(w.k, arr(w.k).filter(function(s){ return !s || s.id !== id; })); told(w.k); return true; }
  /* run a save; what it wrote is kept unless the same slip is already there. {id, again} or null */
  function run(f, href, t){ var had = {}, r = null; lists().forEach(function(k){ arr(k).forEach(function(s){ if(s && s.id) had[s.id] = 1; }); });
    window.bsAutoSaving = 1; try { r = f(); } catch(e){ r = null; } finally { window.bsAutoSaving = 0; }
    if(!r || !r.id) return null; var w = where(r.id); if(!w) return null; var G = window.bsLiveLog, V = null; try { V = G ? G.read(w.s, href, t) : null; } catch(e){}   /* a leg's game is on: livelog.py */
    function live(id){ if(!V) return; var x = where(id), a = arr(x.k), put1 = 0; a.forEach(function(s){ if(s && s.id === id && !s.lv){ G.put(s, V); put1 = 1; } }); if(put1 && put(x.k, a)) G.after(V, function(f2){ var y = where(id); if(!y) return; var b = arr(y.k); b.forEach(function(s){ if(s && s.id === id) f2(s); }); if(put(y.k, b)) told(y.k); }); }
    if(had[r.id]){ if(V && G.same(w.s, V)) live(r.id); return {id: r.id, again: 1}; }
    var me = sig(w.s), old = null; lists().forEach(function(k){ arr(k).forEach(function(s){ if(s && s.id !== r.id && had[s.id] && Date.now() - (+(s.saved || s.placed) || 0) < 1.5 * DAY && sig(s) === me && (!G || G.same(s, V))) old = s; }); });
    if(old){ drop(r.id); live(old.id); return {id: old.id, again: 1}; }
    var a = arr(w.k); a.forEach(function(s){ if(s && s.id === r.id) s.tap = 1; }); put(w.k, a); live(r.id); return {id: r.id, again: 0}; }
  /* a promoted slip's own record: the slip page's Save (shortlinks.py SAVE_JS) */
  function promo(d){ var x = d.x && d.x.length && d.c, k = x ? 'bs_xslips' : 'bs_slips_w' + d.w; if(!x && !(d.w && d.k && d.k.length)) return null;
    var r = x ? {id: 'b' + Date.now().toString(36), name: d.n || 'Slip', odds: d.o != null ? d.o : null, fair: d.p != null ? d.p : null, saved: Date.now(), from: 'link', code: d.c, fd: d.fd || null, legs: d.x}
      : {id: 'b' + Date.now().toString(36), name: d.n || 'Slip', keys: d.k, odds: d.o != null ? d.o : null, stake: 1, fd: d.fd || null, saved: Date.now(), from: 'link'};
    if(x && d.w && d.x.some(function(l){ return l.sp === 'nfl'; })) r.w = d.w; if(d.g) r.g = d.g;
    var a = arr(k); a.push(r); if(x && a.length > 200) a = a.slice(-200); return put(k, a) ? r : null; }
  function js(s){ try { return JSON.parse(s || 'null'); } catch(e){ return null; } }
  function find(a, href){ if(a.matches('a.rdn-a') && window.bsRideIt) return {from: 'ride', f: function(){ return window.bsRideIt.save(a); }};   /* 12/30, rideit.py: a cashed leg's next number is a slip of its own */
    var el = a.closest('[data-bsslip]'), d = el && js(el.getAttribute('data-bsslip')); if(d) return {from: 'promo', f: function(){ return promo(d); }};
    el = a.closest('.bl'); el = el && a.closest('.go') && el.querySelector('.sv[data-slip]'); d = el && js(el.getAttribute('data-slip')); if(d) return {from: 'link', f: function(){ return promo(d); }};
    el = a.closest('article.post[data-id]'); if(el && window.bsPostSave) return {from: 'tailgate', f: function(){ return window.bsPostSave(+el.getAttribute('data-id')); }};
    if(a.closest('.bsreel')){ var hit = null; [].forEach.call(document.querySelectorAll('[data-bsslip]'), function(c){ if(!hit) [].forEach.call(c.querySelectorAll('a[href]'), function(l){ if(l.getAttribute('href') === href) hit = js(c.getAttribute('data-bsslip')); }); });
      if(!hit) [].forEach.call(document.querySelectorAll('script.rl-feed'), function(s){ (js(s.textContent) || []).forEach(function(r){ for(var b in (r.links || {})) if(r.links[b] === href && r.sv) hit = r.sv; }); });
      return hit ? {from: 'promo', f: function(){ return promo(hit); }} : null; }
    var H = window.bsNudgeHooks || []; for(var i = 0; i < H.length; i++){ try { var s = H[i](a); if(s && s.legs && s.legs.length && s.save) return {from: 'slip', own: 1, f: s.save}; } catch(e){} }
    return null; }
  function keep(q){ var r = run(q.f, q.href, q.t || Date.now()); if(!r) return null; var w = where(r.id), n = w ? (w.s.keys || w.s.legs || []).length : 0;
    pend({id: r.id, again: r.again, own: q.own ? 1 : 0, t: q.t || Date.now()}); if(w) told(w.k); track('auto_save', {from: q.from, legs: n, again: r.again}); show(); return r; }
  document.addEventListener('click', function(e){ if(e.button > 0 || e.defaultPrevented) return; var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a) return;
    var h = a.getAttribute('href') || ''; if(!BOOK.test(h) || a.getAttribute('aria-disabled') === 'true' || a.classList.contains('off')) return; var q = find(a, h); if(q){ q.href = h; keep(q); } }, true);
  /* ---- the card ---- */
  function shut(){ clearTimeout(timer); timer = null; if(card) card.remove(); card = null; }
  function done(){ shut(); pend(null); }
  function hold(){ clearTimeout(timer); timer = null; if(card && !document.hidden) timer = setTimeout(function(){ if(busy()) hold(); else done(); }, MS); }
  function busy(){ try { return !!(window.bsAlertAsk && window.bsAlertAsk.busy && window.bsAlertAsk.busy()); } catch(e){ return false; } }
  function show(){ var p = pend(); if(!p || !p.id) return; if(Date.now() - p.t > 2 * 3600e3 || !where(p.id)){ done(); return; } if(/^\/me\/?(index\.html)?$/.test(location.pathname)){ done(); return; }   /* My BetSweep shows the slip itself */ if(card && card.__id === p.id && card.__again === p.again && !p.own){ hold(); return; } shut();
    if(!document.body) return; if(!document.getElementById('bsautocss')){ var st = document.createElement('style'); st.id = 'bsautocss'; st.textContent = ".bsauto{position:fixed;left:10px;right:10px;top:calc(env(safe-area-inset-top,0px) + 62px);z-index:2147481000;max-width:460px;margin:0 auto;box-sizing:border-box;padding:12px 12px 12px 14px;border-radius:16px;background:#141a24;color:#fff;border:1px solid rgba(255,255,255,.16);box-shadow:0 10px 28px rgba(0,0,0,.35);font:14px/1.35 'IBM Plex Sans',system-ui,sans-serif;animation:bsautoin .22s ease-out}.bsauto .h{display:flex;gap:10px;align-items:flex-start;padding-right:34px} .bsauto .h i{flex:none;width:22px;height:22px;border-radius:50%;background:#1f9d57;display:grid;place-items:center}.bsauto .h svg{width:13px;height:13px;display:block} .bsauto b{display:block;font-size:16px;line-height:1.35} .bsauto .h span span{display:block;color:rgba(255,255,255,.82)}.bsauto .f{display:flex;gap:8px;margin-top:10px} .bsauto .f > *{font:700 14.5px/1 'IBM Plex Sans',system-ui,sans-serif;min-height:44px;box-sizing:border-box;display:grid;place-items:center;border-radius:22px;padding:0 14px;cursor:pointer;text-decoration:none;white-space:nowrap}.bsauto .f a{flex:1;background:#fff;color:#141a24} .bsauto .f button{background:none;color:#fff;border:1px solid rgba(255,255,255,.35)}.bsauto .f .wide{flex:1}.bsauto .x{position:absolute;right:4px;top:4px;width:44px;height:44px;border:0;background:none;color:rgba(255,255,255,.75);font:22px/1 system-ui,sans-serif;cursor:pointer}@keyframes bsautoin{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:none}}@media (prefers-reduced-motion:reduce){.bsauto{animation:none}}"; document.head.appendChild(st); }
    var c = card = document.createElement('div'); c.className = 'bsauto'; c.__id = p.id; c.__again = p.again; c.setAttribute('role', 'status'); var bet = p.own && window.bsAskBet && window.bsAskBet(true), bk = p.own && window.bsSlipKeep && bsSlipKeep.held && bsSlipKeep.held();
    c.innerHTML = '<div class="h"><i aria-hidden="true"><svg viewBox="0 0 12 12" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6.4l2.3 2.3 4.7-5.2"/></svg></i><span><b>' + (p.again ? 'Already in My BetSweep' : 'Saved to My BetSweep') + '</b><span>We\u2019ll follow every leg and show you if it cashes.</span></span></div>'
      + '<div class="f"><a href="/me/#slip=' + encodeURIComponent(where(p.id).s.code || p.id) + '" data-a="open">Follow it</a>' + (bet ? '<button type="button" data-a="bet">Add my bet</button>' : '') + (p.again ? '' : '<button type="button" data-a="undo">Undo</button>') + '</div>' + (bk ? '<div class="f"><button type="button" class="wide" data-a="back">Put the legs back in my slip</button></div>' : '') + '<button type="button" class="x" data-a="close" aria-label="Close">\u00d7</button>';
    document.body.appendChild(c); place(); hold();
    c.addEventListener('click', function(e){ var b = e.target.closest('[data-a]'); if(!b) return; e.stopPropagation(); var a = b.getAttribute('data-a'); track('auto_save_tap', {a: a}); done();
      if(a === 'undo'){ drop(p.id); if(window.bsSaid) window.bsSaid('undo', {t: 'Removed from My BetSweep'}); }
      if(a === 'back') bsSlipKeep.back();
      if(a === 'bet') window.bsAskBet(); }); }
  /* 12/29 (audit): on the way back from the book the betslip sheet is still open, and the card landed on its title and its close
     button for nine seconds. With the sheet open the card sits just under the sheet's top row; it goes back up when the sheet shuts. */
  function place(){ if(!card) return; card.style.top = ''; var x = document.querySelector('.bsdrov .bsdrx'); if(!x || !x.getClientRects().length) return;
    var r = x.getBoundingClientRect(), c = card.getBoundingClientRect(); if(r.bottom > c.top && r.top < c.bottom && r.bottom + 8 + c.height < innerHeight) card.style.top = Math.round(r.bottom + 8) + 'px'; }
  document.addEventListener('click', function(){ if(card) setTimeout(place, 380); }, true);
  function back(){ if(!document.hidden && pend()) setTimeout(show, 250); }
  document.addEventListener('visibilitychange', function(){ if(document.hidden){ clearTimeout(timer); timer = null; } else back(); }); addEventListener('pageshow', back);
  window.bsAutoSave = {
    /* slipdrawer.leave: the NFL slip's own record, unless this same tap already wrote one. The id of the slip's record, or null */
    own: function(t0, f, href){ var p = pend(); if(p && Math.abs(p.t - t0) < 3000){ if(!p.own){ return null; } shut(); show(); return p.id; } var r = keep({from: 'slip', own: 1, t: t0, f: f, href: href}); return r && r.id; },
    /* this trip's slip is saved: nothing else needs to ask for it (impnudge.py) */
    since: function(t){ try { return +(sessionStorage.getItem('bs_auto_t') || 0) >= t - 3000; } catch(e){ return false; } },
    /* the record a tap at t0 wrote (sport_slip.py), or null */
    id: function(t0){ var p = pend(); return p && Math.abs(p.t - t0) < 3000 ? p.id : null; },
    legs: function(id){ var w = where(id); return w ? (w.s.keys || w.s.legs || []).length : 0; },
    edit: function(id, f){ var w = where(id); if(!w) return null; var a = arr(w.k), r = null; a.forEach(function(s){ if(s && s.id === id){ f(s); r = s; } }); if(!r || !put(w.k, a)) return null; told(w.k); return r; },
    odds: function(id){ var w = where(id); return w && w.s.lv ? {o: w.s.odds != null ? +w.s.odds : null} : null; },   /* a live bet's own price (livelog.py), for "Add my bet" */
    drop: drop, repaint: function(){ if(card){ shut(); show(); } }, has: function(id){ return !!(id && where(id)); }, close: done};
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', back); else back();
})();
/* 12/29 (audit): a Hard Rock parlay is an app link (hardrock://betslip/a,b). A phone opens the Hard Rock app; a computer has nothing to
     open it with, so the button did nothing at all. On a computer the tap now says where it works, once, in a small note. Phones and
     tablets are left alone, and so is the one-leg link (an https page that opens anywhere). Its own function: it must run where visit counting is off. */
(function(){
  document.addEventListener('click', function(e){ var a = e.target && e.target.closest && e.target.closest('a[href^="hardrock://"]'); if(!a || e.defaultPrevented) return;
    var ua = navigator.userAgent || ''; if(/Android|iPhone|iPad|iPod|Mobile/i.test(ua) || (/Mac/i.test(navigator.platform || '') && navigator.maxTouchPoints > 1)) return;
    e.preventDefault(); var o = document.getElementById('bshrn'); if(o) o.remove();
    var d = document.createElement('div'); d.id = 'bshrn'; d.setAttribute('role', 'status'); d.textContent = 'Hard Rock parlays open in the Hard Rock app. Open BetSweep on your phone and tap Hard Rock there.';
    d.style.cssText = 'position:fixed;left:50%;bottom:84px;transform:translateX(-50%);z-index:2147483000;max-width:min(420px,calc(100vw - 32px));box-sizing:border-box;background:#1b1a17;color:#fff;border-radius:12px;padding:12px 16px;font:600 14px/1.4 system-ui,-apple-system,Segoe UI,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.3);text-align:center';
    document.body.appendChild(d); setTimeout(function(){ d.remove(); }, 8000); });
})();

(function(){
  if(typeof window === 'undefined' || window.__bsImpN) return; window.__bsImpN = 1;
  var GO = 'bs_fdgo', REST = 'bs_impn', path = location.pathname.replace(/index\.html$/, ''), tap = 0;
  function get(k){ try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch(e){ return null; } }
  function set(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch(e){} }
  function track(a, p){ try { if(window.bsTrack) window.bsTrack(a, p || {}); } catch(e){} }
  /* a FanDuel link tapped (the Tailgate sheet's replay included) and then the page left for the book */
  document.addEventListener('click', function(e){ var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a) return;
    if(/^https?:\/\/[^\/]*fanduel\.com\//i.test(a.getAttribute('href') || '')) tap = Date.now(); }, true);
  var wo = window.open; try { window.open = function(u){ if(/^https?:\/\/[^\/]*fanduel\.com\//i.test(String(u || ''))) tap = Date.now(); return wo.apply(window, arguments); }; } catch(e){}
  function left(){ if(tap && Date.now() - tap < 15000){ set(GO, {t: tap}); tap = 0; } }
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'hidden') left(); else setTimeout(back, 600); });
  addEventListener('pagehide', left);
  addEventListener('pageshow', function(){ setTimeout(back, 900); });
  function asked(t){ if(window.bsAutoSave && window.bsAutoSave.since(t)) return true; try { return !!sessionStorage.getItem('bs_went'); } catch(e){ return false; } }
  var el = null;
  function back(){ var g = get(GO); if(!g || !g.t || g.shown || el) return; var age = Date.now() - g.t;
    if(age < 20000) return; if(age > 2 * 3600e3){ try { localStorage.removeItem(GO); } catch(e){} return; }
    if(/^\/me\/?$/.test(path) || asked(g.t)) return;
    var r = get(REST) || {}; if(r.until && Date.now() < r.until) return;
    g.shown = 1; set(GO, g); show(); }
  function show(){ var st = document.createElement('style'); st.textContent = "\n.impn{position:fixed;left:10px;right:10px;bottom:calc(74px + env(safe-area-inset-bottom));z-index:130;max-width:500px;margin:0 auto;background:#0D171E;color:#fff;border-radius:16px;padding:14px 14px 12px;box-shadow:0 10px 30px rgba(0,0,0,.35);font-family:inherit;transform:translateY(12px);opacity:0;transition:transform .2s,opacity .2s}\n.impn.in{transform:none;opacity:1}\n@media (prefers-reduced-motion: reduce){.impn{transition:none}}\n.impn .r{display:flex;gap:12px;align-items:center} .impn .ic{font-size:28px;line-height:1} .impn b{display:block;font-size:16px;line-height:1.25}\n.impn .r span{font-size:13px;line-height:1.4;opacity:.85}\n.impn .f{display:flex;gap:8px;margin-top:12px} .impn .f a,.impn .f button{font:inherit;font-weight:800;font-size:15px;border-radius:10px;padding:11px 14px;text-align:center;cursor:pointer}\n.impn .f a{flex:1;background:#D23A2C;color:#fff;text-decoration:none} .impn .f button{background:none;color:#fff;border:1px solid rgba(255,255,255,.35)}\n"; (document.head || document.documentElement).appendChild(st);
    el = document.createElement('div'); el.className = 'impn'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Placed it on FanDuel?');
    el.innerHTML = '<div class="r"><div class="ic" aria-hidden="true">🧾</div><div><b>Placed it on FanDuel?</b><span>Screenshot the slip and add it. We\'ll sweat every leg on Games and grade it.</span></div></div>'
      + '<div class="f"><a href="/me/#import" data-impn="add">Add screenshot</a><button type="button" data-impn="no">Not now</button></div>';
    document.body.appendChild(el); requestAnimationFrame(function(){ el.classList.add('in'); }); track('imp_nudge_shown');
    el.addEventListener('click', function(e){ var b = e.target.closest('[data-impn]'); if(!b) return; var a = b.getAttribute('data-impn'), r = get(REST) || {};
      track('imp_nudge', {a: a});
      if(a === 'no'){ r.no = (r.no || 0) + 1; if(r.no >= 2){ r.until = Date.now() + 7 * 864e5; r.no = 0; } set(REST, r); el.remove(); el = null; }
      else { r.no = 0; set(REST, r); } }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(back, 900); }); else setTimeout(back, 900);
})();

(function(){var b=document.getElementById("bsswn");if(!b||!window.fetch)return;var a=b.parentNode,K="bs_sweepseen",onT=location.pathname.indexOf("/today/")===0;function cday(t){return new Intl.DateTimeFormat("en-CA",{timeZone:"America/Chicago",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date(t));}function seen(){try{var s=JSON.parse(localStorage.getItem(K)||"[]");return Array.isArray(s)?s:[];}catch(e){return[];}}function mark(ks){var s=seen();ks.forEach(function(k){if(s.indexOf(k)<0)s.push(k);});try{localStorage.setItem(K,JSON.stringify(s.slice(-20)));}catch(e){}}fetch("/b/sweepdot.json").then(function(r){return r.ok?r.json():[];}).then(function(d){var now=+(new URLSearchParams(location.search).get("swnow"))||Date.now(),today=cday(now);var ks=(Array.isArray(d)?d:[]).filter(function(p){var day=+p.ko>0?cday(+p.ko):String(p.p||"").slice(0,10);return p&&p.k&&day===today;}).map(function(p){return p.k;});if(!ks.length)return;if(onT){mark(ks);return;}var s=seen();if(ks.every(function(k){return s.indexOf(k)>=0;}))return;b.hidden=false;a.setAttribute("aria-label","BetSweep: Today. New Sweep posted");a.setAttribute("title","New Daily Sweep: tap for Today");a.addEventListener("click",function(){mark(ks);});}).catch(function(){});})();

(function(){if(!window.fetch||!document.getElementById("sitenav"))return;var K="bs_cashedseen",SH=48*3600*1000,RK="<svg viewBox=\"0 0 40 20\" width=\"34\" height=\"17\" aria-hidden=\"true\"><path class=\"bscfl\" d=\"M7 10 L0 6.5 L2.5 10 L0 13.5 Z\" fill=\"#ffb02e\"/><path d=\"M8 6 H27 Q35 6.5 39 10 Q35 13.5 27 14 H8 Z\" fill=\"#F1E8D7\"/><path d=\"M30 6.6 Q35.5 7.5 39 10 Q35.5 12.5 30 13.4 Z\" fill=\"#E32920\"/><path d=\"M9 6 L5 1.5 L15 6 Z M9 14 L5 18.5 L15 14 Z\" fill=\"#E32920\"/><circle cx=\"22\" cy=\"10\" r=\"2.1\" fill=\"#0D171E\"/></svg>";if(/^\/(how|guide|terms|privacy|responsible-gambling)\//.test(location.pathname))return;function seen(){try{var s=JSON.parse(localStorage.getItem(K)||"[]");return Array.isArray(s)?s:[];}catch(e){return[];}}function mark(k){var s=seen();if(s.indexOf(k)<0)s.push(k);try{localStorage.setItem(K,JSON.stringify(s.slice(-30)));}catch(e){}}function am(o){o=+o||0;return o?(o>0?"+":"")+Math.round(o):"";}function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c];});}fetch("/b/cashed.json").then(function(r){return r.ok?r.json():[];}).then(function(d){var now=+(new URLSearchParams(location.search).get("cashnow"))||Date.now(),s=seen();var p=(Array.isArray(d)?d:[]).filter(function(x){return x&&x.k&&+x.ko>0&&now>=+x.ko&&now-+x.ko<SH&&s.indexOf(x.k)<0;})[0];if(!p)return;var href="/b/"+p.k+"/",onSlip=location.pathname.indexOf(href)===0,rk=/missile|rocket/i.test(p.t||""),flew=0;try{flew=sessionStorage.getItem("bs_cashflew")===p.k;sessionStorage.setItem("bs_cashflew",p.k);}catch(e){}var st=document.createElement("style");st.textContent=".bscash{position:relative;z-index:30;display:flex;align-items:center;gap:10px;min-height:44px;padding:6px 8px 6px 14px;background:#0D171E;color:#F1E8D7;border-bottom:2px solid #58CC91;overflow:hidden;font:600 13.5px/1.25 var(--body,system-ui,sans-serif)}.bscash a.bscg{flex:1;min-width:0;display:flex;align-items:center;gap:10px;color:inherit;text-decoration:none}.bscash .bsct{flex:none;font:800 italic 13px/1 var(--display,'Barlow Condensed',sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#0D171E;background:#58CC91;border-radius:4px;padding:4px 7px 3px}.bscash .bscn{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:800 italic 17px/1.1 var(--brand,var(--display,sans-serif));letter-spacing:-.01em}.bscash .bsco{flex:none;font:800 17px/1 var(--display,'Barlow Condensed',sans-serif);color:#58CC91;font-variant-numeric:tabular-nums}.bscash .bscs{flex:none;margin-left:auto;font:700 12px/1 var(--display,'Barlow Condensed',sans-serif);letter-spacing:.08em;text-transform:uppercase;color:#F1E8D7;opacity:.8;white-space:nowrap}.bscash .bscr{flex:none;display:inline-flex;width:34px;height:17px}.bscash button.bscx{flex:none;width:36px;height:36px;border:0;border-radius:50%;background:none;color:#98A6B3;font-size:20px;line-height:1;cursor:pointer}.bscash button.bscx:focus-visible,.bscash a.bscg:focus-visible{outline:2px solid #58CC91;outline-offset:2px}.bscash .bscf{z-index:2;position:absolute;left:0;top:50%;width:100%;height:0;pointer-events:none}.bscash .bscf .bscr{position:absolute;left:0;top:-9px;animation:bscfly 1.5s cubic-bezier(.45,.05,.3,1) .25s both}.bscash .bscf .bsctr{position:absolute;left:0;top:-1px;height:2px;width:100%;transform-origin:0 50%;background:linear-gradient(90deg,rgba(227,41,32,0),#E32920 70%,#ffb02e);animation:bsctrail 1.5s cubic-bezier(.45,.05,.3,1) .25s both}.bscash .bscfl{animation:bscflame .12s linear infinite alternate;transform-origin:7px 10px}.bscash.flying .bscg .bscr{opacity:0}.bscash.landed .bscg .bscr{animation:bscland .45s ease-out both}.bscash .bscb{position:absolute;width:8px;height:8px;margin:-4px 0 0 -4px;border-radius:50%;pointer-events:none;box-shadow:0 -14px 0 -2px #58CC91,12px -7px 0 -2px #ffb02e,12px 7px 0 -2px #E32920,0 14px 0 -2px #58CC91,-12px 7px 0 -2px #ffb02e,-12px -7px 0 -2px #E32920;animation:bscboom .6s ease-out both}@keyframes bscfly{0%{transform:translate(-40px,9px) rotate(-10deg);opacity:1}50%{transform:translate(calc(var(--bsc-w,100vw) * .5),-5px) rotate(3deg)}85%{opacity:1}100%{transform:translate(calc(var(--bsc-w,100vw) + 10px),0) rotate(0);opacity:0}}@keyframes bsctrail{0%{transform:scaleX(0);opacity:1}75%{opacity:.85}100%{transform:scaleX(1);opacity:0}}@keyframes bscflame{to{transform:scaleX(1.5)}}@keyframes bscland{0%{transform:scale(.3) rotate(-20deg);opacity:0}70%{transform:scale(1.25) rotate(6deg);opacity:1}100%{transform:none}}@keyframes bscboom{0%{transform:scale(.2);opacity:1}100%{transform:scale(1.6);opacity:0}}@media (max-width:420px){.bscash{gap:6px;padding-left:10px}.bscash a.bscg{gap:7px}.bscash .bscn{font-size:15px}.bscash .bsco{font-size:15px}.bscash .bscs{display:none}}@media (prefers-reduced-motion:reduce){.bscash .bscf{display:none}.bscash.flying .bscg .bscr{opacity:1}.bscash .bscfl,.bscash.landed .bscg .bscr,.bscash .bscb{animation:none}}";document.head.appendChild(st);var el=document.createElement("div");el.className="bscash"+(rk?" flying":"");el.id="bscash";el.setAttribute("role","status");el.innerHTML=(onSlip?"<div class=\"bscg\">":"<a class=\"bscg\" href=\""+href+"\">")+"<span class=\"bsct\">Cashed</span>"+(rk?"<span class=\"bscr\">"+RK+"</span>":"")+"<span class=\"bscn\">"+esc(p.t)+"</span><span class=\"bsco\">"+esc(am(p.o))+"</span>"+(onSlip?"</div>":"<span class=\"bscs\">See the slip &rsaquo;</span></a>")+"<button class=\"bscx\" type=\"button\" aria-label=\"Close\">&times;</button>"+(rk?"<span class=\"bscf\"><span class=\"bsctr\"></span><span class=\"bscr\">"+RK+"</span></span>":"");var nav=document.getElementById("sitenav"),af=nav,nx=nav.nextElementSibling;while(nx&&(nx.tagName==="SCRIPT"||/\b(sptabs|pltabs|pgsw)\b/.test(nx.className))){if(nx.tagName!=="SCRIPT")af=nx;nx=nx.nextElementSibling}af.parentNode.insertBefore(el,af.nextSibling);el.querySelector("button.bscx").addEventListener("click",function(){mark(p.k);el.remove();});var a=el.querySelector("a.bscg");if(a)a.addEventListener("click",function(){mark(p.k);});if(window.bsCash&&/^\s*(the\s+)?daily\s+sweep/i.test(p.t||""))window.bsCash(el,p.k);if(rk){var dot=el.querySelector(".bscg .bscr"),fx=el.querySelector(".bscf"),bx=el.getBoundingClientRect(),rb=dot.getBoundingClientRect(),end=rb.left-bx.left;fx.style.setProperty("--bsc-w",bx.width+"px");var land=function(){el.classList.remove("flying");el.classList.add("landed");var b=document.createElement("span");b.className="bscb";b.style.left=(end+17)+"px";b.style.top="50%";el.appendChild(b);setTimeout(function(){b.remove();if(fx)fx.remove();},700);};if(flew||(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)){el.classList.remove("flying");fx.remove();}else setTimeout(land,1650);}}).catch(function(){});})();

(function(){
  var root = document.querySelector('.bl'); if(!root || !window.MutationObserver) return;
  var CSS = "/s/cashed-ticket.css?v=d9ba1aed", link = null, ready = false;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function won(){ var h = root.querySelector('#blhow'), st = root.querySelector('.hd .st');
    return (h && h.getAttribute('data-how') === 'won') || (st && st.classList.contains('won')); }
  function ticket(){
    var ul = root.querySelector('ul.legs'), pf = root.querySelector('.pf');
    if(!won()){ if(root.classList.contains('tkt') && pf && !pf.querySelector('.tkser')) root.classList.remove('tkt'); return; }
    if(!ul || !pf || pf.querySelector('.tkser')) return;
    if(!link){ link = document.createElement('link'); link.rel = 'stylesheet'; link.href = CSS; link.onload = function(){ ready = true; ticket(); }; document.head.appendChild(link); }
    if(!ready) return;   /* the page stays as it was until the ticket's own styles are in (or for good, if they fail) */
    var li = ul.children, n = li.length; if(!n) return;
    for(var i = 0; i < n; i++){ var o = li[i].querySelector('.o'), ck = li[i].querySelector('.ck'), T = '<i class="tkc" role="img" aria-label="hit">\u2713</i>';
      if(ck) ck.remove();                                        /* one kind of check on a ticket: the round one, on the right */
      if(o && o.querySelector('.hp')) o.innerHTML = T;           /* the leftover "Add" button of a leg the link could not load */
      else if(o) o.insertAdjacentHTML('beforeend', o.textContent.trim() ? T.replace('tkc"', 'tkc tkc2"') : T);
      li[i].classList.add('hit'); }
    var ko = +root.getAttribute('data-last-ko') || 0, d = ko ? new Date(ko) : null, day = '', yr = '';
    try { if(d){ day = d.toLocaleDateString('en-US', {month: 'short', day: 'numeric'}); yr = String(d.getFullYear()); } } catch(e){}
    var big = pf.querySelector('.big'), lab = big && big.querySelector('small'), tn = big && big.lastChild, md = pf.querySelector('.md');
    if(lab && lab.textContent.trim() === 'FanDuel') lab.textContent = 'Paid at FanDuel';
    if(tn && tn.nodeType === 3 && tn.textContent.trim()){ var sp = document.createElement('span'); sp.className = 'tkn'; sp.textContent = tn.textContent.trim(); big.replaceChild(sp, tn); }
    if(md) md.innerHTML = '<span class="tkst">Cashed<small>' + n + ' of ' + n + (n === 1 ? ' leg' : ' legs') + (day ? ' \u00b7 ' + esc(day) : '') + '</small></span>';
    var code = (root.getAttribute('data-code') || '').toUpperCase();
    pf.insertAdjacentHTML('beforeend', '<i class="tkemb" aria-hidden="true"></i><div class="tkser"><span>' + (code ? 'No. ' + esc(code) : 'BetSweep') + '</span><span>betsweep.co' + (yr ? ' \u00b7 ' + yr : '') + '</span></div><i class="tksh" aria-hidden="true"></i>');
    root.classList.add('tkt');
    try { if(window.bsTrack) window.bsTrack('cashed_ticket', {code: code}); } catch(e){}
  }
  var t = 0; function soon(){ clearTimeout(t); t = setTimeout(ticket, 30); }
  ticket();
  new MutationObserver(soon).observe(root, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-how', 'class']});
})();

;(function(){try{
  if(!('IntersectionObserver' in window) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
  var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.remove('atw'); io.unobserve(e.target); } }); }, {threshold: .5});
  [].forEach.call(document.querySelectorAll('.card.bb .atm.night'), function(el){ el.classList.add('atw'); io.observe(el); });
}catch(e){}})();

(function(){
  var nav=document.getElementById("sitenav"), tabs=nav&&nav.querySelector(".tabs"), K="bs_noholiday";
  if(!tabs||window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var mem=false;   /* a browser that blocks storage: the switch still works for this page */
  function off(){ try{ return localStorage.getItem(K)==="1"; }catch(e){ return mem; } }
  var css=document.createElement("style"); css.id="bsfxcss"; css.textContent=
    ".sitenav .tabs a.mfx{display:flex;align-items:center;justify-content:space-between;gap:12px;cursor:pointer;-webkit-tap-highlight-color:transparent}"
    +".mfx .sw{position:relative;width:38px;height:22px;border-radius:999px;background:#8d8877;flex:none;transition:background .15s}"
    +".mfx .sw:after{content:'';position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff;transition:transform .15s;box-shadow:0 1px 3px rgba(0,0,0,.3)}"
    +".mfx.ison .sw{background:#34c759}.mfx.ison .sw:after{transform:translateX(16px)}"
    +"@media (max-width:1240px){.sitenav .tabs>a.mfx{margin:8px 12px 0;padding:10px;background:#e7e0ce;border:0;border-left:4px solid #141a24;border-radius:4px;color:#141a24;font-weight:800;font-size:18px;line-height:1;letter-spacing:.04em}"
    +".sitenav .tabs>a.mfx small{margin-left:9px;font:500 11.5px/1 'IBM Plex Sans',system-ui,sans-serif;letter-spacing:0;text-transform:none;color:#5d6676}"
    +".sitenav .tabs>a.mfx+.plf{margin-top:2px;padding-top:0;border-top:0}}"   /* one low row, and no rule under it: the whole menu fits a phone without scrolling (tests/menu_places.py) */
    +"@media (min-width:1241px){.sitenav .tabs>a.mfx{display:none}.sitenav .ddm a.mfx{display:flex}.sitenav .ddm:has(.mfx){left:auto;right:0}}";   /* the last folder ran off the right edge on the sport pages, switch and all */
  document.head.appendChild(css);
  function paint(){ var on=!off(); tabs.querySelectorAll(".mfx").forEach(function(a){ a.classList.toggle("ison",on); a.setAttribute("aria-checked",on?"true":"false"); }); }
  function flip(e){ e.preventDefault(); mem=!off(); window.__bsFxOff=mem;
    try{ if(mem) localStorage.setItem(K,"1"); else localStorage.removeItem(K); }catch(x){}
    try{ if(window.bsTrack) window.bsTrack("effects_switch",{on:!mem}); }catch(x){}
    window.dispatchEvent(new Event("bsfx")); }
  function row(){ var a=document.createElement("a"); a.href="#"; a.className="mfx"; a.setAttribute("role","switch"); a.setAttribute("aria-label","Screen effects");
    a.innerHTML='<span>Screen effects<small>Snow, confetti and more</small></span><span class="sw" aria-hidden="true"></span>';
    a.addEventListener("click",flip); a.addEventListener("keydown",function(e){ if(e.key===" ") flip(e); }); return a; }
  tabs.insertBefore(row(),tabs.querySelector(":scope > .plf"));
  var f=tabs.querySelectorAll(".ddm"); if(f.length) f[f.length-1].appendChild(row());
  window.addEventListener("bsfx",paint);
  window.addEventListener("storage",function(e){ if(e.key===K) window.dispatchEvent(new Event("bsfx")); });
  paint();
})();

(function(){
  if(!window.requestAnimationFrame||!document.body) return;
  var q; try{ q=new URLSearchParams(location.search); }catch(e){ return; }
  var force=q.get("holiday"), fixed=+q.get("holidaynow")||0;
  function modeAt(t){ var d=new Date(t), m=d.getMonth(), n=d.getDate();
    return (m===11&&n>=30||m===0&&n===1)?"confetti":(m===11&&n>=15)?"snow":""; }
  function clock(){ return fixed||Date.now(); }
  var mode=(force==="snow"||force==="confetti")?force:modeAt(clock());
  if(!mode) return;
  if(!force&&navigator.webdriver) return;
  function off(){ try{ return localStorage.getItem("bs_noholiday")==="1"; }catch(e){ return !!window.__bsFxOff; } }
  if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var cv=document.createElement("canvas"); cv.id="bsholiday"; cv.setAttribute("aria-hidden","true");
  cv.style.cssText="position:fixed;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:9000";
  var cx=cv.getContext&&cv.getContext("2d"); if(!cx) return;
  var W=0,H=0,R=1,P=[],light=false,last=0,raf=0,burst=0,tcheck=0;
  var COL=["#E32920","#58CC91","#F1E8D7","#ffb02e","#3FA9F5"];
  function rnd(a,b){ return a+Math.random()*(b-a); }
  function size(){ R=Math.min(window.devicePixelRatio||1,2); W=window.innerWidth; H=window.innerHeight;
    cv.width=Math.round(W*R); cv.height=Math.round(H*R); cx.setTransform(R,0,0,R,0,0); }
  function tone(){ var c=getComputedStyle(document.body).backgroundColor, m=/rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)(?:[,/ ]+([\d.]+))?/.exec(c||"");
    if(!m||m[4]==="0"){ c=getComputedStyle(document.documentElement).backgroundColor; m=/rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/.exec(c||""); }
    light=!!m&&(0.299*m[1]+0.587*m[2]+0.114*m[3])>150; }
  function want(){ var a=W*H;
    if(mode==="snow") return Math.max(18,Math.min(70,Math.round(a/9000)));
    return Math.max(12,Math.min(40,Math.round(a/16000))); }
  function make(top,fast){
    if(mode==="snow") return {x:rnd(0,W),y:top?rnd(-20,-4):rnd(0,H),r:rnd(1,3.1),v:rnd(18,52),s:rnd(6,22),p:rnd(0,6.28),w:rnd(.4,1.1),a:rnd(.45,.9)};
    return {x:rnd(0,W),y:top?rnd(fast?-H*.6:-30,-6):rnd(0,H),r:rnd(5,9),h:rnd(3,5),v:rnd(fast?120:45,fast?260:110),s:rnd(10,30),p:rnd(0,6.28),w:rnd(.6,1.6),
            g:rnd(0,6.28),gv:rnd(-5,5),c:COL[(Math.random()*COL.length)|0],k:fast?1:0};
  }
  function fill(){ P=[]; var n=want(); for(var i=0;i<n;i++) P.push(make(false,false));
    if(mode==="confetti"){ var done=0; try{ done=sessionStorage.getItem("bs_nyburst")==="1"; sessionStorage.setItem("bs_nyburst","1"); }catch(e){}
      if(!done||force){ burst=Math.min(110,Math.round(W/4)+30); for(i=0;i<burst;i++) P.push(make(true,true)); } }
    state(); }
  function state(){ window.__bsHoliday={mode:mode,n:P.length,light:light,burst:burst}; }
  function draw(t){
    raf=0; if(document.hidden||off()) return;
    var dt=Math.min(.05,(t-(last||t))/1000); last=t;
    if(t-tcheck>2000){ tcheck=t; tone();
      if(!force){ var m2=modeAt(clock()); if(m2!==mode){ mode=m2; burst=0; if(!mode){ cx.clearRect(0,0,W,H); P=[]; state(); return; } fill(); } } }
    cx.clearRect(0,0,W,H);
    if(!mode){ raf=requestAnimationFrame(draw); return; }
    for(var i=P.length-1;i>=0;i--){ var f=P[i]; f.p+=f.w*dt; f.y+=f.v*dt; f.x+=Math.sin(f.p)*f.s*dt;
      if(f.y>H+12){ if(f.k){ P.splice(i,1); continue; } P[i]=f=make(true,false); }
      if(f.x<-12) f.x=W+10; else if(f.x>W+12) f.x=-10;
      if(mode==="snow"){ cx.globalAlpha=f.a*(light?.8:.85); cx.fillStyle=light?"#9DB6CF":"#FFFFFF";
        cx.beginPath(); cx.arc(f.x,f.y,f.r,0,6.2832); cx.fill(); }
      else { f.g+=f.gv*dt; cx.globalAlpha=.9; cx.fillStyle=f.c; cx.save(); cx.translate(f.x,f.y); cx.rotate(f.p); cx.scale(1,Math.cos(f.g));
        cx.fillRect(-f.r/2,-f.h/2,f.r,f.h); cx.restore(); } }
    cx.globalAlpha=1; window.__bsHoliday.n=P.length;
    raf=requestAnimationFrame(draw);
  }
  function go(){ if(!raf&&!document.hidden&&!off()){ last=0; raf=requestAnimationFrame(draw); } }
  /* the menu's switch: off takes the canvas away at once, on puts it back */
  function sync(){ if(off()){ if(raf) cancelAnimationFrame(raf); raf=0; cv.remove(); window.__bsHoliday=null; return; }
    if(!cv.isConnected){ document.body.appendChild(cv); size(); tone(); fill(); } go(); }
  sync();
  window.addEventListener("bsfx",sync);
  window.addEventListener("resize",function(){ size(); });
  document.addEventListener("visibilitychange",go);
  window.addEventListener("pageshow",go);
})();

(function(){
  var T=[[20261230,20270101,"ny"],[20270214,20270214,"fb"],[20271230,20280101,"ny"],[20271201,20271226,"santa"],[20270317,20270317,"stp"],[20271122,20271125,"turkey"],[20270327,20270328,"bunny"],[20270209,20270209,"mardi"],[20270212,20270214,"val"],[20270401,20270401,"fool"],[20270430,20270501,"derby"],[20270509,20270509,"mom"],[20270620,20270620,"dad"],[20270531,20270531,"flag"],[20270702,20270705,"july"],[20270904,20270906,"summer"],[20270909,20270912,"kick"],[20271025,20271031,"witch"],[20271111,20271111,"flag"],[20270202,20270202,"hog"],[20270215,20270215,"pres"],[20270422,20270422,"earth"],[20270505,20270505,"cinco"],[20270621,20270621,"summer"],[20270919,20270919,"pirate"],[20270116,20270118,"crown"],[20270123,20270124,"crown"],[20270131,20270131,"crown"],[20270206,20270206,"lunar"],[20270314,20270321,"hoops"],[20270403,20270405,"hoops"],[20270408,20270411,"golf"],[20271227,20271229,"menorah"],[20270813,20270813,"cat"],[20280213,20280213,"fb"],[20281230,20290101,"ny"],[20281201,20281226,"santa"],[20280317,20280317,"stp"],[20281120,20281123,"turkey"],[20280415,20280416,"bunny"],[20280229,20280229,"mardi"],[20280212,20280214,"val"],[20280401,20280401,"fool"],[20280505,20280506,"derby"],[20280514,20280514,"mom"],[20280618,20280618,"dad"],[20280529,20280529,"flag"],[20280702,20280705,"july"],[20280902,20280904,"summer"],[20280907,20280910,"kick"],[20281025,20281031,"witch"],[20281111,20281111,"flag"],[20280202,20280202,"hog"],[20280221,20280221,"pres"],[20280422,20280422,"earth"],[20280505,20280505,"cinco"],[20280621,20280621,"summer"],[20280919,20280919,"pirate"],[20281013,20281013,"cat"]],M={"ny":5,"crown":5,"hog":5,"lunar":5,"mardi":5,"pres":5,"val":5,"fb":5,"hoops":7,"stp":7,"cap":5,"bunny":5,"fool":5,"golf":5,"earth":5,"derby":5,"cinco":5,"mom":5,"flag":5,"dad":5,"july":5,"summer":7,"cat":5,"kick":5,"pirate":5,"witch":7,"turkey":11,"santa":5,"menorah":5},q; try{ q=new URLSearchParams(location.search); }catch(e){ return; }
  var force=q.get("dress"), fixed=+q.get("holidaynow")||0;
  if(!force&&navigator.webdriver&&!fixed) return;
  var a=document.querySelector("#sitenav .brand"); if(!a) return;
  function key(){ if(force) return /^[a-z]+$/.test(force)&&force!=="none"?force:""; var d=new Date(fixed||Date.now()),n=d.getFullYear()*10000+(d.getMonth()+1)*100+d.getDate();
    for(var i=0;i<T.length;i++) if(n>=T[i][0]&&n<=T[i][1]) return T[i][2]; return ""; }
  var now="";
  function put(sel,box,src){ var im=a.querySelector("img."+sel); if(!im) return; var w=im.parentNode;
    if(!w.classList.contains("bslogod")){ w=document.createElement("span"); w.className=sel+" bslogod"; im.parentNode.insertBefore(w,im); w.appendChild(im); }
    w.querySelectorAll("img.bslogoo").forEach(function(o){ o.remove(); });
    src.forEach(function(u,back){ if(!u) return; var o=new Image(); o.className="bslogoo"; o.alt=""; o.setAttribute("aria-hidden","true"); o.decoding="async";
    o.style.cssText="position:absolute!important;display:block!important;max-width:none!important;border-radius:0!important;pointer-events:none;"+box.replace(/%/g,"%!important")+";z-index:"+(back?-1:1);
    o.onerror=function(){ o.remove(); }; o.src=u; w.appendChild(o); }); }
  function dress(){ var k=key(); if(k===now) return; now=k; var s=k?"/s/brand/dress/"+k:"", wide=innerWidth>1240;
    if(!document.getElementById("bslogodcss")){ var c=document.createElement("style"); c.id="bslogodcss"; c.textContent="#sitenav .bslogod{position:relative;z-index:0}"; document.head.appendChild(c); }
    m=k?M[k]||0:0;
    put("wmk","left:-5.83%;top:-62.16%;width:111.89%;height:178.38%",wide?[]:[m&1&&s+".svg",m&2&&s+"-b.svg"]); put("em","left:-31.25%;top:-52.08%;width:162.50%;height:162.50%",wide?[m&4&&s+"-em.svg",m&8&&s+"-emb.svg"]:[]); }
  dress();
  var was=innerWidth>1240; addEventListener("resize",function(){ var w=innerWidth>1240; if(w!==was){ was=w; now=""; dress(); } });
  document.addEventListener("visibilitychange",function(){ if(!document.hidden) dress(); });
})();

(function(){
  if(!window.requestAnimationFrame||!document.body) return;
  var T=[[20261230,20270101,""],[20270214,20270214,""],[20271230,20280101,""],[20271201,20271226,""],[20270317,20270317,"clover"],[20271122,20271125,"leaves"],[20270327,20270328,"eggs"],[20270209,20270209,"mardi"],[20270212,20270214,"hearts"],[20270401,20270401,"upside"],[20270430,20270501,"roses"],[20270509,20270509,"bloom"],[20270620,20270620,""],[20270531,20270531,""],[20270702,20270705,"fireworks"],[20270904,20270906,""],[20270909,20270912,"kickoff"],[20271025,20271031,"bats"],[20271111,20271111,""],[20270202,20270202,""],[20270215,20270215,""],[20270422,20270422,""],[20270505,20270505,"fiesta"],[20270621,20270621,""],[20270919,20270919,""],[20270116,20270118,"gold"],[20270123,20270124,"gold"],[20270131,20270131,"gold"],[20270206,20270206,"lantern"],[20270314,20270321,"hoops"],[20270403,20270405,"hoops"],[20270408,20270411,"azalea"],[20271227,20271229,""],[20270813,20270813,"luck"],[20280213,20280213,""],[20281230,20290101,""],[20281201,20281226,""],[20280317,20280317,"clover"],[20281120,20281123,"leaves"],[20280415,20280416,"eggs"],[20280229,20280229,"mardi"],[20280212,20280214,"hearts"],[20280401,20280401,"upside"],[20280505,20280506,"roses"],[20280514,20280514,"bloom"],[20280618,20280618,""],[20280529,20280529,""],[20280702,20280705,"fireworks"],[20280902,20280904,""],[20280907,20280910,"kickoff"],[20281025,20281031,"bats"],[20281111,20281111,""],[20280202,20280202,""],[20280221,20280221,""],[20280422,20280422,""],[20280505,20280505,"fiesta"],[20280621,20280621,""],[20280919,20280919,""],[20281013,20281013,"luck"]],CH=[[20270125,20270125,"football/college-football","National Championship",0,"groups=80"],[20270404,20270404,"basketball/womens-college-basketball","National Championship$",0,"groups=100"],[20270405,20270405,"basketball/mens-college-basketball","National Championship$",0,"groups=100"],[20270605,20270605,"soccer/uefa.champions","",0,""],[20270214,20270214,"football/nfl","^Super Bowl",0,""],[20270601,20270630,"basketball/nba","^NBA Finals",1,""],[20270601,20270630,"hockey/nhl","^Stanley Cup",1,""],[20271022,20271108,"baseball/mlb","^World Series",1,""],[20280213,20280213,"football/nfl","^Super Bowl",0,""],[20280601,20280630,"basketball/nba","^NBA Finals",1,""],[20280601,20280630,"hockey/nhl","^Stanley Cup",1,""],[20281022,20281108,"baseball/mlb","^World Series",1,""]],q; try{ q=new URLSearchParams(location.search); }catch(e){ return; }
  var force=q.get("fx"),fixed=+q.get("holidaynow")||0,cur="",won=null,asked=0;
  if(!force&&navigator.webdriver) return;
  if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  function off(){ try{ return localStorage.getItem("bs_noholiday")==="1"; }catch(e){ return false; } }
  function clock(){ return fixed||Date.now(); }
  function num(t){ var d=new Date(t); return d.getFullYear()*10000+(d.getMonth()+1)*100+d.getDate(); }
  function first(k){ try{ if(sessionStorage.getItem("bs_fxburst")===k) return !!force; sessionStorage.setItem("bs_fxburst",k); }catch(e){} return true; }
  var wait=null;
  function load(f){ if(window.BSFX) return f(); if(wait) return wait.push(f); wait=[f]; var s=document.createElement("script"); s.src="/s/brand/fx.js?v=ec64aa67"; s.onload=function(){ var w=wait; wait=null; if(window.BSFX) w.forEach(function(g){ g(); }); }; s.onerror=function(){ wait=null; }; document.head.appendChild(s); }
  function key(){ if(force) return force==="cash"||!/^[a-z]+$/.test(force)?"":force; if(won) return clock()<won.till?"champ":""; var n=num(clock()),h=new Date(clock()).getHours();
    for(var i=0;i<T.length;i++) if(n>=T[i][0]&&n<=T[i][1]) return ["fireworks"].indexOf(T[i][2])<0||h>=20||h<4?T[i][2]:""; return ""; }
  function check(){ var k=off()?"":key(); if(k===cur) return; cur=k; if(!k){ if(window.BSFX) BSFX.season(""); return; }
    load(function(){ if(cur===k&&!off()) BSFX.season(k,first(won?k+won.c[0]:k),won?won.c:force==="champ"?(q.get("c")||"002a5c,69be28").split(","):null); }); }
  // title days: is the final over, and who won
  function ask(){ if(force||won||off()||document.hidden||Date.now()-asked<90000) return; var t=clock(),n=num(t),y=num(t-864e5),L=CH.filter(function(c){ return n>=c[0]&&y<=c[1]; }); if(!L.length) return; asked=Date.now();
    L.forEach(function(c){ [n,y].forEach(function(d){ if(d<c[0]||d>c[1]) return; fetch("https://site.api.espn.com/apis/site/v2/sports/"+c[2]+"/scoreboard?dates="+d+(c[5]?"&"+c[5]:"")).then(function(r){ return r.ok?r.json():{}; }).then(function(j){
      (j.events||[]).forEach(function(e){ var g=(e.competitions||[])[0]||{},ko=Date.parse(e.date),w=(g.competitors||[]).filter(function(x){ return x.winner; })[0],nt=(g.notes||[]).map(function(x){ return x.headline||""; });
        if(!w||!w.team||!(((g.status||{}).type||{}).completed)||!(ko<t)||t>=ko+30*36e5||(won&&won.ko>ko)) return;
        if(c[4]&&!(g.series||{}).completed) return;
        if(c[3]?!nt.some(function(x){ return new RegExp(c[3]).test(x); }):(e.season||{}).slug!=="final") return;
        won={ko:ko,till:ko+30*36e5,c:[w.team.color||"",w.team.alternateColor||""]}; cur=""; check(); }); }).catch(function(){}); }); }); }
  window.bsCash=function(el,k){ if(off()) return; try{ if(sessionStorage.getItem("bs_fxcash")===k) return; sessionStorage.setItem("bs_fxcash",k); }catch(e){} load(function(){ if(!off()) BSFX.cash(el); }); };
  if(force==="cash") load(function(){ if(!off()) setTimeout(function(){ BSFX.cash(document.getElementById("bscash")); },500); });
  check(); ask();
  window.addEventListener("bsfx",function(){ if(off()){ cur=""; if(window.BSFX) BSFX.stop(); } else { try{ sessionStorage.removeItem("bs_fxburst"); }catch(e){} cur=""; asked=0; check(); ask(); } });
  document.addEventListener("visibilitychange",function(){ if(!document.hidden){ check(); ask(); } });
  setInterval(function(){ check(); ask(); },60000);
})();

(function(){
  var K = 'bs_founder', KR = 'bs_fref', KJ = 'bs_fjoin', KX = 'bs_fstrip', KO = 'bs_fon', REST = 14 * 864e5, PATH = location.pathname;
  function g(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function put(k, v){ try { if(v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch(e){} }
  function jg(k){ try { return JSON.parse(g(k) || 'null'); } catch(e){ return null; } }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function acc(){ return window.bsAccount || null; }
  function css(){ if(document.getElementById('fndcss')) return; var st = document.createElement('style'); st.id = 'fndcss'; st.textContent = ".fndstrip{position:relative;z-index:30;display:flex;align-items:center;gap:10px;min-height:44px;padding:6px 8px 6px 14px;background:#0D171E;color:#F1E8D7;border-bottom:2px solid #E32920;font:600 13.5px/1.25 var(--body,system-ui,sans-serif)}.fndstrip a.fsg{flex:1;min-width:0;display:flex;align-items:center;gap:10px;color:inherit;text-decoration:none}.fndstrip .fst{flex:none;font:800 italic 13px/1 var(--display,'Barlow Condensed',sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#F1E8D7;background:#E32920;border-radius:4px;padding:4px 7px 3px}.fndstrip .fsn{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.fndstrip .fss{display:none}@media (max-width:480px){.fndstrip .fsl{display:none}.fndstrip .fss{display:inline}}.fndstrip .fsj{flex:none;margin-left:auto;font:700 12px/1 var(--display,'Barlow Condensed',sans-serif);letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}.fndstrip button.fsx{flex:none;width:36px;height:36px;border:0;border-radius:50%;background:none;color:#98A6B3;font-size:20px;line-height:1;cursor:pointer}.fndstrip button.fsx:focus-visible,.fndstrip a.fsg:focus-visible{outline:2px solid #F1E8D7;outline-offset:2px}@media (max-width:420px){.fndstrip{gap:6px;padding-left:10px}.fndstrip a.fsg{gap:7px}.fndstrip .fst{font-size:12px;letter-spacing:.08em}}.fndb{display:inline-block;vertical-align:middle;margin-left:6px;font:700 11px/1 var(--display,'Barlow Condensed',sans-serif);letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;color:var(--red,#E32920);border:1px solid currentColor;border-radius:999px;padding:3px 7px 2px}.fndme{margin:8px 0 12px;font-size:14px;line-height:1.5;color:var(--mute,#8a8a8a)}.fndme b{color:var(--ink,inherit)}.fndme a,.fndme button{font:inherit;font-weight:600;color:var(--red,#E32920);background:none;border:0;padding:0;cursor:pointer;text-decoration:underline;text-underline-offset:2px}"; document.head.appendChild(st); }
  function fire(){ try { document.dispatchEvent(new CustomEvent('bs-founder', {detail: mine()})); } catch(e){} }
  /* the invite code a visitor arrived with (betsweep.co/founders/?r=abc234) */
  try { var r0 = new URLSearchParams(location.search).get('r'); if(r0 && /^[a-z0-9]{4,12}$/i.test(r0) && PATH.indexOf('/founders/') === 0) put(KR, r0.toLowerCase()); } catch(e){}
  /* this account's record, as last read: {uid, num, code, refs, line, total, t}; num is null for an account that has not joined */
  function mine(){ var A = acc(), d = jg(K); return A && A.user && d && d.uid === A.user.id ? d : null; }
  function keep(d){ var A = acc(); if(!A || !A.user || !d) return null; d.uid = A.user.id; d.t = Date.now(); put(K, JSON.stringify(d)); if(d.total != null) put(KO, JSON.stringify({n: +d.total || 0, t: Date.now()})); fire(); return d; }
  function me(){ var A = acc(); if(!A || !A.user || !A.client || !A.client.rpc) return Promise.resolve(null);
    return A.client.rpc('founder_me').then(function(r){ return r && !r.error && r.data && typeof r.data === 'object' && 'total' in r.data ? keep(r.data) : null; }, function(){ return null; }); }
  /* how many have joined; also the test of whether the list is open (no founder_count in the database -> null -> nothing is shown) */
  function count(){ var c = jg(KO); if(c && Date.now() - c.t < 6 * 36e5) return Promise.resolve(c.n);
    var A = acc(); if(!A || !A.client || !A.client.rpc) return Promise.resolve(null);
    return A.client.rpc('founder_count').then(function(r){ if(!r || r.error || typeof r.data !== 'number') return null; put(KO, JSON.stringify({n: r.data, t: Date.now()})); return r.data; }, function(){ return null; }); }
  var busy = false;
  function join(){ var A = acc(); if(!A) return Promise.resolve(null);
    if(!A.user){ put(KJ, '1'); if(A.signIn) A.signIn({from: 'founders', title: 'Join the Founding Sweepers', lead: 'Sign in and you are on the list. Enter your email and type the code we send (no password).'}); return Promise.resolve(null); }
    if(busy) return Promise.resolve(null); busy = true;
    var ref = g(KR), was = mine();
    return A.client.rpc('founder_join', {p_ref: ref || null}).then(function(r){ busy = false; put(KJ, null);
      if(!r || r.error || !r.data || r.data.num == null) return {error: (r && r.error && r.error.message) || 'Could not join'};
      if(!was || was.num == null) track('founder_join', {ref: !!ref}); put(KR, null); return keep(r.data); },
      function(){ busy = false; return {error: 'Could not join. Check your connection and try again.'}; }); }
  window.bsFounder = {mine: mine, me: me, count: count, join: join, ref: function(){ return g(KR); },
    link: function(){ var d = mine(); return d && d.code ? 'https://betsweep.co/founders/?r=' + d.code : ''; }};
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user;
    if(!u){ put(K, null); fire(); return; }
    if(g(KJ)){ join().then(function(d){ if(d && d.num != null && PATH.indexOf('/founders/') !== 0) location.href = '/founders/'; }); return; }
    var d = mine(); if(!d || Date.now() - d.t > 6 * 36e5) count().then(function(n){ if(n != null) me(); }); else fire(); });

  /* ---- the strip: Today, the Parlay Builder and slip pages, from the second page view on ---- */
  function stripOk(){ if(!(PATH === '/' || /^\/(today|legs|b)\//.test(PATH))) return false; if(!document.getElementById('sitenav')) return false;
    var x = +g(KX) || 0; if(x && Date.now() - x < REST) return false; var d = mine(); if(d && d.num != null) return false;
    var pv = 0; try { pv = +JSON.parse(g('bs_pv') || '0') || 0; } catch(e){} return pv >= 2 || g('bs_first') === 'old' || !!(acc() && acc().user); }
  function strip(){ if(document.getElementById('fndstrip') || document.getElementById('bscash') || !stripOk()) return;
    count().then(function(n){ if(n == null || document.getElementById('fndstrip') || document.getElementById('bscash') || !stripOk()) return;
      css(); var el = document.createElement('div'); el.className = 'fndstrip'; el.id = 'fndstrip';
      el.innerHTML = '<a class="fsg" href="/founders/"><span class="fst">App coming</span><span class="fsn"><span class="fsl">Get the BetSweep app first</span><span class="fss">Get the app first</span></span><span class="fsj">Join &rsaquo;</span></a><button class="fsx" type="button" aria-label="Close">&times;</button>';
      var nav = document.getElementById('sitenav'), af = nav, nx = nav.nextElementSibling; while(nx && (nx.tagName === 'SCRIPT' || /\b(sptabs|pltabs)\b/.test(nx.className))){ if(nx.tagName !== 'SCRIPT') af = nx; nx = nx.nextElementSibling; } af.parentNode.insertBefore(el, af.nextSibling);
      track('founder_strip_shown');
      el.querySelector('.fsx').addEventListener('click', function(){ put(KX, String(Date.now())); el.remove(); track('founder_strip', {a: 'close'}); });
      el.querySelector('a.fsg').addEventListener('click', function(){ track('founder_strip', {a: 'open'}); }); }); }
  setTimeout(strip, 1800);   /* after the Cashed strip has had its turn: one strip at a time */
  document.addEventListener('bs-founder', function(e){ var s = document.getElementById('fndstrip'); if(s && e.detail && e.detail.num != null) s.remove(); });

  /* ---- My BetSweep: one line under the profile ---- */
  if(PATH.indexOf('/me/') === 0) (function(){
    function paint(){ var box = document.getElementById('mep'), el = document.getElementById('fndme'), d = mine(); if(!box) return;
      count().then(function(n){ if(n == null){ if(el) el.remove(); return; } css();
        if(!el){ el = document.createElement('p'); el.id = 'fndme'; el.className = 'fndme'; box.parentNode.insertBefore(el, box.nextSibling); }
        if(d && d.num != null){ var f = +d.refs || 0;
          el.innerHTML = '<b>Founding Sweeper #' + (+d.num) + '</b> · ' + f + ' friend' + (f === 1 ? '' : 's') + ' joined · ' + (window.bsInvite && window.bsInvite.me() ? '' : '<button type="button" id="fndcp">Copy invite link</button> · ') + '<a href="/founders/">Your spot</a>';   /* 1/1/27: one invite link a person; invite.py's line has it */
          var b = document.getElementById('fndcp'); if(b) b.addEventListener('click', function(){ copy(window.bsFounder.link(), b); track('founder_share', {how: 'me'}); });
        } else el.innerHTML = 'The BetSweep app is coming. <a href="/founders/">Join the Founding Sweepers</a> to get it first.'; }); }
    document.addEventListener('bs-founder', paint); document.addEventListener('bs-invite', paint); setTimeout(paint, 1200); })();
  function copy(t, b){ var done = function(){ if(!b) return; var o = b.textContent; b.textContent = 'Copied'; setTimeout(function(){ b.textContent = o; }, 1600); };
    try { if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t).then(done, function(){}); return; } } catch(e){}
    try { var i = document.createElement('input'); i.value = t; document.body.appendChild(i); i.select(); document.execCommand('copy'); i.remove(); done(); } catch(e){} }
  window.bsFounder.copy = copy;

  /* ---- the badge: "Founder #N" after a username on Tailgate and My BetSweep ---- */
  if(/^\/(social|me)\//.test(PATH)) (function(){
    var NUM = {}, ASKED = {}, T = null, OFF = false;
    function targets(){ var out = [];
      [].forEach.call(document.querySelectorAll('b.h[data-u]'), function(b){ out.push([b, b.getAttribute('data-u')]); });
      var m = location.hash.match(/^#u=([0-9a-f-]{36})$/), A = acc(), h;
      if(PATH.indexOf('/social/') === 0 && m){ h = document.querySelector('.pn h2') || document.querySelector('#feed .pxh h2.nm'); if(h) out.push([h, m[1]]); }
      if(PATH.indexOf('/me/') === 0 && A && A.user){ h = document.querySelector('#mepx h2.nm') || document.querySelector('#mep .pn h2'); if(h) out.push([h, A.user.id]); }
      return out; }
    function draw(){ targets().forEach(function(t){ var el = t[0], n = NUM[t[1]], ins = el.tagName === 'H2' || !!(el.closest && el.closest('.t8')), at = ins ? el.querySelector('.fndb') : (el.nextElementSibling && /\bfndb\b/.test(el.nextElementSibling.className) ? el.nextElementSibling : null);
        if(!n){ if(at && at.getAttribute('data-u') !== t[1]) at.remove(); return; }
        if(at){ if(at.getAttribute('data-u') === t[1]) return; at.remove(); }
        css(); var s = document.createElement('span'); s.className = 'fndb'; s.setAttribute('data-u', t[1]); s.title = 'Joined BetSweep before the app launched'; s.textContent = 'Founder #' + n;
        if(ins) el.appendChild(s); else el.parentNode.insertBefore(s, el.nextSibling); }); }
    function scan(){ T = null; if(OFF) return; var ids = []; targets().forEach(function(t){ if(/^[0-9a-f-]{36}$/.test(t[1]) && !ASKED[t[1]] && ids.indexOf(t[1]) < 0) ids.push(t[1]); });
      draw(); if(!ids.length) return; var A = acc(); if(!A || !A.client || !A.client.rpc) return; ids = ids.slice(0, 200); ids.forEach(function(i){ ASKED[i] = 1; });
      A.client.rpc('founder_nums', {p_ids: ids}).then(function(r){ if(!r || r.error){ OFF = true; return; } (Array.isArray(r.data) ? r.data : []).forEach(function(x){ if(x && x.user_id) NUM[x.user_id] = +x.num; }); draw(); }, function(){ OFF = true; }); }
    function soon(){ if(!T) T = setTimeout(scan, 250); }
    if(window.MutationObserver) new MutationObserver(function(ms){ for(var i = 0; i < ms.length; i++){ var n = ms[i].target; if(n && n.nodeType === 1 && /\bfndb\b/.test(n.className || '')) continue; soon(); return; } }).observe(document.body, {childList: true, subtree: true});
    window.addEventListener('hashchange', soon); document.addEventListener('bs-founder', function(e){ var A = acc(); if(e.detail && e.detail.num != null && A && A.user){ NUM[A.user.id] = +e.detail.num; ASKED[A.user.id] = 1; } soon(); });
    setTimeout(scan, 900); })();
})();

(function(){ if(window.bsSaid) return; var K = 'bs_said', MS = 3200, TEXT = {"saved": "Bet saved", "posted": "Bet posted to Tailgate"}, timer = null;
  function style(){ if(document.getElementById('bssaidcss')) return; var s = document.createElement('style'); s.id = 'bssaidcss'; s.textContent = ".bssaid{position:fixed;left:50%;top:calc(env(safe-area-inset-top,0px) + 62px);transform:translateX(-50%);z-index:2147483000;display:flex;align-items:center;gap:8px;max-width:90vw;padding:10px 16px 10px 12px;border-radius:999px;background:#141a24;color:#fff;border:1px solid rgba(255,255,255,.16);box-shadow:0 10px 28px rgba(0,0,0,.35);font:700 14.5px/1.25 'IBM Plex Sans',system-ui,sans-serif;white-space:nowrap;pointer-events:none;animation:bssaidin .22s ease-out}.bssaid i{flex:none;width:20px;height:20px;border-radius:50%;background:#1f9d57;display:grid;place-items:center}.bssaid i svg{width:12px;height:12px;display:block}@keyframes bssaidin{from{opacity:0;transform:translate(-50%,-10px)}to{opacity:1;transform:translate(-50%,0)}}@media (prefers-reduced-motion:reduce){.bssaid{animation:none}}"; document.head.appendChild(s); }
  function show(text, ms){ style(); var old = document.querySelector('.bssaid'); if(old) old.remove(); clearTimeout(timer);
    var el = document.createElement('div'); el.className = 'bssaid'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
    el.innerHTML = '<i aria-hidden="true"><svg viewBox="0 0 12 12" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6.4l2.3 2.3 4.7-5.2"/></svg></i><span></span>';
    el.querySelector('span').textContent = text; document.body.appendChild(el);
    timer = setTimeout(function(){ el.remove(); try { sessionStorage.removeItem(K); } catch(e){} }, ms); }
  window.bsSaid = function(kind, opt){ var text = (opt && opt.t) || TEXT[kind]; if(!text) return;
    try { sessionStorage.setItem(K, JSON.stringify({t: text, u: Date.now() + MS})); } catch(e){}
    show(text, MS); };
  document.addEventListener('bs-said', function(e){ var d = e.detail || {}; window.bsSaid(d.k, d); });
  /* the page moved on while the pill was up (a post opens Tailgate, My BetSweep reloads): show the rest of it here */
  try { var p = JSON.parse(sessionStorage.getItem(K) || 'null'); if(p && p.t && +p.u > Date.now() - 1500){ show(String(p.t).slice(0, 60), Math.max(1800, +p.u - Date.now())); } else if(p) sessionStorage.removeItem(K); } catch(e){}
})();

(function(){ if(window.bsTails) return; var N = {}, asked = {}, BOOK = /^(https?:\/\/[^\/]*(fanduel|draftkings|hardrock)\.|hardrock:\/\/)/i, CODE = /^\/b\/(w\d{1,2}-\d{1,3})\/?/;
  function off(){ try { return localStorage.getItem('bs_noan') === '1' || navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true; } catch(e){ return true; } }
  function dev(){ try { var k = 'bs_tdev', v = localStorage.getItem(k); if(!/^[a-z0-9]{10,40}$/.test(v || '')){ var a = new Uint32Array(4); crypto.getRandomValues(a); v = [].map.call(a, function(x){ return ('000000' + x.toString(36)).slice(-7); }).join(''); localStorage.setItem(k, v); } return v; } catch(e){ return null; } }
  function linked(box){ var l = box && box.querySelector('a[href^="/b/w"]'), m = l && CODE.exec(l.getAttribute('href')); return m ? m[1] : null; }
  function code(el){ var x, m; if(!el || !el.closest) return null;
    if((x = el.closest('article.post[data-id]'))) return 'p' + x.getAttribute('data-id');
    if((x = el.closest('.hcard[id]'))) return 'w' + x.id.slice(1);
    if((x = el.closest('.bsreel .rl-c'))){ var id = x.getAttribute('data-id') || ''; if((m = /^tg(\d+)$/.exec(id))) return 'p' + m[1]; if((m = /^hs-(\d+-\d+)$/.exec(id))) return 'w' + m[1]; return linked(document.getElementById(id)); }
    if((x = el.closest('article.promo, article.pbtail'))) return linked(x);
    if(el.closest('#bsdr, .bsdrov, #bslip, header, nav')) return null;   /* the reader's own betslip lies over the page: not this slip */
    if((m = CODE.exec(location.pathname))) return m[1];
    if(location.pathname === '/b/' && (m = /[?&]p=(\d+)/.exec(location.search))) return 'p' + m[1];
    return null; }
  function rpc(fn, args){ var A = window.bsAccount, C = window.__BS_ACCOUNT || {}; if(A && A.client && A.client.rpc) return Promise.resolve(A.client.rpc(fn, args)).then(function(r){ return r && !r.error ? r.data || [] : null; });
    if(!C.url) return Promise.resolve(null);
    return fetch(C.url + '/rest/v1/rpc/' + fn, {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', apikey: C.key, Authorization: 'Bearer ' + C.key}, body: JSON.stringify(args)}).then(function(r){ return r.ok ? r.text().then(function(t){ return t ? JSON.parse(t) : []; }) : null; }); }
  function css(){ if(document.getElementById('tctcss')) return; var s = document.createElement('style'); s.id = 'tctcss'; s.textContent = ".tct{display:inline-flex;vertical-align:-2px;align-items:center;gap:5px;font-family:var(--body,inherit);font-weight:600;font-size:12.5px;line-height:1.2;letter-spacing:0;text-transform:none;color:var(--mute);white-space:nowrap}.tct b{font-weight:800;color:var(--ink);font-variant-numeric:tabular-nums}.tct svg{width:14px;height:14px;flex:none;color:var(--good)}.rl-sw .tct,.rl-sw .tct b{color:#fff}.rl-sw .tct svg{color:#7fd6a4}article.promo[data-res=L] .tct,article.promo[data-live=L] .tct,article.promo.busted .tct,.hst.busted+.tctw{display:none}.hfoot .tctw{margin:0 auto 0 8px}.hfoot.tctl{flex-wrap:wrap}.hfoot.tctl .tctw:not(:empty){order:-1;flex:0 0 100%;margin:0 0 2px}"; document.head.appendChild(s); }
  function html(c, mine){ var n = N[c]; return !n || (n < 3 && !mine) ? '' : '<span class="tct"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><circle cx="6" cy="5" r="2.8"/><path d="M1 13.5c0-2.9 2.2-4.7 5-4.7s5 1.8 5 4.7z"/><circle cx="11.7" cy="5.8" r="2.1"/><path d="M12 13.5h3c0-2.4-1.3-4.1-3.6-4.2.5 1 .7 2.3.6 4.2z"/></svg><span><b>' + n + '</b> tailed ' + (mine ? 'you' : 'this') + '</span></span>'; }
  /* the cards the build wrote: a line of their own to fill. The strip and the feed draw theirs themselves */
  function paint(){ css(); [].forEach.call(document.querySelectorAll('article.promo, .hcard[id]'), function(c){ var h = html(code(c)), at = c.querySelector(c.matches('.hcard') ? '.hfoot .hst' : '.meta'), o = c.querySelector('.tctw'); if(!at) return;
      if(!o){ if(!h) return; o = document.createElement('span'); o.className = 'tctw'; if(c.matches('.hcard')){ at.insertAdjacentElement('afterend', o); var w = (at.getAttribute('data-pre') || '').length > 12; at.parentNode.classList.toggle('tctl', w); } else { at.appendChild(document.createTextNode(' ')); at.appendChild(o); } }
      if(o.__h !== h){ o.__h = h; o.innerHTML = h && !c.matches('.hcard') ? '\u00b7 ' + h : h; } }); }
  function seen(){ var s = {}; [].forEach.call(document.querySelectorAll('article.promo:not([data-arch]), .hcard[id], .bsreel .rl-c[data-id], article.post[data-id]'), function(e){ var c = code(e); if(c) s[c] = 1; }); return Object.keys(s); }
  function load(list){ list = (list || seen()).slice(0, 300); list.forEach(function(c){ asked[c] = 1; }); if(!list.length) return Promise.resolve();
    return rpc('slip_tail_counts', {p_codes: list}).then(function(r){ if(!Array.isArray(r)) return; list.forEach(function(c){ delete N[c]; }); r.forEach(function(x){ N[x.code] = +x.n || 0; }); paint(); document.dispatchEvent(new CustomEvent('bs-tails')); }, function(){}); }
  function more(){ var l = seen().filter(function(c){ return !asked[c]; }); if(l.length) load(l); }
  function tap(e){ if(e.type === 'auxclick' && e.button !== 1) return; var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a || !BOOK.test(a.getAttribute('href') || '') || a.getAttribute('aria-disabled') === 'true') return; var c = code(a), d = c && !off() && dev(); if(!d) return;
    rpc('slip_tail', {p_code: c, p_dev: d}).then(function(){ setTimeout(function(){ load([c]); }, 400); }, function(){}); }
  window.bsTails = {code: code, html: html, load: load, more: more};
  document.addEventListener('click', tap, true); document.addEventListener('auxclick', tap, true);
  /* signed in: a poster's own count comes with the account, so ask again */
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; if(u && window.bsTails.u !== u.id){ window.bsTails.u = u.id; load(); } });
  function go(){ css(); setTimeout(load, 600); setTimeout(more, 3500); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();

(function(){
  var K = 'bs_tok', KP = 'bs_tokp', KS = 'bs_skin', KQ = 'bs_tokq', KG = 'bs_gb', KO = 'bs_tokpop', QS = null, PATH = location.pathname, ME = null, CARD, CP = null, LV = [[0, "Rookie"], [500, "Starter"], [2000, "All-Star"], [6000, "MVP"], [15000, "Hall of Famer"]], TR = {"right10":["Warmed up","bronze","10"],"sweep":["Clean card","silver","5/5"],"right50":["Sharp eye","silver","50"],"dogs":["Upset caller","silver","DOG"],"brain":["Film junkie","silver","IQ"],"right250":["Oracle","gold","250"],"cash":["First cash","bronze","1ST"],"rider1":["First ride","bronze","+1"],"crew5":["Good company","silver","x5"],"big":["Four figures","silver","+1K"],"rider10":["Party bus","gold","x10"],"week":["Full week","bronze","7D"],"sports5":["All-around","bronze","ALL"],"bowl":["Big game","silver","SB"],"madness":["Bracket busy","silver","MM"],"month":["Everyday player","gold","30D"]}, FR = {"f-chrome":1,"f-turf":1,"f-court":1,"f-ice":1,"f-ember":1,"f-violet":1,"f-gold":1,"f-legend":1}, COIN = "<svg class=\"tkc\" viewBox=\"0 0 24 24\" width=\"1em\" height=\"1em\" aria-hidden=\"true\"><circle cx=\"12\" cy=\"12\" r=\"11\" fill=\"#B9852B\"/><circle cx=\"12\" cy=\"12\" r=\"9\" fill=\"#E6B94F\"/><path d=\"M7 15.5c3.5.4 6.6-1.500 8.300-5.500M15.900 13l-.3-3.600-3.200 1.500\" fill=\"none\" stroke=\"#5b3d0c\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
  function g(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function put(k, v){ try { if(v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch(e){} }
  function jg(k){ try { return JSON.parse(g(k) || 'null'); } catch(e){ return null; } }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function acc(){ return window.bsAccount || null; }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function css(){ if(document.getElementById('tkcss')) return; var s = document.createElement('style'); s.id = 'tkcss'; s.textContent = ".f-chrome{box-shadow:0 0 0 2px #f4f6f8,0 0 0 4px #8d99a5!important}.f-turf{box-shadow:0 0 0 2px #c9f2c4,0 0 0 4px #2c8a3c!important}.f-court{box-shadow:0 0 0 2px #f6c98d,0 0 0 4px #b5651d!important}.f-ice{box-shadow:0 0 0 2px #e9fbff,0 0 0 4px #4fb6de!important}.f-ember{box-shadow:0 0 0 2px #ffd27a,0 0 0 4px #e4572e!important}.f-violet{box-shadow:0 0 0 2px #e2cbff,0 0 0 4px #8a4be0!important}.f-gold{box-shadow:0 0 0 2px #fff0b0,0 0 0 4px #d4a017!important}.f-legend{box-shadow:0 0 0 2px #fff6d8,0 0 0 4px #d7332a!important}.tkc{vertical-align:-.14em;flex:none}.tkm{--a:#c98b5a;--b:#7a4a24;display:inline-grid;place-items:center;flex:none;width:40px;height:40px;border-radius:50%;background:radial-gradient(circle at 35% 28%,#fff8 0,#fff0 45%),var(--a);border:3px solid var(--b);box-sizing:border-box;color:#1d1206;font:800 12px/1 var(--display,sans-serif);letter-spacing:0;font-style:normal}.tkm.silver{--a:#cfd6dd;--b:#75818d;color:#14191e}.tkm.gold{--a:#f0c553;--b:#96690f;color:#2a1c02}.tkm.no{background:none;border:2px dashed color-mix(in srgb,var(--mute) 60%,transparent);color:var(--mute)}.tklv{display:inline-block;vertical-align:middle;margin-left:6px;font:700 11px/1 var(--display,sans-serif);letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;color:var(--mute);border:1px solid var(--line);border-radius:999px;padding:3px 7px 2px}.tkpr{grid-column:1/-1;display:flex;gap:14px;align-items:flex-end;width:100%;flex-basis:100%;margin:12px 0 2px}.tkpr .bd{flex:none;width:112px;border-radius:12px;overflow:hidden;background:var(--chalk);line-height:0}.tkpr .bd svg{width:100%;height:auto;display:block}.tkpr .tx{min-width:0;flex:1}.tkpr .tx b{display:block;font:italic 800 19px/1.15 var(--brand,sans-serif);margin-bottom:8px;color:var(--ink)}.tkpr .md,.tkme .md{display:flex;flex-wrap:wrap;gap:6px}.tksl{display:flex;align-items:center;gap:8px;min-height:36px;margin:8px 0 0;font-size:13.5px;line-height:1.35;color:var(--mute)}.tksl b{color:var(--ink);font-weight:600}.tksl button{min-height:36px;padding:0 13px;border:1px solid var(--line);border-radius:18px;background:none;color:var(--ink);font:600 13px/1 var(--display,sans-serif);letter-spacing:.06em;text-transform:uppercase;cursor:pointer}.tkplb .tkc{margin-right:6px;vertical-align:-2px}.tkpl{flex-wrap:wrap;flex:1 1 100%;box-sizing:border-box;width:100%;margin:6px 0 2px}.tkpl[hidden]{display:none}.tkpl .c{display:flex;gap:6px;flex:1;min-width:0}.tkpl .c button{flex:1;min-width:0;min-height:48px;padding:4px 2px;line-height:1.25;font-size:15px}.tkpl .c button small{display:block;font:400 11px/1.2 var(--body,sans-serif);letter-spacing:0;text-transform:none;color:var(--mute)}.tkpl>small{flex-basis:100%;font-size:12.5px;line-height:1.4}.tkpl button:disabled{opacity:.45;cursor:default}.tkpl a{color:var(--ink);font-weight:600;text-decoration:underline}.tkst{display:flex;align-items:center;gap:12px;min-height:64px;margin:14px 16px 0;padding:10px 14px;box-sizing:border-box;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--ink);text-decoration:none}.tkst .tkc{font-size:30px}.tkst span{flex:1;min-width:0}.tkst b{display:block;font:italic 800 18px/1.15 var(--brand,sans-serif)}.tkst small{display:block;margin-top:3px;font-size:13px;line-height:1.3;color:var(--mute)}.tkst em{flex:none;font:700 14px/1 var(--display,sans-serif);letter-spacing:.06em;text-transform:uppercase;font-style:normal;color:#fff;background:var(--red);border-radius:18px;padding:11px 15px 10px}.tkme{margin:12px 0 4px;padding:14px;border:1px solid var(--line);border-radius:14px;background:var(--card)}.tkme .r{display:flex;align-items:center;gap:10px}.tkme .n{font:700 34px/1 var(--display,sans-serif);display:flex;align-items:center;gap:7px}.tkme .n .tkc{font-size:26px}.tkme .l{margin-left:auto;text-align:right;font-size:13px;line-height:1.35;color:var(--mute)}.tkme .l b{display:block;font:italic 800 18px/1.1 var(--brand,sans-serif);color:var(--ink)}.tkbar{display:block;height:7px;margin:11px 0 12px;border-radius:4px;background:var(--chalk);overflow:hidden}.tkbar u{display:block;height:100%;border-radius:4px;background:#E6B94F}.tkh{border:1px solid var(--line);border-radius:14px;background:var(--card);padding:13px 14px;color:var(--ink)}.tkh.up{border-color:var(--red)}.tkh.w{border-color:var(--good)}.tkh .who{display:flex;align-items:center;gap:8px;font-size:13.5px;line-height:1.3;color:var(--mute);min-width:0}.tkh .who span{min-width:0;overflow-wrap:anywhere}.tkh .who b{color:var(--ink);font-weight:600}.tkh .who em{margin-left:auto;flex:none;font:700 12px/1 var(--display,sans-serif);letter-spacing:.08em;text-transform:uppercase;font-style:normal;color:#1d1206;background:#E6B94F;border-radius:5px;padding:5px 7px 4px}.tkh .q{margin:9px 0 7px;font:italic 800 19px/1.22 var(--brand,sans-serif);overflow-wrap:anywhere}.tkh .m{display:flex;justify-content:space-between;gap:10px;font-size:13px;line-height:1.35;color:var(--mute)}.tkh .m span:last-child{text-align:right}.tkh .a{display:flex;gap:8px;margin-top:11px}.tkh .a button{flex:1;min-height:44px;padding:0 10px;border:1px solid var(--line);border-radius:10px;background:none;color:var(--ink);font:700 15px/1.1 var(--display,sans-serif);letter-spacing:.04em;text-transform:uppercase;cursor:pointer}.tkh .a button.k{background:var(--red);border-color:var(--red);color:#fff}.tkh .a button:disabled{opacity:.6;cursor:default}.tkh .s{margin:9px 0 0;font-size:14px;line-height:1.4;color:var(--ink)}.tkh .s.g{color:var(--good);font-weight:600}.tkh .s:empty{display:none}.tkgb{display:flex;align-items:center;gap:10px;box-sizing:border-box;width:calc(100% - 24px);max-width:656px;min-height:44px;margin:8px auto 0;padding:0 14px;border:1px solid var(--line);border-radius:22px;background:var(--card);color:var(--mute);text-decoration:none;font-size:13.5px;line-height:1.2;white-space:nowrap;overflow:hidden}.tkgb .tkc{flex:none;font-size:18px}.tkgb b{flex:none;color:var(--ink);font-size:15.5px;font-weight:700}.tkgb span{flex:none}.tkgb .s{color:var(--ink)}.tkgb em{margin-left:auto;flex:none;padding-left:4px;font-style:normal;font-weight:600;color:var(--ink)}@media (max-width:419px){.tkgb{gap:7px;padding:0 12px;font-size:12.5px}}@media (max-width:374px){.tkgb .s{display:none}}.tkpop{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(var(--bs-tabs,0px) + 16px);z-index:66;display:flex;align-items:center;gap:8px;box-sizing:border-box;max-width:calc(100vw - 32px);min-height:44px;padding:8px 16px;border-radius:999px;background:var(--ink);color:var(--bg);text-decoration:none;font-size:14.5px;font-weight:700;line-height:1.25;box-shadow:0 6px 24px #0006}.tkpop .tkc{flex:none;font-size:18px}.tkpop span{overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}@media (prefers-reduced-motion:no-preference){.tkpop{animation:tkpop .25s ease-out}}@keyframes tkpop{from{opacity:0;transform:translate(-50%,10px)}}.tkme .b{display:flex;gap:8px;margin-top:12px}.tkme .b a{flex:1;display:grid;place-items:center;min-height:44px;border:1px solid var(--line);border-radius:10px;color:var(--ink);text-decoration:none;font:700 14px/1 var(--display,sans-serif);letter-spacing:.05em;text-transform:uppercase}.tkme .b a.k{background:var(--red);border-color:var(--red);color:#fff}"; document.head.appendChild(s); }
  function fire(){ bar(); document.dispatchEvent(new CustomEvent('bs-tokens', {detail: ME})); }
  /* ---- step 1 of the bigger game (owner 1/1/27; sql/tokens_v4_quests.sql): the day's and week's quests, one thin bar under the header on every
     page (balance, level, streak, quests; off with the switch on Play, bs_nogb), and a pop when tokens land. Before the SQL is run token_quests
     does not answer: the bar shows without the quests and nothing else changes ---- */
  function ctDay(){ try { return new Date().toLocaleDateString('en-CA', {timeZone: 'America/Chicago'}); } catch(e){ return ''; } }
  function qs(){ if(!QS){ QS = jg(KQ); } return QS && ME && QS.uid === ME.uid && QS.day === ctDay() ? QS : null; }
  function quests(){ var A = acc(); if(!A || !A.user) return Promise.resolve(null); var u = A.user.id;
    return rpc('token_quests').then(function(r){ if(r.error || !r.data || !Array.isArray(r.data.quests)){ QS = null; put(KQ, null); bar(); return null; }
      QS = r.data; QS.uid = u; put(KQ, JSON.stringify(QS)); bar(); document.dispatchEvent(new CustomEvent('bs-quests', {detail: QS})); if(QS.paid) load(1); return QS; }); }
  function bar(){ var el = document.getElementById('tkgb'), nav = document.getElementById('sitenav'); if(!ME || !nav || g(KG) !== '1' || PATH.indexOf('/tokens/') === 0){ if(el) el.remove(); return; }
    css(); if(!el){ el = document.createElement('a'); el.id = 'tkgb'; el.className = 'tkgb'; el.href = '/tokens/'; el.addEventListener('click', function(){ track('token_bar'); }); nav.insertAdjacentElement('afterend', el); }
    var L = level(ME.earned), q = qs(), d = q ? q.quests.filter(function(x){ return x.per === 'day'; }) : [], n = d.filter(function(x){ return x.done; }).length, bal = (+ME.balance).toLocaleString();
    var h = COIN + '<b>' + bal + '</b><span>' + L.name + '</span>' + (ME.streak > 1 ? '<span class="s">' + ME.streak + '-day streak</span>' : '') + '<em>' + (d.length ? (n === d.length ? 'Quests done' : n + ' of ' + d.length + ' quests') : 'Play') + '</em>';
    if(el._h !== h){ el._h = h; el.innerHTML = h; el.setAttribute('aria-label', bal + ' tokens, ' + L.name + (d.length ? ', ' + n + ' of ' + d.length + ' quests done today' : '') + '. Open Play'); } }
  function pop(d){ if(g(KG) !== '1') return; var log = (d && d.log) || [], top = log[0] && log[0].at, was = (g(KO) || '').split('|'); if(!top || !d.uid) return; put(KO, d.uid + '|' + top); if(was[0] !== d.uid || !(top > was[1])) return;
    var n = log.filter(function(x){ return x.at > was[1] && x.n > 0 && x.k !== 'welcome' && x.k !== 'back'; }); if(!n.length) return; var sum = n.reduce(function(a, x){ return a + x.n; }, 0), old = document.getElementById('tkpop'); if(old) old.remove();
    css(); var el = document.createElement('a'); el.id = 'tkpop'; el.className = 'tkpop'; el.href = '/tokens/'; el.setAttribute('role', 'status'); el.innerHTML = COIN + '<span>+' + sum.toLocaleString() + (n.length === 1 && n[0].t ? ' \u00b7 ' + esc(n[0].t) : ' tokens \u00b7 ' + n.length + ' things landed') + '</span>';
    document.body.appendChild(el); track('token_pop', {n: sum}); setTimeout(function(){ if(el.parentNode) el.remove(); }, 5200); }
  /* the theme worn: the head script puts its sheet on the next page; this one puts it on now. skin(key, true) only tries it on */
  function skin(k, trying){ k = /^(midnight|forest|sunset|steel)$/.test(k || '') ? k : null; var el = document.getElementById('bsskin'); if(!trying) put(KS, k);
    if(!k){ if(el) el.remove(); return; } var u = '/s/skins/' + k + '.css'; if(el && el.getAttribute('href') === u) return;
    var n = document.createElement('link'); n.rel = 'stylesheet'; n.href = u; n.id = 'bsskin'; if(el) el.remove(); document.head.appendChild(n); }
  function keep(d){ var A = acc(); if(!d || !A || !A.user) return null; d.uid = A.user.id; d.t = Date.now(); ME = d; put(K, JSON.stringify(d)); skin((d.wear || {}).theme); fire(); pop(d); return d; }
  function rpc(n, a){ var A = acc(); if(!A || !A.client || !A.client.rpc) return Promise.resolve({error: {message: 'Not connected'}});
    return A.client.rpc(n, a || {}).then(function(r){ return r || {error: {message: 'No answer'}}; }, function(){ return {error: {message: 'Check your connection and try again.'}}; }); }
  var LOADING = null;
  function load(paid){ var A = acc(); if(!A || !A.user) return Promise.resolve(null); if(LOADING) return LOADING;
    LOADING = rpc('token_me').then(function(r){ LOADING = null; var d = r.error || !r.data || r.data.balance == null ? null : keep(r.data); if(d && paid !== 1) quests(); return d; }); return LOADING; }
  /* the day's games; null while the database has none of this (the SQL not run): then nothing is drawn anywhere */
  function card(again){ if(CP && !again) return CP; var A = acc(); if(!A || !A.client || !A.client.from) return Promise.resolve(null);
    var d = new Date(Date.now() - 36 * 36e5).toISOString().slice(0, 10);
    CP = A.client.from('token_games').select('id,kind,day,sort,sport,game,q,a,a2,b,b2,lock_at,result,note').gte('day', d).order('day').order('sort').then(function(r){ return CARD = r && !r.error && Array.isArray(r.data) ? r.data : null; }, function(){ return CARD = null; }); return CP; }
  function held(){ return jg(KP) || {}; }
  function pick(id, v, x){ var A = acc(); if(!A || !A.user){ var h = held(); h[id] = v; put(KP, JSON.stringify(h)); return Promise.resolve({held: true}); }
    track('token_pick', x || {}); return rpc('token_pick', {p_game: id, p_pick: v}).then(function(r){ if(!r.error && ME){ ME.picks = ME.picks || {}; ME.picks[id] = v; if(r.data && r.data.streak != null) ME.streak = r.data.streak; put(K, JSON.stringify(ME)); quests(); } return r; }); }
  function sendHeld(){ var h = held(), ids = Object.keys(h); put(KP, null); return Promise.all(ids.slice(0, 20).map(function(i){ return pick(i, h[i], {kind: 'held'}); })); }
  function level(n){ var i = 0; LV.forEach(function(l, k){ if(n >= l[0]) i = k; }); var nx = LV[i + 1]; return {i: i, name: LV[i][1], next: nx ? nx[1] : null, left: nx ? nx[0] - n : 0, pct: nx ? Math.max(3, Math.round(100 * (n - LV[i][0]) / (nx[0] - LV[i][0]))) : 100}; }
  function medal(k, no){ var t = TR[k]; return t ? '<i class="tkm ' + (no ? 'no' : t[1]) + '" title="' + esc(t[0]) + (no ? '' : ', earned') + '"><span aria-hidden="true">' + esc(t[2]) + '</span><span class="sr" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">' + esc(t[0]) + '</span></i>' : ''; }
  var ART = null;
  function art(){ if(window.bsScraps) return Promise.resolve(window.bsScraps); return ART || (ART = new Promise(function(ok){ var s = document.createElement('script'); s.src = '/s/tokart.js'; s.onload = function(){ ok(window.bsScraps); }; s.onerror = function(){ ok(null); }; document.head.appendChild(s); })); }
  function faceOf(w, emoji){ var m = /^sc-([a-z]{2,5})$/.exec(emoji || ''); return (w && w.face) || (m ? m[1] : 'lock'); }

  /* ---- handshake bets (sql/tokens_v2_handshakes.sql). bsTokens.shake: list(before, n, openOnly) -> rows or null while the SQL is not run; card(row) -> the
     card's HTML, its buttons wired here wherever it is drawn; after a tap 'bs-shake' fires with the changed row, and the card redraws itself. ---- */
  var SH = (function(){
    var TWO = {};
    function uid(){ var A = acc(); return A && A.user ? A.user.id : ''; }
    function at(x){ return x ? '@' + x.h : ''; }
    function when(t){ return new Date(t).toLocaleString([], {weekday: 'short', hour: 'numeric', minute: '2-digit'}) + '\u200c'; }
    function name(x){ return x ? '<b>' + esc(x.u === uid() ? 'You' : at(x)) + '</b>' : ''; }
    function inner(r, msg){ var u = uid(), mine = !!u && r.by && r.by.u === u, took = !!u && r.taker && r.taker.u === u, me2 = mine || took, over = Date.parse(r.lock_at) <= Date.now(), won = r.winner && r.winner === u, h = '', b = '', s = '', good = false;
      var head = r.state === 'on' || r.state === 'won' ? name(r.by) + ' v ' + name(r.taker) : name(r.by) + (r.to ? ' to ' + name(r.to) : '');
      var side = took ? r.other : r.claim, left = r.n + ' tokens each, winner gets ' + 2 * r.n, right = r.state === 'won' ? 'Settled' : r.state === 'back' ? 'Returned' : over ? 'Game on' : (r.state === 'open' ? 'Closes ' : 'Starts ') + when(r.lock_at);
      if(r.state === 'open' && !over){ if(mine) b = '<button type="button" data-sh="off">Take it down</button>'; else if(r.to && r.to.u === u) b = '<button type="button" class="k" data-sh="take">Shake on it</button><button type="button" data-sh="off">No thanks</button>'; else b = '<button type="button" class="k" data-sh="take">I\u2019ll take the other side</button>'; if(!mine) s = 'You would have: ' + r.other + '.'; else s = r.to ? 'Waiting on ' + at(r.to) + '.' : ''; }
      else if(r.state === 'open') s = 'Nobody took it. The tokens go back.';
      else if(r.state === 'on'){ if(me2 && !over){ var asked = r.off_by, byMe = asked === u; b = byMe ? '' : '<button type="button" data-sh="off">' + (asked ? 'Agree to call it off' : 'Ask to call it off') + '</button>'; s = byMe ? 'You asked to call it off. It stands unless they agree.' : asked ? at(mine ? r.taker : r.by) + ' wants to call it off.' : ''; } else if(!me2) s = at(r.taker) + ' has: ' + r.other + '.'; }
      else if(r.state === 'won'){ var w = r.winner === r.by.u ? r.by : r.taker; good = won; s = me2 ? (won ? 'You won ' + r.n + ' tokens.' : at(w) + ' won this one.') : at(w) + ' won ' + r.n + ' tokens.'; }
      else if(r.state === 'back') s = (r.note || 'It does not count') + '. ' + (me2 ? 'Your ' + r.n + ' tokens came back.' : 'Tokens went back.');
      if(TWO[r.id] && r.state === 'open' && !over && !mine){ b = '<button type="button" class="k" data-sh="go">Put up ' + r.n + ' tokens</button><button type="button" data-sh="no">Not now</button>'; s = 'You are taking: ' + r.other + '. ' + r.n + ' of your tokens are set aside until it settles.'; }
      return '<div class="who"><span>' + head + ' \u00b7 ' + esc(r.game) + '</span><em>Handshake</em></div><p class="q">' + (me2 && (r.state === 'on' || r.state === 'won') ? 'You have: ' : '') + esc(side) + '</p><div class="m"><span>' + esc(left) + '</span><span>' + esc(right) + '</span></div><p class="s' + (good ? ' g' : '') + '" role="status">' + esc(msg || s) + '</p>' + (b ? '<div class="a">' + b + '</div>' : ''); }
    function cls(r){ return 'tkh' + (r.state === 'open' && Date.parse(r.lock_at) > Date.now() ? ' up' : r.state === 'won' && r.winner === uid() && uid() ? ' w' : ''); }
    var ROWS = {};
    function cardOf(r, msg){ css(); ROWS[r.id] = r; return '<div class="' + cls(r) + '" data-shk="' + (+r.id) + '">' + inner(r, msg) + '</div>'; }
    function redraw(r, msg){ ROWS[r.id] = r; [].forEach.call(document.querySelectorAll('[data-shk="' + (+r.id) + '"]'), function(e){ e.className = cls(r); e.innerHTML = inner(r, msg); }); }
    function call(fn, a){ return rpc(fn, a).then(function(x){ return x.error ? {error: x.error.message || 'That did not go through. Try again.'} : {row: x.data}; }); }
    document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('[data-sh]'), c = b && b.closest('[data-shk]'), r = c && ROWS[+c.getAttribute('data-shk')], w = b && b.getAttribute('data-sh'); if(!r) return; e.preventDefault(); e.stopPropagation(); var A = acc();
      if(!uid()){ if(A && A.signIn) A.signIn({from: 'handshake', title: 'Shake on it', lead: 'Sign in to take this handshake. Enter your email and type the code we send (no password).'}); return; }
      if(w === 'take' || w === 'no'){ TWO[r.id] = w === 'take'; redraw(r); return; }
      [].forEach.call(c.querySelectorAll('button'), function(x){ x.disabled = true; });
      call(w === 'go' ? 'shake_take' : 'shake_off', {p_id: r.id}).then(function(x){ delete TWO[r.id]; if(x.error){ redraw(r, x.error); return; } track('token_shake', {what: w === 'go' ? 'take' : 'off', n: r.n}); redraw(x.row); document.dispatchEvent(new CustomEvent('bs-shake', {detail: x.row})); load(); }); });
    return {card: cardOf, list: function(before, n, open){ return rpc('shake_list', {p_before: before || null, p_n: n || 20, p_open: !!open}).then(function(r){ return r.error || !Array.isArray(r.data) ? null : r.data; }); },
      mine: function(){ return uid() ? rpc('shake_me').then(function(r){ return r.error ? null : r.data; }) : Promise.resolve(null); },
      find: function(q, g){ return rpc('shake_find', {p_q: q || null, p_gid: g || null}).then(function(r){ return r.error ? null : r.data; }); },
      offer: function(c, s, n, to){ return call('shake_offer', {p_claim: c, p_side: s, p_n: n, p_to: to || null}).then(function(x){ if(!x.error){ track('token_shake', {what: 'offer', n: n, friend: !!to}); document.dispatchEvent(new CustomEvent('bs-shake', {detail: x.row})); load(); } return x; }); }}; })();
  /* ---- step 2 of the bigger game: tokens on a slip (sql/tokens_v5_action.sql). PL stays null until the database answers, and then nothing is drawn ---- */
  var PL = null, PLP = null;
  function plKeep(r){ if(!r.error && r.data && Array.isArray(r.data.rows)){ PL = r.data; PLP = Promise.resolve(PL); load(1); document.dispatchEvent(new CustomEvent('bs-plays', {detail: PL})); } return r; }
  function plays(again){ var A = acc(); if(!A || !A.user) return Promise.resolve(null); if(PLP && !again) return PLP;
    PLP = rpc('token_plays_me').then(function(r){ PL = r.error || !r.data || !Array.isArray(r.data.rows) ? null : r.data; document.dispatchEvent(new CustomEvent('bs-plays', {detail: PL})); return PL; }); return PLP; }
  function playOff(id){ return rpc('token_play_off', {p_id: id}).then(plKeep); }
  function playLine(p){ return p.state === 'won' ? 'Won ' + (p.pay - p.n) + ' tokens' : p.state === 'lost' ? 'Lost ' + p.n + ' tokens' : p.state === 'back' ? p.n + ' tokens back' : p.n + ' tokens on it' + (p.dec ? ' \u00b7 wins ' + Math.min(500, Math.max(1, Math.round(p.n * (Math.min(+p.dec, 21) - 1)))) + ' more if it cashes' : ' \u00b7 priced within the half hour'); }
  /* the one place tokens are played (owner 1/1/27 9:21 PM: "I think we should just do this from the betslip. I don't want tokens all over the
     place"; "Gotta be super easy"): one button beside Post to Tailgate in the betslip. A tap opens four amounts, each saying what it wins; a
     tap on one puts the tokens on. social.py's bsPostRow packs the slip as a post would carry it. The sheet that opens on other pages
     (slipdrawer.py) gets a link to the Parlay Builder, which can pack every sport. Nothing is drawn signed out or before the SQL is run. */
  (function(){ var ON = false, MSG = '', DONE = 0, ASK = 0, T = null;
    function row(){ return window.bsPostRow ? window.bsPostRow() : {go: '/build/#do=tokens'}; }
    function draw(){ var d = document.getElementById('tkplp'); if(!d || !PL) return; d.hidden = !ON; if(!ON) return;
      if(DONE){ d.innerHTML = COIN + '<span><b>' + DONE + ' tokens are on this slip.</b> It is priced within the half hour and settles after its last game. <a href="/tokens/#slips">See it on Play</a></span>'; return; }
      var r = row(), room = Math.min(PL.free, 100 - PL.today), why = MSG || r.err || (PL.free < 5 ? 'Earn some tokens first. The welcome tokens can\u2019t be played.' : 100 - PL.today < 5 ? 'You have hit today\u2019s 100 token limit.' : '');
      d.innerHTML = COIN + '<span class="c">' + [5, 10, 25, 50].map(function(n){ return '<button type="button" data-tkn="' + n + '"' + (n > room || r.err ? ' disabled' : '') + '>' + n + (r.dec ? '<small>wins ' + Math.min(500, Math.max(1, Math.round(n * (Math.min(r.dec, 21) - 1)))) + '</small>' : '') + '</button>'; }).join('') + '</span><small role="status">' + esc(why || 'Tap an amount. If the slip cashes you win more tokens at its real price. If it loses they are gone. No real bet needed.') + '</small>'; }
    function place(){ T = null; var A = acc(); if(!A || !A.user) return; var p = document.getElementById('postsl'), l = document.querySelector('a.bsdrpost');
      if((p || l) && !PL){ if(!ASK){ ASK = 1; plays().then(function(d){ if(d) place(); }); } return; }
      if(p && !document.getElementById('tkplb')){ css(); var b = document.createElement('button'); b.type = 'button'; b.id = 'tkplb'; b.className = 'tkplb'; b.innerHTML = COIN + 'Play it for tokens'; p.parentNode.insertBefore(b, p.nextSibling);
        var d = document.createElement('div'); d.id = 'tkplp'; d.className = 'tksl tkpl'; d.hidden = true; p.parentNode.appendChild(d);
        if(location.hash === '#do=tokens') setTimeout(function(){ var w = document.querySelector('.slipwrap'); if(w) w.classList.add('open'); ON = true; draw(); b.scrollIntoView({block: 'center'}); }, 500); }
      if(l && !l.parentNode.querySelector('.tkpld')){ var a = document.createElement('a'); a.className = 'tkpld'; a.href = '/build/#do=tokens'; a.textContent = 'Play it for tokens'; l.parentNode.insertBefore(a, l.nextSibling); } }
    function soon(){ if(!T) T = setTimeout(place, 300); }
    document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('#tkplb, #tkplp [data-tkn]'); if(!b) return; e.preventDefault();
      if(b.id === 'tkplb'){ var r = row(); if(r.go){ location.href = r.go; return; } ON = !ON; MSG = ''; DONE = 0; draw(); return; }
      var r2 = row(), n = +b.getAttribute('data-tkn'); if(r2.err || r2.go){ draw(); return; } b.disabled = true; track('token_play', {n: n, legs: r2.legs.length});
      rpc('token_play', {p_slip: {week: r2.week, fd_odds: r2.fd_odds, legs: r2.legs}, p_n: n}).then(plKeep).then(function(x){ if(x.error) MSG = x.error.message; else { MSG = ''; DONE = n; } draw(); }); });
    document.addEventListener('bs-tokens', soon); setTimeout(place, 1500);
    if(window.MutationObserver) new MutationObserver(function(ms){ for(var i = 0; i < ms.length; i++){ var n = ms[i].target; if(n && n.closest && n.closest('#tkplp')) continue; soon(); return; } }).observe(document.body, {childList: true, subtree: true}); })();
  window.bsTokens = {plays: plays, playsNow: function(){ return PL; }, playOff: playOff, playLine: playLine, bracket: function(){ return rpc('token_bracket', {}).then(function(r){ return r.error ? null : r.data; }); }, bracketPick: function(id, p){ track('token_bracket'); return rpc('token_bracket_pick', {p_id: id, p_picks: p}); }, shake: SH, me: function(){ return ME; }, quests: qs, board: function(f){ return rpc('token_board', {p_friends: !!f}).then(function(r){ return r.error || !r.data || !Array.isArray(r.data.rows) ? null : r.data; }); }, barOn: function(v){ if(v == null) return g(KG) === '1'; put(KG, v ? '1' : null); bar(); track('token_bar_set', {on: !!v}); return !!v; }, load: load, card: card, pick: pick, held: held, rpc: rpc, keep: keep, skin: skin, level: level, medal: medal, art: art, css: css, face: faceOf, coin: COIN, esc: esc, track: track,
    avatars: function(){ var o = (ME && ME.owned) || []; return o.filter(function(k){ return /^[a-z]{2,5}$/.test(k) && {"king":"Crowned","chef":"Cooking","wiz":"Wizard","vr":"Plugged in","dj":"On the decks","race":"Pole position","buck":"Bucket hat","grad":"Honor roll","top":"High roller","space":"Moon shot","neon":"Neon","ruby":"Ruby"}[k]; }).map(function(k){ return [{"king":"Crowned","chef":"Cooking","wiz":"Wizard","vr":"Plugged in","dj":"On the decks","race":"Pole position","buck":"Bucket hat","grad":"Honor roll","top":"High roller","space":"Moon shot","neon":"Neon","ruby":"Ruby"}[k], 'sc-' + k]; }); }};
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user;
    if(!u){ ME = null; QS = null; put(K, null); put(KQ, null); skin(null); fire(); return; }
    var d = jg(K); if(d && d.uid === u.id){ ME = d; skin((d.wear || {}).theme); } else { put(K, null); ME = null; }
    var busy = Object.keys(held()).length > 0, here = /^\/(tokens|me|social|today)\//.test(PATH);
    if(busy) load().then(function(m){ if(m) sendHeld().then(load); }); else if(here || !ME || Date.now() - ME.t > 6 * 36e5) load(); });

  /* ---- Today: one line under the Daily Sweep ---- */
  if(PATH.indexOf('/today/') === 0) (function(){
    function draw(){ card().then(function(c){ var at = document.getElementById('sweep') || document.getElementById('socstrip'), el = document.getElementById('tkst'); if(!c || !at) return;
      var now = Date.now(), open = c.filter(function(x){ return x.kind === 'pickem' && Date.parse(x.lock_at) > now; }); if(!open.length){ if(el) el.remove(); return; }
      var day = open[0].day, D = c.filter(function(x){ return x.kind === 'pickem' && x.day === day; }), P = (ME && ME.picks) || held(), n = D.filter(function(x){ return P[x.id]; }).length, nx = open[0];
      css(); if(!el){ el = document.createElement('a'); el.id = 'tkst'; el.className = 'tkst'; el.href = '/tokens/'; el.addEventListener('click', function(){ track('token_strip'); }); at.parentNode.insertBefore(el, at.nextSibling); }
      el.innerHTML = COIN + '<span><b>Pick\u2019em</b><small>' + (n ? n + ' of ' + D.length + ' picked' : D.length + ' games, free to play') + ' \u00b7 ' + (n === D.length ? 'all set' : 'next locks ' + new Date(nx.lock_at).toLocaleString([], {weekday: 'short', hour: 'numeric', minute: '2-digit'}) + '\u200c') + '</small></span><em>' + (n === D.length ? 'See it' : 'Play') + '</em>'; }); }
    document.addEventListener('bs-tokens', draw); setTimeout(draw, 900); })();

  /* ---- My BetSweep: balance, level, medals ---- */
  if(PATH.indexOf('/me/') === 0) document.addEventListener('bs-tokens', function(){ var box = document.getElementById('mep'), el = document.getElementById('tkme'); if(!ME || !box){ if(el) el.remove(); return; }
    css(); if(!el){ el = document.createElement('section'); el.id = 'tkme'; el.className = 'tkme'; el.setAttribute('aria-label', 'Tokens, level and trophies'); var f = document.getElementById('fndme'); box.parentNode.insertBefore(el, (f || box).nextSibling); }
    var L = level(ME.earned), t = (ME.trophies || []).map(function(x){ return x.k; }), next = Object.keys(TR).filter(function(k){ return t.indexOf(k) < 0; }).slice(0, t.length ? Math.max(0, 6 - t.length) : 4);
    el.innerHTML = '<div class="r"><span class="n">' + COIN + (+ME.balance).toLocaleString() + '</span><span class="l"><b>' + L.name + '</b>' + (L.next ? L.left.toLocaleString() + ' to ' + L.next : 'Top level') + (ME.streak > 1 ? ' \u00b7 ' + ME.streak + ' days in a row' : '') + '</span></div>' +
      '<span class="tkbar"><u style="width:' + L.pct + '%"></u></span><div class="md">' + t.slice(-8).map(function(k){ return medal(k); }).join('') + next.map(function(k){ return medal(k, 1); }).join('') + '</div>' +
      '<div class="b"><a class="k" href="/tokens/">Play today</a><a href="/tokens/#locker">Locker</a><a href="/tokens/#trophies">Trophies</a></div>'; });

  /* ---- Tailgate: frames beside names, a profile's Scraps and medals, and which of your own posts is the day's token slip ---- */
  if(/^\/(social|me)\//.test(PATH)) (function(){
    var W = {}, ASKED = {}, T = null, OFF = false;
    function prof(){ var A = acc(), m = location.hash.match(/^#u=([0-9a-f-]{36})$/); if(PATH.indexOf('/social/') === 0) return m ? {u: m[1], el: document.querySelector('#feed .prof')} : null; return A && A.user ? {u: A.user.id, el: document.getElementById('mep')} : null; }
    function ring(a, u){ var f = W[u] && W[u].wear && W[u].wear.frame, c = f && FR[f] ? f : ''; if(!a) return; var was = (a.className.match(/\bf-[a-z]+\b/) || [''])[0]; if(was !== c){ if(was) a.classList.remove(was); if(c) a.classList.add(c); } }
    function heads(){ return [].slice.call(document.querySelectorAll('b.h[data-u]')); }
    function emojiOf(el){ var i = el.querySelector('img.scp'); var m = i && /scraps\/([a-z]{2,5})\.svg/.exec(i.getAttribute('src')); return m ? 'sc-' + m[1] : ''; }
    function draw(){ css();
      heads().forEach(function(b){ var u = b.getAttribute('data-u'), p = b.closest('article.post') || b.closest('.ph, summary'); if(p) ring(p.querySelector('.av'), u); });
      var p = prof(); if(p && p.el && W[p.u]){ var d = W[p.u], sig = p.u + JSON.stringify(d), el = p.el.querySelector('.tkpr'); if(PATH.indexOf('/me/') === 0) [].forEach.call(document.querySelectorAll('.me .pav'), function(a){ if(!a.closest('form')) ring(a, p.u); }); else ring(p.el.querySelector('.av.big, .phd > .av'), p.u);
        if(PATH.indexOf('/social/') === 0 && !(el && el._s === sig) && !p.el.querySelector('#pedit')){ var em = emojiOf(p.el), n = document.createElement('div'); n.className = 'tkpr'; n._s = sig;
          n.innerHTML = '<div class="bd"></div><div class="tx"><b>' + LV[Math.max(0, Math.min(4, (d.level || 1) - 1))][1] + '</b><div class="md">' + (d.trophies || []).map(function(k){ return medal(k); }).join('') + '</div></div>'; if(el) el.remove(); p.el.appendChild(n);
          art().then(function(S){ if(S) n.firstChild.innerHTML = S.svg(Object.assign({}, d.wear, {face: faceOf(d.wear, em)}), 112, 'Scraps, dressed by this player'); }); } }
      slips(); }
    function slips(){ var A = acc(); if(!ME || !A || !A.user || PATH.indexOf('/social/') !== 0) return; var by = {}; (ME.slips || []).forEach(function(s){ by[s.post] = s; });
      [].forEach.call(document.querySelectorAll('article.post.mine[data-id]'), function(a){ var id = +a.getAttribute('data-id'), s = by[id], f = a.querySelector('.pf'), el = a.querySelector('.tksl'), over = a.classList.contains('over') || a.querySelector('.st.live'); if(!f) return;
        var pays = s && s.dec ? Math.min(500, Math.round(10 * s.dec)) : 0, h = s ? (s.state === 'won' ? COIN + '<span><b>Token slip</b> \u00b7 paid ' + pays + ' tokens</span>' : s.state === 'in' ? COIN + '<span><b>Your token slip</b>' + (over ? '' : pays ? ' \u00b7 pays ' + pays + ' tokens if it cashes' : ' \u00b7 its token price is being worked out') + '</span>' : '') : over ? '' : '<button type="button" data-tks="' + id + '">Make it my token slip</button>';
        if(!h){ if(el) el.remove(); return; } if(el && el._h === h) return; if(!el){ el = document.createElement('div'); el.className = 'tksl'; f.insertBefore(el, f.lastElementChild); } el._h = h; el.innerHTML = h; }); }
    document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('[data-tks]'); if(!b) return; b.disabled = true;
      rpc('token_slip_set', {p_post: +b.getAttribute('data-tks')}).then(function(r){ if(r.error){ b.disabled = false; b.textContent = r.error.message; return; } load().then(draw); }); });
    function scan(){ T = null; if(OFF) return; var p = prof(), ids = []; heads().map(function(b){ return b.getAttribute('data-u'); }).concat(p ? [p.u] : []).forEach(function(u){ if(/^[0-9a-f-]{36}$/.test(u) && !ASKED[u] && ids.indexOf(u) < 0) ids.push(u); });
      draw(); if(!ids.length) return; var A = acc(); if(!A || !A.client || !A.client.rpc) return; ids = ids.slice(0, 200); ids.forEach(function(u){ ASKED[u] = 1; });
      rpc('token_looks_of', {p_ids: ids}).then(function(r){ if(r.error){ OFF = true; return; } (Array.isArray(r.data) ? r.data : []).forEach(function(x){ if(x && x.user_id) W[x.user_id] = x; }); draw(); }); }
    function soon(){ if(!T) T = setTimeout(scan, 260); }
    if(window.MutationObserver) new MutationObserver(function(ms){ for(var i = 0; i < ms.length; i++){ var n = ms[i].target; if(n && n.closest && n.closest('.tkpr,.tksl,.tkme')) continue; soon(); return; } }).observe(document.body, {childList: true, subtree: true});
    window.addEventListener('hashchange', soon); document.addEventListener('bs-tokens', soon); setTimeout(scan, 900); })();
})();

(function(){
  var K = 'bs_inv', PATH = location.pathname, ME = null, LOADING = null;
  function g(){ try { var d = JSON.parse(localStorage.getItem(K) || 'null'); return d && d.r && Date.now() - d.t < 30 * 864e5 ? d.r : null; } catch(e){ return null; } }
  function put(r){ try { if(r) localStorage.setItem(K, JSON.stringify({r: r, t: Date.now()})); else localStorage.removeItem(K); } catch(e){} }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function rpc(n, a){ var A = window.bsAccount; if(!A || !A.client || !A.client.rpc) return Promise.resolve(null);
    return A.client.rpc(n, a || {}).then(function(r){ return r && !r.error && r.data && typeof r.data === 'object' ? r.data : null; }, function(){ return null; }); }
  function keep(d){ if(!d || d.on !== true) return null; ME = d; document.dispatchEvent(new CustomEvent('bs-invite', {detail: d})); return d; }
  function load(){ var A = window.bsAccount; if(!A || !A.user) return Promise.resolve(null); return LOADING || (LOADING = rpc('invite_me').then(function(d){ LOADING = null; return keep(d); })); }
  /* the code somebody arrived with; a Founding Sweepers link counts too, and this one counts for their list */
  try { var r0 = new URLSearchParams(location.search).get('r'); if(r0 && /^[a-z0-9]{4,12}$/i.test(r0) && /^\/(invite|founders)\//.test(PATH)){ put(r0.toLowerCase()); if(PATH.indexOf('/invite/') === 0) localStorage.setItem('bs_fref', r0.toLowerCase()); } } catch(e){}
  window.bsInvite = {me: function(){ return ME; }, load: load, rpc: rpc, code: g, esc: esc, track: track, why: null, settled: null, link: function(){ return ME && ME.code ? 'https://betsweep.co/invite/?r=' + ME.code : ''; }};
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user, r = g(), I = window.bsInvite; if(!u){ ME = null; document.dispatchEvent(new CustomEvent('bs-invite', {detail: null})); return; }
    if(r) I.settled = rpc('invite_claim', {p_code: r}).then(function(d){ if(!d || !d.why){ return load(); } put(null); I.why = d.why; track('invite_claim', {why: d.why}); return keep(d.me); });
    else if(/^\/(invite|me|tokens)\//.test(PATH)) I.settled = load(); });
  /* one line on Play and on My BetSweep */
  if(/^\/(me|tokens)\//.test(PATH)) document.addEventListener('bs-invite', function(){
    var el = document.getElementById('invln'), me = PATH.indexOf('/me/') === 0, at = me ? document.getElementById('tkme') || document.getElementById('fndme') || document.getElementById('mep') : document.getElementById('tk-play');
    if(!ME || !at){ if(el) el.remove(); return; }
    if(!document.getElementById('invcss')){ var st = document.createElement('style'); st.id = 'invcss'; st.textContent = ".invln{display:flex;align-items:center;gap:12px;min-height:60px;margin:14px 0 0;padding:10px 14px;box-sizing:border-box;border:1px solid var(--line);border-radius:14px;background:var(--card);color:var(--ink);text-decoration:none}.invln span{flex:1;min-width:0}.invln b{display:block;font:italic 800 18px/1.15 var(--brand,sans-serif)}.invln small{display:block;margin-top:3px;font-size:13px;line-height:1.35;color:var(--mute)}.invln em{flex:none;font:700 14px/1 var(--display,sans-serif);letter-spacing:.06em;text-transform:uppercase;font-style:normal;border:1px solid var(--line);border-radius:18px;padding:11px 15px 10px}.invln:focus-visible{outline:2px solid var(--redtxt);outline-offset:2px}"; document.head.appendChild(st); }
    if(!el){ el = document.createElement('a'); el.id = 'invln'; el.className = 'invln'; el.href = '/invite/'; if(me) at.parentNode.insertBefore(el, at.nextSibling); else at.appendChild(el); }
    var f = ME.from, on = f && !f.paid && !f.late, going = (ME.friends || []).filter(function(x){ return x.state === 'going'; }).length;
    el.innerHTML = on ? '<span><b>' + esc(f.h) + ' invited you</b><small>' + f.days + ' of 3 days played. At 3 you both get 100 tokens.</small></span><em>See it</em>'
      : '<span><b>Bring a friend</b><small>' + (going ? going + (going === 1 ? ' friend is' : ' friends are') + ' on the way to 100 tokens each' : 'You both get 100 tokens') + '</small></span><em>Invite</em>'; });
  /* the token block on My BetSweep is drawn when its own answer lands: the line goes under it */
  if(PATH.indexOf('/me/') === 0) document.addEventListener('bs-tokens', function(){ setTimeout(function(){ var el = document.getElementById('invln'), t = document.getElementById('tkme'); if(el && t && t.nextSibling !== el) t.parentNode.insertBefore(el, t.nextSibling); }, 0); });
})();

/* ---- pfp.py (1/1/27): your own photo as your profile picture ---- */
(function(){
  var FN = 'https://fuwiqijgkgbzvnfnsans.supabase.co/functions/v1/swift-service', KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ1d2lxaWpna2dienZuZm5zYW5zIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTI1NDMxNzMsImV4cCI6MjEwODExOTE3M30.cHHSmNne8GWkMvVO5n3DRIyrmC2D0hmpI8DNbOxs7eU', RE = /^ph-[0-9a-f]{16}$/, READY = null, WHY = ["Nudity or sexual", "Hate or violence", "Someone under 18", "Pretending to be someone else", "Spam or an ad", "Something else"], LASTPH = null;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function url(e){ return RE.test(e || '') ? 'https://fuwiqijgkgbzvnfnsans.supabase.co/storage/v1/object/public/avatars/' + e.slice(3) + '.jpg' : ''; }
  function acc(){ return window.bsAccount || null; }
  function track(n, p){ try { if(window.bsTrack) window.bsTrack(n, p || {}); } catch(e){} }
  function call(body, tok){ return fetch(FN, {method: 'POST', headers: {'content-type': 'application/json', apikey: KEY, authorization: 'Bearer ' + (tok || KEY)}, body: JSON.stringify(body)}); }
  function sweep(){ try { call({mode: 'sweep'}).then(function(){}, function(){}); } catch(e){} }
  /* photos I reported: gone for me at once, on every page */
  function hid(){ try { var a = JSON.parse(localStorage.getItem('bs_phx') || '[]'); return Array.isArray(a) ? a.filter(function(x){ return RE.test(x); }) : []; } catch(e){ return []; } }
  function hide(){ var h = hid(), s = document.getElementById('bsphx'); if(!h.length) return; if(!s){ s = document.createElement('style'); s.id = 'bsphx'; document.head.appendChild(s); }
    s.textContent = h.map(function(c){ return 'img[src*="' + c.slice(3) + '"]'; }).join(',') + '{visibility:hidden!important}'; }
  hide(); (function(){ var s = document.createElement('style'); s.textContent = ".bsph[hidden]{display:none} .bsph .phr{display:flex;align-items:center;gap:10px;flex-wrap:wrap} .bsph .phr label.tile{position:relative;cursor:pointer}\n.pedit .bsph .phr .tile i{width:56px;height:56px} .pedit .bsph .phr .tile img.scp{width:48px;height:48px;border-radius:10px}\n.bsph .phb{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line);background:none;color:var(--ink);font:inherit;font-size:14px;font-weight:700;cursor:pointer}\n.pedit .bsph .phn{margin:7px 0 0;font-size:12.5px;line-height:1.4;color:var(--mute)}\n.phd0{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:flex-end;justify-content:center;background:rgba(10,14,20,.6)}\n.phb0{box-sizing:border-box;width:100%;max-width:460px;max-height:92vh;overflow:auto;padding:14px 16px calc(18px + env(safe-area-inset-bottom,0px));border:1px solid var(--line);border-bottom:0;border-radius:16px 16px 0 0;background:var(--card);color:var(--ink);font-size:14px}\n.phb0 h3{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0 0 6px;font-family:var(--display);font-weight:800;font-size:20px;line-height:1.15}\n.phb0 h3 button{flex:none;width:44px;height:44px;border:0;border-radius:50%;background:none;color:var(--mute);font-size:18px;cursor:pointer}\n.phb0 p{margin:6px 0 12px;font-size:13.5px;line-height:1.45;color:var(--mute)} .phb0 p.err{color:var(--bad,var(--red));font-weight:700}\n.phb0 .stage{position:relative;width:min(300px,76vw);aspect-ratio:1;margin:6px auto 12px;border-radius:14px;overflow:hidden;background:#0d171e;touch-action:none;cursor:grab}\n.phb0 .stage canvas{display:block;width:100%;height:100%} .phb0 .stage::after{content:\"\";position:absolute;inset:0;border-radius:50%;box-shadow:0 0 0 200px rgba(10,14,20,.55);outline:2px solid #fff;outline-offset:-2px;pointer-events:none}\n.phb0 .stage:focus-visible{outline:3px solid var(--red);outline-offset:3px}\n.phb0 .zm{display:flex;align-items:center;gap:12px;width:min(300px,76vw);margin:0 auto 6px;font-size:13px;font-weight:700} .phb0 .zm input{flex:1;min-width:0;height:44px;accent-color:var(--red)}\n.phb0 .row{display:flex;gap:8px} .phb0 .row button{flex:1;min-height:46px;border-radius:10px;border:1px solid var(--line);background:none;color:var(--ink);font:inherit;font-size:14.5px;font-weight:700;cursor:pointer}\n.phb0 .row button.pri{border-color:var(--red);background:var(--red);color:#fff} .phb0 button[disabled]{opacity:.55;cursor:default}\n.phb0 ul{list-style:none;margin:0;padding:0} .phb0 li+li{border-top:1px solid var(--line)} .phb0 li button{display:block;width:100%;min-height:50px;padding:9px 2px;border:0;background:none;color:var(--ink);font:inherit;font-size:15px;font-weight:600;text-align:left;cursor:pointer}\n.phb0 button:focus-visible{outline:2px solid var(--red);outline-offset:2px}\n.sfq .phv{float:right;width:64px;height:64px;margin:0 0 6px 10px;border-radius:50%;object-fit:cover}\n"; document.head.appendChild(s); })();   // here, not in the site's stylesheet: only these boxes use it, and it must not weigh on a page's first draw
  function shut(){ var o = document.querySelector('.phd0'); if(o) o.remove(); }
  function sheet(html, label){ shut(); var d = document.createElement('div'), from = document.activeElement; d.className = 'phd0'; d.innerHTML = '<div class="phb0" role="dialog" aria-modal="true" aria-label="' + esc(label) + '">' + html + '</div>'; document.body.appendChild(d);
    d.addEventListener('click', function(e){ if(e.target.closest('[data-px]') || (e.target === d && !d.dataset.stay)){ if(d.dataset.busy) return; d.remove(); if(from && from.isConnected) try { from.focus(); } catch(x){} } });
    return d; }
  document.addEventListener('keydown', function(e){ var d = document.querySelector('.phd0'); if(e.key === 'Escape' && d && !d.dataset.busy) d.remove(); });
  var X = '<button type="button" data-px aria-label="Close">✕</button>';

  /* ---- the editors ---- */
  function inner(em){ var has = RE.test(em || '');
    return '<legend>Your photo</legend><div class="em phr">' + (has ? '<label class="tile"><input type="radio" name="e" value="' + em + '" checked><i><img class="scp" src="' + url(em) + '" alt="" width="48" height="48"></i><span class="sr">My photo</span></label>' : '') +
      '<button type="button" class="phb" data-photo>' + (has ? 'Change photo' : 'Choose a photo') + '</button></div>' +
      '<p class="phn">' + (has ? 'To take it down, pick a picture below and save.' : 'We check each photo before anyone else sees it.') + '</p>'; }
  function field(em){ if(READY === null){ READY = false; fetch(FN).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ READY = !!(j && j.ready); if(READY) [].forEach.call(document.querySelectorAll('.bsph'), function(f){ f.hidden = false; }); }, function(){ READY = null; }); }
    return '<fieldset class="bsph"' + (READY || RE.test(em || '') ? '' : ' hidden') + '>' + inner(em) + '</fieldset>'; }
  document.addEventListener('click', function(e){ var b = e.target.closest && e.target.closest('[data-photo]'); if(!b) return; e.preventDefault();
    var i = document.createElement('input'); i.type = 'file'; i.accept = 'image/jpeg,image/png,image/webp'; i.style.display = 'none'; i.id = 'bsphf'; var o = document.getElementById('bsphf'); if(o) o.remove(); document.body.appendChild(i);
    i.addEventListener('change', function(){ var f = i.files && i.files[0]; i.remove(); if(f) open(f); }); i.click(); });
  function oops(t){ sheet('<h3>Your photo' + X + '</h3><p class="err" role="alert">' + esc(t) + '</p><div class="row"><button type="button" class="pri" data-px>OK</button></div>', 'Your photo'); }
  function open(f){ if(f.size > 40e6) return oops('That file is too big. Pick a smaller photo.');
    var u = URL.createObjectURL(f), im = new Image(); im.onerror = function(){ URL.revokeObjectURL(u); oops('That file didn’t open as a photo. Pick a JPEG or PNG.'); };
    im.onload = function(){ var w = im.naturalWidth, h = im.naturalHeight; if(!w || !h || Math.min(w, h) < 100){ URL.revokeObjectURL(u); return oops('That photo is too small. Pick one at least 100 pixels wide.'); }
      var k = Math.min(1, 1600 / Math.max(w, h)), c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k)); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u); crop(c); };
    im.src = u; }
  function crop(src){ var S = 400, lo = S / Math.min(src.width, src.height), hi = lo * 4, z = lo, x = (S - src.width * z) / 2, y = (S - src.height * z) / 2;
    var d = sheet('<h3>Move and zoom' + X + '</h3><div class="stage" tabindex="0" role="group" aria-label="Your photo. Drag to move it, or use the arrow keys."><canvas width="400" height="400"></canvas></div>' +
      '<label class="zm">Zoom<input type="range" min="0" max="100" value="0" aria-label="Zoom"></label><p role="status">We check each photo before anyone else sees it. Its location data is removed.</p>' +
      '<div class="row"><button type="button" data-px>Cancel</button><button type="button" class="pri" data-go>Use this photo</button></div>', 'Move and zoom your photo');
    d.dataset.stay = 1; var st = d.querySelector('.stage'), cv = st.querySelector('canvas'), g = cv.getContext('2d'), r = d.querySelector('input'), msg = d.querySelector('p'), go = d.querySelector('[data-go]'), P = {}, was = null;
    function draw(){ x = Math.min(0, Math.max(S - src.width * z, x)); y = Math.min(0, Math.max(S - src.height * z, y)); g.fillStyle = '#fff'; g.fillRect(0, 0, S, S); g.imageSmoothingQuality = 'high'; g.drawImage(src, x, y, src.width * z, src.height * z); }
    function zoom(n, cx, cy){ n = Math.min(hi, Math.max(lo, n)); x = cx - (cx - x) * n / z; y = cy - (cy - y) * n / z; z = n; r.value = Math.round(Math.log(z / lo) / Math.log(hi / lo) * 100); draw(); }
    function at(e){ var b = st.getBoundingClientRect(); return [(e.clientX - b.left) * S / b.width, (e.clientY - b.top) * S / b.height]; }
    function pair(){ var k = Object.keys(P); return k.length === 2 ? {d: Math.hypot(P[k[0]][0] - P[k[1]][0], P[k[0]][1] - P[k[1]][1]), c: [(P[k[0]][0] + P[k[1]][0]) / 2, (P[k[0]][1] + P[k[1]][1]) / 2]} : null; }
    st.addEventListener('pointerdown', function(e){ if(d.dataset.busy || Object.keys(P).length > 1) return; try { st.setPointerCapture(e.pointerId); } catch(x0){} P[e.pointerId] = at(e); was = pair(); });
    st.addEventListener('pointermove', function(e){ var o = P[e.pointerId]; if(!o || d.dataset.busy) return; var n = at(e); P[e.pointerId] = n; var q = pair();
      if(q && was){ x += q.c[0] - was.c[0]; y += q.c[1] - was.c[1]; if(was.d > 0) zoom(z * q.d / was.d, q.c[0], q.c[1]); was = q; } else if(!q){ x += n[0] - o[0]; y += n[1] - o[1]; draw(); } });
    ['pointerup', 'pointercancel'].forEach(function(t){ st.addEventListener(t, function(e){ delete P[e.pointerId]; was = pair(); }); });
    st.addEventListener('keydown', function(e){ var m = {ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16]}[e.key]; if(!m || d.dataset.busy) return; e.preventDefault(); x += m[0]; y += m[1]; draw(); });
    r.addEventListener('input', function(){ var n = lo * Math.pow(hi / lo, r.value / 100); x = S / 2 - (S / 2 - x) * n / z; y = S / 2 - (S / 2 - y) * n / z; z = n; draw(); });
    function busy(on){ if(on) d.dataset.busy = 1; else delete d.dataset.busy; [].forEach.call(d.querySelectorAll('button,input'), function(b){ b.disabled = !!on; }); }
    go.addEventListener('click', function(){ var A = acc(); if(!A || !A.user) return; busy(true); msg.className = ''; msg.textContent = 'Checking your photo. This takes a few seconds.';
      var q = .86, b; do { b = cv.toDataURL('image/jpeg', q).split(',')[1] || ''; q -= .12; } while(b.length > 180000 && q > .3);
      function bad(t){ busy(false); msg.className = 'err'; msg.textContent = t; }
      A.client.auth.getSession().then(function(s){ var t = s && s.data && s.data.session && s.data.session.access_token; if(!t) return bad('Sign in again, then try once more.');
        return call({img: b}, t).then(function(r0){ return r0.json().then(function(j){ if(!j || !RE.test(j.code || '')){ track('photo_no', {why: (j && j.why) || String(r0.status)}); return bad((j && j.error) || 'Your photo didn’t save. Try again in a minute.'); }
          track('photo_set'); set(j.code); d.remove(); }); }); }).catch(function(){ bad('Your photo didn’t go through. Check your connection and try again.'); }); });
    draw(); st.focus({preventScroll: true}); }
  /* it is up: put it in the open editor as the picked picture, then tell the page */
  function set(code){ var A = acc(), p = A && A.profile; [].forEach.call(document.querySelectorAll('.bsph'), function(f){ [].forEach.call((f.form || document).querySelectorAll('input[name=e]:checked'), function(i){ i.checked = false; }); f.innerHTML = inner(code); f.hidden = false; });
    if(p && A.setProfile) A.setProfile(Object.assign({}, p, {emoji: code}));
    [].forEach.call(document.querySelectorAll('.bsph input[name=e]'), function(i){ i.dispatchEvent(new Event('change', {bubbles: true})); });
    var m = document.getElementById('pemsg'); if(m){ m.className = 'msg'; m.textContent = 'Your photo is up.'; } }
  /* a photo swapped for another picture, or an account deleted: have its file deleted now */
  document.addEventListener('bs-profile', function(e){ var n = (e.detail && e.detail.emoji) || ''; if(LASTPH && n !== LASTPH && !RE.test(n)) sweep(); LASTPH = RE.test(n) ? n : null; });

  /* ---- report ---- */
  function report(uid, h, code){ var A = acc(); if(!A || !A.user){ if(A && A.signIn) A.signIn({from: 'photo'}); return; }
    var d = sheet('<h3>Report @' + esc(h) + '’s photo' + X + '</h3><p>What is wrong with it?</p><ul>' + WHY.map(function(w, i){ return '<li><button type="button" data-w="' + i + '">' + esc(w) + '</button></li>'; }).join('') + '</ul>', 'Report a photo');
    d.querySelector('ul').addEventListener('click', function(e){ var b = e.target.closest('[data-w]'); if(!b) return; [].forEach.call(d.querySelectorAll('button'), function(q){ q.disabled = true; });
      function no(){ sheet('<h3>Report a photo' + X + '</h3><p class="err" role="alert">The report did not send. Try again.</p>', 'Report a photo'); }
      A.client.rpc('bs_report_user', {p_user: uid, p_reason: 'Photo: ' + WHY[+b.getAttribute('data-w')]}).then(function(r){ if(r && r.error) return no();
        if(RE.test(code || '')){ var l = hid(); if(l.indexOf(code) < 0) l.push(code); try { localStorage.setItem('bs_phx', JSON.stringify(l.slice(-200))); } catch(x){} hide(); }
        sheet('<h3>Reported' + X + '</h3><p>Thanks. That photo is hidden for you now. BetSweep reviews every report within 24 hours and removes what breaks the rules. @' + esc(h) + ' isn’t told who reported it.</p><div class="row"><button type="button" class="pri" data-px>Done</button></div>', 'Reported'); }, no); }); }
  /* 1/1/27 a photo in a Tailgate post (timeline.py; sql/timeline_v2_social.sql). The same function checks it before anyone sees it. The phone
     draws a new JPEG, 1,280px on the long side at most, which leaves the camera's hidden data (location) behind. */
  var PREADY = null;
  function postReady(){ if(!PREADY) PREADY = fetch(FN).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ return !!(j && j.post); }, function(){ PREADY = null; return false; }); return PREADY; }
  function shrink(file){ return new Promise(function(ok, no){ if(!file || !/^image\//.test(file.type || '')) return no(new Error('type')); var u = URL.createObjectURL(file), im = new Image();
    im.onload = function(){ URL.revokeObjectURL(u); var sw = im.naturalWidth, sh = im.naturalHeight, sx = 0, sy = 0; if(sw < 64 || sh < 64) return no(new Error('small'));
      if(sw > sh * 2.8){ sx = (sw - sh * 2.8) / 2; sw = sh * 2.8; } if(sh > sw * 2.8){ sy = (sh - sw * 2.8) / 2; sh = sw * 2.8; }   // a very long strip keeps its middle
      var k = Math.min(1, 1280 / Math.max(sw, sh)), w = Math.max(64, Math.round(sw * k)), h = Math.max(64, Math.round(sh * k)), cv = document.createElement('canvas'); cv.width = w; cv.height = h;
      var c = cv.getContext('2d'); c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.drawImage(im, sx, sy, sw, sh, 0, 0, w, h);
      var q = .84, b; do { b = cv.toDataURL('image/jpeg', q).split(',')[1] || ''; q -= .12; } while(b.length > 800000 && q > .3);
      if(b.length > 900000) return no(new Error('big')); ok({b64: b, w: w, h: h, url: 'data:image/jpeg;base64,' + b}); };
    im.onerror = function(){ URL.revokeObjectURL(u); no(new Error('load')); }; im.src = u; }); }
  function postSend(file){ var A = acc(); if(!A || !A.user) return Promise.resolve({error: 'Sign in first.'});
    return shrink(file).then(function(p){ return A.client.auth.getSession().then(function(s){ var t = s && s.data && s.data.session && s.data.session.access_token; if(!t) return {error: 'Sign in again, then try once more.'};
      return call({img: p.b64, mode: 'post'}, t).then(function(r0){ return r0.json().then(function(j){ if(!j || !/^[0-9a-f]{16}$/.test(j.code || '')){ track('post_photo_no', {why: (j && j.why) || String(r0.status)}); return {error: (j && j.error) || 'Your photo didn’t save. Try again in a minute.'}; }
        track('post_photo'); return {code: j.code, w: +j.w || p.w, h: +j.h || p.h, url: p.url}; }); }); }).catch(function(){ return {error: 'Your photo didn’t go through. Check your connection and try again.'}; }); },
      function(){ return {error: 'We can’t read that file as a photo. Try another.'}; }); }
  window.bsPhoto = {is: function(e){ return RE.test(e || ''); }, url: url, field: field, report: report, sweep: sweep, post: {ready: postReady, send: postSend, url: function(c){ return /^[0-9a-f]{16}$/.test(c || '') ? 'https://fuwiqijgkgbzvnfnsans.supabase.co/storage/v1/object/public/posts/' + c + '.jpg' : ''; }}};
})();

(function(){ var T = null, TZ = 'bs_alert_tz', ON = 'bs_bell';
  function el(){ return document.getElementById('bsbell'); }
  function show(n){ var a = el(), b = document.getElementById('bsbelln'); if(!a || !b) return; n = +n || 0; a.hidden = false; var m = document.getElementById('mesoc'); if(m) m.hidden = false;   /* My BetSweep's line to the switches */
    b.hidden = !n; b.textContent = n > 99 ? '99+' : String(n);
    a.setAttribute('aria-label', n ? 'Alerts, ' + n + ' new' : 'Alerts'); a.title = n ? n + ' new alert' + (n === 1 ? '' : 's') : 'Alerts'; }
  function hide(){ var a = el(); if(a) a.hidden = true; }
  function get(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function set(k, v){ try { if(v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch(e){} }
  function check(){ var A = window.bsAccount, u = A && A.user; if(!A || !A.client || !u){ hide(); return; } if(document.hidden) return;
    A.client.rpc('alerts_count').then(function(r){ if(!A.user || A.user.id !== u.id) return;
      if(r.error){ if(/alerts_count|schema cache|PGRST202/i.test(String(r.error.code || '') + ' ' + String(r.error.message || ''))){ set(ON, null); hide(); } return; }   /* not there yet: no bell. A dropped connection keeps the last count */
      set(ON, u.id); show(r.data);
      /* quiet hours are the reader's own: the phone's time zone is saved once, and again when it changes */
      var z = ''; try { z = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch(e){}
      if(z && get(TZ) !== u.id + '|' + z) A.client.rpc('alert_prefs_set', {p: {tz: z}}).then(function(x){ if(!x.error) set(TZ, u.id + '|' + z); }, function(){}); }, function(){}); }
  window.bsBell = {show: show, check: check};
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; clearInterval(T); if(!u){ hide(); return; } if(get(ON) === u.id && el() && el().hidden) show(0); check(); T = setInterval(check, 60000); });
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) check(); });
})();

(function(){ if(window.bsLegCount) return; window.bsLegCount = 1; var Q = 'bs_ladd', T = null, MAX = 30;
  function off(){ try { return localStorage.getItem('bs_noan') === '1' || navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true || !!navigator.webdriver
      || (screen.width === 2000 && screen.height === 2000) || (screen.width === 1364 && /Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent)); } catch(e){ return true; } }
  function dev(){ try { var k = 'bs_tdev', v = localStorage.getItem(k); if(!/^[a-z0-9]{10,40}$/.test(v || '')){ var a = new Uint32Array(4); crypto.getRandomValues(a); v = [].map.call(a, function(x){ return ('000000' + x.toString(36)).slice(-7); }).join(''); localStorage.setItem(k, v); } return v; } catch(e){ return null; } }   /* tailcount.py's code for this browser */
  function arr(v){ try { var a = JSON.parse(v || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function slug(n){ return String(n || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['.\u2019]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60); }
  function store(){ var s; try { s = JSON.parse(localStorage.getItem(Q) || '{}') || {}; } catch(e){ s = {}; } var now = Date.now(), d = {}; Object.keys(s.d || {}).forEach(function(k){ if(s.d[k] > now) d[k] = s.d[k]; });
    return {d: d, q: (Array.isArray(s.q) ? s.q : []).filter(function(x){ return x && (x.w || x.ko > now); }).slice(-60)}; }
  function keep(s){ try { localStorage.setItem(Q, JSON.stringify(s)); } catch(e){} }
  function rpc(fn, a){ var A = window.bsAccount, C = window.__BS_ACCOUNT || {}; if(A && A.client && A.client.rpc) return Promise.resolve(A.client.rpc(fn, a)).then(function(r){ return !!r && !r.error; });
    if(!C.url) return Promise.resolve(false);
    return fetch(C.url + '/rest/v1/rpc/' + fn, {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', apikey: C.key, Authorization: 'Bearer ' + C.key}, body: JSON.stringify(a)}).then(function(r){ return r.ok; }); }
  /* an NFL key names no game: the week's slip file does (slipdrawer.py bsSlip). null = ask again on another page, 0 = not a leg we can place */
  function nfl(x){ var B = window.bsSlip; if(!B || !B.leg || !B.data) return null; if(+B.week > +x.w) return 0; if(+B.week !== +x.w) return null; if(!B.data()) return null; var l = B.leg(x.k); if(!l || !l.g) return 0; var ko = B.ko(l.g);
    return ko ? {sp: 'nfl', g: x.w + ':' + l.g, pl: l.gl ? '' : slug(l.pl), ko: String(ko)} : 0; }
  function other(l){ if(!l || !l.sp || l.sp === 'nfl' || !l.id || !l.g || !(+l.ko > 0)) return 0; return {sp: String(l.sp).toLowerCase(), g: String(l.g), pl: String(l.id).indexOf(l.g + '|') === 0 ? '' : slug(l.n), ko: String(+l.ko)}; }
  var busy = false;
  function flush(){ T = null; if(busy || off()) return; var s = store(); if(!s.q.length) return; var B = window.bsSlip, need = s.q.some(function(x){ return x.w; });
    (need && B && B.load ? Promise.resolve(B.load()).catch(function(){}) : Promise.resolve()).then(function(){ s = store(); var send = [], wait = [], now = Date.now();
      s.q.forEach(function(x){ var r = x.w ? nfl(x) : x; if(r === null){ wait.push(x); return; } if(!r || !(+r.ko > now) || s.d[r.sp + '~' + r.g + '~' + r.pl]) return; if(send.length < MAX) send.push(r); else wait.push(x); });
      s.q = wait; keep(s); var id = send.length && dev(); if(!id) return; busy = true;
      rpc('leg_add', {p_dev: id, p_legs: send}).then(function(ok){ var z = store(); if(ok) send.forEach(function(r){ z.d[r.sp + '~' + r.g + '~' + r.pl] = +r.ko; }); else z.q = z.q.concat(send); keep(z); busy = false; if(ok && z.q.some(function(x){ return !x.w; })) soon(); },
        function(){ var z = store(); z.q = z.q.concat(send); keep(z); busy = false; }); }); }
  function soon(){ clearTimeout(T); T = setTimeout(flush, 1500); }
  function added(k, was, now){ if(off()) return; var m = /^bs_slipk_w(\d+)$/.exec(k), have = {}, s = null; was.forEach(function(x){ have[m ? x : (x && x.sp) + '~' + (x && x.id)] = 1; });
    now.forEach(function(x){ if(have[m ? x : (x && x.sp) + '~' + (x && x.id)]) return; var r = m ? (typeof x === 'string' ? {w: +m[1], k: x} : 0) : other(x); if(!r) return; s = s || store(); s.q.push(r); }); if(s){ keep(s); soon(); } }
  try { var SET = Storage.prototype.setItem; Storage.prototype.setItem = function(k, v){ var was = null;
      try { if(this === window.localStorage && (k === 'bs_xslip' || /^bs_slipk_w\d+$/.test(k))) was = arr(this.getItem(k)); } catch(e){}
      var r = SET.apply(this, arguments); if(was) try { added(k, was, arr(v)); } catch(e){} return r; }; } catch(e){}
  setTimeout(flush, 4000);
})();
