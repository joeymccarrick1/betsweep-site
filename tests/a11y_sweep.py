#!/usr/bin/env python3
"""a11y_sweep.py [regex] - an accessibility pass over the built site on a phone-sized screen (roadmap item 11, 12/1).

For every page (or those matching the regex) it counts, by a short signature of the element so one template fault shows once:
  name     a link or button a screen reader would announce with no name (no text, aria-label, title, or labelled image inside)
  label    a text box, select or checkbox with no label (no <label>, aria-label, aria-labelledby, title or placeholder)
  alt      an image with no alt attribute at all (alt="" is a decision; a missing one is not)
  dupid    an id used twice on one page (labels and skip links break on these)
  tap      a link or button smaller than 24 x 24 CSS px that is not inside a sentence (WCAG 2.2 target size, the floor)
  small    visible text under 11px
  loading  visible text that still says "Loading" after the page has had its 1.8 seconds with every outside request refused -
           a page that hangs on its spinner when the network is down
Nothing here blocks a publish: it prints the list, worst first, and writes /tmp/a11y_sweep.json.
  SITE=<built site> BASE=http://127.0.0.1:8802 python3 tests/a11y_sweep.py ['^/(boards|build)/$']"""
import asyncio, collections, glob, json, os, re, sys
from playwright.async_api import async_playwright
ROOT = os.environ.get("SITE", "/home/claude/betsweep-site"); BASE = os.environ.get("BASE", "http://127.0.0.1:8801")
pages = []
for f in sorted(glob.glob(ROOT + "/**/index.html", recursive=True)):
    rel = os.path.relpath(os.path.dirname(f), ROOT); pages.append("/" if rel == "." else "/" + rel + "/")
only = sys.argv[1] if len(sys.argv) > 1 else None
if only: pages = [p for p in pages if re.search(only, p)]
JS = r"""() => {
  const vis = e => { const r = e.getClientRects(); if (!r.length) return false; const cs = getComputedStyle(e); return cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.01; };
  const sig = e => { let s = e.tagName.toLowerCase(); if (e.id) s += '#' + e.id.replace(/\d+/g, 'N').slice(0, 24); const c = String(e.className && e.className.baseVal != null ? e.className.baseVal : e.className || '').trim().split(/\s+/).filter(Boolean).slice(0, 3).join('.'); if (c) s += '.' + c;
    const p = e.parentElement; if (p && p !== document.body) { let q = p.tagName.toLowerCase(); const pc = String(p.className && p.className.baseVal != null ? p.className.baseVal : p.className || '').trim().split(/\s+/).filter(Boolean)[0]; if (p.id) q += '#' + p.id.replace(/\d+/g, 'N').slice(0, 20); else if (pc) q += '.' + pc; s = q + ' > ' + s; } return s; };
  const out = {name: {}, label: {}, alt: {}, dupid: {}, tap: {}, small: {}, loading: {}};
  const add = (k, e, eg) => { const s = sig(e); const o = out[k][s] = out[k][s] || {n: 0, eg: (eg || '').slice(0, 60)}; o.n++; };
  const named = e => { if ((e.getAttribute('aria-label') || '').trim() || (e.getAttribute('title') || '').trim()) return true; const lb = e.getAttribute('aria-labelledby'); if (lb && lb.split(/\s+/).some(i => { const t = document.getElementById(i); return t && t.textContent.trim(); })) return true;
    if ((e.textContent || '').trim()) return true; return Array.from(e.querySelectorAll('img[alt], svg[aria-label], [aria-label], svg title')).some(i => (i.getAttribute('alt') || i.getAttribute('aria-label') || i.textContent || '').trim()); };
  document.querySelectorAll('a[href], button, [role=button], summary').forEach(e => { if (!vis(e) || e.getAttribute('aria-hidden') === 'true' || e.closest('[aria-hidden=true]')) return;
    if (!named(e)) add('name', e, e.outerHTML.replace(/\s+/g, ' '));
    const r = e.getBoundingClientRect(); if (r.width > 0 && r.height > 0 && (r.width < 24 || r.height < 24)) { const cs = getComputedStyle(e); const inline = cs.display === 'inline' && e.parentElement && /^(P|LI|SPAN|SMALL|TD|DD|FIGCAPTION|LABEL|B|I|EM|STRONG|H\d|DIV)$/.test(e.parentElement.tagName) && (e.parentElement.textContent || '').trim().length > (e.textContent || '').trim().length + 8;
      if (!inline) add('tap', e, Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + (e.textContent || e.getAttribute('aria-label') || '').trim()); } });
  document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea').forEach(e => { if (!vis(e)) return;
    const ok = (e.getAttribute('aria-label') || '').trim() || e.getAttribute('aria-labelledby') || (e.getAttribute('title') || '').trim() || (e.getAttribute('placeholder') || '').trim() || e.closest('label') || (e.id && document.querySelector('label[for="' + CSS.escape(e.id) + '"]'));
    if (!ok) add('label', e, e.outerHTML.replace(/\s+/g, ' ')); });
  document.querySelectorAll('img:not([alt])').forEach(e => { if (vis(e)) add('alt', e, e.getAttribute('src') || ''); });
  const ids = {}; document.querySelectorAll('[id]').forEach(e => { if (e.id) (ids[e.id] = ids[e.id] || []).push(e); });
  Object.keys(ids).forEach(i => { if (ids[i].length > 1) { const o = out.dupid['#' + i.replace(/\d+/g, 'N')] = out.dupid['#' + i.replace(/\d+/g, 'N')] || {n: 0, eg: i}; o.n++; } });
  document.querySelectorAll('body *').forEach(e => { if (!e.childNodes.length) return; let own = ''; e.childNodes.forEach(n => { if (n.nodeType === 3) own += n.textContent; }); own = own.trim(); if (own.length < 2 || !vis(e)) return;
    const fs = parseFloat(getComputedStyle(e).fontSize); if (fs > 0 && fs < 11) add('small', e, fs.toFixed(1) + 'px ' + own);
    if (/^loading\b|\bloading(\.\.\.|…)$/i.test(own)) add('loading', e, own); });
  return out; }"""
