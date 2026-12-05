#!/usr/bin/env python3
"""NBA Matchup Boards - the first page of BetSweep beyond the NFL (PREVIEW, not in the menu).

Owner 11/22 3:27 PM: "Let's start adding nba, college football, and epl. I want each sport to basically look exactly like everything
we've built for NFL." The same hour he answered three questions: prices - "I will upgrade but start without prices"; the data jobs -
"Yes add them"; college football - "Post season game lines".

    python3 build_nba.py {clone}          the hourly build: reads nba/board.json from the feeds-sports branch through the clone
    python3 build_nba.py --board FILE     a board file on disk (tests, local work)
Writes out/nba-boards.html; build_site.py places it at /nba/. With no board in reach it writes nothing and removes a page left over
from an earlier run, so a dead feed can never leave an old slate looking current.

How it is made to look like the NFL boards: it wears the NFL boards' own stylesheet (the <style> block of template.html, read at build
time) and writes the same markup - section.card, header.hd with the two badges and the score, div.ginfo, ul.col with li.dsum / li.inj /
li.pl > button.prow + div.pdetail, span.sc stat chips coloured by what the defense allows. Only what the NBA needs and the NFL page has
no word for is new (.nb* classes, in NB_CSS, on the site's own colour variables).

What is NOT here yet, and the page says so: FanDuel prices (so no edges, no best parlay, no betslip buttons), and any pick. The numbers
are the model's alone (sports/nba, checked on 2026-27 results in a walk-forward test) and must be graded night by night before any of
them is promoted (that nightly grading is the next thing to build; the page does not claim it) - the owner's own
rule that a new tier starts tracked, not a lead.

The board file is written by sports/nba/publish.py in the feeds-sports job (that is where pandas lives). Every number on the page is
copied from it; this script computes only ranks for display (who is tonight's Nth guard by projected points), bar widths and colours.
"""
import datetime as dt, html, json, os, re, subprocess, sys
import sport_slip as SS

