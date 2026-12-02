"""모션그래픽 지시서 — 정규화 · 숫자 검문 · 쪽수 확인.

공용 정규화(directive.normalize_directive)를 쓰지 않는다. 그쪽은 그림 버전용 게이트(화면 계약·
시퀀스·visual_prompt)를 돌리고 미허용 버전을 기본 버전으로 갈아치운다. motion 은 그림을
그리지 않으므로 여기서 **같은 저장 모양**(version_type·header·cuts)만 맞춘다.

★ 숫자 검문(코덱스 계획 리뷰 반영): 칸에 들어간 숫자는 그 컷 `source_facts` 가 가리키는 사실
  문장 안에 **단위째**("74.5조", "2.2배") 있어야 한다. 하나라도 어긋나면 그 컷을 숫자 없는
  설명 카드(text_card)로 바꾸고 경고를 남긴다. 검증된 인용과 수치 조건의 충돌은 승인 차단 사유다.
★ 출처 줄(자료: 증권사 pN)은 LLM 이 쓰지 않는다. 가리킨 사실의 `source_page` 로 코드가 만든다
  — 지어낸 쪽수 금지(CLAUDE.md).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import struct
from calendar import monthrange
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Any

from .. import config, report_evidence
from ..util import tz
from . import qualitative, templates

# 템플릿별 큐 낱말 개수(애니메이션이 터지는 순간 수). 모자라면 고르게 나눈 시각으로 채운다.
TEMPLATE_CUES: dict[str, int] = {
    "hook_number": 2, "bar_compare": 1, "vs_split": 2, "icon_ratio": 3, "card_stack": 5,
    "strike_vs_fact": 2, "flow_chain": 2, "cycle3": 5, "scale_tilt": 1, "stamp_card": 2, "text_card": 1,
    "object_hook": 2, "state_compare": 2, "ordinal_compare": 2,
}

# 숫자 토큰 = 부호 + 숫자 + 붙은 단위. **토큰째 정확히** 대조한다(코덱스 코드 리뷰: 부분문자열 비교는
# 근거 "15조"에 화면 "5조", 근거 "-15.9%"에 화면 "15.9%"를 통과시켰다). "20~30%" 는 20 과 30% 로 나뉜다.
# 단위는 긴 것부터(조원 > 조). 앞에 숫자·소수점이 붙어 있으면 토큰 중간이라 잡지 않는다.
_UNITS = ("%p", "%", "bp", "배", "조원", "조", "십억원", "백만원", "억원", "억", "만원", "만km", "만명", "만대", "만", "천억원", "천억",
          "천원", "천", "원", "달러", "명", "대", "개", "년", "월", "일", "분기", "x", "X")
# ★ 앞 글자가 무엇이든(한글·영문) 숫자는 전부 검문한다. 영문 뒤 숫자를 모델명(EV6·HBM4)으로 보고
#   건너뛰었더니 'PER12 배'·'PBR0.8'·'ROE99퍼센트' 가 근거 없이 나갔다(독립 재검사 ❌C, 두 번).
#   모델명은 보통 그 컷의 근거 문장에 같은 글자로 있어 그대로 통과하고, 없으면 문장이 빠진다(덜 나가는 쪽).
# 소수 중간('1.5'의 5)만 건너뛴다 — 문장 마침표 뒤('늘었다.999조')는 숫자다(독립 재검사 ❌, 2026-11-26).
_NUM_RE = re.compile(r"(?<!\d)(?<!\d\.)([-+−]?)(\d+(?:[.,]\d+)*)")
_UNIT_RE = re.compile(r"\s*(" + "|".join(re.escape(u) for u in _UNITS) + r")")


# 화면 글자가 아니라 배치 값인 칸(강조 위치·아이콘 모양). ★ rel(막대 높이)·count(아이콘 수)는 **여기 없다** —
#   양을 전달하므로 숫자처럼 검문한다(rel) 또는 코드가 값에서 다시 계산한다(count). 코덱스 코드 리뷰.
LAYOUT_KEYS = frozenset({"highlight", "icon", "count"})


def _strings(v: Any) -> list[str]:
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return [s for k, x in v.items() if k not in LAYOUT_KEYS for s in _strings(x)]
    if isinstance(v, list):
        return [s for x in v for s in _strings(x)]
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [str(v)]
    return []


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", str(s)).replace(",", "")


_RANGE_RE = re.compile(r"(\d[\d.,]*)\s*[~∼\-–]\s*(\d[\d.,]*)\s*(" + "|".join(re.escape(u) for u in _UNITS) + r")")
_WON_UNIT = {"조원": "조", "억원": "억", "만원": "만", "천억원": "천억", "천원": "천"}


def _korean_amounts(text: str) -> str:
    """말로 쓴 금액을 Fact Sheet 표기로 맞춘다: '1조 1천억' → '1.1조', '2027~2028년' → '2027년 2028년'."""
    t = re.sub(r"(\d)\s*(?:%|％|퍼센트)\s*포인트", r"\1%p", str(text or ""))  # 15%p ≠ 15%
    t = re.sub(r"(\d)\s*(?:％|퍼센트)", r"\1%", t)  # 전각·말로 쓴 % 도 같은 토큰
    t = re.sub(r"(\d+)\s*조\s*(\d)\s*천\s*억", lambda m: f"{m.group(1)}.{m.group(2)}조", t)
    t = re.sub(r"(\d+)\s*조\s*(\d{1,4})\s*억", lambda m: f"{int(m.group(1)) + int(m.group(2)) / 10000:g}조", t)
    return _RANGE_RE.sub(lambda m: f"{m.group(1)}{m.group(3)} {m.group(2)}{m.group(3)}", t)


# 목록에 없는 단위: 바로 붙은 한글 한 글자('곳'·'위'·'차') 또는 영문 1~4자('GWh'·'E').
_TAIL_RE = re.compile(r"[가-힣]|[A-Za-z]{1,4}")
# 말에서 숫자 뒤에 흔히 붙는 조사 — 단위로 보지 않는다.
_PARTICLES = frozenset("은는이가을를에의도와과로만")


def token_spans(text: str) -> tuple[str, list[tuple[int, int, tuple[str, str, str]]]]:
    """(정규화한 글, [(시작, 끝, (부호, 숫자, 단위))]). **화면 칸·나레이션·근거가 같은 규칙**으로 나뉜다 —
    한쪽만 미등록 단위를 잡으면 근거와 똑같은 글자('12곳')도 어긋났다(독립 재검사 ⚠️1).
    '+' 는 부호 없음(+18.0% = 18.0%), '−' 는 '-'. '조원'·'억원' 은 '조'·'억'('100조 원' = '100조원')."""
    src = _korean_amounts(text)
    out = []
    for m in _NUM_RE.finditer(src):
        sign = "-" if m.group(1) in ("-", "−") else ""
        num = m.group(2).replace(",", "")
        try:
            num = repr(float(num)).rstrip("0").rstrip(".") if "." in num else str(int(num))
        except ValueError:
            pass
        end, unit = m.end(), ""
        u = _UNIT_RE.match(src, end)
        if u:
            unit, end = u.group(1), u.end()
        else:
            t = _TAIL_RE.match(src, end)
            if t and t.group(0)[0] not in _PARTICLES:
                unit, end = t.group(0), t.end()
        out.append((m.start(), end, (sign, num, _WON_UNIT.get(unit, unit))))
    return src, out


def tokens_in(text: str, strict_units: bool = False) -> list[tuple[str, str, str]]:
    """(부호, 숫자, 단위) 목록. strict_units 는 예전 호출 호환용(이제 항상 같은 규칙)."""
    return [t for _, _, t in token_spans(text)[1]]


def numbers_in(text: str) -> list[str]:
    return ["".join(t) for t in tokens_in(text)]


# 근거 풀에서 빼는 키 — 값이 아니라 위치·기간·검증 메타다. 넣으면 쪽수 9 가 '9조'의 근거가 됐다(독립 검사).
_NON_VALUE_KEYS = frozenset({"fact_id", "scope", "interpretation", "source_page", "period", "validation",
                             "chunk_id", "table_or_figure", "basis", "attribution"})


def _fact_texts(fact: Any) -> list[str]:
    if isinstance(fact, dict):
        out = _strings({k: v for k, v in fact.items() if k not in _NON_VALUE_KEYS})
        v, u = fact.get("value"), fact.get("unit")
        if v is not None and u:
            num = float(v)
            out.append(f"{int(num) if num.is_integer() else num}{u}")
        return out
    return _strings(fact)


def resolve_facts(keys: list[str], fact_sheet: dict | None) -> tuple[list[Any], list[str]]:
    """source_facts 키 → 사실 항목들. 반환: (항목들, 못 찾은 키들).

    허용 모양: number_facts 의 fact_id / "numbers[0]"·"number_facts[0]" / "basis[1]"·"what[0]"·"risks[0]" / "opinion"·"source".
    """
    fs = fact_sheet or {}
    nfs = [f for f in (fs.get("number_facts") or []) if isinstance(f, dict)]
    by_id = {str(f.get("fact_id")): f for f in nfs if f.get("fact_id")}
    found, missing = [], []
    for k in keys or []:
        key = str(k or "").strip()
        if key in by_id:
            found.append(by_id[key]); continue
        m = re.fullmatch(r"([a-z_]+)\[(\d+)\]", key)
        if m:
            name, idx = m.group(1), int(m.group(2))
            if name == "visual_facts":
                missing.append(k)
                continue
            arr = nfs if name in ("numbers", "number_facts") else fs.get(name)
            if isinstance(arr, list) and 0 <= idx < len(arr):
                found.append(arr[idx]); continue
        elif key in fs and key not in {"number_facts", "visual_facts"}:
            found.append(fs[key]); continue
        missing.append(key)
    return found, missing


def source_line(facts: list[Any], broker: str) -> str:
    pages = sorted({f["source_page"] for f in facts
                    if isinstance(f, dict) and type(f.get("source_page")) is int and f["source_page"] > 0})
    who = broker or "증권사 리포트"
    return f"자료: {who}" + (" " + "·".join(f"p{p}" for p in pages) if pages else "")


def _ok(tok: tuple[str, str, str], pool: set[tuple[str, str, str]], strict_sign: bool) -> bool:
    """숫자·단위가 근거에 있나. 단위가 없으면 숫자만 같으면 된다(칸 number="100" + unit="조원" 처럼
    숫자와 단위를 다른 칸에 나눠 쓰는 템플릿). strict_sign 이면 부호도 같아야 한다 — **화면 숫자**는
    그렇다(근거 '-15.9%' 에 화면 '15.9%' 금지, 코덱스). **말**은 '적자 1조 1천억'·'15.9% 줄었다'처럼
    부호 대신 낱말로 방향을 말하므로 나레이션 검사에선 부호를 안 본다."""
    for p in pool:
        if p[1] == tok[1] and (not tok[2] or p[2] == tok[2]) and (not strict_sign or p[0] == tok[0]):
            return True
    return False


def number_gate(slots: Any, facts: list[Any], strict_sign: bool = True) -> list[str]:
    """칸(또는 문장) 숫자 중 근거 사실에 (부호·숫자·단위)째 없는 것들(빈 목록이면 통과).
    ★ 토큰 정확 대조 — 근거 '15조' 에 화면 '5조' 는 통과하지 못한다(코덱스 코드 리뷰)."""
    pool = {t for f in facts for s in _fact_texts(f) for t in tokens_in(s)}
    screen = strict_sign   # 화면 칸 검사(=부호 엄격)는 단위도 엄격하게
    bad = ["".join(t) for s in _strings(_joined(slots)) for t in tokens_in(s, strict_units=screen)
           if not _ok(t, pool, strict_sign)]
    return sorted(set(bad))


def _joined(slots: Any) -> Any:
    """숫자와 단위를 다른 칸에 쓰는 템플릿(hook_number: number + unit)은 **붙여서** 검문한다 —
    따로 두면 단위 없는 숫자로 보여 단위 대조가 빠졌다(독립 검사: 근거 74.5조에 74.5+억 통과)."""
    if isinstance(slots, dict) and "number" in slots and "unit" in slots:
        s = {k: v for k, v in slots.items() if k not in ("number", "unit")}
        s["number"] = f"{slots.get('number') or ''}{slots.get('unit') or ''}"
        return s
    return slots


def _sentences(text: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.?!])\s+", str(text or "").strip()) if x.strip()]


def scrub_narration(narr: str, facts: list[Any]) -> tuple[str, list[str]]:
    """근거에 없는 숫자가 든 **문장을 뺀다**(코덱스: 화면에서 지운 숫자가 음성·자막으로 다시 나갔다).
    반환: (남은 나레이션, 뺀 숫자들). 다 빠지면 빈 문자열 — 호출자가 그 컷을 버린다."""
    keep, bad = [], []
    for s in _sentences(narr):
        b = number_gate(s, facts, strict_sign=False)
        if b:
            bad += b
        else:
            keep.append(s)
    return " ".join(keep), sorted(set(bad))


def _fallback_slots(narr: str) -> dict:
    first = _sentences(narr)[0] if narr else ""
    # 폴백 카드에도 숫자를 싣지 않는다 — 검문을 통과 못 한 숫자가 문장째 되살아나면 안 된다.
    body = re.sub(r"\d", "", first)
    return {"title": "리포트 요약", "body": body[:60]}


def _icon_counts(slots: dict, max_icons: int) -> bool:
    """icon_ratio 의 아이콘 수를 **값에서 코드가 계산**한다(LLM count 무시). 비율을 못 내면 False."""
    a, b = slots.get("a") or {}, slots.get("b") or {}
    va, vb = templates._num(a.get("value")), templates._num(b.get("value"))
    ua = (tokens_in(str(a.get("value") or "")) or [("", "", "")])[0][2]
    ub = (tokens_in(str(b.get("value") or "")) or [("", "", "")])[0][2]
    if not va or not vb or va <= 0 or vb <= 0 or ua != ub:
        return False
    big, small = max(va, vb), min(va, vb)
    n = max(1, min(max_icons, round(big / small)))
    a["count"], b["count"] = (n, 1) if va >= vb else (1, n)
    return True


BAR_BASIS = {"actual": "실적", "broker_estimate": "추정", "consensus": "컨센서스",
             "company_guidance": "회사 가이던스"}
_FALLBACK_LABELS = {
    "motion_bar_unbound": "비교 조건을 확인할 수 없어 숫자를 뺐습니다.",
    "motion_bar_incompatible": "비교 조건이 달라 개별 카드로 표시합니다.",
    "motion_vs_numeric_cards": "수치마다 대상·기간·기준을 붙여 개별 카드로 표시합니다.",
    "motion_icon_numeric_cards": "아이콘 비교 조건을 확인할 수 없어 개별 카드로 표시합니다.",
    "motion_number_conflict": "인용과 수치 조건이 일치하지 않아 승인을 차단했습니다.",
    "motion_visual_proposal_invalid": "장면 제안에서 근거 ID만 사용할 수 있습니다.",
    "motion_visual_evidence_missing": "장면의 검수된 원문 연결을 확인할 수 없습니다.",
    "motion_visual_fact_invalid": "원문과 장면의 표시 조건을 확인할 수 없습니다.",
}
_ANNUAL = re.compile(r"(?:FY\s*)?(\d{4})\s*([AEFP]|년)?", re.I)
_QUARTER = re.compile(r"(?:FY\s*)?([1-4]Q)(\d{4}|\d{2})([AEFP])?", re.I)
_KOREAN_QUARTER = re.compile(r"(\d{4})년\s*([1-4])\s*분기")
_QUOTE_PERIOD = re.compile(
    r"(?<!\w)(?:(?:FY\s*)?[1-4]Q(?:\d{4}|\d{2})[AEFP]?|"
    r"(?:FY\s*)?20\d{2}(?:\s*(?:[AEFP]|년))?(?:\s*[1-4]\s*분기)?)"
    r"(?:(?=(?:에는|에서|부터|까지|의|에|은|는|도)(?!\w))|"
    r"(?!\w|[-/.~–]\d|\s*(?:년|\d{1,2}\s*(?:월|분기)|[상하]반기|YTD)))",
    re.I,
)
_METRIC_ALIASES = {"영업이익률": "OPM", "OPM": "영업이익률"}
_FORECAST_WORD = re.compile(r"전망|예상|추정|추산|내다봤|내다본|제시|가이던스|예측|예정|목표|계획|기대|할\s*(?:것|수)|보인다|달성\s*\(?\s*가능")
_DOCUMENT_DATE = re.compile(
    r"(?<!\d)(\d{4})(?:\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{1,2})|"
    r"\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일)(?!\d)"
)
_ALTERNATE_CLAIM = re.compile(r"컨센서스|종전|기존\s*추정|직전\s*추정|시나리오|유지되면|가정하면|기준치")
_ACTUAL_WORD = re.compile(r"실적|기록|집계|차지|달성했|달성하였|달성됐|수주했|증가했|감소했|늘었다|줄었다")
_CLAUSE_BREAK = re.compile(r",(?!\d)(?=\s*[가-힣A-Za-z])")
_SAME_SUBJECT = re.compile(r"^\s*(?:동사|이 회사|해당 회사)(?:의|는|가|도)?(?=\s)")
_COMPOSITE_PERIOD = re.compile(r"20\d{2}년\s*(?:[상하]반기|(?:0?[1-9]|1[0-2])월(?:\s*YTD)?)", re.I)
_DOWN_WORD = r"(?:감소|하락|축소|급락|역성장|적자|손실)"
_UP_WORD = r"(?:증가|상승|성장|급증|흑자)"
_DIRECTION_WORD = re.compile(rf"(?:{_DOWN_WORD}|{_UP_WORD})(?![률율액폭])")
_DIRECTION_TAIL = re.compile(
    rf"\s*(?:나\s*)?(?P<direction>{_DOWN_WORD}|{_UP_WORD})"
    r"(?=\s|[.?!,)]|$|했다|한다|하였다|했습니다|할|하면서|해(?:\s|$)|세(?:\s|$))"
)
_DIRECTION_HEAD = re.compile(r"(?:(?<!\w)(?P<word>마이너스|플러스|적자|손실|흑자)|(?P<mark>[△▽▼]))\s*$")
_UNCLEAR_AMOUNT = re.compile(r"않|아니|못\s*했|가능성|여부|미만|이상|이하|초과|수준|내외|가량|(?:^|\s)약\s*\d")


def _period_parts(period: str) -> tuple[str, str]:
    korean = _KOREAN_QUARTER.fullmatch(period)
    if korean:
        return f"{korean[2]}Q{korean[1]}", ""
    q = _QUARTER.fullmatch(period)
    if q:
        year = q[2] if len(q[2]) == 4 else f"20{q[2]}"
        return q[1].upper() + year, (q[3] or "").upper()
    annual = _ANNUAL.fullmatch(period)
    if annual:
        return report_evidence.normalize_period(f"{annual[1]}년"), (annual[2] or "").strip("년").upper()
    return period, ""


def _date_in(value: Any) -> date | None:
    """Read only an unambiguous full calendar date in source metadata."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", value):
        try:
            instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        return (instant.astimezone(tz()) if instant.tzinfo else instant).date()
    matches = list(_DOCUMENT_DATE.finditer(value))
    if len(matches) != 1:
        return None
    m = matches[0]
    try:
        return date(int(m[1]), int(m[2] or m[4]), int(m[3] or m[5]))
    except ValueError:
        return None


