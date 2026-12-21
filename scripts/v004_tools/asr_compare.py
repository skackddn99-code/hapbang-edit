"""Compare Gemini (current subtitle source) vs WhisperX vs stable-ts on user-confirmed lines (mic track, local only)."""
import json, re, sys
B = "C:/Users/YOU/Desktop/녹화파일/편집/06_build/"
src = open("tools/v4_overlays.py", encoding="utf-8").read()
src = src[:src.index("# user-confirmed overrides")]
sys.argv = ["x", r"C:\Users\YOU\Desktop\녹화파일\편집"]
g = {"__file__": "tools/v4_overlays.py"}; exec(compile(src, "v4pre", "exec"), g)
GEM = [(x["s"], x["e"], x["text"]) for x in g["ITEMS"]]          # Gemini lines before any user fix
WX = [tuple(w) for w in json.load(open("words_full_wx.json", encoding="utf-8"))]
ST = [tuple(w) for w in json.load(open("words_full_st.json", encoding="utf-8"))]
cur = json.load(open(B + "items_aligned.json", encoding="utf-8"))
OVR = json.load(open(B + "overrides.json", encoding="utf-8"))
norm = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", t)
def take(units, s, e, frac=0.5):
    out = []
    for a, b, t in units:
        ov = min(b, e) - max(a, s)
        if ov > 0 and ov >= frac * max(b - a, 0.05): out.append(t)
    return norm("".join(out))
def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]
truth = [x for x in cur if (x.get("user_ok") or x.get("fixed")) and x.get("sure", True) and norm(x["text"]) and "웅얼" not in x["text"]]
DIAL = ["글로", "일로", "요쯤", "그니까", "카나", "하노", "머하", "가믄", "할라"]
res = {k: dict(err=0, n=0, short_err=0, short_n=0, dial_err=0, dial_n=0) for k in ("gem", "wx", "st")}
rows = []
for x in truth:
    s, e = x["s"], x["e"]; T = norm(x["text"])
    hyp = dict(gem=take(GEM, s, e), wx=take(WX, s - 0.2, e + 0.2), st=take(ST, s - 0.2, e + 0.2))
    row = dict(s=round(s, 2), spk=x["speaker"], truth=x["text"])
    for k, h in hyp.items():
        d = lev(T, h); r = res[k]; r["err"] += d; r["n"] += len(T)
        if len(T) <= 4: r["short_err"] += d; r["short_n"] += len(T)
        if any(w in x["text"] for w in DIAL): r["dial_err"] += d; r["dial_n"] += len(T)
        row[k] = h; row[k + "_cer"] = round(d / len(T), 2)
    rows.append(row)
# lines the user said were never spoken: every del override, span = Gemini line it removed
none = []
for o in OVR:
    if not o.get("del"): continue
    h = [u for u in GEM if abs(u[0] - o["t"]) < o.get("win", 1.5) and o["del"] in u[2]]
    for a, b, t in h[:1]:
        none.append(dict(s=round(a, 2), gem=t, wx=take(WX, a, b), st=take(ST, a, b)))
out = dict(lines=len(truth), chars=res["gem"]["n"], none_lines=len(none))
for k, r in res.items():
    out[k] = dict(CER=round(r["err"] / r["n"], 3), short_CER=round(r["short_err"] / max(1, r["short_n"]), 3),
                  dial_CER=round(r["dial_err"] / max(1, r["dial_n"]), 3))
for k in ("wx", "st"):
    out[k]["none_made_text"] = sum(1 for z in none if len(z[k]) >= 2)
out["short_lines"] = sum(1 for x in truth if len(norm(x["text"])) <= 4)
out["dial_lines"] = sum(1 for x in truth if any(w in x["text"] for w in DIAL))
json.dump(dict(summary=out, rows=rows, none=none), open("asr_compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
for z in none: print("NONE", z)
