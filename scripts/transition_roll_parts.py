import sys, numpy as np
from PIL import Image, ImageDraw
from collections import deque
src, outdir = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
# --- nyung: crop, paint out effect marks, flood-fill white bg
ny = im.crop((30, 0, 745, 900)).copy()
d = ImageDraw.Draw(ny)
for box in [(290,150,420,250)]:
    b=(box[0]-30,box[1],box[2]-30,box[3]); d.rectangle(b, fill=(255,255,255))
a = np.asarray(ny).astype(int)
h, w, _ = a.shape
bgish = (a.min(axis=2) > 238) & ((a.max(axis=2)-a.min(axis=2)) < 18)
mask = np.zeros((h,w),bool); q=deque()
for y in range(h):
    for x in (0,w-1):
        if bgish[y,x]: mask[y,x]=True; q.append((y,x))
for x in range(w):
    for y in (0,h-1):
        if bgish[y,x] and not mask[y,x]: mask[y,x]=True; q.append((y,x))
while q:
    y,x=q.popleft()
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny_,nx=y+dy,x+dx
        if 0<=ny_<h and 0<=nx<w and bgish[ny_,nx] and not mask[ny_,nx]:
            mask[ny_,nx]=True; q.append((ny_,nx))
mask[600:, 660:] = True
mask[860:, :] = True
alpha = np.where(mask,0,255).astype(np.uint8)
rgba = np.dstack([np.asarray(ny), alpha])
Image.fromarray(rgba,'RGBA').save(f'{outdir}/nyung_push.png')
# --- jjang face: circular crop
cx,cy,r=1425,645,215
face = im.crop((cx-r,cy-r,cx+r,cy+r)).convert('RGBA')
m = Image.new('L',(2*r,2*r),0); ImageDraw.Draw(m).ellipse((0,0,2*r-1,2*r-1),fill=255)
face.putalpha(m); face.save(f'{outdir}/jjang_face.png')
print('ok')
