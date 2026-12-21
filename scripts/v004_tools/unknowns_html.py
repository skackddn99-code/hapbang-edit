"""Unknowns table (HTML, big text, screenshot beside text).
usage: py -3.12 -X utf8 unknowns_html.py <edit_dir> <preview.mp4> <out_dir>
needs 06_build/unknowns.json ; adds one-line situation via Gemini vision (optional)
"""
import base64, json, os, subprocess, sys, html
from pathlib import Path

E, PV, D = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); D.mkdir(exist_ok=True)
U = json.load(open(E / "06_build/unknowns.json", encoding="utf-8"))
def mmss(t): return f"{int(t // 60)}:{int(t % 60):02d}"
imgs = []
for i, u in enumerate(U, 1):
    p = D / f"{i:02d}.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(u["t"] + 0.3), "-i", PV, "-frames:v", "1",
                    "-vf", "scale=640:-2", "-q:v", "4", str(p)], check=False)
    imgs.append(p)
# one-line situation per screenshot (Gemini, batched)
sit = {}
try:
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
    for b in range(0, len(U), 12):
        parts = []
        for j in range(b, min(b + 12, len(U))):
            parts += [f"[{j + 1}]", types.Part.from_bytes(data=imgs[j].read_bytes(), mime_type="image/jpeg")]
        parts.append("각 [번호] 스크린샷은 It Takes Two 2인 화면(왼쪽 녕이, 오른쪽 짱우)이다. 각 번호마다 화면에서 보이는 상황을 한국어 한 줄(15자 안팎)로만 적어라. "
                     "자막 글자는 무시하고 화면 내용만. 실제로 보이는 것만 적고, 알 수 없으면 (불확실)이라고 적고, 지어내지 말 것. 출력: JSON 객체 {\"번호\": \"상황\"}")
        r = c.models.generate_content(model=os.environ.get("GEM_MODEL", "gemini-3.5-flash-lite"), contents=parts,
                                      config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
        sit.update({int(k): v for k, v in json.loads(r.text).items()})
except Exception as e:
    print("situation skipped:", str(e)[:120])
rows = []
for i, (u, p) in enumerate(zip(U, imgs), 1):
    b64 = base64.b64encode(p.read_bytes()).decode() if p.exists() else ""
    rows.append(f"<tr><td class=n>{i}</td><td class=t>{mmss(u['t'])}</td><td><img src='data:image/jpeg;base64,{b64}'></td>"
                f"<td>{html.escape(sit.get(i, ''))}</td><td class=l><b>{html.escape(u['spk'])}</b>: {html.escape(u['text'])}</td>"
                f"<td class=q>{html.escape(u['q'] or '이 말이 맞나요? 누가 했나요?')}</td></tr>")
page = f"""<!DOCTYPE html><html lang=ko><meta charset=utf-8><title>v004 모르는 것</title>
<style>body{{font-family:'Malgun Gothic',sans-serif;margin:20px;background:#fafafa}}h1{{font-size:28px}}p{{font-size:18px}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ccc;padding:10px;font-size:20px;vertical-align:middle;background:#fff}}
th{{background:#333;color:#fff}}img{{width:360px;border-radius:6px}}.n{{text-align:center;font-weight:bold}}.t{{font-weight:bold;white-space:nowrap}}
.l b{{color:#c0397a}}.q{{color:#b35900}}</style>
<h1>v004 확인이 필요한 곳 ({len(U)}개)</h1>
<p>타임스탬프는 <b>v004 영상 기준</b>입니다. 맞는 말과 말한 사람을 번호와 함께 알려 주세요. (웅얼웅얼) = 제가 알아듣지 못해 비워 둔 곳.</p>
<table><tr><th>번호</th><th>타임스탬프</th><th>스크린샷</th><th>상황</th><th>실제 대사 (누가: 무슨 말)</th><th>궁금한 점</th></tr>
{''.join(rows)}</table></html>"""
(D / "모르는것_v004.html").write_text(page, encoding="utf-8")
print(len(U), "rows ->", D / "모르는것_v004.html")
