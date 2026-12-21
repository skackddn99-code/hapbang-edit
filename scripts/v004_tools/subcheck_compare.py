"""Subtitle-check v3 (user 2026-12-19, like 완성본3_바뀐부분): per item, t-2..t+2 s twice:
'원래 N번 MM:SS' with the current subtitles, then 'AI안 N번' with the AI line, both in the real subtitle design. 10 items per file.
usage: py -3.12 -X utf8 make3.py <md> <video> <srt> <outdir>"""
import re, sys, subprocess, os
md, vid, srt, out = sys.argv[1:5]
from pathlib import Path
tmp = Path(out) / "_tmp"; tmp.mkdir(parents=True, exist_ok=True)
RS = "C:/Users/YOU/scratchpad/tools/render_subs.py"
src = open(RS, encoding="utf-8").read(); src = src[:src.index('if "--test" in sys.argv')]
sys.argv = [RS, "C:/Users/YOU/Desktop/녹화파일/편집", "C:/Users/YOU/Desktop/hapbang-edit-project", "100"]
ns = {"__name__": "rs", "__file__": RS}; exec(compile(src, RS, "exec"), ns)
ns["F"] = tmp / "png"; ns["F"].mkdir(exist_ok=True)          # keep rendered boxes out of the build folder
render = ns["render"]
txt = open(md, encoding="utf-8").read()
items = sorted((int(m[1]), int(m[2]) * 60 + int(m[3]), m[4].strip(), m[5].strip(), m[6].strip()) for m in
               re.finditer(r"^\*\*(\d+)\. (\d+):(\d+) · ([^*]+)\*\*[^\n]*\n- 지금: (.*)\n- AI: (.*)\n", txt, re.M))
blocks = []
for b in re.split(r"\n\s*\n", open(srt, encoding="utf-8-sig").read().strip()):
    L = b.strip().splitlines()
    if len(L) >= 3 and "-->" in L[1]:
        a, c = [sum(float(p) * f for p, f in zip(t.strip().replace(",", ".").split(":"), (3600, 60, 1))) for t in L[1].split("-->")]
        body = "\n".join(L[2:]); spk, _, tx = body.partition(": ")
        blocks.append([a, c, spk.strip(), tx.strip()])
norm = lambda s: re.sub(r"[^0-9A-Za-z가-힣]", "", s)
def pick(win, spk, now, t):
    n = norm(now); best = None
    for i, b in enumerate(win):
        bn = norm(b[3])
        if n and (n in bn or bn in n) and bn:
            sc = (b[2] != spk, abs((b[0] + b[1]) / 2 - t))
            if best is None or sc < best[0]: best = (sc, i)
    return None if best is None else best[1]
FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
def clip(n, a, win, label, dst, D=4.0):
    pts = sorted({0.0, D} | {min(D, max(0, x - a)) for b in win for x in b[:2]})
    lst = []; p = None
    for x, y in zip(pts, pts[1:]):
        if y - x < 0.001: continue
        act = [(b[2], b[3]) for b in sorted(win) if b[0] - a <= x + 1e-6 and b[1] - a >= y - 1e-6]
        p = render(act); lst.append(f"file '{Path(p).as_posix()}'\nduration {y - x:.3f}\n")
    lst.append(f"file '{Path(p).as_posix()}'\n")
    lf = tmp / "ov.txt"; lf.write_text("".join(lst), encoding="utf-8")
    labf = tmp / "lab.txt"; labf.write_text(label, encoding="utf-8")
    fc = (f"[0:v]scale=640:360,fps=30[v];[1:v]fps=30,scale=640:360,format=rgba[o];[v][o]overlay=eof_action=repeat,"
          f"drawtext=fontfile='{FONT}':textfile='{labf.as_posix().replace(':', chr(92)+':')}':x=10:y=8:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6:boxborderw=6[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", f"{D:.3f}", "-i", vid, "-f", "concat", "-safe", "0", "-i", str(lf),
                    "-filter_complex", fc, "-map", "[out]", "-map", "0:a", "-t", f"{D:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27",
                    "-c:a", "aac", "-b:a", "64k", "-ar", "48000", "-ac", "2", str(dst)], check=True)
parts = []; miss = []
FROM = int(sys.argv[5]) if len(sys.argv) > 5 else 1
for n, t, spk, now, ai in items:
    if n < FROM: continue
    # window: the checked line's start - 1 s .. its end + 1 s (user 2026-12-19: 2 s fixed cut mid-sentence)
    near = [list(b) for b in blocks if b[1] > t - 4 and b[0] < t + 4]
    j = pick(near, spk, now, t)
    a, z = (near[j][0] - 1, near[j][1] + 1) if j is not None else (t - 2, t + 2)
    a = max(0, a); D = z - a
    win = [list(b) for b in blocks if b[1] > a and b[0] < z]
    i = pick(win, spk, now, t)
    aiwin = [list(b) for b in win]
    silent = ai.startswith("(") and ai.endswith(")")
    if i is None:
        miss.append(n)
        if not silent: aiwin.append([t - 0.5, t + 1.5, spk, ai])
    elif silent: aiwin.pop(i)
    else: aiwin[i][3] = ai
    mm = f"{t // 60:02d}:{t % 60:02d}"
    o1 = tmp / f"{n:03d}a.mp4"; o2 = tmp / f"{n:03d}b.mp4"
    clip(n, a, win, f"원래 {n}번 {mm}", o1, D)
    clip(n, a, aiwin, f"AI안 {n}번" + (" (말 없음 → 자막 뺌)" if silent else ""), o2, D)
    parts.append((n, [o1, o2]))
for k in range(0, len(parts), 10):
    g = parts[k:k + 10]; lf = tmp / "list.txt"
    lf.write_text("".join(f"file '{p.as_posix()}'\n" for _, ps in g for p in ps), encoding="utf-8")
    name = Path(out) / f"자막체크_비교_{g[0][0]:02d}-{g[-1][0]:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lf), "-c", "copy", "-movflags", "+faststart", str(name)], check=True)
    print(name.name, round(name.stat().st_size / 1e6, 2), "MB")
print("items", len(items), "no matching current line:", miss)
