"""제미나이 TTS(술째리고 묶음: Alnilam · 속도 1.40 · 피치 QC)로 문장별 내레이션을 만들고 vo.json 을 다시 쓴다(유료, 13문장 ≈ $0.02).
다시: 저장소 루트에서 python assets/productions/whisky-anatomy-age-v31/tools/tts_gemini.py  (GEMINI_API_KEY 필요)"""
import json, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(root.parents[2]))          # 저장소 루트(engine 패키지)
from script import BEATS, spoken
from engine.providers import gemini_tts

vo = root / 'assets' / 'vo'
src = (here / 'tts.py').read_text(encoding='utf-8')
ns = {}
exec(src[src.index('def speech_span'):src.index('async def main')], {'subprocess': subprocess}, ns)   # 무음 재기는 Edge 판과 같은 함수
speech_span = ns['speech_span']

ONLY = {int(x) for x in sys.argv[1:]}            # 번호를 주면 그 문장만 다시 받는다(나머지는 vo.json 그대로)
old = {d['k']: d for d in json.loads((vo / 'vo.json').read_text(encoding='utf-8'))} if ONLY else {}
out = []
for k, (sid, text) in enumerate(BEATS):
    if ONLY and k not in ONLY:
        out.append(old[k]); continue
    f = vo / f'b{k:02d}.mp3'
    d = gemini_tts.synthesize(spoken(text), str(f), preset='drinks')
    head, end = speech_span(f, d)
    out.append({'k': k, 'sid': sid, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end})
    print(k, sid, round(d, 2), spoken(text), flush=True)
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
