"""v002: A candidates with context (extend to natural conversation breaks), merged; edit source audio = a:1.
usage: py -3.12 -I build_plan2.py <edit_dir> <video> [--no-video] [--drop 14,44]
out: <edit_dir>/05_build/{source.mp4, plan.json, words.json, map.json, ranges.md}
"""
import json, re, subprocess, sys
from pathlib import Path

E, VIDEO = Path(sys.argv[1]), sys.argv[2]
NOVID = "--no-video" in sys.argv
DROP = set()
if "--drop" in sys.argv:
    DROP = {int(x) for x in sys.argv[sys.argv.index("--drop") + 1].split(",") if x}
import os; O = E / os.environ.get("OUTB", "05_build")
(O / "parts").mkdir(parents=True, exist_ok=True)
PRE, POST, GAP = float(os.environ.get("PRE", 25)), float(os.environ.get("POST", 12)), 2.0      # look back/forward this far, cut at a pause >= GAP s
PAD = 2.0

def s(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2]

md = (E / "03_candidates/후보.md").read_text(encoding="utf-8")
cands = [(int(n), s(a), s(b), t.strip()) for n, a, b, t in
         re.findall(r"^## (\d+) \[A\] (\S+)–(\S+) \(\d+초\) (.*)$", md, re.M) if int(n) not in DROP]
segs = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
words = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
starts = [x["start"] for x in segs]

def ctx_start(a):
    """earliest segment start within PRE before a that follows a pause >= GAP (or a itself)."""
    best = a
    prev_end = None
    for x in segs:
        if x["start"] >= a: break
        if x["start"] >= a - PRE and prev_end is not None and x["start"] - prev_end >= GAP:
            best = min(best, x["start"])
        prev_end = x["end"]
    # take the LATEST break inside the window that is still >= 6s before a, else earliest
    brks = []
    prev_end = None
    for x in segs:
        if x["start"] >= a: break
        if a - PRE <= x["start"] <= a - 6 and prev_end is not None and x["start"] - prev_end >= GAP:
            brks.append(x["start"])
        prev_end = x["end"]
    return brks[-1] if brks else best

def ctx_end(b):
    last = b
    ss = [x for x in segs if b - 5 <= x["start"] < b + POST]
    for i, x in enumerate(ss):
        nxt = ss[i + 1]["start"] if i + 1 < len(ss) else x["end"] + GAP
        if x["start"] >= b - 5 and nxt - x["end"] >= GAP and x["end"] >= b:
            return x["end"]
        last = max(last, x["end"])
    return min(last, b + POST)

R = []
for n, a, b, t in cands:
    a2, b2 = ctx_start(a), ctx_end(b)
    a2 = max(0, min(a2, a - float(os.environ.get("MINPRE", 0))))
    if R and a2 <= R[-1]["b"] + 3:
        R[-1]["b"] = max(R[-1]["b"], b2); R[-1]["n"].append(n); R[-1]["t"].append(t)
    else:
        R.append(dict(a=a2, b=b2, n=[n], t=[t], a0=a, b0=b))

offs, off = [], 0.0
for i, r in enumerate(R):
    r0, r1 = max(0, r["a"] - PAD), r["b"] + PAD
    p = O / "parts" / f"{i:02d}.mp4"
    if not NOVID and not p.exists():
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(r0), "-t", str(r1 - r0), "-i", VIDEO,
                        "-map", "0:v:0", "-map", "0:a:1", "-vf", "scale=1920:1080,fps=60",
                        "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-g", "30", "-bf", "0",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(p)], check=True)
    offs.append(dict(i=i, cands=r["n"], src0=r0, src1=r1, new0=off))
    off += r1 - r0
if not NOVID:
    (O / "parts.txt").write_text("".join(f"file '{(O / 'parts' / f'{i:02d}.mp4').as_posix()}'\n" for i in range(len(R))), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(O / "parts.txt"),
                    "-c", "copy", "-movflags", "+faststart", str(O / "source.mp4")], check=True)

