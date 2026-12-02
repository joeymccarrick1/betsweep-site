"""calib.py - the one place the site turns the model's raw leg probability into the number it shows and prices with.

Why: on the frozen pre-kickoff FanDuel legs the raw model has run overconfident where it disagrees with the price.
  Week 6 (1,646 graded legs): Brier raw model 0.2482 · FanDuel price 0.2380 · 50/50 blend 0.2396 (best 0.2379 at 25/75).
  Edge >= +10 legs hit 48% against a 67% raw model; edge +5..10 hit 50% vs 60%; legs the model faded (edge <= -5) hit 53% vs 44%.
  Week 5 (Underdog pick'em snapshots) told the same story: the half-way blend beat the raw number.
So every player-prop leg's shown "Model %" is  W_MODEL * raw + (1 - W_MODEL) * book-implied, and edge = shown - book.
Ranking is unchanged (the blend is monotone in raw edge); what changes is the size of the edge numbers, the parlay fair odds
and the joint probabilities, which now sit where the graded weeks say they belong. Hard edge gates in the generators were halved
to keep the same candidate pools (raw +5 == blended +2.5).

Promote-only-if-better: move W_MODEL only after a graded week's Brier (season receipt, calibration card) says a different weight
wins for the second straight week. Game-line legs (moneyline/spread/total) are priced in gamelines.py and are NOT blended here.
"""
W_MODEL = 0.5

def shrink(p, book, w=W_MODEL):
    """Shown probability for a player-prop leg. Returns p unchanged when there is no book price to blend with."""
    if p is None: return None
    if book is None: return p
    return max(0.01, min(0.99, w * p + (1 - w) * book))


# ---- owner 11/6 "real outcome ranges": per-market recalibration where a bell curve misses the shape ----
# research/recal.py (graded frozen legs, Weeks 6-8, leave-one-week-out): shown = sigmoid(c + a*logit(raw) + b*logit(book)).
# Rushing yards: c = -0.4 in every held-out week (a typical game lands below the average, so X+ overs near the projection miss more than
# the curve says) - log loss 0.6954 -> 0.6713, better in all three weeks. Longest reception: c = -0.25, better in all three weeks.
# Passing yards also improved overall but not in Week 8 - held back until Week 9 is graded (re-run research/recal.py on Tuesday).
# Receiving yards / receptions / TDs: today's 50/50 blend stays (recalibration did not beat it).
import math as _m
# 12/1 (owner's platform brief, section 5: "Perform a deep mathematical audit of every probability"): all 11,539 graded frozen legs,
# Weeks 6-12, re-scored as the site shows them. Shown said 48.8%, legs hit 48.7%; log loss 0.6553 against FanDuel's 0.6601, ahead in 6
# of 7 weeks. One part had gone stale - rushing yards. The week's best c has climbed every week since it was fitted (-0.45, -0.35, -0.40,
# -0.30, -0.25, -0.10, +0.10): rushing overs have hit more as the season has gone on (44% in Week 6, 57% in Week 12), and at c = -0.4 the
# shown number lost to FanDuel alone in Week 11 AND Week 12 (0.6919 v 0.6824, 0.6713 v 0.6446) - the second straight week the rule asks
# for. In Weeks 11-12 it showed 45.9% for legs that hit 55.9%. Rushing c -0.4 -> -0.25: the value fitted on the other six weeks for each
# held-out week (-0.20 to -0.30). Better in each of Weeks 9-12, pooled 0.6767 -> 0.6739, shown 50.1% against 50.2% hit; it gives back
# under 0.005 in Weeks 6-8. A step, not the whole way to the last two weeks. Longest reception was checked the same way and stays: it
# lost to FanDuel in Weeks 10 and 12 but beat it in Week 11, so not two weeks running. Re-run research/recal.py on Tuesdays; /tmp-free copy of this audit: research/audit_shown.py.
RECAL = {"Rushing Yards": (0.1, 0.85, -0.25), "Longest Reception": (0.1, 0.9, -0.25)}
def _lg(p): p = min(max(p, 1e-4), 1 - 1e-4); return _m.log(p / (1 - p))
# owner 11/6 ("make the change now"): per-market model weight from research/blend_weight.py (graded frozen legs Weeks 6-8, leave-one-week-out
# log loss): FanDuel alone beat the 50/50 blend pooled. Passing yards: weight 0 won every held-out week (0.1 kept so the model still moves it a
# little); receptions ~0.3; receiving yards 0.2-0.3; anytime TD 0.6-0.7 (the model adds real value there). Markets not listed keep W_MODEL.
# Rushing yards and longest reception keep their RECAL rows below (model weight ~0.1 already). Re-run blend_weight.py every Tuesday.
# owner 11/10 ("whatever is going to make us hit more often"): blend_weight.py re-run with Week 9 in (4 graded weeks). Receptions 0.3 -> 0.5
# (pooled best 0.5; 0.5 matched or beat the picked weight in all four held-out weeks). Anytime TD 0.65 -> 0.5 (pooled best 0.2-0.3, but 0.5
# beat the picked weight in every held-out week and the pooled gap is 0.001 - so half-way, not 0.2). Both gaps are small: this sizes the
# edge numbers more honestly, it does not by itself make legs hit. Passing and receiving yards unchanged.
# owner 11/18 ("strengthening our probabilities when choosing legs"): Week 10 graded (five weeks, 678 touchdown legs). FanDuel alone beat
# the 0.5 touchdown blend in Week 9 AND Week 10 (log loss by 0.012 and 0.0145; the best single-week weight was 0 both times, after 1.0, 0.7
# and 0.5 in Weeks 6-8) - the second straight week the rule asks for. Pooled best is 0.1 and the leave-one-week-out picks are 0-0.3, so
# Anytime TD 0.5 -> 0.3: a step, not the whole way (0.3 still beat 0.5 in Weeks 9-10 and gave back under 0.007 in Weeks 6-8). Where the
# model had a scorer 8+ points over the price he scored 26.5% of the time against a 26.5% price (34 legs): the lead has not been an edge.
# Receptions 0.5, receiving yards 0.25, passing 0.1 and both RECAL rows beat FanDuel alone in Week 10 again and stay.
W_MARKET = {"Passing Yards": 0.1, "Receptions": 0.5, "Receiving Yards": 0.25, "Anytime TD": 0.3}

