"""Codex 코드 리뷰(task_714a32f249e5) 다섯 항목 + UUID/폴링 — 결함별 RED/GREEN 시험(격리 시험 DB, 운영 무관).

1 승인 원천·DOI/핀 재검증  2 시도 토큰·만료·시도별 파일  3 고아 정리·타임아웃 뒤 커밋  4 QA 누락=실패
5 웹 기본 OFF·전용 DB·무키 개발 예외 차단  + UUID 정규화·폴링 복구(순수 로직은 web/lib/paperMotion.test.ts).
node 와 web/node_modules(@electric-sql/pglite)가 없으면 모듈 단위로 한 번만 건너뛴다.
"""
import os
import pathlib
import shutil
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
if shutil.which("node") is None or not (ROOT / "web" / "node_modules" / "@electric-sql" / "pglite").exists():
    pytest.skip("node·web 의존성(@electric-sql/pglite)이 없어 논문 모션 리뷰 수정 시험을 건너뜁니다", allow_module_level=True)

import paper_motion_support as sup  # noqa: E402
from engine.paper_motion import rpc, worker  # noqa: E402

TOKEN_ARGS = {"output_sha256": "0" * 64, "output_bytes": 1}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    b = sup.Bridge()
    monkeypatch.setenv("PAPER_MOTION_RPC_URL", b.rpc_url)
    monkeypatch.setenv("PAPER_MOTION_RESULT_DIR", str(tmp_path / "results"))
    (tmp_path / "results").mkdir()
    fake = tmp_path / "gsap.js"
    fake.write_text("x")
    monkeypatch.setenv("PAPER_MOTION_GSAP", str(fake))
    yield b
    b.close()


def err(fn, payload):
    with pytest.raises(rpc.PmError) as e:
        rpc.call(fn, payload)
    return e.value


def results(tmp_path):
    worker._result_dir()                       # 실제 워커처럼 첫 사용에서 전용 폴더 표식을 만든다
    return pathlib.Path(os.environ["PAPER_MOTION_RESULT_DIR"])


# ── 1. 승인 원천 · DOI/핀 재검증 ─────────────────────────────────────────────
def test_video_marker_in_published_is_not_an_approval(env):
    """render-result 가 쓰는 "[영상] <주소>" 를 승인으로 쓰면 안 된다."""
    b = env
    pid = sup.seed(b, approved=False, script="[영상] https://example.test/x.mp4")
    assert err("pm_approve", {"paper_id": pid}).code == "not_approvable"
    assert err("pm_request", {"paper_id": pid}).code == "not_eligible"
    ok = sup.seed(b, approved=False)
    assert err("pm_request", {"paper_id": ok}).message == "approval_required"     # 승인 스냅샷이 없으면 요청 불가
    rpc.call("pm_approve", {"paper_id": ok})
    assert rpc.call("pm_request", {"paper_id": ok})["status"] == "queued"


def test_later_overwrite_of_published_revokes(env):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})
    b.sql("update published set final_script = '[영상] https://example.test/x.mp4' where paper_id = $1", [pid])
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    assert b.sql("select error from paper_motion_jobs")[0]["error"] == "approval_changed"


def test_draft_change_and_reapproval_new_revision(env):
    b = env
    pid = sup.seed(b)
    j1 = rpc.call("pm_request", {"paper_id": pid})
    b.sql("update drafts set script_md = '초안을 고쳤다 가나다라마바사아' where paper_id = $1", [pid])
    assert rpc.call("pm_status", {"paper_id": pid})["reason"] == "approval_stale"     # 초안이 바뀌면 재승인 필요
    assert err("pm_request", {"paper_id": pid}).message == "approval_stale"
    rpc.call("pm_approve", {"paper_id": pid})
    assert rpc.call("pm_claim", {"worker": "w"}) is None                               # 옛 잡은 철회
    assert b.sql("select status from paper_motion_jobs where id = $1", [j1["id"]])[0]["status"] == "revoked"
    assert rpc.call("pm_request", {"paper_id": pid})["id"] != j1["id"]


