"""장면 전환 시안 04: 흰 화면 가운데에서 녕이가 이불말이 짱우를 굴린다 (보여 주기용, 최종 아님).
A 장면 → 하얗게 바뀌며 두 사람이 가운데에 '뿅' → 녕이가 밀고 짱우 이불말이가 데굴데굴(얼굴은 거의 똑바로,
좌우로 흔들리며 들썩) + 뒤로 흐르는 속도선·먼지 → 가운데에서 동그랗게 B 장면이 열림.
쓰는 법: py -3.12 -I scripts/transition_white_roll.py <A.jpg> <B.jpg> <녕이.png> <짱우말이.png> <out.mp4> [효과음.wav 최고점초] [--spin] [--solo]
  --spin : 이불말이가 실제로 데굴데굴 한 바퀴씩 굴러감(얼굴도 같이 돎, 시안 05). 없으면 좌우로만 흔들림(시안 04)
  --solo : 녕이 없이 짱우 이불말이만 가운데에서 구름
"""
import sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SPIN, SOLO = '--spin' in sys.argv, '--solo' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
A_p, B_p, ny_p, roll_p, out = args[:5]
sfx = args[5:7]
W, H, FPS = 1280, 720, 30
HOLD_A, IN, MID, OUT, HOLD_B = 0.4, 0.3, 1.5, 0.45, 0.5
A = Image.open(A_p).convert('RGB').resize((W, H), Image.LANCZOS)
B = Image.open(B_p).convert('RGB').resize((W, H), Image.LANCZOS)
ny = Image.open(ny_p).convert('RGBA'); ny = ny.resize((round(ny.width * 390 / ny.height), 390), Image.LANCZOS)
rl = Image.open(roll_p).convert('RGBA'); rl = rl.resize((round(rl.width * 250 / rl.height), 250), Image.LANCZOS)
WHITE = (255, 255, 255)
FLOOR = 560                                   # 발·이불말이 바닥 y
group_w = rl.width if SOLO else ny.width - 70 + rl.width
gx = (W - group_w) // 2                       # 두 사람 묶음 왼쪽 끝 (가운데)

def ease_out_back(t):
    c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def shadow(d, cx, w):
    d.ellipse((cx - w / 2, FLOOR - 10, cx + w / 2, FLOOR + 10), fill=(225, 225, 230))

def scene(t, pop=1.0):
    """t = 흰 화면 안에서의 시간(초). pop = 등장 크기 비율"""
    im = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(im)
    # 뒤로 흐르는 속도선
    for i in range(7):
        y = 330 + i * 34
        x = (W + 300 - ((t * 900 + i * 173) % (W + 600)))
        d.rounded_rectangle((x, y, x + 120 + (i % 3) * 40, y + 5), 3, fill=(215, 218, 228))
    step = math.sin(t * 2 * math.pi * 2.2)                     # 걸음
    bob_n = abs(step) * 8
    if SPIN:                                                    # 굴러가는 속도에 맞춰 시계 방향으로 돎(1바퀴 0.9초)
        ang = -360 * t / 0.9; bob_r = 0
    else:
        ang = 9 * math.sin(t * 2 * math.pi * 2.2)             # 이불말이 흔들림(얼굴은 거의 똑바로)
        bob_r = abs(math.sin(t * 2 * math.pi * 2.2 + 0.6)) * 12
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    nx, ny_top = gx, FLOOR - ny.height - bob_n + 6
    rx = gx if SOLO else gx + ny.width - 70; r_top = FLOOR - rl.height - bob_r
    if not SOLO: shadow(d, nx + ny.width * 0.45, 230)
    shadow(d, rx + rl.width / 2, rl.width * 0.8)
    # 먼지
    for k in range(4):
        ph = (t * 2.2 + k / 4) % 1
        px = rx + 10 - ph * 140; py = FLOOR - 8 - ph * 30; r = 6 + ph * 16
        a = int(150 * (1 - ph))
        ImageDraw.Draw(lay).ellipse((px - r, py - r, px + r, py + r), fill=(205, 205, 212, a))
    if not SOLO: lay.alpha_composite(ny, (int(nx), int(ny_top)))
    rr = rl.rotate(ang, resample=Image.BICUBIC, expand=True)
    if SPIN:                                                    # 돌아도 아래 끝이 늘 바닥에 닿게
        bb = rr.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
        lay.alpha_composite(rr, (int(rx + rl.width / 2 - rr.width / 2), int(FLOOR - bb[3])))
    else:
        lay.alpha_composite(rr, (int(rx + rl.width / 2 - rr.width / 2), int(r_top + rl.height / 2 - rr.height / 2)))
    if pop != 1.0:                                              # 가운데 기준으로 크기 조절
        s = max(pop, 0.01); big = lay.resize((round(W * s), round(H * s)), Image.LANCZOS)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay.alpha_composite(big, ((W - big.width) // 2, (H - big.height) // 2)) if s <= 1 else lay.alpha_composite(big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width + W) // 2, (big.height + H) // 2)))
    im.paste(lay, (0, 0), lay)
    return im

def iris(base, top, r):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2)); return Image.composite(top, base, m)

frames = []
frames += [A] * round(HOLD_A * FPS)
n = round(IN * FPS)
for j in range(1, n + 1):                                       # A → 흰색, 두 사람 '뿅'
    u = j / n
    frames.append(Image.blend(A, scene(u * IN, pop=ease_out_back(u)), min(1, u * 1.6)))
n = round(MID * FPS)
for j in range(n):
    frames.append(scene(IN + j / FPS))
n = round(OUT * FPS); R = math.hypot(W, H) / 2 + 10
for j in range(1, n + 1):                                       # 가운데에서 동그랗게 B가 열림
    u = j / n; u = u * u * (3 - 2 * u)
    frames.append(iris(scene(IN + MID + j / FPS), B, u * R))
frames += [B] * round(HOLD_B * FPS)

cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
if sfx:                                   # 효과음: 최고점을 두 사람 등장 직후(가운데 구간 시작)에
    d = max(0, int((HOLD_A + IN - float(sfx[1])) * 1000))
    cmd += ['-i', sfx[0], '-filter_complex', f'[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-6dB,adelay={d}|{d},apad[a]',
            '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '160k', '-shortest']
cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '21', '-preset', 'medium', '-movflags', '+faststart', out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print('frames', len(frames), 'sec', len(frames) / FPS)
