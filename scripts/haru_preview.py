"""대화형(haru) 지시서를 로컬에서 렌더해 본다. 캐시(이미 산 음성·그림)를 주면 0원.

사용:
  python -m scripts.haru_preview tests/fixtures/haru_r4.json --audio-dir <줄별 mp3 폴더> --bg-dir <배경 폴더>
      --audio-dir: 0.mp3, 1.mp3 … (지시서 줄 순서, 이미 산 음성). 없으면 제미나이로 새로 만든다(유료 — --yes 필요).
      --bg-dir: <key>.png(장면 그림) · <key>_plate.png(배경판, 있으면 층 분리). 없는 그림은 단색(0원 — 새로 사지 않는다).
  --build-only  HTML 만(렌더 X)   --end <초>  앞부분만 렌더
결과: outputs/haru_preview/<이름>/final.mp4
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from engine import config, scene_layers
from engine.motion import build as mb
from engine.motion import haru


def cached_tts(audio_dir: Path):
    n = {"i": 0}

    def tts(text: str, who: str, out_mp3: str, mult: float) -> float:
        src = audio_dir / f"{n['i']}.mp3"
        n["i"] += 1
        if not src.exists():
            raise FileNotFoundError(f"캐시 음성 없음: {src} (줄 순서가 지시서와 같아야 한다)")
        shutil.copy(src, out_mp3)
        return mb._dur(out_mp3)
    return tts


def dir_fetch(bg_dir: Path):
    def fetch(i: int, bg: dict, work: Path) -> dict:
        key = str(bg["key"])
        img = bg_dir / f"{key}.png"
        if not img.exists():
            print(f"배경 그림 없음(단색으로): {img}")
            return {"img": None, "layers": None}
        lay, plate = bg.get("layer") or {}, bg_dir / f"{key}_plate.png"
        if lay and plate.exists():
            out = work / "_layers" / key
            info = scene_layers.write_layers(img, plate, lay.get("box") or (0.2, 0.3, 0.8, 0.7), out, bool(lay.get("smoke")))
            if config.LAYER_MIN_MASK_FRAC <= info["mask_frac"] <= config.LAYER_MAX_MASK_FRAC:
                return {"img": str(img), "layers": str(out)}
            print(f"{key}: 윤곽 크기 {info['mask_frac']} — 층 버리고 평면으로")
        return {"img": str(img), "layers": None}
    return fetch


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture")
    ap.add_argument("--audio-dir")
    ap.add_argument("--bg-dir")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--yes", action="store_true", help="음성 캐시가 없을 때 제미나이로 새로 만든다(유료)")
    a = ap.parse_args()
    d = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
    if not a.audio_dir and not a.yes:
        n = sum(len(c.get("lines") or []) for c in d.get("cuts") or [])
        sys.exit(f"음성 캐시(--audio-dir)가 없다 — 제미나이로 {n}줄을 새로 만들려면 --yes")
    tts = cached_tts(Path(a.audio_dir)) if a.audio_dir else haru.gemini_line_tts
    fetch = dir_fetch(Path(a.bg_dir)) if a.bg_dir else None
    work = Path("outputs/haru_preview") / Path(a.fixture).stem
    if a.build_only:
        info = haru.build_project(d, work.resolve() / "haru_proj", {}, tts=tts, fetch=fetch)
    else:
        info = haru.render(d, str(work), {}, tts=tts, fetch=fetch)
    print(json.dumps({k: v for k, v in info.items() if k != "cut_map"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
