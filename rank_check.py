#!/usr/bin/env python3
"""Defense rank check (12/5): the sheet's 'AUTO - Defensive Stat Matchup Ranks' (in/ranks.json) recomputed from the game log it reads
('AUTO - Player Game Log', in/gamelog.json), cell by cell.

Why: on 12/5 the owner saw "L3 #1" on every matchup. The tab's formulas read the game log only to row 3000. The log had reached row
4006, and row 3000 is mid-Week 9. The last-3 window (Weeks 10-12) found no games, so every team tied at #1. The season ranks had been
missing the newest weeks since Week 11, which no page could show. The ranges are open-ended now. This check makes the same mistake, or
any other drift between the tab and the log, show on /status/ the hour it happens.

The sheet's rule, as its formulas write it (season: weeks before the projection week; last 3: weeks W-3 to W-1):
  per game allowed = the stat summed over the game log rows with this opponent and position in the window / the number of distinct
                     weeks this opponent appears in the window (at least 1)
  rank             = 1 + the number of teams that allow more (1 = allows the most; ties share a rank)

    python3 rank_check.py [IN]      exit 0 = the tab matches the log; 1 = it does not (a soft step: noted on /status/, never holds a build)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ("QB Pass Yds", "QB Rush Yds", "RB Rush Yds", "RB Rec Yds", "WR Rec Yds", "TE Rec Yds", "QB Pass TD", "QB Rush TD", "RB Rush TD", "RB Rec TD",
        "WR Rec TD", "TE Rec TD", "RB Receptions", "WR Receptions", "TE Receptions")
POS = ("QB", "QB", "RB", "RB", "WR", "TE", "QB", "QB", "RB", "RB", "WR", "TE", "RB", "WR", "TE")
STAT = "HLLPPPIMMQQQOOO"            # the game log's column for each: H pass yds, I pass TD, L rush yds, M rush TD, O receptions, P rec yds, Q rec TD
TOLERANCE = 0.02                    # cells allowed to differ before the check fails (a log row edited between the two pulls)


def degenerate(block):
    """True when a block of ranks cannot be a real ranking: two or fewer different ranks over every team and column (12/5: the last-3 block
    read an empty window and every team tied at #1). The pages then show no last-3 rank rather than a wrong one (build_boards, build_builder,
    flags)."""
    xs = [x for row in (block or {}).values() for x in (row or []) if isinstance(x, (int, float))]
    return bool(xs) and len(set(xs)) <= 2


def vals(path):
    d = json.load(open(path, encoding="utf-8"))
    return d.get("values") if isinstance(d, dict) else d


def num(x):
    try: return float(str(x).replace(",", ""))
    except Exception: return 0.0


def sheet_blocks(rows):
    """({team: [15 ranks]} season, {team: [15 ranks]} last 3) as the tab has them"""
    season, last3, cur = {}, {}, None
    for r in rows:
        if not r: continue
        if str(r[0]).startswith("LAST 3"): cur = last3; continue
        if r[0] in ("Defense", ""): cur = season if cur is None else cur; continue
        blk = season if cur is None else cur
        try: blk[r[0]] = [int(float(x)) if str(x).strip() != "" else None for x in (list(r[1:16]) + [""] * 15)[:15]]
        except Exception: continue
    return season, last3


def ranks(log, teams, lo, hi):
    """{team: [15 ranks]} for weeks lo <= week < hi, by the sheet's rule"""
    col = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQ")}
    weeks, sums = {t: set() for t in teams}, {(t, k): 0.0 for t in teams for k in range(15)}
    for r in log:
        r = list(r) + [""] * (17 - len(r))
        t = r[4]
        if t not in weeks: continue
        w = num(r[0])
        if not (lo <= w < hi): continue
        weeks[t].add(w)
        for k in range(15):
            if r[3] == POS[k]: sums[(t, k)] += num(r[col[STAT[k]]])
    out = {t: [None] * 15 for t in teams}
    for k in range(15):
        per = {t: sums[(t, k)] / max(1, len(weeks[t])) for t in teams}
        for t in teams:
            out[t][k] = 1 + sum(1 for u in teams if per[u] > per[t] + 1e-9)
    return out


def check(folder):
    R, G, S = (vals(os.path.join(folder, f)) for f in ("ranks.json", "gamelog.json", "settings.json"))
    W = next(int(num(r[1])) for r in S if r and str(r[0]).strip() == "Projection Week")
    season, last3 = sheet_blocks(R)
    teams = list(season)
    want_s, want_3 = ranks(G[1:], teams, -99, W), ranks(G[1:], teams, W - 3, W)
    n = len(teams) * 15
    bad_s = sum(1 for t in teams for k in range(15) if season[t][k] != want_s[t][k])
    bad_3 = sum(1 for t in teams for k in range(15) if (last3.get(t) or [None] * 15)[k] != want_3[t][k])
    distinct3 = len({x for t in last3 for x in last3[t] if x is not None})
    rows_needed = max((i for i, r in enumerate(G) if r and num(r[0]) < W), default=0) + 1
    ok = len(teams) == 32 and bad_s <= TOLERANCE * n and bad_3 <= TOLERANCE * n and distinct3 > 2
    return ok, {"week": W, "teams": len(teams), "season_off": bad_s, "last3_off": bad_3, "cells": n, "last3_distinct": distinct3, "log_rows": len(G), "log_row_last_needed": rows_needed}


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "in")
    try:
        ok, s = check(folder)
    except Exception as e:
        print(f"defense ranks check: could not run ({type(e).__name__}: {e})"); sys.exit(1)
    line = (f"defense ranks check (Week {s['week']}): season {s['cells'] - s['season_off']} of {s['cells']} ranks match the game log, last 3 weeks "
            f"{s['cells'] - s['last3_off']} of {s['cells']} ({s['last3_distinct']} different ranks); the log has {s['log_rows']} rows, the last one the ranks need is row {s['log_row_last_needed']}")
    if ok:
        print(line)
    else:
        print("FAIL " + line + ". The sheet tab 'AUTO - Defensive Stat Matchup Ranks' is not reading the whole game log: check its ranges (12/5 they ended at row 3000).")
        sys.exit(1)


if __name__ == "__main__":
    main()
