#!/bin/sh
# v004 finished cut (user 2026-12-13 "완성본 만들어줘 거기서 수정해보자"): final_render_v004.sh + scene transition 05 + outro 01,
# rendered in 240 s pieces (low memory), stop if C: free < 5 GB. Original recording read only. usage: sh final_render_v004_full.sh <name> [--build-only]
set -e
S=/c/Users/YOU/scratchpad/tools; K=/c/Users/YOU/.claude/skills/smartdaddy-video-edit/scripts
E="C:/Users/YOU/Desktop/녹화파일/편집"; B="$E/06_build"; R="C:/Users/YOU/Desktop/hapbang-edit-project"; N=$1; P="$B/full_parts"; mkdir -p "$P"
disk() { py -3.12 -c "import shutil,sys;f=shutil.disk_usage('C:/').free;print('C free GB',round(f/1e9,1));sys.exit(f<5e9)" || { echo "STOP: C drive under 5GB"; exit 3; }; }
disk
py -3.12 -I -X utf8 $S/v4_overlays.py "$E"
TOT=$(py -3.12 -c "import json;print(sum(p['src_out']-p['src_in'] for p in json.load(open('$B/plan_final.json',encoding='utf-8'))['segments']))")
py -3.12 -I -X utf8 $S/render_subs.py "$E" "$R" "$TOT" B
py -3.12 -X utf8 "$R/scripts/v004_tools/game_card_v004.py" "$B" "$R"   # game card timed to the intro lines (user 2026-12-17)
disk
py -3.12 -X utf8 "$R/scripts/v004_tools/game_bed_v004.py" "$B"   # game sound bed (user 2026-12-20)
py -3.12 -X utf8 - "$B" "$TOT" "$R" <<'PY'
import json, sys
B, tot, R = sys.argv[1], float(sys.argv[2]), sys.argv[3]
GAME_DB = 3   # game track +3 dB: about 11 dB under the voices (before: none at all)
TR = "C:/Users/YOU/Desktop/녹화파일/편집/motion/전환05_흰부분.mp4"; TD = 1.667   # white part only of 전환_시험_05 (0.57-2.27 s): its first/last frames were game stills (user 2026-12-14)
ov = json.load(open(B + "/overlays.json", encoding="utf-8"))
ov = [o for o in ov if not (o["type"] == "text" and str(o.get("note", "")).startswith("sub:"))]
clips = json.load(open(B + "/clips.json", encoding="utf-8"))
cuts = [c["et"] for c in clips if c.get("gapcut")] or [c["et"] for c in clips if c["first"] and not c["cold"]][1:]   # centre of each muted gap (user 2026-12-14: silent transitions)
near = lambda t: next((x for x in cuts if abs(t - x) < 2.0), None)
out = []
TOP = ("상황 제목", "시간 점프", "이혼 콜백")   # white captions at the top of the screen: removed (user 2026-12-20 "하얀색으로 위에 뜨는 ... 자막 삭제")
for o in ov:
    if str(o.get("note", "")).startswith(TOP): continue   # their sounds go too
    x = near(o["at"]) if "시간 점프" in str(o.get("note", "")) else None
    if x is not None and o["type"] == "sfx": continue                       # transition 05 carries its own whoosh
    if x is not None and o["type"] == "text": o = dict(o, at=round(x + TD / 2 + 0.05, 2))   # '— 잠시 후 —' after the transition
    if o["type"] == "sfx" and o.get("note") == "타이틀" and o["file"].endswith("snap.wav"):   # intro paper sound 1 (user 2026-12-13)
        o = dict(o, file="C:/Users/YOU/Desktop/녹화파일/편집/sfx/intro_paper_1530.wav", at=round(o["at"] - 0.357 + 0.05, 3), db=0, note="타이틀(인트로 종이 1번)")
    out.append(o)
# transition sits exactly on the muted gap (end-of-scene room + lead-in room), never over kept speech/picture (user 2026-12-20)
for k, c in enumerate(clips):
    if not c.get("gapcut"): continue
    p = clips[k - 1] if k and clips[k - 1].get("gap") and not clips[k - 1].get("gapcut") else None
    a0 = p["et"] if p else c["et"]; d = c["et"] + c["d"] - a0
    if d < TD - 0.05: print("transition room short", round(a0, 2), round(d, 2))
    out.append(dict(type="motion", at=round(a0, 3), dur=TD, file=TR, fade=0.2, sound=False, note="장면 전환 05 (소리 없음: 사용자 2026-12-14)"))
