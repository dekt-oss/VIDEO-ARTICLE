"""주류 공장 C단계 — 제작 워커(영상·카드뉴스). 2026-10-23. docs/deviation-drinks-production.md

    python -m engine.drinks_produce            # 대기 중인 제작 작업을 처리(대시보드 [렌더 요청])

규칙:
  · 작업은 DB 가 준다(drinks_start_render). 시작할 때 제작안·근거가 지금도 유효한지 DB 가 다시 잰다(무효면 취소).
  · 파일은 새 저장 위치에만 올린다(같은 위치 덮어쓰기 금지 — 재렌더는 새 묶음). 등록 때 sha256 을 남긴다.
  · 끝내기(drinks_finish_render)는 임대 토큰이 있어야 한다. 늦게 끝난 옛 워커의 결과는 저장되지 않는다.
  · 로컬 작업(renderer=local)의 유료 호출은 제미나이 음성뿐(편당 1~2센트, 비용 원장에 실측). 그림은 로컬 장면 카드, 조립은 ffmpeg.
  · 유료 작업(renderer=paid, 0054)은 장면 그림만 결재 안에서 산다(engine/drinks_paid.py — 그림마다 DB 가 상한을 잰다).
    사진형 카드뉴스(plan.layout=photo)는 같은 통로로 쪽마다 4:5 배경 사진을 산다(buy_card_images).
    음성은 제미나이, 조립은 그대로 무료. 장면에 영어 그림 지시문이 없으면 아무것도 사기 전에 실패한다.
    ★ GitHub Actions 의 drinks-produce.yml 에는 그림 생성 키가 없다 — 거기서 집은 유료 작업은 가잡기 전에 api_key_missing 으로 멈춘다.
  · 설명형(renderer=explainer_*, 0067)은 engine/drinks_explainer_queue.py 로 간다. 공급자 실호출은 스위치 + 결재가 둘 다 있어야 하고,
    GitHub Actions 에는 스위치도 키도 없어 구매 작업은 아무것도 사지 않고 실패로 닫힌다.
  · 저장: DRINKS_STORAGE=supabase → 비공개 버킷 'drinks' 의 drinks/{job}/… (논문·리포트 GC 가 걷지 않는 접두어)
          DRINKS_STORAGE=local(기본) → DRINKS_LOCAL_STORAGE_DIR 아래 같은 경로(검증용, 대시보드 미리보기는 안 됨)
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import time
from typing import Any, Callable, Optional

from . import config
from .drinks_collect import DbError, supabase_rpc
from . import drinks_script_check as script_check
from .drinks_render import RenderError, card_page_of, render_video, sha256_file
from .util import log

Rpc = Callable[[str, dict[str, Any]], Any]

BUCKET = "drinks"
# 자산 mime → 저장 확장자(0053 허용 목록과 같다). 표지는 JPEG(릴스 규격).
MIME_EXT = {"video/mp4": ".mp4", "image/jpeg": ".jpg", "image/png": ".png", "audio/mp4": ".m4a", "text/plain": ".txt"}


class Storage:
    """저장소. put 은 새 위치에만 쓴다 — 이미 있으면 내용이 같을 때만 통과(덮어쓰기 금지)."""

    def __init__(self, mode: Optional[str] = None, root: Optional[str] = None):
        self.mode = mode or os.getenv("DRINKS_STORAGE", "local")
        self.root = root or os.getenv("DRINKS_LOCAL_STORAGE_DIR") or os.path.join(tempfile.gettempdir(), "drinks_storage")

    def put(self, path: str, key: str, mime: str) -> str:
        assert key.startswith("drinks/"), key
        if self.mode == "local":
            dest = os.path.join(self.root, key.replace("/", os.sep))
            if os.path.exists(dest):
                if sha256_file(dest) != sha256_file(path):
                    raise RenderError("storage_conflict", f"이미 다른 내용이 있는 위치입니다: {key}")
            else:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(path, dest)
            return f"local:{key}"
        if self.mode == "supabase":
            from . import db

            with open(path, "rb") as f:
                data = f.read()
            # upsert 하지 않는다 — 같은 위치에 이미 있으면 실패한다(불변).
            # 2026-11-10 실측: 저장소가 일시 520 을 내 완성 영상 조립이 통째로 실패했다 → 한 번 더 올린다.
            #   첫 시도가 실제로는 저장됐을 수 있으니, 두 번째가 '이미 있음'이면 내용이 같을 때만 통과로 본다.
            for attempt in range(2):
                try:
                    db.client().storage.from_(BUCKET).upload(key, data, {"content-type": mime, "upsert": "false"})
                    return key
                except Exception as exc:  # noqa: BLE001 — 저장소 클라이언트 예외 종류가 판마다 다르다
                    if attempt == 0:
                        log.warning("drinks: 저장 실패(%s) — 3초 뒤 한 번 더: %s", type(exc).__name__, key)
                        time.sleep(3)
                        continue
                    if "exist" in str(exc).lower() or "duplicate" in str(exc).lower():
                        got = db.client().storage.from_(BUCKET).download(key)
                        if hashlib.sha256(got).hexdigest() == hashlib.sha256(data).hexdigest():
                            return key
                    raise
            return key
        raise RenderError("storage_mode", f"알 수 없는 저장 방식: {self.mode}")

    def get(self, key: str, dest: str) -> None:
        """저장된 파일을 작업 폴더로 꺼낸다(산 그림 재사용)."""
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        if key.startswith("local:"):
            shutil.copyfile(os.path.join(self.root, key[len("local:"):].replace("/", os.sep)), dest)
            return
        if self.mode == "supabase":
            from . import db

            with open(dest, "wb") as f:
                f.write(db.client().storage.from_(BUCKET).download(key))
            return
        raise RenderError("storage_mode", f"이 저장 방식으로는 {key} 를 꺼낼 수 없습니다")

    def signed_url(self, key: str, expires_sec: int = 3600) -> str:
        """공급자(인스타)가 파일을 가져갈 임시 주소(발행 워커). 로그에 남기지 않는다.

        로컬 저장은 file:// 주소 — 가짜 공급자 전용이다(실제 공급자는 https 만 받아 거부한다)."""
        if key.startswith("local:"):
            path = os.path.join(self.root, key[len("local:"):].replace("/", os.sep))
            if not os.path.exists(path):
                raise RenderError("file_missing", f"저장된 파일이 없습니다: {key}")
            return "file:///" + os.path.abspath(path).replace(os.sep, "/").lstrip("/")
        if self.mode == "supabase":
            from . import db

            res = db.client().storage.from_(BUCKET).create_signed_url(key, expires_sec)
            url = (res or {}).get("signedURL") or (res or {}).get("signedUrl")
            if not url:
                raise RenderError("signed_url_failed", f"임시 주소를 만들지 못했습니다: {key}")
            return url
        raise RenderError("storage_mode", f"이 저장 방식으로는 {key} 의 주소를 만들 수 없습니다")


