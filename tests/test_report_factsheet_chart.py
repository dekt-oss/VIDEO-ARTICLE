"""D3 — Fact Sheet 그래프 값: chart·period 보존, 원문 대조를 통과한 값만 표지 차트 막대가 된다. LLM 안 부름."""

from __future__ import annotations

import copy
import pathlib

import pytest

from engine import config, report_evidence, report_factsheet
from engine.motion import schema


@pytest.fixture(autouse=True)
def _cover_card_on(monkeypatch):
    """카드 판정 로직 시험 — 운영 기본값은 꺼짐(config.HARU_COVER_CHART_ENABLED), 여기서만 켠다."""
    monkeypatch.setattr(config, "HARU_COVER_CHART_ENABLED", True)

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = "그림 3. 코스피 3분기 영업이익(십억원)\n3Q25 영업이익 84,272 십억원\n3Q26 영업이익 270,587 십억원\n"


def _point(period, value, quote):
    return {"fact_id": f"op_{period.lower()}", "value": value, "unit": "십억원", "period": period,
            "chart": "kospi_op_3q", "metric": "코스피 영업이익", "source_refs": [{"quote": quote}] if quote else []}


def _sheet(second_quote="3Q26 영업이익 270,587 십억원"):
    fs = report_factsheet.normalize_factsheet({"number_facts": [
        _point("3Q25", 84272, "3Q25 영업이익 84,272 십억원"), _point("3Q26", 270587, second_quote)]})
    return report_evidence.attach_evidence(fs, {"text": SOURCE})


def _chart(fs):
    raw = {"header": {"cover": {"title_lines": ["이익", "급증"], "chart": {
        "series": [{"label": "3Q25", "fact_id": "op_3q25"}, {"label": "3Q26", "fact_id": "op_3q26"}]}}}, "cuts": []}
    d = schema.normalize_haru_directive(raw, fs, "유진투자증권")
    return d["header"]["cover"]["chart"], d["header"]["mode_warnings"]


def test_chart_and_period_survive_normalization_and_verified_values_are_drawn():
    fs = _sheet()
    assert [(f["chart"], f["period"]) for f in fs["number_facts"]] == [("kospi_op_3q", "3Q25"), ("kospi_op_3q", "3Q26")]
    chart, warns = _chart(fs)
    assert [s["text"] for s in chart["series"]] == ["84,272십억원", "270,587십억원"]
    assert not [w for w in warns if "chart" in w]


@pytest.mark.parametrize("quote", [
    "",                                        # 인용 없음 — number_match None
    "3Q25 영업이익 84,272 십억원",              # 원문 문장이지만 다른 숫자
    "내년 영업이익은 270,587 십억원으로 폭증한다",   # 원문에 없는 인용
])
def test_unverified_graph_value_drops_the_chart_with_warning(quote):
    chart, warns = _chart(_sheet(quote))
    assert chart is None and "haru_cover_chart_dropped:3Q26" in warns


def test_sheet_without_validation_draws_no_chart():
    fs = copy.deepcopy(_sheet())
    for f in fs["number_facts"]:
        f.pop("validation")                    # 엣지 폴백 산출물
    chart, warns = _chart(fs)
    assert chart is None and any(w.startswith("haru_cover_chart_dropped") for w in warns)


@pytest.mark.parametrize("graph_first", [True, False])
def test_dedupe_keeps_the_graph_mark(graph_first):
    graph = _point("3Q26", 270587, "3Q26 영업이익 270,587 십억원")
    body = {**graph, "chart": "", "fact_id": "body", "source_refs": []}
    facts = [graph, body] if graph_first else [body, graph]
    (kept,) = report_factsheet.normalize_factsheet({"number_facts": facts})["number_facts"]
    assert kept["chart"] == "kospi_op_3q" and kept["period"] == "3Q26"


