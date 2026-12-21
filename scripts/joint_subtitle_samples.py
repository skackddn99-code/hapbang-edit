"""공동 자막(두 사람이 같은 말을 동시에) 샘플 2장 — subtitle_box_final.draw_joint 로 그린다.
쓰는 법:  py -3.12 scripts/joint_subtitle_samples.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtitle_box_final as SBF

one = SBF.frame('05.jpg', '공동 자막 · 한 줄')
SBF.draw_joint(one, '어, 어, 어, 어!', SBF.BOTTOM - SBF.BOX_H)
one.convert('RGB').save(SBF.OUT + '예시_공동자막_한줄.png')

two_text = '아 잠깐만 거기서 뛰면\n둘 다 떨어진다니까'
two = SBF.frame('05.jpg', '공동 자막 · 두 줄')
SBF.draw_joint(two, two_text, SBF.BOTTOM - SBF.joint_h(two_text))
two.convert('RGB').save(SBF.OUT + '예시_공동자막_두줄.png')
# 폰으로 보기용: 두 샘플 아래쪽 절반을 위아래로 붙인 jpg 한 장(1MB 이하)
from PIL import Image
half = [im.convert('RGB').crop((0, SBF.H // 2, SBF.W, SBF.H)) for im in (one, two)]
both = Image.new('RGB', (SBF.W, SBF.H), 'white')
both.paste(half[0], (0, 0)); both.paste(half[1], (0, SBF.H // 2))
both.resize((1280, 720), Image.LANCZOS).save(SBF.OUT + '예시_공동자막_폰용.jpg', quality=85)
print('saved', SBF.OUT + '예시_공동자막_한줄.png', SBF.OUT + '예시_공동자막_두줄.png', SBF.OUT + '예시_공동자막_폰용.jpg')
