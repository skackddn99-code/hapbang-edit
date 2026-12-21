"""Render a short piece of the edit timeline [a, b] (edit seconds) as it will look: source cuts (clips.json) + speaker subtitles (subs.json, repo box spec).
usage: py -3.12 -X utf8 section_preview.py a b out.mp4"""
import os
import json, subprocess, sys, importlib.util as iu
from pathlib import Path
from PIL import Image, ImageDraw
A, Bt, OUT = float(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3])
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); B = E / "06_build"; MKV = E.parent / "2026-12-05 16-10-59.mkv"; T = Path("pv2"); T.mkdir(exist_ok=True)
R = Path("C:/Users/YOU/Desktop/hapbang-edit-project")
sp = iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = iu.module_from_spec(sp); sp.loader.exec_module(SBF)
C = json.load(open(B / "clips.json", encoding="utf-8")); S = json.load(open(B / os.environ.get("SUBS", "subs.json"), encoding="utf-8"))
def draw(im, who, text, x, bottom):   # same as render_subs.fin_draw (2 lines -> box grows up)
    lines = text.split("\n")
    if len(lines) == 1: SBF.draw_line(im, who, text, x, bottom - SBF.BOX_H); return
    s = SBF.S[who]; w = max(SBF.box_w(who, l) for l in lines); h = SBF.BOX_H + 46 * (len(lines) - 1); top = round(bottom - h); x = round(x)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + h), SBF.BOX_H // 2, fill=s["fill"], outline=s["border"], width=SBF.BORDER_W)
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.line((x + s["div"], top + SBF.DIV_INSET, x + s["div"], top + h - SBF.DIV_INSET), fill=s["divc"], width=3)
    d.text((x + s["name_x"], top + h / 2), who, font=SBF.NAMEF, fill=s["name"], anchor="lm", stroke_width=2, stroke_fill="black")
    for i, l in enumerate(lines):
        d.text((x + s["text"], top + SBF.BOX_H / 2 + 46 * i), l, font=SBF.LINEF, fill="white", anchor="lm", stroke_width=2, stroke_fill="black")
    pe = SBF.EARPOS[s["ear"]]
    if who == "녕이": im.alpha_composite(SBF.EAR[who], (x + pe["dx"] + s["grow"] // 2, top + pe["dy"]))
    else: im.alpha_composite(SBF.DOG_L, (x + pe["dx"], top + pe["dy"])); im.alpha_composite(SBF.DOG_R, (x + pe["dx"] + SBF.DOG_GAP + s["grow"], top + pe["dy"]))
segs = []
for c in C:
    a, b = max(A, c["et"]), min(Bt, c["et"] + c["d"])
    if b - a < 0.05: continue
    f = T / f"s{len(segs)}.mp4"; segs.append(f)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{c['o0'] + a - c['et']:.3f}", "-t", f"{b - a:.3f}", "-i", str(MKV),
        "-filter_complex", "[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0,aresample=48000[a];[0:v]scale=1920:1080,fps=30,format=yuv420p[v]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k", str(f)], check=True)
(T / "list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in segs), encoding="utf-8")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "list.txt"), "-c", "copy", str(T / "base.mp4")], check=True)
ins, flt, last, k = ["-i", str(T / "base.mp4")], [], "0:v", 1
for v in S:
    if v["e"] <= A or v["s"] >= Bt or v["spk"] not in ("녕이", "짱우"): continue
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); who = v["spk"]; w = max(SBF.box_w(who, l) for l in v["text"].split("\n"))
    lo, hi = (SBF.MID_GAP, 960 - SBF.MID_GAP - w) if who == "녕이" else (960 + SBF.MID_GAP, 1920 - SBF.MID_GAP - w)
    draw(im, who, v["text"], max(lo, min(SBF.SPLIT_CX[who] - w / 2, hi)), SBF.BOTTOM)
    png = T / f"sub{k}.png"; im.save(png); ins += ["-loop", "1", "-t", f"{Bt - A:.2f}", "-i", str(png)]
    flt.append(f"[{last}][{k}:v]overlay=enable='between(t,{v['s'] - A:.3f},{v['e'] - A:.3f})'[v{k}]"); last = f"v{k}"; k += 1
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", (";".join(flt) + ";" if flt else "") + f"[{last}]scale=1280:-2,format=yuv420p[vo]",
    "-map", "[vo]", "-map", "0:a", "-t", f"{Bt - A:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-maxrate", "3000k", "-bufsize", "6000k",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB", round(Bt - A, 2), "s")
