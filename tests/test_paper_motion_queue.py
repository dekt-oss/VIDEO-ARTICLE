"""논문 모션 전용 큐 — 격리 시험 DB(PGlite, 운영과 무관)에서 SQL 계약과 폴러를 검증한다.

검증: 기본 OFF · 정확한 DOI · 승인 대본 필요 · force/버전/언어 키 거절 · 중복 요청 접힘 · 승인 변경 철회(요청 뒤·처리 중) ·
취소 · 재시도 상한 · 임대 만료 · 결과 만료/파일 정리 · 권한(service_role 만) · TTS 실패/무음 = 잡 실패(거짓 성공 없음) ·
기존 소비자(렌더 큐·지시서·공개 Storage·YouTube·버전 목록)에 새 형식이 새지 않음.
node 와 web/node_modules(@electric-sql/pglite)가 없으면 모듈 단위로 한 번만 건너뛴다.
"""
import json
import os
import pathlib
import shutil
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
if shutil.which("node") is None or not (ROOT / "web" / "node_modules" / "@electric-sql" / "pglite").exists():
    pytest.skip("node·web 의존성(@electric-sql/pglite)이 없어 논문 모션 큐 시험을 건너뜁니다", allow_module_level=True)

import paper_motion_support as sup  # noqa: E402
from engine.paper_motion import rpc, worker  # noqa: E402


@pytest.fixture()
def env(tmp_path, monkeypatch):
    b = sup.Bridge()
    monkeypatch.setenv("PAPER_MOTION_RPC_URL", b.rpc_url)
    monkeypatch.setenv("PAPER_MOTION_RESULT_DIR", str(tmp_path / "results"))
    fake_gsap = tmp_path / "gsap.js"
    fake_gsap.write_text("x")
    monkeypatch.setenv("PAPER_MOTION_GSAP", str(fake_gsap))   # TTS 단계에서 먼저 실패하는 시험용(렌더 안 함)
    yield b
    b.close()


def err(fn, payload):
    with pytest.raises(rpc.PmError) as e:
        rpc.call(fn, payload)
    return e.value


def test_default_off_and_exact_doi_and_approval(env):
    b = env
    pid = sup.seed(b, enabled=False)
    assert err("pm_request", {"paper_id": pid}).message == "disabled"
    assert rpc.call("pm_status", {"paper_id": pid})["eligible"] is False
    b.sql("update pm_settings set value = 'true'::jsonb where key = 'enabled'")
    b.sql("update pm_registry set enabled = false")
    assert err("pm_request", {"paper_id": pid}).message == "registry_disabled"
    b.sql("update pm_registry set enabled = true")
    # 비슷한 DOI·다른 DOI 는 허용되지 않는다(유사 매칭 없음).
    for doi in ("10.3390/en10091330", "https://doi.org/10.3390/en10091329", "10.3390/en1009132"):
        other = b.sql("insert into papers(doi, title) values ($1, 'x') returning id", [doi])[0]["id"]
        b.sql("insert into published(paper_id, final_script) values ($1, '승인됨')", [other])
        assert err("pm_request", {"paper_id": other}).message == "doi_not_allowed"
    nodoi = b.sql("insert into papers(doi, title) values (null, 'x') returning id")[0]["id"]
    assert err("pm_request", {"paper_id": nodoi}).message == "doi_not_allowed"
    unapproved = sup.seed(b, approved=False)
    assert err("pm_request", {"paper_id": unapproved}).message == "approval_required"
    nopub = b.sql("insert into papers(doi, title) values ('10.3390/en10091329', 'x') returning id")[0]["id"]
    assert err("pm_request", {"paper_id": nopub}).message == "not_approved"
    assert rpc.call("pm_status", {"paper_id": pid})["eligible"] is True


