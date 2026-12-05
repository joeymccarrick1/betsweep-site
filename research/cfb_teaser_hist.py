"""Rebuild sports/cfb/teaser_hist.json (the college teaser finder's history, 12/5).

  python3 research/cfb_teaser_hist.py 2023 2024 2025      (about 1.5 GB streamed; keeps only one line per game)

Lines: sportsdataverse cfbfastR play-by-play (spread = the home side's, negative = home favored; over_under; mostly DraftKings).
Finals: sportsdataverse ESPN schedules. Both sides of every game are teased 6, 6.5 and 7 points and tallied by the kind of move
(build_sport_pages.cfb_tease_kind), totals over and under; [won, lost, pushed]."""
import json, os, subprocess, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
from build_sport_pages import cfb_tease_kind, CFB_TEASE
REL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"

def lines(y):
    p = subprocess.Popen(["curl", "-sSLf", "--max-time", "1800", f"{REL}/cfbfastR_cfb_pbp/play_by_play_{y}.csv"], stdout=subprocess.PIPE)
    seen = {}
    for ch in pd.read_csv(p.stdout, usecols=["game_id", "spread", "over_under"], chunksize=200000, low_memory=False):
        for r in ch.dropna(subset=["spread"]).drop_duplicates("game_id").itertuples(index=False):
            seen.setdefault(r.game_id, r)
    return pd.DataFrame(list(seen.values()))

def main(years):
    out = {str(p): {k: [0, 0, 0] for k in ("k2", "k1", "z", "k0", "big", "tot")} for p in CFB_TEASE}; n = 0
    for y in years:
        S = pd.read_csv(f"{REL}/espn_cfb_schedules/cfb_schedule_{y}.csv", usecols=["game_id", "home_score", "away_score"])
        x = lines(y).merge(S, on="game_id").dropna(subset=["spread", "home_score", "away_score"]); n += len(x)
        for r in x.itertuples():
            m, sp = r.home_score - r.away_score, float(r.spread)
            for p in CFB_TEASE:
                for sgn in (1, -1):
                    line = sp * sgn; res = m * sgn + line + p
                    out[str(p)][cfb_tease_kind(line, line + p)][0 if res > 0 else 1 if res < 0 else 2] += 1
                if pd.notna(r.over_under):
                    t, tl = r.home_score + r.away_score, float(r.over_under)
                    for v in (t - (tl - p), (tl + p) - t): out[str(p)]["tot"][0 if v > 0 else 1 if v < 0 else 2] += 1
    json.dump({"seasons": [int(y) for y in years], "games": n, "source": "sportsdataverse cfbfastR play-by-play (the book's spread and total, mostly DraftKings) + sportsdataverse ESPN schedules (finals)", "rec": out},
              open(os.path.join(HERE, "..", "sports", "cfb", "teaser_hist.json"), "w"))
    print(f"{n} games")

if __name__ == "__main__": main(sys.argv[1:] or ["2023", "2024", "2025"])
