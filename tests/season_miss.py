"""season_miss.py - the season page's "Where the projections miss" block and the model-version log.

  - the block's numbers are recomputed here from the frozen legs (in/legsnaps.json), one row a player, week and stat: player-games,
    projected, actual, average miss and bias for each stat; every team or defense named passes the rule (12+ player-games, bias two
    standard errors from zero) and none that passes with a larger bias is left out of its list of five
  - the version log: the page lists the newest version of /data/model-versions.json; the file carries digests only (no setting's
    value); model_version.py adds a line exactly when a part changes, names the part, and adds none when nothing changed
  SITE=<built site> IN=<sheet mirror folder> python3 tests/season_miss.py
"""
import html, json, os, re, subprocess, sys, tempfile, shutil
from collections import defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); IN = os.environ.get("IN") or os.path.join(HERE, "in")
OK = [0]; BAD = []
def ck(c, what):
    if c: OK[0] += 1
    else: BAD.append(what); print("  FAIL", what)
def num(x):
    try: return float(str(x).replace("%", "").replace("+", "").replace(",", ""))
    except Exception: return None
page = open(os.path.join(SITE, "season", "index.html"), encoding="utf-8").read()
m = re.search(r'<section class="card calib" data-bk="misses">.*?</section>', page, flags=re.S)
if not m:
    print("season_miss: this season page has no block yet (built before the change) - nothing to check"); sys.exit(0)
blk = m.group(0)
def items(h3):
    i = blk.find(h3); u = blk[i:blk.find("</ul>", i)]
    return [(html.unescape(a), html.unescape(re.sub(r"<[^>]+>", "", b)), float(c)) for a, b, c in re.findall(r'<li><span class="bl-p">(.*?)</span><span class="bl-m">(.*?)</span><b class="[a-z]+">([+\-−]?[\d.]+)</b></li>', u, flags=re.S)]
V = json.load(open(os.path.join(IN, "legsnaps.json")))["values"]; H = {c: i for i, c in enumerate(V[0])}; seen = {}
for r in V[1:]:
    r = list(r) + [""] * (len(V[0]) - len(r))
    if str(r[H["Result"]]).upper() not in ("HIT", "MISS") or r[H["Market"]] not in ("Passing Yards", "Rushing Yards", "Receiving Yards", "Receptions"): continue
    pj, ac = num(r[H["Projection"]]), num(r[H["Actual"]])
    if pj is None or ac is None or r[H["Actual"]] == "": continue
    seen[(r[H["Week"]], r[H["Player"]], r[H["Market"]])] = (r[H["Market"]], r[H["Team"]], r[H["Opp"]], pj, ac)
P = list(seen.values())
def st(xs):
    n = len(xs); e = [x[3] - x[4] for x in xs]; b = sum(e) / n; sd = (sum((v - b) ** 2 for v in e) / (n - 1)) ** 0.5 if n > 1 else 0
    return n, b, sum(abs(v) for v in e) / n, sd / n ** 0.5, sum(x[3] for x in xs) / n, sum(x[4] for x in xs) / n
hd = re.search(r"(\d+) player-games FanDuel priced", blk)
same = hd and int(hd.group(1)) == len(P)
if not same: print(f"season_miss: the page was built from another copy of the frozen legs ({hd.group(1) if hd else '?'} player-games on the page, {len(P)} here) - the numbers are not compared")
if same:
    for name, txt, bias in items("<h3>By stat</h3>"):
        n, b, mae, se, pj, ac = st([x for x in P if x[0] == name])
        ck(txt.startswith(f"{n} player-games · projected {pj:.1f}, did {ac:.1f} · off by {mae:.1f} on average") and abs(bias - b) < 0.051, f"by stat {name}: {txt[:80]} {bias} (here n {n}, bias {b:+.2f}, mae {mae:.1f})")
    ck(len(items("<h3>By stat</h3>")) == 4, "four stats listed")
    Y = [x for x in P if x[0] in ("Rushing Yards", "Receiving Yards")]
    for key, heads in ((1, ("Teams the model runs high on", "Teams the model runs low on")), (2, ("Defenses: players facing them run under", "Defenses: players facing them run over"))):
        G = defaultdict(list)
        for x in Y: G[x[key]].append(x)
        S = {k: st(v) for k, v in G.items() if k and len(v) >= 12}; flag = {k: s for k, s in S.items() if abs(s[1]) >= 2 * s[3]}
        for hd_, sign in zip(heads, (1, -1)):
            got = items(hd_); want = sorted([k for k, s in flag.items() if s[1] * sign > 0], key=lambda k: -abs(flag[k][1]))[:5]
            ck([g[0] for g in got] == want, f"{hd_}: the page lists {[g[0] for g in got]}, the rule gives {want}")
            for name, txt, bias in got:
                if name in S: ck(abs(bias - S[name][1]) < 0.051 and txt.startswith(f"{S[name][0]} player-games"), f"{hd_} {name}: {bias} / {txt[:40]} (here {S[name][1]:+.2f}, n {S[name][0]})")
