"""지시서를 만드는 **모든** 워크플로가 같은 키를 들고 있는가 (2026-09-23 리뷰).

무엇이 있었나
------------
지시서는 한 곳에서만 만들어지지 않는다. 같은 `normalize_directive` 가 다섯 워크플로에서 돈다:

    draft.yml         engine.draft · engine.directive     (대시보드 버튼)
    engine.yml        engine.draft                        (야간 크론이 밀린 초안을 잇는다)
    queues.yml        engine.report_draft · report_directive
    report-draft.yml  engine.report_draft                 (초안 뒤 리포트 지시서를 잇는다)
    report-video.yml  engine.report_directive

PR #50 은 Jev 를 draft.yml·queues.yml **둘에만** 실었다. 나머지 셋에서 만들어진 지시서는
Jev 없이 정규식만으로 판정된다 — **같은 지시서가 어느 버튼·크론을 탔느냐에 따라 다른
판정**을 받는다. 그리고 리뷰에서 같은 모양의 구멍이 하나 더 나왔다: 논문 지시서 기본 모델이
deepseek-v4-pro 인데 engine.yml 에 DEEPSEEK_API_KEY 가 없었다(draft.yml 에만 있었다).

사람이 워크플로를 하나씩 기억해서 맞추는 방식은 이미 두 번 빠졌다. 그래서 기계가 센다.
"""

from __future__ import annotations

import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"

#: 실행하면 `directive.normalize_directive`(= 실사형 게이트 = Jev)를 타는 모듈.
#: 초안 모듈이 들어 있는 이유: 초안 뒤에 **같은 실행에서** 지시서를 잇는다(chain_directives).
DIRECTIVE_MAKERS = ("engine.directive", "engine.draft", "engine.report_directive",
                    "engine.report_draft", "scripts.regen_from_draft")
#: 그중 **논문** 지시서를 만드는 것 — 기본 모델이 deepseek-v4-pro 라 그 키가 있어야 한다.
PAPER_DIRECTIVE_MAKERS = ("engine.directive", "engine.draft", "scripts.regen_from_draft")

_RUN = re.compile(r"python3?\s+-m\s+([\w.]+)")


