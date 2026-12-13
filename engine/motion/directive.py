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

TEMPLATE_GUIDE = f"""[템플릿] (cue 개수 · slots)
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
- 화면 글자(slots)와 나레이션의 수치·주장은 **Fact Sheet 에 있는 것만**. 새 숫자·계산값 금지.
- 칸에 숫자를 쓰면 **단위째** Fact Sheet 문장과 같게("74.5조", "2.2배", "-15.9%"). 반올림·환산 금지.
- 각 컷 source_facts 에 근거 키를 적는다: number_facts 의 fact_id, 또는 "what[0]"·"basis[1]"·"risks[0]"·"opinion".
- 전망·추정은 "(전망)"·"추정"을 칸이나 나레이션에 남긴다. 실적처럼 단정하지 마라.
- 출처 쪽수는 쓰지 마라(코드가 Fact Sheet 에서 붙인다). 끝 출처 카드·면책 컷도 만들지 마라(코드가 고정으로 붙인다).
- [컴플라이언스] 매수·매도 권유, 목표가로 수익률 계산, 단정적 예측 금지. 증권사 판단은 "리포트는 ~로 본다"로 귀속.

★ 연출 규칙:
- 컷 {config.MOTION_MIN_CUTS}~{config.MOTION_MAX_CUTS}개, 전체 나레이션 45~70초. 한 컷 = 한 메시지.
- 1컷은 호기심을 거는 질문/반전. 마지막 컷은 "다만 ~" 처럼 한계·리스크로 균형.
- 나레이션은 말하듯 쉬운 구어체. 한 컷에 소리로 읽는 숫자는 1~2개.
- cue_words: 그 컷 narration_ko 안에 **그대로 있는 낱말**(띄어쓰기까지 같게). 애니메이션이 그 낱말이 들릴 때 터진다.
  템플릿마다 순서대로 필요한 개수만큼.
- 같은 템플릿을 연달아 쓰지 마라. 숫자 비교가 없는 컷에 bar_compare 를 쓰지 마라.

{TEMPLATE_GUIDE}

[출력] JSON only:
{{"header": {{"title_lines": ["<상단 제목 1줄(14자 내)>", "<2줄, 핵심 질문(14자 내)>"], "hook_ko": "<한 줄 제목>"}},
  "cuts": [{{"narration_ko": "<한국어>", "estimated_sec": <int>,
             "source_facts": ["<키>"], "novelty_event": "<새 정보 한 구절>",
             "motion": {{"template": "<이름>", "cue_words": ["<낱말>"], "slots": {{…}}}}}}]}}"""


def user_prompt(draft_row: dict[str, Any]) -> str:
    fs = draft_row.get("fact_sheet") or {}
    return "\n\n".join([
        f"대본(script_md):\n{draft_row.get('script_md') or ''}",
        f"Fact Sheet:\n{json.dumps(fs, ensure_ascii=False, separators=(',', ':'))}",
    ])


def generate(draft_row: dict[str, Any], report: dict[str, Any] | None = None) -> dict[str, Any]:
    """LLM 1회 → 정규화(숫자 검문·쪽수). 반환: 저장 모양 지시서."""
    obj = call_json(model=config.MODEL_REPORT_DIRECTIVE, system=MOTION_SYSTEM,
                    user=user_prompt(draft_row), max_tokens=config.LLM_DIRECTIVE_MAX_TOKENS)
    d = schema.normalize_motion_directive(obj, draft_row.get("fact_sheet"),
                                          str((report or {}).get("broker") or ""))
    log.info("모션 지시서: 컷 %d · 경고 %s", len(d["cuts"]), ", ".join(d["header"]["mode_warnings"]) or "없음")
    return d


_HARU_SOURCE = {"report": "증권사 리포트", "paper": "논문"}

# 배경 움직임을 꺼 두면(기본) 층 이야기를 프롬프트에서 통째로 뺀다.
_LAYER_RULE = f"""- 가장 극적인 한두 장(최대 {config.HARU_MAX_LAYERED}장)에만 "layer" 를 단다 — 물체를 떼어 따로 움직이는 2.5D 연출:
  {{{{"erase": "<지울 주인공 물체(영어)>", "box": [x0,y0,x1,y1](물체를 감싼 상자, 화면 비율 0~1, 5% 단위),
    "smoke": <물체 위로 연기가 오르면 true>, "fx": "fire|glow|none", "fx_at": [x,y](불·빛 중심, 비율), "water_y": <수면 높이 비율 또는 생략>}}}}
  물체가 하나로 또렷한 장면(배·공장·건물·기계)만. 사람·군중·풍경 전체에는 달지 마라.
""" if config.HARU_BG_MOTION_ENABLED else ""
_LAYER_FIELD = ', "layer": {{…}}' if config.HARU_BG_MOTION_ENABLED else ""

