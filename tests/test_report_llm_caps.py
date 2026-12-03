"""리포트 자기검증·대본 다듬기 출력 상한이 config 를 따른다(4096 하드코딩으로 리포트 초안 전부 실패, 2026-12-02)."""

from engine import config, report_selfcheck, script_polish


def _capture(monkeypatch, mod, ret):
    seen = {}
    def fake(**kw):
        seen.update(kw)
        return ret
    monkeypatch.setattr(mod, "call_json", fake)
    return seen


def test_report_selfcheck_uses_config_cap(monkeypatch):
    seen = _capture(monkeypatch, report_selfcheck, {"scenes": []})
    report_selfcheck.check({}, [])
    assert seen["max_tokens"] == config.LLM_SELFCHECK_MAX_TOKENS


def test_script_polish_source_has_no_hardcoded_cap():
    import inspect
    assert "max_tokens=4096" not in inspect.getsource(script_polish)
