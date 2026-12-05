#!/usr/bin/env python3
"""desk.py - the Game Desk (a concept page, /lab/merged/): one game at a time, its board and its bets on one page.

Owner 12/2 9:11 AM, on the first Game Desk (11/9): "Keep it and make it lighter. I do want the game desk to be updated to moreso how
everything else looks on the site aesthetically."

The first Desk was a page of its own making: at run time it fetched the Parlay Builder's page to find the week's data file (3.4 MB),
fetched the whole Matchup Boards page (2 MB) and cut the game cards out of it in the browser, then drew every game's every player and
every rung at once - 57,858 elements with 2,535 legs on the board (the publish gate's ceiling is 40,000) - in its own boxes, with
plain colour squares for the teams, its own check boxes and its own slip bar. Nothing on it was a part the rest of the site uses.

This one is made of the site's own parts and nothing else, a page a game:

  the board     the game's card exactly as build_boards.py drew it for the Matchup Boards (the header with the logos and the line,
                the kickoff line, confidence, Sweep says, the best parlay, the script bar and its plays, the receiver face-off,
                matchup by stat, the projections), cut out of out/matchup-boards.html when the site is built
  the bets      the Parlay Builder itself (build_builder.py's own page script and styles, untouched), run on this game's slice of
                its data: the same game lines grid, the same player cards with the line slider, the books and the flags
  the views     the card's own row of buttons, now four: Game script, Projections (the board's two), Game lines, Player legs (the
                builder's two). One is open at a time; a second tap on the open one closes it, as on the boards. With none open
                the card shows the read: confidence, Sweep says and the best parlay.
  the slip      the one betslip that opens anywhere (slipdrawer.py): its bar and its sheet. The builder's own slip panel is in the
                page (its script needs it) and out of sight: on a page that carries one game's legs it could not price a slip
                that also holds another game's, and would send a part of the slip to the book. The sheet prices every leg.
  the slate     /lab/merged/ is the week's games as scorecards, each a door to its desk. A link made for the first Desk
                (/lab/merged/#KC-LA, or Today's "Game Desk" link /lab/merged/?g=KC-LA) lands on that game's page.

Lighter, measured on the Week 13 board: a game's page is about 4,000 elements (its heaviest, the Thursday game, was 11,727 on the
old Desk and the default view 57,858); it downloads its own game's legs (a tenth of the week's file or less) and nothing from the
two big pages.

Still a concept: noindex, in no menu, out of the sitemap. build_site.py writes the pages with the site's own wrapper (desk.place);
a problem here is printed and the Desk is left out of the build - it never stops the site.

  raw_pages(out_dir)            {"week", "index": html, "games": {gid: html}, "notes": [..]} from out/builder.html,
                                out/builder_data.json and out/matchup-boards.html
  share(text, root_dir, url)    the blocks every Desk page carries alike (the builder's stylesheet and script, the template's
                                scripts) are written once beside the pages, named by their content
"""
import hashlib, html, json, os, re, time
from html.parser import HTMLParser

E = html.escape
ROOT = "/lab/merged/"            # where it lives (the address the first Desk had)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
VIEWS = (("script", "Game script"), ("proj", "Projections"), ("lines", "Game lines"), ("legs", "Player legs"))


# ---------------------------------------------------------------- small HTML helpers (the generators write this markup; no parser library)
class _Kids(HTMLParser):
    """direct children of a fragment: (tag, attrs, start, end) with offsets into the fragment"""
    def __init__(self, text):
        super().__init__(convert_charrefs=False); self.t = text; self.d = 0; self.kids = []; self.open = None
        self.ls = [0]
        for m in re.finditer("\n", text): self.ls.append(m.end())
        self.feed(text); self.close()
    def _at(self): ln, col = self.getpos(); return self.ls[ln - 1] + col
    def handle_starttag(self, tag, attrs):
        at = self._at()
        if tag in VOID:
            if self.d == 0: self.kids.append((tag, dict(attrs), at, at + len(self.get_starttag_text())))
            return
        if self.d == 0: self.open = (tag, dict(attrs), at)
        self.d += 1
    def handle_startendtag(self, tag, attrs):
        at = self._at()
        if self.d == 0: self.kids.append((tag, dict(attrs), at, at + len(self.get_starttag_text())))
    def handle_endtag(self, tag):
        if tag in VOID: return
        self.d -= 1
        if self.d == 0 and self.open:
            at = self._at(); end = self.t.index(">", at) + 1
            self.kids.append((self.open[0], self.open[1], self.open[2], end)); self.open = None


def _element(text, start):
    """the end offset of the element that opens at `start` (same tag nesting counted)"""
    m = re.match(r"<([a-zA-Z0-9]+)\b", text[start:start + 40]); tag = m.group(1); depth = 0
    for t in re.finditer(r"<(/?)%s\b[^>]*>" % re.escape(tag), text[start:]):
        depth += -1 if t.group(1) else 1
        if depth == 0: return start + t.end()
    raise ValueError(f"unclosed <{tag}> at {start}")


def _cls(attrs): return (attrs.get("class") or "").split()


def _add_class(tag_text, *names):
    m = re.search(r'\bclass="([^"]*)"', tag_text)
    if not m: return tag_text[:-1] + ' class="' + " ".join(names) + '">'
    have = m.group(1).split()
    return tag_text[:m.start(1)] + " ".join(have + [n for n in names if n not in have]) + tag_text[m.end(1):]


# ---------------------------------------------------------------- the board's card, as the boards drew it
def cards_of(boards_html):
    """{gid: the <section class="card" id=gid ...>...</section> text} for every game card on the raw Matchup Boards page"""
    out = {}
    for m in re.finditer(r'<section class="card[^"]*" id="([A-Z]{2,3}-[A-Z]{2,3})"[^>]*>', boards_html):
        out[m.group(1)] = boards_html[m.start():_element(boards_html, m.start())]
    return out


