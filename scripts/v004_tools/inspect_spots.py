"""For each edit-time t: subtitles around it + Whisper words + pitch segments of the audio actually in the edit (mapped to edit time)."""
import json, sys, os, glob, importlib.util as _u
for _b in glob.glob(os.path.join(list(_u.find_spec("nvidia").submodule_search_locations)[0], "*", "bin")):
    os.add_dll_directory(_b); os.environ["PATH"] = _b + os.pathsep + os.environ["PATH"]
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
O = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build"); sr = 16000
S = json.load(open(O / "subs.json", encoding="utf-8")); C = json.load(open(O / "clips.json", encoding="utf-8"))
m = WhisperModel(str(Path.home() / ".cache/whisper-large-v3"), device="cuda", compute_type="float16")
def pitch(y, a):
    W, H = 640, 160; rows = []
    for i in range(0, len(y) - W, H):
        x = y[i:i + W] - y[i:i + W].mean(); db = 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
        ac = np.correlate(x, x, "full")[W - 1:]; lo, hi = sr // 500, sr // 70; k = lo + int(np.argmax(ac[lo:hi])); c = ac[k] / (ac[0] + 1e-9)
        rows.append((a + i / sr, sr / k if c > 0.45 and db > -42 else None))
    segs = []; cur = None
    for t, f in rows:
        if f:
            if cur and t - cur[1] <= 0.15: cur[1] = t; cur[2].append(f)
            else:
                if cur: segs.append(cur)
                cur = [t, t, [f]]
    if cur: segs.append(cur)
    return [(s, e + 0.04, float(np.median(ff))) for s, e, ff in segs if e - s >= 0.08]
for t in map(float, sys.argv[1:]):
    A, Bt = t - 4, t + 9
    print(f"\n===== {int(t // 60)}:{t % 60:04.1f}  (edit {A:.1f}-{Bt:.1f})")
    for v in S:
        if v["e"] > A and v["s"] < Bt: print(f"  SUB {v['s']:7.2f}-{v['e']:7.2f} {v['spk']} {v['text']!r} [{v.get('onset','')}] key={v.get('key','')}")
    for c in C:
        a, b = max(A, c["et"]), min(Bt, c["et"] + c["d"])
        if b - a < 0.3: continue
        s0 = c["o0"] + a - c["et"]; off = c["et"] - c["o0"]
        y, _ = sf.read("C:/Users/YOU/Desktop/녹화파일/편집/00_audio/mic.wav", start=int(s0 * sr), stop=int((s0 + b - a) * sr), dtype="float32")
        segs, _ = m.transcribe(y, language="ko", word_timestamps=True, vad_filter=False, beam_size=5, condition_on_previous_text=False)
        print(f"  -- clip src {s0:.2f}-{s0 + b - a:.2f} (edit {a:.2f}-{b:.2f})")
        for s in segs:
            print("   W " + " ".join(f"{w.word.strip()}[{s0 + w.start + off:.2f}]" for w in s.words) + f"  ~{s0 + s.end + off:.2f}")
        print("   P " + "  ".join(f"{s + off:.2f}-{e + off:.2f}:{f:.0f}" for s, e, f in pitch(y, s0)))
