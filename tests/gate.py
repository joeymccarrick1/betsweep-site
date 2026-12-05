#!/usr/bin/env python3
"""gate.py [results.json] - turn a site_crawl.py run into a yes / no for an unattended publish (reprice.py, owner 11/10).

Fails (exit 1) when any crawled page threw a JS error, asked for a local file that is not there, shows a broken image, or prints
'undefined' / 'NaN' / '[object Object]' in its text.  Sideways overflow and link checks are left to site_summary.py: they are worth
a look, not worth holding prices back for.  Prints one line per problem and a one-line verdict.

12/1: also fails for a page with more than HEAVY elements in its document. The Premier League board went out with 83,841 on 12/1 (every
player's fold-out drawn up front) and froze the owner's phone on every tap; nothing here would have stopped it. The heaviest pages
today are the NFL boards (28,237 with fourteen games; about 32,000 in a sixteen-game week) and the Premier League board (12,453), so
the ceiling sits above the first and far below the second's old size. A page that needs more than this needs lazy rows, not a pass.

12/2, morning: /lab/ holds concept pages (the 'Game Desk': the boards and the builder on one page, noindex, in no menu). The first Desk
was a hand-made file that grew with the board; on a Wednesday it passed the ceiling (57,836 elements) and held a full publish of the
real site for a page no visitor is sent to. That morning a heavy page under /lab/ was made a NOTE.

12/2, afternoon: the Desk is built with the site now (desk.py: fifteen pages, each run by the Parlay Builder's own script), so the
rule is finished. A concept page never holds the real site, whatever is wrong with it - and it is never published broken either:
when a page under /lab/ has a problem, the folder is put back as the last publish left it (this script runs inside the site clone,
after the build was copied in and before the commit), the problem is printed as a NOTE and written into the build's own record
(data/build-status.json "held": the page's name and the kind of problem), which /status/ shows. Every rule still holds every real page.
"""
import json, os, shutil, subprocess, sys
HEAVY = 40000
CONCEPT = ("/lab/",)


def put_back(tops):
    """The concept folder(s) as the last publish left them. Only inside the site clone (a git checkout with the site's own CNAME and
    sitemap at its top) - anywhere else nothing is touched. Returns what was done, in words."""
    if os.environ.get("GATE_RESTORE", "1") == "0": return "left as built (GATE_RESTORE=0)"
    if not (os.path.isdir(".git") and os.path.isfile("CNAME") and os.path.isfile("sitemap.xml")): return "left as built (this is not the site clone)"
    done = []
    for t in tops:
        if not t or "/" in t or t.startswith(".") or not os.path.isdir(t): continue
        r = subprocess.run(["git", "checkout", "-q", "HEAD", "--", t], capture_output=True, text=True)      # the published files, as they were
        if r.returncode == 0:
            subprocess.run(["git", "clean", "-fdq", "--", t], capture_output=True, text=True)             # and nothing this build added
            done.append(f"/{t}/ put back as last published")
        else:
            shutil.rmtree(t, ignore_errors=True); done.append(f"/{t}/ was never published: left out")
    return "; ".join(done) or "nothing to put back"


def name_of(path):
    q = [x for x in path.strip("/").split("/") if x]
    if q[:2] == ["lab", "merged"]: return " ".join(["Game Desk"] + q[2:])
    return "Concept page " + " ".join(q[1:])


def only_pulse(root):
    """12/4: the hourly rebuild that moved nothing still leaves data/pulse.json in the site clone (reprice.py finish) so /status/ can show
    it ran; when that file is the only change there is nothing new to check, so the crawl and the gate step aside (True)."""
    try:
        import subprocess
        if not os.path.isdir(os.path.join(root, ".git")): return False
        r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True, timeout=60, cwd=root)
        ch = [l[3:].strip().strip('"') for l in r.stdout.splitlines() if l.strip()]
        return r.returncode == 0 and bool(ch) and all(c == "data/pulse.json" for c in ch)
    except Exception: return False


def main():
    if only_pulse(os.getcwd()): print("gate: only data/pulse.json changed (a rebuild that moved nothing) - nothing to hold"); return 0
    d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/site_crawl.json")); bad = []; notes = []; held = []
    for r in sorted(d, key=lambda r: r["path"]):
        p = []
        if r.get("errors"): p.append(("script error", f"JS ERROR {r['path']} {r['errors'][:2]}"))
        if r.get("bad"): p.append(("missing file", f"MISSING FILE {r['path']} {r['bad'][:3]}"))
        if r.get("imgs"): p.append(("broken picture", f"BROKEN IMAGE {r['path']} {r['imgs'][:3]}"))
        if r.get("flags"): p.append(("empty value in the text", f"TEXT {r['path']} {r['flags'][:2]}"))
        if (r.get("els") or 0) > HEAVY: p.append(("too heavy", f"HEAVY PAGE {r['path']} {r['els']} elements (ceiling {HEAVY})"))
        if not p: continue
        if r["path"].startswith(CONCEPT):
            held.append({"page": name_of(r["path"]), "why": ", ".join(k for k, _ in p), "top": r["path"].strip("/").split("/")[0]})
            notes += [f"NOTE concept page, not held: {line}" for _, line in p]
        else: bad += [line for _, line in p]
    if held:
        what = put_back(sorted({h["top"] for h in held}))
        notes.append(f"NOTE {len(held)} concept page{'' if len(held) == 1 else 's'} with a problem: {what}. The real site is judged on its own pages.")
        try:      # the build's own record, when this is the clone: names and kinds only (tests/status_page.py reads the same file)
            sp = os.path.join("data", "build-status.json")
            if os.path.isdir(".git") and os.path.isfile(sp):
                S = json.load(open(sp)); S["held"] = [{"page": h["page"], "why": h["why"]} for h in held][:20]; json.dump(S, open(sp, "w"), separators=(",", ":"))
        except Exception as e: notes.append(f"NOTE the build record was not updated ({e})")
    for b in notes + bad: print(b)
    print(f"gate: {len(d)} pages, {len(bad)} problems -> {'HOLD' if bad or not d else 'ok to publish'}")
    if not (bad or not d):
        try: suites()
        except Exception as e: print(f"NOTE suites: not run ({type(e).__name__}: {str(e)[:120]})")
    sys.exit(1 if bad or not d else 0)


