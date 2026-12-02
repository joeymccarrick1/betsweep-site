"""A soccer player's specific position, read from where ESPN draws him in his side's eleven.

Owner 11/23 7:37 AM: "Can we get more specific with positions in nba and soccer? I want forward/striker, Right wing/Right mid,
center mid/center attacking mid, right back, ect."

ESPN names eleven places a side: "G", "CD-L", "LB", "LM", "AM-R", "CF-L", "F" ... The same code means different jobs in different
shapes, so a place is read together with the other ten. Checked 11/23 against the 1,710 elevens of the Bundesliga, La Liga, Serie A and
MLS seasons (18 distinct shapes; the six commonest are 92% of them) and against players whose job is not in doubt:

    4-2-3-1   LM RM = the two holding midfielders (Tchouameni, Kimmich)      AM-L AM-R = the wings (Vinicius, Olise)   AM = the ten
    4-3-3     LM RM = the outer two of a midfield three (Pedri, McTominay)   LF RF = the wings (Yamal, Bouanga)
    3-4-3     LM RM = wing-backs (Dimarco)                                   CF-L CF-R beside a central F = the wings
    3-5-2     LM RM = wing-backs                                             CF-L CF-R with no central F = two strikers (Lautaro)
    4-4-2     LM RM = wide midfielders                                       CF-L CF-R = two strikers
    a back five (three centre-backs plus LB RB): LB RB = wing-backs, LM RM = wide midfielders

So LM / RM are read by how many other central midfielders the side has: none -> the holding pair, one -> a midfield three, two or more ->
out wide (wing-backs when three centre-backs play and nobody is at full-back).

    role(place, eleven)   one starter's role
    usual(roles)          a player's usual role, from his starts oldest first
    GROUP[role]           the four groups the model's priors and the grader use (unchanged by any of this)

The role is for the page: what a visitor reads beside a name, and whom a player is ranked among. No model number depends on it.
"""
import collections
import re
import unicodedata

ROLES = ("GK", "CB", "LB", "RB", "LWB", "RWB", "CDM", "CM", "LM", "RM", "CAM", "LW", "RW", "ST")
NAMES = {"GK": "Goalkeeper", "CB": "Center back", "LB": "Left back", "RB": "Right back", "LWB": "Left wing-back", "RWB": "Right wing-back",
         "CDM": "Defensive midfielder", "CM": "Center midfielder", "LM": "Left midfielder", "RM": "Right midfielder", "CAM": "Attacking midfielder",
         "LW": "Left wing", "RW": "Right wing", "ST": "Striker", "SUB": "Substitute: no start on file this season, so no position to go on"}
GROUP = {"GK": "GK", "CB": "DEF", "LB": "DEF", "RB": "DEF", "LWB": "DEF", "RWB": "DEF", "CDM": "MID", "CM": "MID", "LM": "MID", "RM": "MID", "CAM": "MID",
         "LW": "FWD", "RW": "FWD", "ST": "FWD"}
CENTRAL = ("CM", "CM-L", "CM-R", "DM", "SW", "M")          # ESPN's "SW" is a holding midfielder in the shapes it appears in (Sano, Mandragora, Zielinski)
USUAL_OVER = 10                                            # a player's usual role is read from his last ten starts