def test_same_revision_pin_change_and_doi_change_revoke(env):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})
    b.sql("update pm_registry set template_sha = $1", ["f" * 64])                       # revision 은 그대로
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    assert b.sql("select error from paper_motion_jobs")[0]["error"] == "pins_changed"
    b.sql("update pm_registry set template_sha = $1", [worker.load_fixture().PINS["template"]])   # 핀 원복 뒤 새 승인
    pid2 = sup.seed(b, script="다른 승인 대본 입니다 가나다라마")
    rpc.call("pm_request", {"paper_id": pid2})
    b.sql("update papers set doi = '10.1000/other' where id = $1", [pid2])
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    assert b.sql("select error from paper_motion_jobs order by created_at desc")[0]["error"] in ("doi_changed", "registry_disabled")


def test_python_independently_rejects_other_doi_and_snapshot(env):
    base = {"id": "00000000-0000-0000-0000-000000000001", "attempts": 1, "attempt_token": "t",
            "doi": "10.1000/other", "pins": {}}
    with pytest.raises(worker.JobFailure) as e:
        worker.process(base, worker="w", tts=lambda t, o: 1.0)
    assert "허용 DOI" in str(e.value) and not e.value.retryable
    fx = worker.load_fixture()
    data = fx.read_json(fx.REFERENCE)
    job = {**base, "doi": data["doi"], "pins": {"snapshot_sha": fx.PINS["reference"], "template_sha": fx.PINS["template"],
           "gsap_sha": worker.GSAP_SHA, "fonts": fx.PINS["fonts"], "hf_version": "hyperframes@0.9.72",
           "source_id": "sha256:wrong"}}
    with pytest.raises(worker.JobFailure) as e:
        worker.process(job, worker="w", tts=lambda t, o: 1.0)
    assert "스냅샷" in str(e.value)


# ── 2. 시도 토큰 · 만료 · 시도별 파일 ──────────────────────────────────────────
def test_attempt_token_and_lease_expiry_fence_stale_workers(env):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})
    a = rpc.call("pm_claim", {"worker": "w"})
    assert a["attempt_token"]
    name = f"{a['id']}.{a['attempts']}.mp4"
    assert err("pm_heartbeat", {"id": a["id"], "worker": "w", "token": "00000000-0000-0000-0000-000000000009"}).code == "lease_lost"
    b.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute' where id = $1", [a["id"]])
    for fn, extra in (("pm_heartbeat", {}), ("pm_fail", {"error": "x"}),
                      ("pm_complete", {"output_name": name, **TOKEN_ARGS})):
        assert err(fn, {"id": a["id"], "worker": "w", "token": a["attempt_token"], **extra}).code == "lease_lost", fn
    again = rpc.call("pm_claim", {"worker": "w"})                                     # 다시 줄에 서고 새 시도
    assert again["attempts"] == 2 and again["attempt_token"] != a["attempt_token"]
    for fn, extra in (("pm_heartbeat", {}), ("pm_fail", {"error": "x"}),
                      ("pm_complete", {"output_name": name, **TOKEN_ARGS})):
        assert err(fn, {"id": a["id"], "worker": "w", "token": a["attempt_token"], **extra}).code == "lease_lost", fn
    new_name = f"{again['id']}.{again['attempts']}.mp4"
    assert err("pm_complete", {"id": a["id"], "worker": "w", "token": again["attempt_token"],
                               "output_name": name, **TOKEN_ARGS}).code == "bad_output"   # 시도별 이름이 아니면 거절
    done = rpc.call("pm_complete", {"id": a["id"], "worker": "w", "token": again["attempt_token"],
                                    "output_name": new_name, **TOKEN_ARGS, "tts": [], "qa": {}})
    assert done["status"] == "done" and done["output_name"] == new_name


