"""대화형(haru) 이식분 — 표지 그래프 카드 · 숫자 검문 구멍 · 섬네일 업로드. LLM·TTS·그림·렌더 안 부름."""

from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path

import pytest

from engine import config, report_evidence, report_factsheet
from engine.motion import directive as md
from engine.motion import haru, schema


@pytest.fixture(autouse=True)
def _cover_card_on(monkeypatch):
    """카드 판정 로직 시험 — 운영 기본값은 꺼짐(config.HARU_COVER_CHART_ENABLED), 여기서만 켠다."""
    monkeypatch.setattr(config, "HARU_COVER_CHART_ENABLED", True)

FIX = json.loads((Path(__file__).parent / "fixtures" / "haru_r4.json").read_text(encoding="utf-8"))
SOURCE = "초대형 유조선 하루 운임\n3Q26 VLCC 운임 125,900달러\n4Q26 VLCC 운임 562,600달러\n"
SERIES = [{"label": "3Q26", "fact_id": "q3"}, {"label": "4Q26", "fact_id": "q4"}]


def _sheet(q4_quote="4Q26 VLCC 운임 562,600달러", **q4):
    point = lambda fid, period, value, quote: {"fact_id": fid, "value": value, "unit": "달러", "period": period,
                                               "chart": "vlcc", "metric": "VLCC 하루 운임",
                                               "source_refs": [{"quote": quote}]}
    fs = report_factsheet.normalize_factsheet({"number_facts": [
        point("q3", "3Q26", 125900, "3Q26 VLCC 운임 125,900달러"), {**point("q4", "4Q26", 562600, q4_quote), **q4}]})
    fs = report_evidence.attach_evidence(fs, {"text": SOURCE})
    fs["what"] = schema._strings(FIX["cuts"])      # R4 대사·칸의 숫자 근거
    return fs


def _two_graphs():
    fs = _sheet()
    fs["number_facts"][1]["chart"] = "other"
    return fs


def _norm(fs, series=SERIES, line="report"):
    raw = {"header": copy.deepcopy(FIX["header"]),
           "cuts": [{**copy.deepcopy(c), "source_facts": ["what"]} for c in FIX["cuts"]]}
    if series is not None:
        raw["header"]["cover"]["chart"] = {"series": copy.deepcopy(series)}
    return schema.normalize_haru_directive(raw, fs, "하나증권", line)


def _cover_page(d, tmp_path):
    def tts(text, who, out, mult):
        Path(out).write_bytes(b"")
        return 2.0

    def fetch(i, bg, work):
        img = tmp_path / f"{i}.png"
        img.write_bytes(b"png")
        return {"img": str(img), "layers": None}

    haru.build_project(d, tmp_path / "p", {}, tts=tts, fetch=fetch)
    index = (tmp_path / "p" / "index.html").read_text(encoding="utf-8")
    assert 'data-composition-src="compositions/cover.html" data-start="0"' in index    # 프레임 0 = 표지
    return (tmp_path / "p" / "compositions" / "cover.html").read_text(encoding="utf-8")


def _chart_warns(d):
    return [w for w in d["header"]["mode_warnings"] if "cover_chart" in w]


# ── 표지 그래프 카드 ──
def test_verified_values_draw_a_translucent_card_with_ratio(tmp_path):
    d = _norm(_sheet())
    assert not _chart_warns(d) and d["header"]["cover"]["chart"]["ratio"] == "4.5"     # 4.4686 → 4.5
    html = _cover_page(d, tmp_path)
    for s in ('class="cvc"', "rgba(10,16,28,.32)", "VLCC 하루 운임", "125,900달러", "562,600달러", "3Q26", "4Q26",
              "×4.5", 'class="cca"', "top:680px", "assets/bg/hormuz.png"):
        assert s in html, s
    assert html.count('class="ccb') == 2 and "top:1330px" not in html


@pytest.mark.parametrize("fs,series,why", [
    (_sheet("내년 운임은 562,600달러로 폭증"), SERIES, "4Q26"),            # 원문에 없는 인용
    (_sheet(), None, "none"),                                            # 지시서에 그래프 없음
    (_sheet(), [SERIES[0], {"label": "2027F", "fact_id": "q4"}], "2027F"),   # 라벨 ≠ 사실의 period
    (_sheet(), [SERIES[0], SERIES[0]], "3Q26"),                          # 같은 사실 두 번
    (_sheet(), SERIES[:1], "series"),                                    # 막대 1개
    (_two_graphs(), SERIES, "series"),                           # 두 그래프 섞기
])
def test_unverified_or_missing_chart_leaves_the_cover_without_a_card(tmp_path, fs, series, why):
    d = _norm(fs, series)
    assert d["header"]["cover"]["chart"] is None and _chart_warns(d) == [f"haru_cover_chart_dropped:{why}"]
    assert d["cuts"] and not d["header"]["approval_blocked"]             # fail-open
    html = _cover_page(d, tmp_path)
    assert "cvc" not in html and "top:1330px" in html


