#!/usr/bin/env python3
"""sweep.py - The Daily Sweep (owner 11/10: "I'd love for us to start 1-3").

One house slip per game day: about three favorites the model likes at -130 to -199 landing near +300 (a trial since 11/18, owner: "Sure
we can try it and see how it goes"; four at -300 to -200 before that - PROMO_DESK.md rule 3), low-risk legs only, on the site before the first
kickoff and graded like every other promoted bet. Why it exists: the receipts showed 0-37 on the slips we posted in Weeks 6-9 (34 of
them +477 or longer) while the short favorite slips that won in Week 9 were built in chat and never went on the record.

A Daily Sweep is an ordinary row on 'PROMO - Promoted Bets' whose Title starts with "Daily Sweep" ("Daily Sweep: Buffalo Wings", or
just "Daily Sweep"). Legs, FanDuel odds, link, Status and Result work exactly as before - grade_promos.py, the receipt's "What we
posted" block, the /b/ short links and the posters need nothing new. This module is the one place that knows the convention:

  is_sweep(title)        True when the row is a Daily Sweep
  name(title)            the title without the marker ("Buffalo Wings"); "" when the row is only called Daily Sweep
  res_kind(result)       "W" / "L" / None from the tab's Result cell (Hit, Cashed, Won ... / Missed, Lost ...)
  units(odds, kind)      profit at 1 unit and the posted FanDuel odds (+3.05 for a +305 that cashed, -1 for a miss)
  fmt_u(u)               "+2.1u"
  record(values)         season record from the whole tab: {"n", "w", "l", "u", "pending", "weeks": {week: [w, l, u]}, "noprice"}
  one_per_day(promos)    at most one Sweep per game day in build_promo's list (lowest slot keeps the name; the rest are ordinary
                         promoted bets and a warning is returned for the run log)
  risk_score(leg, bd)    the builder's risk score for a leg of builder_data.json (bad 3, watch 1, good -1, floored at 0) - the same sum
                         PROMO_DESK rule 1 uses; 2-3 = "Some risk", 4+ = "High risk"

Rules the record depends on (PROMO_DESK.md "Daily Sweep", RUNBOOK Step 3c):
  - exactly one per game day, and the row goes on the tab BEFORE the first leg kicks off. Never add, rename or re-price one afterwards.
  - nothing is invented: a row without a Result is pending and counts for nothing.

python3 sweep.py --selftest runs the cases below.
"""
import re, datetime as dt
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:   # pragma: no cover
    CT = dt.timezone(dt.timedelta(hours=-6))

PREFIX = re.compile(r"^\s*(?:the\s+)?daily\s+sweep\b\s*(?:[:\-–—·|]+\s*)?", re.I)
WIN = {"HIT", "CASHED", "CASH", "WON", "WIN", "W"}
LOSS = {"MISSED", "MISS", "LOST", "LOSS", "L"}

def is_sweep(title):
    return bool(PREFIX.match(str(title or "")))

def name(title):
    return PREFIX.sub("", str(title or ""), count=1).strip()

# The public win-loss record of promoted bets starts in Week 5 - the first week BetSweep posted promos. Until 11/22 the tab began at
# Week 6 and the one Week 5 slip on it (the Piss Missile Monday that hit, Bills @ Rams) was shown but not counted, because the tab had
# no misses for that week: one win without its week's losses is a record with the misses left out. On 11/22 the owner supplied every
# other promo of the week ("all the promos I did before the winning piss missile ... All these promos lost": nine slips, each checked
# against the Week 5 game log), so Week 5 is complete at 1-9 and counts. A row from a week BEFORE this is still shown, never counted.
RECORD_FROM = 5
# Promoted bets got their own pages on the site (/b/w<week>-<slot>/) in Week 6. A slip from an earlier week went out on BetSweep's
# social pages only: the home page's Winners shows it without a "See the slip" link and says where it was posted.
PAGES_FROM = 6

