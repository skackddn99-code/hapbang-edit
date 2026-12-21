"""WhisperX (+pyannote 3.1) test on the user-confirmed stretches. Voice track (mic) only; the mkv is only read.
usage: <venv python> wx_test.py   (HF_TOKEN from env; never printed)
writes scratchpad/wx_result.json and prints a table."""
import os, sys, json, time, subprocess, re, numpy as np
MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
OUT = os.path.join(os.path.dirname(__file__), "..", "wx_result.json")
WIN = [(118, 165), (440, 455), (1108, 1150), (1366, 1378), (8290, 8302)]
GT = [(122.3, 123.8, "짱우", ""), (142.4, 144.4, "녕이", ""), (153.9, 156.1, "짱우", "흉내"), (156.4, 157.4, "녕이", "흉내"), (157.6, 158.9, "짱우", "흉내"),
      (159.5, 160.8, "녕이", ""), (448.8, 449.45, "녕이", "음악"), (449.7, 450.4, "짱우", "음악"), (1113.1, 1113.7, "짱우", ""), (1114.6, 1116.0, "짱우", ""),
      (1116.9, 1118.5, "짱우", "웃음"), (1125.2, 1126.0, "녕이", "웃음"), (1127.1, 1128.9, "짱우", ""), (1131.0, 1132.5, "짱우", ""), (1133.2, 1134.3, "녕이", ""),
      (1134.45, 1135.3, "짱우", ""), (1371.2, 1373.8, "녕이", ""), (8294.3, 8296.8, "녕이", ""), (8296.9, 8298.0, "녕이", ""), (8298.1, 8299.1, "녕이", "")]
# lines the user said nobody said (Gemini inventions) — does this tool produce them too?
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
import glob
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import torch, whisperx, ctranslate2
asr_dev = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"; ct = "float16" if asr_dev == "cuda" else "int8"
dev = "cuda" if torch.cuda.is_available() else "cpu"
print("ASR", asr_dev, ct, "| align/diar", dev)
tok = os.environ.get("HF_TOKEN")
T = {}; t0 = time.time()
from whisperx.vads import Pyannote as _PV
_vad = _PV(torch.device("cpu"), token=None, chunk_size=30, vad_onset=0.5, vad_offset=0.363)  # VAD on CPU (torch is CPU-only)
model = whisperx.load_model("C:/Users/YOU/.cache/whisper-large-v3", asr_dev, compute_type=ct, language="ko", vad_model=_vad)
res = model.transcribe(audio, batch_size=8, language="ko"); T["받아쓰기"] = time.time() - t0
t1 = time.time()
am, meta = whisperx.load_align_model(language_code="ko", device=dev)
res = whisperx.align(res["segments"], am, meta, audio, dev, return_char_alignments=False); T["시간맞추기"] = time.time() - t1
t2 = time.time(); diar_ok = False
try:
    try:
        from whisperx.diarize import DiarizationPipeline
    except ImportError:
        DiarizationPipeline = whisperx.DiarizationPipeline
    try: dp = DiarizationPipeline(model_name="pyannote/speaker-diarization-3.1", use_auth_token=tok, device=dev)
    except TypeError: dp = DiarizationPipeline(model_name="pyannote/speaker-diarization-3.1", token=tok, device=dev)
    dz = dp(audio, min_speakers=2, max_speakers=2)
    res = whisperx.assign_word_speakers(dz, res); diar_ok = True
except Exception as ex:
    print("diarization failed:", type(ex).__name__, str(ex).replace(tok or "#", "***")[:300])
T["화자구분"] = time.time() - t2
words = []
for sg in res["segments"]:
    for w in sg.get("words", []):
        if "start" not in w: continue
        o = to_orig(w["start"])
        if o is None: continue
        words.append(dict(t=round(o, 2), e=round(o + w["end"] - w["start"], 2), w=w["word"], spk=w.get("speaker")))
segs = [dict(t=round(to_orig(s["start"]) or -1, 2), text=s["text"].strip(), spk=s.get("speaker")) for s in res["segments"]]
# speaker label -> name: single global mapping chosen to maximise agreement (2 labels, 2 names)
labels = sorted({w["spk"] for w in words if w["spk"]})
def pred(s, e):
    c = {}
    for w in words:
        if w["spk"] and w["t"] < e + 0.2 and w["e"] > s - 0.2: c[w["spk"]] = c.get(w["spk"], 0) + 1
    return max(c, key=c.get) if c else None
P = [pred(s, e) for s, e, _, _ in GT]
best = None
if len(labels) >= 2:
    import itertools
    for a, b in itertools.permutations(labels, 2):
        mp = {a: "녕이", b: "짱우"}; sc = sum(mp.get(p) == g[2] for p, g in zip(P, GT))
        if best is None or sc > best[0]: best = (sc, mp)
mp = best[1] if best else {}
rows = []
for (s, e, spk, tag), p in zip(GT, P):
    near = [w for w in words if s - 1.0 <= w["t"] <= s + 1.0]
    st = min(near, key=lambda w: abs(w["t"] - s))["t"] if near else None
    rows.append(dict(s=s, spk=spk, tag=tag, pred=mp.get(p), dt=None if st is None else round(st - s, 2)))
norm = lambda x: re.sub(r"[^가-힣a-z]", "", x.lower())
fakes = []
for t, ph in FAKE:
    txt = norm("".join(w["w"] for w in words if t - 1.5 <= w["t"] <= t + 1.5))
    fakes.append(dict(t=t, phrase=ph, made=ph in txt, heard=txt[:30]))
json.dump(dict(rows=rows, fakes=fakes, segs=segs, words=words, times=T, diar=diar_ok, mapping=mp), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
ok = lambda r: r["pred"] == r["spk"]
cat = lambda f: [r for r in rows if f(r)]
print(f"화자 전체 {sum(map(ok, rows))}/{len(rows)} | 보통 {sum(map(ok, cat(lambda r: not r['tag'])))}/{len(cat(lambda r: not r['tag']))} | 흉내 {sum(map(ok, cat(lambda r: r['tag']=='흉내')))}/3 | 웃음 {sum(map(ok, cat(lambda r: r['tag']=='웃음')))}/2 | 음악 {sum(map(ok, cat(lambda r: r['tag']=='음악')))}/2")
dts = [r["dt"] for r in rows if r["dt"] is not None]
print(f"시작 ±0.3초 {sum(abs(d) <= 0.3 for d in dts)}/{len(rows)} (단어 못 찾음 {len(rows) - len(dts)})")
print("없던 말 만듦", sum(f["made"] for f in fakes), "/", len(fakes), [f["phrase"] for f in fakes if f["made"]])
print("걸린 시간", {k: round(v, 1) for k, v in T.items()})
for r in rows: print(f"{r['s']:8.1f} {r['spk']} {r['tag']:2s} → {r['pred']} dt={r['dt']}")
