"""D3 — Fact Sheet 그래프 값: chart·period 보존, 원문 대조를 통과한 값만 표지 차트 막대가 된다. LLM 안 부름."""

from __future__ import annotations

import copy
import pathlib

import pytest

from engine import config, report_evidence, report_factsheet
from engine.motion import schema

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
    d = schema.normalize_motion_directive(raw, fs, "유진투자증권", form=config.MOTION_FORM_HARU)
    return d["header"]["cover"]["chart"], d["header"]["mode_warnings"]


def test_chart_and_period_survive_normalization_and_verified_values_are_drawn():
    fs = _sheet()
    assert [(f["chart"], f["period"]) for f in fs["number_facts"]] == [("kospi_op_3q", "3Q25"), ("kospi_op_3q", "3Q26")]
    chart, warns = _chart(fs)
    assert [s["value"] for s in chart["series"]] == ["84272십억원", "270587십억원"]
    assert not [w for w in warns if "chart" in w]


@pytest.mark.parametrize("quote", [
    "",                                        # 인용 없음 — number_match None
    "3Q25 영업이익 84,272 십억원",              # 원문 문장이지만 다른 숫자
    "내년 영업이익은 270,587 십억원으로 폭증한다",   # 원문에 없는 인용
])
def test_unverified_graph_value_drops_the_chart_with_warning(quote):
    chart, warns = _chart(_sheet(quote))
    assert chart is None and "motion_cover_chart_dropped:3Q26" in warns


def test_sheet_without_validation_draws_no_chart():
    fs = copy.deepcopy(_sheet())
    for f in fs["number_facts"]:
        f.pop("validation")                    # 엣지 폴백 산출물
    chart, warns = _chart(fs)
    assert chart is None and any(w.startswith("motion_cover_chart_dropped") for w in warns)


@pytest.mark.parametrize("graph_first", [True, False])
def test_dedupe_keeps_the_graph_mark(graph_first):
    graph = _point("3Q26", 270587, "3Q26 영업이익 270,587 십억원")
    body = {**graph, "chart": "", "fact_id": "body", "source_refs": []}
    facts = [graph, body] if graph_first else [body, graph]
    (kept,) = report_factsheet.normalize_factsheet({"number_facts": facts})["number_facts"]
    assert kept["chart"] == "kospi_op_3q" and kept["period"] == "3Q26"


def test_prompt_and_edge_twin_ask_for_graph_values():
    edge = (ROOT / "supabase/functions/generate-report-draft/index.ts").read_text(encoding="utf-8")
    for anchor in ("같은 그래프끼리 같은 chart id", "그래프·표에 실제로 찍힌 값만", '"chart":'):
        assert anchor in report_factsheet.FACTSHEET_SYSTEM and anchor in edge, anchor
    assert f"시점 최대 {config.FACTSHEET_MAX_CHART_POINTS}개" in report_factsheet.FACTSHEET_SYSTEM
    assert "{MAX_" not in report_factsheet.FACTSHEET_SYSTEM
    assert 'chart: String(item.chart ?? "")' in edge
