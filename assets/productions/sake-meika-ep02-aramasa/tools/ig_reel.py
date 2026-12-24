"""인스타 릴스 게시(술째리고) — 다시와리 편 ig_stage.py + ig_publish.py. 저장소 루트에서:
    python assets/productions/sake-meika-ep02-aramasa/tools/ig_reel.py --stage                 # 컨테이너 생성·업로드(FINISHED 확인)
    python assets/productions/sake-meika-ep02-aramasa/tools/ig_reel.py --publish <creation_id>   # 예약 시각(2026-12-10 18:00 KST)에 게시
API 에 예약 게시가 없어, 컨테이너를 미리 만들고(24시간 안에) 그 시각에 --publish 로 올린다(하이볼 편과 같은 방식).
필요 환경변수: SOOLJJERIGO_IG_ID · SOOLJJERIGO_FB_TOKEN. 이미 게시했으면(deliver/ig_media_id.txt) 멈춘다."""
import os, sys, time, httpx

D = "assets/productions/sake-meika-ep02-aramasa"
if os.path.exists(f"{D}/deliver/ig_media_id.txt"):
    sys.exit("STOP: 이미 게시했다(deliver/ig_media_id.txt)")
TOK = os.environ["SOOLJJERIGO_FB_TOKEN"]
B = "https://graph.facebook.com/v23.0"; H = {"Authorization": "Bearer " + TOK}
c = httpx.Client(timeout=120)


def ig_account():
    """SOOLJJERIGO_IG_ID 가 없으면 토큰으로 찾는다(페이지 토큰 /me, 사용자 토큰 /me/accounts). 사용자명이 sooljjerigo 가 아니면 멈춘다."""
    if os.environ.get("SOOLJJERIGO_IG_ID"):
        return os.environ["SOOLJJERIGO_IG_ID"]
    f = {"fields": "instagram_business_account{id,username}"}
    cands = [c.get(f"{B}/me", headers=H, params=f).json()] + c.get(f"{B}/me/accounts", headers=H, params=f).json().get("data", [])
    for x in cands:
        a = x.get("instagram_business_account") or {}
        if a.get("username") == "sooljjerigo":
            print("ig account", a["id"], a["username"]); return a["id"]
    sys.exit("STOP: 토큰에서 sooljjerigo 인스타 계정을 못 찾음")


IG = ig_account()


def stage():
    if os.path.exists(f"{D}/deliver/ig_container.txt"):
        sys.exit("STOP: 컨테이너가 이미 있다(deliver/ig_container.txt) — 두 번 만들지 않는다")
    cap = open(f"{D}/릴스_설명란.txt", encoding="utf-8").read().strip()
    r = c.post(f"{B}/{IG}/media", headers=H, data={"media_type": "REELS", "upload_type": "resumable", "caption": cap, "share_to_feed": "true"})
    j = r.json(); print("container", r.status_code, j.get("id"), (j.get("error") or {}).get("message"))
    cid = j["id"]; uri = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v23.0/{cid}"
    open(f"{D}/deliver/ig_container.txt", "w").write(cid + "\n")
    data = open(f"{D}/deliver/aramasa_ep02.mp4", "rb").read()
    u = c.post(uri, headers={"Authorization": "OAuth " + TOK, "offset": "0", "file_size": str(len(data)), "Content-Type": "application/octet-stream"}, content=data)
    print("upload", u.status_code, u.text[:200])
    for _ in range(60):
        st = c.get(f"{B}/{cid}", headers=H, params={"fields": "status_code,status"}).json()
        if st.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
            break
        time.sleep(5)
    print("status", st, "creation_id", cid)


def publish(cid):
    print("status", c.get(f"{B}/{cid}", headers=H, params={"fields": "status_code"}).json())
    r = c.post(f"{B}/{IG}/media_publish", headers=H, data={"creation_id": cid}); print("publish", r.status_code, r.text[:300])
    mid = r.json().get("id")
    if mid:
        open(f"{D}/deliver/ig_media_id.txt", "w").write(mid + "\n")
        print("permalink", c.get(f"{B}/{mid}", headers=H, params={"fields": "permalink"}).json().get("permalink"))


if len(sys.argv) > 1 and sys.argv[1] == "--stage":
    stage()
elif len(sys.argv) > 2 and sys.argv[1] == "--publish":
    publish(sys.argv[2])
else:
    sys.exit(__doc__)