def _tidy_ginfo(inner):
    """The kickoff line as the phone tidy pass leaves it (build_site.py tidyBoards), done when the page is written so nothing moves
    after the first paint: the stadium, a market line that agrees with the model and any dot left with nothing on one side of it get
    the class the pass gives them (bsx). The rule is the pass's own, piece for piece."""
    kids = [k for k in _Kids(inner).kids if "bsfavt" not in _cls(k[1])]
    hide = set()
    for i, (tag, at, s, e) in enumerate(kids):
        c = _cls(at)
        if tag == "span" and ((not {"gk", "wx", "mkt"} & set(c)) or ("mkt" in c and "agree" in c)): hide.add(i)
    shown = lambda i: kids[i][0] == "span" and i not in hide
    for i, (tag, at, s, e) in enumerate(kids):
        if tag != "i": continue
        before = after = False
        for k in range(i - 1, -1, -1):
            if kids[k][0] == "i" and k not in hide: break
            if shown(k): before = True; break
        for k in range(i + 1, len(kids)):
            if shown(k): after = True; break
        if not before or not after: hide.add(i)
    out = inner
    for i in sorted(hide, reverse=True):
        tag, at, s, e = kids[i]; gt = out.index(">", s) + 1
        out = out[:s] + _add_class(out[s:gt], "bsx") + out[gt:]
    return out


def _part(card, cls, tag="div"):
    """(start, end) of the card's first <tag class="cls ..."> element, or None"""
    m = re.search(r'<%s class="%s[ "]' % (tag, re.escape(cls)), card)
    return (m.start(), _element(card, m.start())) if m else None


def desk_card(card, gid):
    """One board card, dressed for its own page: open, with the phone tidy already applied, the row of four views in place of the
    board's two buttons, and a last row of links out."""
    gt = card.index(">") + 1
    head = _add_class(card[:gt], "gdsk", "bstidy", "expanded")
    head = head[:-1] + ' data-fold="1">'
    body = card[gt:]
    p = _part(body, "ginfo")
    if p:
        g0 = body.index(">", p[0]) + 1; g1 = p[1] - len("</div>")
        body = body[:g0] + _tidy_ginfo(body[g0:g1]) + body[g1:]
    p = _part(body, "vbtns")
    if not p: raise ValueError(f"{gid}: the board card has no row of view buttons")
    row = ('<div class="vbtns gdskv" role="group" aria-label="What to show">' + "".join(
        f'<button type="button" class="vbtn" data-dv="{k}" aria-pressed="false">{E(lab)}</button>' for k, lab in VIEWS) + "</div>")
    body = body[:p[0]] + row + body[p[1]:]
    # the best parlay's working (when the card carries it) opens on a button, as the tidy pass has it
    p = _part(body, "bestslip")
    if p:
        bs = body[p[0]:p[1]]; w = re.search(r'<(div|span|p) class="bpwork[ "]', bs)
        if w and "bpmore" not in bs:
            g = bs.index(">") + 1
            bs = (_add_class(bs[:g], "bswk") + bs[g:w.start()] + '<button type="button" class="bpmore" aria-expanded="false">Show the work <i aria-hidden="true">▾</i></button>' + bs[w.start():])
            body = body[:p[0]] + bs + body[p[1]:]
    end = body.rindex("</section>")
    more = (f'<div class="vbtns gdskmore" aria-label="More on this game"><!--bs:gl:{gid}-->'
            f'<a class="vbtn" href="/boards/#{gid}" title="This game on the Matchup Boards">Boards</a>'
            f'<a class="vbtn" href="/build/#g-{gid}" title="This game in the Parlay Builder">Builder</a></div>')
    return head + body[:end] + more + body[end:]


def slate_card(card, gid):
    """The same card as a scorecard for the slate page: its header, its kickoff line, what Sweep says, and the door to its desk."""
    gt = card.index(">") + 1
    head = _add_class(card[:gt], "gdski")      # not "bstidy": that class says the phone's tidy pass has been over a card (tests/compact_first.py counts it); the rules below give a slate card the same header and kickoff line
    body = card[gt:]; parts = []
    p = _part(body, "hd", "header")
    if not p: raise ValueError(f"{gid}: the board card has no header")
    parts.append(body[p[0]:p[1]])
    p = _part(body, "ginfo")
    if p:
        g0 = body.index(">", p[0]) + 1; g1 = p[1] - len("</div>")
        parts.append(body[p[0]:g0] + _tidy_ginfo(body[g0:g1]) + "</div>")
    p = _part(body, "sweepsays", "p")
    if p: parts.append(body[p[0]:p[1]])
    # the same four views as on the game's own page, each a way straight in (as a board's scorecard opens on Game script or Projections)
    parts.append('<div class="vbtns gdskv" role="group" aria-label="Open this game\'s desk on">' + "".join(
        f'<a class="vbtn" href="{ROOT}{gid}/#v={k}">{E(lab)}</a>' for k, lab in VIEWS) + "</div>")
    return head[:-1] + f' data-desk="{ROOT}{gid}/">' + "\n ".join(parts) + "\n</section>"


