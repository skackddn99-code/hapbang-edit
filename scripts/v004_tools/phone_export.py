"""Phone-friendly '모르는 것' table + sync check, written into the repo (편집결과/v004/), images as separate 640px jpg.
usage: py -3.12 -X utf8 phone_export.py <edit_dir> <repo_dir> [verify_round]
Screenshots come from the original recording at ORIGINAL time (the edit timeline changed after short cuts were dropped).
"""
import json, os, subprocess, sys, html as H
from pathlib import Path
from PIL import Image
E, R = Path(sys.argv[1]), Path(sys.argv[2]); RN = int(sys.argv[3]) if len(sys.argv) > 3 else 2
O = E / "06_build"; D = R / "편집결과/v004"; D.mkdir(parents=True, exist_ok=True)
MKV = E.parent / "2026-12-05 16-10-59.mkv"   # read-only
mm = lambda v: f"{int(v // 60)}:{int(v % 60):02d}"
def shot(o, out):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{o:.2f}", "-i", str(MKV), "-frames:v", "1",
                    "-vf", "scale=640:-2", "-q:v", "6", str(out)], check=True)
CSS = ("<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
       "<style>body{font-family:sans-serif;font-size:18px;margin:8px}.c{border:1px solid #ccc;border-radius:10px;padding:10px;margin:10px 0}"
       ".n{font-size:26px;font-weight:bold;color:#c0396b}img{width:100%;max-width:640px;border-radius:6px}.q{background:#fff6d6;padding:6px;border-radius:6px}"
       ".bad{border:3px solid #e33}.ok{color:#187a3a}.ng{color:#c22;font-weight:bold}small{color:#666}</style>")
# ---- 모르는 것
U = json.load(open(O / "unknowns.json", encoding="utf-8"))
sit = {}
try:
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
    for i, u in enumerate(U): shot(u["orig"] + 0.3, D / f"u{i + 1:02d}.jpg")
    for b in range(0, len(U), 12):
        parts = []
        for j in range(b, min(b + 12, len(U))):
            parts += [f"[{j + 1}]", types.Part.from_bytes(data=(D / f"u{j + 1:02d}.jpg").read_bytes(), mime_type="image/jpeg")]
        parts.append("각 [번호] 스크린샷은 It Takes Two 2인 분할 화면(왼쪽 녕이, 오른쪽 짱우)이다. 화면에 실제로 보이는 상황만 한국어 한 줄(15자 안팎)로 적어라. "
                     "알 수 없으면 (불확실). 지어내지 말 것. 출력: JSON 객체 {\"번호\": \"상황\"}")
        for model in ("gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"):
            try:
                r = c.models.generate_content(model=model, contents=parts, config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
                sit.update({int(k): v for k, v in json.loads(r.text).items()}); break
            except Exception as e: print("sit", model, str(e)[:60])
except Exception as e:
    print("situation skipped", str(e)[:80])
    for i, u in enumerate(U):
        if not (D / f"u{i + 1:02d}.jpg").exists(): shot(u["orig"] + 0.3, D / f"u{i + 1:02d}.jpg")
h = [CSS, f"<h2>v004 모르는 것 · {len(U)}줄</h2><p>답은 번호로 주세요. 예: \"3번 맞음, 7번은 짱우가 '○○'\"</p>"]
for i, u in enumerate(U):
    h.append(f"<div class=c><span class=n>{i + 1}번</span> &nbsp;새 영상 {mm(u['t'])} <small>(원본 {int(u['orig'] // 3600)}:{int(u['orig'] % 3600 // 60):02d}:{int(u['orig'] % 60):02d})</small><br>"
             f"<img src='u{i + 1:02d}.jpg'><br>상황: {H.escape(sit.get(i + 1, '—'))}<br><b>{u['spk']}</b>: {H.escape(u['text'])}"
             f"<div class=q>궁금한 점: {H.escape(u.get('q') or '잘 안 들림')}</div></div>")
(D / "모르는것.html").write_text("\n".join(h), encoding="utf-8")
# ---- 싱크 점검
V = json.load(open(O / f"verify_r{RN}.json", encoding="utf-8"))
SRC = E / "싱크점검_v004"
ok = sum(r["verdict"] == "합격" for r in V); ng = sum(r["verdict"].startswith("불합격") for r in V); na = len(V) - ok - ng
h = [CSS, f"<h2>v004 자막 싱크 점검 ({RN}회차) · {len(V)}곳</h2><p>합격 {ok} · 불합격 {ng} · 못 잼 {na}<br>"
     "기준: 자막 시작이 실제 말 시작과 ±0.3초 안. 측정: Gemini가 그 부분 소리만 따로 듣고 첫 음절 시각을 적음(사람 귀로 확인한 것 아님). 파형의 빨간 선 = 자막 시작.</p>"]
for r in V:
    k = r["k"]
    Image.open(SRC / f"r{RN}_w{k:02d}.png").convert("RGB").resize((640, 128)).save(D / f"s{k + 1:02d}_w.jpg", quality=80)
    shot(r["orig"] + 0.3, D / f"s{k + 1:02d}.jpg")
    dl = "—" if r["delta"] is None else f"{r['delta']:+.2f}초"
    cls = "ok" if r["verdict"] == "합격" else ("ng" if r["verdict"].startswith("불합격") else "")
    h.append(f"<div class='c {'bad' if cls == 'ng' else ''}'><span class=n>{k + 1}번</span> &nbsp;새 영상 {mm(r['t'])} <small>{H.escape(r.get('flag', ''))}</small><br>"
             f"<b>{r['spk']}</b>: {H.escape(r['text'])}<br><img src='s{k + 1:02d}.jpg'><br><img src='s{k + 1:02d}_w.jpg'><br>"
             f"Gemini가 들은 말: {H.escape(r.get('heard') or '—')}<br>차이(자막−말): {dl} · <span class={cls}>{r['verdict']}</span></div>")
(D / "싱크점검.html").write_text("\n".join(h), encoding="utf-8")
big = [p.name for p in D.iterdir() if p.stat().st_size > 10 * 1024 * 1024]
tot = sum(p.stat().st_size for p in D.iterdir())
print("phone export", len(U), "unknown rows,", len(V), "sync rows; files", len(list(D.iterdir())), "total %.1f MB" % (tot / 1e6), "too big:", big)
