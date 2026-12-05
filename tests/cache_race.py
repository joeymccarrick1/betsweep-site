#!/usr/bin/env python3
"""tests/cache_race.py - the 12/4 caching and race-condition audit (brief #3 "caching, race conditions").

Caching
  1. The service worker (build_site.py's SW, run in Node with fake caches and fetch): every same-origin JSON file is network-first
     (/b/slip.json, /b/slipbk.json, /nba/board.json, /data/...), so is a request that asks to revalidate (no-cache); hashed and stamped
     scripts and stylesheets stay cache-first; pages are network-first.
  2. assetver.py on made-up pages: each of the six unhashed shared files gets its own content hash on every reference, an old "?v=1106"
     is replaced (not stacked), unchanged files leave pages byte-for-byte alone, a changed file moves only its own stamp, and the
     session-written folders (posts/, promo-slips/) are not touched.
  3. On a built site (SITE=<clone>): no page loads one of the six without the file's current hash.
Races
  4. BSLive (live.py, in Chromium with a fake fetch and clock): one scoreboard request at a time; an answer older than one already
     shown is dropped, so a slow ESPN answer cannot put old scores back (and re-fire the touchdown celebration).
  5. The messages page and the live page's sweat room drop answers older than one already shown (the guards are in the built code).
  SITE=<built site> python3 tests/cache_race.py
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
SITE = os.environ.get("SITE") or ""
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

# ---------------------------------------------------------------- 1. the service worker's routes
src = open(os.path.join(HERE, "build_site.py"), encoding="utf-8").read()
m = re.search(r"\nSW = r'''(.*?)'''", src, re.S)
sw = m.group(1).replace("__V__", "test") if m else ""
check(bool(sw), "the service worker template is found in build_site.py")
harness = r"""
var H = {}, log = [];
global.self = {addEventListener: function(t, f){ H[t] = f; }, skipWaiting: function(){}, clients: {claim: function(){}}, registration: {}};
global.location = {origin: 'https://betsweep.co'};
global.caches = {open: function(){ return Promise.resolve({put: function(){ log.push('put'); }, add: function(){ return Promise.resolve(); }}); },
                 match: function(){ log.push('cache'); return Promise.resolve(null); }, keys: function(){ return Promise.resolve([]); }};
