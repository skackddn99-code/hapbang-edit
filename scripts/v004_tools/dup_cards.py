"""Add D cards (suspected duplicates / misplaced Gemini lines) to the v004 table, with 360p clips. Nothing is deleted."""
import json, re, subprocess
from pathlib import Path
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); B = E / "06_build"; MKV = E.parent / "2026-12-05 16-10-59.mkv"
D = Path("C:/Users/YOU/Desktop/hapbang-edit-project/편집결과/v004")
clips = json.load(open(B / "clips.json", encoding="utf-8"))
def ed(o):
    for c in clips:
        if c["o0"] <= o < c["o1"]: return c["et"] + o - c["o0"]
mmss = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
hms = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}"
DUP = "<b style='color:#555'>D · 중복으로 보임 — 지울까요?</b>"
REAL = "<b style='color:#555'>D · 실제 있는 말로 보임 — 맞나요?</b>"
C = [
 (1138.53, 5, "<b style='color:#555'>D · 같은 말이 두 번?</b>", "<b>녕이</b>: 타, 탄 거 아니야? <small>(지금 1140.1초에 있음)</small><br>소리에 '타, 탄 거 아니야?'가 두 번 들립니다(1138.5초, 1141.5초). 두 번째는 11번에서 녕이로 확인. <b>첫 번째도 한 말인가요? 누가 했나요?</b> 아니면 지울까요?"),
 (3530.89, 5, DUP, "<b>짱우</b>: 맞아. — 같은 말이 36초 뒤(원본 0:59:27)에 이미 있음. 이 자리 소리에는 없음(Whisper: '기다려봐'만 들림)."),
 (3532.69, 5, DUP, "<b>녕이</b>: 뭐? — b035 '모!'(원본 0:59:28)와 같은 말이 36초 앞에 잘못 놓임."),
 (3535.85, 7, DUP, "<b>녕이</b>: 너무 좁은데요? 선생님 너무 좁은데요? 선생님 너무... — 36번(원본 0:59:31)과 같은 말이 36초 앞에 잘못 놓임."),
 (3540.55, 6, DUP, "<b>녕이</b>: 우와! 아니 이거 뭐야? 이거 어떻게 피해? — 같은 말이 36초 뒤(원본 0:59:36)에 이미 있음."),
 (3576.96, 5, DUP, "<b>녕이</b>: 아니, 이거 뭐야? 이거 어떻게 피해? — 바로 앞 줄(3576.3초 '우와! 아니, 이거 뭐야?…')과 같은 말이 겹쳐 들어감."),
 (3582.48, 6, REAL, "<b>짱우</b>: 어, 뭐야? 잘못 눌렀다. 미안. — 지운 32번 말의 원래 자리. Whisper도 '어이 뭐야 잘못 눌렀다 미안 한 번 더 해야 한다'로 들음. <b>말·화자 맞나요?</b>"),
 (3587.24, 6, REAL, "<b>녕이</b>: 나 어떻게 하는 건지 모르겠는데? — 지운 33번 말의 원래 자리. Whisper도 같은 말로 들음. <b>말·화자 맞나요?</b>"),
 (3598.0, 5, REAL, "<b>녕이</b>: 아이 씨, 어떻게 피하는 거야? — 지운 34번 말의 원래 자리. Whisper도 '아이씨 뭐 어떻게 피하는 거야'로 들음. <b>말·화자 맞나요?</b>"),
]
cards = []
for i, (s, dur, tag, body) in enumerate(C, 1):
    name = f"d{i:02d}"; a = max(0, s - 2.0)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.2f}", "-t", f"{dur + 2:.2f}", "-i", str(MKV),
        "-filter_complex", "[0:a:1][0:a:2]amix=inputs=2:weights='1 0.7':normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a];[0:v]scale=-2:360,fps=30[v]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "32", "-maxrate", "450k", "-bufsize", "900k",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "80k", "-movflags", "+faststart", str(D / f"{name}.mp4")], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{s:.2f}", "-i", str(MKV), "-frames:v", "1",
        "-vf", "scale=-2:360", "-q:v", "6", str(D / f"{name}.jpg")], check=True)
    t = ed(s); where = f"새 영상 {mmss(t)}" if t is not None else "새 영상에서 잘린 구간"
    cards.append(f"<div class=c><span class=n>{name}</span> &nbsp;{where} <small>(원본 {hms(s)})</small><br>{tag}<br>"
                 f"<video src='{name}.mp4' controls preload='none' poster='{name}.jpg' playsinline style='width:100%;max-width:640px'></video><br>{body}</div>")
p = D / "모르는것.html"; L = p.read_text(encoding="utf-8").split("\n")
L = [l for l in L if not l.startswith("<div class=c><span class=n>d")]
i = max(j for j, l in enumerate(L) if l.startswith("<div class=c>")); L[i + 1:i + 1] = cards
p.write_text("\n".join(L), encoding="utf-8"); print(len(cards), sum((D / f"d{k:02d}.mp4").stat().st_size for k in range(1, len(C) + 1)) // 1024, "KB")
