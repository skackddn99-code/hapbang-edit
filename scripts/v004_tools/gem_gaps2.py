"""(2026-12-11 v2: after the time fix; only gaps2_todo.json; writes gem/gaps2.json, NOT applied to the edit; logs token use)
Transcribe speech regions that have no subtitle (from sync_audit.json) with a good Gemini model, 10 clips per call.
usage: py -3.12 -X utf8 gem_gaps.py <edit_dir> [models]
out: 06_build/gem/gaps.json  (ORIGINAL seconds; exact region times, no drift correction needed)
"""
import json, os, subprocess, sys, time, re
from pathlib import Path
from google import genai
from google.genai import types
E = Path(sys.argv[1]); O = E / "06_build"; G = O / "gem"; T = G / "gaps2_mp3"; T.mkdir(parents=True, exist_ok=True)
MODELS = (sys.argv[2] if len(sys.argv) > 2 else "gemini-3.8-flash,gemini-3.7-flash,gemini-3.5-flash").split(",")
assert not any("lite" in m for m in MODELS), "lite models are not allowed"
DEAD = set()
R = json.load(open(O / "gaps2_todo.json", encoding="utf-8"))
W = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
OUT = G / "gaps2.json"; USE = []
done = json.load(open(OUT, encoding="utf-8")) if OUT.exists() else []
done_ids = {d["gap"] for d in done}
import winreg
KEY = os.environ.get("GEMINI_API_KEY") or winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "GEMINI_API_KEY")[0]
c = genai.Client(api_key=KEY.strip(), http_options=types.HttpOptions(timeout=240000))
RULES = """실제로 보고 들은 것만 적고, 안 들리면 (불확실), 모든 항목에 영상 시간 근거를 붙이고, 개수를 채우려고 지어내지 말 것.
너는 한국어 받아쓰기 검수자다. 아래 [번호] 오디오 조각들은 커플 게임 유튜브 녹화(It Takes Two)에서 자막이 빠진 짧은 구간이다. 각 조각은 앞뒤 1초 여유를 포함한다.
- 화자: 짱우(남자, 마이크에서 멀어 소리가 작은 경우가 많음 — 작고 먼 목소리는 짱우일 가능성이 높다), 녕이(여자, 마이크 가까이). 게임 캐릭터 목소리는 "게임". 웃음·숨소리·효과음만 있으면 "없음".
- 문장 부호는 억양과 문맥에 맞게: 상대에게 묻는 말(끝이 올라감)은 물음표. 억양이 애매하면 sure=false, q에 적기.
- 뜻이 분명한 말실수는 의도한 말로 적는다(예: "몸막"→"몸빵"). 뜻이 애매하면 들린 그대로 적고 sure=false.
- 경상도 사투리는 들리는 그대로. 표준어로 고치지 말 것. 비속어도 들리는 그대로.
- 절대 지어내지 마라. 안 들리면 text="(웅얼웅얼)", sure=false. 화자가 애매하면 sure=false, q에 한 줄.
- s, e는 그 조각 시작부터의 초(소수 1자리), 말이 실제로 시작하는 순간이 s.
- '자동 받아쓰기 초안'은 참고만. 귀로 들은 것이 우선.
출력: JSON 배열만. 각 원소 {"gap":번호,"s":0.0,"e":0.0,"speaker":"짱우|녕이|게임|없음","text":"...","sure":true,"q":""}. 한 조각에 말이 여럿이면 원소 여러 개."""
todo = [(i, r) for i, r in enumerate(R) if i not in done_ids]
for b in range(0, len(todo), 10):
    batch = todo[b:b + 10]; parts = []; hints = []
    for i, r in batch:
        a0 = r["o"] - 1.0; dur = (r["e"] - r["s"]) + 2.0
        mp3 = T / f"gap_{i:03d}.mp3"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a0), "-t", str(dur), "-i", str(E / "00_audio/mic.wav"),
                        "-ac", "1", "-ar", "24000", "-b:a", "64k", str(mp3)], check=True)
        parts += [f"[{i}]", types.Part.from_bytes(data=mp3.read_bytes(), mime_type="audio/mp3")]
        hints.append(f"[{i}] " + " ".join(f"[{w[0] - a0:.1f}]{w[2].strip()}" for w in W if a0 <= w[0] < a0 + dur))
    prompt = RULES + "\n\n자동 받아쓰기 초안:\n" + "\n".join(hints)
    for attempt in range(40):
        live = [x for x in MODELS if x not in DEAD]
        if not live: print("all models exhausted; done", len(done), "of", len(R), "gaps"); sys.exit(2)
        MODEL = live[0]
        try:
            r = c.models.generate_content(model=MODEL, contents=parts + [prompt],
                                          config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
            u = r.usage_metadata; USE.append(dict(model=MODEL, inp=u.prompt_token_count, out=u.candidates_token_count, total=u.total_token_count)); json.dump(USE, open(G / "gaps2_usage.json", "w"), indent=0)
            items = json.loads(r.text); ids = {i for i, _ in batch}; base = {i: rr["o"] - 1.0 for i, rr in batch}
            for it in items:
                g = int(it.get("gap", -1))
                if g not in ids: continue
                it["gap"] = g; it["s"] = round(float(it["s"]) + base[g], 2); it["e"] = round(float(it["e"]) + base[g], 2); it["model"] = MODEL
                done.append(it)
            for i in ids:
                if not any(d["gap"] == i for d in done): done.append(dict(gap=i, speaker="없음", text="", s=base[i] + 1, e=base[i] + 1, model=MODEL))
            json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            print(f"gaps {b}-{b + len(batch) - 1} ok [{MODEL}]", flush=True); break
        except Exception as e:
            msg = str(e); print(f"gaps try {attempt} [{MODEL}] fail: {msg[:100]}", flush=True)
            if "429" in msg and ("PerDay" in msg or "per day" in msg): DEAD.add(MODEL); continue
            if "404" in msg: DEAD.add(MODEL); continue
            if "503" in msg or "429" in msg: MODELS.remove(MODEL); MODELS.append(MODEL); time.sleep(15); continue
            time.sleep(20)
sp = [d for d in done if d["speaker"] in ("짱우", "녕이")]
print("gaps done", len(R), "regions ->", len(sp), "speech items (짱우", sum(d["speaker"] == "짱우" for d in sp), ")")
