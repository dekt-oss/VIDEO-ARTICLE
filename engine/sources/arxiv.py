"""arXiv 수집 (명세 2-1).

키 불필요. 요청 간 3초 간격 + User-Agent 연락처.
OAI-PMH(대량 수집용)로 받고, 실패하면 검색 API(Atom)로 한 번 더 시도한다.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Iterator, Optional

try:
    import feedparser  # type: ignore
except Exception:  # 일부 환경에서 sdist 빌드 불가 — arXiv 수집만 비활성화하고 OpenAlex 는 계속
    feedparser = None  # type: ignore

from .. import config
from ..models import Paper
from ..util import RateLimiter, arxiv_external_id, http_get, log

_limiter = RateLimiter(config.ARXIV_REQUEST_INTERVAL_SEC)
_NS = {"o": "http://www.openarchives.org/OAI/2.0/", "a": "http://arxiv.org/OAI/arXiv/",
       "r": "http://arxiv.org/OAI/arXivRaw/"}


def _headers() -> dict[str, str]:
    return {"User-Agent": f"video-article/0.1 (mailto:{config.SECRETS.arxiv_contact})"}


def _search_query() -> str:
    if config.ARXIV_CATEGORIES:
        return " OR ".join(f"cat:{c}" for c in config.ARXIV_CATEGORIES)
    # 카테고리 미지정 시 전체. all 검색은 무의미하므로 광범위 cat 으로 대체.
    return "cat:cs.* OR cat:stat.* OR cat:q-bio.* OR cat:physics.*"


def _parse_published(entry) -> Optional[date]:
    val = getattr(entry, "published_parsed", None)
    if not val:
        return None
    return datetime(*val[:6], tzinfo=timezone.utc).date()


def collect(start: date, end: date, *, max_results: int = 2000) -> list[Paper]:
    """[start, end] 에 처음 제출된 논문을 최신순으로 max_results 편까지."""
    if config.ARXIV_CATEGORIES:   # 세부 분야 지정은 검색 API 만 지원한다
        return _collect_search(start, end, max_results)
    try:
        papers = _collect_oai(start, end)[:max_results]
    except Exception as exc:  # noqa: BLE001
        log.warning("arXiv OAI-PMH 실패 — 검색 API 로 다시 시도: %s", exc)
        return _collect_search(start, end, max_results)
    log.info("arXiv(OAI-PMH): %d papers (%s~%s)", len(papers), start, end)
    return papers


def _oai_paper(meta: ET.Element, published: date) -> Paper:
    def text(tag: str, el: ET.Element = meta) -> str:
        return " ".join((el.findtext(f"a:{tag}", "", _NS) or "").split())

    return Paper(
        external_id=arxiv_external_id(text("id")),
        source="arxiv",
        title=text("title"),
        abstract=text("abstract"),
        authors=[{"name": " ".join(filter(None, (text(t, a) for t in ("forenames", "keyname", "suffix"))))}
                 for a in meta.iterfind("a:authors/a:author", _NS)],
        venue="arXiv",
        published_date=published,
        url=f"https://arxiv.org/abs/{text('id')}",
    )


def _oai_records(params: dict[str, str] | None) -> Iterator[ET.Element]:
    while params:
        _limiter.wait()
        root = ET.fromstring(http_get(config.ARXIV_OAI_BASE, params=params, headers=_headers()).content)
        if not root.tag.endswith("}OAI-PMH"):   # 200 으로 온 차단·점검 페이지를 "0편 성공"으로 넘기지 않는다
            raise RuntimeError(f"OAI-PMH 응답이 아님: <{root.tag}>")
        error = root.find("o:error", _NS)
        if error is not None and error.get("code") != "noRecordsMatch":
            raise RuntimeError(f"OAI-PMH {error.get('code')}: {error.text}")
        yield from root.iterfind(".//o:metadata/*", _NS)
        token = (root.findtext(".//o:resumptionToken", "", _NS) or "").strip()
        params = {"verb": "ListRecords", "resumptionToken": token} if token else None


def _first_submitted(raw: ET.Element) -> date:
    """★ arXiv 형식의 `created` 는 처음 제출일이 아니라 **마지막 판의 날짜**다(1507.05724 → 2016-02-08).
    v1 날짜는 arXivRaw 의 판 이력에만 있다. 반대로 arXivRaw 는 기호·저자명이 TeX 원문이라 내용은 arXiv 형식에서 받는다."""
    return parsedate_to_datetime(raw.findtext("r:version[@version='v1']/r:date", "", _NS)).date()


def fetch_oai_paper(arxiv_id: str) -> Paper:
    """논문 한 편을 OAI-PMH 로(요청 2번). 없으면 예외."""
    query = {"verb": "GetRecord", "identifier": f"oai:arXiv.org:{arxiv_id}"}
    meta, = _oai_records({**query, "metadataPrefix": "arXiv"})
    raw, = _oai_records({**query, "metadataPrefix": "arXivRaw"})
    return _oai_paper(meta, _first_submitted(raw))


def _collect_oai(start: date, end: date) -> list[Paper]:
    """최근 ARXIV_OAI_DAYS 일 사이 등록·수정된 것을 받아, 처음 제출일이 [start, end] 인 것만 채택(옛 논문 수정본 제외)."""
    papers: dict[str, Paper] = {}   # 여러 분야에 걸친 논문은 분야마다 다시 온다
    since = (end - timedelta(days=config.ARXIV_OAI_DAYS)).isoformat()
    for oai_set in config.ARXIV_OAI_SETS:
        query = {"verb": "ListRecords", "set": oai_set, "from": since}
        metas = list(_oai_records({**query, "metadataPrefix": "arXiv"}))   # 날짜보다 먼저 받아야 그 사이 등록된 논문도 날짜가 있다
        first = {raw.findtext("r:id", "", _NS): _first_submitted(raw)
                 for raw in _oai_records({**query, "metadataPrefix": "arXivRaw"})}
        for meta in metas:
            published = first[meta.findtext("a:id", "", _NS)]   # 없으면 KeyError → 검색 API 로 넘어간다
            if start <= published <= end:
                paper = _oai_paper(meta, published)
                papers[paper.external_id] = paper
    # 제출 시각이 없어 날짜만으로는 먼저 받은 분야가 뒤의 상위 N 컷을 독차지한다. 번호는 접수 순서라 이것으로 섞는다.
    return sorted(papers.values(), key=lambda p: p.external_id, reverse=True)


def _collect_search(start: date, end: date, max_results: int) -> list[Paper]:
    """검색 API: submittedDate 최신순으로 받아 [start, end] 범위만 채택."""
    if feedparser is None:
        log.warning("feedparser 미설치 — arXiv 수집 건너뜀(OpenAlex 만 사용)")
        return []
    papers: list[Paper] = []
    step = 100
    for offset in range(0, max_results, step):
        _limiter.wait()
        params = {
            "search_query": _search_query(),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "start": offset,
            "max_results": step,
        }
        resp = http_get(config.ARXIV_BASE, params=params, headers=_headers())
        feed = feedparser.parse(resp.text)
        if not feed.entries:
            break
        stop = False
        for e in feed.entries:
            pub = _parse_published(e)
            if pub is None:
                continue
            if pub < start:
                stop = True  # 최신순이므로 윈도우 이전이면 이후도 더 과거
                continue
            if pub > end:
                continue
            arxiv_id = (getattr(e, "id", "") or "").split("/abs/")[-1]
            papers.append(Paper(
                external_id=arxiv_external_id(arxiv_id),
                source="arxiv",
                title=(getattr(e, "title", "") or "").replace("\n", " ").strip(),
                abstract=(getattr(e, "summary", "") or "").replace("\n", " ").strip(),
                authors=[{"name": a.get("name")} for a in getattr(e, "authors", []) or []],
                venue="arXiv",
                published_date=pub,
                url=getattr(e, "link", None),
            ))
        if stop:
            break
    log.info("arXiv(검색 API): %d papers (%s~%s)", len(papers), start, end)
    return papers