def _report_cutoff(sheet: dict | None, date_bound: str | None = None) -> date | None:
    source = (sheet or {}).get("source")
    if isinstance(source, dict):
        source = source.get("date")
    # The report row's acquisition time is an upper bound on publication.
    return min((d for v in (source, date_bound) if (d := _date_in(v))), default=None)


def _earliest_period_date(period: str) -> date | None:
    """An actual cannot refer to a period that has definitively not started."""
    key, _ = _period_parts(period)
    if re.fullmatch(r"20\d{2}", key):
        return date(int(key), 1, 1)
    if quarter := re.fullmatch(r"([1-4])Q(20\d{2})", key):
        return date(int(quarter[2]), 3 * int(quarter[1]) - 2, 1)
    if half := re.fullmatch(r"([12])H(20\d{2}|\d{2})[AEFP]?", key, re.I):
        return date(int(half[2]) if len(half[2]) == 4 else 2000 + int(half[2]), 6 * int(half[1]) - 5, 1)
    if half := re.fullmatch(r"(20\d{2})\s*년\s*([상하])반기", key):
        return date(int(half[1]), 1 if half[2] == "상" else 7, 1)
    if month := re.fullmatch(r"(20\d{2})\s*년\s*(0?[1-9]|1[0-2])\s*월\s*(말|YTD)?", key, re.I):
        y, m = int(month[1]), int(month[2])
        return date(y, m, monthrange(y, m)[1] if month[3] == "말" else 1)
    if month := re.fullmatch(r"(20\d{2})[./-](0?[1-9]|1[0-2])", key):
        return date(int(month[1]), int(month[2]), 1)
    return _date_in(key)


