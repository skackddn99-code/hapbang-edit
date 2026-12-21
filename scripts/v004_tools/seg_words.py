import sys, os, glob, soundfile as sf
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
m = WhisperModel(r"C:/Users/YOU/.cache/whisper-large-v3", device="cuda", compute_type="float16")
for a, b in [(474.5, 481.0), (437.0, 446.5)]:
    x, sr = sf.read("mic16k.wav", start=int(a*16000), stop=int(b*16000), dtype="float32")
    segs, _ = m.transcribe(x, language="ko", word_timestamps=True, vad_filter=False, beam_size=5)
    print("==", a, b)
    for s in segs:
        print(" ".join(f"{a+w.start:.2f}{w.word}" for w in s.words))
