"""The Premier League model against FanDuel's saved player prices, leg by leg (12/1; the sport-prices job saves the prices).

For every graded match that has player results and a FanDuel snapshot taken before kickoff: each player leg FanDuel priced (to score,
an assist, to score or assist, X+ shots, X+ shots on target) - what the model said at the lock, what the price implies, and what happened.
The price's chance still has the book's cut in it: these are one-sided markets, so there is no other side to take the cut out with.
That flatters the model a little on legs that miss and the price a little on legs that hit; "units" is the honest number - a flat
one-unit stake at FanDuel's price on every leg the model rated above the price.

  epl/fd_record.json  {"format", "updated", "matches": {match id: {"key", "ko", "snap", "f", "legs": [[who, market, X, model, price, hit]]}}, "total": table()}

Whose price is whose (12/2, format 2): FanDuel gives a name and no club. Format 1 took any FanDuel name ENDING in a player's short name,
so one "Henderson" on the pitch was graded on another Henderson's prices. Now it is roles.pair_listed, the pages' own rule - one pairing
per match from full names (the mirrored Premier League file, by player number), a surname alone never enough. "To score or assist" is
graded from the day its price is saved (12/2): the model's chance is 1 - (1 - to score)(1 - an assist), as on the pages.

Runs in the feeds-sports job after the Premier League step. It reads the sport-prices BRANCH through the job's own checkout (the
run's github.token, as every other step there) and no secret; with the branch out of reach it leaves the record as it is.
A match is graded once and kept: the gameweek files it reads are only the last few, so the record carries itself forward. A match
kept under an older format is graded again while its files are still on hand, and left as it was once they are gone."""
import datetime as dt
import glob
import json
import os
import subprocess
import sys

from ..soccer import roles as RL

FORMAT = 2
MARKETS = {"player_goal_scorer_anytime": "goal", "player_assists": "assist", "player_to_score_or_assist": "ga", "player_shots": "shots", "player_shots_on_target": "sot"}
ORDER = ("goal", "assist", "ga", "shots", "sot")


def imp(ml):
    return 100.0 / (ml + 100.0) if ml > 0 else -ml / (-ml + 100.0)


def pay(ml):
    return ml / 100.0 if ml > 0 else 100.0 / -ml


def _load(p):
    try:
        with open(p) as f: return json.load(f)
    except Exception:
        return None


def either(p):
    """the model's chance that a player scores or assists, from a lock's numbers: 1 - (1 - to score)(1 - an assist), the pages' own sum"""
    g, a = p.get("p_goal"), p.get("p_assist")
    return 1.0 - (1.0 - g) * (1.0 - a) if isinstance(g, (int, float)) and isinstance(a, (int, float)) else None


def match_legs(m, lk, snap, full=None):
    """one graded match (its rows), its lock (the model's numbers) and a snapshot -> [[who, market, X, model, price, hit]].
    full: {player number: full name} - what FanDuel's names are paired on; without it only a short name that IS FanDuel's name pairs."""
    fd = {}
    for mk in snap.get("markets") or []:
        st = MARKETS.get(mk.get("key"))
        for o in mk.get("o") or []:
            if not st or not o.get("d") or o.get("n") not in ("Yes", "Over") or not isinstance(o.get("p"), (int, float)) or not o["p"]: continue
            if st == "ga" and o.get("pt") not in (None, 0.5): continue                     # one or more of either; a 1.5 line is another bet
            fd.setdefault(RL.fold(o["d"]), {})[(st, int(round(float(o.get("pt") or 0) + 0.5)) if st in ("shots", "sot") else 1)] = o["p"]
    lp = {str(p.get("id")): p for p in lk.get("players") or []}; legs = []; rows = m.get("rows") or []
    # every row of the match is in the pairing, the men who did not play too: a name is his whether or not his bet was void
    who = RL.pair_listed([((full or {}).get(str(r.get("id"))) or r.get("name") or "", r.get("name") or "") for r in rows], fd)
    for r, k in zip(rows, who):
        p = lp.get(str(r.get("id"))); got = r.get("got") or {}
        if not k or not p or not got.get("min"):                # no price of his, or a man who did not play (a void bet): left out
            continue
        for (st, n), ml in sorted(fd[k].items()):
            if st == "goal": q, y = p.get("p_goal"), got.get("g", 0) >= 1
            elif st == "assist": q, y = p.get("p_assist"), got.get("a", 0) >= 1
            elif st == "ga": q, y = either(p), got.get("g", 0) >= 1 or got.get("a", 0) >= 1
            else:
                q = dict((int(a), b) for a, b in ((p.get("ladder") or {}).get(st) or [])).get(n)
                v = got.get("sh" if st == "shots" else "sot"); y = v is not None and v >= n
                if v is None: q = None
            if isinstance(q, (int, float)):
                legs.append([r.get("name"), st, n, round(float(q), 4), ml, int(bool(y))])
    return legs


