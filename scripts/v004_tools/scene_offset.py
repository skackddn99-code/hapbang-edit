"""Per-scene Gemini time offset, re-estimated by matching each Gemini line's full text to Whisper words (stable-ts + WhisperX, mic track)
within +-90 s, voting in 0.5 s bins. Compares with the offset currently applied. Read-only: writes scene_offset.json only."""
import json, re, bisect, difflib, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build")
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
W = {}
for k in ("st", "wx"):
    ws = sorted(json.load(open(f"words_full_{k}.json", encoding="utf-8")))
    W[k] = ([w[0] for w in ws], [norm(w[2]) for w in ws])
def wtext(k, a, b):
    ts, tx = W[k]; i = bisect.bisect_left(ts, a); j = bisect.bisect_right(ts, b); return "".join(tx[i:j])
def sim(t, a, b):
    return max(difflib.SequenceMatcher(None, t, wtext(k, a, b)).ratio() for k in W)
def best_off(t, s, e, span=90, step=0.5):
    best = (0, None)
    d = -span
    while d <= span:
        r = sim(t, s + d - 0.3, e + d + 0.3)
        if r > best[0]: best = (r, d)
        d += step
    return best
items = json.load(open(B / "items_aligned.json", encoding="utf-8"))
applied = {}
for x in items:
    if not x.get("gapfill") and "s_raw" in x and not x.get("user_ok"): applied[(round(x["s_raw"], 2), norm(x["text"])[:8])] = x["s"] - x["s_raw"]
out = {}; LINES = {}
for f in sorted((B / "gem").glob("scene_*.json")):
    sc = [it for it in json.load(open(f, encoding="utf-8")) if len(norm(str(it.get("text", "")))) >= 4 and it.get("speaker") in ("짱우", "녕이")]
    if not sc: continue
    votes = []
    for it in sc:
        t = norm(it["text"]); r, d = best_off(t, it["s"], it["e"])
        LINES[(f.stem, round(it["s"], 2))] = dict(text=it["text"], r=round(r, 2), d=d)
        if r >= 0.6: votes.append(d)
    ap = [v for (s, k), v in applied.items() if sc[0]["s"] - 1 <= s <= sc[-1]["e"] + 1]
    if votes:
        c = Counter(round(v * 2) / 2 for v in votes); mode, _ = c.most_common(1)[0]
        sup = sum(1 for v in votes if abs(v - mode) <= 1.5)
    else: mode, sup = None, 0
    out[f.stem] = dict(t0=round(sc[0]["s"], 1), t1=round(sc[-1]["e"], 1), lines=len(sc), matched=len(votes), new_off=mode, support=sup,
                       applied=round(statistics.median(ap), 1) if ap else None)
    print(f.stem, out[f.stem], flush=True)
json.dump(dict(scenes=out, lines={f"{a}|{b}": v for (a, b), v in LINES.items()}), open("scene_offset.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
