"""Speech separation test: split each confirmed line (mic track) into 2 sources, keep the louder one, then judge the speaker
with pitch and ECAPA (leave-one-out centroids) on that cleaner source. Separation alone cannot name a speaker (output order
is arbitrary per call), so this measures whether cleaner audio helps the existing judges.
usage: py -3.12 sep_test.py sepformer   |   <clearvoice venv> sep_test.py mossformer"""
import os, sys, time, json, numpy as np, torch, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))
import soundfile as sf
from spk_common import pitch
SP = os.path.join(os.path.dirname(__file__), "..")
A, sr = sf.read(os.path.join(SP, "mic16k.wav"), dtype="float32")
GT = [(122.3, 123.8, "짱우", ""), (142.4, 144.4, "녕이", ""), (153.9, 156.1, "짱우", "흉내"), (156.4, 157.4, "녕이", "흉내"), (157.6, 158.9, "짱우", "흉내"),
      (159.5, 160.8, "녕이", ""), (448.8, 449.45, "녕이", "음악"), (449.7, 450.4, "짱우", "음악"), (1113.1, 1113.7, "짱우", ""), (1114.6, 1116.0, "짱우", ""),
      (1116.9, 1118.5, "짱우", "웃음"), (1125.2, 1126.0, "녕이", "웃음"), (1127.1, 1128.9, "짱우", ""), (1131.0, 1132.5, "짱우", ""), (1133.2, 1134.3, "녕이", ""),
      (1134.45, 1135.3, "짱우", ""), (1371.2, 1373.8, "녕이", ""), (8294.3, 8296.8, "녕이", ""), (8296.9, 8298.0, "녕이", ""), (8298.1, 8299.1, "녕이", "")]
kind = sys.argv[1]; t0 = time.time()
if kind == "sepformer":
    import torchaudio
    from speechbrain.inference.separation import SepformerSeparation
    from speechbrain.utils.fetching import LocalStrategy
    sep = SepformerSeparation.from_hparams(source="speechbrain/sepformer-wsj02mix", savedir=os.path.expanduser("~/.cache/sb_sepformer"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
    def separate(a):  # model is 8 kHz
        x = torchaudio.functional.resample(torch.tensor(a)[None], 16000, 8000)
        y = sep.separate_batch(x)[0].T  # (2, n)
        return [torchaudio.functional.resample(s[None], 8000, 16000)[0].numpy() for s in y]
else:
    from clearvoice import ClearVoice
    cv = ClearVoice(task="speech_separation", model_names=["MossFormer2_SS_16K"])
    def separate(a):
        p = os.path.join(SP, "_sep_in.wav"); sf.write(p, a, sr)
        out = cv(input_path=p, online_write=False)
        out = out[0] if isinstance(out, list) and len(out) == 2 and np.ndim(out[0]) else out
        return [np.asarray(s, np.float32).reshape(-1) for s in out]
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy
enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.expanduser("~/.cache/sb_ecapa"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
rows = []
for s, e, spk, tag in GT:
    a = A[int(s * sr):int(e * sr)]
    srcs = separate(a); dom = max(srcs, key=lambda x: float(np.sqrt(np.mean(x ** 2))))
    dom = dom / (np.abs(dom).max() + 1e-9) * np.abs(a).max()
    r = float(np.sqrt(np.mean(min(srcs, key=lambda x: float(np.mean(x ** 2))) ** 2)) / (np.sqrt(np.mean(dom ** 2)) + 1e-9))
    f0, nv = pitch(dom)
    v = enc.encode_batch(torch.tensor(dom)[None]).squeeze().cpu().numpy(); v /= np.linalg.norm(v)
    rows.append(dict(s=s, spk=spk, tag=tag, f0=f0, emb=v, ratio=round(r, 2)))
T = time.time() - t0
okp = oke = 0; out = []
for i, r in enumerate(rows):
    pp = None if r["f0"] is None else ("녕이" if r["f0"] >= 165 else "짱우")
    cen = {k: np.mean([x["emb"] for j, x in enumerate(rows) if j != i and x["spk"] == k], 0) for k in ("녕이", "짱우")}
    sc = {k: float(r["emb"] @ (c / np.linalg.norm(c))) for k, c in cen.items()}; pe = max(sc, key=sc.get)
    okp += pp == r["spk"]; oke += pe == r["spk"]; out.append(dict(s=r["s"], spk=r["spk"], tag=r["tag"], pitch=pp, ecapa=pe, ratio=r["ratio"]))
def c(key, f):
    x = [o for o in out if f(o)]; return f"{sum(o[key] == o['spk'] for o in x)}/{len(x)}"
for key in ("pitch", "ecapa"):
    print(f"[{kind}+{key}] 화자 전체 {c(key, lambda o: True)} | 보통 {c(key, lambda o: not o['tag'])} | 흉내 {c(key, lambda o: o['tag']=='흉내')} | 웃음 {c(key, lambda o: o['tag']=='웃음')} | 음악 {c(key, lambda o: o['tag']=='음악')}")
for o in out: print(f"  {o['s']:8.2f} {o['spk']} {o['tag']:2s} 높낮이→{o['pitch']} ECAPA→{o['ecapa']} 약한쪽/센쪽={o['ratio']}")
print("걸린 시간", round(T, 1))
json.dump(out, open(os.path.join(SP, f"sep_{kind}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
