#!/usr/bin/env python3
"""tests/nba_recent.py - the NBA history file can run days behind (12/5: it stopped at Dec 1 while the feed held ESPN's final box scores
for Dec 3 and 4). sports.nba.publish.recent_store() keeps the feed's finished box scores for three weeks, and sports.nba.data.add_recent()
puts the games the history file does not hold yet into the model's rows. Needs pandas; no network, no site."""
import json, os, sys, tempfile, datetime as dt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
try:
    import pandas as pd
    from sports.nba import data as ND, publish as NP
except Exception as e:
    print(f"SKIP nba_recent: {type(e).__name__}: {e}"); sys.exit(0)
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)

hist = pd.DataFrame([{"season": 2027, "date": pd.Timestamp("2026-11-30"), "game_id": 1, "tg": "1|1", "athlete_id": 10, "player": "Old Guard", "team_id": 1,
                      "team": "AAA", "opp_id": 2, "opp": "BBB", "home": True, "grp": "G", "starter": True, "played": True, "reason": "", "min": 30.0,
                      "team_score": 100, "opponent_team_score": 98, "fga": 12.0, "fta": 4.0, "pts": 20.0, "reb": 3.0, "ast": 5.0, "fg3": 2.0, "stl": 1.0, "blk": 0.0, "tov": 2.0},
                     {"season": 2027, "date": pd.Timestamp("2026-11-30"), "game_id": 1, "tg": "1|2", "athlete_id": 20, "player": "Big Man", "team_id": 2,
                      "team": "BBB", "opp_id": 1, "opp": "AAA", "home": False, "grp": "C", "starter": True, "played": True, "reason": "", "min": 28.0,
                      "team_score": 98, "opponent_team_score": 100, "fga": 9.0, "fta": 2.0, "pts": 14.0, "reb": 11.0, "ast": 1.0, "fg3": 0.0, "stl": 0.0, "blk": 2.0, "tov": 1.0}])
def box(gid, date, done=True, pts="18"):
    return {"id": str(gid), "date": date, "state": "post" if done else "in", "done": done, "detail": "Final",
            "teams": [{"abbr": "AAA", "score": "110", "ha": "home"}, {"abbr": "BBB", "score": "104", "ha": "away"}],
            "players": [{"team": "AAA", "id": "10", "name": "Old Guard", "pos": "G", "starter": True, "dnp": False, "reason": "",
                         "s": {"MIN": "33", "PTS": pts, "FG": "7-15", "3PT": "2-6", "FT": "2-2", "REB": "4", "AST": "6", "TO": "3", "STL": "1", "BLK": "0"}},
                        {"team": "BBB", "id": "20", "name": "Big Man", "pos": "C", "starter": True, "dnp": True, "reason": "REST", "s": {}}]}
with tempfile.TemporaryDirectory() as tmp:
    feeds, prev, out = (os.path.join(tmp, x) for x in ("feeds", "prev", "out"))
    for d in (feeds, prev, out): os.makedirs(os.path.join(d, "nba"))
    now = dt.datetime(2026, 12, 5, 6, 0, tzinfo=dt.timezone.utc)
    json.dump(box(5, "2026-12-04T00:30Z"), open(os.path.join(feeds, "nba", "box-5.json"), "w"))
    json.dump(box(6, "2026-12-05T01:00Z", done=False), open(os.path.join(feeds, "nba", "box-6.json"), "w"))
    json.dump(box(1, "2026-11-30T00:30Z"), open(os.path.join(feeds, "nba", "box-1.json"), "w"))
    json.dump({"games": {"4": dict(box(4, "2026-12-02T00:30Z"), done=True), "3": dict(box(3, "2026-11-01T00:30Z"), done=True)}}, open(os.path.join(prev, "nba", "recent_box.json"), "w"))
    st = NP.recent_store(feeds, prev, out, now=now)
    check(set(st) == {"1", "4", "5"}, f"the store: the feed's final games plus the last run's, a live game and one older than three weeks left out ({sorted(st)})")
    check(os.path.exists(os.path.join(out, "nba", "recent_box.json")), "it is written for the next run")
    d, n = ND.add_recent(hist, st)
    check(n == 2 and sorted(d["game_id"].unique().tolist()) == [1, 4, 5], f"two games added; the one the history holds is not added twice ({n})")
    r = d[d["game_id"] == 5]
    g = r[r["athlete_id"] == 10].iloc[0]; b = r[r["athlete_id"] == 20].iloc[0]
    check(str(g["date"].date()) == "2026-12-03", f"an evening tip in UTC lands on its US date ({g['date'].date()})")
    check((g["min"], g["pts"], g["fga"], g["fg3"], g["fta"], g["tov"]) == (33.0, 18.0, 15.0, 2.0, 2.0, 3.0), "the box score's numbers land in the model's columns (FG / 3PT / FT made-attempted split)")
    check(g["home"] and g["team_id"] == 1 and g["opp_id"] == 2 and g["tg"] == "5|1", "team ids come from the history file")
    check((not b["played"]) and b["min"] == 0.0, "a did-not-play row is kept as not played")
    check(all(d[c].dtype == hist[c].dtype for c in hist.columns), "the added rows have the history's column types")
    check(ND.add_recent(hist, {})[1] == 0, "an empty store changes nothing")
print(f"nba_recent: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
