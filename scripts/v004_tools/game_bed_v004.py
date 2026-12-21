"""Game sound bed for v004 (user 2026-12-20 "게임소리 키우기").
The raw recording's track 1 ("all") holds only the game/desktop sound (no voices, corr 0 with the mic track); the edit
source was cut from track 2 (mic), so the game was nearly inaudible. This follows plan_final.json segment by segment,
reads the same original times from track 1 (raw recording read only), mutes the silent transition gaps, and writes
06_build/game_bed.wav on the edit timeline. Added to the overlays as one sfx at 0 s.
usage: py -3.12 -X utf8 game_bed_v004.py <06_build>"""
import json, subprocess, sys
import numpy as np
import soundfile as sf

B = sys.argv[1]
RAW = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
SR = 48000
P = json.load(open(B + "/plan_final.json", encoding="utf-8"))["segments"]
out = []
for s in P:
    n = int(round((s["src_out"] - s["src_in"]) * SR))
    if s.get("gap") or s.get("volume") == 0:
        out.append(np.zeros((n, 2), np.float32)); continue
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s['orig_in']:.3f}", "-i", RAW, "-t", f"{(n + 64) / SR:.4f}",
                          "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2)[:n]
    if len(a) < n: a = np.vstack([a, np.zeros((n - len(a), 2), np.float32)])
    f = min(480, n // 2)                       # 10 ms fades: no clicks at cuts
    if f: a = a.copy(); r = np.linspace(0, 1, f, dtype=np.float32)[:, None]; a[:f] *= r; a[-f:] *= r[::-1]
    out.append(a)
x = np.vstack(out)
sf.write(B + "/game_bed.wav", x, SR, subtype="PCM_16")
print("game bed", round(len(x) / SR, 2), "s, rms dB", round(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9), 1))
