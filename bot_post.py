"""bot_post.py - posts for BetSweep's AI picks account, sweeper101 (owner 11/29 11:42 PM: "Make an account on BetSweep and interact on socials
posting your favorite parlays. Act like an influencer. Post bets like an influencer. Have long shots, ladders, fun bets to ride." Then: "Make
it obvious it's AI but actually act like an influencer").

12/4 (owner: "How come our AI bot hasn't posted anything?"): the account also posts its own card now - bot_make.py writes the candidates on
every reprice (/data/bot-picks.json) and auto_queue() here picks per slot after a last look at the live injury / weather list. It runs from
this job and from the daily Social grading job (9:40 AM Central, started by the database's scheduler, so it happens every day).

The posts are written ahead of time into bot/queue.json (full Social rows plus a time to go up, and Lounge lines); the bot-post workflow runs
this every half hour and sends whatever is due through the database's feed_bot_post() / msg_bot_send() (sql/bot_v1.sql), which check the cron
secret and post as the account. The database refuses a slip once a leg has kicked off, and the same title in the same week is never posted
twice, so a run that repeats is harmless. The account carries an AI badge everywhere; every take is written in its own voice.

  python3 bot_post.py            what is due, and what it would send (no secret needed)
  python3 bot_post.py --write    send it (needs FEED_GRADE_SECRET in the environment; the value is never printed)
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(HERE, "bot", "queue.json")
# 12/4 (owner: "How come our AI bot hasn't posted anything?"): the account's own picks, written by bot_make.py on every reprice and published
PICKS_URLS = ("https://raw.githubusercontent.com/joeymccarrick1/betsweep-site/main/data/bot-picks.json", "https://betsweep.co/data/bot-picks.json")
WX_M = ("Passing Yards", "Receiving Yards", "Receptions", "Rush + Rec Yards", "Longest Reception", "Passing TDs")
AHEAD_H = 30          # queue a game day's card once its posting time is this close (re-queued until it goes up: the freshest pick wins)
LEAD_H = 2            # never later than this before the card's first kickoff


def norm(n):
    n = re.sub(r"[^a-z ]", "", str(n or "").lower()); n = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n)
    return re.sub(r"\s+", " ", n).strip()


def fetch_picks():
    for u in PICKS_URLS:
        try:
            with urllib.request.urlopen(urllib.request.Request(u + "?t=" + str(int(time.time())), headers={"User-Agent": "betsweep-bot"}), timeout=30) as r:
                return json.loads(r.read())
        except Exception as e: print(f"note: picks not read from {u.split('/')[2]}: {type(e).__name__}")
    return None


def live_risk(rest, week):
    """the live injury / note / weather list every page reads (public.risk_feed): (players to leave out, players under a weather warning)"""
    r = rest("risk_feed", {"select": "kind,player,players,level,week", "limit": 5000})
    if not r.get("ok"): print(f"note: live risk list not read (HTTP {r.get('status')}) - going with the build's"); return set(), set()
    hurt, wx = set(), set()
    for x in r.get("data") or []:
        if x.get("week") not in (None, week): continue
        if x.get("kind") == "weather": wx.update(norm(p) for p in (x.get("players") or [])); continue
        if x.get("player") and x.get("level") in ("block", "warn"): hurt.add(norm(x["player"]))
    return hurt, wx


def _iso(t): return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
def _t(s): return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
def _dec(o): return 1 + o / 100 if o > 0 else 1 + 100 / -o


def auto_items(P, hurt=frozenset(), wx=frozenset(), now=None):
    """the account's own card for each game day whose posting time is within AHEAD_H: per slot the best candidate no player of which is on
    the live list (or under a weather warning, for a passing / receiving leg), one player once a day; the long shot put together from its
    pool the same way. Posts go up at the day's posting time (10 AM Central) or LEAD_H before the slip's first kickoff, whichever is
    earlier - at once when that time has passed - and the day's Lounge line three minutes after the first."""
    now = now or dt.datetime.now(dt.timezone.utc); out = []
    def bad(pls, ms):
        return any(norm(p) in hurt for p in pls) or any(norm(p) in wx and m in WX_M for p, m in zip(pls, ms))
    for d in (P or {}).get("days", []):
        post_at = _t(d["post_at"])
        if post_at - now > dt.timedelta(hours=AHEAD_H): continue
        used, items = set(), []
        def when(rows):
            ko = min(_t(r["first_ko"]) for r in rows)
            if ko <= now + dt.timedelta(minutes=20): return None
            return max(now, min(post_at, ko - dt.timedelta(hours=LEAD_H)))
        for slot in ("ladder", "moon", "upset"):
            for c in d["slots"].get(slot) or []:
                if used & set(c["players"]) or bad(c["players"], c["markets"]): continue
                at = when(c["rows"])
                if at is None: continue
                items += [{"kind": "post", "at": _iso(at), "row": r} for r in c["rows"]]; used |= set(c["players"]); break
        pick, gs = [], set()
        for l in d["slots"].get("long") or []:
            if l["pl"] in used or l["g"] in gs or bad([l["pl"]], [l["m"]]) or dt.datetime.fromtimestamp(l["ko"] / 1000, dt.timezone.utc) <= now + dt.timedelta(minutes=20): continue
            pick.append(l); gs.add(l["g"]); used.add(l["pl"])
            if len(pick) == 5: break
        dec = 1.0
        for l in pick: dec *= _dec(l["o"])
        if len(pick) >= 3 and dec >= 6:
            legs = [{k: v for k, v in l.items() if k not in ("e", "p")} for l in pick]; kos = [l["ko"] for l in legs]
            fo = round((dec - 1) * 100); names = ", ".join(l["pl"].split(" ")[-1] if " " in l["pl"] else l["pl"] for l in legs)
            take = (f"🎲 Long shot: {len(legs)} legs from {len(legs)} games, about +{fo}. Every leg is one my model has at or over FanDuel's price ({names}). "
                    f"Lottery money only. AI pick, not a lock.")
            if len(take) > 280: take = f"🎲 Long shot: {len(legs)} legs from {len(legs)} games, about +{fo}. Every leg is one my model has at or over FanDuel's price. Lottery money only. AI pick, not a lock."
            row = {"title": f"🎲 {d['label']} Long Shot", "take": take, "week": int(P["week"]), "legs": legs, "fd_odds": fo,
                   "first_ko": _iso(dt.datetime.fromtimestamp(min(kos) / 1000, dt.timezone.utc)), "last_ko": _iso(dt.datetime.fromtimestamp(max(kos) / 1000, dt.timezone.utc))}
            at = when([row])
            if at is not None: items.append({"kind": "post", "at": _iso(at), "row": row})
        if items:
            first = min(_t(i["at"]) for i in items)
            items.append({"kind": "lounge", "at": _iso(first + dt.timedelta(minutes=3)), "body": d["lounge"]})
        out += items
    return out


