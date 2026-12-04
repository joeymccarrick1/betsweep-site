#!/usr/bin/env python3
"""tests/social_xss.py - user-posted content is shown as text, never run (12/4, brief #21 "review of user-posted content").

Anyone signed in can write a Social row with their own client (RLS checks who, not what): the title, the take, and every field of every leg
(player, market, line, price, game, teams, the FanDuel ids, the poster's share code) are theirs to fill. The database checks the handle's
shape and the lengths; nothing else. So the pages that draw posts must escape every one of them.
This test feeds the Social page, the short-link page /b/?p= and the home page's Social strip posts whose every text field carries markup that would run if it were
drawn as HTML, an attribute break-out, and a javascript: address, then checks: nothing ran (window.__pwned unset), no element carries an
on* handler, every link stays http(s) / relative, the markup shows as plain text, no page errors.
Serves SITE (default ../site) itself; fakes the account client the way tests/social_feed.py does.
"""
import asyncio, json, os, re, sys, threading, http.server, functools, time, socket
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
P = os.path.join(ROOT, "social", "index.html")
if not os.path.isfile(P): print("SKIP no /social/ page in this build"); sys.exit(0)
WEEK = int(re.search(r"var W = (\d+),", open(P, encoding="utf-8").read()).group(1))
now = int(time.time() * 1000); FUT = now + 5 * 3600e3
def iso(ms): return __import__("datetime").datetime.fromtimestamp(ms / 1000, __import__("datetime").timezone.utc).isoformat()
X = '<img src=x onerror="window.__pwned=1">'                  # markup that runs if drawn as HTML
B = '" onmouseover="window.__pwned=2" data-x="'               # an attribute break-out
S = "<script>window.__pwned=3</script>"
J = "javascript:window.__pwned=4"
leg = {"k": "Evil" + X + "|Receptions|3", "pl": "Ev" + X + "il", "m": "Receptions" + B, "ms": "Rec" + S, "ln": "3" + X, "o": -150, "g": "BAL-LAC" + B, "tm": "BAL" + X,
       "opp": "LAC" + B, "ko": FUT, "fd": {"m": "42.1" + B, "s": "77" + X}, "sc": "ABC123" + B, "gl": None}
leg2 = {"k": "Good Guy|Receiving Yards|50", "pl": "Good Guy", "m": "Receiving Yards", "ms": "Rec yds", "ln": 50, "o": "-110" + X, "g": "BAL-LAC", "tm": "BAL", "opp": "LAC", "ko": FUT,
        "fd": {"m": J, "s": J}, "gl": {"k": "S" + B, "side": "BAL" + X}}
POST = {"id": 1, "user_id": "00000000-0000-0000-0000-000000000001", "tails": 1, "rx": {"fire": 1}, "result": None, "units": None, "status": "open", "handle": "hack" + X,
        "title": "Title " + X + B, "take": "Take " + S + X + B, "week": WEEK, "legs": [leg, leg2], "fd_odds": 300, "first_ko": iso(FUT), "last_ko": iso(FUT), "score": 3,
        "created_at": "2026-12-01T20:00:00Z"}
