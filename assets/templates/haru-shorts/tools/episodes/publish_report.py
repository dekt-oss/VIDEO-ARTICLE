"""하루지식하나 리포트 쇼츠 예약 발행 — 운영자 지시 2026-12-05.
  r3 「우주 AI 데이터센터」 → 2026-12-06 12:00 KST, r4 「유조선 운임 4.5배」 → 2026-12-06 18:00 KST (유튜브·인스타 각각)

python publish_report.py r3 yt   # 지금: 유튜브에 '예약 공개'로 업로드(올릴 때 publishAt 지정) + 인스타용 mp4 를 저장소에
python publish_report.py r3 ig   # 예약 시각에 윈도우 작업 스케줄러가 실행: 인스타 릴스 게시(딱 한 번)

유튜브: 업로드 권한(youtube.upload)만 있는 토큰이라 **올린 뒤 설정을 바꿀 수 없다**(videos.update 403).
  그래서 예약 시각은 업로드 요청(videos.insert) 본문에 같이 싣는다 — engine.providers.youtube.upload_video 에는
  publishAt 인자가 없어 같은 채널 가드·요청을 여기서 직접 부른다.
인스타: API 에 예약 게시가 없다 → 작업 스케줄러가 그 시각에 ig 단계를 부른다. 게시물은 API 로 못 지우므로
  시도 표시를 먼저 적고 한 번만 부른다(실패해도 재시도 안 함).
결과: shorts/<key>_publish.json — 같은 단계는 다시 돌려도 건너뛴다.
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[4]
MAIN_ENV = WT.parents[2] / ".env"
HARU_CHANNEL_ID = "UCHKqm3lkVYkS1xwGjF1M9ug"   # 하루지식하나(R1 업로드 응답에서 확인한 값)
DISCLAIMER = ("⚠️ 리포트 내용을 쉽게 풀어 소개한 것으로, 특정 종목·업종의 매수·매도 권유가 아닙니다. "
              "투자 판단과 책임은 본인에게 있습니다.\n\n매일 리포트 하나, 쉽게 풀어 드립니다. 좋아요와 팔로우 부탁드려요!")

EPISODES = {
    "r3": dict(
        mp4="r3_space_dc.mp4", storage="manual/haru_report_space_dc.mp4",
        publish_at="2026-12-06T03:00:00Z",   # = 12:00 KST
        title="하늘에 서울만 한 AI 데이터센터가 뜬다 #shorts",
        tags=["우주데이터센터", "엔비디아", "스페이스X", "증권사리포트", "하루지식하나"],
        desc=f"""엔비디아와 스페이스X가 우주용 AI 서버를 공개했습니다. AI 위성 100만 기가 다 올라가면 어떤 모습일지, 증권사 리포트로 쉽게 풀었습니다.

📌 이 영상에서 다루는 것
- 미국, AI 위성 100만 기 배치 승인(2040년까지)
- 엔비디아 × 스페이스X 우주용 AI 서버랙 '카이버 갤럭시' — GPU 72개, 부피 약 1/3
- 위성 하나 날개폭 70m, 위성마다 150kW 태양광
- 상상 계산(채널 계산): 100만 기면 전력 150GW(원전 약 150기 분량), 태양광 패널 약 600㎢(서울 면적 수준)
- 우주 태양광은 같은 패널로 땅보다 약 5배 발전(스페이스X 측 주장, 보도)
- 비용: 같은 1GW 기준 지금은 우주가 땅보다 약 3배 비쌈(우드맥켄지 추정)
- 데이터 전송: 위성 간 레이저 → 스타링크 위성망 → 땅의 기지국
- 일정: 2027년 4분기 첫 발사, 2035년 10만 기, 2038년 50만 기, 2040년 100만 기

📄 출처
유진투자증권 우주 정의훈, 「엔비디아, 스페이스X와 우주 AI 서버랙 공개」(2026.12.04)
리포트 밖 자료: 우드맥켄지 우주 데이터센터 비용 추정(2026.06), 스페이스X 상장 서류·머스크 발언 보도(2026)
배경 이미지는 AI 생성 예상 이미지입니다.

{DISCLAIMER}