# ---------------------------------------------------------------- the builder's data, one game of it
def slice_data(D, gid):
    """window.__BS for one game: its legs (numbered from 0 again - the builder finds a leg by its place in the list), its players'
    flags and game logs, the two defenses' logs; the small league-wide tables as they are. No "best legs" strip (D.sug): that is
    the whole slate's."""
    g = next(x for x in D["games"] if x["gid"] == gid)
    legs = [dict(l) for l in D["legs"] if l.get("g") == gid] + [dict(l) for l in D.get("nm") or [] if l.get("g") == gid]   # 12/5: and its price-only legs (nmlegs.py)
    for n, l in enumerate(legs): l["i"] = n
    names = {l["pl"] for l in legs}; teams = {g.get("a"), g.get("b")}
    out = dict(D); out.pop("nm", None); out["games"] = [g]; out["legs"] = legs; out["sug"] = []
    for k in ("pf", "gl"):
        if isinstance(D.get(k), dict): out[k] = {n: v for n, v in D[k].items() if n in names}
    if isinstance(D.get("def"), dict): out["def"] = {t: v for t, v in D["def"].items() if t in teams}
    out["nlink"] = sum(1 for l in legs if (l.get("fd") or {}).get("m"))
    return out


def leg_keys(legs):
    return {f'{l["pl"]}|{l["m"]}|{int((float(l.get("ln") or 1)) + 0.5)}' for l in legs}


# ---------------------------------------------------------------- styles and script (the same on every Desk page)
CSS = r"""
/* ---- the Game Desk (desk.py): one game's board and its bets on one page, from the boards' and the builder's own parts ---- */
.grid.gdskgrid{display:block;max-width:820px}
.nav a.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.card.gdsk{margin:0}
/* the row of views: the board's own buttons, four of them; the pressed one is the board's pressed button */
.card.gdsk > .vbtns.gdskv .vbtn[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.card.gdsk > .vbtns.gdskv .vbtn{flex:1 1 auto;white-space:nowrap}
@media (max-width:760px){ .card.gdsk > .vbtns.gdskv{gap:6px} .card.gdsk > .vbtns.gdskv .vbtn{padding:8px 4px;font-size:12px;letter-spacing:.04em} }
@media (max-width:374px){ .card.gdsk > .vbtns.gdskv{flex-wrap:wrap} .card.gdsk > .vbtns.gdskv .vbtn{flex:1 1 40%} }
/* what each view leaves out. Only ever "not this": the board's own rules still decide how a shown part looks (and which script's plays are up) */
.card.gdsk:not([data-dv]) > :is(.scripts,.schint,.legend,.splays,.slip,.faceoff,.mbsg,.cols,.ft){display:none}
.card.gdsk[data-dv="script"] > :is(.conf,.sweepsays,.swcard,.bestslip,.cols,.ft){display:none}
.card.gdsk[data-dv="proj"] > :is(.conf,.sweepsays,.swcard,.bestslip,.scripts,.schint,.legend,.splays,.slip,.faceoff,.mbsg){display:none}
.card.gdsk:is([data-dv="lines"],[data-dv="legs"]) > :not(.hd):not(.ginfo):not(.vbtns):not(.tick){display:none}
.card.gdsk > .vbtns.gdskmore{border-bottom:0;background:none}
.card.gdsk:is([data-dv="lines"],[data-dv="legs"]) > .vbtns.gdskmore{display:none}
.card.gdsk:is([data-dv="lines"],[data-dv="legs"]){border-bottom-left-radius:0;border-bottom-right-radius:0;border-bottom:0}
/* the Parlay Builder's parts for this game sit under the card as its lower half; its own header, its two openers, its search and its slip panel are not shown */
.gdskb{display:none;background:var(--card);border:1px solid var(--line);border-top:0;border-radius:0 0 14px 14px;overflow:hidden}
.card.gdsk:is([data-dv="lines"],[data-dv="legs"]) + .gdskb{display:block}
.gdskb .bld{display:block;margin:0;padding:0;max-width:none} .gdskb .bld > .panel{border:0;border-radius:0;background:none;overflow:visible}
.gdskb .tabs,.gdskb .filters,.gdskb #legs,.gdskb #more,.gdskb .ghd,.gdskb .gsw,.gdskb .ginp,#mkf,#mkdock,#bq,#bqhold{display:none !important}
.slipwrap[data-desk]{display:none !important}
.gdskb .games{padding:0;margin:0} .gdskb .gcard{border:0;border-radius:0;margin:0;background:none;box-shadow:none;outline:0;content-visibility:visible}
.card.gdsk[data-dv="lines"] + .gdskb :is(.gbody,#tip){display:none !important}
.card.gdsk[data-dv="legs"] + .gdskb .glgrid{display:none !important}
.gdskb .help{margin:0 12px 12px}
.gdsknote{margin:0;padding:14px;color:var(--mute);font-size:14px;line-height:1.45} .gdsknote a{color:var(--ink);font-weight:600}
.gdsknote[hidden]{display:none}
.card.gdsk[data-dv="lines"] + .gdskb .gdsknote.gdskp{display:none}
.gdskb.gdsknp #tip{display:none !important}   /* no player props posted yet: the builder's "how to dig in" tip has nothing to point at */
/* a game that has kicked off: the builder has locked its legs and taken its prices down, so the two bet views carry one line and the way to Live */
.card.gdsk.started + .gdskb > :not(#gdskoff){display:none !important}
.card.gdsk > .vbtns.gdskv{scroll-margin-top:120px}
#gdskfloat{position:fixed;left:50%;transform:translateX(-50%);width:min(820px,calc(100% - 16px));z-index:40;display:flex;gap:6px;padding:8px;margin:0;background:var(--card,var(--bg));border:1px solid var(--line);border-radius:0 0 12px 12px;box-shadow:0 6px 16px rgba(0,0,0,.18)}
#gdskfloat[hidden]{display:none}
#gdskfloat .vbtn{flex:1 1 auto;white-space:nowrap;padding:8px 4px;font-size:12px;letter-spacing:.04em}
#gdskfloat .vbtn[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.gdskfoot{display:flex;justify-content:flex-end;padding:4px 12px 12px}
.gdskfoot button{font:inherit;font-size:13px;font-weight:600;color:var(--mute);background:none;border:1.5px solid var(--line);border-radius:8px;padding:7px 12px;min-height:36px;cursor:pointer}
.gdskfoot button:hover,.gdskfoot button:focus-visible{border-color:var(--red);outline:none}
.gdsktag{display:inline-block;margin-left:8px;font-family:var(--display);font-style:normal;font-weight:700;font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--mute);border:1px solid var(--line);border-radius:999px;padding:2px 8px;vertical-align:middle}
/* the slate: each game's scorecard keeps what Sweep says in view, and carries the four views as ways in. On a phone its header and
   kickoff line are the boards' tidied scorecard's (build_site.py ".card.bstidy" - the same three numbers; change them together). */
body.compact .card.gdski:not(.expanded) > .sweepsays{display:block;margin:0 10px 10px;font-size:13.5px}
.card.gdski > .ginfo .bsx, .card.gdski > .ginfo .wx.r-low small{display:none}
@media (max-width:760px){ body.compact .card.gdski:not(.expanded) .hd.hmh{padding-bottom:4px;row-gap:2px} body.compact .card.gdski:not(.expanded) .hd.hmh .tm b{font-size:32px} body.compact .card.gdski:not(.expanded) .hd.hmh .tm [data-hm]{height:44px}
  body.compact .card.gdski:not(.expanded){contain-intrinsic-size:auto 380px} }
.card.gdski > .vbtns{border-bottom:0} .card.gdski .hd{cursor:pointer}
.card.gdski > .vbtns.gdskv{gap:6px} .card.gdski > .vbtns.gdskv a.vbtn{flex:1 1 auto;padding:8px 4px;font-size:12px;letter-spacing:.04em;white-space:nowrap}
.card.gdski > .vbtns.gdskv a.vbtn::after{display:none}
@media (max-width:374px){ .card.gdski > .vbtns.gdskv{flex-wrap:wrap} .card.gdski > .vbtns.gdskv a.vbtn{flex:1 1 40%} }
"""

