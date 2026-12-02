"""모션그래픽(motion) 리포트 엔진 — docs/plans/2026-11-24-motion-graphics-engine.md §3·§8.

렌더(npx·Edge TTS)는 돌리지 않는다. 정규화·숫자 검문·템플릿 HTML·배선(그림 API 0회)만 본다.
실렌더 확인: python -m scripts.motion_preview tests/fixtures/motion_usedcar.json
"""

from __future__ import annotations

import copy
import json
import pathlib

import pytest

from engine import config
from engine.motion import build, schema, templates

FX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "motion_usedcar.json").read_text(encoding="utf-8"))


def _norm(directive=None, fs=None):
    return schema.normalize_motion_directive(directive or FX["directive"], fs or FX["fact_sheet"], FX["broker"])


def test_fixture_normalizes_clean_and_keeps_motion_fields():
    d = _norm()
    assert d["version_type"] == "motion" and d["header"]["mode_warnings"] == []
    assert [c["motion"]["template"] for c in d["cuts"]] == [
        "stamp_card", "card_stack", "scale_tilt", "vs_split", "stamp_card", "cycle3", "stamp_card"]
    assert all(c["scene_kind"] == "motion_graphic" and c["visual_prompt"] == "" for c in d["cuts"])
    assert d["header"]["title_lines"] == ["현대차 중고차가격", "떡락한다구요?"]
    assert d["header"]["cost_plan"]["estimated_total_generation_cost_usd"] == 0.0


def test_source_page_comes_only_from_fact_sheet():
    d = _norm()
    srcs = [c["motion"]["source"] for c in d["cuts"]]
    assert srcs[4] == "자료: 삼성증권 p9"          # number_facts 에 source_page=9
    assert all(s == "자료: 삼성증권" for i, s in enumerate(srcs) if i != 4)   # 쪽수 없는 사실 → 쪽수 안 붙인다


def test_ungrounded_number_turns_cut_into_text_card_without_digits():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][3]["motion"]["slots"]["left"]["value"] = "99조"   # Fact Sheet 에 없는 숫자
    d = _norm(raw)
    c = d["cuts"][3]
    assert c["motion"]["template"] == "text_card"
    assert "motion_bar_unbound:4" in d["header"]["mode_warnings"]
    assert not any(ch.isdigit() for ch in json.dumps(c["motion"]["slots"], ensure_ascii=False))


def test_number_with_matching_unit_passes():
    assert schema.number_gate({"subtitle": "주행 7.7만km"}, [FX["fact_sheet"]["number_facts"][0]]) == []
    assert schema.number_gate({"v": "7.7%"}, [FX["fact_sheet"]["number_facts"][0]]) == ["7.7%"]


def test_layout_position_is_not_a_number_but_bar_height_is():
    assert schema.number_gate({"highlight": 0, "icon": "car"}, []) == []
    assert schema.number_gate({"items": [{"label": "A", "rel": 10.2}]}, []) == ["10.2"]   # 막대 높이는 양이다


# ── 코덱스 코드 리뷰(2026-11-24) 회귀 ──
_F = [{"display": "매출 15조원, 증가율 -15.9%, 주행 7.7만km"}]


def test_exact_tokens_not_substrings():
    assert schema.number_gate({"v": "5조"}, _F) == ["5조"]            # '15조' 안의 '5조' 가 아니다
    assert schema.number_gate({"v": "15조원"}, _F) == []
    assert schema.number_gate({"v": "7.7만달러"}, _F) != []          # 근거는 7.7만km


def test_screen_sign_is_strict_but_speech_is_not():
    assert schema.number_gate({"v": "15.9%"}, _F) == ["15.9%"]
    assert schema.number_gate({"v": "-15.9%"}, _F) == []
    assert schema.number_gate("판매가 15.9% 줄었어요.", _F, strict_sign=False) == []


def test_korean_spoken_amounts_match_fact_notation():
    f = [{"display": "SDC 1.1조원, 2027~2028년 타이트, 영업이익 100조원"}]
    assert schema.number_gate("디스플레이는 1조 1천억 원 흑자예요.", f, strict_sign=False) == []
    assert schema.number_gate("2027년부터 2028년까지 빠듯해요.", f, strict_sign=False) == []
    assert schema.number_gate("한 분기에 100조 원을 번다.", f, strict_sign=False) == []


