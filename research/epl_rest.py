"""Roadmap #10 (12/3): cups and European matches in the soccer data - does rest still not matter once the other competitions count?

The 12/1 test (research/epl_upgrades.py, D) measured rest from league dates only: a club that played a Champions League match on
Tuesday looked rested on Saturday. FPL-Elo-Insights carries every competition the clubs played ('By Tournament': Champions League,
Europa League, Conference League, EFL Cup, plus the Community Shield and Super Cup) with the same club codes, for 2025-26 and 2026-27.
Here rest = days since the club's last competitive match of any kind (friendlies left out).

Same protocol as epl_upgrades.py: a multiplier on the player's expected goals (scorer log loss / Brier, starts, no keepers) and on his
shots (shots MAE), picked on 2025-26 (TUNE), judged on 2026-27 (HOLD); kept only if HOLD improves. Plus: how often a club's regular
starters start again after a midweek match (rotation), against weeks with a full week's rest.
  python3 research/epl_rest.py
"""
import glob, os, sys, copy, warnings, numpy as np, pandas as pd
warnings.simplefilter("ignore")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from sports.epl import data as ED, model as EM, backtest as BT

def all_matches(folder=None):
    root = ED._root(folder); out = []
    for season, sd in ED.SEASONS.items():
        for f in glob.glob(os.path.join(root, sd, "By Tournament", "*", "GW*", "matches.csv")):
            t = f.split(os.sep)[-3]
            if t in ("Friendlies",): continue
            try: x = pd.read_csv(f, usecols=["kickoff_time", "home_team", "away_team", "match_id", "finished"])
            except Exception: continue
            out.append(x.assign(season=season, tour=t))
    a = pd.concat(out, ignore_index=True).drop_duplicates("match_id")
    a["date"] = pd.to_datetime(a["kickoff_time"], utc=True, format="mixed").dt.tz_localize(None)
    rows = []
    for side in ("home_team", "away_team"):
        y = a[["date", "match_id", "tour", "season", side]].rename(columns={side: "team"}).dropna(subset=["team"])
        rows.append(y)
    t = pd.concat(rows, ignore_index=True); t["team"] = t["team"].astype(int)
    return t.sort_values(["team", "date"]).reset_index(drop=True)

