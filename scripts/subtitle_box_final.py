"""자막칸 최종 — 사용자가 확정한 Gemini 시안(채널디자인/자막칸/기준_사용자확정_제미나이시안.webp)과 똑같이.

- 귀·리본(질감이 중요한 그림)은 기준 그림에서 픽셀 그대로 오려 쓴다 → scripts/cut_ears_from_reference.py
  (채널디자인/자막칸/기준에서_오린것/*.png, 위치는 위치_색.json)
- 글자·박스·테두리는 기준 그림에서 색·크기·위치를 재서 깨끗하게 새로 그린다(기준 그림 글자는 뭉개져 있어 따라 하지 않음)
- 위치 규칙: 분할 화면은 각 화면 가운데(녕이 x=480, 짱우 x=1440), 그 외는 가운데 아래(먼저 말한 사람 위)
쓰는 법:  py -3.12 scripts/subtitle_box_final.py   → 예시 3장 + 검증 비교 3장
편집 파이프라인: draw_line(im, who, text, x, top) / split_x(who, text) / stack(im, [(who, text), ...])
"""
import json, os
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '채널디자인', '자막칸') + os.sep
CUT = OUT + '기준에서_오린것' + os.sep
FRAMES = 'C:/Users/YOU/Desktop/녹화파일/편집/03_candidates/frames/'
BOLD = 'C:/Windows/Fonts/malgunbd.ttf'      # 기준 그림 이름 폭 재기·예시 그림 설명 글자용
# 자막 글꼴(이름표·대사·공동 자막): Pretendard Bold (사용자 확정 2026-12-13, 맑은 고딕 Bold에서 바꿈)
# 공식 배포처 github.com/orioncactus/pretendard v1.3.9, SIL OFL 1.1 (라이선스: C:/Users/YOU/tools/fonts/OFL_Pretendard.txt)
FONT = 'C:/Users/YOU/tools/fonts/Pretendard-Bold.ttf'
W, H = 1920, 1080
K = W / 1344                                  # 기준 그림 → 1920

# ---- 규격 (기준 그림에서 잰 값, 1920 기준) ----
BOX_H = 64
BORDER_W = 3
LINE_PX = 37
NAME_PX = LINE_PX                             # 사용자 확정(2026-12-10): 이름도 대사와 같은 크기·굵기(테두리 포함)
PAD_R = 31                                    # 대사 끝 ~ 박스 오른쪽 끝
DIV_INSET = 14                                # 나눔선 위아래 띄움
BOTTOM = 1020
MID_GAP = 20
SPLIT_CX = {'녕이': 480, '짱우': 1440}
S = {   # name_x: 이름 왼쪽 끝, div: 나눔선 x, text: 대사 시작 x (모두 박스 왼쪽 끝 기준)
    '녕이': dict(fill=(24, 23, 26, 240), border=(120, 102, 110), name=(234, 170, 202), divc=(240, 182, 212),
               name_x=38, div=123, text=146, ear='녕이_토끼귀리본'),
    '짱우': dict(fill=(28, 24, 21, 240), border=(142, 120, 108), name=(236, 196, 166), divc=(236, 192, 162),
               name_x=33, div=134, text=159, ear='짱우_강아지귀'),
}
LINEF = ImageFont.truetype(FONT, LINE_PX)
NAMEF = ImageFont.truetype(FONT, NAME_PX)
EARPOS = json.load(open(CUT + '위치_색.json', encoding='utf-8'))['ears']
EAR = {who: Image.open(CUT + s['ear'] + '.png').convert('RGBA') for who, s in S.items()}
_m = ImageDraw.Draw(Image.new('RGB', (1, 1)))

# 이름이 기준 그림(26px)보다 넓어진 만큼 나눔선·대사·귀를 옮긴다 (기준 그림과 같은 간격 유지)
for _who, _s in S.items():
    _grow = round(_m.textlength(_who, font=NAMEF) - _m.textlength(_who, font=ImageFont.truetype(BOLD, 26)))
    _s['div'] += _grow
    _s['text'] += _grow
    _s['grow'] = _grow


