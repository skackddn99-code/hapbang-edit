"""B test: Qwen3-ForcedAligner-0.6B on one timeline section. Writes only to 06_build/시험_qwen_align/.
usage: gpu-align python qwen_align_test.py A B"""
import json, re, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch
from qwen_asr import Qwen3ForcedAligner
A, Bt = float(sys.argv[1]), float(sys.argv[2])
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); O = E / "06_build"; OUT = O / "시험_qwen_align"
S = json.load(open(O / "subs.json", encoding="utf-8")); C = json.load(open(O / "clips.json", encoding="utf-8"))
sr = 16000; WAV = str(E / "00_audio/mic.wav")
assert sr == 16000 or True
norm = lambda t: re.sub(r"[^0-9A-Za-z가-힣]", "", t)
m = Qwen3ForcedAligner.from_pretrained("Qwen/Qwen3-ForcedAligner-0.6B", dtype=torch.bfloat16, device_map="cuda:0")
idx = [i for i, v in enumerate(S) if A <= v["s"] < Bt and v["spk"] in ("녕이", "짱우")]
home = lambda t: next(c for c in C if c["et"] - 1e-6 <= t < c["et"] + c["d"])
groups = {}
for i in idx: groups.setdefault(id(home(S[i]["s"])), (home(S[i]["s"]), []))[1].append(i)
res = {}; t0 = time.time()
for c, ii in groups.values():
    a0, a1 = max(0, c["o0"] - 0.5), c["o1"] + 0.5
    assert a1 - a0 <= 300, (a0, a1)
    src = lambda t: c["o0"] + (t - c["et"])
    ii.sort(key=lambda i: S[i]["s"])
    text = ""; spans = []
    for i in ii:
        n = norm(S[i]["text"]); spans.append((i, len(text), len(text) + len(n))); text += n + " "
    clip = sf.read(WAV, start=int(a0 * sr), stop=int(a1 * sr), dtype="float32")[0]
    if sr != 16000:
        import scipy.signal as ss; clip = ss.resample_poly(clip, 16000, sr).astype("float32")
    r = m.align(audio=(clip, 16000), text=" ".join(S[i]["text"] for i in ii), language="Korean")[0]
    # map words back to characters of the normalised concatenation
    pos = 0; flat = text.replace(" ", ""); chars = []   # per normalised char: (st, en)
    for w in r:
        for ch in norm(w.text): chars.append((w.start_time + a0, w.end_time + a0))
    off = 0; ok = len(chars) == len(flat)
    for i, c0, c1 in spans:
        k0 = c0 - text[:c0].count(" "); k1 = k0 + (c1 - c0)
        if not ok or k1 <= k0: res[i] = None; continue
        st, en = chars[k0][0], chars[k1 - 1][1]
        res[i] = {"src_s": round(st, 3), "src_e": round(en, 3), "s": round(c["et"] + st - c["o0"], 3), "e": round(c["et"] + en - c["o0"], 3)}
    print(f"clip o0={c['o0']:.1f} len={a1-a0:.1f}s lines={len(ii)} chars ok={ok} ({len(chars)}/{len(flat)})", flush=True)
print("align time", round(time.time() - t0, 1), "s")
B = json.loads(json.dumps(S))
for i in idx:
    r = res.get(i)
    if not r: continue
    c = home(S[i]["s"]); s = max(c["et"] + 0.03, r["s"] - 0.1); e = max(r["e"] + 0.15, s + 0.3)
    B[i]["s"], B[i]["e"], B[i]["onset"] = round(s, 2), round(e, 2), "qwen"
json.dump(B, open(OUT / "subs_B.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"section": [A, Bt], "lines": {str(i): res.get(i) for i in idx}}, open(OUT / "qwen_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT)
