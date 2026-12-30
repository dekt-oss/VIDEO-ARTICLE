"""째리 3D 정답 샘플 — 「닷사이 23, 맛도 2배 더 좋을까?」(2026-12-30 게시본). 만드는 법은 README.md. 전부 0원.

  python build.py              화면·효과음 만들기(처음 한 번은 npm 설치)
  python build.py snap 1,5,9   그 초의 화면을 sheet.png 한 장에 모으기
  python build.py render       영상 뽑기 → final.mp4
  uv run --with playwright thumb/shot.py   표지.png(이 PC 의 크롬 사용)
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "assets/templates/haru-styles/kit.py").is_file())
sys.path.insert(0, str(ROOT / "assets/templates/haru-styles"))
import kit  # noqa: E402

BRAND_FONTS = ROOT / "assets/templates/jjeri-class/assets/fonts"


def sh(*cmd):
    subprocess.run([shutil.which(cmd[0]) or cmd[0], *cmd[1:]], cwd=HERE, check=True, env={**os.environ, "SFX_DIR": f"{(ROOT / 'assets/motion/sfx').as_posix()}/"})


def build():
    if not (HERE / "node_modules").is_dir():
        sh("npm", "ci", "--no-audit", "--no-fund")
    for d in ("lib", "fonts"):
        (HERE / d).mkdir(exist_ok=True)
    for f in ("WantedSans-ExtraBold.otf", "Pretendard-Bold.woff2"):
        shutil.copy(BRAND_FONTS / f, HERE / "fonts" / f)
    shutil.copy(HERE / "node_modules/gsap/dist/gsap.min.js", HERE / "lib/gsap.min.js")
    sh("node", "bake.mjs")   # 쌀알 물리 계산과 입 모양 값 → lib/bake.js, 부딪힌 시각 → hits.json
    sh("npx", "esbuild", "scene.js", "--bundle", "--format=iife", "--outfile=lib/scene.js", "--log-level=warning")
    sh("node", "sfx.mjs")    # 효과음 + 음성 → mix.wav


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *rest = sys.argv[1:] or ["build"]
    if cmd == "build":
        build()
    elif cmd == "snap":
        kit.snap(HERE, rest[0], HERE / "sheet.png")
    elif cmd == "render":
        kit.render(HERE, HERE / "final.mp4")
    else:
        raise SystemExit(__doc__)
