"""움직이는 카드뉴스(영상 장 캐러셀)를 인스타에 바로 게시한다 — 로컬 실행, 운영자 지시 2026-12-02.

    python -m scripts.ig_carousel_post drinks <폴더> <캡션.txt>          # 점검만(계정·파일·캡션)
    python -m scripts.ig_carousel_post drinks <폴더> <캡션.txt> --yes    # 실제 공개 게시

- 폴더의 01.mp4 ~ NN.mp4(없으면 같은 번호 .jpg)를 순서대로 캐러셀 장으로 쓴다(2~10장).
- 인스타가 가져갈 https 주소가 필요해 renders 버킷에 잠깐 올리고, 끝나면(성공·실패 모두) 지운다.
- 토큰은 로컬 .env(술째리고 SOOLJJERIGO_IG_TOKEN — 인스타 로그인 / 하루지식하나 HARU_IG_TOKEN — 페이스북 로그인).
- 게시는 기존 공급자(engine/providers/instagram.GraphInstagram)를 그대로 쓴다. 공식 API 는 게시물 삭제를 지원하지 않는다.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from engine import config, db
from engine.providers.instagram import GraphInstagram, PublishError, PublishTimeout

ACCOUNTS = {
    "drinks": {"connection": "instagram_login", "credential_ref": "SOOLJJERIGO_IG_TOKEN",
               "external_account_id": config.DRINKS_IG_USER_ID},
    "haru": {"connection": "facebook_login", "credential_ref": "HARU_IG_TOKEN",
             "external_account_id": os.getenv("HARU_IG_USER_ID", "17841441581024224")},
}
ITEMS_MIN, ITEMS_MAX = 2, 10   # 인스타 캐러셀 장수 상한(캡션 한도는 config.DRINKS_CAPTION_LIMITS)
WAIT_SEC = 600                                    # 영상 장 처리 대기 상한(장마다 아니라 전체)
THROTTLE_SEC = 60                                 # 호출 한도(코드 4) 뒤 쉬는 시간
POLL_SEC = 15                                     # 상태 조회 간격 — 5초는 8장 동시 대기에서 호출 한도(코드 4)에 걸렸다(2026-12-03)


def pick_items(folder: Path) -> list[Path]:
    """01, 02, … 번호 순서로 mp4 를 고르고, 없으면 같은 번호 jpg."""
    items = []
    for n in range(1, ITEMS_MAX + 1):
        f = next((folder / f"{n:02d}{ext}" for ext in (".mp4", ".jpg") if (folder / f"{n:02d}{ext}").exists()), None)
        if f is None:
            break
        items.append(f)
    if not ITEMS_MIN <= len(items) <= ITEMS_MAX:
        raise SystemExit(f"캐러셀은 {ITEMS_MIN}~{ITEMS_MAX}장 — 찾은 장수 {len(items)}")
    return items


def with_silent_audio(src: Path, dst: str) -> None:
    """소리 트랙이 없는 mp4 에만 무음 48kHz 트랙을 붙인다(영상은 복사). 소리가 있으면 그대로 복사한다.
    shortcut: 소리 없는 mp4 를 인스타가 거부하는 사례를 피하려는 예방, 무음 트랙 없이도 통하는 게 확인되면 빼도 된다."""
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                            str(src)], capture_output=True, text=True, check=True)
    if probe.stdout.strip():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-c", "copy", "-movflags", "+faststart", dst], check=True)
        return
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-shortest",
                    "-movflags", "+faststart", dst], check=True)


def wait_finished(ig, acc: dict, cids: list[str]) -> None:
    """컨테이너가 전부 FINISHED 가 될 때까지 기다린다. 상태 조회는 읽기 전용이라 호출 한도(코드 4)에 걸리면
    1분 쉬고 다시 묻는다 — 술째리고(인스타 로그인)에서 부모 컨테이너 조회가 두 번 코드 4 로 거부됐다(2026-12-03)."""
    deadline = time.time() + WAIT_SEC
    pending = list(cids)
    while pending:
        try:
            st = {c: ig.container_status(acc, c) for c in pending}
        except PublishError as exc:
            if exc.provider_code != "4" or time.time() > deadline:
                raise
            print(f"  상태 조회가 호출 한도에 걸림({exc.message}) — {THROTTLE_SEC}초 쉬고 다시 묻습니다")
            time.sleep(THROTTLE_SEC)
            continue
        bad = {c: s for c, s in st.items() if s not in ("IN_PROGRESS", "FINISHED")}
        if bad:
            raise RuntimeError(f"인스타가 장을 거부했습니다: {bad}")
        pending = [c for c, s in st.items() if s != "FINISHED"]
        if pending and time.time() > deadline:
            raise TimeoutError(f"인스타 영상 처리가 {WAIT_SEC}초 안에 끝나지 않았습니다({len(pending)}장 남음)")
        if pending:
            time.sleep(POLL_SEC)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("account", choices=sorted(ACCOUNTS))
    ap.add_argument("folder")
    ap.add_argument("caption")
    ap.add_argument("--yes", action="store_true", help="실제로 공개 게시한다")
    a = ap.parse_args()

    acc = ACCOUNTS[a.account]
    caption = Path(a.caption).read_text(encoding="utf-8").strip()
    lim = config.DRINKS_CAPTION_LIMITS
    if not 0 < len(caption) <= lim["max_chars"] or caption.count("#") > lim["max_hashtags"]:
        raise SystemExit(f"캡션 {len(caption)}자·해시태그 {caption.count('#')}개 — 한도 {lim['max_chars']}자·{lim['max_hashtags']}개")
    items = pick_items(Path(a.folder))
    ig = GraphInstagram()
    print("계정:", ig.verify(acc).get("username"))
    print(f"장수 {len(items)}: {', '.join(p.name for p in items)} / 캡션 {len(caption)}자, 해시태그 {caption.count('#')}개")
    if not a.yes:
        print("점검만 했습니다. 게시하려면 --yes")
        return 0

    work = tempfile.mkdtemp(prefix="ig_carousel_")
    stem = f"ig_carousel/tmp/{uuid.uuid4().hex}"
    keys: list[str] = []
    try:
        children = []
        for p in items:
            key = f"{stem}/{p.name}"
            if p.suffix == ".mp4":
                local = os.path.join(work, p.name)
                with_silent_audio(p, local)
                url = db.upload_render(local, key)
                kind = "video"
            else:
                url = db.upload_render(str(p), key, content_type="image/jpeg")
                kind = "image"
            keys.append(key)
            children.append(ig.create_container(acc, kind=kind, url=url))
        print("장 컨테이너", len(children), "개 — 처리 대기")
        wait_finished(ig, acc, children)          # 자식이 전부 FINISHED 가 된 뒤에만 부모를 만든다
        parent = ig.create_container(acc, kind="carousel", children=children, caption=caption)
        wait_finished(ig, acc, [parent])
        # ★ 여기부터는 게시됐을 수 있다. 공식 API 는 삭제가 안 되므로 '실패처럼 보여 다시 돌리는' 일을 막는다.
        try:
            media_id = ig.publish(acc, parent)
        except PublishTimeout as exc:
            print(f"⚠ 게시 응답을 못 받았습니다({exc.code}) — 게시됐을 수 있습니다. 계정에서 먼저 확인하고, 다시 실행하지 마세요.")
            return 2
        print("게시됨 media_id:", media_id)
        try:
            print("게시 완료:", ig.media(acc, media_id).permalink)
        except PublishError as exc:
            print(f"게시는 됐습니다. 링크 조회만 실패했습니다({exc.code}) — 다시 실행하지 마세요.")
    finally:
        if keys:
            try:
                db.client().storage.from_("renders").remove(keys)   # 임시 사본은 남기지 않는다
            except Exception as exc:  # noqa: BLE001 — 정리 실패가 게시 결과 출력을 덮지 않게
                print(f"임시 파일 정리 실패(renders/{stem}): {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
