"""reprice.fresh_base: a publish run that waited behind another starts from main as it is NOW.

  python3 tests/fresh_base.py

12/2: run 46966040221 was asked for while another run was publishing. actions/checkout gave it the commit main had when it was asked
for; it built, passed the crawl and the gate, and then could not put its commit on top of the other run's (the same sport folders):
nothing went out. Made with real git in a temporary folder: an origin, the job's checkout of it, and a second publish that lands
while the first waits.
"""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import reprice as R

OK = BAD = 0
def check(name, cond, detail=""):
    global OK, BAD
    if cond: OK += 1
    else: BAD += 1; print(f"FAIL  {name}  {detail}")

def git(d, *a):
    r = subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(f"git {' '.join(a)}: {r.stderr[:200]}")
    return r.stdout.strip()

with tempfile.TemporaryDirectory() as T:
    origin, job, other = (os.path.join(T, x) for x in ("origin.git", "job", "other"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", origin], check=True)
    subprocess.run(["git", "clone", "-q", origin, other], check=True, capture_output=True)
    os.makedirs(os.path.join(other, "nba")); open(os.path.join(other, "nba", "sig.json"), "w").write('{"sig":"A"}'); open(os.path.join(other, "index.html"), "w").write("home A")
    git(other, "checkout", "-q", "-b", "main"); git(other, "add", "-A"); git(other, "commit", "-qm", "A"); git(other, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + origin, job], check=True, capture_output=True)       # the job's checkout: shallow, at the commit it was asked for
    a = git(job, "rev-parse", "HEAD")
    ON = {"GITHUB_ACTIONS": "true"}
    check("main has not moved: the clone is left where it is", "as it stands" in R.fresh_base(job, ON) and git(job, "rev-parse", "HEAD") == a)
    open(os.path.join(other, "nba", "sig.json"), "w").write('{"sig":"B"}'); git(other, "commit", "-qam", "B: the run in front published"); git(other, "push", "-q", "origin", "main")
    b = git(other, "rev-parse", "HEAD")
    check("off the job's runner nothing is touched (a session's clone can hold work)", "not on the job's runner" in R.fresh_base(job, {}) and git(job, "rev-parse", "HEAD") == a)
    open(os.path.join(job, "scratch.txt"), "w").write("x")
    check("a checkout with changes in it is left alone", "has changes" in R.fresh_base(job, ON) and git(job, "rev-parse", "HEAD") == a and os.path.exists(os.path.join(job, "scratch.txt")))
    os.remove(os.path.join(job, "scratch.txt"))
    said = R.fresh_base(job, ON)
    check("main moved while the run waited: the clean checkout is brought up to it, and says so", git(job, "rev-parse", "HEAD") == b and a[:9] in said and b[:9] in said and open(os.path.join(job, "nba", "sig.json")).read() == '{"sig":"B"}', said)
    check("still on its branch, so the publish step's commit and push work as before", git(job, "rev-parse", "--abbrev-ref", "HEAD") == "main")
    # what failed on 12/2 now goes through: this run writes the same file and rebases cleanly
    open(os.path.join(job, "nba", "sig.json"), "w").write('{"sig":"C"}'); git(job, "commit", "-qam", "C: this run's publish")
    try: git(job, "pull", "--rebase", "-q", "origin", "main"); git(job, "push", "-q", "origin", "HEAD:main"); pushed = True
    except RuntimeError as e: pushed = False; print(e)
    check("and its own publish of the same file lands on top", pushed and git(other, "ls-remote", "origin", "main").split()[0] == git(job, "rev-parse", "HEAD"))
    # without the step the same publish collides (the failure of 12/2, kept here so the reason for the step stays visible)
    stale = os.path.join(T, "stale"); subprocess.run(["git", "clone", "-q", "file://" + origin, stale], check=True, capture_output=True); git(stale, "reset", "-q", "--hard", a)
    open(os.path.join(stale, "nba", "sig.json"), "w").write('{"sig":"D"}'); git(stale, "commit", "-qam", "D: built on the old commit")
    r = subprocess.run(["git", "-C", stale, "-c", "user.name=t", "-c", "user.email=t@example.com", "pull", "--rebase", "-q", "origin", "main"], capture_output=True, text=True)
    check("built on the commit it was asked for, the same publish cannot be applied", r.returncode != 0 and "CONFLICT" in (r.stdout + r.stderr))
    check("an origin that cannot be reached leaves the clone as it is", "could not be fetched" in R.fresh_base(job, dict(ON)) if not git(job, "remote", "set-url", "origin", os.path.join(T, "gone.git")) else False)
    check("a folder that is not a checkout is left alone", "not a checkout" in R.fresh_base(T, ON) or "used as it is" in R.fresh_base(T, ON))

print(f"fresh base: {OK} checks passed, {BAD} failed")
sys.exit(1 if BAD else 0)
