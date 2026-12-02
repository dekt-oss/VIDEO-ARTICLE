"""Run the local SQL candidate on a fresh PostgreSQL cluster bound to loopback.

Usage: python supabase/local/test_report_motion_review.py --pg-bin <directory>
       [--node <node executable>]
Requires PostgreSQL 17 and Node. Uses synthetic data and stops the temporary server.
"""

import argparse
import hashlib
import json
import os
import socket
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SQL = Path(__file__).with_name("report_motion_review.sql")
SCHEMA = "motion_review_local"
ACTOR = "synthetic:reviewer"
SECOND_ACTOR = "synthetic:second"
QUOTE = "합성 차량의 칩은 기본 탑재"
ANCHORS = {"p8": {"page": 8, "locator": "synthetic paragraph", "quote": QUOTE}}
VISUAL = [{"fact_id": "chip", "pattern": "state_compare", "anchor_id": "p8", "quote": QUOTE}]
FACTS = {"fact": "chip"}
REASONING = {"units": [{"id": "r1"}, {"id": "r2"}]}
DIRECTIVE = "a" * 64
DIRECTIVE_ID = "20000000-0000-4000-8000-000000000001"
OTHER_DIRECTIVE_ID = "20000000-0000-4000-8000-000000000002"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(*parts):
    if any(part is None for part in parts):
        raise ValueError("motion_review:digest_missing")
    framed = (str(len(raw)).encode("ascii") + b":" + raw for raw in (p.encode("utf-8") for p in parts))
    return sha(b"".join(framed))


def sql_value(value):
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return "'" + value.replace("'", "''") + "'"


def call(name, *args):
    return f"select {SCHEMA}.{name}({', '.join(map(sql_value, args))})"


