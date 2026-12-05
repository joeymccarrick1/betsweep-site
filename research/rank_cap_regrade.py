"""12/5: the defense-rank tab read the game log only to sheet row 3000 (mid-Week 9) until 12/5 1:45 AM. What the matchup checks saw for
the slips we logged in Weeks 10-12, against what the log really said, and how those legs did.

Shown = ranks from the log's first 2,999 data rows (sheet rows 2-3000), the window the tab's formulas read. True = the whole log.
Season: weeks before the slip's week; last 3: the three weeks before it. Rule (flags.py): soft = season #1-6 and last 3 #1-12 (or none);
tough = season #27-32 and last 3 #20-32 (or none); 1 = allows the most. Each leg is judged on its own stat's column.

    python3 research/rank_cap_regrade.py <sliplog.json> [IN]"""
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import rank_check as RC
SL = sys.argv[1]; IN = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "in")
log = RC.vals(os.path.join(IN, "gamelog.json"))[1:]
log = [r for r in log if not any(str(c).startswith("PLAYED, NO STATS") for c in r)]
teams = sorted({r[4] for r in log if len(r) > 4 and r[4]})
CAP = 2999
COL = {c: i for i, c in enumerate(RC.COLS)}
H = {"pass yds": "Pass Yds", "rush yds": "Rush Yds", "rec yds": "Rec Yds", "rec": "Receptions"}
GL = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQ")}
STATCOL = {"pass yds": "H", "rush yds": "L", "rec yds": "P", "rec": "O"}
def num(x):
    try: return float(str(x).replace(",", ""))
    except Exception: return 0.0
