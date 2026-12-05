"""라인별 제미나이 음성 묶음(2026-12-02 운영자 결정) — 네트워크 없이 호출 가로채기로 본다.

표: docs/plans/2026-12-02-engine-refresh-tts-hf.md 목표 1.
"""

from pathlib import Path

import pytest

from engine import config
from engine.providers import gemini_tts

HARU = "gemini-3.8-flash-tts"


def test_presets_match_owner_table():
    P = config.GEMINI_TTS_PRESETS
    assert (P["drinks"]["model"], P["drinks"]["voice"], P["drinks"]["speed"], P["drinks"]["qc"]) == (
        "gemini-2.5-flash-preview-tts", "Alnilam", 1.40, True)
    assert P["drinks"]["style"]                              # 술째리고는 같은 말투 지시를 붙인다
    for k, voice in (("haru_host", "Laomedeia"), ("haru_guest", "Puck"),
                     ("report_solo", "Laomedeia"),            # 리포트 = 하루 기준(하나 박사)
                     ("paper_solo", "Puck")):                 # 논문 단독 = 남자 목소리
        assert (P[k]["model"], P[k]["voice"], P[k]["speed"], P[k]["style"], P[k]["qc"]) == (HARU, voice, 1.25, "", True), k
        assert P[k]["qc_limit"] == 0.05, k                 # 한 사람 목소리로 묶기(2026-12-03 B1·B2 판정)
    assert P["paper_solo"]["ref_hz"] == P["haru_guest"]["ref_hz"] == 151.5   # 운영자가 통과시킨 B3·B4 높이


def test_new_lines_default_to_gemini_after_listening_check():
    # 2026-12-03 운영자 듣기 확인 통과 → 리포트·논문 단독도 제미나이 기본
    assert config.MOTION_TTS_PROVIDER == "gemini" and config.PAPER_MOTION_TTS_PROVIDER == "gemini"


def _fake_call(seen):
    def call(text, voice, model=None, style=None):
        seen.append((text, voice, model, style))
        return b"\x00\x00" * 2400
    return call


def test_synthesize_sends_preset_model_voice_and_style(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(gemini_tts, "_call", _fake_call(seen))
    monkeypatch.setattr(gemini_tts, "_pcm_to_wav", lambda pcm, p: Path(p).write_bytes(b"RIFF"))
    ran = []
    monkeypatch.setattr(gemini_tts.subprocess, "run", lambda argv, **k: ran.append(argv) or type("R", (), {"stdout": "1.0"})())
    monkeypatch.setattr(gemini_tts.voice_qc, "score", lambda path, ref: 0.0)   # 높이가 맞으면 한 번에 끝
    gemini_tts.synthesize("안녕", str(tmp_path / "a.wav"), preset="paper_solo")
    assert seen == [("안녕", "Puck", HARU, "")]               # 3.8 은 말투 지시 없이
    assert any("atempo=1.2500" in " ".join(a) for a in ran)


def test_auth_errors_are_typed(monkeypatch):
    import io
    import urllib.error

    def boom(*a, **k):
        raise urllib.error.HTTPError("u", 402, "Payment Required", {}, io.BytesIO(b'{"error":"key AQ.secretsecret"}'))
    monkeypatch.setattr(gemini_tts, "_key", lambda: "k")
    monkeypatch.setattr(gemini_tts.urllib.request, "urlopen", boom)
    with pytest.raises(gemini_tts.GeminiTTSAuthError) as e:
        gemini_tts._call("x", "Puck", HARU, "")
    assert "secretsecret" not in str(e.value)               # 키는 오류 문구에서 지운다


def test_motion_tts_routes_by_provider(tmp_path, monkeypatch):
    from engine.motion import build

    got = []
    monkeypatch.setattr(build, "_tts_gemini", lambda text, out, preset: got.append(preset) or 1.0)
    assert build._tts("가", str(tmp_path / "a.mp3"), provider="gemini") == 1.0
    assert got == ["report_solo"]                            # 리포트 기본 묶음 = 하나 박사
    with pytest.raises(ValueError, match="MOTION_TTS_PROVIDER"):
        build._tts("가", str(tmp_path / "a.mp3"), provider="edge")
    assert got == ["report_solo"]


def test_paper_worker_uses_paper_solo_and_records_actual_voice(tmp_path, monkeypatch):
    from engine.paper_motion import worker

    calls = []
    monkeypatch.setattr("engine.motion.build._tts", lambda text, out, provider=None, preset="report_solo": calls.append((provider, preset)) or 1.0)
    monkeypatch.setattr(config, "PAPER_MOTION_TTS_PROVIDER", "gemini")
    worker._default_tts("가", str(tmp_path / "a.mp3"))
    assert calls == [("gemini", "paper_solo")]

    def tts(text, out):
        Path(out).write_bytes(b"x")
        return 1.0
    monkeypatch.setattr(worker.subprocess, "run", lambda argv, **k: (Path(argv[-1]).write_bytes(b"w"),
                                                                     type("R", (), {"returncode": 0, "stderr": ""})())[1])
    monkeypatch.setattr(worker, "mean_volume_db", lambda p: -20.0)
    rec = worker.make_voices({"scenes": [{"id": "A1", "voice": "대사"}]}, tmp_path / "v", tts)
    assert (rec[0]["engine"], rec[0]["voice"], rec[0]["speed"], rec[0]["model"]) == ("gemini-tts", "Puck", 1.25, HARU)


def test_paper_worker_auth_error_is_not_retryable(tmp_path, monkeypatch):
    from engine.paper_motion import worker

    def denied(text, out):
        raise gemini_tts.GeminiTTSAuthError("gemini TTS 402")
    with pytest.raises(worker.JobFailure) as e:
        worker.make_voices({"scenes": [{"id": "A1", "voice": "대사"}]}, tmp_path / "v", denied)
    assert e.value.retryable is False


def test_report_motion_render_hides_secrets_from_npx(tmp_path, monkeypatch):
    # 리포트 워커 환경의 서비스 키·DB 주소가 외부 패키지(npx hyperframes)로 넘어가지 않는다(공용 차단 목록).
    from engine.motion import build

    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "svc")
    monkeypatch.setenv("DATABASE_URL", "postgres://x")
    monkeypatch.setattr(build, "build_project", lambda d, proj, meta: proj.mkdir(parents=True) or {})
    seen = {}

    def run(argv, **kw):
        if "render" in argv:
            seen["env"] = kw.get("env")
        return type("P", (), {"returncode": 1, "stderr": "x", "stdout": ""})()
    monkeypatch.setattr(build, "_run", run)
    with pytest.raises(RuntimeError):
        build.render({}, str(tmp_path), {})
    assert seen["env"] is not None
    assert "SUPABASE_SERVICE_KEY" not in seen["env"] and "DATABASE_URL" not in seen["env"]


