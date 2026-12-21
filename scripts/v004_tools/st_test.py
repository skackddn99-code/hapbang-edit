"""stable-ts (faster-whisper large-v3 backend, local model) timing test on the same confirmed stretches. Voice track only; mkv only read.
usage: <stablets venv python> st_test.py [model_path]   -> scratchpad/st_result.json"""
import os, sys, json, time, subprocess, re, glob, numpy as np
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
SP = os.path.join(os.path.dirname(__file__), "..")
MODEL = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/YOU/.cache/whisper-large-v3"
TAG = sys.argv[2] if len(sys.argv) > 2 else "st"
WIN = [(118, 165), (440, 455), (1108, 1150), (1366, 1378), (8290, 8302)]
GT = [(122.3, "짱우", ""), (142.4, "녕이", ""), (153.9, "짱우", "흉내"), (156.4, "녕이", "흉내"), (157.6, "짱우", "흉내"), (159.5, "녕이", ""),
      (448.8, "녕이", "음악"), (449.7, "짱우", "음악"), (1113.1, "짱우", ""), (1114.6, "짱우", ""), (1116.9, "짱우", "웃음"), (1125.2, "녕이", "웃음"),
      (1127.1, "짱우", ""), (1131.0, "짱우", ""), (1133.2, "녕이", ""), (1134.45, "짱우", ""), (1371.2, "녕이", ""), (8294.3, "녕이", ""),
      (8296.9, "녕이", ""), (8298.1, "녕이", "")]
FAKE = [(1114.94, "떨어졌어"), (1126.17, "누나타"), (1127.37, "아니뭐해"), (1128.97, "응"), (1131.97, "아니뭐해"), (1138.93, "응다시타봐"),
        (1140.77, "이렇게가지않을까"), (1144.97, "다시타봐")]
SR = 16000; GAP = 1.0
def load(s, e):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{s:.2f}", "-t", f"{e - s:.2f}", "-i", MKV, "-map", "0:a:1",
                        "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
parts, offs, pos = [], [], 0.0
for s, e in WIN:
    a = load(s, e); parts += [a, np.zeros(int(GAP * SR), np.float32)]; offs.append((pos, pos + len(a) / SR, s)); pos += len(a) / SR + GAP
audio = np.concatenate(parts)
def to_orig(t):
    for a, b, s in offs:
        if a - 0.5 <= t <= b + 0.5: return s + t - a
    return None
import stable_whisper, ctranslate2
dev = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
t0 = time.time()
model = stable_whisper.load_faster_whisper(MODEL, device=dev, compute_type="float16" if dev == "cuda" else "int8")
tr = getattr(model, "transcribe_stable", None) or model.transcribe
res = tr(audio, language="ko", word_timestamps=True, vad=False, regroup=True)
T = time.time() - t0
words = []
for sg in res.segments:
    for w in (sg.words or []):
        o = to_orig(w.start)
        if o is not None: words.append(dict(t=round(o, 2), e=round(o + w.end - w.start, 2), w=w.word))
rows = []
for s, spk, tag in GT:
    near = [w for w in words if s - 1.0 <= w["t"] <= s + 1.0]
    st = min(near, key=lambda w: abs(w["t"] - s))["t"] if near else None
    rows.append(dict(s=s, spk=spk, tag=tag, dt=None if st is None else round(st - s, 2)))
norm = lambda x: re.sub(r"[^가-힣a-z]", "", x.lower())
fakes = [dict(t=t, phrase=ph, made=ph in norm("".join(w["w"] for w in words if t - 1.5 <= w["t"] <= t + 1.5))) for t, ph in FAKE]
segs = [dict(t=round(to_orig(s.start) or -1, 2), text=s.text.strip()) for s in res.segments]
json.dump(dict(rows=rows, fakes=fakes, words=words, segs=segs, secs=T, model=MODEL), open(os.path.join(SP, f"{TAG}_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
dts = [r["dt"] for r in rows if r["dt"] is not None]
print(f"[{TAG}] 시작 ±0.3초 {sum(abs(d) <= 0.3 for d in dts)}/{len(rows)} (단어 못 찾음 {len(rows) - len(dts)})")
print("없던 말 만듦", sum(f["made"] for f in fakes), "/", len(fakes), [f["phrase"] for f in fakes if f["made"]])
print("걸린 시간", round(T, 1), "device", dev)
for r in rows: print(f"{r['s']:8.2f} {r['tag']:2s} dt={r['dt']}")
