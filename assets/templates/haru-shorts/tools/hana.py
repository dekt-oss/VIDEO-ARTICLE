"""하루지식하나 채널 캐릭터 '하나 박사' — 그림의 정본은 engine/motion/haru_cast.py (손작업 틀도 같은 그림을 쓴다).

입(hana-m)·눈(hana-eyes)·몸(hana-body) id 를 남겨 두어 말할 때 입을 움직이고 깜빡이게 한다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))   # 저장소 루트
from engine.motion.haru_cast import hana_svg  # noqa: E402

if __name__ == "__main__":
    # 미리보기 페이지
    Path(__file__).with_name("hana_preview.html").write_text(
        f'<html><body style="margin:0;background:#0E1A2B;display:flex;gap:40px;align-items:flex-end;padding:40px">{hana_svg("a", 300)}{hana_svg("b", 160)}</body></html>',
        encoding="utf-8")
