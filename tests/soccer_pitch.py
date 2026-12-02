"""The line-ups on a pitch (sport_pitch.py), on the soccer boards.

Owner 12/2 12:41 PM, with a picture of another app's line-up screen: "On our soccer pages, can boards and builder look like this?
You'll see stats by clicking on a player. Also our soccer pages need to update immediately once lineups come out."

  python3 tests/soccer_pitch.py [shots_dir]        SITE=<built site> (default ./site)

1. The rules, with no browser: when ESPN has drawn an eleven, what its formation numbers mean (checked against the real elevens of
   12/2 in tests/fixtures/lineups_2026-12-02.json: every side that had both its numbers and its drawn places), how a new formation
   is learned and a contradiction is noted, the line-up rows a board carries, the disc colours.
2. The page's own copy of those rules, in the page: role, fine, fold and find give what sports/soccer/roles.py gives.
3. Every board in the build with an eleven: the pitch is that eleven, in its formation, the home side at the top playing down;
   a player opens his own row in a sheet and the row goes back where it was; a card with line-ups opens to them.
4. Immediately: with the clock an hour before a kickoff and ESPN stood in for, the page asks for the match, draws the eleven it
   is given and marks the rows - and asks for nothing when no kickoff is near.
"""
import asyncio, datetime as dt, functools, http.server, json, os, re, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TREE = os.path.join(HERE, ".."); sys.path.insert(0, TREE)
ROOT = os.environ.get("SITE") or os.path.join(TREE, "site"); SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
import sport_pitch as XI, sport_nav
from sports.soccer import roles as RL
PORT = 8893
ok = [0, 0]
def check(c, what):
    ok[0 if c else 1] += 1
    if not c or os.environ.get("VERBOSE"): print(("PASS " if c else "FAIL ") + what)
FIX = json.load(open(os.path.join(HERE, "fixtures", "lineups_2026-12-02.json"), encoding="utf-8"))["leagues"]
TEAMS = [(lg, m, t) for lg, F in FIX.items() for m in F["matches"] for t in m["teams"]]
COARSE = lambda c: "G" if c == "G" else "D" if c in ("CD", "CD-L", "CD-R", "LB", "RB") else "F" if c == "F" else "M"


def rules():
    both = [(lg, m, t) for lg, m, t in TEAMS if RL.detailed([p.get("pos") for p in t["xi"]]) and all(p.get("fp") for p in t["xi"])]
    pre = [(lg, m, t) for lg, m, t in TEAMS if not RL.detailed([p.get("pos") for p in t["xi"]])]
    check(len(both) == 10 and len(pre) == 10 and not RL.detailed(["G", "D", "M", "F", "", None]) and RL.detailed(["G", "CD-L"]),
          f"the fixture: {len(both)} elevens with drawn places and formation numbers, {len(pre)} with lines and numbers only; G / D / M / F alone is not a drawn eleven")
    hit = 0
    for lg, m, t in both:
        codes = [p["pos"] for p in t["xi"]]; nums = [p["fp"] for p in t["xi"]]
        hit += RL.fine(t["formation"], [COARSE(c) for c in codes], nums) == [c.upper() for c in codes]
    check(hit == len(both), f"hide an eleven's drawn places and its formation numbers give them back exactly: {hit} of {len(both)} real elevens (4-2-3-1, 3-4-2-1, 5-4-1)")
    got = [RL.fine(t["formation"], [p["pos"] for p in t["xi"]], [p.get("fp") for p in t["xi"]]) for lg, m, t in pre]
    known = [g for (lg, m, t), g in zip(pre, got) if t["formation"] in RL.PLACES]
    check(len(known) == 9 and all(g and sorted(g) == sorted(RL.PLACES["4-2-3-1"].values()) for g in known) and got[[t["abbr"] for _, _, t in pre].index("ATM")] is None,
          "an hour before kickoff nine of the ten sides are in a formation the table knows and are drawn exactly; Atletico's 4-4-2 is not in it yet and is not guessed")
    t = pre[0][2]; codes = [p["pos"] for p in t["xi"]]; nums = [p["fp"] for p in t["xi"]]
    check(RL.fine(t["formation"], codes, nums[:-1] + [nums[0]]) is None and RL.fine(t["formation"], codes, [None] * 11) is None and RL.fine("9-9-9", codes, nums) is None
          and RL.fine(t["formation"], ["F" if c == "D" else c for c in codes], nums) is None,
          "numbers that are not 1 to 11 once each, no numbers, an unknown formation, or lines that contradict the table: no drawn places (the page then says it is placing by usual role)")
    # learning
    T, S, N = RL.learn({}, {}, [F for F in FIX.values()])
    check(T == {} and {k: len(v) for k, v in S.items()} == {"4-2-3-1": 6, "3-4-2-1": 3, "5-4-1": 1} and N == [], "the feed's line-ups agree with the built-in table for its three formations, ten elevens counted, nothing to add")
    new = {"matches": [{"id": "9", "teams": [{"abbr": "ATM", "ha": "away", "formation": "4-4-2", "xi": [{"pos": c, "fp": str(i + 1)} for i, c in enumerate(["G", "RB", "LB", "CM-R", "CD-R", "CD-L", "RM", "CM-L", "CF-R", "CF-L", "LM"])]}]}]}
    T2, S2, N2 = RL.learn(T, S, [new])
    check(T2.get("4-4-2", {}).get("7") == "RM" and S2["4-4-2"] == ["9:away"] and len(N2) == 1 and "learned" in N2[0], "a formation seen for the first time with both numbers and places enters the table, with the match it came from")
    T3, S3, N3 = RL.learn(T2, S2, [new]); odd = json.loads(json.dumps(new)); odd["matches"][0]["id"] = "10"; odd["matches"][0]["teams"][0]["xi"][6]["pos"] = "LM"; odd["matches"][0]["teams"][0]["xi"][10]["pos"] = "RM"
    T4, S4, N4 = RL.learn(T3, S3, [odd])
    check((T3, S3, N3) == (T2, S2, []) and T4 == T3 and S4 == S3 and len(N4) == 1 and "differently" in N4[0], "the same eleven is not counted twice; one drawn differently is noted and changes nothing")
    check(RL.places(T2)["4-4-2"]["11"] == "LM" and RL.places({"x": {"1": "G"}}).keys() == RL.PLACES.keys() and RL.fine("4-4-2", ["G", "D", "D", "M", "D", "D", "M", "M", "F", "F", "M"], [str(i) for i in range(1, 12)], T2)[8] == "CF-R",
          "the learned table is laid over the built-in one (a row that is not eleven places is left out) and is used the same way")
    # the rows a board carries
    L = FIX["epl"]["matches"][-1]; rows = RL.xi_rows(L, lambda t, p: "P" + str(p["id"]) if int(p["id"]) % 2 else None)
    h = rows["home"]
    check(rows["at"] == L["posted_at"] and h["f"] == L["teams"][0]["formation"] and len(h["p"]) == 11 and h["p"][0][:4] == [L["teams"][0]["xi"][0]["name"], L["teams"][0]["xi"][0]["no"], "G", "1"] and len(h["b"]) == len(L["teams"][0]["bench"])
          and all((r[4] is None) == (int(p["id"]) % 2 == 0) for r, p in zip(h["p"], L["teams"][0]["xi"])),
          "a posted line-up becomes the board's rows: formation, and for each starter his name, shirt, ESPN place, formation number and the board's id for him (none when he has no numbers)")
    check(RL.xi_rows(dict(L, posted=False), lambda t, p: None) is None and RL.xi_rows(None, None) is None and RL.xi_rows(dict(L, teams=L["teams"][:1]), lambda t, p: None) is None, "no rows without a posted eleven for both sides")
    # colours
    check(XI.kit({"color": "f42727", "alt": "ffffff"}) == "f42727" and XI.kit({"color": "ef0107", "alt": "003399"}, other="f42727") == "003399" and XI.kit({"color": "ef0107", "alt": "f40000"}, other="f42727") == "f4f6f8"
          and XI.kit({"color": "1a4a30", "alt": "ffd700"}) == "ffd700" and XI.kit({}) == "f4f6f8" and XI.kit({"color": "0057b8"}) == "0057b8",
          "a side's discs wear its first colour, its second when the first is close to the other side's or to the turf, and white when both are (Brentford v Arsenal: two reds)")
    import build_sport_pages as S
    check(all(S.ESPN[k] == v for k, v in XI.ESPN.items()) and set(XI.ESPN) == set(sport_nav.LEAGUE), "the address the page asks ESPN at is the one the live pages use, for every league")
    now = dt.datetime(2026, 12, 2, 19, 0, tzinfo=dt.timezone.utc); p = {"p_goal": 0.2, "p_assist": 0.1, "full": "Pascal Groß", "name": "Groß"}
    near, far, done = {"state": "pre", "ko": "2026-12-03T20:00Z"}, {"state": "pre", "ko": "2026-12-06T20:00Z"}, {"state": "pre", "ko": "2026-12-03T20:00Z", "xi": {}}
    check(XI.row_attrs({}, p, near, False, now) == ' data-ga="28" data-fn="pascal gross"' and XI.row_attrs({}, p, far, False, now) == ' data-ga="28"' and XI.row_attrs({}, p, near, True, now) == ' data-ga="28"'
          and XI.row_attrs({}, p, dict(near, xi={"at": 1}), False, now) == ' data-ga="28"' and XI.row_attrs({}, {}, near, False, now) == "",
          "a row carries his chance to score or assist; his folded full name too, only where the ids are not ESPN's, the match is inside 30 hours and has no eleven yet")


