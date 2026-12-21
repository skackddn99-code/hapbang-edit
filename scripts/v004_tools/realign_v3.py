"""Re-time every main-video subtitle line to Whisper large-v3 words (user 2026-12-13 '자막 먼저 맞춰줘'). Text is never changed.
For each line: Whisper on [s-2, e+2] of the mic track, character alignment of the line's text to the word sequence,
start = first matched word (refined to the loudness onset inside that word), end = last matched word end.
usage: py -3.12 -I -X utf8 realign_v3.py <edit_dir>      out: 06_build/onsets_v3.json {key: {s, e, r, how}}"""
import json, re, sys, os, glob, difflib, importlib.util as _u
for _b in glob.glob(os.path.join(list(_u.find_spec("nvidia").submodule_search_locations)[0], "*", "bin")):
    os.add_dll_directory(_b); os.environ["PATH"] = _b + os.pathsep + os.environ["PATH"]
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
E = Path(sys.argv[1]); O = E / "06_build"
y, SR = sf.read(str(E / "00_audio/mic.wav"), dtype="float32")
if y.ndim > 1: y = y.mean(1)
if SR != 16000:
    import scipy.signal as ss; y = ss.resample_poly(y, 16000, SR).astype(np.float32); SR = 16000
I = json.load(open(O / "items_aligned.json", encoding="utf-8")); C = json.load(open(O / "clips.json", encoding="utf-8"))
n = lambda t: re.sub(r"\([^)]*\)|×\d+", "", t); nc = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", n(t))
key = lambda it: f"{it.get('s_raw', it['s']):.2f}|{re.sub(r'[^가-힣a-zA-Z0-9]', '', it['text'])[:12]}"
inmain = lambda it: any(c["o0"] - 0.5 <= it["s"] < c["o1"] or (it["s"] < c["o0"] < it["e"]) for c in C)
m = WhisperModel(str(Path.home() / ".cache/whisper-large-v3"), device="cuda", compute_type="float16")
def env(t0, t1):
    s = y[int(max(0, t0) * SR):int(t1 * SR)]; h = int(0.02 * SR); k = len(s) // h
    return 20 * np.log10(np.sqrt((s[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9) if k else np.array([])
def onset_in(w0s, w0e):
    """real voice start inside the first matched word: Whisper often stretches a first word back over the silence before it."""
    if w0e - w0s <= 0.45: return w0s                              # short word: Whisper start is fine
    e = env(w0s, w0e); ctx = env(max(0, w0s - 1.0), w0e)
    if len(e) < 5: return w0s
    fl = np.percentile(ctx, 20); pk = e.max()
    if pk - fl < 6: return w0s
    idx = [i for i in range(len(e)) if e[i] > fl + 0.45 * (pk - fl)]
    return w0s + idx[0] * 0.02 if idx else w0s
OUT = {}
todo = [it for it in I if inmain(it) and nc(it["text"])]
for k_, it in enumerate(todo):
    a, b = max(0, it["s"] - 2.0), it["e"] + 2.0
    seg, _ = m.transcribe(y[int(a * SR):int(b * SR)], language="ko", word_timestamps=True, vad_filter=False, beam_size=5, temperature=0,
                          condition_on_previous_text=False)
    W = [(a + w.start, a + w.end, w.word) for s in seg for w in s.words]
    chars, owner = "", []
    for i, w in enumerate(W):
        c = nc(w[2]); chars += c; owner += [i] * len(c)
    tgt = nc(it["text"]); sm = difflib.SequenceMatcher(None, tgt, chars, autojunk=False)
    blocks = [bl for bl in sm.get_matching_blocks() if bl.size >= 2 or (bl.size == 1 and len(tgt) <= 3)]
    got = sum(bl.size for bl in blocks); r = got / max(1, len(tgt))
    if not blocks or r < 0.5:
        OUT[key(it)] = dict(s=None, e=None, r=round(r, 2), how="not found", old_s=it["s"], old_e=it["e"], id=it.get("id"), text=it["text"]); continue
    w0, w1 = W[owner[blocks[0].b]], W[owner[blocks[-1].b + blocks[-1].size - 1]]
    s1 = onset_in(w0[0], w0[1]); e1 = w1[1]
    if e1 - s1 > 2 * (it["e"] - it["s"]) + 2.0 or abs(s1 - it["s"]) > 3.0:      # matched pieces of two different lines
        OUT[key(it)] = dict(s=None, e=None, r=round(r, 2), how=f"span suspicious {w0[2].strip()}~{w1[2].strip()} {s1:.2f}-{e1:.2f}", old_s=it["s"], old_e=it["e"], id=it.get("id"), text=it["text"]); continue
    OUT[key(it)] = dict(s=round(s1, 2), e=round(max(e1, s1 + 0.3), 2), r=round(r, 2), how=f"whisper-v3 {w0[2].strip()}~{w1[2].strip()}",
                        old_s=it["s"], old_e=it["e"], id=it.get("id"), text=it["text"])
    if k_ % 50 == 0: print(k_, len(todo), flush=True)
json.dump(OUT, open(O / "onsets_v3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("done", len(OUT), "found", sum(1 for v in OUT.values() if v["s"] is not None))