# ---- owner 11/18 ("strengthening our probabilities when choosing legs"): research/floor_depth.py, graded frozen legs Weeks 6-10 ----
# Receiving-yards floors: where the line sits at 55-85% of the player's projection the shown % has run about 4.5 points above the hit
# rate (1,040 legs; high in every one of the five weeks at 55-70%, and at 70-85%). Deeper lines (under 55%) and lines at or over the
# projection were fine. Leave-one-week-out, taking HALF the bias measured on the other four weeks off the shown number: log loss better in
# all 5 held-out weeks (0.6841 -> 0.6814 on 1,328 legs). The full-size cut was better in 4 of 5, so half it is. The band tapers over
# 50-55% and 85-90% so a one-yard move in a line cannot jump the number.
# NOT adopted (re-run floor_depth.py on Tuesdays): the same cut on Receptions at 70-85% (4 of 5 weeks); a heavier model weight on deep
# receiving lines (2-3 of 5 weeks once the weight is fitted off-week; Week 7 carries it); deep line + model 10+ over the price (32 of 50
# player-weeks against a 52.9% price, z 1.6, cell picked after looking) - tracked, not a lead. Rushing floors need no cut (RECAL does it).
FLOOR_CUT = {"Receiving Yards": 0.0225}
FLOOR_BAND = (0.50, 0.55, 0.85, 0.90)

def floor_cut(market, line, proj):
    """What comes off an over's shown % (as a fraction) for how deep its line sits under the projection; 0 outside the band."""
    c = FLOOR_CUT.get(market)
    if not c or line is None or proj is None: return 0.0
    try: r = float(line) / float(proj)
    except Exception: return 0.0
    a, b, hi, d = FLOOR_BAND
    if not (a < r < d): return 0.0
    return c * ((r - a) / (b - a) if r < b else (1.0 if r <= hi else (d - r) / (d - hi)))

