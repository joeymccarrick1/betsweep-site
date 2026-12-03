"""zerostat.py tests - a frozen leg on a player who played and recorded nothing is graded at zero (owner 12/3 1:44 AM).

Unit (a scratch folder, made-up rows): an over on a player with offensive snaps and no stat row -> MISS, Actual 0, -1 unit, Brier p^2,
"PLAYED, NO STATS"; an under -> HIT at the price; a player with no offensive snaps (inactive, special teams only) is left "NO STAT ROW";
a namesake on another team is left alone; a row that already has a grade is never touched; a second run changes nothing; the slip
grader reads such a player as zeros and still leaves a player who did not play pending.
On a build (IN = the build's in/, SITE = the built site): no latest "NO STAT ROW" leg is left on a player the snap counts show with
offensive snaps for his team that week; the season page's leg record is the one in/legsnaps.json gives.
  IN=<build in/> SITE=<built site> python3 tests/zerostat.py
"""
import csv, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
IN = os.environ.get("IN") or os.path.join(HERE, "in"); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)

COLS = ['Week', 'Frozen At', 'Player', 'Market', 'Line (X+)', 'FanDuel odds', 'Team', 'Opp', 'Status', 'Projection', 'Season avg', 'Games', 'Model % (hist-adj)', 'Fair odds',
        'Book implied %', 'Edge', 'Verdict', 'Warnings', 'Game', 'Kickoff (CT)', 'Raw model %', 'Has stat row', 'Actual', 'Result', 'Units (1u)', 'Brier', 'Key', 'Latest Snapshot']
def row(w, pl, m, ln, odds, tm, p, res="NO STAT ROW", has="FALSE"):
    r = [""] * len(COLS); H = {c: i for i, c in enumerate(COLS)}
    for k, v in (("Week", w), ("Player", pl), ("Market", m), ("Line (X+)", ln), ("FanDuel odds", odds), ("Team", tm), ("Model % (hist-adj)", p), ("Result", res), ("Has stat row", has), ("Latest Snapshot", "TRUE"), ("Status", "ACTIVE")):
        r[H[k]] = v
    return r
