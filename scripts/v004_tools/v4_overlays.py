"""v004 overlays: Netflix-style speaker subtitles from Gemini transcripts, onset-snapped; no BGM, no emoji.
usage: py -3.12 -I -X utf8 v4_overlays.py <edit_dir>
in : 06_build/{plan.json, map.json, gem/scene_*.json, captions.json(optional)}, 00_audio/mic.wav, 01_asr_mic/{segments,words}.json
out: 06_build/{plan_final.json, overlays.json, stickers.json, unknowns.json, subs.json}
"""
import json, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf

E = Path(sys.argv[1]); O = E / "06_build"
plan = json.load(open(O / "plan.json", encoding="utf-8"))["segments"]
# user-decided cut changes (cut_edits.json): move a segment start; src moves by the same amount (same source mapping inside one segment)
for ce in (json.load(open(O / "cut_edits.json", encoding="utf-8")) if (O / "cut_edits.json").exists() else []):
    if "orig_out" in ce:   # move a segment end (user 2026-12-14: let the speech finish before a scene change)
        for p_ in plan:
            if abs(p_["orig_out"] - ce["orig_out"]) < 0.05:
                d_ = ce["new_orig_out"] - p_["orig_out"]; p_["orig_out"] += d_; p_["src_out"] = round(p_["src_out"] + d_, 3); print("cut end edit", ce["orig_out"], "->", p_["orig_out"])
        continue
    for p_ in plan:
        if abs(p_["orig_in"] - ce["orig_in"]) < 0.05:
            d_ = p_["orig_in"] - ce["new_orig_in"]; p_["orig_in"] -= d_; p_["src_in"] = round(p_["src_in"] - d_, 3); print("cut edit", ce["orig_in"], "->", p_["orig_in"])
offs = json.load(open(O / "map.json", encoding="utf-8"))
SEGS = json.load(open(E / "01_asr_mic/segments.json", encoding="utf-8"))
WORDS = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
SFX = str(E / "sfx") + "/"
AU = str(E / "00_audio/mic.wav"); SR = sf.info(AU).samplerate
CAPF = O / "captions.json"
CAPS = json.load(open(CAPF, encoding="utf-8-sig")) if CAPF.exists() else {}

def _n(s): return re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
WIDX = [(w[0], _n(w[2])) for w in json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))]

# user 2026-12-20 (after 완성본4): "매 쳅터 앞부분 스토리 너무 다 짜르지 않기", "장면마다 너무 시작부분부터 짜르지말고 앞뒤부분 여유두기",
# "장면 전환 영상 나올때 말이나 영상 짜르지 않기".
#  (a) the first OPEN_S s of every scene keep their inner cuts (story set-up stays), if the cut is <= OPEN_GAP s
#  (b) every scene starts MARGIN s earlier and ends MARGIN s later, but never into the muted transition room (TD/2 each side
#      inside the source piece), and a word that crosses the new edge pulls the edge out to the whole word
OPEN_S, OPEN_GAP, MARGIN, ROOM = 60.0, 30.0, 2.0, 0.84
_EXTRA = [dict(src0=float(m_.group(1)), src1=float(m_.group(2))) for f_ in (O / "extra").glob("orig_*.mp4")
          if (m_ := re.match(r"orig_([\d.]+)-([\d.]+)\.mp4", f_.name))]
def _piece(o): return next((m for m in offs if m["src0"] - 0.01 <= o <= m["src1"] + 0.01), None)
def _src(o, m): return round(m["new0"] + o - m["src0"], 3)
def _span(o):   # continuous stretch of source pieces + raw extras around o
    lo = hi = o; grow = True
    while grow:
        grow = False
        for m in offs + _EXTRA:
            if m["src0"] - 0.01 <= hi and m["src1"] + 0.01 >= lo and (m["src0"] < lo - 1e-3 or m["src1"] > hi + 1e-3):
                lo, hi = min(lo, m["src0"]), max(hi, m["src1"]); grow = True
    return lo, hi
_WS = sorted(WORDS, key=lambda w: w[0])
def _run_start(t):   # start of the sentence (speech run, pauses < 0.35 s) that is going on at t
    k = next((k for k, w in enumerate(_WS) if w[1] > t), None)
    if k is None or _WS[k][0] > t + 0.05: return t
    while k > 0 and _WS[k][0] - _WS[k - 1][1] < 0.35: k -= 1
    return _WS[k][0]
def _run_end(t):
    k = next((k for k, w in enumerate(_WS) if w[1] > t), None)
    if k is None or _WS[k][0] > t - 0.05: return t
    while k < len(_WS) - 1 and _WS[k + 1][0] - _WS[k][1] < 0.35: k += 1
    return _WS[k][1]
LOOSE = dict(merged=0, merged_s=0.0, front=0.0, back=0.0); NEED = []
_scenes = {}
for p_ in plan:
    if p_.get("teaser") or p_.get("scene", 0) == 0: continue
    _scenes.setdefault(p_["scene"], []).append(p_)