def test_ungrounded_number_sentence_is_removed_from_narration():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][2]["narration_ko"] = "그런데 앞으로는 기준이 바뀐다고 봅니다. 중고값이 99조 원 줄어요. 자율주행이 업데이트로 좋아지는 차냐, 아니냐로요."
    d = _norm(raw)
    assert "99" not in d["cuts"][2]["narration_ko"]
    assert any(w.startswith("motion_narration_number_dropped:3") for w in d["header"]["mode_warnings"])


def test_icon_counts_come_from_values_not_llm():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0]["source_facts"] = ["byd", "hyundai"]
    facts = [dict(fact_id=key, metric="고용", unit="만명", period="2026", scope="company",
                  basis="actual", value=value, source_page=14, source_refs=[
                      {"chunk_id": "p14", "quote": f"{label} 고용 2026년 실적 {value}만명"},
                  ], validation={"number_match": True, "quote_supports_claim": True})
             for key, label, value in (("byd", "BYD", 100), ("hyundai", "현대차·기아", 20))]
    fs = dict(FX["fact_sheet"], number_facts=facts)
    raw["cuts"][0]["motion"] = {"template": "icon_ratio", "cue_words": [],
                                "slots": {"a": {"label": "BYD", "fact_id": "byd", "count": 10},
                                          "b": {"label": "현대차·기아", "fact_id": "hyundai", "count": 1}}}
    raw["cuts"][0]["narration_ko"] = "직원 수를 비교해 봅니다."
    c = _norm(raw, fs)["cuts"][0]
    assert c["motion"]["template"] == "icon_ratio"
    assert (c["motion"]["slots"]["a"]["count"], c["motion"]["slots"]["b"]["count"]) == (5, 1)


def test_icon_ratio_without_values_falls_back():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0]["motion"] = {"template": "icon_ratio", "slots": {"a": {"label": "A", "count": 10}, "b": {"label": "B", "count": 1}}}
    d = _norm(raw)
    assert d["cuts"][0]["motion"]["template"] == "text_card"


# ── 독립 검사(페이블, 2026-11-24) 회귀 ──
_G = [{"display": "74.5조 투자", "source_page": 9, "period": "2027E", "validation": {"matches": 3}}]


def test_split_number_and_unit_are_checked_together():
    assert schema.number_gate({"number": "74.5", "unit": "억"}, _G) == ["74.5억"]
    assert schema.number_gate({"number": "74.5", "unit": "조"}, _G) == []


def test_page_period_validation_are_not_evidence():
    assert schema.number_gate({"number": "9", "unit": "조"}, _G) == ["9조"]
    assert schema.number_gate({"number": "2027", "unit": "조"}, _G) == ["2027조"]


def test_unknown_unit_on_screen_is_a_unit():
    assert schema.number_gate({"v": "74.5곳"}, _G) == ["74.5곳"]


def test_bar_without_values_falls_back():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0]["motion"] = {"template": "bar_compare", "slots": {"items": [{"label": "a", "rel": 3}, {"label": "b", "rel": 9}]}}
    d = _norm(raw)
    assert d["cuts"][0]["motion"]["template"] == "text_card"


def test_title_numbers_are_checked():
    raw = copy.deepcopy(FX["directive"])
    raw["header"] = {"title_lines": ["999조 시장", "정말?"], "hook_ko": "999조 시장, 정말?"}
    h = _norm(raw)["header"]
    assert h["title_lines"] == ["시장", "정말?"] and "999" not in h["hook_ko"]
    assert any(w.startswith("motion_title_number_dropped") for w in h["mode_warnings"])


# ── 독립 재검사(2026-11-24) 회귀 ──
def test_amount_glued_to_korean_is_still_a_number():
    assert schema.number_gate({"v": "약999조"}, _G) == ["999조"]
    assert schema.number_gate({"v": "총999조원"}, _G) == ["999조"]
    assert schema.number_gate("시장은 무려999조다.", _G, strict_sign=False) == ["999조"]


def test_model_names_pass_when_the_evidence_has_them():
    ev = [{"display": "EV6·HBM4·LPDDR5X·Level2+ 탑재, EV6대비 30% 증가"}]
    for s in ("EV6·HBM4·Level2+", "LPDDR5X 양산", "EV6대비 낫다", "EV6 대비 30% 증가"):
        assert schema.number_gate({"v": s}, ev) == [], s


