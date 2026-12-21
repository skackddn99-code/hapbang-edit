"""Render speaker subtitles (channel spec 3da8862/f4f32c1: [name tag | line] box + ears) as a transparent overlay video in EDIT time.
usage: py -3.12 -I -X utf8 render_subs.py <edit_dir> <repo_dir> <total_seconds> [layout=B|center] [--test out.jpg bg.jpg]
in : 06_build/subs.json [{spk,s,e,text}]   out: 06_build/subs_overlay.mov (png codec, alpha, 30fps)
"""
import json, subprocess, sys, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

E, R, TOTAL = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
LAYOUT = sys.argv[4] if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else "B"
O = E / "06_build"; F = O / "subs_png_v2"; F.mkdir(exist_ok=True)
D = R / "채널디자인/자막칸"
W, H = 1920, 1080
BOLD = "C:/Windows/Fonts/malgunbd.ttf"
FONT_PX, BOX_H, PAD_X, BOX_RGBA = 38, 60, 26, (20, 20, 24, 190)
BOTTOM, LEFT_X, RIGHT_X, LINE2, ROW_GAP = 1020, 50, 1870, 46, 46
EAR_H, TUCK, TAG_PAD, DOG_H, DOG_UP = 40, 6, 30, 44, 16
COL = {"녕이": (255, 153, 204), "짱우": (212, 163, 115)}   # a2f21cf: 짱우 name/divider brown #D4A373
EAR_LINE = {"녕이": (255, 214, 232, 235), "짱우": (255, 241, 214, 160)}
FONT = ImageFont.truetype(BOLD, FONT_PX); TAGF = ImageFont.truetype(BOLD, 30)
probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

