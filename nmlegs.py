#!/usr/bin/env python3
"""nmlegs.py - FanDuel legs the model has no projection for, shown at FanDuel's own price ("no model read").

Owner 12/5 4:07 PM, asked whether the builder should show them: "Yes we'll want them. These are situational players who could get
yards based off their opportunity. Restrepo probably playin a bit more with Dike on IR and Wandale out."

Which legs. A Leg Board row with a FanDuel price and no model % (the sheet projects 0 for the player - "NO MODEL % - CHECK ROLE" - or
does not know the name - "CHECK NAME / MARKET"), and the rest of that player's FanDuel ladder in the same markets from the FanDuel
Links tab, inside the odds window the Leg Board's own pull keeps (-350 to +260; an anytime TD at any price, as the model's own TD legs).
A player FanDuel prices who has no Leg Board row and no model leg at all gets his ladder the same way. Never a team defense, a player
ruled out, a First TD or a 2+ / 3+ TD leg, or a row the newest FanDuel pull no longer carries (more than 26 hours older, as /status/).

What they carry. The FanDuel price (p = the book's implied chance, so a slip that holds one is priced as FanDuel prices that leg),
edge 0, no projection, and every flag the flags engine has for the player - the opportunity notes ("Steps into vacated work: out
this week - Chimere Dike, Wan'Dale Robinson", "Room thinned: next man up") are the reason to look at these legs at all - plus one
"No model read" flag. That flag is in sweep.HARD_RISK, so the leg is at least "Some risk" whatever its other flags, and its text is in
the leg's warning (w), so the clean filter, the quick slips, the Daily Sweep, "Build me a +N" and the market strip all leave it out.

Where they go. Not into builder_data.json's "legs" - every generator that picks, grades or records a model leg reads that list - but
into its own key ("nm"), which the builder page, the Game Desk, the Live page and the betslip files merge back in, so a reader can
add one, track it and grade it like any other leg.

Team. The Leg Board row's team when it has one; otherwise the boards, the projection tabs, then the season roster (in/roster_2026.csv),
and only a team playing in the row's game counts. The name the leg carries is the model's or the roster's when FanDuel spells it
differently ("Greg Desrosiers Jr." is the roster's "Gregory Desrosiers"), as the new-market legs do, so the flags, the game log and
the graders find him.
"""
import csv, os, re, unicodedata, datetime as _dt

MARKETS = ("Receiving Yards", "Receptions", "Rushing Yards", "Rush + Rec Yards", "Longest Reception", "Passing Yards", "Anytime TD")
WINDOW = (-350, 260)
NOTE = ("No model read: the model has no projection for him this week (a small or new role, or a name the sheet does not match), "
        "so there is no model chance or edge - this is FanDuel's price as posted. Play it on the opportunity, not on the model.")


def fold(x):
    """name key that also folds accents ("Estimé" = "Estime"), suffixes and punctuation"""
    x = unicodedata.normalize("NFKD", str(x or "")).encode("ascii", "ignore").decode()
    x = re.sub(r"[.'`]", "", x).strip(); x = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", x, flags=re.I)
    return re.sub(r"\s+", " ", x).lower().strip()


def imp(o):
    return 100.0 / (o + 100.0) if o > 0 else -o / (-o + 100.0)


def num(x):
    try: return float(str(x).replace("%", "").replace("+", "").replace(",", ""))
    except Exception: return None


