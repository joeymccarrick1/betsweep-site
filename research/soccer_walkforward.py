import os
"""Walk-forward test of the shared soccer model on each league's own season (12/1, Phase 2 brief sections 13, 32, 33: the Bundesliga,
La Liga, Serie A and MLS boards had no backtest of their own - only a live record of about ten matches each).

Every match after a league's first WARM matches is predicted from the earlier matches only, with the board's own steps (the shot-based
stand-in, the rating grid, the scoreline grid), then scored against two plain alternatives:
  base   the league's home / draw / away rates in the earlier matches (and its over-2.5 and both-score rates)
  alike  the board's model with two average sides - home edge and nothing else (what the live grader measures against)
Then the knobs, one at a time, pooled over the leagues: is the Premier League's setting right for these leagues?
  python3 -m research.soccer_walkforward <feeds folder>     (the feeds-sports branch: <league>/season.json)"""
import json, os, sys, math, datetime as dt
import numpy as np
from sports.soccer import publish as SP
from sports.core import ratings as R, dist as D

WARM = 50
def when(s): return SP.when(s)

def predict(fin, P):
    """fin: [(id, match)] earlier matches, time order. Returns f(home id, away id) -> (lam_home, lam_away) or None."""
    sot = off = goals = 0.0
    for _, m in fin:
        st = m.get("st") or {}
        for side, gs in ((m["h"], m["hs"]), (m["a"], m["as"])):
            s = st.get(side) or {}
            if s.get("sh") is not None and s.get("sot") is not None: sot += s["sot"]; off += max(0.0, s["sh"] - s["sot"]); goals += gs
    k_off = goals / (P["sot_weight"] * sot + off) if (sot + off) > 0 else 0.0; k_sot = P["sot_weight"] * k_off
    proxy = lambda sh, so: k_sot * so + k_off * max(0.0, sh - so)
    ids = sorted({m["h"] for _, m in fin} | {m["a"] for _, m in fin}); idx = {t: i for i, t in enumerate(ids)}
    asof = max(when(m["d"]) for _, m in fin); rows = []
    for _, m in fin:
        st = m.get("st") or {}; days = max(0.0, (asof - when(m["d"])).total_seconds() / 86400)
        for me, other, s, gs in ((m["h"], m["a"], 1, m["hs"]), (m["a"], m["h"], -1, m["as"])):
            x = st.get(me) or {}; has = x.get("sh") is not None and x.get("sot") is not None
            rows.append((idx[me], idx[other], s, (P["shot_blend"] * proxy(x["sh"], x["sot"]) + (1 - P["shot_blend"]) * gs) if has else float(gs), days))
    T = np.array([r[0] for r in rows]); O = np.array([r[1] for r in rows]); S = np.array([r[2] for r in rows], dtype=float)
    g = R.fit_grid(T, O, np.array([r[3] for r in rows]), len(idx), home=S, w=R.decay_weights(np.array([r[4] for r in rows]), P["half_life"]), k_games=P["k_games"])
    L, H = float(g["L"]), float(g["H"])
    def f(h, a):
        if h not in idx or a not in idx: return None
        return L * H * float(g["O"][idx[h]]) * float(g["D"][idx[a]]), L / H * float(g["O"][idx[a]]) * float(g["D"][idx[h]])
    return f, (L * H, L / H)

