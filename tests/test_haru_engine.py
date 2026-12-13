"""대화형(haru) 엔진 — 정규화(숫자 검문·배경 상한·비용), 조립, 배경 사기(실패 1회면 멈춤), 두 공장 배선. 0원."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine import config
from engine.motion import directive as md
from engine.motion import haru, schema

FIX = json.loads((Path(__file__).parent / "fixtures" / "haru_r4.json").read_text(encoding="utf-8"))
FS = {"number_facts": [{"fact_id": "N1", "value": 4.5, "unit": "배", "label": "운임 상승"},
                       {"fact_id": "N2", "value": 29, "unit": "척", "label": "피격 VLCC"}]}


def _obj(**over):
    o = {"header": {"title_lines": ["유조선 운임,", "4.5배 뛰었다"], "tag": "리포트",
                    "cover": {"lines": ["호르무즈", "유조선 운임", "4.5배 상승"], "highlight": "4.5배", "sticker": "누가?"},
                    "backgrounds": [{"key": "Hormuz!", "prompt_en": "a tanker at sea",
                                     "layer": {"erase": "the tanker", "box": [0.25, 0.4, 0.75, 0.72], "smoke": True,
                                               "fx": "fire", "fx_at": [0.5, 0.5]}}]},
         "cuts": [{"bg": "hormuz", "source_facts": ["N1"],
                   "lines": [{"who": "guest", "text": "운임이 4.5배래요!"},
                             {"who": "host", "text": "네, 4.5배예요. 1년 전보다 7.6배고요."}],
                   "motion": {"template": "hook_number", "cue_words": ["4.5배예요"],
                              "slots": {"chip": "운임", "number": "4.5", "unit": "배", "stamp_title": "급등", "stamp_sub": "석 달"}}}]}
    o.update(over)
    return o


def test_line_number_gate_drops_only_the_ungrounded_sentence():
    d = schema.normalize_haru_directive(_obj(), FS)
    host = d["cuts"][0]["lines"][1]["text"]
    assert "4.5배예요" in host and "7.6배" not in host
    assert any(w.startswith("haru_line_number_dropped:1") for w in d["header"]["mode_warnings"])
    assert d["cuts"][0]["motion"]["template"] == "hook_number"      # 근거 있는 칸은 그대로


def test_ungrounded_slot_falls_back_to_text_card_without_digits():
    o = _obj()
    o["cuts"][0]["motion"]["slots"]["number"] = "9.9"
    d = schema.normalize_haru_directive(o, FS)
    m = d["cuts"][0]["motion"]
    assert m["template"] == "text_card" and not any(ch.isdigit() for ch in json.dumps(m["slots"], ensure_ascii=False))


def test_backgrounds_capped_and_layer_validated_and_cost(monkeypatch):
    monkeypatch.setattr(config, "HARU_BG_MOTION_ENABLED", True)
    bgs = [{"key": f"b{i}", "prompt_en": "x", "layer": {"erase": "ship", "box": [0.1, 0.1, 0.9, 0.9]}} for i in range(7)]
    bgs[0]["layer"]["box"] = [0.9, 0.1, 0.1, 0.9]       # 뒤집힌 상자 → 층 없이
    o = _obj()
    o["header"]["backgrounds"] = bgs
    d = schema.normalize_haru_directive(o, FS)
    got = d["header"]["backgrounds"]
    assert len(got) == config.HARU_MAX_BACKGROUNDS
    assert "layer" not in got[0]
    assert sum("layer" in b for b in got) == config.HARU_MAX_LAYERED
    per = config.PRICING[config.SCENE_BG_IMAGE_MODEL]["image_standard"]
    assert d["header"]["cost_plan"]["estimated_total_generation_cost_usd"] == round(per * (5 + 3), 4)
    w = d["header"]["mode_warnings"]
    assert "haru_layer_invalid:b0" in w and "haru_backgrounds_trimmed:7" in w and any(x.startswith("haru_layer_over_cap") for x in w)
    # 존재하지 않는 배경 key 는 비운다
    assert d["cuts"][0]["bg"] == ""


def test_key_sanitized_disclaimer_fixed_per_line():
    o = _obj()
    o["header"]["disclaimer"] = "투자 추천!"                # LLM 이 바꾸지 못한다
    d = schema.normalize_haru_directive(o, FS, line="paper")
    assert d["header"]["backgrounds"][0]["key"] == "hormuz" and d["cuts"][0]["bg"] == "hormuz"
    assert d["header"]["disclaimer"] == config.HARU_DISCLAIMER["paper"]
    assert d["header"]["version_type"] == config.HARU_VERSION and d["header"]["line"] == "paper"


def test_paper_numbers_key_resolves_to_sentence_list():
    facts, missing = schema.resolve_facts(["numbers[0]"], {"numbers": ["참가자 1,200명 중 30%"]})
    assert facts == ["참가자 1,200명 중 30%"] and not missing


def test_prompt_formats_cleanly_for_both_lines():
    for line, word in (("report", "증권사 리포트"), ("paper", "논문")):
        s = md.haru_system(line)
        assert word in s and "hook_number" in s and "{source}" not in s and "{templates}" not in s
        assert '"who": "guest|host"' in s


def test_build_project_r4_fixture_offline(tmp_path):
    calls = []

    def tts(text, who, out, mult):
        calls.append((who, mult))
        Path(out).write_bytes(b"")
        return 2.0
    info = haru.build_project(FIX, tmp_path / "p", {}, tts=tts, fetch=None)
    n_lines = sum(len(c["lines"]) for c in FIX["cuts"])
    assert len(calls) == n_lines and len(info["cut_map"]) == len(FIX["cuts"])
    assert info["total_sec"] > 2.0 * n_lines
    comp = tmp_path / "p" / "compositions"
    for f in ("frame.html", "cover.html", "captions.html", "cast.html", "s1.html"):
        assert (comp / f).exists(), f
    assert any(m == config.HARU_SPEED_NUMBERS for _, m in calls)      # 숫자 몰린 줄은 더 빠르게


def test_asset_fetch_stops_buying_after_first_failure(tmp_path, monkeypatch):
    from engine import asset_cache, cost as cost_ledger, scene_layers
    monkeypatch.setattr(asset_cache, "get", lambda *a: None)
    monkeypatch.setattr(asset_cache, "upload", lambda *a: "https://x")
    monkeypatch.setattr(asset_cache, "put", lambda *a: None)
    ledger = []
    monkeypatch.setattr(cost_ledger, "record", lambda row: ledger.append(row))
    tries = []

    def gen(prompt, out, post=None):
        tries.append(prompt)
        if prompt == "boom":
            raise RuntimeError("429")
        Path(out).write_bytes(b"png")
    monkeypatch.setattr(scene_layers, "gen_scene_image", gen)
    fetch, spent = haru.asset_fetch("report", "d1", "j1")
    assert fetch(0, {"key": "a", "prompt_en": "ok"}, tmp_path)["img"]
    assert fetch(1, {"key": "b", "prompt_en": "boom"}, tmp_path)["img"] is None
    assert fetch(2, {"key": "c", "prompt_en": "never"}, tmp_path)["img"] is None
    assert tries == ["ok", "boom"] and spent["bought"] == 1 and len(ledger) == 1
    assert ledger[0]["render_job_kind"] == "report" and ledger[0]["directive_id"] is None   # 리포트 FK 경계
    assert spent["failed"].startswith("scene_bg:1")


def test_asset_fetch_cache_lookup_error_never_buys(tmp_path, monkeypatch):
    from engine import asset_cache, scene_layers

    def boom(*a):
        raise RuntimeError("db down")
    monkeypatch.setattr(asset_cache, "get", boom)
    monkeypatch.setattr(scene_layers, "gen_scene_image", lambda *a, **k: pytest.fail("캐시를 못 봤는데 샀다"))
    fetch, _ = haru.asset_fetch("paper", "d1", "j1")
    with pytest.raises(RuntimeError):
        fetch(0, {"key": "a", "prompt_en": "x"}, tmp_path)


def test_both_factories_dispatch_haru(monkeypatch):
    from engine import directive as paper_directive, report_directive
    seen = []

    def fake(draft_row, *, line, broker="", model=None):
        seen.append(line)
        return {"version_type": "haru", "header": {"mode_warnings": []}, "cuts": []}
    monkeypatch.setattr(md, "generate_haru", fake)
    monkeypatch.setattr(report_directive, "_generate_with_retry", lambda *a, **k: pytest.fail("그림 버전 경로"))
    monkeypatch.setattr(paper_directive, "_generate_with_retry", lambda *a, **k: pytest.fail("그림 버전 경로"))
    monkeypatch.setattr(report_directive.grounding, "attach_report_warning", lambda *a, **k: None)
    report_directive.generate({"fact_sheet": {}}, config.HARU_VERSION, {"broker": "B"})
    paper_directive.generate({"fact_sheet": {}}, config.HARU_VERSION)
    assert seen == ["report", "paper"]


def test_render_jobs_route_haru_to_shared_runner(monkeypatch):
    from engine import db, render, report_db, report_render
    ran = []
    monkeypatch.setattr(haru, "run_job", lambda kind, *a, **k: ran.append((kind, k["dest"])) or "url")
    d = {"version_type": "haru", "header": {"version_type": "haru"}, "cuts": []}
    monkeypatch.setattr(report_db, "get_report_directive", lambda _id: d)
    monkeypatch.setattr(report_db, "update_report_directive_status", lambda *a: None)
    monkeypatch.setattr(report_db, "get_report", lambda _id: {})
    monkeypatch.setattr(report_db, "get_report_draft", lambda _id: {})
    monkeypatch.setattr(db, "get_directive", lambda _id: dict(d))
    monkeypatch.setattr(db, "update_directive_status", lambda *a: None)
    monkeypatch.setattr(render, "attach_fact_sheet", lambda x: None)
    report_render.process_job("j1", "d1")
    render.process_job("j2", "d2")
    assert ran == [("report", "report/d1/j1_ko.mp4"), ("paper", "d2/j2_ko.mp4")]


def test_chaining_allows_haru_on_both_lines(monkeypatch):
    from engine import draft, report_draft
    monkeypatch.setattr(config, "DRAFT_CHAINS_DIRECTIVE", True)
    assert draft.requested_versions({"version_types": ["haru", "bogus"]}) == ["haru"]
    assert report_draft.requested_versions({"version_types": ["haru", "motion"]}) == ["haru", "motion"]


def test_tags_pass_number_gate_and_sloppy_seconds_do_not_crash():
    o = _obj()
    o["header"]["tag"] = "반도체 · 영업익 15조"
    o["header"]["cover"]["tag"] = "운임 99배"
    o["cuts"][0]["estimated_sec"] = "7초"
    d = schema.normalize_haru_directive(o, FS)
    assert "15조" not in d["header"]["tag"] and "99배" not in d["header"]["cover"]["tag"]
    assert d["cuts"][0]["estimated_sec"] == 7


def test_layer_cut_failure_falls_back_to_flat_image(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "HARU_BG_MOTION_ENABLED", True)
    from engine import asset_cache, cost as cost_ledger, scene_layers
    monkeypatch.setattr(asset_cache, "get", lambda *a: None)
    monkeypatch.setattr(asset_cache, "upload", lambda *a: "https://x")
    monkeypatch.setattr(asset_cache, "put", lambda *a: None)
    monkeypatch.setattr(cost_ledger, "record", lambda row: None)
    monkeypatch.setattr(scene_layers, "gen_scene_image", lambda p, out, post=None: Path(out).write_bytes(b"png"))
    monkeypatch.setattr(scene_layers, "gen_plate", lambda s, e, out, post=None: Path(out).write_bytes(b"png"))
    monkeypatch.setattr(scene_layers, "write_layers", lambda *a: (_ for _ in ()).throw(ImportError("cv2")))
    fetch, spent = haru.asset_fetch("paper", "d1", "j1")
    got = fetch(0, {"key": "a", "prompt_en": "x", "layer": {"erase": "ship", "box": [0.1, 0.1, 0.9, 0.9]}}, tmp_path)
    assert got["img"] and got["layers"] is None and spent["bought"] == 2


_BG_ARGS = ([("a", 0.0, 5.0), ("b", 5.0, 9.0)], {"a": {"img": "a.png", "layers": "nowhere"}, "b": {"img": "b.png"}}, {"a": {}})


def test_bg_is_still_by_default():
    _, body, js = haru._bg_html(*_BG_ARGS)
    assert body.count("<img") == 2 and "scale" not in js and "opacity" in js
    d = schema.normalize_haru_directive(_obj(), FS)
    assert "layer" not in d["header"]["backgrounds"][0]
    from engine.motion import directive
    for line in ("report", "paper"):
        assert "layer" not in directive.haru_system(line) and '"prompt_en": "<영어>"}]}' in directive.haru_system(line)


def test_bg_still_never_buys_a_plate_for_old_directives(tmp_path, monkeypatch):
    from engine import asset_cache, cost as cost_ledger, scene_layers
    monkeypatch.setattr(asset_cache, "get", lambda *a: None)
    monkeypatch.setattr(asset_cache, "upload", lambda *a: "https://x")
    monkeypatch.setattr(asset_cache, "put", lambda *a: None)
    monkeypatch.setattr(cost_ledger, "record", lambda row: None)
    monkeypatch.setattr(scene_layers, "gen_scene_image", lambda p, out, post=None: Path(out).write_bytes(b"png"))
    monkeypatch.setattr(scene_layers, "gen_plate", lambda *a, **k: pytest.fail("배경판을 샀다"))
    fetch, spent = haru.asset_fetch("paper", "d1", "j1")
    got = fetch(0, {"key": "a", "prompt_en": "x", "layer": {"erase": "ship", "box": [0.1, 0.1, 0.9, 0.9]}}, tmp_path)
    assert got["img"] and got["layers"] is None and spent["bought"] == 1


def test_bg_motion_can_be_turned_back_on(monkeypatch):
    monkeypatch.setattr(config, "HARU_BG_MOTION_ENABLED", True)
    assert "scale:1.12" in haru._bg_html([("b", 0.0, 4.0)], {"b": {"img": "b.png"}}, {})[2]