# ---- owner 11/18 morning ("Keep working"): FanDuel's shortest prices (research/floor_depth.py section 5, Weeks 6-10) ----
# In the three blend markets the hit rate climbs with the price up to about 70% and then stops: priced 68-72% hit 66.3% (416 legs),
# 72-76% hit 67.7% (381), 76-80% hit 63.4% (186). Across every market a leg at -317 or shorter lost 14.6% a leg, negative in all five
# weeks. Fitted on the other four weeks, the best slope for the price above 70% was 0 in every fold (the extra price carried no
# information); that full squeeze was better in 4 of 5 held-out weeks, and HALF of it in all 5 (+0.0002 / +0.0062 / +0.0034 / +0.0015 /
# +0.0028; log loss 0.6534 -> 0.6507 on 779 legs). At knots of 68% and 72% the half squeeze tied its worst week (-0.0000, -0.0002) and
# won the other four. So above PRICE_KNOT the price counts at half strength: -300 (75%) reads as 72.5%, -400 (80%) as 75%.
# Over side of the three blend markets only (the RECAL markets have their own fitted map; no graded unders or other markets up there).
# The edge is still shown against the REAL price, so a leg the model merely agrees with at -300 now shows a few points under it.
# NOT adopted: giving the model no credit above a short price (3 of 5 weeks on its own), squeezing the shown number itself above 68%
# (half size: 4 of 5), a flat cut for legs shown 70%+ (4 of 5; 5 of 5 only at 72%). Legs shown 70%+ still hit about 65% - the builder's
# honest chance (honest.py, capped at 68%) is the number that says so, and build_builder keeps -200 or shorter out of the short-priced tier.
PRICE_KNOT = 0.70; PRICE_SLOPE = 0.5
PRICE_MARKETS = ("Receiving Yards", "Receptions", "Passing Yards")

def squeezed(market, book):
    """FanDuel's implied % as the blend reads it (over side): above PRICE_KNOT it counts at PRICE_SLOPE strength."""
    if book is None or market not in PRICE_MARKETS or book <= PRICE_KNOT: return book
    return PRICE_KNOT + PRICE_SLOPE * (book - PRICE_KNOT)

def shown(p, book, market=None, w=W_MODEL, line=None, proj=None, player=None, ctx=None):
    """The shown % for a leg: per-market recalibration where research/recal.py found one (unders use the over side), else shrink().
    line / proj (the X of an X+ rung and the player's projection) switch on the floor cut above; without them the number is the blend
    alone. A short price is read at half strength first (squeezed()).
    player (12/1): his name switches on the two player-level rules below (nudge()): the usage swing and the touchdown shift by position.
    Without it the number is what it was. ctx: the player table to use instead of the build's own (context()), for a backtest."""
    if p is None: return None
    if book is None: return p
    mk = str(market or ""); under = mk.startswith("Under "); base = mk[6:] if under else mk
    row = (ctx if ctx is not None else context()).get(pkey(player)) if player else None
    if base in RECAL:
        a, b, c = RECAL[base]
        po, bo = (1 - p, 1 - book) if under else (p, book)
        v = 1 / (1 + _m.exp(-(c + a * _lg(po) + b * _lg(bo))))
        return nudge(max(0.01, min(0.99, 1 - v if under else v)), base, under, row)
    if w == W_MODEL: w = W_MARKET.get(base, w)
    v = shrink(p, book if under else squeezed(base, book), w); cut = floor_cut(base, line, proj)
    if cut: v = max(0.01, min(0.99, v + cut if under else v - cut))   # the under is the other side of the same line
    return nudge(v, base, under, row)

