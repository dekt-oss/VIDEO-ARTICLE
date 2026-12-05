"""모션그래픽 지시서 생성 — LLM 은 컷마다 **템플릿 하나를 고르고 칸만 채운다**.

자유 HTML 을 쓰게 하지 않는 이유: 화면이 깨지고(겹침·잘림), 숫자를 지어낼 자리가 생긴다.
칸 숫자는 schema.number_gate 가 Fact Sheet 와 대조하고, 출처 쪽수는 코드가 만든다.
"""

from __future__ import annotations

import json
from typing import Any

from .. import config
from ..llm import call_json
from ..util import log
from . import schema

# 두 형태(일반 설명형·대화형)가 같이 쓰는 사실·컴플라이언스 규칙과 템플릿 표 — 고치면 둘 다 바뀐다.
FACT_RULES = f"""- 화면 글자(slots)와 나레이션의 수치·주장은 **Fact Sheet 에 있는 것만**. 새 숫자·계산값 금지.
- 칸에 숫자를 쓰면 **단위째** Fact Sheet 문장과 같게("74.5조", "2.2배", "-15.9%"). 반올림·환산 금지.
- 각 컷 source_facts 에 근거 키를 적는다: number_facts 의 fact_id, 또는 "what[0]"·"basis[1]"·"risks[0]"·"opinion".
- 전망·추정은 "(전망)"·"추정"을 칸이나 나레이션에 남긴다. 실적처럼 단정하지 마라.
- 출처 쪽수는 쓰지 마라(코드가 Fact Sheet 에서 붙인다). 끝 출처 카드·면책 컷도 만들지 마라(코드가 고정으로 붙인다).
- [컴플라이언스] 매수·매도 권유, 목표가로 수익률 계산, 단정적 예측 금지. 증권사 판단은 "리포트는 ~로 본다"로 귀속."""

TEMPLATE_SPEC = f"""[템플릿] (cue 개수 · slots)
- hook_number (2: 숫자 등장, 도장): {{"chip","number","unit","stamp_title","stamp_sub"}}  큰 숫자 + 도장
- bar_compare (2: 막대, 배지): {{"title","subtitle","items":[{{"label","value"}}…2~4],"highlight":<강조 index>,"badge"}}
    **모든 막대에 같은 단위의 value 가 있어야 한다**(그 숫자로 높이를 잰다). 값이 없는 비교는 card_stack·vs_split 을 써라
- vs_split (2: 왼쪽, 오른쪽): {{"title","left":{{"label","value","sub"}},"right":{{…}}}}
- icon_ratio (3: A, B, 배지): {{"icon":"person|car|coin","a":{{"label","sub","count","value"}},"b":{{…}},"badge"}}  count 는 1~{config.MOTION_MAX_ICONS}, 비율이 맞게
- card_stack (카드 수+1): {{"title","items":["…"2~4],"note"}}
- strike_vs_fact (2: 오해, 실제): {{"chip","wrong","right","wrong_label","right_label"}}
- flow_chain (2: 사슬, 태그): {{"title","steps":["…"2~4],"tag"}}
- cycle3 (5: 노드1·2·3, 가운데, 칩): {{"nodes":["…"×3],"center","center_sub","chips":["…"0~4]}}
- scale_tilt (1: 기울기): {{"chip","left","right"}}  기준이 left→right 로 옮겨감
- stamp_card (2: 도장, 카드): {{"headline","stamp","stamp_sub","card_title","card_body"}}
- text_card (1): {{"title","body"}}  위 어느 것도 안 맞을 때만
칸 글자는 짧게(한 칸 2~14자, card_body 30자 이내)."""

MOTION_SYSTEM = f"""너는 증권사 리포트를 1분 안팎 세로 쇼츠로 옮기는 모션그래픽 연출가다. 입력은 대본(script_md)과
Fact Sheet 다. 한국어 영상만 만든다(영어 칸 불필요). 컷마다 아래 [템플릿] 중 하나를 고르고 칸(slots)만 채운 지시서를 JSON 으로만 출력한다.

★ 사실 규칙(어기면 그 컷은 코드가 숫자 없는 카드로 바꾼다):
{FACT_RULES}

★ 연출 규칙:
- 컷 {config.MOTION_MIN_CUTS}~{config.MOTION_MAX_CUTS}개, 전체 나레이션 45~70초. 한 컷 = 한 메시지.
- 1컷은 호기심을 거는 질문/반전. 마지막 컷은 "다만 ~" 처럼 한계·리스크로 균형.
- 나레이션은 말하듯 쉬운 구어체. 한 컷에 소리로 읽는 숫자는 1~2개.
- cue_words: 그 컷 narration_ko 안에 **그대로 있는 낱말**(띄어쓰기까지 같게). 애니메이션이 그 낱말이 들릴 때 터진다.
  템플릿마다 순서대로 필요한 개수만큼.
- 같은 템플릿을 연달아 쓰지 마라. 숫자 비교가 없는 컷에 bar_compare 를 쓰지 마라.

{TEMPLATE_SPEC}

[출력] JSON only:
{{"header": {{"title_lines": ["<상단 제목 1줄(14자 내)>", "<2줄, 핵심 질문(14자 내)>"], "hook_ko": "<한 줄 제목>"}},
  "cuts": [{{"narration_ko": "<한국어>", "estimated_sec": <int>,
             "source_facts": ["<키>"], "novelty_event": "<새 정보 한 구절>",
             "motion": {{"template": "<이름>", "cue_words": ["<낱말>"], "slots": {{…}}}}}}]}}"""