def auto_queue(write=False, rest=None, now=None):
    """read the published picks and the live list, work out the card(s) and, with write, hand them to the database queue"""
    P = fetch_picks()
    if not P: print("sweeper101: no picks file - nothing queued"); return 0
    if rest is None:
        sys.path.insert(0, HERE); import social_grade as SG; rest = SG.rest
    hurt, wx = live_risk(rest, P.get("week"))
    items = auto_items(P, hurt, wx, now)
    print(f"sweeper101: picks built {P.get('built')}, {len(items)} item(s) for the next {AHEAD_H} h (live list: {len(hurt)} players out / questionable, {len(wx)} under a weather warning)")
    for it in items: print("  ", it["at"], it["kind"], "|", (it.get("row") or {}).get("title") or it.get("body", "")[:60], "|", ", ".join(f"{l['pl']} {l['m']} {l['ln']:g}+ {l['o']:+d}" for l in (it.get("row") or {}).get("legs", [])))
    if not write or not items: return len(items)
    sec = (os.environ.get("FEED_GRADE_SECRET") or "").strip()
    if not sec: print("sweeper101: no secret - not queued"); return 0
    r = rest("rpc/bot_queue_add", body={"p_secret": sec, "p_items": items})
    print("sweeper101: " + (f"queued {r.get('data')} item(s); the database posts each at its time" if r.get("ok") else f"the database refused the queue (HTTP {r.get('status')}: {r.get('error')})"))
    return len(items) if r.get("ok") else 0


