"""자막칸 글꼴 시안: 배민 주아(Jua) — 보여 주기용 미리보기, 확정 아님.

subtitle_box_final.py 규격(박스·테두리·색·귀·위치)은 그대로 가져다 쓰고, 이 스크립트 안에서만
이름표·대사 글꼴을 주아 37px로 바꾼다(원래 파일은 고치지 않음).
이름 글자 폭이 바뀐 만큼 나눔선·대사 시작 위치(와 이름에 맞춰 놓는 귀)를 원래 규칙대로 다시 맞춘다:
  나눔선·대사 = 기준 위치 + (주아 37px 이름 폭 - 기준 그림 이름 폭(맑은 고딕 26px))
글꼴: C:/Users/YOU/tools/fonts/Jua-Regular.ttf (SIL OFL 1.1)
쓰는 법:  py -3.12 scripts/subtitle_box_jua_preview.py
나오는 것: 채널디자인/자막칸/글꼴시안_주아/ 예시 4장 + 폰용 jpg 1장
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtitle_box_final as SBF
from PIL import Image, ImageDraw, ImageFont

JUA = 'C:/Users/YOU/tools/fonts/Jua-Regular.ttf'
OUT = os.path.join(SBF.OUT, '글꼴시안_주아') + os.sep
os.makedirs(OUT, exist_ok=True)

# 글꼴만 바꿈 (모듈 안 값만, 파일은 그대로)
SBF.LINEF = ImageFont.truetype(JUA, SBF.LINE_PX)
SBF.NAMEF = ImageFont.truetype(JUA, SBF.NAME_PX)
ref26 = ImageFont.truetype(SBF.BOLD, 26)
for who, s in SBF.S.items():
    base_div, base_text = s['div'] - s['grow'], s['text'] - s['grow']
    grow = round(SBF._m.textlength(who, font=SBF.NAMEF) - SBF._m.textlength(who, font=ref26))
    s.update(div=base_div + grow, text=base_text + grow, grow=grow)
    print(who, 'div', s['div'], 'text', s['text'], 'grow', grow)

NY, JW = ('녕이', '아 잠깐만! 거기 아니라고 했잖아'), ('짱우', '내가 언제 그랬노')
pics = []
b = SBF.frame('05.jpg', '주아 시안 · 분할 화면 (각 화면 가운데)')
for who, t in (NY, JW):
    SBF.draw_line(b, who, t, SBF.split_x(who, t), SBF.BOTTOM - SBF.BOX_H)
pics.append(('주아_분할화면.png', b))
c1 = SBF.frame('30.jpg', '주아 시안 · 분할 화면 아님 · 한 사람'); SBF.stack(c1, [JW])
pics.append(('주아_가운데_한사람.png', c1))
c2 = SBF.frame('30.jpg', '주아 시안 · 분할 화면 아님 · 동시'); SBF.stack(c2, [NY, JW])
pics.append(('주아_가운데_동시.png', c2))
j = SBF.frame('05.jpg', '주아 시안 · 공동 자막')
SBF.draw_joint(j, '어, 어, 어, 어!', SBF.BOTTOM - SBF.BOX_H)
pics.append(('주아_공동자막.png', j))
for name, im in pics:
    im.convert('RGB').save(OUT + name)

# 폰용: 네 장의 자막 부분(아래 330px, 가로 전체)을 위아래로 쌓은 jpg 한 장(가로 1280)
TOP = SBF.H - 330
cw, ch = 1280, round(330 * 1280 / SBF.W)
lab = ImageFont.truetype(SBF.BOLD, 22)
names = ['분할 화면', '가운데 · 한 사람', '가운데 · 동시', '공동 자막']
sheet = Image.new('RGB', (cw, (ch + 34) * len(pics)), 'white')
d = ImageDraw.Draw(sheet)
for i, (_, im) in enumerate(pics):
    y = i * (ch + 34)
    d.text((10, y + 4), f'주아 시안 · {names[i]}', font=lab, fill='black')
    sheet.paste(im.convert('RGB').crop((0, TOP, SBF.W, SBF.H)).resize((cw, ch), Image.LANCZOS), (0, y + 34))
sheet.save(OUT + '주아_한눈에_폰용.jpg', quality=88)
print('saved', OUT)
