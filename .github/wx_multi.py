"""Game weather from more than one forecast (owner 11/23, after CIN at WAS: our one forecast said 3-15% all day and it rained from
kickoff - "do all of that so we don't have to deal with this again").

feeds.py calls game() for every open-air game and keeps its old single-forecast row if anything here fails.
  sources   Open-Meteo's default blend, Open-Meteo's GFS and ECMWF runs (one request), and the National Weather Service's hourly forecast
  window    the kickoff hour and the three hours after it, worst value of each (the old row read the kickoff hour only)
  hours     the same four hours one by one - every forecast's chance, the wettest amount, wind and gusts - so the site can say when rain
            should start or stop during the game (owner 12/6 9:15 PM, Sunday night in Pittsburgh: "how long rain is to be projected
            throughout the game? Like when will the rain stop?")
  last look inside 3 hours of kickoff (and during the game): what is falling at the stadium now and in the next two hours
  scorecard wx_score.json: the last forecast before kickoff against what the nearest weather station reported during the game
  duration  how much of the game is wet (owner 12/8 2:13 PM: "We plan for a rain game but it only rains for a couple minutes during the
            game ... seeing weather over the duration of the game"): an hour is wet when TWO forecasts give it 50%+ (or two runs drop
            0.04 in in it) - not one, which is how one run's 100% in one hour made a rain game. One forecast alone seeing rain keeps it
            MODERATE ("possible").
  water     (12/8 evening audit) a rain game also needs real water: WATER_IN in the wettest run over the game's four hours. The
            scorecard's 13 rain calls (11/27-12/7): every game that turned out wet had 0.18 in or more in the wettest run (BUF-KC 1.24,
            IND-NYG 0.46, CHI-JAX 0.25, CIN-CLE 0.25, CIN-NO 0.24, ATL-DET 0.23, CLE-LV 0.18; TEN-WAS 0.69 was wet in part), and the
            three that stayed dry on a high chance had 0.11 or less (SEA-SF 100% / 0.11, CAR-TB 89% / 0.03, DAL-SEA 85% / 0.03). A high
            chance of a trace is drizzle, not a rain game: three or four wet hours WITH the water are "most" (HIGH); without it they are
            "light" (MODERATE). Two wet hours are HIGH only when it pours (SOAK_IN). 13 games is a small sample - wx_score.json keeps
            each forecast's read and water so the bar can be re-set from more.
Nothing here needs a key. Every request is optional: a source that does not answer is left out and named in "missing".
"""
import json, re, subprocess, datetime as dt

UA = "BetSweep weather check (betsweep.co, support@betsweep.co)"
OM = "https://api.open-meteo.com/v1/forecast"
# 11/24, first live run: Open-Meteo's default and its GFS run gave the same numbers for every stadium (the default IS the GFS family here),
# so GFS was dropped for two runs that are independent of it. A model the service refuses is dropped and the request retried.
MODELS = ("best_match", "ecmwf_ifs025", "icon_seamless", "gem_seamless")
NAMES = {"best_match": "Open-Meteo", "ecmwf_ifs025": "ECMWF", "icon_seamless": "ICON", "gem_seamless": "GEM", "nws": "National Weather Service"}
WET = re.compile(r"rain|shower|drizzle|thunder|storm|snow|sleet|wintry|flurr|freezing", re.I)
SNOW = re.compile(r"snow|sleet|wintry|flurr", re.I)
WET_CODES = set(range(51, 68)) | set(range(71, 78)) | set(range(80, 87)) | set(range(95, 100))

def fetch(url, ua=False, timeout=20):
    cmd = ["curl", "-fsS", "--max-time", str(timeout)] + (["-H", "User-Agent: " + UA, "-H", "Accept: application/geo+json"] if ua else []) + [url]
    return json.loads(subprocess.check_output(cmd, stderr=subprocess.DEVNULL))

def _t(s):
    """an ISO time, with or without an offset, as UTC"""
    d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)

def _mx(xs):
    xs = [x for x in xs if x is not None]
    return max(xs) if xs else None

def _second(xs):
    """the second-highest value (what at least two forecasts give), or the only one"""
    xs = sorted((x for x in xs if x is not None), reverse=True)
    return xs[1] if len(xs) > 1 else (xs[0] if xs else None)