def test_numbers_after_english_are_always_checked():
    # 독립 재검사 ❌C(두 번): 영문 앞 글자로 근거 없는 숫자가 검문을 비켜 갔다 → 예외를 없앴다.
    for s in ("PER12배", "ROE99%", "PER12 배", "PBR0.8", "ROE99퍼센트", "PER12％", "PER12곳"):
        assert schema.number_gate({"v": s}, _G), s
    assert schema.number_gate("ROE15.2로 높다.", _G, strict_sign=False)
    assert schema.number_gate({"v": "30퍼센트"}, [{"display": "30% 증가"}]) == []


def test_number_right_after_a_period_is_checked_but_decimals_are_not_split():
    for s in ("늘었다.999조 시장", "무려...999조", ".8배", "p.999"):
        assert schema.number_gate({"v": s}, _G), s
    assert schema.number_gate({"v": "74.5조"}, _G) == []  # 소수 중간 숫자는 따로 잡지 않는다


def test_percent_point_is_not_percent():
    assert schema.number_gate({"v": "15퍼센트포인트"}, [{"display": "15% 증가"}])
    assert schema.number_gate({"v": "15%포인트"}, [{"display": "15%p 상승"}]) == []


def test_title_unknown_unit_number_is_removed_with_its_unit():
    w: list = []
    assert schema._scrub_title("999곳 시장", _G, w) == "시장" and w


def test_same_text_as_evidence_passes_even_with_unlisted_units():
    f = [{"display": "거점 12곳, 점유율 3위, 2차전지 5GWh, 2027E"}]
    assert schema.number_gate({"a": "12곳", "b": "3위", "c": "2차전지", "d": "5GWh", "e": "2027E"}, f) == []


def test_bar_with_mixed_units_falls_back():
    fs = dict(FX["fact_sheet"], e="매출 15조, 성장률 30%")
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0]["source_facts"] = ["e"]
    raw["cuts"][0]["narration_ko"] = "비교해 봅니다."
    raw["cuts"][0]["motion"] = {"template": "bar_compare", "slots": {"items": [{"label": "a", "value": "15조"}, {"label": "b", "value": "30%"}]}}
    assert _norm(raw, fs)["cuts"][0]["motion"]["template"] == "text_card"


def _chart_input(intent="same_period", **second_changes):
    base = {"metric": "성장률", "unit": "%", "period": "2026년", "scope": "market",
            "basis": "actual", "attribution": "삼성증권", "source_page": 9}
    facts = [dict(base, fact_id="num_a", value=-15.9, display="한국 성장률 -15.9%"),
             dict(base, fact_id="num_b", value=0, display="미국 성장률 0%")]
    facts[1].update(second_changes)
    for fact, label in zip(facts, ("한국", "미국")):
        comparator = fact.get("comparator") or {}
        basis = "실적" if fact["basis"] == "actual" else "추정"
        fact["source_refs"] = [{"chunk_id": "source_chunk", "quote":
                                f"{label} {fact['metric']} {fact['period']} {basis} {fact['value']}{fact['unit']} "
                                f"{comparator.get('basis', '')} {comparator.get('value', '')}"}]
        fact["validation"] = {"number_match": True, "quote_supports_claim": True}
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0].update(narration_ko="두 시장 수치를 봅니다.", source_facts=["num_a", "num_b"],
                         motion={"template": "bar_compare", "slots": {
                             "intent": intent, "title": "확정 실적",
                             "items": [{"fact_id": "num_a", "label": "한국", "value": "-15.9%"},
                                       {"fact_id": "num_b", "label": "미국", "value": "0%"}]}})
    return raw, dict(FX["fact_sheet"], number_facts=facts)


@pytest.mark.parametrize("change", [
    {"metric": "점유율"}, {"period": "2027년"}, {"scope": "company"},
    {"basis": "broker_estimate"}, {"comparator": {"basis": "전년 동기"}},
])
def test_bound_bars_with_incompatible_dimensions_lose_shared_axis(change):
    raw, fs = _chart_input(**change)
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["template"] == "card_stack"
    assert any(w.startswith("motion_bar_incompatible:") for w in d["header"]["mode_warnings"])