import sport_nav
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
E = lambda s: html.escape(str(s), quote=True)
PAGE = os.path.join(OUT, "nba-boards.html")
GRP = {"G": "Guard", "F": "Forward", "C": "Center"}
from sports.nba import positions as PS           # owner 11/23 7:37 AM: the five positions, from ESPN's depth charts (plain Python: no pandas in this build)
GRPS = {"G": "guards", "F": "forwards", "C": "centers"}
STATS = [("pts", "points", "Points"), ("reb", "rebounds", "Rebounds"), ("ast", "assists", "Assists"), ("fg3", "threes", "Threes")]
# a nickname that is more than the last word of the team's name (ESPN's short name is used when the mirror carries it)
NICK = {"Portland Trail Blazers": "Trail Blazers"}
SWOOSH = ('<svg class="swoosh" viewBox="0 0 220 30" aria-hidden="true"><circle cx="9" cy="23" r="5.5" fill="none" stroke="#d7332a" stroke-width="3"/><path d="M15 23.5 C 70 27.5, 130 27, 168 20 C 186 16.5, 198 10, 206 3" fill="none" stroke="#d7332a" stroke-width="3.4" stroke-linecap="round"/><path d="M194 4 L 207.5 1.8 L 207 15" fill="none" stroke="#d7332a" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
# team colours when the mirror did not carry them (ESPN's own, 2026-27)
COL = {"ATL": ("c8102e", "fdb927"), "BOS": ("008348", "ffffff"), "BKN": ("000000", "ffffff"), "CHA": ("008ca8", "1d1060"), "CHI": ("ce1141", "000000"), "CLE": ("860038", "bc945c"),
       "DAL": ("0064b1", "bbc4ca"), "DEN": ("0e2240", "fec524"), "DET": ("1d428a", "c8102e"), "GS": ("fdb927", "1d428a"), "HOU": ("ce1141", "000000"), "IND": ("0c2340", "ffd520"),
       "LAC": ("12173f", "c8102e"), "LAL": ("5c2f83", "fdb927"), "MEM": ("5d76a9", "12173f"), "MIA": ("98002e", "000000"), "MIL": ("00471b", "eee1c6"), "MIN": ("266092", "79bc43"),
       "NO": ("0a2240", "b4975a"), "NY": ("1d428a", "f58426"), "OKC": ("007ac1", "ef3b24"), "ORL": ("0150b5", "9ca0a4"), "PHI": ("1d428a", "e01234"), "PHX": ("29127a", "e56020"),
       "POR": ("e03a3e", "000000"), "SAC": ("5a2d81", "6a7a82"), "SA": ("000000", "c4ced4"), "TOR": ("d91244", "000000"), "UTAH": ("4e008e", "79a3dc"), "WSH": ("e31837", "002b5c")}


FORMAT = 2   # sports/nba/publish.py FORMAT: the board shape this page reads


def nba_day(now=None):
    """the NBA day now: the Central date four hours ago, so a game that ends after midnight still belongs to the night it tipped (publish.py picks its day the same way)"""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        d = now.astimezone(ZoneInfo("America/Chicago"))
    except Exception:
        d = now.astimezone(dt.timezone(dt.timedelta(hours=-6)))
    return (d - dt.timedelta(hours=4)).date().isoformat()


def usable(B, now=None, any_day=False):
    """(ok, why not). A board is drawn only if it is in the shape this page reads, has games, and is not for a day already over:
    the feed job keeps its last good board when a run fails, so an old one can sit on the branch looking like today's."""
    if not B or not isinstance(B, dict): return False, "no nba/board.json in reach on the feeds-sports branch"
    if B.get("format") != FORMAT: return False, f"the board is format {B.get('format')!r}, this page reads format {FORMAT} (the feed job has not run with the matching publish.py yet)"
    if not B.get("games") or not B.get("players"): return False, "the board holds no games"
    if not any_day and str(B.get("day")) < nba_day(now): return False, f"the board is for {B.get('day')}, a day already over (today is {nba_day(now)}): the feed job is not producing a new one"
    return True, ""


def load(clone=None, path=None):
    if path:
        return json.load(open(path, encoding="utf-8"))
    if not clone or not os.path.isdir(clone):
        return None
    subprocess.run(["git", "-C", clone, "fetch", "-q", "--depth", "1", "origin", "+feeds-sports:refs/remotes/origin/feeds-sports"], capture_output=True, text=True)
    return feed_file(clone, "nba/board.json")


def feed_file(clone, name):
    """a JSON file of the feeds-sports branch as the clone last fetched it, or None"""
    if not clone or not os.path.isdir(clone):
        return None
    r = subprocess.run(["git", "-C", clone, "show", f"origin/feeds-sports:{name}"], capture_output=True)
    if r.returncode != 0:
        return None
    try: return json.loads(r.stdout)
    except Exception: return None


RSTAT = (("pts", "Points"), ("reb", "Rebounds"), ("ast", "Assists"), ("fg3", "Threes"))
RBUCKET = ("under 20%", "20 to 40%", "40 to 60%", "60 to 80%", "80% and up")


def day_label(day):
    try: d = dt.date.fromisoformat(day); return f"{d.strftime('%a')} {d.month}/{d.day}"
    except Exception: return str(day)


def record_block(R):
    """The grading record (sports/nba/grade.py), as the page shows it. Three states, each saying only what is true:
    no record file in reach - nothing is shown; a record with no graded game yet - it says how many games are locked and waiting;
    graded games - mean misses for the model and for a season average on the same players, the chance ladders against what happened,
    the nights, and what was left out. While the record is small the block says so."""
    if not R or not isinstance(R.get("total"), dict):
        return ""
    from sports.nba import grade as G
    S = G.summary(R)
    missed = len(R.get("missed") or {})
    if not S:
        w = R.get("waiting") or 0
        return ('<p class="nbrec none" id="nbrec"><b>Grading has started.</b> '
                + (f'{w} game{"s are" if w != 1 else " is"} locked and waiting for {"their box scores" if w != 1 else "its box score"}; the first results appear here.' if w
                   else 'Each game is locked at tip and scored against its box score; the first results appear here.') + '</p>')
    T = R["total"]
    f1 = lambda x: f"{x:.1f}"
    lead = S["stats"].get("pts")
    head = (f'<summary><b>Graded so far</b><span class="nbrc-n">{S["games"]} game{"s" if S["games"] != 1 else ""} · {S["players"]} player-games</span>'
            + (f'<span class="nbrc-l">points off by {f1(lead["model"])} <i>(season average {f1(lead["base"])})</i></span>' if lead else '') + '</summary>')
    rows = ""
    for k, lab in RSTAT:
        x = S["stats"].get(k)
        if not x: continue
        m, b = f1(x["model"]), f1(x["base"])
        who = "same" if m == b else ("model" if x["model"] < x["base"] else "average")
        rows += (f'<tr data-k="{k}"><th>{lab}</th><td class="{"win" if who == "model" else ""}">{m}</td><td class="{"win" if who == "average" else ""}">{b}</td>'
                 f'<td class="nbrc-w">{"model closer" if who == "model" else ("season average closer" if who == "average" else "the same")}</td></tr>')
    table = ('<table class="nbrc-t"><thead><tr><th>Average miss</th><th>Model</th><th>Season avg</th><th></th></tr></thead><tbody>' + rows + '</tbody></table>')
    mn = S.get("min")
    notes = []
    if mn: notes.append(f'Minutes were off by {f1(mn["mae"])} a player on average.')
    if S["dnp"]: notes.append(f'{S["dnp"]} player{"s" if S["dnp"] != 1 else ""} the board projected did not play; they are counted here, not in the averages.')
    if missed: notes.append(f'{missed} game{"s" if missed != 1 else ""} could not be graded: no board had been built before the tip.')
    # the chance ladders, all four stats together: of the lines given a chance in each band, how many were reached
    cal = [[sum(T["cal"][k][i][j] for k, _ in RSTAT) for j in range(3)] for i in range(len(RBUCKET))]
    crow = "".join(f'<tr><th>{RBUCKET[i]}</th><td>{round(100 * c[1] / c[0])}%</td><td>{round(100 * c[2] / c[0])}%</td><td class="nbrc-w">{c[0]} lines</td></tr>' for i, c in enumerate(cal) if c[0])
    ctab = ('<table class="nbrc-t nbrc-c"><thead><tr><th>Chance the board gave</th><th>Happened</th><th>Board said</th><th></th></tr></thead><tbody>' + crow + '</tbody></table>') if crow else ""
    nights = ""
    for n in (R.get("nights") or [])[-5:][::-1]:
        st = n["stats"]["pts"]
        nights += (f'<li><b>{E(day_label(n["day"]))}</b> {n["games"]} game{"s" if n["games"] != 1 else ""}, {n["players"]} player-games'
                   + (f', points off by {f1(st["model"] / st["n"])} (season average {f1(st["base"] / st["n"])})' if st["n"] else '') + '</li>')
    early = ('<p class="nbrc-early">Early days: ' + (f'{S["games"]} games are' if S["games"] != 1 else 'one game is') + ' too few to judge a model by. Nothing here is a pick yet.</p>') if S["games"] < 30 else ""
    how = ('<p class="nbrc-how">Each game\'s numbers are locked from the last board built before its tip and are not changed afterwards. '
           'The model and the season average are scored on the same players, against the box score.</p>')
    return (f'<details class="nbrec" id="nbrec">{head}<div class="nbrc-b">{early}{table}' + (f'<p class="nbrc-notes">{" ".join(notes)}</p>' if notes else '')
            + ctab + (f'<ul class="nbrc-nights">{nights}</ul>' if nights else '') + how + '</div></details>')




def lum(h):
    h = h.lstrip("#"); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return 0.2126 * r + 0.7152 * g + 0.0722 * b
WORD = {"pts": "points", "reb": "rebounds", "ast": "assists", "fg3": "threes"}


def wash(tl, tr, al=None, ar=None):
    """the NFL header's wash of each side's colour (helmets.py .hd.wash reads --wa and --wb; owner 12/1 1:53 PM: "I also want the other
    sports to look like how we've made nfl look. With gradient colors")"""
    def c(t, ab):
        p = (t or {}).get("color") or COL.get(ab, ("",))[0]
        return f"#{p}" if re.fullmatch(r"[0-9a-fA-F]{6}", str(p)) else "transparent"
    return f"--wa:{c(tl, al)};--wb:{c(tr, ar)}"


def badge(ab, t):
    p, s = (t.get("color") or COL.get(ab, ("444444", "999999"))[0]), (t.get("alt") or COL.get(ab, ("444444", "999999"))[1])
    if not re.fullmatch(r"[0-9a-fA-F]{6}", str(p)): p = "444444"
    if not re.fullmatch(r"[0-9a-fA-F]{6}", str(s)): s = "999999"
    ink = "#101820" if lum(p) > 0.45 else "#ffffff"
    return f'<span class="badge" style="--p:#{p};--s:#{s};--ink:{ink}">{E(ab)}</span>'
def nick(t):
    n = t.get("name") or ""
    return t.get("short") or NICK.get(n) or (n.split(" ")[-1] if n else "")
def rank_color(r, n=30):
    """the NFL boards' scale, stretched over 30 teams: 1 (allows the most) green -> 30 (allows the least) red"""
    t = (r - 1) / (n - 1)
    if t < 0.5: h = 140 - 95 * (t / 0.5); l = 0.30 + 0.08 * (t / 0.5)
    else: h = 45 - 45 * ((t - 0.5) / 0.5); l = 0.38 - 0.10 * ((t - 0.5) / 0.5)
    return f"hsl({h:.0f} 62% {l * 100:.0f}%)"
# ---- the literal matchup (owner 12/2 10:29 AM: "NBA also needs to be fixed with matchups. Needs to be that teams position stats ranking vs
# opponent defensive ranking against that positions stats"). The board carries, for each team, what its own players at a position
# produce a game and what it allows a game to that position (sports/nba/model.position_grid: [rank, per game, rank over its last 10];
# B["mu"] says whether "position" is the five positions or ESPN's three groups). A matchup is the team's own row against the other
# side's allowed row - the NFL boards' "KC #7 vs LA #29". A board from before 12/2 has no such rows: the page then shows what it
# showed before (the opponent's defense against guards / forwards / centers).
def mu_meta(B): return B.get("mu") or {}
def mu_key(B, p): return (p.get("pos") if mu_meta(B).get("by") == "pos" else p.get("grp"))
def mu_plural(B, k): return (PS.PLURAL if mu_meta(B).get("by") == "pos" else GRPS).get(k) or "players at that position"
def mu_pair(B, team, opp, k, stat):
    """(own [rank, per game, rank last N], allowed by the other side [rank, per game, rank last N]) or (None, None)"""
    T = B.get("teams") or {}
    a = ((((T.get(team) or {}).get("pos") or {}).get("off") or {}).get(k) or {}).get(stat)
    b = ((((T.get(opp) or {}).get("pos") or {}).get("def") or {}).get(k) or {}).get(stat)
    return (a, b) if (a and b) else (None, None)
def mu_miss(B, team, k):
    """{"share", "names"} when players out tonight scored a fifth or more of this team's season points at the position (the board's
    teams[x]["pos"]["miss"], sports/nba/model.position_absent) - the rank beside it is then not tonight's team - else None"""
    m = ((((B.get("teams") or {}).get(team) or {}).get("pos") or {}).get("miss") or {}).get(k)
    return m if (m and m.get("names")) else None
def _and(names):
    names = [str(x) for x in names]
    return names[0] if len(names) == 1 else (", ".join(names[:-1]) + " and " + names[-1])
def miss_words(team, m):
    """'Cade Cunningham and Ebuka Okorie (92% of DET's points there) are out tonight'"""
    return f"{_and(m['names'])} ({round(100 * m['share'])}% of {team}'s points there) {'is' if len(m['names']) == 1 else 'are'} out tonight"
def mu_tip(B, team, opp, k, word, a, b):
    n = mu_meta(B).get("n") or 30; L = mu_meta(B).get("last") or 10; pl = mu_plural(B, k)
    return (f"{team} {pl} #{a[0]} of {n} in {word} ({a[1]:g} a game" + (f"; last {L}: #{a[2]}" if a[2] else "") + ") | "
            f"{opp} allows {pl} the #{b[0]} most ({b[1]:g} a game" + (f"; last {L}: #{b[2]}" if b[2] else "") + ")"
            + (f" | † {miss_words(team, mu_miss(B, team, k))}" if mu_miss(B, team, k) else ""))
def mu_pill(B, team, opp, k, a, b, cls="mu"):
    n = mu_meta(B).get("n") or 30
    x = ' class="nbx"' if mu_miss(B, team, k) else ""       # a dagger after his team's rank: it rests on someone out tonight
    return (f'<span class="{cls}"><i{x} style="background:{rank_color(a[0], n)}">{E(team)} {E(k)} #{a[0]}</i><b>vs</b><i style="background:{rank_color(b[0], n)}">{E(opp)} #{b[0]}</i></span>')
def rk_cell(rank, n, small=None):
    """one cell of a rank table: the rank on its colour (1 green .. n red), a small number under it"""
    if rank is None: return "<td>—</td>"
    return f'<td><span class="rkc" style="background:{rank_color(rank, max(2, int(n or 2)))}">{rank}</span>' + ("" if small in (None, "") else f"<small>{E(small)}</small>") + "</td>"
def _rkc(x, n=30): return rk_cell(x[0], n, x[2]) if x else rk_cell(None, n)
def _rkx(cell, miss): return cell.replace('class="rkc"', 'class="rkc nbx"', 1) if miss else cell
def mbs_fold(note, heads, groups, lazy=True, opened=False):
    """The NFL card's "Matchup by stat" fold (build_boards.mbs_block's markup, styled by the template's .mbsg) for any sport - owner
    12/2 10:28 AM: "Can we do matchup by stat for the other sports like we do with NFL". heads: the four column heads (this side's
    offense, the other defense, the other offense, this side's defense); groups: [(label or None, [(row label, [four rk_cell()s])])].
    lazy: the table waits in a <template> until the fold is first opened (NB_JS), by the 12/1 rule that a closed part of a card is
    not held by the phone; a table of two or three rows can go in as it is, and open (opened)."""
    def head(lab):      # a label, or (label, a note in small type)
        if not lab: return ""
        return f'<tr class="pg"><th colspan="5">{E(lab[0])} <small>{E(lab[1])}</small></th></tr>' if isinstance(lab, tuple) else f'<tr class="pg"><th colspan="5">{E(lab)}</th></tr>'
    body = "".join(head(lab) + "".join(f'<tr><th>{E(rl)}</th>{"".join(cells)}</tr>' for rl, cells in rows) for lab, rows in groups if rows)
    if not body: return ""
    tbl = f'<div class="mbtbl"><table><thead><tr><th></th>{"".join(f"<th>{E(x)}</th>" for x in heads)}</tr></thead><tbody>{body}</tbody></table></div>'
    return f'<details class="mbsg"{" open" if opened else ""}><summary><span class="lt">Matchup by stat <small>{E(note)}</small></span></summary>' + (f"<template>{tbl}</template>" if lazy and not opened else tbl) + "</details>"
def mbs_block(B, a, h):
    """The NBA's: every position, every stat, each team's own rank beside the other defense's rank against that position; the small
    number is the rank over the team's last ten games."""
    M = mu_meta(B); order = M.get("order") or []; T = B.get("teams") or {}; n = M.get("n") or 30
    if not order or not ((T.get(a) or {}).get("pos") and (T.get(h) or {}).get("pos")): return ""
    groups = []
    for k in order:
        rows = []; ma, mh = mu_miss(B, a, k), mu_miss(B, h, k)
        for st, word, lab in STATS:
            ao, hd = mu_pair(B, a, h, k, st); ho, ad = mu_pair(B, h, a, k, st)
            if ao or ho: rows.append((word, [_rkx(_rkc(ao, n), ma), _rkc(hd, n), _rkx(_rkc(ho, n), mh), _rkc(ad, n)]))
        lab = (PS.PLURAL if M.get("by") == "pos" else GRPS).get(k, k).capitalize()
        note = " · ".join(f"† {t_}: {miss_words(t_, m_)}" for t_, m_ in ((a, ma), (h, mh)) if m_)
        groups.append(((lab, note) if note else lab, rows))
    return mbs_fold(f'every position and stat · rank 1 = most produced / allowed · small = last {M.get("last") or 10} games', [f"{a} off", f"{h} def", f"{h} off", f"{a} def"], groups)
def f1(x): return "–" if x is None else f"{x:.1f}"
def pct(p): return f"{round(p * 100)}%"
def ordinal(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def ladder_pick(lad):
    """the rungs worth showing for one stat: at most four, the ones nearest an even chance"""
    return sorted(sorted(lad, key=lambda x: abs(x[1] - 0.5))[:4], key=lambda x: x[0])


def player_li(p, team, top, ranks, B):
    opp = B["teams"][p["team"]]["opp"]; od = B["teams"][p["team"]].get("opp_def", {}).get(p["grp"], {})
    st = p.get("status") or {}
    tag = st.get("tag")
    role = f"~{round(p['min'])} min"
    chips = ""; mk = mu_key(B, p); rowmu = ""
    for k, lab, _ in STATS:
        r = od.get(k)
        c = rank_color(r[0]) if r else "var(--line)"
        mu = (f'<span class="mu"><i style="background:{c}">{E(opp)} #{r[0]}</i><b>vs</b><i class="nbg">{GRPS[p["grp"]]}</i></span>' if r else "")
        tip = (f"{opp} ranks #{r[0]} of 30 in {lab} allowed to {GRPS[p['grp']]} per minute this season (1 = allows the most)" if r else "")
        a, b = mu_pair(B, p["team"], opp, mk, k) if mk else (None, None)
        if a:      # 12/2: his own team's rank at his position beside what the other side allows to that position
            c = rank_color(b[0], mu_meta(B).get("n") or 30); mu = mu_pill(B, p["team"], opp, mk, a, b); tip = mu_tip(B, p["team"], opp, mk, lab, a, b)
            if k == "pts": rowmu = f'<span class="nbmu"><small>pts</small>{mu_pill(B, p["team"], opp, mk, a, b)}</span>'
        avg = p["avg"].get(k); l10 = p["l10"].get(k)
        chips += (f'<span class="sc" style="--c:{c}" title="{E(tip)}"><small>{lab}</small><b>{f1(p["proj"].get(k))}</b>{mu}'
                  f'<span class="fd">avg {f1(avg)}' + (f' <small class="fdo">last 10: {f1(l10)}</small>' if l10 is not None else "") + '</span></span>')
    addable = next((x.get("state") for x in B["games"] if x["id"] == p.get("game")), "pre") == "pre" and tag not in ("Out", "Doubtful")
    lad = ""
    for k, lab, cap in STATS:
        rungs = ladder_pick(p["ladder"].get(k) or [])
        if rungs:
            # owner 12/1 1:53 PM: add buttons on every sport's boards, like the NFL's - the leg goes on the sport's own slip (sport_slip.py)
            lad += f'<li><span>{cap}</span>' + "".join(f'<em><b>{L}+</b>{pct(pr)}{SS.btn(f"{p["id"]}|{k}|{L}", f"{L}+ {WORD[k]}", pr) if addable else ""}</em>' for L, pr in rungs) + '</li>'
    flags = []
    if tag: flags.append(("watch" if tag in ("Questionable", "Day-to-day") else "info", tag, st.get("why") or "Listed on the injury report."))
    for w in p.get("warn") or []:
        head, _, rest = w.partition(":")
        flags.append(("watch" if w.startswith("Fewer") else "info", head.strip(), (rest.strip().capitalize() + ".") if rest.strip() else "The projection leans on last season until he has played more."))
    fl = ""
    if flags:
        fl = ('<details class="flags"><summary>' + "".join(f'<span class="fg {c}">{E(h)}</span>' for c, h, _ in flags) + '<i class="more">tap for the note ▾</i></summary><ul>'
              + "".join(f'<li class="{c}"><b>{E(h)}</b>{E(t)}</li>' for c, h, t in flags) + '</ul></details>')
    rec = ""
    if p.get("recent"):
        rec = ('<table class="nbl5"><caption>His last ' + str(len(p["recent"])) + ' games</caption><thead><tr><th>Date</th><th>Opp</th><th>Min</th><th>Pts</th><th>Reb</th><th>Ast</th><th>3s</th></tr></thead><tbody>'
               + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in g) + "</tr>" for g in reversed(p["recent"])) + "</tbody></table>")
    rk = ranks.get(p["id"])
    w = 0 if not top else max(4.0, min(100.0, (p["proj"].get("pts") or 0) / top * 100))
    return (f'<li class="pl pos-{p["grp"]}" data-pid="{E(p["id"])}"> <button type="button" class="prow" aria-expanded="false"><span class="pos" title="{PS.NAMES.get(PS.shown(p)) or GRP[p["grp"]]}">{PS.shown(p)}</span>'
            f'<span class="who"><span class="nm">{E(p["name"])}' + (f'<i class="nbtag t-{tag[0].lower()}">{E(tag)}</i>' if tag else "") + f'</span><span class="role sn" title="Projected minutes tonight; his recent-games baseline is {f1(p.get("base_min"))}">{role}</span>{rowmu}</span> '
            f'<span class="ppr"><span class="v"><small>Proj</small>{f1(p["proj"].get("pts"))}<small>points</small></span><i style="--w:{w:.1f}%"></i><span class="rk">{("#" + str(rk) + " " + PS.shown(p)) if rk else ""}</span></span><i class="car" aria-hidden="true">▾</i></button> '
            f'<div class="pdetail" hidden><template><div class="sl">{chips}</div>' + (f'<ul class="nblad" aria-label="Chance of each line, model only">{lad}</ul>' if lad else "") + fl + rec + '</template></div></li>')


