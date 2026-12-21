"""v002 staged draft post-process: Korean font, text size x0.67, speaker subtitle colors (left/bottom = 녕이 pink, right/bottom = 짱우 sky blue).
usage: py -3.12 -I v2_post.py <staging_project_dir>
"""
import json, sys
from pathlib import Path

P = Path(sys.argv[1])
files = [P / "draft_content.json", P / "template-2.tmp"] + list((P / "Timelines").glob("*/draft_content.json")) + list((P / "Timelines").glob("*/template-2.tmp"))
files = [f for f in files if f.exists()]
raw = files[0].read_text(encoding="utf-8").replace("SystemFont/en.ttf", "SystemFont/ko.ttf")
D = json.loads(raw)
mats = {m["id"]: m for m in D["materials"]["texts"]}
COL = {"녕이": ([1.0, 0.71, 0.82], "#ffb5d1", [0.12, 0.1, 0.12], "#1f1a1f"), "짱우": ([0.98, 0.93, 0.82], "#faedd1", [0.42, 0.27, 0.15], "#6b4526")}
for m in mats.values():
    c = json.loads(m["content"])
    for st in c["styles"]: st["size"] = round(st.get("size", 15) * 0.67, 2)
    m["content"] = json.dumps(c, ensure_ascii=False)
    if "font_size" in m: m["font_size"] = round(m["font_size"] * 0.67, 2)
n = {"녕이": 0, "짱우": 0}
for tr in D["tracks"]:
    if tr["type"] != "text": continue
    for s in tr["segments"]:
        tf = (s.get("clip") or {}).get("transform") or {}
        if tf.get("y", 0) > -0.7: continue
        who = "녕이" if tf.get("x", 0) < 0 else "짱우"
        n[who] += 1
        m = mats[s["material_id"]]; c = json.loads(m["content"])
        for st in c["styles"]:
            st["fill"]["content"]["solid"]["color"] = COL[who][0]
            for sk in st.get("strokes", []):
                sk["content"]["solid"]["color"] = COL[who][2]; sk["width"] = 0.09
        m["content"] = json.dumps(c, ensure_ascii=False); m["text_color"] = COL[who][1]; m["border_color"] = COL[who][3]; m["border_width"] = 0.1
for f in files:
    f.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
print("files", len(files), n)
