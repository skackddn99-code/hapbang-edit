"""Frames of flagged subtitle lines from the preview -> 편집/확인필요_v002/ + 확인필요.md
usage: py -3.12 -I captures.py <edit_dir> <preview.mp4>
"""
import json, subprocess, sys
from pathlib import Path

E, PV = Path(sys.argv[1]), sys.argv[2]
F = json.load(open(E / "05_build/flags.json", encoding="utf-8"))
D = E / "확인필요_v002"; D.mkdir(exist_ok=True)
def mmss(t): return f"{int(t // 60)}:{int(t % 60):02d}"
L = ["# v002 확인이 필요한 자막\n",
     "시각은 **편집본(CapCut 타임라인) 기준**입니다. 캡처는 미리보기에서 뽑았습니다.\n",
     "- **지움**: 받아쓰기가 지어낸 말(영어·환각)로 보여 자막에서 뺀 줄입니다. 실제로 한 말이 있으면 알려 주세요.",
     "- **발음 불명확**: 받아쓰기가 자신 없어 한 줄입니다. 들어 보고 맞는 말을 알려 주시면 고칩니다.",
     "- **화자 애매**: 누가 한 말인지 모델이 확신하지 못한 줄입니다(색이 틀렸을 수 있음).\n"]
for i, f in enumerate(F, 1):
    name = f"{i:02d}_{mmss(f['t']).replace(':', '-')}.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(f["t"] + 0.4), "-i", PV,
                    "-frames:v", "1", "-vf", "scale=854:-2", "-q:v", "4", str(D / name)], check=False)
    tag = "지움" if f["dropped"] else ", ".join(w.replace("발음 불명확(받아쓰기 자신 없음)", "발음 불명확") for w in f["why"])
    L.append(f"## {i:02d}. 편집본 {mmss(f['t'])} · {f['spk']} · {tag}\n\n> {f['text'].replace(chr(10), ' ')}\n\n![]({name})\n")
(D / "확인필요.md").write_text("\n".join(L), encoding="utf-8")
print(len(F), "captures ->", D)
