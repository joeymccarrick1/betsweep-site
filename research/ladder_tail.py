"""research/ladder_tail.py (roadmap, brief section 5 "distribution check on alternate lines; extreme outcomes"): how well the shown %
holds up on the rungs ABOVE a player's projection - the alternate overs that make up most plus-money legs and Model's Best - and how
often the extreme games (1.5x, 2x the projection) really happen against what the ladder said. research/floor_depth.py covers the rungs
under the projection; this is the other half.

On the graded frozen legs (legsnaps, Latest Snapshot rows, HIT/MISS), each leg scored as the site shows it (calib.shown, without the
player-level nudges, which need the build's own player table):
  1. shown % minus hit rate by how far the line sits over the projection (line / projection), per yardage / catch market, with the
     same numbers for FanDuel's implied % and the log loss of each;
  2. the same bands week by week (a bias that is real shows the same sign most weeks);
  3. the plus-money legs (+150 or longer) the model has 5+ points over the price - the Model's Best pool - by band;
  4. extreme outcomes, one row per player-week-market: how often the result reached 1.5x and 2x the projection, against the ladder's
     own chance at that rung where one was priced within 5%;
  5. a tail cut tested leave-one-week-out, the floor cut's method mirrored: take HALF the bias measured on the other weeks off the shown
     number in a band, score the held-out week. Adopt only what is better in every held-out week (calib.py), and only on the owner's word.

Longest Reception and Anytime TD are left out of the bands: their projection column is not the market's own stat (longest reception
shows projected catches), so line / projection means nothing there. They appear in section 3 by price.
Usage: python3 -I research/ladder_tail.py <legsnaps.json>"""
import json, sys, math, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import calib as C

v = json.load(open(sys.argv[1]))["values"]; H = {c: i for i, c in enumerate(v[0])}
def num(x):
    try: return float(str(x).replace("%", "").replace(",", "").replace("+", ""))
    except Exception: return None
def ll1(p, y): p = min(max(p, 1e-4), 1 - 1e-4); return -(y * math.log(p) + (1 - y) * math.log(1 - p))
BANDS = ((1.00, 1.15), (1.15, 1.30), (1.30, 1.50), (1.50, 1.80), (1.80, 1e9))
RATIO_MKTS = ("Receiving Yards", "Receptions", "Rushing Yards", "Passing Yards")

L = []
for r in v[1:]:
    r = r + [""] * (len(v[0]) - len(r))
    if r[H["Result"]] not in ("HIT", "MISS"): continue
    if str(r[H["Latest Snapshot"]]).upper() not in ("TRUE", "1", "YES"): continue
    m = r[H["Market"]]
    if m.startswith("Under "): continue
    raw = num(r[H["Raw model %"]]) if r[H["Raw model %"]] not in ("", None) else num(r[H["Model % (hist-adj)"]])
    bk = num(r[H["Book implied %"]]); ln = num(r[H["Line (X+)"]]); pj = num(r[H["Projection"]]); od = num(r[H["FanDuel odds"]])
    w = num(r[H["Week"]]); act = num(r[H["Actual"]])
    if raw is None or bk is None or w is None or not (0 < bk < 1): continue
    if raw > 1: raw /= 100.0
    sh = C.shown(raw, bk, m, line=ln, proj=pj)
    L.append(dict(w=int(w), m=m, pl=r[H["Player"]], ln=ln, pj=pj, raw=raw, bk=bk, sh=sh, od=od, act=act,
                  y=1 if r[H["Result"]] == "HIT" else 0, ratio=(ln / pj) if (ln is not None and pj and pj > 0) else None))
W = sorted({x["w"] for x in L})
print(f"graded over legs (latest snapshot): {len(L)}, weeks {W[0]}-{W[-1]}")

def row(name, S, k="sh"):
    if not S: return None
    n = len(S); hit = sum(x["y"] for x in S) / n; s = sum(x[k] for x in S) / n; b = sum(x["bk"] for x in S) / n; rw = sum(x["raw"] for x in S) / n
    se = math.sqrt(max(hit * (1 - hit), 1e-6) / n)
    lls = sum(ll1(x[k], x["y"]) for x in S) / n; llb = sum(ll1(x["bk"], x["y"]) for x in S) / n
    print(f"  {name:24s} n={n:5d}  raw {100*rw:5.1f}  shown {100*s:5.1f}  FanDuel {100*b:5.1f}  hit {100*hit:5.1f} (+-{100*se:3.1f})  shown-hit {100*(s-hit):+5.1f}"
          f"  logloss shown {lls:.4f} FanDuel {llb:.4f} {'shown better' if lls < llb else 'FanDuel better'}")
    return dict(n=n, hit=hit, shown=s, book=b, se=se, lls=lls, llb=llb)

def band_of(x):
    if x["ratio"] is None: return None
    for lo, hi in BANDS:
        if lo <= x["ratio"] < hi: return (lo, hi)
    return None

