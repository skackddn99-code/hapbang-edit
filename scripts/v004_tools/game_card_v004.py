# v004 game intro card (user 2026-12-17: "초반에 인사하고 그후에 게임설명을 하거든? 거기 옆에 띄어주면 좋을꺼같아").
# Times follow the dialogue, not fixed seconds: the card appears when the line "잇 테이크 투입니다" starts and disappears
# when the line ending "가져왔습니다" ends (in 완성본3 that was 0:36.1-0:53.6). If recordings shift the timeline, the same lines
# keep the card in place. Card = confirmed design 채널디자인/게임소개카드/카드_잇테이크투.png, cropped and scaled to 80 %,
# placed top-left (moved from top-right on user request 2026-12-17). 0.4 s fade + small rise in, 0.4 s fade out, baked into the mov.
# usage: py -3.12 game_card_v004.py <06_build dir> <repo dir>   -> writes <06_build>/gamecard/card_v004.mov and card_v004.json
import json, subprocess, sys
B, R = sys.argv[1], sys.argv[2]
START_LINE, END_LINE = "잇 테이크 투", "가져왔습니다"
subs = json.load(open(B + "/subs.json", encoding="utf-8"))
flat = lambda s: s["text"].replace("\n", " ")
st = next(s["s"] for s in subs if START_LINE in flat(s))
en = next(s["e"] for s in subs if s["s"] > st and END_LINE in flat(s))
out = B + "/gamecard/card_v004.mov"
if len(sys.argv) > 4:                # preview only: given start/end seconds of an older render, separate file
    st, en, out = float(sys.argv[3]), float(sys.argv[4]), B + "/gamecard/card_v004_preview.mov"
dur = round(en - st, 3)
png = R + "/채널디자인/게임소개카드/카드_잇테이크투.png"
CROP = "crop=770:450:40:40"          # card box (x64 y64 w720) plus its shadow
SC, X, Y = 0.8, 40, 170              # 616x360 card, 40 px from the left edge, just under the top black bar (user 2026-12-17: 왼쪽위로)
f = (f"[1:v]format=rgba,{CROP},scale=iw*{SC}:ih*{SC},fade=t=in:st=0:d=0.4:alpha=1,"
     f"fade=t=out:st={dur - 0.4:.3f}:d=0.4:alpha=1[c];"
     f"[0:v][c]overlay=x={X}:y='{Y}+if(lt(t,0.4),12*(1-t/0.4),0)':format=auto,format=argb")
import os; os.makedirs(B + "/gamecard", exist_ok=True)
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                f"color=c=black@0.0:s=1920x1080:r=30:d={dur},format=rgba", "-loop", "1", "-framerate", "30", "-t", str(dur),
                "-i", png, "-filter_complex", f, "-c:v", "qtrle", out], check=True)
if len(sys.argv) <= 4:
    json.dump(dict(type="motion", at=round(st, 3), dur=dur, file=out, fade=0, sound=False,
                   note="게임 소개 카드 (대사 '잇 테이크 투입니다' 시작 ~ '가져왔습니다' 끝)"),
              open(B + "/gamecard/card_v004.json", "w", encoding="utf-8"), ensure_ascii=False)
    # ACE Music outro_2 as a quiet bed under the card (user 2026-12-17 "저렇게 넣는거 괜찮은거 같으니깐 저거 그대로 쓰자"):
    # same as 미리보기_게임카드_ACE2배경: song from 0, -19 dB, 1 s fade in, 1.2 s fade out, card length
    bed = B + "/gamecard/ace2_bed.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", "D:/아웃트로/ace_music/outro_2.flac", "-af",
                    f"atrim=0:{dur},aformat=sample_rates=48000:channel_layouts=stereo,volume=-19dB,afade=t=in:d=1.0,"
                    f"afade=t=out:st={dur - 1.2:.3f}:d=1.2", bed], check=True)
    json.dump(dict(type="sfx", at=round(st, 3), file=bed, db=0, note="게임 소개 카드 배경음 (ACE2)"),
              open(B + "/gamecard/ace2_bed.json", "w", encoding="utf-8"), ensure_ascii=False)
print("game card", st, "->", en, f"({dur}s)")
