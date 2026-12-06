"""모션그래픽 지시서 → HyperFrames 프로젝트 → mp4. 그림·영상 생성 API 를 부르지 않는다.

흐름: 컷별 제미나이 TTS → 길이·큐 시각 → 장면 HTML·자막·효과음 → index.html
      → `npx hyperframes render` → 음량 정규화(-14 LUFS) → 첫 프레임 섬네일.
손작업 원본: content_samsung_auto_2027/side_usedcar/_build/{tts,gen,scenes}.py.
하나 박사 대화형(schema.is_haru): 대사 줄마다 화자 음성, 출연진 층·화자 자막, 표지(header.cover) 층.
손작업 원본: assets/templates/haru-shorts/tools/build_shorts.py·episodes/report_eugene_3q26.py.

반환 계약(report_render 가 소비): {"mp4", "total_sec", "cut_map", "warnings"} + "thumbnail"(PNG 경로 또는 None).
★ TTS 는 실패하면 **잡을 실패시킨다**(소리 없는
  모션그래픽은 쓸모가 없고, 조용히 done 이 되면 아무도 모른다. 메모리: 로컬 렌더 env 사고).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from .. import config, hf_render, speech_text
from ..util import log
from . import haru_cast, schema, templates

ROOT = Path(__file__).resolve().parents[2]
FONTS = ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf")
ASSET_DIR = ROOT / "assets" / "motion"
# GSAP 은 저장소 사본(3.15.0, sha 92bb9a… — 논문 2.5D·밈과 같은 파일). CDN 에 기대면 렌더가 네트워크에 묶인다(hf_render 규칙).
GSAP = "assets/lib/gsap.min.js"
GSAP_SRC = Path(__file__).resolve().parents[2] / "hf_templates" / "meme-beat" / "assets" / "lib" / "gsap.min.js"

# 효과음: 장면 전환 3종을 돌려 쓰고, 큐마다 템플릿별 소리.
_CUT_SFX = ("whoosh-short", "whoosh", "whoosh-cinematic")
_CUE_SFX = {"hook_number": ("pop", "impact-bass-1"), "bar_compare": ("pop", "pop"),
            "vs_split": ("click-soft", "click-soft"), "icon_ratio": ("pop", "pop", "impact-bass-1"),
            "card_stack": ("click-soft",) * 5, "strike_vs_fact": ("click-soft", "impact-bass-2"),
            "flow_chain": ("click-soft", "pop"), "cycle3": ("click-soft",) * 3 + ("impact-bass-2", "pop"),
            "scale_tilt": ("impact-bass-2",), "stamp_card": ("impact-bass-1", "pop"), "text_card": ("pop",),
            "diverging_bar": ("pop",) * 4 + ("impact-bass-1",), "coin_grid": ("pop", "pop"),
            "follow_end": ("pop", "impact-bass-1")}
_HARU_PRESETS = {"host": "haru_host", "guest": "haru_guest"}   # config.GEMINI_TTS_PRESETS
_SFX_VOL = {"pop": 0.4, "click-soft": 0.45, "impact-bass-1": 0.45, "impact-bass-2": 0.4, "riser": 0.25,
            "whoosh": 0.3, "whoosh-short": 0.35, "whoosh-cinematic": 0.3}


def _run(argv: list[str], **kw: Any) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def _dur(path: str) -> float:
    out = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout
    return float(out.strip() or 0.0)


def _tts(text: str, out_mp3: str, *, provider: str | None = None, preset: str = "report_solo") -> float:
    """나레이션 한 컷 → mp3(48kHz). 실패하면 재시도 후 예외(잡 실패).

    제미나이 묶음 config.GEMINI_TTS_PRESETS[preset](리포트는 하나 박사 Laomedeia·1.25). provider 는 gemini 만 받는다.
    """
    config.validate_tts_provider(provider or config.MOTION_TTS_PROVIDER, allowed=("gemini",),
                                  name="PAPER_MOTION_TTS_PROVIDER" if preset == "paper_solo" else "MOTION_TTS_PROVIDER")
    return _tts_gemini(text, out_mp3, preset)


def _tts_gemini(text: str, out_mp3: str, preset: str) -> float:
    """제미나이 묶음 → 48kHz mp3. 속도(atempo)는 묶음이 이미 적용한다. 인증·결제 오류는 다시 부르지 않는다."""
    from ..providers import gemini_tts

    raw = out_mp3 + ".raw.wav"
    last: Exception | None = None
    for _ in range(config.MOTION_TTS_RETRIES + 1):
        try:
            gemini_tts.synthesize(text, raw, preset=preset)
            if os.path.getsize(raw) > 0:
                break
        except gemini_tts.GeminiTTSAuthError:
            raise
        except Exception as exc:  # noqa: BLE001 — 일시 오류는 재시도
            last = exc
    else:
        raise RuntimeError(f"모션 TTS 실패: {last}")
    p = _run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ar", "48000", out_mp3])
    if p.returncode != 0:
        raise RuntimeError(f"모션 TTS 변환 실패: {p.stderr[-200:]}")
    os.remove(raw)
    return _dur(out_mp3)


def speech_spans(path: str, total: float) -> list[tuple[float, float]]:
    err = _run(["ffmpeg", "-i", path, "-af",
                f"silencedetect=noise={config.MOTION_SILENCE_DB}:d={config.MOTION_SILENCE_MIN_SEC}",
                "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    sil = list(zip(starts, ends + [total] * (len(starts) - len(ends))))
    spans, t = [], 0.0
    for a, b in sil:
        if a > t + 0.05:
            spans.append((t, a))
        t = max(t, b)
    if t < total - 0.05:
        spans.append((t, total))
    return spans or [(0.0, total)]


def char_to_time(spans: list[tuple[float, float]], frac: float) -> float:
    """말하는 구간 합에서 글자 비율 위치의 시각.

    shortcut: 제미나이 TTS 는 단어 시각을 안 준다 — 글자 수 비례라 ±0.2~0.3초
    어긋날 수 있다. 숫자를 풀어 읽는 문장(15.9% → 십오 점 구)에서 더 어긋난다. 단어 시각이 오면 교체.
    """
    need = max(0.0, min(1.0, frac)) * sum(b - a for a, b in spans)
    for a, b in spans:
        if need <= b - a:
            return a + need
        need -= b - a
    return spans[-1][1]


def caption_chunks(text: str, keep: str = "") -> list[str]:
    """뜻 단위 자막: 문장부호에서 끊고 공백 제외 12자를 넘으면 어절에서 끊는다. keep 은 안 쪼갠다."""
    nb = " "
    if keep:
        text = text.replace(keep, keep.replace(" ", nb))
    out: list[str] = []
    for clause in re.split(r"(?<=[.,?!])\s+", text.strip()):
        cur: list[str] = []
        for w in clause.split(" "):
            if cur and len("".join(cur + [w])) > config.MOTION_CAPTION_MAX_CHARS:
                out.append(" ".join(cur)); cur = []
            cur.append(w)
        if cur:
            out.append(" ".join(cur))
    return [c for c in out if c.strip()]


_LB_CSS = """      .lb {{ position: absolute; left: 0; right: 0; background: #04060b; z-index: 4; }}
      #lb-top {{ top: 0; height: 320px; border-bottom: 6px solid #ffe000; }}
      #lb-bot {{ top: 1330px; bottom: 0; border-top: 6px solid #1d2842; }}
      #lb-title {{ position: absolute; left: 40px; right: 40px; top: 150px; text-align: center; font-family: "PretendardBlack"; line-height: 1.08; letter-spacing: -0.02em; word-break: keep-all; }}
      #lb-title .l1 {{ display: block; font-size: 62px; color: #ffffff; }}
      #lb-title .l2 {{ display: block; font-size: 74px; color: #ffe000; }}
"""
_LB_DOM = """      <div class="lb" id="lb-top" data-layout-allow-safe-zone>
        <div id="lb-title" data-layout-allow-safe-zone><span class="l1">{l1}</span><span class="l2">{l2}</span></div>
      </div>
      <div class="lb" id="lb-bot" data-layout-ignore></div>
"""
# 대화형: 검은 레터박스 대신 밝은 무대 위에 뜬 머리 제목 카드(y<=320 — 템플릿 무대 y≈322~1112 는 그대로).
#   출연진 패널은 cast.html 안에 있다(캐릭터와 같은 등장 타임라인). 화자 자막(z6)은 무대와 패널 사이.
_HD_CSS = """      #hd-card {{ position: absolute; left: 40px; right: 40px; top: 44px; height: 246px; z-index: 4; border-radius: 32px;
        background: {panel}; border-bottom: 8px solid {accent}; box-shadow: 0 10px 28px rgba(14,26,43,0.25);
        display: flex; align-items: center; justify-content: center; }}
      #hd-title {{ text-align: center; font-family: "PretendardBlack"; line-height: 1.08; letter-spacing: -0.02em; word-break: keep-all; }}
      #hd-title .l1 {{ display: block; font-size: 62px; color: #ffffff; }}
      #hd-title .l2 {{ display: block; font-size: 74px; color: {accent}; }}
