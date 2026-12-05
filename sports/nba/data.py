"""NBA data. History: sportsdataverse's public ESPN box-score releases (one CSV per season, refreshed daily).
Live (to be wired in a GitHub Action, same host the NFL feeds already use): ESPN scoreboard / summary / injuries."""
import os
import pandas as pd

RELEASE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"
SOURCES = {
    "player_box": RELEASE + "/espn_nba_player_boxscores/player_box_{season}.csv",     # season = year the season ends (2027 = 2026-27)
    "team_box": RELEASE + "/espn_nba_team_boxscores/team_box_{season}.csv",
    "schedule": RELEASE + "/espn_nba_schedules/nba_schedule_{season}.csv",
    "live_scoreboard": "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard",
    "live_summary": "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={event_id}",
    "live_injuries": "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries",
}
ODDS_API_SPORT = "basketball_nba"
ODDS_API_MARKETS = ["player_points", "player_rebounds", "player_assists", "player_threes", "player_points_rebounds_assists",
                    "player_points_alternate", "player_rebounds_alternate", "player_assists_alternate", "player_threes_alternate",
                    "player_points_rebounds_assists_alternate", "h2h", "spreads", "totals"]
EXHIBITION = {"STARS", "STRIPES", "WORLD", "EAST", "WEST", "USA"}
STATS = {"pts": "points", "reb": "rebounds", "ast": "assists", "fg3": "three_point_field_goals_made",
         "stl": "steals", "blk": "blocks", "tov": "turnovers"}
GROUP = {"G": "G", "PG": "G", "SG": "G", "F": "F", "SF": "F", "PF": "F", "C": "C"}


