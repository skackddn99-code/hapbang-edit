"""Sync points Whisper could not judge: ask Gemini (mic audio only) when each subtitle line really starts. Writes 06_build/gem/sync9.json; nothing applied."""
import json, os, subprocess, sys, winreg
from pathlib import Path
from google import genai
from google.genai import types
E = Path("C:/Users/YOU/Desktop/녹화파일/편집"); G = E / "06_build/gem"; T = G / "sync9_mp3"; T.mkdir(parents=True, exist_ok=True)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.8-flash"; assert "lite" not in MODEL
KEY = os.environ.get("GEMINI_API_KEY") or winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "GEMINI_API_KEY")[0]
rows = [r for r in json.load(open("C:/Users/YOU/scratchpad/sync30.json", encoding="utf-8")) if r["d"] is None]
parts, lst = [], []
for i, r in enumerate(rows):
    a0 = r["o"] - 2.0; mp3 = T / f"s{i:02d}.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a0), "-t", "6", "-i", str(E / "00_audio/mic.wav"),
                    "-ac", "1", "-ar", "24000", "-b:a", "64k", str(mp3)], check=True)
    parts += [f"[{i}]", types.Part.from_bytes(data=mp3.read_bytes(), mime_type="audio/mp3")]; lst.append(f"[{i}] {r['spk']}: {r['text'].replace(chr(10), ' ')}")
prompt = """실제로 들은 것만 적고, 안 들리면 null, 지어내지 말 것.
아래 [번호] 오디오 조각(각 6초, 한국어 커플 게임 녹화의 마이크 소리)마다, 주어진 자막 대사가 실제로 말해지기 시작하는 순간을 조각 시작부터의 초(소수 2자리)로 적어라.
짱우=남자(마이크에서 멀어 작게 들림), 녕이=여자. 대사가 이 조각에서 안 들리면 start=null, heard에 실제로 들린 말을 적어라(안 들리면 "(불확실)").
출력: JSON 배열만. 각 원소 {"i":번호,"start":0.00 또는 null,"heard":"들린 말","sure":true}
""" + "\n".join(lst)
c = genai.Client(api_key=KEY.strip())
r = c.models.generate_content(model=MODEL, contents=parts + [prompt], config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
u = r.usage_metadata; out = json.loads(r.text)
for x in out:
    i = int(x["i"]); rr = rows[i]; x.update(o=rr["o"], et=rr["et"], spk=rr["spk"], text=rr["text"])
    x["d"] = None if x.get("start") is None else round(rr["o"] - (rr["o"] - 2.0 + float(x["start"])), 2)
json.dump(dict(rows=out, usage=dict(model=MODEL, inp=u.prompt_token_count, out=u.candidates_token_count, total=u.total_token_count)),
          open(G / "sync9.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("usage", u.prompt_token_count, u.candidates_token_count)
for x in out: print(x)
