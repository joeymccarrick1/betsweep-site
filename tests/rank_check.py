#!/usr/bin/env python3
"""tests/rank_check.py - rank_check.py (12/5): the sheet's defense rank tab recomputed from the game log it reads, and the guard that keeps
an all-one-rank last-3 block ("L3 #1" on every matchup, the owner's report on 12/5) off the pages.

  1. degenerate(): a block of one or two different ranks is no ranking; a real block is one
  2. check() on a made-up season: ranks that match the log pass; a last-3 block that read an empty window fails; season ranks from a log
     cut short (the row-3000 limit) fail
  3. with the sheet mirror in reach (IN), the live tab matches the live log
No network, no site."""
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import rank_check as RC

ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

check(not RC.degenerate({}) and RC.degenerate({"A": [1, 1, 1], "B": [1, 1, 1]}) and RC.degenerate({"A": [1, 2], "B": [2, 1]})
      and not RC.degenerate({"A": [1, 2, 3], "B": [3, 2, 1]}),
      "a block with two or fewer different ranks over every team and column is no ranking (an empty window ties everyone at #1); a real one is")

random.seed(7)
teams = [f"T{i:02d}" for i in range(32)]
log = [["Week", "Player", "Team", "Pos", "Opponent", "Pass Att", "Completions", "Pass Yds", "Pass TD", "INT", "Rush Att", "Rush Yds", "Rush TD", "Targets", "Receptions", "Rec Yds", "Rec TD"]]
for w in range(1, 13):
    for i, t in enumerate(teams):
        if (i + w) % 9 == 0: continue                        # a bye now and then: per game divides by the weeks a team played
        for pos in ("QB", "RB", "WR", "TE"):
            log.append([str(w), f"{pos} vs {t}", "X", pos, t] + [str(random.randint(0, 40 if pos != "QB" else 400)) for _ in range(12)])
W = 13
def write(folder, season, last3, logrows):
    head = ["Defense"] + list(RC.COLS)
    rows = [head] + [[t] + [str(x) for x in season[t]] for t in teams] + [[], ["LAST 3 WEEKS (per game, weeks W-3 to W-1)"], head] + [[t] + [str(x) for x in last3[t]] for t in teams]
    json.dump({"values": rows}, open(os.path.join(folder, "ranks.json"), "w"))
    json.dump({"values": logrows}, open(os.path.join(folder, "gamelog.json"), "w"))
    json.dump({"values": [["Setting", "Value"], ["Projection Week", str(W)]]}, open(os.path.join(folder, "settings.json"), "w"))
with tempfile.TemporaryDirectory() as d:
    s_ok, l3_ok = RC.ranks(log[1:], teams, -99, W), RC.ranks(log[1:], teams, W - 3, W)
    write(d, s_ok, l3_ok, log); good, info = RC.check(d)
    check(good and info["season_off"] == 0 and info["last3_off"] == 0 and info["last3_distinct"] > 2, f"ranks that match the log pass ({info})")
    write(d, s_ok, {t: [1] * 15 for t in teams}, log); bad1, info1 = RC.check(d)
    check(not bad1 and info1["last3_distinct"] == 1, "a last-3 block where every team is #1 (the window read no games) fails")
    cut = len(log) * 3 // 4
    write(d, RC.ranks(log[1:cut], teams, -99, W), RC.ranks(log[1:cut], teams, W - 3, W), log); bad2, info2 = RC.check(d)
    check(not bad2 and info2["season_off"] > 0.02 * 480, f"season ranks from a log cut short (the 12/5 row-3000 limit) fail: {info2['season_off']} of 480 off")
IN = os.environ.get("IN")
if IN and all(os.path.exists(os.path.join(IN, f)) for f in ("ranks.json", "gamelog.json", "settings.json")):
    live, li = RC.check(IN)
    check(live, f"the live tab matches the live game log: season {480 - li['season_off']} of 480, last 3 weeks {480 - li['last3_off']} of 480, {li['last3_distinct']} different last-3 ranks")
else:
    print("(no sheet mirror in reach: the live tab is not checked here - the build's 'defense ranks check' step checks it)")
print(f"rank_check: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
