import numpy as np, wave, sys
w=wave.open(sys.argv[1]); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float); off=float(sys.argv[2])
h=1600
for i in range(0,len(a)-h,h):
    v=20*np.log10(np.sqrt(np.mean(a[i:i+h]**2))+1e-9); print(f"{off+i/16000:7.1f} {v:5.1f} {'#'*max(0,int((v-40)/2))}")
