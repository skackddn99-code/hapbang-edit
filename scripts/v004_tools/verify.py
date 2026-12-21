"""Sync check of >=30 subtitles: user-flagged spots (v004 0:44 0:53 1:03 1:04 1:39) + spread over all clips.
Subtitle start vs real speech start, judged by an independent Gemini listen of a 5 s clip (subtitle start at 2.0 s), waveform image kept for each row.
usage: py -3.12 -X utf8 verify.py <edit_dir> [--fix] [--round N]
  --fix : lines failing ±0.3 s get their onset re-set from the measurement (06_build/onsets_fix.json); rerun v4_overlays + verify after.
out: 편집/싱크점검_v004/싱크점검_rN.html, 06_build/verify_rN.json
"""
import json, os, subprocess, sys, base64
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
E = Path(sys.argv[1]); O = E / "06_build"; OUT = E / "싱크점검_v004"; OUT.mkdir(exist_ok=True)
RN = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 1
AU = E / "00_audio/mic.wav"; SR = sf.info(AU).samplerate; MKV = E.parent / "2026-12-05 16-10-59.mkv"   # read-only
S = json.load(open(O / "subs.json", encoding="utf-8")); CL = json.load(open(O / "clips.json", encoding="utf-8"))
CL4 = json.load(open(O / "clips_v004.json", encoding="utf-8"))
def orig(e, cl=CL):
    for c in cl:
        if c["et"] <= e < c["et"] + c["d"]: return c["o0"] + e - c["et"]
for x in S: x["o"] = orig(x["s"])
S = [x for x in S if x["o"] is not None]
PK = O / "verify_picks.json"
if PK.exists():                      # same lines every round
    picks = []
    for p in json.load(open(PK, encoding="utf-8")):
        c = [x for x in S if x["spk"] == p["spk"] and x["text"] == p["text"]]
        if c: picks.append(min(c, key=lambda x: abs(x["o"] - p["o"])))
else:
    picks = []
    for t in (44, 53, 63, 64, 99):   # user-flagged v004 times
        o = orig(t, CL4)
        near = sorted([x for x in S if abs(x["o"] - o) < 3.0], key=lambda x: abs(x["o"] - o))
        if t == 99: near = [min([x for x in near if x["spk"] == s] or [None], key=lambda x: abs(x["o"] - o) if x else 0) for s in ("녕이", "짱우")]
        for x in near[: (2 if t == 99 else 1)]:
            if x and x not in picks: x["flag"] = f"사용자 지적 v004 {t // 60}:{t % 60:02d}"; picks.append(x)
    byclip = defaultdict(list)
    for x in S:
        if x not in picks: byclip[orig_clip if (orig_clip := next((i for i, c in enumerate(CL) if c["et"] <= x["s"] < c["et"] + c["d"]), None)) is not None else -1].append(x)
    keys = sorted(byclip); r = 0
    while len(picks) < 30 and any(byclip.values()):
        for k in keys:
            if len(picks) >= 30: break
            L = byclip[k]
            if L: picks.append(L.pop(len(L) // 2 if r == 0 else (r * 7) % len(L)))
        r += 1
    json.dump([dict(spk=x["spk"], text=x["text"], o=x["o"], flag=x.get("flag", "")) for x in picks], open(PK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
flags = {(p["spk"], p["text"]): p.get("flag", "") for p in json.load(open(PK, encoding="utf-8"))}
picks.sort(key=lambda x: x["s"])
F = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
rows = []
for k, x in enumerate(picks):
    o = x["o"]; a0 = o - 2.0
    y, _ = sf.read(AU, start=int(a0 * SR), stop=int((o + 3.0) * SR), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    n = int(0.02 * SR); kk = len(y) // n; db = 20 * np.log10(np.sqrt((y[:kk * n].reshape(kk, n) ** 2).mean(1)) + 1e-9)
    im = Image.new("RGB", (750, 150), (250, 250, 250)); d = ImageDraw.Draw(im); lo, hi = np.percentile(db, 5), db.max() + 1
    for i, v in enumerate(db):
        X = int(i * 750 / kk); d.line((X, 135, X, 135 - int(120 * max(0, (v - lo) / (hi - lo)))), fill=(90, 90, 160))
    d.line((300, 0, 300, 150), fill=(230, 30, 60), width=3)
    for t in range(6): d.text((t * 150 + 2, 136), f"{t - 2:+d}s", font=F, fill=(0, 0, 0))
    im.save(OUT / f"r{RN}_w{k:02d}.png")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(o + 0.3), "-i", str(MKV), "-frames:v", "1", "-vf", "scale=360:-2", str(OUT / f"r{RN}_f{k:02d}.jpg")])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a0), "-t", "5", "-i", str(AU), "-ac", "1", "-ar", "24000", str(OUT / f"r{RN}_a{k:02d}.mp3")], check=True)
    rows.append(dict(k=k, t=round(x["s"], 2), orig=round(o, 2), spk=x["spk"], text=x["text"].replace("\n", " "), key=x.get("key", ""),
                     onset=x.get("onset", ""), pushed=x.get("pushed", 0), flag=flags.get((x["spk"], x["text"]), "")))
