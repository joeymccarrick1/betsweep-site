// BetSweep service worker: app shell cached for instant open; pages are network-first so the data is always this build's,
// with the last good copy served when the connection drops (stadium wifi). Version: 202701020515
var V = 'bs-202701020515', SHELL = ['/', '/boards/', '/today/', '/live/', '/social/', '/me/', '/offline.html', '/wordmark.png', '/wordmark-ink.png', '/emblem.webp', '/s/brand/bs-emblem-tab.webp', '/favicon.png', '/logo.png', '/banner.jpg', '/app/icon-192.png'];
var OFFAT = {};   // 12/22 (offnote.py): address -> when its page was last answered from the saved copy
self.addEventListener('install', function(e){ e.waitUntil(caches.open(V).then(function(c){ return Promise.all(SHELL.map(function(u){ return c.add(u).catch(function(){}); })); }).then(function(){ return self.skipWaiting(); })); });
self.addEventListener('activate', function(e){ e.waitUntil(caches.keys().then(function(ks){ return Promise.all(ks.filter(function(k){ return k !== V; }).map(function(k){ return caches.delete(k); })); }).then(function(){ return self.clients.claim(); })); });
self.addEventListener('fetch', function(e){
  var req = e.request; if(req.method !== 'GET') return;
  var url = new URL(req.url);
  if(url.origin !== location.origin) return;   // ESPN, fonts, FanDuel links: straight to the network
  if(/\.(mp4|webm|mov)$/.test(url.pathname)) return;   // 12/17 logo sting: Safari plays video by byte ranges; a cached whole file breaks it
  // 11/5: hourly files (risk notes, price moves) must not be pinned for a whole build. 12/4 (caching audit): nor any build file in JSON -
  // /b/slip.json and /b/slipbk.json (the betslip's prices and book links) were served cache-first, so a phone kept the first copy it
  // fetched until this worker was replaced, and the page that found the new worker still drew from the old copy: fresh page, old prices.
  // A page that asks to revalidate (no-cache) gets the network too.
  if(url.pathname.indexOf('/data/') === 0 || /\.json$/.test(url.pathname) || req.cache === 'no-store' || req.cache === 'reload' || req.cache === 'no-cache'){
    e.respondWith(fetch(req).then(function(r){ if(req.mode === 'navigate') delete OFFAT[url.pathname]; if(r && r.ok){ var copy = r.clone(); caches.open(V).then(function(c){ c.put(req, copy); }); } return r; }).catch(function(){ return caches.match(req).then(function(r){ if(req.mode !== 'navigate') return r; if(r){ OFFAT[url.pathname] = Date.now(); } return r || caches.match('/offline.html'); }); })); return; }
  if(req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')){
    e.respondWith(fetch(req).then(function(r){ if(req.mode === 'navigate') delete OFFAT[url.pathname]; if(r && r.ok){ var copy = r.clone(); caches.open(V).then(function(c){ c.put(req, copy); }); } return r; })
      .catch(function(){ return caches.match(req).then(function(r){ if(r){ OFFAT[url.pathname] = Date.now(); } return r || caches.match('/offline.html'); }); }));
    return;
  }
  e.respondWith(caches.match(req).then(function(r){ return r || fetch(req).then(function(res){ if(res && res.ok){ var copy = res.clone(); caches.open(V).then(function(c){ c.put(req, copy); }); } return res;   /* 11/15: never keep a 404 or an error page (a script missing for a moment would stay missing until the next build) */ }); }));
});
// slip alerts (owner 10/30): the Supabase function "slip-alerts" pushes {title, body, url, tag}; tapping opens the page
// 11/23: an iPhone drops the device's alert sign-up after three pushes that show nothing, so every push must end in a notification -
// whatever the message holds, and even when the first try to show it is refused.
self.addEventListener('push', function(e){
  var d = null; try { d = e.data ? e.data.json() : null; } catch(x){ try { d = {title: 'BetSweep', body: e.data ? e.data.text() : ''}; } catch(y){ d = null; } }
  if(!d || typeof d !== 'object') d = {};
  var t = String(d.title || 'BetSweep'), o = {body: String(d.body || ''), icon: '/app/icon-192.png', badge: '/app/icon-192.png', tag: String(d.tag || 'bs'), data: {url: d.url || '/me/'}};
  e.waitUntil(self.registration.showNotification(t, o).catch(function(){ return self.registration.showNotification(t, {body: o.body}); }));
});
self.addEventListener('notificationclick', function(e){
  e.notification.close(); var u = (e.notification.data || {}).url || '/me/';
  e.waitUntil(self.clients.matchAll({type: 'window', includeUncontrolled: true}).then(function(cs){
    for (var i = 0; i < cs.length; i++){ if ('focus' in cs[i]) { cs[i].navigate(u); return cs[i].focus(); } }
    return self.clients.openWindow(u); }));
});
// 12/22 (offnote.py): a page asks whether it was drawn from the saved copy, and when that copy was fetched
self.addEventListener('message', function(e){
  var d = e.data || {}; if(d.bs !== 'saved?' || !e.ports || !e.ports[0]) return;
  var p = ''; try { p = new URL(d.url).pathname; } catch(x){}
  var off = !!(OFFAT[p] && Date.now() - OFFAT[p] < 120000), port = e.ports[0];
  e.waitUntil(caches.match(d.url, {ignoreSearch: true}).then(function(r){ var at = 0; try { at = r ? Date.parse(r.headers.get('date') || '') || 0 : 0; } catch(x){} port.postMessage({off: off, at: at}); }, function(){ port.postMessage({off: off, at: 0}); }));
});
