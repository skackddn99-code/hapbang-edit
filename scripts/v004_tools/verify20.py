"""Check 20 subtitles (incl. user's 0:44 / 0:53 examples + random) against waveform, a video frame and an independent Gemini listen.
usage: py -3.12 -X utf8 verify20.py <edit_dir>
out: 편집/싱크점검_v004/싱크점검.html (+ png) and 06_build/verify20.json
"""
import json, os, random, re, subprocess, sys, base64, io
from pathlib import Path
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
E = Path(sys.argv[1]); O = E / "06_build"; OUT = E / "싱크점검_v004"; OUT.mkdir(exist_ok=True)
AU = E / "00_audio/mic.wav"; SR = sf.info(AU).samplerate; SRC = E.parent / "2026-12-05 16-10-59.mkv"   # read-only, seek by original time
S = json.load(open(O / "subs.json", encoding="utf-8")); CL = json.load(open(O / "clips.json", encoding="utf-8"))
def orig(e):
    for c in CL:
        if c["et"] <= e < c["et"] + c["d"]: return c["o0"] + e - c["et"]
pick = [x for x in S if (x["spk"] == "녕이" and "내가" in x["text"] and 44 <= x["s"] <= 47) or (x["spk"] == "짱우" and x["text"].startswith("맞다") and 58 <= x["s"] <= 62)]
random.seed(20261210)
pool = [x for x in S if x not in pick and orig(x["s"]) is not None]
pick += random.sample(pool, 20 - len(pick))
pick.sort(key=lambda x: x["s"])
F = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
rows = []
for k, x in enumerate(pick):
    o = orig(x["s"]); a0 = o - 2.0
    y, _ = sf.read(AU, start=int(a0 * SR), stop=int((o + 3.0) * SR), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    n = int(0.02 * SR); kk = len(y) // n; db = 20 * np.log10(np.sqrt((y[:kk * n].reshape(kk, n) ** 2).mean(1)) + 1e-9)
    im = Image.new("RGB", (750, 150), (250, 250, 250)); d = ImageDraw.Draw(im)
    lo, hi = np.percentile(db, 5), db.max() + 1
    for i, v in enumerate(db):
        h = int(120 * max(0, (v - lo) / (hi - lo))); X = int(i * 750 / kk); d.line((X, 135, X, 135 - h), fill=(90, 90, 160))
    sx = int(2.0 / 5.0 * 750); d.line((sx, 0, sx, 150), fill=(230, 30, 60), width=3)
    ex = int(min(5.0, 2.0 + x["e"] - x["s"]) / 5.0 * 750); d.line((ex, 0, ex, 150), fill=(30, 150, 60), width=2)
    for t in range(6): d.text((t * 150 + 2, 136), f"{t - 2:+d}s", font=F, fill=(0, 0, 0))
    wp = OUT / f"w{k:02d}.png"; im.save(wp)
    fp = OUT / f"f{k:02d}.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(o + 0.3), "-i", str(SRC), "-frames:v", "1", "-vf", "scale=360:-2", str(fp)])
    mp3 = OUT / f"a{k:02d}.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a0), "-t", "5", "-i", str(AU), "-ac", "1", "-ar", "24000", str(mp3)], check=True)
    rows.append(dict(k=k, t=round(x["s"], 2), orig=round(o, 2), spk=x["spk"], text=x["text"].replace("\n", " "), dur=round(x["e"] - x["s"], 2), pushed=x.get("pushed", 0)))
# independent Gemini listen: when does the line start in each 5 s clip (subtitle start is at 2.0 s)?
try:
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
    parts = []
    for r in rows:
        parts += [f"[{r['k']}] 대사: \"{r['text']}\" ({r['spk']})", types.Part.from_bytes(data=(OUT / f"a{r['k']:02d}.mp3").read_bytes(), mime_type="audio/mp3")]
    parts.append("실제로 들은 것만 적고, 안 들리면 (불확실), 지어내지 말 것. 각 [번호] 5초 오디오에서 적힌 대사의 첫 음절이 실제로 들리기 시작하는 시각(오디오 시작부터 초, 소수 1자리)을 적어라. "
                 "대사가 안 들리거나 확실하지 않으면 null. 출력: JSON 배열 [{\"k\":번호,\"start\":2.3,\"heard\":\"실제로 들린 말\"}]")
    for model in ("gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"):
        try:
            res = c.models.generate_content(model=model, contents=parts, config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
            G = {int(g["k"]): g for g in json.loads(res.text)}; break
        except Exception as e:
            print(model, str(e)[:80]); G = {}
except Exception as e:
    print("gemini skipped", str(e)[:100]); G = {}
for r in rows:
    g = G.get(r["k"], {}); r["gem_start"] = g.get("start"); r["heard"] = g.get("heard", "")
    r["delta"] = None if r["gem_start"] is None else round(2.0 - float(r["gem_start"]), 2)   # subtitle start minus speech start
    r["verdict"] = "확인 못 함" if r["delta"] is None else ("맞음(±0.3초)" if abs(r["delta"]) <= 0.3 else ("자막이 이름" if r["delta"] < 0 else "자막이 늦음"))
json.dump(rows, open(O / "verify20.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
mm = lambda v: f"{int(v // 60)}:{v % 60:04.1f}"
html = ["<meta charset=utf-8><style>body{font-family:'Malgun Gothic';font-size:20px}td{border:1px solid #ccc;padding:6px;vertical-align:top}</style>",
        "<h2>v004 자막 싱크 20곳 대조</h2><p>파형: 빨간 선 = 자막 시작, 초록 선 = 자막 끝, 가로 = 자막 시작 기준 −2초~+3초. "
        "Gemini 시작 = 같은 소리를 Gemini가 따로 듣고 말한 첫 음절 시각. 차이가 0.3초 안이면 맞음.</p><table>",
        "<tr><th>#</th><th>v004 시간</th><th>화자·자막</th><th>파형</th><th>화면</th><th>Gemini가 들은 말 / 시작</th><th>판정</th></tr>"]
for r in rows:
    gs = "—" if r["gem_start"] is None else f"{float(r['gem_start']) - 2.0:+.1f}초"
    html.append(f"<tr><td>{r['k'] + 1}</td><td>{mm(r['t'])}</td><td>{r['spk']}: {r['text']}<br><small>{r['dur']}초 표시"
                f"{' · 읽을 시간 때문에 ' + str(r['pushed']) + '초 늦춤' if r['pushed'] else ''}</small></td>"
                f"<td><img src='data:image/png;base64,{b64(OUT / f'w{r[chr(107)]:02d}.png')}' width=500></td>"
                f"<td><img src='data:image/jpeg;base64,{b64(OUT / f'f{r[chr(107)]:02d}.jpg')}' width=240></td>"
                f"<td>{r['heard']}<br>시작 {gs}</td><td>{r['verdict']}</td></tr>")
html.append("</table>")
(OUT / "싱크점검.html").write_text("\n".join(html), encoding="utf-8")
from collections import Counter
print("verify20", Counter(r["verdict"] for r in rows), "->", OUT / "싱크점검.html")