def team_col(ab, B, top, ranks):
    t = B["teams"][ab]; opp = t["opp"]; od = t.get("opp_def") or {}
    dm = ""; M = mu_meta(B); grid = ""
    if M.get("order") and t.get("pos") and (B["teams"].get(opp) or {}).get("pos"):
        # 12/2 (owner: "that teams position stats ranking vs opponent defensive ranking against that positions stats"): the team's line is
        # the matchup itself, position by position, in points - what this team's players at the position score (rank of 30) over what the
        # other side allows the position; the small number is the same rank over the last ten games, as the fold above and the NFL's "L3"
        own = oth = ""; n = M.get("n") or 30; cols = []; misses = []
        for g in M["order"]:
            x, y = mu_pair(B, ab, opp, g, "pts")
            if not x: continue
            cols.append(g); pl = mu_plural(B, g)      # each cell's own note: the number behind its rank (a phone shows none; the ranks say it)
            mm = mu_miss(B, ab, g)
            if mm: misses.append(f"{g}: {miss_words(ab, mm)}")
            own += _rkx(_rkc(x, n), mm).replace("<td>", f'<td title="{E(ab)} {E(pl)}: {x[1]:g} points a game">', 1); oth += _rkc(y, n).replace("<td>", f'<td title="{E(opp)} allows {E(pl)} {y[1]:g} a game">', 1)
        if cols:
            L = M.get("last") or 10
            grid = (f'<table class="nbmg"><thead><tr><th></th>{"".join(f"<th title={chr(34)}{E(PS.NAMES.get(g) or GRP.get(g) or g)}{chr(34)}>{E(g)}</th>" for g in cols)}</tr></thead>'
                    f'<tbody><tr><th>{E(ab)} scores<small>last {L}</small></th>{own}</tr><tr><th>{E(opp)} allows<small>last {L}</small></th>{oth}</tr></tbody></table>'
                    + (f'<p class="nbmn"><b>†</b> {E(" · ".join(misses))}</p>' if misses else ""))
    if not grid:
        for g in ("G", "F", "C"):
            r = (od.get(g) or {}).get("pts")
            if r: dm += f'<span class="dm" style="--c:{rank_color(r[0])}" title="{E(opp)} ranks #{r[0]} of 30 in points allowed to {GRPS[g]} per minute this season (1 = allows the most)"><span class="dl">{g}</span><b>#{r[0]}</b></span>'
    rest = t.get("rest")
    restn = "" if rest is None else ("Second night of a back-to-back" if rest == 1 else (f"{rest - 1} day{'s' if rest - 1 != 1 else ''} of rest"))
    dsum = (f'<li class="dsum nb5">{badge(ab, t)}<span class="nbl">vs {E(opp)} D<small> · points by position · rank of {M.get("n") or 30}, 1 = most</small></span>{grid}</li>' if grid else
            f'<li class="dsum">{badge(ab, t)}<span>vs {E(opp)} D</span><span class="dgrid">{dm}</span></li>')
    inj = ""
    if t.get("out"):
        inj = '<li class="inj"><span>Out tonight</span>' + "".join(f'<em>{E(o["name"])} <small>{E((o.get("note") or "").strip() or "injury report")}{" · doubtful" if o.get("tag") == "Doubtful" else ""}</small></em>' for o in t["out"]) + '</li>'
    back = f'<li class="inj nbback"><span>Back in the rotation</span>' + "".join(f"<em>{E(n)} <small>sat out the last game, not listed out</small></em>" for n in t["back"]) + "</li>" if t.get("back") else ""
    if not t.get("out"): inj = '<li class="nbnoout">Nobody listed out.</li>'
    note = f'<li class="nbrest">{E(restn)}{" · " + E(t["record"]) if t.get("record") else ""}</li>' if (restn or t.get("record")) else ""
    ps = [p for p in B["players"] if p["team"] == ab]
    if not ps:
        body = '<li class="nbnone">No projections yet for this team.</li>'
    else:
        body = "".join(player_li(p, t, top, ranks, B) for p in sorted(ps, key=lambda p: -(p["proj"].get("pts") or 0)))
    return f'<ul class="col" data-team="{E(ab)}">{dsum}{note}{inj}{back}{body}</ul>'


