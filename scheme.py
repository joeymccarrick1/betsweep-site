#!/usr/bin/env python3
"""scheme.py - trenches and tendencies for every team: pass rush against pass protection, boxes against the run game, how each offence
calls a game, and who is on the field (owner 12/2: "That limit about pressure man/zone personnel groupings. I really want. Let's figure
out how to get it").

What is in hand IN SEASON, and where each number comes from:
  play-by-play (nflverse)        sacks, QB hits, scrambles, successful plays, pass rate in neutral situations
  weekly charting                blitzers, pass rushers, men in the box, play action, motion, shotgun, screens, RPO, no huddle.
                                 FTN Data via nflverse, CC BY-SA 4.0, charted within about 48 hours of a game. The credit line is a
                                 condition of the licence: it goes wherever these numbers go (CREDIT below).
  snap counts (nflverse)         receivers, tight ends, backs and defensive backs on the field per snap. A team's snaps by position over
                                 its snaps is the average number of that position on the field; on 2025 it matched the charted personnel
                                 averages at r = 0.999 by team (research/personnel_from_snaps.py).
What is NOT in hand in season: charted pressure (hurries included), man or zone, and coverage shells. The file with those comes out
after a season; in season they need a paid licence (owner's decision). The "got home" rate here - a sack, a hit on the quarterback or a
scramble, per dropback - tracked 2025's charted pressure rate at r = 0.76 for offences and 0.85 for defences
(research/pressure_proxy.py). It is a stand-in and the page says so.

None of this moves a projection. Every rate the block shows was tried on its own against this season's frozen projections, Weeks 5-12,
scored on the week left out (research/scheme_legs.py, 168 rate-and-stat pairs): none gave a steady gain - the largest, 2.6% on
quarterbacks' passing touchdowns, showed in 4 of 8 weeks; the steadiest, quarterbacks' rushing yards with more backs on the field
(-1.4%, 8 of 8 weeks, 181 player-weeks), is one result out of 168 and is on the Tuesday watch list, not in the model. Last season's
charted man/zone, coverage and personnel did no better (research/manzone_personnel_2025.py). So this is context on the game
previews, and it is labelled as context.

Only games before WEEK count.   python3 scheme.py <WEEK>  ->  out/scheme.json
    import scheme; S = scheme.read(OUT); scheme.block(S, off, dfn, names) -> html ('' when a side has no numbers)
"""
import collections, csv, gzip, html, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out")
SEASON = 2026; NV = "https://github.com/nflverse/nflverse-data/releases/download"
FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA"}
CREDIT = "Charting: FTN Data via nflverse (CC BY-SA 4.0)"
MIN_GAMES = 3; MIN_DB = 80; MIN_RUN = 50
E = html.escape


def _f(x):
    try: return float(x)
    except Exception: return 0.0


def _t(x): x = str(x or "").strip(); return FIX.get(x, x)
def _yes(v): return str(v).strip().upper() in ("TRUE", "1", "1.0")


def fetch(name, url, min_bytes=20_000, max_age_h=None):
    """A file in in/, downloaded when it is missing, too small to be real, or older than max_age_h. A failed download keeps the old copy."""
    p = os.path.join(IN, name); old = os.path.exists(p) and os.path.getsize(p) >= min_bytes
    stale = old and max_age_h is not None and (__import__("time").time() - os.path.getmtime(p)) > max_age_h * 3600
    if not old or stale:
        tmp = p + ".part"
        try:
            subprocess.run(["curl", "-sSLf", "--max-time", "120", "-o", tmp, url], check=True)
            if os.path.getsize(tmp) >= min_bytes: os.replace(tmp, p)
        except Exception as e:
            print("note: could not fetch", name, "-", str(e)[:120])
        finally:
            if os.path.exists(tmp): os.remove(tmp)
    return p if os.path.exists(p) and os.path.getsize(p) >= min_bytes else None


