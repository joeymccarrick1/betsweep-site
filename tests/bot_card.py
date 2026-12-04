#!/usr/bin/env python3
"""tests/bot_card.py - sweeper101's own card (12/4, owner: "How come our AI bot hasn't posted anything?").

bot_make.py (on the build's own data, when out/builder_data.json is beside the tests):
  every candidate leg passes the account's bar again (an over, low risk, not a losing zone, no matchup that hurts, not questionable, a
  FanDuel id; a ladder's upper rungs may carry "N/M this season" count flags), no passing / receiving leg in a bad-weather game, a ladder
  is one player and one market with rising lines, titles fit (60) and name the slot, takes fit (280) and say AI pick, the long shot's
  pool is -160 to +160 at or over FanDuel's price.
bot_post.auto_items (made-up card, so it does not depend on the week):
  a player on the live list is passed over for the next candidate; one player once a day; a weather warning stops only passing /
  receiving legs; posts go up at the day's time or two hours before the first kickoff, whichever is earlier, at once when that has
  passed, never after kickoff; a day more than 30 hours out waits; the long shot is one leg a game, 3 to 5 legs, +500 or longer; the
  Lounge line comes three minutes after the first post.
The built site: /data/bot-picks.json is there and reads (when SITE has it).
  SITE=<built site> python3 tests/bot_card.py
"""
import datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
SITE = os.environ.get("SITE") or os.path.join(HERE, "site")
import bot_make as BM, bot_post as BP
ok = [0, 0]
def check(c, what): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + what)
UTC = dt.timezone.utc
# ---- bot_make on the build's data
B = os.path.join(HERE, "out", "builder_data.json")
if os.path.exists(B):
    D = json.load(open(B)); L = {(l["pl"], l["m"], float(l["ln"])): l for l in D["legs"] if not l.get("gl")}
    wx = BM.bad_weather(os.path.join(HERE, "in"), D["week"])
    first_ko = min(g["ko"] for g in D["games"]); now = dt.datetime.fromtimestamp(first_ko / 1000, UTC) - dt.timedelta(days=4)
    P = BM.build(D, now=now)
    bad, ntake, nlad, nlong = [], 0, 0, 0
    for d in P["days"]:
        for slot in ("ladder", "moon", "upset"):
            for c in d["slots"][slot]:
                for i, r in enumerate(c["rows"]):
                    ntake += 1
                    if len(r["title"]) > 60 or len(r["take"]) > 280 or "AI pick" not in r["take"] or d["label"] not in r["title"]: bad.append(("text", r["title"]))
                    for lg in r["legs"]:
                        if slot == "upset": continue
                        l = L.get((lg["pl"], lg["m"], float(lg["ln"])))
                        if not l or not BM.ok_leg(l, D, stretch=(slot == "ladder" and i > 0), wx=wx): bad.append((slot, lg["pl"], lg["m"], lg["ln"]))
                if slot == "ladder":
                    nlad += 1; lns = [r["legs"][0]["ln"] for r in c["rows"]]; who = {(r["legs"][0]["pl"], r["legs"][0]["m"]) for r in c["rows"]}
                    if len(who) != 1 or lns != sorted(set(lns)) or not 2 <= len(lns) <= 3: bad.append(("ladder shape", who, lns))
        for l in d["slots"]["long"]:
            nlong += 1; x = L.get((l["pl"], l["m"], float(l["ln"])))
            if not x or not (-160 <= l["o"] <= 160) or l["e"] < 0 or not BM.ok_leg(x, D, wx=wx): bad.append(("long", l["pl"], l["m"], l["ln"]))
    check(not bad, f"every candidate passes the account's bar again ({ntake} posts, {nlad} ladders, {nlong} long-shot legs over {len(P['days'])} game days)" + (f": {bad[:4]}" if bad else ""))
    check(all(BM.HITRATE.match(t) for t in ("3/11 this season", "1/3 this season")) and not BM.HITRATE.match("Losing side"), "only the count flags are let off on a ladder's upper rungs")
