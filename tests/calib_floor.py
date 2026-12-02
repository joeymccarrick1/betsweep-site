"""calib.py's receiving-yards floor cut and touchdown weight (11/18, research/floor_depth.py).
The number every page shows must be the calibrated one, the cut must never jump on a one-yard move or turn a player's ladder upside
down, and the under must stay the other side of the same line. Unit checks need nothing; the page checks need a built out/ and site/."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import calib as C
OUT = os.environ.get("OUT") or os.path.join(HERE, "out"); SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
ok = bad = 0
def check(c, msg):
    global ok, bad
    print(("PASS " if c else "FAIL ") + msg); ok += bool(c); bad += (not c)
RY = "Receiving Yards"; cut = C.FLOOR_CUT[RY]; a, b, hi, d = C.FLOOR_BAND
plain = C.shown(0.8, 0.7, RY)
check(abs(plain - C.shrink(0.8, 0.7, C.W_MARKET[RY])) < 1e-12, f"with no line or projection the number is the plain blend ({plain:.4f})")
check(0 < cut <= 0.03 and a < b < hi < d < 1, f"the cut is small ({cut * 100:.2f} points) and its band sits under the projection ({b:.0%}-{hi:.0%})")
check(abs(C.shown(0.8, 0.7, RY, line=42, proj=60) - (plain - cut)) < 1e-12, "a line at 70% of the projection loses the whole cut")
# 12/1: the two player-level rules (calib.nudge) - the usage swing on receiving yards and the touchdown shift for WR and TE
_up, _dn, _far = {"x": ("WR", 0.05, None)}, {"x": ("WR", -0.05, None)}, {"x": ("WR", 0.60, None)}
_b = C.shown(0.6, 0.55, RY); _u = C.shown(0.6, 0.55, RY, player="X", ctx=_up); _d = C.shown(0.6, 0.55, RY, player="X", ctx=_dn); _f = C.shown(0.6, 0.55, RY, player="X", ctx=_far)
check(_u < _b < _d and abs((_b - _u) - (_d - _b)) < 0.002, f"a receiver whose target share is up lately shows lower, one whose share dipped shows higher, by about the same ({_u:.4f} < {_b:.4f} < {_d:.4f})")
check(abs(_f - C.shown(0.6, 0.55, RY, player="X", ctx={"x": ("WR", C.SWING_CAP, None)})) < 1e-12 and _b - _f < 0.06, f"the swing is capped: no leg moves more than about five points ({(_b - _f) * 100:.1f})")
check(C.shown(0.6, 0.55, RY, player="X", ctx={"x": ("WR", None, None)}) == _b and C.shown(0.6, 0.55, RY, player="nobody", ctx=_up) == _b and C.shown(0.6, 0.55, RY) == _b, "no history, an unknown player or no name at all: the number is what it was")
_uo = C.shown(0.4, 0.45, "Under " + RY, player="X", ctx=_up)
check(_uo > C.shown(0.4, 0.45, "Under " + RY), f"the under of the same line moves the other way ({_uo:.4f})")
check(C.shown(0.5, 0.5, "Receptions", player="X", ctx=_up) == C.shown(0.5, 0.5, "Receptions") and C.shown(0.5, 0.5, "Rushing Yards", player="X", ctx={"x": ("RB", None, 0.05)}) == C.shown(0.5, 0.5, "Rushing Yards"),
      "receptions and rushing yards are not moved by a swing (tested 12/1 and held back)")
_t0 = C.shown(0.3, 0.3, "Anytime TD"); _tw = C.shown(0.3, 0.3, "Anytime TD", player="X", ctx={"x": ("WR", None, None)}); _te = C.shown(0.3, 0.3, "Anytime TD", player="X", ctx={"x": ("TE", None, None)})
_sh = C.td_shift("WR"); _exp = 1 / (1 + __import__("math").exp(-(__import__("math").log(_t0 / (1 - _t0)) + _sh)))   # -0.10 at the sheet's old TD level, -0.075 once its rates are lowered (12/2)
check(_tw == _te and _sh == C.td_shift("TE") and _sh in (-0.10, -0.075) and abs(_tw - _exp) < 1e-9 and 0.008 < _t0 - _tw < 0.03 and C.shown(0.3, 0.3, "Anytime TD", player="X", ctx={"x": ("RB", None, None)}) == _t0 and C.shown(0.3, 0.3, "Anytime TD", player="X", ctx={"x": ("QB", None, None)}) == _t0,
      f"a wide receiver's or tight end's touchdown chance comes down about two points ({(_t0 - _tw) * 100:.1f}); a running back's and a quarterback's stay")
_gl = [["Week", "Player", "Team", "Pos", "Targets", "Rush Att"]] + [[str(w), "A One", "AAA", "WR", "5" if w < 4 else "10", "0"] for w in range(1, 7)] + [[str(w), "B Two", "AAA", "RB", "5", "10"] for w in range(1, 7)]
_tb = C.table(_gl)
check(_tb["aone"][0] == "WR" and _tb["aone"][1] > 0.05 and _tb["btwo"][1] < -0.05 and abs(_tb["btwo"][2]) < 1e-9 and C.swings(_gl, week=4)["aone"] == (None, None),
      f"the player table comes from the game log: a share of the team's targets over the last three games against the season ({_tb['aone'][1]:+.3f} / {_tb['btwo'][1]:+.3f}); under four games, no swing")
check(all(C.shown(0.8, 0.7, RY, line=x, proj=60) == plain for x in (10, 24, 30, 54, 60, 75, 120)), "a deep floor, a line at the projection and a line over it are untouched")
step = max(abs(C.floor_cut(RY, r / 10, 100) - C.floor_cut(RY, (r + 1) / 10, 100)) for r in range(0, 1500))
check(step <= cut / ((b - a) * 1000) + 1e-9 and C.floor_cut(RY, 52.5, 100) == cut / 2, f"no jump anywhere along the band (largest move per 0.1% of projection {step * 100:.3f} points)")
o = C.shown(0.62, 0.55, RY, line=42, proj=60); u = C.shown(0.38, 0.45, "Under " + RY, line=42, proj=60)
check(abs(o + u - 1) < 1e-12 and u > C.shown(0.38, 0.45, "Under " + RY), f"the under is the other side of the same number ({o:.4f} + {u:.4f})")
check(all(C.shown(0.8, 0.7, m, line=42, proj=60) == C.shown(0.8, 0.7, m) for m in ("Receptions", "Passing Yards", "Anytime TD", "Rushing Yards", "Longest Reception", "Rush + Rec Yards")),
      "no other market is cut (receptions passed 4 of 5 held-out weeks, not all - re-tested on Tuesdays)")
check(all(C.shown(0.8, 0.7, RY, line=l, proj=p) == plain for l, p in (("x", 60), (42, 0), (42, None), (None, 60), (42, "")))
      and C.shown(None, 0.7, RY, line=42, proj=60) is None and C.shown(0.8, None, RY, line=42, proj=60) == 0.8, "a missing or broken line / projection / price falls back cleanly")
check(0.99 >= C.shown(0.999, 0.999, RY, line=42, proj=60) and C.shown(0.011, 0.011, RY, line=42, proj=60) >= 0.01, "the number stays inside 1-99%")
k, sl = C.PRICE_KNOT, C.PRICE_SLOPE
check(C.squeezed("Receptions", k) == k and C.squeezed("Receptions", 0.5) == 0.5 and abs(C.squeezed("Receptions", 0.78) - (k + sl * (0.78 - k))) < 1e-12 and 0 < sl < 1,
      f"a price above {k:.0%} is read at part strength ({sl}), and nothing changes at or below it")
check(all(C.squeezed(m, 0.8) == 0.8 for m in ("Rushing Yards", "Longest Reception", "Anytime TD", "Rush + Rec Yards")) and abs(C.shown(0.3, 0.8, "Under Receptions") - C.shrink(0.3, 0.8, C.W_MARKET["Receptions"])) < 1e-12,
      "only the over side of the three blend markets is squeezed")
agree = C.shown(0.78, 0.78, "Receptions")
check(abs(agree - (C.W_MARKET["Receptions"] * 0.78 + (1 - C.W_MARKET["Receptions"]) * (k + sl * 0.08))) < 1e-12 and agree < 0.78, f"a leg the model merely agrees with at -355 shows under its price ({agree:.3f} against 0.780)")
steps = [C.shown(0.7, (b + 1) / 1000, RY) - C.shown(0.7, b / 1000, RY) for b in range(500, 900)]
check(min(steps) > 0 and max(steps) <= (1 - C.W_MARKET[RY]) / 1000 + 1e-12, "a shorter price never lowers the number, and there is no jump at the knot")
wt = C.W_MARKET["Anytime TD"]
check(wt == 0.3 and abs(C.shown(0.40, 0.30, "Anytime TD") - (0.30 + wt * 0.10)) < 1e-12, f"touchdowns: the model moves the price by {wt:.0%} of its lead (11/18, two straight weeks FanDuel alone graded better)")

bd = os.path.join(OUT, "builder_data.json")
# ---- 11/24: the ladder rule on made-up rungs (Diggs 11/23: projection 57.2, 50+ and 51+ a yard apart in the upper taper) ----
def _rung(ln, raw, bk, pj=57.2): return (ln, raw, bk, pj, C.shown(raw, bk, RY, line=ln, proj=pj))
_a, _b = _rung(50, 0.5290, 0.5290), _rung(51, 0.5225, 0.5225)
_fx = C.ladder([_a, _b], RY)
check(_a[4] < _b[4] and list(_fx) == [1] and abs(_fx[1] - _a[4]) < 1e-12, f"ladder rule: a rung the cut lifted over the rung under it comes down to it (50+ {_a[4]:.4f}, 51+ {_b[4]:.4f} -> {_fx.get(1, 0):.4f})")
check(C.ladder([_b, _a], RY) == {0: _a[4]}, "ladder rule: the order the rungs arrive in does not matter")
check(C.ladder([_rung(30, 0.80, 0.80), _rung(40, 0.70, 0.70), _rung(60, 0.40, 0.40)], RY) == {}, "ladder rule: a ladder in order is left alone")
_c, _d = _rung(50, 0.50, 0.50), _rung(51, 0.53, 0.53)
check(C.ladder([_c, _d], RY) == {}, "ladder rule: a pair the blend itself had the other way round is not this rule's to move")
check(C.ladder([_a, _b], "Receptions") == {} and C.ladder([_a], RY) == {} and C.ladder([(None, 0.5, 0.5, 57.2, 0.5), _b], RY) == {}, "ladder rule: no floor-cut market, one rung, or a rung without a line = nothing moves")
_e3 = [_rung(49, 0.5360, 0.5360), _a, _b]; _f3 = C.ladder(_e3, RY)
check(all(v <= _e3[0][4] + 1e-12 for v in _f3.values()) and (not _f3 or max(_f3.values()) <= min(r[4] for r in _e3[:2]) + 1e-12), f"ladder rule: three rungs a yard apart end in order ({[round(r[4], 4) for r in _e3]} -> moved {({k: round(v, 4) for k, v in _f3.items()})})")
_lg = [{"pl": "A", "m": RY, "ln": 50, "raw_p": 0.5290, "bk": 0.5290, "proj": 57.2, "p": round(_a[4], 4), "e": 0}, {"pl": "A", "m": RY, "ln": 51, "raw_p": 0.5225, "bk": 0.5225, "proj": 57.2, "p": round(_b[4], 4), "e": 0},
       {"pl": "B", "m": RY, "ln": 51, "raw_p": 0.5225, "bk": 0.5225, "proj": 57.2, "p": round(_b[4], 4), "e": 0}]
_n = C.ladder_legs(_lg, "pl", "m", "ln", "raw_p", "bk", "proj", "p", "e")
check(_n == 1 and _lg[1]["p"] == _lg[0]["p"] and abs(_lg[1]["e"] - (_lg[1]["p"] - 0.5225)) < 1e-9 and _lg[2]["p"] == round(_b[4], 4), "ladder rule on legs: one player's rung moves with its edge, another player's same rung does not")
if os.path.exists(bd):
    L = [l for l in json.load(open(bd))["legs"] if not l.get("gl") and l.get("raw_p") is not None and l.get("bk") is not None and l.get("p") is not None]
    ry = [l for l in L if l.get("m") == RY]
    # build_builder's defense-vs-role step (defrole.py, l["dv"]) tilts the calibrated number a little afterwards; legs without it must match exactly
    # 11/24: the expected number is the formula THEN the ladder rule (calib.ladder: a rung the cut lifted over the rung under it comes down to it)
    _exp = [dict(l, p=round(C.shown(l["raw_p"], l["bk"], l.get("m"), line=l.get("ln"), proj=l.get("proj"), player=l.get("pl")), 4)) for l in L if not l.get("flat") and not str(l.get("m", "")).startswith("Under ")]
    _moved = C.ladder_legs(_exp, "pl", "m", "ln", "raw_p", "bk", "proj", "p")
    _want = {(l["pl"], l["m"], l["ln"]): l["p"] for l in _exp}
    gap = lambda l, mk: abs(l["p"] - _want.get((l["pl"], mk, l.get("ln")), C.shown(l["raw_p"], l["bk"], mk, line=l.get("ln"), proj=l.get("proj"), player=l.get("pl"))))
    off = [l for l in ry if gap(l, RY) > (0.03 if l.get("dv") else 0.00011)]; plain_n = sum(1 for l in ry if not l.get("dv"))
    check(len(ry) > 0 and not off, f"every receiving-yards leg in the builder shows the calibrated number ({plain_n} exactly, {len(ry) - plain_n} within the defense-vs-role tilt" + (f"; first off: {off[0]['pl']} {off[0]['ln']}+ shows {off[0]['p']}" if off else "") + ")")
    band = [l for l in ry if C.floor_cut(RY, l.get("ln"), l.get("proj")) > 0]; bx = [l for l in band if not l.get("dv")]
    # 12/1: the plain blend a band leg is held under is the blend with the player's usage swing on it (calib.nudge), as the leg itself has
    _pb = lambda l: C.nudge(C.shrink(l["raw_p"], C.squeezed(RY, l["bk"]), C.W_MARKET[RY]), RY, False, C.context().get(C.pkey(l["pl"])))
    check(all(l["p"] < _pb(l) + 0.00006 for l in bx) and all(abs(l["e"] - (l["p"] - l["bk"])) < 0.00011 for l in ry),
          f"{len(band)} of them sit in the band ({len(bx)} untilted, each under the plain blend); every edge is shown minus price")
    for m2 in ("Receptions", "Passing Yards"):
        xs = [l for l in L if l.get("m") == m2]; o2 = [l for l in xs if gap(l, m2) > (0.03 if l.get("dv") else 0.00011)]
        sq = sum(1 for l in xs if l["bk"] > C.PRICE_KNOT)
        check(not o2, f"every {m2.lower()} leg shows the calibrated number ({len(xs)} legs, {sq} read at part strength" + (f"; first off: {o2[0]['pl']} {o2[0]['ln']}+ shows {o2[0]['p']}" if o2 else "") + ")")
    safe = [l for l in L if l.get("tier") == "safe"]
    check(all(l["o"] > -200 and l["p"] >= 0.65 and l["raw_p"] >= l["bk"] for l in safe), f"no short-priced tier pick is priced -200 or shorter ({len(safe)} picks" + (", shortest " + str(min(l['o'] for l in safe)) if safe else "") + ")")
    red = [f"{l['pl']} {l['ln']:g}+ ({f[1]})" for l in safe for f in (l.get("fh") or []) if f[0] == "bad"]
    check(not red, "no short-priced tier pick carries one of the builder's red flags" + (f" (first: {red[0]})" if red else ""))
    thin = [f"{l['pl']} {l['ln']:g}+ {l.get('nz')}" for l in safe if not (l.get("nz") and l["nz"][1] >= 4 and l["nz"][0] * 3 < l["nz"][1])]
    check(not thin, "every short-priced tier pick has four games on record and finished under half its line in fewer than a third of them" + (f" (first: {thin[0]})" if thin else ""))
    pool = [l for l in L if l.get("sp")]
    okp = all(-199 <= l["o"] <= -130 and (l.get("tier") == "safe" or l["raw_p"] - l["bk"] >= 0.08) and not any(f[0] == "bad" for f in (l.get("fh") or [])) and l.get("nz") and l["nz"][1] >= 4 and l["nz"][0] * 3 < l["nz"][1] for l in pool)
    check(okp and len({(l["pl"], l["m"]) for l in pool}) == len(pool) and all(l.get("sp") for l in safe if -199 <= l["o"] <= -130), f"the house-slip pool is marked: -130 to -199, a tier pick or the model 8+ over, no red flag, a real role, one rung a player ({len(pool)} legs)")
    un = [l for l in L if l.get("m") == "Under " + RY and not l.get("flat")]
    offu = [l for l in un if gap(l, "Under " + RY) > (0.03 if l.get("dv") else 0.00011)]
    check(not offu, f"receiving-yards unders follow the same rule ({len(un)} legs)")
    lad = collections.defaultdict(list)
    for l in ry: lad[l["pl"]].append(l)
    flip = []
    for pl, xs in lad.items():
        xs.sort(key=lambda l: l["ln"])
        for lo, up in zip(xs, xs[1:]):
            p_lo = C.shrink(lo["raw_p"], lo["bk"], C.W_MARKET[RY]); p_up = C.shrink(up["raw_p"], up["bk"], C.W_MARKET[RY])
            if p_lo >= p_up and lo["p"] < up["p"] - 0.00011: flip.append(f"{pl} {lo['ln']:g}+ {lo['p']} under {up['ln']:g}+ {up['p']}")
    check(not flip, f"the cut turns no ladder upside down ({len(lad)} players' ladders, {_moved} rung(s) brought down by the ladder rule" + (f"; {flip[0]}" if flip else "") + ")")
    td = [l for l in L if l.get("m") == "Anytime TD" and " or " not in l["pl"] and "/" not in l["pl"]]
    offt = [l for l in td if abs(l["p"] - C.shown(l["raw_p"], l["bk"], "Anytime TD", player=l["pl"])) > (0.03 if l.get("dv") else 0.00011)]
    check(not offt, f"touchdown legs carry the new weight ({len(td)} legs" + (f"; first off: {offt[0]['pl']} shows {offt[0]['p']}" if offt else "") + ")")
else: print("note: no built builder data - page checks skipped")
pg = os.path.join(SITE, "how", "index.html")
if os.path.exists(pg):
    t = open(pg, encoding="utf-8").read()
    check(f"{b * 100:.0f} to {hi * 100:.0f} percent of a player's projection" in t and "about a third on touchdowns" in t and "counts at half strength" in t,
          "How BetSweep picks says what the numbers now do (the floor cut, the touchdown share, the short-price reading)")
print(f"{ok} passed, {bad} failed"); sys.exit(1 if bad else 0)