ck("not a proven fault" in blk and "by chance alone" in blk, "the block says a named team is a place to look, not a proven fault")
# ---- the version log
vf = os.path.join(SITE, "data", "model-versions.json")
if os.path.exists(vf):
    L = json.load(open(vf)); vb = re.search(r'<section class="card calib" data-bk="versions">.*?</section>', page, flags=re.S)
    ck(bool(vb) and L["versions"][-1]["id"] in vb.group(0), "the season page lists the newest version on the log")
    ck(all(re.fullmatch(r"[0-9a-f]{10}", str(v)) for v in L["parts"].values()) and len(L["parts"]) >= 10, f"the published log carries digests only ({len(L['parts'])} parts)")
    raw = open(vf).read(); S = json.load(open(os.path.join(IN, "settings.json")))["values"]
    leak = [r[0] for r in S[1:] if len(r) > 1 and str(r[0]).strip() and len(str(r[0])) > 12 and str(r[0]).upper() != str(r[0]) and str(r[0]) in raw]
    ck(not leak, f"no setting's name-and-value row is in the published log ({leak[:3]})")
else: print("season_miss: no /data/model-versions.json in this build")
# model_version.py in a scratch copy: unchanged -> no new line; one constant changed -> one line naming it
tmp = tempfile.mkdtemp()
try:
    for f in ("model_version.py", "calib.py"): shutil.copy(os.path.join(HERE, f), tmp)
    os.makedirs(os.path.join(tmp, "in")); shutil.copy(os.path.join(IN, "settings.json"), os.path.join(tmp, "in")); os.makedirs(os.path.join(tmp, "clone", "data"))
    def run():
        r = subprocess.run([sys.executable, "model_version.py", os.path.join(tmp, "clone")], cwd=tmp, capture_output=True, text=True, timeout=60)
        L = json.load(open(os.path.join(tmp, "out", "model_versions.json"))); shutil.copy(os.path.join(tmp, "out", "model_versions.json"), os.path.join(tmp, "clone", "data", "model-versions.json")); return r.stdout.strip(), L
    o1, L1 = run(); ck(len(L1["versions"]) == 1 and L1["versions"][0].get("first"), f"first run: one line, first recorded ({o1[:70]})")
    o2, L2 = run(); ck(len(L2["versions"]) == 1 and "unchanged" in o2, f"second run, nothing changed: no new line ({o2[:70]})")
    c = open(os.path.join(tmp, "calib.py")).read(); ck("W_MODEL = 0.5" in c, "calib.py still has the constant this test edits"); open(os.path.join(tmp, "calib.py"), "w").write(c.replace("W_MODEL = 0.5", "W_MODEL = 0.45", 1))
    o3, L3 = run(); ck(len(L3["versions"]) == 2 and L3["versions"][-1]["changed"] == ["calib: W_MODEL"] and L3["versions"][-1]["id"] != L1["versions"][0]["id"], f"a constant changed: one new line naming it ({L3['versions'][-1]})")
    S = json.load(open(os.path.join(tmp, "in", "settings.json"))); i = next(k for k, r in enumerate(S["values"]) if r and r[0] == "Matchup Weight"); S["values"][i][1] = "0.7"
    w = next(k for k, r in enumerate(S["values"]) if r and str(r[0]).lower() == "projection week"); S["values"][w][1] = "14"; json.dump(S, open(os.path.join(tmp, "in", "settings.json"), "w"))
    o4, L4 = run(); ck(len(L4["versions"]) == 3 and L4["versions"][-1]["changed"] == ["sheet: General"] and L4["versions"][-1]["week"] == 14, f"a sheet setting changed: its section is named, the week moving alone is not a change ({L4['versions'][-1]})")
    ck("0.7" not in json.dumps(L4) and "0.45" not in json.dumps(L4), "no value is written to the log")
finally: shutil.rmtree(tmp, ignore_errors=True)
print(f"season_miss: {OK[0]} checks passed, {len(BAD)} failed"); sys.exit(1 if BAD else 0)
