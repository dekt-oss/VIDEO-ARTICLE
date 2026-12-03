"""주류 소재 자동 개발 워커(0단계) — 모델·네트워크 호출 0. 모든 모델 호출은 주입한 가짜 함수다.

지키는 것: 원문 인용은 글자 그대로만 통과 · 근거 부족이면 쓰지 않고 멈춤 · 승인된 핵심 주장만으로 대본 · 막히면 한 번만 다시 쓰고 그래도 막히면 저장 안 함
          · 결재가 없으면 모델을 한 번도 안 부름 · 상한은 DB 가 거절 · 손으로 만든 통과 사례는 통과, 사고 났던 사례는 막힘(재생).
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from engine import config
from engine import drinks_develop as dd
from engine import drinks_script_check as sc
from engine.drinks_collect import DbError

ROOT = Path(__file__).resolve().parents[1]
GOLD_WHISKY = json.loads((ROOT / "docs" / "drinks-pilot" / "whisky-water-v1.json").read_text(encoding="utf-8"))
GOLD_SAKE = json.loads((ROOT / "docs" / "drinks-pilot" / "gi-sake-v1.json").read_text(encoding="utf-8"))
FIX = ROOT / "tests" / "fixtures" / "drinks_scripts"
SQL = (ROOT / "supabase" / "migrations" / "0060_drinks_develop.sql").read_text(encoding="utf-8")

TOPIC = {"id": "t1", "title": "위스키에 물 한두 방울", "question": "위스키 고수들은 왜 물을 한두 방울 넣을까?", "categories": ["whisky"],
         "status": "researching", "version": 3, "target_subject": "whisky", "angle": None}
# 원문 = 손으로 만든 사례의 인용들을 이어 붙인 글(글자 그대로 들어 있는 인용을 시험하기 위해)
QUOTES = [c["original_quote"] for c in GOLD_WHISKY["claims"] if "…" not in c["original_quote"]]
BODY = " ".join(QUOTES) + " " + ("Additional background sentence about whisky production and maturation in oak casks. " * 3)


# ── 가짜 DB(RPC) ──────────────────────────────────────────────

class FakeRpc:
    """0060 함수의 동작을 흉내 낸다: 결재 남은 금액·요청 1건 상한·호출 횟수·취소. 호출 이름을 순서대로 기록한다."""

    def __init__(self, *, sources=None, cap=1.0, cancel_after=None):
        self.sources = sources if sources is not None else []
        self.cap = cap
        self.held = {}
        self.settled = 0.0
        self.names: list[str] = []
        self.calls: list[tuple[str, dict]] = []
        self.saved_evidence = None
        self.saved_plan = None
        self.finish = None
        self.added: list[dict] = []
        self.linked: list[str] = []
        self.settles: list[dict] = []
        self.holds = 0
        self.cancel_after = cancel_after
        self.beats = 0

    def __call__(self, fn, p):
        self.names.append(fn)
        self.calls.append((fn, p))
        return getattr(self, fn)(p)

    def drinks_develop_sources(self, p):
        return self.sources

    def drinks_heartbeat_develop(self, p):
        self.beats += 1
        return {"cancel_requested": self.cancel_after is not None and self.beats > self.cancel_after}

    def drinks_develop_hold(self, p):
        committed = sum(self.held.values()) + self.settled
        if self.holds >= config.DRINKS_DEVELOP_MAX_HOLDS_PER_REQUEST:
            raise DbError("hold_limit", "호출 횟수 상한")
        if committed + p["est_usd"] > config.DRINKS_DEVELOP_MAX_USD_PER_REQUEST:
            raise DbError("request_cap_exceeded", "요청 상한")
        if committed + p["est_usd"] > self.cap:
            raise DbError("budget_exceeded", "결재 금액 초과")
        self.holds += 1
        hid = f"h{self.holds}"
        self.held[hid] = p["est_usd"]
        return {"hold_id": hid}

    def drinks_develop_settle(self, p):
        est = self.held.pop(p["hold_id"])
        self.settles.append(p)
        if p["outcome"] == "settled":
            self.settled += p["actual_usd"]
        return {"hold_id": p["hold_id"], "est": est}

    def drinks_develop_link_snapshot(self, p):
        self.linked.append(p["snapshot_id"])
        return {"snapshot_id": p["snapshot_id"], "role": "evidence"}

    def drinks_develop_add_source(self, p):
        self.added.append(p["source"])
        return {"snapshot_id": f"new{len(self.added)}", "role": "evidence"}

    def drinks_develop_save_evidence(self, p):
        self.saved_evidence = p
        return {"review_id": "rv1", "quote_check": {"matched": len(p["evidence_pack"]["claims"]), "unmatched": 0, "not_checked": 0}}

    def drinks_develop_save_plan(self, p):
        self.saved_plan = p
        return {"revision_id": "pl1", "coverage": {}}

    def drinks_finish_develop(self, p):
        self.finish = p
        return {"status": p["outcome"]}

    # 0076: 요청 부가 정보(수정 지시·보관 결과)·자동 복구 훑기. 기본은 "없음".
    context: dict = {}
    recovered: list = []

    def drinks_develop_context(self, p):
        return self.context

    def drinks_studio_recover_all(self, p):
        return {"recovered": self.recovered}


def src_row(title="논문 A", *, body=BODY, linked=True, role="evidence", kind="expert", sid="s1", url="https://example.org/a"):
    return {"snapshot_id": sid, "canonical_url": url, "title": title, "publisher": "Sci Rep", "source_kind": kind, "rights_status": "quote_ok",
            "usage_terms": "CC BY 4.0", "linked": linked, "role": role if linked else None, "body_text": body, "depth": "full_text"}


def job(kind="evidence", budget="b1", **kw):
    j = {"request_id": "q1", "lease_token": "lt", "kind": kind, "budget_id": budget, "topic": TOPIC, "budget": {"remaining_usd": 1}}
    j.update(kw)
    return j


def fake_extract(quotes, calls=None):
    def f(question, text):
        if calls is not None:
            calls.append(text)
        return [{"text": f"주장 {'가나다라마바사아자차'[i - 1]}", "original_quote": q, "claim_type": "process"} for i, q in enumerate(quotes, 1)]
    return f


def boom(*a, **k):
    raise AssertionError("모델을 부르면 안 됩니다")


def no_verdicts(topic, context, claims):
    """AI 사실 확인 가짜 — 판정 0건(아무것도 '확인됨'이 되지 않는다). 판정 규칙은 tests/test_drinks_factcheck.py 가 잰다."""
    return {"assertions": [], "claim_checks": []}


def all_verified(topic, context, claims):
    """AI 사실 확인 가짜 — 사실 주장 전부가 맞다고 판정(0076: 확인된 주장만 핵심 주장이 되므로 기본값은 이것)."""
    ids = [c["claim_id"] for c in claims if c["claim_type"] != "opinion"]
    return {"assertions": [{"assertion_ko": "사람들의 믿음", "verdict": "TRUE", "claim_ids": ids, "reason_ko": "인용이 그렇게 말함"}],
            "claim_checks": [{"claim_id": i, "faithful": True} for i in ids]}


@pytest.fixture(autouse=True)
def _old_short_shape(monkeypatch):
    """이 파일의 금본위 사례(whisky-water-v1)와 사고 사례들은 2026-11-02 이전 모양(5~7장면·30~40초·시각 주장표 없음)이다.
    그 사례들로 재는 규칙(인용·근거·재작성·결재)은 길이와 무관하므로 옛 모양으로 고정해 그대로 잰다.
    설명형 길이·시각 주장표는 tests/test_drinks_explainer.py 가 기본값으로 잰다."""
    monkeypatch.setattr(config, "DRINKS_DEVELOP_SCENES", (5, 7))
    monkeypatch.setattr(config, "DRINKS_DEVELOP_SECONDS", (30.0, 40.0))
    monkeypatch.setattr(config, "DRINKS_DEVELOP_EXPLAINER_CONTRACT", False)


def deps(**kw):
    base = {"extract_claims": boom, "write_plan": boom, "jev_check": lambda n, s: None, "fetcher_factory": lambda hosts: boom(), "reframe": boom,
            "factcheck": all_verified}
    base.update(kw)
    return dd.Deps(**base)


# ── 원문 인용 대조 ─────────────────────────────────────────────

def test_verify_quote_exact_and_whitespace_case_normalized_but_not_paraphrase():
    src = "Whisky enthusiasts often also add a few drops of water to the spirit before drinking in order to further enhance the taste."
    assert dd.verify_quote("Whisky enthusiasts often also add a few drops of water to the spirit", src)
    assert dd.verify_quote("whisky  enthusiasts\n often also add a few drops\tof water to the spirit", src), "공백·대소문자 차이는 무시"
    assert dd.verify_quote("Whisky enthusiasts often also add a few drops of water to the spirit".replace(" ", " "), src), "모델 인용의 NBSP 는 정리해 준다"
    assert not dd.verify_quote("Whisky lovers often also add a few drops of water to the spirit", src), "단어를 바꾼 풀어쓰기는 불일치"
    assert not dd.verify_quote("Whisky enthusiasts often add a few drops of water to the spirit", src), "단어를 빼도 불일치"
    assert not dd.verify_quote("a few drops", src), "너무 짧은 인용은 거절"
    assert not dd.verify_quote("Whisky enthusiasts often also add … before drinking in order to further", src), "줄임표로 이은 발췌는 거절"
    assert not dd.verify_quote("위스키 애호가들은 마시기 전에 물을 몇 방울 넣곤 한다는 번역", src)
    assert not dd.verify_quote("x" * 600, "x" * 600), "너무 긴 인용도 거절"


def test_verify_quote_is_not_more_lenient_than_the_db_on_the_source_side():
    nbsp_src = "Whisky enthusiasts often also add a few drops of water to the spirit"
    assert not dd.verify_quote("Whisky enthusiasts often also add a few drops of water", nbsp_src), "원문 쪽 NBSP 는 DB 도 같은 공백으로 안 본다 — 통과시키지 않는다"
    assert dd.verify_quote("Whisky enthusiasts often also add a few drops of water", dd.clean_source_text(nbsp_src)), "보관 전에 정리한 본문은 통과"


def test_verify_claims_drops_and_counts_each_reason():
    q = QUOTES[0]
    raw = [{"text": "맞는 주장", "original_quote": q, "claim_type": "process"},
           {"text": "같은 인용 또 한 번", "original_quote": q, "claim_type": "process"},
           {"text": "지어낸 인용", "original_quote": "This sentence is nowhere in the source text at all", "claim_type": "process"},
           {"text": "형식 잘못", "original_quote": QUOTES[1], "claim_type": "advice"},
           {"text": "환산한 숫자 45%", "original_quote": QUOTES[1], "claim_type": "product_fact"},
           {"text": "", "original_quote": QUOTES[1], "claim_type": "process"}, "not a dict"]
    kept, dropped = dd.verify_claims(raw, BODY)
    assert [k["text"] for k in kept] == ["맞는 주장"]
    assert dropped == {"duplicate_quote": 1, "quote_not_in_source": 1, "bad_type": 1, "number_not_in_quote": 1, "empty": 1, "not_object": 1}


# ── 근거 초안 ──────────────────────────────────────────────────

def test_evidence_keeps_only_verified_quotes_links_used_sources_and_saves_a_draft():
    rpc = FakeRpc(sources=[src_row(), src_row("쓸모없는 글", sid="s2", body="Nothing relevant here. " * 30)])
    seen = []
    ex = fake_extract(QUOTES[:4] + ["Invented sentence that the model made up and is not in the source"], seen)
    res = dd.process_job(job(), rpc, deps(extract_claims=lambda q, t: ex(q, t) if t == BODY[: len(t)] and "Nothing relevant" not in t else []))
    assert res["status"] == "succeeded"
    assert rpc.finish["outcome"] == "succeeded"
    pack = rpc.saved_evidence["evidence_pack"]["claims"]
    assert [c["claim_id"] for c in pack] == ["c1", "c2", "c3", "c4"]
    assert all(c["support_review"] == "supported" for c in pack), "AI 사실 확인을 통과한 주장만 핵심 주장이 된다(0076)"
    assert [c["source_refs"][0]["original_quote"] for c in pack] == [dd.clean_source_text(q) for q in QUOTES[:4]]
    assert all(c["source_refs"][0]["snapshot_id"] == "s1" for c in pack)
    brief = rpc.saved_evidence["brief"]
    assert brief["selected_claim_ids"] == ["c1", "c2", "c3", "c4"]
    assert brief["required_claims"]["video"] == ["c1", "c2", "c3"] and "core_takeaway" not in brief
    assert rpc.linked == [] and rpc.added == [], "이미 근거 역할로 붙은 출처는 다시 붙이지 않고, 쓸모없던 출처는 붙이지 않는다"
    r = rpc.finish["result"]
    assert r["claims_kept"] == 4 and r["dropped_total"] == 1
    assert {s["title"]: s["claims_kept"] for s in r["sources"]} == {"논문 A": 4, "쓸모없는 글": 0}
    assert r["cost"]["calls"] and r["cost"]["spent_usd"] > 0
    # 호출마다 가잡기 → 확정(출처 2곳 추출 + AI 사실 확인 1회), 승인·제출 함수는 없다
    assert rpc.names.count("drinks_develop_hold") == rpc.names.count("drinks_develop_settle") == 3
    assert r["factcheck"]["status"] == "ok" and r["factcheck"]["auto_supported"] == ["c1", "c2", "c3", "c4"]
    assert r["core_claim_ids"] == ["c1", "c2", "c3", "c4"] and r["excluded"] == []
    assert r["needs_operator"] == [], "사람에게 주장 판정·점수·사용 조건 확인을 넘기지 않는다(0076)"
    assert not any(re.search(r"approve|submit|review_action|plan_action|select", n) for n in rpc.names)


def test_evidence_links_collected_sources_and_adds_new_text_only_when_claims_survive():
    collected = src_row("수집된 공식 글", linked=False, kind="official", sid="s9")
    rpc = FakeRpc(sources=[collected])
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:3])))
    assert res["status"] == "succeeded"
    assert rpc.linked == ["s9"]
    # 수집원 글이 쓸모없으면 붙이지 않는다
    rpc2 = FakeRpc(sources=[src_row("수집된 공식 글", linked=False, kind="official", sid="s9")])
    res2 = dd.process_job(job(), rpc2, deps(extract_claims=lambda q, t: []))
    assert res2["status"] == "blocked" and rpc2.linked == []


def test_evidence_insufficient_blocks_without_writing_and_tells_the_operator_what_to_add():
    rows = [src_row(), src_row("주소만 등록한 출처", sid="s3", body=None, url="https://example.org/meta"),
            src_row("누군가의 후기", sid="s4", kind="community"), src_row("질문 신호 글", sid="s5", role="discovery"),
            src_row("자동 수집 블로그", sid="s6", linked=False, kind="media")]
    rpc = FakeRpc(sources=rows)
    # 주소만 등록한 출처는 내려받아 보고(2026-12-04 코덱스 ❌), 못 받으면 붙여넣으라고 안내한다 — 여기서는 내려받기 도구가 없다.
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:2]), fetcher_factory=lambda hosts: None))   # 2건 < 최소 3건
    assert res["status"] == "blocked"
    f = rpc.finish
    assert f["outcome"] == "blocked" and f["error_code"] == "evidence_insufficient"
    assert rpc.saved_evidence is None, "근거 부족이면 아무 근거도 쓰지 않는다"
    msg = f["error_message"]
    assert "2건" in msg and "출처 추가" in msg and "붙여넣" in msg
    assert "주소만 등록한 출처" in msg and "본문이 없고" in msg
    assert "누군가의 후기" in msg and "질문·인기 신호" in msg and "자동 수집 블로그" in msg
    assert f["result"]["claims_kept"] == 2 and f["result"]["skipped"]


def test_evidence_with_no_usable_source_never_calls_the_model():
    rpc = FakeRpc(sources=[])
    res = dd.process_job(job(), rpc, deps())
    assert res["status"] == "blocked" and rpc.finish["error_code"] == "evidence_insufficient"
    assert "하나도 없었습니다" in rpc.finish["error_message"]
    assert "drinks_develop_hold" not in rpc.names


# ── 비용 장치 ──────────────────────────────────────────────────

def test_without_budget_no_model_call_and_no_hold():
    rpc = FakeRpc(sources=[src_row()])
    for kind in ("evidence", "plan"):
        rpc = FakeRpc(sources=[src_row()])
        res = dd.process_job(job(kind, budget=None, review={"claims": []}), rpc, deps())
        assert res["status"] == "blocked"
        assert rpc.finish["error_code"] == "budget_missing"
        assert "drinks_develop_hold" not in rpc.names and "drinks_develop_sources" not in rpc.names


def test_ledger_refuses_without_budget_even_if_called_directly():
    called = []
    led = dd.Ledger(FakeRpc(), {"request_id": "q", "lease_token": "l"}, None)
    with pytest.raises(dd.DevelopError) as e:
        led.run("m", 0.01, lambda: called.append(1), "x")
    assert e.value.code == "budget_missing" and not called


def test_db_cap_refusal_stops_the_job_before_the_model_is_called():
    rpc = FakeRpc(sources=[src_row()], cap=0.001)
    called = []
    res = dd.process_job(job(), rpc, deps(extract_claims=lambda q, t: called.append(1) or []))
    assert res["status"] == "blocked" and rpc.finish["error_code"] == "budget_exceeded" and not called


def test_request_cap_is_enforced_by_the_db_not_the_worker():
    rpc = FakeRpc(sources=[src_row(sid=f"s{i}", title=f"출처 {i}") for i in range(4)], cap=100)
    n = []
    big = dd.Deps(extract_claims=lambda q, t: n.append(1) or [], write_plan=boom)
    orig = dd.estimate_usd
    try:
        dd.estimate_usd = lambda *a, **k: 0.3   # 호출 1회 예상이 크면 두 번째 가잡기부터 요청 상한(0.5)에 걸린다
        res = dd.process_job(job(), rpc, big)
    finally:
        dd.estimate_usd = orig
    assert len(n) == 1, "두 번째 출처는 호출 전에 DB 가 거절했다"
    assert rpc.finish["error_code"] == "request_cap_exceeded" and res["status"] == "blocked"


def test_failed_model_call_releases_the_hold():
    rpc = FakeRpc(sources=[src_row()])

    def fail(q, t):
        raise RuntimeError("503")

    res = dd.process_job(job(), rpc, deps(extract_claims=fail))
    assert res["status"] == "failed" and rpc.finish["error_code"] == "worker_error"
    assert [s["outcome"] for s in rpc.settles] == ["released"] and rpc.settled == 0


def test_cancel_stops_before_the_next_step():
    rpc = FakeRpc(sources=[src_row()], cancel_after=1)
    res = dd.process_job(job(), rpc, deps(extract_claims=boom))
    assert res["status"] == "failed" and rpc.finish["error_code"] == "canceled"


def test_estimates_are_positive_upper_bounds_and_unknown_models_are_refused():
    e = dd.estimate_usd(config.DRINKS_DEVELOP_PLAN_MODEL, 8000, config.DRINKS_DEVELOP_PLAN_MAX_TOKENS)
    assert 0.005 < e < config.DRINKS_DEVELOP_MAX_USD_PER_REQUEST   # Haiku 5.5(2026-12-03) — 상한 예상이 0 이 아니고 요청 상한 안
    # gemini 는 결제 실패 시 deepseek 로 갈아타므로, 더 비싼 쪽 단가로 센다
    g = dd.estimate_usd("gemini-2.5-flash", 40000, config.DRINKS_DEVELOP_EXTRACT_MAX_TOKENS)
    only_gemini = (40000 / config.DRINKS_DEVELOP_CHARS_PER_TOKEN) * 0.30e-6 + config.DRINKS_DEVELOP_EXTRACT_MAX_TOKENS * 2.5e-6
    assert g > only_gemini
    with pytest.raises(dd.DevelopError) as exc:
        dd.estimate_usd("made-up-model", 10, 10)
    assert exc.value.code == "price_unknown"
    # 평소 두 단계가 요청 상한 안에 들어온다
    assert 4 * g + 2 * e < config.DRINKS_DEVELOP_MAX_USD_PER_REQUEST * 1.5


def test_capture_usage_sums_real_usage_without_hiding_the_original_record(monkeypatch):
    from engine import llm

    seen = []
    monkeypatch.setattr(llm, "_record_text_usage", lambda model, usage: seen.append(model))
    with dd.capture_usage() as box:
        llm._record_text_usage("deepseek-v4-pro", {"prompt_tokens": 1000, "completion_tokens": 2000})
    assert seen == ["deepseek-v4-pro"] and box.calls == 1
    assert box.usd == pytest.approx(1000 * 1.32e-6 + 2000 * 3.96e-6)
    assert llm._record_text_usage is not None and getattr(llm._record_text_usage, "__name__", "") != "wrapper"


# ── 제작안 초안 ────────────────────────────────────────────────

def review_from_gold(gold=GOLD_WHISKY):
    claims = [{"claim_id": c["claim_id"], "text": c["text"], "claim_type": "process",
               "source_refs": [{"snapshot_id": "s1", "original_quote": c["original_quote"]}], **({"kind": c["kind"]} if c.get("kind") else {})}
              for c in gold["claims"]]
    return {"review_id": "rv", "brief": {"audience_question": gold["topic"]["question"], "core_takeaway": "물을 조금 타면 향이 산다",
            "selected_claim_ids": [c["claim_id"] for c in claims]}, "claims": claims,
            "core_claim_ids": [c["claim_id"] for c in claims],
            "sources": [{"snapshot_id": "s1", "title": gold["source"]["title"], "publisher": gold["source"]["publisher"], "url": gold["source"]["url"]}]}


def gold_plan(gold=GOLD_WHISKY):
    return {"scenes": copy.deepcopy(gold["scenes"]), "viewer_conclusion": copy.deepcopy(gold.get("viewer_conclusion"))}


def plan_job(review=None, **kw):
    return job("plan", review=review or review_from_gold(), **kw)


def test_explainer_comment_reaches_the_model_and_saves_as_a_rewrite():
    """0078: 릴스 초안에 단 코멘트가 모델 입력에 들어가고, 옛 초안을 대체하는 경로로 저장된다."""
    saved = {}

    class Rpc(FakeRpc):
        context = {"instruction": "2번 장면은 쌀로", "supersedes_plan_id": "old", "current_plan": {"scenes": [{"narration": "옛 대사"}]}}

        def drinks_develop_save_rewrite(self, p):
            saved.update(p)
            return {"revision_id": "pl2", "coverage": {}}

    seen = {}

    def write(question, claims, brief, feedback=None):
        seen["prompt"] = dd.plan_user_prompt(question, claims, brief, feedback)
        return gold_plan()

    res = dd.process_job(plan_job(), Rpc(), deps(write_plan=write))
    assert res["status"] == "succeeded"
    assert "2번 장면은 쌀로" in seen["prompt"] and "옛 대사" in seen["prompt"]
    assert saved["plan_json"]


def test_plan_phase_passes_the_hand_made_gold_plan_and_saves_a_draft_with_a_source_table():
    rpc = FakeRpc()
    seen = {}

    def write(question, claims, brief, feedback=None):
        seen.update(question=question, ids=[c["claim_id"] for c in claims], feedback=feedback)
        return gold_plan()

    res = dd.process_job(plan_job(), rpc, deps(write_plan=write))
    assert res["status"] == "succeeded", rpc.finish
    assert seen["feedback"] is None and seen["ids"] == [c["claim_id"] for c in GOLD_WHISKY["claims"]]
    saved = rpc.saved_plan["plan_json"]
    assert set(saved) == {"scenes", "notes"}, "DB 검증기가 보존하는 칸만 보낸다"
    assert saved["notes"].startswith("시청자 결론(c3·c5)")
    table = rpc.finish["result"]["source_table"]
    assert len(table) == len(GOLD_WHISKY["scenes"])
    s3 = table[2]
    assert [c["claim_id"] for c in s3["claims"]] == ["c9", "c2"] and s3["claims"][0]["quotes"][0]["quote"].startswith("have a typical smoky taste")
    assert s3["claims"][0]["quotes"][0]["source_url"] == GOLD_WHISKY["source"]["url"]
    assert rpc.finish["result"]["rewrites"] == 0 and rpc.finish["result"]["checks"]["ok"] is True
    assert rpc.names.count("drinks_develop_hold") == 1
    assert not any(re.search(r"approve|submit|review_action|plan_action|select", n) for n in rpc.names)


def invented_dosing_plan():
    plan = gold_plan()
    plan["scenes"][3]["narration"] = "60도 위스키라면, 30ml에 물 세 티스푼쯤 타 보세요."
    return plan


def test_check_block_triggers_exactly_one_rewrite_which_gets_the_block_messages_and_then_passes():
    rpc = FakeRpc()
    calls = []

    def write(question, claims, brief, feedback=None):
        calls.append(feedback)
        return invented_dosing_plan() if len(calls) == 1 else gold_plan()

    res = dd.process_job(plan_job(), rpc, deps(write_plan=write))
    assert res["status"] == "succeeded"
    assert len(calls) == 2 and calls[0] is None
    fb = "\n".join(calls[1])
    assert "quantity_unsupported" in fb and "number_unsupported" in fb and "advice_unsupported" in fb
    assert rpc.finish["result"]["rewrites"] == 1
    assert rpc.names.count("drinks_develop_hold") == rpc.names.count("drinks_develop_settle") == 2


def test_second_block_stops_without_saving_and_keeps_the_report_in_the_error():
    rpc = FakeRpc()
    calls = []

    def write(question, claims, brief, feedback=None):
        calls.append(1)
        return invented_dosing_plan()

    res = dd.process_job(plan_job(), rpc, deps(write_plan=write))
    assert res["status"] == "blocked" and len(calls) == 2, "다시 쓰기는 딱 한 번"
    assert rpc.saved_plan is None, "막힌 초안은 저장하지 않는다"
    assert rpc.finish["error_code"] == "script_check_failed"
    assert "quantity_unsupported" in rpc.finish["error_message"]
    r = rpc.finish["result"]
    assert r["rewrites"] == 1 and r["checks"]["ok"] is False and r["rejected_plan"]["scenes"]


def test_plan_may_only_cite_the_approved_core_claims_and_shorts_shape_is_enforced():
    review = review_from_gold()
    review["claims"] = [c for c in review["claims"] if c["claim_id"] in ("c1", "c2", "c3", "c5", "c9")]
    plan = gold_plan()
    plan["scenes"][4]["claim_ids"] = ["c4"]   # 승인 핵심 주장 목록에 없는 c4
    rep = dd.check_plan(plan, review, TOPIC)
    codes = {(f.code, f.scene) for f in rep.blocks}
    assert ("claim_unknown", 5) in codes and ("claim_not_allowed", 5) in codes
    short = gold_plan()
    short["scenes"] = short["scenes"][:3]
    assert "scene_count" in {f.code for f in dd.check_plan(short, review_from_gold(), TOPIC).blocks}
    longer = gold_plan()
    longer["scenes"][0]["timing_sec"] = 20
    assert "duration_out_of_range" in {f.code for f in dd.check_plan(longer, review_from_gold(), TOPIC).blocks}
    nohook = gold_plan()
    nohook["scenes"][0]["narration"] = "위스키에 물을 떨어뜨립니다."
    assert "first_scene_not_question" in {f.code for f in dd.check_plan(nohook, review_from_gold(), TOPIC).blocks}
    noconcl = gold_plan()
    noconcl.pop("viewer_conclusion")
    assert "conclusion_missing_dev" in {f.code for f in dd.check_plan(noconcl, review_from_gold(), TOPIC).blocks}


def test_jev_flags_never_block_but_trigger_the_single_rewrite_and_are_recorded():
    rpc = FakeRpc()
    calls = []

    def write(question, claims, brief, feedback=None):
        calls.append(feedback)
        return gold_plan()

    res = dd.process_job(plan_job(), rpc, deps(write_plan=write, jev_check=lambda n, s: 0.9))
    assert res["status"] == "succeeded", "Jev 는 신호이지 차단이 아니다"
    assert len(calls) == 2 and any("Jev" in m for m in calls[1])
    assert rpc.finish["result"]["jev_flags"]


def test_jev_is_off_by_default_and_cannot_call_out_in_stage0():
    assert config.DRINKS_DEVELOP_JEV_ENABLED is False
    assert dd.jev_unsupported_p("문장", "원문") is None


# ── 재생: 손으로 만든 통과 사례 / 사고 났던 사례 ───────────────────────

def test_replay_whisky_gold_plan_passes_the_plan_phase_checks():
    """손으로 만든 통과 사례(whisky-water-v1, v6.1)는 개발 단계 검사(코드 검사 + 쇼츠 모양)를 통과한다."""
    rep = dd.check_plan(gold_plan(), review_from_gold(), TOPIC)
    assert rep.ok, sc.summary_ko(rep)
    assert sc.check(GOLD_WHISKY).ok, "원본 모양(source 칸 포함)으로 재도 통과"


def test_replay_gi_sake_gold_no_longer_passes_the_current_checks():
    """docs/drinks-pilot/gi-sake-v1.json 은 엔진 규칙이 들어오기 전 사례다(연도 환산·근거 없는 권고·도해 구조 없음) — 지금 검사는 이것을 막는다.
    통과 사례로 쓰지 않는다(fixtures/drinks_scripts/sake-v2 와 같은 종류)."""
    rep = sc.check(GOLD_SAKE)
    assert not rep.ok
    assert {"number_unsupported", "advice_unsupported", "photo_mechanism_spec_missing"} <= set(rep.codes())


@pytest.mark.parametrize("name", ["whisky-v1", "whisky-v2", "whisky-v3", "whisky-v4", "whisky-v5", "sake-v2"])
def test_replay_known_bad_versions_are_blocked_in_the_plan_phase(name):
    v = json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))
    review = {"claims": v["claims"], "brief": {"audience_question": v["topic"]["question"]}, "sources": [v["source"]]}
    plan = {"scenes": v["scenes"], "viewer_conclusion": v.get("viewer_conclusion")}
    assert not dd.check_plan(plan, review, TOPIC).ok, name


# ── Europe PMC · 공식 목록 (기본 꺼짐, 시험은 명시적으로 켠다) ─────────────

JATS = ("<article><body><sec><title>Intro</title><p>" + " ".join(QUOTES[:3]) + "</p></sec></body>"
        "<back><ref-list><ref>Reference text that must be dropped</ref></ref-list></back></article>")


class FakeFetcher:
    def __init__(self):
        self.urls = []

    def get(self, url, accept=None, params=None, headers=None):
        self.urls.append(url)
        if url.endswith("/search"):
            hits = [{"pmcid": "PMC1", "doi": "10.1/x", "title": "Dilution", "journalTitle": "Sci Rep", "pubYear": "2017", "license": "cc by"},
                    {"pmcid": "PMC2", "title": "No license", "license": ""}, {"title": "no pmcid", "license": "cc by"}]
            body = json.dumps({"resultList": {"result": hits}}).encode()
        else:
            body = JATS.encode()
        return SimpleNamespace(body=body, charset="utf-8", url=url)


def test_europepmc_is_off_by_default_so_no_fetcher_is_created(monkeypatch):
    assert config.DRINKS_DEVELOP_EUROPEPMC_ENABLED is False
    monkeypatch.setattr(config, "DRINKS_DEVELOP_OFFICIAL_SOURCES", [])
    rpc = FakeRpc(sources=[])
    called = []
    dd.gather_sources(job(), rpc, {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: called.append(h)))
    assert called == []


def test_europepmc_when_enabled_finds_open_access_text_and_adds_it_only_after_quotes_verify(monkeypatch):
    monkeypatch.setattr(config, "DRINKS_DEVELOP_EUROPEPMC_ENABLED", True)
    topic = {**TOPIC, "title": "whisky water", "question": "why add water to whisky", "target_subject": None}
    fetcher = FakeFetcher()
    rpc = FakeRpc(sources=[])
    d = deps(extract_claims=fake_extract(QUOTES[:3]), fetcher_factory=lambda hosts: fetcher)
    res = dd.process_job(job(topic=topic), rpc, d)
    assert res["status"] == "succeeded", rpc.finish
    assert any(u.endswith("/search") for u in fetcher.urls) and any(u.endswith("/PMC1/fullTextXML") for u in fetcher.urls)
    assert not any("PMC2" in u for u in fetcher.urls), "라이선스 없는 논문은 본문도 받지 않는다"
    assert len(rpc.added) == 1
    added = rpc.added[0]
    assert added["rights_status"] == "quote_ok" and "CC BY" in added["usage_terms"] and added["canonical_url"] == "https://doi.org/10.1/x"
    assert "Reference text" not in added["body_text"]
    assert added["body_text"] == dd.clean_source_text(added["body_text"]), "보관 본문 = 대조에 쓴 본문"
    assert all(dd.verify_quote(c["source_refs"][0]["original_quote"], added["body_text"]) for c in rpc.saved_evidence["evidence_pack"]["claims"])


def test_europepmc_needs_english_terms_and_jats_drops_references():
    assert dd.ascii_query_terms({"title": "위스키 물", "question": "왜?"}) == []
    assert "Reference text" not in dd.jats_to_text(JATS)
    notes = dd.find_europepmc({"title": "위스키", "question": "왜"}, FakeFetcher())
    assert notes[0] == [] and "건너뜀" in notes[1][0]


def test_official_sources_without_operator_verified_terms_are_ignored(monkeypatch):
    monkeypatch.setattr(config, "DRINKS_DEVELOP_OFFICIAL_SOURCES", [{"name": "x", "url": "https://example.gov/a", "terms_verified": False}])
    out, notes = dd.find_official(TOPIC, deps())
    assert out == [] and notes == []


def test_registered_official_sources_are_complete_and_https():
    assert len(config.DRINKS_DEVELOP_OFFICIAL_SOURCES) == 15
    for ent in config.DRINKS_DEVELOP_OFFICIAL_SOURCES:
        assert ent["url"].startswith("https://") and ent["terms_url"].startswith("https://"), ent["name"]
        assert ent["terms_verified"] is True and ent["usage_terms"] and ent["publisher"] and ent["keywords"], ent["name"]
        assert ent["source_kind"] in ("official", "expert") and ent["rights_status"] == "quote_ok", ent["name"]


def _official(topic):
    from engine import drinks_fetch

    class Fetcher:
        def get(self, url, accept=None, params=None):
            body = b"" if url.endswith("robots.txt") else "<html><title>t</title><body><p>본문 문장입니다.</p></body></html>".encode()
            return SimpleNamespace(body=body, charset="utf-8", url=url, status=200, content_type="text/html")

    assert drinks_fetch.Robots(Fetcher()).allowed("https://example.gov/a")
    return dd.find_official(topic, dd.Deps(fetcher_factory=lambda hosts: Fetcher()))[0]


def test_official_sources_pick_by_keyword_and_skip_questions_they_cannot_answer():
    urls = lambda title, q: [s.url for s in _official({"title": title, "question": q})]
    # 답이 있는 소재는 집어 든다
    assert any("E0017498" in u for u in urls("막걸리는 어떻게 만드나", "누룩이 뭔가"))
    assert any("regulation/3" in u for u in urls("버번 스카치 차이", "뭐가 다른가"))
    assert any("hangovers" in u for u in urls("숙취는 왜 생기나", "왜 머리가 아픈가"))
    # 낱말은 걸려도 답이 없는 소재는 모델 호출 전에 뺀다
    assert urls("막걸리 유통기한", "언제까지 마시나") == []   # 막걸리 보관·기한은 약관을 통과한 쪽이 아직 없다
    assert urls("막걸리는 왜 시큼한가", "왜 그런가") == []
    # 아무 낱말도 안 걸리면 쓰지 않는다
    assert urls("와인 잔 고르기", "뭐가 좋나") == []


STORAGE_NTA = "https://www.nta.go.jp/law/tsutatsu/kihon/sake/8-09a.htm"
STORAGE_UK = "https://www.legislation.gov.uk/eur/2011/1169/annex/X"


def test_storage_questions_find_the_storage_sources_and_only_those():
    """2026-11-06 운영자 "유통기한·보관 질문에 쓸 공식 사이트를 더한다" — 보관·기한 질문은 새 두 쪽만 집어 든다(옛 쪽은 not_for 그대로)."""
    urls = lambda title, q: [s.url for s in _official({"title": title, "question": q})]
    sake = urls("사케 유통기한", "언제까지 마셔도 되나")
    assert STORAGE_NTA in sake and STORAGE_UK not in sake   # 옛 표시기준 쪽(제조 시기)도 그대로 함께 걸린다 — not_for 에 유통기한이 없었다
    assert urls("개봉한 위스키 보관", "얼마나 두고 마시나") == [STORAGE_UK]
    assert urls("스카치 개봉 후 보관", "얼마나 가나") == [STORAGE_UK]
    assert STORAGE_NTA in urls("생주는 왜 냉장 보관하나", "사케 보관법")
    # 보관·기한 질문이 아니면 보관 전용 쪽은 읽지 않는다(모델 호출 낭비 방지)
    assert not {STORAGE_NTA, STORAGE_UK} & set(urls("사케 라벨", "정미보합이 뭔가"))
    assert not {STORAGE_NTA, STORAGE_UK} & set(urls("버번 스카치 차이", "뭐가 다른가"))


def test_storage_sources_record_their_terms_and_old_entries_are_unchanged():
    new = [e for e in config.DRINKS_DEVELOP_OFFICIAL_SOURCES if e.get("requires_any")]
    assert {e["url"] for e in new} == {STORAGE_NTA, STORAGE_UK}
    for e in new:
        assert e["terms_verified"] is True and e["rights_status"] == "quote_ok" and e["terms_url"].startswith("https://")
        assert "출처 표기" in e["usage_terms"], e["name"]
        assert not ({"보관", "개봉", "유통기한"} & set(e["not_for"])), "보관 전용 쪽은 보관 질문을 막지 않는다"
    old = [e for e in config.DRINKS_DEVELOP_OFFICIAL_SOURCES if not e.get("requires_any")]
    assert len(old) == 13 and all("보관" in e["not_for"] for e in old if "숙취" not in e["keywords"])


def test_auto_sources_carry_an_origin_group_and_an_auto_note():
    src = _official({"title": "사케 유통기한", "question": "언제까지"})[0]
    assert src.new_source["origin_group"] == "国税庁"
    assert src.new_source["relation_note"] == dd.AUTO_SOURCE_NOTE
    assert dd.origin_group_of(None, "https://www.legislation.gov.uk/x") == "legislation.gov.uk"
    assert dd.origin_group_of("", "https://encykorea.aks.ac.kr/Article/E1") == "aks.ac.kr"
    assert dd.origin_group_of(None, "https://www.nta.go.jp/a") == "nta.go.jp"
    assert dd.origin_group_of(None, None) is None


def test_official_source_language_reaches_the_saved_source():
    src = _official({"title": "사케 라벨", "question": "정미보합이 뭔가"})[0]
    assert src.new_source["original_language"] == "ja" and src.source_kind == "official"


def test_official_source_hints_match_config():
    ts = (ROOT / "web" / "lib" / "drinks" / "officialSources.ts").read_text(encoding="utf-8")
    rows = re.findall(r'\{ name: "([^"]+)", url: "([^"]+)", keywords: \[([^\]]*)\], notFor: \[([^\]]*)\], requiresAny: \[([^\]]*)\], chars: \d+ \}', ts)
    q = lambda x: re.findall(r'"([^"]+)"', x)
    web = {n: (u, q(k), q(a), q(r)) for n, u, k, a, r in rows}
    assert web == {e["name"]: (e["url"], e["keywords"], e["not_for"], e.get("requires_any") or []) for e in config.DRINKS_DEVELOP_OFFICIAL_SOURCES}
    # 워커가 가져온 출처의 메모·자동 확인 표시 — 화면이 같은 글로 알아본다
    fc = (ROOT / "web" / "lib" / "drinks" / "factcheck.ts").read_text(encoding="utf-8")
    assert f'"{dd.AUTO_SOURCE_NOTE}"' in fc and f'"{config.DRINKS_DEVELOP_FACTCHECK_NOTE}"' in fc


# ── 제한값 · 파일 점검 ─────────────────────────────────────────

def test_limits_match_sql_constants():
    lim = json.loads("{" + ",".join(f'"{k}":{v}' for k, v in re.findall(r"'([a-z_]+)', ([0-9.]+)", SQL.split("drinks_develop_limits()")[1].split("$$;")[0])) + "}")
    assert lim["max_cap_usd"] == config.DRINKS_DEVELOP_MAX_BUDGET_USD == 10
    assert lim["max_usd_per_request"] == config.DRINKS_DEVELOP_MAX_USD_PER_REQUEST
    assert lim["max_holds_per_request"] == config.DRINKS_DEVELOP_MAX_HOLDS_PER_REQUEST
    assert "cap_usd > 0 and cap_usd <= 10" in SQL


def test_migration_workers_never_call_approval_functions_and_every_function_is_pinned():
    for forbidden in ("drinks_review_action", "drinks_plan_action", "drinks_select(", "drinks_topic_action"):
        assert forbidden not in SQL
    assert "alter function %s set search_path = public, pg_temp" in SQL
    funcs = re.findall(r"create or replace function (\w+)\(", SQL)
    assert funcs and all(f.startswith(("drinks_", "drink_")) for f in funcs)
    for f in re.findall(r"create or replace function (drinks_(?:develop|request_develop|cancel_develop|start_develop|heartbeat_develop|finish_develop|open_develop|close_develop|reap_develop)\w*)\(", SQL):
        body = SQL.split(f"create or replace function {f}(")[1].split("$$;")[0]
        assert "set search_path = public, pg_temp" in body.split("as $$")[0], f


def test_workflow_is_manual_only_and_has_the_keys_it_needs():
    y = (ROOT / ".github" / "workflows" / "drinks-develop.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in y and "schedule:" not in y and "cron:" not in y
    for k in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEY", "JEV_API_KEY", "JEV_ENABLED", "engine.drinks_develop"):
        assert k in y
    assert "GITHUB_DISPATCH_TOKEN" in y
    assert "DRINKS_DEVELOP_EUROPEPMC_ENABLED:" not in y, "Europe PMC 는 켜지 않는다(env 로 주지 않는다)"


def test_plan_save_refused_keeps_the_paid_plan_in_the_request_result():
    """2026-10-30 운영 실측: 저장이 version_conflict 로 거부되자 돈을 낸 대본이 어디에도 남지 않았다 — 이제 요청 기록에 남긴다."""
    class Refusing(FakeRpc):
        def drinks_develop_save_plan(self, p):
            raise DbError("version_conflict", "다른 곳에서 먼저 저장됐습니다")

    rpc = Refusing()
    dd.process_job(plan_job(), rpc, deps(write_plan=lambda q, c, b, f=None: gold_plan()))
    assert rpc.finish["outcome"] == "failed" and rpc.finish["error_code"] == "version_conflict"
    kept = rpc.finish["result"]["unsaved_plan"]
    assert kept["scenes"] and len(kept["scenes"]) == len(GOLD_WHISKY["scenes"]), "만든 대본을 버리지 않는다"
    assert rpc.finish["result"]["source_table"], "장면별 원문 대조표도 함께 남긴다"
    assert "cost" in rpc.finish["result"]


# ── 내용 승인 한 번(0064): 이어 만들기 ─────────────────────────

SQL_64 = (ROOT / "supabase" / "migrations" / "0064_drinks_single_approval.sql").read_text(encoding="utf-8")
SQL_72 = (ROOT / "supabase" / "migrations" / "0072_drinks_multi_format.sql").read_text(encoding="utf-8")   # 0064·0065 함수를 교체한다 — 같은 감시를 받는다
FORMAT_TS = (ROOT / "web" / "lib" / "drinks" / "formatRecommend.ts").read_text(encoding="utf-8")
APPROVAL_TS = (ROOT / "web" / "lib" / "drinks" / "contentApproval.ts").read_text(encoding="utf-8")


def ts_const(src, name):
    return float(re.search(rf"export const {name} = ([0-9.]+);", src).group(1))


def test_format_thresholds_match_web_and_sql():
    assert ts_const(FORMAT_TS, "EXPLAINER_MIN_EVIDENCE") == config.DRINKS_FORMAT_EXPLAINER_MIN_EVIDENCE
    assert ts_const(FORMAT_TS, "CARD_MIN_EVIDENCE") == config.DRINKS_FORMAT_CARD_MIN_EVIDENCE
    assert ts_const(FORMAT_TS, "EXPLAINER_MIN_EVIDENCE_CHARS") == config.DRINKS_FORMAT_EXPLAINER_MIN_EVIDENCE_CHARS
    assert ts_const(FORMAT_TS, "EVIDENCE_MAX_CANDIDATES") == config.DRINKS_FORMAT_EVIDENCE_MAX_CANDIDATES
    assert f"limit {config.DRINKS_FORMAT_EVIDENCE_MAX_CANDIDATES}\n" in SQL_64.split("drinks_candidate_evidence_counts(p jsonb)")[1], "SQL 후보 상한도 같다"
    kinds = ",".join(f"'{k}'" for k in config.DRINKS_DEVELOP_SOURCE_KINDS_AUTO)
    assert f"s.source_kind in ({kinds})" in SQL_64, "근거 개수는 워커가 자동으로 쓰는 출처 종류만 센다"


def test_explainer_amounts_match_web():
    assert ts_const(APPROVAL_TS, "EXPLAINER_ESTIMATE_USD") == config.DRINKS_EXPLAINER_ESTIMATE_USD
    assert ts_const(APPROVAL_TS, "EXPLAINER_APPROVAL_CAP_USD") == config.DRINKS_EXPLAINER_APPROVAL_CAP_USD
    assert ts_const(APPROVAL_TS, "MAX_APPROVAL_USD") == 10, "0054 max_cap_usd"
    assert "'max_cap_usd', 10," in (ROOT / "supabase" / "migrations" / "0054_drinks_spend.sql").read_text(encoding="utf-8")


def draft_review(**kw):
    return {**review_from_gold(), "status": "draft", **kw}


def test_plan_refuses_unapproved_evidence_without_the_flag_and_never_calls_the_model():
    rpc = FakeRpc()
    res = dd.process_job(plan_job(review=draft_review()), rpc, deps())   # boom: 모델을 부르면 실패
    assert res["status"] == "blocked"
    assert rpc.finish["error_code"] == "review_not_approved"
    assert rpc.saved_plan is None and rpc.holds == 0


def test_plan_accepts_draft_evidence_only_when_flagged_with_the_same_claims_and_prefills_the_core_message():
    rpc = FakeRpc()
    seen = {}

    def write(question, claims, brief, feedback=None):
        seen["ids"] = [c["claim_id"] for c in claims]
        return gold_plan()

    res = dd.process_job(plan_job(review=draft_review(), draft_evidence=True), rpc, deps(write_plan=write))
    assert res["status"] == "succeeded", rpc.finish
    assert seen["ids"] == [c["claim_id"] for c in GOLD_WHISKY["claims"]], "쓸 주장을 고르는 규칙은 승인된 근거와 같다"
    assert rpc.saved_plan["core_takeaway_draft"] == GOLD_WHISKY["viewer_conclusion"]["text"], "핵심 메시지는 대본 결론을 초안으로"
    assert "support_review" not in json.dumps({k: v for k, v in rpc.saved_plan.items() if k != "plan_json"}), "주장별 확인은 자동으로 채우지 않는다"
    assert not any(re.search(r"approve|submit|review_action|plan_action|select", n) for n in rpc.names), "워커는 승인·제출·편성을 부르지 않는다"


def test_normal_plan_does_not_send_a_core_message_draft():
    rpc = FakeRpc()
    dd.process_job(plan_job(), rpc, deps(write_plan=lambda q, c, b, f=None: gold_plan()))
    assert "core_takeaway_draft" not in rpc.saved_plan


def test_blocked_chain_plan_saves_nothing_and_core_message_stays_empty():
    rpc = FakeRpc()
    res = dd.process_job(plan_job(review=draft_review(), draft_evidence=True), rpc, deps(write_plan=lambda q, c, b, f=None: invented_dosing_plan()))
    assert res["status"] == "blocked"
    assert rpc.finish["error_code"] == "script_check_failed", "처방을 지어낸 대본은 승인 전 근거 경로에서도 막힌다"
    assert rpc.saved_plan is None


def test_chain_without_budget_stops_before_any_model_call():
    rpc = FakeRpc(sources=[src_row()])
    res = dd.process_job(job(budget=None, chain=True, format_intent="explainer"), rpc, deps())
    assert res["status"] == "blocked"
    assert rpc.finish["error_code"] == "budget_missing"
    assert rpc.holds == 0 and rpc.saved_evidence is None


def test_chain_evidence_brief_follows_the_chosen_format():
    for intent, fmt in (("explainer", "video"), ("card", "carousel"), (None, "video")):
        rpc = FakeRpc(sources=[src_row()])
        res = dd.process_job(job(chain=True, format_intent=intent), rpc, deps(extract_claims=fake_extract(QUOTES[:3])))
        assert res["status"] == "succeeded", rpc.finish
        brief = rpc.saved_evidence["brief"]
        assert brief["proposed_formats"] == [fmt] and list(brief["required_claims"]) == [fmt]
        assert brief.get("core_takeaway") is None, "근거 단계에서 핵심 메시지를 지어내지 않는다"
        assert all(c["support_review"] == "supported" for c in rpc.saved_evidence["evidence_pack"]["claims"])


class ChainRpc(FakeRpc):
    """DB 처럼: chain 표시가 있는 근거 요청이 성공하면 끝내기 응답에 이어 만들기 결과가 실리고, 다음 시작에서 대본 요청을 내준다."""

    def __init__(self, jobs, *, chain_result, **kw):
        super().__init__(**kw)
        self.jobs = list(jobs)
        self.chain_result = chain_result
        self.finishes = []

    def drinks_start_develop(self, p):
        return {"job": self.jobs.pop(0) if self.jobs else None}

    def drinks_finish_develop(self, p):
        self.finish = p
        self.finishes.append(p)
        return {"status": p["outcome"], "result": {**(p.get("result") or {}), "chain": self.chain_result}}


def test_run_queue_carries_on_to_the_chained_plan_in_the_same_run():
    plan_step = plan_job(review=draft_review(), draft_evidence=True, request_id="q2")
    rpc = ChainRpc([job(chain=True, format_intent="explainer", request_id="q1"), plan_step],
                   chain_result={"queued": True, "request_id": "q2"}, sources=[src_row()])
    out = dd.run_queue(rpc, deps(extract_claims=fake_extract(QUOTES[:3]), write_plan=lambda q, c, b, f=None: gold_plan()), worker_id="t")
    assert [r["request_id"] for r in out] == ["q1", "q2"]
    assert all(r["status"] == "succeeded" for r in out)
    assert rpc.saved_evidence is not None and rpc.saved_plan is not None
    assert not any(re.search(r"approve|submit|review_action|plan_action|select", n) for n in rpc.names)


def test_chain_stop_is_reported_not_retried(caplog):
    rpc = ChainRpc([job(chain=True, format_intent="card", request_id="q1")],
                   chain_result={"queued": False, "code": "card_plan_not_built", "message": "카드뉴스 대본 자동 작성은 아직 없습니다"}, sources=[src_row()])
    with caplog.at_level("WARNING"):
        out = dd.run_queue(rpc, deps(extract_claims=fake_extract(QUOTES[:3])), worker_id="t")
    assert len(out) == 1 and out[0]["result"]["chain"]["code"] == "card_plan_not_built"
    assert rpc.saved_plan is None
    assert "card_plan_not_built" in caplog.text


def test_engine_never_calls_the_content_approval_function():
    src = (ROOT / "engine" / "drinks_develop.py").read_text(encoding="utf-8")
    for name in ("drinks_approve_content", "drinks_pick_topic", "drinks_review_action", "drinks_plan_action", "drinks_select"):
        assert f'"{name}"' not in src


@pytest.mark.parametrize("sql", [SQL_64, SQL_72], ids=["0064", "0072"])
def test_migration_0064_keeps_the_safety_rules(sql):
    for f in re.findall(r"create or replace function (drinks_\w+)\(", sql):
        if f in ("drinks_approve_content", "drinks_pick_topic"):
            continue
        body = sql.split(f"create or replace function {f}(")[1].split("$$;")[0]
        for forbidden in ("drinks_review_action", "drinks_plan_action", "drinks_select(", "drinks_approve_content"):
            assert forbidden not in body, f"{f} 는 {forbidden} 를 부르면 안 된다"
    # 승인 경로는 기존 함수를 그대로 거친다 — 검사가 새로 쓰이거나 줄지 않는다
    approve = sql.split("create or replace function drinks_approve_content(")[1].split("$$;")[0]
    for must in ("drinks_review_action", "drinks_select(", "drinks_plan_action", "drinks_evidence_content_hash", "plan_stale",
                 "version_conflict", "plan_not_current", "plan_blocked", "develop_in_progress", "max_cap_usd"):
        assert must in approve
    approve_code = "\n".join(line.split("--")[0] for line in approve.splitlines())
    assert "support_review" not in approve_code, "주장별 확인을 이 함수가 채우지 않는다"
    assert "drinks_open_spend_approval" not in approve_code and "drink_spend_approvals" not in approve_code, "승인이 지출 결재를 열지 않는다"
    assert "alter function %s set search_path = public, pg_temp" in sql
    assert "되돌리기" in sql


def test_migration_0072_estimate_params_match_engine_config():
    """형식별 예상 비용(drinks_develop_estimate)은 engine 과 같은 상수·단가로 센다 — 어긋나면 화면이 다른 돈을 말한다."""
    params = SQL_72.split("create or replace function drinks_develop_estimate_params()")[1].split("$$;")[0]
    assert f"'max_sources', {config.DRINKS_DEVELOP_MAX_SOURCES}," in params
    assert f"'source_max_chars', {config.DRINKS_DEVELOP_SOURCE_MAX_CHARS}," in params
    assert f"'extract_max_tokens', {config.DRINKS_DEVELOP_EXTRACT_MAX_TOKENS}," in params
    assert f"'plan_max_tokens', {config.DRINKS_DEVELOP_PLAN_MAX_TOKENS}," in params
    assert f"'chars_per_token', {config.DRINKS_DEVELOP_CHARS_PER_TOKEN}," in params
    assert f"'fallback_model', '{config.LLM_PAYMENT_FALLBACK_MODEL}'" in params
    prices = SQL_72.split("create or replace function drinks_develop_price(")[1].split("$$;")[0]
    for model in ("gemini-2.5-flash", "deepseek-v4-pro"):
        p = config.TEXT_PRICING[model]
        inp, out = round(p["text_input_per_token"] * 1e6, 2), round(p["text_output_per_token"] * 1e6, 2)
        assert re.search(rf"when '{re.escape(model)}'\s+then jsonb_build_object\('in', {inp:.2f} / 1e6, 'out', {out:.2f} / 1e6\)", prices), model
    assert "모르는 비용을 0 으로 쓰지 않는다" in SQL_72


def test_migration_0072_never_overwrites_picks_and_chain_is_per_format():
    pick = SQL_72.split("create or replace function drinks_pick_topic(")[1].split("$$;")[0]
    assert "on conflict (topic_id, format_intent) do nothing" in pick and "on conflict (topic_id) do nothing" in pick
    assert "do update" not in pick, "다시 골라도 승인 시각·금액을 덮어쓰지 않는다"
    chain = SQL_72.split("create or replace function drinks_develop_chain_next(")[1].split("$$;")[0]
    assert "'format_intent', f.format_intent" in chain and "v_out := v_out || v_item" in chain


def test_migration_0064_file_level_rules():
    assert "drinks_open_spend_approval" not in SQL_64 and "drink_spend_approvals" not in SQL_64.split("-- 표·칸")[1], "승인이 지출 결재를 열지 않는다"
    # 옛 파일은 고치지 않았다(0060 규칙은 표시 없는 요청에 그대로)
    assert "review_not_approved" in SQL



def test_timed_out_model_call_is_settled_at_estimate_not_released():
    """리뷰 R1 곁가지(2026-11-04): 응답 전에 끊긴 호출을 0원으로 풀지 않는다. 연결 전 실패는 그대로 해제한다."""
    import httpx

    rpc = FakeRpc(sources=[src_row()])

    def timeout(q, t):
        raise httpx.ReadTimeout("응답 늦음")

    res = dd.process_job(job(), rpc, deps(extract_claims=timeout))
    assert res["status"] == "failed"
    assert [s["outcome"] for s in rpc.settles] == ["settled"] and rpc.settled > 0

    rpc2 = FakeRpc(sources=[src_row()])

    def refused(q, t):
        raise httpx.ConnectError("연결 거부")

    dd.process_job(job(), rpc2, deps(extract_claims=refused))
    assert [s["outcome"] for s in rpc2.settles] == ["released"] and rpc2.settled == 0



# ── 콘텐츠 스튜디오(0076): 확인된 주장만 핵심 · 저장 실패 보관 · 보관 결과 재사용 · 자동 복구 훑기 ─────────────

def test_unverified_claims_are_excluded_and_too_few_is_insufficient_not_a_manual_task():
    rpc = FakeRpc(sources=[src_row()])
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:4]), factcheck=no_verdicts))
    assert res["status"] == "blocked" and rpc.finish["error_code"] == "evidence_insufficient"
    assert rpc.saved_evidence is None, "확인된 주장 없이 초안을 저장하지 않는다"
    r = rpc.finish["result"]
    assert [x["claim_id"] for x in r["excluded"]] == ["c1", "c2", "c3", "c4"] and all(x["why"] for x in r["excluded"])
    assert len(r["unsaved_evidence"]["evidence_pack"]["claims"]) == 4, "만든 결과는 보관한다"


def test_partial_verification_keeps_only_the_verified_as_core():
    def two_ok(topic, context, claims):
        return {"assertions": [{"assertion_ko": "믿음", "verdict": "TRUE", "claim_ids": ["c1", "c3"], "reason_ko": "인용"}],
                "claim_checks": [{"claim_id": "c1", "faithful": True}, {"claim_id": "c3", "faithful": True}]}
    rpc = FakeRpc(sources=[src_row()])
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:4]), factcheck=two_ok))
    assert res["status"] == "succeeded", rpc.finish
    assert rpc.saved_evidence["brief"]["selected_claim_ids"] == ["c1", "c3"]
    assert [x["claim_id"] for x in rpc.finish["result"]["excluded"]] == ["c2", "c4"]


def test_factcheck_failure_is_a_recoverable_failure_not_insufficient():
    def broken(topic, context, claims):
        raise ValueError("bad json")
    rpc = FakeRpc(sources=[src_row()])
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:4]), factcheck=broken))
    assert res["status"] == "failed" and rpc.finish["error_code"] == "factcheck_unavailable"
    assert rpc.finish["result"]["unsaved_evidence"]["factcheck"] == {}, "다음 요청이 사실 확인만 다시 하도록 판정은 비워 보관"


class RejectingSave(FakeRpc):
    def drinks_develop_save_evidence(self, p):
        raise dd.DbError("draft_exists", "작성 중인 버전이 이미 있습니다")


def test_save_rejection_keeps_the_paid_result_in_the_request_record():
    """2026-11-06 사케 소재: 저장이 draft_exists 로 거절되자 추출 결과 없이 비용만 남았다. 이제 결과가 남는다."""
    rpc = RejectingSave(sources=[src_row()])
    res = dd.process_job(job(), rpc, deps(extract_claims=fake_extract(QUOTES[:4])))
    assert res["status"] == "failed" and rpc.finish["error_code"] == "draft_exists"
    kept = rpc.finish["result"]["unsaved_evidence"]
    assert [c["claim_id"] for c in kept["evidence_pack"]["claims"]] == ["c1", "c2", "c3", "c4"]
    assert kept["brief"]["selected_claim_ids"] == ["c1", "c2", "c3", "c4"] and kept["factcheck"]["status"] == "ok"
    assert rpc.finish["result"]["cost"]["spent_usd"] > 0


def test_reusable_result_is_saved_without_calling_any_model():
    first = RejectingSave(sources=[src_row()])
    dd.process_job(job(), first, deps(extract_claims=fake_extract(QUOTES[:4])))
    kept = first.finish["result"]["unsaved_evidence"]
    rpc = FakeRpc(sources=[src_row()])
    rpc.context = {"reusable": {"from_request_id": "q0", **kept}}
    res = dd.process_job(job(), rpc, deps(extract_claims=boom, factcheck=boom))
    assert res["status"] == "succeeded", rpc.finish
    assert "drinks_develop_hold" not in rpc.names, "돈을 다시 쓰지 않는다"
    assert rpc.finish["result"]["reused_from"] == "q0"
    assert rpc.saved_evidence["brief"]["selected_claim_ids"] == ["c1", "c2", "c3", "c4"]


def test_run_queue_sweeps_recoveries_before_each_job():
    rpc = FakeRpc(sources=[])
    rpc.drinks_start_develop = lambda p: {"job": None}
    dd.run_queue(rpc, deps(), worker_id="w", max_jobs=1)
    assert rpc.names[:2] == ["drinks_studio_recover_all", "drinks_start_develop"]


def test_reused_extraction_without_a_verdict_reruns_only_the_factcheck():
    """사실 확인만 실패했던 보관 결과: 추출은 다시 하지 않고 사실 확인만 다시 한다(안 하면 복구가 같은 실패를 되풀이한다)."""
    def broken(topic, context, claims):
        raise ValueError("bad json")
    first = FakeRpc(sources=[src_row()])
    dd.process_job(job(), first, deps(extract_claims=fake_extract(QUOTES[:4]), factcheck=broken))
    kept = first.finish["result"]["unsaved_evidence"]
    assert kept["factcheck"] == {}
    rpc = FakeRpc(sources=[src_row()])
    rpc.context = {"reusable": {"from_request_id": "q0", **kept}}
    res = dd.process_job(job(), rpc, deps(extract_claims=boom, factcheck=all_verified))
    assert res["status"] == "succeeded", rpc.finish
    holds = [p["note"] for n, p in rpc.calls if n == "drinks_develop_hold"]
    assert len(holds) == 1 and holds[0].startswith("AI 사실 확인"), "추출은 다시 사지 않는다"


def test_same_document_is_read_once_and_operator_removed_doc_is_not_readded(monkeypatch):
    """2026-11-10 버번: 소재에 붙은 27 CFR 를 공식 목록이 또 넣어 두 번 읽었다. 발견 역할로 뺀 문서도 공식 목록이 되살리지 않는다."""
    monkeypatch.setattr(config, "DRINKS_DEVELOP_OFFICIAL_SOURCES", [])
    body = "본문 " * 200
    rows = [
        {"snapshot_id": "s1", "linked": True, "role": "evidence", "source_kind": "media", "title": "WA", "canonical_url": "https://whiskyadvocate.com/a/", "body_text": body},
        {"snapshot_id": "s2", "linked": True, "role": "evidence", "source_kind": "official", "title": "CFR", "canonical_url": "http://www.ecfr.gov/x#p", "body_text": body},
        {"snapshot_id": "s3", "linked": True, "role": "discovery", "source_kind": "official", "title": "REG", "canonical_url": "https://reg.example/r", "body_text": body},
    ]
    official = [dd.Source("official", "CFR again", body, url="https://ecfr.gov/x"),
                dd.Source("official", "REG again", body, url="https://reg.example/r/")]
    monkeypatch.setattr(dd, "find_official", lambda topic, deps: (official, []))
    rpc = FakeRpc(sources=rows)
    got, skipped = dd.gather_sources(job(), rpc, {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert [s.title for s in got] == ["WA", "CFR"]
    assert sum("다시 읽지 않음" in x["why"] for x in skipped) == 2
    assert dd.same_doc_key("HTTPS://WWW.A.com/p/#x") == dd.same_doc_key("http://a.com/p") == "a.com/p"
    assert dd.same_doc_key("") == ""


def test_address_only_source_can_still_be_filled_by_the_official_list(monkeypatch):
    """주소만 등록된(본문 없는) 문서는 공식 목록이 같은 주소의 본문을 가져오면 그것을 읽는다. 깨진 주소는 멈추지 않는다."""
    body = "본문 " * 200
    rows = [{"snapshot_id": "s1", "linked": True, "role": "evidence", "source_kind": "official", "title": "CFR", "canonical_url": "https://ecfr.gov/x", "body_text": None},
            {"snapshot_id": "s2", "linked": True, "role": "evidence", "source_kind": "official", "title": "BAD", "canonical_url": "http://[abc/x", "body_text": body}]
    monkeypatch.setattr(dd, "find_official", lambda topic, deps: ([dd.Source("official", "CFR full", body, url="https://ecfr.gov/x")], []))
    got, _ = dd.gather_sources(job(), FakeRpc(sources=rows), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert [s.title for s in got] == ["BAD", "CFR full"]


def test_operator_attached_sources_come_before_auto_attached_official_ones(monkeypatch):
    """공식 목록에서 자동으로 붙었던 문서(27 CFR)는 운영자가 붙인 출처 뒤로 간다 — 근거 상한을 먼저 차지하지 않게."""
    body = "본문 " * 200
    monkeypatch.setattr(config, "DRINKS_DEVELOP_OFFICIAL_SOURCES", [{"url": "https://www.ecfr.gov/x", "terms_verified": False}])
    rows = [{"snapshot_id": "s1", "linked": True, "role": "evidence", "source_kind": "official", "title": "CFR", "canonical_url": "https://ecfr.gov/x", "body_text": body},
            {"snapshot_id": "s2", "linked": True, "role": "evidence", "source_kind": "media", "title": "WA", "canonical_url": "https://wa.com/a", "body_text": body}]
    got, _ = dd.gather_sources(job(), FakeRpc(sources=rows), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert [s.title for s in got] == ["WA", "CFR"]


# ── 웹 검색으로 출처 찾기(2026-11-18) ────────────────────────────────────────────

class _WebFetcher:
    def __init__(self, bodies):
        self.bodies, self.urls = bodies, []

    def get(self, url, accept=None, params=None):
        self.urls.append(url)
        if url.endswith("robots.txt"):
            return SimpleNamespace(body=b"", charset="utf-8", url=url, status=200, content_type="text/plain")
        html = f"<html><title>T</title><body><p>{self.bodies.get(url, '')}</p></body></html>"
        return SimpleNamespace(body=html.encode(), charset="utf-8", url=url, status=200, content_type="text/html")


def test_web_search_is_off_without_a_search_function_so_tests_and_old_callers_stay_offline():
    assert dd.find_web({"question": "왜"}, dd.Deps(fetcher_factory=lambda h: (_ for _ in ()).throw(AssertionError("fetch")))) == ([], [])


def test_web_search_reads_found_pages_skips_shops_and_sns_and_marks_rights_summary_only():
    long = "Scotch whisky age statements refer to the youngest whisky in the bottle. " * 20
    hits = [{"url": "https://www.legislation.gov.uk/uksi/2009/2890", "title": "SWR"}, {"url": "https://blog.naver.com/x/1", "title": "blog"},
            {"url": "https://www.instagram.com/p/1", "title": "ig"}, {"url": "https://spiritory.com/magazine/label", "title": "mag"},
            {"url": "https://www.ed.ac.uk/whisky", "title": "uni"}]
    f = _WebFetcher({h["url"]: long for h in hits})
    src, notes = dd.find_web({"question": "스카치 라벨 숙성 연수"}, dd.Deps(web_search=lambda q: hits, fetcher_factory=lambda hosts: f))
    assert [s.url for s in src] == ["https://www.legislation.gov.uk/uksi/2009/2890", "https://spiritory.com/magazine/label", "https://www.ed.ac.uk/whisky"]
    assert [s.source_kind for s in src] == ["official", "media", "expert"]
    assert all(s.rights_status == "summary_only" and s.new_source["rights_status"] == "summary_only" and s.origin == "web" for s in src)
    assert sum("건너뜀" in n for n in notes) == 2, notes
    assert not any("naver" in u or "instagram" in u for u in f.urls), "막은 곳은 읽지도 않는다"


def test_web_search_failure_does_not_stop_other_sources():
    def boom(q):
        raise RuntimeError("search down")
    src, notes = dd.find_web({"question": "왜"}, dd.Deps(web_search=boom))
    assert src == [] and notes and "검색 실패" in notes[0]


def test_web_sources_come_before_keyword_matched_official_list(monkeypatch):
    web = [dd.Source("web", "웹", "본문", url="https://a.example/x")]
    official = [dd.Source("official", "공식", "본문", url="https://b.example/y")]
    monkeypatch.setattr(dd, "find_web", lambda topic, deps, ledger=None, **kw: (web, []))
    monkeypatch.setattr(dd, "find_official", lambda topic, deps: (official, []))
    got, _ = dd.gather_sources(job(), FakeRpc(sources=[]), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert [s.origin for s in got] == ["web", "official"]


def test_web_sources_keep_slots_even_when_operator_sources_fill_the_cap(monkeypatch):
    linked = [{"snapshot_id": f"s{i}", "title": f"운영자 {i}", "body_text": "본문 " * 50, "linked": True, "role": "evidence", "source_kind": "official",
               "canonical_url": f"https://op{i}.example/x"} for i in range(5)]
    web = [dd.Source("web", f"웹 {i}", "본문", url=f"https://w{i}.example/x") for i in range(3)]
    monkeypatch.setattr(dd, "find_web", lambda topic, deps, ledger=None, **kw: (web, []))
    monkeypatch.setattr(dd, "find_official", lambda topic, deps: ([], []))
    got, _ = dd.gather_sources(job(), FakeRpc(sources=linked), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert len(got) == config.DRINKS_DEVELOP_MAX_SOURCES
    assert sum(s.origin == "web" for s in got) == config.DRINKS_DEVELOP_WEB_MIN_SLOTS, "웹 자료가 잘려 나가지 않는다"
    assert got[0].origin == "linked", "운영자 출처가 여전히 맨 앞"


def test_grounding_redirect_is_resolved_only_on_google_host(monkeypatch):
    from engine import llm

    asked = []

    class C:
        def get(self, url, follow_redirects=False, timeout=None):
            asked.append(url)
            return SimpleNamespace(headers={"location": "https://real.example/doc"})

    data = {"candidates": [{"groundingMetadata": {"groundingChunks": [
        {"web": {"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc", "title": "a"}},
        {"web": {"uri": "https://127.0.0.1/grounding-api-redirect/x", "title": "evil"}},
        {"web": {"uri": "http://plain.example/x", "title": "http"}}]}}]}
    out = llm._grounding_urls(C(), data, 6)
    assert asked == ["https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc"], "구글 중계 호스트만 요청한다"
    assert [o["url"] for o in out] == ["https://real.example/doc", "https://127.0.0.1/grounding-api-redirect/x"]
    # 사설 주소는 여기서 열지 않는다 — 본문을 여는 SafeFetcher 가 막는다
    from engine.drinks_fetch import FetchError, check_url
    with pytest.raises(FetchError):
        check_url("https://127.0.0.1/grounding-api-redirect/x", ["127.0.0.1"])


def test_web_source_kind_uses_domain_suffix_not_substring():
    assert dd.web_source_kind("www.legislation.gov.uk") == "official"
    assert dd.web_source_kind("www.mfds.go.kr") == "official"
    assert dd.web_source_kind("pmc.ncbi.nlm.nih.gov") == "expert"
    assert dd.web_source_kind("www.snu.ac.kr") == "expert"
    for fake in ("foo.gov.example.com", "pmc.example.com", "gov.kr.shop.com", "edu-whisky.com"):
        assert dd.web_source_kind(fake) == "media", fake


def test_migration_0095_haiku_matches_engine_config():
    """2026-12-03: 주류 글쓰기 모델이 Haiku 5.5 — DB 예상 비용(0095)의 모델·단가가 엔진과 같다(어긋나면 화면이 다른 돈을 말한다)."""
    sql = (ROOT / "supabase" / "migrations" / "0095_drinks_text_haiku.sql").read_text(encoding="utf-8")
    params = sql.split("create or replace function drinks_develop_estimate_params()")[1].split("$$;")[0]
    assert f"'extract_model', '{config.DRINKS_DEVELOP_EXTRACT_MODEL}'" in params
    assert f"'plan_model', '{config.DRINKS_DEVELOP_PLAN_MODEL}'" in params
    assert config.DRINKS_DEVELOP_PLAN_MODEL == config.DRINKS_JJERI_MODEL == config.MODEL_TEXT_DEFAULT
    prices = sql.split("create or replace function drinks_develop_price(")[1].split("$$;")[0]
    p = config.TEXT_PRICING[config.MODEL_TEXT_DEFAULT]
    inp, out = round(p["text_input_per_token"] * 1e6, 2), round(p["text_output_per_token"] * 1e6, 2)
    assert re.search(rf"when '{re.escape(config.MODEL_TEXT_DEFAULT)}'\s+then jsonb_build_object\('in', {inp:.2f} / 1e6, 'out', {out:.2f} / 1e6\)", prices)


def test_owner_link_without_body_is_downloaded_and_used_as_evidence(monkeypatch):
    """2026-12-03 스튜디오 개편(독립 검사 ❌3): 첫 화면에서 붙인 링크(종류 other, 주소만)는 직접 내려받아 근거로 쓴다."""
    page = "<html><head><title>시바스 미즈나라</title></head><body><p>" + "미즈나라 오크에서 숙성했다. " * 60 + "</p></body></html>"

    class Fetcher:
        def get(self, url, accept=None, params=None, headers=None):
            if url.endswith("/robots.txt"):
                return SimpleNamespace(body=b"", charset="utf-8", url=url, status=404)
            return SimpleNamespace(body=page.encode(), charset="utf-8", url=url)
    monkeypatch.setattr(dd, "find_official", lambda topic, deps: ([], []))
    monkeypatch.setattr(dd, "find_web", lambda topic, deps, ledger=None, skip=None, limit=None: ([], []))
    rows = [{"snapshot_id": "s1", "linked": True, "role": "evidence", "source_kind": "other", "title": None,
             "canonical_url": "https://shop.example.jp/chivas", "body_text": None}]
    got, skipped = dd.gather_sources(job(), FakeRpc(sources=rows), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: Fetcher()))
    assert [s.url for s in got] == ["https://shop.example.jp/chivas"] and "미즈나라" in got[0].text
    assert got[0].new_source["relation_note"] == "사장님이 붙인 참고 링크(내려받음)"
    # 같은 주소가 예전에 다른 종류(official)로 주소만 등록돼 DB 가 그 스냅숏을 재사용해도 내려받는다(코덱스 ❌ 재현)
    official = [{**rows[0], "source_kind": "official"}]
    got3, _ = dd.gather_sources(job(), FakeRpc(sources=official), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: Fetcher()))
    assert [s.url for s in got3] == ["https://shop.example.jp/chivas"]
    # 내려받기 도구가 없으면 멈추지 않고 사유를 남긴다
    got2, skipped2 = dd.gather_sources(job(), FakeRpc(sources=rows), {"request_id": "q", "lease_token": "l"}, dd.Deps(fetcher_factory=lambda h: None))
    assert got2 == [] and any("주소를 내려받지 못함" in x["why"] for x in skipped2)
