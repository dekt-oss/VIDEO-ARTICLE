import os, sys, re
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
sys.path.insert(0, os.getcwd())
from engine import config
D = "assets/productions/dashi-wari-dialogue"
EXPECT = "UCU9XJcPFQtGXZAENFOMS7QQ"
creds = Credentials(token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN_EN"], token_uri=config.YOUTUBE_TOKEN_URI,
                    client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
ch = yt.channels().list(part="snippet", mine=True).execute()["items"][0]
print("channel:", ch["id"], ch["snippet"]["title"])
if ch["id"] != EXPECT: sys.exit("STOP: token channel mismatch")
txt = open(f"{D}/설명란.txt", encoding="utf-8").read()
title = re.search(r"\[제목\]\n(.+)", txt).group(1).strip()
desc = re.search(r"\[설명 — 유튜브\]\n(.*?)\n\[설명 — 인스타", txt, re.S).group(1).strip()
print(title); print(desc)
if len(sys.argv) < 2 or sys.argv[1] != "--go": sys.exit("guard ok, dry run")
body = {"snippet": {"title": title, "description": desc, "categoryId": config.DRINKS_YT_CATEGORY_ID, "defaultLanguage": "ko", "defaultAudioLanguage": "ko"},
        "status": {"privacyStatus": "private", "publishAt": "2026-12-07T08:00:00Z", "selfDeclaredMadeForKids": False}}
req = yt.videos().insert(part="snippet,status", body=body,
                         media_body=MediaFileUpload(f"{D}/deliver/dashi_wari_dialogue_final.mp4", mimetype="video/mp4", chunksize=-1, resumable=True))
resp = None
while resp is None:
    _, resp = req.next_chunk()
vid = resp["id"]
print("uploaded:", vid, resp["status"]["privacyStatus"], resp["status"].get("publishAt"))
try:
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(f"{D}/assets/img/thumb_cover.jpg", mimetype="image/jpeg")).execute(); print("thumbnail set")
except Exception as e:
    print("thumbnail failed:", str(e)[:200])
print("url: https://youtube.com/shorts/" + vid)