def test_attempt_outputs_never_overwrite_each_other(env, tmp_path):
    out = results(tmp_path)
    src = tmp_path / "x.mp4"
    src.write_bytes(b"new")
    first = worker.place_output(src, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa.1.mp4", "abcdef01-1")
    first.write_bytes(b"good")
    with pytest.raises(worker.JobFailure):                                             # 같은 이름은 덮어쓰지 않는다
        worker.place_output(src, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa.1.mp4", "abcdef02-2")
    assert first.read_bytes() == b"good"
    second = worker.place_output(src, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa.2.mp4", "abcdef03-3")
    assert second.exists() and first.exists() and not list(out.glob("*.part"))


# ── 3. 고아 정리 · 타임아웃 뒤 커밋 ─────────────────────────────────────────────
def _put(out, name, age_sec=7200):
    p = out / name
    p.write_bytes(b"x")
    old = time.time() - age_sec
    os.utime(p, (old, old))
    return p


def test_orphan_sweep_keeps_live_results_and_removes_unreferenced(env, tmp_path, monkeypatch):
    b = env
    out = results(tmp_path)
    pid = sup.seed(b)
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    live = f"{j['id']}.{c['attempts']}.mp4"
    _put(out, live, 0)
    rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": live,
                             **TOKEN_ARGS, "tts": [], "qa": {}})
    stale = _put(out, "11111111-1111-1111-1111-111111111111.1.mp4")            # 어느 잡도 모른다(삭제된 논문·실패한 시도)
    part = _put(out, "11111111-1111-1111-1111-111111111111.1.abcdef01.part")
    fresh = _put(out, "22222222-2222-2222-2222-222222222222.1.mp4", 5)         # 방금 만든 것(아직 완료 호출 전일 수 있음)
    worker.purge()
    assert (out / live).exists() and fresh.exists()
    assert not stale.exists() and not part.exists()


def test_unviewed_done_result_is_revoked_and_purged_by_the_next_poll(env, tmp_path):
    b = env
    out = results(tmp_path)
    pid = sup.seed(b)
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    name = f"{j['id']}.{c['attempts']}.mp4"
    _put(out, name, 0)
    rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                             **TOKEN_ARGS, "tts": [], "qa": {}})
    b.sql("update published set final_script = '다시 쓴 대본 입니다 가나다라마바사' where paper_id = $1", [pid])
    worker.poll_once("p", tts=lambda t, o: 1.0)                                     # 아무도 조회하지 않았다
    assert b.sql("select status from paper_motion_jobs where id = $1", [j["id"]])[0]["status"] == "revoked"
    assert not (out / name).exists()


def test_paper_deleted_cascade_leaves_no_file(env, tmp_path):
    b = env
    out = results(tmp_path)
    pid = sup.seed(b)
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    name = f"{j['id']}.{c['attempts']}.mp4"
    p = _put(out, name)
    rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                             **TOKEN_ARGS, "tts": [], "qa": {}})
    b.sql("delete from papers where id = $1", [pid])
    worker.purge()
    assert not p.exists()


def test_timeout_after_commit_keeps_the_file_and_timeout_before_commit_is_swept(env, tmp_path, monkeypatch):
    b = env
    out = results(tmp_path)
    real = rpc.call

    def commit_then_timeout(fn, payload=None, timeout=60):
        res = real(fn, payload, timeout)
        if fn == "pm_complete":
            raise TimeoutError("응답이 늦었다")
        return res
    assert worker.finish_upload is not None
    pid = sup.seed(b)
    j = real("pm_request", {"paper_id": pid})
    c = real("pm_claim", {"worker": "w"})
    name = f"{j['id']}.{c['attempts']}.mp4"
    f = _put(out, name, 0)
    monkeypatch.setattr(rpc, "call", commit_then_timeout)
    with pytest.raises(TimeoutError):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    monkeypatch.setattr(rpc, "call", real)
    assert f.exists()                                                                # DB 는 커밋됐다 — 지우면 done 이 깨진다
    assert b.sql("select status, output_name from paper_motion_jobs")[0] == {"status": "done", "output_name": name}

    def timeout_before(fn, payload=None, timeout=60):
        if fn == "pm_complete":
            raise TimeoutError("연결 실패")
        return real(fn, payload, timeout)
    pid2 = sup.seed(b, script="두 번째 대본 입니다 가나다라마바")
    j2 = real("pm_request", {"paper_id": pid2})
    c2 = real("pm_claim", {"worker": "w"})
    name2 = f"{j2['id']}.{c2['attempts']}.mp4"
    f2 = _put(out, name2, 7200)
    monkeypatch.setattr(rpc, "call", timeout_before)
    with pytest.raises(TimeoutError):
        worker.finish_upload(j2["id"], "w", c2["attempt_token"], f2, name2, [], {})
    monkeypatch.setattr(rpc, "call", real)
    assert f2.exists()                                                               # 알 수 없으니 지우지 않고
    b.sql("update paper_motion_jobs set status = 'failed' where id = $1", [j2["id"]])
    worker.purge()
    assert f2.exists() is False and f.exists()                                       # 고아 정리가 치운다(DB 가 참조하지 않으므로)


