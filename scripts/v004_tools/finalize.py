"""Prepend cold open, write plan_final.json + overlays.json (edit-time 'at'), speakers.json for subtitle colors.
usage: py -3.12 -I finalize.py <edit_dir>
"""
import json, sys
from pathlib import Path

E = Path(sys.argv[1]); O = E / "04_build"
plan = json.load(open(O / "plan.json", encoding="utf-8"))["segments"]
offs = json.load(open(O / "map.json", encoding="utf-8"))
segs = json.load(open(E / "02_moments/segments_spk.json", encoding="utf-8"))

def new_t(t):
    for m in offs:
        if m["src0"] <= t < m["src1"]:
            return m["new0"] + t - m["src0"]
    raise ValueError(t)

def find(text, near, win=40):
    c = [x for x in segs if text in x["text"] and abs(x["start"] - near) < win]
    if not c:
        raise SystemExit(f"not found: {text} @ {near}")
    return min(c, key=lambda x: abs(x["start"] - near))

# cold open: '이혼' montage
COLD = [("이혼하고 싶어", 22 * 60 + 50), ("왜 이혼했는지 알겠다", 81 * 60 + 25), ("아직 이혼한 거 아니야", 81 * 60 + 27),
        ("난 좀 이혼하고 싶어", 138 * 60 + 13)]
cold = []
for txt, near in COLD:
    x = find(txt, near)
    cold.append(dict(src_in=round(new_t(x["start"]) - 0.25, 3), src_out=round(new_t(x["end"]) + 0.35, 3),
                     text=x["text"].strip(), cand=0, title="콜드 오픈", f0=[x.get("f0")]))
full = cold + plan
json.dump(dict(segments=full), open(O / "plan_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# edit-time index
edit, t = [], 0.0
for p in full:
    edit.append((t, p)); t += p["src_out"] - p["src_in"]
TOTAL = t
cold_end = sum(p["src_out"] - p["src_in"] for p in cold)

def at_src(orig):
    """edit time of an original-recording second (main body only)."""
    try:
        nt = new_t(orig)
    except ValueError:
        print("skip (not in A ranges):", orig); return None
    for et, p in edit[len(cold):]:
        if p["src_in"] <= nt < p["src_out"]:
            return round(et + nt - p["src_in"], 2)
    # in a removed pause -> next clip
    for et, p in edit[len(cold):]:
        if p["src_in"] >= nt:
            return round(et, 2)
    return None

def at_line(text, near):
    return at_src(find(text, near)["start"])

def hms(a):
    h, m, s = a.split(":"); return int(h) * 3600 + int(m) * 60 + int(s)

ov = []
# title card after cold open
ov.append(dict(type="text", at=round(cold_end, 2), dur=2.6, text="커플이 '이혼 게임'을 하면 생기는 일", x=0.5, y=0.45, size=1.5, note="타이틀"))
ov.append(dict(type="sfx", at=round(cold_end, 2), file=str(E / "sfx") + "/snap.wav", db=-18, note="타이틀"))

# editor captions (이도원식 상황 제목), top of screen, at candidate starts
CAP = {1: "인트로 찍기 (3트)", 9: "자전거 타는 법 모르는 사람들", 13: "사과 무한 루프", 16: "보스 등장", 29: "패드 유저의 절규",
       32: "말벌 왕자님 평가", 34: "운전병 등극", 39: "신뢰 붕괴", 43: "엔딩"}
for et, p in edit:
    if p.get("cand") in CAP and p.get("title"):
        ov.append(dict(type="text", at=round(et + 3.0, 2), dur=2.2, text=CAP[p["cand"]], x=0.5, y=0.1, size=0.9, note="상황 제목"))
        ov.append(dict(type="sfx", at=round(et + 3.0, 2), file=str(E / "sfx") + "/click.wav", db=-22, note="상황 제목"))

# punchline big text (max ~1/min)
PUN = [("러브", "0:07:28", None), ("누나 언제 가", "0:23:23", "누나 언제 가? ×8"), ("일로 와 이 새끼야", "0:26:47", None),
       ("그만 그만", "0:47:30", "그만!!"), ("헐", "0:51:20", "헐 ×15"), ("선생님?", "1:00:30", "선생님…?"),
       ("내가 늙었나", "1:08:20", "해냄!"), ("소리 너무 많이", "1:13:50", None), ("왜 이혼했는지", "1:21:25", None),
       ("나야 해냄", "1:51:40", "나야 해냄"), ("패드 개빡세", "2:11:05", "패드 개빡세!"), ("찐따", "2:28:15", None),
       ("나 운전 개 잘하는데", "2:32:45", "운전 개잘함"), ("개잘하죠", "2:42:00", None), ("바보인가", "3:19:55", "바보인가?"),
       ("딱 짱우다니까", "3:24:32", "딱 짱우다니까"), ("미친", "3:25:42", "미친! ×8"), ("중성화", "3:27:15", None)]
for txt, near, show in PUN:
    x = find(txt, hms(near), 30)
    a = at_src(x["start"])
    if a is None: continue
    ov.append(dict(type="text", at=a, dur=1.4, text=show or x["text"].strip(), x=0.5, y=0.5, size=1.6, note="펀치라인"))
    ov.append(dict(type="sfx", at=a, file=str(E / "sfx") + "/pop.wav", db=-20, note="펀치라인"))

# zoom to one half (left=냥/May, right=짱우/Cody) — speaker by pitch; suggestions only
ZOOM = [("배치기", "0:26:30"), ("왜 나한테 어그로", "1:04:40"), ("징그러", "1:49:30"), ("점프 있는 거 방금", "2:18:10"),
        ("하얀 색깔이 보인다는", "2:41:30"), ("우주 미아", "3:20:50"), ("왜 나한테만", "3:25:00"), ("등 돌린", "3:36:35")]
for txt, near in ZOOM:
    try:
        x = find(txt, hms(near), 30)
    except SystemExit:
        continue
    a = at_src(x["start"])
    if a is None: continue
    f0 = x.get("f0")
    side = 0.25 if (f0 and f0 > 190) else 0.75
    ov.append(dict(type="zoom", at=round(a - 0.2, 2), dur=3.0, scale=1.8, x=side, y=0.5, ramp=0.25, out="smooth",
                   note=f"반쪽 확대({'냥' if side < .5 else '짱우'} 추정)"))

json.dump(ov, open(O / "overlays.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# speaker per edit clip (for subtitle colors)
sp = []
for et, p in edit:
    f = [v for v in (p.get("f0") or []) if v]
    sp.append(dict(start=round(et, 3), end=round(et + p["src_out"] - p["src_in"], 3), f0=f))
json.dump(sp, open(O / "speakers.json", "w", encoding="utf-8"), indent=0)
n = {k: sum(1 for o in ov if o["type"] == k) for k in ("text", "sfx", "zoom")}
print(f"total {int(TOTAL // 60)}:{int(TOTAL % 60):02d} cold {cold_end:.1f}s overlays {n}")


