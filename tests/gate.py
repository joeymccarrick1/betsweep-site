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


def main():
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
    sys.exit(1 if bad or not d else 0)


if __name__ == "__main__":
    main()
