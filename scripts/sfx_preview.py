"""인트로 종이 넘김 + 장면 전환 효과음 미리보기 (보여 주기용, 최종 아님).
영상: 인트로_시험_02(6.6초) → 전환_시험_03(2.4초, 화면 말림) → v004 자막맞춤 구간1_후 앞 6초(대사).
소리: 넘김 3번(넘김 가운데에 최고점), 전환 1 = 화면 말림 가운데, 전환 2 = 대사 장면으로 바뀌는 컷(대사 밑에 작게).
쓰는 법: py -3.12 -I scripts/sfx_preview.py <out.mp4> <종이.wav> <종이최고점초> <종이LUFS> <전환.wav> <전환최고점초> <전환LUFS>
"""
import sys, subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out, pw, pp, pl, tw, tp, tl = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], float(sys.argv[6]), float(sys.argv[7])
I = os.path.join(R, '채널디자인/시안/인트로/인트로_시험_02.mp4')
T = os.path.join(R, '채널디자인/시안/전환/전환_시험_03.mp4')
D = os.path.join(R, '편집결과/v004/자막맞춤/구간1_후.mp4')
P_T, T1_T, T2_T = -24, -24, -30          # 목표 크기(LUFS): 종이, 화면 말림 전환, 대사 컷 전환(대사 약 -13 LUFS 밑)
flips = [1.35, 3.05, 4.75]               # 인트로 넘김 가운데(초)
roll_mid, cut = 6.6 + 0.2 + 0.95, 9.0
def ms(t): return max(0, int(t * 1000))
pg, tg1, tg2 = P_T - pl, T1_T - tl, T2_T - tl
fc = (
 "[0:v]scale=1280:720,fps=30,format=yuv420p,setsar=1[v0];[1:v]scale=1280:720,fps=30,format=yuv420p,setsar=1[v1];"
 "[2:v]trim=0:6,setpts=PTS-STARTPTS,scale=1280:720,fps=30,format=yuv420p,setsar=1[v2];[v0][v1][v2]concat=n=3:v=1:a=0[v];"
 "[2:a]atrim=0:6,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,adelay=9000|9000[dlg];"
 f"[3:a]aformat=sample_rates=48000:channel_layouts=stereo,highshelf=f=6000:g=-4,volume={pg}dB,asplit=3[p0][p1][p2];"
 + "".join(f"[p{i}]adelay={ms(f-pp)}|{ms(f-pp)}[q{i}];" for i, f in enumerate(flips)) +
 f"[4:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[t0][t1];"
 f"[t0]volume={tg1}dB,adelay={ms(roll_mid-tp)}|{ms(roll_mid-tp)}[r0];[t1]volume={tg2}dB,adelay={ms(cut-tp)}|{ms(cut-tp)}[r1];"
 "[q0][q1][q2][r0][r1][dlg]amix=inputs=6:normalize=0:duration=longest,alimiter=limit=0.89,atrim=0:15[a]")
subprocess.run(['ffmpeg','-v','error','-y','-i',I,'-i',T,'-i',D,'-i',pw,'-i',tw,'-filter_complex',fc,'-map','[v]','-map','[a]',
 '-c:v','libx264','-crf','23','-preset','medium','-c:a','aac','-b:a','160k','-movflags','+faststart','-t','15',out],check=True)
print('ok', out)
