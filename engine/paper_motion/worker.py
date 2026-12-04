"""논문 2.5D 모션 전용 큐 폴러 — 잡 1건: 핀 재검증 → 승인 대사로 무료 Edge TTS 새로 생성 → HyperFrames 렌더 → 검사 → 비공개 저장.

돈·발행 경로와 분리돼 있다: LLM·그림·영상 생성 API·YouTube 를 부르지 않는다.
거짓 성공 금지: TTS 가 실패하면 잡이 실패한다(실험 WAV·무음으로 대신하지 않는다). 렌더 뒤 길이·프레임·소리를 다시 잰다.

실행: PAPER_MOTION_WORKER_ENABLED=1 PAPER_MOTION_RPC_URL=... PAPER_MOTION_RESULT_DIR=... python -m engine.paper_motion.worker --once
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Callable

from .. import config, hf_render
from ..util import log
from . import rpc

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_SCRIPT = ROOT / "scripts" / "paper_motion_fixture.py"
INSPECT = ROOT / "hf_templates" / "paper_motion_fixture" / "inspect.cjs"
EXPECTED_FRAMES = 1080
EXPECTED_SEC = 36.0
LAYER_TEMPLATE = ROOT / "hf_templates" / "paper_motion_layers" / "index.html"
LAYER_SOURCES = {
    "10.3390/coatings5040646": (
        LAYER_TEMPLATE.with_name("oku2015.json"),
        "7e68659c958d9f26eb506e243ff96ccbd76a0d76b639fec4cbf62ca8fdbd0c09",
    ),
}
LAYER_TEMPLATE_SHA = "dc43a33da1201695a239238dfb85da8da8c338db6f8ce1e908c4ec630306e560"
MIN_MEAN_DB = -50.0          # 이보다 작으면 사실상 무음


class CompletionUncertain(rpc.RpcUncertain):
    """업로드 완료(pm_complete) 결과를 모른다 — 같은 시도가 아직 live 이거나 상태 조회마저 불확실하다.
    **작업 실패가 아니다**: pm_fail 도, 파일 삭제도, done 표시도 하지 않고 지연된 완료가 도착할 기회를 둔다.
    그 뒤: 완료가 도착하면 done / 도착하지 않고 임대가 만료되면 pm_claim 이 재큐(횟수 남음)·failed(소진)로 닫고,
    파일은 DB 검문(pm_file_verdict)이 dead 를 보장한 뒤 정리기가 지운다."""


class JobFailure(RuntimeError):
    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


def load_fixture():
    spec = importlib.util.spec_from_file_location("paper_motion_fixture", FIXTURE_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def voice_sha(texts: list[str]) -> str:
    return hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()


def reviewed_plan(fx, doi: str):
    """Resolve the local, reviewed source and template before any synthesis."""
    if doi in LAYER_SOURCES:
        source, source_sha = LAYER_SOURCES[doi]
        fx.verify_pins()
        if fx.file_sha(source, text=True) != source_sha:
            raise fx.InvalidEvidence("pin_mismatch", "layer_source")
        if fx.file_sha(LAYER_TEMPLATE, text=True) != LAYER_TEMPLATE_SHA:
            raise fx.InvalidEvidence("pin_mismatch", "layer_template")
        data = fx.read_json(source)
        if data["doi"] != doi:
            raise fx.InvalidEvidence("evidence_mismatch", "doi")
        plan = {
            "status": "accepted", "mode": "depth", "snapshot": data["source_snapshot_id"],
            "doi": doi, "credit": data["credit"], "layers": data["layers"],
            "scenes": [{**scene, "pattern": "layers_25d"} for scene in data["scenes"]],
        }
        return plan, source_sha, LAYER_TEMPLATE_SHA, LAYER_TEMPLATE

    data = fx.read_json(fx.REFERENCE)
    if doi != data["doi"]:
        raise JobFailure(f"검수된 템플릿의 허용 DOI 가 아니다: {doi}")
    fx.verify_pins()
    plan = fx.preflight(data, "depth")
    return plan, fx.PINS["reference"], fx.PINS["template"], None



def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


MARKER = ".paper-motion-results"   # 이 폴더가 논문 모션 전용이라는 표식. 없는 비어 있지 않은 폴더는 쓰지도 지우지도 않는다.


def _result_dir() -> Path:
    d = os.environ.get("PAPER_MOTION_RESULT_DIR", "")
    if not d:
        raise JobFailure("PAPER_MOTION_RESULT_DIR 가 없다(비공개 결과 폴더)")
    p = Path(d)
    p.mkdir(parents=True, exist_ok=True)
    marker = p / MARKER
    if not marker.exists():
        if any(p.iterdir()):                       # 남의 파일이 이미 있는 폴더 — 전용이 아니다
            raise JobFailure("결과 폴더가 논문 모션 전용이 아니다(표식 없음, 비어 있지 않음)")
        marker.write_text("paper-motion private results\n", encoding="utf-8")
    return p


def mean_volume_db(path: Path) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", env=hf_render._env(), timeout=60).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else float("-inf")


def probe(path: Path) -> dict[str, Any]:
    out = json.loads(hf_render._run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]))
    video = next(s for s in out["streams"] if s["codec_type"] == "video")
    num, den = video["r_frame_rate"].split("/")
    return {"width": video["width"], "height": video["height"], "fps": float(num) / float(den),
            "nb_frames": int(video.get("nb_frames") or 0),
            "audio_streams": [s for s in out["streams"] if s["codec_type"] == "audio"],
            "duration_sec": float(out["format"]["duration"])}


def hf_command(project: Path, out: Path) -> list[str]:
    tail = ["render", str(project), "-o", str(out), "-f", str(config.RENDER_FPS), "-q", "looks", "-w", "1"]
    cli = os.environ.get("PAPER_MOTION_HF_CLI", "")
    if cli:   # Linux CI 설치 준비 코드가 고정 위치를 넘긴다. 없으면 고정 버전 npx.
        return [shutil.which("node") or "node", cli, *tail]
    return [shutil.which("npx") or "npx", "--yes", config.MOTION_HYPERFRAMES_PKG, *tail]


def make_voices(plan: dict[str, Any], voice_dir: Path, tts: Callable[[str, str], float]) -> list[dict[str, Any]]:
    """승인 대사(plan scene.voice)를 새로 합성한다. 한 장면이라도 실패·무음이면 잡 실패.

    목소리: config.PAPER_MOTION_TTS_PROVIDER — "gemini" 면 논문 단독 묶음(paper_solo: 남자 Puck·1.25, 2026-12-02 운영자),
    아니면 무료 Edge 현수. 인증·결제 오류(401·402·403)는 다시 해도 소용없어 재시도 불가로 닫는다.
    """
    from ..providers import gemini_tts
    gemini = config.PAPER_MOTION_TTS_PROVIDER == "gemini"
    preset = config.GEMINI_TTS_PRESETS["paper_solo"]
    voice_dir.mkdir(parents=True, exist_ok=True)
    record = []
    for scene in plan["scenes"]:
        text = scene["voice"]
        mp3 = voice_dir / f"{scene['id']}.mp3"
        try:
            tts(text, str(mp3))
        except gemini_tts.GeminiTTSAuthError as exc:
            raise JobFailure(f"TTS 인증·결제 오류({scene['id']}): {exc}", retryable=False) from exc
        except Exception as exc:  # noqa: BLE001 — 무음·실험 WAV 로 대체하지 않는다
            raise JobFailure(f"TTS 실패({scene['id']}): {exc}", retryable=True) from exc
        wav = voice_dir / f"{scene['id']}.wav"
        conv = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "48000", "-ac", "1", str(wav)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=hf_render._env(), timeout=90)
        if conv.returncode != 0 or not wav.exists():
            raise JobFailure(f"TTS 변환 실패({scene['id']}): {conv.stderr[-200:]}", retryable=True)
        db = mean_volume_db(wav)
        if db < MIN_MEAN_DB:
            raise JobFailure(f"TTS 무음({scene['id']}): 평균 {db} dB", retryable=True)
        mp3.unlink()
        record.append({"scene": scene["id"],
                       **({"engine": "gemini-tts", "model": preset["model"], "voice": preset["voice"], "speed": preset["speed"]}
                          if gemini else {"engine": "edge-tts", "voice": config.EDGE_TTS_VOICE, "speed": config.MOTION_TTS_SPEED}),
                       "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                       "audio_sha256": sha256_file(wav), "mean_db": db})
    return record


def layout_qa(project: Path) -> dict[str, Any]:
    pup, chrome = os.environ.get("PAPER_MOTION_PUPPETEER", ""), os.environ.get("PAPER_MOTION_CHROME", "")
    # ★ QA 를 못 돌렸으면 완료로 만들지 않는다(예전엔 "건너뜀"을 기록하고 done 이 됐다).
    if not (pup and chrome and shutil.which("node") and Path(pup).exists() and Path(chrome).exists()):
        raise JobFailure("QA 도구(node·puppeteer-core·Chromium)를 찾을 수 없어 완료할 수 없다")
    res = subprocess.run(["node", str(INSPECT), str(project), pup, chrome], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=hf_render._env(), timeout=90)
    try:
        rep = json.loads(res.stdout)
    except ValueError as exc:
        raise JobFailure(f"레이아웃 검사 출력 오류: {res.stderr[-200:]}") from exc
    if res.returncode != 0 or rep["violations"] or rep["blockedRemoteRequests"]:
        raise JobFailure(f"레이아웃 검사 실패: 위반 {len(rep['violations'])}건")
    return {"layout": "ok", "frames": rep["fpsFrames"], "model_gap": rep["modelGap"]}


_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_RESULT = re.compile(_UUID + r"\.[1-9][0-9]*\.mp4")                    # 우리가 만드는 결과 이름만
_PART = re.compile(_UUID + r"\.[1-9][0-9]*\.[0-9a-f]{8}\.part")      # 우리가 만드는 임시 이름만


def place_output(src: Path, name: str, token: str) -> Path:
    """결과를 시도별 이름으로, 덮어쓰지 않고 원자적으로 놓는다. 같은 이름이 이미 있으면 실패(남의 결과를 건드리지 않는다)."""
    if not _RESULT.fullmatch(name) or not re.fullmatch(r"[0-9a-f]{8}", token[:8]):
        raise JobFailure("결과 이름·시도 토큰 형식이 올바르지 않다")
    dest = _result_dir() / name
    tmp = dest.with_name(f"{name[:-len('.mp4')]}.{token[:8]}.part")      # <uuid>.<시도>.<토큰8>.part
    shutil.copyfile(src, tmp)
    try:
        try:
            os.link(tmp, dest)               # 이미 있으면 FileExistsError — 덮어쓰기가 아니라 실패
        except FileExistsError as exc:
            raise JobFailure(f"결과 파일이 이미 있다: {name}") from exc
        except OSError:                      # 하드링크를 못 쓰는 파일시스템: 없을 때만 교체
            if dest.exists():
                raise JobFailure(f"결과 파일이 이미 있다: {name}") from None
            os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest


def _attempt_state(job_id: str, name: str, tries: int = 3) -> str:
    """complete 응답을 잃었을 때 서버(잡 행 잠금 아래)에 이 시도의 운명을 묻는다.
    committed(done 으로 기록됨) / dead(영영 완료 불가) / live(아직 완료할 수 있음) / unknown(조회 실패·모르는 이름).
    **live·unknown 은 파일을 지키는 쪽**이다 — 같은 시도가 뒤늦게 완료할 수 있기 때문이다."""
    import time
    for i in range(tries):
        try:
            return str(rpc.call("pm_attempt_state", {"id": job_id, "name": name}).get("state") or "unknown")
        except rpc.RpcUncertain:
            time.sleep(float(os.environ.get("PAPER_MOTION_RESOLVE_SLEEP", "0.2")) * (i + 1))
    return "unknown"


_STORAGE_BUCKET = "paper-motion-results"


def _storage_object(name: str, *, data: bytes | None = None) -> None:
    bucket = os.environ.get("PAPER_MOTION_STORAGE_BUCKET")
    if not bucket:
        return
    from urllib.error import HTTPError
    from urllib.parse import urlsplit
    from urllib.request import Request, urlopen

    rpc_url = urlsplit(os.environ.get("PAPER_MOTION_RPC_URL", ""))
    key = os.environ.get("PAPER_MOTION_RPC_KEY")
    if (
        bucket != _STORAGE_BUCKET or not _RESULT.fullmatch(name) or not key
        or rpc_url.scheme != "https" or rpc_url.path.rstrip("/") != "/rest/v1/rpc"
        or not re.fullmatch(r"[a-z0-9]+\.supabase\.co", rpc_url.netloc)
    ):
        raise JobFailure("논문 모션 비공개 저장소 설정을 확인하세요.")
    url = f"https://{rpc_url.netloc}/storage/v1/object/{bucket}"
    if data is None:
        request = Request(url, data=json.dumps({"prefixes": [name]}).encode(), method="DELETE", headers={
            "apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json",
        })
    else:
        request = Request(f"{url}/{name}", data=data, method="POST", headers={
            "apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "video/mp4", "x-upsert": "false",
        })
    try:
        with urlopen(request, timeout=30):
            pass
    except HTTPError as exc:
        if data is None and exc.code == 404:
            return
        raise JobFailure(f"비공개 저장소 요청 실패 (HTTP {exc.code})", retryable=True) from None
    except OSError:
        raise JobFailure("비공개 저장소 응답 불명", retryable=True) from None


def _discard_result(dest: Path, name: str) -> None:
    _storage_object(name)
    dest.unlink(missing_ok=True)


def finish_upload(job_id: str, worker_id: str, token: str, dest: Path, name: str, record: list, qa: dict) -> dict[str, Any]:
    """pm_complete. 확정 거절(PmError)이면 **내 시도 파일만** 지운다. 504·5xx·전송 오류처럼 서버가 커밋했는지 모르면
    파일을 지키고 재조회로 수습한다 — 커밋됐으면 성공, 안 됐으면 내 파일만 지우고 재시도 실패, 끝내 모르면 파일을 둔다
    (서버가 참조하면 유효한 결과이고, 아니면 고아 정리가 치운다)."""
    _storage_object(name, data=dest.read_bytes() if os.environ.get("PAPER_MOTION_STORAGE_BUCKET") else None)
    sha = sha256_file(dest)
    ok = {"id": job_id, "output": str(dest), "sha256": sha, "qa": qa}
    try:
        done = rpc.call("pm_complete", {"id": job_id, "worker": worker_id, "token": token, "output_name": name,
                                        "output_sha256": sha, "output_bytes": dest.stat().st_size,
                                        "tts": record, "qa": qa})
    except rpc.PmError:
        _discard_result(dest, name)
        raise
    except rpc.RpcUncertain:
        state = _attempt_state(job_id, name)
        if state == "committed":
            return ok
        if state == "dead":                    # DB 가 이 시도의 완료 불가를 보장 — 이때만 내 파일을 지운다
            _discard_result(dest, name)
            raise JobFailure("complete 응답을 잃었고 이 시도는 더 이상 완료할 수 없다", retryable=True) from None
        raise CompletionUncertain(f"complete 결과 불명({state}): 지연 완료를 기다린다") from None   # live·unknown: 파일 보존
    if done.get("revoked"):
        _discard_result(dest, name)
        raise rpc.PmError("revoked", str(done.get("reason")))
    return ok


def process(job: dict[str, Any], *, worker: str, tts: Callable[[str, str], float] | None = None) -> dict[str, Any]:
    fx = load_fixture()
    pins = job["pins"]
    token = str(job["attempt_token"])
    # 서버가 발급한 핀 ↔ 이 체크아웃의 실제 파일. 하나라도 다르면 렌더하지 않는다(재시도 없음).
    try:
        plan, source_sha, template_sha, template = reviewed_plan(fx, str(job.get("doi") or ""))
    except fx.InvalidEvidence as exc:
        raise JobFailure(f"핀 불일치: {exc}") from exc
    if pins.get("source_id") != plan["snapshot"]:
        raise JobFailure("원문 PDF 스냅샷 id 가 서버 핀과 다르다")
    local = {"snapshot_sha": source_sha, "template_sha": template_sha, "gsap_sha": GSAP_SHA,
             "fonts": fx.PINS["fonts"]}
    for k, v in local.items():
        if pins.get(k) != v:
            raise JobFailure(f"서버 핀과 로컬 자산이 다르다: {k}")
    if pins.get("hf_version") != config.MOTION_HYPERFRAMES_PKG:
        raise JobFailure("HyperFrames 고정 버전이 다르다")
    gsap = Path(os.environ.get("PAPER_MOTION_GSAP", ""))
    if not gsap.is_file():
        raise JobFailure("PAPER_MOTION_GSAP(고정 GSAP 파일)이 없다")

    if plan["status"] != "accepted" or any(s["pattern"] == "summary" for s in plan["scenes"]):
        raise JobFailure("근거가 모자라 일부 장면이 요약으로 바뀐다 — 모션 영상을 만들지 않는다")
    texts = [s["voice"] for s in plan["scenes"]]
    if voice_sha(texts) != pins.get("voice_sha"):
        raise JobFailure("승인 대사 해시가 서버 핀과 다르다")

    work = Path(tempfile.mkdtemp(prefix=f"paper_motion_{job['id']}_"))
    try:
        rpc.call("pm_heartbeat", {"id": job["id"], "worker": worker, "token": token})
        from ..providers import gemini_tts
        gemini_tts.reset()
        record = make_voices(plan, work / "voices", tts or _default_tts)
        rpc.call("pm_heartbeat", {"id": job["id"], "worker": worker, "token": token})
        project = work / "project"
        try:
            if template is None:
                fx.build(plan, project, gsap, work / "voices")
            else:
                fx.build(plan, project, gsap, work / "voices", template=template)
        except (ValueError, OSError) as exc:
            raise JobFailure(f"프로젝트 빌드 실패: {exc}") from exc
        qa = layout_qa(project)
        out = work / "final.mp4"
        try:
            hf_render._run(hf_command(project, out), cwd=str(project))
        except hf_render.HfRenderError as exc:
            raise JobFailure(f"렌더 실패: {exc}", retryable=True) from exc
        info = probe(out)
        try:
            hf_render.verify_output(info, EXPECTED_SEC)
        except hf_render.HfRenderError as exc:
            raise JobFailure(f"렌더 결과 불일치: {exc}") from exc
        if info["nb_frames"] != EXPECTED_FRAMES:
            raise JobFailure(f"프레임 수 {info['nb_frames']} != {EXPECTED_FRAMES}")
        db = mean_volume_db(out)
        if db < MIN_MEAN_DB:
            raise JobFailure(f"결과 영상이 무음이다: {db} dB")
        qa.update({"duration_sec": info["duration_sec"], "nb_frames": info["nb_frames"], "mean_db": db,
                   "cost_usd": round(gemini_tts.SPENT["usd"], 6), "scene_starts": [s["start"] for s in plan["scenes"]]})
        name = f"{job['id']}.{job['attempts']}.mp4"          # 시도별 이름: 오래된 시도가 새 결과를 덮어쓰지 못한다
        dest = place_output(out, name, token)
        return finish_upload(job["id"], worker, token, dest, name, record, qa)
    finally:
        shutil.rmtree(work, ignore_errors=True)


GSAP_SHA = "92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb"


def _default_tts(text: str, out_mp3: str) -> float:
    from ..motion import build as motion_build
    return motion_build._tts(text, out_mp3, provider=config.PAPER_MOTION_TTS_PROVIDER, preset="paper_solo")




def _is_ours(f: Path) -> bool:
    """우리가 만든 이름의 일반 파일인가(심볼릭 링크·디렉터리·다른 규칙의 이름은 건드리지 않는다)."""
    return (not f.is_symlink() and f.is_file()
            and (bool(_RESULT.fullmatch(f.name)) or bool(_PART.fullmatch(f.name))))


def sweep_orphans() -> int:
    """어느 완료 잡도 참조하지 않는 **우리 이름**의 결과·임시 파일만, 표식 있는 전용 폴더 안에서 지운다.
    방금 만든 파일을 위한 유예(PAPER_MOTION_ORPHAN_GRACE_SEC, 기본 1시간)가 있지만 **유예는 안전장치일 뿐 정답이 아니다** —
    grace=0 이어도 유효한 처리 중 시도의 final/part 는 DB 검문(pm_file_verdict)이 보호한다."""
    import time
    grace = float(os.environ.get("PAPER_MOTION_ORPHAN_GRACE_SEC", "3600"))
    try:
        d = _result_dir()
    except JobFailure as exc:
        log.warning("고아 정리 건너뜀: %s", exc)
        return 0
    live = set(rpc.call("pm_live_outputs", {}) or [])           # 거친 1차 필터(done 으로 참조되는 결과)
    now = time.time()
    cands = [f for f in d.iterdir() if _is_ours(f) and f.name not in live and now - f.stat().st_mtime >= grace]
    n = 0
    for f in cands:
        # 삭제 사전 검문: 잡 행을 잠근 채 DB 가 "이 시도는 절대 완료할 수 없다"를 판정한다. committed·live·keep·조회 실패는 보존.
        try:
            verdict = rpc.call("pm_file_verdict", {"name": f.name}).get("verdict")
        except (rpc.RpcUncertain, rpc.PmError):
            continue
        if verdict == "dead" and _is_ours(f):
            if _RESULT.fullmatch(f.name):
                _storage_object(f.name)
            f.unlink(missing_ok=True)
            n += 1
    return n


def purge() -> int:
    n = 0
    for row in rpc.call("pm_purge_list", {}) or []:
        name = row.get("output_name") or ""
        try:
            f = _result_dir() / name if _RESULT.fullmatch(name) else None
        except JobFailure:                       # 전용 폴더가 아니면 파일은 건드리지 않고 행만 정리한다
            f = None
        if os.environ.get("PAPER_MOTION_STORAGE_BUCKET") and _RESULT.fullmatch(name):
            _storage_object(name)
        if f is not None and _is_ours(f):
            f.unlink(missing_ok=True)
        rpc.call("pm_purged", {"id": row["id"]})
        n += 1
    return n + sweep_orphans()


def poll_once(worker: str | None = None, *, tts: Callable[[str, str], float] | None = None) -> list[dict[str, Any]]:
    worker = worker or f"pm-{uuid.uuid4().hex[:8]}"
    results: list[dict[str, Any]] = []
    purge()
    while True:
        job = rpc.call("pm_claim", {"worker": worker})
        if not job:
            purge()      # claim 이 막 철회한(조회된 적 없는) 완료 잡의 파일도 이번 순회에 치운다
            return results
        try:
            results.append({"status": "done", **process(job, worker=worker, tts=tts)})
        except JobFailure as exc:
            _fail(job, worker, str(exc), exc.retryable, results)
        except CompletionUncertain as exc:     # 일반 처리 실패와 분리: pm_fail·삭제·done 표시 없이 지연 완료에 맡긴다
            log.warning("paper_motion 잡 %s 완료 결과 불명 — 시도를 그대로 둔다: %s", job["id"], exc)
            results.append({"id": job["id"], "status": "completion_uncertain", "error": str(exc)})
        except rpc.PmError as exc:
            log.warning("paper_motion 잡 %s: %s", job["id"], exc)
            results.append({"id": job["id"], "status": "lost", "error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            _fail(job, worker, f"{type(exc).__name__}: {exc}", True, results)


def _fail(job: dict[str, Any], worker: str, msg: str, retryable: bool, results: list[dict[str, Any]]) -> None:
    log.warning("paper_motion 잡 %s 실패: %s", job["id"], msg)
    try:
        row = rpc.call("pm_fail", {"id": job["id"], "worker": worker, "token": job.get("attempt_token"),
                                   "error": msg, "retryable": retryable})
        results.append({"id": job["id"], "status": row["status"], "error": msg})
    except rpc.PmError as exc:
        results.append({"id": job["id"], "status": "lost", "error": str(exc)})


def main(argv: list[str]) -> int:
    if os.environ.get("PAPER_MOTION_WORKER_ENABLED") != "1":
        print("paper_motion 워커는 기본 비활성이다(PAPER_MOTION_WORKER_ENABLED=1 이 있어야 일한다).")
        return 0
    res = poll_once()
    print(json.dumps(res, ensure_ascii=False))
    return 0 if all(r["status"] in ("done", "lost", "completion_uncertain") for r in res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
