"""하나 박사 대화형 조립(D2) — docs/plans/2026-12-05-template-engine-dialogue-default.md §2-2·2-4·2-6.

LLM·제미나이 TTS·HyperFrames 렌더를 부르지 않는다. 음성은 가짜(고정 길이) 주입, 정답 샘플은 손작업 편.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import pathlib
import re
import subprocess
import sys

import pytest

from engine import config
from engine.motion import build, schema, templates
from engine.providers import gemini_tts
from scripts import motion_preview

ROOT = pathlib.Path(__file__).resolve().parents[1]
PATH = ROOT / "tests" / "fixtures" / "motion_haru_eugene.json"
FX = json.loads(PATH.read_text(encoding="utf-8"))
USED = json.loads((ROOT / "tests" / "fixtures" / "motion_usedcar.json").read_text(encoding="utf-8"))
EPISODE = ROOT / "assets" / "templates" / "haru-shorts" / "tools" / "episodes" / "report_eugene_3q26.py"
VOICE = 2.0
GAP = config.MOTION_HARU_LINE_GAP_SEC
NAME = {"T": "하나 박사", "H": "궁금이"}


def _norm(raw=None, fs=None):
    return schema.normalize_motion_directive(raw or FX["directive"], fs or FX["fact_sheet"], FX["broker"],
                                             form=config.MOTION_FORM_HARU)


def _sample_lines():
    tree = ast.parse(EPISODE.read_text(encoding="utf-8"))
    r1 = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "R1")
    return ast.literal_eval({k.arg: k.value for k in r1.keywords}["lines"])


@pytest.fixture
def assemble(monkeypatch, tmp_path):
    """가짜 음성(줄마다 VOICE 초)으로 조립 → (info, 파일 읽기 함수, TTS 호출 기록)."""
    monkeypatch.setattr(build, "speech_spans", lambda path, total: [(0.0, total)])
    monkeypatch.setattr(build, "_dur", lambda path: 0.5)   # 효과음 길이
    monkeypatch.setattr(gemini_tts, "synthesize", lambda *a, **k: pytest.fail("제미나이를 불렀다"))

    def run(directive):
        calls = []

        def fake(text, out, preset):
            calls.append((preset, text))
            return VOICE

        info = build.build_project(directive, tmp_path / "p", FX["meta"], tts_fn=fake)
        return info, lambda name: (tmp_path / "p" / name).read_text(encoding="utf-8"), calls

    return run


def _voices(index: str) -> list[float]:
    return [float(x) for x in re.findall(r'<audio id="vo-[^"]+"[^>]*data-start="([\d.]+)"', index)]


# ── AC1 대사 순서·화자·이름표·컷 길이 ──
def test_lines_speakers_and_nametags_follow_the_answer_sample(assemble):
    info, read, calls = assemble(_norm())
    sample = _sample_lines()
    assert [p for p, _ in calls] == [{"T": "haru_host", "H": "haru_guest"}[ln[0]] for ln in sample]
    assert len(_voices(read("index.html"))) == len(sample)

    def merged(pairs):
        out: list[list[str]] = []
        for who, text in pairs:
            text = re.sub(r"[\s.,]", "", text)
            if out and out[-1][0] == who:
                out[-1][1] += text
            else:
                out.append([who, text])
        return out

    caps = re.findall(r'class="cap"[^>]*><span class="cap-who"[^>]*>([^<]+)</span><br><span class="cap-t">(.*?)</span></div>',
                      read("compositions/captions.html"))
    shown = [(who, re.sub(r"<[^>]+>", "", body).replace("&amp;", "&")) for who, body in caps]
    assert merged(shown) == merged((NAME[ln[0]], ln[1]) for ln in sample)
    css = read("compositions/captions.html")
    assert "word-break: keep-all" in css and "#FFD23F" in css and "#4EA8FF" in css


def test_cut_length_is_sum_of_line_lengths_plus_gaps(assemble):
    d = _norm()
    info, read, _ = assemble(d)
    cuts = info["cut_map"][:-1]
    for c, m in zip(d["cuts"], cuts):
        assert m["end_sec"] - m["start_sec"] == pytest.approx(len(c["lines"]) * (VOICE + GAP), abs=0.011)
    starts = _voices(read("index.html"))
    assert starts[1] - starts[0] == pytest.approx(VOICE + GAP, abs=0.011)          # 같은 컷 안 다음 줄
    assert starts[2] == pytest.approx(cuts[1]["start_sec"] + config.MOTION_VO_LEAD_SEC, abs=0.011)
    assert info["cut_map"][-1]["template"] == "end_card" and "투자 권유 아님" in read(f"compositions/s{len(cuts) + 1}.html")
    assert info["warnings"] == []


def test_cue_time_is_measured_inside_the_line_that_has_the_word(assemble):
    d = _norm()
    _, read, _ = assemble(d)
    first = d["cuts"][0]["lines"]
    second_line_at = config.MOTION_VO_LEAD_SEC + VOICE + GAP
    host = first[1]["text"]
    frac = len(re.sub(r"\s", "", host[:host.find("빠졌어")])) / len(re.sub(r"\s", "", host))
    want = round(second_line_at + frac * VOICE, 2)            # 도장 = 두 번째 줄 '빠졌어'
    assert f'ease: "power4.in" }}, {want:.2f});' in read("compositions/s1.html")


# ── AC2 표지 층 ──
def test_cover_is_complete_from_the_first_frame_and_leaves_at_cover_until(assemble):
    info, read, _ = assemble(_norm())
    index, cover, cast, caps = (read(n) for n in ("index.html", "compositions/cover.html",
                                                  "compositions/cast.html", "compositions/captions.html"))
    until, lead = config.MOTION_HARU_COVER_UNTIL_SEC, config.MOTION_HARU_LEAD_SEC
    assert (until, lead) == (0.5, 0.6)
    assert re.search(r'id="cover"[^>]*data-start="0" data-duration="0.5"[^>]*z-index:50', index)
    assert info["cut_map"][0]["start_sec"] == until and re.search(r'id="s1"[^>]*data-start="0.5"', index)
    assert _voices(index)[0] == lead and min(_voices(index)) == lead
    assert min(float(x) for x in re.findall(r'show\("#cap-[\d-]+", ([\d.]+),', caps)) >= until
    assert "tl.fromTo('#ca-panel, #ca-f, #ca-n, #cb-f, #cb-n',{opacity:0},{opacity:1,duration:0.12},0.50);" in cast
    assert all(float(t) >= lead for t in re.findall(r"repeat:\d+,ease:'none'\},([\d.]+)\);", cast))   # 입은 대사부터
    # 첫 프레임부터 완성: 투명 시작값이 없고, 흔들림도 없다 — 끝의 짧은 페이드 아웃(0.38~0.5)뿐
    assert "opacity: 0" not in cover.split("<script>")[0]
    assert re.findall(r"tl\.fromTo\([^\n]*opacity", cover) == []
    assert "fromTo" not in cover.split("<script>")[1] and "repeat" not in cover and config.MOTION_HARU_COVER_FADE_SEC <= 0.2
    assert 'tl.to("#cv", { opacity: 0, duration: 0.12 }, 0.38);' in cover and 'tl.set("#cv", { visibility: "hidden" }, 0.50);' in cover
    for text in ("증권사 리포트 해부", "이익은 역대급인데", "<em>224조</em>", "개인은 100조 샀다", "그런데 주가는 역사적 저점",
                 "271조 →", "+221%", "3Q26", "자료: 유진투자증권 p5·p8·p10"):
        assert text in cover, text
    assert cover.count("<em>") == 1 and cover.count('class="cv-bar') == 5 and cover.count('class="cv-bar on"') == 1
    assert "radial-gradient" not in cover
    # 효과음은 표지 동안 하나뿐이고 표지 밖으로 새지 않는다(0.9초 흔들림 효과음 없음)
    sfx = [(float(a), float(d)) for a, d in re.findall(r'id="sfx-\d+"[^>]*data-start="([\d.]+)" data-duration="([\d.]+)"', index)]
    inside = [(a, d) for a, d in sfx if a < until]
    assert len(inside) == 1 and inside[0][0] + inside[0][1] <= until + 1e-9
    assert not [a for a, _ in sfx if until <= a < lead - 0.1], "표지 직후 첫 대사 앞에 따로 효과음이 없다"
    assert re.search(r'id="cast"[^>]*z-index:5', index)
    assert re.search(r'id="captions"[^>]*z-index:6', index)


def test_cover_without_chart_still_assembles(assemble):
    d = _norm()
    d["header"]["cover"]["chart"] = None
    _, read, _ = assemble(d)
    cover = read("compositions/cover.html")
    assert 'class="cv-card"' not in cover and "이익은 역대급인데" in cover and "그런데 주가는 역사적 저점" in cover
    assert "개인은 100조 샀다" in cover


def test_line_chart_and_negative_bars_draw_from_the_zero_line():
    ch = {"title": "t", "series": [{"label": "a", "value": "-5조"}, {"label": "b", "value": "10조"}], "highlight": 1}
    bar = templates.cover_html({"title_lines": ["t"], "chart": {**ch, "kind": "bar"}})
    tops = [(int(t), int(h)) for t, h in re.findall(r'class="cv-bar[^"]*" style="left:\d+px;top:(\d+)px;width:\d+px;height:(\d+)px', bar)]
    assert tops[0][0] == pytest.approx(tops[1][0] + tops[1][1], abs=1)           # 음수 막대는 양수 막대 바닥에서 아래로
    line = templates.cover_html({"title_lines": ["t"], "chart": {**ch, "kind": "line"}})
    assert "<polyline" in line and line.count('class="cv-dot') == 2


def test_without_cover_the_dialogue_starts_right_away(assemble, tmp_path):
    d = _norm()
    d["header"]["cover"] = None
    info, read, _ = assemble(d)
    assert info["cut_map"][0]["start_sec"] == 0.0 and _voices(read("index.html"))[0] == config.MOTION_VO_LEAD_SEC
    assert "opacity:0}" not in read("compositions/cast.html") and not (tmp_path / "p" / "compositions" / "cover.html").exists()


@pytest.mark.parametrize("lines", [None, [], [{"who": "narrator", "text": "안녕"}], [{"who": "host", "text": " "}]])
def test_haru_cut_without_valid_lines_fails_instead_of_narrator(assemble, lines):
    d = _norm()
    d["cuts"][2]["lines"] = lines
    with pytest.raises(ValueError, match="컷 3"):
        assemble(d)


# ── AC3 새 템플릿 ──
def _one_cut(template, slots, facts):
    raw = {"cuts": [{"lines": [{"who": "host", "text": "한번 볼까."}], "source_facts": ["f"],
                     "motion": {"template": template, "slots": slots}}]}
    return _norm(raw, {"number_facts": [{"fact_id": "f", "display": facts}]})


def _html(d):
    m = d["cuts"][0]["motion"]
    return templates.render_scene("s1", m["template"], m["slots"], lambda n: 1.0 + n, 6.0, "")


def test_coin_grid_cells_are_computed_from_the_grounded_percent():
    d = _one_cut("coin_grid", {"title": "t", "value": "70%", "count": 3}, "두 회사 70%")
    assert d["cuts"][0]["motion"]["template"] == "coin_grid" and "count" not in d["cuts"][0]["motion"]["slots"]
    html = _html(d)
    assert html.count('class="s1-coin s1-on"') == 7 and html.count('class="s1-coin') == config.MOTION_COIN_CELLS


@pytest.mark.parametrize("value,facts", [
    ("80%", "두 회사 70%"),        # 근거 없는 숫자
    ("70조", "두 회사 70조"),       # %가 아니다
    ("70%p", "두 회사 70%p"),
    ("-70%", "두 회사 -70%"),
    ("▼70%", "두 회사 ▼70%"),
    ("170%", "두 회사 170%"),
    ("2%", "두 회사 2%"),          # 한 칸도 못 칠한다
])
def test_coin_grid_falls_back_without_a_drawable_percent(value, facts):
    assert _one_cut("coin_grid", {"title": "t", "value": value}, facts)["cuts"][0]["motion"]["template"] == "text_card"


_FLOW = "외국인 -224조, 개인 +100조"
_ITEMS = [{"label": "외국인", "value": "-224조"}, {"label": "개인", "value": "+100조"}]


@pytest.mark.parametrize("items,facts", [
    ([{"label": "a", "value": "-999조"}, _ITEMS[1]], _FLOW),        # 근거 없음
    ([{"label": "a", "value": "224조"}, _ITEMS[1]], _FLOW),         # 화면 숫자는 부호까지
    ([_ITEMS[0], {"label": "b", "value": "30%"}], _FLOW + ", 30%"),  # 단위 섞임
    ([{"label": "a", "rel": 3}, {"label": "b", "rel": 9}], _FLOW),
])
def test_diverging_bar_numbers_are_gated(items, facts):
    assert _one_cut("diverging_bar", {"title": "t", "items": items}, facts)["cuts"][0]["motion"]["template"] == "text_card"


def test_follow_end_numbers_are_gated():
    ok = {"headline": "매일 리포트", "channel": "하루지식하나"}
    assert _one_cut("follow_end", dict(ok), _FLOW)["cuts"][0]["motion"]["template"] == "follow_end"
    assert "좋아요" in _html(_one_cut("follow_end", dict(ok), _FLOW))
    bad = _one_cut("follow_end", {**ok, "channel": "구독 99만"}, _FLOW)
    assert bad["cuts"][0]["motion"]["template"] == "text_card"


@pytest.mark.parametrize("minus", ["-", "−", "▼", "△"])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_negative_values_go_left_of_the_center_axis(template, minus):
    s = {"title": "t", "items": [{"label": "외국인", "value": f"{minus}224조"}, {"label": "개인", "value": "+100조"}]}
    html = templates.render_scene("s1", template, s, lambda n: 1.0 + n, 6.0, "")
    left, width = (int(x) for x in re.search(r'class="s1-bar neg" id="s1-b0" style="left:(\d+)px;top:\d+px;width:(\d+)px', html).groups())
    pos_left, pos_width = (int(x) for x in re.search(r'class="s1-bar" id="s1-b1" style="left:(\d+)px;top:\d+px;width:(\d+)px', html).groups())
    assert left + width < 540 < pos_left and width > pos_width and 'id="s1-axis"' in html


def test_positive_only_bar_compare_stays_vertical_for_both_forms():
    s = {"title": "t", "items": [{"label": "a", "value": "440조"}, {"label": "b", "value": "997조"}]}
    html = templates.render_scene("s1", "bar_compare", s, lambda n: 1.0 + n, 6.0, "")
    assert 'id="s1-base"' in html and "s1-axis" not in html
    plain = schema.normalize_motion_directive(
        {"cuts": [{"narration_ko": "수급을 봅니다.", "source_facts": ["f"],
                   "motion": {"template": "bar_compare", "slots": {"title": "t", "items": copy.deepcopy(_ITEMS)}}}]},
        {"number_facts": [{"fact_id": "f", "display": _FLOW}]})
    assert "s1-axis" in _html(plain)


def _bars(template, items, facts, form):
    """한 컷을 정규화 → (폴백했나, 막대 폭들). form=None 은 일반 motion, "haru" 는 대화형."""
    raw = {"cuts": [{"narration_ko": "수급을 봅니다.", "lines": [{"who": "host", "text": "수급을 봅니다."}],
                     "source_facts": ["f"], "motion": {"template": template, "slots": {"title": "t", "items": items}}}]}
    d = schema.normalize_motion_directive(raw, {"number_facts": [{"fact_id": "f", "display": facts}]}, "", form=form)
    if d["cuts"][0]["motion"]["template"] == "text_card":
        return True, []
    return False, [int(w) for w in re.findall(r'id="s1-b\d" style="[^"]*?(?:width:(\d+)px)', _html(d))]


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_bar_mark_opposite_to_the_grounded_sign_falls_back(template, form):
    # 근거는 +224조인데 막대 칸에 ▼ 를 적으면 왼쪽(순매도)으로 그려졌다 → 폴백
    items = [{"label": "외국인", "value": "▼224조"}, {"label": "개인", "value": "+100조"}]
    assert _bars(template, items, "외국인 +224조, 개인 +100조", form)[0]


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_compound_amount_bar_uses_the_gated_reading_not_the_first_number(template, form):
    # '-1조 5000억' = -1.5조 > +1.4조. 첫 숫자(-1)만 읽으면 폭 순서가 뒤집혔다
    items = [{"label": "외국인", "value": "-1조 5000억"}, {"label": "개인", "value": "+1.4조"}]
    fell, widths = _bars(template, items, "외국인 -1.5조, 개인 +1.4조", form)
    assert not fell and len(widths) == 2
    assert widths[0] > widths[1]   # 외국인(-1.5조)이 더 길다
    assert max(widths) == 420


def test_bgm_waits_for_the_first_line_when_there_is_a_cover(assemble):
    _, read, _ = assemble(_norm())
    index = read("index.html")
    lead = config.MOTION_HARU_LEAD_SEC
    m = re.search(r'<audio id="bgm"[^>]*data-start="([\d.]+)" data-duration="([\d.]+)"', index)
    total = float(re.search(r'data-composition-id="main" data-start="0" data-duration="([\d.]+)"', index).group(1))
    assert float(m.group(1)) == lead and round(float(m.group(1)) + float(m.group(2)), 2) == total


def test_bgm_starts_at_zero_without_a_cover(assemble):
    d = _norm()
    d["header"]["cover"] = None
    _, read, _ = assemble(d)
    assert re.search(r'<audio id="bgm"[^>]*data-start="0" data-duration="[\d.]+"', read("index.html"))


def test_answer_sample_uses_the_new_templates():
    d = _norm()
    assert d["header"]["mode_warnings"] == []
    used = [c["motion"]["template"] for c in d["cuts"]]
    assert (used[3], used[5], used[8]) == ("coin_grid", "diverging_bar", "follow_end")


# ── AC4 일반 motion 회귀 ──
def test_plain_motion_project_is_unchanged_by_the_dialogue_branch(monkeypatch, tmp_path):
    # D2 전 코드(41ea531)가 같은 가짜 값으로 만든 index.html·compositions 의 해시.
    monkeypatch.setattr(build, "_tts", lambda text, out, **k: 3.0)
    monkeypatch.setattr(build, "speech_spans", lambda path, total: [(0.0, total)])
    monkeypatch.setattr(build, "_dur", lambda path: 0.5)
    d = schema.normalize_motion_directive(USED["directive"], USED["fact_sheet"], USED["broker"])
    build.build_project(d, tmp_path, USED["meta"])
    h = hashlib.sha256()
    for f in sorted([tmp_path / "index.html", *(tmp_path / "compositions").glob("*.html")], key=lambda p: p.name):
        h.update(f.name.encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    assert h.hexdigest() == "dc2ed0fb55922336c5c8d6d5cc15528c30b164ec4b8e88515a87d6d38540b83b"


# ── AC5 분기 → 연도 기간 범위 ──
_YEARS = [{"display": "4Q25 실적, 2026년 전망, 외국인 +224조, 3Q26"}]


@pytest.mark.parametrize("mode", [schema.EXPLICIT_SIGN, True, False])
@pytest.mark.parametrize("text", ["4Q25 - 2026년", "4Q25-2026년", "4Q25 − 2026년", "4Q25~2026년"])
def test_quarter_to_year_range_passes(text, mode):
    assert schema.number_gate(f"{text} 실적 전망", _YEARS, strict_sign=mode) == []


@pytest.mark.parametrize("text", ["3Q26 - 224조", "3Q26-224조", "4Q25 - 2026조"])
def test_minus_before_an_amount_after_a_quarter_is_still_a_sign(text):
    assert schema.number_gate(f"외국인 {text}", _YEARS, strict_sign=schema.EXPLICIT_SIGN)


def test_quarter_to_year_range_survives_in_lines_and_subtitle():
    raw = copy.deepcopy(FX["directive"])
    fs = copy.deepcopy(FX["fact_sheet"])
    fs["number_facts"].append({"fact_id": "years", **_YEARS[0]})
    raw["cuts"][2]["source_facts"].append("years")
    raw["cuts"][2]["lines"][1]["text"] = "4Q25 - 2026년 흐름이야?"
    raw["header"]["cover"]["source_facts"].append("years")
    raw["header"]["cover"]["subtitle"] = "4Q25 - 2026년 실적 전망"
    d = _norm(raw, fs)
    assert d["header"]["mode_warnings"] == [] and len(d["cuts"][2]["lines"]) == 2
    assert d["header"]["cover"]["subtitle"] == "4Q25 - 2026년 실적 전망"


# ── 섬네일 · AC6 미리보기 ──
def test_thumbnail_is_the_first_frame(tmp_path):
    mp4 = tmp_path / "a.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=64x64:d=0.2", str(mp4)], check=True)
    png = build.first_frame(str(mp4), str(tmp_path / "t.png"))
    assert pathlib.Path(png).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    with pytest.raises(RuntimeError, match="섬네일"):
        build.first_frame(str(tmp_path / "none.mp4"), str(tmp_path / "n.png"))


def test_preview_build_only_makes_a_haru_project_without_tts_or_render(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gemini_tts, "synthesize", lambda *a, **k: pytest.fail("제미나이를 불렀다"))
    monkeypatch.setattr(build, "render", lambda *a, **k: pytest.fail("렌더를 불렀다"))
    monkeypatch.setattr(sys, "argv", ["motion_preview", "--form", "haru", "--build-only", str(PATH)])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    motion_preview.main()
    proj = tmp_path / "outputs" / "motion_preview" / PATH.stem / "motion_proj"
    assert "컷 1 [hook_number]" in capsys.readouterr().out
    for name in ("index.html", "compositions/cover.html", "compositions/cast.html", "compositions/captions.html"):
        assert (proj / name).exists(), name
    assert (proj / "assets" / "voice" / "vo01_2.mp3").stat().st_size > 0


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
@pytest.mark.parametrize("big", ["-1,000조 5000억", "-1000조 5000억", "-1,000조 5천억", "-1,000조 5,000억"])
def test_thousands_comma_compound_amount_keeps_bar_order(template, form, big):
    # 코덱스 F4: '1,000조 5000억' 이 '-1,0.5조'(-10.5조)로 읽혀 1000.5조 막대가 8px 이 됐다
    items = [{"label": "외국인", "value": big}, {"label": "개인", "value": "+900조"}]
    fell, widths = _bars(template, items, "외국인 -1000.5조, 개인 +900조", form)
    assert not fell and widths == [420, 378]


def test_thousands_comma_amount_is_one_value_in_gate_and_bar():
    assert schema.number_gate("1,000조 5000억", [{"display": "순매도 1000.5조"}]) == []
    assert schema.number_gate("1000.5조", [{"display": "순매도 1,000조 5000억"}]) == []
    for text, want in [("1,000조 5000억", 1000.5), ("-1,000조 5000억", -1000.5), ("▼1,000조 5000억", -1000.5),
                       ("1000조 5000억", 1000.5), ("-1조 5000억", -1.5)]:
        assert schema.signed_value(text) == want


def test_haru_screen_has_title_card_and_cast_panel_instead_of_black_letterbox(assemble):
    _, read, _ = assemble(_norm())
    index, cast = read("index.html"), read("compositions/cast.html")
    assert "lb-top" not in index and "lb-bot" not in index and "#04060b" not in index   # 검은 레터박스 띠가 없다
    card = re.search(r'#hd-card \{[^}]*\}', index).group(0)
    assert "top: 44px" in card and "height: 246px" in card and config.MOTION_HARU_PANEL_COLOR in card   # 무대 위 y<=320 에 뜬 카드
    assert 44 + 246 <= 320 and f"border-bottom: 8px solid {config.MOTION_HARU_TITLE_ACCENT}" in card
    assert index.count('class="l1"') == 1 and index.count('class="l2"') == 1 and "font-size: 62px" in index and "font-size: 74px" in index
    assert "#eef1f6" in index   # 무대와 같은 밝은 배경
    panel = re.search(r'#ca-panel \{[^}]*\}', cast).group(0)
    assert f"top: {config.MOTION_HARU_CAST_PANEL_TOP}px" in panel and "border-radius" in panel and 'id="ca-panel"' in cast
    assert cast.index('id="ca-panel"') < cast.index('id="ca-f"')   # 캐릭터 뒤에 깔린다
    assert config.MOTION_HARU_CAST_PANEL_TOP + config.MOTION_HARU_CAST_PANEL_HEIGHT <= 1920
    assert re.search(r'\.cap \{ top: 1150px; \}', read("compositions/captions.html"))   # 화자 자막은 무대와 패널 사이


def test_general_motion_still_uses_the_letterbox(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "speech_spans", lambda path, total: [(0.0, total)])
    monkeypatch.setattr(build, "_dur", lambda path: 0.5)
    d = schema.normalize_motion_directive(USED["directive"], USED.get("fact_sheet"), USED.get("broker", ""))
    build.build_project(d, tmp_path / "p", USED.get("meta") or {}, tts_fn=lambda t, o, preset: 2.0)
    index = (tmp_path / "p" / "index.html").read_text(encoding="utf-8")
    assert 'id="lb-top"' in index and 'id="lb-bot"' in index and "hd-card" not in index


# ── 막대 부호: 근거가 △·▼·(-) 로 적힌 음수일 때 부호 없는 막대 값은 반대 방향으로 그려졌다 ──
@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
@pytest.mark.parametrize("neg", ["외국인 △224조", "외국인 ▼224조", "외국인 (-)224조", "외국인 - 224조", "외국인 ▽224조"])
def test_unsigned_bar_value_against_marked_negative_fact_falls_back(template, form, neg):
    items = [{"label": "외국인", "value": "224조"}, {"label": "기관", "value": "50조"}]
    fell, _ = _bars(template, items, f"{neg}, 기관 50조", form)
    assert fell


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
@pytest.mark.parametrize("fact,shown", [("△224조", "-224조"), ("-224조", "▼224조"), ("▼224조", "△224조"), ("(-)224조", "−224조")])
def test_cross_notation_of_the_same_negative_passes_and_goes_left(template, form, fact, shown):
    items = [{"label": "외국인", "value": shown}, {"label": "기관", "value": "+50조"}]
    fell, widths = _bars(template, items, f"외국인 {fact}, 기관 +50조", form)
    assert not fell and widths[0] > widths[1]


def test_bar_sign_mismatch_warning_is_kept_for_marked_facts():
    raw = {"cuts": [{"narration_ko": "수급을 봅니다.", "source_facts": ["f"], "motion": {"template": "bar_compare", "slots": {
        "title": "t", "items": [{"label": "a", "value": "224조"}, {"label": "b", "value": "50조"}]}}}]}
    d = schema.normalize_motion_directive(raw, {"number_facts": [{"fact_id": "f", "display": "외국인 △224조, 기관 50조"}]})
    assert "motion_bar_sign_mismatch:1:224조" in d["header"]["mode_warnings"]
    assert d["cuts"][0]["motion"]["template"] == "text_card"


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
@pytest.mark.parametrize("rng", ["20~30%", "20-30%", "20% ~ 30%"])
def test_range_value_bar_falls_back(template, form, rng):
    items = [{"label": "a", "value": rng}, {"label": "b", "value": "15%"}]
    assert _bars(template, items, "a 20~30%, b 15%", form)[0]


# ── 수정 사이클 1: 사실별 부호 · 비막대 칸은 base 검문 · 하이픈 불일치 경고 코드 ──
def _real_facts():
    """실제 Fact Sheet 항목 모양(report_factsheet 가 만든 것): display 는 △, 구조화 value 는 부호 없는 224."""
    from engine.report_factsheet import _normalize_number_fact as nf
    return {"number_facts": [nf({"fact_id": "f1", "display": "외국인 △224조", "value": 224, "unit": "조"}, 0),
                             nf({"fact_id": "f2", "display": "기관 50조", "value": 50, "unit": "조"}, 1)]}


def _cut_with(form, template, slots, fs, keys=("f1", "f2")):
    raw = {"cuts": [{"narration_ko": "수급을 봅니다.", "lines": [{"who": "host", "text": "수급을 봅니다."}],
                     "source_facts": list(keys), "motion": {"template": template, "slots": slots}}]}
    d = schema.normalize_motion_directive(raw, fs, "", form=form)
    # 한 컷짜리 시험이라 표지·컷 수 경고는 늘 붙는다 — 숫자·막대 경고만 본다.
    return d["cuts"][0]["motion"]["template"], [w for w in d["header"]["mode_warnings"] if "number" in w or "bar" in w]


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_structured_unsigned_value_cannot_revive_the_positive_direction_of_a_marked_fact(template, form):
    items = [{"label": "외국인", "value": "224조"}, {"label": "기관", "value": "50조"}]
    tpl, warns = _cut_with(form, template, {"title": "t", "items": items}, _real_facts())
    assert tpl == "text_card" and any(w.startswith("motion_bar_sign_mismatch:1:") for w in warns)


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_same_facts_with_the_marked_direction_and_a_separate_positive_fact_still_draw(template, form):
    items = [{"label": "외국인", "value": "△224조"}, {"label": "기관", "value": "50조"}]
    tpl, warns = _cut_with(form, template, {"title": "t", "items": items}, _real_facts())
    assert tpl == template and not warns


def test_separate_positive_fact_with_the_same_number_is_not_overridden():
    fs = _real_facts()
    fs["number_facts"].append({"fact_id": "f3", "display": "개인 224조", "value": 224, "unit": "조"})
    items = [{"label": "개인", "value": "224조"}, {"label": "기관", "value": "50조"}]
    assert _cut_with(None, "bar_compare", {"title": "t", "items": items}, fs, ("f2", "f3"))[0] == "bar_compare"


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
def test_non_bar_slot_keeps_the_base_gate_for_marked_negative_fact(form):
    slots = {"number": "224", "unit": "조", "label": "순매도"}
    tpl, warns = _cut_with(form, "hook_number", slots, _real_facts(), ("f1",))
    assert tpl == "hook_number" and not warns


@pytest.mark.parametrize("form", [None, config.MOTION_FORM_HARU])
@pytest.mark.parametrize("template", ["bar_compare", "diverging_bar"])
def test_hyphen_mismatch_keeps_the_base_warning_code(template, form):
    items = [{"label": "외국인", "value": "224조"}, {"label": "기관", "value": "50조"}]
    fs = {"number_facts": [{"fact_id": "f1", "display": "외국인 -224조, 기관 50조"}]}
    tpl, warns = _cut_with(form, template, {"title": "t", "items": items}, fs, ("f1",))
    assert tpl == "text_card" and any(w.startswith("motion_number_ungrounded:1:") for w in warns)
    assert not any("bar_sign" in w for w in warns)