@pytest.mark.parametrize("change", [{"source_page": None}, {"fact_id": "num_unknown"}])
def test_ambiguous_chart_evidence_allows_only_safe_fallback(change):
    raw, fs = _chart_input(**change)
    d = _norm(raw, fs)
    assert not d["header"]["approval_blocked"]
    assert d["cuts"][0]["motion"]["template"] == "text_card"


def test_forecast_chart_uses_verified_values_and_qualifies_estimate():
    raw, fs = _chart_input()
    for fact in fs["number_facts"]:
        fact["basis"] = "broker_estimate"
    raw["cuts"][0]["motion"]["slots"]["items"][0]["value"] = "999%"
    d = _norm(raw, fs)
    m = d["cuts"][0]["motion"]
    assert m["template"] == "bar_compare"
    assert m["slots"]["items"][0]["value"] == "-15.9%"
    assert m["slots"]["items"][0]["basis_label"] == "삼성증권 추정"
    assert "확정 실적" not in str(m)


def test_bound_chart_accepts_decline_wording_and_equivalent_annual_period():
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = "한국 성장률 2026 전년 대비 15.9% 감소"
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["value"] == "-15.9%"
    schema.validate_saved_motion(d, fs)


def test_chart_preserves_explicit_month_ytd_in_each_quote():
    period = "2026년 9월 YTD"
    raw, fs = _chart_input(period=period)
    fact = fs["number_facts"][0]
    fact.update(period=period, source_refs=[{
        "chunk_id": "c5", "quote": f"한국 성장률 {period} 실적 -15.9%",
    }])
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["period"] == period
    schema.validate_saved_motion(d, fs)


def test_chart_accepts_opm_alias_and_annual_forecast_wording():
    raw, fs = _chart_input()
    for fact, label in zip(fs["number_facts"], ("한국", "미국")):
        fact.update(metric="영업이익률", period="2026F", basis="broker_estimate")
        fact["source_refs"][0]["quote"] = f"{label} OPM 2026년 전망 {fact['value']}%"
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["basis_label"] == "삼성증권 추정"
    schema.validate_saved_motion(d, fs)


@pytest.mark.parametrize("quote", [
    "한국 성장률 2026년 전년 대비 15.9% 증가",
    "한국 성장률 2027년 전년 대비 15.9% 감소",
    "한국 성장률 2026년 1분기 전년 대비 15.9% 감소",
    "한국 성장률 1Q2026 전년 대비 15.9% 감소",
    "미국 성장률 2026년 전년 대비 15.9% 감소",
    "한국 성장률 2026년 전년 대비 15.9% 증가. 다른 값은 12% 감소",
])
def test_verified_but_conflicting_quote_does_not_bind(quote):
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = quote
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert "motion_number_conflict:1" in d["header"]["block_reasons"]


@pytest.mark.parametrize("wording", [
    "2026년 한국 성장률은 전년 대비 15.9%나 감소했다",
    "한국 성장률 2026년 마이너스 15.9%",
])
def test_local_decline_wording_binds_negative_amount(wording):
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = wording
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["value"] == "-15.9%"
    schema.validate_saved_motion(d, fs)


@pytest.mark.parametrize("quote", [
    "2026년 성장률은 전년 대비 15.9% 감소",
    "북한국 성장률 2026년 전년 대비 15.9% 감소",
    "한국과 미국의 2026년 성장률은 각각 -15.9%, 0%",
    "한국 성장률 2026년 15.9%",
    "한국 성장률 2026년 15.9%로 감소",
    "한국 성장률 2026년 15.9% 감소할 전망",
    "한국 성장률 2026년 전년 대비 15.9% 감소, 하반기 전망치",
    "한국 성장률 2026년 전년 대비 15.9% 감소 목표",
    "한국 성장률 2026년 전년 대비 15.9% 증가, 다른 값 12% 감소",
    "한국 성장률 2025~2026년 15.9% 감소",
    "한국 성장률은 20.1조원 비교 대상이고 -15.9%를 기록했다",
    "한국 성장률 2026년 15.9% 감소하지 않았다",
])
def test_incomplete_or_ambiguous_quote_can_approve_only_safe_fallback(quote):
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = quote
    raw["cuts"][0]["narration_ko"] = "한국 성장률은 -15.9%를 달성했습니다."
    d = _norm(raw, fs)
    cut = d["cuts"][0]
    assert cut["motion"]["template"] == "text_card"
    assert not any(ch.isdigit() for ch in cut["narration_ko"])
    assert "달성" not in cut["narration_ko"]
    assert "motion_bar_unbound:1" in d["header"]["mode_warnings"]
    schema.validate_saved_motion(d, fs)