PROF = [{"user_id": POST["user_id"], "handle": "hack" + X, "color": "2" + B, "emoji": "😀" + X}]
FAKE = """window.__POSTS = %s; window.__CALLS = [];
var T = {feed_records: [{user_id: %s, handle: %s, graded: 3, won: 2, lost: 1, units: 1.2, posts: 3}], feed_profiles: %s, feed_tails: [], feed_reactions: [], feed_follows: []};
function Q(rows, t){ var f = {}, one = false, q = {select: function(){ return q; }, eq: function(k, v){ f[k] = v; return q; }, neq: function(){ return q; }, in: function(){ return q; }, gte: function(){ return q; },
  lte: function(){ return q; }, lt: function(){ return q; }, gt: function(){ return q; }, is: function(){ return q; }, not: function(){ return q; }, or: function(){ return q; }, order: function(){ return q; },
  limit: function(){ return q; }, range: function(){ return q; }, maybeSingle: function(){ one = true; return q; }, single: function(){ one = true; return q; },
  insert: function(){ return Promise.resolve({error: null}); }, upsert: function(){ return Promise.resolve({error: null}); }, delete: function(){ return q; },
  then: function(cb, eb){ var r = rows.filter(function(p){ return f.id == null || String(p.id) === String(f.id); }); return Promise.resolve({data: one ? (r[0] || null) : r, error: null}).then(cb, eb); }}; return q; }
window.bsAccount = {user: null, client: {rpc: function(){ return Promise.resolve({data: null, error: null}); }, from: function(t){ return t === 'feed_posts' ? Q(window.__POSTS, t) : Q(T[t] || [], t); }}};

""" % (json.dumps([POST]), json.dumps(POST["user_id"]), json.dumps(POST["handle"]), json.dumps(PROF))
# the short-link page makes its own client from the library (blocked here): hand it the same fake, with a signed-out session
FAKE_B = FAKE + """window.bsAccount.client.auth = {getSession: function(){ return Promise.resolve({data: {session: null}, error: null}); }, onAuthStateChange: function(){ return {data: {subscription: {unsubscribe: function(){}}}}; }};
Object.defineProperty(window, 'supabase', {value: {createClient: function(){ return window.bsAccount.client; }}, writable: false, configurable: false});
window.__BS_ACCOUNT = {url: 'https://fake.local', key: 'k'};"""
s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); PORT = s_.getsockname()[1]; s_.close()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
PROBE = """() => { var bad = [], links = [];
  document.querySelectorAll('*').forEach(function(el){ for (var i = 0; i < el.attributes.length; i++){ var a = el.attributes[i];
    if (/^on/i.test(a.name) && /__pwned/.test(a.value)) bad.push(el.tagName + ' ' + a.name);
    if (a.name === 'data-x') bad.push(el.tagName + ' data-x'); } });
  document.querySelectorAll('a[href], [src]').forEach(function(el){ var u = el.getAttribute('href') || el.getAttribute('src') || ''; if (/^\\s*javascript:/i.test(u)) links.push(el.tagName + ' ' + u.slice(0, 40)); });
  return {pwned: window.__pwned || null, bad: bad, js: links, text: document.body.innerText}; }"""
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for path, what in (("/social/", "Social feed"), ("/b/?p=1", "short-link page"), ("/", "home page's Social strip")):
            if path.startswith("/b/") and not os.path.isfile(os.path.join(ROOT, "b", "index.html")): print("note: no /b/ page - skipped"); continue
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
            await ctx.add_init_script(FAKE_B if path.startswith("/b/") else FAKE)
            await ctx.route("**/site.api.espn.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"events": []}'))
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            await pg.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="domcontentloaded"); await pg.wait_for_timeout(2500)
            # hover and tap everything in the post, in case a break-out landed on an element
            for sel in ("article.post", "article.post *", ".lg, .leg, li"):
                try:
                    for el in (await pg.query_selector_all(sel))[:60]:
                        try: await el.hover(timeout=300)
                        except Exception: pass
                except Exception: pass
            r = await pg.evaluate(PROBE)
            shown = "Title" in r["text"] or "Evil" in r["text"] or "Good Guy" in r["text"]
            check(shown, f"{what}: the post is drawn")
            check(not r["pwned"], f"{what}: no posted markup ran (window.__pwned {r['pwned']})")
            check(not r["bad"], f"{what}: no element took a handler or attribute from a post" + (f": {r['bad'][:4]}" if r["bad"] else ""))
            check(not r["js"], f"{what}: no javascript: address from a post" + (f": {r['js'][:3]}" if r["js"] else ""))
            check(not shown or "<img src=x" in r["text"] or "onerror" in r["text"], f"{what}: the markup shows as plain text")
            check(not errs, f"{what}: no page errors " + "; ".join(errs)[:200])
            await ctx.close()
        await b.close()
asyncio.run(run()); srv.shutdown()
print(f"social_xss: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
