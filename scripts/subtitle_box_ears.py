"""자막칸 '귀' 시안: 얼굴 아이콘 대신 박스 위에 귀(녕이=토끼, 짱우=강아지). 미확정 시안.
저장소 폴더에서 실행: py -3.12 scripts/subtitle_box_ears.py
만드는 것: 채널디자인/자막칸/예시_귀_*.png (6장), 귀_녕이_토끼.png, 귀_짱우_강아지.png (캡컷용 귀 PNG, 윤곽선 포함)
귀 원본: 귀원본_*.png (Gemini로 만든 그림에서 흰 배경을 지운 것)
"""
from PIL import Image, ImageDraw, ImageFont

FRAMES = 'C:/Users/YOU/Desktop/녹화파일/편집/03_candidates/frames/'
OUT = '채널디자인/자막칸/'
W, H = 1920, 1080
BOLD = 'C:/Windows/Fonts/malgunbd.ttf'

# ---- 규격 (축소 규격 그대로 + 귀) ----
FONT_PX, NAME_PX = 38, 26
BOX_H = 60
PAD_X = 26                      # 박스 좌우 여백
NAME_GAP = 14                   # 이름과 대사 사이
BOX_RGBA = (20, 20, 24, 190)
BOTTOM, SIDE = 1020, 40
EAR_H = 40                      # 박스 위로 보이는 귀 높이 ≈ 박스 높이 × 0.67
ROW_GAP = EAR_H + 6             # 두 줄로 쌓을 때 아래 줄 귀가 위 줄을 덮지 않게
COL = {'녕이': (255, 153, 204), '짱우': (255, 241, 214)}

FONT = ImageFont.truetype(BOLD, FONT_PX)
NAMEF = ImageFont.truetype(BOLD, NAME_PX)
TUCK = 6                        # 귀 아래 끝이 박스 뒤로 묻히는 길이
# Gemini로 만든 귀 원본(배경 투명, 아래 끝이 일직선). 사용자가 2026-12-10 Gemini 앱에서 만듦
EAR_SRC = {'녕이': OUT + '귀원본_녕이_토끼.png', '짱우': OUT + '귀원본_짱우_강아지.png'}
# 어두운 박스 위에서 보이게 넣는 밝은 윤곽선(검은 토끼 귀는 특히 필요)
EAR_LINE = {'녕이': (255, 214, 232, 235), '짱우': (255, 241, 214, 160)}


