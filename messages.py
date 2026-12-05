"""messages.py - BetSweep Messages (owner 11/29 11:42 PM): "Make a whole section of the app that is messages where you can talk to other
people. Make it comparable to Discord. You can make your own group chats. Look up how discord regulates it". Asked: DMs + group chats for
v1, Discord as the model, anything that would make BetSweep stand out; signed-in, 21+ confirmed only.

What it takes from Discord: DMs, invite-only group chats of up to 25 with an owner and admins, invite links, message requests for people you
don't follow (links stay plain text until you accept, three messages at most until then), a first-contact safety note, block (no DMs, their
messages hidden from you everywhere), report (three reports hide a message), who-can-DM-me, mute, replies, reactions, unread counts.
What is BetSweep's own: a betslip is a message - share yours and everyone in the chat gets a card with the legs and a Tail button that loads
it into their slip; the Lounge, one open room BetSweep runs (10-second slowmode) where the AI picks account (sweeper101) talks too.
Text and slips only - no pictures or files in v1 (the hardest thing Discord has to police).

Everything is enforced in the database (gen/sql/messages_v1.sql, run by the owner): this page only asks. Live updates come over Supabase
Realtime; if that is not reachable the open chat checks every 5 seconds and the inbox every 20.
"""
import json

GROUP_EMOJI = ['🏈', '🔥', '🔒', '💰', '🎯', '🚀', '🐐', '👑', '💎', '🍀', '⚡', '🎲']
REACTS = ['🔥', '🔒', '💰', '😬', '🫡', '😂']

