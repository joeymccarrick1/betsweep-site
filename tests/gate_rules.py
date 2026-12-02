"""The publish gate's own rules, pinned (12/2): what holds a publish and what does not, and what happens to a concept page with a
problem. No browser: it hands gate.py made-up crawl results (and, for the concept rule, a made-up site clone) and reads its verdict.
   python3 tests/gate_rules.py"""
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ok = [0, 0]
def check(c, w): ok[0 if c else 1] += 1; print(("PASS " if c else "FAIL ") + w)
def gate(rows, cwd=None, env=None):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(rows, f); f.close()
    r = subprocess.run([sys.executable, os.path.join(HERE, "gate.py"), f.name], capture_output=True, text=True, cwd=cwd or tempfile.gettempdir(), env=dict(os.environ, **(env or {}))); os.unlink(f.name); return r.returncode, r.stdout
page = lambda path, **k: dict({"path": path, "errors": [], "bad": [], "imgs": [], "flags": [], "els": 2000}, **k)
c, o = gate([page("/"), page("/boards/", els=28523)]); check(c == 0 and "ok to publish" in o, "a clean crawl with the boards at their real size is let through")
c, o = gate([]); check(c == 1 and "HOLD" in o, "a crawl that read no pages holds the publish")
for lab, row in (("a script error", page("/build/", errors=["TypeError: x is null"])), ("a missing local file", page("/live/", bad=["/data/x.json"])), ("a broken picture", page("/", imgs=["/logo.png"])), ("an empty value in the text", page("/best/", flags=["undefined"]))):
    c, o = gate([page("/"), row]); check(c == 1 and row["path"] in o, f"{lab} holds the publish and names the page")
c, o = gate([page("/"), page("/epl/", els=83841)]); check(c == 1 and "HEAVY PAGE /epl/" in o, "a real page over 40,000 elements holds the publish (the Premier League board of 12/1)")
c, o = gate([page("/"), page("/lab/merged/", els=57836)]); check(c == 0 and "NOTE concept page, not held: HEAVY PAGE /lab/merged/ 57836" in o and "ok to publish" in o, "a heavy concept page under /lab/ is said out loud and does not hold the real site")
c, o = gate([page("/"), page("/lab/merged/KC-LA/", errors=["ReferenceError: x"])]); check(c == 0 and "NOTE concept page, not held: JS ERROR /lab/merged/KC-LA/" in o and "ok to publish" in o, "nor does a concept page with a script error: no rule holds the real site for a page under /lab/")
c, o = gate([page("/build/", errors=["TypeError"]), page("/lab/merged/", errors=["ReferenceError"])]); check(c == 1 and "JS ERROR /build/" in o and "1 problems" in o, "a real page's problem beside a concept page's still holds, and only the real one is counted")
c, o = gate([page("/"), page("/labs/", els=57836)]); check(c == 1, "a page that merely starts with the same letters is not a concept page")

# the concept rule's other half: a concept page with a problem is not published either - the folder goes back to the last publish
def clone():
    d = tempfile.mkdtemp(prefix="gate_clone_"); g = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.invalid"] + list(a), capture_output=True, text=True)
    os.makedirs(os.path.join(d, "lab", "merged")); os.makedirs(os.path.join(d, "data")); os.makedirs(os.path.join(d, "build"))
    for rel, txt in (("CNAME", "example.invalid\n"), ("sitemap.xml", "<urlset/>\n"), ("lab/merged/index.html", "published desk\n"), ("build/index.html", "published builder\n"), ("data/build-status.json", json.dumps({"v": 1, "week": 13}))):
        open(os.path.join(d, rel), "w").write(txt)
    g("init", "-q"); g("add", "-A"); g("commit", "-qm", "published")
    # then a build is copied in: the desk is new, has a new file beside it, and the builder changed too
    open(os.path.join(d, "lab", "merged", "index.html"), "w").write("this build's desk\n"); os.makedirs(os.path.join(d, "lab", "merged", "KC-LA")); open(os.path.join(d, "lab", "merged", "KC-LA", "index.html"), "w").write("new page\n")
    open(os.path.join(d, "build", "index.html"), "w").write("this build's builder\n")
    return d
rd = lambda d, rel: open(os.path.join(d, rel)).read() if os.path.exists(os.path.join(d, rel)) else None
d = clone(); c, o = gate([page("/"), page("/build/"), page("/lab/merged/KC-LA/", errors=["TypeError: boom"])], cwd=d)
S = json.loads(rd(d, "data/build-status.json"))
check(c == 0 and rd(d, "lab/merged/index.html") == "published desk\n" and rd(d, "lab/merged/KC-LA/index.html") is None and "put back as last published" in o, "in the site clone, a concept page with a problem: /lab/ goes back to the last publish (changed files restored, new ones removed) and the publish goes on")
check(rd(d, "build/index.html") == "this build's builder\n", "nothing outside /lab/ is touched: the real pages of this build still go out")
check(S.get("held") == [{"page": "Game Desk KC-LA", "why": "script error"}] and S.get("week") == 13, f"the build's record says which concept page was kept back and why, in names only ({S.get('held')})")
shutil.rmtree(d, ignore_errors=True)
d = clone(); c, o = gate([page("/"), page("/lab/merged/"), page("/lab/merged/KC-LA/")], cwd=d)
check(c == 0 and rd(d, "lab/merged/index.html") == "this build's desk\n" and rd(d, "lab/merged/KC-LA/index.html") == "new page\n" and "held" not in json.loads(rd(d, "data/build-status.json")), "a clean concept page goes out with the build, and the record says nothing was kept back")
shutil.rmtree(d, ignore_errors=True)
d = clone(); c, o = gate([page("/"), page("/lab/merged/", errors=["x"])], cwd=d, env={"GATE_RESTORE": "0"})
check(c == 0 and rd(d, "lab/merged/index.html") == "this build's desk\n" and "left as built" in o, "GATE_RESTORE=0 leaves the folder as built (for a look at a failing page)")
shutil.rmtree(d, ignore_errors=True)
d = tempfile.mkdtemp(prefix="gate_plain_"); os.makedirs(os.path.join(d, "lab", "merged")); open(os.path.join(d, "lab", "merged", "index.html"), "w").write("a local build\n")
c, o = gate([page("/"), page("/lab/merged/", errors=["x"])], cwd=d)
check(c == 0 and rd(d, "lab/merged/index.html") == "a local build\n" and "not the site clone" in o, "anywhere that is not the site clone, nothing on disk is touched")
shutil.rmtree(d, ignore_errors=True)
print(f"\n{ok[0]} passed, {ok[1]} failed"); sys.exit(1 if ok[1] else 0)
