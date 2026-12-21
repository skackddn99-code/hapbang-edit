import sys, subprocess, numpy as np
from PIL import Image
A_p, B_p, ny_p, face_p, out = sys.argv[1:6]
W,H,FPS=1920,1080,30
A=np.asarray(Image.open(A_p).convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32)
B=np.asarray(Image.open(B_p).convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32)
ny=Image.open(ny_p).convert('RGBA'); nh=640; ny=ny.resize((round(ny.width*nh/ny.height),nh),Image.LANCZOS)
face0=Image.open(face_p).convert('RGBA')
R=150
NW=ny.width
hold0,dur,hold1=0.2,1.9,0.3
start_cx,end_cx=-R, W+R+NW+40
xs=np.arange(W)
def ease(t): return 0.5-0.5*np.cos(np.pi*t)
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-preset','medium',out],stdin=subprocess.PIPE)
N=round((hold0+dur+hold1)*FPS)
for i in range(N):
    t=i/FPS
    if t<hold0: u=0.0
    elif t>hold0+dur: u=1.0
    else: u=ease((t-hold0)/dur)
    if u==0: frame=A.copy()
    elif u==1: frame=B.copy()
    else:
        cx=start_cx+(end_cx-start_cx)*u
        frame=B.copy()
        # shadow on revealed scene, left of roll
        sh=np.clip((xs-(cx-R-80))/80,0,1)*(xs<cx-R+1)
        frame*= (1-0.45*sh)[None,:,None]
        flat=xs>cx+R
        frame[:,flat]=A[:,flat]
        cyl=(xs>=cx-R)&(xs<=cx+R)
        if cyl.any():
            x=xs[cyl]; phi=np.arcsin(np.clip((x-cx)/R,-1,1))
            src=cx-R*(np.pi-phi)
            ok=(src>=0)&(src<W)
            col=A[:, np.clip(src.astype(int),0,W-1)]
            # inside of blanket (no material yet) shows dark navy
            col=np.where(ok[None,:,None], col, np.array([40,44,80],np.float32))
            shade=0.35+0.65*np.cos(phi)+0.25*np.exp(-((phi+0.5)/0.25)**2)
            col=col*shade[None,:,None]
            frame[:,cyl]=col
            # rim lines
            for e in (int(cx-R),int(cx+R)):
                if 0<=e<W: frame[:,max(e-2,0):min(e+2,W)]*=0.35
        img=Image.fromarray(np.clip(frame,0,255).astype(np.uint8))
        # nyung pushing at left of roll, bottom aligned, slight bob
        nx=int(cx-R-NW+25); ny_y=H-nh+int(6*np.sin(t*40))
        img.paste(ny,(nx,ny_y),ny)
        # jjang face on top end of roll, rolling wobble
        fs=2*R+90; f=face0.resize((fs,round(fs*face0.height/face0.width)),Image.LANCZOS).rotate(4*np.sin((cx-start_cx)/R),resample=Image.BICUBIC)
        bob=int(10*abs(np.sin((cx-start_cx)/(R*0.8))))
        img.paste(f,(int(cx-f.width/2),70-bob),f)
        frame=np.asarray(img).astype(np.float32)
    ff.stdin.write(np.clip(frame,0,255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait(); print('done',N,'frames')
