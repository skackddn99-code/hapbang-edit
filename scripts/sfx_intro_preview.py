"""인트로 종이 넘김 소리만 얹은 미리보기 (보여 주기용, 최종 아님).
영상: 인트로_시험_02(6.6초). 넘김 3번(넘김 가운데에 소리 최고점), 6kHz 위 -4dB, 약 -24 LUFS.
쓰는 법: py -3.12 -I scripts/sfx_intro_preview.py <out.mp4> <종이.wav>
"""
import sys, subprocess, os, re
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out, pw = sys.argv[1], sys.argv[2]
I = os.path.join(R, '채널디자인/시안/인트로/인트로_시험_02.mp4')
raw = subprocess.run(['ffmpeg','-v','error','-i',pw,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True,check=True).stdout
x = np.frombuffer(raw, np.float32); env = np.convolve(np.abs(x), np.ones(480)/480, 'same'); pp = env.argmax()/48000
l = subprocess.run(['ffmpeg','-v','info','-i',pw,'-af','ebur128','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace').stderr
pl = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', l)[-1])
flips = [1.35, 3.05, 4.75]
def ms(t): return max(0, int(t*1000))
fc = (f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,highshelf=f=6000:g=-4,volume={-24-pl}dB,asplit=3[p0][p1][p2];"
      + "".join(f"[p{i}]adelay={ms(f-pp)}|{ms(f-pp)}[q{i}];" for i, f in enumerate(flips))
      + "[q0][q1][q2]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.89,apad[a]")
subprocess.run(['ffmpeg','-v','error','-y','-i',I,'-i',pw,'-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','libx264','-crf','23',
 '-preset','medium','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],check=True)
print('ok', out, f'peak {pp:.2f}s, src {pl} LUFS')