out.append(dict(type="sfx", at=0.0, file=B + "/game_bed.wav", db=GAME_DB, note="게임 소리 (원본 all 트랙, 사용자 2026-12-20 게임소리 키우기)"))
out.insert(0, dict(type="motion", at=0.0, dur=round(tot, 3), file=B + "/subs_overlay.mov", fade=0, note="자막 트랙"))
out.append(json.load(open(B + "/gamecard/card_v004.json", encoding="utf-8")))   # game card above subtitles (game_card_v004.py)
out.append(json.load(open(B + "/gamecard/ace2_bed.json", encoding="utf-8")))    # ACE2 quiet bed under the card (user 2026-12-17)
json.dump(out, open(B + "/overlays_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(out), "overlays,", len(cuts), "transitions")
PY
py -3.12 -X utf8 $K/capcut_build.py --template 1210 --plan "$B/plan_final.json" --media "$B/source.mp4" --words "$B/words.json" --name "$N" --overlays "$B/overlays_final.json" --staging "$B/capcut_staging"
py -3.12 -I -X utf8 $S/v4_post.py "$B/capcut_staging/$N"
py -3.12 -X utf8 "$(dirname "$0")/patch_extra_media.py" "$B/capcut_staging/$N" || exit 1
[ "$2" = "--build-only" ] && { echo "build only: draft $B/capcut_staging/$N"; exit 0; }
a=0; i=0; : > "$P/list.txt"
while py -3.12 -c "import sys;sys.exit(not $a < $TOT - 0.01)"; do
  disk; b=$(py -3.12 -c "print(min($a+240,$TOT))")
  py -3.12 -X utf8 $S/preview_hq.py "$B/capcut_staging/$N/draft_content.json" "$P/p$i.mp4" --h 1080 --start $a --end $b
  echo "piece $i $a-$b done"; a=$b; i=$((i+1))
done
disk
# opening scene (ACE1 + paper) goes right after the cold open, before the title; outro = Pajama Party (user 2026-12-17)
py -3.12 -X utf8 "$R/scripts/v004_tools/music_scenes_v004.py" "$E" "$R"
OPEN="$E/motion/오프닝_ACE1_1080.mp4"; OUTRO="$E/motion/아웃트로_Pajama_1080.mp4"
COLD=$(py -3.12 -X utf8 -c "import json;print(next(o['at'] for o in json.load(open('$B/overlays_final.json',encoding='utf-8')) if o['type']=='text' and o.get('note')=='타이틀'))")
ins=""; f=""; c=""; j=0
while [ $j -lt $i ]; do ins="$ins -i $P/p$j.mp4"; f="$f[$j:v]fps=30,setsar=1[v$j];[$j:a]aresample=48000,aformat=channel_layouts=stereo[a$j];"; c="$c[v$j][a$j]"; j=$((j+1)); done
f="${f}${c}concat=n=$i:v=1:a=1[mv][ma];[mv]split[mv1][mv2];[ma]asplit[ma1][ma2];"
f="$f[mv1]trim=end=$COLD,setpts=PTS-STARTPTS[h];[ma1]atrim=end=$COLD,asetpts=PTS-STARTPTS[ha];[mv2]trim=start=$COLD,setpts=PTS-STARTPTS[t];[ma2]atrim=start=$COLD,asetpts=PTS-STARTPTS[ta];"
f="$f[$i:v]fps=30,setsar=1[ov];[$i:a]aresample=48000,aformat=channel_layouts=stereo[oa];[$((i+1)):v]fps=30,setsar=1[ev];[$((i+1)):a]aresample=48000,aformat=channel_layouts=stereo[ea];"
ffmpeg -hide_banner -loglevel error -y $ins -i "$OPEN" -i "$OUTRO" -filter_complex "${f}[h][ha][ov][oa][t][ta][ev][ea]concat=n=4:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
  -c:v h264_nvenc -preset p5 -rc vbr -cq 21 -b:v 0 -c:a aac -b:a 192k -movflags +faststart "$E/${N}_1080p.mp4"
echo "saved $E/${N}_1080p.mp4"
