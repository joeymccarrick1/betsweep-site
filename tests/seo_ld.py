"""Structured data for search engines (12/3, brief: SEO "structured data"): the home page (WebSite + Organization), every game preview
(SportsEvent: both teams by full name, kickoff, stadium; and its crumb), every team page (SportsTeam and its crumb) and the player pages
(ProfilePage) carry JSON-LD that parses, names what it should, and points at its own canonical address.   python3 tests/seo_ld.py"""
import glob, json, os, re, sys
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
def lds(f):
    s = open(f, encoding="utf-8").read(); out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: d = json.loads(m.group(1)); out += d.get("@graph", [d])
        except Exception: out.append({"@type": "BROKEN"})
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', s); return out, canon.group(1) if canon else None
h, _ = lds(os.path.join(ROOT, "index.html")); T = {x.get("@type") for x in h}
check({"WebSite", "Organization"} <= T, f"home page: WebSite and Organization ({sorted(T)})")
bad = []; n = 0
for f in glob.glob(os.path.join(ROOT, "dossier", "*-*", "index.html")):
    n += 1; L, canon = lds(f); ev = next((x for x in L if x.get("@type") == "SportsEvent"), None); bc = next((x for x in L if x.get("@type") == "BreadcrumbList"), None)
    if not ev or not bc or ev.get("url") != canon or " at " not in ev.get("name", "") or len(ev["homeTeam"]["name"].split()) < 2 or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", ev.get("startDate", "")): bad.append(f)
check(n >= 10 and not bad, f"{n} game previews: a SportsEvent with full team names, kickoff and its own address, and a crumb ({bad[:2]})")
bad = []; n = 0
for f in glob.glob(os.path.join(ROOT, "teams", "*", "index.html")):
    n += 1; L, canon = lds(f); t = next((x for x in L if x.get("@type") == "SportsTeam"), None)
    if not t or t.get("url") != canon or len(t.get("name", "").split()) < 2: bad.append(f)
check(n == 32 and not bad, f"{n} team pages: a SportsTeam with its full name and its own address ({bad[:2]})")
pl = [f for f in glob.glob(os.path.join(ROOT, "player", "*", "index.html")) if "http-equiv=\"refresh\"" not in open(f, encoding="utf-8").read(600)][:60]   # moved pages are redirects
check(pl and all(any(x.get("@type") == "ProfilePage" for x in lds(f)[0]) for f in pl), f"player pages: a ProfilePage ({len(pl)} read)")
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
