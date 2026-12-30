"""3D·카툰·낙서 샘플(assets/templates/haru-styles), 째리 3D(jjeri-3d)와 shorts-video 스킬이 저장소만으로 도는지(0원, 음성 호출 없음)."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STYLES = ROOT / "assets/templates/haru-styles"
JJERI = ROOT / "assets/templates/jjeri-3d"
SKILL = ROOT / ".claude/skills/shorts-video/SKILL.md"


def test_no_paths_outside_repo():
    # 옮기기 전에는 남의 임시 작업 폴더를 가리켜, 그 폴더가 지워지면 다시 만들 수 없었다(2026-12-30)
    jjeri = [f for g in ("*.py", "*.js", "*.mjs", "*.html", "thumb/*.py", "thumb/*.html") for f in JJERI.glob(g)]
    assert len(jjeri) >= 10
    for f in [*STYLES.rglob("*.py"), *STYLES.rglob("scene3d.js"), *jjeri]:
        assert not re.search(r"[A-Z]:[\\/]|\.claude[\\/]worktrees", f.read_text(encoding="utf-8")), f


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg 없음")
@pytest.mark.parametrize("name,page", [("3d", "shorts/fxfull/index.html"), ("toon", "proj/index.html"), ("doodle", "a/index.html")])
def test_sample_builds_from_saved_voice(name, page, tmp_path):
    root = tmp_path / "repo"   # 실제 폴더를 건드리지 않고, 다른 자리에서도 도는지 본다
    for d in ("assets/templates/haru-shorts", "assets/templates/haru-styles", "assets/fonts", "engine"):
        shutil.copytree(ROOT / d, root / d, ignore=shutil.ignore_patterns("shorts", "proj", "__pycache__", "*.mp4"))
    ep = root / "outputs/ep"
    shutil.copytree(root / "assets/templates/haru-styles" / name, ep)

    def build():
        return subprocess.run([sys.executable, "build.py"], cwd=ep, capture_output=True, text=True, encoding="utf-8", errors="replace")
    r = build()
    assert r.returncode == 0, r.stderr
    assert (ep / page).stat().st_size > 1000

    log = ep / "audio/lines.json"   # 대사만 고치고 음성을 안 바꾸면 멈춘다
    d = json.loads(log.read_text(encoding="utf-8"))
    d["2"][1] += "!"
    log.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    r = build()
    assert r.returncode == 1 and "[2]" in r.stderr


def test_failed_voice_keeps_lines_already_bought(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(STYLES))
    import kit
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(kit.S, "HERE", kit.S.HERE)

    def fake(sid):   # 유료 호출 대신 — 둘째 줄에서 실패한다
        if kit.S.SHORTS[sid]["lines"][0][1] == "둘":
            raise RuntimeError("TTS 실패")
        d = tmp_path / "shorts" / sid / "assets/audio"
        d.mkdir(parents=True, exist_ok=True)
        (d / "0.mp3").write_bytes(b"x")
        (d / "durations.json").write_text('{"0": 1.0}')
    monkeypatch.setattr(kit.S, "make_tts", fake)
    lines = [["H", "하나"], ["T", "둘"]]
    with pytest.raises(RuntimeError):
        kit.make_voice(tmp_path, lines)
    assert kit.stale(tmp_path, lines) == [1]


def test_jjeri_3d_sources_are_complete():
    # 물리 계산은 npm 설치와 몇 분이 걸려 여기서 돌리지 않는다 — 만들 때 읽는 파일이 저장소에 있는지만 본다
    made = {"lib/gsap.min.js", "lib/bake.js", "lib/scene.js", "mix.wav"}   # build.py 가 만든다
    src = set(re.findall(r'src="([^"]+)"', (JJERI / "index.html").read_text(encoding="utf-8"))) - made
    assert src and [s for s in src if not (JJERI / s).is_file()] == []
    sfx = set(re.findall(r"'([\w-]+\.mp3)'", (JJERI / "sfx.mjs").read_text(encoding="utf-8")))
    assert sfx and [s for s in sfx if not (ROOT / "assets/motion/sfx" / s).is_file()] == []
    imports = {m for f in [*JJERI.glob("*.js"), *JJERI.glob("*.mjs")] for m in re.findall(r"from '\./([^']+)'", f.read_text(encoding="utf-8"))}
    fonts = set(re.findall(r'"([\w-]+\.(?:otf|woff2))"', (JJERI / "build.py").read_text(encoding="utf-8")))
    thumb = set(re.findall(r'src="([^"]+)"', (JJERI / "thumb/thumb.html").read_text(encoding="utf-8")))
    need = [JJERI / m for m in imports] + [ROOT / "assets/templates/jjeri-class/assets/fonts" / f for f in fonts] + [JJERI / "thumb" / t for t in thumb] + [JJERI / "narration.flac"]
    assert len(need) >= 9 and [n for n in need if not n.is_file()] == []


def test_skill_points_to_real_files():
    text = SKILL.read_text(encoding="utf-8")
    paths = re.findall(r"`((?:assets|engine)/[^`*]+)`", text) + [str(SKILL.parent.relative_to(ROOT) / p) for p in re.findall(r"\]\((references/[^)]+)\)", text)]
    assert len(paths) >= 9
    assert [p for p in paths if not (ROOT / p).exists()] == []
    assert "`shorts-video`" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
