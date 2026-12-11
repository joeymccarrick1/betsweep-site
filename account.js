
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
  var SYNC = /^bs_(bankroll(?:_plan)?|clv_w\d+|log_w\d+|slips?_w\d+|slipk_w\d+|slipg_w\d+|slipmeta_w\d+|trade_\d+|manual|teams|team_cur|sleeper_user|sleeper_league|team_mode|tip|tracked.*|dfs_saved|dfs_lu_.*|dfs_site|dfs_fmt|dfs_sal_.*|handle|survivor)$/;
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
    else { slot.innerHTML = '<button type="button" class="in">Sign in</button>'; slot.querySelector('.in').addEventListener('click', openDlg);
      // 11/11: the Theme switch moved from the menu to My BetSweep (owner). Signed in, the header pill goes there; signed out there was no
      // way to the page from the menu, so the menu gets one line for it (the page works without an account: this browser's slips, record, theme).
      var tabs2 = document.querySelector('.sitenav .tabs'); if (tabs2 && !tabs2.querySelector('.mme')){ var mm = document.createElement('a'); mm.href = '/me/'; mm.className = 'mme' + (location.pathname.indexOf('/me/') === 0 ? ' on' : ''); mm.textContent = 'My BetSweep'; tabs2.appendChild(mm); } } }
  var dlg = null;
  window.bsAccount.signIn = function(){ openDlg(); };   // 11/30: Messages (and any page) can open the sign-in box
  function openDlg(){ if(!dlg){ dlg = document.createElement('div'); dlg.className = 'bsdlg'; dlg.innerHTML = '<div class="box" role="dialog" aria-label="Sign in"><button class="x" type="button" aria-label="close">×</button><h2>Sign in to BetSweep</h2><p>Optional. Signed in, your saved betslips, built fantasy teams, trade scenarios and Sleeper league follow you to any device. Nothing here requires it.</p>'
      + '<input type="email" id="bsemail" placeholder="you@email.com" autocomplete="email"><label class="chk"><input type="checkbox" id="bs21"> I am 21 or older and I accept the <a href="/terms/" target="_blank">Terms</a> and <a href="/privacy/" target="_blank">Privacy Policy</a>.</label>'
      + '<button class="go" type="button" id="bsgo">Email me a sign-in link</button>' + (CFG.google ? '<button class="g" type="button" id="bsgoogle">Continue with Google</button>' : '') + '<div class="msg" id="bsmsg"></div><small class="lg">No passwords: the code (or link) in the email signs you in once, and you stay signed in on that device until you tap Out. We store what you build on the site and your email, nothing else. Information only, 21+, please bet responsibly.</small></div>';
      document.body.appendChild(dlg);
      dlg.addEventListener('click', function(e){ if (e.target===dlg || e.target.closest('.x')) dlg.hidden = true; });
      dlg.querySelector('#bsgo').addEventListener('click', function(){ var em = dlg.querySelector('#bsemail').value.trim(), ok = dlg.querySelector('#bs21').checked, m = dlg.querySelector('#bsmsg');
        if(!/.+@.+\..+/.test(em)){ m.textContent = 'Enter your email.'; m.className = 'msg err'; return; } if(!ok){ m.textContent = 'Please confirm you are 21+ and accept the terms.'; m.className = 'msg err'; return; }
        var b = dlg.querySelector('#bsgo'); b.disabled = true; m.textContent = 'Sending…'; m.className = 'msg';
        sb.auth.signInWithOtp({email: em, options: {emailRedirectTo: location.origin + location.pathname, data: {over21: true, accepted_terms_at: new Date().toISOString()}}}).then(function(r){ b.disabled = false;
          if (r.error){ m.textContent = r.error.message; m.className = 'msg err'; return; }
          // a 6-digit code typed here signs THIS app in - the email link opens the browser, which on a phone home-screen app is a different place
          m.innerHTML = 'Check your email. Type the <b>6-digit code</b> here (best on the home-screen app), or tap the link in the email.'; m.className = 'msg';
          var cb = dlg.querySelector('#bscode'); if (!cb){ cb = document.createElement('div'); cb.id = 'bscode'; cb.innerHTML = '<input type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="8" placeholder="123456" id="bsotp" style="width:100%;box-sizing:border-box;font:inherit;font-size:22px;letter-spacing:.3em;text-align:center;padding:10px;border:1px solid #cfc7b6;border-radius:10px;margin-top:10px"><button class="go" type="button" id="bsverify">Sign in with code</button>'; m.parentNode.insertBefore(cb, m.nextSibling);
            var vin = cb.querySelector('#bsotp'), vb = cb.querySelector('#bsverify');
            function verify(){ var code = vin.value.replace(/\D/g,''); if (code.length < 6){ m.textContent = 'Enter the code from the email.'; m.className = 'msg err'; return; } vb.disabled = true; m.textContent = 'Signing in…'; m.className = 'msg';
              sb.auth.verifyOtp({email: em, token: code, type: 'email'}).then(function(v){ vb.disabled = false; if (v.error){ m.textContent = v.error.message.indexOf('expired') >= 0 || v.error.message.indexOf('invalid') >= 0 ? 'That code did not work - check it, or send a new email.' : v.error.message; m.className = 'msg err'; } else { m.textContent = 'Signed in. You stay signed in on this device until you tap Out.'; dlg.hidden = true; } }); }
            vb.addEventListener('click', verify); vin.addEventListener('keydown', function(e){ if (e.key === 'Enter') verify(); }); vin.addEventListener('input', function(){ if (vin.value.replace(/\D/g,'').length === 6) verify(); }); }
          setTimeout(function(){ var i = dlg.querySelector('#bsotp'); if (i) i.focus(); }, 50); }); });
      var g = dlg.querySelector('#bsgoogle'); if (g) g.addEventListener('click', function(){ sb.auth.signInWithOAuth({provider: 'google', options: {redirectTo: location.origin + location.pathname}}); }); }
    dlg.hidden = false; setTimeout(function(){ var i = dlg.querySelector('#bsemail'); if(i) i.focus(); }, 50); }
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
