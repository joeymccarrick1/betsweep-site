"""Live, on the matches that had a posted price at the lock: the model, the price, and a mix of the two (w = the model's share).
The soccer model lost to the price on over 2.5 in all five leagues (12/1, 28 matches). python3 -m research.soccer_price_mix FEEDS"""
import glob, json, sys
from sports.epl import grade as G
feeds = sys.argv[1]; W = (1.0, 0.75, 0.5, 0.25, 0.0); tot = {w: [0.0, 0, 0.0, 0] for w in W}
for lg in ("bun", "lal", "sea", "mls", "epl"):
    season = json.load(open(f"{feeds}/{lg}/season.json"))["matches"]; T = {w: [0.0, 0, 0.0, 0] for w in W}
    for f in sorted(glob.glob(f"{feeds}/{lg}/locks/*.json")):
        d = json.load(open(f))
        for mid, lk in (d.get("matches") or d.get("games") or {}).items():
            m = season.get(str(mid)) or season.get(str(lk.get("espn")))
            mk = G.market(lk.get("line")); p = lk.get("p") or {}
            if not m or m.get("hs") is None or not mk or not all(G.num(p.get(k)) for k in G.THREE): continue
            hs, as_ = int(m["hs"]), int(m["as"]); hap = {"home": hs > as_, "draw": hs == as_, "away": hs < as_, "over25": hs + as_ > 2.5}
            for w in W:
                T[w][0] += sum((w * p[k] + (1 - w) * mk[k] - hap[k]) ** 2 for k in G.THREE); T[w][1] += 1
                if "over25" in mk and G.num(p.get("over25")):
                    T[w][2] += (w * p["over25"] + (1 - w) * mk["over25"] - hap["over25"]) ** 2; T[w][3] += 1
    print(lg, " ".join(f"w{w:.2f} res {T[w][0]/max(1,T[w][1]):.4f} o25 {T[w][2]/max(1,T[w][3]):.4f}" for w in W), f"| n {T[1.0][1]} / {T[1.0][3]}")
    for w in W:
        for i in range(4): tot[w][i] += T[w][i]
print("all", " ".join(f"w{w:.2f} res {tot[w][0]/max(1,tot[w][1]):.4f} o25 {tot[w][2]/max(1,tot[w][3]):.4f}" for w in W), f"| n {tot[1.0][1]} / {tot[1.0][3]}")
