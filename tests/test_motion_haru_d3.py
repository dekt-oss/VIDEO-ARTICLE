"""D3 — `haru` 버전 키: 기본값 → 지시서 생성·저장 → 렌더 분기 → 섬네일. 가짜 LLM·DB·렌더(비용 0)."""

from __future__ import annotations

import json
import pathlib
import re

import pytest

from engine import config, render, report_db, report_directive, report_draft, report_render
from engine.motion import build, directive, schema

ROOT = pathlib.Path(__file__).resolve().parents[1]
FX = json.loads((ROOT / "tests" / "fixtures" / "motion_haru_eugene.json").read_text(encoding="utf-8"))
DRAFT = {"fact_sheet": FX["fact_sheet"], "script_md": "x"}


def test_haru_is_the_default_and_every_gate_knows_it(monkeypatch):
    assert config.REPORT_DEFAULT_VERSION == config.HARU_VERSION == "haru"
    assert set(config.MOTION_VERSIONS) == set(config.REPORT_ONLY_VERSIONS) == {"haru", "motion"}
    monkeypatch.setattr(config, "DRAFT_CHAINS_DIRECTIVE", True)
    assert report_draft.requested_versions({"version_types": ["haru"]}) == ["haru"]
    edge = (ROOT / "supabase/functions/generate-report-draft/index.ts").read_text(encoding="utf-8")
    assert '"haru"' in re.search(r"const CHAINABLE_VERSIONS = new Set\(\[(.*?)\]\)", edge).group(1)
    route = ROOT / "web/app/api"
    assert "REPORT_REQUESTABLE_VERSIONS.has" in (route / "report-directive-generate/route.ts").read_text(encoding="utf-8")
    assert "KOREAN_ONLY_VERSIONS.has" in (route / "report-directive-approve/route.ts").read_text(encoding="utf-8")


def test_queue_without_version_uses_haru(monkeypatch):
    seen = []
    monkeypatch.setattr(report_db, "claim_report_directive_requests", lambda n: [{"id": "q", "report_id": "r"}])
    monkeypatch.setattr(report_db, "update_report_directive_request", lambda *a: None)
    monkeypatch.setattr(report_directive, "process_report", lambda r, v: seen.append(v))
    report_directive.poll_once()
    assert seen == ["haru"]


@pytest.mark.parametrize("version", ["haru", "motion"])
def test_directive_is_stored_under_its_own_key_with_its_own_prompt(monkeypatch, version):
    rows, seen = [], {}
    monkeypatch.setattr(directive, "call_json", lambda **k: seen.update(k) or json.loads(json.dumps(FX["directive"])))
    monkeypatch.setattr(report_directive, "_generate_with_retry", lambda *a, **k: pytest.fail("그림 정규화로 갔다"))
    monkeypatch.setattr(report_directive.grounding, "attach_report_warning", lambda *a, **k: None)
    monkeypatch.setattr(report_db, "get_report_draft", lambda _id: DRAFT)
    monkeypatch.setattr(report_db, "get_report", lambda _id: {"broker": "유진투자증권"})
    monkeypatch.setattr(report_db, "insert_report_directive", lambda row: rows.append(row) or "d1")
    report_directive.process_report("r1", version)
    row = rows[0]
    assert row["version_type"] == row["header"]["version_type"] == version
    haru = version == "haru"
    assert seen["system"] == (directive.HARU_SYSTEM if haru else directive.MOTION_SYSTEM)
    assert schema.is_haru(row) is haru


def _run_job(monkeypatch, tmp_path, thumbnail, upload):
    d = schema.normalize_motion_directive(FX["directive"], FX["fact_sheet"], FX["broker"], form=config.MOTION_FORM_HARU)
    d.update({"id": "d1", "report_id": ""})
    jobs, seen = [], {}
    monkeypatch.setattr(report_db, "get_report_directive", lambda _id: d)
    monkeypatch.setattr(report_db, "update_report_directive_status", lambda *a: None)
    monkeypatch.setattr(report_db, "update_report_render_job", lambda i, **k: jobs.append(k))
    monkeypatch.setattr(report_db, "upload_render", upload)
    monkeypatch.setattr(render, "_render_cut_clips", lambda *a, **k: pytest.fail("그림 렌더 경로를 탔다"))
    monkeypatch.setattr(report_render.render_qa, "run_qa", lambda p: {"passed": True, "hard_fail": [], "warnings": []})
    monkeypatch.setattr(build, "render", lambda directive_, work_dir, meta, lang="ko": seen.update(haru=schema.is_haru(directive_))
                        or {"mp4": str(tmp_path / "final.mp4"), "total_sec": 60.0, "cut_map": [], "warnings": [], "thumbnail": thumbnail})
    report_render.process_job("j1", "d1", "ko")
    assert seen["haru"] is True
    return jobs[-1]


def test_haru_job_takes_motion_path_and_records_thumbnail_url(monkeypatch, tmp_path):
    uploads = []

    def upload(path, dest, content_type="video/mp4"):
        uploads.append((dest, content_type))
        return "https://x/" + dest

    last = _run_job(monkeypatch, tmp_path, str(tmp_path / "thumb.png"), upload)
    assert uploads == [("report/d1/j1_ko.mp4", "video/mp4"), ("report/d1/j1_ko.png", "image/png")]
    assert last["status"] == "done" and last["qa"]["thumbnail_url"] == "https://x/report/d1/j1_ko.png"


def test_thumbnail_upload_failure_is_a_warning_not_a_failed_job(monkeypatch, tmp_path):
    def upload(path, dest, content_type="video/mp4"):
        if dest.endswith(".png"):
            raise RuntimeError("storage 500")
        return "https://x/" + dest

    last = _run_job(monkeypatch, tmp_path, str(tmp_path / "thumb.png"), upload)
    assert last["status"] == "done" and last["output_url"].endswith(".mp4")
    assert "thumbnail_url" not in last["qa"] and last["qa"]["motion_warnings"] == ["motion_thumbnail_upload_failed"]
