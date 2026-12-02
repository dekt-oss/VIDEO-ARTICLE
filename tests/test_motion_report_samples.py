"""Small, source-checked extracts from the local shadow set and auto report p5."""

import pytest

from engine import report_evidence
from engine.motion import directive as motion_directive, schema, templates


SHIP_VOLUME = "‘26 년 8 월 말 기준 글로벌 선박 발주량은 총 5,514 만 CGT 로 작년 동기 대비 약 61.4% 증가했으며, 작년 연간 발주량의 약 86.5% 수준을 기록했다."
SHIP_SHARES = "이 중 중국은 81.1%(약 4,539만 CGT)를, 한국은 16.8%(약 938만 CGT)를, 일본은 2.1%(약 118만 CGT)를 차지했다."
ESS_SHIPMENTS = "1H26 전세계 ESS 배터리 출하량은 461GWh로 전년 동기 대비 71% 증가했으며, 북미 출하량은 76GWh로 83% 늘었다."
SHIP_PROFIT = "합산 영업이익은 '28E 13.7조원으로 과거 고점의 약 2배가 예상된다."
AUTO_DATE = "2026년 9월 YTD 전기차 수요: 지역별 비중"
AUTO_DEMAND = "중국 전기차 수요는 9월YTD로 7.95백만 대로, -15.9%YoY를 기록하였다."
AUTO_ROBOTS = "2028년에는 공장에서 1만 대 규모의 로봇을 배포하여, 훈련 데이터 축적이 예상된다."


def fact(key, label, amount, unit, quote, *, metric, period, page, chunk,
         attribution, basis="actual", scope="market", comparator=("", "")):
    return {
        "fact_id": key, "value": amount, "unit": unit, "metric": metric, "period": period,
        "source_page": page, "basis": basis, "scope": scope, "attribution": attribution,
        "display": f"{period} {label} {metric} {amount:g}{unit}",
        "comparator": dict(zip(("basis", "value"), comparator)),
        "source_refs": [{"chunk_id": chunk, "quote": quote}],
    }


def sheet(facts, chunks):
    return report_evidence.attach_evidence(
        {"number_facts": facts},
        {"chunks": [{"chunk_id": key, "text": value} for key, value in chunks.items()],
         "text": "\n".join(chunks.values())},
    )


def normalized(fs, labels, template="bar_compare"):
    items = [{"fact_id": key, "label": label} for key, label in labels]
    return schema.normalize_motion_directive({"cuts": [{
        "narration_ko": "리포트에 실린 수치를 봅니다.", "source_facts": [key for key, _ in labels],
        "motion": {"template": template, "slots": (
            items[0] if template == "hook_number" else {"items": items, "intent": "same_period"}
        )},
    }]}, fs, "리포트")


def test_ship_shares_inherit_the_period_from_the_same_chunk():
    common = dict(period="2026년 8월 말", attribution="Clarksons", page=10, chunk="C008")
    fs = sheet([
        fact("volume", "글로벌", 5514, "만 CGT", SHIP_VOLUME, metric="글로벌 선박 발주량", **common),
        fact("china", "중국", 81.1, "%", SHIP_SHARES, metric="선박 수주 점유율", **common),
        fact("korea", "한국", 16.8, "%", SHIP_SHARES, metric="선박 수주 점유율", **common),
    ], {"C008": f"{SHIP_VOLUME} {SHIP_SHARES}"})
    result = normalized(fs, [("china", "중국 시장"), ("korea", "한국")])
    scene = result["cuts"][0]["motion"]
    assert scene["template"] == "bar_compare"
    assert [(row["label"], row["value"]) for row in scene["slots"]["items"]] == [("중국", "81.1%"), ("한국", "16.8%")]
    schema.validate_saved_motion(result, fs)


