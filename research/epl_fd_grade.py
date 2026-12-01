"""Grade the Premier League model against FanDuel's saved prices, leg by leg (roadmap item; first prices saved 12/1).
For every graded match with a snapshot taken before kickoff: each player leg FanDuel priced (anytime goal, an assist, X+ shots,
X+ shots on target) - what the model said at the lock, what the price implies (the book's cut still in it: these are one-sided
markets), and what happened. Then the legs the model liked more than the price: how many, how many hit, and what a flat stake won.
python3 -m research.epl_fd_grade FEEDS CLONE [--json OUT]"""
import glob, json, subprocess, sys
from sports.soccer import roles as RL

def imp(ml): return 100.0 / (ml + 100.0) if ml > 0 else -ml / (-ml + 100.0)
def pay(ml): return ml / 100.0 if ml > 0 else 100.0 / -ml

def main(feeds, clone, lg="epl"):
    show = lambda f: json.loads(subprocess.run(["git", "-C", clone, "show", f"origin/sport-prices:{f}"], capture_output=True, check=True).stdout)
    idx = show(f"{lg}/index.json"); locks = {}
    for f in glob.glob(f"{feeds}/{lg}/locks/*.json"):
        for mid, lk in (json.load(open(f)).get("matches") or {}).items(): locks[str(mid)] = lk
    legs, seen = [], []
    for f in sorted(glob.glob(f"{feeds}/{lg}/graded-*.json")):
        for mid, m in (json.load(open(f)).get("matches") or {}).items():
            lk = locks.get(str(mid))
            if not m.get("rows") or not lk: continue
            ev = [x for x in idx.values() if str(x.get("ko"))[:13] == str(m.get("ko"))[:13] and x.get("files")]
            snap = None
            for x in ev:
                for fn, at in sorted(zip(x["files"], x["snaps"]), key=lambda t: t[1], reverse=True):
                    if at >= str(m["ko"]).replace("Z", ":00Z") and len(str(m["ko"])) < 20: continue
                    s = show(f"{lg}/{fn}"); names = {RL.fold(o.get("d") or "") for mk in s["markets"] for o in mk["o"] if o.get("d")}
                    hit = sum(1 for r in m["rows"] if any(n.endswith(RL.fold(r["name"])) for n in names))
                    if hit >= 6: snap = s; break
                if snap: break
            if not snap: continue
            seen.append(m["key"]); fd = {}
            for mk in snap["markets"]:
                st = {"player_goal_scorer_anytime": "goal", "player_assists": "assist", "player_shots": "shots", "player_shots_on_target": "sot"}.get(mk["key"])
                for o in mk["o"]:
                    if st and o.get("d") and o.get("n") in ("Yes", "Over"):
                        fd.setdefault(RL.fold(o["d"]), {})[(st, int(round(float(o.get("pt") or 0) + 0.5)) if st in ("shots", "sot") else 1)] = o["p"]
            lp = {str(p["id"]): p for p in lk.get("players") or []}
            for r in m["rows"]:
                k = [n for n in fd if n.endswith(RL.fold(r["name"]))]; p = lp.get(str(r["id"]))
                if len(k) != 1 or not p or not r.get("got") or not r["got"].get("min"): continue      # a man who did not play is a void bet
                got = r["got"]
                for (st, n), ml in fd[k[0]].items():
                    if st == "goal": q, y = p.get("p_goal"), got["g"] >= 1
                    elif st == "assist": q, y = p.get("p_assist"), got["a"] >= 1
                    else: q, y = dict(map(tuple, (p.get("ladder") or {}).get(st) or [])).get(n), got["sh" if st == "shots" else "sot"] >= n
                    if q is not None: legs.append({"m": m["key"], "who": r["name"], "st": st, "n": n, "model": q, "price": ml, "imp": imp(ml), "hit": int(y)})
    return seen, legs

def table(legs):
    out = {}
    for st in ("goal", "assist", "shots", "sot", "all"):
        L = [x for x in legs if st == "all" or x["st"] == st]
        if not L: continue
        liked = [x for x in L if x["model"] > x["imp"]]
        out[st] = {"legs": len(L), "hit": sum(x["hit"] for x in L), "model_said": round(sum(x["model"] for x in L), 1), "price_said": round(sum(x["imp"] for x in L), 1),
                   "brier_model": round(sum((x["model"] - x["hit"]) ** 2 for x in L) / len(L), 4), "brier_price": round(sum((x["imp"] - x["hit"]) ** 2 for x in L) / len(L), 4),
                   "liked": len(liked), "liked_hit": sum(x["hit"] for x in liked), "liked_units": round(sum(pay(x["price"]) if x["hit"] else -1 for x in liked), 2),
                   "all_units": round(sum(pay(x["price"]) if x["hit"] else -1 for x in L), 2)}
    return out

if __name__ == "__main__":
    seen, legs = main(sys.argv[1], sys.argv[2]); T = table(legs)
    print(f"{len(seen)} matches with prices and player results: {', '.join(seen) or 'none yet'}")
    for st, t in T.items(): print(st, t)
    if "--json" in sys.argv: json.dump({"matches": seen, "table": T, "legs": legs}, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
