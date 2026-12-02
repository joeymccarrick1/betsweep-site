"""The Premier League board for the /epl/ preview: the coming matches as the feeds-sports job writes them (epl/board.json).

Owner 11/22 3:27 PM: "Let's start adding nba, college football, and epl. I want each sport to basically look exactly like everything
we've built for NFL."; 9:32 PM, with the NBA boards, grader and Stock Market up: "Get to what's next".

What goes in, and from where:
  matches, goals, expected goals, shots, every player's minutes and shots   the public FPL-Elo-Insights data set (sports/epl/data.py), cloned here
  kickoff times, venues, scores, the posted line, confirmed line-ups         ESPN, from this job's own mirror (epl/scoreboard.json, epl/lineups.json)
  who is injured, suspended or doubtful                                       the official Fantasy Premier League list, same mirror (epl/fpl.json)
The data set is a community one, so every fixture is checked against ESPN before it is written: a match ESPN does not list for those
two clubs within a day and a half is left off the board and named in "checks"; ESPN's kickoff time is the one shown.

The model is the 11/15 groundwork (sports/epl/model.py), unchanged:
  teams    an attack and a defence factor for every club, fitted on a blend of expected goals and real goals with older matches counting
           less -> each side's goal rate for this match -> every score's chance -> home / draw / away, totals, both teams to score
  players  minutes when he starts x his per-90 rates (this season, pulled toward last season's) x what this opponent allows and where the
           match is -> chance to score, chance of an assist, shots, shots on target. EVERY PLAYER NUMBER IS "IF HE STARTS": the model does
           not pick line-ups. When ESPN posts the confirmed eleven (about an hour before kickoff) each player is marked in it or not.

A PREVIEW's numbers: no bookmaker price is read or compared (ESPN's posted line is carried as posted, with the book named).

After the board, every run: the grading (sports/epl/grade.py) - each match locked at kickoff from the last board built before it,
graded against ESPN's final score, and its players against the data set when that has the match. "base" on the board is the same
model given two average sides: what the grading calls "every match alike".

    python3 -m sports.epl.publish --feeds DIR --out DIR [--data DIR] [--now ISO] [--prev DIR] [--site DIR] [--always] [--no-grade]
"""
import argparse, datetime as dt, json, math, os, re, subprocess, unicodedata
import numpy as np
import pandas as pd
from . import data as ED, model as EM, grade as G
from ..core import ratings as R, dist as D
from ..soccer import roles as RL
from .. import places as PLC

FORMAT = 1
REPO = ED.REPO
AHEAD_DAYS = 8                     # matches kicking off within this many days are on the board
ESPN_ABBR = {"MUN": "MAN", "MCI": "MNC"}       # Fantasy Premier League short name -> ESPN's, where they differ
POS = {"Goalkeeper": "GK", "Defender": "DEF", "Midfielder": "MID", "Forward": "FWD", "GK": "GK", "DEF": "DEF", "MID": "MID", "FWD": "FWD", "GKP": "GK"}
FPL_POS = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD"}
STATUS = {"i": "Out", "s": "Suspended", "u": "Out", "n": "Out"}        # 'd' (doubtful) is read with its chance of playing


