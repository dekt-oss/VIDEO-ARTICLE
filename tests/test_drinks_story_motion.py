"""술째리고 모션그래픽(0098, 2026-12-04 운영자 "주류공장은 모션그래픽이 기본") — 돈·네트워크 0.

① 순수: 자막 덩어리, 장면 부품 규칙, 화면 글자가 대본에서만 나오는지.
② HyperFrames 프로젝트 만들기(렌더 전까지, ffmpeg 있을 때).
③ 설명형 큐의 모션 분기: 지시서(0원) → 렌더(가짜 렌더기) → 파일 등록. 실제 SQL 규칙은 web/lib/drinks/explainerQueue.db.test.ts.
"""
from __future__ import annotations

import json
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


def _main(n, narration, overlays=()):
    return story.stage_rules(n, 5, narration, list(overlays), "아라마사")


def test_rule_stage_follows_script():
    st = [s["stage"] for s in story.directive_slots(SCENES, title="아라마사")]
    assert st[0]["chapter"] == "아라마사" and st[0]["card"]["head"] == "아라마사", "첫 장면 = 표지 카드"
    assert st[-1]["end"] is True
    assert st[1]["year"] == {"to": 1852, "at": "1852년"}, "연도는 굴리기"
    assert st[2]["main"] == {"kind": "stat", "label": "", "value": "6", "unit": "호", "at": "6호"}
    assert st[3]["main"]["kind"] == "chips" and st[3]["main"]["items"][0]["text"] == "기모토", "작은 숫자(5대)보다 용어가 먼저"
    assert _main(1, "그냥 맛있어요.")["main"] == {"kind": "bottle"}


def test_ai_stage_keeps_only_script_words_and_numbers():
    """주욘다이 식 AI 연출안 — 화면 글은 그 장면 나레이션에 낱말 단위로 그대로 있는 말, 장 제목은 대본 낱말로만."""
    narr = "향은 라임, 청사과, 화이트 플라워 같은 상쾌한 과일향이에요."
    raw = {"chapter": "상쾌한 과일향", "card": {"kicker": "향", "head": "상쾌한 과일향", "sub": "라임 같은"},
           "main": {"kind": "list", "items": [{"text": "라임"}, {"text": "청사과"}, {"text": "망고"}]}}
    st, why = story.clean_stage(raw, narr, 2, 5, "아라마사", [], narr)
    assert st["chapter"] == "상쾌한 과일향" and st["card"]["head"] == "상쾌한 과일향" and st["card"]["kicker"] == "향"
    assert st["card"]["sub"] == "", "나레이션에 이어진 말이 아니면 보충 줄도 버린다"
    assert [x["text"] for x in st["main"]["items"]] == ["라임", "청사과"] and any("망고" in w for w in why)
    bad = {"chapter": "100년 비밀", "card": {"head": "수명 연장"}, "main": {"kind": "stat", "value": "99", "label": "도"}}
    st, why = story.clean_stage(bad, "도정율 40퍼센트예요.", 2, 5, "아라마사", [], "도정율 40퍼센트예요.")
    assert st["chapter"] is None and st["card"] is None, "대본 밖 숫자·말은 버린다"
    assert st["main"]["kind"] == "stat" and st["main"]["value"] == "40" and st["main"]["unit"] == "%", "숫자는 대본 숫자로, 퍼센트는 %"
    st, _ = story.clean_stage({"year_to": 1852, "main": {"kind": "stat", "value": "1852"}}, "1852년에 문을 열었어요.", 2, 5, "t", [], "1852년에 문을 열었어요.")
    assert st["year"]["to"] == 1852 and st["main"]["kind"] == "bottle", "같은 숫자를 두 번 보이지 않는다"