tmp = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(tmp, "in")); shutil.copy(os.path.join(HERE, "zerostat.py"), tmp); shutil.copy(os.path.join(HERE, "slipgrade.py"), tmp)
    with open(os.path.join(tmp, "in", "snap_counts_2026.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["game_id", "season", "game_type", "week", "player", "position", "team", "opponent", "offense_snaps", "offense_pct", "st_snaps"])
        w.writerow(["x", 2026, "REG", 12, "Ryan Flournoy", "WR", "DAL", "PHI", 55, 0.71, 0])
        w.writerow(["x", 2026, "REG", 12, "Special Teamer", "WR", "DAL", "PHI", 0, 0, 20])
        w.writerow(["x", 2026, "REG", 12, "Same Name", "TE", "NYJ", "NE", 30, 0.5, 0])
        w.writerow(["x", 2026, "REG", 12, "Same Name", "TE", "NE", "NYJ", 30, 0.5, 0])
        w.writerow(["x", 2026, "REG", 11, "Ryan Flournoy", "WR", "DAL", "TEN", 35, 0.54, 0])
    rows = [COLS, row("12", "Ryan Flournoy", "Receiving Yards", "25", "-166", "DAL", "0.6"),
            row("12", "Ryan Flournoy", "Under Receiving Yards", "24.5", "-120", "DAL", "0.4"),
            row("12", "Special Teamer", "Receptions", "1", "-200", "DAL", "0.6"),
            row("12", "Same Name", "Receptions", "2", "-150", "MIA", "0.6"),
            row("12", "Ryan Flournoy", "Receptions", "2", "-150", "DAL", "0.6", res="HIT", has="TRUE"),
            row("12", "Nobody Atall", "Receptions", "2", "-150", "DAL", "0.6")]
    json.dump({"values": rows}, open(os.path.join(tmp, "in", "legsnaps.json"), "w"))
    run = lambda: subprocess.run([sys.executable, "zerostat.py", os.path.join(tmp, "in")], cwd=tmp, capture_output=True, text=True, timeout=60).stdout.strip()
    o1 = run(); v = json.load(open(os.path.join(tmp, "in", "legsnaps.json")))["values"]; H = {c: i for i, c in enumerate(COLS)}
    g = lambda i, c: v[i][H[c]]
    ck(g(1, "Result") == "MISS" and g(1, "Actual") == "0" and g(1, "Units (1u)") == "-1" and abs(float(g(1, "Brier")) - 0.36) < 1e-9 and g(1, "Has stat row") == "PLAYED, NO STATS", f"an over on a player who played -> MISS, 0, -1u, Brier p^2 ({v[1][21:26]})")
    ck(g(2, "Result") == "HIT" and abs(float(g(2, "Units (1u)")) - 100 / 120) < 1e-6 and abs(float(g(2, "Brier")) - 0.36) < 1e-9, f"an under -> HIT at the price ({v[2][21:26]})")
    ck(g(3, "Result") == "NO STAT ROW", "special teams only (no offensive snaps): left as it was")
    ck(g(4, "Result") == "NO STAT ROW", "a namesake who played for two other teams: left as it was")
    ck(g(5, "Result") == "HIT" and g(5, "Has stat row") == "TRUE", "a row with a grade is never touched")
    ck(g(6, "Result") == "NO STAT ROW", "a player not in the snap counts: left as it was")
    ck("2 legs on 1 player-weeks" in o1, f"the summary counts what it graded ({o1[:120]})")
    o2 = run(); v2 = json.load(open(os.path.join(tmp, "in", "legsnaps.json")))["values"]
    ck(v2 == v and "0 this run" in o2, "a second run changes nothing")
    sys.path.insert(0, tmp)
    json.dump({"values": [["Week", "Player", "Team", "Rec Yds", "Receptions", "Pass Yds"], ["12", "Dak Prescott", "DAL", "0", "0", "291"]]}, open(os.path.join(tmp, "in", "gamelog.json"), "w"))
    import importlib; SG = importlib.import_module("slipgrade"); G = SG.Grader(os.path.join(tmp, "in"), 12)
    ck(G.leg("Ryan Flournoy 25+ rec yds")[0] == "MISS", f"the slip grader reads a player who played as zeros ({G.leg('Ryan Flournoy 25+ rec yds')})")
    ck(G.leg("Special Teamer 1+ rec")[0] == "PENDING", "the slip grader leaves a player with no offensive snaps pending")
    ck(G.leg("Dak Prescott 260+ pass yds")[0] == "HIT", "a player with a stat row is graded from it")
finally: shutil.rmtree(tmp, ignore_errors=True)

# ---- on a build
lp = os.path.join(IN, "legsnaps.json"); sp = sorted(f for f in os.listdir(IN) if f.startswith("snap_counts_")) if os.path.isdir(IN) else []
if os.path.isfile(lp) and sp:
    import zerostat as ZS
    P = ZS.played(IN); v = json.load(open(lp))["values"]; H = {c: i for i, c in enumerate(v[0])}
    left = []
    for r in v[1:]:
        r = r + [""] * (len(v[0]) - len(r))
        if str(r[H["Result"]]).upper() != "NO STAT ROW" or str(r[H["Latest Snapshot"]]).upper() != "TRUE": continue
        t = P.get((str(int(float(r[H["Week"]]))), ZS.norm(r[H["Player"]])))
        if t and (str(r[H["Team"]]).upper() in t or len(t) == 1): left.append((r[H["Week"]], r[H["Player"]], r[H["Market"]]))
    ck(not left, f"the build left no ungraded leg on a player who played ({len(left)}: {left[:3]})")
    nz = sum(1 for r in v[1:] if len(r) > H["Has stat row"] and r[H["Has stat row"]] == "PLAYED, NO STATS")
    ck(nz > 0, f"the build graded the played-no-stats legs ({nz})")
    hit = sum(1 for r in v[1:] if len(r) > H["Result"] and r[H["Result"]] == "HIT" and str(r[H["Latest Snapshot"]]).upper() == "TRUE")
    miss = sum(1 for r in v[1:] if len(r) > H["Result"] and r[H["Result"]] == "MISS" and str(r[H["Latest Snapshot"]]).upper() == "TRUE")
    sf = os.path.join(SITE, "season", "index.html")
    if os.path.isfile(sf):
        t = open(sf, encoding="utf-8").read(); m = re.search(r"FanDuel legs</span><span>(\d+)–(\d+)", t)
        ck(bool(m) and (int(m.group(1)), int(m.group(2))) == (hit, miss), f"the season page's leg record is the build's ({m.groups() if m else None} vs {hit}-{miss})")
else: print("zerostat: no build inputs here - unit checks only")
print(f"zerostat: {OK[0]} checks passed, {len(BAD)} failed"); sys.exit(1 if BAD else 0)
