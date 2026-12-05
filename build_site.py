#!/usr/bin/env python3
"""BetSweep static site assembler — v2026-10-14.
Takes the built pages in ./out (after render_images.py) and lays out a deployable static site in ./site:
  site/index.html + site/img/                 this week's boards
  site/season/index.html + site/season/img/   season receipt
  site/receipts/week<W>/index.html + img/     weekly receipts (every out/results-week*.html present)
  site/receipts/index.html                    list of receipts (from in/archive.json + what is on disk)
  site/CNAME, favicon.png, og.png, 404.html
Cross-links to the claude.ai artifacts are rewritten to site paths; each page gets a full HTML document wrapper
with social-preview tags (the artifact viewer adds that wrapper itself; a plain host does not).
usage: python3 build_site.py [domain=betsweep.co]
"""
import os, re, json, glob, shutil, base64, html, time as _time, datetime as _dt
_BUILD_T0 = _time.time()   # rechrome.py (end of this file) leaves every page written after this moment alone
import account as ACCT
import fantasy_nav as _FN   # the section tabs (bsTabs) for the week pages
import ask as ASK   # owner 11/11: Ask BetSweep lives in the menu of every page (form, styles and script in ask.py)
BIGGER_CSS = """
/* bigger text, less gutter (users: "text is a little small") - phones use the full width, everything scales up ~10% */
@media (max-width:760px){
 body{margin:0 !important;padding-left:5px !important;padding-right:5px !important}
 body > :not(.sitenav):not(.apptabs):not(script):not(style):not(.bsdlg):not(.hero):not(.installbar):not(.slipwrap){zoom:1.1}
}
/* owner 10/23 (betslip "stuck" mid-screen with the tab bar): iOS Safari zooms the page in when a form field under 16px gets focus (the
   builder search box, the filter dropdowns, the slip-name box were 13px) and stays zoomed, so the fixed tab bar and slip sit mid-screen.
   16px fields on touch screens stop the zoom. */
@media (pointer:coarse){ input:not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea{font-size:16px !important} }
@media (min-width:761px){
 body > :not(.sitenav):not(.apptabs):not(script):not(style):not(.bsdlg):not(.hero):not(.installbar):not(.slipwrap){zoom:1.06}
}
@media (max-width:760px){.hero{min-height:0 !important;aspect-ratio:1600/640 !important;background-size:100% auto !important;background-position:center 50% !important}}

"""
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); SITE = os.path.join(HERE, "site"); IN = os.path.join(HERE, "in")
import sys
DOMAIN = sys.argv[1] if len(sys.argv) > 1 else "betsweep.co"; BASE = f"https://{DOMAIN}"
POSTS_DIR = sys.argv[2] if len(sys.argv) > 2 else None   # folder of images the owner uploaded (repo /posts); newest first by name
ART = {"RTTqiN3sdMHGgojimQ9hZv": "/boards/", "A7tt7rCuMgVvwSqBm9A7Pv": "/season/", "J4Lagt8tbuaLYnDfZfaVZt": "/receipts/week5/", "FQVqm3BhG4BfMPd63tRQRa": "/build/", "EbpLXvGQWy6MoybbFsjxNY": "/team/", "EKtgfWz91Q8ckuPuxfmak4": "/firsttd/", "W4L5R482imAeJhDxUHDMPF": "/dfs/"}
try:   # archive tab maps week -> receipt artifact url; rewrite those to /receipts/week<W>/
    for r in json.load(open(os.path.join(IN, "archive.json")))["values"][1:]:
        if len(r) >= 3 and "claude.ai/artifact/" in str(r[2]) and str(r[0]).strip():
            ART[r[2].rstrip("/").split("/")[-1]] = f"/receipts/week{int(float(r[0]))}/"
except Exception: pass

if os.path.isdir(SITE): shutil.rmtree(SITE)
os.makedirs(SITE)
exec(open(os.path.join(HERE, "brand.py")).read())   # LOGO (b64 png)
open(os.path.join(SITE, "favicon.png"), "wb").write(base64.b64decode(LOGO))
try:   # 11/10 (deep dive): the tab icon was the full 96 KB logo on every first visit; 96 px covers every place it is drawn (logo.png stays full size)
    from PIL import Image as _FavIm
    import io as _favio
    _fav = _FavIm.open(_favio.BytesIO(base64.b64decode(LOGO))).convert("RGBA").resize((96, 96), _FavIm.LANCZOS)
    _fav.save(os.path.join(SITE, "favicon.png"), optimize=True)
except Exception as _e: print("note: favicon kept at full size:", _e)
open(os.path.join(SITE, "wordmark.png"), "wb").write(base64.b64decode(WORDMARK))
open(os.path.join(SITE, "wordmark-ink.png"), "wb").write(base64.b64decode(WORDMARK_INK))
open(os.path.join(SITE, "CNAME"), "w").write(DOMAIN + "\n")
# link-preview card (texts, X, iMessage): cream header look, wordmark + swoosh, tagline, red rule
def make_og(path):
    import io
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630; im = Image.new("RGB", (W, H), "#efe9da"); d = ImageDraw.Draw(im)
    wm = Image.open(io.BytesIO(base64.b64decode(WORDMARK_INK))).convert("RGBA")
    a = wm.getchannel("A"); a.paste(0, (0, 0, int(wm.width * 0.08), int(wm.height * 0.5))); wm.putalpha(a)   # stray specks left of the B
    tw = 940; wm = wm.resize((tw, round(wm.height * tw / wm.width)), Image.LANCZOS)
    y = (H - wm.height) // 2 - 40; im.paste(wm, ((W - tw) // 2, y), wm)
    try: f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 34)
    except Exception: f = ImageFont.load_default()
    tag = "P I C K S .   D A T A .   E D G E .   S W E E P ."
    tw2 = d.textlength(tag, font=f); d.text(((W - tw2) / 2, y + wm.height + 46), tag, fill="#4a5260", font=f)
    d.rectangle([0, H - 18, W, H], fill="#d7332a")
    im.save(path, optimize=True)
make_og(os.path.join(SITE, "og.png"))

