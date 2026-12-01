"""bot_post.py - posts for BetSweep's AI picks account, sweeper101 (owner 11/29 11:42 PM: "Make an account on BetSweep and interact on socials
posting your favorite parlays. Act like an influencer. Post bets like an influencer. Have long shots, ladders, fun bets to ride." Then: "Make
it obvious it's AI but actually act like an influencer").

The posts are written ahead of time into bot/queue.json (full Social rows plus a time to go up, and Lounge lines); the bot-post workflow runs
this every half hour and sends whatever is due through the database's feed_bot_post() / msg_bot_send() (sql/bot_v1.sql), which check the cron
secret and post as the account. The database refuses a slip once a leg has kicked off, and the same title in the same week is never posted
twice, so a run that repeats is harmless. The account carries an AI badge everywhere; every take is written in its own voice.

  python3 bot_post.py            what is due, and what it would send (no secret needed)
  python3 bot_post.py --write    send it (needs FEED_GRADE_SECRET in the environment; the value is never printed)
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(HERE, "bot", "queue.json")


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
        return 0
    sys.path.insert(0, HERE)
    import social_grade as SG
    # 11/30 (sql/bot_queue_v1.sql): hand the whole queue to the database, whose own scheduler posts each item at its time every 5 minutes.
    # GitHub's schedule ran this job twice on 11/30, so it can no longer be the clock. Until the owner has run that SQL, post directly.
    try: allq = json.load(open(QUEUE)).get("items", [])
    except FileNotFoundError: allq = []
    r0 = SG.rest("rpc/bot_queue_add", body={"p_secret": sec, "p_items": allq})
    if r0.get("ok"):
        print(f"queue handed to the database: {r0.get('data')} item(s); it posts each one when due (every 5 minutes)"); return 0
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
