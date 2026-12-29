"""수집 실패 알림 — 소스가 조용히 죽어도 실행이 '성공'으로 끝나지 않게 한다(네트워크·DB 없음)."""

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from engine import collect
from engine.models import Paper
from engine.sources import buzz


def _boom(*_a, **_k):
    raise RuntimeError("401")


@pytest.fixture
def healthy(monkeypatch, tmp_path, stub_lang_detect):
    """모든 소스가 정상인 수집. 테스트가 한 곳씩 망가뜨린다."""
    def one(name):
        return lambda *_a: [Paper(external_id=name, source="openalex", title=name, abstract="a" * 100)]

    collect.failed_sources.clear()
    monkeypatch.setattr(collect.openalex, "collect", one("10.1/main"))
    monkeypatch.setattr(collect.arxiv, "collect", one("arxiv:1"))
    monkeypatch.setattr(collect.openalex, "collect_flagship", one("10.1/flag"))
    monkeypatch.setattr(collect.buzz, "collect", lambda: {"10.1/main": {"total": 1}})
    monkeypatch.setattr(collect.buzz, "fetch_buzz_papers", lambda *_a: [])
    monkeypatch.setattr(collect.press, "collect", lambda: [])
    monkeypatch.setattr(collect.db, "upsert_unresolved_buzz", lambda *_a: None)
    monkeypatch.setattr(collect.db, "upsert_papers", lambda *_a: None)
    monkeypatch.setattr(collect, "_record_discovery", lambda *_a: None)
    out = tmp_path / "out"
    out.touch()
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    yield out
    collect.failed_sources.clear()


def _reported(out):
    saved = collect.run()
    collect._report_failures()
    return saved, out.read_text(encoding="utf-8")


def test_healthy_run_reports_nothing(healthy):
    assert _reported(healthy)[1] == ""


@pytest.mark.parametrize("module, func, broken, name", [
    ("openalex", "collect", _boom, "OpenAlex"),
    ("arxiv", "collect", lambda *_a: [], "arXiv"),          # 예외 없이 0편
    ("openalex", "collect_flagship", _boom, "플래그십 저널"),
    ("openalex", "collect_flagship", lambda *_a: [], "플래그십 저널"),
])
def test_broken_source_is_reported_and_rest_is_saved(healthy, monkeypatch, module, func, broken, name):
    monkeypatch.setattr(getattr(collect, module), func, broken)
    saved, text = _reported(healthy)
    assert text == f"failed={name}\n"
    assert len(saved) >= 2                                   # 나머지 소스는 그대로 저장된다


@pytest.mark.parametrize("answer, alerts", [
    (lambda domain: {"hits": [{"url": "https://arxiv.org/abs/2401.01234"}]}, []),
    (lambda domain: {"hits": [{"url": "https://arxiv.org/abs/2401.01234"}]} if domain == "arxiv.org" else _boom(),
     ["화제 글(HN)"]),                                        # 일부만 실패(응답이 JSON 이 아닌 경우 포함)
    (lambda domain: {"hits": []}, ["화제 글(HN)"]),
])
def test_hn_failure_is_reported_without_stopping(healthy, monkeypatch, answer, alerts):
    monkeypatch.setattr(buzz, "http_get",
                        lambda url, *, params: SimpleNamespace(json=lambda: answer(params["query"])))
    buzz._from_hn(10)
    assert collect.failed_sources == alerts


def test_abstract_fill_failure_is_reported(healthy, monkeypatch):
    monkeypatch.setattr(collect.openalex, "http_get", _boom)
    collect.openalex._fill_abstracts([Paper(external_id="10.1/x", source="openalex", title="x", abstract="")])
    assert _reported(healthy)[1] == "failed=Europe PMC(초록 보충)\n"


def test_workflow_fails_only_after_everything_else():
    wf = yaml.safe_load((Path(__file__).parents[1] / ".github/workflows/engine.yml").read_text(encoding="utf-8"))
    steps = wf["jobs"]["run-engine"]["steps"]
    assert next(s for s in steps if "engine.collect" in s.get("run", ""))["id"] == "collect"
    assert "steps.collect.outputs.failed" in steps[-1]["if"] and "exit 1" in steps[-1]["run"]