def test_prompt_and_edge_twin_ask_for_graph_values():
    edge = (ROOT / "supabase/functions/generate-report-draft/index.ts").read_text(encoding="utf-8")
    for anchor in ("같은 그래프끼리 같은 chart id", "그래프·표에 실제로 찍힌 값만", "그래프 값은 metric 을 반드시 적는다",
                   '"chart":'):
        assert anchor in report_factsheet.FACTSHEET_SYSTEM and anchor in edge, anchor
    assert f"시점 최대 {config.FACTSHEET_MAX_CHART_POINTS}개" in report_factsheet.FACTSHEET_SYSTEM
    assert "{MAX_" not in report_factsheet.FACTSHEET_SYSTEM
    assert 'chart: String(item.chart ?? "")' in edge


# ── 표지 전용 판정(D3 독립 검사 W1·W2) ───────────────────────

def _fact(period, value, *quotes, unit="조", chart="op"):
    return {"fact_id": "f", "value": value, "unit": unit, "period": period, "chart": chart,
            "source_refs": [{"quote": q} for q in quotes]}


def test_invented_quote_next_to_a_real_one_never_reaches_the_cover():
    """W1: 숫자 없는 진짜 인용 + 숫자 든 지어낸 인용 — 옛 두 판정은 그대로 참이어도 표지는 못 쓴다."""
    real, fake = "3분기 영업이익은 시장 기대를 웃돌았다", "3Q23 영업이익 52조"
    v = report_evidence.validate_fact(_fact("3Q23", 52, real, fake), real + ".")
    assert v["number_match"] is True and v["quote_supports_claim"] is True   # 근거 게이트는 불변
    assert v["chart_value_in_source_quote"] is False
    fs = _sheet()
    fs["number_facts"][1]["source_refs"] = [{"quote": "그림 3. 코스피 3분기 영업이익(십억원)"},
                                            {"quote": "3Q26 영업이익 999,999 십억원"}]
    fs["number_facts"][1]["value"] = 999999.0
    chart, warns = _chart(report_evidence.attach_evidence(fs, {"text": SOURCE}))
    assert chart is None and "haru_cover_chart_dropped:3Q26" in warns


def test_non_chart_fact_validation_has_no_new_key():
    assert set(report_evidence.validate_fact(_fact("3Q23", 52, "3Q23 영업이익 52조", chart=""), "x")) == {
        "number_match", "unit_match", "period_match", "quote_supports_claim"}


