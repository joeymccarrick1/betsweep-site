"""bsdata.py - the Parlay Builder's data as a test should read it: the page's data file with the second file put back in.

Since 12/2 the page's file leaves out each flag's sentence and the defense tables; the script fetches them after its first draw from
the file window.__BSM names (build_builder.py _page_split). load(site) returns one dict with everything, as out/builder_data.json has it
(less the two link fields the page never carried a use for)."""
import json, os, re
def load(root):
    bh = open(os.path.join(root, "build", "index.html"), encoding="utf-8").read()
    m = re.search(r'src="(/build/data-[0-9a-f]+\.js)"', bh); js = open(os.path.join(root, m.group(1).lstrip("/")), encoding="utf-8").read()
    BS = json.JSONDecoder().raw_decode(js[js.index("{", js.index("window.__BS = ")):])[0]
    m2 = re.search(r'window\.__BSM = "(/build/data-[0-9a-f]+\.js)"', bh)
    if m2:
        s = open(os.path.join(root, m2.group(1).lstrip("/")), encoding="utf-8").read(); M = json.JSONDecoder().raw_decode(s[s.index("{"):])[0]
        assert M["n"] == len(BS["legs"]) and M["built"] == BS["built"], "the second data file is not this page's"
        for l, t in zip(BS["legs"], M["fh"]):
            if t and l.get("fh"): l["fh"] = [list(f[:2]) + [t[j]] for j, f in enumerate(l["fh"])]
        for k, t in (M.get("pf") or {}).items():
            if k in (BS.get("pf") or {}): BS["pf"][k] = [list(f[:2]) + [t[j]] for j, f in enumerate(BS["pf"][k])]
        BS["def"] = M.get("def") or {}
    return BS
