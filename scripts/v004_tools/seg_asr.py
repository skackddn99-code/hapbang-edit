import os, sys, glob, site
for sp in site.getsitepackages():
    for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")) + glob.glob(os.path.join(sp, "Lib", "site-packages", "nvidia", "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import numpy as np, wave
from faster_whisper import WhisperModel
m = WhisperModel(os.path.expanduser("~/.cache/whisper-large-v3"), device="cuda", compute_type="float16")
w = wave.open(sys.argv[1]); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; off = float(sys.argv[2])
for pair in sys.argv[3:]:
    s, e = map(float, pair.split("-"))
    seg = a[int((s - off) * 16000):int((e - off) * 16000)]
    r, _ = m.transcribe(seg, language="ko", vad_filter=False, condition_on_previous_text=False, temperature=0)
    print(pair, "|", " ".join(x.text.strip() for x in r))