def res_kind(result):
    r = str(result or "").strip().upper()
    return "W" if r in WIN else "L" if r in LOSS else None

def _num(x):
    try: return float(str(x).replace("+", "").replace(",", "").strip())
    except Exception: return None

def promo_weeks(v):
    """Every graded promoted bet on the PROMO tab from RECORD_FROM on, by week: {week: [slips, hits, units at the posted FanDuel price]}.
    This is the season page's "Promoted bets" line (build_season.py). A row from before RECORD_FROM is never counted, whatever its result."""
    out = {}
    for r in v[1:]:
        r = list(r) + [""] * (10 - len(r)); k = res_kind(r[8]); wk = _num(r[0])
        if wk is None or k is None or int(wk) < RECORD_FROM: continue
        fdo = _num(r[4]); dec = (fdo / 100 + 1) if fdo and fdo > 0 else (100 / -fdo + 1) if fdo else None
        d = out.setdefault(int(wk), [0, 0, 0.0]); d[0] += 1; d[1] += (k == "W"); d[2] += ((dec - 1) if k == "W" else -1.0) if dec else (0.0 if k == "W" else -1.0)
    return out

def units(odds, kind):
    """profit at 1 unit. A win without a posted price cannot be valued: returns None (the caller reports it, never guesses)."""
    if kind == "L": return -1.0
    o = _num(odds)
    if kind != "W" or not o: return None
    return o / 100.0 if o > 0 else 100.0 / -o

def record(values):
    """values = in/promos.json["values"] (header + every week's rows)."""
    out = {"n": 0, "w": 0, "l": 0, "u": 0.0, "pending": 0, "weeks": {}, "noprice": 0, "total": 0}
    if not values: return out
    H = {str(c).strip().split(" (")[0]: i for i, c in enumerate(values[0])}
    need = ("Week", "Title", "FanDuel odds", "Result")
    if any(k not in H for k in need): return out
    for r in values[1:]:
        r = list(r) + [""] * (len(values[0]) - len(r))
        if not is_sweep(r[H["Title"]]): continue
        wk = _num(r[H["Week"]])
        if wk is None: continue
        out["total"] += 1
        k = res_kind(r[H["Result"]])
        if not k: out["pending"] += 1; continue
        u = units(r[H["FanDuel odds"]], k)
        if u is None: out["noprice"] += 1; u = 0.0
        d = out["weeks"].setdefault(int(wk), [0, 0, 0.0])
        out["n"] += 1; out["w" if k == "W" else "l"] += 1; out["u"] += u
        d[0 if k == "W" else 1] += 1; d[2] += u
    return out

def fmt_u(u):
    """+2.1u - one decimal, halves rounded away from zero (3.05 - 1 is 2.0499... in binary and would print as +2.0)"""
    return f"{u + (1e-9 if u >= 0 else -1e-9):+.1f}u"

def record_text(R, short=False):
    """one plain line for the hero, the receipt and the season page"""
    if not R or not R.get("n"):
        return "Record starts with the first one" if not (R or {}).get("pending") else "First one is in play - the record starts when it is graded"
    s = f'{R["w"]}–{R["l"]} · {fmt_u(R["u"])} at 1 unit each'
    if short: return s
    if R.get("pending"): s += f' · {R["pending"]} pending'
    if R.get("noprice"): s += f' · units leave out {R["noprice"]} win{"s" if R["noprice"] != 1 else ""} posted without a price'
    return s

def day_of(ms):
    """CT calendar date of a kickoff in epoch ms - the 'game day' a Sweep belongs to. Games that kick off after midnight CT do not exist
    in the NFL schedule, so the calendar date is the game day."""
    if not ms: return None
    return dt.datetime.fromtimestamp(float(ms) / 1000, CT).strftime("%Y-%m-%d")

def day_label(ms):
    return dt.datetime.fromtimestamp(float(ms) / 1000, CT).strftime("%a %-m/%-d") if ms else ""

