"""Per-line Gemini offset (piecewise): own match if strong, else nearby strong anchors in the same scene.
Then: (2) never-said lines re-tested at the new time, (3) how many lines would move and which user overrides are affected. Read-only."""
import json, re, sys, statistics, difflib, bisect
from pathlib import Path
sys.path.insert(0, ".")
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build")
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
SO = json.load(open("scene_offset.json", encoding="utf-8"))["lines"]
W = {}
for k in ("st", "wx"):
    ws = sorted(json.load(open(f"words_full_{k}.json", encoding="utf-8"))); W[k] = ([w[0] for w in ws], [norm(w[2]) for w in ws])
def wt(k, a, b):
    ts, tx = W[k]; return "".join(tx[bisect.bisect_left(ts, a):bisect.bisect_right(ts, b)])
sim = lambda t, a, b: max(difflib.SequenceMatcher(None, t, wt(k, a, b)).ratio() for k in W)
NEW = {}
for f in sorted((B / "gem").glob("scene_*.json")):
    sc = [it for it in json.load(open(f, encoding="utf-8")) if str(it.get("text", "")).strip()]
    anc = [(it["s"], SO[k]["d"]) for it in sc for k in [f"{f.stem}|{round(it['s'], 2)}"] if k in SO and SO[k]["r"] >= 0.75]
    for it in sc:
        k = f"{f.stem}|{round(it['s'], 2)}"
        if k in SO and SO[k]["r"] >= 0.8: off = SO[k]["d"]; how = "own"
        else:
            before = [d for s, d in anc if s <= it["s"]][-2:]; after = [d for s, d in anc if s > it["s"]][:2]
            near = before + after
            if before and after and abs(statistics.median(before) - statistics.median(after)) > 3:
                near = before  # step lies after this line: trust the earlier anchors
            off = statistics.median(near) if near else 0.0; how = "anchor"
        NEW[(round(it["s"], 2), norm(it["text"])[:10])] = (off, how)
items = json.load(open(B / "items_aligned.json", encoding="utf-8"))
# current applied offsets (scene items only)
moved = []
for x in items:
    if x.get("gapfill") or "s_raw" not in x: continue
    k = (round(x["s_raw"], 2), norm(x["text"])[:10])
    if k not in NEW: continue
    cur = x["s"] - x["s_raw"]; new = NEW[k][0]
    if abs(cur - new) > 1.0 and not x.get("user_ok"): moved.append(dict(s=x["s"], s_raw=x["s_raw"], cur=round(cur, 1), new=new, text=x["text"], spk=x["speaker"]))
# never-said lines (user answers): find their raw time in the pre-override Gemini items
src = open("tools/v4_overlays.py", encoding="utf-8").read(); src = src[:src.index("# user-confirmed overrides")]
sys.argv = ["x", r"C:\Users\YOU\Desktop\녹화파일\편집"]; g = {"__file__": "tools/v4_overlays.py"}
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, "v4pre", "exec"), g)
GEM = g["ITEMS"]
P = json.load(open("batch2_plan.json", encoding="utf-8"))
never = [(r, t, m) for r, t, m in P["dele"]] + [("5번", 1114.94, "떨어졌어")]
res = []
for r, t, m in never:
    h = [x for x in GEM if abs(x["s"] - t) < 0.1 and m in x["text"]]
    if not h: res.append(dict(row=r, note="원 줄 못 찾음")); continue
    x = h[0]
    if x.get("gapfill"): res.append(dict(row=r, t=t, text=x["text"], note="빈 구간 줄(장면 보정 대상 아님)")); continue
    k = (round(x["s_raw"], 2), norm(x["text"])[:10]); off, how = NEW.get(k, (None, None))
    if off is None: res.append(dict(row=r, t=t, text=x["text"], note="장면 줄 못 찾음")); continue
    nt = x["s_raw"] + off; T = norm(x["text"])
    r_new = sim(T, nt - 0.3, x["e"] - x["s"] + nt + 0.3) if T else 0
    twin = [y for y in items if abs(y["s"] - nt) < 2.5 and y is not None and difflib.SequenceMatcher(None, T, norm(y["text"])).ratio() >= 0.6 and abs(y["s"] - x["s"]) > 2.5]
    res.append(dict(row=r, t=round(t, 2), raw=round(x["s_raw"], 2), cur_off=round(x["s"] - x["s_raw"], 1), new_off=off, new_t=round(nt, 2),
                    whisper_match=round(r_new, 2), twin=[(round(y["s"], 2), y["speaker"], y["text"], bool(y.get("user_ok"))) for y in twin],
                    real_elsewhere=bool(r_new >= 0.6 or twin)))
OV = json.load(open(B / "overrides.json", encoding="utf-8"))
moved_t = {round(m["s"], 2) for m in moved}
hit = [o for o in OV if "t" in o and any(abs(o["t"] - t) < o.get("win", 1.5) for t in moved_t)]
out = dict(moved=len(moved), moved_list=moved, never=res, overrides_hit=hit)
json.dump(out, open("realign_plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lines that would move >1s (not user-confirmed):", len(moved))
from collections import Counter
print(Counter(round(m["new"] - m["cur"]) for m in moved).most_common(8))
print("overrides touching moved lines:", len(hit))
for o in hit: print("  ", json.dumps(o, ensure_ascii=False)[:160])
for z in res: print(z)