def board(key):
    try: return json.load(open(os.path.join(ROOT, key, "board.json"), encoding="utf-8"))
    except Exception: return None


def espn_for(B, m, ids, detailed=False):
    """a stand-in for ESPN's summary of one match, made from the board's own players: eleven a side in a 4-2-3-1"""
    out = []
    for ha, ab in (("home", m["home"]), ("away", m["away"])):
        P = sorted([p for p in B["players"] if p["match"] == m["id"] and p["team"] == ab], key=lambda p: (-p.get("starts5", 0), -p.get("mins", 0), p["name"]))
        gk = [p for p in P if p["pos"] == "GK"][:1]; df = [p for p in P if p["pos"] == "DEF"][:4]; rest = [p for p in P if p["pos"] in ("MID", "FWD")][:6]
        if len(gk + df + rest) < 11: return None
        nums = [1] + [2, 3, 5, 6] + [4, 8, 7, 10, 11, 9]; T = RL.PLACES["4-2-3-1"]; roster = []
        for i, (p, n) in enumerate(zip(gk + df + rest, nums)):
            code = T[str(n)] if detailed else ("G" if n == 1 else "D" if n in (2, 3, 5, 6) else "F" if n == 9 else "M")
            roster.append({"starter": True, "jersey": str(10 + i), "formationPlace": str(n), "position": {"abbreviation": code}, "athlete": {"id": str(p["id"]) if ids else "E" + str(p["id"]), "displayName": p.get("full") or p["name"]}})
        for j, p in enumerate([p for p in P if p not in gk + df + rest][:5]):
            roster.append({"starter": False, "jersey": str(40 + j), "formationPlace": "0", "position": {"abbreviation": "SUB"}, "athlete": {"id": str(p["id"]) if ids else "E" + str(p["id"]), "displayName": p.get("full") or p["name"]}})
        roster.append({"starter": False, "jersey": "99", "position": {"abbreviation": "SUB"}, "athlete": {"id": "nobody-here", "displayName": "Somebody Unlisted"}})
        out.append({"homeAway": ha, "formation": "4-2-3-1", "team": {"abbreviation": ab}, "roster": roster})
    return {"rosters": out}


PITCH = """(id) => { var c = document.getElementById(id), v = c.querySelector('.ptv');
  var half = k => [].map.call(c.querySelectorAll('.half.' + k + ' .ptr'), r => [].map.call(r.children, b => ({i: +b.getAttribute('data-pi'), no: b.querySelector('.pd').textContent, n: b.querySelector('.pn').textContent, v: b.querySelector('.pv').textContent, top: b.classList.contains('best'), y: Math.round(b.getBoundingClientRect().top),
      w: Math.round(b.getBoundingClientRect().width), h: Math.round(b.getBoundingClientRect().height), clip: b.querySelector('.pn').scrollWidth > b.querySelector('.pn').clientWidth + 1, label: b.getAttribute('aria-label')})));
  var vis = e => !!e && !e.hidden && getComputedStyle(e).display !== 'none';
  return {view: c.getAttribute('data-view'), expanded: c.classList.contains('expanded'), def: c.getAttribute('data-defview'), btn: vis(c.querySelector('.vbtn[data-view="pitch"]')), shown: vis(v) && v.getBoundingClientRect().height > 50,
    h: half('h'), a: half('a'), strips: [].map.call(c.querySelectorAll('.pth'), s => s.textContent), bench: [].map.call(c.querySelectorAll('.ptb'), s => s.querySelectorAll('button, span').length), note: (c.querySelector('.ptn') || {}).textContent || '', wait: !!c.querySelector('.ptwait'),
    cols: vis(c.querySelector('.cols')), tag: !!c.querySelector('.vbtn[data-view="proj"] .eplxi') && vis(c.querySelector('.vbtn[data-view="proj"] .eplxi')), sw: document.documentElement.scrollWidth, iw: innerWidth,
    src: [window.BSPitch.X.m[id].h && window.BSPitch.X.m[id].h._src, window.BSPitch.X.m[id].a && window.BSPitch.X.m[id].a._src]} }"""


def keeper_of(side, places):
    """the indexes of a side's eleven that are its goalkeeper: by the places the rules settle on (ESPN's own, or its formation numbers
    through the table) and, failing that, by ESPN's code - which can be "SUB" on every starter (New England, 12/2)"""
    codes = [r[2] for r in side["p"]]; fine = RL.fine(side["f"], codes, [r[3] for r in side["p"]], places)
    use = fine or codes
    return {i for i, c in enumerate(use) if str(c or "").upper() in ("G", "GK")}


