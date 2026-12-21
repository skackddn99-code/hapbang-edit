"""Local sync check (no Gemini): 30 subtitles spread evenly over the edit; subtitle start vs Whisper start of the line's first word
(stable-ts + WhisperX on the mic track, +-2 s). Lines whose first word Whisper did not hear are listed as 'cannot judge locally'."""
import json, re, bisect
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build/"
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
S = json.load(open(B + "subs.json", encoding="utf-8")); C = json.load(open(B + "clips.json", encoding="utf-8"))
def orig(t):
    for c in C:
        if c["et"] <= t < c["et"] + c["d"]: return c["o0"] + t - c["et"]
W = sorted(tuple(w) for k in ("st", "wx") for w in json.load(open(f"words_full_{k}.json", encoding="utf-8")))
WT = [w[0] for w in W]
cand = [v for v in S if v.get("key") and len(norm(v["text"])) >= 2 and "(" not in v["text"]]
step = len(cand) / 30; pick = [cand[int(i * step)] for i in range(30)]
rows = []
for v in pick:
    o = orig(v["s"]); k = norm(v["text"])[:2]
    i, j = bisect.bisect_left(WT, o - 2), bisect.bisect_right(WT, o + 2)
    hit = [w for w in W[i:j] if norm(w[2]).startswith(k[:2]) or (len(k) >= 2 and k[:2] in norm(w[2]))]
    if not hit: rows.append(dict(et=round(v["s"], 1), o=round(o, 1), spk=v["spk"], text=v["text"][:20], d=None)); continue
    w = min(hit, key=lambda w: abs(w[0] - o)); rows.append(dict(et=round(v["s"], 1), o=round(o, 1), spk=v["spk"], text=v["text"][:20], d=round(o - w[0], 2)))
J = [r for r in rows if r["d"] is not None]
print("checked", len(rows), "judged locally", len(J), "within ±0.3s", sum(abs(r["d"]) <= 0.3 for r in J),
      "early(<-0.3)", sum(r["d"] < -0.3 for r in J), "late(>0.3)", sum(r["d"] > 0.3 for r in J))
for r in rows: print(r)
json.dump(rows, open("sync30.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
