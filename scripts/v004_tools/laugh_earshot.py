"""v004 완성본4 웃음 후보: CLAP(이어샷 find) + AST(AudioSet Laughter) + 목소리 높낮이로 화자 추정.
usage: python score_laugh.py  (D:/AI/laugh 에서, earshot venv 로)
"""
import json, numpy as np, librosa, torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification

M = 'MIT/ast-finetuned-audioset-10-10-0.4593'
fe = ASTFeatureExtractor.from_pretrained(M, revision='f826b80')
model = ASTForAudioClassification.from_pretrained(M, revision='f826b80').eval()
torch.set_num_threads(8)
lab = model.config.id2label
LAUGH = [i for i, n in lab.items() if n in ('Laughter', 'Giggle', 'Chuckle, chortle', 'Belly laugh', 'Snicker', 'Baby laughter')]

y, sr = librosa.load('mic_v4.wav', sr=16000, mono=True)
dur = len(y) / sr
W, H = 2.0, 1.0
rows = []
t = 0.0
batch, starts = [], []
def flush():
    if not batch: return
    x = fe(batch, sampling_rate=16000, return_tensors='pt')
    with torch.no_grad():
        p = torch.sigmoid(model(**x).logits).numpy()
    for s, pr in zip(starts, p):
        rows.append((s, float(pr[LAUGH].max()), lab[int(pr.argmax())]))
    batch.clear(); starts.clear()
while t + W <= dur + 0.01:
    batch.append(y[int(t * sr):int((t + W) * sr)]); starts.append(t)
    if len(batch) == 16: flush()
    t += H
flush()

clap = json.load(open('find_laugh.json', encoding='utf-8'))['segments']
clap_at = {round(c['start']): c['z'] for c in clap}

def f0(s, e):
    seg = y[int(s * sr):int(e * sr)]
    f, v, _ = librosa.pyin(seg, fmin=70, fmax=600, sr=sr)
    f = f[v] if v is not None else np.array([])
    return float(np.median(f)) if len(f) > 5 else None

# 후보: AST 웃음 확률 >= 0.25 이거나 CLAP 강한 후보. 붙어 있는 창은 하나로 묶음.
cand = [(s, p, top) for s, p, top in rows if p >= 0.25 or round(s) in clap_at]
merged = []
for s, p, top in cand:
    if merged and s <= merged[-1]['e']:
        m = merged[-1]; m['e'] = s + W; m['ast'] = max(m['ast'], p); m['clap'] = max(m['clap'], clap_at.get(round(s), 0))
    else:
        merged.append({'s': s, 'e': s + W, 'ast': p, 'clap': clap_at.get(round(s), 0), 'top': top})

subs = json.load(open(r'C:/Users/YOU/Desktop/녹화파일/편집/06_build/subs.json', encoding='utf-8'))
out = []
for m in merged:
    hz = f0(m['s'], m['e'])
    who = '?' if hz is None else ('녕이' if hz >= 185 else '짱우')
    conf = '높음' if m['ast'] >= 0.5 else ('중간' if m['ast'] >= 0.25 or m['clap'] >= 3.5 else '낮음')
    sub = next((x['text'] for x in subs if x['s'] - 0.5 <= m['s'] <= x['e'] + 0.5), '')
    out.append({**m, 'f0': hz, 'who': who, 'conf': conf, 'sub': sub})
json.dump(out, open('laugh_candidates.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'candidates;', sum(o['conf'] == '높음' for o in out), 'high,', sum(o['conf'] == '중간' for o in out), 'mid')
