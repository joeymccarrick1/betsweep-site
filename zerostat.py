"""zerostat.py - a player who played and recorded nothing is graded at zero, not left out (owner 12/3 1:44 AM: "Cool do that").

Why (RUNBOOK 12/3): the week's stats (nflverse player stats, through the sheet) have no row for a player who played and recorded no
catch, carry or throw. 'V2 - FanDuel Leg Snapshots' then marks his legs "NO STAT ROW" and they never become HIT or MISS - so every
record built from the snapshots (season page, the builder's tier phrases, flag weights, the learned risk model, calibration) left out
exactly the legs that died on a receiver who played and caught nothing. Weeks 6-12: 257 such legs on 39 player-weeks, every one an
over, every one a loss at a sportsbook (a player who takes a snap has action). Left out, the leg record read 48.7%; counted, 47.6%.

What it does: the build's own copies of the two graded tabs (in/legsnaps.json, in/results_legs.json - never the sheet or the mirror)
are rewritten before any step reads them. A "NO STAT ROW" leg whose player has offensive snaps that week in nflverse's snap counts
(in/snap_counts_<season>.csv, fetched by build_snaps.py; regular season; name and team must match) gets Actual 0, the result a zero
gives (an over of any line misses, an under hits), its units at the FanDuel price and its Brier score, and "Has stat row" reads
"PLAYED, NO STATS" so the row says where its grade came from. A leg whose player had no offensive snaps (inactive, or special teams
only) is left as it was: that is a void at the book, not a loss. No snap counts file -> nothing is changed.

  python3 zerostat.py [in dir]          prints one line; writes out/zerostat.json (the rows it graded, for the record)
Exit 0 always: a failure leaves the inputs as the sheet has them.
"""
import csv, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("legsnaps.json", "results_legs.json")
MARK = "PLAYED, NO STATS"


def norm(s):
    s = re.sub(r"\.", "", str(s or "")).strip(); s = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", s, flags=re.I)
    return re.sub(r"\s+", " ", s).replace("’", "'").lower()


def played(in_dir):
    """{(week, norm(name)): {team: offense snaps}} for every regular-season row with offensive snaps"""
    P = {}
    for f in sorted(glob.glob(os.path.join(in_dir, "snap_counts_*.csv"))):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") != "REG": continue
                try: snaps = float(r.get("offense_snaps") or 0)
                except ValueError: snaps = 0
                if snaps <= 0: continue
                P.setdefault((str(int(float(r["week"]))), norm(r["player"])), {})[str(r.get("team") or "").upper()] = snaps
    return P


def played_names(in_dir, week):
    """the raw names of every player with offensive snaps in that regular-season week (for the slip and promo graders, which normalise
    names their own way): a leg on one of them with no stat row is graded at zero, like the frozen legs above"""
    out = set()
    for f in sorted(glob.glob(os.path.join(in_dir, "snap_counts_*.csv"))):
        try:
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if r.get("game_type") != "REG" or str(r.get("week")).strip() != str(int(float(week))): continue
                    try:
                        if float(r.get("offense_snaps") or 0) > 0: out.add(r["player"])
                    except ValueError: pass
        except Exception: pass
    return out


def _num(x):
    try: return float(str(x).replace("%", "").replace("+", "").replace(",", ""))
    except Exception: return None


def grade_row(r, H):
    """the row graded at zero: (result, actual, units, brier) - an under of a positive line hits, everything else misses"""
    m = str(r[H["Market"]]); under = m.startswith("Under ")
    ln = _num(r[H["Line (X+)"]]) if "Line (X+)" in H else None
    hit = bool(under and (ln is None or ln > 0))          # 0 is under every posted line; an over of any line ("X+", X >= 1) misses
    o = _num(r[H["FanDuel odds"]]) if "FanDuel odds" in H else None
    units = (o / 100 if o > 0 else 100 / -o) if (hit and o) else (-1.0 if not hit else "")
    p = _num(r[H["Model % (hist-adj)"]]) if "Model % (hist-adj)" in H else None
    if p is not None and p > 1.5: p /= 100
    brier = round((p - (1 if hit else 0)) ** 2, 8) if p is not None else ""
    return ("HIT" if hit else "MISS"), "0", (f"{units:.10g}" if units != "" else ""), (f"{brier:.8f}".rstrip("0").rstrip(".") if brier != "" else "")   # strings, as the sheet writes them


