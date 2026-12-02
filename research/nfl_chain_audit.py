"""NFL projection chain audit, steps 4 and 5 of the roadmap's Model work (12/1).

Data: the sheet's frozen pre-kickoff projections ('V2 - Projection Snapshots', Weeks 5-12, pulled to snapshots.json), the sheet's
game log (in/gamelog.json), and nflverse's public weekly player stats and snap counts for 2026 (github.com/nflverse/nflverse-data
releases: stats_player_week_2026.csv, snap_counts_2026.csv).

  A. What the whole chain adds: the frozen projection against three plain baselines made from the game log before that week -
     season average, last-four average, and half of each.
  B. Inputs the chain does not use (air-yards share, WOPR, depth of target, snap-share rises, target-share and carry-share trend):
     each alone, as a straight-line correction to the projection fitted on the other weeks and scored on the held-out week.
     Kept only if the held-out miss drops in most weeks.
  C. Touchdowns: projected against scored, by position and by size of projection; the chance of a touchdown the projection implies
     against how often one came, beside the player's own season rate.

python3 research/nfl_chain_audit.py SNAPSHOTS.json GAMELOG.json NFLVERSE_DIR"""
import csv, json, math, re, sys, collections, statistics as st

def norm(n): return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(n).lower()))
def f(x):
    try: return float(x)
    except Exception: return None

snap = json.load(open(sys.argv[1])); H = snap[0]; I = {h: i for i, h in enumerate(H)}
S = []
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE" or r[I["Has Stat Row"]] != "TRUE": continue
    S.append({"w": int(r[I["Week"]]), "pos": r[I["Pos"]], "pl": r[I["Player"]], "k": norm(r[I["Player"]]), "tm": r[I["Team"]],
              "p": {"pass": f(r[I["Proj Pass Yds"]]), "rush": f(r[I["Proj Rush Yds"]]), "rec": f(r[I["Proj Rec"]]), "recy": f(r[I["Proj Rec Yds"]]),
                    "ptd": f(r[I["Proj Pass TD"]]), "rtd": f(r[I["Proj Rush TD"]]), "ctd": f(r[I["Proj Rec TD"]]), "fp": f(r[I["Proj Fantasy Pts"]])},
              "a": {"pass": f(r[I["Act Pass Yds"]]), "rush": f(r[I["Act Rush Yds"]]), "rec": f(r[I["Act Rec"]]), "recy": f(r[I["Act Rec Yds"]]),
                    "ptd": f(r[I["Act Pass TD"]]), "rtd": f(r[I["Act Rush TD"]]), "ctd": f(r[I["Act Rec TD"]]), "fp": f(r[I["Act Fantasy Pts"]])}})
print(f"frozen player-weeks with a stat row: {len(S)}; weeks {sorted({x['w'] for x in S})}")

# ---- the game log before each week: season and last-four averages
G = json.load(open(sys.argv[2]))["values"]; gh = {h: i for i, h in enumerate(G[0])}
LOG = collections.defaultdict(list)
for r in G[1:]:
    r = r + [""] * (len(G[0]) - len(r))
    if not str(r[gh["Week"]]).isdigit(): continue
    LOG[norm(r[gh["Player"]])].append({"w": int(r[gh["Week"]]), "pass": f(r[gh["Pass Yds"]]) or 0, "rush": f(r[gh["Rush Yds"]]) or 0, "rec": f(r[gh["Receptions"]]) or 0, "recy": f(r[gh["Rec Yds"]]) or 0,
                                       "ptd": f(r[gh["Pass TD"]]) or 0, "rtd": f(r[gh["Rush TD"]]) or 0, "ctd": f(r[gh["Rec TD"]]) or 0, "tgt": f(r[gh["Targets"]]) or 0, "car": f(r[gh["Rush Att"]]) or 0, "att": f(r[gh["Pass Att"]]) or 0})
def before(k, w): return sorted([g for g in LOG.get(k, []) if g["w"] < w], key=lambda g: g["w"])

