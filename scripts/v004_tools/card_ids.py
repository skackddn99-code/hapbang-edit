"""Map each card of 모르는것.html to its subtitle line id (by 원본 time + speaker + text). Writes 06_build/card_ids.json."""
import json, re, difflib
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build/"
H = "C:/Users/YOU/Desktop/hapbang-edit-project/편집결과/v004/모르는것.html"
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t or "")
it = json.load(open(B + "items_aligned.json", encoding="utf-8"))
out = {}
for l in open(H, encoding="utf-8").read().split("\n"):
    if not l.startswith("<div class=c>"): continue
    n = re.search(r"<span class=n>([^<]+)</span>", l).group(1)
    m = re.search(r"원본 (\d+):(\d\d):(\d\d)", l)
    t = re.sub(r"<video.*?</video>", "", l); t = re.sub(r"<[^>]+>", " ", t)
    sm = re.search(r"(녕이|짱우)\s*:\s*(.+?)(?:\s\(|\s시간 보정|\s소리에|$)", t)
    if not m or not sm: out[n] = dict(id=None, o=None, text=None, done="✔" in l); continue
    o = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]); spk, tx = sm[1], sm[2].strip()
    c = [x for x in it if abs(x["s"] - (o + 2)) < 3.5]
    sc = lambda x: difflib.SequenceMatcher(None, norm(x["text"]), norm(tx)).ratio() - abs(x["s"] - (o + 2)) * 0.05 + (0.1 if x["speaker"] == spk else 0)
    best = max(c, key=sc) if c else None
    ok = best is not None and difflib.SequenceMatcher(None, norm(best["text"]), norm(tx)).ratio() >= 0.6
    out[n] = dict(id=best.get("id") if ok else None, o=o, spk=spk, text=tx, done="✔" in l)
json.dump(out, open(B + "card_ids.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(out), "cards; no id:", [k for k, v in out.items() if not v["id"] and not v["done"]][:40])
for k in "b002 b004 b005 b007 d01 a02 b017 c01 b018 a09 b019 b020 c03 b021 c04 a10 b024".split(): print(k, out[k]["id"], out[k]["text"])
