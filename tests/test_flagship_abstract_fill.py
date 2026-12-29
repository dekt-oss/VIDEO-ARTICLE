"""플래그십 초록 보충 — OpenAlex 에 초록이 없는 논문을 Europe PMC 로 채운다(네트워크 없음)."""

from datetime import date
from types import SimpleNamespace

from engine.models import Paper
from engine.sources import openalex


def _paper(doi: str, abstract: str = "") -> Paper:
    return Paper(external_id=doi, source="openalex", title=doi, abstract=abstract, is_flagship=True)


def _run(monkeypatch, papers, http_get):
    seen = {}

    def query(filters, **kwargs):
        seen["filters"] = filters
        return papers

    monkeypatch.setattr(openalex, "_run_query", query)
    monkeypatch.setattr(openalex, "http_get", http_get)
    return openalex.collect_flagship(date(2026, 12, 1)), seen["filters"]


def _answer(*hits):
    return SimpleNamespace(json=lambda: {"resultList": {"result": list(hits)}})


def test_fills_missing_keeps_existing_and_drops_news(monkeypatch):
    calls = []

    def http_get(url, *, params):
        calls.append(params["query"])
        return _answer({"doi": "10.1038/S41586-A", "abstractText": "<h4>Background</h4>Risk fell (p &lt; 0.05) in <i>mice</i>."},
                       {"doi": "10.1038/d41586-news"})

    out, filters = _run(monkeypatch, [_paper("10.1038/s41586-a"), _paper("10.1126/has", "원래 초록"),
                                      _paper("10.1038/d41586-news")], http_get)

    assert "has_abstract:true" not in filters          # 걸면 채울 논문이 아예 오지 않는다
    assert {p.external_id: p.abstract for p in out} == {
        "10.1038/s41586-a": "Background: Risk fell (p < 0.05) in mice.", "10.1126/has": "원래 초록"}
    assert "10.1126/has" not in calls[0]               # 이미 있는 것은 묻지 않는다


def test_failure_keeps_what_was_already_filled(monkeypatch):
    calls = []

    def http_get(url, *, params):
        calls.append(params["query"])
        if len(calls) == 2:
            raise RuntimeError("503")
        return _answer({"doi": "10.1/0", "abstractText": "채워짐"})

    out, _ = _run(monkeypatch, [_paper("10.1/has", "원래 초록")] + [_paper(f"10.1/{i}") for i in range(41)], http_get)

    assert [p.external_id for p in out] == ["10.1/has", "10.1/0"]
    assert len(calls) == 2
