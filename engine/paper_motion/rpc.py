"""전용 큐 RPC 클라이언트(PostgREST rpc 모양: POST <base>/<fn> {"p": {...}}).

주소는 환경변수 PAPER_MOTION_RPC_URL 하나. 루프백이 아니면 PAPER_MOTION_ALLOW_REMOTE=1 이 있어야 한다
(운영 DB 로 새는 것을 기본으로 막는다 — 이 단계는 격리 시험 DB 전용이다).
"""
from __future__ import annotations

import http.client
import json
import os
import socket
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse


class RpcUncertain(RuntimeError):
    """서버가 요청을 처리했는지 알 수 없다(504·5xx·전송 오류·타임아웃). **확정 거절이 아니다** — 호출자는 결과를 보존하고
    재조회로 수습해야 한다. PmError 의 하위 클래스가 아니다."""


class PmError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _base() -> str:
    url = os.environ.get("PAPER_MOTION_RPC_URL", "").rstrip("/")
    if not url:
        raise PmError("not_configured", "PAPER_MOTION_RPC_URL 이 없다")
    host = urlparse(url).hostname or ""
    if host not in ("127.0.0.1", "localhost", "::1") and os.environ.get("PAPER_MOTION_ALLOW_REMOTE") != "1":
        raise PmError("remote_blocked", f"루프백이 아닌 주소({host})는 PAPER_MOTION_ALLOW_REMOTE=1 이 있어야 한다")
    return url


def call(fn: str, payload: dict[str, Any] | None = None, timeout: float = 60) -> Any:
    headers = {"content-type": "application/json"}
    key = os.environ.get("PAPER_MOTION_RPC_KEY", "")
    if key:
        headers.update({"apikey": key, "authorization": f"Bearer {key}"})
    rq = urllib.request.Request(f"{_base()}/{fn}", data=json.dumps({"p": payload or {}}).encode(), method="POST",
                                headers=headers)
    try:
        with urllib.request.urlopen(rq, timeout=timeout) as r:
            return json.loads(r.read() or "null")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("message") or ""
        except Exception:  # noqa: BLE001
            msg = ""
        parts = msg.split(":", 2)
        if len(parts) == 3 and parts[0] == "pm":      # DB 함수가 직접 낸 확정 거절
            raise PmError(parts[1], parts[2]) from None
        if e.code >= 500:                              # 504/5xx: 서버가 처리했는지 모른다
            raise RpcUncertain(f"{fn} HTTP {e.code}: {msg[:120]}") from None
        raise PmError("rpc_failed", f"{fn} HTTP {e.code}: {msg[:200]}") from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, http.client.HTTPException) as e:
        raise RpcUncertain(f"{fn}: {type(e).__name__}: {e}") from None