# ── 4. QA 누락·오류는 done 금지 ───────────────────────────────────────────────
def test_missing_or_broken_qa_tools_fail_the_job(monkeypatch, tmp_path):
    for k in ("PAPER_MOTION_PUPPETEER", "PAPER_MOTION_CHROME"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(worker.JobFailure) as e:
        worker.layout_qa(tmp_path)
    assert "QA 도구" in str(e.value)
    monkeypatch.setenv("PAPER_MOTION_PUPPETEER", str(tmp_path / "nope"))
    monkeypatch.setenv("PAPER_MOTION_CHROME", str(tmp_path / "nochrome"))
    with pytest.raises(worker.JobFailure):
        worker.layout_qa(tmp_path)


# ── UUID 정규화 ───────────────────────────────────────────────────────────────
def test_uppercase_uuid_does_not_create_a_second_job(env):
    pid = sup.seed(env)
    j1 = rpc.call("pm_request", {"paper_id": pid})
    j2 = rpc.call("pm_request", {"paper_id": pid.upper()})
    assert j2["duplicate"] is True and j2["id"] == j1["id"]


# ── 5. 웹 기본 OFF · 전용 DB · 무키 개발 예외 ─────────────────────────────────
ROUTES = sorted((ROOT / "web" / "app" / "api").glob("paper-motion-*/route.ts"))


def test_web_routes_are_gated_off_by_default_and_use_a_dedicated_db():
    assert len(ROUTES) == 5
    for route in ROUTES:
        text = route.read_text(encoding="utf-8")
        assert "paperMotionGate" in text and "supabase/server" not in text and "queueWriter" not in text, route.parent.name
        first = [l for l in text.splitlines() if "await paperMotionGate()" in l]
        assert first, route.parent.name
        assert text.index("await paperMotionGate()") < text.index(".rpc("), route.parent.name   # 호출 전에 문을 먼저
    guard = (ROOT / "web" / "lib" / "paperMotionServer.ts").read_text(encoding="utf-8")
    for needle in ("PAPER_MOTION_ENABLED", "OPERATOR_KEY", "PAPER_MOTION_SUPABASE_URL", "PAPER_MOTION_SUPABASE_KEY",
                   "await requireOperator()"):
        assert needle in guard
    assert 'process.env.PAPER_MOTION_USE_APP_DB === "1"' in guard and "url === process.env.NEXT_PUBLIC_SUPABASE_URL" in guard                                    # 기본 DB 로 폴백하지 않는다
    panel = (ROOT / "web" / "components" / "PaperMotionPanel.tsx").read_text(encoding="utf-8")
    assert "NEXT_PUBLIC_PAPER_MOTION_ENABLED" in panel
    page = (ROOT / "web" / "app" / "paper-motion" / "[paperId]" / "page.tsx").read_text(encoding="utf-8")
    assert "notFound" in page and "NEXT_PUBLIC_PAPER_MOTION_ENABLED" in page
