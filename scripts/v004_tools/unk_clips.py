"""Short phone clips for each '모르는 것' row: orig-2s .. speech end+2s, mic+com mixed & loudnormed, 480p H.264/AAC.
usage: py -3.12 -X utf8 unk_clips.py <edit_dir> <repo_dir>
The original mkv is only read. Track 0 'all' is very quiet (-35 dB mean), so tracks 1 (mic) + 2 (com) are mixed instead.
"""
import json, re, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
E, R = Path(sys.argv[1]), Path(sys.argv[2])
D = R / "편집결과/v004"; MKV = E.parent / "2026-12-05 16-10-59.mkv"
U = json.load(open(E / "06_build/unknowns.json", encoding="utf-8"))

def cut(i):
    u = U[i]; s = max(0, u["orig"] - 2.0)
    speech = max(2.0, len(re.sub(r"\s", "", u["text"])) / 5)
    dur = min(10.0, max(5.0, 2.0 + speech + 2.0))
    out = D / f"u{i + 1:02d}.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{s:.2f}", "-t", f"{dur:.2f}", "-i", str(MKV),
                    "-filter_complex", "[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a];[0:v]scale=-2:480,fps=30[v]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "30", "-maxrate", "700k", "-bufsize", "1400k",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out)], check=True)
    return out.stat().st_size

with ThreadPoolExecutor(4) as ex: sizes = list(ex.map(cut, range(len(U))))
p = D / "모르는것.html"; t = p.read_text(encoding="utf-8")
t, n = re.subn(r"<img src='(u\d\d)\.jpg'>",
               lambda m: f"<video src='{m[1]}.mp4' controls preload='none' poster='{m[1]}.jpg' playsinline style='width:100%;max-width:640px'></video>", t)
t = t.replace("<p>답은 번호로", "<p>영상을 누르면 소리와 함께 재생됩니다(대사 2초 전부터).<br>답은 번호로", 1)
p.write_text(t, encoding="utf-8")
print("clips", len(sizes), "max %.2f MB" % (max(sizes) / 1e6), "total %.1f MB" % (sum(sizes) / 1e6), "html videos", n)
