"""Synthesize the logo reveal soundtrack -> public/sound.wav (48 kHz stereo, 8 s).

No samples or downloads: every sound is generated with numpy/scipy so the
whole project stays reproducible from source. Beat times match src/timing.ts.

    python tools/make_sound.py
"""

import os
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
DUR = 8.0
FPS = 30
F = {"fall": 18, "contact": 48, "apex": 81, "land": 93, "type": 150}
TYPE_STEP = 1.25
SUBTITLE = "gdg seoul.ai"

rng = np.random.default_rng(7)
n = int(SR * DUR)
t = np.arange(n) / SR
dry = np.zeros((2, n))
wet_send = np.zeros((2, n))  # goes through the reverb


def sec(frame):
    return frame / FPS


def place(buf, start_s, sig, gain=1.0, pan=0.0):
    i = int(start_s * SR)
    sig = sig[: max(0, n - i)]
    left, right = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[0, i : i + len(sig)] += sig * gain * left
    buf[1, i : i + len(sig)] += sig * gain * right


def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lowpass(x, fc, order=2):
    return sosfilt(butter(order, fc, btype="low", fs=SR, output="sos"), x)


def highpass(x, fc, order=2):
    return sosfilt(butter(order, fc, btype="high", fs=SR, output="sos"), x)


def env_exp(length_s, tau):
    tt = np.arange(int(length_s * SR)) / SR
    return np.exp(-tt / tau)


def saw(freq, length_s, phase=0.0):
    tt = np.arange(int(length_s * SR)) / SR
    return 2 * ((tt * freq + phase) % 1.0) - 1


# 1. Low ambient drone (whole piece), swelling into the pad after the hit
drone = sum(np.sin(2 * np.pi * f * t + p) * a for f, p, a in [(55, 0, 0.5), (82.4, 1, 0.3), (110.3, 2, 0.22), (164.6, 0.5, 0.08)])
drone += 0.15 * lowpass(saw(55.2, DUR), 300)
lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.18 * t)
drone_env = np.clip(t / 1.2, 0, 1) * np.where(t < sec(F["land"]), 1.0, np.exp(-(t - sec(F["land"])) / 3.5) * 0.6 + 0.25)
drone_env *= np.clip((DUR - t) / 1.5, 0, 1)
place(dry, 0, drone * lfo * drone_env, 0.22)

# 2. Falling whoosh 0.6 -> 1.6 s: noise through a rising band, accelerating
w_len = sec(F["contact"] - F["fall"])
wn = rng.standard_normal(int(w_len * SR))
chunks = 24
whoosh = np.concatenate([
    bandpass(c, 250 + 3200 * (k / chunks) ** 2, 900 + 6500 * (k / chunks) ** 2)
    for k, c in enumerate(np.array_split(wn, chunks))
])
whoosh *= np.linspace(0, 1, len(whoosh)) ** 2.2
place(dry, sec(F["fall"]), whoosh, 0.5, pan=-0.4)
place(wet_send, sec(F["fall"]), whoosh, 0.15, pan=-0.4)

# 3. Crisp wooden-digital click on the bounce
c_len = 0.12
ct = np.arange(int(c_len * SR)) / SR
click = (np.sin(2 * np.pi * 1850 * ct) * np.exp(-ct / 0.012)
         + 0.8 * np.sin(2 * np.pi * 760 * ct) * np.exp(-ct / 0.03)
         + 0.5 * highpass(rng.standard_normal(len(ct)), 2500) * np.exp(-ct / 0.004))
place(dry, sec(F["contact"]), click, 0.55, pan=-0.25)
place(wet_send, sec(F["contact"]), click, 0.25)