@pytest.mark.parametrize("raw", [
    {"card": {"head": "아라마사", "kicker": "세계 최고 사케", "sub": "노벨상 받은 술"}},   # 꾸민 꼬리표·보충 줄
    {"main": {"kind": "chips", "items": ["10도", "852년", "최고"]}},                        # 영하 떼기·숫자 조각·부정 떼기
    {"chapter": "천팔백년 명가"}, {"chapter": "十五度"},                                    # 글자로 쓴 숫자
    {"chapter": "852 아라마사"}, {"chapter": "十五度 아라마사"}, {"chapter": "★★ 아라마사"},   # 장 제목 조각·기호 짜 맞추기
    {"chapter": "10도 보관"}, {"chapter": "최고 아라마사"},
    {"main": {"kind": "list", "items": "최고는아"}}, {"main": {"kind": "list", "items": [{"x": 1}, 3]}},   # 모양이 틀린 목록
    {"year_to": "1990"},
])
def test_ai_stage_cannot_put_words_outside_the_script_on_screen(raw):
    narr = "영하 10도에서 보관해요. 아라마사는 1852년에 문을 열었고, 최고는 아니다."
    st, _ = story.clean_stage(raw, narr, 2, 5, "아라마사", [], narr + " 아라마사")
    shown = [st["chapter"] or "", *(st["card"] or {}).values()] + [x["text"] for x in (st["main"].get("items") or [])]
    for bad in ("세계 최고", "노벨상", "10도", "852", "최고", "천팔백", "十五", "★", "최고는아", "1990"):
        assert not any(bad in str(s) and s != "아라마사" for s in shown), (bad, st)


def test_negation_in_front_is_not_dropped():
    narr = "고도주는 안 상해요. 어린이는 못 마셔요."
    st, _ = story.clean_stage({"main": {"kind": "chips", "items": ["상해요", "마셔요", "고도주"]}}, narr, 2, 5, "t", [], narr)
    assert [x["text"] for x in st["main"]["items"]] == ["고도주"]


def test_broken_stage_shape_never_stops_the_episode():
    slots = story.directive_slots(SCENES, title="아라마사", stages=[{"main": {"kind": "list", "items": {"a": 1}}}, 5, "x", None, []])
    assert len(slots) == len(SCENES) and slots[1]["stage"]["year"]["to"] == 1852


def test_ai_stage_failure_falls_back_to_rules():
    assert story.ask_stages("t", SCENES, lambda **k: "not json") == []
    assert story.ask_stages("t", SCENES, lambda **k: '{"scenes": [{}]}') == [], "장면 수가 다르면 버린다"
    slots = story.directive_slots(SCENES, title="아라마사", stages=[None] * len(SCENES))
    assert slots[1]["stage"]["year"]["to"] == 1852


def test_chapters_change_only_when_story_moves():
    slots = story.directive_slots(SCENES, title="아라마사", stages=[{"chapter": "아라마사"}, {"chapter": "1852 양조장"}, {"chapter": "1852 양조장"}, {}, {"chapter": "댓글"}])
    ep = story.episode_from_slots(slots, title="아라마사", series="story", category="사케")
    assert [c["title"] for c in ep["chapters"]] == ["아라마사", "1852 양조장", "댓글"]
    assert ep["title_accents"] == {"1852": "#FDE68A"}, "장 제목 속 연도는 노란색"


def test_first_scene_is_a_complete_cover_and_count_up_is_valid_js():
    slots = story.directive_slots([{"narration": "아라마사는 1852년에 문을 열었어요."}, {"narration": "한 병에 1,500원이에요."}, {"narration": "끝이에요."}], title="아라마사")
    ep = story.episode_from_slots(slots, title="아라마사", series="story", category="사케")
    first = dict(ep["scenes"][0], _first=True, _beats=[(0.2, 2.0, "아라마사는 1852년에 문을 열었어요.")])
    body, js, *_ = story.story_stage(first, [0.2])
    assert js == [] and "1852</span>" in body, "첫 프레임에 연도·카드가 다 보인다"
    second = dict(ep["scenes"][1], _first=False, _beats=[(0.15, 2.0, "한 병에 1,500원이에요.")])
    _, js, *_ = story.story_stage(second, [0.15])
    sets = [x for x in js if "innerText" in x]
    assert sets and all(re.fullmatch(r'tl\.set\("#@scene@-sv", \{ innerText: "[\d,]+" \}, [\d.]+\);', x) for x in sets), sets[:2]
    assert '"1,500"' in sets[-1], "끝 값은 쉼표까지 대본과 같게"


