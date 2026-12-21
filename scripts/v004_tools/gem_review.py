"""Ask Gemini to watch a video and give editing feedback.
usage: py -3.12 -X utf8 gem_review.py <video> <out.md> [model]
"""
import os, sys, time
from google import genai

V, OUT = sys.argv[1], sys.argv[2]
MODEL = sys.argv[3] if len(sys.argv) > 3 else "gemini-3.8-flash"
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
f = c.files.upload(file=V)
while f.state.name == "PROCESSING":
    time.sleep(5); f = c.files.get(name=f.name)
print("file", f.state.name, flush=True)
PROMPT = """너는 한국 게임 유튜브 편집 전문가다. 이 영상은 커플 게임 채널 '얼라듀오'(남자 짱우, 여자 녕이)의 It Takes Two 협동 플레이 하이라이트 편집 초안(19분)이다.
화면은 반반 분할(왼쪽 녕이, 오른쪽 짱우), 자막은 녕이=분홍(왼쪽 아래), 짱우=크림색(오른쪽 아래).
참고하는 채널: 왈도쿤, 푸린, 김노아, 이도원, 지누, 김뚜띠, 우주하마, 혜안.

아래 형식으로 한국어로 솔직하게 평가해 줘. 칭찬보다 개선점 위주로, 반드시 영상 시각(분:초)을 붙여서.
1. 첫 30초 (시청자 이탈 관점) — 무엇이 좋고 무엇이 약한지
2. 가장 웃긴 순간 TOP 5 (시각 + 이유) — 이걸 더 살리려면 어떻게 편집할지
3. 지루하거나 늘어지는 구간 (시각 + 잘라야 할지/줄여야 할지)
4. 자막 문제 (오타, 잘못된 화자 색, 너무 많음/적음, 위치) — 시각과 함께
5. 효과(줌, 큰 글자, 효과음) 타이밍이 어색한 곳, 더 넣으면 좋을 곳
6. 장면 전환이 어색한 곳 (갑자기 다른 장소로 넘어가는 곳)
7. 배경음악을 넣는다면 어떤 분위기를 어디에
8. 제목 후보 5개, 썸네일 아이디어 2개
9. 이 영상을 다음 버전으로 고칠 때 우선순위 TOP 5
"""
r = c.models.generate_content(model=MODEL, contents=[f, PROMPT])
open(OUT, "w", encoding="utf-8").write(f"# 제미나이({MODEL}) 피드백\n\n" + r.text)
print("saved", OUT, len(r.text))
try: c.files.delete(name=f.name)
except Exception as e: print("delete fail", e)