def _steps():
    """(파일, 스텝 이름, 실행 모듈들, 그 스텝이 보는 env 키) 를 전부 낸다."""
    for f in sorted(WF.glob("*.yml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        wf_env = set((doc.get("env") or {}).keys())
        for job in (doc.get("jobs") or {}).values():
            job_env = wf_env | set((job.get("env") or {}).keys())
            for step in job.get("steps") or []:
                # 셸 주석은 뺀다 — "지시서 생성(python -m engine.report_directive)은 …" 같은
                # 설명 줄이 실행으로 잡히면 설치 스텝에까지 키를 요구하게 된다(실측).
                run = "\n".join(ln for ln in str(step.get("run") or "").splitlines()
                                if not ln.lstrip().startswith("#"))
                mods = set(_RUN.findall(run))
                if mods:
                    env = job_env | set((step.get("env") or {}).keys())
                    yield f.name, step.get("name") or "?", mods, env


def _makers(targets):
    return [(f, n, m, e) for f, n, m, e in _steps() if m & set(targets)]


def test_the_scan_actually_finds_the_directive_steps():
    """아무것도 못 찾고 통과하면 이 파일은 아무것도 지키지 않는다."""
    files = {f for f, *_ in _makers(DIRECTIVE_MAKERS)}
    assert {"draft.yml", "engine.yml", "queues.yml",
            "report-draft.yml", "report-video.yml"} <= files, files


@pytest.mark.parametrize("key", ["JEV_API_KEY", "JEV_ENABLED"])
def test_every_directive_path_carries_the_judge(key):
    missing = [f"{f} · {n}" for f, n, _m, env in _makers(DIRECTIVE_MAKERS) if key not in env]
    assert not missing, (
        f"{key} 가 빠진 지시서 경로: {missing} — 같은 지시서가 경로에 따라 다른 판정을 받는다")


def test_every_paper_directive_path_carries_the_directive_model_key():
    from engine import config
    if not config.MODEL_DIRECTIVE.startswith("deepseek"):
        pytest.skip("논문 지시서 기본 모델이 deepseek 가 아니다")
    missing = [f"{f} · {n}" for f, n, _m, env in _makers(PAPER_DIRECTIVE_MAKERS)
               if "DEEPSEEK_API_KEY" not in env]
    assert not missing, (
        f"DEEPSEEK_API_KEY 가 빠진 논문 지시서 경로: {missing} — "
        "초안은 멀쩡히 돌고 이어지는 지시서 단계만 조용히 죽는다")

@pytest.mark.parametrize("key", [
    "DRINKS_JJERI_GENERATE_ENABLED",
    "DRINKS_JJERI_ANATOMY_GENERATE_ENABLED",
])
def test_drinks_develop_job_uses_repository_flag_defaulting_to_on(key):   # 2026-12-03 제작 개편: 기본 켬, 저장소 변수 0 으로 끔
    doc = yaml.safe_load((WF / "drinks-develop.yml").read_text(encoding="utf-8"))
    job = doc["jobs"]["develop"]
    assert job["env"].get(key) == "${{ vars." + key + " || '1' }}"
    worker = [step for step in job["steps"] if "engine.drinks_develop" in _RUN.findall(step.get("run", ""))]
    assert len(worker) == 1
    assert key not in worker[0].get("env", {})


@pytest.mark.parametrize(("generate", "anatomy", "expected"), [
    (False, False, {}),
    (False, True, {}),
    (True, False, {"allow_jjeri": True}),
    (True, True, {"allow_jjeri": True, "allow_jjeri_anatomy_generate": True}),
])
def test_drinks_develop_worker_requires_both_flags_for_anatomy(monkeypatch, generate, anatomy, expected):
    from engine import drinks_develop as worker

    claimed = []

    def rpc(name, payload):
        if name == "drinks_studio_recover_all":
            return {"recovered": []}
        assert name == "drinks_start_develop"
        claimed.append(payload)
        return {"job": None}

    monkeypatch.setattr(worker.config, "DRINKS_JJERI_GENERATE_ENABLED", generate)
    monkeypatch.setattr(worker.config, "DRINKS_JJERI_ANATOMY_GENERATE_ENABLED", anatomy)
    monkeypatch.setattr(worker.config, "WORKER_ID", "workflow-test")
    monkeypatch.setattr(worker, "supabase_rpc", lambda: rpc)

    assert worker.main(["--max-jobs", "1"]) == 0
    assert claimed == [{"worker_id": "workflow-test", **expected}]


#: 음성을 합성하는 워커. 주류(drinks_produce)는 제공자를 DRINKS_TTS 로 고르고 TTS 전용 키 이름을 쓴다.
SPEAKERS = ("engine.render", "engine.report_render", "engine.drinks_produce", "scripts.sample_continuity.run")


def test_no_workflow_installs_or_selects_edge():
    for f in sorted(WF.glob("*.yml")):
        src = f.read_text(encoding="utf-8")
        assert not re.search("edge" + "[_-]tts", src), f.name
        for line in src.splitlines():
            if re.match(r"\s*(\w*TTS_PROVIDER|DRINKS_TTS):", line):
                assert "edge" not in line.split("#")[0], f"{f.name}: {line.strip()}"


def test_every_speaking_step_gets_gemini_and_its_key():
    seen = set()
    for f in sorted(WF.glob("*.yml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for job in (doc.get("jobs") or {}).values():
            for step in job.get("steps") or []:
                run = "\n".join(ln for ln in str(step.get("run") or "").splitlines() if not ln.lstrip().startswith("#"))
                mods = set(_RUN.findall(run)) & set(SPEAKERS)
                if not mods:
                    continue
                env = {**(doc.get("env") or {}), **(job.get("env") or {}), **(step.get("env") or {})}
                where = f"{f.name}: {step.get('name')}"
                provider = env.get("DRINKS_TTS" if "engine.drinks_produce" in mods else "TTS_PROVIDER")
                assert "gemini" in str(provider), where
                assert env.get("GEMINI_API_KEY") or env.get("GEMINI_TTS_API_KEY"), where
                seen.add(f.name)
    assert {"queues.yml", "report-video.yml", "render.yml", "sample-continuity.yml", "drinks-produce.yml"} <= seen
