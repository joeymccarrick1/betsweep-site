#!/usr/bin/env python3
"""tests/projtrail.py - this week's main lines and projections, build by build (12/4, projtrail.py).

The module on made-up builds: the main line is the rung nearest -115; a build that changes nothing adds no point; a game that has kicked
off adds none; the first point is kept when a key passes 30; the note says what moved and from when.
On the built site: data/projtrail-w<W>.json is this week's, every point is [minutes, line, odds, projection] with time going forward,
and every player page whose market moved carries exactly projtrail.note() for it on that market's row.
  SITE=<built site> python3 tests/projtrail.py
"""
import glob, html, json, os, re, sys, tempfile, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import projtrail as PT
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
os.environ.pop("BS_SITE", None); d = tempfile.mkdtemp(); now = time.time()
G = [{"gid": "A-B", "ko": (now + 86400) * 1000}, {"gid": "C-D", "ko": (now - 3 * 3600) * 1000}]
L = [{"pl": "P", "m": "Receiving Yards", "ln": 40.0, "o": -150, "proj": 44.0, "g": "A-B"}, {"pl": "P", "m": "Receiving Yards", "ln": 50.0, "o": -112, "proj": 44.0, "g": "A-B"},
     {"pl": "P", "m": "Under Receiving Yards", "ln": 49.5, "o": -110, "g": "A-B"}, {"pl": "Q", "m": "Rushing Yards", "ln": 60.0, "o": -115, "proj": 61.0, "g": "C-D"}]
T, n = PT.update(d, 13, L, G, now=now - 7200)
check(n == 1 and list(T["k"]) == ["P|Receiving Yards"] and T["k"]["P|Receiving Yards"][0][1:] == [50.0, -112, 44.0], "the main line is the rung nearest -115; unders and a started game add nothing")
T, n = PT.update(d, 13, L, G, now=now - 3600)
check(n == 0 and len(T["k"]["P|Receiving Yards"]) == 1, "a build that changes nothing adds no point")
L[1]["o"] = -125; L[0]["proj"] = L[1]["proj"] = 47.5
T, n = PT.update(d, 13, L, G, now=now)
nt = PT.note(T, "P|Receiving Yards")
check(n == 1 and nt.startswith("since ") and "FanDuel -112 → -125 at 50+" in nt and "projection 44 → 47.5" in nt, f"the note says what moved and from when ({nt})")
for i in range(40): L[1]["o"] = -100 - i; PT.update(d, 13, L, G, now=now + 60 * (i + 1))
a = json.load(open(os.path.join(d, "data", PT.fname(13))))["k"]["P|Receiving Yards"]
check(len(a) == 30 and a[0][2] == -112, "a key keeps 30 points, the first one among them")
# 12/4 22:44: pages drawn after the builder must read THIS build's trail, not the published copy one point behind
pub = tempfile.mkdtemp(); os.makedirs(os.path.join(pub, "data"))
json.dump({"week": 13, "k": {"P|Receiving Yards": [[1, 50.0, -112, 44.0]]}}, open(os.path.join(pub, "data", PT.fname(13)), "w"))
os.environ["BS_SITE"] = pub
try:
    n_pub = len(PT.load(d, 13)["k"]["P|Receiving Yards"]); n_built = len(PT.load(d, 13, built=True)["k"]["P|Receiving Yards"])
finally: os.environ.pop("BS_SITE", None)
check(n_pub == 1 and n_built == 30, f"update() starts from the published copy ({n_pub} point); pages read this build's copy ({n_built} points)")
# ---- the built site
B = os.path.join(SITE, "build", "index.html")
W = None
try:
    sys.path.insert(0, os.path.join(HERE, "tests")); import bsdata; W = bsdata.load(SITE)["week"]
except Exception as e: print("   (week not read:", e, ")")
F = os.path.join(SITE, "data", PT.fname(W)) if W else None
if not F or not os.path.isfile(F): print("SKIP no trail file on this site yet"); print(f"projtrail: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
T = json.load(open(F)); K = T.get("k") or {}
check(int(T.get("week")) == int(W) and len(K) >= 50, f"data/{PT.fname(W)} is this week's ({len(K)} player-markets)")
bad = [k for k, a in K.items() if not all(len(p) == 4 and isinstance(p[0], int) for p in a) or any(a[i][0] >= a[i + 1][0] for i in range(len(a) - 1)) or k.split("|")[1] not in PT.MK]
check(not bad, "every point is [minutes, line, odds, projection], time going forward, in the six markets" + (f" - first off: {bad[0]}" if bad else ""))
SL = {}
try: SL = json.load(open(os.path.join(SITE, "b", "players.json")))
except Exception: pass
slug = {x.get("n"): x.get("s") for x in SL if isinstance(x, dict)} if isinstance(SL, list) else {}
from plydata import slugify
mv = [(k, PT.note(T, k)) for k in K if PT.note(T, k)]
seen = 0; off = []
for k, nt in mv[:60]:
    pl, m = k.split("|"); s = slug.get(pl) or slugify(pl); f = os.path.join(SITE, "player", s, "index.html")
    if not os.path.isfile(f): continue
    h = open(f, encoding="utf-8").read(); seen += 1
    row = re.search(r'<tr class="mk"><td colspan="8">' + re.escape(html.escape(m)) + r'(.*?)</td>', h, re.S)
    if not row or ("· " + html.escape(nt)) not in row.group(1): off.append((k, nt, row.group(1)[:200] if row else None))
if mv: check(seen and not off, f"each moved market's row on the player's page says how it moved ({seen} pages read)" + (f" - first off: {off[0]}" if off else ""))
else: print("   (nothing has moved yet this week: the page check waits for a second build)")
print(f"projtrail: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
