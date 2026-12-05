"""Premier League baseline, same steps as the NFL build.

Team level (this is the scripts / team-points layer):
  the grid (core.ratings) on a blend of expected goals and real goals -> each side's goal rate for the match ->
  every score's chance -> home / draw / away, over-under, both teams to score.
  For the NFL the book's spread and total beat our own formula, so once FanDuel prices are stored the same test decides whether
  these goal rates or the market's lead; either way the player layer below takes the goal rates as an input.

Player level (props):
  minutes when he starts x his per-90 rates (season, pulled toward last season) x the matchup (what this opponent allows, home/away)
  -> expected goals -> chance to score; shots and shots on target the same way.
"""
import numpy as np
import pandas as pd
from ..core import ratings as R, dist as D, baseline as B

PROMOTED_2025 = [40, 13, 20]      # promoted into 2024-25 (Ipswich, Leicester, Southampton): the first season on disk has no season before it
PARAMS = {                        # picked on 2025-26 by `backtest.py --tune` (log in backtests/epl.json), then checked on 2026-27
    "xg_blend": 0.5,              # share of expected goals (vs real goals) in what the grid is fitted to
    "half_life": 240.0,           # days for a match to count half as much
    "k_games": 2.0,               # games of prior mixed into every team rating
    "rho": -0.12,                 # low-score correction (0-0, 1-0, 0-1, 1-1); the edge of the range tried, re-test with more seasons
    "k_rate_min": 1200.0,         # minutes of last season's per-90 rate mixed into a player's rate
    # 11/30 (owner: "Coventry and Ipswich still look to be using last years stats"): a player with under 450 Premier League minutes last
    # season (promoted clubs, signings) had the league's position average as his prior, as if he played for an average club.
    "w_own": 0.0,                 # that prior x (his club's attack rating at the time) ** w_own; 0 = the old way
    "k_new_min": None,            # minutes that position prior counts for (None = k_rate_min)
    # Backtest 11/30 (scorer Brier, starts, no keepers): reweighting that prior (w_own / k_new_min) moved the 2026-27 holdout by under 0.1%,
    # so both stay off. What did show: the model said 11.6% and players scored 10.4% (2025-26), new-to-league players 10.6% vs 8.4%.
    # A league-wide scale (x0.88, fit on 2025-26) helped that season but made the 2026-27 regulars too low (said 10.1%, scored 10.9%), so
    # only the new-to-league part stays: their projected xG x c_new, fit on 2025-26 new-to-league starts (x0.85). 2026-27 holdout, never
    # worse anywhere: all starts Brier 0.08510 -> 0.08497, new-to-league 0.07288 -> 0.07244 (said 10.6% -> 9.1%, scored 8.4%), promoted
    # clubs COV/IPS/BUR 0.08163 -> 0.08130, regulars with 450+ minutes 0.08656 -> 0.08655.
    "c_goal": 1.0,
    "c_new": 0.85,
    # owner 12/1 ("recency and trends are super important in soccer. Players tend to have streaks"): his last 8 appearances' per-90
    # against his season rate, mixed with form_k minutes of the season rate, to the power form_w. Picked on 2025-26, kept because
    # 2026-27 agreed (exp/epl_upgrades.py): shots MAE 0.8780 -> 0.8746, scorer log loss 0.29393 -> 0.29377. Small, real, in both years.
    # Tested the same day and NOT kept (no gain on 2026-27): defence by position group, head-to-head this season, short rest
    # (league dates only), similar-defence weighting, and defence by exact role on this season's elevens (exp/epl_roles.py).
    "form_n": 8, "form_k_goal": 450.0, "form_w_goal": 0.25, "form_k_shots": 180.0, "form_w_shots": 0.5,
    # 12/5: defenders' goal chances pulled toward the defenders' average. The goal legs where the model beat FanDuel's price went 0 for
    # 28 (12/1-12/5), nearly all defenders at +1300 to +2500, and the backtest (research/epl_defenders.py, starts, no keepers) shows why:
    # a defender's projection is well calibrated under 5%, but above it the model ran far high in both seasons - 2025-26 said 9.6% for
    # 8-12% defenders (scored 6.8%) and 15.0% over 12% (scored 8.4%); 2026-27 said 14.7% over 12% (scored 7.1%). Their rate rests on a
    # few set-piece goals, so a high one is mostly luck. x' = c * M * (x / M) ** a for defenders, a and c picked on 2025-26 by log loss,
    # judged on 2026-27: all starts 0.29589 -> 0.29508, defenders 0.14833 -> 0.14639 (a flat x0.85 gave 0.29516 / 0.14659). Forwards and
    # midfielders were tried the same way and did not hold on 2026-27, so they are left alone. def_pull_a = 1.0 turns it off.
    "def_pull_a": 0.55, "def_pull_c": 0.925, "def_pull_m": 0.0446,
    # the same day, the same pull on defenders' shots and shots on target (research/epl_def_shots.py): the liked shots legs went 3 for 23,
    # again mostly defenders. A defender projected 1.0+ shots took 1.07 (2025-26) and 1.02 (2026-27) against 1.22 said; one projected
    # under 0.4 took more than said. Picked on 2025-26 by Poisson log likelihood, judged on 2026-27 (defenders): shots -1.09322 -> -1.07860,
    # 1+ / 2+ ladder Brier 0.23814 -> 0.23522 / 0.12143 -> 0.12037; on target -0.50617 -> -0.47820, 1+ 0.12484 -> 0.12268. (a, c, M)
    "def_pull_shots": (0.75, 1.05, 0.549), "def_pull_sot": (0.30, 1.10, 0.164),
    "w_env": 1.0,                 # how much of the opponent/home factor reaches the player number
    "start_min_k": 1.0,           # starts of prior mixed into 'minutes when he starts'
}


