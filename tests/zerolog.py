"""zerostat.fill_gamelog (12/3, owner: "Can we look at snap % to determine whether they played or not"): a game a player was on the
field for (offensive snaps in nflverse's snap counts) with no row in the sheet's game log gets a zero line in the build's copy.
Made-up files in a scratch folder: who gets a line, who does not, what the line says, that a second run adds nothing; then the real
copy when it is in reach.   python3 tests/zerolog.py"""
import csv, json, os, sys, tempfile, shutil
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import zerostat as Z
ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
H = ['Week', 'Player', 'Team', 'Pos', 'Opponent', 'Pass Att', 'Completions', 'Pass Yds', 'Pass TD', 'INT', 'Rush Att', 'Rush Yds', 'Rush TD', 'Targets', 'Receptions', 'Rec Yds', 'Rec TD', 'Pass 2PT', 'Rush 2PT', 'Rec 2PT', 'Fantasy Pts', 'Scoring Opp Score', 'Source/Notes', 'Longest Rec']
def row(w, p, t, pos, o, rec): r = [str(w), p, t, pos, o] + ["0"] * 18 + ["3"]; r[H.index("Receptions")] = str(rec); r[H.index("Source/Notes")] = "nflverse 2026 weekly"; return r
d = tempfile.mkdtemp()
json.dump({"values": [H, row(1, "Darnell Washington", "PIT", "TE", "ATL", 2), row(2, "Darnell Washington", "PIT", "TE", "SEA", 1), row(3, "Amon-Ra St. Brown", "DET", "WR", "CHI", 9)]}, open(os.path.join(d, "gamelog.json"), "w"))
with open(os.path.join(d, "snap_counts_2026.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["game_id", "season", "game_type", "week", "player", "position", "team", "opponent", "offense_snaps", "offense_pct"])
    for r in (["x", 2026, "REG", 3, "Darnell Washington", "TE", "PIT", "NE", 31, 0.52],     # played, no stat row -> a zero line
              ["x", 2026, "REG", 2, "Darnell Washington", "TE", "PIT", "SEA", 40, 0.6],     # has his row already
              ["x", 2026, "REG", 3, "Blocking Fullback", "FB", "PIT", "NE", 12, 0.2],       # never in the log: left out
              ["x", 2026, "REG", 4, "Darnell Washington", "TE", "PIT", "BAL", 20, 0.3],     # a week the log has not loaded
              ["x", 2026, "REG", 3, "Amon-Ra St. Brown Jr.", "WR", "DET", "CHI", 50, 0.8],  # his row is there (the name's suffix aside)
              ["x", 2026, "REG", 1, "Amon-Ra St. Brown", "WR", "DET", "GB", 0, 0.0],        # no offensive snaps: did not play
              ["x", 2026, "POST", 2, "Amon-Ra St. Brown", "WR", "DET", "GB", 40, 0.7]):     # not the regular season
        w.writerow(r)
add = Z.fill_gamelog(d); v = json.load(open(os.path.join(d, "gamelog.json")))["values"]
check(len(add) == 1 and add[0][:5] == ["3", "Darnell Washington", "PIT", "TE", "NE"], f"one zero line: the tight end's Week 3 game he played 52% of the snaps in ({[r[:5] for r in add]})")
r = add[0]
check(all(r[H.index(c)] == "0" for c in ("Targets", "Receptions", "Rec Yds", "Rush Yds", "Pass Yds", "Longest Rec", "Fantasy Pts")) and r[H.index("Source/Notes")] == "PLAYED, NO STATS: nflverse snap counts (31 offensive snaps, 52%)",
      f"every stat on it is 0 and its note says where it came from, with the snap share ({r[H.index('Source/Notes')]})")
check(len(v) == 5, "a player never in the log, a week the log has not loaded, a game already in it, no snaps and the playoffs add nothing")
check(Z.fill_gamelog(d) == [] and len(json.load(open(os.path.join(d, "gamelog.json")))["values"]) == 5, "a second run adds nothing")
shutil.rmtree(d)
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
