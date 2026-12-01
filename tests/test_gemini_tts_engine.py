"""제미나이 TTS 공용 부분(주류 브랜치 tests/test_gemini_tts.py 의 앞 5개를 그대로). 주류 공장 연결 테스트는 그 브랜치에 있다."""
from __future__ import annotations

import base64
import io
import json
import urllib.error
from unittest import mock

import pytest

from engine import config
from engine.providers import gemini_tts, tts


def _resp(tokens_in=10, tokens_out=100):
    body = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000",
                                                                    "data": base64.b64encode(b"\0\0" * 100).decode()}}]}}],
            "usageMetadata": {"promptTokenCount": tokens_in, "candidatesTokenCount": tokens_out}}
    r = mock.MagicMock(); r.read.return_value = json.dumps(body).encode(); r.__enter__.return_value = r
    return r


def test_provider_switch_reaches_gemini():
    with mock.patch.object(config, "TTS_PROVIDER", "gemini"), mock.patch.object(gemini_tts, "synthesize", return_value=3.3) as spy:
        out = tts.synthesize({"cut_no": 1, "narration_ko": "효모가 향을 만들어요.", "estimated_sec": 4}, "o.m4a", "ko")
    assert spy.called and out["sec"] == 3.3 and out["words"] == []


def test_cost_is_counted_from_tokens_and_style_is_sent():
    gemini_tts.reset()
    with mock.patch.dict("os.environ", {"GEMINI_TTS_API_KEY": "k"}), \
         mock.patch("urllib.request.urlopen", return_value=_resp(1_000_000, 1_000_000)) as up:
        gemini_tts._call("안녕", "Alnilam")
    sent = json.loads(up.call_args[0][0].data)
    assert sent["contents"][0]["parts"][0]["text"].startswith(config.GEMINI_TTS_STYLE)
    assert sent["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Alnilam"
    assert gemini_tts.SPENT["usd"] == pytest.approx(config.GEMINI_TTS_PRICE_IN_PER_M + config.GEMINI_TTS_PRICE_OUT_PER_M)


def test_error_message_hides_the_key():
    err = urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b'{"error": "bad key AQ.Ab12-x_y"}'))
    with mock.patch.dict("os.environ", {"GEMINI_TTS_API_KEY": "k"}), mock.patch("urllib.request.urlopen", side_effect=err):
        with pytest.raises(RuntimeError) as e:
            gemini_tts._call("안녕", "Alnilam")
    assert "AQ.Ab12" not in str(e.value) and "***" in str(e.value)


def test_pitch_glitch_is_regenerated_and_best_take_kept():
    """★ 사케 1편: 문장 하나가 0.44초 피치가 튀었다 → 점수가 넘으면 다시 받는다. 좋아지면 거기서 멈춘다."""
    gemini_tts.reset()
    scores = iter([0.6, 0.2])
    with mock.patch.object(gemini_tts, "_call", return_value=b"pcm") as call, \
         mock.patch.object(gemini_tts, "_pcm_to_wav"), \
         mock.patch.object(gemini_tts.voice_qc, "stats", return_value=(120.0, 0.0)), \
         mock.patch.object(gemini_tts.voice_qc, "score", side_effect=lambda p, r: next(scores)), \
         mock.patch.object(gemini_tts.subprocess, "run") as run:
        run.return_value.stdout = "2.5"
        sec = gemini_tts.synthesize("사과 향", "o.m4a")
    assert call.call_count == 2 and sec == 2.5
    enc = run.call_args_list[0][0][0]
    assert enc[enc.index("-i") + 1].endswith("c1.wav"), "더 나은 두 번째 것을 써야 한다"


def test_gives_up_after_max_tries_with_the_best_take():
    with mock.patch.object(gemini_tts, "_call", return_value=b"pcm") as call, \
         mock.patch.object(gemini_tts, "_pcm_to_wav"), \
         mock.patch.object(gemini_tts.voice_qc, "stats", return_value=(120.0, 0.0)), \
         mock.patch.object(gemini_tts.voice_qc, "score", return_value=0.9), \
         mock.patch.object(gemini_tts.subprocess, "run") as run:
        run.return_value.stdout = "2.0"
        gemini_tts.synthesize("퀴즈!", "o.m4a")
    assert call.call_count == config.GEMINI_TTS_MAX_TRIES
