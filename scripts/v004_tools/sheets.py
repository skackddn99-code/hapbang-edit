"""Make labeled contact sheets from a /watch report's frame list.
usage: py -3.12 -I sheets.py <report.md> <out_dir> [per_sheet=20] [cols=5] [thumb_w=320]
"""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

report, out = Path(sys.argv[1]), Path(sys.argv[2])
per = int(sys.argv[3]) if len(sys.argv) > 3 else 20
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 5
tw = int(sys.argv[5]) if len(sys.argv) > 5 else 320
out.mkdir(parents=True, exist_ok=True)
items = re.findall(r"`([^`]+frame_\d+\.jpg)` \(t=([\d:]+)", report.read_text("utf-8"))
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
for s in range(0, len(items), per):
    chunk = items[s:s + per]
    thumbs = []
    for p, t in chunk:
        im = Image.open(p).convert("RGB")
        im = im.resize((tw, round(im.height * tw / im.width)))
        thumbs.append((im, t))
    th = max(i.height for i, _ in thumbs)
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), "black")
    d = ImageDraw.Draw(sheet)
    for k, (im, t) in enumerate(thumbs):
        x, y = (k % cols) * tw, (k // cols) * th
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 70, y + 26], fill="black")
        d.text((x + 4, y + 2), t, font=font, fill="yellow")
    sheet.save(out / f"sheet_{s // per + 1:02d}.jpg", quality=85)
print(len(items), "frames ->", (len(items) + per - 1) // per, "sheets")
