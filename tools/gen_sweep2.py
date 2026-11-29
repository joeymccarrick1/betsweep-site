#!/usr/bin/env python3
"""tools/gen_sweep2.py - the team name stickers, second look (owner 11/29 2:28 PM, with a MIN drawing: "I do like the matchup board swoosh
that we've made. Does this look a bit better? Could you use this for all teams?").

His drawing (assets/sw-src/sweep2_min.png): the letters with no outline and the red sweep running UNDER them - a ring on the left, a gentle
wave, then up into an arrow past the last letter. For every team: the team's letters (the letter shapes of his first sticker set,
assets/sw-src/v1/<t>-l.webp, cut to their own box) are set at the drawing's letter height, and the sweep is fitted to their width - its
ring end and its arrow end are kept as drawn, only the flat middle stretches or shrinks. Output, same files and markup as before:
assets/sw/<t>.webp (the red sweep) and assets/sw/<t>-l.webp (the letters' shape, painted in the site's text color by CSS). Prints SW_DIMS.
  python3 tools/gen_sweep2.py"""
import json, os, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "assets", "sw-src"); OUT = os.path.join(HERE, "assets", "sw")
im = np.array(Image.open(os.path.join(SRC, "sweep2_min.png")).convert("RGBA")).astype(int)
r, g, b, a = [im[..., i] for i in range(4)]
red = (r > 150) & (g < 120) & (b < 120) & (a > 100)
X0, X1, Y0, Y1 = 140, 1795, 148, 716               # the drawing's frame: sweep left to right, letter tops to the ring's bottom
LX, LW, LH = 307 - X0, 1553 - 307, 565 - 148         # where his letters sit in that frame (x offset, width, height)
CUT_L, CUT_R = 450 - X0, 1250 - X0                   # the ring end [0, CUT_L) and the arrow end [CUT_R, end) are kept as drawn
sweep = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8); sweep[..., 0], sweep[..., 1], sweep[..., 2] = 237, 28, 36
sweep[..., 3] = np.where(red, a, 0)[Y0:Y1, X0:X1]
SW = Image.fromarray(sweep)
H_OUT = 106                                          # stored height; the page sizes it (50px * h / 132)
dims = {}
for f in sorted(glob.glob(os.path.join(SRC, "v1", "*-l.webp"))):
    t = os.path.basename(f)[:-7].upper()
    L = Image.open(f).convert("RGBA"); al = np.array(L)[..., 3]; ys, xs = np.where(al > 20)
    L = L.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); w = round(L.size[0] * LH / L.size[1]); L = L.resize((w, LH), Image.LANCZOS)
    mid = max(160, (CUT_R - CUT_L) + (w - LW)); W = CUT_L + mid + (SW.size[0] - CUT_R)
    s = Image.new("RGBA", (W, SW.size[1]), (0, 0, 0, 0))
    s.paste(SW.crop((0, 0, CUT_L, SW.size[1])), (0, 0))
    s.paste(SW.crop((CUT_L, 0, CUT_R, SW.size[1])).resize((mid, SW.size[1]), Image.LANCZOS), (CUT_L, 0))
    s.paste(SW.crop((CUT_R, 0, SW.size[0], SW.size[1])), (CUT_L + mid, 0))
    lt = Image.new("RGBA", (W, SW.size[1]), (0, 0, 0, 0)); m = np.array(L); m[..., :3] = 255; lt.paste(Image.fromarray(m), (LX, 0))
    k = H_OUT / SW.size[1]; ow = round(W * k)
    s.resize((ow, H_OUT), Image.LANCZOS).save(os.path.join(OUT, t.lower() + ".webp"), "WEBP", quality=90, method=6)
    lt.resize((ow, H_OUT), Image.LANCZOS).save(os.path.join(OUT, t.lower() + "-l.webp"), "WEBP", quality=90, method=6)
    dims[t] = [ow, H_OUT]
print("SW_DIMS = " + json.dumps(dims, separators=(", ", ": ")))
