#!/usr/bin/env python3
"""FanDuel rungs the Leg Board has no room for, priced the Leg Board's own way (12/5).

Why: the owner, 12/5 8:49 AM: "I feel like we're missing some available legs." The sheet's 'V2 - Leg Board' scores 1,600 rows, so
every FanDuel pull (FanDuelOdds.gs, BOARD_ROWS) trims rungs off the deepest ladders to fit. On 12/5 that was 687 of the 2,138 yardage
and catch rungs FanDuel priced between -350 and +350 (619 of them plus money). They never reached the site. FanDuel's links tab
(in/links.json) still has every one, with its price and betslip IDs. This module prices them for the builder.

How a rung is priced: exactly as the Leg Board prices one (its formulas, read 12/5):
  H  Model proj        - the Leg Board's own number for the player and market. A cut rung's player-market always keeps at least two rungs
                         on the board (the trim never takes a ladder below two), so H is read off the board, never rebuilt.
  AD Raw model hit %   - 1 - 'AUTO - OU Calibration'[z][market], z = ROUND((X - 0.5 - H) / SQRT(H), 1) held to [-10, 20], the table's
                         last z at or below it (MATCH type 1)
  AE..AH history       - this season's games before the projection week ('AUTO - Player Game Log') and his 2025 games ('AUTO - Prior Games
                         2025'): the share that cleared X - 0.5, shrunk toward AD with 'AUTO - Settings'!B251 pseudo-games; SD / mean
  K  Model hit %       - AD, unless he has history and AD is 0.50-0.97: then the logistic on 'AUTO - Settings'!B244:B250
Two of those tables are not in the sheet mirror ('AUTO - OU Calibration', 'AUTO - Prior Games 2025'), so a copy of each sits in
sheetcopy/ (read from the sheet 12/5). Every build first prices every yardage and catch rung that IS on the board and compares the
result with the board's own shown % and fair odds. One rung off and no extra rung is added that build (the sheet or a copied table has
changed; copy them again). 12/5: 1,065 of 1,065.

Markets: Passing Yards, Rushing Yards, Receiving Yards, Receptions. (Longest Reception prices off a catch-length table and lost one
rung on 12/5; anytime and 2+/3+ TD legs already come from the links tab in build_builder.py.)
"""
import json
import math
import os
import re
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
COPY = os.path.join(HERE, "sheetcopy")
COL = {"Passing Yards": 1, "Rushing Yards": 2, "Receiving Yards": 3, "Receptions": 4}          # 'AUTO - OU Calibration' column after z
LOGC = {"Passing Yards": 7, "Rushing Yards": 11, "Receiving Yards": 15, "Receptions": 14}      # game log: H pass yds, L rush yds, P rec yds, O receptions
PRIORC = {"Passing Yards": 2, "Rushing Yards": 3, "Receiving Yards": 4, "Receptions": 5}         # 'AUTO - Prior Games 2025' C..F
WINDOW = (-350, 350)        # FanDuelOdds.gs ALT_MIN / ALT_MAX: the rungs the odds pull keeps for the board


def vals(path):
    d = json.load(open(path, encoding="utf-8"))
    return d["values"] if isinstance(d, dict) else d


def num(x):
    if isinstance(x, bool): return None
    if isinstance(x, (int, float)): return float(x)
    s = str(x).strip().replace(",", "")
    if s == "": return None
    try: return float(s)
    except Exception: return None


def sround(x, nd):
    """the sheet's ROUND: half away from zero, on 15 significant digits first (100 * 0.936 / 0.064 is 1462.4999999999998 in binary)"""
    q = Decimal(1).scaleb(-nd)
    v = Decimal(format(abs(x), ".15g")).quantize(q, rounding=ROUND_HALF_UP)
    return float(v) if x >= 0 else -float(v)


def normname(x):
    x = re.sub(r"\.", "", str(x)).strip(); x = re.sub(r"\s+(jr|sr|ii|iii|iv|v)$", "", x, flags=re.I); return re.sub(r"\s+", " ", x).lower().strip()


