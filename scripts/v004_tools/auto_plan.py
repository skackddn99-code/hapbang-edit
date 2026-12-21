"""Plan (do not apply) automatic speaker/start fixes for unconfirmed v004 lines using the rules that passed on the 20 confirmed lines:
  speaker: Nemotron-3-Diarization label is one of the two main voices -> that speaker (auto); other label / no voice -> table
  start  : WhisperX / stable-ts(large-v3) / stable-ts(turbo): >=2 tools' nearest word start (within +-1 s) agree within 0.3 s -> mean (auto); else table
  no-speech: Gemini-only line where no tool has a word within the line span (+-0.5 s) and Nemotron finds no voice -> table '안 한 말일 수 있음'
Writes scratchpad/auto_plan.json; prints counts. Nothing in 06_build is touched."""
import os, json, re, itertools
from collections import Counter
SP = os.path.join(os.path.dirname(__file__), ".."); B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build"
J = lambda p: json.load(open(p, encoding="utf-8"))
items = J(f"{B}/items_aligned.json"); gem = J(f"{B}/gem_only.json")
G = {round(x["s"], 2): x for x in gem}
turns = J(os.path.join(SP, "diar_full_nemo.json"))
W = {k: J(os.path.join(SP, f"words_full_{k}.json")) for k in ("wx", "st", "turbo") if os.path.exists(os.path.join(SP, f"words_full_{k}.json"))}
norm = lambda s: re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
key = lambda it: f"{it.get('s_raw', it['s']):.2f}|{norm(it['text'])[:12]}"
def lab(s, e):
    c = Counter()
    for a, b, l in turns:
        ov = min(b, e) - max(a, s)
        if ov > 0: c[l] += ov
    return c
# label -> name from user-confirmed spans (the 20 confirmed lines)
GT = [(g["s"], g["e"], g["spk"]) for g in json.load(open("C:/Users/YOU/Desktop/녹화파일/편집/06_build/gt_confirmed.json", encoding="utf-8"))]  # 사용자 확인 줄 전부
tot = Counter()
for a, b, l in turns: tot[l] += b - a
main = [l for l, _ in tot.most_common(2)]
best = (-1, None)
for a, b in itertools.permutations(main, 2):
    mp = {a: "녕이", b: "짱우"}
    sc = sum(1 for s, e, g in GT if (c := lab(s, e)) and mp.get(c.most_common(1)[0][0]) == g)
    if sc > best[0]: best = (sc, mp)
MP = best[1]
print("nemo labels total sec", {k: round(v) for k, v in tot.items()}, "| mapping", MP, "| GT agree", best[0], "/ 20")
def near(ws, s):
    c = [w[0] for w in ws if abs(w[0] - s) <= 1.0]
    return min(c, key=lambda t: abs(t - s)) if c else None
def onset(s):
    v = [near(ws, s) for ws in W.values()]; v = [x for x in v if x is not None]
    best = None
    for i, j in itertools.combinations(range(len(v)), 2):
        if abs(v[i] - v[j]) <= 0.3:
            m = (v[i] + v[j]) / 2
            if best is None or abs(m - s) < abs(best - s): best = m
    return best, len(v)
def heard(s, e):
    return any(s - 0.5 <= w[0] <= e + 0.5 for ws in W.values() for w in ws)
plan = []; C = Counter()
for it in items:
    g = G.get(round(it["s"], 2))
    if g is None or g["user_ok"] or it.get("fixed") or it.get("user_ok"): C["확인/수정된 줄(손대지 않음)"] += 1; continue
    s, e = it["s"], it["e"]; c = lab(s, e); top = c.most_common(1)[0][0] if c else None
    share = c[top] / sum(c.values()) if c else 0
    spk = MP.get(top) if top and share >= 0.6 else None   # clear majority only (0.6: 16/16 on confirmed lines)
    o, n = onset(s)
    nospeech = not heard(s, e) and not c
    gem_only = g.get("ov", 0) < 0.2  # same split as the earlier 190 Gemini-only count
    r = dict(key=key(it), s=s, e=e, text=it["text"], cur_spk=it["speaker"], auto_spk=spk, nemo=top, share=round(share, 2), auto_onset=None if o is None else round(o, 2),
             tools=n, gem_only=gem_only, nospeech=nospeech)
    plan.append(r)
    C["대상"] += 1
    if spk is None: C["화자: 표로(Nemotron 못 정함)"] += 1
    elif spk != it["speaker"]: C["화자: 자동 변경"] += 1
    else: C["화자: 지금과 같음(자동 확인)"] += 1
    if o is None: C["시작: 표로(도구 갈림/못 들음)"] += 1
    else: C["시작: 자동"] += 1
    if nospeech and gem_only: C["안 한 말일 수 있음(Gemini만·도구 모두 못 들음)"] += 1
json.dump(plan, open(os.path.join(SP, "auto_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for k, v in C.items(): print(f"{k}: {v}")
