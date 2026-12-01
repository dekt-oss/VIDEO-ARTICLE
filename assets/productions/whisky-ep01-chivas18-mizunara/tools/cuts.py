"""사진 자르기: assets/img/src/bic_cms_*.jpg → assets/img/cut/*.jpg + cuts.json.  python tools/cuts.py
원본 픽셀 그대로 자르기만 한다(늘리지 않음). 07 은 일본어 설명 글자를 빼고 병·케이스만.
"""
import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
src, dst = root / 'assets/img/src', root / 'assets/img/cut'
dst.mkdir(parents=True, exist_ok=True)
CUTS = {  # 이름: (원본, (left, top, right, bottom) | None)
    'hero': ('bic_cms_06.jpg', None),                    # 18년 미즈나라 병 + 水楢 케이스(제조사 이미지)
    'label': ('bic_cms_07.jpg', (352, 12, 768, 600)),     # 병·케이스만(설명 글자 제외)
    'distillery': ('bic_cms_01.jpg', None),             # 스트라스아일라 증류소
    'blender': ('bic_cms_03.jpg', None),                # 블렌더 시향
    'oak': ('bic_cms_04.jpg', None),                    # 미즈나라 나무·도토리·통 장인
}
meta = {}
for name, (f, box) in CUTS.items():
    im = Image.open(src / f).convert('RGB')
    if box:
        im = im.crop(box)
    if name == 'label':  # 왼쪽 위에 걸린 로고 글자 조각('GAL')을 배경색으로 지운다(흰 바탕)
        im.paste((255, 255, 255), (0, 40, 72, 132))  # 로고 글자 조각 + 병뚜껑 설명선
    im.save(dst / f'{name}.jpg', quality=95)
    meta[name] = {'src': f, 'box': box, 'w': im.width, 'h': im.height}
(dst / 'cuts.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
print(meta)
