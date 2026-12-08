"""하나 박사 대화형(haru) 지시서 → HyperFrames 프로젝트 → mp4. 리포트·논문 공용.

손작업 정답 샘플: assets/templates/haru-shorts/tools/build_shorts.py · episodes/report_hana_vlcc.py(R4).
스타일 정본: docs/plans/2026-12-06-핸드오프-하루대화형-스타일-엔진반영.md (표지 0.3초·제목 패널·하단 출처 줄 없음·자막 규칙·속도).

층(아래→위): 장면 배경(예상 이미지, 2.5D 층 분리면 층별 움직임+효과) · 어두운 덮개 · 컷 템플릿 무대(어두운 테마)
· 제목 패널 · 출연진(하나 박사·궁금이) · 자막(화자 이름표) · 표지(0.3초).
돈 드는 것: 줄마다 제미나이 음성, 배경 그림·배경판(prepare_backgrounds — fetch 가 캐시·원장을 맡는다).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any, Callable

from .. import config, hf_render, scene_layers, speech_text
from ..util import log
from . import build as mb
from . import schema, templates
from .hana_svg import hana_svg

C = dict(bg="#0E1A2B", ink="#F4F1EA", dim="#8EA0B8", yel="#FFD23F", red="#E8202E", blu="#4EA8FF")
NAME = {"host": "하나 박사", "guest": "궁금이"}
COL = {"host": C["yel"], "guest": C["blu"]}
FONTS = ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf")

# TTS(text, who, out_mp3, speed_mult) -> 길이(초). 시험·미리보기는 가짜/캐시 함수를 넣는다.
Tts = Callable[[str, str, str, float], float]


def gemini_line_tts(text: str, who: str, out_mp3: str, mult: float) -> float:
    """제미나이 한 줄 → 앞뒤 무음 깎은 48kHz mp3. 실패하면 예외(잡 실패 — 무음·Edge 폴백 금지)."""
    from ..providers import gemini_tts
    preset = config.HARU_TTS_HOST_PRESET if who == "host" else config.HARU_TTS_GUEST_PRESET
    speed = config.GEMINI_TTS_PRESETS[preset]["speed"] * mult
    raw = out_mp3 + ".raw.wav"
    last: Exception | None = None
    for _ in range(config.MOTION_TTS_RETRIES + 1):
        try:
            gemini_tts.synthesize(speech_text.for_speech(text) or text, raw, preset=preset, speed=speed)
            break
        except gemini_tts.GeminiTTSAuthError:
            raise
        except Exception as exc:  # noqa: BLE001 — 일시 오류는 재시도
            last = exc
    else:
        raise RuntimeError(f"대화형 TTS 실패: {last}")
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")
    p = mb._run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", trim, "-ar", "48000", "-b:a", "128k", out_mp3])
    if p.returncode != 0:
        raise RuntimeError(f"대화형 TTS 변환 실패: {p.stderr[-200:]}")
    Path(raw).unlink(missing_ok=True)
    return mb._dur(out_mp3)


def line_speed(line: dict) -> float:
    """숫자가 몰린 줄(숫자 2개 이상)은 더 빠르게 — 운영자 2026-12-05(금액 줄 ×1.2)."""
    return config.HARU_SPEED_NUMBERS if len(schema.numbers_in(str(line.get("text") or ""))) >= 2 else config.HARU_SPEED


def caption_chunks(text: str, a: float, b: float) -> list[tuple[float, float, str]]:
    """문장부호·글자 수로 자른 덩어리를 글자 비율로 시간 배분(손작업 build_v2.cap_chunks 와 같은 규칙)."""
    limit = config.HARU_CAPTION_MAX_CHARS
    parts, cur = [], ""
    for w in re.split(r"(?<=[,.?!])\s+", text.strip()):
        for tok in w.split(" "):
            if cur and len((cur + tok).replace(" ", "")) > limit:
                parts.append(cur)
                cur = tok
            else:
                cur = f"{cur} {tok}".strip()
        if cur and re.search(r"[,.?!]$", cur):
            parts.append(cur)
            cur = ""
    if cur:
        parts.append(cur)
    tot = sum(len(p) for p in parts) or 1
    out, x = [], a
    for p in parts:
        dd = (b - a) * len(p) / tot
        out.append((x, x + dd, p))
        x += dd
    return out


# ── 배경(예상 이미지 + 층) ────────────────────────────────────

Fetch = Callable[[int, dict, Path], dict]   # (배경 번호, 배경 칸, 작업 폴더) -> {"img": path, "layers": dir|None}


def prepare_backgrounds(header: dict, work: Path, fetch: Fetch | None) -> dict[str, dict]:
    """header.backgrounds → {key: {"img", "layers"}}. fetch 가 없으면 배경 없음(단색) — 0원 미리보기."""
    out: dict[str, dict] = {}
    if fetch is None:
        return out
    for i, bg in enumerate(header.get("backgrounds") or []):
        key = str(bg.get("key") or "")
        if key and key not in out:
            out[key] = fetch(i, bg, work)
    return out


def bg_spans(cuts: list[dict], cut_t: list[tuple[float, float]], total: float) -> list[tuple[str, float, float]]:
    """연달아 같은 배경을 쓰는 컷은 한 구간으로 — (key, 시작, 끝). 배경 없는 컷은 앞 배경을 이어 쓴다."""
    spans: list[list] = []
    for c, (a, b) in zip(cuts, cut_t):
        k = str(c.get("bg") or "") or (spans[-1][0] if spans else "")
        if not k:
            continue
        if spans and spans[-1][0] == k:
            spans[-1][2] = b
        else:
            spans.append([k, a, b])
    if spans:
        spans[0][1] = 0.0
        spans[-1][2] = total
    return [(k, a, b) for k, a, b in spans]


def _bg_html(spans: list[tuple[str, float, float]], assets: dict[str, dict], layers_by_key: dict[str, dict]) -> tuple[str, str, str]:
    css, body, js = "", "", ""
    any_layer = False
    for i, (k, a, b) in enumerate(spans):
        info = assets.get(k) or {}
        bid = f"bg{i}"
        lay = layers_by_key.get(k) or {}
        ldir = info.get("layers")
        if ldir:
            any_layer = True
            has_smoke = (Path(ldir) / "smoke.png").exists()
            body += (f'<div id="{bid}" class="bgl" style="overflow:hidden">'
                     f'{scene_layers.layer_markup(bid, f"assets/bg/{k}", lay, has_smoke)}</div>')
            css += scene_layers.layer_origin_css(bid, lay)
            js += f"tl.fromTo('#{bid}',{{opacity:0}},{{opacity:1,duration:0.4}},{a:.3f});"
            js += scene_layers.layer_js(bid, a, b, lay, has_smoke, seed=7 + i)
        elif info.get("img"):
            body += f'<img id="{bid}" class="bgl" src="assets/bg/{k}.png" data-layout-allow-overlap>'
            js += (f"tl.fromTo('#{bid}',{{opacity:0}},{{opacity:1,duration:0.4}},{a:.3f});"
                   f"tl.fromTo('#{bid}',{{scale:1.04}},{{scale:1.12,duration:{b - a:.3f},ease:'none'}},{a:.3f});")
        else:
            continue
        if i < len(spans) - 1:
            js += f"tl.to('#{bid}',{{opacity:0,duration:0.3}},{b - 0.3:.3f});"
    if any_layer:
        css += scene_layers.layer_css()
    return css, body, js


# ── 조립 ─────────────────────────────────────────────────────

def _fit_px(text: str, width: float, cap: int) -> int:
    """한 줄이 width 를 안 넘는 글자 크기(한글 ≈0.95em, 숫자·영문 ≈0.58em)."""
    em = sum(0.95 if ord(ch) > 0x2E80 else 0.58 for ch in text) or 1.0
    return min(cap, int(width / em))


def _chart_card(chart: dict) -> str:
    """반투명 그래프 카드(900×520, 손작업 thumbs/make_r4.py). 값 검증은 schema._cover_chart 가 끝냈다 — 그리기만 한다."""
    esc = templates.esc
    series = chart["series"]
    n = len(series)
    # 막대 2개는 가운데를 비워 화살표·×N 이 값 라벨과 겹치지 않게 한다.
    centers, box = ((190.0, 710.0), 340.0) if n == 2 else (tuple(20 + 860 / n * (i + 0.5) for i in range(n)), 860 / n)
    top = max(s["value"] for s in series) or 1.0
    out = f'<div class="cvc"><div class="cch">{esc(chart.get("title"))}</div>'
    for i, (s, x) in enumerate(zip(series, centers)):
        h = max(8, round(300 * s["value"] / top))
        last = " last" if i == n - 1 else ""
        bw = min(200, int(box * 0.62))
        out += (f'<div class="ccb{last}" style="left:{x - bw / 2:.0f}px;width:{bw}px;height:{h}px"></div>'
                f'<div class="ccv{last}" style="left:{x - box / 2:.0f}px;width:{box:.0f}px;bottom:{70 + h + 10}px;'
                f'font-size:{_fit_px(s["text"], box - 6, 56)}px">{esc(s["text"])}</div>'
                f'<div class="ccl" style="left:{x - box / 2:.0f}px;width:{box:.0f}px;'
                f'font-size:{_fit_px(s["label"], box - 6, 34)}px">{esc(s["label"])}</div>')
    if chart.get("ratio"):
        times = f'×{chart["ratio"]}'
        out += (f'<svg width="180" height="188" viewBox="0 0 250 260" class="cca">'
                f'<line x1="30" y1="235" x2="185" y2="80" stroke="{C["yel"]}" stroke-width="34" stroke-linecap="round"/>'
                f'<polygon points="235,25 218,128 130,42" fill="{C["yel"]}"/></svg>'
                f'<div class="ccx" style="font-size:{_fit_px(times, 180, 96)}px">{esc(times)}</div>')
    return out + '</div>'


def _cover_html(header: dict, first_bg: str) -> tuple[str, str]:
    """표지 = 섬네일 = 첫 화면(0.3초). 배경 그림 + 빨간 태그 + 제목 3줄 + 질문 스티커 + (검증된 값이 있으면) 그래프 카드."""
    cv = header.get("cover") or {}
    lines = [str(x) for x in (cv.get("lines") or header.get("title_lines") or [])][:3]
    punch = str(cv.get("highlight") or "")
    esc = templates.esc
    rows = []
    for j, ln in enumerate(lines):
        body = esc(ln)
        if punch and punch in ln:
            body = body.replace(esc(punch), f'<b>{esc(punch)}</b>', 1)
        rows.append(f'<div class="cl{j}">{body}</div>')
    img = f'<img src="assets/bg/{first_bg}.png">' if first_bg else ""
    sticker = esc(cv.get("sticker") or "")
    # 저장된 옛 지시서를 다시 렌더할 때도 스위치를 따른다(정규화를 거치지 않는다).
    chart = cv.get("chart") if config.HARU_COVER_CHART_ENABLED else None
    html = (f'<div id="cv" data-layout-allow-overlap>{img}<div class="cvd"></div>'
            f'<div class="cvt">{esc(cv.get("tag") or header.get("tag") or "")}</div>'
            f'<div class="cvl">{"".join(rows)}</div>'
            + (f'<div class="cvs">{sticker}</div>' if sticker else "")
            + (_chart_card(chart) if chart else "") + '</div>')
    css = f"""
  #cv {{ position:absolute; inset:0; z-index:50; background:#05070F; overflow:hidden; }}
  #cv img {{ position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }}
  #cv .cvd {{ position:absolute; inset:0; background:linear-gradient(180deg,rgba(0,0,0,.75) 0%,rgba(0,0,0,.2) 45%,rgba(0,0,0,.25) 65%,rgba(0,0,0,.8) 100%); }}
  #cv .cvt {{ position:absolute; left:50%; top:150px; transform:translateX(-50%); font-size:42px; font-weight:900; color:#fff; background:{C['red']}; padding:8px 26px; border-radius:14px; white-space:nowrap; }}
  #cv .cvl {{ position:absolute; left:40px; right:40px; top:260px; text-align:center; color:#fff; font-weight:900; letter-spacing:-0.03em; word-break:keep-all; text-shadow:0 8px 0 rgba(0,0,0,.55); }}
  #cv .cl0 {{ font-size:64px; }} #cv .cl1 {{ font-size:110px; line-height:1.1; }} #cv .cl2 {{ font-size:70px; }}
  #cv .cvl b {{ color:{C['yel']}; font-size:140px; }}
  #cv .cvs {{ position:absolute; left:50%; top:{680 if chart else 1330}px; transform:translateX(-50%) rotate(-4deg); background:{C['yel']}; color:#0E1A2B; font-size:52px; font-weight:900; padding:14px 34px; border-radius:20px; white-space:nowrap; }}"""
    if chart:
        css += f"""
  #cv .cvc {{ position:absolute; left:90px; top:880px; width:900px; height:520px; border-radius:28px; background:rgba(10,16,28,.32); border:2px solid rgba(255,255,255,.35); color:#fff; font-weight:900; }}
  #cv .cvc div, #cv .cvc svg {{ position:absolute; white-space:nowrap; }}
  #cv .cch {{ left:40px; top:26px; font-size:36px; font-weight:800; text-shadow:0 3px 8px #000; }}
  #cv .ccb {{ bottom:70px; border-radius:12px 12px 0 0; background:#8A97AE; }}
  #cv .ccb.last {{ background:{C['red']}; box-shadow:0 0 40px {C['red']}88; }}
  #cv .ccv {{ text-align:center; text-shadow:0 3px 10px #000; }} #cv .ccv.last {{ color:{C['yel']}; }}
  #cv .ccl {{ bottom:20px; text-align:center; font-weight:800; text-shadow:0 3px 8px #000; }}
  #cv .cca {{ left:360px; top:250px; filter:drop-shadow(0 6px 10px rgba(0,0,0,.7)); }}
  #cv .ccx {{ left:360px; width:180px; top:140px; text-align:center; color:{C['yel']}; text-shadow:0 4px 10px #000; }}"""
    return css, html


