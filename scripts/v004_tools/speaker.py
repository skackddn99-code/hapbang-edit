"""Assign speaker per mic segment by mic-vs-com loudness difference; print histogram.
usage: py -3.12 -I speaker.py <edit_dir>
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf

E = Path(sys.argv[1])
mic, sr = sf.read(E / "00_audio/mic.wav", dtype="float32")
com, _ = sf.read(E / "00_audio/com.wav", dtype="float32")
segs = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))

def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2) + 1e-12))

diffs = []
for s in segs:
    a, b = int(s["start"] * sr), int(s["end"] * sr)
    if b - a < sr * 0.2:
        b = a + int(sr * 0.2)
    d = db(mic[a:b]) - db(com[a:b])
    s["mic_db"], s["com_db"], s["diff"] = round(db(mic[a:b]), 1), round(db(com[a:b]), 1), round(d, 1)
    diffs.append(d)
diffs = np.array(diffs)
hist, edges = np.histogram(diffs, bins=30)
for h, e in zip(hist, edges):
    print(f"{e:6.1f} {'#' * int(h / max(hist) * 60)} {h}")
json.dump(segs, open(E / "02_moments/mic_segments_db.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
