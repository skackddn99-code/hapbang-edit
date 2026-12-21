"""Diarize the whole mic track (scratchpad/mic16k.wav). Works in both venvs:
  pyannote33 venv: diar_full.py p33   (speaker-diarization-3.1, pyannote 3.3)
  whisperx venv:   diar_full.py c1    (speaker-diarization-community-1, pyannote 4)
HF_TOKEN from env, never printed. -> scratchpad/diar_full_<tag>.json [[s,e,label],...]"""
import os, sys, json, time, torch, soundfile as sf
tag = sys.argv[1]; SP = os.path.join(os.path.dirname(__file__), "..")
A, sr = sf.read(os.path.join(SP, "mic16k.wav"), dtype="float32")
from pyannote.audio import Pipeline
tok = os.environ.get("HF_TOKEN"); name = "pyannote/speaker-diarization-3.1" if tag == "p33" else "pyannote/speaker-diarization-community-1"
try: pl = Pipeline.from_pretrained(name, use_auth_token=tok)
except TypeError: pl = Pipeline.from_pretrained(name, token=tok)
t0 = time.time()
dz = pl({"waveform": torch.from_numpy(A)[None], "sample_rate": sr}, min_speakers=2, max_speakers=2)
ann = getattr(dz, "speaker_diarization", dz)
turns = [[round(s.start, 2), round(s.end, 2), l] for s, _, l in ann.itertracks(yield_label=True)]
json.dump(turns, open(os.path.join(SP, f"diar_full_{tag}.json"), "w"), indent=0)
print(tag, "turns", len(turns), "secs", round(time.time() - t0))