def run(feeds, P0, leagues=("bun", "lal", "sea", "mls", "epl"), quiet=False, own=False):
    tot = {}
    for lg in leagues:
        P = dict(P0, **SP.LEAGUE_PARAMS.get(lg, {})) if own else P0
        A = json.load(open(os.path.join(feeds, lg, "season.json")))
        fin = sorted(((mid, m) for mid, m in (A.get("matches") or {}).items() if m.get("h") and m.get("a") and m.get("hs") is not None and m.get("as") is not None and when(m.get("d"))), key=lambda kv: (kv[1]["d"], kv[0]))
        days = sorted({str(m["d"])[:10] for _, m in fin}); S = dict(n=0, ll=0.0, bll=0.0, all=0.0, br=0.0, bbr=0.0, abr=0.0, top=0, btop=0, o25=0.0, bo25=0.0, bt=0.0, bbt=0.0, gerr=0.0, gbase=0.0, cal=[[0, 0, 0.0] for _ in range(5)], psum=0.0)
        for day in days:
            past = [(i, m) for i, m in fin if str(m["d"])[:10] < day]; today = [(i, m) for i, m in fin if str(m["d"])[:10] == day]
            if len(past) < WARM: continue
            f, (bh, ba) = predict(past, P)
            n = len(past); hr = sum(1 for _, m in past if m["hs"] > m["as"]) / n; dr = sum(1 for _, m in past if m["hs"] == m["as"]) / n; ar = 1 - hr - dr
            o_r = sum(1 for _, m in past if m["hs"] + m["as"] >= 3) / n; b_r = sum(1 for _, m in past if m["hs"] > 0 and m["as"] > 0) / n; gavg = sum(m["hs"] + m["as"] for _, m in past) / (2 * n)
            alike = D.soccer_markets(bh, ba, P["rho"])
            for _, m in today:
                lam = f(m["h"], m["a"])
                if lam is None: continue
                mk = D.soccer_markets(lam[0], lam[1], P["rho"]); res = "home" if m["hs"] > m["as"] else "draw" if m["hs"] == m["as"] else "away"
                pm = {k: mk[k] for k in ("home", "draw", "away")}; s3 = sum(pm.values()); S["psum"] = max(S["psum"], abs(s3 - 1))
                bp = {"home": hr, "draw": dr, "away": ar}; ap = {k: alike[k] for k in ("home", "draw", "away")}
                S["n"] += 1; S["ll"] -= math.log(max(pm[res], 1e-6)); S["bll"] -= math.log(max(bp[res], 1e-6)); S["all"] -= math.log(max(ap[res], 1e-6))
                S["br"] += sum((pm[k] - (k == res)) ** 2 for k in pm); S["bbr"] += sum((bp[k] - (k == res)) ** 2 for k in bp); S["abr"] += sum((ap[k] - (k == res)) ** 2 for k in ap)
                S["top"] += max(pm, key=pm.get) == res; S["btop"] += max(bp, key=bp.get) == res
                o = float(m["hs"] + m["as"] >= 3); b = float(m["hs"] > 0 and m["as"] > 0)
                S["o25"] += (mk["over25"] - o) ** 2; S["bo25"] += (o_r - o) ** 2; S["bt"] += (mk["btts"] - b) ** 2; S["bbt"] += (b_r - b) ** 2
                S["gerr"] += abs(lam[0] - m["hs"]) + abs(lam[1] - m["as"]); S["gbase"] += abs(gavg - m["hs"]) + abs(gavg - m["as"])
                for k in pm:
                    c = S["cal"][min(4, int(pm[k] * 5))]; c[0] += 1; c[1] += int(k == res); c[2] += pm[k]
        tot[lg] = S
        if not quiet and S["n"]:
            n = S["n"]
            print(f"{lg}: {n} matches predicted (of {len(fin)}) | result log loss model {S['ll']/n:.4f} base rates {S['bll']/n:.4f} alike {S['all']/n:.4f} | brier {S['br']/n:.4f} v {S['bbr']/n:.4f} v {S['abr']/n:.4f} | likeliest right {S['top']}/{n} (base {S['btop']}) | over 2.5 brier {S['o25']/n:.4f} v {S['bo25']/n:.4f} | both score {S['bt']/n:.4f} v {S['bbt']/n:.4f} | goals MAE {S['gerr']/(2*n):.3f} v {S['gbase']/(2*n):.3f} | h+d+a off 1 by at most {S['psum']:.1e}")
            print("     said/hit by fifth: " + "  ".join(f"{c[2]/c[0]*100:4.1f}/{c[1]/c[0]*100:4.1f} (n{c[0]})" for c in S["cal"] if c[0]))
    return tot

if __name__ == "__main__":
    feeds = sys.argv[1]; P = dict(SP.PARAMS)
    print("== the board's settings (each league's own where it has one)"); own = run(feeds, P, own=True)
    if "--save" in sys.argv:
        import json, datetime
        rec = {"made": datetime.date.today().isoformat(), "warm_up_matches": WARM, "note": "Each match predicted from earlier matches of the same season only. Lower is better.", "leagues": {}}
        for lg, S in own.items():
            n = S["n"]
            if not n: continue
            rec["leagues"][lg] = {"matches": n, "settings": dict(P, **SP.LEAGUE_PARAMS.get(lg, {})) if lg != "epl" else "the Premier League's own model is graded in epl.json; this row uses the shared soccer settings on its data",
                "result_log_loss": {"model": round(S["ll"]/n, 4), "base_rates": round(S["bll"]/n, 4), "all_teams_alike": round(S["all"]/n, 4)},
                "likeliest_result_right": {"model": S["top"], "base_rates": S["btop"]},
                "over_2_5_brier": {"model": round(S["o25"]/n, 4), "base_rates": round(S["bo25"]/n, 4)},
                "both_score_brier": {"model": round(S["bt"]/n, 4), "base_rates": round(S["bbt"]/n, 4)},
                "goals_mae": {"model": round(S["gerr"]/(2*n), 3), "league_average": round(S["gbase"]/(2*n), 3)},
                "said_hit_by_fifth": [{"n": c[0], "said": round(c[2]/c[0]*100, 1), "hit": round(c[1]/c[0]*100, 1)} for c in S["cal"] if c[0]]}
        json.dump(rec, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sports", "backtests", "soccer.json"), "w"), indent=1)
        sys.exit(0)
    print("== the shared settings"); base = run(feeds, P, quiet=True)
    pooled = lambda T, L=("bun", "lal", "sea", "mls"): sum(T[l]["ll"] for l in L) / max(1, sum(T[l]["n"] for l in L))
    print(f"pooled (four leagues) result log loss {pooled(base):.4f}; goals MAE {sum(base[l]['gerr'] for l in ('bun','lal','sea','mls'))/(2*sum(base[l]['n'] for l in ('bun','lal','sea','mls'))):.4f}")
    print("== one knob at a time (pooled result log loss; leagues it is better in)")
    for knob, vals in (("shot_blend", (0.0, 0.25, 0.75, 1.0)), ("k_games", (1.0, 4.0, 8.0)), ("half_life", (120.0, 500.0)), ("rho", (0.0, -0.06, -0.18)), ("sot_weight", (2.0, 4.0))):
        for v in vals:
            Q = dict(P); Q[knob] = v; T = run(feeds, Q, quiet=True)
            better = [l for l in ("bun", "lal", "sea", "mls") if T[l]["n"] and T[l]["ll"] / T[l]["n"] < base[l]["ll"] / base[l]["n"] - 1e-9]
            print(f"  {knob} = {v:<6} pooled {pooled(T):.4f} ({pooled(T) - pooled(base):+.4f}) better in {len(better)} of 4: {','.join(better)}")
