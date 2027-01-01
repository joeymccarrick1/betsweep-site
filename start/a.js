
/* analytics (owner 11/30): PostHog visits and taps, Sentry errors. See the Privacy Policy. */
(function(){ try{ var n = navigator; if(n.globalPrivacyControl || n.doNotTrack === '1' || window.doNotTrack === '1') return; if(/bot|crawl|spider|headless|lighthouse/i.test(n.userAgent || '')) return;
  // 12/18 (plan item 16): link scanners that run the page like a person. Meta opens every link posted on Instagram / Facebook within
  // seconds (facebook.com referrer, a new id each time) and a scanner on AWS does the same from a 2000 x 2000 screen; 20 of the 65
  // "people" PostHog counted 12/15-12/17 were these. No phone or monitor is 2000 x 2000.
  // Meta's own scanners (IPv6 2a03:2880::/32) can only be told by address: PostHog's custom bot rule "Meta link scanner" marks those.
  if(screen.width === 2000 && screen.height === 2000) return;
  if(!/(^|\.)betsweep\.co$/.test(location.hostname)) return;   // local copies and tests send nothing
  // 12/11 (owner: "Fix measurement first"): this device can opt out of visit counting. betsweep.co/me/#noanalytics or the switch on My
  // BetSweep sets bs_noan; #analytics clears it. Errors still go to Sentry. Read on every send, so the switch works without a reload.
  try { if(/^#no-?analytics$/i.test(location.hash)) localStorage.setItem('bs_noan', '1'); else if(/^#analytics$/i.test(location.hash)) localStorage.removeItem('bs_noan'); } catch(e){}
  function off(){ try { return localStorage.getItem('bs_noan') === '1'; } catch(e){ return false; } }
  function rid(){ return (Date.now().toString(36) + Math.random().toString(36).slice(2, 10)); }
  var did; try { did = localStorage.getItem('bs_aid') || ''; if(!did){ did = rid(); localStorage.setItem('bs_aid', did); } } catch(e){ did = rid(); }
  function sid(){ try { var t = Date.now(), v = JSON.parse(sessionStorage.getItem('bs_asid') || 'null'); if(!v || t - v.t > 30 * 60000) v = {id: rid(), t: t}; v.t = t; sessionStorage.setItem('bs_asid', JSON.stringify(v)); return v.id; } catch(e){ return did; } }
  function uid(){ try { var A = window.bsAccount; return A && A.user && A.user.id || null; } catch(e){ return null; } }
  var path = location.pathname.replace(/index\.html$/, ''), ref = document.referrer && document.referrer.indexOf(location.origin) !== 0 ? document.referrer.replace(/[?#].*$/, '') : '';
  // 12/15 audit (plan item 16): PostHog sorts people from bots by the browser's user agent ($raw_user_agent). Without it every event
  // read "Automation / no user agent", so bots could not be split out. The user agent is the browser's own public string (what every
  // web server already logs); $browser / $os / $device_type are read from it here, the way PostHog's own script does, for the
  // device breakdowns. in_app names the social app whose built-in browser opened the page (those send no referrer).
  var ua = String(n.userAgent || ''), refDom = (ref.match(/^https?:\/\/([^\/]+)/) || [])[1] || '$direct';
  var dev = /iPad|Tablet|PlayBook|Silk|Android(?!.*Mobi)/i.test(ua) || (n.platform === 'MacIntel' && n.maxTouchPoints > 1) ? 'Tablet' : (/Mobi|iPhone|iPod|Android/i.test(ua) ? 'Mobile' : 'Desktop');
  var os = /iPhone|iPad|iPod/.test(ua) || (n.platform === 'MacIntel' && n.maxTouchPoints > 1) ? 'iOS' : /Android/.test(ua) ? 'Android' : /CrOS/.test(ua) ? 'Chrome OS' : /Windows/.test(ua) ? 'Windows' : /Mac OS X|Macintosh/.test(ua) ? 'Mac OS X' : /Linux/.test(ua) ? 'Linux' : null;
  var br = /Instagram/.test(ua) ? 'Instagram' : /FBAN|FBAV|FB_IAB/.test(ua) ? 'Facebook Mobile' : /EdgA?\/|EdgiOS/.test(ua) ? 'Microsoft Edge' : /SamsungBrowser/.test(ua) ? 'Samsung Internet' : /OPR\/|Opera/.test(ua) ? 'Opera'
    : /FxiOS|Firefox\//.test(ua) ? 'Firefox' : /CriOS/.test(ua) ? 'Chrome iOS' : /Chrome\//.test(ua) ? 'Chrome' : /Safari\//.test(ua) ? (os === 'iOS' ? 'Mobile Safari' : 'Safari') : null;
  var app = /Instagram/.test(ua) ? 'instagram' : /FBAN|FBAV|FB_IAB/.test(ua) ? 'facebook' : /TwitterAndroid|Twitter for/i.test(ua) ? 'x' : /musical_ly|BytedanceWebview|TikTok/i.test(ua) ? 'tiktok' : /Snapchat/i.test(ua) ? 'snapchat' : null;
  // 12/18: an app's built-in browser often sends no referrer; name the app as the referring site so PostHog counts it as social, not direct.
  if(refDom === '$direct' && app) refDom = {instagram: 'instagram.com', facebook: 'facebook.com', x: 't.co', tiktok: 'tiktok.com', snapchat: 'snapchat.com'}[app];
  // 12/15: links posted on Instagram and X carry utm_ tags (PROMO_DESK "Link tags"). They are read once, kept for this visit (the
  // tab's 30-minute session) so taps and book taps carry the source too, then taken out of the address bar, so a link someone copies
  // and shares on does not credit the post that brought the first person. Every other part of the address is left as it was.
  var UTM = {}; try { var q = new URLSearchParams(location.search), got = false;
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function(k){ var v = q.get(k); if(v != null){ got = true; q.delete(k); if(v) UTM[k] = v.toLowerCase().replace(/[^a-z0-9_.-]/g, '').slice(0, 60); } });
    if(got){ sessionStorage.setItem('bs_utm', JSON.stringify({s: sid(), u: UTM})); var qs = q.toString(); history.replaceState(history.state, '', location.pathname + (qs ? '?' + qs : '') + location.hash); }
    else { var sv = JSON.parse(sessionStorage.getItem('bs_utm') || 'null'); if(sv && sv.s === sid()) UTM = sv.u || {}; } } catch(e){ UTM = {}; }
  function send(ev, props){ try { if(off()) return; var u = uid(), p = {distinct_id: u || did, $session_id: sid(), $current_url: location.origin + path + (location.hash && !/[@=]/.test(location.hash) ? location.hash : ''), $pathname: path, $host: location.host,
      $referrer: ref || '$direct', $referring_domain: refDom, $screen_width: screen.width, $screen_height: screen.height, $viewport_width: innerWidth, $lib: 'betsweep', $process_person_profile: !!u,
      $device_id: did, $raw_user_agent: ua.slice(0, 500), $device_type: dev, $os: os, $browser: br, in_app: app};
    for(var t in UTM) p[t] = UTM[t];
    for(var k in props) p[k] = props[k]; if(u) p.$anon_distinct_id = did;
    fetch('https://us.i.posthog.com/i/v0/e/', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json'}, body: JSON.stringify({api_key: 'phc_xU3dRCFYRPrj7oazEdJToPqFXVfprtqV2cBFZsQmh9i3', event: ev, properties: p, timestamp: new Date().toISOString()})}).catch(function(){}); } catch(e){} }
  send('$pageview', {});
  // a tap names the control, never what anyone typed or posted: the button's own label (cut short), its id / data- name, and a link's path on this site
  document.addEventListener('click', function(e){ var el = e.target && e.target.closest && e.target.closest('a,button,[role="button"],summary,label'); if(!el || el.__bsNudged || el.closest('.bd,.post .take,textarea,input')) return;
    var d = [].filter.call(el.attributes || [], function(a){ return /^data-/.test(a.name); }).map(function(a){ return a.name.slice(5); }).slice(0, 4).join(','), h = el.getAttribute('href') || '';
    var lab = (el.getAttribute('aria-label') || (el.matches('.msg *, .soc #feed *') ? '' : el.textContent) || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    send('tap', {el: el.tagName.toLowerCase(), id: el.id || null, data: d || null, label: lab || null, href: /^\//.test(h) ? h.replace(/[?#].*$/, '') : (h ? (h.match(/^https?:\/\/([^\/]+)/) || [])[1] || null : null)}); }, true);
  addEventListener('pagehide', function(){ send('$pageleave', {}); });
  // 12/22 (owner picked "Record it from every visitor" for real-phone page speed): one '$web_vitals' event per page view, named and
  // shaped the way PostHog's own script sends it, so its Web vitals tab reads it. Numbers only - how long this page took to answer,
  // paint and finish loading on this device - never what is on the page. LCP, CLS and INP are sent where the browser measures them
  // (most iPhones before iOS 26 give first paint and the load times only). Sent once: when the page is hidden or left, or 12 seconds
  // after it finished loading, whichever comes first.
  (function(){ var P = window.performance; if(!P || !P.getEntriesByType) return; var v = {lcp: 0, cls: 0, inp: 0}, sent = false;
    function ob(type, fn, extra){ try { var o = {type: type, buffered: true}; for(var k in (extra || {})) o[k] = extra[k]; new PerformanceObserver(function(l){ l.getEntries().forEach(fn); }).observe(o); } catch(e){} }
    ob('largest-contentful-paint', function(e){ v.lcp = e.startTime; });
    ob('layout-shift', function(e){ if(!e.hadRecentInput) v.cls += e.value; });
    ob('event', function(e){ if(e.interactionId && e.duration > v.inp) v.inp = e.duration; }, {durationThreshold: 40});
    function go(){ if(sent) return; var n = P.getEntriesByType('navigation')[0]; if(!n || !(n.responseStart > 0)) return; sent = true;
      var fcp = 0; try { P.getEntriesByType('paint').forEach(function(e){ if(e.name === 'first-contentful-paint') fcp = e.startTime; }); } catch(e){}
      var p = {ttfb_ms: Math.round(n.responseStart), dcl_ms: Math.round(n.domContentLoadedEventEnd || 0) || null, load_ms: Math.round(n.loadEventEnd || 0) || null, nav_type: n.type || null,
               html_kb: n.transferSize ? Math.round(n.transferSize / 1024) : null, net: (navigator.connection && navigator.connection.effectiveType) || null};
      if(fcp) p.$web_vitals_FCP_value = Math.round(fcp);
      if(v.lcp) p.$web_vitals_LCP_value = Math.round(v.lcp);
      if(window.PerformanceObserver && (PerformanceObserver.supportedEntryTypes || []).indexOf('layout-shift') >= 0) p.$web_vitals_CLS_value = Math.round(v.cls * 10000) / 10000;
      if(v.inp) p.$web_vitals_INP_value = Math.round(v.inp);
      send('$web_vitals', p); }
    document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'hidden') go(); });
    addEventListener('pagehide', go);
    function later(){ setTimeout(go, 12000); }
    if(document.readyState === 'complete') later(); else addEventListener('load', later);
  })();
  // 12/11: named events, so a FanDuel tap says which slip and sport it came from (the 'tap' above only knows the button's words).
  // Only what is already printed on the page is sent: the slip's short-link code, its public name, its price and the sport. Never
  // anything typed, never what a share or copy contained - only the betsweep.co page it pointed at.
  window.bsTrack = function(ev, props){ send(ev, props || {}); };
  // 12/22 (owner: "Please work on ALL items"; the 12/22 sheet's row 66): saves are counted. A save is a new record at the end of a
  // saved-slips list, made in the last few seconds (an account sync bringing older slips is not). slip_save = the record read back
  // from the browser; slip_save_failed = the browser refused the write or did not keep it (private mode, some in-app browsers).
  // Sent: where it was saved from, how many legs, which sports, a shared link's code. Never the legs, the name, a stake or a price.
  // My BetSweep sends saved_slip_seen when that slip is looked at again later (mehome.py), which closes the loop.
  try { var SETC = Storage.prototype.setItem, arr = function(v){ try { var b = JSON.parse(v); return Array.isArray(b) ? b : []; } catch(e){ return []; } };
    Storage.prototype.setItem = function(k, v){ var rec = null, n0 = 0, r;
      try { if(this === window.localStorage && (k === 'bs_xslips' || /^bs_slips_w\d+$/.test(k))){ var b = arr(v), z = b[b.length - 1]; n0 = arr(this.getItem(k)).length;
        if(z && b.length > n0 && Date.now() - (+(z.placed || z.saved) || 0) < 15000) rec = z; } } catch(e){}
      var tell = function(ok){ try { var sp = []; (rec.legs || []).forEach(function(l){ var q = (l && l.sp) || 'nfl'; if(sp.indexOf(q) < 0) sp.push(q); }); if(!sp.length) sp = ['nfl'];
        window.bsSaveLast = {t: Date.now(), ok: ok}; send(ok ? 'slip_save' : 'slip_save_failed', {from: rec.from || (rec.placed ? 'placed' : 'slip'), legs: (rec.legs || rec.keys || []).length, sports: sp.sort().join('+'), code: rec.code || null}); } catch(e){} };
      try { r = SETC.apply(this, arguments); } catch(err){ if(rec) tell(false); throw err; }
      if(rec){ var kept = 0; try { kept = arr(this.getItem(k)).length; } catch(e){} tell(kept > n0); }
      return r; }; } catch(e){}
  var SP = path.match(/^\/(nba|cbb|nhl|mlb|cfb|epl|bundesliga|laliga|seriea|mls|ligue1|ucl|europa|conference|facup|carabao|copadelrey|dfbpokal|coppaitalia)(\/|$)/), sport = SP ? SP[1] : 'nfl';
  var pageCode = (path.match(/^\/b\/([a-z0-9-]+)\/$/i) || [])[1] || null, pageName = pageCode ? document.title.replace(/\s*·\s*BetSweep\s*$/, '') : null;
  // 12/31: a bet on the reader's OWN slip is not a tap on a house slip. The Parlay Builder's "Your slip" step has the house strip inside it,
  // so its buttons took the strip's first code, and the betslip drawer over a /b/ page took that page's. A house card inside is still itself.
  var OWN = '#slip,.ezbar,#bslip,.bslip,.bsdr,.bsdrov';
  function slipOf(el){ var mine = !!(el && el.closest && el.closest(OWN) && !el.closest('article')), o = {slip: mine ? null : pageCode, slip_name: mine ? null : pageName, odds: null}, box = el;
    for(var i = 0; box && box !== document.body && i < 8; i++, box = box.parentElement){
      if(!mine && !o.slip && box.querySelector){ var s = box.querySelector('[data-url*="/b/"],[data-copy*="/b/"],a[href^="/b/"]'); if(s){ var mm = (s.getAttribute('data-url') || s.getAttribute('data-copy') || s.getAttribute('href') || '').match(/\/b\/([a-z0-9-]+)/i); if(mm) o.slip = mm[1]; } }
      if(!mine && !o.slip_name && box.querySelector){ var t = box.querySelector('[data-name]'); if(t) o.slip_name = (t.getAttribute('data-name') || '').slice(0, 60); }
      if(o.odds === null && box.getAttribute && box.getAttribute('data-odds')) o.odds = +box.getAttribute('data-odds') || null;
      if(box.matches && box.matches('article,.promo,.leg,.lg,li,.card,section,aside')) break; }
    return o; }
  document.addEventListener('click', function(e){ var a = e.target && e.target.closest && e.target.closest('a[href]'); if(!a) return;
    // 12/31: tgnudge.py holds a slip's sportsbook tap behind its sheet and stops the event before it gets here, then taps the link again
    // when the book opens. That second tap was skipped as "already counted", so no bet sent through the sheet was ever a book_tap (all 9
    // from 12/28 to 12/30). It is counted now, once: a tap that did get here first is not counted again.
    if(a.__bsNudged && Date.now() - (a.__bsBk || 0) < 18e5) return; a.__bsBk = a.__bsNudged ? 0 : Date.now();
    var bk = (a.getAttribute('href') || '').match(/^https?:\/\/[^\/]*(fanduel|draftkings|betmgm|caesars|espnbet|fanatics|bet365|hardrock|betrivers)\./i) || (a.getAttribute('href') || '').match(/^(hardrock):\/\//i); if(!bk) return;   /* 12/29: a Hard Rock parlay is an app link (hardrock://betslip/...), and none of those taps were counted */
    var o = slipOf(a), tc = window.bsTails && window.bsTails.code(a); if(tc) o.slip = tc;   /* 12/30: the Riding now strip and Tailgate posts were sent with no slip */
    var pm = (a.textContent || '').match(/([+-]\d{3,6})/); if(pm) o.odds = +pm[1];
    o.book = bk[1].toLowerCase(); o.sport = sport; o.kind = (a.closest('.sweep') || /^daily sweep/i.test(o.slip_name || '')) ? 'sweep' : (a.classList.contains('fdb') ? 'leg' : 'slip');
    send('book_tap', o); }, true);
  // a share or a copy: which betsweep.co page it pointed at (null for copied text without a link), and how
  function shared(how, d){ var t = typeof d === 'string' ? d : (d && (d.url || d.text)) || '', m = String(t).match(/betsweep\.co(\/[a-z0-9\/_-]*)?/i);
    send('share', {method: how, target: m ? (m[1] || '/') : null, sport: sport}); }
  try { if(n.share){ var sh0 = n.share.bind(n); n.share = function(d){ shared('native', d); return sh0(d); }; } } catch(e){}
  try { if(n.clipboard && n.clipboard.writeText){ var cw0 = n.clipboard.writeText.bind(n.clipboard); n.clipboard.writeText = function(t){ shared('copy', t); return cw0(t); }; } } catch(e){}
  // the Daily Sweep card seen (half of it on screen), once per card per page; a Daily Sweep's own /b/ page counts as seen on load
  function sweeps(){ try { if(pageCode && /^daily sweep/i.test(pageName || '')) send('sweep_viewed', {slip: pageCode, where: 'slip page', sport: sport});
    if(!window.IntersectionObserver) return; var io = new IntersectionObserver(function(es){ es.forEach(function(x){ if(!x.isIntersecting) return; io.unobserve(x.target);
      var o = slipOf(x.target.querySelector('.swshare,a[href^="/b/"]') || x.target); send('sweep_viewed', {slip: o.slip, day: x.target.getAttribute('data-day') || null, result: x.target.getAttribute('data-res') || null, where: path === '/' ? 'today' : path, sport: sport}); }); }, {threshold: 0.5});
    [].forEach.call(document.querySelectorAll('article.promo.sweep'), function(el){ io.observe(el); }); } catch(e){} }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sweeps); else sweeps();
  // sign-in: once per account per device. A sign_up is an account made in the last 24 hours (the first deploy also sends one
  // sign_in for each device that is already signed in).
  document.addEventListener('bs-account', function(e){ var u = e.detail && e.detail.user; if(!u || !u.id) return;
    try { if(localStorage.getItem('bs_an_si') === u.id) return; localStorage.setItem('bs_an_si', u.id); } catch(x){ return; }
    var age = u.created_at ? Date.now() - Date.parse(u.created_at) : NaN, fr = null;
    try { var f = JSON.parse(localStorage.getItem('bs_si_from') || 'null'); if(f && Date.now() - f.t < 864e5) fr = f.from; localStorage.removeItem('bs_si_from'); } catch(x){}
    send(age >= 0 && age < 864e5 ? 'sign_up' : 'sign_in', {from: fr}); });
  // Sentry: errors only
  window.sentryOnLoad = function(){ try { Sentry.init({sendDefaultPii: false, tracesSampleRate: 0, replaysSessionSampleRate: 0, replaysOnErrorSampleRate: 0, environment: 'production',
    beforeSend: function(ev){ try { var u = uid(); ev.user = u ? {id: u} : undefined; if(ev.request && ev.request.url) ev.request.url = ev.request.url.replace(/[?#].*$/, ''); } catch(x){} return ev; }}); } catch(e){} };
  // 12/24 (audit): Sentry had not recorded one error in 90 days and nothing had ever proved it could. betsweep.co/how/#errtest (any page that keeps its hash; the home page clears it) throws one
  // named error after the loader is in, so the owner can open that address once and see it arrive in Sentry. Nothing else reads the hash.
  if(/^#errtest$/i.test(location.hash)) addEventListener('load', function(){ setTimeout(function(){ throw new Error('BetSweep error tracking test (' + path + ')'); }, 1500); });
  var sc = document.createElement('script'); sc.src = 'https://js.sentry-cdn.com/c990af49cd4bf0cee9b57d945a12af03.min.js'; sc.crossOrigin = 'anonymous'; sc.async = true; document.head.appendChild(sc);
}catch(e){} })();

(function(){var L=[].slice.call(document.querySelectorAll('.pk li')),n=0;L.forEach(function(x){if(+x.getAttribute('data-ko')<=Date.now())x.hidden=true;else n++});
if(L.length&&!n){document.querySelector('.pk').hidden=true;document.getElementById('none').hidden=false}})();
