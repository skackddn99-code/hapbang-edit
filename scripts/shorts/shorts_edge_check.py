"""Check a Short's start/end don't cut anyone's speech (user 2026-12-14 "쇼츠도 말하다가 끊기지않게 만들어줘 끊을꺼면 말끝내면 끝").
Transcribes BOTH voice tracks (00_audio/mic.wav, com.wav) around each edge with word times (old ASR at edges can be
off by ~1 s or be game noise), and reports any word crossing the cut or starting < 0.4 s after the end / ending < 0.15 s before the start.
usage: py -3.12 shorts_edge_check.py <edit start s> <edit end s>   (edit time = v004 timeline, 06_build/clips.json)"""
import sys, os, glob, importlib.util as _u
for _b in glob.glob(os.path.join(list(_u.find_spec("nvidia").submodule_search_locations)[0], "*", "bin")):
    os.add_dll_directory(_b); os.environ["PATH"] = _b + os.pathsep + os.environ["PATH"]
from pathlib import Path
import numpy as np, soundfile as sf
import json, subprocess, sys
from pathlib import Path
from faster_whisper import WhisperModel
E = "C:/Users/YOU/Desktop/녹화파일/편집/"; C = json.load(open(E + "06_build/clips.json", encoding="utf-8"))
a, b = float(sys.argv[1]), float(sys.argv[2])
def src(t):
    c = next(c for c in C if c["et"] - 1e-6 <= t < c["et"] + c["d"]); return c["o0"] + t - c["et"]
m = WhisperModel(str(Path.home() / ".cache/whisper-large-v3"), device="cuda", compute_type="float16"); bad = 0  # local copy: the hub name hung on a network lookup (2026-12-20)
for name, t0 in (("start", a - 3), ("end", b - 3)):
    for trk in ("mic", "com"):
        wav = E + f"06_build/shorts/_edge_{trk}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(src(t0)), "-t", "6", "-i", E + f"00_audio/{trk}.wav", "-ac", "1", "-ar", "16000", wav], check=True)
        ws = [(t0 + w.start, t0 + w.end, w.word) for s in m.transcribe(wav, language="ko", word_timestamps=True, vad_filter=True)[0] for w in s.words]
        for s, e, w in ws:
            cut = a if name == "start" else b
            hit = (s < cut < e) or (name == "end" and cut <= s < cut + 0.4) or (name == "start" and cut - 0.15 < e <= cut)
            print(f"{name} {trk} {s:8.2f}-{e:8.2f} {w}" + ("   <-- 끊김" if hit else "")); bad += hit
print("OK: 말 안 끊김" if not bad else f"고칠 곳 {bad}개")
