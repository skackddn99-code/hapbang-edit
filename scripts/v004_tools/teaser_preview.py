"""Short preview of the v004 teaser: first 3 plan segments, design-B emphasis clips, normal subtitles (repo spec). Not the final render."""
import json, subprocess, importlib.util as iu
from pathlib import Path
from PIL import Image
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); B = E / "06_build"; MKV = E.parent / "2026-12-05 16-10-59.mkv"; T = Path("pv")
R = Path("C:/Users/YOU/Desktop/hapbang-edit-project"); OUT = R / "편집결과/v004/미리보기_예고_강조자막B.mp4"
sp = iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = iu.module_from_spec(sp); sp.loader.exec_module(SBF)
P = json.load(open(B / "plan_final.json", encoding="utf-8"))["segments"][:3]
OV = json.load(open(B / "overlays.json", encoding="utf-8")); END = sum(p["src_out"] - p["src_in"] for p in P)
segs = []
for i, p in enumerate(P):
    f = T / f"seg{i}.mp4"; segs.append(f)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(p["orig_in"]), "-t", f"{p['orig_out'] - p['orig_in']:.3f}", "-i", str(MKV),
        "-filter_complex", "[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0,aresample=48000[a];[0:v]scale=1920:1080:flags=lanczos,fps=30,format=yuv420p[v]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k", str(f)], check=True)
(T / "list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in segs), encoding="utf-8")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "list.txt"), "-c", "copy", str(T / "base.mp4")], check=True)
ins, flt, last, k = ["-i", str(T / "base.mp4")], [], "0:v", 1
for o in OV:
    if o.get("at", 99) >= END: continue
    if o["type"] == "emph":
        ins += ["-i", o["file"]]; flt.append(f"[{k}:v]setpts=PTS+{o['at']}/TB[e{k}];[{last}][e{k}]overlay=eof_action=pass:enable='between(t,{o['at']},{o['at'] + o['dur']})'[v{k}]")
    elif o["type"] == "text" and o["note"].startswith("sub:"):
        who = o["note"][4:]; im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); w = SBF.box_w(who, o["text"].split("\n")[0])
        lo, hi = (SBF.MID_GAP, 960 - SBF.MID_GAP - w) if who == "녕이" else (960 + SBF.MID_GAP, 1920 - SBF.MID_GAP - w)
        SBF.draw_line(im, who, o["text"].replace("\n", " "), max(lo, min(SBF.SPLIT_CX[who] - w / 2, hi)), SBF.BOTTOM - SBF.BOX_H)
        png = T / f"sub{k}.png"; im.save(png); ins += ["-loop", "1", "-t", f"{END:.2f}", "-i", str(png)]
        flt.append(f"[{last}][{k}:v]overlay=enable='between(t,{o['at']},{o['at'] + o['dur']})'[v{k}]")
    else: continue
    last = f"v{k}"; k += 1
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(flt) + f";[{last}]scale=1280:-2,format=yuv420p[vo]",
    "-map", "[vo]", "-map", "0:a", "-t", f"{END:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-maxrate", "3500k", "-bufsize", "7000k",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB", round(END, 2), "s")
