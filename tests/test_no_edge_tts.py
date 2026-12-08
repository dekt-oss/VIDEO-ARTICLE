"""Edge TTS 는 저장소에서 사라졌다(2026-12-05 운영자: TTS 는 제미나이만) — import·의존성이 다시 들어오면 깨진다."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile("edge" + "[_-]tts")   # 이 파일이 스스로 걸리지 않게 나눠 적는다
DIRS = ("engine", "scripts", "assets", "tests")


def test_no_edge_dependency_or_import_left():
    listed = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard", "--", *DIRS], cwd=ROOT,
                            capture_output=True, check=True).stdout.decode("utf-8")
    paths = [ROOT / p for p in listed.split("\0") if p and "outputs" not in Path(p).parts]
    assert any(p.name == "requirements.txt" for p in paths)
    hits = [str(p.relative_to(ROOT)) for p in paths if p.is_file() and PATTERN.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert hits == []
