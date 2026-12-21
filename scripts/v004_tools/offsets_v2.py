"""Per-line Gemini offsets, step model: inside a scene Gemini's clock only jumps ahead (offset goes 0 -> -40 -> -81 ...).
Candidate offsets = values supported by >= 2 strong line matches in the scene (plus 0). Viterbi over lines with a
non-increasing offset path, scoring each line by text similarity to Whisper words at that offset. Writes gem_line_offsets.json."""
import json, re, sys, io, contextlib, bisect, difflib
from collections import Counter
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build/"
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
SO = json.load(open("scene_offset.json", encoding="utf-8"))["lines"]
W = {}
for k in ("st", "wx"):
    ws = sorted(json.load(open(f"words_full_{k}.json", encoding="utf-8"))); W[k] = ([w[0] for w in ws], [norm(w[2]) for w in ws])
def wt(k, a, b):
    ts, tx = W[k]; return "".join(tx[bisect.bisect_left(ts, a):bisect.bisect_right(ts, b)])
def sim(t, a, b):
    if len(t) < 2: return 0.0
    return max(difflib.SequenceMatcher(None, t, wt(k, a, b)).ratio() for k in W)
src = open("tools/v4_overlays.py", encoding="utf-8").read(); src = src[:src.index("# user-confirmed overrides")]
sys.argv = ["x", r"C:\Users\YOU\Desktop\녹화파일\편집"]; g = {"__file__": "tools/v4_overlays.py"}
import os
lo_path = B + "gem_line_offsets.json"; keep = None
if os.path.exists(lo_path): os.rename(lo_path, lo_path + ".tmp")   # old pipeline offsets for 'old'
try:
    with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, "v4pre", "exec"), g)
finally:
    if os.path.exists(lo_path + ".tmp"): os.rename(lo_path + ".tmp", lo_path)
OLD = {x["id"]: round(x["s"] - x["s_raw"], 2) for x in g["ITEMS"] if str(x.get("id", "")).startswith("scene")}
LO = {}; report = {}
for f in sorted(__import__("pathlib").Path(B + "gem").glob("scene_*.json")):
    raw = json.load(open(f, encoding="utf-8"))
    sc = [(f"{f.stem}:{i}", it) for i, it in enumerate(raw) if str(it.get("text", "")).strip()]
    strong = [SO[k]["d"] for i, it in sc for k in [f"{f.stem}|{round(it['s'], 2)}"] if k in SO and SO[k]["r"] >= 0.6]
    cnt = Counter(round(d) for d in strong)
    C = sorted({0} | {v for v in cnt if sum(c for u, c in cnt.items() if abs(u - v) <= 1) >= 2}, reverse=True)
    # refine each candidate to the median of its supporters
    C = sorted({round(sorted([d for d in strong if abs(d - v) <= 1.5] or [v])[len([d for d in strong if abs(d - v) <= 1.5] or [v]) // 2], 1) for v in C}, reverse=True)
    S = [[sim(norm(it["text"]), it["s"] + c - 0.3, it["e"] + c + 0.3) for c in C] for _, it in sc]
    n, m = len(sc), len(C)
    best = [[0.0] * m for _ in range(n)]; back = [[0] * m for _ in range(n)]
    for j in range(m): best[0][j] = S[0][j]
    for i in range(1, n):
        for j in range(m):   # C sorted descending: path index may only stay or increase (offset non-increasing)
            pj = max(range(j + 1), key=lambda q: best[i - 1][q]); best[i][j] = best[i - 1][pj] + S[i][j]; back[i][j] = pj
    j = max(range(m), key=lambda q: best[n - 1][q]); path = [0] * n
    for i in range(n - 1, -1, -1): path[i] = j; j = back[i][j]
    for (k, it), pj in zip(sc, path): LO[k] = dict(off=C[pj], old=OLD.get(k, 0.0))
    report[f.stem] = dict(candidates=C, steps=[(round(sc[i][1]["s"], 1), C[path[i]]) for i in range(n) if i == 0 or path[i] != path[i - 1]])
for v in LO.values():
    if abs(v["off"]) <= 2: v["off"] = 0.0   # small offsets are Whisper word-timing bias; keep Gemini time (earlier user check)
json.dump(LO, open(lo_path, "w", encoding="utf-8"), indent=0)
for k, v in report.items(): print(k, v)
mv = [v for v in LO.values() if abs(v["off"] - v["old"]) > 1]
print("scene lines", len(LO), "move >1s", len(mv), "move >10s", sum(abs(v["off"] - v["old"]) > 10 for v in LO.values()))
