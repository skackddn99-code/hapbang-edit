import numpy as np
def pitch(a, sr=16000):
    # YIN-lite per 40 ms frame; voiced frames with clear periodicity; median f0 (same as spk_test.py)
    fr, hop, out = 640, 320, []
    for i in range(0, len(a) - fr, hop):
        x = a[i:i + fr]
        if np.sqrt(np.mean(x ** 2)) < 0.01: continue
        x = x - x.mean(); ac = np.correlate(x, x, "full")[fr - 1:]
        lo, hi = sr // 400, sr // 70
        k = lo + np.argmax(ac[lo:hi])
        if ac[k] / (ac[0] + 1e-9) > 0.5: out.append(sr / k)
    return (float(np.median(out)), len(out)) if out else (None, 0)
