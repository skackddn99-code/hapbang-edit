import os, glob, json, re, soundfile as sf
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")): os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
m = WhisperModel("C:/Users/YOU/.cache/whisper-large-v3", device="cuda", compute_type="float16")
D = json.load(open("asr_compare.json", encoding="utf-8"))
A, sr = sf.read("mic16k.wav", dtype="float32")
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
def run(s, e, pad=0.3):
    x = A[int(max(0, s - pad) * sr):int((e + pad) * sr)]
    segs, _ = m.transcribe(x, language="ko", vad_filter=False, beam_size=5, condition_on_previous_text=False, no_speech_threshold=0.6)
    return norm("".join(s.text for s in segs))
for r in D["rows"]:
    e = r.get("e") or r["s"] + max(0.8, len(norm(r["truth"])) * 0.2)
    r["seg"] = run(r["s"], e)
for z in D["none_never_said"]:
    z["seg"] = run(z["s"], z["s"] + 1.5)
json.dump(D, open("asr_compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done")