def test_unknown_row_cannot_hide_explicit_conflict_in_another_row():
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = "2026년 성장률은 15.9% 감소"
    fs["number_facts"][1]["source_refs"][0]["quote"] = "미국 성장률 2026년 실적 12%"
    assert "motion_number_conflict:1" in _norm(raw, fs)["header"]["block_reasons"]


def test_actual_can_bind_from_an_independent_actual_quote():
    raw, fs = _chart_input()
    fact = fs["number_facts"][0]
    fact["source_refs"][0]["quote"] = (
        "한국 성장률 2026년 전년 대비 15.9% 감소할 전망. 한국 성장률 2026년 실적은 -15.9%를 기록했다."
    )
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["basis_label"] == "실적"
    schema.validate_saved_motion(d, fs)


def test_hook_with_subject_missing_uses_safe_card_and_anchored_loss_binds():
    raw, fs = _chart_input()
    fact = fs["number_facts"][0]
    fact.update(unit="조원", value=-1.2, metric="영업이익", scope="company",
                source_refs=[{"chunk_id": "c5", "quote": "2026년 영업이익 적자 1.2조원"}])
    raw["cuts"][0]["motion"] = {"template": "hook_number", "slots": {"fact_id": "num_a", "label": "현대차"}}
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    schema.validate_saved_motion(d, fs)
    fact["source_refs"][0]["quote"] = "현대차 2026년 영업이익 적자 1.2조원"
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["number"] == "-1.2"
    schema.validate_saved_motion(d, fs)


def test_quarterly_estimate_uses_basis_and_actual_conflicts_with_estimate_period():
    raw, fs = _chart_input(period="1Q26E", basis="broker_estimate")
    fact = fs["number_facts"][0]
    fact.update(period="1Q26", basis="broker_estimate")
    fact["source_refs"][0]["quote"] = "한국 성장률 1Q26E -15.9%"
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["slots"]["items"][0]["basis_label"] == "삼성증권 추정"
    fact["basis"] = "actual"
    assert "motion_number_conflict:1" in _norm(raw, fs)["header"]["block_reasons"]


def test_numeric_vs_split_uses_independent_condition_cards():
    raw, fs = _chart_input(period="2027E", basis="broker_estimate")
    items = raw["cuts"][0]["motion"]["slots"]["items"]
    raw["cuts"][0]["motion"] = {"template": "vs_split", "slots": {
        "title": "모두 실적", "left": items[0], "right": items[1],
    }}
    d = _norm(raw, fs)
    c = d["cuts"][0]
    assert c["motion"]["template"] == "card_stack"
    assert "2027E · 삼성증권 추정" in c["motion"]["slots"]["items"][1]
    assert "모두 실적" not in str(c["motion"])
    assert "대체" in c["visual_prompt_ko"]
    schema.validate_saved_motion(d, fs)


def test_missing_basis_or_reference_removes_numeric_claim_without_blocking_safe_cut():
    raw, fs = _chart_input(basis="")
    raw["cuts"][0]["narration_ko"] = "한국 성장률은 -15.9%입니다."
    d = _norm(raw, fs)
    c = d["cuts"][0]
    assert c["motion"]["template"] == "text_card"
    assert "15.9" not in c["narration_ko"]
    schema.validate_saved_motion(d, fs)


def test_ambiguous_multi_value_quote_falls_back_without_locking_directive():
    raw, fs = _chart_input()
    fs["number_facts"][0]["source_refs"][0]["quote"] = "한국 성장률 2026년 -15.9% 7.8%"
    d = _norm(raw, fs)
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert "motion_bar_unbound:1" in d["header"]["mode_warnings"]
    schema.validate_saved_motion(d, fs)


