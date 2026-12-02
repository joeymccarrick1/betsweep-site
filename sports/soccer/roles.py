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
    detailed(eleven)      whether ESPN has drawn the eleven place by place yet (before that it is G / D / M / F only)
    xi_rows(L, pid_of)    a posted line-up as the pages draw it on the pitch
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


COARSE = ("G", "D", "M", "F")


def detailed(eleven):
    """ESPN has drawn this eleven place by place ("CD-L", "AM-R" ...) and not only by line. Until some way before kickoff it gives each
    starter one of G / D / M / F and nothing else (seen 12/2: three of four matches still had only those 13 minutes out), and role()
    would call every M a centre midfielder and every F a striker - so a starter keeps his usual role until the places are in."""
    # A code only counts when it is a place this module reads (12/2 evening, the first live MLS eleven: ESPN gave all eleven New England
    # starters "SUB" beside a formation and formation numbers 1-11 - read as drawn places, that made a pitch out of nothing; with them
    # left aside the formation's own table places every starter).
    S = [str(c or "").upper().strip() for c in (eleven or [])]
    return any(x and x not in COARSE and role(x, S) is not None for x in S)


# ---- ESPN's formation places (owner 12/2, the pitch). Before kickoff ESPN gives each starter only his line (G / D / M / F) - and his
# place in the formation, 1 to 11. After kickoff it gives the drawn place too ("CD-L", "AM-R"). The two were set side by side on
# 12/2 for every eleven that had both, and a formation's numbers always meant the same places:
#     4-2-3-1 (6 elevens: Chelsea, Liverpool, Sunderland, Man City, Real Sociedad, Real Madrid)   3-4-2-1 (3: Palace, Forest, Leeds)   5-4-1 (1: Hull)
# So with the formation and the eleven's numbers a side can be drawn exactly an hour before kickoff. The table below is those three;
# sports/places.py adds every formation the feed's line-ups show both for (feeds-sports: places.json), and a formation it has not
# met yet is drawn from each starter's usual role and SAID to be (sport_pitch.py).
PLACES = {"4-2-3-1": {"1": "G", "2": "RB", "3": "LB", "4": "LM", "5": "CD-R", "6": "CD-L", "7": "AM-R", "8": "RM", "9": "F", "10": "AM", "11": "AM-L"},
          "3-4-2-1": {"1": "G", "2": "RM", "3": "LM", "4": "CD-L", "5": "CD", "6": "CD-R", "7": "CM-R", "8": "CM-L", "9": "F", "10": "CF-R", "11": "CF-L"},
          "5-4-1": {"1": "G", "2": "RB", "3": "LB", "4": "CD-L", "5": "CD", "6": "CD-R", "7": "RM", "8": "CM-R", "9": "F", "10": "CM-L", "11": "LM"}}


def places(table=None):
    """the built-in formations with a learned table laid over them ({formation: {place number: ESPN's drawn place}})"""
    out = {f: dict(m) for f, m in PLACES.items()}
    for f, m in (table or {}).items():
        if isinstance(m, dict) and len(m) == 11 and all(str(k) in m for k in range(1, 12)): out[str(f)] = {str(k): str(v) for k, v in m.items()}
    return out


def fine(formation, eleven, numbers, table=None):
    """ESPN's drawn places for an eleven: its own when it has drawn them; else read off the formation's table from each starter's
    place number; else None (nothing to go on but the lines). eleven / numbers: each starter's place and formation place, in one order."""
    S = [str(c or "").upper().strip() for c in (eleven or [])]
    if detailed(S): return S
    T = places(table).get(str(formation or "").strip())
    N = [str(n or "").strip() for n in (numbers or [])]
    if not T or len(N) != len(S) or sorted(N, key=lambda x: (len(x), x)) != [str(k) for k in range(1, 12)]: return None
    got = [T[n] for n in N]
    # the lines must agree with the table (a D is never drawn as a forward): if they do not, the table is not this side's shape
    line = lambda c: "G" if c == "G" else "D" if c in ("CD", "CD-L", "CD-R", "LB", "RB", "LWB", "RWB") else "F" if c in ("F", "CF", "CF-L", "CF-R", "LF", "RF", "ST") else "M"
    if any(a in COARSE and a != line(b) and not (a == "D" and b in ("LM", "RM")) and not (a == "M" and line(b) == "F") and not (a == "F" and line(b) == "M") for a, b in zip(S, got)): return None
    return got


