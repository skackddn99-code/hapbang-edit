"""Staged draft: Korean font (ko.ttf) for all texts; drop subtitle clips that are Whisper hallucinations (mostly Latin letters).
usage: py -3.12 -I fixtext.py <staging_project_dir>
"""
import json, re, sys
from pathlib import Path

P = Path(sys.argv[1])
files = [P / "draft_content.json", P / "template-2.tmp"] + list((P / "Timelines").glob("*/draft_content.json")) + list((P / "Timelines").glob("*/template-2.tmp"))
files = [f for f in files if f.exists()]
raw = files[0].read_text(encoding="utf-8")
raw = raw.replace("SystemFont/en.ttf", "SystemFont/ko.ttf").replace("SystemFont\\\\en.ttf", "SystemFont\\\\ko.ttf")
D = json.loads(raw)
mats = {m["id"]: m for m in D["materials"]["texts"]}
sub = max((tr for tr in D["tracks"] if tr["type"] == "text"), key=lambda tr: len(tr["segments"]))
for m in D['materials']['texts']:
    c = json.loads(m['content'])
    for st in c['styles']: st['size'] = round(st.get('size', 15) * 0.67, 2)
    m['content'] = json.dumps(c, ensure_ascii=False)
    if 'font_size' in m: m['font_size'] = round(m['font_size'] * 0.67, 2)
keep, dropped = [], []
for s in sub["segments"]:
    txt = json.loads(mats[s["material_id"]]["content"])["text"]
    latin = len(re.findall(r"[A-Za-z]", txt)); hangul = len(re.findall(r"[가-힣]", txt))
    if latin >= 4 and latin > hangul:
        dropped.append(txt)
    else:
        keep.append(s)
sub["segments"] = keep
for f in files:
    f.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
print("files", len(files), "dropped", dropped)