def _validated(*points, unit="조"):
    return {"number_facts": [{"fact_id": f"f{i}", "value": v, "unit": unit, "period": p, "chart": "g", "metric": "매출",
                              "validation": {"chart_value_in_source_quote": True}} for i, (p, v) in enumerate(points)]}


@pytest.mark.parametrize("points,ratio", [
    ([("2025", 10), ("2026", 25)], "2.5"),
    ([("2025", 20), ("2026", 40)], "2"),
    ([("2025", 25), ("2026", 10)], ""),           # 내린다
    ([("2025", 0), ("2026", 10)], ""),
    ([("2025", 100), ("2026", 104)], ""),         # ×1.0 은 말이 안 된다
    ([("2024", 1), ("2025", 2), ("2026", 3)], ""),  # 막대 3개
])
def test_ratio_only_for_two_rising_positive_bars(points, ratio):
    series = [{"label": p, "fact_id": f"f{i}"} for i, (p, _) in enumerate(points)]
    chart = schema._cover_chart({"series": series}, _validated(*points), "report", [])
    assert chart["ratio"] == ratio
    _, html = haru._cover_html({"cover": {"lines": ["a"], "chart": chart}}, "")
    assert ('class="cca"' in html) is bool(ratio) and html.count('class="ccb') == len(points)


@pytest.mark.parametrize("points,why", [([("2025", -5), ("2026", 10)], "negative"), ([("3분기", 5), ("4분기", 10)], "3분기")])
def test_negative_values_and_periods_without_a_year_drop_the_card(points, why):
    warns: list[str] = []
    series = [{"label": p, "fact_id": f"f{i}"} for i, (p, _) in enumerate(points)]
    assert schema._cover_chart({"series": series}, _validated(*points), "report", warns) is None
    assert warns == [f"haru_cover_chart_dropped:{why}"]


@pytest.mark.parametrize("second", [
    {"metric": "영업이익률"},                 # 다른 지표(코드 리뷰 F2)
    {"period": "2025년"},                     # 같은 시점
    {"unit": "억"},                           # 다른 단위
    {"scope": "segment"},                     # company ↔ segment(코드 재리뷰 F2)
    {"basis": "연결"},                        # 다른 비교 기준
    {"comparator": {"basis": "consensus"}},
])
def test_different_metric_unit_or_same_period_is_not_a_series(second):
    fs = _validated(("2025", 5), ("2026", 25), unit="%")
    for f in fs["number_facts"]:
        f.update(metric="매출 성장률", scope="company")
    fs["number_facts"][1].update(second)
    series = [{"label": f["period"], "fact_id": f["fact_id"]} for f in fs["number_facts"]]
    warns: list[str] = []
    assert schema._cover_chart({"series": series}, fs, "report", warns) is None
    assert warns == ["haru_cover_chart_dropped:series"]


def test_blank_metrics_are_not_a_series():
    fs = _validated(("2025", 5), ("2026", 25), unit="%")
    for f in fs["number_facts"]:
        f["metric"] = ""                       # 무엇의 값인지 모른다(코드 재리뷰 F2)
    series = [{"label": f["period"], "fact_id": f["fact_id"]} for f in fs["number_facts"]]
    warns: list[str] = []
    assert schema._cover_chart({"series": series}, fs, "report", warns) is None
    assert warns == ["haru_cover_chart_dropped:series"]


def test_same_comparator_does_not_hide_a_different_basis():
    fs = _validated(("2025", 5), ("2026", 25), unit="%")
    for f, basis in zip(fs["number_facts"], ("actual", "consensus")):
        f.update(metric="매출 성장률", comparator={"basis": "전년 동기"}, basis=basis)
    series = [{"label": f["period"], "fact_id": f["fact_id"]} for f in fs["number_facts"]]
    warns: list[str] = []
    assert schema._cover_chart({"series": series}, fs, "report", warns) is None
    assert warns == ["haru_cover_chart_dropped:series"]


def test_paper_line_without_chart_is_not_warned():
    assert not _chart_warns(_norm(_sheet(), None, line="paper"))