def learn(table, seen, files, cap=60):
    """Add what the feed's line-ups show to the learned table. files: parsed lineups.json files. table: {formation: {number: place}};
    seen: {formation: [match:side keys already counted]} -> (table, seen, notes). A formation enters the table once an eleven shows both
    its numbers and its drawn places; a later eleven that disagrees is noted and does not change it (the first reading stands until
    someone looks: three shapes on 12/2 were unanimous over ten elevens)."""
    table = {f: dict(m) for f, m in (table or {}).items()}; seen = {f: list(v) for f, v in (seen or {}).items()}; notes = []
    for F in files or []:
        for m in (F or {}).get("matches") or []:
            for t in m.get("teams") or []:
                xi = t.get("xi") or []; f = str(t.get("formation") or "").strip()
                codes = [str(p.get("pos") or "").upper().strip() for p in xi]; nums = [str(p.get("fp") or "").strip() for p in xi]
                if not f or len(xi) != 11 or not detailed(codes) or any(c in ("D", "M", "") or role(c, codes) is None for c in codes) or sorted(nums, key=lambda x: (len(x), x)) != [str(k) for k in range(1, 12)]: continue
                key = f"{m.get('id')}:{t.get('ha')}"
                if key in seen.get(f, []): continue
                got = dict(zip(nums, codes)); base = places().get(f) if f in PLACES else table.get(f)
                if base is None: table[f] = got; notes.append(f"{f}: learned from {t.get('abbr')} ({m.get('id')})")
                elif base != got: notes.append(f"{f}: {t.get('abbr')} ({m.get('id')}) is drawn differently - " + ", ".join(f"{k} {base[k]}/{got[k]}" for k in sorted(got, key=int) if base.get(k) != got[k])); continue
                seen[f] = (seen.get(f, []) + [key])[-cap:]
    return table, seen, notes


def xi_rows(L, pid_of):
    """A posted line-up as the pages draw it on the pitch (owner 12/2 12:41 PM, with a picture of another app's line-up screen: "can
    boards and builder look like this? You'll see stats by clicking on a player"):
        {"at": when the feed first had it, "home": side, "away": side}
        side = {"f": ESPN's formation, "p": [[name, shirt, ESPN's place, ESPN's formation place, the board's id for him or None] x the eleven],
                "b": [[name, shirt, the board's id or None] x the bench]}
    Once the match is under way a starter who has gone off carries a sixth item, 1, and a substitute who has come on a fourth, 1
    (12/2 evening: the pitch stays on the card after kickoff - it used to vanish at the whistle).
    Where each starter stands is worked out on the page (sport_pitch.py), so the page's own check with ESPN draws the same way.
    pid_of(team row, player row) -> the board's id for him, or None. None when the line-up is not posted."""
    if not L or not L.get("posted"): return None
    out = {"at": L.get("posted_at")}
    # who has gone off / come on is read only once the match is under way: before kickoff ESPN's two flags are not yes-or-no values and
    # the feed stores both as true for every player (seen on every eleven of 12/2)
    live = str(L.get("state") or "") in ("in", "post")
    for t in L.get("teams") or []:
        if t.get("ha") not in ("home", "away") or len(t.get("xi") or []) < 11: continue
        num = lambda p: str(p.get("no")) if p.get("no") not in (None, "") else None
        out[t["ha"]] = {"f": t.get("formation"),
                        "p": [[p.get("name"), num(p), str(p.get("pos") or "").upper().strip() or None, str(p.get("fp")) if p.get("fp") else None, pid_of(t, p)] + ([1] if live and p.get("off") is True else []) for p in t["xi"]],
                        "b": [[p.get("name"), num(p), pid_of(t, p)] + ([1] if live and p.get("on") is True else []) for p in t.get("bench") or []]}
    return out if ("home" in out and "away" in out) else None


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


# short forms of a first name a sportsbook may write out, or the other way round ('Joe Willock' on the board, 'Joseph Willock' at FanDuel)
NICK = {"joe": "joseph", "tom": "thomas", "kostas": "konstantinos", "mike": "michael", "eddie": "edward", "charlie": "charles", "bobby": "robert",
        "billy": "william", "jimmy": "james", "tony": "anthony", "andy": "andrew", "freddie": "frederick", "alfie": "alfred", "danny": "daniel",
        "johnny": "john", "jonny": "jonathan", "matty": "matthew", "nacho": "ignacio", "alex": "alejandro", "pepe": "jose"}


def _edit1(a, b):
    """one letter changed, added or dropped"""
    if a == b or abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    lo, hi = (a, b) if len(a) < len(b) else (b, a)
    return any(hi[:i] + hi[i + 1:] == lo for i in range(len(hi)))


