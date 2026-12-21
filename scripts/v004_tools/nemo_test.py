"""NVIDIA Nemotron-3-Diarization (OpenMDW-1.1) via transformers, on the same concatenated confirmed stretches (mic track).
Scoring identical to diar33.py (line span overlap, single best label->name mapping). usage: <stablets venv python> nemo_test.py"""
import os, sys, json, time, itertools, numpy as np
import soundfile as sf
SP = os.path.join(os.path.dirname(__file__), "..")
A, sr = sf.read(os.path.join(SP, "mic16k.wav"), dtype="float32")
GT = [(g["s"], g["e"], g["spk"], g.get("tag", "")) for g in json.load(open("C:/Users/YOU/Desktop/녹화파일/편집/06_build/gt_confirmed.json", encoding="utf-8"))]  # 사용자 확인 줄 전부
WIN = []
for _s, _e, *_ in sorted(GT):
    if WIN and _s - 4 <= WIN[-1][1]: WIN[-1] = (WIN[-1][0], max(WIN[-1][1], _e + 4))
    else: WIN.append((_s - 4, _e + 4))
GAP = 1.0
parts, offs, pos = [], [], 0.0
for s, e in WIN:
    a = A[int(s * sr):int(e * sr)]; parts += [a, np.zeros(int(GAP * sr), np.float32)]; offs.append((pos, pos + len(a) / sr, s)); pos += len(a) / sr + GAP
audio = np.concatenate(parts)
def to_orig(t):
    for a, b, s in offs:
        if a - 0.5 <= t <= b + 0.5: return s + t - a
    return None
def score(turns, name):
    def pred(s, e):
        c = {}
        for a, b, lab in turns:
            ov = min(b, e) - max(a, s)
            if ov > 0: c[lab] = c.get(lab, 0) + ov
        return max(c, key=c.get) if c else None
    P = [pred(s, e) for s, e, _, _ in GT]
    labels = sorted({t[2] for t in turns}); best = (-1, {})
    for a, b in itertools.permutations(labels, 2):
        mp = {a: "녕이", b: "짱우"}; sc = sum(mp.get(p) == g[2] for p, g in zip(P, GT))
        if sc > best[0]: best = (sc, mp)
    rows = [dict(s=s, spk=spk, tag=tag, pred=best[1].get(p), raw=p) for (s, e, spk, tag), p in zip(GT, P)]
    ok = lambda r: r["pred"] == r["spk"]
    def c(f):
        x = [r for r in rows if f(r)]; return f"{sum(map(ok, x))}/{len(x)}"
    print(f"[{name}] 화자 전체 {c(lambda r: True)} | 보통 {c(lambda r: not r['tag'])} | 흉내 {c(lambda r: r['tag']=='흉내')} | 웃음 {c(lambda r: r['tag']=='웃음')} | 음악 {c(lambda r: r['tag']=='음악')} | labels {labels}")
    for r in rows: print(f"  {r['s']:8.2f} {r['spk']} {r['tag']:2s} → {r['pred']} ({r['raw']})")
    return rows
if __name__ == "__main__":
    import torch
    from transformers import AutoModelForAudioFrameClassification, AutoProcessor
    t0 = time.time(); mid = "nvidia/Nemotron-3-Diarization"
    proc = AutoProcessor.from_pretrained(mid); model = AutoModelForAudioFrameClassification.from_pretrained(mid); model.eval()
    inp = proc(audio, sampling_rate=sr)
    with torch.inference_mode():
        logits = model(**inp).logits
    segs = proc.extract_speaker_dict(logits, inp.attention_mask)[0]
    turns = []
    for g in segs:
        a, b = to_orig(g["Start"]), to_orig(g["End"])
        if a is not None and b is not None: turns.append((a, b, f"spk{g['Speaker']}"))
    T = time.time() - t0
    rows = score(turns, "Nemotron-3-Diarization")
    print("걸린 시간", round(T, 1))
    json.dump(dict(rows=rows, turns=turns, secs=T), open(os.path.join(SP, "nemo_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
