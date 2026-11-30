"""논문 모션 로컬 E2E 용 격리 시험 DB 를 띄우고 시험 데이터를 넣는다(운영 DB 와 무관, 프로세스가 끝나면 사라진다).

  python scripts/paper_motion_local_bridge.py --port 54329
첫 줄에 JSON 한 줄(port·rpc_url·eligible_paper·other_paper)을 찍고 종료 신호(Ctrl+C)까지 떠 있는다.
"""
import argparse
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import paper_motion_support as sup  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--paper-id", default=None, help="허용 DOI 논문의 id 를 고정(브라우저를 먼저 열어 두는 시험용)")
    args = ap.parse_args()
    b = sup.Bridge(args.port)
    os.environ["PAPER_MOTION_RPC_URL"] = b.rpc_url   # seed 가 pm_approve 를 부른다
    try:
        eligible = sup.seed(b, script="승인된 한국어 대본(로컬 시험)", paper_id=args.paper_id, approved=False)
        other = b.sql("insert into papers(doi, title) values ('10.1000/not-allowed', '다른 논문') returning id")[0]["id"]
        b.sql("insert into published(paper_id, final_script) values ($1, '승인됨')", [other])
        print(json.dumps({"port": b.port, "rpc_url": b.rpc_url, "eligible_paper": eligible, "other_paper": other}), flush=True)
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        return 0
    finally:
        b.close()


if __name__ == "__main__":
    sys.exit(main())
