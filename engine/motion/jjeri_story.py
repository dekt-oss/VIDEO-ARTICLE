"""술째리고 이야기 모션 v1 (2026-12-04 운영자: "주류공장은 모션그래픽이 기본, 세부 엔진은 고르지 않는다").

승인된 스튜디오 대본(설명형 초안의 장면 나레이션)을 째리의 술 수업 무대(남색·카운터·말풍선 자막·째리)에 올린다.
★ 0원 규칙 방식 — 모델을 부르지 않는다. 화면에 나오는 글자는 대본·소재 제목에 있는 말만 쓴다(지어낸 숫자·용어 없음).
  장면 부품: 첫 장면 = 제목 카드, 숫자·연도가 나오면 숫자 카드, '…라는'·따옴표 용어가 나오면 용어 칩, 그 밖은 잔·병 그림, 끝 = 팔로우 카드.
★ 음성은 술째리고 제미나이 묶음(Alnilam, `jjeri_class.build._synthesize`), 배경음은 자체곡(jjeri_music). 렌더는 HyperFrames.
v2(2026-12-04 운영자 "이전에 만든 주욘다이랑 비슷하게"): 장면마다 연출안(stage) — 장 제목·연도 굴리기·크림 카드·목록 카드·숫자·비교·칩을
  말하는 낱말에 맞춰 띄운다(주욘다이 EP.01 부품). 연출안은 AI 가 짜고(stage_prompt), clean_stage 가 대본 밖 말·숫자를 버린다. 공개 사진 카드는 다음 단계.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable, Optional

from engine import config, hf_render, jjeri_music
from engine.motion.jjeri_class import compositions as C
from engine.motion.jjeri_class.art import CREAM, INK, NAVY, TOMATO, YEL, bottle, glass
from engine.motion.jjeri_class.build import ASSETS, TEMPLATE, _host, _sound_tag, _synthesize, voice_span
from engine.motion.jjeri_class.stage import frame_html, index_html
from engine.motion.jjeri_class.timeline import build_timeline

CATEGORY_LABEL = {"sake": "사케", "whisky": "위스키", "traditional": "전통주", "wine": "와인", "beer": "맥주"}
SERIES_LABEL = {"price_lab": "술값연구소", "story": "명가·명품 이야기", "class": "술 수업", "anatomy": "술 해부"}
# 단위 뒤에는 끝·띄어쓰기·문장부호·조사만 온다 — '16세기'·'6개월'·'3원칙'·'2도정' 을 '16세'·'6개'·'3원'·'2도' 로 읽지 않는다(독립 검사 ❌3).
_AFTER_UNIT = r"(?=$|[\s,.?!…·)'\"’”」』]|(?:부터|까지|째|만에|짜리|동안|간|이에요|이죠|입니다|예요|이|가|은|는|을|를|의|에|도|로)(?![가-힣]{2}))"
_NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(년대|년|원|엔|달러|퍼센트|%|도|호|배|병|가지|개|위|살|세|대|ml|mL|L)" + _AFTER_UNIT)
# 숫자만 떼어 보이면 뜻이 바뀌는 앞뒤(부호·범위·한정어) — 이런 숫자는 카드로 쓰지 않는다(코덱스 ❌: '-10도'→'10도', '10~20%'→'20%').
_NUM_BEFORE = re.compile(r"(?:[-−–~～+±]|약|영하|최대|최소|최고|최저|대략|거의|무려|겨우|단|불과)\s*$")
_NUM_AFTER = re.compile(r"^\s*(?:[-−–~～]|이상|이하|미만|초과|정도|가량|쯤|안팎|내외|남짓|넘|전후|대[가-힣]|만큼|여)")
_TERM = re.compile(r"([가-힣A-Za-z0-9·]{2,12})(?=라는)")
_QUOTED = re.compile(r"['\"‘“「『]([^'\"’”」』]{2,14})['\"’”」』]")


def split_beats(narration: str, limit: int = config.DRINKS_STORY_BEAT_CHARS) -> list[str]:
    """나레이션 → 말풍선 자막 덩어리(덩어리 하나 = 음성 하나). 문장 → 쉼표 → 띄어쓰기 순으로 자르고 낱말은 자르지 않는다."""
    out: list[str] = []
    for sent in (s.strip() for s in re.split(r"(?<=[.?!…])\s+", " ".join(narration.split()))):
        pieces = [sent]
        if len(sent) > limit:
            pieces = [p.strip() for p in re.split(r"(?<=,)\s+", sent) if p.strip()]
        for p in pieces:
            out.extend(_even_split(p, limit))
    return out


def _has_batchim(ch: str) -> bool:
    return "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 != 0


def _strip_copula(term: str) -> str:
    """'누룩이라는' → 누룩(받침 + 이라는), '야마하이라는' → 야마하이(받침 없는 말 + 라는)."""
    return term[:-1] if len(term) >= 2 and term.endswith("이") and _has_batchim(term[-2]) else term


def overlay_texts(raw: Any) -> list[str]:
    """장면 글자칸은 목록·문자열·JSON 문자열·{text} 로 온다(web/lib/drinks/studio.ts overlayTexts 와 같은 뜻). 빈 값은 버린다."""
    if raw is None:
        return []
    if isinstance(raw, str):
        t = raw.strip()
        if t.startswith(("[", "{")):
            try:
                return overlay_texts(json.loads(t))
            except ValueError:
                pass
        return [t] if t else []
    if isinstance(raw, dict):
        return overlay_texts(raw.get("text"))
    if isinstance(raw, (list, tuple)):
        return [x for item in raw for x in overlay_texts(item)]
    return []


def _even_split(text: str, limit: int) -> list[str]:
    """limit 보다 길면 띄어쓰기 자리에서 고르게 나눈다(끝에 한 낱말만 남는 덩어리를 만들지 않는다)."""
    if len(text) <= limit:
        return [text]
    parts = -(-len(text) // limit)
    spaces = [m.start() for m in re.finditer(" ", text)]
    if not spaces:
        return [text]
    target = len(text) / parts
    cut = min(spaces, key=lambda x: abs(x - target))
    return _even_split(text[:cut].strip(), limit) + _even_split(text[cut:].strip(), limit)


def _norm(text: str) -> str:
    return " ".join(str(text or "").split())


def _in_script(text: str, narration: str) -> bool:
    t = _norm(text)
    return bool(t) and t in _norm(narration)


_PARTICLE = r"(?:이에요|예요|이죠|입니다|부터|까지|에서|으로|이라|처럼|같은|은|는|이|가|을|를|의|에|도|로|와|과|만|죠|라)?"   # 긴 것부터(정규식은 앞 후보부터 맞춘다)
_EDGE = " ,.?!…·'\"‘’“”()「」『』:/"
_NEGATION = re.compile(r"^\s*(?:아니|않|없)")   # 뒤 부정('최고는 아니다'). '안·못' 은 다음 낱말을 부정하므로 앞 부정(_NEG_BEFORE)으로 본다
_NEG_BEFORE = re.compile(r"(?:^|\s)(?:안|못|덜|전혀|절대|결코)\s*$")   # '안 상해요' 에서 '상해요' 만 떼면 뜻이 뒤집힌다


def _span_ok(text: str, narration: str) -> bool:
    """화면 글이 나레이션에 '낱말 단위로' 그대로 있고, 떼어 보여도 뜻이 같은가 — '1852년'에서 '852년', '영하 10도'에서 '10도',
    '최고는 아니다'에서 '최고' 를 막는다(독립 검사 ❌)."""
    t, n = _norm(text), _norm(narration)
    if not t:
        return False
    for m in re.finditer(re.escape(t), n):
        a, b = m.start(), m.end()
        if a and n[a - 1] not in _EDGE:
            continue
        rest = n[b:]
        tail = re.match(_PARTICLE, rest)
        after = rest[tail.end():] if tail else rest
        if after and after[0] not in _EDGE:
            continue
        if _NEGATION.match(after) or _NEG_BEFORE.search(n[:a]) or (_digits(t) and (_NUM_BEFORE.search(n[:a]) or _NUM_AFTER.search(rest))):
            continue
        return True
    return False


def _words_in_script(text: str, script: str) -> bool:
    """장 제목은 대본(모든 장면 + 소재 제목)에 낱말 단위로 있는 말로만 짠다 — 낱말마다 _span_ok(조각·숫자 떼기·부정 검사),
    한글·영문·숫자·띄어쓰기 밖의 글자(★·%·한자)는 받지 않는다(독립 검사 ❌)."""
    t = _norm(text)
    if not t or re.search(r"[^0-9A-Za-z가-힣. ]", t):
        return False
    words = [re.sub(_PARTICLE + "$", "", w) or w for w in t.split()]
    # 장 제목의 연도('1852 전통')는 대본의 '1852년' 으로 확인한다
    return all(_span_ok(w, script) or (re.fullmatch(r"\d{4}", w) is not None and _span_ok(f"{w}년", script)) for w in words)


def _digits(text: str) -> set[str]:
    return set(re.findall(r"\d[\d,.]*", str(text or "")))


def _number_match(narration: str):
    """뜻을 바꾸지 않고 떼어 보일 수 있는 첫 숫자(부호·범위·한정어가 붙은 숫자는 건너뛴다)."""
    return next((x for x in _NUMBER.finditer(narration)
                 if not _NUM_BEFORE.search(narration[:x.start()]) and not _NUM_AFTER.search(narration[x.end():])
                 and not re.search(r"[-−–~～]\s*$", narration[:x.start()].rstrip()[-2:] or "")), None)


UNIT_SHOW = {"퍼센트": "%", "밀리리터": "ml"}


def _terms(narration: str, overlays: list[str]) -> list[str]:
    terms = [t.strip() for t in overlays if t and t.strip() and len(t.strip()) <= config.DRINKS_STORY_TERM_MAX_CHARS and _in_script(t, narration)]
    terms += [t for t in _QUOTED.findall(narration) + [_strip_copula(x) for x in _TERM.findall(narration)] if t not in terms]
    return terms


def stage_rules(i: int, n: int, narration: str, overlays: list[str], title: str) -> dict[str, Any]:
    """연출 규칙(0원) — AI 연출안이 없거나 검사에 걸린 칸의 대신. 화면 글자는 나레이션·소재 제목 안의 말만."""
    first_chapter = title if len(title) <= config.DRINKS_STORY_CHAPTER_CHARS else "술째리고"   # 긴 제목은 장 제목 칸을 넘친다 — 카드가 크게 보인다
    st: dict[str, Any] = {"chapter": first_chapter if i == 0 else None, "year": None, "card": None, "main": {"kind": "bottle"}, "end": i == n - 1 and n > 2}
    m = _number_match(narration)
    lo, hi = config.DRINKS_STORY_YEAR_RANGE
    if m and m.group(2) == "년" and m.group(1).isdigit() and lo < int(m.group(1)) < hi:
        st["year"] = {"to": int(m.group(1)), "at": m.group(0)}
    if i == 0:
        st["card"] = {"kicker": "", "head": title, "sub": "", "at": ""}
        return st
    terms = _terms(narration, overlays)
    # 작은 숫자(5대·3가지)보다 용어가 먼저, 값·비율·도수는 숫자가 먼저. 숫자 이름표는 AI 연출안이 단다(규칙은 앞말이 이름인지 모른다).
    if m and not st["year"] and (m.group(2) in config.DRINKS_STORY_STRONG_UNITS or not terms):
        st["main"] = {"kind": "stat", "label": "", "value": m.group(1), "unit": UNIT_SHOW.get(m.group(2), m.group(2)), "at": m.group(0)}
    elif terms:
        st["main"] = {"kind": "chips", "items": [{"text": t, "at": t} for t in terms[:3]]}
    return st


def clean_stage(raw: Any, narration: str, i: int, n: int, title: str, overlays: list[str], script: str) -> tuple[dict[str, Any], list[str]]:
    """AI 연출안 검사. 화면에 나가는 글은 전부 그 장면 나레이션에 낱말 단위로 그대로 있는 말(뜻이 바뀌는 조각 금지),
    장 제목만 대본 전체의 낱말로 짜 맞출 수 있다. 걸린 칸은 버리고 규칙 연출로 채운다 — (연출, 버린 이유들)."""
    base = stage_rules(i, n, narration, overlays, title)
    if not isinstance(raw, dict):
        return base, ["연출안 없음 — 규칙 연출"] if raw is not None else []
    why: list[str] = []
    st = dict(base)

    def exact(text: Any, limit: int = config.DRINKS_STORY_TERM_MAX_CHARS) -> str:
        t = _norm(text) if isinstance(text, (str, int, float)) else ""
        if t and len(t) <= limit and _span_ok(t, narration):
            return t
        if t:
            why.append(f"대본에 없거나 뜻이 바뀌는 말: {t[:20]}")
        return ""

    def texts(items: Any, limit: int) -> list[str]:
        if not isinstance(items, list):
            return []
        return [x for x in (exact(it.get("text") if isinstance(it, dict) else it) for it in items[:limit]) if x]

    if "chapter" in raw:
        ch = _norm(raw.get("chapter")) if isinstance(raw.get("chapter"), str) else ""
        if ch and len(ch) <= config.DRINKS_STORY_CHAPTER_CHARS and _words_in_script(ch, script):
            st["chapter"] = ch
        elif ch:
            why.append(f"장 제목에 대본 밖 말: {ch[:20]}")
    y = raw.get("year_to")
    lo, hi = config.DRINKS_STORY_YEAR_RANGE
    if y:
        ys = str(y)
        if ys.isdigit() and lo < int(ys) < hi and _span_ok(f"{int(ys)}년", narration):
            st["year"] = {"to": int(ys), "at": f"{int(ys)}년"}
        else:
            why.append(f"대본에 없는 연도: {ys[:10]}")
    c = raw.get("card")
    if isinstance(c, dict):
        head = exact(c.get("head")) or (title if i == 0 and _norm(c.get("head")) == title else "")
        if head:
            st["card"] = {"kicker": exact(c.get("kicker"), config.DRINKS_STORY_KICKER_CHARS), "head": head,
                          "sub": exact(c.get("sub"), config.DRINKS_STORY_SUB_CHARS), "at": exact(c.get("at"))}
    mn = raw.get("main")
    kind = mn.get("kind") if isinstance(mn, dict) else None
    if kind == "list":
        items = texts(mn.get("items"), config.DRINKS_STORY_LIST_MAX)
        if len(items) >= 2:
            st["main"] = {"kind": "list", "items": [{"text": x, "at": x} for x in items]}
    elif kind == "chips":
        items = texts(mn.get("items"), 3)
        if items:
            st["main"] = {"kind": "chips", "items": [{"text": x, "at": x} for x in items]}
    elif kind == "compare":
        left, right = exact(mn.get("left")), exact(mn.get("right"))
        if left and right:
            st["main"] = {"kind": "compare", "left": left, "right": right}
    elif kind == "stat":
        m = _number_match(narration)
        if m and str(mn.get("value", "")).replace(",", "") == m.group(1).replace(",", ""):
            label = exact(mn.get("label")) if mn.get("label") else ""
            st["main"] = {"kind": "stat", "label": label, "value": m.group(1), "unit": UNIT_SHOW.get(m.group(2), m.group(2)), "at": m.group(0)}
        else:
            why.append(f"숫자 카드가 대본 숫자와 다름: {str(mn.get('value'))[:10]}")
    elif kind == "bottle":
        st["main"] = {"kind": "bottle"}
    # 같은 숫자를 두 번 보이지 않는다(연도 굴리기 + 숫자 카드)
    if st.get("year") and (st.get("main") or {}).get("kind") == "stat" and st["main"]["value"].replace(",", "") == str(st["year"]["to"]):
        st["main"] = {"kind": "bottle"}
    return st, why


STAGE_SYSTEM = """너는 술째리고 숏폼 모션그래픽 연출가다. 손으로 만든 '주욘다이 EP.01' 처럼 장면마다 화면을 짠다.
장면 하나에 쓸 수 있는 칸:
- chapter: 위 장 제목(12자 안). 이야기 마디가 바뀔 때만 새로 쓰고, 같으면 null. 대본에 나온 낱말로만 짓는다. 연도가 중심인 마디는 '1852 전통' 처럼 연도로 시작.
- year_to: 그 장면 나레이션에 네 자리 연도가 있으면 그 연도(정수). 없으면 null.
- card: 그 장면의 핵심 한 가지. head(12자 안)·kicker(10자 안, 선택)·sub(24자 안, 선택)·at(카드가 뜰 낱말) 모두 그 장면 나레이션 안의 말 그대로 — 낱말을 자르지 않는다.
- main: 아래 하나.
  · list: 나레이션이 'A, B, C' 처럼 2~3가지를 늘어놓으면 반드시 list. items 에 각 항목(나레이션 안 말 그대로, 12자 안). 예: 라임·청사과·화이트 플라워.
  · stat: 떼어 보여도 뜻이 같은 숫자 하나. value(숫자만), label(숫자 앞 말, 나레이션 안 그대로). 영하·약·이상·~ 이 붙은 숫자는 쓰지 않는다.
  · compare: A 와 B 를 맞세우면 left·right(나레이션 안 말 그대로).
  · chips: 핵심 낱말 1~3개(나레이션 안 말 그대로).
  · bottle: 보여 줄 말이 없을 때 병·잔 그림.
