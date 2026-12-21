"""Print fresh word timings (both voice tracks) for edit-time windows. usage: edge_words.py a1-b1 a2-b2 ..."""
import json, subprocess, sys
from faster_whisper import WhisperModel
E = "C:/Users/YOU/Desktop/녹화파일/편집/"; C = json.load(open(E + "06_build/" + __import__("os").environ.get("CLIPS", "backup_before_1214d/clips.json"), encoding="utf-8"))
def src(t):
    c = next(c for c in C if not c.get("gap") and c["et"] - 1e-6 <= t < c["et"] + c["d"]); return c["o0"] + t - c["et"], c["et"] + c["d"]
m = WhisperModel("large-v3", device="cpu", compute_type="int8")
for w_ in sys.argv[1:]:
    a, b = map(float, w_.split("-"))
    for trk in ("mic", "com"):
        out = []; t = a
        while t < b:   # per clip piece
            s0, cend = src(t); d = min(b, cend) - t
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s0), "-t", str(d), "-i", E + f"00_audio/{trk}.wav", "-ac", "1", "-ar", "16000", E + "06_build/_w.wav"], check=True)
            out += [f"{int((t+x.start)//60)}:{(t+x.start)%60:05.2f}-{(t+x.end)%60:05.2f}{x.word}" for sg in m.transcribe(E + "06_build/_w.wav", language="ko", word_timestamps=True, vad_filter=False)[0] for x in sg.words]
            t += d + 1e-3
        print(f"[{w_} {trk}]", " | ".join(out), flush=True)