def _basis_fits(suffix: str, basis: str) -> bool:
    return not ((suffix in {"A", "P"} and basis != "actual")
                or (suffix in {"E", "F"} and basis == "actual"))


def _mentions(text: str, term: str) -> bool:
    # A bounded target can take Korean particles, but cannot match inside another name.
    term_pattern = r"\s*".join(re.escape(word) for word in term.split())
    return bool(re.search(
        rf"(?<!\w){term_pattern}(?:은|는|이|가|의|을|를|에서|에|도|과|와)?(?!\w)", text, re.I,
    ))


def _quote_period(quote: str) -> tuple[str, str] | None:
    """Only a unique, explicit period is comparable."""
    if re.search(r"\d(?:년)?\s*[-~–∼]\s*20\d{2}", quote):
        return None
    periods = {_period_parts(found.group()) for found in _QUOTE_PERIOD.finditer(quote)
               if not re.match(r"\s*(?:동기\s*)?대비", quote[found.end():])
               if not found.group().isdigit()
               or not re.match(r"\s*(?:%|[만억조]원?|bp|(?:배|대|개|명)(?![가-힣]))", quote[found.end():])}
    return periods.pop() if len(periods) == 1 else None


def _quote_value(quote: str, value: int | float, shown: str, *, localized: bool = False) -> bool | None:
    """False is a conflicting amount. None is a missing or ambiguous amount."""
    expected_text, expected_spans = token_spans(shown)
    expected = [token for _, _, token in expected_spans]
    if len(expected) != 1 or not expected[0][2] or re.search(r"\d[eE][+-]?\d", quote):
        return None
    text, spans = token_spans(quote)
    unit = report_evidence.normalize_unit(expected[0][2])
    candidates = [i for i, (_, _, token) in enumerate(spans) if report_evidence.normalize_unit(token[2]) == unit]
    if len(candidates) != 1:
        return None
    index = candidates[0]
    start, end, token = spans[index]
    before, after = text[:start], text[end:]
    # The scanner knows "만"; a "만 CGT" fact still requires the complete unit.
    remainder = expected_text[expected_spans[0][1]:].strip()
    if remainder and not re.match(rf"\s*{re.escape(remainder)}(?![a-zA-Z])", after, re.I):
        return None
    if localized and index + 1 < len(spans):
        after = text[end:spans[index + 1][0]]
    # A destination ("15.9%로 감소") and a negated predicate do not state a signed change.
    amount_context = before + text[start:end] + after if localized else quote
    if re.match(r"\s*(?:으?로\s*(?:부터\s*)?)?(?:상회|하회)", after) or _UNCLEAR_AMOUNT.search(amount_context):
        return None
    head, tail = _DIRECTION_HEAD.search(before), _DIRECTION_TAIL.match(after)
    directions = set()
    if token[0] == "-" or text[start:end].startswith("+"):
        directions.add(token[0] == "-")
    if head:
        directions.add(head["word"] not in {"플러스", "흑자"})
    if tail:
        directions.add(bool(re.fullmatch(_DOWN_WORD, tail["direction"])))
    if len(directions) > 1:
        return None
    if not tail and _DIRECTION_WORD.search(after):
        return None
    if not directions and value < 0:
        return None
    if directions and directions.pop() != (value < 0):
        return False
    if token[1] == expected[0][1]:
        return True
    quoted = Decimal(token[1])
    requested = Decimal(expected[0][1])
    # Accept an actual rounding at the stated precision, bounded by the evidence tolerance.
    if not report_evidence.value_supported_by_quote(value, f"{'-' if value < 0 else ''}{quoted}{token[2]}"):
        return False
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, len(quoted.as_tuple().digits), len(requested.as_tuple().digits)) + 1
        return quoted.quantize(Decimal(1).scaleb(requested.as_tuple().exponent), rounding=ROUND_HALF_UP) == requested


