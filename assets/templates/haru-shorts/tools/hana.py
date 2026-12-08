"""하나 박사 SVG — 정본은 engine/motion/hana_svg.py(엔진 대화형과 같은 그림). 여기는 손작업 틀용 다시 내보내기."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from engine.motion.hana_svg import hana_svg  # noqa: E402,F401

if __name__ == "__main__":
    Path(__file__).with_name("hana_preview.html").write_text(
        f'<html><body style="margin:0;background:#0E1A2B;display:flex;gap:40px;align-items:flex-end;padding:40px">{hana_svg("a", 300)}{hana_svg("b", 160)}</body></html>',
        encoding="utf-8")
