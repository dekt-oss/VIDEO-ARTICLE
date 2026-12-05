import os, re, time, httpx
D="assets/productions/dashi-wari-dialogue"
IG=os.environ["SOOLJJERIGO_IG_ID"]; TOK=os.environ["SOOLJJERIGO_FB_TOKEN"]
B="https://graph.facebook.com/v23.0"; H={"Authorization":"Bearer "+TOK}
txt=open(f"{D}/설명란.txt",encoding="utf-8").read()
cap=re.search(r"\[설명 — 인스타 릴스\]\n(.*)", txt, re.S).group(1).strip()
c=httpx.Client(timeout=120)
r=c.post(f"{B}/{IG}/media",headers=H,data={"media_type":"REELS","upload_type":"resumable","caption":cap,"share_to_feed":"true","thumb_offset":"200"})
j=r.json(); print("container", r.status_code, j.get("id"), (j.get("error") or {}).get("message"))
cid=j["id"]; uri=j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v23.0/{cid}"
data=open(f"{D}/deliver/dashi_wari_dialogue_final.mp4","rb").read()
u=c.post(uri,headers={"Authorization":"OAuth "+TOK,"offset":"0","file_size":str(len(data)),"Content-Type":"application/octet-stream"},content=data)
print("upload", u.status_code, u.text[:200])
for i in range(60):
    st=c.get(f"{B}/{cid}",headers=H,params={"fields":"status_code,status"}).json()
    if st.get("status_code") in ("FINISHED","ERROR","EXPIRED"): break
    time.sleep(5)
print("status", st, "creation_id", cid)