class Database:
    def __init__(self, bin_dir, port):
        self.bin_dir = Path(bin_dir)
        self.port = str(port)
        self.env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PG")}
        self.env.update(PGCLIENTENCODING="UTF8")

    def tool(self, executable):
        return str(self.bin_dir / (executable + (".exe" if os.name == "nt" else "")))

    def command(self, executable, *args, app="motion-local", **kwargs):
        # On Windows the postmaster can inherit pg_ctl's pipe handles and keep them open.
        output = ({"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
                  if executable == "pg_ctl" and "start" in args else {"capture_output": True})
        return subprocess.run([self.tool(executable), *args], encoding="utf-8", errors="replace",
                              env={**self.env, "PGAPPNAME": app}, timeout=30, **output, **kwargs)

    def psql_args(self):
        return ("-XqAt", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-p", self.port,
                "-U", "postgres", "-d", "postgres", "-f", "-")

    def sql(self, text, *, role=None, app="motion-local"):
        if role:
            text = f"set role {role}; set lock_timeout='12s'; {text}"
        return self.command("psql", *self.psql_args(), input=text + ";\n", app=app)

    def ok(self, text, *, role=None):
        result = self.sql(text, role=role)
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    def service(self, name, *args):
        return self.ok(call(name, *args), role="service_role")

    def reject(self, text, reason, *, role="service_role"):
        result = self.sql(text, role=role)
        assert result.returncode and reason in result.stderr, result.stderr or result.stdout

    def until(self, query):
        end = time.monotonic() + 5
        while self.ok(query) != "t":
            assert time.monotonic() < end, query
            time.sleep(0.04)

    def race(self, first, second, *, rollback=False, expect_block=True):
        with ThreadPoolExecutor(1) as pool, subprocess.Popen(
            [self.tool("psql"), *self.psql_args()], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            env={**self.env, "PGAPPNAME": "motion-review-A"},
        ) as a:
            try:
                a.stdin.write(f"set role service_role; begin;\n{first};\n")
                a.stdin.flush()
                self.until("select exists (select 1 from pg_stat_activity where application_name='motion-review-A' "
                           "and state='idle in transaction' and query like 'select motion_review_local.%')")
                b = pool.submit(self.sql, second, role="service_role", app="motion-review-B")
                if expect_block:
                    self.until("select exists (select 1 from pg_stat_activity b join pg_stat_activity a "
                               "on a.pid = any(pg_blocking_pids(b.pid)) where b.application_name='motion-review-B' "
                               "and a.application_name='motion-review-A')")
                else:
                    assert b.result(timeout=8).returncode == 0
                a.stdin.write("rollback;\n" if rollback else "commit;\n")
                a.stdin.flush()
                stdout, stderr = a.communicate(timeout=10)
                assert a.returncode == 0, stderr
                return stdout.strip(), b.result()
            finally:
                if a.poll() is None:
                    a.kill()
                    a.communicate(timeout=10)


def bootstrap(db, data):
    result = db.command("initdb", "-D", str(data), "-A", "trust", "-U", "postgres", "--no-locale", "-E", "UTF8")
    assert result.returncode == 0, result.stderr or result.stdout
    log = data.parent / "postgres.log"
    result = db.command("pg_ctl", "-D", str(data), "-l", str(log),
                        "-o", f"-h 127.0.0.1 -p {db.port}", "-w", "start")
    assert result.returncode == 0, log.read_text(encoding="utf-8", errors="replace") if log.exists() else result


def source_args(report, suffix=""):
    data = (QUOTE + suffix).encode("utf-8")
    return report, "\\x" + data.hex(), sha(data), ANCHORS


def setup_report(db, name):
    report = f"synthetic:{name}"
    source = db.service("register_source", *source_args(report))
    scope = (report, DIRECTIVE_ID)
    db.service("set_inputs", *scope, source, FACTS, REASONING, DIRECTIVE)
    return scope, source


def decode_pin(value):
    row = json.loads(value)
    return row["id"], int(row["version"]), row["digest"]


def pin(db, scope):
    return decode_pin(db.service("preview", *scope, VISUAL))


def job_identity(job, pinned):
    return job, *pinned, digest("motion-local-render-v2", pinned[0], str(pinned[1]), pinned[2], DIRECTIVE)


def request_id(n):
    return f"10000000-0000-4000-8000-{n:012d}"


def check_digest_vectors(db, node):
    cases = [[], [""], ["", "ab", "c"], ["a", "bc"], ["1:a"], ["1", "a"], ["가" * 1000],
             ["한국어", "🚙", "a:b", "a\nb"],
             ["motion-local-render-v2", request_id(1), "9223372036854775807", "0" * 64, DIRECTIVE],
             ["a", None, "b"], [None], ["a", "b"]]
    script = """const {createHash}=require('node:crypto');const fs=require('node:fs');
const vectors=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(vectors.map(parts=>parts.includes(null)?null:createHash('sha256').update(Buffer.concat(parts.flatMap(s=>{
const b=Buffer.from(s,'utf8');return [Buffer.from(String(b.length)+':'),b]}))).digest('hex'))));
"""
    node_hashes = json.loads(subprocess.run([node, "-e", script], input=json.dumps(cases), capture_output=True,
                                            check=True, text=True, encoding="utf-8").stdout)
    for parts, expected in zip(cases, node_hashes, strict=True):
        elements = ", ".join(map(sql_value, parts))
        sql = f"select {SCHEMA}.digest_parts(variadic array[{elements}]::text[])"
        if expected is None:
            db.reject(sql, "motion_review:digest_missing", role=None)
            try:
                digest(*parts)
            except ValueError as exc:
                assert str(exc) == "motion_review:digest_missing"
            else:
                raise AssertionError("NULL digest part accepted")
        else:
            assert db.ok(sql) == digest(*parts) == expected
    db.reject(f"select {SCHEMA}.digest_parts(variadic null::text[])", "motion_review:digest_missing", role=None)
    print(f"PASS PostgreSQL / Python / Node UTF-8 digest vectors {len(cases)}")


def permission_and_source(db):
    report = "synthetic:invalid"
    db.reject(call("register_source", report, "\\x00", "0" * 64, ANCHORS), "source_invalid")
    wrong = {"p8": {**ANCHORS["p8"], "quote": "missing quote"}}
    db.reject(call("register_source", *source_args(report)[:3], wrong), "anchor_invalid")
    scope, source = setup_report(db, "permissions")
    pending = pin(db, scope)
    expression = call("approve_and_enqueue", *pending, ACTOR, request_id(1))
    for role in ("anon", "authenticated"):
        db.reject(expression, "permission denied", role=role)
    db.reject(call("approve_and_enqueue", *pending, "operator-cookie", request_id(1)), "actor_denied")
    db.reject(f"create temp table synthetic_actors(id text); insert into synthetic_actors values ('spoof'); "
              + call("approve_and_enqueue", *pending, "spoof", request_id(1)), "actor_denied")
    db.reject(f"select * from {SCHEMA}.snapshots", "permission denied")
    db.reject(f"insert into {SCHEMA}.approvals values ({sql_value(pending[0])},{sql_value(ACTOR)})",
              "permission denied")
    db.reject(f"select {SCHEMA}.assert_current({sql_value(pending[0])},1,{sql_value(pending[2])})", "permission denied")
    db.reject(f"update {SCHEMA}.source_versions set artifact_sha=artifact_sha where id={sql_value(source)}",
              "motion_review:immutable", role=None)
    db.reject(f"delete from {SCHEMA}.snapshots where id={sql_value(pending[0])}", "motion_review:immutable", role=None)
    db.reject(call("preview", *scope, [{**VISUAL[0], "anchor_id": "wrong"}]), "visual_invalid")
    db.reject(call("preview", *scope, [{**VISUAL[0], "quote": "different observed values"}]), "visual_invalid")
    db.reject(call("preview", *scope, VISUAL * 2), "visual_invalid")
    db.reject(call("set_inputs", "synthetic:other", DIRECTIVE_ID, source, FACTS, REASONING, DIRECTIVE),
              "foreign key constraint")
    print("PASS service-only RPC, unregistered/shared actor, schema shadowing, immutable source/preview, source SHA and anchors")


def revisions_and_rollback(db):
    scope, source = setup_report(db, "revisions")
    args = (*scope, source, FACTS, REASONING, DIRECTIVE)
    for key, value in ((2, db.service("register_source", *source_args(scope[0], " v2"))),
                       (3, {**FACTS, "added": True}), (4, {"units": list(reversed(REASONING["units"]))}),
                       (5, "b" * 64)):
        old = pin(db, scope)
        changed = list(args)
        changed[key] = value
        db.service("set_inputs", *changed)
        db.reject(call("approve_and_enqueue", *old, ACTOR, request_id(2)), "motion_review:stale")
        db.service("set_inputs", *args)
        db.reject(call("approve_and_enqueue", *old, ACTOR, request_id(2)), "motion_review:stale")
    db.service("set_inputs", *args)
    exact = pin(db, scope)
    job = db.service("approve_and_enqueue", *exact, ACTOR, request_id(2))
    assert db.ok(f"select actor || ':' || (approved_at is not null)::text from {SCHEMA}.approvals "
                 f"where snapshot_id={sql_value(exact[0])}") == ACTOR + ":true"
    db.reject(call("approve_and_enqueue", *exact, "synthetic:unregistered", request_id(2)), "actor_denied")
    assert db.service("approve_and_enqueue", *exact, ACTOR, request_id(3)) == job
    db.reject(call("approve_and_enqueue", exact[0], exact[1] + 1, exact[2], ACTOR, request_id(4)), "motion_review:stale")
    db.reject(call("approve_and_enqueue", *exact[:2], "0" * 64, ACTOR, request_id(4)), "motion_review:stale")
    new = pin(db, scope)
    assert new[1] > exact[1] and new[2] != exact[2]
    db.reject(call("approve_and_enqueue", *new, ACTOR, request_id(2)), "motion_review:request_conflict")
    db.ok("begin; " + call("approve_and_enqueue", *new, ACTOR, request_id(4)) + "; rollback", role="service_role")
    assert db.ok(f"select count(*) from {SCHEMA}.approvals where snapshot_id={sql_value(new[0])}") == "0"
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs where snapshot_id={sql_value(new[0])}") == "0"
    assert db.ok(f"select count(*) from {SCHEMA}.approval_requests where request_id={sql_value(request_id(4))}") == "0"
    print("PASS four input revisions, ABA, snapshot pin/version/digest, same job, conflict and transaction rollback")


def queue_and_publication(db):
    scope, source = setup_report(db, "races")
    current = pin(db, scope)
    first = call("approve_and_enqueue", *current, ACTOR, request_id(5))
    second = call("approve_and_enqueue", *current, SECOND_ACTOR, request_id(6))
    job, result = db.race(first, second)
    assert result.returncode == 0 and result.stdout.strip() == job, result.stderr
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs where snapshot_id={sql_value(current[0])}") == "1"
    assert db.ok(f"select actor from {SCHEMA}.approvals where snapshot_id={sql_value(current[0])}") == ACTOR
    assert db.ok(f"select actor from {SCHEMA}.approval_requests where job_id={sql_value(job)} "
                 "and requested_at is not null order by request_id").splitlines() == [ACTOR, SECOND_ACTOR]
    assert db.service("approve_and_enqueue", *current, SECOND_ACTOR, request_id(6)) == job
    db.reject(call("approve_and_enqueue", *current, ACTOR, request_id(6)), "request_conflict")
    assert db.ok(f"select count(*) from {SCHEMA}.approval_requests where job_id={sql_value(job)}") == "2"
    identity = job_identity(job, current)
    exact_gate = call("check_job", *identity)
    assert db.ok(exact_gate, role="service_role") == "t"
    db.reject(call("check_job", *identity[:-1], "b" * 64), "job_mismatch")
    db.reject(call("check_job", request_id(8), *identity[1:]), "job_mismatch")
    db.reject(call("check_job", *identity[:-1], None), "digest_missing")
    db.reject(call("approve_and_enqueue", *current[:2], None, ACTOR, request_id(7)), "digest_missing")

    # Separate request and dequeue adapters exercise the real SQL contract without a transport.
    def checked(stage, selected):
        result = db.sql(call("check_job", *selected), role="service_role", app=f"motion-local-{stage}")
        if result.returncode:
            assert "motion_review:stale" in result.stderr or "motion_review:job_mismatch" in result.stderr
            return False
        assert result.stdout.strip() == "t"
        return True

    def request_publication(selected):
        return 403 if checked("publish-request", selected) else 409

    def run_publication_worker(selected):
        return "external_disabled" if checked("publish-worker", selected) else "failed_stale"

    assert request_publication(identity) == 403
    assert run_publication_worker(identity) == "external_disabled"
    assert request_publication((*identity[:-1], "0" * 64)) == 409
    assert run_publication_worker((*identity[:-1], "0" * 64)) == "failed_stale"
    _, result = db.race(call("revoke", current[0], ACTOR, "synthetic withdrawal"), exact_gate)
    assert result.returncode and "motion_review:stale" in result.stderr
    assert request_publication(identity) == 409
    assert run_publication_worker(identity) == "failed_stale"
    db.reject(first, "motion_review:stale")
    waiting = pin(db, scope)
    _, result = db.race(call("set_inputs", *scope, source, {"fact": "changed"}, REASONING, DIRECTIVE),
                        call("approve_and_enqueue", *waiting, ACTOR, request_id(7)))
    assert result.returncode and "motion_review:stale" in result.stderr
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs where snapshot_id={sql_value(waiting[0])}") == "0"
    retried = pin(db, scope)
    restarted = call("approve_and_enqueue", *retried, ACTOR, request_id(9))
    rolled_back_job, result = db.race(restarted, restarted, rollback=True)
    assert result.returncode == 0 and result.stdout.strip() != rolled_back_job, result.stderr
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs where snapshot_id={sql_value(retried[0])} and lang='ko'") == "1"
    assert db.service("approve_and_enqueue", *retried, ACTOR, request_id(9)) == result.stdout.strip()
    print("PASS four actual two-connection lock races (duplicate, revoke, stale update, rollback)")
    print("PASS mocked M2 publish-request/worker boundaries: valid local disabled, mismatch/revoked blocked, no transport")


def latest_preview_and_preapproval_revoke(db):
    scope, _ = setup_report(db, "latest")
    old = pin(db, scope)
    updated = [{**VISUAL[0], "layout": "option-left"}]
    replacement, old_approval = db.race(call("preview", *scope, updated),
                                        call("approve_and_enqueue", *old, ACTOR, request_id(20)))
    newest = decode_pin(replacement)
    assert newest[1] == old[1] + 1
    assert old_approval.returncode and "motion_review:stale" in old_approval.stderr
    assert db.ok(f"select count(*) from {SCHEMA}.approvals where snapshot_id={sql_value(old[0])}") == "0"
    current_job = db.service("approve_and_enqueue", *newest, ACTOR, request_id(21))
    assert db.service("retry_job", *job_identity(current_job, newest)) == current_job

    scope, _ = setup_report(db, "withdrawn")
    pending = pin(db, scope)
    _, approval = db.race(call("revoke", pending[0], ACTOR, "withdraw before approval"),
                          call("approve_and_enqueue", *pending, SECOND_ACTOR, request_id(22)))
    assert approval.returncode and "motion_review:stale" in approval.stderr
    assert db.ok(f"select actor from {SCHEMA}.revocations where snapshot_id={sql_value(pending[0])}") == ACTOR
    assert db.ok(f"select count(*) from {SCHEMA}.approvals where snapshot_id={sql_value(pending[0])}") == "0"
    db.reject(call("revoke", request_id(23), ACTOR, "not found"), "motion_review:stale")
    print("PASS two physical races: newer preview vs old approval; preapproval withdrawal vs approval")


def supersede_approved_job(db):
    scope, _ = setup_report(db, "active")
    old = pin(db, scope)
    old_job = db.service("approve_and_enqueue", *old, ACTOR, request_id(24))
    old_identity = job_identity(old_job, old)
    preview_sql = call("preview", *scope, [{**VISUAL[0], "layout": "new"}])
    abandoned, retry = db.race(preview_sql, call("retry_job", *old_identity), rollback=True)
    assert retry.returncode == 0 and retry.stdout.strip() == old_job, retry.stderr
    assert db.service("check_job", *old_identity) == "t"
    # A valid worker check can finish just before B commits the replacement.
    valid, replacement = db.race(call("check_job", *old_identity), preview_sql)
    assert valid == "t" and replacement.returncode == 0, replacement.stderr
    newest = decode_pin(replacement.stdout)
    assert newest[1] == old[1] + 1 and newest[0] != decode_pin(abandoned)[0]
    db.reject(call("approve_and_enqueue", *old, ACTOR, request_id(24)), "motion_review:stale")
    db.reject(call("retry_job", *old_identity), "motion_review:stale")
    db.reject(call("check_job", *old_identity), "motion_review:stale")
    new_job = db.service("approve_and_enqueue", *newest, ACTOR, request_id(25))
    assert db.service("check_job", *job_identity(new_job, newest)) == "t"
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs j join {SCHEMA}.snapshots s on s.id=j.snapshot_id "
                 f"where s.report_id={sql_value(scope[0])} and s.directive_id={sql_value(scope[1])}") == "2"
    db.service("revoke", newest[0], ACTOR, "cancel latest")
    db.reject(call("retry_job", *job_identity(new_job, newest)), "motion_review:stale")
    db.reject(call("check_job", *old_identity), "motion_review:stale")
    db.reject(call("approve_and_enqueue", *old, ACTOR, request_id(26)), "motion_review:stale")
    print("PASS two physical races: preview rollback vs retry; worker check vs replacement")
    print("PASS committed replacement fences old approval/retry/worker; revoking latest never resurrects history")