def buy_scene_images(job: dict[str, Any], rpc: Rpc, storage: Storage, work: str) -> tuple[dict[int, str], list[dict[str, Any]]]:
    """유료 작업: 장면마다 그림을 결재 안에서 산다(이미 산 것은 다시 쓴다). 정리 카드 장면은 사지 않는다.

    장면에 영어 그림 지시문(visual_prompt)이 없으면 **아무것도 사기 전에** 멈춘다 — 반쯤 산 채로 실패하지 않게."""
    from .drinks_paid import PaidError, build_image_items

    lease = {"job_id": job["job_id"], "lease_token": job["lease_token"]}
    scenes = (job.get("plan") or {}).get("scenes") or []
    # 대본·화면 계획 코드 검사(0원) — 원문에 없는 숫자·양·권고, 근거 없는 사실 장면이 있으면 아무것도 사지 않는다.
    rep = script_check.check(script_check.plan_spec(job.get("plan") or {}, job.get("claims") or [],
                                                    sources=job.get("sources"), brief=job.get("brief")))
    if not rep.ok:
        raise RenderError("script_check_failed", "대본 검사에서 막혔습니다(사기 전): " +
                          "; ".join(f"{f.scene or '-'}번 {f.code}" for f in rep.blocks)[:1500])
    try:
        items = build_image_items(scenes)   # 지시문이 빠진 장면이 있으면 여기서(아무것도 사기 전에) 멈춘다
    except PaidError as exc:
        raise RenderError(exc.code, exc.message) from exc
    return _buy_items(job, items, rpc, storage, work, unit="장면")


