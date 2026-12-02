"""M2 registered patterns from reviewed Hyundai/Tesla used-car evidence."""

import copy
import json
from pathlib import Path

import pytest

from engine import report_evidence
from engine.motion import directive, qualitative, schema, templates

FIXTURES = Path(__file__).parent / "fixtures"
V5 = json.loads((FIXTURES / "motion_usedcar.json").read_text(encoding="utf-8"))
M2 = json.loads((FIXTURES / "motion_usedcar_m2.json").read_text(encoding="utf-8"))


def normalize(fixture):
    return schema.normalize_motion_directive(
        fixture["directive"], fixture["fact_sheet"], fixture["broker"],
        date_bound=fixture["meta"]["date"], financial_reasoning=fixture["financial_reasoning"],
    )


def scene_html(cut):
    m = cut["motion"]
    return templates.render_scene("s1", m["template"], m["slots"], lambda i: i + 1, 5, m["source"])


def test_m2_renderer_uses_reviewed_patterns_and_keeps_every_original_narration():
    out = normalize(M2)
    cuts = out["cuts"]
    assert [c["narration_ko"] for c in cuts] == [c["narration_ko"] for c in V5["directive"]["cuts"]]
    assert [c["motion"]["cue_words"] for c in cuts] == [c["motion"]["cue_words"] for c in V5["directive"]["cuts"]]
    for idx, kind in [(0, "object_hook"), (3, "state_compare"), (4, "ordinal_compare")]:
        cut = cuts[idx]
        assert cut["motion"]["template"] == kind
        assert cut["motion_review"]["proposed"] == kind
        assert cut["motion_review"]["status"] == "accepted"
    hook = scene_html(cuts[0])
    assert "기존 방식 차량의 가치 하락 가능성" in hook and '<strong id="s1-forecast">리포트 전망</strong>' in hook
    assert "p8" in hook
    state = scene_html(cuts[3])
    assert "옵션 선택 시 탑재" in state and "기본 탑재" in state and "상태 예시" in state and "p8" in state
    assert state.count('class="m2-state card') == 2 and state.count('class="m2-chip"') == 2
    assert 'class="m2-state card m2-option"' in state and "10대" not in state
    ordinal = scene_html(cuts[4])
    assert ordinal.count('class="m2-rank card"') == 3
    assert ordinal.index("모델Y") < ordinal.index("EV6") < ordinal.index("아이오닉5")
    assert "77,000km" in ordinal and "카플라이스로그·삼성증권 p9" in ordinal
    assert "리포트 도표의 값 기준 순위" in ordinal
    assert "%" not in cuts[4]["visual_prompt_ko"]
    schema.validate_saved_motion(out, M2["fact_sheet"], M2["financial_reasoning"])


@pytest.mark.parametrize("failure", ["unverified", "extra_slot", "bad_condition", "bad_region", "mismatched_pattern"])
def test_missing_or_mismatched_m2_evidence_records_proposal_and_falls_back(failure):
    fx = copy.deepcopy(M2)
    idx = 4
    proposal = fx["directive"]["cuts"][idx]["motion"]
    if failure == "unverified":
        fx["financial_reasoning"]["units"][2]["steps"][0]["source_refs"][0]["verified"] = False
    if failure == "extra_slot":
        proposal["slots"]["value"] = "999%"
    if failure == "bad_condition":
        fx["fact_sheet"]["number_facts"][0]["value"] = 999
    if failure == "bad_region":
        fx["fact_sheet"]["visual_facts"][2]["slots"]["region"] = "미국"
    if failure == "mismatched_pattern":
        proposal["template"] = "state_compare"
    d = normalize(fx)
    cut = d["cuts"][idx]
    assert cut["motion"]["template"] == "text_card"
    assert cut["motion_review"]["proposed"] == proposal["template"]
    assert cut["motion_review"]["status"] == "fallback"
    assert cut["motion_review"]["reason"].startswith("motion_visual_")
    assert all(text not in cut["visual_prompt_ko"] for text in ("999", "77,000", "EV6"))
    schema.validate_saved_motion(d, fx["fact_sheet"], fx["financial_reasoning"])


