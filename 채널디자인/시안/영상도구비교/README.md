# 그래픽 영상 도구 비교: HyperFrames vs Remotion (2026-12-11 잡일 세션 시험, 사용자 승인)

같은 3초 게임 소개 카드(채널디자인/게임소개카드 확정본과 같은 모양·문구, 1920×1080 30fps)를 두 도구로 만들어 비교.
배경은 녹화 프레임(편집/03_candidates/frames/05.jpg). 글꼴은 PC에 깔린 맑은 고딕을 그대로 씀.

| 항목 | HyperFrames 0.10.34 | Remotion 4.0.549 |
|---|---|---|
| 만드는 방식 | HTML+CSS 한 파일 + GSAP 타임라인 | React 컴포넌트(TSX) + 프레임 번호로 애니메이션 |
| 난이도 | 쉬움(웹 페이지 만들 듯) | 보통(React 지식 필요, 대신 계산·조건 처리가 자유로움) |
| 첫 렌더 | 131초(크롬 내려받기 포함) | 143초(크롬 내려받기 포함) |
| 다시 렌더 | **17초** | **11초** |
| 용량(3초) | 641KB | 470KB |
| 한글 | 정상(맑은 고딕). 결정적 글꼴 목록에 없어 경고는 뜸 | 정상(맑은 고딕) |
| 자막 기능 | 캡션 블록 있음(이번엔 안 씀) | `@remotion/captions`로 SRT 읽기 → 강조 자막 샘플 만듦 |
| 라이선스 | Apache-2.0 | 자체 라이선스: 개인은 상업 이용도 무료, 4명 이상 회사는 유료(5.0부터 외주 인원도 셈) |
| 주의 | 사용 통계 기본 켜짐 → 꺼 둠(`telemetry disable` + `DO_NOT_TRACK=1`). GSAP을 CDN에서 불러옴 | 통계 없음 |

## 파일
- `게임카드_HyperFrames.mp4`, `게임카드_Remotion.mp4` — 같은 카드
- `강조자막_Remotion.mp4` — SRT 2줄("이혼하고 싶어!", "진짜 너무한 거 아니야?")을 단어 단위로 톡 튀어나오게(마지막 단어 노란색)
- `hyperframes/index.html`, `remotion/*.tsx·meme.srt·package.json` — 만든 코드

## 실행 (설치 위치: C:\Users\YOU\tools)
공통: Node 22 포터블 `C:\Users\YOU\tools\node22` (기존 Node 20은 그대로). npm 캐시는 `tools\npm-cache`.
- HyperFrames: `tools\video-tests\hf\card`에서 `npx hyperframes render . -o out\a.mp4` (항상 `DO_NOT_TRACK=1`)
- Remotion: `tools\video-tests\rm`에서 `npx remotion render src/index.ts Card out\a.mp4`