def _asserted_actual(text: str, suffix: str) -> bool:
    """Plain numbers and the year alone cannot distinguish a forecast from a result."""
    return suffix in {"A", "P"} or bool(
        _ACTUAL_WORD.search(text) or _DIRECTION_WORD.search(text) or "현재주가" in text or "마이너스" in text
    )


def _quote_number_matches(quotes: list[str], *, label: str, metric: str, period: str,
                          basis: str, comparator: tuple[str, str], value: int | float, shown: str,
                          other_labels: set[str]) -> str:
    period_key, period_suffix = _period_parts(period)
    if not _basis_fits(period_suffix, basis):
        return "motion_number_conflict"
    simple_period = bool(_QUOTE_PERIOD.fullmatch(period))
    if not (simple_period or _COMPOSITE_PERIOD.fullmatch(period) or report_evidence.period_is_explicit(period)):
        return "motion_bar_unbound"
    alias = _METRIC_ALIASES.get(metric, "")
    matched = False
    conflict = False
    different_target = False
    for quote in quotes:
        for clause in _sentences(quote):
            # A primary clause can be followed by a separately signaled reference within the sentence.
            parts = _CLAUSE_BREAK.split(clause, maxsplit=1)
            if basis != "consensus" and len(parts) == 2 and _ALTERNATE_CLAIM.match(parts[1].lstrip()):
                clause = parts[0]
            if not (_mentions(clause, metric) or (alias and _mentions(clause, alias))):
                continue
            if not all(not part or _mentions(clause, part) for part in comparator):
                continue
            # Keep the whole fact sentence. A list or a forecast modifier can cross a comma.
            if re.search(r"각각|반면|[;|]", clause):
                continue
            if basis != "consensus" and _ALTERNATE_CLAIM.search(clause):
                continue
            subject = _mentions(clause, label)
            others = any(_mentions(clause, other) for other in other_labels)
            if subject and others:
                continue
            quoted_period = _quote_period(clause) if simple_period else (
                (period_key, period_suffix) if _mentions(clause, period) else None
            )
            if not quoted_period:
                continue
            quote_key, quote_suffix = quoted_period
            basis_fits = _basis_fits(quote_suffix, basis)
            if basis == "actual" and basis_fits and (
                _FORECAST_WORD.search(clause) or not _asserted_actual(clause, quote_suffix)
            ):
                continue
            time = quote_key == period_key and basis_fits
            amount = _quote_value(clause, value, shown)
            matched |= subject and time is True and amount is True
            conflict |= ((subject and time is True and amount is False)
                         or (subject and time is False and amount is True))
            different_target |= others and time is True and amount is True
    if conflict or (different_target and not matched):
        return "motion_number_conflict"
    return "" if matched else "motion_bar_unbound"


