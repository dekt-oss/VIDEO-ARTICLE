"""장면 배경 '2.5D 층 분리' — 그림 한 장 + 물체만 지운 배경판(clean plate) → 물체·연기 층 PNG + 층별 움직임·코드 효과.

흐름(장면 하나): 예상 이미지(제미나이, 유료) → 배경판(같은 그림에서 물체만 지운 편집, 유료) → GrabCut 자동 윤곽(0원)
→ 원본 픽셀을 오린 RGBA 층(0원) → HyperFrames 에서 배경판 느리게·물체 패럴랙스·연기 밑동에서 커지기 + 효과(불빛·불씨 등).
층 PNG 의 물체·연기 픽셀은 원본에서 오려낸 것이다(다시 그리지 않는다).

정답 샘플: assets/templates/haru-shorts/tools/episodes/report_hana_vlcc.py(R4 호르무즈) — 운영자 확인 2026-12-07.
docs/벤치마크_aitrend_클로드만화쇼츠_2026-12-06.md §7·§8(시범 A~E).
"""

from __future__ import annotations

import base64
import random
from pathlib import Path
from typing import Any, Callable

from . import config

# ── 오려내기(0원, 순수 로직) ───────────────────────────────────


def _cv():
    import cv2   # 렌더 워커·테스트만 쓴다 — 이 모듈을 import 하는 다른 경로가 OpenCV 를 강제로 갖지 않게
    return cv2


def _largest_closed(m):
    import numpy as np
    cv2 = _cv()
    m = m.astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 1:
        return np.zeros(m.shape, bool)
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    out = (lab == big).astype(np.uint8)
    k = config.LAYER_CLOSE_KERNEL
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    return out.astype(bool)


def auto_mask(orig_bgr, box_pct, split_smoke=False):
    """GrabCut 으로 물체 마스크(bool). split_smoke 면 윗부분 어둡고 채도 낮은 픽셀(연기)을 빼고 (마스크, 뺀 픽셀 수)."""
    import numpy as np
    cv2 = _cv()
    h, w = orig_bgr.shape[:2]
    x0, y0, x1, y1 = box_pct
    rect = (int(x0 * w), int(y0 * h), max(1, int((x1 - x0) * w)), max(1, int((y1 - y0) * h)))
    gc = np.zeros((h, w), np.uint8)
    cv2.grabCut(orig_bgr, gc, rect, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64),
                config.LAYER_GRABCUT_ITERS, cv2.GC_INIT_WITH_RECT)
    mask = _largest_closed((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD))
    if not split_smoke:
        return mask, 0
    ys = np.where(mask.any(axis=1))[0]
    if len(ys) == 0:
        return mask, 0
    top = ys[0] + int((ys[-1] - ys[0]) * config.LAYER_SMOKE_TOP_FRAC)
    hsv = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2HSV)
    smoke = (hsv[..., 1] < config.LAYER_SMOKE_S_MAX) & (hsv[..., 2] < config.LAYER_SMOKE_V_MAX)
    smoke[top:] = False
    kept = _largest_closed(mask & ~smoke)
    return kept, int(mask.sum() - kept.sum())


def _soft_rgba(orig_bgr, region):
    import numpy as np
    cv2 = _cv()
    b = config.LAYER_EDGE_BLUR
    a = cv2.GaussianBlur(region.astype(np.float32), (b, b), 0)
    rgba = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2BGRA)
    rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return rgba


def cut_layers(orig_bgr, plate_bgr, mask, split_smoke=False):
    """(물체 BGRA, 연기 BGRA 또는 None, 원본 크기로 맞춘 배경판). RGB 는 전부 원본 픽셀."""
    import numpy as np
    cv2 = _cv()
    h, w = orig_bgr.shape[:2]
    plate = plate_bgr if plate_bgr.shape[:2] == (h, w) else cv2.resize(plate_bgr, (w, h), interpolation=cv2.INTER_AREA)
    obj = _soft_rgba(orig_bgr, mask)
    if not split_smoke:
        return obj, None, plate
    ys = np.where(mask.any(axis=1))[0]
    mid = (ys[0] + ys[-1]) // 2 if len(ys) else h
    diff = cv2.absdiff(orig_bgr, plate).max(axis=2) > config.LAYER_DIFF_MIN
    region = diff & ~mask
    region[mid:] = False    # 물체 y 중앙보다 위만 — 연기 밑동에 구멍이 안 난다
    region = _largest_closed(region)   # 연기 기둥 한 덩어리만 — 배경판이 다시 그린 해·구름 띠가 같이 움직이지 않게
    smoke = _soft_rgba(orig_bgr, region)
    ramp = np.clip((mid - np.arange(h, dtype=np.float32)) / config.LAYER_SMOKE_FEATHER, 0, 1)[:, None]
    smoke[..., 3] = (smoke[..., 3] * ramp).astype(np.uint8)   # 밑동을 부드럽게 — 연기가 커질 때 잘린 밑선이 안 보이게
    return obj, smoke, plate


