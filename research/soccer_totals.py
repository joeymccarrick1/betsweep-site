"""Over 2.5 and both-teams-to-score were no better than a league's base rate in Serie A, MLS and on Premier League data (12/1).
Test: keep the model's split between the sides but pull the match's total goals toward the league's running average:
total' = avg + s x (total - avg). s = 1 is the board. Scored walk-forward, by league and by half-season.
python3 -m research.soccer_totals FEEDS"""
import json, math, sys
from research import soccer_walkforward as W
from sports.soccer import publish as SP
from sports.core import dist as D

def rows(feeds, lg):
    A = json.load(open(f"{feeds}/{lg}/season.json")); P = SP.params(lg) if lg != "epl" else dict(SP.PARAMS)
    fin = sorted(((i, m) for i, m in A["matches"].items() if m.get("h") and m.get("a") and m.get("hs") is not None and m.get("as") is not None and W.when(m.get("d"))), key=lambda kv: (kv[1]["d"], kv[0]))
    out = []
    for day in sorted({str(m["d"])[:10] for _, m in fin}):
        past = [(i, m) for i, m in fin if str(m["d"])[:10] < day]
        if len(past) < W.WARM: continue
        f, _ = W.predict(past, P); avg = sum(m["hs"] + m["as"] for _, m in past) / len(past)
        o25 = sum(1 for _, m in past if m["hs"] + m["as"] > 2.5) / len(past); bt = sum(1 for _, m in past if m["hs"] and m["as"]) / len(past)
        for _, m in fin:
            if str(m["d"])[:10] != day: continue
            lam = f(m["h"], m["a"])
            if lam is not None: out.append((lam[0], lam[1], avg, o25, bt, m["hs"], m["as"], P["rho"]))
    return out

def score(R, s):
    o = b = ll = 0.0
    for lh, la, avg, _, _, hs, as_, rho in R:
        t = lh + la; t2 = avg + s * (t - avg); k = t2 / t; mk = D.soccer_markets(lh * k, la * k, rho)
        o += (mk["over25"] - (hs + as_ > 2.5)) ** 2; b += (mk["btts"] - (1 if hs and as_ else 0)) ** 2
        ll -= math.log(max(mk["home" if hs > as_ else "draw" if hs == as_ else "away"], 1e-6))
    n = len(R); return o / n, b / n, ll / n

if __name__ == "__main__":
    feeds = sys.argv[1]; S = (1.0, 0.75, 0.5, 0.25, 0.0); allr = {}
    for lg in ("bun", "lal", "sea", "mls", "epl"):
        R = rows(feeds, lg); allr[lg] = R; n = len(R); h = n // 2
        base_o = sum((r[3] - (r[5] + r[6] > 2.5)) ** 2 for r in R) / n; base_b = sum((r[4] - (1 if r[5] and r[6] else 0)) ** 2 for r in R) / n
        print(f"{lg} n={n} base rates: over 2.5 {base_o:.4f} both score {base_b:.4f}")
        for s in S:
            a, b, l = score(R, s); a1, b1, _ = score(R[:h], s); a2, b2, _ = score(R[h:], s)
            print(f"   s {s:.2f}: over 2.5 {a:.4f} (halves {a1:.4f} {a2:.4f}) both score {b:.4f} (halves {b1:.4f} {b2:.4f}) result {l:.4f}")
