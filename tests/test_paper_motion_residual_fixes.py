"""Codex 재검사(task_77118ca4df0a) 잔여 3건 — 독립 재현 가능한 RED/GREEN 시험(격리 시험 DB, 운영 무관).

1 승인 키에 검수 전체 핀을 묶는다(같은 revision 의 어떤 핀 변경도 새 승인 없이는 새 잡을 못 만들고, 옛 상태를 duplicate 로 돌려주지 않는다)
2 RPC 가 504/5xx/전송 오류처럼 서버 커밋 여부를 모르면 결과 파일을 보존하고 재조회로 수습한다(실제 RPC 처리 + 프록시로 재현)
3 정리기는 우리가 만든 이름(UUID.attempt.mp4 / UUID.attempt.token8.part)만, 전용 폴더(표식 파일) 안에서, 심볼릭 링크는 건드리지 않는다
"""
import json
import os
import pathlib
import shutil
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
if shutil.which("node") is None or not (ROOT / "web" / "node_modules" / "@electric-sql" / "pglite").exists():
    pytest.skip("node·web 의존성(@electric-sql/pglite)이 없어 논문 모션 잔여 수정 시험을 건너뜁니다", allow_module_level=True)

import paper_motion_support as sup  # noqa: E402
from engine.paper_motion import rpc, worker  # noqa: E402

ARGS = {"output_sha256": "0" * 64, "output_bytes": 1}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    b = sup.Bridge()
    monkeypatch.setenv("PAPER_MOTION_RPC_URL", b.rpc_url)
    monkeypatch.setenv("PAPER_MOTION_RESULT_DIR", str(tmp_path / "results"))
    monkeypatch.setenv("PAPER_MOTION_ORPHAN_GRACE_SEC", "0")
    fake = tmp_path / "gsap.js"
    fake.write_text("x")
    monkeypatch.setenv("PAPER_MOTION_GSAP", str(fake))
    yield b
    b.close()


def err(fn, payload):
    with pytest.raises(rpc.PmError) as e:
        rpc.call(fn, payload)
    return e.value


def results_dir():
    p = pathlib.Path(os.environ["PAPER_MOTION_RESULT_DIR"])
    p.mkdir(exist_ok=True)
    return p


# ── 1. 승인 키 = 검수 전체 핀 ───────────────────────────────────────────────────
def _done_job(b, pid):
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    name = f"{j['id']}.{c['attempts']}.mp4"
    (results_dir() / name).write_bytes(b"x")
    rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                             **ARGS, "tts": [], "qa": {}})
    return j, name


def test_same_revision_pin_change_never_returns_the_old_job_as_duplicate_and_needs_reapproval(env):
    b = env
    pid = sup.seed(b)
    old, _ = _done_job(b, pid)
    b.sql("update pm_registry set voice_sha = $1", ["f" * 64])                       # revision 은 그대로
    e = err("pm_request", {"paper_id": pid})                                         # 옛 done 을 duplicate 로 돌려주면 안 된다
    assert (e.code, e.message) == ("not_eligible", "approval_stale")
    assert rpc.call("pm_status", {"paper_id": pid})["job"]["status"] == "revoked"
    e = err("pm_request", {"paper_id": pid})                                         # 철회된 뒤에도 재승인 없이 새 핀을 queued 할 수 없다
    assert (e.code, e.message) == ("not_eligible", "approval_stale")
    rpc.call("pm_approve", {"paper_id": pid})                                        # 새 승인
    new = rpc.call("pm_request", {"paper_id": pid})
    assert new["duplicate"] is False and new["id"] != old["id"] and new["status"] == "queued"
    assert new["pins"]["voice_sha"] == "f" * 64


@pytest.mark.parametrize("column,value", [("snapshot_sha", "a" * 64), ("template_sha", "b" * 64), ("gsap_sha", "c" * 64),
                                          ("source_id", "sha256:changed"), ("hf_version", "hyperframes@9.9.9")])
def test_every_pin_column_is_part_of_the_approval_key(env, column, value):
    b = env
    pid = sup.seed(b)
    b.sql(f"update pm_registry set {column} = $1", [value])
    assert err("pm_request", {"paper_id": pid}).message == "approval_stale"
    assert rpc.call("pm_status", {"paper_id": pid})["reason"] == "approval_stale"