def approval_before_replacement(db):
    scope, _ = setup_report(db, "approval_first")
    old = pin(db, scope)
    approval = call("approve_and_enqueue", *old, ACTOR, request_id(27))
    preview_sql = call("preview", *scope, [{**VISUAL[0], "layout": "new"}])
    old_job, replacement = db.race(approval, preview_sql)
    assert replacement.returncode == 0, replacement.stderr
    assert decode_pin(replacement.stdout)[1] == old[1] + 1
    assert db.ok(f"select count(*) from {SCHEMA}.render_jobs where id={sql_value(old_job)}") == "1"
    db.reject(call("check_job", *job_identity(old_job, old)), "motion_review:stale")
    print("PASS approval-first race commits the old job as history and replacement fences its worker")


def repeatable_read_revocation(db):
    scope, _ = setup_report(db, "repeatable_read")
    pending = pin(db, scope)
    job = db.service("approve_and_enqueue", *pending, ACTOR, request_id(40))
    check = call("check_job", *job_identity(job, pending))
    _, worker = db.race(call("revoke", pending[0], ACTOR, "withdraw during worker recheck"),
                        "begin isolation level repeatable read; " + check + "; commit")
    assert worker.returncode and "could not serialize access due to concurrent update" in worker.stderr, worker.stdout
    db.reject(check, "motion_review:stale")
    print("PASS repeatable-read worker is fenced by the concurrent withdrawal")