def test_m2_generation_wires_reviewed_reasoning_without_using_a_live_model(monkeypatch):
    fx = {**M2, "report_id": "r"}
    approval = qualitative.ApprovedVisualSnapshot("r", qualitative.evidence_digest(
        fx["fact_sheet"], fx["financial_reasoning"],
    ))

    def model(**kwargs):
        for pattern in qualitative.PATTERNS:
            assert pattern in kwargs["system"]
        assert '"source_facts": ["usedcar_order", "num_used_km"]' in kwargs["user"]
        assert "visual_facts" not in kwargs["user"]
        return M2["directive"]

    monkeypatch.setattr(directive, "call_json", model)
    result = directive.generate(fx, {"broker": M2["broker"]}, approved_visual_snapshot=approval)
    assert result["cuts"][3]["motion"]["template"] == "state_compare"
    schema.validate_saved_motion(result, M2["fact_sheet"], M2["financial_reasoning"])


def test_generation_without_server_approval_keeps_v5_prompt_and_cuts(monkeypatch):
    fx = copy.deepcopy(M2)
    fx["script_md"] = "기존 대본을 그대로 전달합니다."
    fx["report_id"] = "r"
    fx["approved_visual_snapshot"] = {
        "report_id": "r",
        "evidence_digest": qualitative.evidence_digest(fx["fact_sheet"], fx["financial_reasoning"]),
    }
    # Match a normal model response and compare every cut with the legacy result.
    monkeypatch.setattr(directive, "call_json", lambda **_: V5["directive"])
    baseline = directive.generate(V5, {"broker": V5["broker"]})

    def model(**kwargs):
        assert "기존 대본을 그대로 전달합니다." in kwargs["user"]
        assert all(name not in kwargs["system"] for name in ("object_hook", "state_compare", "ordinal_compare"))
        assert "visual_facts" not in kwargs["user"]
        return V5["directive"]

    monkeypatch.setattr(directive, "call_json", model)
    result = directive.generate(fx, {"broker": V5["broker"]})
    assert result["cuts"] == baseline["cuts"]


@pytest.mark.parametrize("change", ["missing", "fact", "reasoning", "report", "unbound"])
def test_stale_or_unbound_approval_hides_unavailable_patterns(monkeypatch, change):
    fx = {**copy.deepcopy(M2), "report_id": "r"}
    fs, reasoning = fx["fact_sheet"], fx["financial_reasoning"]
    approval = qualitative.ApprovedVisualSnapshot("r", qualitative.evidence_digest(fs, reasoning))
    if change == "missing":
        fs.pop("visual_facts")
    elif change == "fact":
        fs["visual_facts"][2]["slots"]["items"].reverse()
    elif change in {"reasoning", "unbound"}:
        reasoning["units"][2]["steps"][0]["source_refs"][0]["verified"] = False
        if change == "unbound":
            # Even a matching record cannot override the candidate's source checks.
            approval = qualitative.ApprovedVisualSnapshot("r", qualitative.evidence_digest(fs, reasoning))
    else:
        fx["report_id"] = "elsewhere"

    def model(**kwargs):
        assert "ordinal_compare" not in kwargs["system"]
        assert '"usedcar_order"' not in kwargs["user"]
        assert ("state_compare" in kwargs["system"]) == (change == "unbound")
        return M2["directive"]

    monkeypatch.setattr(directive, "call_json", model)
    result = directive.generate(fx, {"broker": fx["broker"]}, approved_visual_snapshot=approval)
    for actual, original in zip(result["cuts"], M2["directive"]["cuts"]):
        assert actual["narration_ko"] == original["narration_ko"]
    assert result["cuts"][4]["motion"]["template"] == "text_card"
    assert "motion_review" not in result["cuts"][4]


