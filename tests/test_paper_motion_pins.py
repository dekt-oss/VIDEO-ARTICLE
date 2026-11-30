"""Pins for the three review probes: template constants, swapped WAV, edited reference fixture."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts" / "paper_motion_fixture.py"
VOICES = ROOT / "outputs" / "paper-motion-fixture" / "voices"
spec = importlib.util.spec_from_file_location("paper_motion_fixture", ENTRY)
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def blocked(**paths):
    with pytest.raises(fixture.InvalidEvidence) as caught:
        fixture.verify_pins(**paths)
    return caught.value


def test_pins_hold_for_the_repo_files():
    fixture.verify_pins()


def test_edited_template_bar_value_or_arrow_is_blocked(tmp_path):
    template = ROOT / "hf_templates/paper_motion_fixture/index.html"
    for old, new in (("[196,2,8.6]", "[196,2,9.6]"), ("flowPanel(365,\"역류\",true)", "flowPanel(365,\"역류\",false)")):
        text = template.read_text(encoding="utf-8")
        assert old in text
        copy = tmp_path / "index.html"
        copy.write_text(text.replace(old, new), encoding="utf-8")
        error = blocked(template=copy)
        assert (error.reason, str(error)) == ("pin_mismatch", "template")


def test_edited_reference_fixture_is_blocked(tmp_path):
    copy = tmp_path / "ref.json"
    copy.write_text(fixture.REFERENCE.read_text(encoding="utf-8").replace("8.6", "9.6"), encoding="utf-8")
    assert str(blocked(reference=copy)) == "reference"


def test_template_numbers_match_the_fixture():
    claims = json.loads(fixture.REFERENCE.read_text(encoding="utf-8"))["claims"]["power"]["watts"]
    template = fixture.TEMPLATE.read_text(encoding="utf-8")
    pairs = re.findall(r"\[\d+,(\d),([\d.]+)\]", template)
    assert {model: float(value) for model, value in pairs} == {k: v for k, v in claims.items()}


def check_swapped_voice_file_is_blocked(tmp_path):
    for name in ("B1", "B2", "B3", "B4"):
        shutil.copyfile(VOICES / f"{name}.wav", tmp_path / f"{name}.wav")
    fixture.verify_pins(voice_dir=tmp_path)
    shutil.copyfile(VOICES / "B1.wav", tmp_path / "B2.wav")
    assert str(blocked(voice_dir=tmp_path)) == "voice:B2"


def test_cli_blocks_a_voice_dir_with_a_missing_file(tmp_path):
    result = subprocess.run(
        [sys.executable, str(ENTRY), "build", "--mode", "flat", "--out", str(tmp_path / "p"),
         "--gsap", str(tmp_path / "g.js"), "--voice-dir", str(tmp_path)],
        capture_output=True, encoding="utf-8")
    assert result.returncode == 2
    assert json.loads(result.stdout)["reason"] == "pin_mismatch"
    assert not (tmp_path / "p").exists()


# --- LF / CRLF checkouts -------------------------------------------------------------------
CRLF, LF = bytes([13, 10]), bytes([10])
GSAP = ROOT / "outputs" / "paper-motion-fixture" / "vendor" / "gsap.min.js"


def to_lf(data):
    return data.replace(CRLF, LF)


def to_crlf(data):
    return to_lf(data).replace(LF, CRLF)


def mock_checkout(tmp_path, name, newline, edit=None):
    """A copy of the script tree whose Git-managed text uses the given newline (a Linux or Windows checkout)."""
    root = tmp_path / name
    convert = {"lf": to_lf, "crlf": to_crlf}[newline]
    files = ["scripts/paper_motion_fixture.py", "tests/fixtures/paper_motion_teg.json",
             "hf_templates/paper_motion_fixture/index.html"]
    for rel in files:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (ROOT / rel).read_bytes()
        if edit and rel == edit[0]:
            data = data.replace(edit[1], edit[2])
            assert edit[2] in data
        target.write_bytes(convert(data))
    fonts = root / "assets/fonts"
    fonts.mkdir(parents=True)
    for font in ("Pretendard-Bold.otf", "Pretendard-Medium.otf"):
        shutil.copyfile(ROOT / "assets/fonts" / font, fonts / font)  # binary: copied byte for byte
    return root


def cli(root, *args):
    return subprocess.run([sys.executable, str(root / "scripts/paper_motion_fixture.py"), *args],
                          capture_output=True, encoding="utf-8")


@pytest.mark.parametrize("newline", ["lf", "crlf"])
def test_newline_only_change_passes_the_real_cli(tmp_path, newline):
    root = mock_checkout(tmp_path, newline, newline)
    result = cli(root, "check", "--mode", "depth")
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["status"] == "accepted"


@pytest.mark.parametrize("target", ["template", "reference"])
@pytest.mark.parametrize("newline", ["lf", "crlf"])
def test_content_change_is_pin_mismatch_and_builds_no_folder(tmp_path, newline, target):
    edit = {"template": ("hf_templates/paper_motion_fixture/index.html", b"[196,2,8.6]", b"[196,2,9.6]"),
            "reference": ("tests/fixtures/paper_motion_teg.json", b"8.6", b"9.6")}[target]
    root = mock_checkout(tmp_path, newline, newline, edit=edit)
    out = tmp_path / "project"
    for args in (("check", "--mode", "depth"),
                 ("build", "--mode", "depth", "--out", str(out), "--gsap", str(GSAP))):
        result = cli(root, *args)
        assert result.returncode == 2
        report = json.loads(result.stdout)
        assert (report["reason"], report["location"]) == ("pin_mismatch", target)
    assert not out.exists()


def check_lf_and_crlf_checkouts_build_identical_projects(tmp_path):
    built = {}
    for newline in ("lf", "crlf"):
        root = mock_checkout(tmp_path, newline, newline)
        out = tmp_path / ("out-" + newline)
        result = cli(root, "build", "--mode", "depth", "--out", str(out), "--gsap", str(GSAP))
        assert result.returncode == 0, result.stdout
        built[newline] = {name: (out / name).read_bytes() for name in ("index.html", "plan.json")}
    assert built["lf"] == built["crlf"]


def test_binary_pins_stay_byte_exact(tmp_path):
    font = ROOT / "assets/fonts/Pretendard-Bold.otf"
    data = font.read_bytes()
    fonts = tmp_path / "fonts"
    fonts.mkdir()
    shutil.copyfile(ROOT / "assets/fonts/Pretendard-Medium.otf", fonts / "Pretendard-Medium.otf")
    (fonts / "Pretendard-Bold.otf").write_bytes(data[:-1] + bytes([(data[-1] + 1) % 256]))
    assert str(blocked(fonts_dir=fonts)) == "font:Pretendard-Bold.otf"
    # A CRLF -> LF rewrite of a binary is a different file, never folded like text.
    assert fixture.file_sha(font) == fixture.PINS["fonts"]["Pretendard-Bold.otf"]
    assert fixture.file_sha(font, text=True) != fixture.file_sha(font) or CRLF not in data


def test_missing_or_wrong_gsap_fails_at_the_gsap_read_without_a_folder(tmp_path):
    out = tmp_path / "project"
    missing = cli(ROOT, "build", "--mode", "flat", "--out", str(out), "--gsap", str(tmp_path / "none.js"))
    assert missing.returncode == 2
    assert json.loads(missing.stdout)["reason"] == "invalid_input_or_build"
    wrong = tmp_path / "wrong.js"
    wrong.write_bytes(bytes([1, 2, 3]))
    result = cli(ROOT, "build", "--mode", "flat", "--out", str(out), "--gsap", str(wrong))
    assert result.returncode == 2
    assert "GSAP 3.15.0 fixture hash mismatch" in json.loads(result.stdout)["location"]
    assert not out.exists()


def test_local_asset_pins(tmp_path):
    """WAV swap and LF/CRLF builds need the gitignored local assets: one test, so a clean checkout skips once."""
    if not (VOICES.exists() and GSAP.exists()):
        pytest.skip("local WAV/GSAP files are not in this checkout")
    (tmp_path / "voice").mkdir()
    (tmp_path / "build").mkdir()
    check_swapped_voice_file_is_blocked(tmp_path / "voice")
    check_lf_and_crlf_checkouts_build_identical_projects(tmp_path / "build")


def test_runtime_installer_is_off_by_default():
    """Linux 고정 런타임 설치 준비 코드는 환경변수 없이는 아무것도 설치하지 않는다."""
    script = ROOT / "scripts" / "install_paper_motion_runtime.sh"
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash 가 없다")
    import os
    env = {k: v for k, v in os.environ.items() if k != "PAPER_MOTION_RUNTIME_INSTALL"}
    result = subprocess.run([bash, str(script)], capture_output=True, encoding="utf-8", env=env)
    assert result.returncode == 0 and "기본 비활성" in result.stdout
    text = script.read_text(encoding="utf-8")
    assert "92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb" in text
    assert not list((ROOT / ".github" / "workflows").glob("*.yml")) or all(
        "install_paper_motion_runtime" not in f.read_text(encoding="utf-8")
        for f in (ROOT / ".github" / "workflows").glob("*.yml"))
