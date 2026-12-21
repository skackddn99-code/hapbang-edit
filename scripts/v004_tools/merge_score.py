"""Merge mic/com transcripts into one labeled timeline and score windows for funny moments.
usage: py -3.12 -I merge_score.py <edit_dir>
writes: 02_moments/merged.txt, 02_moments/windows.json, 02_moments/top_windows.txt
"""
import json, re, sys
from pathlib import Path

E = Path(sys.argv[1])
mic = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
com = json.load(open(E / "01_asr_com/segments.json", encoding="utf-8"))
rc = json.load(open(E / "02_moments/reaction_candidates.json", encoding="utf-8"))

segs = [dict(s, who="나") for s in mic] + [dict(s, who="여") for s in com]
segs.sort(key=lambda s: s["start"])

def hms(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"

with open(E / "02_moments/merged.txt", "w", encoding="utf-8") as f:
    for s in segs:
        f.write(f"[{hms(s['start'])}] {s['who']}: {s['text'].strip()}\n")

LAUGH = re.compile(r"ㅋ|ㅎㅎ|하하|크크|푸하|으하하|웃겨|웃기")
EXCL = re.compile(r"미쳤|미친|뭐야|아 왜|왜 이래|헐|으악|악+|살려|죽었|죽어|대박|개웃|개같|진짜\?|어떡해|어떻게 해|잠깐|안 돼|안돼|씨|야+!|야 야|빨리|도와|구해")
dur = max(s["end"] for s in segs)
W, STEP = 90, 15
energy = {int(c["t"]): c["score"] for c in rc}
wins = []
t = 0.0
while t < dur:
    inwin = [s for s in segs if t <= s["start"] < t + W]
    n = len(inwin)
    turns = sum(1 for a, b in zip(inwin, inwin[1:]) if a["who"] != b["who"])
    laugh = sum(len(LAUGH.findall(s["text"])) for s in inwin)
    excl = sum(len(EXCL.findall(s["text"])) for s in inwin)
    both = len({s["who"] for s in inwin})
    en = max([v for k, v in energy.items() if t <= k < t + W] or [0])
    score = turns * 1.0 + excl * 2.0 + laugh * 3.0 + (en / 20.0) + (2 if both == 2 else 0)
    wins.append(dict(t=t, n=n, turns=turns, laugh=laugh, excl=excl, energy=en, score=round(score, 1)))
    t += STEP
json.dump(wins, open(E / "02_moments/windows.json", "w", encoding="utf-8"), indent=0)

ranked = sorted(wins, key=lambda w: -w["score"])
picked = []
for w in ranked:
    if all(abs(w["t"] - p["t"]) >= W for p in picked):
        picked.append(w)
    if len(picked) >= 40:
        break
picked.sort(key=lambda w: w["t"])
with open(E / "02_moments/top_windows.txt", "w", encoding="utf-8") as f:
    for i, w in enumerate(picked, 1):
        f.write(f"\n### #{i} {hms(w['t'])}–{hms(w['t'] + W)}  score={w['score']} turns={w['turns']} excl={w['excl']} laugh={w['laugh']} energy={w['energy']}\n")
        for s in segs:
            if w["t"] <= s["start"] < w["t"] + W:
                f.write(f"[{hms(s['start'])}] {s['who']}: {s['text'].strip()}\n")
print("segments", len(segs), "windows", len(wins), "picked", len(picked))
for w in picked:
    print(hms(w["t"]), w["score"], w["turns"], w["excl"], w["laugh"])