def team_index(m):
    codes = sorted(set(m["home_team"].dropna().astype(int)) | set(m["away_team"].dropna().astype(int)))
    return {c: i for i, c in enumerate(codes)}


def promoted_sets(m):
    """Clubs in each season that were not in the previous one."""
    out = {}
    seasons = sorted(m["season"].unique())
    for s in seasons:
        cur = set(m.loc[m["season"] == s, "home_team"].astype(int))
        prev = set(m.loc[m["season"] == s - 1, "home_team"].astype(int))
        out[s] = set(PROMOTED_2025) if not prev else cur - prev
    return out


def promoted_prior(tg, idx, promoted, before_season, y):
    """Average offense / defense factor of promoted clubs in their first season, from seasons before `before_season` only."""
    os_, ds_ = [], []
    for s, clubs in promoted.items():
        if s >= before_season:
            continue
        x = tg[tg["season"] == s]
        if x.empty:
            continue
        g = R.fit_grid(x["team"].map(idx), x["opp"].map(idx), y[x.index], len(idx), home=x["home"], k_games=2.0)
        os_ += [g["O"][idx[c]] for c in clubs if c in idx]
        ds_ += [g["D"][idx[c]] for c in clubs if c in idx]
    return (float(np.mean(os_)), float(np.mean(ds_))) if os_ else (0.85, 1.15)


def walk_forward(m, tg, seasons, params=None, stat="goals"):
    """Rate every match in `seasons` using only matches from earlier days. Returns one row per match with both sides' expected number."""
    P = dict(PARAMS)
    if params:
        P.update(params)
    idx = team_index(m)
    prom = promoted_sets(m)
    y = (P["xg_blend"] * tg["xg"] + (1 - P["xg_blend"]) * tg["goals"]) if stat == "goals" else tg[stat].astype(float)
    day = tg["date"].dt.normalize()
    t_i, o_i = tg["team"].map(idx).values, tg["opp"].map(idx).values
    rows = []
    todo = m[m["season"].isin(seasons)].copy()
    todo["day"] = todo["date"].dt.normalize()
    for season in seasons:
        po, pd_ = np.ones(len(idx)), np.ones(len(idx))
        o0, d0 = promoted_prior(tg, idx, prom, season, y)
        for c in prom.get(season, ()):
            if c in idx:
                po[idx[c]], pd_[idx[c]] = o0, d0
        for dday, grp in todo[todo["season"] == season].groupby("day", sort=True):
            past = (day < dday).values
            if past.sum() < 40:
                continue
            w = R.decay_weights((dday - day[past]).dt.days.values, P["half_life"])
            g = R.fit_grid(t_i[past], o_i[past], y.values[past], len(idx), home=tg["home"].values[past], w=w, k_games=P["k_games"], prior_o=po, prior_d=pd_)
            for _, r in grp.iterrows():
                h, a = idx[int(r["home_team"])], idx[int(r["away_team"])]
                rows.append({"match_id": r["match_id"], "season": season, "date": r["date"], "home_team": int(r["home_team"]), "away_team": int(r["away_team"]),
                             "lam_home": R.expect(g, h, a, 1), "lam_away": R.expect(g, a, h, -1), "L": g["L"], "H": g["H"],
                             "o_home": g["O"][h], "d_home": g["D"][h], "o_away": g["O"][a], "d_away": g["D"][a]})
    return pd.DataFrame(rows)


