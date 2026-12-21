"""v002: cold open + plan_final, per-speaker subtitles (as text overlays), captions, punchlines, zooms, sfx; weird-line report.
usage: py -3.12 -I v2_overlays.py <edit_dir>
"""
import json, re, sys
from pathlib import Path

E = Path(sys.argv[1]); O = E / "05_build"
plan = json.load(open(O / "plan.json", encoding="utf-8"))["segments"]
offs = json.load(open(O / "map.json", encoding="utf-8"))
WS = json.load(open(O / "words_spk.json", encoding="utf-8"))          # original time
SFX = str(E / "sfx") + "/"

REPL = [("알라뷰의 냥", "얼라듀오의 녕이"), ("알라뷰", "얼라듀오"), ("얼라뷰", "얼라듀오"), ("짱오", "짱우"), ("짱웅", "짱우"),
        ("냥입니다", "녕이입니다"), ("새끼", "X끼"), ("이 테이크 투", "잇 테이크 투"), ("녕입니다", "녕이입니다")]

def new_t(t):
    for m in offs:
        if m["src0"] <= t < m["src1"]:
            return m["new0"] + t - m["src0"]
    return None

# ── cold open ('이혼' lines) — find words in words_spk
def find_line(sub, near, win=40):
    segs = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
    c = [x for x in segs if sub in x["text"] and abs(x["start"] - near) < win]
    return min(c, key=lambda x: abs(x["start"] - near)) if c else None
COLD = [("이혼하고 싶어", 22 * 60 + 50), ("왜 이혼했는지 알겠다", 81 * 60 + 25), ("아직 이혼한 거 아니야", 81 * 60 + 27), ("난 좀 이혼하고 싶어", 138 * 60 + 13)]
cold = []
for txt, near in COLD:
    x = find_line(txt, near)
    if x and new_t(x["start"]) is not None:
        cold.append(dict(src_in=round(new_t(x["start"]) - 0.25, 3), src_out=round(new_t(x["end"]) + 0.35, 3), scene=0, first=not cold,
                         orig_in=x["start"] - 0.25, orig_out=x["end"] + 0.35))
