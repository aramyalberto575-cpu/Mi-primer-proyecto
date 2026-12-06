"""Música original estilo épico/cinemático (referencia: cuentas de frases estoicas).

Estructura (10 s):
  0.0–5.5 s  cuerdas frotadas (ensemble + chelo) con melodía dramática y bajo sostenido
  5.5–5.75 s riser corto y silencio de tensión
  5.75 s     BOOM: impacto grave (sub 808 en barrido) + golpe de ruido + cola con reverb
  5.75–10 s  sub sostenido y cuerdas graves que crecen hasta el final
estilo "menor": Re menor (emociones intensas). estilo "mayor": Re mayor (emociones positivas).
"""
import subprocess
import numpy as np
from scipy.signal import butter, lfilter, fftconvolve

SR = 44100


def _lp(x, f, o=2):
    b, a = butter(o, f / (SR / 2), "low"); return lfilter(b, a, x)


def _hp(x, f, o=2):
    b, a = butter(o, f / (SR / 2), "high"); return lfilter(b, a, x)


def hz(note):
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    n, o = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (o - 4)) / 12)


def bowed(freq, dur, amp=1.0, attack=0.18, release=0.35, bright=2600, seed=0):
    """Cuerda frotada: 3 voces sierra desafinadas, vibrato, ataque lento."""
    n = int(SR * (dur + release)); t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for det in (-0.004, 0.0, 0.0045):
        vib = 1 + 0.0035 * np.sin(2 * np.pi * (5.2 + rng.uniform(-0.3, 0.3)) * t + rng.uniform(0, 6)) * np.minimum(t / 0.4, 1)
        ph = 2 * np.pi * np.cumsum(freq * (1 + det) * vib) / SR
        out += sum(np.sin(k * ph) / k for k in range(1, 16))
    env = np.minimum(t / attack, 1) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3)))
    bow = 1 + 0.08 * rng.normal(0, 1, n)  # textura del arco
    return _lp(out * env * bow, bright) * amp * 0.08


def sub(freq, dur, amp=1.0):
    n = int(SR * dur); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)
    return np.tanh(s * 1.5) * np.minimum(t / 0.05, 1) * amp


def boom(dur=3.2, base=36.7):
    n = int(SR * dur); t = np.arange(n) / SR
    f = base + 95 * np.exp(-t * 9)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.1)
    body = np.tanh(body * 3.0) * 0.9
    noise = np.random.default_rng(7).normal(0, 1, n)
    hit = _lp(noise, 5000) * np.exp(-t * 14) * 0.55 + _lp(noise, 900) * np.exp(-t * 4) * 0.35
    return body + hit


def riser(dur=0.32):
    n = int(SR * dur); t = np.arange(n) / SR
    r = _hp(np.random.default_rng(11).normal(0, 1, n), 1500) * (t / dur) ** 2 * 0.25
    return r


def reverb(x, secs=2.2, mix=0.3, seed=5):
    n = int(SR * secs); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-t * 3.2)
    ir = _lp(ir, 6000); ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(x, ir)[: len(x)]
    return x * (1 - mix) + wet * mix * 2.2


def place(buf, clip, start):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(clip)); buf[i:j] += clip[: j - i]