# 12/8: the duration read (rain_read). An hour is wet when two forecasts give it 50%+ or two runs drop HOUR_WET_IN in it (0.04 in, about
# 1 mm - 0.02 was drizzle: it made NYG-SEA "rain most of the game" on 12/8 with no forecast over 52% and the weather service at 42%).
# The game is a rain game (HIGH) when three of its four hours are wet AND the wettest run drops WATER_IN over the game, or two hours are
# wet and it pours (SOAK_IN in the wettest run). STEADY_IN: rain due in the next two hours at the last look that counts as steady.
HOUR_WET, HOUR_MAYBE, HOUR_WET_IN, WATER_IN, SOAK_IN, STEADY_IN = 50, 30, 0.04, 0.15, 0.25, 0.10
SNOW_IN = 0.10   # snow over the game in two runs (or the weather service's own snow words at a 30%+ chance) before a game is a snow game

def _mph(s):
    n = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s or ""))]
    return max(n) if n else None

def window(ko):
    h0 = ko.replace(minute=0, second=0, microsecond=0)
    return h0, h0 + dt.timedelta(hours=3)

# 12/6: Open-Meteo gives a time's chance, amount and gusts for the hour BEFORE that time (its docs: "of the preceding hour"), so the clock
# hour H to H+1 is read at H+1. The window used to read its values at kickoff's hour through three hours later - the hour before kickoff to an
# hour before the end - and now reads the game's own four hours, as the weather service's hourly periods (which start at H) always did.
def om_hours(H, h0, h1):
    """indexes of Open-Meteo's hourly values for the clock hours h0 .. h1, and the hour each one is for"""
    idx = [i for i, t in enumerate(H["time"]) if h0 < _t(t) <= h1 + dt.timedelta(hours=1)]
    return idx, [_t(H["time"][i]) - dt.timedelta(hours=1) for i in idx]

def open_meteo(lat, lon, ko, get=None):
    """{model: {pop, rain, snow, wind, gust, temp}} over the game window. One request for the three models; if that is refused, the default alone."""
    get = get or fetch; h0, h1 = window(ko)
    q = (f"{OM}?latitude={lat}&longitude={lon}&hourly=temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation,snowfall"
         "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=UTC&past_days=1&forecast_days=8")
    w = None
    for models in (MODELS, MODELS[:2]):
        try: w = get(q + "&models=" + ",".join(models)); break
        except Exception: w = None
    if w is None: w = get(q); models = ("best_match",)
    H = w["hourly"]; idx, hrs = om_hours(H, h0, h1)
    if not idx: return {}
    k0 = next((i for i, t in enumerate(H["time"]) if _t(t) == h0), None)   # the temperature is the kickoff hour's own reading
    out = {}
    for m in models:
        def col(v):
            c = H.get(f"{v}_{m}")
            if c is None and (m == "best_match" or len(models) == 1): c = H.get(v)
            return [c[i] for i in idx] if c else []
        pop, rain, snow, wind, gust, temp = col("precipitation_probability"), col("precipitation"), col("snowfall"), col("wind_speed_10m"), col("wind_gusts_10m"), col("temperature_2m")
        if not any(x is not None for x in pop + rain + wind): continue
        t0 = None
        if k0 is not None:
            c0 = H.get(f"temperature_2m_{m}") or ((m == "best_match" or len(models) == 1) and H.get("temperature_2m")) or None
            t0 = c0[k0] if c0 else None
        out[m] = {"pop": _mx(pop), "rain": round(sum(x or 0 for x in rain), 3) if any(x is not None for x in rain) else None,
                  "snow": round(sum(x or 0 for x in snow), 2) if any(x is not None for x in snow) else None,
                  "wind": _mx(wind), "gust": _mx(gust), "temp": t0 if t0 is not None else next((x for x in temp if x is not None), None),
                  "hrs": {"t": [h.isoformat(timespec="minutes") for h in hrs], "pop": pop, "rain": rain, "wind": wind, "gust": gust}}
    return out

