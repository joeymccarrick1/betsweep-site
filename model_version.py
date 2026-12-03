"""model_version.py - a log of when the model's numbers changed (roadmap: "error by position / team with a model-version log").

A "version" is a fingerprint of everything a session or the owner can change that moves a projection or a shown %:
  the sheet's 'AUTO - Settings' tab (in/settings.json), by section   - "Projection Week" left out
  the calibration constants in calib.py (the UPPER-CASE names)       - by name
Each build compares today's fingerprint with the last one recorded. When it differs, a new entry is added with the date, the week
and WHAT changed - the names of the sheet sections and of the constants, never a value. The sheet's numbers are not public, so the
file keeps only short digests: a section's digest covers all of its values together (sections with fewer than four values are
pooled into "Other settings", so no digest can be guessed back into a number).

The log has to outlive a build, and the build keeps nothing of its own: it is read from the published site
(<clone>/data/model-versions.json) and written to out/model_versions.json, which build_site.py publishes at the same address.
No earlier file -> the first entry, "first recorded" (changes before it are in the development log, not here).

A session can put plain words on a version: model_notes.json in this folder, {"<id>": "what changed, in a sentence"}.

  python3 model_version.py [clone dir]      prints one line; exit 0 always (a failure leaves the published log as it was)
"""
import datetime, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "in"); OUT = os.path.join(HERE, "out")
SKIP = {"projection week"}; POOL = "Other settings"; MIN_VALUES = 4

def _dg(x): return hashlib.sha1(json.dumps(x, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()[:10]

def sheet_sections(rows):
    """{section name: {setting: value}} - a section starts at one of the tab's own headings (a name in capitals)"""
    S = {}; cur = "General"
    for r in rows[1:]:
        r = list(r) + ["", ""]; name = str(r[0]).strip(); val = str(r[1]).strip()
        if not name: continue
        head = re.sub(r"\s*[\(:].*$", "", name).strip()      # the tab's headings are in capitals; their bracketed fine print is not part of the name
        if len(head) >= 10 and head == head.upper() and re.search(r"[A-Z]{3}", head):
            cur = head[:60]
            if val: S.setdefault(cur, {})["(heading)"] = val
            continue
        if val == "" or name.lower() in SKIP: continue      # a note under a heading, or the week itself
        S.setdefault(cur, {})[name] = val
    return S

def fingerprint():
    parts = {}
    try:
        S = sheet_sections(json.load(open(os.path.join(IN, "settings.json")))["values"]); pool = {}
        for sec, kv in S.items():
            if len(kv) < MIN_VALUES: pool.update({f"{sec} / {k}": v for k, v in kv.items()})
            else: parts["sheet: " + sec] = _dg(kv)
        if pool: parts["sheet: " + POOL] = _dg(pool)
    except Exception as e: print("model version: no settings tab -", type(e).__name__)
    try:
        sys.path.insert(0, HERE); import calib
        for k in sorted(vars(calib)):
            v = getattr(calib, k)
            if k.isupper() and not k.startswith("_") and isinstance(v, (int, float, str, tuple, list, dict)): parts["calib: " + k] = _dg(v)
    except Exception as e: print("model version: calib.py not read -", type(e).__name__)
    return parts

def main():
    clone = sys.argv[1] if len(sys.argv) > 1 else ""
    parts = fingerprint()
    if not parts: print("model version: skipped - nothing to fingerprint"); return
    vid = _dg(parts)[:7]
    log = None
    for f in ([os.path.join(clone, "data", "model-versions.json")] if clone else []) + [os.path.join(OUT, "model_versions.json")]:
        try:
            log = json.load(open(f))
            if isinstance(log.get("versions"), list) and log["versions"]: break
            log = None
        except Exception: log = None
    now = datetime.datetime.now(__import__("zoneinfo").ZoneInfo("America/Chicago")); today = now.strftime("%Y-%m-%d")
    try: week = int(float(next(r[1] for r in json.load(open(os.path.join(IN, "settings.json")))["values"] if r and str(r[0]).strip().lower() == "projection week")))
    except Exception: week = None
    try: notes = json.load(open(os.path.join(HERE, "model_notes.json")))
    except Exception: notes = {}
    if not log:
        log = {"v": 1, "versions": [{"id": vid, "seen": today, "week": week, "first": True, "changed": []}], "parts": parts}; what = "first recorded"
    elif log["versions"][-1]["id"] != vid:
        old = log.get("parts") or {}
        ch = sorted([k for k in parts if k in old and old[k] != parts[k]] + [k + " (new)" for k in parts if k not in old] + [k + " (removed)" for k in old if k not in parts])
        log["versions"].append({"id": vid, "seen": today, "week": week, "changed": ch}); log["parts"] = parts; what = f"new version: {len(ch)} part(s) changed - " + "; ".join(ch)[:200]
    else: what = "unchanged"
    for v in log["versions"]:
        if notes.get(v["id"]): v["note"] = str(notes[v["id"]])[:400]
    log["versions"] = log["versions"][-60:]; log["checked"] = now.strftime("%Y-%m-%d %H:%M")
    os.makedirs(OUT, exist_ok=True); json.dump(log, open(os.path.join(OUT, "model_versions.json"), "w"), separators=(",", ":"))
    print(f"model version {vid} ({what}); {len(log['versions'])} on the log, {len(parts)} parts")

if __name__ == "__main__":
    try: main()
    except Exception as e: print(f"model version: skipped - {type(e).__name__}: {str(e)[:160]}")
