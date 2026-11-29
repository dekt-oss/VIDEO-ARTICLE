"""실사 원본(assets/img/src) → 장면용 잘라내기(assets/img/cut). 원본은 건드리지 않는다.  다시: python tools/cuts.py

- 잘라내기만 한다(크기 키우기·배경 제거·합성 없음 — 사용권 확인 전 원칙, 지시서 §4.4).
- 결과 크기를 cuts.json 에 적는다 → build.py 가 '원본 픽셀을 넘는 확대'를 막는 데 쓴다.
"""
import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
src, out = root / 'assets/img/src', root / 'assets/img/cut'
out.mkdir(parents=True, exist_ok=True)

# 이름: (원본, (left, top, right, bottom) 또는 None=전체)
CUTS = {
    'honmaru_bottle':  ('01_honmaru.jpg', (535, 70, 745, 765)),
    'honmaru_closeup': ('01_honmaru.jpg', (0, 0, 545, 800)),
    'nakadori_bottle': ('02_nakadori_muroka.jpg', (30, 140, 300, 1160)),
    'nakadori_label':  ('02_nakadori_muroka.jpg', (280, 400, 780, 1200)),
    'lineup2013':      ('07_lineup_2013.jpg', (500, 200, 1300, 1150)),
    'lineup2003':      ('06_lineup_2003.jpg', None),
    'yamada':          ('03_yamada_nishiki.png', (140, 0, 940, 1080)),
    'omachi':          ('04_omachi.jpg', (280, 380, 780, 1200)),
    'aiyama':          ('05_aiyama.jpg', (140, 60, 1050, 1189)),
    'jikon':           ('08_jikon.jpg', (75, 0, 315, 450)),
    'hiroki_bottle':   ('09_hiroki.jpg', (40, 30, 245, 710)),
    'hiroki_label':    ('09_hiroki.jpg', (190, 40, 720, 720)),
}

if __name__ == '__main__':
    sizes = {}
    for name, (f, box) in CUTS.items():
        im = Image.open(src / f)
        if im.mode in ('RGBA', 'LA', 'P'):
            im = im.convert('RGBA')
            bg = Image.new('RGB', im.size, 'white')
            bg.paste(im, mask=im.split()[-1])
            im = bg
        im = im.convert('RGB')
        if box:
            im = im.crop(box)
        im.save(out / f'{name}.jpg', quality=92)
        sizes[name] = {'src': f, 'box': box, 'w': im.width, 'h': im.height}
        print(name, im.size)
    (out / 'cuts.json').write_text(json.dumps(sizes, indent=1), encoding='utf-8')
