"""말하는 사람마다 대사를 제미나이 한 번 호출로 이어서 읽힌 뒤 줄마다 자른다(유료: 화자당 1회, 음질 검사로 몇 번 더 받을 수 있음).
운영자 2026-12-09 "아직도 남자 목소리 톤이 달라진다": 줄마다 따로 받으면 호출마다 톤이 달라져 음높이 검사로는 못 막는다.
    저장소 루트에서: TTS_TIMEOUT_SEC=300 python assets/productions/sake-meika-ep02-aramasa/tools/tts_joint.py <작업 폴더> [기대길이.json]
작업 폴더에 {화자}_all.wav 가 있으면 다시 사지 않고 자르기만 한다.
기대길이.json = {대사 문장: 말한 초}(선택) — 없으면 글자 수 비례. 주의: 예전 녹음과 말 빠르기가 다르면 오히려 어긋난다
(2026-12-09 v4: 긴 살균 줄이 다음 줄을 먹어 4~8번이 한 칸씩 밀림 → 글자 수로 다시 잘라 해결).
자르기(동적 계획법): 무음 가운데 (줄수-1)개를, 줄 길이가 기대 길이 비례에 가장 가깝게 고른다.
가장 긴 무음·글자 수만으로 고르면 쉼표 쉼 때문에 4줄이 어긋났다(2026-12-09 실측). 비율이 0.6~1.5 를 벗어나면 멈춘다(짧은 줄은 빨리 읽혀 0.66 까지 나왔다)."""
import json, math, re, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(root.parents[2]))
from script import BEATS, PRESET, VOICE, spoken
from engine.providers import gemini_tts

vo = root / 'assets' / 'vo'
FAST = {0: 1.15}   # 줄별 빠르게(음높이 유지): 첫 주린이 대사(운영자 2026-12-09 "좀 더 빠르게")
work = Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True)
EXP = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')) if len(sys.argv) > 2 else {}
src = (here / 'tts.py').read_text(encoding='utf-8')
ns = {}
exec(src[src.index('def speech_span'):src.index('async def main')], {'subprocess': subprocess}, ns)
speech_span = ns['speech_span']


def probe(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                                capture_output=True, text=True).stdout)


def split(who):
    lines = [(k, t) for k, (_, w, t) in enumerate(BEATS) if w == who]
    whole = work / f'{who}_all.wav'
    if not whole.exists():
        gemini_tts.synthesize('\n\n'.join(spoken(t).replace('\n', ' ') for _, t in lines), str(whole), voice=VOICE[who], preset=PRESET[who])
        print('제미나이 누적', gemini_tts.SPENT, flush=True)
    dur = probe(whole)
    log = subprocess.run(['ffmpeg', '-i', str(whole), '-af', 'silencedetect=noise=-38dB:d=0.08', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    chars = [len(t.replace(' ', '').replace('\n', '')) for _, t in lines]
    known = [(EXP[t], c) for (_, t), c in zip(lines, chars) if t in EXP]
    spc = sum(a for a, _ in known) / sum(c for _, c in known) if known else 1.0
    L = [EXP.get(t, c * spc) for (_, t), c in zip(lines, chars)]
    n, per = len(lines), dur / sum(L)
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
    edges = sorted(ends) + [dur]
    ratio = [(edges[i + 1] - edges[i]) / (L[i] * per) for i in range(n)]
    for (k, t), r in zip(lines, ratio):
        print(who, k, round(r, 2), spoken(t).replace('\n', ' '))
    bad = [k for (k, _), r in zip(lines, ratio) if not 0.6 < r < 1.5]
    if bad:
        sys.exit(f'자르기 의심(기대 길이 대비 벗어남): {bad} — {whole} 를 들어 보고 판단')
    return {k: (whole, edges[i], edges[i + 1]) for i, (k, _) in enumerate(lines)}


cut = {**split('J'), **split('R')}
out = []
for k, (sid, who, text) in enumerate(BEATS):
    f = vo / f'b{k:02d}.mp3'
    whole, a, b = cut[k]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', str(whole)]
                   + (['-af', f'atempo={FAST[k]}'] if k in FAST else []) + [str(f)], check=True)
    d = probe(f)
    head, end = speech_span(f, d)
    out.append({'k': k, 'sid': sid, 'who': who, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end})
for old in vo.glob('b*.mp3'):
    if int(old.stem[1:]) >= len(BEATS):
        old.unlink()
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('ok', len(out))
