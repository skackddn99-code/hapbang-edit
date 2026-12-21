#!/usr/bin/env python3
"""Gemini로 유튜브 영상의 편집(효과·자막·밈)을 분석해 마크다운으로 출력합니다.

사용법: python3 scripts/analyze_video.py <유튜브 링크> [모델]
API 키는 클라우드 환경의 네트워크 시크릿으로 프록시가 자동으로 붙입니다.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
FALLBACK = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"]

PROMPT = """너는 한국 게임 스트리머 합방 영상의 편집 분석가야. 이 영상을 실제로 보고 답해.
[거짓말 금지 규칙]
- 영상에서 실제로 보고 들은 것만 적어. 추측·상상·일반 지식으로 채우지 마.
- 대사는 들린 그대로만 적어. 안 들리거나 애매하면 '(불확실)'이라고 적고 지어내지 마.
- 모든 항목에 영상 속 시간(분:초)을 근거로 붙여. 시간을 댈 수 없는 내용은 쓰지 마.
- 개수를 채우려고 억지로 만들지 마. 없으면 '없음'이라고 적어.
마크다운으로 답해.

## 영상 정보
화면에 보이는 제목/채널 단서, 길이, 출연자(커플이면 두 사람 특징), 게임/콘텐츠

## 편집 장면 (최대 12개)
| 시간 | 대사/상황 | 웃음 종류(리액션/말실수/반전/티키타카/몸개그/커플 케미 등) | 들어간 효과(자막 색·폰트·위치, 효과음, 줌, 슬로우, 짤/밈 이미지, 아바타, BGM 등 구체적으로) |

## 밈·유행어·반복 드립
| 밈 | 뜻 | 쓰인 상황 |

## 편집 스타일 규칙
'상황 → 효과' 형식으로 5개

## 게임 정보 (게임 추천용)
| 게임 이름(화면에서 확인된 것만) | 인원 | 장르·특징 | 웃음 포인트 | 커플 2인으로 할 만한지 | 근거 시간 |
"""


def normalize(url: str) -> str:
    m = re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{11})", url)
    return f"https://www.youtube.com/watch?v={m.group(1)}" if m else url


def call(model: str, url: str) -> dict:
    body = {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": url}},
        ]}],
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer proxy-injected"},  # 프록시가 실제 키로 바꿈
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    url = normalize(sys.argv[1])
    models = [sys.argv[2]] if len(sys.argv) > 2 else FALLBACK
    last = ""
    for model in models:
        for attempt in range(2):
            try:
                d = call(model, url)
                print(f"<!-- model: {model}, url: {url}, usage: {d.get('usage')} -->")
                print(d["choices"][0]["message"]["content"])
                return
            except urllib.error.HTTPError as e:
                last = f"{model}: HTTP {e.code} {e.read()[:300]!r}"
                print(last, file=sys.stderr)
                if e.code == 503 and attempt == 0:
                    time.sleep(20)
                    continue
                break
    sys.exit(f"분석 실패: {last}")


if __name__ == "__main__":
    main()