def buy_card_images(job: dict[str, Any], rpc: Rpc, storage: Storage, work: str) -> tuple[dict[int, str], list[dict[str, Any]]]:
    """유료 카드뉴스(사진형): image_prompt 가 있는 쪽마다 4:5 배경 사진을 결재 안에서 산다(이미 산 것은 다시 쓴다).

    영상과 같은 결재·가잡기·재사용·비용 기록 통로(_buy_items)를 탄다. 지시문이 하나도 없으면 아무것도 사기 전에 멈춘다."""
    from .drinks_paid import PaidError, build_card_image_items

    try:
        items = build_card_image_items((job.get("plan") or {}).get("pages") or [])
    except PaidError as exc:
        raise RenderError(exc.code, exc.message) from exc
    return _buy_items(job, items, rpc, storage, work, unit="쪽")


def _buy_items(job: dict[str, Any], items: list[Any], rpc: Rpc, storage: Storage, work: str, *, unit: str
               ) -> tuple[dict[int, str], list[dict[str, Any]]]:
    """주문 항목을 차례로 산다 — 항목마다 임대 심장박동 → buy(결재 가잡기·재사용·확정) → 비용 줄. 영상·카드 공용."""
    from .drinks_paid import PaidError, buy

    lease = {"job_id": job["job_id"], "lease_token": job["lease_token"]}
    images: dict[int, str] = {}
    paths: dict[str, str] = {}
    costs: list[dict[str, Any]] = []
    for it in items:
        rpc("drinks_heartbeat_render", lease)
        try:
            b = buy(it, rpc=rpc, storage=storage, approval_id=job["spend_approval_id"], out_dir=os.path.join(work, "bought"),
                    ref_path=paths.get(it.ref_item) if it.ref_item else None, lease=lease)
        except PaidError as exc:
            raise RenderError(exc.code, exc.message) from exc
        images[it.position] = b.path
        paths[it.item_key] = b.path
        costs.append({"kind": "image", "provider": "gemini", "model": it.model, "units": 1, "cost_usd": b.cost_usd,
                      "estimated": not b.reused,
                      "note": f"{it.position}번 {unit} " + ("— 이미 산 그림 재사용(0원)" if b.reused else "— 정가표 금액(청구서 대조 전)")})
    return images, costs


def add_caption_draft(job: dict[str, Any], qa: dict[str, Any]) -> None:
    """사진형 카드의 캡션 초안을 렌더 qa["caption_draft"] 에 싣는다(스키마 변경 없이 qa_summary jsonb 로 화면에 간다).
    발행 화면이 비어 있는 캡션 칸을 이 글로 채워 주고, 운영자가 고쳐 올린다 — 자동 게시는 없다.
    조립이 실패해도(예: 글자 수 초과) 렌더 결과는 그대로 둔다."""
    from .drinks_caption import build_caption

    try:
        qa["caption_draft"] = build_caption(job.get("plan") or {}, job.get("topic") or {}, handle=config.DRINKS_IG_HANDLE,
                                            ai_images=bool(qa.get("ai_images")))
    except ValueError as exc:
        log.warning("drinks: 캡션 초안을 만들지 못했습니다(%s) — 발행 화면에서 직접 적습니다", exc)