JS = r"""
(function(){
  /* the Game Desk (desk.py). The board card's own handlers (the script bar, a player's row) are the template's; the lines and the legs
     are the Parlay Builder's script, untouched. This only joins them: the four views, the board's Add buttons, and the news of a
     changed slip for the betslip that opens anywhere. */
  var card = document.querySelector('section.card.gdsk'); if(!card) return;
  var GID = card.id, W = +(window.__BSW || (window.__BS || {}).week || 0), KEY = 'bs_slipk_w' + W, ko = +card.getAttribute('data-ko') || 0;
  function $(q, r){ return (r || document).querySelector(q); }
  function keys(){ try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a.filter(function(k){ return typeof k === 'string'; }) : []; } catch(e){ return []; } }
  function started(){ return !!(ko && Date.now() >= ko); }
  /* ---- the views ---- */
  var VIEWS = ['script', 'proj', 'lines', 'legs'], drawn = false;
  /* the builder's two openers for this game are pressed once, while its half is still out of sight (pressed in sight, its script
     scrolls the page to its own card); after that a view only shows or hides what is already drawn */
  function engine(){ if(drawn) return; drawn = true;
    try { var b = $('#g-' + GID + ' .gswb[data-gl]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click();
      b = $('#g-' + GID + ' .gswb[data-gp]'); if(b && b.getAttribute('aria-expanded') !== 'true') b.click(); } catch(e){} }
  function show(v){ if(VIEWS.indexOf(v) < 0) v = '';
    if(v === 'lines' || v === 'legs') engine();
    if(v) card.setAttribute('data-dv', v); else card.removeAttribute('data-dv');
    card.querySelectorAll('.vbtn[data-dv]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-dv') === v ? 'true' : 'false'); });
    try { history.replaceState(history.state, '', location.pathname + location.search + (v ? '#v=' + v : '')); } catch(e){}
    /* the chips to the other games open them on the same view */
    document.querySelectorAll('nav.nav a[data-dg]').forEach(function(a){ a.setAttribute('href', a.getAttribute('data-dg') + (v ? '#v=' + v : '')); });
    off(); float(); }
  function cur(){ return card.getAttribute('data-dv') || ''; }
  /* a game that has kicked off: the builder locks its legs and takes its prices down, so the two bet views say so. On the boards the
     card then wears a Live / Final pill and a score strip under its header (the template's applyLive); that script is not at work on
     this page (the builder's is, and the live feed answers to one page script at a time), so the pill is set here and the strip is
     the builder's own strip for this game, copied each time the builder re-draws it. */
  function off(){ var n = document.getElementById('gdskoff'), on = started(); if(n) n.hidden = !on; if(on) live(); }
  function live(){ var hd = card.querySelector('.hd'); if(!hd || !started()) return;
    var gc = document.getElementById('g-' + GID), tk = document.getElementById('tk-' + GID), fin = !!(gc && gc.classList.contains('done'));
    card.classList.add('started'); card.classList.toggle('done', fin); card.classList.toggle('live', !fin);
    var b = hd.querySelector('.gstat'); if(!b){ b = document.createElement('span'); b.className = 'gstat'; hd.appendChild(b); }
    var txt = fin ? 'Final' : 'Live'; if(b.textContent !== txt) b.textContent = txt; b.classList.toggle('live', !fin);
    var mine = card.querySelector(':scope > .tick'), h = tk && !tk.hidden ? tk.innerHTML : '';
    if(h && !mine){ mine = document.createElement('div'); mine.className = 'tick'; mine.setAttribute('aria-live', 'polite'); hd.insertAdjacentElement('afterend', mine); }
    if(mine){ if(mine.innerHTML !== h) mine.innerHTML = h; mine.hidden = !h; mine.classList.toggle('final', !!(tk && tk.classList.contains('final'))); } }
  var gm = document.getElementById('games'), lq = false;
  if(gm && window.MutationObserver) new MutationObserver(function(){ if(lq || !started()) return; lq = true; setTimeout(function(){ lq = false; live(); }, 60); }).observe(gm, {childList: true, subtree: true});
  /* under the site bar and the row of games, which both stay put at the top of a phone */
  function under(){ var n = document.querySelector('nav.nav'), s = document.getElementById('sitenav'), b = 0;
    [n, s].forEach(function(e){ if(!e) return; var r = e.getBoundingClientRect(), p = getComputedStyle(e).position; if((p === 'sticky' || p === 'fixed') && r.bottom > b && r.top < 200) b = r.bottom; }); return b; }
  var calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e){}
  function go(el){ if(!el) return; var y = el.getBoundingClientRect().top + window.pageYOffset - under() - 8; window.scrollTo({top: Math.max(0, y), behavior: calm ? 'auto' : 'smooth'}); }
  /* the row of games: a game that has kicked off since the page was built is dimmed, as on the builder (the build can only dim what had kicked off by then) */
  function dim(){ var now = Date.now(); document.querySelectorAll('nav.nav a[data-dg][data-ko]').forEach(function(a){ var k = +a.getAttribute('data-ko'); if(k && now >= k) a.classList.add('played'); }); }
  dim(); setInterval(dim, 60000);
  /* this game's own chip in the row of games: back to the top of its card, where the views are */
  document.addEventListener('click', function(ev){ var a = ev.target.closest && ev.target.closest('nav.nav a.on[data-dg]'); if(!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return; ev.preventDefault(); go(card); });
  card.addEventListener('click', function(ev){ var t = ev.target;
    var vb = t.closest('.vbtn[data-dv]'); if(vb){ var v = vb.getAttribute('data-dv'); show(cur() === v ? '' : v); return; }
    /* the board's Add buttons: the same shared slip, through the builder's own way in */
    var ab = t.closest('.addbs'); if(ab){ ev.preventDefault(); ev.stopPropagation(); if(ab.disabled) return;
      var ks = (ab.getAttribute('data-k') || '').split('||').filter(Boolean), have = keys(), all = ks.every(function(k){ return have.indexOf(k) >= 0; });
      ks.forEach(function(k){ var has = have.indexOf(k) >= 0; if(all ? has : !has) toggle(k); }); sync(true); return; }
    /* "All his legs" under a player's projection: his card in the Player legs view, not a trip to the builder */
    var al = t.closest('a.pall'); if(al){ var m = /[?&]p=([^&#]+)/.exec(al.getAttribute('href') || ''), nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : '';
      if(nm && !started() && ((window.__BS || {}).legs || []).some(function(l){ return l.pl === nm && !l.gl; })){ ev.preventDefault(); show('legs'); player(nm); } return; }
    var pm = t.closest('.bestslip > .bpmore'); if(pm){ var bs = pm.parentNode, o = !bs.classList.contains('bsopen'); bs.classList.toggle('bsopen', o); pm.setAttribute('aria-expanded', o ? 'true' : 'false'); pm.firstChild.textContent = o ? 'Hide the work ' : 'Show the work '; return; }
    var pf = t.closest('.bestslip .wf'); if(pf){ ev.preventDefault(); var box = pf.closest('.bestslip'), ex = box.querySelector('.wfnote'), same = ex && ex.getAttribute('data-for') === (pf.getAttribute('data-p') || '');
      if(ex) ex.remove(); if(same) return; var nd = document.createElement('div'); nd.className = 'wfnote'; nd.setAttribute('data-for', pf.getAttribute('data-p') || '');
      var b = document.createElement('b'); b.textContent = (pf.getAttribute('data-p') || 'Flag') + ': '; nd.appendChild(b); nd.appendChild(document.createTextNode(pf.getAttribute('data-f') || pf.title || '')); box.appendChild(nd); return; }
  });
  /* 12/5 (known problem since 12/2: "the Game Desk's four view buttons scroll away on a long list of legs"): the views live in the card
     and the legs run on below it, so a long list left the buttons a long scroll up. Once the card's row of views has scrolled under the
     top bars while the legs or lines are open, a copy of the row rides at the top; a tap there switches the view and brings the card back. */
  var fl = null, flq = false;
  function float(){ flq = false; var row = card.querySelector(':scope > .vbtns.gdskv'), body = card.nextElementSibling; if(!row) return;
    var top = under(), on = (cur() === 'legs' || cur() === 'lines') && row.getBoundingClientRect().bottom < top && body && body.getBoundingClientRect().bottom > top + 80;
    if(on && !fl){ fl = document.createElement('div'); fl.id = 'gdskfloat'; fl.className = 'vbtns gdskv'; fl.setAttribute('role', 'group'); fl.setAttribute('aria-label', 'What to show');
      fl.innerHTML = row.innerHTML; document.body.appendChild(fl);
      fl.addEventListener('click', function(ev){ var b = ev.target.closest('.vbtn[data-dv]'); if(!b) return; var v = b.getAttribute('data-dv'); show(cur() === v ? '' : v); go(card); }); }
    if(fl){ fl.hidden = !on; if(on){ fl.style.top = top + 'px'; fl.querySelectorAll('.vbtn[data-dv]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-dv') === cur() ? 'true' : 'false'); }); } } }
  window.addEventListener('scroll', function(){ if(!flq){ flq = true; requestAnimationFrame(float); } }, {passive: true});
  window.addEventListener('resize', function(){ if(!flq){ flq = true; requestAnimationFrame(float); } });
  function player(nm){ function find(){ var hit = null; document.querySelectorAll('#g-' + GID + ' li.pc').forEach(function(li){ if(!hit && String(li.getAttribute('data-pk') || '').split('|')[0] === nm) hit = li; }); return hit; }
    var li = find(); if(!li) return; if(!li.classList.contains('open')){ var b = li.querySelector('.pcall'); if(b) b.click(); }
    setTimeout(function(){ go(find()); }, 80); }
  /* "What the numbers mean": the builder's own panel and its own switch. The panel is moved under this button (it sat at the top of the
     builder's block, a long scroll from a button at the foot of the legs), so it opens where it was asked for. */
  var hb = document.getElementById('gdskhelp'), hp = document.getElementById('help');
  if(hb && hp){ try { hb.parentNode.insertAdjacentElement('afterend', hp); } catch(e){}
    hb.setAttribute('aria-expanded', 'false'); hb.setAttribute('aria-controls', 'help');
    hb.addEventListener('click', function(){ var b = document.getElementById('helpbtn'); if(b) b.click(); var open = !hp.hidden; hb.setAttribute('aria-expanded', open ? 'true' : 'false'); if(open) setTimeout(function(){ go(hb.parentNode); }, 30); }); }
  /* ---- the slip ---- */
  function toggle(k){ var r = null; try { r = window.bsSlipToggle ? window.bsSlipToggle(k) : null; } catch(e){ r = null; }
    if(r !== null) return;   /* the builder took it. Else (a key this page's slice does not carry): the shared slip itself */
    var a = keys(), i = a.indexOf(k); if(i >= 0) a.splice(i, 1); else if(!started()) a.push(k); else return;
    try { localStorage.setItem(KEY, JSON.stringify(a)); } catch(e){} }
  function mark(){ var have = keys(), lock = started(); card.classList.toggle('started', lock);
    card.querySelectorAll('.addbs').forEach(function(b){ var ks = (b.getAttribute('data-k') || '').split('||').filter(Boolean), all = !!ks.length && ks.every(function(k){ return have.indexOf(k) >= 0; });
      b.classList.toggle('in', all);
      if(lock && !all){ b.disabled = true; b.title = 'This game has kicked off'; if(b.classList.contains('addmini')) b.style.display = 'none'; else b.textContent = 'Kicked off'; return; }
      if(b.classList.contains('addmini')) b.textContent = all ? '✓' : '+';
      else { var n = +(b.getAttribute('data-n') || 1); b.textContent = all ? 'In slip' : '+ Add'; if(n > 1){ var s = document.createElement('small'); s.textContent = ' ' + n + ' legs'; b.appendChild(s); } } }); }
  /* The builder saves the slip without telling anyone (on its own page nobody else is listening). Here the site's bar is: after any
     tap or slide, if the stored slip changed, say so the way another tab would. The builder hears it too and finds nothing new. */
  var last = null; try { last = localStorage.getItem(KEY); } catch(e){}
  function sync(force){ var v = null; try { v = localStorage.getItem(KEY); } catch(e){}
    if(v === last && !force) return; var ch = v !== last; last = v;
    if(ch) try { window.dispatchEvent(new StorageEvent('storage', {key: KEY, newValue: v})); } catch(e){}
    mark(); }
  ['click', 'change', 'input', 'keyup'].forEach(function(t){ document.addEventListener(t, function(){ setTimeout(sync, 0); setTimeout(sync, 300); }, true); });
  window.addEventListener('storage', function(e){ if(!e.key || e.key === KEY){ try { last = localStorage.getItem(KEY); } catch(x){} mark(); } });
  window.addEventListener('pageshow', function(){ sync(true); off(); });
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible'){ sync(true); off(); } });
  if(ko && !started()){ var wait = ko - Date.now(); if(wait < 2147000000) setTimeout(function(){ mark(); off(); }, wait + 500); }
  /* ---- start: the view the address names (a chip from another game's desk carries it), else the read ---- */
  var m = /^#v=([a-z]+)$/.exec(location.hash || ''); show(m ? m[1] : ''); mark();
  window.addEventListener('hashchange', function(){ var h = /^#v=([a-z]+)$/.exec(location.hash || ''); if(h && h[1] !== cur()) show(h[1]); });
})();
"""

