"""Page weight budget (12/3, brief: "a budget check in the publish job"). For the pages people open most, the bytes a phone must fetch
before the first draw - the page, its stylesheets, every script that holds up parsing (no async/defer), and every image not marked lazy -
counted gzipped, as the site serves them. Each page has a budget (what it weighed on 12/3, plus room for a normal week's growth); a
page over it fails, naming what grew. It catches the kind of thing found on 12/3: a hidden 97 KB logo every phone fetched, a data
file that had doubled. Bytes, not timings, so it reads the same on any machine.   python3 tests/budget.py   (SITE=<built site>)"""
import gzip, os, re, sys
ROOT = os.environ.get("SITE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
KB = 1024
# page -> budget in KB gzipped (12/3 measured, +20%; raise a budget only with a reason in the RUNBOOK)
BUDGET = {"/": 190, "/build/": 720, "/live/": 290, "/boards/": 800, "/best/": 110, "/epl/": 420, "/nba/": 300}   # 12/3: 160, 604, 238, 667, 90, 256, 125; a sport page swings with the slate (the 12/2 EPL page was 366 KB, an NBA night of 14 games about twice a quiet one), so those two have room for a full one
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
def gz(path):
    try: return len(gzip.compress(open(path, "rb").read(), 6))
    except FileNotFoundError: return None
def local(u, base):
    if u.startswith("http") or u.startswith("//") or u.startswith("data:"): return None
    u = u.split("?")[0].split("#")[0]
    return os.path.join(ROOT, u.lstrip("/")) if u.startswith("/") else os.path.join(ROOT, base.lstrip("/"), u)
rows = []
for page, budget in BUDGET.items():
    f = os.path.join(ROOT, page.lstrip("/"), "index.html")
    if not os.path.exists(f): print(f"SKIP {page}: not in this build"); continue
    html = open(f, encoding="utf-8").read(); parts = [("page", gz(f))]; missing = []
    for tag in re.findall(r"<script\b[^>]*\bsrc=\"[^\"]+\"[^>]*>", html):
        if re.search(r"\b(async|defer)\b|type=\"module\"", tag): continue
        p = local(re.search(r'src="([^"]+)"', tag).group(1), page)
        if p: (parts.append((os.path.relpath(p, ROOT), gz(p))) if gz(p) is not None else missing.append(p))
    for tag in re.findall(r"<link\b[^>]*rel=\"stylesheet\"[^>]*>", html):
        m = re.search(r'href="([^"]+)"', tag); p = local(m.group(1), page) if m else None
        if p and gz(p) is not None: parts.append((os.path.relpath(p, ROOT), gz(p)))
    for tag in re.findall(r"<img\b[^>]*>", html):
        if 'loading="lazy"' in tag: continue
        m = re.search(r'src="([^"]+)"', tag); p = local(m.group(1), page) if m else None
        if p and os.path.exists(p): parts.append((os.path.relpath(p, ROOT), os.path.getsize(p)))   # pictures are already compressed
    seen = {}; [seen.setdefault(n, b) for n, b in parts]; tot = sum(seen.values())
    big = sorted(seen.items(), key=lambda x: -x[1])[:3]
    check(tot <= budget * KB and not missing, f"{page}: {tot / KB:.0f} KB before the first draw (budget {budget} KB); largest: " + ", ".join(f"{n} {b / KB:.0f} KB" for n, b in big) + (f"; MISSING {missing[:2]}" if missing else ""))
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
