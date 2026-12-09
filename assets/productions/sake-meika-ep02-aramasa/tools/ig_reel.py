"""인스타 릴스 바로 게시(술째리고) — 다시와리 편 ig_stage.py + ig_publish.py 를 한 번에. 저장소 루트에서:
    python assets/productions/sake-meika-ep02-aramasa/tools/ig_reel.py --go
필요 환경변수: SOOLJJERIGO_IG_ID · SOOLJJERIGO_FB_TOKEN (클라우드 세션 비밀값). 이미 게시했으면(deliver/ig_media_id.txt) 멈춘다."""
import os, sys, time, httpx
D = "assets/productions/sake-meika-ep02-aramasa"
if os.path.exists(f"{D}/deliver/ig_media_id.txt"):
    sys.exit("STOP: 이미 게시했다(deliver/ig_media_id.txt)")
IG = os.environ["SOOLJJERIGO_IG_ID"]; TOK = os.environ["SOOLJJERIGO_FB_TOKEN"]
B = "https://graph.facebook.com/v23.0"; H = {"Authorization": "Bearer " + TOK}
cap = open(f"{D}/릴스_설명란.txt", encoding="utf-8").read().strip()
print(cap[:200], "…", len(cap), "자")
if len(sys.argv) < 2 or sys.argv[1] != "--go":
    sys.exit("guard ok, dry run")
c = httpx.Client(timeout=120)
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
print("status", st)
if st.get("status_code") != "FINISHED":
    sys.exit("STOP: 컨테이너가 FINISHED 가 아니다 — 게시하지 않음")
r = c.post(f"{B}/{IG}/media_publish", headers=H, data={"creation_id": cid}); print("publish", r.status_code, r.text[:300])
mid = r.json().get("id")
if mid:
    open(f"{D}/deliver/ig_media_id.txt", "w").write(mid + "\n")
    print("permalink", c.get(f"{B}/{mid}", headers=H, params={"fields": "permalink"}).json().get("permalink"))
