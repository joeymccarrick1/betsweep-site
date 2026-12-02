"""The publish gate's own rules, pinned (12/2): what holds a publish and what does not. No browser: it hands gate.py made-up crawl
results and reads its verdict.   python3 tests/gate_rules.py"""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
def gate(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(rows, f); f.close()
    r = subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), f.name], capture_output=True, text=True); os.unlink(f.name); return r.returncode, r.stdout
page = lambda path, **k: dict({"path": path, "errors": [], "bad": [], "imgs": [], "flags": [], "els": 2000}, **k)
c, o = gate([page("/"), page("/boards/", els=28523)]); check(c == 0 and "ok to publish" in o, "a clean crawl with the boards at their real size is let through")
c, o = gate([]); check(c == 1 and "HOLD" in o, "a crawl that read no pages holds the publish")
for lab, row in (("a script error", page("/build/", errors=["TypeError: x is null"])), ("a missing local file", page("/live/", bad=["/data/x.json"])), ("a broken picture", page("/", imgs=["/logo.png"])), ("an empty value in the text", page("/best/", flags=["undefined"]))):
    c, o = gate([page("/"), row]); check(c == 1 and row["path"] in o, f"{lab} holds the publish and names the page")
c, o = gate([page("/"), page("/epl/", els=83841)]); check(c == 1 and "HEAVY PAGE /epl/" in o, "a real page over 40,000 elements holds the publish (the Premier League board of 12/1)")
c, o = gate([page("/"), page("/lab/merged/", els=57836)]); check(c == 0 and "NOTE heavy concept page /lab/merged/ 57836" in o and "ok to publish" in o, "a heavy concept page under /lab/ is said out loud and does not hold the real site")
c, o = gate([page("/"), page("/lab/merged/", els=57836, errors=["ReferenceError"])]); check(c == 1, "a concept page with a script error still holds: only the size rule has the exception")
c, o = gate([page("/"), page("/labs/", els=57836)]); check(c == 1, "a page that merely starts with the same letters is not a concept page")
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