def test_old_part_directive_still_renders_with_rules():
    ep = story.episode_from_slots([{"n": 1, "narration": "아라마사예요.", "beats": ["아라마사예요."], "part": {"part": "hook"}},
                                   {"n": 2, "narration": "1852년에 열었어요.", "beats": ["1852년에 열었어요."], "part": {"part": "number"}}],
                                  title="아라마사", series="", category="사케")
    assert ep["scenes"][1]["slots"]["year"]["to"] == 1852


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
    assert d["staged"] is False and d["slots"][1]["stage"]["year"]["to"] == 1852 and d["slots"][-1]["stage"]["end"] is True


def test_motion_directive_uses_ai_stage_once_and_drops_made_up_words(monkeypatch):
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": []})())
    calls = []

    def fake(**k):
        calls.append(k)
        scenes = [{"chapter": "아라마사", "card": {"head": "아라마사"}}, {"chapter": "1852 시작", "year_to": 1852, "card": {"kicker": "창업", "head": "아키타의 양조장"}},
                  {"main": {"kind": "chips", "items": ["6호 효모", "만들어낸 말"]}}, {"main": {"kind": "chips", "items": ["기모토"]}}, {}]
        return json.dumps({"scenes": scenes}, ensure_ascii=False)
    d = q.build_motion_directive(_job("explainer_plan"), fake)
    assert len(calls) == 1 and d["staged"] is True
    assert d["slots"][1]["stage"]["card"]["head"] == "아키타의 양조장"
    assert [x["text"] for x in d["slots"][2]["stage"]["main"]["items"]] == ["6호 효모"]
    assert any("만들어낸 말" in w for w in d["warnings"])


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
        assert episode["scenes"][1]["slots"]["year"]["to"] == 1852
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
    st = story.stage_rules(1, 3, narration, [], "t")
    got = st["main"]
    if part["part"] == "still":
        assert got == {"kind": "bottle"} and st["year"] is None
    elif part["part"] == "number" and part["unit"] == "년":
        assert st["year"]["to"] == int(part["value"])
    elif part["part"] == "number":
        assert (got["kind"], got["value"]) == ("stat", part["value"])
    else:
        assert got["kind"] == "chips" and [x["text"] for x in got["items"]] == part["terms"]


def test_overlays_come_in_every_shape_and_never_as_single_letters():
    assert story.overlay_texts("아라마사 1852") == ["아라마사 1852"]
    assert story.overlay_texts('["기모토", "6호 효모"]') == ["기모토", "6호 효모"]
    assert story.overlay_texts([{"text": None}, {"text": "기모토"}, None, ""]) == ["기모토"]
    slots = story.directive_slots([{"narration": "처음"}, {"narration": "기모토 방식이에요.", "overlays": "기모토"}, {"narration": "끝"}])
    assert slots[1]["stage"]["main"]["items"][0]["text"] == "기모토"
    # 나레이션에 없는 글자칸(근거 검사 밖)은 카드가 되지 않는다(코덱스 ❌)
    slots = story.directive_slots([{"narration": "처음"}, {"narration": "그냥 맛있어요.", "overlays": "수명 100년 증가"}, {"narration": "끝"}])
    assert slots[1]["stage"]["main"] == {"kind": "bottle"}


def test_render_failure_keeps_the_reason_and_allows_retry(monkeypatch):
    monkeypatch.setattr(q.script_check, "check", lambda spec: type("R", (), {"blocks": []})())
    d = q.build_motion_directive(_job("explainer_plan"))
    monkeypatch.setattr(story, "render", lambda *a, **k: (_ for _ in ()).throw(ValueError("duration_invalid: 200s")))
    rpc = Rpc(d)
    q.process_explainer_job(_job("explainer_render"), rpc, Storage(), deps=q.Deps(tts_fn=_tone))
    fin = [p for fn, p in rpc.calls if fn in ("drinks_finish_render", "drinks_explainer_finish_job")]
    assert fin and "duration_invalid" in str(fin[-1])
    assert any(fn == "drinks_record_cost" and p["cost"]["kind"] == "tts" for fn, p in rpc.calls), "실패해도 음성 비용은 남긴다"