HARU_SYSTEM = f"""너는 {{source}}를 1분 30초 안팎 세로 쇼츠 **대화극**으로 옮기는 작가 겸 연출가다. 입력은 대본(script_md)과 Fact Sheet 다.
등장인물은 둘: **하나 박사**(who="host", 설명하는 전문가, 존댓말 구어체)와 **궁금이**(who="guest", 시청자 대신 묻는 사람, 짧고 솔직한 질문).
한국어 영상만 만든다. JSON 으로만 출력한다.

★ 사실 규칙(어기면 그 문장은 코드가 지운다):
- 대사와 화면 글자(slots)의 수치·주장은 **Fact Sheet 에 있는 것만**. 새 숫자·계산값·반올림 금지. 숫자는 단위째 같게.
- 각 컷 source_facts 에 그 컷 대사·화면 숫자의 근거 키를 **빠짐없이** 적는다(number_facts 의 fact_id, 또는 "numbers[0]"·"what[0]"·"basis[1]"·"risks[0]"·"what_found[0]"·"limitations[0]"·"claims[0]").
  근거 키에 없는 숫자가 든 문장은 지워진다.
- 추정·전망은 "추정"·"전망"을 남긴다. 단정하지 마라.
- [컴플라이언스] 매수·매도 권유, 목표가로 수익률 계산, 단정적 예측, 의학적 처방 금지. 판단은 "리포트는/연구진은 ~로 본다"로 귀속.

★ 대화 규칙:
- 컷 {config.HARU_MIN_CUTS}~{config.HARU_MAX_CUTS}개, 한 컷 대사 1~{config.HARU_MAX_LINES_PER_CUT}줄, 전체 18~24줄.
- 1컷: 궁금이가 가장 놀라운 숫자/사실로 놀라며 묻고, 하나 박사가 바로 답한다(훅).
- 흐름: 무슨 일? → 왜? → 누가 이득/손해(또는 무엇이 달라지나) → 우리 생활엔? → 한계·전제("다만 ~") → 궁금이가 한 줄로 정리 → 하나 박사 "좋아요랑 팔로우" 인사.
- 궁금이 줄은 짧게(25자 안팎). 하나 박사 줄은 한 줄에 숫자 1~3개, 문장 2~3개까지.
- 전문용어는 처음 나올 때 쉬운 말로 바꾼다.

★ 표지 그래프(header.cover.chart) — 반투명 막대 카드. 값은 코드가 Fact Sheet 에서 읽는다(숫자를 쓰지 마라):
- number_facts 중 "chart" 가 있고 "validation.chart_value_in_source_quote" 가 true 인 사실만 쓸 수 있다.
- **같은 chart id** 에서 2~{config.FACTSHEET_MAX_CHART_POINTS}개를 시간 순으로. label 은 그 사실의 period 를 **글자 그대로**(연도가 든 것만), fact_id 도 그대로.
- 핵심이 두 시점 비교면 2개만. 쓸 사실이 2개 미만이면 "chart": null.

★ 배경 그림(header.backgrounds, 최대 {config.HARU_MAX_BACKGROUNDS}장 — 한 장마다 돈이 든다):
- 이야기 장소·사물을 보여주는 **사실적 장면** 3~5장. key 는 영문 소문자(예: "hormuz"). prompt_en 은 영어 한두 문장, **글자·숫자·로고·실존 인물 얼굴 금지**.
- 각 컷 "bg" 에 그 컷 배경 key. 같은 배경을 여러 컷이 다시 써도 된다.
{_LAYER_RULE}
{{templates}}
칸 글자는 짧게(한 칸 2~14자). cue_words 는 그 컷 대사 안에 **그대로 있는 낱말**.

[출력] JSON only:
{{{{"header": {{{{"title_lines": ["<상단 제목 1줄(10자 내)>", "<2줄, 핵심 숫자(10자 내)>"], "tag": "<분류 · 주제(20자 내)>",
   "cover": {{{{"tag": "<표지 띠(12자 내)>", "lines": ["<표지 1줄>", "<2줄>", "<3줄, 핵심 숫자>"], "highlight": "<3줄 안 강조 낱말>", "sticker": "<호기심 질문(16자 내)>",
     "chart": {{{{"series": [{{{{"label": "<period 그대로>", "fact_id": "<그래프 fact_id>"}}}}]}}}}}}}},
   "backgrounds": [{{{{"key": "<영문>", "prompt_en": "<영어>"{_LAYER_FIELD}}}}}]}}}},
  "cuts": [{{{{"bg": "<배경 key>", "source_facts": ["<키>"], "estimated_sec": <int>,
             "lines": [{{{{"who": "guest|host", "text": "<대사>"}}}}],
             "motion": {{{{"template": "<이름>", "cue_words": ["<낱말>"], "slots": {{{{…}}}}}}}}}}}}]}}}}"""


def haru_system(line: str) -> str:
    return HARU_SYSTEM.format(source=_HARU_SOURCE.get(line, "자료"), templates=TEMPLATE_GUIDE)


def generate_haru(draft_row: dict[str, Any], *, line: str, broker: str = "", model: str | None = None) -> dict[str, Any]:
    """대화형 지시서: LLM 1회 → 정규화(줄별 숫자 검문·배경 상한·비용)."""
    from ..llm import set_text_purpose
    set_text_purpose("directive")     # 비용 원장의 용도 라벨
    obj = call_json(model=model or config.MODEL_REPORT_DIRECTIVE, system=haru_system(line),
                    user=user_prompt(draft_row), max_tokens=config.LLM_DIRECTIVE_MAX_TOKENS)
    d = schema.normalize_haru_directive(obj, draft_row.get("fact_sheet"), broker, line)
    log.info("대화형 지시서(%s): 컷 %d · 배경 %d · 경고 %s", line, len(d["cuts"]), len(d["header"]["backgrounds"]),
             ", ".join(d["header"]["mode_warnings"]) or "없음")
    return d
