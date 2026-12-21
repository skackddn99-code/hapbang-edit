"""v004 opening/outro scenes with music (user 2026-12-17: "오프닝 1번 쓰고 아웃트로 파자마 써줘").
Opening = 인트로_시험_02 (6.6 s) + ACE Music outro_1 at -23 LUFS (0.8 s fade out) + intro paper sound 1 on the 3 flips (-22 LUFS).
Outro   = 아웃트로_시험_01 (12 s, scaled to 1080p) + Pajama Party (Jeremy Korpas, YouTube Audio Library, no attribution) at -18 LUFS, 1.5 s fade.
Same mix as the chosen previews 오프닝_ACE1.mp4 / 아웃트로_Pajama.mp4. Writes <편집>/motion/오프닝_ACE1_1080.mp4 and 아웃트로_Pajama_1080.mp4.
usage: py -3.12 -X utf8 music_scenes_v004.py <편집 dir> <repo dir>"""
import subprocess, re, sys
import numpy as np
E, R = sys.argv[1], sys.argv[2]
INTRO = R + '/채널디자인/시안/인트로/인트로_시험_02.mp4'; OUTRO = R + '/채널디자인/시안/아웃트로/아웃트로_시험_01.mp4'
PAPER = E + '/sfx/intro_paper_1530.wav'
OPEN_SONG = 'D:/아웃트로/ace_music/outro_1.flac'; OUT_SONG = 'D:/아웃트로/Pajama Party - Jeremy Korpas.mp3'

def lufs(p, t):
    e = subprocess.run(['ffmpeg', '-v', 'info', '-t', str(t), '-i', p, '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', PAPER, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32); pp = np.convolve(np.abs(x), np.ones(480) / 480, 'same').argmax() / 48000
pl = lufs(PAPER, 10); flips = [1.35, 3.05, 4.75]; ms = lambda t: max(0, int(t * 1000))
enc = ['-r', '30', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart']

ml = lufs(OPEN_SONG, 6.6)
fc = (f"[0:v]scale=1920:1080,setsar=1[v];[1:a]atrim=0:6.6,aformat=sample_rates=48000:channel_layouts=stereo,volume={-23 - ml}dB,afade=t=in:d=0.15,afade=t=out:st=5.8:d=0.8[m];"
      f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,highshelf=f=6000:g=-4,volume={-22 - pl}dB,asplit=3[p0][p1][p2];"
      + "".join(f"[p{i}]adelay={ms(f - pp)}|{ms(f - pp)}[q{i}];" for i, f in enumerate(flips))
      + "[m][q0][q1][q2]amix=inputs=4:normalize=0:duration=first,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', INTRO, '-i', OPEN_SONG, '-i', PAPER, '-filter_complex', fc,
                '-map', '[v]', '-map', '[a]', '-t', '6.6'] + enc + [E + '/motion/오프닝_ACE1_1080.mp4'], check=True)
ml = lufs(OUT_SONG, 12)
fc = (f"[0:v]scale=1920:1080:flags=lanczos,setsar=1[v];[1:a]atrim=0:12,aformat=sample_rates=48000:channel_layouts=stereo,volume={-18 - ml}dB,"
      f"afade=t=out:st=10.5:d=1.5,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUTRO, '-i', OUT_SONG, '-filter_complex', fc,
                '-map', '[v]', '-map', '[a]', '-t', '12'] + enc + [E + '/motion/아웃트로_Pajama_1080.mp4'], check=True)
print('ok', E + '/motion/오프닝_ACE1_1080.mp4', E + '/motion/아웃트로_Pajama_1080.mp4')
