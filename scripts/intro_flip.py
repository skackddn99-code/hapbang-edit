"""스케치북 위로 넘김 인트로: python intro_flip.py out.mp4 img1 img2 ... (마지막 그림은 길게)"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter
out, paths = sys.argv[1], sys.argv[2:]
W,H,FPS=1920,1080,30
HOLD,LAST,FLIP=0.9,1.4,0.35
pages=[Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS) for p in paths]
def flip_frame(cur,nxt,u):
    th=u*np.pi/2*1.0                      # 0..90deg about the top edge
    base=nxt.copy()
    by=H*np.cos(th)                       # bottom edge height of flipping page
    grow=1+0.18*np.sin(th)                # bottom edge comes toward viewer
    if by>2:
        dx=(W*grow-W)/2
        # QUAD maps output quad -> source corners (ul, ll, lr, ur)
        quad=(0,0, -dx,by, W+dx,by, W,0)
        # build page image on a canvas via inverse: transform takes source-quad coords; so warp by mesh
        pg=cur.transform((W,int(np.ceil(by))+1),Image.QUAD,(0,0, 0,H, W,H, W,0),Image.BICUBIC) if False else None
        # simple approach: scale vertically then widen bottom with perspective coeffs
        sc=cur.resize((W,max(1,int(by))),Image.BILINEAR)
        # shade as it turns
        shade=np.asarray(sc).astype(np.float32)*(1-0.35*np.sin(th))
        sc=Image.fromarray(shade.clip(0,255).astype(np.uint8))
        # perspective widen: rows get wider toward bottom
        arr=np.asarray(sc); h=arr.shape[0]; canvas=np.asarray(base).copy()
        # shadow cast on next page below the flipping page
        sh_h=int(60*np.sin(th)+10)
        y0=int(by); y1=min(H,y0+sh_h)
        if y1>y0:
            g=np.linspace(0.55,1,y1-y0)[:,None,None]
            canvas[y0:y1]=(canvas[y0:y1]*g).astype(np.uint8)
        for y in range(h):
            f=1+(grow-1)*(y/max(h-1,1))
            ww=int(W*f); row=np.asarray(Image.fromarray(arr[y:y+1]).resize((ww,1),Image.BILINEAR))[0]
            off=(ww-W)//2
            canvas[y]=row[off:off+W]
        base=Image.fromarray(canvas)
    return base
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-pix_fmt','yuv420p','-crf','22','-preset','medium',out],stdin=subprocess.PIPE)
n=0
for i,pg in enumerate(pages):
    hold=LAST if i==len(pages)-1 else HOLD
    for _ in range(round(hold*FPS)): ff.stdin.write(pg.tobytes()); n+=1
    if i<len(pages)-1:
        k=round(FLIP*FPS)
        for j in range(1,k+1):
            u=j/k; u=u*u*(3-2*u)
            ff.stdin.write(flip_frame(pg,pages[i+1],u).tobytes()); n+=1
ff.stdin.close(); ff.wait(); print('frames',n,'sec',n/FPS)
