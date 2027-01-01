"""Called by render.py beats: finds the speed of a song and its first beat (runs inside Blender, which brings numpy)."""
import subprocess, sys
import numpy as np

path, start, length = sys.argv[-3], float(sys.argv[-2]), float(sys.argv[-1])
SR, HOP = 22050, 256
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(length), '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
y = np.frombuffer(raw, '<f4')
n = (len(y) - 1024) // HOP
if n < 300:
    print('BEATS the piece is too short or could not be read')
    sys.exit()
spec = np.log1p(40 * np.abs(np.fft.rfft(np.stack([y[i * HOP:i * HOP + 1024] for i in range(n)]) * np.hanning(1024), axis=1)))
on = np.maximum(0, np.diff(spec, axis=0)).sum(1)
on = np.maximum(0, on - np.convolve(on, np.ones(40) / 40, 'same'))
rate = SR / HOP
t = np.arange(len(on))


def score(bpm):
    """how well a steady pulse fits, and where it starts"""
    step = rate * 60 / bpm
    ph = np.exp(-2j * np.pi * t / step)
    s = (on * ph).sum()
    return abs(s), (-np.angle(s) / (2 * np.pi)) % 1 * step / rate


bpms = np.arange(70, 180, .05)
val = np.array([score(b)[0] * np.exp(-.5 * (np.log2(b / 115) / .6) ** 2) for b in bpms])
order = []
for i in np.argsort(-val):
    if all(abs(bpms[i] - bpms[j]) > 3 for j in order):
        order.append(i)
    if len(order) == 3:
        break
for k, i in enumerate(order):
    b = bpms[i]
    print(f'BEATS {"best guess" if k == 0 else "other     "}: tempo({b:.2f}, first_beat={score(b)[1] + 512 / SR:.3f})   strength {val[i] / val[order[0]]:.2f}')
print('BEATS times count from --start. If the dance feels twice as fast or slow as the song, halve or double the number.')
