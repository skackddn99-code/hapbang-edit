"""B-layout speaker icons with name below (from repo 자막칸 icons). usage: py -3.12 -I -X utf8 make_icons.py <repo> <out_dir>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R, O = Path(sys.argv[1]) / "채널디자인/자막칸", Path(sys.argv[2]); O.mkdir(parents=True, exist_ok=True)
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 32)
for who, col in (("녕이", "#FF99CC"), ("짱우", "#FFF1D6")):
    ic = Image.open(R / f"{who}_아이콘.png").convert("RGBA").resize((128, 128), Image.LANCZOS)
    cv = Image.new("RGBA", (160, 180), (0, 0, 0, 0)); cv.alpha_composite(ic, (16, 0))
    d = ImageDraw.Draw(cv); w = d.textlength(who, font=F)
    d.text(((160 - w) / 2, 132), who, font=F, fill=col, stroke_width=4, stroke_fill="black")
    cv.save(O / f"{who}_자막아이콘.png")
print("ok")