def test_prompt_asks_for_graph_fact_ids():
    s = md.haru_system("report")
    for anchor in ('"chart": {"series": [{"label"', '"fact_id": "<그래프 fact_id>"', "chart_value_in_source_quote"):
        assert anchor in s, anchor


# ── 숫자 검문 ──
def _one_bar_cut(values, evidence, form, fact=None):
    items = [{"label": "ab"[i], "value": v} for i, v in enumerate(values)]
    raw = {"cuts": [{"narration_ko": "수급을 봅니다.", "lines": [{"who": "host", "text": "수급을 봅니다."}],
                     "source_facts": ["f"], "motion": {"template": "bar_compare", "slots": {"title": "t", "items": items}}}]}
    fs = {"number_facts": [{"fact_id": "f", "display": evidence, **(fact or {})}]}
    normalize = schema.normalize_haru_directive if form == "haru" else schema.normalize_motion_directive
    d = normalize(raw, fs)
    return d["cuts"][0]["motion"]["template"], " ".join(d["header"]["mode_warnings"])


FORMS = ["motion", "haru"]


@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("mark", ["△", "▼", "(-)", "- "])
def test_marked_negative_evidence_rejects_an_unsigned_bar(form, mark):
    tpl, warns = _one_bar_cut(["224조", "100조"], f"외국인 {mark}224조, 개인 +100조", form)
    assert tpl == "text_card" and f"{form}_bar_sign_mismatch:1" in warns
    assert _one_bar_cut(["-224조", "100조"], f"외국인 {mark}224조, 개인 +100조", form)[0] == "bar_compare"
    assert _one_bar_cut(["▼224조", "100조"], f"외국인 {mark}224조, 개인 +100조", form)[0] == "bar_compare"


@pytest.mark.parametrize("form", FORMS)
def test_unsigned_structured_value_cannot_revive_the_positive_direction(form):
    tpl, warns = _one_bar_cut(["224조", "224조"], "외국인 ▼224조", form, {"value": 224, "unit": "조"})
    assert tpl == "text_card" and f"{form}_bar_sign_mismatch:1" in warns


@pytest.mark.parametrize("form", FORMS)
def test_hyphen_evidence_keeps_the_old_behaviour(form):
    tpl, warns = _one_bar_cut(["224조", "100조"], "외국인 -224조, 개인 +100조", form)
    assert tpl == "text_card" and f"{form}_number_ungrounded:1:224조" in warns
    assert _one_bar_cut(["-224조", "+100조"], "외국인 -224조, 개인 +100조", form)[0] == "bar_compare"


@pytest.mark.parametrize("form", FORMS)
def test_a_range_is_not_a_bar_value(form):
    tpl, warns = _one_bar_cut(["20~30%", "10%"], "성장률 20~30%, 10%", form)
    assert tpl == "text_card" and f"{form}_bar_needs_same_unit_values:1" in warns


@pytest.mark.parametrize("form", FORMS)
def test_a_compound_amount_is_not_a_bar_value(form):
    """코드 리뷰 F3: 막대는 '1조 6000억' 을 1 로 그려 1.4조보다 낮게 세웠다."""
    tpl, warns = _one_bar_cut(["▼1조 6000억", "+1.4조"], "외국인 -1.6조, 개인 +1.4조", form)
    assert tpl == "text_card" and f"{form}_bar_needs_same_unit_values:1" in warns


def test_non_bar_slots_do_not_read_sign_marks():
    assert schema.number_gate("224조", [{"display": "외국인 △224조"}]) == []


_YEARS = [{"display": "4Q25 실적, 2026년 전망, 외국인 +224조, 3Q26"}]


@pytest.mark.parametrize("mode", [schema.EXPLICIT_SIGN, True, False])
@pytest.mark.parametrize("text", ["4Q25 - 2026년", "4Q25-2026년", "4Q25 − 2026년", "4Q25~2026년"])
def test_quarter_to_year_range_passes(text, mode):
    assert schema.number_gate(f"{text} 실적 전망", _YEARS, strict_sign=mode) == []


@pytest.mark.parametrize("text", ["3Q26 - 224조", "3Q26-224조", "4Q25 - 2026조"])
def test_minus_before_an_amount_after_a_quarter_is_still_a_sign(text):
    assert schema.number_gate(f"외국인 {text}", _YEARS, strict_sign=schema.EXPLICIT_SIGN)


