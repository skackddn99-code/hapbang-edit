"""Tiny copyright-free lo-fi loop (cozy, 84 BPM). usage: py -3.12 -I bgm_gen.py <out.wav>"""
import sys
import numpy as np
import soundfile as sf

SR, BPM = 44100, 84
beat = 60 / BPM; bar = 4 * beat
rng = np.random.default_rng(7)
def note(m): return 440 * 2 ** ((m - 69) / 12)
CH = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]     # Fmaj7 Em7 Dm7 Cmaj7
BASS = [41, 40, 38, 36]
MEL = [[72, None, 69, 67, None, 69, None, None], [67, None, 64, None, 62, 64, None, None],
       [65, None, 64, 62, None, 60, None, 62], [64, None, None, None, 60, None, None, None]]
BARS = 16
N = int(BARS * bar * SR); out = np.zeros((N, 2))

def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig)); s = sig[:j - i] * g
    out[i:j, 0] += s * (1 - pan) / 2 * 2 ** .5; out[i:j, 1] += s * (1 + pan) / 2 * 2 ** .5

def keys(f, d):
    t = np.arange(int(d * SR)) / SR
    env = np.exp(-t * 1.6) * np.minimum(1, t / 0.01)
    trem = 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 4) + 0.1 * np.sin(6 * np.pi * f * t)) * env * trem

def pluck(f, d):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t + .3)) * np.exp(-t * 5) * np.minimum(1, t / 0.005)

def kick():
    t = np.arange(int(.35 * SR)) / SR
    return np.sin(2 * np.pi * (45 + 70 * np.exp(-t * 30)) * t) * np.exp(-t * 9)

def hat(o=False):
    t = np.arange(int((.25 if o else .06) * SR)) / SR
    n = rng.standard_normal(len(t)); n = np.diff(n, prepend=0)
    return n * np.exp(-t * (14 if o else 60))

def snare():
    t = np.arange(int(.25 * SR)) / SR
    return (rng.standard_normal(len(t)) * .6 + np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 18)

for b in range(BARS):
    t0 = b * bar; c = b % 4
    for k, m in enumerate(CH[c]):
        add(keys(note(m), bar * 1.05), t0 + k * 0.012, pan=(k - 1.5) * 0.25, g=0.16)
    tb = np.arange(int(bar * SR)) / SR
    bass = np.sin(2 * np.pi * note(BASS[c]) * tb) * np.minimum(1, tb / .02) * np.exp(-tb * .6)
    add(bass, t0, g=0.30)
    if b >= 2:
        for s in range(8):
            m = MEL[c][s]
            if m and not (b % 8 >= 6 and s > 4): add(pluck(note(m), beat), t0 + s * beat / 2 + 0.01 * rng.random(), pan=0.3, g=0.12)
    if b >= 1:
        for q in range(4):
            sw = 0.06 * beat
            add(hat(q == 3 and b % 2), t0 + q * beat, pan=-.3, g=0.05); add(hat(), t0 + q * beat + beat / 2 + sw, pan=-.3, g=0.035)
        add(kick(), t0, g=.5); add(kick(), t0 + 2.5 * beat, g=.35)
        add(snare(), t0 + beat, g=.12); add(snare(), t0 + 3 * beat, g=.12)
# lowpass-ish warmth + vinyl crackle
from scipy.signal import butter, sosfilt
sos = butter(2, 5200, "low", fs=SR, output="sos"); out = sosfilt(sos, out, axis=0)
cr = (rng.random(N) > .9993) * rng.standard_normal(N) * .08
out += np.c_[cr, cr]
# seamless loop: crossfade tail into head
F = int(.5 * SR); out[:F] = out[:F] * np.linspace(0, 1, F)[:, None] + out[-F:] * np.linspace(1, 0, F)[:, None]; out = out[:-F]
out /= np.abs(out).max() * 1.12
sf.write(sys.argv[1], out.astype(np.float32), SR)
print("len", round(len(out) / SR, 1))
