#!/usr/bin/env python3
"""crawl_same.py a.json b.json - do two site_crawl.py runs over the same build find the same things? Used on 12/1 to check that opening
ten pages at once (CRAWL_PAGES=10) reads every page exactly as six at once did before making it the default: the gate's four findings
(script errors, missing local files, broken images, 'undefined' / 'NaN' in the text) plus sideways overflow, titles and headings must
match on every page. Local links and element counts are compared too but only noted: a list the page draws late (the builder's
suggestions) lands on one side of the 1.8 seconds or the other even between two identical runs.
Exit 1 when a hard finding differs."""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3]); A = {r["path"]: r for r in a}; B = {r["path"]: r for r in b}; diff = []; soft = []
for p in sorted(set(A) | set(B)):
    x, y = A.get(p), B.get(p)
    if not x or not y: diff.append(f"{p}: only in {'the first' if x else 'the second'} run"); continue
    for k in ("errors", "bad", "imgs", "flags", "title", "h1", "status"):
        if (x.get(k) or None) != (y.get(k) or None): diff.append(f"{p}: {k} {str(x.get(k))[:90]} != {str(y.get(k))[:90]}")
    if sorted(x.get("links") or []) != sorted(y.get("links") or []): soft.append(f"{p}: local links differ ({len(x.get('links') or [])} against {len(y.get('links') or [])})")
    if bool(x.get("wide")) != bool(y.get("wide")): diff.append(f"{p}: sideways overflow in one run only")
    ex, ey = x.get("els") or 0, y.get("els") or 0
    if ex and ey and abs(ex - ey) > 0.02 * max(ex, ey) + 5: soft.append(f"{p}: {ex} elements against {ey}")
for d in diff[:40]: print(d)
for d in soft[:12]: print("note  " + d)
print(f"crawl_same: {len(A)} and {len(B)} pages, {len(diff)} differences, {len(soft)} timing notes -> {'DIFFERENT' if diff else 'the same'}")
sys.exit(1 if diff else 0)
