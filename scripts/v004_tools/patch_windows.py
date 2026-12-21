"""Re-render only changed windows of a finished v004 file and splice them in (no full re-render).
usage: py -3.12 -X utf8 patch_windows.py <draft_name> <finished.mp4> <out.mp4> a1-b1 a2-b2 ...   (edit-time seconds; outro after the timeline is kept)
Video: untouched parts re-encoded with the same NVENC settings as the windows, then joined by stream copy.
Audio: finished file's audio as one WAV, window audio pasted in by sample, encoded once (no AAC gaps)."""
import json, shutil, subprocess, sys, importlib.util as iu
from pathlib import Path
import numpy as np, soundfile as sf
N, MAIN, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build"); W = B / "patch_parts"; W.mkdir(exist_ok=True)
S = Path("C:/Users/YOU/scratchpad/tools"); FPS = 30; SR = 48000
def disk():
    if shutil.disk_usage("C:/").free < 5e9: sys.exit("STOP: C drive free space under 5GB")
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-b:v", "0", "-pix_fmt", "yuv420p"]
wins = []
for w in sys.argv[4:]:
    a, b = map(float, w.split("-")); wins.append([np.floor(a * FPS) / FPS, np.ceil(b * FPS) / FPS])
wins.sort(); m = []
for a, b in wins:
    if m and a <= m[-1][1] + 1.0: m[-1][1] = max(m[-1][1], b)
    else: m.append([a, b])
dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(MAIN)], capture_output=True, text=True).stdout.strip()) / FPS
print("windows", [(round(a, 2), round(b, 2)) for a, b in m], "main", round(dur, 2), flush=True)
draft = B / "capcut_staging" / N / "draft_content.json"
segs = []; t = 0.0
for i, (a, b) in enumerate(m):
    disk()
    f = W / f"w{i}.mp4"
    subprocess.run(["py", "-3.12", "-X", "utf8", str(S / "preview_hq.py"), str(draft), str(f), "--h", "1080", "--start", f"{a:.6f}", "--end", f"{b:.6f}"], check=True)
    if a > t: segs.append(("main", t, a))
    segs.append(("win", f, a, b)); t = b
segs.append(("main", t, dur))
lst = []
for k, s in enumerate(segs):
    disk()
    if s[0] == "main":
        n = round((s[2] - s[1]) * FPS); f = W / f"m{k}.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{s[1]:.6f}", "-i", str(MAIN), "-frames:v", str(n), "-an", *ENC, str(f)], check=True)
    else:
        f = W / f"v{k}.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(s[1]), "-an", "-c:v", "copy", str(f)], check=True)
    lst.append(f); print("segment", k, s[0], flush=True)
(W / "list.txt").write_text("".join(f"file '{f.as_posix()}'\n" for f in lst), encoding="utf-8")
vid = W / "video.mp4"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(W / "list.txt"), "-c", "copy", str(vid)], check=True)
# audio
aw = W / "main.wav"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(MAIN), "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", str(aw)], check=True)
A, _ = sf.read(str(aw), dtype="float32", always_2d=True)
for s in segs:
    if s[0] != "win": continue
    x = subprocess.run(["ffmpeg", "-v", "error", "-i", str(s[1]), "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(x, np.float32).reshape(-1, 2); i0 = round(s[2] * SR); n = min(len(x), round((s[3] - s[2]) * SR), len(A) - i0)
    A[i0:i0 + n] = x[:n]
sf.write(str(aw), A, SR, subtype="FLOAT"); del A
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(vid), "-i", str(aw), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
print("saved", OUT, flush=True)