def test_ess_multiple_values_have_separate_confirmed_comparators():
    common = dict(metric="ESS 배터리 출하량", period="1H26", attribution="SNE리서치", page=2, chunk="C001")
    fs = sheet([
        fact("global", "전세계", 461, "GWh", ESS_SHIPMENTS, comparator=("전년 동기", "+71%"), **common),
        fact("north", "북미", 76, "GWh", ESS_SHIPMENTS, comparator=("전년 동기", "+83%"), **common),
    ], {"C001": ESS_SHIPMENTS})
    result = normalized(fs, [("global", "전세계"), ("north", "북미")])
    scene = result["cuts"][0]["motion"]
    assert scene["template"] == "card_stack"
    assert "461GWh" in scene["slots"]["items"][0]
    assert "76GWh" in scene["slots"]["items"][1]
    schema.validate_saved_motion(result, fs)


@pytest.mark.parametrize(("target", "caption", "amount", "unit", "period", "quote", "chunk_text", "basis", "page"), [
    ("합산", "합산 기업", 13.7, "조원", "2028E", SHIP_PROFIT, SHIP_PROFIT, "broker_estimate", 3),
    ("중국", "중국 시장", -15.9, "%", "2026년 9월 YTD", AUTO_DEMAND, f"{AUTO_DATE}\n{AUTO_DEMAND}", "actual", 5),
])
def test_source_checked_estimate_and_negative_hooks(target, caption, amount, unit, period, quote, chunk_text, basis, page):
    metric = "합산 영업이익" if basis == "broker_estimate" else "전기차 수요 증감률"
    fs = sheet([fact("n", target, amount, unit, quote, metric=metric, period=period,
                     attribution="리포트", page=page, chunk="C1", basis=basis)], {"C1": chunk_text})
    if page == 5:
        # The chart heading provides a page-level period for the adjacent 9월 YTD prose.
        ref = {"chunk_id": "C1", "quote": AUTO_DATE}
        fs["number_facts"][0]["source_refs"].append(ref)
    result = normalized(fs, [("n", caption)], "hook_number")
    scene = result["cuts"][0]["motion"]
    assert scene["template"] == "hook_number"
    assert scene["slots"]["number"] == f"{amount:g}"
    assert scene["slots"]["stamp_title"] == ("실적" if basis == "actual" else "리포트 추정")
    schema.validate_saved_motion(result, fs)


@pytest.mark.parametrize(("quote", "basis", "period", "template", "blocked"), [
    ("현대차 영업이익률 2026년 12.5%로 추정된다, 컨센서스 11.8%와 차이가 난다.", "broker_estimate", "2026F", "hook_number", False),
    ("현대차 영업이익률 2026년 12.5%로 추정된다. 현대차 영업이익률 2026년 기존 추정치는 11.8%였다.", "broker_estimate", "2026F", "hook_number", False),
    ("현대차 영업이익률 2026년 12.5%로 추정된다. 관세가 유지되면 현대차 영업이익률 2026년 9.8%까지 낮아진다.", "broker_estimate", "2026F", "hook_number", False),
    ("현대차 영업이익률 2025년 대비 개선된 12.5%로 추정된다.", "broker_estimate", "2026F", "text_card", False),
    ("현대차 영업이익률 2026년 12.48%로 추정된다.", "broker_estimate", "2026F", "hook_number", False),
    ("현대차 영업이익률 2026년 12.5%를 제시했다.", "actual", "2026년", "text_card", False),
    ("현대차 영업이익률 2026년 12.5%에 이를 것으로 내다봤다.", "actual", "2026년", "text_card", False),
    ("현대차 영업이익률 2026년 12.5%로 추산된다.", "actual", "2026년", "text_card", False),
    ("현대차 영업이익률 2026년 12.5%", "actual", "2026년", "text_card", False),
    ("현대차 영업이익률 2026E 12.5%", "actual", "2026년", "text_card", True),
    ("현대차 영업이익률 2026년 실적 12.8%. 컨센서스는 12.5%였다.", "actual", "2026년", "text_card", True),
])
def test_quote_basis_and_distinct_comparison_claim(quote, basis, period, template, blocked):
    fs = sheet([fact("n", "현대차", 12.5, "%", quote, metric="영업이익률", period=period,
                     page=5, chunk="C1", attribution="리포트", basis=basis, scope="company")], {"C1": quote})
    d = normalized(fs, [("n", "현대차")], "hook_number")
    assert d["cuts"][0]["motion"]["template"] == template
    assert d["header"]["approval_blocked"] is blocked