global.fetch = function(){ log.push('net'); return Promise.resolve({ok: true, clone: function(){ return this; }}); };
__SW__
var cases = JSON.parse(process.argv[2]), out = {};
(async function(){
  for (var c of cases){
    log = []; var p = null;
    H.fetch({request: {method: 'GET', url: 'https://betsweep.co' + c[0], mode: c[1] || 'cors', cache: c[2] || 'default'}, respondWith: function(x){ p = x; }});
    if(p) await p; out[c[0] + '|' + (c[1] || '') + '|' + (c[2] || '')] = log[0] || 'none';
  }
  console.log(JSON.stringify(out));
})();
""".replace("__SW__", sw)
cases = [["/b/slip.json"], ["/b/slipbk.json"], ["/nba/board.json"], ["/data/pulse.json"], ["/player/x/sheet.json"],
         ["/b/books.json", "cors", "no-cache"], ["/s/app-06fb55dc0a.js"], ["/account.js?v=3f9c1a0b2e"], ["/player/player.css?v=1"],
         ["/logo.png"], ["/build/", "navigate"]]
try:
    tmpd = tempfile.mkdtemp(); hp = os.path.join(tmpd, "sw_harness.js"); open(hp, "w").write(harness)
    r = subprocess.run(["node", hp, json.dumps(cases)], capture_output=True, text=True, timeout=60)
    got = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    shutil.rmtree(tmpd)
except Exception as e:
    got = {}; print("   (node harness:", e, ")")
first = lambda u, mode="", c="": got.get(u + "|" + mode + "|" + c)
check(all(first(u) == "net" for u in ("/b/slip.json", "/b/slipbk.json", "/nba/board.json", "/data/pulse.json", "/player/x/sheet.json")),
      f"every same-origin JSON file goes to the network first ({ {k: v for k, v in got.items() if '.json' in k} })")
check(first("/b/books.json", "cors", "no-cache") == "net", "a request that asks to revalidate (no-cache) goes to the network")
check(first("/s/app-06fb55dc0a.js") == "cache" and first("/account.js?v=3f9c1a0b2e") == "cache" and first("/player/player.css?v=1") == "cache" and first("/logo.png") == "cache",
      "hashed and stamped scripts, stylesheets and images stay cache-first")
check(first("/build/", "navigate") == "net", "pages are network-first")

# ---------------------------------------------------------------- 2. assetver.py on made-up pages
import assetver as AV
root = tempfile.mkdtemp()
def w(rel, text):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(text)
w("account.js", "var a = 1;"); w("risk.js", "var r = 1;"); w("player/player.css", ".x{}"); w("player/player.js", "var p;"); w("teams/teams.js", "var t;"); w("import.js", "var i;")
PAGE = ('<link rel="stylesheet" href="/player/player.css"><script defer src="/account.js"></script><script defer src="/risk.js?v=1106b"></script>'
        '<script src="/player/player.js"></script><a href="/player/">players</a><script src="/player/player.json.js"></script>')
w("index.html", PAGE); w("build/index.html", PAGE); w("receipts/week9/index.html", PAGE); w("posts/x/index.html", PAGE); w("promo-slips/a.html", PAGE)
h = lambda rel: hashlib.sha1(open(os.path.join(root, rel), "rb").read()).hexdigest()[:10]
n, seen = AV.stamp(root)
t = open(os.path.join(root, "index.html"), encoding="utf-8").read()
check(n == 3 and seen == 3 and f'src="/account.js?v={h("account.js")}"' in t and f'src="/risk.js?v={h("risk.js")}"' in t and "1106b" not in t
      and f'href="/player/player.css?v={h("player/player.css")}"' in t and f'src="/player/player.js?v={h("player/player.js")}"' in t,
      f"each shared file gets its own content hash; an old hand-written ?v= is replaced, not stacked ({n} of {seen} pages)")
check('href="/player/"' in t and 'src="/player/player.json.js"' in t, "other addresses that start the same way are left alone")
check(open(os.path.join(root, "posts/x/index.html"), encoding="utf-8").read() == PAGE and open(os.path.join(root, "promo-slips/a.html"), encoding="utf-8").read() == PAGE,
      "the session-written folders (posts/, promo-slips/) are not touched")
before = {p: open(os.path.join(root, p), "rb").read() for p in ("index.html", "build/index.html", "receipts/week9/index.html")}
n2, _ = AV.stamp(root)
check(n2 == 0 and all(open(os.path.join(root, p), "rb").read() == b for p, b in before.items()), "a second run with no file changed changes no page (no churn in the commit)")
w("account.js", "var a = 2;"); n3, _ = AV.stamp(root); t3 = open(os.path.join(root, "index.html"), encoding="utf-8").read()
check(n3 == 3 and f'/account.js?v={h("account.js")}' in t3 and f'/risk.js?v={h("risk.js")}' in t3, "a changed file moves only its own stamp, on every page")
shutil.rmtree(root)

# ---------------------------------------------------------------- 3. the built site
if SITE and os.path.isfile(os.path.join(SITE, "account.js")):
    st = AV.stamps(SITE); rx = AV.rx_for(st); bad = []; seen = 0
    for d, ds, fs in os.walk(SITE):
        ds[:] = [x for x in ds if x not in AV.SKIP]
        for f in fs:
            if not f.endswith(".html"): continue
            tx = open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()
            for mm in re.finditer(r'(?:src|href)=["\'](' + "|".join(re.escape(k) for k in st) + r')(\?v=[^"\'#]*)?["\'#]', tx):
                seen += 1
                if mm.group(2) != "?v=" + st[mm.group(1)]: bad.append((os.path.relpath(os.path.join(d, f), SITE), mm.group(0)[:60]))
    check(seen > 100 and not bad, f"on the built site every reference to the six shared files carries the file's current hash ({seen} references)" + (f" - first off: {bad[0]}" if bad else ""))
    swb = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read() if os.path.isfile(os.path.join(SITE, "sw.js")) else ""
    check("\\.json$" in swb and "'no-cache'" in swb, "the published service worker sends JSON and revalidating requests to the network")
else:
    print("SKIP no built site (SITE) - the stamp check on real pages waits for a build")

# ---------------------------------------------------------------- 4. BSLive in a browser: one request at a time, newest answer wins
import live as LV
from playwright.sync_api import sync_playwright
JS = r"""
() => {
  window.__T = 1000000; Date.now = function(){ return window.__T; };
  var calls = []; window.__calls = calls;
  window.fetch = function(u){ var res; var p = new Promise(function(r){ res = r; }); calls.push({u: u, res: res}); return p; };
  var shown = []; window.__shown = shown;
  var ko = window.__T + 60000;
  window.BSLive.start([{gid: 'A-B', a: 'A', b: 'B', ko: ko}], function(m){ var s = m['A-B']; if(s && s.sa != null) shown.push(s.sa + '-' + s.sb); });
}
"""
def ev(a, b):   # one ESPN scoreboard answer for game A-B
    return {"events": [{"id": "1", "competitions": [{"competitors": [{"homeAway": "home", "team": {"abbreviation": "B", "id": "2"}, "score": str(b)},
                                                                     {"homeAway": "away", "team": {"abbreviation": "A", "id": "1"}, "score": str(a)}],
                                                     "status": {"type": {"state": "in", "shortDetail": "Q2"}}}], "status": {"type": {"state": "in", "shortDetail": "Q2"}}}]}
try:
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page()
        pg.set_content("<html><body><script>" + LV.LIVE_JS.replace("</script>", "<\\/script>") + "</script></body></html>")
        pg.evaluate(JS)
        n1 = pg.evaluate("window.__calls.length")
        pg.evaluate("window.BSLive.refresh()"); n2 = pg.evaluate("window.__calls.length")
        check(n1 == 1 and n2 == 1, f"while a scoreboard request is out, another is not started ({n1} then {n2})")
        pg.evaluate("window.__T += 13000; window.BSLive.refresh()"); n3 = pg.evaluate("window.__calls.length")
        check(n3 == 2, f"a request out past the 12-second cut-off no longer holds the next one ({n3} requests)")
        resp = lambda a, b: json.dumps(ev(a, b))
        pg.evaluate("(j) => window.__calls[1].res({ok: true, json: function(){ return Promise.resolve(JSON.parse(j)); }})", resp(14, 10)); pg.wait_for_timeout(50)
        pg.evaluate("(j) => window.__calls[0].res({ok: true, json: function(){ return Promise.resolve(JSON.parse(j)); }})", resp(7, 10)); pg.wait_for_timeout(50)
        shown = pg.evaluate("window.__shown")
        check(shown and shown[-1] == "14-10" and "7-10" not in shown, f"the older answer, landing last, is dropped: the page never goes back to 7-10 ({shown})")
        br.close()
except Exception as e:
    check(False, f"BSLive browser check ran ({e})")

# ---------------------------------------------------------------- 5. the other pollers carry the guard
msrc = open(os.path.join(HERE, "messages.py"), encoding="utf-8").read(); lsrc = open(os.path.join(HERE, "build_live.py"), encoding="utf-8").read()
check("my < LSHOWN" in msrc and "my < ISHOWN" in msrc and "my = ++LSEQ" in msrc and "my = ++ISEQ" in msrc,
      "the messages page numbers its inbox and room answers and drops one older than the last shown")
check("my < SWSHOWN" in lsrc and "++SWSEQ" in lsrc, "the live page's sweat room does the same")

print(f"cache_race: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
