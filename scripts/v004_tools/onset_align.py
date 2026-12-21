"""Find the real speech onset of every subtitle line by re-running Whisper on a short window around it.
Global Whisper word times and Gemini drift correction both proved unreliable (user checks at v004 0:44 and 0:53).
usage: py -3.12 -I -X utf8 onset_align.py <edit_dir>
in : 06_build/items_aligned.json (needs s, s_raw, text, speaker), 00_audio/mic.wav
out: 06_build/onsets.json  {key: {"t": onset_or_null, "how": "..."}}
"""
import json, re, sys, difflib, os, glob
from pathlib import Path
import importlib.util as _u
for _b in glob.glob(os.path.join(list(_u.find_spec("nvidia").submodule_search_locations)[0], "*", "bin")):
    os.add_dll_directory(_b); os.environ["PATH"] = _b + os.pathsep + os.environ["PATH"]
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
E = Path(sys.argv[1]); O = E / "06_build"; AU = E / "00_audio/mic.wav"
SR = sf.info(AU).samplerate
I = json.load(open(O / "items_aligned.json", encoding="utf-8"))
OUT = O / "onsets.json"
done = json.load(open(OUT, encoding="utf-8")) if OUT.exists() else {}
n = lambda s: re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
def key(it): return f"{it.get('s_raw', it['s']):.2f}|{n(it['text'])[:12]}"
m = WhisperModel(str(Path.home() / ".cache/whisper-large-v3"), device="cuda", compute_type="float16")
def words_in(t0, t1):
    y, _ = sf.read(AU, start=max(0, int(t0 * SR)), stop=int(t1 * SR), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    if SR != 16000:
        idx = np.arange(0, len(y), SR / 16000); y = np.interp(idx, np.arange(len(y)), y).astype("float32")
    segs, _ = m.transcribe(y, language="ko", word_timestamps=True, vad_filter=False, beam_size=5, condition_on_previous_text=False)
    return [(t0 + w.start, n(w.word)) for s in segs for w in (s.words or []) if n(w.word)]
todo = [it for it in I if it.get("speaker") in ("짱우", "녕이") and key(it) not in done and n(it["text"].replace("(웅얼웅얼)", ""))]
print("lines", len(I), "todo", len(todo), flush=True)
for k, it in enumerate(todo):
    head = n(it["text"].replace("(웅얼웅얼)", ""))[:4]
    best = None
    for c in dict.fromkeys([round(it.get("s_raw", it["s"]), 2), round(it["s"], 2)]):
        ws = words_in(c - 3.0, c + 4.0)
        # first syllables of the line must match the start of a recognised word (or the run of words from there)
        for i, (t, w) in enumerate(ws):
            run = "".join(x for _, x in ws[i:i + 3])
            r = difflib.SequenceMatcher(None, head, run[:len(head)]).ratio()
            if r >= 0.75 and (best is None or (r, -abs(t - c)) > (best[1], -abs(best[0] - c))):
                best = (t, r, c)
    done[key(it)] = {"t": round(best[0], 2), "how": f"local-whisper r={best[1]:.2f} from {best[2]:.1f}"} if best else {"t": None, "how": "not found"}
    if k % 20 == 0:
        json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(k, flush=True)
json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
f = sum(1 for v in done.values() if v["t"] is not None)
print("onsets found", f, "/", len(done))