def _context_period(text: str, period: str, basis: str = "") -> bool:
    """Recognize the stated period in the citation or its located context."""
    key, _ = _period_parts(period)
    if _QUOTE_PERIOD.fullmatch(period):
        text = re.sub(r"['’‘](\d{2})(?=[AEFP](?!\w))", r"20\1", text, flags=re.I)
        found = _quote_period(text)
        return bool(found and found[0] == key and (not basis or _basis_fits(found[1], basis)))
    compact = re.sub(r"\s+", "", text)
    compact = re.sub(r"['’‘](\d{2})(?=년)", r"20\1", compact)
    compact_period = re.sub(r"\s+", "", period)
    return bool(re.search(rf"(?<!\d){re.escape(compact_period)}(?![\dA-Za-z])", compact, re.I))


def _label_anchor(label: str) -> str:
    return re.sub(r"\s+(?:시장|지역|기업)$", "", label)


def _contextual_quote(fact: dict, refs: list[dict], neighbors: list[dict], label: str,
                      shown: str, comparator: tuple[str, str]) -> tuple[str, str]:
    """Resolve the value in its located clause before inheriting shared citation context."""
    validation = fact["validation"]
    if validation.get("unit_match") is not True or fact.get("unit_norm") != report_evidence.normalize_unit(fact["unit"]):
        return "", "motion_bar_unbound"
    display, display_spans = token_spans(str(fact.get("display") or ""))
    anchor = _label_anchor(label)
    _, magnitude, shown_unit = tokens_in(shown)[0]
    unit = report_evidence.normalize_unit(shown_unit)
    amount_start = next((start for start, _, token in display_spans
                         if token[1] == magnitude and report_evidence.normalize_unit(token[2]) == unit), 0)
    # The subject in the fact caption must precede the primary number. A benchmark
    # or qualifier appended after the amount cannot become the chart's subject label.
    if not re.search(r"[가-힣A-Za-z]", anchor) or not _mentions(display[:amount_start], anchor):
        return "", "motion_bar_unbound"
    metric, period, basis = (fact[k].strip() for k in ("metric", "period", "basis"))
    partial_date = re.search(r"\d{1,2}월\s*YTD", period, re.I)
    matched = False
    for ref in refs:
        quote = ref["quote"]
        nearby = {r["quote"] for peer in neighbors for r in report_evidence.located_source_refs(peer)
                  if r["chunk_id"] == ref["chunk_id"] and peer["validation"].get("number_match") is True}
        # Date inheritance is limited to explicit continuation or a repeated partial date.
        period_context = {text for text in nearby if text != quote and _context_period(text, period, basis)}
        # A named heading cited by this very fact can anchor an explicit same-subject
        # continuation. A heading that carries another candidate amount is ambiguous.
        headings = {other["quote"] for other in refs if other["chunk_id"] == ref["chunk_id"]
                    and other["quote"] in period_context and _mentions(other["quote"], anchor)
                    and _mentions(other["quote"], metric)
                    and not any(report_evidence.normalize_unit(t[2]) == unit for t in tokens_in(other["quote"]))}
        if basis == "actual" and _FORECAST_WORD.search(quote):
            continue
        if basis != "actual" and not (_FORECAST_WORD.search(quote) or re.search(r"\d[EF](?!\w)", quote, re.I)):
            continue
        for sentence in _sentences(quote):
            if "각각" in sentence:
                continue
            same_subject = len(headings) == 1 and bool(_SAME_SUBJECT.match(sentence))
            inherited = period_context and ("이 중" in sentence or
                                            (partial_date and _context_period(sentence, partial_date[0])) or same_subject)
            if not (_context_period(sentence, period, basis) or inherited):
                continue
            # The metric may be shortened within a parallel clause, but cannot cross
            # into a separate statement with a different subject or metric.
            open_share = (metric.endswith("점유율") and "이 중" in sentence and "차지" in sentence
                          and any(metric.split()[0] in text for text in period_context))
            change = (metric.endswith("증감률") and _mentions(sentence, metric.removesuffix("증감률").strip())
                      and "yoy" in sentence.lower())
            if not (_mentions(sentence, metric) or open_share or change):
                continue
            for part in _CLAUSE_BREAK.split(sentence):
                if basis != "consensus" and _ALTERNATE_CLAIM.search(part):
                    continue
                if not (_mentions(part, anchor) or (same_subject and _SAME_SUBJECT.match(part))):
                    continue
                if not (open_share or change or _mentions(part, metric) or _mentions(part, metric.split()[-1])):
                    continue
                if basis == "actual" and not _asserted_actual(sentence, ""):
                    continue
                comp_basis, comp_value = comparator
                if comp_basis and not _mentions(sentence, comp_basis):
                    continue
                if comp_value and not (_mentions(part, comp_value) or
                                       (tokens_in(comp_value) and not number_gate(comp_value, [part]))):
                    continue
                amount = _quote_value(part, fact["value"], shown, localized=True)
                if amount is False:
                    return "", "motion_number_conflict"
                matched |= amount is True
    return (anchor, "") if matched else ("", "motion_bar_unbound")


