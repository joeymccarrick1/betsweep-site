"""Does a recent swing in a pass catcher's target share show up in his legs? (12/1, roadmap Model work step 4.)
research/nfl_chain_audit.py: on held-out weeks a receiver whose target share over his last three games sat ABOVE his season share
finished under his projection, and one whose share had dipped finished over it (slope about -98 yards per unit of share, 7 of 8 weeks).
Here: every graded frozen receiving-yards and receptions leg, Weeks 6-12, by that swing - what the site showed against what hit -
and a held-out test of moving the shown chance with it.   python3 research/usage_trend_legs.py LEGSNAPS.json NFLVERSE_DIR"""
import csv, json, math, re, sys, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import calib
def norm(n): return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(n).lower()))
def f(x):
    try: return float(x)
    except Exception: return None
W = collections.defaultdict(list)
for r in csv.DictReader(open(f"{sys.argv[2]}/stats_player_week_2026.csv", encoding="utf-8")):
    if r.get("season_type") == "REG" and r.get("position") in ("WR", "TE", "RB"): W[norm(r["player_display_name"])].append((int(r["week"]), f(r.get("target_share")), r["position"]))
def swing(k, w):
    b = sorted([g for g in W.get(k, []) if g[0] < w and g[1] is not None])
    if len(b) < 4: return None
    return sum(g[1] for g in b[-3:]) / 3 - sum(g[1] for g in b) / len(b), b[-1][2]
V = json.load(open(sys.argv[1]))["values"]; H = V[0]; I = {h: i for i, h in enumerate(H)}; L = []
for r in V[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Market"]] not in ("Receiving Yards", "Receptions") or r[I["Result"]] not in ("HIT", "MISS"): continue
    try:
        raw = float(r[I["Raw model %"]] or r[I["Model % (hist-adj)"]]); bk = float(r[I["Book implied %"]]); ln = float(r[I["Line (X+)"]]) if r[I["Line (X+)"]] else None; pj = float(r[I["Projection"]]) if r[I["Projection"]] else None
        s = swing(norm(r[I["Player"]]), int(r[I["Week"]]))
        if s is None: continue
        L.append({"w": int(r[I["Week"]]), "m": r[I["Market"]], "pl": r[I["Player"]], "pos": s[1], "sw": s[0], "bk": bk, "sh": calib.shown(raw, bk, r[I["Market"]], line=ln, proj=pj), "y": 1 if r[I["Result"]] == "HIT" else 0,
                  "o": float(r[I["FanDuel odds"]]), "near": (ln is not None and pj and 0.6 <= ln / pj <= 1.1)})
    except Exception: pass
def ll(S, g): return -sum(math.log(min(max(g(x), 1e-4), 1 - 1e-4)) if x["y"] else math.log(min(max(1 - g(x), 1e-4), 1 - 1e-4)) for x in S) / len(S)
print(f"legs with a target-share history: {len(L)} ({len({(x['w'], x['pl']) for x in L})} player-weeks), weeks {sorted({x['w'] for x in L})}")
for mk in ("Receiving Yards", "Receptions"):
    S = [x for x in L if x["m"] == mk]; q = sorted(x["sw"] for x in S); c1, c2 = q[len(q) // 3], q[2 * len(q) // 3]
    print(f"  {mk}: share swing cuts at {c1:+.3f} and {c2:+.3f}")
    for lab, T in (("share DOWN lately", [x for x in S if x["sw"] < c1]), ("steady", [x for x in S if c1 <= x["sw"] < c2]), ("share UP lately", [x for x in S if x["sw"] >= c2])):
        wk = sorted({x["w"] for x in T}); gaps = [100 * (sum(x["y"] for x in T if x["w"] == w) - sum(x["sh"] for x in T if x["w"] == w)) / max(1, sum(1 for x in T if x["w"] == w)) for w in wk]
        print(f"     {lab:18s} n={len(T):4d} shown {100*sum(x['sh'] for x in T)/len(T):5.1f} hit {100*sum(x['y'] for x in T)/len(T):5.1f} | price {100*sum(x['bk'] for x in T)/len(T):5.1f} | units at the price {100*sum((x['o']/100 if x['o']>0 else 100/-x['o']) if x['y'] else -1 for x in T)/len(T):+5.1f}% a leg | hit minus shown by week {' '.join(f'{g:+.0f}' for g in gaps)}")
print("== moving the shown chance by b x swing (log-odds), b fitted on the other weeks; one player-week counts once in the fit weight is not applied (legs of a player move together, so read the weeks, not the n)")
def lg(p): return math.log(p / (1 - p))
for mk in ("Receiving Yards", "Receptions"):
    S = [x for x in L if x["m"] == mk]; wk = sorted({x["w"] for x in S}); a = b_ = 0.0; better = 0; picks = []; G = [0, -1, -2, -3, -4, -6, -8]
    for w in wk:
        tr = [x for x in S if x["w"] != w]; te = [x for x in S if x["w"] == w]
        b = min(G, key=lambda g: ll(tr, lambda x: 1 / (1 + math.exp(-(lg(x["sh"]) + g * x["sw"]))))); picks.append(b)
        l0, l1 = ll(te, lambda x: x["sh"]) * len(te), ll(te, lambda x: 1 / (1 + math.exp(-(lg(x["sh"]) + b * x["sw"])))) * len(te); a += l0; b_ += l1; better += l1 < l0 - 1e-9
    print(f"  {mk:16s} n={len(S)} now {a/len(S):.4f} -> {b_/len(S):.4f} ({(b_-a)/len(S):+.4f}), better in {better} of {len(wk)} weeks; slope picked each fold {picks}")