def test_unoffered_model_pattern_keeps_v5_grounded_narration(monkeypatch):
    from engine import report_directive

    fx = copy.deepcopy(V5)
    cut = fx["directive"]["cuts"][0]
    narration = cut["narration_ko"]
    cut["motion"].update(template="object_hook", slots={"fact_id": "invented", "detail": "999조"})
    monkeypatch.setattr(directive, "call_json", lambda **_: fx["directive"])
    monkeypatch.setattr(report_directive.grounding, "attach_report_warning", lambda *args: None)
    result = report_directive.generate(fx, "motion", {"broker": V5["broker"]})
    scene = result["cuts"][0]
    assert scene["narration_ko"] == narration
    assert scene["motion"]["template"] == "text_card"
    assert "999조" not in scene["visual_prompt_ko"]
    assert "motion_review" not in scene


def test_m2_without_reviewed_reasoning_is_saved_as_safe_fallback():
    fx = {**M2, "financial_reasoning": None}
    result = normalize(fx)
    for idx in (0, 3, 4):
        assert result["cuts"][idx]["motion_review"]["status"] == "fallback"
        assert result["cuts"][idx]["motion"]["template"] == "text_card"
    schema.validate_saved_motion(result, fx["fact_sheet"])


@pytest.mark.parametrize("change", ["order", "quote", "verified", "removed"])
def test_worker_rejects_m2_after_current_reasoning_changes(monkeypatch, change):
    from engine import report_db, report_render
    from engine.motion import build

    result = normalize(M2)
    reasoning = copy.deepcopy(M2["financial_reasoning"])
    ref = reasoning["units"][2]["steps"][0]["source_refs"][0]
    if change == "order":
        reasoning["units"].reverse()
    elif change == "quote":
        ref["quote"] += "."
    elif change == "verified":
        ref["verified"] = False
    else:
        reasoning = None
    monkeypatch.setattr(report_db, "get_report_draft", lambda _: {
        "fact_sheet": M2["fact_sheet"], "financial_reasoning": reasoning,
    })
    monkeypatch.setattr(report_db, "get_report_directive", lambda _: {"report_id": "r", **result})
    monkeypatch.setattr(report_db, "update_report_directive_status", lambda *_: None)
    monkeypatch.setattr(report_db, "update_report_render_job", lambda *_, **__: pytest.fail("render job advanced"))
    monkeypatch.setattr(build, "render", lambda *_, **__: pytest.fail("render started"))

    with pytest.raises(ValueError, match="motion_validation_stale_or_blocked"):
        report_render.process_job("job", "directive")


def test_real_p14_employment_grid_waits_for_same_date_and_population():
    quote = "일례로 연간 5백만 대를 판매하는 BYD의 고용 인원은 1백만 명으로, 현대차/기아의 합산 고용 인원 20만 명의 5배이다."
    facts = [{"fact_id": key, "metric": "고용 인원", "unit": "만명", "value": value, "source_page": 14,
              "basis": "actual", "period": "", "scope": "", "source_refs": [{"chunk_id": "C014", "quote": quote}]}
             for key, value in (("byd", 100), ("hyundai_kia", 20))]
    fs = report_evidence.attach_evidence({"number_facts": facts},
        {"text": quote, "chunks": [{"chunk_id": "C014", "text": quote}]})
    raw = {"cuts": [{"narration_ko": "두 기업의 고용을 비교합니다.", "source_facts": ["byd", "hyundai_kia"],
                     "motion": {"template": "icon_ratio", "slots": {"icon": "person",
                         "a": {"label": "BYD", "fact_id": "byd", "count": 5},
                         "b": {"label": "현대차·기아", "fact_id": "hyundai_kia", "count": 1}}}}]}
    d = schema.normalize_motion_directive(raw, fs, "삼성증권")
    assert raw["cuts"][0]["motion"]["template"] == "icon_ratio"
    assert d["cuts"][0]["motion"]["template"] == "text_card"
    assert "motion_bar_unbound:1" in d["header"]["mode_warnings"]
    assert "100만" not in scene_html(d["cuts"][0]) and "5배" not in scene_html(d["cuts"][0])