규칙: 화면 글자는 나레이션에 없는 말을 지어내지 않는다. 대본에 없는 숫자 금지. 같은 연출을 연달아 쓰지 않는다. 장면마다 card 와 main 을 함께 써서 화면을 채운다.
출력은 JSON 하나만: {"scenes":[{"chapter":...,"year_to":...,"card":{...}|null,"main":{"kind":...}}, ...]} — 장면 수와 순서는 입력과 같다."""


def stage_prompt(title: str, scenes: list[dict[str, Any]]) -> str:
    lines = [f"소재: {title}"] + [f"{i + 1}. {_norm(sc.get('narration'))}" for i, sc in enumerate(scenes)]
    return "\n".join(lines)


def ask_stages(title: str, scenes: list[dict[str, Any]], submit: Callable[..., str]) -> list[Any]:
    """AI 연출안(편당 호출 1번). 실패·모양 틀림이면 빈 목록 — 그러면 규칙 연출만 쓴다(만들기를 멈추지 않는다).
    부른 것 자체는 호출한 쪽(drinks_explainer_queue)이 원장에 남긴다 — 실패한 호출도 돈이 나간다."""
    from engine.drinks_develop import strip_json_fence
    try:
        text = submit(model=config.DRINKS_STORY_STAGE_MODEL, system=STAGE_SYSTEM, user=stage_prompt(title, scenes),
                      max_tokens=config.DRINKS_STORY_STAGE_MAX_TOKENS)
        got = json.loads(strip_json_fence(text)).get("scenes")
    except Exception as exc:  # noqa: BLE001 — 연출안이 없어도 영상은 규칙 연출로 만든다
        from engine.util import log
        log.warning("모션 연출안 실패 — 규칙 연출로: %s", str(exc)[:300])
        return []
    return got if isinstance(got, list) and len(got) == len(scenes) else []


def episode_from_slots(slots: list[dict[str, Any]], *, title: str, series: str, category: str) -> dict[str, Any]:
    """장면마다 연출안(stage)대로. 장 제목은 바뀌는 장면에서만 넘긴다(주욘다이 EP.01 처럼 '1993 기울어가던 양조장')."""
    scenes, chapters, accents = [], [], {}
    for k, s in enumerate(slots):
        # 0098 첫판(장면 부품 'part')으로 저장된 지시서도 렌더된다 — 연출안이 없으면 규칙 연출
        st = s.get("stage") or stage_rules(k, len(slots), _norm(s.get("narration")), [], title)
        sid = f"s{int(s['n']):02d}"
        ch = st.get("chapter")
        if ch and (not chapters or chapters[-1]["title"] != ch):
            chapters.append({"title": ch, "from_scene": sid})
        for y in re.findall(r"\b(1\d{3}|20\d{2})\b", ch or ""):
            accents[y] = "#FDE68A"
        scenes.append({"id": sid, "template": "story_stage_end" if st.get("end") else "story_stage", "slots": {**st, "category": category}, "beats": [{"text": b} for b in s["beats"]]})
    if not chapters:
        chapters = [{"title": title, "from_scene": scenes[0]["id"]}]
    elif chapters[0]["from_scene"] != scenes[0]["id"]:
        chapters.insert(0, {"title": title, "from_scene": scenes[0]["id"]})
    return {"format": "jjeri_story", "series": SERIES_LABEL.get(series, "술째리고"), "episode": "", "topic": category or "술",
            "chapters": chapters, "title_accents": accents, "keywords": [], "scenes": scenes}


def directive_slots(scenes: list[dict[str, Any]], *, title: str = "", stages: Optional[list[Any]] = None) -> list[dict[str, Any]]:
    n = len(scenes)
    script = " ".join([_norm(sc.get("narration")) for sc in scenes] + [title])
    slots = []
    for i, sc in enumerate(scenes):
        narration = _norm(sc.get("narration"))
        if not narration:
            raise ValueError(f"{i + 1}번 장면에 나레이션이 없습니다")
        overlays = overlay_texts(sc.get("overlays"))
        raw = stages[i] if stages and i < len(stages) else None
        try:
            st, why = clean_stage(raw, narration, i, n, title, overlays, script)
        except Exception as exc:  # noqa: BLE001 — 연출안이 망가져도 그 장면은 규칙 연출로(만들기를 멈추지 않는다, 독립 검사 ❌)
            st, why = stage_rules(i, n, narration, overlays, title), [f"연출안 읽기 실패: {type(exc).__name__}"]
        slots.append({"n": i + 1, "narration": narration, "beats": split_beats(narration), "stage": st, "stage_notes": why})
    return slots


# ---------- 장면 그리기 — 주욘다이 EP.01(assets/productions/sake-meika-ep01-juyondai/tools/build.py) 부품을 옮겼다 ----------
_CSS = f"""
    .captext span {{ word-break: keep-all; }}
    .year {{ position: absolute; font-family: 'Wanted Sans'; font-weight: 800; font-size: 130px; line-height: 1; color: {YEL}; letter-spacing: -0.04em; text-shadow: 0 6px 0 rgba(0,0,0,0.35); }}
    .card {{ position: absolute; background: {CREAM}; border: 4px solid {INK}; border-radius: 24px; box-shadow: 0 10px 0 rgba(0,0,0,0.25); }}
    .cardf {{ display: flex; flex-direction: column; gap: 6px; padding: 18px 26px 20px; }}
    .cardf .k {{ font-weight: 700; font-size: 32px; color: {TOMATO}; }}
    .cardf .h {{ font-family: 'Wanted Sans'; font-weight: 800; font-size: 58px; line-height: 1.08; color: {NAVY}; word-break: keep-all; letter-spacing: -0.03em; }}
    .cardf .s {{ font-weight: 600; font-size: 31px; line-height: 1.25; color: #6B7583; word-break: keep-all; }}
    .lc {{ position: absolute; top: 690px; height: 250px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; word-break: keep-all; }}
    .lc b {{ font-family: 'Wanted Sans'; font-weight: 800; font-size: 50px; line-height: 1.1; color: {NAVY}; padding: 0 12px; }}
    .lc i {{ position: absolute; top: 14px; left: 18px; font-style: normal; font-weight: 800; font-size: 31px; color: {TOMATO}; }}
    .stat {{ position: absolute; left: 90px; width: 900px; top: 700px; text-align: center; }}
    .stat .l {{ font-weight: 800; font-size: 46px; color: {CREAM}; }}
    .stat .v {{ font-family: 'Wanted Sans'; font-weight: 800; font-size: 190px; line-height: 1; color: {YEL}; letter-spacing: -0.05em; text-shadow: 0 6px 0 rgba(0,0,0,0.35); }}
    .stat .v small {{ font-size: 96px; color: {CREAM}; margin-left: 8px; }}
    .vs {{ position: absolute; left: 470px; top: 760px; width: 140px; height: 140px; border-radius: 50%; background: {TOMATO}; border: 5px solid {INK}; color: #fff; font-family: 'Wanted Sans'; font-weight: 800; font-size: 64px; line-height: 128px; text-align: center; }}
    .chipcol {{ position: absolute; left: 90px; width: 900px; top: 700px; display: flex; flex-direction: column; align-items: center; gap: 26px; }}
    .chip2 {{ display: inline-block; font-weight: 800; font-size: 52px; padding: 10px 34px; border-radius: 18px; border: 4px solid {INK}; white-space: nowrap; letter-spacing: -0.02em; }}
    .c-yel {{ background: {YEL}; color: {NAVY}; }} .c-cream {{ background: {CREAM}; color: {NAVY}; }} .c-tom {{ background: {TOMATO}; color: #fff; }}
    .follow {{ position: absolute; left: 150px; width: 780px; top: 790px; text-align: center; background: {TOMATO}; color: #fff; border: 6px solid {INK}; border-radius: 36px; padding: 24px 0; font-weight: 800; font-size: 58px; }}
    .follow small {{ display: block; font-size: 38px; color: #FFE7D6; margin-top: 6px; }}
"""
_LIQUID = {"사케": "clear", "전통주": "clear", "위스키": "amber"}


def _at(item: dict[str, Any], word: str, default: float) -> float:
    """낱말이 들리는 때(장면 안 초). 제미나이는 낱말 시각을 주지 않아 덩어리 안 글자 비례로 잡는다."""
    w = _norm(word)
    for start, speech, text in item.get("_beats") or []:
        k = text.find(w) if w else -1
        if k >= 0:
            return round(start + speech * k / max(1, len(text)), 3)
    return default


def _slide(sel, t, dx=120):
    return f'tl.fromTo("{sel}", {{ x: {dx}, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.5, ease: "expo.out" }}, {t:.3f});'


def _year_roll(yid: str, frm: int, to: int, t: float, dur: float = config.DRINKS_STORY_YEAR_ROLL_SEC) -> list[str]:
    js = []
    steps = max(1, min(abs(to - frm), config.DRINKS_STORY_YEAR_ROLL_STEPS))
    for k in range(steps + 1):   # 결정적 렌더 — 정해진 시각에 글자를 바꾼다(두 연도 사이 정수만)
        js.append(f'tl.set("#{yid}-n", {{ innerText: "{round(frm + (to - frm) * k / steps)}" }}, {t + dur * k / steps:.3f});')
    js.append(f'tl.fromTo("#{yid}", {{ scale: 1.12 }}, {{ scale: 1, duration: 0.35, ease: "back.out(2)" }}, {t + dur:.3f});')
    return js


def story_stage(item, b):
    s = item["slots"]
    first = bool(item.get("_first"))
    t0 = 0.05
    body, js, sels, sounds = "", [], [], []
    at = lambda w, d=0.3: _at(item, w, d)
    y = s.get("year")
    if y:
        frm = int(item.get("_year_from") or y["to"])
        body += f'<div id="@scene@-y" class="year" style="left:84px;top:440px"><span id="@scene@-y-n">{y["to"] if first else frm}</span></div>'
        if not first:
            js += _year_roll("@scene@-y", frm, int(y["to"]), _at(item, y.get("at") or "", t0) if frm != y["to"] else t0)
        sels.append("#@scene@-y")
    c = s.get("card")
    if c:
        box = "left:520px;top:440px;width:490px" if y else "left:140px;top:440px;width:800px"   # 높이는 글 길이대로(두 줄 제목이 설명 줄을 덮지 않게)
        body += (f'<div id="@scene@-c" class="card cardf" style="{box}">' + (f'<div class="k">{C.safe(c["kicker"])}</div>' if c.get("kicker") else "")
                 + f'<div class="h">{C.safe(c["head"])}</div>' + (f'<div class="s">{C.safe(c["sub"])}</div>' if c.get("sub") else "") + "</div>")
        tc = at(c.get("at") or "", 0.25)
        js.append(_slide("#@scene@-c", tc))
        sels.append("#@scene@-c")
        sounds.append(("whoosh-short", tc))
    m = {} if s.get("end") else (s.get("main") or {})   # 끝 장면은 카드 + 팔로우만(겹침 방지)
    if m.get("kind") == "list":
        items = m["items"]
        w = (900 - 24 * (len(items) - 1)) // len(items)
        for k, it in enumerate(items):
            x = 90 + k * (w + 24)
            body += f'<div id="@scene@-l{k}" class="card lc" style="left:{x}px;width:{w}px"><i>{k + 1}</i><b>{C.safe(it["text"])}</b></div>'
            t = at(it["at"], 0.4 + 0.3 * k)
            js.append(f'tl.fromTo("#@scene@-l{k}", {{ y: 140, opacity: 0, rotation: 0 }}, {{ y: 0, opacity: 1, rotation: {(-4, 0, 4, 2)[k]}, duration: 0.45, ease: "back.out(1.4)" }}, {t:.3f});')
            sels.append(f"#@scene@-l{k}")
            sounds.append(("pop", t))
    elif m.get("kind") == "stat":
        body += (f'<div id="@scene@-st" class="stat">' + (f'<div class="l">{C.safe(m["label"])}</div>' if m.get("label") else "")
                 + f'<div class="v"><span id="@scene@-sv">{C.safe(m["value"])}</span><small>{C.safe(m["unit"])}</small></div></div>')
        t = at(m.get("at") or "", 0.3)
        js.append(C.pop("#@scene@-st", t))
        digits = m["value"].replace(",", "")
        if not first and digits.isdigit() and int(digits) >= config.DRINKS_STORY_COUNT_MIN and len(digits) <= 6:
            steps = config.DRINKS_STORY_COUNT_STEPS
            for k in range(steps + 1):
                v = round(int(digits) * k / steps)
                shown = f"{v:,}" if "," in m["value"] else str(v)
                js.append(f'tl.set("#@scene@-sv", {{ innerText: "{shown}" }}, {t + config.DRINKS_STORY_COUNT_SEC * k / steps:.3f});')
        sels.append("#@scene@-st")
        sounds.append(("pop", t))
    elif m.get("kind") == "compare":
        tl_, tr = at(m["left"], 0.3), at(m["right"], 0.9)
        body += (f'<div id="@scene@-a" class="card lc" style="left:90px;width:400px"><b>{C.safe(m["left"])}</b></div>'
                 f'<div id="@scene@-v" class="vs">vs</div>'
                 f'<div id="@scene@-b" class="card lc" style="left:590px;width:400px"><b>{C.safe(m["right"])}</b></div>')
        js += [_slide("#@scene@-a", tl_, -120), C.pop("#@scene@-v", (tl_ + tr) / 2), _slide("#@scene@-b", tr, 120)]
        sels += ["#@scene@-a", "#@scene@-v", "#@scene@-b"]
        sounds += [("pop", tl_), ("pop", tr)]
    elif m.get("kind") == "chips":
        tones = ("c-yel", "c-cream", "c-tom")
        body += '<div class="chipcol">' + "".join(f'<span id="@scene@-p{k}" class="chip2 {tones[k]}">{C.safe(it["text"])}</span>' for k, it in enumerate(m["items"])) + "</div>"
        for k, it in enumerate(m["items"]):
            t = at(it["at"], 0.3 + 0.3 * k)
            js.append(C.pop(f"#@scene@-p{k}", t, (-3, 2, -1)[k]))
            sels.append(f"#@scene@-p{k}")
            sounds.append(("pop", t))
    elif not s.get("end"):
        liquid = C.COLORS[_LIQUID.get(s.get("category") or "", "clear")]
        body += C.art("@scene@", bottle("@scene@-bt", 300, 260, 0.85, "") + glass("@scene@-gl", 500, 330, 0.8, liquid, 0.45))   # 등장은 composition 의 art_in
    if s.get("end"):
        t = round(b[-1] if b else 0.3, 2)
        body += f'<div id="@scene@-f" class="follow">술째리고 팔로우<small>&#64;{C.safe(config.DRINKS_IG_HANDLE)}</small></div>'
        js.append(C.pop("#@scene@-f", t))
        sels.append("#@scene@-f")
        sounds.append(("pop", t))
    if first:   # 첫 프레임 = 표지: 등장 효과·효과음 없이 처음부터 다 보인다(독립 검사 ⚠️)
        js, sounds = [], []
    if "@scene@-art" not in body:
        body += C.art("@scene@", "")   # composition() 의 등장·퇴장이 이 칸을 찾는다
    return body, js, sels, _CSS, sounds, None


C.TEMPLATES["story_stage"] = C.TEMPLATES["story_stage_end"] = story_stage   # 끝 장면 여백은 config.JJERI_TAILS["story_stage_end"]   # composition() 이 템플릿 이름으로 찾는다(자막·등장·퇴장은 술 수업과 같다)


def build_project(episode: dict[str, Any], project: Path, *, tts: Optional[Callable[[str, Path], Any]] = None) -> dict[str, Any]:
    """HyperFrames 프로젝트를 만든다. tts(text, path) 는 시험용 — 없으면 술째리고 제미나이 음성."""
    project = Path(project)
    if tts is None:   # 유료 음성을 만들기 전에 렌더 도구가 서는지 본다(코덱스 ⚠️ — 브라우저 준비 실패 뒤 음성 값만 나가는 일)
        hf_render._run([shutil.which("npx.cmd") or shutil.which("npx") or "npx", "--yes", config.HF_HYPERFRAMES_PKG, "--version"])
    comps = project / "compositions"
    comps.mkdir(parents=True)
    for name in ("fonts", "img", "sfx"):
        shutil.copytree(ASSETS / name, project / "assets" / name)
    (project / "assets/lib").mkdir()
    shutil.copy2(Path(hf_render.TEMPLATE_DIR) / "meme-beat/assets/lib/gsap.min.js", project / "assets/lib")
    shutil.copy2(TEMPLATE / "hyperframes.json", project)
    vo = project / "assets" / "vo"
    vo.mkdir()
    voices, k = [], 0
    for sc in episode["scenes"]:
        for beat in sc["beats"]:
            path = vo / f"b{k:02d}.mp3"
            if tts is None:
                sec, head, end = _synthesize(beat["text"], path)
            else:
                tts(beat["text"], path)
                sec, head, end = voice_span(path)
            voices.append({"k": k, "sid": sc["id"], "head": head, "end": end, "sec": sec})
            k += 1
    timeline = build_timeline(episode, voices)
    total = timeline["total"]
    lo, hi = config.DRINKS_STORY_RUNTIME
    if not lo <= total <= hi:
        raise ValueError(f"duration_invalid: {total}s (허용 {lo}~{hi}초)")
    music = jjeri_music.render_bed(project, total)
    hosts, vocals, sounds = [], [], []
    last_year = config.DRINKS_STORY_NOW_YEAR   # 연도는 지금 → 그 해로 굴러간다(주욘다이 2025 → 1993)
    for i, (item, sched) in enumerate(zip(episode["scenes"], timeline["scenes"])):
        item["_beats"] = [(bt["start_local"], bt["speech"], beat["text"]) for bt, beat in zip(sched["beats"], item["beats"])]
        item["_first"] = i == 0
        if (item.get("slots") or {}).get("year"):
            item["_year_from"] = last_year
            last_year = item["slots"]["year"]["to"]
        html, local, _ = C.composition(item, sched, {}, first=i == 0)
        (comps / f"{item['id']}.html").write_text(html, encoding="utf-8")
        hosts.append(_host(item["id"], sched["start"], sched["dur"]))
        if i:
            sounds.append(("whoosh-short" if i % 2 else "whoosh", sched["start"]))
        sounds.extend((name, sched["start"] + at) for name, at in local)
        for beat in sched["beats"]:
            vocals.append(f'<audio id="vo{beat["k"]:02d}" class="clip" src="assets/vo/b{beat["k"]:02d}.mp3" '
                          f'data-start="{round(sched["start"] + beat["start_local"], 3)}" data-duration="{beat["speech"]}" '
                          f'data-media-start="{beat["media_start"]}" data-track-index="3" data-volume="1"></audio>')
    (comps / "frame.html").write_text(frame_html(episode, timeline, []), encoding="utf-8")
    effects = [_sound_tag(i, name, at, total) for i, (name, at) in enumerate(sounds)]
    (project / "index.html").write_text(index_html(total, "\n".join(hosts), "\n".join(vocals), "\n".join(effects),
                                                   jjeri_music.audio_tag(music)), encoding="utf-8")
    timeline["music"] = music
    (project / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    return {"duration": total, "timeline": timeline}


def render(episode: dict[str, Any], work_dir: str, *, tts: Optional[Callable[[str, Path], Any]] = None) -> dict[str, Any]:
    work = Path(work_dir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="story-", dir=work, ignore_cleanup_errors=True) as scratch:
        project = Path(scratch) / "project"
        info = build_project(episode, project, tts=tts)
        (work / "check.log").write_text(hf_render.check_project(project), encoding="utf8")
        out = work / "jjeri-story.mp4"
        probe = hf_render.render_project(project, out, info["duration"], loudnorm=config.JJERI_LOUDNORM)
    return {"mp4": str(out), "probe": probe, **info}