def role(place, eleven):
    """ESPN's place for one starter, and the places of his side's whole eleven -> his role, or None when the place is not one this reads"""
    c = str(place or "").upper().strip()
    S = [str(x or "").upper().strip() for x in (eleven or [])]
    three = "CD" in S and ("CD-L" in S or "CD-R" in S)                      # three centre-backs
    if c in ("G", "GK"): return "GK"
    if c in ("CD", "CD-L", "CD-R"): return "CB"
    if c in ("LB", "RB"): return ("LWB" if c == "LB" else "RWB") if three else c
    if c in ("LWB", "RWB"): return c
    if c in ("DM", "SW"): return "CDM"
    if c in ("CM", "CM-L", "CM-R", "M"): return "CM"
    if c == "AM": return "CAM"
    if c in ("AM-L", "AM-R"):                                               # beside a central ten they are the wings; a pair on their own are two tens
        return ("LW" if c == "AM-L" else "RW") if "AM" in S else "CAM"
    if c in ("LF", "LW"): return "LW"
    if c in ("RF", "RW"): return "RW"
    if c in ("F", "CF", "ST", "RCF", "LCF"): return "ST"
    if c in ("CF-L", "CF-R"):
        return ("LW" if c == "CF-L" else "RW") if "F" in S else "ST"
    if c in ("LM", "RM"):
        central = sum(1 for x in S if x in CENTRAL)
        if central == 0: return "CDM"
        if central == 1: return "CM"
        if three and "LB" not in S and "RB" not in S: return "LWB" if c == "LM" else "RWB"
        return c
    return None


def usual(roles):
    """a player's usual role from the roles of his starts, oldest first: the one he has started most in his last ten; a tie goes to the
    one he started in more recently. None when he has no start to go on."""
    r = [x for x in (roles or []) if x][-USUAL_OVER:]
    if not r: return None
    n = collections.Counter(r)
    best = max(n.values())
    for x in reversed(r):
        if n[x] == best: return x


def starts(matches):
    """{player id: [role of each start, oldest first]} from a season file's matches ({id: {"d", "p": [[team, player, name, place, started, ...]]}}),
    and {player id: (name, team id of his latest start)}"""
    out, who = collections.defaultdict(list), {}
    for mid, m in sorted(matches.items(), key=lambda kv: str(kv[1].get("d") or "")):
        by = collections.defaultdict(list)
        for ln in m.get("p") or []:
            if ln[4]: by[str(ln[0])].append(ln)
        for tid, L in by.items():
            eleven = [x[3] for x in L]
            for x in L:
                r = role(x[3], eleven)
                if r: out[str(x[1])].append(r); who[str(x[1])] = (x[2], tid)
    return dict(out), who


# ---- finding the same player under two spellings (the Premier League's numbers come from a data set that names players its own way)
LETTERS = {"ß": "ss", "ø": "o", "đ": "d", "ð": "d", "ł": "l", "ı": "i", "æ": "ae", "œ": "oe", "þ": "th"}      # letters NFKD leaves as they are


def fold(name):
    """a name for matching: lower case, no accents, no punctuation - 'Pascal Groß' and 'Pascal Gross' are one man"""
    x = "".join(LETTERS.get(ch, ch) for ch in str(name or "").lower())
    x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", x.replace("-", " "))).strip()


def find(names, club):
    """One player among a club's ESPN names ({folded name: anything}); `names` are the spellings on hand, fullest first. In order: the
    same name; the same name with the spaces closed ('Da Silva', 'Dasilva'); every word of one inside the other, when only one man at
    the club fits ('Abdul Fatawu' in 'Abdul Fatawu Issahaku'); the same surname, when only one man at the club has it. Returns the
    club's key or None - a player it cannot place is left without a role rather than given a neighbour's. (Then a one-word name that
    is a word of one man's name only: 'Fatawu' for 'Fatawu Issahaku'.)"""
    mine = [fold(n) for n in names if fold(n)]
    for n in mine:
        if n in club: return n
    tight = {k.replace(" ", ""): k for k in club}
    for n in mine:
        if n.replace(" ", "") in tight: return tight[n.replace(" ", "")]
    for n in mine:
        w = set(n.split())
        c = [k for k in club if w <= set(k.split()) or set(k.split()) <= w]
        if len(w) >= 2 and len(c) == 1: return c[0]
    for n in mine:                                         # the surname of any spelling ('Andrés' for 'Chema Andrés'), when one man has it
        last = n.split(" ")[-1]
        c = [k for k in club if k.split(" ")[-1] == last]
        if len(last) > 3 and len(c) == 1: return c[0]
    for n in mine:                                         # a one-word name ('Fatawu') that is a word of one man's name only
        if " " not in n and len(n) > 3:
            c = [k for k in club if n in k.split(" ")]
            if len(c) == 1: return c[0]
    return None