def one_per_day(promos):
    """promos = build_promo.py's list (dicts with title, slot, first_ko, status). Sets p["sweep"], p["name"], p["day"]; returns warnings."""
    warn = []; seen = {}
    for p in sorted(promos, key=lambda x: x.get("slot") or 0):
        p["sweep"] = is_sweep(p.get("title")); p["name"] = name(p.get("title")) if p["sweep"] else ""
        p["day"] = day_of(p.get("first_ko"))
        if not p["sweep"]: continue
        if not p["day"]:
            warn.append(f'Daily Sweep slot {p.get("slot")} "{p.get("title")}": no leg matched a game, so it has no game day - shown as an ordinary promoted bet'); p["sweep"] = False; continue
        if p["day"] in seen:
            warn.append(f'two Daily Sweeps on {p["day"]}: slot {seen[p["day"]]} keeps the name, slot {p.get("slot")} "{p.get("title")}" is shown as an ordinary promoted bet - rename it on the tab (one Sweep per game day)')
            p["sweep"] = False; continue
        seen[p["day"]] = p.get("slot")
    return warn

def risk_parts(leg, bd):
    """(the plain sum of the leg's flag weights, whether it carries a tag that never washes out) - the two things the builder's page
    starts from before it adds what is live (a price that drifted, the injury / weather / owner list). The betslip sheet (slipdrawer.py)
    is handed these, so its tag is the builder's own at any moment, not the build's."""
    W = {"bad": 3, "watch": 1, "good": -1}
    def weights(fs):
        for f in fs or []:
            k = f[0] if isinstance(f, (list, tuple)) and f else (f.get("k") if isinstance(f, dict) else f)
            t = f[1] if isinstance(f, (list, tuple)) and len(f) > 1 else (f.get("tag") if isinstance(f, dict) else None)
            if t in TAG_W: yield TAG_W[t]
            elif k in W: yield W[k]
    s = sum(weights(leg.get("fh"))) + sum(weights(((bd or {}).get("pf") or {}).get(leg.get("pl"))))
    # owner 11/15: these never wash out against good flags - a leg carrying one is at least "Some risk" and stays off slips and promos
    # (Dalton Schultz 20+ yards rode four Week 10 slips from a losing price zone because three good flags cancelled the bad one)
    tags = {f[1] for f in list(leg.get("fh") or []) + list(((bd or {}).get("pf") or {}).get(leg.get("pl")) or []) if isinstance(f, (list, tuple)) and len(f) > 1}
    return s, bool(tags & HARD_RISK)

def risk_score(leg, bd):
    """leg = a builder_data.json leg (fh = [[kind, tag], ...] or [kind, ...]); bd["pf"][player] = the player-level flags."""
    s, hard = risk_parts(leg, bd)
    if hard: s = max(s, 2)
    return max(0, s)

