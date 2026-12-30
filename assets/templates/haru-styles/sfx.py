"""엘리베이터 효과음 합성(외부 음원 없음)."""
import subprocess
import sys
from pathlib import Path
import numpy as np

SR = 44100
R = np.random.default_rng(7)


def T(d):
    return np.arange(int(SR * d)) / SR


def band(x, lo, hi):
    f = np.fft.rfft(x)
    q = np.fft.rfftfreq(len(x), 1 / SR)
    f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 6) / (1 + (q / hi) ** 6)
    return np.fft.irfft(f, len(x))


def ring(t, fs, dec):
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * dec * (1 + i * .35)) / (1 + i * .5) for i, f in enumerate(fs))


def fall(d):
    t = T(d); n = R.normal(size=len(t)); k = t / d
    w = band(n, 150, 700) * (1 - k) + band(n, 500, 2600) * k
    return w * (.25 + .75 * k ** 1.5) * 1.6 + .25 * np.sin(2 * np.pi * np.cumsum(60 + 90 * k) / SR) * k


def brake():
    t = T(.75); k = np.exp(-t * 3.2) * np.minimum(1, t / .02)
    f = 2300 - 900 * t / .75 + 40 * np.sin(2 * np.pi * 31 * t)
    p = 2 * np.pi * np.cumsum(f) / SR
    return k * (.45 * np.sin(p) + .3 * np.sin(1.51 * p) + .7 * band(R.normal(size=len(t)), 1500, 6000))


def crash():
    t = T(1.3)
    return 1.4 * np.sin(2 * np.pi * (48 * t + 26 * (1 - np.exp(-t * 14)) / 14 * 4)) * np.exp(-t * 5) + .45 * ring(t, [173, 311, 467, 739, 1130], 5) + band(R.normal(size=len(t)), 60, 900) * np.exp(-t * 16) * 1.5


def locked():
    t = T(.5); x = .8 * ring(t, [210, 395, 640, 980], 13)
    y = np.zeros_like(x); s = int(.13 * SR); y[s:] = x[:-s] * .8
    return x + y


def coins(d):
    t = T(d); x = np.zeros(len(t) + SR)
    for s in np.sort(R.uniform(0, d - .15, int(d * 17))):
        u = T(.4); b = R.uniform(2600, 4700); i = int(s * SR)
        x[i:i + len(u)] += R.uniform(.25, .8) * ring(u, [b, b * 1.52, b * 2.31], 16)
    return x[:len(t) + SR // 3]


def door():
    t = T(.42); k = np.sin(np.pi * np.minimum(1, t / .42)) ** .6
    x = band(R.normal(size=len(t)), 200, 1400) * k * .9 + .2 * np.sin(2 * np.pi * 95 * t) * k
    u = T(.3); return np.r_[x, .9 * np.sin(2 * np.pi * 70 * u) * np.exp(-u * 22) + .3 * ring(u, [320, 510], 22)]


def ding():
    t = T(1.1); return ring(t, [1046, 2093, 3140], 4) * .8


def hum(d):
    t = T(d); return (.5 * np.sin(2 * np.pi * 55 * t) + .25 * np.sin(2 * np.pi * 110 * t) + .3 * band(R.normal(size=len(t)), 60, 300)) * np.minimum(1, np.minimum(t, d - t) / .3)


def boing():
    t = T(.7); f = 150 + 90 * np.exp(-t * 6) * np.sin(2 * np.pi * 11 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) + .25 * ring(t, [620, 910], 9)


def click():
    t = T(.35); x = band(R.normal(size=len(t)), 1200, 7000) * np.exp(-t * 70) + .7 * ring(t, [880, 1420], 28)
    y = np.zeros_like(x); s = int(.09 * SR); y[s:] = x[:-s]
    return .6 * x + y


def make(out, fall_d, coin_d, total):
    for n, x in dict(e_fall=fall(fall_d), e_brake=brake(), e_crash=crash(), e_locked=locked(), e_coins=coins(coin_d), e_door=door(), e_ding=ding(), e_hum=hum(total), e_boing=boing(), e_click=click()).items():
        x = (x / np.abs(x).max() * .89 * 32767).astype("<i2")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "128k", str(Path(out) / f"{n}.mp3")], input=x.tobytes(), check=True)