def write_layers(scene_png: str | Path, plate_png: str | Path, box, out_dir: str | Path, smoke: bool) -> dict[str, Any]:
    """그림·배경판 → out_dir/{plate,object[,smoke]}.png + mask_check.png. 반환: 마스크 크기 기록."""
    import numpy as np
    cv2 = _cv()
    scene, plate = cv2.imread(str(scene_png)), cv2.imread(str(plate_png))
    if scene is None or plate is None:
        raise FileNotFoundError(f"층 분리 입력을 못 읽음: {scene_png} / {plate_png}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    mask, removed = auto_mask(scene, box, smoke)
    obj, sm, p = cut_layers(scene, plate, mask, smoke)
    cv2.imwrite(str(out / "plate.png"), p)
    cv2.imwrite(str(out / "object.png"), obj)
    if sm is not None:
        cv2.imwrite(str(out / "smoke.png"), sm)
    chk = scene.copy()
    chk[mask] = (0.5 * chk[mask] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
    cv2.imwrite(str(out / "mask_check.png"), chk)
    frac = float(mask.mean())
    return {"mask_frac": round(frac, 4), "smoke_removed_px": removed, "smoke": sm is not None}


# ── 유료 그림(제미나이) — POST 1회, 자동 재시도 없음 ─────────────────


def _post_image(parts: list[dict], out: Path, post: Callable | None = None) -> None:
    import httpx
    from .providers.image import _extract_inline_image_b64
    from .util import gemini_auth
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    r = (post or httpx.post)(f"{config.GEMINI_BASE}/{config.SCENE_BG_IMAGE_MODEL}:generateContent",
                             headers=gemini_auth(), json=body, timeout=config.SCENE_BG_TIMEOUT_SEC)
    r.raise_for_status()
    b64 = _extract_inline_image_b64(r.json())
    if not b64:
        raise RuntimeError(f"그림 응답에 그림 없음: {str(r.json())[:200]}")
    out.write_bytes(base64.b64decode(b64))


def gen_scene_image(prompt_en: str, out: Path, post: Callable | None = None) -> None:
    """장면 배경 '예상 이미지' 1장(9:16). 글자·로고 없음, 위 1/3 어둡게(제목 칸)."""
    _post_image([{"text": prompt_en.strip() + config.SCENE_BG_STYLE}], out, post)


def gen_plate(src: Path, erase: str, out: Path, post: Callable | None = None) -> None:
    """src 그림에서 erase 물체만 지운 편집본(배경판) 1장."""
    prompt = (f"Edit this image: remove only {erase}. Keep everything else exactly identical — same composition, camera angle, "
              "lighting, sky and ground. Fill the removed area with plausible empty background. No text, no logos.")
    _post_image([{"text": prompt},
                 {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(src.read_bytes()).decode()}}], out, post)


# ── HyperFrames 마크업·타임라인(0원) ─────────────────────────────

FX_KINDS = ("fire", "glow", "none")


def _px(pt: Any, default: tuple[float, float]) -> tuple[int, int]:
    try:
        x, y = float(pt[0]), float(pt[1])
    except (TypeError, ValueError, IndexError):
        x, y = default
    x, y = min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)
    return round(x * 1080), round(y * 1920)


def layer_css() -> str:
    """층 장면 공용 CSS(한 번만 넣는다)."""
    return ("  .bgl img, .lbox { position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover; }\n"
            "  .lsmoke2 { opacity:.35; filter:blur(10px); }\n"
            "  .lglow { position:absolute; width:440px; height:440px; border-radius:50%; opacity:.5; mix-blend-mode:screen;"
            " background:radial-gradient(circle,rgba(255,170,60,.85) 0%,rgba(255,90,20,.35) 40%,transparent 70%); }\n"
            "  .lglow.cool { background:radial-gradient(circle,rgba(150,210,255,.8) 0%,rgba(80,140,255,.3) 40%,transparent 70%); }\n"
            "  .lgrade { position:absolute; inset:0; background:radial-gradient(ellipse at 50% 50%,transparent 45%,rgba(60,10,0,.45) 100%); }\n"
            "  .lem { position:absolute; width:7px; height:7px; border-radius:50%; background:#FFB347;"
            " box-shadow:0 0 10px 3px rgba(255,140,40,.7); mix-blend-mode:screen; }\n"
            "  .lshine { position:absolute; left:0; width:1080px; height:6px; background:rgba(255,190,120,.3); filter:blur(3px); mix-blend-mode:screen; }\n")