#우주데이터센터 #엔비디아 #스페이스X #스타링크 #AI데이터센터 #태양광 #증권사리포트 #쇼츠 #하루지식하나"""),
    "r4": dict(
        mp4="r4_vlcc.mp4", storage="manual/haru_report_vlcc.mp4",
        publish_at="2026-12-06T09:00:00Z",   # = 18:00 KST
        title="호르무즈 공격에 유조선 운임 4.5배, 누가 돈 벌까? #shorts",
        tags=["유조선", "호르무즈", "해운", "증권사리포트", "하루지식하나"],
        desc=f"""호르무즈 해협에서 유조선 공격이 이어지며 초대형 유조선 운임이 석 달 만에 4.5배가 됐습니다. 누가 돈 벌고 누가 부담을 지는지, 증권사 리포트로 쉽게 풀었습니다.

📌 이 영상에서 다루는 것
- 초대형 유조선(VLCC) 하루 운임: 2026년 3분기 12.6만 달러 → 4분기 56.3만 달러, 석 달 만에 약 4.5배(1년 전보다 약 7.6배)
- 중형은 약 3.2배, 소형은 약 2.8배 — 초대형이 제일 크게 뛰었다
- 호르무즈 해협 유조선 피격: 10월 28건, 11월 20건, 전쟁 뒤 공격받은 초대형 유조선 29척
- 전 세계 초대형 유조선 1,000척 중 제대로 쓸 배 600척, 당장 빌릴 배 300척 안팎
- 해협 안에서만 도는 셔틀 유조선 50척 → 70척
- 리포트가 꼽은 수혜: 프론트라인, DHT 홀딩스, 국내 HMM(일부)
- 채널 해설(리포트 밖): 원유를 사 오는 정유·화학은 운송비 부담, 기름값엔 오를 압력. 노후·제재 선박이 22%라 조선엔 기회가 될 수 있음
- 전제: 공격이 계속되는 동안. 잠잠해지면 운임은 빠르게 내려올 수 있음

📄 출처
하나증권 운송 안도현, 「VLCC 피격과 운임 상승의 상관관계」(2026.12.03)
운임은 프론트라인 분기 평균 계약운임, 배수는 채널 계산. 배경 이미지는 AI 생성 예상 이미지입니다.

{DISCLAIMER}

#유조선 #호르무즈 #해운 #운임 #프론트라인 #HMM #조선 #정유 #증권사리포트 #쇼츠 #하루지식하나"""),
    "r7": dict(   # 대본 docs/scripts/haru_samsung_kospi27.json v4 — 운영자 지시 2026-12-13 "지금 업로드"
        mp4="r7_samsung_kospi27.mp4", storage="manual/haru_report_samsung_kospi27.mp4", thumb="r7_thumb.png",
        publish_at=None,   # 바로 공개
        title="내년 코스피 5,000~8,500? 앞은 낮고 뒤는 높다 #shorts",
        tags=["코스피전망", "2027증시", "삼성전자", "SK하이닉스", "증권사리포트", "하루지식하나"],
        desc=f"""삼성증권이 본 2027년 코스피는 5,000~8,500입니다. 왜 상반기는 낮고 하반기는 높다고 보는지, 증권사 리포트로 쉽게 풀었습니다.

📌 이 영상에서 다루는 것
- 2027년 코스피 전망: 상반기 5,000~7,000, 하반기 6,000~8,500
- 근거: 코스피200의 2028년 영업이익 추정치가 지수 고점 이후 27% 상향(1,227조원 → 1,563조원)
- 상반기 걱정: 2분기쯤 예정된 반도체 증설 물량
- 하반기 기대: 유가 기저 효과, 빅테크 투자 지속
- 과거 패턴: 2001년 이후 수익률이 마이너스였던 19개 반기 중 16번은 다음 해 같은 반기에 플러스(평균 12.1%)
- 리포트의 프리미엄 픽 10개와 목표주가(2026년 11월 17일 종가 기준)
- 변수: 전쟁 종료 지연, 정책 불확실성

📄 출처
삼성증권 글로벌투자전략 양일우, 「2027년 한국 주식시장 전망과 전략: 펀더멘털과 수급의 괴리 해소」(2026.11.30)
전망과 목표주가는 모두 리포트의 의견입니다. 배경 이미지는 AI 생성 이미지입니다.

{DISCLAIMER}

#코스피 #코스피전망 #2027년증시 #삼성전자 #SK하이닉스 #반도체 #삼성증권 #증권사리포트 #쇼츠 #하루지식하나"""),
    "r8": dict(   # 대본 docs/scripts/haru_samsung_hmc_robot.json v4 — 운영자 지시 2026-12-13 "내일 오후 5시"
        mp4="r8_samsung_hmc_robot.mp4", storage="manual/haru_report_samsung_hmc_robot.mp4", thumb="r8_thumb.png",
        publish_at="2026-12-14T08:00:00Z",   # = 17:00 KST
        title="현대차 로봇, 진짜 곧 나올까? 승부처는 '손' #shorts",
        tags=["현대차", "휴머노이드", "아틀라스", "현대모비스", "증권사리포트", "하루지식하나"],
        desc=f"""로봇 상용화 전망이 '10년 이상'에서 '1~3년 내'로 확 당겨졌습니다. 현대차그룹 로봇은 어디까지 왔고 무엇이 남았는지, 증권사 리포트로 쉽게 풀었습니다.

📌 이 영상에서 다루는 것
- 로봇 상용화 전망: '10년 이상 남았다' → '1~3년 내 가능'
- 현대차그룹 시간표(리포트 예상): 2027년 초 생산공장 착공, 2027년 말 아틀라스 1만 대 양산 채비, 2028년 이후 연 3만 대
- 오픈AI '아스트라'의 로봇 과제 성공률: 단순 80%, 힘 조절 48%, 두 손+힘 조절 0% (현대차 로봇의 점수가 아닙니다)
- 정해진 단순 작업은 사람 백업과 함께라면 2027년 상업 배치 가능
- 남은 숙제는 정교한 손: 새 로봇 손 자유도 13, 이전의 거의 두 배(개발은 현대모비스)
- 리포트가 꼽은 최대 수혜: 현대모비스, 현대오토에버
- 다만 올해 상반기 같은 주가 급등은 어려울 전망(업종 의견 NEUTRAL)

📄 출처
삼성증권 EV/모빌리티 임은영·문다빈, 「자동차: 현대차그룹 로봇, 기대와 경계 사이」(2026.12.03)
전망과 목표주가는 모두 리포트의 의견입니다. 배경 이미지는 AI 생성 이미지입니다.

{DISCLAIMER}

#현대차 #로봇 #휴머노이드 #아틀라스 #보스턴다이내믹스 #현대모비스 #현대오토에버 #삼성증권 #증권사리포트 #쇼츠 #하루지식하나"""),
    "r10": dict(   # 대본 docs/scripts/haru_ds_inheritance_pbr.json — 운영자 지시 2026-12-24 "오후 6시 업로드"
        mp4="r10_ds_inheritance.mp4", storage="manual/haru_report_ds_inheritance.mp4", thumb="r10_thumb.png",
        publish_at="2026-12-24T09:00:00Z",   # = 18:00 KST
        title="내 주식이 안 오른 이유, 회장님 상속세 때문? #shorts",
        tags=["주가누르기방지법", "상속세", "저PBR", "재벌", "증권사리포트", "하루지식하나"],
        desc=f"""주가가 낮으면 상속세도 적었습니다. 2028년부터는 이 계산법이 바뀝니다. '주가 누르기 방지법'을 증권사 리포트로 쉽게 풀었습니다.

📌 이 영상에서 다루는 것
- 여태까지: 주가가 낮으면 상속세도 적었다
- 이제는: 너무 싼 회사(PBR 0.8배 미만)는 순자산 기준으로 계산
- 리포트 예시: 상속세 540억원 → 1,440억원
- 예외도 있고, 세부 기준은 1월 발표 예상

※ PBR은 순자산에 비해 주가가 싼지 보는 값입니다. 금액은 이론상 예시이며, 모든 저평가 기업이 일부러 주가를 눌렀다는 뜻은 아닙니다.

📄 출처
DS투자증권 김수현·김수연, 「주가 누르기 방지법 - 어떤 그룹이 먼저 움직일까?」(2026.12.21)
배경 이미지는 AI 생성 이미지입니다.

{DISCLAIMER}

#주가누르기방지법 #상속세 #재벌 #저PBR #배당 #증권사리포트 #쇼츠 #하루지식하나"""),
}