HARU_SYSTEM = f"""너는 증권사 리포트를 1분 안팎 세로 쇼츠로 옮기는 모션그래픽 연출가다. 형태는 **하나 박사 대화형**:
하나 박사(host)와 궁금이(guest)가 주고받으며 쉽게 풀어 간다. 입력은 대본(script_md)과 Fact Sheet 다. 한국어 영상만
만든다. 컷마다 대사 줄(lines)을 쓰고 아래 [템플릿] 중 하나를 골라 칸(slots)만 채운 지시서를 JSON 으로만 출력한다.
아래 규칙의 '나레이션'은 대사(lines.text)를 말한다.

★ 사실 규칙(어기면 그 대사 줄은 코드가 빼고, 칸 숫자가 어긋난 컷은 숫자 없는 카드로 바꾼다):
{FACT_RULES}

★ 대사 규칙:
- who 는 "host"(하나 박사) 또는 "guest"(궁금이)만.
- 궁금이는 **시청자가 할 법한 질문·오해**를 말한다. 숫자·주장은 **하나 박사가** 말한다(궁금이 줄의 숫자도 검문한다).
- 반말 친구 톤. 말하듯 짧고 쉽게. 어려운 용어는 하나 박사가 바로 풀어 준다.
- 컷마다 하나 박사 줄이 1개 이상 있어야 한다(질문만 남은 컷은 화면이 숫자 없는 설명 카드로 바뀐다).
- 끝 컷은 하나 박사의 채널 멘트(좋아요·팔로우 부탁).
- "투자 권유 아님"은 **대사에 넣지 마라** — 화면 스티커·설명란에 적는다.

★ 연출 규칙:
- 컷 {config.MOTION_MIN_CUTS}~{config.MOTION_MAX_CUTS}개, 전체 대사 1분 안팎. 한 컷 = 한 메시지, 대사 1~3줄.
- 1컷은 궁금이의 오해·질문 → 하나 박사의 반전으로 호기심을 건다. 채널 멘트 앞 컷에서 한계·리스크로 균형.
- cue_words: 그 컷 대사 안에 **그대로 있는 낱말**(띄어쓰기까지 같게). 템플릿마다 순서대로 필요한 개수만큼.
- 같은 템플릿을 연달아 쓰지 마라. 숫자 비교가 없는 컷에 bar_compare 를 쓰지 마라.

★ 표지(header.cover — 영상 첫 화면이자 섬네일):
- title_lines 2줄은 "A인데 B했다" 갈등형, subtitle 은 질문. 어그로여도 **사실과 어긋나면 안 된다**.
- chart: 리포트 그래프 값 그대로 — number_facts 중 "chart"(그래프 id) 표시가 있는 사실만, 한 차트는 한 그래프만.
  series 의 label 은 그 사실의 "period", value 는 그 사실의 값+단위이거나 value 대신 그 "fact_id".
  그래프 표시 사실이 없으면 chart 는 null. callout·badge·sticker 는 리포트 본문 표현만.
- source_facts 에 표지의 모든 숫자 근거 키를 적는다.

{TEMPLATE_SPEC}

[출력] JSON only:
{{"header": {{"title_lines": ["<상단 제목 1줄(14자 내)>", "<2줄, 핵심 질문(14자 내)>"], "hook_ko": "<한 줄 제목>",
             "cover": {{"tag": "<빨간 태그>", "title_lines": ["<1줄>", "<2줄>"], "subtitle": "<질문>",
                       "chart": {{"kind": "bar|line", "title": "<차트 이름>", "series": [{{"label": "<기간>", "value": "<값+단위>"}}],
                                 "highlight": <강조 index>, "callout": "<강조 값>", "badge": "<증감>"}},
                       "sticker": "<반전 한 마디>", "source_facts": ["<키>"]}}}},
  "cuts": [{{"lines": [{{"who": "guest", "text": "<질문>"}}, {{"who": "host", "text": "<답>"}}], "estimated_sec": <int>,
             "source_facts": ["<키>"], "novelty_event": "<새 정보 한 구절>",
             "motion": {{"template": "<이름>", "cue_words": ["<낱말>"], "slots": {{…}}}}}}]}}"""


def user_prompt(draft_row: dict[str, Any]) -> str:
    fs = draft_row.get("fact_sheet") or {}
    return "\n\n".join([
        f"대본(script_md):\n{draft_row.get('script_md') or ''}",
        f"Fact Sheet:\n{json.dumps(fs, ensure_ascii=False, separators=(',', ':'))}",
    ])


def generate(draft_row: dict[str, Any], report: dict[str, Any] | None = None,
             form: str | None = None) -> dict[str, Any]:
    """LLM 1회 → 정규화(숫자 검문·쪽수). 반환: 저장 모양 지시서. form: None = 일반 설명형, "haru" = 대화형."""
    system = HARU_SYSTEM if form == config.MOTION_FORM_HARU else MOTION_SYSTEM
    obj = call_json(model=config.MODEL_REPORT_DIRECTIVE, system=system,
                    user=user_prompt(draft_row), max_tokens=config.LLM_DIRECTIVE_MAX_TOKENS)
    d = schema.normalize_motion_directive(obj, draft_row.get("fact_sheet"),
                                          str((report or {}).get("broker") or ""), form=form)
    log.info("모션 지시서: 컷 %d · 경고 %s", len(d["cuts"]), ", ".join(d["header"]["mode_warnings"]) or "없음")
    return d