def game_card(g, B, ranks):
    a, h = g["away"], g["home"]; ta, th = B["teams"][a], B["teams"][h]
    pa, ph = g["proj"].get(a), g["proj"].get(h)
    if pa is not None and ph is not None:
        fav, by = (a, pa - ph) if pa >= ph else (h, ph - pa)
        score = (f'<span class="pt">{pa:.1f}</span><span class="dash">–</span><span class="pt">{ph:.1f}</span><small>total {pa + ph:.1f} · ' + ("even" if round(by, 1) == 0 else f"{E(fav)} by {by:.1f}") + "</small>")
    else:
        score = '<span class="pt">–</span><span class="dash">–</span><span class="pt">–</span><small>no model score yet</small>'
    try: ko = int(dt.datetime.fromisoformat(g["tip"]).timestamp() * 1000)
    except Exception: ko = 0
    band = ""
    if g.get("state") in ("in", "post") and g.get("score"):
        sa, sh = g["score"].get(a), g["score"].get(h)
        head = "Final" if g["state"] == "post" else "In progress"
        band = f'<div class="nbstate s-{g["state"]}"><b>{head}</b><span>{E(a)} {E(sa)} · {E(h)} {E(sh)}</span>' + (f'<small>{E(g.get("detail") or "")} when this page was built</small>' if g["state"] == "in" else "") + '</div>'
    line = g.get("line") or {}
    mk = ""
    if line.get("details") or line.get("total") is not None:
        txt = " · ".join(x for x in ((line.get("details") or ""), (f"O/U {line['total']:g}" if isinstance(line.get("total"), (int, float)) else "")) if x)
        cls = "mkt"
        if pa is not None and ph is not None and isinstance(line.get("total"), (int, float)):
            cls += " agree" if abs((pa + ph) - line["total"]) <= 6 else " off"
        who = (line.get("by") or "the sportsbook ESPN shows").replace("Draft Kings", "DraftKings")
        mk = f'<i>·</i><span class="{cls}" title="{E(who)} line as shown by ESPN - not FanDuel. The model: total {(pa or 0) + (ph or 0):.1f}.">{E(txt)} <small>{E(who)}</small></span>'
    ginfo = f'<div class="ginfo"><span class="gk">{E(g["tipct"])} CT</span>' + (f'<i>·</i><span>{E(g["venue"])}</span>' if g.get("venue") else "") + mk + '</div>'
    top = max([p["proj"].get("pts") or 0 for p in B["players"] if p["game"] == g["id"]] or [0])
    return (f'<section class="card" id="{E(g["key"])}" data-ko="{ko}" data-gid="{E(g["id"])}" data-gk="{E(a)} @ {E(h)}"> <header class="hd wash" style="{wash(ta, th, a, h)}"> <div class="tm a">{badge(a, ta)}<b>{E(a)}</b><span>{E(nick(ta))}</span></div> '
            f'<div class="score">{score}{SWOOSH}</div> <div class="tm b">{badge(h, th)}<b>{E(h)}</b><span>{E(nick(th))}</span></div> </header> {band}{ginfo}'
            f'<div class="vbtns"><button type="button" class="vbtn" data-view="proj">Projections</button><button type="button" class="vbtn" data-view="out">Who\'s out <small>{len(ta.get("out") or []) + len(th.get("out") or [])}</small></button></div>'
            f'{mbs_block(B, a, h)}<div class="cols">{team_col(a, B, top, ranks)}{team_col(h, B, top, ranks)}</div>'
            f'<footer class="nbfoot"><span>Bar: projected points, scaled to this game\'s top scorer · tap a player for rebounds, assists, threes and the chance of each line</span></footer> </section>')