def norm(s): return re.sub(r"\s+", " ", re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", re.sub(r"[.']", "", str(s)).strip().lower())).strip()
byweek = collections.defaultdict(dict)
for r in log:
    try: byweek[int(num(r[0]))][norm(r[1])] = r
    except Exception: pass
rk = {}
def ranks(W):
    if W not in rk:
        rk[W] = {"shown": (RC.ranks(log[:CAP], teams, 1, W), RC.ranks(log[:CAP], teams, W - 3, W)),
                 "true": (RC.ranks(log, teams, 1, W), RC.ranks(log, teams, W - 3, W))}
    return rk[W]
def verdict(r, r3):
    if r is None: return ""
    if r <= 6 and (r3 is None or r3 <= 12): return "soft"
    if r >= 27 and (r3 is None or r3 >= 20): return "tough"
    return ""
def col_for(pos, stat):
    if stat == "td": return {"QB": "QB Rush TD", "RB": "RB Rush TD", "WR": "WR Rec TD", "TE": "TE Rec TD"}.get(pos)
    c = f"{pos} {H[stat]}"
    return c if c in COL else None
j = json.load(open(SL)); rows = j["values"] if isinstance(j, dict) else j
legs = {}
pat = re.compile(r"^(?P<n>.+?)\s+(?:(?P<t>\d+(?:\.\d+)?)\+\s*(?P<s>pass yds|rush yds|rec yds|receiving yds|rec|receptions|catches)|(?P<td>ATD|anytime TD|TD))\b", re.I)
unparsed = collections.Counter()
pat2 = re.compile(r"^(?P<n>.+?)\s+(?P<s>Passing Yards|Receiving Yards|Rushing Yards|Receptions)\s+(?P<t>\d+(?:\.\d+)?)\+", re.I)       # "Dak Prescott Passing Yards 250+ (-150)"
MK2 = {"passing yards": "pass yds", "receiving yards": "rec yds", "rushing yards": "rush yds", "receptions": "rec"}
for r in rows:
    if len(r) < 5 or str(r[1]).strip() not in ("10", "11", "12"): continue
    W = int(r[1])
    for l in re.split(r"\s*\|\s*", r[4]):
        m = pat.match(l.strip()); m2 = None if m else pat2.match(l.strip())
        if not m and not m2: unparsed[l.split(" ")[0]] += 1; continue
        if m: name = norm(m.group("n")); stat = "td" if m.group("td") else {"receiving yds": "rec yds", "receptions": "rec", "catches": "rec"}.get(m.group("s").lower(), m.group("s").lower())
        else: name = norm(m2.group("n")); stat = MK2[m2.group("s").lower()]; m = m2
        g = byweek[W].get(name)
        if g is None:
            hits = [v for k, v in byweek[W].items() if k.split(" ")[-1] == name.split(" ")[-1]]
            g = hits[0] if len(hits) == 1 else None
        if g is None: unparsed["(no game-log row) " + name] += 1; continue
        t = float(m.group("t")) if ("t" in m.groupdict() and m.group("t")) else 1.0
        if stat == "td": got = num(g[GL["M"]]) + num(g[GL["Q"]])
        else: got = num(g[GL[STATCOL[stat]]])
        legs[(W, g[1], stat, t)] = {"W": W, "n": g[1], "pos": g[3], "opp": g[4], "stat": stat, "t": t, "hit": got >= t}
print(f"{len(legs)} different legs in Weeks 10-12 found in the game log; not read: {sum(unparsed.values())} (game lines and the like)")
out = collections.defaultdict(lambda: [0, 0]); changed = []; by_true = collections.defaultdict(lambda: [0, 0]); by_shown = collections.defaultdict(lambda: [0, 0])
for k, L in legs.items():
    c = col_for(L["pos"], L["stat"])
    if not c or L["opp"] not in teams: continue
    R = ranks(L["W"]); i = COL[c]
    s, s3 = R["shown"][0][L["opp"]][i], R["shown"][1][L["opp"]][i]
    t_, t3 = R["true"][0][L["opp"]][i], R["true"][1][L["opp"]][i]
    if RC.degenerate(R["shown"][1]): s3 = None          # the pages drop a last-3 block that cannot be a ranking (12/5 guard); before it they showed it
    vs, vt = verdict(s, s3), verdict(t_, t3)
    L.update(col=c, shown=(s, s3), true=(t_, t3), vs=vs, vt=vt)
    out[(L["W"], vs or "-", vt or "-")][0 if L["hit"] else 1] += 1
    if vs != vt: changed.append(L)
    third = lambda r: "soft third (#1-11)" if r <= 11 else "middle (#12-21)" if r <= 21 else "tough third (#22-32)"
    by_true[third(t_)][0 if L["hit"] else 1] += 1; by_shown[third(s)][0 if L["hit"] else 1] += 1
for W in (10, 11, 12):
    R = ranks(W); d = sum(1 for tm in teams for i in range(15) if R["shown"][0][tm][i] != R["true"][0][tm][i]); d3 = sum(1 for tm in teams for i in range(15) if R["shown"][1][tm][i] != R["true"][1][tm][i])
    print(f"Week {W}: season ranks wrong in {d} of {len(teams) * 15} cells, last-3 in {d3}; shown last-3 block degenerate: {RC.degenerate(R['shown'][1])}")
print("\nlegs by verdict shown -> true: hit-miss")
for k in sorted(out): print(f"  Week {k[0]}  shown {k[1]:5s} true {k[2]:5s}  {out[k][0]}-{out[k][1]}")
print("\nby the opponent's season rank on the leg's stat (Weeks 10-12):")
for lab in ("soft third (#1-11)", "middle (#12-21)", "tough third (#22-32)"):
    a, b = by_shown[lab], by_true[lab]
    print(f"  {lab:22s} as shown {a[0]}-{a[1]} ({a[0] / max(1, sum(a)) * 100:.0f}%)   as it really was {b[0]}-{b[1]} ({b[0] / max(1, sum(b)) * 100:.0f}%)")
print(f"\n{len(changed)} legs whose matchup verdict was wrong on the page:")
for L in sorted(changed, key=lambda x: (x["W"], x["n"])):
    print(f"  W{L['W']} {L['n']} {L['t']:g}+ {L['stat']} vs {L['opp']} ({L['col']}): shown {L['vs'] or 'neutral'} #{L['shown'][0]}/L3 {L['shown'][1]}, really {L['vt'] or 'neutral'} #{L['true'][0]}/L3 #{L['true'][1]} - {'HIT' if L['hit'] else 'miss'}")