def fetch_card_pages(job: dict[str, Any], storage: Storage, work: str) -> dict[int, str]:
    """슬라이드 릴스(0057): 제작안 장면이 쓰는 카드뉴스 페이지만 작업 폴더로 꺼낸다. {페이지 번호: 로컬 경로}.

    꺼내지 못한 페이지는 조용히 빼지 않고 로그를 남기고 건너뛴다 — 그 장면은 대체 카드로 가고 qa 에 card_page_missing 이 뜬다."""
    wanted = {n for sc in (job.get("plan") or {}).get("scenes") or [] if (n := card_page_of(sc)) is not None}
    out: dict[int, str] = {}
    for cp in job.get("card_pages") or []:
        pos = cp.get("position")
        if pos not in wanted:
            continue
        ext = MIME_EXT.get(cp.get("mime") or "", ".png")
        dest = os.path.join(work, "cards_in", f"{int(pos):02d}{ext}")
        try:
            storage.get(cp["storage_key"], dest)
        except Exception as exc:  # noqa: BLE001 — 한 장을 못 받아도 영상은 만든다(해당 장면만 대체 카드)
            log.warning("drinks: 카드 페이지 %s 를 꺼내지 못했습니다(%s) — 대체 카드로 갑니다", pos, type(exc).__name__)
            continue
        out[int(pos)] = dest
    return out


def free_script_check(job: dict[str, Any]) -> Optional[script_check.Report]:
    """무료 경로의 대본 검사(0원) — 경고로만 쓴다(먼저 완성, 차단은 유료 경로만). 검사 자체가 죽어도 작업을 막지 않는다."""
    try:
        return script_check.check(script_check.plan_spec(job.get("plan") or {}, job.get("claims") or [],
                                                         sources=job.get("sources"), brief=job.get("brief")))
    except Exception:  # noqa: BLE001
        log.exception("drinks: 제작 작업 %s 대본 검사가 죽었습니다 — 경고만 남기고 계속합니다", job.get("job_id"))
        return None


