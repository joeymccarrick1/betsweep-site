"""/nba/ - NBA Matchup Boards, the first page beyond the NFL (owner 11/22 3:27 PM: "Let's start adding nba, college football, and epl.
I want each sport to basically look exactly like everything we've built for NFL."). A PREVIEW: not in the menu, not in the sitemap.

The page ships the board it was drawn from (/nba/board.json, written by sports/nba/publish.py in the feeds-sports job). This test
redoes the page from that file - every score, every out, every player row, his chips, his chances and his last games - so a number on
the page that the board does not carry cannot pass. It also checks the things that make it "look like the NFL boards": the NFL boards'
own stylesheet and markup (scorecards first, two view buttons, a tap to open a player), on a 390x844 phone in light and dark and on a
desktop. And the rule for the small NBA-only publish (reprice.nba_changed / copy_only).

Serves SITE (default ./site).   python3 tests/nba_board.py [shots_dir]
With no /nba/ page in the build (the feed has no board) the test says so and passes: the page is optional, a stale one is not.
"""
import asyncio, json, os, re, sys, tempfile, shutil, threading, http.server, functools
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TREE = os.path.join(HERE, "..")
ROOT = os.environ.get("SITE") or os.path.join(TREE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8882
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
f1 = lambda x: "–" if x is None else f"{x:.1f}"
NUM = re.compile(r"\d+(?:\.\d+)?")
def same(a, b, tol=0.051):
    na, nb = NUM.findall(a or ""), NUM.findall(b or "")
    return NUM.sub("#", a or "") == NUM.sub("#", b or "") and len(na) == len(nb) and all(abs(float(x) - float(y)) <= tol for x, y in zip(na, nb))


def publish_rule():
    """reprice.nba_changed and copy_only, on made-up folders"""
    sys.path.insert(0, TREE)
    import reprice as R
    keep = (R.SITE, R.OUT)
    d = tempfile.mkdtemp()
    try:
        R.SITE, R.OUT = os.path.join(d, "site"), os.path.join(d, "out"); clone = os.path.join(d, "clone")
        for x in (os.path.join(R.SITE, "nba"), os.path.join(R.SITE, "s"), os.path.join(R.SITE, "boards"), R.OUT, os.path.join(clone, "s"), os.path.join(clone, "boards"), os.path.join(clone, ".github")):
            os.makedirs(x)
        open(os.path.join(R.SITE, "nba", "index.html"), "w").write('<link href="/s/site-aaaaaa1111.css"><script src="/s/app-bbbbbb2222.js"></script><link href="/s/tpl-cccccc3333.css">new nba')
        for f in ("site-aaaaaa1111.css", "app-bbbbbb2222.js", "tpl-cccccc3333.css", "site-unrelated99.css"): open(os.path.join(R.SITE, "s", f), "w").write(f)
        open(os.path.join(R.SITE, "boards", "index.html"), "w").write("new boards"); open(os.path.join(clone, "boards", "index.html"), "w").write("live boards")
        open(os.path.join(clone, "s", "tpl-cccccc3333.css"), "w").write("already there"); open(os.path.join(clone, ".github", "x"), "w").write("job")
        check(R.nba_changed(clone) is False, "no NBA board in the build: nothing to publish for it")
        json.dump({"sig": "A"}, open(os.path.join(R.OUT, "nba_sig.json"), "w"))
        check(R.nba_changed(clone) is True, "a board when the live site has none yet: changed")
        os.makedirs(os.path.join(clone, "nba")); json.dump({"sig": "A"}, open(os.path.join(clone, "nba", "sig.json"), "w")); open(os.path.join(clone, "nba", "old.txt"), "w").write("x")
        check(R.nba_changed(clone) is False, "the same board as the live one: not changed")
        json.dump({"sig": "B"}, open(os.path.join(R.OUT, "nba_sig.json"), "w"))
        check(R.nba_changed(clone) is True, "a different board (a new day, an out, a point): changed")
        done = R.copy_only(clone, ["nba", ".github", "missing"])
        got = sorted(os.listdir(os.path.join(clone, "s")))
        check(done == ["nba"] and open(os.path.join(clone, "nba", "index.html")).read().endswith("new nba") and not os.path.exists(os.path.join(clone, "nba", "old.txt")), "the small publish replaces /nba/ and nothing else is named done")
        check(got == ["app-bbbbbb2222.js", "site-aaaaaa1111.css", "tpl-cccccc3333.css"] and open(os.path.join(clone, "s", "tpl-cccccc3333.css")).read() == "already there",
              f"it brings the shared files the page links that the live site lacks, leaves one it has, and no others ({got})")
        check(open(os.path.join(clone, "boards", "index.html")).read() == "live boards" and open(os.path.join(clone, ".github", "x")).read() == "job", "the NFL pages and the jobs folder are not touched")
        # 11/22 10:25 PM: the first small publish with /nba/stocks/ in it deleted the data file a cached copy of that page still named
        # (the full publish has kept one generation since 11/15, but only at the top of a folder). Both go through replace_folder now.
        sk, ck = os.path.join(R.SITE, "nba", "stocks"), os.path.join(clone, "nba", "stocks")
        os.makedirs(sk); os.makedirs(ck)
        open(os.path.join(ck, "index.html"), "w").write('<script src="/nba/stocks/data-aaaaaaaa0001.js"></script>live stocks')
        for f in ("data-aaaaaaaa0001.js", "data-aaaaaaaa0000.js"): open(os.path.join(ck, f), "w").write(f)
        open(os.path.join(sk, "index.html"), "w").write('<script src="/nba/stocks/data-bbbbbbbb0002.js"></script>new stocks'); open(os.path.join(sk, "data-bbbbbbbb0002.js"), "w").write("new data")
        R.copy_only(clone, ["nba"])
        got = sorted(f for f in os.listdir(ck) if f.startswith("data-"))
        check(got == ["data-aaaaaaaa0001.js", "data-bbbbbbbb0002.js"] and open(os.path.join(ck, "index.html")).read().endswith("new stocks") and open(os.path.join(ck, "data-aaaaaaaa0001.js")).read() == "data-aaaaaaaa0001.js",
              f"the small publish keeps the data file the outgoing /nba/stocks/ page named, beside the new one, and drops an older one no page named ({got})")
        R.copy_only(clone, ["nba"])
        got = sorted(f for f in os.listdir(ck) if f.startswith("data-"))
        check(got == ["data-bbbbbbbb0002.js"], f"one run later that file is gone: one generation back, never a pile ({got})")
        a, b = os.path.join(d, "fa"), os.path.join(d, "fb")
        for x in (os.path.join(a, "x"), os.path.join(b, "x"), os.path.join(b, "gone")): os.makedirs(x)
        open(os.path.join(b, "index.html"), "w").write('<script src="/p/data-cccccccc0001.js"></script>old top'); open(os.path.join(b, "data-cccccccc0001.js"), "w").write("top")
        open(os.path.join(b, "x", "index.html"), "w").write('<script src="/p/data-cccccccc0001.js"></script><script src="/p/x/data-dddddddd0001.js"></script>'); open(os.path.join(b, "x", "data-dddddddd0001.js"), "w").write("nested")
        open(os.path.join(b, "gone", "index.html"), "w").write('<script src="/p/gone/data-eeeeeeee0001.js"></script>'); open(os.path.join(b, "gone", "data-eeeeeeee0001.js"), "w").write("gone")
        open(os.path.join(b, "stray.txt"), "w").write("x")
        open(os.path.join(a, "index.html"), "w").write('<script src="/p/data-cccccccc0002.js"></script>new top'); open(os.path.join(a, "data-cccccccc0002.js"), "w").write("top 2"); open(os.path.join(a, "x", "index.html"), "w").write("new nested")
        back = R.replace_folder(a, b)
        check(back == ["data-cccccccc0001.js", os.path.join("x", "data-dddddddd0001.js")] and open(os.path.join(b, "index.html")).read().endswith("new top") and open(os.path.join(b, "data-cccccccc0001.js")).read() == "top"
              and open(os.path.join(b, "x", "data-dddddddd0001.js")).read() == "nested" and os.path.exists(os.path.join(b, "data-cccccccc0002.js")),
              f"replacing a folder (the full publish too): the old pages' data files stay at the top and one folder down ({back})")
        check(not os.path.exists(os.path.join(b, "gone")) and not os.path.exists(os.path.join(b, "stray.txt")), "a page folder the build dropped is gone with its data file, and so is anything else the build did not make")
        c = os.path.join(d, "fc"); back = R.replace_folder(a, c)
        check(back == [] and sorted(os.listdir(c)) == ["data-cccccccc0002.js", "index.html", "x"], "a folder the live site did not have is a plain copy")
    finally:
        R.SITE, R.OUT = keep; shutil.rmtree(d, ignore_errors=True)


def stale_rule():
    """build_nba.usable: which boards are drawn"""
    import datetime as dt
    import build_nba as N
    now = dt.datetime(2026, 11, 23, 2, 30, tzinfo=dt.timezone.utc)      # Sunday 8:30 PM Central
    good = {"format": N.FORMAT, "day": "2026-11-22", "games": [{}], "players": [{}]}
    check(N.nba_day(now) == "2026-11-22" and N.nba_day(dt.datetime(2026, 11, 23, 8, 30, tzinfo=dt.timezone.utc)) == "2026-11-22" and N.nba_day(dt.datetime(2026, 11, 23, 10, 30, tzinfo=dt.timezone.utc)) == "2026-11-23",
          "the NBA day is the Central date four hours ago: 8:30 PM and 2:30 AM are still Sunday's slate, 4:30 AM is Monday's")
    check(N.usable(good, now)[0] and N.usable(dict(good, day="2026-11-24"), now)[0], "a board for today, or for the next day with games, is drawn")
    r = [N.usable(None, now), N.usable(dict(good, format=1), now), N.usable({k: v for k, v in good.items() if k != "format"}, now), N.usable(dict(good, games=[]), now), N.usable(dict(good, day="2026-11-21"), now)]
    check(not any(x[0] for x in r) and all(x[1] for x in r), f"no board, a board in another shape, one with no games, and one for a day already over are not drawn, each with its reason (e.g. {r[4][1][:60]}...)")
    check(N.usable(dict(good, day="2026-11-21"), now, any_day=True)[0], "a board file named by hand is drawn whatever its day (tests and local work)")


def record_states():
    """build_nba.record_block: what the page says about the grading, in each of its three states"""
    import build_nba as N
    from sports.nba import grade as G
    check(N.record_block(None) == "" and N.record_block({}) == "" and N.record_block({"total": "x"}) == "", "with no grading record in reach the page shows no record block")
    empty = {"format": 1, "sport": "nba", "nights": [], "total": G.empty(), "waiting": 3, "missed": {"a": "2026-11-22"}, "graded": {}}
    h = N.record_block(empty)
    check('class="nbrec none"' in h and "Grading has started" in h and "3 games are locked and waiting for their box scores" in h and "<details" not in h and "off by" not in h,
          "a record with nothing graded yet says grading has started and how many games are locked and waiting - and shows no numbers")
    S = G.empty(); S.update(games=2, players=40, dnp=3)
    S["stats"]["pts"] = {"n": 40, "model": 180.0, "base": 204.0, "err": -20.0}; S["stats"]["reb"] = {"n": 40, "model": 80.0, "base": 76.0, "err": 4.0}
    S["stats"]["ast"] = {"n": 40, "model": 60.0, "base": 60.0, "err": 0.0}; S["stats"]["fg3"] = {"n": 38, "model": 34.2, "base": 38.0, "err": 1.0}
    S["min"] = {"n": 40, "abs": 168.0, "err": 8.0}; S["cal"]["pts"] = [[10, 1, 1.2], [0, 0, 0.0], [20, 11, 10.0], [0, 0, 0.0], [10, 9, 8.7]]
    rec = {"format": 1, "sport": "nba", "since": "2026-11-22", "nights": [dict(copy_of(S), day="2026-11-22", ids=["a", "b"])], "total": S, "waiting": 0, "missed": {"m": "2026-11-22"}, "graded": {"a": "2026-11-22", "b": "2026-11-22"}}
    h = N.record_block(rec)
    cells = re.findall(r'<tr data-k="(\w+)"><th>[^<]*</th><td class="(\w*)">([\d.]+)</td><td class="(\w*)">([\d.]+)</td><td class="nbrc-w">([^<]*)</td>', h)
    check(cells == [("pts", "win", "4.5", "", "5.1", "model closer"), ("reb", "", "2.0", "win", "1.9", "season average closer"), ("ast", "", "1.5", "", "1.5", "the same"), ("fg3", "win", "0.9", "", "1.0", "model closer")],
          f"graded games: each stat shows the model's average miss beside the season average's and names the closer one, or says they are the same ({[c[2] + '/' + c[4] for c in cells]})")
    check("2 games · 40 player-games" in h and "points off by 4.5 <i>(season average 5.1)</i>" in h and "Minutes were off by 4.2" in h and "3 players the board projected did not play" in h and "1 game could not be graded" in h,
          "the headline is games, player-games and the points miss; the notes give minutes, the players who did not play and the games that could not be graded")
    cal = re.findall(r'<tr><th>([^<]*)</th><td>(\d+)%</td><td>(\d+)%</td><td class="nbrc-w">(\d+) lines</td></tr>', h)
    check(cal == [("under 20%", "10", "12", "10"), ("40 to 60%", "55", "50", "20"), ("80% and up", "90", "87", "10")], "the chance table has a row for each band that has lines: how often they were reached beside what the board said")
    check("Early days: 2 games are too few" in h and "Sun 11/22" in h and "<details class=\"nbrec\"" in h and " open" not in h.split(">")[0], "a small record says it is too small to judge by, lists the night, and starts closed")
    big = json.loads(json.dumps(rec)); big["total"]["games"] = 30
    check("Early days" not in N.record_block(big), "from 30 games on the 'too few' line is gone")


def copy_of(x): return json.loads(json.dumps(x))


def pair(B, team, opp, k, stat):
    """a team's own row at a position and what the other side allows that position - each [rank, per game, rank over the last ten] - or (None, None)"""
    T = B["teams"]
    o = ((((T.get(team) or {}).get("pos") or {}).get("off") or {}).get(k) or {}).get(stat); d = ((((T.get(opp) or {}).get("pos") or {}).get("def") or {}).get(k) or {}).get(stat)
    return (o, d) if (o and d) else (None, None)


def miss(B, team, k):
    m = ((((B["teams"].get(team) or {}).get("pos") or {}).get("miss") or {}).get(k))
    return m if (m and m.get("names")) else None


def miss_words(team, m):
    n = [str(x) for x in m["names"]]
    return f"{n[0] if len(n) == 1 else ', '.join(n[:-1]) + ' and ' + n[-1]} ({round(100 * m['share'])}% of {team}'s points there) {'is' if len(n) == 1 else 'are'} out tonight"


def expect(B):
    """what the page must show, from the board alone. 11/23 (owner: "all 5 standard positions SG, PG, PF, SF, C"): with ESPN's depth
    charts in the board a row carries one of the five and is ranked among tonight's players at it; a player on no chart shows ESPN's
    G / F / C and no rank; a board without charts is the three groups, as before."""
    five = bool(B.get("positions_at")); FIVE = ("PG", "SG", "SF", "PF", "C")
    spot = lambda p: (p.get("pos") or p["grp"])
    ranks = {}
    for g in (FIVE if five else ("G", "F", "C")):
        for i, p in enumerate(sorted([p for p in B["players"] if (p.get("pos") if five else p["grp"]) == g], key=lambda p: -(p["proj"].get("pts") or 0))): ranks[p["id"]] = i + 1
    games = []
    # 12/2 (owner: "Needs to be that teams position stats ranking vs opponent defensive ranking against that positions stats"): with the
    # position rows in the board, a team's line is its points by position over what the other side allows that position, and every
    # player's row carries that pair for his own position; a board without the rows shows what it did before (G / F / C chips)
    M = B.get("mu") or {}; TT = B["teams"]
    mkey = lambda p: (p.get("pos") if M.get("by") == "pos" else p.get("grp"))
    rk = lambda x: f"{x[0]}/{'' if x[2] is None else x[2]}"
    # ... and where players out tonight scored a fifth or more of a team's points at a position, the team's own rank there wears a dagger
    # and the line under its table names them (the board's teams[x]["pos"]["miss"])
    for g in B["games"]:
        a, h = g["away"], g["home"]; pa, ph = g["proj"].get(a), g["proj"].get(h)
        fav, by = (a, pa - ph) if pa >= ph else (h, ph - pa)
        line = g.get("line") or {}
        cols = {}
        for ab in (a, h):
            t = B["teams"][ab]; ps = sorted([p for p in B["players"] if p["team"] == ab], key=lambda p: -(p["proj"].get("pts") or 0))
            opp = t["opp"]; prs = [(x, *pair(B, ab, opp, x, "pts")) for x in (M.get("order") or [])]; prs = [x for x in prs if x[1]]
            ms = lambda x: miss(B, ab, x)
            tl = ([f"{ab} scores | {opp} allows"] + [f"{x} {rk(o)}{'†' if ms(x) else ''} {rk(d)}" for x, o, d in prs] + (["† " + " · ".join(f"{x}: {miss_words(ab, ms(x))}" for x, _, _ in prs if ms(x))] if any(ms(x) for x, _, _ in prs) else [])) if prs else [f"{x}#{(t['opp_def'].get(x) or {}).get('pts', [None])[0]}" for x in ("G", "F", "C") if (t.get("opp_def") or {}).get(x)]
            def pill(p):
                o, d = pair(B, ab, opp, mkey(p), "pts") if mkey(p) else (None, None)
                return (f"{ab} {mkey(p)} #{o[0]}" + ("†" if miss(B, ab, mkey(p)) else "") + f" vs {opp} #{d[0]}") if o else ""
            cols[ab] = {"def": tl, "out": [o["name"] for o in t.get("out") or []], "back": list(t.get("back") or []),
                        "players": [[p["id"], p["name"], spot(p), f"~{round(p['min'])} min", f1(p["proj"].get("pts")), (f"#{ranks[p['id']]} {spot(p)}" if p["id"] in ranks else ""), (p.get("status") or {}).get("tag") or "", pill(p)] for p in ps]}
        games.append({"key": g["key"], "a": a, "h": h, "score": f"{pa:.1f}–{ph:.1f}", "small": f"total {pa + ph:.1f} · " + ("even" if round(by, 1) == 0 else f"{fav} by {by:.1f}"), "tip": g["tipct"] + " CT",
                      "line": " · ".join(x for x in ((line.get("details") or ""), (f"O/U {line['total']:g}" if isinstance(line.get("total"), (int, float)) else "")) if x), "by": (line.get("by") or "").replace("Draft Kings", "DraftKings"),
                      "state": g.get("state") if g.get("state") in ("in", "post") and g.get("score") else None, "cols": cols, "nout": sum(len(B["teams"][x].get("out") or []) for x in (a, h))})
    return games, ranks


READ = r"""(function(){
  var tx = function(e){ return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return [...document.querySelectorAll('.grid > .card[id]:not(.summary)')].map(function(c){
    var cols = {}; c.querySelectorAll('ul.col').forEach(function(u){
      var mg = u.querySelector('.dsum .nbmg'), cell = function(td){ return tx(td.querySelector('.rkc')) + '/' + tx(td.querySelector('small')) + (td.querySelector('.rkc.nbx') ? '†' : ''); }, mn = u.querySelector('.dsum .nbmn');
      var line = mg ? (function(){ var hs = [...mg.querySelectorAll('thead th')].slice(1).map(tx), rs = [...mg.querySelectorAll('tbody tr')], lab = rs.map(function(r){ var th = r.querySelector('th'); return tx(th).replace(tx(th.querySelector('small')), '').trim(); });
          return [lab.join(' | ')].concat(hs.map(function(h, i){ return h + ' ' + cell(rs[0].querySelectorAll('td')[i]) + ' ' + cell(rs[1].querySelectorAll('td')[i]); })).concat(mn ? [tx(mn)] : []); })()
        : [...u.querySelectorAll('.dsum .dm')].map(function(d){ return tx(d.querySelector('.dl')) + tx(d.querySelector('b')); });
      cols[u.getAttribute('data-team')] = {def: line,
        out: [...u.querySelectorAll('.inj:not(.nbback) em')].map(function(e){ return tx(e).replace(tx(e.querySelector('small')), '').trim(); }),
        back: [...u.querySelectorAll('.inj.nbback em')].map(function(e){ return tx(e).replace(tx(e.querySelector('small')), '').trim(); }),
        players: [...u.querySelectorAll('li.pl')].map(function(li){ var nm = li.querySelector('.nm'), tag = nm.querySelector('.nbtag'), v = li.querySelector('.ppr .v');
          return [li.getAttribute('data-pid'), tx(nm).replace(tag ? tx(tag) : '', '').trim(), tx(li.querySelector('.pos')), tx(li.querySelector('.role')), v.childNodes[1].textContent.trim(), tx(li.querySelector('.rk')), tag ? tx(tag) : '',
            [...li.querySelectorAll('.prow .nbmu .mu i')].map(function(i){ return tx(i) + (i.classList.contains('nbx') ? '†' : ''); }).join(' vs ')]; })};
    });
    var mk = c.querySelector('.ginfo .mkt'), by = mk && mk.querySelector('small'), st = c.querySelector('.nbstate');
    return {key: c.id, a: tx(c.querySelector('.tm.a b')), h: tx(c.querySelector('.tm.b b')), score: [...c.querySelectorAll('.score .pt')].map(tx).join('–'), small: tx(c.querySelector('.score small')), tip: tx(c.querySelector('.ginfo .gk')),
      line: mk ? tx(mk).replace(by ? tx(by) : '', '').trim() : '', by: by ? tx(by) : '', state: st ? (st.classList.contains('s-post') ? 'post' : 'in') : null, cols: cols,
      nout: parseInt(tx(c.querySelector('.vbtn[data-view="out"] small')) || '0', 10), ko: c.getAttribute('data-ko')};
  });
})()"""


def positions():
    """sports/nba/positions.py: one of the five from ESPN's depth charts, or nothing - never a guess"""
    from sports.nba import positions as PS
    D = {"teams": {"AAA": {"PG": ["1", "2", "9"], "SG": ["3", "4", "8"], "SF": ["5", "4", "8"], "PF": ["6", "5", "7"], "C": ["7", "6"]}, "BBB": {"PG": ["20"], "SG": ["21"], "SF": ["22", "30"], "PF": ["23"], "C": ["24"]}}}
    s = lambda pid, grp=None, team="AAA", d=D: PS.slot(d, team, pid, grp)
    check([s("1"), s("3"), s("5", "F"), s("7", "C"), s("9")] == ["PG", "SG", "SF", "C", "PG"] and s("2", "G") == "PG" and s("6", "F") == "PF",
          "a player takes the position where he stands highest on his team's chart: a starter his own, a reserve listed at two the one he is higher at")
    check(s("4", "G") == "SG" and s("4", "F") == "SF" and s("4") == "SG" and s("8", "F") == "SF" and s("8", "G") == "SG" and s("7", "F") == "C" and s("5", "G") == "SF",
          "level at two positions, he goes to the one that fits ESPN's own guard / forward / center for him (a forward level at SG and SF is an SF), else the earlier of PG SG SF PF C; a clear first choice is never moved to fit")
    check(s("30", "F") == "SF" and s("30", "F", team="BBB") == "SF" and s("99", "G") is None and PS.slot(None, "AAA", "1", "G") is None and PS.slot({"teams": {}}, "AAA", "1") is None and PS.slot({"mirrored": "x"}, "AAA", "1") is None,
          "a player his own team's chart does not list (a trade the charts have not caught up with) is read off the chart that has him; on no chart, or with no charts, he has no position")
    check(PS.shown({"pos": "PF", "grp": "F"}) == "PF" and PS.shown({"pos": None, "grp": "G"}) == "G" and PS.shown({"grp": "C"}) == "C" and set(PS.NAMES) == set(PS.SLOTS) == set(PS.PLURAL) and PS.SLOTS == ("PG", "SG", "SF", "PF", "C"),
          "a row shows the five-position when the board has one for him and ESPN's G, F or C when it does not")


async def main():
    publish_rule(); stale_rule(); record_states(); positions()
    page_path = os.path.join(ROOT, "nba", "index.html")
    if not os.path.exists(page_path):
        check(not os.path.exists(os.path.join(ROOT, "nba", "board.json")), "this build has no NBA board, so it has no /nba/ page and no leftover board file (the page is optional; a stale one is not allowed)")
        print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
    src = open(page_path, encoding="utf-8").read()
    B = json.load(open(os.path.join(ROOT, "nba", "board.json")))
    want, ranks = expect(B)
    five = bool(B.get("positions_at")); withp = [p for p in B["players"] if p.get("pos")]
    MU = B.get("mu") or {}; grid = bool(MU.get("order")) and any(t.get("pos") for t in B["teams"].values()); grid5 = grid and MU.get("by") == "pos"
    if five:
        check(all(p["pos"] in ("PG", "SG", "SF", "PF", "C") for p in withp) and len(withp) >= 0.9 * len(B["players"]) and all(p["id"] in ranks for p in withp) and not any(p["id"] in ranks for p in B["players"] if not p.get("pos"))
              and "<dt>Position</dt>" in src and "from ESPN's depth charts" in src and "ESPN's depth charts as of" in src and "his place among tonight's players at his position" in src
              and (("The matchup ranks are counted by these five positions" in src and "still adjusted for what the opponent allows to guards, forwards and centers" in src) if grid5
                   else "What an opponent allows is still counted for guards, forwards and centers" in src),
              f"the five positions: {len(withp)} of {len(B['players'])} players carry PG, SG, SF, PF or C from ESPN's depth charts and are ranked among tonight's players at it "
              f"({', '.join(f'{k} {sum(1 for p in withp if p['pos'] == k)}' for k in ('PG', 'SG', 'SF', 'PF', 'C'))}); "
              + (f"{len(B['players']) - len(withp)} on no chart keep ESPN's G / F / C and have no rank; " if len(withp) < len(B["players"]) else "") + "the key and the stamp say where the positions come from, and that "
              + ("the matchup ranks are by the five positions while the projection itself is still adjusted by guard, forward and center" if grid5 else "what an opponent allows is still by group"))
    else:
        check(not withp and "<dt>Position</dt>" not in src and "depth charts" not in src and "his place among tonight's guards, forwards or centers" in src,
              "this board has no depth-chart positions: rows show guard, forward or center and the page claims nothing more")
    import build_nba as N, datetime as dt
    check(B.get("format") == N.FORMAT, f"the board is in the shape the page reads (format {B.get('format')})")
    # ---- 12/2 (owner: "NBA also needs to be fixed with matchups. Needs to be that teams position stats ranking vs opponent defensive
    # ranking against that positions stats"; "Can we do matchup by stat for the other sports like we do with NFL")
    tonight = sorted({x for g in B["games"] for x in (g["away"], g["home"])})
    if grid:
        n = MU.get("n"); rows = [(ab, side, k, st, v) for ab in tonight for side in ("off", "def") for k in MU["order"] for st, v in ((B["teams"][ab].get("pos") or {}).get(side, {}).get(k) or {}).items()]
        full = all(set(((B["teams"][ab].get("pos") or {}).get(side) or {}).get(k) or {}) >= {"pts", "reb", "ast", "fg3"} for ab in tonight for side in ("off", "def") for k in MU["order"])
        check(full and n and all(1 <= v[0] <= n and v[1] >= 0 and (v[2] is None or 1 <= v[2] <= n) for *_, v in rows) and MU.get("last") and MU["order"] == (list(N.PS.SLOTS) if MU.get("by") == "pos" else ["G", "F", "C"]),
              f"the board carries the matchup for all {len(tonight)} teams playing: at each of {', '.join(MU['order'])}, what the team's own players produce a game and what it allows the position, in points, rebounds, assists and threes - "
              f"each a number, its rank of {n} and its rank over the last {MU.get('last')} games ({len(rows)} rows)")
        # a rank is a place in an order: the team that scores the most at a position this season is ranked above one that scores less
        bad = [(k, st, side) for side in ("off", "def") for k in MU["order"] for st in ("pts", "reb", "ast", "fg3")
               for x in [sorted((v[1], -v[0]) for ab, sd, kk, s2, v in rows if sd == side and kk == k and s2 == st)] if any(a[0] < b[0] and a[1] > b[1] for a, b in zip(x, x[1:]))]
        check(not bad, "in every one of them the ranks run with the numbers: more a game is never ranked below less" + (f" (off: {bad[:3]})" if bad else ""))
        outs_ = {ab: {o["name"] for o in B["teams"][ab].get("out") or []} for ab in tonight}
        mrows = [(ab, k, m) for ab in tonight for k, m in (((B["teams"][ab].get("pos") or {}).get("miss")) or {}).items()]
        check(all(k in MU["order"] and 0.2 <= m["share"] <= 1 and 1 <= len(m["names"]) <= 3 and set(m["names"]) <= outs_[ab] for ab, k, m in mrows),
              f"where the board says a position's numbers rest on players out tonight ({len(mrows)} team-positions"
              + (f", e.g. {mrows[0][0]} {mrows[0][1]}: {', '.join(mrows[0][2]['names'])}, {round(100 * mrows[0][2]['share'])}%" if mrows else "") + "), each is a fifth or more of the team's points there and every player named is on that team's out list")
        check(("a <b>†</b> marks a rank where players out tonight scored a fifth or more of those points" in src) and (src.count('class="nbmn"') == sum(1 for ab in tonight if (B["teams"][ab].get("pos") or {}).get("miss"))),
              f"the key says what the dagger means, and {src.count('class=' + chr(34) + 'nbmn' + chr(34))} team lines carry the sentence that names who is out - one for each team the board marks")
        check('<dt>Points by position</dt>' in src and "it can rest on a player who is out tonight" in src and "his team's rank in that stat at his position against the opponent's rank in what it allows that position" in src.replace("&#x27;", "'"),
              "the key explains the points-by-position line, the pair on each chip, and that a season rank can rest on a player who is out tonight")
    else:
        check('<table class="nbmg"' not in src and '<details class="mbsg"' not in src and 'class="nbmu"' not in src and '<dt>Points by position</dt>' not in src,
              "this board has no position rows: the page shows no points-by-position line, no matchup on a row and no Matchup by stat fold, and its key does not describe them")
    # a board from before 12/2 (or a night the rows could not be made) still makes the page it made before
    B0 = copy_of(B); B0.pop("mu", None)
    for t in B0["teams"].values(): t.pop("pos", None)
    h0 = N.page(B0); b0 = re.sub(r"<style.*?</style>|<script.*?</script>", "", h0, flags=re.S)
    check('nbmg' not in b0 and 'mbsg' not in b0 and 'nbmu' not in b0 and 'Points by position' not in b0 and b0.count('class="dm"') >= 2 * len(B["games"]) and 'class="nbg"' in b0
          and ("What an opponent allows is still counted for guards, forwards and centers" in b0 or not five),
          "taken off the board, the position rows leave the page as it was before them: each team's line is what the opponent allows to guards, forwards and centers, the chips say the same, and nothing is left half-drawn")
    check(B.get("sport") == "nba" and len(B["games"]) >= 1 and len(B["players"]) >= 10 * len(B["games"]) and B.get("data_through") and B.get("day"), f"the page ships its board: {B.get('day_label')}, {len(B['games'])} games, {len(B['players'])} players, games through {B.get('data_through')}")
    check(all(p["team"] in B["teams"] and p["game"] in {g["id"] for g in B["games"]} and p["min"] >= 12 and all(p["proj"].get(k) is not None for k in ("pts", "reb", "ast", "fg3")) for p in B["players"]), "every player on the board has a team, a game, 12+ minutes and all four projections")
    outs = {(ab, o["name"]) for ab, t in B["teams"].items() for o in t.get("out") or []}
    check(not any((p["team"], p["name"]) in outs for p in B["players"]) and all(o.get("tag") in ("Out", "Doubtful") for t in B["teams"].values() for o in t.get("out") or []), "nobody listed out or doubtful has a projection")
    # ---- a preview: reachable by its address only
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "sitemap.xml")) else ""
    linkers = []
    for rel in ("index.html", "boards/index.html", "build/index.html", "stocks/index.html", "social/index.html"):
        fp = os.path.join(ROOT, rel)
        if os.path.exists(fp) and re.search(r'href="/nba/?"', open(fp, encoding="utf-8", errors="ignore").read()): linkers.append(rel)
    check("/nba/" not in sm and not linkers, f"it is a preview: not in the sitemap, and no other page or menu links to it ({linkers})")
    check("NBA preview" in src and "Model numbers only" in src and "FanDuel prices are not connected yet" in src and "Nothing here is a pick" in src and "being graded" not in src,
          "the page says it is a preview: model numbers only, no FanDuel prices yet, nothing is a pick - and it does not claim a nightly grading that is not built yet")
    # ---- the grading record: the page says only what the record beside it supports
    rp = os.path.join(ROOT, "nba", "record.json"); R = json.load(open(rp)) if os.path.exists(rp) else None
    from sports.nba import grade as G
    RS = G.summary(R) if R else None
    if R is None:
        check('id="nbrec"' not in src and "have to be graded against results first" in src, "no grading record ships with the page: no record block, and the note says the projections have to be graded first")
    elif RS is None:
        check('<p class="nbrec none" id="nbrec">' in src and "locked at tip and graded against the box score first" in src and "<details class=\"nbrec\"" not in src,
              f"the record ships with nothing graded yet ({R.get('waiting')} waiting): the page says grading has started and shows no numbers")
    else:
        blk = src[src.find('<details class="nbrec"'):]; blk = blk[:blk.find("</details>")]
        cells = re.findall(r'<tr data-k="(\w+)"><th>[^<]*</th><td class="\w*">([\d.]+)</td><td class="\w*">([\d.]+)</td>', blk)
        wantr = [(k, f"{RS['stats'][k]['model']:.1f}", f"{RS['stats'][k]['base']:.1f}") for k in G.STATS if k in RS["stats"]]
        check(cells == wantr and f"{RS['games']} game{'s' if RS['games'] != 1 else ''} · {RS['players']} player-games" in blk and "locked at tip and graded against the box score first" in src,
              f"the record block is the record file's: {RS['games']} games, {RS['players']} player-games, " + ", ".join(f"{k} {m} vs {b}" for k, m, b in wantr))
        tot = G.empty()
        for n_ in R["nights"]: G.add(tot, n_)
        check(G.rounded(tot) == R["total"] and len(re.findall(r"<li><b>", blk)) == min(5, len(R["nights"])) and (("Early days" in blk) == (RS["games"] < 30)),
              "the record's totals are the sum of its nights, the last nights are listed, and a record under 30 games says it is too small to judge by")
    body = re.sub(r"<style.*?</style>|<script.*?</script>", "", src, flags=re.S)
    cards_html = body[body.find('<div class="grid">'):]
    check(not re.search(r"\b(best bet|best parlay|lock|edge|value|\+EV)\b", re.sub(r"<[^>]+>", " ", cards_html[:cards_html.find('class="nbstamp"')]), re.I) and "sportsbook.fanduel.com" not in cards_html,
          "no card calls anything a best bet, an edge or value, and none links to a sportsbook")
    tpl = re.search(r"<style[^>]*>(.*?)</style>", open(os.path.join(TREE, "template.html"), encoding="utf-8").read(), re.S).group(1)
    shared = re.findall(r'/s/(tpl-[0-9a-f]+\.css)', src)
    check(bool(shared) and os.path.exists(os.path.join(ROOT, "s", shared[0])) and ".card{" in open(os.path.join(ROOT, "s", shared[0]), encoding="utf-8").read() or tpl[:400] in src, "it wears the NFL boards' own stylesheet")

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for theme, vw, vh, phone in (("light", 390, 844, True), ("dark", 390, 844, True), ("dark", 1280, 900, False)):
            T = lambda s: f"[{theme} {'phone' if phone else 'desktop'}] {s}"
            ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone)
            await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
            await ctx.route("**/*supabase*/**", lambda r: r.abort()); await ctx.route("**/site.api.espn.com/**", lambda r: r.abort())
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(f"http://127.0.0.1:{PORT}/nba/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1200)
            # 11/23 (owner: "On the nba backgrounds can we have courtlines and basketball themed backgrounds"): the card heads wear the court tile
            bgi = await pg.evaluate("getComputedStyle(document.querySelector('.card .hd')).backgroundImage")
            check("M34%20120V82h32v38" in bgi and ("20%2C26%2C36" if theme == "light" else "239%2C233%2C218") in bgi and "M24%2018l10%2010" not in bgi,
                  T("the card heads wear the court-line texture (lane, arc, hoop, ball) in this theme's ink, not the NFL's Xs and Os"))
            got = await pg.evaluate(READ)
            if theme == "light":   # the content is the same in every theme: read it once
                check([g["key"] for g in got] == [g["key"] for g in want], f"one card a game, in the board's order ({', '.join(g['key'] for g in got)})")
                bad = [(g["key"], k, g[k], w[k]) for g, w in zip(got, want) for k in ("a", "h", "tip", "line", "by", "state", "nout") if g[k] != w[k]] + [(g["key"], k, g[k], w[k]) for g, w in zip(got, want) for k in ("score", "small") if not same(g[k], w[k])]
                check(not bad, f"each card's teams, model score, total and margin, tip time, posted line with the book named, state and count of outs are the board's" + (f" (off: {bad[:2]})" if bad else f" (e.g. {got[0]['a']} {got[0]['score']} {got[0]['h']}, {got[0]['small']}; {got[0]['line']} {got[0]['by']})"))
                badc = [(g["key"], ab, k) for g, w in zip(got, want) for ab in w["cols"] for k in ("def", "out", "back") if (g["cols"].get(ab) or {}).get(k) != w["cols"][ab][k]]
                mg = bool(B.get("mu")) and all(w["cols"][ab]["def"][:1] == [f"{ab} scores | {B['teams'][ab]['opp']} allows"] for w in want for ab in w["cols"])
                check(not badc, ("each team's column: its points by position - the team's own rank at each of " + ", ".join(B["mu"]["order"]) + f" over the rank of what the other side allows it, each with its last-{B['mu']['last']}-games rank"
                                 if mg else "each team's column: what the opponent allows to guards, forwards and centers (a board without the position rows)")
                      + ", who is out tonight and who is back, as the board has them" + (f" (off: {badc[:3]})" if badc else f" (e.g. {want[0]['cols'][want[0]['a']]['def'][:3]})"))
                badp = []
                for g, w in zip(got, want):
                    for ab in w["cols"]:
                        gp, wp = (g["cols"].get(ab) or {}).get("players") or [], w["cols"][ab]["players"]
                        if len(gp) != len(wp): badp.append((g["key"], ab, len(gp), len(wp))); continue
                        badp += [(g["key"], x, y) for x, y in zip(gp, wp) if x[:4] != y[:4] or not same(x[4], y[4]) or x[5:] != y[5:]]
                n = sum(len(c["players"]) for w in want for c in w["cols"].values())
                npill = sum(1 for w in want for c in w["cols"].values() for x in c["players"] if x[7])
                check(not badp and n == len(B["players"]), f"all {n} players are on the page once, highest projected points first in each team, each with his position, minutes, points, tonight's rank at his position, his injury tag"
                      + (f" and the points matchup at his position on {npill} rows (e.g. {next(x[7] for w in want for c in w['cols'].values() for x in c['players'] if x[7])})" if npill else " (this board has no position rows, so no matchup on the row)") + (f" (off: {badp[:2]})" if badp else ""))
            # ---- scorecards first; a tap opens a game
            st = await pg.evaluate("""(function(){ var cs = [...document.querySelectorAll('.grid > .card[id]:not(.summary)')], c = cs[0], vb = [...c.querySelectorAll('.vbtn')];
              return {compact: document.body.classList.contains('compact'), shown: cs.filter(function(x){ return x.querySelector('.cols').getClientRects().length; }).length, vb: vb.map(function(x){ var r = x.getBoundingClientRect(); return [x.textContent.replace(/\\s+/g, ' ').trim(), r.height, r.top, r.width]; }),
                over: document.documentElement.scrollWidth - innerWidth, h: document.documentElement.scrollHeight / innerHeight, first: cs[0].getBoundingClientRect().top, pg: [...document.querySelectorAll('.nbsw.nbpg a')].map(function(a){ return [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')]; }), bar: (function(){ var b = document.querySelector('.nbbar'), pgs = b.querySelector('.nbpg'), sp = b.querySelector('.nbsw:not(.nbpg)'), top = function(c){ return Math.round(c.getBoundingClientRect().top); },
                  ks = [...b.children].filter(function(c){ return c !== pgs; }).map(top); return [Math.max.apply(null, ks) - Math.min.apply(null, ks), b.getBoundingClientRect().height, pgs ? top(pgs) - Math.round(sp.getBoundingClientRect().bottom) : null,
                  pgs ? pgs.getBoundingClientRect().right <= innerWidth : true]; })(),
                sw: [...document.querySelectorAll('.nbsw:not(.nbpg):not(.nblg) a')].map(function(a){ return [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')]; }), lg: document.querySelectorAll('.nblg').length,
                font: getComputedStyle(c.querySelector('.tm b')).fontFamily, sum: document.querySelector('.card.summary .sumgrid').getClientRects().length}; })()""")
            multi = len(want) > 1
            check(st["compact"] == multi and st["shown"] == (0 if multi else 1) and st["over"] <= 0, T(f"scorecards first, as on the NFL boards: {len(want)} games, none opened, no sideways scroll, page {st['h']:.1f} screens long"))
            check(len(st["vb"]) == 2 and st["vb"][0][0] == "Projections" and st["vb"][1][0].startswith("Who's out") and min(v[1] for v in st["vb"]) >= 38 and abs(st["vb"][0][2] - st["vb"][1][2]) < 2 and abs(st["vb"][0][3] - st["vb"][1][3]) < 3,
                  T(f"each card has two equal buttons, Projections and Who's out ({st['vb'][0][1]:.0f}px tall)"))
            import switch_want                                # 11/23: one switch for every sport page - NFL, CFB, NBA, Soccer - linking only to pages in this build
            others = [k for k in ("cfb",) + switch_want.LEAGUE_KEYS if os.path.exists(os.path.join(ROOT, k, "index.html"))]
            check(st["sw"] == switch_want.sports(ROOT, "nba") and st["lg"] == 0,
                  T(f"a sport switch sits above the cards: {' | '.join(x[0] for x in st['sw'])} - NBA marked as this page, a link only to the other sports that have a page in this build ({', '.join(others) or 'none'}), "
                    "Soccer going to the first league that has one, and no league row on a page that is not soccer"))
            has_sk = os.path.exists(os.path.join(ROOT, "nba", "stocks", "index.html"))
            # 11/23: with four sports the row fills a phone's width (the key had dropped to a line of its own), so on a phone the NBA's own
            # pages take a second row - as the leagues do on a soccer page - and the sports and the key share the first
            under = phone and has_sk
            check(st["pg"] == ([["Boards", "/nba/", "page"], ["Stocks", "/nba/stocks/", None]] if has_sk else []) and st["bar"][0] <= 6 and st["bar"][1] <= (104 if under else 60) and st["bar"][3]
                  and (not has_sk or ((0 <= st["bar"][2] <= 20) if phone else st["bar"][2] < 0)),
                  T(("the sports and the key share one row" + (", and under it the NBA's own pages, Boards (this one) and Stocks" if under else "; beside them the NBA's own pages, Boards (this one) and Stocks, all in that row") if has_sk
                     else "no second NBA page in this build, so no page switch; the sports and the key share one row") + f" ({st['bar'][1]:.0f}px)"))
            k0 = want[0]["key"]; w0 = want[0]
            await pg.click(f'#{k0} .vbtn[data-view="proj"]'); await pg.wait_for_timeout(350)
            o = await pg.evaluate("""(function(k){ var c = document.getElementById(k), r = c.querySelectorAll('li.pl'), f = r[0], b = f.querySelector('.prow').getBoundingClientRect();
              var bars = [...r].map(function(x){ var v = x.querySelector('.ppr .v'), num = [...v.childNodes].filter(function(n){ return n.nodeType === 3; }).map(function(n){ return n.textContent; }).join('');
                return [parseFloat(getComputedStyle(x.querySelector('.ppr i')).getPropertyValue('--w')), parseFloat(num)]; }).filter(function(x){ return !isNaN(x[0]) && !isNaN(x[1]); });
              var wmax = Math.max.apply(null, bars.map(function(x){ return x[0]; })), pmax = Math.max.apply(null, bars.map(function(x){ return x[1]; }));
              return {exp: c.classList.contains('expanded'), view: c.getAttribute('data-view'), rows: [...r].filter(function(x){ return x.getClientRects().length; }).length, rowh: b.height, top: c.getBoundingClientRect().top, w: wmax, nbars: bars.length,
                prop: bars.every(function(x){ return Math.abs(x[0] - 100 * x[1] / pmax) < 1.0; }), det: f.querySelector('.pdetail').hidden,
                pressed: getComputedStyle(c.querySelector('.vbtn[data-view="proj"]')).backgroundColor !== getComputedStyle(c.querySelector('.vbtn[data-view="out"]')).backgroundColor, over: document.documentElement.scrollWidth - innerWidth}; })""", k0)
            nrows = sum(len(c["players"]) for c in w0["cols"].values())
            check(o["exp"] and o["view"] == "proj" and o["rows"] == nrows and o["det"] and o["pressed"] and o["over"] <= 0 and 40 <= o["top"] <= 260, T(f"Projections opens the game: {nrows} player rows, the button shown pressed, the card at the top of the screen"))
            # 11/23 morning: this read only the FIRST row's bar, which is the game's top scorer only when he plays for the side listed first
            # (true on 11/22, not for UTAH-LAL on 11/23). The page was right; the check now finds the top scorer wherever he is.
            check(o["rowh"] >= 44 and abs(o["w"] - 100) < 0.2 and o["prop"] and o["nbars"] >= 10,
                  T(f"a player's row is {o['rowh']:.0f}px tall to tap; the game's top scorer - on either side - has the full bar, and all {o['nbars']} bars are in proportion to the points shown"))
            # ---- 12/2: Matchup by stat, the NFL card's fold: every position, every stat, each team's own rank beside the other defense's
            hasg = grid and all(B["teams"][x].get("pos") for x in (w0["a"], w0["h"]))
            f0 = await pg.evaluate("""(function(k){ var c = document.getElementById(k), d = [...c.children].filter(function(x){ return x.matches('details.mbsg'); })[0]; if(!d) return null;
              var sm = d.querySelector('summary').getBoundingClientRect();
              return {open: d.open, tables: d.querySelectorAll('table').length, tpl: d.querySelectorAll('template').length, sh: sm.height, shown: d.getClientRects().length, above: !!(d.compareDocumentPosition(c.querySelector('.cols')) & 4),
                n: document.querySelectorAll('.card > details.mbsg').length, text: d.querySelector('summary').textContent.replace(/\\s+/g, ' ').trim()}; })""", k0)
            if not hasg:
                check(f0 is None, T("this board has no position rows for this game: its card has no Matchup by stat fold"))
            else:
                ng = sum(1 for g_ in B["games"] if all(B["teams"][x].get("pos") for x in (g_["away"], g_["home"])))
                check(bool(f0) and not f0["open"] and f0["tables"] == 0 and f0["tpl"] == 1 and f0["shown"] and f0["above"] and f0["sh"] >= (36 if phone else 30) and f0["n"] == ng and f0["text"].startswith("Matchup by stat") and f"last {MU['last']} games" in f0["text"],
                      T(f"each of the {ng} games has a Matchup by stat fold above its two teams, closed, {f0['sh'] if f0 else 0:.0f}px tall to tap - and its table is not part of the page until it is opened"))
                await pg.click(f'#{k0} > details.mbsg > summary'); await pg.wait_for_timeout(300)
                f1_ = await pg.evaluate("""(function(k){ var c = document.getElementById(k), d = [...c.children].filter(function(x){ return x.matches('details.mbsg'); })[0], t = d.querySelector('table'), tx = function(e){ return e ? e.textContent.replace(/\\s+/g, ' ').trim() : ''; };
                  if(!t) return {open: d.open, rows: [], heads: []};
                  var w = d.querySelector('.mbtbl');
                  return {open: d.open, tpl: d.querySelectorAll('template').length, heads: [...t.querySelectorAll('thead th')].map(tx),
                    rows: [...t.querySelectorAll('tbody tr')].map(function(r){ return r.classList.contains('pg') ? ['#', tx(r)] : [tx(r.querySelector('th'))].concat([...r.querySelectorAll('td')].map(function(td){ return tx(td.querySelector('.rkc')) + '/' + tx(td.querySelector('small')) + (td.querySelector('.rkc.nbx') ? '†' : ''); })); }),
                    over: document.documentElement.scrollWidth - innerWidth, wide: w.scrollWidth - w.clientWidth, small: Math.min.apply(null, [...t.querySelectorAll('.rkc')].map(function(e){ return parseFloat(getComputedStyle(e).fontSize); }))}; })""", k0)
                rk = lambda x, m=None: (f"{x[0]}/{'' if x[2] is None else x[2]}" + ("†" if m else "")) if x else "/"
                wrows = []
                for x in MU["order"]:
                    body = []
                    for st, word in (("pts", "points"), ("reb", "rebounds"), ("ast", "assists"), ("fg3", "threes")):
                        ao, hd = pair(B, w0["a"], w0["h"], x, st); ho, ad = pair(B, w0["h"], w0["a"], x, st)
                        if ao or ho: body.append([word, rk(ao, miss(B, w0["a"], x)), rk(hd), rk(ho, miss(B, w0["h"], x)), rk(ad)])
                    note = " · ".join(f"† {t_}: {miss_words(t_, miss(B, t_, x))}" for t_ in (w0["a"], w0["h"]) if miss(B, t_, x))
                    if body: wrows += [["#", ((N.PS.PLURAL if MU.get("by") == "pos" else N.GRPS).get(x, x)).capitalize() + (" " + note if note else "")]] + body
                check(f1_["open"] and f1_.get("tpl") == 0 and f1_["heads"] == ["", f"{w0['a']} off", f"{w0['h']} def", f"{w0['h']} off", f"{w0['a']} def"] and f1_["rows"] == wrows and len(wrows) >= 4 * len(MU["order"]),
                      T(f"opened, it is the board's: {len(MU['order'])} positions by 4 stats, {w0['a']}'s rank beside what {w0['h']} allows and {w0['h']}'s beside what {w0['a']} allows, each with its last-{MU['last']}-games rank under it "
                        f"(e.g. {wrows[0][1]} {wrows[1][0]}: {' '.join(wrows[1][1:])})") + ("" if f1_["rows"] == wrows else f" (page {f1_['rows'][:3]}, board {wrows[:3]})"))
                check(f1_.get("over", 1) <= 0 and f1_.get("wide", 9) <= 1 and f1_.get("small", 0) >= 10.5, T(f"the table fits the screen with nothing to scroll sideways, its ranks {f1_.get('small', 0):g}px"))
                if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"nba_{theme}_{'phone' if phone else 'desk'}_fold.png"))
                await pg.click(f'#{k0} > details.mbsg > summary'); await pg.wait_for_timeout(200)
                # the team's own line, on the screen: five ranks over five, readable and inside the card
                ln = await pg.evaluate("""(function(k){ var c = document.getElementById(k), t = c.querySelector('.dsum .nbmg'), r = t.getBoundingClientRect(), cr = c.getBoundingClientRect(), ks = [...t.querySelectorAll('.rkc')];
                  var bg = ks.map(function(e){ return getComputedStyle(e).backgroundColor; });
                  return {n: ks.length, in: r.left >= cr.left - 1 && r.right <= cr.right + 1, h: r.height, fs: Math.min.apply(null, ks.map(function(e){ return parseFloat(getComputedStyle(e).fontSize); })), cols: new Set(bg).size, clear: bg.every(function(x){ return x !== 'rgba(0, 0, 0, 0)'; }),
                    w: Math.min.apply(null, ks.map(function(e){ return e.getBoundingClientRect().width; })), badge: c.querySelector('.dsum .badge').getBoundingClientRect().width}; })""", k0)
                check(ln["n"] == 2 * len(MU["order"]) and ln["in"] and ln["fs"] >= 11 and ln["w"] >= 24 and ln["clear"] and ln["badge"] <= 44 and ln["h"] <= 130,
                      T(f"the team's line is a small table inside the card - {ln['n']} ranks at {ln['fs']:g}px, each on its rank's color, {ln['h']:.0f}px tall, the team's badge its usual size"))
            # ---- a player opened: chips, chances, last games - all from the board
            tm = w0["a"]; pid = w0["cols"][tm]["players"][0][0]; P = next(p for p in B["players"] if p["id"] == pid); od = B["teams"][tm]["opp_def"].get(P["grp"], {})
            await pg.click(f'#{k0} li.pl[data-pid="{pid}"] .prow'); await pg.wait_for_timeout(250)
            d = await pg.evaluate(r"""(function(pid){ var li = document.querySelector('li.pl[data-pid="' + pid + '"]'), dd = li.querySelector('.pdetail'), tx = function(e){ return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
              return {hidden: dd.hidden, exp: li.querySelector('.prow').getAttribute('aria-expanded'), chips: [...dd.querySelectorAll('.sl .sc')].map(function(c){ return [tx(c.querySelector('small')), tx(c.querySelector('b')), [...c.querySelectorAll('.mu i')].map(function(i){ return tx(i) + (i.classList.contains('nbx') ? '†' : ''); }).join(' vs '), tx(c.querySelector('.fd')), c.getAttribute('title') || '']; }),
                lad: [...dd.querySelectorAll('.nblad li')].map(function(l){ return [tx(l.querySelector('span')), [...l.querySelectorAll('em')].map(function(e){ var k = e.cloneNode(true); [...k.querySelectorAll('button')].forEach(function(b){ b.remove(); }); return tx(k); })]; }), rec: [...dd.querySelectorAll('.nbl5 tbody tr')].map(function(r){ return [...r.children].map(tx); }),
                flags: [...dd.querySelectorAll('.flags .fg')].map(tx), over: document.documentElement.scrollWidth - innerWidth, wide: dd.scrollWidth - dd.clientWidth}; })""", pid)
            labs = [("pts", "points", "Points"), ("reb", "rebounds", "Rebounds"), ("ast", "assists", "Assists"), ("fg3", "threes", "Threes")]
            opp0 = w0["h"] if tm == w0["a"] else w0["a"]; MU = B.get("mu") or {}; pk = (P.get("pos") if MU.get("by") == "pos" else P.get("grp"))
            def wmu(k):      # 12/2: his team's rank at his position against what the opponent allows it; on a board without the rows, the opponent's rank against his group
                o, dd_ = pair(B, tm, opp0, pk, k) if pk else (None, None)
                if o: return f"{tm} {pk} #{o[0]}" + ("†" if miss(B, tm, pk) else "") + f" vs {opp0} #{dd_[0]}", [f"#{o[0]} of {MU['n']} in ", f"({o[1]:g} a game", f"{opp0} allows", f"the #{dd_[0]} most ({dd_[1]:g} a game"] + ([miss_words(tm, miss(B, tm, pk))] if miss(B, tm, pk) else [])
                return (f"{opp0} #{od[k][0]} vs {N.GRPS[P['grp']]}" if od.get(k) else ""), ([f"{opp0} ranks #{od[k][0]} of 30"] if od.get(k) else [])
            wchips = [[lab, f1(P["proj"].get(k)), wmu(k)[0], f"avg {f1(P['avg'].get(k))}" + (f" last 10: {f1(P['l10'].get(k))}" if P["l10"].get(k) is not None else "")] for k, lab, _ in labs]
            okc = len(d["chips"]) == 4 and all(a[0] == w[0] and same(a[1], w[1]) and a[2] == w[2] and same(a[3], w[3]) for a, w in zip(d["chips"], wchips))
            okt = len(d["chips"]) == 4 and all(all(x in a[4] for x in wmu(k)[1]) for a, (k, _, _) in zip(d["chips"], labs))
            check(not d["hidden"] and d["exp"] == "true" and okc and okt and d["over"] <= 0 and d["wide"] <= 1,
                  T(f"{P['name']} opened: points, rebounds, assists and threes with his average, his last 10, and the matchup on each - " + ("his team's rank at his position against what the opponent allows it" if pair(B, tm, opp0, pk, "pts")[0] else "what the opponent allows to his group")
                    + f" ({' | '.join(c[1] + ' ' + c[0] + ': ' + c[2] for c in d['chips'])}); each chip's note gives both numbers per game")
                  + ("" if okc and okt else f" (page {d['chips']}, board {wchips})"))
            wl = []
            for k, _, cap in labs:
                r = sorted(sorted(P["ladder"].get(k) or [], key=lambda x: abs(x[1] - 0.5))[:4], key=lambda x: x[0])
                if r: wl.append([cap, [f"{L}+{round(pr * 100)}%" for L, pr in r]])
            check([[a, [x.replace(" ", "") for x in b]] for a, b in d["lad"]] == wl and all(len(b) <= 4 for _, b in wl), T(f"the chance of each line is the board's, at most four a stat, the ones nearest an even chance ({'; '.join(a + ' ' + ' '.join(b) for a, b in wl[:2])})"))
            check(d["rec"] == [[str(c) for c in g] for g in reversed(P["recent"])], T(f"his last {len(P['recent'])} games are listed newest first, as the board has them"))
            wf = ([P["status"]["tag"]] if P.get("status") else []) + [w.partition(":")[0].strip() for w in P.get("warn") or []]
            check(d["flags"] == wf, T(f"his notes are the board's ({wf or 'none'})"))
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, f"nba_{theme}_{'phone' if phone else 'desk'}_player.png"))
            # ---- Who's out
            await pg.click(f'#{k0} .vbtn[data-view="out"]'); await pg.wait_for_timeout(300)
            v = await pg.evaluate("""(function(k){ var c = document.getElementById(k); return {view: c.getAttribute('data-view'), exp: c.classList.contains('expanded'), rows: [...c.querySelectorAll('li.pl')].filter(function(x){ return x.getClientRects().length; }).length,
              outs: [...c.querySelectorAll('.inj:not(.nbback) em')].filter(function(x){ return x.getClientRects().length; }).length, none: [...c.querySelectorAll('.nbnoout')].filter(function(x){ return x.getClientRects().length; }).length}; })""", k0)
            check(v["view"] == "out" and v["exp"] and v["rows"] == 0 and v["outs"] == w0["nout"] and v["none"] == sum(1 for ab in (w0["a"], w0["h"]) if not B["teams"][ab].get("out")), T(f"Who's out shows the {w0['nout']} players out for the two teams and no player rows; a team with nobody out says so"))
            if hasg:
                fo = await pg.evaluate("""(function(k){ var c = document.getElementById(k); return [...c.querySelectorAll('details.mbsg, .dsum .nbmg')].filter(function(x){ return x.getClientRects().length; }).length; })""", k0)
                check(fo == 0, T("Who's out is about who is out: the matchup fold and the points-by-position tables are not in that view"))
            await pg.click(f'#{k0} .vbtn[data-view="out"]'); await pg.wait_for_timeout(250)
            check(not await pg.evaluate(f"document.getElementById('{k0}').classList.contains('expanded')"), T("the same button again closes the game"))
            # ---- the Slate card and a jump from it
            await pg.evaluate("window.scrollTo(0, 0)"); await pg.click(".card.summary .hd"); await pg.wait_for_timeout(250)
            s = await pg.evaluate(r"""(function(){ var c = document.querySelector('.card.summary'), tx = function(e){ return e.textContent.replace(/\s+/g, ' ').trim(); }, cols = [...c.querySelectorAll('.sumgrid > div')];
              return {exp: c.classList.contains('expanded'), heads: cols.map(function(x){ return tx(x.querySelector('h3')).replace(tx(x.querySelector('h3 small')), '').trim(); }), games: [...cols[0].querySelectorAll('li a')].map(function(a){ return a.getAttribute('href'); }),
                top: [...cols[1].querySelectorAll('li')].map(function(l){ return [tx(l.querySelector('a')), l.querySelector('a').getAttribute('data-open'), tx(l.querySelector('.bl-m'))]; }), up: [...cols[2].querySelectorAll('li a')].map(function(a){ return a.getAttribute('data-open'); })}; })()""")
            top6 = sorted(B["players"], key=lambda p: -(p["proj"].get("pts") or 0))[:6]; up6 = sorted([p for p in B["players"] if p.get("base_min") and p["min"] - p["base_min"] >= 1.5], key=lambda p: -(p["min"] - p["base_min"]))[:6]
            check(s["exp"] and s["heads"] == ["Tonight", "Top projected scorers", "More minutes tonight"] and s["games"] == ["#" + g["key"] for g in want], T("the Slate card opens to tonight's games, the top projected scorers and whose minutes go up"))
            check([t[1] for t in s["top"]] == [p["id"] for p in top6] and all(same(t[2], f"{f1(p['proj'].get('pts'))} points {round(p['min'])} min") for t, p in zip(s["top"], top6)) and s["up"] == [p["id"] for p in up6],
                  T(f"its lists are the board's: {', '.join(p['name'] + ' ' + f1(p['proj'].get('pts')) for p in top6[:3])}; more minutes for {', '.join(p['name'] for p in up6[:3]) or 'nobody'}"))
            if s["top"]:
                await pg.click(f'.card.summary a[data-open="{s["top"][0][1]}"]'); await pg.wait_for_timeout(500)
                j = await pg.evaluate("""(function(pid){ var li = document.querySelector('li.pl[data-pid="' + pid + '"]'), r = li.getBoundingClientRect(); return {exp: li.closest('.card').classList.contains('expanded'), open: !li.querySelector('.pdetail').hidden, top: r.top, vh: innerHeight}; })""", s["top"][0][1])
                check(j["exp"] and j["open"] and 0 <= j["top"] <= j["vh"] - 100, T(f"tapping {s['top'][0][0]} in the Slate opens his game and his row, on screen"))
            last = want[-1]["key"]
            await pg.evaluate("window.scrollTo(0, 0)"); await pg.click(f'.nav a[href="#{last}"]'); await pg.wait_for_timeout(500)
            n = await pg.evaluate(f"(function(){{ var c = document.getElementById('{last}'); return [c.classList.contains('expanded'), c.getBoundingClientRect().top]; }})()")
            check(n[0] and -5 <= n[1] <= 320, T(f"a game's chip at the top jumps to that game and opens it ({last})"))
            if RS:
                await pg.evaluate("window.scrollTo(0, 0)"); await pg.wait_for_timeout(300)
                r0 = await pg.evaluate("(function(){ var d = document.getElementById('nbrec'), s = d.querySelector('summary').getBoundingClientRect(); return [d.open, s.height, d.getBoundingClientRect().height]; })()")
                await pg.click("#nbrec > summary"); await pg.wait_for_timeout(250)
                r1 = await pg.evaluate("(function(){ var d = document.getElementById('nbrec'), b = d.querySelector('.nbrc-b'); return [d.open, [...d.querySelectorAll('.nbrc-t')].every(function(t){ return t.getBoundingClientRect().right <= b.getBoundingClientRect().right + 1; }), document.documentElement.scrollWidth - innerWidth, d.querySelectorAll('.nbrc-t tbody tr').length]; })()")
                check(not r0[0] and r0[1] >= 44 and r0[2] <= 110 and r1[0] and r1[1] and r1[2] <= 0 and r1[3] >= 4, T(f"the record starts closed in a strip {r0[2]:.0f}px tall; a tap opens it and its tables fit the screen"))
                await pg.click("#nbrec > summary"); await pg.wait_for_timeout(150)
            late = B["day"] < N.nba_day()
            nb = await pg.evaluate("(function(){ var o = document.getElementById('nbold'); return [!!o && o.hidden, o ? o.getClientRects().length : -1, document.querySelector('.grid').getAttribute('data-day')]; })()")
            check(nb[2] == B["day"] and nb[0] == (not late) and (nb[1] == 0) == (not late), T(f"the old-board note is {'shown: the board is for a day already over' if late else 'hidden: the board is for today or a day to come'} ({B['day']})"))
            check(not errs, T(f"no script errors {errs[:2]}"))
            if SHOTS:
                await pg.evaluate("window.scrollTo(0, 0)"); await pg.screenshot(path=os.path.join(SHOTS, f"nba_{theme}_{'phone' if phone else 'desk'}.png"))
            await ctx.close()
        # ---- the same page read three days later: it says whose board it is
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ctx.add_init_script("(function(){ var n = Date.now; Date.now = function(){ return n() + 3 * 86400000; }; })()")
        await ctx.route("**/*supabase*/**", lambda r: r.abort())
        pg = await ctx.new_page(); await pg.goto(f"http://127.0.0.1:{PORT}/nba/", wait_until="domcontentloaded"); await pg.wait_for_timeout(900)
        ob = await pg.evaluate("(function(){ var o = document.getElementById('nbold'), r = o.getBoundingClientRect(), g = document.querySelector('.grid').getBoundingClientRect(); return [o.hidden, o.textContent.replace(/\\s+/g, ' ').trim(), r.height, r.top < g.top, document.documentElement.scrollWidth - innerWidth]; })()")
        check(not ob[0] and ob[1].startswith(f"This board is for {B['day_label']}.") and ob[2] > 30 and ob[3] and ob[4] <= 0, f"read three days later, the page says so above the cards: \"{ob[1][:70]}...\"")
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, "nba_old_board.png"))
        await ctx.close()
        await b.close()
    srv.shutdown(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
