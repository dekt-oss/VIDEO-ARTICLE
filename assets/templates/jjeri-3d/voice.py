"""문장별 녹음(voice/01.wav …)을 이어 붙이고 목소리 높이를 한 기준으로 맞춘다 → narration.flac, times.json(0원).

  uv run --with praat-parselmouth --with numpy voice.py
녹음 자체는 유료다: 승인받은 뒤 engine.providers.gemini_tts.synthesize(문장, "voice/01.wav") 로 만든다.
"""
import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SR = 48000
GAP = 0.35            # 문장 사이 쉼(초)
TAIL = 1.4            # 끝 여운(초)
MED, SD = 115.0, 3.6  # 기준 높이(Hz)와 높낮이 폭(반음) — 닷사이 편 실측 가운데값


def read(f, af="anull"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", f"{af},aresample={SR}", "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def level(x):
    """한 문장의 높이를 기준에 맞춘다. 길이는 그대로라 입 모양·자막 시각이 유지된다."""
    import parselmouth
    from parselmouth.praat import call
    s = parselmouth.Sound(x, SR)
    man = call(s, "To Manipulation", .01, 65, 350)
    tier = call(man, "Extract pitch tier")
    pts = [(call(tier, "Get time from index", q), call(tier, "Get value at index", q)) for q in range(1, call(tier, "Get number of points") + 1)]
    st = 12 * np.log2([f for _, f in pts])
    k = min(1, SD / st.std())
    new = call("Create PitchTier", "n", 0, s.duration)
    for (t, _), v in zip(pts, st):
        call(new, "Add point", t, MED * 2 ** (np.clip((v - np.median(st)) * k, -6, 8) / 12))
    call([man, new], "Replace pitch tier")
    r = call(man, "Get resynthesis (overlap-add)").values[0]
    if len(r) != len(x):
        r = np.interp(np.arange(len(x)) / SR, np.arange(len(r)) / SR, r)
    n = min(240, len(x) // 2)
    r[:n] *= np.linspace(0, 1, n)
    r[-n:] *= np.linspace(1, 0, n)
    return r


def join(files):
    out, t, times = [], 0.0, {}
    for i, f in enumerate(files, 1):
        x = read(f, "loudnorm=I=-15:TP=-2")
        on = np.where(np.abs(x) > .012)[0]
        x = level(x[max(0, on[0] - 960):on[-1] + 2400].copy())
        gap = GAP if i > 1 else 0
        out += [np.zeros(round(gap * SR)), x]
        times[i] = [round(t + gap, 2), round(t + gap + len(x) / SR, 2)]
        t += gap + len(x) / SR
    y = np.concatenate([*out, np.zeros(round(TAIL * SR))])
    sec = round(len(y) / SR * 30) / 30   # 30fps 화면 수에 맞춘다
    y = np.pad(y, (0, SR))[:round(sec * SR)]
    return y * min(1, .95 / np.abs(y).max()), {"length": sec, "lines": times}


if __name__ == "__main__":
    files = sorted((HERE / "voice").glob("[0-9][0-9].wav"))
    if not files:
        raise SystemExit("voice/01.wav 부터 문장별 녹음이 없다")
    y, times = join(files)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-sample_fmt", "s16", str(HERE / "narration.flac")], input=y.astype("<f4").tobytes(), check=True)
    (HERE / "times.json").write_text(json.dumps(times, indent=1), encoding="utf-8")
    print(json.dumps(times, ensure_ascii=False))
