"""모션그래픽 지시서 — 정규화 · 숫자 검문 · 쪽수 확인.

공용 정규화(directive.normalize_directive)를 쓰지 않는다. 그쪽은 그림 버전용 게이트(화면 계약·
시퀀스·visual_prompt)를 돌리고 미허용 버전을 기본 버전으로 갈아치운다. motion 은 그림을
그리지 않으므로 여기서 **같은 저장 모양**(version_type·header·cuts)만 맞춘다.

★ 숫자 검문(코덱스 계획 리뷰 반영): 칸에 들어간 숫자는 그 컷 `source_facts` 가 가리키는 사실
  문장 안에 **단위째**("74.5조", "2.2배") 있어야 한다. 하나라도 어긋나면 그 컷을 숫자 없는
  설명 카드(text_card)로 바꾸고 경고를 남긴다 — 차단하지 않는다(fail-open, 기존 원칙).
★ 출처 줄(자료: 증권사 pN)은 LLM 이 쓰지 않는다. 가리킨 사실의 `source_page` 로 코드가 만든다
  — 지어낸 쪽수 금지(CLAUDE.md).
★ 하나 박사 대화형(form="haru", docs/plans/2026-12-05-template-engine-dialogue-default.md): 컷은 대사
  줄(lines)이고 검문은 **한 줄 단위**다. 헤더에 form·cover(표지=섬네일) 칸이 더 붙는다.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .. import config
from . import templates

# 템플릿별 큐 낱말 개수(애니메이션이 터지는 순간 수). 모자라면 고르게 나눈 시각으로 채운다.
TEMPLATE_CUES: dict[str, int] = {
    "hook_number": 2, "bar_compare": 2, "vs_split": 2, "icon_ratio": 3, "card_stack": 5,
    "strike_vs_fact": 2, "flow_chain": 2, "cycle3": 5, "scale_tilt": 1, "stamp_card": 2, "text_card": 1,
    "diverging_bar": 5, "coin_grid": 2, "follow_end": 2,
}

# 숫자 토큰 = 부호 + 숫자 + 붙은 단위. **토큰째 정확히** 대조한다(코덱스 코드 리뷰: 부분문자열 비교는
# 근거 "15조"에 화면 "5조", 근거 "-15.9%"에 화면 "15.9%"를 통과시켰다). "20~30%" 는 20 과 30% 로 나뉜다.
# 단위는 긴 것부터(조원 > 조). 앞에 숫자·소수점이 붙어 있으면 토큰 중간이라 잡지 않는다.
_UNITS = ("%p", "%", "bp", "배", "십억원", "십억", "조원", "조", "억원", "억", "만원", "만km", "만명", "만대", "만", "천억원", "천억",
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
_PERIOD_HEAD_RE = re.compile(r"\d[QHqh]$")   # '3Q26'·'1H21' 의 뒤 두 자리 바로 앞
# 분기·반기에서 **실제 연도**('2026년')로 끝나는 기간 범위의 연결 기호. 금액 앞 음수('3Q26 - 224조')는 안 잡는다.
_PERIOD_TO_YEAR_RE = re.compile(r"(\d[QHqh](?:\d{4}|\d{2}))\s*[-–−~∼]\s*(?=(?:19|20)\d{2}\s*년)")
_WON_UNIT = {"십억원": "십억", "조원": "조", "억원": "억", "만원": "만", "천억원": "천억", "천원": "천"}


def _korean_amounts(text: str, explicit: bool = False) -> str:
    """말로 쓴 금액을 Fact Sheet 표기로 맞춘다: '1조 1천억' → '1.1조', '2027~2028년' → '2027년 2028년'."""
    t = re.sub(r"(\d)\s*(?:%|％|퍼센트)\s*포인트", r"\1%p", str(text or ""))  # 15%p ≠ 15%
    t = _PERIOD_TO_YEAR_RE.sub(r"\1 ", t)   # '4Q25 - 2026년' 의 끝 연도는 음수도, '25년' 으로 번질 범위도 아니다
    t = re.sub(r"(\d)\s*(?:％|퍼센트)", r"\1%", t)  # 전각·말로 쓴 % 도 같은 토큰
    # 정수부는 천 단위 쉼표 묶음째 먹는다 — '1,000조 5000억' 이 '000조' 만 잡혀 '-1,0.5조' 로 읽혔다(코덱스 F4).
    t = re.sub(r"(\d+(?:,\d{3})*)\s*조\s*(\d)\s*천\s*억", lambda m: f"{m.group(1).replace(',', '')}.{m.group(2)}조", t)
    t = re.sub(r"(\d+(?:,\d{3})*)\s*조\s*(\d{1,4}|\d,\d{3})\s*억",
               lambda m: f"{int(m.group(1).replace(',', '')) + int(m.group(2).replace(',', '')) / 10000:g}조", t)

    def spread(m: re.Match) -> str:
        if explicit and "-" in m.group(0) and _PERIOD_HEAD_RE.search(m.string, 0, m.start()):
            return m.group(0)   # '3Q26 - 224조' 는 범위가 아니라 부호다
        return f"{m.group(1)}{m.group(3)} {m.group(2)}{m.group(3)}"

    return _RANGE_RE.sub(spread, t)


# 목록에 없는 단위: 바로 붙은 한글 한 글자('곳'·'위'·'차') 또는 영문 1~4자('GWh'·'E').
_TAIL_RE = re.compile(r"[가-힣]|[A-Za-z]{1,4}")
# 말에서 숫자 뒤에 흔히 붙는 조사 — 단위로 보지 않는다.
_PARTICLES = frozenset("은는이가을를에의도와과로만")


def token_spans(text: str, explicit: bool = False) -> tuple[str, list[tuple[int, int, tuple[str, str, str]]]]:
    """(정규화한 글, [(시작, 끝, (부호, 숫자, 단위))]). **화면 칸·나레이션·근거가 같은 규칙**으로 나뉜다 —
    한쪽만 미등록 단위를 잡으면 근거와 똑같은 글자('12곳')도 어긋났다(독립 재검사 ⚠️1).
    '+' 는 부호 없음(+18.0% = 18.0%), '−' 는 '-'. '조원'·'억원' 은 '조'·'억'('100조 원' = '100조원')."""
    src = _korean_amounts(text, explicit)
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
_NON_VALUE_KEYS = frozenset({"fact_id", "scope", "interpretation", "source_page", "period", "chart", "validation",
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
            arr = nfs if name in ("numbers", "number_facts") else fs.get(name)
            if isinstance(arr, list) and 0 <= idx < len(arr):
                found.append(arr[idx]); continue
        elif key in fs and key != "number_facts":
            found.append(fs[key]); continue
        missing.append(key)
    return found, missing


def source_line(facts: list[Any], broker: str) -> str:
    pages = sorted({int(f["source_page"]) for f in facts
                    if isinstance(f, dict) and isinstance(f.get("source_page"), (int, float))
                    and not isinstance(f.get("source_page"), bool)})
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


# 대화형 대사·표지 글: 부호를 **글에 적은** 숫자('-100조'·'+5%')만 부호까지 대조한다. 부호 없는 크기
#   ('외국인은 224조 던졌다')는 방향을 낱말로 말하는 것이라 통과(독립 리뷰 F2: '-100조 순매도' 통과).
EXPLICIT_SIGN = "explicit"
# 화면 칸(막대 값 포함): 근거의 부호 표기(▼·△·(-)·띄어 쓴 -)도 읽고, 부호 없는 칸 값은 양수로 보아 늘 근거 부호와 대조한다.
SIGNED = "signed"


def _sign_mark(src: str, spans: list, i: int) -> tuple[int, str] | None:
    """i번째 숫자 앞에 떨어져 있거나 기호로 적은 부호 → (표기 시작, 부호). 없으면 None."""
    a, _, tok = spans[i]
    head = src[:a].rstrip()
    for mark, sign in config.MOTION_SIGN_MARKS.items():
        if head.endswith(mark):
            start = len(head) - len(mark)
            # 붙은 하이픈('A-1')은 숫자 토큰이 이미 품는다 — 여기 걸리는 홑부호는 띄어 쓴 것이다.
            # 같은 종류(단위가 같거나 앞이 무단위) 숫자 사이의 하이픈은 범위다('3% - 5%', '2025년 - 2026년').
            # 기간('3Q26') 뒤는 또 기간일 때만 범위다. '+'·괄호·기호는 늘 부호다.
            prev = spans[i - 1] if i else None
            if mark in ("-", "−") and prev and prev[1] == len(src[:start].rstrip()):
                if _PERIOD_HEAD_RE.search(src, 0, prev[0]):
                    if tok[2].upper() in ("Q", "H"):
                        return None
                elif prev[2][2] in ("", tok[2]):
                    return None
            return start, sign
    return None


def _signed_spans(text: str, explicit: bool) -> tuple[str, list[tuple[int, int, tuple[str, str, str], tuple[str, str, str], bool]]]:
    """(정규화한 글, [(지울 시작, 끝, 원래 토큰, 대조할 토큰, 부호를 적었나)]). explicit 이 아니면 부호 표기를 안 읽는다."""
    src, spans = token_spans(text, explicit)
    out = []
    for i, (a, b, t) in enumerate(spans):
        start, want, written = a, t, explicit and src[a] in "+-−"
        if explicit and not written and (found := _sign_mark(src, spans, i)):
            start, want, written = found[0], (found[1], t[1], t[2]), True   # 지울 땐 '▼' 까지
        out.append((start, b, t, want, written))
    return src, out


def signed_value(text: Any) -> float | None:
    """막대 길이용 값 — 검문과 **같은 읽기**: 말 금액 환산('-1조 5000억' = -1.5조)·적은 부호(▼·띄어 쓴 -·(-))까지.
    templates 의 막대가 이 값만 쓴다(검문이 본 숫자와 그림이 다르면 방향·크기가 뒤집힌다)."""
    _, spans = _signed_spans(str(text or ""), True)
    if not spans:
        return None
    sign, num, _unit = spans[0][3]
    try:
        return -float(num) if sign == "-" else float(num)
    except ValueError:
        return None


def _bad_spans(text: str, facts: list[Any], strict_sign: bool | str) -> tuple[str, list[tuple[int, int, str]]]:
    """(정규화한 글, 근거에 없는 숫자의 [(시작, 끝, 토큰 글자)]). 근거도 글과 같은 부호 규칙으로 읽는다."""
    explicit = strict_sign in (EXPLICIT_SIGN, SIGNED)
    pool = {x[3] for f in facts for s in _fact_texts(f) for x in _signed_spans(s, explicit)[1]}
    src, spans = _signed_spans(text, explicit)
    return src, [(a, b, "".join(t)) for a, b, t, want, written in spans
                 if not _ok(want, pool, strict_sign is True or strict_sign == SIGNED or written)]


def number_gate(slots: Any, facts: list[Any], strict_sign: bool | str = True) -> list[str]:
    """칸(또는 문장) 숫자 중 근거 사실에 (부호·숫자·단위)째 없는 것들(빈 목록이면 통과).
    ★ 토큰 정확 대조 — 근거 '15조' 에 화면 '5조' 는 통과하지 못한다(코덱스 코드 리뷰).
    strict_sign: True=화면 숫자(늘 부호 대조) · SIGNED=화면 숫자 + 근거의 부호 기호까지 읽기 · False=말(부호 안 봄) · EXPLICIT_SIGN=적은 부호만 대조."""
    return sorted({tok for s in _strings(_joined(slots)) for _, _, tok in _bad_spans(s, facts, strict_sign)[1]})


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


def _bar_units_match(slots: dict) -> bool:
    """막대는 **모든 칸에 숫자 하나·단위 있는 값**이 있고 단위가 같아야 높이를 잰다(조 vs % 를 한 축에 세우면 거짓 그림).
    ★ 값 없이 상대 높이(rel)만 주는 막대는 받지 않는다 — 단위 없는 숫자는 근거의 아무 숫자와나 맞아
      검문이 무력했다(독립 검사: 근거 쪽수·검증 횟수로 rel 3·9 통과).
    ★ 숫자 토큰이 둘 이상('20~30%')이면 막대는 앞 숫자로만 그려져 범위가 거짓이 된다 — 받지 않는다.
      ('1,000조 5000억' 은 말 금액 환산으로 한 토큰이다.)"""
    items = [i for i in (slots.get("items") or []) if isinstance(i, dict)]
    toks = [tokens_in(str(i.get("value") or "")) for i in items]
    if not items or any(len(t) != 1 or not t[0][1] or not t[0][2] for t in toks):
        return False
    for i in items:
        i.pop("rel", None)
    return len({t[0][2] for t in toks}) == 1


def _fact_directions(fact: Any) -> dict[tuple[str, str], set[str]]:
    """사실 **하나** 안의 (숫자, 단위) → 방향 집합('-' 음수, '' 양수). 같은 숫자·단위가 부호 기호(▼·△·(-)·-)로 적힌 문구가
    있으면 그것이 이 사실의 방향이다 — 부호 없는 구조화 value(224)·단위가 반대 방향을 되살리지 못한다(독립 리뷰 F1)."""
    written: dict[tuple[str, str], set[str]] = {}
    plain: dict[tuple[str, str], set[str]] = {}
    for s in _fact_texts(fact):
        for *_, (sign, num, unit), is_written in _signed_spans(s, True)[1]:
            (written if is_written else plain).setdefault((num, unit), set()).add("-" if sign == "-" else "")
    return {**plain, **written}


def _bar_directions_ok(slots: dict, facts: list[Any]) -> bool:
    """막대 값마다 방향(부호 없으면 양수)이 **같은 사실 하나** 안의 같은 숫자·단위 방향과 맞아야 한다(별개 사실의 양수는 별개)."""
    dirs = [_fact_directions(f) for f in facts]
    for i in slots.get("items") or []:
        spans = _signed_spans(str(i.get("value") or ""), True)[1] if isinstance(i, dict) else []
        if not spans:
            return False
        sign, num, unit = spans[0][3]
        if not any(("-" if sign == "-" else "") in d.get((num, unit), ()) for d in dirs):
            return False
    return True


def _coin_percent(slots: dict) -> bool:
    """coin_grid 는 0~100% 값 하나가 있어야 칸을 칠한다(%p·다른 단위·음수 불가). LLM 의 count 는 버린다."""
    toks = tokens_in(str(slots.get("value") or ""))
    slots.pop("count", None)
    return len(toks) == 1 and toks[0][0] == "" and toks[0][2] == "%" and templates.coin_count(slots.get("value")) > 0


def _scrub_title(text: str, facts: list[Any], warns: list[str], strict_sign: bool | str = True,
                 code: str = "motion_title_number_dropped") -> str:
    """근거 없는 숫자 토큰을 **그 자리(단위 포함)째** 지운다(재검사 ❌B: 미등록 단위가 남았다)."""
    src, bad = _bad_spans(text, facts, strict_sign)
    if not bad:
        return text.strip()
    warns.append(f"{code}:{','.join(sorted({tok for _, _, tok in bad}))[:40]}")
    for a, b, _ in reversed(bad):   # 위치별 — '▲100조 · ▼100조' 에서 틀린 쪽만 지운다
        src = src[:a] + src[b:]
    return re.sub(r"\s{2,}", " ", src).strip(" ,·")


# ── 하나 박사 대화형 ─────────────────────────────────────────
SPEAKERS = ("host", "guest")   # 하나 박사 · 궁금이


def is_haru(directive: dict | None) -> bool:
    """형태 판별은 이 한 곳. 값은 호출자 인자(form)가 header.form 에 기록한 것뿐이다."""
    return ((directive or {}).get("header") or {}).get("form") == config.MOTION_FORM_HARU


def _dialogue_lines(raw: Any, facts: list[Any], i: int, warns: list[str]) -> list[dict[str, str]]:
    """대사를 **한 줄 단위**로 검문한다. 근거 없는 숫자가 든 줄은 통째로 뺀다(문장 부분삭제를 섞지 않는다)."""
    out: list[dict[str, str]] = []
    for ln in raw if isinstance(raw, list) else []:
        ln = ln if isinstance(ln, dict) else {}
        who, text = str(ln.get("who") or "").strip(), str(ln.get("text") or "").strip()
        if not text:
            warns.append(f"motion_line_empty:{i}")
        elif who not in SPEAKERS:
            warns.append(f"motion_line_bad_speaker:{i}:{who[:20]}")
        elif bad := number_gate(text, facts, strict_sign=EXPLICIT_SIGN):
            warns.append(f"motion_line_number_dropped:{i}:{','.join(bad)[:60]}")
        else:
            out.append({"who": who, "text": text})
    return out


def _graph_value(fact: dict) -> str:
    """그래프 사실의 값 → 단위 포함 글자('55187십억원'). 값·단위가 없으면 ""."""
    try:
        num, unit = float(fact["value"]), str(fact.get("unit") or "").strip()
    except (KeyError, TypeError, ValueError):
        return ""
    return f"{int(num) if num.is_integer() else num}{unit}" if unit else ""


def _series_fact(item: dict, graph: list[dict]) -> dict | None:
    """차트 한 칸 → 그 칸의 그래프 사실. fact_id(또는 값)가 그래프 사실 하나와 값·단위째 맞고, 라벨이 그 사실의
    period 와 같아야 한다. 못 찾거나 둘 이상이면 None."""
    label = str(item.get("label") or "").strip()
    ref = str(item.get("fact_id") or item.get("value") or "").strip()
    toks = tokens_in(str(item.get("value") or ""))
    cands = [f for f in graph if _graph_value(f) and str(f.get("period") or "").strip() == label
             and (str(f.get("fact_id") or "") == ref or (len(toks) == 1 and toks == tokens_in(_graph_value(f))))]
    return cands[0] if label and len(cands) == 1 else None


def _cover_chart(raw: Any, facts: list[Any], fact_sheet: dict | None,
                 warns: list[str]) -> tuple[dict | None, list[Any]]:
    """표지 차트. **근거는 그래프 사실(number_facts 의 `chart`=그래프 id)뿐** — 본문 숫자('개인 +100조')가
    막대가 되면 안 된다(독립 리뷰 F1). 한 차트 = 한 그래프 id, **전부 아니면 없음**.
    그중에서도 **원문 대조를 통과한 값만** 쓴다(report_evidence.validate_fact) — 판정이 없으면(엣지 폴백 산출물) 못 쓴다.
    그래프 표시 사실이 없는 Fact Sheet 는 경고 없이 chart=None. 반환: (차트, 쓴 그래프 사실)."""
    if not isinstance(raw, dict):
        return None, []
    nfs = (fact_sheet or {}).get("number_facts") or []
    marked = [f for f in nfs if isinstance(f, dict) and str(f.get("chart") or "").strip()]
    if not marked:
        return None, []
    graph = [f for f in marked if (f.get("validation") or {}).get("number_match") is True
             and f["validation"].get("quote_supports_claim") is True]
    items = raw.get("series") if isinstance(raw.get("series"), list) else []
    series, used = [], []
    for it in items:
        it = it if isinstance(it, dict) else {}
        fact = _series_fact(it, graph)
        if not fact or fact in used:
            warns.append(f"motion_cover_chart_dropped:{(str(it.get('label') or '') or '?')[:20]}")
            return None, []
        used.append(fact)
        series.append({"label": str(fact["period"]).strip(), "value": _graph_value(fact)})
    if len(series) < 2 or len({str(f["chart"]).strip() for f in used}) != 1 \
            or len({tokens_in(x["value"])[0][2] for x in series}) != 1:
        warns.append("motion_cover_chart_dropped:series")
        return None, []
    pool = facts + used
    mark = {}
    for key in ("callout", "badge"):
        text = str(raw.get(key) or "").strip()
        if bad := number_gate(text, pool):
            warns.append(f"motion_cover_number_dropped:{key}:{','.join(bad)[:40]}")
            text = ""   # 숫자만 지우면 '→'·'+' 찌꺼기가 남는다 — 칸째 비운다
        mark[key] = text
    hi = raw.get("highlight")
    return {
        "kind": raw.get("kind") if raw.get("kind") in ("bar", "line") else "bar",
        "title": _scrub_title(str(raw.get("title") or ""), pool, warns, EXPLICIT_SIGN,
                              "motion_cover_number_dropped:chart_title"),
        "series": series,
        "highlight": hi if type(hi) is int and 0 <= hi < len(series) else len(series) - 1,
        **mark,
    }, used


def _cover(raw: Any, fact_sheet: dict | None, broker: str, title_fallback: list[str],
           warns: list[str]) -> dict | None:
    """표지(첫 화면=섬네일) 칸. 숫자는 본편과 같은 검문, 쪽수 줄은 코드가 만든다."""
    if not isinstance(raw, dict):
        warns.append("motion_cover_missing")
        return None
    keys = [str(k) for k in (raw.get("source_facts") or []) if str(k).strip()]
    facts, missing = resolve_facts(keys, fact_sheet)
    if missing:
        warns.append(f"motion_fact_key_unresolved:cover:{','.join(missing)[:60]}")
    chart, used = _cover_chart(raw.get("chart"), facts, fact_sheet, warns)
    pool = facts + [f for f in used if f not in facts]

    def clean(field: str, text: Any) -> str:
        return _scrub_title(str(text or ""), pool, warns, EXPLICIT_SIGN, f"motion_cover_number_dropped:{field}")

    lines = raw.get("title_lines") if isinstance(raw.get("title_lines"), list) else []
    title = [t for t in (clean("title_lines", x) for x in lines) if t][:2]
    return {"tag": clean("tag", raw.get("tag")), "title_lines": title or title_fallback,
            "subtitle": clean("subtitle", raw.get("subtitle")), "chart": chart,
            "sticker": clean("sticker", raw.get("sticker")), "source_facts": keys,
            "source": source_line(pool, broker)}


TEMPLATE_LABEL_KO: dict[str, str] = {
    "hook_number": "큰 숫자", "bar_compare": "막대 비교", "vs_split": "좌우 비교", "icon_ratio": "아이콘 비율",
    "card_stack": "카드 목록", "strike_vs_fact": "오해→실제", "flow_chain": "흐름도", "cycle3": "순환 고리",
    "scale_tilt": "저울", "stamp_card": "도장 카드", "text_card": "설명 카드",
    "diverging_bar": "양방향 막대", "coin_grid": "동전 비율", "follow_end": "좋아요·팔로우",
}


def screen_summary(tpl: str, slots: dict) -> str:
    """승인 화면용 한 줄: [템플릿] 화면에 찍힐 글자들."""
    words = [s for s in _strings(slots) if s.strip()]
    return f"[{TEMPLATE_LABEL_KO.get(tpl, tpl)}] " + " · ".join(words)[:200]


def normalize_motion_directive(obj: dict, fact_sheet: dict | None, broker: str = "",
                               form: str | None = None) -> dict[str, Any]:
    """LLM 출력 → 저장 모양 지시서. 경고는 header.mode_warnings(승인 화면이 이미 보는 자리).
    form 은 호출자가 정한다(None = 일반 설명형, config.MOTION_FORM_HARU = 대화형) — LLM 출력에서 읽지 않는다."""
    if form not in (None, config.MOTION_FORM_HARU):
        raise ValueError(f"알 수 없는 모션 형태: {form!r}")
    haru = form == config.MOTION_FORM_HARU
    version = config.HARU_VERSION if haru else config.MOTION_VERSION   # 상태 화면이 이 키로 지시서를 찾는다
    header_in = obj.get("header") if isinstance(obj.get("header"), dict) else {}
    warns: list[str] = []
    cuts: list[dict[str, Any]] = []
    all_facts: list[Any] = []
    raw = [c for c in (obj.get("cuts") or []) if isinstance(c, dict)]
    if len(raw) > config.MOTION_MAX_CUTS:
        warns.append(f"motion_cuts_trimmed:{len(raw)}")
        raw = raw[:config.MOTION_MAX_CUTS]
    if len(raw) < config.MOTION_MIN_CUTS:
        warns.append(f"motion_too_few_cuts:{len(raw)}")
    for i, c in enumerate(raw, 1):
        m = c.get("motion") if isinstance(c.get("motion"), dict) else {}
        tpl = str(m.get("template") or "")
        slots = m.get("slots") if isinstance(m.get("slots"), dict) else {}
        keys = [str(k) for k in (c.get("source_facts") or []) if str(k).strip()]
        facts, missing = resolve_facts(keys, fact_sheet)
        all_facts += facts
        if missing:
            warns.append(f"motion_fact_key_unresolved:{i}:{','.join(missing)[:60]}")
        if haru:
            lines = _dialogue_lines(c.get("lines"), facts, i, warns)
            narr = " ".join(x["text"] for x in lines)   # 근거 판정·큐 낱말·승인 화면이 읽는 파생 값
            # 폴백 카드는 하나 박사 말로 만든다 — 궁금이의 오해가 '리포트 요약'이 되면 안 된다.
            said = " ".join(x["text"] for x in lines if x["who"] == "host")
            if lines and not said:
                # 하나 박사 줄이 다 빠져도 근거 있는 궁금이 줄은 남긴다 — 화면만 사실 없는 폴백 카드로(독립 리뷰 F3).
                warns.append(f"motion_cut_no_host_line:{i}")
                tpl, slots = "text_card", _fallback_slots(said)   # said="" → 숫자·주장 없는 카드
        else:
            narr, nbad = scrub_narration(str(c.get("narration_ko") or "").strip(), facts)
            if nbad:
                warns.append(f"motion_narration_number_dropped:{i}:{','.join(nbad)[:60]}")
            said = narr
        if not narr:
            warns.append(f"motion_cut_dropped_no_grounded_narration:{i}")
            continue
        if tpl not in templates.TEMPLATES:
            warns.append(f"motion_unknown_template:{i}:{tpl[:20]}")
            tpl, slots = "text_card", _fallback_slots(said)
        bars = ("bar_compare", "diverging_bar")
        # 막대만 근거의 부호 기호(▼·△·(-))까지 읽는다(SIGNED). 그 밖의 칸은 base 검문 그대로(hook_number '△224조' → 224조 통과).
        if bad := number_gate(slots, facts, SIGNED if tpl in bars else True):
            # 기호 부호만 어긋난 막대는 따로 남긴다. base 가 이미 걸러 온 불일치(하이픈 '-224조' 등)는 옛 코드 그대로.
            code = "motion_bar_sign_mismatch" if tpl in bars and not number_gate(slots, facts) else "motion_number_ungrounded"
            warns.append(f"{code}:{i}:{','.join(bad)[:60]}")
            tpl, slots = "text_card", _fallback_slots(said)
        if tpl == "icon_ratio" and not _icon_counts(slots, config.MOTION_MAX_ICONS):
            warns.append(f"motion_icon_ratio_without_values:{i}")
            tpl, slots = "text_card", _fallback_slots(said)
        if tpl in bars and not _bar_units_match(slots):
            warns.append(f"motion_bar_needs_same_unit_values:{i}")
            tpl, slots = "text_card", _fallback_slots(said)
        if tpl in bars and not _bar_directions_ok(slots, facts):
            warns.append(f"motion_bar_sign_mismatch:{i}:{','.join(str(x.get('value')) for x in slots.get('items') or [])[:60]}")
            tpl, slots = "text_card", _fallback_slots(said)
        if tpl == "coin_grid" and not _coin_percent(slots):
            warns.append(f"motion_coin_grid_needs_percent:{i}")
            tpl, slots = "text_card", _fallback_slots(said)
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
            "visual_prompt": "", "visual_prompt_ko": screen_summary(tpl, slots),
            "novelty_event": str(c.get("novelty_event") or ""),
            "style_anchor_ref": "", "effects": [], "transition": "cut", "bgm_cue": "",
            "source_facts": keys, "render_notes": str(c.get("render_notes") or ""),
            "motion_source": "still",
            "motion": {"template": tpl, "slots": slots, "cue_words": cue_words,
                       "source": source_line(facts, broker)},
            **({"lines": lines} if haru else {}),
        })
    # 상단 제목 띠는 영상 내내 떠 있다 — 숫자 검문을 거친다(독립 검사: '999조 시장' 통과).
    #   근거는 모든 컷이 가리킨 사실의 합. 어긋난 숫자 토큰은 지우고 경고한다.
    title = [_scrub_title(str(x), all_facts, warns) for x in (header_in.get("title_lines") or []) if str(x).strip()][:2]
    title = [t for t in title if t]
    hook = _scrub_title(str(header_in.get("hook_ko") or ""), all_facts, warns)
    cover = _cover(header_in.get("cover"), fact_sheet, broker, title, warns) if haru else None
    header = {
        "aspect_ratio": "9:16",
        "hook_ko": hook or (title[0] if title else ""),
        "hook_en": str(header_in.get("hook_en") or ""),
        "title_lines": title or [hook or "오늘의 리포트"],
        "cta_ko": str(header_in.get("cta_ko") or ""), "cta_en": str(header_in.get("cta_en") or ""),
        "total_estimated_sec": int(sum(c["estimated_sec"] for c in cuts)),
        "version_type": version, "broker": broker,
        "engine_version": config.DIRECTIVE_ENGINE_VERSION,   # 없으면 작업 화면이 늘 "옛 엔진 ⛔"으로 본다
        "mode_warnings": sorted(set(warns)), "block_reasons": [], "approval_blocked": False,
        # 발주 확인 모달(web/lib/orderCost.ts)이 읽는 자리 — 그림·영상 생성이 없으니 0원.
        "cost_plan": {"estimated_total_generation_cost_usd": 0.0, "unique_asset_count": 0,
                      "video_clip_count": 0, "video_generated_sec": 0},
    }
    if haru:
        header.update(form=form, cover=cover)
    if not cuts:
        header["block_reasons"] = ["motion_no_cuts"]
        header["approval_blocked"] = True
    return {"version_type": version, "header": header, "cuts": cuts}


def dumps(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False, indent=1)