def nws(lat, lon, ko, get=None):
    """the National Weather Service's hourly forecast over the game window (it reaches about a week out)"""
    get = get or fetch; h0, h1 = window(ko)
    p = get(f"https://api.weather.gov/points/{lat:.4f},{lon:.4f}", ua=True)["properties"]
    per = get(p["forecastHourly"], ua=True)["properties"]["periods"]
    hit = [x for x in per if h0 <= _t(x["startTime"]) <= h1]
    if not hit: return None
    words = [str(x.get("shortForecast") or "") for x in hit]
    pops = [(x.get("probabilityOfPrecipitation") or {}).get("value") for x in hit]; winds = [_mph(x.get("windSpeed")) for x in hit]; gusts = [_mph(x.get("windGust")) for x in hit]
    return {"pop": _mx(pops), "wind": _mx(winds), "gust": _mx(gusts), "temp": hit[0].get("temperature"),
            "words": next((s for s in words if WET.search(s)), words[0] if words else ""), "wet": any(WET.search(s) for s in words), "snowy": any(SNOW.search(s) for s in words),
            "stations": p.get("observationStations"),
            "hrs": {"t": [_t(x["startTime"]).isoformat(timespec="minutes") for x in hit], "pop": pops, "wind": winds, "gust": gusts, "words": words}}

def last_look(lat, lon, now, get=None):
    """what is falling at the stadium now, and what the next two hours hold (quarter-hour steps)"""
    get = get or fetch
    w = get(f"{OM}?latitude={lat}&longitude={lon}&current=precipitation,weather_code&minutely_15=precipitation&precipitation_unit=inch&timezone=UTC&past_days=0&forecast_days=2")
    cur = w.get("current") or {}; m = w.get("minutely_15") or {}
    nxt = [p for t, p in zip(m.get("time") or [], m.get("precipitation") or []) if now <= _t(t) <= now + dt.timedelta(hours=2)]
    code = cur.get("weather_code")
    return {"at": now.isoformat(timespec="minutes"), "falling": bool((cur.get("precipitation") or 0) > 0 or (code in WET_CODES)), "code": code,
            "now_in": cur.get("precipitation"), "next2h_in": round(sum(x or 0 for x in nxt), 3) if nxt else None}

def combine(srcs, look=None, rr=None):
    """the wettest reading across the sources. srcs: {name: {pop, rain, snow, wind, gust, temp, wet?}}. rr: rain_read() of the game's hours -
    when there is one, rain makes the game HIGH only by how much of it is wet (12/8); without one, the old wettest-chance bar stands"""
    pops = {k: v.get("pop") for k, v in srcs.items() if v.get("pop") is not None}
    pop = max(pops.values()) if pops else None
    rain = _mx([v.get("rain") for v in srcs.values()]); snow = _mx([v.get("snow") for v in srcs.values()])
    # wind stays with one forecast (the default, else the weather service, else the worst of the rest): the Wind flags on legs were tuned on
    # it, and taking the windiest of several runs would flag far more games than before. Rain is where the forecasts are pooled.
    _w = next((srcs[k] for k in ("best_match", "nws") if k in srcs and srcs[k].get("wind") is not None), None)
    wind = _w.get("wind") if _w else _mx([v.get("wind") for v in srcs.values()])
    gust = (_w.get("gust") if _w and _w.get("gust") is not None else _mx([v.get("gust") for v in srcs.values()]))
    temp = next((srcs[k]["temp"] for k in ("best_match", "nws", "ecmwf_ifs025", "icon_seamless", "gem_seamless") if k in srcs and srcs[k].get("temp") is not None), None)
    snowy = (snow or 0) > 0 or any(v.get("snowy") for v in srcs.values())
    if rr:   # 12/8: snow, like rain, needs two forecasts behind it - one run's 0.17 in at a 3% chance made BUF-GB a snow game (HIGH, Snow flags)
        _sn = sorted((v.get("snow") for v in srcs.values() if v.get("snow") is not None), reverse=True)
        _nws = srcs.get("nws") or {}
        snowy = (_second(_sn) or 0) >= SNOW_IN or (bool(_nws.get("snowy")) and (_nws.get("pop") or 0) >= HOUR_MAYBE)
    rainy = (rain or 0) >= 0.01 or any(v.get("wet") for v in srcs.values())
    falling = bool(look and look.get("falling")); soon = bool(look and (look.get("next2h_in") or 0) >= 0.01)
    ptype = "snow" if snowy else "rain" if (rainy or falling or soon) else "none"
    field = "rain now" if falling else "rain within 2 hours" if soon else ""
    p = pop or 0
    wet_amount = (rain or 0) >= 0.10 and p >= 40   # a tenth of an inch over the game in some run, with a real chance behind it
    if rr:   # 12/8: rain by how much of the game is wet (rain_read), wind / snow / cold as before
        rain_hi = rr["kind"] == "most" or (rr["kind"] == "half" and rr["soak"])
        risk = "HIGH" if ((wind or 0) >= 15 or (gust or 0) >= 28 or snowy or rain_hi or (temp is not None and temp <= 25)) else \
               "MODERATE" if ((wind or 0) >= 12 or rr["kind"] in ("light", "half", "shower", "possible") or soon or falling) else "LOW"
    else:
        risk = "HIGH" if ((wind or 0) >= 15 or (gust or 0) >= 28 or snowy or p >= 60 or falling or wet_amount or (temp is not None and temp <= 25)) else \
               "MODERATE" if ((wind or 0) >= 12 or p >= 30 or soon or (rain or 0) >= 0.10) else "LOW"
    lo = min(pops.values()) if pops else None
    return {"pop": pop, "pop_low": lo, "pops": pops, "rain": rain, "snow": snow, "wind": wind, "gust": gust, "temp": temp, "ptype": ptype, "field": field, "risk": risk,
            "disagree": bool(pops and len(pops) > 1 and pop - lo >= 25), "wettest": max(pops, key=pops.get) if pops else None, "rain_read": rr}