def summary_card(B, ranks):
    gl = ""
    for g in B["games"]:
        a, h = g["away"], g["home"]; pa, ph = g["proj"].get(a), g["proj"].get(h)
        line = (g.get("line") or {}).get("details") or ""
        st = "Final" if g.get("state") == "post" else ("Live" if g.get("state") == "in" else g["tipct"].split(" ", 2)[-1])
        gl += (f'<li><span class="bl-p"><a href="#{E(g["key"])}">{E(a)} · {E(h)}</a></span><span class="bl-m">{E(st)}' + (f' <small>model {pa:.0f}–{ph:.0f}</small>' if pa is not None and ph is not None else "") + '</span>'
               f'<span class="bl-n">{E(line)}</span></li>')
    top = sorted(B["players"], key=lambda p: -(p["proj"].get("pts") or 0))[:6]
    tl = "".join(f'<li><span class="bl-p"><a href="#{E(key_of(p, B))}" data-open="{E(p["id"])}">{E(p["name"])}</a></span><span class="bl-m">{f1(p["proj"].get("pts"))} points <small>{round(p["min"])} min</small></span><span class="bl-n">{E(p["team"])} <small>vs {E(p["opp"])}</small></span></li>' for p in top)
    up = sorted([p for p in B["players"] if p.get("base_min") and p["min"] - p["base_min"] >= 1.5], key=lambda p: -(p["min"] - p["base_min"]))[:6]
    ul = "".join(f'<li><span class="bl-p"><a href="#{E(key_of(p, B))}" data-open="{E(p["id"])}">{E(p["name"])}</a></span><span class="bl-m">{round(p["min"])} min <small>usually {round(p["base_min"])}</small></span><span class="bl-n">{E(p["team"])}</span><b class="pos">+{p["min"] - p["base_min"]:.0f}</b></li>' for p in up) \
         or "<li class='none'>Nobody's minutes move much tonight.</li>"
    n = len(B["games"])
    return (f'<section class="card summary" id="summary"> <header class="hd"><div class="tm a"><b>Slate</b><span>{E(B["day_label"])} at a glance</span></div><div class="score"><span class="pt">{n}</span><small>game{"s" if n != 1 else ""} on the board</small>{SWOOSH}</div>'
            f'<div class="tm b"><span>BetSweep model</span></div></header> <div class="sumgrid"> <div><h3>Tonight <small>tip time (CT), the model\'s score, the posted line</small></h3><ul class="bl">{gl}</ul></div> '
            f'<div><h3>Top projected scorers <small>points tonight</small></h3><ul class="bl">{tl}</ul></div> <div><h3>More minutes tonight <small>teammates are out</small></h3><ul class="bl">{ul}</ul></div> </div> </section>')


def key_of(p, B):
    return next((g["key"] for g in B["games"] if g["id"] == p["game"]), "summary")


def plays_css(svg):
    """A sport's own card texture. template.html draws --plays (the NFL's chalk Xs and Os, a 360 x 130 tile) across every card head; a sport
    page sets its own tile in the template's three places - dark, light by the system's choice, light by the visitor's - so each theme
    gets the right ink. INK in the drawing is the stroke colour. Owner 11/23 1:10 AM: "On the nfl backgrounds we have xs and os. On the nba
    backgrounds can we have courtlines and basketball themed backgrounds. Epl can we have soccer ball and goal." """
    import urllib.parse
    u = lambda ink: 'url("data:image/svg+xml,' + urllib.parse.quote(svg.replace("INK", ink), safe="") + '")'
    d, l = u("rgba(239,233,218,0.16)"), u("rgba(20,26,36,0.16)")
    return f':root{{--plays:{d}}}\n@media (prefers-color-scheme: light){{ :root:not([data-theme="dark"]){{--plays:{l}}} }}\n:root[data-theme="light"]{{--plays:{l}}}\n'


# The NBA's tile: one end of the court from above (baseline, lane, free-throw circle, three-point arc, backboard and rim), a ball in the air
# on a dashed arc toward a hoop and net seen from the side, the centre circle on the half-court line, and a second ball off a bounce.
# Every mark sits inside the tile, as the NFL's do, so it repeats without a seam.
COURT = ('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="130" viewBox="0 0 360 130" fill="none" stroke="INK" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M10 120h80M34 120V82h32v38M16 120v-14C16 46 84 46 84 106v14M38 82a12 12 0 0 1 24 0M44 114h12M34 93h-3.500M34 104h-3.500M66 93h3.500M66 104h3.500"/>'
         '<path d="M38 82a12 12 0 0 0 24 0" stroke-dasharray="3 3.5"/><circle cx="50" cy="109.500" r="3.500"/>'
         '<circle cx="128" cy="36" r="13"/><path d="M128 23v26M115 36h26M119 26.500c6 5.500 6 13.500 0 19M137 26.500c-6 5.500-6 13.500 0 19"/>'
         '<path d="M146 28C186 2 246 0 284 20" stroke-dasharray="4 4"/><path d="M275 14l10 6-10 4"/>'
         '<path d="M322 8v30M322 30h-24M300 30l3.500 15h13l3.500-15M301.500 37h17M306.500 30l-1 15M313.500 30l1 15"/>'
         '<path d="M176 92h76"/><circle cx="214" cy="92" r="16"/><circle cx="214" cy="92" r="5.500"/>'
         '<circle cx="326" cy="96" r="9"/><path d="M326 87v18M317 96h18M320 89.500c4 4 4 9 0 13M332 89.500c-4 4-4 9 0 13"/>'
         '<path d="M276 120c8-20 22-30 38-27" stroke-dasharray="4 4"/>'
         '</svg>')
COURT_CSS = plays_css(COURT)

