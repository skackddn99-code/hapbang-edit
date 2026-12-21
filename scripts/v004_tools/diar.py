"""Word-level speaker labels (짱우 / 녕이) with ECAPA speaker embeddings + 2-cluster, labelled by pitch.
usage: py -3.12 diar.py <edit_dir>        (needs torch, speechbrain, sklearn)
in : 00_audio/mic.wav, 01_asr_mic/words.json, 05_build/map.json
out: 05_build/words_spk.json  [[start,end,word,speaker,confidence]] in ORIGINAL time
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy
from sklearn.cluster import KMeans
from scipy.signal import butter, sosfiltfilt

E = Path(sys.argv[1]); O = E / "05_build"
x, sr = sf.read(E / "00_audio/mic.wav", dtype="float32")
words = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
offs = json.load(open(O / "map.json", encoding="utf-8"))
W = [w for w in words if any(m["src0"] <= w[0] < m["src1"] for m in offs)]
print("words", len(W), flush=True)

enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb",
                                     savedir=str(Path.home() / ".cache/speechbrain/ecapa"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
sos = butter(4, [70, 900], btype="band", fs=sr, output="sos")

def f0(y):
    if len(y) < 800: return None
    y = sosfiltfilt(sos, y); FR, HOP = int(.04 * sr), int(.01 * sr); lo, hi = sr // 400, sr // 75; out = []
    r = np.sqrt(np.mean(y ** 2) + 1e-12)
    for i in range(0, len(y) - FR, HOP):
        f = y[i:i + FR] - y[i:i + FR].mean()
        if np.sqrt(np.mean(f ** 2)) < .6 * r: continue
        ac = np.correlate(f, f, "full")[FR - 1:]
        if ac[0] <= 0: continue
        ac /= ac[0]; k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > .5: out.append(sr / k)
    return float(np.median(out)) if len(out) >= 3 else None

embs, f0s = [], []
B = []
for i, (w0, w1, w) in enumerate(W):
    c = (w0 + w1) / 2; half = max(0.6, (w1 - w0) / 2 + 0.2)
    a, b = int(max(0, c - half) * sr), int((c + half) * sr)
    B.append(torch.from_numpy(x[a:b].copy()))
    f0s.append(f0(x[int(w0 * sr):int(w1 * sr)]))
    if len(B) == 64 or i == len(W) - 1:
        L = max(len(t) for t in B)
        batch = torch.stack([torch.nn.functional.pad(t, (0, L - len(t))) for t in B])
        lens = torch.tensor([len(t) / L for t in B])
        with torch.no_grad():
            e = enc.encode_batch(batch, lens).squeeze(1).numpy()
        embs.append(e); B = []
        print(f"{i + 1}/{len(W)}", flush=True)
X = np.concatenate(embs); X /= np.linalg.norm(X, axis=1, keepdims=True)
km = KMeans(n_clusters=2, n_init=10, random_state=0).fit(X)
lab = km.labels_
mp = [np.nanmedian([f for f, l in zip(f0s, lab) if l == k and f]) for k in (0, 1)]
girl = int(np.argmax(mp))
d = np.linalg.norm(X[:, None, :] - km.cluster_centers_[None], axis=2)
conf = np.abs(d[:, 0] - d[:, 1])
# smooth: majority over +-2 words when within 0.8 s
spk = []
for i in range(len(W)):
    nb = [j for j in range(max(0, i - 2), min(len(W), i + 3)) if abs(W[j][0] - W[i][0]) < 0.8]
    v = sum((1 if lab[j] == girl else -1) * conf[j] for j in nb)
    spk.append("녕이" if v > 0 else "짱우")
out = [[w[0], w[1], w[2], s, round(float(c), 3)] for w, s, c in zip(W, spk, conf)]
json.dump(out, open(O / "words_spk.json", "w", encoding="utf-8"), ensure_ascii=False)
print("cluster pitch", [round(m, 1) for m in mp], "girl cluster", girl,
      "counts", {k: spk.count(k) for k in ("짱우", "녕이")}, "low-conf", int((conf < np.percentile(conf, 15)).sum()))
