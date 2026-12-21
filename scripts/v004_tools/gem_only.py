"""For every subtitle item: local Whisper on the voice track (mic) at s-1..e+1, then how much of Gemini's text it also heard.
writes 06_build/gem_only.json ; no subtitles changed."""
import os, sys, glob, site, json, re, subprocess, collections
for sp in site.getsitepackages():
    for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")) + glob.glob(os.path.join(sp, "Lib", "site-packages", "nvidia", "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import numpy as np
from faster_whisper import WhisperModel
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build"; MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
I = json.load(open(f"{B}/items_aligned.json", encoding="utf-8"))
m = WhisperModel(os.path.expanduser("~/.cache/whisper-large-v3"), device="cuda", compute_type="float16")
H = lambda t: re.findall(r"[가-힣a-zA-Z]", t)
out = []
for k, it in enumerate(I):
    s = max(0, it["s"] - 1.0); e = max(it.get("e") or it["s"] + 2, it["s"] + 1) + 1.0
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{s:.2f}", "-t", f"{e - s:.2f}", "-i", MKV, "-map", "0:a:1",
                        "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language="ko", vad_filter=False, condition_on_previous_text=False, temperature=0)
    w = " ".join(x.text.strip() for x in segs)
    g = collections.Counter(H(it["text"])); h = collections.Counter(H(w))
    ov = sum((g & h).values()) / max(1, sum(g.values()))
    out.append(dict(s=it["s"], spk=it["speaker"], text=it["text"], whisper=w, ov=round(ov, 2), user_ok=bool(it.get("user_ok") or it.get("fixed")), gapfill=bool(it.get("gapfill"))))
    if k % 50 == 0: print(k, len(I), flush=True)
json.dump(out, open(f"{B}/gem_only.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("done", len(out))