_drop = set()
for sc, segs in _scenes.items():
    segs.sort(key=lambda q: q["orig_in"]); s0 = segs[0]["orig_in"]; i = 0
    while i < len(segs) - 1:
        a, b = segs[i], segs[i + 1]; m = _piece(a["orig_out"])
        if a["orig_out"] < s0 + OPEN_S and 0 < b["orig_in"] - a["orig_out"] <= OPEN_GAP and m and m is _piece(b["orig_in"]):
            LOOSE["merged"] += 1; LOOSE["merged_s"] += b["orig_in"] - a["orig_out"]
            a["orig_out"], a["src_out"] = b["orig_out"], b["src_out"]; _drop.add(id(b)); segs.pop(i + 1); continue
        i += 1
    f, l = segs[0], segs[-1]
    mf = _piece(f["orig_in"] + 0.01)
    if mf:   # front: MARGIN earlier, and back to the start of the sentence going on there
        lo = _span(f["orig_in"])[0] + ROOM; t = f["orig_in"] - MARGIN; t = min(t, _run_start(t) - 0.15)
        if t < lo: NEED.append(round(t - ROOM - 1.0, 2)); t = lo
        if t < f["orig_in"]:
            LOOSE["front"] += f["orig_in"] - t
            if t < mf["src0"] - 0.01:   # part before the piece comes from a raw extra: its own clip (patch_extra_media.py)
                f["orig_in"], f["src_in"] = mf["src0"], mf["new0"]
                pre = dict(f, edge=True, orig_in=round(t, 3), orig_out=mf["src0"], src_in=round(mf["new0"] - (mf["src0"] - t), 3), src_out=mf["new0"])
                f["first"] = False; plan.insert(plan.index(f), pre)
            else: f["orig_in"] = round(t, 3); f["src_in"] = _src(t, mf)
    ml = _piece(l["orig_out"] - 0.01) or _piece(l["orig_in"] + 0.01)
    if ml:   # back: MARGIN later, and on to the end of the sentence going on there
        hi = _span(l["orig_out"])[1] - ROOM; t = l["orig_out"] + MARGIN
        w = next((w for w in _WS if w[0] < t + 0.15 and w[1] > t - 0.15), None)   # end must sit in a pause
        if w:
            rs = _run_start(w[0] + 0.01); t = rs - 0.15 if rs - 0.15 >= l["orig_out"] else _run_end(w[1] - 0.01) + 0.2
        if t > hi: NEED.append(round(t + ROOM + 1.0, 2)); t = hi
        if t > l["orig_out"]:
            LOOSE["back"] += t - l["orig_out"]
            if t > ml["src1"] + 0.01 and l["orig_out"] <= ml["src1"] + 0.01:   # part after the piece: own clip from a raw extra
                post = dict(l, edge=True, orig_in=ml["src1"], orig_out=round(t, 3), src_in=_src(ml["src1"], ml), src_out=_src(t, ml), first=False)
                l["orig_out"], l["src_out"] = ml["src1"], _src(ml["src1"], ml); plan.insert(plan.index(l) + 1, post)
            else: l["orig_out"] = round(t, 3); l["src_out"] = _src(t, ml)
json.dump(NEED, open(O / "extra_needed.json", "w"), indent=0)
if NEED: print("EXTRA RAW NEEDED at", NEED, "-> cut 06_build/extra/orig_<a>-<b>.mp4 around these and rebuild")
plan = [p_ for p_ in plan if id(p_) not in _drop]
print("scene loosen: opening cuts kept %d (+%.1fs), front +%.1fs, back +%.1fs" % (LOOSE["merged"], LOOSE["merged_s"], LOOSE["front"], LOOSE["back"]))
LOFF = json.load(open(O / "gem_line_offsets.json", encoding="utf-8")) if (O / "gem_line_offsets.json").exists() else None
def align(items):
    """Gemini times can drift (up to ~80 s). Match items to Whisper words by leading syllables, take a local median offset."""
    import statistics
    if LOFF is not None:   # 2026-12-11: Gemini drift is step-wise inside a scene -> per-line offsets (gem_line_offsets.json)
        for it in items:
            it.setdefault("s_raw", it["s"]); lo = LOFF.get(it["id"], {"off": 0.0, "old": 0.0})
            it["s"] = round(it["s_raw"] + lo["off"], 2); it["e"] = round(it["e"] + lo["off"], 2)
            if abs(lo["off"] - lo["old"]) > 2: it["moved"] = round(lo["off"] - lo["old"], 1)
        return 0
    diffs = []
    for it in items:
        k = _n(it["text"])[:3]
        c = [t - it["s"] for t, w in WIDX if len(k) >= 2 and w.startswith(k[:2]) and abs(t - it["s"]) < 150] if k else []
        diffs.append(c)
    for it in items: it.setdefault("s_raw", it["s"])
    flat = [d for c in diffs for d in c]
    if not flat: return 0
    g = statistics.median(flat)
    if abs(g) < 5: return g   # small "drift" was wrong in user checks (v004 0:53 moved 2.7 s early) — keep Gemini time
    best = [min(c, key=lambda d: abs(d - g)) if c else None for c in diffs]
    best = [b if b is not None and abs(b - g) < 25 else None for b in best]
    for i, it in enumerate(items):
        near = [b for b in best[max(0, i - 6):i + 7] if b is not None]
        off = statistics.median(near) if near else g
        it["s"] = round(it["s"] + off, 2); it["e"] = round(it["e"] + off, 2)
    return g
ITEMS = []
for f in sorted((O / "gem").glob("scene_*.json")):
    sc = [dict(it, id=f"{f.stem}:{i}") for i, it in enumerate(json.load(open(f, encoding="utf-8"))) if str(it.get("text", "")).strip()]
    g = align(sc)
    if abs(g) > 2: print(f.name, "drift corrected", round(g, 1))
    ITEMS += [it for it in sc if it.get("speaker") in ("짱우", "녕이")]
# speech regions that had no subtitle, transcribed separately (exact times; skip if a scene item already covers it)
if (O / "gem/gaps.json").exists():
    ng = 0
    _keep = {i for o in (json.load(open(O / "overrides.json", encoding="utf-8")) if (O / "overrides.json").exists() else []) for i in (o.get("ids") or [])}
    for gi, g in enumerate(json.load(open(O / "gem/gaps.json", encoding="utf-8"))):
        g = dict(g, id=f"gap:{gi}")
        if g.get("speaker") not in ("짱우", "녕이") or not str(g.get("text", "")).strip(): continue
        if g["id"] not in _keep and any(abs(x["s"] - g["s"]) < 0.8 and _n(x["text"])[:2] == _n(g["text"])[:2] for x in ITEMS): continue
        ITEMS.append(dict(g, gapfill=True)); ng += 1
    print("gap items added", ng)
