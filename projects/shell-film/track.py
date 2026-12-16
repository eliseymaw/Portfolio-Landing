"""An original eight-second stereo loop. Only oscillators and synthesized noise."""

from pathlib import Path
import math
import wave
import numpy as np

ROOT = Path(__file__).resolve().parent
SR = 48000
B = 0.5
rng = np.random.default_rng(72)
mix = np.zeros((SR * 8, 2))
tau = math.tau


def timeline(d):
    return np.arange(round(d * SR)) / SR


def osc(f, t):
    return np.sin(tau * f * t)


def noise(t, k=6):
    n = rng.normal(size=len(t) + k - 1)
    if k == 1:
        return n
    return np.convolve(n, np.ones(k) / k, "valid")


def put(start, x, pan=0):
    i = round(start * SR)
    n = min(len(x), len(mix) - i)
    if n <= 0:
        return
    y = x[:n].copy()
    tail = min(int(0.009 * SR), len(y))
    y[-tail:] *= np.linspace(1.0, 0.0, tail)
    y[: min(len(y), 54)] *= np.linspace(0, 1, min(len(y), 54))
    mix[i : i + n, 0] += y * np.sqrt(1 - pan)
    mix[i : i + n, 1] += y * np.sqrt(1 + pan)


def kick(at, amp=1):
    t = timeline(0.355)
    phase = 46.25 * t + 3.1 * (1 - np.exp(-66 * t)) + 0.55 * (1 - np.exp(-530 * t))
    x = np.sin(tau * phase) * np.exp(-11.5 * t)
    put(at, amp * (0.67 * np.tanh(1.7 * x) + 0.07 * noise(t, 3) * np.exp(-200 * t)))


def snap(at, a=1):
    t = timeline(0.163)
    clap = (noise(t, 8) - noise(t, 18)) * 0.61
    body = 0.155 * osc(225, t) * np.exp(-49 * t) + 0.06 * osc(395, t) * np.exp(-99 * t)
    env = 0.54 * np.exp(-25 * t) + sum(
        np.exp(-200 * np.abs(t - d)) for d in (0.001, 0.012, 0.021)
    )
    put(at, (body + clap * env) * a, -0.06)
    put(at + 0.018, noise(t, 12) * np.exp(-22 * t) * 0.26 * a, 0.49)


def tick(at, amp, pan, d=0.052):
    t = timeline(d)
    m = rng.normal(size=len(t))
    x = np.diff(m, prepend=0) + 0.66 * osc(7402, t) * osc(5268, t)
    put(at, x * amp * np.exp(-t * 5.4 / d), pan)


def bass(b, n, d, v=1):
    f = 440 * 2 ** ((n - 69) / 12)
    t = timeline(d * B)
    ph = t * f + 0.10 * (1 - np.exp(-45 * t))
    core = osc(1, ph) + 0.23 * osc(2, ph) + 0.17 * osc(3, ph) + 0.064 * osc(5, ph)
    env = (1 - np.exp(-145 * t)) * np.exp(-3.3 * t) * np.minimum(1, (d * B - t) * 33)
    put(b * B, np.tanh(1.32 * core) * env * v * 0.39)


def chime(b, n, pan, v=1):
    t = timeline(0.37)
    f = 440 * 2 ** ((n - 69) / 12)
    ph = t * f + 0.58 * osc(2 * f, t) * np.exp(-60 * t)
    hit = (
        0.128
        * (osc(1, ph) + 0.28 * osc(2.007, ph))
        * (1 - np.exp(-500 * t))
        * np.exp(-13 * t)
    )
    put(b * B, hit * v, pan)
    put(b * B + 0.1875, hit * v * 0.31, -pan)
    put(b * B + 0.375, hit * v * 0.115, pan)