def _bind_numbers(items: list, keys: list[str], sheet: dict | None, *, cutoff: date | None = None) -> tuple[list, list, str]:
    """Bind displayed amounts to the exact fact ID and a verified source quote."""
    facts = (sheet or {}).get("number_facts") or []
    cutoff = cutoff or _report_cutoff(sheet)
    rows, dimensions = [], []
    seen = set()
    labels = {str(item.get("label") or "").strip() for item in items if isinstance(item, dict)} - {""}
    unbound = False
    for item in items:
        if not isinstance(item, dict):
            unbound = True
            continue
        key, label = item.get("fact_id"), str(item.get("label") or "").strip()
        matches = [f for f in facts if isinstance(f, dict) and f.get("fact_id") == key]
        if not isinstance(key, str) or key not in keys or key in seen or len(matches) != 1 or not label:
            unbound = True
            continue
        seen.add(key)
        fact = matches[0]
        value, page = fact.get("value"), fact.get("source_page")
        unit, metric, period, scope, basis, attribution = (
            str(fact.get(field) or "").strip()
            for field in ("unit", "metric", "period", "scope", "basis", "attribution")
        )
        if (type(value) not in (int, float) or not math.isfinite(value)
                or type(page) is not int or page < 1 or not all((unit, metric, period, scope))
                or basis not in BAR_BASIS or (basis != "actual" and not attribution)):
            unbound = True
            continue
        # repr 보존. 소수 끝 .0은 화면에서 생략한다.
        shown = f"{int(value) if float(value).is_integer() else format(Decimal(str(value)), 'f')}{unit}"
        refs = report_evidence.located_source_refs(fact)
        if not refs:
            unbound = True
            continue
        # A metric-only label cannot tell two same-unit figures in one citation apart.
        # A unique, unscoped figure may still be named by its own metric.
        anchor = _label_anchor(label)
        alias = _METRIC_ALIASES.get(metric)
        if _mentions(metric, anchor) or (alias and _mentions(alias, anchor)):
            token_unit = report_evidence.normalize_unit(tokens_in(shown)[0][2])
            if any(sum(report_evidence.normalize_unit(t[2]) == token_unit for t in tokens_in(ref["quote"])) > 1
                   for ref in refs):
                unbound = True
                continue
        start_date = _earliest_period_date(period) if basis == "actual" and cutoff else None
        if start_date and start_date > cutoff and _basis_fits(_period_parts(period)[1], basis):
            unbound = True
            continue
        comp = fact.get("comparator") if isinstance(fact.get("comparator"), dict) else {}
        comp_basis, comp_value = (str(comp.get(k) or "").strip() for k in ("basis", "value"))
        reason = _quote_number_matches([r["quote"] for r in refs], label=label, metric=metric, period=period, basis=basis,
                                       comparator=(comp_basis, comp_value), value=value, shown=shown,
                                       other_labels=labels - {label})
        if reason == "motion_bar_unbound":
            neighbors = [f for f in facts if isinstance(f, dict) and f.get("source_page") == page
                         and f.get("period") == period and f.get("attribution") == attribution and f.get("scope") == scope]
            label, reason = _contextual_quote(fact, refs, neighbors, label, shown, (comp_basis, comp_value))
        if reason == "motion_number_conflict":
            return [], [], reason
        if reason or fact["validation"].get("number_match") is not True:
            unbound = True
            continue
        dimensions.append((report_evidence.normalize_unit(unit), metric, _period_parts(period)[0], scope, basis, attribution,
                           comp_basis, comp_value))
        basis_label = f"{attribution} {BAR_BASIS[basis]}" if basis != "actual" else BAR_BASIS[basis]
        rows.append({"fact_id": key, "label": label, "value": shown, "amount": value, "unit": unit,
                     "period": period, "basis_label": basis_label})
    return ([], [], "motion_bar_unbound") if unbound else (rows, dimensions, "")


def _number_cards(rows: list, dimensions: list) -> dict:
    cards = []
    for row, dim in zip(rows, dimensions):
        condition = " ".join(part for part in dim[6:] if part)
        cards.append(" · ".join(filter(None, (
            row["label"], dim[1], row["value"], row["period"], row["basis_label"], condition,
        ))))
    return {"title": "각 수치의 비교 조건", "items": cards, "compact": True}


def bind_bar(slots: dict, keys: list[str], sheet: dict | None, *, cutoff: date | None = None) -> tuple[dict, str]:
    items = slots.get("items")
    if not isinstance(items, list) or not 2 <= len(items) <= 4:
        return {}, "motion_bar_unbound"
    rows, dimensions, reason = _bind_numbers(items, keys, sheet, cutoff=cutoff)
    if reason:
        return {}, reason

    same = lambda *columns: len({tuple(d[c] for c in columns) for d in dimensions}) == 1
    labels = {row["label"] for row in rows}
    intent = slots.get("intent")
    compatible = same(0, 1, 3, 6, 7)
    if intent == "same_period":
        compatible = compatible and same(2, 4, 5) and len(labels) == len(rows)
    elif intent == "trend":
        years = [re.fullmatch(r"(\d{4})(?:년|[AEF])?", d[2]) for d in dimensions]
        order = [int(y[1]) for y in years if y]
        forecast_sources = {d[5] for d in dimensions if d[4] != "actual"}
        compatible = (compatible and len(labels) == 1 and len(order) == len(rows)
                      and order == sorted(set(order)) and len(forecast_sources) <= 1
                      and [d[4] for d in dimensions] in [
                          ["actual"] * n + ["broker_estimate"] * (len(rows) - n)
                          for n in range(len(rows) + 1)])
    elif intent == "actual_vs_estimate":
        compatible = (compatible and same(2) and len(labels) == 1 and len(rows) == 2
                      and len({d[4] for d in dimensions}) == 2 and any(d[4] == "actual" for d in dimensions))
    else:
        compatible = False
    if not compatible:
        return _number_cards(rows, dimensions), "motion_bar_incompatible"
    comparator = " ".join(part for part in dimensions[0][6:] if part)
    return {"intent": intent, "title": dimensions[0][1], "subtitle": comparator, "items": rows}, ""