def process_job(job: dict[str, Any], rpc: Rpc, storage: Storage, *, tts: str = "gemini", explainer_deps: Any = None) -> dict[str, Any]:
    # 설명형은 전용 경로로만 간다(explainer_*). 옛 그림 나열식 렌더(render_video)에는 닿지 않는다. 0067 이 옛 작업을 DB 에서 막는다.
    if str(job.get("renderer") or "").startswith("explainer_"):
        from .drinks_explainer_queue import process_explainer_job

        return process_explainer_job(job, rpc, storage, tts=tts, deps=explainer_deps)
    lease = {"job_id": job["job_id"], "lease_token": job["lease_token"]}
    work = tempfile.mkdtemp(prefix=f"drinks_{job['job_id'][:8]}_")
    is_jjeri = job.get("renderer") in ("jjeri_class", "jjeri_anatomy")
    try:
        hb = rpc("drinks_heartbeat_render", lease) or {}
        if (hb.get("cancel_requested") or hb.get("renderable") is False
                or (is_jjeri and (hb.get("renderable") is not True or hb.get("cancel_requested") is not False))):
            return rpc("drinks_finish_render", {**lease, "outcome": "failed", "error_code": "canceled_before_render",
                                                "error_message": "렌더 전에 취소됐거나 근거가 무효가 됐습니다"})
        if is_jjeri:
            from .motion.jjeri_class.queue import render_job

            rendered = render_job(job, work, tts=tts)
        elif job["format"] == "video":
            images: dict[int, str] = {}
            paid_costs: list[dict[str, Any]] = []
            # 대본 검사(0원): 유료 경로는 buy_scene_images 안에서 막히면 아무것도 사기 전에 멈춘다. 무료 경로는 막혀도 멈추지 않고
            # 결과를 qa 에 싣기만 한다(경고 — 2026-10-28 진단: 무료 경로에서 원문 밖 숫자가 릴스까지 갔다).
            check_report = free_script_check(job)
            if job.get("renderer") == "paid":
                images, paid_costs = buy_scene_images(job, rpc, storage, work)
            rendered = render_video(job, work, tts=tts, images=images, card_pages=fetch_card_pages(job, storage, work))
            rendered.costs = paid_costs + rendered.costs
            attach_script_check(rendered.qa, check_report)   # 유료 경로는 막혔다면 위에서 이미 멈췄다 — 여기선 알림만 실린다
        else:
            from .drinks_cards import render_carousel   # 카드뉴스 렌더(정적 이미지)
            from .drinks_cards_photo import is_photo_plan

            # 리뷰 R7: 승인 뒤 사람이 고친 글까지 — 렌더에 넘길 **바로 그 글**을 검사한다. 막히면 파일을 하나도 만들지 않는다(캐러셀·카드 릴스 공통).
            card_rep = script_check.check_card_texts(job.get("plan") or {}, job.get("claims") or [], sources=job.get("sources"))
            if card_rep.blocks:
                raise RenderError("card_text_unsupported", "; ".join(f.message for f in card_rep.blocks)[:1500])
            if job.get("renderer") == "paid" and is_photo_plan(job.get("plan")):
                # 사진형 카드: 쪽마다 4:5 배경 사진을 결재 안에서 산다. 글자 카드(card-v1)는 유료로 살 것이 없다.
                images, paid_costs = buy_card_images(job, rpc, storage, work)
                rendered = render_carousel(job, os.path.join(work, "pages"), images=images)
                rendered.costs = paid_costs + rendered.costs
            else:
                rendered = render_carousel(job, os.path.join(work, "pages"))
            if is_photo_plan(job.get("plan")):
                add_caption_draft(job, rendered.qa)
        if is_jjeri:
            _assert_jjeri_lease(rpc, lease)
        else:
            rpc("drinks_heartbeat_render", lease)
        assets = []
        generated = rendered.qa.get("generated_scenes") or rendered.qa.get("generated_pages")   # 영상 장면·카드 쪽의 산 그림
        for f in rendered.files:
            ext = MIME_EXT[f["mime"]]
            name = f"{f['role']}_{f['position']:02d}{ext}"
            key = f"drinks/{job['job_id']}/{name}"   # 작업마다 새 폴더 — 옛 묶음 파일을 덮지 않는다
            # ★ 올린 뒤 등록한다. 등록 직전에 임대를 잃으면 비공개 버킷에 DB 행 없는 파일이 남는다(고아) —
            #   덮어쓰지 않는 새 위치라 다른 묶음을 해치지 않고, 정리 규칙이 생기면 그때 회수한다(docs).
            if is_jjeri:
                _assert_jjeri_lease(rpc, lease)
            stored = storage.put(f["path"], key, f["mime"])
            if is_jjeri:
                _assert_jjeri_lease(rpc, lease)
            reg = rpc("drinks_register_asset", {**lease, "asset": {
                "storage_key": stored, "sha256": sha256_file(f["path"]), "mime": f["mime"], "bytes": os.path.getsize(f["path"]),
                "width": f.get("width"), "height": f.get("height"), "duration_ms": f.get("duration_ms"),
                # rights 는 DB 허용 목록(generated_local/paid/licensed/own) 안에서만 — 카드뉴스 페이지도 우리가 로컬로 만든 것이다.
                "rights": "generated_paid" if generated else "generated_local",
                "provenance": {"renderer": job.get("renderer_version"), "images": _image_provenance(rendered.qa),
                               "spend_approval_id": job.get("spend_approval_id"),
                               "tts": tts if job["format"] == "video" else None, "brand": rendered.qa.get("brand"),
                               **({"rights": rendered.qa["rights"]} if is_jjeri else {})}}})
            assets.append({"asset_id": reg["asset_id"], "role": f["role"], "position": f["position"]})
        if is_jjeri:
            _assert_jjeri_lease(rpc, lease)
        for c in rendered.costs:
            rpc("drinks_record_cost", {**lease, "cost": c})
        return rpc("drinks_finish_render", {**lease, "outcome": "succeeded", "assets": assets, "qa": rendered.qa})
    except DbError as exc:
        if exc.code == "lease_lost":
            log.warning("drinks: 제작 작업 %s 임대를 잃어 결과를 저장하지 않습니다", job["job_id"])
            return {"status": "lease_lost"}
        # 묶음 규칙 위반 등 DB 가 거부한 것도 작업을 '렌더 중'에 남기지 않고 실패로 닫는다(검토 지적).
        try:
            return rpc("drinks_finish_render", {**lease, "outcome": "failed", "error_code": exc.code, "error_message": exc.message})
        except DbError:
            return {"status": "lease_lost"}
    except RenderError as exc:
        try:
            return rpc("drinks_finish_render", {**lease, "outcome": "failed", "error_code": exc.code, "error_message": exc.message})
        except DbError as finish:
            if finish.code != "lease_lost":
                raise
            return {"status": "lease_lost"}
    except Exception as exc:  # noqa: BLE001 — 어떤 예외도 작업을 running 에 남기지 않는다
        log.exception("drinks: 제작 작업 %s 예외", job["job_id"])
        try:
            return rpc("drinks_finish_render", {**lease, "outcome": "failed", "error_code": "worker_error",
                                                "error_message": f"워커 예외: {type(exc).__name__}"})
        except DbError:
            return {"status": "lease_lost"}
    finally:
        shutil.rmtree(work, ignore_errors=True)   # 이 작업의 임시 폴더만 지운다(저장소 파일은 건드리지 않는다)


