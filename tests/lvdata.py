"""12/3: the Live page's data comes in two files (build_live.py): window.__LV (what the first draw needs) and, named by window.__LVM,
window.__LV2 = {week, built, extra} (the untracked legs). Tests that rebuild the page's data from disk add the second file's legs back
with extra(root), so the page they serve is whole, as before the split."""
import json, os, re

def extra(root):
    try:
        html = open(os.path.join(root, "live", "index.html"), encoding="utf-8").read()
        m = re.search(r'window\.__LVM = "/live/(data-[0-9a-f]+\.js)"', html)
        if not m: return []
        src = open(os.path.join(root, "live", m.group(1)), encoding="utf-8").read()
        j = re.match(r"\s*window\.__LV2\s*=\s*", src)
        return json.loads(src[j.end():].rstrip().rstrip(";")).get("extra") or []
    except FileNotFoundError:
        return []