def test_fonts_pin_is_part_of_the_approval_key(env):
    b = env
    pid = sup.seed(b)
    b.sql("update pm_registry set fonts = '{\"x\": \"y\"}'::jsonb")
    assert err("pm_request", {"paper_id": pid}).message == "approval_stale"


def test_approve_request_claim_complete_get_ordering(env):
    b = env
    pid = sup.seed(b)
    b.sql("update pm_registry set voice_sha = $1", ["1" * 64])
    assert err("pm_request", {"paper_id": pid}).message == "approval_stale"
    rpc.call("pm_approve", {"paper_id": pid})
    jb = rpc.call("pm_request", {"paper_id": pid})
    b.sql("update pm_registry set voice_sha = $1", ["2" * 64])                       # 요청 뒤 claim 전에 핀 변경
    assert rpc.call("pm_claim", {"worker": "w"}) is None
    assert b.sql("select status, error from paper_motion_jobs where id = $1", [jb["id"]])[0] == {
        "status": "revoked", "error": "pins_changed"}
    rpc.call("pm_approve", {"paper_id": pid})
    jc = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    b.sql("update pm_registry set voice_sha = $1", ["3" * 64])                       # 처리 중에 핀 변경
    name = f"{jc['id']}.{c['attempts']}.mp4"
    out = rpc.call("pm_complete", {"id": jc["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                                   **ARGS, "tts": [], "qa": {}})
    assert out == {"revoked": True, "reason": "pins_changed"}
    assert rpc.call("pm_get", {"id": jc["id"]})["status"] == "revoked"
    assert b.sql("select output_name from paper_motion_jobs where id = $1", [jc["id"]])[0]["output_name"] is None


# ── 2. RPC 504/5xx/전송 오류 = 서버 커밋 여부 불명 ──────────────────────────────
class Proxy:
    """브리지 앞에 서서 함수별로 '커밋하고 504'/'커밋 없이 504'/'정상'을 흉내 낸다(실제 RPC 처리는 브리지가 한다)."""

    def __init__(self, upstream):
        self.upstream, self.modes, self.calls, self.held = upstream, {}, [], []
        proxy = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                fn = self.path.rsplit("/", 1)[-1]
                body = self.rfile.read(int(self.headers.get("content-length", 0)))
                mode = proxy.modes.get(fn, "pass")
                proxy.calls.append((fn, mode))
                if mode == "hold_504":                    # 클라이언트엔 504, 요청은 붙잡아 둔다(나중에 release)
                    proxy.held.append((fn, body))
                    self.send_response(504)
                    self.end_headers()
                    self.wfile.write(json.dumps({"message": "upstream timeout"}).encode())
                    return
                if mode in ("pass", "commit_504"):
                    rq = urllib.request.Request(proxy.upstream + "/" + fn, data=body, method="POST",
                                                headers={"content-type": "application/json"})
                    try:
                        with urllib.request.urlopen(rq) as r:
                            status, payload = r.status, r.read()
                    except urllib.error.HTTPError as e:
                        status, payload = e.code, e.read()
                    if mode == "pass":
                        self.send_response(status)
                        self.end_headers()
                        self.wfile.write(payload)
                        return
                self.send_response(504 if mode != "503" else 503)
                self.end_headers()
                self.wfile.write(json.dumps({"message": "upstream timeout"}).encode())

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/rest/v1/rpc"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def release(self, fn):
        """붙잡아 둔 요청을 이제 서버로 전달한다. [(HTTP 상태, 본문 dict)] 를 돌려준다."""
        out = []
        for name, body in [h for h in self.held if h[0] == fn]:
            rq = urllib.request.Request(self.upstream + "/" + name, data=body, method="POST",
                                        headers={"content-type": "application/json"})
            try:
                with urllib.request.urlopen(rq) as r:
                    out.append((r.status, json.loads(r.read() or "null")))
            except urllib.error.HTTPError as e:
                out.append((e.code, json.loads(e.read() or "{}")))
        self.held = [h for h in self.held if h[0] != fn]
        return out

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()                 # 소켓까지 닫아야 연결이 즉시 거부된다(안 닫으면 타임아웃까지 걸린다)


@pytest.fixture()
def proxy(env, monkeypatch):
    p = Proxy(env.rpc_url)
    monkeypatch.setenv("PAPER_MOTION_RPC_URL", p.url)
    yield p
    p.close()


def _processing(env):
    pid = sup.seed(env)
    j = rpc.call("pm_request", {"paper_id": pid})
    c = rpc.call("pm_claim", {"worker": "w"})
    name = f"{j['id']}.{c['attempts']}.mp4"
    f = results_dir() / name
    f.write_bytes(b"video")
    return j, c, name, f


@pytest.mark.parametrize("mode", ["commit_504", "503"])
def test_uncertain_rpc_status_is_not_a_definite_rejection(proxy, mode):
    proxy.modes["pm_complete"] = mode
    with pytest.raises(rpc.RpcUncertain):
        rpc.call("pm_complete", {"id": "x"})
    assert not issubclass(rpc.RpcUncertain, rpc.PmError)


def test_commit_then_504_resolves_to_done_and_keeps_the_file(env, proxy):
    j, c, name, f = _processing(env)
    proxy.modes["pm_complete"] = "commit_504"
    res = worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert res["output"].endswith(name) and f.exists()                               # 커밋됐다 — 재조회로 확인하고 파일을 지키지 않았다면 done 이 깨진다
    assert env.sql("select status, output_name from paper_motion_jobs")[0] == {"status": "done", "output_name": name}
    assert ("pm_attempt_state", "pass") in proxy.calls


def test_504_without_commit_while_the_attempt_is_still_live_keeps_the_file_until_it_provably_dies(env, proxy):
    """커밋 없는 504 라도 임대가 유효하면 같은 시도가 뒤늦게 완료할 수 있다 — 파일은 보존. 임대가 만료돼 DB 가 완료 불가를 보장하면 그때 정리된다."""
    worker._result_dir()                                                              # 전용 폴더 표식(정리기는 표식 있는 폴더만 다룬다)
    j, c, name, f = _processing(env)
    other = results_dir() / f"{j['id']}.9.mp4"                                       # 다른 시도(소유 아님)의 파일
    other.write_bytes(b"other")
    proxy.modes["pm_complete"] = "drop_504"
    with pytest.raises(rpc.RpcUncertain):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert f.exists() and other.exists()
    assert env.sql("select status from paper_motion_jobs")[0]["status"] == "processing"
    proxy.modes.clear()
    env.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute'")
    os.utime(f, (time.time() - 5, time.time() - 5))                                  # 방금 만든 파일의 mtime 이 시계 오차로 미래일 수 있다
    worker.sweep_orphans()
    assert not f.exists()                                                            # 이제 DB 가 완료 불가를 보장 — 지워도 된다


def test_504_and_lookup_failure_keeps_the_file(env, proxy):
    j, c, name, f = _processing(env)
    proxy.modes["pm_complete"] = "commit_504"
    proxy.modes["pm_attempt_state"] = "503"                                           # 재조회도 실패
    with pytest.raises(rpc.RpcUncertain):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert f.exists()
    assert env.sql("select status from paper_motion_jobs")[0]["status"] == "done"     # 서버는 커밋했다 — 지웠다면 done 이 파일을 잃는다


def test_transport_error_keeps_the_file(env, proxy):
    j, c, name, f = _processing(env)
    proxy.close()                                                                     # 연결 자체가 안 된다
    with pytest.raises(rpc.RpcUncertain):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert f.exists()


def test_definite_rejection_removes_only_the_own_attempt_file(env):
    j, c, name, f = _processing(env)
    other = results_dir() / f"{j['id']}.9.mp4"
    other.write_bytes(b"other")
    env.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute'")   # 만료 → 확정 거절(lease_lost)
    with pytest.raises(rpc.PmError) as e:
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert e.value.code == "lease_lost" and not f.exists() and other.exists()


# ── 3. 정리기는 자기 이름·자기 폴더만 ─────────────────────────────────────────────
OLD = 7200


def _file(d, name, age=OLD):
    p = d / name
    p.write_bytes(b"x")
    t = time.time() - age
    os.utime(p, (t, t))
    return p


def test_sweeper_deletes_only_strict_own_names_in_a_marked_dedicated_dir(env):
    d = results_dir()
    worker._result_dir()                                                              # 전용 폴더 표식 생성
    assert (d / worker.MARKER).exists()
    mine_mp4 = _file(d, "11111111-1111-4111-8111-111111111111.2.mp4")
    mine_part = _file(d, "11111111-1111-4111-8111-111111111111.2.abcdef12.part")
    foreign = [_file(d, n) for n in (
        "reel.mp4", "export.part", "11111111-1111-4111-8111-111111111111.mp4",          # 시도 번호 없는 옛 이름
        "11111111-1111-4111-8111-111111111111.2.mp4.bak", "11111111-1111-4111-8111-11111111111G.2.mp4",
        "AAAAAAAA-1111-4111-8111-111111111111.2.mp4", "11111111-1111-4111-8111-111111111111.0.mp4",
        "11111111-1111-4111-8111-111111111111.2.zzzz.part", "notes.txt")]
    (d / "subdir.mp4").mkdir()                                                        # 디렉터리
    worker.sweep_orphans()
    assert not mine_mp4.exists() and not mine_part.exists()
    assert all(f.exists() for f in foreign) and (d / "subdir.mp4").exists()


def test_sweeper_skips_symlinks(env, tmp_path):
    d = results_dir()
    worker._result_dir()
    target = tmp_path / "precious.mp4"
    target.write_bytes(b"precious")
    t = time.time() - OLD
    os.utime(target, (t, t))
    link = d / "11111111-1111-4111-8111-111111111111.3.mp4"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("이 환경에서는 심볼릭 링크를 만들 수 없다")
    worker.sweep_orphans()
    assert link.is_symlink() and target.exists()


def test_sweeper_refuses_a_dir_that_is_not_dedicated(env):
    d = results_dir()                                                                 # 표식 없는 폴더에 남의 파일이 이미 있다
    foreign = _file(d, "11111111-1111-4111-8111-111111111111.2.mp4")
    assert worker.sweep_orphans() == 0 and foreign.exists()
    assert not (d / worker.MARKER).exists()
    with pytest.raises(worker.JobFailure):
        worker.place_output(foreign, "22222222-2222-4222-8222-222222222222.1.mp4", "abcdef12-0000")


def test_sweeper_asks_the_db_verdict_right_before_deleting(env, monkeypatch):
    d = results_dir()
    worker._result_dir()
    f = _file(d, "11111111-1111-4111-8111-111111111111.2.mp4")
    real = rpc.call
    asked = []

    def committed_meanwhile(fn, payload=None, timeout=60):
        if fn == "pm_file_verdict":
            asked.append(payload["name"])
            return {"verdict": "committed"}                                          # 그 사이 다른 요청이 이 파일을 완료로 참조했다
        return real(fn, payload, timeout)
    monkeypatch.setattr(rpc, "call", committed_meanwhile)
    worker.sweep_orphans()
    assert f.exists() and asked == [f.name]


def test_normal_job_output_and_other_features_files_survive(env):
    d = results_dir()
    worker._result_dir()
    pid = sup.seed(env)
    j, name = _done_job(env, pid)
    other_feature = _file(d, "reel-promo.mp4")
    worker.purge()
    assert (d / name).exists() and other_feature.exists()


def test_sweeper_skips_anything_reported_as_a_symlink_even_without_os_symlink_support(env, monkeypatch):
    """심볼릭 링크 생성 권한이 없는 환경(Windows 일반 계정)에서도 '링크는 건드리지 않는다' 논리를 증명한다."""
    d = results_dir()
    worker._result_dir()
    f = _file(d, "11111111-1111-4111-8111-111111111111.3.mp4")
    real = pathlib.Path.is_symlink
    monkeypatch.setattr(pathlib.Path, "is_symlink", lambda self: True if self.name == f.name else real(self))
    assert worker.sweep_orphans() == 0 and f.exists()
    monkeypatch.setattr(pathlib.Path, "is_symlink", real)
    assert worker.sweep_orphans() == 1 and not f.exists()


# ── 이번 잔여 3건: "같은 attempt 가 아직 완료할 수 있는 동안 파일을 지우지 않는다" ─────────────────────
def test_504_then_processing_lookup_preserves_the_file_and_a_delayed_complete_still_lands(env, proxy):
    """응답이 504 로 사라졌고 조회하면 아직 processing(임대 유효) — 미커밋으로 단정하면 안 된다. 뒤늦게 pm_complete 가 도착하면 done."""
    j, c, name, f = _processing(env)
    proxy.modes["pm_complete"] = "hold_504"
    with pytest.raises(rpc.RpcUncertain):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert f.exists()                                                                # 같은 attempt 가 아직 완료할 수 있다
    proxy.modes.pop("pm_complete")
    [(status, body)] = proxy.release("pm_complete")                                  # 지연된 완료가 이제 도착
    assert status == 200 and body["status"] == "done"
    assert f.exists() and env.sql("select status, output_name from paper_motion_jobs")[0] == {
        "status": "done", "output_name": name}


def test_504_then_attempt_dies_deletes_only_after_the_db_proves_it_cannot_complete(env, proxy):
    j, c, name, f = _processing(env)
    proxy.modes["pm_complete"] = "hold_504"
    env.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute'")   # 임대 만료 = 이 시도는 영영 완료 불가
    with pytest.raises(worker.JobFailure) as e:
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert e.value.retryable and not f.exists()
    [(status, body)] = proxy.release("pm_complete")                                  # 지연된 완료는 거절된다 — done+파일 없음이 되지 않는다
    assert status == 400 and "lease_lost" in body["message"]
    assert env.sql("select status from paper_motion_jobs")[0]["status"] != "done"


def test_504_then_cancel_before_the_delayed_complete(env, proxy):
    j, c, name, f = _processing(env)
    proxy.modes["pm_complete"] = "hold_504"
    rpc.call("pm_cancel", {"id": j["id"]})
    with pytest.raises(worker.JobFailure):
        worker.finish_upload(j["id"], "w", c["attempt_token"], f, name, [], {})
    assert not f.exists()
    [(status, body)] = proxy.release("pm_complete")
    assert status == 400 and env.sql("select status from paper_motion_jobs")[0]["status"] == "canceled"


def test_sweeper_protects_a_valid_processing_attempt_even_with_grace_zero(env):
    d = results_dir()
    worker._result_dir()
    j, c, name, f = _processing(env)
    part = _file(d, f"{j['id']}.{c['attempts']}.{c['attempt_token'][:8]}.part")
    os.utime(f, (time.time() - OLD, time.time() - OLD))
    assert worker.sweep_orphans() == 0 and f.exists() and part.exists()              # 임대가 유효한 시도의 final/part 는 보호
    done = rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                                    **ARGS, "tts": [], "qa": {}})
    assert done["status"] == "done" and f.exists()                                   # 보호한 덕에 done 이 파일을 잃지 않았다


def test_sweeper_deletes_a_dead_attempt_and_the_late_complete_is_rejected(env):
    d = results_dir()
    worker._result_dir()
    j, c, name, f = _processing(env)
    part = _file(d, f"{j['id']}.{c['attempts']}.{c['attempt_token'][:8]}.part")
    env.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute'")
    assert worker.sweep_orphans() == 2 and not f.exists() and not part.exists()      # 임대 만료 = DB 가 완료 불가를 보장
    assert err("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                               **ARGS, "tts": [], "qa": {}}).code == "lease_lost"


def test_file_verdict_is_taken_under_the_job_lock_and_ambiguity_means_keep(env):
    j, c, name, f = _processing(env)
    v = lambda n: rpc.call("pm_file_verdict", {"name": n})["verdict"]
    assert v(name) == "live"
    assert v("33333333-3333-4333-8333-333333333333.1.mp4") == "dead"                  # 어느 잡도 모른다
    assert v("not-our-name.mp4") == "keep"                                            # 애매하면 보존
    rpc.call("pm_complete", {"id": j["id"], "worker": "w", "token": c["attempt_token"], "output_name": name,
                             **ARGS, "tts": [], "qa": {}})
    assert v(name) == "committed"
    assert v(f"{j['id']}.9.mp4") == "dead"                                            # 다른(없는) 시도


def test_expired_done_is_not_reused_as_a_duplicate_and_a_fresh_order_is_made(env):
    b = env
    pid = sup.seed(b)
    old, name = _done_job(b, pid)
    b.sql("update paper_motion_jobs set expires_at = now() - interval '1 day' where id = $1", [old["id"]])
    new = rpc.call("pm_request", {"paper_id": pid})                                  # 같은 승인 상태에서의 새 발주
    assert new["duplicate"] is False and new["id"] != old["id"] and new["status"] == "queued"
    assert b.sql("select status from paper_motion_jobs where id = $1", [old["id"]])[0]["status"] == "expired"
    assert rpc.call("pm_get", {"id": old["id"]})["status"] == "expired"
    again = rpc.call("pm_request", {"paper_id": pid})
    assert again["duplicate"] is True and again["id"] == new["id"]
    assert name not in rpc.call("pm_live_outputs", {})                               # 만료된 결과는 더 이상 유효 참조가 아니다


# ── 실제 worker.poll_once 엔트리: 완료 결과 불명(RpcUncertain)은 일반 처리 실패가 아니다 ───────────────────
REAL_MP4 = ROOT / "outputs" / "paper-motion-fixture" / "fresh-20261130" / "final-depth.mp4"
REAL_GSAP = ROOT / "outputs" / "paper-motion-fixture" / "vendor" / "gsap.min.js"


def _tone(text, out_mp3):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", out_mp3], check=True)
    return 2.0


def _stand_in_mp4(tmp_path):
    """렌더 대역 영상: 로컬에 합격 렌더가 있으면 그것을, 없으면(CI) ffmpeg 로 36초 1080x1920 30fps 오디오 포함 영상을 만든다."""
    if REAL_MP4.exists():
        return REAL_MP4
    import subprocess
    out = tmp_path / "stand_in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30:d=36",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=36", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)], check=True)
    return out


def _render_stand_in(monkeypatch, mp4):
    """렌더만 대신한다(검증·완료 경로는 실제 코드). 로컬 GSAP 이 없으면(CI) 프로젝트 빌드도 빈 프로젝트로 대신한다."""
    import shutil as sh
    real_load = worker.load_fixture

    def load_with_optional_stub():
        fx = real_load()
        if not REAL_GSAP.exists():
            def build(plan, out, gsap, voice_dir):
                out.mkdir(parents=True)
                (out / "index.html").write_text("stand-in project")
            fx.build = build
        return fx
    monkeypatch.setattr(worker, "load_fixture", load_with_optional_stub)

    real_run = worker.hf_render._run

    def fake_run(cmd, cwd=None):
        if "render" not in cmd:                                  # ffprobe 등 나머지는 실제 명령
            return real_run(cmd, cwd=cwd)
        sh.copyfile(mp4, cmd[cmd.index("-o") + 1])
        return ""
    monkeypatch.setattr(worker.hf_render, "_run", fake_run)
    monkeypatch.setattr(worker, "layout_qa", lambda project: {"layout": "ok", "stand_in": True})


def test_poll_once_keeps_a_live_attempt_alive_after_an_uncertain_complete(env, proxy, monkeypatch, tmp_path):
    """실제 poll_once + 루프백 HTTP hold_504 + PGlite. 한도 1회짜리 잡이 504 한 번으로 failed 가 되면 안 된다.
    로컬 자산(합격 MP4·GSAP)이 없어도 skip 하지 않는다: 영상은 ffmpeg 로 만들고 프로젝트 빌드는 대역으로 둔다(CI web 잡에서 그대로 실행)."""
    if REAL_GSAP.exists():
        monkeypatch.setenv("PAPER_MOTION_GSAP", str(REAL_GSAP))
    monkeypatch.setenv("PAPER_MOTION_RESOLVE_SLEEP", "0")
    _render_stand_in(monkeypatch, _stand_in_mp4(tmp_path))
    d = results_dir()
    worker._result_dir()

    def one_job(script):
        pid = sup.seed(env, script=script)
        j = rpc.call("pm_request", {"paper_id": pid})
        env.sql("update paper_motion_jobs set max_attempts = 1 where id = $1", [j["id"]])   # 재시도 기회가 없다
        return j

    # A. live 504 → processing 유지·파일 남음·pm_fail 없음 → 같은 pm_complete 가 늦게 도착 → done + 파일
    a = one_job("A 승인 대본 입니다 가나다라마바사")
    proxy.modes["pm_complete"] = "hold_504"
    res = worker.poll_once("w1", tts=_tone)
    assert [r["status"] for r in res] == ["completion_uncertain"], res
    row = env.sql("select status, attempts, error, output_name from paper_motion_jobs where id = $1", [a["id"]])[0]
    assert (row["status"], row["error"], row["output_name"]) == ("processing", None, None)
    assert not any(c[0] == "pm_fail" for c in proxy.calls)                                   # pm_fail 을 부르지 않았다
    name = f"{a['id']}.{row['attempts']}.mp4"
    assert (d / name).exists()
    proxy.modes.pop("pm_complete")
    [(status, body)] = proxy.release("pm_complete")
    assert status == 200 and body["status"] == "done"
    assert (d / name).exists() and env.sql("select status from paper_motion_jobs where id = $1", [a["id"]])[0]["status"] == "done"

    # B. 지연 완료 없이 임대가 만료되면: 시도 한도 소진 → failed(lease_expired), 파일은 DB 검문(dead) 뒤 정리, 늦은 완료는 거절
    b = one_job("B 승인 대본 입니다 가나다라마바사")
    proxy.modes["pm_complete"] = "hold_504"
    res = worker.poll_once("w1", tts=_tone)
    assert [r["status"] for r in res] == ["completion_uncertain"]
    rowb = env.sql("select attempts from paper_motion_jobs where id = $1", [b["id"]])[0]
    nameb = f"{b['id']}.{rowb['attempts']}.mp4"
    assert (d / nameb).exists()
    env.sql("update paper_motion_jobs set lease_until = now() - interval '1 minute' where id = $1", [b["id"]])
    os.utime(d / nameb, (time.time() - 5, time.time() - 5))
    proxy.modes.pop("pm_complete")
    worker.poll_once("w2", tts=_tone)                                                        # claim 이 임대 만료를 정리, 정리기가 dead 파일을 지움
    final = env.sql("select status, error from paper_motion_jobs where id = $1", [b["id"]])[0]
    assert final["status"] == "failed" and final["error"] == "lease_expired" and not (d / nameb).exists()
    [(status, body)] = proxy.release("pm_complete")
    assert status == 400 and "lease_lost" in body["message"]
    assert env.sql("select status from paper_motion_jobs where id = $1", [b["id"]])[0]["status"] == "failed"

    # C. 서버가 이미 커밋한 뒤 504 → 재조회로 committed 확인 → 정상 done(파일 보존)
    c = one_job("C 승인 대본 입니다 가나다라마바사")
    proxy.modes["pm_complete"] = "commit_504"
    res = worker.poll_once("w3", tts=_tone)
    assert [r["status"] for r in res] == ["done"], res
    rowc = env.sql("select status, attempts from paper_motion_jobs where id = $1", [c["id"]])[0]
    assert rowc["status"] == "done" and (d / f"{c['id']}.{rowc['attempts']}.mp4").exists()


def test_other_failures_in_poll_once_keep_the_old_handling(env, monkeypatch):
    """작업 자체의 실패(TTS)와 completion 이 아닌 RPC 실패는 예전처럼 pm_fail(재시도) 로 간다."""
    pid = sup.seed(env)
    rpc.call("pm_request", {"paper_id": pid})

    def broken(text, out):
        raise RuntimeError("edge down")
    res = worker.poll_once("w", tts=broken)
    assert [r["status"] for r in res] == ["queued", "failed"]
    assert worker.CompletionUncertain.__mro__[1] is rpc.RpcUncertain                       # 완료 불명만 따로 분리된 하위 형식이다