def fetch(folder):
    """the data set, cloned shallow beside the other sports' files; an existing copy is brought up to date (best effort: a copy that cannot be updated is used as it is)"""
    dest = os.path.join(folder, "fplei")
    if not os.path.isdir(os.path.join(dest, ".git")):
        os.makedirs(folder, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", REPO, dest], check=True, timeout=240)
    else:
        if subprocess.run(["git", "-C", dest, "fetch", "-q", "--depth", "1", "origin"], timeout=240).returncode == 0:
            subprocess.run(["git", "-C", dest, "reset", "-q", "--hard", "FETCH_HEAD"], timeout=120)
    r = subprocess.run(["git", "-C", dest, "log", "-1", "--format=%H %cI"], capture_output=True, text=True)
    sha, _, when = (r.stdout.strip() + " ").partition(" ")
    return {"sha": sha[:10], "when": when.strip()}


def plain(s):
    """a name for matching: no accents, no punctuation, lower case (11/23: sports/soccer/roles.py fold(), which also reads the letters
    plain Unicode folding leaves alone - 'Groß' is 'gross', 'Kadıoğlu' is 'kadioglu')"""
    return RL.fold(s)


def grid(m, tg, stat, asof):
    """today's attack / defence grid for one stat, fitted exactly as model.ratings_table fits goals"""
    P = EM.PARAMS
    idx = EM.team_index(m)
    season = int(tg["season"].max())
    y = (P["xg_blend"] * tg["xg"] + (1 - P["xg_blend"]) * tg["goals"]) if stat == "goals" else tg[stat].astype(float)
    po, pd_ = np.ones(len(idx)), np.ones(len(idx))
    prom = EM.promoted_sets(m)
    o0, d0 = EM.promoted_prior(tg, idx, prom, season, y)
    for c in prom.get(season, ()):
        if c in idx:
            po[idx[c]], pd_[idx[c]] = o0, d0
    past = ((tg["date"] < asof) & y.notna()).values
    w = R.decay_weights((asof - tg["date"][past]).dt.days.values, P["half_life"])
    g = R.fit_grid(tg["team"].map(idx).values[past], tg["opp"].map(idx).values[past], y.values[past], len(idx), home=tg["home"].values[past], w=w,
                   k_games=P["k_games"], prior_o=po, prior_d=pd_)
    return g, idx


def ranks(values, low_is_best=False):
    """{key: rank} with 1 the highest value (or the lowest when low_is_best)"""
    order = sorted(values, key=lambda k: values[k] if low_is_best else -values[k])
    return {k: i + 1 for i, k in enumerate(order)}


def ct(ts):
    try:
        from zoneinfo import ZoneInfo
        z = ZoneInfo("America/Chicago")
    except Exception:
        z = dt.timezone(dt.timedelta(hours=-6))
    d = ts.astimezone(z)
    return f"{d.strftime('%a')} {d.month}/{d.day} {d.strftime('%I:%M %p').lstrip('0')}"


def when(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def load_feed(feeds, name):
    try:
        return json.load(open(os.path.join(feeds, "epl", name), encoding="utf-8"))
    except Exception:
        return None


def pois_at_least(k, mean):
    """chance of k or more from a Poisson count"""
    if mean <= 0:
        return 0.0
    return float(1.0 - sum(math.exp(-mean) * mean ** i / math.factorial(i) for i in range(k)))


def actuals_for(m, pm, want):
    """What the data set has for these matches, for the grading: the final score and every player who played -
    {match id: {"final": {"home", "away"}, "players": {player code: {min, started, g, a, sh, sot}}}}.
    A match the data set has not finished, or one with fewer than 20 starters on file so far, is left out: its turn comes on a later run."""
    out = {}
    ids = m["match_id"].astype(str); pids = pm["match_id"].astype(str)
    for mid in want or ():
        row = m[ids == str(mid)]
        if row.empty or not bool(row.iloc[0]["finished"]):
            continue
        ps = pm[pids == str(mid)]
        if int(ps["started"].astype(bool).sum()) < 20:
            continue
        r = row.iloc[0]
        fin = {"home": int(r["home_score"]), "away": int(r["away_score"])} if pd.notna(r["home_score"]) and pd.notna(r["away_score"]) else None
        out[str(mid)] = {"final": fin, "players": {str(int(x["player_code"])): {"min": int(x["min"]), "started": bool(x["started"]), "g": int(x["goals"]), "a": int(x["assists"]),
                                                                              "sh": int(x["shots"]), "sot": int(x["sot"])} for _, x in ps.iterrows()}}
    return out


def build(folder, feeds=None, now=None, extras=None):
    """extras: a dict the caller hands in to get more than the board back. With extras["want"] (match ids), extras["actuals"] is filled
    with what the data set holds for them (actuals_for) - the frames are loaded here anyway."""
    now = now or dt.datetime.now(dt.timezone.utc)
    nown = pd.Timestamp(now).tz_convert(None)
    m = ED.load_matches(folder)
    names = ED.load_teams(folder)
    tg = ED.team_games(m)
    pm = ED.load_player_matches(m, folder)
    if extras is not None and extras.get("want"):
        extras["actuals"] = actuals_for(m, pm, extras["want"])
    season = int(m["season"].max())
    short = lambda code: names.get(int(code), {}).get("short", str(code))
    checks = []

    # ---- the mirror: ESPN's fixtures and line-ups, the Fantasy Premier League list
    sb = load_feed(feeds, "scoreboard.json") if feeds else None
    lu = load_feed(feeds, "lineups.json") if feeds else None
    fpl = load_feed(feeds, "fpl.json") if feeds else None
    events = (sb or {}).get("events") or []
    if not events: checks.append("ESPN's fixture list was not in reach: kickoff times are the data set's and no match could be confirmed")
    if not fpl: checks.append("the Fantasy Premier League list was not in reach: nobody is marked injured, suspended or doubtful")
    ev_by = {}
    for e in events:
        ab = {t.get("ha"): t for t in e.get("teams") or []}
        if "home" in ab and "away" in ab:
            ev_by.setdefault((ab["home"]["abbr"], ab["away"]["abbr"]), []).append(e)
    lineups = {str(x.get("id")): x for x in (lu or {}).get("matches") or []}
    # ---- where each player lines up (owner 11/23 7:37 AM: "more specific with positions"). The data set and the fantasy list know four
    # groups, so the job also keeps the season as ESPN has it (epl/season.json) for ONE thing: the formation place of every starter.
    # role_by[ESPN club][folded ESPN name] = his roles in his starts, oldest first. For the page alone; no number here depends on it.
    es = load_feed(feeds, "season.json") if feeds else None
    role_by = {}
    if es and isinstance(es.get("matches"), dict):
        st_roles, who = RL.starts(es["matches"]); club_abbr = {str(t.get("id")): t.get("abbr") for t in es.get("teams") or []}
        for pid, rr in st_roles.items():
            nm, tid = who[pid]
            role_by.setdefault(club_abbr.get(str(tid)), {})[RL.fold(nm)] = rr
    if not role_by: checks.append("ESPN's season file was not in reach: players are shown by position group, not by their specific position")

    # ---- which matches: not finished in the data set, kicking off from three hours ago to AHEAD_DAYS ahead
    cur = m[m["season"] == season]
    up = cur[(~cur["finished"]) & cur["date"].notna() & (cur["date"] >= nown - pd.Timedelta(hours=3)) & (cur["date"] <= nown + pd.Timedelta(days=AHEAD_DAYS))]
    if up.empty:                                          # an international break: the next round, whenever it is
        nxt = cur[(~cur["finished"]) & cur["date"].notna() & (cur["date"] >= nown - pd.Timedelta(hours=3))]
        if not nxt.empty:
            d0 = nxt["date"].min(); up = nxt[nxt["date"] <= d0 + pd.Timedelta(days=4)]
    gg, idx = grid(m, tg, "goals", nown)
    gs, _ = grid(m, tg, "shots", nown)
    clubs = sorted(set(cur["home_team"].dropna().astype(int)))
    att = {c: float(gg["L"] * gg["O"][idx[c]]) for c in clubs}; dfn = {c: float(gg["L"] * gg["D"][idx[c]]) for c in clubs}
    sf = {c: float(gs["L"] * gs["O"][idx[c]]) for c in clubs}; sa = {c: float(gs["L"] * gs["D"][idx[c]]) for c in clubs}
    r_att, r_def, r_sf, r_sa = ranks(att), ranks(dfn, True), ranks(sf), ranks(sa, True)

    matches, wf_g, wf_s, teams_on = [], [], [], {}
    for _, r in up.sort_values(["date", "match_id"]).iterrows():
        hc, ac = int(r["home_team"]), int(r["away_team"])
        hs, as_ = short(hc), short(ac)
        he, ae = ESPN_ABBR.get(hs, hs), ESPN_ABBR.get(as_, as_)
        ko = r["date"].tz_localize("UTC").to_pydatetime()
        e = None
        if events:
            cand = [x for x in ev_by.get((he, ae), []) if when(x.get("date")) and abs((when(x["date"]) - ko).total_seconds()) <= 36 * 3600]
            e = min(cand, key=lambda x: abs((when(x["date"]) - ko).total_seconds())) if cand else None
            if e is None:
                checks.append(f"{hs} v {as_} ({ko.strftime('%m/%d')}) is in the data set but ESPN lists no such match within a day and a half: left off the board")
                continue
            if str(e.get("detail", "")).lower().startswith(("postponed", "canceled", "cancelled", "abandoned")):
                checks.append(f"{hs} v {as_}: ESPN says {e.get('detail')}: left off the board")
                continue
            ek = when(e["date"])
            if abs((ek - ko).total_seconds()) > 3600:
                checks.append(f"{hs} v {as_}: the data set has kickoff {ko.strftime('%m/%d %H:%M')} UTC, ESPN {ek.strftime('%m/%d %H:%M')} UTC - ESPN's is shown")
            ko = ek
        h, a = idx[hc], idx[ac]
        lh, la = float(R.expect(gg, h, a, 1)), float(R.expect(gg, a, h, -1))
        mk = D.soccer_markets(lh, la, EM.PARAMS["rho"])
        sm = D.scoreline_matrix(lh, la, EM.PARAMS["rho"])
        top = sorted(((float(sm[i, j]), f"{i}-{j}") for i in range(6) for j in range(6)), reverse=True)[:5]
        et = {t.get("ha"): t for t in (e or {}).get("teams") or []}
        L = lineups.get(str((e or {}).get("id")))
        posted = bool(L and L.get("posted"))
        mid = str(r["match_id"])
        matches.append({"id": mid, "espn": str(e["id"]) if e else None, "key": f"{hs}-{as_}", "gw": int(r["gameweek"]) if pd.notna(r["gameweek"]) else None,
                        "ko": ko.strftime("%Y-%m-%dT%H:%MZ"), "koct": ct(ko), "home": hs, "away": as_, "venue": (e or {}).get("venue"),
                        "state": (e or {}).get("state") or "pre", "detail": (e or {}).get("detail"), "score": ({"home": et["home"].get("score"), "away": et["away"].get("score")} if e and (e.get("state") in ("in", "post")) else None),
                        "line": (e or {}).get("odds"), "xg": {"home": round(lh, 2), "away": round(la, 2)}, "p": {k: round(float(v), 4) for k, v in mk.items()},
                        "scores": [[s, round(p, 4)] for p, s in top], "shots": {"home": round(float(R.expect(gs, h, a, 1)), 1), "away": round(float(R.expect(gs, a, h, -1)), 1)},
                        "lineups": posted})
        row = {"match_id": r["match_id"], "home_team": hc, "away_team": ac, "H": gg["H"], "d_home": gg["D"][h], "d_away": gg["D"][a]}
        wf_g.append(row); wf_s.append(dict(row, H=gs["H"], d_home=gs["D"][h], d_away=gs["D"][a]))
        for code, sh_, opp, home, tt in ((hc, hs, as_, True, et.get("home")), (ac, as_, hs, False, et.get("away"))):
            teams_on.setdefault(code, {"abbr": sh_, "espn": ESPN_ABBR.get(sh_, sh_), "name": names.get(code, {}).get("name", sh_), "color": (tt or {}).get("color"), "alt": (tt or {}).get("alt"),
                                       "record": (tt or {}).get("record"), "form": (tt or {}).get("form"), "matches": []})["matches"].append(mid)

    # ---- availability: the Fantasy Premier League list, by the player code that stays the same from season to season
    fp = {int(x["code"]): x for x in (fpl or {}).get("players") or [] if x.get("code") is not None}

    def status(code):
        x = fp.get(int(code))
        if not x: return None
        s, nx = x.get("status"), x.get("next")
        if s in STATUS: return {"tag": STATUS[s], "why": x.get("news") or ""}
        if s == "d":
            if nx is not None and nx <= 25: return {"tag": "Out", "why": x.get("news") or ""}
            return {"tag": f"{nx}%" if nx is not None else "Doubt", "why": x.get("news") or ""}
        return None

    # ---- players: everyone with a part in his club's last five matches, projected for each coming match AS IF HE STARTS
    cs = pm[pm["season"] == season]
    last5 = {c: list(tg[(tg["season"] == season) & (tg["team"] == c)].sort_values("date")["match_id"].tail(5)) for c in teams_on}
    club_now = cs.sort_values("date").groupby("player_code")["team"].last()
    if fp:                                                # the official list knows a transfer before the match files do
        code_of = {t["short"]: int(t["code"]) for t in (fpl or {}).get("teams") or []}
        for pc, x in fp.items():
            if pc in club_now.index and x.get("team") in code_of:
                club_now.loc[pc] = code_of[x["team"]]
    synth, meta = [], {}
    for code, T in teams_on.items():
        mine = cs[(cs["team"] == code) & cs["player_code"].map(lambda pc: club_now.get(pc) == code)]
        l5 = mine[mine["match_id"].isin(last5[code])]
        role = l5.groupby("player_code").agg(apps5=("min", "size"), starts5=("started", "sum"), min5=("min", "sum"))
        tot = mine.groupby("player_code").agg(apps=("min", "size"), starts=("started", "sum"), mins=("min", "sum"), goals=("goals", "sum"), assists=("assists", "sum"), shots=("shots", "sum"), sot=("sot", "sum"), xg=("xg", "sum"))
        for pc, rr in role.iterrows():
            if rr["starts5"] < 1 and rr["min5"] < 45:
                continue
            base = mine[mine["player_code"] == pc].iloc[-1]
            t = tot.loc[pc]
            rec = [[f"{x['date'].month}/{x['date'].day}", ("" if x["home"] == 1 else "@") + short(x["opp"]), int(x["min"]), int(x["goals"]), int(x["assists"]), int(x["shots"]), int(x["sot"]), bool(x["started"])]
                   for _, x in mine[mine["player_code"] == pc].tail(5).iterrows()]
            x = fp.get(int(pc)) or {}
            full_ = (f"{x.get('first', '')} {x.get('last', '')}".strip() or str(base["player"]))
            club_roles = role_by.get(T["espn"]) or {}
            rk_ = RL.find([full_, str(base["player"])], club_roles) if club_roles else None
            meta[int(pc)] = {"name": str(base["player"]), "full": full_, "pos": POS.get(str(base["position"]), FPL_POS.get(x.get("pos"), str(base["position"])[:3].upper())),
                             "role": (RL.usual(club_roles[rk_]) if rk_ else None),
                             "apps5": int(rr["apps5"]), "starts5": int(rr["starts5"]), "apps": int(t["apps"]), "starts": int(t["starts"]), "mins": int(t["mins"]),
                             "tot": {"goals": int(t["goals"]), "assists": int(t["assists"]), "shots": int(t["shots"]), "sot": int(t["sot"]), "xg": round(float(t["xg"]), 2)}, "recent": rec}
            for mid in T["matches"]:
                mm = next(x for x in matches if x["id"] == mid)
                row = up[up["match_id"].astype(str) == mid].iloc[0]
                opp = int(row["away_team"]) if int(row["home_team"]) == code else int(row["home_team"])
                synth.append({"season": season, "date": row["date"], "match_id": row["match_id"], "player_code": int(pc), "player": str(base["player"]), "position": base["position"], "team": code, "opp": opp,
                              "home": 1 if int(row["home_team"]) == code else -1, "started": False, "min": 0.0, "goals": 0.0, "assists": 0.0, "shots": 0.0, "sot": 0.0, "xg": 0.0, "xa": 0.0, "_new": True})
    players = []
    if synth:
        ext = pd.concat([pm.assign(_new=False), pd.DataFrame(synth)], ignore_index=True)
        ext = ext.sort_values(["date", "_new"], kind="stable").reset_index(drop=True)
        pr = EM.player_projections(ext, pd.DataFrame(wf_g), pd.DataFrame(wf_s))
        pr = pr[pr["_new"].astype(bool)]
        xi_by = {}; xi_pid = {}; PT = PLC.table(feeds) if feeds else {}
        for mm in matches:
            L = lineups.get(str(mm["espn"])) if mm["espn"] else None
            if L and L.get("posted"):
                for t in L.get("teams") or []:
                    # 12/2: G / D / M / F alone says nothing about tonight's role. RL.fine: ESPN's drawn places, or - before it draws them -
                    # the places its formation numbers stand for; with neither, a starter keeps his usual role
                    eleven = RL.fine(t.get("formation"), [p.get("pos") for p in t.get("xi") or []], [p.get("fp") for p in t.get("xi") or []], PT)
                    xi_by[(mm["id"], t.get("abbr"))] = ({plain(p["name"]): (RL.role(c, eleven) if eleven else None) for p, c in zip(t.get("xi") or [], eleven or [None] * 11)}, {plain(p["name"]): None for p in t.get("bench") or []})
        for _, r in pr.iterrows():
            pc = int(r["player_code"]); mt = meta[pc]; T = teams_on[int(r["team"])]
            if (status(pc) or {}).get("tag") in ("Out", "Suspended"):
                continue                                  # listed out or suspended: he is on his club's list, and has no numbers
            mid = str(r["match_id"])
            xg, sh, so = float(r["proj_xg"]), float(r["proj_shots"]), float(r["proj_sot"])
            xi = None; role = mt.get("role")
            if (mid, T["espn"]) in xi_by:
                # 11/23: RL.find, which also sees 'Chema Andrés' in the list's 'José María Andrés Baixauli' and 'Jay Da Silva' in 'Dasilva' -
                # the old rule (the same name, or the only man with that surname) left such a starter under "Not in the eleven"
                start, bench = xi_by[(mid, T["espn"])]
                k = RL.find([mt["full"], mt["name"]], start)
                if k is not None:
                    xi = "start"; role = start[k] or role          # tonight he lines up where the eleven says
                    xi_pid[(mid, T["espn"], k)] = str(pc)
                else:
                    kb = RL.find([mt["full"], mt["name"]], bench)
                    xi = "bench" if kb is not None else "no"
                    if kb is not None: xi_pid[(mid, T["espn"], kb)] = str(pc)
            players.append({"id": str(pc), "name": mt["name"], "full": mt["full"], "team": T["abbr"], "opp": short(r["opp"]), "match": mid, "home": bool(r["home"] == 1), "pos": mt["pos"], "role": role,
                            "apps5": mt["apps5"], "starts5": mt["starts5"], "apps": mt["apps"], "starts": mt["starts"], "mins": mt["mins"], "start_min": round(float(r["start_min"])),
                            "xg": round(xg, 3), "p_goal": round(float(r["p_goal"]), 4), "p_goal2": round(1.0 - math.exp(-xg) * (1 + xg), 4), "p_assist": round(float(r["p_assist"]), 4),
                            "shots": round(sh, 2), "sot": round(so, 2),
                            "ladder": {"shots": [[k, round(pois_at_least(k, sh), 4)] for k in (1, 2, 3, 4)], "sot": [[k, round(pois_at_least(k, so), 4)] for k in (1, 2, 3)]},
                            "per90": {k: (round(float(r["r90_" + k]), 3) if pd.notna(r["r90_" + k]) else None) for k in ("goals", "xg", "shots", "sot", "assists")},
                            "tot": mt["tot"], "status": status(pc), "xi": xi, "recent": mt["recent"]})
        # 12/2: the elevens themselves, for the pitch on the pages (RL.xi_rows); each starter with the board's id for him when he has numbers
        for mm in matches:
            L = lineups.get(str(mm["espn"])) if mm["espn"] else None
            rows = RL.xi_rows(L, lambda t, p, mid=mm["id"]: xi_pid.get((mid, t.get("abbr"), plain(p.get("name")))))       # kept once the match has kicked off too (12/2 evening)
            if rows: mm["xi"] = rows
    players.sort(key=lambda p: (p["match"], p["team"], -p["p_goal"], p["name"]))

    # ---- each club: where it ranks, who is out
    teams = {}
    for code, T in teams_on.items():
        mine = [x for pc, x in fp.items() if (x.get("team") == T["abbr"])] if fp else []
        out, doubt = [], []
        for x in mine:
            if (x.get("min") or 0) < 180 and (x.get("starts") or 0) < 2:
                continue                                  # a player with no real part this season is not news
            st = status(x["code"])
            if not st: continue
            row = {"name": x.get("name"), "pos": FPL_POS.get(x.get("pos"), ""), "tag": st["tag"], "why": st["why"], "starts": x.get("starts"), "mins": x.get("min")}
            (out if st["tag"] in ("Out", "Suspended") else doubt).append(row)
        out.sort(key=lambda o: -(o["mins"] or 0)); doubt.sort(key=lambda o: -(o["mins"] or 0))
        lastg = tg[(tg["season"] == season) & (tg["team"] == code)].sort_values("date").tail(1)
        teams[T["abbr"]] = {"name": T["name"], "code": code, "espn": T["espn"], "color": T["color"], "alt": T["alt"], "record": T["record"], "form": T["form"],
                            "att": [r_att[code], round(att[code], 2)], "def": [r_def[code], round(dfn[code], 2)], "shots_for": [r_sf[code], round(sf[code], 1)], "shots_against": [r_sa[code], round(sa[code], 1)],
                            "out": out, "doubt": doubt,
                            "last": (f"{lastg.iloc[0]['date'].month}/{lastg.iloc[0]['date'].day} {'v' if lastg.iloc[0]['home'] == 1 else 'at'} {short(lastg.iloc[0]['opp'])}, {int(lastg.iloc[0]['goals'])}-{int(lastg.iloc[0]['goals_against'])}" if len(lastg) else None)}
    # ---- his position against what the opponent allows to that position, per stat (owner 12/1; RL.RoleRanks). For the page alone.
    mu_meta = None
    try:
        if es and isinstance(es.get("matches"), dict):
            RK = RL.RoleRanks(es["matches"]); tid_of = {v: k for k, v in club_abbr.items()}
            for p in players:
                a_, b_ = tid_of.get((teams.get(p["team"]) or {}).get("espn")), tid_of.get((teams.get(p["opp"]) or {}).get("espn"))
                mu = RK.matchup(p.get("role"), a_, b_) if a_ and b_ else None
                if mu: p["mu"] = mu
            # 12/2 (owner: "Can we do matchup by stat for the other sports like we do with NFL"): each club's row in every set of positions
            for T_ in teams.values():
                g_ = RK.grid(tid_of.get(T_.get("espn"))) if tid_of.get(T_.get("espn")) else None
                if g_: T_["pos"] = g_
            mu_meta = RL.grid_meta(any(T_.get("pos") for T_ in teams.values()))
    except Exception as e:
        checks.append(f"position-against-position ranks were not worked out ({type(e).__name__}): the cards show the clubs' overall ranks")
        mu_meta = mu_meta or RL.grid_meta(False)      # said to have been tried, so a kept board is not rebuilt every run for want of it
    done = cur[cur["finished"]]
    gws = sorted({x["gw"] for x in matches if x["gw"] is not None})
    # "every match alike": this model with two average sides - the home side's edge and nothing else. What the grading measures the model against.
    bh, ba = float(gg["L"] * gg["H"]), float(gg["L"] / gg["H"])
    base = {"xg": {"home": round(bh, 2), "away": round(ba, 2)}, "p": {k: round(float(v), 4) for k, v in D.soccer_markets(bh, ba, EM.PARAMS["rho"]).items()}}
    return {"sport": "epl", "format": FORMAT, "model": model_sig(), "built": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "season": season, "gameweeks": gws,
            "data_through": done["date"].max().strftime("%Y-%m-%d") if len(done) else None, "played": int(len(done)),
            "fpl_at": (fpl or {}).get("mirrored"), "espn_at": (sb or {}).get("mirrored"), "lineups_at": (lu or {}).get("mirrored"),
            "home_edge": round(float(gg["H"]), 3), "league_goals": round(float(gg["L"]), 3), "n_clubs": len(clubs), "base": base, **({"mu": mu_meta} if mu_meta else {}),
            "places": RL.places(PLC.table(feeds) if feeds else {}),      # what ESPN's formation numbers mean, for the pitch - always: the page's own check with ESPN needs it most when the board has no eleven yet
            "checks": checks, "matches": matches, "teams": teams, "players": players}


KEEP_MINUTES = 100                 # a board younger than this is carried forward, unless a kickoff is near (the confirmed elevens)


def model_sig():
    """11/30: a fingerprint of the model's settings; a kept board drawn with other settings is rebuilt (the 11/30 calibration waited
    on a 'fresh' board otherwise)."""
    import hashlib
    return hashlib.sha1(json.dumps(EM.PARAMS, sort_keys=True, default=str).encode()).hexdigest()[:10]


def keep_last(prev_board, now):
    """(True, why) when the last run's board is good enough to carry forward: built less than KEEP_MINUTES ago and no match on it
    kicks off within KEEP_MINUTES or kicked off in the last half hour. The job runs four times an hour; the data set changes a few
    times a day, and cloning it every run would be 96 clones a day for nothing."""
    built = when((prev_board or {}).get("built"))
    if not prev_board or prev_board.get("format") != FORMAT or not built or not prev_board.get("matches"):
        return False, "no board from the last run"
    if prev_board.get("model") != model_sig():
        return False, "the model's settings changed since the last board"
    age = (now - built).total_seconds() / 60
    if age >= KEEP_MINUTES:
        return False, f"the last board is {age:.0f} minutes old"
    for mm in prev_board["matches"]:
        ko = when(mm.get("ko"))
        if ko and -30 <= (ko - now).total_seconds() / 60 <= KEEP_MINUTES:
            return False, f"{mm.get('key')} kicks off at {mm.get('koct')}: the confirmed elevens are due"
    return True, f"the last board is {age:.0f} minutes old and no kickoff is near"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--feeds"); ap.add_argument("--out", required=True); ap.add_argument("--data"); ap.add_argument("--now")
    ap.add_argument("--prev", help="the branch as the last run left it (default: prev/ beside --out, where the feeds-sports job puts it)")
    ap.add_argument("--site", help="a checkout of the live site, for the board it has published (default: the folder --out is in)")
    ap.add_argument("--always", action="store_true", help="build even when the last run's board is fresh")
    ap.add_argument("--no-grade", action="store_true", help="write the board only: no lock, no grading (local work)")
    a, _ = ap.parse_known_args()
    root = os.path.dirname(os.path.abspath(a.out))
    gdir = os.path.join(a.out, "epl")
    path = os.path.join(gdir, "board.json")
    now = when(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    pb = G.load(os.path.join(a.prev or os.path.join(root, "prev"), "epl", "board.json"))
    keep, why = keep_last(pb, now)
    # 11/23: a kept board from before specific positions has none to show. Once ESPN's season file is in reach, build a new one rather
    # than carry the old one for its hundred minutes.
    if keep and a.feeds and os.path.exists(os.path.join(a.feeds, "epl", "season.json")) and not any(p.get("role") for p in (pb or {}).get("players") or []):
        keep, why = False, "the last board has no specific positions and ESPN's season file is in reach"
    # 12/1: the same for a kept board from before the position-against-position ranks
    if keep and a.feeds and os.path.exists(os.path.join(a.feeds, "epl", "season.json")) and not any(p.get("mu") for p in (pb or {}).get("players") or []):
        keep, why = False, "the last board has no position-against-position ranks and ESPN's season file is in reach"
    # 12/2: and for a kept board from before the clubs' position rows (the cards' Matchup by stat)
    if keep and a.feeds and os.path.exists(os.path.join(a.feeds, "epl", "season.json")) and "mu" not in (pb or {}):
        keep, why = False, "the last board has no position rows for its clubs and ESPN's season file is in reach"
    actuals = None
    if keep and not a.always:
        os.makedirs(gdir, exist_ok=True)
        if a.feeds: pb["places"] = RL.places(PLC.table(a.feeds))      # 12/2: a kept board still gets the formation table as it stands (a formation learned since costs no rebuild)
        json.dump(pb, open(path + ".tmp", "w"), separators=(",", ":")); os.replace(path + ".tmp", path)
        print(f"epl board: kept from the last run - {why}")
        b = pb
    else:
        folder = a.data or ED.data_dir()
        src = fetch(folder)
        extras = {"want": [] if a.no_grade else G.wanted(gdir)}
        b = build(folder, a.feeds, now, extras)
        actuals = extras.get("actuals")
        b["data_commit"] = src
        os.makedirs(gdir, exist_ok=True)
        json.dump(b, open(path + ".tmp", "w"), separators=(",", ":")); os.replace(path + ".tmp", path)
        print(f"epl board: {len(b['matches'])} matches (gameweek {', '.join(map(str, b['gameweeks'])) or '?'}), {len(b['players'])} player rows, {len(b['teams'])} clubs, data through {b['data_through']} "
              f"({b['played']} matches played; data set {src['sha']} {src['when'][:16]}); line-ups posted for {sum(1 for x in b['matches'] if x['lineups'])}; "
              f"{len(b['checks'])} check note(s){': ' + ' | '.join(b['checks'])[:300] if b['checks'] else ''}; {os.path.getsize(path) // 1024} KB")
    if not a.no_grade:
        # lock and grade (sports/epl/grade.py). On every run, a carried-forward board included: a final whistle does not wait for a rebuild.
        # The board is already written, so nothing here can cost it.
        try:
            boards = [("the feed", b), ("the feed, one run earlier", pb), ("the published page", G.load(os.path.join(a.site or root, "epl", "board.json")))]
            G.run(gdir, boards, scoreboard=load_feed(a.feeds, "scoreboard.json") if a.feeds else None, actuals=actuals, now=now)
        except Exception as e:
            print(f"epl grade: FAILED ({type(e).__name__}: {e}) - the board is written, the record is as the last run left it")


if __name__ == "__main__":
    main()
