"""주류 소재 자동 개발 워커 — 근거 초안(원문 그대로 인용) → 대본·화면 계획 초안. 2026-10-30. docs/deviation-drinks-develop.md

    python -m engine.drinks_develop      # 대기 중인 개발 요청을 처리(대시보드 [근거 초안 만들기]·[제작안 초안 만들기])

두 단계 요청(승인은 사람이 화면에서 한다 — 이 워커는 초안까지만 쓰고 제출·승인 함수를 부르지 않는다):
  evidence  소재 → 출처 찾기(무료) → 출처마다 주장 추출(모델) → **원문 인용을 코드가 글자 단위로 대조** → 근거 초안(drinks_develop_save_evidence)
  plan      운영자가 승인한 근거 버전의 핵심 주장만으로 설명형 길이(config.DRINKS_DEVELOP_SECONDS·_SCENES)의 대본·화면 계획(모델) → 코드 검사(+Jev 근거 판정, 켜졌을 때) →
            막히면 딱 한 번 다시 쓴다 → 그래도 막히면 **저장하지 않고** 멈춘다(blocked)

이어 만들기(0064, [이걸로]): 근거 요청에 chain 표시가 있으면 성공할 때 DB 가 대본 요청을 잇는다. 그 대본 요청은 draft_evidence 표시를 달고
  **승인 전 근거**로 쓴다. 표시 없는 대본 요청에는 승인 전 근거를 주지 않는다(assert_review_usable, DB 도 같은 규칙).
  쓸 주장을 고르는 규칙(brief.selected_claim_ids)은 같다. 승인 전 대본은 초안일 뿐 제작·지출로 넘어갈 수 없다.

규칙:
  · 모델을 부르는 모든 곳은 [가잡기 → 호출 → 확정/해제] 를 거친다(Ledger). 결재(budget_id)가 없으면 호출 전에 budget_missing 으로 멈춘다.
    상한(결재 금액·요청 1건 $0.5·호출 20번)은 DB 가 센다 — 이 코드는 예상 금액을 정직하게 말할 뿐이다.
  · 모델 호출은 전부 주입 함수(Deps)다. 테스트는 가짜를 넣는다(실제 모델·네트워크 호출 0).
  · 원문에 없는 인용은 버린다. 인용 대조는 DB 의 quote_check(drinks_norm_text)와 같은 기준으로 하되, 더 보수적이다(아래 verify_quote).
  · 주장 문장(text)이 인용을 벗어났는지는 코드가 숫자만 본다 — 뜻의 비약은 AI 사실 확인·Jev(켜졌을 때)와 운영자 검토가 본다.
  · support_review: AI 사실 확인(run_factcheck)을 코드 규칙까지 통과한 주장만 'supported'(한계 칸에 '자동' 표시), 나머지는 not_reviewed.
    2026-11-06 운영자 승인 — 0064 머리말 18행 정책의 반대. 근거·되돌리기: docs/deviation-drinks-auto-factcheck.md
"""

from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
import unicodedata
from urllib.parse import urlsplit
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from . import config
from . import drinks_script_check as script_check
from .drinks_collect import DbError, supabase_rpc
from .util import log

Rpc = Callable[[str, dict[str, Any]], Any]
CLAIM_TYPES = ("product_fact", "process", "comparison", "opinion")


class DevelopError(Exception):
    """작업을 멈춘다. outcome: blocked(사람이 손봐야 함) | failed(실행 문제)."""

    def __init__(self, code: str, message: str, outcome: str = "blocked", result: Optional[dict[str, Any]] = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.outcome = outcome
        self.result = result or {}


# ─────────────────────────────────────────────────────────────
# 원문 인용 대조 — 이 파일에서 가장 중요한 코드
# ─────────────────────────────────────────────────────────────

_ASCII_WS = re.compile(r"[ \t\n\r\f\v]+")
_UNI_WS = re.compile(r"\s+")
_ELLIPSIS = re.compile(r"…|\.{3,}")


def clean_source_text(raw: str) -> str:
    """가져온 글을 보관용으로: NFC, 모든 유니코드 공백 → 보통 공백 한 칸. 보관하는 본문과 대조하는 본문이 같아지게 한다."""
    return _UNI_WS.sub(" ", unicodedata.normalize("NFC", raw or "")).strip()


def _db_like(s: str) -> str:
    """DB drinks_norm_text 와 같은 정규화: 앞뒤 공백 제거 · (ASCII) 공백 연속 한 칸 · 소문자. NFC·유니코드 공백 변환은 하지 않는다."""
    return _ASCII_WS.sub(" ", (s or "").strip()).lower()


def verify_quote(quote: str, source_text: str) -> bool:
    """quote 가 source_text 에 **글자 그대로** 들어 있나(공백·대소문자 차이만 무시).

    ★ 모델이 낸 인용에는 NFC·유니코드 공백 정리를 해 준다(모델은 NBSP 를 못 낸다). 그러나 원문 쪽은 손대지 않는다 —
      DB 가 같은 원문에 같은 기준으로 다시 재므로, 여기서 더 너그러우면 'Python 은 통과, DB 는 불일치'가 생긴다.
    ★ 줄임표(…, ...)가 든 인용은 이어 붙인 발췌라서 글자 그대로가 아니다 — 거절한다. 너무 짧은 인용도 거절한다."""
    q = clean_source_text(quote)
    if not (config.DRINKS_DEVELOP_QUOTE_MIN_CHARS <= len(q) <= config.DRINKS_DEVELOP_QUOTE_MAX_CHARS):
        return False
    if _ELLIPSIS.search(q):
        return False
    return _db_like(q) in _db_like(source_text)


def _numbers(s: str) -> set[str]:
    return script_check._nums(s)


def verify_claims(raw: list[Any], source_text: str, *, snippet_numbers: bool = True) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """모델이 뽑은 주장 → (원문 대조를 통과한 것, 버린 이유별 개수). 통과 못 한 주장은 조용히 버리지 않고 센다."""
    kept: list[dict[str, Any]] = []
    dropped: dict[str, int] = {}
    seen: set[str] = set()

    def drop(why: str) -> None:
        dropped[why] = dropped.get(why, 0) + 1

    for c in raw or []:
        if not isinstance(c, dict):
            drop("not_object")
            continue
        text = str(c.get("text") or "").strip()
        quote = str(c.get("original_quote") or "").strip()
        ctype = str(c.get("claim_type") or "").strip()
        if not text or not quote:
            drop("empty")
            continue
        if ctype not in CLAIM_TYPES:
            drop("bad_type")
            continue
        if not verify_quote(quote, source_text):
            drop("quote_not_in_source")
            continue
        key = _db_like(clean_source_text(quote))
        if key in seen:
            drop("duplicate_quote")
            continue
        # 주장 문장의 숫자는 인용에 있어야 한다(환산·계산한 숫자는 원문 숫자가 아니다 — 2026-10-26 사고와 같은 종류)
        if snippet_numbers and (_numbers(text) - _numbers(quote)):
            drop("number_not_in_quote")
            continue
        seen.add(key)
        kept.append({"text": text, "original_quote": clean_source_text(quote), "claim_type": ctype})
    return kept, dropped


# ─────────────────────────────────────────────────────────────
# 비용 — 가잡기 · 호출 · 확정/해제
# ─────────────────────────────────────────────────────────────

def _price(model: str) -> dict[str, float]:
    p = config.TEXT_PRICING.get(model)
    if not p:
        raise DevelopError("price_unknown", f"단가표에 없는 모델입니다: {model} — 비용을 말할 수 없으면 부르지 않습니다", "failed")
    return p


def estimate_usd(model: str, in_chars: int, max_out_tokens: int) -> float:
    """호출 1회의 **상한** 예상(입력 추정 + 출력 상한). 결제 실패 대체 모델이 더 비싸면 그 단가로 센다. 올림해서 0 이 되지 않는다."""
    models = [model]
    fb = getattr(config, "LLM_PAYMENT_FALLBACK_MODEL", None)
    if fb and model.lower().startswith("gemini") and fb in config.TEXT_PRICING:
        models.append(fb)
    ds_fb = getattr(config, "LLM_DEEPSEEK_PAYMENT_FALLBACK_MODEL", None)
    if ds_fb and model.lower().startswith("deepseek") and ds_fb in config.TEXT_PRICING:
        models.append(ds_fb)
    in_tokens = in_chars / max(config.DRINKS_DEVELOP_CHARS_PER_TOKEN, 0.5)
    best = 0.0
    for m in models:
        p = _price(m)
        best = max(best, in_tokens * p["text_input_per_token"] + max_out_tokens * p["text_output_per_token"])
    return max(round(best + 0.00005, 4), 0.0001)


def usage_usd(model: str, usage: dict[str, Any]) -> float:
    p = config.TEXT_PRICING.get(model) or {}
    cin = int(usage.get("promptTokenCount") or usage.get("input_tokens") or usage.get("prompt_tokens") or 0)
    cout = int(usage.get("candidatesTokenCount") or usage.get("output_tokens") or usage.get("completion_tokens") or 0)
    cout += int(usage.get("thoughtsTokenCount") or 0)
    return cin * float(p.get("text_input_per_token", 0.0)) + cout * float(p.get("text_output_per_token", 0.0))


@dataclass
class UsageBox:
    usd: float = 0.0
    calls: int = 0

    def add(self, model: str, usage: dict[str, Any]) -> None:
        self.usd += usage_usd(model, usage)
        self.calls += 1


@contextmanager
def capture_usage():
    """engine/llm.py 의 텍스트 사용량 기록(_record_text_usage)을 엿본다 — 원래 기록(비용 원장)은 그대로 하고 실제 금액만 모은다."""
    from . import llm

    box = UsageBox()
    orig = llm._record_text_usage

    def wrapper(model: str, usage: dict[str, Any]) -> None:
        box.add(model, usage or {})
        return orig(model, usage)

    llm._record_text_usage = wrapper
    try:
        yield box
    finally:
        llm._record_text_usage = orig


def payment_required(exc: BaseException) -> bool:
    """공급자가 402(결제 필요)로 거절했나 — 잔액 부족. 재시도로 풀리지 않는다."""
    import httpx

    return isinstance(exc, httpx.HTTPStatusError) and exc.response is not None and exc.response.status_code == 402


def _maybe_billed(exc: BaseException) -> bool:
    """보낸 뒤 응답을 못 받은 실패인가(읽기·쓰기 타임아웃, 끊김). 연결 전 실패·상태 코드 오류는 아니다."""
    import httpx

    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)):
        return False
    if isinstance(exc, (httpx.TimeoutException, httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError)):
        return True
    try:
        from anthropic import APIConnectionError, APITimeoutError
    except ImportError:  # pragma: no cover
        return False
    return isinstance(exc, APITimeoutError) or (isinstance(exc, APIConnectionError) and "timed out" in str(exc).lower())


class Ledger:
    """모델 호출 1회 = 가잡기 → 호출 → 확정(실제 금액; 모르면 예상 금액) 또는 해제(실패). 결재가 없으면 호출 전에 멈춘다."""

    def __init__(self, rpc: Rpc, lease: dict[str, Any], budget_id: Optional[str]):
        self.rpc = rpc
        self.lease = lease
        self.budget_id = budget_id
        self.calls: list[dict[str, Any]] = []
        self.spent = 0.0

    def run(self, model: str, est_usd: float, fn: Callable[[], Any], note: str, *, single_submission: bool = False) -> Any:
        if not self.budget_id:
            raise DevelopError("budget_missing", "결재(예산)가 없는 요청은 모델을 부를 수 없습니다 — 대시보드에서 개발 결재를 열고 다시 요청하세요")
        try:
            hold = self.rpc("drinks_develop_hold", {**self.lease, "est_usd": est_usd, "model": model, "note": note})
        except DbError as exc:
            if exc.code in ("budget_exceeded", "request_cap_exceeded", "approval_closed", "approval_expired", "hold_limit", "budget_missing"):
                raise DevelopError(exc.code, exc.message) from exc
            if exc.code == "canceled":
                raise DevelopError("canceled", exc.message, "failed") from exc
            raise
        with capture_usage() as box:
            try:
                value = fn()
            except BaseException as exc:  # noqa: BLE001 — 실패한 호출은 해제(청구 확인 전이라도 쓴 분은 아래에서 확정)
                if box.calls and box.usd > 0:
                    self.rpc("drinks_develop_settle", {"hold_id": hold["hold_id"], "outcome": "settled", "actual_usd": round(box.usd, 4),
                                                       "note": f"{note} — 실패했지만 사용량이 기록됨({type(exc).__name__})"})
                    self.spent += box.usd
                elif _maybe_billed(exc) or (single_submission and _provider_server_error(exc)):
                    # 리뷰 R1 곁가지(2026-11-04): 응답 전에 끊긴 호출은 공급자가 처리·청구했을 수 있다. 사용량이 안 잡혔다고 0원으로 풀지 않는다
                    # (지출을 작게 적지 않는다). engine/llm.py 가 타임아웃을 자체 재시도하므로 실제로는 여러 번 보냈을 수도 있다 — 노트에 남긴다.
                    submissions = 1 if single_submission else config.HTTP_MAX_RETRIES
                    self.rpc("drinks_develop_settle", {"hold_id": hold["hold_id"], "outcome": "settled", "actual_usd": round(est_usd, 4),
                                                       "note": f"{note} — 결과 불명({type(exc).__name__}), 예상 금액으로 확정(최대 {submissions}회 전송 가능)"})
                    self.spent += est_usd
                else:
                    self.rpc("drinks_develop_settle", {"hold_id": hold["hold_id"], "outcome": "released", "note": f"{note} — 실패({type(exc).__name__})"})
                raise
        actual = box.usd if box.calls else est_usd   # 사용량을 모르면 예상 금액으로 확정(지출을 작게 적지 않는다)
        self.rpc("drinks_develop_settle", {"hold_id": hold["hold_id"], "outcome": "settled", "actual_usd": round(actual, 4),
                                           "note": note + ("" if box.calls else " — 사용량 미확인, 예상 금액으로 확정")})
        self.spent += actual
        self.calls.append({"model": model, "est_usd": est_usd, "actual_usd": round(actual, 4), "note": note})
        return value


def _provider_server_error(exc: BaseException) -> bool:
    import httpx

    return isinstance(exc, httpx.HTTPStatusError) and 500 <= exc.response.status_code < 600


# ─────────────────────────────────────────────────────────────
# 실제 모델 호출(주입 기본값) — 0단계 테스트는 쓰지 않는다
# ─────────────────────────────────────────────────────────────

EXTRACT_SYSTEM = (
    "너는 술(위스키·사케·전통주) 이야기를 만드는 팩트체커다. 주어진 '원문'에서, 질문에 답하는 데 쓸 수 있는 사실 주장만 뽑는다.\n"
    "규칙:\n"
    "1. original_quote 는 원문에서 **글자 그대로 복사한 연속된 한 구절**이다(20~500자). 번역·요약·줄임표(…)·이어 붙이기 금지. 원문 언어 그대로.\n"
    "2. text 는 그 구절이 말하는 것을 한국어 한 문장으로 쓴다. 구절에 없는 숫자·양·권고·결론을 더하지 않는다. 숫자는 구절에 있는 그대로만 쓴다(환산·계산 금지).\n"
    "3. 원문이 말하지 않은 것(처방, '~하면 좋다', 추론)은 뽑지 않는다. 확실하지 않으면 빼는 것이 맞다.\n"
    "4. claim_type: product_fact(제품·기준·정의), process(만드는/작용하는 과정), comparison(비교), opinion(누군가의 의견·평가).\n"
    "5. 최대 8개. 답은 JSON 만: {\"claims\": [{\"text\": \"…\", \"original_quote\": \"…\", \"claim_type\": \"process\"}]}"
)