NB_CSS = """
/* 12/1 (owner's phone, the EPL board): a match card came up as an empty box in Safari and stayed empty. The NFL template draws a card only
   while it is near the screen (content-visibility:auto); a sport board is at most twenty short cards, so here every card is always drawn. */
.grid > .card{content-visibility:visible;contain-intrinsic-size:auto}
/* NBA additions to the NFL boards' stylesheet (build_nba.py). Site colour variables only. */
.nbbar{display:flex;flex-wrap:wrap;align-items:flex-start;gap:8px 10px;margin:10px 0 0;padding:0 2px} .nbsw{display:flex;gap:6px} .nbsw a{display:inline-flex;align-items:center;min-height:36px;padding:0 14px;border:1.5px solid var(--line);border-radius:999px;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);text-decoration:none}
.nbsw a[aria-current]{background:var(--ink);border-color:var(--ink);color:var(--bg)} .nbsw a:focus-visible{outline:2px solid var(--red);outline-offset:2px}
@media (max-width:760px){ .nbbar{gap:8px 8px} .nbsw{gap:4px} .nbsw a{padding:0 9px;font-size:12.5px;letter-spacing:.05em} .nbtwo .nbpg{flex:1 0 100%;order:5} }
.nbpre{margin:10px 0 12px;border:1px dashed color-mix(in srgb,var(--red) 55%,var(--line));border-radius:12px;padding:10px 12px;font-size:13.5px;line-height:1.45;color:var(--mute)} .nbpre b{color:var(--ink)}
.nbrec{margin:0 0 12px;border:1px solid var(--line);border-radius:12px;font-size:14px;line-height:1.45;color:var(--ink)} p.nbrec{padding:10px 12px;color:var(--mute)} p.nbrec b{color:var(--ink)} .nbrec>summary{position:relative;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;min-height:44px;padding:9px 40px 9px 12px;cursor:pointer;list-style:none} .nbrec>summary::-webkit-details-marker{display:none} .nbrec>summary b{font-family:var(--ctl,var(--display));text-transform:uppercase;letter-spacing:.04em;font-size:13.5px} .nbrec>summary:after{content:'+';position:absolute;right:14px;top:11px;color:var(--mute);font-size:20px;line-height:1} .nbrec[open]>summary:after{content:'\\2212'} .nbrc-n{color:var(--mute);font-size:13px} .nbrc-l{flex:1 0 100%;font-size:14px} .nbrc-l i{font-style:normal;color:var(--mute)} .nbrc-b{padding:2px 12px 12px;border-top:1px solid var(--line)} .nbrc-b p{margin:10px 0 0;color:var(--mute);font-size:13.5px} .nbrc-b p.nbrc-early{color:var(--ink);font-weight:600} .nbrc-t{width:100%;border-collapse:collapse;margin:10px 0 0;font-size:14px;font-variant-numeric:tabular-nums} .nbrc-t th,.nbrc-t td{padding:6px 6px 6px 0;text-align:right;border-bottom:1px solid var(--line)} .nbrc-t th:first-child{text-align:left;font-weight:600} .nbrc-t thead th{font-size:12px;font-weight:500;color:var(--mute)} .nbrc-t td.win{color:var(--good);font-weight:700} .nbrc-t td.nbrc-w{color:var(--mute);font-size:12.5px;white-space:nowrap} .nbrc-nights{list-style:none;margin:10px 0 0;padding:0;color:var(--mute);font-size:13.5px} .nbrc-nights li{padding:3px 0} .nbrc-nights b{color:var(--ink);font-weight:600;margin-right:6px}
.nbold{margin:10px 0 12px;border:1.5px solid var(--bad);border-radius:12px;padding:10px 12px;font-size:14px;line-height:1.45;color:var(--ink);background:color-mix(in srgb,var(--bad) 10%,transparent)} .nbold[hidden]{display:none}
.nbstate{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;padding:9px 14px;border-top:1px solid var(--line);font-size:14px} .nbstate b{font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:var(--red)}
.nbstate.s-post b{color:var(--mute)} .nbstate span{font-weight:600;color:var(--ink)} .nbstate small{color:var(--mute);font-size:12px}
.ginfo .mkt small{color:var(--mute);font-size:11px;margin-left:3px} .ginfo .mkt.off{color:var(--warn,#c98a1b)}
.col .nbrest{list-style:none;padding:0 14px 6px;font-size:12px;color:var(--mute)} .col .nbnone{list-style:none;padding:10px 14px;font-size:13px;color:var(--mute)}
.col .inj.nbback span{color:var(--good)}
.nm .nbtag{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:999px;border:1px solid var(--line);font-style:normal;font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);vertical-align:middle}
.nm .nbtag.t-q,.nm .nbtag.t-d{border-color:var(--warn,#c98a1b);color:var(--warn,#c98a1b)}
.sl .mu .nbg{background:none !important;color:var(--mute);padding-left:0}
/* 12/2: the matchup on a player's row (points: his team's rank at his position vs what the other side allows it), the team line by
   the five positions, and the Matchup by stat fold (the NFL card's .mbsg, from the template's stylesheet) */
.who .nbmu{display:inline-flex;align-items:center;gap:5px;min-width:0} .who .nbmu > small{font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.who .nbmu .mu{display:inline-flex;align-items:stretch;border-radius:999px;overflow:hidden;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.03em;white-space:nowrap}
.who .nbmu .mu i{font-style:normal;color:#fff;padding:1px 6px;display:flex;align-items:center} .who .nbmu .mu b{font-weight:600;font-size:9.5px;padding:0 3px;background:var(--chalk);color:var(--mute);display:flex;align-items:center}
.dsum > span small{font-family:var(--body);font-weight:500;font-size:10.5px;letter-spacing:0;text-transform:none;color:var(--mute)}
.dsum.nb5{align-items:center;row-gap:2px} .dsum.nb5 > .nbl{flex:1 1 0;min-width:0}
.nbmg{flex:1 1 100%;width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-transform:none;letter-spacing:0;margin:2px 0 0;table-layout:fixed}
.nbmg th,.nbmg td{padding:2px 2px;text-align:center;vertical-align:top} .nbmg thead th{font-family:var(--display);font-weight:700;font-size:10.5px;letter-spacing:.08em;color:var(--mute);padding-bottom:1px}
.nbmg thead th:first-child,.nbmg tbody th{width:92px} .nbmg tbody th{text-align:left;font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink);white-space:nowrap;padding:2px 6px 0 0;line-height:1.5}
.nbmg tbody th small{display:block;font-family:var(--body);font-weight:500;font-size:9.5px;letter-spacing:0;text-transform:none;color:var(--mute);line-height:1.3}
.nbmg tbody tr + tr th,.nbmg tbody tr + tr td{border-top:1px dashed var(--line);padding-top:3px}
.rkc.nbx::after,.mu i.nbx::after{content:"†";font-weight:700;margin-left:1px} .mbsg tr.pg th{white-space:normal;line-height:1.35} .mbsg tr.pg th small{font-family:var(--body);font-weight:500;font-size:10.5px;letter-spacing:0;text-transform:none;color:var(--mute);margin-left:4px}
.dsum .nbmn{flex:1 1 100%;margin:3px 0 0;font-family:var(--body);font-weight:500;font-size:11.5px;line-height:1.4;letter-spacing:0;text-transform:none;color:var(--mute)} .dsum .nbmn b{color:var(--ink)}
.card.expanded[data-view="out"] .dsum .nbmn{display:none}
.nbmg .rkc{display:block;margin:0 auto;max-width:44px;padding:1px 0;border-radius:3px;color:#fff;font-family:var(--display);font-weight:700;font-size:12px;line-height:1.35} .nbmg td small{display:block;color:var(--mute);font-size:9.5px;line-height:1.3}
.card.expanded[data-view="out"] > .mbsg,.card.expanded[data-view="out"] .dsum .nbmg,.card.expanded[data-view="out"] .dsum .nbl small{display:none}
.nblad{list-style:none;margin:8px 0 0;padding:0;display:grid;gap:5px} .nblad li{display:flex;flex-wrap:wrap;align-items:center;gap:5px;font-size:12.5px}
.nblad li > span{flex:0 0 100%;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.05em;color:var(--mute)} .nblad em{font-style:normal;display:inline-flex;gap:5px;align-items:baseline;border:1px solid var(--line);border-radius:8px;padding:3px 7px;color:var(--ink);font-variant-numeric:tabular-nums}
.nblad em b{font-weight:700;color:var(--mute)}
.nbl5{width:100%;border-collapse:collapse;margin:10px 0 2px;font-size:12.5px;font-variant-numeric:tabular-nums} .nbl5 caption{text-align:left;font-family:var(--display);font-weight:700;font-size:12px;letter-spacing:.05em;color:var(--mute);padding:0 0 4px}
.nbl5 th,.nbl5 td{padding:4px 6px;text-align:right;border-top:1px solid var(--line)} .nbl5 th{font-weight:600;color:var(--mute);border-top:0} .nbl5 th:nth-child(-n+2),.nbl5 td:nth-child(-n+2){text-align:left}
.nbfoot{padding:8px 14px 12px;font-size:11.5px;color:var(--mute);line-height:1.4}
.nbkey{margin:0 0 0 auto} .nbkey[open]{flex:1 0 100%;margin:0 0 4px} .nbk-s{display:none} .nbkey summary{cursor:pointer;display:inline-flex;align-items:center;min-height:36px;padding:0 14px;border:1px solid var(--line);border-radius:999px;font-size:13.5px;color:var(--mute);list-style:none} .nbkey summary::-webkit-details-marker{display:none} @media (max-width:760px){ .nbk-l{display:none} .nbk-s{display:inline} .nbkey>summary{width:36px;padding:0;justify-content:center;font-weight:700;font-size:15px} .nbkey[open]>summary{width:auto;padding:0 14px} .nbkey[open] .nbk-l{display:inline} .nbkey[open] .nbk-s{display:none} }
.nbkey dl{margin:10px 2px 0;font-size:13.5px;line-height:1.5;color:var(--mute)} .nbkey dt{font-weight:700;color:var(--ink);margin-top:8px} .nbkey dd{margin:2px 0 0}
.nbstamp{margin:18px 2px 0;font-size:12px;line-height:1.5;color:var(--mute);max-width:860px}
body.compact .card:not(.expanded) > .nbstate{display:flex;border-top:0;padding:0 12px 8px}
.vbtn small{font-family:var(--body);font-weight:600;font-size:12px;letter-spacing:0;color:var(--mute);margin-left:4px} .card[data-view="out"] .vbtn[data-view="out"]{background:var(--ink);border-color:var(--ink);color:var(--bg)} .card[data-view="out"] .vbtn[data-view="out"] small{color:var(--bg)}
.card.expanded[data-view="out"] .col .pl,.card.expanded[data-view="out"] .nbfoot{display:none} .col .nbnoout{list-style:none;padding:4px 14px 8px;font-size:13px;color:var(--mute);display:none} .card.expanded[data-view="out"] .col .nbnoout{display:block}
"""