@pytest.mark.parametrize("period,value,unit,quote,source,expected", [
    # W2 — 한 인용 두 시점
    ("3Q22", 40, "조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", None, True),
    ("3Q23", 50, "조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", None, True),
    ("3Q23", 40, "조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", None, False),
    ("3Q22", 50, "조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", None, False),
    ("3Q23", 40, "조", "3Q22는 40조였고 3Q23은 50조였다", None, False),       # 조사가 붙어도 시점
    ("3Q22", 40, "조", "40조(3Q22), 50조(3Q23)", None, False),               # 첫 시점 앞에 값 — 모호
    ("3Q23", 50, "조", "40조였던 영업이익이 3Q23 50조로", None, True),
    ("3Q23", 40, "조", "40조였던 영업이익이 3Q23 50조로", None, False),
    ("3Q23", 52, "조", "영업이익 52조원(3Q23)", None, True),
    ("3Q23", 52, "조", "영업이익 52조원을 기록", None, False),                # 시점 표기 없음
    # 한 시점에 값이 여럿·시점과 떨어진 앞 값 — 모호하면 거절(독립 검사 재현)
    ("3Q23", 40, "조", "3Q23 영업이익은 전년 동기 40조에서 50조로 늘었다", None, False),
    ("3Q23", 50, "조", "3Q23 영업이익은 전년 동기 40조에서 50조로 늘었다", None, False),
    ("3Q23", 40, "조", "전년 동기 40조에서 3Q23 크게 늘었다", None, False),
    ("3Q23", 300, "조", "3Q23 매출 300조, 영업이익 52조", None, False),
    # 단위·숫자
    ("3Q23", 52, "억원", "3Q23 영업이익 52조원", None, False),
    ("3Q23", 52, "조", "3Q23 영업이익률 52% 기록", None, False),
    ("3Q23", 52, "억원", "3Q23 영업이익 52억 달러", None, False),
    ("3Q23", 5000, "억원", "3Q23 영업이익 1조 5000억원", None, False),         # 복합 금액의 토막
    ("3Q23", -15, "%", "3Q23 영업이익 증감률 △15%", None, True),
    ("3Q23", 15, "%", "3Q23 영업이익 증감률 △15%", None, False),
    # 표 단위 머리글
    ("3Q23", 52877, "십억원", "영업이익(십억원) 3Q22 55,187 3Q23 52,877", None, True),
    ("3Q22", 52877, "십억원", "영업이익(십억원) 3Q22 55,187 3Q23 52,877", None, False),
    ("3Q22", 55187, "십억원", "영업이익(십억원) 3Q22 3Q23 55,187 52,877", None, False),   # 가로형 표
    # 원문 그대로가 아닌 인용
    ("3Q23", 52, "조", "코스피 영업이익은 크게 늘어 사상 최대를 새로 썼다 3Q23 52조",
     "코스피 영업이익은 크게 늘어 사상 최대를 새로 썼다.", False),            # 90% 부분 일치
    ("3Q23", 5.2, "조", "3Q23 영업이익 5.2조", "3Q23 영업이익 52조", False),
    ("3Q23", 52, "조", "52조(3Q23 영업이익)", "152조(3Q23 영업이익)", False),   # 숫자 중간에서 자른 인용
    ("3Q23", 52, "조", "3Q23 영업이익 52조", "3Q23  영업이익\n52조", True),     # 추출 공백 차이
    ("3Q23", 52, "조", "3Q23 영업이익 52조", "이익이 늘었다. 3Q23 영업이익 52조", True),   # 문장 뒤
    ("3Q23", 52, "조", "3Q23 영업이익 52조", "- 3Q23 영업이익 52조", True),               # 글머리표
    ("3Q23", 52, "조", "52조(3Q23 영업이익)", "△52조(3Q23 영업이익)", False),             # 부호를 떼고 자른 인용
    ("3Q22", 55187, "십억원", "그림 3. 영업이익 (단위: 십억원) 3Q22 55,187 3Q23 52,877", None, True),
    ("3Q23", 40, "조", "3Q23 영업이익 40조", "구분 3Q22 3Q23\n영업이익 40조 50조", False),   # 가로형 표에서 앞 시점을 뗀 인용
    # 가로형 표 머리글 사이에 쉼표·구분선·글자가 끼거나 실적 표기(2022A) — 재검사 재현
    ("3Q23", 40, "조", "3Q23 영업이익 40조", "구분 3Q22, 3Q23\n영업이익 40조 50조", False),
    ("3Q23", 40, "조", "3Q23 영업이익 40조", "구분 | 3Q22 | 3Q23\n영업이익 40조 50조", False),
    ("3Q23", 40, "조", "3Q23 영업이익 40조", "구분 3Q22 (조원) 3Q23\n영업이익 40조 50조", False),
    ("3Q23", 40, "조", "3Q23 영업이익 40조", "3Q22 실적 3Q23\n영업이익 40조 50조", False),
    ("2023", 40, "조", "2023A 영업이익 40조", "구분 2022A 2023A\n영업이익 40조 50조", False),
    ("3Q23", 50, "조", "3Q23 영업이익 50조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", True),   # 앞 시점 뒤에 값이 있으면 통과
    ("3Q23", 52877, "십억원", "3Q23 52,877 십억원", "영업이익 3Q22 55,187 십억원 3Q23 52,877 십억원", True),   # 앞이 값이면 통과
    # 뒤를 잘라 낸 인용(코드 리뷰 F1)
    ("3Q23", 40, "조", "3Q23 영업이익은 전년 동기 40조",
     "3Q22 영업이익 30조\n3Q23 영업이익은 전년 동기 40조에서 50조로 늘었다", False),
    ("3Q23", 52, "억", "3Q23 영업이익 52억", "3Q23 영업이익 52억 달러", False),
    ("3Q23", 52, "억", "3Q23 영업이익 52억", "3Q23 영업이익 52억\n달러", False),
    ("3Q23", 1, "조", "3Q23 영업이익 1조", "3Q23 영업이익 1조 5000억원", False),
    ("3Q23", 52, "억", "3Q23 영업이익 52억", "3Q23 영업이익 52억원을 기록", True),
    ("3Q23", 50, "조", "3Q23 영업이익 50조", "3Q23 영업이익 50조. 전년보다 10조 늘었다", True),
    # 줄 끝은 경계가 아니다 — 다음 줄의 같은 단위 값은 접힌 문장일 수 있어 안전한 쪽(거절)
    ("3Q23", 50, "조", "3Q23 영업이익 50조", "3Q23 영업이익 50조\n순이익 30조", False),
    ("3Q22", 40, "조", "3Q22 영업이익 40조", "3Q22 영업이익 40조, 3Q23 영업이익 50조", True),
    # PDF 줄 접힘(코드 재리뷰 F1) · 독립된 다음 표 행
    ("3Q23", 40, "조", "3Q23 영업이익은 전년 동기 40조",
     "3Q22 영업이익 30조\n3Q23 영업이익은 전년 동기 40조\n에서 50조로 늘었다", False),
    ("3Q23", 50, "조", "3Q23 영업이익 50조", "3Q23 영업이익 50조\n3Q24 영업이익 60조", True),
    # 공백을 지우면 영문이 붙는 다음 행('4Q26VLCC')도 다음 시점이다
    ("3Q26", 12, "조", "3Q26 VLCC 매출 12조", "3Q26 VLCC 매출 12조\n4Q26 VLCC 매출 56조", True),
    # 뒷값이 창(40자)보다 멀어도 같은 줄·접힌 다음 줄 끝까지 본다
    ("3Q23", 40, "조", "3Q23 영업이익은 전년 동기 40조",
     "3Q23 영업이익은 전년 동기 40조에서 " + "반도체 업황 회복과 환율 효과 " * 4 + "50조로 늘었다", False),
    ("3Q23", 40, "조", "3Q23 영업이익은 전년 동기 40조",
     "3Q23 영업이익은 전년 동기 40조\n에서 " + "반도체 업황 회복과 환율 효과 " * 4 + "50조로 늘었다", False),
])
def test_chart_value_pairing(period, value, unit, quote, source, expected):
    assert report_evidence.chart_value_in_source_quote(
        _fact(period, value, quote, unit=unit), source or quote) is expected


