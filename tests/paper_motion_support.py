"""논문 모션 격리 시험 DB(PGlite 다리) 도우미 — 시험·로컬 E2E 가 같이 쓴다. 운영 DB 와 무관하다."""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "supabase" / "tests" / "paper_motion_bridge.mjs"
DOI = "10.3390/en10091329"


class Bridge:
    def __init__(self, port: int = 0):
        import os
        env = {**os.environ, "PM_BRIDGE_PORT": str(port)}
        self.proc = subprocess.Popen(["node", str(BRIDGE)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                     encoding="utf-8", env=env)
        line = self.proc.stdout.readline()
        m = re.match(r"READY (\d+)", line or "")
        if not m:
            self.proc.kill()
            raise RuntimeError("다리가 뜨지 않았습니다: " + (line or "") + self.proc.stderr.read())
        self.port = int(m.group(1))
        self.rpc_url = f"http://127.0.0.1:{self.port}/rest/v1/rpc"
        self.base = f"http://127.0.0.1:{self.port}"

    def sql(self, q: str, params=None):
        rq = urllib.request.Request(self.base + "/sql", data=json.dumps({"sql": q, "params": params or []}).encode(),
                                    method="POST", headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(rq, timeout=60) as r:
                return json.loads(r.read())["rows"]
        except urllib.error.HTTPError as e:
            raise RuntimeError(json.loads(e.read())["error"]["message"]) from None

    def close(self):
        self.proc.kill()


def seed(b: Bridge, *, enabled: bool = True, doi: str = DOI, script: str = "승인된 한국어 대본 v1 입니다 가나다라마",
         approved: bool = True, draft: str = "한국어 초안 본문 가나다라마바사", paper_id: str | None = None):
    """설정·레지스트리·논문·초안·승인 대본을 넣고, approved 면 전용 승인 스냅샷(pm_approve)까지 만든다.
    레지스트리 핀은 이 체크아웃의 fixture 핀에서 서버 쪽 값으로 발급한다."""
    from engine.paper_motion import rpc, worker
    fx = worker.load_fixture()
    data = fx.read_json(fx.REFERENCE)
    plan = fx.preflight(data, "depth")
    pins = [fx.PINS["reference"], fx.PINS["template"], worker.voice_sha([s["voice"] for s in plan["scenes"]]),
            json.dumps(fx.PINS["fonts"]), worker.GSAP_SHA, data["source_snapshot_id"]]
    b.sql("update pm_settings set value = 'true'::jsonb where key = 'enabled'")   # 승인 스냅샷은 켜진 동안 만든다
    b.sql("insert into pm_registry(doi, enabled, snapshot_sha, template_sha, voice_sha, fonts, gsap_sha, source_id, hf_version) "
          "values ($1, $2, $3, $4, $5, $6::jsonb, $7, $8, 'hyperframes@0.9.72') on conflict (doi) do update set enabled = $2",
          [DOI, True, *pins])
    if paper_id:
        pid = b.sql("insert into papers(id, doi, title) values ($1, $2, 'TEG 시험') returning id", [paper_id, doi])[0]["id"]
    else:
        pid = b.sql("insert into papers(doi, title) values ($1, 'TEG 시험') returning id", [doi])[0]["id"]
    b.sql("insert into drafts(paper_id, script_md) values ($1, $2)", [pid, draft])
    b.sql("insert into published(paper_id, final_script) values ($1, $2)", [pid, script])
    if approved:
        rpc.call("pm_approve", {"paper_id": pid})
    b.sql("update pm_settings set value = $1::jsonb where key = 'enabled'", [json.dumps(enabled)])
    return pid