def _assert_jjeri_lease(rpc: Rpc, lease: dict[str, Any]) -> None:
    heartbeat = rpc("drinks_heartbeat_render", lease) or {}
    if heartbeat.get("renderable") is not True or heartbeat.get("cancel_requested") is not False:
        raise RenderError("jjeri_render_canceled", "작업이 취소됐거나 승인 근거를 지금 쓸 수 없습니다")


def _image_provenance(qa: dict[str, Any]) -> str:
    """영상 장면 그림의 출처 표기. 산 그림이 있으면 그것이 우선(generated_paid), 카드 페이지만 썼으면 card_pages."""
    if qa.get("renderer") in ("jjeri_class", "jjeri_anatomy"):
        return "jjeri_svg"
    if qa.get("generated_scenes") or qa.get("generated_pages"):   # 영상 장면·사진형 카드 쪽의 산 그림
        return "generated_paid"
    if qa.get("card_page_scenes"):
        return "card_pages"
    return "local_stand_in_cards"


def attach_script_check(qa: dict[str, Any], rep: Optional[script_check.Report]) -> None:
    """무료 경로 대본 검사 결과를 qa 에 싣는다(검수 화면이 읽는다). 막힘도 작업을 실패시키지 않는다 — 경고 코드만 더한다."""
    warnings = qa.setdefault("warnings", [])
    if rep is None:
        warnings.append("script_check_error")
        return
    qa["script_check"] = rep.as_dict()
    if not rep.ok:
        warnings.append("script_check_blocked")
    if rep.warns:
        warnings.append("script_check_warned")


def run_queue(rpc: Rpc, storage: Storage, *, worker_id: str, tts: str = "gemini", max_jobs: int = 5, explainer_deps: Any = None) -> list[dict[str, Any]]:
    out = []
    for _ in range(max_jobs):
        got = rpc("drinks_start_render", {"worker_id": worker_id, "allow_jjeri_class": True, "allow_jjeri_anatomy": True}) or {}
        job = got.get("job")
        if not job:
            break
        log.info("drinks: 제작 %s 시작 (%s, %s)", job["job_id"], job["format"], job["topic"].get("title"))
        res = process_job(job, rpc, storage, tts=tts, explainer_deps=explainer_deps)
        log.info("drinks: 제작 %s → %s", job["job_id"], (res or {}).get("status"))
        out.append({"job_id": job["job_id"], **(res or {})})
    return out


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="주류 공장 제작 워커")
    ap.add_argument("--tts", default=config.DRINKS_TTS_PROVIDER, choices=["gemini", "placeholder"])
    args = ap.parse_args(argv)
    config.DRINKS_TTS_PROVIDER = args.tts   # 사진클레이 경로가 이 값을 본다 — CLI 선택을 한 곳에서 따르게
    res = run_queue(supabase_rpc(), Storage(), worker_id=config.WORKER_ID, tts=args.tts)
    bad = [r for r in res if r.get("status") in ("failed", "lease_lost")]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
