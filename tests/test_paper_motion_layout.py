"""B1/B2 layout regression: nothing leaves the inner panel and the two model drawings keep a gap.

One integration test, so a checkout without the local browser tools skips exactly once (the CI skip
guard counts skipped tests). It needs node + puppeteer-core + a Chromium + the local GSAP file; set
PAPER_FIXTURE_PUPPETEER / PAPER_FIXTURE_CHROME, or the Windows HyperFrames desktop install is used.
The tool check runs BEFORE any build, and the four real cases report which one failed:
flat normal, 2.5D normal, label-off-row probe, model-overlap probe.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts" / "paper_motion_fixture.py"
INSPECT = ROOT / "hf_templates" / "paper_motion_fixture" / "inspect.cjs"
GSAP = ROOT / "outputs" / "paper-motion-fixture" / "vendor" / "gsap.min.js"
HF = Path.home() / "AppData/Local/Programs/HyperFrames/resources/app.asar.unpacked/node_modules/puppeteer-core"
CHROME_GLOB = Path.home() / ".cache/hyperframes/chrome/chrome-headless-shell"


def preflight():
    """Return (puppeteer, chrome) or skip. Must run before build: build needs the GSAP file too."""
    puppeteer = Path(os.environ.get("PAPER_FIXTURE_PUPPETEER", HF))
    chrome = os.environ.get("PAPER_FIXTURE_CHROME")
    if not chrome and CHROME_GLOB.exists():
        found = sorted(CHROME_GLOB.glob("*/*/chrome-headless-shell.exe"))
        chrome = str(found[-1]) if found else None
    if not (shutil.which("node") and puppeteer.exists() and chrome and GSAP.exists()):
        pytest.skip("node/puppeteer-core/chromium/gsap fixture not available")
    return puppeteer, chrome


def build(mode, out):
    subprocess.run(
        [sys.executable, str(ENTRY), "build", "--mode", mode, "--out", str(out), "--gsap", str(GSAP)],
        check=True, capture_output=True, encoding="utf-8",
    )


def inspect(project, tools):
    puppeteer, chrome = tools
    return subprocess.run(
        ["node", str(INSPECT), str(project), str(puppeteer), chrome],
        capture_output=True, encoding="utf-8",
    )


def kinds(result):
    return {v["kind"] for v in json.loads(result.stdout)["violations"]}


def case_normal(tmp_path, tools, mode):
    project = tmp_path / mode
    build(mode, project)
    result = inspect(project, tools)
    if result.returncode != 0:
        return f"exit {result.returncode}: {result.stdout[-300:]}"
    report = json.loads(result.stdout)
    if report["violations"]:
        return f"violations {sorted(kinds(result))}"
    if set(report["modelGap"]) != {"B1", "B2"} or min(report["modelGap"].values()) < 16:
        return f"model gap {report['modelGap']}"
    return None


def case_probe(tmp_path, tools, name, old, new, expected):
    """Negative control: the changed drawing must fail with the expected violation kind."""
    project = tmp_path / name
    build("depth", project)
    index = project / "index.html"
    text = index.read_text(encoding="utf-8")
    if old not in text:
        return f"probe target not found: {old}"
    index.write_text(text.replace(old, new, 1), encoding="utf-8")
    result = inspect(project, tools)
    if result.returncode != 1 or expected not in kinds(result):
        return f"expected exit 1 with {expected}, got exit {result.returncode} {sorted(kinds(result))}"
    return None


def test_local_browser_layout_checks(tmp_path):
    tools = preflight()
    outcomes = {
        "flat_normal": case_normal(tmp_path, tools, "flat"),
        "depth_normal": case_normal(tmp_path, tools, "depth"),
        "model_overlap_probe": case_probe(
            tmp_path, tools, "overlap", "</style>",
            '.svg g.model[data-model="2"]{transform:translateY(150px)}</style>', "model_gap"),
        "label_off_row_probe": case_probe(
            tmp_path, tools, "label",
            'text(33, y + 69, "고온 유로", "hot")', 'text(33, y + 125, "고온 유로", "hot")', "label_level"),
    }
    failed = {name: why for name, why in outcomes.items() if why}
    assert not failed, f"failed cases: {failed}"
