"""유튜브 쇼츠 업로드(술째리고 채널) — 다시와리 편 yt_upload.py 를 이 편에 맞춘 것. 저장소 루트에서:
    python assets/productions/sake-meika-ep02-aramasa/tools/yt_upload.py          # 채널 확인 + 제목·설명 미리보기(올리지 않음)
    python assets/productions/sake-meika-ep02-aramasa/tools/yt_upload.py --go     # 예약 업로드: 2026-12-10 18:00 KST 공개(운영자 2026-12-09 지시)
필요 환경변수: YOUTUBE_REFRESH_TOKEN_EN · YOUTUBE_CLIENT_ID · YOUTUBE_CLIENT_SECRET (클라우드 세션 비밀값)."""
import os, sys, re
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
sys.path.insert(0, os.getcwd())
from engine import config
D = "assets/productions/sake-meika-ep02-aramasa"
EXPECT = "UCU9XJcPFQtGXZAENFOMS7QQ"   # 술째리고 채널
creds = Credentials(token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN_EN"], token_uri=config.YOUTUBE_TOKEN_URI,
                    client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
ch = yt.channels().list(part="snippet", mine=True).execute()["items"][0]
print("channel:", ch["id"], ch["snippet"]["title"])
if ch["id"] != EXPECT:
    sys.exit("STOP: token channel mismatch")
txt = open(f"{D}/유튜브_설명란.txt", encoding="utf-8").read()
title = re.search(r"\[제목\][^\n]*\n(.+)", txt).group(1).strip()
desc = re.search(r"\[설명\]\n(.*?)\n\[설정 메모\]", txt, re.S).group(1).strip()
print(title); print(desc)
if os.path.exists(f"{D}/deliver/youtube_id.txt"):
    sys.exit("STOP: 이미 올렸다(deliver/youtube_id.txt) — 두 번 올리지 않는다")
if len(sys.argv) < 2 or sys.argv[1] != "--go":
    sys.exit("guard ok, dry run")
body = {"snippet": {"title": title, "description": desc, "categoryId": config.DRINKS_YT_CATEGORY_ID, "defaultLanguage": "ko", "defaultAudioLanguage": "ko"},
        "status": {"privacyStatus": "private", "publishAt": "2026-12-10T09:00:00Z", "selfDeclaredMadeForKids": False}}   # = 12/10 18:00 KST
req = yt.videos().insert(part="snippet,status", body=body,
                         media_body=MediaFileUpload(f"{D}/deliver/aramasa_ep02.mp4", mimetype="video/mp4", chunksize=-1, resumable=True))
resp = None
while resp is None:
    _, resp = req.next_chunk()
vid = resp["id"]
open(f"{D}/deliver/youtube_id.txt", "w").write(vid + "\n")
print("uploaded:", vid, resp["status"]["privacyStatus"], resp["status"].get("publishAt"))
try:
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(f"{D}/deliver/thumbnail.jpg", mimetype="image/jpeg")).execute(); print("thumbnail set")
except Exception as e:
    print("thumbnail failed:", str(e)[:200])
print("url: https://youtube.com/shorts/" + vid)