def _visual_claim_rules() -> str:
    """설명형 시각 주장표(기획 v2 §3-4) — 화면이 사실이라고 말하는 것을 장면마다 적게 한다. 코드 검사(visual_claim_checks)와 같은 말이다."""
    labels = config.DRINKS_EXPLAINER_DEPICTION_LABELS
    return (
        "- 설명형은 모든 화면이 영상이다. visual_role 은 reality 또는 mechanism 만 쓴다(text_card 금지). 글자가 꼭 필요한 정보(날짜 종류·규칙 이름)는 "
        "reality 장면의 overlays 칸에 쓴다 — 코드가 영상 위에 글자 카드로 얹는다.\n"
        "- 모든 장면에 시각 주장표 네 칸을 쓴다(한국어): visual_claim_ko(이 화면이 시청자에게 사실이라고 말하는 것 한 줄), "
        "allowed_simplification(허용한 단순화. 없으면 '없음'), forbidden_misreading(시청자가 오해하면 안 되는 것), "
        f"depiction_label(mechanism 은 '{labels['mechanism']}', reality 는 '{labels['reality']}').\n"
        f"- claim_ids 가 없는 장면의 visual_claim_ko 는 '{config.DRINKS_EXPLAINER_MOOD_PREFIX}'로 시작하고 사실 주장·숫자를 담지 않는다. "
        "visual_claim_ko 의 숫자도 인용에 있는 것만 쓴다.\n"
        "- 모든 장면에 motion_prompt 를 쓴다(영어, 필수). 시작 그림에서 무엇이 어떻게 움직이는지만 적는다(카메라 한 가지 + 피사체 움직임 한두 가지) — "
        "설명형은 이 문장으로 클립을 산다. 장면을 다시 묘사하지 않는다(시작 그림이 이미 장면이다).\n"
        "- 2번 이후 모든 장면에 continuity(경계 종류)를 쓴다: 'ref:N'(N번 장면에서 선택된 클립의 마지막 프레임을 그대로 이어 그린다 — 같은 잔·같은 테이블), "
        "'match'(바로 앞 장면이 그대로 이어진다, ref:(앞 번호)와 같다), 'cut'(새 장면·새 장소). 역할이 바뀌는 자리(실사 → 도해)는 'cut' 으로 적는다 — "
        "코드가 '같은 잔의 속으로 들어가는 전환'으로 처리한다. 'match'·'ref' 는 정말 같은 물건·같은 조명이 이어질 때만 쓴다(그 장면은 앞 장면이 다 만들어진 뒤에 산다).\n"
        "- 첫 장면은 질문이고, 첫 번째 mechanism 장면이 훅이다(그 장면의 결정적 순간을 영상 맨 앞에 먼저 보여 준다). 그래서 첫 mechanism 장면의 "
        "transformation 은 1~2초 안에 눈으로 보이는 변화여야 한다.\n"
    )


def plan_system() -> str:
    """대본 지시문. 길이·장면 수는 config 에서 읽는다 — 코드 검사(develop_checks)와 같은 값이어야 모델이 헛걸음하지 않는다."""
    (lo, hi), (slo, shi) = config.DRINKS_DEVELOP_SCENES, config.DRINKS_DEVELOP_SECONDS
    contract = config.DRINKS_DEVELOP_EXPLAINER_CONTRACT
    return (
        f"너는 술 숏폼 릴스(말 길이 {slo:g}~{shi:g}초) 대본과 화면 계획을 쓴다. 입력으로 받은 '승인된 근거'(주장과 원문 인용)만 쓴다. JSON 만 낸다.\n"
        "엄격한 규칙:\n"
        "- 근거에 없는 숫자·양(방울·티스푼·ml·잔)·처방('~해 보세요')·결론·인과를 만들지 않는다. 인용에 있는 숫자만 쓴다. 근거의 claim_id 만 쓴다.\n"
        "- 대본은 대중이 한 번에 알아듣는 쉬운 구어체(말하듯 ~해요/~예요). 문어체(-습니다) 금지. 한 장면 나레이션은 한두 문장, 짧게.\n"
        "- 재미가 먼저다(2026-11-10 운영자): 첫 장면은 흔한 오해를 깨거나 호기심을 찌르는 한마디. 일상 비유 하나를 정해 끝까지 민다"
        "(장면마다 비유를 바꾸지 않는다). 비유는 사실 주장이 아니라 근거가 필요 없지만, 숫자·사실은 근거 문장 그대로다.\n"
        "- 마지막 장면은 소재 질문에 대한 답을 한 줄로 닫는다 — 질문과 상관없는 사실로 끝내지 않는다.\n"
        f"- 장면은 {lo}~{hi}개, 장면 timing_sec 합계 {slo:g}~{shi:g}초. 1번 장면은 첫 마디부터 시청자가 믿던 흔한 오해를 찌르는 질문이다(물음표, 예: '~인 줄 알았죠?'). "
        "주제 이름 나열('약주, 탁주.')이나 '~의 차이는 뭘까요?' 같은 교과서 질문으로 열지 않는다 — 시청자는 3초 안에 넘긴다(2026-11 인스타 실측: 평균 5초). 마지막은 근거가 말하는 선에서 마무리. "
        "근거가 모자라면 길이를 채우려고 말을 지어내지 않는다.\n"
        "- 사실을 말하는 장면(content_kind=fact)은 claim_ids 에 근거를 단다. 도입·전환(transition)은 비워도 된다.\n"
        + ("- 각 장면: narration, visual_role(reality|mechanism), content_kind, claim_ids, timing_sec, answers_ko(이 장면이 답하는 질문), "
           "staging_ko(화면에서 무슨 일이 일어나나), explanation, visual_prompt(영어), overlays(선택), "
           "continuity('ref:N' | 'match' | 'cut' — 2번 이후 필수), motion_prompt(영어, 필수), visual_claim_ko, allowed_simplification, forbidden_misreading, depiction_label.\n"
           if contract else
           "- 각 장면: narration, visual_role(reality|mechanism|text_card), content_kind, claim_ids, timing_sec, answers_ko(이 장면이 답하는 질문), "
           "staging_ko(화면에서 무슨 일이 일어나나), explanation, visual_prompt(영어), "
           "continuity(앞 장면 이어 그리기면 'ref:N'), motion_prompt(영어, 선택).\n")
        + (_visual_claim_rules() if contract else "")
        # ★ 2026-10-30 1단계 실측: "무엇이 보이고 무엇이 바뀌나"라고만 적었더니 모델이 {visible, changes} 두 칸만 만들어
        #   엔진 게이트(photo_contract.mechanism_spec_complete)에 두 편 모두 막혔다 — 지시문을 검사 규칙과 같은 말로 맞춘다.
        + "- visual_role=mechanism 은 **눈에 보이는 과정(채우기·밀봉·섞기·떠오르기처럼 무언가가 바뀌는 장면)**에만 쓴다. 표시 규칙·분류처럼 과정이 아닌 사실은 "
        + ("reality(실제 사물·행동 장면)로 한다. " if contract else "reality(실제 사물·행동 장면) 또는 text_card 로 한다. ")
        + "mechanism 장면에는 반드시 이 다섯 칸을 모두 채운 mechanism 객체를 단다(영어): "
        "{\"subject\": \"장면의 주인공 사물\", \"components\": [\"알아볼 수 있는 실제 물건 2개 이상\"], \"relationship\": \"부품끼리의 관계\", "
        "\"initial_state\": \"처음 상태\", \"transformation\": \"무엇이 어떻게 바뀌나\", \"final_state\": \"끝 상태\", \"highlighted_element\": \"설명 대상\", "
        "\"claim_ids\": [근거 id]}.\n"
        # ★ 같은 실측: 라벨이 소재라 "label·letters·inscription·no text" 를 쓴 지시문이 전부 '화면에 글자 요구'로 막혔다
        #   (부정어로는 못 막는다 — 엔진 교훈). 낱말 자체를 쓰지 않게 하고, 무엇을 보여 줄지를 긍정으로 쓰게 한다.
        "- visual_prompt 에는 label, text, letters, words, numbers, inscription, sign, caption, chart, diagram, arrow, legend 같은 낱말을 "
        "**쓰지 않는다**('no text' 같은 부정도 쓰지 않는다). 라벨·날짜·표시 규칙이 주제여도 그림은 병을 옆이나 뒤에서 보거나, 담기·밀봉·고르기 같은 "
        "손의 행동으로 보여 준다. "
        + ("글자가 꼭 필요한 정보(날짜 종류·규칙 이름)는 overlays 칸으로만 쓴다.\n" if contract
           else "글자가 꼭 필요한 정보(날짜 종류·규칙 이름)는 text_card 장면의 explanation 으로만 쓴다.\n")
        + "- viewer_conclusion: {\"text\": \"시청자가 이어 들으면 내리는 결론 한 줄\", \"claim_ids\": [근거 id…]} — 결론도 인용 안에서만.\n"
        "- 출력 형식: {\"scenes\": [...], \"viewer_conclusion\": {...}}"
    )