NB_JS = r"""<script>
(function(){
  /* the NFL boards' behaviours this page needs, and nothing that reads NFL data (template.html's own script is not loaded here):
     scorecards first with a tap to open one, the two view buttons, a player's row, the Slate card, and jumps from a chip or a Slate list */
  var cards = document.querySelectorAll('.card[id]:not(.summary)');
  if(cards.length > 1) document.body.classList.add('compact');
  function row(btn, on){
    var d = btn.parentNode.querySelector('.pdetail'); if(!d) return;
    var open = on == null ? btn.getAttribute('aria-expanded') !== 'true' : on;
    if(open) fill(d);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false'); d.hidden = !open;
  }
  /* 12/1: a player's fold-out is written inside a <template> and only becomes part of the page when his row is first opened. A soccer
     board carried about 84,000 elements, nearly all of them in closed rows; a phone had to hold and style every one. */
  function fill(d){ var t = d.firstElementChild; if(!t || t.tagName !== 'TEMPLATE') return; d.replaceChild(t.content, t);
    try { document.dispatchEvent(new CustomEvent('bs:fill', {detail: d})); } catch(e){} }
  window.bsFill = function(root){ [].forEach.call((root || document).querySelectorAll('.pdetail > template'), function(t){ fill(t.parentNode); }); };
  /* 12/2: the Matchup by stat fold keeps its table the same way, until the fold is first opened ("toggle" does not bubble: caught on the way down) */
  document.addEventListener('toggle', function(e){
    var d = e.target; if(!d || !d.classList || !d.classList.contains('mbsg') || !d.open) return;
    for(var c = d.firstElementChild; c; c = c.nextElementSibling) if(c.tagName === 'TEMPLATE'){ d.replaceChild(c.content, c); break; }
  }, true);
  function show(card, view){
    if(card.classList.contains('expanded') && card.getAttribute('data-view') === view){ card.classList.remove('expanded'); card.removeAttribute('data-view'); card.scrollIntoView({block: 'nearest'}); return; }
    card.setAttribute('data-view', view); card.classList.add('expanded'); card.scrollIntoView({block: 'start'});
  }
  function openHash(){
    var h = location.hash && document.getElementById(location.hash.slice(1));
    if(h && h.classList.contains('card')){ if(!h.classList.contains('summary') && !h.classList.contains('expanded')){ h.setAttribute('data-view', h.getAttribute('data-defview') || 'proj'); h.classList.add('expanded'); } h.scrollIntoView({block: 'start'}); }
  }
  /* owner 12/1 1:58 PM: "If you tap on an abbreviation or logo it should take you to the team page" - the sport's Teams page, at that
     team; the rest of the header still opens the card. Only where the sport has a Teams page in the menu (the footer's sport tab says which sport). */
  document.addEventListener('click', function(e){
    var el = e.target.closest && e.target.closest('.card:not(.summary) > .hd .tm .badge, .card:not(.summary) > .hd .tm > b'); if(!el) return;
    var ab = (el.closest('.tm').querySelector('.badge') || el).textContent.trim(), m = /^\/([a-z]+)\//.exec(location.pathname);
    if(!m || !/^[A-Za-z0-9&.' -]{2,6}$/.test(ab)) return;
    e.preventDefault(); e.stopPropagation(); location.href = '/' + m[1] + '/teams/#t-' + encodeURIComponent(ab);
  }, true);
  document.addEventListener('click', function(e){
    var t = e.target, b;
    if(!t.closest) return;
    if((b = t.closest('.prow'))){ row(b); return; }
    if((b = t.closest('.vbtn[data-view]'))){ show(b.closest('.card'), b.getAttribute('data-view')); return; }
    if((b = t.closest('a[data-open]'))){
      /* 11/23: a soccer board can hold two rounds, so a player can sit in two match cards. Open his row in the match the line names
         (the link's own #match), not the first card that happens to hold him - the two matches carry different numbers. */
      var pid = b.getAttribute('data-open'), hr = b.getAttribute('href') || '', hc = hr.charAt(0) === '#' && hr.length > 1 ? document.getElementById(hr.slice(1)) : null;
      var li = (hc && hc.querySelector('.pl[data-pid="' + pid + '"]')) || document.querySelector('.pl[data-pid="' + pid + '"]');
      if(li){ e.preventDefault(); var c = li.closest('.card'); c.setAttribute('data-view', 'proj'); c.classList.add('expanded'); row(li.querySelector('.prow'), true);
        /* 12/1: block:'center' put the top of a tall opened row above the screen (under the header). His name goes just below whatever is pinned to the top. */
        var pin = 0; [].forEach.call(document.querySelectorAll('#sitenav, .top .nav'), function(x){ var cs = getComputedStyle(x), r = x.getBoundingClientRect(); if((cs.position === 'sticky' || cs.position === 'fixed') && r.top < 4) pin = Math.max(pin, r.bottom); });
        var put = function(){ window.scrollTo(0, Math.max(0, li.getBoundingClientRect().top + window.pageYOffset - pin - 12)); };
        put(); setTimeout(put, 120); setTimeout(put, 320); }   /* twice more: on a phone the cards above settle (collapse, images) after the first move */
      return;
    }
    if(t.closest('a,button')) return;
    if((b = t.closest('.card.summary .hd'))){ var s = b.parentNode; s.classList.toggle('expanded'); b.setAttribute('aria-expanded', s.classList.contains('expanded') ? 'true' : 'false'); return; }
    /* 12/2: a soccer card whose line-ups are in opens to them (data-defview="pitch"); every other card opens to its projections, as before */
    if((b = t.closest('.card[id] .hd')) && document.body.classList.contains('compact')) show(b.parentNode, b.parentNode.getAttribute('data-view') || b.parentNode.getAttribute('data-defview') || 'proj');
  });
  document.querySelectorAll('.card .hd').forEach(function(hd){
    hd.setAttribute('role', 'button'); hd.setAttribute('tabindex', '0');
    hd.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); hd.click(); } });
  });
  window.addEventListener('hashchange', openHash); openHash();
  /* read on a later day than the board was made for (the build has not run since, or the feed stopped): say so at the top instead of looking like tonight's.
     The NBA day is the Central date four hours ago, as in the build. */
  var grid = document.querySelector('.grid[data-day]'), old = document.getElementById('nbold');
  if(grid && old){ try{
    var today = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Chicago', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(Date.now() - 4 * 3600000));
    if(today > grid.getAttribute('data-day')) old.hidden = false;
  }catch(e){} }
})();
</script>"""