CSS = r"""
.msg{max-width:1100px;margin:0 auto;padding:8px 14px 120px}
.msg h1{font-family:var(--display);font-weight:800;font-size:34px;line-height:1;margin:6px 0 4px;letter-spacing:-.01em}
.msg .lede{margin:0 0 12px;color:var(--mute);font-size:14px}
.msg button{font:inherit;cursor:pointer}
.msg .card0{border:1.5px solid var(--line);border-radius:14px;background:var(--card);padding:18px}
.msg .card0 h2{font-family:var(--display);font-weight:800;font-size:24px;margin:0 0 6px}
.msg .card0 p{margin:0 0 10px;color:var(--mute);font-size:14px;line-height:1.45} .msg .card0 ul{margin:0 0 14px;padding-left:18px;font-size:14px;line-height:1.5}
.msg .pri{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:999px;border:0;background:var(--red);color:#fff;font-family:var(--display);font-weight:700;font-size:16px;letter-spacing:.04em;text-transform:uppercase}
.msg .pri:disabled{opacity:.5} .msg .sec{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 14px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;text-transform:uppercase}
.msg .chk{display:flex;gap:10px;align-items:flex-start;margin:0 0 14px;font-size:14px} .msg .chk input{width:20px;height:20px;margin-top:1px;flex:none}
.msg .err{color:var(--bad);font-size:13px;min-height:18px;margin:6px 0 0}
.msg .wrap{display:grid;grid-template-columns:330px minmax(0,1fr);gap:14px;align-items:start}
.msg .inbox,.msg .room{border:1.5px solid var(--line);border-radius:14px;background:var(--card);min-width:0}
.msg .inbox{position:sticky;top:120px;max-height:calc(100vh - 140px);display:flex;flex-direction:column}
@media (max-width:860px){ .msg .wrap{grid-template-columns:1fr} .msg .inbox{position:static;max-height:none} .msg.inroom .inbox{display:none} .msg:not(.inroom) .room{display:none} .msg.inroom h1,.msg.inroom .lede{display:none} }
.msg .ibh{display:flex;gap:6px;padding:10px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.msg .ibh .tabs{display:flex;gap:4px;flex:1 1 auto} .msg .ibh .tabs button{min-height:36px;padding:0 12px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);font-family:var(--display);font-weight:700;font-size:14px;letter-spacing:.04em;text-transform:uppercase}
.msg .ibh .tabs button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:var(--bg)} .msg .ibh .tabs b{display:inline-block;min-width:18px;margin-left:5px;padding:0 5px;border-radius:9px;background:var(--red);color:#fff;font-size:11px;line-height:18px}
.msg .ibh .nw{display:flex;gap:6px} .msg .ibh .nw button{min-height:36px;padding:0 11px;border-radius:999px;border:0;background:var(--red);color:#fff;font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.04em;text-transform:uppercase}
.msg .ibh .nw button.g{background:var(--chalk);color:var(--ink)} .msg .ibh .nw button.set{width:36px;height:36px;padding:0;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:16px}
.msg .rows{list-style:none;margin:0;padding:4px;overflow-y:auto}
.msg .rows li button{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:4px 10px;align-items:center;width:100%;text-align:left;padding:9px 8px;border:0;border-radius:10px;background:none;color:var(--ink)}
.msg .rows li button:hover,.msg .rows li button[aria-current=true]{background:var(--chalk)}
.msg .rows .nm{font-weight:700;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .msg .rows .pv{grid-column:2;font-size:13px;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msg .rows .tm{font-size:11.5px;color:var(--mute);grid-column:3;grid-row:1} .msg .rows .un{grid-column:3;grid-row:2;justify-self:end;min-width:20px;padding:0 6px;border-radius:10px;background:var(--red);color:#fff;font-size:11.5px;font-weight:700;line-height:20px;text-align:center}
.msg .rows .mu{grid-column:3;grid-row:2;justify-self:end;font-size:12px;opacity:.6}
.msg .rows li.lg button{background:linear-gradient(90deg,color-mix(in srgb,var(--red) 16%,transparent),transparent 70%)} .msg .rows li.lg .pv{color:var(--ink);opacity:.75}
.msg .rows .empty{padding:18px 12px;color:var(--mute);font-size:14px;line-height:1.45}
.msg .av{width:40px;height:40px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-family:var(--display);font-weight:800;font-size:17px;color:#fff;flex:none;grid-row:1 / span 2;position:relative}
.msg .av.em{font-size:20px} .msg .av.sm{width:30px;height:30px;font-size:13px} .msg .av.sm.em{font-size:15px}
.msg .av.c0{background:#c0392b}.msg .av.c1{background:#d35400}.msg .av.c2{background:#b7950b}.msg .av.c3{background:#1e8449}.msg .av.c4{background:#117a65}.msg .av.c5{background:#2471a3}.msg .av.c6{background:#6c3483}.msg .av.c7{background:#566573}
.msg .av.grp{background:var(--chalk);color:var(--ink);font-size:20px;border-radius:12px}
.msg .ai{display:inline-block;margin-left:6px;padding:0 6px;border-radius:5px;background:linear-gradient(135deg,#5b8def,#9b59d0);color:#fff;font-family:var(--display);font-weight:800;font-size:11px;letter-spacing:.06em;line-height:17px;vertical-align:2px}
.msg .room{display:flex;flex-direction:column;height:calc(100vh - 240px);min-height:460px}
@media (max-width:860px){ .msg .room{height:calc(100dvh - 190px);border-radius:12px} }
.msg .rh{display:flex;align-items:center;gap:10px;padding:10px 12px;border-bottom:1px solid var(--line)}
.msg .rh .bk{display:none;width:36px;height:36px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:18px} @media (max-width:860px){ .msg .rh .bk{display:inline-flex;align-items:center;justify-content:center} }
.msg .rh .tt{flex:1;min-width:0} .msg .rh .tt b{display:block;font-family:var(--display);font-weight:800;font-size:20px;line-height:1.1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .msg .rh .tt small{color:var(--mute);font-size:12.5px}
.msg .rh .mn{width:36px;height:36px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:18px;line-height:1}
.msg .feed{flex:1;overflow-y:auto;padding:10px 12px;display:flex;flex-direction:column;gap:2px;overscroll-behavior:contain}
.msg .feed .day{align-self:center;margin:10px 0 6px;font-size:11.5px;color:var(--mute);text-transform:uppercase;letter-spacing:.08em}
.msg .m{display:grid;grid-template-columns:30px minmax(0,1fr);gap:0 9px;padding:3px 6px;border-radius:8px;position:relative}
.msg .m:hover{background:color-mix(in srgb,var(--chalk) 55%,transparent)} .msg .m.cont .av,.msg .m.cont .who{display:none} .msg .m.cont{padding-top:1px}
.msg .m .who{grid-column:2;font-size:13px} .msg .m .who b{font-weight:700} .msg .m .who time{margin-left:6px;color:var(--mute);font-size:11.5px}
.msg .m .bd{grid-column:2;font-size:15px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere} .msg .m .bd a{color:var(--ink);text-decoration:underline}
.msg .m.del .bd,.msg .m.hid .bd{color:var(--mute);font-style:italic} .msg .m.mine .who b{color:var(--red)}
.msg .m .rp{grid-column:2;font-size:12.5px;color:var(--mute);border-left:3px solid var(--line);padding-left:8px;margin:2px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msg .m .ops{position:absolute;right:6px;top:-12px;display:none;gap:2px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:2px}
.msg .m:hover .ops,.msg .m.sel .ops{display:flex} .msg .m .ops button{width:32px;height:30px;border:0;background:none;color:var(--ink);border-radius:6px;font-size:15px} .msg .m .ops button:hover{background:var(--chalk)}
.msg .rx{grid-column:2;display:flex;gap:4px;flex-wrap:wrap;margin-top:3px} .msg .rx button{min-height:26px;padding:0 8px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:13px}
.msg .rx button[aria-pressed=true]{border-color:var(--red);background:color-mix(in srgb,var(--red) 14%,transparent)}
.msg .slip{grid-column:2;margin:5px 0 2px;border:1.5px solid var(--line);border-radius:12px;background:var(--bg);max-width:420px;overflow:hidden}
.msg .slip header{display:flex;align-items:baseline;gap:8px;padding:9px 12px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,color-mix(in srgb,var(--red) 22%,transparent),transparent)}
.msg .slip header b{font-family:var(--display);font-weight:800;font-size:17px;letter-spacing:.02em} .msg .slip header span{margin-left:auto;font-family:var(--display);font-weight:800;font-size:20px}
.msg .slip ol{margin:0;padding:6px 12px 6px 30px;font-size:13.5px;line-height:1.5} .msg .slip footer{display:flex;gap:6px;padding:8px 10px;border-top:1px solid var(--line)}
.msg .slip footer button,.msg .slip footer a{flex:1;min-height:36px;border-radius:999px;border:0;background:var(--red);color:#fff;font-family:var(--display);font-weight:700;font-size:13.5px;letter-spacing:.04em;text-transform:uppercase;display:inline-flex;align-items:center;justify-content:center;text-decoration:none}
.msg .slip footer a{background:var(--chalk);color:var(--ink)}
.msg .slip footer.soc button[data-up]{flex:0 0 auto;padding:0 14px;background:none;border:1.5px solid var(--line);color:var(--ink)} .msg .slip footer.soc button[data-up][aria-pressed="true"]{border-color:var(--red);color:var(--red)}
.msg .req{margin:10px 12px 0;padding:12px;border-radius:12px;border:1.5px solid var(--warn);background:color-mix(in srgb,var(--warn) 10%,transparent);font-size:14px;line-height:1.45}
.msg .req .b{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.msg .safe{margin:8px 12px 0;padding:9px 12px;border-radius:10px;background:var(--chalk);font-size:13px;line-height:1.4;color:var(--ink)}
.msg .cmp{border-top:1px solid var(--line);padding:8px 10px calc(8px + env(safe-area-inset-bottom,0px))}
.msg .cmp .rpto{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--mute);padding:0 4px 6px} .msg .cmp .rpto button{margin-left:auto;border:0;background:none;color:var(--ink);font-size:16px}
.msg .cmp .att{margin:0 0 6px} .msg .cmp .att .slip{max-width:none}
.msg .cmp .row{display:flex;gap:6px;align-items:flex-end}
.msg .cmp textarea{flex:1;min-height:44px;max-height:160px;resize:none;border:1.5px solid var(--line);border-radius:22px;background:var(--bg);color:var(--ink);padding:11px 14px;font:inherit;font-size:16px;line-height:1.3}
.msg .cmp .sl{min-height:44px;padding:0 12px;border-radius:22px;border:1.5px solid var(--line);background:none;color:var(--ink);font-family:var(--display);font-weight:700;font-size:13px;letter-spacing:.04em;text-transform:uppercase;white-space:nowrap}
.msg .cmp .go{width:44px;height:44px;border-radius:50%;border:0;background:var(--red);color:#fff;font-size:19px;flex:none} .msg .cmp .go:disabled{opacity:.45}
.msg .cmp .hint{font-size:12px;color:var(--mute);padding:4px 6px 0;min-height:16px}
.msg .blank{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;height:100%;padding:30px;text-align:center;color:var(--mute)}
.msg .blank b{font-family:var(--display);font-weight:800;font-size:26px;color:var(--ink)}
.msgdlg{position:fixed;inset:0;z-index:60;background:rgba(0,0,0,.5);display:flex;align-items:flex-end;justify-content:center}
@media (min-width:700px){ .msgdlg{align-items:center} }
.msgdlg .bx{width:min(520px,100%);max-height:88vh;overflow-y:auto;background:var(--card);color:var(--ink);border-radius:18px 18px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom,0px))}
@media (min-width:700px){ .msgdlg .bx{border-radius:16px} }
.msgdlg h3{font-family:var(--display);font-weight:800;font-size:24px;margin:0 0 10px;display:flex;align-items:center} .msgdlg h3 button{margin-left:auto;width:34px;height:34px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--ink);font-size:16px}
.msgdlg label{display:block;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin:10px 0 4px}
.msgdlg input[type=text],.msgdlg input[type=search]{width:100%;min-height:44px;border:1.5px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);padding:0 12px;font:inherit;font-size:16px;box-sizing:border-box}
.msgdlg .ems{display:flex;flex-wrap:wrap;gap:6px} .msgdlg .ems button{width:40px;height:40px;border-radius:10px;border:1.5px solid var(--line);background:none;font-size:20px} .msgdlg .ems button[aria-pressed=true]{border-color:var(--red);background:color-mix(in srgb,var(--red) 14%,transparent)}
.msgdlg .ppl{list-style:none;margin:8px 0 0;padding:0} .msgdlg .ppl li{display:flex;align-items:center;gap:10px;padding:6px 2px;border-bottom:1px solid var(--line)} .msgdlg .ppl li span{flex:1;min-width:0;font-weight:600}
.msgdlg .ppl li small{display:block;font-weight:400;color:var(--mute);font-size:12px} .msgdlg .ppl li button{min-height:34px;padding:0 12px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--ink);font-family:var(--display);font-weight:700;font-size:13px;text-transform:uppercase}
.msgdlg .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px} .msgdlg .chips button{min-height:32px;padding:0 10px;border-radius:999px;border:0;background:var(--chalk);color:var(--ink);font-size:13.5px}
.msgdlg .acts{display:flex;gap:8px;margin-top:16px} .msgdlg .acts .pri{flex:1}
.msgdlg .menu{list-style:none;margin:0;padding:0} .msgdlg .menu li button{width:100%;text-align:left;min-height:48px;padding:0 6px;border:0;border-bottom:1px solid var(--line);background:none;color:var(--ink);font-size:16px}
.msgdlg .menu li button.bad{color:var(--bad)} .msgdlg .radio label{display:flex;gap:10px;align-items:center;text-transform:none;letter-spacing:0;font-size:15px;color:var(--ink);margin:0;padding:10px 0;border-bottom:1px solid var(--line)}
.msgdlg .note{font-size:13px;color:var(--mute);line-height:1.45;margin:10px 0 0} .msgdlg .ok{color:var(--good)}
"""


def page(week):
    return (f"""<title>Messages · BetSweep</title>
<meta name="description" content="Talk bets with people on BetSweep: DMs, group chats and the Lounge. Share a slip and your friends can tail it in one tap. 21+.">
__BASE__
<style>__BASECSS__{CSS}{__import__("social").SCTABS_CSS}</style>
{__import__("social").sctabs("chats")}
<div class="msg" id="msg" data-week="{int(week)}">
 <h1>Messages</h1>
 <p class="lede">DMs, group chats and the Lounge. Drop a slip in a chat and everyone can tail it in one tap.</p>
 <div id="mstage"><div class="card0"><p>Loading…</p></div></div>
</div>
<script>window.__MSGCFG = {json.dumps({"emoji": GROUP_EMOJI, "reacts": REACTS, "week": int(week)}, ensure_ascii=False)};</script>
""" + JS)


