"""Known problem (12/2): the NBA cards rank matchups by five positions (PG, SG, SF, PF, C from ESPN's depth charts) while the projection's
matchup step adjusts by ESPN's three groups (G, F, C). Is a five-position step better? Same model, same weights; only the key of "what this
opponent allows" changes from the group to the slot. 2026-27 to date is the test (the weights were picked on 2025-26). Slots come from
today's depth charts (nba/depth.json), so a player is placed where he stands now - close enough for one season, and it is the only
history of slots there is. Players on no chart keep their group.

    BS_SPORTS_DATA=<folder with nba_player_box_2026.csv, nba_player_box_2027.csv> python3 research/nba_five_pos.py <depth.json>"""
import json, sys, warnings
import numpy as np
warnings.simplefilter("ignore")
sys.path.insert(0, "/home/claude/work/gp")
from sports.nba import data as ND, model as NM, backtest as BT, positions as POS
depth = json.load(open(sys.argv[1]))
d = ND.load([BT.TUNE, BT.HOLD])
d["aid"] = d["athlete_id"].map(lambda x: str(int(float(x))) if str(x) not in ("", "nan") else "")
last = d.groupby("aid", sort=False)["grp"].last()
ids = list(last.index)
slot = {}
for pid in ids:
    hits = [x for x in (POS._best(ch, pid, last[pid]) for t, ch in sorted((depth.get("teams") or {}).items())) if x]
    if hits: slot[pid] = min(hits)[1]
d5 = d.copy(); s5 = d5["aid"].map(slot)
print(f"players with a slot: {len(slot)} of {len(ids)}; 2026-27 minutes covered: {d5.loc[(d5.season == BT.HOLD) & s5.notna(), 'min'].sum() / d5.loc[d5.season == BT.HOLD, 'min'].sum() * 100:.1f}%")
d5["grp"] = s5.fillna(d5["grp"])
A = NM.project(d); Bp = NM.project(d5)
for name, p in (("three groups", A), ("five slots", Bp)):
    for s in (BT.TUNE, BT.HOLD):
        r = BT.score(p, s)
        print(f"  {name:12s} {s}: rows {r['rows']:5d}  MAE pts {r['pts']:.4f} reb {r['reb']:.4f} ast {r['ast']:.4f} fg3 {r['fg3']:.4f}")
