"""말 속도 늦추기(운영자 2026-12-09 "말 속도 너무 빨라"): assets/vo/bNN.mp3 → assets/vo/slow/bNN.mp3 (음높이 그대로 atempo).
vo.json 의 head/end 도 같은 비율로 늘려 assets/vo/slow.json 에 쓴다. build.py 는 slow.json 이 있으면 그것을 쓴다.
    python tools/slow_vo.py [배율=0.94]"""
import json, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
RATE = float(sys.argv[1]) if len(sys.argv) > 1 else 0.94
vo = root / 'assets' / 'vo'
(vo / 'slow').mkdir(exist_ok=True)
out = []
for v in json.loads((vo / 'vo.json').read_text(encoding='utf-8')):
    src = root / v['file']; dst = vo / 'slow' / src.name
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-af', f'atempo={RATE}', '-ar', '24000', str(dst)], check=True)
    out.append({**v, 'file': f'assets/vo/slow/{src.name}', 'sec': round(v['sec'] / RATE, 3),
                'head': round(v['head'] / RATE, 3), 'end': round(v['end'] / RATE, 3)})
(vo / 'slow.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('slow', RATE, round(sum(x['end'] - x['head'] for x in out), 2))
