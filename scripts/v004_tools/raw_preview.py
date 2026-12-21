"""Short clip straight from the raw recording (original seconds) with given subtitle lines. Speaker '?' = not decided -> plain white box (repo draw_joint).
usage: py -3.12 -X utf8 raw_preview.py a b out.mp4 'json [[who, s, e, text], ...]'"""
import json, subprocess, sys, importlib.util as iu
from pathlib import Path
from PIL import Image
A, Bt, OUT, LINES = float(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3]), json.loads(sys.argv[4])
MKV = Path("C:/Users/YOU/Desktop/녹화파일/2026-12-05 16-10-59.mkv"); T = Path("pv3"); T.mkdir(exist_ok=True)
R = Path("C:/Users/YOU/Desktop/hapbang-edit-project")
sp = iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = iu.module_from_spec(sp); sp.loader.exec_module(SBF)
ins, flt, last = ["-ss", f"{A:.3f}", "-t", f"{Bt - A:.3f}", "-i", str(MKV)], ["[0:v]scale=1920:1080,fps=30[b0]"], "b0"
for k, (who, s, e, text) in enumerate(LINES, 1):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    if who in ("녕이", "짱우"):
        w = SBF.box_w(who, text); lo, hi = (SBF.MID_GAP, 960 - SBF.MID_GAP - w) if who == "녕이" else (960 + SBF.MID_GAP, 1920 - SBF.MID_GAP - w)
        SBF.draw_line(im, who, text, max(lo, min(SBF.SPLIT_CX[who] - w / 2, hi)), SBF.BOTTOM - SBF.BOX_H)
    else: SBF.draw_joint(im, text, SBF.BOTTOM - SBF.joint_h(text))
    png = T / f"{OUT.stem}_{k}.png"; im.save(png); ins += ["-loop", "1", "-t", f"{Bt - A:.2f}", "-i", str(png)]
    flt.append(f"[{last}][{k}:v]overlay=enable='between(t,{s - A:.3f},{e - A:.3f})'[b{k}]"); last = f"b{k}"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(flt) + f";[{last}]scale=1280:-2,format=yuv420p[vo];[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0[ao]",
    "-map", "[vo]", "-map", "[ao]", "-t", f"{Bt - A:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-maxrate", "3000k", "-bufsize", "6000k",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)], check=True, stdin=subprocess.DEVNULL)
print(OUT.name, round(OUT.stat().st_size / 1e6, 2), "MB", round(Bt - A, 2), "s")
