"""인스타 릴스 게시: python assets/productions/dashi-wari-dialogue/tools/ig_publish.py <creation_id> (저장소 루트에서)."""
import os, sys, httpx
IG = os.environ["SOOLJJERIGO_IG_ID"]; H = {"Authorization": "Bearer " + os.environ["SOOLJJERIGO_FB_TOKEN"]}
B = "https://graph.facebook.com/v23.0"; cid = sys.argv[1]
c = httpx.Client(timeout=120)
print("status", c.get(f"{B}/{cid}", headers=H, params={"fields": "status_code"}).json())
r = c.post(f"{B}/{IG}/media_publish", headers=H, data={"creation_id": cid}); print("publish", r.status_code, r.text[:300])
mid = r.json().get("id")
if mid: print("permalink", c.get(f"{B}/{mid}", headers=H, params={"fields": "permalink"}).json().get("permalink"))