# ---- a club's players in one position against what the opponent allows to that position (owner 12/1 1:22 PM, on a board card whose
# pills read "ARS #3 vs BRE #13" for the whole club: "I want this to be Arsenal LWs vs Brentford def against LWs for each of the
# potential stats. And then it should be different for Havertz. Arsenal ST vs Brentford def against ST. We can group similar positions
# if there isn't data. So LM and LW can be grouped. CM and CAM/CDM can be grouped. But only if there's not good data.")
# The exact role is used when both clubs have enough starts in it; otherwise the next wider set that does.
WIDER = {"ST": [("ST", ("ST",)), ("FWD", ("ST", "LW", "RW"))],
         "LW": [("LW", ("LW",)), ("LW/LM", ("LW", "LM")), ("WIDE", ("LW", "LM", "RW", "RM"))],
         "LM": [("LM", ("LM",)), ("LW/LM", ("LW", "LM")), ("WIDE", ("LW", "LM", "RW", "RM"))],
         "RW": [("RW", ("RW",)), ("RW/RM", ("RW", "RM")), ("WIDE", ("LW", "LM", "RW", "RM"))],
         "RM": [("RM", ("RM",)), ("RW/RM", ("RW", "RM")), ("WIDE", ("LW", "LM", "RW", "RM"))],
         "CAM": [("CAM", ("CAM",)), ("C-MID", ("CM", "CAM", "CDM"))],
         "CM": [("CM", ("CM",)), ("C-MID", ("CM", "CAM", "CDM"))],
         "CDM": [("CDM", ("CDM",)), ("C-MID", ("CM", "CAM", "CDM"))],
         "LB": [("LB", ("LB",)), ("LB/LWB", ("LB", "LWB")), ("FB", ("LB", "LWB", "RB", "RWB"))],
         "LWB": [("LWB", ("LWB",)), ("LB/LWB", ("LB", "LWB")), ("FB", ("LB", "LWB", "RB", "RWB"))],
         "RB": [("RB", ("RB",)), ("RB/RWB", ("RB", "RWB")), ("FB", ("LB", "LWB", "RB", "RWB"))],
         "RWB": [("RWB", ("RWB",)), ("RB/RWB", ("RB", "RWB")), ("FB", ("LB", "LWB", "RB", "RWB"))],
         "CB": [("CB", ("CB",))]}
MU_STATS = ("goal", "assist", "shots", "sot")
MU_MIN = 5                                                 # starts in the set, for the club and against the opponent, before it is used
# ---- the whole club at a glance (owner 12/2 10:28 AM: "Can we do matchup by stat for the other sports like we do with NFL"): the NFL
# card's fold lists every position against the other defense in every stat. For a soccer club that is five sets of positions - the
# widest ones the per-player pill falls back to, so every outfield starter is in exactly one and every club has enough starts in each.
GRID = (("ST", ("ST",), "Strikers"), ("WIDE", ("LW", "LM", "RW", "RM"), "Wingers and wide midfielders"), ("C-MID", ("CM", "CAM", "CDM"), "Central midfielders"),
        ("FB", ("LB", "LWB", "RB", "RWB"), "Full-backs and wing-backs"), ("CB", ("CB",), "Center backs"))


def grid_meta(have=True):
    """what a board says about its clubs' position rows (board["mu"]): the sets in the order a card lists them, their names and the
    positions in each - or, with have False, that the rows were tried and there are none (order empty: a card then draws no fold)"""
    return {"by": "role", "order": [x[0] for x in GRID] if have else [], "names": {x[0]: x[2] for x in GRID}, "sets": {x[0]: list(x[1]) for x in GRID}, "stats": list(MU_STATS), "min": MU_MIN}