def layer_markup(bid: str, src_dir: str, layer: dict[str, Any], has_smoke: bool) -> str:
    """래퍼 div 안쪽(배경판·반짝임·연기·물체 상자·불씨·색감). 래퍼(id=bid)는 부르는 쪽이 만든다 — 페이드는 래퍼에만."""
    fx = str(layer.get("fx") or "none")
    at = _px(layer.get("fx_at"), (0.5, 0.5))
    water = layer.get("water_y")
    s = f'<img id="{bid}p" src="{src_dir}/plate.png" data-layout-allow-overlap>'
    if water is not None and fx != "none":
        wy = _px((0, water), (0, 0.6))[1]
        s += "".join(f'<div class="lshine" id="{bid}h{j}" style="top:{wy + 300 + j * 170}px;opacity:0"></div>' for j in range(3))
    if has_smoke:
        if fx != "none":
            s += f'<img id="{bid}t" class="lsmoke2" src="{src_dir}/smoke.png" data-layout-allow-overlap>'
        s += f'<img id="{bid}s" src="{src_dir}/smoke.png" data-layout-allow-overlap>'
    glow = ""
    if fx in ("fire", "glow"):
        glow = (f'<div id="{bid}g" class="lglow{" cool" if fx == "glow" else ""}" '
                f'style="left:{at[0] - 220}px;top:{at[1] - 220}px"></div>')
    s += f'<div id="{bid}o" class="lbox"><img id="{bid}oi" src="{src_dir}/object.png" data-layout-allow-overlap>{glow}</div>'
    if fx == "fire":
        s += "".join(f'<div class="lem" id="{bid}e{j}" style="left:{at[0]}px;top:{at[1]}px;opacity:0"></div>'
                     for j in range(config.LAYER_EMBERS))
        s += f'<div id="{bid}r" class="lgrade"></div>'
    return s


def layer_origin_css(bid: str, layer: dict[str, Any]) -> str:
    """확대·흔들림 축 = 효과 자리(불 자리) — 시범과 같게. 효과가 없으면 물체 상자 아래 가운데."""
    at = _px(layer.get("fx_at"), _box_anchor(layer.get("box")))
    return (f"  #{bid}o {{ transform-origin:{at[0]}px {at[1] + 200}px; }} "
            f"#{bid}s, #{bid}t {{ transform-origin:{at[0]}px {at[1] - 40}px; }}\n")


def _box_anchor(box: Any) -> tuple[float, float]:
    try:
        x0, y0, x1, y1 = (float(v) for v in box)
        return (x0 + x1) / 2, y0 + (y1 - y0) * 0.3
    except (TypeError, ValueError):
        return 0.5, 0.5


def layer_js(bid: str, t0: float, t1: float, layer: dict[str, Any], has_smoke: bool, seed: int = 7) -> str:
    """층별 움직임 + 코드 효과. 장면 구간 [t0,t1) 안에서만."""
    rnd = random.Random(seed)
    dur = max(0.5, t1 - t0)
    d = f"{dur:.3f}"
    js = ""
    for k, ((s0, s1), (x0, x1), (y0, y1)) in config.LAYER_MOVES.items():
        if k == "s" and not has_smoke:
            continue
        js += (f"tl.fromTo('#{bid}{k}',{{scale:{s0},x:{x0},y:{y0}}},"
               f"{{scale:{s1},x:{x1},y:{y1},duration:{d},ease:'none'}},{t0:.3f});")
    amp, rot = config.LAYER_BOB
    js += "".join(f"tl.to('#{bid}oi',{{y:{-amp if j % 2 else amp},rotation:{-rot if j % 2 else rot},duration:1,ease:'sine.inOut'}},{t0 + j:.3f});"
                  for j in range(int(dur)))
    fx = str(layer.get("fx") or "none")
    if fx == "none":
        return js
    if has_smoke:
        js += f"tl.fromTo('#{bid}t',{{scale:1.05,y:0,x:0}},{{scale:1.3,y:-30,x:40,duration:{d},ease:'none'}},{t0:.3f});"
    if fx in ("fire", "glow"):
        lo, hi = (0.3, 0.6) if fx == "fire" else (0.25, 0.45)
        t = 0.0
        while t < dur - 0.1:
            g = round(rnd.uniform(0.08, 0.22) if fx == "fire" else rnd.uniform(0.6, 1.2), 2)
            js += f"tl.to('#{bid}g',{{opacity:{rnd.uniform(lo, hi):.2f},scale:{rnd.uniform(0.9, 1.12):.2f},duration:{g},ease:'none'}},{t0 + t:.2f});"
            t += g
    if fx == "fire":
        for j in range(config.LAYER_EMBERS):
            st, life = t0 + rnd.uniform(0, max(0.1, dur - 1.5)), rnd.uniform(1.4, 2.6)
            js += (f"tl.fromTo('#{bid}e{j}',{{opacity:0,y:0,x:0}},{{opacity:.9,y:-{rnd.randint(40, 90)},duration:0.25}},{st:.2f});"
                   f"tl.to('#{bid}e{j}',{{opacity:0,y:-{rnd.randint(220, 420)},x:{rnd.randint(-60, 120)},duration:{life:.2f},ease:'power1.out'}},{st + 0.25:.2f});")
        js += f"tl.fromTo('#{bid}r',{{opacity:.7}},{{opacity:1,duration:2.5,yoyo:true,repeat:{max(1, int(dur / 2.5))},ease:'sine.inOut'}},{t0:.3f});"
    if layer.get("water_y") is not None:
        k = 0
        while k * 3.2 < dur:
            js += f"tl.fromTo('#{bid}h{k % 3}',{{x:-1080,opacity:0}},{{x:1080,opacity:1,duration:4,ease:'none'}},{t0 + k * 3.2:.2f});"
            k += 1
    return js
