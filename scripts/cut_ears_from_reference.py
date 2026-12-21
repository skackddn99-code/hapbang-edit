"""기준 시안(기준_사용자확정_제미나이시안.webp)에서 귀·리본을 픽셀 그대로 오려 투명 PNG로 만든다.

방법: 기준 그림은 우리 시안(frames/30.jpg 위에 자막)을 Gemini가 다시 그린 것이라 배경이 거의 같다.
'귀가 없을 때 보였을 그림'(배경 + 박스 안쪽색 + 박스 테두리색)을 만들고, 기준 그림과 차이가 큰 곳을 귀로 본다.
반투명 가장자리는 알파를 추정해 배경색을 빼내서(언믹스) 색을 그대로 살린다. 모양·색·질감은 손대지 않는다.
나오는 것 (채널디자인/자막칸/기준에서_오린것/): 기준 해상도 원본(_원본크기)과 1920 기준으로 키운 것(x1.4286, Lanczos),
그리고 박스 기준 오프셋 json.
"""
import json, os
import numpy as np, cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, '채널디자인', '자막칸')
OUT = os.path.join(D, '기준에서_오린것')
REF = os.path.join(D, '기준_사용자확정_제미나이시안.webp')
BG = 'C:/Users/YOU/Desktop/녹화파일/편집/03_candidates/frames/30.jpg'
K = 1920 / 1344

ref = np.asarray(Image.open(REF).convert('RGB')).astype(np.float32)
bg = np.asarray(Image.open(BG).convert('RGB').resize((1344, 756), Image.LANCZOS)).astype(np.float32)


def box_edges(y_mid, x_from, x_to, step):
    """가로로 훑어 테두리(밝아지는 곳) 위치를 찾는다"""
    for x in range(x_from, x_to, step):
        if ref[y_mid, x].sum() > 200 and ref[y_mid, x + step].sum() < 120:
            return x
    return None


# 박스(기준 좌표). 위·아래는 col 700/650에서 잰 테두리 중심, 좌·우는 테두리 바깥 끝
BOXES = {
    '녕이': dict(l=416.5, r=926.5, t=605.8, b=651.6, fill=None, line=None),
    '짱우': dict(l=None, r=836.5, t=667.3, b=712.0, fill=None, line=None),
}
# 짱우 박스 왼쪽 끝은 귀에 가려져 있어 아래쪽(귀 아래)에서 잰다
_b = BOXES['짱우']; _rad = (_b['b'] - _b['t']) / 2
for y in (706, 707, 708):
    for x in range(495, 520):
        if ref[y, x].sum() > 230:     # 둥근 모서리라 이 높이의 끝은 안쪽으로 들어와 있음 → 보정
            dy = _rad - (_b['b'] - y)
            _b['l'] = x - 0.5 - (_rad - (_rad ** 2 - dy ** 2) ** 0.5); break
    if _b['l']: break
assert BOXES['짱우']['l'], '짱우 박스 왼쪽 끝을 못 찾음'