print("\n== A. the frozen projection against plain baselines (average miss; same player-weeks; 3+ earlier games)")
for stat, lab, poss, floor in (("pass", "Passing yards", ("QB",), 100), ("rush", "Rushing yards", ("RB",), 15), ("recy", "Receiving yards", ("WR", "TE", "RB"), 15), ("rec", "Receptions", ("WR", "TE", "RB"), 1.5)):
    rows = []
    for x in S:
        if x["pos"] not in poss or x["p"][stat] is None or x["a"][stat] is None or x["p"][stat] < floor: continue
        b = before(x["k"], x["w"])
        if stat == "pass": b = [g for g in b if g["att"] >= 10]
        if len(b) < 3: continue
        sa = sum(g[stat] for g in b) / len(b); l4 = sum(g[stat] for g in b[-4:]) / len(b[-4:])
        rows.append((x["w"], x["p"][stat], sa, l4, (sa + l4) / 2, x["a"][stat]))
    if not rows: continue
    m = lambda j: sum(abs(r[j] - r[5]) for r in rows) / len(rows)
    wk = sorted({r[0] for r in rows}); wins = {j: sum(1 for w in wk if sum(abs(r[1] - r[5]) for r in rows if r[0] == w) < sum(abs(r[j] - r[5]) for r in rows if r[0] == w)) for j in (2, 3, 4)}
    print(f"  {lab:16s} n={len(rows):4d} model {m(1):6.2f} | season avg {m(2):6.2f} ({100*(1-m(1)/m(2)):+.1f}%, model ahead {wins[2]} of {len(wk)} wks) | last four {m(3):6.2f} ({100*(1-m(1)/m(3)):+.1f}%, {wins[3]}/{len(wk)}) | half and half {m(4):6.2f} ({100*(1-m(1)/m(4)):+.1f}%, {wins[4]}/{len(wk)})")

# ---- nflverse 2026: usage before each week
ND = sys.argv[3]; W = collections.defaultdict(list)
for r in csv.DictReader(open(f"{ND}/stats_player_week_2026.csv", encoding="utf-8")):
    if r.get("season_type") != "REG": continue
    g = lambda c: f(r.get(c)) or 0.0
    W[norm(r["player_display_name"])].append({"w": int(r["week"]), "tgt": g("targets"), "ts": f(r.get("target_share")), "ays": f(r.get("air_yards_share")), "wopr": f(r.get("wopr")), "ay": g("receiving_air_yards"),
                                              "car": g("carries"), "rec": g("receptions"), "recy": g("receiving_yards"), "yac": g("receiving_yards_after_catch"), "tm": r["team"]})
TC = collections.defaultdict(float)                        # team carries by week, for carry share
for k, L in W.items():
    for g in L: TC[(g["tm"], g["w"])] += g["car"]
SN = collections.defaultdict(list)
for r in csv.DictReader(open(f"{ND}/snap_counts_2026.csv", encoding="utf-8")):
    if r.get("game_type") != "REG": continue
    SN[norm(r["player"])].append({"w": int(r["week"]), "pct": f(r.get("offense_pct")) or 0.0})
print(f"\nnflverse 2026: weeks {sorted({g['w'] for L in W.values() for g in L})[-1]} in the weekly file, {len(W)} players; snap counts for {len(SN)} players")

def avg(v): v = [x for x in v if x is not None]; return sum(v) / len(v) if v else None
def feats(x):
    b = sorted([g for g in W.get(x["k"], []) if g["w"] < x["w"]], key=lambda g: g["w"]); s = sorted([g for g in SN.get(x["k"], []) if g["w"] < x["w"]], key=lambda g: g["w"])
    if len(b) < 3: return None
    F = {}; l3 = b[-3:]
    ts, tl = avg([g["ts"] for g in b]), avg([g["ts"] for g in l3]); ay, al = avg([g["ays"] for g in b]), avg([g["ays"] for g in l3]); wo, wl = avg([g["wopr"] for g in b]), avg([g["wopr"] for g in l3])
    tg = sum(g["tgt"] for g in b)
    if ts is not None and tl is not None: F["target share, last 3 minus season"] = tl - ts
    if ay is not None and ts is not None: F["air-yards share minus target share (season)"] = ay - ts
    if al is not None and ay is not None: F["air-yards share, last 3 minus season"] = al - ay
    if wl is not None and wo is not None: F["WOPR, last 3 minus season"] = wl - wo
    if tg >= 8: F["depth of target (air yards per target, season)"] = sum(g["ay"] for g in b) / tg
    rc = sum(g["rec"] for g in b)
    if rc >= 6: F["yards after catch per reception (season)"] = sum(g["yac"] for g in b) / rc
    cs = [g["car"] / TC[(g["tm"], g["w"])] for g in b if TC[(g["tm"], g["w"])] > 0]
    if len(cs) >= 3: F["carry share, last 3 minus season"] = sum(cs[-3:]) / 3 - sum(cs) / len(cs)
    if len(s) >= 3:
        sp, s2 = sum(g["pct"] for g in s) / len(s), sum(g["pct"] for g in s[-2:]) / 2
        F["snap share, last 2 minus season"] = s2 - sp; F["snap share RISE only (last 2 minus season, floored at 0)"] = max(0.0, s2 - sp); F["snap share level, last 2"] = s2
    return F

