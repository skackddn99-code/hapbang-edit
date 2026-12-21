"""Swap the title/intro sound (snap.wav at 16.12 s) for intro paper sound 1 (Mixkit 1530, user 2026-12-13 "처음 1번 그대로 쓰자")
without re-rendering the picture: rebuild the draft with the new sfx, re-mix audio 0-30 s, splice onto the finished file's audio.
usage: py -3.12 -X utf8 swap_intro_sfx.py <name>   (needs 06_build/overlays_final.json from final_render_v004_full.sh)"""
import json, subprocess, sys, importlib.util as iu
from pathlib import Path
N = sys.argv[1]; E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); B = E / "06_build"
S = Path("C:/Users/YOU/scratchpad/tools"); K = Path("C:/Users/YOU/.claude/skills/smartdaddy-video-edit/scripts")
PAPER = E / "sfx/intro_paper_1530.wav"; PEAK = 0.357; T_END = 30.0
ov = json.load(open(B / "overlays_final.json", encoding="utf-8")); n = 0
for o in ov:
    if o["type"] == "sfx" and o.get("note") == "타이틀" and o["file"].endswith("snap.wav"):
        o.update(file=str(PAPER), at=round(o["at"] - PEAK + 0.05, 3), db=0, note="타이틀(인트로 종이 1번)"); n += 1
assert n == 1, n
json.dump(ov, open(B / "overlays_final_intro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
N2 = N + "_intro"
subprocess.run(["py", "-3.12", "-X", "utf8", str(K / "capcut_build.py"), "--template", "1210", "--plan", str(B / "plan_final.json"), "--media", str(B / "source.mp4"),
    "--words", str(B / "words.json"), "--name", N2, "--overlays", str(B / "overlays_final_intro.json"), "--staging", str(B / "capcut_staging")], check=True)
subprocess.run(["py", "-3.12", "-I", "-X", "utf8", str(S / "v4_post.py"), str(B / "capcut_staging" / N2)], check=True)
sp = iu.spec_from_file_location("pv", S / "preview_hq.py"); pv = iu.module_from_spec(sp); sp.loader.exec_module(pv)
d = pv.C.read_draft(B / "capcut_staging" / N2 / "draft_content.json"); M = {k: v[1] for k, v in pv.C.material_index(d).items()}
head = B / "full_parts/intro_head.wav"; pv.mix_audio(d, M, 0.0, T_END, head)
src = E / f"{N}_1080p.mp4"; out = E / f"{N}_1080p.intro.mp4"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-i", str(head), "-filter_complex",
    f"[1:a]aresample=48000,aformat=channel_layouts=stereo[h];[0:a]atrim=start={T_END},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[t];[h][t]concat=n=2:v=0:a=1[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
src.replace(E / f"{N}_1080p.snap_intro.mp4"); out.replace(src)
print("intro sound swapped:", src, "(old file kept as", f"{N}_1080p.snap_intro.mp4)")
