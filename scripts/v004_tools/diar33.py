"""pyannote 3.3 (speaker-diarization-3.1) on the same confirmed stretches; speakers attached to WhisperX words from wx_result.json.
usage: <pyannote33 venv python> diar33.py   (HF_TOKEN from env; never printed)"""
import os, sys, json, time, subprocess, itertools, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
SP = os.path.join(os.path.dirname(__file__), "..")
WIN = [(118, 165), (440, 455), (1108, 1150), (1366, 1378), (8290, 8302)]
SR = 16000; GAP = 1.0
R = json.load(open(os.path.join(SP, "wx_result.json"), encoding="utf-8"))
GT = [(r["s"], r["spk"], r["tag"]) for r in R["rows"]]
GTE = {122.3: 123.8, 142.4: 144.4, 153.9: 156.1, 156.4: 157.4, 157.6: 158.9, 159.5: 160.8, 448.8: 449.45, 449.7: 450.4, 1113.1: 1113.7,
       1114.6: 1116.0, 1116.9: 1118.5, 1125.2: 1126.0, 1127.1: 1128.9, 1131.0: 1132.5, 1133.2: 1134.3, 1134.45: 1135.3, 1371.2: 1373.8,
       8294.3: 8296.8, 8296.9: 8298.0, 8298.1: 8299.1}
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
import torch
from pyannote.audio import Pipeline
tok = os.environ.get("HF_TOKEN"); t0 = time.time()
try:
    pl = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=tok)
except Exception as ex:
    print("load failed:", type(ex).__name__, str(ex).replace(tok or "#", "***")[:300]); sys.exit(1)
dz = pl({"waveform": torch.from_numpy(audio)[None], "sample_rate": SR}, min_speakers=2, max_speakers=2)
T = time.time() - t0
turns = []
for seg, _, lab in dz.itertracks(yield_label=True):
    a, b = to_orig(seg.start), to_orig(seg.end)
    if a is not None and b is not None: turns.append((a, b, lab))
def pred(s, e):  # label with most overlap over the line span (turn-based, independent of word finding)
    c = {}
    for a, b, lab in turns:
        ov = min(b, e) - max(a, s)
        if ov > 0: c[lab] = c.get(lab, 0) + ov
    return max(c, key=c.get) if c else None
P = [pred(s, GTE[s]) for s, _, _ in GT]
labels = sorted({t[2] for t in turns}); best = (0, {})
for a, b in itertools.permutations(labels, 2):
    mp = {a: "녕이", b: "짱우"}; sc = sum(mp.get(p) == g[1] for p, g in zip(P, GT))
    if sc > best[0]: best = (sc, mp)
mp = best[1]
rows = [dict(s=s, spk=spk, tag=tag, pred=mp.get(p)) for (s, spk, tag), p in zip(GT, P)]
json.dump(dict(rows=rows, turns=turns, mapping=mp, secs=T), open(os.path.join(SP, "diar33_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
ok = lambda r: r["pred"] == r["spk"]
def c(f):
    x = [r for r in rows if f(r)]; return f"{sum(map(ok, x))}/{len(x)}"
print(f"화자 전체 {c(lambda r: True)} | 보통 {c(lambda r: not r['tag'])} | 흉내 {c(lambda r: r['tag']=='흉내')} | 웃음 {c(lambda r: r['tag']=='웃음')} | 음악 {c(lambda r: r['tag']=='음악')}")
print("labels", labels, "turns", len(turns), "걸린 시간", round(T, 1))
for r in rows: print(f"{r['s']:8.2f} {r['spk']} {r['tag']:2s} → {r['pred']}")
