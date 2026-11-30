"""Weather across a game header (owner 11/27 8:31 PM: "I also love the idea of weather in the header").

A game whose kickoff forecast is plainly bad gets a faint moving layer behind its header: falling streaks for rain, drifting flakes for
snow, sideways streaks for wind. It is decoration on top of words the page already prints (the board's weather line, the Live header's
weather line), so it follows the same thresholds those words do and never shows where they would not say "likely":

  rain   the last look says rain is falling or moving in, or the chance is 60%+        (the board says "Rain likely" / "Raining ...")
  snow   the forecast types it as snow and the chance is 60%+                            (the board says "Snow likely")
  wind   no rain or snow as above, and wind 15+ mph or gusts 30+                         (the board says "Windy")
  none   a dome, a roof that can close, a dry or merely possible forecast, no forecast

kind() takes the forecast as either page holds it (the boards' dict: roof, pch, ptype, wind, gust, field; the Live page's: roof, pc, pt,
w, gu). tag() is the element a header carries; css() is the one stylesheet block (build_site.py adds it to the shared sheet). Nothing here
is a picture file: each layer is a small inline SVG used as a mask, painted in the page's own ink colour, moved with a transform only.
Readers who ask for reduced motion get the still pattern."""
import urllib.parse


def _n(v):
    try: return float(v)
    except Exception: return 0.0


def kind(w, ko=None):
    """'r' (rain) / 's' (snow) / 'w' (wind) / 'c' (cloudy) / 'u' (sunny) / '' for one game's forecast.
    Owner 11/29 6:50 PM: "Can you also make ones for all other weather? Sunny, snow, windy, cloudy. Snow and Rain are obviously most
    important and can be more in your face like it is now. But the others can be subtle." The forecast feed has no sky field, so:
      cloudy  a 20-59% chance of rain or snow (a grey sky that may not deliver - the board says "possible" or "chance of")
      sunny   under a 20% chance, calm (no wind as above), and a daytime kickoff (before 3:30 PM CT; ko in ms) - a night game gets none
    """
    if not w: return ""
    roof = str(w.get("roof") or "").strip().lower()
    if roof in ("dome", "retractable", "closed"): return ""
    pc = _n(w.get("pch") if "pch" in w else w.get("pc")); pt = str((w.get("ptype") if "ptype" in w else w.get("pt")) or "").lower()
    wind = _n(w.get("wind") if "wind" in w else w.get("w")); gust = _n(w.get("gust") if "gust" in w else w.get("gu")); field = str(w.get("field") or "").lower()
    if field in ("rain now", "rain within 2 hours"): return "r"
    if pt.startswith("snow") and pc >= 60: return "s"
    if pc >= 60: return "r"
    if pt.startswith("snow") and pc >= 30: return ""          # "Snow possible": words only
    if pc < 30 and (wind >= 15 or gust >= 30): return "w"
    if pc >= 20: return "c"
    if ko:
        try:
            import datetime as _d, zoneinfo as _z
            t = _d.datetime.fromtimestamp(float(ko) / 1000, _z.ZoneInfo("America/Chicago"))
            if t.hour * 60 + t.minute < 15 * 60 + 30 and t.hour >= 9: return "u"
        except Exception: pass
    return ""


WORD = {"r": "rain", "s": "snow", "w": "wind", "c": "clouds", "u": "sun"}


def tag(k):
    """the layer for a header; '' when there is no effect. The header must be positioned and isolated (css() does that for the board, builder and Live headers and for any element with class wxhost)."""
    return f'<i class="wxfx {k}" aria-hidden="true"></i>' if k in WORD else ""


