"""음성 파일 → 1/30초마다 입 벌림·너비. 크기는 실제 소리(RMS), 모양은 그 순간 글자의 모음."""
import re
import subprocess
import numpy as np

FPS, SR = 30, 24000
V = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
OPEN = dict(zip(V, [1, .8, 1, .8, .85, .7, .85, .7, .6, .9, .8, .6, .6, .42, .7, .6, .45, .42, .35, .38, .42]))
WIDE = dict(zip(V, [.9, 1, .9, 1, .75, 1, .75, 1, .4, .7, .85, .55, .4, .32, .6, .7, .5, .32, 1, 1.05, 1.15]))
LIPS = {6, 7, 8, 17}          # 첫소리 ㅁㅂㅃㅍ — 입술이 붙는다
LIPS_END = {16, 17, 18, 26}   # 받침 ㅁㅂㅄㅍ


def env(path):
    pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                                       capture_output=True, check=True).stdout, np.int16).astype(float)
    hop = SR // FPS
    n = len(pcm) // hop + 1
    pcm = np.pad(pcm, (0, n * hop - len(pcm) + hop))
    r = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    return r / (np.percentile(r, 92) + 1e-9)


def align(text, e):
    """글자마다 (글자, 시작 프레임, 끝 프레임). 문장부호는 소리가 빈 구간에 맞춘다."""
    phr = [p for p in (re.findall(r"[가-힣]", re.sub("AI", "에이아이", s)) for s in re.split(r"[,.?!]", text)) if p]
    loud = e > 0.09
    gaps, i = [], 0
    while i < len(e):
        if not loud[i]:
            j = i
            while j < len(e) and not loud[j]:
                j += 1
            if i > 0 and j < len(e):
                gaps.append((j - i, i, j))
            i = j
        else:
            i += 1
    cum = np.cumsum([len(p) for p in phr])[:-1] / sum(map(len, phr)) * len(e)
    cuts = []
    for c in cum:   # 글자 비율로 어림한 자리에서 가까우면서 긴 빈 구간
        near = [g for g in gaps if abs((g[1] + g[2]) / 2 - c) < 0.16 * len(e) and g not in cuts]
        cuts.append(max(near, key=lambda g: g[0] - 0.12 * abs((g[1] + g[2]) / 2 - c)) if near else (0, int(c), int(c)))
    cuts.sort(key=lambda g: g[1])
    st = [int(np.argmax(loud))] + [g[2] for g in cuts]
    en = [g[1] for g in cuts] + [len(e) - int(np.argmax(loud[::-1]))]
    out = []
    for p, a, b in zip(phr, st, en):
        idx = [k for k in range(a, max(b, a + 1)) if loud[k]] or [a]
        for k, ch in enumerate(p):
            out.append((ch, idx[min(len(idx) - 1, k * len(idx) // len(p))], idx[min(len(idx) - 1, (k + 1) * len(idx) // len(p))]))
    return out


def track(text, path):
    e = env(path)
    syl = align(text, e)
    op, wd = np.zeros(len(e)), np.full(len(e), .8)
    for ch, a, b in syl:
        c = ord(ch) - 0xAC00
        on, vo, fi = c // 588, V[c % 588 // 28], c % 28
        for k in range(a, max(b, a + 1)):
            op[k] = OPEN[vo] * min(1.0, .35 + .75 * e[k]) if e[k] > .09 else 0
            wd[k] = WIDE[vo]
        if on in LIPS:
            op[a] = 0.02
        if fi in LIPS_END and b - 1 > a:
            op[b - 1] = 0.05
    return [[round(float(o), 2), round(float(w), 2)] for o, w in zip(op, wd)], syl


if __name__ == "__main__":
    e = np.r_[np.ones(30), np.zeros(9), np.ones(30)]
    s = align("가나다, 라마바", e)
    assert s[2][2] <= 30 and s[3][1] >= 39, s   # 쉼표 앞뒤 글자가 빈 구간을 넘지 않는다
    print("ok")