def _scrub_title(text: str, facts: list[Any], warns: list[str]) -> str:
    """근거 없는 숫자 토큰을 **그 자리(단위 포함)째** 지운다(재검사 ❌B: 미등록 단위가 남았다)."""
    bad = set(number_gate(text, facts))
    if not bad:
        return text.strip()
    warns.append(f"motion_title_number_dropped:{','.join(sorted(bad))[:40]}")
    src, spans = token_spans(text)
    for a, b, tok in reversed(spans):
        if "".join(tok) in bad:
            src = src[:a] + src[b:]
    return re.sub(r"\s{2,}", " ", src).strip(" ,·")


TEMPLATE_LABEL_KO: dict[str, str] = {
    "hook_number": "큰 숫자", "bar_compare": "막대 비교", "vs_split": "좌우 비교", "icon_ratio": "아이콘 비율",
    "card_stack": "카드 목록", "strike_vs_fact": "오해→실제", "flow_chain": "흐름도", "cycle3": "순환 고리",
    "scale_tilt": "저울", "stamp_card": "도장 카드", "text_card": "설명 카드",
    "object_hook": "사물 훅", "state_compare": "상태 비교", "ordinal_compare": "순위 비교",
}


def screen_summary(tpl: str, slots: dict) -> str:
    """승인 화면용 한 줄: [템플릿] 화면에 찍힐 글자들."""
    if tpl == "bar_compare":
        words = [slots["title"], slots["subtitle"], *(
            " ".join(item[k] for k in ("label", "period", "value", "basis_label")) for item in slots["items"]
        )]
    elif tpl == "state_compare":
        words = [slots["title"], slots["note"], *(
            f"{slots[side]['label']} {slots[side]['caption']}" for side in ("left", "right")
        )]
    else:
        words = [s for s in _strings(slots) if s.strip()]
    return f"[{TEMPLATE_LABEL_KO.get(tpl, tpl)}] " + " · ".join(words)[:200]