"""
_HD_DOM = """      <div id="hd-card" data-layout-allow-safe-zone>
        <div id="hd-title" data-layout-allow-safe-zone><span class="l1">{l1}</span><span class="l2">{l2}</span></div>
      </div>
"""


def _index_html(total: float, hosts: str, vos: str, sfx: str, title: list[str], *,
                cap_z: int = 5, haru: bool = False, overlays: str = "", bgm_start: float = 0) -> str:
    bgm_dur = round(total - bgm_start, 2) if bgm_start else total   # 끝 시각은 그대로 — 시작만 늦춘다
    l1 = templates.esc(title[0] if title else "")
    l2 = templates.esc(title[1] if len(title) > 1 else "")
    if haru:
        lb_css = _HD_CSS.format(panel=config.MOTION_HARU_PANEL_COLOR, accent=config.MOTION_HARU_TITLE_ACCENT)
        lb_dom = _HD_DOM.format(l1=l1, l2=l2)
    else:
        lb_css, lb_dom = _LB_CSS.format(), _LB_DOM.format(l1=l1, l2=l2)
    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="{GSAP}"></script>
    <style>
      @font-face {{ font-family: "PretendardBlack"; src: url("assets/fonts/Pretendard-Black.otf"); }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #eef1f6; }}
      #root {{ width: 100%; height: 100%; position: relative; }}
      #bg {{ position: absolute; inset: 0; background: radial-gradient(120% 60% at 50% 38%, #ffffff 0%, #eef1f6 75%); }}
{lb_css}    </style>
  </head>
  <body>
    <!-- engine/motion/build.py 가 생성 — 직접 고치지 말 것 -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
      <div id="bg"></div>
{hosts}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html"
        data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="captions"
        data-width="1080" data-height="1920" style="z-index:{cap_z}"></div>
{lb_dom}{overlays}{vos}
      <audio id="bgm" class="clip" src="assets/bgm.m4a" data-start="{bgm_start}" data-duration="{bgm_dur}" data-track-index="20" data-volume="{config.MOTION_BGM_VOLUME}" data-fade-in="0.3" data-fade-out="1.2"></audio>
{sfx}
    </div>
    <script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
"""