def pill_mask(b, inset=0.0, scale=4):
    h, w = 756 * scale, 1344 * scale
    m = np.zeros((h, w), np.uint8)
    l, r, t, bt = [(v + s) * scale for v, s in ((b['l'], inset), (b['r'], -inset), (b['t'], inset), (b['b'], -inset))]
    rad = (bt - t) / 2
    cv2.rectangle(m, (int(l + rad), int(t)), (int(r - rad), int(bt)), 255, -1)
    cv2.circle(m, (int(l + rad), int(t + rad)), int(rad), 255, -1)
    cv2.circle(m, (int(r - rad), int(t + rad)), int(rad), 255, -1)
    return cv2.resize(m, (1344, 756), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


for who, b in BOXES.items():
    outer, inner = pill_mask(b), pill_mask(b, 2.2)
    ring = np.clip(outer - inner, 0, 1)
    # 스포이트: 안쪽색 = 글자·귀 없는 어두운 곳의 중앙값, 테두리색 = 테두리 띠 위 밝은 쪽 중앙값(귀 없는 구간)
    yy, xx = np.where((inner > 0.99) & (ref.sum(2) < 110))
    b['fill'] = np.median(ref[yy, xx], 0)
    yy, xx = np.where(ring > 0.6)
    keep = xx > (b['l'] + 140)                      # 귀가 있는 왼쪽 구간은 빼고
    v = ref[yy[keep], xx[keep]]
    b['line'] = np.median(v[v.sum(1) >= np.percentile(v.sum(1), 60)], 0)
    b['outer'], b['inner'], b['ring'] = outer, inner, ring


def expected_without_ears():
    e = bg.copy()
    for b in BOXES.values():
        o, i = b['outer'][..., None], b['inner'][..., None]
        e = e * (1 - o) + b['line'] * (o - i) + b['fill'] * i
    return e


E = expected_without_ears()
diff = np.abs(ref - E).sum(2)

RABBIT_POLYS = [   # 기준 그림 좌표, 박스 윗선(y≈606)에서 끊음
    [(436.5, 565.3), (441, 567.5), (447, 575), (452, 584), (456, 593), (458.6, 600), (458.3, 606.5),
     (446, 606.5), (440, 598), (436.4, 588), (435.2, 576)],
    [(482, 565.6), (485.6, 567), (487.2, 575), (486.8, 590), (485.2, 600), (477, 606.5), (465, 606.5),
     (465.2, 595), (468, 585), (474, 574), (478, 568.5)],
]
WIN = {  # 기준 좌표 창 (x0, y0, x1, y1), 씨앗 = 박스 윗선보다 위쪽 차이 큰 점
    '녕이_토끼귀리본': ((424, 548, 500, 626), '녕이'),
    '짱우_강아지귀': ((488, 654, 597, 706), '짱우'),   # 오른쪽 끝은 나눔선(x≈599) 앞까지
}
meta = {}
for name, ((x0, y0, x1, y1), who) in WIN.items():
    b = BOXES[who]
    d = diff[y0:y1, x0:x1]
    sub = ref[y0:y1, x0:x1]
    r_, g_, b_ = sub[..., 0], sub[..., 1], sub[..., 2]
    in_box = b['outer'][y0:y1, x0:x1] > 0.3            # 테두리 포함 박스 영역: 귀·리본 색만 인정
    if who == '녕이':
        colorful = (r_ - g_ > 25) & (r_ > 110)          # 분홍 리본
    else:
        colorful = (r_ - b_ > 30) & (r_ > 80)            # 황토 강아지 귀
    yrow = np.arange(y0, y1)[:, None] + np.zeros((1, x1 - x0))
    above = yrow < b['t'] - 0.5
    band = (yrow >= b['t'] - 5) & ~in_box               # 박스 윗선 바로 위 그림자 띠
    bluish = (b_ - r_) > 6                               # 배경(푸른 회색) 얼룩
    if who == '녕이':
        out_ok = (d > 45) & ~bluish & ~(band & (sub.sum(2) < 170))
    else:
        out_ok = (r_ - b_ > 14) & (r_ > 45) & (d > 30)  # 강아지 귀는 갈색 계열만
    hard = np.where(in_box, colorful, out_ok).astype(np.uint8)
    hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    hard = cv2.morphologyEx(hard, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # 박스 위로 나온 부분이 있는 덩어리만 (이름 글자처럼 박스 안에만 있는 것은 뺌), 작은 얼룩 제외
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=8)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 60 and (above & (lab == i)).any()]
    mask = np.isin(lab, keep).astype(np.uint8)
    # 가는 배경 찌꺼기(나뭇가지·박스 그림자 띠) 떼기: 두꺼운 몸통만 남긴 뒤 원래 윤곽으로 되돌림
    kk = 7 if who == '녕이' else 3
    core = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk, kk)))
    mask = mask & cv2.dilate(core, np.ones((3, 3), np.uint8))
    ff = mask.copy(); h_, w_ = ff.shape                  # 구멍 메우기
    cv2.floodFill(ff, np.zeros((h_ + 2, w_ + 2), np.uint8), (0, 0), 1)
    mask = (mask | (1 - ff)).astype(np.float32)
    if who == '녕이':
        # 토끼 귀는 바깥이 거의 검은색이라 어두운 배경과 자동으로 안 갈림 → 귀의 밝은 회색 윤곽선을 따라 손으로 딴 다각형(기준 좌표)
        SS = 8
        pm = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8)
        for poly in RABBIT_POLYS:
            pts = np.array([[(px - x0) * SS, (py - y0) * SS] for px, py in poly], np.int32)
            cv2.fillPoly(pm, [pts], 255)
        pm = cv2.resize(pm, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        bow = (colorful & (yrow >= b['t'] - 8)).astype(np.uint8)          # 리본 = 박스 윗선 근처 분홍
        bow = cv2.morphologyEx(bow, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(bow, connectivity=8)
        big = 1 + int(np.argmax(st2[1:, cv2.CC_STAT_AREA]))
        bow = (lab2 == big).astype(np.uint8)
        ff = bow.copy(); cv2.floodFill(ff, np.zeros((bow.shape[0] + 2, bow.shape[1] + 2), np.uint8), (0, 0), 1)
        bow = (bow | (1 - ff)).astype(np.float32)
        a = np.maximum(pm, cv2.GaussianBlur(bow, (3, 3), 0.6))
        mask = None
    if mask is not None:
        a = cv2.GaussianBlur(mask, (3, 3), 0.6)         # 가장자리 1px만 부드럽게
    fg = sub
    rgba = np.dstack([fg, a * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    bbox = im.getchannel('A').getbbox()
    im = im.crop(bbox)
    ox, oy = x0 + bbox[0], y0 + bbox[1]
    im.save(os.path.join(OUT, f'{name}_원본크기.png'))
    big = im.resize((round(im.width * K), round(im.height * K)), Image.LANCZOS)
    big.save(os.path.join(OUT, f'{name}.png'))
    meta[name] = dict(dx=round((ox - b['l']) * K), dy=round((oy - b['t']) * K), w=big.width, h=big.height)

box_meta = {who: dict(fill=[round(float(c)) for c in b['fill']], line=[round(float(c)) for c in b['line']],
                      h=round((b['b'] - b['t']) * K), l=b['l'], r=b['r'], t=b['t'], b=b['b'])
            for who, b in BOXES.items()}
json.dump(dict(ears=meta, boxes=box_meta), open(os.path.join(OUT, '위치_색.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps(dict(ears=meta, boxes=box_meta), ensure_ascii=False))
