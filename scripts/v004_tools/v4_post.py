"""v004 staged draft post-process (B layout): Korean font, size x0.67, speaker subtitles = white text + speaker-colour outline on a dark rounded box.
usage: py -3.12 -I -X utf8 v4_post.py <staging_project_dir>
"""
import json, sys
from pathlib import Path

P = Path(sys.argv[1])
files = [P / "draft_content.json", P / "template-2.tmp"] + list((P / "Timelines").glob("*/draft_content.json")) + list((P / "Timelines").glob("*/template-2.tmp"))
files = [f for f in files if f.exists()]
D = json.loads(files[0].read_text(encoding="utf-8").replace("SystemFont/en.ttf", "SystemFont/ko.ttf"))
mats = {m["id"]: m for m in D["materials"]["texts"]}
SPK = {"녕이": dict(stroke=[1.0, 0.6, 0.8], hexs="#ff99cc", box="#281e28"),
       "짱우": dict(stroke=[1.0, 0.945, 0.84], hexs="#fff1d6", box="#281e14")}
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
        if tf.get("y", 0) > -0.6: continue
        who = "녕이" if tf.get("x", 0) < 0 else "짱우"; n[who] += 1; k = SPK[who]
        m = mats[s["material_id"]]; c = json.loads(m["content"])
        for st in c["styles"]:
            st["fill"]["content"]["solid"]["color"] = [1.0, 1.0, 1.0]
            for sk in st.get("strokes", []):
                sk["content"]["solid"]["color"] = k["stroke"]; sk["width"] = 0.08
        m["content"] = json.dumps(c, ensure_ascii=False)
        m.update(text_color="#ffffff", border_color=k["hexs"], border_width=0.08,
                 background_style=1, background_color=k["box"], background_alpha=0.86,
                 background_round_radius=0.4, background_width=0.14, background_height=0.14)
# silent transition gaps (user 2026-12-14): plan segments with volume 0 -> main-track clips muted
PL = P.parent.parent / "plan_final.json"
if PL.exists():
    segs = [s for s in json.load(open(PL, encoding="utf-8"))["segments"] if s["src_out"] - s["src_in"] > 0.04]
    main = next((t for t in D["tracks"] if t.get("name") == "메인"), None)
    if main is not None:
        ms = sorted(main["segments"], key=lambda s: s["target_timerange"]["start"])
        assert len(ms) == len(segs), (len(ms), len(segs))
        nm = 0
        for s, p_ in zip(ms, segs):
            if p_.get("volume") == 0: s["volume"] = 0.0; nm += 1
        print("muted gap clips", nm)
for f in files:
    f.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
print("files", len(files), n)
