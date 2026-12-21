import os, sys, glob, site
for sp in site.getsitepackages():
    for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")) + glob.glob(os.path.join(sp, "Lib", "site-packages", "nvidia", "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
m = WhisperModel(os.path.expanduser("~/.cache/whisper-large-v3"), device="cuda", compute_type="float16")
off = float(sys.argv[2])
segs, _ = m.transcribe(sys.argv[1], language="ko", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
for s in segs:
    for w in s.words: print(f"{off + w.start:7.2f} {off + w.end:7.2f} {w.word}")