def _split_dog(im):
    """강아지 귀 한 장을 왼쪽·오른쪽 귀로 나눈다(가운데 빈 세로줄 기준)"""
    a = im.getchannel('A')
    cols = [a.crop((x, 0, x + 1, im.height)).getextrema()[1] for x in range(im.width)]
    mid = im.width // 2
    gap = min(range(im.width // 4, 3 * im.width // 4), key=lambda x: (cols[x], abs(x - mid)))
    return im.crop((0, 0, gap, im.height)), im.crop((gap, 0, im.width, im.height)), gap


DOG_L, DOG_R, DOG_GAP = _split_dog(EAR['짱우'])


# ---- 공동 자막 (2026-12-11 사용자 결정): 두 사람이 같은 말을 동시에 할 때 ----
# 사용자 수정(2026-12-11): "원래 자막에서 흰 테두리로" → 개인 자막칸과 같은 어두운 칸·흰 글자(검은 글자 테두리 2px),
# 칸 테두리만 흰색. 이름표·나눔선·귀 없음, 화면 가로 가운데(x=960). 높이·모서리·테두리 굵기·글꼴·크기·좌우 여백도 개인 자막칸과 같다.
# 바탕색은 녕이(24,23,26)·짱우(28,24,21) 칸의 중간값. 두 줄('\n')은 개인 자막과 같이 칸이 위로 46px씩 커진다.
JOINT = dict(fill=(26, 24, 24, 240), border=(255, 255, 255), text=(255, 255, 255))
JOINT_CX = W // 2
JOINT_PAD = PAD_R                             # 글자 양 끝 ~ 칸 끝 (개인 자막칸 대사 끝 여백과 같게)
JOINT_LINE2 = 46                              # 둘째 줄 간격 (편집 파이프라인 두 줄 개인 자막과 같게)


def joint_w(text):
    return round(JOINT_PAD * 2 + max(_m.textlength(l, font=LINEF) for l in text.split('\n')))


def joint_h(text):
    return BOX_H + JOINT_LINE2 * (len(text.split('\n')) - 1)


def draw_joint(im, text, top, cx=JOINT_CX):
    """공동 자막칸을 im(RGBA)에 그린다. top = 칸 위쪽 끝 y. 가로 가운데 = cx(기본 960). 칸 높이를 돌려준다."""
    w, h = joint_w(text), joint_h(text)
    x, top = round(cx - w / 2), round(top)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + h), BOX_H // 2, fill=JOINT['fill'],
                                          outline=JOINT['border'], width=BORDER_W)
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    for i, l in enumerate(text.split('\n')):
        d.text((cx, top + BOX_H / 2 + JOINT_LINE2 * i), l, font=LINEF, fill=JOINT['text'], anchor='mm',
               stroke_width=2, stroke_fill='black')
    return h


def box_w(who, text):
    return S[who]['text'] + _m.textlength(text, font=LINEF) + PAD_R


def ear_up(who):
    return -EARPOS[S[who]['ear']]['dy']