def build_project(directive: dict, proj: Path, meta: dict, *, tts: Tts = gemini_line_tts,
                  fetch: Fetch | None = None) -> dict[str, Any]:
    """프로젝트 폴더를 만든다(렌더는 안 함). 반환: total_sec·cut_map·warnings."""
    header = directive.get("header") or {}
    cuts = [c for c in (directive.get("cuts") or []) if isinstance(c, dict) and c.get("lines")]
    if not cuts:
        raise ValueError("대화형 지시서에 대사가 없다")
    for sub in ("compositions", "assets/fonts", "assets/voice", "assets/sfx", "assets/lib", "assets/bg"):
        (proj / sub).mkdir(parents=True, exist_ok=True)
    for f in FONTS:
        shutil.copy(mb.ROOT / "assets" / "fonts" / f, proj / "assets" / "fonts" / f)
    shutil.copy(mb.GSAP_SRC, proj / "assets" / "lib" / "gsap.min.js")
    for f in (mb.ASSET_DIR / "sfx").glob("*.mp3"):
        shutil.copy(f, proj / "assets" / "sfx" / f.name)
    (proj / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}}), encoding="utf-8")
    (proj / "meta.json").write_text(json.dumps({"id": "haru", "name": "haru"}), encoding="utf-8")

    # 배경 그림·층(돈은 fetch 가 쓴다 — 캐시가 있으면 0)
    assets = prepare_backgrounds(header, proj, fetch)
    layers_by_key = {str(b.get("key")): (b.get("layer") or {}) for b in (header.get("backgrounds") or [])}
    for k, info in assets.items():
        if info.get("img"):
            shutil.copy(info["img"], proj / "assets" / "bg" / f"{k}.png")
        if info.get("layers"):
            (proj / "assets" / "bg" / k).mkdir(parents=True, exist_ok=True)
            for f in ("plate", "object", "smoke"):
                src = Path(info["layers"]) / f"{f}.png"
                if src.exists():
                    shutil.copy(src, proj / "assets" / "bg" / k / f"{f}.png")

    # 음성 → 줄 시각
    warnings: list[str] = []
    t = config.HARU_LEAD_SEC
    rows: list[tuple[int, dict, float, float]] = []   # (컷 번호, 줄, 시작, 끝)
    audios, cut_t = [], []
    n = 0
    for ci, c in enumerate(cuts, 1):
        a0 = t
        for ln in c["lines"]:
            who = "guest" if ln.get("who") == "guest" else "host"
            mp3 = proj / "assets" / "voice" / f"l{n:02d}.mp3"
            d = round(tts(str(ln["text"]), who, str(mp3), line_speed(ln)), 3)
            rows.append((ci, {**ln, "who": who}, t, t + d))
            audios.append(f'<audio id="vo{n}" class="clip" src="assets/voice/l{n:02d}.mp3" data-start="{t:.3f}" '
                          f'data-duration="{d:.3f}" data-track-index="3" data-volume="1"></audio>')
            t += d + config.HARU_LINE_GAP_SEC
            n += 1
        cut_t.append((a0 if ci > 1 else 0.0, t))
    total = round(t + config.HARU_TAIL_SEC, 3)
    cut_t[-1] = (cut_t[-1][0], total)

    # 컷 템플릿 장면(어두운 테마, 위쪽 무대)
    hosts, sfx_rows, cut_map = [], [], []
    for ci, (c, (a, b)) in enumerate(zip(cuts, cut_t), 1):
        sid = f"s{ci}"
        m = c.get("motion") or {}
        tpl = str(m.get("template") or "text_card")
        cue_words = [str(w) for w in (m.get("cue_words") or [])]
        mine = [(ln, la, lb) for k, ln, la, lb in rows if k == ci]
        times: list[float] = []
        for w in cue_words:
            hit = next(((ln, la, lb) for ln, la, lb in mine if w in str(ln["text"])), None)
            if not hit:
                warnings.append(f"haru_cue_missing:{ci}:{w}")
                continue
            ln, la, lb = hit
            txt = str(ln["text"])
            times.append(round(la - a + (lb - la) * txt.find(w) / max(1, len(txt)), 2))
        dur = round(b - a, 2)
        need = schema.TEMPLATE_CUES.get(tpl, 2)

        def cue(k: int, _t: list[float] = times, _d: float = dur, _n: int = need) -> float:
            return _t[k] if k < len(_t) else round(_d * (k + 1) / (_n + 1), 2)

        html = templates.render_scene(sid, tpl, m.get("slots") or {}, cue, dur, "", theme="dark")
        (proj / "compositions" / f"{sid}.html").write_text(html, encoding="utf-8")
        hosts.append(f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
                     f'data-start="{a:.3f}" data-duration="{dur}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:3"></div>')
        if ci > 1:
            sfx_rows.append((mb._CUT_SFX[ci % 3], a - 0.1))
        for k, name in enumerate(mb._CUE_SFX.get(tpl, ())[:max(len(times), 1)]):
            sfx_rows.append((name, a + cue(k)))
        cut_map.append({"cut_no": ci, "start_sec": round(a, 2), "end_sec": round(b, 2), "template": tpl,
                        "bg": str(c.get("bg") or "")})

    # 배경·덮개·제목 패널·표지 = 'frame' 컴포지션
    spans = bg_spans(cuts, cut_t, total)
    bcss, bbody, bjs = _bg_html(spans, assets, layers_by_key)
    first_bg = spans[0][0] if spans and (assets.get(spans[0][0]) or {}).get("img") else ""
    ccss, cbody = _cover_html(header, first_bg)
    tl_ = [templates.esc(x) for x in (header.get("title_lines") or [])][:2]
    head = f'{tl_[0] if tl_ else ""}<br><span style="color:{C["yel"]}">{tl_[1] if len(tl_) > 1 else ""}</span>'
    tp = config.HARU_TITLE_PANEL
    tag = templates.esc(header.get("tag") or "")
    disc = templates.esc(header.get("disclaimer") or "")
    last_a = cut_t[-1][0]
    frame = f"""<template>
  <style>
  #root {{ position:absolute; inset:0; font-family:'PretendardHF'; color:{C['ink']}; overflow:hidden; background:{C['bg']}; }}
  .bgl {{ position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover; opacity:0; z-index:1; }}
  #shade {{ position:absolute; inset:0; z-index:2; background:linear-gradient(180deg,rgba(8,12,22,.82) 0%,rgba(8,12,22,.45) 30%,rgba(8,12,22,.35) 50%,rgba(8,12,22,.8) 62%,rgba(8,12,22,.95) 100%); }}
  #hbar {{ position:absolute; left:{tp['left']}px; top:{tp['top']}px; width:{tp['w']}px; height:{tp['h']}px; border-radius:32px; background:rgba(6,10,20,.8); border-bottom:6px solid {C['yel']}; box-shadow:0 12px 30px rgba(0,0,0,.45); z-index:4; }}
  #tag {{ position:absolute; left:0; width:1080px; top:112px; text-align:center; z-index:6; }}
  #tag span {{ display:inline-block; background:#3DDC97; color:#0E1A2B; font-size:34px; font-weight:900; padding:8px 22px; border-radius:14px; }}
  #head {{ position:absolute; left:0; width:1080px; top:190px; text-align:center; font-size:84px; font-weight:900; line-height:1.18; letter-spacing:-0.02em; z-index:5; text-shadow:0 8px 0 rgba(0,0,0,.45); word-break:keep-all; }}
  #disc {{ position:absolute; left:0; width:1080px; top:1135px; text-align:center; z-index:5; font-size:30px; font-weight:700; color:{C['dim']}; opacity:0; }}
  {bcss}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    {bbody}<div id="shade"></div><div id="hbar" data-layout-allow-overlap></div>
    <div id="tag">{f'<span>{tag}</span>' if tag else ''}</div><div id="head">{head}</div>
    <div id="disc">{disc}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#head',{{opacity:0,scale:1.5}},{{opacity:1,scale:1,duration:0.26,ease:'back.out(2.2)'}},0.03);
    {bjs}
    tl.to('#disc',{{opacity:1,duration:0.3}},{last_a + 0.3:.3f});
    window.__timelines["frame"] = tl;
  </script>
</template>
"""
    (proj / "compositions" / "frame.html").write_text(frame, encoding="utf-8")
    (proj / "compositions" / "cover.html").write_text(f"""<template>
  <style>#root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}{ccss}</style>
  <div id="root" data-composition-id="cover" data-width="1080" data-height="1920">{cbody}</div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.to('#cv',{{opacity:0,duration:0.1}},{config.HARU_COVER_UNTIL - 0.1:.2f});tl.set('#cv',{{visibility:'hidden',display:'none'}},{config.HARU_COVER_UNTIL:.2f});
    window.__timelines["cover"] = tl;
  </script>
</template>
""", encoding="utf-8")

    # 자막(화자 이름표)
    groups, cjs = [], []
    k = 0
    for _, ln, la, lb in rows:
        for a, b, p in caption_chunks(str(ln.get("caption") or ln["text"]), la, lb):
            groups.append(f'<div id="cap{k}" class="cg"><span class="who" style="background:{COL[ln["who"]]}">{NAME[ln["who"]]}</span>'
                          f'<br><span class="tx">{templates.esc(p)}</span></div>')
            cjs.append(f"tl.fromTo('#cap{k}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.1}},{a:.3f});"
                       f"tl.to('#cap{k}',{{opacity:0,duration:0.08}},{b - 0.08:.3f});tl.set('#cap{k}',{{opacity:0,visibility:'hidden'}},{b:.3f});")
            k += 1
    (proj / "compositions" / "captions.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    .cg {{ position:absolute; left:30px; right:30px; top:1190px; text-align:center; opacity:0; }}
    .who {{ display:inline-block; color:#0E1A2B; font-size:30px; font-weight:900; padding:6px 16px; border-radius:12px; margin-bottom:10px; }}
    .tx {{ display:inline-block; word-break:keep-all; text-wrap:balance; background:rgba(8,14,24,0.85); color:#fff; font-size:{config.HARU_CAPTION_FONT_PX}px; font-weight:800; padding:12px 30px; border-radius:20px; line-height:1.25; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
    {''.join(groups)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {''.join(cjs)}
    window.__timelines["captions"] = tl;
  </script>
</template>
""", encoding="utf-8")

    # 출연진(입·몸 움직임, 깜빡임) — 표지가 빠진 뒤 등장
    tjs = ["tl.set('#hana-m',{scaleY:0.35,transformOrigin:'50% 0%'},0);tl.set('#cb-m',{scaleY:0.3},0);"]
    for _, ln, a, b in rows:
        nn = max(1, int((b - a) / 0.14)) | 1
        m_, f_ = ("#hana-m", "#ca-f") if ln["who"] == "host" else ("#cb-m", "#cb-f")
        tjs.append(f"tl.to('{m_}',{{scaleY:1.15,duration:0.07,yoyo:true,repeat:{nn},ease:'none'}},{a:.3f});"
                   f"tl.to('{f_}',{{y:-8,duration:0.14,yoyo:true,repeat:{max(1, nn // 2) | 1},ease:'sine.inOut'}},{a:.3f});")
    bt = 1.2
    while bt < total - 0.5:
        tjs.append(f"tl.to('#hana-eyes',{{scaleY:0.1,transformOrigin:'50% 50%',duration:0.06,yoyo:true,repeat:1}},{bt:.2f});")
        bt += 3.7
    tjs.append(f"tl.fromTo('#ca-f, #ca-n, #cb-f, #cb-n',{{opacity:0}},{{opacity:1,duration:0.2}},{config.HARU_COVER_UNTIL:.2f});")
    (proj / "compositions" / "cast.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    #ca-f {{ position:absolute; left:60px; top:1455px; width:180px; height:216px; }}
    #ca-n {{ position:absolute; left:60px; top:1672px; width:180px; text-align:center; font-size:30px; font-weight:900; color:{C['yel']}; }}
    #cb-f {{ position:absolute; left:760px; top:1525px; width:140px; height:140px; border-radius:50%; background:{C['blu']}; }}
    #cb-f .e {{ position:absolute; top:50px; width:16px; height:24px; border-radius:8px; background:#0E1A2B; }}
    #cb-f .gl {{ position:absolute; top:42px; width:42px; height:38px; border:5px solid #0E1A2B; border-radius:12px; }}
    #cb-m {{ position:absolute; left:50px; top:94px; width:40px; height:16px; border-radius:0 0 20px 20px; background:#0E1A2B; transform-origin:50% 0; }}
    #cb-n {{ position:absolute; left:760px; top:1672px; width:140px; text-align:center; font-size:30px; font-weight:900; color:{C['blu']}; }}
  </style>
  <div id="root" data-composition-id="cast" data-width="1080" data-height="1920">
    <div id="ca-f">{hana_svg("hana", 180)}</div><div id="ca-n">{NAME['host']}</div>
    <div id="cb-f"><div class="e" style="left:40px"></div><div class="e" style="left:84px"></div><div class="gl" style="left:18px"></div><div class="gl" style="left:76px"></div><div id="cb-m"></div></div>
    <div id="cb-n">{NAME['guest']}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {''.join(tjs)}
    window.__timelines["cast"] = tl;
  </script>
</template>
""", encoding="utf-8")

    # 효과음
    lanes: dict[int, float] = {}
    sfx_tags = []
    for j, (name, at) in enumerate(sfx_rows):
        a = round(max(0.0, at), 2)
        d = round(mb._dur(str(proj / "assets" / "sfx" / f"{name}.mp3")) - 0.01, 2)
        lane = next((x for x in range(10, 18) if lanes.get(x, -1.0) <= a), 17)
        lanes[lane] = a + d
        sfx_tags.append(f'    <audio id="sfx{j}" class="clip" src="assets/sfx/{name}.mp3" data-start="{a}" '
                        f'data-duration="{d}" data-track-index="{lane}" data-volume="{mb._SFX_VOL.get(name, 0.35)}"></audio>')
    nl = "\n"
    (proj / "index.html").write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="{mb.GSAP}"></script>
    <style>
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Black.otf"); font-weight: 900; }}
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-ExtraBold.otf"); font-weight: 800; }}
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Bold.otf"); font-weight: 700; }}
      @font-face {{ font-family: "PretendardBlack"; src: url("assets/fonts/Pretendard-Black.otf"); }}
      html, body {{ margin:0; width:1080px; height:1920px; overflow:hidden; background:{C['bg']}; }}
    </style>
  </head>
  <body>
    <!-- engine/motion/haru.py 가 생성 — 직접 고치지 말 것 -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
    <div id="frame" data-composition-id="frame" data-composition-src="compositions/frame.html" data-start="0" data-duration="{total}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:1"></div>
{nl.join(hosts)}
    <div id="cast" data-composition-id="cast" data-composition-src="compositions/cast.html" data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:6"></div>
    <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total}" data-track-index="5" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:7"></div>
    <div id="cover" data-composition-id="cover" data-composition-src="compositions/cover.html" data-start="0" data-duration="{total}" data-track-index="6" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:9"></div>
{nl.join('    ' + x for x in audios)}
{nl.join(sfx_tags)}
    </div>
    <script>window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
""", encoding="utf-8")
    return {"total_sec": total, "cut_map": cut_map, "warnings": warnings}


def render(directive: dict, work_dir: str, meta: dict, lang: str = "ko", *, tts: Tts = gemini_line_tts,
           fetch: Fetch | None = None) -> dict[str, Any]:
    """지시서 → 최종 mp4. 반환: {"mp4", "total_sec", "cut_map", "warnings", "thumb"}."""
    if lang not in config.HARU_LANGS:
        raise ValueError(f"대화형은 {config.HARU_LANGS} 만 지원한다(요청 {lang})")
    work = Path(work_dir).resolve()
    proj = work / "haru_proj"
    info = build_project(directive, proj, meta, tts=tts, fetch=fetch)
    raw = proj / "raw.mp4"
    npx = shutil.which("npx") or "npx"
    p = mb._run([npx, "--yes", config.MOTION_HYPERFRAMES_PKG, "render", "-o", str(raw)], cwd=str(proj),
                timeout=config.MOTION_RENDER_TIMEOUT_SEC, env=hf_render._env())
    if p.returncode != 0 or not raw.exists():
        raise RuntimeError(f"hyperframes 렌더 실패(rc={p.returncode}): {(p.stderr or p.stdout)[-600:]}")
    out = work / "final.mp4"
    q = mb._run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-c:v", "copy", "-af", config.MOTION_LOUDNORM,
                 "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(out)])
    if q.returncode != 0:
        raise RuntimeError(f"음량 정규화 실패: {q.stderr[-300:]}")
    thumb = work / "thumb.png"   # 섬네일 = 첫 프레임(표지)
    mb._run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-frames:v", "1", str(thumb)])
    log.info("대화형 렌더 완료: %.1f초 · 컷 %d · 경고 %d", info["total_sec"], len(info["cut_map"]), len(info["warnings"]))
    return {"mp4": str(out), "thumb": str(thumb) if thumb.exists() else "", **info}


# ── 운영 경로: 배경 그림을 캐시 → 없으면 산다(원장 기록) → 층 분리 ─────────────────────────────
def _bg_hash(*parts: str) -> str:
    import hashlib
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()[:32]


def asset_fetch(kind: str, directive_id: str, render_job_id: str | None) -> tuple[Fetch, dict[str, Any]]:
    """운영용 fetch. 반환 (fetch, spent) — spent["usd"] 누적, spent["failed"] 첫 실패 사유.

    ★ 돈 드는 호출은 **한 번 실패하면 그 편에서 더 사지 않는다**(공통 하네스 §2). 남은 배경은 단색.
    ★ 캐시 키는 프롬프트·화풍·모델(배경판은 + 지울 물체) — 하나라도 바뀌면 다시 산다.
    """
    from .. import asset_cache, cost as cost_ledger, render as paper_render, scene_layers
    spent: dict[str, Any] = {"usd": 0.0, "failed": "", "bought": 0}
    price = float(config.PRICING.get(config.SCENE_BG_IMAGE_MODEL, {}).get("image_standard", 0.0))

    def _one(i: int, asset_type: str, h: str, out: Path, make: Callable[[], None]) -> bool:
        cached = None
        try:
            cached = asset_cache.get(kind, directive_id, i, asset_type)
        except Exception as exc:  # noqa: BLE001 — 캐시 조회 실패는 '없음'이 아니다: 사지 않고 멈춘다
            raise RuntimeError(f"배경 캐시 조회 실패({asset_type} {i}): {exc}") from exc
        if cached and cached.get("content_hash") == h and cached.get("asset_url"):
            paper_render._download_cached(cached["asset_url"], str(out), f"배경 {i} {asset_type}")
            return True
        if spent["failed"]:
            return False
        try:
            make()
        except Exception as exc:  # noqa: BLE001
            spent["failed"] = f"{asset_type}:{i}:{type(exc).__name__}: {exc}"[:200]
            log.warning("배경 그림 생성 실패 — 이 편은 더 사지 않는다: %s", spent["failed"])
            return False
        spent["usd"] += price
        spent["bought"] += 1
        cost_ledger.record(cost_ledger.build_attempt(
            asset_type="image", provider="gemini", model_id=config.SCENE_BG_IMAGE_MODEL,
            generation_mode="realtime", unit_type="image_standard", requested_units=1,
            directive_id=directive_id, render_job_id=render_job_id, render_job_kind=kind, cut_no=i))
        try:
            dest = f"{asset_cache.storage_prefix(kind, directive_id)}/assets/{asset_type}_{i}.png"
            url = asset_cache.upload(kind, str(out), dest, "image/png")
            asset_cache.put(kind, {"directive_id": directive_id, "cut_no": i, "asset_type": asset_type,
                                   "asset_url": url, "content_hash": h, "meta": {"model": config.SCENE_BG_IMAGE_MODEL}})
        except Exception as exc:  # noqa: BLE001 — 캐시 기록 실패는 렌더를 막지 않는다
            log.warning("배경 캐시 기록 실패(무시): %s", exc)
        return True

    def fetch(i: int, bg: dict, work: Path) -> dict:
        d = work / "_bg"
        d.mkdir(parents=True, exist_ok=True)
        img, plate = d / f"{i}.png", d / f"{i}_plate.png"
        prompt = str(bg.get("prompt_en") or "")
        h = _bg_hash(prompt, config.SCENE_BG_STYLE, config.SCENE_BG_IMAGE_MODEL)
        if not _one(i, "scene_bg", h, img, lambda: scene_layers.gen_scene_image(prompt, img)):
            return {"img": None, "layers": None}
        lay = bg.get("layer") or {}
        if not lay:
            return {"img": str(img), "layers": None}
        erase = str(lay.get("erase") or "")
        if not _one(i, "scene_plate", _bg_hash(h, erase), plate, lambda: scene_layers.gen_plate(img, erase, plate)):
            return {"img": str(img), "layers": None}
        out = d / f"layers_{i}"
        try:
            info = scene_layers.write_layers(img, plate, lay.get("box"), out, bool(lay.get("smoke")))
        except Exception as exc:  # noqa: BLE001 — 층 분리(0원 단계) 실패는 평면 그림으로 물러난다
            log.warning("배경 %s 층 분리 실패 — 평면으로: %s", bg.get("key"), exc)
            return {"img": str(img), "layers": None}
        if not config.LAYER_MIN_MASK_FRAC <= info["mask_frac"] <= config.LAYER_MAX_MASK_FRAC:
            log.warning("배경 %s 윤곽 크기 %.3f — 층 버리고 평면으로", bg.get("key"), info["mask_frac"])
            return {"img": str(img), "layers": None}
        return {"img": str(img), "layers": str(out)}
    return fetch, spent


def run_job(kind: str, job_id: str, directive_id: str, directive: dict, lang: str, meta: dict, *,
            update: Callable[..., None], set_status: Callable[[str, str], None],
            upload: Callable[..., str], dest: str) -> str:
    """렌더 잡 1건(두 공장 공용): 배경(캐시·원장) + 음성 → 렌더 → QA(기록) → 업로드.
    update = 잡 행 갱신(report_db/db.update_*render_job), set_status = 지시서 상태, upload = (로컬, 경로[, 형식]) → URL."""
    from .. import render_qa
    from .. import stage_metrics as sm
    from ..providers import gemini_tts
    import tempfile
    gemini_tts.reset()
    work_dir = tempfile.mkdtemp(prefix=f"{kind}_haru_{job_id}_")
    update(job_id, status="assets", progress=20, cost_estimate=0.0)
    fetch, spent = asset_fetch(kind, directive_id, job_id)
    metrics: dict[str, Any] = {}
    with sm.stage(metrics, "render"):
        res = render(directive, work_dir, meta, lang=lang, fetch=fetch)
    cost = round(spent["usd"] + gemini_tts.SPENT["usd"], 6)
    update(job_id, status="assembling", progress=80, cost_estimate=cost)
    try:
        with sm.stage(metrics, "qa"):
            qa = render_qa.run_qa(res["mp4"])
    except Exception as exc:  # noqa: BLE001 — QA 는 기록 전용(모션과 같은 이유)
        log.warning("대화형 렌더 QA 실패 — 기록만 건너뛴다: %s", exc)
        qa = {"passed": None, "hard_fail": [], "warnings": [], "qa_error": f"{type(exc).__name__}: {exc}"[:200]}
    qa["cut_map"] = res["cut_map"]
    qa["motion_warnings"] = res["warnings"] + ([f"scene_bg_failed:{spent['failed']}"] if spent["failed"] else [])
    with sm.stage(metrics, "upload"):
        url = upload(res["mp4"], dest)
        thumb = res.get("thumb")     # 섬네일(첫 프레임=표지)은 mp4 옆에 .png 로. 실패해도 영상은 나간다.
        if not thumb:
            retry = Path(work_dir) / "thumb_retry.png"
            try:
                p = mb._run(["ffmpeg", "-y", "-v", "error", "-i", res["mp4"], "-frames:v", "1", str(retry)])
                if p.returncode == 0 and retry.exists():
                    thumb = str(retry)
            except Exception as exc:  # noqa: BLE001
                log.warning("섬네일 추출 실패 — 영상은 그대로 둔다: %s", exc)
        if thumb:
            try:
                qa["thumbnail_url"] = upload(thumb, Path(dest).with_suffix(".png").as_posix(), "image/png")
            except Exception as exc:  # noqa: BLE001
                log.warning("섬네일 업로드 실패 — 영상은 그대로 둔다: %s", exc)
                qa["motion_warnings"].append("haru_thumbnail_upload_failed")
        else:
            qa["motion_warnings"].append("haru_thumbnail_missing")
    metrics["total_ms"] = sm.total_ms(metrics)
    qa["stage_ms"] = metrics
    verdict = "failed" if qa.get("hard_fail") else "done"
    reasons = [str(x) for x in (qa.get("hard_fail") or [])]
    update(job_id, status=verdict, progress=100, output_url=url, cost_estimate=cost,
           qa=qa, error_log="; ".join(reasons)[:1000] or None, finished=True)
    set_status(directive_id, "rendered" if verdict == "done" else "failed")
    log.info("대화형 렌더 완료(%s): job=%s 판정=%s 그림 %d장 $%.4f", kind, job_id, verdict, spent["bought"], cost)
    return url