def test_request_accepts_only_paper_id_and_dedupes(env):
    pid = sup.seed(env)
    for extra in ("force", "version_type", "lang", "cuts", "voice", "directive_id"):
        assert err("pm_request", {"paper_id": pid, extra: True}).code == "bad_input"
    j1 = rpc.call("pm_request", {"paper_id": pid})
    j2 = rpc.call("pm_request", {"paper_id": pid})
    assert j1["duplicate"] is False and j2["duplicate"] is True and j1["id"] == j2["id"]
    assert j1["lang"] == "ko" and j1["pins"]["hf_version"] == "hyperframes@0.9.72"
    assert env.sql("select count(*) as n from paper_motion_jobs")[0]["n"] == 1


def test_approval_change_revokes_before_claim_and_during_processing(env):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})
    b.sql("update published set final_script = '다시 쓴 승인 대본 입니다 가나다라' where paper_id = $1", [pid])
    assert rpc.call("pm_claim", {"worker": "w1"}) is None                # 요청 뒤 승인 변경 → 철회, 일 안 줌
    assert b.sql("select status, error from paper_motion_jobs")[0] == {"status": "revoked", "error": "approval_changed"}
    rpc.call("pm_approve", {"paper_id": pid})                            # 재승인하면 새 승인 리비전
    j = rpc.call("pm_request", {"paper_id": pid})                        # 새 승인 리비전은 새 잡이 된다
    claimed = rpc.call("pm_claim", {"worker": "w1"})
    assert claimed["id"] == j["id"] and claimed["status"] == "processing"
    b.sql("update published set final_script = '또 바뀜 입니다 가나다라마바' where paper_id = $1", [pid])
    out = rpc.call("pm_complete", {"id": claimed["id"], "worker": "w1", "token": claimed["attempt_token"],
                                   "output_name": f"{claimed['id']}.{claimed['attempts']}.mp4",
                                   "output_sha256": "0" * 64, "output_bytes": 1})
    assert out == {"revoked": True, "reason": "approval_changed"}
    assert b.sql("select status, output_name from paper_motion_jobs where id = $1", [claimed["id"]])[0] == {
        "status": "revoked", "output_name": None}


def test_cancel_and_claimant_fencing(env):
    pid = sup.seed(env)
    j = rpc.call("pm_request", {"paper_id": pid})
    assert rpc.call("pm_cancel", {"id": j["id"]})["status"] == "canceled"
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    j2 = rpc.call("pm_request", {"paper_id": pid})                       # 취소된 요청 키는 다시 열린다
    assert j2["duplicate"] is False and j2["id"] != j["id"]
    c = rpc.call("pm_claim", {"worker": "w1"})
    name = f"{c['id']}.{c['attempts']}.mp4"
    assert err("pm_complete", {"id": c["id"], "worker": "other", "token": c["attempt_token"], "output_name": name,
                               "output_sha256": "0" * 64, "output_bytes": 1}).code == "lease_lost"
    rpc.call("pm_cancel", {"id": c["id"]})
    assert err("pm_complete", {"id": c["id"], "worker": "w1", "token": c["attempt_token"], "output_name": name,
                               "output_sha256": "0" * 64, "output_bytes": 1}).code == "lease_lost"
    assert err("pm_heartbeat", {"id": c["id"], "worker": "w1", "token": c["attempt_token"]}).code == "lease_lost"


def test_retry_cap_and_lease_expiry(env):
    b = env
    pid = sup.seed(b)
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    assert rpc.call("pm_fail", {"id": c["id"], "worker": "w", "token": c["attempt_token"], "error": "x",
                                "retryable": True})["status"] == "queued"
    c = rpc.call("pm_claim", {"worker": "w"})
    assert c["attempts"] == 2
    assert rpc.call("pm_fail", {"id": c["id"], "worker": "w", "token": c["attempt_token"], "error": "x",
                                "retryable": True})["status"] == "failed"
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    # 임대 만료: 횟수가 남았으면 다시 줄에, 없으면 실패.
    pid2 = sup.seed(b, script="다른 대본 입니다 가나다라마바")
    rpc.call("pm_request", {"paper_id": pid2})
    c = rpc.call("pm_claim", {"worker": "dead"})
    b.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute' where id = $1", [c["id"]])
    again = rpc.call("pm_claim", {"worker": "w2"})
    assert again["id"] == c["id"] and again["attempts"] == 2
    b.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute' where id = $1", [c["id"]])
    assert rpc.call("pm_claim", {"worker": "w3"}) is None
    assert b.sql("select status from paper_motion_jobs where id = $1", [c["id"]])[0]["status"] == "failed"
    assert j["id"]