def draw_line(im, who, text, x, top):
    s, w = S[who], box_w(who, text)
    x, top = round(x), round(top)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + BOX_H), BOX_H // 2, fill=s['fill'],
                                          outline=s['border'], width=BORDER_W)
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    cy = top + BOX_H / 2
    d.line((x + s['div'], top + DIV_INSET, x + s['div'], top + BOX_H - DIV_INSET), fill=s['divc'], width=3)
    d.text((x + s['name_x'], cy), who, font=NAMEF, fill=s['name'], anchor='lm', stroke_width=2, stroke_fill='black')
    d.text((x + s['text'], cy), text, font=LINEF, fill='white', anchor='lm', stroke_width=2, stroke_fill='black')
    p = EARPOS[s['ear']]                       # 귀·리본: 기준 그림과 같은 높이(박스에 붙음), 가로는 넓어진 이름에 맞춤. 박스 앞
    if who == '녕이':                          # 토끼 귀+리본: 이름 가운데 위로
        im.alpha_composite(EAR[who], (x + p['dx'] + s['grow'] // 2, top + p['dy']))
    else:                                      # 강아지 귀: 왼쪽 귀 그대로, 오른쪽 귀는 이름이 넓어진 만큼 오른쪽으로
        im.alpha_composite(DOG_L, (x + p['dx'], top + p['dy']))
        im.alpha_composite(DOG_R, (x + p['dx'] + DOG_GAP + s['grow'], top + p['dy']))


def split_x(who, text):
    w = box_w(who, text)
    lo, hi = (MID_GAP, W / 2 - MID_GAP - w) if who == '녕이' else (W / 2 + MID_GAP, W - MID_GAP - w)
    return max(lo, min(SPLIT_CX[who] - w / 2, hi))


def stack(im, lines):
    """분할 아님: 가운데 아래, 먼저 말한 사람이 위. 줄 간격 = 아래 줄 귀 높이 + 9 (기준 그림: 강아지 귀 줄 24px)"""
    top, pos = BOTTOM - BOX_H, []
    for who, text in reversed(lines):
        pos.append((who, text, top))
        top -= BOX_H + ear_up(who) + 9
    for who, text, t in reversed(pos):
        draw_line(im, who, text, (W - box_w(who, text)) / 2, t)


def frame(name, label=None):
    im = Image.open(FRAMES + name).convert('RGBA').resize((W, H), Image.LANCZOS)
    if label:
        d = ImageDraw.Draw(im); f = ImageFont.truetype(BOLD, 30)
        d.rounded_rectangle((30, 28, 60 + d.textlength(label, font=f), 92), 14, fill='white')
        d.text((45, 60), label, font=f, fill='black', anchor='lm')
    return im


if __name__ == '__main__':
    NY, JW = ('녕이', '아 잠깐만! 거기 아니라고 했잖아'), ('짱우', '내가 언제 그랬노')
    b = frame('05.jpg', '최종 · 분할 화면 (각 화면 가운데)')
    for who, t in (NY, JW):
        draw_line(b, who, t, split_x(who, t), BOTTOM - BOX_H)
    b.convert('RGB').save(OUT + '예시_최종_B_좌우분리.png')
    c1 = frame('30.jpg', '최종 · 분할 화면 아님 · 한 사람'); stack(c1, [JW])
    c1.convert('RGB').save(OUT + '예시_최종_가운데_한사람.png')
    c2 = frame('30.jpg', '최종 · 분할 화면 아님 · 동시'); stack(c2, [NY, JW])
    c2.convert('RGB').save(OUT + '예시_최종_가운데_동시.png')

    # ---- 검증: 기준과 같은 장면·같은 크기·같은 자리 ----
    ref = Image.open(OUT + '기준_사용자확정_제미나이시안.webp').convert('RGB').resize((W, H), Image.LANCZOS)
    new = frame('30.jpg')
    stack(new, [NY, JW]); new = new.convert('RGB')
    f = ImageFont.truetype(BOLD, 34)
    # ① 나란히
    s1 = Image.new('RGB', (W, 2 * H + 140), 'white'); d = ImageDraw.Draw(s1)
    d.text((20, 15), '① 위: 기준(사용자 확정 Gemini 시안, 1344×756을 1920으로 확대)   아래: 새로 만든 것', font=f, fill='black')
    s1.paste(ref, (0, 70)); s1.paste(new, (0, H + 140))
    s1.resize((W // 2, s1.height // 2), Image.LANCZOS).save(OUT + '비교1_나란히.png')
    # ② 확대 (자막 부분 2배)
    crop = (560, 790, 1360, 1040)
    zr = ref.crop(crop).resize((1600, 500), Image.LANCZOS); zn = new.crop(crop).resize((1600, 500), Image.LANCZOS)
    s2 = Image.new('RGB', (1600, 1000 + 140), 'white'); d = ImageDraw.Draw(s2)
    d.text((20, 15), '② 확대: 위 기준 / 아래 새로 만든 것', font=f, fill='black')
    s2.paste(zr, (0, 70)); s2.paste(zn, (0, 640)); s2.save(OUT + '비교2_확대.png')
    # ③ 반투명 겹치기 (50%) + 어긋난 곳 표시
    blend = Image.blend(ref, new, 0.5).crop(crop).resize((1600, 500), Image.LANCZOS)
    diff = ImageChops.difference(ref, new).crop(crop).resize((1600, 500), Image.LANCZOS)
    s3 = Image.new('RGB', (1600, 1000 + 140), 'white'); d = ImageDraw.Draw(s3)
    d.text((20, 15), '③ 위: 50% 겹침(어긋나면 겹쳐 보임) / 아래: 차이(밝을수록 다름)', font=f, fill='black')
    s3.paste(blend, (0, 70)); s3.paste(diff.point(lambda v: min(255, v * 3)), (0, 640)); s3.save(OUT + '비교3_겹치기.png')
    print('ok')