def hours(srcs, ko):
    """the game's four hours one by one: [{h: the hour's start (UTC), pop: the wettest forecast's chance, lo: the driest's, rain: the
    wettest amount (in), wind, gust}] - wind and gusts from the same forecast the game's flags use (the default, else the weather service)"""
    h0, _ = window(ko); out = []
    for k in range(4):
        h = (h0 + dt.timedelta(hours=k)).isoformat(timespec="minutes"); vals = {}
        for name, s in srcs.items():
            hr = s.get("hrs") or {}
            if h in (hr.get("t") or []):
                j = hr["t"].index(h); vals[name] = {f: (hr.get(f) or [None] * (j + 1))[j] for f in ("pop", "rain", "wind", "gust")}
        if not vals: continue
        pops = [v["pop"] for v in vals.values() if v.get("pop") is not None]
        rains = [v["rain"] for v in vals.values() if v.get("rain") is not None]
        _w = next((vals[n] for n in ("best_match", "nws") if n in vals and vals[n].get("wind") is not None), None)
        wind = _w.get("wind") if _w else _mx([v.get("wind") for v in vals.values()])
        gust = _w.get("gust") if _w and _w.get("gust") is not None else _mx([v.get("gust") for v in vals.values()])
        out.append({"h": h, "pop": round(max(pops)) if pops else None, "lo": round(min(pops)) if pops else None, "p2": round(_second(pops)) if pops else None,
                    "rain": round(max(rains), 3) if rains else None, "r2": round(_second(rains), 3) if rains else None,
                    "wind": round(wind) if wind is not None else None, "gust": round(gust) if gust is not None else None, "n": len(pops)})
    return out