def roster(in_dir):
    """fold(name) -> [(full name, team, pos, week)], newest week first; first-name-initial key for the "Greg" / "Gregory" case"""
    by, lastk = {}, {}
    try:
        with open(os.path.join(in_dir, "roster_2026.csv"), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                n = r.get("full_name") or ""; t = (r.get("team") or "").strip(); p = (r.get("position") or "").strip()
                if not n or not t: continue
                try: w = int(float(r.get("week") or 0))
                except Exception: w = 0
                by.setdefault(fold(n), []).append((n, t, p, w))
                fn, ln = fold(r.get("first_name") or n.split(" ")[0]), fold(r.get("last_name") or n.split(" ")[-1])
                if fn and ln: lastk.setdefault((ln, fn[:3]), []).append((n, t, p, w))
    except Exception:
        pass
    for d in (by, lastk):
        for k in d: d[k].sort(key=lambda x: -x[3])
    return by, lastk


def resolve(name, teams, team_of, pos_of, proj, ros):
    """(model or roster name, team, pos) for a FanDuel name, with the team one of `teams`; None when no source puts him in this game"""
    fn = fold(name)
    for n, t in team_of.items():                                          # the boards (this week's projected players)
        if fold(n) == fn and t in teams: return n, t, pos_of.get(n, "")
    for n, (t, p) in proj.items():                                        # the projection tabs
        if fold(n) == fn and t in teams: return n, t, p
    by, lastk = ros
    for n, t, p, _w in by.get(fn, []):                                    # the season roster, his newest week first
        if t in teams: return n, t, p
    parts = fn.split(" ")
    if len(parts) >= 2:                                                   # "Greg Desrosiers" = "Gregory Desrosiers": same last name, team and
        for n, t, p, _w in lastk.get((parts[-1], parts[0][:3]), []):     # first three letters of the first name
            if t in teams: return n, t, p
    return None


def game_teams(game_txt, games):
    """the two team codes of the game a FanDuel row names ("Washington Commanders @ Tennessee Titans")"""
    s = str(game_txt or "")
    for g in games:
        if g.get("na") and g.get("nb") and g["na"] in s and g["nb"] in s: return (g["a"], g["b"]), g
    return None, None


def two_way(in_dir, week):
    """fold(name) -> (team, defense share, [offense shares], [offense snaps]) over his last four games before this week, for players who
    play both ways (owner 12/5: "Hunter is a CB but is a 2 way player. He also plays wr some"): 30%+ of the defense's snaps on average
    and some offensive snaps (nflverse snap counts)"""
    by = {}
    try:
        with open(os.path.join(in_dir, "snap_counts_2026.csv"), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("game_type", "REG") != "REG": continue
                try: w = int(float(r["week"]))
                except Exception: continue
                if w >= week: continue
                by.setdefault(fold(r.get("player")), []).append((w, r.get("team") or "", num(r.get("offense_pct")) or 0.0, num(r.get("defense_pct")) or 0.0, int(num(r.get("offense_snaps")) or 0)))
    except Exception:
        return {}
    out = {}
    for k, v in by.items():
        v = sorted(v)[-4:]
        d = sum(x[3] for x in v) / len(v)
        if d >= 0.3 and any(x[4] > 0 for x in v): out[k] = (v[-1][1], d, [x[2] for x in v], [x[4] for x in v])
    return out


def own_flag(f, name):
    """a flag that names the player himself as his own teammate - the sheet spells him two ways ("Audric Estime" / "Audric Estimé")"""
    txt = fold(f[2] if len(f) > 2 else "")
    return "teammate" in txt and fold(name) in txt


def nflverse_log(in_dir, week, names):
    """game-log rows (the shape build_builder's GL uses) from the nflverse weekly file for players the sheet's log does not carry"""
    out = {}
    want = {fold(n): n for n in names}
    try:
        with open(os.path.join(in_dir, "stats_player_week_2026.csv"), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("season_type") != "REG": continue
                n = want.get(fold(r.get("player_display_name")))
                if not n: continue
                try: w = int(float(r["week"]))
                except Exception: continue
                if w >= week: continue
                g = lambda c: num(r.get(c)) or 0.0
                out.setdefault(n, []).append({"w": w, "opp": r.get("opponent_team") or "", "pass": g("passing_yards"), "rush": g("rushing_yards"),
                                              "rec": g("receptions"), "recy": g("receiving_yards"), "long": None,
                                              "rr": g("rushing_yards") + g("receiving_yards"), "td": g("rushing_tds") + g("receiving_tds")})
    except Exception:
        return {}
    return {n: sorted(v, key=lambda x: -x["w"]) for n, v in out.items()}


def _ct(x):
    try: return _dt.datetime.strptime(str(x).strip(), "%Y-%m-%d %H:%M")
    except Exception: return None


def fname(week): return f"nmlegs-w{int(week)}.json"


def freeze(legs, C):
    """FanDuel stops pricing a leg at kickoff, so a build during the games no longer sees it. A price-only leg of a game that has kicked
    off keeps its last pre-kickoff copy (data/nmlegs-w<W>.json; the published copy, BS_SITE, read first - as projtrail.py), marked
    "fz", so a slip that holds it is still tracked and graded on the Live page. Returns legs plus the frozen ones; writes the file."""
    import json as _json, time as _time
    week, out_dir = C["week"], C.get("out_dir")
    if not out_dir: return legs
    now = C.get("now_ms") or _time.time() * 1000
    ko = {g["gid"]: (g.get("ko") or 0) for g in C["games"]}
    site = [os.path.join(os.environ["BS_SITE"], "data", fname(week))] if os.environ.get("BS_SITE") else []
    prev = []
    for p in site + [os.path.join(out_dir, "data", fname(week))]:
        try:
            d = _json.load(open(p, encoding="utf-8"))
            if int(d.get("week") or 0) == int(week) and isinstance(d.get("legs"), list): prev = d["legs"]; break
        except Exception:
            pass
    key = lambda l: f'{l["pl"]}|{l["m"]}|{int(float(l.get("ln") or 1) + 0.5)}'
    have = {key(l) for l in legs}
    out = list(legs)
    for l in prev:
        k = key(l)
        if k in have or not (ko.get(l.get("g")) and ko[l["g"]] <= now): continue      # still priced, or its game not under way: today's copy rules
        if (fold(l.get("pl")), l.get("m")) in C["model_pm"]: continue
        x = dict(l); x["fz"] = 1; out.append(x); have.add(k)
    try:
        os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
        keep = [{k: v for k, v in l.items() if k != "i"} for l in out]
        _json.dump({"week": int(week), "legs": keep}, open(os.path.join(out_dir, "data", fname(week)), "w"), separators=(",", ":"))
    except Exception:
        pass
    return out


def build(C):
    """C: a dict of the builder's context (see build_builder.py). Returns (legs, logs): the price-only legs, numbered from C['start'],
    and game logs for their players the sheet's log does not carry."""
    games, gid_of, out_now = C["games"], C["gid"], C["out_now"]
    have_pl = {fold(n) for n in C["model_players"]}
    ros = roster(C["in_dir"])
    TW = two_way(C["in_dir"], C["week"])
    seen, legs = set(), []
    lb = {}                                                               # the Leg Board's own rows: (fold name, market) -> (avg, games, status)

    def add(fd_name, mk, ln, odds, row_team, game_txt, avg=None, n=None, status=""):
        if mk not in MARKETS or odds is None or ln is None: return
        if "defense" in str(fd_name).lower(): return
        if mk != "Anytime TD" and not (WINDOW[0] <= odds <= WINDOW[1]): return
        teams, g = game_teams(game_txt, games)
        if row_team and row_team in gid_of: teams = teams or (row_team,); g = g or next((x for x in games if row_team in (x["a"], x["b"])), None)
        if not teams or not g: return
        if row_team and row_team in teams:
            nm_ = resolve(fd_name, (row_team,), C["team_of"], C["pos_of"], C["proj"], ros) or (fd_name, row_team, C["pos_of"].get(fd_name, ""))
        else:
            nm_ = resolve(fd_name, teams, C["team_of"], C["pos_of"], C["proj"], ros)
        if not nm_: return
        name, team, pos = nm_
        if pos not in ("QB", "RB", "WR", "TE"): pos = C["pos_of"].get(name) or ("RB" if mk == "Rushing Yards" else "QB" if mk == "Passing Yards" else "WR")
        if fold(name) in out_now or fold(fd_name) in out_now or str(status).upper() in ("OUT", "BYE"): return
        gid = gid_of.get(team)
        if not gid: return
        opp = g["b"] if g["a"] == team else g["a"]
        if (fold(name), mk) in C["model_pm"] or (fold(fd_name), mk) in C["model_pm"]: return   # the model prices this market for him
        k = (fold(name), mk, ln)
        if k in seen: return
        seen.add(k)
        bk = imp(odds)
        try: fl = [f for f in C["leg_flags"](name, mk, ln, team, opp) if not own_flag(f, name)]
        except Exception: fl = []
        pf = C["pf"]
        if name in pf: pf[name] = [f for f in pf[name] if not own_flag(f, name)]
        fh = C["line_flags"](fl, name) + [["watch", "No model read", NOTE]]
        tw = TW.get(fold(name))
        if tw:
            fh.append(["info", "Two-way player", f"Plays both ways for {tw[0]}: {tw[1]:.0%} of the defense's snaps and {min(tw[2]):.0%}-{max(tw[2]):.0%} of the offense's "
                       f"over his last {len(tw[2])} games ({', '.join(str(x) for x in tw[3])} offensive snaps), so his offensive role is part-time."])
        bad = [f[2] for f in fl if f[0] == "bad"]
        sk = C["stat_key"].get(mk, "")
        a0, n0 = (avg, n) if (avg is not None or n is not None) else (lb.get((fold(fd_name), mk)) or lb.get((fold(name), mk)) or (None, None, ""))[:2]
        sn = C["projsn"].get(name) or {}
        leg = {"i": None, "pl": name, "pos": pos, "tm": team, "opp": opp, "g": gid, "m": mk, "ms": C["short"].get(mk, mk), "ln": ln, "o": int(odds),
               "p": round(bk, 4), "bk": round(bk, 4), "e": 0.0, "w": "; ".join(bad + ["No model read"]), "fh": fh, "proj": None, "avg": a0, "n": n0,
               "c": f"{pos}_{C['code_of'].get(mk, '')}" if pos and C["code_of"].get(mk) else "",
               "gd": C["gameday"].get(name.lower(), "") or C["gameday"].get(str(fd_name).lower(), ""),
               "fd": C["links"].get(f"{C['normname'](fd_name)}|{mk}|{int(ln)}"), "dr": C["dranks"](pos, opp, mk), "sk": sk, "nm": 1,
               "sn": sn.get("proj"), "sn3": sn.get("l3"), "snw": sn.get("why") or ""}
        try:
            leg["or"] = C["oranks"](pos, team, mk); leg["rc"] = C["rank_col"](pos, mk)
        except Exception:
            pass
        legs.append(leg)

    # 1) the Leg Board's rows with a price and no model %
    for r in C["nm_rows"]:
        r = list(r) + [""] * (18 - len(r))
        lb.setdefault((fold(r[0]), r[1]), (num(r[8]), num(r[9]), r[6]))
    for r in C["nm_rows"]:
        r = list(r) + [""] * (18 - len(r))
        add(r[0], r[1], num(r[2]), num(r[3]), (r[4] or "").strip(), r[16], num(r[8]), num(r[9]), r[6])
    # 2) the rest of the FanDuel ladder for those players, and players FanDuel prices with yards or catch props who have no Leg Board row
    #    and no model leg at all (touchdown-only players are left out: FanDuel posts an anytime TD for most of a roster)
    links = C["links_rows"]
    if links:
        H = {c: i for i, c in enumerate(links[0])}
        cP, cM, cL, cO, cG = H.get("Player", 1), H.get("Market", 2), H.get("Alt line (X+)", 3), H.get("FanDuel odds", 7), H.get("Game", 8)
        stamps = [_ct(r[H["Updated"]]) for r in links[1:] if "Updated" in H and len(r) > H["Updated"]]
        top = max([s_ for s_ in stamps if s_], default=None)
        nm_names = {fold(r[0]) for r in C["nm_rows"] if r and r[0]}
        on_boards = {fold(x) for x in C["team_of"]}
        rows = {}
        for r in links[1:]:
            if len(r) <= cG: continue
            mk = str(r[cM]).strip()
            if mk not in MARKETS: continue
            t = _ct(r[H["Updated"]]) if "Updated" in H and len(r) > H["Updated"] else None
            if top and t and (top - t).total_seconds() > 26 * 3600: continue      # a row the newest pull no longer carries
            rows.setdefault(fold(r[cP]), []).append(r)
        for f, rs in rows.items():
            if f not in nm_names:
                if f in have_pl or f in on_boards: continue                           # the model's player: his ladder is the model's
                if not any(str(r[cM]).strip() != "Anytime TD" and num(r[cO]) is not None and WINDOW[0] <= num(r[cO]) <= WINDOW[1] for r in rs): continue
            st = next((v[2] for (n_, m_), v in lb.items() if n_ == f), "")
            for r in rs:
                mk = str(r[cM]).strip()
                add(r[cP], mk, num(r[cL]) if mk != "Anytime TD" else 1.0, num(r[cO]), "", r[cG], status=st)
    legs = freeze(legs, C)
    start = C["start"]
    legs.sort(key=lambda l: (l["g"], l["pl"], l["m"], l["ln"]))
    for k, l in enumerate(legs): l["i"] = start + k
    need = sorted({l["pl"] for l in legs if l["pl"] not in C["gl"]})
    logs = nflverse_log(C["in_dir"], C["week"], need) if need else {}
    return legs, logs
