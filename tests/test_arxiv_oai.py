"""arXiv 기본 수집(OAI-PMH) — 이어받기·날짜 거르기·분야 섞기·검색 API 로 넘어가기. 네트워크 없음."""

import xml.etree.ElementTree as ET
from datetime import date
from types import SimpleNamespace

import httpx
import pytest

from engine import config
from engine.sources import arxiv

START, END = date(2026, 12, 19), date(2026, 12, 28)


def _rec(arxiv_id: str, first: str, last: str = "") -> str:
    """논문 하나를 두 형식으로 담아 둔다. `created` 는 실제 서버처럼 마지막 판의 날짜다."""
    created = last or first
    day = date.fromisoformat(first).strftime("%a, %d %b %Y 10:00:00 GMT")
    return f"""<record><metadata><arXivRaw xmlns="http://arxiv.org/OAI/arXivRaw/"><id>{arxiv_id}</id>
      <version version="v1"><date>{day}</date></version></arXivRaw></metadata></record><record><header><identifier>oai:arXiv.org:{arxiv_id}</identifier></header><metadata>
      <arXiv xmlns="http://arxiv.org/OAI/arXiv/"><id>{arxiv_id}</id><created>{created}</created>
      <authors><author><keyname>Kim</keyname><forenames>Min
        Su</forenames></author><author><keyname>CERN</keyname></author></authors>
      <title>A long
        title</title><abstract>  First line
      second line </abstract></arXiv></metadata></record>"""


def _page(*recs: str, token: str = "", error: str = "") -> str:
    err = f'<error code="{error}">x</error>' if error else ""
    return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">{err}<ListRecords>{"".join(recs)}'
            f"<resumptionToken>{token}</resumptionToken></ListRecords></OAI-PMH>")


@pytest.fixture
def serve(monkeypatch):
    """(set 또는 이어받기 토큰) → 응답. 부른 params 를 순서대로 돌려준다."""
    calls: list[dict] = []
    waits: list[int] = []

    def install(pages: dict[str, str]):
        def fake_get(url, *, params=None, headers=None):
            assert url == config.ARXIV_OAI_BASE
            calls.append(params)
            assert len(waits) == len(calls), "3초 대기 없이 요청했다"
            prefix, _, token = (params.get("resumptionToken") or "").partition("|")
            prefix = prefix or params["metadataPrefix"]
            body = pages.get(token or params.get("set"), _page(error="noRecordsMatch"))
            if body.startswith("<OAI-PMH"):          # 서버는 부탁한 형식만 준다
                root = ET.fromstring(body)
                for meta in root.iterfind(".//{*}metadata"):
                    if not meta[0].tag.endswith("}" + prefix):
                        meta.clear()
                for tok in root.iterfind(".//{*}resumptionToken"):
                    tok.text = f"{prefix}|{tok.text}" if tok.text else ""
                body = ET.tostring(root, encoding="unicode")
            return SimpleNamespace(content=body.encode())
        monkeypatch.setattr(arxiv, "http_get", fake_get)
        monkeypatch.setattr(arxiv._limiter, "wait", lambda: waits.append(1))
        return calls
    return install


def test_follows_token_and_asks_only_recent_days(serve):
    calls = serve({"cs": _page(_rec("2612.00001", "2026-12-24"), token="t1"),
                   "t1": _page(_rec("2612.00002", "2026-12-24"))})
    assert [p.external_id for p in arxiv.collect(START, END)] == ["arxiv:2612.00002", "arxiv:2612.00001"]
    assert calls[0]["from"] == "2026-12-25"          # 최근 3일
    assert calls[1] == {"verb": "ListRecords", "resumptionToken": "arXiv|t1"}   # 토큰은 다른 인자와 같이 못 보낸다
    assert len(calls) == 2 * (1 + len(config.ARXIV_OAI_SETS))   # 형식 둘


def test_fields_match_search_api_shape(serve):
    serve({"cs": _page(_rec("2612.00001", "2026-12-24"))})
    p, = arxiv.collect(START, END)
    assert (p.title, p.abstract) == ("A long title", "First line second line")
    assert p.authors == [{"name": "Min Su Kim"}, {"name": "CERN"}]
    assert (p.source, p.venue, p.published_date) == ("arxiv", "arXiv", date(2026, 12, 24))
    assert p.url == "https://arxiv.org/abs/2612.00001"


def test_drops_revisions_of_old_papers_and_cross_list_duplicates(serve):
    serve({"cs": _page(_rec("2403.07721", "2024-03-12", last="2026-12-24"), _rec("2612.00001", "2026-12-24")),
           "stat": _page(_rec("2612.00001", "2026-12-24"))})
    assert [p.external_id for p in arxiv.collect(START, END)] == ["arxiv:2612.00001"]


def test_published_date_is_first_version_not_last(serve):
    serve({"cs": _page(_rec("2612.00001", "2026-12-20", last="2026-12-29"))})   # 마지막 판은 윈도우 밖
    p, = arxiv.collect(START, END)
    assert p.published_date == date(2026, 12, 20)


def test_missing_first_date_falls_back(serve, monkeypatch):
    only_content = _rec("2612.00001", "2026-12-24").split("</record>", 1)[1]
    serve({"cs": _page(only_content)})
    monkeypatch.setattr(arxiv, "_collect_search", lambda s, e, n: ["search"])
    assert arxiv.collect(START, END) == ["search"]


def test_mixes_fields_newest_first_and_caps(serve):
    serve({"cs": _page(_rec("2612.00001", "2026-12-24"), _rec("2612.00003", "2026-12-24")),
           "q-bio": _page(_rec("2612.00002", "2026-12-24"))})
    got = [p.external_id[-1] for p in arxiv.collect(START, END, max_results=2)]
    assert got == ["3", "2"]


@pytest.mark.parametrize("broken", ["http", "oai_error", "bad_xml", "other_page"])
def test_falls_back_to_search_api(serve, monkeypatch, broken):
    bodies = {"oai_error": _page(error="badArgument"), "other_page": "<html></html>"}
    serve({"cs": bodies.get(broken, "<html>")})
    if broken == "http":
        def boom(*a, **k):
            raise httpx.HTTPStatusError("429", request=None, response=None)
        monkeypatch.setattr(arxiv, "http_get", boom)
    monkeypatch.setattr(arxiv, "_collect_search", lambda s, e, n: [("search", s, e, n)])
    assert arxiv.collect(START, END) == [("search", START, END, 2000)]
