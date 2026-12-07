"""쇼츠 장면 배경 '2.5D 층 분리' — 원본 그림 + 물체만 지운 배경판(clean plate) → 물체·연기 층 PNG (0원, 순수 로직).

python layers.py <scene.png> <plate.png> x0 y0 x1 y1 <out_dir> [--smoke]
  x0 y0 x1 y1 = 물체를 대충 감싼 상자(화면 비율 0~1). out_dir/{plate,object,smoke}.png + mask_check.png
층 PNG 의 물체·연기 픽셀은 원본에서 오려낸 것이다(다시 그리지 않는다). 연기 층은 --smoke 일 때만.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

GRABCUT_ITERS = 5
CLOSE_KERNEL = 15          # 마스크 구멍 메우기(px)
SMOKE_TOP_FRAC = 0.35      # 마스크 y범위 위쪽 이 비율에서만 연기를 찾는다
SMOKE_S_MAX, SMOKE_V_MAX = 90, 70   # OpenCV HSV(0~255): 어둡고 채도 낮은 픽셀 = 연기
DIFF_MIN = 40              # 원본·배경판 차이(채널 최대)가 이보다 크면 '지워진 곳'
EDGE_BLUR = 5              # 층 가장자리 가우시안(홀수 커널)
SMOKE_FEATHER = 120        # 연기 층 밑동을 이 높이(px)에 걸쳐 투명하게 — 연기가 커질 때 잘린 밑선이 안 보이게


def _largest_closed(m):
    m = m.astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 1:
        return np.zeros(m.shape, bool)
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    out = (lab == big).astype(np.uint8)
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((CLOSE_KERNEL, CLOSE_KERNEL), np.uint8))
    return out.astype(bool)


def auto_mask(orig_bgr, box_pct, split_smoke=False):
    """GrabCut 으로 물체 마스크(bool). split_smoke 면 윗부분 어두운 저채도 픽셀을 빼고 (마스크, 뺀 픽셀 수) 를 돌려준다."""
    h, w = orig_bgr.shape[:2]
    x0, y0, x1, y1 = box_pct
    rect = (int(x0 * w), int(y0 * h), max(1, int((x1 - x0) * w)), max(1, int((y1 - y0) * h)))
    gc = np.zeros((h, w), np.uint8)
    cv2.grabCut(orig_bgr, gc, rect, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64),
                GRABCUT_ITERS, cv2.GC_INIT_WITH_RECT)
    mask = _largest_closed((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD))
    if not split_smoke:
        return mask, 0
    ys = np.where(mask.any(axis=1))[0]
    if len(ys) == 0:
        return mask, 0
    top = ys[0] + int((ys[-1] - ys[0]) * SMOKE_TOP_FRAC)
    hsv = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2HSV)
    smoke = (hsv[..., 1] < SMOKE_S_MAX) & (hsv[..., 2] < SMOKE_V_MAX)
    smoke[top:] = False
    kept = _largest_closed(mask & ~smoke)
    return kept, int(mask.sum() - kept.sum())


def _soft_rgba(orig_bgr, region):
    a = cv2.GaussianBlur(region.astype(np.float32), (EDGE_BLUR, EDGE_BLUR), 0)
    rgba = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2BGRA)
    rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return rgba


def cut_layers(orig_bgr, plate_bgr, mask, split_smoke=False):
    """(물체 BGRA, 연기 BGRA 또는 None, 원본 크기로 맞춘 배경판). RGB 는 전부 원본 픽셀."""
    h, w = orig_bgr.shape[:2]
    plate = plate_bgr if plate_bgr.shape[:2] == (h, w) else cv2.resize(plate_bgr, (w, h), interpolation=cv2.INTER_AREA)
    obj = _soft_rgba(orig_bgr, mask)
    if not split_smoke:
        return obj, None, plate
    ys = np.where(mask.any(axis=1))[0]
    mid = (ys[0] + ys[-1]) // 2 if len(ys) else h
    diff = cv2.absdiff(orig_bgr, plate).max(axis=2) > DIFF_MIN
    region = diff & ~mask
    region[mid:] = False    # 물체 y 중앙보다 위만 — 연기 밑동에 구멍이 안 난다
    region = _largest_closed(region)   # 연기 기둥 한 덩어리만 — 배경판이 다시 그린 해·구름 띠가 같이 움직이지 않게
    smoke = _soft_rgba(orig_bgr, region)
    ramp = np.clip((mid - np.arange(h, dtype=np.float32)) / SMOKE_FEATHER, 0, 1)[:, None]
    smoke[..., 3] = (smoke[..., 3] * ramp).astype(np.uint8)
    return obj, smoke, plate


def main(argv):
    pos = [a for a in argv if a != "--smoke"]
    split = "--smoke" in argv
    scene, plate_p = cv2.imread(pos[0]), cv2.imread(pos[1])
    box = tuple(float(v) for v in pos[2:6])
    out = Path(pos[6])
    out.mkdir(parents=True, exist_ok=True)
    mask, removed = auto_mask(scene, box, split)
    obj, smoke, plate = cut_layers(scene, plate_p, mask, split)
    cv2.imwrite(str(out / "plate.png"), plate)
    cv2.imwrite(str(out / "object.png"), obj)
    if smoke is not None:
        cv2.imwrite(str(out / "smoke.png"), smoke)
    chk = scene.copy()
    chk[mask] = (0.5 * chk[mask] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
    cv2.imwrite(str(out / "mask_check.png"), chk)
    print(f"mask px={int(mask.sum())} smoke_removed={removed} → {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