SLATE_GO = r"""<script>(function(){var G=__GIDS__,m=/[?&]g=([A-Z]{2,3}-[A-Z]{2,3})(?:&|$)/.exec(location.search),g=m?m[1]:(location.hash||'').slice(1).replace(/^g-/,'');if(G.indexOf(g)>=0)location.replace('__ROOT__'+g+'/');})();</script>"""

SLATE_JS = r"""
(function(){
  /* the Game Desk's slate (desk.py): a tap on a scorecard's header opens its desk (a tap on a logo still goes to the team, as everywhere).
     A link made for the first Desk - Today's "Game Desk" link (/lab/merged/?g=KC-LA), or /lab/merged/#KC-LA - is sent on to that
     game's page by the one line at the top of this page, before the scorecards are read. */
  document.addEventListener('click', function(ev){ var hd = ev.target.closest('.card.gdski > .hd'); if(!hd || ev.target.closest('a, button, [data-t], [data-hm]')) return;
    var to = hd.parentNode.getAttribute('data-desk'); if(to) location.href = to; });
})();
"""


# ---------------------------------------------------------------- the pages
def _once(text, needle, what):
    n = text.count(needle)
    if n != 1: raise ValueError(f"the builder page has {n} of '{what}' (expected one)")
    return text.index(needle)


