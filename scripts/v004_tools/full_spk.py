"""Pitch + ECAPA speaker guess for every unconfirmed v004 line (count-only; nothing in 06_build is changed).
Also writes the full mic track to scratchpad/mic16k.wav for the diarization runs.
usage: py -3.12 full_spk.py  -> scratchpad/full_spk.json"""
import json, subprocess, os, numpy as np, torch, warnings
warnings.filterwarnings("ignore")
MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build"
SP = os.path.join(os.path.dirname(__file__), "..")
WAV = os.path.join(SP, "mic16k.wav")
if not os.path.exists(WAV):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", MKV, "-map", "0:a:1", "-ac", "1", "-ar", "16000", WAV], check=True)
import soundfile as sf
A, sr = sf.read(WAV, dtype="float32")
seg = lambda s, e: A[int(max(0, s) * sr):int(e * sr)]
from spk_common import pitch
items = json.load(open(f"{B}/items_aligned.json", encoding="utf-8"))
gem = json.load(open(f"{B}/gem_only.json", encoding="utf-8"))
E = {round(x["s"], 2): x["e"] for x in items}
todo = [x for x in gem if not x["user_ok"]]
GT = [(122.3, 123.8, "짱우"), (142.4, 144.4, "녕이"), (153.9, 156.1, "짱우"), (156.4, 157.4, "녕이"), (157.6, 158.9, "짱우"), (159.5, 160.8, "녕이"),
      (448.8, 449.45, "녕이"), (449.7, 450.4, "짱우"), (1113.1, 1113.7, "짱우"), (1114.6, 1116.0, "짱우"), (1116.9, 1118.5, "짱우"), (1125.2, 1126.0, "녕이"),
      (1127.1, 1128.9, "짱우"), (1131.0, 1132.5, "짱우"), (1133.2, 1134.3, "녕이"), (1134.45, 1135.3, "짱우"), (1371.2, 1373.8, "녕이"), (8294.3, 8296.8, "녕이"),
      (8296.9, 8298.0, "녕이"), (8298.1, 8299.1, "녕이")]
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy
enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.expanduser("~/.cache/sb_ecapa"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
def emb(a):
    if len(a) < sr * 0.3: a = np.pad(a, (0, int(sr * 0.3) - len(a)))
    v = enc.encode_batch(torch.tensor(a)[None]).squeeze().cpu().numpy(); return v / np.linalg.norm(v)
cen = {}
for k in ("녕이", "짱우"):
    v = np.mean([emb(seg(s, e)) for s, e, g in GT if g == k], 0); cen[k] = v / np.linalg.norm(v)
out = []
for x in todo:
    s = x["s"]; e = E[round(s, 2)]; a = seg(s, e)
    f0, nv = pitch(a)
    v = emb(a); sc = {k: float(v @ c) for k, c in cen.items()}
    out.append(dict(s=s, e=e, gem=x["spk"], text=x["text"], f0=f0, nv=nv,
                    pitch=None if f0 is None else ("녕이" if f0 >= 165 else "짱우"), ecapa=max(sc, key=sc.get), margin=round(abs(sc["녕이"] - sc["짱우"]), 3)))
json.dump(out, open(os.path.join(SP, "full_spk.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("lines", len(out), "pitch none", sum(o["pitch"] is None for o in out))
