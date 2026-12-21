"""Teaser preview straight from the build: 06_build/source.mp4 + plan_final.json (teaser segments) + overlays.json (emph, flash, title, first subs).
Checks the real mapping (incl. map part 17 for i07). Title font approximated. Not the final render."""
import json, subprocess, importlib.util as iu
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build"); T = Path("pv5"); T.mkdir(exist_ok=True)
R = Path("C:/Users/YOU/Desktop/hapbang-edit-project"); OUT = R / "편집결과/v004/미리보기_예고_이혼장면.mp4"
sp = iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = iu.module_from_spec(sp); sp.loader.exec_module(SBF)
P = json.load(open(B / "plan_final.json", encoding="utf-8"))["segments"]; n = sum(1 for p in P if p.get("teaser")); P = P[:n + 1]
OV = json.load(open(B / "overlays.json", encoding="utf-8")); END = sum(p["src_out"] - p["src_in"] for p in P)
parts = []
for i, p in enumerate(P):
    f = T / f"s{i}.mp4"; parts.append(f)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{p['src_in']:.3f}", "-t", f"{p['src_out'] - p['src_in']:.3f}", "-i", str(B / "source.mp4"),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", str(f)], check=True)
(T / "list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in parts), encoding="utf-8")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "list.txt"), "-c", "copy", str(T / "base.mp4")], check=True)
ins, flt, last, k, fl = ["-i", str(T / "base.mp4")], [], "0:v", 1, []
for o in OV:
    if o.get("at", 99) >= END: continue
    if o["type"] == "motion" and o.get("kind") == "emph":
        ins += ["-i", o["file"]]; flt.append(f"[{k}:v]setpts=PTS+{o['at']}/TB[e{k}];[{last}][e{k}]overlay=eof_action=pass:enable='between(t,{o['at']},{o['at'] + o['dur']})'[v{k}]")
    elif o["type"] == "motion" and o.get("kind") == "flash": fl.append(f"between(t,{o['at']},{o['at'] + o['dur']})"); continue
    elif o["type"] == "text":
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        if o["note"].startswith("sub:"):
            who = o["note"][4:]; w = SBF.box_w(who, o["text"].split("\n")[0]); lo, hi = (SBF.MID_GAP, 960 - SBF.MID_GAP - w) if who == "녕이" else (960 + SBF.MID_GAP, 1920 - SBF.MID_GAP - w)
            SBF.draw_line(im, who, o["text"].replace("\n", " "), max(lo, min(SBF.SPLIT_CX[who] - w / 2, hi)), SBF.BOTTOM - SBF.BOX_H)
        elif o["note"] == "타이틀":
            d = ImageDraw.Draw(im); ft = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 84); w = d.textlength(o["text"], font=ft)
            d.text(((1920 - w) / 2, 1080 * o["y"] - 50), o["text"], font=ft, fill="white", stroke_width=8, stroke_fill="black")
        else: continue
        png = T / f"t{k}.png"; im.save(png); ins += ["-loop", "1", "-t", f"{END:.2f}", "-i", str(png)]
        flt.append(f"[{last}][{k}:v]overlay=enable='between(t,{o['at']},{o['at'] + o['dur']})'[v{k}]")
    else: continue
    last = f"v{k}"; k += 1
flt.append(f"[{last}]" + (f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.9:t=fill:enable='{'+'.join(fl)}'," if fl else "") + "scale=1280:-2,format=yuv420p[vo]")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[vo]", "-map", "0:a", "-t", f"{END:.2f}",
    "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-maxrate", "4000k", "-bufsize", "8000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT.name, round(OUT.stat().st_size / 1e6, 2), "MB", round(END, 2), "s")
