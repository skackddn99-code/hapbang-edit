"""Word start times for the whole mic track (scratchpad/mic16k.wav).
  whisperx venv: words_full.py wx            -> scratchpad/words_full_wx.json
  stablets venv: words_full.py st [model] [tag] -> scratchpad/words_full_<tag>.json
Each: [[start, end, word], ...] in original-recording seconds."""
import os, sys, json, time, glob
for d in glob.glob("C:/Users/YOU/AppData/Local/Programs/Python/Python312/Lib/site-packages/nvidia/*/bin") + glob.glob(os.path.expandvars("%APPDATA%/Python/Python312/site-packages/nvidia/*/bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf
SP = os.path.join(os.path.dirname(__file__), "..")
A, sr = sf.read(os.path.join(SP, "mic16k.wav"), dtype="float32")
mode = sys.argv[1]; t0 = time.time(); W = []
if mode == "wx":
    import torch, whisperx
    from whisperx.vads import Pyannote as PV
    vad = PV(torch.device("cpu"), token=None, chunk_size=30, vad_onset=0.5, vad_offset=0.363)
    m = whisperx.load_model("C:/Users/YOU/.cache/whisper-large-v3", "cuda", compute_type="float16", language="ko", vad_model=vad)
    r = m.transcribe(A, batch_size=8, language="ko"); print("asr", round(time.time() - t0)); sys.stdout.flush()
    am, meta = whisperx.load_align_model(language_code="ko", device="cpu")
    r = whisperx.align(r["segments"], am, meta, A, "cpu", return_char_alignments=False)
    for sg in r["segments"]:
        for w in sg.get("words", []):
            if "start" in w: W.append([round(w["start"], 2), round(w["end"], 2), w["word"]])
    tag = "wx"
else:
    import stable_whisper
    model = sys.argv[2] if len(sys.argv) > 2 else "C:/Users/YOU/.cache/whisper-large-v3"; tag = sys.argv[3] if len(sys.argv) > 3 else "st"
    m = stable_whisper.load_faster_whisper(model, device="cuda", compute_type="float16")
    tr = getattr(m, "transcribe_stable", None) or m.transcribe
    r = tr(A, language="ko", word_timestamps=True, vad=False, regroup=True)
    for sg in r.segments:
        for w in (sg.words or []): W.append([round(w.start, 2), round(w.end, 2), w.word])
json.dump(W, open(os.path.join(SP, f"words_full_{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(tag, "words", len(W), "secs", round(time.time() - t0))
