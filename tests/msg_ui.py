"""Messages page (owner 11/29 11:42 PM), offline: the Supabase client is replaced by an in-memory fake that answers the same calls the page
makes (rpc msg_* and the table reads), so the page's flows are checked without the database: signed out -> sign-in card; signed in without
the 21+ confirmation -> the gate, which refuses an unticked box; then the inbox (Lounge pinned first, a request in Requests), opening a DM,
sending a message, attaching the betslip as a slip card and tailing it, the request banner (links stay plain until accepted), the AI badge,
and the phone layout (one pane at a time, the composer on screen). The database's own rules are in sql/messages_v1.sql.
  [SITE=<built site dir>] python3 tests/msg_ui.py
"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

SITE = os.environ.get("SITE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site"))
PORT = 8932
ok = [0, 0]
def check(c, msg):
    ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + msg)

FAKE = r"""
(function(){
  var ME = {id: 'u-me', email: 'x@y.z'}, signed = __SIGNED__, aged = __AGED__;
  var now = Date.now(), iso = function(m){ return new Date(now - m * 60000).toISOString(); };
  var P = {'u-me': {user_id: 'u-me', handle: 'TestMe', emoji: null, color: 2, is_bot: false}, 'u-bob': {user_id: 'u-bob', handle: 'BobBets', emoji: '🔥', color: 4, is_bot: false},
           'u-bot': {user_id: 'u-bot', handle: 'sweeper101', emoji: null, color: 5, is_bot: true}, 'u-eve': {user_id: 'u-eve', handle: 'EveStranger', emoji: null, color: 1, is_bot: false}};
  var R = [{room_id: 'r-lounge', kind: 'lounge', name: 'The Lounge', emoji: '🏈', state: 'active', muted: false, role: 'member', last_at: iso(30), last_body: 'Panthers ML is free money', last_handle: 'sweeper101', unread: 2, people: [{id: 'u-me', h: 'TestMe', st: 'active', role: 'member'}], invite: null},
           {room_id: '11111111-1111-1111-1111-111111111111', kind: 'dm', name: null, emoji: null, state: 'active', muted: false, role: 'member', last_at: iso(5), last_body: 'you on Hubbard?', last_handle: 'BobBets', unread: 1, people: [{id: 'u-me', h: 'TestMe', st: 'active', role: 'member'}, {id: 'u-bob', h: 'BobBets', e: '🔥', c: 4, st: 'active', role: 'member'}], invite: null},
           {room_id: '22222222-2222-2222-2222-222222222222', kind: 'dm', name: null, emoji: null, state: 'request', muted: false, role: 'member', last_at: iso(2), last_body: 'check https://evil.example/pay', last_handle: 'EveStranger', unread: 1, people: [{id: 'u-me', h: 'TestMe', st: 'request', role: 'member'}, {id: 'u-eve', h: 'EveStranger', st: 'active', role: 'member'}], invite: null}];
  var M = [{id: 1, room_id: 'r-lounge', user_id: 'u-bot', body: 'Panthers ML is free money', slip: null, reply_to: null, status: 'ok', created_at: iso(30)},
           {id: 2, room_id: '11111111-1111-1111-1111-111111111111', user_id: 'u-bob', body: 'you on Hubbard?', slip: null, reply_to: null, status: 'ok', created_at: iso(5)},
           {id: 3, room_id: '22222222-2222-2222-2222-222222222222', user_id: 'u-eve', body: 'check https://evil.example/pay', slip: null, reply_to: null, status: 'ok', created_at: iso(2)}];
  var RX = [], seq = 10; window.__calls = [];
  function Q(t){ this.t = t; this.f = []; }
  var FP = [], FV = [], FT = [];   // feed_posts / feed_votes / feed_tails (11/30: a Lounge slip is also a Social post)
  Q.prototype.insert = function(row){ var t = this.t; window.__calls.push(['insert:' + t, row]);
    if(t === 'feed_posts'){ var r0 = Object.assign({id: 501, score: 0, tails: 0}, row); FP.push(r0); this.ins = [{id: 501}]; }
    if(t === 'feed_votes'){ FV.push({post_id: row.post_id, user_id: 'u-me'}); FP.forEach(function(x){ if(x.id === row.post_id) x.score++; }); }
    if(t === 'feed_tails'){ FT.push({post_id: row.post_id, user_id: 'u-me'}); FP.forEach(function(x){ if(x.id === row.post_id) x.tails++; }); }
    return this; };
  Q.prototype.delete = function(){ this.del = 1; return this; };
  Q.prototype.select = function(){ return this; }; Q.prototype.order = function(){ return this; }; Q.prototype.limit = function(){ return this; }; Q.prototype.not = function(){ return this; };
  Q.prototype.eq = function(k, v){ this.f.push(function(r){ return r[k] === v; }); return this; };
  Q.prototype.in = function(k, v){ this.f.push(function(r){ return v.indexOf(r[k]) >= 0; }); return this; };
  Q.prototype.ilike = function(k, v){ this.f.push(function(r){ return String(r[k]).toLowerCase() === String(v).toLowerCase(); }); return this; };
  Q.prototype.then = function(res){ if(this.ins) return Promise.resolve({data: this.ins, error: null}).then(res);
    if(this.del){ var g0 = this.f; if(this.t === 'feed_votes'){ FV = FV.filter(function(r){ var hit = g0.every(function(g){ return g(r); }); if(hit) FP.forEach(function(x){ if(x.id === r.post_id) x.score--; }); return !hit; }); } window.__calls.push(['delete:' + this.t]); return Promise.resolve({data: null, error: null}).then(res); }
    var rows = this.t === 'msg_age' ? (aged ? [{user_id: 'u-me'}] : []) : this.t === 'msg_messages' ? M.slice().sort(function(a, b){ return b.id - a.id; }) : this.t === 'feed_profiles' ? Object.keys(P).map(function(k){ return P[k]; }) :
      this.t === 'msg_reactions' ? RX : this.t === 'msg_prefs' ? [] : this.t === 'msg_blocks' ? [] : this.t === 'feed_posts' ? FP : this.t === 'feed_votes' ? FV : this.t === 'feed_tails' ? FT : [];
    var f = this.f; return Promise.resolve({data: rows.filter(function(r){ return f.every(function(g){ return g(r); }); }), error: null}).then(res); };
  var rpc = function(n, a){ window.__calls.push([n, a]); var d = null, e = null;
    if(n === 'msg_age_confirm') aged = true;
    else if(n === 'msg_inbox') d = JSON.parse(JSON.stringify(R));
    else if(n === 'msg_send'){ if(!a.p_body && !a.p_slip) e = {message: 'Type something'}; else { M.push({id: ++seq, room_id: a.p_room, user_id: 'u-me', body: a.p_body, slip: a.p_slip, reply_to: a.p_reply, status: 'ok', created_at: new Date().toISOString()}); d = seq; } }
    else if(n === 'msg_accept'){ R.forEach(function(x){ if(x.room_id === a.p_room) x.state = a.p_yes ? 'active' : 'left'; }); R = R.filter(function(x){ return x.state !== 'left'; }); }
    else if(n === 'msg_lounge') d = 'r-lounge';
    else if(n === 'msg_people') d = Object.keys(P).filter(function(k){ return k !== 'u-me' && P[k].handle.toLowerCase().indexOf(a.p_q.toLowerCase()) === 0; }).map(function(k){ var p = P[k]; return {id: p.user_id, h: p.handle, e: p.emoji, c: p.color, bot: p.is_bot, follows_me: false}; });
    else if(n === 'msg_dm'){ d = '33333333-3333-3333-3333-333333333333'; if(!R.some(function(x){ return x.room_id === d; })) R.push({room_id: d, kind: 'dm', state: 'active', muted: false, role: 'member', last_at: new Date().toISOString(), last_body: null, unread: 0, people: [{id: 'u-me', h: 'TestMe', st: 'active'}, {id: a.p_user, h: P[a.p_user].handle, bot: P[a.p_user].is_bot, st: 'active'}]}); }
    else if(n === 'msg_group'){ d = '44444444-4444-4444-4444-444444444444'; R.push({room_id: d, kind: 'group', name: a.p_name, emoji: a.p_emoji, state: 'active', role: 'owner', muted: false, last_at: new Date().toISOString(), unread: 0, invite: 'abc123', people: [{id: 'u-me', h: 'TestMe', st: 'active', role: 'owner'}]}); }
    return Promise.resolve({data: d, error: e}); };
  var client = {from: function(t){ return new Q(t); }, rpc: rpc, channel: function(){ return {on: function(){ return this; }, subscribe: function(){ return this; }}; }, removeChannel: function(){}};
  window.bsAccount = {client: client, user: signed ? ME : null, signIn: function(){ window.__signin = 1; }};
  /* the week is not known yet when this runs (the page sets it later), so the slip is stored for every week: the test passed only while
     the build's week was 12 (12/1) */
  try { for(var wk = 1; wk <= 22; wk++) localStorage.setItem('bs_slipk_w' + wk, JSON.stringify(['Chuba Hubbard|Rushing Yards|70', 'Jalen Coker|Receptions|3'])); } catch(e){}
  // the board this week, as /import.js would read it: both legs in one game three hours out
  window.BSImport = {data: function(){ var w = (window.__MSGCFG || {}).week || window.__BSW || 12; return Promise.resolve({week: w, games: [{gid: 'CAR-TB', ko: now + 3 * 3600e3}],
    legs: [{pl: 'Chuba Hubbard', m: 'Rushing Yards', ms: 'Rushing Yards', ln: 70, o: 104, g: 'CAR-TB', tm: 'CAR', opp: 'TB', fd: {m: '42.1', s: '7'}}, {pl: 'Jalen Coker', m: 'Receptions', ms: 'Receptions', ln: 3, o: -340, g: 'CAR-TB', tm: 'CAR', opp: 'TB'}]}); }};
  Object.defineProperty(window, 'bsAccount', {value: window.bsAccount, writable: false, configurable: false});
})();
"""


def main():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        def page(signed, aged, w=1280, h=900):
            c = b.new_context(viewport={"width": w, "height": h}, service_workers="block", is_mobile=w < 500, has_touch=w < 500)
            c.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
            c.add_init_script(FAKE.replace("__SIGNED__", "true" if signed else "false").replace("__AGED__", "true" if aged else "false"))
            pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(f"http://127.0.0.1:{PORT}/messages/", wait_until="load"); pg.wait_for_timeout(900)
            return c, pg, errs
        c, pg, errs = page(False, False)
        t = pg.inner_text("#mstage"); pg.click("#msgsi")
        check("Sign in to message" in t and pg.evaluate("window.__signin") == 1 and not errs, f"signed out: a sign-in card whose button opens sign-in ({errs[:1]})"); c.close()
        c, pg, errs = page(True, False)
        pg.click("#msg21go"); e1 = pg.inner_text("#msg21e"); pg.check("#msg21"); pg.click("#msg21go"); pg.wait_for_timeout(600)
        calls = [x[0] for x in pg.evaluate("window.__calls")]
        check("21 or older" in e1 and "msg_age_confirm" in calls and pg.locator("#rows li").count() >= 2, f"the 21+ gate refuses an unticked box ('{e1}'), then turns Messages on and shows the inbox"); c.close()
        c, pg, errs = page(True, True)
        names = pg.locator("#rows .nm").all_inner_texts(); reqn = pg.inner_text("#reqn")
        check(names and names[0].startswith("The Lounge") and any("BobBets" in n for n in names) and not any("EveStranger" in n for n in names) and reqn == "1",
              f"inbox: the Lounge first, chats {names}, the stranger's DM waits in Requests ({reqn})")
        pg.click('[data-room="11111111-1111-1111-1111-111111111111"]'); pg.wait_for_timeout(500)
        safe = pg.locator("#rbanner .safe").count()
        pg.fill("#txt", "hammer it"); pg.click("#send"); pg.wait_for_timeout(500)
        last = pg.locator("#feed .m").last.inner_text()
        check("hammer it" in last and safe == 1, f"a DM opens with the safety note and a sent message shows in the chat ({last[:40]!r})")
        pg.click("#addslip"); pg.wait_for_timeout(200); card = pg.locator("#att .slip").inner_text()
        pg.click("#send"); pg.wait_for_timeout(500)
        sent = [x for x in pg.evaluate("window.__calls") if x[0] == "msg_send"][-1][1]
        check("2-leg slip" in card and sent["p_slip"] and len(sent["p_slip"]["k"]) == 2 and pg.locator("#feed .m .slip").count() == 1, "+ Slip attaches the betslip as a card and it posts as a slip with its 2 legs")
        pg.evaluate("localStorage.removeItem('bs_slipk_w' + (window.__BSW || 12))")
        pg.locator("#feed .m .slip [data-tail]").click(); pg.wait_for_timeout(200)
        keys = pg.evaluate("Object.keys(localStorage).filter(function(k){ return /^bs_slipk_w/.test(k); }).map(function(k){ return JSON.parse(localStorage.getItem(k)).length; })")
        drawer = pg.evaluate("!!document.querySelector('.bsdrov') && getComputedStyle(document.querySelector('.bsdrov')).display !== 'none'")
        check(keys and keys[0] == 2 and drawer, f"Tail it loads the slip's legs into the reader's betslip and opens it ({keys}, sheet open {drawer})")
        pg.evaluate("window.bsDrawer && window.bsDrawer.close()"); pg.wait_for_timeout(300)
        # owner 11/30 7:06 PM: a slip dropped in the Lounge goes up on Social too, and its upvotes / tails are the Social post's
        pg.evaluate("localStorage.setItem('bs_slipk_w' + ((window.__MSGCFG || {}).week || window.__BSW || 12), JSON.stringify(['Chuba Hubbard|Rushing Yards|70', 'Jalen Coker|Receptions|3']))")
        pg.click('[data-room="r-lounge"]'); pg.wait_for_timeout(600); pg.click("#addslip"); pg.wait_for_timeout(200); pg.fill("#txt", "Panthers run it"); pg.click("#send"); pg.wait_for_timeout(900)
        cl = pg.evaluate("window.__calls"); ins = [x[1] for x in cl if x[0] == "insert:feed_posts"]; ms = [x[1] for x in cl if x[0] == "msg_send"][-1]
        sc = pg.locator("#feed .m .slip").last; up = sc.locator("[data-up]")
        check(ins and len(ins[0]["legs"]) == 2 and ins[0]["fd_odds"] and ins[0]["title"] == "Panthers run it" and ms["p_slip"].get("post") == 501 and up.count() == 1 and "0" in up.inner_text()
              and sc.locator('a[href="/social/#p501"]').count() == 1, f"a Lounge slip is posted to Social first (2 legs, its price, the message as title) and the card links to that post with an upvote ({ins[:1] and ins[0].get('fd_odds')}, {ms['p_slip']})")
        up.click(); pg.wait_for_timeout(500); up = pg.locator("#feed .m .slip").last.locator("[data-up]")
        v1 = [x for x in pg.evaluate("window.__calls") if x[0] == "insert:feed_votes"]
        check(v1 and v1[-1][1]["post_id"] == 501 and "1" in up.inner_text() and up.get_attribute("aria-pressed") == "true", f"▲ in the Lounge is a Social upvote on the same post ({up.inner_text()!r})")
        up.click(); pg.wait_for_timeout(500); up = pg.locator("#feed .m .slip").last.locator("[data-up]")
        check("delete:feed_votes" in [x[0] for x in pg.evaluate("window.__calls")] and "0" in up.inner_text() and up.get_attribute("aria-pressed") == "false", "tapping it again takes the upvote back")
        pg.evaluate("window.bsDrawer && window.bsDrawer.close()"); pg.wait_for_timeout(300)
        pg.click("#room .bk") if pg.locator("#room .bk").is_visible() else None
        pg.click('[data-tab="req"]'); pg.click('[data-room="22222222-2222-2222-2222-222222222222"]'); pg.wait_for_timeout(500)
        banner = pg.inner_text("#rbanner"); links = pg.locator("#feed a").count(); cmp = pg.locator("#room .cmp").is_hidden()
        check("wants to message you" in banner and links == 0 and cmp, f"a request: banner with Accept / Delete / Block, its link is plain text ({links} links), no composer until accepted")
        pg.click('[data-acc="1"]'); pg.wait_for_timeout(600)
        check(pg.locator("#feed a").count() == 1 and pg.locator("#room .cmp").is_visible(), "accepting turns the link on and opens the composer")
        pg.click("#room .bk") if pg.locator("#room .bk").is_visible() else None
        pg.click("#newdm"); pg.fill("#pq", "swe"); pg.wait_for_timeout(500)
        res = pg.inner_text("#pres"); pg.click("#pres [data-p]"); pg.wait_for_timeout(500)
        check("sweeper101" in res and "AI" in res and "AI" in pg.inner_text("#rtt") and "not a person" in pg.inner_text("#rtt"), "New DM finds sweeper101 with its AI badge, and its chat says it is BetSweep's AI account, not a person")
        pg.click("#newgr"); pg.fill("#gn", "Sunday Sweat Crew"); pg.click("#ggo"); pg.wait_for_timeout(500)
        check("Sunday Sweat Crew" in pg.inner_text("#rtt") and not errs, f"+ Group makes a group and opens it ({errs[:1]})"); c.close()
        c, pg, errs = page(True, True, 390, 844)
        inbox_vis = pg.locator(".inbox").is_visible() and pg.locator("#room").is_hidden()
        pg.click('[data-room="11111111-1111-1111-1111-111111111111"]'); pg.wait_for_timeout(500)
        box = pg.locator("#txt").bounding_box(); room_vis = pg.locator(".inbox").is_hidden() and pg.locator("#room").is_visible()
        over = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1")
        pg.click("#room .bk"); pg.wait_for_timeout(300); back = pg.locator(".inbox").is_visible()
        check(inbox_vis and room_vis and box and box["y"] + box["height"] <= 844 and not over and back and not errs, f"phone: inbox, then the chat alone with its composer on screen ({box and round(box['y'])}px), nothing wider than the screen, Back returns ({errs[:1]})")
        c.close(); b.close()
    srv.shutdown()
    print(f"{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)


main()
