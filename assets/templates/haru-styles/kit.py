"""3D·카툰·낙서 화풍 공용 도구: 하루 쇼츠 틀 연결, 음성, 미리보기, 렌더. 쓰는 법은 .claude/skills/shorts-video/SKILL.md.

편 폴더의 build.py 가 main() 을 부른다:
  python build.py              화면 만들기(0원)
  python build.py snap 1,5,9   그 초의 화면을 sheet.png 한 장에 모으기(0원)
  python build.py render       영상 뽑기 → final.mp4(0원)
  python build.py tts [번호…]  음성 — 유료. 번호가 없으면 없거나 대사가 바뀐 줄만
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TOOLS = ROOT / "assets/templates/haru-shorts/tools"
FONTS = ROOT / "assets/fonts"
sys.path[:0] = [str(TOOLS), str(ROOT)]
import build_shorts as S  # noqa: E402
from engine import config  # noqa: E402

LINES_LOG = "lines.json"   # 음성을 만들 때의 대사 — 대사만 고치고 음성을 안 바꾼 편을 잡는다


def spoken(line):
    text = line[1]
    for a, b in S.TTS_FIX.items():
        text = text.replace(a, b)
    return [line[0], text]


def stale(ep, lines):
    """음성이 없거나, 음성을 만든 뒤 대사가 바뀐 줄 번호."""
    log = ep / "audio" / LINES_LOG
    old = json.loads(log.read_text(encoding="utf-8")) if log.exists() else {}
    return [i for i, ln in enumerate(lines) if old.get(str(i)) != spoken(ln) or not (ep / f"audio/{i}.mp3").exists()]


def make_voice(ep, lines, only=()):
    todo = list(only) or stale(ep, lines)
    print("새로 만들 음성(유료):", todo)
    if not todo:
        return
    if not os.getenv("GEMINI_API_KEY"):   # worktree 에는 .env 가 없다 — 본 저장소 것을 읽는다
        from dotenv import load_dotenv
        git = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
        load_dotenv(Path(git).parent / ".env")
    out = ep / "audio"
    out.mkdir(exist_ok=True)
    S.HERE = ep
    new = ep / "shorts/_new/assets/audio"
    for i in todo:   # 한 줄마다 저장한다 — 중간에 실패해도 이미 산 음성을 다시 사지 않게
        S.SHORTS["_new"] = dict(lines=[lines[i]])
        S.make_tts("_new")
        shutil.copy(new / "0.mp3", out / f"{i}.mp3")
        sec = json.loads((new / "durations.json").read_text(encoding="utf-8"))["0"]
        for name, val in (("durations.json", sec), (LINES_LOG, spoken(lines[i]))):
            f = out / name
            old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            f.write_text(json.dumps({**old, str(i): val}, ensure_ascii=False, indent=1), encoding="utf-8")


def durations(ep, lines):
    bad = stale(ep, lines)
    if bad:
        raise SystemExit(f"음성이 대사와 다른 줄 {bad} — 비용을 알리고 승인받은 뒤 `python build.py tts`")
    return json.loads((ep / "audio/durations.json").read_text(encoding="utf-8"))


def _hf(proj, *args):
    subprocess.run([shutil.which("npx") or "npx", "--yes", config.MOTION_HYPERFRAMES_PKG, *args], cwd=proj, check=True)


def frames(proj, times):
    """그 초의 화면 PNG 목록(시각 순)."""
    shots = proj / ".hyperframes/artifacts/snapshots"
    shutil.rmtree(shots, ignore_errors=True)
    _hf(proj, "snapshot", ".", "--at", times)
    fs = sorted(shots.glob("*/frame-*-at-*.png"))
    if len(fs) < len(times.split(",")):
        raise SystemExit(f"화면 {len(times.split(','))}장 중 {len(fs)}장만 찍혔다")
    return fs


def snap(proj, times, out):
    from PIL import Image
    fs = frames(proj, times)
    w, h = 360, 640
    sheet = Image.new("RGB", (w * min(5, len(fs)), h * ((len(fs) + 4) // 5)))
    for i, f in enumerate(fs):
        sheet.paste(Image.open(f).convert("RGB").resize((w, h)), (i % 5 * w, i // 5 * h))
    sheet.save(out)
    print(out)


def render(proj, out):
    from engine.assemble import build_loudnorm_command
    raw = out.with_name("raw.mp4")
    _hf(proj, "render", "-o", str(raw))
    subprocess.run(build_loudnorm_command(str(raw), str(out)), check=True, capture_output=True)
    print(out)


def main(ep, lines, build, proj):
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *rest = [a for a in sys.argv[1:] if a != "ig"] or ["build"]
    if cmd == "tts":
        make_voice(ep, lines, [int(a) for a in rest])
    elif cmd == "build":
        build()
    elif cmd == "snap":
        snap(proj, rest[0], ep / "sheet.png")
    elif cmd == "render":
        render(proj, ep / "final.mp4")
    else:
        raise SystemExit(__doc__)
