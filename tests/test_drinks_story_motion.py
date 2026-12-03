"""술째리고 모션그래픽(0098, 2026-12-04 운영자 "주류공장은 모션그래픽이 기본") — 돈·네트워크 0.

① 순수: 자막 덩어리, 장면 부품 규칙, 화면 글자가 대본에서만 나오는지.
② HyperFrames 프로젝트 만들기(렌더 전까지, ffmpeg 있을 때).
③ 설명형 큐의 모션 분기: 지시서(0원) → 렌더(가짜 렌더기) → 파일 등록. 실제 SQL 규칙은 web/lib/drinks/explainerQueue.db.test.ts.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from engine import config
from engine import drinks_explainer_queue as q
from engine.motion import jjeri_story as story

ROOT = Path(__file__).resolve().parents[1]
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg 없음")
SCENES = [
    {"narration": "아라마사는 왜 요즘 가장 핫한 사케가 됐을까요?"},
    {"narration": "아라마사는 1852년부터 이어진 아키타의 양조장이에요."},
    {"narration": "여기서 처음 찾아낸 효모가 바로 6호 효모예요, 지금도 쓰이는 가장 오래된 협회 효모죠."},
    {"narration": "5대째 사장 사토 유스케는 '기모토'라는 옛 방식을 되살렸어요."},
    {"narration": "여러분은 어떤 사케가 궁금하세요? 댓글로 알려 주세요."},
]


def test_beats_keep_every_letter_and_fit_the_bubble():
    for sc in SCENES:
        beats = story.split_beats(sc["narration"])
        assert "".join(beats).replace(" ", "") == sc["narration"].replace(" ", ""), "글자를 빼거나 더하지 않는다"
        assert all(len(b) <= config.DRINKS_STORY_BEAT_CHARS or " " not in b for b in beats)
    assert story.split_beats("5대째 사장 사토 유스케는 '기모토'라는 옛 방식을 되살렸어요.") == ["5대째 사장 사토 유스케는", "'기모토'라는 옛 방식을 되살렸어요."], "한 낱말만 남는 덩어리 없음"


def test_parts_follow_rules():
    parts = [s["part"] for s in story.directive_slots(SCENES)]
    assert parts[0] == {"part": "hook"} and parts[-1] == {"part": "end"}
    assert parts[1] == {"part": "number", "value": "1852", "unit": "년"}
    assert parts[2] == {"part": "number", "value": "6", "unit": "호"}
    assert parts[3] == {"part": "terms", "terms": ["기모토"]}, "작은 숫자(5대)보다 용어가 먼저"
    assert story.pick_part(1, 3, "그냥 맛있어요.", []) == {"part": "still"}


def test_story_screen_text_comes_from_script():
    """화면 글자(숫자·용어)는 그 장면 나레이션의 일부다 — 지어낸 숫자·용어 없음."""
    for s in story.directive_slots(SCENES):
        p = s["part"]
        if p["part"] == "number":
            assert f"{p['value']}" in s["narration"] and p["unit"] in s["narration"]
        for t in p.get("terms", []):
            assert t in s["narration"]


def test_long_title_moves_to_first_scene_short_title_stays_on_top():
    slots = story.directive_slots(SCENES)
    long = story.episode_from_slots(slots, title="아라마사는 왜 요즘 가장 핫한 사케일까", series="", category="사케")
    assert long["chapters"][0]["title"] == "술째리고" and long["scenes"][0]["slots"]["title"].startswith("아라마사")
    short = story.episode_from_slots(slots, title="아라마사 이야기", series="", category="사케")
    assert short["chapters"][0]["title"] == "아라마사 이야기" and "title" not in short["scenes"][0]["slots"]


def _tone(text, path):
    sec = max(0.8, len(text) / 7.5)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=220:duration={sec}", "-af", "apad=pad_dur=0.2", str(path)], check=True)


@needs_ffmpeg
def test_project_builds_with_every_scene_and_voice(tmp_path):
    ep = story.episode_from_slots(story.directive_slots(SCENES), title="아라마사 이야기", series="story", category="사케")
    info = story.build_project(ep, tmp_path / "p", tts=_tone)
    html = (tmp_path / "p" / "index.html").read_text(encoding="utf-8")
    beats = sum(len(s["beats"]) for s in ep["scenes"])
    assert len(re.findall(r'<audio id="vo\d+"', html)) == beats
    for s in ep["scenes"]:
        assert (tmp_path / "p" / "compositions" / f"{s['id']}.html").is_file()
    assert "1852" in (tmp_path / "p" / "compositions" / "s02.html").read_text(encoding="utf-8")
    lo, hi = config.DRINKS_STORY_RUNTIME
    assert lo <= info["duration"] <= hi
    assert "gsap.min.js" in html and "https://" not in html, "렌더는 인터넷에 기대지 않는다"


# ── ③ 큐 분기 ──────────────────────────────────────────────
def _job(renderer):
    return {"job_id": "j1", "lease_token": "t", "renderer": renderer, "plan_revision_id": "p1",
            "plan": {"scenes": SCENES}, "topic": {"title": "아라마사 이야기", "question": "왜 핫할까?", "categories": ["sake"]},
            "brief": {}, "sources": [], "claims": []}


class Rpc:
    def __init__(self, directive=None, state="assets_complete"):
        self.d, self.state, self.calls, self.saved = directive, state, [], None

    def __call__(self, fn, p):
        self.calls.append((fn, p))
        if fn == "drinks_explainer_job_context":
            return {"episode": {"provider": "motion", "state": self.state, "directive": self.d}}
        if fn == "drinks_explainer_save_directive":
            self.saved = p["directive"]
        if fn == "drinks_explainer_episode_event":
            self.state = p["to_state"]
        if fn == "drinks_register_asset":
            return {"asset_id": f"a{len(self.calls)}"}
        if fn == "drinks_finish_render":
            return {"status": "succeeded", "assets": p["assets"], "qa": p["qa"]}
        return {}


class Storage:
    def __init__(self):
        self.keys = []

    def put(self, path, key, mime):
        self.keys.append(key)
        return key


def test_motion_directive_is_free_and_skips_picture_checks(monkeypatch):
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": []})())
    d = q.build_motion_directive(_job("explainer_plan"))
    assert d["provider"] == config.DRINKS_STORY_PROVIDER == "motion"
    assert d["estimate"]["estimate_usd"] == 0 and d["category"] == "사케"
    assert [s["part"]["part"] for s in d["slots"]] == ["hook", "number", "number", "terms", "end"]


def test_motion_directive_still_blocks_on_script_check(monkeypatch):
    bad = type("F", (), {"code": "forbidden_claim", "scene": 2, "message": "효능"})()
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": [bad]})())
    with pytest.raises(q.dx.ExplainerStop):
        q.build_motion_directive(_job("explainer_plan"))


@needs_ffmpeg
def test_motion_render_registers_video_and_cover_without_buying(tmp_path, monkeypatch):
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": []})())
    d = q.build_motion_directive(_job("explainer_plan"))

    def fake_render(episode, work_dir, tts=None):
        Path(work_dir).mkdir(parents=True, exist_ok=True)
        out = Path(work_dir) / "jjeri-story.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=navy:s=1080x1920:d=2", "-f", "lavfi", "-i", "sine=d=2",
                        "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)], check=True)
        assert episode["scenes"][1]["template"] == "story_number"
        return {"mp4": str(out), "duration": 2.0, "probe": {}, "timeline": {}}
    monkeypatch.setattr(story, "render", fake_render)
    rpc, storage = Rpc(d), Storage()
    out = q.process_explainer_job(_job("explainer_render"), rpc, storage, deps=q.Deps(tts_fn=_tone))
    assert out["status"] == "succeeded", out
    assert rpc.state == "auto_qa_pass" and out["qa"]["variant"] == "motion"
    assert [a["role"] for a in out["assets"]] == ["final_video", "cover"]
    fns = [fn for fn, _ in rpc.calls]
    assert "drinks_hold_spend" not in fns and "drinks_find_generated" not in fns, "모션은 아무것도 사지 않는다"
    reg = [p for fn, p in rpc.calls if fn == "drinks_register_asset"]
    assert all(r["asset"]["rights"] == "generated_local" for r in reg)


def test_migration_0098_contract():
    sql = (ROOT / "supabase" / "migrations" / "0098_drinks_explainer_motion.sql").read_text(encoding="utf-8")
    assert "check (provider in ('omni','veo_fast','clay','motion'))" in sql
    assert "coalesce(v_provider, 'motion')" in sql, "새 편 기본은 모션그래픽"
    assert "perform drinks_fail('nothing_to_buy'" in sql
    assert "grant execute on function drinks_set_publish_targets(jsonb) to service_role" in sql
    assert "from public, anon, authenticated" in sql


@pytest.mark.parametrize("narration,part", [
    ("16세기에 처음 나왔어요.", {"part": "still"}),          # '16세' 아님
    ("6개월 숙성해요.", {"part": "still"}),                  # '6개' 아님
    ("3원칙이 있어요.", {"part": "still"}),                  # '3원' 아님
    ("2도정 쌀이에요.", {"part": "still"}),
    ("1852년부터 이어졌어요.", {"part": "number", "value": "1852", "unit": "년"}),
    ("15%의 알코올이에요.", {"part": "number", "value": "15", "unit": "%"}),
    ("누룩이라는 곰팡이를 써요.", {"part": "terms", "terms": ["누룩"]}),
    ("술이라는 말이 있어요.", {"part": "terms", "terms": ["술"]}),
    ("영하 -10도에서 보관해요.", {"part": "still"}),            # 부호를 떼면 뜻이 바뀐다(코덱스 ❌)
    ("할인율은 10~20%예요.", {"part": "still"}),                # 범위의 끝만 보이면 안 된다
    ("15% 이상이에요.", {"part": "still"}),                     # 한정어를 떼면 안 된다
    ("약 300년 됐어요.", {"part": "still"}),
    ("야마하이라는 방식이에요.", {"part": "terms", "terms": ["야마하이"]}),
])
def test_cards_keep_the_meaning_of_the_script(narration, part):
    """글자가 대본에 있어도 뜻이 바뀌면 안 된다(독립 검사 ❌3)."""
    assert story.pick_part(1, 3, narration, []) == part


def test_overlays_come_in_every_shape_and_never_as_single_letters():
    assert story.overlay_texts("아라마사 1852") == ["아라마사 1852"]
    assert story.overlay_texts('["기모토", "6호 효모"]') == ["기모토", "6호 효모"]
    assert story.overlay_texts([{"text": None}, {"text": "기모토"}, None, ""]) == ["기모토"]
    slots = story.directive_slots([{"narration": "처음"}, {"narration": "기모토 방식이에요.", "overlays": "기모토"}, {"narration": "끝"}])
    assert slots[1]["part"] == {"part": "terms", "terms": ["기모토"]}
    # 나레이션에 없는 글자칸(근거 검사 밖)은 카드가 되지 않는다(코덱스 ❌)
    slots = story.directive_slots([{"narration": "처음"}, {"narration": "그냥 맛있어요.", "overlays": "수명 100년 증가"}, {"narration": "끝"}])
    assert slots[1]["part"] == {"part": "still"}


def test_render_failure_keeps_the_reason_and_allows_retry(monkeypatch):
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": []})())
    d = q.build_motion_directive(_job("explainer_plan"))
    monkeypatch.setattr(story, "render", lambda *a, **k: (_ for _ in ()).throw(ValueError("duration_invalid: 200s")))
    rpc = Rpc(d)
    q.process_explainer_job(_job("explainer_render"), rpc, Storage(), deps=q.Deps(tts_fn=_tone))
    fin = [p for fn, p in rpc.calls if fn in ("drinks_finish_render", "drinks_explainer_finish_job")]
    assert fin and "duration_invalid" in str(fin[-1])
    assert any(fn == "drinks_record_cost" and p["cost"]["kind"] == "tts" for fn, p in rpc.calls), "실패해도 음성 비용은 남긴다"