def zipfx(at, d=0.345, up=True, a=1):
    t = timeline(d)
    f = t / d if up else 1 - t / d
    e = np.sin(np.pi * t / d) ** 0.65
    mt = (0.5 + 0.5 * osc(1, 35 * f + 5 * (f - 0.5) ** 2)) ** 3
    grain = noise(t, 3) + 0.21 * osc(1, 1970 * t + 62 * f * f)
    put(at, (0.56 * mt + 0.055) * grain * e * 0.49 * a, 0.24 if up else -0.24)
    tick(at + d - 0.014, 0.052 * a, 0.32, 0.045)


def sweep(at, d, amp):
    t = timeline(d)
    for p in [-0.58, 0.58]:
        x = noise(t, 12) * 0.66 + noise(t, 55)
        put(at, x * amp * np.sin(np.pi * (t / d) ** 1.92) ** 1.7, p)


for b in (0, 1.5, 2.75, 3, 4, 5.5, 6, 7, 8, 9.5, 10.75, 11.5, 12, 13.5, 14):
    kick(b * B, 0.62 if b in [2.75, 10.75] else 0.95)
for b in (1, 3, 5, 7, 9, 11, 13, 15):
    snap(b * B, 0.92 if b in [1, 5, 9, 13] else 0.55)
for i in range(31):
    if i in (0, 2, 4, 12, 18, 24, 28):
        continue
    tick(
        i * B / 2,
        0.048 if i % 2 else 0.025,
        0.32 * (-1) ** (i // 2),
        0.083 if i % 2 else 0.039,
    )
for b in [2.25, 4.75, 5.75, 8.75, 10.25, 10.75, 14.25, 14.75]:
    tick(b * B, 0.023, -0.34, 0.037)
for args in (
    (0.09, 30, 1.23),
    (1.59, 30, 0.6),
    (2.31, 42, 0.35, 0.64),
    (3.09, 28, 0.76),
    (4.1, 26, 0.77),
    (5.59, 33, 0.36),
    (6.1, 30, 0.73),
    (7.1, 33, 0.61),
    (8.1, 35, 0.68),
    (9.59, 30, 0.70),
    (10.32, 28, 0.40),
    (11.57, 25, 0.32),
    (12.08, 30, 1.35),
    (13.59, 37, 0.36),
    (14.09, 30, 1.34),
):
    bass(*args)
for i, (b, n) in enumerate(
    (
        (0.03, 73),
        (0.77, 78),
        (1.52, 81),
        (2.49, 76),
        (3, 73),
        (3.74, 78),
        (4.5, 69),
        (5.48, 73),
        (6.04, 78),
        (7.03, 81),
        (8.04, 85),
        (9, 83),
        (9.5, 81),
        (10.26, 76),
        (11, 73),
        (12, 73),
        (12.76, 78),
        (13.51, 81),
        (14.1, 85),
        (15, 78),
    )
):
    chime(b, n, 0.31 * (-1) ** i, 0.8)
zipfx(0.051, 0.33, True, 0.89)
zipfx(1.07, 0.39, False, 0.69)
sweep(1.05, 0.48, 0.21)
sweep(1.9, 0.65, 0.31)
sweep(2.66, 0.35, 0.23)
for i in range(3):
    zipfx(3 + i * 0.5, 0.205, i != 1, 0.77)
for b in [4.5, 4.75, 5.0, 5.25]:
    tick(b, 0.067, -0.2, 0.115)
sweep(5.41, 0.63, 0.36)
zipfx(7.59, 0.37, True, 0.49)
mix = np.tanh(mix * 1.14)
mix *= 0.875 / np.max(np.abs(mix))
mix[-1450:] *= np.linspace(1.0, 0.0, 1450)[:, None]
print(
    "peak / RMS dBFS",
    20 * np.log10(abs(mix).max()),
    20 * np.log10(np.mean(mix**2) ** 0.5),
)
with wave.open(str(ROOT / "Switch.wav"), "wb") as fs:
    fs.setnchannels(2)
    fs.setframerate(SR)
    fs.setsampwidth(2)
    fs.writeframes((mix * 32767).astype("<i2").tobytes())
