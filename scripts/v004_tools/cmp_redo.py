"""Compare lite vs good-model transcripts (both drift-aligned, original time) and add changed lines to unknowns.json.
usage: py -3.12 -I -X utf8 cmp_redo.py <edit_dir>
in : 06_build/items_aligned_lite.json (before), 06_build/items_aligned.json (after v4_overlays rerun), fixes.json, overrides.json, map.json
out: 06_build/redo_diff.json, appends to unknowns.json
"""
import json, sys, re, difflib
from pathlib import Path
E = Path(sys.argv[1]); O = E / "06_build"
A = json.load(open(O / "items_aligned_lite.json", encoding="utf-8"))
B = json.load(open(O / "items_aligned.json", encoding="utf-8"))
FIX = json.load(open(O / "fixes.json", encoding="utf-8")); OVR = json.load(open(O / "overrides.json", encoding="utf-8"))
fix_t = [f.get("t", f.get("orig", 0)) for f in FIX if isinstance(f, dict)] + [o.get("t", o.get("add", {}).get("s", 0)) for o in OVR]
M = json.load(open(O / "map.json", encoding="utf-8"))
CL = json.load(open(O / "clips.json", encoding="utf-8"))
def to_edit(t):
    for c in CL:
        if c["o0"] <= t < c["o1"]: return c["et"] + t - c["o0"]
    return None
n = lambda s: re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
LO = [m["src0"] for m in M if m["i"] == 7][0]   # scenes 7-16 = original time from here on
diff = []
for b in B:
    if b["s"] < LO - 1 or b.get("fixed") or b.get("gapfill") or any(abs(b["s"] - t) < 2.5 for t in fix_t): continue
    near = [a for a in A if abs(a["s"] - b["s"]) < 2.0]
    best = max(near, key=lambda a: difflib.SequenceMatcher(None, n(a["text"]), n(b["text"])).ratio(), default=None)
    r = difflib.SequenceMatcher(None, n(best["text"]), n(b["text"])).ratio() if best else 0
    if best is None or r < 0.7 or best["speaker"] != b["speaker"]:
        te = to_edit(b["s"])
        if te is None: continue
        diff.append(dict(t=round(te, 2), orig=b["s"], spk=b["speaker"], text=b["text"],
                         q=f"좋은 모델로 다시 들으니 달라짐. 이전(lite): " + (f"{best['speaker']}: {best['text']}" if best else "(없음)") + f" / 지금: {b['speaker']}: {b['text']}. 어느 쪽이 맞나요?"))
json.dump(diff, open(O / "redo_diff.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
U = json.load(open(O / "unknowns.json", encoding="utf-8"))
for d in diff:
    hit = [u for u in U if abs(u["t"] - d["t"]) < 1.0]
    if hit: hit[0]["q"] = d["q"]; hit[0]["text"] = d["text"]; hit[0]["spk"] = d["spk"]
    else: U.append(d)
U.sort(key=lambda u: u["t"])
json.dump(U, open(O / "unknowns.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("changed", len(diff), "unknowns", len(U))