# ---- installable app (PWA): icons, manifest, service worker, iOS meta ----
def make_icons():
    import io
    from PIL import Image
    logo = Image.open(io.BytesIO(base64.b64decode(LOGO))).convert("RGBA")
    os.makedirs(os.path.join(SITE, "app"), exist_ok=True)
    for size in (192, 512):
        im = Image.new("RGBA", (size, size), "#141a24"); lg = logo.resize((int(size * 0.82), int(size * 0.82)), Image.LANCZOS)
        im.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2)); im.convert("RGB").save(os.path.join(SITE, "app", f"icon-{size}.png"))
        # maskable: safe zone is the inner 80%, so the mark sits smaller on a full-bleed background
        mk = Image.new("RGBA", (size, size), "#141a24"); lg2 = logo.resize((int(size * 0.6), int(size * 0.6)), Image.LANCZOS)
        mk.alpha_composite(lg2, ((size - lg2.width) // 2, (size - lg2.height) // 2)); mk.convert("RGB").save(os.path.join(SITE, "app", f"maskable-{size}.png"))
    ap = Image.new("RGBA", (180, 180), "#141a24"); lg3 = logo.resize((148, 148), Image.LANCZOS); ap.alpha_composite(lg3, (16, 16)); ap.convert("RGB").save(os.path.join(SITE, "apple-touch-icon.png"))
make_icons()
MANIFEST = {"name": "BetSweep", "short_name": "BetSweep", "description": "NFL projections priced against FanDuel: matchup boards, parlay builder, live tracker, receipts.",
            "start_url": "/?source=app", "scope": "/", "display": "standalone", "orientation": "portrait", "background_color": "#141a24", "theme_color": "#d7332a", "lang": "en-US",
            "icons": [{"src": "/app/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/app/icon-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "/app/maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"}, {"src": "/app/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "shortcuts": [{"name": "Today", "url": "/", "icons": [{"src": "/app/icon-192.png", "sizes": "192x192"}]}, {"name": "Live", "url": "/live/"}, {"name": "Parlay Builder", "url": "/build/"}, {"name": "Matchup Boards", "url": "/boards/"}],
            "categories": ["sports"]}
open(os.path.join(SITE, "manifest.webmanifest"), "w").write(json.dumps(MANIFEST, indent=1))
SW_VERSION = _dt.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%Y%m%d%H%M") if "_dt" in globals() else __import__("datetime").datetime.now().strftime("%Y%m%d%H%M")
SW = r'''// BetSweep service worker: app shell cached for instant open; pages are network-first so the data is always this build's,
// with the last good copy served when the connection drops (stadium wifi). Version: __V__
var V = 'bs-__V__', SHELL = ['/', '/boards/', '/build/', '/live/', '/social/', '/team/', '/firsttd/', '/teasers/', '/beat/', '/teams/', '/dossier/', '/dfs/', '/receipts/', '/season/', '/player/', '/stocks/', '/usage/', '/benefits/', '/guide/', '/offline.html', '/wordmark.png', '/wordmark-ink.png', '/favicon.png', '/logo.png', '/banner.jpg', '/app/icon-192.png'];
self.addEventListener('install', function(e){ e.waitUntil(caches.open(V).then(function(c){ return Promise.all(SHELL.map(function(u){ return c.add(u).catch(function(){}); })); }).then(function(){ return self.skipWaiting(); })); });
self.addEventListener('activate', function(e){ e.waitUntil(caches.keys().then(function(ks){ return Promise.all(ks.filter(function(k){ return k !== V; }).map(function(k){ return caches.delete(k); })); }).then(function(){ return self.clients.claim(); })); });
self.addEventListener('fetch', function(e){
  var req = e.request; if(req.method !== 'GET') return;
  var url = new URL(req.url);
  if(url.origin !== location.origin) return;   // ESPN, fonts, FanDuel links: straight to the network
  // 11/5: hourly files (risk notes, price moves) must not be pinned for a whole build. 12/4 (caching audit): nor any build file in JSON -
  // /b/slip.json and /b/slipbk.json (the betslip's prices and book links) were served cache-first, so a phone kept the first copy it
  // fetched until this worker was replaced, and the page that found the new worker still drew from the old copy: fresh page, old prices.
  // A page that asks to revalidate (no-cache) gets the network too.
  if(url.pathname.indexOf('/data/') === 0 || /\.json$/.test(url.pathname) || req.cache === 'no-store' || req.cache === 'reload' || req.cache === 'no-cache'){
    e.respondWith(fetch(req).then(function(r){ if(r && r.ok){ var copy = r.clone(); caches.open(V).then(function(c){ c.put(req, copy); }); } return r; }).catch(function(){ return caches.match(req); })); return; }
  if(req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')){
    e.respondWith(fetch(req).then(function(r){ if(r && r.ok){ var copy = r.clone(); caches.open(V).then(function(c){ c.put(req, copy); }); } return r; })
      .catch(function(){ return caches.match(req).then(function(r){ return r || caches.match('/offline.html'); }); }));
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
'''.replace("__V__", SW_VERSION)
open(os.path.join(SITE, "sw.js"), "w").write(SW)
open(os.path.join(SITE, "account.js"), "w").write(ACCT.ACCOUNT_JS + __import__("slipclash").CLASH_JS)   # owner 11/24: two lines of one player's market on the slip (slipclash.py) - every page loads this file
open(os.path.join(SITE, "import.js"), "w").write(__import__("slipimport").IMPORT_JS)   # owner 11/1: FanDuel screenshot import on /me/ (slipimport.py)
open(os.path.join(SITE, "risk.js"), "w").write(__import__("risk").js())   # owner 11/1: live injury / weather / owner-note layer (risk.py)
open(os.path.join(SITE, "offline.html"), "w").write('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BetSweep · offline</title><style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#141a24;color:#f1e8d8;font-family:"IBM Plex Sans",system-ui,sans-serif;text-align:center;padding:24px}img{width:260px;max-width:80vw}p{color:#a9a294;line-height:1.5}a{color:#f1e8d8}</style></head><body><div><img src="/wordmark.png" alt="BetSweep"><p>You are offline and this page was not saved yet.<br>The pages you opened before are still available from the menu.</p><p><a href="/">Try again</a></p></div></body></html>')

open(os.path.join(SITE, ".nojekyll"), "w").write("")

NAV_ITEMS = [("/", "Home"), ("/boards/", "Matchup Boards"), ("/build/", "Parlay Builder"), ("/player/", "Players"), ("/live/", "Live"), ("/social/", "Social"), ("/team/", "Fantasy"), ("/usage/", "Usage"), ("/trade/", "Trade"), ("/firsttd/", "First TD"), ("/dfs/", "DFS"), ("/receipts/", "Receipts"), ("/season/", "Season")]
# owner 10/30: "start grouping pages in the menu ... Fantasy and then it drops down to teams, trade, and dfs. Group like pages"
# owner 11/10 9:33 PM: "make the organization of the pages more optimized where they are in the menu." Until then Betting was one list of
# thirteen pages in the order they were built. The groups now follow what a visitor is doing: reading the week's games, making a bet,
# playing along, looking a player up, running a fantasy team, checking the record. No group is longer than eight, the most-used page
# of each is first, and every page that left the home page that night (Model's Best, the slate, the news desk, the trade desk) has a
# line here. NAV_GROUPS is also what /all/ ("Every page") is written from - one list, so the two cannot drift.
# owner 11/11 12:15 AM: "Can ask betsweep just be on the Menu? I'd want this on the menu of every page ... Also put theme in My Betsweep
# rather than the menu. Put short view access just on the home page not in the menu." So the menu is Ask BetSweep (a box, ask.py), Today
# and the six groups. The Theme switch is a card on /me/ (account.me_page). The Short view is reached from the home page's own button
# (build_today.py #tdsimple) and from nowhere else: no line here, no door in NEXT, no entry on /all/.
# owner 11/28 9:25 AM: "Can we make the menu organization a little better. Add folders if you have to just make everything optimized a
# bit better". What was wrong: Betting was one folder of ten pages - the picks the model makes and the tools for a slip of your own in
# one list - and First TD sat with the games while Either-or TDs sat with the bets. Now seven folders, none longer than six, each
# named for what the visitor is doing and led by its most-used page:
#   Games (read the week) / Picks (what the model likes) / Slip tools (build and check your own) / Players / Fantasy / Play / Results
# NAV_SUM is the line a phone shows under a shut folder's name, so nobody has to open four folders to find a page; it sits beside the
# list it describes and a folder without one fails the build. My BetSweep is the second line of a phone's menu (it was the last).
# 12/4 (licensing review; the owner chose "Add a Data sources section"): /how/#data names every outside source with its license. Results
# already has six lines (the cap below), so the /how/ line says it holds the sources and every page's footer links straight to #data.
NAV_GROUPS = [("/", "Today", None),
              (None, "Games", [("/boards/", "Matchup Boards", "One board per game"), ("/dossier/", "Game previews", "The read before the bet"), ("/news/", "News desk", "Who is out, limited or back"), ("/live/", "Live", "Your legs vs the box score"), ("/scripts/", "Game scripts", "Which legs each ending helps"), ("/moves/", "Market moves", "Prices moving since the build")]),
              (None, "Picks", [("/best/", "Model's Best", "The week's edges in one list"), ("/mismatches/", "Mismatch Board", "The overs that beat the price"), ("/trends/", "Trend check", "Hot streaks against the price"), ("/firsttd/", "First TD", "Who scores first"), ("/pairs/", "Either-or TDs", "Two names, one leg"), ("/hunches/", "Hunches", "Matchups, streaks, weather")]),
              (None, "Slip tools", [("/build/", "Parlay Builder", "Every prop, priced"), ("/sweep/", "Sweep my slip", "A verdict from a screenshot"), ("/shop/", "Line shop", "Same leg, better price"), ("/boost/", "Boost finder", "The best slip for a boost"), ("/teasers/", "Teaser finder", "6, 6.5 and 7 points, priced"), ("/me/#import", "Import FanDuel slips", "From screenshots, 12 at a time")]),
              (None, "Players", [("/player/", "All players", "Lines, hit rates, game logs"), ("/teams/", "Teams", "Stats, results, box scores"), ("/stocks/", "Stock Market", "Who is rising, in graphs"), ("/usage/", "Usage trends", "Rising and falling roles"), ("/benefits/", "Who benefits", "When a starter is out"), ("/watch/", "Watchlist", "Your starred players this week")]),
              (None, "Fantasy", [("/team/", "My team", "Start / sit, Sleeper import"), ("/team/compare/", "Who should I start?", "Compare players for your flex"), ("/trade/", "Trade calculator", "Rest-of-season values"), ("/targets/", "Trade desk", "Buy low, sell high"), ("/playoffs/", "Playoff schedule", "Soft matchups, Weeks 14-18"), ("/dfs/", "DFS", "Lineup builder")]),
              (None, "Play", [("/social/", "Social", "Slips people posted this week"), ("/messages/", "Messages", "DMs, group chats, the Lounge"), ("/beat/", "Beat the model", "Your five vs its five"), ("/survivor/", "Survivor planner", "Your pick, and who to save")]),
              (None, "Results", [("/receipts/", "Receipts", "Every week, graded"), ("/season/", "Season", "The running record"), ("/badbeats/", "Missed by one", "The week's bad beats"), ("/how/", "How BetSweep picks", "Method, record, data sources"), ("/guide/", "How to read BetSweep", "Colors, ranks, edge"), ("/all/", "Every page", "The whole site on one screen")])]
NAV_SUM = {"Games": "Boards, previews, news, live, scripts, moves", "Picks": "Model's Best, mismatches, trends, TD scorers, hunches", "Slip tools": "Builder, Sweep my slip, line shop, boosts", "Players": "Every player and team, stocks, usage",
           "Fantasy": "My team, start or sit, trades, DFS", "Play": "Social, Messages, Beat the model, Survivor", "Results": "Receipts, the season, how it works"}
assert all(t in NAV_SUM for _p, t, k in NAV_GROUPS if k) and all(len(k) <= 6 for _p, t, k in NAV_GROUPS if k), "a menu folder has no summary line, or runs past six pages"

# ---- where to next (owner 11/10 9:33 PM: "make sure all of the pages are more fluid and make more sense moving from one to the next").
# Every page ended at the disclaimer; the only way on was the menu. Each page now closes with up to three doors to the pages a visitor
# on THIS page most plausibly wants next (research -> build -> check -> track -> results). Longest matching prefix wins; a page with
# no entry (the home page, the legal pages, /all/) gets no strip.
NEXT = {
 "/boards/": [("/build/", "Parlay Builder", "Turn these boards into a slip"), ("/trends/", "Trend check", "Who is on a run, against the price"), ("/best/", "Model's Best", "The week's edges in one list")],
 "/mismatches/": [("/build/", "Parlay Builder", "Turn these into a slip"), ("/trends/", "Trend check", "Who is on a run, against the price"), ("/boards/", "This week's boards", "Every game, every leg")],   # 11/28: each board has its own Preview button now; the door goes to Trend check
 "/dossier/": [("/boards/", "Matchup Boards", "Every player's lines for the game"), ("/build/", "Parlay Builder", "Build the slip"), ("/news/", "News desk", "What moved the numbers")],
 "/news/": [("/benefits/", "Who benefits", "Where the work goes when a starter sits"), ("/usage/", "Usage trends", "Rising and falling roles"), ("/boards/", "Matchup Boards", "See it in the lines")],
 "/best/": [("/build/?best=1", "Open them in the builder", "Every Model's Best leg, ready to add"), ("/boards/", "Matchup Boards", "The full read on each game"), ("/season/", "How it has graded", "Every week, in public")],
 "/trends/": [("/build/", "Parlay Builder", "Price the ones you kept"), ("/best/", "Model's Best", "The week's edges in one list"), ("/news/", "News desk", "Who is out, limited or back")],
 "/short/": [("/best/", "Model's Best", "More picks, with the numbers"), ("/boards/", "Matchup Boards", "The full read on each game"), ("/live/", "Live", "Track it once it kicks off")],
 "/watch/": [("/player/", "Players", "Star more players"), ("/build/", "Parlay Builder", "Build the slip"), ("/me/", "My BetSweep", "Your slips and record")],
 "/scripts/": [("/build/", "Parlay Builder", "Build the slip for that script"), ("/dossier/", "Game previews", "The read before the bet"), ("/boards/", "Matchup Boards", "One board per game")],
 "/moves/": [("/build/", "Parlay Builder", "Price the slip"), ("/shop/", "Line shop", "The same leg at a better price"), ("/news/", "News desk", "What moved the numbers")],
 "/build/": [("/sweep/", "Sweep my slip", "A verdict before you place it"), ("/shop/", "Line shop", "The same leg at a better price"), ("/live/", "Live", "Track it once it kicks off")],
 "/sweep/": [("/build/", "Parlay Builder", "Fix it or build another"), ("/shop/", "Line shop", "The same leg at a better price"), ("/live/", "Live", "Track it once it kicks off")],
 "/firsttd/": [("/pairs/", "Either-or TDs", "Two scorers, one leg"), ("/build/", "Parlay Builder", "Add a scorer to a slip"), ("/boards/", "Matchup Boards", "The full read on each game")],
 "/pairs/": [("/firsttd/", "First TD", "Who scores first"), ("/build/", "Parlay Builder", "Add a scorer to a slip"), ("/boost/", "Boost finder", "Make a boost count")],
 "/teasers/": [("/boost/", "Boost finder", "Make a boost count"), ("/shop/", "Line shop", "The same leg at a better price"), ("/build/", "Parlay Builder", "Spreads and totals are in there too")],
 "/hunches/": [("/build/", "Parlay Builder", "Build a slip from a hunch"), ("/boards/", "Matchup Boards", "The whole game in one card"), ("/best/", "Model's Best", "The week's edges in one list")],
 "/boost/": [("/shop/", "Line shop", "The same leg at a better price"), ("/sweep/", "Sweep my slip", "Check the slip before you place it"), ("/build/", "Parlay Builder", "Build it yourself")],
 "/shop/": [("/boost/", "Boost finder", "Make a boost count"), ("/build/", "Parlay Builder", "Three books on every leg"), ("/best/", "Model's Best", "The week's edges in one list")],
 "/live/": [("/me/", "My BetSweep", "Your slips, record and bankroll"), ("/receipts/", "Receipts", "How every week graded"), ("/badbeats/", "Missed by one", "The week's bad beats")],
 "/me/": [("/live/", "Live", "Your legs against the box score"), ("/build/", "Parlay Builder", "Build the next one"), ("/beat/", "Beat the model", "Your five against its five")],
 "/beat/": [("/survivor/", "Survivor planner", "Your pick, and who to save"), ("/social/", "Social", "Slips people posted this week"), ("/best/", "Model's Best", "What the model would take")],
 "/survivor/": [("/boards/", "Matchup Boards", "One board per game"), ("/beat/", "Beat the model", "Your five against its five"), ("/teasers/", "Teaser finder", "Spreads moved your way")],
 "/messages/": [("/social/", "Social", "Slips people posted this week"), ("/build/", "Parlay Builder", "Build a slip to share"), ("/live/", "Live", "Sweat it with the box score")],
 "/social/": [("/build/", "Parlay Builder", "Build a slip to post"), ("/beat/", "Beat the model", "Your five against its five"), ("/live/", "Live", "Track what you tailed")],
 "/player/": [("/usage/", "Usage trends", "Rising and falling roles"), ("/benefits/", "Who benefits", "When a starter is out"), ("/teams/", "Teams", "Stats, results, box scores")],
 "/teams/": [("/player/", "Players", "Lines, hit rates, game logs"), ("/boards/", "Matchup Boards", "One board per game"), ("/usage/", "Usage trends", "Rising and falling roles")],
 "/usage/": [("/benefits/", "Who benefits", "When a starter is out"), ("/player/", "Players", "Lines, hit rates, game logs"), ("/targets/", "Trade desk", "Buy low, sell high")],
 "/stocks/": [("/usage/", "Usage trends", "Whose role is growing or shrinking"), ("/targets/", "Trade desk", "Buy low, sell high"), ("/player/", "Players", "Lines, hit rates, game logs")],
 "/benefits/": [("/usage/", "Usage trends", "Rising and falling roles"), ("/news/", "News desk", "Who is out, limited or back"), ("/build/", "Parlay Builder", "Price the backup's legs")],
 "/team/compare/": [("/team/", "My team", "Start / sit for the whole roster"), ("/trade/", "Trade calculator", "Rest-of-season values"), ("/targets/", "Trade desk", "Buy low, sell high")],
 "/team/": [("/team/compare/", "Who should I start?", "Two players, one call"), ("/trade/", "Trade calculator", "Rest-of-season values"), ("/dfs/", "DFS", "Lineup builder")],
 "/playoffs/": [("/team/", "My team", "Start / sit, Sleeper import"), ("/targets/", "Trade desk", "Buy low, sell high"), ("/trade/", "Trade calculator", "Rest-of-season values")],
 "/trade/": [("/targets/", "Trade desk", "Buy low, sell high"), ("/team/", "My team", "Start / sit for the whole roster"), ("/usage/", "Usage trends", "Rising and falling roles")],
 "/targets/": [("/trade/", "Trade calculator", "Price the whole offer"), ("/usage/", "Usage trends", "Rising and falling roles"), ("/team/", "My team", "Start / sit for the whole roster")],
 "/dfs/": [("/team/", "My team", "Season-long start / sit"), ("/player/", "Players", "Lines, hit rates, game logs"), ("/boards/", "Matchup Boards", "Totals and scripts")],
 "/receipts/": [("/season/", "Season", "The running record"), ("/badbeats/", "Missed by one", "The week's bad beats"), ("/how/", "How BetSweep picks", "The method and the record")],
 "/season/": [("/receipts/", "Receipts", "Week by week"), ("/how/", "How BetSweep picks", "The method and the record"), ("/boards/", "This week's boards", "What the model says now")],
 "/badbeats/": [("/receipts/", "Receipts", "Every week, graded"), ("/sweep/", "Sweep my slip", "Find the weak leg first"), ("/boards/", "This week's boards", "What the model says now")],
 "/how/": [("/guide/", "How to read BetSweep", "Colors, ranks, edge"), ("/season/", "Season", "The running record"), ("/best/", "Model's Best", "Start with the picks")],
 "/guide/": [("/best/", "Model's Best", "Start with the picks"), ("/boards/", "Matchup Boards", "One board per game"), ("/how/", "How BetSweep picks", "The method and the record")],
 "/api/": [("/how/", "How BetSweep picks", "The method and the record"), ("/all/", "Every page", "The whole site on one screen")],
 "/sports/": [("/nba/", "NBA", "Every NBA page"), ("/epl/", "Premier League", "Every soccer page"), ("/cfb/", "College Football", "Game lines")],
}
def next_strip(path):
    _sk = _SPP.sport_of(path)
    if _sk:   # a sport's own page: the next three pages of that sport's menu (12/1), never the NFL's
        doors = _SPP.next_doors(_sk, path)
        return ('<nav class="nx" aria-label="Where to next"><h2>Where to next</h2><div class="nxl">'
                + "".join(f'<a href="{h}"><b>{html.escape(t)}</b><small>{html.escape(d)}</small></a>' for h, t, d in doors) + '</div></nav>\n') if doors else ""
    key = max((k for k in NEXT if path.startswith(k)), key=len, default=None)
    if not key or path == "/": return ""
    return ('<nav class="nx" aria-label="Where to next"><h2>Where to next</h2><div class="nxl">'
            + "".join(f'<a href="{h}"><b>{html.escape(t)}</b><small>{html.escape(d)}</small></a>' for h, t, d in NEXT[key]) + '</div></nav>\n')

NAV_CSS = """<style>""" + ACCT.ACCOUNT_CSS + BIGGER_CSS + """
.sitenav{position:sticky;top:0;z-index:60;margin-left:calc(-1 * var(--bs-inset,0px));margin-right:calc(-1 * var(--bs-inset,0px));margin-top:calc(-1 * var(--bs-top,0px));padding-top:env(safe-area-inset-top,0px);background:#efe9da;border-bottom:3px solid #d7332a;font-family:'Barlow Condensed','IBM Plex Sans',system-ui,sans-serif;box-shadow:0 2px 14px rgba(0,0,0,.25)}
.sitenav .in{max-width:1360px;margin:0 auto;padding:0 16px;display:flex;align-items:center;gap:14px;min-height:50px}
.sitenav .brand{display:inline-flex;align-items:center;text-decoration:none;padding:7px 0}
.sitenav .brand img{height:32px;width:auto;display:block}
.sitenav .brand img.cream{display:none}
.sitenav .msgb{margin-left:8px !important;position:relative;text-decoration:none} .sitenav .msgb + .menu{margin-left:8px} .sitenav .msgb .mbd{position:absolute;top:-7px;right:-8px;min-width:19px;height:19px;padding:0 5px;border-radius:10px;background:#d7332a;color:#fff;font:700 11.5px/19px system-ui,sans-serif;text-align:center;box-sizing:border-box;box-shadow:0 0 0 2px #efe9da} .sitenav .msgb .mbd[hidden]{display:none}
.sitenav .srch{margin-left:auto;display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;border:1.5px solid #141a24;border-radius:8px;background:none;color:#141a24;cursor:pointer;flex:none} .sitenav .srch:hover{background:#141a24;color:#efe9da} .sitenav .srch + .menu{margin-left:8px}
.bssrch{position:fixed;inset:0;z-index:200;background:rgba(15,20,28,.72);display:none;align-items:flex-start;justify-content:center;padding:max(10px,env(safe-area-inset-top)) 10px 10px} .bssrch.open{display:flex}
.bssrch .box{width:100%;max-width:560px;background:#efe9da;color:#141a24;border-radius:14px;box-shadow:0 20px 60px rgba(0,0,0,.45);overflow:hidden;font-family:'IBM Plex Sans',system-ui,sans-serif}
.bssrch .row{display:flex;align-items:center;gap:8px;padding:10px 10px 8px;border-bottom:1px solid #d9d2c0} .bssrch input{flex:1;font:inherit;font-size:17px;padding:10px 12px;border:1.5px solid #141a24;border-radius:8px;background:#fff;color:#141a24;min-width:0} .bssrch input:focus{outline:none;border-color:#d7332a;box-shadow:0 0 0 3px rgba(215,51,42,.22)} .bssrch .x{font:inherit;font-size:20px;background:none;border:0;color:#5b6473;padding:6px 10px;cursor:pointer}
.bssrch ul{list-style:none;margin:0;padding:4px 0;max-height:min(60vh,520px);overflow:auto} .bssrch li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;align-items:center;padding:0}
.bssrch li a.pl{display:block;padding:10px 14px;text-decoration:none;color:#141a24;font-weight:600;font-size:15px;line-height:1.2} .bssrch li a.pl small{display:block;color:#5b6473;font-weight:500;font-size:12px;margin-top:2px}
.bssrch li .go{display:flex;gap:6px;padding-right:10px} .bssrch li .go a{text-decoration:none;font-family:'Barlow Condensed','IBM Plex Sans',sans-serif;font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;border:1px solid #c9c1ad;border-radius:6px;padding:6px 8px;color:#141a24;white-space:nowrap}
.bssrch li.on a.pl,.bssrch li a.pl:hover{background:#e6dfcc} .bssrch .hint{padding:8px 14px 12px;color:#5b6473;font-size:12.5px}
@media (max-width:760px){
  .top .mast{padding-block:8px 4px;gap:8px} .top .mast img{display:none} .top .mast h1{font-size:22px;gap:2px} .top .mast h1 small{font-size:10.5px;letter-spacing:.14em} .top .mast p{display:none} .top .nav{padding-block:0 8px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch} .top .nav::-webkit-scrollbar{display:none}
  .top .nav a{white-space:nowrap;flex:none}
  /* 11/17 (page pass): the title now scrolls away with the page and only the chip row sticks. Until now the title was hidden on the way
     down and shown again on the way up, which changed the page's height each time; browsers that do not anchor scroll (iOS Safari)
     moved the content about 50px under the reader's thumb whenever the direction changed. */
  .top{display:contents}
  .top .mast{background:var(--bg)}
  .top .nav{position:sticky;top:calc((53px + env(safe-area-inset-top,0px)) / 1.1);z-index:5;background:var(--bg);border-bottom:1px solid var(--line);margin-bottom:18px;padding-top:6px}
  .top .nav:empty{display:none}
  .top .nav:not(:has(a + a)){position:static;border-bottom:0;margin-bottom:10px}   /* a lone back link is not worth pinning (trade page) */
}
@media (min-width:761px){
  /* desktop: the sticky page header is up to 197px tall (logo, title, paragraph, slate chips); scrolling down keeps title + chips only */
  body.bs-scrolled .top .mast p,body.bs-scrolled .top .mast img{display:none} body.bs-scrolled .top .mast{padding-block:6px 0} body.bs-scrolled .top .mast h1{font-size:22px} body.bs-scrolled .top .mast h1 small{display:none}
}
/* deep links (#g-X / #lv-X / #box-X / a boards card) land below the sticky chrome instead of under it */
.gcard,.lg2,.tdgame,[id^="box-"],.player .sec,.pcard{scroll-margin-top:140px}
@media (min-width:761px){ .gcard,.lg2,.tdgame,[id^="box-"]{scroll-margin-top:230px} }
.sitenav .tabs{display:flex;gap:4px;margin-left:auto;align-items:center;padding:0;border:0;background:none}
.sitenav .tabs a{color:#4a5260;text-decoration:none;font-weight:700;font-size:15px;letter-spacing:.05em;text-transform:uppercase;padding:14px 10px 11px;border-bottom:3px solid transparent;margin-bottom:-3px}
.sitenav .tabs a:hover{color:#141a24}
.sitenav .tabs a.on{color:#141a24;border-bottom-color:#d7332a}
@media (max-width:1180px){ .sitenav .tabs{gap:0} .sitenav .tabs a{font-size:13.5px;padding:14px 7px 11px;letter-spacing:.04em} }
/* 10/30: Players + Usage made 13 tabs - tighter between 1100 and 1420, the menu button below 1100 */
.sitenav .dd{position:relative;display:flex;align-items:stretch}
.sitenav .ddb{font:inherit;color:#4a5260;font-weight:700;font-size:15px;letter-spacing:.05em;text-transform:uppercase;background:none;border:0;border-bottom:3px solid transparent;margin-bottom:-3px;padding:14px 10px 11px;cursor:pointer;display:inline-flex;align-items:center;gap:5px}
.sitenav .ddb i{font-style:normal;font-size:10px;transition:transform .15s}
.sitenav .dd.open .ddb{color:#141a24} .sitenav .dd.on .ddb{color:#141a24;border-bottom-color:#d7332a}
@media (hover:hover){ .sitenav .dd:hover .ddb{color:#141a24} .sitenav .dd:hover .ddm{display:flex} .sitenav .dd:hover .ddb i{transform:rotate(180deg)} }
/* 11/11: the last group is no longer the right-most thing in the row (the ask box follows it), so its list opens under it like the others */
.sitenav .ddm{display:none;position:absolute;top:100%;left:0;z-index:80;min-width:230px;flex-direction:column;background:#efe9da;border:1px solid #d9d1bf;border-top:3px solid #d7332a;border-radius:0 0 8px 8px;box-shadow:0 14px 30px rgba(0,0,0,.28);padding:6px 0}
.sitenav .dd.open .ddm{display:flex}
.sitenav .dd.open .ddb i{transform:rotate(180deg)}
.sitenav .ddm a{display:block;padding:9px 16px !important;border:0 !important;margin:0 !important;text-transform:none !important;letter-spacing:.01em !important;font-size:16px !important;color:#141a24 !important}
.sitenav .ddm a small{display:block;font-family:'IBM Plex Sans',system-ui,sans-serif;font-weight:500;font-size:12px;color:#5d6676;letter-spacing:0;margin-top:1px}
.sitenav .ddm a:hover,.sitenav .ddm a.on{background:#e4ddcb} .sitenav .ddm a.on{box-shadow:inset 3px 0 0 #d7332a}
.sitenav .ddh{display:none}
/* 11/28: a folder's name and, on a phone, one line of what is inside it (shown while the folder is shut) */
.sitenav .ddb .ddl b{font-weight:inherit} .sitenav .ddb .dds{display:none}
.sitenav .tabs .mme{order:8}
@media (max-width:1240px){
  .sitenav .tabs .mme{order:0}
  .sitenav .ddb .ddl{display:flex;flex-direction:column;gap:1px;min-width:0}
  .sitenav .ddb .dds{display:block;font-family:'IBM Plex Sans',system-ui,sans-serif;font-weight:500;font-size:12.5px;letter-spacing:0;text-transform:none;color:#5d6676;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .sitenav .dd.open .ddb .dds{display:none}
  .sitenav .dd:not(.open) .ddb{padding-top:10px;padding-bottom:10px}   /* two lines in the room one and a half took */
  .sitenav .dd{display:block;border-bottom:1px solid #d9d1bf}
  .sitenav .ddb{display:flex;width:100%;justify-content:space-between;align-items:center;text-align:left;padding:13px 18px;font-size:17px;border:0;margin:0;color:#4a5260}
  .sitenav .dd.on .ddb{color:#141a24;box-shadow:inset 4px 0 0 #d7332a} .sitenav .ddb i{font-size:12px}
  .sitenav .ddm{display:none;position:static;box-shadow:none;border:0;border-radius:0;padding:0 0 6px;min-width:0;background:#e9e2d0}
  .sitenav .dd.open .ddm{display:flex}
  .sitenav .ddm a{padding:10px 18px 10px 30px !important;border-bottom:1px solid #ddd5c2 !important;font-size:16px !important}
  .sitenav .ddm a:last-child{border-bottom:0 !important}
  /* no overflow-x:clip on .sitenav: iOS Safari clipped the dropdown to the header box (owner 11/5, blank menu) */ .sitenav.open .tabs{z-index:75} .sitenav .tabs{max-height:calc(100vh - 70px);overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain}
}
.sitenav .menu{display:none;margin-left:auto;font:inherit;font-weight:700;font-size:14px;letter-spacing:.06em;text-transform:uppercase;color:#141a24;background:none;border:1.5px solid #141a24;border-radius:4px;padding:6px 10px;cursor:pointer}
@media (max-width:1240px){
  .sitenav .menu{display:inline-flex;align-items:center;gap:6px}
  .sitenav .tabs{display:none;position:absolute;left:0;right:0;top:100%;flex-direction:column;align-items:stretch;gap:0;padding:0;background:#efe9da;border-bottom:3px solid #d7332a;box-shadow:0 12px 30px rgba(0,0,0,.35)}
  .sitenav.open .tabs{display:flex}
  .sitenav .tabs a{display:block;text-align:left;padding:13px 18px;border-bottom:1px solid #d9d1bf;font-size:17px;margin-bottom:0}
  .sitenav .tabs a.on{border-left:4px solid #d7332a;border-bottom-color:#d9d1bf}
  .top{top:calc(50px + env(safe-area-inset-top,0px))}
}
/* 11/4: phones zoom page content 1.1x (BIGGER_CSS), so a 50px sticky offset lands at 55px and a 2px strip of page showed between the
   site nav (53px) and the page header; the offset is set in pre-zoom units */
@media (max-width:760px){ .top{top:calc((53px + env(safe-area-inset-top,0px)) / 1.1)} }
@media (display-mode: standalone){ .sitenav .in{min-height:54px} }
/* app tab bar: the installed app and phones get bottom tabs like a native app; the top menu stays for everything else */
.apptabs{display:none;position:fixed;left:0;right:0;bottom:0;z-index:70;background:#141a24;border-top:1px solid #2a3240;padding:6px 4px calc(6px + env(safe-area-inset-bottom));box-shadow:0 -6px 20px rgba(0,0,0,.35)}
.apptabs a{flex:1;display:flex;flex-direction:column;align-items:center;gap:3px;color:#a9a294;text-decoration:none;font-family:'Barlow Condensed','IBM Plex Sans',system-ui,sans-serif;font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;padding:4px 0}
.apptabs a svg{width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
@media (hover:none){ .apptabs a:active{transform:scale(.94)} button:active{transform:scale(.98)} }
.apptabs a.on{color:#fff} .apptabs a.on svg{stroke:#d7332a}
/* 11/28: the tab under the finger answers at once (the page it opens takes over a moment later) */
.apptabs a.go{color:#fff} .apptabs a.go svg{stroke:#d7332a} .apptabs:has(a.go) a.on:not(.go){color:#a9a294} .apptabs:has(a.go) a.on:not(.go) svg{stroke:currentColor}
/* owner 11/28 9:59 AM ("Your book first"): html[data-book] is the book picked on My BetSweep. Its button leads wherever a leg or a slip
   offers the three; on a single leg's row it takes the wide place and the words and FanDuel the short one - when the leg has that book
   at all (a leg it does not price keeps FanDuel as it was). FanDuel's price stays the reference on the card either way. */
html[data-book="dk"] .bks > a.dkb,html[data-book="hr"] .bks > a.hrb,html[data-book="dk"] .acts.books3 > a.dk,html[data-book="hr"] .acts.books3 > a.hr{order:-1}
html[data-book="dk"] .play .foot .bks > a.dkb::before,html[data-book="hr"] .play .foot .bks > a.hrb::before{content:"Add to ";white-space:pre}
html[data-book="dk"] .play .foot .bks:has(> a.dkb) > a.fdb,html[data-book="hr"] .play .foot .bks:has(> a.hrb) > a.fdb{font-size:0;flex-grow:1}
html[data-book="dk"] .play .foot .bks:has(> a.dkb) > a.fdb::before,html[data-book="hr"] .play .foot .bks:has(> a.hrb) > a.fdb::before{content:"FD";font-size:12.5px}
html[data-book="dk"] .play .foot .bks > a.dkb,html[data-book="hr"] .play .foot .bks > a.hrb{flex-grow:1.8}
@media (max-width:760px){ .dfs .mt{font-size:12px} .apptabs{display:flex} body{padding-bottom:calc(64px + env(safe-area-inset-bottom))} :root{--bs-tabs:calc(64px + env(safe-area-inset-bottom))} .slipwrap,.bslip{bottom:var(--bs-tabs)} .dfs .mbar{bottom:calc(var(--bs-tabs) + 12px)} }
@media (display-mode: standalone){ .apptabs{display:flex} body{padding-bottom:calc(64px + env(safe-area-inset-bottom))} .sitenav .menu{display:inline-flex} :root{--bs-tabs:calc(64px + env(safe-area-inset-bottom))} .slipwrap,.bslip{bottom:var(--bs-tabs)} .dfs .mbar{bottom:calc(var(--bs-tabs) + 12px)} }
.installbar{display:none;align-items:center;gap:10px;max-width:1360px;margin:10px auto 0;padding:10px 14px;background:#141a24;color:#f1e8d8;border-radius:8px;font-family:'IBM Plex Sans',system-ui,sans-serif;font-size:13px}
.installbar.show{display:flex} .installbar b{font-family:'Barlow Condensed',sans-serif;font-size:15px;letter-spacing:.04em;text-transform:uppercase}
.installbar button{margin-left:auto;font:inherit;font-weight:700;color:#141a24;background:#f1e8d8;border:0;border-radius:4px;padding:6px 12px;cursor:pointer} .installbar .x{margin-left:0;background:none;color:#a9a294;font-size:18px;padding:0 6px}
/* 11/5 (owner: "header you can't see log out and zooms are weird"): signed in, the header row (wordmark + search + Menu + My BetSweep + Out) was 478px of
   non-shrinking content on a 390px phone, so iOS laid the page out at 478px and zoomed out - every page looked small and Out was off-screen.
   The row may never exceed the viewport: the wordmark shrinks, the account button is the avatar alone, nothing wraps or overflows. */
/* 11/5 evening (owner: "I liked it better when it said My BetSweep in the header"): the pill keeps its words; to fit 390px the Menu button is the
   icon alone and Out moves into the menu panel (account.py adds "Sign out" there). */
@media (max-width:560px){ .sitenav .in{flex-wrap:nowrap;min-width:0;gap:8px;padding:0 10px} .sitenav .brand{min-width:0;flex:0 1 auto} .sitenav .brand img{height:26px;max-width:100%;object-fit:contain}
  .sitenav .srch{width:36px;height:36px;flex:none} .sitenav .menu{flex:none;width:40px;height:36px;padding:0;justify-content:center;font-size:0;gap:0} .sitenav .menu svg,.sitenav .menu i,.sitenav .menu span{font-size:18px}
  .sitenav .acct{flex:none;gap:4px;margin-right:0} .sitenav .acct a.me{font-size:11.5px;padding:4px 9px 4px 4px;white-space:nowrap} .sitenav .acct a.me i{width:20px;height:20px;line-height:20px;margin-right:5px}
  .sitenav .acct button.out{display:none} }
/* the open menu scrolls inside the screen (it used to run under the bottom tabs with no way to reach the last items) */
@media (max-width:1240px){ .sitenav .tabs{max-height:calc(100vh - 56px - env(safe-area-inset-top,0px) - var(--bs-tabs,0px));max-height:calc(100dvh - 56px - env(safe-area-inset-top,0px) - var(--bs-tabs,0px));overflow-y:auto;overscroll-behavior:contain}
  .sitenav .tabs .mout{color:#b8261d} }
/* 11/11: on a wide screen the header already has the Out button, so the menu's own "Sign out" line (added for phones 11/5) is not a
   ninth tab; and no tab wraps to two lines when the row is tight */
@media (min-width:1241px){ .sitenav .tabs .mout{display:none} .sitenav .tabs > a,.sitenav .ddb{white-space:nowrap} }
@media (min-width:1241px) and (max-width:1400px){ .sitenav .in{gap:10px} .sitenav .srch{width:34px;height:34px} .sitenav .msgb{margin-left:6px !important} .sitenav .tabs > a,.sitenav .ddb{padding-left:7px;padding-right:7px;letter-spacing:.03em} }   /* 11/30: room for the Messages button with the signed-in pill */
""" + ASK.CSS + """</style>
"""

BRAND_CSS = """<style>
/* ===== BetSweep brand layer (11/5) - one control system and one heading system for every page; loads after the page's own CSS ===== */
:root{--brush:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 8'%3E%3Cpath d='M1.5 5.2C10 2.6 18 2.2 27 3.4c7 1 14 2.6 21 1.6 4-.6 7-1.9 10-2.9' fill='none' stroke='%23d7332a' stroke-width='3.4' stroke-linecap='round'/%3E%3Cpath d='M3 6.4c9-1.3 17-2 26-1 7 .8 13 2 19 1.1' fill='none' stroke='%23d7332a' stroke-width='1.5' stroke-linecap='round' opacity='.8'/%3E%3C/svg%3E");--ctl:'Barlow Condensed','IBM Plex Sans',system-ui,sans-serif}
/* the brushed red stroke under a section title (the board's "PICKS. DATA." dash) */
.brush{position:relative;padding-bottom:12px} .brush::after{content:"";position:absolute;left:0;bottom:0;width:54px;height:8px;background:var(--brush) no-repeat left center/100% 100%}
/* segmented controls: builder view tabs, live Picks / Every leg, players position filter, usage/benefits chips */
.tabs .tab,.seg button,.pos button,.usg .tabs button,.bnf .tabs button{font:inherit;font-family:var(--ctl);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase;display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:36px;padding:0 14px;border-radius:8px;border:1.5px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;line-height:1}
body .tabs .tab.on,body .seg button.on,body .pos button.on,body .usg .tabs button.on,body .bnf .tabs button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.seg{display:inline-flex;gap:6px;background:none;border:0;padding:0}
/* primary action = red; secondary = outline; both in the control face */
.dfs .btn:not(.sec),.tc .lg .go,.tdlive,a.pri.solid,.bsbtn{font:inherit;font-family:var(--ctl);font-weight:700;font-size:14px;letter-spacing:.05em;text-transform:uppercase;display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 16px;border-radius:8px;border:1.5px solid var(--red);background:var(--red);color:#fff;cursor:pointer;text-decoration:none}
.dfs .btn.sec,.rfr,.tdshare,.altbtn,.bsbtn.sec{font:inherit;font-family:var(--ctl);font-weight:700;font-size:13.5px;letter-spacing:.05em;text-transform:uppercase;display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:36px;padding:0 14px;border-radius:8px;border:1.5px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none}
.rfr:hover,.tdshare:hover,.altbtn:hover,.dfs .btn.sec:hover{border-color:var(--red)}
/* inputs */
.lvbar input,.pd input,.tc input[type=text],.slform input,.bslip .namebox input{font:inherit;font-size:16px;min-height:42px;padding:8px 12px;border:1.5px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
.lvbar input:focus,.pd input:focus,.tc input[type=text]:focus,.slform input:focus{outline:none;border-color:var(--red);box-shadow:0 0 0 3px color-mix(in srgb,var(--red) 22%,transparent)}
/* status pills stay pills; everything else squares off at 8px */
.tdlinks a,.fdgo,.bslip .acts button,.bslip .acts a,.acts button,.acts a.fd,.lg a.fd{border-radius:8px}
/* page titles and section titles on the pages that carry their own CSS (usage, who-benefits, social, how-to guide, receipts) */
.uw h1,.soc h1,.sp h1,.gd h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;letter-spacing:-.01em;line-height:1}
.uw h2,.gd h2{letter-spacing:.01em;text-transform:none;font-size:19px} .gd h2{font-size:22px;margin:0 0 10px;padding-bottom:12px;position:relative} .gd h2::after{content:"";position:absolute;left:0;bottom:0;width:54px;height:8px;background:var(--brush) no-repeat left center/100% 100%}
/* ===== 11/10 evening (owner 9:33-9:41 PM): pages that lead into each other, and the phone pass ===== */
/* a section title with one "see all" pill on its right (home page: Model's Best, Best parlay, News, Track record) */
.sech{display:flex;align-items:flex-start;justify-content:space-between;gap:10px} .sech .t{min-width:0}
.seeall{flex:none;margin-top:3px;font-family:var(--ctl);font-weight:700;font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);text-decoration:none;border:1.5px solid var(--line);border-radius:999px;padding:5px 12px;white-space:nowrap;background:var(--card)} .seeall:hover{border-color:var(--red)}
/* "Where to next": up to three doors at the foot of every page (build_site.py NEXT) */
.nx{max-width:1360px;margin:30px auto 0;padding:0 16px} .nx h2{margin:0 0 8px;font-family:var(--ctl);font-weight:700;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.nxl{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:8px}
.nxl a{display:flex;flex-direction:column;gap:2px;text-decoration:none;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:10px;padding:11px 36px 11px 14px;position:relative}
.nxl a::after{content:"";position:absolute;right:15px;top:50%;width:8px;height:8px;border-right:2px solid var(--red);border-top:2px solid var(--red);transform:translateY(-50%) rotate(45deg)}
.nxl a:hover{border-color:var(--red)} .nxl b{font-family:var(--ctl);font-weight:700;font-size:17px;letter-spacing:.01em;line-height:1.15} .nxl small{color:var(--mute);font-size:12.5px;line-height:1.3}
/* the same doors as a directory grid (home page "Where to next", /all/) */
.nxl.doors{grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}
/* the long introduction under a page title folds to three lines on a phone (app script adds .bsclamp and the More button) */
.bsmore{display:none}
@media (max-width:760px){
  .bsclamp{display:-webkit-box !important;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden} .bsclamp.two{-webkit-line-clamp:2;margin-bottom:4px}
  /* 12/1 audit: the button was its own text, 29 x 22px - under the 24px floor for a tap target on nine pages. Same look (the red rule is an
     underline now), a 49 x 40px box to hit; the negative margins keep it where it sat. */
  .bsmore{display:inline-block;font:inherit;font-family:var(--ctl);font-weight:700;font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);background:none;border:0;text-decoration:underline;text-decoration-color:var(--red);text-decoration-thickness:2px;text-underline-offset:4px;padding:10px 10px 9px;margin:-8px -10px 3px;cursor:pointer}
  /* 11/17 (page pass): the Season page's report cards open on their titles on a phone (app script adds .bsfold and the tap). The page is
     built on Tuesdays and a reprice does not rebuild it, so the fold lives in the shared sheet and script. */
  .card.calib.bsfold{content-visibility:visible} .card.calib.bsfold > :not(h2){display:none !important} .card.calib.bsfold > h2{margin-bottom:0}
  .card.calib > h2.bsfh{position:relative;padding-right:30px;cursor:pointer} .card.calib > h2.bsfh::after{content:"";position:absolute;right:6px;top:7px;width:8px;height:8px;border-right:2px solid var(--mute);border-bottom:2px solid var(--mute);transform:rotate(45deg)}
  .card.calib:not(.bsfold) > h2.bsfh::after{transform:rotate(225deg);top:11px} .card.calib > h2.bsfh:focus-visible{outline:2px solid var(--red);outline-offset:3px}
  /* phones run a 5px page gutter so cards use the width (BIGGER_CSS). Text that sits straight on the page background - titles,
     introductions, breadcrumbs - was 5px from the glass too. It gets a real margin; the cards keep theirs. */
  .top .mast{padding-left:9px;padding-right:9px}
  .sc > :is(h1,h2,h3,p,.bsmore),.pr > :is(h1,h2,h3,p,.bsmore),.tzw > :is(h1,h2,h3,p,.bsmore),.pd > :is(h1,h2,h3,p,.bsmore),.uw > :is(h1,h2,h3,p,.bsmore),.soc > :is(h1,h2,h3,p,.bsmore),.sp > :is(h1,h2,h3,p,.bsmore),.gd > :is(h1,h2,h3,p,.bsmore),.pp > p.crumb,article.legal > *,p.tag{margin-left:9px !important;margin-right:9px !important}
  .sv{padding-left:9px;padding-right:9px}
  .nx{padding:0;margin-top:24px} .nx h2{margin-left:9px}
  .nxl.doors{grid-template-columns:1fr 1fr} .nxl.doors a{padding:10px 26px 10px 12px} .nxl.doors a::after{right:11px} .nxl.doors b{font-size:16px}
}
/* focus is visible everywhere, in the brand red */
a:focus-visible,button:focus-visible,summary:focus-visible{outline:2px solid var(--red);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms !important;transition-duration:.01ms !important}}
</style>
"""

# ---- 11/5 efficiency pass: one copy of the shared CSS / JS per build instead of 27 KB inlined on every page (and 65 KB of
# template CSS on every template page); self-hosted fonts (no Google Fonts round trip, no third-party request); html2canvas
# self-hosted and loaded on first use instead of 195 KB on every page load. Files land in /s/ with a content hash in the name,
# so the service worker's cache can never serve a stale one. assets/ ships with the generators (gen-overrides).
import hashlib as _hl
_ASSETS = os.path.join(HERE, "assets")
_LATIN = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
_FONTS = [("Barlow", "italic", 800, "barlow-latin-800-italic.woff2"), ("Barlow Condensed", "normal", 500, "barlow-condensed-latin-500-normal.woff2"),
          ("Barlow Condensed", "normal", 600, "barlow-condensed-latin-600-normal.woff2"), ("Barlow Condensed", "normal", 700, "barlow-condensed-latin-700-normal.woff2"),
          ("IBM Plex Sans", "normal", 400, "ibm-plex-sans-latin-400-normal.woff2"), ("IBM Plex Sans", "normal", 500, "ibm-plex-sans-latin-500-normal.woff2"),
          ("IBM Plex Sans", "normal", 600, "ibm-plex-sans-latin-600-normal.woff2")]
FONT_CSS = "".join(f"@font-face{{font-family:'{fam}';font-style:{sty};font-weight:{w};font-display:swap;src:url(/s/fonts/{f}) format('woff2');unicode-range:{_LATIN}}}\n" for fam, sty, w, f in _FONTS) if os.path.isdir(os.path.join(_ASSETS, "fonts")) else ""
def _inner(block, tag):
    i = block.index("<" + tag + ">") + len(tag) + 2; j = block.rindex("</" + tag + ">"); return block[i:j]
def _h(txt): return _hl.md5(txt.encode("utf-8") if isinstance(txt, str) else txt).hexdigest()[:10]
_TPL_CSS = ""
try:
    _t = open(os.path.join(HERE, "template.html"), encoding="utf-8").read(); _TPL_CSS = _t[_t.index("<style>") + 7: _t.index("</style>")]
    if "/*LIVECSS*/" in _TPL_CSS: _TPL_CSS = _TPL_CSS[:_TPL_CSS.index("/*LIVECSS*/")]   # build_boards fills the placeholders after this point; the prefix is identical on every template page
except Exception: _TPL_CSS = ""
# the weekly receipt's scorecard on a phone (foldScore in the shared script): the tab row sits inside the card, and two tiles share a row
SCORE_TABS_CSS = """
/* 11/18: reading pages fold under their section titles, the home page's lower sections sit under tabs, board cards keep their
   fine print folded (app script: foldDoc, homeTabs, tidyBoards - phones only) */
h2.bsdfh{position:relative;padding:10px 30px 10px 0;margin:0;border-top:1px solid var(--line);cursor:pointer}
h2.bsdfh::after{content:"";position:absolute;right:6px;top:50%;width:8px;height:8px;margin-top:-7px;border-right:2px solid var(--mute);border-bottom:2px solid var(--mute);transform:rotate(45deg)}
h2.bsdfh.open::after{transform:rotate(225deg);margin-top:-2px} h2.bsdfh:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.bsdfb[hidden]{display:none} .bsdfb{padding-bottom:8px}
.bsdfall{display:block;margin:0 0 8px auto;min-height:36px;padding:0 12px;font:inherit;font-size:12.5px;color:var(--ink);background:none;border:1px solid var(--line);border-radius:999px;cursor:pointer}
/* board cards on a phone, second pass (app script: tidyBoards). The card is the scorecard it always was; only fine print folds.
   A card not yet scrolled to holds about its real height (the template's 900px guess made thirteen cards look like fourteen screens). */
.card.bstidy:not(.expanded){contain-intrinsic-size:auto 520px}
/* owner 11/28 1:24 AM (screen recording; "make it so the headers don't change size when you click one of the projection/game line buttons
   ... I like the more condensed header"): the top of a board - header, kickoff line, the two view buttons - is one size whether a view is
   open or not. The header is the condensed one an open board had (less padding, the 44px logos, the 32px names); the kickoff line stays
   the short one a shut board had (the stadium's name and a market line that agrees with the model stay folded; a line that DISAGREES
   still shows); the buttons keep the shorter padding. Only what sits under the buttons changes when one is tapped. */
.card.bstidy > .ginfo .bsx, .card.bstidy > .ginfo .wx.r-low small{display:none}
body.compact .card.bstidy:not(.expanded):not(.summary) .hd.hmh{padding-bottom:4px;row-gap:2px}
body.compact .card.bstidy:not(.expanded):not(.summary) .hd.hmh .tm b{font-size:32px}
body.compact .card.bstidy:not(.expanded):not(.summary) .hd.hmh .tm [data-hm]{height:44px}
.card.bstidy.expanded > .ginfo{padding-left:12px;padding-right:12px;border-top:0}
.card.bstidy > .bestslip > *{order:1} .card.bstidy > .bestslip > .lt, .card.bstidy > .bestslip > .bpodds, .card.bstidy > .bestslip > .fdgo{order:0}
.card.bstidy > .bestslip > .bpnum{order:2} .card.bstidy > .bestslip > .bpmore{order:3} .card.bstidy > .bestslip > .bpwork{order:4}
/* the title row is always title, price, "+ Add": the title gives way (it wraps inside its own box) so the button never drops a row */
.card.bstidy > .bestslip > .lt{flex:1 1 0;min-width:0;line-height:1.3} .card.bstidy > .bestslip > .lt > small:first-of-type::before{content:"\\A";white-space:pre} .card.bstidy > .bestslip > .fdgo{min-height:36px;margin-left:0}
.card.bstidy:not(.bsshoot) > .bestslip.bswk:not(.bsopen) > .bpwork{display:none !important}
.card.bstidy > .bestslip.bswk > .bpwork{margin-top:0 !important} .card.bstidy > .bestslip.bswk > .bpwork > b:first-child, .card.bstidy > .bestslip.bswk > .bpwork > b:first-child + br{display:none}
/* shut: the parlay's numbers are one line that ends in "Show the work"; open: the numbers in full, then the reasoning */
.card.bstidy:not(.bsshoot) > .bestslip.bswk:not(.bsopen) > .bpnum{flex:1 1 calc(100% - 132px);min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card.bstidy > .bestslip > .bpmore{flex:none;display:inline-flex;align-items:center;gap:5px;min-height:36px;margin:-6px 0 -6px auto;padding:0 0 0 6px;font:inherit;font-size:12px;font-weight:600;color:var(--ink);background:none;border:0;cursor:pointer;white-space:nowrap}
.card.bstidy > .vbtns{padding:7px 12px !important}
.bestslip > .bpmore i{font-style:normal;color:var(--mute);transition:transform .15s} .bestslip.bsopen > .bpmore i{transform:rotate(180deg)}
.bestslip > .bpmore:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.card.bstidy > .bestslip.bsopen > .bpmore{margin-left:0;padding-left:0}
/* pre-tidy (12/2): the same geometry for a card the pass has not reached yet, while <body> wears 'bspre'. Each rule mirrors one above;
   change them together. A browser without :has() skips the lot and the card settles when the pass runs, as it did before. */
body.bspre section.card[id]:not(.bstidy):has(> .bestslip):not(.expanded){contain-intrinsic-size:auto 520px}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > span:not(.gk):not(.wx):not(.mkt):not(.bsfavt), body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > span.mkt.agree, body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo .wx.r-low small{display:none}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > i:has(+ span:not(.gk):not(.wx):not(.mkt):not(.bsfavt)), body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > i:has(+ span.mkt.agree){display:none}
/* a dot stays only between two pieces that are still showing (the pass's own rule): none after it, or none before it, and it goes */
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > i:not(:has(~ span.gk)):not(:has(~ span.wx)):not(:has(~ span.mkt:not(.agree))), body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .ginfo > i:not(span.gk ~ i):not(span.wx ~ i):not(span.mkt:not(.agree) ~ i){display:none}
body.compact.bspre section.card[id]:not(.bstidy):not(.expanded):not(.summary):has(> .bestslip) .hd.hmh{padding-bottom:4px;row-gap:2px}
body.compact.bspre section.card[id]:not(.bstidy):not(.expanded):not(.summary):has(> .bestslip) .hd.hmh .tm b{font-size:32px}
body.compact.bspre section.card[id]:not(.bstidy):not(.expanded):not(.summary):has(> .bestslip) .hd.hmh .tm [data-hm]{height:44px}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .vbtns{padding:7px 12px !important}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > *{order:1} body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .lt, body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .bpodds, body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .fdgo{order:0} body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .bpnum{order:2} body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .bpwork{order:4}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .lt{flex:1 1 0;min-width:0;line-height:1.3} body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .lt > small:first-of-type::before{content:"\\A";white-space:pre} body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip > .fdgo{min-height:36px;margin-left:0}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip:has(> .bpwork) > .bpwork{display:none !important}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip:has(> .bpwork) > .bpnum{flex:1 1 calc(100% - 132px);min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
body.bspre section.card[id]:not(.bstidy):has(> .bestslip) > .bestslip:has(> .bpwork)::after{content:"Show the work \\25BE";order:3;flex:none;display:inline-flex;align-items:center;min-height:36px;margin:-6px 0 -6px auto;padding:0 0 0 6px;font-size:12px;font-weight:600;color:var(--ink);white-space:nowrap}
/* a picture of a card (.bsshoot, .storyframe) is drawn with everything in it, as before */
.card.bsshoot > .ginfo .bsx, .storyframe .ginfo .bsx{display:revert !important} .card.bsshoot > .ginfo .wx small, .storyframe .ginfo .wx small{display:revert !important}
.card.bsshoot > .bestslip > .bpwork, .storyframe .card.bstidy > .bestslip.bswk:not(.bsopen) > .bpwork{display:block !important} .card.bsshoot > .bestslip > .bpmore, .storyframe .bestslip > .bpmore{display:none !important}
.storyframe .card.bstidy > .bestslip.bswk:not(.bsopen) > .bpnum{flex:0 0 100%;white-space:normal;overflow:visible}
.card.bsshoot > .bestslip > .bpwork > b:first-child, .card.bsshoot > .bestslip > .bpwork > b:first-child + br, .storyframe .bestslip > .bpwork > b:first-child, .storyframe .bestslip > .bpwork > b:first-child + br{display:revert !important}
.hometabs > .fxtabs{margin-top:14px} .hometabs .fxtabs .tab[hidden]{display:none}
@media (prefers-reduced-motion:reduce){ .bestslip > .bpmore i{transition:none} }
/* while a card's picture is drawn (.bsshoot, see the picture buttons in the app script): the card is laid out in full - the image tool
   draws an off-screen copy of the page, where a lazy card (template.html: content-visibility:auto, 900px placeholder) is never "on
   screen", so every picture of a card taller than that was cut off at 992px - and no color-mix() value is left in it */
.card.bsshoot{content-visibility:visible !important} .card.bsshoot table.sc{background-color:var(--chalk) !important}
/* the Story picture is drawn from a 540px frame added to <body>, and every direct child of <body> is zoomed 1.1x (1.06x on wide screens,
   BIGGER_CSS): the card inside came out 594px wide and its right edge was cut off in the picture. The frame is not zoomed. */
body > .storyframe{zoom:1 !important}
@media (max-width:760px){
  .card.scorecard .scbody > .fxtabs{position:static;background:none;border-bottom:0;padding:10px 0 2px;margin:0}
  .card.scorecard .scbody [data-tab] > h3:first-child{margin-top:10px}
  .card.scorecard.bsshoot .scbody [data-tab].fxoff{display:block !important} .card.scorecard.bsshoot .scbody > .fxtabs{display:none !important}
  .storyframe .scbody [data-tab].fxoff{display:block !important} .storyframe .scbody > .fxtabs{display:none !important}
  .card.scorecard .tiles{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px} .card.scorecard .tile{padding:10px 11px} .card.scorecard .tile b{font-size:26px}
  .card.scorecard .tiles > .tile:last-child:nth-child(odd){grid-column:1 / -1}
}
"""
SHARED = {}   # name -> (served path, content)
def _write_shared():
    os.makedirs(os.path.join(SITE, "s", "fonts"), exist_ok=True)
    for fam, sty, w, f in _FONTS:
        src = os.path.join(_ASSETS, "fonts", f)
        if os.path.exists(src): shutil.copy(src, os.path.join(SITE, "s", "fonts", f))
    h2c = os.path.join(_ASSETS, "html2canvas.min.js")
    if os.path.exists(h2c): shutil.copy(h2c, os.path.join(SITE, "s", "html2canvas.min.js"))
    # owner 12/4 9:27 AM, picture of the GB-NO card: "These best parlay legs are a lot bigger than all the other games". The iPhone enlarges
    # text in some blocks on its own (text autosizing) - one card's Best Parlay came out about 1.4x. Turned off everywhere, so a size set in the
    # CSS is the size on the phone (the game-confidence block already had it, 10/31).
    site_css = "html{-webkit-text-size-adjust:100%;text-size-adjust:100%}\n" + FONT_CSS + _inner(NAV_CSS, "style") + "\n" + _inner(BRAND_CSS, "style") + "\n" + _FN.TABS_CSS + SCORE_TABS_CSS
    # team helmets (owner 11/26): the owner's 32 pictures, shipped to /s/hm/ and drawn by one shared rule per team
    import helmets as _HMS
    if os.path.isdir(os.path.join(_ASSETS, _HMS.SET)):   # only the set that is up is shipped (helmets.SET)
        shutil.copytree(os.path.join(_ASSETS, _HMS.SET), os.path.join(SITE, "s", _HMS.SET), dirs_exist_ok=True); site_css += _HMS.css()
        if os.path.isdir(os.path.join(_ASSETS, "wm")): shutil.copytree(os.path.join(_ASSETS, "wm"), os.path.join(SITE, "s", "wm"), dirs_exist_ok=True)
        if os.path.isdir(os.path.join(_ASSETS, "sw")): shutil.copytree(os.path.join(_ASSETS, "sw"), os.path.join(SITE, "s", "sw"), dirs_exist_ok=True)   # owner 11/28 8:15 PM: his name stickers
    import why as _WHY; site_css += _WHY.css()   # 11/27 late: a leg's reasons, a line each (leg cards on Today and Model's Best, the Trend check page)
    import wxfx as _WXFX; site_css += _WXFX.css()   # 11/28: rain, snow or wind across a game header when the kickoff forecast plainly says so
    import psheet as _PSH; site_css += _PSH.SHEET_CSS   # 11/28: the player sheet opens from the search on every page, so its styles and script are site-wide
    # the section tabs ride in the shared script too (11/17): the pages a reprice keeps as they are - the weekly receipts - get
    # their tabs from foldScore() below and have no inline copy. A page that carries its own copy has already defined it.
    app_js = "if(!window.bsTabs){" + _FN.TABS_JS + "}\n" + _inner(APP_JS, "script")
    app_js += "\n" + _PSH.SHEET_JS
    # owner 11/28 9:59 AM ("One betslip that opens anywhere"; "Did you place it?"): slipdrawer.py - the slip as a sheet on every page, with the
    # builder's own maths and link makers lifted into it. It needs the week (the shared slip's key is the week's) and the builder's two files.
    try:
        import slipdrawer as _SDR
        _sdw = int(json.load(open(os.path.join(OUT, "slip_legs.json"))).get("week") or 0)
        if _sdw:
            import sport_slip as _SSX
            site_css += _SDR.DRAWER_CSS + _SDR.slip2_css(); app_js += "\n" + _SSX.XJS + "\n" + _SDR.js(_sdw)   # 12/1: the other sports' legs in the sheet (BSX), then the sheet
    except Exception as _e: print("note: the betslip sheet is not in this build:", _e)
    import peek as _PEEK; site_css += _PEEK.PEEK_CSS; app_js += "\n" + _PEEK.PEEK_JS
    import sports_switch as _SPS; site_css += _SPS.SWITCH_CSS; app_js += "\n" + _SPS.js(); app_js += "\n" + _SPP.menu_js(nav_tabs)     # owner 12/1: the sport switch   # 11/28: a game's Trends and Preview open over the board (the fourth of the six)
    try:   # owner 11/10: anonymous page counts ride in the shared script, only when account.PAGE_COUNTS is on (see account.py)
        import account as _ACCT_HIT; app_js += _ACCT_HIT.hit_js() + _ACCT_HIT.analytics_js()
    except Exception: pass
    for name, txt, ext in (("site", site_css, "css"), ("app", app_js, "js"), ("sp", _SPP.shared_css(), "css")) + ((("tpl", _TPL_CSS, "css"),) if _TPL_CSS else ()):
        fn = f"{name}-{_h(txt)}.{ext}"; open(os.path.join(SITE, "s", fn), "w", encoding="utf-8").write(txt); SHARED[name] = "/s/" + fn
    return SHARED
_H2C_STUB = ('<script>window.html2canvas=window.html2canvas||function(el,o){return (window.__bsh2c||(window.__bsh2c=new Promise(function(res,rej){var s=document.createElement("script");'
             's.src="/s/html2canvas.min.js";s.onload=function(){res(window.html2canvas)};s.onerror=rej;document.head.appendChild(s)}))).then(function(h){return h(el,o)})};</script>')
# owner 11/5: "merge Today and the Home Screen together. Lose the today button and give back the social button" - Today's content is the home page now (the logo goes home)
APP_TABS = [("/", "Today", '<svg viewBox="0 0 24 24"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></svg>'),
            ("/boards/", "Boards", '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 10v10"/></svg>'),
            ("/build/", "Builder", '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/><circle cx="12" cy="12" r="9"/></svg>'),
            ("/live/", "Live", '<svg viewBox="0 0 24 24"><path d="M4 12h3l2-6 4 12 2-6h5"/></svg>'),
            ("/sports/", "NFL", __import__("sports_switch").ICON["nfl"])]
# owner 12/1 1:04 AM ("start working on making the button that changes the whole site to each sport"): the fifth tab is the sport
# switch (sports_switch.py); the Mismatch Board stays in the menu under Picks.
# owner 11/30 8:48 PM: Social and Messages are one place now (Feed | Chats tabs, reached from the header's chat button), which frees
# this slot; it is the Mismatch Board for now. The goal for it: a sports switcher (NBA etc. with everything the NFL side has) once
# those boards are as complete as the NFL's.
# owner 11/15 ("navigation overall ... bring BetSweep to alpha") and 11/16 ("I want people to use social and that be a prominent piece
# to BetSweep ... I'm okay if fantasy is in the menu"): Today, Boards, Builder, Live, Social. Was 11/5: Boards, Builder, Fantasy, Live,
# Social. Fantasy and My BetSweep are in the menu and on /all/.
def apptabs(path):
    # five bottom tabs; Fantasy lights up for every page in the Fantasy group
    def on(p): return path == p or (p != "/" and path.startswith(p)) or (p == "/" and path.startswith(("/today/", "/short/"))) or (p == "/boards/" and path.startswith(("/player/", "/dossier/", "/news/", "/best/")))
    return '<nav class="apptabs" aria-label="app tabs">' + "".join(f'<a href="{p}" class="{"spt " if p == "/sports/" else ""}{"on" if on(p) else ""}">{svg}<span>{t}</span></a>' for p, t, svg in APP_TABS) + '</nav>\n'
APP_JS = r"""<script>
(function(){
  // ---- 11/4 UX audit: three site-wide behaviours ----
  // 1. game deep links: the home page and Today link to /boards/#g-BAL-JAX, the boards card is id="BAL-JAX", the builder's is "g-BAL-JAX" and
  //    the Live page's is "lv-BAL-JAX" - land on the game whichever form the link used
  function landOnHash(){ var h = (location.hash || '').slice(1); if(!h) return; var el = document.getElementById(h);
    if(!el){ var m = h.match(/^(?:g-|lv-|box-|td-)?([A-Z]{2,3}-[A-Z]{2,3})$/); if(!m) return;
      el = ['g-' + m[1], 'lv-' + m[1], 'td-' + m[1], m[1]].map(function(id){ return document.getElementById(id); }).filter(Boolean)[0]; if(!el) return; }
    if(el.classList.contains('gcard') || el.classList.contains('lg2') || el.classList.contains('tdgame')) el.classList.add('open');
    if(el.classList.contains('card')) el.classList.add('expanded');   // boards card (template.html folds .card:not(.expanded) on phones)
    var det = el.querySelector('details'); if(det && el.tagName !== 'DETAILS') det.open = true;
    setTimeout(function(){
      // land just below the sticky chrome as it will look once scrolled (the header compacts on scroll), whatever the page's own margins
      document.body.classList.add('bs-scrolled');
      var nav = document.querySelector('.sitenav'), top = document.querySelector('.top');
      var chips = document.querySelector('.top .nav');   // phones: the chip row sticks on its own (the title scrolls away)
      var chrome = (nav ? nav.getBoundingClientRect().height : 0) + (top && getComputedStyle(top).position === 'sticky' ? top.getBoundingClientRect().height : 0)
                 + (chips && getComputedStyle(chips).position === 'sticky' && !(top && top.getBoundingClientRect().height) ? chips.getBoundingClientRect().height : 0) + 8;
      var y = el.getBoundingClientRect().top + (window.scrollY || 0) - chrome; window.scrollTo(0, Math.max(0, y)); lastY = y; }, 60); }
  window.addEventListener('load', landOnHash); window.addEventListener('hashchange', landOnHash);
  // 1b. 11/10 evening: on a phone the first screen of many pages was the title and eight lines of explanation. An introduction longer
  //     than about three lines folds to three with a "More" button; nothing is removed, and wide screens are untouched.
  function foldIntro(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    [].slice.call(document.querySelectorAll('h1 + p, h1 + .sub, h1 + .lead, h1 + .lede')).forEach(function(p){
      if(p.closest('.sitenav, .top, article, .tdhead, .bssrch, dialog') || p.dataset.fold) return; p.dataset.fold = '1';
      if((p.textContent || '').trim().length < 190) return;
      p.classList.add('bsclamp'); var b = document.createElement('button'); b.type = 'button'; b.className = 'bsmore'; b.textContent = 'More'; b.setAttribute('aria-expanded', 'false');
      b.addEventListener('click', function(){ var open = p.classList.toggle('bsclamp') === false; b.textContent = open ? 'Less' : 'More'; b.setAttribute('aria-expanded', open); });
      p.parentNode.insertBefore(b, p.nextSibling); });
    // 11/17 (page pass, Model's Best): the rule line above a list of picks ran five lines of small print before the first card. One
    // that long folds to two lines, same More button.
    [].slice.call(document.querySelectorAll('main.wk .subt')).forEach(function(p){ if(p.dataset.fold) return; p.dataset.fold = '1';
      if((p.textContent || '').trim().length < 110) return;
      p.classList.add('bsclamp', 'two'); var b = document.createElement('button'); b.type = 'button'; b.className = 'bsmore'; b.textContent = 'More'; b.setAttribute('aria-expanded', 'false');
      b.addEventListener('click', function(){ var open = p.classList.toggle('bsclamp') === false; b.textContent = open ? 'Less' : 'More'; b.setAttribute('aria-expanded', open); });
      p.parentNode.insertBefore(b, p.nextSibling); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldIntro); else foldIntro();
  // 1b. 11/17 (page pass): the Season page is one summary card and seven long report cards - ten phone screens. On a phone each report
  //     card opens on its title and a tap opens it; a link straight to one (#id) arrives with it open. Nothing is removed.
  function foldCards(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    [].slice.call(document.querySelectorAll('section.card.calib')).forEach(function(c){ var h = c.querySelector('h2'); if(!h || h.parentNode !== c || c.dataset.fold) return; c.dataset.fold = '1';
      var open = !!(c.id && location.hash === '#' + c.id); if(!open) c.classList.add('bsfold');
      h.classList.add('bsfh'); h.setAttribute('role', 'button'); h.setAttribute('tabindex', '0'); h.setAttribute('aria-expanded', open ? 'true' : 'false');
      function tog(){ var o = !c.classList.toggle('bsfold'); h.setAttribute('aria-expanded', o ? 'true' : 'false'); }
      h.addEventListener('click', function(e){ if(e.target.closest('a')) return; tog(); });
      h.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); tog(); } }); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldCards); else foldCards();
  // 1c. 11/17 (page pass): a weekly receipt's scorecard is five groups of tiles and tables - six phone screens before the first game.
  //     On a phone it shows one group at a time under a row of tabs (Lines / Posted / Calls / Projections / Games, from the groups the
  //     page has). "Copy card as image" and "Story" still draw the whole card: every group is laid out while the picture is taken.
  function foldScore(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches || !window.bsTabs) return;
    var card = document.querySelector('section.card.scorecard'), sb = card && card.querySelector('.scbody'); if(!sb || sb.dataset.fold) return;
    var kids = [].slice.call(sb.children); if(kids.filter(function(e){ return e.tagName === 'H3'; }).length < 3) return; sb.dataset.fold = '1';
    var NAME = [[/fanduel/i, 'Lines'], [/posted/i, 'Posted'], [/calls/i, 'Calls'], [/projection/i, 'Projections'], [/game by game/i, 'Games']], tabs = [], cur = null;
    kids.forEach(function(el){
      if(el.tagName === 'H3'){ var txt = el.textContent.trim(), lab = txt.split(' ')[0]; NAME.some(function(n){ if(n[0].test(txt)){ lab = n[1]; return true; } return false; });
        cur = document.createElement('div'); cur.setAttribute('data-tab', 'sc' + tabs.length); sb.insertBefore(cur, el); tabs.push({ id: 'sc' + tabs.length, label: lab }); }
      if(cur) cur.appendChild(el); });
    var host = document.createElement('div'); sb.insertBefore(host, sb.firstChild); bsTabs.mount(host, tabs, { root: sb }); }
  // 1d. 11/17: the picture buttons on a card ("Copy card as image", "Story 9:16"). While the page's own handler draws, the card carries
  //     .bsshoot (styles in the shared sheet). Found while testing the scorecard tabs, on the published pages as they were:
  //       - the receipt scorecard's picture failed with "Could not render": the image tool (html2canvas 1.4.1) cannot read the color()
  //         value a browser reports for color-mix(), and the scorecard's tables had one as their background;
  //       - every other card's picture (Season, a receipt's Calls) stopped at 992px: the tool draws an off-screen copy of the page,
  //         where a lazy card is never "on screen" and keeps its 900px placeholder height.
  //     With .bsshoot the card is laid out in full, a folded scorecard shows every group, and its tables take a plain background.
  //     The class comes off when the picture lands, or after 12 seconds.
  document.addEventListener('click', function(e){ var bt = e.target.closest && e.target.closest('button.snap:not(.more)'); if(!bt) return;
    var card = document.getElementById(bt.getAttribute('data-target') || ''); if(!card) return; card.classList.add('bsshoot');
    var mo = null, t = setTimeout(done, 12000); function done(){ card.classList.remove('bsshoot'); if(mo) mo.disconnect(); clearTimeout(t); }
    if(window.MutationObserver){ mo = new MutationObserver(function(ms){ if(ms.some(function(m){ return [].some.call(m.addedNodes, function(n){ return n.classList && n.classList.contains('shotwrap'); }); })) done(); }); mo.observe(card, { childList: true }); } }, true);
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldScore); else foldScore();
  // 1d. 11/18 (owner: "Tighten all of those you listed" - Guide, How, the legal pages, Boards, Home). All on a phone only, nothing removed.
  //   foldDoc: a long reading page opens on its section titles. Each h2 and what follows it (to the next h2) folds under the title; the
  //     first section, and one a link points at (#id), start open; "Open all" undoes it.
  function foldDoc(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    var hs = [].slice.call(document.querySelectorAll('.how > h2, article.legal > h2, .gd > section[id] > h2:first-child')).filter(function(h){ return !h.closest('.card, .fxtabs, .allg') && !h.dataset.fold; });
    if(!/^\/(guide|how|privacy|terms|responsible-gambling)\//.test(location.pathname) || hs.length < 4) return;
    var all = [];
    hs.forEach(function(h, i){ h.dataset.fold = '1'; var body = document.createElement('div'); body.className = 'bsdfb'; var n = h.nextSibling, kids = [];
      while(n && !(n.nodeType === 1 && n.tagName === 'H2')){ kids.push(n); n = n.nextSibling; }
      if(!kids.length) return; h.parentNode.insertBefore(body, kids[0]); kids.forEach(function(k){ body.appendChild(k); });
      var sec = h.parentNode.tagName === 'SECTION' ? h.parentNode : null, id = h.id || (sec && sec.id) || '';
      function set(o){ body.hidden = !o; h.setAttribute('aria-expanded', o ? 'true' : 'false'); h.classList.toggle('open', !!o); }
      h.classList.add('bsdfh'); h.setAttribute('role', 'button'); h.setAttribute('tabindex', '0'); set((i === 0 && !h.closest('article.legal')) || (id && location.hash === '#' + id));   // a legal page keeps its opening summary above the titles
      h.addEventListener('click', function(e){ if(e.target.closest('a')) return; set(body.hidden); });
      h.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); set(body.hidden); } });
      all.push({h: h, body: body, set: set, id: id}); });
    if(!all.length) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'bsdfall'; b.textContent = 'Open all sections';
    b.addEventListener('click', function(){ var shut = all.some(function(x){ return x.body.hidden; }); all.forEach(function(x){ x.set(shut); }); b.textContent = shut ? 'Close all sections' : 'Open all sections'; });
    all[0].h.parentNode.insertBefore(b, all[0].h);
    function toHash(){ var id = (location.hash || '').slice(1); if(!id) return; var el = document.getElementById(id); if(!el) return;
      all.forEach(function(x){ if(x.id === id || x.body.contains(el) || x.h === el){ x.set(true); setTimeout(function(){ el.scrollIntoView({block: 'start'}); }, 30); } }); }
    window.addEventListener('hashchange', toHash); toHash(); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldDoc); else foldDoc();
  //   tidyBoards (11/18, 4:45 PM; owner 3:52 PM: "I don't really like how you have packaged and condensed the parlay builder and the
  //     matchup boards. I think we can make it make a little more sense"). The first pass (foldBoards, 3:08 PM) cut every game card to
  //     its header and one row, "Show the game" - which hid the kickoff, the best parlay and the card's own two buttons behind a third
  //     button. That row is gone. A card is the scorecard it always was: teams and projected score, the kickoff line, Game Script /
  //     Projections, the confidence line, the best parlay with its legs. What folds on a phone is fine print: the stadium, the detail of
  //     calm weather and a spread / total that only repeats the header leave the kickoff line (they are back when the board is opened);
  //     the best parlay's "+ Add" button sits beside its price instead of on a row of its own; the leg-by-leg reasoning opens under
  //     "Show the work", which was a bold label on text that was always showing. Thirteen cards: 11.3 phone screens before, 8 now.
  function tidyBoards(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches) return;
    // board cards only (they carry a best parlay). The first pass matched any card with a kickoff line, so it had also cut the weekly
    // Receipts' game cards down to "Show the game" - nobody asked for that; they are as they were again.
    var cards = [].slice.call(document.querySelectorAll('section.card[id]')).filter(function(c){ return c.querySelector(':scope > .bestslip') && !c.dataset.fold; });
    if(cards.length < 4) return;
    cards.forEach(function(c){ c.dataset.fold = '1'; c.classList.add('bstidy');
      var gi = c.querySelector(':scope > .ginfo');
      if(gi){ var kids = [].slice.call(gi.children).filter(function(el){ return !el.classList.contains('bsfavt'); }),   /* the "Your team" tag (template.html) is not one of the line's pieces: it is never folded and takes no dot */
            shown = function(el){ return el.tagName === 'SPAN' && !el.classList.contains('bsx'); };
        kids.forEach(function(el){ if(el.tagName === 'SPAN' && ((!el.classList.contains('gk') && !el.classList.contains('wx') && !el.classList.contains('mkt')) || (el.classList.contains('mkt') && el.classList.contains('agree')))) el.classList.add('bsx'); });
        // a dot stays only between two pieces that are still showing
        kids.forEach(function(el, i){ if(el.tagName !== 'I') return; var before = false, after = false, k;
          for(k = i - 1; k >= 0; k--){ if(kids[k].tagName === 'I' && !kids[k].classList.contains('bsx')) break; if(shown(kids[k])){ before = true; break; } }
          for(k = i + 1; k < kids.length; k++){ if(shown(kids[k])){ after = true; break; } }
          if(!before || !after) el.classList.add('bsx'); }); }
      var bs = c.querySelector(':scope > .bestslip'), wk = bs && bs.querySelector(':scope > .bpwork');
      if(wk){ var b = document.createElement('button'); b.type = 'button'; b.className = 'bpmore'; b.setAttribute('aria-expanded', 'false'); b.innerHTML = 'Show the work <i aria-hidden="true">▾</i>';
        bs.insertBefore(b, wk); bs.classList.add('bswk');
        b.addEventListener('click', function(ev){ ev.stopPropagation(); var o = !bs.classList.contains('bsopen'); bs.classList.toggle('bsopen', o); b.setAttribute('aria-expanded', o ? 'true' : 'false'); b.firstChild.textContent = o ? 'Hide the work ' : 'Show the work '; }); } }); }
  // 12/2: until this pass has run, a phone's board page wears 'bspre' (written with the page: build_site._TIDY_FIRST) and the stylesheet
  // draws an untidied card with the tidied card's geometry, so nothing moves when the pass lands. Done or not needed, the class comes off.
  function tidyDone(){ try { tidyBoards(); } finally { try { document.body.classList.remove('bspre'); } catch(e){} } }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tidyDone); else tidyDone();
  //   homeTabs: under today's game the home page stacked Model's Best, the best parlay, the news desk and the track record - two
  //     screens. One row of tabs shows one at a time (the choice is kept for the visit; a link to one opens it).
  function homeTabs(){ if(!window.matchMedia || !matchMedia('(max-width:760px)').matches || !window.bsTabs) return;
    if(location.pathname !== '/' && location.pathname !== '/today/') return;
    var want = [['bestt', "Model's Best"], ['parlay', 'Best parlay'], ['tdnewsS', 'News'], ['record', 'Record']], secs = [];
    want.forEach(function(w){ var e = document.getElementById(w[0]); if(e && !e.hidden && e.getClientRects().length) secs.push([e, w]); });
    if(secs.length < 3 || document.getElementById('hometabs')) return;
    var first = secs[0][0], wrap = document.createElement('div'); wrap.id = 'hometabs'; wrap.className = 'hometabs'; first.parentNode.insertBefore(wrap, first);
    var host = document.createElement('div'); wrap.appendChild(host);
    secs.forEach(function(x){ x[0].setAttribute('data-tab', x[1][0]); wrap.appendChild(x[0]); });
    var h = (location.hash || '').slice(1), start = secs.some(function(x){ return x[1][0] === h; }) ? h : null;
    var T = bsTabs.mount(host, secs.map(function(x){ return { id: x[1][0], label: x[1][1] }; }), { root: wrap, key: start ? null : 'bs_tab_home', start: start || secs[0][1][0] });
    // a section the page hides later (the lead parlay once its game has kicked off) gives up its tab
    function prune(){ secs.forEach(function(x){ var bt = host.querySelector('[data-t="' + x[1][0] + '"]'); if(!bt) return; var gone = x[0].hidden; bt.hidden = gone;
        if(gone && T && T.cur() === x[1][0]){ var nx = secs.filter(function(y){ return !y[0].hidden; })[0]; if(nx) T.show(nx[1][0], true); } }); }
    prune(); setTimeout(prune, 800); setTimeout(prune, 3000);
    window.addEventListener('hashchange', function(){ var k = (location.hash || '').slice(1); if(T && secs.some(function(x){ return x[1][0] === k; })) T.show(k); }); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', homeTabs); else homeTabs();
  // 2. the page's sticky header collapses while scrolling down (CSS: body.bs-scrolled; phones hide the mast, desktop keeps title + chips)
  //    11/22: on a desktop the header keeps its place at the top and gets shorter when it collapses. The browser answers a change of height above the reader by moving
  //    the scroll position to hold his place (scroll anchoring), and that move is a scroll event in the opposite direction - so the header opened, closed, opened, sixty
  //    times a second, and after a jump made by a script it never stopped (found by the NBA page's test: nothing on the page could be clicked). After the header changes,
  //    the scroll events of the next quarter second only record where the page is; they cannot change it back.
  var lastY = 0, holdTo = 0; window.addEventListener('scroll', function(){ var y = window.scrollY || 0, now = Date.now(), cl = document.body.classList, on = cl.contains('bs-scrolled');
    if(now < holdTo){ lastY = y; return; }
    if(!on && y > 140 && y > lastY + 4){ cl.add('bs-scrolled'); holdTo = now + 250; } else if(on && (y < lastY - 12 || y < 80)){ cl.remove('bs-scrolled'); holdTo = now + 250; }
    lastY = y; }, {passive: true});
  // 3. player search from any page: /b/players.json (name, slug, team, pos, opp, has props) -> player page, builder, boards
  var sb = document.getElementById('bssrchbtn');
  if(sb){ var IDX = null, box = null, list = null, inp = null, sel = 0;
    function build(){ box = document.createElement('div'); box.className = 'bssrch'; box.innerHTML = '<div class="box"><div class="row"><input type="search" placeholder="Player, team or position" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Find a player"><button type="button" class="x" aria-label="Close">×</button></div><ul></ul><div class="hint">Tap a name for his lines and prices this week (his page when he has none). Builder opens his legs in the Parlay Builder; Board opens his game. Type a team code (BUF) or a position (TE).</div></div>'; document.body.appendChild(box); inp = box.querySelector('input'); list = box.querySelector('ul');
      box.addEventListener('click', function(e){ if(e.target === box || e.target.classList.contains('x')){ close(); return; }
        /* 11/28 (owner: "Yes all of them" - the player sheet from search): a player with lines this week opens his sheet over the page
           the reader is on (psheet.SHEET_JS); a modified click, or a player with no lines, goes to his page as before */
        var a = e.target.closest && e.target.closest('a.pl[data-psh]'); if(a && sheet(a) && !(e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) e.preventDefault(); });
      inp.addEventListener('input', function(){ sel = 0; render(); });
      inp.addEventListener('keydown', function(e){ var items = list.querySelectorAll('li'); if(e.key === 'ArrowDown'){ sel = Math.min(sel + 1, items.length - 1); paint(); e.preventDefault(); } else if(e.key === 'ArrowUp'){ sel = Math.max(sel - 1, 0); paint(); e.preventDefault(); } else if(e.key === 'Enter'){ var a = items[sel] && items[sel].querySelector('a.pl'); if(a && a.getAttribute('href') && !sheet(a)) location.href = a.getAttribute('href'); } else if(e.key === 'Escape') close(); }); }
    function sheet(a){ if(!a.hasAttribute('data-psh') || !window.bsPsheet) return false; close(); window.bsPsheet.open(a, a.getAttribute('data-psh'), null, sb); return true; }
    function paint(){ list.querySelectorAll('li').forEach(function(li, i){ li.classList.toggle('on', i === sel); }); }
    function norm(s){ return String(s || '').toLowerCase().replace(/[.'\u2019]/g, ''); }
    function render(){ var q = norm(inp.value).trim(); if(!IDX){ list.innerHTML = '<li><a class="pl">Loading players…</a></li>'; return; }
      var terms = q.split(/\s+/).filter(Boolean); var hits = !terms.length ? [] : IDX.filter(function(p){ var hay = norm(p.n) + ' ' + norm(p.t) + ' ' + norm(p.p) + ' ' + norm(p.o); return terms.every(function(t){ return hay.indexOf(t) >= 0; }); });
      hits.sort(function(a, b){ var an = norm(a.n).indexOf(terms[0]) === 0 ? 0 : 1, bn = norm(b.n).indexOf(terms[0]) === 0 ? 0 : 1; return an - bn || (b.l - a.l) || a.n.localeCompare(b.n); });
      list.innerHTML = hits.slice(0, 12).map(function(p){ var gid = p.t && p.o ? [p.t, p.o].sort().join('-') : ''; return '<li><a class="pl" href="/player/' + p.s + '/"' + (p.l ? ' data-psh="' + esc(p.s) + '" data-n="' + esc(p.n) + '"' : '') + '>' + esc(p.n) + '<small>' + esc(p.p) + ' · ' + esc(p.t) + (p.o ? ' ' + (p.o === 'BYE' ? '· bye' : 'vs ' + esc(p.o)) : '') + (p.l ? ' · props this week' : '') + '</small></a><span class="go">' + (p.l ? '<a href="/build/?p=' + encodeURIComponent(p.n) + '">Builder</a>' : '') + (gid && p.o !== 'BYE' ? '<a href="/boards/#' + gid + '">Board</a>' : '') + '</span></li>'; }).join('') || (terms.length ? '<li><a class="pl">No player, team or position matches "' + esc(inp.value) + '"</a></li>' : ''); paint(); }
    function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
    function open(){ if(!box) build(); box.classList.add('open'); inp.value = ''; list.innerHTML = ''; setTimeout(function(){ inp.focus(); }, 30);
      if(!IDX){ fetch('/b/players.json', {cache: 'force-cache'}).then(function(r){ return r.ok ? r.json() : []; }).then(function(j){ IDX = Array.isArray(j) ? j : []; render(); }).catch(function(){ IDX = []; render(); }); } }
    function close(){ if(box) box.classList.remove('open'); }
    sb.addEventListener('click', open);
    document.addEventListener('keydown', function(e){ if((e.key === '/' || (e.key === 'k' && (e.metaKey || e.ctrlKey))) && !/input|textarea|select/i.test((document.activeElement || {}).tagName || '')){ e.preventDefault(); open(); } }); }
  // full-bleed header: inner pages pad/margin the body, so measure the nav's inset and pull it back to the viewport edge
  function bleed(){ var n = document.getElementById('sitenav'); if(!n) return; var d = document.documentElement.style; d.setProperty('--bs-inset', '0px'); var l = Math.round(n.getBoundingClientRect().left); if(l > 0) d.setProperty('--bs-inset', l + 'px'); }
  window.addEventListener('resize', bleed); window.addEventListener('orientationchange', bleed);
  if('serviceWorker' in navigator){ window.addEventListener('load', function(){ navigator.serviceWorker.register('/sw.js').catch(function(){}); }); }
  // install hint: Chrome/Android fire beforeinstallprompt; iOS gets a one-line how-to. Dismissal is remembered for 30 days.
  var bar = document.getElementById('installbar'); if(!bar) return;
  var dismissed = 0; try { dismissed = +localStorage.getItem('bs_install_dismissed') || 0; } catch(e){}
  var standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  if(standalone || Date.now() - dismissed < 30*864e5) return;
  var deferred = null;
  window.addEventListener('beforeinstallprompt', function(e){ e.preventDefault(); deferred = e; bar.querySelector('.msg').textContent = 'Add BetSweep to your home screen - opens full screen, works like an app.'; bar.querySelector('.go').hidden = false; bar.classList.add('show'); });
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream;
  if(ios){ bar.querySelector('.msg').innerHTML = 'Install BetSweep: tap <b>Share</b> then <b>Add to Home Screen</b>.'; bar.classList.add('show'); }
  bar.querySelector('.go').addEventListener('click', function(){ if(deferred){ deferred.prompt(); deferred = null; } bar.classList.remove('show'); });
  bar.querySelector('.x').addEventListener('click', function(){ bar.classList.remove('show'); try { localStorage.setItem('bs_install_dismissed', String(Date.now())); } catch(e){} });
})();
(function(){
  // owner 11/28 9:59 AM ("Please do 1-6"; the fifth: "Your book first. Pick FanDuel, DraftKings or Hard Rock once and that book's button
  // leads on every leg and slip"). The choice is `bs_book` ('dk' or 'hr'; FanDuel is no entry), made on My BetSweep and kept on this
  // device only. A page's <head> puts it on <html data-book> before the first paint and the site stylesheet does the rest; this
  // sets it for a page built before 11/28 (its head has no such line) and follows a change made in another tab.
  function book(){ var b = ''; try { b = localStorage.getItem('bs_book') || ''; } catch(e){} var h = document.documentElement;
    if(b === 'dk' || b === 'hr') h.setAttribute('data-book', b); else h.removeAttribute('data-book'); }
  book(); window.addEventListener('storage', function(e){ if(e.key === 'bs_book') book(); }); document.addEventListener('bs-book', book);
})();
(function(){
  // owner 11/28 9:59 AM (the sixth: "Faster page to page. Start loading a page the moment a finger touches its link, so the five main
  // tabs feel instant"). Two things. The tab under the finger lights the moment it is touched - until now nothing on the screen
  // answered until the next page arrived. And the page behind it starts loading on finger-down instead of finger-up: a head start of
  // the length of the tap (about a tenth of a second), which the browser's cache hands to the navigation that follows. Only the
  // bottom tabs and the menu - a touch there is never the start of a scroll, so nothing is fetched that is not about to be opened -
  // and never on a connection that asked to save data or a 2G one. A mouse gets the same after resting on a link for a moment.
  var seen = {}, conn = navigator.connection || {}, lean = !!conn.saveData || /(^|-)2g$/.test(conn.effectiveType || '');
  function warm(a){ if(lean || !a || a.target === '_blank' || !window.fetch) return; var u; try { u = new URL(a.href, location.href); } catch(e){ return; }
    if(u.origin !== location.origin || u.pathname === location.pathname || seen[u.pathname] || !/\/$/.test(u.pathname)) return;   /* pages only (their addresses end in a slash), once each */
    seen[u.pathname] = 1; try { fetch(u.pathname + u.search, {credentials: 'same-origin'}).catch(function(){}); } catch(e){} }
  window.__bsWarmed = seen;
  document.addEventListener('touchstart', function(e){ var a = e.target.closest && e.target.closest('.apptabs a, .sitenav .tabs a'); if(!a) return;
    if(a.parentNode.classList.contains('apptabs')){ [].forEach.call(a.parentNode.children, function(x){ x.classList.toggle('go', x === a); }); }
    warm(a); }, {passive: true, capture: true});
  var hov = null; document.addEventListener('mouseover', function(e){ var a = e.target.closest && e.target.closest('a[href]'); if(!a) return; clearTimeout(hov); hov = setTimeout(function(){ warm(a); }, 90); });
  document.addEventListener('mouseout', function(){ clearTimeout(hov); });
  window.addEventListener('pageshow', function(){ [].forEach.call(document.querySelectorAll('.apptabs a.go'), function(x){ x.classList.remove('go'); }); });   /* back from the page-cache: no tab left lit */
})();
(function(){
  // 11/4 UX audit: Theme switch (Auto / Dark / Light). Auto follows the phone; the choice is kept in localStorage and applied before
  // paint by the one-line script in <head>. Home stays dark (hero landing); every app page honours data-theme.
  // 11/11 (owner: "put theme in My Betsweep rather than the menu"): the buttons are a card on /me/ (account.me_page); this binds any .thm group.
  var gs = [].slice.call(document.querySelectorAll('.thm')); if(!gs.length) return;
  function cur(){ try { var t = localStorage.getItem('bs_theme'); return (t === 'dark' || t === 'light') ? t : 'auto'; } catch(e){ return 'auto'; } }
  function paint(){ var c = cur(); gs.forEach(function(g){ g.querySelectorAll('button[data-thm]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-thm') === c); b.setAttribute('aria-pressed', b.getAttribute('data-thm') === c ? 'true' : 'false'); }); }); }
  gs.forEach(function(g){ g.addEventListener('click', function(e){
    var b = e.target.closest('button[data-thm]'); if(!b) return;
    var t = b.getAttribute('data-thm');
    try { if(t === 'auto') localStorage.removeItem('bs_theme'); else localStorage.setItem('bs_theme', t); } catch(err){}
    if(t === 'auto') document.documentElement.removeAttribute('data-theme'); else document.documentElement.setAttribute('data-theme', t);
    paint();
  }); });
  window.addEventListener('storage', function(e){ if(e.key === 'bs_theme') paint(); });
  paint();
})();
""" + ASK.JS + """</script>"""
INSTALL_BAR = '<div class="installbar" id="installbar"><b>App</b><span class="msg"></span><button type="button" class="go" hidden>Install</button><button type="button" class="x" aria-label="dismiss">×</button></div>'
def _ask_example():
    """A question this week's board can answer, for the hint under the menu's ask box (ask.py): from the latest-kicking game that has
    props (so the example stays answerable as the week's earlier games start), the receiving or rushing rung the model likes best
    among the ones priced like a real bet (a 30-75% chance); and the home team of the week's last game. Full name: a last name two
    players share would open the "Which one?" list instead of the leg."""
    try:
        bd = json.load(open(os.path.join(OUT, "builder_data.json"))); g = {x["gid"]: x for x in bd.get("games") or []}
        team = max(g.values(), key=lambda x: x.get("ko") or 0) if g else None; tn = (team.get("nb") if team and team.get("home") == team.get("b") else team.get("na")) if team else None
        legs = [l for l in bd.get("legs") or [] if not l.get("gl") and l.get("m") in ("Receiving Yards", "Rushing Yards") and l.get("g") in g and l.get("ln") and l.get("p") is not None]
        if not legs: return None, tn
        gid = max(legs, key=lambda l: g[l["g"]].get("ko") or 0)["g"]; pool = [l for l in legs if l["g"] == gid]
        l = max([x for x in pool if 0.30 <= x["p"] <= 0.75] or pool, key=lambda x: (x.get("e") or 0, x["p"]))
        return f'{l["pl"]} {round(float(l["ln"]))}+ {str(l.get("ms") or l["m"]).lower()}', tn
    except Exception as _e:
        print("note: ask example not picked:", _e); return None, None
ASK_FORM = ASK.form(*_ask_example())
import build_sport_pages as _SPP
def nav_tabs(groups, sums, path):
    """the menu's folders and lines (the inside of .tabs, after the ask box) - for the NFL (NAV_GROUPS) or a sport (build_sport_pages.groups)"""
    def on(p): return path == p or (p != "/" and path.startswith(p))
    tabs = ""
    for p, t, kids in groups:
        if not kids:
            tabs += f'<a href="{p}" class="{"on" if on(p) else ""}">{t}</a>'
            # 11/28: My BetSweep, second line of a phone's menu. account.py takes the line away for a signed-in visitor (the header pill is
            # his way in) and on a desktop it keeps its old place at the end of the row (CSS order).
            if p == "/": tabs += f'<a href="/me/" class="mme{" on" if path.startswith("/me/") else ""}">My BetSweep</a>'
            continue
        con = any(on(k[0]) for k in kids)
        tabs += (f'<div class="dd{" on" if con else ""}"><button type="button" class="ddb" aria-expanded="false" aria-haspopup="true"><span class="ddl"><b>{t}</b><small class="dds">{html.escape(sums[t])}</small></span> <i aria-hidden="true">▾</i></button>'
                 f'<span class="ddh">{t}</span><div class="ddm">' + "".join(f'<a href="{kp}" class="{"on" if on(kp) else ""}">{kt}<small>{kd}</small></a>' for kp, kt, kd in kids) + '</div></div>')
    return tabs
def sitenav(path):
    # owner 12/1 6:57 AM: "I'll want the whole menu to change too with the sport". A sport's own pages (/nba/..., /epl/...) carry that sport's
    # menu; every other page carries the NFL's, and the shared script (build_sport_pages.MENU_JS) redraws it while another sport is picked.
    _sk = _SPP.sport_of(path)
    tabs = nav_tabs(_SPP.groups(_sk), _SPP.sums(_sk), path) if _sk else nav_tabs(NAV_GROUPS, NAV_SUM, path)
    _ds = f' data-sport="{_sk}"' if _sk else ""
    return (f'<nav class="sitenav" id="sitenav"><div class="in"><a class="brand" href="/" aria-label="BetSweep home"><img class="cream" src="/wordmark.png" alt="BetSweep"><img class="ink" src="/wordmark-ink.png" alt="BetSweep"></a>'
            f'<button class="srch" type="button" id="bssrchbtn" aria-label="Find a player" title="Find a player"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M16.5 16.5L21 21" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button>'
            f'<a class="srch msgb" id="bsmsgbtn" href="/messages/" aria-label="Chats and feed" title="Chats and feed"><svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg><b class="mbd" id="bsmsgn" hidden></b></a>'   # owner 11/30 11:55 AM: Messages, with an unread count
            f'<button class="menu" type="button" aria-expanded="false" onclick="var n=document.getElementById(\'sitenav\');n.classList.toggle(\'open\');this.setAttribute(\'aria-expanded\',n.classList.contains(\'open\'))">Menu <span aria-hidden="true">☰</span></button>'
            f'<div class="acct" id="bsacct"></div><div class="tabs"{_ds}>{"" if _sk else ASK_FORM}{tabs}</div></div></nav>\n'
            '<script>(function(){var n=document.getElementById("sitenav");if(window.matchMedia("(max-width:1240px)").matches){var c=n.querySelector(".dd.on");if(c)c.classList.add("open");}n.querySelectorAll(".ddb").forEach(function(b){b.addEventListener("click",function(e){e.stopPropagation();var dd=b.parentNode,o=!dd.classList.contains("open");n.querySelectorAll(".dd.open").forEach(function(x){x.classList.remove("open");x.querySelector(".ddb").setAttribute("aria-expanded","false");});if(o){dd.classList.add("open");b.setAttribute("aria-expanded","true");}});});document.addEventListener("click",function(e){if(e.target.closest&&(e.target.closest("#sitenav .tabs")||e.target.closest("#sitenav .menu")))return;n.querySelectorAll(".dd.open").forEach(function(x){x.classList.remove("open");});});document.addEventListener("keydown",function(e){if(e.key==="Escape")n.querySelectorAll(".dd.open").forEach(function(x){x.classList.remove("open");});});})();</script>\n'
            '<script>(function(){var n=document.getElementById("sitenav"),d=document.documentElement.style;d.setProperty("--bs-inset","0px");d.setProperty("--bs-top","0px");var r=n.getBoundingClientRect(),l=Math.round(r.left),t=Math.round(r.top+(window.scrollY||0));if(l>0)d.setProperty("--bs-inset",l+"px");if(t>0&&t<40)d.setProperty("--bs-top",t+"px");var a=n.querySelector(".tabs a.on"),tb=n.querySelector(".tabs");if(a&&tb&&tb.scrollWidth>tb.clientWidth)tb.scrollLeft=a.offsetLeft-tb.offsetLeft-40;})();</script>\n')

# owner 11/28 9:13 AM: "Trend check is awesome. We need to make it more plain and obvious to get to like how Fanduel does it. Maybe on the
# boards and the builder we have a trends button that just takes it to that games trends." 9:15 AM: "Also get to game previews on
# boards and builder quicker". The boards and the builder are built before the Trend check page and the previews, so they cannot know
# which games have streak legs or a preview. They leave marks; this step runs last and fills them:
#   <!--bs:gl:GID-->   in a board's button row     -> that game's Trends link (when it has streak legs) and Preview link (when it has a page)
#   <!--bs:trl-->      in the chip row of both     -> a Trends chip (when the week has any streak legs)
#   /*bs:gmap*/null    in the builder's script     -> {"tr": {game: streak legs}, "pv": {game: 1}} for the cards it draws itself
# A mark nobody fills is a comment (or null): the page works without the links.
_GLK = None
def _glk():
    global _GLK
    if _GLK is None:
        tr = {}
        try:
            for l in (json.load(open(os.path.join(OUT, "trends.json"))).get("legs") or []):
                if l.get("g"): tr[l["g"]] = tr.get(l["g"], 0) + 1
        except Exception as e: print("note: no Trend check counts for the boards and the builder:", e)
        pv = {f[:-5]: 1 for f in (os.listdir(os.path.join(OUT, "dossier")) if os.path.isdir(os.path.join(OUT, "dossier")) else []) if f.endswith(".html") and f != "index.html"}
        _GLK = {"tr": tr, "pv": pv}
    return _GLK
def game_links(body):
    if "bs:gl:" not in body and "bs:trl" not in body and "bs:gmap" not in body: return body
    G = _glk()
    def one(m):
        gid = m.group(1); n = G["tr"].get(gid, 0)
        return ((f'<a class="vbtn vtr" href="/trends/?g={gid}" title="{n} leg{"" if n == 1 else "s"} in this game on a 4-of-5 run">Trends</a>' if n else "")
                + (f'<a class="vbtn vpv" href="/dossier/{gid}/" title="The read before the bet">Preview</a>' if G["pv"].get(gid) else ""))
    body = re.sub(r"<!--bs:gl:([A-Z]{2,3}-[A-Z]{2,3})-->", one, body)
    body = body.replace("<!--bs:trl-->", '<a href="/trends/" class="trl">Trends</a> ' if G["tr"] else "")
    return body.replace("/*bs:gmap*/null", json.dumps(G, separators=(",", ":")), 1)

import peek as _PEEK0
_PEEK_HEAD = _PEEK0.HEAD_JS   # a page shown inside the site's own sheet (peek.py) puts its furniture away before the first paint
# 12/2 (page-speed baseline, tests/web_vitals.py): a page with two or more game cards is put in scorecards-only mode by its own script
# ('compact' on <body>: template.html for the NFL boards, build_nba.NB_JS for the other sports). That script sits at the end of the
# page, so on a slow phone the cards drew at full length as they arrived and then all collapsed at once - a layout shift of 0.66 on
# the Matchup Boards and 0.24 on the Premier League boards against a "good" line of 0.10. The rule is the scripts' own (two or more
# .card[id] that are not .summary), applied when the page is written: one line at the top of <body> sets the class before the first
# card is read. With scripts off nothing runs and the cards stay open, as before.
_COMPACT_FIRST = "<script>document.body.classList.add('compact')</script>\n"
# Second half, the same morning. On a phone the app script then tidies each board card when the page has finished loading (tidyBoards:
# the condensed header, fine print off the kickoff line, the best parlay on one row with "Show the work") - a second jump, 0.10 on
# the local copy and 0.20 on the published boards, whose best parlays carry more. For the stretch between the first paint and that
# pass the page wears 'bspre' on <body> (phones only, and only when the build can see the pass will run: four or more cards with a
# best parlay - tidyBoards' own gate), and the stylesheet's "pre-tidy" rules give an untidied card the tidied card's geometry. The
# pass takes the class off when it is done; if the app script never arrives, the page takes it off itself four seconds after load.
_TIDY_FIRST = ("<script>document.body.classList.add('compact');if(window.matchMedia&&matchMedia('(max-width:760px)').matches){document.body.classList.add('bspre');"
               "addEventListener('load',function(){setTimeout(function(){document.body.classList.remove('bspre')},4000)})}</script>\n")
def _compact_first(rest):
    """0 = leave the page alone; 1 = it starts compact; 2 = it starts compact and, on a phone, pre-tidied."""
    if "classList.add('compact')" not in rest: return 0      # the page does not carry either script: nothing would have set it
    n = tidy = 0; cards = []
    for m in re.finditer(r"<(section|div|article)\b([^>]*)>", rest):
        at = m.group(2); c = re.search(r'\bclass="([^"]*)"', at)
        if c and re.search(r'\bid="[^"]+"', at) and "card" in c.group(1).split():
            if "summary" not in c.group(1).split(): n += 1
            if m.group(1) == "section": cards.append(m.end())
    if n < 2: return 0
    for i, at in enumerate(cards):      # tidyBoards counts section.card[id] with a best parlay as a direct child
        if re.search(r'<div class="bestslip[ "]', rest[at:cards[i + 1] if i + 1 < len(cards) else at + 400000]): tidy += 1
    return 2 if tidy >= 4 else 1

_DESK_GAMES = set()      # the games this build made a Game Desk page for (desk.py; filled once the Parlay Builder page is placed)
# 12/3 (brief: SEO "structured data"): the home page names the site and its publisher for search engines (WebSite + Organization)
_SITE_LD = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "name": "BetSweep", "url": "https://betsweep.co/", "description": "NFL props, parlays and projections: PICKS. DATA. EDGE. SWEEP."},
    {"@type": "Organization", "name": "BetSweep", "url": "https://betsweep.co/", "logo": "https://betsweep.co/logo.png", "sameAs": ["https://x.com/bet_sweep"]}]}) + '</script>')
