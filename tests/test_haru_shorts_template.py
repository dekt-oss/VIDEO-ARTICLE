"""하루지식하나 쇼츠 틀(assets/templates/haru-shorts)이 엔진 공용 음성 묶음과 어긋나지 않는다(2026-12-02)."""

import importlib
import sys
from pathlib import Path

from engine import config
from engine.providers import gemini_tts

TOOLS = Path(__file__).resolve().parents[1] / "assets" / "templates" / "haru-shorts" / "tools"


def _load():
    sys.path.insert(0, str(TOOLS))
    try:
        return importlib.import_module("build_shorts")
    finally:
        sys.path.remove(str(TOOLS))


def test_template_voices_match_presets(monkeypatch, tmp_path):
    S = _load()
    P = config.GEMINI_TTS_PRESETS
    assert S.GEMINI is True                                   # 기본 제미나이
    assert (S.GVOICE["T"], S.GVOICE["H"]) == (P["haru_host"]["voice"], P["haru_guest"]["voice"])
    assert S.GTEMPO == P["haru_host"]["speed"] == P["haru_guest"]["speed"]
    seen = []
    monkeypatch.setattr(gemini_tts, "synthesize",
                        lambda text, out, voice=None, speed=None, preset="drinks": (seen.append((preset, speed)), Path(out).write_bytes(b"w"))[0] and 0.0)
    S._gemini_tts("안녕", "T", tmp_path / "a.src")
    S._gemini_tts("응", "H", tmp_path / "b.src")
    assert seen == [("haru_host", 1.0), ("haru_guest", 1.0)]  # 속도는 make_tts 의 atempo 가 한 번만 건다
    assert (tmp_path / "a.src").exists()