G = {}
try:
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
    for b in range(0, len(rows), 15):
        parts = []
        for r in rows[b:b + 15]:
            parts += [f"[{r['k']}] {r['spk']}의 대사: \"{r['text']}\"", types.Part.from_bytes(data=(OUT / f"r{RN}_a{r['k']:02d}.mp3").read_bytes(), mime_type="audio/mp3")]
        parts.append("실제로 들은 것만 적고, 안 들리면 (불확실), 지어내지 말 것. 각 [번호] 5초 오디오에서, 적힌 화자가 적힌 대사의 첫 음절을 실제로 말하기 시작하는 시각을 "
                     "오디오 시작부터 초(소수 1자리)로 적어라. 다른 사람 목소리와 헷갈리지 말 것. 그 대사가 안 들리거나 확실하지 않으면 start=null. "
                     "출력: JSON 배열 [{\"k\":번호,\"start\":2.3,\"heard\":\"실제로 들린 말\"}]")
        for model in ("gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"):
            try:
                res = c.models.generate_content(model=model, contents=parts, config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
                G.update({int(g["k"]): dict(g, model=model) for g in json.loads(res.text)}); break
            except Exception as e:
                print(model, str(e)[:80])
except Exception as e:
    print("gemini skipped", str(e)[:100])
for r in rows:
    g = G.get(r["k"], {}); st = g.get("start")
    r["heard"] = g.get("heard", ""); r["gem_start"] = None if st is None else float(st)
    r["delta"] = None if st is None else round(2.0 - float(st), 2)     # subtitle start − speech start
    r["verdict"] = "못 잼" if r["delta"] is None else ("합격" if abs(r["delta"]) <= 0.3 else ("불합격: 자막이 이름" if r["delta"] < 0 else "불합격: 자막이 늦음"))
json.dump(rows, open(O / f"verify_r{RN}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--fix" in sys.argv:
    FX = json.load(open(O / "onsets_fix.json", encoding="utf-8")) if (O / "onsets_fix.json").exists() else {}
    nf = 0
    for r in rows:
        if r["verdict"].startswith("불합격") and r["key"]:
            FX[r["key"]] = round(r["orig"] - 2.0 + r["gem_start"], 2); nf += 1
    json.dump(FX, open(O / "onsets_fix.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("fixed onsets", nf, "(rows without key can't be fixed:", sum(1 for r in rows if r["verdict"].startswith("불합격") and not r["key"]), ")")
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
mm = lambda v: f"{int(v // 60)}:{v % 60:04.1f}"
cnt = Counter(r["verdict"].split(":")[0] for r in rows)
html = ["<meta charset=utf-8><style>body{font-family:'Malgun Gothic';font-size:20px}td{border:1px solid #ccc;padding:6px;vertical-align:top}.bad{background:#fde}</style>",
        f"<h2>자막 싱크 점검 {RN}회차 · {len(rows)}곳</h2><p>합격 {cnt.get('합격', 0)} · 불합격 {cnt.get('불합격', 0)} · 못 잼 {cnt.get('못 잼', 0)}. 기준: 자막 시작이 실제 말 시작과 ±0.3초 안.</p>"
        "<p>측정 방법: 자막 시작 앞 2초~뒤 3초 소리를 Gemini가 따로 듣고, 그 화자의 첫 음절이 나온 시각을 적음(사람이 귀로 들은 것 아님). 파형 빨간 선 = 자막 시작.</p><table>",
        "<tr><th>#</th><th>새 시간</th><th>화자·자막</th><th>파형(−2~+3초)</th><th>화면</th><th>Gemini가 들은 말</th><th>차이(자막−말)</th><th>판정</th></tr>"]
for r in rows:
    dl = "—" if r["delta"] is None else f"{r['delta']:+.2f}초"
    html.append(f"<tr class={'bad' if r['verdict'].startswith('불합격') else ''}><td>{r['k'] + 1}</td><td>{mm(r['t'])}<br><small>{r['flag']}</small></td>"
                f"<td>{r['spk']}: {r['text']}<br><small>시작 근거: {r['onset'] or '—'}{' · 읽을 시간 위해 ' + str(r['pushed']) + '초 늦춤' if r['pushed'] else ''}</small></td>"
                f"<td><img src='data:image/png;base64,{b64(OUT / ('r%d_w%02d.png' % (RN, r['k'])))}' width=450></td>"
                f"<td><img src='data:image/jpeg;base64,{b64(OUT / ('r%d_f%02d.jpg' % (RN, r['k'])))}' width=220></td>"
                f"<td>{r['heard']}</td><td>{dl}</td><td>{r['verdict']}</td></tr>")
html.append("</table>")
(OUT / f"싱크점검_r{RN}.html").write_text("\n".join(html), encoding="utf-8")
print(f"verify round {RN}", dict(cnt), "->", OUT / f"싱크점검_r{RN}.html")