def test_haru_lines_check_written_signs_sentence_by_sentence():
    raw = {"cuts": [{"source_facts": ["f"], "lines": [
        {"who": "host", "text": "4Q25 - 2026년 흐름이에요. 외국인 3Q26 - 224조였죠."},
        {"who": "host", "text": "외국인은 224조 샀어요. 개인은 ▼100조예요."}]}]}
    fs = {"number_facts": [{"fact_id": "f", "display": _YEARS[0]["display"] + ", 개인 +100조"}]}
    d = schema.normalize_haru_directive(raw, fs)
    assert [x["text"] for x in d["cuts"][0]["lines"]] == ["4Q25 - 2026년 흐름이에요.", "외국인은 224조 샀어요."]


# ── 섬네일 업로드 ──
def _run_job(monkeypatch, tmp_path, upload, thumb=None):
    from engine import render_qa
    thumb = str(tmp_path / "thumb.png") if thumb is None else thumb
    monkeypatch.setattr(haru, "asset_fetch", lambda *a: (None, {"usd": 0.0, "failed": "", "bought": 0}))
    monkeypatch.setattr(haru, "render", lambda *a, **k: {"mp4": "final.mp4", "thumb": thumb, "cut_map": [], "warnings": []})
    monkeypatch.setattr(render_qa, "run_qa", lambda p: {"passed": True, "hard_fail": [], "warnings": []})
    jobs = []
    haru.run_job("report", "j1", "d1", {}, "ko", {}, update=lambda i, **k: jobs.append(k),
                 set_status=lambda *a: None, upload=upload, dest="report/d1/j1_ko.mp4")
    return jobs[-1]


def test_job_records_thumbnail_url(monkeypatch, tmp_path):
    uploads = []

    def upload(path, dest, content_type="video/mp4"):
        uploads.append((dest, content_type))
        return "https://x/" + dest

    last = _run_job(monkeypatch, tmp_path, upload)
    assert uploads == [("report/d1/j1_ko.mp4", "video/mp4"), ("report/d1/j1_ko.png", "image/png")]
    assert last["status"] == "done" and last["qa"]["thumbnail_url"] == "https://x/report/d1/j1_ko.png"
    assert config.HARU_VERSION == "haru"


def test_thumbnail_upload_failure_is_only_a_warning(monkeypatch, tmp_path):
    def upload(path, dest, content_type="video/mp4"):
        if dest.endswith(".png"):
            raise RuntimeError("storage 500")
        return "https://x/" + dest

    last = _run_job(monkeypatch, tmp_path, upload)
    assert last["status"] == "done" and last["output_url"].endswith(".mp4")
    assert "thumbnail_url" not in last["qa"] and last["qa"]["motion_warnings"] == ["haru_thumbnail_upload_failed"]


@pytest.mark.parametrize("ok", [True, False])
def test_missing_png_is_extracted_from_the_mp4_once(monkeypatch, tmp_path, ok):
    calls, uploads = [], []

    def run(argv, **k):
        calls.append(argv)
        if ok:
            Path(argv[-1]).write_bytes(b"png")
        return subprocess.CompletedProcess(argv, 0 if ok else 1)

    def upload(path, dest, content_type="video/mp4"):
        uploads.append(dest)
        return "https://x/" + dest

    monkeypatch.setattr(haru.mb, "_run", run)
    last = _run_job(monkeypatch, tmp_path, upload, thumb="")
    assert len(calls) == 1 and calls[0][0] == "ffmpeg" and "final.mp4" in calls[0]
    assert last["status"] == "done"
    if ok:
        assert uploads[-1] == "report/d1/j1_ko.png" and last["qa"]["thumbnail_url"].endswith(".png")
    else:
        assert len(uploads) == 1 and last["qa"]["motion_warnings"] == ["haru_thumbnail_missing"]


def test_cover_card_is_off_by_default(monkeypatch):
    """2026-12-08 운영자: 오검증 구멍이 남아 카드를 꺼 둔다 — 검증된 값이 있어도 표지에 카드가 없다(경고도 없음)."""
    monkeypatch.undo()
    assert config.HARU_COVER_CHART_ENABLED is False
    d = _norm(_sheet())
    assert d["header"]["cover"]["chart"] is None
    assert not [w for w in d["header"].get("mode_warnings", []) if "cover_chart" in w]


def test_stored_directive_with_a_chart_renders_no_card_when_off(monkeypatch):
    """스위치를 끄기 전에 저장된 지시서(cover.chart 있음)를 다시 렌더해도 카드가 나가지 않는다."""
    cover = _norm(_sheet())["header"]
    assert cover["cover"]["chart"]                       # 켜진 상태에서 만든 지시서
    monkeypatch.setattr(config, "HARU_COVER_CHART_ENABLED", False)
    css, html = haru._cover_html(cover, "")
    assert 'class="cvc"' not in html and "×" not in html and "top:1330px" in css
