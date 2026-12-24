"""사케 편 전용 효과음 합성(0원). 다시: python tools/sfx_sake.py
위스키 편 tools/sfx_synth.py 의 도우미를 그대로 쓰고 출력 폴더만 assets/sfx/sake 로 바꾼다."""
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
src = (here.parents[1] / 'whisky-anatomy-age-v31' / 'tools' / 'sfx_synth.py').read_text(encoding='utf-8')
ns = {'__file__': str(here / 'sfx_sake.py')}
exec(src[:src.index("# 유리잔 '팅'")], ns)                       # 도우미 함수까지만(위스키 효과음은 다시 만들지 않는다)
ns['OUT'] = here.parent / 'assets' / 'sfx' / 'sake'
SR, t, noise, band, env, partials, mix, save = (ns[k] for k in ('SR', 't', 'noise', 'band', 'env', 'partials', 'mix', 'save'))
rng = np.random.default_rng(11)


def square(f, sec):
    x = t(sec); return np.sign(np.sin(2 * np.pi * f * x))


# 땡! — 퀴즈쇼 오답 부저: 낮은 사각파 두 개(살짝 어긋남) + 짧은 울림
bz = (square(150, 0.55) + square(157, 0.55)) * env(0.55, 0.005, 0.35)
save('buzzer', band(bz, 80, 2500), 0.7)
# 탄산 — 높은 대역 잡음 + 무작위 톡톡
x = noise(1.6); fz = band(x, 3000, 9000) * np.exp(-t(1.6) / 0.9) * 0.4
for k in range(60):
    i = int(rng.uniform(0, 1.5) * SR); fz[i:i + 200] += band(noise(200 / SR), 4000, 10000) * rng.uniform(0.3, 1)
save('fizz', fz, 0.55)
# 김 — 중간 대역 잡음이 부풀었다 가라앉음
s = 1.3; st = band(noise(s), 900, 4500) * np.sin(np.pi * t(s) / s) ** 1.5
save('steam', st, 0.5)
# 딩 — 맑은 종소리(정답·왕관)
save('ding', partials(1.2, [1320, 2640, 3960, 5280], [1, 0.5, 0.25, 0.12], [0.6, 0.35, 0.2, 0.12]), 0.6)
# 얼음 — 높은 짧은 배음 세 번
ice = mix(*[(k * 0.09, partials(0.25, [2400 + 300 * k, 3900 + 200 * k], [1, 0.6], [0.05, 0.03])) for k in range(3)])
save('ice', ice, 0.6)
print('ok')
