"""Gemini re-transcription per scene (speaker-separated, dialect kept, unclear marked).
usage: py -3.12 -X utf8 gem_transcribe.py <edit_dir> <build_dir_name> [model]
in : 00_audio/mic.wav, 01_asr_mic/words.json, <build>/map.json, <build>/fixes.json
out: <build>/gem/scene_XX.json  (times in ORIGINAL seconds)
"""
import json, os, subprocess, sys, time, re
from pathlib import Path
from google import genai
from google.genai import types

E = Path(sys.argv[1]); B = E / sys.argv[2]; G = B / "gem"; G.mkdir(exist_ok=True)
MODELS = (sys.argv[3] if len(sys.argv) > 3 else "gemini-3.8-flash").split(",")
DEAD = set()
offs = json.load(open(B / "map.json", encoding="utf-8"))
words = json.load(open(E / "01_asr_mic/words.json", encoding="utf-8"))
fixes = json.load(open(B / "fixes.json", encoding="utf-8")) if (B / "fixes.json").exists() else []
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip(), http_options=types.HttpOptions(timeout=240000))

RULES = """실제로 보고 들은 것만 적고, 안 들리면 (불확실), 모든 항목에 영상 시간 근거를 붙이고, 개수를 채우려고 지어내지 말 것. 너는 한국어 받아쓰기 검수자다. 이 오디오는 커플 게임 유튜브 녹화(게임: It Takes Two)의 한 구간이다.
- 말하는 사람은 두 명: **짱우**(남자, 녹화한 사람, 마이크에서 멀리 있을 때가 많아 소리가 작거나 뭉개질 수 있음), **녕이**(여자, 짱우의 여자친구, 짱우는 '누나'라고 부름).
- 문장 부호는 억양과 문맥에 맞게: 상대에게 묻는 말(끝이 올라감)은 물음표. 억양이 애매하면 sure=false, q에 적기.
- 뜻이 분명한 말실수는 의도한 말로 적는다(예: "몸막"→"몸빵"). 뜻이 애매하면 들린 그대로 적고 sure=false.
- 둘 다 **경상도 사투리**를 쓴다. 표준어로 고치지 말고 들리는 그대로 적어라(예: 쪼끄만한, 할라카나, 머하노, 그니까).
- 게임 등장인물(컷씬 성우, 책 박사 등)의 대사는 speaker를 "게임"으로 적어라.
- **절대 지어내지 마라.** 안 들리거나 확실하지 않은 말은 text를 "(웅얼웅얼)"로 적고 sure=false.
- 한 항목에는 한 사람의 말만. 화자가 바뀌면 새 항목. 한 항목은 한 호흡(보통 1~4초).
- 같은 말을 여러 번 반복하면 그대로 다 적어라(예: "미안해 미안해 미안해").
- 비속어는 들리는 대로 적어라(나중에 가린다).
- 시간(s, e)은 이 오디오 시작부터의 초(소수 1자리). 말이 **실제로 시작하는 순간**을 s로.
- 화자가 애매하면 sure=false, q에 무엇이 애매한지 한 줄.
아래 '자동 받아쓰기 초안'은 틀린 곳이 많다(화자 정보 없음). 참고만 하고 귀로 들은 것을 우선하라.
'사용자가 직접 확인한 정답'은 반드시 그대로 반영하라(시간은 ±3초 오차).
출력: JSON 배열만. 각 원소 {"s":0.0,"e":0.0,"speaker":"짱우|녕이|게임","text":"...","sure":true,"q":""}"""

for i, m in enumerate(offs):
    out = G / f"scene_{i:02d}.json"
    if out.exists(): continue
    a0, a1 = m["src0"], m["src1"]
    mp3 = G / f"scene_{i:02d}.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a0), "-t", str(a1 - a0), "-i", str(E / "00_audio/mic.wav"),
                    "-ac", "1", "-ar", "24000", "-b:a", "64k", str(mp3)], check=True)
    draft = " ".join(f"[{w[0] - a0:.1f}]{w[2].strip()}" for w in words if a0 <= w[0] < a1)
    fx = [f"- {f['t'] - a0:.1f}초 근처: {f['fix']}" for f in fixes if a0 - 3 <= f["t"] < a1 + 3]
    prompt = RULES + "\n\n자동 받아쓰기 초안:\n" + draft + ("\n\n사용자가 직접 확인한 정답:\n" + "\n".join(fx) if fx else "")
    for attempt in range(40):
        live = [x for x in MODELS if x not in DEAD]
        if not live: print("all models exhausted"); sys.exit(1)
        MODEL = live[0]
        try:
            r = c.models.generate_content(model=MODEL, contents=[types.Part.from_bytes(data=mp3.read_bytes(), mime_type="audio/mp3"), prompt],
                                          config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
            items = json.loads(r.text)
            for it in items: it["s"] = round(float(it["s"]) + a0, 2); it["e"] = round(float(it["e"]) + a0, 2)
            json.dump(items, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            it_model = MODEL; print(f"scene {i} ok {len(items)} items, fixes {len(fx)} [{MODEL}]", flush=True); break
        except Exception as e:
            msg = str(e); print(f"scene {i} try {attempt} [{MODEL}] fail: {msg[:100]}", flush=True)
            if "429" in msg and ("PerDay" in msg or "per day" in msg): DEAD.add(MODEL); continue
            if "404" in msg: DEAD.add(MODEL); continue
            if "503" in msg or "429" in msg: MODELS.remove(MODEL); MODELS.append(MODEL); time.sleep(15); continue
            wait = re.search(r"retry in (\d+)", msg); time.sleep(min(90, int(wait.group(1)) + 2) if wait else 20)
