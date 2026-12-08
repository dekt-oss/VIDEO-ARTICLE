"""하루 쇼츠 2.5D 층 분리(layers.py · gen_bg 배경판 · report_hana_vlcc 조립) — 실제 API·렌더 0, 합성 그림만."""
import importlib
import sys
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

TOOLS = Path(__file__).resolve().parents[1] / "assets" / "templates" / "haru-shorts" / "tools"


def _imp(name, sub=""):
    p = str(TOOLS / sub) if sub else str(TOOLS)
    sys.path.insert(0, str(TOOLS))
    sys.path.insert(0, p)
    try:
        return importlib.import_module(name)
    finally:
        for q in {p, str(TOOLS)}:
            if q in sys.path:
                sys.path.remove(q)


H, W = 320, 200
OBJ = (slice(160, 260), slice(60, 140))      # y, x
SMOKE = (slice(110, 158), slice(70, 130))


def _scene():
    g = np.linspace(40, 200, H, dtype=np.uint8)[:, None]
    plate = np.dstack([g.repeat(W, 1), (g // 2).repeat(W, 1), (255 - g).repeat(W, 1)]).astype(np.uint8)
    img = plate.copy()
    img[OBJ] = (30, 30, 220)                  # 채도 높은 붉은 물체
    img[SMOKE] = (45, 45, 48)                 # 어두운 회색 연기(V<70, S 낮음)
    return img, plate


def _box():
    return (0.15, 0.30, 0.85, 0.85)


def test_auto_mask_iou_and_smoke_split():                              # AC1
    layers = _imp("layers")
    img, _ = _scene()
    mask, removed = layers.auto_mask(img, _box(), split_smoke=True)
    truth = np.zeros((H, W), bool)
    truth[OBJ] = True
    iou = (mask & truth).sum() / (mask | truth).sum()
    assert iou >= 0.8
    smoke = np.zeros((H, W), bool)
    smoke[SMOKE] = True
    assert (mask & smoke).sum() < 0.1 * smoke.sum()
    assert removed >= 0


def test_cut_layers_keeps_original_pixels_and_size():                  # AC2
    layers = _imp("layers")
    img, plate = _scene()
    mask, _ = layers.auto_mask(img, _box(), split_smoke=True)
    small_plate = cv2.resize(plate, (W // 2, H // 2))
    obj, smoke, p = layers.cut_layers(img, small_plate, mask, split_smoke=True)
    assert obj.shape[:2] == (H, W) and smoke.shape[:2] == (H, W) and p.shape[:2] == (H, W)
    for rgba in (obj, smoke):
        op = rgba[..., 3] > 0
        assert op.any()
        assert (rgba[..., :3][op] == img[op]).all()
    assert layers.cut_layers(img, plate, mask)[1] is None             # 연기 층은 opt-in


# --- gen_bg 배경판 ---
def test_make_plate_skips_when_exists_and_mocks_post(tmp_path):         # AC4
    gen_bg = _imp("gen_bg", "episodes")
    src, out = tmp_path / "a.png", tmp_path / "a_plate.png"
    src.write_bytes(b"png")
    calls = []

    def post(*a, **k):
        calls.append(1)
        raise AssertionError("호출되면 안 된다")

    out.write_bytes(b"old")
    assert gen_bg.make_plate("a", src, out, "x", post=post) is False and not calls

    import base64

    class R:
        def raise_for_status(self): pass
        def json(self): return {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(b"new").decode()}}]}}]}

    out.unlink()
    assert gen_bg.make_plate("a", src, out, "x", post=lambda *a, **k: (calls.append(1), R())[1]) is True
    assert len(calls) == 1 and out.read_bytes() == b"new"


# --- report_hana_vlcc 조립 ---
@pytest.fixture(scope="module")
def rep():
    return _imp("report_hana_vlcc", "episodes")


def _L(rep):
    return [i * 3.0 for i in range(25)]


def test_bg_without_layers_is_legacy(rep, tmp_path):                    # AC3
    L, total = _L(rep), 80.0
    legacy_m = "".join(f'<img id="bg{i}" class="bgl" src="assets/bg/{n}.png" data-layout-allow-overlap>' for i, (n, a, b) in enumerate(rep.BGS))
    legacy_j = ""
    for i, (n, a, b) in enumerate(rep.BGS):
        t0 = 0.0 if a == 0 else L[a]
        t1 = total if b is None else L[b]
        legacy_j += (f"tl.fromTo('#bg{i}',{{opacity:0}},{{opacity:1,duration:0.4}},{t0:.3f});"
                     f"tl.fromTo('#bg{i}',{{scale:1.04}},{{scale:1.12,duration:{t1 - t0:.3f},ease:'none'}},{t0:.3f});")
        if b is not None:
            legacy_j += f"tl.to('#bg{i}',{{opacity:0,duration:0.3}},{t1 - 0.3:.3f});"
    for d in (None, tmp_path):
        assert rep.bg_markup(d) == legacy_m
        assert rep.bg_js(L, total, d) == legacy_j


def test_bg_with_layers(rep, tmp_path):                                 # AC3
    for f in ("plate", "object", "smoke"):
        (tmp_path / "hormuz").mkdir(exist_ok=True)
        (tmp_path / "hormuz" / f"{f}.png").write_bytes(b"x")
    L, total = _L(rep), 80.0
    m = rep.bg_markup(tmp_path)
    assert '<div id="bg0" class="bgl" style="overflow:hidden">' in m
    for k in "pos":
        assert f'id="bg0{k}"' in m
    assert 'id="bg1" class="bgl" src="assets/bg/tankers.png"' in m    # 층 없는 장면은 평면
    j = rep.bg_js(L, total, tmp_path)
    tw = {k: [x for x in j.split("tl.") if f"'#bg0{k}'" in x][0] for k in "pos"}
    assert len(set(tw.values())) == 3 and all("scale:1.0" in v or "scale:1.1" in v for v in tw.values())
    assert "opacity:0}" in j.split(f"'#bg0'")[1]                      # 페이드는 래퍼에만
    assert "'#bg0p',{opacity" not in j
    # 시범 D안 코드 효과(불빛·불씨·반짝임·색감·흐린 연기·흔들림)가 같이 나간다 — 빠지면 평면에 가깝게 보인다
    for el in ("bg0g", "bg0e0", "bg0h0", "bg0r", "bg0t", "bg0oi"):
        assert f'id="{el}"' in m and f"'#{el}'" in j


def test_load_env_refreshes_gemini_auth(tmp_path, monkeypatch):         # config.SECRETS 는 import 때 굳는다 — .env 키가 헤더에 반영돼야 한다
    from engine import config
    gen_bg = _imp("gen_bg", "episodes")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(config, "SECRETS", config.Secrets())
    env = tmp_path / ".env"
    env.write_text('GEMINI_API_KEY="k-test-123"  # c\n', encoding="utf-8")
    gen_bg.load_env(tmp_path / "없음.env")                                # 파일 없으면 조용히 통과
    assert gen_bg.gemini_auth()["x-goog-api-key"] == ""
    gen_bg.load_env(env)
    assert gen_bg.gemini_auth()["x-goog-api-key"] == "k-test-123"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)                 # setdefault 로 넣은 환경 정리
