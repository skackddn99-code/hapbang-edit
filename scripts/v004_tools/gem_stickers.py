"""Reaction stickers of 녕이 / 짱우 from reference art via Gemini image model.
usage: py -3.12 -X utf8 gem_stickers.py <out_dir> <ref_girl.png> <ref_boy.png> [model]
"""
import os, sys, io
from pathlib import Path
from google import genai
from google.genai import types
from PIL import Image

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REF = {"녕이": sys.argv[2], "짱우": sys.argv[3]}
MODEL = sys.argv[4] if len(sys.argv) > 4 else "gemini-3-pro-image"
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
DESC = {"녕이": "the girl in black bunny-ear pajamas with pink lace trim, long black hair, sleep mask with pink bow",
        "짱우": "the boy in cream/beige pajamas with brown piping, fluffy brown poodle-ear hair, sleep mask, poodle tail"}
EMO = {"당황": "shocked and flustered, wide eyes, sweat drops, hands up",
       "화남": "angry pouting, puffed cheeks, steam/anger mark above head, fists clenched",
       "폭소": "laughing hard, eyes closed in crescent shape, tears of laughter, holding belly",
       "울음": "crying dramatically, waterfall tears, wobbly mouth",
       "뿌듯": "proud smug face, chin up, thumbs up, sparkles",
       "멍": "blank stare, dot eyes, soul leaving the body, question mark above head"}
for who, ref in REF.items():
    img = Image.open(ref)
    for emo, d in EMO.items():
        p = OUT / f"{who}_{emo}.png"
        if p.exists(): continue
        prompt = (f"Using this reference character ({DESC[who]}), draw a cute chibi (SD, 2.5 heads tall) reaction sticker of the SAME character: {d}. "
                  "Keep the outfit colors and design identical to the reference. Upper body, centered, thick white sticker outline around the character, "
                  "flat clean anime cel shading, plain pure white background, no text, no watermark.")
        for attempt in range(2):
            try:
                r = c.models.generate_content(model=MODEL, contents=[img, prompt],
                                              config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
                parts = [x for x in r.candidates[0].content.parts if getattr(x, "inline_data", None)]
                Image.open(io.BytesIO(parts[0].inline_data.data)).save(p); print("ok", p.name, flush=True); break
            except Exception as e:
                print("fail", who, emo, attempt, str(e)[:200], flush=True)
