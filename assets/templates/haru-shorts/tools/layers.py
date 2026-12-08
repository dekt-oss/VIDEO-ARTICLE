"""쇼츠 장면 배경 '2.5D 층 분리' 손작업 CLI — 로직은 엔진 공용 engine/scene_layers.py 한 자리(0원).

python layers.py <scene.png> <plate.png> x0 y0 x1 y1 <out_dir> [--smoke]
  x0 y0 x1 y1 = 물체를 대충 감싼 상자(화면 비율 0~1). out_dir/{plate,object,smoke}.png + mask_check.png
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from engine.scene_layers import auto_mask, cut_layers, write_layers  # noqa: E402,F401  손작업 편·테스트가 이 이름을 쓴다


def main(argv):
    pos = [a for a in argv if a != "--smoke"]
    info = write_layers(pos[0], pos[1], tuple(float(v) for v in pos[2:6]), pos[6], "--smoke" in argv)
    print(info, "→", pos[6])


if __name__ == "__main__":
    main(sys.argv[1:])
