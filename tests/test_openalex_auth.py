"""OpenAlex 키는 네 호출부 모두에서 헤더로만 나간다 — URL 에 실으면 공개 Actions 로그에 남는다."""
from __future__ import annotations

import dataclasses

import httpx
import pytest

from engine import config, diagnose, paper_source
from engine.sources import buzz, openalex

CALLS = {
    "수집": lambda: openalex._run_query(["type:article"], "publication_date:desc", "t"),
    "buzz": lambda: buzz._fetch_doi_paper("10.1/x", {}),
    "진단": lambda: diagnose.lookup_doi("10.1/x"),
    "원문": lambda: paper_source.openalex_record("10.1/x"),
}


@pytest.fixture
def sent(monkeypatch):
    requests: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        requests.append(req)
        return httpx.Response(200, json={"results": [], "meta": {}})

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    return requests


def _set_key(monkeypatch, key: str) -> None:
    monkeypatch.setattr(config, "SECRETS", dataclasses.replace(
        config.SECRETS, openalex_api_key=key, openalex_mailto="t@example.com"))


@pytest.mark.parametrize("name", CALLS)
def test_key_goes_in_header_not_url(name, sent, monkeypatch):
    _set_key(monkeypatch, "test-key")
    CALLS[name]()
    assert [r.headers.get("authorization") for r in sent] == ["Bearer test-key"]
    assert "test-key" not in str(sent[0].url)


@pytest.mark.parametrize("name", CALLS)
def test_no_key_sends_no_auth_header(name, sent, monkeypatch):
    _set_key(monkeypatch, "")
    CALLS[name]()
    assert len(sent) == 1 and "authorization" not in sent[0].headers


def test_key_not_sent_to_other_sites(sent, monkeypatch):
    _set_key(monkeypatch, "test-key")
    paper_source._get("https://example.org/paper.pdf")
    assert "authorization" not in sent[0].headers


def test_second_cursor_page_also_carries_key(monkeypatch):
    """실제 장애 자리 — 키 없는 1쪽은 200, 커서 2쪽이 401 이었다."""
    _set_key(monkeypatch, "test-key")
    seen: list[tuple[str, str | None]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        cursor, auth = req.url.params["cursor"], req.headers.get("authorization")
        seen.append((cursor, auth))
        if cursor == "*":
            return httpx.Response(200, json={"results": [{"id": "W1"}], "meta": {"next_cursor": "c2"}})
        return httpx.Response(200 if auth else 401, json={"results": [], "meta": {}})

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    openalex._run_query(["type:article"], "publication_date:desc", "t")
    assert seen == [("*", "Bearer test-key"), ("c2", "Bearer test-key")]