def test_trend_requires_order_and_keeps_actual_forecast_transition():
    raw, fs = _chart_input(intent="trend")
    for i, (period, basis) in enumerate((("2025A", "actual"), ("2027E", "broker_estimate"))):
        item = raw["cuts"][0]["motion"]["slots"]["items"][i]
        item["label"] = "한국"
        fact = fs["number_facts"][i]
        fact.update(period=period, basis=basis)
        if basis == "actual":
            fact["attribution"] = ""
        fact["source_refs"][0]["quote"] = f"한국 성장률 {period} {fact['value']}%"
    m = _norm(raw, fs)["cuts"][0]["motion"]
    assert m["template"] == "bar_compare"
    assert [(i["period"], i["basis_label"]) for i in m["slots"]["items"]] == [
        ("2025A", "실적"), ("2027E", "삼성증권 추정")
    ]
    raw["cuts"][0]["motion"]["slots"]["items"].reverse()
    assert _norm(raw, fs)["cuts"][0]["motion"]["template"] == "card_stack"


def test_bound_chart_cannot_restate_value_with_wrong_direction_in_narration():
    raw, fs = _chart_input()
    raw["cuts"][0]["narration_ko"] = "한국은 15.9% 증가했습니다."
    cut = _norm(raw, fs)["cuts"][0]
    assert cut["motion"]["slots"]["items"][0]["value"] == "-15.9%"
    assert "증가" not in cut["narration_ko"]


def test_hook_does_not_print_ambiguous_or_unpaged_value():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0].update(source_facts=["num_used_km"], narration_ko="주행 기준을 봅니다.",
                         motion={"template": "hook_number", "slots": {"fact_id": "num_used_km", "label": "한국"}})
    fs = copy.deepcopy(FX["fact_sheet"])
    fact = fs["number_facts"][0]
    fact.update(period="2026", scope="market", basis="actual", source_refs=[
        {"chunk_id": "p9", "quote": "한국 주행거리 2026년 7.7만km를 기록했다."},
    ], validation={"number_match": True, "quote_supports_claim": True})
    assert _norm(raw, fs)["cuts"][0]["motion"]["template"] == "hook_number"
    fs["number_facts"][0]["source_page"] = None
    cut = _norm(raw, fs)["cuts"][0]["motion"]
    assert cut["template"] == "text_card" and cut["source"] == "자료: 삼성증권"
    fs["number_facts"][0]["source_page"] = 9
    fs["number_facts"].append(dict(fs["number_facts"][0], source_page=10))
    assert _norm(raw, fs)["cuts"][0]["motion"]["template"] == "text_card"


def test_signed_bars_descend_from_zero_without_fabricating_zero_height():
    _, body, _ = templates.bar_compare("s1", {"items": [{"value": "−15.9%"}, {"value": "0%"}]},
                                       lambda _: 1.0, 5.0)
    import re
    zero = int(re.search(r'id="s1-base"[^>]*style="top:(\d+)px', body)[1])
    negative = re.search(r'id="s1-b0"[^>]*top:(\d+)px;height:(\d+)px', body)
    assert int(negative[1]) == zero and int(negative[2]) > 0
    assert 'id="s1-b1"' not in body


def test_report_cashflow_and_net_cash_do_not_share_axis():
    # Samsung auto outlook p17. Both amounts are in KRW billions, but the
    # full-year cashflow and quarterly closing balance measure different things.
    raw, fs = _chart_input()
    for fact, label, value, metric, period in zip(
        fs["number_facts"], ("2025년", "3Q26"), (-877, 36543), ("순현금흐름", "순현금"), ("2025년", "3Q26"),
    ):
        fact.update(value=value, unit="십억원", metric=metric, period=period, source_page=17,
                    source_refs=[{"chunk_id": "p17", "quote": f"{label} 실적 {metric} {value}십억원"}])
    for item, label in zip(raw["cuts"][0]["motion"]["slots"]["items"], ("2025년", "3Q26")):
        item["label"] = label
    out = _norm(raw, fs)["cuts"][0]["motion"]
    assert out["template"] == "card_stack"
    assert "-877십억원" in out["slots"]["items"][0]
    assert "36543십억원" in out["slots"]["items"][1]