def weekly(in_dir=None, season=SEASON, download=True):
    """Per team and week: the sums every rate is made of. {"o": {(team, week): sums}, "d": {...}, "snap": {(team, week): sums}, "meta": {...}}"""
    global IN
    if in_dir: IN = in_dir
    get = fetch if download else (lambda name, url, **k: (os.path.join(IN, name) if os.path.exists(os.path.join(IN, name)) else None))
    pbp = get(f"pbp_{season}.csv.gz", f"{NV}/pbp/play_by_play_{season}.csv.gz", min_bytes=1_000_000)
    ftn = get(f"ftn_charting_{season}.csv", f"{NV}/ftn_charting/ftn_charting_{season}.csv", max_age_h=6)
    snp = get(f"snap_counts_{season}.csv", f"{NV}/snap_counts/snap_counts_{season}.csv")
    if not pbp: raise SystemExit("no play-by-play file: the trenches block is left out")
    C = {}
    if ftn:
        with open(ftn, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                try: C[(r["nflverse_game_id"], int(float(r["nflverse_play_id"])))] = r
                except Exception: pass
    O = collections.defaultdict(lambda: collections.defaultdict(float)); D = collections.defaultdict(lambda: collections.defaultdict(float))
    total = matched = 0; cweek = {}
    with gzip.open(pbp, "rt", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            if r.get("season_type") != "REG" or r.get("play_type") not in ("pass", "run") or not r.get("posteam") or not r.get("defteam"): continue
            if _f(r.get("two_point_attempt")) == 1: continue
            try: w = int(r["week"]); pid = int(float(r["play_id"]))
            except Exception: continue
            db = _f(r.get("qb_dropback")) == 1 and _f(r.get("qb_spike")) != 1
            ru = (not db) and r["play_type"] == "run" and _f(r.get("qb_kneel")) != 1
            if not (db or ru): continue
            ot, dt = _t(r["posteam"]), _t(r["defteam"]); c = C.get((r["game_id"], pid)); total += 1; matched += c is not None
            if c is not None:
                for t in (ot, dt): cweek[t] = max(cweek.get(t, 0), w)
            wp = r.get("wp"); neutral = wp not in ("", "NA", None) and 0.2 <= _f(wp) <= 0.8 and _f(r.get("qtr")) <= 3 and _f(r.get("down")) in (1, 2)
            for a in (O[(ot, w)], D[(dt, w)]):
                a["plays"] += 1
                if db:
                    a["db"] += 1; a["sack"] += _f(r.get("sack")) == 1; a["dsucc"] += _f(r.get("success")) == 1
                    a["home"] += _f(r.get("sack")) == 1 or _f(r.get("qb_hit")) == 1 or _f(r.get("qb_scramble")) == 1
                    if c is not None:
                        nb, nr = _f(c.get("n_blitzers")), _f(c.get("n_pass_rushers"))
                        a["dbc"] += 1; a["blitz"] += 1 <= nb <= 7; a["r5"] += 5 <= nr <= 9; a["pa"] += _yes(c.get("is_play_action")); a["screen"] += _yes(c.get("is_screen_pass"))
                else:
                    a["ru"] += 1; a["rsucc"] += _f(r.get("success")) == 1
                    if c is not None and 3 <= _f(c.get("n_defense_box")) <= 11:
                        a["ruc"] += 1; a["box"] += _f(c["n_defense_box"]); a["box8"] += _f(c["n_defense_box"]) >= 8
                if c is not None:
                    a["pc"] += 1; a["motion"] += _yes(c.get("is_motion")); a["nh"] += _yes(c.get("is_no_huddle")); a["rpo"] += _yes(c.get("is_rpo"))
                    loc = str(c.get("qb_location") or "").strip().upper()
                    if loc in ("S", "U", "P"): a["loc"] += 1; a["gun"] += loc == "S"; a["under"] += loc == "U"
                if neutral: a["neu"] += 1; a["neup"] += db
    SN = collections.defaultdict(lambda: collections.defaultdict(float))
    if snp:
        with open(snp, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") != "REG": continue
                try: w = int(r["week"])
                except Exception: continue
                s = SN[(_t(r["team"]), w)]; pos = str(r.get("position") or "").strip().upper(); o, d = _f(r.get("offense_snaps")), _f(r.get("defense_snaps"))
                s["ot"] += o / 11.0; s["dt"] += d / 11.0          # eleven men a snap: a team's snaps are its players' snaps over eleven
                if pos == "WR": s["wr"] += o
                elif pos == "TE": s["te"] += o
                elif pos in ("RB", "FB", "HB"): s["rb"] += o
                if pos in ("CB", "S", "FS", "SS", "DB"): s["dbk"] += d
    return {"o": O, "d": D, "snap": SN, "meta": {"plays": total, "matched": matched, "charted": cweek, "ftn": bool(ftn), "snaps": bool(snp)}}


# key -> (numerator, denominator, minimum denominator).  Every rate is a plain ratio of two sums.
RATES = {"home": ("home", "db", MIN_DB), "sack": ("sack", "db", MIN_DB), "dsucc": ("dsucc", "db", MIN_DB), "blitz": ("blitz", "dbc", MIN_DB), "r5": ("r5", "dbc", MIN_DB),
         "pa": ("pa", "dbc", MIN_DB), "screen": ("screen", "dbc", MIN_DB), "rsucc": ("rsucc", "ru", MIN_RUN), "box": ("box", "ruc", MIN_RUN), "box8": ("box8", "ruc", MIN_RUN),
         "motion": ("motion", "pc", 150), "nh": ("nh", "pc", 150), "rpo": ("rpo", "pc", 150), "gun": ("gun", "loc", 150), "under": ("under", "loc", 150), "neu": ("neup", "neu", 60)}
SNAP_O = {"wr": "wr", "te": "te", "rb": "rb"}; SNAP_D = {"dbk": "dbk"}


def rollup(Wk, W):
    """Team rates from the games before week W, with league ranks (1 = the highest number) and league averages."""
    teams = sorted({k[0] for side in ("o", "d") for k in Wk[side] if k[1] < W}); out = {}
    for t in teams:
        row = {"g": len({k[1] for k in Wk["o"] if k[0] == t and k[1] < W})}
        for side in ("o", "d"):
            s = collections.defaultdict(float)
            for (tm, w), v in Wk[side].items():
                if tm == t and w < W:
                    for k, x in v.items(): s[k] += x
            row[side] = {k: (round(s[n] / s[dn], 4) if s[dn] >= mn else None) for k, (n, dn, mn) in RATES.items()}
        sn = collections.defaultdict(float)
        for (tm, w), v in Wk["snap"].items():
            if tm == t and w < W:
                for k, x in v.items(): sn[k] += x
        for k, src in SNAP_O.items(): row["o"][k] = round(sn[src] / sn["ot"], 3) if sn["ot"] >= 150 else None
        for k, src in SNAP_D.items(): row["d"][k] = round(sn[src] / sn["dt"], 3) if sn["dt"] >= 150 else None
        if row["g"] >= MIN_GAMES: out[t] = row
    rank = {"o": {}, "d": {}}; lg = {"o": {}, "d": {}}
    for side in ("o", "d"):
        for k in sorted({k for r in out.values() for k in r[side]}):
            have = [(r[side][k], t) for t, r in out.items() if r[side].get(k) is not None]
            if len(have) < 20: continue
            have.sort(key=lambda x: (-x[0], x[1])); rank[side][k] = {t: i + 1 for i, (_, t) in enumerate(have)}; lg[side][k] = round(sum(v for v, _ in have) / len(have), 4)
    m = Wk["meta"]; charted = {t: w for t, w in m["charted"].items() if w < W}
    return {"week": W, "teams": out, "rank": rank, "lg": lg, "n": len(out), "credit": CREDIT if m["ftn"] else "",
            "pbp_through": max([w for (_t, w) in Wk["o"] if w < W] or [0]), "snaps_through": max([w for (_t, w) in Wk["snap"] if w < W] or [0]),
            "charted": {"plays": m["plays"], "matched": m["matched"], "through": {t: max([w for (tm, w) in Wk["o"] if tm == t and w < W and Wk["o"][(tm, w)].get("pc")] or [0]) for t in out}},
            "has": {"ftn": m["ftn"], "snaps": m["snaps"]}}


def compute(in_dir, W, season=SEASON, download=True): return rollup(weekly(in_dir, season, download), W)


def read(out_dir=None):
    try: return json.load(open(os.path.join(out_dir or OUT, "scheme.json")))
    except Exception: return None


# ---- the page block --------------------------------------------------------------------------------------------------------------------
def ordn(n):
    n = int(n); return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _v(S, t, side, k): return ((S.get("teams") or {}).get(t) or {}).get(side, {}).get(k)
def _r(S, t, side, k): return ((S.get("rank") or {}).get(side, {}).get(k) or {}).get(t)
def _pc(x): return f"{100 * x:.0f}%"


def _cell(S, t, side, k, verb, fmt=_pc, unit=""):
    v, r = _v(S, t, side, k), _r(S, t, side, k)
    if v is None: return '<td class="m">-</td>'
    return f'<td><b>{fmt(v)}</b>{unit}{f" <i>#{r}</i>" if r else ""}<small>{E(verb)}</small></td>'


def reads(S, off, dfn):
    """Up to three plain sentences where both sides, or one side by a long way, stand out. Context only: nothing here is a tested edge."""
    n = S.get("n", 32); hi = max(3, round(n / 4)); lo = n - hi + 1; out = []
    def rk(t, side, k): return _r(S, t, side, k)
    def most(r): return "the most" if r == 1 else f"{ordn(r)} most"
    def high(r): return "the highest" if r == 1 else f"the {ordn(r)}-highest"
    def low(r): r = n + 1 - r; return "the lowest" if r == 1 else f"the {ordn(r)}-lowest"
    oh, dh = rk(off, "o", "home"), rk(dfn, "d", "home")
    if oh and dh:
        if oh <= hi and dh <= hi: out.append(f"The rush has the better of it on paper: {off} quarterbacks are sacked, hit or flushed at {high(oh)} rate, and {dfn} gets home at {high(dh)}.")
        elif oh >= lo and dh >= lo: out.append(f"A clean pocket on paper: {off} quarterbacks are sacked, hit or flushed at {low(oh)} rate, and {dfn} gets home at {low(dh)}.")
    b = rk(dfn, "d", "blitz")
    if b and b <= 5: out.append(f"{dfn} blitzes on {_pc(_v(S, dfn, 'd', 'blitz'))} of dropbacks, {most(b)} in the league.")
    orr, drr = rk(off, "o", "rsucc"), rk(dfn, "d", "rsucc")
    if orr and drr:
        if orr <= hi and drr <= hi: out.append(f"The run game has room on paper: {off} runs successfully at {high(orr)} rate, and {dfn} allows successful runs at {high(drr)}.")
        elif orr >= lo and drr >= lo: out.append(f"Hard yards on the ground on paper: {off} runs successfully at {low(orr)} rate, and {dfn} allows successful runs at {low(drr)}.")
    x = rk(dfn, "d", "box8")
    if x and x <= 5: out.append(f"{dfn} puts eight or more in the box on {_pc(_v(S, dfn, 'd', 'box8'))} of runs, {most(x)} in the league.")
    te, wr = rk(off, "o", "te"), rk(off, "o", "wr")
    if te and te <= 5: out.append(f"{off} plays heavy: {_v(S, off, 'o', 'te'):.2f} tight ends on the field a snap, {most(te)} in the league.")
    elif wr and wr <= 5: out.append(f"{off} spreads it out: {_v(S, off, 'o', 'wr'):.2f} receivers on the field a snap, {most(wr)} in the league.")
    return out[:3]


CSS = (".sch td{white-space:normal;vertical-align:top;padding:7px 8px;text-align:left;width:36%} .sch td:first-child{width:28%;color:var(--mute);font-size:12.5px;padding-left:14px}"
       " .sch td b{font-family:var(--display);font-size:16px;font-weight:700} .sch td small{display:block;font-size:11.5px;line-height:1.3;color:var(--mute)}"
       " .sch thead th{text-align:left;padding:7px 8px} .sch thead th:first-child{padding-left:14px} .sch table{table-layout:fixed}"
       " .schcalls{margin:10px 14px 2px;font-size:12.5px;line-height:1.6;color:var(--ink)} .schcalls b{font-weight:700} .schcalls span{white-space:nowrap} .schcalls small{color:var(--mute);font-size:11.5px}"
       " .sch .schp{display:block;white-space:nowrap} .sch .schp small{display:inline} .pp .sch .note{margin:8px 14px 0;padding:0}"
       " .sch td i{font-style:normal;font-size:11.5px;color:var(--mute);margin-left:3px;font-variant-numeric:tabular-nums}"
       " .schmore{margin:0 14px 10px;font-size:12px;line-height:1.5;color:var(--mute)} .schmore summary{cursor:pointer;display:flex;align-items:center;min-height:40px;font-weight:600;color:var(--ink);list-style:none}"
       " .schmore summary::-webkit-details-marker{display:none} .schmore summary::after{content:\"\\25BE\";margin-left:6px;color:var(--mute)} .schmore[open] summary::after{content:\"\\25B4\"}"
       " .schmore p{margin:0 0 6px} .schmore b{color:var(--ink);font-weight:600}")


def block(S, off, dfn, names=None, own=False):
    """One offense against one defense. Returns '' when either side has no numbers (the page then simply has no block).
    own=True is a team's own page: its offense beside its own defense, with no matchup sentences."""
    if not S or off not in (S.get("teams") or {}) or dfn not in (S.get("teams") or {}): return ""
    N = names or {}; on = N.get(off, off); two = lambda x: f"{x:.2f}"; one = lambda x: f"{100 * x:.1f}%"; ftn = bool(S.get("has", {}).get("ftn"))
    rows = [("Sacked, hit or flushed", _cell(S, off, "o", "home", "of dropbacks, allowed"), _cell(S, dfn, "d", "home", "of dropbacks, forced")),
            ("Sacks", _cell(S, off, "o", "sack", "of dropbacks, taken", fmt=one), _cell(S, dfn, "d", "sack", "of dropbacks, made", fmt=one))]
    if ftn: rows.append(("Blitz", _cell(S, off, "o", "blitz", "of dropbacks, faced"), _cell(S, dfn, "d", "blitz", "of dropbacks, sent")))
    rows.append(("Successful dropbacks", _cell(S, off, "o", "dsucc", "of its dropbacks"), _cell(S, dfn, "d", "dsucc", "allowed")))
    rows.append(("Successful runs", _cell(S, off, "o", "rsucc", "of its runs"), _cell(S, dfn, "d", "rsucc", "allowed")))
    if ftn: rows.append(("Eight or more in the box", _cell(S, off, "o", "box8", "of its runs, faced"), _cell(S, dfn, "d", "box8", "of runs, used")))
    if S.get("has", {}).get("snaps") and _v(S, off, "o", "wr") is not None:
        def per(t, side, k, lab):
            v, r = _v(S, t, side, k), _r(S, t, side, k)
            return f'<span class="schp"><b>{two(v)}</b> <small>{lab}</small>{f" <i>#{r}</i>" if r else ""}</span>' if v is not None else ""
        rows.append(("On the field per snap", "<td>" + per(off, "o", "wr", "WR") + per(off, "o", "te", "TE") + per(off, "o", "rb", "RB") + "</td>", "<td>" + (per(dfn, "d", "dbk", "DB") or "-") + "</td>"))
    body = "".join(f"<tr><td>{E(lab)}</td>{a}{b}</tr>" for lab, a, b in rows)
    calls = [("neu", "pass rate in neutral spots"), ("pa", "play action"), ("gun", "shotgun"), ("motion", "motion"), ("nh", "no huddle"), ("screen", "screens"), ("rpo", "RPO")]
    cl = " · ".join(f'<span><b>{_pc(_v(S, off, "o", k))}</b> {lab} <small>{"#" + str(_r(S, off, "o", k)) if _r(S, off, "o", k) else ""}</small></span>' for k, lab in calls if _v(S, off, "o", k) is not None and (k == "neu" or ftn))
    rd = [] if own else reads(S, off, dfn); thru = (S.get("charted") or {}).get("through", {}); tw = min(thru.get(off) or 0, thru.get(dfn) or 0)
    note = "Context, not a pick: tried one at a time on weeks they had not seen, none of these rates gave a projection a steady gain." + (f" {E(S['credit'])}." if S.get("credit") else "")
    more = ("<b>Sacked, hit or flushed</b> is a sack, a hit on the quarterback or a scramble. It stands in for charted pressure, which is not published in season; last season the two agreed at r = 0.76 for offenses and 0.85 for defenses. "
            "<b>Successful</b> means the play raised the offense's expected points. <b>Neutral spots</b> are first and second downs in the first three quarters with the game within reach. "
            "<b>On the field per snap</b> is a team's snaps at that position over its snaps: receivers (WR), tight ends (TE), backs (RB), defensive backs (DB). "
            f"Ranks are of {S.get('n', 32)}; #1 is the highest number. Man or zone coverage is charted too, but that file is published only after a season."
            + (" The charted numbers are FTN Data's, by way of nflverse, under CC BY-SA 4.0; this table is shared under the same license." if S.get("credit") else ""))
    return (f'<section class="sch"><h2>In the trenches <small>{E(off) + " offense and defense" if own else E(off) + " offense, " + E(dfn) + " defense"} · games before Week {S.get("week")}{f", charted through Week {tw}" if tw and ftn else ""}</small></h2>'
            + (f'<ul class="fl">{"".join(f"<li>{E(t)}</li>" for t in rd)}</ul>' if rd else "")
            + f'<div class="tw"><table><thead><tr><th>Measure</th><th>{"Offense" if own else E(off) + " offense"}</th><th>{"Defense" if own else E(dfn) + " defense"}</th></tr></thead><tbody>{body}</tbody></table></div>'
            + (f'<p class="schcalls"><b>How the {E(on)} call it:</b> {cl}</p>' if cl else "")
            + f'<p class="note">{note}</p><details class="schmore"><summary>How to read this</summary><p>{more}</p></details></section>')


def team_block(S, t, names=None):
    """One team on its own page: its offense beside its defense, same rows and the same fold as the matchup block. '' when it has no numbers."""
    if not S or t not in (S.get("teams") or {}): return ""
    return block(S, t, t, names, own=True)


if __name__ == "__main__":
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    if not W: raise SystemExit("usage: scheme.py <WEEK>")
    os.makedirs(OUT, exist_ok=True); S = compute(IN, W)
    json.dump(S, open(os.path.join(OUT, "scheme.json"), "w"), separators=(",", ":"))
    c = S["charted"]; print(f"scheme: {S['n']} teams before Week {W}; {c['plays']} dropbacks and runs, {c['matched']} matched to the weekly charting "
                            f"({100 * c['matched'] / max(1, c['plays']):.1f}%); charting {'on file' if S['has']['ftn'] else 'MISSING - blitz, box and tendencies left out'}; "
                            f"snap counts {'on file' if S['has']['snaps'] else 'MISSING - personnel left out'}")
