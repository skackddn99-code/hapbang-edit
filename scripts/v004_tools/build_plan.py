"""A-candidates -> edit source (concat of padded ranges, 1080p H.264 GOP 30) + plan.json + words in new timebase.
usage: py -3.12 -I build_plan.py <edit_dir> <video> [--no-video]
out: <edit_dir>/04_build/{source_A.mp4, plan.json, words_A.json, map.json}
"""
import json, re, subprocess, sys
from pathlib import Path

E, VIDEO = Path(sys.argv[1]), sys.argv[2]
NOVID = "--no-video" in sys.argv
O = E / "04_build"
(O / "parts").mkdir(parents=True, exist_ok=True)
PAD = 3.0

def s(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2]

md = (E / "03_candidates/후보.md").read_text(encoding="utf-8")
ranges = [(int(n), s(a), s(b), t.strip()) for n, a, b, t in
          re.findall(r"^## (\d+) \[A\] (\S+)–(\S+) \(\d+초\) (.*)$", md, re.M)]

segs = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
words = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
spk = {round(x["start"], 2): x.get("f0") for x in json.load(open(E / "02_moments/segments_spk.json", encoding="utf-8"))}

# 1) edit source: padded ranges concatenated
parts, offs, off = [], [], 0.0
for n, a, b, _ in ranges:
    r0, r1 = max(0, a - PAD), b + PAD
    p = O / "parts" / f"{n:02d}.mp4"
    if not NOVID and not p.exists():
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(r0), "-t", str(r1 - r0), "-i", VIDEO,
                        "-map", "0:v:0", "-map", "0:a:0", "-vf", "scale=1920:1080,fps=60",
                        "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-g", "30", "-bf", "0",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(p)], check=True)
    parts.append(p)
    offs.append(dict(n=n, src0=r0, src1=r1, new0=off))
    off += r1 - r0
if not NOVID:
    (O / "parts.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(O / "parts.txt"),
                    "-c", "copy", "-movflags", "+faststart", str(O / "source_A.mp4")], check=True)

def to_new(t, m):
    return m["new0"] + (t - m["src0"])

# 2) plan: sentence clips inside each range; gaps <=1.5s kept (merged), longer gaps shrunk to 0.6s
plan, W = [], []
for (n, a, b, title), m in zip(ranges, offs):
    ss = [x for x in segs if a <= x["start"] < b]
    if not ss:
        continue
    clips = []
    for x in ss:
        c0, c1 = max(m["src0"], x["start"] - 0.2), min(m["src1"], x["end"] + 0.3)
        if clips and c0 - clips[-1][1] <= 1.5:
            clips[-1][1] = max(clips[-1][1], c1)
            clips[-1][2].append(x)
        else:
            if clips and c0 - clips[-1][1] > 1.5:
                clips[-1][1] += 0.3      # keep 0.3s tail + 0.3s head = 0.6s pause
                c0 -= 0.3
            clips.append([c0, c1, [x]])
    for i, (c0, c1, xs) in enumerate(clips):
        plan.append(dict(src_in=round(to_new(c0, m), 3), src_out=round(to_new(c1, m), 3),
                         text=" ".join(x["text"].strip() for x in xs), cand=n, title=title if i == 0 else "",
                         orig_in=round(c0, 2), orig_out=round(c1, 2),
                         f0=[spk.get(round(x["start"], 2)) for x in xs]))
    for w0, w1, w in words:
        if m["src0"] <= w0 < m["src1"]:
            W.append([round(to_new(w0, m), 3), round(to_new(w1, m), 3), w])

json.dump(dict(segments=plan), open(O / "plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(W, open(O / "words_A.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(offs, open(O / "map.json", "w", encoding="utf-8"), indent=1)
tot = sum(p["src_out"] - p["src_in"] for p in plan)
print(f"ranges {len(ranges)} clips {len(plan)} edit length {int(tot // 60)}:{int(tot % 60):02d}  source {int(off // 60)}:{int(off % 60):02d}")
