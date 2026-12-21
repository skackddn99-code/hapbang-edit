import os, sys, glob, site
for sp in site.getsitepackages():
    for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")) + glob.glob(os.path.join(sp, "Lib", "site-packages", "nvidia", "*", "bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
m = WhisperModel(os.path.expanduser("~/.cache/whisper-large-v3"), device="cuda", compute_type="float16")
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="ko", vad_filter=False)
    print(os.path.basename(f), "|", " ".join(s.text.strip() for s in segs))
