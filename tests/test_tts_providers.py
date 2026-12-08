"""TTS 제공자 — gemini / google / elevenlabs. Edge 는 2026-12-05 운영자 결정으로 제거.

실패는 무음으로 바꾸지 않고 예외(잡 실패)다. google·elevenlabs 는 비교용으로 남은 선택지(운영자 지시 2026-09-05).

★ 이 파일은 **네트워크를 타지 않는다.** 합성 함수는 전부 가짜로 바꾸고,
  분기·실패·속도 정합만 본다. 실제 음질은 사람이 듣고 판단할 일이다.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from engine import config
from engine.providers import gemini_tts, tts

CUT = {"cut_no": 1, "narration_ko": "노화를 늦추는 약이 나왔습니다.",
       "narration_en": "A drug that slows ageing.", "estimated_sec": 5}


def test_every_provider_reaches_its_own_backend():
    """★ 분기가 틀리면 다른 엔진이 조용히 돌아간다 — 셋을 각각 확인한다."""
    for provider, fn in (("google", "_google_synthesize"),
                         ("elevenlabs", "_elevenlabs_synthesize")):
        with mock.patch.object(config, "TTS_PROVIDER", provider), \
             mock.patch.object(tts, fn, return_value=(4.2, [])) as spy:
            out = tts.synthesize(CUT, "o.m4a", "ko")
        assert spy.called, provider
        assert out["sec"] == 4.2 and out["cost"] == 0.0


def test_a_backend_failure_fails_the_job_without_a_silent_file(tmp_path):
    """★ 2026-12-05 운영자: 실패하면 무음으로 넘기지 않는다 — 소리 없는 영상이 나가면 안 된다."""
    out = tmp_path / "o.m4a"
    for provider, target, name in (("google", tts, "_google_synthesize"),
                                   ("elevenlabs", tts, "_elevenlabs_synthesize"),
                                   ("gemini", gemini_tts, "synthesize")):
        with mock.patch.object(config, "TTS_PROVIDER", provider), \
             mock.patch.object(target, name, side_effect=RuntimeError("한도 소진")), \
             mock.patch.object(tts, "_silent_audio") as silent:
            with pytest.raises(RuntimeError, match="한도 소진"):
                tts.synthesize(CUT, str(out), "ko")
        assert not silent.called and not out.exists(), provider


def test_gemini_uses_the_line_preset_without_double_speed_and_reports_spend():
    """라인 묶음을 넘기고, 조립 끝 배속과 겹치지 않게 나눠 두며, 비용은 실제 지출(SPENT 증가분)이다."""
    seen = {}

    def fake(text, out, voice=None, speed=None, preset="drinks"):
        seen.update(preset=preset, speed=speed)
        gemini_tts.SPENT["usd"] += 0.002
        return 3.0

    with mock.patch.object(config, "TTS_PROVIDER", "gemini"), mock.patch.object(gemini_tts, "synthesize", fake), \
         mock.patch.dict(gemini_tts.SPENT, {"usd": 1.0, "calls": 0}):
        out = tts.synthesize(dict(CUT, tts_preset="report_solo"), "o.m4a", "ko")
    assert seen["preset"] == "report_solo"
    assert seen["speed"] * config.RENDER_PLAYBACK_SPEED == pytest.approx(config.GEMINI_TTS_PRESETS["report_solo"]["speed"])
    assert out["cost"] == pytest.approx(0.002)


def test_render_tags_each_line_with_its_preset():
    from engine import render
    assert render._tts_cut(CUT, {}, "paper")["tts_preset"] == "paper_solo"
    assert render._tts_cut(CUT, {}, "report")["tts_preset"] == "report_solo"
    assert render._tts_cut(CUT, {"tts_preset": "drinks"}, "paper")["tts_preset"] == "drinks"
    assert "tts_preset" not in CUT


@pytest.mark.parametrize("provider", ["edge", "typo", ""])
def test_unknown_provider_is_an_error_not_a_placeholder(provider):
    with mock.patch.object(config, "TTS_PROVIDER", provider), mock.patch.object(tts, "_silent_audio") as silent:
        with pytest.raises(ValueError, match="TTS_PROVIDER"):
            tts.synthesize(CUT, "o.m4a", "ko")
    assert not silent.called


@pytest.mark.parametrize("env", ["TTS_PROVIDER", "MOTION_TTS_PROVIDER", "PAPER_MOTION_TTS_PROVIDER", "DRINKS_TTS"])
def test_edge_in_the_environment_fails_at_startup(env):
    proc = subprocess.run([sys.executable, "-c", "import engine.config"], cwd=Path(__file__).resolve().parents[1],
                          env={**os.environ, env: "edge", "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode != 0 and f"{env}='edge'" in proc.stderr, proc.stderr[-500:]


def test_empty_narration_never_calls_a_paid_backend():
    """빈 문장에 API 를 부르면 돈만 나간다."""
    with mock.patch.object(config, "TTS_PROVIDER", "elevenlabs"), \
         mock.patch.object(tts, "_elevenlabs_synthesize") as spy, \
         mock.patch.object(tts, "_silent_audio"):
        tts.synthesize({"cut_no": 1, "narration_ko": "  ", "estimated_sec": 3}, "o.m4a", "ko")
    assert not spy.called


def test_pronunciation_fixes_apply_to_every_provider():
    """arXiv→아카이브 같은 교정이 한 제공자에만 걸리면 제공자를 바꿀 때 발음이 달라진다."""
    cut = dict(CUT, narration_ko=f"{next(iter(config.TTS_PRONUNCIATION))} 연구입니다.")
    src, dst = next(iter(config.TTS_PRONUNCIATION.items()))
    with mock.patch.object(config, "TTS_PROVIDER", "google"), \
         mock.patch.object(tts, "_google_synthesize", return_value=(3.0, [])) as spy:
        tts.synthesize(cut, "o.m4a", "ko")
    assert dst in spy.call_args[0][0] and src not in spy.call_args[0][0]


def test_all_three_target_the_same_speed():
    """★★ 제공자를 바꿨다고 말 속도가 달라지면 안 된다.

    google 은 speakingRate, elevenlabs 는 atempo 로 각각 맞춘다.
    """
    with pytest.raises(ValueError):
        config.validate_tts_provider("edge", allow_placeholder=True)
    assert abs(config.GOOGLE_TTS_SPEAKING_RATE - 1.1) < 0.01
    assert abs(config.ELEVENLABS_SPEED - 1.1) < 0.01


def test_timestamp_capability_is_written_down_where_it_matters():
    """★ google·elevenlabs 는 단어 타임스탬프가 없다 → 자막이 어절 청킹으로 떨어진다.
    나중에 '자막이 밀린다'는 신고가 오면 원인이 여기다. 그 사실을 config 에 적어 뒀다."""
    import inspect
    src = inspect.getsource(config)
    assert "타임스탬프" in src and "어절 청킹" in src


def test_language_selection_uses_per_language_voices():
    for lang, table in (("ko", config.GOOGLE_TTS_VOICE_BY_LANG),
                        ("en", config.GOOGLE_TTS_VOICE_BY_LANG)):
        assert table.get(lang), lang
    assert config.GOOGLE_TTS_LANG_CODE["ko"] == "ko-KR"


def test_google_falls_back_to_ko_when_a_language_is_missing():
    """부분 번역 누락 시 무음이 아니라 한국어로 읽는다(기존 계약 유지)."""
    with mock.patch.object(config, "TTS_PROVIDER", "google"), \
         mock.patch.object(tts, "_google_synthesize", return_value=(3.0, [])) as spy:
        tts.synthesize({"cut_no": 1, "narration_ko": "한국어만 있다", "estimated_sec": 4},
                       "o.m4a", "en")
    assert "한국어만 있다" in spy.call_args[0][0]
