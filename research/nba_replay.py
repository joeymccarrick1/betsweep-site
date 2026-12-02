"""Roadmap item 4: is the NBA live-versus-backtest gap the pipeline or the nights?
The backtest's projection for the very player-games the live board locked and graded, beside the locked live number, the same
season average and what he did. If the two projections miss by the same amount, the live pipeline loses nothing and the gap is the
sample of nights; if the backtest's is clearly closer, the live board is missing something the backtest knows (that night's inactives).
BS_SPORTS_DATA=... python3 -m research.nba_replay FEED_DIR [FEED_DIR ...]      (each holding nba/graded-*.json)"""
import glob, json, sys, math
import numpy as np
from sports.nba import data as ND, model as NM, backtest as BT
live = {}
for d in sys.argv[1:]:
    for f in sorted(glob.glob(f"{d}/nba/graded-*.json")):
        G = json.load(open(f))
        for gid, g in (G.get("games") or {}).items():
            for r in g.get("rows") or []:
                if r.get("dnp") or not r.get("min") or r["min"][1] is None: continue
                live[(str(r["id"]), str(gid))] = dict(r, day=G.get("day"))
d = ND.load([2025, 2026, 2027]); p = NM.project(d, NM.PARAMS)
p = p[p["season"] == 2027].copy(); sid = lambda v: str(int(float(v))) if str(v).replace(".", "", 1).isdigit() else str(v)
p["k"] = [(sid(a_), sid(g_)) for a_, g_ in zip(p["athlete_id"], p["game_id"])]
bt = {k: r for k, r in zip(p["k"], p.to_dict("records"))}
both = [(live[k], bt[k]) for k in live if k in bt and bt[k].get("proj_pts") is not None and not (isinstance(bt[k]["proj_pts"], float) and math.isnan(bt[k]["proj_pts"]))]
days = sorted({a["day"] for a, _ in both})
print(f"live graded player-games: {len(live)}; also in the box history with a backtest projection: {len(both)}; nights {days}; history through {d['date'].max().date()}")
def mae(v): return sum(v) / len(v)
print("stat   live locked | backtest | season avg (live's) || lead over season avg: live, backtest || the two projections differ by")
for s in ("pts", "reb", "ast", "fg3"):
    R = [(a[s][0], b["proj_" + s], a[s][1], a[s][2]) for a, b in both if a.get(s) and a[s][0] is not None and a[s][1] is not None]
    lv, bk, av = mae([abs(x[0] - x[3]) for x in R]), mae([abs(x[1] - x[3]) for x in R]), mae([abs(x[2] - x[3]) for x in R])
    df = [abs(x[0] - x[3]) - abs(x[1] - x[3]) for x in R]; se = float(np.std(df, ddof=1) / math.sqrt(len(df)))
    print(f"{s:5s} {lv:6.3f} | {bk:6.3f} | {av:6.3f} || {100*(1-lv/av):+5.1f}%, {100*(1-bk/av):+5.1f}% || {mae([abs(x[0]-x[1]) for x in R]):.2f} on average; live minus backtest miss {lv-bk:+.3f} (se {se:.3f}) n={len(R)}")
M = [(a["min"][0], b["proj_min"], a["min"][1]) for a, b in both if a["min"][0] is not None]
print(f"minutes: live {mae([abs(x[0]-x[2]) for x in M]):.2f} | backtest {mae([abs(x[1]-x[2]) for x in M]):.2f} | the two differ by {mae([abs(x[0]-x[1]) for x in M]):.2f} on average; live bias {mae([x[0]-x[2] for x in M]):+.2f}, backtest bias {mae([x[1]-x[2] for x in M]):+.2f}")
# where the two disagree most on minutes: who was right
big = [(a, b) for a, b in both if a["min"][0] is not None and abs(a["min"][0] - b["proj_min"]) >= 4]
if big:
    print(f"where the two minute projections are 4+ apart ({len(big)} player-games, {100*len(big)/len(both):.0f}%): live minutes miss {mae([abs(a['min'][0]-a['min'][1]) for a,b in big]):.2f}, backtest {mae([abs(b['proj_min']-a['min'][1]) for a,b in big]):.2f}; points miss live {mae([abs(a['pts'][0]-a['pts'][2]) for a,b in big]):.2f}, backtest {mae([abs(b['proj_pts']-a['pts'][2]) for a,b in big]):.2f}")
    rest = [(a, b) for a, b in both if a["min"][0] is not None and abs(a["min"][0] - b["proj_min"]) < 4]
    print(f"everywhere else ({len(rest)}): points miss live {mae([abs(a['pts'][0]-a['pts'][2]) for a,b in rest]):.2f}, backtest {mae([abs(b['proj_pts']-a['pts'][2]) for a,b in rest]):.2f}, season avg {mae([abs(a['pts'][1]-a['pts'][2]) for a,b in rest]):.2f}")
# players the live board projected who did not play, and players who played without a live projection