def _gold_example() -> str:
    """손으로 만든 통과 사례(whisky-water-v1)의 모양을 예시로 보인다. 파일이 없으면 빈 문자열."""
    try:
        path = Path(__file__).resolve().parents[1] / "docs" / "drinks-pilot" / "whisky-water-v1.json"
        d = json.loads(path.read_text(encoding="utf-8"))
        ex = {"claims": [{k: c[k] for k in ("claim_id", "text", "original_quote") if k in c} for c in d["claims"][:3]],
              # ★ 2026-10-30: 앞 3개만 보여 줬더니 도해(mechanism) 장면 예시가 하나도 없었다 — 완전한 구조를 가진 첫 도해 장면을 함께 보인다.
              "scenes": d["scenes"][:3] + [s for s in d["scenes"] if isinstance(s.get("mechanism"), dict)][:1],
              "viewer_conclusion": d.get("viewer_conclusion")}
        return json.dumps(ex, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        return ""


def llm_extract_claims(question: str, source_text: str) -> list[dict[str, Any]]:
    from . import llm

    llm.set_text_purpose("drinks_develop_evidence")
    out = llm.call_json(model=config.DRINKS_DEVELOP_EXTRACT_MODEL, system=EXTRACT_SYSTEM,
                        user=f"질문: {question}\n\n원문:\n{source_text}", max_tokens=config.DRINKS_DEVELOP_EXTRACT_MAX_TOKENS)
    return [c for c in (out.get("claims") or []) if isinstance(c, dict)]


def plan_user_prompt(question: str, claims: list[dict[str, Any]], brief: dict[str, Any], feedback: Optional[list[str]]) -> str:
    rows = [{"claim_id": c.get("claim_id"), "text": c.get("text"), "claim_type": c.get("claim_type"),
             "quotes": [r.get("original_quote") for r in (c.get("source_refs") or []) if isinstance(r, dict)]} for c in claims]
    parts = [f"소재 질문: {question}", f"핵심 메시지(운영자): {brief.get('core_takeaway') or '(없음)'}",
             "승인된 근거:\n" + json.dumps(rows, ensure_ascii=False)]
    ex = _gold_example()
    if ex:
        parts.append(("통과한 사례의 모양(내용을 베끼지 말고 형식만 참고. 옛 길이의 사례라 장면 수·길이·시각 주장표는 위 규칙을 따른다):\n"
                      if config.DRINKS_DEVELOP_EXPLAINER_CONTRACT else "통과한 사례의 모양(내용을 베끼지 말고 형식만 참고):\n") + ex)
    rewrite = brief.get("_rewrite") or {}
    if rewrite.get("instruction"):
        # 운영자 코멘트(0078 스튜디오). 근거 밖으로 나가라는 뜻이 아니다 — 근거 규칙이 먼저다.
        parts.append("운영자 수정 코멘트(근거 규칙을 지키는 범위에서 따른다): " + str(rewrite["instruction"])[:500])
        if rewrite.get("current_scenes"):
            parts.append("지금 초안(이것을 바탕으로 고쳐 쓴다):\n" + json.dumps(rewrite["current_scenes"], ensure_ascii=False)[:8000])
    if feedback:
        parts.append("직전 초안이 아래 검사에 막혔다. 같은 문제를 고쳐서 처음부터 다시 쓴다:\n" + "\n".join(f"- {m}" for m in feedback))
    return "\n\n".join(parts)


def llm_write_plan(question: str, claims: list[dict[str, Any]], brief: dict[str, Any], feedback: Optional[list[str]] = None) -> dict[str, Any]:
    from . import llm

    llm.set_text_purpose("drinks_develop_plan")
    return llm.call_json(model=config.DRINKS_DEVELOP_PLAN_MODEL, system=plan_system(),
                         user=plan_user_prompt(question, claims, brief, feedback), max_tokens=config.DRINKS_DEVELOP_PLAN_MAX_TOKENS)


def jev_unsupported_p(narration: str, source: str) -> Optional[float]:
    """Jev 근거 판정(켜졌을 때만). 못 물으면 None(fail-open) — 신호이지 차단이 아니다."""
    if not config.DRINKS_DEVELOP_JEV_ENABLED:
        return None
    try:
        from . import decide

        return decide.unsupported_claim_p(narration, source) if decide.enabled() else None
    except Exception:  # noqa: BLE001
        return None


def _llm_write_card_plan(*args: Any, **kwargs: Any) -> dict[str, Any]:
    from . import drinks_card_plan

    return drinks_card_plan.llm_write_card_plan(*args, **kwargs)


def llm_write_jjeri(prompt: str, user: str) -> str:
    """One HTTP submission per held call, without generic JSON retries or provider fallback."""
    from . import llm

    llm.set_text_purpose("drinks_develop_jjeri")
    # 한 번만 보낸다(재시도·대체 공급자 없음 — 비용 보류 1건 = 호출 1건). 모델은 Haiku 5.5(2026-12-03).
    text = llm._anthropic_submit(model=config.DRINKS_JJERI_MODEL, system=prompt, user=user,
                                 max_tokens=config.DRINKS_DEVELOP_PLAN_MAX_TOKENS)
    return strip_json_fence(text)


def strip_json_fence(text: str) -> str:
    """```json … ``` 울타리·앞뒤 군말을 벗겨 JSON 본문만. 옛 DeepSeek 경로의 JSON 강제(response_format)가 Anthropic 에는 없다 —
    소비자(jjeri directive·anatomy evidence)는 날 json.loads 라 울타리 하나로 유료 교정 호출이 한 번 더 나간다(2026-12-03 독립 검사)."""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else s[3:]
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    a, b = s.find("{"), s.rfind("}")
    return s[a:b + 1] if 0 <= a < b else s.strip()


@dataclass
class Deps:
    extract_claims: Callable[[str, str], list[dict[str, Any]]] = llm_extract_claims
    write_plan: Callable[..., dict[str, Any]] = llm_write_plan
    write_card_plan: Callable[..., dict[str, Any]] = _llm_write_card_plan   # 카드뉴스(0065, engine/drinks_card_plan.py)
    jev_check: Callable[[str, str], Optional[float]] = jev_unsupported_p
    # (topic, context, claims) → 모델 JSON. None 이면 llm_factcheck(실제 모델) — 테스트는 가짜를 넣는다
    factcheck: Optional[Callable[..., Any]] = None
    # (topic, claims) → {"question","title","why_ko"}. None 이면 llm_reframe(실제 모델) — 근거 막힘 해결안(2026-11-13)
    reframe: Optional[Callable[..., Any]] = None
    fetcher_factory: Optional[Callable[[list[str]], Any]] = None   # hosts → SafeFetcher 같은 것(get 메서드)
    # question → [{"url","title"}]. None 이면 웹 검색을 하지 않는다(시험 기본). 운영 워커는 llm.gemini_web_search 를 넣는다(main).
    web_search: Optional[Callable[[str], list[dict[str, str]]]] = None
    jjeri_respond: Optional[Callable[[str, str], str]] = None
    jjeri_anatomy_enabled: bool = False

    def __post_init__(self) -> None:
        if self.factcheck is None:
            self.factcheck = llm_factcheck
        if self.reframe is None:
            self.reframe = llm_reframe

    def fetcher(self, hosts: list[str]) -> Any:
        if self.fetcher_factory:
            return self.fetcher_factory(hosts)
        from .drinks_fetch import SafeFetcher

        return SafeFetcher(hosts, interval_sec=config.DRINKS_MIN_INTERVAL_SEC, max_requests=12)


# ─────────────────────────────────────────────────────────────
# 출처 찾기 (evidence)
# ─────────────────────────────────────────────────────────────

@dataclass
class Source:
    origin: str                      # linked(운영자 등록) | collected(승인 수집원) | official | europepmc
    title: str
    text: Optional[str]              # None = 본문 없음(주소만 등록됨)
    snapshot_id: Optional[str] = None
    url: Optional[str] = None
    publisher: Optional[str] = None
    source_kind: str = "other"
    rights_status: str = "unknown"
    usage_terms: Optional[str] = None
    role: Optional[str] = None
    new_source: dict[str, Any] = field(default_factory=dict)   # snapshot_id 가 없을 때 drinks_develop_add_source 에 보낼 출처


_STOP = {"the", "and", "for", "why", "how", "what", "does", "with", "that", "this", "왜", "어떻게", "무엇", "하는", "있는", "에서", "으로", "이유"}


def topic_terms(topic: dict[str, Any]) -> list[str]:
    raw = " ".join(str(topic.get(k) or "") for k in ("title", "question", "target_subject", "angle"))
    toks = [t.lower() for t in re.findall(r"[A-Za-z0-9가-힣一-龥ぁ-んァ-ヶ]{2,}", raw)]
    out: list[str] = []
    for t in toks:
        if t not in _STOP and t not in out:
            out.append(t)
    return out[:8]


def ascii_query_terms(topic: dict[str, Any]) -> list[str]:
    return [t for t in topic_terms(topic) if re.fullmatch(r"[a-z0-9]+", t)]


def jats_to_text(xml: str) -> str:
    """Europe PMC fullTextXML(JATS) → 본문. <body> 가 없으면 <abstract>. 참고문헌은 버린다."""
    s = xml or ""
    s = re.sub(r"<ref-list\b.*?</ref-list>", " ", s, flags=re.S)
    m = re.search(r"<body\b[^>]*>(?P<b>.*?)</body>", s, re.S) or re.search(r"<abstract\b[^>]*>(?P<b>.*?)</abstract>", s, re.S)
    if not m:
        return ""
    t = re.sub(r"</(p|sec|title|list-item|caption)>", "\n", m.group("b"))
    t = re.sub(r"<[^>]+>", " ", t)
    return clean_source_text(html_mod.unescape(t))


def _decode(res: Any) -> str:
    body = getattr(res, "body", b"")
    if isinstance(body, str):
        return body
    return body.decode(getattr(res, "charset", None) or "utf-8", "replace")


# 워커가 직접 가져온 출처의 연결 메모. 화면(web/lib/drinks/model.ts::depthLabel)이 이 글로 '직접 입력'이 아님을 알아본다 — 바꾸면 둘 다 바꾼다.
AUTO_SOURCE_NOTE = "자동 개발: 공식 출처 목록에서 가져온 원문"
_SECOND_LEVEL = {"co", "or", "go", "ac", "ne", "re", "gov", "org", "com", "net", "edu", "nhs", "mil", "lg", "ed", "gr", "ad"}


def registrable_domain(url: Optional[str]) -> Optional[str]:
    """주소 → 등록 도메인(대강). www.nta.go.jp → nta.go.jp, www.legislation.gov.uk → legislation.gov.uk, encykorea.aks.ac.kr → aks.ac.kr."""
    from urllib.parse import urlsplit

    host = (urlsplit(url or "").hostname or "").lower().strip(".")
    if not host:
        return None
    parts = host.split(".")
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in _SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def origin_group_of(publisher: Optional[str], url: Optional[str]) -> Optional[str]:
    """원출처 묶음을 자동으로(2026-11-06, 운영자 승인 — docs/deviation-drinks-auto-factcheck.md §C). 발행처가 있으면 발행처, 없으면 등록 도메인.
    ★ 0050 의 '운영자가 정한 묶음만 센다'(정책 ②)를 뒤집는 것이다. 비교 주장의 '독립 출처 2곳' 경고가 이 값으로 계산된다. 운영자는 고급 칸에서 바꿀 수 있다."""
    p = re.sub(r"\s+", " ", str(publisher or "")).strip()
    return p[:120] if p else registrable_domain(url)


def find_europepmc(topic: dict[str, Any], fetcher: Any) -> tuple[list[Source], list[str]]:
    """오픈액세스(CC 라이선스) 논문. 기본 꺼짐(config.DRINKS_DEVELOP_EUROPEPMC_ENABLED). 영어 낱말이 없으면 건너뛴다."""
    from .drinks_fetch import FEED_TYPES, JSON_TYPES, FetchError

    notes: list[str] = []
    terms = ascii_query_terms(topic)
    if not terms:
        return [], ["europepmc: 소재에 영어 검색어가 없어 건너뜀"]
    query = "(" + " AND ".join(f'"{t}"' for t in terms[:4]) + ") AND OPEN_ACCESS:Y"
    out: list[Source] = []
    try:
        res = fetcher.get(f"{config.EUROPEPMC_REST_BASE}/search", accept=JSON_TYPES,
                          params={"query": query, "format": "json", "resultType": "core", "pageSize": config.DRINKS_DEVELOP_EUROPEPMC_PAGE_SIZE})
        hits = (json.loads(_decode(res)).get("resultList") or {}).get("result") or []
    except (FetchError, ValueError) as exc:
        return [], [f"europepmc: 검색 실패({getattr(exc, 'code', type(exc).__name__)})"]
    for h in hits:
        lic = str(h.get("license") or "").lower().strip()
        pmcid = h.get("pmcid")
        if not pmcid or not lic.startswith("cc"):
            continue
        try:
            xml = _decode(fetcher.get(f"{config.EUROPEPMC_REST_BASE}/{pmcid}/fullTextXML", accept=FEED_TYPES))
        except FetchError as exc:
            notes.append(f"europepmc: {pmcid} 본문 실패({exc.code})")
            continue
        text = jats_to_text(xml)
        if not text:
            continue
        doi = h.get("doi")
        url = f"https://doi.org/{doi}" if doi else f"https://europepmc.org/article/PMC/{str(pmcid).removeprefix('PMC')}"
        rights = "quote_ok" if lic in ("cc0", "cc by", "cc by-sa", "cc-by", "cc-by-sa") else "summary_only"
        title = str(h.get("title") or pmcid)
        publisher = f"{h.get('journalTitle') or 'Europe PMC'} ({h.get('pubYear') or '연도 미상'})"
        out.append(Source("europepmc", title, text, url=url, publisher=publisher, source_kind="expert", rights_status=rights,
                          usage_terms=f"{lic.upper()} — 저자·출처 표기", new_source={
                              "canonical_url": url, "title": title, "publisher": publisher, "source_kind": "expert", "depth": "full_text",
                              "body_text": text[: config.DRINKS_MAX_BODY_CHARS], "rights_status": rights,
                              "usage_terms": f"{lic.upper()} — 저자·출처 표기 (Europe PMC {pmcid})", "original_language": "en",
                              "origin_group": origin_group_of(publisher, url), "relation_note": AUTO_SOURCE_NOTE}))
    return out, notes


def find_official(topic: dict[str, Any], deps: Deps) -> tuple[list[Source], list[str]]:
    """운영자가 약관을 확인한 공식·전문 출처 목록(config.DRINKS_DEVELOP_OFFICIAL_SOURCES). terms_verified 아닌 항목은 쓰지 않는다."""
    from urllib.parse import urlsplit

    from .drinks_fetch import FetchError, HTML_TYPES, Robots
    from .drinks_parse import decode, parse_page

    notes: list[str] = []
    terms = topic_terms(topic)
    out: list[Source] = []
    for ent in config.DRINKS_DEVELOP_OFFICIAL_SOURCES:
        if ent.get("terms_verified") is not True:
            continue
        kws = [str(k).lower() for k in ent.get("keywords") or []]
        if kws and not any(k in terms or any(k in t for t in terms) for k in kws):
            continue
        if any(a in t for a in ent.get("not_for") or [] for t in terms):
            continue
        need = ent.get("requires_any") or []
        if need and not any(k in t for k in need for t in terms):
            continue   # 보관·기한 전용 쪽 — 그런 질문이 아니면 읽지 않는다(모델 호출 낭비 방지)
        url = str(ent.get("url") or "")
        host = (urlsplit(url).hostname or "").lower()
        fetcher = deps.fetcher([host])
        try:
            if not Robots(fetcher).allowed(url):
                notes.append(f"official: {ent.get('name')} robots 금지")
                continue
            res = fetcher.get(url, accept=HTML_TYPES)
            page = parse_page(decode(res.body, res.charset), res.url)
        except FetchError as exc:
            notes.append(f"official: {ent.get('name')} 실패({exc.code})")
            continue
        text = clean_source_text(page.text)
        if not text:
            continue
        out.append(Source("official", page.title or str(ent.get("name")), text, url=url, publisher=ent.get("publisher"),
                          source_kind=str(ent.get("source_kind") or "official"), rights_status=str(ent.get("rights_status") or "unknown"),
                          usage_terms=ent.get("usage_terms"), new_source={
                              "canonical_url": url, "title": page.title or ent.get("name"), "publisher": ent.get("publisher"),
                              "source_kind": ent.get("source_kind") or "official", "depth": "full_text",
                              "body_text": text[: config.DRINKS_MAX_BODY_CHARS], "rights_status": ent.get("rights_status") or "unknown",
                              "usage_terms": ent.get("usage_terms"), "original_language": ent.get("language"),
                              "origin_group": origin_group_of(ent.get("publisher"), url), "relation_note": AUTO_SOURCE_NOTE}))
    return out, notes


def web_source_kind(host: str) -> str:
    """웹 검색 문서의 출처 종류 — 주소만 보고 보수적으로. 정부·공공·대학은 official/expert, 나머지는 media."""
    h = host.lower().rstrip(".")
    # 도메인 끝으로만 판정한다(부분 문자열 금지 — foo.gov.example.com 같은 주소가 공식으로 오르지 않게).
    if h.endswith((".ac.kr", ".edu", ".ac.uk", ".ac.jp")) or h == "ncbi.nlm.nih.gov" or h.endswith(".ncbi.nlm.nih.gov"):
        return "expert"
    if h.endswith((".go.kr", ".gov", ".gov.uk", ".go.jp", ".europa.eu", ".gc.ca", ".gov.au")):
        return "official"
    return "media"


def find_web(topic: dict[str, Any], deps: Deps, ledger: Optional[Ledger] = None, *, skip: Optional[set[str]] = None,
             limit: Optional[int] = None) -> tuple[list[Source], list[str]]:
    """질문으로 웹을 검색해 공개 문서를 읽는다(2026-11-18). 쇼핑·커뮤니티·SNS·동영상은 읽지 않는다. 본문은 직접 받아 온다."""
    from urllib.parse import urlsplit

    if not config.DRINKS_DEVELOP_WEB_SEARCH_ENABLED or deps.web_search is None:
        return [], []
    question = str(topic.get("question") or topic.get("title") or "")
    try:
        if ledger is not None:
            hits = ledger.run(config.DRINKS_DEVELOP_WEB_SEARCH_MODEL, config.DRINKS_DEVELOP_WEB_SEARCH_USD, lambda: deps.web_search(question), f"웹 검색: {question[:60]}")
        else:
            hits = deps.web_search(question)
    except DevelopError:
        raise
    except Exception as exc:  # noqa: BLE001 — 검색이 안 돼도 나머지 출처로 계속한다
        return [], [f"web: 검색 실패({type(exc).__name__})"]
    notes: list[str] = []
    out: list[Source] = []
    cap = config.DRINKS_DEVELOP_WEB_MAX_SOURCES if limit is None else limit
    for hit in hits or []:
        if len(out) >= cap:
            break
        url = str(hit.get("url") or "")
        # 이미 읽었거나 운영자가 근거에서 뺀 문서는 내려받기 전에 건너뛴다(코덱스 리뷰)
        if skip is not None:
            k = same_doc_key(url)
            if k and k in skip:
                continue
            if k:
                skip.add(k)
        host = (urlsplit(url).hostname or "").lower()
        if not host or any(host == b or host.endswith("." + b) for b in config.DRINKS_DEVELOP_WEB_BLOCKED_HOSTS):
            notes.append(f"web: {host or url} 건너뜀(쇼핑·커뮤니티·SNS·동영상)")
            continue
        src, note = fetch_page_source(url, deps, str(hit.get("title") or host), "자동 개발: 웹 검색으로 찾은 문서")
        if src is None:
            notes.append(note)
            continue
        out.append(src)
    return out, notes


def fetch_page_source(url: str, deps: Deps, fallback_title: str, relation_note: str) -> tuple[Optional[Source], str]:
    """공개 문서 한 개를 내려받아 근거 출처로(robots 존중). 웹 검색 결과와 사장님이 붙인 링크가 같이 쓴다. 실패면 (None, 사유)."""
    from urllib.parse import urlsplit

    from .drinks_fetch import FetchError, HTML_TYPES, Robots
    from .drinks_parse import decode, parse_page

    host = (urlsplit(url).hostname or "").lower()
    if not host:
        return None, f"web: {url} 주소가 잘못됨"
    fetcher = deps.fetcher([host])
    if fetcher is None:
        return None, f"web: {host} 내려받기 도구 없음"
    try:
        if not Robots(fetcher).allowed(url):
            return None, f"web: {host} robots 금지"
        res = fetcher.get(url, accept=HTML_TYPES)
        page = parse_page(decode(res.body, res.charset), res.url)
    except FetchError as exc:
        return None, f"web: {host} 실패({exc.code})"
    text = clean_source_text(page.text)
    if len(text) < config.DRINKS_MIN_BODY_CHARS:
        return None, f"web: {host} 본문이 짧음"
    kind = web_source_kind(host)
    title = page.title or fallback_title or host
    return Source("web", title, text, url=url, publisher=host, source_kind=kind, rights_status="summary_only",
                  usage_terms=config.DRINKS_DEVELOP_WEB_USAGE_TERMS, new_source={
                      "canonical_url": url, "title": title, "publisher": host, "source_kind": kind, "depth": "full_text",
                      "body_text": text[: config.DRINKS_MAX_BODY_CHARS], "rights_status": "summary_only",
                      "usage_terms": config.DRINKS_DEVELOP_WEB_USAGE_TERMS, "origin_group": origin_group_of(host, url),
                      "relation_note": relation_note}), ""


def gather_sources(job: dict[str, Any], rpc: Rpc, lease: dict[str, Any], deps: Deps,
                   context_out: Optional[list[dict[str, Any]]] = None, ledger: Optional[Ledger] = None,
                   excluded_out: Optional[set[str]] = None) -> tuple[list[Source], list[dict[str, Any]]]:
    """출처 후보를 모은다. 반환: (쓸 수 있는 출처 — 순서 = 우선순위, 쓰지 못한 출처와 이유 목록).
    context_out 을 주면 '질문이 나온 곳'(질문·인기 신호 출처·커뮤니티 글)의 제목·앞부분을 담는다 — 사실 근거가 아니라 AI 사실 확인이
    '사람들이 무엇을 믿고 있나'를 읽는 데만 쓴다."""
    topic = job["topic"]
    skipped: list[dict[str, Any]] = []
    usable: list[Source] = []
    rows = rpc("drinks_develop_sources", {**lease, "terms": topic_terms(topic)}) or []

    def keep_context(r: dict[str, Any], label: Any) -> None:
        if context_out is None or len(context_out) >= config.DRINKS_DEVELOP_FACTCHECK_CONTEXT_MAX:
            return
        body = clean_source_text(str(r.get("body_text") or ""))[: config.DRINKS_DEVELOP_FACTCHECK_CONTEXT_CHARS]
        if label or body:
            context_out.append({"title": str(label or ""), "text": body})

    for r in rows:
        kind = r.get("source_kind") or "other"
        label = r.get("title") or r.get("canonical_url") or r.get("snapshot_id")
        if r.get("linked") and r.get("role") == "discovery":
            keep_context(r, label)
            skipped.append({"title": label, "why": "질문·인기 신호로 붙은 출처라 사실 근거로 쓰지 않음(근거 역할로 바꾸면 쓴다)"})
            continue
        if kind in config.DRINKS_DEVELOP_SOURCE_KINDS_NEVER:
            if r.get("linked"):
                keep_context(r, label)
            skipped.append({"title": label, "why": f"출처 종류가 {kind} 라 사실 근거로 쓰지 않음"})
            continue
        if not r.get("linked") and kind not in config.DRINKS_DEVELOP_SOURCE_KINDS_AUTO:
            skipped.append({"title": label, "why": f"출처 종류가 {kind} 라 자동으로 쓰지 않음(공식·전문·제조사만)"})
            continue
        if not r.get("body_text"):
            # 2026-12-03 스튜디오 개편: 사장님이 붙인 링크(주소만)는 직접 내려받아 근거로 쓴다(독립 검사 ❌3).
            # 종류로 가르지 않는다 — 같은 주소가 예전에 'official' 등으로 등록돼 있으면 DB 가 그 스냅숏을 재사용한다(코덱스 ❌).
            # 공식 목록에 있는 문서만 예외: 그 본문은 find_official 이 채운다.
            if (r.get("linked") and r.get("canonical_url") and r.get("role") != "discovery"
                    and same_doc_key(r["canonical_url"]) not in auto_official_keys()):
                src, note = fetch_page_source(str(r["canonical_url"]), deps, str(label or ""), "사장님이 붙인 참고 링크(내려받음)")
                if src is not None:
                    usable.append(src)
                    continue
                skipped.append({"title": label, "why": f"본문이 없고 주소를 내려받지 못함(사장님 링크) — {note}"})
                continue
            skipped.append({"title": label, "why": "본문이 없고 주소만 등록돼 있음 — 원문을 붙여넣어야 읽을 수 있음"})
            continue
        usable.append(Source("linked" if r.get("linked") else "collected", str(label or ""), r["body_text"], snapshot_id=r["snapshot_id"],
                             url=r.get("canonical_url"), publisher=r.get("publisher"), source_kind=kind,
                             rights_status=r.get("rights_status") or "unknown", usage_terms=r.get("usage_terms"), role=r.get("role")))
    # 운영자가 직접 붙인 출처를 먼저 — 공식 목록에서 낱말로 맞춰 자동으로 붙었던 문서는 뒤로(2026-11-10 버번 27 CFR)
    auto = auto_official_keys()
    usable.sort(key=lambda s: same_doc_key(s.url) in auto)
    notes: list[str] = []
    # 질문으로 찾은 웹 문서를 공식 목록(낱말로 맞춘 문서)보다 앞에 둔다 — 질문에 맞춰 찾은 것이라 엉뚱한 근거가 덜 나온다.
    # 소재에 이미 붙은 문서(운영자가 근거에서 뺀 것 포함)는 내려받지 않는다
    web, n = find_web(topic, deps, ledger, skip={same_doc_key(r.get("canonical_url")) for r in rows} - {""})
    usable += web
    notes += n
    off, n = find_official(topic, deps)
    usable += off
    notes += n
    if config.DRINKS_DEVELOP_EUROPEPMC_ENABLED:
        fetcher = deps.fetcher(list(config.DRINKS_DEVELOP_EUROPEPMC_HOSTS))
        epmc, n = find_europepmc(topic, fetcher)
        usable += epmc
        notes += n
    for n in notes:
        skipped.append({"title": "(찾기)", "why": n})
    # 같은 문서를 두 번 읽지 않는다 — 소재에 이미 붙은 문서(발견 역할로 뺀 것 포함)를 공식 목록이 다시 넣던 일(2026-11-10 버번 27 CFR)
    #   새로 찾은 출처(스냅숏 없음)만 거른다 — 소재에 붙은 스냅숏끼리는 운영자가 고른 것이라 그대로 둔다.
    #   비교 대상은 읽을 스냅숏과 근거에서 뺀(발견 역할) 문서뿐 — 주소만 등록된 문서는 공식 목록이 본문을 채워 읽게 둔다.
    seen = {same_doc_key(s.url) for s in usable if s.snapshot_id}
    seen |= {same_doc_key(r.get("canonical_url")) for r in rows if r.get("linked") and r.get("role") == "discovery"}
    seen -= {""}
    if excluded_out is not None:
        # 더 찾기(dig)가 되살리면 안 되는 문서: 소재에 붙은 문서 전부(발견 역할·쓰지 않는 종류 포함)
        excluded_out |= {same_doc_key(r.get("canonical_url")) for r in rows} - {""}
        excluded_out |= {same_doc_key(s.url) for s in web} - {""}   # 이번에 이미 내려받은 웹 문서(상한에서 빠졌어도 다시 받지 않는다)
    out: list[Source] = []
    for s in usable:
        k = same_doc_key(s.url)
        if not s.snapshot_id and k and k in seen:
            skipped.append({"title": s.title, "why": "이미 소재에 붙은 문서라 다시 읽지 않음(근거에서 뺀 문서면 되살리지 않음)"})
            continue
        seen.add(k)
        out.append(s)
    # 웹 검색 자료에 자리를 남긴다(최소 DRINKS_DEVELOP_WEB_MIN_SLOTS) — 운영자 출처가 상한을 다 채우면 검색비만 쓰고 같은 자료로 다시 판정한다(코덱스 리뷰).
    cap = config.DRINKS_DEVELOP_MAX_SOURCES
    webs = [s for s in out if s.origin == "web"]
    rest = [s for s in out if s.origin != "web"]
    keep_web = min(len(webs), config.DRINKS_DEVELOP_WEB_MIN_SLOTS)
    picked = rest[: cap - keep_web] + webs[:keep_web]
    picked += [s for s in out if s not in picked][: cap - len(picked)]
    order = {id(s): i for i, s in enumerate(out)}
    return sorted(picked, key=lambda s: order[id(s)]), skipped


def auto_official_keys() -> set[str]:
    """공식 출처 목록(낱말로 맞춰 자동으로 붙는 문서)의 주소 키."""
    return {same_doc_key(e.get("url")) for e in config.DRINKS_DEVELOP_OFFICIAL_SOURCES} - {""}


def same_doc_key(url: Any) -> str:
    """주소에서 http/https·www·끝 슬래시·#조각 차이를 지운 비교 키."""
    try:
        p = urlsplit(str(url or "").strip())
        host = p.hostname
    except ValueError:   # 깨진 주소 하나로 출처 모으기 전체가 멈추지 않게 — 비교하지 않는다
        return ""
    if not host:
        return ""
    return (host.lower().removeprefix("www.") + p.path.rstrip("/") + (f"?{p.query}" if p.query else ""))


def off_topic_message(topic: dict[str, Any], qa: dict[str, Any], report: list[dict[str, Any]], skipped: list[dict[str, Any]],
                      rescue: Optional[dict[str, Any]] = None) -> str:
    lines = [f"모은 근거로는 소재 질문(\"{topic.get('question') or topic.get('title') or ''}\")에 답할 수 없습니다."]
    if qa.get("missing_ko"):
        lines.append(f"빠진 것: {qa['missing_ko']}")
    if report:
        lines.append("읽은 출처: " + "; ".join(f"{r['title']}({r['claims_kept']}건)" for r in report))
    for s in skipped[:4]:
        lines.append(f"- 건너뜀: {s['title']} — {s['why']}")
    if rescue:
        lines.append(f"해결안: 질문을 “{rescue['question']}”(으)로 바꾸면 지금 모은 근거로 답할 수 있습니다(AI 사실 확인 미리 통과). "
                     "[해결안 적용]을 누르면 근거를 다시 사지 않고 이어 만듭니다. 원래 질문을 지키려면 아래처럼 출처를 붙이세요.")
    lines.append("해야 할 일: 질문의 핵심을 직접 설명하는 출처(제조사·전문지·논문)의 원문을 [출처 추가]로 근거 역할로 붙인 뒤 다시 요청하세요.")
    return "\n".join(lines)[:3900]


def insufficient_message(kept: int, report: list[dict[str, Any]], skipped: list[dict[str, Any]]) -> str:
    lines = [f"원문 인용 대조를 통과한 근거가 {kept}건입니다(최소 {config.DRINKS_DEVELOP_MIN_CLAIMS}건)."]
    if report:
        lines.append("읽은 출처: " + "; ".join(f"{r['title']}({r['claims_kept']}건 통과/{r['claims_dropped']}건 버림)" for r in report))
    else:
        lines.append("읽을 수 있는 출처가 하나도 없었습니다.")
    for s in skipped[:6]:
        lines.append(f"- 건너뜀: {s['title']} — {s['why']}")
    lines.append("해야 할 일: 소재 화면의 [출처 추가]로 공식·전문 출처(제조사·공공기관·논문)의 원문 글을 붙여넣어 근거 역할로 등록한 뒤 다시 요청하세요. "
                 "출처는 서로 다른 곳 2곳 이상이 좋고, 사용 조건(인용 가능 여부)을 함께 적어 주세요.")
    return "\n".join(lines)[:3900]


# ─────────────────────────────────────────────────────────────
# 근거 초안
# ─────────────────────────────────────────────────────────────

def develop_context(rpc: Rpc, lease: dict[str, Any]) -> dict[str, Any]:
    """요청 부가 정보(0076): 수정 지시·대체할 초안·다시 쓸 보관 결과. 0076 전 DB(함수 없음)면 빈 값 — 예전처럼 처음부터 만든다."""
    try:
        return rpc("drinks_develop_context", lease) or {}
    except DbError as exc:
        if exc.code == "lease_lost":
            raise
        log.warning("drinks: 요청 부가 정보를 못 읽었습니다(%s) — 처음부터 만듭니다", exc.code)
        return {}


def pick_core(claims: list[dict[str, Any]], factcheck: dict[str, Any]) -> tuple[list[str], list[dict[str, str]]]:
    """핵심 주장 = AI 사실 확인을 통과한 사실 주장만(0076). 사람에게 '지지 판정'을 넘기지 않고, 통과 못 한 주장은 이유와 함께 뺀다.
    사실 확인이 꺼져 있으면(DRINKS_DEVELOP_FACTCHECK_ENABLED=false) 예전처럼 전부 핵심으로 두고 사람이 확인한다(옛 화면 경로)."""
    if not factcheck.get("enabled", True):
        return [c["claim_id"] for c in claims], []
    why = {x["claim_id"]: x["why"] for x in factcheck.get("not_supported") or []}
    core: list[str] = []
    excluded: list[dict[str, str]] = []
    for c in claims:
        if c["claim_type"] == "opinion":
            excluded.append({"claim_id": c["claim_id"], "why": "의견이라 핵심 주장으로 쓰지 않음", "text": c["text"]})
        elif c.get("support_review") != "supported":
            excluded.append({"claim_id": c["claim_id"], "why": why.get(c["claim_id"], "AI 사실 확인을 통과하지 못함"), "text": c["text"]})
        elif c.get("time_sensitive") and not (c.get("valid_until") and (c.get("scope") or {}).get("region")):
            excluded.append({"claim_id": c["claim_id"], "why": "시효가 있는 주장인데 유효 기간·지역이 없음", "text": c["text"]})
        else:
            core.append(c["claim_id"])
    return core, excluded


def interleave_claims(per_source: list[list[dict[str, Any]]], cap: int) -> list[dict[str, Any]]:
    """출처마다 한 개씩 돌아가며 담는다 — 앞 출처가 상한을 다 먹어 뒤 출처의 핵심 문장이 잘리지 않게(2026-11-10 버번: 셰리 맛 문장이 잘림)."""
    out: list[dict[str, Any]] = []
    for i in range(max((len(x) for x in per_source), default=0)):
        out += [x[i] for x in per_source if i < len(x)]
    return out[:cap]


def fill_claims(per_source: list[list[dict[str, Any]]], auto: set[str], cap: int) -> list[dict[str, Any]]:
    """운영자가 붙인 출처끼리 먼저 번갈아 채우고, 공식 목록에서 자동으로 온 출처(auto)는 남은 자리만 채운다."""
    is_auto = [bool(k) and same_doc_key(k[0]["src"].url) in auto for k in per_source]
    first = interleave_claims([k for k, a in zip(per_source, is_auto) if not a], cap)
    return first + interleave_claims([k for k, a in zip(per_source, is_auto) if a], cap - len(first))


def run_evidence(job: dict[str, Any], rpc: Rpc, lease: dict[str, Any], ledger: Ledger, deps: Deps, beat: Callable[[str], None]) -> dict[str, Any]:
    topic = job["topic"]
    question = topic["question"]
    ctx = develop_context(rpc, lease)
    reuse = ctx.get("reusable") if isinstance(ctx.get("reusable"), dict) else None
    if reuse and isinstance((reuse.get("evidence_pack") or {}).get("claims"), list) and reuse["evidence_pack"]["claims"]:
        # 저장만 실패했던 결과를 그대로 다시 쓴다 — 출처·사용 조건이 그대로임을 DB 가 확인했다. 모델을 다시 부르지 않는다.
        beat("reuse")
        claims = reuse["evidence_pack"]["claims"]
        factcheck = reuse.get("factcheck") or {}
        flags = reuse.get("jev_claim_flags") or []
        qa_old = factcheck.get("question_answer") or {}
        if not factcheck.get("status") or factcheck.get("question", question) != question or qa_old.get("answered") is False:
            # 질문이 바뀐 보관 결과(해결안 적용, 0084)는 새 질문으로 다시 판정한다 — 옛 질문에 대한 판정을 재활용하지 않는다.
            for c in claims:
                if c.get("limitations") == config.DRINKS_DEVELOP_FACTCHECK_NOTE:
                    c.pop("limitations", None)
                c["support_review"] = "not_reviewed"
            # 사실 확인만 실패했던 결과: 추출은 다시 하지 않고 사실 확인만 다시 한다(안 하면 같은 실패가 되풀이된다).
            beat("factcheck")
            factcheck = run_factcheck(topic, [], claims, {}, ledger, deps, flags)
            apply_factcheck(claims, factcheck)
        return save_evidence(job, rpc, lease, beat, claims, factcheck, reuse.get("report") or [],
                             reuse.get("skipped") or [], flags, ledger, deps, reused_from=reuse.get("from_request_id"))
    beat("sources")
    context: list[dict[str, Any]] = []
    excluded: set[str] = set()
    sources, skipped = gather_sources(job, rpc, lease, deps, context, ledger, excluded)
    per_source: list[list[dict[str, Any]]] = []   # 출처별 {text, original_quote, claim_type, src: Source}
    report: list[dict[str, Any]] = []

    def extract(srcs: list[Source]) -> list[list[dict[str, Any]]]:
        out: list[list[dict[str, Any]]] = []
        for src in srcs:
            if not src.text or len(src.text) < config.DRINKS_MIN_BODY_CHARS:
                skipped.append({"title": src.title, "why": "본문이 너무 짧음"})
                continue
            beat(f"extract:{src.title[:60]}")
            text = src.text[: config.DRINKS_DEVELOP_SOURCE_MAX_CHARS]
            est = estimate_usd(config.DRINKS_DEVELOP_EXTRACT_MODEL, len(EXTRACT_SYSTEM) + len(question) + len(text), config.DRINKS_DEVELOP_EXTRACT_MAX_TOKENS)
            raw = ledger.run(config.DRINKS_DEVELOP_EXTRACT_MODEL, est, lambda t=text: deps.extract_claims(question, t), f"근거 추출: {src.title[:80]}")
            # 모델에 보낸 글(앞부분)에 대해서만 대조한다 — 잘린 뒤쪽을 인용했다면 그것은 모델이 본 적 없는 글이다.
            kept, dropped = verify_claims(raw, text)
            report.append({"title": src.title, "origin": src.origin, "url": src.url, "chars": len(text), "claims_raw": len(raw or []),
                           "claims_kept": len(kept), "claims_dropped": sum(dropped.values()), "dropped_by": dropped})
            for k in kept:
                k["src"] = src
            out.append(kept)
        return out

    ids: dict[int, str] = {}

    def build(kept_all: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
        """통과한 주장이 있는 출처만 소재에 붙이고(읽었지만 쓸모없던 출처로 소재를 어지럽히지 않는다) AI 사실 확인까지."""
        beat("link")
        for k in kept_all:
            s: Source = k["src"]
            if id(s) in ids:
                continue
            if s.snapshot_id and s.role != "evidence":
                rpc("drinks_develop_link_snapshot", {**lease, "snapshot_id": s.snapshot_id, "relation_note": "자동 개발: 근거 추출에 사용"})
                ids[id(s)] = s.snapshot_id
            elif s.snapshot_id:
                ids[id(s)] = s.snapshot_id
            else:
                added = rpc("drinks_develop_add_source", {**lease, "source": s.new_source})
                ids[id(s)] = added["snapshot_id"]
        claims: list[dict[str, Any]] = []
        for i, k in enumerate(kept_all, 1):
            s = k["src"]
            c = {"claim_id": f"c{i}", "text": k["text"], "claim_type": k["claim_type"], "support_review": "not_reviewed",
                 "source_refs": [{"snapshot_id": ids[id(s)], "original_quote": k["original_quote"]}]}
            if k["claim_type"] == "opinion":
                c["attribution"] = s.publisher or s.title
            claims.append(c)
        flags = _claim_flags(claims, deps)
        sources_of = {c["claim_id"]: {"title": k["src"].title, "url": k["src"].url, "publisher": k["src"].publisher} for c, k in zip(claims, kept_all)}
        beat("factcheck")
        factcheck = run_factcheck(topic, context, claims, sources_of, ledger, deps, flags)
        apply_factcheck(claims, factcheck)
        return claims, factcheck, flags

    def short(claims: list[dict[str, Any]], factcheck: dict[str, Any]) -> bool:
        """막힐 상황인가 — 질문에 답하지 못하거나, 확인된 핵심 주장이 모자람(save_evidence 와 같은 기준)."""
        qa = factcheck.get("question_answer") or {}
        if factcheck.get("status") == "ok" and qa.get("answered") is False:
            return True
        return len(pick_core(claims, factcheck)[0]) < config.DRINKS_DEVELOP_MIN_CORE_CLAIMS

    def dig() -> bool:
        """한 번 더 깊이 찾는다(2026-11-18 운영자: "내가 원하는 주제가 선택되면 그 주제로 어떻게든 내용을 만들어 달라").
        질문은 바꾸지 않는다 — 다른 낱말·영어 자료로 다시 검색하고, 이미 읽은 문서는 건너뛴다. 새 자료는 앞에 둔다."""
        nonlocal per_source
        if not config.DRINKS_DEVELOP_WEB_DEEP_ENABLED or deps.web_search is None:
            return False
        beat("dig")
        read = ({same_doc_key(x.get("url")) for x in report} | {same_doc_key(s.url) for s in sources} | excluded) - {""}
        deep: list[Source] = []
        for q in deep_queries(topic):
            left = config.DRINKS_DEVELOP_WEB_DEEP_MAX_SOURCES - len(deep)
            if left <= 0:
                break
            got, notes = find_web({**topic, "question": q}, deps, ledger, skip=read, limit=left)
            skipped.extend({"title": "(더 찾기)", "why": n} for n in notes)
            deep += got
        if not deep:
            skipped.append({"title": "(더 찾기)", "why": "새로 읽을 문서를 찾지 못함"})
            return False
        per_source = extract(deep[: config.DRINKS_DEVELOP_WEB_DEEP_MAX_SOURCES]) + per_source
        return True

    per_source = extract(sources)
    # 운영자가 붙인 출처끼리 먼저 번갈아 채우고, 공식 목록에서 자동으로 온 출처는 남은 자리만 채운다
    kept_all = fill_claims(per_source, auto_official_keys(), config.DRINKS_DEVELOP_MAX_CLAIMS)
    dug = False
    if len(kept_all) < config.DRINKS_DEVELOP_MIN_CLAIMS:
        dug = dig()
        kept_all = fill_claims(per_source, auto_official_keys(), config.DRINKS_DEVELOP_MAX_CLAIMS)
    if len(kept_all) < config.DRINKS_DEVELOP_MIN_CLAIMS:
        raise DevelopError("evidence_insufficient", insufficient_message(len(kept_all), report, skipped), "blocked",
                           {"sources": report, "skipped": skipped, "claims_kept": len(kept_all), "dug": dug})
    claims, factcheck, flags = build(kept_all)
    # 사실 확인을 못 했으면(모델 실패) '자료 부족'이 아니다 — 더 찾지 않고 save_evidence 가 보관·복구 가능한 실패로 닫는다.
    if not dug and factcheck.get("status") in ("ok", "no_claims") and short(claims, factcheck):
        first = (claims, factcheck, flags)
        try:
            if dig():
                dug = True
                claims, factcheck, flags = build(fill_claims(per_source, auto_official_keys(), config.DRINKS_DEVELOP_MAX_CLAIMS))
                if factcheck.get("status") not in ("ok", "no_claims"):
                    # 더 찾은 뒤 사실 확인이 실패했다 — 앞서 끝난 판정을 버리지 않는다(코덱스 재검사)
                    skipped.append({"title": "(더 찾기)", "why": f"더 찾은 자료의 사실 확인을 마치지 못함({factcheck.get('status')}) — 앞서 모은 근거로 판정"})
                    claims, factcheck, flags = first
        except DevelopError as exc:
            if exc.code == "canceled":
                raise
            # 한도·결재 문제로 더 찾기를 못 마쳤다 — 앞서 만든 주장·판정을 그대로 쓴다(잃지 않는다, 코덱스 리뷰).
            skipped.append({"title": "(더 찾기)", "why": f"더 찾기를 마치지 못함({exc.code}) — 앞서 모은 근거로 판정"})
            claims, factcheck, flags = first
    if dug:
        factcheck["dug"] = True   # 기록: 막히기 전에 한 번 더 찾았다
    return save_evidence(job, rpc, lease, beat, claims, factcheck, report, skipped, flags, ledger, deps)


def deep_queries(topic: dict[str, Any]) -> list[str]:
    """더 찾기에 쓰는 검색 문장(질문은 그대로, 검색 낱말만 바꾼다). 모델 호출 없이 만든다."""
    q = str(topic.get("question") or topic.get("title") or "").strip()
    return [f"{q} 이유를 설명하는 기사나 전문가 글", f"{q} (영어 자료로 찾아 줘: in English, explained, why)"]


def save_evidence(job: dict[str, Any], rpc: Rpc, lease: dict[str, Any], beat: Callable[[str], None], claims: list[dict[str, Any]],
                  factcheck: dict[str, Any], report: list[dict[str, Any]], skipped: list[dict[str, Any]], flags: list[dict[str, Any]],
                  ledger: Ledger, deps: Deps, *, reused_from: Optional[str] = None) -> dict[str, Any]:
    """핵심 주장을 고르고 저장한다. 저장이 거부돼도(0076) 만든 결과를 요청 기록에 보관한다 — 다음 요청이 모델을 다시 부르지 않고 쓴다."""
    question = job["topic"]["question"]
    factcheck["question"] = question   # 어느 질문으로 판정했나 — 질문이 바뀐 재사용은 다시 판정한다(0084)
    unsaved = {"evidence_pack": {"claims": claims}, "factcheck": factcheck, "report": report, "skipped": skipped, "jev_claim_flags": flags}
    core, excluded = pick_core(claims, factcheck)
    if factcheck.get("enabled", True) and factcheck.get("status") not in ("ok", "no_claims"):
        # 사실 확인을 못 했다(모델 응답 실패·한도) — '자료 부족'이 아니다. 결과를 보관하고 복구 가능한 실패로 닫는다.
        raise DevelopError("factcheck_unavailable", f"AI 사실 확인을 마치지 못했습니다({factcheck.get('status')}: {factcheck.get('note') or ''})",
                           "failed", {"unsaved_evidence": {**unsaved, "factcheck": {}}, "excluded": excluded})
    qa = factcheck.get("question_answer") or {}
    if factcheck.get("status") == "ok" and qa.get("answered") is False:
        # 2026-11-10 버번: 근거가 제목 질문의 핵심에 답하지 못하는데 주장 수만 채워 통과했다 → 대본이 엉뚱한 이야기가 됐다.
        beat("rescue")
        rescue = propose_reframe(job["topic"], claims, ledger, deps)
        res = {"unsaved_evidence": unsaved, "excluded": excluded, "sources": report, "skipped": skipped, "question_answer": qa}
        if rescue:
            res["rescue"] = rescue
        raise DevelopError("evidence_off_topic", off_topic_message(job["topic"], qa, report, skipped, rescue), "blocked", res)
    if len(core) < config.DRINKS_DEVELOP_MIN_CORE_CLAIMS:
        raise DevelopError("evidence_insufficient",
                           f"출처에서 확인된 주장이 {len(core)}건입니다(최소 {config.DRINKS_DEVELOP_MIN_CORE_CLAIMS}건) — 이 질문에 답할 자료가 충분하지 않습니다.",
                           "blocked", {"unsaved_evidence": unsaved, "excluded": excluded, "sources": report, "skipped": skipped, "claims_kept": len(core)})
    fmt = chain_format(job)
    brief = {"audience_question": question, "selected_claim_ids": core, "proposed_formats": [fmt],
             "required_claims": {fmt: core[: config.DRINKS_DEVELOP_REQUIRED_CLAIMS]}}
    unsaved["brief"] = brief
    beat("save")
    try:
        saved = rpc("drinks_develop_save_evidence", {**lease, "evidence_pack": {"claims": claims}, "brief": brief})
    except DbError as exc:
        if exc.code == "lease_lost":
            raise
        # ★ 2026-11-06 사케 소재 실측: 저장이 draft_exists 로 거절되자 추출 결과가 어디에도 남지 않고 비용만 남았다($0.006).
        raise DevelopError(exc.code, f"근거는 만들었지만 저장이 거부됐습니다: {exc.message}", "failed",
                           {"unsaved_evidence": unsaved, "excluded": excluded}) from exc
    qc = saved.get("quote_check") or {}
    return {"review_id": saved.get("review_id"), "claims_kept": len(claims), "core_claim_ids": core, "excluded": excluded,
            "sources": report, "skipped": skipped, "quote_check": qc, "jev_claim_flags": flags, "factcheck": factcheck,
            "continued_blank_draft": bool(saved.get("continued_blank_draft")), "reused_from": reused_from,
            "dropped_total": sum(sum((r.get("dropped_by") or {}).values()) for r in report),
            "needs_operator": (["DB 인용 대조가 일치하지 않은 인용이 있음 — 화면에서 확인"] if qc.get("unmatched") else [])}


# ─────────────────────────────────────────────────────────────
# 근거 막힘 해결안(2026-11-13, 운영자 지시) — docs/deviation-drinks-evidence-rescue.md
#   evidence_off_topic(근거는 맞는데 질문에 답하지 못함)일 때, 지금 근거로 답할 수 있는 질문을 모델이 제안하고
#   **같은 AI 사실 확인**으로 그 질문을 미리 판정한다. 통과한 것만 해결안으로 남긴다. 적용은 운영자 [해결안 적용] 한 번(0084).
#   ★ 소재 질문을 바꾸는 것이라 자동 적용하지 않는다. 실패·예산 부족이면 해결안 없이 원래대로 막힌다.
# ─────────────────────────────────────────────────────────────

REFRAME_SYSTEM = (
    "너는 술(위스키·사케·전통주) 숏폼 기획자다. 입력: 원래 소재 질문, 그리고 원문 인용이 확인된 근거 주장 목록.\n"
    "원래 질문에는 이 근거로 답할 수 없었다. 같은 독자가 궁금해할 만하고, **이 근거 주장들의 원문 인용만으로 완전히 답할 수 있는** "
    "질문 하나를 제안한다. 원래 질문의 주제·대상(술 종류)은 지키고, 범위만 근거가 말하는 곳으로 좁힌다. 근거에 없는 내용을 전제하지 않는다.\n"
    "question: 독자에게 묻는 한국어 질문 한 문장(60자 이내). title: 영상 제목(질문과 같아도 된다, 40자 이내). "
    "why_ko: 원래 질문 대신 이것을 다루는 이유 한 문장.\n"
    '답은 JSON 만: {"question": "…", "title": "…", "why_ko": "…"}'
)


def reframe_user_prompt(topic: dict[str, Any], claims: list[dict[str, Any]]) -> str:
    rows = [{"text": c["text"], "quotes": [r["original_quote"] for r in c.get("source_refs") or []]}
            for c in claims if c["claim_type"] != "opinion"]
    return f"원래 소재 질문: {topic.get('question') or topic.get('title') or ''}\n근거 주장:\n" + json.dumps(rows, ensure_ascii=False)


def llm_reframe(topic: dict[str, Any], claims: list[dict[str, Any]]) -> dict[str, Any]:
    from . import llm

    llm.set_text_purpose("drinks_develop_rescue")
    return llm.call_json(model=config.DRINKS_DEVELOP_FACTCHECK_MODEL, system=REFRAME_SYSTEM,
                         user=reframe_user_prompt(topic, claims), max_tokens=config.DRINKS_DEVELOP_RESCUE_MAX_TOKENS)


def propose_reframe(topic: dict[str, Any], claims: list[dict[str, Any]], ledger: Ledger, deps: Deps) -> Optional[dict[str, Any]]:
    """해결안(질문 좁히기) 하나 또는 None. 모델 제안 → 같은 사실 확인으로 새 질문 판정 → (켜졌으면) Jev 로 답 문장 재확인."""
    if not config.DRINKS_DEVELOP_RESCUE_ENABLED:
        return None
    model = config.DRINKS_DEVELOP_FACTCHECK_MODEL
    try:
        est = estimate_usd(model, len(REFRAME_SYSTEM) + len(reframe_user_prompt(topic, claims)), config.DRINKS_DEVELOP_RESCUE_MAX_TOKENS)
        out = ledger.run(model, est, lambda: deps.reframe(topic, claims), "근거 막힘 해결안: 질문 좁히기")
    except DevelopError as exc:
        if exc.code == "canceled":
            raise
        return None
    except DbError:
        raise
    except Exception:  # noqa: BLE001 — 해결안은 덤이다. 못 만들면 원래대로 막힌다
        return None
    if not isinstance(out, dict):
        return None
    q = str(out.get("question") or "").strip()[:200]
    if not q or q == str(topic.get("question") or "").strip():
        return None
    title = str(out.get("title") or "").strip()[:120] or q
    trial = json.loads(json.dumps(claims))
    for c in trial:
        c["support_review"] = "not_reviewed"
        c.pop("limitations", None)
    fc = run_factcheck({**topic, "title": title, "question": q}, [], trial, {}, ledger, deps, [])
    apply_factcheck(trial, fc)
    qa = fc.get("question_answer") or {}
    core, _ = pick_core(trial, fc)
    if fc.get("status") != "ok" or qa.get("answered") is not True or len(core) < config.DRINKS_DEVELOP_MIN_CORE_CLAIMS:
        return None
    answer = str(qa.get("answer_ko") or "")
    by_id = {c["claim_id"]: c for c in trial}
    quotes = " ".join(r["original_quote"] for cid in qa.get("claim_ids") or [] if cid in by_id for r in by_id[cid]["source_refs"])
    jev = deps.jev_check(answer, quotes) if answer and quotes else None
    if jev is not None and jev >= config.DRINKS_DEVELOP_JEV_UNSUPPORTED_MIN:
        return None   # Jev 가 '답이 인용을 벗어난다'고 본 해결안은 내놓지 않는다
    return {"kind": "reframe", "question": q, "title": title, "why_ko": str(out.get("why_ko") or "")[:300],
            "answer_ko": answer[:400], "core_claims": len(core), "jev_unsupported_p": None if jev is None else round(jev, 3)}


# ─────────────────────────────────────────────────────────────
# AI 사실 확인(2026-11-06) — docs/deviation-drinks-auto-factcheck.md
#   모델은 판정을 낸다. 코드는 그 판정을 믿지 않고 다시 잰다(없는 근거 번호·근거 없는 판정·인용에 없는 숫자 → 불확실).
#   통과한 판정이 댄 주장만 support_review='supported'. 실패(모양 오류·예산·네트워크)는 작업을 멈추지 않고 전부 '불확실'로 남긴다.
#   ★ 이 단계도 승인·제출 함수를 부르지 않는다. 최종 관문은 사람의 [승인] 한 번이다.
# ─────────────────────────────────────────────────────────────

VERDICTS = ("TRUE", "FALSE", "UNCERTAIN")
_CLAIM_ID_TOKEN = re.compile(r"(?<![A-Za-z0-9])c\d+(?![A-Za-z0-9])", re.I)

FACTCHECK_SYSTEM = (
    "너는 술(위스키·사케·전통주) 숏폼의 팩트체커다. 입력: ① 소재 질문(사람들이 궁금해하거나 믿는 것) ② 그 질문이 나온 곳의 글 일부(있으면) "
    "③ 원문 인용이 확인된 근거 주장 목록(claim_id·주장 문장·원문 인용).\n"
    "할 일:\n"
    "1. 소재 질문과 나온 곳의 글이 담고 있는 **확인할 주장**(사람들의 믿음·전제)을 한국어 한 문장씩 적는다(최대 {n}개).\n"
    "2. 주장마다 근거 주장들의 **원문 인용만** 보고 판정한다: TRUE(인용이 맞다고 말함) · FALSE(인용이 틀렸다고·다르다고 말함) · "
    "UNCERTAIN(인용만으로는 판단 불가). 일반 상식·추측으로 판정하지 않는다 — 인용에 없으면 UNCERTAIN 이다.\n"
    "3. TRUE·FALSE 에는 판정의 근거가 된 claim_ids 를 단다(목록에 있는 번호만). reason_ko 는 한두 문장 쉬운 말로, 숫자는 인용에 있는 숫자만 쓴다.\n"
    "4. claim_checks: 근거 주장마다 '주장 문장이 원문 인용이 말하는 범위 안인가'(faithful true/false)와 짧은 이유. "
    "인용보다 더 나가면(일반화·숫자·권고 추가) false.\n"
    "5. question_answer: 근거 주장의 원문 인용만으로 **소재 질문 그 자체**(제목이 묻는 핵심)에 답할 수 있는가. "
    "질문이 둘 이상을 비교하면(예: A 와 B 의 차이) 양쪽 모두를 인용으로 설명할 수 있어야 answered true 다. "
    "주변 사실(정의·규정·역사)만 있고 질문의 핵심에 답하지 못하면 false, 그때 missing_ko 에 무엇이 빠졌는지 한 문장. "
    "answered true 면 answer_ko 에 인용만으로 쓴 답 한 문장과 그 claim_ids.\n"
    "답은 JSON 만: {{\"assertions\": [{{\"assertion_ko\": \"…\", \"verdict\": \"TRUE\", \"claim_ids\": [\"c1\"], \"reason_ko\": \"…\"}}], "
    "\"claim_checks\": [{{\"claim_id\": \"c1\", \"faithful\": true, \"reason_ko\": \"…\"}}], "
    "\"question_answer\": {{\"answered\": true, \"answer_ko\": \"…\", \"claim_ids\": [\"c1\"], \"missing_ko\": \"\"}}}}"
)


def factcheck_system() -> str:
    return FACTCHECK_SYSTEM.format(n=config.DRINKS_DEVELOP_FACTCHECK_MAX_ASSERTIONS)


def factcheck_user_prompt(topic: dict[str, Any], context: list[dict[str, Any]], claims: list[dict[str, Any]]) -> str:
    rows = [{"claim_id": c["claim_id"], "text": c["text"], "claim_type": c["claim_type"],
             "quotes": [r["original_quote"] for r in c.get("source_refs") or []]} for c in claims]
    parts = [f"소재 제목: {topic.get('title') or ''}", f"소재 질문: {topic.get('question') or ''}"]
    if context:
        parts.append("질문이 나온 곳(사실 근거 아님 — 무엇을 믿는지 읽는 데만 쓴다):\n" + "\n".join(f"- {x['title']}: {x['text']}" for x in context))
    parts.append("근거 주장(원문 인용 확인됨):\n" + json.dumps(rows, ensure_ascii=False))
    return "\n\n".join(parts)


def llm_factcheck(topic: dict[str, Any], context: list[dict[str, Any]], claims: list[dict[str, Any]]) -> dict[str, Any]:
    from . import llm

    llm.set_text_purpose("drinks_develop_factcheck")
    return llm.call_json(model=config.DRINKS_DEVELOP_FACTCHECK_MODEL, system=factcheck_system(),
                         user=factcheck_user_prompt(topic, context, claims), max_tokens=config.DRINKS_DEVELOP_FACTCHECK_MAX_TOKENS)


def _norm_nums(s: str) -> set[str]:
    """숫자 집합(전각 숫자 정리). claim_id(c3) 의 숫자는 숫자로 치지 않는다."""
    return script_check._nums(_CLAIM_ID_TOKEN.sub(" ", unicodedata.normalize("NFKC", s or "")))


def judge_verdicts(out: Any, claims: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """모델 응답 → 코드가 다시 잰 판정. 응답 모양이 틀리면 None(다시 묻거나 전부 불확실).

    규칙(모델을 믿지 않는다):
      · 판정 값이 TRUE·FALSE·UNCERTAIN 이 아니면 UNCERTAIN.
      · 댄 claim_id 중 하나라도 근거 목록에 없으면(지어낸 번호) UNCERTAIN.
      · TRUE·FALSE 인데 claim_ids 가 없으면 UNCERTAIN.
      · 이유(reason_ko)의 숫자가 댄 근거의 원문 인용에 없으면 UNCERTAIN.
    model_verdict 에 모델이 낸 값을, code_note 에 코드가 바꾼 이유를 남긴다."""
    if not isinstance(out, dict) or not isinstance(out.get("assertions"), list):
        return None
    by_id = {c["claim_id"]: c for c in claims}
    assertions: list[dict[str, Any]] = []
    for a in out["assertions"][: config.DRINKS_DEVELOP_FACTCHECK_MAX_ASSERTIONS]:
        if not isinstance(a, dict):
            continue
        text = str(a.get("assertion_ko") or "").strip()[:300]
        if not text:
            continue
        model_v = str(a.get("verdict") or "").strip().upper()
        raw_ids = a.get("claim_ids") if isinstance(a.get("claim_ids"), list) else []
        ids = list(dict.fromkeys(str(x).strip() for x in raw_ids if str(x).strip()))
        reason = str(a.get("reason_ko") or "").strip()[:500]
        v, note = model_v, None
        unknown = [x for x in ids if x not in by_id]
        if model_v not in VERDICTS:
            v, note = "UNCERTAIN", f"판정 값을 알 수 없음({model_v or '없음'})"
        elif unknown:
            v, note = "UNCERTAIN", f"근거 목록에 없는 번호를 댔음({', '.join(unknown)})"
        elif v in ("TRUE", "FALSE") and not ids:
            v, note = "UNCERTAIN", "근거 번호 없이 판정함"
        elif v in ("TRUE", "FALSE"):
            quotes = " ".join(r["original_quote"] for x in ids for r in by_id[x].get("source_refs") or [])
            extra = _norm_nums(reason) - _norm_nums(quotes)
            if extra:
                v, note = "UNCERTAIN", f"이유에 인용에 없는 숫자({', '.join(sorted(extra))})"
        assertions.append({"assertion_ko": text, "verdict": v, "model_verdict": model_v or None,
                           "claim_ids": [x for x in ids if x in by_id], "reason_ko": reason, "code_note": note})
    checks: dict[str, dict[str, Any]] = {}
    for ck in out.get("claim_checks") or []:
        if isinstance(ck, dict) and str(ck.get("claim_id") or "") in by_id:
            checks[str(ck["claim_id"])] = {"faithful": ck.get("faithful") is True, "reason_ko": str(ck.get("reason_ko") or "").strip()[:300]}
    return {"assertions": assertions, "claim_checks": checks, "question_answer": judge_question_answer(out.get("question_answer"), by_id)}


def judge_question_answer(qa: Any, by_id: dict[str, Any]) -> dict[str, Any]:
    """근거가 소재 질문에 답하는가(2026-11-10 버번 사태: 제목은 '버번 vs 셰리 캐스크 맛'인데 근거는 미국 위스키 종류 규정뿐이었다).
    모델을 믿지 않는다: answered 가 true 여도 근거 번호가 없거나 목록에 없으면 false 로 본다. 응답에 없으면 answered=None(판정 못 함 — 막지 않는다)."""
    if not isinstance(qa, dict) or not isinstance(qa.get("answered"), bool):
        return {"answered": None, "answer_ko": "", "claim_ids": [], "missing_ko": "", "code_note": "응답에 판정이 없음"}
    raw = qa.get("claim_ids") if isinstance(qa.get("claim_ids"), list) else []
    ids = [x for x in dict.fromkeys(str(i).strip() for i in raw) if x in by_id]
    answered, note = qa["answered"], None
    if answered and not ids:
        answered, note = False, "답했다고 했지만 근거 번호가 없음"
    return {"answered": answered, "answer_ko": str(qa.get("answer_ko") or "").strip()[:300], "claim_ids": ids,
            "missing_ko": str(qa.get("missing_ko") or "").strip()[:300], "code_note": note}


def _not_supported_why(cid: str, status: str, cited: set[str], ck: Optional[dict[str, Any]], flagged: set[str]) -> Optional[str]:
    if status != "ok":
        return "AI 사실 확인을 하지 못함"
    if cid not in cited:
        return "맞음·틀림 판정의 근거로 쓰이지 않음"
    if not ck:
        return "주장 문장 대조 결과가 없음"
    if not ck["faithful"]:
        return "주장 문장이 인용보다 더 나간다고 봄" + (f" — {ck['reason_ko']}" if ck["reason_ko"] else "")
    if cid in flagged:
        return "Jev 근거 판정이 걸었음"
    return None


def _factcheck_result(status: str, claims: list[dict[str, Any]], judged: Optional[dict[str, Any]], sources_of: dict[str, Any],
                      flags: list[dict[str, Any]], note: Optional[str] = None) -> dict[str, Any]:
    """판정 + 주장별 결론. auto_supported = TRUE·FALSE 판정이 댔고, 주장 문장이 인용 범위 안이고(faithful), Jev 가 안 건 주장."""
    judged = judged or {"assertions": [], "claim_checks": {}}
    assertions = judged["assertions"]
    for a in assertions:
        a["sources"] = [dict(sources_of[x], claim_id=x) for x in a["claim_ids"] if x in sources_of]
    flagged = {f["claim_id"] for f in flags}
    cited = {x for a in assertions if a["verdict"] in ("TRUE", "FALSE") for x in a["claim_ids"]}
    supported: list[str] = []
    not_supported: list[dict[str, str]] = []
    for c in claims:
        if c["claim_type"] == "opinion":
            continue
        why = _not_supported_why(c["claim_id"], status, cited, judged["claim_checks"].get(c["claim_id"]), flagged)
        if why:
            not_supported.append({"claim_id": c["claim_id"], "why": why, "text": c["text"]})
        else:
            supported.append(c["claim_id"])
    counts = {v: sum(1 for a in assertions if a["verdict"] == v) for v in VERDICTS}
    return {"enabled": True, "status": status, "model": config.DRINKS_DEVELOP_FACTCHECK_MODEL, "note": note,
            "assertions": assertions, "counts": counts, "auto_supported": supported, "not_supported": not_supported,
            "claim_checks": judged["claim_checks"], "question_answer": judged.get("question_answer")}


def run_factcheck(topic: dict[str, Any], context: list[dict[str, Any]], claims: list[dict[str, Any]], sources_of: dict[str, Any],
                  ledger: Ledger, deps: Deps, flags: list[dict[str, Any]]) -> dict[str, Any]:
    """판정 1회(모양이 틀리면 한 번 더). 결재·상한·실패는 작업을 멈추지 않는다 — 전부 '불확실'로 남기고 운영자가 직접 확인한다.
    취소(canceled)만은 그대로 올린다(운영자가 멈추라고 했다). 돈은 Ledger(가잡기 → 확정)로만 — 주간 한도·요청 1건 상한 안에서 센다."""
    if not config.DRINKS_DEVELOP_FACTCHECK_ENABLED:
        return {"enabled": False, "status": "disabled", "assertions": [], "counts": {v: 0 for v in VERDICTS},
                "auto_supported": [], "not_supported": [], "claim_checks": {}}
    if not any(c["claim_type"] != "opinion" for c in claims):
        return _factcheck_result("no_claims", claims, None, sources_of, flags)
    model = config.DRINKS_DEVELOP_FACTCHECK_MODEL
    est = estimate_usd(model, len(factcheck_system()) + len(factcheck_user_prompt(topic, context, claims)),
                       config.DRINKS_DEVELOP_FACTCHECK_MAX_TOKENS)
    last = "응답 모양이 틀림"
    for attempt in range(1, config.DRINKS_DEVELOP_FACTCHECK_ATTEMPTS + 1):
        try:
            out = ledger.run(model, est, lambda: deps.factcheck(topic, context, claims), f"AI 사실 확인({attempt}회째)")
        except DevelopError as exc:
            if exc.code == "canceled":
                raise
            return _factcheck_result("skipped", claims, None, sources_of, flags, f"{exc.code}: {exc.message}")
        except DbError:
            raise   # 임대를 잃었으면(lease_lost) 결과를 쓰지 않는다 — 위(process_job)가 처리한다
        except Exception as exc:  # noqa: BLE001 — 파싱 실패·네트워크 오류는 한 번 더 묻고, 그래도 안 되면 전부 불확실
            last = f"{type(exc).__name__}: {str(exc)[:200]}"
            continue
        judged = judge_verdicts(out, claims)
        if judged is not None:
            return _factcheck_result("ok", claims, judged, sources_of, flags)
    return _factcheck_result("failed", claims, None, sources_of, flags, last)


def apply_factcheck(claims: list[dict[str, Any]], factcheck: dict[str, Any]) -> None:
    """통과한 주장만 '확인됨'으로. 나머지는 not_reviewed 그대로(운영자가 고른다). ★ 0064 머리말 18행의 반대 — 운영자 승인(2026-11-06)."""
    ok = set(factcheck.get("auto_supported") or [])
    for c in claims:
        if c["claim_id"] in ok:
            c["support_review"] = "supported"
            c["limitations"] = config.DRINKS_DEVELOP_FACTCHECK_NOTE


def chain_format(job: dict[str, Any]) -> str:
    """요청의 형식(job.format_intent — 0072 부터 요청 칸, 없으면 DB 가 대표 형식을 채운다) → 브리프의 형식 칸(0064 머리말의 대응표).
    card 면 carousel, 그 밖(explainer·없음)은 0단계 그대로 영상이다."""
    return "carousel" if job.get("format_intent") == "card" else "video"


def _claim_flags(claims: list[dict[str, Any]], deps: Deps) -> list[dict[str, Any]]:
    out = []
    for c in claims:
        quote = " ".join(r["original_quote"] for r in c["source_refs"])
        p = deps.jev_check(c["text"], quote)
        if p is not None and p >= config.DRINKS_DEVELOP_JEV_UNSUPPORTED_MIN:
            out.append({"claim_id": c["claim_id"], "p": round(p, 3)})
    return out


# ─────────────────────────────────────────────────────────────
# 제작안 초안
# ─────────────────────────────────────────────────────────────

def develop_checks(plan: dict[str, Any], allowed_ids: set[str]) -> list[script_check.Finding]:
    """개발 단계에서 더 요구하는 모양 검사(차단). 쇼츠 길이·훅·결론·허용된 근거만."""
    out: list[script_check.Finding] = []
    scenes = plan.get("scenes") if isinstance(plan, dict) else None
    if not isinstance(scenes, list) or not scenes:
        return [script_check.Finding("no_scenes", None, "장면(scenes)이 없습니다")]
    lo, hi = config.DRINKS_DEVELOP_SCENES
    if not (lo <= len(scenes) <= hi):
        out.append(script_check.Finding("scene_count", None, f"장면이 {len(scenes)}개입니다({lo}~{hi}개여야 합니다)"))
    total = 0.0
    for sc in scenes:
        try:
            total += float(sc.get("timing_sec") or 4)
        except (TypeError, ValueError):
            total += 4
    slo, shi = config.DRINKS_DEVELOP_SECONDS
    if not (slo <= total <= shi):
        out.append(script_check.Finding("duration_out_of_range", None, f"장면 길이 합계가 {total:g}초입니다({slo:g}~{shi:g}초여야 합니다)"))
    if "?" not in str(scenes[0].get("narration") or ""):
        out.append(script_check.Finding("first_scene_not_question", 1, "1번 장면이 질문을 던지지 않습니다(물음표 없음)"))
    for i, sc in enumerate(scenes, 1):
        bad = [c for c in (sc.get("claim_ids") or []) if str(c) not in allowed_ids]
        if bad:
            out.append(script_check.Finding("claim_not_allowed", i, f"승인된 핵심 주장이 아닌 근거: {', '.join(map(str, bad))}"))
    concl = plan.get("viewer_conclusion")
    if not isinstance(concl, dict) or not str(concl.get("text") or "").strip():
        out.append(script_check.Finding("conclusion_missing_dev", None, "'시청자가 내릴 결론' 한 줄이 없습니다"))
    elif any(str(c) not in allowed_ids for c in concl.get("claim_ids") or []):
        out.append(script_check.Finding("claim_not_allowed", None, "결론의 근거가 승인된 핵심 주장이 아닙니다"))
    return out


VISUAL_CLAIM_FIELDS = ("visual_claim_ko", "allowed_simplification", "forbidden_misreading", "depiction_label")


def visual_claim_checks(plan: dict[str, Any], claims: list[dict[str, Any]]) -> list[script_check.Finding]:
    """설명형 시각 주장표 검사(기획 v2 §3-4, 차단). 칸이 있는지·표기가 역할과 맞는지·근거 없는 화면이 사실을 말하지 않는지·숫자가 인용에 있는지만 본다.
    ★ 화면이 실제로 그 주장을 지키는지는 코드가 못 본다 — 사람 검수(§3-8 B)의 몫이다."""
    out: list[script_check.Finding] = []
    by_id = {str(c.get("claim_id")): c for c in claims or []}
    labels = config.DRINKS_EXPLAINER_DEPICTION_LABELS
    for i, sc in enumerate((plan or {}).get("scenes") or [], 1):
        role = sc.get("visual_role") or "reality"
        if role not in labels:
            out.append(script_check.Finding("explainer_still_card", i, f"설명형은 모든 화면이 영상입니다 — 화면 역할 '{role}' 은 쓸 수 없습니다(글자는 overlays 칸으로)"))
            continue
        missing = [k for k in VISUAL_CLAIM_FIELDS if not str(sc.get(k) or "").strip()]
        if missing:
            out.append(script_check.Finding("visual_claim_missing", i, f"시각 주장표 칸이 비었습니다: {', '.join(missing)}"))
            continue
        if not str(sc.get("motion_prompt") or "").strip():
            out.append(script_check.Finding("motion_prompt_missing", i, "설명형은 전부 영상입니다 — 영어 움직임 지시문(motion_prompt)이 없으면 클립을 살 수 없습니다"))
        if str(sc["depiction_label"]).strip() != labels[role]:
            out.append(script_check.Finding("depiction_label_mismatch", i, f"{role} 장면의 화면 표기는 '{labels[role]}' 입니다"))
        claim = str(sc["visual_claim_ko"]).strip()
        cids = [str(x) for x in sc.get("claim_ids") or []]
        if not cids and not claim.startswith(config.DRINKS_EXPLAINER_MOOD_PREFIX):
            out.append(script_check.Finding("visual_claim_no_evidence", i, f"근거 없는 장면의 시각 주장은 '{config.DRINKS_EXPLAINER_MOOD_PREFIX}'로만 쓸 수 있습니다"))
        quotes = " ".join(q for c in cids if c in by_id for q in script_check._quotes(by_id[c]))
        extra = sorted(script_check._nums(claim) - script_check._nums(quotes))
        if extra:
            out.append(script_check.Finding("visual_claim_number_unsupported", i, f"시각 주장에 인용에 없는 숫자: {', '.join(extra)}"))
    return out


CONTINUITY_REF = re.compile(r"^\s*ref:(\d+)\s*$")


def continuity_kind(value: Any, scene_no: int) -> tuple[Optional[str], Optional[int]]:
    """장면의 continuity 칸 → (종류, 이어 그릴 장면 번호). 'ref:N' → ('ref', N) · 'match' → ('ref', n-1) · 'cut' → ('cut', None).
    비었거나 모르는 값이면 (None, None). 1번 장면은 경계가 없다(loop)."""
    s = str(value or "").strip().lower()
    if scene_no <= 1 or not s:
        return None, None
    m = CONTINUITY_REF.match(s)
    if m:
        return "ref", int(m.group(1))
    if s == "match":
        return "ref", scene_no - 1
    if s == "cut":
        return "cut", None
    return None, None


def explainer_boundary_checks(plan: dict[str, Any]) -> list[script_check.Finding]:
    """경계 종류 검사(차단, 개발 단계만). 2번 이후 장면은 continuity 가 있어야 하고, ref 는 앞 장면만 가리킨다.
    ★ 지시서(drinks_explainer_queue.build_directive)는 이 검사를 다시 하지 않는다 — 리허설·옛 제작안은 continuity 가 없어도 'cut' 으로 읽는다."""
    out: list[script_check.Finding] = []
    for i, sc in enumerate((plan or {}).get("scenes") or [], 1):
        if i == 1:
            continue
        kind, ref = continuity_kind(sc.get("continuity"), i)
        if kind is None:
            out.append(script_check.Finding("boundary_missing", i, "경계 종류(continuity)가 없습니다 — 'ref:N' | 'match' | 'cut' 중 하나를 적습니다"))
        elif kind == "ref" and not 1 <= int(ref or 0) < i:
            out.append(script_check.Finding("invalid_continuity", i, f"이어 그릴 {ref}번은 앞 장면이 아닙니다"))
    return out


def visual_claim_table(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """장면별 시각 주장표. ★ DB 검증기(0057 drinks_validate_plan)는 이 칸들을 보존하지 않는다 — source_table 처럼 요청 결과(result)에 남긴다.
    제작안을 사람이 고쳐 새 버전을 저장하면 그 버전에는 이 표가 없다: 이어 쓰는 쪽은 표가 없으면 멈춰야 한다(근거·이유 docs/deviation-drinks-explainer-stage1.md)."""
    return [{"scene": i, "claim_ids": list(sc.get("claim_ids") or []), "continuity": sc.get("continuity") or None, **{k: sc.get(k) for k in VISUAL_CLAIM_FIELDS}}
            for i, sc in enumerate((plan or {}).get("scenes") or [], 1)]


def check_plan(plan: dict[str, Any], review: dict[str, Any], topic: dict[str, Any]) -> script_check.Report:
    claims = review.get("claims") or []
    allowed = {str(c.get("claim_id")) for c in claims}
    brief = dict(review.get("brief") or {})
    brief.setdefault("audience_question", topic.get("question"))
    spec = script_check.plan_spec(plan, claims, sources=review.get("sources"), brief=brief)
    # plan_spec 의 sources 는 check() 가 'source' 칸이 없으면 읽지 않는다(실측) — 출처 표기(논문 연도 등)의 숫자를 허용 범위에 넣으려면 'source' 로 준다.
    spec["source"] = {str(i): " ".join(str(v) for v in (s or {}).values()) for i, s in enumerate(review.get("sources") or [])}
    rep = script_check.check(spec)
    rep.blocks.extend(develop_checks(plan, allowed))
    if config.DRINKS_DEVELOP_EXPLAINER_CONTRACT:
        rep.blocks.extend(visual_claim_checks(plan, claims))
        rep.blocks.extend(explainer_boundary_checks(plan))
    return rep


def jev_flags(plan: dict[str, Any], claims: list[dict[str, Any]], deps: Deps) -> list[dict[str, Any]]:
    by_id = {str(c.get("claim_id")): c for c in claims}
    out = []
    for i, sc in enumerate(plan.get("scenes") or [], 1):
        cids = [str(x) for x in sc.get("claim_ids") or [] if str(x) in by_id]
        if not cids or (sc.get("content_kind") or "fact") != "fact":
            continue
        src = "\n".join(r.get("original_quote") or "" for c in cids for r in by_id[c].get("source_refs") or [] if isinstance(r, dict))
        p = deps.jev_check(str(sc.get("narration") or ""), src)
        if p is not None and p >= config.DRINKS_DEVELOP_JEV_UNSUPPORTED_MIN:
            out.append({"scene": i, "p": round(p, 3)})
    return out


def source_table(plan: dict[str, Any], review: dict[str, Any]) -> list[dict[str, Any]]:
    """장면 → 근거 → 원문 인용 대조표. 운영자가 승인 전에 눈으로 대조한다."""
    by_id = {str(c.get("claim_id")): c for c in review.get("claims") or []}
    meta = {str(s.get("snapshot_id")): s for s in review.get("sources") or []}
    rows = []
    for i, sc in enumerate(plan.get("scenes") or [], 1):
        cl = []
        for cid in [str(x) for x in sc.get("claim_ids") or []]:
            c = by_id.get(cid)
            if not c:
                continue
            quotes = [{"quote": r.get("original_quote"), "source_title": (meta.get(str(r.get("snapshot_id"))) or {}).get("title"),
                       "source_url": (meta.get(str(r.get("snapshot_id"))) or {}).get("url"), "snapshot_id": r.get("snapshot_id")}
                      for r in c.get("source_refs") or [] if isinstance(r, dict)]
            cl.append({"claim_id": cid, "text": c.get("text"), "quotes": quotes})
        rows.append({"scene": i, "narration": sc.get("narration"), "content_kind": sc.get("content_kind") or "fact", "claims": cl})
    return rows


def core_takeaway_draft(job: dict[str, Any], plan: dict[str, Any]) -> dict[str, str]:
    """승인 전 근거로 쓴 대본이면 그 결론 한 줄을 핵심 메시지 초안으로 넘긴다(비어 있을 때만 DB 가 채운다). 운영자가 승인 화면에서 고친다.
    주장별 지지 확인(support_review)은 여기서도 어디서도 채우지 않는다."""
    if not job.get("draft_evidence"):
        return {}
    concl = plan.get("viewer_conclusion")
    text = str(concl.get("text") or "").strip() if isinstance(concl, dict) else ""
    return {"core_takeaway_draft": text} if text else {}


def clean_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """저장용: DB 가 보존하는 칸만(viewer_conclusion 은 notes 한 줄로 옮긴다 — 0050·0054·0057 검증기는 scenes·notes 만 남긴다)."""
    concl = plan.get("viewer_conclusion") if isinstance(plan.get("viewer_conclusion"), dict) else {}
    ids = "·".join(str(c) for c in concl.get("claim_ids") or [])
    notes = f"시청자 결론({ids}): {concl.get('text')}" if concl.get("text") else None
    return {"scenes": plan.get("scenes") or [], "notes": notes}


def assert_review_usable(job: dict[str, Any]) -> None:
    """대본에 쓸 수 있는 근거인가. 승인 전 근거는 요청에 표시(draft_evidence)가 있을 때만 받는다 — DB 도 같은 규칙으로 막는다(0064).
    0060 의 작업 묶음에는 status 칸이 없는데 그쪽은 승인된 근거만 내주므로, 칸이 없으면 approved 로 읽는다."""
    status = (job.get("review") or {}).get("status", "approved")
    if status != "approved" and not job.get("draft_evidence"):
        raise DevelopError("review_not_approved", "승인되지 않은 근거 버전입니다 — 이 요청은 승인 전 근거를 쓸 수 없습니다")


def run_plan(job: dict[str, Any], rpc: Rpc, lease: dict[str, Any], ledger: Ledger, deps: Deps, beat: Callable[[str], None]) -> dict[str, Any]:
    assert_review_usable(job)
    topic, review = job["topic"], job["review"]
    claims = review.get("claims") or []
    if not claims:
        raise DevelopError("no_core_claims", "승인된 근거 버전에 핵심 주장이 없습니다")
    brief = review.get("brief") or {}
    ctx = develop_context(rpc, lease)
    if ctx.get("instruction"):
        brief = {**brief, "_rewrite": {"instruction": ctx["instruction"], "current_scenes": (ctx.get("current_plan") or {}).get("scenes")}}
    question = topic["question"]
    feedback: Optional[list[str]] = None
    plan: dict[str, Any] = {}
    rep = script_check.Report()
    flags: list[dict[str, Any]] = []
    rewrites = 0
    for attempt in range(config.DRINKS_DEVELOP_MAX_REWRITES + 1):
        beat(f"write:{attempt}")
        in_chars = len(plan_system()) + len(plan_user_prompt(question, claims, brief, feedback))
        est = estimate_usd(config.DRINKS_DEVELOP_PLAN_MODEL, in_chars, config.DRINKS_DEVELOP_PLAN_MAX_TOKENS)
        plan = ledger.run(config.DRINKS_DEVELOP_PLAN_MODEL, est, lambda fb=feedback: deps.write_plan(question, claims, brief, fb),
                          "대본·화면 계획 초안" if attempt == 0 else "대본·화면 계획 다시 쓰기")
        if not isinstance(plan, dict):
            plan = {}
        beat(f"check:{attempt}")
        rep = check_plan(plan, review, topic)
        flags = jev_flags(plan, claims, deps)
        if rep.ok and not flags:
            break
        if attempt < config.DRINKS_DEVELOP_MAX_REWRITES:
            feedback = [f"{f.scene or '전체'}번 {f.code}: {f.message}" for f in rep.blocks] + \
                       [f"{f['scene']}번 장면: 인용한 원문을 넘는 주장일 수 있음(Jev {f['p']})" for f in flags] + \
                       [f"(알림) {f.scene or '전체'}번 {f.code}: {f.message}" for f in rep.warns[:6]]
            rewrites += 1
    if not rep.ok:
        raise DevelopError("script_check_failed", "대본 검사에서 막혔습니다(다시 쓴 뒤에도).\n" + script_check.summary_ko(rep), "blocked",
                           {"checks": rep.as_dict(), "rewrites": rewrites, "jev_flags": flags, "rejected_plan": plan})
    beat("save")
    try:
        # 코멘트로 다시 쓴 초안이면 옛 초안을 막고 새 초안을 한 트랜잭션에서 넣는다(0076 drinks_develop_save_rewrite).
        saved = rpc("drinks_develop_save_rewrite" if ctx.get("supersedes_plan_id") else "drinks_develop_save_plan",
                    {**lease, "plan_json": clean_plan(plan), **core_takeaway_draft(job, plan)})
    except DbError as exc:
        if exc.code == "lease_lost":
            raise
        # ★ 2026-10-30 실측: 저장이 DB 에서 거부되자(version_conflict) 돈을 낸 대본이 어디에도 남지 않았다($0.045).
        #   저장에 실패해도 만든 대본과 검사 결과를 요청 기록에 남긴다 — 운영자가 손으로 옮기거나, 고친 뒤 다시 쓰지 않고 저장할 수 있게.
        raise DevelopError(exc.code, f"대본은 만들었지만 저장이 거부됐습니다: {exc.message}", "failed",
                           {"checks": rep.as_dict(), "rewrites": rewrites, "jev_flags": flags, "unsaved_plan": clean_plan(plan),
                            "source_table": source_table(plan, review), "visual_claims": visual_claim_table(plan)}) from exc
    return {"revision_id": saved.get("revision_id"), "checks": rep.as_dict(), "rewrites": rewrites, "jev_flags": flags,
            "source_table": source_table(plan, review), "visual_claims": visual_claim_table(plan), "viewer_conclusion": plan.get("viewer_conclusion"),
            "coverage": saved.get("coverage")}


# ─────────────────────────────────────────────────────────────
# 워커 루프
# ─────────────────────────────────────────────────────────────

def jjeri_revision(ctx: dict[str, Any]) -> Optional[dict[str, Any]]:
    """사장님 수정 지시(0096) — 지시와 이전 판이 둘 다 있을 때만 다시 쓰기 요청이 된다."""
    if not ctx.get("instruction"):
        return None
    if not ctx.get("previous_episode"):   # 지시만 있고 이전 판이 없으면 일반 생성으로 넘기지 않는다(돈을 쓰고 지시를 버리는 길)
        raise DevelopError("jjeri_previous_missing", "수정 지시의 이전 지시서를 찾지 못했습니다", "failed")
    return {"instruction": ctx["instruction"], "previous_episode": ctx["previous_episode"]}


def run_jjeri_episode(rpc, lease, ledger, deps, beat):
    import httpx
    from .motion.jjeri_class.directive import generate_episode, project_plan
    from .motion.jjeri_class.evidence import EvidenceError

    if deps.jjeri_respond is None:
        raise DevelopError("jjeri_disabled", "째리 생성 워커가 꺼져 있습니다", "failed")
    ctx = rpc("drinks_jjeri_generation_context", lease)

    def respond(prompt, payload):
        beat("jjeri:correction" if "correction" in payload else "jjeri:generate")
        user = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        # One input byte per token plus message overhead makes the existing token estimate conservative.
        in_tokens = len(prompt.encode("utf-8")) + len(user.encode("utf-8")) + config.DRINKS_JJERI_REQUEST_OVERHEAD_TOKENS
        est = estimate_usd(config.DRINKS_JJERI_MODEL, in_tokens * config.DRINKS_DEVELOP_CHARS_PER_TOKEN,
                           config.DRINKS_DEVELOP_PLAN_MAX_TOKENS)
        try:
            return ledger.run(config.DRINKS_JJERI_MODEL, est, lambda: deps.jjeri_respond(prompt, user), "째리 지시서",
                              single_submission=True)
        except httpx.HTTPStatusError as exc:
            if payment_required(exc):
                raise DevelopError("jjeri_provider_payment_required", "째리 생성용 AI(Anthropic) 계정의 결제 상태를 확인하세요", "failed") from exc
            if exc.response.status_code == 429 or _provider_server_error(exc):
                raise DevelopError("jjeri_provider_unavailable", "모델이 응답하지 않았습니다. 원장 금액을 확인하고 재시도 여부를 결정하세요", "failed") from exc
            raise

    try:
        if ctx.get("format", "jjeri_class") == "jjeri_anatomy":
            from .jjeri_anatomy.evidence import generate, project_plan as project_anatomy
            if not deps.jjeri_anatomy_enabled:
                raise DevelopError("jjeri_disabled", "째리 해부 생성 워커가 꺼져 있습니다", "failed")
            raw = generate(ctx["evidence"], ctx["topic"], respond, required_claim_ids=ctx["required_claim_ids"],
                           revision=jjeri_revision(ctx))
            plan = project_anatomy(raw)
        else:
            raw = generate_episode(ctx["evidence"], topic=ctx["topic"], lesson=ctx["lesson"], respond=respond,
                                   required_claim_ids=ctx["required_claim_ids"], revision=jjeri_revision(ctx))
            plan = project_plan(raw)
    except EvidenceError as exc:
        raise DevelopError(exc.code, str(exc), "blocked") from exc
    except (ValueError, TypeError) as exc:
        raise DevelopError("jjeri_invalid_response", "검사를 통과한 째리 지시서를 받지 못했습니다", "blocked") from exc
    beat("jjeri:save_preview")
    return rpc("drinks_finish_jjeri_episode", {**lease, "plan": plan,
        "cost": {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}})


def process_job(job: dict[str, Any], rpc: Rpc, deps: Deps) -> dict[str, Any]:
    lease = {"request_id": job["request_id"], "lease_token": job["lease_token"]}
    ledger = Ledger(rpc, lease, job.get("budget_id"))

    def beat(step: str) -> None:
        hb = rpc("drinks_heartbeat_develop", {**lease, "step": step}) or {}
        if hb.get("cancel_requested"):
            raise DevelopError("canceled", "운영자가 취소했습니다", "failed")

    def finish(outcome: str, **kw: Any) -> dict[str, Any]:
        return rpc("drinks_finish_develop", {**lease, "outcome": outcome, **kw})

    try:
        if not job.get("budget_id"):
            raise DevelopError("budget_missing", "결재(예산)가 없는 요청입니다 — 대시보드에서 개발 결재를 열고 다시 요청하세요")
        beat("start")
        if job["kind"] == "jjeri":
            return run_jjeri_episode(rpc, lease, ledger, deps, beat)
        if job["kind"] == "evidence":
            run = run_evidence
        elif job.get("format_intent") == "card":   # 0077: 확정된 소재의 새 카드 초안(스튜디오 다시 쓰기)도 카드 대본이다 — 형식이 명시된 요청만
            from .drinks_card_plan import run_card_plan   # 카드뉴스 제작안(0065). 승인 전 근거 경로에서만 — 표시 없는 요청은 그대로 영상 대본이다

            run = run_card_plan
        else:
            run = run_plan
        result = run(job, rpc, lease, ledger, deps, beat)
        result["cost"] = {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}
        done = finish("succeeded", result=result)
        log_chain(job, done)
        return done
    except DbError as exc:
        if exc.code == "lease_lost":
            log.warning("drinks: 개발 요청 %s 임대를 잃어 결과를 저장하지 않습니다", job["request_id"])
            return {"status": "lease_lost"}
        try:
            return finish("failed", error_code=exc.code, error_message=exc.message, result={"cost": {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}})
        except DbError:
            return {"status": "lease_lost"}
    except DevelopError as exc:
        res = dict(exc.result)
        res["cost"] = {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}
        try:
            return finish(exc.outcome, error_code=exc.code, error_message=exc.message, result=res)
        except DbError:
            return {"status": "lease_lost"}
    except Exception as exc:  # noqa: BLE001 — 어떤 예외도 요청을 running 에 남기지 않는다
        log.exception("drinks: 개발 요청 %s 예외", job["request_id"])
        try:
            if payment_required(exc):   # 대체 모델까지 결제 거절 — "일시적 문제"가 아니다. 충전 전에는 다시 해도 같다
                return finish("failed", error_code="provider_payment_required",
                              error_message="초안 AI 계정 잔액이 없습니다(결제 거절) — 충전 뒤 다시 준비하세요",
                              result={"cost": {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}})
            return finish("failed", error_code="worker_error", error_message=f"워커 예외: {type(exc).__name__}",
                          result={"cost": {"spent_usd": round(ledger.spent, 4), "calls": ledger.calls}})
        except DbError:
            return {"status": "lease_lost"}


def log_chain(job: dict[str, Any], done: Any) -> None:
    """이어 만들기는 DB 가 끝내기와 같은 트랜잭션에서 넣는다(drinks_finish_develop) — 근거만 끝나고 대본 요청이 빠지는 틈이 없다.
    여기서는 어떻게 됐는지 로그에 남길 뿐이다. 막힌 이유는 요청 기록(result.chain)으로 화면에 나간다."""
    chain = ((done or {}).get("result") or {}).get("chain") if isinstance(done, dict) else None
    if not job.get("chain"):
        return
    # 0072 부터 형식마다 한 항목인 배열이다(설명형·카드뉴스 각각). 0065 까지의 객체 하나도 그대로 읽는다.
    items = chain if isinstance(chain, list) else ([chain] if isinstance(chain, dict) else [])
    for item in items:
        if not isinstance(item, dict):
            continue
        fmt = item.get("format_intent") or job.get("format_intent") or "-"
        if item.get("queued"):
            log.info("drinks: 개발 %s 이어서 대본 요청 %s (%s)", job["request_id"], item.get("request_id"), fmt)
        else:
            log.warning("drinks: 개발 %s 근거에서 멈춤 (%s) — %s: %s", job["request_id"], fmt, item.get("code"), item.get("message"))


def sweep_recoveries(rpc: Rpc) -> None:
    """정해진 실패(저장 충돌·워커 중단·일시 오류)를 같은 실행 안에서 다시 넣는다(0076, 소재당 24시간 3번·같은 결재 안).
    실패해도 큐 처리는 계속한다 — 복구는 덤이다."""
    try:
        res = rpc("drinks_studio_recover_all", {}) or {}
    except DbError as exc:
        log.warning("drinks: 자동 복구 확인 실패(%s) — 건너뜁니다", exc.code)
        return
    for r in res.get("recovered") or []:
        log.info("drinks: 소재 %s 자동 복구 요청 %s (%s, 원래 %s)", r.get("topic_id"), r.get("request_id"), r.get("kind"), r.get("recovery_of"))


def run_queue(rpc: Rpc, deps: Deps, *, worker_id: str, max_jobs: int = 5) -> list[dict[str, Any]]:
    out = []
    for _ in range(max_jobs):
        sweep_recoveries(rpc)
        capability = {"allow_jjeri": True} if deps.jjeri_respond is not None else {}
        if capability and deps.jjeri_anatomy_enabled:
            capability["allow_jjeri_anatomy_generate"] = True
        got = rpc("drinks_start_develop", {"worker_id": worker_id, **capability}) or {}
        job = got.get("job")
        if not job:
            break
        log.info("drinks: 개발 %s 시작 (%s, %s)", job["request_id"], job["kind"], job["topic"].get("title"))
        res = process_job(job, rpc, deps)
        log.info("drinks: 개발 %s → %s", job["request_id"], (res or {}).get("status"))
        out.append({"request_id": job["request_id"], **(res or {})})
    return out


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="주류 소재 자동 개발 워커")
    ap.add_argument("--max-jobs", type=int, default=5)
    args = ap.parse_args(argv)
    from .llm import gemini_web_search

    deps = Deps(web_search=gemini_web_search,
                jjeri_respond=llm_write_jjeri if config.DRINKS_JJERI_GENERATE_ENABLED else None,
                jjeri_anatomy_enabled=config.DRINKS_JJERI_ANATOMY_GENERATE_ENABLED)
    res = run_queue(supabase_rpc(), deps, worker_id=config.WORKER_ID, max_jobs=args.max_jobs)
    return 1 if any(r.get("status") in ("failed", "lease_lost") for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