class RoleRanks:
    """Built once from a season file's matches. matchup(role, club id, opponent id) ->
    {"b": label of the set used, "exact": bool, "n": [club's starts in it, starts against the opponent in it],
     "goal" | "assist" | "shots" | "sot": [club's rank, of how many, opponent's rank, of how many, club's per 90, opponent allows per 90]}
    or None. Ranks are among the clubs with MU_MIN starts in the set: 1 = the club's players in it produce the most / the opponent
    allows the most (the board's scale). Starters only, per 90 minutes they played. For the page alone: no number depends on it."""
    def __init__(self, matches):
        self.f, self.a = collections.defaultdict(dict), collections.defaultdict(dict)       # [club][role] = [starts, min, g, a, sh, sot]
        for m in (matches or {}).values():
            if m.get("hs") is None or not m.get("h") or not m.get("a"): continue
            for tid, opp in ((str(m["h"]), str(m["a"])), (str(m["a"]), str(m["h"]))):
                xi = [r for r in m.get("p") or [] if str(r[0]) == tid and r[4]]; eleven = [r[3] for r in xi]
                for r in xi:
                    ro = role(r[3], eleven)
                    if not ro or ro == "GK" or len(r) < 10: continue
                    for T, k in ((self.f, tid), (self.a, opp)):
                        z = T[k].setdefault(ro, [0, 0, 0, 0, 0, 0])
                        z[0] += 1; z[1] += int(r[5] or 0); z[2] += int(r[6] or 0); z[3] += int(r[7] or 0); z[4] += int(r[8] or 0); z[5] += int(r[9] or 0)
        self._rk = {}

    def _sum(self, T, club, roles):
        z = [0, 0, 0, 0, 0, 0]
        for ro in roles:
            for i, v in enumerate(T.get(club, {}).get(ro) or ()): z[i] += v
        return z

    def _ranks(self, side, roles):
        """{club: {stat: [rank, n, per 90]}} for one side ('f' or 'a') and one set of roles"""
        key = (side, roles)
        if key in self._rk: return self._rk[key]
        T = self.f if side == "f" else self.a
        tot = {c: z for c in T for z in [self._sum(T, c, roles)] if z[0] >= MU_MIN and z[1] > 0}
        out = {c: {} for c in tot}
        for i, st in enumerate(MU_STATS):
            # ties (plenty of clubs' left backs have no goal) are split by shots on target, then shots
            order = sorted(tot, key=lambda c: (-tot[c][2 + i] / tot[c][1], -tot[c][5] / tot[c][1], -tot[c][4] / tot[c][1], c))
            for n, c in enumerate(order): out[c][st] = [n + 1, len(order), round(tot[c][2 + i] * 90.0 / tot[c][1], 2)]
        self._rk[key] = out
        return out

    def grid(self, club):
        """One club's row in every set of GRID, both ways: {"off": {set: {stat: [rank, per 90, None, of how many]}}, "def": {...}} -
        what its starters in those positions produce, and what it allows the other side's. The shape of the NBA board's position rows
        (sports/nba/model.position_grid: [rank, number, rank over a recent stretch]); a soccer season has too few starts a position for
        a recent stretch to mean anything, so that place is empty. A set the club has under MU_MIN starts in is left out."""
        club = str(club); out = {"off": {}, "def": {}}
        for label, roles, _ in GRID:
            for side, key in (("f", "off"), ("a", "def")):
                R = self._ranks(side, roles)
                if club in R and len(R) >= 8: out[key][label] = {st: [R[club][st][0], R[club][st][2], None, R[club][st][1]] for st in MU_STATS}
        return out if (out["off"] or out["def"]) else None

    def matchup(self, ro, club, opp):
        club, opp = str(club), str(opp)
        for label, roles in WIDER.get(ro or "", ()):
            F, A = self._ranks("f", roles), self._ranks("a", roles)
            if club in F and opp in A and len(F) >= 8 and len(A) >= 8:
                d = {"b": label, "exact": label == ro, "n": [self._sum(self.f, club, roles)[0], self._sum(self.a, opp, roles)[0]]}
                for st in MU_STATS: d[st] = F[club][st][:2] + A[opp][st][:2] + [F[club][st][2], A[opp][st][2]]
                return d
        return None
