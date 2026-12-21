# hapbang-edit (합방 편집 도구 모음)

커플 게임 유튜브 영상(경상도 사투리로 대화하는 2인 합방)을 편집하면서 만든 스크립트와 작업 규칙을 모아 둔 저장소입니다.
한 사람이 Claude Code와 함께 실제 영상 한 편(It Takes Two 플레이, 원본 약 3.5시간 → 약 28분)을 만들며 쌓은 것이라,
**정리된 라이브러리가 아니라 작업하면서 생긴 도구 묶음**입니다.

## 무엇을 하나요
- **받아쓰기·자막 싱크**: Whisper(faster-whisper large-v3) 단어 시간, Gemini 받아쓰기, wav2vec2 강제 정렬을 비교·합쳐서 자막 시작/끝을 말소리에 맞춤 (`realign_v3.py`, `onset_align.py`, `fa_v3.py`, `sync_audit.py` 등)
- **화자 구분**: 두 사람(남/여) 목소리를 마이크 트랙 크기 차이·음높이·화자 임베딩(speechbrain ECAPA, pyannote)으로 나눔 (`speaker.py`, `pitch.py`, `diar*.py`, `ecapa_grow.py`)
- **자막 만들기**: 넷플릭스식 화자별 색 자막, 줄 나누기(한국어 어절·수식어 규칙), 길이·속도 점검 (`v4_overlays.py`, `netflix_check.py`, `render_subs.py`)
- **컷·장면 처리**: 장면 앞뒤 여유, 말 중간에 컷이 걸리지 않게 문장 단위로 맞춤, 장면 전환 위치 계산
- **게임 소리 깔기**: 원본 녹화의 게임 소리 트랙을 편집 순서대로 다시 이어 붙임 (`game_bed_v004.py`)
- **쇼츠**: 16:9 분할 화면을 9:16 쇼츠로 바꾸고 제목 띠 붙이기 (`scripts/shorts/`)
- **채널 디자인 시안**: 자막 상자, 인트로/전환, 강조 자막(Remotion), 효과음 후보 기록 (`채널디자인/`, `scripts/*.py`)
- **작업 규칙 문서**: 자막 지침, 사투리 단어 목록, 효과 규칙, Claude Code 스킬(`.claude/skills/`)

## 있는 그대로 알려 드릴 것
- 경로가 코드 안에 **직접 적혀 있습니다**(`C:/Users/YOU/...`로 바꿔 둠). 쓰려면 각 파일 위쪽 경로를 자기 환경에 맞게 고쳐야 합니다.
- Windows + Git Bash + NVIDIA GPU 환경에서만 돌려 봤습니다. 테스트 코드는 없습니다.
- 최종 렌더(`final_render_v004_full.sh`)는 이 저장소에 없는 외부 편집 스킬 스크립트와 CapCut 프로젝트 형식에 기대고 있어서, 이 저장소만으로는 끝까지 돌아가지 않습니다.
- 파일 이름의 `v2/v3/v4`, `_test`는 시험한 흔적입니다. 지금 쓰는 쪽은 주로 `v4_*`, `realign_v3.py`, `netflix_check.py`, `game_bed_v004.py`입니다.
- 원본 영상·음성·받아쓰기 결과·그림은 넣지 않았습니다(개인 녹화물).

## 설치
- Python 3.12, ffmpeg
- 필요한 것만 골라 설치: `numpy soundfile scipy faster-whisper speechbrain pyannote.audio transformers torch google-genai stable-ts`
- Gemini를 쓰는 스크립트는 환경 변수 `GEMINI_API_KEY`가 있어야 합니다(코드에 키 없음).
- Remotion 시안은 Node.js 필요 (`채널디자인/시안/영상도구비교/remotion/package.json`)

## 사용 예
```sh
py -3.12 -I -X utf8 scripts/v004_tools/realign_v3.py <편집폴더>     # 자막 시간을 말소리에 맞춤
py -3.12 -I -X utf8 scripts/v004_tools/v4_overlays.py <편집폴더>    # 자막·오버레이 목록 만들기
py -3.12 -I scripts/v004_tools/netflix_check.py <편집폴더>/06_build/subs.json   # 자막 규칙 점검
sh scripts/shorts/make_short.sh wide.mp4 <건너뛸초> title.png out_name        # 쇼츠 만들기
```
각 스크립트 맨 위 주석에 입력·출력 파일이 적혀 있습니다.

---

## English (short)
Scripts and working notes from editing a two-person Korean (Gyeongsang dialect) gaming video with Claude Code:
transcription and subtitle timing (Whisper, Gemini, wav2vec2 alignment), two-speaker separation, Netflix-style
speaker-colored subtitles with Korean line-breaking rules, scene/cut handling, game-audio bed rebuilding, and
16:9 → 9:16 Shorts. It is a working toolbox from one real project, not a packaged library: paths are hard-coded
(replaced with `C:/Users/YOU/...`), it was only run on Windows with an NVIDIA GPU, there are no tests, and the
final render step depends on an external editing skill and CapCut that are not included. No recordings or
transcripts are included. Gemini scripts read `GEMINI_API_KEY` from the environment.

## License
MIT (`LICENSE`).