def test_done_result_expiry_and_purge(env, tmp_path):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    name = f"{c['id']}.{c['attempts']}.mp4"
    out = pathlib.Path(os.environ["PAPER_MOTION_RESULT_DIR"])
    worker._result_dir()                       # 전용 폴더 표식(실제 워커의 첫 사용과 같다)
    (out / name).write_bytes(b"x")
    done = rpc.call("pm_complete", {"id": c["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                                    "output_sha256": "1" * 64,
                                    "output_bytes": 1, "tts": [], "qa": {}})
    assert done["status"] == "done" and done["expires_at"]
    assert err("pm_complete", {"id": c["id"], "worker": "w", "token": c["attempt_token"], "output_name": "../x.mp4",
                               "output_sha256": "0" * 64, "output_bytes": 1}).code in ("lease_lost", "bad_output")
    b.sql("update paper_motion_jobs set expires_at = now() - interval '1 day' where id = $1", [c["id"]])
    st = rpc.call("pm_status", {"paper_id": pid})
    assert st["job"]["status"] == "expired"
    assert worker.purge() == 1 and not (out / name).exists()
    assert b.sql("select output_name from paper_motion_jobs")[0]["output_name"] is None


def test_only_service_role_can_run_the_functions(env):
    row = env.sql("select has_function_privilege('anon','pm_request(jsonb)','execute') a, "
                  "has_function_privilege('authenticated','pm_claim(jsonb)','execute') u, "
                  "has_function_privilege('service_role','pm_request(jsonb)','execute') s")[0]
    assert row == {"a": False, "u": False, "s": True}
    assert env.sql("select has_table_privilege('anon','paper_motion_jobs','select') a")[0]["a"] is False


def test_tts_failure_and_silence_fail_the_job_without_output(env, tmp_path):
    b = env
    pid = sup.seed(b)
    rpc.call("pm_request", {"paper_id": pid})

    def broken(text, out):
        raise RuntimeError("edge down")
    res = worker.poll_once("t1", tts=broken)                              # 시도 1: 재시도 대기, 시도 2: 실패
    assert [r["status"] for r in res] == ["queued", "failed"]
    assert all("TTS 실패" in r["error"] for r in res)
    assert not list(pathlib.Path(os.environ["PAPER_MOTION_RESULT_DIR"]).glob("*.mp4"))

    pid2 = sup.seed(b, script="무음 시험 대본 입니다 가나다라")
    rpc.call("pm_request", {"paper_id": pid2})

    def silent(text, out):
        import subprocess
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "1",
                        out], check=True)
        return 1.0
    res = worker.poll_once("t2", tts=silent)
    assert [r["status"] for r in res] == ["queued", "failed"] and "무음" in res[-1]["error"]


def test_server_pin_mismatch_is_not_retried(env):
    """서버가 준 핀이 이 체크아웃의 파일과 다르면 재시도 없이 실패한다(서버 쪽 승인 키와 별개로 워커가 독립 대조)."""
    fx = worker.load_fixture()
    data = fx.read_json(fx.REFERENCE)
    pins = {"snapshot_sha": fx.PINS["reference"], "template_sha": "0" * 64, "gsap_sha": worker.GSAP_SHA,
            "fonts": fx.PINS["fonts"], "hf_version": "hyperframes@0.9.72", "source_id": data["source_snapshot_id"]}
    job = {"id": "00000000-0000-0000-0000-000000000001", "attempts": 1, "attempt_token": "t", "doi": data["doi"], "pins": pins}
    with pytest.raises(worker.JobFailure) as e:
        worker.process(job, worker="w", tts=lambda t, o: 1.0)
    assert "서버 핀" in str(e.value) and not e.value.retryable


