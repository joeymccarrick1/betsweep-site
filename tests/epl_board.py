"""/epl/ - Premier League Matchup Boards, the second page beyond the NFL. A PREVIEW: not in the menu, not in the sitemap.

Owner 11/22 3:27 PM: "Let's start adding nba, college football, and epl. I want each sport to basically look exactly like everything
we've built for NFL."; 9:32 PM: "Get to what's next".

The page ships the board it was drawn from (/epl/board.json, written by sports/epl/publish.py in the feeds-sports job). This test
redoes the page from that file - every match's expected goals and result chances, the posted line, the match tiles, each club's
ranks, outs and doubts, every player row in its order, his chips, chances and last appearances - at 390x844 in light and dark and on
a desktop. It also checks the board itself (chances add up, nobody who is out has numbers), the rules for which boards are drawn, and
the small publish for a preview folder.

Serves SITE (default ./site).   python3 tests/epl_board.py [shots_dir]
With no /epl/ page in the build it says so and passes: the page is optional, a stale one is not.

11/23 (owner 1:10 AM: "get to building Bundesliga, La Liga, Serie A, and MLS"): the other leagues' pages are drawn by the same code from
boards in the same format, so this same test reads them:   LEAGUE=laliga python3 tests/epl_board.py   (tests/soccer_leagues.py runs it
for each league). What differs there is checked too: the page names the league, says a shot-based stand-in is used for expected goals
and that no injury list is read, and nobody is marked out.
"""
import asyncio, json, os, re, sys, tempfile, shutil, threading, http.server, functools, datetime as dt
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TREE = os.path.join(HERE, ".."); sys.path.insert(0, TREE)
ROOT = os.environ.get("SITE") or os.path.join(TREE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
import build_epl as K, build_nba as N, sport_nav, switch_want
KEY = os.environ.get("LEAGUE") or "epl"                  # the page's folder on the site: epl, bundesliga, laliga, seriea, mls
CFG = sport_nav.LEAGUE[KEY]; FEED, NAME, EPL = CFG["feed"], CFG["name"], KEY == "epl"
PORT = 8885 if EPL else 8886 + switch_want.LEAGUE_KEYS.index(KEY)       # 8887-8890: each league its own, so two never collide (8886 is college football's)
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
pct = lambda p: f"{round(p * 100)}%"


def rules():
    now = dt.datetime(2026, 11, 23, 4, 0, tzinfo=dt.timezone.utc)
    good = {"sport": "epl", "format": K.FORMAT, "built": "2026-11-23T03:40:00Z", "matches": [{"ko": "2026-11-23T20:00Z"}], "players": [{}]}
    r = [K.usable(None, now), K.usable(dict(good, format=7), now), K.usable(dict(good, matches=[]), now), K.usable(dict(good, built="2026-11-21T20:00:00Z"), now), K.usable(dict(good, matches=[{"ko": "2026-11-22T14:00Z"}]), now)]
    check(K.usable(good, now)[0] and not any(x[0] for x in r) and all(x[1] for x in r) and K.usable(dict(good, built="2026-11-01T00:00:00Z"), now, any_age=True)[0],
          f"a board is drawn when it is in the right shape, was built in the last day and has a match not long over; otherwise not, each with its reason (e.g. {r[4][1]}); a board named by hand is drawn at any age")
    # the small publish, for any preview folder
    import reprice as R
    keep = (R.SITE, R.OUT); d = tempfile.mkdtemp()
    try:
        R.SITE, R.OUT = os.path.join(d, "site"), os.path.join(d, "out"); clone = os.path.join(d, "clone")
        for x in (os.path.join(R.SITE, "epl"), os.path.join(R.SITE, "nba"), R.OUT, os.path.join(clone, "nba"), os.path.join(clone, "s"), os.path.join(R.SITE, "s")): os.makedirs(x)
        open(os.path.join(R.SITE, "epl", "index.html"), "w").write("new epl"); open(os.path.join(R.SITE, "nba", "index.html"), "w").write("new nba"); open(os.path.join(clone, "nba", "index.html"), "w").write("live nba")
        json.dump({"sig": "N1"}, open(os.path.join(R.OUT, "nba_sig.json"), "w")); json.dump({"sig": "N1"}, open(os.path.join(clone, "nba", "sig.json"), "w"))
        check(R.preview_changed(clone, "epl") is False and R.preview_changed(clone, "nba") is False, "no Premier League signature in the build and an unchanged NBA one: nothing to publish")
        json.dump({"sig": "E1"}, open(os.path.join(R.OUT, "epl_sig.json"), "w"))
        ch = [n for n in R.PREVIEWS if R.preview_changed(clone, n)]
        done = R.copy_only(clone, ch)
        check(ch == ["epl"] and done == ["epl"] and open(os.path.join(clone, "epl", "index.html")).read() == "new epl" and open(os.path.join(clone, "nba", "index.html")).read() == "live nba",
              "a Premier League page the live site does not have yet is a change: /epl/ alone is copied, the NBA folder is left as it is")
    finally:
        R.SITE, R.OUT = keep; shutil.rmtree(d, ignore_errors=True)


def record_states():
    """build_epl.record_block: what the page says about the grading, in each of its three states"""
    from sports.epl import grade as G
    check(K.record_block(None) == "" and K.record_block({}) == "" and K.record_block({"total": "x"}) == "", "with no grading record in reach the page shows no record block")
    empty = {"format": 1, "sport": "epl", "rounds": [], "total": G.empty(), "waiting": 2, "pwaiting": 0, "missed": {}, "graded": {}}
    h = K.record_block(empty)
    check('class="nbrec none"' in h and "Grading has started" in h and "2 matches are locked and waiting for their final scores" in h and "<details" not in h and "Miss score" not in h
          and "1 match is locked and waiting for its final score" in K.record_block(dict(empty, waiting=1)) and "Each match is locked at kickoff" in K.record_block(dict(empty, waiting=0)),
          "a record with nothing graded yet says grading has started and how many matches are locked and waiting - and shows no numbers")
    S = G.empty(); S.update(matches=10, pmatches=8)
    S["res"] = {"n": 10, "brier": 5.8, "base": 6.4, "ll": 10.0, "bll": 10.6, "top": 6, "btop": 4}
    S["o25"] = {"n": 10, "brier": 2.6, "base": 2.5, "hit": 5}; S["btts"] = {"n": 10, "brier": 2.5, "base": 2.5, "hit": 6}; S["goals"] = {"n": 20, "model": 18.0, "base": 21.0, "err": 2.0}
    S["cal"] = [[4, 0, 0.6], [20, 6, 6.2], [30, 16, 15.0], [12, 9, 8.2], [4, 4, 3.4]]
    P = S["pl"]; P.update(n=170, sub=40, dnp=30, reg=160, reg_start=140)
    P["goal"] = {"n": 170, "hit": 20, "exp": 21.44, "bn": 150, "brier": 10.5, "base": 12.0}; P["assist"] = {"n": 170, "hit": 15, "exp": 14.0, "bn": 150, "brier": 12.0, "base": 12.0}
    P["shots"] = {"n": 150, "model": 135.0, "base": 126.0, "err": 6.0}; P["sot"] = {"n": 150, "model": 60.0, "base": 63.0, "err": 1.0}; P["min"] = {"n": 170, "abs": 1445.0, "err": -100.0}
    P["cal"]["goal"] = [[60, 1, 1.8], [50, 4, 3.5], [40, 8, 6.0], [15, 4, 3.6], [5, 3, 2.0]]
    rec = {"format": 1, "sport": "epl", "since": "2026-11-23", "rounds": [dict(json.loads(json.dumps(S)), gw=12, ids=list("abcdefghij"), pids=list("abcdefgh"))], "total": S, "waiting": 1, "pwaiting": 2,
           "missed": {"m": "2026-11-28"}, "graded": {}, "pgraded": {}}
    h = K.record_block(rec)
    cells = re.findall(r'<tr data-k="(\w+)"><th>.*?</th><td class="(\w*)">([\d.]+)</td><td class="(\w*)">([\d.]+)</td><td class="nbrc-w">([^<]*)</td>', h)
    check(cells == [("res", "win", "0.58", "", "0.64", "model closer"), ("o25", "", "0.26", "win", "0.25", "model behind"), ("btts", "", "0.25", "", "0.25", "the same"), ("goals", "win", "0.90", "", "1.05", "model closer"),
                    ("p_goal", "win", "0.070", "", "0.080", "model closer"), ("p_assist", "", "0.080", "", "0.080", "the same"), ("p_shots", "", "0.90", "win", "0.84", "model behind"), ("p_sot", "win", "0.40", "", "0.42", "model closer")],
          f"graded matches: results, totals, both-to-score and goals show the model beside 'every match alike', and the starters beside their season averages, each naming who is closer ({[c[2] + '/' + c[4] for c in cells]})")
    check("10 matches · 170 starters" in h and "likeliest result right 6 of 10 <i>(the home side every time: 4)</i>" in h and "The board expected 21.4 scorers among 170 starters; 20 scored." in h
          and "Of the 160 players it listed as regulars, 140 started." in h and "40 came on and 30 did not play" in h and "minutes were off by 8 on average" in h
          and "Player results for 2 matches are still to come." in h and "1 match is locked and waiting for a final score." in h and "1 match could not be graded" in h,
          "the headline is matches, starters and how often the likeliest result came in; the notes give scorers expected and seen, the regulars who started, who was not graded, minutes, and what is still waiting or was missed")
    cal = re.findall(r'<tr><th>([^<]*)</th><td>(\d+)%</td><td>(\d+)%</td><td class="nbrc-w">(\d+) (chances?|starters?)</td></tr>', h)
    check([c[:4] for c in cal if c[4].startswith("chance")] == [("under 20%", "0", "15", "4"), ("20 to 40%", "30", "31", "20"), ("40 to 60%", "53", "50", "30"), ("60 to 80%", "75", "68", "12"), ("80% and up", "100", "85", "4")]
          and [c[:4] for c in cal if c[4].startswith("starter")] == [("under 5%", "2", "3", "60"), ("5 to 10%", "8", "7", "50"), ("10 to 20%", "20", "15", "40"), ("20 to 30%", "27", "24", "15"), ("30% and up", "60", "40", "5")],
          "two chance tables: every match chance in its band beside how often it happened, and the starters' chance to score beside how often they scored")
    check("Early days: 10 matches are too few" in h and "<b>Gameweek 12</b> 10 matches, likeliest result right 6 of 10" in h and '<details class="nbrec"' in h and " open" not in h.split(">")[0]
          and "Players are graded only when they started" in h, "a small record says it is too small to judge by, lists the gameweek, starts closed, and says how it is scored")
    big = json.loads(json.dumps(rec)); big["total"]["matches"] = K.EARLY
    nopl = json.loads(json.dumps(rec)); nopl["total"]["pl"] = G.empty()["pl"]; nopl["total"]["pmatches"] = 0
    hn = K.record_block(nopl)
    check("Early days" not in K.record_block(big) and "Players who started" not in hn and "starters" not in hn.split("</summary>")[0] and "Home, draw or away" in hn,
          f"from {K.EARLY} matches on the 'too few' line is gone; before any player results are in, the block shows the match results alone")
    wk = json.loads(json.dumps(rec)); wk["rounds"][0]["gw"] = 20261124; wk["beyond"] = {"k1": "2026-11-25"}
    hw = K.record_block(wk)
    check("<b>Week of Nov 24</b> 10 matches" in hw and "Gameweek" not in hw and "1 match went to extra time or penalties: graded as the draw it was at ninety minutes, with its goals and players left out." in hw
          and "2 matches went to extra time or penalties: graded as the draw they were at ninety minutes, with their goals and players left out." in K.record_block(dict(wk, beyond={"a": "x", "b": "y"}))
          and "extra time" not in h and [K.round_name(x) for x in (12, 20261124, 20270105, 0, None, "x", 20261340)] == ["Gameweek 12", "Week of Nov 24", "Week of Jan 5", "Other matches", "Other matches", "Other matches", "Other matches"],
          "a league without gameweeks lists its rounds by the week ('Week of Nov 24'); a knockout match that went past ninety minutes is named in the notes as graded a draw, goals and players left out")
    B0 = {"matches": [], "teams": {}, "players": []}
    check(K.signature(B0) != K.signature(B0, empty) and K.signature(B0, empty) != K.signature(B0, rec) and K.signature(B0, rec) == K.signature(B0, json.loads(json.dumps(rec))),
          "the page's signature moves when a record first appears and when a match is graded - so the small publish sends it out - and not otherwise")
    mk = lambda det, tot=2.5: {"matches": [{"key": "A-B", "state": "pre", "line": {"details": det, "total": tot}, "xg": {"home": 1.5, "away": 1.0}, "lineups": False}], "teams": {}, "players": []}
    check(K.signature(mk("AAA -145")) == K.signature(mk("AAA -150")) and K.signature(mk("AAA -145")) != K.signature(mk("BBB +120")) and K.signature(mk("AAA -145")) != K.signature(mk("AAA -145", 3.5))
          and K.signature(mk("AAA -145")) != K.signature(mk(None, None)) and K.signature(B0, rec) != K.signature(B0, dict(rec, beyond={"k": "d"})),
          "a posted price that ticks (-145 to -150) does not move the signature - the page is not sent out for that alone - but a new favorite, a new total, a line appearing, or a match graded past ninety minutes does")
    for p in ({"xi": "start", "starts5": 0}, {"xi": None, "starts5": 3}, {"xi": None, "starts5": 2}, {"xi": "bench", "starts5": 5}, {"xi": "no", "starts5": 5}):
        if K.regular(p) != G.regular(p): check(False, f"the page and the grader disagree on who is a regular: {p}")
    check(K.REGULAR == G.REGULAR and len(K.RBAND) == len(G.EDGES) + 1 and len(K.GBAND) == len(G.GOAL_EDGES) + 1, "the page and the grader use one rule for a regular and the same chance bands")
    Bk = {"matches": [{"id": "2", "key": "SJ-HOU", "ko": "2026-12-03T03:00Z"}, {"id": "1", "key": "SJ-HOU", "ko": "2026-11-25T03:00Z"}, {"id": "3", "key": "LAFC-STL", "ko": "2026-11-29T20:00Z"}, {"id": "4", "key": "SJ-HOU", "ko": "2026-12-03T03:00Z"}]}
    check(K.unique_keys(Bk) == 2 and [m["key"] for m in Bk["matches"]] == ["SJ-HOU-1202", "SJ-HOU", "LAFC-STL", "SJ-HOU-1202-2"] and K.unique_keys(Bk) == 0 and K.unique_keys(None) == 0 and K.unique_keys({}) == 0,
          "two matches with the same sides and home (a two-leg playoff tie) get two card ids: the earlier keeps its key, the later gains its date; nothing else moves, and a second pass changes nothing")
    # ---- 11/24: the posted three-way price on the card and in the record ----
    wm = json.loads(json.dumps(rec)); wm["total"]["mkt"] = {"n": 8, "price": 4.8, "model": 5.2, "pll": 8.0, "mll": 8.4, "ptop": 5, "mtop": 4, "on": 6, "oprice": 1.5, "omodel": 1.44}
    hm = K.record_block(wm)
    mc = re.findall(r'<tr data-k="(mk_\w+)"><th>.*?</th><td class="(\w*)">([\d.]+)</td><td class="(\w*)">([\d.]+)</td><td class="nbrc-w">([^<]*)', hm)
    mc = [c[:5] + (c[5].strip(),) for c in mc]
    check(mc == [("mk_res", "", "0.65", "win", "0.60", "price closer"), ("mk_o25", "", "0.24", "", "0.25", "model closer")][:1] + [("mk_o25", "win", "0.24", "", "0.25", "model closer")]
          and "<th>Against the posted price</th>" in hm and "8 matches had a posted price at the lock: the likeliest result was right 4 of 8 for the model and 5 for the price; 6 had a 2.5 goal line." in hm and "the bar the model has to beat" in hm
          and "Against the posted price" not in h and "the bar the model has to beat" not in h,
          f"the record sets the model beside the posted price on the matches that had one, names who is closer, and says the price is the bar to beat; with no priced match graded, none of that is shown ({mc})")
    pm = {"line": {"by": "Draft Kings", "details": "NFO +160", "total": 2.5, "home_ml": 160, "draw_ml": 240, "away_ml": -175}, "p": {"home": 0.39, "draw": 0.28, "away": 0.33}}
    ps = K.price_strip(pm, "NFO", "CHE")
    pc = re.findall(r'<span data-k="(\w+)"><small>([^<]*)</small><b>([^<]*)</b><i>price (\d+)%</i><i>model (\d+)%</i></span>', ps)
    check([c[:3] for c in pc] == [("home", "NFO", "+160"), ("draw", "Draw", "+240"), ("away", "CHE", "−175")] and sum(int(c[3]) for c in pc) in (99, 100, 101) and [c[4] for c in pc] == ["39", "28", "33"]
          and "DraftKings" in ps and "not FanDuel" in ps and "Not a pick" in ps and "when this board was built" in ps,
          f"a card with all three prices posted shows each price, what it implies with the cut taken out, and the model beside it - the book named, not FanDuel, not a pick ({pc})")
    check(K.price_strip(dict(pm, line={"details": "NFO +160", "total": 2.5}), "NFO", "CHE") == "" and K.price_strip(dict(pm, line=None), "NFO", "CHE") == "" and K.price_strip(dict(pm, p={}), "NFO", "CHE") == "",
          "no three-way price posted (or no model chances) = no price strip: nothing is filled in")


def expect(B):
    n = B.get("n_clubs") or 20
    ranks = {}
    # 11/23 (owner: "more specific with positions ... forward/striker, Right wing/Right mid, center mid/center attacking mid, right back"):
    # a row shows the player's specific position when the board has one and is ranked among the regulars at it; else his group, as before
    spot = lambda p: (p.get("role") or p["pos"])
    for pos in sorted({spot(p) for p in B["players"]}):
        for i, p in enumerate(sorted([p for p in B["players"] if spot(p) == pos and K.regular(p)], key=lambda p: (-p["p_goal"], p["name"]))): ranks[(p["id"], p["match"])] = i + 1
    out = []
    for m in B["matches"]:
        h, a = m["home"], m["away"]; p = m["p"]; line = m.get("line") or {}
        cols = {}
        for ab, opp in ((h, a), (a, h)):
            t, o = B["teams"][ab], B["teams"][opp]
            ps = sorted([x for x in B["players"] if x["team"] == ab and x["match"] == m["id"]], key=lambda x: (not K.regular(x), -x["p_goal"], x["name"]))
            role = lambda x: {"start": "in the eleven", "bench": "on the bench", "no": "not in the squad"}.get(x.get("xi")) or f"started {x['starts5']} of last 5"
            cols[ab] = {"def": [f"Goals{ab} #{t['att'][0]}vs{opp} #{n + 1 - o['def'][0]}", f"Shots{ab} #{t['shots_for'][0]}vs{opp} #{n + 1 - o['shots_against'][0]}"], "out": [x["name"] for x in t.get("out") or []], "doubt": [x["name"] for x in t.get("doubt") or []],
                        "players": [[x["id"], x["name"], spot(x), role(x), pct(x["p_goal"]), (f"#{ranks[(x['id'], x['match'])]} {spot(x)}" if (x["id"], x["match"]) in ranks else ""), (x.get("status") or {}).get("tag") or "", not K.regular(x)] for x in ps],
                        "div": any(not K.regular(x) for x in ps)}
        best = m["scores"][0]
        ltxt = " · ".join(x for x in ((line.get("details") or ""), (f"O/U {line['total']:g}" if isinstance(line.get("total"), (int, float)) else "")) if x)
        out.append({"key": m["key"], "h": h, "a": a, "score": f"{m['xg']['home']:.2f}–{m['xg']['away']:.2f}", "small": f"{h} {pct(p['home'])} · draw {pct(p['draw'])} · {a} {pct(p['away'])}", "ko": m["koct"] + " CT",
                    "line": ltxt, "by": ((line.get("by") or "the sportsbook ESPN shows").replace("Draft Kings", "DraftKings") if ltxt else ""),      # the book is named only beside a line: an empty entry (no price posted yet) shows nothing
                    "mk": [pct(p["over25"]), pct(p["btts"]), f"{best[0]} {pct(best[1])}", f"{m['shots']['home']:.0f}–{m['shots']['away']:.0f}"],
                    "nout": sum(len(B["teams"][x].get("out") or []) + len(B["teams"][x].get("doubt") or []) for x in (h, a)), "cols": cols})
    return out, ranks


READ = r"""(function(){
  var tx = function(e){ return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return [...document.querySelectorAll('.grid > .card[id]:not(.summary)')].map(function(c){
    var cols = {}; c.querySelectorAll('ul.col').forEach(function(u){
      var nm = function(e){ return tx(e).replace(tx(e.querySelector('small')), '').trim(); };
      cols[u.getAttribute('data-team')] = {def: [...u.querySelectorAll('.dsum .dm')].map(function(d){ return tx(d.querySelector('.dl')) + tx(d.querySelector('.mu')).replace(/\s+/g, ''); }).map(function(x){ return x.replace(/#/g, ' #').replace(/^(Goals|Shots) /, '$1').replace(/vs /, 'vs'); }),
        out: [...u.querySelectorAll('.inj:not(.epldoubt) em')].map(nm), doubt: [...u.querySelectorAll('.inj.epldoubt em')].map(nm), div: !!u.querySelector('.epldiv'),
        players: [...u.querySelectorAll('li.pl')].map(function(li){ var n = li.querySelector('.nm'), tags = [...n.querySelectorAll('.nbtag')], v = li.querySelector('.ppr .v'), name = tx(n); tags.forEach(function(t){ name = name.replace(tx(t), ''); });
          var st = tags.filter(function(t){ return t.classList.contains('t-q'); }).map(tx)[0] || '';
          return [li.getAttribute('data-pid'), name.trim(), tx(li.querySelector('.pos')), tx(li.querySelector('.role')), v.childNodes[1].textContent.trim(), tx(li.querySelector('.rk')), st, li.classList.contains('eplsub')]; })};
    });
    var mk = c.querySelector('.ginfo .mkt'), by = mk && mk.querySelector('small');
    return {key: c.id, h: tx(c.querySelector('.tm.a b')), a: tx(c.querySelector('.tm.b b')), score: [...c.querySelectorAll('.score .pt')].map(tx).join('–'), small: tx(c.querySelector('.score small')), ko: tx(c.querySelector('.ginfo .gk')),
      line: mk ? tx(mk).replace(by ? tx(by) : '', '').trim() : '', by: by ? tx(by) : '', mk: [...c.querySelectorAll('.eplmk:not(.eplres) b')].map(tx), cols: cols,
      nout: parseInt(tx(c.querySelector('.vbtn[data-view="out"] small')) || '0', 10)};
  });
})()"""


async def main():
    if EPL: rules(); record_states()
    page_path = os.path.join(ROOT, KEY, "index.html")
    if not os.path.exists(page_path):
        check(not os.path.exists(os.path.join(ROOT, KEY, "board.json")), f"this build has no {NAME} page, and no leftover board file (the page is optional; a stale one is not allowed)")
        print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
    src = open(page_path, encoding="utf-8").read()
    B = json.load(open(os.path.join(ROOT, KEY, "board.json")))
    want, ranks = expect(B)
    P = B["players"]; mids = {m["id"] for m in B["matches"]}
    check(B.get("format") == K.FORMAT and B.get("sport") == FEED and len(B["matches"]) >= 1 and len({m["key"] for m in B["matches"]}) == len(B["matches"]) and B.get("data_through"),
          f"the {NAME} page ships its board: {K.round_label(B)}, {len(B['matches'])} matches, {len(P)} player rows, matches through {B.get('data_through')}")
    check(all(abs(m["p"]["home"] + m["p"]["draw"] + m["p"]["away"] - 1) < 0.003 and 0.2 < m["xg"]["home"] < 4.5 and 0.2 < m["xg"]["away"] < 4.5 and 0 < m["p"]["btts"] < 1 and m["p"]["over15"] > m["p"]["over25"] > m["p"]["over35"]
              and abs(sum(s[1] for s in m["scores"]) - 0.4) < 0.4 and m["home"] in B["teams"] and m["away"] in B["teams"] for m in B["matches"]),
          "every match: home, draw and away add up to 100%, the goal rates are in a football match's range, and over 1.5 is likelier than over 2.5 than over 3.5")
    check(all(p["match"] in mids and p["team"] in B["teams"] and p["opp"] in B["teams"] and 0 <= p["p_goal"] < 0.9 and p["p_goal2"] <= p["p_goal"] and 0 <= p["p_assist"] < 0.9 and p["shots"] >= p["sot"] >= 0 and 0 <= p["starts5"] <= p["apps5"] <= 5 and p["pos"] in K.POSN for p in P),
          "every player row has a match and a club on the board, a position, chances between 0 and 90%, shots no fewer than shots on target, and starts no more than appearances")
    from sports.soccer import roles as RL
    # ---- 12/2 (owner 10:28 AM: "Can we do matchup by stat for the other sports like we do with NFL"): each club's row in every set of
    # positions, as the board carries it and as the card's fold shows it
    BMU = B.get("mu") or {}; ORD = BMU.get("order") or []; onb = sorted({x for m in B["matches"] for x in (m["home"], m["away"])})
    prow = lambda ab, side, k, st: ((((B["teams"].get(ab) or {}).get("pos") or {}).get(side) or {}).get(k) or {}).get(st)
    if ORD:
        whole = len(B["teams"]) >= (B.get("n_clubs") or 0)       # MLS in its playoffs lists only the clubs still playing, ranked among all thirty
        rows = [(ab, side, k, st, prow(ab, side, k, st)) for ab in B["teams"] for side in ("off", "def") for k in ORD for st in RL.MU_STATS if prow(ab, side, k, st)]
        check(ORD == [x[0] for x in RL.GRID] and len(rows) >= 0.8 * len(B["teams"]) * 2 * len(ORD) * 4 and all(1 <= v[0] <= v[3] <= (B.get("n_clubs") or len(B["teams"])) and v[1] >= 0 and v[2] is None for *_, v in rows),
              f"the board carries each club's row in every set of positions ({', '.join(BMU['names'][k] for k in ORD)}): what its starters there produce and what it allows the other side's, "
              f"in goals, assists, shots and shots on target - a rank among the clubs with {BMU.get('min')} starts in the set, and the figure per 90 minutes ({len(rows)} rows for {len(B['teams'])} clubs)")
        bad = [(k, st, side) for side in ("off", "def") for k in ORD for st in RL.MU_STATS
               for x in [sorted((v[0], v[1]) for ab, sd, kk, s2, v in rows if sd == side and kk == k and s2 == st)]
               if any(a[1] < b[1] or a[0] == b[0] for a, b in zip(x, x[1:])) or (whole and [a[0] for a in x] != list(range(1, len(x) + 1)))]
        check(not bad, ("in each of them the ranks are 1 to the number of clubs ranked, and" if whole else f"this board lists {len(B['teams'])} of the league's {B.get('n_clubs')} clubs, so a set's ranks have gaps; in each of them no two clubs share a rank, and the ranks")
              + " run with the figures: more per 90 is never ranked below less" + (f" (off: {bad[:3]})" if bad else ""))
        # the same numbers by two roads: a player's own pill (RoleRanks.matchup) names the set it used; where that set is one of the fold's, they must agree
        same_ = [(p["name"], st) for p in P if (p.get("mu") or {}).get("b") in ORD for st in RL.MU_STATS
                 for o, d in [(prow(p["team"], "off", p["mu"]["b"], st), prow(p["opp"], "def", p["mu"]["b"], st))] if not (o and d and p["mu"][st][0] == o[0] and p["mu"][st][2] == d[0] and abs(p["mu"][st][4] - o[1]) < 0.006 and abs(p["mu"][st][5] - d[1]) < 0.006)]
        nsame = sum(1 for p in P if (p.get("mu") or {}).get("b") in ORD)
        check(not same_ and nsame > 0, f"a player's own matchup pill and his club's row say the same thing: for the {nsame} player rows whose pill is read over one of these sets, the club's rank, the opponent's rank and both figures match the fold's" + (f" (off: {same_[:3]})" if same_ else ""))
        check("<dt>Matchup by stat</dt>" in src and "Starters only, this season" in src, "the key explains Matchup by stat: the sets of positions, the four stats, which way the ranks run, and that it counts starters only")
    else:
        check('<details class="mbsg"' not in src and "<dt>Matchup by stat</dt>" not in src, "this board has no rows by position for its clubs: no card has a Matchup by stat fold and the key does not describe one")
    B0 = json.loads(json.dumps(B)); B0.pop("mu", None)
    for t_ in B0["teams"].values(): t_.pop("pos", None)
    c0 = K.match_card(B0["matches"][0], B0, ranks)
    check("mbsg" not in c0 and 'class="cols"' in c0 and ("mbsg" in K.match_card(B["matches"][0], B, ranks)) == bool(ORD and all((B["teams"][x].get("pos") or {}).get("off") for x in (B["matches"][0]["home"], B["matches"][0]["away"]))),
          "taken off the board, the rows leave a match card as it was before them - no fold, the two clubs' columns as they were")
    uniq = {p["id"]: p for p in P}; named = [p for p in uniq.values() if p.get("role") in RL.ROLES]; reg = [p for p in P if K.regular(p)]
    if any(p.get("role") for p in P):
        tally = {r: sum(1 for p in named if p["role"] == r) for r in RL.ROLES}
        check(all(p.get("role") in RL.ROLES + ((None,) if EPL else ("SUB",)) for p in P) and sum(1 for p in reg if p.get("role") in RL.ROLES) >= 0.9 * len(reg) and all(p["starts"] == 0 for p in P if p.get("role") in (None, "SUB"))
              and tally["GK"] >= len(B["teams"]) * 0.8 and tally["CB"] >= tally["GK"] and tally["ST"] >= len(B["teams"]) * 0.6 and tally["LW"] + tally["RW"] + tally["LM"] + tally["RM"] + tally["LWB"] + tally["RWB"] >= len(B["teams"])
              and "<dt>Position</dt>" in src and "read from how ESPN drew his side in his last ten starts" in src
              and (("keeps the fantasy list's group" in src) if EPL else ("he has only come off the bench this season, so there is no position to go on" in src)),
              f"specific positions: {len(named)} of {len(uniq)} players carry one from ESPN's elevens ({', '.join(f'{k} {v}' for k, v in tally.items() if v)}); "
              + (f"the {len(uniq) - len(named)} with no start this season keep the fantasy list's group" if EPL else f"the {len(uniq) - len(named)} who have only come off the bench are marked SUB, not given a guessed position")
              + "; the key says how a position is read")
    else:
        check("<dt>Position</dt>" not in src, "this board was built before specific positions: rows show the position group and the key claims nothing more")
    outs = {(ab, o["name"]) for ab, t in B["teams"].items() for o in t.get("out") or []}
    if EPL:
        check(not any((p.get("status") or {}).get("tag") in ("Out", "Suspended") for p in P) and all(o["tag"] in ("Out", "Suspended") for t in B["teams"].values() for o in t.get("out") or []) and all(o["tag"].endswith("%") or o["tag"] == "Doubt" for t in B["teams"].values() for o in t.get("doubt") or []),
              f"nobody listed out or suspended has numbers ({len(outs)} out across the clubs); a doubt keeps his, with his chance of playing")
    else:
        st_ = B.get("standin") or {}
        check(B.get("no_availability") is True and not outs and not any(t.get("doubt") for t in B["teams"].values()) and not any(p.get("status") for p in P) and not B.get("gameweeks")
              and all(isinstance(m.get("gw"), int) and m["gw"] > 20260000 for m in B["matches"]) and st_.get("off_target", 0) > 0 and abs(st_["on_target"] - 3 * st_["off_target"]) < 0.001 and 0.1 < st_["on_target"] < 0.35,
              f"this league's board says what it lacks: no injury list (nobody is out, nobody a doubt), no gameweeks (each match carries its week as its round), and a shot-based stand-in for expected goals "
              f"(a shot on target counts {st_.get('on_target')} of a goal, three times one off target)")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "sitemap.xml")) else ""
    linkers = [rel for rel in ("index.html", "boards/index.html", "build/index.html", "stocks/index.html", "social/index.html") if os.path.exists(os.path.join(ROOT, rel)) and re.search(r'href="/%s/?"' % KEY, open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read())]
    check(f"/{KEY}/" not in sm and not linkers, f"it is a preview: not in the sitemap, and no NFL page or menu links to it ({linkers})")
    body = re.sub(r"<style.*?</style>|<script.*?</script>", "", src, flags=re.S)
    said = f"{NAME} preview" in src and "Model numbers only" in src and "Player numbers assume he starts" in src and "Nothing here is a pick" in src   # 12/1: the league's slip (sport_slip.py) may send saved legs to FanDuel, so the address is on the page
    check(f"<title>BetSweep · {NAME} Matchup Boards</title>" in src and f"<small>{NAME} · {K.round_label(B)}</small>" in src and (EPL or "Premier League preview" not in src),
          f"the page is named for its league: {NAME} · {K.round_label(B)}")
    if EPL:
        check(said and "thin evidence" in src and "checked against ESPN" in src and "shot-based stand-in" not in src,
              "the page says what it is: a preview, model numbers only, player numbers for a start, nothing a pick; where its data comes from; and that the test results behind it are thin")
    else:
        st_ = B.get("standin") or {}
        check(said and "This league has no expected-goals data, so a shot-based stand-in is used, and no injury list is read yet." in src and "it has not been tested on past seasons here" in src
              and f'a shot on target counts {st_["on_target"]:.2f} of a goal, one off target {st_["off_target"]:.2f}' in src and "No injury list is read for this league yet" in src and "Fantasy Premier League" not in body
              and "FPL-Elo-Insights" not in body and f'#{B["n_clubs"]} (red) the least' in src and "this board's regular starters" in src
              and (("Player lines are in for" in src) == (B.get("with_players", 0) < 0.95 * B.get("played", 0))),
              f"the page says what it is and what it lacks: a preview, model numbers only, nothing a pick; expected goals replaced by a shot-based stand-in that has not been tested on past seasons; no injury list; "
              f"ESPN named as the source and not the Premier League's; the color key runs to #{B['n_clubs']}")
    check(not re.search(r"\b(best bet|lock of|value bet|\+EV)\b", re.sub(r"<[^>]+>", " ", body), re.I), "nothing on it is called a best bet or value")
    # ---- the grading record: the page says only what the record beside it supports
    rp = os.path.join(ROOT, KEY, "record.json"); R = json.load(open(rp)) if os.path.exists(rp) else None
    if R is not None: check(R.get("sport") == FEED, f"the grading record beside the page is this league's own ({R.get('sport')})")
    from sports.epl import grade as G
    npx = sum(1 for m in B["matches"] if G.market(m.get("line"))); gpx = len(re.findall(r'<div class="eplpx"', src))
    check(gpx == npx and (npx == 0 or ("not FanDuel" in src and "Not a pick" in src)), f"the posted three-way price is on every card that has all three prices and on no other ({gpx} of {len(B['matches'])} cards; the board has {npx})")
    RS = G.summary(R) if R else None
    if R is None:
        check('id="nbrec"' not in src and "locked at kickoff and graded" not in src, "no grading record ships with the page: no record block, and the note does not claim any grading")
    elif RS is None:
        check('<p class="nbrec none" id="nbrec">' in src and "every match is locked at kickoff and graded against the result first" in src and '<details class="nbrec"' not in src,
              f"the record ships with nothing graded yet ({R.get('waiting')} waiting): the page says grading has started and shows no numbers")
    else:
        blk = src[src.find('<details class="nbrec"'):]; blk = blk[:blk.find("</details>")]
        cells = re.findall(r'<tr data-k="(\w+)"><th>.*?</th><td class="\w*">([\d.]+)</td><td class="\w*">([\d.]+)</td>', blk)
        wantr = [(k, f"{RS[k]['model']:.2f}", f"{RS[k]['base']:.2f}") for k in ("res", "o25", "btts", "goals") if RS.get(k)]
        if RS.get("mkt"):     # 11/24: the model beside the posted price, on the matches that had one
            wantr.append(("mk_res", f"{RS['mkt']['model']:.2f}", f"{RS['mkt']['price']:.2f}"))
            if RS["mkt"].get("o25"): wantr.append(("mk_o25", f"{RS['mkt']['o25']['model']:.2f}", f"{RS['mkt']['o25']['price']:.2f}"))
        # 12/2: the FanDuel rows (the player legs against FanDuel's saved prices, on the panel since 93d34eac) were never added to this
        # list, so the check failed whenever they were on the page - the live one included. They are the shipped record's own numbers.
        fdt = ((R.get("fd") or {}).get("total") or {})
        if (fdt.get("all") or {}).get("legs"):
            wantr += [("fd_" + k, f"{fdt[k]['model']:.3f}", f"{fdt[k]['price']:.3f}") for k in ("goal", "assist", "ga", "shots", "sot", "all") if fdt.get(k)]     # 12/5: "ga" (to score or assist, priced from 12/2) is a row too
        if RS.get("pl"):
            wantr += [("p_" + k, f"{RS['pl'][k]['model']:.{d}f}", f"{RS['pl'][k]['base']:.{d}f}") for k, d in (("goal", 3), ("assist", 3), ("shots", 2), ("sot", 2)) if RS["pl"].get(k) and RS["pl"][k].get("model") is not None and RS["pl"][k].get("base") is not None]
        check(cells == wantr and f"{RS['matches']} match{'es' if RS['matches'] != 1 else ''}" in blk and "every match is locked at kickoff and graded against the result first" in src,
              f"the record block is the record file's: {RS['matches']} matches, players of {RS['pmatches']}, " + ", ".join(f"{k} {m} vs {b}" for k, m, b in wantr))
        tot = G.empty()
        for r_ in R["rounds"]: G.add(tot, r_)
        # a record written before a new sum existed (the posted-price sums, 11/24) has no such key yet: both sides are read with every sum this version knows
        check(G.rounded(tot) == G.rounded(G.add(G.empty(), R["total"])) and len(re.findall(r"<li><b>", blk)) == min(5, len(R["rounds"])) and (("Early days" in blk) == (RS["matches"] < K.EARLY))
              and sum(len(r_.get("ids") or []) for r_ in R["rounds"]) == R["total"]["matches"] and sum(len(r_.get("pids") or []) for r_ in R["rounds"]) == R["total"]["pmatches"],
              f"the record's totals are the sum of its gameweeks, each graded match is named once, the last gameweeks are listed, and a record under {K.EARLY} matches says it is too small to judge by")

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme, vw, vh, phone in (("light", 390, 844, True), ("dark", 390, 844, True), ("dark", 1280, 900, False)):
            T = lambda s: f"[{theme} {'phone' if phone else 'desktop'}] {s}"
            ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            await ctx.route("**/*supabase*/**", lambda r: r.abort())
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/{KEY}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1300)
            # 11/23 (owner: "Epl can we have soccer ball and goal. Maybe other soccer related things"): the card heads wear the pitch tile
            bgi = await pg.evaluate("getComputedStyle(document.querySelector('.card .hd')).backgroundImage")
            check("M24%20118V78h60v40" in bgi and ("20%2C26%2C36" if theme == "light" else "239%2C233%2C218") in bgi and "M24%2018l10%2010" not in bgi and "M34%20120V82h32v38" not in bgi,
                  T("the card heads wear the soccer texture (goal and net, ball, centre circle, corner flag) in this theme's ink, not the NFL's or the NBA's"))
            got = await pg.evaluate(READ)
            if theme == "light":
                check([g["key"] for g in got] == [w["key"] for w in want], f"one card a match, in kickoff order ({', '.join(g['key'] for g in got[:6])}...)")
                bad = [(g["key"], k, g[k], w[k]) for g, w in zip(got, want) for k in ("h", "a", "score", "small", "ko", "line", "by", "mk", "nout") if g[k] != w[k]]
                check(not bad, "each card's clubs (home first), expected goals, result chances, kickoff, posted line with the book named, the four match tiles and the count of outs and doubts are the board's"
                      + (f" (off: {bad[:2]})" if bad else f" (e.g. {got[0]['h']} {got[0]['score']} {got[0]['a']}: {got[0]['small']}; tiles {got[0]['mk']})"))
                badc = [(g["key"], ab, k, (g["cols"].get(ab) or {}).get(k), w["cols"][ab][k]) for g, w in zip(got, want) for ab in w["cols"] for k in ("def", "out", "doubt", "div") if (g["cols"].get(ab) or {}).get(k) != w["cols"][ab][k]]
                check(not badc, "each club's column: what the opponent allows in goals and in shots (1 = allows the most), who is out and who is a doubt, as the board has them" + (f" (off: {badc[:2]})" if badc else ""))
                badp = [(g["key"], ab, x, y) for g, w in zip(got, want) for ab in w["cols"] for x, y in zip((g["cols"].get(ab) or {}).get("players") or [], w["cols"][ab]["players"]) if x != y] \
                       + [(g["key"], ab, "count") for g, w in zip(got, want) for ab in w["cols"] if len((g["cols"].get(ab) or {}).get("players") or []) != len(w["cols"][ab]["players"])]
                n = sum(len(c["players"]) for w in want for c in w["cols"].values())
                check(not badp and n == len(P), f"all {n} player rows: the regulars first by chance to score, the others under a line, each with position, starts in the last five, chance to score, his rank among this round's regulars and his doubt tag" + (f" (off: {badp[:2]})" if badp else ""))
            st = await pg.evaluate("""(function(){ var cs = [...document.querySelectorAll('.grid > .card[id]:not(.summary)')], c = cs[0], vb = [...c.querySelectorAll('.vbtn')].filter(function(x){ return x.getClientRects().length; }), bar = document.querySelector('.nbbar'), ks = [...bar.children].filter(function(x){ return !x.classList.contains('nblg'); }).map(function(x){ return Math.round(x.getBoundingClientRect().top); }), mk = c.querySelector('.eplmk');
              var pill = function(a){ return [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')]; }, lr = document.querySelector('.nblg'), lc = lr && lr.querySelector('a[aria-current]'), bx = function(e){ return e.getBoundingClientRect(); }, sr = document.querySelector('.nbsw:not(.nblg)');
              var lrow = lr ? {below: bx(lr).top - bx(sr).bottom, fit: bx(lr).right <= innerWidth + 1 && bx(lr).left >= -1, curin: !!lc && bx(lc).left >= bx(lr).left - 1 && bx(lc).right <= bx(lr).right + 1, h: bx(lr).height, tap: Math.min.apply(null, [...lr.querySelectorAll('a')].map(function(a){ return bx(a).height; })),
                oneline: [...lr.querySelectorAll('a')].every(function(a){ return Math.abs(bx(a).top - bx(lr.querySelector('a')).top) < 2; })} : null;
              return {compact: document.body.classList.contains('compact'), shown: cs.filter(function(x){ return x.querySelector('.cols').getClientRects().length; }).length, vb: vb.map(function(x){ var r = x.getBoundingClientRect(); return [x.textContent.replace(/\\s+/g, ' ').trim(), r.height]; }),
                over: document.documentElement.scrollWidth - innerWidth, sw: [...document.querySelectorAll('.nbsw:not(.nblg) a')].map(pill), lg: [...document.querySelectorAll('.nbsw.nblg a')].map(pill), lrow: lrow, bar: Math.max.apply(null, ks) - Math.min.apply(null, ks),
                mk: [mk.getClientRects().length > 0, mk.getBoundingClientRect().height, [...mk.children].every(function(x){ return x.scrollWidth <= x.clientWidth + 1; })], font: getComputedStyle(c.querySelector('.tm b')).fontFamily,
                names: cs.every(function(x){ return [...x.querySelectorAll('.hd .tm span:not(.badge)')].every(function(s){ return s.getBoundingClientRect().height < 34; }); })}; })()""")
            multi = len(want) > 1
            check(st["compact"] == multi and st["shown"] == (0 if multi else 1) and st["over"] <= 0, T(f"scorecards first, as on the NFL boards: {len(want)} matches, none opened, no sideways scroll"))
            # 11/23: one switch for every sport page - NFL, CFB, NBA, Soccer - linking only to pages in this build; on a soccer page a second row has the leagues
            check(st["sw"] == switch_want.sports(ROOT, KEY) and st["bar"] <= 6,
                  T(f"the sport switch: {' | '.join(x[0] for x in st['sw'])} - Soccer marked as this page's sport and pointing at this league, on one row with the key"))
            wl = switch_want.leagues(ROOT, KEY); lr = st["lrow"]
            if wl:
                check(st["lg"] == wl and lr and 0 <= lr["below"] <= 24 and lr["fit"] and lr["curin"] and lr["oneline"] and lr["tap"] >= 36 and lr["h"] <= 64,
                      T(f"under it the leagues that have a page: {' | '.join(x[0] for x in st['lg'])} - {NAME} marked and in view, the row on one line inside the screen ({lr and round(lr['h'])}px; it scrolls sideways on its own when it is too wide)"))
            else:
                check(st["lg"] == [] and lr is None, T(f"{NAME} is the only soccer league with a page in this build: no league row"))
            # 12/2: a match whose elevens are in has a third button in front, Line-ups (sport_pitch.py; tests/soccer_pitch.py reads the pitch) -
            # and keeps it once it has kicked off (the same evening)
            m0 = next((m for m in B["matches"] if m.get("key") == want[0].get("key")), {})
            wantb = (["Line-ups"] if m0.get("xi") and m0.get("espn") else []) + ["Projections", "Who's out"]
            check(len(st["vb"]) == len(wantb) and all(v[0].startswith(w) for v, w in zip(st["vb"], wantb)) and min(v[1] for v in st["vb"]) >= 38 and st["mk"][0] and st["mk"][1] <= 78 and st["mk"][2] and st["names"],
                  T(f"each card shows its four match tiles in one row ({st['mk'][1]:.0f}px, nothing cut off), club names on one line, and its buttons: {', '.join(wantb)}"))
            k0 = want[0]["key"]; w0 = want[0]
            await pg.click(f'#{k0} .vbtn[data-view="proj"]'); await pg.wait_for_timeout(350)
            o = await pg.evaluate("""(function(k){ var c = document.getElementById(k), r = [...c.querySelectorAll('li.pl')].filter(function(x){ return x.getClientRects().length; }), f = r[0];
              return {exp: c.classList.contains('expanded'), view: c.getAttribute('data-view'), rows: r.length, rowh: f.querySelector('.prow').getBoundingClientRect().height, w: parseFloat(getComputedStyle(f.querySelector('.ppr i')).getPropertyValue('--w')), over: document.documentElement.scrollWidth - innerWidth}; })""", k0)
            nrows = sum(len(c["players"]) for c in w0["cols"].values())
            check(o["exp"] and o["view"] == "proj" and o["rows"] == nrows and o["rowh"] >= 44 and o["over"] <= 0, T(f"Projections opens the match: {nrows} player rows, each {o['rowh']:.0f}px tall to tap"))
            # ---- 12/2: Matchup by stat on the card
            hasg = bool(ORD) and all((B["teams"][x].get("pos") or {}).get("off") for x in (w0["h"], w0["a"]))
            f0 = await pg.evaluate("""(function(k){ var c = document.getElementById(k), d = [...c.children].filter(function(x){ return x.matches('details.mbsg'); })[0]; if(!d) return null;
              return {open: d.open, tables: d.querySelectorAll('table').length, tpl: d.querySelectorAll('template').length, sh: d.querySelector('summary').getBoundingClientRect().height, shown: d.getClientRects().length,
                above: !!(d.compareDocumentPosition(c.querySelector('.cols')) & 4), n: document.querySelectorAll('.card > details.mbsg').length, text: d.querySelector('summary').textContent.replace(/\\s+/g, ' ').trim()}; })""", k0)
            if not hasg:
                check(f0 is None, T("this board has no rows by position for this match's clubs: its card has no Matchup by stat fold"))
            else:
                ng = sum(1 for m_ in B["matches"] if all((B["teams"][x].get("pos") or {}).get("off") for x in (m_["home"], m_["away"])))
                check(bool(f0) and not f0["open"] and f0["tables"] == 0 and f0["tpl"] == 1 and f0["shown"] and f0["above"] and f0["sh"] >= (36 if phone else 30) and f0["n"] == ng and f0["text"].startswith("Matchup by stat") and "per 90 minutes" in f0["text"],
                      T(f"each of the {ng} matches has a Matchup by stat fold above its two clubs, closed, {f0['sh'] if f0 else 0:.0f}px tall to tap; its table is not part of the page until it is opened"))
                await pg.click(f'#{k0} > details.mbsg > summary'); await pg.wait_for_timeout(300)
                f1_ = await pg.evaluate("""(function(k){ var c = document.getElementById(k), d = [...c.children].filter(function(x){ return x.matches('details.mbsg'); })[0], t = d.querySelector('table'), tx = function(e){ return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; };
                  if(!t) return {open: d.open, rows: [], heads: []};
                  var w = d.querySelector('.mbtbl');
                  return {open: d.open, tpl: d.querySelectorAll('template').length, heads: [...t.querySelectorAll('thead th')].map(tx),
                    rows: [...t.querySelectorAll('tbody tr')].map(function(r){ return r.classList.contains('pg') ? ['#', tx(r)] : [tx(r.querySelector('th'))].concat([...r.querySelectorAll('td')].map(function(td){ return tx(td.querySelector('.rkc')) + '/' + tx(td.querySelector('small')); })); }),
                    over: document.documentElement.scrollWidth - innerWidth, wide: w.scrollWidth - w.clientWidth, small: Math.min.apply(null, [...t.querySelectorAll('.rkc')].map(function(e){ return parseFloat(getComputedStyle(e).fontSize); }))}; })""", k0)
                cell = lambda x: f"{x[0]}/{x[1]:.2f}" if x else "/"
                wrows = []
                for k in ORD:
                    body = [[word, cell(prow(w0["h"], "off", k, st)), cell(prow(w0["a"], "def", k, st)), cell(prow(w0["a"], "off", k, st)), cell(prow(w0["h"], "def", k, st))]
                            for st, word in (("goal", "goals"), ("assist", "assists"), ("shots", "shots"), ("sot", "on target")) if prow(w0["h"], "off", k, st) or prow(w0["a"], "off", k, st)]
                    if body: wrows += [["#", BMU["names"][k]]] + body
                check(f1_["open"] and f1_.get("tpl") == 0 and f1_["heads"] == ["", f"{w0['h']} att", f"{w0['a']} def", f"{w0['a']} att", f"{w0['h']} def"] and f1_["rows"] == wrows and len(wrows) >= 4,
                      T(f"opened, it is the board's: {sum(1 for r in wrows if r[0] == '#')} sets of positions by 4 stats, {w0['h']}'s rank beside what {w0['a']} allows and {w0['a']}'s beside what {w0['h']} allows, each with its figure per 90 minutes "
                        f"(e.g. {wrows[0][1]} {wrows[1][0]}: {' '.join(wrows[1][1:])})") + ("" if f1_["rows"] == wrows else f" (page {f1_['rows'][:3]}, board {wrows[:3]})"))
                check(f1_.get("over", 1) <= 0 and f1_.get("wide", 9) <= 1 and f1_.get("small", 0) >= 10.5, T(f"the table fits the screen with nothing to scroll sideways, its ranks {f1_.get('small', 0):g}px"))
                if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"{KEY}_{theme}_{'phone' if phone else 'desk'}_fold.png"))
                await pg.click(f'#{k0} > details.mbsg > summary'); await pg.wait_for_timeout(200)
            # ---- a player opened
            tm = w0["h"]; pid = w0["cols"][tm]["players"][0][0]; X = next(x for x in P if x["id"] == pid and x["match"] == B["matches"][0]["id"]); O = B["teams"][X["opp"]]; n = B.get("n_clubs") or 20
            await pg.click(f'#{k0} li.pl[data-pid="{pid}"] .prow'); await pg.wait_for_timeout(250)
            d = await pg.evaluate(r"""(function(a){ var li = document.querySelector('#' + a[0] + ' li.pl[data-pid="' + a[1] + '"]'), dd = li.querySelector('.pdetail'), tx = function(e){ return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
              return {hidden: dd.hidden, chips: [...dd.querySelectorAll('.sl .sc')].map(function(c){ return [c.getAttribute('data-k'), tx(c.querySelector('small')), tx(c.querySelector(':scope > b')).replace(/\s*(chance|proj)$/, ''), tx(c.querySelector('.mu i')), tx(c.querySelector('.fd'))]; }),
                lad: [...dd.querySelectorAll('.nblad li')].map(function(l){ return [tx(l.querySelector('span')), [...l.querySelectorAll('em')].map(function(e){ var k = e.cloneNode(true); [...k.querySelectorAll('button')].forEach(function(b){ b.remove(); }); return tx(k).replace(' ', ''); })]; }), rec: [...dd.querySelectorAll('.nbl5 tbody tr')].map(function(r){ return [...r.children].map(tx); }),
                flags: [...dd.querySelectorAll('.flags .fg')].map(tx), over: document.documentElement.scrollWidth - innerWidth, wide: dd.scrollWidth - dd.clientWidth}; })""", [k0, pid])
            ag, ash = n + 1 - O["def"][0], n + 1 - O["shots_against"][0]; f2 = lambda v: "–" if v is None else f"{v:.2f}"; tot = X["tot"]
            T_ = B["teams"][X["team"]]
            wchips = [["goal", "To score", pct(X["p_goal"]), f"{X['team']} #{T_['att'][0]}", f"{tot['goals']} goal{'s' if tot['goals'] != 1 else ''} in {X['mins']} min 2+: {pct(X['p_goal2'])}"], ["assist", "An assist", pct(X["p_assist"]), f"{X['team']} #{T_['att'][0]}", f"{tot['assists']} this season"],
                      ["shots", "Shots", f"{X['shots']:.1f}", f"{X['team']} #{T_['shots_for'][0]}", f"{f2(X['per90'].get('shots'))} per 90 {tot['shots']} taken"], ["sot", "On target", f"{X['sot']:.1f}", f"{X['team']} #{T_['shots_for'][0]}", f"{f2(X['per90'].get('sot'))} per 90 {tot['sot']} this season"]]
            MU = X.get("mu") or {}          # 12/1: his position's ranks, per stat, when the board carries them (RL.RoleRanks)
            if MU.get("b"):
                for row in wchips: row[3] = f"{X['team']} {MU['b']} #{MU[row[0]][0]}"
            # 12/2 (owner: "'To score or assist' is a major leg ... I personally like adding it"): a fifth tile between the assist and the shots -
            # the chance of either, its fair price, and what is known of FanDuel's price (words that differ with what is saved, so only their start is held here)
            import sport_pitch as XI
            pga = XI.ga(X); gt = [c for c in d["chips"] if c[0] == "ga"]; d["chips"] = [c for c in d["chips"] if c[0] != "ga"]
            gaok = len(gt) == 1 and gt[0][:4] == ["ga", "To score or assist", pct(pga), ""] and gt[0][4].startswith("fair " + K.american(XI.fair(pga)))
            check(not d["hidden"] and d["chips"] == wchips and gaok and d["over"] <= 0 and d["wide"] <= 1, T(f"{X['name']} opened: his chance to score, of an assist and of either, his shots and shots on target, each with what {X['opp']} allow and his season beside it") + ("" if d["chips"] == wchips and gaok else f" (page {d['chips']} {gt}, board {wchips})"))
            wl = [[cap, [f"{L}+{pct(pr)}" for L, pr in X["ladder"][k] if pr >= 0.03]] for k, cap in (("shots", "Shots"), ("sot", "Shots on target")) if any(pr >= 0.03 for L, pr in X["ladder"][k])]
            check(d["lad"] == wl and d["rec"] == [[str(c) for c in g[:7]] for g in reversed(X["recent"])], T(f"the chance of each number of shots is the board's ({'; '.join(a + ' ' + ' '.join(b) for a, b in wl[:1])}), and his last {len(X['recent'])} appearances are listed newest first"))
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"{KEY}_{theme}_{'phone' if phone else 'desk'}_player.png"))
            # ---- a player who is not a regular says so
            sub = next((x for x in P if x["match"] == B["matches"][0]["id"] and not K.regular(x) and x.get("xi") is None and not x.get("status")), None)
            if sub:
                await pg.click(f'#{k0} li.pl[data-pid="{sub["id"]}"] .prow'); await pg.wait_for_timeout(250)
                fl = await pg.evaluate("""(function(a){ var li = document.querySelector('#' + a[0] + ' li.pl[data-pid="' + a[1] + '"]'); return [[...li.querySelectorAll('.flags .fg')].map(function(e){ return e.textContent.trim(); }), li.classList.contains('eplsub'), li.querySelector('.flags li') ? li.querySelector('.flags li').textContent : '']; })""", [k0, sub["id"]])
                check(fl[0] == ["Not a regular starter"] and fl[1] and f"started {sub['starts5']} of his club's last 5" in fl[2], T(f"{sub['name']}, who started {sub['starts5']} of the last 5, sits under the line and is flagged: his numbers are for a start"))
            # ---- Who's out
            await pg.click(f'#{k0} .vbtn[data-view="out"]'); await pg.wait_for_timeout(300)
            v = await pg.evaluate("""(function(k){ var c = document.getElementById(k), vis = function(x){ return x.getClientRects().length; }; return {view: c.getAttribute('data-view'), rows: [...c.querySelectorAll('li.pl, .epldiv')].filter(vis).length,
              outs: [...c.querySelectorAll('.inj em')].filter(vis).length, none: [...c.querySelectorAll('.nbnoout')].filter(vis).length, said: [...c.querySelectorAll('.nbnoout')].filter(vis).map(function(x){ return x.textContent.trim(); })}; })""", k0)
            if EPL:
                check(v["view"] == "out" and v["rows"] == 0 and v["outs"] == w0["nout"] and v["none"] == sum(1 for ab in (w0["h"], w0["a"]) if not B["teams"][ab].get("out")) and all(x == "Nobody listed out." for x in v["said"]),
                      T(f"Who's out shows the {w0['nout']} players out or doubtful for the two clubs and no player rows; a club with nobody out says so"))
            else:
                check(v["view"] == "out" and v["rows"] == 0 and v["outs"] == 0 and v["said"] == ["No injury list is read for this league yet."] * 2, T("Who's out shows no player rows and says, for each club, that no injury list is read for this league yet - not that nobody is out"))
            if hasg:
                fo = await pg.evaluate("(function(k){ var d = [...document.getElementById(k).children].filter(function(x){ return x.matches('details.mbsg'); })[0]; return d ? d.getClientRects().length : -1; })", k0)
                check(fo == 0, T("Who's out is about who is out: the Matchup by stat fold is not in that view"))
            await pg.click(f'#{k0} .vbtn[data-view="out"]'); await pg.wait_for_timeout(250)
            # ---- the Slate card
            await pg.evaluate("window.scrollTo(0, 0)"); await pg.click(".card.summary .hd"); await pg.wait_for_timeout(250)
            s = await pg.evaluate(r"""(function(){ var c = document.querySelector('.card.summary'), tx = function(e){ return e.textContent.replace(/\s+/g, ' ').trim(); }, cols = [...c.querySelectorAll('.sumgrid > div')];
              return {exp: c.classList.contains('expanded'), heads: cols.map(function(x){ return tx(x.querySelector('h3')).replace(tx(x.querySelector('h3 small')), '').trim(); }), ms: [...cols[0].querySelectorAll('li a')].map(function(a){ return a.getAttribute('href'); }),
                sc: [...cols[1].querySelectorAll('li')].map(function(l){ return [l.querySelector('a').getAttribute('data-open'), l.querySelector('a').getAttribute('href'), tx(l.querySelector('.bl-m'))]; }), sh: [...cols[2].querySelectorAll('li a')].map(function(a){ return a.getAttribute('data-open'); })}; })()""")
            key = {m["id"]: m["key"] for m in B["matches"]}; reg = [x for x in P if K.regular(x)]
            sc6 = sorted(reg, key=lambda x: (-x["p_goal"], x["name"]))[:6]; sh6 = sorted(reg, key=lambda x: (-x["shots"], x["name"]))[:6]
            check(s["exp"] and s["heads"] == ["Matches", "Likeliest scorers", "Most shots"] and s["ms"] == ["#" + m["key"] for m in B["matches"]] and [x[:2] for x in s["sc"]] == [[x["id"], "#" + key[x["match"]]] for x in sc6]
                  and all(x[2] == f"{pct(y['p_goal'])} to score {y['shots']:.1f} shots" for x, y in zip(s["sc"], sc6)) and s["sh"] == [x["id"] for x in sh6],
                  T(f"the Slate card: every match, the six likeliest scorers among the regulars ({', '.join(x['name'] + ' ' + pct(x['p_goal']) for x in sc6[:3])}) and the six with the most shots"))
            if s["sc"]:
                await pg.click(f'.card.summary a[data-open="{s["sc"][0][0]}"]'); await pg.wait_for_timeout(600)
                j = await pg.evaluate("""(function(a){ var c = document.querySelector(a[1]), li = c.querySelector('li.pl[data-pid="' + a[0] + '"]'), r = li.getBoundingClientRect(); return [c.classList.contains('expanded'), !li.querySelector('.pdetail').hidden, r.top >= 0 && r.top <= innerHeight - 80]; })""", [s["sc"][0][0], s["sc"][0][1]])
                check(j == [True, True, True], T(f"tapping {sc6[0]['name']} in the Slate opens his match and his row, on screen"))
                # 11/23: a board can hold two rounds (it did that afternoon: Gameweeks 11 and 13), so a player can sit in two match cards, and the
                # Slate line must open the match it names. Made independent of the day's data: his row is first copied into the page's first
                # match card, so "the first card that holds him" is the wrong one whichever matches are on the board.
                d = await pg.evaluate(r"""(function(){
                  var cards = [...document.querySelectorAll('.card[id]:not(.summary)')].filter(function(c){ return c.querySelector('li.pl'); }), links = [...document.querySelectorAll('.card.summary a[data-open]')];
                  for (var i = 0; i < links.length; i++){ var a = links[i], pid = a.getAttribute('data-open'), tgt = document.getElementById((a.getAttribute('href') || '#').slice(1)), k = cards.indexOf(tgt); if (k < 1) continue;
                    var li = tgt.querySelector('li.pl[data-pid="' + pid + '"]'); if (!li) continue;
                    var other = cards[0], real = !!other.querySelector('li.pl[data-pid="' + pid + '"]');
                    if (!real){ var cl = li.cloneNode(true); cl.setAttribute('data-clone', '1'); other.querySelector('li.pl').parentNode.appendChild(cl); }
                    [tgt, other].forEach(function(c){ c.classList.remove('expanded'); var x = c.querySelector('li.pl[data-pid="' + pid + '"]'); x.querySelector('.pdetail').hidden = true; x.querySelector('.prow').setAttribute('aria-expanded', 'false'); });
                    a.setAttribute('data-test', '1'); return {pid: pid, tgt: tgt.id, other: other.id, real: real};
                  } return null; })()""")
                if d:
                    await pg.evaluate("window.scrollTo(0, 0)"); await pg.click('.card.summary a[data-test="1"]'); await pg.wait_for_timeout(600)
                    j2 = await pg.evaluate("""(function(d){ var c = document.getElementById(d.tgt), o = document.getElementById(d.other), li = c.querySelector('li.pl[data-pid="' + d.pid + '"]'), ol = o.querySelector('li.pl[data-pid="' + d.pid + '"]'), r = li.getBoundingClientRect();
                      var out = [c.classList.contains('expanded'), !li.querySelector('.pdetail').hidden, r.top >= 0 && r.top <= innerHeight - 80, ol.querySelector('.pdetail').hidden, !o.classList.contains('expanded')];
                      [...document.querySelectorAll('li.pl[data-clone]')].forEach(function(x){ x.remove(); }); var a = document.querySelector('a[data-test]'); if (a) a.removeAttribute('data-test'); return out; })""", d)
                    check(j2 == [True, True, True, True, True], T(f"a player who sits in two match cards: his Slate line opens the match it names ({d['tgt']}), not the first card that holds him ({d['other']})"))
            if RS:
                await pg.evaluate("window.scrollTo(0, 0)"); await pg.wait_for_timeout(300)
                r0 = await pg.evaluate("(function(){ var d = document.getElementById('nbrec'), s = d.querySelector('summary').getBoundingClientRect(); return [d.open, s.height, d.getBoundingClientRect().height]; })()")
                await pg.click("#nbrec > summary"); await pg.wait_for_timeout(250)
                r1 = await pg.evaluate("(function(){ var d = document.getElementById('nbrec'), b = d.querySelector('.nbrc-b'); return [d.open, [...d.querySelectorAll('.nbrc-t')].every(function(t){ return t.getBoundingClientRect().right <= b.getBoundingClientRect().right + 1; }), document.documentElement.scrollWidth - innerWidth, d.querySelectorAll('.nbrc-t tbody tr').length]; })()")
                check(not r0[0] and r0[1] >= 44 and r0[2] <= 130 and r1[0] and r1[1] and r1[2] <= 0 and r1[3] >= 1, T(f"the record starts closed in a strip {r0[2]:.0f}px tall; a tap opens it and its tables fit the screen"))
                await pg.click("#nbrec > summary"); await pg.wait_for_timeout(150)
            late = max(K.when(m["ko"]) for m in B["matches"])
            try:
                from zoneinfo import ZoneInfo
                last_day = late.astimezone(ZoneInfo("America/Chicago")).date().isoformat()
            except Exception: last_day = (late - dt.timedelta(hours=6)).date().isoformat()
            ob = await pg.evaluate("[document.getElementById('nbold').hidden, document.querySelector('.grid').getAttribute('data-day')]")
            check(ob == [not (last_day < N.nba_day()), last_day], T(f"the old-board note is {'shown: every match has been played' if last_day < N.nba_day() else 'hidden: the last match is still to come'} ({last_day})"))
            check(not errs and (await pg.evaluate("document.documentElement.scrollWidth - innerWidth")) <= 0, T(f"no script errors, no sideways scroll {errs[:2]}"))
            # 12/1: the owner's phone froze on a soccer board. Every tap rewrote all ~3,900 add buttons (7,871 changes), which Chromium absorbs and
            # Safari does not, so this counts instead of timing: a page of closed rows stays small, and one tap changes a handful of nodes.
            if phone:
                await pg.reload(); await pg.wait_for_timeout(900)
                w = await pg.evaluate("""(function(){ var n = document.querySelectorAll('*').length, per = document.querySelectorAll('.grid > .card').length;
                    window.__m = 0; new MutationObserver(function(r){ window.__m += r.length; }).observe(document.body, {subtree: true, childList: true, attributes: true, characterData: true});
                    var b = document.querySelector('.grid .card .addbs'); if(b) b.click(); return [n, per, !!b]; })()""")
                await pg.wait_for_timeout(300); mu = await pg.evaluate("window.__m")
                check(w[0] <= 1200 * max(1, w[1]) and (not w[2] or mu <= 80), T(f"the page holds {w[0]} elements for {w[1]} cards (closed rows are not in it), and a tap on + changes {mu} nodes, not thousands"))
                await pg.evaluate("try { localStorage.removeItem('bs_xslip'); } catch(e){}")
            if SHOTS:
                await pg.evaluate("window.scrollTo(0, 0)"); await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(SHOTS, f"{KEY}_{theme}_{'phone' if phone else 'desk'}.png"))
            await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
