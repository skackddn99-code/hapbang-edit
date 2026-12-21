"""Bake face icons (always) + reaction stickers (at edit times) into a copy of the edit source.
usage: py -3.12 -I -X utf8 bake_stickers.py <edit_dir>
in : 05_build/{source.mp4, plan_final.json, stickers.json}, 스티커/*.png
out: 05_build/source_v3.mp4
"""
import json, subprocess, sys
from pathlib import Path

import os; E = Path(sys.argv[1]); O = E / os.environ.get("OUTB", "05_build"); S = E / os.environ.get("STK", "스티커")
plan = json.load(open(O / "plan_final.json", encoding="utf-8"))["segments"]
ST = json.load(open(O / "stickers.json", encoding="utf-8"))
clips, t = [], 0.0
for p in plan:
    d = p["src_out"] - p["src_in"]; clips.append((t, d, p["src_in"])); t += d

def src_time(et):
    for t0, d, s0 in clips:
        if t0 <= et < t0 + d: return s0 + (et - t0), t0 + d - et
    return None, 0

inputs = ["-i", str(O / "source.mp4"), "-loop", "1", "-i", str(S / "녕이_자막아이콘.png"), "-loop", "1", "-i", str(S / "짱우_자막아이콘.png")]
fc = ["[1]format=rgba[g]", "[2]format=rgba[b]", "[0][g]overlay=34:868:shortest=1[v0]", "[v0][b]overlay=W-w-34:868:shortest=1[v1]"]
last, k, used = "v1", 3, 0
for s in ST:
    st, room = src_time(s["at"] + 0.05)
    if st is None: continue
    dur = min(s["dur"], room)       # never spill over a cut
    if dur < 0.6: continue
    png = S / f"{s['who']}_{s['emo']}.png"
    inputs += ["-loop", "1", "-i", str(png)]
    a, b = st, st + dur
    x = "40" if s["who"] == "녕이" else "W-w-40"
    y = f"H*0.80-h+60*max(0\\,1-(t-{a:.3f})*7)"
    fc.append(f"[{k}]scale=-1:330,format=rgba,fade=t=in:st={a:.3f}:d=0.12:alpha=1,fade=t=out:st={b - 0.18:.3f}:d=0.18:alpha=1,setpts=PTS[s{k}]")
    fc.append(f"[{last}][s{k}]overlay=x={x}:y={y}:enable='between(t,{a:.3f},{b:.3f})':shortest=1[v{k}]")
    last = f"v{k}"; k += 1; used += 1
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "0:a",
       "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-g", "30", "-bf", "0", "-c:a", "copy", "-movflags", "+faststart", str(O / os.environ.get("OUTV", "source_v3.mp4"))]
subprocess.run(cmd, check=True)
print("stickers baked", used)