def _shell(B):
    """The Parlay Builder's raw page cut at the places the Desk fills: (head, mast_h1, mast_p, nav, before_grid, bld, tail) where
    bld is the builder's own block (<div class="bld">...</div>) and tail is everything after it (the dialogs, the data, the scripts)."""
    i = _once(B, '<div class="grid" style="display:block;min-height:100vh">', "the grid")
    j = _once(B, '<div class="bld">', "the builder block")
    k = B.index("</aside>\n</div>", j) + len("</aside>\n</div>")
    if B.count("</aside>\n</div>", j) != 1: raise ValueError("the builder block's end is not where it was")
    # 12/2 night: the builder page fetches a second data file after its first draw (window.__BSM). A Desk page carries its game's
    # slice whole (from out/builder_data.json), so the pointer is taken out - the page then never asks for the file
    return B[:i], B[j:k], re.sub(r'<script>window\.__BSM = [^<]*</script>\n?', "", B[k:])


def _nav(games, cur, now_ms):
    def played(g): return bool((g.get("ko") or 0) and g["ko"] < now_ms)
    order = sorted(games, key=lambda g: (1 if played(g) else 0, g.get("ko") or 0))
    chips = []
    for g in order:
        cls = " ".join(c for c in (("on" if g["gid"] == cur else ""), ("played" if played(g) else "")) if c)
        chips.append(f'<a href="{ROOT}{g["gid"]}/" data-dg="{ROOT}{g["gid"]}/" data-ko="{int(g.get("ko") or 0)}"' + (f' class="{cls}"' if cls else "") + (' aria-current="page"' if g["gid"] == cur else "") + f'>{E(g["a"])}·{E(g["b"])}</a>')
    return '<nav class="nav" aria-label="this week\'s games"><a href="' + ROOT + '" class="tool">All games</a> ' + " ".join(chips) + "</nav>"


