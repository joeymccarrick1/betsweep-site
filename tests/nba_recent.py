#!/usr/bin/env python3
"""tests/nba_recent.py - the NBA history file can run days behind (12/5: it stopped at Dec 1 while the feed held ESPN's final box scores
for Dec 3 and 4). sports.nba.publish.recent_store() keeps the feed's finished box scores for three weeks, and sports.nba.data.add_recent()
puts the games the history file does not hold yet into the model's rows; backfill() reads the games neither holds from ESPN's summary.
Needs pandas; no network (a fake get), no site."""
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

# ---- 12/5: backfill - played games in neither the history file nor the store, read from ESPN's summary (no network here: a fake get)
def summary(gid, date, done=True, players=True):
    labels = ["MIN", "PTS", "FG", "3PT", "FT", "REB", "AST", "TO", "STL", "BLK", "PF"]
    return {"header": {"id": str(gid), "competitions": [{"id": str(gid), "date": date, "status": {"type": {"state": "post" if done else "in", "completed": done, "detail": "Final" if done else "3rd Quarter"}},
                                                         "competitors": [{"homeAway": "home", "team": {"abbreviation": "AAA"}, "score": "121"}, {"homeAway": "away", "team": {"abbreviation": "BBB"}, "score": "117"}]}]},
            "boxscore": {"players": [{"team": {"abbreviation": "AAA"}, "statistics": [{"labels": labels, "athletes": [{"athlete": {"id": "10", "displayName": "Old Guard", "position": {"abbreviation": "G"}}, "starter": True, "didNotPlay": False, "stats": ["36", "27", "10-19", "3-7", "4-4", "5", "8", "2", "2", "1", "3"]}]}]},
                                     {"team": {"abbreviation": "BBB"}, "statistics": [{"labels": labels, "athletes": ([{"athlete": {"id": "20", "displayName": "Big Man", "position": {"abbreviation": "C"}}, "starter": True, "didNotPlay": False, "stats": ["31", "16", "7-11", "0-0", "2-4", "13", "2", "1", "0", "3", "4"]}] if players else [])}]}]}}
g7 = NP.box_from_summary(summary(7, "2026-12-03T01:00Z"))
check(g7 and g7["done"] and g7["date"] == "2026-12-03T01:00Z" and sorted((t["abbr"], t["score"], t["ha"]) for t in g7["teams"]) == [("AAA", "121", "home"), ("BBB", "117", "away")]
      and [(x["id"], x["team"], x["s"]["PTS"], x["s"]["3PT"]) for x in g7["players"]] == [("10", "AAA", "27", "3-7"), ("20", "BBB", "16", "0-0")] and "PF" not in g7["players"][0]["s"],
      "a summary reads as the feed's box score does: both teams with the score and side, each player's line in the store's keys")
check(NP.box_from_summary(summary(8, "2026-12-03T02:00Z", done=False)) is None and NP.box_from_summary({"header": {}}) is None and NP.box_from_summary(None) is None
      and NP.box_from_summary(summary(7, "2026-12-03T01:00Z", players=False)) is not None and NP.box_from_summary(dict(summary(7, "x"), boxscore={})) is None,
      "a game ESPN does not call final, an empty answer or one with no player lines is not kept")
d7, n7 = ND.add_recent(hist, {"7": g7})
r7 = d7[(d7["game_id"] == 7) & (d7["athlete_id"] == 10)]
check(n7 == 1 and len(r7) == 1 and r7.iloc[0]["pts"] == 27.0 and r7.iloc[0]["fga"] == 19.0 and str(r7.iloc[0]["date"].date()) == "2026-12-02", "a game read from a summary joins the model's rows like a feed box score (US date, made-attempted split)")
with tempfile.TemporaryDirectory() as tmp:
    folder, prev, out = (os.path.join(tmp, x) for x in ("data", "prev", "out"))
    for d in (folder, os.path.join(prev, "nba"), os.path.join(out, "nba")): os.makedirs(d, exist_ok=True)
    pd.DataFrame([{"game_id": 1, "date": "2026-11-30T00:30Z", "season_type": 2}, {"game_id": 2, "date": "2026-10-25T00:30Z", "season_type": 2},
                  {"game_id": 4, "date": "2026-12-02T00:30Z", "season_type": 2}, {"game_id": 7, "date": "2026-12-03T01:00Z", "season_type": 2},
                  {"game_id": 8, "date": "2026-12-03T02:00Z", "season_type": 2}, {"game_id": 9, "date": "2026-12-05T04:00Z", "season_type": 2},
                  {"game_id": 11, "date": "2026-12-03T03:00Z", "season_type": 1}]).to_csv(os.path.join(folder, "nba_schedule_2027.csv"), index=False)
    real_load = NP.ND.load; NP.ND.load = lambda seasons, folder=None: hist
    asked = []
    def fake(u):
        asked.append(u.rsplit("=", 1)[1])
        return summary(7, "2026-12-03T01:00Z") if u.endswith("=7") else summary(8, "2026-12-03T02:00Z", done=False)
    try:
        now = dt.datetime(2026, 12, 5, 6, 0, tzinfo=dt.timezone.utc)
        st0 = {"4": box(4, "2026-12-02T00:30Z")}
        st1, i1 = NP.backfill(st0, folder, out, prev, now=now, get=fake, budget=1)
        check(asked == ["8"] and i1 == {"missing": 2, "read": 1, "added": 0, "waiting": 2} and set(st1) == {"4"},
              f"newest first, within the run's budget: game 8 is asked first and is not final; game 1 (history), 4 (store), 9 (tipped under 4 hours ago), 2 (older than the store's window) and a preseason game are not asked ({asked}, {i1})")
        saved = json.load(open(os.path.join(out, "nba", "recent_box.json")))
        check(set(saved.get("tried") or {}) == {"8"} and set(saved["games"]) == {"4"}, "the store is written with the game that was not final, so it is not asked again at once")
        os.replace(os.path.join(out, "nba", "recent_box.json"), os.path.join(prev, "nba", "recent_box.json")); asked.clear()
        st2, i2 = NP.backfill(st1, folder, out, prev, now=now + dt.timedelta(hours=1), get=fake)
        check(asked == ["7"] and i2["added"] == 1 and set(st2) == {"4", "7"} and st2["7"]["via"] == "summary", f"the next run skips game 8 (asked an hour ago) and adds game 7 ({asked}, {i2})")
        os.replace(os.path.join(out, "nba", "recent_box.json"), os.path.join(prev, "nba", "recent_box.json")); asked.clear()
        st3, i3 = NP.backfill(st2, folder, out, prev, now=now + dt.timedelta(hours=7), get=fake)
        check(asked == ["9", "8"] and i3 == {"missing": 2, "read": 2, "added": 0, "waiting": 2},
              f"seven hours on, game 9 has tipped more than 4 hours ago and is asked, and game 8 is asked again after {NP.RETRY_H} hours; game 7 is in the store and is not ({asked}, {i3})")
        calls = []
        st4, i4 = NP.backfill(st2, folder, None, None, now=now + dt.timedelta(hours=7), get=lambda u: calls.append(u))
        check(i4["added"] == 0 and st4 == st2 and len(calls) == 2, f"ESPN not answering changes nothing, and the run stops asking after two summaries go unanswered ({len(calls)} asked)")
    finally:
        NP.ND.load = real_load
print(f"nba_recent: {ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
