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
    assert (S.GVOICE["T"], S.GVOICE["H"]) == (P["haru_host"]["voice"], P["haru_guest"]["voice"])
    assert S.GTEMPO == P["haru_host"]["speed"] == P["haru_guest"]["speed"]
    seen = []
    monkeypatch.setattr(gemini_tts, "synthesize",
                        lambda text, out, voice=None, speed=None, preset="drinks": (seen.append((preset, speed)), Path(out).write_bytes(b"w"))[0] and 0.0)
    S._gemini_tts("안녕", "T", tmp_path / "a.src")
    S._gemini_tts("응", "H", tmp_path / "b.src")
    assert seen == [("haru_host", 1.0), ("haru_guest", 1.0)]  # 속도는 make_tts 의 atempo 가 한 번만 건다
    assert (tmp_path / "a.src").exists()


def test_template_auth_error_stops_at_first_call(monkeypatch, tmp_path):
    # 결제·인증 오류(402 등)는 6번 다시 부르지 않는다(Codex P2)
    S = _load()
    calls = []

    def denied(*a, **k):
        calls.append(1)
        raise gemini_tts.GeminiTTSAuthError("gemini TTS 402")
    monkeypatch.setattr(gemini_tts, "synthesize", denied)
    monkeypatch.setattr(S, "HERE", tmp_path)
    monkeypatch.setitem(S.SHORTS, "t", {"lines": [["T", "안녕"]]})
    import pytest
    with pytest.raises(gemini_tts.GeminiTTSAuthError):
        S.make_tts("t")
    assert calls == [1]


def test_episode_follows_tts_engine_switch(monkeypatch):
    # TTS_ENGINE=edge 는 조용히 무시하고 유료 음성을 부르는 게 아니라 오류다(2026-12-05 제미나이 전용). 편은 틀의 make_tts 를 그대로 쓴다.
    src = (TOOLS / "episodes" / "paper_2611_23375.py").read_text(encoding="utf-8")
    assert "S.GEMINI = True" not in src and "S.make_tts(" in src
    S = _load()
    import pytest
    monkeypatch.setenv("TTS_ENGINE", "edge")
    monkeypatch.setattr(gemini_tts, "synthesize", lambda *a, **k: pytest.fail("edge 설정에서 음성을 불렀다"))
    monkeypatch.setitem(S.SHORTS, "t", {"lines": [["T", "안녕"]]})
    with pytest.raises(ValueError, match="TTS_ENGINE"):
        S.make_tts("t")
