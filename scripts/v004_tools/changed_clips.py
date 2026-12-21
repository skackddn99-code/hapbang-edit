"""Cut the changed spots (user-watched times) from the new draft, label each with the watched time, join into 2 low-res files."""
import json, subprocess, sys
from pathlib import Path
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build"); OUT = B / "changed_clips"; OUT.mkdir(exist_ok=True)
DRAFT = B / "capcut_staging/v004_완성본3/draft_content.json"; HQ = "C:/Users/YOU/scratchpad/tools/preview_hq.py"
EXT = [(321.27, .56), (725.28, .50), (793.06, 1.65), (855.30, 1.04), (1094.92, .12), (1202.16, .52)]   # scene-end extensions (old cut, +s)
new = lambda t: t + sum(d for c, d in EXT if c <= t)
L1 = [(16,5,"0:19 '다시 하나 둘 셋' 뺌"),(57,6,"전환: 흰 화면만, 소리 없음"),(85,10,"1:25 순서"),(133,14,"2:13 여기 있다 / 안 보였어"),(160,9,"2:42 아니 뭐해?"),
      (190,4,"3:12 그럴 리가 (녕이)"),(270,8,"4:33"),(318,6,"5:21 전환 전 말 끝까지"),(351,15,"5:53 배치기 / 6:04 싱크"),(385,4,"6:27 화이팅"),(422,6,"7:05 나 안 가"),
      (455,4,"7:34 근접 줄 뺌"),(471,8,"7:52 싱크"),(488,7,"8:10 싱크"),(510,4,"8:32 일로 와"),(529,5,"8:49 그만"),(546,4,"9:06 싱크"),(553,6,"9:16 됐어 피함"),
      (591,6,"9:55 말 끝까지"),(603,3,"10:04"),(613,13,"10:15 망치질 / 10:22"),(642,5,"10:44 아니!")]
L2 = [(666,24,"11:09~11:30 안에 안에"),(722,6,"12:05 전환 전 말 끝까지"),(729,4,"12:11 싱크"),(777,6,"12:58 말 안 돼 / 나 안 해"),(790,6,"13:13 전환 전 말 끝까지"),
      (852,6,"14:15 전환 전 말 끝까지"),(891,6,"14:54 두썸띵"),(914,5,"15:16"),(977,5,"16:18 아 좋다 좋다"),(1020,5,"17:03"),(1042,4,"17:23"),(1092,5,"18:15 전환"),
      (1158,9,"19:19~19:26 싱크·웃음"),(1193,12,"19:55 싱크 / 20:02 전환"),(1208,14,"20:08~20:21"),(1247,4,"20:48"),(1258,9,"21:00"),(1373,6,"22:55 저장했다 뺌"),(1412,12,"23:32 등 돌린 거야 따로")]
FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
def piece(i, a, d, lab, tag):
    raw = OUT / f"{tag}_{i:02d}_raw.mp4"; s = round(new(a), 2)
    if not raw.exists():
        subprocess.run([sys.executable, "-X", "utf8", HQ, str(DRAFT), str(raw), "--h", "1080", "--start", str(s), "--end", str(round(s + d, 2))], check=True, capture_output=True)
    lab_f = OUT / f"{tag}_{i:02d}.txt"; lab_f.write_text(f"원래 {lab}", encoding="utf-8")
    out = OUT / f"{tag}_{i:02d}.mp4"
    vf = f"scale=-2:480,drawtext=fontfile='{FONT}':textfile='{lab_f.as_posix().replace(':', chr(92)+':')}':x=14:y=12:fontsize=26:fontcolor=yellow:box=1:boxcolor=black@0.6:boxborderw=8,fps=30"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", str(out)], check=True)
    return out
for tag, L in (("1탄", L1), ("2탄", L2)):
    parts = [piece(i, a, d, lab, tag) for i, (a, d, lab) in enumerate(L)]
    lst = OUT / f"{tag}_list.txt"; lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    joined = OUT / f"{tag}_joined.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(joined)], capture_output=True, text=True).stdout)
    vb = int((6.6e6 * 8 / dur - 64000) / 1000)
    fin = B.parent / f"v004_완성본3_바뀐부분_{tag}.mp4"
    for p_ in (1, 2):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(joined), "-c:v", "libx264", "-b:v", f"{vb}k", "-pass", str(p_), "-passlogfile", str(OUT / tag),
                        "-preset", "slow"] + (["-an", "-f", "null", "NUL"] if p_ == 1 else ["-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(fin)]), check=True)
    print(tag, f"{dur:.0f}s", f"{vb}kbps", fin.name, f"{fin.stat().st_size/1e6:.2f}MB")
