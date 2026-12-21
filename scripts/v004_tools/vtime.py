"""v002 edit time (mm:ss) -> original recording time, via v002 staged draft main track + map.json.
usage: py -3.12 -I -X utf8 v2time.py <edit_dir> mm:ss[-mm:ss] ...
"""
import json, sys
from pathlib import Path
E = Path(sys.argv[1]); O = E / "05_build"; import os; VER = os.environ.get("VER", "v002")
D = json.load(open(O / ("capcut_staging/얼라듀오_잇테이크투_" + VER + "/draft_content.json"), encoding="utf-8"))
offs = json.load(open(O / "map.json", encoding="utf-8"))
main = [t for t in D["tracks"] if t["type"] == "video"][0]["segments"]
def orig(et):
    us = et * 1e6
    for s in main:
        a, d = s["target_timerange"]["start"], s["target_timerange"]["duration"]
        if a <= us < a + d:
            src = (s["source_timerange"]["start"] + us - a) / 1e6
            for m in offs:
                if m["new0"] <= src < m["new0"] + (m["src1"] - m["src0"]):
                    return m["src0"] + src - m["new0"]
    return None
def p(x): m, s = x.split(":"); return int(m) * 60 + int(s)
def hms(t): t = int(t); return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"
for arg in sys.argv[2:]:
    a, _, b = arg.partition("-")
    oa = orig(p(a)); ob = orig(p(b)) if b else None
    print(arg, "->", hms(oa) if oa else None, "-", hms(ob) if ob else "", round(oa, 1) if oa else "", round(ob, 1) if ob else "")

if "--cuts" in sys.argv[2:3] or True:
    pass
def intervals(a, b):
    out = []; t = a
    while t < b:
        o = orig(t)
        if o is not None:
            if out and abs(o - out[-1][1]) < 0.25: out[-1][1] = o + 0.1
            else: out.append([o, o + 0.1])
        t += 0.1
    return [[round(x, 2), round(y, 2)] for x, y in out if y - x > 0.3]