def _top(head, title, h1, p, nav):
    """the builder page's head and masthead with the Desk's title, words and chip row"""
    t = head
    t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{E(title)}</title>\n<meta name=\"robots\" content=\"noindex\">", t, count=1, flags=re.S)
    t, n1 = re.subn(r"<h1>Week (\d+) · <b>.*?</b></h1>", lambda m: f"<h1>Week {m.group(1)} · <b>{h1}</b></h1>", t, count=1, flags=re.S)
    t, n2 = re.subn(r'(<div class="mast">.*?<p>).*?(</p>)', lambda m: m.group(1) + p + m.group(2), t, count=1, flags=re.S)
    t, n3 = re.subn(r'<nav class="nav"[^>]*>.*?</nav>', lambda m: nav, t, count=1, flags=re.S)
    if not (n1 and n2 and n3): raise ValueError("the builder page's masthead is not where it was")
    t = re.sub(r'<div id="bqhold".*?</script>\n', "", t, count=1, flags=re.S)      # the builder's room for its two strips: neither is on a Desk page
    if "</style>" not in t: raise ValueError("the builder page has no stylesheet block")
    return t.replace("</style>", CSS + "</style>", 1)


def _data_cut(tail):
    a = tail.index("<script>window.__BS = "); b = tail.index(";</script>", a) + len(";</script>")
    return a, b


def raw_pages(out_dir, now_ms=None):
    now_ms = now_ms or time.time() * 1000
    B = open(os.path.join(out_dir, "builder.html"), encoding="utf-8").read()
    D = json.load(open(os.path.join(out_dir, "builder_data.json"), encoding="utf-8"))
    cards = cards_of(open(os.path.join(out_dir, "matchup-boards.html"), encoding="utf-8").read())
    W = int(D["week"]); games = D["games"]; head, bld, tail = _shell(B); notes = []
    if 'class="slipwrap"' not in bld: raise ValueError("the builder block has no slip panel")
    bld = bld.replace('<aside class="slipwrap">', '<aside class="slipwrap" data-desk>', 1)
    a, b = _data_cut(tail)
    # "Share this take" under Sweep says is the boards' own button; its look and its script travel with the boards page (build_boards.py
    # SWEEPCARD_JS, also written to out/sweepcards.json for the home page). With neither to hand the button is left off the card.
    try:
        sw = json.load(open(os.path.join(out_dir, "sweepcards.json"), encoding="utf-8")); sw = sw.get("js") if int(sw.get("week") or 0) == W else ""
    except Exception: sw = ""
    if not sw: notes.append("no share-card script for this week (out/sweepcards.json): the Share this take button is left off")
    out = {"week": W, "games": {}, "notes": notes, "legs": {}, "titles": {}}
    for g in games:
        gid = g["gid"]
        try:
            if gid not in cards: raise ValueError("no card on the Matchup Boards")
            S = slice_data(D, gid); card = desk_card(cards[gid], gid)
            if not sw: card = re.sub(r'<button type="button" class="swcard".*?</button>', "", card, count=1, flags=re.S)
            have = leg_keys(S["legs"]); want = set()
            for m in re.finditer(r'class="[^"]*\baddbs\b[^"]*" data-k="([^"]*)"', card): want.update(k for k in html.unescape(m.group(1)).split("||") if k)
            miss = sorted(want - have)
            if miss: notes.append(f"{gid}: {len(miss)} of the board's {len(want)} Add keys are not among the builder's legs for the game ({miss[0]}); they go to the slip by name")
            props = sum(1 for l in S["legs"] if not l.get("gl")); away, home = g.get("away") or g["a"], g.get("home") or g["b"]
            nm = {g["a"]: g.get("na") or g["a"], g["b"]: g.get("nb") or g["b"]}
            title = f"BetSweep Game Desk · {away} at {home}"
            top = _top(head, title, 'Game Desk <i class="gdsktag">concept</i>',
                       f"{E(nm.get(away, away))} at {E(nm.get(home, home))} on one page: the game's board, its lines and its player legs, and one betslip for the whole site. A concept page; the Matchup Boards and the Parlay Builder are unchanged.",
                       _nav(games, gid, now_ms))
            note = ('<p class="gdsknote" id="gdskoff" hidden>This game has kicked off, so its legs are locked. The score, the plays and your slips are on <a href="/live/">Live</a>.</p>'
                    + ('' if props else '<p class="gdsknote gdskp">FanDuel has not posted player props for this game yet. Its game lines are open.</p>'))
            grid = ('<div class="grid gdskgrid" style="display:block">\n' + card + '\n<div class="gdskb' + ('' if props else ' gdsknp') + '" id="gdskb">' + note + bld
                    + '<div class="gdskfoot"><button type="button" id="gdskhelp">What the numbers mean</button></div></div>\n')
            data = "<script>window.__BS = " + json.dumps(S, separators=(",", ":")) + ";</script>"
            out["games"][gid] = top + grid + tail[:a] + data + tail[b:] + "\n" + (sw or "") + "\n<script>" + JS + "</script>\n"
            out["legs"][gid] = [len(S["legs"]), props]; out["titles"][gid] = title
        except Exception as e:
            notes.append(f"{gid}: left out ({e})")
    if not out["games"]: raise ValueError("no game page could be made: " + "; ".join(notes[:3]))
    # the slate: the week's scorecards. The builder's block, its data and its script are not on this page.
    order = sorted(games, key=lambda g: g.get("ko") or 0); sl = []
    for g in order:
        if g["gid"] in out["games"]:
            try: sl.append(slate_card(cards[g["gid"]], g["gid"]))
            except Exception as e: notes.append(f"slate: {g['gid']} left out ({e})")
    s0 = tail.index("<script>\n(function(){\n  var D = window.__BS;"); s1 = tail.index("</script>", s0) + len("</script>")   # the builder's own script
    if not (b <= s0): raise ValueError("the builder's script is not after its data")
    rest = tail[:a] + tail[b:s0] + tail[s1:]
    top = _top(head, "BetSweep Game Desk", 'Game Desk <i class="gdsktag">concept</i>',
               f"Week {W}, a game at a time: each game's board, its lines and its player legs on one page, with one betslip for the whole site. A concept page; the Matchup Boards and the Parlay Builder are unchanged.",
               '<nav class="nav" aria-label="this week\'s games"><a href="/boards/" class="tool">Matchup Boards</a> <a href="/build/">Parlay Builder</a></nav>')
    gids = [g["gid"] for g in order if g["gid"] in out["games"]]
    out["index"] = (top + SLATE_GO.replace("__GIDS__", json.dumps(gids, separators=(",", ":"))).replace("__ROOT__", ROOT) + '\n<div class="grid">\n' + "\n".join(sl) + "\n" + rest
                    + "\n<script>" + SLATE_JS + "</script>\n")
    return out