def wrap(body, title, desc, path, og_img):
    body = re.sub(r"https://claude\.ai/artifact/([A-Za-z0-9]+)", lambda m: ART.get(m.group(1), m.group(0)), body)
    # 12/2: Today's game cards have linked "Game Desk" since 11/9 as /lab/merged/?g=<game>. The Desk is a page a game now: where this
    # build made that game's page the link goes straight to it; where it did not (the Desk was skipped) the link is left as it was,
    # and the Desk's slate sends a ?g= link on (as it does for a Today card frozen before this change).
    if _DESK_GAMES and "/lab/merged/?g=" in body:
        body = re.sub(r'href="/lab/merged/\?g=([A-Z]{2,3}-[A-Z]{2,3})"', lambda m: f'href="/lab/merged/{m.group(1)}/"' if m.group(1) in _DESK_GAMES else m.group(0), body)
    body = game_links(body)
    if "/*XSLIPJS*/" in body:   # 12/1: the other sports' legs inside the NFL's slips (sport_slip.py)
        import sport_slip as _SS; body = body.replace("/*XSLIPJS*/", _SS.XJS)
    # owner 10/30: the page slip (template.html) has the Parlay Builder's Post to BetSweep Social + Short link buttons; their dialog and
    # scripts come from social.py / shortlinks.py (one copy of the code). The builder already carries its own (id="sdlg") - never twice.
    if 'id="postsl"' in body and 'id="sdlg"' not in body:
        import social as _SOC, shortlinks as _SL
        body += "\n<style>" + _SOC.POST_CSS + "</style>\n" + _SOC.POST_HTML + "\n" + _SOC.POST_JS + "\n" + _SL.BTN_JS
    body = body.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
    body = body.replace('<meta name="viewport" content="width=device-width, initial-scale=1">\n', "")   # template.html carries one for raw/artifact views; the site head has its own
    body = re.sub(r'\s*<nav class="archive"[^>]*>.*?</nav>', "", body, count=1, flags=re.S)
    # 11/5 brand pass: "Week 9 · Matchup Boards" -> a small red WEEK 9 over the title in the brand italic (CSS: .mast h1 small / b)
    body = re.sub(r"<h1>Week (\d+) · <b>(.*?)</b></h1>", r"<h1><small>Week \1</small><b>\2</b></h1>", body, count=1)
    body = re.sub(r'(<a href="[^"]*" class="tool">)(.*?) →(</a>)', r"\1\2\3", body)   # arrows out of button text (the swoosh is the arrow)
    # audit 10/26: the 215px banner opened every inner page (first phone screen mostly banner) and cost ~300KB per page; the site header
    # already carries the brand, so the banner stays only in the claude.ai artifact copies
    body = re.sub(r'<div class="banner"><img src="data:image/[a-z]+;base64,[^"]*"[^>]*></div>\s*', "", body, count=1)   # site has the header tabs; the artifact keeps its own links
    head = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="{html.escape(desc)}">
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#d7332a">
<script>try{{var _t=localStorage.getItem("bs_theme");if(_t==="dark"||_t==="light")document.documentElement.setAttribute("data-theme",_t);var _b=localStorage.getItem("bs_book");if(_b==="dk"||_b==="hr")document.documentElement.setAttribute("data-book",_b)}}catch(e){{}}{_PEEK_HEAD}</script>
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="BetSweep">
<link rel="canonical" href="{BASE}{path}">{_SITE_LD if path == "/" else ""}
<meta property="og:type" content="website"><meta property="og:site_name" content="BetSweep">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{BASE}{og_img}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}"><meta name="twitter:image" content="{BASE}{og_img}">
<script>window.__BS_ACCOUNT={{url:"{ACCT.SUPABASE_URL}",key:"{ACCT.SUPABASE_ANON}",google:{"true" if ACCT.GOOGLE else "false"}}};</script>
<script defer src="{ACCT.SUPABASE_JS}"></script><script defer src="/account.js"></script><script defer src="/risk.js"></script>
'''
    # the built page starts with <title>; everything up to </style>... is head material, the rest is body
    m = re.search(r"</style>\s*", body)
    headpart, rest = body[:m.end()], body[m.end():]
    foot = '' if path == "/" else '<p style="max-width:1360px;margin:10px auto 40px;padding:0 16px;color:var(--mute);font-size:12px;line-height:1.5">Information and analysis only, not betting advice; no outcome is guaranteed. 21+ (18+ where permitted). Problem gambling help: 1-800-GAMBLER. BetSweep is not affiliated with FanDuel or the NFL. Follow <a href="https://x.com/bet_sweep" style="color:var(--ink)">@bet_sweep on X</a> and <a href="https://www.instagram.com/bet_sweep" style="color:var(--ink)">Instagram</a>. Questions, corrections or a leg that graded wrong: <a href="mailto:support@betsweep.co" style="color:var(--ink)">support@betsweep.co</a>. BetSweep may earn a commission when you bet through links on this site; it never changes a pick or a grade (<a href="/responsible-gambling/" style="color:var(--ink)">disclosures</a>). © 2026 BetSweep LLC. BetSweep™ is a trademark of BetSweep LLC (U.S. Serial No. 50169404). · <a href="/guide/" style="color:var(--ink)">How to read BetSweep</a> · <a href="/how/#data" style="color:var(--ink)">Data sources</a> · <a href="/terms/" style="color:var(--ink)">Terms</a> · <a href="/privacy/" style="color:var(--ink)">Privacy</a> · <a href="/responsible-gambling/" style="color:var(--ink)">Responsible gambling</a>.</p>'
    if not SHARED: _write_shared()
    headpart = re.sub(r'\s*<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>', "", headpart)   # fonts are self-hosted (site.css @font-face)
    headpart = re.sub(r'\s*<link rel="preconnect" href="https://fonts\.[^>]*>', "", headpart)
    if _TPL_CSS and _TPL_CSS in headpart and "tpl" in SHARED:
        headpart = headpart.replace(_TPL_CSS, "", 1); headpart = headpart.replace("<style>", f'<link rel="stylesheet" href="{SHARED["tpl"]}">\n<style>', 1)
    _spc = "<style>" + _SPP.shared_css() + "</style>"
    if "sp" in SHARED and _spc in rest: rest = rest.replace(_spc, "", 1); headpart += f'<link rel="stylesheet" href="{SHARED["sp"]}">\n'   # 12/1: one cached file for every sport page
    rest = rest.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>', _H2C_STUB)
    pre = ('<link rel="preload" href="/s/fonts/barlow-condensed-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>'
           '<link rel="preload" href="/s/fonts/ibm-plex-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>') if FONT_CSS else ""
    shared_css = f'<link rel="stylesheet" href="{SHARED["site"]}">' if "site" in SHARED else NAV_CSS + BRAND_CSS
    shared_js = f'<script src="{SHARED["app"]}" defer></script>' if "app" in SHARED else APP_JS
    return head + pre + headpart + shared_css + "</head>\n<body>\n" + {0: "", 1: _COMPACT_FIRST, 2: _TIDY_FIRST}[_compact_first(rest)] + sitenav(path) + (INSTALL_BAR if path == "/" else "") + rest + next_strip(path) + foot + apptabs(path) + (_H2C_STUB if ("html2canvas" in rest and _H2C_STUB not in rest) else "") + shared_js + "\n</body>\n</html>\n"

def title_desc(src):
    t = re.search(r"<title>(.*?)</title>", src).group(1)
    d = re.search(r'<div class="mast">.*?<p>(.*?)</p>', src, re.S)
    d = re.sub(r"<[^>]+>", "", d.group(1)) if d else "BetSweep model boards"
    return html.unescape(t), html.unescape(d)[:200]

import hashlib
def externalize(page, dest_dir, path, min_bytes=80000):
    """owner 10/26: move each big inline data block (<script>window.__BS = {...}</script> and friends) into its own file named by a
    content hash (data-<hash>.js next to the page), loaded with a plain <script src>. Same execution order as the inline block, but the
    browser and the service worker (cache-first for non-page files) keep it, so repeat visits within a build skip the download, and the
    page HTML itself shrinks (builder 3.6 MB -> ~0.4 MB). Step 6c deletes the folder before copying, so old hashes never pile up."""
    def rep(m):
        body = m.group(1)
        if len(body) < min_bytes or not body.lstrip().startswith("window.__"): return m.group(0)
        h = hashlib.sha1(body.encode()).hexdigest()[:12]; fn = f"data-{h}.js"
        open(os.path.join(dest_dir, fn), "w").write(body)
        return f'<script src="{path}{fn}"></script>'
    return re.sub(r"<script>(.*?)</script>", rep, page, flags=re.S)
def place(src_html, img_dir, dest_dir, path):
    os.makedirs(dest_dir, exist_ok=True)
    for _old in glob.glob(os.path.join(dest_dir, "data-*.js")): os.remove(_old)
    src = open(src_html).read(); t, d = title_desc(src)
    og = path + "img/summary.png" if os.path.exists(os.path.join(img_dir, "summary.png")) else "/og.png"
    open(os.path.join(dest_dir, "index.html"), "w").write(externalize(wrap(src, t, d, path, og), dest_dir, path))
    if os.path.isdir(img_dir): shutil.copytree(img_dir, os.path.join(dest_dir, "img"), dirs_exist_ok=True)
    return t

made = []
made.append(place(os.path.join(OUT, "matchup-boards.html"), os.path.join(OUT, "img"), os.path.join(SITE, "boards"), "/boards/"))
if os.path.exists(os.path.join(OUT, "season-receipt.html")):
    made.append(place(os.path.join(OUT, "season-receipt.html"), os.path.join(OUT, "img-season"), os.path.join(SITE, "season"), "/season/"))
if os.path.exists(os.path.join(OUT, "builder.html")):
    made.append(place(os.path.join(OUT, "builder.html"), os.path.join(OUT, "img-build"), os.path.join(SITE, "build"), "/build/"))
    # owner 11/11: Ask BetSweep in the menu of every page (ask.py) answers from the week's board. The board is the builder's own data file,
    # so nothing is published twice: /b/ask.json only says where it is. A build that cannot find the file writes no pointer and fails loudly.
    # 12/2 night: the builder's second data file (the flag sentences and defense tables its script fetches after the first draw;
    # build_builder.py _page_split) goes beside the first under the name the page already carries. No such file -> the page was
    # built whole and names none.
    _more = ""
    try:
        _mn = open(os.path.join(OUT, "builder_more.name")).read().strip()
        if re.fullmatch(r"data-[0-9a-f]{12}\.js", _mn) and ('"/build/' + _mn + '"') in open(os.path.join(SITE, "build", "index.html"), encoding="utf-8").read():
            shutil.copy(os.path.join(OUT, "builder_more.js"), os.path.join(SITE, "build", _mn)); _more = "/build/" + _mn
    except FileNotFoundError: pass
    except Exception as _e: print("warn: the builder's second data file was not placed:", _e)
    if not _more and '<script>window.__BSM = "/build/data-' in open(os.path.join(SITE, "build", "index.html"), encoding="utf-8").read():
        raise SystemExit("the builder page names a second data file that is not in out/ (builder_more.js)")
    _bd = [f for f in sorted(glob.glob(os.path.join(SITE, "build", "data-*.js"))) if open(f, encoding="utf-8").read(14) == "window.__BS = "]
    if len(_bd) != 1: raise SystemExit(f"/b/ask.json: expected one builder data file in site/build/, found {len(_bd)}")
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True)
    try: _bw = int(json.load(open(os.path.join(OUT, "builder_data.json")))["week"])
    except Exception: _bw = None
    json.dump(dict({"week": _bw, "src": "/build/" + os.path.basename(_bd[0])}, **({"more": _more} if _more else {})), open(os.path.join(SITE, "b", "ask.json"), "w"))
    print("wrote /b/ask.json ->", "/build/" + os.path.basename(_bd[0]))
    # owner 12/2 9:11 AM ("Keep it and make it lighter ... updated to moreso how everything else looks on the site"): the Game Desk
    # concept (/lab/merged/) is built here now, a page a game, from the boards' own cards and the builder's own page (desk.py). It is
    # noindex, in no menu and out of the sitemap. A problem there is printed and the Desk is left out: it never stops the site.
    try:
        import desk as _DESK
        _DESK_GAMES.update(_DESK.place(OUT, SITE, wrap, externalize))
    except Exception as _e: print("game desk: skipped:", _e)
for _slug, _dir in (("terms", "terms"), ("privacy", "privacy"), ("responsible", "responsible-gambling")):
    if os.path.exists(os.path.join(OUT, f"legal-{_slug}.html")):
        made.append(place(os.path.join(OUT, f"legal-{_slug}.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, _dir), f"/{_dir}/"))
if os.path.exists(os.path.join(OUT, "live.html")):
    made.append(place(os.path.join(OUT, "live.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, "live"), "/live/"))
    # 12/3: Live's second data file (the untracked legs; build_live.py MORE_BODY) goes beside the first under the name the page carries
    _lvm = ""
    try:
        _ln = open(os.path.join(OUT, "live_more.name")).read().strip()
        if re.fullmatch(r"data-[0-9a-f]{12}\.js", _ln) and ('"/live/' + _ln + '"') in open(os.path.join(SITE, "live", "index.html"), encoding="utf-8").read():
            shutil.copy(os.path.join(OUT, "live_more.js"), os.path.join(SITE, "live", _ln)); _lvm = _ln
    except FileNotFoundError: pass
    if not _lvm and '<script>window.__LVM = "/live/data-' in open(os.path.join(SITE, "live", "index.html"), encoding="utf-8").read():
        raise SystemExit("the live page names a second data file that is not in out/ (live_more.js)")
if os.path.exists(os.path.join(OUT, "team.html")):
    made.append(place(os.path.join(OUT, "team.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, "team"), "/team/"))
    # /fantasy/ is a second address for the same page (the page is named Fantasy; /team/ stays the canonical URL so older links keep working)
    os.makedirs(os.path.join(SITE, "fantasy"), exist_ok=True)
    open(os.path.join(SITE, "fantasy", "index.html"), "w").write('<!doctype html><html><head><meta charset="utf-8"><title>BetSweep Fantasy</title><link rel="canonical" href="https://betsweep.co/team/"><meta http-equiv="refresh" content="0; url=/team/"><script>location.replace("/team/"+location.search+location.hash)</script></head><body><a href="/team/">BetSweep Fantasy</a></body></html>')
if os.path.exists(os.path.join(OUT, "firsttd.html")):
    made.append(place(os.path.join(OUT, "firsttd.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, "firsttd"), "/firsttd/"))
if os.path.exists(os.path.join(OUT, "dfs.html")):
    made.append(place(os.path.join(OUT, "dfs.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, "dfs"), "/dfs/"))
os.makedirs(os.path.join(SITE, "me"), exist_ok=True)
import social as SOCIAL   # /social/ - users' posted slips (owner 10/26)
try: WEEK_NOW = int(json.load(open(os.path.join(OUT, "builder_data.json")))["week"])   # the builder's week: "Load into my slip" writes that week's slip key
except Exception: WEEK_NOW = 0
_sl, _sb = ACCT._base_css()
os.makedirs(os.path.join(SITE, "social"), exist_ok=True)
open(os.path.join(SITE, "social", "index.html"), "w").write(wrap(SOCIAL.page(WEEK_NOW, SOCIAL.house_html(globals().get("OUT", "out"), WEEK_NOW)).replace("__BASE__", _sl).replace("__BASECSS__", _sb), "BetSweep Social", "Betslips posted by BetSweep users - tail them on FanDuel and upvote the best. Slips leave the feed once a leg loses or the games end.", "/social/", "/og.png"))
import messages as MESSAGES   # /messages/ - DMs, group chats, the Lounge (owner 11/29 11:42 PM)
os.makedirs(os.path.join(SITE, "messages"), exist_ok=True)
open(os.path.join(SITE, "messages", "index.html"), "w").write(wrap(MESSAGES.page(WEEK_NOW).replace("__BASE__", _sl).replace("__BASECSS__", _sb), "Messages · BetSweep", "Talk bets with people on BetSweep: DMs, group chats and the Lounge. Share a slip and your friends tail it in one tap. 21+.", "/messages/", "/og.png"))
open(os.path.join(SITE, "me", "index.html"), "w").write(wrap(ACCT.me_page(), "My BetSweep", "Your saved betslips, fantasy teams, trade scenarios and Sleeper league - synced to your account when you sign in.", "/me/", "/og.png"))
if os.path.exists(os.path.join(OUT, "trade.html")):
    made.append(place(os.path.join(OUT, "trade.html"), os.path.join(OUT, "img-none"), os.path.join(SITE, "trade"), "/trade/"))
# ---- owner 10/30: /player/<slug>/ pages + directory (build_players.py), /usage/ + /benefits/ (build_usage.py), /guide/ (build_guide.py).
# These pages carry their own <title> and <meta name="description">; the shared player.css / player.js sit in /player/ once.
def place_plain(src_html, dest_dir, path):
    src = open(src_html).read(); t = html.unescape(re.search(r"<title>(.*?)</title>", src).group(1))
    m = re.search(r'<meta name="description" content="([^"]*)">\n?', src); d = html.unescape(m.group(1)) if m else "BetSweep"
    if m: src = src.replace(m.group(0), "", 1)
    os.makedirs(dest_dir, exist_ok=True); open(os.path.join(dest_dir, "index.html"), "w").write(wrap(src, t, d, path, "/og.png")); return t
# owner 12/1: /sports/ - the sport list, for a browser without script (sports_switch.py)
open(os.path.join(OUT, "sports.html"), "w").write(__import__("sports_switch").page({k: True for k in __import__("sport_nav").PAGES}))
made.append(place_plain(os.path.join(OUT, "sports.html"), os.path.join(SITE, "sports"), "/sports/"))
# owner 11/30 9:11 AM: /mismatches/ - the Mismatch Board (build_mismatch.py)
if os.path.exists(os.path.join(OUT, "mismatch.html")):
    made.append(place_plain(os.path.join(OUT, "mismatch.html"), os.path.join(SITE, "mismatches"), "/mismatches/"))
# owner 11/10: /badbeats/ - 'Missed by one' (badbeats.py, Tuesday after grading)
if os.path.exists(os.path.join(OUT, "badbeats.html")):
    made.append(place_plain(os.path.join(OUT, "badbeats.html"), os.path.join(SITE, "badbeats"), "/badbeats/"))
# owner 11/10: /sweep/ - "Sweep my slip" (build_slipcheck.py): a screenshot of any FanDuel slip -> the builder's verdict on it
if os.path.exists(os.path.join(OUT, "slipcheck.html")):
    made.append(place_plain(os.path.join(OUT, "slipcheck.html"), os.path.join(SITE, "sweep"), "/sweep/"))
# owner 11/8-11/10: /pairs/ - the either-or touchdown pair maker (build_pairs.py, pairs.py): "A or B to score" judged as a pair; /b/pairs.json for the API page
# owner 11/10 (deep dive): /shop/ - Line shop (build_shop.py): every leg another book pays more for; /b/shop.json
if os.path.exists(os.path.join(OUT, "shop.html")) and os.path.exists(os.path.join(OUT, "shop.json")):
    made.append(place_plain(os.path.join(OUT, "shop.html"), os.path.join(SITE, "shop"), "/shop/"))
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "shop.json"), os.path.join(SITE, "b", "shop.json"))
# owner 11/19: /hunches/ (hunches.py) - evidence-backed leads by game; the week's frozen list goes to data/ so Tuesday can grade it
if os.path.exists(os.path.join(OUT, "hunches.html")):
    made.append(place_plain(os.path.join(OUT, "hunches.html"), os.path.join(SITE, "hunches"), "/hunches/"))
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); os.makedirs(os.path.join(SITE, "data"), exist_ok=True); shutil.copy(os.path.join(OUT, "hunches.json"), os.path.join(SITE, "b", "hunches.json"))
    if os.path.exists(os.path.join(OUT, "hunch-looks.json")): shutil.copy(os.path.join(OUT, "hunch-looks.json"), os.path.join(SITE, "b", "hunch-looks.json"))
    for _fn in glob.glob(os.path.join(OUT, "hunches-w*.json")): shutil.copy(_fn, os.path.join(SITE, "data", os.path.basename(_fn)))
# owner 11/10 (deep dive): /boost/ - the Boost finder (build_boost.py); /b/boost.json is its board
if os.path.exists(os.path.join(OUT, "boost.html")) and os.path.exists(os.path.join(OUT, "boost.json")):
    made.append(place_plain(os.path.join(OUT, "boost.html"), os.path.join(SITE, "boost"), "/boost/"))
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "boost.json"), os.path.join(SITE, "b", "boost.json"))
if os.path.exists(os.path.join(OUT, "pairs.html")):
    made.append(place_plain(os.path.join(OUT, "pairs.html"), os.path.join(SITE, "pairs"), "/pairs/"))
    try: os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "pairs.json"), os.path.join(SITE, "b", "pairs.json"))
    except Exception as _e: print("note: /b/pairs.json not written:", _e)
# owner 11/10: /simple/ - the Simple view for casual visitors (build_simple.py). Built HERE, last, so it shows this run's final promos, Sweep says
# lines and best parlays whatever order the earlier steps ran in. Full stays the default; the home page's "Simple view" pill switches.
try:
    import build_simple as _SIMPLE
    print(_SIMPLE.build(OUT))
    # owner 11/28 8:36 PM: "we lose the short view altogether" - /short/ and the older /simple/ now send to the home page (bookmarks, saved app icons)
    for _d in ("short", "simple"):
        os.makedirs(os.path.join(SITE, _d), exist_ok=True)
        open(os.path.join(SITE, _d, "index.html"), "w").write('<!doctype html><html><head><meta charset="utf-8"><title>BetSweep</title><link rel="canonical" href="/"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/"><script>try{localStorage.removeItem("bs_view")}catch(e){}location.replace("/"+location.search)</script></head><body><a href="/">BetSweep</a></body></html>')
except BaseException as _e: print("note: Short view not built this run:", _e)
# owner 11/10: /survivor/ - the Survivor planner (build_survivor.py): elimination pools, the best pick now and the team to save for each week left
if os.path.exists(os.path.join(OUT, "survivor.html")):
    made.append(place_plain(os.path.join(OUT, "survivor.html"), os.path.join(SITE, "survivor"), "/survivor/"))
# 11/5 (out-of-the-box batch): /teasers/ - the teaser finder (build_teasers.py); /b/teasers.json for the app and the API page
if os.path.exists(os.path.join(OUT, "teasers.html")):
    made.append(place_plain(os.path.join(OUT, "teasers.html"), os.path.join(SITE, "teasers"), "/teasers/"))
    try: os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "teasers.json"), os.path.join(SITE, "b", "teasers.json"))
    except Exception as _e: print("note: /b/teasers.json not written:", _e)
# 11/5: /beat/ - Beat the model (build_beat.py); /b/beat.json = the pool and the model's five (frozen into Supabase beat_model by the hourly Edge Function run)
if os.path.exists(os.path.join(OUT, "beat.html")) and os.path.exists(os.path.join(OUT, "beat.json")):
    made.append(place_plain(os.path.join(OUT, "beat.html"), os.path.join(SITE, "beat"), "/beat/"))
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "beat.json"), os.path.join(SITE, "b", "beat.json"))
# owner 11/1: /team/compare/ - "Who should I start?" (build_startsit.py, run by build_team.py)
if os.path.exists(os.path.join(OUT, "startsit.html")) and os.path.exists(os.path.join(OUT, "startsit.json")):
    made.append(place_plain(os.path.join(OUT, "startsit.html"), os.path.join(SITE, "team", "compare"), "/team/compare/"))
    shutil.copy(os.path.join(OUT, "startsit.json"), os.path.join(SITE, "team", "compare", "data.json"))
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "startsit.json"), os.path.join(SITE, "b", "startsit.json"))
_PD = os.path.join(OUT, "players")
if os.path.isdir(_PD) and os.path.exists(os.path.join(_PD, "index.html")):
    _np = 0
    for _f in sorted(os.listdir(_PD)):
        if not _f.endswith(".html") or _f == "index.html": continue
        _slug = _f[:-5]; place_plain(os.path.join(_PD, _f), os.path.join(SITE, "player", _slug), f"/player/{_slug}/"); _np += 1
    made.append(place_plain(os.path.join(_PD, "index.html"), os.path.join(SITE, "player"), "/player/"))
    for _f in ("player.css", "player.js"): shutil.copy(os.path.join(_PD, _f), os.path.join(SITE, "player", _f))
    # owner 11/27 10:34 PM (FanDuel opens a player sheet on a tap of a name): psheet.py writes one small file a player with lines this
    # week; it sits beside his page as /player/<slug>/sheet.json, where the leg cards' script (home.HOME_SLIP_JS) fetches it on a tap.
    # No page, no sheet: the name on the card is then a plain link.
    _PS = os.path.join(OUT, "psheet"); _nps = 0
    if os.path.isdir(_PS):
        for _f in sorted(os.listdir(_PS)):
            _d = os.path.join(SITE, "player", _f[:-5])
            if _f.endswith(".json") and re.fullmatch(r"[a-z0-9\-]+", _f[:-5]) and os.path.exists(os.path.join(_d, "index.html")):
                shutil.copy(os.path.join(_PS, _f), os.path.join(_d, "sheet.json")); _nps += 1
    print(f"player sheets: {_nps}")
    # audit 11/10: a traded player had two team-suffixed pages (/player/marvin-harrison-ari/ and -hou/); plydata keeps one entry now, and the
    # old addresses forward to it (out/players/redirects.json) so shared links and search results still land.
    try:
        for _old, _new in json.load(open(os.path.join(_PD, "redirects.json"))).items():
            _dd = os.path.join(SITE, "player", _old)
            if re.fullmatch(r"[a-z0-9\-]+", _old) and re.fullmatch(r"[a-z0-9\-]+", _new) and os.path.exists(os.path.join(SITE, "player", _new, "index.html")) and not os.path.exists(_dd):
                os.makedirs(_dd)
                open(os.path.join(_dd, "index.html"), "w").write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>BetSweep</title><link rel="canonical" href="{BASE}/player/{_new}/"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=/player/{_new}/"><script>location.replace("/player/{_new}/"+location.search+location.hash)</script></head><body><a href="/player/{_new}/">This player page moved</a></body></html>')
    except Exception as _e: print("note: player redirects not written:", _e)
    # 11/4 UX audit: the site-wide player search (APP_JS) reads /b/players.json = build_players.py's out/players/index.json
    if os.path.exists(os.path.join(_PD, "index.json")):
        os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(_PD, "index.json"), os.path.join(SITE, "b", "players.json"))
    print(f"player pages: {_np}")
# 12/2: /data/model-versions.json - the log of model versions (model_version.py reads the published copy back at the next build)
try:
    if os.path.exists(os.path.join(OUT, "model_versions.json")):
        os.makedirs(os.path.join(SITE, "data"), exist_ok=True); shutil.copy(os.path.join(OUT, "model_versions.json"), os.path.join(SITE, "data", "model-versions.json"))
except Exception as _e: print("warn: model-versions.json not published:", _e)
# 11/28: /b/slip.json - the legs, tables and kickoffs the home pages' betslip bar prices a slip from (build_builder.py's out/slip_legs.json,
# read with the builder's own slip maths: slipdrawer.slipmath_js)
try:
    if os.path.exists(os.path.join(OUT, "slip_legs.json")):
        os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "slip_legs.json"), os.path.join(SITE, "b", "slip.json")); print("wrote /b/slip.json (the betslip bar's legs)")
    if os.path.exists(os.path.join(OUT, "slip_books.json")):   # the same keys' ids at each book, for the betslip sheet's book buttons (fetched when the sheet opens)
        shutil.copy(os.path.join(OUT, "slip_books.json"), os.path.join(SITE, "b", "slipbk.json")); print("wrote /b/slipbk.json (the betslip sheet's book links)")
except Exception as _e: print("slip.json skipped:", _e)
# owner 11/5: /dossier/ + /dossier/<gid>/ (build_dossier.py) - the Game Dossier: similar-defense splits, leaks by role, script, weather, injuries, news, tested spots
_DD = os.path.join(OUT, "dossier")
if os.path.isdir(_DD) and os.path.exists(os.path.join(_DD, "index.html")):
    shutil.rmtree(os.path.join(SITE, "dossier"), ignore_errors=True)
    for _f in sorted(os.listdir(_DD)):
        if _f.endswith(".html") and _f != "index.html": place_plain(os.path.join(_DD, _f), os.path.join(SITE, "dossier", _f[:-5]), f"/dossier/{_f[:-5]}/")
    made.append(place_plain(os.path.join(_DD, "index.html"), os.path.join(SITE, "dossier"), "/dossier/"))
    if os.path.exists(os.path.join(OUT, "dossier.json")):
        os.makedirs(os.path.join(SITE, "b"), exist_ok=True); shutil.copy(os.path.join(OUT, "dossier.json"), os.path.join(SITE, "b", "dossier.json"))
# owner 11/5: /teams/ + /teams/<abbr>/ (build_teams.py) - team stats, results, ATS / over-under and every game's box score; styled by /player/player.css
_TD = os.path.join(OUT, "teams")
if os.path.isdir(_TD) and os.path.exists(os.path.join(_TD, "index.html")):
    _nt = 0
    for _f in sorted(os.listdir(_TD)):
        if not _f.endswith(".html") or _f == "index.html": continue
        _ab = _f[:-5]; place_plain(os.path.join(_TD, _f), os.path.join(SITE, "teams", _ab), f"/teams/{_ab}/"); _nt += 1
    made.append(place_plain(os.path.join(_TD, "index.html"), os.path.join(SITE, "teams"), "/teams/"))
    shutil.copy(os.path.join(_TD, "teams.js"), os.path.join(SITE, "teams", "teams.js"))
    if os.path.isdir(os.path.join(_TD, "box")):
        shutil.rmtree(os.path.join(SITE, "teams", "box"), ignore_errors=True); shutil.copytree(os.path.join(_TD, "box"), os.path.join(SITE, "teams", "box"))
    print(f"team pages: {_nt}")
for _src, _dir in (("usage.html", "usage"), ("scripts.html", "scripts"), ("watch.html", "watch"), ("playoffs.html", "playoffs"), ("benefits.html", "benefits"), ("guide.html", "guide")):
    if os.path.exists(os.path.join(OUT, _src)): made.append(place_plain(os.path.join(OUT, _src), os.path.join(SITE, _dir), f"/{_dir}/"))
# owner 11/22: /stocks/ "Stock Market" (build_stocks.py) - the risers at each position as graphs, any player by search. Its data block
# (window.__SK, every player's game log) is moved out to /stocks/data-<hash>.js the way the builder's board is, so the page stays small
# and the browser keeps the file; reprice.copy_into_clone keeps the one the outgoing page linked.
if os.path.exists(os.path.join(OUT, "stocks.html")):
    _sd = os.path.join(SITE, "stocks"); os.makedirs(_sd, exist_ok=True)
    for _old in glob.glob(os.path.join(_sd, "data-*.js")): os.remove(_old)
    made.append(place_plain(os.path.join(OUT, "stocks.html"), _sd, "/stocks/"))
    _sp = os.path.join(_sd, "index.html"); _sh = open(_sp).read(); open(_sp, "w").write(externalize(_sh, _sd, "/stocks/"))   # read first: open(.., "w") empties the file
# owner 11/22 3:27 PM ("Let's start adding nba, college football, and epl. I want each sport to basically look exactly like everything
# we've built for NFL"): /nba/ - NBA Matchup Boards (build_nba.py), the first page beyond the NFL. A PREVIEW for the owner to look at:
# nothing links to it, it is not in the menu and it is left out of the sitemap below. A build with no NBA board writes no page, and a
# page left in site/ by an earlier local build is removed so it cannot be copied out as if it were current.
_nb = os.path.join(SITE, "nba")
if os.path.exists(os.path.join(OUT, "nba-boards.html")):
    made.append(place(os.path.join(OUT, "nba-boards.html"), os.path.join(OUT, "img-none"), _nb, "/nba/"))
    for _f, _t in (("nba_board.json", "board.json"), ("nba_sig.json", "sig.json"), ("nba_record.json", "record.json")):   # the board the page was drawn from, its signature (reprice.nba_changed), and the grading record the page shows
        if os.path.exists(os.path.join(OUT, _f)): shutil.copy(os.path.join(OUT, _f), os.path.join(_nb, _t))
    # 11/22 evening: /nba/stocks/ - the NBA Stock Market (build_nba_stocks.py), a preview under the same roof: it goes out only beside the boards
    # page, with the file it was drawn from. /nba/ is rebuilt whole each time, so a stocks page an earlier build left cannot linger.
    if os.path.isdir(os.path.join(_nb, "stocks")): shutil.rmtree(os.path.join(_nb, "stocks"))
    if os.path.exists(os.path.join(OUT, "nba-stocks.html")):
        made.append(place(os.path.join(OUT, "nba-stocks.html"), os.path.join(OUT, "img-none"), os.path.join(_nb, "stocks"), "/nba/stocks/"))
        if os.path.exists(os.path.join(OUT, "nba_stocks.json")): shutil.copy(os.path.join(OUT, "nba_stocks.json"), os.path.join(_nb, "stocks", "stocks.json"))
elif os.path.isdir(_nb):
    shutil.rmtree(_nb)
# 11/22 night: /epl/ - Premier League Matchup Boards (build_epl.py), the second sport beyond the NFL and a preview on the same terms:
# reachable from the NBA page's sport switch and by its address, not in the menu, left out of the sitemap below.
_ep = os.path.join(SITE, "epl")
if os.path.exists(os.path.join(OUT, "epl-boards.html")):
    made.append(place(os.path.join(OUT, "epl-boards.html"), os.path.join(OUT, "img-none"), _ep, "/epl/"))
    for _f, _t in (("epl_board.json", "board.json"), ("epl_sig.json", "sig.json"), ("epl_record.json", "record.json")):   # the board the page was drawn from, its signature, and the grading record the page shows
        if os.path.exists(os.path.join(OUT, _f)): shutil.copy(os.path.join(OUT, _f), os.path.join(_ep, _t))
        elif os.path.exists(os.path.join(_ep, _t)): os.remove(os.path.join(_ep, _t))        # none in this build: an earlier local build's copy must not go out beside this page
elif os.path.isdir(_ep):
    shutil.rmtree(_ep)
# 11/23: /cfb/ - college football postseason game lines (build_cfb.py), a preview on the same terms as /nba/ and /epl/.
_cf = os.path.join(SITE, "cfb")
if os.path.exists(os.path.join(OUT, "cfb-boards.html")):
    made.append(place(os.path.join(OUT, "cfb-boards.html"), os.path.join(OUT, "img-none"), _cf, "/cfb/"))
    for _f, _t in (("cfb_board.json", "board.json"), ("cfb_sig.json", "sig.json")):
        if os.path.exists(os.path.join(OUT, _f)): shutil.copy(os.path.join(OUT, _f), os.path.join(_cf, _t))
elif os.path.isdir(_cf):
    shutil.rmtree(_cf)
# 11/23: the other soccer leagues (build_soccer.py), each a preview in its own folder on the Premier League page's terms.
for _lk in ("bundesliga", "laliga", "seriea", "mls"):
    _ld = os.path.join(SITE, _lk)
    if os.path.exists(os.path.join(OUT, f"{_lk}-boards.html")):
        made.append(place(os.path.join(OUT, f"{_lk}-boards.html"), os.path.join(OUT, "img-none"), _ld, f"/{_lk}/"))
        for _f, _t in ((f"{_lk}_board.json", "board.json"), (f"{_lk}_sig.json", "sig.json"), (f"{_lk}_record.json", "record.json")):
            if os.path.exists(os.path.join(OUT, _f)): shutil.copy(os.path.join(OUT, _f), os.path.join(_ld, _t))
            elif os.path.exists(os.path.join(_ld, _t)): os.remove(os.path.join(_ld, _t))
    elif os.path.isdir(_ld):
        shutil.rmtree(_ld)
# owner 12/1 6:57 AM ("literally every single page we've made for nfl we now have a version for soccer, nba, and cfb"): each sport's own
# pages (build_sport_pages.py) go under its folder, only beside a boards page of this build - the folder above is rebuilt whole each time.
for _sk in _SPP.KIND:
    _sd = os.path.join(OUT, "sp", _sk); _root = os.path.join(SITE, _sk)
    if not (os.path.isdir(_sd) and os.path.exists(os.path.join(_root, "index.html"))): continue
    for _f in sorted(os.listdir(_sd)):
        if _f.endswith(".html"):
            made.append(place(os.path.join(_sd, _f), os.path.join(OUT, "img-none"), os.path.join(_root, _f[:-5]), f"/{_sk}/{_f[:-5]}/"))
        elif _f == "res.json":      # finals and player lines of the last graded days: what a saved slip of this sport is graded from
            shutil.copy(os.path.join(_sd, _f), os.path.join(_root, "res.json"))
if os.path.isdir(os.path.join(OUT, "data")):    # per-week box scores for /me/ slip grading (build_mydata.py)
    shutil.copytree(os.path.join(OUT, "data"), os.path.join(SITE, "data"), dirs_exist_ok=True)
try:   # owner 11/27: player -> team for the small logos beside saved legs on My BetSweep (a saved leg is "player|market|line", no team)
    # 11/27 night: every player with a projection this week comes first (in/proj_*.json: Player, Team), so a player whose game is already
    # over - his props have left the board - still has a team. The betslip uses it to tell that a saved slip's first game has kicked off.
    _pt = {}
    for _pf in ("proj_qb.json", "proj_rb.json", "proj_wr.json", "proj_te.json", "proj_k.json"):
        try:
            _pv = json.load(open(os.path.join(IN, _pf)))["values"]; _ph = {c: i for i, c in enumerate(_pv[0])}
            for _r in _pv[1:]:
                if len(_r) > max(_ph["Player"], _ph["Team"]) and _r[_ph["Player"]] and re.fullmatch(r"[A-Z]{2,3}", str(_r[_ph["Team"]]).strip() or ""): _pt.setdefault(str(_r[_ph["Player"]]).strip(), str(_r[_ph["Team"]]).strip())
        except Exception: pass
    _pt.update({l["pl"]: l["tm"] for l in json.load(open(os.path.join(OUT, "builder_data.json"))).get("legs", []) if l.get("tm") and not l.get("gl") and " or " not in l.get("pl", "")})
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True); json.dump(_pt, open(os.path.join(SITE, "data", "pteam.json"), "w"), separators=(",", ":"))
except Exception as _e: print("pteam.json not written:", _e)
if os.path.isdir(os.path.join(OUT, "promo")):   # promoted-bet cards for X / IG (and the home page's download buttons)
    shutil.copytree(os.path.join(OUT, "promo"), os.path.join(SITE, "promo"), dirs_exist_ok=True)
# 11/18 (owner: "Can you do the promo studio"): the Promo Studio at /studio/ - the owner's tool for putting a promo's exact legs and
# prices on his own art (assets/studio: one page and its fonts; built 11/3 on a side branch, never published until now). It reads the
# home page's promo cards in the browser, so nothing is built into it; it is noindex, left out of the sitemap and not in the menu.
if os.path.isdir(os.path.join(HERE, "assets", "studio")):
    shutil.copytree(os.path.join(HERE, "assets", "studio"), os.path.join(SITE, "studio"), dirs_exist_ok=True)
# ---- /b/ short bet links (shortlinks.py, owner 10/27): one landing page per promoted bet at /b/w<week>-<slot>/ with its square poster
# as the X / OG card, plus /b/ which lists this week's promoted bets and renders builder slips from Supabase (?s=<code>).
# The clone's b/ folder is copied over, never emptied, so last week's links keep working after their promo/ posters are replaced.
import shortlinks as SL
try: _promos = json.load(open(os.path.join(OUT, "promos.json")))
except Exception: _promos = []
# owner 11/1: /b/promos.json - this week's promoted bets leg by leg, for the slip-alerts promo watch (pushes the owner when a LIVE promo leg is hit by
# an injury, a weather turn or an owner note before kickoff)
try:
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True)
    json.dump([{"week": _p.get("week"), "slot": _p.get("slot"), "title": _p.get("title"), "status": _p.get("status", "LIVE"), "sweep": bool(_p.get("sweep")),   # sweep: the day's Daily Sweep (owner 11/10)
                # owner 11/17: what the "a slip just posted" alert needs (push/slip-alerts.ts promoUp) and the overlap check's result
                "fd": _p.get("fd"), "first_ko": _p.get("first_ko"), "result": _p.get("result") or "", "posted": _p.get("posted") or "", "shares": _p.get("shares") or [],
                "legs": [{"key": _l.get("key"), "who": _l.get("who"), "market": _l.get("market"), "gid": _l.get("gid"), "ko": _l.get("ko"), "disp": _l.get("disp")} for _l in (_p.get("legs") or [])]}
               for _p in _promos], open(os.path.join(SITE, "b", "promos.json"), "w"))
except Exception as _e: print("note: /b/promos.json not written:", _e)
# owner 11/20: /b/prominent.json - the big names the news push watches (prominent.py; slip-alerts newsUp reads it)
try:
    import prominent as _PROM
    _pl = _PROM.build(json.load(open(os.path.join(HERE, "in", "gamelog.json")))["values"])
    os.makedirs(os.path.join(SITE, "b"), exist_ok=True); json.dump(_pl, open(os.path.join(SITE, "b", "prominent.json"), "w"), separators=(",", ":"), ensure_ascii=False)
except Exception as _e: print("note: /b/prominent.json not written:", _e)
# 11/4 (owner: price-move alerts): /b/plus.json - the Model's Best plus-money + TD tier legs with the FanDuel price they were built at, so the
# price-moves workflow (.github/price_moves.py, every 30 min from the sheet mirror) can push the owner when the market moves toward one
try:
    _bd = json.load(open(os.path.join(OUT, "builder_data.json"))); _gko = {g["gid"]: g.get("ko") for g in _bd.get("games", [])}
    _plus = [{"key": f"{l['pl']}|{l['m']}|{int(round(l.get('ln') or 1))}", "fdkey": f"{str(l['pl']).lower()}|{l['m']}|{int(round(l.get('ln') or 1))}", "pl": l["pl"], "m": l["m"], "ln": l.get("ln"), "o": l.get("o"), "bk": l.get("bk"), "p": l.get("p"), "raw": l.get("raw_p"),
              "tier": l.get("tier"), "gid": l.get("g"), "ko": _gko.get(l.get("g")), "fd": (l.get("fd") or {}).get("u")}
             for l in _bd.get("legs", []) if l.get("tier") in ("plus", "td") and not l.get("gl") and not l.get("u")]
    json.dump({"week": _bd.get("week"), "built": _bd.get("built"), "legs": _plus}, open(os.path.join(SITE, "b", "plus.json"), "w"))
    print(f"wrote /b/plus.json: {len(_plus)} plus / TD tier legs with their build prices")
except Exception as _e: print("note: /b/plus.json not written:", _e)
# 11/4 (owner: FanDuel affiliate links): /b/aff.json from the sheet's 'AUTO - Settings' row "FanDuel affiliate" (template with {url}, or query params).
# Empty row = {} = the template's click hook does nothing. The deep links themselves are never changed (see template.html).
try:
    _st = json.load(open(os.path.join(IN, "settings.json"))); _st = _st.get("values", _st) if isinstance(_st, dict) else _st
    _aff = next((str(r[1]).strip() for r in _st if len(r) > 1 and str(r[0]).strip().lower() == "fanduel affiliate"), "")
    json.dump({"fd": _aff} if _aff else {}, open(os.path.join(SITE, "b", "aff.json"), "w")); print("wrote /b/aff.json:", "set" if _aff else "empty (no affiliate tag yet)")
except Exception as _e: print("note: /b/aff.json not written:", _e)
# 11/4 context desk: keep this week's trending list and consensus table on the site (data/) so the Tuesday grades (trending_grade.py,
# consensus_grade.py) can read what the model and the market said before the games, from git history if need be.
try:
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    for _fn in glob.glob(os.path.join(OUT, "trending_w*.json")) + glob.glob(os.path.join(OUT, "consensus_w*.json")):
        shutil.copy(_fn, os.path.join(SITE, "data", os.path.basename(_fn).replace("_", "-"))); print("kept", os.path.basename(_fn), "in data/")
except Exception as _e: print("note: context tables not kept:", _e)
# 11/4: /b/live-legs.json - the live page's tracked legs with their pregame chance (build_live.py); pinned per week by the feeds workflow for live_grade.py
try:
    shutil.copy(os.path.join(OUT, "live_legs.json"), os.path.join(SITE, "b", "live-legs.json")); print("wrote /b/live-legs.json (live page tracked legs + pregame chance)")
except Exception as _e: print("live-legs.json skipped:", _e)
_bll, _blb = ACCT._base_css()
def _blpage(inner, title="BetSweep"): return f"<title>{html.escape(title)}</title>\n{_bll}\n<style>{_blb}{SL.CSS}</style>\n{inner}"   # audit 11/10: every short-link page's tab title was just "BetSweep" (wrap() takes <title> from the body)
os.makedirs(os.path.join(SITE, "b"), exist_ok=True)
SHORT_LINKS = []
for _pr in _promos:
    if (_pr.get("checks") or {}).get("block"): continue
    _code = SL.promo_code(_pr); _d = os.path.join(SITE, "b", _code); os.makedirs(_d, exist_ok=True)
    _sq = os.path.join(OUT, "promo", f'{_pr["week"]}-{_pr["slot"]}-square.png'); _og = "/og.png"
    if os.path.exists(_sq): shutil.copy(_sq, os.path.join(_d, "card.png")); _og = f"/b/{_code}/card.png"
    _desc = f'{len(_pr["legs"])}-leg parlay · FanDuel {SL.odds_str(_pr["fd"]) if _pr.get("fd") else ""} · ' + " / ".join(l["who"] for l in _pr["legs"][:6]) + (" …" if len(_pr["legs"]) > 6 else "")
    open(os.path.join(_d, "index.html"), "w").write(wrap(_blpage(SL.promo_page(_pr), f'{_pr["title"]} · BetSweep'), f'{_pr["title"]} · BetSweep', _desc, f"/b/{_code}/", _og))
    SHORT_LINKS.append(SL.promo_url(_pr))
try: _bweek = int(json.load(open(os.path.join(OUT, "builder_data.json")))["week"])
except Exception: _bweek = ""
open(os.path.join(SITE, "b", "index.html"), "w").write(wrap(_blpage(SL.index_page(_promos, _bweek), "BetSweep bet links"), "BetSweep bet links", "Short links for every bet BetSweep posts: the legs, the model's number and one tap to FanDuel.", "/b/", "/og.png"))
try:   # owner 10/30: DraftKings / Hard Rock ids for this week's legs, so every short link gets DK + HR buttons (shortlinks.books_map)
    _bm = SL.books_map(json.load(open(os.path.join(OUT, "builder_data.json"))))
    json.dump(_bm, open(os.path.join(SITE, "b", "books.json"), "w"), separators=(",", ":")); print(f"short links: books.json {len(_bm['m'])} legs with DK/HR ids")
except Exception as _e: print("note: /b/books.json not written:", _e)
if SHORT_LINKS: print("short links: " + ", ".join(SHORT_LINKS))
try: shutil.copy(os.path.join(OUT, "stale.json"), os.path.join(SITE, "b", "stale.json"))   # 11/10: lines to check (stale_lines.py)
except Exception: pass
try:   # 11/10 (reprice.py): the session's Sweep says lines travel with the site, so a rebuild with no session re-uses them
    _v = json.load(open(os.path.join(OUT, "voice.json")))
    if _v.get("games"):
        json.dump(_v, open(os.path.join(SITE, "b", "voice.json"), "w"), ensure_ascii=False, separators=(",", ":")); print(f"voice: /b/voice.json {len(_v['games'])} game lines (week {_v.get('week')})")
except Exception: pass
weeks = []
for f in sorted(glob.glob(os.path.join(OUT, "results-week*.html"))):
    w = int(re.search(r"week(\d+)", f).group(1)); weeks.append(w)
    imgd = os.path.join(OUT, f"img-receipt-week{w}") if os.path.isdir(os.path.join(OUT, f"img-receipt-week{w}")) else os.path.join(OUT, "img-receipt")
    made.append(place(f, imgd, os.path.join(SITE, "receipts", f"week{w}"), f"/receipts/week{w}/"))
# receipts index lists every week in the archive tab too (older receipts already live in the deployed repo)
try:
    for r in json.load(open(os.path.join(IN, "archive.json")))["values"][1:]:
        if len(r) >= 3 and str(r[0]).strip() and ("claude.ai/artifact/" in str(r[2]) or "/receipts/week" in str(r[2])): weeks.append(int(float(r[0])))   # 11/5: rows may point at the site itself
except Exception: pass
weeks = sorted(set(weeks))

# ---- landing page ----
LANDING_CSS = """

:root{--bg:#0e1820;--card:#152230;--chalk:#1c2b3a;--ink:#efe9da;--mute:#97a5b3;--line:#2a3b4b;--red:#d7332a;--redtxt:#f0594e;--good:#5fcf93;--brand:'Barlow','Barlow Condensed',sans-serif;--display:'Barlow Condensed','IBM Plex Sans',sans-serif;--body:'IBM Plex Sans',system-ui,sans-serif;--plays:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%22360%22%20height%3D%22130%22%20viewBox%3D%220%200%20360%20130%22%20fill%3D%22none%22%20stroke%3D%22rgba%28239%2C233%2C218%2C0.16%29%22%20stroke-width%3D%221.6%22%20stroke-linecap%3D%22round%22%3E%0A%3Cpath%20d%3D%22M24%2018l10%2010m0-10l-10%2010M62%2088l10%2010m0-10l-10%2010M150%2020l10%2010m0-10l-10%2010M232%2096l10%2010m0-10l-10%2010M306%2026l10%2010m0-10l-10%2010M330%20100l10%2010m0-10l-10%2010M118%20112l10%2010m0-10l-10%2010%22%2F%3E%0A%3Ccircle%20cx%3D%2252%22%20cy%3D%2248%22%20r%3D%226%22%2F%3E%3Ccircle%20cx%3D%22192%22%20cy%3D%2266%22%20r%3D%226%22%2F%3E%3Ccircle%20cx%3D%22280%22%20cy%3D%2260%22%20r%3D%226%22%2F%3E%3Ccircle%20cx%3D%2296%22%20cy%3D%2226%22%20r%3D%226%22%2F%3E%3Ccircle%20cx%3D%22258%22%20cy%3D%22118%22%20r%3D%226%22%2F%3E%0A%3Cpath%20d%3D%22M52%2042C62%2022%2086%2020%20108%2016%22%20stroke-dasharray%3D%224%204%22%2F%3E%3Cpath%20d%3D%22M100%2013l9%202-5%208%22%2F%3E%0A%3Cpath%20d%3D%22M192%2060C206%2044%20222%2040%20238%2030%22%2F%3E%3Cpath%20d%3D%22M231%2027l9%202-5%208%22%2F%3E%0A%3Cpath%20d%3D%22M280%2066C270%2084%20256%2092%20240%20100%22%20stroke-dasharray%3D%224%204%22%2F%3E%3Cpath%20d%3D%22M247%2092l-8%207%2010%202%22%2F%3E%0A%3Cpath%20d%3D%22M96%2032C104%2050%20120%2060%20140%2066%22%2F%3E%3Cpath%20d%3D%22M132%2068l9-1-3-9%22%2F%3E%0A%3C%2Fsvg%3E");color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg) var(--plays) center/360px 130px repeat;color:var(--ink);font-family:var(--body);-webkit-font-smoothing:antialiased}
.hero{position:relative;width:100%;aspect-ratio:1600/595;min-height:300px;background:#0b0f15 var(--banner) center/cover no-repeat;border-bottom:1px solid var(--line)}
.hero::after{content:"";position:absolute;inset:auto 0 0 0;height:38%;background:linear-gradient(180deg,transparent,var(--bg))}
.pitch{position:relative;max-width:1360px;margin:-40px auto 0;padding:0 16px}
.pitch .card{position:relative;overflow:hidden;background:color-mix(in srgb,var(--card) 92%,transparent);border:1px solid var(--line);border-radius:14px;padding:26px 24px 22px;backdrop-filter:blur(6px)}
.pitch .card .mark{position:absolute;top:18px;right:20px;width:84px;height:84px;border-radius:50%;box-shadow:0 6px 18px rgba(0,0,0,.45);transform:rotate(-8deg)}
.pitch h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:clamp(28px,4.6vw,44px);letter-spacing:-.02em;margin:0 0 8px;line-height:1.12;max-width:900px;padding-right:100px}
.pitch h1 span{text-decoration:underline;text-decoration-color:var(--red);text-decoration-thickness:3px;text-underline-offset:5px}
.pitch p.lede{font-size:clamp(15px,1.8vw,17px);line-height:1.55;color:var(--mute);max-width:760px;margin:0 0 14px}
.stats{display:flex;flex-wrap:wrap;gap:6px 20px;font-family:var(--body);font-weight:500;letter-spacing:0;text-transform:none;font-size:13.5px;color:var(--mute);margin:0 0 8px}
.stats b{font-family:var(--display);font-weight:700;color:var(--ink);font-size:18px;margin-right:4px;font-variant-numeric:tabular-nums}
.social{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 4px}
.social a{display:inline-flex;align-items:center;gap:6px;min-height:36px;text-decoration:none;color:var(--ink);font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.05em;text-transform:uppercase;border:1.5px solid var(--line);border-radius:8px;padding:0 12px}
.social a:hover{border-color:var(--red)}
.social a small{font-family:var(--body);font-weight:500;text-transform:none;letter-spacing:0;color:var(--mute)}
.sec{max-width:1360px;margin:30px auto 0;padding:0 16px}
.sec h2.t{font-family:var(--display);font-weight:700;letter-spacing:.01em;text-transform:none;font-size:22px;line-height:1.1;color:var(--ink);margin:0 0 14px;padding-bottom:12px;position:relative;display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px}
.sec h2.t::after{content:"";position:absolute;left:0;bottom:0;width:54px;height:8px;background:var(--brush) no-repeat left center/100% 100%}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}
.tile{position:relative;display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;text-decoration:none;color:var(--ink);transition:transform .15s,border-color .15s}
.tile:hover{transform:translateY(-2px);border-color:var(--red)}
.tile img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;object-position:top;border-bottom:1px solid var(--line);filter:saturate(.95)}
.tile .ph{aspect-ratio:16/9;display:grid;place-items:center;background:var(--chalk) var(--plays) center/360px 130px repeat;border-bottom:1px solid var(--line)}
.tile .ph span{font-family:var(--brand);font-style:italic;font-weight:800;font-size:64px;color:var(--red);opacity:.7}
.tile .ph img.bsph{width:84px;height:84px;border-radius:50%;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.tb{padding:14px 16px 16px;display:flex;flex-direction:column;gap:6px;flex:1}
.tb small{font-family:var(--display);font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:11.5px;color:var(--red)}
.tb h2{margin:0;font-family:var(--display);font-weight:700;font-size:24px;letter-spacing:.02em}
.tb p{margin:0;color:var(--mute);line-height:1.5;font-size:14px;flex:1}
.tb b{font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:12.5px;margin-top:4px}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;position:relative}
@media (max-width:560px){.gal{grid-template-columns:repeat(2,1fr)}}
.gal a{display:block;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--chalk)}
.gal a:hover{border-color:var(--red)}
.gal img{display:block;width:100%;aspect-ratio:1/1;object-fit:contain;background:#0b0f15}
.feed{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px 10px;position:relative;overflow:hidden}
.feed::before{content:"";position:absolute;left:-30px;bottom:-40px;width:160px;height:110px;background:var(--red);clip-path:polygon(0 0,70% 30%,100% 100%,0 100%);opacity:.9}
.feed .wrap{position:relative;min-height:120px}
.feed .fallback{color:var(--mute);font-size:14px;line-height:1.5;margin:0}
.feed .fallback a{color:var(--ink)}
.how{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.how div{background:color-mix(in srgb,var(--card) 75%,transparent);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.how h3{margin:0 0 6px;font-family:var(--display);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:12.5px;color:var(--red)}
.how p{margin:0;color:var(--mute);font-size:14px;line-height:1.5}
footer{max-width:1360px;margin:34px auto 0;padding:18px 16px 40px;border-top:1px solid var(--line);color:var(--mute);font-size:12.5px;line-height:1.6}
footer .tag{font-family:var(--display);font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--ink);font-size:13px;margin-bottom:6px}
footer .tag i{color:var(--red);font-style:normal}
@media (max-width:560px){ .tile img,.tile .ph{aspect-ratio:16/6} .tb p{font-size:13px} .pitch{margin-top:-18px} .pitch .card{padding:20px 16px 18px} .pitch .card .mark{width:58px;height:58px;top:14px;right:14px} .pitch h1{padding-right:66px} }
/* audit 11/10: on a phone the 14 "Everything on BetSweep" tiles ran about 5,000px (a picture, a headline and four lines of copy each) -
   a fifth of the home page. Two compact columns there: tag, name, Open. The pictures and the copy stay on wide screens. */
@media (max-width:760px){ .tiles{grid-template-columns:1fr 1fr;gap:8px} .tile img,.tile .ph{display:none} .tile .tb{padding:11px 12px 10px;gap:3px} .tile .tb p{display:none} .tile .tb h2{font-size:18px;line-height:1.12} .tile .tb small{font-size:10.5px} .tile .tb b{font-size:11.5px;margin-top:2px} }
"""

# 11/10 evening: the pages made from home-page sections (/best/ /slate/ /news/ /targets/ /all/) share one head: title, one-line
# introduction, then the sections. Also the home page's doors grid and its footer line.
WK_CSS = """
/* Model's Best: a list of leg cards opens on its first five; .bcapx is a card folded behind the "Show all" button (BEST_TABS_JS) */
article.play.bcapx{display:none} .tdnewsmore.bmore{margin:12px 0 4px} .tdnewsmore.bmore[hidden]{display:none}
.wk{max-width:1360px;margin:14px auto 0;padding:0}
.wkh{max-width:1360px;margin:0 auto;padding:0 16px} .wkh h1{margin:0 0 6px;font-family:var(--brand);font-style:italic;font-weight:800;font-size:40px;letter-spacing:-.02em;line-height:1} .wkh .lead{margin:0;color:var(--mute);font-size:15px;line-height:1.5;max-width:70ch}
.wk .sec:first-of-type{margin-top:18px}
.nwf{display:flex;gap:6px;overflow-x:auto;padding:2px 0 10px;scrollbar-width:none;-webkit-overflow-scrolling:touch} .nwf::-webkit-scrollbar{display:none}
.nwf button.bsfav::before{content:"\\2605";margin-right:5px;font-size:.82em;color:var(--red)} .nwf button.bsfav.on::before{color:inherit}
.nwf button{flex:none;font:inherit;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.05em;text-transform:uppercase;min-height:36px;padding:0 12px;border-radius:8px;border:1.5px solid var(--line);background:transparent;color:var(--ink);cursor:pointer} .nwf button.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.nwh:first-of-type{margin-top:6px}
@media (max-width:560px){ .wkh h1{font-size:34px} }
"""
WK_TABS_CSS = """
.wk > .wktabs{max-width:1360px;margin:14px auto 0;padding:8px 16px}   /* a direct child of the page so the row can stay pinned for its whole length */
.wk .wktabs + .sec{margin-top:12px}
#news .fxtabs{margin-bottom:4px}
.fxtabs .tab.zero{opacity:.45}
.nwgrp .nwcap{margin:2px 0 8px;color:var(--mute);font-size:12.5px;line-height:1.4}
.nwgrp .tdnewsl li{cursor:pointer} .nwgrp .tdnewsl li[hidden]{display:none}
.nwgrp .tdnewsl li p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.nwgrp .tdnewsl li.open p{display:block;overflow:visible}
.nwgrp .tdnewsl li:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.nwgrp .nwe[hidden]{display:none}
.nwgrp .nwmore[hidden]{display:none}
"""
# /best/: tabs from the page's own blocks. A link to /best/#parlay (Today's "Every game") opens on that tab.
BEST_TABS_JS = r"""(function(){
  var host = document.getElementById('wktabs'), main = document.querySelector('main.wk'), TABS = __TABS__; if(!host || !main || !window.bsTabs || TABS.length < 2) return;
  var best = document.getElementById('best');
  function has(id){ return TABS.some(function(t){ return t.id === id; }); }
  var h = (location.hash || '').slice(1), start = has(h) ? h : (h === 'best' ? TABS[0].id : null);
  var T = bsTabs.mount(host, TABS, { root: main, key: 'bs_tab_best', start: start, onShow: function(id){ if(best) best.classList.toggle('fxoff', !best.querySelector('[data-tab="' + id + '"]')); } });
  // the number on a tab = cards a visitor can still bet (kicked-off cards and ruled-out players' cards are not counted)
  /* owner 11/28 1:15 AM ("keep trimming where it makes sense site wide"; the why lines had taken this page from 4.5 to 5.3 phone screens):
     a list of leg cards opens on its first five that can still be bet, and one button shows the rest. A list of six is left alone -
     a button to reveal one card is not a saving. The tab's number still counts every card. */
  var CAP = 5, openL = {};
  function cap(){ [].forEach.call(main.querySelectorAll('.plays'), function(grid, gi){
    var cards = [].filter.call(grid.children, function(c){ return c.matches && c.matches('article.play'); }); if(!cards.length) return;
    cards.forEach(function(c){ c.classList.remove('bcapx'); });
    var live = cards.filter(function(c){ return !c.hidden && !c.classList.contains('started') && getComputedStyle(c).display !== 'none'; });
    var more = grid.nextElementSibling && grid.nextElementSibling.classList.contains('bmore') ? grid.nextElementSibling : null;
    if(live.length > CAP + 1 && !openL[gi]){ live.slice(CAP).forEach(function(c){ c.classList.add('bcapx'); });
      if(!more){ more = document.createElement('button'); more.type = 'button'; more.className = 'tdnewsmore bmore'; grid.parentNode.insertBefore(more, grid.nextSibling); more.addEventListener('click', function(){ openL[gi] = 1; cap(); }); }
      more.hidden = false; more.textContent = 'Show all ' + live.length; }
    else if(more) more.hidden = true; }); }
  function counts(){ cap(); TABS.forEach(function(t){ var n = 0;
    [].forEach.call(main.querySelectorAll('[data-tab="' + t.id + '"]'), function(p){ [].forEach.call(p.querySelectorAll('article.play, .parlay, .pmini'), function(c){ if(!c.hidden && !c.classList.contains('started') && (c.classList.contains('bcapx') || getComputedStyle(c).display !== 'none')) n++; }); });
    T.count(t.id, n); var b = host.querySelector('[data-t="' + t.id + '"]'); if(b) b.classList.toggle('zero', !n); }); }
  counts(); setTimeout(counts, 1500); setInterval(counts, 60000); document.addEventListener('bs-risk', function(){ setTimeout(counts, 60); });
  window.addEventListener('hashchange', function(){ var x = (location.hash || '').slice(1); if(has(x)) T.show(x); });
})();"""
NEWS_JS = r"""(function(){
  var f = document.getElementById('nwf'), sec = document.getElementById('news'); if(!f || !sec) return;
  var grps = [].slice.call(sec.querySelectorAll('.nwgrp')), host = document.getElementById('wktabs'), none = document.getElementById('nwnone'), team = '', T = null;
  // 11/27 late: a group opens with its first 24 notes (31 "Out" notes ran the page to 5.6 phone screens); one button shows the rest.
  // 11/28 (owner: "keep trimming where it makes sense site wide"): 12, the count Usage and Trend check open on - the page was still 4.8 screens.
  var CAP = 12, openG = {};
  if(host && window.bsTabs && grps.length > 1) T = bsTabs.mount(host, grps.map(function(g){ return { id: g.getAttribute('data-tab'), label: g.getAttribute('data-label') }; }), { root: sec, key: 'bs_tab_news' });
  function apply(){ var total = 0, first = null, cur = T ? T.cur() : null, curN = 0;
    if(!grps.length){   // one group only: the plain list
      [].forEach.call(sec.querySelectorAll('.tdnewsl li'), function(li){ var on = !team || li.getAttribute('data-team') === team; li.hidden = !on; if(on) total++; });
      [].forEach.call(sec.querySelectorAll('.tdnewsl'), function(ul){ var any = ul.querySelector('li:not([hidden])'); ul.hidden = !any; if(ul.previousElementSibling) ul.previousElementSibling.hidden = !any; }); }
    grps.forEach(function(g){ var n = 0, id = g.getAttribute('data-tab'), cap = openG[id] ? 1e9 : CAP;
      [].forEach.call(g.querySelectorAll('.tdnewsl li'), function(li){ var on = !team || li.getAttribute('data-team') === team; if(on) n++; li.hidden = !(on && n <= cap); });
      var mb = g.querySelector('.nwmore'); if(mb){ mb.hidden = n <= cap; mb.textContent = 'Show all ' + n + ' notes'; }
      var e = g.querySelector('.nwe'); if(e) e.hidden = n > 0;
      if(T){ T.count(id, n); var b = host.querySelector('[data-t="' + id + '"]'); if(b) b.classList.toggle('zero', !n); }
      total += n; if(n && !first) first = id; if(id === cur) curN = n; });
    if(none) none.hidden = total > 0;
    if(T && !curN && first) T.show(first, true); }   // the team has nothing in the group on screen: go to the first one that does
  f.addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; team = b.getAttribute('data-t') || ''; openG = {};
    [].forEach.call(f.children, function(x){ x.classList.toggle('on', x === b); }); apply(); });
  sec.addEventListener('click', function(e){ var b = e.target.closest('.nwmore'); if(!b) return; openG[b.parentNode.getAttribute('data-tab')] = 1; apply(); });
  // a note is two lines until it is tapped
  function tog(li){ var open = li.classList.toggle('open'); li.setAttribute('aria-expanded', open ? 'true' : 'false'); }
  [].forEach.call(sec.querySelectorAll('.nwgrp .tdnewsl li'), function(li){ li.setAttribute('tabindex', '0'); li.setAttribute('role', 'button'); li.setAttribute('aria-expanded', 'false'); });
  sec.addEventListener('click', function(e){ var li = e.target.closest('.nwgrp .tdnewsl li'); if(li && !e.target.closest('a')) tog(li); });
  sec.addEventListener('keydown', function(e){ if(e.key !== 'Enter' && e.key !== ' ') return; var li = e.target.closest('.nwgrp .tdnewsl li'); if(li && e.target === li){ e.preventDefault(); tog(li); } });
  /* 11/28 (owner: "Yes all of them" - your team on Boards, Live and News): the reader's team (bs_fav, chosen on Today or My BetSweep, kept
     on this device) has its chip first after All teams, with a star. A tap filters as before; a team with no note has no chip. */
  function favChip(){ var t = ''; try { t = localStorage.getItem('bs_fav') || ''; } catch(e){}
    var bs = [].slice.call(f.querySelectorAll('button[data-t]')); bs.forEach(function(b, i){ if(b.dataset.ord == null) b.dataset.ord = i; b.classList.toggle('bsfav', !!t && b.getAttribute('data-t') === t); });
    var rank = function(b){ return (b.classList.contains('bsfav') ? -500 : 0) + (+b.dataset.ord); }, want = bs.slice().sort(function(x, y){ return (x.getAttribute('data-t') ? rank(x) : -1e6) - (y.getAttribute('data-t') ? rank(y) : -1e6); });
    if(want.some(function(b, i){ return b !== bs[i]; })) want.forEach(function(b){ f.appendChild(b); }); }
  favChip(); window.addEventListener('storage', function(e){ if(e.key === 'bs_fav') favChip(); });
  apply();
})();"""
HOME_COMPACT_CSS = """
/* 11/10 evening: the short home page */
.hfoot{max-width:1360px;margin:26px auto 40px;padding:0 16px;color:var(--mute);font-size:12px;line-height:1.55} .hfoot a{color:var(--ink)}
.plays.teaser > [hidden]{display:none} #bestt .tznote a{color:var(--ink)}
@media (max-width:760px){
  .sec{margin-top:24px}
  #record .rec{grid-template-columns:1fr 1fr;gap:8px} #record .rec div{padding:10px 12px} #record .rec b{font-size:24px} #record .rec span{font-size:12px;line-height:1.35}
  .tdnewsl li p{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
}
"""

def posts_gallery():
    if not POSTS_DIR or not os.path.isdir(POSTS_DIR): return ""
    files = sorted([f for f in os.listdir(POSTS_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif")) and not f.startswith(".")], reverse=True)[:6]
    if not files: return ""
    os.makedirs(os.path.join(SITE, "p"), exist_ok=True)
    shown = []
    for f in files:   # web-size copies (phone uploads are often 3+ MB); originals stay in the repo's posts/ untouched
        src = os.path.join(POSTS_DIR, f); dst = os.path.join(SITE, "p", os.path.splitext(f)[0] + ".jpg")
        try:
            from PIL import Image
            im = Image.open(src).convert("RGB"); im.thumbnail((1000, 1000)); im.save(dst, "JPEG", quality=86, optimize=True); shown.append(os.path.basename(dst))
        except Exception:
            shutil.copy2(src, os.path.join(SITE, "p", f)); shown.append(f)
    return '<div class="gal">' + "".join(f'<a href="https://x.com/bet_sweep" target="_blank" rel="noopener"><img src="/p/{html.escape(f)}" alt="BetSweep post" loading="lazy"></a>' for f in shown) + '</div>'

def landing(weeks):
    import datetime as _dt
    bj = json.load(open(os.path.join(IN, "boards.json")))["values"]; week = int(float(bj[1][1]))
    try: nlegs = len(json.load(open(os.path.join(OUT, "builder_data.json")))["legs"])
    except Exception: nlegs = 0
    try: nftd = json.load(open(os.path.join(OUT, "firsttd_top.json")))["games"]; nftd = sum(1 for _ in open(os.path.join(OUT, "firsttd.html")).read().split('<tr class=')) - 1
    except Exception: nftd = 0
    ngames = len([f for f in glob.glob(os.path.join(OUT, "img", "*-story.png")) if not f.endswith("summary-story.png")])
    stamp = _dt.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")).strftime("%a %-m/%-d %-I:%M %p")
    latest = max(weeks) if weeks else None
    GAL = posts_gallery()
    tiles = [
        ("/boards/", "Matchup Boards", f"Week {week}", "One board per game: projected score, game-script odds, weather, every skill player's projected stats colored by the matchup, the best FanDuel leg for each, and a model-priced same-game slip.", "/boards/img/summary.png"),
        ("/build/", "Parlay Builder", (f"{nlegs:,} legs priced" if nlegs else "Live"), "Every FanDuel player prop on the slate against the model. Filter, fade lines up or down, drag to a target price, see each player's last five games and what the defense allows, then send the slip straight to FanDuel.", ("/build/img/preview.png" if os.path.exists(os.path.join(OUT, "img-build", "preview.png")) else None)),
        ("/live/", "Live", "Game day", "During the games: every leg the model liked that has not happened yet, against the live box score, with the model's chance from here. Built for live betting.", None),
        ("/team/", "Fantasy", "Sleeper import + builder", "Import your Sleeper league or build a lineup by hand and get the model's start/sit calls, the bench moves it would make, and the waiver targets it likes this week.", None),
        ("/trade/", "Trade Calculator", "Rest of season · superflex + TE premium", "Trade values built from the model's own game data, not a vote: points above the replacement starter for your format over the games left, with superflex, TE-premium, scoring and league-size toggles that recompute every value on the page.", None),
        ("/player/", "Players", "One page per player", "Every player with a prop or a role: his lines at FanDuel, DraftKings and Hard Rock against the model, how often he has cleared them, his offense vs the defense, snap share and game log.", None),
        ("/benefits/", "Who Benefits", "Injuries this week", "When a starter is ruled out: where his snaps, targets and carries went in the games he already missed, with each teammate's best-priced leg - books are often slow on the backup.", None),
        ("/usage/", "Usage Trends", "Rising and falling roles", "Whose snaps, targets and carries are growing or shrinking over the last three games, with the injury context that explains a fill-in bump or a dip from playing hurt.", None),
        ("/stocks/", "Stock Market", "Rising players, in graphs", "The top risers at quarterback, running back, wide receiver and tight end, each with a graph of his fantasy points game by game. Tap a player to graph any of his stats; the search finds anyone.", None),   # owner 11/22
        ("/firsttd/", "First TD", f"{nftd} players" if nftd else f"Week {week}", "Who scores first in every game: the model's first-touchdown probability for every active skill player, the fair odds, and FanDuel's first touchdown scorer price with the edge.", None),
        ("/pairs/", "Either-or TDs", "Two names, one leg", "FanDuel sells \"A or B to score\" as one leg. Pick the two players and see the chance one of them scores, the fair price, and whether the pair is worth more or less than its two singles. Type FanDuel's price and it says what you are paying.", None),   # owner 11/8-11/10
        ("/shop/", "Line Shop", "Same leg, better price", "Every leg on the board where DraftKings or Hard Rock pays more than FanDuel, biggest gap first, with a button straight to the better price.", None),
        ("/hunches/", "Hunches", "Leads with the evidence", "Lead backs against soft run defences, receivers with the cornerback matchup, quarterbacks against leaky secondaries, streaks, weather and returns from injury. Every hunch shows its evidence, the case against it and a verdict.", None),
        ("/boost/", "Boost Finder", "Make a boost count", "Got a profit boost? Enter its rules and the model finds the slip that was closest to fair before the boost, so the boost does the most work. A checker for same-game boosts too.", None),
        ("/teasers/", "Teaser Finder", "6, 6.5 and 7 points", "Every spread and total teased 6, 6.5 and 7 points, scored by the model: which teased legs clear your book's two-leg price, and the classic pairs that cross both 3 and 7.", None),
        ("/sweep/", "Sweep My Slip", "Before you place it", "Screenshot any FanDuel slip, yours or one somebody posted, and get a plain verdict: its chance against its price, the weakest leg, and an easier swap one tap applies. The picture is read on your phone and never leaves it.", None),   # owner 11/10
        ("/survivor/", "Survivor Planner", "Elimination pools", "One team a week, never the same team twice: mark who you have used and get the best pick this week and the best team for every week left, so you do not burn one you will need later. Works for any pool you are in.", None),   # owner 11/10
        ("/beat/", "Beat the Model", "Your five vs its five", "Pick five FanDuel player props for the week and go head to head with the model's five. Hits count, not odds; Tuesday grades everyone and the leaderboard keeps the season score.", None),
        ("/receipts/", "Receipts", (f"Week {latest} graded" if latest else "Coming Tuesday"), "What we said before kickoff and what happened. Every projection frozen before the games, graded after, biggest beats and busts included. Nothing is edited after the fact.", (f"/receipts/week{latest}/img/summary.png" if latest else None)),
        ("/season/", "Season to date", "Running record", "Projection error by position week by week and the FanDuel leg record, all from pre-kickoff snapshots.", "/season/img/summary.png"),
        ("/badbeats/", "Missed by one", (f"Week {latest} bad beats" if latest else "Bad beats"), "The week's most painful FanDuel misses: favorites that came up one catch or a few yards short, and our own promos that lost by a single leg.", None),   # owner 11/10 (badbeats.py); audit 11/10: the page had no link anywhere
        ("/guide/", "How to read BetSweep", "New here? Start here", "What every color, rank, percentage and chip on the site means: matchups, model % vs book %, edge, confidence grades, flags and the betslip.", None),
    ]
    # audit 11/10: a tile picture is used only when the file is in this build - /boards/img/summary.png and the latest receipt's
    # summary.png are no longer rendered, and the hard-coded paths showed as two broken images on the home page
    tiles = [(href, name, tag, desc, img if (img and os.path.exists(os.path.join(SITE, img.lstrip("/")))) else None) for href, name, tag, desc, img in tiles]
    tile_html = "".join(
        f'<a class="tile" href="{href}">' + (f'<img src="{img}" alt="" loading="lazy">' if img else '<div class="ph"><img class="bsph" src="/app/icon-192.png" alt="BetSweep"></div>') +
        f'<div class="tb"><small>{html.escape(tag)}</small><h2>{html.escape(name)}</h2><p>{html.escape(desc)}</p><b>Open →</b></div></a>'
        for href, name, tag, desc, img in tiles)
    legs_stat = f'<span><b>{nlegs:,}</b> FanDuel legs priced</span>' if nlegs else ''
    import home as HOME, live as LIVE
    home_html, home_js = HOME.sections(IN, OUT, latest)
    global LANDING_HOME_PARTS
    # owner 11/10 9:39 PM: the home page is short now - eight doors instead of the twenty-tile directory (which is /all/, written from the menu)
    doors = [("/boards/", "Matchup Boards", "One board per game"), ("/build/", "Parlay Builder", (f"{nlegs:,} legs priced" if nlegs else "Every prop, priced")), ("/best/", "Model's Best", "The week's edges"),
             ("/live/", "Live", "Your legs vs the box score"), ("/player/", "Players", "Lines, hit rates, logs"), ("/team/", "Fantasy", "Start / sit, trades, DFS"),
             ("/receipts/", "Receipts", (f"Week {latest} graded" if latest else "Every week, graded")), ("/all/", "Every page", "The whole site on one screen")]
    doors_html = ('<section class="sec" id="doors"><h2 class="t">Where to next</h2><div class="nxl doors">'
                  + "".join(f'<a href="{h}"><b>{html.escape(t)}</b><small>{html.escape(d)}</small></a>' for h, t, d in doors) + '</div></section>\n')
    LANDING_HOME_PARTS = {"home_html": home_html, "home_js": home_js, "tiles": tile_html, "gal": GAL, "blocks": dict(HOME.BLOCKS), "doors": doors_html}
    return ('<title>BetSweep</title>\n'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:ital,wght@1,800&family=Barlow+Condensed:wght@500;600;700;800&family=IBM+Plex+Sans:wght@400;500;600&display=swap">\n'
            '<style>' + LANDING_CSS + HOME.HOME_CSS + LIVE.LIVE_CSS + f'.hero{{--banner:url("data:image/png;base64,{BANNER}")}}' + '</style>\n'
            '<section class="hero" role="img" aria-label="BetSweep - Picks. Data. Edge. Sweep."></section>\n'
            '<section class="pitch"><div class="card"><img class="mark" src="/favicon.png" alt="">\n'
            ' <h1>The model\'s picks, <span>graded against the sportsbooks</span> every week.</h1>\n'
            ' <p class="lede">Every NFL skill player projected, every FanDuel prop priced against it, and the receipts shown afterward. Boards land Thursday morning, refresh through Sunday\'s inactives and get graded Tuesday.</p>\n'
            f' <div class="stats"><span><b>Week {week}</b> on the board</span><span><b>{ngames}</b> games</span>{legs_stat}<span>updated {html.escape(stamp)} CT</span></div>\n'
            ' <div class="social"><a href="https://x.com/bet_sweep" target="_blank" rel="noopener">X <small>@bet_sweep</small></a><a href="https://www.instagram.com/bet_sweep" target="_blank" rel="noopener">Instagram <small>@bet_sweep</small></a></div>\n'
            '</div></section>\n'
            + home_html + '\n'
            '<section class="sec"><h2 class="t">Everything on BetSweep</h2><div class="tiles">' + tile_html + '</div></section>\n'
            '<section class="sec"><h2 class="t">Latest from @bet_sweep</h2><div class="feed"><div class="wrap">' + (GAL or
            '<a class="twitter-timeline" data-theme="dark" data-chrome="noheader nofooter noborders transparent" data-tweet-limit="3" data-dnt="true" href="https://twitter.com/bet_sweep?ref_src=twsrc%5Etfw">'
            '<p class="fallback">Recent posts from <a href="https://x.com/bet_sweep">@bet_sweep on X</a> \u2014 matchup cards, slips and receipts as they drop.</p></a>'
            '<script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>') + '<p class="fallback" style="margin-top:10px;font-size:12.5px">Follow <a href="https://x.com/bet_sweep">@bet_sweep on X</a> and <a href="https://www.instagram.com/bet_sweep">Instagram</a> for cards, slips and receipts as they drop.</p></div></div></section>\n'
            '<section class="sec"><h2 class="t">How it works</h2><div class="how">\n'
            ' <div><h3>Model first</h3><p>Projections come from usage, matchups, game script and injuries \u2014 the price is only used to find where FanDuel is off. Odds are never the input.</p></div>\n'
            ' <div><h3>Edge, not hype</h3><p>Every leg shows the model\'s hit rate next to what the price requires. The difference is the edge; +2 is value, +5 is strong. Nothing is called a lock.</p></div>\n'
            ' <div><h3>Frozen, then graded</h3><p>Projections and legs are snapshotted before kickoff and graded after. The receipts page is the scoreboard \u2014 including the misses.</p></div>\n'
            ' <div><h3>Built to bet from</h3><p>Fade lines, set a target payout, check a player\'s last five and the defense\'s, then send the slip to FanDuel in one tap.</p></div>\n'
            '</div></section>\n'
            '<footer><div class="tag">BetSweep™ · Picks. Data. Edge. <i>Sweep.</i></div><div class="social" style="margin:0 0 10px"><a href="https://x.com/bet_sweep" target="_blank" rel="noopener">X <small>@bet_sweep</small></a><a href="https://www.instagram.com/bet_sweep" target="_blank" rel="noopener">Instagram <small>@bet_sweep</small></a><a href="mailto:support@betsweep.co">Email <small>support@betsweep.co</small></a></div>Information and analysis only, not betting advice; no outcome is guaranteed. 21+ (18+ where permitted). If gambling is a problem for you or someone you know, call 1-800-GAMBLER. BetSweep is not affiliated with FanDuel or the NFL. Questions, corrections or a leg that graded wrong: <a href="mailto:support@betsweep.co" style="color:var(--ink)">support@betsweep.co</a>. BetSweep may earn a commission when you bet through links on this site; it never changes a pick or a grade. <span style="display:block;margin-top:8px">© 2026 BetSweep LLC. BetSweep™ is a trademark of BetSweep LLC (U.S. Serial No. 50169404). · <a href="/terms/" style="color:var(--ink)">Terms of Use</a> · <a href="/privacy/" style="color:var(--ink)">Privacy</a> · <a href="/responsible-gambling/" style="color:var(--ink)">Responsible gambling &amp; disclosures</a> · <a href="/how/#data" style="color:var(--ink)">Data sources</a></span></footer>\n'
            '<script>' + LIVE.LIVE_JS + '</script>\n' + home_js + '\n')

# receipts index + 404 (audit 10/26): small standalone pages with the site's base styles - they used to reuse the whole boards page
# (838KB with the boards' slip data and betslip script for two links), the 404 still said "Receipts", and "This week's boards" pointed at /.
def _simple(title, inner):
    _link, _base = ACCT._base_css()
    return (f"<title>{html.escape(title)}</title>\n{_link}\n<style>{_base}"
            ".sp{max-width:760px;margin:22px auto 30px}.sp h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;line-height:1;margin:0 0 8px;letter-spacing:-.01em}"
            ".sp p{color:var(--mute);line-height:1.5;margin:4px 0 14px}.sp .wk{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:12px 0 18px}"
            ".sp .wk a{display:block;padding:14px 16px;border:1px solid var(--line);border-radius:14px;background:var(--card);text-decoration:none;color:var(--ink)}.sp .wk a:hover{border-color:var(--red)}"
            ".sp .wk a b{display:block;font-family:var(--brand);font-style:italic;font-weight:800;font-size:24px;line-height:1;margin-bottom:6px}.sp .wk a small{color:var(--mute);font-size:13px}"
            ".sp .go{display:flex;flex-wrap:wrap;gap:8px}.sp .go a{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border-radius:8px;border:1.5px solid var(--line);color:var(--ink);text-decoration:none;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.05em;text-transform:uppercase}.sp .go a:hover{border-color:var(--red)}"
            f"</style>\n<div class=\"sp\">{inner}</div>")
_prw = {}
try:
    _pv = json.load(open(os.path.join(HERE, "in", "promos.json")))["values"]; _ph = {c: i for i, c in enumerate(_pv[0])}
    for _r in _pv[1:]:
        _r = _r + [""] * (len(_pv[0]) - len(_r)); _res = str(_r[_ph["Result"]]).strip().lower()
        if _res not in ("hit", "cashed", "missed", "miss", "lost"): continue
        _w = int(float(_r[_ph["Week"]])); _d = _prw.setdefault(_w, [0, 0]); _d[0 if _res in ("hit", "cashed") else 1] += 1
except Exception: pass
_cards = "".join(f'<a href="/receipts/week{w}/"><b>Week {w}</b><small>{"posted slips " + str(_prw[w][0]) + "–" + str(_prw[w][1]) if w in _prw else "every leg graded"}</small></a>' for w in sorted(weeks, reverse=True)) or "<p>No receipts yet.</p>"
# owner 11/16 ("I don't want the lost promos on the today/home page. Just in receipts somewhere."): this week's promoted bets that
# have lost a leg, listed here until Tuesday's receipt has them (home.lost_block: the sheet's misses + the game log's).
try:
    import home as _HML
    _LOST_HTML = _HML.lost_block(IN, WEEK_NOW, OUT)
except Exception as _e: print("note: this week's misses skipped on /receipts/:", _e); _LOST_HTML = ""
_rec = _simple("BetSweep Receipts", '<h1>Receipts</h1><p>Every week we freeze the model\'s legs and game calls before kickoff, then grade them against the box scores - hits and misses. Pick a week, or see the whole season.</p>'
               f'<div class="wk">{_cards}</div><div class="go"><a href="/season/">Season to date</a><a href="/boards/">This week\'s boards</a></div>' + _LOST_HTML)
os.makedirs(os.path.join(SITE, "receipts"), exist_ok=True)
open(os.path.join(SITE, "receipts", "index.html"), "w").write(wrap(_rec, "BetSweep Receipts", "Every weekly receipt: what the model said before kickoff and what happened.", "/receipts/", "/og.png"))
open(os.path.join(SITE, "index.html"), "w").write(wrap(landing(weeks), "BetSweep", "NFL projections priced against FanDuel, graded every week. Matchup boards, a parlay builder with FanDuel links, and receipts.", "/", "/og.png"))
_404 = _simple("Page not found · BetSweep", '<h1>Page not found</h1><p>That page moved or never existed. Try one of these:</p><div class="go"><a href="/">Home</a><a href="/boards/">Matchup boards</a><a href="/build/">Parlay builder</a><a href="/receipts/">Receipts</a></div>'
               # owner 10/31: names on the boards / builder link to /player/<slug>/; a player with no page this week (deep backup) or two players
               # sharing a name (their pages carry a -team suffix) land here - send them to the Players directory searched for that name
               '<script>(function(){var m=location.pathname.match(/^\\/player\\/([a-z0-9-]+)\\/?$/);if(m)location.replace("/player/?q="+encodeURIComponent(m[1].replace(/-/g," ")));})();</script>'
               # 12/2: a Game Desk page that is not there (a link to last week's game, or a week the Desk was not built) goes to the Desk's slate
               '<script>(function(){var m=location.pathname.match(/^\\/lab\\/merged\\/([A-Z]{2,3}-[A-Z]{2,3})\\/?$/);if(m)location.replace("/lab/merged/");})();</script>')
open(os.path.join(SITE, "404.html"), "w").write(wrap(_404, "BetSweep", "Page not found", "/404.html", "/og.png"))
# ---- 11/4 (owner: page weight): the masthead logo (128 KB) and banner (231 KB) were inlined as base64 into every page, 385 pages a build -
# 360 KB per page view that no cache could share. They are now files (/logo.png, /banner.jpg, cached once by the browser and the service
# worker) and every written page points at them. The data: URLs are replaced by exact string match, so nothing else in a page changes.
try:
    _bimg = base64.b64decode(BANNER); _bext = "jpg" if _bimg[:3] == b"\xff\xd8\xff" else "png"
    open(os.path.join(SITE, f"banner.{_bext}"), "wb").write(_bimg); open(os.path.join(SITE, "logo.png"), "wb").write(base64.b64decode(LOGO))
    if _bext != "jpg": open(os.path.join(SITE, "banner.jpg"), "wb").write(_bimg)   # the service-worker shell lists /banner.jpg; a 404 there would break the install
    _reps = [(f"data:image/jpeg;base64,{BANNER}", f"/banner.{_bext}"), (f"data:image/png;base64,{BANNER}", f"/banner.{_bext}"), (f"data:image/png;base64,{LOGO}", "/logo.png"),
             # 12/3: the masthead logo is hidden on phones (display:none under 700 px) and drawn 42 px wide on a desktop, yet every phone
             # fetched its 97 KB on load, beside the page's own data on a slow line (Live: 254 -> 2,642 ms). Lazy: a hidden lazy image is
             # never fetched, a shown one loads once it is laid out. The story renderer copies its src into a new image, fetched then.
             ('<img src="/logo.png" alt="BetSweep">', '<img src="/logo.png" alt="BetSweep" loading="lazy" decoding="async">')]
    _np = _saved = 0
    for _d, _, _fs in os.walk(SITE):
        for _f in _fs:
            if not _f.endswith(".html"): continue
            _fp = os.path.join(_d, _f); _h = open(_fp, encoding="utf-8").read(); _h2 = _h
            for _a, _b in _reps: _h2 = _h2.replace(_a, _b)
            if _h2 != _h: open(_fp, "w", encoding="utf-8").write(_h2); _np += 1; _saved += len(_h) - len(_h2)
    print(f"inline images -> files: {_np} pages rewritten, {_saved/1e6:.1f} MB of base64 removed (/logo.png, /banner.{_bext})")
except Exception as _e: print("note: inline image pass skipped:", _e)
# 11/4 (owner: "one of the few apps on the phone during football season"): /today/ - the page the installed app opens to (build_today.py)
if os.path.exists(os.path.join(OUT, "today.html")):
    import home as _HOME, live as _LIVE
    _tb = open(os.path.join(OUT, "today.html")).read()
    _tb = _tb.replace("<style>", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:ital,wght@1,800&family=Barlow+Condensed:wght@500;600;700;800&family=IBM+Plex+Sans:wght@400;500;600&display=swap">\n<style>' + LANDING_CSS + _HOME.HOME_CSS + _LIVE.LIVE_CSS + HOME_COMPACT_CSS, 1)   # the Today page reuses the landing/home CSS (sections, play cards) and the live score chips
    open(os.path.join(OUT, "today_wrapped.html"), "w").write(_tb)
    # owner 11/5: Today and Home are one page. "/" = Today's day view + the home page's week sections (promos, Model's Best, top plays, next man up,
    # floor legs, best parlay, slate) + the tiles / how-it-works; /today/ redirects to "/" so old links, the installed app and shared links still land.
    try:
        import landing_merge as _LM
        open(os.path.join(SITE, "index.html"), "w").write(wrap(_LM.merge(_tb, LANDING_HOME_PARTS), "BetSweep", "NFL projections priced against FanDuel, graded every week: today's games, the model's plays, promos, news and your slips in one scroll.", "/", "/og.png"))
        os.makedirs(os.path.join(SITE, "today"), exist_ok=True)
        open(os.path.join(SITE, "today", "index.html"), "w").write('<!doctype html><html><head><meta charset="utf-8"><title>BetSweep</title><link rel="canonical" href="/"><meta http-equiv="refresh" content="0;url=/">'
            '<script>location.replace("/" + location.search + location.hash)</script></head><body><a href="/">BetSweep</a></body></html>')
        print("home: Today merged into / (/today/ redirects)")
    except Exception as _e:
        print("WARN home merge failed, Today stays at /today/:", _e)
        made.append(place_plain(os.path.join(OUT, "today_wrapped.html"), os.path.join(SITE, "today"), "/today/"))
    try: shutil.copy(os.path.join(OUT, "today.json"), os.path.join(SITE, "b", "today.json")); print("wrote /b/today.json (morning briefs per game day)")
    except Exception as _e: print("note: /b/today.json not written:", _e)
    # 11/27: the frozen pre-kickoff copy of each Today card (build_today.py freeze()); the next build reads it back from the clone's data/
    try:
        import glob as _gl2
        os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
        for _fz in _gl2.glob(os.path.join(OUT, "looks-w*.json")): shutil.copy(_fz, os.path.join(SITE, "data", os.path.basename(_fz)))
    except Exception as _e: print("note: frozen Today cards not copied:", _e)
    # ---- owner 11/10 9:39 PM ("compact the home page ... some things can move to different or new pages. Slate probably doesn't need to be
    # on the home page"): the sections that left "/" each get an address. Same HTML home.py / build_today.py always made, same CSS and
    # scripts (kickoff state, "+ Slip" bar), one page each: /best/ /slate/ /news/ /targets/ - and /all/, the directory, from NAV_GROUPS.
    try:
        _B = LANDING_HOME_PARTS.get("blocks") or {}
        try: _TP = json.load(open(os.path.join(OUT, "today_parts.json")))
        except Exception: _TP = {}
        _wkw = _B.get("week") or ""
        def _week_page(path, title, lead, inner, desc, tail="", tabs=False):
            # tabs (11/17 page pass): the page shows one section at a time under a row of tabs (fantasy_nav.py's bsTabs, the same row
            # the Fantasy page and the Trade calculator use). The script is inline because the page's own script calls it while parsing.
            body = (f'<title>{html.escape(title)} · BetSweep</title>\n<meta name="description" content="{html.escape(desc)}">\n'
                    '<style>' + LANDING_CSS + _HOME.HOME_CSS + _LIVE.LIVE_CSS + _TP.get("css", "") + WK_CSS + (_FN.TABS_CSS + WK_TABS_CSS if tabs else "") + '</style>\n'
                    + ("<script>" + _FN.TABS_JS + "</script>\n" if tabs else "") +
                    f'<main class="wk"><header class="wkh"><h1>{html.escape(title)}</h1><p class="lead">{lead}</p></header>\n{inner}\n</main>\n' + tail)
            fn = os.path.join(OUT, "wk_" + path.strip("/").replace("/", "_") + ".html"); open(fn, "w").write(body)
            made.append(place_plain(fn, os.path.join(SITE, *path.strip("/").split("/")), path)); return path
        _wk_made = []
        _slipjs = (_B.get("bar") or "") + "\n<script>" + _LIVE.LIVE_JS + "</script>\n" + (_B.get("js") or "")
        _best = "".join(_B.get(k, "") for k in ("best", "plays", "nextman", "radar", "parlay"))
        _best = _best.replace('<h2 class="t">Model\'s Best <small class="tsub">where the model has actually beaten the price</small></h2>', "", 1)   # the page title says it
        if not _B.get("plays_n"): _best = re.sub(r'<section class="sec" id="plays">.*?</section>', "", _best, count=1, flags=re.S)   # an empty "top plays" note is not a section
        if _best:
            # 11/17 (page pass, owner: "It's a lot of scrolling to find what you're looking for"): 9.2 phone screens in one scroll. One tab
            # per tier of Model's Best (home.py marks them) and per section that follows; the count on a tab is what is still open to bet.
            _bt = [{"id": m.group(1), "label": m.group(2)} for m in re.finditer(r'<div class="mbgrp" data-tab="([a-z]+)" data-label="([^"]+)"', _best)]
            for _sid, _lab in (("plays", "Top plays"), ("nextman", "Next up"), ("radar", "Radar"), ("parlay", "Parlays")):
                if f'<section class="sec" id="{_sid}">' in _best:
                    _best = _best.replace(f'<section class="sec" id="{_sid}">', f'<section class="sec" id="{_sid}" data-tab="{_sid}">', 1); _bt.append({"id": _sid, "label": _lab})
            _best = _best.replace('<section class="sec" id="best">', '<div id="wktabs" class="wktabs"></div>\n<section class="sec" id="best">', 1) if '<section class="sec" id="best">' in _best else '<div id="wktabs" class="wktabs"></div>\n' + _best
            _wk_made.append(_week_page("/best/", "Model's Best", f"Week {_wkw}. Where the model and FanDuel's price disagree most.",
                                       _best, "Model's Best on BetSweep: the week's plus-money edges, near-even looks, next man up, touchdown and game-line radar, and the best parlay for every game.",
                                       _slipjs + "\n<script>" + BEST_TABS_JS.replace("__TABS__", json.dumps(_bt, separators=(",", ":"))) + "</script>\n", tabs=len(_bt) > 1))
        # owner 11/27 10:34 PM (FanDuel's "Trends" cards): /trends/ - Trend check, streak legs with the model's chance, the price and the reason
        # beside each (build_trends.py writes the page's inner HTML, its script and its styles to out/trends.json; no file, no page)
        try:
            _TR = json.load(open(os.path.join(OUT, "trends.json")))
            if int(_TR.get("week") or 0) == int(_wkw or 0) and _TR.get("n"):
                _rc = _TR.get("record") or {}
                _wk_made.append(_week_page("/trends/", "Trend check", f"Week {_wkw}. {_TR['n']} legs on a 4-of-5 run, each with the model's chance, the price it needs and the reason.",
                                           "<style>" + _TR.get("css", "") + "</style>" + _TR["html"],
                                           "Trend check on BetSweep: this week's NFL prop streaks (cleared in 4 or 5 of the last 5), with the model's chance, what FanDuel's price needs and the reason for and against each.",
                                           _slipjs + "\n<script>" + _TR.get("js", "") + "</script>\n", tabs=True))
        except FileNotFoundError: pass
        except Exception as _e: print("note: trend check page skipped:", _e)
        # owner 11/13: "I don't think we need the 'this weeks games' page. We already have all that info on other pages" - /slate/ is no
        # longer built or linked; the old address forwards to the Matchup Boards (one board per game, same lines and scripts).
        os.makedirs(os.path.join(SITE, "slate"), exist_ok=True)
        open(os.path.join(SITE, "slate", "index.html"), "w").write('<!doctype html><html><head><meta charset="utf-8"><title>BetSweep</title><link rel="canonical" href="/boards/"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/boards/">'
            '<script>location.replace("/boards/" + location.search + location.hash)</script></head><body><a href="/boards/">Matchup Boards</a></body></html>')
        if _TP.get("news"):
            _teams = "".join(f'<button type="button" data-t="{html.escape(t)}">{html.escape(t)}</button>' for t in _TP.get("teams") or [])
            # 11/17 (page pass): 9 phone screens, the first group alone 8. One group at a time under a tab, each note two lines until
            # it is tapped, and the team filter re-counts the tabs (and moves to the first group that has a note for that team).
            _ng = _TP.get("groups") or []
            if len(_ng) > 1:
                _nbody = ('<div id="wktabs"></div>' + f'<div class="nwf" id="nwf"><button type="button" data-t="" class="on">All teams</button>{_teams}</div>'
                          + "".join(f'<div class="nwgrp" data-tab="{html.escape(g["k"])}" data-label="{html.escape(g["label"])}"><p class="nwcap">{html.escape(g["title"])}</p>{g["html"]}<button type="button" class="tdnewsmore nwmore" hidden></button><p class="none nwe" hidden>Nothing in this group for that team.</p></div>' for g in _ng))
            else:
                _nbody = f'<div class="nwf" id="nwf"><button type="button" data-t="" class="on">All teams</button>{_teams}</div>' + _TP["news"]
            _wk_made.append(_week_page("/news/", "News desk", f"Week {_wkw}, as of {html.escape(str(_TP.get('stamp', '')))} CT. {_TP.get('n', '')} notes that moved the model's numbers, read from ESPN, RotoWire, CBS, Yahoo and the team injury pages at every rebuild. The chips on player names across the site update every 10 minutes.",
                                       (_TP.get("stale") or "") + f'<section class="sec" id="news">{_nbody}<p class="none" id="nwnone" hidden>No notes for that team this week.</p></section>',
                                       f"The Week {_wkw} NFL news that moved BetSweep's model: who is out, limited, questionable or back, and whose role changed.",
                                       "<script>" + NEWS_JS + "</script>\n", tabs=len(_ng) > 1))
        if _TP.get("targets"):
            _wk_made.append(_week_page("/targets/", "Trade desk", f"Buy low and sell high after Week {int(_wkw) - 1 if str(_wkw).isdigit() else _wkw}, from snaps and schedule rather than the box score: players whose role says more (or less) than their recent points.",
                                       _TP["targets"].replace('<h2 class="t">Trade desk <small class="tsub">buy low, sell high · snaps and schedule, not the box score</small></h2>', "", 1),
                                       "Fantasy football buy-low and sell-high targets from BetSweep's model: role, snaps and schedule against market rank."))
        _groups = "".join(f'<section class="sec"><h2 class="t">{html.escape(t)}</h2><div class="nxl doors">' + "".join(f'<a href="{kp}"><b>{html.escape(kt)}</b><small>{html.escape(kd)}</small></a>' for kp, kt, kd in kids) + '</div></section>'
                          for _p, t, kids in ([(None, "Start here", [("/", "Today", "Today's games, the Daily Sweep, the news"), ("/me/", "My BetSweep", "Your slips, record, bankroll and theme")])] + [g for g in NAV_GROUPS if g[2]]))
        _wk_made.append(_week_page("/all/", "Every page", "Everything on BetSweep, grouped the way the menu is.", _groups, "Every page on BetSweep on one screen: games, betting tools, contests, players, fantasy and the graded record."))
        print("week pages:", ", ".join(_wk_made))
    except Exception as _e:
        print("WARN week pages failed:", _e)
# ---- 11/5 (out-of-the-box batch): /api/ was a plain page listing every public JSON the site serves, "so anyone can build on the numbers".
# ---- 11/23 (owner 12:25 PM: "How do I go about protecting everything we've built if somebody were to try to pull all of our data and
# recreate something like what we've done ... Are we able to block people from stealing our data?", then 1:00 PM: "Get started on all
# steps you don't need me for"): the list is retired. The page had told readers to "Read it from anything - a spreadsheet, a bot, your
# own page. No key, no sign-up" and printed the address of every data file and live feed, while the Terms (section 6) forbid scraping,
# reselling and building a competing service - a written invitation to do what the Terms say not to. The address stays (old links
# must not 404) and now says what the Terms say, in the Terms' own words, and where to ask. It is noindex and out of the sitemap.
# Nothing else changed: the pages still read the same files, which any browser can see; this only stops advertising them.
# The old page also never carried the site's base styles (Times on white, in dark mode too); this one takes them the way /social/ does.
_api_body = '''<title>Using BetSweep's data · BetSweep</title>
<meta name="description" content="BetSweep's projections, prices and grades are for reading on this site. What you may share, what needs permission, and where to ask.">
<meta name="robots" content="noindex">
__BASE__
<style>__BASECSS__.api{max-width:760px;margin:16px auto 40px;padding:0 16px} .api h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;line-height:1.1;margin:0 0 12px} .api p{color:var(--ink);font-size:16px;line-height:1.55;max-width:68ch;margin:0 0 14px} .api p.q{border-left:3px solid var(--red);padding:2px 0 2px 14px} .api p.s{color:var(--mute);font-size:14px} .api a{color:var(--ink)}</style>
<main class="api">
<h1>Using BetSweep's data</h1>
<p>BetSweep's projections, prices, grades and write-ups are made to be read here, by people.</p>
<p class="q">You may share screenshots and links freely with credit. You may not scrape, resell or republish the projections or tools as your own, or use them to build a competing service, without written permission.</p>
<p>That is section 6 of the <a href="/terms/">Terms</a>. If you would like to use BetSweep's numbers in something of your own, such as a show, a newsletter or a tool, write to <a href="mailto:support@betsweep.co">support@betsweep.co</a> and say what you have in mind.</p>
<p class="s">This page used to list the site's data files. That list was retired on November 23, 2026.</p>
</main>
'''
os.makedirs(os.path.join(SITE, "api"), exist_ok=True); open(os.path.join(SITE, "api", "index.html"), "w").write(wrap(_api_body.replace("__BASE__", _sl).replace("__BASECSS__", _sb), "Using BetSweep's data · BetSweep", "What you may share from BetSweep, what needs permission, and where to ask.", "/api/", "/og.png")); print("wrote /api/")
# ---- 12/2: /status/ - the machine's health on one screen (the brief's operations section: jobs, data age and failures in one place,
# so the owner does not have to open GitHub, Sentry and the sheet to know whether the site is healthy). It reads two small files the
# site already serves: data/build-status.json (reprice.py writes it with every build: when, how old the sheet copy was, each step's
# result) and data/price-moves.json (the price check's heartbeat). Names, times and counts only. It is noindex, out of the sitemap
# and not in the menu; anyone with the address can read it, so nothing that should be private is on it.
_status_body = """<title>Status · BetSweep</title>
<meta name="description" content="When BetSweep last rebuilt, how fresh its data is, and whether every step ran.">
<meta name="robots" content="noindex">
__BASE__
<style>__BASECSS__.stp{max-width:760px;margin:16px auto 40px;padding:0 16px} .stp h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;line-height:1.1;margin:0 0 6px} .stp .lede{color:var(--mute);font-size:14px;line-height:1.5;margin:0 0 16px}
.stp section{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 14px;overflow:hidden} .stp h2{margin:0;padding:12px 14px;border-bottom:1px solid var(--line);font-family:var(--display);font-weight:700;font-size:18px}
.stp ul{list-style:none;margin:0;padding:6px 14px 10px} .stp li{display:grid;grid-template-columns:14px minmax(0,1fr) auto;gap:10px;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--line);font-size:14px;line-height:1.4} .stp li:last-child{border-bottom:0}
.stp li i{width:10px;height:10px;border-radius:50%;background:var(--mute);align-self:center} .stp li.ok i{background:var(--good)} .stp li.warn i{background:var(--warn)} .stp li.bad i{background:var(--bad)}
.stp li b{font-weight:600} .stp li small{display:block;color:var(--mute);font-size:12.5px} .stp li span{color:var(--mute);font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
.stp details{border-top:1px solid var(--line)} .stp summary{cursor:pointer;min-height:44px;display:flex;align-items:center;padding:0 14px;font-weight:600;font-size:14px} .stp .note{color:var(--mute);font-size:12.5px;line-height:1.5;margin:0;padding:10px 14px 12px}
.stp .links{display:flex;flex-wrap:wrap;gap:8px;padding:12px 14px} .stp .links a{display:inline-flex;align-items:center;min-height:40px;padding:0 12px;border:1px solid var(--line);border-radius:10px;color:var(--ink);text-decoration:none;font-size:13.5px;font-weight:600}</style>
<main class="stp">
<h1>Status</h1>
<p class="lede" id="stlede">Reading the last build.</p>
<section><h2>Right now</h2><ul id="stnow"><li><i></i><div><b>Reading</b></div><span></span></li></ul></section>
<section><h2>How fresh the data is</h2><ul id="stfresh"></ul>
<p class="note">The sheet's pulls are timed on your clock: amber once a daily pull has been missed, red after two. The jobs that run beside the site are timed against the build: how old their copy was when the site was built.</p></section>
<section><h2>The last build</h2><ul id="stbuild"></ul><details><summary>Every step</summary><ul id="ststeps"></ul></details>
<p class="note">A build goes live only after every page has been opened in a browser and none reported an error, a missing file or a broken picture. A step marked kept means that page is still the copy from the build before.</p></section>
<section><h2>How far the data reaches</h2><ul id="stdata"></ul></section>
<section><h2>Elsewhere</h2><div class="links"><a href="/season/">The graded record</a><a href="/receipts/">Receipts</a><a href="/how/">How BetSweep picks</a></div></section>
</main>
<script>(function(){
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function ago(ms){ var m = Math.round(ms / 60000); if(m < 1) return 'just now'; if(m < 90) return m + ' min ago'; var h = Math.round(m / 60); if(h < 36) return h + ' hours ago'; return Math.round(h / 24) + ' days ago'; }
  function when(iso){ var d = new Date(iso); return isNaN(d) ? '' : d.toLocaleString([], {weekday: 'short', hour: 'numeric', minute: '2-digit'}); }
  function row(cls, title, sub, right){ return '<li class="' + cls + '"><i></i><div><b>' + esc(title) + '</b>' + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</div><span>' + esc(right || '') + '</span></li>'; }
  function lvl(ms, good, warn){ return ms <= good * 60000 ? 'ok' : ms <= warn * 60000 ? 'warn' : 'bad'; }
  function dur(m){ return m < 120 ? m + ' min' : Math.round(m / 60) + ' hours'; }
  function get(u){ return fetch(u, {cache: 'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.json(); }); }
  var now = Date.now(), $ = function(i){ return document.getElementById(i); };
  Promise.all([get('/data/build-status.json').catch(function(){ return null; }), get('/data/price-moves.json').catch(function(){ return null; }), get('/data/pulse.json').catch(function(){ return null; })]).then(function(R){
    var S = R[0], P = R[1], PU = R[2], top = [], worst = 'ok', bump = function(c){ if(c === 'bad' || (c === 'warn' && worst === 'ok')) worst = c; return c; };
    // a scheduled rebuild is published only when three or more props or main lines have moved, so on a quiet day the newest published
    // build can be many hours old with nothing wrong: amber after a day, red after two. The price check below is the half-hourly pulse.
    if(S && S.finished){ var a = now - Date.parse(S.finished), c = bump(lvl(a, 24 * 60, 48 * 60));
      top.push(row(c, 'Site rebuilt ' + ago(a), 'Week ' + S.week + ' · ' + (S.legs || 0).toLocaleString() + ' legs priced · ' + (S.games || 0) + ' games · a new build goes out when prices move', when(S.finished))); }
    else top.push(row(bump('bad'), 'No build record on this copy', 'data/build-status.json did not load', ''));
    // 12/4 (roadmap #20): the scheduled rebuild's own pulse (reprice.py data/pulse.json) - it runs hourly on game days and a few times a
    // day otherwise, and publishes only when 3+ props or main lines moved, so this says it ran and what it found. Amber after 4 hours
    // without one, red after 12 (the overnight gap is about 3).
    if(PU && PU.at){ var pa = now - Date.parse(PU.at), cp = bump(lvl(pa, 4 * 60, 12 * 60)),
        did = PU.copied ? 'published a new build' : (PU.previews && PU.previews.length ? 'refreshed ' + PU.previews.map(function(x){ return '/' + x + '/'; }).join(' and ') + ' only' : 'nothing to publish');
      top.push(row(cp, 'Rebuild checked ' + ago(pa) + ': ' + did,
        (PU.moved != null ? PU.moved + (PU.moved === 1 ? ' prop or main line' : ' props or main lines') + ' had moved' + (PU.copied ? '' : ' (' + (PU.bar || 3) + ' needed to publish)') : String(PU.result || '')) + (PU.publish === 'all' ? ' · a full publish was asked for' : ''),
        when(PU.at))); }
    if(P && P.checked){ var b = now - Date.parse(P.checked), c2 = bump(lvl(b, 90, 6 * 60));
      top.push(row(c2, 'Prices checked ' + ago(b), (P.legs_checked || 0) + ' legs looked at · ' + ((P.moves || []).length) + ' moves on file', when(P.checked))); }
    else top.push(row(bump('warn'), 'No price check on record', 'data/price-moves.json did not load', ''));
    // 12/3: how fresh each source was (freshness.py writes S.fresh). A row with "g" is graded here on the reader's clock (the sheet's
    // pulls: when one stalls, prices stop moving and no build goes out to say so); the others carry the grade the build gave them.
    var F = (S && S.fresh) || [], late = [], rank = {ok: 0, warn: 1, bad: 2}, unp = null, cred = null, gaps = [], NOTSRC = {unpriced: 1, credits: 1, lookup: 1, cut: 1};
    var frows = F.map(function(f){
      var c = f.lv || '', head = f.t, ms = f.a ? now - Date.parse(f.a) : NaN;
      if(f.g && !isNaN(ms)){ c = lvl(ms, f.g[0], f.g[1]); head += ' · pulled ' + ago(ms); }
      else if(f.v) head += ' · ' + f.v;
      else if(f.l != null) head += ' · ' + (f.l < 1 ? 'current' : dur(f.l) + ' old') + ' when the site was built';
      if(f.m && rank[f.m] > (rank[c] || 0)) c = f.m;
      if((c === 'warn' || c === 'bad') && !NOTSRC[f.k]) late.push({t: f.t, c: c});
      if((f.k === 'lookup' || f.k === 'cut') && c === 'warn') gaps.push(f);   // 12/4: a sheet lookup that misses players, a copy cut off at its range
      if(f.k === 'unpriced' && c === 'warn') unp = f;
      if(f.k === 'credits' && (c === 'warn' || c === 'bad')) cred = {f: f, c: c};   // 12/4: the odds service's credits - not a data source, a line of its own when low
      return row(c, head, f.d + (f.n && c !== 'ok' ? ' · ' + f.n : ''), f.a ? when(f.a) : '');
    });
    if(F.length){ var nbad = late.filter(function(x){ return x.c === 'bad'; }).length;
      top.push(row(bump(nbad ? 'bad' : late.length ? 'warn' : 'ok'), late.length ? late.length + (late.length === 1 ? ' data source is ' : ' data sources are ') + (nbad ? 'stale' : 'behind') : 'All ' + F.filter(function(f){ return !NOTSRC[f.k]; }).length + ' data sources are fresh',
        late.length ? late.map(function(x){ return x.t; }).join(', ') + ' · listed below' : 'each one is listed below with when it was last pulled', ''));
      // 12/3: players FanDuel posts yards or catch props for that the builder cannot price (no projection for a new role, or a name the
      // model does not know) - a data check, not a stale source, so a line of its own
      if(cred) top.push(row(bump(cred.c), 'Odds API credits are running low', cred.f.v, cred.f.a ? when(cred.f.a) : ''));
      gaps.forEach(function(f){ top.push(row(bump('warn'), f.k === 'lookup' ? f.v.replace(/^([0-9]+) NOT FOUND that the projection tabs have: /, function(m, n){ return n + (n === '1' ? ' player with a projection is' : ' players with a projection are') + ' NOT FOUND on the Leg Board: '; }) : 'The sheet copy may be cut off: ' + f.v, f.d, '')); });
      if(unp) top.push(row(bump('warn'), unp.v.replace(/^([0-9]+) with yards or catch props: /, function(m, n){ return n + (n === '1' ? ' FanDuel player is' : ' FanDuel players are') + ' not priced: '; }), 'FanDuel posts yards or catch props for them; the model has no projection, does not know the name, or a sheet lookup misses him (markets after the team: only those are missing)', '')); }
    if(S){ var bad = (S.steps || []).filter(function(x){ return !x.ok; });
      top.push(row(bump(bad.length ? (bad.some(function(x){ return x.lv !== 'soft'; }) ? 'bad' : 'warn') : 'ok'), bad.length ? bad.length + (bad.length === 1 ? ' step' : ' steps') + ' did not finish' : 'Every step finished', bad.length ? bad.map(function(x){ return x.l; }).join(', ') : (S.steps || []).length + ' steps', ''));
      top.push(row(bump(S.checks === 'ok' ? 'ok' : 'bad'), S.checks === 'ok' ? 'The built site passed its checks' : 'The built site failed its checks', '', ''));
      // 12/2: a concept page (the Game Desk) with a problem never holds the site and is not published: the gate puts the copy from the
      // publish before back and writes the page's name and the kind of problem here (tests/gate.py)
      // 12/2 night: the short list of test suites the gate runs on what is about to go out (tests/gate.py suites()). Reported, never held.
      if(S.suites && S.suites.n) top.push(row(bump(S.suites.failed && S.suites.failed.length ? 'warn' : 'ok'), S.suites.failed && S.suites.failed.length ? S.suites.failed.length + ' of ' + S.suites.n + ' page tests failed' : 'All ' + S.suites.n + ' page tests passed',
        S.suites.failed && S.suites.failed.length ? S.suites.failed.slice(0, 3).map(function(f){ return f.n + ': ' + f.why; }).join(' · ') + ' · the publish was not held' : 'run on the built site before it went out · ' + S.suites.secs + '\u00a0s', ''));
      if(S.held && S.held.length) top.push(row(bump('warn'), S.held.length === 1 ? 'A concept page was kept back' : S.held.length + ' concept pages were kept back', S.held.slice(0, 3).map(function(h){ return h.page + ': ' + h.why; }).join(' · ') + ' · the copy from the publish before stays up', '')); }
    $('stnow').innerHTML = top.join('');
    $('stlede').textContent = worst === 'ok' ? 'Everything that should have run, ran.' : worst === 'warn' ? 'Running, with something to look at.' : 'Something needs attention.';
    if(!S) return;
    var took = S.started && S.finished ? Math.round((Date.parse(S.finished) - Date.parse(S.started)) / 1000) : null;
    $('stbuild').innerHTML = row('ok', 'Built ' + (S.built || ''), 'Central time, as the pages show it', took != null ? took + ' s' : '') +
      row(S.mirror_age_min == null ? '' : S.mirror_age_min <= 60 ? 'ok' : S.mirror_age_min <= 180 ? 'warn' : 'bad', 'Sheet copy was ' + (S.mirror_age_min == null ? 'of unknown age' : S.mirror_age_min + ' min old'), 'the model sheet is copied every half hour; a build reads the newest copy', S.mirror ? when(S.mirror) : '') +
      row(S.warnings ? 'warn' : 'ok', (S.warnings || 0) + (S.warnings === 1 ? ' warning' : ' warnings') + ' in the build log', '', '') + (S.gen ? row('', 'Generator version ' + S.gen, '', '') : '');
    $('ststeps').innerHTML = (S.steps || []).map(function(x){ return row(x.ok ? 'ok' : x.lv === 'soft' ? 'warn' : 'bad', x.l, x.ok ? '' : x.lv === 'soft' ? 'did not finish: that page is kept from the build before' : 'did not finish', x.s + ' s'); }).join('');
    $('stfresh').innerHTML = frows.join('') || row('', 'No freshness list on this build', 'builds from before December 3 did not write one', '');
    var D = S.data || {}, last = (S.week || 1) - 1, dr = function(v, what, sub){ return v == null ? '' : row(v >= last ? 'ok' : v >= last - 1 ? 'warn' : 'bad', what + ' through Week ' + v, sub, v >= last ? 'current' : 'behind'); };
    $('stdata').innerHTML = (dr(D.plays_through, 'Play-by-play', 'every snap of every game played') + dr(D.charting_through, 'Weekly charting', 'blitz, box and play-calling, charted within about two days of a game') + dr(D.snaps_through, 'Snap counts', 'who was on the field') + dr(D.gamelog_through, 'Player game log', 'the sheet rows that hit rates and season averages read')) || row('', 'No reach on record for this build', '', '');
  });
})();</script>
"""
os.makedirs(os.path.join(SITE, "status"), exist_ok=True); open(os.path.join(SITE, "status", "index.html"), "w").write(wrap(_status_body.replace("__BASE__", _sl).replace("__BASECSS__", _sb), "Status · BetSweep", "When BetSweep last rebuilt, how fresh its data is, and whether every step ran.", "/status/", "/og.png")); print("wrote site/status/index.html")
# ---- 12/5: /moves/ - the market moving, on the site (owner 4:36 PM: "Maybe it'd be better as just a general notification rather than 100
# notifications about everything. We could have a section about the market moving on the site"). The alert function now sends one push for
# the moves (push/slip-alerts.ts) and links here. The page reads data/price-moves.json on every visit - the price check writes it straight to
# the site every 30 minutes, so the list is as fresh as the last check, not the last build. Sections: the reader's own slip legs that moved;
# moving toward the model's number (the market agreeing, the price going); a better price on a leg the model still likes by 4+ points; moving
# away from the model; and players ruled out after the build whose teammates' prices have not moved. Kicked-off games drop out. Each row adds
# its leg to the one shared slip (bs_slipk_w<W>), as every page does.
_moves_body = """<title>Market moves · BetSweep</title>
<meta name="description" content="FanDuel prices that moved since BetSweep's last build: toward the model, away from it, and better prices on legs the model still likes. Checked every 30 minutes.">
__BASE__
<style>__BASECSS__.mvp{max-width:760px;margin:16px auto 40px;padding:0 16px} .mvp h1{font-family:var(--brand);font-style:italic;font-weight:800;font-size:32px;line-height:1.1;margin:0 0 6px} .mvp .lede{color:var(--mute);font-size:14px;line-height:1.5;margin:0 0 16px}
.mvp section{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 14px;overflow:hidden} .mvp h2{margin:0;padding:12px 14px 2px;font-family:var(--display);font-weight:700;font-size:20px;letter-spacing:.02em}
.mvp .sub{margin:0;padding:0 14px 8px;color:var(--mute);font-size:13px;line-height:1.45;border-bottom:1px solid var(--line)}
.mvp ul{list-style:none;margin:0;padding:0 14px} .mvp li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line);font-size:14px;line-height:1.4} .mvp li:last-child{border-bottom:0}
.mvp li b{font-weight:700} .mvp li a.pn{color:var(--ink);text-decoration:none;font-weight:700} .mvp li .mk{color:var(--ink)} .mvp li small{display:block;color:var(--mute);font-size:12.5px;font-variant-numeric:tabular-nums}
.mvp li .px{font-variant-numeric:tabular-nums} .mvp li .px i{font-style:normal;font-weight:700} .mvp li .px i.up{color:var(--good)} .mvp li .px i.dn{color:var(--bad)}
.mvp button.add{font:inherit;font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;min-height:40px;min-width:76px;padding:0 12px;border-radius:10px;border:1.5px solid var(--red);background:transparent;color:var(--ink);cursor:pointer}
.mvp button.add.in{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.mvp .none{padding:12px 14px;color:var(--mute);font-size:14px} .mvp .note{color:var(--mute);font-size:12.5px;line-height:1.5;margin:0;padding:10px 14px 12px}
</style>
<main class="mvp">
<h1>Market moves</h1>
<p class="lede" id="mvlede">Reading the last price check.</p>
<div id="mvbody"></div>
<section><h2>How this works</h2><p class="note">Every 30 minutes BetSweep checks FanDuel's price on every leg the Live page follows and lists the ones that moved 3 implied points (about 10 cents) or more since the site's last build. Toward the model means the price moved the way the model's own number sits from the build price: a leg it rated above FanDuel got shorter, or one it rated below got longer. A move toward the model is the market agreeing, and that price will not come back. A longer price on a leg the model still rates 4+ points above FanDuel is a better bet now than at the build. A new build resets the list, because every price is then measured from the new one.</p></section>
</main>
<script>(function(){
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function am(o){ o = Math.round(+o); return o > 0 ? '+' + o : '−' + Math.abs(o); }
  function imp(o){ o = +o; return o > 0 ? 100 / (o + 100) : -o / (-o + 100); }
  function ago(ms){ var m = Math.round(ms / 60000); if(m < 1) return 'just now'; if(m < 90) return m + ' min ago'; var h = Math.round(m / 60); return h < 36 ? h + ' hours ago' : Math.round(h / 24) + ' days ago'; }
  function slug(n){ return String(n).replace(/\./g, '').trim().replace(/\s+(jr|sr|ii|iii|iv|v)$/i, '').replace(/\s+/g, ' ').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  var SH = {'Receiving Yards': 'rec yds', 'Rushing Yards': 'rush yds', 'Passing Yards': 'pass yds', 'Receptions': 'catches', 'Rush + Rec Yards': 'rush + rec yds', 'Longest Reception': 'longest catch', 'Passing TDs': 'pass TDs', 'Completions': 'completions', 'Interceptions': 'interceptions', 'Rush Attempts': 'carries', 'Anytime TD': 'anytime TD', 'First TD': 'first TD', '2+ TD': '2+ TDs', '3+ TD': '3+ TDs'};
  function what(m){ var mk = String(m.m || ''), u = mk.indexOf('Under ') === 0, base = u ? mk.slice(6) : mk, s = SH[base] || base.toLowerCase();
    if(/TD$/.test(base) && base !== 'Passing TDs') return s; return u ? 'under ' + m.ln + ' ' + s : Math.round(+m.ln || 1) + '+ ' + s; }
  function hm(t){ var x = /(\d{1,2}):(\d\d)\s*$/.exec(String(t || '')); if(!x) return ''; var h = +x[1]; return (h % 12 || 12) + ':' + x[2] + (h >= 12 ? ' PM' : ' AM'); }
  function kick(ko){ var d = new Date(ko); return isNaN(d) ? '' : d.toLocaleString([], {weekday: 'short', hour: 'numeric', minute: '2-digit'}); }
  var W = 0, KEY = '';
  function slip(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch(e){ return []; } }
  function put(a){ if(window.bsSlip && window.bsSlip.key === KEY) window.bsSlip.put(a); else { try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(e){} } }
  function mine(){ var k = {}; slip().forEach(function(x){ k[x] = 1; });
    try { var sv = JSON.parse(localStorage.getItem('bs_slips_w' + W) || '[]'); (Array.isArray(sv) ? sv : []).forEach(function(s){ (s && s.keys || []).forEach(function(x){ k[x] = 1; }); }); } catch(e){}
    return k; }
  function row(m){
    var up = imp(m.now) > imp(m.built), pts = Math.abs(+m.pts || 0).toFixed(1), inS = slip().indexOf(m.key) >= 0;
    var md = typeof m.p === 'number' ? 'Model ' + Math.round(m.p * 100) + '% · FanDuel now ' + Math.round(imp(m.now) * 100) + '% · ' + (function(e){ return (e > 0 ? '+' : '') + e; })(Math.round((m.p - imp(m.now)) * 100)) + ' edge' : '';
    return '<li><div><a class="pn" href="/player/' + slug(m.pl) + '/">' + esc(m.pl) + '</a> <span class="mk">' + esc(what(m)) + '</span>' +
      '<small class="px">FanDuel ' + esc(am(m.built)) + ' → ' + esc(am(m.now)) + ' · <i class="' + (up ? 'up' : 'dn') + '">' + (up ? 'shorter' : 'longer') + ' ' + pts + ' pts</i>' + (m.pulled ? ' · ' + esc(hm(m.pulled)) : '') + (m.ko ? ' · kicks off ' + esc(kick(m.ko)) : '') + '</small>' +
      (md ? '<small>' + esc(md) + '</small>' : '') + '</div>' +
      '<button type="button" class="add' + (inS ? ' in' : '') + '" data-k="' + esc(m.key) + '" aria-label="' + esc((inS ? 'In your slip: ' : 'Add ') + m.pl + ' ' + what(m)) + '">' + (inS ? 'In slip ✓' : '+ Add') + '</button></li>'; }
  function sec(id, title, sub, ls){ if(!ls.length) return ''; return '<section id="' + id + '"><h2>' + esc(title) + ' <small style="font-family:var(--body);font-weight:600;font-size:14px;color:var(--mute)">' + ls.length + '</small></h2><p class="sub">' + esc(sub) + '</p><ul>' + ls.map(row).join('') + '</ul></section>'; }
  fetch('/data/price-moves.json', {cache: 'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.json(); }).then(function(P){
    var now = Date.now(), lede = document.getElementById('mvlede'), body = document.getElementById('mvbody');
    W = +P.week || 0; KEY = 'bs_slipk_w' + W;
    var ck = P.checked ? Date.parse(P.checked) : NaN;
    lede.textContent = 'FanDuel prices since the site’s last build' + (P.built ? ' (' + P.built + ')' : '') + (isNaN(ck) ? '' : ', checked ' + ago(now - ck)) + '. ' + (P.legs_checked ? (+P.legs_checked).toLocaleString() + ' legs watched.' : '');
    var open = (P.moves || []).filter(function(m){ return m && m.key && (!m.ko || m.ko > now) && Math.abs(+m.pts || 0) >= 3; });
    var tow = function(m){ return typeof m.p === 'number' ? (m.p - imp(m.built)) * (imp(m.now) - imp(m.built)) > 0 : m.dir === 'SHORTENED'; };
    var my = mine(), yours = open.filter(function(m){ return my[m.key]; });
    var ours = open.filter(function(m){ return !m.value && tow(m); }), cheap = open.filter(function(m){ return m.value; }), away = open.filter(function(m){ return !m.value && !tow(m); });
    var news = (P.news || []).filter(function(n){ return n && n.key; });
    var h = sec('mvmine', 'On your slips', 'Legs in your slip or your saved slips whose price moved.', yours) +
      sec('mvours', 'Moving our way', 'The price moved toward the model’s number. The market agrees, and the price is going.', ours) +
      sec('mvcheap', 'Better price now', 'The price got longer, and the model still rates it 4+ points above FanDuel.', cheap) +
      sec('mvaway', 'Moving away from the model', 'The market moved the other way from the model’s number.', away);
    if(news.length) h += '<section id="mvnews"><h2>News the prices have not caught</h2><p class="sub">A player was ruled out after the build, FanDuel has re-pulled these teammates since, and their prices have not moved.</p><ul>' +
      news.map(function(n){ return '<li><div><a class="pn" href="/player/' + slug(n.pl) + '/">' + esc(n.pl) + '</a> <span class="mk">' + esc(what(n)) + '</span><small>' + esc(n.out) + ' ' + esc(String(n.st || 'out').toLowerCase()) + ' · FanDuel ' + esc(am(n.built)) + ' → ' + esc(am(n.now)) + '</small></div>' +
        '<button type="button" class="add' + (slip().indexOf(n.key) >= 0 ? ' in' : '') + '" data-k="' + esc(n.key) + '">' + (slip().indexOf(n.key) >= 0 ? 'In slip ✓' : '+ Add') + '</button></li>'; }).join('') + '</ul></section>';
    body.innerHTML = h || '<section><p class="none">No leg has moved 3 points or more since the build' + (isNaN(ck) ? '' : ' (last check ' + ago(now - ck) + ')') + '. The check runs every 30 minutes.</p></section>';
  }).catch(function(){ document.getElementById('mvlede').textContent = 'The price check did not load. Try again in a minute.'; });
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.mvp button.add'); if(!b || !KEY) return;
    var k = b.getAttribute('data-k'), a = slip(), i = a.indexOf(k);
    if(i >= 0) a.splice(i, 1); else a.push(k); put(a);
    document.querySelectorAll('.mvp button.add').forEach(function(x){ if(x.getAttribute('data-k') === k){ var on = i < 0; x.classList.toggle('in', on); x.textContent = on ? 'In slip ✓' : '+ Add'; } }); });
})();</script>
"""
os.makedirs(os.path.join(SITE, "moves"), exist_ok=True); open(os.path.join(SITE, "moves", "index.html"), "w").write(wrap(_moves_body.replace("__BASE__", _sl).replace("__BASECSS__", _sb), "Market moves · BetSweep", "FanDuel prices that moved since BetSweep's last build: toward the model, away from it, and better prices on legs the model still likes. Checked every 30 minutes.", "/moves/", "/og.png")); print("wrote site/moves/index.html")
# ---- audit 11/10: /how/ ("How BetSweep picks") was a hand-stitched page in the site repo carrying a frozen copy of an old shell (old header and
# menu, the Builder tab lit, Google Fonts). Its text lives in how_body.html here now (a <style> block, then the body) and is wrapped like
# every other plain page, so the header, menu and tabs follow the site. Edit the wording in how_body.html.
_how_src_path = os.path.join(HERE, "how_body.html")
if os.path.exists(_how_src_path):
    try:
        _how_src = open(_how_src_path).read()
        import how_stats as _HS; _how_src = _HS.fill(_how_src, os.path.join(HERE, "in"))   # 11/17: the page's numbers are counted from the graded legs on every build
        _how_m = re.match(r"\s*<style>(.*?)</style>\s*", _how_src, re.S)
        _how_link, _how_base = ACCT._base_css()
        _how_desc = "How the BetSweep model prices FanDuel props, what the graded weeks showed, and how we build the slips we post."
        _how_page = wrap(f"<title>How BetSweep picks</title>\n{_how_link}\n<style>{_how_base}\n{_how_m.group(1) if _how_m else ''}</style>\n" + (_how_src[_how_m.end():] if _how_m else _how_src), "How BetSweep picks", _how_desc, "/how/", "/og.png")
        os.makedirs(os.path.join(SITE, "how"), exist_ok=True)   # written only once wrap() has succeeded: a failure leaves the repo's copy alone
        open(os.path.join(SITE, "how", "index.html"), "w").write(_how_page); open(os.path.join(SITE, "how", "body.html"), "w").write(_how_src)
        made.append("How BetSweep picks")
    except Exception as _e: print("WARN /how/ not rebuilt (the repo copy stays):", _e)
# ---- owner 10/30: sitemap.xml + robots.txt so search engines find every page (the 375-odd player pages above all). Every index.html
# this build wrote, except the account page, short-link pages and the 404; receipts the clone already holds are added from in/archive.json weeks.
_today = _dt.date.today().isoformat(); _urls = []
# 12/2 (roadmap item 12): which sports are out of preview is one line in sport_nav.py (LIVE). A sport listed there has its pages in the
# sitemap from the next build; until then they are reachable from the sport picker and by address only. Their titles, descriptions,
# canonical addresses and single h1 were checked on all 137 pages on 12/1, so the switch is the only thing left to do.
try:
    import sport_nav as _SN; _live = set(getattr(_SN, "LIVE", ()) or ())
except Exception: _live = set()
_PREVIEW = tuple(f"/{_k}/" for _k in ("nba", "epl", "cfb", "bundesliga", "laliga", "seriea", "mls") if _k not in _live)
for _d, _, _fs in os.walk(SITE):
    if "index.html" not in _fs: continue
    _rel = os.path.relpath(_d, SITE).replace(os.sep, "/"); _path = "/" if _rel == "." else f"/{_rel}/"
    if _path.startswith(("/me/", "/b/", "/fantasy/", "/p/", "/promo/", "/app/", "/data/", "/studio/", "/api/", "/status/", "/lab/") + _PREVIEW): continue   # a sport is a preview until the owner turns it on (11/22): sport_nav.LIVE
    try:
        if 'http-equiv="refresh"' in open(os.path.join(_d, "index.html"), encoding="utf-8", errors="ignore").read(600): continue   # audit 11/10: forwarding stubs (/today/, old player addresses) are not pages
    except Exception: pass
    _urls.append(_path)
for _w in weeks:
    if f"/receipts/week{_w}/" not in _urls: _urls.append(f"/receipts/week{_w}/")
if "/how/" not in _urls: _urls.append("/how/")   # 11/4: static page in the repo (how/index.html), not built here
# 11/10 (reprice.py): /season/ is only built by the Tuesday session. A build that did not make it this run keeps it in the sitemap
# as long as the clone (the folder that holds posts/) is serving it.
_clone = os.path.dirname(os.path.abspath(POSTS_DIR)) if POSTS_DIR else None
for _keep in ("/season/",):
    if _keep not in _urls and _clone and os.path.exists(os.path.join(_clone, _keep.strip("/"), "index.html")): _urls.append(_keep)
_pri = lambda u: "1.0" if u == "/" else ("0.9" if u in ("/boards/", "/build/", "/player/") else ("0.6" if u.startswith("/player/") else "0.7"))
_freq = lambda u: "monthly" if u.startswith(("/receipts/week", "/terms/", "/privacy/", "/responsible-gambling/", "/guide/", "/how/")) else "daily"
open(os.path.join(SITE, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{BASE}{html.escape(u)}</loc><lastmod>{_today}</lastmod><changefreq>{_freq(u)}</changefreq><priority>{_pri(u)}</priority></url>\n" for u in sorted(set(_urls)))
    + "</urlset>\n")
# 11/23 (owner: "Are we able to block people from stealing our data?" / "Get started on all steps you don't need me for"): the crawlers
# that collect pages to train AI models are asked to stay out. It is a request, not a lock: the named crawlers say they obey robots.txt,
# a scraper does not read it. Search engines and the assistants' search / answer fetchers (OAI-SearchBot, ChatGPT-User, PerplexityBot,
# Claude-SearchBot) are NOT listed, so BetSweep can still be found and cited. Google-Extended and Applebot-Extended are tokens, not
# crawlers: they tell Google and Apple not to use what Googlebot / Applebot already fetched for training, and do not touch search.
_AI_TRAIN = ("GPTBot", "ClaudeBot", "anthropic-ai", "Google-Extended", "Applebot-Extended", "meta-externalagent", "CCBot", "Bytespider", "Amazonbot", "cohere-ai", "cohere-training-data-crawler", "AI2Bot")
open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /me/\n\n" + "".join(f"User-agent: {_b}\n" for _b in _AI_TRAIN) + f"Disallow: /\n\nSitemap: {BASE}/sitemap.xml\n")
print(f"sitemap: {len(set(_urls))} urls")
# ---- owner 11/11 ("I'd want this on the menu of every page"): the pages this build did not make - older receipts, /season/ between
# gradings, earlier weeks' short-link pages - keep whatever menu they were last built with (on 11/11: 26 live pages on three generations
# of menu). rechrome.py gives each of them this build's menu, shared stylesheet and script and writes the copy here, so the copy step
# (reprice.copy_into_clone) publishes them with everything else. Their own content is not touched.
try:
    import rechrome as _RC, reprice as _RP
    _rc_done, _rc_skip = _RC.refresh(os.environ.get("BS_SITE") or _clone, SITE, sitenav, apptabs, next_strip, SHARED, _RP.MERGE, _RP.PROTECTED, _BUILD_T0)
    print(f"rechrome: {len(_rc_done)} older pages given this build's menu" + ((": " + ", ".join(_rc_done[:40])) if _rc_done else "") + (f"; {len(_rc_skip)} left as they are: {', '.join(_rc_skip[:20])}" if _rc_skip else ""))
except Exception as _e: print("WARN rechrome failed (older pages keep the menu they had):", _e)
n = sum(len(fs) for _, _, fs in os.walk(SITE)); mb = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(SITE) for f in fs) / 1e6
print(f"site: {n} files, {mb:.1f} MB -> {SITE}; pages: {made}; receipts: {weeks}")