# (inicio, duración, nota melodía, bajo, acorde interior)
SCORE = {
    "menor": [
        (0.00, 0.75, "A4", "D3", ["F3", "A3"]), (0.75, 0.75, "F4", "D3", ["F3", "A3"]),
        (1.50, 0.75, "G4", "A#2", ["D3", "F3"]), (2.25, 0.75, "F4", "A#2", ["D3", "F3"]),
        (3.00, 0.75, "A#4", "G2", ["D3", "G3"]), (3.75, 0.75, "A4", "G2", ["D3", "G3"]),
        (4.50, 0.60, "E4", "A2", ["C#3", "E3"]), (5.10, 0.42, "C#5", "A2", ["C#3", "E3"]),
    ],
    "mayor": [
        (0.00, 0.75, "A4", "D3", ["F#3", "A3"]), (0.75, 0.75, "F#4", "D3", ["F#3", "A3"]),
        (1.50, 0.75, "G4", "B2", ["D3", "F#3"]), (2.25, 0.75, "F#4", "B2", ["D3", "F#3"]),
        (3.00, 0.75, "B4", "G2", ["D3", "G3"]), (3.75, 0.75, "A4", "G2", ["D3", "G3"]),
        (4.50, 0.60, "E4", "A2", ["C#3", "E3"]), (5.10, 0.42, "C#5", "A2", ["C#3", "E3"]),
    ],
}
AFTER = {"menor": ["D2", "A2", "D3", "F3"], "mayor": ["D2", "A2", "D3", "F#3"]}
BOOM_T = 5.75


def render(style, dur, path):
    n = int(SR * dur)
    strings = np.zeros(n); low = np.zeros(n); fx = np.zeros(n)
    for i, (st, d, mel, bass, inner) in enumerate(SCORE[style]):
        place(strings, bowed(hz(mel), d, 1.0, attack=0.12, release=0.25, bright=3200, seed=i), st)
        place(strings, bowed(hz(mel) / 2, d, 0.45, attack=0.15, release=0.25, bright=2200, seed=20 + i), st)
        for k, nt in enumerate(inner):
            place(strings, bowed(hz(nt), d, 0.55, attack=0.2, release=0.3, bright=2000, seed=40 + i * 3 + k), st)
        place(low, bowed(hz(bass), d, 0.9, attack=0.2, release=0.3, bright=900, seed=80 + i), st)
    # corte a silencio antes del boom
    cut = int(SR * (BOOM_T - 0.22)); ramp = int(SR * 0.05)
    for buf in (strings, low):
        buf[cut:cut + ramp] *= np.linspace(1, 0, ramp); buf[cut + ramp:int(SR * BOOM_T)] = 0
    place(fx, riser(), BOOM_T - 0.58)
    place(fx, boom(dur - BOOM_T + 0.1), BOOM_T)
    # después del boom: sub sostenido + cuerdas graves que crecen
    rest = dur - BOOM_T - 0.15
    place(low, sub(hz("D1") * 1.0, rest, 0.32), BOOM_T + 0.15)
    for k, nt in enumerate(AFTER[style]):
        place(strings, bowed(hz(nt), rest - 0.3, 0.6 if k else 0.9, attack=1.4, release=0.3,
                             bright=1800, seed=120 + k), BOOM_T + 0.35)
    pre = reverb(_hp(strings, 70), 2.4, 0.38) + reverb(_hp(low, 45), 1.5, 0.2) * 0.9
    # silencio limpio de tensión justo antes del boom (como en la referencia)
    g0, g1 = int(SR * (BOOM_T - 0.24)), int(SR * BOOM_T)
    gate = np.ones(n); gate[g0:g0 + int(SR * 0.04)] = np.linspace(1, 0, int(SR * 0.04)); gate[g0 + int(SR * 0.04):g1] = 0
    post = np.zeros(n); post[g1:] = 1
    pre = pre * gate + pre * post
    mix = pre + reverb(fx, 2.8, 0.25) * 1.15 * np.where(np.arange(n) < g0, 1, 0) + reverb(fx, 2.8, 0.25) * 1.15 * post
    mix = np.tanh(mix * 1.6)
    fade = int(SR * 0.9); mix[-fade:] *= np.linspace(1, 0, fade) ** 1.5
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.92
    pcm = (mix * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-af", "loudnorm=I=-13:TP=-1:LRA=9", "-ar", str(SR), "-ac", "2", "-c:a", "aac", "-b:a", "192k", path],
                   input=pcm, check=True)


if __name__ == "__main__":
    import sys
    render(sys.argv[1], 10, sys.argv[2])