def lowo(rows):
    """rows: (week, projection, feature, actual). Leave one week out: residual = a + b x feature, fitted on the other weeks."""
    wk = sorted({r[0] for r in rows}); base = new = 0.0; better = 0; bs = []
    for w in wk:
        tr = [r for r in rows if r[0] != w]; te = [r for r in rows if r[0] == w]
        xs = [r[2] for r in tr]; ys = [r[3] - r[1] for r in tr]; mx, my = sum(xs) / len(xs), sum(ys) / len(ys); vx = sum((v - mx) ** 2 for v in xs)
        b = sum((xs[i] - mx) * (ys[i] - my) for i in range(len(xs))) / vx if vx > 0 else 0.0; a = my - b * mx; bs.append(b)
        e0 = sum(abs(r[1] - r[3]) for r in te); e1 = sum(abs(r[1] + a + b * r[2] - r[3]) for r in te); e00 = sum(abs(r[1] + my - r[3]) for r in te)   # e00: the constant alone, so a feature is not credited for fixing plain bias
        base += e00; new += e1; better += e1 < e00 - 1e-9
    n = len(rows); return base / n, new / n, better, len(wk), st.mean(bs)

print("\n== B. inputs the chain does not use, one at a time (held-out week; the comparison already has the plain bias taken off)")
for stat, lab, poss, floor in (("recy", "Receiving yards", ("WR", "TE"), 15), ("rec", "Receptions", ("WR", "TE"), 1.5), ("rush", "Rushing yards", ("RB",), 15), ("recy", "RB receiving yards", ("RB",), 8)):
    X = [(x, feats(x)) for x in S if x["pos"] in poss and x["p"][stat] is not None and x["a"][stat] is not None and x["p"][stat] >= floor]
    X = [(x, F) for x, F in X if F]
    names = sorted({k for _, F in X for k in F})
    print(f"  {lab}: {len(X)} player-weeks matched to nflverse")
    for nm in names:
        if stat == "rush" and not any(t in nm for t in ("carry", "snap")): continue
        if stat != "rush" and "carry" in nm: continue
        rows = [(x["w"], x["p"][stat], F[nm], x["a"][stat]) for x, F in X if nm in F]
        if len(rows) < 150: continue
        b0, b1, better, nw, slope = lowo(rows)
        print(f"     {nm:58s} n={len(rows):4d} miss {b0:6.3f} -> {b1:6.3f} ({100*(1-b1/b0):+.2f}%), better in {better} of {nw} weeks, slope {slope:+.2f}")

print("\n== C. touchdowns: projected against scored")
for pos, keys, lab in (("QB", ("ptd",), "QB passing TDs"), ("QB", ("rtd",), "QB rushing TDs"), ("RB", ("rtd", "ctd"), "RB rushing + receiving TDs"), ("WR", ("ctd",), "WR receiving TDs"), ("TE", ("ctd",), "TE receiving TDs")):
    R = [(x, sum(x["p"][k] or 0 for k in keys), sum(x["a"][k] or 0 for k in keys)) for x in S if x["pos"] == pos and all(x["p"][k] is not None and x["a"][k] is not None for k in keys)]
    if not R: continue
    pj, ac = sum(r[1] for r in R), sum(r[2] for r in R)
    line = f"  {lab:28s} n={len(R):4d} projected {pj:6.1f} scored {ac:5.0f} ({100*(pj/ac-1):+.0f}%)"
    if keys != ("ptd",):
        # chance of at least one: 1 - exp(-projected); the player's own season rate before that week, shrunk with 4 games at the position's rate
        prior = ac / len(R); bm = bb = 0.0; n = 0; cal = collections.defaultdict(lambda: [0, 0.0, 0])
        for x, lam, a in R:
            b = before(x["k"], x["w"])
            own = (sum(sum(g[k] for k in keys) for g in b) + 4 * prior) / (len(b) + 4)
            p, q, y = 1 - math.exp(-lam), 1 - math.exp(-own), 1 if a >= 1 else 0
            bm += (p - y) ** 2; bb += (q - y) ** 2; n += 1
            c = cal[min(4, int(p / 0.1))]; c[0] += 1; c[1] += p; c[2] += y
        line += f" | chance of a TD: miss score model {bm/n:.4f} v own shrunk rate {bb/n:.4f} ({100*(1-bm/bb):+.1f}%)"
        print(line); print("       said / happened by band: " + "  ".join(f"{100*c[1]/c[0]:.0f}%/{100*c[2]/c[0]:.0f}% (n{c[0]})" for _, c in sorted(cal.items())))
        wk = sorted({x["w"] for x, _, _ in R}); print("       by week, projected/scored: " + " ".join(f"W{w} {sum(r[1] for r in R if r[0]['w']==w):.0f}/{sum(r[2] for r in R if r[0]['w']==w):.0f}" for w in wk))
    else:
        b = [(x, lam, a, before(x["k"], x["w"])) for x, lam, a in R]; b = [(lam, a, [g for g in h if g["att"] >= 10]) for x, lam, a, h in b]; b = [(lam, a, sum(g["ptd"] for g in h) / len(h)) for lam, a, h in b if len(h) >= 3]
        print(line + f" | average miss model {sum(abs(l-a) for l,a,_ in b)/len(b):.3f} v season avg {sum(abs(s-a) for _,a,s in b)/len(b):.3f} (n{len(b)})")