def data_dir():
    return os.environ.get("BS_SPORTS_DATA", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_data"))


def load(seasons, folder=None):
    """One row per player per game (played or listed as did-not-play), regular season only, in time order."""
    folder = folder or data_dir()
    d = pd.concat([pd.read_csv(os.path.join(folder, f"nba_player_box_{s}.csv"), low_memory=False) for s in seasons], ignore_index=True)
    d = d[(d["season_type"] == 2) & ~d["team_abbreviation"].isin(EXHIBITION) & ~d["opponent_team_abbreviation"].isin(EXHIBITION)].copy()
    d["date"] = pd.to_datetime(d["game_date"])
    dnp = d["did_not_play"].astype(str).str.lower().eq("true")
    d["min"] = pd.to_numeric(d["minutes"], errors="coerce").fillna(0.0)
    d["played"] = (~dnp) & (d["min"] > 0)
    for k, c in STATS.items():
        d[k] = pd.to_numeric(d[c], errors="coerce").fillna(0.0)
    d["fga"] = pd.to_numeric(d["field_goals_attempted"], errors="coerce").fillna(0.0)
    d["fta"] = pd.to_numeric(d["free_throws_attempted"], errors="coerce").fillna(0.0)
    d["grp"] = d["athlete_position_abbreviation"].map(GROUP).fillna("F")
    d["home"] = d["home_away"].astype(str).str.lower().eq("home")
    d["tg"] = d["game_id"].astype(str) + "|" + d["team_id"].astype(str)          # team-game key
    keep = ["season", "date", "game_id", "tg", "athlete_id", "athlete_display_name", "team_id", "team_abbreviation",
            "opponent_team_id", "opponent_team_abbreviation", "home", "grp", "starter", "played", "reason", "min",
            "team_score", "opponent_team_score", "fga", "fta"] + list(STATS)
    d = d[keep].rename(columns={"athlete_display_name": "player", "team_abbreviation": "team", "opponent_team_abbreviation": "opp",
                                "opponent_team_id": "opp_id"})
    return d.sort_values(["date", "game_id", "team_id", "athlete_id"], kind="stable").reset_index(drop=True)

# ---- 12/5: the history release can run days behind (on 12/5 it stopped at Dec 1 while the feed held ESPN's final box scores for Dec 3
# and 4), and every projection leans on the most recent games. The feeds-sports job keeps each finished game's box score for a day or
# two (nba/box-<id>.json); publish.recent_store() rolls them forward for three weeks (nba/recent_box.json on the job's branch), and
# add_recent() puts the games the history file does not hold yet into load()'s rows. Same source as the history (ESPN's box scores),
# same columns; a game is used only when it is final and both teams are known to the history file.
BOX_KEYS = ("MIN", "PTS", "FG", "3PT", "FT", "REB", "AST", "TO", "STL", "BLK")

def _f(x):
    try: return float(str(x).replace(",", ""))
    except Exception: return 0.0

def _ma(x):
    """'10-16' -> (10.0, 16.0)"""
    try:
        a, b = str(x).split("-", 1); return _f(a), _f(b)
    except Exception: return 0.0, 0.0

def recent_rows(store, hist):
    """load()-shaped rows for the store's final games that `hist` does not hold. store: {game_id: {"date", "done", "teams": [{"abbr",
    "score", "ha"}], "players": [{"id", "name", "team", "pos", "starter", "dnp", "reason", "s": {MIN, PTS, FG, 3PT, FT, REB, AST, TO, STL, BLK}}]}}"""
    if not store or hist is None or not len(hist): return hist.iloc[0:0].copy() if hist is not None else pd.DataFrame()
    have = set(hist["game_id"].astype("int64")); season = int(hist["season"].max())
    tid = dict(zip(hist.sort_values("date")["team"], hist.sort_values("date")["team_id"]))
    rows = []
    for gid, g in store.items():
        try: gi = int(gid)
        except Exception: continue
        if gi in have or not g.get("done") or not g.get("date"): continue
        teams = {t.get("abbr"): t for t in (g.get("teams") or []) if t.get("abbr")}
        if len(teams) != 2 or any(a not in tid for a in teams): continue
        day = pd.Timestamp(g["date"]).tz_convert("America/New_York").tz_localize(None).normalize()   # ESPN's time is UTC; the history's date is the US one
        for pl in g.get("players") or []:
            ab = pl.get("team")
            if ab not in teams: continue
            opp = next(a for a in teams if a != ab); s = pl.get("s") or {}; mn = _f(s.get("MIN")); dnp = bool(pl.get("dnp"))
            try: aid = int(pl.get("id"))
            except Exception: continue
            rows.append({"season": season, "date": day, "game_id": gi, "tg": f"{gi}|{tid[ab]}", "athlete_id": aid, "player": pl.get("name") or "",
                         "team_id": int(tid[ab]), "team": ab, "opp_id": int(tid[opp]), "opp": opp, "home": (teams[ab].get("ha") == "home"),
                         "grp": GROUP.get(str(pl.get("pos") or "").upper(), "F"), "starter": bool(pl.get("starter")), "played": (not dnp) and mn > 0,
                         "reason": str(pl.get("reason") or ""), "min": mn, "team_score": int(_f(teams[ab].get("score"))), "opponent_team_score": int(_f(teams[opp].get("score"))),
                         "fga": _ma(s.get("FG"))[1], "fta": _ma(s.get("FT"))[1], "pts": _f(s.get("PTS")), "reb": _f(s.get("REB")), "ast": _f(s.get("AST")),
                         "fg3": _ma(s.get("3PT"))[0], "stl": _f(s.get("STL")), "blk": _f(s.get("BLK")), "tov": _f(s.get("TO"))})
    if not rows: return hist.iloc[0:0].copy()
    r = pd.DataFrame(rows, columns=list(hist.columns))
    for c in hist.columns: r[c] = r[c].astype(hist[c].dtype)
    return r

def add_recent(hist, store):
    """(hist with the store's missing final games added, how many games were added)"""
    r = recent_rows(store, hist)
    if not len(r): return hist, 0
    d = pd.concat([hist, r], ignore_index=True)
    return d.sort_values(["date", "game_id", "team_id", "athlete_id"], kind="stable").reset_index(drop=True), int(r["game_id"].nunique())
