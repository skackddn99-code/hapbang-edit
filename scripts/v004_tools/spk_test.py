import json, subprocess, sys, io, os, numpy as np, torch, torchaudio, warnings
warnings.filterwarnings("ignore")
MKV = "C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"
def load(s, e):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{s:.2f}", "-t", f"{e - s:.2f}", "-i", MKV, "-map", "0:a:1",
                        "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
def pitch(a):
    # YIN-lite per 40 ms frame; keep voiced frames with clear periodicity, return median f0
    fr, hop, out = 640, 320, []
    for i in range(0, len(a) - fr, hop):
        x = a[i:i + fr]
        if np.sqrt(np.mean(x ** 2)) < 0.01: continue
        x = x - x.mean(); ac = np.correlate(x, x, "full")[fr - 1:]
        lo, hi = 16000 // 400, 16000 // 70
        k = lo + np.argmax(ac[lo:hi]); 
        if ac[k] / (ac[0] + 1e-9) > 0.5: out.append(16000 / k)
    return (float(np.median(out)), len(out)) if out else (None, 0)
GT = [(122.3, 123.8, "짱우", ""), (142.4, 144.4, "녕이", ""), (153.9, 156.1, "짱우", "흉내"), (156.4, 157.4, "녕이", ""), (157.6, 158.9, "짱우", ""),
      (159.5, 160.8, "녕이", ""), (448.8, 449.45, "녕이", "음악"), (449.7, 450.4, "짱우", "음악"), (1113.1, 1113.7, "짱우", ""), (1114.6, 1116.0, "짱우", ""),
      (1116.9, 1118.5, "짱우", "웃음"), (1125.2, 1126.0, "녕이", "흐엇"), (1127.1, 1128.9, "짱우", ""), (1131.0, 1132.5, "짱우", ""), (1133.2, 1134.3, "녕이", ""),
      (1134.45, 1135.3, "짱우", ""), (1371.2, 1373.8, "녕이", ""), (8294.3, 8296.8, "녕이", ""), (8296.9, 8298.0, "녕이", ""), (8298.1, 8299.1, "녕이", "")]
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy
enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.expanduser("~/.cache/sb_ecapa"), run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
rows = []
for s, e, spk, tag in GT:
    a = load(s, e); f0, nv = pitch(a)
    emb = enc.encode_batch(torch.tensor(a)[None]).squeeze().cpu().numpy(); emb /= np.linalg.norm(emb)
    rows.append(dict(s=s, spk=spk, tag=tag, f0=f0, nv=nv, emb=emb))
ok_p = ok_e = 0
for i, r in enumerate(rows):
    pp = None if r["f0"] is None else ("녕이" if r["f0"] >= 165 else "짱우")
    cen = {k: np.mean([x["emb"] for j, x in enumerate(rows) if j != i and x["spk"] == k], 0) for k in ("녕이", "짱우")}
    sc = {k: float(r["emb"] @ (v / np.linalg.norm(v))) for k, v in cen.items()}
    pe = max(sc, key=sc.get)
    ok_p += pp == r["spk"]; ok_e += pe == r["spk"]
    print(f"{r['s']:8.1f} {r['spk']} {r['tag']:3s} f0={r['f0'] and round(r['f0'])} ({r['nv']}) 높낮이→{pp} {'O' if pp == r['spk'] else 'X'} | ECAPA→{pe} {'O' if pe == r['spk'] else 'X'} (녕 {sc['녕이']:.2f} 짱 {sc['짱우']:.2f})")
print(f"높낮이 {ok_p}/{len(rows)}  ECAPA(하나 빼고 맞히기) {ok_e}/{len(rows)}")
