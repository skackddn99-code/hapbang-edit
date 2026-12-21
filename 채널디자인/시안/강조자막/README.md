# 강조 자막 예능 스타일 시안 A~D (2026-12-12 잡일 세션, 사용자 승인)

사용자: "강조 자막 생각보다 안 예쁘다" → 한국 예능 느낌으로 4가지. 같은 문구 "이혼하고 싶어!", 배경은 녹화 프레임(편집/03_candidates/frames/30.jpg), 1920×1080 30fps 2.5초. 사용자가 고른 것을 효과규칙집 기본으로 정한다.

| 시안 | 모양·움직임 | 글꼴 | 파일 |
|---|---|---|---|
| A. 예능 팝 | 화면 아래 가운데, 흰 글자 + 검은 테두리 + 흰 겉테두리 2겹 + 아래 그림자. 작게 시작해 '뿅' 커지며 통통 튐(바운스) | 배민 주아 (Jua) 150px | `A_예능팝.mp4/.jpg` |
| B. 격한 반응 | 화면 가운데 빨간 글자 + 검은·흰 테두리, -6도 기울기, 처음 0.7초 세게 흔들리고 점점 잦아듦, 화면 가장자리 붉은빛 | 블랙한산스 (Black Han Sans) 150px | `B_격한반응.mp4/.jpg` |
| C. 큰 흰색 팝업 | 화면 가운데 큰 흰 글자 + 검은 테두리, 1.7배에서 0.2초 만에 제자리로 | 배민 도현 (Do Hyeon) 170px | `C_큰흰색팝업.mp4/.jpg` |
| D. 말풍선 | 화자 색 말풍선(녕이 분홍 #ff99cc, 짱우면 갈색) + 흰 테두리 + 꼬리, 이름표 '녕이', 살짝 흔들리며 등장 | 배민 주아 (Jua) 96px | `D_말풍선.mp4/.jpg` |

한눈에 보기: `한눈에_4개.jpg` (왼쪽 위 A, 오른쪽 위 B, 왼쪽 아래 C, 오른쪽 아래 D)

## 글꼴 라이선스
세 글꼴 모두 **SIL Open Font License 1.1** — 상업 이용·영상·자막에 사용 가능, 글꼴 파일 자체 판매만 금지. 출처: 구글 폰트 공식 저장소 github.com/google/fonts (ofl/jua, ofl/dohyeon, ofl/blackhansans). 주아·도현은 배달의민족(우아한형제들) 글꼴의 구글 폰트판.
파일: `C:\Users\YOU\tools\fonts` (라이선스 원문 OFL_*.txt 같이 있음, 컴퓨터 전체 설치 안 함).

## 코드
`code/Variety.tsx`(시안 A~D), `code/Root.tsx`. 실행 프로젝트: `C:\Users\YOU\tools\video-tests\rm` → `npx remotion render src/index.ts A out\a.mp4` (Node: `C:\Users\YOU\tools\node22`). 글꼴은 `public/fonts/`에서 불러옴. 문구는 `Variety.tsx`의 `TEXT`.
