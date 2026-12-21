"""Forced alignment of each main-video subtitle line (exact text) with Korean wav2vec2 CTC (kresnik/wav2vec2-large-xlsr-korean, local cache).
Window = around the line (old Gemini time and the Whisper-v3 match if any). Text is never changed; only start/end are measured.
usage: py -3.12 -I -X utf8 fa_v3.py <edit_dir>    in: 06_build/onsets_v3.json (Whisper pass)   out: 06_build/onsets_fa.json"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf, scipy.signal as ss, torch, torchaudio
from transformers import Wav2Vec2ForCTC
E = Path(sys.argv[1]); O = E / "06_build"
MD = "C:/Users/YOU/.cache/huggingface/hub/models--kresnik--wav2vec2-large-xlsr-korean/snapshots/629c9a3501c10ba128bf3fa1eebb12af3be03f61"
voc = json.load(open(MD + "/vocab.json", encoding="utf-8")); cfg = json.load(open(MD + "/config.json", encoding="utf-8"))
BL = cfg.get("pad_token_id", voc.get("[PAD]", voc.get("<pad>", 0))); SEP = voc.get("|")
model = Wav2Vec2ForCTC.from_pretrained(MD, local_files_only=True).eval(); torch.set_num_threads(8)
y, SR = sf.read(str(E / "00_audio/mic.wav"), dtype="float32")
if y.ndim > 1: y = y.mean(1)
if SR != 16000: y = ss.resample_poly(y, 16000, SR).astype(np.float32); SR = 16000
V = json.load(open(O / "onsets_v3.json", encoding="utf-8")); OUT = {}
clean = lambda t: re.sub(r"\([^)]*\)|×\d+", " ", t)
for k_, (k, v) in enumerate(V.items()):
    toks = []
    for ch in clean(v["text"]):
        if ch in voc: toks.append(voc[ch])
        elif ch == " " and SEP is not None and toks and toks[-1] != SEP: toks.append(SEP)
    toks = [t for i, t in enumerate(toks) if not (t == SEP and (i == 0 or i == len(toks) - 1))]
    if len([t for t in toks if t != SEP]) < 1: OUT[k] = dict(s=None, e=None, how="no syllables"); continue
    lo = [v["old_s"]] + ([v["s"]] if v["s"] is not None else []); hi = [v["old_e"]] + ([v["e"]] if v["e"] is not None else [])
    a, b = max(0, min(lo) - 1.2), max(hi) + 1.2
    x = torch.tensor(y[int(a * SR):int(b * SR)]); x = (x - x.mean()) / (x.std() + 1e-6)
    with torch.no_grad(): em = torch.log_softmax(model(x[None]).logits.float(), -1).cpu()
    st = (b - a) / em.shape[1]
    if em.shape[1] < len(toks) * 2: OUT[k] = dict(s=None, e=None, how="window too short"); continue
    ali, sc = torchaudio.functional.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=BL)
    ali, sc = ali[0].numpy(), sc[0].exp().numpy()
    fr = np.where(ali != BL)[0]
    if SEP is not None: fr = fr[ali[fr] != SEP]
    if len(fr) == 0: OUT[k] = dict(s=None, e=None, how="no frames"); continue
    s1, e1 = a + fr[0] * st, a + (fr[-1] + 1) * st
    OUT[k] = dict(s=round(s1, 2), e=round(e1, 2), score=round(float(sc[fr].mean()), 3), how="ctc-fa", win=[round(a, 2), round(b, 2)])
    if k_ % 100 == 0: print(k_, flush=True)
json.dump(OUT, open(O / "onsets_fa.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0); print("done", len(OUT), sum(1 for o in OUT.values() if o["s"] is not None))