def normalize_motion_directive(obj: dict, fact_sheet: dict | None, broker: str = "", *,
                               date_bound: str | None = None, financial_reasoning: dict | None = None,
                               visual_candidates: dict[str, str] | None = None) -> dict[str, Any]:
    """LLM 출력 → 저장 모양 지시서. 경고는 header.mode_warnings(승인 화면이 이미 보는 자리)."""
    header_in = obj.get("header") if isinstance(obj.get("header"), dict) else {}
    warns: list[str] = []
    block_reasons: list[str] = []
    cuts: list[dict[str, Any]] = []
    all_facts: list[Any] = []
    cutoff = _report_cutoff(fact_sheet, date_bound)
    raw = [c for c in (obj.get("cuts") or []) if isinstance(c, dict)]
    if len(raw) > config.MOTION_MAX_CUTS:
        warns.append(f"motion_cuts_trimmed:{len(raw)}")
        raw = raw[:config.MOTION_MAX_CUTS]
    if len(raw) < config.MOTION_MIN_CUTS:
        warns.append(f"motion_too_few_cuts:{len(raw)}")
    for i, c in enumerate(raw, 1):
        narr = str(c.get("narration_ko") or "").strip()
        m = c.get("motion") if isinstance(c.get("motion"), dict) else {}
        tpl = str(m.get("template") or "")
        slots = m.get("slots") if isinstance(m.get("slots"), dict) else {}
        keys = [str(k) for k in (c.get("source_facts") or []) if str(k).strip()]
        planned_visual = tpl in qualitative.PATTERNS
        visual_key = slots.get("fact_id") if planned_visual else None
        unoffered = planned_visual and visual_candidates is not None and (
            not isinstance(visual_key, str) or visual_candidates.get(visual_key) != tpl
        )
        facts, missing = resolve_facts([key for key in keys if unoffered or key != visual_key], fact_sheet)
        if unoffered and visual_key in missing:
            keys = [key for key in keys if key != visual_key]
            missing = [key for key in missing if key != visual_key]
        if missing:
            warns.append(f"motion_fact_key_unresolved:{i}:{','.join(missing)[:60]}")
        narr, nbad = scrub_narration(narr, facts)
        if nbad:
            warns.append(f"motion_narration_number_dropped:{i}:{','.join(nbad)[:60]}")
        if unoffered:
            warns.append(f"motion_visual_candidate_unavailable:{i}")
            tpl, slots, planned_visual = "text_card", _fallback_slots(narr), False
        elif tpl not in templates.TEMPLATES:
            warns.append(f"motion_unknown_template:{i}:{tpl[:20]}")
            tpl, slots = "text_card", _fallback_slots(narr)
        derived = False
        reason = ""
        review = {}
        visual_fact = {}
        if planned_visual:
            planned = tpl
            slots, visual_fact, reason = qualitative.bind(tpl, slots, keys, fact_sheet, financial_reasoning)
            review = {"proposed": planned, "fact_id": visual_key[:100] if isinstance(visual_key, str) else "",
                      "status": "fallback" if reason else "accepted", "reason": reason}
            if reason:
                tpl, slots = "text_card", {"title": "리포트 요약", "body": _FALLBACK_LABELS[reason]}
                narr, facts = "장면의 근거는 리포트 원문에서 확인할 수 있습니다.", []
            else:
                derived = True
                review.update(reasoning_id=visual_fact["reasoning_id"], source_locator=visual_fact["source_locator"])
        elif tpl == "bar_compare":
            bound, reason = bind_bar(slots, keys, fact_sheet, cutoff=cutoff)
            if bound:
                facts, _ = resolve_facts([row["fact_id"] for row in slots["items"]], fact_sheet)
                tpl, slots, derived = ("card_stack" if reason else tpl), bound, True
        elif tpl == "hook_number":
            rows, dimensions, reason = _bind_numbers([slots], keys, fact_sheet, cutoff=cutoff)
            if rows:
                row = rows[0]
                facts, _ = resolve_facts([row["fact_id"]], fact_sheet)
                slots = {
                    "chip": f"{row['label']} · {dimensions[0][1]}",
                    "number": row["value"].removesuffix(row["unit"]), "unit": row["unit"],
                    "stamp_title": row["basis_label"], "stamp_sub": row["period"],
                }
                derived = True
        elif tpl in {"vs_split", "icon_ratio"} and (tpl == "icon_ratio" or any(
            tokens_in(text) for text in _strings(slots)
        ) or any(isinstance(side, dict) and side.get("fact_id") for side in slots.values())):
            pair = ("left", "right") if tpl == "vs_split" else ("a", "b")
            rows, dimensions, reason = _bind_numbers([slots.get(key) for key in pair], keys, fact_sheet, cutoff=cutoff)
            if rows:
                facts, _ = resolve_facts([row["fact_id"] for row in rows], fact_sheet)
                if tpl == "icon_ratio" and dimensions[0] == dimensions[1] and all(r["amount"] > 0 for r in rows):
                    slots = {"icon": slots.get("icon"), **{
                        key: {"label": row["label"], "value": row["value"],
                              "sub": f"{row['period']} · {row['basis_label']}"}
                        for key, row in zip(pair, rows)
                    }}
                else:
                    reason = "motion_vs_numeric_cards" if tpl == "vs_split" else "motion_icon_numeric_cards"
                    tpl, slots = "card_stack", _number_cards(rows, dimensions)
                derived = True
        if reason in {"motion_bar_unbound", "motion_number_conflict"}:
            if reason == "motion_number_conflict":
                block_reasons.append(f"{reason}:{i}")
            tpl, slots = "text_card", {"title": "리포트 요약", "body": _FALLBACK_LABELS["motion_bar_unbound"]}
            narr = "수치의 비교 조건은 리포트 원문에서 확인할 수 있습니다."
            facts = []
        elif derived and not planned_visual and tokens_in(narr):
            narr = "대상별 수치와 비교 조건을 각각 살펴보겠습니다."
        if not narr:
            warns.append(f"motion_cut_dropped_no_grounded_narration:{i}")
            continue
        if reason:
            warns.append(f"{reason}:{i}")
        bad = number_gate(slots, facts) if tpl != "bar_compare" and not derived else []
        if bad:
            warns.append(f"motion_number_ungrounded:{i}:{','.join(bad)[:60]}")
            tpl, slots = "text_card", _fallback_slots(narr)
        if tpl == "icon_ratio" and not _icon_counts(slots, config.MOTION_MAX_ICONS):
            warns.append(f"motion_icon_ratio_without_values:{i}")
            tpl, slots = "text_card", _fallback_slots(narr)
        all_facts += facts
        cue_words = [str(w) for w in (m.get("cue_words") or []) if str(w).strip()]
        lost = [w for w in cue_words if w not in narr]
        if lost:
            warns.append(f"motion_cue_not_in_narration:{i}:{','.join(lost)[:40]}")
        cue_words = [w for w in cue_words if w in narr][:TEMPLATE_CUES.get(tpl, 2)]
        cuts.append({
            "cut_no": len(cuts) + 1, "scene_kind": "motion_graphic",
            "narration_ko": narr, "narration_en": str(c.get("narration_en") or ""),
            "estimated_sec": int(c.get("estimated_sec") or config.CUT_MIN_SEC),
            "answers_ko": str(c.get("answers_ko") or ""), "staging_ko": f"[모션] {tpl}",
            # 승인 화면 '화면' 칸(SequenceEditor KoBox)이 이 글을 보여준다 — 영상에 나갈 글자·숫자를 승인 전에 본다.
            "visual_prompt": "", "visual_prompt_ko": (
                f"[대체 사유] {_FALLBACK_LABELS[reason]} " if reason else ""
            ) + screen_summary(tpl, slots),
            "novelty_event": str(c.get("novelty_event") or ""),
            "style_anchor_ref": "", "effects": [], "transition": "cut", "bgm_cue": "",
            "source_facts": keys, "render_notes": str(c.get("render_notes") or ""),
            "motion_source": "still",
            "motion": {"template": tpl, "slots": slots, "cue_words": cue_words,
                       "source": (source_line([visual_fact], visual_fact["attribution"]) if visual_fact
                                  else source_line(facts, broker))},
            **({"motion_review": review} if review else {}),
        })
    # 상단 제목 띠는 영상 내내 떠 있다 — 숫자 검문을 거친다(독립 검사: '999조 시장' 통과).
    #   근거는 모든 컷이 가리킨 사실의 합. 어긋난 숫자 토큰은 지우고 경고한다.
    title = [_scrub_title(str(x), all_facts, warns) for x in (header_in.get("title_lines") or []) if str(x).strip()][:2]
    title = [t for t in title if t]
    hook = _scrub_title(str(header_in.get("hook_ko") or ""), all_facts, warns)
    header = {
        "aspect_ratio": "9:16",
        "hook_ko": hook or (title[0] if title else ""),
        "hook_en": str(header_in.get("hook_en") or ""),
        "title_lines": title or [hook or "오늘의 리포트"],
        "cta_ko": str(header_in.get("cta_ko") or ""), "cta_en": str(header_in.get("cta_en") or ""),
        "total_estimated_sec": int(sum(c["estimated_sec"] for c in cuts)),
        "version_type": config.MOTION_VERSION, "broker": broker,
        "mode_warnings": sorted(set(warns)), "block_reasons": block_reasons, "approval_blocked": bool(block_reasons),
        # 발주 확인 모달(web/lib/orderCost.ts)이 읽는 자리 — 그림·영상 생성이 없으니 0원.
        "cost_plan": {"estimated_total_generation_cost_usd": 0.0, "unique_asset_count": 0,
                      "video_clip_count": 0, "video_generated_sec": 0},
    }
    if not cuts:
        block_reasons.append("motion_no_cuts")
        header["approval_blocked"] = True
    header["motion_validation"] = validation_digest(header, cuts, fact_sheet, financial_reasoning)
    return {"version_type": config.MOTION_VERSION, "header": header, "cuts": cuts}


def validation_digest(header: dict, cuts: list, fact_sheet: dict | None,
                      financial_reasoning: dict | None = None) -> str:
    """Fingerprint the checked render input. Keep in sync with web/lib/reportMotionGate.ts."""
    def encode(value: Any) -> Any:
        if isinstance(value, dict):
            return ["object", [[key, encode(value[key])] for key in sorted(value)]]
        if isinstance(value, list):
            return ["array", [encode(item) for item in value]]
        if type(value) in (int, float):
            return ["number", struct.pack(">d", value or 0).hex()]
        return value

    data = ["report-motion-v5", header.get("title_lines"), header.get("broker"),
            header.get("block_reasons"), cuts, fact_sheet]
    if any("motion_review" in cut for cut in cuts if isinstance(cut, dict)):
        data[0] = "report-motion-v5-m2"
        data.append(financial_reasoning)
    wire = json.dumps(encode(data), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(wire).hexdigest()


def validate_saved_motion(directive: dict, fact_sheet: dict | None,
                          financial_reasoning: dict | None = None) -> None:
    header, cuts = directive.get("header") or {}, directive.get("cuts")
    if (not isinstance(fact_sheet, dict) or not cuts or header.get("block_reasons")
            or header.get("motion_validation") != validation_digest(header, cuts, fact_sheet, financial_reasoning)):
        raise ValueError("motion_validation_stale_or_blocked")


def dumps(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False, indent=1)
