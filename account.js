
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
    function badge(n){ var b = document.getElementById('bsmsgn'), a = document.getElementById('bsmsgbtn'); if(!b || !a) return; n = +n || 0;
      b.hidden = !n; b.textContent = n > 99 ? '99+' : String(n); a.setAttribute('aria-label', n ? 'Chats, ' + n + ' unread' : 'Chats and feed'); a.title = n ? n + ' unread' : 'Chats and feed';
      /* 11/30 10:54 PM: the button always opens Chats first (Feed is the second tab) */
      var t = document.getElementById('sctn'); if(t){ t.hidden = !n; t.textContent = n > 99 ? '99+' : String(n); } }
    window.bsMsgBadge = badge;
    function check(){ var A = window.bsAccount; if(!A || !A.client || !A.user || document.hidden){ if(A && !A.user) badge(0); return; }
      A.client.from('msg_age').select('user_id').eq('user_id', A.user.id).then(function(r){ if(r.error || !r.data || !r.data.length) return badge(0);
        A.client.rpc('msg_inbox').then(function(x){ if(x.error) return; badge((x.data || []).reduce(function(t, m){ return t + (m.state === 'request' ? Math.max(1, m.unread || 0) : (m.muted ? 0 : (m.unread || 0))); }, 0)); }); }); }
    window.bsMsgCheck = check;
    document.addEventListener('bs-account', function(){ check(); clearInterval(T); T = setInterval(check, 60000); });
    document.addEventListener('visibilitychange', function(){ if(!document.hidden) check(); });
  })();
  document.addEventListener('bs-account', function(e){ if(e.detail && e.detail.user && window.bsPushKeep && location.pathname.indexOf('/me/') !== 0) setTimeout(function(){ window.bsPushKeep.keep(false); }, 1500); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible' && window.bsAccount && window.bsAccount.user && window.bsPushKeep && location.pathname.indexOf('/me/') !== 0) window.bsPushKeep.keep(false); });
  // ---- which browser-storage keys follow the account (everything a person builds; not caches) ----
  var SYNC = /^bs_(bankroll(?:_plan)?|clv_w\d+|log_w\d+|slips?_w\d+|slipk_w\d+|slipg_w\d+|slipmeta_w\d+|xslips?|trade_\d+|manual|teams|team_cur|sleeper_user|sleeper_league|team_mode|tip|tracked.*|dfs_saved|dfs_lu_.*|dfs_site|dfs_fmt|dfs_sal_.*|handle|follow|survivor|watch|level)$/;   /* 12/16 watch: winwatch.py; 12/17 level: level.py (how much you bet) */
  var META_KEY = 'bs_sync_meta', meta = {}; try{ meta = JSON.parse(localStorage.getItem(META_KEY)||'{}')||{}; }catch(e){}
  function saveMeta(){ try{ localStorage.setItem(META_KEY, JSON.stringify(meta)); }catch(e){} }
  var user = null, pending = {}, timer = null, ready = false;
  var _set = localStorage.setItem.bind(localStorage), _rm = localStorage.removeItem.bind(localStorage);
  localStorage.setItem = function(k, v){ _set(k, v); if (SYNC.test(k)){ meta[k] = Date.now(); saveMeta(); if (user && ready){ pending[k] = String(v); schedule(); } } };
  localStorage.removeItem = function(k){ _rm(k); if (SYNC.test(k)){ meta[k] = Date.now(); saveMeta(); if (user && ready){ pending[k] = null; schedule(); } } };
  function schedule(){ clearTimeout(timer); timer = setTimeout(flush, 800); }
  window.addEventListener('pagehide', function(){ if (Object.keys(pending).length) flush(); });   // owner 10/28: push the slip before leaving the page, not 800 ms later
  function flush(){ if(!user) return; var rows = [], dels = []; Object.keys(pending).forEach(function(k){ if (pending[k]===null) dels.push(k); else rows.push({user_id: user.id, key: k, value: {v: pending[k]}, updated_at: new Date(meta[k]||Date.now()).toISOString()}); }); pending = {};
    if (rows.length) sb.from('user_state').upsert(rows, {onConflict: 'user_id,key'}).then(function(r){ if(r.error) console.warn('sync', r.error.message); });
    if (dels.length) sb.from('user_state').delete().eq('user_id', user.id).in('key', dels).then(function(r){ if(r.error) console.warn('sync', r.error.message); }); }
  function pull(){ return sb.from('user_state').select('key,value,updated_at').then(function(r){ if (r.error){ console.warn('sync', r.error.message); if (/relation|does not exist/i.test(r.error.message)) toast('Account storage is not set up yet (table missing).'); return false; }
      var changed = false, remote = {}; (r.data||[]).forEach(function(x){ remote[x.key] = x; });
      // remote newer than local -> take it; local newer (or only local) -> push it
      Object.keys(remote).forEach(function(k){ var rt = Date.parse(remote[k].updated_at)||0, lt = meta[k]||0, lv = null; try{ lv = localStorage.getItem(k); }catch(e){}
        var rv = remote[k].value && remote[k].value.v; if (rv == null) return;
        if (lv === null && lt > rt){ pending[k] = null; return; }   // 11/15: removed here after the account copy was written - push the removal, don't restore it
        if (lv === null || rt > lt){ if (lv !== rv){ _set(k, rv); changed = true; } meta[k] = rt; } else if (lt > rt && lv !== rv){ pending[k] = lv; } });
      try{ for (var i=0;i<localStorage.length;i++){ var k = localStorage.key(i); if (SYNC.test(k) && !remote[k]) pending[k] = localStorage.getItem(k); } }catch(e){}
      saveMeta(); flush(); return changed; }); }
  // ---- UI ----
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var slot = document.getElementById('bsacct'); if(!slot) return;
  function prof(){ if (!user) return null; if (window.bsAccount.profile && window.bsAccount.profile.user_id === user.id) return window.bsAccount.profile; try { var p = JSON.parse(localStorage.getItem('bs_prof') || 'null'); return p && p.user_id === user.id ? p : null; } catch(e){ return null; } }
  // 11/19 (owner: "My BetSweep and my profile on the social page need to combine"): one identity. The header shows the avatar picked on My BetSweep.
  window.bsAccount.setProfile = function(p){ if (!p || !p.handle) return; window.bsAccount.profile = p; try { localStorage.setItem('bs_prof', JSON.stringify({user_id: p.user_id, handle: p.handle, color: p.color, emoji: p.emoji || null})); } catch(e){} paint(); document.dispatchEvent(new CustomEvent('bs-profile', {detail: p})); };
  function profLoad(){ if (!user || !sb.rpc) return; var c = prof(), fresh = 0; try { fresh = +sessionStorage.getItem('bs_prof_at') || 0; } catch(e){} if (c) window.bsAccount.profile = c; if (c && Date.now() - fresh < 600000) return;
    sb.rpc('feed_profile_me').then(function(r){ if (r && r.data && r.data.user_id && user && r.data.user_id === user.id){ try { sessionStorage.setItem('bs_prof_at', String(Date.now())); } catch(e){} window.bsAccount.setProfile(r.data); } }, function(){}); }
  function paint(){ if (user){ var e = user.email||'', pf = prof(), ini = pf && pf.emoji ? pf.emoji : ((pf && pf.handle ? pf.handle[0] : e[0])||'?').toUpperCase(); slot.innerHTML = '<a class="me" href="/me/" title="'+esc(e)+'"><i>'+esc(ini)+'</i>My BetSweep</a><button type="button" class="out" title="Sign out">Out</button>'; slot.querySelector('.out').addEventListener('click', function(){ sb.auth.signOut().then(function(){ location.reload(); }); });
      var tabs = document.querySelector('.sitenav .tabs'); if (tabs && !tabs.querySelector('.mout')){ var mo = document.createElement('a'); mo.href = '#'; mo.className = 'mout'; mo.textContent = 'Sign out'; mo.addEventListener('click', function(e){ e.preventDefault(); sb.auth.signOut().then(function(){ location.reload(); }); }); tabs.appendChild(mo); }
      var mm0 = tabs && tabs.querySelector('.mme'); if (mm0) mm0.parentNode.removeChild(mm0); }
    else { slot.innerHTML = '<button type="button" class="in">Sign in</button>'; slot.querySelector('.in').addEventListener('click', function(){ openDlg({from: 'header'}); });
      // 11/11: the Theme switch moved from the menu to My BetSweep (owner). Signed in, the header pill goes there; signed out there was no
      // way to the page from the menu, so the menu gets one line for it (the page works without an account: this browser's slips, record, theme).
      var tabs2 = document.querySelector('.sitenav .tabs'); if (tabs2 && !tabs2.querySelector('.mme')){ var mm = document.createElement('a'); mm.href = '/me/'; mm.className = 'mme' + (location.pathname.indexOf('/me/') === 0 ? ' on' : ''); mm.textContent = 'My BetSweep'; tabs2.appendChild(mm); } } }
  var dlg = null;
  window.bsAccount.signIn = function(o){ openDlg(o || {}); };   // 11/30: Messages (and any page) can open the sign-in box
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
  function wantWelcome(){ try { if(dlgFrom === 'cash' || dlgFrom === 'watch') return; localStorage.setItem(WELCOME, JSON.stringify({t: Date.now()})); } catch(e){} }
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
    var g = dlg.querySelector('#bsgoogle'); if (g) g.addEventListener('click', function(){ oauth('google'); });
    var ap = dlg.querySelector('#bsapple'); if (ap) ap.addEventListener('click', function(){ oauth('apple'); }); }
  function openDlg(o){ o = o && o.from ? o : {from: 'header'}; dlgFrom = String(o.from).slice(0, 20); if(!dlg) build();
    dlg.querySelector('#bsh').textContent = o.title || DLG_H; var w = dlg.querySelector('#bswhy'), nw = document.createElement('div'); nw.innerHTML = o.lead ? '<p class="why"></p>' : DLG_WHY; nw = nw.firstChild; nw.id = 'bswhy'; if (o.lead) nw.textContent = o.lead; w.parentNode.replaceChild(nw, w);
    dlg.querySelector('#bsmsg').textContent = ''; step(1);
    strack('sign_in_open', {from: dlgFrom});
    dlg.hidden = false; setTimeout(function(){ var i = dlg.querySelector('#bsemail'); if(i) i.focus(); }, 50); }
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
  function onSession(s){ var u = s && s.user; if (u && (!user || user.id !== u.id)){ user = u; window.bsAccount.user = u; paint(); profLoad(); pull().then(function(changed){ ready = true; document.dispatchEvent(new CustomEvent('bs-account', {detail: {user: u, changed: changed}})); if (changed && !/\/me\//.test(location.pathname)){ toast('Synced from your account');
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
    var art = a.closest('article.promo'), host = art || (/^\/b\/w\d+-\d+\/$/.test(path) ? document.querySelector('[data-last-ko]') : null);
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