# owner 11/15 ("grade the flags themselves"): per-tag weights that replace the kind's default when the graded record says so
# (flag_grade.py, research/flag_grades_w8_w9.json). The builder's JS reads the same table from the data file (DATA["tw"]).
#   Soft matchup (shown as good): legs carrying it hit 8.7 pts under their price, both weeks negative, 136 player-weeks - it no longer
#   takes a point off the risk score.
#   Matchup shifting (shown as info, weight 0 by kind): 11/17 grade of Weeks 8-10 (research/flag_grades_w8_w10.json) - legs carrying it
#   hit 7.7 pts under their price, under in all three weeks (-0.9 / -10.6 / -10.1), 198 player-weeks, t -2.9. It now adds one watch point.
#   Soft matchup held: 6.3 under over the three weeks, under in each (195 player-weeks).
#   Volatile (shown as watch, +1 by kind): 11/17 walk-forward count (flag_stats.py, Weeks 7-10) - players the flag would have named went
#   on to hit 3.2 points under their prices, the unflagged rest 3.4 under. It does not separate, and under the low-risk-only slip rule a
#   watch point can be the one that drops a usable leg. Owner 11/17, asked whether to demote it: "Sure". Weight 0 = no risk point and,
#   like every failed tag, off the builder and the boards; the player page still shows it. Re-check on Tuesdays (flag_stats prints it).
#   The form flags (12/1, owner: "Let's follow the data" - research/form_flags_grade.py, one vote per player a week, Weeks 6-12, hit rate
#   less the no-vig price): Hot L3 -4.9 points (253 player-weeks, under its price in 6 of 7 weeks; receiving legs -6.7), <volume> up -1.7
#   (155), no flag -1.1 (749), Cold L3 -0.2 (199), <volume> down +2.6 (95). The two the site called good were the worst and the two it
#   charged three risk points for were level with or better than the rest, so all of them go to weight 0: no point on or off, and - like
#   every failed tag - off the builder and the boards (the player page shows them as context, with this record in the sentence).
#   CHALLENGER, re-read on Tuesdays (flag_stats prints "form"): Hot L3 as +1. It is one week short of "under in every week graded".
TAG_W = {"Soft matchup": 0, "Matchup shifting": 1, "Volatile": 0,
         "Hot L3": 0, "Cold L3": 0, "Targets up": 0, "Targets down": 0, "Carries up": 0, "Carries down": 0, "Attempts up": 0, "Attempts down": 0}

GL_MARKETS = ("spread", "total", "moneyline", "ml")
def shared(promos):
    """Posted slips that fail together (owner 11/17: "I want all four" - the overlap check). The slip log's last 16 losses before it:
    12 on one quarterback's passing night, and both slips posted that Monday needed him. For every pair of open promos (no result yet,
    not hidden) the players both lean on - a leg of any kind on the same player - and the game lines or either-or pairs both
    carry word for word. Sets p["shares"] = [{"slot", "title", "who": [...], "lines": [...]}] on every promo (empty when it
    shares nothing) and returns one line per overlapping pair for the build log. Pure: promos are build_promo's dicts."""
    import re as _re
    def split(p):
        who, lines = {}, set()
        for l in p.get("legs") or []:
            mk = str(l.get("market") or "").strip(); w = str(l.get("who") or "").strip()
            if not w: continue
            if mk.lower() in GL_MARKETS: lines.add(w); continue
            # an either-or leg ("A or B" to score) can still hit when one of the two has a quiet night, so it is not a leg the two
            # slips fail on together - unless both slips carry the very same pair, which then counts like a shared line
            if _re.search(r"\s+or\s+", w, flags=_re.I): lines.add(w); continue
            who.setdefault(w, []).append(mk)
        return who, lines
    for p in promos: p["shares"] = []
    live = [p for p in promos if not str(p.get("result") or "").strip() and str(p.get("status") or "LIVE").upper() != "HIDDEN"]
    out = []
    for i, a in enumerate(live):
        wa, la = split(a)
        for b in live[i + 1:]:
            wb, lb = split(b); both = [n for n in wa if n in wb]; lines = sorted(la & lb)
            if not both and not lines: continue
            a["shares"].append({"slot": b.get("slot"), "title": b.get("title"), "who": both, "lines": lines})
            b["shares"].append({"slot": a.get("slot"), "title": a.get("title"), "who": both, "lines": lines})
            out.append(f"slots {a.get('slot')} and {b.get('slot')} ('{a.get('title')}' / '{b.get('title')}') share " + ", ".join(both + lines)
                       + ": one quiet night sinks both. Post one, or build the second for the other script.")
    return out

def share_note(p):
    """The sentence a card carries when another open slip leans on the same player or line ("" when none)."""
    sh = [x for x in (p.get("shares") or []) if x.get("who") or x.get("lines")]
    if not sh or str(p.get("result") or "").strip(): return ""
    def names(v): return v[0] if len(v) == 1 else ", ".join(v[:-1]) + " and " + v[-1]
    x = sh[0]; what = names((x.get("who") or []) + (x.get("lines") or [])); n = len((x.get("who") or []) + (x.get("lines") or []))
    more = f" (and {len(sh) - 1} more slip{'s' if len(sh) > 2 else ''})" if len(sh) > 1 else ""
    return f"Also riding {what}: {x.get('title')}{more}. If {'that misses' if n == 1 else 'those miss'}, both slips lose - play one, or size the two as one bet."

