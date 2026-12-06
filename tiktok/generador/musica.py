"""Música original con ritmo para los videos (beat emotivo tipo trap/pop, no suave).

estilo "menor": 88 BPM, piano menor + 808 + trap hats (emociones intensas).
estilo "mayor": 104 BPM, acordes mayores + bombo four-on-the-floor ligero (emociones positivas).
"""
import subprocess
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100


def _hp(x, f):
    b, a = butter(2, f / (SR / 2), "high"); return lfilter(b, a, x)


def _lp(x, f):
    b, a = butter(2, f / (SR / 2), "low"); return lfilter(b, a, x)


def _bp(x, lo, hi):
    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a, x)


def _env(n, decay):
    return np.exp(-np.arange(n) / SR * decay)


def kick(n=int(SR * 0.45)):
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    click = np.random.default_rng(1).normal(0, 1, n) * np.exp(-t * 300) * 0.3
    return (np.sin(ph) * np.exp(-t * 7) + _hp(click, 2000)) * 0.95


def clap(n=int(SR * 0.3), seed=2):
    r = np.random.default_rng(seed).normal(0, 1, n)
    t = np.arange(n) / SR
    e = np.exp(-t * 22) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 30) * (t > 0.012)
    return _bp(r, 900, 5000) * e * 0.55


def hat(n=int(SR * 0.06), seed=3, open_=False):
    r = np.random.default_rng(seed).normal(0, 1, n if not open_ else int(SR * 0.25))
    t = np.arange(len(r)) / SR
    return _hp(r, 7000) * np.exp(-t * (60 if not open_ else 14)) * 0.22


def piano(freq, n, vel=1.0):
    t = np.arange(n) / SR
    s = sum((0.6 ** k) * np.sin(2 * np.pi * freq * (k + 1) * t + k) for k in range(5))
    att = np.minimum(t / 0.005, 1)
    return s * att * np.exp(-t * 2.2) * 0.12 * vel


def bass808(freq, n):
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2 * t)
    s = np.tanh(s * 1.8)
    return s * np.minimum(t / 0.01, 1) * np.exp(-t * 1.6) * 0.42


def place(buf, clip, start):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(clip)); buf[i:j] += clip[: j - i]


PROG = {
    "menor": [(220.0, [220.0, 261.63, 329.63]), (174.61, [174.61, 220.0, 261.63]),
              (130.81, [261.63, 329.63, 392.0]), (196.0, [196.0, 246.94, 293.66])],
    "mayor": [(130.81, [261.63, 329.63, 392.0]), (196.0, [196.0, 246.94, 293.66]),
              (220.0, [220.0, 261.63, 329.63]), (174.61, [174.61, 220.0, 261.63])],
}


def render(style, dur, path):
    bpm = 88 if style == "menor" else 104
    beat = 60 / bpm
    n = int(SR * dur)
    drums = np.zeros(n); keys = np.zeros(n); low = np.zeros(n)
    bars = int(dur / (beat * 4)) + 2
    K, C = kick(), clap()
    for b in range(bars):
        t0 = b * beat * 4
        root, chord = PROG[style][b % 4]
        # acordes: golpe al inicio y arpegio en corcheas
        for f in chord:
            place(keys, piano(f, int(SR * beat * 4)), t0)
        arp = chord + [chord[1] * 2]
        for s in range(8):
            place(keys, piano(arp[s % 4] * 2, int(SR * beat), 0.55), t0 + s * beat / 2)
        # 808 / bajo
        place(low, bass808(root / 2, int(SR * beat * 2.5)), t0)
        place(low, bass808(root / 2, int(SR * beat * 1.5)), t0 + beat * 2.5)
        if style == "menor":
            for k in (0, 1.75, 2.5): place(drums, K, t0 + k * beat)
            for k in (1, 3): place(drums, C, t0 + k * beat)
            steps = 16 if b % 2 else 8
            for s in range(steps):
                place(drums, hat(seed=s), t0 + s * beat * 4 / steps * (1 if steps == 8 else 1))
            if b % 2:  # roll de hats al final del compás
                for s in range(6): place(drums, hat(seed=40 + s) * 0.8, t0 + 3.5 * beat + s * beat / 12)
        else:
            for k in range(4): place(drums, K * 0.85, t0 + k * beat)
            for k in (1, 3): place(drums, C, t0 + k * beat)
            for k in range(4): place(drums, hat(seed=k, open_=True) * 0.7, t0 + k * beat + beat / 2)
    keys = _lp(keys, 6000)
    # pequeño "drop": el ritmo entra fuerte desde 0.25 s con un riser corto antes
    riser = np.random.default_rng(9).normal(0, 1, int(SR * 0.25))
    riser = _bp(riser, 2000, 9000) * np.linspace(0, 0.25, len(riser))
    mix = keys * 1.0 + low * 1.0 + drums * 1.05
    mix[: int(SR * 0.25)] *= 0.25
    place(mix, riser, 0)
    # eco ligero solo en el piano
    echo = np.zeros(n); d = int(SR * beat * 0.75)
    echo[d:] = keys[:-d] * 0.25
    mix += echo
    mix = np.tanh(mix * 1.4)
    fade = int(SR * 0.8)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.89
    pcm = (mix * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-ac", "2", "-c:a", "aac", "-b:a", "192k", path], input=pcm, check=True)


if __name__ == "__main__":
    import sys
    render(sys.argv[1], 10, sys.argv[2])