def regrade(path, P):
    d = json.load(open(path, encoding="utf-8")); v = d.get("values") or []
    if not v: return []
    H = {c: i for i, c in enumerate(v[0])}
    need = ("Week", "Player", "Market", "Team", "Result", "Actual", "Units (1u)", "Brier", "Has stat row")
    if any(c not in H for c in need): raise ValueError(f"{os.path.basename(path)}: columns missing {[c for c in need if c not in H]}")
    done = []
    for i in range(1, len(v)):
        r = list(v[i]) + [""] * (len(v[0]) - len(v[i]))
        if str(r[H["Result"]]).strip().upper() != "NO STAT ROW": continue
        wk = str(int(_num(r[H["Week"]]) or 0)); teams = P.get((wk, norm(r[H["Player"]])))
        if not teams: continue
        tm = str(r[H["Team"]]).upper()
        if tm not in teams and len(teams) != 1: continue     # two players of that name played that week and neither is his team: leave it
        res, act, units, brier = grade_row(r, H)
        r[H["Result"]] = res; r[H["Actual"]] = act; r[H["Units (1u)"]] = units; r[H["Brier"]] = brier; r[H["Has stat row"]] = MARK
        v[i] = r
        done.append({"w": int(wk), "pl": r[H["Player"]], "tm": tm, "m": r[H["Market"]], "ln": r[H["Line (X+)"]] if "Line (X+)" in H else "", "r": res,
                     "latest": str(r[H["Latest Snapshot"]]).upper() == "TRUE" if "Latest Snapshot" in H else None, "snaps": max(teams.values())})
    if done:
        tmp = path + ".tmp"; json.dump(d, open(tmp, "w", encoding="utf-8"), separators=(",", ":")); os.replace(tmp, path)
    return done


def main():
    in_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "in")
    P = played(in_dir)
    if not P: print("zero-stat grades: skipped - no snap counts in", in_dir); return
    out = {}
    for f in FILES:
        p = os.path.join(in_dir, f)
        if os.path.exists(p):
            try: out[f] = regrade(p, P)
            except Exception as e: print(f"zero-stat grades: {f} left as it was - {type(e).__name__}: {str(e)[:160]}")
    # the record of every row graded this way, this run or an earlier one on the same files (a re-run changes nothing)
    rec, parts = {}, []
    for f in FILES:
        p = os.path.join(in_dir, f)
        if not os.path.exists(p): continue
        v = json.load(open(p, encoding="utf-8")).get("values") or []
        if not v: continue
        H = {c: i for i, c in enumerate(v[0])}
        if "Has stat row" not in H: continue
        rows = [r for r in v[1:] if len(r) > H["Has stat row"] and r[H["Has stat row"]] == MARK]
        rec[f] = [{"w": r[H["Week"]], "pl": r[H["Player"]], "tm": r[H["Team"]], "m": r[H["Market"]], "ln": r[H["Line (X+)"]] if "Line (X+)" in H else "", "r": r[H["Result"]]} for r in rows]
        left = sum(1 for r in v[1:] if len(r) > H["Result"] and str(r[H["Result"]]).upper() == "NO STAT ROW")
        pw = {(x["w"], x["pl"]) for x in rec[f]}; miss = sum(1 for x in rec[f] if x["r"] == "MISS")
        parts.append(f"{f}: {len(rec[f])} legs on {len(pw)} player-weeks graded at zero ({miss} MISS, {len(rec[f]) - miss} HIT; {len(out.get(f) or [])} this run), {left} left (no offensive snaps)")
    od = os.path.join(HERE, "out"); os.makedirs(od, exist_ok=True)
    json.dump(rec, open(os.path.join(od, "zerostat.json"), "w"), separators=(",", ":"))
    print("zero-stat grades: " + ("; ".join(parts) if parts else "nothing to grade"))


if __name__ == "__main__":
    try: main()
    except Exception as e: print(f"zero-stat grades: skipped - {type(e).__name__}: {str(e)[:160]}")
