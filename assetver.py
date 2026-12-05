#!/usr/bin/env python3
"""assetver.py - content stamps on the site's unhashed shared scripts and stylesheets (12/4 caching audit, brief #3 "caching").

GitHub Pages serves every file with a 10-minute cache, and the service worker (sw.js) serves scripts and stylesheets cache-first. The
shared files under /s/ carry a content hash in their names (app-<hash>.js, site-<hash>.css), so a new build means a new address and
nothing stale is ever served. Six shared files did not: /account.js and /risk.js (on every page), /player/player.css and
/player/player.js (the player pages), /teams/teams.js and /import.js. 712 pages loaded /account.js with no version at all and 15 with a
hand-written "?v=1106" from November. After a publish that changed one of them, a phone could run the old script under the new page -
for up to 10 minutes from the browser's cache, and through the service worker until the worker itself was replaced.

stamp(root) gives every reference in every page under root the file's own content hash: src="/account.js?v=3f9c1a0b2e". GitHub Pages
ignores the query, so the same file is served; the browser and the service worker key their caches on it, so a changed file is fetched
fresh and an unchanged one stays cached. Pages that did not change keep their bytes (no churn in the commit). Run by reprice.py on the
site clone after the build is copied in, so pages from earlier builds (receipts, season) are stamped too; the session-written folders
reprice.py protects (posts/, promo-slips/) are left alone.

  python3 assetver.py <site root>        # stamps, prints how many pages changed
"""
import hashlib, os, re, sys

ASSETS = ("account.js", "risk.js", "import.js", "player/player.css", "player/player.js", "teams/teams.js")
SKIP = {".git", ".github", "node_modules", "posts", "promo-slips"}


def stamps(root):
    """{"/account.js": "3f9c1a0b2e", ...} for the assets present under root"""
    out = {}
    for a in ASSETS:
        p = os.path.join(root, a)
        if os.path.isfile(p):
            out["/" + a] = hashlib.sha1(open(p, "rb").read()).hexdigest()[:10]
    return out


def rx_for(st):
    return re.compile(r'((?:src|href)=["\'])(' + "|".join(re.escape(k) for k in sorted(st, key=len, reverse=True)) + r')(?:\?v=[^"\'#]*)?(["\'#])')


def stamp_text(t, st, rx=None):
    rx = rx or rx_for(st)
    return rx.sub(lambda m: m.group(1) + m.group(2) + "?v=" + st[m.group(2)] + m.group(3), t)


def stamp(root, subs=None):
    """rewrite every page under root (or only under root/<sub> for each of subs - the small NBA publish copies a few folders and the
    assets themselves are the clone's); returns (pages changed, pages that reference an asset)"""
    st = stamps(root)
    if not st: return 0, 0
    rx = rx_for(st); n = seen = 0
    tops = [os.path.join(root, x) for x in subs if x not in SKIP] if subs else [root]
    for d, ds, fs in (w for top in tops if os.path.isdir(top) for w in os.walk(top)):
        ds[:] = [x for x in ds if x not in SKIP]
        for f in fs:
            if not f.endswith(".html"): continue
            p = os.path.join(d, f)
            try: t = open(p, encoding="utf-8").read()
            except Exception: continue
            if not rx.search(t): continue
            seen += 1
            t2 = stamp_text(t, st, rx)
            if t2 != t:
                open(p, "w", encoding="utf-8").write(t2); n += 1
    return n, seen


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
    n, seen = stamp(root)
    print(f"asset stamps: {n} of {seen} pages updated ({', '.join(k + '?v=' + v for k, v in stamps(root).items())})")