def test_chart_value_is_unknown_without_source():
    assert report_evidence.chart_value_in_source_quote(_fact("3Q23", 52, "3Q23 영업이익 52조"), "") is None


# ── 그래프 시점 상한(W3) ─────────────────────────────────────

def _body(i):
    return {"fact_id": f"n{i}", "value": i, "unit": "%", "metric": f"m{i}", "display": f"지표{i}"}


def test_graph_values_are_capped_and_do_not_push_out_core_numbers(caplog):
    graph = [{**_point(f"1Q{18 + i}", 100 + i, ""), "fact_id": f"g{i}"} for i in range(8)]
    other = [{**_point(f"2Q{18 + i}", 200 + i, ""), "fact_id": f"o{i}", "chart": "other"} for i in range(3)]
    body = [_body(i) for i in range(25)]
    out = report_factsheet.normalize_factsheet({"number_facts": graph + other + body})["number_facts"]
    assert [f["fact_id"] for f in out if f["chart"]] == ["g0", "g3", "g4", "g5", "g6", "g7"]   # 첫 시점 + 최근
    assert [f["fact_id"] for f in out if not f["chart"]] == [f"n{i}" for i in range(14)]
    assert len(out) == config.FACTSHEET_MAX_NUMBER_FACTS
    assert "그래프 값" in caplog.text


def test_single_point_graph_does_not_beat_a_series():
    lone = {**_point("3Q18", 1, ""), "fact_id": "lone", "chart": "lone"}
    series = [_point("3Q25", 84272, ""), _point("3Q26", 270587, "")]
    out = report_factsheet.normalize_factsheet({"number_facts": [lone] + series})["number_facts"]
    assert [f["fact_id"] for f in out] == ["op_3q25", "op_3q26"]