def test_ship_shares_dont_borrow_the_date_from_another_chunk():
    common = dict(period="2026년 8월 말", attribution="Clarksons", page=10)
    fs = sheet([
        fact("volume", "글로벌", 5514, "만 CGT", SHIP_VOLUME, metric="글로벌 선박 발주량", chunk="A", **common),
        fact("china", "중국", 81.1, "%", SHIP_SHARES, metric="선박 수주 점유율", chunk="B", **common),
    ], {"A": SHIP_VOLUME, "B": SHIP_SHARES})
    d = normalized(fs, [("china", "중국 시장")], "hook_number")
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert not d["header"]["approval_blocked"]


def test_actual_report_forecast_with_korean_period_particle_and_spaced_unit():
    fs = sheet([fact("n", "로봇", 1, "만 대", AUTO_ROBOTS, metric="로봇", period="2028F",
                     page=18, chunk="p18", attribution="삼성증권", basis="broker_estimate")], {"p18": AUTO_ROBOTS})
    d = normalized(fs, [("n", "로봇")], "hook_number")
    scene = d["cuts"][0]["motion"]
    assert scene["template"] == "hook_number"
    assert scene["slots"]["number"] == "1"
    assert scene["slots"]["unit"] == "만 대"


def test_a_located_confirmed_result_with_a_different_value_is_a_conflict_even_if_number_check_failed():
    quote = "현대차 영업이익률 2026년 실적은 18.5%를 기록했다."
    fs = sheet([fact("n", "현대차", 12.5, "%", quote, metric="영업이익률", period="2026년",
                     page=5, chunk="C1", attribution="리포트", scope="company")], {"C1": quote})
    assert fs["number_facts"][0]["validation"]["number_match"] is False
    d = normalized(fs, [("n", "현대차")], "hook_number")
    assert d["header"]["block_reasons"] == ["motion_number_conflict:1"]


@pytest.mark.parametrize(("same_chunk", "expected"), [(True, "hook_number"), (False, "text_card")])
def test_a_continuation_can_inherit_the_subject_and_date_from_its_located_heading(same_chunk, expected):
    heading = "2026년 현대차 영업이익률 실적"
    quote = "동사 영업이익률은 12.5%를 기록했다."
    row = fact("n", "현대차", 12.5, "%", quote, metric="영업이익률", period="2026년",
               page=5, chunk="C1", attribution="리포트", scope="company")
    row["source_refs"].append({"chunk_id": "C1" if same_chunk else "C2", "quote": heading})
    source = {"C1": f"{heading}\n{quote}"} if same_chunk else {"C1": quote, "C2": heading}
    d = normalized(sheet([row], source), [("n", "현대차 기업")], "hook_number")
    assert d["cuts"][0]["motion"]["template"] == expected
    assert not d["header"]["approval_blocked"]


def test_contextual_caption_cannot_take_its_target_from_the_comparator_annotation():
    f = fact("global", "전세계", 461, "GWh", ESS_SHIPMENTS, metric="ESS 배터리 출하량",
             period="1H26", attribution="SNE리서치", page=2, chunk="C001", comparator=("전년 동기", "+71%"))
    f["display"] += " (전년 동기 대비 +71%)"
    fs = sheet([f], {"C001": ESS_SHIPMENTS})
    d = normalized(fs, [("global", "전년")], "hook_number")
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert not d["header"]["approval_blocked"]


@pytest.mark.parametrize(("label", "template"), [
    ("출하량", "text_card"), ("출하량 시장", "text_card"),
    ("ESS 배터리 출하량", "text_card"), ("북미", "hook_number"),
])
def test_shared_citation_needs_the_north_america_subject_in_the_screen_label(label, template):
    fs = sheet([fact("north", "북미", 76, "GWh", ESS_SHIPMENTS, metric="ESS 배터리 출하량",
                     period="1H26", attribution="SNE리서치", page=2, chunk="C001",
                     comparator=("전년 동기", "+83%"))], {"C001": ESS_SHIPMENTS})
    d = normalized(fs, [("north", label)], "hook_number")
    cut = d["cuts"][0]
    assert cut["motion"]["template"] == template
    assert ("76 · GWh" in cut["visual_prompt_ko"]) is (template == "hook_number")
    html = templates.render_scene("s1", template, cut["motion"]["slots"], lambda n: n + 1, 5, cut["motion"]["source"])
    assert ("<b>76</b>" in html) is (template == "hook_number")
    if template == "hook_number":
        assert "북미" in cut["visual_prompt_ko"]
    schema.validate_saved_motion(d, fs)


