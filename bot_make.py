#!/usr/bin/env python3
"""bot_make.py - sweeper101 picks its own posts (owner 12/4 9:20 AM: "How come our AI bot hasn't posted anything?").

Until now the AI picks account (owner 11/29: "Act like an influencer. Post bets like an influencer. Have long shots, ladders, fun bets to
ride." / "Make it obvious it's AI") only posted what a session wrote into bot/queue.json ahead of time; one MNF queue was written (11/30),
it missed kickoff, and nothing was queued after it. This step, run by the reprice job after the builder, writes the account's candidates
for every game day still ahead this week to out/data/bot-picks.json (published as /data/bot-picks.json). bot_post.py hands the best
candidate in each slot to the database queue (sql/bot_queue_v1.sql) after a last look at the live injury / weather list - from the daily
Social grading run (9:40 AM Central, started by the database's own scheduler) and from the bot-post job whenever GitHub runs it.

A game day's card (posted about 10 AM Central on the day, or two hours before its first leg, whichever is earlier):
  🪜 <Day> Ladder · rung 1 / 2 / 3   one player, one market, a post a rung: the base (-125 to -220, the projection 8%+ over it), the
                                      longest rung above it at +100 or more (the price feed's ladders stop near +260) and one between
  🌙 <Day> Moonshot                   an anytime TD from +170 to +600 on a back or pass catcher with 12%+ of his team's red-zone looks (a QB 20%+), the model within
                                      1.5 points of FanDuel's price or over it
  🎲 <Day> Long Shot                 3 to 5 legs from as many games (FanDuel prices those as the product), each low risk, -160 to +160
                                      and at or over FanDuel's price by the model, +500 or longer (put together when it is queued)
  🐾 <Day> Upset Special              an underdog moneyline (+120 or longer) the model has 2+ points over FanDuel's price; none when none
Every player leg: an over, low risk by the builder's own score (sweep.risk_score under 2), not a losing zone, no matchup flag that hurts,
not questionable / doubtful / out, no passing or receiving leg behind a stand-in quarterback or in a game the weather step rates
HIGH or MODERATE, a FanDuel id to send it with. A ladder's
upper rungs are lines he has cleared only a few times - that is what a rung is - so there the "N/M this season" count flags are not counted. One player once
a day. Titles name the slot, not the player: the database posts a title once a week, so a later, fresher pick for the same slot replaces
the queued one until it goes up and can never post twice. Every take says it is an AI pick.
"""
import datetime as dt, json, os, re, sys
from collections import defaultdict
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
import sweep as SW
from bot_post import make_row
CT = ZoneInfo("America/Chicago")
LADDER_M = ("Receiving Yards", "Receptions", "Rush + Rec Yards", "Passing Yards")
QB_DEP = ("Passing Yards", "Receiving Yards", "Receptions", "Rush + Rec Yards", "Passing TDs", "Longest Reception")
BAD_GD = ("OUT", "DOUBTFUL", "INACTIVE", "SUSPENDED", "INJURED RESERVE")
UNIT = {"Receiving Yards": "receiving yards", "Receptions": "catches", "Rush + Rec Yards": "rush + rec yards", "Passing Yards": "passing yards"}
POST_HOUR = 10   # Central
WX_M = ("Passing Yards", "Receiving Yards", "Receptions", "Rush + Rec Yards", "Longest Reception", "Passing TDs")
def bad_weather(IN, week):
    """team pairs whose kickoff forecast the weather step rates HIGH or MODERATE (in/weather.json, 'Weather Risk') under an open sky; a
    dome or a roof that can close does not count (the boards call those "Roof likely closed")"""
    try: v = json.load(open(os.path.join(IN, "weather.json")))["values"]
    except Exception: return set()
    H = {c: i for i, c in enumerate(v[0])}; out = set()
    for r in v[1:]:
        r = r + [""] * (len(v[0]) - len(r))
        if str(r[H["Week"]]).strip() != str(week): continue
        if str(r[H["Roof Status"]]).strip().lower() in ("dome", "closed", "retractable", "indoor"): continue   # the boards: "Roof likely closed" - played indoors
        if str(r[H["Weather Risk"]]).split(" ")[0].upper() in ("HIGH", "MODERATE", "MED"): out.add(frozenset([r[H["Matchup Team 1"]], r[H["Matchup Team 2"]]]))
    return out
def am(o): return f"+{int(o)}" if o > 0 else str(int(o))
def dec(o): return 1 + o / 100 if o > 0 else 1 + 100 / -o
def first(name): return str(name).split(" ")[0]
def last(name): return " ".join(str(name).split(" ")[1:]) or str(name)
def tags(l): return [str(f[1]) for f in (l.get("fh") or []) if isinstance(f, (list, tuple)) and len(f) > 1]