def add_markets(wf, rho):
    mk = [D.soccer_markets(a, b, rho) for a, b in zip(wf["lam_home"], wf["lam_away"])]
    return pd.concat([wf.reset_index(drop=True), pd.DataFrame(mk)], axis=1)


def ratings_table(m, tg, params=None, asof=None):
    """Today's grid: every club's attack and defence factor (the EPL version of the offense-vs-defense tabs)."""
    P = dict(PARAMS)
    if params:
        P.update(params)
    idx = team_index(m)
    asof = pd.Timestamp(asof) if asof is not None else tg["date"].max() + pd.Timedelta(days=1)
    season = int(tg["season"].max())
    y = P["xg_blend"] * tg["xg"] + (1 - P["xg_blend"]) * tg["goals"]
    po, pd_ = np.ones(len(idx)), np.ones(len(idx))
    o0, d0 = promoted_prior(tg, idx, promoted_sets(m), season, y)
    for c in promoted_sets(m).get(season, ()):
        if c in idx:
            po[idx[c]], pd_[idx[c]] = o0, d0
    past = (tg["date"] < asof).values
    w = R.decay_weights((asof - tg["date"][past]).dt.days.values, P["half_life"])
    g = R.fit_grid(tg["team"].map(idx).values[past], tg["opp"].map(idx).values[past], y.values[past], len(idx), home=tg["home"].values[past], w=w,
                   k_games=P["k_games"], prior_o=po, prior_d=pd_)
    cur = sorted(set(m.loc[m["season"] == season, "home_team"].astype(int)))
    t = pd.DataFrame({"team": cur, "attack": [g["O"][idx[c]] for c in cur], "defence_allowed": [g["D"][idx[c]] for c in cur]})
    t["goals_for_vs_avg_opp"] = g["L"] * t["attack"]
    t["goals_against_vs_avg_opp"] = g["L"] * t["defence_allowed"]
    return t.sort_values("attack", ascending=False).reset_index(drop=True), g