_CAPTIONS = """<template>
  <style>
    #root { position: absolute; inset: 0; }
    @font-face { font-family: "PretendardXB"; src: url("assets/fonts/Pretendard-ExtraBold.otf"); }
    .cap { position: absolute; left: 60px; right: 60px; top: 1130px; text-align: center; opacity: 0; }
    .cap-t { display: inline-block; font-family: "PretendardXB", sans-serif; font-size: 62px; line-height: 1.15; color: #fff;
             padding: 6px 26px; border-radius: 18px; background: rgba(20,26,42,0.82); max-width: 900px; word-break: keep-all; }
    .hl { color: #FFE000; }
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{CAPS}
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
    function show(sel, a, b) {
      tl.fromTo(sel, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.12, ease: "power2.out" }, a);
      tl.to(sel, { opacity: 0, duration: 0.08, ease: "power2.in" }, b - 0.08);
      tl.set(sel, { opacity: 0, visibility: "hidden" }, b);
    }
{SHOW}
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


# 대화형: 아래 띠를 내려 그 위에 화자 자막(z6)·출연진(z5)을 올린다. 템플릿 무대(y≈322~1112)는 그대로.
_HARU_INDEX_CSS = "      #lb-bot { top: 1420px; }\n"
_HARU_CAPTION_CSS = """    .cap { top: 1150px; }
    .cap-who { display: inline-block; font-family: "PretendardXB", sans-serif; font-size: 32px; color: #0E1A2B; padding: 6px 18px; border-radius: 12px; margin-bottom: 10px; }
"""


def _host(cid: str, start: float, dur: float, track: int, z: int) -> str:
    return (f'      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" '
            f'data-start="{start}" data-duration="{dur}" data-track-index="{track}" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920" style="z-index:{z}"></div>\n')


def _segments(cut: dict, i: int, haru: bool) -> list[tuple[str, str]]:
    """컷 → [(화자, 말)]. 일반 설명형은 내레이터 한 덩어리(화자 "")."""
    if not haru:
        return [("", str(cut.get("narration_ko") or "").strip())]
    lines = [(str(x.get("who") or ""), str(x.get("text") or "").strip()) for x in cut.get("lines") or []]
    if not lines or any(who not in schema.SPEAKERS or not text for who, text in lines):
        # 내레이터 한 명으로 몰래 넘기지 않는다 — 화자가 틀린 영상이 나간다.
        raise ValueError(f"대화형 지시서 컷 {i} 의 대사(lines)가 없거나 화자·글이 비었다")
    return lines


def build_project(directive: dict, proj: Path, meta: dict, *,
                  tts_fn: Callable[..., float] | None = None) -> dict[str, Any]:
    """프로젝트 폴더를 만든다(렌더는 안 함). 반환: total_sec·cut_map·warnings.
    tts_fn(text, out_mp3, preset=) 은 시험·미리보기용 가짜 음성 주입 자리 — 없으면 제미나이(실패 시 잡 실패)."""
    header = directive.get("header") or {}
    cuts = [c for c in (directive.get("cuts") or []) if isinstance(c, dict)]
    if not cuts:
        raise ValueError("모션 지시서에 컷이 없다")
    (proj / "compositions").mkdir(parents=True, exist_ok=True)
    (proj / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    (proj / "assets" / "voice").mkdir(parents=True, exist_ok=True)
    (proj / "assets" / "sfx").mkdir(parents=True, exist_ok=True)
    for f in FONTS:
        shutil.copy(ROOT / "assets" / "fonts" / f, proj / "assets" / "fonts" / f)
    (proj / "assets" / "lib").mkdir(parents=True, exist_ok=True)
    shutil.copy(GSAP_SRC, proj / "assets" / "lib" / "gsap.min.js")
    for f in (ASSET_DIR / "sfx").glob("*.mp3"):
        shutil.copy(f, proj / "assets" / "sfx" / f.name)
    shutil.copy(ASSET_DIR / "bgm.m4a", proj / "assets" / "bgm.m4a")
    (proj / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}}), encoding="utf-8")
    (proj / "meta.json").write_text(json.dumps({"id": "motion", "name": "motion"}), encoding="utf-8")

    haru = schema.is_haru(directive)
    cover = header.get("cover") if haru else None
    tts = tts_fn or _tts
    warnings: list[str] = []
    hosts, vos, caps, shows, sfx_rows, cut_map, talk = [], [], [], [], [], [], []
    t0 = 0.0
    if cover:   # 표지 동안은 효과음 하나뿐 — 표지가 빠지는 시각에 끊는다. 첫 장면은 그때, 첫 대사는 lead(= 그 뒤 VO_LEAD)에 시작한다
        t0 = config.MOTION_HARU_COVER_UNTIL_SEC
        sfx_rows.append(("impact-bass-1", 0.05, t0))
    cap_pad = 0.0 if haru else 0.05   # 대화형 자막은 줄 사이에 겹치지 않게 음성 시각 그대로
    for i, c in enumerate(cuts, 1):
        sid = f"s{i}"
        voiced = []   # (화자, 말, 글자 수, 말하는 구간, 음성 길이, 장면 안 시작)
        off, spoken = config.MOTION_VO_LEAD_SEC, 0.0
        for j, (who, text) in enumerate(_segments(c, i, haru), 1):
            name = f"vo{i:02d}_{j}" if haru else f"vo{i:02d}"
            mp3 = proj / "assets" / "voice" / f"{name}.mp3"
            vo = tts(speech_text.for_speech(text) or text, str(mp3), preset=_HARU_PRESETS.get(who, "report_solo"))
            voiced.append((who, text, len(re.sub(r"\s", "", text)) or 1, speech_spans(str(mp3), vo), vo, off))
            aid = f"vo-{sid}-{j}" if haru else f"vo-{sid}"
            vos.append(f'      <audio id="{aid}" class="clip" src="assets/voice/{name}.mp3" '
                       f'data-start="{round(t0 + off, 2)}" data-duration="{round(vo - 0.01, 2)}" '
                       f'data-track-index="3" data-volume="1"></audio>')
            if haru:
                talk.append((who, t0 + off, t0 + off + vo))
            off += vo + config.MOTION_HARU_LINE_GAP_SEC
            spoken += vo
        dur = round(spoken + (config.MOTION_HARU_LINE_GAP_SEC * len(voiced) if haru else config.MOTION_SCENE_PAD_SEC), 2)
        m = c.get("motion") or {}
        tpl = str(m.get("template") or "text_card")
        cue_words = [str(w) for w in (m.get("cue_words") or [])]
        need = schema.TEMPLATE_CUES.get(tpl, 2)
        times: list[float] = []
        for w in cue_words:
            for _, text, nos, spans, _, at in voiced:   # 큐 시각은 그 낱말이 든 줄의 음성 기준
                k = text.find(w)
                if k >= 0:
                    times.append(round(at + char_to_time(spans, len(re.sub(r"\s", "", text[:k])) / nos), 2))
                    break
            else:
                warnings.append(f"motion_cue_missing:{i}:{w}")

        def cue(n: int, _t: list[float] = times, _d: float = dur, _need: int = need) -> float:
            # 큐 낱말이 모자라면 장면을 고르게 나눈 시각(코덱스: 누락 시 비례 폴백)
            return _t[n] if n < len(_t) else round(_d * (n + 1) / (_need + 1), 2)

        html = templates.render_scene(sid, tpl, m.get("slots") or {}, cue, dur, str(m.get("source") or ""))
        (proj / "compositions" / f"{sid}.html").write_text(html, encoding="utf-8")
        hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
                     f'data-start="{round(t0, 2)}" data-duration="{dur}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:2"></div>')
        # 자막 — 음성 한 덩어리(컷 또는 대사 줄)마다 뜻 단위로 자른다
        cap_no = 0
        for who, text, nos, spans, _, at in voiced:
            keep = next((w for w in cue_words if w in text), "") if haru else (cue_words[0] if cue_words else "")
            tag = (f'<span class="cap-who" style="background:{haru_cast.COLORS[who]}">{haru_cast.NAMES[who]}</span><br>'
                   if haru else "")
            pos = 0
            for ch in caption_chunks(text, keep):
                n = len(re.sub(r"\s", "", ch))
                a = t0 + at + char_to_time(spans, pos / nos)
                pos += n
                b = t0 + at + char_to_time(spans, pos / nos)
                body = templates.esc(ch.rstrip(".,")).replace(" ", " ")
                if keep and keep in body:
                    body = body.replace(keep, f'<span class="hl">{templates.esc(keep)}</span>', 1)
                cap_no += 1
                cid = f"cap-{i}-{cap_no}"
                mark = " data-layout-allow-safe-zone" if haru else ""   # 이름표+글 두 단은 릴스 아래 안전선을 조금 넘는다
                caps.append(f'    <div id="{cid}" class="cap"{mark}>{tag}<span class="cap-t">{body}</span></div>')
                shows.append(f'    show("#{cid}", {round(a - cap_pad, 2)}, {round(b + cap_pad, 2)});')
        if i > 1:
            sfx_rows.append((_CUT_SFX[i % 3], t0 - 0.1))
        for n, name in enumerate(_CUE_SFX.get(tpl, ())[:max(len(times), 1)]):
            sfx_rows.append((name, t0 + cue(n)))
        cut_map.append({"cut_no": i, "start_sec": round(t0, 2), "end_sec": round(t0 + dur, 2), "template": tpl})
        t0 += dur

    # 출처 끝 카드(고정)
    sid = f"s{len(cuts) + 1}"
    (proj / "compositions" / f"{sid}.html").write_text(templates.end_card(sid, meta), encoding="utf-8")
    hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
                 f'data-start="{round(t0, 2)}" data-duration="{config.MOTION_END_CARD_SEC}" data-track-index="1" '
                 f'data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:2"></div>')
    sfx_rows.append(("whoosh-short", t0 - 0.1))
    cut_map.append({"cut_no": len(cuts) + 1, "start_sec": round(t0, 2),
                    "end_sec": round(t0 + config.MOTION_END_CARD_SEC, 2), "template": "end_card"})
    total = round(t0 + config.MOTION_END_CARD_SEC, 2)

    lanes: dict[int, float] = {}
    sfx_tags = []
    for k, (name, at, *cap) in enumerate(sfx_rows):
        a = round(max(0.0, at), 2)
        d = round(_dur(str(proj / "assets" / "sfx" / f"{name}.mp3")) - 0.01, 2)
        fade = ""
        if cap and a + d > cap[0]:   # 표지 효과음: 표지 밖으로 새지 않게 자르고 끝을 줄인다
            d, fade = round(cap[0] - a, 2), f' data-fade-out="{config.MOTION_HARU_COVER_FADE_SEC}"'
        lane = next((ln for ln in range(4, 12) if lanes.get(ln, -1.0) <= a), 11)
        lanes[lane] = a + d
        sfx_tags.append(f'      <audio id="sfx-{k}" class="clip" src="assets/sfx/{name}.mp3" data-start="{a}" '
                        f'data-duration="{d}" data-track-index="{lane}" data-volume="{_SFX_VOL.get(name, 0.35)}"{fade}></audio>')
    captions = _CAPTIONS.replace("  </style>", _HARU_CAPTION_CSS + "  </style>", 1) if haru else _CAPTIONS
    (proj / "compositions" / "captions.html").write_text(
        captions.replace("{CAPS}", "\n".join(caps)).replace("{SHOW}", "\n".join(shows)), encoding="utf-8")
    title = [str(x) for x in (header.get("title_lines") or [])][:2]
    layout: dict[str, Any] = {}
    if haru:
        (proj / "compositions" / "cast.html").write_text(
            haru_cast.cast_html(talk, total, config.MOTION_HARU_COVER_UNTIL_SEC if cover else 0.0), encoding="utf-8")
        overlays = _host("cast", 0, total, 12, 5)
        if cover:
            (proj / "compositions" / "cover.html").write_text(templates.cover_html(cover), encoding="utf-8")
            overlays += _host("cover", 0, config.MOTION_HARU_COVER_UNTIL_SEC, 13, 50)
        # 표지 동안(0~lead)은 효과음만 — BGM 은 첫 대사와 함께 시작한다
        layout = {"cap_z": 6, "haru": True, "overlays": overlays,
                  "bgm_start": config.MOTION_HARU_LEAD_SEC if cover else 0}
    (proj / "index.html").write_text(_index_html(total, "\n".join(hosts), "\n".join(vos), "\n".join(sfx_tags), title,
                                                 **layout), encoding="utf-8")
    return {"total_sec": total, "cut_map": cut_map, "warnings": warnings}


def first_frame(mp4: str, png: str) -> str:
    """섬네일 = 영상 첫 프레임(대화형은 표지가 첫 프레임부터 완성돼 있다)."""
    p = _run(["ffmpeg", "-y", "-v", "error", "-i", mp4, "-frames:v", "1", png])
    if p.returncode != 0 or not os.path.exists(png):
        raise RuntimeError(f"섬네일 추출 실패: {p.stderr[-300:]}")
    return png


def render(directive: dict, work_dir: str, meta: dict, lang: str = "ko") -> dict[str, Any]:
    """지시서 → 최종 mp4. 반환: {"mp4", "total_sec", "cut_map", "warnings", "thumbnail"}."""
    if lang not in config.MOTION_LANGS:
        raise ValueError(f"모션그래픽은 {config.MOTION_LANGS} 만 지원한다(요청 {lang}) — 장면 글자가 한국어다")
    work = Path(work_dir).resolve()   # hyperframes 는 proj 에서 돈다 — 상대경로면 출력이 proj 안쪽에 생긴다
    proj = work / "motion_proj"
    info = build_project(directive, proj, meta)
    raw = proj / "raw.mp4"
    npx = shutil.which("npx") or "npx"
    # 외부 패키지(npx)에 키·토큰·DB 주소를 넘기지 않는다 — 리포트 워커 환경에는 서비스 키가 있다(공용 차단 목록).
    p = _run([npx, "--yes", config.MOTION_HYPERFRAMES_PKG, "render", "-o", str(raw)], cwd=str(proj),
             timeout=config.MOTION_RENDER_TIMEOUT_SEC, env=hf_render._env())
    if p.returncode != 0 or not raw.exists():
        raise RuntimeError(f"hyperframes 렌더 실패(rc={p.returncode}): {(p.stderr or p.stdout)[-600:]}")
    out = work / "final.mp4"
    q = _run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-c:v", "copy", "-af", config.MOTION_LOUDNORM,
              "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(out)])
    if q.returncode != 0:
        raise RuntimeError(f"음량 정규화 실패: {q.stderr[-300:]}")
    thumb: str | None = None
    try:
        thumb = first_frame(str(out), str(work / "thumb.png"))
    except RuntimeError as exc:   # 음성 값을 이미 쓴 완성 영상은 버리지 않는다 — 경고로 남긴다
        log.warning("%s", exc)
        info.setdefault("warnings", []).append("motion_thumbnail_failed")
    log.info("모션 렌더 완료: %.1f초 · 컷 %d · 경고 %d", info["total_sec"], len(info["cut_map"]), len(info["warnings"]))
    return {"mp4": str(out), "thumbnail": thumb, **info}