# ---- D. the receiving-touchdown budget: a team's projected receiving TDs against its quarterback's projected passing TDs
print("\n== D. receiving touchdowns against the team's passing touchdowns (every receiving TD is a passing TD)")
TW = collections.defaultdict(lambda: {"pass": 0.0, "rec": 0.0, "rows": []}); ALLR = []
for r in snap[1:]:
    r = r + [""] * (len(H) - len(r))
    if r[I["Snapshot Type"]] != "FROZEN PRE-KICKOFF" or r[I["Latest Snapshot"]] != "TRUE": continue
    k = (int(r[I["Week"]]), r[I["Team"]]); pos = r[I["Pos"]]
    if pos == "QB": TW[k]["pass"] += f(r[I["Proj Pass TD"]]) or 0.0
    elif pos in ("WR", "TE", "RB"):
        lam = f(r[I["Proj Rec TD"]]) or 0.0; TW[k]["rec"] += lam
        if r[I["Has Stat Row"]] == "TRUE" and f(r[I["Act Rec TD"]]) is not None: TW[k]["rows"].append((pos, lam, f(r[I["Act Rec TD"]])))
tw = {k: v for k, v in TW.items() if v["pass"] > 0 and v["rec"] > 0}
tp, tr = sum(v["pass"] for v in tw.values()), sum(v["rec"] for v in tw.values()); act = sum(a for v in tw.values() for _, _, a in v["rows"])
print(f"  {len(tw)} team-weeks: passing TDs projected {tp:.0f}; receiving TDs projected for the listed WR, TE and RB {tr:.0f} ({tr/tp:.2f} of the passing number; above it in {100*sum(1 for v in tw.values() if v['rec'] > v['pass'])/len(tw):.0f}% of team-weeks); scored by the listed players who played {act:.0f}")
def score(fn):
    n = b = 0; pj = ac = 0.0; ll = 0.0
    for k, v in tw.items():
        s = fn(v)
        for pos, lam, a in v["rows"]:
            if pos == "RB": continue
            l2 = max(1e-4, lam * s); p = 1 - math.exp(-l2); y = 1 if a >= 1 else 0
            b += (p - y) ** 2; n += 1; pj += l2; ac += a; ll += l2 - a * math.log(l2)          # Poisson deviance up to a constant
    return n, pj, ac, b / n, ll / n
for lab, fn in (("as projected", lambda v: 1.0), ("every WR/TE x 0.84", lambda v: 0.84), ("team budget: receiving TDs scaled so they add to 0.90 x the passing number, when they are over it", lambda v: min(1.0, 0.90 * v["pass"] / v["rec"])),
                ("team budget at 1.00 x", lambda v: min(1.0, 1.00 * v["pass"] / v["rec"])), ("team budget, always scaled to 0.90 x (up as well as down)", lambda v: 0.90 * v["pass"] / v["rec"])):
    n, pj, ac, br, ll = score(fn)
    print(f"  {lab:95s} WR+TE n={n} projected {pj:6.1f} scored {ac:.0f} ({100*(pj/ac-1):+.0f}%) | miss score {br:.4f} | Poisson loss {ll:.4f}")