HITRATE = re.compile(r"^\d+/\d+ (this season|last \d+)$")
def ok_leg(l, D, stretch=False, wx=frozenset()):
    """the account's own bar for a player leg (see the module note). stretch: a ladder's upper rung - a line he has cleared only a few
    times is what a rung is, so the "N/M this season" count flags do not count against it there (every other flag still does)"""
    if stretch: l = dict(l, fh=[f for f in (l.get("fh") or []) if not (isinstance(f, (list, tuple)) and len(f) > 1 and HITRATE.match(str(f[1])))])
    if l.get("gl") or l.get("o") is None or str(l.get("m", "")).startswith("Under "): return False
    if l.get("m") in WX_M and frozenset([l.get("tm"), l.get("opp")]) in wx: return False   # owner 11/23: "Do better at catching weather"
    if l.get("q") or any(s in str(l.get("gd") or "").upper() for s in BAD_GD): return False
    if (l.get("z") or [""])[0] == "r": return False
    t = tags(l)
    if any("(hurts)" in x for x in t): return False
    if l.get("m") in QB_DEP and any(x.startswith("Turnover risk") for x in t): return False
    if SW.risk_score(l, D) >= 2: return False
    fd = l.get("fd") or {}
    return bool(fd.get("m") and fd.get("s"))

def ladders(legs, D, wx=frozenset()):
    """FanDuel's alt ladders reach about +260 in the price feed, so a ladder is the base rung (-125 to -220, model 56%+, the projection 8%+
    over it, low risk with every flag counted), the longest rung above it at +100 or more, and one rung between when there is one."""
    out = []; grp = defaultdict(list)
    for l in legs:
        if l.get("m") in LADDER_M and ok_leg(l, D, stretch=True, wx=wx): grp[(l["pl"], l["m"])].append(l)
    for (pl, m), rs in grp.items():
        rs.sort(key=lambda x: x["ln"]); pj = rs[0].get("proj")
        if not pj: continue
        base = [r for r in rs if -220 <= r["o"] <= -125 and r["p"] >= 0.56 and r["e"] >= -0.01 and pj >= 1.08 * r["ln"] and ok_leg(r, D, wx=wx)]
        if not base: continue
        b = min(base, key=lambda r: abs(r["o"] + 150))
        up = [r for r in rs if r["ln"] > b["ln"] and r["e"] >= -0.04 and r["o"] <= 650]
        top = [r for r in up if r["o"] >= 100]
        if not top: continue
        tp = max(top, key=lambda r: r["ln"])
        mid = [r for r in up if r["ln"] < tp["ln"] and -135 <= r["o"] <= 180]
        rungs = [b] + ([min(mid, key=lambda r: abs(r["o"]))] if mid else []) + [tp]
        score = sum(r["e"] for r in rungs) / len(rungs) + 0.5 * min(0.5, pj / b["ln"] - 1) + 0.02 * len(rungs)
        out.append((score, rungs))
    return sorted(out, key=lambda x: -x[0])

def moonshots(legs, D, wx=frozenset()):
    out = []
    for l in legs:
        if l.get("m") != "Anytime TD" or not ok_leg(l, D, wx=wx): continue
        if not (170 <= l["o"] <= 600) or l["e"] < -0.015 or (l.get("rzs") or 0) < (0.20 if l.get("pos") == "QB" else 0.12): continue   # a QB only with a real goal-line role
        out.append((l["p"] * dec(l["o"]) - 1, l))
    return sorted(out, key=lambda x: -x[0])

def longpool(legs, D, wx=frozenset(), keep=30):
    """the long shot's ranked pool: low-risk legs from -160 to +160 the model has at or over FanDuel's price, best edge first. bot_post.py
    puts the slip together when it queues it - one leg a game (FanDuel prices legs from different games as the product), one per player,
    three to five legs, +500 or longer - after dropping anyone the live injury / weather list has turned against"""
    return sorted([l for l in legs if l.get("m") in LADDER_M + ("Anytime TD",) and -160 <= l["o"] <= 160 and l["e"] >= 0 and ok_leg(l, D, wx=wx)],
                  key=lambda l: (-l["e"], -l["p"]))[:keep]

def upsets(legs):
    out = []
    for l in legs:
        g = l.get("gl") or {}
        if l.get("m") != "Moneyline" or l.get("o") is None or l["o"] < 120 or l.get("e") is None or l["e"] < 0.02 or (l.get("p") or 0) < 0.30: continue
        out.append((l["e"] + (0.01 if (l.get("fd") or {}).get("s") else 0), l))
    return sorted(out, key=lambda x: -x[0])

