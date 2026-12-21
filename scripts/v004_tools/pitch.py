"""Per-segment median F0 (autocorrelation) on the mixed track -> speaker guess (male=나, female=여).
usage: py -3.12 -I pitch.py <edit_dir>
writes 02_moments/segments_spk.json and prints F0 histogram
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

E = Path(sys.argv[1])
x, sr = sf.read(E / "00_audio/mic.wav", dtype="float32")
segs = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
sos = butter(4, [70, 900], btype="band", fs=sr, output="sos")
FR, HOP = int(0.04 * sr), int(0.01 * sr)
lo, hi = int(sr / 400), int(sr / 75)

def f0s(y):
    out = []
    rms_all = np.sqrt(np.mean(y ** 2) + 1e-12)
    for i in range(0, len(y) - FR, HOP):
        f = y[i:i + FR]
        if np.sqrt(np.mean(f ** 2)) < 0.6 * rms_all:
            continue
        f = f - f.mean()
        ac = np.correlate(f, f, "full")[FR - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5:
            out.append(sr / k)
    return out

for s in segs:
    a, b = int(s["start"] * sr), int(s["end"] * sr)
    y = sosfiltfilt(sos, x[a:b]) if b - a > FR * 3 else np.zeros(1)
    v = f0s(y) if len(y) > FR else []
    s["f0"] = round(float(np.median(v)), 1) if len(v) >= 5 else None
vals = np.array([s["f0"] for s in segs if s["f0"]])
h, ed = np.histogram(vals, bins=np.arange(75, 400, 10))
for c, e in zip(h, ed):
    print(f"{int(e):4d} {'#' * int(c / max(h) * 60)} {c}")
print("voiced", len(vals), "of", len(segs))
json.dump(segs, open(E / "02_moments/segments_spk.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
