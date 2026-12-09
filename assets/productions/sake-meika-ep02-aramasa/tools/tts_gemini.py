"""제미나이 TTS 로 대사별 음성을 만들고 vo.json 을 쓴다(유료, 23대사). 째리 = 술째리고 묶음(Alnilam), 주린이 = Leda(여).
다시: 저장소 루트에서 TTS_TIMEOUT_SEC=120 python assets/productions/sake-meika-ep02-aramasa/tools/tts_gemini.py [번호…]"""
import json, os, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(root.parents[2]))
from script import BEATS, PRESET, VOICE, spoken
from engine.providers import gemini_tts
from engine import voice_qc
import math
REF_HZ = {'J': 155.0}   # 째리 11줄 실측 중앙값(2026-12-05, 158Hz) 근처 — 튄 줄은 190Hz대

vo = root / 'assets' / 'vo'
src = (here / 'tts.py').read_text(encoding='utf-8')
ns = {}
exec(src[src.index('def speech_span'):src.index('async def main')], {'subprocess': subprocess}, ns)
speech_span = ns['speech_span']

ONLY = {int(x) for x in sys.argv[1:]}
old = {d['k']: d for d in json.loads((vo / 'vo.json').read_text(encoding='utf-8'))} if ONLY else {}
out = []
for k, (sid, who, text) in enumerate(BEATS):
    if ONLY and k not in ONLY:
        out.append(old[k]); continue
    f = vo / f'b{k:02d}.mp3'
    # 목소리 높이 고정(운영자 2026-12-05 "째리 목소리가 바뀐다"): 기준 높이에서 8% 넘게 벗어나면 다시 받는다(최대 4번).
    for tries in range(int(os.environ.get('PITCH_TRIES', '4'))):
        d = gemini_tts.synthesize(spoken(text), str(f), voice=VOICE[who], preset=PRESET[who])
        med = voice_qc.stats(str(f), 1)[0]
        if who not in REF_HZ or abs(math.log(med / REF_HZ[who])) < float(os.environ.get('PITCH_TOL', '0.08')):
            break
        print('  높이 벗어남', round(med), '→ 다시', flush=True)
    head, end = speech_span(f, d)
    out.append({'k': k, 'sid': sid, 'who': who, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end})
    print(k, who, round(d, 2), spoken(text), flush=True)
    (vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')   # 다시 받지 않은 뒷줄까지 마저 쓴다
