"""스케치북 페이지 컬 인트로: 아래 모서리부터 휘어지며 위로 넘어감.
python intro_curl.py out.mp4 img1 img2 ... (마지막 그림은 길게)"""
import sys, subprocess, numpy as np
from PIL import Image
out, paths = sys.argv[1], sys.argv[2:]
W,H,FPS=1920,1080,30
HOLD,LAST,FLIP=1.0,1.5,0.7
R=140.0                                  # curl radius
BACK=np.array([246,238,224],np.float32)  # paper back colour
pages=[np.asarray(Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32) for p in paths]
ys=np.arange(H)
def curl(A,B,u):
    L=H-(H+np.pi*R)*u                    # curl line moves from bottom edge up past the top
    out=B.copy()
    # shadow of the lifting page on the next page
    sh=np.clip(1-(ys-(L+R))/90,0,1)*(ys>=L+R)*min(1,u*6)
    out*= (1-0.35*sh)[:,None,None]
    # flat, untouched part of the page
    flat=ys<L
    out[flat]=A[flat]
    # soft darkening of the flat page just before the bend
    near=flat&(ys>L-60)
    out[near]*= (1-0.15*(1-(L-ys[near])/60))[:,None,None]
    # front of the bend (quarter turn toward viewer)
    q=(ys>=L)&(ys<=L+R)
    if q.any():
        y=ys[q]; a=np.arcsin(np.clip((y-L)/R,0,1)); src=(L+R*a)
        ok=src<H
        rows=A[np.clip(src.astype(int),0,H-1)]*(1-0.3*np.sin(a))[:,None,None]
        out[q][ok]=0
        tmp=out[q]; tmp[ok]=rows[ok]; out[q]=tmp
    # back of the paper: second quarter of the bend, then the flat back lying over the page
    s_max=H-L                            # length of paper past the curl line
    if s_max>R*np.pi/2:
        q2=(ys>=L)&(ys<=L+R)
        y=ys[q2]; a=np.pi-np.arcsin(np.clip((y-L)/R,0,1)); s=R*a
        ok=s<=s_max
        tmp=out[q2]; shade=(0.78+0.22*np.sin(a))
        tmp[ok]=BACK*shade[ok][:,None,None]; out[q2]=tmp
    if s_max>R*np.pi:
        top=L-(s_max-R*np.pi)
        fb=(ys<L)&(ys>=top)
        g=np.clip((L-ys[fb])/120,0,1)
        out[fb]=(BACK*(0.9+0.1*g)[:,None])[:,None,:] if False else (BACK[None,None,:]*(0.9+0.1*g)[:,None,None])
        # faint show-through of the drawing on the back
        src=np.clip((L+R*np.pi+(L-ys[fb])).astype(int),0,H-1)
        out[fb]=out[fb]*0.93+A[src][:, ::-1]*0.0+np.mean(A[src],axis=2,keepdims=True)*0.07
    return out
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-pix_fmt','yuv420p','-crf','22','-preset','medium',out],stdin=subprocess.PIPE)
n=0
for i,pg in enumerate(pages):
    hold=LAST if i==len(pages)-1 else HOLD
    b=pg.astype(np.uint8).tobytes()
    for _ in range(round(hold*FPS)): ff.stdin.write(b); n+=1
    if i<len(pages)-1:
        k=round(FLIP*FPS)
        for j in range(1,k+1):
            u=0.5-0.5*np.cos(np.pi*j/k)
            ff.stdin.write(np.clip(curl(pg,pages[i+1],u),0,255).astype(np.uint8).tobytes()); n+=1
ff.stdin.close(); ff.wait(); print('frames',n,'sec',n/FPS)