# user-confirmed overrides (feedback on v003)
OVR = json.load(open(O / "overrides.json", encoding="utf-8")) if (O / "overrides.json").exists() else []
_hit = lambda x, o, m: (x.get("id") in o["ids"]) if o.get("ids") is not None else (abs(x["s"] - o["t"]) < o.get("win", 1.5) and m in x["text"])
TARGETS = []
for ov_ in OVR:
    if ov_.get("del"):
        TARGETS.append([x.get("id") for x in ITEMS if _hit(x, ov_, ov_["del"])])
        ITEMS = [x for x in ITEMS if not _hit(x, ov_, ov_["del"])]
    elif ov_.get("set"):
        TARGETS.append([x.get("id") for x in ITEMS if _hit(x, ov_, ov_["match"])])
        for x in ITEMS:
            if _hit(x, ov_, ov_["match"]):
                x.update(ov_["set"]); x["fixed"] = True
    else: TARGETS.append([])
    if ov_.get("add"):
        ITEMS.append(dict(ov_["add"], sure=True, fixed=True, id=f"add:{len(TARGETS) - 1}"))
json.dump(TARGETS, open(O / "override_targets.json", "w", encoding="utf-8"))
# same line twice (moved Gemini line landing on a gap-filled or user-confirmed line): keep user-confirmed > gap-filled > scene
import difflib
_rank = lambda x: (2 if (x.get("user_ok") or x.get("fixed")) else 1 if x.get("gapfill") else 0)
_drop = set()
_srt = sorted(range(len(ITEMS)), key=lambda i: ITEMS[i]["s"])
for a_ in range(len(_srt)):
    for b_ in range(a_ + 1, len(_srt)):
        x, y = ITEMS[_srt[a_]], ITEMS[_srt[b_]]
        if y["s"] - x["s"] > 1.5: break
        if _srt[a_] in _drop or _srt[b_] in _drop or _rank(x) == _rank(y) == 2: continue
        lo_ = x if _rank(x) < _rank(y) else y
        if not lo_.get("moved"): continue   # only lines the 2026-12-11 time fix moved
        tx, ty = _n(x["text"]), _n(y["text"])
        if len(tx) >= 2 and len(ty) >= 2 and difflib.SequenceMatcher(None, tx, ty).ratio() >= 0.6:
            _drop.add(_srt[a_] if _rank(x) < _rank(y) else _srt[b_])
