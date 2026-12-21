import json, re, sys
S = json.load(open(sys.argv[1], encoding="utf-8"))
W = lambda t: sum(0.5 if (c.isascii() or not ('가' <= c <= '힣' or '\u3131' <= c <= '\u318e')) and not c.isdigit() else 1 for c in t)  # Hangul/digits 1, latin/space/punct 0.5
R = lambda t: len(re.sub(r"[\s]", "", t))
c = dict(line16=0, lines3=0, top_longer=0, cps14=0, min083=0, max7=0, endpunct=0, dots=0, ex=[])
for s in S:
    L = s["text"].split("\n"); d = s["e"] - s["s"]
    if any(W(l) > 16 for l in L): c["line16"] += 1; c["ex"].append(("16", round(s["s"],1), s["text"].replace("\n"," / ")))
    if len(L) > 2: c["lines3"] += 1
    if len(L) == 2 and W(L[0]) > W(L[1]) + 1: c["top_longer"] += 1
    if R(s["text"]) / d > 14: c["cps14"] += 1; c["ex"].append(("cps", round(s["s"],1), round(R(s["text"])/d,1), s["text"].replace("\n"," / ")))
    if d < 5/6 - 1e-3: c["min083"] += 1
    if d > 7.001: c["max7"] += 1
    if any(re.search(r"[.,]$", l.strip()) for l in L): c["endpunct"] += 1
    if "..." in s["text"] or "…" in s["text"]: c["dots"] += 1
ex = c.pop("ex"); print(len(S), c)
for e in ex[:int(sys.argv[2]) if len(sys.argv) > 2 else 15]: print(e)