def make_row(data, specs, title, take):
    """a Social row from the builder's data (out/builder_data.json): specs = [(player, market, line), ...], same leg shape as the post form"""
    games = {g["gid"]: g for g in data["games"]}; legs = []
    for pl, m, ln in specs:
        l = next(x for x in data["legs"] if x["pl"] == pl and x["m"] == m and abs(float(x["ln"]) - float(ln)) < 0.01)
        ko = games[l["g"]]["ko"]
        legs.append({"k": f"{l['pl']}|{l['m']}|{round(l['ln'] or 1)}", "pl": l["pl"], "m": l["m"], "ms": l.get("ms"), "ln": l["ln"], "o": l["o"], "g": l["g"], "tm": l["tm"], "opp": l["opp"],
                     "fd": {"m": l["fd"]["m"], "s": l["fd"]["s"]} if (l.get("fd") or {}).get("m") and (l.get("fd") or {}).get("s") else None,
                     "gl": {"k": l["gl"]["k"], "side": l["gl"]["side"]} if l.get("gl") else None, "ko": ko})
    dec = 1.0
    for l in legs: dec *= 1 + l["o"] / 100 if l["o"] > 0 else 1 + 100 / -l["o"]
    kos = [l["ko"] for l in legs]; iso = lambda ms: dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).isoformat().replace("+00:00", "Z")
    assert len(title) <= 60 and len(take) <= 280, (title, len(take))
    return {"title": title, "take": take, "week": int(data["week"]), "legs": legs, "fd_odds": round((dec - 1) * 100 if dec >= 2 else -100 / (dec - 1)),
            "first_ko": iso(min(kos)), "last_ko": iso(max(kos))}


def due(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    try: q = json.load(open(QUEUE))
    except FileNotFoundError: return []
    out = []
    for it in q.get("items", []):
        at = dt.datetime.fromisoformat(it["at"].replace("Z", "+00:00"))
        if at > now: continue
        if it["kind"] == "post":
            ko = dt.datetime.fromisoformat(it["row"]["first_ko"].replace("Z", "+00:00"))
            if ko <= now: continue                      # too late: a leg has kicked off
        elif (now - at).total_seconds() > 6 * 3600: continue   # a Lounge line is for its moment
        out.append(it)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    items = due(); sec = (os.environ.get("FEED_GRADE_SECRET") or "").strip()   # 11/30: the GitHub value carries a stray line break (social_grade strips it too)
    print(f"{len(items)} item(s) due")
    if a.write and not sec: print("no secret set - dry run"); a.write = False
    if not a.write:
        for it in items: print(" ", it["kind"], "|", (it.get("row") or {}).get("title") or (it.get("body") or "")[:60])
        try: auto_queue(write=False)   # what the account's own card would queue (reads the live list; writes nothing)
        except Exception as e: print("note: sweeper101's own card not worked out:", type(e).__name__, e)
        return 0
    sys.path.insert(0, HERE)
    import social_grade as SG
    # 11/30 (sql/bot_queue_v1.sql): hand the whole queue to the database, whose own scheduler posts each item at its time every 5 minutes.
    # GitHub's schedule ran this job twice on 11/30, so it can no longer be the clock. Until the owner has run that SQL, post directly.
    try: allq = json.load(open(QUEUE)).get("items", [])
    except FileNotFoundError: allq = []
    r0 = SG.rest("rpc/bot_queue_add", body={"p_secret": sec, "p_items": allq})
    if r0.get("ok"):
        print(f"queue handed to the database: {r0.get('data')} item(s); it posts each one when due (every 5 minutes)")
        try: auto_queue(write=True, rest=SG.rest)   # 12/4: and the account's own card (bot_make.py)
        except Exception as e: print("note: sweeper101's own card not queued:", type(e).__name__, e)
        return 0
    print(f"database queue not set up yet ({r0.get('status')}): posting what is due directly")
    bad = 0
    for it in items:
        if it["kind"] == "post": r = SG.rest("rpc/feed_bot_post", body={"p_secret": sec, "p_row": it["row"]})
        else: r = SG.rest("rpc/msg_bot_send", body={"p_secret": sec, "p_body": it.get("body"), "p_slip": it.get("slip")})
        what = (it.get("row") or {}).get("title") or (it.get("body") or "")[:50]
        if r.get("ok"):
            n = r.get("data"); print(f"  {'already up' if isinstance(n, int) and n < 0 else 'posted'}: {it['kind']} | {what}")
        else:
            bad += 1; print(f"  refused ({r.get('status')}): {it['kind']} | {what} | {r.get('error')}")
    return 1 if bad and bad == len(items) else 0


if __name__ == "__main__":
    sys.exit(main())