def _env():
    for line in MAIN_ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.split(" #")[0].strip().strip('"'))
    sys.path.insert(0, str(WT))


class Run:
    def __init__(self, key):
        self.ep = EPISODES[key]
        self.mp4 = HERE / "shorts" / self.ep["mp4"]
        self.out = HERE / "shorts" / f"{key}_publish.json"
        self.res = json.loads(self.out.read_text(encoding="utf-8")) if self.out.exists() else {}

    def save(self):
        self.out.write_text(json.dumps(self.res, ensure_ascii=False, indent=1), encoding="utf-8")

    def yt(self):
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        from engine import config, db, youtube_channels as yc
        from engine.providers.youtube import _fit_tags
        r, ep = self.res, self.ep
        if "youtube" not in r or r["youtube"].get("publish_at") != ep["publish_at"]:
            if "youtube" in r:   # 예약 없이 올라간 옛 업로드 — 지울 권한이 없어 기록만 남긴다(스튜디오에서 삭제)
                r.setdefault("youtube_unscheduled", []).append(r.pop("youtube"))
            api = build("youtube", "v3", credentials=yc.load_credentials("report_ko"), cache_discovery=False)
            yc.assert_correct_channel(api, "report_ko")
            body = {"snippet": {"title": ep["title"], "description": ep["desc"], "tags": _fit_tags(ep["tags"]),
                                "categoryId": config.YOUTUBE_CATEGORY_ID},
                    "status": ({"privacyStatus": "private", "publishAt": ep["publish_at"]} if ep["publish_at"]
                               else {"privacyStatus": "public"}) | {"selfDeclaredMadeForKids": False}}
            req = api.videos().insert(part="snippet,status", body=body,
                                      media_body=MediaFileUpload(str(self.mp4), mimetype="video/mp4", chunksize=-1, resumable=True))
            resp = None
            while resp is None:
                _s, resp = req.next_chunk()
            st = resp.get("status") or {}
            r["youtube"] = {"video_id": resp["id"], "url": f"https://youtu.be/{resp['id']}",
                            "channel_id": (resp.get("snippet") or {}).get("channelId", ""),
                            "privacy": st.get("privacyStatus"), "publish_at": (st.get("publishAt") or "").replace(".000Z", "Z") or None}
            self.save()
            print("youtube", r["youtube"])
            assert r["youtube"]["channel_id"] == HARU_CHANNEL_ID, "하루지식하나가 아닌 채널에 올라감 — 스튜디오 확인"
            assert r["youtube"]["publish_at"] == ep["publish_at"], "예약 시각이 반영되지 않음 — 스튜디오 확인"
        if "video_url" not in r:
            r["video_url"] = db.upload_render(str(self.mp4), ep["storage"])
            self.save()
            print("storage", r["video_url"])
        if ep.get("thumb") and "thumbnail_set" not in r:
            api = build("youtube", "v3", credentials=yc.load_credentials("report_ko"), cache_discovery=False)
            try:   # 섬네일 실패가 업로드 결과를 되돌리지 않는다
                for wait in (60, 120, 240, 480, 0):   # 영상 처리 전에 부르면 쇼츠 세로 표지만 조용히 빠진다(2026-12-13 r7~r9) — 세로 크기가 응답에 올 때까지
                    res = api.thumbnails().set(videoId=r["youtube"]["video_id"],
                                               media_body=MediaFileUpload(str(HERE / "shorts" / ep["thumb"]), mimetype="image/png")).execute()
                    if "shortsAspectRatio" in res["items"][0]:
                        r["thumbnail_set"] = True
                        self.save()
                        break
                    time.sleep(wait)
                else:
                    print("thumbnail failed: 쇼츠 세로 표지가 안 붙음 — 나중에 같은 명령을 다시 실행")
            except Exception as exc:  # noqa: BLE001
                print("thumbnail failed", type(exc).__name__, str(exc)[:200])

    def ig(self):
        from engine.publish import post_instagram_reel, build_instagram_caption
        r = self.res
        if "instagram_attempted" in r:
            print("instagram already attempted — skip", r.get("instagram"))
            return
        r["instagram_attempted"] = datetime.now().isoformat(timespec="seconds")
        self.save()
        try:
            r["instagram"] = post_instagram_reel(r["video_url"], build_instagram_caption(self.ep["title"].replace(" #shorts", ""), self.ep["desc"]))
        except Exception as exc:  # noqa: BLE001  기록만 하고 재시도하지 않는다
            r["instagram_error"] = f"{type(exc).__name__}: {exc}"
        self.save()
        print("instagram", r.get("instagram") or r.get("instagram_error"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    _env()
    getattr(Run(sys.argv[1]), sys.argv[2])()
