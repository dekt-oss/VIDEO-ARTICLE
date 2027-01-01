"""위스키 편 전용 효과음을 직접 합성한다(0원·라이선스 걱정 없음). 다시: python tools/sfx_synth.py
막걸리 샘플의 Pixabay 효과음 8개(pop·click·whoosh…)만으로는 단조롭다는 운영자 지적(2026-12-05)으로 추가.
소리마다 실제 사물의 소리 구조를 흉내 낸다: 유리 = 높은 배음 여러 개가 각자 다른 속도로 사라짐, 나무 = 낮은 감쇠음 + 짧은 잡음 등."""
import subprocess
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / 'assets' / 'sfx' / 'whisky'
rng = np.random.default_rng(7)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(sec, attack=0.003, decay=0.3):
    x = t(sec)
    return np.minimum(1, x / max(attack, 1e-4)) * np.exp(-x / decay)


def partials(sec, freqs, amps, decays, detune=0.0):
    x = t(sec); y = np.zeros_like(x)
    for f, a, d in zip(freqs, amps, decays):
        y += a * np.sin(2 * np.pi * f * (1 + detune * rng.standard_normal()) * x) * np.exp(-x / d)
    return y


def band(noise, lo, hi):
    """주파수 영역에서 lo~hi Hz 만 남긴다(가장자리는 부드럽게)."""
    n = len(noise); F = np.fft.rfft(noise); f = np.fft.rfftfreq(n, 1 / SR)
    g = np.clip((f - lo * 0.8) / (lo * 0.2 + 1), 0, 1) * np.clip((hi * 1.2 - f) / (hi * 0.2 + 1), 0, 1)
    return np.fft.irfft(F * g, n)


def noise(sec):
    return rng.standard_normal(int(SR * sec))


def norm(y, peak=0.8):
    return y / (np.max(np.abs(y)) + 1e-9) * peak


def pad(y, sec):
    out = np.zeros(int(SR * sec)); out[:len(y)] = y[:len(out)]; return out


def mix(*parts):
    n = max(int(off * SR) + len(p) for off, p in parts)
    out = np.zeros(n)
    for off, p in parts:
        i = int(off * SR); out[i:i + len(p)] += p[:max(0, n - i)]
    return out


def save(name, y, peak=0.8):
    OUT.mkdir(parents=True, exist_ok=True)
    y = norm(y, peak)
    y = y * np.minimum(1, np.linspace(1, 0, len(y)) * 40)          # 끝 4ms 안쪽 페이드(딸깍 방지)
    pcm = (y * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '128k', str(OUT / f'{name}.mp3')],
                   input=pcm, check=True)
    print(name, round(len(y) / SR, 2))


# 유리잔 '팅' — 위스키 잔이 부딪히는 소리
clink = partials(1.4, [2310, 3480, 5150, 6920, 8800], [1, .7, .45, .25, .12], [.55, .38, .22, .14, .08]) \
    + pad(band(noise(.01), 3000, 12000) * env(.01, .0005, .003), 1.4) * 0.6
save('clink', mix((0, clink), (0.11, clink * 0.55)))

# 잔을 바에 내려놓는 '톡' — 두꺼운 바닥 + 나무 바
thunk = partials(.5, [180, 420, 1900, 2900], [1, .5, .35, .2], [.09, .05, .12, .08]) + pad(band(noise(.02), 800, 5000) * env(.02, .001, .006), .5) * .5
save('glass_set', thunk)

# 도장 '쾅' — 낮은 울림 + 종이 탁
stamp = partials(.45, [62, 95], [1, .6], [.12, .08]) + pad(band(noise(.06), 900, 4000) * env(.06, .001, .015), .45) * .9
save('stamp', stamp)

# 오크통 노크 '통통'
knock1 = partials(.4, [128, 260, 395], [1, .55, .25], [.12, .07, .05]) + pad(band(noise(.02), 400, 3000) * env(.02, .0008, .004), .4) * .6
save('barrel_knock', mix((0, knock1), (0.17, knock1 * .8)))

