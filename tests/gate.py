#!/usr/bin/env python3
"""gate.py [results.json] - turn a site_crawl.py run into a yes / no for an unattended publish (reprice.py, owner 11/10).

Fails (exit 1) when any crawled page threw a JS error, asked for a local file that is not there, shows a broken image, or prints
'undefined' / 'NaN' / '[object Object]' in its text.  Sideways overflow and link checks are left to site_summary.py: they are worth
a look, not worth holding prices back for.  Prints one line per problem and a one-line verdict.

12/1: also fails for a page with more than HEAVY elements in its document. The Premier League board went out with 83,841 on 12/1 (every
player's fold-out drawn up front) and froze the owner's phone on every tap; nothing here would have stopped it. The heaviest pages
today are the NFL boards (28,237 with fourteen games; about 32,000 in a sixteen-game week) and the Premier League board (12,453), so
the ceiling sits above the first and far below the second's old size. A page that needs more than this needs lazy rows, not a pass.

12/2: one exception, and it is said out loud. /lab/ holds concept pages (the 'Game Desk' of 11/9: the boards and the builder drawn on
one page, noindex, in no menu, waiting on the owner's decision). On a Wednesday the board grew from 2,201 legs to 2,535 and that page
passed the ceiling (57,836), which held a full publish of the real site for a page no visitor is sent to. A heavy page under /lab/
is printed as a NOTE and does not hold; every other rule (script errors, missing files, broken pictures, empty values) still holds it.
"""
import json, sys
HEAVY = 40000
CONCEPT = ("/lab/",)
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/site_crawl.json")); bad = []; notes = []
for r in sorted(d, key=lambda r: r["path"]):
    if r.get("errors"): bad.append(f"JS ERROR {r['path']} {r['errors'][:2]}")
    if r.get("bad"): bad.append(f"MISSING FILE {r['path']} {r['bad'][:3]}")
    if r.get("imgs"): bad.append(f"BROKEN IMAGE {r['path']} {r['imgs'][:3]}")
    if r.get("flags"): bad.append(f"TEXT {r['path']} {r['flags'][:2]}")
    if (r.get("els") or 0) > HEAVY:
        if r["path"].startswith(CONCEPT): notes.append(f"NOTE heavy concept page {r['path']} {r['els']} elements (ceiling {HEAVY}); not held: it is noindex and in no menu, but it would crawl on a phone")
        else: bad.append(f"HEAVY PAGE {r['path']} {r['els']} elements (ceiling {HEAVY})")
for b in notes + bad: print(b)
print(f"gate: {len(d)} pages, {len(bad)} problems -> {'HOLD' if bad or not d else 'ok to publish'}")
sys.exit(1 if bad or not d else 0)