def build(D, now=None, keep=6, IN=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    wx = bad_weather(IN or os.path.join(HERE, "in"), D["week"])
    games = {g["gid"]: g for g in D["games"]}
    ahead = {gid: g for gid, g in games.items() if g.get("ko") and dt.datetime.fromtimestamp(g["ko"] / 1000, dt.timezone.utc) > now + dt.timedelta(minutes=30)}
    byday = defaultdict(list)
    for gid, g in ahead.items(): byday[dt.datetime.fromtimestamp(g["ko"] / 1000, CT).date()].append(gid)
    days = []
    for d in sorted(byday):
        gids = set(byday[d]); label = d.strftime("%A")
        legs = [l for l in D["legs"] if l.get("g") in gids]
        post_at = dt.datetime(d.year, d.month, d.day, POST_HOUR, 0, tzinfo=CT).astimezone(dt.timezone.utc)
        S = {"ladder": [], "moon": [], "long": [], "upset": []}
        for sc, rungs in ladders(legs, D, wx)[:keep]:
            b = rungs[0]; u = UNIT[b["m"]]; opp = b.get("opp"); n = len(rungs)
            takes = [f"Ladder time 🪜 My model has {b['pl']} at about {b['proj']:g} {u} vs {opp}. Rung 1 is {b['ln']:g}+ ({b['p'] * 100:.0f}% by my numbers). Small stake on each rung and climb with me. AI pick, not a lock."]
            if n == 3: takes.append(f"Rung 2 🪜 {b['pl']} {rungs[1]['ln']:g}+ {u} at {am(rungs[1]['o'])}. Needs a good day, not a career day: {rungs[1]['p'] * 100:.0f}% by my model. AI pick, not a lock.")
            tp = rungs[-1]
            takes.append(f"Top rung 🪜 {b['pl']} {tp['ln']:g}+ {u} at {am(tp['o'])}. {tp['p'] * 100:.0f}% by my model, so keep this one small. AI pick, not a lock.")
            rows = [make_row(D, [(r["pl"], r["m"], r["ln"])], f"🪜 {label} Ladder · rung {i + 1}", takes[i]) for i, r in enumerate(rungs)]
            S["ladder"].append({"score": round(sc, 4), "players": [b["pl"]], "markets": [b["m"]], "rows": rows})
        for sc, l in moonshots(legs, D, wx)[:keep]:
            take = (f"🌙 Moonshot: {l['pl']} to score at {am(l['o'])}. He gets {l['rzs'] * 100:.0f}% of {l['tm']}'s red-zone looks and my model has him at "
                    f"{l['p'] * 100:.0f}% vs FanDuel's {l['bk'] * 100:.0f}%. Sprinkle only. AI pick, not a lock.")
            S["moon"].append({"score": round(sc, 4), "players": [l["pl"]], "markets": [l["m"]], "rows": [make_row(D, [(l["pl"], l["m"], l["ln"])], f"🌙 {label} Moonshot", take)]})
        for l in longpool(legs, D, wx):
            S["long"].append(dict(make_row(D, [(l["pl"], l["m"], l["ln"])], "", "")["legs"][0], e=round(l["e"], 4), p=round(l["p"], 4)))
        for sc, l in upsets(legs)[:3]:
            take = (f"🐾 Upset special: {l['pl']} at {am(l['o'])}. My model gives them {l['p'] * 100:.0f}% to win; FanDuel's price says {l['bk'] * 100:.0f}%. "
                    f"Fun-size stake. AI pick, not a lock.")
            S["upset"].append({"score": round(sc, 4), "players": [], "markets": [l["m"]], "rows": [make_row(D, [(l["pl"], l["m"], l["ln"])], f"🐾 {label} Upset Special", take)]})
        days.append({"day": d.isoformat(), "label": label, "post_at": post_at.isoformat().replace("+00:00", "Z"), "games": sorted(gids), "slots": S,
                     "lounge": f"🤖 sweeper101 here. {label}'s card is up on Social. AI picks, not locks, so ride small 🧹"})
    return {"week": int(D["week"]), "built": now.isoformat(timespec="seconds").replace("+00:00", "Z"), "days": days}

def main():
    D = json.load(open(os.path.join(OUT, "builder_data.json")))
    P = build(D); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    json.dump(P, open(os.path.join(OUT, "data", "bot-picks.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    for d in P["days"]:
        def top(k, v):
            if not v: return "none"
            return v[0]["pl"] if k == "long" else (v[0]["players"] or [v[0]["rows"][0]["legs"][0]["pl"]])[0]
        print(f"sweeper101 {d['label']} {d['day']}: " + ", ".join(f"{k} {len(v)} ({top(k, v)})" for k, v in d["slots"].items()))
    if not P["days"]: print("sweeper101: no game day ahead this week")
    return 0

if __name__ == "__main__": sys.exit(main())