JS = r"""<script>
(function(){
  var CFG = window.__MSGCFG || {}, W = CFG.week || +(window.__BSW || 0), root = document.getElementById('msg'), stage = document.getElementById('mstage');
  var A = null, C = null, ME = null, PROF = {}, ROOMS = [], TAB = 'chats', CUR = null, MSGS = [], RX = {}, REPLY = null, ATT = null, CH = null, POLL = null, IPOLL = null, SAFE = {};
  function $(q, r){ return (r || document).querySelector(q); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function err(e){ var m = (e && (e.message || e.error_description)) || String(e || ''); return m.replace(/^.*?exception:?\s*/i, ''); }
  function inits(h){ return String(h || '?').replace(/[^A-Za-z0-9]/g, '').slice(0, 2).toUpperCase() || '?'; }
  function hcol(p){ if(p && p.c != null) return ((+p.c | 0) % 8 + 8) % 8;   /* 12/4: a number 0-7 only - it goes into a class name */ var h = 0, t = String(p && p.h || ''); for(var i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) % 8; return h; }
  function av(p, sm){ p = p || {}; return '<i class="av c' + hcol(p) + (p.e ? ' em' : '') + (sm ? ' sm' : '') + '" aria-hidden="true">' + esc(p.e || inits(p.h)) + '</i>'; }
  function ai(p){ return p && p.bot ? '<span class="ai" title="BetSweep’s AI picks account">AI</span>' : ''; }
  function ago(t){ var d = (Date.now() - new Date(t)) / 1000; if(d < 60) return 'now'; if(d < 3600) return Math.floor(d / 60) + 'm'; if(d < 86400) return Math.floor(d / 3600) + 'h';
    var x = new Date(t); return d < 6 * 86400 ? x.toLocaleDateString([], {weekday: 'short'}) : x.toLocaleDateString([], {month: 'short', day: 'numeric'}); }
  function clock(t){ return new Date(t).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}); }
  function dayOf(t){ var x = new Date(t), n = new Date(); if(x.toDateString() === n.toDateString()) return 'Today'; n.setDate(n.getDate() - 1); if(x.toDateString() === n.toDateString()) return 'Yesterday';
    return x.toLocaleDateString([], {weekday: 'long', month: 'short', day: 'numeric'}); }
  function linkify(s, ok){ var e = esc(s); if(!ok) return e; return e.replace(/\bhttps:\/\/[^\s<]+[^\s<.,!?)]/g, function(u){ return '<a href="' + u + '" target="_blank" rel="noopener nofollow ugc">' + u + '</a>'; }); }
  function plain(k){ var q = String(k).split('|'); return q[0] + (q[1] && !/^(Moneyline|Spread|Total)$/.test(q[1]) ? ' ' + (/TD$/.test(q[1]) ? q[1] : q[2] + '+ ' + q[1].toLowerCase()) : (q[1] ? ' ' + q[1] + (q[2] ? ' ' + q[2] : '') : '')); }
  function slipKeys(w){ try { var a = JSON.parse(localStorage.getItem('bs_slipk_w' + w) || '[]'); return Array.isArray(a) ? a.filter(function(k){ return typeof k === 'string'; }) : []; } catch(e){ return []; } }
  function slipPrice(keys){ try { var q = window.bsSlipMath && window.bsSlipMath(keys); return q && q.price ? String(q.price) : ''; } catch(e){ return ''; } }
  function dlg(html){ var d = document.createElement('div'); d.className = 'msgdlg'; d.innerHTML = '<div class="bx" role="dialog" aria-modal="true">' + html + '</div>'; document.body.appendChild(d);
    d.addEventListener('click', function(e){ if(e.target === d || (e.target.closest && e.target.closest('[data-x]'))) d.remove(); });
    var f = d.querySelector('input,button:not([data-x])'); if(f) setTimeout(function(){ f.focus(); }, 30); return d; }
  function toast(t){ var d = dlg('<h3>' + esc(t) + '<button type="button" data-x aria-label="Close">✕</button></h3>'); setTimeout(function(){ d.remove(); }, 1600); }

  // ---- start: signed in? 21+ for Messages? ----
  function boot(n){ n = n || 0; A = window.bsAccount; if(!(A && A.client)){
      /* 12/1 audit: with the network down this sat on "Loading…" for twelve seconds and then gave up for good. It now says so after six and
         keeps trying for a minute, so a slow connection that comes through still opens the inbox without a reload. */
      if(n === 40) stage.innerHTML = '<div class="card0"><p>Still connecting. Messages need the network, so check your connection. This page keeps trying.</p></div>';
      if(n > 400){ stage.innerHTML = '<div class="card0"><p>Messages could not load. Check your connection and reload.</p></div>'; return; } return setTimeout(function(){ boot(n + 1); }, 150); }
    C = A.client; who(); document.addEventListener('bs-account', who); }
  function who(){ var u = A.user; if(!u){ stop(); ME = null;
      stage.innerHTML = '<div class="card0"><h2>Sign in to message</h2><p>Messages are for signed-in BetSweep members who are 21 or older. Talk slips with friends, start a group for your league, or hang out in the Lounge.</p><button type="button" class="pri" id="msgsi">Sign in</button></div>';
      $('#msgsi').addEventListener('click', function(){ if(A.signIn) A.signIn(); else { var b = document.querySelector('#bsacct .in'); if(b) b.click(); } }); return; }
    if(ME && ME.id === u.id) return; ME = {id: u.id};
    C.from('msg_age').select('user_id').eq('user_id', u.id).then(function(r){
      if(r.error){ stage.innerHTML = '<div class="card0"><h2>Messages is almost here</h2><p>It switches on in the next update. Check back soon.</p></div>'; return; }
      if(!r.data || !r.data.length) return gate();
      start(); }); }
  function gate(){ stage.innerHTML = '<div class="card0"><h2>Before you chat</h2><p>BetSweep Messages is for adults. A few house rules, the same spirit as Discord’s:</p><ul>' +
      '<li>21 and older only. If you are under 21, do not use Messages.</li><li>No selling picks, no asking anyone for money, no scams. Nobody from BetSweep will ever DM you for payment.</li>' +
      '<li>No hate, harassment or threats. Slurs are blocked outright.</li><li>Report anything that breaks these rules. Three reports hide a message until we look.</li>' +
      '<li>Messages are stored with your account. The people in a chat can read it, and we read reported messages. Text and slips only, no photos.</li></ul>' +
      '<label class="chk"><input type="checkbox" id="msg21"> I am 21 or older, and I’ll follow these rules.</label><button type="button" class="pri" id="msg21go">Turn on Messages</button><p class="err" id="msg21e"></p></div>';
    $('#msg21go').addEventListener('click', function(){ if(!$('#msg21').checked){ $('#msg21e').textContent = 'Tick the box to confirm you are 21 or older.'; return; }
      this.disabled = true; C.rpc('msg_age_confirm').then(function(r){ if(r.error){ $('#msg21go').disabled = false; $('#msg21e').textContent = err(r.error); return; } start(); }); }); }
  function stop(){ if(CH){ try { C.removeChannel(CH); } catch(e){} CH = null; } clearInterval(POLL); clearInterval(IPOLL); POLL = IPOLL = null; }

  // ---- the app ----
  function start(){
    stage.innerHTML = '<div class="wrap"><aside class="inbox" aria-label="Your chats"><div class="ibh"><div class="tabs" role="group"><button type="button" data-tab="chats" aria-pressed="true">Chats</button><button type="button" data-tab="req" aria-pressed="false">Requests<b id="reqn" hidden></b></button></div>' +
      '<div class="nw"><button type="button" id="newdm">+ DM</button><button type="button" class="g" id="newgr">+ Group</button><button type="button" class="set" id="mset" aria-label="Message settings" title="Who can message you">⚙</button></div></div><ul class="rows" id="rows"></ul></aside>' +
      '<section class="room" id="room" aria-live="polite"><div class="blank"><b>Pick a chat</b><span>Or start one: DM someone, make a group for your league, or say hi in the Lounge.</span></div></section></div>';
    stage.querySelector('.tabs').addEventListener('click', function(e){ var b = e.target.closest('[data-tab]'); if(!b) return; TAB = b.getAttribute('data-tab'); [].forEach.call(this.querySelectorAll('[data-tab]'), function(x){ x.setAttribute('aria-pressed', x === b); }); rows(); });
    $('#newdm').addEventListener('click', newDM); $('#newgr').addEventListener('click', newGroup); $('#mset').addEventListener('click', settings);
    $('#rows').addEventListener('click', function(e){ var b = e.target.closest('[data-room]'); if(b) open(b.getAttribute('data-room')); });
    var qs = new URLSearchParams(location.search), j = qs.get('join'), to = qs.get('to');
    var after = function(){ var h = location.hash.match(/^#r=([0-9a-f-]{36})$/); if(h) open(h[1]); };
    if(j) C.rpc('msg_join', {p_code: j}).then(function(r){ history.replaceState(null, '', '/messages/'); if(r.error) toast(err(r.error)); else { inbox(function(){ open(r.data); }); } });
    else if(to) C.from('feed_profiles').select('user_id').ilike('handle', to).limit(1).then(function(r){ history.replaceState(null, '', '/messages/'); var u = r.data && r.data[0]; if(!u) return inbox(after);
      C.rpc('msg_dm', {p_user: u.user_id}).then(function(x){ if(x.error) toast(err(x.error)); inbox(function(){ if(x.data) open(x.data); }); }); });
    else inbox(after);
    C.rpc('msg_lounge').then(function(){ inbox(); });   // everyone 21+ sits in the Lounge
    IPOLL = setInterval(function(){ if(!document.hidden) inbox(); }, 20000);
    window.addEventListener('popstate', function(){ var h = location.hash.match(/^#r=([0-9a-f-]{36})$/); if(h) open(h[1], true); else close(true); });
  }
  // 12/4 (race audit): the inbox and a room's messages are asked for by a timer, by the live channel and after every send, so two answers
  // can be out at once; on a slow phone the older one could land last and take a message just sent off the screen. Each answer carries
  // its number and one older than the last shown is dropped.
  var ISEQ = 0, ISHOWN = 0, LSEQ = 0, LSHOWN = 0;
  function inbox(cb){ var my = ++ISEQ; C.rpc('msg_inbox').then(function(r){ if(my < ISHOWN){ if(cb) cb(); return; } ISHOWN = my; if(r.error){ $('#rows').innerHTML = '<li class="empty">' + esc(err(r.error)) + '</li>'; return; }
    ROOMS = r.data || []; ROOMS.forEach(function(x){ (x.people || []).forEach(function(p){ PROF[p.id] = p; }); }); rows(); if(CUR) head(); badge(); if(cb) cb(); }); }
  function badge(){ if(window.bsMsgBadge) window.bsMsgBadge(ROOMS.reduce(function(t, m){ return t + (m.room_id === CUR ? 0 : m.state === 'request' ? Math.max(1, m.unread || 0) : (m.muted ? 0 : (m.unread || 0))); }, 0)); }
  function roomOf(id){ return ROOMS.filter(function(x){ return x.room_id === id; })[0]; }
  function others(x){ return (x.people || []).filter(function(p){ return p.id !== ME.id; }); }
  function title(x){ if(x.kind === 'lounge') return {t: 'The Lounge', a: '<i class="av grp" aria-hidden="true">🏈</i>'};
    if(x.kind === 'group') return {t: x.name, a: '<i class="av grp" aria-hidden="true">' + esc(x.emoji || '💬') + '</i>'};
    var o = others(x)[0] || {h: 'Someone'}; return {t: '@' + o.h, b: ai(o), a: av(o)}; }
  function rows(){ var ul = $('#rows'); if(!ul) return; var req = ROOMS.filter(function(x){ return x.state === 'request'; }), n = $('#reqn');
    n.hidden = !req.length; n.textContent = req.length;
    var list = TAB === 'req' ? req : ROOMS.filter(function(x){ return x.state === 'active'; }).sort(function(a, b){ return (a.kind === 'lounge' ? -1 : 0) - (b.kind === 'lounge' ? -1 : 0) || new Date(b.last_at) - new Date(a.last_at); });
    if(!list.length){ ul.innerHTML = '<li class="empty">' + (TAB === 'req' ? 'No requests. Messages from people you don’t follow land here first, and nothing they send reaches your chats until you accept.' : 'No chats yet. Tap + DM to message someone, or + Group to start one for your crew.') + '</li>'; return; }
    ul.innerHTML = list.map(function(x){ var t = title(x), pv = x.last_body ? (x.kind !== 'dm' && x.last_handle ? x.last_handle + ': ' : '') + x.last_body : (x.kind === 'lounge' ? 'BetSweep’s open room. Be cool, talk ball.' : x.state === 'request' ? 'Wants to chat' : 'Say hi');
      return '<li' + (x.kind === 'lounge' ? ' class="lg"' : '') + '><button type="button" data-room="' + x.room_id + '"' + (CUR === x.room_id ? ' aria-current="true"' : '') + '>' + t.a + '<span class="nm">' + esc(t.t) + (t.b || '') + '</span><span class="tm">' + (x.last_body ? ago(x.last_at) : '') + '</span>' +
        '<span class="pv">' + esc(pv) + '</span>' + (x.unread && !x.muted ? '<span class="un">' + (x.unread > 99 ? '99+' : x.unread) + '</span>' : x.muted ? '<span class="mu" title="Muted">🔕</span>' : '') + '</button></li>'; }).join(''); }

  // ---- one chat ----
  function open(id, fromPop){ if(!id) return; CUR = id; REPLY = null; ATT = null; MSGS = []; RX = {}; root.classList.add('inroom'); if(!fromPop) history.pushState(null, '', '#r=' + id);
    var x = roomOf(id); if(!x) return inbox(function(){ if(roomOf(id)) open(id, true); else close(); });
    $('#room').innerHTML = '<div class="rh"><button type="button" class="bk" aria-label="Back to chats">←</button>' + title(x).a + '<div class="tt" id="rtt"></div><button type="button" class="mn" aria-label="Chat options">⋯</button></div><div id="rbanner"></div><div class="feed" id="feed" tabindex="0"></div>' +
      '<div class="cmp"><div class="rpto" id="rpto" hidden></div><div class="att" id="att" hidden></div><div class="row"><button type="button" class="sl" id="addslip" title="Attach the slip you have in your betslip">+ Slip</button><textarea id="txt" rows="1" maxlength="2000" placeholder="Message" aria-label="Message"></textarea><button type="button" class="go" id="send" aria-label="Send">➤</button></div><div class="hint" id="hint"></div></div>';
    $('#room .bk').addEventListener('click', function(){ close(); }); $('#room .mn').addEventListener('click', menu);
    var ta = $('#txt'); ta.addEventListener('input', function(){ ta.style.height = 'auto'; ta.style.height = Math.min(160, ta.scrollHeight) + 'px'; });
    ta.addEventListener('keydown', function(e){ if(e.key === 'Enter' && !e.shiftKey && !('ontouchstart' in window)){ e.preventDefault(); send(); } });
    $('#send').addEventListener('click', send); $('#addslip').addEventListener('click', attach);
    $('#feed').addEventListener('click', feedClick);
    head(); rows(); load(true); live(); C.rpc('msg_read', {p_room: id}).then(function(){ var y = roomOf(id); if(y){ y.unread = 0; rows(); badge(); } }); }
  function close(fromPop){ CUR = null; stop2(); root.classList.remove('inroom'); if(!fromPop && location.hash) history.pushState(null, '', '/messages/'); rows();
    var r = $('#room'); if(r) r.innerHTML = '<div class="blank"><b>Pick a chat</b><span>Or start one: DM someone, make a group for your league, or say hi in the Lounge.</span></div>'; }
  function stop2(){ if(CH){ try { C.removeChannel(CH); } catch(e){} CH = null; } clearInterval(POLL); POLL = null; }
  function head(){ var x = roomOf(CUR), t = $('#rtt'); if(!x || !t) return; var tt = title(x), ppl = (x.people || []).filter(function(p){ return p.st === 'active'; });
    t.innerHTML = '<b>' + esc(tt.t) + (tt.b || '') + '</b><small>' + (x.kind === 'lounge' ? 'Open to every member · 10-second slowmode' : x.kind === 'group' ? ppl.length + ' in the group' + (x.people.length > ppl.length ? ' · ' + (x.people.length - ppl.length) + ' invited' : '') : (others(x)[0] && others(x)[0].bot ? 'BetSweep’s AI picks account · not a person' : 'Direct message')) + '</small>';
    var b = $('#rbanner'); if(!b) return; var h = '';
    if(x.state === 'request'){ var o = others(x)[0] || {};
      h = '<div class="req"><b>' + (x.kind === 'group' ? 'You’ve been invited to ' + esc(x.name) : '@' + esc(o.h) + ' wants to message you') + '.</b> They can’t see if you’ve read this. Links stay off until you accept.' +
        '<div class="b"><button type="button" class="pri" data-acc="1">Accept</button><button type="button" class="sec" data-acc="0">Delete</button>' + (x.kind === 'dm' ? '<button type="button" class="sec" data-blk="' + esc(o.id) + '">Block</button>' : '') + '</div></div>'; }
    else if(x.kind === 'dm' && !SAFE[CUR] && others(x)[0] && !others(x)[0].bot){ h = '<div class="safe">🛡️ Keep it to ball. Never send money or account details to anyone here, and nobody from BetSweep will ask. Block or report from ⋯.</div>'; SAFE[CUR] = 1; }
    b.innerHTML = h;
    b.onclick = function(e){ var a = e.target.closest('[data-acc]'), k = e.target.closest('[data-blk]');
      if(a) C.rpc('msg_accept', {p_room: CUR, p_yes: a.getAttribute('data-acc') === '1'}).then(function(r){ if(r.error) return toast(err(r.error)); if(a.getAttribute('data-acc') === '1') inbox(function(){ head(); paint(); }); else { inbox(); close(); } });
      if(k) block(k.getAttribute('data-blk'), true); };
    var cmp = $('#room .cmp'); if(cmp) cmp.hidden = x.state === 'request'; }
  var COLS = 'id,room_id,user_id,body,slip,reply_to,status,created_at';
  function load(first){ var id = CUR, my = ++LSEQ, q = C.from('msg_messages').select(COLS).eq('room_id', id).order('id', {ascending: false}).limit(80);
    q.then(function(r){ if(id !== CUR || my < LSHOWN) return; LSHOWN = my; if(r.error){ $('#feed').innerHTML = '<div class="blank"><span>' + esc(err(r.error)) + '</span></div>'; return; }
      var got = (r.data || []).reverse(), had = MSGS.length ? MSGS[MSGS.length - 1].id : 0, changed = got.length !== MSGS.length || got.some(function(m, i){ var o = MSGS[i]; return !o || o.id !== m.id || o.status !== m.status; });
      MSGS = got; if(!changed && !first) return posts(function(d){ if(d) paint(); }); people(got, function(){ reacts(function(){ posts(function(){ paint(first || (got.length && got[got.length - 1].id !== had)); }); }); }); }); }
  function people(list, cb){ var need = []; list.forEach(function(m){ if(m.user_id && !PROF[m.user_id] && need.indexOf(m.user_id) < 0) need.push(m.user_id); });
    if(!need.length) return cb(); C.from('feed_profiles').select('user_id,handle,emoji,color,is_bot').in('user_id', need).then(function(r){ (r.data || []).forEach(function(p){ PROF[p.user_id] = {id: p.user_id, h: p.handle, e: p.emoji, c: p.color, bot: p.is_bot}; }); cb(); }); }
  function reacts(cb){ var ids = MSGS.map(function(m){ return m.id; }); if(!ids.length){ RX = {}; return cb(); }
    C.from('msg_reactions').select('message_id,user_id,emoji').in('message_id', ids).then(function(r){ RX = {}; (r.data || []).forEach(function(x){ (RX[x.message_id] = RX[x.message_id] || []).push(x); }); cb(); }); }
  function slipCard(s, mine){ if(!s || !Array.isArray(s.k)) return ''; var n = s.k.length;
    return '<div class="slip"><header><b>🎟️ ' + n + '-leg slip</b>' + (s.p ? '<span>' + esc(s.p) + '</span>' : '') + '</header><ol>' + s.k.slice(0, 25).map(function(k){ return '<li>' + esc(plain(k)) + '</li>'; }).join('') + '</ol>' +
      (s.post ? '<footer class="soc"><button type="button" data-up aria-pressed="' + !!MYV[s.post] + '" aria-label="Upvote on Social">▲ ' + ((SOC[s.post] || {}).score || 0) + '</button><button type="button" data-tail>' + (mine ? 'Load it again' : 'Tail it') + ((SOC[s.post] || {}).tails ? ' · ' + SOC[s.post].tails : '') + '</button><a href="/social/#p' + (+s.post) + '">On Social</a></footer></div>'
        : '<footer><button type="button" data-tail>' + (mine ? 'Load it again' : 'Tail it') + '</button><a href="/build/" data-open>Open in Builder</a></footer></div>'); }
  // owner 11/30 7:06 PM: "Slips posted in The Lounge should automatically get put into the Social page. You should be able to upvote and interact
  // straight from The Lounge and it carry over to Social page." A Lounge slip is posted to Social as the same feed post (feed_posts, built the
  // way the Builder's Post to Social builds it); the message carries its id (slip.post), and the card's upvote and tail write the post's own
  // feed_votes / feed_tails rows, so the counts are one set on both pages.
  var SOC = {}, MYV = {}, MYT = {}, IMP = null;
  function posts(cb){ var ids = []; MSGS.forEach(function(m){ var q = m.slip && +m.slip.post; if(q && ids.indexOf(q) < 0) ids.push(q); }); if(!ids.length) return cb(false);
    var before = JSON.stringify([SOC, MYV, MYT]);
    Promise.all([C.from('feed_posts').select('id,score,tails').in('id', ids), C.from('feed_votes').select('post_id').eq('user_id', ME.id).in('post_id', ids), C.from('feed_tails').select('post_id').eq('user_id', ME.id).in('post_id', ids)])
      .then(function(r){ SOC = {}; MYV = {}; MYT = {}; ((r[0] && r[0].data) || []).forEach(function(x){ SOC[x.id] = {score: x.score || 0, tails: x.tails || 0}; });
        ((r[1] && r[1].data) || []).forEach(function(x){ MYV[x.post_id] = 1; }); ((r[2] && r[2].data) || []).forEach(function(x){ MYT[x.post_id] = 1; });
        cb(JSON.stringify([SOC, MYV, MYT]) !== before); }, function(){ cb(false); }); }
  function importer(){ if(window.BSImport) return Promise.resolve(window.BSImport); if(IMP) return IMP;
    IMP = new Promise(function(ok, no){ var t = document.createElement('script'); t.src = '/import.js'; t.onload = function(){ if(window.BSImport) ok(window.BSImport); else { IMP = null; no(new Error('no reader')); } }; t.onerror = function(){ IMP = null; no(new Error('no reader')); }; document.head.appendChild(t); });
    return IMP; }
  function amOf(p){ var n = parseInt(String(p || '').replace(/[^0-9+-]/g, ''), 10); return isNaN(n) || Math.abs(n) < 100 ? null : n; }
  // -> {id} when the slip went up on Social, {why} when it could not (the message still goes to the Lounge)
  function toSocial(s, body){ return importer().then(function(I){ return I.data(); }).then(function(BS){
      if(+BS.week !== +s.w) return {why: 'it is from another week'};
      var G = {}, by = {}, now = Date.now(), used = {}, legs = [], miss = '';
      (BS.games || []).forEach(function(g){ if(g && g.gid) G[g.gid] = g; });
      (BS.legs || []).forEach(function(l){ if(!l || !l.g) return; var k = l.pl + '|' + l.m + '|' + Math.round(l.ln || 1); (by[k] = by[k] || []).push(l); });
      s.k.forEach(function(k){ if(miss) return; var c = (by[k] || []).filter(function(l){ return !used[k + '@' + l.g]; });
        if(!c.length){ miss = /\|Either TD\|/.test(k) ? 'either-player touchdowns are not posted to Social' : 'a leg is not on this week’s board'; return; }
        var l = c[0], ko = G[l.g] && +G[l.g].ko; if(ko && now >= ko){ miss = 'a leg’s game has already kicked off'; return; } used[k + '@' + l.g] = 1;
        legs.push({k: k, pl: l.pl, m: l.m, ms: l.ms, ln: l.ln, o: l.o, g: l.g, tm: l.tm, opp: l.opp, fd: l.fd && l.fd.m && l.fd.s ? {m: l.fd.m, s: l.fd.s} : null, gl: l.gl ? {k: l.gl.k, side: l.gl.side} : null, ko: ko || null}); });
      if(miss) return {why: miss}; var kos = legs.map(function(l){ return l.ko; }).filter(Boolean); if(!kos.length) return {why: 'kickoff times could not be read'};
      var dec = legs.reduce(function(a, l){ return l.o ? a * (l.o > 0 ? 1 + l.o / 100 : 1 + 100 / -l.o) : a; }, 1), odds = amOf(s.p);
      if(odds == null) odds = dec > 1 ? Math.round(dec >= 2 ? (dec - 1) * 100 : -100 / (dec - 1)) : null;
      var t = body && body.length <= 60 ? body : null;
      function ins(title){ return C.from('feed_posts').insert({handle: 'sweeper', title: title, week: +s.w, legs: legs, fd_odds: odds, first_ko: new Date(Math.min.apply(null, kos)).toISOString(), last_ko: new Date(Math.max.apply(null, kos)).toISOString()}).select('id'); }
      return ins(t).then(function(r){ return r.error && t ? ins(null) : r; }).then(function(r){
        if(r.error) return {why: /Posting limit/.test(r.error.message || '') ? 'you have hit the 10-a-day Social limit' : 'Social said no (' + (r.error.message || 'error') + ')'};
        var id = r.data && r.data[0] && r.data[0].id; return id ? {id: id} : {why: 'Social did not answer'}; }); })
    .catch(function(){ return {why: 'the board data did not load'}; }); }
  function paint(stick){ var f = $('#feed'); if(!f) return; var x = roomOf(CUR) || {}, ok = x.state === 'active', near = f.scrollHeight - f.scrollTop - f.clientHeight < 120, last = null, lastDay = '', byId = {};
    MSGS.forEach(function(m){ byId[m.id] = m; });
    if(!MSGS.length){ f.innerHTML = '<div class="blank"><b>' + (x.kind === 'lounge' ? 'The Lounge is quiet' : 'Say something') + '</b><span>' + (x.kind === 'lounge' ? 'Start the talk: drop a slip with + Slip and let the room tail it.' : 'Drop a slip with + Slip and they can tail it in one tap.') + '</span></div>'; return; }
    f.innerHTML = MSGS.map(function(m){ var p = PROF[m.user_id] || {h: 'member'}, d = dayOf(m.created_at), cont = last && last.user_id === m.user_id && d === lastDay && (new Date(m.created_at) - new Date(last.created_at)) < 5 * 60000 && !m.reply_to, out = '';
      if(d !== lastDay) out += '<div class="day">' + esc(d) + '</div>'; last = m; lastDay = d;
      var mine = m.user_id === ME.id, rp = m.reply_to && byId[m.reply_to], rx = RX[m.id] || [], cnt = {}; rx.forEach(function(r){ cnt[r.emoji] = (cnt[r.emoji] || 0) + 1; });
      var body = m.status === 'deleted' ? 'Message deleted' : m.status === 'hidden' ? 'Hidden after reports' : m.body ? linkify(m.body, ok && x.kind !== 'lounge' || (ok && p.bot)) : '';
      return out + '<div class="m' + (cont ? ' cont' : '') + (mine ? ' mine' : '') + (m.status === 'deleted' ? ' del' : m.status === 'hidden' ? ' hid' : '') + '" data-id="' + m.id + '">' + av(p, true) +
        '<div class="who"><b>' + esc(p.h) + '</b>' + ai(p) + '<time datetime="' + esc(m.created_at) + '">' + clock(m.created_at) + '</time></div>' +
        (rp ? '<div class="rp">↪ ' + esc((PROF[rp.user_id] || {}).h || '') + ': ' + esc(rp.body || (rp.slip ? 'a slip' : '')) + '</div>' : '') +
        (body ? '<div class="bd">' + body + '</div>' : '') + (m.status === 'ok' ? slipCard(m.slip, mine) : '') +
        (Object.keys(cnt).length ? '<div class="rx">' + Object.keys(cnt).map(function(e){ var me = rx.some(function(r){ return r.emoji === e && r.user_id === ME.id; }); return '<button type="button" data-rx="' + e + '" aria-pressed="' + me + '">' + e + ' ' + cnt[e] + '</button>'; }).join('') + '</div>' : '') +
        (m.status === 'ok' && ok ? '<div class="ops"><button type="button" data-op="react" aria-label="React">🙂</button><button type="button" data-op="reply" aria-label="Reply">↩</button><button type="button" data-op="more" aria-label="More">⋯</button></div>' : '') + '</div>'; }).join('');
    if(stick || near) f.scrollTop = f.scrollHeight; }
  function feedClick(e){ var t = e.target, m = t.closest('.m'), id = m && +m.getAttribute('data-id'), msg = MSGS.filter(function(x){ return x.id === id; })[0];
    if(t.closest('[data-rx]')) return C.rpc('msg_react', {p_msg: id, p_emoji: t.closest('[data-rx]').getAttribute('data-rx')}).then(function(){ reacts(function(){ paint(); }); });
    var up = t.closest('[data-up]'), sp = msg && msg.slip && +msg.slip.post;
    if(up && sp){ var on = !!MYV[sp], c0 = SOC[sp] = SOC[sp] || {score: 0, tails: 0}; up.disabled = true;
      (on ? C.from('feed_votes').delete().eq('post_id', sp).eq('user_id', ME.id) : C.from('feed_votes').insert({post_id: sp})).then(function(r){
        if(r.error){ up.disabled = false; return toast(/kicked|closed/i.test(r.error.message || '') ? 'Voting has closed on this slip' : err(r.error)); }
        if(on) delete MYV[sp]; else MYV[sp] = 1; c0.score = Math.max(0, (c0.score || 0) + (on ? -1 : 1)); paint(); posts(function(d){ if(d) paint(); }); }); return; }
    if(t.closest('[data-tail]') && sp && !MYT[sp] && msg.user_id !== ME.id){ MYT[sp] = 1; C.from('feed_tails').insert({post_id: sp}).then(function(){ posts(function(d){ if(d) paint(); }); }); }
    if(t.closest('[data-tail]') && msg && msg.slip){ var w = msg.slip.w || W; try { localStorage.setItem('bs_slipk_w' + w, JSON.stringify(msg.slip.k)); } catch(x){} if(window.bsDrawer && window.bsDrawer.open) window.bsDrawer.open(); else toast('In your slip'); return; }
    if(t.closest('[data-open]') && msg && msg.slip){ try { localStorage.setItem('bs_slipk_w' + (msg.slip.w || W), JSON.stringify(msg.slip.k)); } catch(x){} return; }
    var op = t.closest('[data-op]'); if(!op){ if(m && 'ontouchstart' in window && !t.closest('a,button')){ [].forEach.call(document.querySelectorAll('.m.sel'), function(z){ if(z !== m) z.classList.remove('sel'); }); m.classList.toggle('sel'); } return; }
    var o = op.getAttribute('data-op');
    if(o === 'reply'){ REPLY = msg; var r = $('#rpto'); r.hidden = false; r.innerHTML = '↪ Replying to <b>' + esc((PROF[msg.user_id] || {}).h) + '</b><button type="button" aria-label="Cancel reply">✕</button>'; r.querySelector('button').onclick = function(){ REPLY = null; r.hidden = true; }; $('#txt').focus(); }
    if(o === 'react'){ var d = dlg('<h3>React<button type="button" data-x aria-label="Close">✕</button></h3><div class="ems">' + CFG.reacts.map(function(e){ return '<button type="button" data-e="' + e + '">' + e + '</button>'; }).join('') + '</div>');
      d.querySelector('.ems').onclick = function(ev){ var b = ev.target.closest('[data-e]'); if(!b) return; d.remove(); C.rpc('msg_react', {p_msg: id, p_emoji: b.getAttribute('data-e')}).then(function(r){ if(r.error) toast(err(r.error)); reacts(function(){ paint(); }); }); }; }
    if(o === 'more'){ var x = roomOf(CUR) || {}, mine = msg.user_id === ME.id, mod = x.role === 'owner' || x.role === 'admin', p = PROF[msg.user_id] || {};
      var d2 = dlg('<h3>Message<button type="button" data-x aria-label="Close">✕</button></h3><ul class="menu">' + (msg.body ? '<li><button type="button" data-m="copy">Copy text</button></li>' : '') +
        (mine || mod ? '<li><button type="button" class="bad" data-m="del">Delete message</button></li>' : '') + (!mine ? '<li><button type="button" data-m="dm">Message @' + esc(p.h) + '</button></li><li><button type="button" class="bad" data-m="rep">Report message</button></li><li><button type="button" class="bad" data-m="blk">Block @' + esc(p.h) + '</button></li>' : '') + '</ul>');
      d2.querySelector('.menu').onclick = function(ev){ var b = ev.target.closest('[data-m]'); if(!b) return; var k = b.getAttribute('data-m'); d2.remove();
        if(k === 'copy'){ try { navigator.clipboard.writeText(msg.body); toast('Copied'); } catch(x){} }
        if(k === 'del') C.rpc('msg_delete', {p_msg: id}).then(function(r){ if(r.error) toast(err(r.error)); load(); });
        if(k === 'dm') dmTo(msg.user_id);
        if(k === 'blk') block(msg.user_id, true);
        if(k === 'rep') report(id); }; } }
  function report(id){ var d = dlg('<h3>Report<button type="button" data-x aria-label="Close">✕</button></h3><ul class="menu">' + ['Spam or scam', 'Selling picks or asking for money', 'Hate or harassment', 'Threats or violence', 'Under 21', 'Something else'].map(function(r){ return '<li><button type="button" data-r="' + esc(r) + '">' + esc(r) + '</button></li>'; }).join('') + '</ul><p class="note">The person isn’t told who reported them. Three reports hide a message until BetSweep reviews it. If someone may be in danger, call 911.</p>');
    d.querySelector('.menu').onclick = function(ev){ var b = ev.target.closest('[data-r]'); if(!b) return; d.remove(); C.rpc('msg_report', {p_msg: id, p_reason: b.getAttribute('data-r')}).then(function(r){ toast(r.error ? err(r.error) : 'Reported. Thanks.'); load(); }); }; }
  function block(uid, on){ C.rpc('msg_block', {p_user: uid, p_on: on}).then(function(r){ if(r.error) return toast(err(r.error)); toast(on ? 'Blocked. They can’t message you.' : 'Unblocked'); inbox(function(){ var x = roomOf(CUR); if(!x || x.state !== 'active' && x.state !== 'request') close(); else load(true); }); }); }
  function dmTo(uid){ C.rpc('msg_dm', {p_user: uid}).then(function(r){ if(r.error) return toast(err(r.error)); inbox(function(){ open(r.data); }); }); }
  function attach(){ var ks = slipKeys(W); if(!ks.length){ $('#hint').textContent = 'Your betslip is empty. Add legs on a board or in the Builder, then come back and tap + Slip.'; return; }
    ATT = {k: ks.slice(0, 25), w: W, p: slipPrice(ks)}; var a = $('#att'); a.hidden = false; a.innerHTML = slipCard(ATT, true).replace(/<footer>[\s\S]*<\/footer>/, '<footer><a href="#" data-unatt>Remove</a></footer>');
    a.querySelector('[data-unatt]').onclick = function(e){ e.preventDefault(); ATT = null; a.hidden = true; a.innerHTML = ''; }; $('#hint').textContent = ''; }
  function send(){ var ta = $('#txt'), b = ta.value.trim(); if(!b && !ATT) return; var btn = $('#send'); btn.disabled = true; $('#hint').textContent = '';
    var lg = (roomOf(CUR) || {}).kind === 'lounge' && ATT, room = CUR;
    (lg ? toSocial(ATT, b) : Promise.resolve(null)).then(function(so){
    var slip = ATT && so && so.id ? Object.assign({}, ATT, {post: so.id}) : ATT;
    C.rpc('msg_send', {p_room: room, p_body: b || null, p_slip: slip, p_reply: REPLY ? REPLY.id : null}).then(function(r){ btn.disabled = false;
      if(r.error){ if(so && so.id) C.from('feed_posts').delete().eq('id', so.id).eq('user_id', ME.id).then(function(){}, function(){}); $('#hint').textContent = err(r.error); return; }
      if(so && so.why) toast('Sent to the Lounge. Not on Social: ' + so.why + '.'); else if(so && so.id) toast('Sent - and posted to Social');
      ta.value = ''; ta.style.height = ''; ATT = null; REPLY = null; $('#att').hidden = true; $('#att').innerHTML = ''; $('#rpto').hidden = true; load(true); var y = roomOf(CUR); if(y){ y.last_at = new Date().toISOString(); y.last_body = b || '🎟️ shared a slip'; y.last_handle = (PROF[ME.id] || {}).h; rows(); } }); }); }
  function live(){ stop2(); var id = CUR;
    try { CH = C.channel('room-' + id).on('postgres_changes', {event: '*', schema: 'public', table: 'msg_messages', filter: 'room_id=eq.' + id}, function(){ if(CUR === id){ load(); C.rpc('msg_read', {p_room: id}); } })
      .on('postgres_changes', {event: '*', schema: 'public', table: 'msg_reactions'}, function(){ if(CUR === id) reacts(function(){ paint(); }); }).subscribe(); } catch(e){ CH = null; }
    POLL = setInterval(function(){ if(!document.hidden && CUR === id) load(); }, CH ? 15000 : 5000); }

  // ---- menus and sheets ----
  function menu(){ var x = roomOf(CUR); if(!x) return; var mod = x.role === 'owner' || x.role === 'admin', o = others(x)[0] || {};
    var items = '<li><button type="button" data-m="mute">' + (x.muted ? 'Unmute' : 'Mute') + ' this chat</button></li>';
    if(x.kind === 'group'){ items += '<li><button type="button" data-m="ppl">People (' + (x.people || []).length + ')</button></li>';
      if(mod) items += '<li><button type="button" data-m="add">Add people</button></li><li><button type="button" data-m="inv">Copy invite link</button></li><li><button type="button" data-m="edit">Rename or change emoji</button></li>';
      items += '<li><button type="button" class="bad" data-m="leave">Leave group</button></li>'; }
    if(x.kind === 'dm'){ items += '<li><button type="button" class="bad" data-m="blk">Block @' + esc(o.h) + '</button></li><li><button type="button" class="bad" data-m="leave">Close this DM</button></li>'; }
    if(x.kind === 'lounge') items += '<li><button type="button" data-m="rules">Lounge rules</button></li>';
    var d = dlg('<h3>' + esc(title(x).t) + '<button type="button" data-x aria-label="Close">✕</button></h3><ul class="menu">' + items + '</ul>');
    d.querySelector('.menu').onclick = function(ev){ var b = ev.target.closest('[data-m]'); if(!b) return; var k = b.getAttribute('data-m'); d.remove();
      if(k === 'mute') C.rpc('msg_mute', {p_room: CUR, p_on: !x.muted}).then(function(){ inbox(); });
      if(k === 'leave') C.rpc('msg_leave', {p_room: CUR}).then(function(r){ if(r.error) return toast(err(r.error)); inbox(); close(); });
      if(k === 'blk') block(o.id, true);
      if(k === 'inv'){ var u = location.origin + '/messages/?join=' + x.invite; if(navigator.share) navigator.share({title: 'Join ' + x.name + ' on BetSweep', url: u}).catch(function(){}); else { try { navigator.clipboard.writeText(u); } catch(e){} toast('Invite link copied'); } }
      if(k === 'ppl') peopleSheet(x);
      if(k === 'add') pick('Add people', 'Add', function(sel){ var go = function(i){ if(i >= sel.length){ inbox(); return toast('Invited'); } C.rpc('msg_add', {p_room: CUR, p_user: sel[i].id}).then(function(r){ if(r.error) toast(err(r.error)); go(i + 1); }); }; go(0); }, true);
      if(k === 'edit') groupForm(x);
      if(k === 'rules') dlg('<h3>Lounge rules<button type="button" data-x aria-label="Close">✕</button></h3><p class="note">21+. Talk ball and slips. No selling picks, no asking for money, no spam, no hate. One message every 10 seconds. Reports hide a message at three, and BetSweep can remove anything here. sweeper101 is BetSweep’s AI picks account, not a person, and it never asks anyone for money.</p>'); }; }
  function peopleSheet(x){ var own = x.role === 'owner', mod = own || x.role === 'admin';
    var d = dlg('<h3>People<button type="button" data-x aria-label="Close">✕</button></h3><ul class="ppl">' + (x.people || []).map(function(p){ return '<li>' + av(p, true) + '<span>@' + esc(p.h) + ai(p) + '<small>' + (p.role === 'owner' ? 'Owner' : p.role === 'admin' ? 'Admin' : 'Member') + (p.st === 'request' ? ' · invited' : '') + '</small></span>' +
      (p.id !== ME.id ? '<button type="button" data-dm="' + p.id + '">DM</button>' : '') + (own && p.id !== ME.id && p.st === 'active' ? '<button type="button" data-ad="' + p.id + '" data-on="' + (p.role !== 'admin') + '">' + (p.role === 'admin' ? 'Unadmin' : 'Admin') + '</button>' : '') +
      (mod && p.id !== ME.id && p.role !== 'owner' ? '<button type="button" data-kick="' + p.id + '">Remove</button>' : '') + '</li>'; }).join('') + '</ul>');
    d.querySelector('.ppl').onclick = function(ev){ var b = ev.target.closest('button'); if(!b) return; d.remove();
      if(b.hasAttribute('data-dm')) dmTo(b.getAttribute('data-dm'));
      if(b.hasAttribute('data-kick')) C.rpc('msg_kick', {p_room: x.room_id, p_user: b.getAttribute('data-kick')}).then(function(r){ toast(r.error ? err(r.error) : 'Removed'); inbox(); });
      if(b.hasAttribute('data-ad')) C.rpc('msg_role', {p_room: x.room_id, p_user: b.getAttribute('data-ad'), p_admin: b.getAttribute('data-on') === 'true'}).then(function(r){ toast(r.error ? err(r.error) : 'Done'); inbox(); }); }; }
  function pick(h, go, cb, multi){ var sel = [], T = null;
    var d = dlg('<h3>' + esc(h) + '<button type="button" data-x aria-label="Close">✕</button></h3><label for="pq">Username</label><input type="search" id="pq" placeholder="Start typing a username" autocomplete="off" autocapitalize="none" spellcheck="false"><div class="chips" id="pch"></div><ul class="ppl" id="pres"></ul>' +
      (multi ? '<div class="acts"><button type="button" class="pri" id="pgo" disabled>' + esc(go) + '</button></div>' : '') + '<p class="note">You can only find people who have turned on Messages. Usernames only, never emails.</p>');
    var q = d.querySelector('#pq'), res = d.querySelector('#pres'), ch = d.querySelector('#pch'), g = d.querySelector('#pgo');
    function chips(){ ch.innerHTML = sel.map(function(p, i){ return '<button type="button" data-i="' + i + '">@' + esc(p.h) + ' ✕</button>'; }).join(''); if(g) g.disabled = !sel.length; }
    ch.onclick = function(e){ var b = e.target.closest('[data-i]'); if(b){ sel.splice(+b.getAttribute('data-i'), 1); chips(); } };
    q.addEventListener('input', function(){ clearTimeout(T); var v = q.value.replace(/^@/, '').trim(); if(v.length < 2){ res.innerHTML = ''; return; }
      T = setTimeout(function(){ C.rpc('msg_people', {p_q: v}).then(function(r){ var ps = (r.data || []).map(function(p){ return {id: p.id, h: p.h, e: p.e, c: p.c, bot: p.bot, f: p.follows_me}; });
        res.innerHTML = ps.length ? ps.map(function(p, i){ return '<li>' + av(p, true) + '<span>@' + esc(p.h) + ai(p) + (p.f ? '<small>Follows you</small>' : '') + '</span><button type="button" data-p="' + i + '">' + (multi ? 'Add' : 'Message') + '</button></li>'; }).join('') : '<li><span>No one by that name has Messages on.</span></li>';
        res.onclick = function(e){ var b = e.target.closest('[data-p]'); if(!b) return; var p = ps[+b.getAttribute('data-p')]; if(!multi){ d.remove(); return cb([p]); } if(!sel.some(function(s){ return s.id === p.id; }) && sel.length < 24){ sel.push(p); chips(); } }; }); }, 220); });
    if(g) g.onclick = function(){ d.remove(); cb(sel); }; return d; }
  function newDM(){ pick('New message', 'Message', function(sel){ dmTo(sel[0].id); }); }
  function newGroup(){ groupForm(null); }
  function groupForm(x){ var em = x ? x.emoji : CFG.emoji[0], sel = [];
    var d = dlg('<h3>' + (x ? 'Edit group' : 'New group') + '<button type="button" data-x aria-label="Close">✕</button></h3><label for="gn">Name</label><input type="text" id="gn" maxlength="40" placeholder="Sunday Sweat Crew" value="' + esc(x ? x.name : '') + '">' +
      '<label>Emoji</label><div class="ems">' + CFG.emoji.map(function(e){ return '<button type="button" data-e="' + e + '" aria-pressed="' + (e === em) + '">' + e + '</button>'; }).join('') + '</div>' +
      (x ? '<label class="chk" style="text-transform:none;letter-spacing:0;font-size:14px;color:var(--ink);margin-top:14px"><input type="checkbox" id="gnew"> Make a new invite link (the old one stops working)</label>' : '<label>People</label><button type="button" class="sec" id="gadd">+ Add people</button><div class="chips" id="gch"></div>') +
      '<div class="acts"><button type="button" class="pri" id="ggo">' + (x ? 'Save' : 'Create group') + '</button></div><p class="err" id="ge"></p>' + (x ? '' : '<p class="note">Groups hold 25. People you add get an invite to accept, nobody is pulled in. You can also share an invite link once the group is made.</p>'));
    d.querySelector('.ems').onclick = function(e){ var b = e.target.closest('[data-e]'); if(!b) return; em = b.getAttribute('data-e'); [].forEach.call(this.querySelectorAll('[data-e]'), function(z){ z.setAttribute('aria-pressed', z === b); }); };
    var ga = d.querySelector('#gadd'); if(ga) ga.onclick = function(){ d.style.display = 'none'; pick('Add people', 'Done', function(s){ s.forEach(function(p){ if(!sel.some(function(q){ return q.id === p.id; })) sel.push(p); }); d.style.display = ''; d.querySelector('#gch').innerHTML = sel.map(function(p){ return '<button type="button">@' + esc(p.h) + '</button>'; }).join(''); }, true).addEventListener('click', function(e){ if(e.target === this || e.target.closest('[data-x]')) d.style.display = ''; }); };
    d.querySelector('#ggo').onclick = function(){ var n = d.querySelector('#gn').value.trim(), b = this; if(!n){ d.querySelector('#ge').textContent = 'Give the group a name.'; return; } b.disabled = true;
      var p = x ? C.rpc('msg_room_set', {p_room: x.room_id, p_name: n, p_emoji: em, p_new_invite: !!(d.querySelector('#gnew') || {}).checked}) : C.rpc('msg_group', {p_name: n, p_emoji: em, p_users: sel.map(function(s){ return s.id; })});
      p.then(function(r){ b.disabled = false; if(r.error){ d.querySelector('#ge').textContent = err(r.error); return; } d.remove(); inbox(function(){ if(!x) open(r.data); else head(); }); }); }; }
  function settings(){ C.from('msg_prefs').select('dms').eq('user_id', ME.id).then(function(r){ var cur = (r.data && r.data[0] && r.data[0].dms) || 'everyone';
    C.from('msg_blocks').select('blocked').eq('user_id', ME.id).then(function(b){ var bl = (b.data || []).map(function(x){ return x.blocked; });
      people(bl.map(function(id){ return {user_id: id}; }), function(){
        var d = dlg('<h3>Message settings<button type="button" data-x aria-label="Close">✕</button></h3><label>Who can DM you</label><div class="radio">' +
          [['everyone', 'Anyone 21+ on BetSweep', 'Messages from people you don’t follow go to Requests first'], ['following', 'Only people you follow', ''], ['nobody', 'Nobody new', 'Chats you already have stay open']].map(function(o){ return '<label><input type="radio" name="dms" value="' + o[0] + '"' + (o[0] === cur ? ' checked' : '') + '><span>' + o[1] + (o[2] ? '<br><small style="color:var(--mute)">' + o[2] + '</small>' : '') + '</span></label>'; }).join('') + '</div>' +
          '<label>Blocked</label><ul class="ppl">' + (bl.length ? bl.map(function(id){ var p = PROF[id] || {h: 'member'}; return '<li>' + av(p, true) + '<span>@' + esc(p.h) + '</span><button type="button" data-ub="' + id + '">Unblock</button></li>'; }).join('') : '<li><span style="font-weight:400;color:var(--mute)">Nobody blocked.</span></li>') + '</ul>' +
          '<p class="note">Your messages are stored with your account and readable by the people in each chat. BetSweep reads reported messages to act on them. Deleting your account deletes your messages. See the <a href="/privacy/">Privacy Policy</a>.</p>');
        d.querySelector('.radio').onchange = function(e){ C.rpc('msg_prefs_set', {p_dms: e.target.value}).then(function(x){ if(x.error) toast(err(x.error)); }); };
        d.querySelector('.ppl').onclick = function(e){ var u = e.target.closest('[data-ub]'); if(u){ d.remove(); block(u.getAttribute('data-ub'), false); } }; }); }); }); }
  boot();
})();
</script>"""
