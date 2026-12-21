"""Preview of the proposed new teaser: 5 '이혼하고 싶어' scenes, all emphasis B (?!), short white flash between, then the title over the main start.
Normal subtitles hidden in the teaser part. Title font is an approximation (CapCut text in the real build). Not the final render."""
import json, subprocess, importlib.util as iu
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); B = E / "06_build"; EM = B / "emph"; MKV = E.parent / "2026-12-05 16-10-59.mkv"; T = Path("pv4"); T.mkdir(exist_ok=True)
R = Path("C:/Users/YOU/Desktop/hapbang-edit-project"); OUT = R / "편집결과/v004/미리보기_예고_이혼장면.mp4"
sp = iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = iu.module_from_spec(sp); sp.loader.exec_module(SBF)
# (name, orig_in, orig_out, [(emph file, orig at, dur)])
SC = [("i01", 1369.92, 1372.72, [("emph7.mov", 1371.40, 1.32)]),
      ("i02", 1438.90, 1441.60, [("emph3.mov", 1439.60, 1.60)]),
      ("i07", 5431.00, 5434.40, [("emph6.mov", 5432.06, 1.93)]),
      ("i08", 8297.27, 8299.39, [("emph8.mov", 8298.10, 1.29)]),
      ("i03", 2847.00, 2852.40, [("emph4.mov", 2848.10, 2.00), ("emph5.mov", 2850.30, 2.00)])]
MAIN = (9.3, 12.8); TITLE = "커플이 '이혼 게임'을 하면 생기는 일"
parts, t, cuts, EMS = [], 0.0, [], []
for n, a, b, ems in SC + [("main", *MAIN, [])]:
    f = T / f"{n}.mp4"; parts.append(f)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(MKV),
        "-filter_complex", "[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0,aresample=48000[a];[0:v]scale=1920:1080:flags=lanczos,fps=30,format=yuv420p[v]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k", str(f)], check=True, stdin=subprocess.DEVNULL)
    for fn, at, d in ems: EMS.append((EM / fn, t + at - a, min(d, b - at)))
    t += b - a; cuts.append(t)
END = t; TEASER_END = cuts[len(SC) - 1]
(T / "list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in parts), encoding="utf-8")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "list.txt"), "-c", "copy", str(T / "base.mp4")], check=True)
# title (approximate look)
im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ft = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 84)
w = d.textlength(TITLE, font=ft); d.text(((1920 - w) / 2, 1080 * 0.45 - 50), TITLE, font=ft, fill="white", stroke_width=8, stroke_fill="black"); im.save(T / "title.png")
ins, flt, last, k = ["-i", str(T / "base.mp4")], [], "0:v", 1
for f, at, dur in EMS:
    ins += ["-i", str(f)]; flt.append(f"[{k}:v]setpts=PTS+{at:.3f}/TB[e{k}];[{last}][e{k}]overlay=eof_action=pass:enable='between(t,{at:.3f},{at + dur:.3f})'[v{k}]"); last = f"v{k}"; k += 1
ins += ["-loop", "1", "-t", f"{END:.2f}", "-i", str(T / "title.png")]
flt.append(f"[{last}][{k}:v]overlay=enable='between(t,{TEASER_END:.3f},{TEASER_END + 2.6:.3f})'[v{k}]"); last = f"v{k}"; k += 1
# short white flash on each teaser cut (0.15 s)
fl = "+".join(f"between(t,{c - 0.05:.3f},{c + 0.10:.3f})" for c in cuts[:len(SC)])
flt.append(f"[{last}]drawbox=x=0:y=0:w=iw:h=ih:color=white@0.9:t=fill:enable='{fl}',scale=1280:-2,format=yuv420p[vo]")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(flt),
    "-map", "[vo]", "-map", "0:a", "-t", f"{END:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-maxrate", "4000k", "-bufsize", "8000k",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT.name, round(OUT.stat().st_size / 1e6, 2), "MB", round(END, 2), "s; teaser", round(TEASER_END, 2), "s; cuts", [round(c, 2) for c in cuts])