def table(matches):
    out = {}
    L0 = [x for m in matches.values() for x in m.get("legs") or []]
    for st in ORDER + ("all",):
        L = [x for x in L0 if st == "all" or x[1] == st]
        if not L: continue
        liked = [x for x in L if x[3] > imp(x[4])]
        out[st] = {"legs": len(L), "hit": sum(x[5] for x in L), "model_said": round(sum(x[3] for x in L), 2), "price_said": round(sum(imp(x[4]) for x in L), 2),
                   "model": round(sum((x[3] - x[5]) ** 2 for x in L) / len(L), 4), "price": round(sum((imp(x[4]) - x[5]) ** 2 for x in L) / len(L), 4),
                   "liked": len(liked), "liked_hit": sum(x[5] for x in liked), "liked_units": round(sum(pay(x[4]) if x[5] else -1.0 for x in liked), 2)}
    return out


def run(folder, show, prev=None, now=None, say=print):
    """folder: the epl/ folder being built. show(path) -> the parsed file at that path of the sport-prices branch (raises when out of reach)."""
    now = now or dt.datetime.now(dt.timezone.utc); path = os.path.join(folder, "fd_record.json")
    rec = _load(path) or (_load(os.path.join(prev, "fd_record.json")) if prev else None)
    if not isinstance(rec, dict) or not isinstance(rec.get("matches"), dict):
        rec = {"format": FORMAT, "matches": {}}
    try:
        idx = show("epl/index.json")
    except Exception as e:
        say(f"epl v FanDuel: the saved prices are not in reach ({type(e).__name__}) - record left as it is ({len(rec['matches'])} matches)")
        idx = None
    new = again = 0
    if isinstance(idx, dict):
        locks = {}
        for f in glob.glob(os.path.join(folder, "locks", "*.json")):
            for mid, lk in ((_load(f) or {}).get("matches") or {}).items(): locks[str(mid)] = lk
        # full names by player number, from the mirrored Premier League file (the board's own "full"); the board itself as a second source
        full = {str(p.get("code")): f'{p.get("first") or ""} {p.get("last") or ""}'.strip() for p in (_load(os.path.join(folder, "fpl.json")) or {}).get("players") or [] if p.get("code")}
        for p in (_load(os.path.join(folder, "board.json")) or {}).get("players") or []:
            if p.get("full"): full.setdefault(str(p.get("id")), p["full"])
        if not full: say("epl v FanDuel: no full names in reach (fpl.json, board.json) - only a short name that is FanDuel's own name will pair")
        for f in sorted(glob.glob(os.path.join(folder, "graded-*.json"))):
            for mid, m in ((_load(f) or {}).get("matches") or {}).items():
                lk = locks.get(str(mid)); old = rec["matches"].get(str(mid))
                if (old and old.get("f") == FORMAT) or not m.get("rows") or not lk: continue
                ko = str(m.get("ko") or ""); best = None
                for x in idx.values():
                    if str(x.get("ko"))[:13] != ko[:13]: continue
                    for fn, at in sorted(zip(x.get("files") or [], x.get("snaps") or []), key=lambda t: t[1], reverse=True):
                        if str(at)[:16] >= ko[:16]: continue                      # only a price taken before kickoff
                        try: s = show("epl/" + fn)
                        except Exception: continue
                        legs = match_legs(m, lk, s, full)
                        if len({l[0] for l in legs}) >= 6 and (best is None or len(legs) > len(best[1])): best = (at, legs)
                        break                                                      # the newest one before kickoff, for this event
                if best:
                    rec["matches"][str(mid)] = {"key": m.get("key"), "ko": m.get("ko"), "snap": best[0], "legs": best[1], "f": FORMAT}
                    if old: again += 1
                    else: new += 1
    rec.update(format=FORMAT, total=table(rec["matches"]))
    if new or again or not os.path.exists(path):
        rec["updated"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        os.makedirs(folder, exist_ok=True)
        with open(path, "w") as f: json.dump(rec, f, separators=(",", ":"))
    t = rec["total"].get("all") or {}
    say(f"epl v FanDuel: {new} new match(es)" + (f", {again} graded again under format {FORMAT}" if again else "") + f"; record {len(rec['matches'])} matches, {t.get('legs', 0)} legs"
        + (f", miss score model {t['model']} price {t['price']}, liked {t['liked']} for {t['liked_units']:+} units" if t else ""))
    return rec


def git_show(repo):
    subprocess.run(["git", "-C", repo, "fetch", "-q", "--depth", "1", "origin", "+sport-prices:refs/remotes/origin/sport-prices"], capture_output=True, timeout=120)
    def show(f):
        r = subprocess.run(["git", "-C", repo, "show", f"origin/sport-prices:{f}"], capture_output=True, timeout=60)
        if r.returncode: raise LookupError(f)
        return json.loads(r.stdout)
    return show


def main():
    a = sys.argv[1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a and a.index(n) + 1 < len(a) else d
    out = arg("--out")
    if not out: sys.exit("fd_grade: --out is needed")
    repo = arg("--repo") or os.environ.get("BS_SITE_REPO") or os.path.dirname(os.path.abspath(out))     # in the job, out/ sits in the site checkout
    prev = arg("--prev") or os.path.join(os.path.dirname(os.path.abspath(out)), "prev")
    run(os.path.join(out, "epl"), git_show(repo), prev=os.path.join(prev, "epl"))


if __name__ == "__main__":
    main()