def pct_text(p):
    """a fraction as the board shows it: one decimal of a percent"""
    return f"{sround(p * 100, 1):.1f}%"


def fair_text(k):
    return str(int(sround(-100 * k / (1 - k), 0))) if k >= 0.5 else "+" + str(int(sround(100 * (1 - k) / k, 0)))


class Ladder:
    def __init__(self, IN, copy=COPY):
        self.T = [(num(r[0]), [num(x) for x in r[1:5]]) for r in vals(os.path.join(copy, "ou_calibration.json"))[1:] if r and num(r[0]) is not None]
        S = vals(os.path.join(IN, "settings.json"))
        self.W = next(int(num(r[1])) for r in S if r and str(r[0]).strip() == "Projection Week")
        self.b = [num(S[i - 1][1]) for i in range(244, 252)]       # 'AUTO - Settings'!B244:B251
        if any(x is None for x in self.b): raise ValueError("AUTO - Settings B244:B251 not all numbers")
        self.log = {}
        G = vals(os.path.join(IN, "gamelog.json"))
        sn = G[0].index("Source/Notes") if G and "Source/Notes" in G[0] else None
        for r in G[1:]:
            r = list(r) + [""] * 17
            # zerostat.py adds a zero line for a game a player was on the field for and recorded nothing in - to the build's copy of the
            # log only. The sheet's Leg Board never sees those lines, so its prices are matched without them.
            if sn is not None and len(r) > sn and str(r[sn]).startswith("PLAYED, NO STATS"): continue
            w = num(r[0])
            if w is not None and w < self.W: self.log.setdefault(r[1], []).append(r)
        self.prior = {}
        for r in vals(os.path.join(copy, "prior_games_2025.json"))[1:]:
            if r and r[0] and r[0] not in self.prior: self.prior[r[0]] = r

    def raw(self, line, H, mk):                                    # AD
        z = min(20.0, max(-10.0, sround((line - 0.5 - H) / math.sqrt(H), 1)))
        row = None
        for a, cols in self.T:
            if a <= z + 0.00001: row = cols
            else: break
        return None if row is None or row[COL[mk] - 1] is None else sround(1 - row[COL[mk] - 1], 4)

    def history(self, name, mk, line, ad):                         # AE, AF, AG, AH
        h = [x for x in (num(r[LOGC[mk]]) for r in self.log.get(name, [])) if x is not None]
        pr = self.prior.get(name)
        if pr and len(pr) > PRIORC[mk] and str(pr[PRIORC[mk]]).strip() != "":
            h += [x for x in (num(v) for v in str(pr[PRIORC[mk]]).split(";") if str(v).strip() != "") if x is not None]
        if not h: return None
        n = len(h); raw = sum(1 for x in h if x > line - 0.5) / n
        p = min(0.99, max(0.01, ad)); k = self.b[7]
        mean = sum(h) / n; sd = math.sqrt(sum((x - mean) ** 2 for x in h) / n)
        return sround((raw * n + k * p) / (n + k), 4), n, sround(sd / max(mean, 0.000001), 3), sround(raw, 3)

    def price(self, name, mk, line, H):
        """(K, AD, history) for one rung, as the Leg Board computes them"""
        ad = self.raw(line, H, mk)
        if ad is None: return None, None, None
        hist = self.history(name, mk, line, ad)
        if hist is None or ad < 0.5 or ad > 0.97: return ad, ad, hist
        ae, _, ag, _ = hist
        p = min(0.99, max(0.01, ad)); c = min(0.99, max(0.01, ae)); v = min(3, max(0, ag)); b = self.b
        x = (b[0] + b[1] * math.log(p / (1 - p)) + b[2] * math.log(c / (1 - c)) + b[3] * v
             + b[4] * (mk == "Receptions") + b[5] * (mk == "Receiving Yards") + b[6] * (mk == "Rushing Yards"))
        return sround(1 / (1 + math.exp(-x)), 4), ad, hist


