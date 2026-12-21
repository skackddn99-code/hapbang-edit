"""Pick each subtitle line's start by consensus of independent estimates (2026-12-13). Never changes text.
sources: onsets.json (earlier short-window Whisper, user spot-checked), onsets_v3.json (Whisper pass, window-edge starts dropped),
onsets_fa.json (wav2vec2 forced alignment), whole-recording Whisper words st / wx (first syllables match, nearest within 2.5 s).
A start is accepted when >= 2 sources fall within 0.3 s (median of the largest such group). End = matched Whisper end when it agrees, else shifted with the start.
out: 06_build/onsets_cons.json {key: {s, e, n, src, old_s, old_e, id, text}}"""
import json, re, sys, numpy as np
from collections import Counter
from pathlib import Path
SC = Path(__file__).resolve().parent.parent; O = Path(sys.argv[1]) / "06_build"
V = json.load(open(O / "onsets_v3.json", encoding="utf-8")); FA = json.load(open(O / "onsets_fa.json", encoding="utf-8")); ON = json.load(open(O / "onsets.json", encoding="utf-8"))
WS = {k: sorted(tuple(w) for w in json.load(open(SC / f"words_full_{k}.json", encoding="utf-8"))) for k in ("st", "wx")}
nc = lambda t: re.sub(r"[^가-힣a-zA-Z0-9]", "", re.sub(r"\([^)]*\)|×\d+", "", t))
OUT = {}
C = json.load(open(O / "clips.json", encoding="utf-8"))
items = list(V.values())
def why_not(v, s, best, c):
    """guards (2026-12-13 check): repeated phrase nearby, past own clip end, contradicts the earlier measured onset"""
    if any(o is not v and nc(o["text"]) and (nc(o["text"]) in nc(v["text"]) or nc(v["text"]) in nc(o["text"])) and abs(o["old_s"] - v["old_s"]) < 4 for o in items):
        return "같은 말이 4초 안에 또 있음"
    home = next((c_ for c_ in C if c_["o0"] <= v["old_s"] < c_["o1"]), None)
    if home and s > home["o1"] - 0.5: return "옮기면 컷 끝을 넘음"
    if "old_whisper" in c and "old_whisper" not in best and abs(c["old_whisper"] - s) > 0.6 and len(best) < 3: return "앞서 잰 시작과 다르고 근거 2개뿐"
    return None
for k, v in V.items():
    c = {}
    if k in ON and ON[k]["t"] is not None: c["old_whisper"] = ON[k]["t"]
    if v["s"] is not None and v["s"] - max(0, v["old_s"] - 2.0) > 0.1: c["whisper_v3"] = v["s"]
    if FA.get(k, {}).get("s") is not None: c["force_align"] = FA[k]["s"]
    head = nc(v["text"])[:2]
    for nm, W in WS.items():
        m = [w[0] for w in W if abs(w[0] - v["old_s"]) < 2.5 and nc(w[2])[:2] == head]
        if head and m: c["global_" + nm] = min(m, key=lambda t: abs(t - v["old_s"]))
    best = []
    for a in c.values():
        g = [n_ for n_, t in c.items() if 0 <= t - a <= 0.3]
        if len(g) > len(best): best = g
    s = float(np.median([c[n_] for n_ in best])) if len(best) >= 2 else None
    w = why_not(v, s, best, c) if s is not None else "근거가 2개 이상 안 맞음"
    if w is None:
        e = max(v["old_e"] + (s - v["old_s"]), v["e"] if (v["e"] is not None and "whisper_v3" in best) else 0)   # never shorter than before (short ends squeezed out sentence chunks)
        OUT[k] = dict(s=round(s, 2), e=round(max(e, s + 0.3), 2), n=len(best), src=best, cands={a: round(b, 2) for a, b in c.items()}, old_s=v["old_s"], old_e=v["old_e"], id=v["id"], text=v["text"])
    else:
        OUT[k] = dict(s=None, e=None, n=len(best), why=w, src=best, cands={a: round(b, 2) for a, b in c.items()}, old_s=v["old_s"], old_e=v["old_e"], id=v["id"], text=v["text"])
json.dump(OUT, open(O / "onsets_cons.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
F = [o for o in OUT.values() if o["s"] is not None]; ds = np.array([o["s"] - o["old_s"] for o in F])
print(Counter(o.get("why") for o in OUT.values() if o["s"] is None))
print("lines", len(OUT), "agreed", len(F), "| shift mean %.2f median %.2f |mean| %.2f max %.2f moved>0.2 %d later %d earlier %d"
      % (ds.mean(), np.median(ds), abs(ds).mean(), abs(ds).max(), (abs(ds) > 0.2).sum(), (ds > 0.2).sum(), (ds < -0.2).sum()))
print(Counter(tuple(sorted(o["src"])) for o in F).most_common(6))