# ---- owner 11/24 ("Yeah fix that"): the floor cut's upper taper could turn two rungs a yard apart upside down ----
# Stefon Diggs, 11/23: 50+ showed 0.5133 and 51+ showed 0.5146 (projection 57.2). In the 85-90% taper the cut shrinks by c / (0.05 x proj)
# a yard, which can be more than the blended ladder falls over that yard. A higher rung can never be likelier than the rung under it, so
# after the cut a rung that the CUT lifted over the rung beneath it is brought down to it. Only pairs the cut flipped are touched (a pair
# the blend itself had the other way round is the sheet's business, not this rule's); the move is at most the taper's step.
def ladder(rungs, market):
    """rungs: one player's OVER rungs of one market as (line, raw_p, book, proj, shown). Returns {position in rungs: lowered shown}
    for the rungs the floor cut lifted above the rung under them. Empty for markets without a floor cut."""
    if market not in FLOOR_CUT: return {}
    order = sorted((i for i, r in enumerate(rungs) if r[0] is not None and r[1] is not None and r[2] is not None and r[4] is not None), key=lambda i: rungs[i][0])
    out = {}; cur = {i: rungs[i][4] for i in order}
    for a, b in zip(order, order[1:]):
        if rungs[a][0] == rungs[b][0]: continue
        if shown(rungs[a][1], rungs[a][2], market) >= shown(rungs[b][1], rungs[b][2], market) and cur[a] < cur[b]:
            cur[b] = cur[a]; out[b] = cur[a]
    return out

def ladder_legs(legs, player, market, line, raw, book, proj, p, edge=None, nd=4):
    """Apply ladder() across a list of leg dicts in place (field names passed in). Returns how many rungs moved."""
    groups = {}
    for l in legs:
        if l.get(market) in FLOOR_CUT and l.get(p) is not None: groups.setdefault((l.get(player), l.get(market)), []).append(l)
    n = 0
    for (_, mk), xs in groups.items():
        if len(xs) < 2: continue
        for i, v in ladder([(l.get(line), l.get(raw), l.get(book), l.get(proj), l.get(p)) for l in xs], mk).items():
            xs[i][p] = round(v, nd) if nd else v; n += 1
            if edge and xs[i].get(book) is not None: xs[i][edge] = round(xs[i][p] - xs[i][book], nd) if nd else xs[i][p] - xs[i][book]
    return n


# ---- 12/1 (roadmap, Model work step 4): the usage swing ----
# A player's share of his team's targets (or carries) over his last three games minus his share over the season to date, from the
# sheet's own game log (in/gamelog.json). research/usage_swing.py has what it is worth; nothing reads it for a shown number unless
# SWING_SLOPE below has that market.
import re as _re
def pkey(name):
    """a player's name for matching across tabs: lower case, letters only, generational suffixes dropped"""
    return _re.sub(r"[^a-z]", "", _re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(name or "").lower()))

def swings(values, week=None, every_week=False, min_games=4):
    """values: the game log tab as rows (first row the headers). Returns {player key: (target swing, carry swing)} as it stands going
    into `week` (default: after the last week in the log); with every_week, {(player key, week): (...)} for each week from the fifth on.
    A swing is None where the player has fewer than min_games games with a team total to share in."""
    h = {x: i for i, x in enumerate(values[0])}; rows = []
    for r in values[1:]:
        r = list(r) + [""] * (len(values[0]) - len(r))
        if not str(r[h["Week"]]).isdigit(): continue
        def n(c):
            try: return float(r[h[c]] or 0)
            except Exception: return 0.0
        rows.append((int(r[h["Week"]]), pkey(r[h["Player"]]), r[h["Team"]], n("Targets"), n("Rush Att")))
    tt, tc = {}, {}
    for w, k, tm, t, c in rows:
        tt[(tm, w)] = tt.get((tm, w), 0.0) + t; tc[(tm, w)] = tc.get((tm, w), 0.0) + c
    by = {}
    for w, k, tm, t, c in rows:
        by.setdefault(k, []).append((w, (t / tt[(tm, w)]) if tt[(tm, w)] > 0 else None, (c / tc[(tm, w)]) if tc[(tm, w)] > 0 else None))
    def one(g, wk):
        b = sorted(x for x in g if x[0] < wk); out = []
        for j in (1, 2):
            v = [x[j] for x in b if x[j] is not None]
            out.append((sum(v[-3:]) / 3 - sum(v) / len(v)) if len(v) >= min_games else None)
        return tuple(out)
    last = max(r[0] for r in rows) if rows else 0
    if every_week:
        return {(k, wk): one(g, wk) for k, g in by.items() for wk in range(5, last + 2)}
    wk = week if week is not None else last + 1
    return {k: one(g, wk) for k, g in by.items()}


