"""Check scene captions / chapter labels / zoom spots against real frames with Gemini vision.
usage: py -3.12 -X utf8 verify_frames.py <edit_dir> <video.mkv>
out: 06_build/captions.json (fixed captions), 06_build/zoom_skip.json, 06_build/frame_check.md
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from google import genai
from google.genai import types

E, V = Path(sys.argv[1]), sys.argv[2]; O = E / "06_build"
offs = json.load(open(O / "map.json", encoding="utf-8"))
WORDS = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
TMP = Path(tempfile.mkdtemp())
def frame(t, name):
    p = TMP / name
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(t), "-i", V, "-frames:v", "1", "-vf", "scale=768:-2", "-q:v", "5", str(p)], check=False)
    return types.Part.from_bytes(data=p.read_bytes(), mime_type="image/jpeg")
def ask(parts, q):
    r = c.models.generate_content(model="gemini-3.8-flash", contents=parts + [q], config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
    return json.loads(r.text)
def hms(x): h, m, s = x.split(":"); return int(h) * 3600 + int(m) * 60 + int(s)

CAP = {1: "얼라듀오 인트로 찍기", 9: "천장 선풍기 날개 건너기", 13: "사과 무한 루프", 16: "보스 등장", 29: "패드 유저의 절규",
       32: "말벌 왕자님 평가", 34: "운전병 등극", 39: "신뢰 붕괴", 43: "엔딩"}
CH = {26: "나무 위", 39: "로즈의 방(우주)"}
seg_text = lambda a, b: " ".join(w[2].strip() for w in WORDS if a <= w[0] < b)
fixed, rep = {}, ["# 프레임 대조 결과\n"]
for m in offs:
    sc = m["cands"][0]
    if sc not in CAP and sc not in CH: continue
    a = m["src0"]; b = m["src1"]
    ts = [a + (b - a) * f for f in (0.1, 0.35, 0.6, 0.85)]
    parts = [frame(t, f"s{sc}_{k}.jpg") for k, t in enumerate(ts)]
    q = ("실제로 보고 들은 것만 적고, 안 들리면 (불확실), 모든 항목에 영상 시간 근거를 붙이고, 개수를 채우려고 지어내지 말 것.\nIt Takes Two 2인 분할 화면(왼쪽 녕이, 오른쪽 짱우)의 한 장면에서 뽑은 프레임 4장과 대화 일부다.\n"
         f"대화(자동 받아쓰기, 틀릴 수 있음): {seg_text(a, b)[:600]}\n"
         f"이 장면에 붙일 상황 제목 후보: \"{CAP.get(sc, '')}\" / 챕터 표시 후보: \"{CH.get(sc, '')}\"\n"
         "화면과 대화에 실제로 맞는지 판단해라. 틀리거나 화면에 없는 사물·행동(예: 자전거)을 말하면 고쳐라. 확실하지 않으면 무리하게 꾸미지 말고 짧고 사실적인 제목을 써라.\n"
         'JSON: {"screen":"화면 한 줄 설명","caption_ok":true,"caption":"최종 상황 제목(12자 안팎)","chapter_ok":true,"chapter":"최종 챕터 표시 또는 빈칸","sure":true}')
    try:
        r = ask(parts, q)
    except Exception as e:
        rep.append(f"- 장면 {sc}: 확인 실패 {str(e)[:80]}"); continue
    if sc in CAP: fixed[sc] = r.get("caption") or CAP[sc]
    rep.append(f"- 장면 {sc}: 화면 = {r.get('screen')} | 제목 '{CAP.get(sc, '')}' → '{fixed.get(sc, '')}' ({'OK' if r.get('caption_ok') else '수정'}) | 챕터 '{CH.get(sc, '')}' → '{r.get('chapter', '')}' | 확신 {r.get('sure')}")
    print(rep[-1], flush=True)
json.dump({str(k): v for k, v in fixed.items()}, open(O / "captions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

ZOOM = [("배치기", "0:26:30"), ("징그러", "1:49:30"), ("하얀", "2:41:30"), ("등", "3:36:35"), ("이혼하고", "0:22:50"),
        ("미안해", "0:46:00"), ("눈", "1:00:20"), ("에이", "3:24:45"), ("어떡해", "3:19:30"), ("점프", "2:18:10")]
skip = ["점프"]
for key, near in ZOOM[:-1]:
    cs = [w for w in WORDS if key in w[2] and abs(w[0] - hms(near)) < 30]
    if not cs: continue
    t = min(cs, key=lambda w: abs(w[0] - hms(near)))[0]
    parts = [frame(t + 0.5, f"z_{key}.jpg"), frame(t + 1.8, f"z2_{key}.jpg")]
    q = ("실제로 보고 들은 것만 적고, 안 들리면 (불확실), 모든 항목에 영상 시간 근거를 붙이고, 개수를 채우려고 지어내지 말 것.\n2인 분할 화면(왼쪽 녕이, 오른쪽 짱우)이다. 편집자가 이 순간 한쪽 화면 가운데를 1.5배 확대하려 한다. "
         f"말한 내용: '{key}' 근처.\n확대했을 때 캐릭터나 상황(사물·사건)이 화면 가운데에 보여서 의미가 있으면 ok=true, 화면이 어둡거나 아무것도 안 보이면 false. "
         '확대할 쪽도 골라라. JSON: {"ok":true,"side":"left|right","why":"한 줄"}')
    try:
        r = ask(parts, q)
    except Exception as e:
        rep.append(f"- 줌 {key}: 확인 실패"); continue
    if not r.get("ok"): skip.append(key)
    rep.append(f"- 줌 '{key}' ({near}): {'유지' if r.get('ok') else '삭제'} — {r.get('why')}"); print(rep[-1], flush=True)
json.dump(skip, open(O / "zoom_skip.json", "w", encoding="utf-8"), ensure_ascii=False)
(O / "frame_check.md").write_text("\n".join(rep), encoding="utf-8")