def rain_read(hrs, look=None, ko=None, now=None, water=None):
    """12/8 (owner 2:13 PM, "We plan for a rain game but it only rains for a couple minutes during the game"): how much of the game is wet.
    hrs: hours() - each hour wet when two forecasts give it HOUR_WET%+ (p2) or two runs drop HOUR_WET_IN in (r2). Within an hour of
    kickoff (or during the game) the last look counts too: rain falling now makes the current hour wet, rain due in the next two hours
    the hour after it, and STEADY_IN or more due in those two hours the hour after that (steady rain at kickoff stays a rain game).
    water: the wettest run's rain over the game (in); None = not known, taken from the hours' wettest amounts.
    -> {"wet": wet hours, "of": hours read, "hours": [True/False per hour], "first": first wet hour's start or None,
    "rain_in": two runs' rain over the game (r2 summed), "water": the wettest run's rain over the game, "soak": water >= SOAK_IN,
    "kind": "most" (3+ wet hours with WATER_IN of water, or steady rain falling at the last look) | "light" (3+ wet hours, little water)
    | "half" (2) | "shower" (1) | "possible" (no hour wet, but some hour 30%+ in two forecasts, or one forecast wet for two hours or
    more) | "dry"}; None without hours"""
    hs = [h for h in (hrs or []) if h.get("h") and (h.get("p2") is not None or h.get("pop") is not None)]
    if not hs: return None
    def p2(h):   # an older hour without p2: the wettest when it stood alone, else halfway to the driest
        if h.get("p2") is not None: return h["p2"]
        p, lo = h.get("pop") or 0, h.get("lo")
        return p if lo is None or (h.get("n") or 0) <= 1 else (p + lo) / 2
    wet = [p2(h) >= HOUR_WET or (h.get("r2") or 0) >= HOUR_WET_IN for h in hs]
    one = sum(1 for h in hs if (h.get("pop") or 0) >= HOUR_WET or (h.get("rain") or 0) >= HOUR_WET_IN)   # hours the wettest forecast alone calls wet
    steady = False
    if look and ko is not None and now is not None and (ko - now).total_seconds() <= 3600:
        steady = bool(look.get("falling")) and (look.get("next2h_in") or 0) >= STEADY_IN   # raining now with more on the way: the forecasts' water no longer decides
        at = max(now, _t(hs[0]["h"]))
        for i, h in enumerate(hs):
            a = _t(h["h"])
            if look.get("falling") and a <= at < a + dt.timedelta(hours=1): wet[i] = True
            if (look.get("next2h_in") or 0) >= HOUR_WET_IN and a <= at + dt.timedelta(hours=1) < a + dt.timedelta(hours=1): wet[i] = True
            if (look.get("next2h_in") or 0) >= STEADY_IN and a <= at + dt.timedelta(hours=2) < a + dt.timedelta(hours=1): wet[i] = True
    n = sum(wet); amt = round(sum(h.get("r2") or 0 for h in hs), 3)
    if water is None: water = sum(h.get("rain") or 0 for h in hs)   # each hour's wettest amount: at least the wettest run's total
    water = round(water or 0, 3)
    kind = ("most" if (water >= WATER_IN or steady) else "light") if n >= 3 else "half" if n == 2 else "shower" if n == 1 else \
           "possible" if (max(p2(h) for h in hs) >= HOUR_MAYBE or one >= 2) else "dry"
    return {"wet": n, "of": len(hs), "hours": wet, "first": next((h["h"] for h, w in zip(hs, wet) if w), None), "rain_in": amt, "water": water,
            "soak": water >= SOAK_IN, "kind": kind}

def game(lat, lon, ko, now, prev=None, get=None):
    """Everything for one open-air game. prev is this game's entry from the last run (the weather service is asked again only when its
    reading is 50 minutes old, 20 inside six hours of kickoff). Raises only if no source answered."""
    srcs, missing = {}, []
    try: srcs.update(open_meteo(lat, lon, ko, get))
    except Exception as e: missing.append("Open-Meteo: " + str(e)[:60])
    for m in MODELS:
        if m not in srcs and not any(x.startswith("Open-Meteo") for x in missing): missing.append(NAMES[m] + ": no values for these hours")
    mins = (ko - now).total_seconds() / 60
    old = (prev or {}).get("srcs", {}).get("nws"); age = None
    try: age = (now - _t((prev or {}).get("nws_at"))).total_seconds() / 60
    except Exception: pass
    nws_at = (prev or {}).get("nws_at")
    if old is not None and age is not None and 0 <= age < (20 if mins <= 360 else 50) and (prev or {}).get("ko") == ko.isoformat(): srcs["nws"] = old
    else:
        try:
            r = nws(lat, lon, ko, get)
            if r: srcs["nws"] = r; nws_at = now.isoformat(timespec="minutes")
            else: missing.append("National Weather Service: not in range yet")
        except Exception as e: missing.append("National Weather Service: " + str(e)[:60])
    if not srcs: raise RuntimeError("no forecast source answered: " + "; ".join(missing))
    look = None
    if -240 <= mins <= 180:
        try: look = last_look(lat, lon, now, get)
        except Exception as e: missing.append("last look: " + str(e)[:60])
    try: hrs = hours(srcs, ko)
    except Exception as e: hrs = []; missing.append("hour by hour: " + str(e)[:60])
    rr = None
    try: rr = rain_read(hrs, look, ko, now, _mx([v.get("rain") for v in srcs.values()]))
    except Exception as e: missing.append("rain over the game: " + str(e)[:60])
    c = combine(srcs, look, rr)
    c.update({"srcs": srcs, "look": look, "missing": missing, "nws_at": nws_at, "ko": ko.isoformat(), "n": len(c["pops"]), "hours": hrs})
    return c