async def league(b, key, phone=True, theme="light"):
    B = board(key)
    if not B or not os.path.exists(os.path.join(ROOT, key, "index.html")): return None
    ids = XI.espn_ids(B); M = {m["key"]: m for m in B["matches"]}; pre = [m for m in B["matches"] if m.get("state") == "pre" and m.get("espn")]
    with_xi = [m for m in pre if m.get("xi")]
    started = [m for m in B["matches"] if m.get("state") != "pre" and m.get("espn") and m.get("xi")]      # under way or over, with the line-ups it kicked off with
    ctx = await b.new_context(viewport={"width": 390 if phone else 1280, "height": 844 if phone else 900}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone)
    await ctx.add_init_script(f"try{{localStorage.setItem('bs_theme','{theme}')}}catch(e){{}}")
    pg = await ctx.new_page(); errs = []; asked = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    async def espn(route): asked.append(route.request.url); await route.abort()
    await pg.route("**/site.api.espn.com/**", espn)
    await pg.goto(f"http://127.0.0.1:{PORT}/{key}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(900)
    tag = f"{key} {'phone' if phone else 'desktop'} {theme}"
    X = await pg.evaluate("() => window.__XI ? {league: window.__XI.league, ids: window.__XI.ids, m: Object.keys(window.__XI.m), places: Object.keys(window.__XI.places)} : null")
    check(X is not None and X["league"] == XI.ESPN[key] and X["ids"] == ids and sorted(X["m"]) == sorted(m["key"] for m in pre + started) and set(RL.PLACES) <= set(X["places"]),
          f"{tag}: the page carries the line-up data for its {len(pre)} matches still to start" + (f" and the {len(started)} under way or over that have line-ups" if started else "") + ", ESPN's address for the league and the formation table")
    if phone and theme == "light" and key == "epl":
        # ---- the page's own copy of the rules against sports/soccer/roles.py
        elevens = [[p.get("pos") for p in t["xi"]] for _, _, t in TEAMS] + [["G", "RB", "LB", "CD-L", "CD-R", "LM", "RM", "CM-L", "CM-R", "CF-L", "CF-R"], ["G", "CD", "CD-L", "CD-R", "LM", "RM", "CM-L", "CM", "CM-R", "CF-L", "CF-R"],
                   ["G", "LB", "RB", "CD-L", "CD-R", "DM", "LM", "RM", "CM-L", "CM-R", "F"], ["G", "LB", "RB", "CD-L", "CD-R", "LM", "RM", "CM", "LF", "RF", "F"], ["G", "CD", "CD-L", "CD-R", "LB", "RB", "LM", "RM", "CM", "CF-L", "CF-R"],
                   ["G", "LB", "RB", "CD-L", "CD-R", "LM", "RM", "AM-L", "AM-R", "CF-L", "CF-R"], ["G", "CD", "CD-L", "CD-R", "LM", "RM", "CM-L", "CM-R", "CF-L", "CF-R", "F"], ["G", "LWB", "RWB", "SW", "XX", "", None, "ST", "LW", "RW", "M"]]
        js = await pg.evaluate("(E) => E.map(S => S.map(c => window.BSPitch.role(c, S)))", elevens)
        py = [[RL.role(c, S) for c in S] for S in elevens]
        check(js == py, f"the page reads a place as roles.py does: {sum(len(x) for x in py)} places in {len(py)} elevens (the real ones of 12/2 and eight other shapes)")
        cases = [[t["formation"], [COARSE(p["pos"]) if RL.detailed([q["pos"] for q in t["xi"]]) else p["pos"] for p in t["xi"]], [p.get("fp") for p in t["xi"]]] for _, _, t in TEAMS]
        cases += [[c[0], c[1], c[2][:-1] + [c[2][0]]] for c in cases[:3]] + [["4-2-3-1", ["F" if x == "D" else x for x in cases[2][1]], cases[2][2]], ["7-7-7", cases[2][1], cases[2][2]], [None, cases[2][1], cases[2][2]]]
        # 12/2 evening, the first live MLS eleven: ESPN gave every New England starter "SUB" beside a formation and its numbers. A code
        # the rules cannot read is no drawn place - the formation's table places the side
        ne = ["4", "1", "5", "8", "10", "11", "2", "6", "7", "3", "9"]
        cases += [["4-2-3-1", ["SUB"] * 11, ne], ["4-2-3-1", ["SUB", "G"] + ["SUB"] * 9, ne], ["9-9-9", ["SUB"] * 11, ne]]
        js = await pg.evaluate("(C) => C.map(c => window.BSPitch.fine(c[0], c[1], c[2]))", cases)
        py = [RL.fine(c[0], c[1], c[2], B.get("places")) for c in cases]     # with the board's own table: the page reads formations the feed has learned since (4-4-2 on 12/2)
        check(js == py and sum(1 for x in py if x) >= 21, f"and a formation's numbers: {len(cases)} cases, {sum(1 for x in py if x)} resolved, the rest refused, the same both ways (the board's table has {len(B.get('places') or {})} formations)")
        want_ne = ["LM", "G", "CD-R", "RM", "AM", "AM-L", "RB", "CD-L", "AM-R", "LB", "F"]
        dj = await pg.evaluate("(E) => E.map(S => window.BSPitch.detailed(S))", [["SUB"] * 11, ["CD-L", "SUB"], ["G", "D", "M", "F"], ["XX", "", None], ["AM-R"]])
        check(py[-3] == want_ne and py[-2] == want_ne and py[-1] is None and dj == [False, True, False, False, True] and dj == [RL.detailed(x) for x in (["SUB"] * 11, ["CD-L", "SUB"], ["G", "D", "M", "F"], ["XX", "", None], ["AM-R"])],
              f"an eleven ESPN marks 'SUB' throughout (New England, 12/2) is placed by its formation numbers, not read as drawn places: {py[-3]}")
        names = ["Pascal Groß", "Ferdi Kadıoğlu", "Martin Ødegaard", "Chema Andrés", "Jay Da Silva", "Abdul Fatawu Issahaku", "Viktor Gyökeres", "Jørgen Strand Larsen", "Łukasz Fabiański", "Jean-Philippe Mateta", "O'Brien", "  Two   Spaces ", "", None, "Đorđe Petrović", "Rasmus Højlund", "Þór", "Cœur Ævar"]
        check(await pg.evaluate("(N) => N.map(n => window.BSPitch.fold(n))", names) == [RL.fold(n) for n in names], f"a name is folded for matching as roles.py folds it ({len(names)} names with letters plain folding leaves alone)")
        tried = same = found = 0
        for lg, m, t in [x for x in TEAMS if x[0] == "epl"]:
            mine = [p for p in B["players"] if (B["teams"].get(p["team"]) or {}).get("espn") == t["abbr"]]
            seen = {}; mine = [seen.setdefault(p["id"], p) for p in mine if p["id"] not in seen]
            club = list(dict.fromkeys(RL.fold(p["name"]) for p in t["xi"] + t["bench"]))
            for chunk in [mine[i:i + 60] for i in range(0, len(mine), 60)]:
                py = [RL.find([p["full"], p["name"]], {k: 1 for k in club}) for p in chunk]
                js = await pg.evaluate("([N, C]) => N.map(n => window.BSPitch.find(n, C))", [[[p["full"], p["name"]] for p in chunk], club])
                tried += len(py); same += sum(1 for a_, b_ in zip(py, js) if a_ == b_); found += sum(1 for a_ in py if a_)
        check(tried > 250 and same == tried and found > 150, f"and a board player is found among ESPN's names as roles.py finds him: {tried} of the board's players against the real squads of 12/2, {found} found, {same} the same both ways")
        sn = await pg.evaluate("(N) => N.map(n => window.BSPitch.shortName(n))", ["Virgil van Dijk", "Robin Le Normand", "Vinícius Júnior", "Pedri", "Marc-André ter Stegen", "Kevin De Bruyne", "Lamine Yamal", ""])
        check(sn == ["van Dijk", "Le Normand", "Vinícius Jr", "Pedri", "ter Stegen", "De Bruyne", "Yamal", ""], f"a full name is shortened for the pitch with its particle kept ({sn})")
    # ---- every card: which have the Line-ups view
    st = await pg.evaluate("""() => [].map.call(document.querySelectorAll('.card[id]:not(.summary)'), c => ({id: c.id, btn: !!c.querySelector('.vbtn[data-view="pitch"]') && !c.querySelector('.vbtn[data-view="pitch"]').hidden, ptv: !!c.querySelector('.ptv'), def: c.getAttribute('data-defview'), xid: c.getAttribute('data-xi-id')}))""")
    S = {x["id"]: x for x in st}
    check(all(S[m["key"]]["ptv"] and S[m["key"]]["xid"] == m["key"] and S[m["key"]]["btn"] == bool(m.get("xi")) and (S[m["key"]]["def"] == "pitch") == bool(m.get("xi")) for m in pre)
          and all(S[m["key"]]["ptv"] and S[m["key"]]["xid"] == m["key"] and S[m["key"]]["btn"] and S[m["key"]]["def"] is None for m in started)
          and all(not S[m["key"]]["ptv"] and not S[m["key"]]["btn"] for m in B["matches"] if m not in pre and m not in started),
          f"{tag}: a match still to start has a Line-ups view, shown only once it has an eleven ({len(with_xi)} of {len(pre)}); a match under way or over keeps the view when it has its line-ups ({len(started)}) and opens to the projections as before; one without has none")
    # ---- a match that has kicked off: the pitch is still there, with who has gone off and who has come on, and ESPN is not asked about it
    for m in (sorted(started, key=lambda m: -sum(len(r) > 5 for sd in ("home", "away") for r in m["xi"][sd]["p"]))[:2] if phone and theme == "light" else started[:1]):
        cid = m["key"]
        await pg.evaluate("(id) => { document.getElementById(id).querySelector('.hd').click(); }", cid); await pg.wait_for_timeout(250)
        v0 = await pg.evaluate(PITCH, cid)
        await pg.evaluate("(id) => { document.getElementById(id).querySelector('.vbtn[data-view=\"pitch\"]').click(); }", cid); await pg.wait_for_timeout(250)
        v = await pg.evaluate(PITCH, cid)
        marks = await pg.evaluate("""(id) => { var c = document.getElementById(id); return {off: [].map.call(c.querySelectorAll('.pp.off'), b => b.getAttribute('data-pk') + b.getAttribute('data-pi')).sort(), on: [].map.call(c.querySelectorAll('.ptb'), s => s.querySelectorAll('.on:not(i)').length),
            lab: [].map.call(c.querySelectorAll('.pp.off'), b => b.getAttribute('aria-label')), clip: [].some.call(c.querySelectorAll('.pp .pn'), n => n.scrollWidth > n.clientWidth + 1)} }""", cid)
        want_off = sorted(k + str(i) for k, ha in (("h", "home"), ("a", "away")) for i, r in enumerate(m["xi"][ha]["p"]) if len(r) > 5)
        want_on = [sum(1 for r in m["xi"][ha]["b"] if len(r) > 3) for ha in ("home", "away")]
        check(v0["expanded"] and v0["view"] != "pitch" and v0["cols"] and v["view"] == "pitch" and v["shown"] and not v["cols"] and len([x for r in v["h"] for x in r]) == 11 and len([x for r in v["a"] for x in r]) == 11,
              f"{tag} {cid} ({m.get('state')}): the card of a match that has kicked off opens to its projections, and Line-ups still draws both elevens")
        check(marks["off"] == want_off and marks["on"] == want_on and all("has gone off" in x for x in marks["lab"]) and "The elevens that kicked off" in v["note"] and "Line-ups in" not in v["note"] and not marks["clip"] and v["sw"] <= v["iw"],
              f"{tag} {cid}: the {len(want_off)} starter(s) who have gone off and the {sum(want_on)} substitute(s) who have come on are marked, and the note says these are the elevens that kicked off" + ("" if marks["off"] == want_off and marks["on"] == want_on else f" - page {marks['off']} {marks['on']}, board {want_off} {want_on}"))
        if SHOTS and m.get("state") == "in" and phone and theme == "light": await (await pg.query_selector(f"#{cid}")).screenshot(path=os.path.join(SHOTS, f"pitch-started-{key}.png"))
        await pg.evaluate("(id) => { document.getElementById(id).querySelector('.hd').click(); }", cid); await pg.wait_for_timeout(150)
    check(not any(f"event={m['espn']}" in u for u in asked for m in started), f"{tag}: ESPN is not asked about a match that has started ({len(started)})") if started else None
    P = {(p["id"], p["match"]): p for p in B["players"]}; T = RL.places(B.get("places"))
    for m in with_xi[:4 if phone and theme == "light" else 1]:
        cid = m["key"]
        await pg.evaluate("(id) => { document.getElementById(id).querySelector('.hd').click(); }", cid); await pg.wait_for_timeout(250)
        v = await pg.evaluate(PITCH, cid)
        check(v["expanded"] and v["view"] == "pitch" and v["shown"] and not v["cols"] and v["btn"] and not v["tag"], f"{tag} {cid}: the card opens to its line-ups: the pitch is up, the lists are away, and the Line-ups button stands where the 'line-ups in' tag stood")
        good = True; why = ""
        for k, ha in (("h", "home"), ("a", "away")):
            side = m["xi"][ha]; rows = v[k]; flat = [x for r in rows for x in r]
            fine = RL.fine(side["f"], [r[2] for r in side["p"]], [r[3] for r in side["p"]], B.get("places"))
            digs = [int(x) for x in str(side["f"] or "").split("-") if x.isdigit()]
            shape = [len(r) for r in rows]; want = [1] + digs if k == "h" else list(reversed([1] + digs))
            if sorted(x["i"] for x in flat) != list(range(11)): good = False; why = "not the eleven"
            if any(len({x["y"] for x in r}) != 1 for r in rows): good = False; why = f"a row is not level: {[[x['n'] + ' ' + str(x['y']) for x in r] for r in rows if len({x['y'] for x in r}) != 1][:1]}"
            if sum(digs) == 10 and shape != want: good = False; why = f"rows {shape}, formation {side['f']}"
            gk = rows[0] if k == "h" else rows[-1]
            GKS = keeper_of(side, B.get("places"))
            if len(gk) != 1 or gk[0]["i"] not in GKS or gk[0]["v"] != "GK": good = False; why = "the keeper is not alone on his line"
            for x in flat:
                r = side["p"][x["i"]]; p = P.get((str(r[4]), m["id"])) if r[4] is not None else None
                g = XI.ga_pct(p) if p else None; isgk = x["i"] in GKS
                wantv = "GK" if isgk else (f"{g}%" if g is not None else "–")
                if x["no"] != (r[1] or "") or x["v"] != wantv or x["clip"] or x["h"] < 44 or x["w"] < 44 or not x["label"].startswith(r[0]): good = False; why = f"{r[0]}: shows {x['no']} {x['n']} {x['v']}, wanted {r[1]} {wantv}; clipped {x['clip']}; {x['w']}x{x['h']}"
            tops = [x for x in flat if x["top"]]
            vals = [XI.ga_pct(P[(str(r[4]), m["id"])]) for i_, r in enumerate(side["p"]) if r[4] is not None and (str(r[4]), m["id"]) in P and i_ not in GKS]
            if vals and (len(tops) != 1 or tops[0]["v"] != f"{max(vals)}%"): good = False; why = "the side's best is not the one marked"
            if fine:
                # the home side plays down the screen, so its right back is on the viewer's left; the away side is the other way up
                back = rows[1] if k == "h" else rows[-2]; codes = [fine[x["i"]] for x in back]
                if "RB" in codes and "LB" in codes and (codes.index("RB") < codes.index("LB")) != (k == "h"): good = False; why = f"back line {codes} the wrong way round"
            if v["src"][0 if k == "h" else 1] != ("espn" if RL.detailed([r[2] for r in side["p"]]) else "fp" if fine else "est"): good = False; why = f"says its places are {v['src']}"
        check(good, f"{tag} {cid}: both elevens in their formations ({m['xi']['home']['f']} v {m['xi']['away']['f']}), the home side at the top playing down, each player his shirt, name and chance to score or assist, the best of each side marked, nothing clipped, every disc a full tap" + (f" - {why}" if why else ""))
        est = "est" in v["src"]
        check(len(v["strips"]) == 2 and (m["xi"]["home"]["f"] or "") in v["strips"][0] and (m["xi"]["away"]["f"] or "") in v["strips"][1] and v["bench"] == [len(m["xi"]["home"]["b"]), len(m["xi"]["away"]["b"])]
              and "Line-ups in" in v["note"] and ("our reading" in v["note"]) == est and v["sw"] <= v["iw"],
              f"{tag} {cid}: each side's name and formation, both benches, and a note that says where the places come from" + (" - here, that a side is placed by usual role" if est else "") + "; the page is no wider than the screen")
        if SHOTS and m is with_xi[0]: await (await pg.query_selector(f"#{cid}")).screenshot(path=os.path.join(SHOTS, f"pitch-{key}-{'phone' if phone else 'desk'}-{theme}.png"))
        # ---- a player: his own row, in a sheet, and back
        side = m["xi"]["home"]; GKH = keeper_of(side, B.get("places")); idx = next((i for i, r in enumerate(side["p"]) if r[4] is not None and i not in GKH), None); none_i = next((i for i, r in enumerate(side["p"]) if r[4] is None), None)
        if idx is not None:
            before = await pg.evaluate("(id) => [].map.call(document.getElementById(id).querySelectorAll('.cols .pl'), l => l.getAttribute('data-pid'))", cid)
            await pg.evaluate("([id, i]) => { var b = document.getElementById(id).querySelector('.half.h .pp[data-pi=\"' + i + '\"]'); b.focus(); b.click(); }", [cid, idx]); await pg.wait_for_timeout(350)
            s = await pg.evaluate("""(id) => { var c = document.getElementById(id), s = c.querySelector('.ptsheet'), w = s.querySelector('.ptsw'), r = w.getBoundingClientRect(), li = s.querySelector('ul.col > li.pl');
                return {open: !s.hidden, title: s.querySelector('.ptst b').textContent, sub: s.querySelector('.ptst small').textContent, pid: li && li.getAttribute('data-pid'), detail: !!li && !li.querySelector('.pdetail').hidden && li.querySelectorAll('.pdetail .sc').length,
                  adds: s.querySelectorAll('.addbs').length, rows: c.querySelectorAll('.cols .pl').length, bottom: Math.round(r.bottom), top: Math.round(r.top), left: Math.round(r.left), right: Math.round(r.right), vh: innerHeight, vw: innerWidth,
                  focus: document.activeElement === w, modal: s.getAttribute('aria-modal'), label: s.getAttribute('aria-label'), rowHidden: !!li && getComputedStyle(li.querySelector('.prow')).display === 'none',
                  over: (function(){ var e = document.elementFromPoint(innerWidth / 2, r.top + 30); return !!e && s.contains(e); })()} }""", cid)
            r = side["p"][idx]
            check(s["open"] and s["title"] == r[0] and "in the eleven" in s["sub"] and s["pid"] == str(r[4]) and s["detail"] >= 4 and s["rows"] == len(before) - 1 and s["focus"] and s["modal"] == "true" and s["rowHidden"] and s["over"]
                  and s["top"] >= 0 and s["bottom"] <= s["vh"] + 1 and s["left"] >= 0 and s["right"] <= s["vw"],
                  f"{tag} {cid}: tap {r[0]} and his own row opens in a sheet over the page - his name, that he is in the eleven, his chips - inside the screen, with the keyboard in it")
            add = await pg.evaluate("""(id) => { var s = document.getElementById(id).querySelector('.ptsheet'), a = s.querySelector('.addbs'); if(!a) return null; a.click(); var on = a.getAttribute('aria-pressed'); a.click(); return [on, a.getAttribute('aria-pressed')]; }""", cid)
            check(add is None or add == ["true", "false"], f"{tag} {cid}: a + in the sheet puts the leg on the slip and takes it off again")
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
            a2 = await pg.evaluate("""(id) => { var c = document.getElementById(id), s = c.querySelector('.ptsheet'); return {closed: s.hidden, rows: [].map.call(c.querySelectorAll('.cols .pl'), l => l.getAttribute('data-pid')), back: document.activeElement && document.activeElement.getAttribute('data-pi'),
                hid: (function(){ var li = c.querySelector('.cols .pl[data-pid="%s"]'); return !!li && li.querySelector('.pdetail').hidden && li.querySelector('.prow').getAttribute('aria-expanded') === 'false'; })()} }""" % r[4], cid)
            check(a2["closed"] and a2["rows"] == before and a2["back"] == str(idx) and a2["hid"], f"{tag} {cid}: Escape closes it, his row is back in its place in the list, closed as it was, and the keyboard is back on his disc")
        if none_i is not None:
            await pg.evaluate("([id, i]) => document.getElementById(id).querySelector('.half.h .pp[data-pi=\"' + i + '\"]').click()", [cid, none_i]); await pg.wait_for_timeout(200)
            n = await pg.evaluate("(id) => { var s = document.getElementById(id).querySelector('.ptsheet'); return {open: !s.hidden, note: s.querySelector('.ptsn').hidden ? '' : s.querySelector('.ptsn').textContent, list: s.querySelector('ul.col').hidden}; }", cid)
            await pg.evaluate("(id) => document.getElementById(id).querySelector('.ptsheet .ptsb').click()", cid); await pg.wait_for_timeout(150)
            shut = await pg.evaluate("(id) => document.getElementById(id).querySelector('.ptsheet').hidden", cid)
            check(n["open"] and "no numbers for him" in n["note"] and side["p"][none_i][0] in n["note"] and n["list"] and shut, f"{tag} {cid}: a starter the model has no numbers for ({side['p'][none_i][0]}) says so, and a tap outside the sheet closes it")
        # the other views still work, and the bench opens a player too
        await pg.evaluate("(id) => document.getElementById(id).querySelector('.vbtn[data-view=\"proj\"]').click()", cid); await pg.wait_for_timeout(150)
        v2 = await pg.evaluate(PITCH, cid)
        bi = next((i for i, r in enumerate(m["xi"]["home"]["b"]) if r[2] is not None), None)
        await pg.evaluate("(id) => document.getElementById(id).querySelector('.vbtn[data-view=\"pitch\"]').click()", cid); await pg.wait_for_timeout(150)
        if bi is not None:
            await pg.evaluate("([id, i]) => document.getElementById(id).querySelector('.ptb[data-pk=\"h\"] [data-pb=\"' + i + '\"]').click()", [cid, bi]); await pg.wait_for_timeout(200)
            bs = await pg.evaluate("(id) => { var s = document.getElementById(id).querySelector('.ptsheet'); return {open: !s.hidden, sub: s.querySelector('.ptst small').textContent, pid: (s.querySelector('ul.col > li.pl') || {getAttribute(){}}).getAttribute('data-pid')}; }", cid)
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(120)
        else: bs = {"open": True, "sub": "on the bench", "pid": None}
        check(v2["view"] == "proj" and v2["cols"] and not v2["shown"] and bs["open"] and "on the bench" in bs["sub"] and (bi is None or bs["pid"] == str(m["xi"]["home"]["b"][bi][2])),
              f"{tag} {cid}: Projections brings the lists back and puts the pitch away; a substitute on the bench strip opens his row the same way")
        await pg.evaluate("(id) => { var c = document.getElementById(id); c.classList.remove('expanded'); c.removeAttribute('data-view'); }", cid)
    other = next((m for m in pre if not m.get("xi")), None)
    if other:
        await pg.evaluate("(id) => document.getElementById(id).querySelector('.hd').click()", other["key"]); await pg.wait_for_timeout(200)
        v = await pg.evaluate(PITCH, other["key"])
        check(v["view"] == "proj" and v["cols"] and not v["btn"] and not v["shown"], f"{tag} {other['key']}: a match with no eleven yet opens to its projections, as before, and shows no Line-ups button")
    check(not errs, f"{tag}: no script errors" + (f" - {errs[:2]}" if errs else ""))
    await ctx.close()
    return B


async def at_once(b, key):
    """the page's own check with ESPN, the clock set an hour before a kickoff"""
    B = board(key)
    if not B: return
    ids = XI.espn_ids(B); pre = [m for m in B["matches"] if m.get("state") == "pre" and m.get("espn") and not m.get("xi")]
    cand = [(m, espn_for(B, m, ids)) for m in pre]; cand = [(m, j) for m, j in cand if j]
    if not cand: check(True, f"{key}: no match without an eleven in this build to try the page's own check on (nothing to test)"); return
    html = open(os.path.join(ROOT, key, "index.html"), encoding="utf-8").read()
    named = lambda m: ids or len(re.findall(r'data-fn="', html[html.find(f'id="{m["key"]}"'):html.find('</section>', html.find(f'id="{m["key"]}"'))])) >= 22
    m, j = next(((m, j) for m, j in cand if named(m)), cand[0]); full = named(m)
    ko = int(dt.datetime.fromisoformat(m["ko"].replace("Z", "+00:00")).timestamp() * 1000)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    await ctx.add_init_script(f"window.__T = {ko - 60 * 60000}; Date.now = function(){{ return window.__T; }};")
    pg = await ctx.new_page(); errs = []; asked = []; reply = {"j": {"rosters": []}}
    pg.on("pageerror", lambda e: errs.append(str(e)))
    async def espn(route): asked.append(route.request.url); await route.fulfill(status=200, content_type="application/json", body=json.dumps(reply["j"]), headers={"access-control-allow-origin": "*"})
    await pg.route("**/site.api.espn.com/**", espn)
    await pg.goto(f"http://127.0.0.1:{PORT}/{key}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(900)
    cid = m["key"]; url = f"https://site.api.espn.com/apis/site/v2/sports/{XI.ESPN[key]}/summary?event={m['espn']}"
    near = [x for x in B["matches"] if x.get("state") == "pre" and x.get("espn") and -2 <= (dt.datetime.fromisoformat(x["ko"].replace("Z", "+00:00")).timestamp() * 1000 - (ko - 60 * 60000)) / 60000 <= 95]
    v = await pg.evaluate(PITCH, cid)
    check(sorted(set(asked)) == sorted(f"https://site.api.espn.com/apis/site/v2/sports/{XI.ESPN[key]}/summary?event={x['espn']}" for x in near) and url in asked and not v["btn"],
          f"{key} {cid}: an hour before kickoff the page asks ESPN about the {len(near)} match(es) inside 95 minutes and no other; ESPN has no eleven yet, so nothing changes")
    n0 = len(asked); await pg.evaluate("() => { window.__T += 30000; window.BSPitch.watch(); }"); await pg.wait_for_timeout(300)
    check(len(asked) == n0, f"{key} {cid}: half a minute later it has not asked again (a closed card is asked about every three minutes)")
    await pg.evaluate("(id) => document.getElementById(id).querySelector('.hd').click()", cid); await pg.wait_for_timeout(200)
    reply["j"] = j
    await pg.evaluate("() => { window.__T += 30000; window.BSPitch.watch(); }"); await pg.wait_for_timeout(500)
    v = await pg.evaluate(PITCH, cid)
    flat = [x for r in v["h"] + v["a"] for x in r]
    tags = await pg.evaluate("(id) => { var c = document.getElementById(id); return [c.querySelectorAll('.cols .pl .nm .t-p').length, c.querySelectorAll('.cols .pl .nm .t-d').length, !!c.querySelector('.vbtn[data-view=\"proj\"] .eplxi.now')]; }", cid)
    withv = sum(1 for x in flat if x["v"].endswith("%")); subs = sum(1 for r in j["rosters"] for x in r["roster"] if not x["starter"] and x["athlete"]["id"] != "nobody-here")
    check(len(asked) == n0 + 1 and asked[-1] == url and v["btn"] and v["def"] == "pitch" and len(flat) == 22 and [len(r) for r in v["h"]] == [1, 4, 2, 3, 1] and [len(r) for r in v["a"]] == [1, 3, 2, 4, 1] and v["src"] == ["fp", "fp"]
          and "read from ESPN just now" in v["note"] and tags[2] and (not full or (withv == 20 and tags[0] == 22 and tags[1] == subs)),
          f"{key} {cid}: with the card open it asks again a minute on; ESPN now has the elevens and the page draws them at once - the Line-ups button, 22 players in their 4-2-3-1s from the formation numbers, "
          + (f"all 20 outfield players tied to their rows ({'by ESPN id' if ids else 'by name'}), XI on the 22 rows and Bench on the {subs} substitutes the board knows" if full else f"{withv} tied to their rows by short name alone (this build's match is too far off for the rows to carry full names)")
          + ", and a note that it came from ESPN just now")
    await pg.evaluate("(id) => document.getElementById(id).querySelector('.vbtn[data-view=\"pitch\"]').click()", cid); await pg.wait_for_timeout(200)
    v = await pg.evaluate(PITCH, cid)
    check(v["view"] == "pitch" and v["shown"], f"{key} {cid}: the Line-ups button opens the pitch")
    if SHOTS: await (await pg.query_selector(f"#{cid}")).screenshot(path=os.path.join(SHOTS, f"pitch-{key}-from-espn.png"))
    n1 = len(asked); await pg.evaluate("() => { window.__T += 120000; window.BSPitch.watch(); }"); await pg.wait_for_timeout(300)
    check(len([u for u in asked[n1:] if u == url]) == 0, f"{key} {cid}: with the eleven on the page it does not ask again two minutes later")
    reply["j"] = espn_for(B, m, ids, detailed=True)
    await pg.evaluate("() => { window.__T += 200000; window.BSPitch.watch(); }"); await pg.wait_for_timeout(500)
    v = await pg.evaluate(PITCH, cid); n2 = len([u for u in asked if u == url])
    await pg.evaluate("() => { window.__T += 400000; window.BSPitch.watch(); }"); await pg.wait_for_timeout(300)
    check(v["src"] == ["espn", "espn"] and len([u for u in asked if u == url]) == n2, f"{key} {cid}: five minutes on it looks once more, takes ESPN's own drawing of the sides, and then leaves that match alone")
    check(not errs, f"{key}: no script errors in the page's own check" + (f" - {errs[:2]}" if errs else ""))
    await ctx.close()
    # nothing near: nothing asked
    ctx = await b.new_context(viewport={"width": 390, "height": 844})
    first = min(dt.datetime.fromisoformat(x["ko"].replace("Z", "+00:00")).timestamp() * 1000 for x in B["matches"] if x.get("state") == "pre")
    await ctx.add_init_script(f"window.__T = {int(first) - 4 * 3600000}; Date.now = function(){{ return window.__T; }};")
    pg = await ctx.new_page(); far = []
    async def none(route): far.append(route.request.url); await route.abort()
    await pg.route("**/site.api.espn.com/**", none)
    await pg.goto(f"http://127.0.0.1:{PORT}/{key}/", wait_until="domcontentloaded"); await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.BSPitch.watch()"); await pg.wait_for_timeout(200)
    check(far == [], f"{key}: four hours before the first kickoff the page asks ESPN nothing")
    await ctx.close()


async def builder(b, key):
    """the league's Parlay Builder: the same pitch as a game's first view, a player's markets in the sheet"""
    B = board(key)
    if not B or not os.path.exists(os.path.join(ROOT, key, "build", "index.html")): return
    ids = XI.espn_ids(B); pre = [m for m in B["matches"] if m.get("state") == "pre" and m.get("espn")]; with_xi = [m for m in pre if m.get("xi")]
    P = {(p["id"], p["match"]): p for p in B["players"]}
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    # a builder drops a game at its kickoff, so the clock is set 40 minutes before the first game that has an eleven (the board may be a little old)
    kos = [dt.datetime.fromisoformat(m["ko"].replace("Z", "+00:00")).timestamp() * 1000 for m in (with_xi or pre)]
    if kos: await ctx.add_init_script(f"window.__T = {int(min(kos)) - 40 * 60000}; Date.now = function(){{ return window.__T; }};")
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.route("**/site.api.espn.com/**", lambda r: r.abort())
    await pg.goto(f"http://127.0.0.1:{PORT}/{key}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(900)
    D = await pg.evaluate("() => ({games: window.__BLD.games.map(g => g.key), xi: window.__XI ? Object.keys(window.__XI.m) : null, ga: window.__BLD.markets.some(m => m[0] === 'ga')})")
    check(D["xi"] is not None and set(D["games"]) <= set(D["xi"]) and D["ga"], f"{key} builder: the page carries the line-up data for its {len(D['games'])} games, and To score or assist is one of its markets")
    GAME = """(k) => { var s = document.querySelector('.bgc[data-xi-id="' + k + '"]'); if(!s) return null; var vis = e => !!e && e.getClientRects().length > 0;
      return {open: s.classList.contains('open'), tabs: [].map.call(s.querySelectorAll('.gtabs button'), x => x.textContent + (x.classList.contains('on') ? '*' : '')),
        pp: [].map.call(s.querySelectorAll('.pp'), b => ({k: b.getAttribute('data-pk'), i: +b.getAttribute('data-pi'), n: b.querySelector('.pn').textContent, v: b.querySelector('.pv').textContent, clip: b.querySelector('.pn').scrollWidth > b.querySelector('.pn').clientWidth + 1})),
        list: vis(s.querySelector('.bpcl')), sw: document.documentElement.scrollWidth, iw: innerWidth}; }"""
    for m in with_xi[:2]:
        k = m["key"]
        await pg.evaluate("(k) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .bgh').click()", k); await pg.wait_for_timeout(250)
        g = await pg.evaluate(GAME, k)
        good = g and g["open"] and g["tabs"][:3] == ["Line-ups*", "Game lines", "Player legs"] and len(g["pp"]) == 22 and not g["list"] and g["sw"] <= g["iw"]; why = ""
        GKB = {"h": keeper_of(m["xi"]["home"], B.get("places")), "a": keeper_of(m["xi"]["away"], B.get("places"))}
        for x in (g or {}).get("pp") or []:
            r = m["xi"]["home" if x["k"] == "h" else "away"]["p"][x["i"]]; p = P.get((str(r[4]), m["id"])) if r[4] is not None else None
            wantv = "GK" if x["i"] in GKB[x["k"]] else (f"{XI.ga_pct(p)}%" if p and XI.ga_pct(p) is not None else "–")
            if x["v"] != wantv or x["clip"] or len(x["n"].split()) > 3: good = False; why = f"{r[0]}: {x['n']} {x['v']} (wanted {wantv})"
        check(good, f"{key} builder {k}: the game opens to its line-ups - 22 players, each with the same chance to score or assist his board row shows, names short enough to read" + (f" - {why}" if why else ""))
        side = m["xi"]["home"]; GKH = keeper_of(side, B.get("places")); idx = next((i for i, r in enumerate(side["p"]) if r[4] is not None and i not in GKH), None)
        if idx is not None:
            await pg.evaluate("([k, i]) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .half.h .pp[data-pi=\"' + i + '\"]').click()", [k, idx]); await pg.wait_for_timeout(300)
            s = await pg.evaluate("""(k) => { var s = document.querySelector('.bgc[data-xi-id="' + k + '"] .ptsheet'); if(!s) return null; var w = s.querySelector('.ptsw').getBoundingClientRect(), a = s.querySelector('[data-add]');
                var out = {open: !s.hidden, title: s.querySelector('.ptst b').textContent, boxes: [].map.call(s.querySelectorAll('.pb .mkt'), x => x.textContent), head: getComputedStyle(s.querySelector('.bpc > .pch')).display, top: Math.round(w.top), bottom: Math.round(w.bottom), vh: innerHeight,
                  est: (s.querySelector('.pb[data-m="ga"] .pbest') || {}).textContent || ''};
                a.click(); out.on = a.getAttribute('aria-pressed'); a.click(); out.off = a.getAttribute('aria-pressed');
                var rg = s.querySelector('.rng'); if(rg){ var bx = rg.closest('.pb'), was = bx.querySelector('.pbline').textContent; rg.value = String(+rg.value === +rg.max ? 0 : +rg.max); rg.dispatchEvent(new Event('input', {bubbles: true})); out.slid = bx.querySelector('.pbline').textContent !== was; } else out.slid = true;
                return out; }""", k)
            r = side["p"][idx]
            check(s and s["open"] and s["title"] == r[0] and "To score or assist" in s["boxes"] and len(s["boxes"]) >= 3 and s["head"] == "none" and s["on"] == "true" and s["off"] == "false" and s["slid"] and s["top"] >= 0 and s["bottom"] <= s["vh"] + 1
                  and "that price is not one we can read yet" in s["est"],
                  f"{key} builder {k}: tap {r[0]} and his markets open in a sheet - {', '.join((s or {}).get('boxes') or [])} - each with its Add (on and off) and a slider that moves its line; To score or assist says its FanDuel price cannot be read yet")
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(150)
        await pg.evaluate("(k) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .gtabs button[data-v=\"pl\"]').click()", k); await pg.wait_for_timeout(200)
        g2 = await pg.evaluate(GAME, k)
        await pg.evaluate("(k) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .gtabs button[data-v=\"xi\"]').click()", k); await pg.wait_for_timeout(200)
        g3 = await pg.evaluate(GAME, k)
        check(g2["tabs"][:3] == ["Line-ups", "Game lines", "Player legs*"] and g2["list"] and not g2["pp"] and len(g3["pp"]) == 22, f"{key} builder {k}: Player legs brings the lists, Line-ups the pitch again")
        if SHOTS and m is with_xi[0]: await (await pg.query_selector(f'.bgc[data-xi-id="{k}"]')).screenshot(path=os.path.join(SHOTS, f"builder-{key}.png"))
        await pg.evaluate("(k) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .bgh').click()", k); await pg.wait_for_timeout(150)
    other = next((m for m in pre if not m.get("xi") and m["key"] in D["games"]), None)
    if other:
        await pg.evaluate("(k) => document.querySelector('.bgc[data-xi-id=\"' + k + '\"] .bgh').click()", other["key"]); await pg.wait_for_timeout(250)
        g = await pg.evaluate(GAME, other["key"])
        check(g and g["open"] and "Line-ups" not in "".join(g["tabs"]) and g["list"] and not g["pp"], f"{key} builder {other['key']}: a game with no eleven yet opens to its player legs, as before, with no Line-ups tab")
    check(not errs, f"{key} builder: no script errors" + (f" - {errs[:2]}" if errs else ""))
    await ctx.close()
    # the builder's own check with ESPN
    cand = [(m, espn_for(B, m, ids)) for m in pre if not m.get("xi") and m["key"] in D["games"]]; cand = [(m, j) for m, j in cand if j]
    if not cand: return
    m, j = cand[0]; ko = int(dt.datetime.fromisoformat(m["ko"].replace("Z", "+00:00")).timestamp() * 1000)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    await ctx.add_init_script(f"window.__T = {ko - 60 * 60000}; Date.now = function(){{ return window.__T; }};")
    pg = await ctx.new_page(); errs = []; asked = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    async def espn(route): asked.append(route.request.url); await route.fulfill(status=200, content_type="application/json", body=json.dumps(j), headers={"access-control-allow-origin": "*"})
    await pg.route("**/site.api.espn.com/**", espn)
    await pg.goto(f"http://127.0.0.1:{PORT}/{key}/build/", wait_until="domcontentloaded"); await pg.wait_for_timeout(1000)
    await pg.evaluate("(k) => { var s = document.querySelector('.bgc[data-xi-id=\"' + k + '\"]'); if(!s.classList.contains('open')) s.querySelector('.bgh').click(); }", m["key"]); await pg.wait_for_timeout(300)
    g = await pg.evaluate(GAME, m["key"])
    check(any(u.endswith("event=" + str(m["espn"])) for u in asked) and g and g["tabs"][:1] == ["Line-ups*"] and len(g["pp"]) == 22 and sum(1 for x in g["pp"] if x["v"].endswith("%")) >= 16,
          f"{key} builder {m['key']}: an hour before kickoff the builder reads the eleven from ESPN itself and the game opens to it ({sum(1 for x in (g or {}).get('pp') or [] if x['v'].endswith('%'))} of 20 outfield players tied to their legs)")
    check(not errs, f"{key} builder: no script errors in its own check" + (f" - {errs[:2]}" if errs else ""))
    await ctx.close()


async def main():
    rules()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    if SHOTS: os.makedirs(SHOTS, exist_ok=True)
    seen = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for key in sport_nav.LEAGUE:
            B = await league(b, key)
            if B is None: continue
            seen += 1
            if any(m.get("xi") for m in B["matches"]):
                await league(b, key, phone=True, theme="dark"); await league(b, key, phone=False)
            await at_once(b, key)
            await builder(b, key)
        await b.close()
    if not seen: print("no soccer board in this build: the rules alone were checked")
    print(f"soccer pitch: {ok[0]} passed, {ok[1]} failed"); srv.shutdown(); sys.exit(1 if ok[1] else 0)


asyncio.run(main())
