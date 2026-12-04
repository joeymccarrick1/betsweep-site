#!/usr/bin/env python3
"""build_playoffs.py - /playoffs/ FANTASY PLAYOFF SCHEDULE (12/4; brief #11 "Fantasy" gap: "playoff schedule").

Who gets the soft defenses in the fantasy playoffs. For each team and each of the season's last weeks, the opponent and how much that
defense gives up to the position against an average one - the strength-of-schedule step's opponent-adjusted factors (build_sos.py,
out/sos_debug.json: per position-stat, b[defense] from this season's games; 1.00 = average, 1.10 = allows 10% more):
  QB  passing yards             RB  60% rushing yards + 40% receiving yards
  WR  receiving yards           TE  receiving yards
A window switch (Weeks 14-16, 15-17 - the usual - or 16-18) and a position switch re-sort the 32 teams by the window's average, a
bye counted as nothing. Under each team its top two players at the position by this week's projected fantasy points (the projection
tabs), linked to their pages. Display only: nothing here moves a projection (the one-sided factor the model uses is unchanged).

Reads in/games.csv, out/sos_debug.json, in/proj_{qb,rb,wr,te}.json, out/players/slugs.json. Writes out/playoffs.html.
"""
import os, json, csv, html
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); IN = os.path.join(HERE, "in")
E = html.escape
F = json.load(open(os.path.join(OUT, "sos_debug.json")))["factors"]
WEEK = int(json.load(open(os.path.join(OUT, "sos_debug.json"))).get("week") or 0)
MIX = {"QB": {"QB_pass_yds": 1.0}, "RB": {"RB_rush_yds": 0.6, "RB_rec_yds": 0.4}, "WR": {"WR_rec_yds": 1.0}, "TE": {"TE_rec_yds": 1.0}}
TEAMS = sorted({t for v in F.values() for t in (v.get("b") or {})})
EASE = {pos: {t: round(100 * (sum(w * (F[st]["b"].get(t, 1.0)) for st, w in mix.items()) - 1), 1) for t in TEAMS} for pos, mix in MIX.items()}
SCHED = {}   # team -> {week: [opp, home?]}
for g in csv.DictReader(open(os.path.join(IN, "games.csv"), newline="")):
    if g["season"] != "2026" or g["game_type"] != "REG": continue
    w = int(g["week"])
    if w < 14 or w > 18: continue
    SCHED.setdefault(g["away_team"], {})[w] = [g["home_team"], 0]; SCHED.setdefault(g["home_team"], {})[w] = [g["away_team"], 1]
try: SLUG = json.load(open(os.path.join(OUT, "players", "slugs.json")))
except Exception: SLUG = {}
TOP = {}
for pos, f in (("QB", "proj_qb.json"), ("RB", "proj_rb.json"), ("WR", "proj_wr.json"), ("TE", "proj_te.json")):
    try:
        v = json.load(open(os.path.join(IN, f)))["values"]; h = {c: i for i, c in enumerate(v[0])}; ip = h.get("Proj Fantasy Pts")
        rows = []
        for r in v[1:]:
            if not r or not r[0] or ip is None or len(r) <= ip: continue
            try: pts = float(str(r[ip]).replace(",", ""))
            except Exception: continue
            if pts > 0: rows.append((r[h["Team"]], r[0], pts))   # 0 = out or on a bye this week: not one to list
        for tm in {x[0] for x in rows}:
            TOP.setdefault(pos, {})[tm] = [[n, SLUG.get(n, ""), round(p, 1)] for _, n, p in sorted([x for x in rows if x[0] == tm], key=lambda x: -x[2])[:2]]
    except Exception as e: print(f"note: no {pos} projections for the player names:", e)
