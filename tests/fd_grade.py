"""The Premier League model against FanDuel's saved prices (sports/epl/fd_grade.py): whose price is whose, the score-or-assist leg,
and a kept match graded again under a newer format. No network and no site: the grader is handed its files.

  python3 tests/fd_grade.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sports.epl import fd_grade as G      # noqa: E402
import sport_pitch as XI                  # noqa: E402

OK = BAD = 0
def check(name, cond, detail=""):
    global OK, BAD
    if cond: OK += 1
    else: BAD += 1; print("FAIL ", name, " ", detail)


def o(who, price, pt=None, n="Yes"):
    return {"n": n, "d": who, "p": price, **({"pt": pt} if pt is not None else {})}
def snap(*markets):
    return {"markets": [{"key": k, "o": list(rows)} for k, rows in markets]}
def row(i, name, mins=90, g=0, a=0, sh=0, sot=0, pos="MID"):
    return {"id": str(i), "name": name, "pos": pos, "got": {"min": mins, "g": g, "a": a, "sh": sh, "sot": sot} if mins is not None else {"min": None}}
def lock(i, name, pg, pa, shots=None, sot=None):
    return {"id": str(i), "name": name, "p_goal": pg, "p_assist": pa, "ladder": {"shots": shots or [[1, 0.8], [2, 0.5]], "sot": sot or [[1, 0.4]]}}

# 1. the chance: one sum, the pages' own
for pg, pa in ((0.25, 0.031), (0.0, 0.0), (0.6, 0.3), (0.0133, 0.2)):
    check(f"to score or assist from {pg} and {pa} is the pages' number", abs(G.either({"p_goal": pg, "p_assist": pa}) - XI.ga({"p_goal": pg, "p_assist": pa})) < 1e-9, str(G.either({"p_goal": pg, "p_assist": pa})))
check("a player with no assist number has no score-or-assist chance", G.either({"p_goal": 0.2}) is None)

# 2. whose price is whose
FULL = {"1": "Rodrigo Muniz Carvalho", "2": "Dean Henderson", "3": "Dominic Solanke-Mitchell", "4": "Bernd Leno", "5": "Reece James", "6": "Harry Wilson", "7": "Joao Gomes"}
M = {"rows": [row(1, "Muniz", g=1, sh=3, sot=2), row(2, "Henderson", pos="GK"), row(3, "Solanke", a=1, sh=1), row(4, "Leno", pos="GK"), row(5, "James", mins=None), row(6, "Wilson", mins=20), row(7, "Gomes")]}
LK = {"players": [lock(1, "Muniz", 0.25, 0.04, shots=[[1, 0.9], [2, 0.66], [3, 0.4], [4, 0.19]]), lock(2, "Henderson", 0.001, 0.002), lock(3, "Solanke", 0.24, 0.03), lock(4, "Leno", 0.0, 0.001), lock(5, "James", 0.05, 0.1), lock(6, "Wilson", 0.2, 0.15), lock(7, "Gomes", 0.03, 0.05)]}
S = snap(("player_goal_scorer_anytime", [o("Rodrigo Muniz", 280), o("Jordan Henderson", 900), o("Dominic Solanke", 210), o("James Justin", 1200), o("Harry Wilson", 320)]),
         ("player_to_score_or_assist", [o("Rodrigo Muniz", 195), o("Dominic Solanke", 125), o("Dominic Solanke", 900, 1.5, "Over"), o("Jordan Henderson", 380), o("Joao Victor Gomes da Silva", 700)]),
         ("player_assists", [o("Dominic Solanke", 500, 0.5, "Over")]),
         ("player_shots", [o("Rodrigo Muniz", -425, 1.5, "Over"), o("Rodrigo Muniz", 170, 3.5, "Over")]),
         ("totals", [{"n": "Over", "p": -110, "pt": 2.5}]))
L = G.match_legs(M, LK, S, FULL)
by = {}
for l in L: by.setdefault(l[0], []).append(l)
check("FanDuel's 'Rodrigo Muniz' is the board's Muniz, on every leg", sorted((l[1], l[2]) for l in by.get("Muniz", [])) == [("ga", 1), ("goal", 1), ("shots", 2), ("shots", 4)], str(by.get("Muniz")))
check("a goalkeeper called Henderson is not graded on Jordan Henderson's prices", "Henderson" not in by, str(by.get("Henderson")))
check("a James who did not play does not lend his name, and James Justin's price grades nobody", "James" not in by)
check("to score or assist: the model's chance is the sum, it hit on a goal and on an assist alone", [l for l in by["Muniz"] if l[1] == "ga"] == [["Muniz", "ga", 1, round(G.either(LK["players"][0]), 4), 195, 1]]
      and [l for l in by["Solanke"] if l[1] == "ga"] == [["Solanke", "ga", 1, round(G.either(LK["players"][2]), 4), 125, 1]], str(by["Muniz"]) + str(by["Solanke"]))
check("a 1.5 line of the market is another bet and is not graded as this one", len([l for l in by["Solanke"] if l[1] == "ga"]) == 1)
check("a miss is a miss: neither a goal nor an assist", [l[5] for l in by.get("Gomes", []) if l[1] == "ga"] == [0] and [l[5] for l in by["Solanke"] if l[1] == "goal"] == [0] and [l[5] for l in by["Solanke"] if l[1] == "assist"] == [1])
check("a substitute who played is graded; shots lines read X or more", [l[:3] for l in by.get("Wilson", [])] == [["Wilson", "goal", 1]] and [(l[2], l[5]) for l in by["Muniz"] if l[1] == "shots"] == [(2, 1), (4, 0)])
check("a market the grader does not know is passed over", all(l[1] in G.ORDER for l in L))
L0 = G.match_legs(M, LK, S, None)
check("with no full names in reach nobody is paired on a surname", L0 == [], str(L0[:3]))
L1 = G.match_legs({"rows": [row(1, "Rodri", g=1)]}, {"players": [lock(1, "Rodri", 0.1, 0.1)]}, snap(("player_goal_scorer_anytime", [o("Rodri", 600)])), None)
check("but a short name that is FanDuel's own name still pairs", [l[:3] for l in L1] == [["Rodri", "goal", 1]])

# 3. a whole run: a new match, a kept match graded again while its files are on hand, a kept match left alone once they are gone
def players(n, start=10):
    return [(start + i, f"Player{chr(65 + i)}", f"First{chr(65 + i)} Player{chr(65 + i)}") for i in range(n)]
def build(folder, mid, key, ko, P, with_rows=True):
    os.makedirs(os.path.join(folder, "locks"), exist_ok=True)
    json.dump({"matches": {mid: {"key": key, "ko": ko, "rows": [row(i, nm, g=1 if k == 0 else 0, a=1 if k == 1 else 0, sh=2) for k, (i, nm, _) in enumerate(P)] if with_rows else []}}}, open(os.path.join(folder, f"graded-{key}.json"), "w"))
    json.dump({"matches": {mid: {"players": [lock(i, nm, 0.2, 0.1) for i, nm, _ in P]}}}, open(os.path.join(folder, "locks", f"{key}.json"), "w"))
with tempfile.TemporaryDirectory() as T:
    folder = os.path.join(T, "epl"); os.makedirs(folder)
    A, B_ = players(7), players(7, 30)
    build(folder, "mA", "AAA-BBB", "2026-12-02T19:30Z", A); build(folder, "mB", "CCC-DDD", "2026-12-02T20:15Z", B_)
    json.dump({"players": [{"code": i, "first": f.split(" ")[0], "last": f.split(" ")[1]} for i, _, f in A + B_]}, open(os.path.join(folder, "fpl.json"), "w"))
    files = {"epl/index.json": {"e1": {"ko": "2026-12-02T19:30:00Z", "files": ["a_early.json", "a_late.json", "a_after.json"], "snaps": ["2026-12-01T19:00:00Z", "2026-12-02T18:50:00Z", "2026-12-02T19:31:00Z"]},
                                "e2": {"ko": "2026-12-02T20:15:00Z", "files": ["b.json"], "snaps": ["2026-12-02T19:27:30Z"]}},
             "epl/a_early.json": snap(("player_goal_scorer_anytime", [o(f, 500) for _, _, f in A])),
             "epl/a_late.json": snap(("player_goal_scorer_anytime", [o(f, 300) for _, _, f in A]), ("player_to_score_or_assist", [o(f, 150) for _, _, f in A])),
             "epl/a_after.json": snap(("player_goal_scorer_anytime", [o(f, 100) for _, _, f in A])),
             "epl/b.json": snap(("player_goal_scorer_anytime", [o(f, 400) for _, _, f in B_]))}
    def show(f):
        if f not in files: raise LookupError(f)
        return files[f]
    said = []
    # a record from before: mB kept under format 1 with a leg the old rule made, and mZ whose files are gone
    json.dump({"format": 1, "matches": {"mB": {"key": "CCC-DDD", "ko": "2026-12-02T20:15Z", "snap": "x", "legs": [["Wrong", "goal", 1, 0.5, 100, 0]]},
                                        "mZ": {"key": "YYY-ZZZ", "ko": "2026-11-20T20:00Z", "snap": "y", "legs": [["Old", "goal", 1, 0.3, 200, 1]]}}}, open(os.path.join(folder, "fd_record.json"), "w"))
    rec = G.run(folder, show, now=None, say=said.append)
    mA, mB, mZ = rec["matches"].get("mA"), rec["matches"].get("mB"), rec["matches"].get("mZ")
    check("a new match is graded on the newest prices from before kickoff, never on one taken after", mA and mA["snap"] == "2026-12-02T18:50:00Z" and mA["f"] == 2 and {l[4] for l in mA["legs"]} == {300, 150}, str(mA)[:200])
    check("its score-or-assist legs are in the record and in the table", sum(1 for l in mA["legs"] if l[1] == "ga") == 7 and rec["total"]["ga"]["legs"] == 7 and rec["total"]["ga"]["hit"] == 2, str(rec["total"].get("ga")))
    check("a match kept under the old format is graded again while its files are on hand", mB["f"] == 2 and all(l[0] != "Wrong" for l in mB["legs"]) and len(mB["legs"]) == 7)
    check("and one whose files are gone is left exactly as it was", mZ == {"key": "YYY-ZZZ", "ko": "2026-11-20T20:00Z", "snap": "y", "legs": [["Old", "goal", 1, 0.3, 200, 1]]})
    check("the job's line says what it did", any("1 new match(es), 1 graded again under format 2; record 3 matches" in x for x in said), str(said))
    rec2 = G.run(folder, show, say=said.append)
    check("a second run changes nothing", rec2["matches"] == rec["matches"] and any("0 new match(es); record 3 matches" in x for x in said[-1:]), str(said[-1:]))
    # the prices out of reach: the record stays
    def gone(f): raise LookupError(f)
    rec3 = G.run(folder, gone, say=said.append)
    check("with the saved prices out of reach the record is left as it is", rec3["matches"] == rec["matches"] and "not in reach" in said[-2])
    # a match with results and no player rows yet waits
    build(folder, "mC", "EEE-FFF", "2026-12-02T20:15Z", players(7, 50), with_rows=False)
    check("a match whose player rows are not in yet waits", "mC" not in G.run(folder, show, say=said.append)["matches"])

print(f"fd grade: {OK} checks passed, {BAD} failed")
sys.exit(1 if BAD else 0)