def test_motion_render_filters_child_environment(monkeypatch, tmp_path):
    from subprocess import CompletedProcess
    from engine import drinks_render

    proj = tmp_path / "motion_proj"
    proj.mkdir()
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "test-sentinel")
    monkeypatch.setenv("OPENAI_API_KEY", "test-sentinel")
    monkeypatch.setenv("SENTRY_DSN", "test-sentinel")
    monkeypatch.setattr(build, "build_project", lambda *_: dict(total_sec=1, cut_map=[], warnings=[]))
    probe = {"width": config.RENDER_WIDTH, "height": config.RENDER_HEIGHT,
             "fps": config.RENDER_FPS, "audio_streams": 1, "duration_sec": 1}
    monkeypatch.setattr(drinks_render, "_probe", lambda _: probe)

    def run(argv, **kw):
        if "render" in argv:
            assert kw.get("env") is not None
            assert not {"SUPABASE_SERVICE_KEY", "OPENAI_API_KEY", "SENTRY_DSN"} & kw["env"].keys()
            assert kw["env"]["HYPERFRAMES_NO_TELEMETRY"] == "1"
            (proj / "raw.mp4").touch()
        else:
            pathlib.Path(argv[-1]).write_bytes(b"validated")
        return CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(build, "_run", run)
    out = pathlib.Path(build.render({}, str(tmp_path), {})["mp4"])
    assert out.read_bytes() == b"validated"
    probe["audio_streams"] = 0
    with pytest.raises(build.hf_render.HfRenderError, match="소리가 없습니다"):
        build.render({}, str(tmp_path), {})
    assert out.read_bytes() == b"validated"


def test_saved_motion_refuses_edited_cut_or_changed_fact_sheet():
    d = _norm()
    schema.validate_saved_motion(d, FX["fact_sheet"])
    with pytest.raises(ValueError, match="motion_validation_stale_or_blocked"):
        schema.validate_saved_motion(d, dict(FX["fact_sheet"], opinion="수정"))
    d["cuts"][0]["narration_ko"] = "매출은 999조입니다."
    with pytest.raises(ValueError, match="motion_validation_stale_or_blocked"):
        schema.validate_saved_motion(d, FX["fact_sheet"])
    del d["header"]["motion_validation"]
    with pytest.raises(ValueError, match="motion_validation_stale_or_blocked"):
        schema.validate_saved_motion(d, FX["fact_sheet"])


def test_approval_screen_gets_a_korean_screen_summary():
    c = _norm()["cuts"][3]
    assert c["visual_prompt_ko"].startswith("[좌우 비교]") and "옵션 차만" in c["visual_prompt_ko"]


def test_unresolved_key_and_unknown_template_and_cue_warnings():
    raw = copy.deepcopy(FX["directive"])
    raw["cuts"][0]["source_facts"] = ["nope[9]"]
    raw["cuts"][1]["motion"]["template"] = "spinning_globe"
    raw["cuts"][2]["motion"]["cue_words"] = ["없는낱말"]
    d = _norm(raw)
    w = " ".join(d["header"]["mode_warnings"])
    assert "motion_fact_key_unresolved:1:nope[9]" in w
    assert "motion_unknown_template:2:spinning_globe" in w
    assert "motion_cue_not_in_narration:3:없는낱말" in w
    assert d["cuts"][1]["motion"]["template"] == "text_card"
    assert d["cuts"][2]["motion"]["cue_words"] == []


def test_every_template_renders_registered_timeline_and_escapes_text():
    for name in templates.TEMPLATES:
        html = templates.render_scene("s1", name, {"title": "<b>x</b>", "items": ["<u>y</u>"], "nodes": ["a", "b", "c"]},
                                      lambda n: 1.0 + n, 6.0, "자료: X")
        assert 'window.__timelines["s1"]' in html and 'data-composition-id="s1"' in html
        assert "<b>x</b>" not in html and "<u>y</u>" not in html


def test_end_card_is_fixed_from_meta():
    html = templates.end_card("s9", FX["meta"])
    assert "투자 권유 아님" in html and "자세한 내용은 리포트 원문을 확인하세요" in html
    assert FX["meta"]["title"] in html


def test_caption_chunks_keep_keyword_and_cap_length():
    ch = build.caption_chunks("그래서 업종 의견은 중립으로 낮췄습니다, 다만 1조 4천억 매출 추정이에요.", keep="1조 4천억")
    assert any("1조 4천억" in c for c in ch)
    assert all(len(c.replace(" ", "").replace(" ", "")) <= config.MOTION_CAPTION_MAX_CHARS + 10 for c in ch)