# 12/2 night (roadmap, "the publish gate runs the page crawl only"): a short list of the test suites runs on what is about to go
# out. On 12/2 two faults reached the owner's phone before any test did (prices under the wrong logo, a strip of page above the
# market dock); each has a suite now. The suites are REPORTED, never a reason to hold: the owner's standing rule is that a
# publish is not held up, and a browser test can fail for its own reasons. The result is printed, written to the build's record
# (data/build-status.json "suites") and shown on /status/, where the next session - or the owner - sees it within the hour.
# Each suite here needs only the built site (SITE) and, for one, the sheet mirror (IN); none compares with a local build.
SUITES_FAST = ["builder_first", "builder_sides", "builder_split", "builder_tap", "builder_mkstrip", "builder_gtap", "live_split", "rank_check", "target_slider", "nm_legs"]   # every publish: about 90 s
SUITES_FULL = SUITES_FAST + ["moves_page", "builder_fold", "player_hitrate", "season_miss", "move_chip", "slip_parity", "zerostat", "freshness", "status_page", "player_pastpj", "zerolog", "budget", "player_l10adj", "seo_ld", "scripts_page", "slip_notes", "storylines", "watchlist", "projtrail", "bp_zones", "bot_card", "playoffs_page", "social_xss", "team_scoring", "status_pulse", "cache_race", "nba_recent", "cfb_board", "cfb_teasers", "desk_float", "nba_board", "epl_board", "extra_rungs"]   # a full publish: about 2 minutes
def suites():
    if os.environ.get("GATE_SUITES", "") == "0": return
    if os.environ.get("GATE_SUITES", "") != "1" and not (os.path.isdir(".git") and os.path.isfile("CNAME") and os.path.isfile("sitemap.xml")): return   # only on the site clone
    import time, concurrent.futures as cf
    here = os.path.dirname(os.path.abspath(__file__)); gen = os.path.dirname(here); site = os.getcwd()
    names = [n for n in (SUITES_FULL if os.environ.get("PUBLISH", "all") == "all" else SUITES_FAST) if os.path.isfile(os.path.join(here, n + ".py"))]
    env = dict(os.environ, SITE=site); env.pop("BASE", None)
    for cand in (os.path.join(gen, "in"), os.path.join(os.path.dirname(gen), "sm", "in")):
        if os.path.isfile(os.path.join(cand, "legsnaps.json")): env["IN"] = cand; break
    t0 = time.time()
    def one(n):
        t = time.time()
        try:
            r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(here, n + ".py")], cwd=gen, env=env, capture_output=True, text=True, timeout=150)
            lines = [x for x in (r.stdout or "").strip().splitlines() if x.strip()]; fails = [x.strip()[:200] for x in lines if "FAIL" in x][:3]
            tail = lines[-1] if lines else ((r.stderr or "").strip().splitlines() or [""])[-1]
            return {"n": n, "ok": r.returncode == 0, "s": round(time.time() - t), "tail": tail[:160], "fails": fails}
        except subprocess.TimeoutExpired: return {"n": n, "ok": False, "s": 150, "tail": "timed out after 150 s", "fails": []}
        except Exception as e: return {"n": n, "ok": False, "s": round(time.time() - t), "tail": f"{type(e).__name__}: {str(e)[:120]}", "fails": []}
    with cf.ThreadPoolExecutor(max_workers=3) as ex: res = list(ex.map(one, names))
    failed = [r for r in res if not r["ok"]]; secs = round(time.time() - t0)
    for r in failed:
        print(f"NOTE suite {r['n']} failed, not held: {r['tail']}")
        for f in r["fails"]: print("     " + f)
    print(f"suites: {len(res) - len(failed)} of {len(res)} passed in {secs} s" + ("" if not failed else " - reported on /status/, the publish goes on"))
    sp = os.path.join("data", "build-status.json")
    if os.path.isfile(sp):
        S = json.load(open(sp)); S["suites"] = {"n": len(res), "secs": secs, "failed": [{"n": r["n"], "why": (r["fails"][0] if r["fails"] else r["tail"])[:200]} for r in failed][:10]}
        json.dump(S, open(sp, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