def test_report_motion_uses_local_gsap_copy():
    import hashlib
    from engine.motion import build

    assert not build.GSAP.startswith("http")
    assert hashlib.sha256(build.GSAP_SRC.read_bytes()).hexdigest().startswith("92bb9a96476f983d")


def test_report_motion_job_records_actual_voice_cost(monkeypatch):
    # 리포트 모션을 제미나이로 켜면 음성 비용이 0 이 아니라 실제 값으로 남는다(Codex P2)
    from engine import report_render

    def fake_render(directive, work, meta, lang="ko"):
        gemini_tts.SPENT["usd"] += 0.0123
        return {"mp4": "x.mp4", "cut_map": [], "warnings": []}
    monkeypatch.setattr("engine.motion.build.render", fake_render)
    monkeypatch.setattr(report_render, "motion_meta", lambda d: {})
    monkeypatch.setattr(report_render.render_qa, "run_qa", lambda p: {"passed": True, "hard_fail": [], "warnings": []})
    costs = []
    monkeypatch.setattr(report_render.report_db, "update_report_render_job", lambda jid, **kw: costs.append(kw.get("cost_estimate")))
    monkeypatch.setattr(report_render.report_db, "upload_render", lambda p, k: "https://x/y.mp4")
    monkeypatch.setattr(report_render.report_db, "update_report_directive_status", lambda *a, **k: None)
    report_render._process_motion_job("j", "d", {}, "ko")
    assert costs[0] == 0.0 and costs[-1] == 0.0123


def test_wav_response_from_38_model_is_accepted(monkeypatch):
    # 2026-12-03 듣기 확인 실측: 3.8 TTS 는 audio/wav 로 준다(2.5 는 audio/L16). 둘 다 PCM 으로 받는다.
    import base64, io, json, wave
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b"\x01\x00" * 10)
    body = json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/wav",
                       "data": base64.b64encode(buf.getvalue()).decode()}}]}}]}).encode()

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(gemini_tts, "_key", lambda: "k")
    monkeypatch.setattr(gemini_tts.urllib.request, "urlopen", lambda *a, **k: R(body))
    assert gemini_tts._call("x", "Puck", HARU, "") == b"\x01\x00" * 10


def test_pitch_drift_retakes_toward_owner_approved_height(tmp_path, monkeypatch):
    # 높이가 기준(151.5Hz)에서 5% 넘게 벗어나면 다시 받고, 가장 가까운 테이크를 쓴다(최대 MAX_TRIES).
    seen, refs = [], []
    monkeypatch.setattr(gemini_tts, "_call", _fake_call(seen))
    monkeypatch.setattr(gemini_tts, "_pcm_to_wav", lambda pcm, p: Path(p).write_bytes(b"RIFF"))
    monkeypatch.setattr(gemini_tts.subprocess, "run", lambda argv, **k: type("R", (), {"stdout": "1.0"})())
    scores = iter([0.17, 0.06, 0.01])                          # 127Hz → 142Hz → 151Hz 꼴
    monkeypatch.setattr(gemini_tts.voice_qc, "score", lambda path, ref: refs.append(ref) or next(scores))
    gemini_tts.synthesize("가", str(tmp_path / "a.wav"), preset="paper_solo")
    assert len(seen) == 3 and set(refs) == {151.5}


def test_motion_directive_carries_engine_version():
    # 없으면 작업 화면(decision.ts isOutdatedEngine)이 모든 모션 지시서를 "옛 엔진 ⛔"으로 본다(2026-12-03 점검)
    from engine.motion import schema
    d = schema.normalize_motion_directive({"cuts": []}, {}, "")
    assert d["header"]["engine_version"] == config.DIRECTIVE_ENGINE_VERSION


def test_report_engine_default_matches_screen_default():
    import re
    src = (Path(__file__).resolve().parents[1] / "web" / "lib" / "versions.ts").read_text(encoding="utf-8")
    meta = re.search(r"ALL_REPORT_VERSION_META: VersionMeta\[\] = \[(.*?)\n\];", src, re.S).group(1)
    paused = re.findall(r'"(\w+)"', re.search(r"PAUSED_VERSIONS: VersionType\[\] = \[(.*?)\]", src).group(1))
    report_paused = re.findall(r'"(\w+)"', re.search(r"REPORT_PAUSED_VERSIONS: VersionType\[\] = \[(.*?)\]", src).group(1))
    first_unpaused = [k for k in re.findall(r'key: "(\w+)"', meta) if k not in paused + report_paused][0]
    assert config.REPORT_DEFAULT_VERSION == first_unpaused == "motion"