@pytest.mark.parametrize(("source", "period", "claim", "basis", "template"), [
    ({"date": "2026-11-18"}, "2028년", "12.5%를 기록했다", "actual", "text_card"),
    ("삼성증권 · 2026. 11. 18.", "1Q27", "12.5% 실적", "actual", "text_card"),
    ({"date": "2026-11-18"}, "2027-01", "12.5% 실적", "actual", "text_card"),
    ({"date": "2026-11-18"}, "2026년 11월 말", "12.5% 실적", "actual", "text_card"),
    ("", "2028년", "12.5% 달성 가능", "actual", "text_card"),
    ("삼성증권 · 2026년 11월 18일", "2026년", "12.5%를 기록했다", "actual", "hook_number"),
    ({"date": "2026-11-18"}, "2028E", "12.5%로 추정된다", "broker_estimate", "hook_number"),
])
def test_asof_uses_report_date_and_a_verified_period_in_the_screen(source, period, claim, basis, template):
    quote = f"현대차 영업이익률 {period} {claim}."
    fs = sheet([fact("n", "현대차", 12.5, "%", quote, metric="영업이익률", period=period,
                     page=5, chunk="C1", attribution="삼성증권", basis=basis, scope="company")], {"C1": quote})
    fs["source"] = source
    d = normalized(fs, [("n", "현대차")], "hook_number")
    cut = d["cuts"][0]
    assert cut["motion"]["template"] == template
    assert ("12.5 · %" in cut["visual_prompt_ko"]) is (template == "hook_number")
    html = templates.render_scene("s1", template, cut["motion"]["slots"], lambda n: n + 1, 5, cut["motion"]["source"])
    assert ("<b>12.5</b>" in html) is (template == "hook_number")
    if template == "hook_number":
        assert cut["motion"]["slots"]["stamp_title"] == ("실적" if basis == "actual" else "삼성증권 추정")
    schema.validate_saved_motion(d, fs)


def test_unique_unscoped_metric_can_use_its_own_name_as_the_hook():
    quote = "평균 PER 2025년 실적은 8.2배로 집계됐다."
    fs = sheet([fact("n", "", 8.2, "배", quote, metric="평균 PER", period="2025년",
                     page=8, chunk="C1", attribution="리포트")], {"C1": quote})
    fs["source"] = {"date": "2026-11-18"}
    cut = normalized(fs, [("n", "평균 PER")], "hook_number")["cuts"][0]
    assert cut["motion"]["template"] == "hook_number"
    assert "8.2 · 배" in cut["visual_prompt_ko"]


def test_generate_uses_report_acquisition_as_an_upper_bound_when_publication_date_is_missing(monkeypatch):
    quote = "현대차 영업이익률 2028년 실적 12.5%를 기록했다."
    fs = sheet([fact("n", "현대차", 12.5, "%", quote, metric="영업이익률", period="2028년",
                     page=5, chunk="C1", attribution="리포트", scope="company")], {"C1": quote})
    raw = {"cuts": [{
        "narration_ko": "이익률을 봅니다.", "source_facts": ["n"],
        "motion": {"template": "hook_number", "slots": {"label": "현대차", "fact_id": "n"}},
    }]}
    monkeypatch.setattr(motion_directive, "call_json", lambda **_: raw)
    d = motion_directive.generate({"fact_sheet": fs}, {"collected_at": "2026-11-18T11:07:04+00:00"})
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert "12.5" not in d["cuts"][0]["visual_prompt_ko"]
    schema.validate_saved_motion(d, fs)
