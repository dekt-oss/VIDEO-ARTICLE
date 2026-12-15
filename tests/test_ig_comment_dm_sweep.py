"""웹훅이 빠뜨린 댓글 고르기(sweep.ts) — 우리 고정 댓글·키워드 없는 댓글·7일 지난 댓글에 DM 이 나가면 안 된다."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SWEEP = Path(__file__).resolve().parent.parent / "supabase" / "functions" / "ig-comment-dm" / "sweep.ts"


@pytest.mark.skipif(not shutil.which("node"), reason="node 없음")
def test_candidates():
    def c(cid, text, ts="2026-12-14T23:58:56+0000", uid="1"):
        return {"id": cid, "text": text, "timestamp": ts, "from": {"id": uid}}

    comments = [
        c("missed", "주도"), c("quoted", "'주 도' 주세요"), c("other", "맛있겠다"),
        c("self", "댓글에 '주도' 남겨 주세요", uid="SELF"), c("old", "주도", ts="2026-12-08T09:00:00+0000"),
        {"id": "nofrom", "text": "주도", "timestamp": "2026-12-14T23:58:56+0000"},
    ]
    js = (f"import {{candidates}} from {json.dumps(SWEEP.as_uri())};"
          f"console.log(JSON.stringify(candidates({json.dumps(comments)},'주도','SELF',Date.parse('2026-12-15T09:00:00Z')).map(c=>c.id)))")
    r = subprocess.run(["node", "--experimental-strip-types", "--input-type=module", "-e", js],
                       capture_output=True, text=True, encoding="utf-8")
    if "bad option" in r.stderr:
        pytest.skip("node 22.6 미만")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["missed", "quoted"]