print("\n1. Over rungs at or above the projection: shown and FanDuel against the hit rate, by line / projection")
OUT = {}
for m in RATIO_MKTS:
    S = [x for x in L if x["m"] == m]
    print(f" {m}")
    row("all rungs", S)
    row("under the projection", [x for x in S if x["ratio"] is not None and x["ratio"] < 1.0])
    for lo, hi in BANDS:
        nm = f"{lo:.2f}-{hi:.2f}x" if hi < 99 else f"{lo:.2f}x and over"
        OUT[(m, lo)] = row(nm, [x for x in S if band_of(x) == (lo, hi)])

print("\n2. Shown minus hit rate in points, week by week (rungs 1.15x and over; n in brackets)")
for m in RATIO_MKTS:
    cells = []
    for w in W:
        S = [x for x in L if x["m"] == m and x["w"] == w and x["ratio"] is not None and x["ratio"] >= 1.15]
        if len(S) >= 15: cells.append(f"W{w} {100*(sum(x['sh'] for x in S)-sum(x['y'] for x in S))/len(S):+5.1f} ({len(S)})")
    print(f"  {m:16s} " + "  ".join(cells))

print("\n3. Plus money (+150 or longer) with the shown % 5+ points over FanDuel - the Model's Best pool")
P = [x for x in L if x["od"] is not None and x["od"] >= 150 and x["sh"] - x["bk"] >= 0.05]
row("all markets", P)
for m in sorted({x["m"] for x in P}): row(m, [x for x in P if x["m"] == m])
for lo, hi in BANDS:
    row(f"yards/catches {lo:.2f}x" + ("+" if hi > 99 else f"-{hi:.2f}x"), [x for x in P if band_of(x) == (lo, hi)])
def roi(S): return sum((x["od"] / 100.0 if x["y"] else -1.0) for x in S) / len(S) if S else 0
print(f"  return per 1u at FanDuel's price: {100*roi(P):+.1f}% on {len(P)} legs; by week: " +
      "  ".join(f"W{w} {100*roi([x for x in P if x['w']==w]):+.0f}% ({len([x for x in P if x['w']==w])})" for w in W))

print("\n4. Extreme games, one row per player-week-market (actual against projection)")
seen = {}
for x in L:
    if x["m"] not in RATIO_MKTS or x["act"] is None or not x["pj"]: continue
    seen.setdefault((x["w"], x["pl"], x["m"]), []).append(x)
for m in RATIO_MKTS:
    G = [(k, rs) for k, rs in seen.items() if k[2] == m]
    if not G: continue
    msg = []
    for mult in (1.5, 2.0):
        reached = sum(1 for k, rs in G if rs[0]["act"] >= mult * rs[0]["pj"])
        # the ladder's own chance at that rung, where a rung sat within 5% of mult x projection
        near = [(r, k) for k, rs in G for r in rs if r["ratio"] is not None and abs(r["ratio"] - mult) <= 0.05 * mult]
        if near:
            sh = sum(r["sh"] for r, k in near) / len(near); rw = sum(r["raw"] for r, k in near) / len(near)
            bk = sum(r["bk"] for r, k in near) / len(near); ht = sum(r["y"] for r, k in near) / len(near)
            msg.append(f"{mult:.1f}x: reached {100*reached/len(G):4.1f}% of {len(G)} player-weeks; where priced ({len(near)} rungs) raw {100*rw:4.1f} shown {100*sh:4.1f} FanDuel {100*bk:4.1f} hit {100*ht:4.1f}")
        else:
            msg.append(f"{mult:.1f}x: reached {100*reached/len(G):4.1f}% of {len(G)} player-weeks; no rung priced near it")
    zero = sum(1 for k, rs in G if rs[0]["act"] <= 0.25 * rs[0]["pj"])
    print(f"  {m:16s} " + " | ".join(msg) + f" | at or under 0.25x: {100*zero/len(G):4.1f}%")

print("\n5. A tail cut, leave-one-week-out: half the bias measured on the other weeks taken off the shown % in each band (1.15x and over)")
for m in RATIO_MKTS:
    wins = 0; tested = 0; base_t = cut_t = 0.0; n_t = 0; res = []
    for w in W:
        test = [x for x in L if x["m"] == m and x["w"] == w and x["ratio"] is not None and x["ratio"] >= 1.15]
        if len(test) < 20: continue
        train = [x for x in L if x["m"] == m and x["w"] != w and x["ratio"] is not None and x["ratio"] >= 1.15]
        bias = {}
        for lo, hi in BANDS[1:]:
            T = [x for x in train if lo <= x["ratio"] < hi]
            bias[lo] = 0.5 * (sum(x["sh"] - x["y"] for x in T) / len(T)) if len(T) >= 30 else 0.0
        b0 = sum(ll1(x["sh"], x["y"]) for x in test) / len(test)
        b1 = sum(ll1(min(0.99, max(0.01, x["sh"] - next((bias[lo] for lo, hi in BANDS[1:] if lo <= x["ratio"] < hi), 0.0))), x["y"]) for x in test) / len(test)
        tested += 1; wins += b1 < b0; base_t += b0 * len(test); cut_t += b1 * len(test); n_t += len(test); res.append(f"W{w} {b0 - b1:+.4f}")
    if tested:
        print(f"  {m:16s} better in {wins} of {tested} held-out weeks; pooled log loss {base_t/n_t:.4f} -> {cut_t/n_t:.4f} on {n_t} legs  [{'  '.join(res)}]")