# ---- 12/1 (owner: "Take the development roadmap as serious as possible"; Model work steps 4 and 5) - two player-level rules ----
# Both were fitted on the other weeks and scored on the held-out week, on every graded frozen leg of Weeks 6-12, and both take the
# module's usual half step. Re-run research/usage_swing.py and research/td_by_position.py on Tuesdays.
#
# 1. THE USAGE SWING, receiving yards. Legs on receivers whose target share over the last three games sat above their season share
#    ("share up lately", the top third: +1.5 points of share or more) hit 49.6% against 55.2% shown - under the shown number in all seven
#    weeks, and 15% a leg lost at FanDuel's price, which leans the same way (58.0%). The third whose share had dipped hit 58.2% against
#    55.0% shown. The projection and the price both chase a hot fortnight; target share comes back. shown' = sigmoid(logit(shown) + b x
#    swing): the off-week fit picked b = -4 in six folds and -6 in one, better in 6 of 7 held-out weeks (0.6743 -> 0.6723, 3,418 legs,
#    1,013 player-weeks). Half of it, b = -2: better in 6 of 7 (the seventh, Week 8, +0.0001), Weeks 11 and 12 both better. The swing is
#    capped at SWING_CAP either way, so no leg moves more than about five points.
#    NOT adopted: receptions (same sign, b = -2 every fold, 6 of 7 weeks, but Week 12 went the other way and the pooled gain is 0.0005);
#    rushing yards, where the swing in carry share points the OTHER way (share up hit 56.4% against 51.0% shown, share down 44.7% against
#    50.1%): b = +1 was better in 6 of 7 weeks but Week 10 gave back +0.0043, and the off-week fit (+2) won only 4 of 7. Both tracked.
# 2. ANYTIME TOUCHDOWN, wide receivers and tight ends. The frozen projections ran 19-20% over on WR and TE receiving touchdowns in Weeks
#    5-12 (research/nfl_chain_audit.py: 198 projected, 166 scored; 90 against 75) and 4% UNDER on running backs. In the legs: WR shown
#    28.9% scored 26.5%; TE shown 26.2% scored 22.4%; RB shown 40.3% scored 40.8%. Most of the gap is FanDuel's cut - a one-sided
#    touchdown price has it in, and the shown number is 70% that price (price 29.5% and 27.1% for WR and TE). A shift of the shown
#    chance for WR and TE: every fold picked -0.10 to -0.20 (pooled -0.15), better in 5 of 7 held-out weeks and in each of the last
#    four (Weeks 9-12). TD_SHIFT = -0.10, the smallest any fold asked for: shown 28.0% -> 26.1% against 25.2% scored. Running backs and
#    quarterbacks: every fold picked 0.
SWING_SLOPE = {"Receiving Yards": -2.0}
SWING_CAP = 0.10
TD_SHIFT = {"WR": -0.10, "TE": -0.10}
# 12/2, the cause fixed at the source (owner 12/1: "Let's follow the data"). The sheet's TD Opportunity Model turned targets into
# receiving TDs at rates fitted on 2024-25 (AUTO - Settings B188-B190, B192), and this season those ran high: Weeks 5-12, players who
# played, receiving TDs projected 343 against 278 scored (WR 198 / 166, TE 90 / 75, RB 56 / 37). One multiplier picked on the other
# weeks was 0.80-0.85 in every fold and better on the week left out in 6 of 8 (research/td_level.py), so the four rates were lowered
# 15% in the sheet. With the model's own chance lower, the same shown numbers come from HALF the shift: at the new level a shift of
# -0.05 shows WR 26.9% / TE 24.4% - exactly what -0.10 showed at the old one - against 26.5% / 22.4% scored, log loss 0.5694 both ways
# (research/td_level_legs.py). td_shift() reads which level the mirror carries, so the two changes meet in whichever build sees the
# new rates first and no page shows a double cut in between. A Tuesday re-fit of this shift must bring Weeks 6-12 to the new level
# first (td_level_legs.lvl), because their frozen chances were made at the old one.
# 12/2, an hour later, read off the published pages: the sheet's lower rates reach a leg's model chance at about half strength (this
# week's 53 WR/TE legs: the sheet's own chance 20.5% -> 19.2%, not the 17.8% a full pass-through gives - the leg board mixes the TD
# model with the player's own scoring history). With -0.05 the shown chances came out 0.4 points ABOVE where the tested rule had them
# (WR 23.95% -> 24.40%, TE 18.54% -> 18.95%, same FanDuel prices). -0.075 puts them back on the tested numbers; the Tuesday re-fit on
# legs frozen at the new level decides from there.
TD_SHIFT_NEW = {"WR": -0.075, "TE": -0.075}
TD_RATE_OLD = 0.1661          # "TD per target inside 5" before 12/2
_TD_NEW = None
def td_new_level(folder=None):
    """True when the sheet mirror's settings carry the lowered receiving-TD rates (in/settings.json: 'TD per target inside 5' under 0.15)"""
    global _TD_NEW
    if _TD_NEW is None or folder:
        import json as _j, os as _o
        _TD_NEW = False
        for d in ([folder] if folder else []) + [_o.environ.get("BS_IN") or "in", _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "in")]:
            try:
                v = _j.load(open(_o.path.join(d, "settings.json"), encoding="utf-8")); v = v.get("values", v) if isinstance(v, dict) else v
                r = next((float(x[1]) for x in v if len(x) > 1 and str(x[0]).strip() == "TD per target inside 5"), None)
                if r is not None: _TD_NEW = r < 0.15; break
            except Exception:
                continue
    return _TD_NEW
