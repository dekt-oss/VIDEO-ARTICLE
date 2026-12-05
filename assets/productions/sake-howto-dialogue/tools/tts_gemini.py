"""제미나이 TTS 로 대사별 음성을 만들고 vo.json 을 쓴다(유료, 16대사). 째리 = 술째리고 묶음(Alnilam), 주린이 = Leda(여).
다시: 저장소 루트에서 TTS_TIMEOUT_SEC=120 python assets/productions/sake-howto-dialogue/tools/tts_gemini.py [번호…]"""
import json, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(root.parents[2]))
from script import BEATS, PRESET, VOICE, spoken
from engine.providers import gemini_tts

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
    d = gemini_tts.synthesize(spoken(text), str(f), voice=VOICE[who], preset=PRESET[who])
    head, end = speech_span(f, d)
    out.append({'k': k, 'sid': sid, 'who': who, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end})
    print(k, who, round(d, 2), spoken(text), flush=True)
    (vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