def test_worker_is_off_by_default_and_refuses_remote(monkeypatch, capsys):
    monkeypatch.delenv("PAPER_MOTION_WORKER_ENABLED", raising=False)
    assert worker.main([]) == 0 and "비활성" in capsys.readouterr().out
    monkeypatch.setenv("PAPER_MOTION_RPC_URL", "https://example.supabase.co/rest/v1/rpc")
    monkeypatch.delenv("PAPER_MOTION_ALLOW_REMOTE", raising=False)
    with pytest.raises(rpc.PmError) as e:
        rpc.call("pm_status", {})
    assert e.value.code == "remote_blocked"


def test_new_format_does_not_reach_existing_consumers():
    """새 형식은 기존 렌더 큐·지시서·공개 Storage·YouTube·버전 목록 어디에도 없다(물리 분리)."""
    legacy = ["web/lib/versions.ts", "web/lib/types.ts", "web/app/api/directive-generate/route.ts",
              "web/app/api/directive-approve/route.ts", "web/app/api/render-result/route.ts",
              "web/app/api/youtube-upload/route.ts", "engine/render.py", "engine/directive.py", "engine/publish.py",
              "engine/db.py", "engine/config.py", "supabase/functions/generate-directive/index.ts",
              ".github/workflows/render.yml", ".github/workflows/publish.yml", ".github/workflows/queues.yml"]
    for rel in legacy:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "paper_motion" not in text and "paper-motion" not in text, rel
    for route in (ROOT / "web" / "app" / "api").glob("paper-motion-*/route.ts"):
        text = route.read_text(encoding="utf-8")
        for banned in ("render_jobs", '"directives"', "directive_requests", "upload_requests", "youtube",
                       "triggerRender", "image_batch"):
            assert banned not in text, (route.parent.name, banned)
        if route.parent.name == "paper-motion-result":
            assert 'bucket !== "paper-motion-results"' in text
            assert '.storage.from(bucket).download(job.output_name)' in text
        else:
            assert ".storage" not in text
    for rel in ("engine/paper_motion/worker.py", "engine/paper_motion/rpc.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        # 예외 하나: 논문 단독 내레이션 제미나이 음성(2026-12-02 운영자 결정, 기본은 Edge 스위치). 그림·영상 공급자는 계속 금지.
        text = text.replace("from ..providers import gemini_tts", "")
        for banned in ("render_jobs", "directive_requests", "upload_requests", "youtube", "call_json",
                       "image_batch", "providers"):
            assert banned not in text, (rel, banned)
        if rel.endswith("worker.py"):
            assert '_STORAGE_BUCKET = "paper-motion-results"' in text
        else:
            assert "/storage/" not in text


def test_private_approval_tables_and_pinned_pilot_script(env):
    pid = sup.seed(env)
    narration = "검수된 낭독 문장을 사용합니다."
    env.sql("insert into pm_pilot_scripts values ($1, $2)", [pid, narration])
    env.sql("update pm_registry set voice_sha = pm_hash($1)", [narration])
    env.sql("delete from published where paper_id = $1", [pid])
    env.sql("delete from drafts where paper_id = $1", [pid])
    assert rpc.call("pm_status", {"paper_id": pid})["pilot_script"] == narration
    assert rpc.call("pm_approve", {"paper_id": pid})["eligible"] is True
    env.sql("update pm_pilot_scripts set script = '다른 문장입니다' where paper_id = $1", [pid])
    assert rpc.call("pm_status", {"paper_id": pid})["reason"] == "pilot_voice_changed"
    rows = env.sql("""
        select relname, relrowsecurity, has_table_privilege('anon', oid, 'insert') as anon_write,
               has_table_privilege('authenticated', oid, 'select') as auth_read
          from pg_class
         where relname in ('pm_settings','pm_registry','paper_motion_jobs','pm_approvals','pm_pilot_scripts')
    """)
    assert len(rows) == 5
    assert all(r["relrowsecurity"] and not r["anon_write"] and not r["auth_read"] for r in rows)
