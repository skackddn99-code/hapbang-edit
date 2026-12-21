"""Audit subtitle sync for v004. usage: py -3.12 -I -X utf8 sync_audit.py <edit_dir>
Speech regions = energy VAD on 00_audio/mic.wav (edit timeline via plan_final.json).
Speaker reference = drift-aligned Gemini items (items_aligned_lite.json).
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
E = Path(sys.argv[1]); O = E / "06_build"; AU = E / "00_audio/mic.wav"
SR = sf.info(AU).samplerate
P = json.load(open(O / "plan_final.json", encoding="utf-8"))["segments"]
clips, t = [], 0.0
for p in P:
    d = p["src_out"] - p["src_in"]; clips.append(dict(et=t, d=d, o0=p["orig_in"], o1=p["orig_out"], cold=p.get("scene") == 0 and t < 30)); t += d
def ed(o):
    for c in clips:
        if not c["cold"] and c["o0"] <= o < c["o1"]: return c["et"] + o - c["o0"]
S = json.load(open(O / "subs.json", encoding="utf-8"))
import os
I = json.load(open(O / os.environ.get("AUDIT_ITEMS", "items_aligned.json"), encoding="utf-8"))
W = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
# VAD per clip
regs = []
for c in clips:
    y, _ = sf.read(AU, start=int(c["o0"] * SR), stop=int(c["o1"] * SR), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    n = int(0.02 * SR); k = len(y) // n
    if k < 10: continue
    db = 20 * np.log10(np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9)
    fl = np.percentile(db, 20); on = db > fl + 12
    i = 0
    while i < k:
        if on[i]:
            j = i
            while j < k and (on[j] or (j + 15 < k and on[j:j + 15].any())): j += 1
            if (j - i) * 0.02 >= 0.3:
                regs.append(dict(s=c["et"] + i * 0.02, e=c["et"] + j * 0.02, o=c["o0"] + i * 0.02, peak=float(db[i:j].max() - fl)))
            i = j
        else: i += 1
def cov(s, e, spk=None):
    return [x for x in S if x["s"] < e and x["e"] > s and (spk is None or x["spk"] == spk)]
# 1) 짱우 items (Gemini) inside the edit: subtitle present? onset offset?
JW = []
for it in I:
    if it["speaker"] != "짱우": continue
    a = ed(it["s"])
    if a is None: continue
    JW.append((a, it))
miss, early, late, ok, ex = [], [], [], 0, {"miss": [], "early": [], "late": []}
for a, it in JW:
    sub = [x for x in S if x["spk"] == "짱우" and abs(x["s"] - a) < 3.0]
    # true onset: first VAD region start within ±1.5 s of the item time
    rs = [r for r in regs if abs(r["s"] - a) < 1.5]
    onset = min(rs, key=lambda r: abs(r["s"] - a))["s"] if rs else None
    if not sub:
        miss.append((a, it["text"])); continue
    x = min(sub, key=lambda x: abs(x["s"] - a))
    if onset is None: ok += 1; continue
    dlt = x["s"] - onset
    if dlt < -0.3: early.append((a, dlt, x["text"]))
    elif dlt > 0.3: late.append((a, dlt, x["text"]))
    else: ok += 1
# 2) speech regions with no subtitle at all (any speaker) and no Gemini item nearby
items_e = [ed(it["s"]) for it in I]; items_e = [v for v in items_e if v is not None]
nosub = [r for r in regs if not cov(r["s"] - 0.3, r["e"] + 0.3) and not any(abs(v - r["s"]) < 2 for v in items_e) and r["e"] - r["s"] >= 0.5]
nosub_w = [r for r in nosub if any(r["o"] - 0.5 <= w[0] <= r["o"] + (r["e"] - r["s"]) + 0.5 for w in W)]
mm = lambda v: f"{int(v // 60)}:{v % 60:04.1f}"
print("짱우 Gemini 발화(편집 안):", len(JW))
print(" 자막 없음:", len(miss)); [print("   ", mm(a), t[:30]) for a, t in miss[:8]]
print(" 싱크 OK(±0.3s):", ok, " 이름(자막이 말보다 먼저):", len(early), " 늦음:", len(late))
print("   늦음 평균 %.2fs 중앙 %.2fs" % (np.mean([d for _, d, _ in late]) if late else 0, np.median([d for _, d, _ in late]) if late else 0))
[print("    늦음", mm(a), f"+{d:.2f}s", t[:24].replace(chr(10), " ")) for a, d, t in sorted(late, key=lambda z: -z[1])[:6]]
[print("    이름", mm(a), f"{d:.2f}s", t[:24].replace(chr(10), " ")) for a, d, t in sorted(early, key=lambda z: z[1])[:4]]
print("말소리 있는데 자막·받아쓰기 둘 다 없는 구간(0.5s+):", len(nosub), " 그중 Whisper 단어도 있는 곳:", len(nosub_w))
[print("    ", mm(r["s"]), f"{r['e'] - r['s']:.1f}s", "크기 +%.0fdB" % r["peak"], "원본", f"{int(r['o'] // 3600)}:{int(r['o'] % 3600 // 60):02d}:{int(r['o'] % 60):02d}") for r in nosub[:12]]
json.dump(dict(miss=miss, early=early, late=late, nosub=nosub), open(O / "sync_audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