else: print("note: no out/builder_data.json beside the tests - build check skipped")
# ---- the queue on a made-up card
T0 = dt.datetime(2026, 12, 6, 12, 0, tzinfo=UTC)          # Sunday 6 AM Central
ko1, ko2 = int(dt.datetime(2026, 12, 6, 18, 0, tzinfo=UTC).timestamp() * 1000), int(dt.datetime(2026, 12, 6, 21, 25, tzinfo=UTC).timestamp() * 1000)
def leg(pl, m, ln, o, g, ko, e=0.02): return {"k": f"{pl}|{m}|{round(ln)}", "pl": pl, "m": m, "ms": m, "ln": ln, "o": o, "g": g, "tm": "AAA", "opp": "BBB", "fd": {"m": "1.1", "s": "2"}, "gl": None, "ko": ko, "e": e, "p": 0.5}
def row(title, legs):
    return {"title": title, "take": "x. AI pick, not a lock.", "week": 13, "legs": legs, "fd_odds": 100,
            "first_ko": dt.datetime.fromtimestamp(min(l["ko"] for l in legs) / 1000, UTC).isoformat().replace("+00:00", "Z"),
            "last_ko": dt.datetime.fromtimestamp(max(l["ko"] for l in legs) / 1000, UTC).isoformat().replace("+00:00", "Z")}
def lad(pl, ko, day="Sunday"): return {"score": 1, "players": [pl], "markets": ["Receiving Yards"], "rows": [row(f"🪜 {day} Ladder · rung {i}", [leg(pl, "Receiving Yards", 50 + 10 * i, -150 + 100 * i, "G1", ko)]) for i in (1, 2, 3)]}
P = {"week": 13, "days": [{"day": "2026-12-06", "label": "Sunday", "post_at": "2026-12-06T16:00:00Z", "lounge": "🤖 Sunday's card is up.",
      "slots": {"ladder": [lad("Al Pha", ko1), lad("Bo Beta", ko2)],
                "moon": [{"score": 1, "players": ["Bo Beta"], "markets": ["Anytime TD"], "rows": [row("🌙 Sunday Moonshot", [leg("Bo Beta", "Anytime TD", 1, 300, "G2", ko2)])]},
                         {"score": 0.5, "players": ["Cy Gamma"], "markets": ["Anytime TD"], "rows": [row("🌙 Sunday Moonshot", [leg("Cy Gamma", "Anytime TD", 1, 250, "G3", ko2)])]}],
                "upset": [],
                "long": [leg("Al Pha", "Receptions", 4, 110, "G1", ko1), leg("Dee Delta", "Receiving Yards", 40, 120, "G1", ko1), leg("Ed Eps", "Receptions", 3, 130, "G4", ko2),
                         leg("Fi Phi", "Receiving Yards", 30, 140, "G5", ko2), leg("Gus Gam", "Passing Yards", 220, 100, "G6", ko2), leg("Hu Eta", "Receptions", 5, 150, "G7", ko2)]}},
     {"day": "2026-12-07", "label": "Monday", "post_at": "2026-12-07T16:00:00Z", "lounge": "🤖 Monday.", "slots": {"ladder": [lad("Ivy Iota", ko2 + 86400000, "Monday")], "moon": [], "upset": [], "long": []}}]}
IA = BP.auto_items(P, now=T0); I = [i for i in IA if i["at"] < "2026-12-07"]
posts = [i for i in I if i["kind"] == "post"]; titles = [i["row"]["title"] for i in posts]
check(titles[:3] == ["🪜 Sunday Ladder · rung 1", "🪜 Sunday Ladder · rung 2", "🪜 Sunday Ladder · rung 3"] and posts[0]["row"]["legs"][0]["pl"] == "Al Pha", "the best ladder goes up, a post a rung")
check(all(i["at"] == "2026-12-06T16:00:00Z" for i in posts), "posts go up at the day's time (10 AM Central) when the first kickoff is 2+ hours after it")
moon = [i for i in posts if "Moonshot" in i["row"]["title"]]
check(len(moon) == 1 and moon[0]["row"]["legs"][0]["pl"] == "Bo Beta", "the moonshot is its own best candidate")
lg = [i for i in posts if "Long Shot" in i["row"]["title"]]
check(len(lg) == 1 and 3 <= len(lg[0]["row"]["legs"]) <= 5 and len({l["g"] for l in lg[0]["row"]["legs"]}) == len(lg[0]["row"]["legs"]) and lg[0]["row"]["fd_odds"] >= 500,
      "the long shot: one leg a game, 3 to 5 legs, +500 or longer")