if __name__ == "__main__":
    T = all_matches()
    print("club-matches by competition:", T.groupby("tour").size().to_dict())
    T["prev"] = T.groupby("team")["date"].shift(1); T["prev_tour"] = T.groupby("team")["tour"].shift(1)
    T["rest_all"] = (T["date"] - T["prev"]).dt.total_seconds() / 86400
    L = T[T["tour"] == "Premier League"].copy()
    L["prev_l"] = L.groupby("team")["date"].shift(1); L["rest_league"] = (L["date"] - L["prev_l"]).dt.total_seconds() / 86400
    print("league matches where a cup or European match came in between: %d of %d (%.0f%%)" % (int((L["rest_all"] < L["rest_league"] - 0.5).sum()), len(L), 100 * (L["rest_all"] < L["rest_league"] - 0.5).mean()))
    print("league matches on 4.5 days' rest or less - league dates only: %d, all competitions: %d" % (int((L["rest_league"] <= 4.5).sum()), int((L["rest_all"] <= 4.5).sum())))

    m = ED.load_matches(); tg = ED.team_games(m); pm = ED.load_player_matches(m)
    P = copy.deepcopy(EM.PARAMS)
    wf_g = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "goals"); wf_s = EM.walk_forward(m, tg, [BT.TUNE, BT.HOLD], P, "shots")
    p = EM.player_projections(pm, wf_g, wf_s, P).sort_values(["date", "match_id"]).reset_index(drop=True)
    p["mix"] = 0.7 * p["xg"] + 0.3 * p["goals"]
    base = p["started"].astype(bool) & (p["position"] != "Goalkeeper") & p["env_goals"].notna()
    y = (p["goals"] > 0).astype(float)
    p = p.merge(L[["team", "match_id", "rest_all", "rest_league", "prev_tour"]], on=["team", "match_id"], how="left")
    def score(mg=None, ms=None):
        out = {}
        for s in (BT.TUNE, BT.HOLD):
            k = (p["season"] == s) & base
            x = p.loc[k, "proj_xg"] * (mg[k] if mg is not None else 1.0); q = 1 - np.exp(-x)
            sh = p.loc[k, "proj_shots"] * (ms[k] if ms is not None else 1.0)
            out[s] = (float(((q - y[k]) ** 2).mean()), float(-(y[k] * np.log(q.clip(1e-6)) + (1 - y[k]) * np.log((1 - q).clip(1e-6))).mean()), float((sh - p.loc[k, "shots"]).abs().mean()), int(k.sum()))
        return out
    B0 = score()
    print("\nBASE  tune brier %.5f ll %.5f shotsMAE %.4f n=%d | hold brier %.5f ll %.5f shotsMAE %.4f n=%d" % (B0[BT.TUNE] + B0[BT.HOLD]))
    tr = p[(p["season"] == BT.TUNE) & base]
    for col, lab in (("rest_league", "league dates only"), ("rest_all", "all competitions")):
        for cut in (3.5, 4.5):
            short = (p[col] <= cut).fillna(False); k = (p["season"] == BT.TUNE) & base & short
            if k.sum() < 30: print(f"  {lab} <= {cut}d: only {int(k.sum())} TUNE starts"); continue
            rg = float(p.loc[k, "mix"].sum() / p.loc[k, "proj_xg"].sum()) / float(tr["mix"].sum() / tr["proj_xg"].sum())
            rs = float(p.loc[k, "shots"].sum() / p.loc[k, "proj_shots"].sum()) / float(tr["shots"].sum() / tr["proj_shots"].sum())
            S = score(pd.Series(np.where(short, rg, 1.0), index=p.index), pd.Series(np.where(short, rs, 1.0), index=p.index))
            nh = int(((p["season"] == BT.HOLD) & base & short).sum())
            print(f"  {lab:18s} <= {cut}d  goals x{rg:.3f} shots x{rs:.3f} (fit on {int(k.sum())} TUNE starts) | HOLD ll {B0[BT.HOLD][1]:.5f} -> {S[BT.HOLD][1]:.5f}  "
                  f"brier {B0[BT.HOLD][0]:.5f} -> {S[BT.HOLD][0]:.5f}  shotsMAE {B0[BT.HOLD][2]:.4f} -> {S[BT.HOLD][2]:.4f}  ({nh} HOLD starts short)  "
                  f"{'BETTER' if S[BT.HOLD][1] < B0[BT.HOLD][1] and S[BT.HOLD][2] <= B0[BT.HOLD][2] else 'not better'}")
    # rotation: a club's regular starters (started 70%+ of its league matches that season so far) - how often they start again
    st = p[(p["position"] != "Goalkeeper")].copy()
    st = st.sort_values(["player_id" if "player_id" in st else "player", "date"]) if True else st
    key = "player_id" if "player_id" in st.columns else ("code" if "code" in st.columns else "player")
    st["n"] = st.groupby(key).cumcount(); st["s_cum"] = st.groupby(key)["started"].cumsum() - st["started"].astype(int)
    st["rate"] = st["s_cum"] / st["n"].replace(0, np.nan)
    reg = st[(st["n"] >= 6) & (st["rate"] >= 0.7)]
    print("\nregular starters (started 70%+ of their earlier league matches, 6+ matches): start rate by the club's rest before the match")
    for lo, hi, lab in ((0, 3.6, "3.5 days or less"), (3.6, 4.6, "about 4 days"), (4.6, 6.6, "5-6 days"), (6.6, 99, "a week or more")):
        k = (reg["rest_all"] > lo) & (reg["rest_all"] <= hi)
        for s in (BT.TUNE, BT.HOLD):
            kk = k & (reg["season"] == s)
            if kk.sum(): print(f"  {lab:18s} {s}: {reg.loc[kk, 'started'].mean() * 100:5.1f}% started  (n={int(kk.sum())})")
    k = (reg["prev_tour"].notna()) & (reg["prev_tour"] != "Premier League") & (reg["rest_all"] <= 4.6)
    for s in (BT.TUNE, BT.HOLD):
        kk = k & (reg["season"] == s)
        if kk.sum(): print(f"  after a cup / European match within 4.5 days, {s}: {reg.loc[kk, 'started'].mean() * 100:5.1f}% started (n={int(kk.sum())})")
