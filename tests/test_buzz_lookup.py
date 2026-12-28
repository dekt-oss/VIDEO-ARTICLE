"""화제 논문 메타 조회 — 있는 것은 다시 묻지 않고, 검색 API 가 거절하면 OAI-PMH 로 받는다. 네트워크·DB 없음."""

from datetime import date
from types import SimpleNamespace

import httpx
import pytest

from engine import config, db
from engine.models import Paper
from engine.sources import arxiv, buzz


def _paper(ext: str, **kw) -> Paper:
    return Paper(external_id=ext, source="arxiv", title="T", abstract="A", **kw)


@pytest.fixture(autouse=True)
def waits(monkeypatch):
    """arXiv 간격 대기를 세기만 한다."""
    calls: list[int] = []
    monkeypatch.setattr(arxiv._limiter, "wait", lambda: calls.append(1))
    return calls


def test_only_unknown_papers_are_looked_up(monkeypatch):
    asked_db, asked_web = [], []
    monkeypatch.setattr(db, "get_papers_by_external", lambda ids: asked_db.extend(ids) or [_paper("arxiv:2")])
    monkeypatch.setattr(buzz, "_fetch_arxiv_paper", lambda e, raw: asked_web.append(e) or _paper(e, buzz_raw=raw))
    monkeypatch.setattr(buzz, "_fetch_doi_paper", lambda e, raw: asked_web.append(e))
    hot = {e: {"total": i} for i, e in enumerate(["arxiv:1", "arxiv:2", "arxiv:3", "10.1/x"])}

    got = buzz.fetch_buzz_papers(hot, [_paper("arxiv:1")])

    assert asked_db == ["arxiv:2", "arxiv:3", "10.1/x"]      # 이번 수집에 있는 1 은 묻지 않는다
    assert asked_web == ["arxiv:3", "10.1/x"]                # DB 에 있는 2 도 묻지 않는다
    assert {p.external_id: p.buzz_raw for p in got} == {"arxiv:2": {"total": 1}, "arxiv:3": {"total": 2}}
    assert len(hot) == 4                                     # 뒤의 attach_buzz 가 쓰므로 줄이면 안 된다


def test_db_read_failure_looks_everything_up(monkeypatch):
    def down(ids):
        raise RuntimeError("db timeout")
    monkeypatch.setattr(db, "get_papers_by_external", down)
    monkeypatch.setattr(buzz, "_fetch_arxiv_paper", lambda e, raw: _paper(e, buzz_raw=raw))
    assert [p.external_id for p in buzz.fetch_buzz_papers({"arxiv:1": {}, "arxiv:2": {}}, [])] == ["arxiv:1", "arxiv:2"]


def test_search_api_answer_is_used_as_is(monkeypatch, waits):
    feed = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2612.00001v2</id>
      <published>2026-12-20T23:30:00Z</published><title>A long
 title</title><summary> First
 line </summary></entry></feed>"""
    monkeypatch.setattr(buzz, "http_get", lambda *a, **k: SimpleNamespace(text=feed))
    monkeypatch.setattr(arxiv, "fetch_oai_paper", lambda i: pytest.fail("성공했는데 OAI-PMH 를 불렀다"))
    p = buzz._fetch_arxiv_paper("arxiv:2612.00001", {"total": 9})
    assert (p.external_id, p.title, p.abstract, p.published_date, p.buzz_raw) == (
        "arxiv:2612.00001", "A long  title", "First line", date(2026, 12, 20), {"total": 9})
    assert len(waits) == 1


def test_stored_row_survives_round_trip(monkeypatch):
    """저장분을 다시 upsert 하므로 한 칸이라도 빠지면 기존 값이 지워진다."""
    row = _paper("10.1/x", authors=[{"name": "Kim"}], venue="Nature", published_date=date(2026, 12, 1),
                 doi="10.1/x", work_type="article", openalex_id="W1", source_created_date=date(2026, 12, 2),
                 url="u", lang="en", buzz_raw={"total": 1}).to_row()
    assert Paper.from_row(row).to_row() == row
    empty = {**row, "published_date": None, "source_created_date": None, "authors": None}
    assert Paper.from_row(empty).published_date is None and Paper.from_row(empty).authors == []

    class Query:
        def table(self, name): return self
        def select(self, cols): assert set(cols.split(", ")) == set(row); return self
        def in_(self, col, ids): self.ids = ids; return self
        def execute(self): return SimpleNamespace(data=[row])
    monkeypatch.setattr(db, "client", Query)
    assert [p.to_row() for p in db.get_papers_by_external({"10.1/x": {}})] == [row]


def _oai(prefix: str, body: str) -> str:
    return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><GetRecord><record><metadata>'
            f'<{prefix} xmlns="http://arxiv.org/OAI/{prefix}/"><id>1507.05724</id>{body}</{prefix}>'
            f"</metadata></record></GetRecord></OAI-PMH>")


@pytest.mark.parametrize("empty", [None, "<feed/>", '<feed xmlns="http://www.w3.org/2005/Atom"><entry/></feed>'])
def test_rejected_or_empty_search_falls_back_to_oai(monkeypatch, waits, empty):
    def fake_get(url, *, params=None, headers=None):
        if url == config.ARXIV_BASE:
            if empty:
                return SimpleNamespace(text=empty)
            raise httpx.HTTPStatusError("429", request=None, response=None)
        assert params["identifier"] == "oai:arXiv.org:1507.05724"
        body = {"arXiv": "<created>2016-02-08</created><title>HORNET</title><abstract>abs</abstract>",
                "arXivRaw": '<version version="v1"><date>Tue, 21 Jul 2015 06:51:44 GMT</date></version>'}
        return SimpleNamespace(content=_oai(params["metadataPrefix"], body[params["metadataPrefix"]]).encode())
    for module in (buzz, arxiv):
        monkeypatch.setattr(module, "http_get", fake_get)
    p = buzz._fetch_arxiv_paper("arxiv:1507.05724", {"total": 9})
    assert (p.external_id, p.title, p.published_date, p.buzz_raw) == (
        "arxiv:1507.05724", "HORNET", date(2015, 7, 21), {"total": 9})
    assert len(waits) == 3      # 검색 1 + OAI 2 — 요청마다 3초 간격을 지킨다


def test_both_channels_down_skips_only_that_paper(monkeypatch):
    def down(*a, **k):
        raise httpx.HTTPStatusError("429", request=None, response=None)
    for module in (buzz, arxiv):
        monkeypatch.setattr(module, "http_get", down)
    assert buzz._fetch_arxiv_paper("arxiv:1507.05724", {}) is None
