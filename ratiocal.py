"""ratiocal.py - the builder's per-market recalibration from graded ratios, as a module (12/4).

build_builder.py (11/4 audit, "per-market recalibration from the graded legs") replaces the model's chance for Passing Yards and Rushing
Yards with the share of graded weeks whose actual / projection ratio cleared line / projection (in/legsnaps.json, Latest Snapshot TRUE,
HIT or MISS, one ratio per week and player, the first row kept; used once a market has 150+ ratios). The builder's edge map - and so the
page's losing-zone note (data/zones.json, risk.js) - reads that chance.

The game-card best parlay (build_boards.py) checked the edge map with the chance before this step, so on 12/4 a leg the page called a
losing zone (Jayden Daniels passing yards 175+ at -158: the builder had him 5+ points over FanDuel, the boards did not) was picked and
then shown with "consider a swap". Owner 12/4, with a picture of that card: "How about instead of saying this we just find a better leg".
The boards now check this chance too. Same arithmetic as the builder's lines; tests/bp_zones.py holds the two to the same numbers.

Usage: import ratiocal; R = ratiocal.load(IN); R.p(market, line, proj) -> the chance (4 places) or None
"""
import bisect, json, os
MARKETS = ("Rushing Yards", "Passing Yards")
MIN_N = 150
def _num(x):
    try: return float(str(x).replace("%", "").replace("+", "").replace(",", ""))
    except Exception: return None
class _R:
    def __init__(self, IN):
        self.rat = {}
        try: v = json.load(open(os.path.join(IN, "legsnaps.json")))["values"]
        except Exception: return
        H = {c: i for i, c in enumerate(v[0])}; d = {m: {} for m in MARKETS}
        for r in v[1:]:
            r = r + [""] * (len(v[0]) - len(r))
            if str(r[H["Latest Snapshot"]]).upper() != "TRUE" or str(r[H["Result"]]).upper() not in ("HIT", "MISS") or r[H["Market"]] not in d: continue
            pj, ac = _num(r[H["Projection"]]), _num(r[H["Actual"]])
            if not pj or pj <= 0 or ac is None: continue
            d[r[H["Market"]]].setdefault((r[H["Week"]], r[H["Player"]]), ac / pj)
        self.rat = {m: sorted(x.values()) for m, x in d.items()}
    def n(self, market): return len(self.rat.get(market) or [])
    def p(self, market, line, proj):
        rat = self.rat.get(market)
        if not rat or len(rat) < MIN_N or not proj or proj <= 0 or not line: return None
        pe = 1 - bisect.bisect_left(rat, line / proj) / len(rat)
        return round(min(max(pe, 0.02), 0.98), 4)
def load(IN): return _R(IN)
