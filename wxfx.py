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
# 12/1 (owner 1:54 PM: "Take a look at all the weather animations. Improve if you can"). Same tiles, same travel, same sheets - so the
# never-runs-out geometry of 11/28 is untouched - but the marks themselves are drawn better:
#   rain  each streak fades in from nothing at its tail to full at its head, and the near sheet mixes long and short ones
#   snow  flakes are soft-edged (dense in the middle, fading out), in more sizes, and sway on a smooth curve, not a zigzag
#   wind  gusts are long shallow curves that taper at both ends, not ruled lines
#   cloud two sheets at different speeds and sizes, each cloud soft at its edge
#   sun   the glow breathes slowly while the rays turn
def _streaks(pts, sw_default):
    """falling streaks: (x, y, length[, width]); the gradient runs tail (clear) to head (solid) along each one"""
    out = "<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='black' stop-opacity='0'/><stop offset='.55' stop-color='black' stop-opacity='.75'/><stop offset='1' stop-color='black'/></linearGradient></defs>"
    for p in pts:
        x, y, ln = p[0], p[1], p[2]; sw = p[3] if len(p) > 3 else sw_default
        out += f"<rect x='{x - sw / 2:.2f}' y='{y}' width='{sw}' height='{ln}' rx='{sw / 2:.2f}' fill='url(#g)'/>"
    return out


def _flakes(pts):
    out = "<defs><radialGradient id='f'><stop offset='0' stop-color='black'/><stop offset='.55' stop-color='black' stop-opacity='.85'/><stop offset='1' stop-color='black' stop-opacity='0'/></radialGradient></defs>"
    return out + "".join(f"<circle cx='{x}' cy='{y}' r='{r}' fill='url(#f)'/>" for x, y, r in pts)


def _gusts(paths, sw):
    """shallow curves, left to right, clear at both ends"""
    out = "<defs><linearGradient id='w' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='black' stop-opacity='0'/><stop offset='.3' stop-color='black'/><stop offset='.8' stop-color='black' stop-opacity='.8'/><stop offset='1' stop-color='black' stop-opacity='0'/></linearGradient></defs>"
    return out + "".join(f"<path d='{d}' fill='none' stroke='url(#w)' stroke-width='{w or sw}' stroke-linecap='round'/>" for d, w in paths)


def _clouds(sets):
    out = "<defs><radialGradient id='c'><stop offset='0' stop-color='black'/><stop offset='.6' stop-color='black' stop-opacity='.9'/><stop offset='1' stop-color='black' stop-opacity='0'/></radialGradient></defs>"
    return out + "".join(f"<ellipse cx='{x}' cy='{y}' rx='{rx}' ry='{ry}' fill='url(#c)'/>" for x, y, rx, ry in sets)


RAIN_A = _svg(120, 120, _streaks([(8, 4, 22, 1.7), (31, 50, 16), (47, 10, 26, 1.8), (66, 74, 18), (83, 28, 14, 1.2), (102, 88, 24, 1.7), (20, 92, 15, 1.2), (112, 40, 19), (58, 46, 12, 1.1), (92, 2, 13, 1.1)], 1.4))
RAIN_B = _svg(90, 90, _streaks([(12, 18, 11), (38, 60, 9), (59, 6, 12), (77, 44, 8), (26, 40, 7, .8), (68, 74, 9, .8)], 1.0))
SNOW_A = _svg(120, 120, _flakes([(12, 16, 4.6), (44, 40, 3.2), (78, 14, 4.0), (104, 58, 3.0), (26, 84, 3.6), (62, 100, 4.8), (92, 96, 2.8), (58, 64, 2.2), (100, 22, 1.8), (16, 52, 2.0)]))
SNOW_B = _svg(80, 80, _flakes([(8, 30, 2.2), (30, 8, 2.5), (52, 52, 2.0), (70, 22, 2.3), (40, 70, 2.1), (64, 68, 1.5), (20, 56, 1.4)]))
# the quiet ones - soft clouds that drift across (cloudy) and a warm glow with slow rays in the top corner (sunny)
CLOUD = _svg(360, 120, _clouds([(70, 44, 58, 20), (100, 32, 36, 23), (46, 36, 28, 16), (84, 26, 22, 14), (250, 88, 64, 20), (284, 76, 38, 23), (222, 80, 30, 16)]))
CLOUD_B = _svg(480, 120, _clouds([(150, 30, 44, 13), (176, 22, 26, 14), (128, 26, 20, 10), (392, 62, 50, 14), (420, 54, 28, 15), (366, 58, 22, 10)]))
RAYS = _svg(200, 200, "<g stroke='black' stroke-width='5' stroke-linecap='round'>" + "".join(
    f"<line x1='{100 + 30 * c:.1f}' y1='{100 + 30 * s_:.1f}' x2='{100 + (92 if a % 2 == 0 else 74) * c:.1f}' y2='{100 + (92 if a % 2 == 0 else 74) * s_:.1f}'/>" for a, (c, s_) in
    enumerate([(__import__('math').cos(a * __import__('math').pi / 6), __import__('math').sin(a * __import__('math').pi / 6)) for a in range(12)])) + "</g>")
