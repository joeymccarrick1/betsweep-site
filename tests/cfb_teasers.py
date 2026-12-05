"""College teaser finder (/cfb/teasers/, roadmap item 9, 12/5): the kinds of move, the history file, and the page's plain verdict.
  SITE=<site dir> python3 tests/cfb_teasers.py"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); GP = os.path.join(HERE, ".."); sys.path.insert(0, GP)
import build_sport_pages as SP
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
K = SP.cfb_tease_kind
check([K(-7.5, -1.5), K(1.5, 7.5), K(-8.5, -2.5), K(-3.5, 2.5), K(-14, -8), K(7.5, 13.5), K(-4.5, 1.5), K(3.5, 9.5)] == ["k2", "k2", "k2", "z", "big", "k0", "z", "k1"],
      "kinds of move: through 3 and 7, through one, past zero, a double-digit line, through neither")
H = json.load(open(os.path.join(GP, "sports", "cfb", "teaser_hist.json")))
tot = lambda p: sum(sum(v[:2]) for k, v in H["rec"][str(p)].items() if k != "tot")
check(H["seasons"] == [2023, 2024, 2025] and H["games"] > 2500 and all(abs(tot(p) - 2 * H["games"]) < 0.05 * 2 * H["games"] for p in (6.0, 6.5, 7.0)),
      f"history: three seasons, {H['games']:,} games, both sides of every game counted at each size")
r6 = H["rec"]["6.0"]; rate = lambda k: r6[k][0] / (r6[k][0] + r6[k][1])
check(rate("k2") > rate("k1") > rate("k0") and 0.6 < rate("tot") < 0.7, f"through 3 and 7 wins most, through neither least ({rate('k2'):.3f} > {rate('k1'):.3f} > {rate('k0'):.3f}; totals {rate('tot'):.3f})")
site = os.environ.get("SITE") or os.path.join(GP, "site"); p = os.path.join(site, "cfb", "teasers", "index.html")
if os.path.exists(p):
    h = open(p, encoding="utf-8").read()
    check("needs each leg to win <b>75.2%</b>" in h and "needs each leg to win <b>76.4%</b>" in h and "needs each leg to win <b>77.5%</b>" in h, "the page states what each leg must win at -130, -140 and -150")
    v = re.findall(r"So no kind clears this price|Two of that kind clear it", h)
    check(len(v) == 3, f"one plain verdict per teaser size ({v})")
    check('href="/cfb/teasers/"' in h, "the page is in the college football menu")
else:
    check(False, f"the page was built ({p})")
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
