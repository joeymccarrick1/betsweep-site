"""Saved mixed-sport slips on each sport's Live page (12/1, roadmap item 3): a slip with a leg in the sport is listed above the games
and each leg is read from the ESPN data the page already draws - canned here, so the test needs no game to be on.
SITE=<built site> python3 tests/sport_live_slips.py   (BASE=http://host:port to use a server that is already up)"""
import asyncio, functools, http.server, json, os, socket, sys, threading
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.environ.get("SITE") or os.path.join(HERE, "site"); B = os.environ.get("BASE")
if not B:
    _s = socket.socket(); _s.bind(("127.0.0.1", 0)); _port = _s.getsockname()[1]; _s.close()
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    _srv = http.server.ThreadingHTTPServer(("127.0.0.1", _port), functools.partial(_H, directory=SITE)); threading.Thread(target=_srv.serve_forever, daemon=True).start(); B = f"http://127.0.0.1:{_port}"
def page_data(sport):
    h = open(os.path.join(SITE, sport, "live", "index.html"), encoding="utf-8").read(); i = h.find("window.__SPL = ") + 15
    return json.loads(h[i:h.find(";</script>", i)])
ok=[0,0]
def check(c,w): ok[0 if c else 1]+=1; print(('PASS ' if c else 'FAIL ')+w)
async def run(pg, sport, slips, sb, summaries):
    async def route(r):
        u=r.request.url
        if 'scoreboard' in u: await r.fulfill(status=200, content_type='application/json', body=json.dumps(sb))
        elif 'summary' in u:
            eid=u.split('event=')[1].split('&')[0]; await r.fulfill(status=200, content_type='application/json', body=json.dumps(summaries.get(eid,{})))
        else: await r.continue_()
    await pg.route('**/site.api.espn.com/**', route)
    await pg.goto(B+f'/{sport}/live/'); await pg.evaluate("s=>localStorage.setItem('bs_xslips',JSON.stringify(s))", slips); await pg.reload(); await pg.wait_for_timeout(1500)
    return await pg.evaluate("""()=>{var el=document.getElementById('spmine'); return {hidden: el.hidden, slips: [].map.call(el.querySelectorAll('.ms'), m=>({cls:m.className, head:m.querySelector('span').textContent, legs:[].map.call(m.querySelectorAll('li'), li=>li.className+' | '+li.innerText.replace(/\\s+/g,' '))}))}}""")
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':390,'height':844}); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)[:200]))
        # ---- NBA
        D=page_data('nba'); g=D['g'][0]; pid=[k for k,v in D['p'].items() if v[1] in (g['a'],g['h'])][0]; nm=D['p'][pid][0]
        ev=lambda st,hs,as_,det: {"events":[{"id":g['id'],"status":{"type":{"state":st,"shortDetail":det}},"competitions":[{"competitors":[{"homeAway":"home","score":str(hs)},{"homeAway":"away","score":str(as_)}],"details":[]}]}]}
        box={g['id']:{"boxscore":{"players":[{"statistics":[{"labels":["MIN","PTS","REB","AST","3PT"],"athletes":[{"athlete":{"id":pid},"stats":["24","17","5","3","2-5"]},{"athlete":{"id":"999001"},"stats":["10","4","1","0","0-1"]}]}]}]}}}
        legs=[{"id":f"{pid}|pts|15","sp":"nba","n":nm,"l":"15+ points","p":.6,"g":g['id'],"gk":"x"},{"id":f"{pid}|reb|8","sp":"nba","n":nm,"l":"8+ rebounds","p":.3,"g":g['id'],"gk":"x"},{"id":"777|pts|10","sp":"nba","n":"Bench Guy","l":"10+ points","p":.3,"g":g['id'],"gk":"x"},{"id":"g1|HUL to win","sp":"epl","n":"HUL to win","l":"match result","p":.36,"g":"g1","gk":"y"},{"id":"nfl|A|B|1","sp":"nfl","k":"A|B|1","n":"A","l":"B 1","p":.5,"r":"HIT","a":"had 3"}]
        r=await run(pg,'nba',[{"id":"x1","name":"Mixed 1","legs":legs,"saved":1},{"id":"x2","name":"Decided","legs":[dict(legs[0],r="HIT")],"saved":2},{"id":"x3","name":"EPL only","legs":[legs[3]],"saved":3}], ev('in',50,48,'Q3 4:10'), box)
        s=r['slips']; 
        check(not r['hidden'] and len(s)==1 and s[0]['head']=='2 of 5 in', "NBA live: only the open slip with an NBA leg is listed, 2 of 5 legs in")
        L=s[0]['legs'] if s else []
        check(len(L)==5 and L[0].startswith('hit') and '17 so far' in L[0] and L[1].startswith('live') and '5 of 8' in L[1] and 'Q3 4:10' in L[1] and L[2].startswith('live') and L[3].startswith('other') and L[4].startswith('hit'), "a line already reached is in, one still short shows where it stands, a player with no line yet waits, another sport's leg points to My BetSweep")
        r=await run(pg,'nba',[{"id":"x1","name":"Mixed 1","legs":legs[:3],"saved":1}], ev('post',101,99,'Final'), box)
        L=r['slips'][0]['legs']; check(L[0].startswith('hit') and L[1].startswith('miss') and 'finished on 5' in L[1] and L[2].startswith('void') and r['slips'][0]['cls'].endswith(' l') and r['slips'][0]['head']=='Lost', "at the final a short line is a miss, a player with no box-score line is void, and the slip reads Lost")
        # ---- soccer (EPL)
        D=page_data('epl'); g=D['g'][0]
        sb={"events":[{"id":g['id'],"status":{"type":{"state":"in","shortDetail":"63'"}},"competitions":[{"competitors":[{"homeAway":"home","score":"1"},{"homeAway":"away","score":"0"}],"details":[{"scoringPlay":True,"type":{"text":"Goal"},"athletesInvolved":[{"displayName":"Erling Haaland"}]}]}]}]}
        sm={g['id']:{"rosters":[{"roster":[{"starter":True,"athlete":{"id":"55","displayName":"Erling Haaland"},"stats":[{"name":"totalGoals","value":1},{"name":"totalShots","value":3},{"name":"shotsOnTarget","value":1},{"name":"goalAssists","value":0}]}]}]}}
        legs=[{"id":f"{g['b']}|{g['h']} to win","sp":"epl","n":f"{g['h']} to win","l":"match result","g":g['b'],"p":.5},{"id":f"{g['b']}|Both teams to score","sp":"epl","n":"Both teams to score","l":"yes","g":g['b'],"p":.5},{"id":f"9|{g['b']}|goal|1","sp":"epl","n":"Haaland","l":"anytime goal","g":g['b'],"p":.5},{"id":f"9|{g['b']}|shots|4","sp":"epl","n":"Haaland","l":"4+ shots","g":g['b'],"p":.5},{"id":f"9|{g['b']}|sot|1","sp":"epl","n":"Haaland","l":"1+ shots on target","g":g['b'],"p":.5}]
        r=await run(pg,'epl',[{"id":"e1","name":"EPL slip","legs":legs,"saved":1}], sb, sm); L=r['slips'][0]['legs']; 
        check(L[0].startswith('live') and 'as it stands yes' in L[0] and L[1].startswith('live') and 'as it stands no' in L[1] and L[2].startswith('hit') and L[3].startswith('live') and '3 of 4' in L[3] and L[4].startswith('hit'), "soccer live: the result as it stands, a scorer is in at once, shots count up from ESPN's box by the player's name")
        # ---- CFB
        D=page_data('cfb'); g=D['g'][0]
        sb={"events":[{"id":g['id'],"status":{"type":{"state":"in","shortDetail":"Q2 8:00"}},"competitions":[{"competitors":[{"homeAway":"home","score":"14"},{"homeAway":"away","score":"10"}]}]}]}
        legs=[{"id":f"{g['id']}|hs","sp":"cfb","n":f"{g['h']} -3.5","l":"spread","g":g['id'],"p":.5},{"id":f"{g['id']}|o","sp":"cfb","n":"Over 20.5","l":"total points","g":g['id'],"p":.5},{"id":f"{g['id']}|am","sp":"cfb","n":f"{g['a']} ML","l":"moneyline","g":g['id'],"p":.5}]
        r=await run(pg,'cfb',[{"id":"c1","name":"CFB slip","legs":legs,"saved":1}], sb, {}); L=r['slips'][0]['legs']; 
        check(L[0].startswith('live') and 'ahead by 0.5' in L[0] and L[1].startswith('hit') and L[2].startswith('live') and 'behind by 4' in L[2], "college football live: the spread and the moneyline as they stand, an over is in once the points are there")
        check(not errs, f"no script errors {errs[:2]}")
        await b.close(); print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
asyncio.run(main())