WIND_A = _svg(240, 96, _gusts([("M8 14 q22 -7 44 0 t40 1", 1.5), ("M118 42 q18 -6 38 0 t30 0", 1.2), ("M40 72 q26 -8 52 0 t44 2", 1.5), ("M168 86 q14 -5 30 0 t24 0", 1.0)], 1.3))
WIND_B = _svg(180, 72, _gusts([("M16 22 q16 -5 32 0 t26 0", 1.0), ("M100 54 q14 -4 28 0 t22 0", 0.9)], 1.0))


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
        f".wxfx.r::before{{-webkit-mask:{RAIN_A} 0 0/120px 120px repeat;mask:{RAIN_A} 0 0/120px 120px repeat;opacity:.26;animation:wxr1 .58s linear infinite}}",
        f".wxfx.r::after{{-webkit-mask:{RAIN_B} 0 0/90px 90px repeat;mask:{RAIN_B} 0 0/90px 90px repeat;opacity:.15;animation:wxr2 .92s linear infinite}}",
        f".wxfx.s::before{{-webkit-mask:{SNOW_A} 0 0/120px 120px repeat;mask:{SNOW_A} 0 0/120px 120px repeat;opacity:.5;animation:wxs1 6.5s linear infinite}}",
        f".wxfx.s::after{{-webkit-mask:{SNOW_B} 0 0/80px 80px repeat;mask:{SNOW_B} 0 0/80px 80px repeat;opacity:.34;animation:wxs2 10s linear infinite}}",
        f".wxfx.w::before{{-webkit-mask:{WIND_A} 0 0/240px 96px repeat;mask:{WIND_A} 0 0/240px 96px repeat;opacity:.17;animation:wxw1 1.7s linear infinite}}",
        f".wxfx.w::after{{-webkit-mask:{WIND_B} 0 0/180px 72px repeat;mask:{WIND_B} 0 0/180px 72px repeat;opacity:.09;animation:wxw2 2.9s linear infinite}}",
        # cloudy: two soft clouds drift left to right, one tile a pass, very faint
        ".wxfx.c::before{left:-360px;right:-6px;top:0;bottom:0} .wxfx.c::after{left:-480px;right:-6px;top:0;bottom:0}",
        f".wxfx.c::before{{-webkit-mask:{CLOUD} 0 0/360px 120px repeat-x;mask:{CLOUD} 0 0/360px 120px repeat-x;opacity:.085;animation:wxc1 46s linear infinite}}",
        f".wxfx.c::after{{-webkit-mask:{CLOUD_B} 0 0/480px 120px repeat-x;mask:{CLOUD_B} 0 0/480px 120px repeat-x;opacity:.06;animation:wxc2 82s linear infinite}}",
        # sunny: a warm glow in the top corner with slow-turning rays - the only layer not in the page's ink
        ".wxfx.u::before{width:180px;height:180px;right:-60px;top:-60px;left:auto;bottom:auto;background:#f5b301;opacity:.12;animation:wxu1 60s linear infinite}",
        f".wxfx.u::before{{-webkit-mask:{RAYS} center/100% 100% no-repeat;mask:{RAYS} center/100% 100% no-repeat}}",
        ".wxfx.u::after{width:150px;height:150px;right:-40px;top:-40px;left:auto;bottom:auto;border-radius:50%;background:radial-gradient(circle,rgba(245,179,1,.34) 0%,rgba(245,179,1,.12) 45%,rgba(245,179,1,0) 70%);animation:wxu2 7s ease-in-out infinite alternate}",
        "/* each layer slides exactly one tile along its own (leaning) axis, so the loop has no seam and never runs out */",
        "@keyframes wxr1{from{transform:skewX(-14deg) translate3d(0,0,0)}to{transform:skewX(-14deg) translate3d(0,120px,0)}} @keyframes wxr2{from{transform:skewX(-14deg) translate3d(0,0,0)}to{transform:skewX(-14deg) translate3d(0,90px,0)}}",
        "@keyframes wxs1{" + "".join(f"{p}%{{transform:translate3d({x}px,{y}px,0)}}" for p, x, y in ((0, 0, 0), (12.5, 7, 15), (25, 12, 30), (37.5, 15, 45), (50, 12, 60), (62.5, 5, 75), (75, -3, 90), (87.5, -4, 105), (100, 0, 120))) + "}"
        " @keyframes wxs2{" + "".join(f"{p}%{{transform:translate3d({x}px,{y}px,0)}}" for p, x, y in ((0, 0, 0), (16.6, -5, 13.3), (33.3, -9, 26.7), (50, -8, 40), (66.6, -3, 53.3), (83.3, 2, 66.7), (100, 0, 80))) + "}",
        "@keyframes wxc1{from{transform:translate3d(0,0,0)}to{transform:translate3d(360px,0,0)}} @keyframes wxc2{from{transform:translate3d(0,0,0)}to{transform:translate3d(480px,0,0)}} @keyframes wxu2{from{opacity:.8;transform:scale(.96)}to{opacity:1;transform:scale(1.06)}} @keyframes wxu1{from{transform:rotate(0)}to{transform:rotate(360deg)}}",
        "@keyframes wxw1{from{transform:skewY(-4deg) translate3d(0,0,0)}to{transform:skewY(-4deg) translate3d(240px,0,0)}} @keyframes wxw2{from{transform:skewY(-4deg) translate3d(0,0,0)}to{transform:skewY(-4deg) translate3d(180px,0,0)}}",
        ".wxfx.r::before,.wxfx.r::after{transform:skewX(-14deg)} .wxfx.w::before,.wxfx.w::after{transform:skewY(-4deg)}",
        "/* a finished game has no weather left to show; the board marks it done, the Live header drops the layer itself */",
        ".card.done .wxfx{display:none}",
        # the boards draw a card only while it is near the screen (template.html: content-visibility:auto). A card wearing weather is
        # always drawn, so its loop is never parked and restarted as the page scrolls.
        ".card:has(> .hd > .wxfx){content-visibility:visible}",
        "@media (prefers-reduced-motion: reduce){ .wxfx::before,.wxfx::after{animation:none !important} }",
    ]) + "\n"