def player_projections(pm, wf_goals, wf_shots, params=None):
    """pm = data.load_player_matches(...). One row per appearance with the projection built from earlier matches only."""
    P = dict(PARAMS)
    if params:
        P.update(params)
    p = pm.copy().reset_index(drop=True)
    ps = ["player_code", "season"]
    p["n_app"] = B.prior_count(p, ps)
    cmin = B.prior_sum(p, ps, "min")
    g = p.groupby(ps, sort=False)
    tot = g[["min", "xg", "goals", "shots", "sot", "assists", "xa"]].sum().reset_index()
    prev = pd.DataFrame({"player_code": tot["player_code"], "season": tot["season"] + 1, "prev_min": tot["min"]})
    for s in ["xg", "goals", "shots", "sot", "xa", "assists"]:
        prev["prev90_" + s] = 90.0 * tot[s] / tot["min"].where(tot["min"] > 0)
    p = p.merge(prev, on=ps, how="left")
    pos = p.groupby(["season", "position"], sort=False)[["min", "xg", "goals", "shots", "sot", "xa", "assists"]].sum().reset_index()
    posr = pd.DataFrame({"season": pos["season"] + 1, "position": pos["position"]})
    for s in ["xg", "goals", "shots", "sot", "xa", "assists"]:
        posr["pos90_" + s] = 90.0 * pos[s] / pos["min"]
    p = p.merge(posr, on=["season", "position"], how="left")
    known = p["prev_min"].fillna(0) >= 450
    own = pd.Series(1.0, index=p.index)
    if P.get("w_own"):
        a = wf_goals[["match_id", "home_team", "o_home"]].rename(columns={"home_team": "team", "o_home": "own_o"})
        b = wf_goals[["match_id", "away_team", "o_away"]].rename(columns={"away_team": "team", "o_away": "own_o"})
        oo = p[["match_id", "team"]].merge(pd.concat([a, b], ignore_index=True), on=["match_id", "team"], how="left")["own_o"].fillna(1.0)
        own = pd.Series(np.power(oo.values, P["w_own"]), index=p.index)
    kn = P["k_new_min"] if P.get("k_new_min") is not None else P["k_rate_min"]
    kk = pd.Series(np.where(known, P["k_rate_min"], kn), index=p.index)
    for s in ["xg", "goals", "shots", "sot", "xa", "assists"]:
        prior = p["prev90_" + s].where(known, p["pos90_" + s] * own)
        p["r90_" + s] = 90.0 * (B.prior_sum(p, ps, s) + kk * prior / 90.0) / (cmin + kk)
        p["avg_" + s] = B.prior_sum(p, ps, s) / p["n_app"].where(p["n_app"] > 0)                       # benchmark: per-appearance average
    # minutes when he starts
    st = p["started"].fillna(False).astype(bool)
    smin = (p["min"] * st).groupby([p["player_code"], p["season"]], sort=False).cumsum() - p["min"] * st
    sn = st.astype(float).groupby([p["player_code"], p["season"]], sort=False).cumsum() - st.astype(float)
    p["n_start"] = sn
    p["start_min"] = (smin + P["start_min_k"] * 82.0) / (sn + P["start_min_k"])
    # matchup: what the opponent allows and where the match is, from the walk-forward grid
    def env(wf, name):
        a = wf[["match_id", "home_team", "H", "d_away"]].rename(columns={"home_team": "team", "d_away": "d_opp"}); a["hs"] = a["H"]
        b = wf[["match_id", "away_team", "H", "d_home"]].rename(columns={"away_team": "team", "d_home": "d_opp"}); b["hs"] = 1.0 / b["H"]
        e = pd.concat([a, b], ignore_index=True)
        e[name] = e["hs"] * e["d_opp"]
        return e[["match_id", "team", name]]
    p = p.merge(env(wf_goals, "env_goals"), on=["match_id", "team"], how="left").merge(env(wf_shots, "env_shots"), on=["match_id", "team"], how="left")
    eg = np.power(p["env_goals"].fillna(1.0), P["w_env"])
    es = np.power(p["env_shots"].fillna(1.0), P["w_env"])
    frac = p["start_min"] / 90.0
    cal = P.get("c_goal", 1.0) * np.where(known, 1.0, P.get("c_new", 1.0))
    fg = fs = 1.0
    if P.get("form_n"):
        o = p.sort_values(["player_code", "date"], kind="stable") if "date" in p.columns else p
        mixs = 0.7 * o["xg"].fillna(0) + 0.3 * o["goals"].fillna(0)
        def last(v): return v.groupby(o["player_code"], sort=False).transform(lambda x: x.shift(1).rolling(int(P["form_n"]), min_periods=1).sum()).fillna(0.0).reindex(p.index)
        mn, mx, sx = last(o["min"].fillna(0)), last(mixs), last(o["shots"].fillna(0))
        rm = 0.7 * p["r90_xg"] + 0.3 * p["r90_goals"]
        fg = np.power(((90.0 * (mx + P["form_k_goal"] * rm / 90.0) / (mn + P["form_k_goal"])) / rm.where(rm > 0)).fillna(1.0).clip(0.3, 3.0), P["form_w_goal"])
        fs = np.power(((90.0 * (sx + P["form_k_shots"] * p["r90_shots"] / 90.0) / (mn + P["form_k_shots"])) / p["r90_shots"].where(p["r90_shots"] > 0)).fillna(1.0).clip(0.3, 3.0), P["form_w_shots"])
    p["form_goal"], p["form_shots"] = fg, fs
    p["proj_xg"] = frac * (0.7 * p["r90_xg"] + 0.3 * p["r90_goals"]) * eg * cal * fg
    if P.get("def_pull_a", 1.0) != 1.0 and "position" in p.columns:
        dk = (p["position"] == "Defender") & (p["proj_xg"] > 0)
        M = P["def_pull_m"]
        p.loc[dk, "proj_xg"] = P.get("def_pull_c", 1.0) * M * np.power(p.loc[dk, "proj_xg"] / M, P["def_pull_a"])
    p["p_goal"] = 1.0 - np.exp(-p["proj_xg"])
    p["proj_shots"] = frac * p["r90_shots"] * es * fs
    p["proj_sot"] = frac * p["r90_sot"] * es
    if "position" in p.columns:
        for c_, key in (("proj_shots", "def_pull_shots"), ("proj_sot", "def_pull_sot")):
            pa = P.get(key)
            if pa and pa[0] != 1.0:
                dk = (p["position"] == "Defender") & (p[c_] > 0)
                p.loc[dk, c_] = pa[1] * pa[2] * np.power(p.loc[dk, c_] / pa[2], pa[0])
    p["proj_xa"] = frac * (0.7 * p["r90_xa"] + 0.3 * p["r90_assists"]) * eg
    p["p_assist"] = 1.0 - np.exp(-p["proj_xa"])
    p["base_xg"] = frac * (0.7 * p["r90_xg"] + 0.3 * p["r90_goals"])        # no matchup
    p["base_shots"] = frac * p["r90_shots"]
    return p
