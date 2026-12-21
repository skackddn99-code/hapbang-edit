"""Every audible clip edge in 06_build/clips.json: Whisper word times on mic.wav (both voices) +-3 s; marks words crossing a cut or within 0.3 s outside it (user 2026-12-20: no speech cut at cuts/transitions). Writes 06_build/wscan.txt."""
import sys, os, glob, importlib.util as _u
for _b in glob.glob(os.path.join(list(_u.find_spec("nvidia").submodule_search_locations)[0], "*", "bin")):
    os.add_dll_directory(_b); os.environ["PATH"] = _b + os.pathsep + os.environ["PATH"]
from pathlib import Path
import numpy as np, soundfile as sf
import json, subprocess
from pathlib import Path
from faster_whisper import WhisperModel
B="C:/Users/YOU/Desktop/녹화파일/편집/"; T=B+"06_build/"
C=sorted(json.load(open(B+"06_build/clips.json",encoding="utf-8")),key=lambda c:c["et"])
aud=[c for c in C if not c["gap"]]
m=WhisperModel(str(Path.home()/".cache/whisper-large-v3"),device="cuda",compute_type="float16")
def words(t0,dur=6):
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t0),"-t",str(dur),"-i",B+"00_audio/mic.wav","-ac","1","-ar","16000",T+"w.wav"],check=True)
    return [(t0+w.start,t0+w.end,w.word) for s in m.transcribe(T+"w.wav",language="ko",word_timestamps=True,vad_filter=False,condition_on_previous_text=False)[0] for w in s.words]
out=[]
for i,c in enumerate(aud):
    nxt=aud[i+1] if i+1<len(aud) else None; prv=aud[i-1] if i else None
    for side,t,skip in (("END",c["o1"],nxt and abs(nxt["o0"]-c["o1"])<0.02),("START",c["o0"],prv and abs(prv["o1"]-c["o0"])<0.02)):
        if skip: continue
        ws=words(t-3)
        if side=="END": hit=[w for w in ws if w[0]<t<w[1]-0.05 or t<=w[0]<t+0.3]
        else: hit=[w for w in ws if w[0]+0.05<t<w[1] or t-0.3<w[1]<=t]
        ctx=" ".join(f"{w[2].strip()}[{w[0]:.2f}-{w[1]:.2f}]" for w in ws if t-1.5<w[1] and w[0]<t+1.5)
        et=c["et"]+(c["d"] if side=="END" else 0)
        line=f"{side:5} et {et:7.2f} orig {t:9.2f} {'<-- 끊김? ' + ' '.join(w[2].strip() for w in hit) if hit else 'ok'} | {ctx}"
        print(line,flush=True); out.append(line)
open(T+"wscan.txt","w",encoding="utf-8").write("\n".join(out))
