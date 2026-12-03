"""first_screen.py - the Parlay Builder's first screen, written into the page at build time.

Why (RUNBOOK, 12/2 page-speed baseline): the builder draws everything from its data file (about 390 KB compressed). On a slow phone
the shell is on screen at 1.2 s and then sits empty until 4.7 s, when the data is in and the script has run. The first screen is the
same for every first visit, so the build can draw it once and ship it as plain HTML: the best-legs strip (its first cards), the
market row, and every game's folded card. The page's own script then draws over it exactly as it always has - it sets #games itself
and removes #bqhold (the room kept for the two strips) as it puts its own strips in.

How: the built page is opened in the build's headless Chromium at phone width with nothing stored (a first visit), and what its own
script drew is copied out. Nothing here knows how a card is made, so the copy cannot drift from the page.

  python3 first_screen.py [site dir]        default ./site; edits <site>/build/index.html in place

Safe to fail: no browser, a page that did not draw, or marks that are not where they were -> the page is left as it was (exit 0 with
a "skipped" line), and the builder works as before.
"""
import asyncio, functools, http.server, os, re, socket, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "site")
PAGE = os.path.join(SITE, "build", "index.html")
HOLD = '<div id="bqhold" class="bqhold" aria-hidden="true"></div>'
GAMES = '<div class="games" id="games"></div>'
CARDS = 4          # best-legs cards kept (two are in sight on a phone; the script draws six, then the rest)
MARK = "<!--bs:first-->"
# A tap on the first copy, before the page's script is in, goes nowhere. This notes the last one - which button, by its own data-
# attribute and its place among the buttons that share it - and the builder's script presses the real button once it has drawn
# (build_builder.py, right after it removes #bqhold). It stops listening once the script is up (window.__bsUp).
TAPS = ("<script>(function(){var K=['data-i','data-g','data-gl','data-gp','data-side','data-pos','data-mk','data-td'];"
        "function f(e){if(window.__bsUp){document.removeEventListener('click',f,true);return}"
        "var b=e.target&&e.target.closest&&e.target.closest('button');if(!b)return;"
        "var z=b.closest('#bqhold')?'s':b.closest('#games')?'g':'';if(!z)return;"
        "var a=K.filter(function(k){return b.hasAttribute(k)})[0];if(!a)return;"
        "var q='button['+a+'=\"'+String(b.getAttribute(a)).replace(/[\"\\\\]/g,'')+'\"]',"
        "r=document.querySelectorAll((z==='s'?'#bqhold ':'#games ')+q);"
        "window.__bsTap={z:z,q:q,n:[].indexOf.call(r,b),at:Date.now()}}"
        "document.addEventListener('click',f,true)})()</script>")

GRAB = r"""(keep) => {
  function copy(sel){ var e = document.querySelector(sel); if(!e) return ''; var c = e.cloneNode(true);
    c.removeAttribute('id'); [].forEach.call(c.querySelectorAll('[id]'), function(x){ x.removeAttribute('id'); });
    [].forEach.call(c.querySelectorAll('[aria-busy]'), function(x){ x.removeAttribute('aria-busy'); });
    return c; }
  var bq = copy('section.bq'), mk = copy('section.mkf'), g = document.getElementById('games');
  if(bq){ var cs = bq.querySelectorAll('.bqc'); for(var i = cs.length - 1; i >= keep; i--) cs[i].parentNode.removeChild(cs[i]); }
  return { bq: bq ? bq.outerHTML : '', mkf: mk ? mk.outerHTML : '', games: g ? g.innerHTML : '',
           n: g ? g.querySelectorAll('.gcard').length : 0, open: g ? g.querySelectorAll('.ghd[aria-expanded="true"]').length : 0 };
}"""


def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}"


async def grab(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        try:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
            pg = await ctx.new_page()
            await pg.route(lambda u: not u.startswith(base), lambda r: r.abort())      # nothing off the site: no account, no live scores
            await pg.goto(base + "/build/", wait_until="load")
            await pg.wait_for_selector("#games .gcard", timeout=30000)
            await pg.wait_for_function("!document.getElementById('bqhold')", timeout=30000)
            await pg.wait_for_timeout(300)
            return await pg.evaluate(GRAB, CARDS)
        finally:
            await b.close()


def main():
    if not os.path.isfile(PAGE): print("first screen: skipped - no builder page"); return
    html = open(PAGE, encoding="utf-8").read()
    if MARK in html: print("first screen: skipped - already written"); return
    if html.count(GAMES) != 1: print("first screen: skipped - the games list is not where it was"); return
    try:
        srv, base = serve(SITE)
        try: got = asyncio.run(grab(base))
        finally: srv.shutdown()
    except Exception as e:
        print(f"first screen: skipped - {type(e).__name__}: {str(e)[:160]}"); return
    if not got or not got.get("games") or not got.get("n"): print("first screen: skipped - the page drew no games"); return
    if got.get("open"): print("first screen: skipped - a game was open on a first visit"); return
    out = html.replace(GAMES, '<div class="games" id="games">' + MARK + got["games"] + "</div>", 1)
    strips = (got.get("bq") or "") + (got.get("mkf") or "")
    if strips and html.count(HOLD) == 1:
        # min-height:0 - the room the empty hold kept is a round figure; with the strips themselves in it, their own height is exact
        out = out.replace(HOLD, '<div id="bqhold" class="bqhold" style="min-height:0">' + strips + "</div>", 1)
    else: strips = ""
    if re.search(r"<script\b", got["games"] + strips, re.I): print("first screen: skipped - a script tag in the drawn part"); return
    out = out.replace(MARK, MARK + TAPS, 1)
    tmp = PAGE + ".tmp"; open(tmp, "w", encoding="utf-8").write(out); os.replace(tmp, PAGE)
    print(f"first screen: {got['n']} game cards{', the best-legs strip and the market row' if strips else ''} written into the builder page "
          f"(+{(len(out) - len(html)) / 1024:.0f} KB before compression)")


if __name__ == "__main__":
    main()
