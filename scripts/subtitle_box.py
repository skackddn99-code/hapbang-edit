"""자막칸 예시 그림 3장(B 좌우, 가운데 한 사람, 가운데 동시) 만들기. 규격은 채널디자인/자막칸/README.md.
사용자 컴퓨터용 경로. 저장소 폴더에서 실행: py -3.12 scripts/subtitle_box.py
"""
from PIL import Image, ImageDraw, ImageFont

FRAMES = 'C:/Users/YOU/Desktop/녹화파일/편집/03_candidates/frames/'
ICON = '채널디자인/자막칸/{}_아이콘.png'
OUT = '채널디자인/자막칸/'
W, H = 1920, 1080
BOLD = 'C:/Windows/Fonts/malgunbd.ttf'

# ---- 규격 (1920x1080) ----
FONT_PX = 38                         # 글자 크기
BOX_H = 60                           # 한 줄 박스 높이 = 얼굴 아이콘 지름
ICON_D = BOX_H
GAP_ICON = 10                        # 아이콘과 글자 사이
PAD_END = 22                         # 글자 끝 여백
BOX_FILL = (20, 20, 24, 190)         # 어두운 반투명, 테두리 없음
BOTTOM = 1020                        # 맨 아래 박스의 아래 끝 y
SIDE = 40                            # B안: 화면 가장자리에서 떨어진 거리
ROW_GAP = 8                          # 두 줄로 쌓을 때 사이
COL = {'녕이': (255, 153, 204), '짱우': (255, 241, 214)}
FONT = ImageFont.truetype(BOLD, FONT_PX)


def pill_width(dr, line):
    return ICON_D + GAP_ICON + dr.textlength(line, font=FONT) + PAD_END


def pill(im, who, line, x, top, icon_right=False):
    """아이콘이 박스 한쪽 끝을 채우는 알약 모양 자막칸. x = 박스 왼쪽 끝."""
    dr = ImageDraw.Draw(im)
    w = pill_width(dr, line)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + BOX_H), BOX_H // 2, fill=BOX_FILL)
    im.alpha_composite(lay)
    ic = Image.open(ICON.format(who)).convert('RGBA').resize((ICON_D, ICON_D), Image.LANCZOS)
    if icon_right:
        im.alpha_composite(ic, (int(x + w - ICON_D), int(top)))
        tx = x + PAD_END
    else:
        im.alpha_composite(ic, (int(x), int(top)))
        tx = x + ICON_D + GAP_ICON
    dr = ImageDraw.Draw(im)
    dr.text((tx, top + BOX_H / 2), line, font=FONT, fill=COL[who], anchor='lm',
            stroke_width=2, stroke_fill=(0, 0, 0))
    return w


def frame(name, title):
    im = Image.open(FRAMES + name).convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA')
    dr = ImageDraw.Draw(im)
    f = ImageFont.truetype(BOLD, 32)
    dr.rounded_rectangle((30, 28, 40 + dr.textlength(title, font=f) + 30, 92), 16, fill=(255, 255, 255, 235))
    dr.text((52, 60), title, font=f, fill=(30, 30, 30), anchor='lm')
    return im


NY = ('녕이', '아 잠깐만! 거기 아니라고 했잖아')
JW = ('짱우', '내가 언제 그랬노')

# B안: 분할 화면
b = frame('05.jpg', 'B안 · 분할 화면 (녕이 왼쪽 / 짱우 오른쪽)')
top = BOTTOM - BOX_H
pill(b, *NY, SIDE, top)
w = pill_width(ImageDraw.Draw(b), JW[1])
pill(b, *JW, W - SIDE - w, top, icon_right=True)
b.convert('RGB').save(OUT + '예시_B_좌우분리.png')

# 가운데: 한 사람
c1 = frame('30.jpg', '분할 화면 아닌 게임 · 한 사람')
w = pill_width(ImageDraw.Draw(c1), NY[1])
pill(c1, *NY, (W - w) / 2, BOTTOM - BOX_H)
c1.convert('RGB').save(OUT + '예시_가운데_한사람.png')

# 가운데: 동시 (먼저 말한 사람이 위)
c2 = frame('30.jpg', '분할 화면 아닌 게임 · 동시에 말할 때')
d = ImageDraw.Draw(c2)
for i, (who, line) in enumerate([NY, JW]):
    w = pill_width(d, line)
    pill(c2, who, line, (W - w) / 2, BOTTOM - BOX_H - (1 - i) * (BOX_H + ROW_GAP))
c2.convert('RGB').save(OUT + '예시_가운데_동시.png')
print('ok')