def page(B, R=None, have=None):
    css = re.search(r"<style[^>]*>(.*?)</style>", open(os.path.join(HERE, "template.html"), encoding="utf-8").read(), re.S).group(1)
    # tonight's rank at each position by projected points (the NFL card's "#14 QB"). With ESPN's depth charts in the board, the position
    # is one of the five - PG, SG, SF, PF, C - and a player on no chart is shown as ESPN lists him (G, F or C) with no rank: there is
    # nobody to rank him among. A board with no charts ranks within guards, forwards and centers, as before 11/23.
    five = bool(B.get("positions_at"))
    ranks = {}
    for g in (PS.SLOTS if five else ("G", "F", "C")):
        for i, p in enumerate(sorted([p for p in B["players"] if (p.get("pos") if five else p["grp"]) == g], key=lambda p: -(p["proj"].get("pts") or 0))):
            ranks[p["id"]] = i + 1
    nav = '<a href="#summary">Slate</a> ' + " ".join(f'<a href="#{E(g["key"])}">{E(g["away"])}·{E(g["home"])}</a>' for g in B["games"])
    n = len(B["games"])
    desc = (f"NBA matchup boards for {B['day_label']}: the model's minutes, points, rebounds, assists and threes for every rotation player in tonight's {n} game{'s' if n != 1 else ''}, "
            "who is out, and what each defense allows. A preview: model numbers only.")
    inj = ("the injury report as of " + fmt_ct(B.get("injuries_at"))) if B.get("injuries") else "no injury report was in reach, so each team is the players of its last game"
    # the last sentence says the grading is running only when its record is in reach (the feeds-sports job writes it)
    pre = ('<div class="nbpre"><b>NBA preview.</b> Model numbers only: FanDuel prices are not connected yet, so there are no edges. Tap + on a line to put it on your slip and see the chance of the whole thing. '
           + ('Nothing here is a pick: every game is locked at tip and graded against the box score first.' if R and isinstance(R.get("total"), dict)
              else 'Nothing here is a pick: the projections have to be graded against results first.') + '</div>')
    grid = bool(mu_meta(B).get("order")) and any(t.get("pos") for t in B["teams"].values())      # 12/2: the board carries the position matchup
    grid5 = grid and mu_meta(B).get("by") == "pos"
    key = ('<details class="nbkey"><summary aria-label="How to read the board"><span class="nbk-l">How to read the board</span><span class="nbk-s" aria-hidden="true">?</span></summary><dl>'
           '<dt>Score</dt><dd>The model\'s points for each team tonight. The posted line beside the tip time is the sportsbook line ESPN shows, named there; it is not FanDuel\'s.</dd>'
           '<dt>Bar and number</dt><dd>Projected points, with the bar scaled to the game\'s top scorer. The tag after it is his place among tonight\'s ' + ('players at his position.' if five else 'guards, forwards or centers.') + '</dd>'
           + ('<dt>Position</dt><dd><b>PG SG SF PF C</b>, from ESPN\'s depth charts: the position where a player stands highest on his team\'s chart. ESPN\'s box scores list only guard, forward or center this season, '
              'so a player on no chart is shown as <b>G</b>, <b>F</b> or <b>C</b>' + ('. The matchup ranks are counted by these five positions (a player on no chart is left out of them); the projection itself is still adjusted for what the opponent allows to guards, forwards and centers.</dd>'
                                                                                         if grid5 else '. What an opponent allows is still counted for guards, forwards and centers.</dd>') if five else '')
           + '<dt>Minutes</dt><dd>The model starts from minutes. Each team has 240 to hand out, so when players are out their minutes go to the ones who are left. That is the biggest thing the test results rewarded.</dd>'
           + ((f'<dt>Points by position</dt><dd>At the top of each team: what its players at each position score a game, ranked 1 to {mu_meta(B).get("n") or 30}, over what the other side allows that position. '
               f'#1 (green) scores or allows the most. The small number is the same rank over the last {mu_meta(B).get("last") or 10} games. <b>Matchup by stat</b> has rebounds, assists and threes too. '
               'A rank is the team\'s season at that position, so it can rest on a player who is out tonight: a <b>†</b> marks a rank where players out tonight scored a fifth or more of those points, and the line under the table names them.</dd>'
               '<dt>Stat chips</dt><dd>Tap a player. Each chip is a projection with the matchup beside it: his team\'s rank in that stat at his position against the opponent\'s rank in what it allows that position, '
               'both per game. Two greens is the best of it; the chip\'s edge wears the opponent\'s color.</dd>') if grid else
              '<dt>Stat chips</dt><dd>Tap a player. Each chip is a projection; its color is how much the opponent allows to his position in that stat, #1 (green) allows the most and #30 (red) the least.</dd>')
           + '<dt>Chance of each line</dt><dd>How often the model expects him to reach that many. There is no price beside it yet, so it cannot say whether a bet is good value.</dd>'
           '<dt>Out tonight</dt><dd>From ESPN\'s injury report. A player listed doubtful is treated as out; questionable and probable players stay in, tagged.</dd></dl></details>')
    stamp = (f'<p class="nbstamp">Built {fmt_ct(B.get("built"))} from games through {E(B.get("data_through") or "?")}{(f" ({B['missing_games']} earlier game{'s' if B['missing_games'] != 1 else ''} not in the data yet)") if B.get("missing_games") else ""}; {E(inj)}. Projections: BetSweep\'s NBA model (minutes and per-minute rates, fitted to each team\'s 240 minutes among the active players, '
             'adjusted for what the opponent allows to guards, forwards and centers).' + (f' Positions: ESPN\'s depth charts as of {fmt_ct(B.get("positions_at"))}.' if B.get("positions_at") else '') + ' In tests it is 2 to 3% closer than a player\'s season average on points, rebounds and assists once the season is a month old (about 11% in the opening weeks, when an average rests on a few games), with that night\'s inactives known. Live, without knowing late scratches, the lead has been smaller: the running number is on the Season page. For entertainment; not betting advice.</p>')
    cards = "\n".join(game_card(g, B, ranks) for g in B["games"])
    # the NBA's own pages: shown once there is a second one in this build (build_nba_stocks.py runs first and leaves out/nba-stocks.html)
    # NFL | CFB | NBA | Soccer: only sports with a page in this build. With four sports the row fills a phone's width, so on a phone the
    # NBA's own pages (Boards | Stocks) sit on a second row (.nbtwo), as the leagues do on a soccer page; the key stays on the first.
    sw = sport_nav.switch("nba", have if have is not None else sport_nav.local([], OUT))
    pages = ('<div class="nbsw nbpg" role="group" aria-label="NBA pages"><a href="/nba/" aria-current="page">Boards</a><a href="/nba/stocks/">Stocks</a></div>'
             if os.path.exists(os.path.join(OUT, "nba-stocks.html")) else "")
    return (f'<title>BetSweep · NBA Matchup Boards</title>\n<style>{css}</style>\n<style>{NB_CSS}</style>\n<style>{COURT_CSS}</style>\n'
            f'<div class="top">\n  <div class="mast">\n    <h1><small>NBA · {E(B["day_label"])}</small><b>Matchup Boards</b></h1>\n    <p>{E(desc)}</p>\n  </div>\n  <nav class="nav" aria-label="jump to game">{nav}</nav>\n</div>\n'
            f'<div class="nbbar nbtwo">{sw}{pages}{key}</div>\n{pre}\n{record_block(R)}\n'
            f'<div class="nbold" id="nbold" hidden><b>This board is for {E(B["day_label"])}.</b> A newer one is not up yet, so every number below is from that day.</div>\n'
            f'<div class="grid" data-day="{E(B["day"])}">\n{summary_card(B, ranks)}\n{cards}\n</div>\n{stamp}\n{NB_JS}\n{SS.block("nba")}')


def fmt_ct(iso):
    try:
        d = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        try:
            from zoneinfo import ZoneInfo
            d = d.astimezone(ZoneInfo("America/Chicago"))
        except Exception:
            d = d.astimezone(dt.timezone(dt.timedelta(hours=-6)))
        return d.strftime("%a %-m/%d %-I:%M %p CT")
    except Exception:
        return "?"


def signature(B, R=None, extra=None):
    """what a visitor would notice changing: the day, the games and their state, who is out, each player's points to the whole number, the graded record growing,
    and anything another NBA page of this build says about itself (the Stock Market: the day its games go through and how many are rising and falling)"""
    t = (R or {}).get("total") or {}
    return json.dumps([extra, [t.get("games"), t.get("players"), (R or {}).get("waiting")] if R else None, B.get("day"), [(g["key"], g.get("state"), (g.get("line") or {}).get("details")) for g in B["games"]], sorted((ab, sorted(o["name"] for o in t.get("out") or [])) for ab, t in B["teams"].items()),
                       sorted((p["id"], round(p["proj"].get("pts") or 0)) for p in B["players"])], sort_keys=True)


def main():
    a = sys.argv[1:]
    if "--board" in a:
        B = load(path=a[a.index("--board") + 1]); have = sport_nav.local(a, OUT)
    else:
        have = sport_nav.available(a[0] if a else None)          # fetches the branch and asks each sport's page rule whether it will be drawn
        B = feed_file(a[0] if a else None, "nba/board.json")
    ok, why = usable(B, any_day="--board" in a)   # a board file named by hand is drawn whatever its day (tests, local work)
    if not ok:
        for f in (PAGE, os.path.join(OUT, "nba_board.json"), os.path.join(OUT, "nba_sig.json"), os.path.join(OUT, "nba_record.json")):
            if os.path.exists(f): os.remove(f)
        print(f"nba: no page written - {why}")
        return
    # the grading record: a file named by hand, or the feed branch's (fetched with the board just above)
    R = load(path=a[a.index("--record") + 1]) if "--record" in a else (None if "--board" in a else feed_file(a[0] if a else None, "nba/record.json"))
    if R is not None and not (isinstance(R, dict) and isinstance(R.get("total"), dict) and R.get("sport") == "nba"):
        print("nba: the grading record is not in a shape this page reads - the page is drawn without it"); R = None
    os.makedirs(OUT, exist_ok=True)
    open(PAGE, "w", encoding="utf-8").write(page(B, R, have))
    rp = os.path.join(OUT, "nba_record.json")
    if R is not None: json.dump(R, open(rp, "w"), separators=(",", ":"))
    elif os.path.exists(rp): os.remove(rp)
    # beside the page: the board it was drawn from (tests redo the page from it; later pages will read it) and the signature the hourly
    # job compares with the live one to decide whether the NBA page alone is worth a publish (reprice.nba_changed)
    json.dump(B, open(os.path.join(OUT, "nba_board.json"), "w"), separators=(",", ":"))
    sk = load(path=os.path.join(OUT, "nba_stocks.json")) if os.path.exists(os.path.join(OUT, "nba-stocks.html")) and os.path.exists(os.path.join(OUT, "nba_stocks.json")) else None
    extra = [sk["stocks"].get("data_through"), sum(1 for p in sk["stocks"]["players"] if p.get("dir") == "up"), sum(1 for p in sk["stocks"]["players"] if p.get("dir") == "dn")] if sk else None
    json.dump({"day": B.get("day"), "built": B.get("built"), "sig": signature(B, R, extra) + "|nav:" + ",".join(sorted(have))}, open(os.path.join(OUT, "nba_sig.json"), "w"))
    print(f"nba boards: {B['day_label']}, {len(B['games'])} games, {len(B['players'])} players, {sum(len(t.get('out') or []) for t in B['teams'].values())} out; board built {fmt_ct(B.get('built'))}; {os.path.getsize(PAGE) // 1024} KB -> {PAGE}")


if __name__ == "__main__":
    main()
