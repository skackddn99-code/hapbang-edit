import os, glob, soundfile as sf
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
m = WhisperModel("C:/Users/YOU/.cache/whisper-large-v3", device="cuda", compute_type="float16")
A, sr = sf.read("mic16k.wav", dtype="float32")
for a, b in [(3531.5, 3541.0), (3567.5, 3575.0), (3581.5, 3601.0), (3545.5, 3565.0), (1138.5, 1144.5)]:
    segs, _ = m.transcribe(A[int(a*sr):int(b*sr)], language="ko", word_timestamps=True, vad_filter=True, beam_size=5, condition_on_previous_text=False)
    print("==", a, b)
    for s in segs: print("  " + " ".join(f"{a+w.start:.1f}{w.word}" for w in s.words))
