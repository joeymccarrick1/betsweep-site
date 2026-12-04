#!/usr/bin/env python3
"""tests/storylines.py - the automatic storylines on the NFL matchup cards (12/4, storylines.py).

On the built /boards/ page: each card shows at most three storylines, no line twice, each a plain sentence; and every storyline agrees
with the card it sits on or with the season's schedule:
  - "X starts at quarterback for T in place of Y" -> the card's own Turnover risk flag names X and Y
  - "T is without ..." -> the card's "<T> missing pieces" flag names the same players
  - "Weather game: ..." -> the card's forecast has that wind (15+) or that rain / snow
  - "The week's lowest / highest total (N)" -> N is the card's O/U and the lowest / highest O/U on the page
  - streaks, rematches and rest (when in/games.csv is beside the tests): recomputed from this season's results
Also the module itself on made-up seasons: a streak ends at a loss or a push, a tie is not a win, a home favorite's cover.
  SITE=<built site> python3 tests/storylines.py
"""
import csv, html, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import storylines as ST
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
# ---- the module on made-up seasons
def g(w, a, as_, h, hs, sp=0, tl=40): return {"season": "2026", "game_type": "REG", "week": str(w), "gameday": f"2026-09-{w:02d}", "gametime": "12:00", "away_team": a, "away_score": str(as_), "home_team": h, "home_score": str(hs), "spread_line": str(sp), "total_line": str(tl), "div_game": "0", "away_rest": "7", "home_rest": "7"}
S = {"past": [g(1, "AAA", 10, "BBB", 20, 3), g(2, "CCC", 14, "BBB", 21, 3), g(3, "BBB", 30, "DDD", 27, -2), g(4, "EEE", 17, "BBB", 17)], "this": [g(5, "BBB", 0, "FFF", 0)], "week": 5}
check(not any("BBB" in t and "won" in t for t in ST.lines(S, "BBB", "FFF")), "a tie ends a winning streak")
S["past"] = S["past"][:3]
check(any(t == "BBB has won 3 straight." for t in ST.lines(S, "BBB", "FFF")), "three straight wins is a storyline")
check(ST._row(g(1, "AAA", 10, "BBB", 20, 3), "BBB")[1] > 0 and ST._row(g(1, "AAA", 10, "BBB", 12, 3), "BBB")[1] < 0 and ST._row(g(1, "AAA", 10, "BBB", 13, 3), "BBB")[1] == 0,
      "a home favorite of 3 covers by winning by 4+, not by 2, and a 3-point win is a push")
check(ST._streak([1, -1, 1, 1]) == (2, 1) and ST._streak([1, 1, 0]) == (0, 0) and ST._streak([-2, -1, -3]) == (3, -1), "a streak is the run at the end, a push ends it")
# ---- the built page
P = os.path.join(SITE, "boards", "index.html")
if not os.path.isfile(P): print("SKIP no boards page"); print(f"storylines: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
h = open(P, encoding="utf-8").read()
cards = re.findall(r'<section class="card[^"]*" id="([A-Z]+-[A-Z]+)"(.*?)</section>', h, re.S)
T = lambda x: html.unescape(re.sub(r"<[^>]+>", " ", x))
withs, n_all = 0, 0; bad = []
OU = {}
for gid, body in cards:
    m = re.search(r"O/U ([\d.]+)", body)
    if m: OU[gid] = float(m.group(1))
lo, hi = (min(OU.values()), max(OU.values())) if OU else (None, None)
SCHED = os.path.join(HERE, "in", "games.csv"); SS = None
if os.path.isfile(SCHED):
    try: SS = ST.load(os.path.join(HERE, "in"), 2026, int(re.search(r'data-w="(\d+)"', h).group(1)))
    except Exception as e: SS = None; print("   (schedule not read:", e, ")")
for gid, body in cards:
    m = re.search(r'<div class="story"><b>Storylines</b><ul>(.*?)</ul></div>', body, re.S)
    if not m: continue
    items = [html.unescape(x) for x in re.findall(r"<li>(.*?)</li>", m.group(1))]; withs += 1; n_all += len(items)
    if not (1 <= len(items) <= 3 and len(set(items)) == len(items) and all(len(t) <= 160 and t.endswith(".") for t in items)): bad.append((gid, "shape", items))
    flags = {}
    for k, v in re.findall(r"<li><b>([^<]+)</b>(.*?)</li>", body, re.S): flags[html.unescape(k)] = flags.get(html.unescape(k), "") + " | " + T(v)   # a key can come twice (both teams)
    for t in items:
        q = re.match(r"(.+) starts at quarterback for (.+) in place of (.+?)( \(|\.)", t)
        if q and not ("Turnover risk" in flags and q.group(1) in flags["Turnover risk"] and q.group(3) in flags["Turnover risk"]): bad.append((gid, "qb", t))
        if t.startswith("Stand-in quarterbacks on both sides"):
            pairs = re.findall(r"(?:: | and )(.+?) for .+? in place of (.+?)(?= and |\.$)", t)
            if len(pairs) != 2 or not all(x in flags.get("Turnover risk", "") and y in flags.get("Turnover risk", "") for x, y in pairs): bad.append((gid, "qb2", t, pairs))
        if " without " in t and not any(k.endswith("missing pieces") and t.split(" without ", 1)[1].rstrip(".") in v for k, v in flags.items()): bad.append((gid, "out", t))
        if t.startswith("Weather game"):
            wx = T(re.search(r'<div class="ginfo">(.*?)</div>', body, re.S).group(1)) if re.search(r'<div class="ginfo">(.*?)</div>', body, re.S) else ""
            wm = re.search(r"wind (\d+)", t); wn = re.search(r"wind (\d+)", wx)
            if (wm and not (wn and int(wn.group(1)) >= 15)) or (("rain" in t or "snow" in t) and not re.search(r"rain|snow", wx, re.I)): bad.append((gid, "wx", t, wx[:120]))
        x = re.match(r"The week's (lowest|highest) total \(([\d.]+)\)", t)
        if x and not (OU.get(gid) == float(x.group(2)) == (lo if x.group(1) == "lowest" else hi)): bad.append((gid, "slate", t, OU.get(gid), lo, hi))
        if SS:
            a, b = gid.split("-"); want = ST.lines(SS, a, b, n=99)
            if re.search(r"straight|Second meeting|days of rest|off a bye|division game", t) and t not in want: bad.append((gid, "schedule", t))
check(withs >= max(3, len(cards) // 3), f"most cards carry storylines ({withs} of {len(cards)} cards, {n_all} lines)")
check(not bad, "every storyline is at most three a card, a plain sentence, and agrees with its card or this season's results" + (f" - first off: {bad[0]}" if bad else ""))
if not SS: print("   (no in/games.csv beside the tests: streaks and rematches were not recomputed)")
print(f"storylines: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