def dependence(legs, qb_of=None):
    """Legs that fail together (owner 11/15). legs = builder legs (pl, pos, tm, m, g). Returns warnings for a slip where 3+ legs, or more
    than half of a 3+ leg slip, need one team's passing game: the quarterback's passing legs and his pass catchers' receiving legs."""
    PASS = ("Passing Yards", "Receiving Yards", "Receptions", "Longest Reception", "Passing TDs", "Completions")
    by = {}
    for l in legs:
        if l.get("gl") or str(l.get("m", "")).startswith("Under") or l.get("m") not in PASS: continue
        by.setdefault(l.get("tm"), []).append(l)
    out = []
    for tm, ls in by.items():
        if tm and len(ls) >= 2 and (len(ls) >= 3 or len(ls) * 2 > len(legs)) and len(legs) >= 3:
            qb = (qb_of or {}).get(tm)
            out.append(f'{len(ls)} of {len(legs)} legs need {tm}\'s passing game ({", ".join(sorted({x["pl"] for x in ls}))}): one bad day from {qb or "the quarterback"} sinks them together')
    return out

# 12/5: "No model read" - a price-only leg (nmlegs.py) is at least Some risk whatever its other flags (keep the builder page's riskScore in step)
HARD_RISK = {"Losing zone", "Fringe role", "Blowout script", "Target squeeze", "Losing side", "Near-zero risk", "Avoid (BetSweep)", "No model read"}

def risk_tag(score):
    return "High risk" if score >= 4 else "Some risk" if score >= 2 else ""

