"""제미나이 TTS(술째리고 Alnilam 묶음, 유료 — 편당 몇 센트)로 문장별 내레이션을 만들고 길이를 vo.json 에 적는다. 다시: python tools/tts.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))   # 저장소 루트
from engine.motion.jjeri_class.build import _synthesize   # 엔진과 같은 합성·재시도·앞뒤 무음 측정(실패는 실패, 무음 대체 없음)
from script import BEATS, spoken

vo = Path(__file__).resolve().parent.parent / 'assets' / 'vo'
out = []
for k, (sid, text) in enumerate(BEATS):
    sec, head, end = _synthesize(spoken(text), vo / f'b{k:02d}.mp3')
    out.append({'k': k, 'sid': sid, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': sec, 'head': head, 'end': end})
    print(k, sid, sec, spoken(text))
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