# 4. Mechanical UI ping as the handles snap + short riser into the hit
p_len = 0.9
pt = np.arange(int(p_len * SR)) / SR
ping = (np.sin(2 * np.pi * 2349 * pt) + 0.5 * np.sin(2 * np.pi * 3520 * pt) + 0.25 * np.sin(2 * np.pi * 4699 * pt)) * np.exp(-pt / 0.18)
ping[: int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
place(dry, sec(F["apex"] - 1), ping, 0.18, pan=0.2)
place(wet_send, sec(F["apex"] - 1), ping, 0.25, pan=0.2)

r_len = sec(F["land"] - F["apex"]) + 0.02
rt = np.arange(int(r_len * SR)) / SR
sweep = np.sin(2 * np.pi * np.cumsum(220 + 1400 * (rt / r_len) ** 2) / SR)
riser = (0.6 * sweep + 0.6 * bandpass(rng.standard_normal(len(rt)), 1500, 9000)) * (rt / r_len) ** 2.5
place(dry, sec(F["apex"]), riser, 0.32)

# 5. The hit: low-end boom + metallic slam + warm reverberant chord
hit = sec(F["land"])
b_len = 2.5
bt = np.arange(int(b_len * SR)) / SR
boom = np.sin(2 * np.pi * np.cumsum(38 + 110 * np.exp(-bt / 0.06)) / SR) * np.exp(-bt / 0.55)
boom = np.tanh(2.2 * boom) * 0.9
place(dry, hit, boom, 0.95)

m_len = 1.6
mt = np.arange(int(m_len * SR)) / SR
metal = sum(np.sin(2 * np.pi * f * mt + rng.uniform(0, 6)) * a * np.exp(-mt / d)
            for f, a, d in [(523, 0.5, 0.5), (1131, 0.4, 0.35), (1873, 0.35, 0.25), (2671, 0.3, 0.18), (3947, 0.2, 0.1)])
metal += 0.9 * highpass(rng.standard_normal(len(mt)), 1800) * np.exp(-mt / 0.02)
place(dry, hit, metal, 0.33)
place(wet_send, hit, metal, 0.4)

ch_len = DUR - hit
cht = np.arange(int(ch_len * SR)) / SR
chord = np.zeros(len(cht))
for midi in [48, 55, 59, 62, 64, 67]:  # Cmaj9-ish voicing
    f0 = 440 * 2 ** ((midi - 69) / 12)
    for det in (-0.08, 0.08):
        chord += saw(f0 * 2 ** (det / 12), ch_len, rng.uniform())[: len(cht)]
chord = lowpass(chord, 1400) / 12
chord *= np.minimum(cht / 0.04, 1) * np.exp(-cht / 2.4)
place(dry, hit, chord, 0.38, pan=-0.1)
place(dry, hit, chord, 0.38, pan=0.1)
place(wet_send, hit, chord, 0.5)

# 6. Quick keyboard clicks for the subtitle
for i, ch in enumerate(SUBTITLE):
    k_len = 0.05
    kt = np.arange(int(k_len * SR)) / SR
    key = (bandpass(rng.standard_normal(len(kt)), 2500, 9000) * np.exp(-kt / 0.006)
           + 0.4 * np.sin(2 * np.pi * rng.uniform(3200, 4200) * kt) * np.exp(-kt / 0.01))
    gain = 0.12 if ch != " " else 0.07
    place(dry, sec(F["type"] + i * TYPE_STEP) + rng.uniform(-0.004, 0.004), key, gain * rng.uniform(0.8, 1.1), pan=rng.uniform(-0.15, 0.15))

# Reverb: stereo exponentially decaying noise impulse response
ir_len = 2.8
it = np.arange(int(ir_len * SR)) / SR
ir = [lowpass(rng.standard_normal(len(it)), 6000) * np.exp(-it / 0.75) for _ in range(2)]
wet = np.stack([fftconvolve(wet_send[c], ir[c])[:n] for c in range(2)])
wet /= np.max(np.abs(wet)) + 1e-9
mix = dry + 0.28 * wet

mix = np.tanh(1.1 * mix)
mix *= 0.89 / (np.max(np.abs(mix)) + 1e-9)  # about -1 dBFS
fade = int(0.05 * SR)
mix[:, -fade:] *= np.linspace(1, 0, fade)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "sound.wav")
os.makedirs(os.path.dirname(out), exist_ok=True)
pcm = (mix.T * 32767).astype("<i2")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", os.path.abspath(out), f"{DUR}s")