MERGED = [dict(drop=ITEMS[i].get("id"), s=ITEMS[i]["s"], text=ITEMS[i]["text"]) for i in sorted(_drop)]
ITEMS = [x for i, x in enumerate(ITEMS) if i not in _drop]
json.dump(MERGED, open(O / "merged_dups.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("duplicate lines merged", len(MERGED))
# automatic speaker fixes (2026-12-11): Nemotron-3-Diarization, one of the two main voices holding >= 60% of the line
# (16/16 on user-confirmed lines). Never touches user-confirmed or hand-fixed lines. Backup: backup_v004_before_auto/
AUTO = json.load(open(O / "auto_fix.json", encoding="utf-8")) if (O / "auto_fix.json").exists() else {}
_nk = lambda it: f"{it.get('s_raw', it['s']):.2f}|{re.sub(r'[^가-힣a-zA-Z0-9]', '', it['text'])[:12]}"
n_auto = 0
for x in ITEMS:
    a = AUTO.get(_nk(x))
    if a and not x.get("fixed") and not x.get("user_ok") and x.get("speaker") == a["was"]:
        x["speaker"] = a["speaker"]; x["auto_spk"] = True; n_auto += 1
print("auto speaker fixes applied", n_auto, "/", len(AUTO))
ITEMS.sort(key=lambda x: x["s"])
json.dump(ITEMS, open(O / "items_aligned.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
REPL = [("알라뷰", "얼라듀오"), ("얼라뷰", "얼라듀오"), ("짱오", "짱우"), ("냥입니다", "녕이입니다"), ("새끼", "X끼"), ("씨발", "XX"), ("시발", "XX"),
        ("이 테이크 투", "잇 테이크 투"), ("이테이크투", "잇 테이크 투")]

def new_t(t):
    for m in offs:
        if m["src0"] <= t < m["src1"]: return m["new0"] + t - m["src0"]
    return None

# cold open = teaser (user 2026-12-12): every '이혼하고 싶어' scene, all as emphasis B ending in '?!', time order, strongest (i03) last.
# starts re-measured with short-window Whisper (user: i03 was slightly off). i07 lives in map part 17 (added for the teaser).
TEASER = [("i01", 1369.92, 1372.72, [("emph/emph7.mov", 1371.30, "이혼하고 싶어?!")]),
          ("i02", 1438.90, 1441.30, [("emph/emph3.mov", 1439.75, "이혼하고 싶어?!")]),
          ("i07", 5431.00, 5434.40, [("emph/emph6.mov", 5432.65, "이혼하고 싶어?!")]),
          ("i08", 8297.27, 8299.39, [("emph/emph8.mov", 8298.30, "이혼하고 싶어?!")]),
          ("i03", 2847.00, 2852.40, [("emph/emph4.mov", 2848.45, "이혼하고 싶어?!"), ("emph/emph5.mov", 2850.25, "이혼하고 싶어?!")])]
cold = []
for name, a0, b0, ems in TEASER:
    if new_t(a0) is None or new_t(b0 - 0.01) is None: print("teaser scene not in source:", name); continue
    cold.append(dict(src_in=round(new_t(a0), 3), src_out=round(new_t(a0) + b0 - a0, 3), scene=0, first=not cold, orig_in=a0, orig_out=b0, teaser=name, emph=ems))
# user rule 2026-12-10: cuts under 3 s stay only if someone speaks in them; otherwise drop (they flash by with no meaning)
DROPPED = []
keep = []
for p in plan:
    dur = p["src_out"] - p["src_in"]
    talk = [x for x in ITEMS if p["orig_in"] - 0.2 <= x["s"] < p["orig_out"] - 0.3]
    if dur < 3.0 and not talk and not p.get("first") and not p.get("edge"):   # edge = scene margin from a raw extra (keep)
        DROPPED.append(dict(orig_in=round(p["orig_in"], 2), orig_out=round(p["orig_out"], 2), dur=round(dur, 2), scene=p.get("scene"))); continue
    keep.append(p)
plan = keep
json.dump(DROPPED, open(O / "dropped_cuts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("short cuts dropped", len(DROPPED), "(%.1fs)" % sum(d["dur"] for d in DROPPED))
# user 2026-12-14 "화면전환중인데 사운드가 들어가거든? 이런거 없애줘 시간은 늘려도 되니깐 ... 그 후 끊기 무음 상태로":
# every scene change gets a muted gap of TD s (end of scene A continued + lead-in of scene B, both volume 0) under the
# white transition, so no scene content is lost under the card and the card itself is silent (room for a recorded transition voice).
TD_GAP = 1.667
EXTRA = [dict(src0=float(m_.group(1)), src1=float(m_.group(2))) for f_ in (O / "extra").glob("orig_*.mp4")
         if (m_ := re.match(r"orig_([\d.]+)-([\d.]+)\.mp4", f_.name))]   # short raw cuts (patch_extra_media.py) also give transition room
def part_of(o, end=True):
    c_ = [m for m in offs + EXTRA if m["src0"] <= o < m["src1"]]
    return (max(c_, key=lambda m: m["src1"]) if end else min(c_, key=lambda m: m["src0"])) if c_ else None
withgap = []
for i, p in enumerate(plan):
    if i > 0 and p.get("first"):
        a = withgap[-1]; pa = part_of(a["orig_out"] - 0.01); pb = part_of(p["orig_in"] + 0.01, end=False)
        gA = min(TD_GAP / 2, (pa["src1"] - a["orig_out"]) if pa else 0); gB = min(TD_GAP - gA, (p["orig_in"] - pb["src0"]) if pb else 0)
        if gA + gB < TD_GAP - 0.01: print("gap short at", round(p["orig_in"], 2), round(gA + gB, 2))
        if gA > 0.04: withgap.append(dict(src_in=a["src_out"], src_out=round(a["src_out"] + gA, 3), orig_in=a["orig_out"], orig_out=round(a["orig_out"] + gA, 3), scene=a["scene"], first=False, gap=True, volume=0))
        if gB > 0.04: withgap.append(dict(src_in=round(p["src_in"] - gB, 3), src_out=p["src_in"], orig_in=round(p["orig_in"] - gB, 3), orig_out=p["orig_in"], scene=p["scene"], first=False, gap=True, volume=0, gapcut=True))
    withgap.append(p)
print("silent transition gaps", sum(1 for x in withgap if x.get("gapcut")), "added", round(sum(x["src_out"] - x["src_in"] for x in withgap if x.get("gap")), 1), "s")
plan = withgap
full = cold + plan
json.dump(dict(segments=full), open(O / "plan_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
clips, t = [], 0.0
for k, p in enumerate(full):
    d = p["src_out"] - p["src_in"]
    clips.append(dict(k=k, et=t, d=d, o0=p["orig_in"], o1=p["orig_out"], scene=p["scene"], first=p.get("first"), cold=k < len(cold), gap=bool(p.get("gap")), gapcut=bool(p.get("gapcut"))))
    t += d
TOTAL = t; cold_end = sum(c["d"] for c in clips[:len(cold)])
json.dump(clips[len(cold):], open(O / "clips.json", "w", encoding="utf-8"), indent=0)

def ed(orig):
    for c in clips[len(cold):]:
        if c.get("gap"): continue   # muted gap under a transition: no subtitles / effects there
        if c["o0"] <= orig < c["o1"]: return c["et"] + orig - c["o0"], c
    return None, None

# ── onset snapping
def env_db(t0, t1, win=0.02):
    y, _ = sf.read(AU, start=max(0, int(t0 * SR)), stop=int(t1 * SR), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    n = int(win * SR); k = len(y) // n
    if k == 0: return np.array([])
    return 20 * np.log10(np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9)
def norm(s): return re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
ONS = json.load(open(O / "onsets.json", encoding="utf-8")) if (O / "onsets.json").exists() else {}
# onsets re-measured where the sync check failed (verify.py --fix): win over everything
FIXO = json.load(open(O / "onsets_fix.json", encoding="utf-8")) if (O / "onsets_fix.json").exists() else {}
# consensus re-timing (2026-12-13, user '자막 먼저 맞춰줘'): start agreed by >= 2 independent measurements (consensus_v3.py)
CONS = json.load(open(O / "onsets_cons.json", encoding="utf-8")) if (O / "onsets_cons.json").exists() else {}
# hand-set start/end from listening (user corrections 2026-12-14): win over everything
MAN = {k: v for k, v in json.load(open(O / "onsets_manual.json", encoding="utf-8")).items() if not k.startswith("_")} if (O / "onsets_manual.json").exists() else {}
def snap(it):
    # measured onset from short-window Whisper (onset_align.py). Only a confirmed onset gets the 0.1 s lead.
    k0 = f"{it.get('s_raw', it['s']):.2f}|{norm(it['text'])[:12]}"
    if k0 in MAN: it["onset"] = "수동"; it["e_cons"] = MAN[k0]["e"] + 0.15; return round(MAN[k0]["s"] - 0.1, 2)
    if k0 in FIXO: it["onset"] = "재측정"; return round(FIXO[k0] - 0.1, 2)
    if CONS.get(k0, {}).get("s") is not None:
        it["onset"] = "합의"; it["e_cons"] = CONS[k0]["e"] + 0.15; s_ = CONS[k0]["s"] - 0.1
        home = next((c for c in clips[len(cold):] if not c.get("gap") and c["o0"] <= it["s"] < c["o1"]), None)   # never pushed out of its own clip
        if home and s_ < home["o0"]: s_ = home["o0"] + 0.03
        return round(s_, 2)
    if it.get("noonset"): return round(it["s"], 2)
    k = f"{it.get('s_raw', it['s']):.2f}|{norm(it['text'])[:12]}"
    if k in ONS:
        if ONS[k]["t"] is not None and abs(ONS[k]["t"] - it["s"]) < 4.5:
            it["onset"] = "확인"; return round(ONS[k]["t"] - 0.1, 2)
        it["onset"] = "미확인"; return round(it["s"], 2)
    s0 = s = it["s"]; key = norm(it["text"])[:2]
    LEAD = 0.1   # (c) show the subtitle ~0.1 s before speech onset
    # (b) whisper word that shares the first syllables, only within ±1.0 s (a wider window latched onto later repeats)
    if key:
        cand = [w for w in WORDS if abs(w[0] - s) < 1.0 and norm(w[2])[:2] == key]
        if cand: s = min(cand, key=lambda w: abs(w[0] - s))[0]
    e = env_db(s - 1.0, s + 0.8)
    if len(e) < 20: return round(s - LEAD, 2)
    floor = np.percentile(e[:50], 20); peak = e[40:].max()
    if peak - floor < 6: return round(s - LEAD, 2)
    th = floor + 0.45 * (peak - floor)
    idx = [i for i in range(35, len(e)) if e[i] > th]
    s1 = s - 1.0 + idx[0] * 0.02 if idx else s
    if abs(s1 - s0) > 1.0: s1 = s   # (b) never move more than 1 s away from the transcript time
    return round(s1 - LEAD, 2)

# ── build subtitle events
def collapse(text):
    # user rule 2026-12-10: stutters/cut-off words dropped ("언-"), a word said twice written once ("내가, 내가" -> "내가").
    # 3+ repeats stay as "말 ×N" (comic effect, used since v002). Never add words.
    toks = [t for t in text.split() if not re.fullmatch(r"[가-힣a-zA-Z]{1,3}-", t)]
    out = []; i = 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and norm(toks[j + 1]) == norm(toks[i]) and norm(toks[i]): j += 1
        n = j - i + 1
        out.append(f"{toks[i].rstrip('.,!?~')} ×{n}" if n >= 3 else toks[j]); i = j + 1
    return re.sub(r"\s+", " ", " ".join(out)).strip()
def wrap(text, n=16):
    if len(text) <= n: return [text]
    sp = [i for i, ch in enumerate(text) if ch == " "]
    if not sp: return [text[:n], text[n:]]
    i = min(sp, key=lambda i: abs(i - len(text) / 2)); return [text[:i], text[i + 1:]]
_END = ("도", "고", "서", "데", "요", "면", "니까", "는데", "지", "야", "다", "네", "까", "죠")
_BAD = ("이", "그", "저", "못", "안", "잘", "한", "두", "세", "몇", "원래", "다들", "그냥", "좀", "너무", "막", "아", "어", "내", "또")
_GLUE = ("수", "게", "거", "것", "줄", "적", "뿐", "만큼", "듯", "때", "있", "없", "않", "싶", "보", "주", "버리", "놓", "두")
def is_mod(w):   # adnominal word that must stay with the noun after it ("펑펑 울릴 / 생각만", "사탕발린 / 말에") - user 2026-12-20
    w = w.rstrip(",.?!~")
    if not w or w[-1] in "을를": return False
    c = ord(w[-1]) - 0xAC00
    return 0 <= c < 11172 and (c % 28 == 8 or w.endswith(("린", "던", "운", "된", "진", "인")))
def long_cut(t, lim=30):
    # break a too-long line at a natural phrase end: after , ? ! > after a connective/sentence ending; never leave one word alone
    if len(t) <= lim: return [t]
    ws = t.split(); best = None
    for k in range(2, len(ws) - 1):   # at least 2 words each side
        l, r = " ".join(ws[:k]), " ".join(ws[k:]); w, nx = ws[k - 1], ws[k]
        if len(l) < 8 or len(r) < 8: continue
        sc = (w[-1] not in ",?!~", is_mod(w), not w.rstrip(",?!~").endswith(_END), nx.startswith(_GLUE) and nx not in ("못", "안"), w in _BAD,
              max(len(l), len(r)) > lim, abs(len(l) - len(r)))
        if best is None or sc < best[0]: best = (sc, k)
    if best is None: return [t]
    k = best[1]; return long_cut(" ".join(ws[:k]), lim) + long_cut(" ".join(ws[k:]), lim)
def chain_end(k_):   # end of clip k_ and any seamless next clips (piece -> raw extra: the same shot)
    while k_ + 1 < len(clips) and not clips[k_ + 1].get("gap") and abs(clips[k_ + 1]["o0"] - clips[k_]["o1"]) < 0.01: k_ += 1
    return clips[k_]["et"] + clips[k_]["d"]
EV, UNK = [], []
for it in ITEMS:
    text = it["text"].strip()
    for a, b in REPL: text = text.replace(a, b)
    text = text if it.get("verbatim") else collapse(text)   # verbatim = user's exact wording (repeats kept)
    s0 = snap(it); e0 = max(it.get("e_cons", it["e"]), s0 + 0.3)
    et, c = ed(s0)
    if et is None: continue
    e_et = min(chain_end(clips.index(c)), et + (e0 - s0))                  # never past its clip (scene change -> new subtitle)
    wtxt = "".join(_n(w[2]) for w in WORDS if it["s"] - 0.8 <= w[0] <= it["e"] + 0.8)
    gtx = _n(text.replace("X끼", "새끼"))
    ov_ratio = (sum(1 for ch in set(gtx) if ch in wtxt) / max(1, len(set(gtx)))) if gtx else 1
    if not it.get("fixed") and len(gtx) >= 4 and ov_ratio < 0.25 and it.get("sure", True):
        it["sure"] = False; it["q"] = "자동 받아쓰기 두 개(Whisper·Gemini)가 서로 다르게 들었어요. 이 말이 맞나요?"
    if not it.get("sure", True) or "웅얼" in text:
        UNK.append(dict(t=round(et, 2), orig=s0, spk=it["speaker"], text=text, q=it.get("q", "") or ("안 들림" if "웅얼" in text else "")))
    # split long text into ≤32-char chunks over time
    # split at sentence ends first, then pack sentences into ≤30-char chunks (never cut mid-sentence unless one sentence is too long)
    sents = [x for x in re.split(r"(?<=[.!?…])\s+", text) if x.strip()]
    chunks, cur = [], ""
    for sn in sents:
        if len(cur) + len(sn) + 1 <= 30 or not cur: cur = (cur + " " + sn).strip()
        else: chunks.append(cur); cur = sn
        if len(cur) > 30:   # too long: cut at the best phrase break, not by filling (user 2026-12-20: "있는데", "되겠다" left alone)
            parts = long_cut(cur); chunks += parts[:-1]; cur = parts[-1]
    if cur: chunks.append(cur)
    tot = sum(len(x) for x in chunks); tt = et
    for ci, ch in enumerate(chunks):
        d = (e_et - et) * len(ch) / tot
        EV.append(dict(spk="같이" if it.get("joint") else it["speaker"], s=tt, e=tt + d, text=ch, clip=c["k"],
                       key=f"{it.get('s_raw', it['s']):.2f}|{norm(it['text'])[:12]}" if ci == 0 else "", onset=it.get("onset", ""), keep=bool(it.get("user_ok"))))
        tt += d

# teaser: emphasis B only (normal subtitles hidden, user 2026-12-12); 0.15 s white flash on each teaser cut
EMPH_OV = []
for cc, cd in zip(clips[:len(cold)], cold):
    ems = cd["emph"]
    for j, (f, at, text) in enumerate(ems):
        et = cc["et"] + at - cc["o0"]; nxt = (cc["et"] + ems[j + 1][1] - cc["o0"] - 0.05) if j + 1 < len(ems) else cc["et"] + cc["d"]
        # 'motion' = capcut_build video overlay (ProRes 4444 alpha kept; preview.py decodes rgba)
        EMPH_OV.append(dict(type="motion", kind="emph", at=round(et, 2), dur=round(nxt - et, 2), file=str(O / f), fade=0, text=text, note="강조 자막 B(예고 " + cd["teaser"] + ")"))
    if cc["k"] < len(cold) - 1:
        EMPH_OV.append(dict(type="motion", kind="flash", at=round(cc["et"] + cc["d"] - 0.05, 2), dur=0.15, file=str(O / "emph/flash_white.mp4"), fade=0.05, note="예고 장면 전환 흰 번쩍임"))

# Netflix timing per speaker slot (B layout: 녕이 bottom-left, 짱우 bottom-right; each side never overlaps itself)
EV.sort(key=lambda x: x["s"])
out = []
GAP2F = 2 / 30
EXT = []
# user 2026-12-14 "자막에 점 많이 찍던데 그거 좀 없애 줘": no full stops / ellipses on screen (?, !, ~, commas stay)
NODOT = lambda t: re.sub(r"\s{2,}", " ", re.sub(r"\.+|…", "", t)).strip()
# user 2026-12-14 "넷플릭스 지침 넣어": Netflix Korean Timed Text Style Guide (SDH) - text side
# (ours wins: name-tag boxes, dialect as spoken, 같이 line, emphasis B, xN repeats, no full stops/ellipses on screen)
def NFW(t):   # Netflix width: Hangul/digits 1, Latin letters, spaces, punctuation 0.5
    return sum(1 if ("가" <= ch <= "힣" or "ㄱ" <= ch <= "ㆎ" or ch.isdigit()) else 0.5 for ch in t)
def NFWRAP(t, n=16):   # one line if it fits; else 2 lines, bottom line longer (pyramid), each <= 16
    if NFW(t) <= n: return [t]
    sp = [i for i, ch in enumerate(t) if ch == " "]
    if not sp: return wrap(t, n)
    def score(i):
        a, b = NFW(t[:i]), NFW(t[i + 1:])
        after_p = t[i - 1] in ",?!~" and a >= 3 and b >= 3   # break after a phrase end first (meaning), then pyramid (bottom longer), then balance
        return (max(a, b) > n, not after_p, a > b + 1, abs(b - a))
    i = min(sp, key=score); return [t[:i], t[i + 1:]]
SFX_MAP = {"기합 소리": "기합"}
def NFTEXT(t):
    t = NODOT(t)
    t = re.sub(r"\(([^()]*)\)", lambda m: "[" + SFX_MAP.get(m.group(1).strip(), m.group(1).strip()) + "]", t)   # sounds in [ ], no '소리'
    t = re.sub(r"X+", lambda m: "*" * len(m.group(0)), t)                                                      # bleep: one * per syllable
    L = NFWRAP(re.sub(r"\s+", " ", t).strip())
    L = [re.sub(r"[.,]+$", "", l.rstrip()) for l in L]                                                         # no . or , at line end
    return "\n".join(L)
NEED = lambda t: max(1.2, len(t.replace(" ", "").replace("\n", "")) / 12)   # user rule: min = max(1.2 s, chars/12)
for spk in ("녕이", "짱우", "같이"):   # 같이 = both said the same words at once (one white box, centre)
    S0 = [v for v in EV if v["spk"] == spk]
    # merge quick same-speaker lines into one (≤2 lines of 16) so each gets reading time
    S = []
    for v in S0:
        p = S[-1] if S else None
        if p and not (p.get("keep") or v.get("keep")) and p["clip"] == v["clip"] and v["s"] < p["s"] + NEED(p["text"]) + 0.3 and len(p["text"]) + 1 + len(v["text"]) <= 32 \
                and len(wrap(p["text"] + " " + v["text"])) <= 2 and max(len(x) for x in wrap(p["text"] + " " + v["text"])) <= 18:
            p["text"] = p["text"] + " " + v["text"]; p["e"] = max(p["e"], v["e"]); continue
        if p and not v.get("keep") and norm(p["text"]).endswith(norm(v["text"])) and v["s"] < p["e"] + 0.5: continue   # duplicate line
        S.append(dict(v))
    # a line that starts <0.5 s before a cut is not heard in the edit -> drop it
    S = [v for v in S if chain_end(v["clip"]) - v["s"] >= 0.5]
    # if two lines of one speaker can't be merged and come too fast, push the later one so the earlier gets 1.2 s
    for i in range(1, len(S)):
        if S[i].get("onset") == "수동" and S[i - 1].get("onset") == "수동" and S[i]["s"] >= S[i - 1]["e"] - 0.3: continue   # both set by listening: keep real timing
        if S[i]["s"] < S[i - 1]["s"] + 1.2 + GAP2F:
            S[i]["pushed"] = round(S[i - 1]["s"] + 1.2 + GAP2F - S[i]["s"], 2); S[i]["s"] = S[i - 1]["s"] + 1.2 + GAP2F
            S[i]["e"] = max(S[i]["e"], S[i]["s"] + 0.5)
    for i, v in enumerate(S):
        c = clips[v["clip"]]; lim = c["et"] + c["d"]
        nxt = S[i + 1]["s"] if i + 1 < len(S) else TOTAL
        # user 2026-12-14 ("말을 다 끝내기도 전에 자막이 내려가"): hold the line while the voice keeps going right after its end
        # (mic voice > -38 dB, gaps <= 0.25 s, at most +2 s, not past the cut / next own line / into the other speaker's line)
        se = c["o0"] + v["e"] - c["et"]; env = env_db(se, se + 2.0); last = -1; gap = 0
        for j, d_ in enumerate(env):
            if d_ > -38: last = j; gap = 0
            else:
                gap += 1
                if gap > 12: break
        if last >= 0:
            ne = min(v["e"] + (last + 1) * 0.02 + 0.15, lim, nxt - GAP2F)
            if ne > v["e"] + 0.1 and not any(w["spk"] != spk and w["s"] < ne and w["e"] > v["e"] for w in EV):
                EXT.append(round(ne - v["e"], 2)); v["e"] = ne
        e = max(v["e"], v["s"] + NEED(v["text"]))
        if nxt - e < 1.0: e = nxt - GAP2F          # next line follows right away: hold until 2 frames before it
        # reading time wins over the shot change (lim) only up to the minimum need
        v["e"] = min(e, v["s"] + 7.0, max(lim, v["s"] + NEED(v["text"])), max(v["s"] + 0.4, nxt - GAP2F))
        # Netflix Korean (SDH) timing: >= 5/6 s, <= 14 chars/s, <= 7 s - only into free space (not over the next own line)
        txt = NFTEXT(v["text"]); need_nf = max(5 / 6, len(re.sub(r"\s", "", txt)) / 14)
        if v["e"] - v["s"] < need_nf: v["e"] = max(v["e"], min(v["s"] + need_nf, v["s"] + 7.0, nxt - GAP2F))
        out.append(dict(spk=spk, s=v["s"], e=v["e"], text=txt, pushed=v.get("pushed", 0), key=v.get("key", ""), onset=v.get("onset", "")))
out.sort(key=lambda x: x["s"])
ov = []
import os
for ev in ([] if os.environ.get("IMG_SUBS") == "1" else out):
    two = "\n" in ev["text"]
    ov.append(dict(type="text", at=round(ev["s"], 3), dur=round(ev["e"] - ev["s"], 3), text=ev["text"],
                   x=0.27 if ev["spk"] == "녕이" else 0.5 if ev["spk"] == "같이" else 0.73, y=0.835 if two else 0.863, size=0.85, note=f"sub:{ev['spk']}"))
print("lines held to speech end", len(EXT), "mean +", round(sum(EXT) / max(1, len(EXT)), 2), "s")
# user 2026-12-17 ("메인만 봐도 나오고 그후 아실수도 있는데로 해줘 ... 다른 애들도 저런식으로"): a 2-line subtitle holding two
# phrases becomes one-line subtitles shown one after another; words unchanged, time shared by syllable count.
PH_END = ("도", "고", "서", "데", "요", "면", "니까", "는데", "은", "는", "지", "야", "어", "아", "다", "네", "까")
PH_GLUE = ("수", "게", "거", "것", "줄", "적", "뿐", "만큼", "듯", "때", "있", "없", "않", "안 ", "못", "싶", "보", "주", "버리", "놓", "두")
PH_STOP = ("네", "다", "요", "죠", "까")
PH_LEAD = ("그러니까", "그니까", "근데", "아니", "그래서", "그리고", "응", "어", "와", "야")
PH_BAD = ("이", "그", "저", "못", "안", "잘", "한", "두", "세", "몇", "원래", "다들", "그냥", "좀", "너무", "막", "아", "어", "그래서", "근데", "진짜")
def ph_split(t, lim=12):
    if NFW(t) <= lim: return [t]
    sp = [i for i, ch in enumerate(t) if ch == " " and NFW(t[:i]) >= 4 and NFW(t[i + 1:]) >= 4]
    # user 2026-12-20 "자막 줄 나누기가 이상해": no piece of a single word left alone ("아실 수도 / 있는데", "하면 / 되겠다"),
    # unless the break is after , ? ! ~ or the lone word is a lead-in ("그러니까 / …")
    def lonely(i):
        l, r = t[:i], t[i + 1:]
        if l.rstrip()[-1] in ",?!~" or l.rstrip().endswith(PH_STOP): return False   # sentence ends here ("…있네 / 미친놈들", "안녕하세요 / …")
        return len(r.split()) == 1 or (len(l.split()) == 1 and l.strip(",.~!? ") not in PH_LEAD)
    sp = [i for i in sp if not lonely(i)]
    if not sp: return [t]
    def score(i):
        w = t[:i].split()[-1]; nx = t[i + 1:].split()[0]; a, b = NFW(t[:i]), NFW(t[i + 1:])
        glued = nx.startswith(PH_GLUE) and nx not in ("못", "안") and w[-1] not in ",?!~"   # a lone '못'/'안' belongs to the NEXT verb ("개밖에 / 못 깨는")     # '느릴 / 수밖에', '하는 / 게' stay together
        return (w[-1] not in ",?!~", is_mod(w), glued, w in PH_BAD, not w.endswith(PH_END), max(a, b) > 16, abs(a - b))
    i = min(sp, key=score); return ph_split(t[:i], lim) + ph_split(t[i + 1:], lim)
SPLIT = []
for v in list(out):
    if "\n" not in v["text"] or v["e"] - v["s"] < 1.2: continue
    parts = [re.sub(r"[.,]+$", "", p) for p in ph_split(v["text"].replace("\n", " "))]
    if len(parts) < 2: continue
    n = [max(1, len(re.sub(r"\s", "", p))) for p in parts]; T = v["e"] - v["s"]
    while len(parts) > 1 and min(T * k / sum(n) for k in n) < 0.6:   # too fast to read: join the shortest pair back
        j = min(range(len(parts) - 1), key=lambda j: n[j] + n[j + 1]); parts[j:j + 2] = [parts[j] + " " + parts[j + 1]]; n[j:j + 2] = [n[j] + n[j + 1]]
    if len(parts) < 2: continue
    i0 = out.index(v); t0 = v["s"]; new = []
    for k, p in enumerate(parts):
        d = T * n[k] / sum(n); new.append(dict(v, s=t0, e=t0 + d - (GAP2F if k < len(parts) - 1 else 0), text="\n".join(NFWRAP(p)), key=v["key"] if k == 0 else "")); t0 += d
    out[i0:i0 + 1] = new; SPLIT.append(len(parts))
print("2-line subtitles split into phrases:", len(SPLIT), "->", sum(SPLIT), "lines")
json.dump(out, open(O / "subs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)

def find_item(sub, near, win=40):
    cs = [it for it in ITEMS if sub in norm(it["text"]) and abs(it["s"] - near) < win]
    if not cs: return None, None
    it = min(cs, key=lambda it: abs(it["s"] - near)); a, c = ed(snap(it)); return a, it["speaker"]
def hms(x): h, m, s = x.split(":"); return int(h) * 3600 + int(m) * 60 + int(s)

ov += EMPH_OV
ov.append(dict(type="text", at=round(cold_end, 2), dur=2.6, text="커플이 '이혼 게임'을 하면 생기는 일", x=0.5, y=0.45, size=1.5, note="타이틀"))
ov.append(dict(type="sfx", at=round(cold_end, 2), file=SFX + "snap.wav", db=-18, note="타이틀"))
CAP = {1: "얼라듀오 인트로 찍기", 9: "천장 선풍기 날개 건너기", 13: "사과 무한 루프", 16: "보스 등장", 29: "패드 유저의 절규",
       32: "말벌 왕자님 평가", 34: "운전병 등극", 39: "신뢰 붕괴", 43: "엔딩"}
CAP.update({int(k): v for k, v in CAPS.items()})
for c in clips:
    if c["first"] and not c["cold"] and CAP.get(c["scene"]):
        ov.append(dict(type="text", at=round(c["et"] + 3.0, 2), dur=2.2, text=CAP[c["scene"]], x=0.5, y=0.1, size=0.9, note=f"상황 제목:{c['scene']}"))
        ov.append(dict(type="sfx", at=round(c["et"] + 3.0, 2), file=SFX + "click.wav", db=-22, note="상황 제목"))
prev = None
CH = {26: "잠시 후 · 나무 위", 39: "잠시 후 · 로즈의 방(우주)"}
for c in clips[len(cold):]:
    if c.get("gap"): continue
    if c["first"] and prev is not None and c["o0"] - prev > 120:
        ov.append(dict(type="text", at=round(c["et"] + 0.05, 2), dur=1.8, text=f"— {CH.get(c['scene'], '잠시 후')} —", x=0.5, y=0.12, size=0.8, note="시간 점프"))
        ov.append(dict(type="sfx", at=round(c["et"] + 0.05, 2), file=SFX + "whoosh.wav", db=-22, note="시간 점프"))
    prev = c["o1"]
CALL = {9: "[이혼 위기 1단계]", 13: "[이혼 위기 2단계]", 29: "[이혼 위기 3단계]", 39: "[이혼 위기 최종 단계]"}
for c in clips:
    if c["first"] and not c["cold"] and c["scene"] in CALL:
        ov.append(dict(type="text", at=round(c["et"] + 6.0, 2), dur=2.5, text=CALL[c["scene"]], x=0.5, y=0.2, size=0.8, note="이혼 콜백"))
ov.append(dict(type="text", at=round(TOTAL - 4.5, 2), dur=4.0, text="결과: 아직 이혼 안 함 (아마도)", x=0.5, y=0.45, size=1.3, note="엔딩 콜백"))
PUN = [("누나언제", "0:23:23", "누나 언제 가? ×8", "울음"), ("일로", "0:26:47", "일로 와 이 X끼야", "화남"), ("그만", "0:47:30", "그만!!", "화남"),
       ("선생님", "1:00:30", "선생님…?", "멍"), ("패드", "2:11:05", "패드 개빡세!", "울음"), ("이혼하고싶어", "2:18:20", "이혼하고 싶어!", "화남"),
       ("찐따", "2:28:15", "찐따 같아", "폭소"), ("운전", "2:32:45", "운전 개잘함", "뿌듯"), ("바보", "3:19:55", "바보인가?", "멍"),
       ("짱우다", "3:24:32", "딱 짱우다니까", "폭소"), ("미친", "3:25:42", "미친! ×8", "당황")]
ST = []
for key, near, show, emo in PUN:
    a, spk = find_item(key, hms(near))
    if a is None: print("skip punch", show); continue
    ov.append(dict(type="text", at=round(a, 2), dur=1.4, text=show, x=0.5, y=0.45, size=1.6, note="펀치라인"))
    ov.append(dict(type="sfx", at=round(a, 2), file=SFX + "pop.wav", db=-20, note="펀치라인"))
    pass  # reaction stickers off until real expression art exists
json.dump(ST, open(O / "stickers.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ZOOM = [("배치기", "0:26:30"), ("징그러", "1:49:30"), ("하얀", "2:41:30"), ("등", "3:36:35"), ("이혼하고", "0:22:50"),
        ("미안해", "0:46:00"), ("눈", "1:00:20"), ("에이", "3:24:45"), ("어떡해", "3:19:30")]
ZSKIP = set(json.load(open(O / "zoom_skip.json", encoding="utf-8-sig"))) if (O / "zoom_skip.json").exists() else set()
zs = []
for key, near in ZOOM:
    if key in ZSKIP: continue
    a, spk = find_item(key, hms(near))
    if a is None or any(abs(a - z) < 8 for z in zs): continue
    zs.append(a)
    ov.append(dict(type="zoom", at=round(a - 0.2, 2), dur=3.0, scale=1.5, x=0.25 if spk == "녕이" else 0.75, y=0.5, ramp=0.25, out="smooth", note=f"반쪽 확대({spk}):{key}"))
json.dump(ov, open(O / "overlays.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(UNK, open(O / "unknowns.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"total {int(TOTAL // 60)}:{int(TOTAL % 60):02d} items {len(ITEMS)} events {len(out)} unknown {len(UNK)} zooms {len(zs)} stickers {len(ST)}")
