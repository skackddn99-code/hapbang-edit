# Beeps made from pure math (no outside audio). Level: 3 dB under talk RMS of v004 완성본3 (6:20-9:20, -15.6 dBFS). usage: py -3.12 make_beeps.py <out dir>  (needs dlg.wav in cwd)
import numpy as np, soundfile as sf, sys
D=sys.argv[1]; sr=48000
y,_=sf.read("dlg.wav",dtype="float32"); W=2400
fr=np.array([np.sqrt((y[i:i+W]**2).mean()) for i in range(0,len(y)-W,W)])
act=fr[20*np.log10(fr+1e-9)>-35]; ref=np.sqrt((act**2).mean()); print("dialogue rms dBFS", round(20*np.log10(ref),1))
target=ref*10**(-3/20)   # 3 dB under talk: a pure tone sounds louder than voice
def env(n,f=0.01):
    k=int(f*sr); e=np.ones(n); r=0.5-0.5*np.cos(np.linspace(0,np.pi,k)); e[:k]=r; e[-k:]=r[::-1]; return e
def fit(x): return (x/np.sqrt((x**2).mean())*target).astype("float32")
def A(L): t=np.arange(int(L*sr))/sr; return np.sin(2*np.pi*1000*t)*env(len(t),0.008)
def B(L):  # cute: soft 1600 Hz with a little octave, rounded
    t=np.arange(int(L*sr))/sr; return (np.sin(2*np.pi*1600*t)+0.3*np.sin(2*np.pi*3200*t))*env(len(t),0.04)
def C(L):  # playful: pitch wobbles 700-1300 Hz
    t=np.arange(int(L*sr))/sr; ph=2*np.pi*(1000*t-300/(2*np.pi*7)*np.cos(2*np.pi*7*t)); return np.sin(ph)*env(len(t),0.015)
def Dd(L):  # beep-beep
    n=int(L*sr); x=np.zeros(n); b=int(n*0.4); g=int(n*0.2); t=np.arange(b)/sr; s=np.sin(2*np.pi*1100*t)*env(b,0.008); x[:b]=s; x[b+g:b+g+b]=s; return x
names={"A":("방송식기본",A),"B":("귀여운짧은",B),"C":("장난높낮이",C),"D":("삐삐두번",Dd)}
demo=[]
for k,(nm,f) in names.items():
    for L in (0.5,1.0):
        x=f(L); x=fit(x) if k!="D" else (x/np.sqrt((x[x!=0]**2).mean())*target).astype("float32")
        sf.write(f"{D}/삐_{k}_{nm}_{L}초.wav",x,sr); demo+= [x,np.zeros(int(0.8*sr),"float32")]
    demo.append(np.zeros(int(0.7*sr),"float32"))
sf.write("삐소리_후보_들어보기.wav",np.concatenate(demo),sr); print("peak", round(20*np.log10(max(abs(np.concatenate(demo)))),1))