def _svg(w, h, body):
    return "url(\"data:image/svg+xml," + urllib.parse.quote(f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>{body}</svg>", safe="/:=' ") + "\")"


def _lines(pts, dx, dy, sw):
    return "".join(f"<line x1='{x}' y1='{y}' x2='{x + dx}' y2='{y + dy}' stroke='black' stroke-width='{sw}' stroke-linecap='round'/>" for x, y in pts)


# one tile per layer; every mark sits wholly inside its tile so the pattern repeats without a seam
RAIN_A = _svg(120, 120, _lines([(8, 6), (31, 52), (47, 14), (66, 78), (83, 30), (102, 92), (20, 96), (112, 44)], 0, 15, 1.4))
RAIN_B = _svg(90, 90, _lines([(12, 20), (38, 62), (59, 8), (77, 46)], 0, 10, 1.1))
SNOW_A = _svg(120, 120, "".join(f"<circle cx='{x}' cy='{y}' r='{r}' fill='black'/>" for x, y, r in [(10, 14, 3.4), (44, 40, 2.6), (78, 12, 3.1), (104, 58, 2.4), (26, 84, 2.9), (62, 100, 3.5), (92, 96, 2.3), (58, 64, 1.8)]))
SNOW_B = _svg(80, 80, "".join(f"<circle cx='{x}' cy='{y}' r='{r}' fill='black'/>" for x, y, r in [(8, 30, 1.8), (30, 8, 2.0), (52, 52, 1.6), (70, 22, 1.9), (40, 70, 1.7)]))
# 11/29: the quiet ones - two soft clouds that drift across (cloudy) and a warm glow with slow rays in the top corner (sunny)
CLOUD = _svg(360, 120, "<g fill='black'><ellipse cx='70' cy='40' rx='46' ry='18'/><ellipse cx='100' cy='30' rx='30' ry='20'/><ellipse cx='48' cy='34' rx='22' ry='14'/>"
             "<ellipse cx='250' cy='86' rx='54' ry='19'/><ellipse cx='284' cy='74' rx='32' ry='21'/><ellipse cx='224' cy='78' rx='24' ry='15'/></g>")
RAYS = _svg(200, 200, "<g stroke='black' stroke-width='5' stroke-linecap='round'>" + "".join(
    f"<line x1='{100 + 30 * c:.1f}' y1='{100 + 30 * s_:.1f}' x2='{100 + 92 * c:.1f}' y2='{100 + 92 * s_:.1f}'/>" for c, s_ in
    [(__import__('math').cos(a * __import__('math').pi / 6), __import__('math').sin(a * __import__('math').pi / 6)) for a in range(12)]) + "</g>")
WIND_A = _svg(240, 96, _lines([(10, 12), (120, 40), (48, 70), (170, 86)], 46, 0, 1.3))
WIND_B = _svg(180, 72, _lines([(20, 22), (104, 54)], 30, 0, 1.0))


def css():
    return "\n".join([
        "/* weather across a game header (wxfx.py): rain, snow or wind when the kickoff forecast plainly says so */",
        ".hd.wash,.ghd.wash,.ghd2.wash,.wxhost{isolation:isolate}",
        ".ghd.wash,.ghd2.wash{position:relative;overflow:hidden}",
        ".wxfx{position:absolute;inset:0;z-index:-1;overflow:hidden;pointer-events:none;font-size:0}",
        # 11/28 (owner 1:27 AM: "Can the rain behind the headers be on a continual loop and never stop"). The layers used to be turned
        # (rotate) and sized as a share of the header, and by the end of every pass the turned sheet had slid its top corner into the
        # header - a strip with no rain that snapped back each loop. Now each sheet is SKEWED, which keeps its top and bottom edges
        # level, and is oversized in pixels by what one pass needs: a full tile above (rain, snow fall one tile a pass) or to the left
        # (wind blows one tile a pass), plus the sideways lean of the skew. The header is covered at every moment of the loop, for any
        # header up to about 430px tall and 1400px wide (tests/wx_fx.py works the sheet's corners out at the start, middle and end).
        ".wxfx::before,.wxfx::after{content:'';position:absolute;background:var(--ink);will-change:transform}",
        ".wxfx.r::before,.wxfx.r::after,.wxfx.s::before,.wxfx.s::after{left:-70px;right:-70px;top:-130px;bottom:-6px}",
        ".wxfx.w::before,.wxfx.w::after{left:-250px;right:-6px;top:-60px;bottom:-60px}",
        f".wxfx.r::before{{-webkit-mask:{RAIN_A} 0 0/120px 120px repeat;mask:{RAIN_A} 0 0/120px 120px repeat;opacity:.2;animation:wxr1 .62s linear infinite}}",
        f".wxfx.r::after{{-webkit-mask:{RAIN_B} 0 0/90px 90px repeat;mask:{RAIN_B} 0 0/90px 90px repeat;opacity:.12;animation:wxr2 .9s linear infinite}}",
        f".wxfx.s::before{{-webkit-mask:{SNOW_A} 0 0/120px 120px repeat;mask:{SNOW_A} 0 0/120px 120px repeat;opacity:.42;animation:wxs1 6s linear infinite}}",
        f".wxfx.s::after{{-webkit-mask:{SNOW_B} 0 0/80px 80px repeat;mask:{SNOW_B} 0 0/80px 80px repeat;opacity:.3;animation:wxs2 9s linear infinite}}",
        f".wxfx.w::before{{-webkit-mask:{WIND_A} 0 0/240px 96px repeat;mask:{WIND_A} 0 0/240px 96px repeat;opacity:.11;animation:wxw1 1.8s linear infinite}}",
        f".wxfx.w::after{{-webkit-mask:{WIND_B} 0 0/180px 72px repeat;mask:{WIND_B} 0 0/180px 72px repeat;opacity:.06;animation:wxw2 2.7s linear infinite}}",
        # cloudy: two soft clouds drift left to right, one tile a pass, very faint
        ".wxfx.c::before{left:-360px;right:-6px;top:0;bottom:0}",
        f".wxfx.c::before{{-webkit-mask:{CLOUD} 0 0/360px 120px repeat-x;mask:{CLOUD} 0 0/360px 120px repeat-x;opacity:.08;animation:wxc1 48s linear infinite}}",
        ".wxfx.c::after{display:none}",
        # sunny: a warm glow in the top corner with slow-turning rays - the only layer not in the page's ink
        ".wxfx.u::before{width:180px;height:180px;right:-60px;top:-60px;left:auto;bottom:auto;background:#f5b301;opacity:.12;animation:wxu1 60s linear infinite}",
        f".wxfx.u::before{{-webkit-mask:{RAYS} center/100% 100% no-repeat;mask:{RAYS} center/100% 100% no-repeat}}",
        ".wxfx.u::after{width:150px;height:150px;right:-40px;top:-40px;left:auto;bottom:auto;border-radius:50%;background:radial-gradient(circle,rgba(245,179,1,.34) 0%,rgba(245,179,1,.12) 45%,rgba(245,179,1,0) 70%)}",
        "/* each layer slides exactly one tile along its own (leaning) axis, so the loop has no seam and never runs out */",
        "@keyframes wxr1{from{transform:skewX(-14deg) translate3d(0,0,0)}to{transform:skewX(-14deg) translate3d(0,120px,0)}} @keyframes wxr2{from{transform:skewX(-14deg) translate3d(0,0,0)}to{transform:skewX(-14deg) translate3d(0,90px,0)}}",
        "@keyframes wxs1{0%{transform:translate3d(0,0,0)}50%{transform:translate3d(14px,60px,0)}100%{transform:translate3d(0,120px,0)}} @keyframes wxs2{0%{transform:translate3d(0,0,0)}50%{transform:translate3d(-10px,40px,0)}100%{transform:translate3d(0,80px,0)}}",
        "@keyframes wxc1{from{transform:translate3d(0,0,0)}to{transform:translate3d(360px,0,0)}} @keyframes wxu1{from{transform:rotate(0)}to{transform:rotate(360deg)}}",
        "@keyframes wxw1{from{transform:skewY(-4deg) translate3d(0,0,0)}to{transform:skewY(-4deg) translate3d(240px,0,0)}} @keyframes wxw2{from{transform:skewY(-4deg) translate3d(0,0,0)}to{transform:skewY(-4deg) translate3d(180px,0,0)}}",
        ".wxfx.r::before,.wxfx.r::after{transform:skewX(-14deg)} .wxfx.w::before,.wxfx.w::after{transform:skewY(-4deg)}",
        "/* a finished game has no weather left to show; the board marks it done, the Live header drops the layer itself */",
        ".card.done .wxfx{display:none}",
        # the boards draw a card only while it is near the screen (template.html: content-visibility:auto). A card wearing weather is
        # always drawn, so its loop is never parked and restarted as the page scrolls.
        ".card:has(> .hd > .wxfx){content-visibility:visible}",
        "@media (prefers-reduced-motion: reduce){ .wxfx::before,.wxfx::after{animation:none !important} }",
    ]) + "\n"