def verify(L, board):
    """every yardage and catch rung on the board, priced here and compared with the board's shown % and fair odds"""
    n, bad = 0, []
    for r in board[1:]:
        if len(r) < 12 or r[1] not in COL: continue
        H, line = num(r[7]), num(r[2])
        if H is None or line is None or H <= 0: continue
        n += 1
        k, _, _ = L.price(r[0], r[1], line, H)
        if k is None or pct_text(k) != str(r[10]).strip() or fair_text(k) != str(r[11]).strip():
            bad.append((r[0], r[1], line, r[10], None if k is None else pct_text(k)))
    return n, bad


def rows(IN, board, links=None, copy=COPY):
    """(the extra rows, in the board's 18 columns plus "XR" in a 19th, {summary}). No rows unless verify() reproduced the whole board."""
    info = {"checked": 0, "off": 0, "added": 0, "skipped": "", "by_market": {}}
    try:
        L = Ladder(IN, copy)
    except Exception as e:
        info["skipped"] = f"the copied tables did not load ({type(e).__name__}: {e})"; return [], info
    n, bad = verify(L, board)
    info["checked"], info["off"] = n, len(bad)
    if not n or bad:
        info["skipped"] = (f"{len(bad)} of {n} board rungs did not reproduce (first: {bad[0]}) - copy 'AUTO - OU Calibration' and 'AUTO - Prior Games 2025' "
                           "into sheetcopy/ again" if bad else "no yardage or catch rungs on the board to check against")
        return [], info
    have, pm = set(), {}
    for r in board[1:]:
        if len(r) < 18 or r[1] not in COL: continue
        have.add((normname(r[0]), r[1], int(num(r[2]) or 0)))
        H = num(r[7])
        if H is not None and H > 0 and (normname(r[0]), r[1]) not in pm: pm[(normname(r[0]), r[1])] = r
    out = []
    for r in (links if links is not None else vals(os.path.join(IN, "links.json")))[1:]:
        if len(r) < 8 or r[2] not in COL: continue
        x, odds = num(r[3]), num(r[7])
        if x is None or odds is None or not (WINDOW[0] <= odds <= WINDOW[1]): continue
        key = (normname(r[1]), r[2], int(x))
        base = pm.get(key[:2])
        if key in have or base is None: continue
        H = num(base[7]); k, ad, hist = L.price(base[0], r[2], x, H)
        if k is None: continue
        bk = sround(100 / (odds + 100), 4) if odds > 0 else sround(-odds / (-odds + 100), 4)
        edge = sround(k - bk, 4)
        st = base[6]
        verdict = (f"DO NOT BET - {st}" if st in ("OUT", "BYE") else "STRONG VALUE" if edge >= 0.05 else "VALUE" if edge >= 0.02
                   else "FAIR PRICE" if edge >= -0.02 else "PASS - PRICE TOO SHORT")
        out.append([base[0], r[2], str(int(x)), str(int(odds)), base[4], base[5], st, base[7], base[8], base[9], pct_text(k), fair_text(k),
                    pct_text(bk), pct_text(edge), verdict, "", base[16], base[17], "XR"])
        have.add(key); info["by_market"][r[2]] = info["by_market"].get(r[2], 0) + 1
    info["added"] = len(out)
    return out, info


def report(info):
    if info.get("skipped"): return f"extra rungs: none added - {info['skipped']}"
    bm = ", ".join(f"{m} {c}" for m, c in sorted(info["by_market"].items(), key=lambda kv: -kv[1]))
    return (f"extra rungs: {info['added']} FanDuel rungs past the Leg Board's 1,600 rows priced the board's way ({bm}); "
            f"the board itself reproduced {info['checked']} of {info['checked']}")


if __name__ == "__main__":
    import sys
    IN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "in")
    xs, inf = rows(IN, vals(os.path.join(IN, "legboard.json")))
    print(report(inf))