check(not ({"Al Pha", "Bo Beta"} & {l["pl"] for l in lg[0]["row"]["legs"]}) and "e" not in lg[0]["row"]["legs"][0], "one player once a day (the ladder and moonshot players stay out of the long shot); the pool's numbers are not posted")
mon = [i for i in IA if i["kind"] == "post" and "Monday" in i["row"]["title"]]
check(len(mon) == 3 and all(i["at"] == "2026-12-07T16:00:00Z" for i in mon), "the next game day within 30 hours is queued for its own time (Monday 10 AM Central)")
check(not BP.auto_items(P, now=dt.datetime(2026, 12, 5, 8, 0, tzinfo=UTC)), "a day more than 30 hours out waits (Saturday 2 AM: neither Sunday nor Monday)")
lo = [i for i in I if i["kind"] == "lounge"]
check(len(lo) == 1 and lo[0]["at"] == "2026-12-06T16:03:00Z", "the Lounge line comes three minutes after the first post")
I2 = BP.auto_items(P, hurt={BP.norm("Al Pha")}, now=T0); p2 = [i for i in I2 if i["kind"] == "post" and "Sunday" in i["row"]["title"]]
check(p2[0]["row"]["legs"][0]["pl"] == "Bo Beta" and [i["row"]["legs"][0]["pl"] for i in p2 if "Moonshot" in i["row"]["title"]] == ["Cy Gamma"],
      "a player on the live list is passed over: the next ladder, and the moonshot moves on because that player is now the ladder")
I3 = BP.auto_items(P, wx={BP.norm("Al Pha"), BP.norm("Cy Gamma")}, now=T0); p3 = [i for i in I3 if i["kind"] == "post" and "Sunday" in i["row"]["title"]]
check(p3[0]["row"]["legs"][0]["pl"] == "Bo Beta" and [i["row"]["legs"][0]["pl"] for i in p3 if "Moonshot" in i["row"]["title"]] == ["Cy Gamma"],
      "a weather warning stops receiving legs (Al Pha's ladder) but not an anytime TD (Cy Gamma's moonshot); Bo Beta is the ladder")
late = dt.datetime(2026, 12, 6, 17, 45, tzinfo=UTC)
I4 = BP.auto_items(P, now=late); p4 = [i for i in I4 if i["kind"] == "post" and "Sunday" in i["row"]["title"]]
check(p4 and p4[0]["row"]["legs"][0]["pl"] == "Bo Beta" and all(BP._t(i["at"]) == late for i in p4), "after the day's time: at once, and never a slip whose first leg kicks off within 20 minutes")
P5 = json.loads(json.dumps(P)); P5["days"][0]["post_at"] = "2026-12-06T23:00:00Z"
I5 = [i for i in BP.auto_items(P5, now=T0) if i["at"] < "2026-12-07"]
check(all(BP._t(i["at"]) <= BP._t(i["row"]["first_ko"]) - dt.timedelta(hours=2) for i in I5 if i["kind"] == "post"), "never later than two hours before the slip's first kickoff")
# ---- the built site
f = os.path.join(SITE, "data", "bot-picks.json")
if os.path.exists(f):
    Q = json.load(open(f)); check(isinstance(Q.get("days"), list) and Q.get("week"), f"/data/bot-picks.json reads (week {Q.get('week')}, {len(Q['days'])} game day(s) ahead)")
else: print(f"note: no data/bot-picks.json under {SITE} - skipped")
print(f"bot_card: {ok[0]} passed, {ok[1]} failed")
sys.exit(1 if ok[1] else 0)