def outline(h, target_h, lc, la):
    k = h.height / target_h; pad = int(3 * k)
    big = Image.new("RGBA", (h.width + 2 * pad, h.height + 2 * pad), (0, 0, 0, 0)); big.alpha_composite(h, (pad, pad))
    line = big.getchannel("A").filter(ImageFilter.MaxFilter(min(int(2 * k) | 1, 59)))
    out = Image.new("RGBA", big.size, lc + (0,)); out.putalpha(line.point(lambda v: v * la // 255)); out.alpha_composite(big)
    return out.resize((round(out.width * (target_h + 3) / out.height), target_h + 3), Image.LANCZOS)

RABBIT = outline(Image.open(D / "귀원본_녕이_토끼.png").convert("RGBA"), EAR_H + TUCK, EAR_LINE["녕이"][:3], EAR_LINE["녕이"][3])
_src = Image.open(D / "귀원본_짱우_강아지.png").convert("RGBA")
DOG = []
for bx in ((0, 0, _src.width // 2, _src.height), (_src.width // 2, 0, _src.width, _src.height)):
    hh = _src.crop(bx); hh = hh.crop(hh.getchannel("A").getbbox())
    DOG.append(outline(hh, DOG_H, EAR_LINE["짱우"][:3], 200))
DOG_L, DOG_R = DOG

def widths(who, lines):
    nw = probe.textlength(who, font=TAGF)
    tag = DOG_L.width * 0.6 + 6 + nw + 6 + DOG_R.width + 4 if who == "짱우" else TAG_PAD * 2 + nw
    return tag, tag + 20 + max(probe.textlength(l, font=FONT) for l in lines) + PAD_X

def caption(im, who, text, x, bottom):
    lines = text.split("\n"); tag, w = widths(who, lines)
    h = BOX_H + LINE2 * (len(lines) - 1); top = bottom - h
    if who == "녕이":   # rabbit ears above the name tag, behind the box
        im.alpha_composite(RABBIT, (int(x + (tag - RABBIT.width) / 2), int(top - RABBIT.height + TUCK)))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, bottom), BOX_H // 2, fill=BOX_RGBA)
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    d.line((x + tag, top + 10, x + tag, bottom - 10), fill=COL[who], width=3)
    nx = x + DOG_L.width * 0.6 + 6 + probe.textlength(who, font=TAGF) / 2 if who == "짱우" else x + tag / 2
    d.text((nx, top + h / 2), who, font=TAGF, fill=COL[who], anchor="mm")
    for i, l in enumerate(lines):
        d.text((x + tag + 20, top + BOX_H / 2 + LINE2 * i), l, font=FONT, fill=(255, 255, 255), anchor="lm",
               stroke_width=2, stroke_fill=(0, 0, 0))
    if who == "짱우":   # drooping dog ears on both ends of the name tag, in front of the box
        im.alpha_composite(DOG_L, (int(x - DOG_L.width * 0.4), int(top - DOG_UP)))
        im.alpha_composite(DOG_R, (int(x + tag - DOG_R.width - 4), int(top - DOG_UP)))
    return h

# ---- final spec 72c0959: repo scripts/subtitle_box_final.py (ribbon, speaker-colour border, round dog ears) ----
import importlib.util as _iu
_sp = _iu.spec_from_file_location("sbf", R / "scripts/subtitle_box_final.py"); SBF = _iu.module_from_spec(_sp); _sp.loader.exec_module(SBF)
F = O / "subs_png_d8a9029"; F.mkdir(exist_ok=True)

def fin_w(who, lines):
    return max(SBF.box_w(who, l) for l in lines)

def fin_draw(im, who, text, x, bottom):
    """one line -> repo draw_line as is (d8a9029). Two lines -> same drawing, box grows upward; ears stay on the box top line."""
    lines = text.split("\n")
    if len(lines) == 1:
        SBF.draw_line(im, who, text, x, bottom - SBF.BOX_H); return SBF.BOX_H
    s = SBF.S[who]; w = fin_w(who, lines); h = SBF.BOX_H + LINE2 * (len(lines) - 1); top = round(bottom - h); x = round(x)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, top, x + w, top + h), SBF.BOX_H // 2, fill=s["fill"], outline=s["border"], width=SBF.BORDER_W)
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.line((x + s["div"], top + SBF.DIV_INSET, x + s["div"], top + h - SBF.DIV_INSET), fill=s["divc"], width=3)
    d.text((x + s["name_x"], top + h / 2), who, font=SBF.NAMEF, fill=s["name"], anchor="lm", stroke_width=2, stroke_fill="black")
    for i, l in enumerate(lines):
        d.text((x + s["text"], top + SBF.BOX_H / 2 + LINE2 * i), l, font=SBF.LINEF, fill="white", anchor="lm", stroke_width=2, stroke_fill="black")
    pe = SBF.EARPOS[s["ear"]]
    if who == "녕이": im.alpha_composite(SBF.EAR[who], (x + pe["dx"] + s["grow"] // 2, top + pe["dy"]))
    else:
        im.alpha_composite(SBF.DOG_L, (x + pe["dx"], top + pe["dy"])); im.alpha_composite(SBF.DOG_R, (x + pe["dx"] + SBF.DOG_GAP + s["grow"], top + pe["dy"]))
    return h
def render(active):
    key = hashlib.md5(("d8a9029j" + LAYOUT + json.dumps(active, ensure_ascii=False)).encode()).hexdigest()[:16]
    p = F / f"{key}.png"
    if p.exists(): return p
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if LAYOUT == "B":
        others = [a for a in active if a[0] != "같이"]
        for who, text in active:
            if who == "같이" and hasattr(SBF, "draw_joint"):   # joint box comes from the repo design module (made by the chores session)
                bottom = SBF.BOTTOM - ((SBF.BOX_H + 12) if others else 0)
                SBF.draw_joint(im, text, bottom - SBF.joint_h(text))   # one box; 2 lines -> taller box (repo 45a3ee5)
                continue
            if who == "같이": who = "녕이"   # until the joint design exists: draw in 녕이's slot
            w = fin_w(who, text.split("\n"))
            lo, hi = (SBF.MID_GAP, W / 2 - SBF.MID_GAP - w) if who == "녕이" else (W / 2 + SBF.MID_GAP, W - SBF.MID_GAP - w)
            fin_draw(im, who, text, max(lo, min(SBF.SPLIT_CX[who] - w / 2, hi)), SBF.BOTTOM)
    else:   # centre: stacked, first speaker on top
        bottom = SBF.BOTTOM
        for who, text in reversed(active):
            bottom -= fin_draw(im, who, text, (W - fin_w(who, text.split("\n"))) / 2, bottom) + SBF.ear_up(who) + 9
    im.save(p); return p

if "--test" in sys.argv:
    i = sys.argv.index("--test"); bg = Image.open(sys.argv[i + 2]).convert("RGBA").resize((W, H))
    demo = [("녕이", "아 잠깐만! 거기\n아니라고 했잖아"), ("짱우", "내가 언제 그랬노")]
    if "--joint" in sys.argv: demo = [("같이", "어, 어, 어, 어!")]
    if "--joint2" in sys.argv: demo = [("녕이", "한 마리 더!"), ("같이", "어, 어, 어, 어!")]
    bg.alpha_composite(Image.open(render(demo)))
    bg.convert("RGB").resize((960, 540)).save(sys.argv[i + 1]); sys.exit()

S = json.load(open(O / "subs.json", encoding="utf-8"))
pts = sorted({0.0, TOTAL} | {round(v["s"], 3) for v in S} | {round(v["e"], 3) for v in S})
lst = []
for a, b in zip(pts, pts[1:]):
    if b - a < 0.001: continue
    # compare on the same 0.001 s rounding as pts (unrounded ends that rounded up hid whole lines, fixed 2026-12-14)
    act = [(v["spk"], v["text"]) for v in sorted(S, key=lambda v: v["s"]) if round(v["s"], 3) <= a + 1e-6 and round(v["e"], 3) >= b - 1e-6]
    p = render(act); lst.append(f"file '{p.as_posix()}'\nduration {b - a:.3f}\n")
lst.append(f"file '{p.as_posix()}'\n")
(O / "subs_list.txt").write_text("".join(lst), encoding="utf-8")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(O / "subs_list.txt"),
                "-vf", "fps=30,format=rgba", "-c:v", "png", "-pix_fmt", "rgba", str(O / "subs_overlay.mov")], check=True)
print("states", len(set(lst)), "->", O / "subs_overlay.mov")
