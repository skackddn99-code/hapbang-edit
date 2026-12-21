"""Per-second loudness of mic/com tracks and candidate 'reaction' moments.
usage: py -3.12 -I energy.py <mic.wav> <com.wav> <out_dir>
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf

mic_p, com_p, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)

def env(p, hop=0.25):
    rms = []
    with sf.SoundFile(p) as f:
        sr = f.samplerate
        n = int(sr * hop)
        for block in f.blocks(blocksize=n, dtype="float32"):
            if block.ndim > 1:
                block = block.mean(axis=1)
            rms.append(np.sqrt(np.mean(block ** 2) + 1e-12))
    db = 20 * np.log10(np.array(rms))
    return db, hop

mic, hop = env(mic_p)
com, _ = env(com_p)
n = min(len(mic), len(com))
mic, com = mic[:n], com[:n]

def z(x, w=int(60 / 0.25)):
    # loudness relative to the local 60 s median (so quiet/loud stretches are comparable)
    k = np.ones(w) / w
    pad = np.pad(x, (w // 2, w - w // 2 - 1), mode="edge")
    base = np.convolve(pad, k, mode="valid")
    return x - base

zm, zc = z(mic), z(com)
# talk activity: above -45 dB
act_m, act_c = mic > -45, com > -45
# 4-second windows
W = int(4 / hop)
rows = []
for i in range(0, n - W, int(1 / hop)):
    sm, sc = zm[i:i + W], zc[i:i + W]
    peak_m, peak_c = float(np.percentile(sm, 95)), float(np.percentile(sc, 95))
    both = float(np.mean(act_m[i:i + W] & act_c[i:i + W]))   # overlapping speech (laughing together / yelling)
    dens = float(np.mean(act_m[i:i + W] | act_c[i:i + W]))
    score = max(peak_m, 0) + max(peak_c, 0) + 8 * both + 2 * dens
    rows.append((i * hop, score, peak_m, peak_c, both))

rows.sort(key=lambda r: -r[1])
picked = []
for t, s, pm, pc, b in rows:
    if all(abs(t - p[0]) > 45 for p in picked):
        picked.append((t, s, pm, pc, b))
    if len(picked) >= 80:
        break
picked.sort()
json.dump([dict(t=round(t, 1), score=round(s, 1), mic_peak=round(pm, 1), com_peak=round(pc, 1), overlap=round(b, 2))
           for t, s, pm, pc, b in picked], open(out / "reaction_candidates.json", "w"), indent=1)
# minute-level activity map
mins = []
per = int(60 / hop)
for m in range(0, n, per):
    mins.append(dict(min=m // per, mic_talk=round(float(np.mean(act_m[m:m + per])), 2),
                     com_talk=round(float(np.mean(act_c[m:m + per])), 2),
                     both=round(float(np.mean(act_m[m:m + per] & act_c[m:m + per])), 2)))
json.dump(mins, open(out / "minute_activity.json", "w"), indent=0)
print("duration_min", round(n * hop / 60, 1), "candidates", len(picked))
for p in picked[:80]:
    t = p[0]
    print(f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}  score={p[1]:.1f} mic={p[2]:.1f} com={p[3]:.1f} both={p[4]:.2f}")