def source_text(c):
    n = c.get("n") or 0; rr = c.get("rain_read")
    dur = ""
    if rr and rr.get("of"):   # 12/8: how much of the game is wet (two forecasts agreeing), and how much water the wettest run drops
        dur = ("; no game hour likely wet" if not rr["wet"] else f"; rain likely in {rr['wet']} of {rr['of']} game hours" + (" by two forecasts or more" if n > 1 else "")
               + (f", {rr['water']:.2f} in in the wettest" if rr.get("water") else ""))
    return (f"{n} forecasts, wettest shown" if n > 1 else "1 forecast") + ", whole game window" + dur

def observed(stations_url, ko, get=None):
    """what the nearest weather station reported from kickoff to three and a half hours later"""
    get = get or fetch
    st = get(stations_url, ua=True)["features"][0]["properties"]["stationIdentifier"]
    a, b = ko.strftime("%Y-%m-%dT%H:%M:%SZ"), (ko + dt.timedelta(hours=3, minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    obs = get(f"https://api.weather.gov/stations/{st}/observations?start={a}&end={b}", ua=True)["features"]
    words = [str((o.get("properties") or {}).get("textDescription") or "") for o in obs]
    mm = [((o.get("properties") or {}).get("precipitationLastHour") or {}).get("value") for o in obs]
    return {"station": st, "reports": len(obs), "wet_reports": sum(1 for s in words if WET.search(s)), "said": sorted({s for s in words if s})[:6],
            "rain_mm": round(sum(x or 0 for x in mm), 1) if any(x is not None for x in mm) else None}

def score(S, key, c, lat, lon, ko, now, get=None):
    """S is wx_score.json's games dict. Before kickoff: keep the latest forecast. Four hours after: add what happened, once."""
    e = S.setdefault(key, {"ko": ko.isoformat()})
    if now < ko:
        e["fc"] = {"at": now.isoformat(timespec="minutes"), "pop": c.get("pop"), "pops": c.get("pops"), "rain": c.get("rain"), "ptype": c.get("ptype"), "risk": c.get("risk"),
                   "field": c.get("field"), "wind": c.get("wind"), "gust": c.get("gust"),
                   "wet_hours": (c.get("rain_read") or {}).get("wet"), "kind": (c.get("rain_read") or {}).get("kind"), "water": (c.get("rain_read") or {}).get("water"),
                   "nws": ((c.get("srcs") or {}).get("nws") or {}).get("words")}   # 12/8: the read, the water and the weather service's own words, graded later against the station
        st = ((c.get("srcs") or {}).get("nws") or {}).get("stations")
        if st: e["stations"] = st
    elif now >= ko + dt.timedelta(hours=4) and "actual" not in e and e.get("tries", 0) < 6:
        e["tries"] = e.get("tries", 0) + 1; act = {}
        try:
            if e.get("stations"): act.update(observed(e["stations"], ko, get))
        except Exception as x: act["station_error"] = str(x)[:80]
        try:
            om = open_meteo(lat, lon, ko, get).get("best_match") or {}
            act["model_rain_in"] = om.get("rain")
        except Exception as x: act["model_error"] = str(x)[:80]
        if "wet_reports" in act or act.get("model_rain_in") is not None:
            act["wet"] = bool(act.get("wet_reports") or (act.get("rain_mm") or 0) > 0 or (act.get("model_rain_in") or 0) >= 0.02)
            e["actual"] = act
    return e
