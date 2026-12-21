"""Shorts title band (1080x330 PNG): 2 lines, Black Han Sans. Line 1 white text + red outline, line 2 red text + white outline,
same round outline thickness on every letter.
Outline is made by dilating the text shape (not the font stroker): ffmpeg drawtext/FreeType stroke skipped some glyphs
of Black Han Sans (e.g. '하' got no outline - user 2026-12-14 "몇개는 되어있고 몇개는 안되어있어").
usage: py -3.12 shorts_title.py "<line 1>" "<line 2>" out.png [--outline 6]"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = "C:/Users/YOU/tools/fonts/BlackHanSans-Regular.ttf"
W, H, SIZE = 1080, 330, 92
l1, l2, out = sys.argv[1], sys.argv[2], sys.argv[3]
ow = int(sys.argv[sys.argv.index("--outline") + 1]) if "--outline" in sys.argv else 6
f = ImageFont.truetype(FONT, SIZE)
img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
RED, WHITE = (255, 59, 59, 255), (255, 255, 255, 255)
for text, y, col, line in ((l1, 58, WHITE, RED), (l2, 178, RED, WHITE)):
    while f.getlength(text) > W - 60 and f.size > 50: f = ImageFont.truetype(FONT, f.size - 2)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text(((W - f.getlength(text)) / 2, y), text, font=f, fill=255)
    edge = m.filter(ImageFilter.GaussianBlur(ow * 0.6)).point(lambda v: 255 if v > 8 else 0)   # round, same thickness around every glyph
    edge = edge.filter(ImageFilter.GaussianBlur(0.8))                                        # soft edge
    img.paste(line, (0, 0), edge); img.paste(col, (0, 0), m)
    f = ImageFont.truetype(FONT, SIZE)
img.convert("RGB").save(out); print("saved", out)
