"""째리(J) 대사를 제미나이 한 번 호출로 이어서 읽힌 뒤 줄마다 자른다(유료 1회).
운영자 2026-12-09 "아직도 남자 목소리 톤이 달라진다": 줄마다 따로 받으면 호출마다 톤이 달라져 음높이 검사로는 못 막는다.
한 호출로 읽히면 목소리가 한 사람으로 이어진다. 주린이(R) 줄은 기존 파일을 대사 문장으로 찾아 쓴다(RKEEP).
    저장소 루트에서: TTS_TIMEOUT_SEC=300 python assets/productions/sake-meika-ep02-aramasa/tools/tts_joint.py <RKEEP 폴더>
자르기: 줄 사이 쉼(빈 줄)이 쉼표 쉼보다 길다고 보고, 가장 긴 무음 (J줄수-1)개를 경계로 삼는다. 줄 길이가 글자 수와 안 맞으면 멈춘다."""
import json, re, shutil, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(root.parents[2]))
from script import BEATS, PRESET, VOICE, spoken
from engine.providers import gemini_tts

vo = root / 'assets' / 'vo'
rkeep = Path(sys.argv[1])
src = (here / 'tts.py').read_text(encoding='utf-8')
ns = {}
exec(src[src.index('def speech_span'):src.index('async def main')], {'subprocess': subprocess}, ns)
speech_span = ns['speech_span']

J = [(k, spoken(t).replace('\n', ' ')) for k, (_, who, t) in enumerate(BEATS) if who == 'J']
whole = rkeep / 'j_all.wav'
if not whole.exists():   # 이미 받았으면 다시 사지 않는다
    gemini_tts.synthesize('\n\n'.join(t for _, t in J), str(whole), voice=VOICE['J'], preset=PRESET['J'])
    print('제미나이', gemini_tts.SPENT)
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(whole)],
                           capture_output=True, text=True).stdout)
log = subprocess.run(['ffmpeg', '-i', str(whole), '-af', 'silencedetect=noise=-38dB:d=0.08', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
# 경계 고르기(동적 계획법): 무음 가운데 (J줄수-1)개를, 줄 길이가 기대 길이 비례에 가장 가깝게.
# 기대 길이 = RKEEP/expect.json(예전에 줄마다 받은 길이, 줄 순서대로) — 없으면 글자 수.
# 가장 긴 무음·글자 수만으로 고르면 쉼표 쉼 때문에 4줄이 어긋났다(2026-12-09 실측).
import math
n = len(J)
ex = rkeep / 'expect.json'
L = json.loads(ex.read_text()) if ex.exists() else [len(t.replace(' ', '')) for _, t in J]
assert len(L) == n, (len(L), n)
per = dur / sum(L)
pts = [0.0] + [(s + e) / 2 for s, e in zip(st, en) if 0.3 < s and e < dur - 0.3] + [dur]
P = len(pts)
cost = [[9e9] * P for _ in range(n + 1)]; prv = [[0] * P for _ in range(n + 1)]; cost[0][0] = 0.0
for i in range(1, n + 1):
    for j in range(1, P):
        for pj in range(j):
            c = cost[i - 1][pj] + math.log((pts[j] - pts[pj]) / (L[i - 1] * per)) ** 2
            if c < cost[i][j]:
                cost[i][j], prv[i][j] = c, pj
j, ends = P - 1, []
for i in range(n, 0, -1):
    j = prv[i][j]; ends.append(pts[j])
cuts = sorted(ends)[1:]
edges = [0.0] + cuts + [dur]
ratio = [(edges[i + 1] - edges[i]) / (L[i] * per) for i in range(n)]
for (k, t), r in zip(J, ratio):
    print(k, round(r, 2), t)
bad = [k for (k, _), r in zip(J, ratio) if not 0.7 < r < 1.4]
if bad:
    sys.exit(f'자르기 의심(글자 수 대비 길이 벗어남): {bad} — {whole} 를 들어 보고 판단')

out = []
rmap = json.loads((rkeep / 'map.json').read_text(encoding='utf-8'))
jcut = {k: (edges[i], edges[i + 1]) for i, (k, _) in enumerate(J)}
for k, (sid, who, text) in enumerate(BEATS):
    f = vo / f'b{k:02d}.mp3'
    if who == 'J':
        a, b = jcut[k]
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', str(whole), str(f)], check=True)
    else:
        shutil.copy(rkeep / rmap[text][0], f)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                             capture_output=True, text=True).stdout)
    head, end = speech_span(f, d)
    out.append({'k': k, 'sid': sid, 'who': who, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end})
for old in vo.glob('b*.mp3'):
    if int(old.stem[1:]) >= len(BEATS):
        old.unlink()
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('ok', len(out))
