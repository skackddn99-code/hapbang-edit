"""Post-process staged CapCut draft: subtitles to bottom; color by speaker (냥 = pink, 짱우 = white, unsure = white).
usage: py -3.12 -I subcolor.py <edit_dir> <staging_project_dir>
"""
import json, sys
from pathlib import Path

E, P = Path(sys.argv[1]), Path(sys.argv[2])
O = E / "04_build"
plan = json.load(open(O / "plan_final.json", encoding="utf-8"))["segments"]
offs = json.load(open(O / "map.json", encoding="utf-8"))
segs = json.load(open(E / "02_moments/segments_spk.json", encoding="utf-8"))
PINK = [1.0, 0.6, 0.8]

edit, t = [], 0.0
for p in plan:
    edit.append((t, p)); t += p["src_out"] - p["src_in"]

def orig_of(et):
    for st, p in edit:
        if st <= et < st + p["src_out"] - p["src_in"]:
            nt = p["src_in"] + et - st
            for m in offs:
                if m["new0"] <= nt < m["new0"] + m["src1"] - m["src0"]:
                    return m["src0"] + nt - m["new0"]
    return None

def f0_at(ot):
    best = None
    for x in segs:
        if x["start"] - 0.3 <= ot <= x["end"]:
            best = x; break
    return best.get("f0") if best else None

files = [P / "draft_content.json", P / "template-2.tmp"] + list((P / "Timelines").glob("*/draft_content.json")) + list((P / "Timelines").glob("*/template-2.tmp"))
files = [f for f in files if f.exists()]
D = json.load(open(files[0], encoding="utf-8"))
mats = {m["id"]: m for m in D["materials"]["texts"]}
sub = max((tr for tr in D["tracks"] if tr["type"] == "text"), key=lambda tr: len(tr["segments"]))
n = {"냥": 0, "짱우": 0, "?": 0}
for s in sub["segments"]:
    s.setdefault("clip", {}).setdefault("transform", {})["y"] = -0.78
    et = (s["target_timerange"]["start"] - 150000) / 1e6
    ot = orig_of(et)
    f = f0_at(ot) if ot is not None else None
    who = "?" if f is None else ("짱우" if f < 165 else ("냥" if f > 215 else "?"))
    n[who] += 1
    if who == "냥":
        m = mats[s["material_id"]]
        c = json.loads(m["content"])
        for st in c["styles"]:
            st["fill"]["content"]["solid"]["color"] = PINK
        m["content"] = json.dumps(c, ensure_ascii=False)
        m["text_color"] = "#ff99cc"
for f in files:
    json.dump(D, open(f, "w", encoding="utf-8"), ensure_ascii=False)
print("files", len(files), n)