async def one(ctx, path, out, sem):
    async with sem:
        pg = await ctx.new_page()
        await pg.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
        try:
            await pg.goto(BASE + path, wait_until="domcontentloaded", timeout=30000); await pg.wait_for_timeout(1800); out[path] = await pg.evaluate(JS)
        except Exception as e: out[path] = {"error": str(e)[:160]}
        await pg.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block", is_mobile=True, has_touch=True)
        out = {}; sem = asyncio.Semaphore(int(os.environ.get("CRAWL_PAGES") or 10))
        await asyncio.gather(*[one(ctx, pth, out, sem) for pth in pages]); await b.close()
    json.dump(out, open("/tmp/a11y_sweep.json", "w"))
    for kind in ("name", "label", "alt", "dupid", "loading", "tap", "small"):
        agg = collections.defaultdict(lambda: {"n": 0, "pages": [], "eg": ""})
        for path, r in out.items():
            for s, o in (r.get(kind) or {}).items():
                a = agg[s]; a["n"] += o["n"]; a["pages"].append(path); a["eg"] = a["eg"] or o["eg"]
        rows = sorted(agg.items(), key=lambda kv: -len(kv[1]["pages"]))
        print(f"== {kind}: {len(rows)} kinds of element on {len({p for _, a in rows for p in a['pages']})} pages")
        for s, a in rows[:int(os.environ.get('TOP') or 12)]: print(f"   {len(a['pages']):4d} pages {a['n']:6d}x  {s[:70]}  | {a['eg'][:70]!r}  e.g. {a['pages'][0]}")
    errs = [p for p, r in out.items() if r.get("error")]
    print(f"a11y_sweep: {len(out)} pages" + (f", {len(errs)} could not be opened {errs[:3]}" if errs else ""))
asyncio.run(main())
