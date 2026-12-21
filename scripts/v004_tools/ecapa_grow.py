"""How ECAPA speaker accuracy grows with the number of user-confirmed voice samples (5/10/19 of the 20 confirmed lines).
Random draws (both speakers present in the samples), the rest are scored. Also a 'margin' rule: decide only when the
score gap >= threshold, else send to the table — reports accuracy on decided lines and how many go to the table."""
import os, sys, json, random, numpy as np, torch, warnings
warnings.filterwarnings("ignore")
import soundfile as sf
SP = os.path.join(os.path.dirname(__file__), "..")
A, sr = sf.read(os.path.join(SP, "mic16k.wav"), dtype="float32")
GT = [(122.3, 123.8, "짱우"), (142.4, 144.4, "녕이"), (153.9, 156.1, "짱우"), (156.4, 157.4, "녕이"), (157.6, 158.9, "짱우"), (159.5, 160.8, "녕이"),
      (448.8, 449.45, "녕이"), (449.7, 450.4, "짱우"), (1113.1, 1113.7, "짱우"), (1114.6, 1116.0, "짱우"), (1116.9, 1118.5, "짱우"), (1125.2, 1126.0, "녕이"),
      (1127.1, 1128.9, "짱우"), (1131.0, 1132.5, "짱우"), (1133.2, 1134.3, "녕이"), (1134.45, 1135.3, "짱우"), (1371.2, 1373.8, "녕이"), (8294.3, 8296.8, "녕이"),
      (8296.9, 8298.0, "녕이"), (8298.1, 8299.1, "녕이")]
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy
enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.expanduser("~/.cache/sb_ecapa"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
def emb(s, e):
    a = A[int(s * sr):int(e * sr)]
    v = enc.encode_batch(torch.tensor(a)[None]).squeeze().cpu().numpy(); return v / np.linalg.norm(v)
X = [emb(s, e) for s, e, _ in GT]; Y = [g for _, _, g in GT]
random.seed(0)
for n in (5, 10, 19):
    acc, dec, dec_ok = [], [], []
    for _ in range(400):
        while True:
            tr = random.sample(range(20), n)
            if len({Y[i] for i in tr}) == 2: break
        cen = {k: np.mean([X[i] for i in tr if Y[i] == k], 0) for k in ("녕이", "짱우")}
        cen = {k: v / np.linalg.norm(v) for k, v in cen.items()}
        for i in set(range(20)) - set(tr):
            sc = {k: float(X[i] @ v) for k, v in cen.items()}; p = max(sc, key=sc.get); gap = abs(sc["녕이"] - sc["짱우"])
            acc.append(p == Y[i])
            if gap >= 0.08: dec.append(1); dec_ok.append(p == Y[i])
            else: dec.append(0)
    print(f"견본 {n:2d}줄: 정답률 {np.mean(acc)*100:.0f}% | 점수 차 0.08 이상만 자동: 자동 {np.mean(dec)*100:.0f}% 줄, 그중 정답 {np.mean(dec_ok)*100:.0f}%")