def ear_png(who):
    """귀 한 쌍 PNG(배경 투명). 높이 EAR_H+TUCK, 아래 TUCK px는 박스 뒤로 묻힌다."""
    from PIL import ImageFilter
    src = Image.open(EAR_SRC[who]).convert('RGBA')
    k = src.height / (EAR_H + TUCK)
    pad = int(3 * k)
    big = Image.new('RGBA', (src.width + 2 * pad, src.height + pad), (0, 0, 0, 0))
    big.alpha_composite(src, (pad, pad))
    a = big.getchannel('A')
    r = int(2 * k) | 1
    line = a.filter(ImageFilter.MaxFilter(r if r < 60 else 59))
    out = Image.new('RGBA', big.size, EAR_LINE[who][:3] + (0,))
    out.putalpha(line.point(lambda v: v * EAR_LINE[who][3] // 255))
    out.alpha_composite(big)
    h = EAR_H + TUCK + 3
    return out.resize((round(out.width * h / out.height), h), Image.LANCZOS)


EARS = {who: ear_png(who) for who in COL}


def box_w(dr, who, line, named):
    w = PAD_X * 2 + dr.textlength(line, font=FONT)
    if named:
        w += dr.textlength(who, font=NAMEF) + NAME_GAP
    return w


def caption(im, who, line, x, top, named, ear_at):
    """ear_at: 'left' | 'right' | 'center' — 귀를 박스 어디 위에 붙일지."""
    dr = ImageDraw.Draw(im)
    w = box_w(dr, who, line, named)
    # 박스와 귀를 같은 층에 그려 겹치는 부분이 두 번 어두워지지 않게
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + BOX_H), BOX_H // 2, fill=BOX_RGBA)
    ear = EARS[who]
    ex = {'left': x + 18, 'right': x + w - 18 - ear.width, 'center': x + (w - ear.width) / 2}[ear_at]
    ey = top - ear.height + TUCK
    ear_layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ear_layer.alpha_composite(ear, (int(ex), int(ey)))
    # 귀는 박스 뒤에 깔아서, 아래 끝이 박스 위 모서리 뒤로 들어간 것처럼 보이게
    im.alpha_composite(ear_layer)
    im.alpha_composite(lay)
    dr = ImageDraw.Draw(im)
    tx = x + PAD_X
    if named:
        dr.text((tx, top + BOX_H / 2 + 1), who, font=NAMEF, fill=COL[who], anchor='lm')
        tx += dr.textlength(who, font=NAMEF) + NAME_GAP
    dr.text((tx, top + BOX_H / 2), line, font=FONT, fill=(255, 255, 255) if named else COL[who], anchor='lm',
            stroke_width=2, stroke_fill=(0, 0, 0))


def frame(name, title):
    im = Image.open(FRAMES + name).convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA')
    dr = ImageDraw.Draw(im)
    f = ImageFont.truetype(BOLD, 32)
    dr.rounded_rectangle((30, 28, 40 + dr.textlength(title, font=f) + 30, 92), 16, fill=(255, 255, 255, 235))
    dr.text((52, 60), title, font=f, fill=(30, 30, 30), anchor='lm')
    return im


NY = ('녕이', '아 잠깐만! 거기 아니라고 했잖아')
JW = ('짱우', '내가 언제 그랬노')

for named, tag, label in ((False, '이름없음', '이름 없음'), (True, '이름있음', '이름 있음')):
    b = frame('05.jpg', f'귀 시안 · 분할 화면 · {label}')
    d = ImageDraw.Draw(b)
    caption(b, *NY, SIDE, BOTTOM - BOX_H, named, 'left')
    caption(b, *JW, W - SIDE - box_w(d, *JW, named), BOTTOM - BOX_H, named, 'right')
    b.convert('RGB').save(OUT + f'예시_귀_B_좌우분리_{tag}.png')

    c1 = frame('30.jpg', f'귀 시안 · 분할 화면 아님 · 한 사람 · {label}')
    w = box_w(ImageDraw.Draw(c1), *NY, named)
    caption(c1, *NY, (W - w) / 2, BOTTOM - BOX_H, named, 'center')
    c1.convert('RGB').save(OUT + f'예시_귀_가운데_한사람_{tag}.png')

    c2 = frame('30.jpg', f'귀 시안 · 분할 화면 아님 · 동시 · {label}')
    d = ImageDraw.Draw(c2)
    for i, (who, line) in enumerate([NY, JW]):
        w = box_w(d, who, line, named)
        caption(c2, who, line, (W - w) / 2, BOTTOM - BOX_H - (1 - i) * (BOX_H + ROW_GAP), named, 'center')
    c2.convert('RGB').save(OUT + f'예시_귀_가운데_동시_{tag}.png')

# 캡컷에 겹쳐 넣을 귀 PNG (박스 위 모서리에 아래 끝 8px를 묻어서 놓는다)
for who, fn in (('녕이', '귀_녕이_토끼.png'), ('짱우', '귀_짱우_강아지.png')):
    EARS[who].save(OUT + fn)
print('ok')


# ===== 이름표 + 귀 시안 (사용자 손그림 2026-12-10) =====
# [이름표 | 자막] 한 줄 박스. 이름표 칸 위에 귀를 단다.
# 녕이: 토끼 귀가 이름표 위로 쫑긋. 짱우: 강아지 귀가 이름표 양쪽 끝에서 아래로 축 처짐(박스 앞).
TAG_PAD = 30                    # 이름표 칸 좌우 여백(강아지 귀 안쪽 절반이 여기에 걸침)
TAG_NAME_PX = 30
TAGF = ImageFont.truetype(BOLD, TAG_NAME_PX)
DOG_H = 44                      # 강아지 귀 한쪽 높이
DOG_UP = 16                     # 박스 위로 튀어나오는 길이


def dog_halves(bright=False, dog_h=None):
    """bright=True: 비교 시안 — 밝은 크림·베이지로 다시 칠하고 진한 갈색 테두리."""
    from PIL import ImageOps
    dog_h = dog_h or DOG_H
    from PIL import ImageFilter
    src = Image.open(EAR_SRC['짱우']).convert('RGBA')
    halves = []
    for box in ((0, 0, src.width // 2, src.height), (src.width // 2, 0, src.width, src.height)):
        h = src.crop(box); h = h.crop(h.getchannel('A').getbbox())
        if bright:
            a0 = h.getchannel('A')
            h = ImageOps.colorize(ImageOps.autocontrast(h.convert('L')), black=(120, 82, 50), mid=(222, 190, 150), white=(255, 244, 222)).convert('RGBA')
            h.putalpha(a0)
        k = h.height / dog_h
        pad = int(3 * k)
        big = Image.new('RGBA', (h.width + 2 * pad, h.height + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(h, (pad, pad))
        line = big.getchannel('A').filter(ImageFilter.MaxFilter(min(int(2 * k) | 1, 59)))
        lc = (70, 45, 28) if bright else EAR_LINE['짱우'][:3]
        out = Image.new('RGBA', big.size, lc + (0,))
        out.putalpha(line.point(lambda v: v * (255 if bright else 200) // 255))
        out.alpha_composite(big)
        halves.append(out.resize((round(out.width * (dog_h + 3) / out.height), dog_h + 3), Image.LANCZOS))
    return halves


DOG_L, DOG_R = dog_halves()

# 사용자 확정 수정(2026-12-10): 짱우 자막 색은 갈색 계열(강아지 귀와 같은 계열). 어두운 박스에서 읽히게 밝은 쪽 갈색
COL['짱우'] = (212, 163, 115)    # #D4A373
# 분할 화면: 박스를 각 절반의 가운데(녕이 x=480, 짱우 x=1440)에 둔다. 가운데 선(x=960)과 화면 끝에서 최소 20px 띄움
SPLIT_CX = {'녕이': 480, '짱우': 1440}
MID_GAP = 20


def split_x(dr, who, line):
    w = tag_w(dr, who, line)[1]
    x = SPLIT_CX[who] - w / 2
    lo, hi = (MID_GAP, W / 2 - MID_GAP - w) if who == '녕이' else (W / 2 + MID_GAP, W - MID_GAP - w)
    return max(lo, min(x, hi))


def tag_w(dr, who, line):
    nw = dr.textlength(who, font=TAGF)
    if who == '짱우':   # 양쪽 강아지 귀가 이름을 가리지 않게 이름표 칸을 넓힘
        tag = DOG_L.width * 0.6 + 6 + nw + 6 + DOG_R.width + 4
    else:
        tag = TAG_PAD * 2 + nw
    return tag, tag + 20 + dr.textlength(line, font=FONT) + PAD_X


def caption_tag(im, who, line, x, top):
    dr = ImageDraw.Draw(im)
    tag, w = tag_w(dr, who, line)
    if who == '녕이':   # 토끼 귀: 이름표 칸 가운데 위, 박스 뒤
        ear = EARS['녕이']
        im.alpha_composite(ear, (int(x + (tag - ear.width) / 2), int(top - ear.height + TUCK)))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + BOX_H), BOX_H // 2, fill=BOX_RGBA)
    im.alpha_composite(lay)
    dr = ImageDraw.Draw(im)
    dr.line((x + tag, top + 10, x + tag, top + BOX_H - 10), fill=COL[who], width=3)   # 이름표 칸 나눔선
    nx = x + DOG_L.width * 0.6 + 6 + dr.textlength(who, font=TAGF) / 2 if who == '짱우' else x + tag / 2
    dr.text((nx, top + BOX_H / 2), who, font=TAGF, fill=COL[who], anchor='mm')
    dr.text((x + tag + 20, top + BOX_H / 2), line, font=FONT, fill=(255, 255, 255), anchor='lm',
            stroke_width=2, stroke_fill=(0, 0, 0))
    if who == '짱우':   # 강아지 귀: 이름표 칸 양 끝에 걸쳐 아래로 처짐, 박스 앞
        im.alpha_composite(DOG_L, (int(x - DOG_L.width * 0.4), int(top - DOG_UP)))
        im.alpha_composite(DOG_R, (int(x + tag - DOG_R.width - 4), int(top - DOG_UP)))


b = frame('05.jpg', '이름표+귀 · 분할 화면 (각 화면 가운데)')
d = ImageDraw.Draw(b)
caption_tag(b, *NY, split_x(d, *NY), BOTTOM - BOX_H)
caption_tag(b, *JW, split_x(d, *JW), BOTTOM - BOX_H)
b.convert('RGB').save(OUT + '예시_이름표귀_B_좌우분리.png')
c1 = frame('30.jpg', '이름표+귀 · 분할 화면 아님 · 한 사람')
caption_tag(c1, *JW, (W - tag_w(ImageDraw.Draw(c1), *JW)[1]) / 2, BOTTOM - BOX_H)
c1.convert('RGB').save(OUT + '예시_이름표귀_가운데_한사람.png')
c2 = frame('30.jpg', '이름표+귀 · 분할 화면 아님 · 동시')
d = ImageDraw.Draw(c2)
for i, (who, line) in enumerate([NY, JW]):
    caption_tag(c2, who, line, (W - tag_w(d, who, line)[1]) / 2, BOTTOM - BOX_H - (1 - i) * (BOX_H + ROW_GAP))
c2.convert('RGB').save(OUT + '예시_이름표귀_가운데_동시.png')
print('tag ok')

# ---- 비교 시안 (총괄 의견, 미확정): 밝은 크림 강아지 귀 + 진한 테두리 + 조금 크게 ----
DOG_L, DOG_R = dog_halves(bright=True, dog_h=54)
DOG_UP = 22
b = frame('05.jpg', '비교 · 밝은 강아지 귀 · 분할 화면')
d = ImageDraw.Draw(b)
caption_tag(b, *NY, SIDE + 10, BOTTOM - BOX_H)
caption_tag(b, *JW, W - SIDE - 10 - tag_w(d, *JW)[1], BOTTOM - BOX_H)
b.convert('RGB').save(OUT + '예시_이름표귀_비교_밝은강아지귀_B_좌우분리.png')
c2 = frame('30.jpg', '비교 · 밝은 강아지 귀 · 분할 화면 아님 · 동시')
d = ImageDraw.Draw(c2)
for i, (who, line) in enumerate([NY, JW]):
    caption_tag(c2, who, line, (W - tag_w(d, who, line)[1]) / 2, BOTTOM - BOX_H - (1 - i) * (BOX_H + ROW_GAP + 6))
c2.convert('RGB').save(OUT + '예시_이름표귀_비교_밝은강아지귀_가운데_동시.png')
for nm, im in (('귀_짱우_강아지_밝은_왼쪽.png', DOG_L), ('귀_짱우_강아지_밝은_오른쪽.png', DOG_R)):
    im.save(OUT + nm)
print('compare ok')
