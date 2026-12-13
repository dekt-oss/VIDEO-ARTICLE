"""술째리고 손작업 편 업로드(유튜브 쇼츠 + 인스타 릴스) — 실행 환경을 보고 키를 찾아 그에 맞게 올린다.

    python -m scripts.drinks_manual_upload <제작폴더> [--at "2026-12-10 18:00"] [--only yt|ig] [--go]
    python -m scripts.drinks_manual_upload <제작폴더> --ig-publish      # 미리 올려 둔 릴스를 지금 게시(예약 시각에)

키 찾기(운영자 2026-12-09 "환경을 보고 키가 있을 곳과 방법을 확인해서 진행"):
  ① 셸 환경변수 — 클라우드 세션·GitHub Actions 는 여기 있다.
  ② 프로젝트 .env — 작업 폴더에서 위로 올라가며(git worktree 면 원본 저장소 폴더까지), 그리고 git 원본 저장소 루트.
     값은 화면·로그에 내지 않는다. 이미 있는 환경변수는 덮지 않는다.
  ③ 둘 다 없으면 멈추고 GitHub Actions 경로를 안내한다(비밀값으로 도는 일회용 워크플로, 선례 aramasa-ep02-upload.yml).
제작폴더 규약: deliver/*.mp4 하나, deliver/thumbnail.jpg(없으면 assets/img/thumb_cover.jpg), 설명란은
  유튜브_설명란.txt([제목]·[설명]·[설정 메모]) + 릴스_설명란.txt, 또는 설명란.txt([제목]·[설명 — 유튜브]·[설명 — 인스타 릴스]).
예약: 유튜브는 비공개 + publishAt. 인스타는 API 에 예약이 없어 --at 이 미래면 컨테이너만 만들고(24시간 안에 게시해야 함)
  그 시각에 --ig-publish 를 부른다(GitHub Actions 경로는 그 시각까지 기다렸다가 부른다).
중복 방지: deliver/youtube_id.txt · ig_container.txt · ig_media_id.txt 가 있으면 그 단계는 건너뛴다.
--go 가 없으면 키 출처·채널·계정·제목만 확인하고 아무것도 올리지 않는다."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
KST = dt.timezone(dt.timedelta(hours=9))
YT_KEYS = ("YOUTUBE_REFRESH_TOKEN_EN", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET")
IG_KEYS = ("SOOLJJERIGO_FB_TOKEN",)
YT_CHANNEL = "UCU9XJcPFQtGXZAENFOMS7QQ"   # 술째리고
IG_USERNAME = "sooljjerigo"
GRAPH = "https://graph.facebook.com/v23.0"


def dotenv_candidates() -> list[Path]:
    out = [p / ".env" for p in [ROOT, *ROOT.parents]]
    try:   # git worktree 면 원본 저장소 루트(.git 공용 폴더의 부모)
        common = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if common:
            out.append((ROOT / common).resolve().parent / ".env")
    except OSError:
        pass
    seen, uniq = set(), []
    for p in out:
        if p not in seen and p.exists():
            seen.add(p); uniq.append(p)
    return uniq


def find_keys(need: tuple[str, ...]) -> str | None:
    """need 가 모두 채워지면 출처 설명을, 아니면 None. 값은 내지 않는다."""
    if all(os.environ.get(k) for k in need):
        return "셸 환경변수"
    from dotenv import dotenv_values
    for p in dotenv_candidates():
        vals = dotenv_values(p)
        got = [k for k in need if vals.get(k)]
        for k in got:
            os.environ.setdefault(k, vals[k])
        if all(os.environ.get(k) for k in need):
            return f".env ({p})"
    return None


def captions(d: Path) -> tuple[str, str, str]:
    """(유튜브 제목, 유튜브 설명, 인스타 캡션)"""
    yt, ig, one = d / "유튜브_설명란.txt", d / "릴스_설명란.txt", d / "설명란.txt"
    if yt.exists() and ig.exists():
        t = yt.read_text(encoding="utf-8")
        title = re.search(r"\[제목\][^\n]*\n(.+)", t).group(1).strip()
        desc = re.search(r"\[설명\]\n(.*?)(?:\n\[설정 메모\]|\Z)", t, re.S).group(1).strip()
        return title, desc, ig.read_text(encoding="utf-8").strip()
    t = one.read_text(encoding="utf-8")
    title = re.search(r"\[제목\]\n(.+)", t).group(1).strip()
    desc = re.search(r"\[설명 — 유튜브\]\n(.*?)\n\[설명 — 인스타", t, re.S).group(1).strip()
    cap = re.search(r"\[설명 — 인스타 릴스\]\n(.*)", t, re.S).group(1).strip()
    return title, desc, cap


def media(d: Path) -> tuple[Path, Path | None]:
    vids = sorted((d / "deliver").glob("*.mp4"))
    if len(vids) != 1:
        sys.exit(f"STOP: deliver/ 에 mp4 가 하나여야 한다 — {[v.name for v in vids]}")
    thumb = next((p for p in (d / "deliver" / "thumbnail.jpg", d / "assets" / "img" / "thumb_cover.jpg") if p.exists()), None)
    return vids[0], thumb


def youtube(d: Path, at: dt.datetime | None, go: bool) -> None:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from engine import config
    rec = d / "deliver" / "youtube_id.txt"
    creds = Credentials(token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN_EN"], token_uri=config.YOUTUBE_TOKEN_URI,
                        client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ch = yt.channels().list(part="snippet", mine=True).execute()["items"][0]
    print("유튜브 채널:", ch["id"], ch["snippet"]["title"])
    if ch["id"] != YT_CHANNEL:
        sys.exit("STOP: 토큰의 채널이 술째리고가 아니다")
    title, desc, _ = captions(d)
    vid_path, thumb = media(d)
    print("제목:", title, "| 영상:", vid_path.name, "| 썸네일:", thumb.name if thumb else "없음",
          "| 공개:", at.astimezone(KST).strftime("%Y-%m-%d %H:%M KST 예약") if at else "바로 공개")
    if rec.exists():
        print("유튜브: 이미 올렸다 —", rec.read_text().strip()); return
    if not go:
        return
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    if at:
        status = {"privacyStatus": "private", "publishAt": at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "selfDeclaredMadeForKids": False}
    body = {"snippet": {"title": title, "description": desc, "categoryId": config.DRINKS_YT_CATEGORY_ID,
                        "defaultLanguage": "ko", "defaultAudioLanguage": "ko"}, "status": status}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(vid_path), mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    rec.write_text(vid + "\n")
    print("유튜브 업로드:", vid, resp["status"]["privacyStatus"], resp["status"].get("publishAt", ""))
    if thumb:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute(); print("썸네일 적용")
        except Exception as e:   # 썸네일 실패는 업로드를 되돌리지 않는다
            print("썸네일 실패:", str(e)[:200])
    print("https://youtube.com/shorts/" + vid)


def ig_client():
    import httpx
    tok = os.environ["SOOLJJERIGO_FB_TOKEN"]
    c = httpx.Client(timeout=120, headers={"Authorization": "Bearer " + tok})
    f = {"fields": "instagram_business_account{id,username}"}
    cands = [c.get(f"{GRAPH}/me", params=f).json()] + c.get(f"{GRAPH}/me/accounts", params=f).json().get("data", [])
    for x in cands:
        a = x.get("instagram_business_account") or {}
        if a.get("username") == IG_USERNAME:
            print("인스타 계정:", a["id"], a["username"])
            return c, a["id"], tok
    sys.exit(f"STOP: 토큰에서 {IG_USERNAME} 인스타 계정을 못 찾음")


def ig_stage(d: Path, go: bool) -> None:
    rec = d / "deliver" / "ig_container.txt"
    if (d / "deliver" / "ig_media_id.txt").exists():
        print("인스타: 이미 게시했다"); return
    c, ig, tok = ig_client()
    _, _, cap = captions(d)
    vid_path, _ = media(d)
    print("릴스 캡션", len(cap), "자 | 영상:", vid_path.name)
    if rec.exists():
        print("인스타: 컨테이너가 이미 있다 —", rec.read_text().strip()); return
    if not go:
        return
    r = c.post(f"{GRAPH}/{ig}/media", data={"media_type": "REELS", "upload_type": "resumable", "caption": cap, "share_to_feed": "true"})
    j = r.json()
    if "id" not in j:
        sys.exit(f"STOP: 컨테이너 생성 실패 {r.status_code} {(j.get('error') or {}).get('message')}")
    cid = j["id"]; rec.write_text(cid + "\n")
    data = vid_path.read_bytes()
    u = c.post(j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v23.0/{cid}",
               headers={"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(len(data)), "Content-Type": "application/octet-stream"}, content=data)
    print("릴스 업로드", u.status_code, "" if u.status_code == 200 else u.text[:300])   # 사케 오픈 편: 첫 전송 400(본문 미기록), 같은 컨테이너 재전송 200
    st = {}
    for _ in range(60):
        st = c.get(f"{GRAPH}/{cid}", params={"fields": "status_code"}).json()
        if st.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
            break
        time.sleep(5)
    print("릴스 컨테이너", cid, st.get("status_code"))
    if st.get("status_code") != "FINISHED":
        sys.exit("STOP: 컨테이너가 FINISHED 가 아니다")


def ig_publish(d: Path) -> None:
    rec, out = d / "deliver" / "ig_container.txt", d / "deliver" / "ig_media_id.txt"
    if out.exists():
        print("인스타: 이미 게시했다 —", out.read_text().strip()); return
    if not rec.exists():
        sys.exit("STOP: 컨테이너 기록(deliver/ig_container.txt)이 없다 — 먼저 올려 둬야 한다")
    c, ig, _ = ig_client()
    cid = rec.read_text().strip()
    r = c.post(f"{GRAPH}/{ig}/media_publish", data={"creation_id": cid})
    mid = r.json().get("id")
    if not mid:
        sys.exit(f"STOP: 게시 실패 {r.status_code} {r.text[:300]}")
    out.write_text(mid + "\n")
    print("인스타 게시:", mid, c.get(f"{GRAPH}/{mid}", params={"fields": "permalink"}).json().get("permalink"))


def parse_at(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=KST)   # 시간대가 없으면 한국 시각


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir"); ap.add_argument("--at"); ap.add_argument("--only", choices=["yt", "ig"])
    ap.add_argument("--go", action="store_true"); ap.add_argument("--ig-publish", action="store_true")
    a = ap.parse_args(argv)
    d = Path(a.dir).resolve()
    at = parse_at(a.at)
    if at and at <= dt.datetime.now(dt.timezone.utc):
        sys.exit("STOP: --at 이 이미 지났다")
    do_yt = a.only != "ig" and not a.ig_publish
    do_ig = a.only != "yt"
    for on, keys, name in ((do_yt, YT_KEYS, "유튜브"), (do_ig, IG_KEYS, "인스타")):
        if not on:
            continue
        src = find_keys(keys)
        if not src:
            # shortcut: 키가 없으면 GitHub 비밀값으로 도는 일회용 워크플로를 만든다(선례 aramasa-ep02-upload.yml) — 자주 쓰면 공용 워크플로로
            sys.exit(f"STOP: {name} 키({', '.join(keys)})를 셸 환경변수·.env 어디서도 못 찾음 — "
                     f"GitHub Actions 로 돌린다(선례 .github/workflows/aramasa-ep02-upload.yml)")
        print(f"{name} 키 출처: {src}")
    if a.ig_publish:
        ig_publish(d); return
    if do_yt:
        youtube(d, at, a.go)
    if do_ig:
        ig_stage(d, a.go)
        if a.go and not at:
            ig_publish(d)
        elif a.go:
            print(f"인스타: {at.astimezone(KST):%Y-%m-%d %H:%M} KST 에 --ig-publish 로 게시해야 한다(컨테이너는 24시간 안에 써야 함)")


if __name__ == "__main__":
    main()