def selftest():
    bad = 0
    def eq(got, want, what):
        nonlocal bad
        if got != want: bad += 1; print(f"FAIL {what}: got {got!r}, want {want!r}")
    for t, w, n in (("Daily Sweep: Buffalo Wings", True, "Buffalo Wings"), ("daily sweep", True, ""), ("The Daily Sweep – TNF", True, "TNF"),
                    ("Daily Sweep | Bear Down", True, "Bear Down"), ("Daily Sweeper", False, ""), ("Trick or Treat Sweep", False, ""),
                    ("The Clean Sweep", False, ""), ("Sunday Sweep: 11 Games", False, ""), ("  DAILY  SWEEP - Chalk", True, "Chalk")):
        eq(is_sweep(t), w, f"is_sweep({t})")
        if w: eq(name(t), n, f"name({t})")
    eq(res_kind("Hit"), "W", "Hit"); eq(res_kind("missed"), "L", "missed"); eq(res_kind(""), None, "blank"); eq(res_kind("PENDING"), None, "pending")
    eq(round(units("305", "W"), 2), 3.05, "+305 win"); eq(round(units("-120", "W"), 3), 0.833, "-120 win"); eq(units("305", "L"), -1.0, "loss"); eq(units("", "W"), None, "win, no price")
    vals = [["Week", "Slot", "Title", "Legs (one per line: who | market | FanDuel odds)", "FanDuel odds", "FanDuel link", "Status", "Caption", "Result", "Posted"],
            ["9", "8", "Buffalo Wings", "", "363", "", "HIDDEN", "", "Missed", ""],
            ["10", "1", "Daily Sweep: TNF", "", "305", "", "LIVE", "", "Hit", ""],
            ["10", "2", "Daily Sweep: Sunday", "", "+340", "", "LIVE", "", "Missed", ""],
            ["10", "3", "Piss Missile Monday", "", "4613", "", "LIVE", "", "Missed", ""],
            ["10", "4", "Daily Sweep: MNF", "", "290", "", "LIVE", "", "", ""],
            ["11", "1", "Daily Sweep", "", "", "", "LIVE", "", "Hit"]]
    R = record(vals)
    eq((R["n"], R["w"], R["l"], round(R["u"], 2), R["pending"], R["noprice"], R["total"]), (3, 2, 1, 2.05, 1, 1, 4), "record")
    eq(R["weeks"].get(10), [1, 1, 2.05], "week 10"); eq(R["weeks"].get(11), [1, 0, 0.0], "week 11")
    eq(record_text(R), "2–1 · +2.1u at 1 unit each · 1 pending · units leave out 1 win posted without a price", "record_text")
    eq(fmt_u(2.05), "+2.1u", "fmt_u half up"); eq(fmt_u(-1.0), "-1.0u", "fmt_u loss"); eq(fmt_u(0.0), "+0.0u", "fmt_u zero")
    eq(record_text(record(vals[:2])), "Record starts with the first one", "empty record")
    thu = dt.datetime(2026, 11, 12, 19, 15, tzinfo=CT).timestamp() * 1000; sun = dt.datetime(2026, 11, 15, 12, 0, tzinfo=CT).timestamp() * 1000
    ps = [{"title": "Daily Sweep: A", "slot": 2, "first_ko": thu}, {"title": "Daily Sweep: B", "slot": 1, "first_ko": thu}, {"title": "Daily Sweep", "slot": 3, "first_ko": sun},
          {"title": "Lotto", "slot": 4, "first_ko": sun}, {"title": "Daily Sweep: C", "slot": 5, "first_ko": None}]
    w = one_per_day(ps)
    eq([(p["slot"], p["sweep"], p["day"]) for p in sorted(ps, key=lambda x: x["slot"])], [(1, True, "2026-11-12"), (2, False, "2026-11-12"), (3, True, "2026-11-15"), (4, False, "2026-11-15"), (5, False, None)], "one_per_day")
    eq(len(w), 2, "one_per_day warnings")
    eq(day_label(thu), "Thu 11/12", "day_label")
    bd = {"pf": {"A": [["watch", "x"]], "B": [["bad", "x"], ["good", "y"]]}}
    eq(risk_score({"pl": "A", "fh": [["watch", "t"]]}, bd), 2, "risk A"); eq(risk_score({"pl": "B", "fh": []}, bd), 2, "risk B"); eq(risk_score({"pl": "C", "fh": [["good", "g"]]}, bd), 0, "risk floor")
    eq(risk_score({"pl": "C", "fh": [["bad", "x"], ["good", "Soft matchup"], ["good", "g"]]}, bd), 2, "soft matchup takes nothing off")
    eq(risk_score({"pl": "C", "fh": [["bad", "Losing zone"], ["good", "g"], ["good", "g"], ["good", "g"]]}, bd), 2, "hard tag floor")
    eq(len(dependence([{"pl": "a", "tm": "X", "m": "Receptions"}, {"pl": "b", "tm": "X", "m": "Receiving Yards"}, {"pl": "c", "tm": "Y", "m": "Rushing Yards"}])), 1, "two of three on one passing game")
    eq(len(dependence([{"pl": "a", "tm": "X", "m": "Receptions"}, {"pl": "b", "tm": "Z", "m": "Receiving Yards"}, {"pl": "c", "tm": "Y", "m": "Rushing Yards"}])), 0, "spread out")
    eq(risk_tag(4), "High risk", "tag 4"); eq(risk_tag(2), "Some risk", "tag 2"); eq(risk_tag(1), "", "tag 1")
    eq(risk_parts({"pl": "C", "fh": [["bad", "Losing zone"], ["good", "g"], ["good", "g"], ["good", "g"]]}, bd), (0, True), "risk_parts: the plain sum and the hard tag"); eq(risk_parts({"pl": "C", "fh": [["good", "g"], ["good", "g"]]}, bd), (-2, False), "risk_parts keeps a sum below zero")
    print(f"sweep selftest: {'ok' if not bad else str(bad) + ' failed'}"); return bad

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest": sys.exit(1 if selftest() else 0)
    print(__doc__)
