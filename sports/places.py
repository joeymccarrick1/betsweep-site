"""ESPN's formation places, learned from the feed's own line-ups (owner 12/2: the pitch on the soccer pages).

Before kickoff ESPN gives each starter his line (G / D / M / F) and his place in the formation, 1 to 11; after kickoff it also gives
the drawn place ("CD-L", "AM-R"). Whenever a line-up in the feed shows both, this step records what each number meant in that
formation, so the next side that lines up in it can be drawn exactly an hour before kickoff (sports/soccer/roles.py: fine, learn).

  python3 -m sports.places --feeds DIR --out DIR [--prev DIR]

Reads  <feeds>/<league>/lineups.json for every soccer league, and the last run's places.json (prev/, the branch as it was).
Writes <out>/places.json: {"updated", "formations": {formation: {number: place}}, "seen": {formation: [match:side ...]}, "notes": [...]}
       - formations holds only what was learned here; the three shapes checked by hand on 12/2 are in roles.PLACES.
Run first in sports/job.py, so the boards built in the same run can use what it has just learned.
"""
import argparse, datetime as dt, json, os
from sports.soccer import roles as RL

LEAGUES = ("epl", "bun", "lal", "sea", "mls")


def load(p):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return None


def table(folder):
    """the learned table in a feeds folder, or {} (the boards' publishers read it through this)"""
    return (load(os.path.join(folder or "", "places.json")) or {}).get("formations") or {}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--feeds", required=True); ap.add_argument("--out", required=True); ap.add_argument("--prev")
    a, _ = ap.parse_known_args()
    prev = load(os.path.join(a.prev or os.path.join(os.path.dirname(os.path.abspath(a.out)), "prev"), "places.json")) or {}
    T, S, notes = RL.learn(prev.get("formations"), prev.get("seen"), [load(os.path.join(a.feeds, lg, "lineups.json")) for lg in LEAGUES])
    old = [n for n in (prev.get("notes") or []) if isinstance(n, str)]
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if (notes or not prev) else prev.get("updated"),
           "formations": T, "seen": S, "notes": (old + [n for n in notes if n not in old])[-40:]}
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, "places.json") + ".tmp", "w"), separators=(",", ":"), sort_keys=True); os.replace(os.path.join(a.out, "places.json") + ".tmp", os.path.join(a.out, "places.json"))
    known = RL.places(T)
    print(f"formation places: {len(known)} formations known ({', '.join(sorted(known))}); " + ("; ".join(notes) if notes else "nothing new in this run's line-ups"))


if __name__ == "__main__":
    main()
