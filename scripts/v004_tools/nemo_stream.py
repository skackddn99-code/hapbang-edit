"""Nemotron-3-Diarization in streaming mode (speaker cache links chunks, so long audio keeps consistent labels).
usage: <nemotron venv> nemo_stream.py test   -> scores the 20 confirmed lines (same concat audio as nemo_test.py)
       <nemotron venv> nemo_stream.py full   -> whole mic16k.wav -> scratchpad/diar_full_nemo.json [[s,e,label],...]"""
import os, sys, json, time, torch
sys.path.insert(0, os.path.dirname(__file__))
import nemo_test as N  # loads audio, GT, to_orig, score (no model run on import)
from transformers import AutoModelForAudioFrameClassification, AutoProcessor
mode = sys.argv[1]; torch.set_num_threads(max(1, os.cpu_count() - 1))
mid = "nvidia/Nemotron-3-Diarization"
proc = AutoProcessor.from_pretrained(mid); dev = "cuda" if torch.cuda.is_available() else "cpu"
model = AutoModelForAudioFrameClassification.from_pretrained(mid).to(dev); model.eval()
proc.set_streaming_mode("low_latency")
audio = N.audio if mode == "test" else N.A
sr = proc.feature_extractor.sampling_rate
def gen():
    yield proc(audio[:proc.num_samples_first_audio_chunk], sampling_rate=sr, is_streaming=True, is_first_audio_chunk=True)
    mi = proc.num_mel_frames_per_step; st = proc.audio_chunk_start(mi)
    while (en := st + proc.num_samples_per_audio_chunk) <= audio.shape[0]:
        yield proc(audio[st:en], sampling_rate=sr, is_streaming=True, is_first_audio_chunk=False)
        mi += proc.num_mel_frames_per_step; st = proc.audio_chunk_start(mi)
    yield proc(audio[st:], sampling_rate=sr, is_streaming=True, is_first_audio_chunk=False, is_last_audio_chunk=True)
t0 = time.time(); cache, logits, n = None, [], 0
with torch.inference_mode():
    for inp in gen():
        out = model(**inp.to(dev), speaker_cache=cache); logits.append(out.logits.cpu()); cache = out.speaker_cache; n += 1
        if mode == "full" and n % 500 == 0: print("chunks", n, "secs", round(time.time() - t0), flush=True)
segs = proc.extract_speaker_dict(torch.cat(logits, 1))[0]
T = time.time() - t0
if mode == "test":
    turns = [(N.to_orig(g["Start"]), N.to_orig(g["End"]), f"spk{g['Speaker']}") for g in segs]
    turns = [t for t in turns if t[0] is not None and t[1] is not None]
    N.score(turns, "Nemotron 스트리밍"); print("추론 시간", round(T, 1), "초 /", round(len(audio) / sr), "초 소리")
else:
    turns = [[round(g["Start"], 2), round(g["End"], 2), f"spk{g['Speaker']}"] for g in segs]
    json.dump(turns, open(os.path.join(N.SP, "diar_full_nemo.json"), "w"), indent=0)
    print("full turns", len(turns), "추론 시간", round(T))
