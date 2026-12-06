"""하나 박사 대화형 지시서(D1) — docs/plans/2026-12-05-template-engine-dialogue-default.md §2-2·2-3·2-6.

LLM·TTS·렌더를 부르지 않는다. 정답 샘플은 손작업 편 assets/templates/haru-shorts/tools/episodes/report_eugene_3q26.py.
"""

from __future__ import annotations

import ast
import copy
import json
import pathlib
import sys

import pytest

from engine import config
from engine.motion import build, directive, schema
from scripts import motion_preview

ROOT = pathlib.Path(__file__).resolve().parents[1]
PATH = ROOT / "tests" / "fixtures" / "motion_haru_eugene.json"
FX = json.loads(PATH.read_text(encoding="utf-8"))
EPISODE = ROOT / "assets" / "templates" / "haru-shorts" / "tools" / "episodes" / "report_eugene_3q26.py"


def _norm(raw=None, fs=None):
    return schema.normalize_motion_directive(raw or FX["directive"], fs or FX["fact_sheet"], FX["broker"],
                                             form=config.MOTION_FORM_HARU)


def _raw():
    return copy.deepcopy(FX["directive"])


def _episode(name):
    """손작업 편은 import 하면 틀 모듈을 건드린다 — 원본 파일에서 값만 읽는다."""
    tree = ast.parse(EPISODE.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            if name == "R1":
                kw = {k.arg: k.value for k in node.value.keywords}
                return ast.literal_eval(kw["lines"])
            return ast.literal_eval(node.value)
    raise AssertionError(name)


# ── AC1 정답 샘플 ──
def test_answer_sample_keeps_lines_speakers_numbers_without_warnings():
    d = _norm()
    assert d["header"]["mode_warnings"] == [] and not d["header"]["approval_blocked"]
    got = [(x["who"], x["text"]) for c in d["cuts"] for x in c["lines"]]
    assert got == [({"T": "host", "H": "guest"}[ln[0]], ln[1]) for ln in _episode("R1")]
    assert all(c["narration_ko"] == " ".join(x["text"] for x in c["lines"]) for c in d["cuts"])
    assert d["header"]["form"] == "haru" and schema.is_haru(d)
    assert [c["motion"]["source"].removeprefix("자료: 유진투자증권").strip() for c in d["cuts"]] == [
        "p14", "p5", "p4", "p5", "p8", "p10", "p14", "", ""]   # 쪽수는 편에 근거가 있는 것만


def test_answer_sample_cover_matches_hand_made_cover():
    cv = _norm()["header"]["cover"]
    assert cv["title_lines"] == ["이익은 역대급인데", "외국인은 224조 던졌다"]
    assert cv["subtitle"] == "개인은 100조 샀다 · 누가 맞을까?" and cv["sticker"] == "그런데 주가는 역사적 저점"
    ch = cv["chart"]
    assert [(s["label"], s["value"]) for s in ch["series"]] == [(f"3Q{y}", f"{v}십억원") for y, v in _episode("Q3_OP")]
    assert (ch["callout"], ch["badge"], ch["highlight"]) == ("271조 →", "+221%", 4)
    assert cv["source"] == "자료: 유진투자증권 p5·p8·p10"


# ── AC2 대사 한 줄 단위 검문 ──
def test_only_the_ungrounded_line_is_dropped_including_guest_lines():
    raw = _raw()
    raw["cuts"][0]["lines"][0]["text"] = "999%나 올랐대. 맞아?"          # 궁금이 줄도 검문
    d = _norm(raw)
    assert [x["who"] for x in d["cuts"][0]["lines"]] == ["host"] and "999" not in d["cuts"][0]["narration_ko"]
    assert "motion_line_number_dropped:1:999%" in d["header"]["mode_warnings"]


def test_cut_without_any_line_is_dropped_but_guest_only_cut_is_kept():
    raw = _raw()
    for ln in raw["cuts"][0]["lines"]:
        ln["text"] = "999조야."
    raw["cuts"][1]["lines"][1]["text"] = "888조야."                      # 궁금이 질문만 남는다
    d = _norm(raw)
    w = d["header"]["mode_warnings"]
    assert "motion_cut_dropped_no_grounded_narration:1" in w and "motion_cut_no_host_line:2" in w
    assert len(d["cuts"]) == len(raw["cuts"]) - 1 and d["cuts"][0]["cut_no"] == 1
    kept = d["cuts"][0]
    assert [x["who"] for x in kept["lines"]] == ["guest"] and kept["motion"]["template"] == "text_card"


def test_host_line_dropped_keeps_grounded_guest_line_with_factless_card():
    raw = _raw()
    raw["cuts"][0]["lines"][1]["text"] = "999조야."                      # 하나 박사 줄만 근거 없음
    d = _norm(raw)
    c = d["cuts"][0]
    assert len(d["cuts"]) == len(raw["cuts"]) and "motion_cut_no_host_line:1" in d["header"]["mode_warnings"]
    assert [(x["who"], x["text"]) for x in c["lines"]] == [("guest", raw["cuts"][0]["lines"][0]["text"])]
    assert c["motion"]["template"] == "text_card"
    assert not any(ch.isdigit() for v in c["motion"]["slots"].values() for ch in str(v))   # 사실을 주장하지 않는다


def test_bad_speaker_and_empty_line_are_dropped_with_warning():
    raw = _raw()
    raw["cuts"][0]["lines"] += [{"who": "narrator", "text": "안녕"}, {"who": "", "text": "야"},
                                {"who": "host", "text": "  "}]
    d = _norm(raw)
    w = d["header"]["mode_warnings"]
    assert len(d["cuts"][0]["lines"]) == 2 and "motion_line_empty:1" in w
    assert "motion_line_bad_speaker:1:narrator" in w and "motion_line_bad_speaker:1:" in w


def test_fallback_card_is_built_from_host_line_not_guest_misconception():
    raw = _raw()
    raw["cuts"][4]["motion"] = {"template": "nope", "slots": {}}
    assert _norm(raw)["cuts"][4]["motion"]["slots"]["body"].startswith("그게 안 따라왔어")


def test_form_comes_from_caller_only():
    raw = _raw()
    raw["header"]["form"] = "haru"
    d = schema.normalize_motion_directive(raw, FX["fact_sheet"], FX["broker"])
    assert not schema.is_haru(d) and "cover" not in d["header"]
    with pytest.raises(ValueError):
        schema.normalize_motion_directive(raw, FX["fact_sheet"], FX["broker"], form="duo")


# ── 부호: 적은 부호는 근거와 같아야, 부호 없는 크기는 통과 ──
@pytest.mark.parametrize("where", ["line", "subtitle"])
def test_explicit_sign_flip_is_caught_in_lines_and_cover(where):
    raw = _raw()
    if where == "line":
        raw["cuts"][5]["lines"][1]["text"] = "개인은 -100조 순매도했어."
    else:
        raw["header"]["cover"]["subtitle"] = "개인은 -100조 순매도"
    d = _norm(raw)
    w = d["header"]["mode_warnings"]
    if where == "line":
        assert [x["who"] for x in d["cuts"][5]["lines"]] == ["guest"] and "motion_line_number_dropped:6:-100조" in w
    else:
        assert "100" not in d["header"]["cover"]["subtitle"] and any(x.startswith("motion_cover_number_dropped:subtitle") for x in w)


def test_unsigned_magnitude_and_matching_explicit_sign_pass():
    raw = _raw()
    raw["cuts"][5]["lines"][1]["text"] = "외국인은 224조 던졌고, 개인은 +100조, 외국인은 -224조야."
    raw["header"]["cover"]["subtitle"] = "외국인 -224조 · 개인 +100조"
    d = _norm(raw)
    assert not [w for w in d["header"]["mode_warnings"] if "number" in w] and len(d["cuts"][5]["lines"]) == 2
    assert d["header"]["cover"]["subtitle"] == "외국인 -224조 · 개인 +100조"


_SIGN_FACTS = [{"display": "개인 +100조"}, {"display": "외국인 −224조"}, {"display": "3% 5% 2025년 2026년 1H21"}]


@pytest.mark.parametrize("text", [
    "- 100조", "− 100조", "(-)100조", "(-) 100조", "▼100조", "▽ 100조", "▲224조", "△ 100조", "+ 224조", "(+)224조",
    "3Q - 100조",   # 단위가 다른 숫자 뒤의 띄어 쓴 하이픈은 범위가 아니다
])
def test_spaced_or_symbol_sign_flip_is_caught(text):
    assert schema.number_gate(f"수급은 {text} 였어.", _SIGN_FACTS, strict_sign=schema.EXPLICIT_SIGN)


@pytest.mark.parametrize("text", [
    "+ 100조", "(+)100조", "▲100조", "△224조", "▼224조", "▽224조", "(-)224조", "- 224조", "224조 던졌다",
    "3~5%", "3-5%", "3% - 5%", "2025-2026년", "2025년 - 2026년", "1H21",
])
def test_matching_sign_and_ranges_pass(text):
    assert schema.number_gate(f"수급은 {text} 였어.", _SIGN_FACTS, strict_sign=schema.EXPLICIT_SIGN) == []


def test_sign_marks_are_ignored_outside_explicit_mode():
    assert schema.number_gate("▼100조", _SIGN_FACTS, strict_sign=False) == []
    assert schema.number_gate("▼100조", _SIGN_FACTS) == []


@pytest.mark.parametrize("mark", ["- ", "(-)", "▼", "△"])
@pytest.mark.parametrize("where", ["line", "subtitle"])
def test_marked_sign_flip_is_dropped_from_lines_and_cover(where, mark):
    raw = _raw()
    if where == "line":
        raw["cuts"][5]["lines"][1]["text"] = f"개인은 {mark}100조였어."
    else:
        raw["header"]["cover"]["subtitle"] = f"개인은 {mark}100조"
    d = _norm(raw)
    if where == "line":
        assert [x["who"] for x in d["cuts"][5]["lines"]] == ["guest"]
        assert "motion_line_number_dropped:6:100조" in d["header"]["mode_warnings"]
    else:
        assert d["header"]["cover"]["subtitle"] == "개인은"   # 부호 기호까지 지운다


@pytest.mark.parametrize("shown,ok", [("▼224조", True), ("△224조", True), ("-224조", True), ("224조", True), ("▲224조", False), ("+224조", False)])
def test_evidence_sign_marks_are_read_the_same_way(shown, ok):
    assert (schema.number_gate(shown, [{"display": "▼224조"}], strict_sign=schema.EXPLICIT_SIGN) == []) is ok


def test_scrub_removes_only_the_wrong_signed_occurrence():
    warns: list[str] = []
    out = schema._scrub_title("▲100조 · ▼100조 순매수", _SIGN_FACTS, warns, schema.EXPLICIT_SIGN)
    assert out == "▲100조 · 순매수" and warns == ["motion_title_number_dropped:100조"]


_PERIOD_FACTS = [{"display": "3Q26 외국인 -224조, 개인 +100조, 기관 +47.3조. 10월 급락"}]


@pytest.mark.parametrize("text", [
    "3Q26 + 224조", "3Q26 +224조", "3Q26+224조", "3Q26 (+)224조", "3Q26 ▲224조", "1H26 + 224조",
    "3Q26 - 100조", "3Q26 -100조", "3Q26-100조", "3Q26 − 100조", "1H21 - 100조",
    "10 + 224조",   # '+' 는 범위 구분자가 아니다
])
def test_sign_after_period_or_plus_is_not_a_range(text):
    assert schema.number_gate(f"외국인 {text}", _PERIOD_FACTS, strict_sign=schema.EXPLICIT_SIGN)


@pytest.mark.parametrize("text", ["3Q26 - 224조", "3Q26 -224조", "3Q26-224조", "3Q26 − 224조", "3Q26 + 100조", "3Q26 224조"])
def test_matching_sign_after_period_passes(text):
    assert schema.number_gate(f"외국인 {text}", _PERIOD_FACTS, strict_sign=schema.EXPLICIT_SIGN) == []


@pytest.mark.parametrize("text", ["1Q26-3Q26", "1Q26 - 3Q26", "1H26 - 2H26"])
def test_range_between_periods_is_not_a_sign(text):
    facts = [{"display": "1Q26 3Q26 1H26 2H26"}]
    assert schema.number_gate(text, facts, strict_sign=schema.EXPLICIT_SIGN) == []


@pytest.mark.parametrize("where", ["line", "subtitle"])
def test_plus_after_period_is_caught_in_lines_and_cover(where):
    raw, fs = _raw(), copy.deepcopy(FX["fact_sheet"])
    fs["number_facts"].append({"fact_id": "flows_q", **_PERIOD_FACTS[0]})
    if where == "line":
        raw["cuts"][5]["source_facts"] = ["flows_q"]
        raw["cuts"][5]["lines"][1]["text"] = "외국인 3Q26 + 224조"
    else:
        raw["header"]["cover"]["source_facts"] = ["flows_q"]
        raw["header"]["cover"]["subtitle"] = "외국인 3Q26 + 224조"
    d = _norm(raw, fs)
    if where == "line":
        assert [x["who"] for x in d["cuts"][5]["lines"]] == ["guest"]
        assert "motion_line_number_dropped:6:224조" in d["header"]["mode_warnings"]
    else:
        assert "224" not in d["header"]["cover"]["subtitle"]
        assert any(x.startswith("motion_cover_number_dropped:subtitle") for x in d["header"]["mode_warnings"])


# ── AC3 표지 ──
def test_cover_text_numbers_are_removed_with_warning():
    raw = _raw()
    cv = raw["header"]["cover"]
    cv["title_lines"][1] = "외국인은 999조 던졌다"
    cv["subtitle"] = "개인은 888조 샀다"
    cv["sticker"] = "주가 -77% 저점"
    cv["tag"] = "리포트 66곳"
    d = _norm(raw)
    c = d["header"]["cover"]
    texts = " ".join([c["tag"], *c["title_lines"], c["subtitle"], c["sticker"]])
    assert not any(n in texts for n in ("999", "888", "77", "66"))
    assert c["title_lines"][1] == "외국인은 던졌다" and c["chart"]
    assert {w.split(":")[1] for w in d["header"]["mode_warnings"] if w.startswith("motion_cover_number")} == {
        "title_lines", "subtitle", "sticker", "tag"}


def test_failed_callout_and_badge_become_empty():
    raw = _raw()
    raw["header"]["cover"]["chart"].update(callout="999조 →", badge="-221%")   # 화면 값은 부호까지
    d = _norm(raw)
    assert d["header"]["cover"]["chart"]["callout"] == d["header"]["cover"]["chart"]["badge"] == ""


@pytest.mark.parametrize("bad", [
    {"label": "3Q26", "value": "999999십억원"},   # 근거 없는 값
    {"label": "3Q26", "value": "270587"},         # 단위 없는 맨 숫자
    {"label": "3Q26", "value": "270587십만원"},   # 다른 단위
    {"label": "3Q26", "value": "271조"},          # 근거는 있지만 단위가 섞임
    {"label": "999조", "value": "270587십억원"},  # 라벨에 숨긴 숫자
    {"label": "3Q26", "fact_id": "posco"},        # 값·단위 없는 사실
])
def test_chart_is_all_or_nothing(bad):
    raw = _raw()
    raw["header"]["cover"]["chart"]["series"][4] = bad
    d = _norm(raw)
    assert d["header"]["cover"]["chart"] is None and d["cuts"]
    assert any(w.startswith("motion_cover_chart_dropped") for w in d["header"]["mode_warnings"])


def test_chart_fact_id_reference_uses_graph_fact_period():
    raw = _raw()
    cv = raw["header"]["cover"]
    cv["source_facts"] = ["kospi_q3", "kospi_per", "flows"]
    cv["chart"]["series"] = [{"label": "3Q22", "fact_id": "op_3q22"}, {"label": "3Q26", "fact_id": "op_3q26"}]
    d = _norm(raw)
    ch = d["header"]["cover"]["chart"]
    assert ch["series"] == [{"label": "3Q22", "value": "55187십억원"}, {"label": "3Q26", "value": "270587십억원"}]
    assert ch["highlight"] == 1 and d["header"]["mode_warnings"] == []   # 범위 밖 강조 → 마지막 칸


@pytest.mark.parametrize("series", [
    [{"label": "3Q22", "value": "100조"}, {"label": "3Q26", "value": "271조"}],   # 본문 숫자(개인 순매수)를 막대로
    [{"label": "2029E", "value": "55187십억원"}, {"label": "3Q23", "value": "52877십억원"}],   # 라벨이 그래프 기간과 다름
    [{"label": "1H21", "fact_id": "op_3q22"}, {"label": "3Q26", "fact_id": "op_3q26"}],
    [{"label": "3Q22", "fact_id": "op_3q22"}, {"label": "3Q22", "fact_id": "op_3q22"}],   # 같은 칸 두 번
])
def test_chart_series_must_come_from_graph_facts_with_their_periods(series):
    raw = _raw()
    raw["header"]["cover"]["chart"]["series"] = series
    d = _norm(raw)
    assert d["header"]["cover"]["chart"] is None
    assert any(w.startswith("motion_cover_chart_dropped") for w in d["header"]["mode_warnings"])


def test_chart_cannot_mix_two_graphs():
    fs = copy.deepcopy(FX["fact_sheet"])
    fs["number_facts"][-1]["chart"] = "other_graph"
    d = _norm(fs=fs)
    assert d["header"]["cover"]["chart"] is None and "motion_cover_chart_dropped:series" in d["header"]["mode_warnings"]


def test_chart_without_graph_marked_facts_is_none_without_warning():
    fs = copy.deepcopy(FX["fact_sheet"])
    for f in fs["number_facts"]:
        f.pop("chart", None)
    d = _norm(fs=fs)
    assert d["header"]["cover"]["chart"] is None and d["header"]["mode_warnings"] == []


def test_report_without_chart_evidence_goes_on_with_no_chart():
    raw = _raw()
    raw["header"]["cover"]["chart"] = None
    fs = {"number_facts": [f for f in FX["fact_sheet"]["number_facts"] if "value" not in f]}
    raw["header"]["cover"]["source_facts"] = ["kospi_q3", "kospi_per", "flows"]
    d = _norm(raw, fs)
    assert d["header"]["cover"]["chart"] is None and d["header"]["mode_warnings"] == []


# ── AC5 프롬프트 ──
def test_haru_prompt_has_dialogue_rules_and_shares_fact_rules():
    p = directive.HARU_SYSTEM
    for s in ("시청자가 할 법한 질문·오해", "숫자·주장은 **하나 박사가**", "반말 친구 톤", "좋아요·팔로우",
              '"투자 권유 아님"은 **대사에 넣지 마라**', "화면 스티커·설명란"):
        assert s in p, s
    for shared in (directive.FACT_RULES, directive.TEMPLATE_SPEC):
        assert shared in p and shared in directive.MOTION_SYSTEM
    assert "[컴플라이언스]" in directive.FACT_RULES


@pytest.mark.parametrize("form", [None, "haru"])
def test_generate_picks_prompt_by_form(monkeypatch, form):
    seen = {}
    monkeypatch.setattr(directive, "call_json", lambda **k: seen.update(k) or _raw())
    d = directive.generate({"fact_sheet": FX["fact_sheet"], "script_md": "x"}, {"broker": "유진투자증권"}, form=form)
    assert seen["system"] == (directive.HARU_SYSTEM if form else directive.MOTION_SYSTEM)
    assert schema.is_haru(d) == bool(form)


# ── AC6 미리보기 ──
def _preview(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["motion_preview", *args])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    for name in ("render", "build_project"):
        monkeypatch.setattr(build, name, lambda *a, **k: pytest.fail("렌더를 불렀다"))
    motion_preview.main()


def test_preview_normalize_only_prints_lines_and_cover(monkeypatch, capsys):
    _preview(monkeypatch, "--form", "haru", "--normalize-only", str(PATH))
    out = capsys.readouterr().out
    assert "guest: 그럼 왜 안 오르는데?" in out and "경고: 없음" in out and "외국인은 224조 던졌다" in out


@pytest.mark.parametrize("extra,step", [([], "render"), (["--build-only"], "build"), (["--normalize-only"], None)])
def test_preview_haru_runs_only_the_step_it_was_asked_for(monkeypatch, capsys, tmp_path, extra, step):
    from engine.providers import gemini_tts

    calls = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["motion_preview", "--form", "haru", str(PATH), *extra])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    monkeypatch.setattr(gemini_tts, "synthesize", lambda *a, **k: pytest.fail("제미나이를 불렀다"))
    monkeypatch.setattr(build, "render", lambda d, out, meta: calls.append(("render", schema.is_haru(d), None))
                        or {"mp4": "x.mp4", "cut_map": [], "warnings": []})
    monkeypatch.setattr(build, "build_project", lambda d, proj, meta, tts_fn=None:
                        calls.append(("build", schema.is_haru(d), tts_fn)) or {})
    motion_preview.main()
    assert "컷 1 [hook_number]" in capsys.readouterr().out
    # --build-only 는 무음 가짜 음성으로 프로젝트만, 플래그가 없으면 렌더 한 번(여기선 모의), 정규화만이면 둘 다 안 부른다
    assert calls == {"render": [("render", True, None)], "build": [("build", True, motion_preview.fake_tts)], None: []}[step]