def test_char_to_time_is_monotonic_within_speech():
    spans = [(0.0, 1.0), (1.5, 3.0)]
    ts = [build.char_to_time(spans, f / 10) for f in range(11)]
    assert ts == sorted(ts) and ts[0] == 0.0 and ts[-1] == 3.0


def test_render_rejects_english():
    with pytest.raises(ValueError):
        build.render(_norm(), "x", FX["meta"], lang="en")


def test_tts_failure_raises_instead_of_silence(monkeypatch, tmp_path):
    import edge_tts

    class Boom:
        def __init__(self, *a, **k):
            pass

        async def save(self, path):
            raise RuntimeError("NoAudioReceived")

    monkeypatch.setattr(edge_tts, "Communicate", Boom)
    with pytest.raises(RuntimeError, match="모션 TTS 실패"):
        build._tts("안녕", str(tmp_path / "a.mp3"))


def test_report_directive_routes_motion_without_picture_pipeline(monkeypatch):
    from engine import report_directive
    from engine.motion import directive as md

    monkeypatch.setattr(report_directive, "_generate_with_retry",
                        lambda *a, **k: pytest.fail("모션이 그림 정규화로 갔다"))
    monkeypatch.setattr(md, "call_json", lambda **k: FX["directive"])
    monkeypatch.setattr(report_directive.grounding, "attach_report_warning", lambda *a: None)
    d = report_directive.generate({"fact_sheet": FX["fact_sheet"], "script_md": "x"}, "motion", {"broker": "삼성증권"})
    assert d["version_type"] == "motion" and len(d["cuts"]) == 7
    assert "warning_summary" in d["header"]


def test_requested_versions_accepts_motion(monkeypatch):
    from engine import report_draft
    monkeypatch.setattr(config, "DRAFT_CHAINS_DIRECTIVE", True)
    assert report_draft.requested_versions({"version_types": ["motion", "photo", "bogus"]}) == ["motion", "photo"]


def test_motion_render_job_uses_no_image_or_video_api(monkeypatch, tmp_path):
    from engine import render, report_db, report_render
    from engine.motion import build as mb

    mp4 = tmp_path / "final.mp4"
    mp4.write_bytes(b"x")
    calls: dict = {"jobs": [], "dir": []}
    fact_sheet = dict(FX["fact_sheet"], source="B · A · 2026.11.18")
    d = _norm(fs=fact_sheet)
    d.update({"id": "d1", "report_id": "r1"})
    monkeypatch.setattr(report_db, "get_report_directive", lambda _id: d)
    monkeypatch.setattr(report_db, "get_report", lambda _id: {"title": "T", "broker": "B", "analyst": "A"})
    monkeypatch.setattr(report_db, "get_report_draft", lambda _id: {"fact_sheet": fact_sheet})
    monkeypatch.setattr(report_db, "update_report_directive_status", lambda i, s: calls["dir"].append(s))
    monkeypatch.setattr(report_db, "update_report_render_job", lambda i, **k: calls["jobs"].append(k))
    monkeypatch.setattr(report_db, "upload_render", lambda p, dest: "https://x/" + dest)
    monkeypatch.setattr(render, "_render_cut_clips", lambda *a, **k: pytest.fail("그림 렌더 경로를 탔다"))
    monkeypatch.setattr(report_render.render_qa, "run_qa", lambda p: {"passed": True, "hard_fail": [], "warnings": []})
    seen = {}

    def fake_render(directive, work_dir, meta, lang="ko"):
        seen["meta"] = meta
        return {"mp4": str(mp4), "total_sec": 60.0, "cut_map": [], "warnings": []}

    monkeypatch.setattr(mb, "render", fake_render)
    url = report_render.process_job("j1", "d1", "ko")
    assert url.endswith("report/d1/j1_ko.mp4")
    assert calls["jobs"][-1]["status"] == "done" and calls["jobs"][-1]["cost_estimate"] == 0.0
    assert calls["dir"] == ["rendering", "rendered"]
    assert seen["meta"] == {"title": "T", "date": "B · A · 2026.11.18", "broker": "", "analyst": ""}
    seen.clear()
    fact_sheet["opinion"] = "승인 뒤 변경"
    with pytest.raises(ValueError, match="motion_validation_stale_or_blocked"):
        report_render.process_job("j2", "d1", "ko")
    assert seen == {}