def independent_scopes(db):
    scope, source = setup_report(db, "independent")
    sibling = (scope[0], OTHER_DIRECTIVE_ID)
    db.service("set_inputs", *sibling, source, FACTS, REASONING, DIRECTIVE)
    other, _ = setup_report(db, "otherreport")
    pins = [pin(db, pair) for pair in (scope, sibling, other)]
    assert all(pinned[1] == 1 for pinned in pins)
    for index, pinned in enumerate(pins[1:], 30):
        _, approved = db.race(call("preview", *scope, VISUAL),
                              call("approve_and_enqueue", *pinned, ACTOR, request_id(index)), expect_block=False)
        assert db.service("check_job", *job_identity(approved.stdout.strip(), pinned)) == "t"
    print("PASS two physical overlap checks: another directive or report completes before the first commits")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    db = Database(args.pg_bin, port)
    with tempfile.TemporaryDirectory(prefix="motion-review-pg-") as workspace:
        data = Path(workspace) / "data"
        try:
            bootstrap(db, data)
            print(db.ok("show server_version"))
            db.ok("create role anon nologin; create role authenticated nologin; "
                  "create role service_role nologin bypassrls")
            db.ok(SQL.read_text(encoding="utf-8"))
            db.ok(f"insert into {SCHEMA}.synthetic_actors values ({sql_value(ACTOR)}),({sql_value(SECOND_ACTOR)})")
            check_digest_vectors(db, args.node)
            permission_and_source(db)
            revisions_and_rollback(db)
            queue_and_publication(db)
            latest_preview_and_preapproval_revoke(db)
            supersede_approved_job(db)
            approval_before_replacement(db)
            repeatable_read_revocation(db)
            independent_scopes(db)
        finally:
            if (data / "postmaster.pid").exists():
                stopped = db.command("pg_ctl", "-D", str(data), "-w", "-m", "fast", "stop")
                assert stopped.returncode == 0, stopped.stderr or stopped.stdout
    print("LOCAL MOTION REVIEW SQL OK")


if __name__ == "__main__":
    main()