# 무거운 것 '쿵' (묵직)
save('heavy', partials(.7, [48, 72, 140], [1, .7, .3], [.22, .15, .06]) + pad(band(noise(.05), 200, 1500) * env(.05, .001, .02), .7) * .7)

# 시계 째깍 (5번)
tick = partials(.06, [3200, 5100], [1, .5], [.01, .006]) + pad(band(noise(.01), 2000, 8000) * env(.01, .0005, .002), .06) * .5
save('ticks', mix(*[(k * 0.55, tick * (1 if k % 2 == 0 else .7)) for k in range(5)]), 0.6)

# 증발 '스르르' — 공기 같은 높은 잡음이 부풀었다 사라짐
x = t(1.6); swell = np.sin(np.pi * x / 1.6) ** 2
save('vapor', band(noise(1.6), 2500, 9000) * swell, 0.5)

# 천사 '띠링~' — 올라가는 종소리 아르페지오
notes = [1046.5, 1318.5, 1568.0, 2093.0, 2637.0]
bell = lambda f: partials(1.6, [f, f * 2.01, f * 3.02], [1, .35, .12], [.7, .35, .18])
save('angel', mix(*[(k * 0.09, bell(f) * (0.9 - k * 0.08)) for k, f in enumerate(notes)]), 0.6)

# 동전 '칭' — 값 이야기
coin = partials(.9, [3950, 5270, 6620, 8040], [1, .8, .5, .3], [.35, .25, .15, .1])
save('coin', mix((0, coin), (0.07, coin * .6)), 0.6)

# 파도 — 낮게 깔리는 바다(약 3초)
x = t(3.2); wave_env = 0.35 + 0.65 * np.sin(np.pi * x / 3.2) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * x / 1.6))
save('waves', band(noise(3.2), 80, 900) * wave_env + band(noise(3.2), 1500, 6000) * wave_env * 0.15, 0.5)

# 장작 타닥 — 피트 연기
cr = np.zeros(int(SR * 2.2))
for _ in range(38):
    i = rng.integers(0, len(cr) - 2000); a = rng.uniform(.3, 1)
    cr[i:i + 600] += band(noise(600 / SR), 1500, 9000) * env(600 / SR, .0003, .002) * a
save('crackle', cr + band(noise(2.2), 100, 500) * 0.08, 0.55)

# 술 따르는 소리 '쪼르륵' — 물줄기 잡음 + 꿀렁이는 거품음
x = t(1.5); stream = band(noise(1.5), 300, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * x) ** 2) * np.minimum(1, x / .05) * np.minimum(1, (1.5 - x) / .2)
glugs = np.zeros_like(x)
for k in range(9):
    s = int((0.08 + k * 0.15 + rng.uniform(0, .05)) * SR); n = int(.07 * SR); f0 = rng.uniform(380, 700)
    glugs[s:s + n] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f0 * 1.6, n)) / SR) * env(n / SR, .002, .025)
save('pour', stream * .6 + glugs * .5, 0.6)

# 코르크 '뽁'
pop = partials(.25, [520, 900], [1, .4], [.04, .02]) + pad(band(noise(.015), 1500, 9000) * env(.015, .0004, .003), .25) * 1.2
save('cork', pop)

# 두근두근 — 하트
beat = partials(.25, [52, 78], [1, .5], [.07, .05])
save('heartbeat', mix((0, beat), (0.22, beat * .8), (0.75, beat), (0.97, beat * .8)), 0.7)

# 반짝 — 왕관
save('shine', mix(*[(k * 0.06, partials(.8, [f, f * 2.4], [1, .3], [.25, .12])) for k, f in enumerate([2637, 3136, 3951, 5274])]), 0.5)

# 버튼 '톡' — 팔로우
save('tap', partials(.12, [1400, 2800], [1, .3], [.025, .012]) + pad(band(noise(.006), 3000, 9000) * env(.006, .0003, .0015), .12) * .5, 0.6)

# 쉭 — 장면 넘김(공기 + 아래로 쓸리는 음정)
x = t(.55); sweep = band(noise(.55), 600, 7000) * np.sin(np.pi * x / .55) ** 1.5
save('swish', sweep, 0.55)