RESCUE = "--rescue" in sys.argv
CUTS = json.load(open(O / "cuts.json")) if "--cut" in sys.argv else []
RESCUED = []
if RESCUE:
    import numpy as np, soundfile as sf
    AU = E / "00_audio/mic.wav"; AINFO = sf.info(str(AU)); ASR = AINFO.samplerate
    def wdb(t0, t1, win=0.25):
        y, _ = sf.read(str(AU), start=int(t0 * ASR), stop=int(t1 * ASR), dtype="float32")
        if y.ndim > 1: y = y.mean(1)
        n = int(win * ASR); k = len(y) // n
        if k == 0: return np.array([])
        y = y[:k * n].reshape(k, n)
        return 20 * np.log10(np.sqrt((y ** 2).mean(1)) + 1e-9)
    # reference: loudness of speech windows
    ref = np.concatenate([wdb(x["start"], x["end"]) for x in segs[::25]])
    SPEECH = float(np.median(ref))
    def rescue(clips, m):
        out = [list(clips[0])]
        for c0, c1 in clips[1:]:
            g0, g1 = out[-1][1], c0
            if g1 - g0 > 1.5:
                d = wdb(g0, g1)
                if len(d) and d.max() > SPEECH + float(os.environ.get("RESC", 2)):          # loud game event with no talk
                    pk = g0 + (int(np.argmax(d)) + .5) * .25
                    a, b = max(g0, pk - 1.5), min(g1, pk + 1.2)
                    RESCUED.append((round(a, 1), round(b - a, 1)))
                    if a - g0 < 0.6: out[-1][1] = b
                    else: out.append([a, b])
                    if g1 - b < 0.6: out[-1][1] = c1; continue
            out.append([c0, c1])
        return out

plan, W = [], []
for r, m in zip(R, offs):
    to = lambda t: m["new0"] + (t - m["src0"])
    ss = [x for x in segs if r["a"] <= x["start"] < r["b"]]
    clips = []
    for x in ss:
        c0, c1 = max(m["src0"], x["start"] - 0.2), min(m["src1"], x["end"] + 0.3)
        if clips and c0 - clips[-1][1] <= float(os.environ.get("MERGE", 1.5)):
            clips[-1][1] = max(clips[-1][1], c1)
        else:
            if clips:
                clips[-1][1] += 0.3; c0 -= 0.3
            clips.append([c0, c1])
    if RESCUE:
        clips = rescue(clips, m)
    for a, b in CUTS:
        nc = []
        for c0, c1 in clips:
            if b <= c0 or a >= c1: nc.append([c0, c1]); continue
            if a - c0 > 0.4: nc.append([c0, a])
            if c1 - b > 0.4: nc.append([b, c1])
        clips = nc
    if not clips: continue
    for i, (c0, c1) in enumerate(clips):
        plan.append(dict(src_in=round(to(c0), 3), src_out=round(to(c1), 3), text="", scene=r["n"][0], first=(i == 0),
                         orig_in=round(c0, 2), orig_out=round(c1, 2)))
    for w0, w1, w in words:
        if m["src0"] <= w0 < m["src1"]:
            W.append([round(to(w0), 3), round(to(w1), 3), w])

json.dump(dict(segments=plan), open(O / "plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(W, open(O / "words.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(offs, open(O / "map.json", "w", encoding="utf-8"), indent=1)
def hms(t): t = int(t); return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"
L = [f"- 장면 {r['n']} 원래 {hms(r['a0'])}–{hms(r['b0'])} → 넓힘 {hms(r['a'])}–{hms(r['b'])} (+{r['a0'] - r['a']:.0f}초 앞, +{r['b'] - r['b0']:.0f}초 뒤)" for r in R]
(O / "ranges.md").write_text("\n".join(L), encoding="utf-8")
tot = sum(p["src_out"] - p["src_in"] for p in plan)
print(f"scenes {len(R)} clips {len(plan)} edit {int(tot // 60)}:{int(tot % 60):02d} rescued {len(RESCUED)} ({sum(d for _, d in RESCUED):.0f}s)")
json.dump(RESCUED, open(O / "rescued.json", "w"), indent=0)
