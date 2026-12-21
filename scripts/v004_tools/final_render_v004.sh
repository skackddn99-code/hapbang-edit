#!/bin/sh
# v004 final render order (run only after the user OKs the teaser preview). 1080p, saved on the PC (no OneDrive, no CapCut --install).
# usage: sh final_render_v004.sh <name> [--test]   (--test: no subtitle track, first 20 s at 540p)
set -e
S=/c/Users/YOU/scratchpad/tools; K=/c/Users/YOU/.claude/skills/smartdaddy-video-edit/scripts
E="C:/Users/YOU/Desktop/녹화파일/편집"; B="$E/06_build"; R="C:/Users/YOU/Desktop/hapbang-edit-project"; N=$1
# 1) plan_final / overlays / subs (teaser = emph motion clips + flash, cut_edits, overrides)
py -3.12 -I -X utf8 $S/v4_overlays.py "$E"
TOT=$(py -3.12 -c "import json;print(sum(p['src_out']-p['src_in'] for p in json.load(open('$B/plan_final.json',encoding='utf-8'))['segments']))")
# 2) speaker subtitles -> transparent overlay video (edit time)
[ "$2" = "--test" ] || py -3.12 -I -X utf8 $S/render_subs.py "$E" "$R" "$TOT" B
# 3) overlays + subtitle track (motion at 0, under nothing: emph clips are hidden-subtitle spans anyway)
py -3.12 -X utf8 - "$B" "$TOT" "$2" <<'PY'
import json, sys
B, tot, test = sys.argv[1], float(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else ""
ov = json.load(open(B + "/overlays.json", encoding="utf-8"))
ov = [o for o in ov if not (o["type"] == "text" and str(o.get("note", "")).startswith("sub:"))]   # speaker subs come from subs_overlay.mov (as v004 draft), not CapCut text
if test != "--test": ov.insert(0, dict(type="motion", at=0.0, dur=round(tot, 3), file=B + "/subs_overlay.mov", fade=0, note="자막 트랙"))
json.dump(ov, open(B + "/overlays_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(ov), "overlays")
PY
# 4) CapCut draft in staging (not registered)  5) Korean font / subtitle look  6) render
py -3.12 -X utf8 $K/capcut_build.py --template 1210 --plan "$B/plan_final.json" --media "$B/source.mp4" --words "$B/words.json" --name "$N" --overlays "$B/overlays_final.json" --staging "$B/capcut_staging"
py -3.12 -I -X utf8 $S/v4_post.py "$B/capcut_staging/$N"
if [ "$2" = "--test" ]; then py -3.12 -X utf8 $K/preview.py "$B/capcut_staging/$N/draft_content.json" "$B/${N}.mp4" --h 540 --end 20
else py -3.12 -X utf8 $K/preview.py "$B/capcut_staging/$N/draft_content.json" "$E/${N}_1080p.mp4" --h 1080; fi
