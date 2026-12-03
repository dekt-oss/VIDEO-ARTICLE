"""술째리고 이야기 모션 v1 (2026-12-04 운영자: "주류공장은 모션그래픽이 기본, 세부 엔진은 고르지 않는다").

승인된 스튜디오 대본(설명형 초안의 장면 나레이션)을 째리의 술 수업 무대(남색·카운터·말풍선 자막·째리)에 올린다.
★ 0원 규칙 방식 — 모델을 부르지 않는다. 화면에 나오는 글자는 대본·소재 제목에 있는 말만 쓴다(지어낸 숫자·용어 없음).
  장면 부품: 첫 장면 = 제목 카드, 숫자·연도가 나오면 숫자 카드, '…라는'·따옴표 용어가 나오면 용어 칩, 그 밖은 잔·병 그림, 끝 = 팔로우 카드.
★ 음성은 술째리고 제미나이 묶음(Alnilam, `jjeri_class.build._synthesize`), 배경음은 자체곡(jjeri_music). 렌더는 HyperFrames.
② 명가·명품 전용 부품(공개 사진 카드·연도 굴리기·라벨 상자·맛 카드)은 다음 단계에서 이 틀에 더한다 — docs/plans/2026-12-03-production-overhaul.md §3.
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
from engine.motion.jjeri_class.art import AX, AY, CREAM, INK, NAVY, TOMATO, YEL, bottle, glass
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


def pick_part(i: int, n: int, narration: str, overlays: list[str]) -> dict[str, Any]:
    """장면 부품을 규칙으로 고른다. 화면 글자는 전부 narration/overlays 의 일부다(test_story_screen_text_comes_from_script)."""
    if i == 0:
        return {"part": "hook"}
    if i == n - 1 and n > 2:
        return {"part": "end"}
    # 글자칸은 그 장면 나레이션에 그대로 있는 말만 — 근거 검사를 거친 건 나레이션뿐이다(코덱스 ❌).
    terms = [t.strip() for t in overlays if t and t.strip() and len(t.strip()) <= config.DRINKS_STORY_TERM_MAX_CHARS and t.strip() in narration]
    terms += [t for t in _QUOTED.findall(narration) + [_strip_copula(x) for x in _TERM.findall(narration)] if t not in terms]
    m = next((x for x in _NUMBER.finditer(narration)
              if not _NUM_BEFORE.search(narration[:x.start()]) and not _NUM_AFTER.search(narration[x.end():])
              and not re.search(r"[-−–~～]\s*$", narration[:x.start()].rstrip()[-2:] or "")), None)
    if m and (m.group(2).startswith("년") or m.group(2) in config.DRINKS_STORY_STRONG_UNITS or not terms):
        return {"part": "number", "value": m.group(1), "unit": m.group(2)}
    if terms:
        return {"part": "terms", "terms": terms[:3]}
    return {"part": "still"}


def episode_from_slots(slots: list[dict[str, Any]], *, title: str, series: str, category: str) -> dict[str, Any]:
    """제목이 장 제목 칸(80px, 한 줄)에 들어가면 위에 두고, 길면 위에는 '술째리고' 를 두고 첫 장면이 제목을 크게 보인다."""
    short = len(title) <= config.DRINKS_STORY_CHAPTER_CHARS
    scenes = []
    for s in slots:
        part = dict(s["part"])
        if part["part"] == "hook" and not short:
            part["title"] = title
        scenes.append({"id": f"s{int(s['n']):02d}", "template": f"story_{part['part']}", "slots": part,
                       "beats": [{"text": b} for b in s["beats"]]})
    return {"format": "jjeri_story", "series": SERIES_LABEL.get(series, "술째리고"), "episode": "", "topic": category or "술",
            "chapters": [{"title": title if short else SERIES_LABEL.get(series, "술째리고"), "from_scene": scenes[0]["id"]}],
            "title_accents": {}, "keywords": [], "scenes": scenes}


def directive_slots(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    n = len(scenes)
    slots = []
    for i, sc in enumerate(scenes):
        narration = " ".join(str(sc.get("narration") or "").split())
        if not narration:
            raise ValueError(f"{i + 1}번 장면에 나레이션이 없습니다")
        overlays = overlay_texts(sc.get("overlays"))
        slots.append({"n": i + 1, "narration": narration, "beats": split_beats(narration), "part": pick_part(i, n, narration, overlays)})
    return slots


# ---------- 장면 부품(HTML) — 반환 모양은 jjeri_class 템플릿과 같다: body, events, selectors, css, sounds, stamp ----------
_CSS = f"""
    .captext span {{ word-break: keep-all; }}
    .st-title {{ position: absolute; left: 90px; width: 900px; top: 520px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 92px; line-height: 1.12; letter-spacing: -0.04em; color: {CREAM}; }}
    .st-num {{ position: absolute; left: 90px; width: 900px; top: 500px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 230px; line-height: 1; letter-spacing: -0.05em; color: {YEL}; }}
    .st-num small {{ font-size: 110px; color: {CREAM}; margin-left: 10px; }}
    .st-terms {{ position: absolute; left: 90px; width: 900px; top: 560px; display: flex; flex-direction: column; align-items: center; gap: 34px; }}
    .st-term {{ display: inline-block; font-weight: 800; font-size: 64px; padding: 12px 40px; border-radius: 22px; border: 5px solid {INK}; background: {YEL}; color: {NAVY}; }}
    .st-term.t2 {{ background: {CREAM}; }} .st-term.t3 {{ background: {TOMATO}; color: #fff; }}
    .st-q {{ position: absolute; left: 700px; top: 430px; width: 170px; height: 170px; border-radius: 50%; background: {TOMATO}; border: 6px solid {INK}; color: #fff; font-family: 'Wanted Sans'; font-weight: 800; font-size: 130px; line-height: 160px; text-align: center; }}
    .st-q2 {{ left: 455px; top: 830px; }}
    .st-follow {{ position: absolute; left: 150px; width: 780px; top: 560px; text-align: center; background: {TOMATO}; color: #fff; border: 6px solid {INK}; border-radius: 36px; padding: 26px 0; font-weight: 800; font-size: 60px; }}
    .st-follow small {{ display: block; font-size: 40px; color: #FFE7D6; margin-top: 8px; }}
"""


def _wrap_title(text: str, width: int = config.DRINKS_STORY_TITLE_LINE_CHARS) -> str:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    return "<br>".join(C.safe(x) for x in lines[:3])


def story_hook(item, b):
    # 첫 프레임 = 표지. 제목이 위 칸에 들어갔으면 병·잔 그림 + 물음표 도장, 길면 제목을 크게.
    title = item["slots"].get("title")
    if title:
        body = f'<div id="@scene@-t" class="st-title">{_wrap_title(title)}</div><div id="@scene@-q" class="st-q st-q2">?</div>' + C.art("@scene@", "")
        return body, [C.pop("#@scene@-t", 0.05), C.pop("#@scene@-q", 0.35, 8)], ["#@scene@-t", "#@scene@-q"], _CSS, [("pop", 0.05)], None
    body = C.art("@scene@", bottle("@scene@-b", 330, 40, 1.35, "") + glass("@scene@-g", 520, 150, 1.15, C.COLORS["clear"], 0.45)) \
        + '<div id="@scene@-q" class="st-q">?</div>'
    return body, [C.pop("#@scene@-q", 0.05, 8)], ["#@scene@-q"], _CSS, [("pop", 0.05)], None


def story_number(item, b):
    s = item["slots"]
    raw = s["value"]
    digits = raw.replace(",", "")
    body = f'<div class="st-num"><span id="@scene@-n">{C.safe(raw)}</span><small>{C.safe(s["unit"])}</small></div>' + C.art("@scene@", "")
    events = [C.pop("#@scene@-n", 0.1)]
    if digits.isdigit() and len(digits) <= 6 and int(digits) >= config.DRINKS_STORY_COUNT_MIN:
        target = int(digits)
        start = target - config.DRINKS_STORY_YEAR_COUNT_FROM if s["unit"].startswith("년") and target > 1000 else 0
        steps = config.DRINKS_STORY_COUNT_STEPS
        for k in range(steps + 1):   # 결정적 렌더 — onUpdate 대신 정해진 시각에 글자를 바꾼다
            v = round(start + (target - start) * k / steps)
            shown = f"{v:,}" if "," in raw else str(v)
            events.append(f'tl.set("#@scene@-n", {{ innerText: "{shown}" }}, {round(0.1 + config.DRINKS_STORY_COUNT_SEC * k / steps, 3)});')
    return body, events, ["#@scene@-n"], _CSS, [("pop", 0.1)], None


def story_terms(item, b):
    terms = item["slots"]["terms"]
    chips = "".join(f'<span id="@scene@-t{k}" class="st-term t{k + 1}">{C.safe(t)}</span>' for k, t in enumerate(terms))
    body = f'<div class="st-terms">{chips}</div>' + C.art("@scene@", "")
    times = [b[min(k, len(b) - 1)] + 0.15 * k + 0.1 for k in range(len(terms))]
    events = [C.pop(f"#@scene@-t{k}", round(t, 2), (-3, 2, -1)[k]) for k, t in enumerate(times)]
    return body, events, [f"#@scene@-t{k}" for k in range(len(terms))], _CSS, [("pop", round(t, 2)) for t in times], None


def story_still(item, b):
    body = C.art("@scene@", glass("@scene@-g1", 250, 150, 1.2, C.COLORS["amber"], 0.5) + bottle("@scene@-b", 540, 40, 1.3, ""))
    return body, [C.rise("#@scene@-art", 0.1)], [], _CSS, [], None


def story_end(item, b):
    body = f'<div id="@scene@-f" class="st-follow">술째리고 팔로우<small>&#64;{C.safe(config.DRINKS_IG_HANDLE)}</small></div>' + C.art("@scene@", "")
    at = round(b[-1] if b else 0.3, 2)
    return body, [C.pop("#@scene@-f", at)], ["#@scene@-f"], _CSS, [("pop", at)], None


STORY_TEMPLATES = {"story_hook": story_hook, "story_number": story_number, "story_terms": story_terms, "story_still": story_still, "story_end": story_end}
C.TEMPLATES.update(STORY_TEMPLATES)   # composition() 이 템플릿 이름으로 찾는다(자막·등장·퇴장은 술 수업과 같다)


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
    for i, (item, sched) in enumerate(zip(episode["scenes"], timeline["scenes"])):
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