def _close(a, b):
    """one word in two spellings: the same, or one letter apart when both are six letters or more ('Yeremy', 'Yeremi')"""
    return a == b or (min(len(a), len(b)) >= 6 and _edit1(a, b))


def _near(a, b):
    """two first names that are one man's: the same; one the start of the other ('Oli', 'Oliver'; 'Chris', 'Christopher'); one letter
    apart at five letters or more ('Micky', 'Mickey'; 'Emmanuel', 'Emanuel'); or a short form in NICK ('Joe', 'Joseph')"""
    if a == b: return True
    if len(a) >= 3 and len(b) >= 3 and (a.startswith(b) or b.startswith(a)): return True
    if min(len(a), len(b)) >= 5 and _edit1(a, b): return True
    return NICK.get(a) == b or NICK.get(b) == a


def pair_listed(squad, pool):
    """Board players against the names a SPORTSBOOK lists for one match. `squad` is one (full name, known-as name) per player, both
    clubs together; `pool` the book's folded names. Returns one of the pool's names, or None, per player.

    find() above is for one club's whole squad, where "the only Henderson at the club" means something. A book lists some players of
    both clubs and gives no club, so find()'s looser rules name the wrong man (12/2, on real prices: Dean Henderson, Palace's keeper,
    took Jordan Henderson's; a 'James' took James Justin's). Here the rules run strictest first over the whole match, a name taken by
    one rule is out of reach of the next, and a name two players could take goes to neither:
      1  the same name - the full name, then the known-as name
      2  the same with the spaces closed ('Da Silva', 'Dasilva') or the same words in another order ('Tanaka Ao', 'Ao Tanaka')
      3  the book's name carries his known-as name AND something else that is his: another word of his full name ('Haaland' with
         'Erling' in 'Erling Braut Haaland'; 'Costinha' with 'Joao' in 'Joao Pedro Costinha'; 'Gabriel' with 'Magalhaes'), or a first
         name that is his first name ('Willock' with 'Joseph' for Joe). An initial in the known-as name ('B.Fernandes') must start one
         of the other words. So 'Henderson' alone never gives Dean Henderson Jordan Henderson's price, and Chelsea's 'Joao Pedro' never
         takes 'Joao Pedro Costinha'.
         With no known-as name apart from the full one: every word of one name inside the other, two words or more each side, or the
         same surname with first names that are one man's.
    A player the rules cannot place gets no price from the book rather than a neighbour's."""
    pool = set(k for k in pool if k)
    full = [fold(f) for f, s in squad]
    short = [fold(str(s or "").replace(".", " ")) for f, s in squad]
    out = [None] * len(full)
    def give(fits):
        while True:                                          # again while it places anyone: a name just taken may leave another player one choice
            want = {}
            for i in range(len(full)):
                if out[i] is not None: continue
                c = sorted(k for k in pool if fits(i, k))
                if len(c) == 1: want.setdefault(c[0], []).append(i)
            placed = [(who[0], k) for k, who in want.items() if len(who) == 1]
            for i, k in placed: out[i] = k; pool.discard(k)
            if not placed: return
    give(lambda i, k: full[i] == k)
    give(lambda i, k: short[i] == k)
    tight = lambda x: x.replace(" ", "")
    def shuffled(n, k): return bool(n) and ((len(tight(n)) >= 5 and tight(n) == tight(k)) or (" " in n and sorted(n.split()) == sorted(k.split())))
    give(lambda i, k: shuffled(full[i], k) or shuffled(short[i], k))
    def known(i, k):
        W, F = k.split(" "), [w for w in full[i].split(" ") if w]
        S = [w for w in short[i].split(" ") if w and w not in ("jr", "sr")]
        K, ini = [w for w in S if len(w) > 1], [w for w in S if len(w) == 1]
        if len(W) < 2 or not F: return False
        if not K or set(K) >= set(F):                        # no known-as name apart from the full one
            a, b = set(F), set(W)
            if len(a) < 2: return False
            return a <= b or b <= a or (len(F[-1]) > 3 and F[-1] == W[-1] and _near(F[0], W[0]))
        used = set()
        for w in K:
            j = next((j for j, x in enumerate(W) if j not in used and _close(w, x)), None)
            if j is None: return False
            used.add(j)
        R = [(j, x) for j, x in enumerate(W) if j not in used]
        if any(not any(x.startswith(c) for _, x in R) for c in ini): return False
        if not R: return len(K) >= 2
        return any(len(x) > 3 and any(_close(x, f) for f in F) for _, x in R) or (R[0][0] == 0 and len(F) >= 2 and _near(R[0][1], F[0]))
    give(known)
    return out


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