def td_shift(pos): return (TD_SHIFT_NEW if td_new_level() else TD_SHIFT).get(pos, 0.0)

def nudge(v, base, under, row):
    """v: a shown chance; row: the player's (position, target swing, carry swing) or None. The under of a line moves the other way."""
    if not row or v is None: return v
    d = 0.0
    b = SWING_SLOPE.get(base)
    if b:
        sw = row[2] if base == "Rushing Yards" else row[1]
        if sw is not None: d += b * max(-SWING_CAP, min(SWING_CAP, sw))
    if base == "Anytime TD": d += td_shift(row[0])
    if not d: return v
    return max(0.01, min(0.99, 1 / (1 + _m.exp(-(_lg(v) + (-d if under else d))))))

def table(values, week=None):
    """the player table nudge() reads, from the game log's rows: {player key: (position, target swing, carry swing)}"""
    h = {x: i for i, x in enumerate(values[0])}; pos = {}
    for r in values[1:]:
        if len(r) > h["Pos"] and r[h["Pos"]] and str(r[h["Week"]]).isdigit() and (week is None or int(r[h["Week"]]) < week): pos[pkey(r[h["Player"]])] = r[h["Pos"]]
    sw = swings(values, week=week)
    return {k: (pos.get(k), sw.get(k, (None, None))[0], sw.get(k, (None, None))[1]) for k in set(pos) | set(sw)}

_CTX = None
def context(folder=None):
    """The build's own player table, read once from the sheet mirror's game log (in/gamelog.json beside the generators, or $BS_IN).
    With the file out of reach the table is empty and every number is what it was before these rules."""
    global _CTX
    if _CTX is None or folder:
        import json as _j, os as _o
        _CTX = {}
        for d in ([folder] if folder else []) + [_o.environ.get("BS_IN") or "in", _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "in")]:
            try:
                _CTX = table(_j.load(open(_o.path.join(d, "gamelog.json"), encoding="utf-8"))["values"]); break
            except Exception:
                continue
    return _CTX