# ---------------------------------------------------------------- one copy of what every Desk page carries
def share(text, root_dir, root_url, css_min=20000, js_min=5000):
    """Each big inline stylesheet or script goes into a file beside the Desk's pages, named by its content, and the page links it in
    the same place (a plain <script src>, so the order the scripts run in is the order they were written in). Fifteen pages then
    carry one copy of the builder's stylesheet and script between them, and a phone keeps it from one game's desk to the next.
    A page's own data (window.__...) is left where it is."""
    os.makedirs(root_dir, exist_ok=True)
    def put(body, ext):
        fn = ("c-" if ext == "css" else "j-") + hashlib.sha1(body.encode("utf-8")).hexdigest()[:10] + "." + ext
        fp = os.path.join(root_dir, fn)
        if not os.path.exists(fp): open(fp, "w", encoding="utf-8").write(body)
        return root_url + fn
    def css(m):
        return m.group(0) if len(m.group(1)) < css_min else f'<link rel="stylesheet" href="{put(m.group(1), "css")}">'
    def js(m):
        body = m.group(1)
        if len(body) < js_min or body.lstrip().startswith("window.__"): return m.group(0)
        return f'<script src="{put(body, "js")}"></script>'
    text = re.sub(r"<style>(.*?)</style>", css, text, flags=re.S)
    return re.sub(r"<script>(.*?)</script>", js, text, flags=re.S)


def place(out_dir, site_dir, wrap, externalize, log=print):
    """Called by build_site.py with its own wrap() and externalize(): writes site/lab/merged/ and returns the games that got a page
    (none when the Desk could not be made). Never raises."""
    try:
        P = raw_pages(out_dir)
    except Exception as e:
        log(f"game desk: skipped ({e})"); return []
    root = os.path.join(site_dir, *ROOT.strip("/").split("/")); n = 0
    try:
        import shutil
        if os.path.isdir(root): shutil.rmtree(root)
        os.makedirs(root)
        desc = "A concept: one game's board, lines and player legs on one page."
        open(os.path.join(root, "index.html"), "w", encoding="utf-8").write(share(wrap(P["index"], "BetSweep Game Desk", desc, ROOT, "/og.png"), root, ROOT))
        for gid, raw in P["games"].items():
            d = os.path.join(root, gid); os.makedirs(d, exist_ok=True); path = f"{ROOT}{gid}/"
            page = externalize(wrap(raw, P["titles"].get(gid) or "BetSweep Game Desk", desc, path, "/og.png"), d, path)
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(share(page, root, ROOT)); n += 1
        json.dump({"week": P["week"], "games": P["legs"], "notes": P["notes"]}, open(os.path.join(root, "desk.json"), "w"), separators=(",", ":"))
    except Exception as e:
        log(f"game desk: skipped while writing ({e})")
        try:
            import shutil; shutil.rmtree(root)
        except Exception: pass
        return []
    for x in P["notes"]: log("game desk note: " + x)
    log(f"game desk: wrote {ROOT} and {n} game pages, week {P['week']}")
    return sorted(P["games"])


if __name__ == "__main__":
    import sys
    P = raw_pages(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
    print(f"week {P['week']}: {len(P['games'])} game pages;", "; ".join(P["notes"]) or "no notes")
    for gid, (n, p) in P["legs"].items(): print(f"  {gid}: {n} legs ({p} player legs), page {len(P['games'][gid]) // 1024} KB before the wrapper")
