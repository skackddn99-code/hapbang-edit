"""아웃트로(유튜브 최종 화면) 시안: 녕이·짱우가 가운데 아래에서 손 흔들기, 좌우에 추천 영상 칸, 왼쪽 아래 구독 칸.
칸 자리는 비워 두고(미리보기에는 점선+글자 표시), 유튜브 편집기에서 최종 화면 요소를 그 위에 올린다.
쓰는 법: py -3.12 -I scripts/outro_endscreen.py <그림.png> <out.mp4> [--clean]   (--clean: 점선·안내 글자 없이)
"""
import sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, out = sys.argv[1], sys.argv[2]; CLEAN = '--clean' in sys.argv
W, H, FPS, DUR = 1280, 720, 30, 12.0
FONT = 'C:/Users/YOU/tools/fonts/Pretendard-Bold.ttf'
BG, INK = (255, 246, 236), (92, 64, 51)
VID = [(56, 150, 504, 402), (776, 150, 1224, 402)]          # 추천 영상 칸 448x252 (플레이어 너비 1/3 이상)
SUB = (150, 572, 78)                                         # 구독 칸 원(가운데 x, y, 반지름)

# 흰 배경 오려 내기: 가장자리에서 이어진 거의 흰색만 투명하게
im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(int)
white = (a.min(axis=2) > 238)
from collections import deque
h, w = white.shape; bg = np.zeros_like(white); q = deque()
for x in range(w):
    for y in (0, h - 1):
        if white[y, x] and not bg[y, x]: bg[y, x] = 1; q.append((y, x))
for y in range(h):
    for x in (0, w - 1):
        if white[y, x] and not bg[y, x]: bg[y, x] = 1; q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and white[ny, nx] and not bg[ny, nx]: bg[ny, nx] = 1; q.append((ny, nx))
alpha = Image.fromarray(((1 - bg) * 255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
ch = im.convert('RGBA'); ch.putalpha(alpha); ch = ch.crop(ch.getbbox())
CH_H = 380; ch = ch.resize((round(ch.width * CH_H / ch.height), CH_H), Image.LANCZOS)
ch.save(out.rsplit('.', 1)[0] + '_캐릭터.png')

f_big = ImageFont.truetype(FONT, 46); f_mid = ImageFont.truetype(FONT, 26); f_sm = ImageFont.truetype(FONT, 22)
def base(t):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    off = (t * 18) % 80                                     # 천천히 흐르는 물방울 무늬
    for yy in range(-80, H + 80, 80):
        for xx in range(-80, W + 80, 80):
            sx = xx + off + (40 if (yy // 80) % 2 else 0); sy = yy + off * 0.5
            d.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=(250, 232, 218))
    txt = '오늘도 봐 줘서 고마워요!'; tw = d.textlength(txt, font=f_big)
    d.text(((W - tw) / 2 + 3, 52 + 3), txt, font=f_big, fill=(240, 214, 196))
    d.text(((W - tw) / 2, 52), txt, font=f_big, fill=INK)
    for (x0, y0, x1, y1) in VID:                            # 칸 뒤 살짝 그림자 테두리(실제 영상이 덮음)
        d.rounded_rectangle((x0 - 6, y0 - 6, x1 + 6, y1 + 6), 18, fill=(246, 224, 206))
    cx, cy, r = SUB; d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(246, 224, 206))
    d.text((cx + r + 22, cy - 34), '구독하고', font=f_mid, fill=INK); d.text((cx + r + 22, cy + 4), '또 놀러 와요 ♥', font=f_mid, fill=INK)
    if not CLEAN:
        for i, (x0, y0, x1, y1) in enumerate(VID):
            d.rounded_rectangle((x0, y0, x1, y1), 12, fill=(255, 255, 255))
            for k in range(x0, x1, 18): d.line((k, y0, min(k + 9, x1), y0), fill=(190, 160, 140), width=3); d.line((k, y1, min(k + 9, x1), y1), fill=(190, 160, 140), width=3)
            for k in range(y0, y1, 18): d.line((x0, k, x0, min(k + 9, y1)), fill=(190, 160, 140), width=3); d.line((x1, k, x1, min(k + 9, y1)), fill=(190, 160, 140), width=3)
            s = ['추천 영상 자리', '최근 영상 자리'][i]; tw = d.textlength(s, font=f_sm); d.text(((x0 + x1 - tw) / 2, (y0 + y1) / 2 - 12), s, font=f_sm, fill=(170, 140, 120))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255), outline=(190, 160, 140), width=3)
        tw = d.textlength('구독 자리', font=f_sm); d.text((cx - tw / 2, cy - 12), '구독 자리', font=f_sm, fill=(170, 140, 120))
    return im

def ease_out_back(u): c = 1.7; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
cache_bg = {}
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-shortest',
                      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
N = round(DUR * FPS)
for j in range(N):
    t = j / FPS; frame = base(t)
    u = min(1, t / 0.6); s = max(0.01, ease_out_back(u))      # 처음 0.6초 '뿅'
    sway = 2.5 * math.sin(t * 2 * math.pi * 0.8); bob = abs(math.sin(t * 2 * math.pi * 0.8)) * 8
    c = ch.resize((max(1, round(ch.width * s)), max(1, round(ch.height * s))), Image.LANCZOS).rotate(sway, resample=Image.BICUBIC, expand=True)
    x = W // 2 - c.width // 2; y = H - 18 - c.height - int(bob)
    d = ImageDraw.Draw(frame); d.ellipse((W / 2 - 150 * s, H - 30, W / 2 + 150 * s, H - 8), fill=(240, 220, 204))
    frame.paste(c, (x, y), c)
    for k in range(6):                                       # 둥실 떠오르는 하트
        ph = (t * 0.35 + k / 6) % 1; hx = W / 2 + (-190 if k % 2 else 190) + 30 * math.sin(t * 2 + k); hy = H - 120 - ph * 300
        r = 9 + 4 * (k % 3); al = (1 - ph)
        col = tuple(int(255 * (1 - al) + v * al) for v in ((240, 128, 150) if k % 2 else (200, 150, 110)))
        d.ellipse((hx - r, hy - r, hx, hy), fill=col); d.ellipse((hx, hy - r, hx + r, hy), fill=col); d.polygon([(hx - r, hy - r / 2), (hx + r, hy - r / 2), (hx, hy + r)], fill=col)
    if t < 0.4: frame = Image.blend(Image.new('RGB', (W, H), BG), frame, t / 0.4)
    p.stdin.write(frame.tobytes())
p.stdin.close(); p.wait(); print('ok', out, N / FPS)
