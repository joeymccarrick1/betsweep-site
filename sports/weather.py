"""Weather for the soccer boards (owner 12/1 2:22 PM: "Animations and weather for soccer would be useful. There are domes too so be
aware of that").

Runs last in the feeds-sports job (sports/job.py), after the boards are written: every match still to be played in the next five days
gets  m["wx"] = {roof, pch, ptype, wind, gust, temp, day, at}  - the keys wxfx.kind() reads, so a soccer card wears the same rain,
snow, wind, cloud and sun layers the NFL's do, under the same rules.

  where     ESPN's city for the stadium (the mirror keeps it from 12/1), placed on the map by Open-Meteo's place search; the answer
            is kept in geo.json so a city is looked up once
  forecast  Open-Meteo, the source the NFL weather already uses (no key): the kickoff hour and the two after it - the highest chance
            of rain or snow, the strongest wind and gust, the temperature at kickoff. Kept for three hours (one inside six hours of
            kickoff) in <league>/weather.json
  roofs     ROOFS below: a stadium whose roof is fixed or can close wears no weather, as with the NFL's domes
  day       whether kickoff is in daylight at the stadium (9:00 to 16:30 local), for the sun layer: the NFL rule reads Central time

Nothing here can fail the job or a board: a city that cannot be placed, or a forecast that does not answer, leaves that match without
weather."""
import datetime as dt
import json
import os
import subprocess
import urllib.parse

LEAGUES = ("epl", "bun", "lal", "sea", "mls")
# stadiums in these leagues with a roof over the pitch (fixed, or one that closes): matched on a piece of the name ESPN shows
ROOFS = {"bernab": "retractable", "veltins": "retractable", "merkur spiel": "retractable", "deutsche bank park": "retractable", "waldstadion": "retractable",
         "mercedes-benz stadium": "retractable", "bc place": "retractable", "olympic stadium": "dome", "stade olympique": "dome", "johan cruijff": "retractable"}
COUNTRY = {"england": "united kingdom", "wales": "united kingdom", "scotland": "united kingdom", "usa": "united states", "u.s.a.": "united states", "united states of america": "united states"}


def get(url, timeout=20):
    return json.loads(subprocess.check_output(["curl", "-fsS", "--max-time", str(timeout), "-H", "User-Agent: BetSweep weather check (betsweep.co, support@betsweep.co)", url], stderr=subprocess.DEVNULL))


def roof(venue):
    v = str(venue or "").lower()
    return next((r for k, r in ROOFS.items() if k in v), "outdoors")


def place(city, country, cache, fetch=get):
    """[lat, lon] for a city, from the cache or Open-Meteo's place search (the first hit in the right country, else the first hit)"""
    key = f"{city}|{country or ''}"
    if key in cache: return cache[key]
    try:
        r = fetch("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": str(city).split(",")[0].strip(), "count": 8, "language": "en", "format": "json"})).get("results") or []
        want = COUNTRY.get(str(country or "").lower(), str(country or "").lower())
        hit = next((x for x in r if want and str(x.get("country") or "").lower() == want), r[0] if r else None)
        cache[key] = [round(float(hit["latitude"]), 3), round(float(hit["longitude"]), 3)] if hit else None
    except Exception:
        return None                                    # not cached: asked again next run
    return cache[key]


def forecast(lat, lon, ko, fetch=get):
    """{pch, ptype, wind, gust, temp, day} for the kickoff hour and the two after it, or None"""
    q = {"latitude": lat, "longitude": lon, "hourly": "precipitation_probability,precipitation,snowfall,wind_speed_10m,wind_gusts_10m,temperature_2m",
         "wind_speed_unit": "mph", "temperature_unit": "fahrenheit", "forecast_days": 7, "timezone": "UTC"}
    j = fetch("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q)); h = j.get("hourly") or {}
    times = [dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc) for t in h.get("time") or []]
    ix = [i for i, t in enumerate(times) if ko.replace(minute=0, second=0, microsecond=0) <= t < ko + dt.timedelta(hours=3)]
    if not ix: return None
    col = lambda k: [x for x in ((h.get(k) or [None] * len(times))[i] for i in ix) if x is not None]
    pch, snow, rain = col("precipitation_probability"), col("snowfall"), col("precipitation")
    if not pch: return None
    temp = col("temperature_2m")
    # local daylight from the longitude (an hour every 15 degrees): close enough for "is the sun up at kickoff"
    local = (ko + dt.timedelta(hours=float(lon) / 15.0)); mins = local.hour * 60 + local.minute
    return {"pch": int(round(max(pch))), "ptype": "snow" if snow and max(snow) > 0 and max(snow) * 10 >= max(rain or [0]) * 0.5 else ("rain" if max(pch) >= 20 else "none"),
            "wind": int(round(max(col("wind_speed_10m") or [0]))), "gust": int(round(max(col("wind_gusts_10m") or [0]))), "temp": int(round(temp[0])) if temp else None,
            "day": bool(9 * 60 <= mins <= 16 * 60 + 30)}


