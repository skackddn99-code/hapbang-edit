"""Cut characters out of the reference art (plain light background), make head icons + reaction stickers with emoji marks.
usage: py -3.12 -I -X utf8 stickers_local.py <out_dir> <girl.png> <boy.png>
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SRC = {"녕이": sys.argv[2], "짱우": sys.argv[3]}
EMOJI = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", 109)
MARKS = {"당황": ["💦", "❗"], "화남": ["💢", "🔥"], "폭소": ["🤣", "✨"], "울음": ["💧", "😭"], "뿌듯": ["✨", "👍"], "멍": ["❓", "💤"]}

def cutout(path):
    im = Image.open(path).convert("RGB"); a = np.asarray(im).astype(int)
    bg = np.median(np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3)]), axis=0)
    near = np.abs(a - bg).sum(2) < 40
    lab, _ = ndimage.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bgmask = np.isin(lab, list(edge))
    # sparkle watermark corner & floor shadow: drop small components of foreground
    fg = ~bgmask
    fl, n = ndimage.label(fg); sizes = ndimage.sum(fg, fl, range(1, n + 1))
    keep = np.isin(fl, [i + 1 for i, s in enumerate(sizes) if s > 0.05 * sizes.max()])
    alpha = ndimage.binary_fill_holes(keep)
    alpha = ndimage.binary_opening(alpha, iterations=1)
    rgba = np.dstack([a.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")

def outline(img, w=10):
    al = img.split()[3]
    grown = al.filter(ImageFilter.MaxFilter(w * 2 + 1))
    base = Image.new("RGBA", img.size, (255, 255, 255, 0)); base.putalpha(grown)
    white = Image.new("RGBA", img.size, (255, 255, 255, 255)); white.putalpha(grown)
    white.alpha_composite(img); return white

for who, p in SRC.items():
    cu = cutout(p); bb = cu.getbbox(); cu = cu.crop(bb)
    W, H = cu.size
    head = cu.crop((0, 0, W, int(H * 0.30)))        # ears + head
    upper = cu.crop((0, 0, W, int(H * 0.52)))       # head to waist
    for name, im in (("얼굴", head), ("상반신", upper)):
        b = im.getbbox(); im = im.crop(b)
        pad = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0)); pad.alpha_composite(im, (20, 20))
        outline(pad, 8).save(OUT / f"{who}_{name}.png")
    up = Image.open(OUT / f"{who}_상반신.png")
    for emo, ms in MARKS.items():
        cv = Image.new("RGBA", (up.width + 160, up.height + 80), (0, 0, 0, 0)); cv.alpha_composite(up, (80, 80))
        d = ImageDraw.Draw(cv)
        d.text((cv.width - 170, 10), ms[0], font=EMOJI, embedded_color=True)
        d.text((10, 30), ms[1], font=EMOJI, embedded_color=True)
        if emo == "멍": cv = Image.fromarray(np.asarray(cv)).convert("RGBA")
        cv.thumbnail((700, 700)); cv.save(OUT / f"{who}_{emo}.png")
    print(who, "ok", cu.size)
