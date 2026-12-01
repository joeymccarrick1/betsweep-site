"""Exact-role defence (owner 12/1: 'rm or rw not midfielder'): does what a defence has allowed to a starter's exact role (CDM, RW, ST...)
predict his shots better than what it allows in general? This season's ESPN elevens (season.json), walk-forward; first half picks the
weight, second half judges. Also merges L/R (wings, full-backs) as a second candidate."""
import json, sys, collections, numpy as np
sys.path.insert(0, '/home/claude/work/gp')
from sports.soccer import roles as RL
for lg, path in (("EPL", "/tmp/fs/epl/season.json"),):
    S = json.load(open(path)); M = sorted(S["matches"].values(), key=lambda x: x["d"])
    rows = []
    for mi, mt in enumerate(M):
        for tid in (mt["h"], mt["a"]):
            xi = [r for r in mt["p"] if r[0] == tid and r[4] == 1]; eleven = [r[3] for r in xi]; opp = mt["a"] if tid == mt["h"] else mt["h"]
            for r in xi:
                ro = RL.role(r[3], eleven)
                if ro and ro != "GK": rows.append({"mi": mi, "pid": r[1], "team": tid, "opp": opp, "role": ro, "min": r[5], "g": r[6], "sh": r[8], "sot": r[9]})
    MERGE = {"LW": "W", "RW": "W", "LB": "FB", "RB": "FB", "LWB": "WB", "RWB": "WB", "LM": "WM", "RM": "WM"}
    def run(stat, w, k, merged):
        own = collections.defaultdict(lambda: [0.0, 0.0]); lg_r = collections.defaultdict(lambda: [0.0, 0.0]); lg_a = [0.0, 0.0]
        od_r = collections.defaultdict(lambda: [0.0, 0.0]); od_a = collections.defaultdict(lambda: [0.0, 0.0]); errs = {0: [], 1: []}
        half = len(M) // 2; cur = None; buf = []
        def flush():
            for r in buf:
                ro = MERGE.get(r["role"], r["role"]) if merged else r["role"]
                for d, key in ((own, r["pid"]), (lg_r, ro), (od_r, (r["opp"], ro)), (od_a, r["opp"])): d[key][0] += r[stat]; d[key][1] += r["min"]
                lg_a[0] += r[stat]; lg_a[1] += r["min"]
        for r in rows:
            if r["mi"] != cur: flush(); buf = []; cur = r["mi"]
            buf.append(r)
            ro = MERGE.get(r["role"], r["role"]) if merged else r["role"]
            if lg_a[1] < 20000 or lg_r[ro][1] < 900: continue
            lr = lg_r[ro][0] / lg_r[ro][1]; la = lg_a[0] / lg_a[1]
            rate = (own[r["pid"]][0] + 450 * lr) / (own[r["pid"]][1] + 450)
            gen = ((od_a[r["opp"]][0] + 4000 * la) / (od_a[r["opp"]][1] + 4000)) / la
            rf = ((od_r[(r["opp"], ro)][0] + k * lr) / (od_r[(r["opp"], ro)][1] + k)) / lr
            pred = rate * 82 * gen * ((rf / gen) ** w)
            errs[0 if r["mi"] < half else 1].append(abs(pred - r[stat]))
        return float(np.mean(errs[0])), float(np.mean(errs[1])), len(errs[0]), len(errs[1])
    for stat in ("sh", "sot", "g"):
        b = run(stat, 0.0, 900, False); print(f"{lg} {stat}: general-defence baseline MAE first half {b[0]:.4f} (n={b[2]}), second half {b[1]:.4f} (n={b[3]})")
        for merged in (False, True):
            best = min(((w, k) for w in (0.25, 0.5, 1.0) for k in (300, 900, 2700)), key=lambda wk: run(stat, wk[0], wk[1], merged)[0])
            r = run(stat, best[0], best[1], merged)
            print(f"     {'sides merged' if merged else 'exact role  '}: pick w={best[0]} k={best[1]}  first half {r[0] - b[0]:+.4f}  SECOND HALF {r[1] - b[1]:+.4f}")