full = cold + plan
json.dump(dict(segments=full), open(O / "plan_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# clip index in edit time
clips, t = [], 0.0
for k, p in enumerate(full):
    d = p["src_out"] - p["src_in"]
    clips.append(dict(k=k, et=t, d=d, o0=p["orig_in"], o1=p["orig_out"], scene=p["scene"], first=p.get("first")))
    t += d
TOTAL = t
cold_end = sum(c["d"] for c in clips[:len(cold)])

def ed(orig, from_k=len(cold)):
    for c in clips[from_k:]:
        if c["o0"] <= orig < c["o1"]:
            return round(c["et"] + orig - c["o0"], 3), c["k"]
    return None, None

# ── subtitles: words -> lines per speaker, broken at clip boundary / speaker change / pause / length
def norm(w): return re.sub(r"[^\w가-힣]", "", w)
lines = []
for c in clips:
    ws = [w for w in WS if c["o0"] <= (w[0] + w[1]) / 2 < c["o1"]]
    cur = None
    for w0, w1, w, spk, conf in ws:
        e0, e1 = c["et"] + w0 - c["o0"], c["et"] + min(w1, c["o1"]) - c["o0"]
        txt = w.strip()
        if not txt: continue
        brk = (cur is None or cur["spk"] != spk or e0 - cur["end"] > 0.7 or len(cur["text"]) + len(txt) > 24
               or re.search(r"[.?!]$", cur["text"]))
        if brk:
            if cur: lines.append(cur)
            cur = dict(spk=spk, start=e0, end=e1, text=txt, k=c["k"], conf=[conf], o0=w0, o1=w1)
        else:
            cur["text"] += " " + txt; cur["end"] = e1; cur["conf"].append(conf); cur["o1"] = w1
    if cur: lines.append(cur)

# ×N : repeated words inside a line, and identical consecutive lines (same speaker)
def collapse_words(s):
    toks = s.split(); out = []; i = 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and norm(toks[j + 1]) == norm(toks[i]) and norm(toks[i]): j += 1
        n = j - i + 1
        out.append(f"{toks[i].rstrip('.,!?')} ×{n}" if n >= 3 else " ".join(toks[i:j + 1])); i = j + 1
    return " ".join(out)
for L in lines: L["text"] = collapse_words(L["text"])
def rep(s):
    m = re.match(r"^(.*?) ×(\d+)$", s)
    if m: return m.group(1).rstrip(".,!?~ "), int(m.group(2))
    toks = [norm(t) for t in s.split()]
    if toks and toks[0] and all(t == toks[0] for t in toks): return s.split()[0].rstrip(".,!?~ "), len(toks)
    return s.rstrip(".,!?~ "), 1
merged = []
for L in lines:
    base, n1 = rep(L["text"])
    if merged:
        P = merged[-1]; pb, n0 = rep(P["text"])
        if P["spk"] == L["spk"] and norm(pb) == norm(base) and L["start"] - P["end"] < 2.0 and P["k"] == L["k"]:
            P["text"] = f"{pb} ×{n0 + n1}"; P["end"] = L["end"]; P["conf"] += L["conf"]; continue
    merged.append(L)
lines = merged
for L in lines:
    b, n = rep(L["text"])
    if n >= 3 and "×" not in L["text"]: L["text"] = f"{b} ×{n}"
for L in lines:
    for a, b in REPL: L["text"] = L["text"].replace(a, b)

# weird-line check
weird = []
SEGS = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
HALL = ("시청해", "구독", "좋아요", "자막", "MBC", "한글자막")
for L in lines:
    why = []
    if re.search(r"[A-Za-z]{3,}", L["text"]): why.append("영어/외국어")
    if re.search(r"[^\w\s가-힣.,!?~×'\"…-]", L["text"]): why.append("이상한 글자")
    if any(h in L["text"] for h in HALL): why.append("받아쓰기 환각 의심")
    if len(L["text"].replace(" ", "")) == 1 and L["end"] - L["start"] > 1.5: why.append("한 글자가 오래 표시")
    if min(L["conf"]) < 0.008: why.append("화자 애매")
    sg = [x for x in SEGS if x["start"] - 0.2 <= L["o0"] < x["end"] + 0.2]
    if sg and (sg[0].get("logprob", 0) < -0.85 or sg[0].get("no_speech", 0) > 0.6): why.append("발음 불명확(받아쓰기 자신 없음)")
    if why: weird.append((L, why))
drop = [L for L, why in weird if any(w in ("영어/외국어", "받아쓰기 환각 의심") for w in why)]
lines = [L for L in lines if L not in drop]
INTERJ = {"응", "어", "아", "음", "으", "오", "엥", "에", "헉", "네", "흠", "엇", "으음", "어어", "아아", "응응"}
n_before = len(lines)
lines = [L for L in lines if "×" in L["text"] or norm(L["text"].replace(" ", "")) not in INTERJ]
print("interjections removed", n_before - len(lines))

ov = []
for L in lines:
    st = round(L["start"] + 0.15, 3); du = max(0.8, round(L["end"] + 0.25 - st, 3))
    nxt = [M["start"] for M in lines if M["spk"] == L["spk"] and M["start"] > L["start"]]
    if nxt: du = max(0.5, min(du, round(nxt[0] + 0.15 - st - 0.02, 3)))
    # don't run past its clip (scene change -> new subtitle)
    c = clips[L["k"]]; du = max(0.4, min(du, round(c["et"] + c["d"] - st, 3)))
    x = 0.25 if L["spk"] == "녕이" else 0.75
    tx = L["text"]
    if len(tx) > 13 and " " in tx:
        sp = [i for i, ch in enumerate(tx) if ch == " "]
        i = min(sp, key=lambda i: abs(i - len(tx) / 2)); tx = tx[:i] + "\n" + tx[i + 1:]
    ov.append(dict(type="text", at=st, dur=du, text=tx, x=x, y=0.88, size=0.85, note=f"sub:{L['spk']}"))

def at_line(sub, near_hms, win=30):
    h, m, s_ = near_hms.split(":"); near = int(h) * 3600 + int(m) * 60 + int(s_)
    cs = [w for w in WS if sub.split()[0] in w[2] and abs(w[0] - near) < win]
    if not cs: return None, None
    w = min(cs, key=lambda w: abs(w[0] - near)); a, k = ed(w[0]); return a, w[3]

ov.append(dict(type="text", at=round(cold_end, 2), dur=2.6, text="커플이 '이혼 게임'을 하면 생기는 일", x=0.5, y=0.45, size=1.5, note="타이틀"))
ov.append(dict(type="sfx", at=round(cold_end, 2), file=SFX + "snap.wav", db=-18, note="타이틀"))
CAP = {1: "얼라듀오 인트로 찍기 (3트)", 9: "자전거 타는 법 모르는 사람들", 13: "사과 무한 루프", 16: "보스 등장", 29: "패드 유저의 절규",
       32: "말벌 왕자님 평가", 34: "운전병 등극", 39: "신뢰 붕괴", 43: "엔딩"}
for c in clips:
    if c["first"] and c["scene"] in CAP:
        ov.append(dict(type="text", at=round(c["et"] + 3.0, 2), dur=2.2, text=CAP[c["scene"]], x=0.5, y=0.1, size=0.9, note="상황 제목"))
        ov.append(dict(type="sfx", at=round(c["et"] + 3.0, 2), file=SFX + "click.wav", db=-22, note="상황 제목"))
PUN = [("누나", "0:23:23", "누나 언제 가? ×8"), ("일로", "0:26:47", "일로 와 이 X끼야"), ("그만", "0:47:30", "그만!!"),
       ("선생님", "1:00:30", "선생님…?"), ("패드", "2:11:05", "패드 개빡세!"),
       ("찐따", "2:28:15", "찐따 같아"), ("운전", "2:32:45", "운전 개잘함"), ("바보인가", "3:19:55", "바보인가?"),
       ("짱우다니까", "3:24:32", "딱 짱우다니까"), ("미친", "3:25:42", "미친! ×8")]
for key, near, show in PUN:
    a, spk = at_line(key, near)
    if a is None: print("skip punch", show); continue
    ov.append(dict(type="text", at=a, dur=1.4, text=show, x=0.5, y=0.45, size=1.6, note="펀치라인"))
    ov.append(dict(type="sfx", at=a, file=SFX + "pop.wav", db=-20, note="펀치라인"))
ZOOM = [("배치기", "0:26:30"), ("징그러", "1:49:30"), ("점프", "2:18:10"), ("하얀", "2:41:30"), ("등", "3:36:35"),
        ("이혼하고", "0:22:50"), ("미안해", "0:46:00"), ("눈", "1:00:20"), ("에이", "3:24:45"), ("어떡해", "3:19:30")]
zs = []
for key, near in ZOOM:
    a, spk = at_line(key, near)
    if a is None or any(abs(a - z) < 8 for z in zs): continue
    zs.append(a)
    ov.append(dict(type="zoom", at=round(a - 0.2, 2), dur=3.0, scale=1.8, x=0.25 if spk == "녕이" else 0.75, y=0.5, ramp=0.25,
                   out="smooth", note=f"반쪽 확대({spk})"))
# ── v003 additions
# 1) time-jump cards between scenes
prev_end = None
for c in clips[len(cold):]:
    if c["first"] and prev_end is not None:
        gap = c["o0"] - prev_end
        if gap > 120:
            m_ = int(gap // 60)
            txt = (f"{m_ // 60}시간 {m_ % 60}분 뒤" if m_ % 60 else f"{m_ // 60}시간 뒤") if m_ >= 60 else f"{m_}분 뒤"
            CH = {26: " · 챕터: 나무", 39: " · 챕터: 로즈의 방(우주)"}.get(c["scene"], "")
            ov.append(dict(type="text", at=round(c["et"] + 0.05, 2), dur=2.0, text=f"— {txt}{CH} —", x=0.5, y=0.12, size=0.8, note="시간 점프"))
            ov.append(dict(type="sfx", at=round(c["et"] + 0.05, 2), file=SFX + "whoosh.wav", db=-22, note="시간 점프"))
    prev_end = c["o1"]
# 2) '이혼 위기' callbacks
CALL = {9: "[이혼 위기 1단계]", 13: "[이혼 위기 2단계]", 29: "[이혼 위기 3단계]", 39: "[이혼 위기 최종 단계]"}
for c in clips:
    if c["first"] and c["scene"] in CALL:
        ov.append(dict(type="text", at=round(c["et"] + 6.0, 2), dur=2.5, text=CALL[c["scene"]], x=0.5, y=0.2, size=0.8, note="이혼 콜백"))
        ov.append(dict(type="sfx", at=round(c["et"] + 6.0, 2), file=SFX + "ding.wav", db=-24, note="이혼 콜백"))
ov.append(dict(type="text", at=round(TOTAL - 4.5, 2), dur=4.0, text="결과: 아직 이혼 안 함 (아마도)", x=0.5, y=0.45, size=1.3, note="엔딩 콜백"))
ov.append(dict(type="sfx", at=round(TOTAL - 4.5, 2), file=SFX + "snap.wav", db=-20, note="엔딩 콜백"))
# 3) BGM after the title, low under voices
ov.append(dict(type="bgm", at=round(cold_end, 2), end=round(TOTAL, 2), file=str(E / "bgm/cozy_lofi.wav"), db=-17, note="BGM(임시 자체제작)"))
# 4) reaction stickers (baked into video later)
EMO = {"누나 언제 가? ×8": "울음", "일로 와 이 X끼야": "화남", "그만!!": "화남", "선생님…?": "멍", "패드 개빡세!": "울음",
       "찐따 같아": "폭소", "운전 개잘함": "뿌듯", "바보인가?": "멍", "딱 짱우다니까": "폭소", "미친! ×8": "당황"}
ST = []
for key, near, show in PUN:
    a, spk = at_line(key, near)
    if a is None or show not in EMO: continue
    ST.append(dict(at=a, who="짱우" if show == "패드 개빡세!" else spk, emo=EMO[show], dur=1.8))
json.dump(ST, open(O / "stickers.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 5) subtitles during a zoom -> centered (keep speaker sign for coloring)
ZW = [(o["at"], o["at"] + o["dur"]) for o in ov if o["type"] == "zoom"]
for o in ov:
    if o.get("note", "").startswith("sub:") and any(o["at"] < b and o["at"] + o["dur"] > a for a, b in ZW):
        o["x"] = 0.499 if o["note"] == "sub:녕이" else 0.501
json.dump(ov, open(O / "overlays.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def mmss(t): return f"{int(t // 60)}:{int(t % 60):02d}"
R = ["# v003 자막 점검 목록\n", f"편집본 {mmss(TOTAL)} · 자막 {len(lines)}줄 (짱우 {sum(L['spk']=='짱우' for L in lines)}, 녕이 {sum(L['spk']=='녕이' for L in lines)})\n",
     "## 지운 줄 (받아쓰기가 지어낸 말로 보임)\n"] + [f"- {mmss(L['start'])} {L['spk']}: {L['text']}" for L in drop] + \
    ["\n## 확인 필요 (남겨 둠)\n"] + [f"- {mmss(L['start'])} {L['spk']}: {L['text']} — {', '.join(w)}" for L, w in weird if L not in drop]
json.dump([dict(t=round(L["start"], 2), spk=L["spk"], text=L["text"], why=w, dropped=L in drop) for L, w in weird], open(O / "flags.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
(O / "자막점검.md").write_text("\n".join(R), encoding="utf-8")
print(f"total {mmss(TOTAL)} lines {len(lines)} dropped {len(drop)} flagged {len(weird) - len(drop)} overlays {len(ov)} zooms {len(zs)}")
