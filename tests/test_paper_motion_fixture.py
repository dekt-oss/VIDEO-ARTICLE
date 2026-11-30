import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts" / "paper_motion_fixture.py"
FIXTURE = ROOT / "tests" / "fixtures" / "paper_motion_teg.json"


@pytest.mark.parametrize(
    "case,expected_code,expected_pattern",
    [
        ("full", 0, "section_25d"),
        ("missing_panel", 0, "summary"),
        ("abstract", 0, "summary"),
        ("unsupported_part", 2, "unsupported_claim"),
        ("unsupported_motion", 2, "unsupported_claim"),
        ("wrong_direction", 2, "unsupported_claim"),
        ("wrong_point", 2, "unsupported_claim"),
        ("wrong_page", 2, "evidence_mismatch"),
        ("wrong_snapshot", 2, "evidence_mismatch"),
        ("power_swap", 2, "unsupported_claim"),
        ("script_injection", 2, "scene_mismatch"),
    ],
)
def test_paper_fixture_cli(tmp_path, case, expected_code, expected_pattern):
    value = json.loads(FIXTURE.read_text(encoding="utf-8"))
    if case == "missing_panel":
        del value["anchors"]["c3"]
    if case == "abstract":
        value["anchors"] = {"abstract": value["anchors"]["abstract"]}
    if case == "unsupported_part":
        value["claims"]["cross3"]["parts"].append("fan_3")
    if case == "unsupported_motion":
        value["claims"]["cross3"]["motion"].append("heat_to_electricity")
    if case == "wrong_direction":
        value["claims"]["flow2"]["directions"]["counter"][1] = "right"
    if case == "wrong_point":
        value["claims"]["flow2"]["points"][1].reverse()
    if case == "wrong_page":
        value["anchors"]["c3"][0] = 7
    if case == "wrong_snapshot":
        value["source_snapshot_id"] = "sha256:unknown"
    if case == "power_swap":
        value["claims"]["power"]["watts"]["2"] = 10.45
    if case == "script_injection":
        value["scenes"][0]["captions"] = ["unexpected claim"]
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps(value), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ENTRY), "check", "--input", str(input_path), "--mode", "depth"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == expected_code, result.stderr
    report = json.loads(result.stdout)
    if expected_code:
        assert report["status"] == "blocked"
        assert report["reason"] == expected_pattern
    else:
        plans = {scene["id"]: scene for scene in report["scenes"]}
        target = "B2" if case == "missing_panel" else "B1"
        assert plans[target]["pattern"] == expected_pattern
        if case == "missing_panel":
            assert plans["B1"]["pattern"] == "section_25d"
            assert plans["B2"]["missing_anchors"] == ["c3"]
        if case == "abstract":
            assert all(scene["pattern"] == "summary" for scene in plans.values())
            assert all(scene["anchors"] == ["abstract"] for scene in plans.values())
            assert not any(scene["caption_claims"] for scene in plans.values())


def test_blocked_build_writes_no_project(tmp_path):
    value = json.loads(FIXTURE.read_text(encoding="utf-8"))
    value["claims"]["flow2"]["model"] = 3
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps(value), encoding="utf-8")
    out = tmp_path / "project"
    result = subprocess.run(
        [sys.executable, str(ENTRY), "build", "--input", str(input_path),
         "--mode", "depth", "--out", str(out), "--gsap", str(tmp_path / "missing.js")],
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == 2, result.stderr
    assert json.loads(result.stdout)["reason"] == "unsupported_claim"
    assert not out.exists()