def run(out, feeds, now=None, fetch=get):
    now = now or dt.datetime.now(dt.timezone.utc)
    gp = os.path.join(out, "geo.json")
    def load(p, d):
        try: return json.load(open(p, encoding="utf-8"))
        except Exception: return d
    geo = load(gp, None)
    if geo is None: geo = load(os.path.join(os.path.dirname(os.path.abspath(out)), "prev", "geo.json"), {})
    n = 0
    for lg in LEAGUES:
        bp = os.path.join(out, lg, "board.json"); B = load(bp, None)
        if not B or not B.get("matches"): continue
        sb = load(os.path.join(feeds, lg, "scoreboard.json"), {}) or {}
        city = {str(e.get("id")): (e.get("city"), e.get("country")) for e in sb.get("events") or [] if e.get("city")}
        wp = os.path.join(out, lg, "weather.json"); W = load(wp, None)
        if W is None: W = load(os.path.join(os.path.dirname(os.path.abspath(out)), "prev", lg, "weather.json"), {})
        keep = {}
        for m in B["matches"]:
            try:
                ko = dt.datetime.fromisoformat(str(m.get("ko")).replace("Z", "+00:00"))
                if ko.tzinfo is None: ko = ko.replace(tzinfo=dt.timezone.utc)
            except Exception:
                continue
            left = (ko - now).total_seconds() / 3600.0
            if m.get("state") != "pre" or left < -0.5 or left > 120: m.pop("wx", None); continue
            eid = str(m.get("espn") or m.get("id")); rf = roof(m.get("venue"))
            if rf != "outdoors":
                m["wx"] = {"roof": rf}; continue
            old = W.get(eid)
            try: age = (now - dt.datetime.fromisoformat(old["at"].replace("Z", "+00:00"))).total_seconds() / 3600.0 if old else 1e9
            except Exception: age = 1e9
            if old and age < (1.0 if left <= 6 else 3.0):
                keep[eid] = old; m["wx"] = dict(old, roof="outdoors"); continue
            c = city.get(eid)
            ll = place(c[0], c[1], geo, fetch) if c else None
            f = None
            if ll:
                try: f = forecast(ll[0], ll[1], ko, fetch)
                except Exception: f = None
            if f:
                f["at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ"); keep[eid] = f; m["wx"] = dict(f, roof="outdoors"); n += 1
            elif old and age < 12:
                keep[eid] = old; m["wx"] = dict(old, roof="outdoors")
            else:
                m.pop("wx", None)
        json.dump(B, open(bp + ".tmp", "w"), separators=(",", ":")); os.replace(bp + ".tmp", bp)
        json.dump(keep, open(wp, "w"), separators=(",", ":"))
        print(f"{lg} weather: {sum(1 for m in B['matches'] if (m.get('wx') or {}).get('pch') is not None)} matches with a forecast, {sum(1 for m in B['matches'] if (m.get('wx') or {}).get('roof') not in (None, 'outdoors'))} under a roof")
    json.dump(geo, open(gp, "w"), separators=(",", ":"), ensure_ascii=False)
    return n


def main():
    import sys
    a = sys.argv[1:]
    arg = lambda k: a[a.index(k) + 1] if k in a else None
    out, feeds = arg("--out"), arg("--feeds")
    if not out or not feeds: return
    run(out, feeds)


if __name__ == "__main__":
    main()
