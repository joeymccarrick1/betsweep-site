#!/usr/bin/env python3
"""tests/extra_rungs.py - extra_rungs.py (12/5): the FanDuel rungs the Leg Board has no room for, priced the Leg Board's own way.

  1. the sheet's rounding (half away from zero, 15 significant digits) and the board's percent / fair-odds text
  2. with the sheet mirror (IN): every yardage and catch rung on the board reproduces exactly (shown % and fair odds), and each extra
     rung is a FanDuel rung the board lacks, for a player-market the board carries, inside the odds pull's window, priced from the
     board's own projection
  3. a calibration copy that no longer matches the sheet adds nothing, and says why
  4. with a built site (SITE): the builder's extra legs carry a FanDuel betslip link and the line that says how they are priced
No network."""
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import extra_rungs as X

ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

check(X.sround(1462.4999999999998, 0) == 1463 and X.sround(0.24349999999999998, 3) == 0.244 and X.sround(-2.25, 1) == -2.3 and X.sround(2.24, 1) == 2.2
      and X.pct_text(0.2435) == "24.4%" and X.fair_text(0.064) == "+1463" and X.fair_text(0.7392) == "-283" and X.fair_text(0.5) == "-100",
      "the sheet's ROUND (half away from zero on 15 significant digits) and the board's percent and fair-odds text")

IN = os.environ.get("IN") or os.path.join(HERE, "in")
need = ("legboard.json", "links.json", "gamelog.json", "settings.json")
if all(os.path.exists(os.path.join(IN, f)) for f in need):
    board = X.vals(os.path.join(IN, "legboard.json")); links = X.vals(os.path.join(IN, "links.json"))
    L = X.Ladder(IN); n, bad = X.verify(L, board)
    check(n > 300 and not bad, f"every yardage and catch rung on the Leg Board reproduces exactly: {n - len(bad)} of {n} {bad[:2]}")
    xs, info = X.rows(IN, board, links)
    have = {(X.normname(r[0]), r[1], int(X.num(r[2]) or 0)) for r in board[1:] if len(r) > 2}
    pm = {(X.normname(r[0]), r[1]): r for r in board[1:] if len(r) > 17 and r[1] in X.COL and (X.num(r[7]) or 0) > 0}
    lk = {(X.normname(r[1]), r[2], int(X.num(r[3]) or 0)): r for r in links[1:] if len(r) > 7}
    good = all(len(r) == 19 and r[18] == "XR" and (X.normname(r[0]), r[1], int(r[2])) not in have and (X.normname(r[0]), r[1]) in pm
               and (X.normname(r[0]), r[1], int(r[2])) in lk and X.WINDOW[0] <= int(r[3]) <= X.WINDOW[1]
               and r[7] == pm[(X.normname(r[0]), r[1])][7] and r[4:6] == pm[(X.normname(r[0]), r[1])][4:6] for r in xs)
    check(good and info["added"] == len(xs) and not info["skipped"],
          f"{len(xs)} extra rungs: each is a FanDuel rung the board lacks, for a player-market the board carries, inside the pull's window, priced from the board's own projection ({info['by_market']})")
    one = next((r for r in xs), None)
    if one:
        k, _, _ = L.price(one[0], one[1], float(one[2]), float(one[7]))
        bk = X.sround(100 / (int(one[3]) + 100), 4) if int(one[3]) > 0 else X.sround(-int(one[3]) / (-int(one[3]) + 100), 4)
        check(one[10] == X.pct_text(k) and one[11] == X.fair_text(k) and one[12] == X.pct_text(bk) and one[13] == X.pct_text(X.sround(k - bk, 4)),
              f"a row reads like the board's: {one[:4]} shown {one[10]}, fair {one[11]}, book {one[12]}, edge {one[13]}, {one[14]}")
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(os.path.join(X.COPY, "prior_games_2025.json"), d)
        T = X.vals(os.path.join(X.COPY, "ou_calibration.json"))
        T2 = [T[0]] + [[r[0]] + [round(float(x) * 0.97, 4) if str(x) not in ("", "0") else x for x in r[1:]] for r in T[1:]]
        json.dump({"values": T2}, open(os.path.join(d, "ou_calibration.json"), "w"))
        xs2, info2 = X.rows(IN, board, links, copy=d)
        check(not xs2 and info2["off"] > 0 and "copy 'AUTO - OU Calibration'" in info2["skipped"] and "none added" in X.report(info2),
              f"a calibration copy the sheet no longer uses adds nothing and says why ({info2['off']} of {info2['checked']} board rungs off)")
else:
    print("(no sheet mirror in reach: the board check is not run here)")

SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
page = os.path.join(SITE, "build", "index.html")
if os.path.exists(page):
    import glob   # the builder's legs ride in its data file (build/data-<hash>.js) once the site is placed
    t = "".join(open(f, encoding="utf-8").read() for f in [page] + sorted(glob.glob(os.path.join(SITE, "build", "data-*.js"))))
    legs = [t[t.rfind('{"i":', 0, m.start()): m.start()] for m in re.finditer(r'"xr":1', t)]
    check(legs and all('"fd":{"m":' in l for l in legs) and "BetSweep prices it with the Leg Board's own formula" in t,
          f"the builder carries {len(legs)} extra legs, each with a FanDuel betslip link, and the line that says how they are priced")
else:
    print("(no built site: the builder page is not checked here)")
print(f"extra_rungs: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
