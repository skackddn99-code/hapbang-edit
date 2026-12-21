"""게임 소개 카드 (채널 자막칸과 같은 디자인 언어)

쓰는 법:  py -3.12 scripts/game_intro_card.py 채널디자인/게임소개카드/<게임>.json [배경프레임.jpg]
나오는 것 (채널디자인/게임소개카드/):
  카드_<out>.png  - 투명 배경 1920x1080. 캡컷에 그대로 겹쳐 넣는다(왼쪽 위 자리 고정)
  예시_<out>.png  - 게임 화면 위에 얹은 확인용 그림
json 항목: title(영문), title_ko, tags(1~2개), lines(1~2줄), footer(제작사·연도, 생략 가능), out
게임 정보는 확인된 사실만 쓴다(거짓말 금지).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '채널디자인', '게임소개카드')
EARS = os.path.join(ROOT, '채널디자인', '자막칸')
BOLD = 'C:/Windows/Fonts/malgunbd.ttf'
REG = 'C:/Windows/Fonts/malgun.ttf'
DEFAULT_BG = 'C:/Users/YOU/Desktop/녹화파일/편집/03_candidates/frames/05.jpg'

# ---- 규격 ----
X, Y = 64, 64                    # 카드 왼쪽 위
WITH_EARS = False                # 사용자 확정 2026-12-10: 소개 카드에는 귀 장식 없음
W = 720                          # 카드 폭 (화면의 약 1/3)
PAD = 34
RADIUS = 26
BOX = (20, 20, 24, 200)          # 자막칸과 같은 어두운 반투명
PINK = (255, 153, 204)           # 녕이
BROWN = (196, 140, 92)           # 짱우 (갈색 귀 색에 맞춤)
CREAM = (255, 241, 214)          # 짱우 자막 이름색
GRAY = (190, 190, 198)
F_TITLE = ImageFont.truetype(BOLD, 56)
F_KO = ImageFont.truetype(BOLD, 28)
F_TAG = ImageFont.truetype(BOLD, 24)
F_LINE = ImageFont.truetype(BOLD, 28)
F_FOOT = ImageFont.truetype(REG, 22)
EAR_H = 64                       # 카드 위로 보이는 귀 높이


def outlined(src, h, line):
    im = Image.open(src).convert('RGBA')
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    a = im.getchannel('A').filter(ImageFilter.MaxFilter(5))
    o = Image.new('RGBA', im.size, line); o.putalpha(a)
    o.alpha_composite(im)
    return o


def card(d):
    tmp = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    tw = lambda t, f: tmp.textlength(t, font=f)
    # 높이 계산
    h = PAD + 60 + 6 + 34 + 22 + 4 + 22 + 40 + 16 + len(d['lines']) * 42
    if d.get('footer'):
        h += 18 + 28
    h += PAD - 8
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    # 그림자 + 박스
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((X, Y + 6, X + W, Y + h + 6), RADIUS, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((X, Y, X + W, Y + h), RADIUS, fill=BOX)
    # 귀 장식(기본 끔). 켜면 왼쪽 위 녕이 토끼 귀, 오른쪽 위 짱우 강아지 귀(박스 뒤)
    if WITH_EARS:
        im = ears(im, h)
        dr = ImageDraw.Draw(im)
    x, y = X + PAD, Y + PAD - 6
    return body(im, dr, d, x, y, tw)


def ears(im, h):
    rab = outlined(os.path.join(EARS, '귀원본_녕이_토끼.png'), EAR_H + 10, (255, 214, 232, 235))
    dog = outlined(os.path.join(EARS, '귀원본_짱우_강아지.png'), EAR_H + 4, (255, 241, 214, 170))
    back = Image.new('RGBA', im.size, (0, 0, 0, 0))
    back.alpha_composite(rab, (X + 44, Y - EAR_H))
    back.alpha_composite(dog, (X + W - 44 - dog.width, Y - EAR_H + 6))
    back.alpha_composite(im)
    return back


def body(im, dr, d, x, y, tw):
    # 제목 (영문) + 한글 이름
    dr.text((x, y), d['title'], font=F_TITLE, fill='white', stroke_width=2, stroke_fill='black')
    y += 70
    dr.text((x, y), d['title_ko'], font=F_KO, fill=GRAY)
    y += 34 + 22
    # 두 색 밑줄 (녕이 분홍 | 짱우 갈색)
    half = (W - 2 * PAD) // 2
    dr.rounded_rectangle((x, y, x + half - 4, y + 4), 2, fill=PINK)
    dr.rounded_rectangle((x + half + 4, y, x + 2 * half, y + 4), 2, fill=BROWN)
    y += 4 + 22
    # 태그 알약
    tx = x
    for i, t in enumerate(d['tags']):
        c = PINK if i % 2 == 0 else CREAM
        w = tw(t, F_TAG) + 30
        dr.rounded_rectangle((tx, y, tx + w, y + 40), 20, outline=c, width=2, fill=(44, 42, 50, 215))  # 직접 그리면 알파가 덮어써지므로 박스보다 진한 불투명색
        dr.text((tx + 15, y + 20), t, font=F_TAG, fill=c, anchor='lm')
        tx += w + 12
    y += 40 + 16
    # 소개 1~2줄
    for ln in d['lines']:
        assert tw(ln, F_LINE) <= W - 2 * PAD, f'줄이 너무 깁니다: {ln}'
        dr.text((x, y), ln, font=F_LINE, fill='white', stroke_width=2, stroke_fill='black')
        y += 42
    if d.get('footer'):
        y += 18
        dr.text((x, y), d['footer'], font=F_FOOT, fill=GRAY)
    return im


if __name__ == '__main__':
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    bg = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_BG
    c = card(d)
    c.save(os.path.join(OUT, f"카드_{d['out']}.png"))
    f = Image.open(bg).convert('RGBA').resize((1920, 1080))
    f.alpha_composite(c)
    f.convert('RGB').save(os.path.join(OUT, f"예시_{d['out']}.png"))
    print('ok', d['out'])