DATA = {"teams": TEAMS, "ease": EASE, "sched": SCHED, "top": TOP, "week": WEEK}
CSS = """
.po{max-width:1100px;margin:16px auto 40px}
.po h1{font-family:var(--display);font-size:30px;margin:0 0 4px;letter-spacing:.02em} .po p.m{color:var(--mute);margin:0 0 12px;line-height:1.5;max-width:860px}
.po .sw{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px} .po .sw button{font:inherit;font-size:13px;font-weight:700;padding:8px 12px;min-height:40px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.po .sw button[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.po table{width:100%;border-collapse:collapse;font-size:13px;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
.po th{font-family:var(--display);font-weight:700;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);text-align:left;padding:8px;border-bottom:1px solid var(--line)}
.po td{padding:8px;border-bottom:1px solid var(--line);vertical-align:top} .po tr:last-child td{border-bottom:0}
.po td.t b{font-size:15px} .po td.t small{display:block;color:var(--mute);font-size:12px;margin-top:2px;line-height:1.4} .po td.t small a{color:var(--ink)}
.po td.w{white-space:nowrap;font-variant-numeric:tabular-nums} .po td.w span{display:block;font-weight:700} .po td.w i{font-style:normal;font-size:12px;font-weight:700}
.po .soft{color:var(--good)} .po .tough{color:var(--bad)} .po .even{color:var(--mute)} .po td.avg{font-family:var(--display);font-weight:800;font-size:18px;white-space:nowrap}
.po .rk{color:var(--mute);font-size:12px;width:1%}
@media (max-width:560px){ .po th,.po td{padding:7px 5px} .po td.w i{font-size:11px} }
"""
JS = r"""
(function(){
  var D = window.__PO, pos = 'RB', win = [15, 16, 17];
  var E = function(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); };
  function cls(v){ v = Math.round(v); return v >= 5 ? 'soft' : v <= -5 ? 'tough' : 'even'; }   /* the colour follows the number shown */
  function pct(v){ var r = Math.round(v); return (r > 0 ? '+' : r < 0 ? '−' : '') + Math.abs(r) + '%'; }   /* +0.3 reads 0%, not +0% */
  function draw(){
    [].forEach.call(document.querySelectorAll('#posw button'), function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-p') === pos); });
    [].forEach.call(document.querySelectorAll('#winw button'), function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-w') === win.join('-')); });
    var rows = D.teams.map(function(t){ var s = D.sched[t] || {}, cells = win.map(function(w){ var g = s[w]; if(!g) return {bye: true}; var v = (D.ease[pos] || {})[g[0]]; return {opp: g[0], home: g[1], v: v == null ? 0 : v}; });
      var played = cells.filter(function(c){ return !c.bye; }), avg = played.length ? played.reduce(function(a, c){ return a + c.v; }, 0) / win.length : 0;
      return {t: t, cells: cells, avg: avg}; }).sort(function(a, b){ return b.avg - a.avg; });
    var h = '<thead><tr><th class="rk">#</th><th>Team</th>' + win.map(function(w){ return '<th>Wk ' + w + '</th>'; }).join('') + '<th>Window</th></tr></thead><tbody>';
    rows.forEach(function(r, i){ var top = ((D.top[pos] || {})[r.t] || []).map(function(p){ return p[1] ? '<a href="/player/' + E(p[1]) + '/">' + E(p[0]) + '</a>' : E(p[0]); }).join(', ');
      h += '<tr><td class="rk">' + (i + 1) + '</td><td class="t"><b>' + E(r.t) + '</b>' + (top ? '<small>' + top + '</small>' : '') + '</td>'
        + r.cells.map(function(c){ return c.bye ? '<td class="w"><span class="even">bye</span></td>' : '<td class="w"><span>' + (c.home ? 'vs ' : '@ ') + E(c.opp) + '</span><i class="' + cls(c.v) + '">' + pct(c.v) + '</i></td>'; }).join('')
        + '<td class="avg ' + cls(r.avg) + '">' + pct(r.avg) + '</td></tr>'; });
    document.getElementById('pot').innerHTML = h + '</tbody>';
    try { history.replaceState(null, '', '#' + pos + '-' + win.join('-')); } catch(e){}
  }
  var q = (location.hash || '').slice(1).split('-'); if(D.ease[q[0]]) pos = q[0]; if(q.length === 4 && +q[1] >= 14 && +q[3] <= 18) win = [+q[1], +q[2], +q[3]];
  document.getElementById('posw').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; pos = b.getAttribute('data-p'); draw(); });
  document.getElementById('winw').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; win = b.getAttribute('data-w').split('-').map(Number); draw(); });
  draw();
})();
"""
def head(title, desc):
    link, base = __import__("account")._base_css()
    return f"<title>{E(title)}</title>\n<meta name=\"description\" content=\"{E(desc)}\">\n{link}\n<style>{base}{CSS}</style>\n"
page = (head("Fantasy football playoff schedule: easiest matchups by position, Weeks 15-17 · BetSweep",
             "Which NFL teams face the softest defenses in the fantasy playoffs - QB, RB, WR and TE, Weeks 14-16, 15-17 or 16-18 - from BetSweep's opponent-adjusted defense numbers.")
        + '<div class="po"><h1>Fantasy playoff schedule</h1>'
          '<p class="m">Who gets the soft defenses when it counts. Each cell is the opponent and how much that defense gives up to the position '
          'against an average one, adjusted for who it has played this season (+10% = about 10% more). Teams are ranked by the window\'s average; a bye counts as zero.</p>'
          '<div class="sw" id="posw" role="toolbar" aria-label="Position">' + "".join(f'<button type="button" data-p="{p}" aria-pressed="false">{p}</button>' for p in ("QB", "RB", "WR", "TE")) + '</div>'
          '<div class="sw" id="winw" role="toolbar" aria-label="Playoff weeks">' + "".join(f'<button type="button" data-w="{a}-{a+1}-{a+2}" aria-pressed="false">Weeks {a}-{a+2}</button>' for a in (14, 15, 16)) + '</div>'
          '<div style="overflow-x:auto"><table id="pot"></table></div>'
          f'<p class="m" style="font-size:12.5px;margin-top:12px">QB: passing yards allowed. RB: 60% rushing, 40% receiving yards. WR and TE: receiving yards. From this season\'s games through Week {WEEK - 1}, the same numbers the model uses for strength of schedule. '
          'Players listed under a team: its top two at the position by this week\'s projection. A soft schedule nudges a projection; it does not make a player.</p></div>'
        + f'<script>window.__PO = {json.dumps(DATA, separators=(",", ":"))};</script><script>{JS}</script>')
open(os.path.join(OUT, "playoffs.html"), "w").write(page)
print(f"wrote out/playoffs.html: {len(TEAMS)} teams, weeks 14-18 for {len(SCHED)} teams, factors through week {WEEK - 1}")
